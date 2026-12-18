"""records 写端点 · 状态机面 3 个（P9A B4b）。

`submit-approval` / `approval-step` / `abandon-change` 三个端点**转发**既有的
9 态状态机（`app/services/state_machine.py`），本文件测的是**转发是否正确**：
状态对不对、角色对不对、越权/越序对不对。

## 三处按裁决实现、不是按 SPEC 原文实现的地方

1. ⚠️ **批准链的定义源已改**（P9B-2 · T2 · R-17）：原先「多级批准的角色链在本仓
   没有来源」⇒ `approval_role` 由 `submit-approval` 请求体指定；现在
   **由后端从项目绑定的 `module='RECORD'` 签署矩阵推导** ⇒ 请求体不再收
   `approval_role` / `approval_depth`（**契约破坏性变更**）。
   ⇒ 本文件里「多级 = 同一待批角色逐级批 N 次」的情形，用**同角色的 N 步矩阵**
   表达（矩阵第 i 步都是 CHECKER）⇒ 深度/步进的语义不变。
2. **`can_self_check` 在记录侧没有配置源** ⇒ 取其**最强形式**：
   提交人自己的角色出现在链里 ⇒ 403。宽松形式等于没有自审防护。
3. **`abandon-change` 不接线 `approve_change_notice`**（语义相反，
   见 B4a commit 的 Step 0 判定）⇒ 转发 `StateTransition.ABANDON_CHANGE`。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import PipingResult

pytestmark = pytest.mark.asyncio


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


def _checker_auth() -> dict[str, str]:
    from app.core.security import create_access_token

    return {
        "Authorization": f"Bearer {create_access_token(subject='chk', role='CHECKER')}"
    }


async def _make_record(
    strict_client, auth, db_session: AsyncSession, project_id, workspace, *, line_no="P-3001", **status
) -> PipingResult:
    resp = await strict_client.post(
        "/api/v1/records/piping",
        headers=auth,
        params={"workspace_id": str(workspace.workspace_id)},
        json={"project_id": str(project_id), "line_no": line_no},
    )
    assert resp.status_code == 200, resp.text
    rec = await db_session.get(PipingResult, uuid.UUID(resp.json()["pipe_id"]))
    for field, value in status.items():
        setattr(rec, field, value)
    await db_session.commit()
    await db_session.refresh(rec)
    return rec


def _url(rec, action: str) -> str:
    return f"/api/v1/records/PipingResult/{rec.pipe_id}/{action}"


async def _bind_record_matrix(
    db_session: AsyncSession, *, project_id, steps: list[dict]
) -> None:
    """给项目绑一份 RECORD 矩阵（批准链的定义源 · P9B-2 · R-17）。"""
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="RECORD",
        version_purpose="ISSUED_FOR_USE",
        steps=steps,
        status="ACTIVE",
    )
    await SignatureMatrixService.bind_to_project(
        db_session, project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
    )
    await db_session.commit()


def _chain(depth: int, role: str = "CHECKER") -> list[dict]:
    """N 步、每步同一角色的链（保留「多级 = 同一角色逐级批 N 次」的情形）。"""
    return [{"step_order": i, "sign_role": role} for i in range(1, depth + 1)]


class TestSubmitApproval:
    async def test_submit_moves_draft_to_in_approval(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        await grant_actor_project("test-user", project_id)
        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)
        await _bind_record_matrix(
            db_session, project_id=project_id, steps=_chain(1, "CHECKER")
        )

        resp = await strict_client.post(_url(rec, "submit-approval"), headers=auth, json={})

        assert resp.status_code == 200, resp.text
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.IN_APPROVAL
        assert rec.approval_step == 1
        assert rec.approval_role == "CHECKER"

    async def test_submit_rejects_self_approval_role(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """提交人自己的角色出现在批准链里 ⇒ 403。

        `can_self_check` 在记录侧没有配置源，本轮取**最强形式**：恒不允许自审。
        宽松形式（只在配置说 false 时才拒）等于没有防护 ——
        配置源不存在时，「配置说 false」这件事永远不成立。
        """





        # ⚠️ `strict_client` 不补项目授权 ⇒ 建记录/送审端点带项目守卫 ⇒ 显式授权
        await grant_actor_project("test-user", project_id)

        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)
        # 提交人（DESIGNER）的角色出现在链里
        await _bind_record_matrix(
            db_session, project_id=project_id, steps=_chain(2, "DESIGNER")
        )

        resp = await strict_client.post(_url(rec, "submit-approval"), headers=auth, json={})

        assert resp.status_code == 403, resp.text
        assert resp.json()["code"] == "APPROVAL_SELF_REVIEW_FORBIDDEN"
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.DRAFT, "被拒的提交不得改状态"

    async def test_submit_rejects_client_supplied_approval_role(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """请求体**不再接受** `approval_role` ⇒ 422（P9B-2 · R-17 契约变更）。

        不能静默忽略 —— 调用方以为自己传了角色，实际生效的是矩阵里的角色 ⇒
        「我明明选了 APPROVER」却吃 403。
        """




        await grant_actor_project("test-user", project_id)

        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)
        await _bind_record_matrix(
            db_session, project_id=project_id, steps=_chain(1, "CHECKER")
        )

        resp = await strict_client.post(
            _url(rec, "submit-approval"), headers=auth, json={"approval_role": "BOSS"}
        )

        assert resp.status_code == 422, resp.text
        assert resp.json()["code"] == "VALIDATION_ERROR"

    async def test_submit_is_rejected_when_already_in_approval(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """重复提交 ⇒ 409（状态机只允许 DRAFT / CHECK_REJECTED → IN_APPROVAL）。"""




        await grant_actor_project("test-user", project_id)

        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)
        await _bind_record_matrix(
            db_session, project_id=project_id, steps=_chain(1, "CHECKER")
        )
        await strict_client.post(_url(rec, "submit-approval"), headers=auth, json={})

        resp = await strict_client.post(_url(rec, "submit-approval"), headers=auth, json={})

        assert resp.status_code == 409, resp.text


class TestApprovalStep:
    async def _submitted(self, strict_client, auth, db_session, project_id, workspace, depth=1, **kw):
        rec = await _make_record(strict_client, auth, db_session, project_id, workspace, **kw)
        # ⚠️ 深度现在由**矩阵**决定（P9B-2 · R-17）⇒ 送审前必须先绑一份
        #    N 步的 RECORD 矩阵（这里每步同一角色 ⇒ 保留「同一角色逐级批 N 次」）。
        await _bind_record_matrix(
            db_session, project_id=project_id, steps=_chain(depth, "CHECKER")
        )
        r = await strict_client.post(_url(rec, "submit-approval"), headers=auth, json={})
        assert r.status_code == 200, r.text
        return rec

    async def test_pass_on_last_step_checks_the_record(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """深度 1 ⇒ 一次通过即 CHECKED。"""








        await grant_actor_project("chk", project_id)

        await grant_actor_project("test-user", project_id)

        rec = await self._submitted(strict_client, auth, db_session, project_id, workspace)

        resp = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )

        assert resp.status_code == 200, resp.text
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.CHECKED

    async def test_pass_before_last_depth_stays_in_approval(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """深度 3 批第 1 次 ⇒ 仍 IN_APPROVAL，approval_step 前进。

        少了这一步，「Step n/N」的进度条永远停在 1/N，用户看不出还剩几步。
        """








        await grant_actor_project("chk", project_id)

        await grant_actor_project("test-user", project_id)

        rec = await self._submitted(
            strict_client, auth, db_session, project_id, workspace, depth=3
        )

        resp = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )

        assert resp.status_code == 200, resp.text
        assert resp.json()["approval_step"] == 2
        assert resp.json()["approval_depth"] == 3
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.IN_APPROVAL
        assert rec.approval_step == 2

    async def test_depth_exhaustion_is_reported_as_n_of_n(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """批到第 N/N 步 ⇒ CHECKED 且响应里的 step == depth。

        「深度耗尽后拒绝」是计划点名的行为：再往后批没有依据了，
        静默继续会让第 4 级凭空存在。
        """








        await grant_actor_project("chk", project_id)

        await grant_actor_project("test-user", project_id)

        rec = await self._submitted(
            strict_client, auth, db_session, project_id, workspace, depth=2
        )
        first = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )
        assert first.status_code == 200, first.text

        second = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )

        assert second.status_code == 200, second.text
        assert second.json()["approval_step"] == 2
        assert second.json()["approval_depth"] == 2
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.CHECKED

        third = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )
        assert third.status_code == 409, third.text

    async def test_intermediate_step_is_audited(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """中间步骤**必须留痕** —— 记录表上没有「第几步谁批的」列。

        深度 > 1 时记录只在深度耗尽那一步发状态机事件；不另写审计的话，
        前 N-1 步的批准人彻底无从追溯，而审计是唯一去处。
        """








        await grant_actor_project("chk", project_id)

        await grant_actor_project("test-user", project_id)

        from sqlalchemy import select

        from app.core.enums import AuditAction
        from app.models.system import AuditLog

        rec = await self._submitted(
            strict_client, auth, db_session, project_id, workspace, depth=3
        )
        await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )

        rows = (await db_session.execute(select(AuditLog))).scalars().all()
        steps = [
            r.detail_json
            for r in rows
            if r.action == AuditAction.APPROVAL_STEP_PASSED.value
        ]
        assert steps, "中间步骤没有审计"
        assert steps[0]["approval_step"] == 2
        assert steps[0]["approval_depth"] == 3

    async def test_reject_returns_to_check_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        await grant_actor_project("chk", project_id)
        await grant_actor_project("test-user", project_id)
        rec = await self._submitted(
            strict_client, auth, db_session, project_id, workspace, depth=3
        )

        resp = await strict_client.post(
            _url(rec, "approval-step"),
            headers=_checker_auth(),
            json={"decision": "REJECT", "reason": "数据有问题"},
        )

        assert resp.status_code == 200, resp.text
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.CHECK_REJECTED

    async def test_only_the_pending_role_may_approve(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """`approval_role=CHECKER` 时，APPROVER 也不能代批。

        矩阵把待批角色写进记录就是为了这个；端点不校验等于那列是装饰。
        """










        # ⚠️ `strict_client` 不补项目授权 ⇒ 显式授权：建记录/送审用 test-user、
        #    代批的 APPROVER 用 app（否则请求先被项目守卫拦成 404 ⇒ 断不到角色闸）。
        await grant_actor_project("test-user", project_id)
        await grant_actor_project("app", project_id)

        rec = await self._submitted(strict_client, auth, db_session, project_id, workspace)

        from app.core.security import create_access_token

        approver = {
            "Authorization": f"Bearer {create_access_token(subject='app', role='APPROVER')}"
        }
        resp = await strict_client.post(
            _url(rec, "approval-step"), headers=approver, json={"decision": "PASS"}
        )

        assert resp.status_code == 403, resp.text
        assert resp.json()["code"] == "APPROVAL_ROLE_MISMATCH"

    async def test_only_allowed_transitions_are_accepted(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """非法转移的**集合**在服务端裁掉，不靠前端过滤。

        计划的点名要求：DRAFT 记录不能直接批（必须先 submit）。
        """








        await grant_actor_project("chk", project_id)

        await grant_actor_project("test-user", project_id)

        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)

        resp = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "PASS"}
        )

        assert resp.status_code == 409, resp.text

    async def test_unknown_decision_is_422(self, strict_client, grant_actor_project, auth, db_session, project_id, workspace):
        await grant_actor_project("test-user", project_id)
        rec = await self._submitted(strict_client, auth, db_session, project_id, workspace)

        resp = await strict_client.post(
            _url(rec, "approval-step"), headers=_checker_auth(), json={"decision": "MAYBE"}
        )

        assert resp.status_code == 422, resp.text


class TestAbandonChange:
    async def test_abandon_returns_changed_pending_to_checked(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """放弃变更 ⇒ CHANGE_PENDING → CHECKED，写放弃时间与理由。

        这是 B4 Step 0 判定的正面证据：`approve_change_notice` 做的是
        PENDING → APPROVED（交付物），与本端点方向相反。
        """




        await grant_actor_project("test-user", project_id)

        rec = await _make_record(
            strict_client, auth, db_session, project_id, workspace,
            sign_status=RecordSignStatus9.CHANGE_PENDING,
        )

        resp = await strict_client.post(
            _url(rec, "abandon-change"), headers=auth, json={"reason": "上游撤销了变更"}
        )

        assert resp.status_code == 200, resp.text
        await db_session.refresh(rec)
        assert rec.sign_status == RecordSignStatus9.CHECKED
        assert rec.change_abandoned_at is not None
        assert rec.change_abandoned_reason == "上游撤销了变更"

    async def test_abandon_is_rejected_when_not_change_pending(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """只有 CHANGE_PENDING 能放弃。CHECKED 直接弃 ⇒ 409。

        没有这条，用户可以对一条正常记录点「放弃变更」而系统默默接受，
        写下一条 change_abandoned_at 让它看起来「变更被放弃过」。
        """




        await grant_actor_project("test-user", project_id)

        rec = await _make_record(strict_client, auth, db_session, project_id, workspace)

        resp = await strict_client.post(
            _url(rec, "abandon-change"), headers=auth, json={"reason": "x"}
        )

        assert resp.status_code == 409, resp.text

    async def test_abandon_writes_change_abandoned_audit(
        self, strict_client, grant_actor_project, auth, db_session, project_id, workspace
    ):
        """审计必须是 `CHANGE_ABANDONED` —— 「放弃过」要能查出来。"""




        await grant_actor_project("test-user", project_id)

        from sqlalchemy import select

        from app.core.enums import AuditAction
        from app.models.system import AuditLog

        rec = await _make_record(
            strict_client, auth, db_session, project_id, workspace,
            sign_status=RecordSignStatus9.CHANGE_PENDING,
        )
        await strict_client.post(
            _url(rec, "abandon-change"), headers=auth, json={"reason": "上游撤销了变更"}
        )

        rows = (await db_session.execute(select(AuditLog))).scalars().all()
        assert AuditAction.CHANGE_ABANDONED.value in [r.action for r in rows]

    async def test_abandon_requires_reason(self, strict_client, grant_actor_project, auth, db_session, project_id, workspace):
        await grant_actor_project("test-user", project_id)
        rec = await _make_record(
            strict_client, auth, db_session, project_id, workspace,
            sign_status=RecordSignStatus9.CHANGE_PENDING,
        )

        resp = await strict_client.post(_url(rec, "abandon-change"), headers=auth, json={"reason": ""})

        assert resp.status_code == 422, resp.text


class TestResponseContract:
    async def test_no_bare_dict_responses_in_new_router(self):
        """结构性断言：新 router 里不得出现 `response_model=dict`。

        逐端点测只覆盖已写测试的那几个；这条覆盖**将来新增**的端点 ——
        那才是裸字段增长的实际来源。
        """
        from app.api.v1 import records_actions

        offenders = [
            r.path
            for r in records_actions.router.routes
            if getattr(r, "response_model", None) in (dict, list[dict])
        ]
        assert not offenders, f"新 router 出现裸 dict 响应：{offenders}"
