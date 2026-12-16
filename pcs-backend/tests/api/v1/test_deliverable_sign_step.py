"""交付物 sign-step 端点测试（P9A B2 / SPEC P9A-DLV-007）。

sign-step 是签署矩阵 `steps_json` 的**第一个消费方**（此前该列无任何 service）。
每签一步同时写一行 `workflow_progress` —— 那是甘特图唯一的���据源。

## 最要紧的两条

- `test_sign_step_writes_progress_via_service_not_api`（ADR-0047 §①）：
  直接调 service（不经 HTTP）也必须写观测。cron / 事件驱动的调用路径
  完全绕过 API 层，写在 API 层会让它们在观测层里系统性隐形且不报错。
- `test_reversal_of_a_step_does_not_silently_pass`：`decision=RETURN`
  与 `SKIP` 是**相反于** `SIGN` 的动作，只接通 SIGN 会让「退回」永远 500，
  而用户看到的是「我按了退回，什么都没发生」。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    DeliverableSignStatus,
    NotificationKind,
    WorkflowProgressState,
    WorkflowType,
)
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.notification import Notification
from app.models.workflow_progress import WorkflowProgress
from app.services.deliverable_service import DeliverableService
from app.services.exceptions import PcsError

pytestmark = pytest.mark.asyncio


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


def _token(*, subject: str, role: str) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(subject=subject, role=role)}"}


def _actor_id(subject: str = "test-user") -> uuid.UUID:
    """token 的 subject 推导出的 user_id（`current_actor` 的规则：uuid5(DNS, sub)）。

    必须复刻这条推导，否则测试里造不出「提交人 == 当前办理人」的情形 ——
    而那正是 can_self_check 这条矩阵配置存在的理由。
    """
    return uuid.uuid5(uuid.NAMESPACE_DNS, subject)


async def _matrix(db: AsyncSession, steps: list) -> SignatureMatrix:
    row = SignatureMatrix(
        matrix_name="签署矩阵",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=steps,
        status="ACTIVE",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


def _steps(*, can_skip: bool = False, can_self_check: bool = True) -> list:
    """两步矩阵：设计 → 复核。默认不许跳过。"""
    return [
        {
            "step_order": 1,
            "sign_role": "DESIGNER",
            "required": True,
            "can_self_check": can_self_check,
            "can_skip": can_skip,
        },
        {
            "step_order": 2,
            "sign_role": "REVIEWER",
            "required": True,
            "can_self_check": True,
            "can_skip": can_skip,
        },
    ]


async def _issued(
    db: AsyncSession,
    project_id: uuid.UUID,
    *,
    steps: list | None = None,
    matrix: SignatureMatrix | None = None,
    submitter_id: uuid.UUID | None = None,
) -> tuple[Deliverable, DeliverableVersion]:
    """一个已签发（sign_status=PENDING）的交付物 + 它的版本行。"""
    matrix = matrix or await _matrix(db, steps if steps is not None else _steps())
    db.add(
        ProjectSignatureMatrixBinding(
            project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
        )
    )
    deliverable = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-001",
        doc_no_mode="MANUAL",
        title="泵计算书",
        current_rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status=DeliverableSignStatus.PENDING,
    )
    db.add(deliverable)
    await db.commit()
    await db.refresh(deliverable)
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description="签发版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": []},
        created_by=submitter_id if submitter_id is not None else uuid.uuid4(),
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return deliverable, version


async def _sign(strict_client, auth, deliverable_id, version_id, **body):
    payload = {"version_id": str(version_id), "step_index": 1, "decision": "SIGN", **body}
    return await strict_client.post(
        f"/api/v1/deliverables/{deliverable_id}/sign-step", headers=auth, json=payload
    )


async def _grant_project(db: AsyncSession, user_id: uuid.UUID, project_id: uuid.UUID) -> None:
    """给用户授予项目成员身份（`user_projects` 有效行）。"""
    from app.models.project import UserProject

    db.add(UserProject(user_id=user_id, project_id=project_id, role_in_project="VIEWER"))
    await db.commit()


async def _progress(db: AsyncSession, version_id: uuid.UUID) -> list[WorkflowProgress]:
    return (
        await db.execute(
            select(WorkflowProgress)
            .where(WorkflowProgress.workflow_id == version_id)
            .order_by(WorkflowProgress.step_order)
        )
    ).scalars().all()


class TestSignStepAdvances:
    async def test_signing_first_step_advances_to_second(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["decision"] == "SIGN"
        assert body["step_index"] == 1
        assert body["state"] == "COMPLETED"
        assert body["deliverable_sign_status"] == "PENDING"

    async def test_signing_last_step_approves_deliverable(
        self, strict_client, grant_project, grant_actor_project, auth, db_session, project_id
    ):
        """最后一步签完 ⇒ 交付物 APPROVED。不落这一步，签署流程永远停在 PENDING。"""








        await grant_project(uuid.UUID("32904399-670c-5067-a2f8-88dd4fe5b309"), project_id)

        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)
        await _sign(strict_client, auth, d.deliverable_id, v.version_id, step_index=1)
        # 第 2 步矩阵要求 REVIEWER —— 用错角色会撞 403 而不是走到 APPROVED。
        reviewer = _token(subject="rev", role="REVIEWER")

        resp = await _sign(strict_client, reviewer, d.deliverable_id, v.version_id, step_index=2)

        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "COMPLETED"
        assert resp.json()["deliverable_sign_status"] == "APPROVED"
        await db_session.refresh(d)
        assert d.sign_status == DeliverableSignStatus.APPROVED

    async def test_only_the_signed_step_may_advance(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """不能跳步：第 2 步在第 1 步签完前不可签。

        否则矩阵的职责分离失效 —— 复核人可以在设计人还没签时就签复核。
        """




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id, step_index=2)

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "SIGN_STEP_OUT_OF_ORDER"


class TestSignStepDecision:
    async def test_return_marks_step_failed_and_reverts_to_draft(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """RETURN 与 SIGN 相反：步骤 FAILED、交付物退回 DRAFT。

        只接通 SIGN 的话，用户按「退回」看到的是 500 ——
        而在签署流程里，退回是唯一能纠错的路径。
        """




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)

        resp = await _sign(
            strict_client, auth, d.deliverable_id, v.version_id, decision="RETURN"
        )

        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "FAILED"
        assert resp.json()["deliverable_sign_status"] == "DRAFT"
        await db_session.refresh(d)
        assert d.sign_status == DeliverableSignStatus.DRAFT

    async def test_skip_is_rejected_when_matrix_forbids_it(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)  # 默认 can_skip=False

        resp = await _sign(
            strict_client, auth, d.deliverable_id, v.version_id, decision="SKIP"
        )

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "SIGN_STEP_SKIP_FORBIDDEN"

    async def test_skip_is_allowed_when_matrix_permits_it(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id, steps=_steps(can_skip=True))

        resp = await _sign(
            strict_client, auth, d.deliverable_id, v.version_id, decision="SKIP"
        )

        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "SKIPPED"

    async def test_unknown_decision_is_422(self, strict_client, auth, db_session, project_id):
        d, v = await _issued(db_session, project_id)

        resp = await _sign(
            strict_client, auth, d.deliverable_id, v.version_id, decision="MAYBE"
        )

        assert resp.status_code == 422, resp.text


class TestSignStepGuards:
    async def test_wrong_role_is_rejected(self, strict_client, grant_actor_project, db_session, project_id):
        """矩阵第 1 步要 DESIGNER —— 复核人不能代签设计那一步。"""
        await grant_actor_project("rev", project_id)


        d, v = await _issued(db_session, project_id)

        resp = await _sign(
            strict_client, _token(subject="rev", role="REVIEWER"), d.deliverable_id, v.version_id
        )

        assert resp.status_code == 403, resp.text
        assert resp.json()["code"] == "SIGN_STEP_ROLE_MISMATCH"

    async def test_self_check_is_rejected_when_matrix_forbids_it(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """`can_self_check=false` 时，提交人签自己的那一步 ⇒ 403。

        矩阵把这条设成 false 通常意味着「这步必须由第二个人做」；
        忽略它等于让 can_self_check 变成一句没人读的配置。
        """
        await grant_actor_project("test-user", project_id)


        d, v = await _issued(
            db_session,
            project_id,
            steps=_steps(can_self_check=False),
            submitter_id=_actor_id(),
        )

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert resp.status_code == 403, resp.text
        assert resp.json()["code"] == "SIGN_STEP_SELF_CHECK_FORBIDDEN"

    async def test_self_check_is_allowed_when_matrix_permits_it(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """同一矩阵、`can_self_check=true` 时，**提交人可以签自己那一步**。

        提交人刻意设成与 actor 相同（`_actor_id()`）—— 否则这条用例其实测的是
        「别人签」而不是「自校」，矩阵开关的另一半就没被覆盖。
        """




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id, submitter_id=_actor_id())

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert resp.status_code == 200, resp.text

    async def test_step_index_out_of_range_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """越界步骤 ⇒ 404 + 明确 code。

        ⚠️ 只断言 404 会在**端点还不存在时就绿**（FastAPI 对未注册路径也返 404）——
        那种绿会把「端点没接上」伪装成「边界处理正确」。
        """





        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id, step_index=9)

        assert resp.status_code == 404, resp.text
        assert resp.json()["code"] == "SIGN_STEP_NOT_FOUND"

    async def test_signing_a_draft_deliverable_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """未签发（无版本行 / DRAFT）的交付物没有可推进的版本 ⇒ 409。"""




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)
        await db_session.execute(
            select(DeliverableVersion).where(DeliverableVersion.version_id == v.version_id)
        )
        d.sign_status = DeliverableSignStatus.DRAFT
        await db_session.commit()

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert resp.status_code == 409, resp.text


class TestSignStepObservation:
    async def test_sign_step_writes_progress_via_service_not_api(
        self, db_session, project_id
    ):
        """ADR-0047 §① 🔒：写入必须在 service 层。

        直接调 service（不经 HTTP）仍要写 workflow_progress —— 否则
        cron / 事件驱动的调用路径（`cia_mark_stale` 由 ARQ cron 驱动，
        完全不过 API 层）会绕过整个观测层，且不报错。
        """
        d, v = await _issued(db_session, project_id)

        await DeliverableService.sign_step(
            db_session,
            deliverable_id=d.deliverable_id,
            version_id=v.version_id,
            step_index=1,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )

        rows = await _progress(db_session, v.version_id)
        assert rows, "service 直调必须仍然写观测"
        assert rows[0].workflow_type == WorkflowType.SIGN
        assert rows[0].step_order == 1
        assert rows[0].step_role == "DESIGNER"

    async def test_progress_rows_follow_the_steps(self, strict_client, grant_actor_project, auth, db_session, project_id):
        """签到第 n 步 ⇒ 第 n 步 COMPLETED、第 n+1 步 IN_PROGRESS。

        甘特图就是这两行拼出来的；少写「下一步 IN_PROGRESS」的话，
        进度条永远停在第一步，看起来像卡住。
        """




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)

        await _sign(strict_client, auth, d.deliverable_id, v.version_id, step_index=1)

        rows = await _progress(db_session, v.version_id)
        assert [(r.step_order, r.step_status) for r in rows] == [
            (1, WorkflowProgressState.COMPLETED),
            (2, WorkflowProgressState.IN_PROGRESS),
        ]

    async def test_return_records_failed_step(self, strict_client, grant_actor_project, auth, db_session, project_id):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)

        await _sign(strict_client, auth, d.deliverable_id, v.version_id, decision="RETURN")

        rows = await _progress(db_session, v.version_id)
        assert rows[0].step_status == WorkflowProgressState.FAILED


class TestSignStepResponseContract:
    async def test_response_model_has_no_bare_fields(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert set(resp.json()) == {
            "deliverable_id",
            "version_id",
            "step_index",
            "step_role",
            "decision",
            "state",
            "deliverable_sign_status",
            "signed_at",
        }


class TestNotificationTriggers:
    """P9A C1b：签署事件触发通知（用户 2026-10-20 裁决的最小集合）。

    断言**落库的那一行**而不是「service 调了 notify」——
    mock 一断就绿，而「接线断了但全绿」正是这条测试最该防的失败。
    """

    async def _rows(self, db, recipient=None):
        stmt = select(Notification)
        if recipient is not None:
            stmt = stmt.where(Notification.recipient_id == recipient)
        return (await db.execute(stmt)).scalars().all()

    async def test_sign_notifies_the_next_steps_role(
        self, strict_client, grant_project, db_session, project_id, make_user
    ):
        """签完第 1 步 ⇒ 第 2 步的角色（REVIEWER）收到 SIGN_COMPLETED。"""




        await grant_project(uuid.UUID("e7f93859-b852-5654-9b59-9a469fdcf2b5"), project_id)

        reviewer = await make_user("rev", ["REVIEWER"])
        await make_user("des", ["DESIGNER"])
        # ⚠️ 复核人必须有**项目授权**才能收到通知：矩阵的 sign_role 是全局
        # 角色，但项目那一侧只校验成员身份 —— 没有授权的人点进去必然 404。
        await _grant_project(db_session, reviewer, project_id)
        d, v = await _issued(db_session, project_id)

        resp = await _sign(
            strict_client, _token(subject="des", role="DESIGNER"), d.deliverable_id, v.version_id
        )
        assert resp.status_code == 200, resp.text

        rows = await self._rows(db_session)
        assert [r.recipient_id for r in rows] == [reviewer]
        assert rows[0].kind == NotificationKind.SIGN_COMPLETED
        assert str(v.version_id) in rows[0].detail_json["deliverable_version_id"]

    async def test_return_notifies_the_designer_who_was_returned(
        self, strict_client, grant_project, db_session, project_id, make_user
    ):
        """退回 ⇒ 通知**版本提交人**（要改内容的人），而不是全体 REVIEWER。

        退回的对象是「谁要返工」，所以收件人取 `version.created_by`。
        """




        await grant_project(uuid.UUID("e7f93859-b852-5654-9b59-9a469fdcf2b5"), project_id)

        designer = await make_user("des", ["DESIGNER"])
        d, v = await _issued(db_session, project_id, submitter_id=designer)

        resp = await _sign(
            strict_client, _token(subject="des", role="DESIGNER"),
            d.deliverable_id, v.version_id, decision="RETURN",
        )
        assert resp.status_code == 200, resp.text

        rows = await self._rows(db_session)
        assert [r.recipient_id for r in rows] == [designer]
        assert rows[0].kind == NotificationKind.STEP_RETURNED

    async def test_signer_does_not_notify_themselves(
        self, strict_client, grant_project, db_session, project_id, make_user
    ):
        """自己签完自己收到通知 = 噪声，且让人误以为还有别人待办。

        ⚠️ 同时断言 REVIEWER **确实**收到了 —— 否则这条在「一个通知都不发」
        的实现下也会绿，而那正是它最该抓的回归。
        """




        await grant_project(uuid.UUID("e7f93859-b852-5654-9b59-9a469fdcf2b5"), project_id)

        designer = await make_user("des", ["DESIGNER"])
        reviewer = await make_user("rev", ["REVIEWER"])
        await _grant_project(db_session, designer, project_id)
        await _grant_project(db_session, reviewer, project_id)
        d, v = await _issued(db_session, project_id, submitter_id=designer)

        await _sign(
            strict_client, _token(subject="des", role="DESIGNER"), d.deliverable_id, v.version_id
        )
        assert await self._rows(db_session, recipient=designer) == []
        assert len(await self._rows(db_session, recipient=reviewer)) == 1


class TestSingleTransactionBoundary:
    """⚠️ F-1：业务变更与通知行必须**同一次提交**。

    两次提交意味着两个真相源：业务变更已落库、通知行还没落库，
    而两者之间进程挂掉 ⇒ 变更发生了但没人被告知。
    提交前推送更糟：commit 失败时用户收到一条会被回滚的通知（phantom）。
    """

    async def test_sign_step_commits_exactly_once(self, db_session, project_id, make_user):
        """签署推进 + 通知行 = **一次** commit。

        ⚠️ 必须让通知**真的发出去**（复核人有项目授权）—— 否则没人可通知时
        第二次 commit 压根不发生，这条断言就成了摆设（它对着旧代码也绿）。
        """
        await make_user("des", ["DESIGNER"])
        reviewer = await make_user("rev", ["REVIEWER"])
        await _grant_project(db_session, reviewer, project_id)
        d, v = await _issued(db_session, project_id)

        calls: list[int] = []
        original = db_session.commit

        async def _counting_commit():
            calls.append(1)
            await original()

        db_session.commit = _counting_commit
        try:
            await DeliverableService.sign_step(
                db_session,
                deliverable_id=d.deliverable_id,
                version_id=v.version_id,
                step_index=1,
                decision="SIGN",
                actor_user_id=uuid.uuid4(),
                actor_role="DESIGNER",
            )
        finally:
            db_session.commit = original

        assert len(calls) == 1, (
            f"sign_step 提交了 {len(calls)} 次 —— 通知行与业务变更不同事务"
        )

    async def test_sign_step_does_not_commit_when_the_step_is_rejected(
        self, db_session, project_id
    ):
        """被拒的签署**一次都不该提交**（否则会留下半截状态）。"""
        d, v = await _issued(db_session, project_id)

        calls: list[int] = []
        original = db_session.commit

        async def _counting_commit():
            calls.append(1)
            await original()

        db_session.commit = _counting_commit
        try:
            with pytest.raises(PcsError):
                await DeliverableService.sign_step(
                    db_session,
                    deliverable_id=d.deliverable_id,
                    version_id=v.version_id,
                    step_index=1,
                    decision="SIGN",
                    actor_user_id=uuid.uuid4(),
                    actor_role="REVIEWER",  # 第 1 步要 DESIGNER ⇒ 403
                )
        finally:
            db_session.commit = original

        assert calls == [], f"被拒的签署提交了 {len(calls)} 次"

    async def test_last_step_sign_notifies_the_submitter(
        self, db_session, project_id, make_user
    ):
        """⚠️ F-2：**最后一步签完**（交付物 APPROVED）必须通知版本提交人。

        用户裁决的接线集合写的是「sign-step 成功」—— 字面包含最后一步。
        这一支原先完全没通知任何人。
        """
        designer = await make_user("des", ["DESIGNER"])
        await make_user("rev", ["REVIEWER"])
        d, v = await _issued(db_session, project_id, submitter_id=designer)

        # 第 1 步（DESIGNER）
        await DeliverableService.sign_step(
            db_session,
            deliverable_id=d.deliverable_id,
            version_id=v.version_id,
            step_index=1,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )
        # 第 2 步（REVIEWER）= 最后一步 ⇒ APPROVED
        await DeliverableService.sign_step(
            db_session,
            deliverable_id=d.deliverable_id,
            version_id=v.version_id,
            step_index=2,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="REVIEWER",
        )

        rows = (
            await db_session.execute(
                select(Notification).where(Notification.recipient_id == designer)
            )
        ).scalars().all()
        assert [r.kind for r in rows] == [NotificationKind.SIGN_COMPLETED], (
            "最后一步签完（交付物 APPROVED）必须通知版本提交人 —— "
            "他等的就是这个结果"
        )


class TestSignUsesFrozenSnapshot:
    """⚠️ 签署读**版本快照**（不是活矩阵）—— 模板改动不该卡住在飞的签署。

    评审实测的失效路径（矩阵被缩到 1 步）：
    - 版本快照记着 3 步，签署却按活矩阵（1 步）走 ⇒ 第 2 步 404
      `SIGN_STEP_NOT_FOUND` ⇒ 退回也要指定第 2 步 ⇒ 同样 404
      ⇒ **交付物永久卡在 PENDING，既不能前进也不能退回，没有放弃路径**；
    - 观测行记「第 2 步该签」而矩阵里已经没有第 2 步 ⇒ 两个真相源对不上。

    ⇒ 版本签发时冻结的步骤（`version.signature_summary_json["steps"]`）
    才是「这个版本承诺的签署规则」；模板改动只影响**之后**签发的版本。

    ⚠️ 用例走**真实的 issue 端点**建版本（快照由生产代码写）⇒ 不用
    「手工造的版本」去证明「生产路径写快照」—— 那样测的是夹具不是产品。
    """

    async def test_shrinking_the_matrix_does_not_stall_in_flight_signing(
        self, strict_client, grant_project, grant_actor_project, db_session, project_id, auth
    ):
        await grant_project(uuid.UUID("828aa41e-b531-5010-82db-2ed93a6042ec"), project_id)
        await grant_actor_project("test-user", project_id)
        matrix = await _matrix(db_session, _steps())
        db_session.add(
            ProjectSignatureMatrixBinding(
                project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
            )
        )
        deliverable = Deliverable(
            matrix_id=matrix.matrix_id,
            project_id=project_id,
            deliverable_type="CALCULATION_BOOK",
            scope_type="PROJECT_ALL",
            scope_value=str(uuid.uuid4())[:8],
            doc_no="CB-FROZEN",
            doc_no_mode="MANUAL",
            title="泵计算书",
            current_rev="0",
            version_purpose="DRAFT",
            sign_status=DeliverableSignStatus.DRAFT,
        )
        db_session.add(deliverable)
        await db_session.commit()
        await db_session.refresh(deliverable)

        # 走真实签发端点 ⇒ 版本带**冻结快照**
        issued = await strict_client.post(
            f"/api/v1/deliverables/{deliverable.deliverable_id}/issue",
            headers=auth,
            json={"version_purpose": "ISSUED_FOR_CONSTRUCTION"},
        )
        assert issued.status_code == 200, issued.text
        version_id = uuid.UUID(issued.json()["version_id"])

        # 第 1 步签掉
        first = await _sign(strict_client, auth, deliverable.deliverable_id, version_id)
        assert first.status_code == 200, first.text

        # 管理员把矩阵缩成 1 步（矩阵管理面上线后才可能发生）
        matrix.steps_json = [{"step_order": 1, "sign_role": "DESIGNER"}]
        await db_session.commit()

        # 第 2 步**仍可签**（按版本快照，不按活矩阵）—— 角色判定照旧生效
        reviewer = _token(subject="frozen-reviewer", role="REVIEWER")
        second = await _sign(
            strict_client, reviewer, deliverable.deliverable_id, version_id, step_index=2
        )
        assert second.status_code == 200, second.text


class TestSignStepReason:
    """退回理由必须**落库**（P9B-2 · T8）。

    ⚠️ **为什么加这个字段**：计划的 T8 要求「退回 ⇒ 理由必填（前端拦）」，
    但交付的 `SignStepRequest` **没有** `reason` ⇒ 前端若必填而后端不收，
    FastAPI 会**静默丢弃**它 ⇒ 用户以为自己留下了理由、实际没留 ⇒
    退回（签署流程里唯一能纠错的路径）就变成了「退回但没人知道要改什么」。

    ⇒ 请求体加 `reason`（可选，additive），并写进版本的签署汇总 ⇒
    理由**可回读**（`GET /deliverables/{id}/versions/{rev}/snapshot`）。
    """

    async def test_return_reason_is_persisted_in_signature_summary(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)
        reason = "第 3 页设备清单与 P&ID 不一致"

        resp = await _sign(
            strict_client,
            auth,
            d.deliverable_id,
            v.version_id,
            decision="RETURN",
            reason=reason,
        )

        assert resp.status_code == 200, resp.text
        await db_session.refresh(v)
        signatures = (v.signature_summary_json or {}).get("signatures", [])
        assert signatures, "签署汇总里应有这一步的记录"
        assert signatures[-1]["reason"] == reason

    async def test_return_reason_is_readable_via_snapshot_endpoint(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """理由要**能被用户看到** —— 写进去但读不出来等于没写。"""




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)
        reason = "P&ID 缺 E-101"

        resp = await _sign(
            strict_client,
            auth,
            d.deliverable_id,
            v.version_id,
            decision="RETURN",
            reason=reason,
        )
        assert resp.status_code == 200, resp.text

        snap = await strict_client.get(
            f"/api/v1/deliverables/{d.deliverable_id}/versions/{v.rev}/snapshot",
            headers=auth,
        )
        assert snap.status_code == 200, snap.text
        signatures = (snap.json()["signature_summary_json"] or {}).get("signatures", [])
        assert signatures[-1]["reason"] == reason

    async def test_reason_is_optional_for_sign(self, strict_client, grant_actor_project, auth, db_session, project_id):
        """签名不写理由 ⇒ 汇总里**没有** `reason` 键（不是空串占位）。"""




        await grant_actor_project("test-user", project_id)

        d, v = await _issued(db_session, project_id)

        resp = await _sign(strict_client, auth, d.deliverable_id, v.version_id)

        assert resp.status_code == 200, resp.text
        await db_session.refresh(v)
        signatures = (v.signature_summary_json or {}).get("signatures", [])
        assert "reason" not in signatures[-1]


class TestSignStepRequestStrict:
    """请求体**多传/拼错**字段 ⇒ 422（不是静默丢弃）。"""

    async def test_unknown_field_is_422(self, strict_client, auth, db_session, project_id):
        d, v = await _issued(db_session, project_id)

        resp = await strict_client.post(
            f"/api/v1/deliverables/{d.deliverable_id}/sign-step",
            headers=auth,
            # ⚠️ `reasn` 拼错 ⇒ 若被静默丢弃 ⇒ 退回**没有理由**且无报错
            json={
                "version_id": str(v.version_id),
                "step_index": 1,
                "decision": "RETURN",
                "reasn": "P&ID 缺 E-101",
            },
        )

        assert resp.status_code == 422, resp.text

    async def test_known_fields_are_accepted(self, strict_client, grant_actor_project, auth, db_session, project_id):
        await grant_actor_project("test-user", project_id)
        d, v = await _issued(db_session, project_id)

        resp = await _sign(
            strict_client, auth, d.deliverable_id, v.version_id, decision="RETURN", reason="缺 E-101"
        )

        assert resp.status_code == 200, resp.text


class TestCheckerCanReadDeliverables:
    """校核人必须**读得到**交付物（用户 2026-10-27 裁决放行 · 评审 HIGH-4）。

    ⚠️ 此前 `_READ_ROLES` **没有** CHECKER（只有 `_SIGN_ROLES` 有）⇒
    **能签、不能看** ⇒ 校核人打开「签署进度」吃 403 ⇒ 前端把它渲染成**空表**
    ⇒ 用户以为「这个项目没有交付物」。
    ⚠️ 这条是**权限放行的回归守卫** ⇒ 以后谁把 CHECKER 从读角色里删掉 ⇒ 红。
    """

    async def test_checker_can_list_project_deliverables(
        self, strict_client, db_session, project_id
    ):
        await _issued(db_session, project_id)
        await _grant_project(db_session, _actor_id("chk"), project_id)

        resp = await strict_client.get(
            f"/api/v1/deliverables?project_id={project_id}",
            headers=_token(subject="chk", role="CHECKER"),
        )

        assert resp.status_code == 200, resp.text
        assert resp.json()["total"] >= 1

    async def test_checker_still_cannot_issue(
        self, strict_client, db_session, project_id
    ):
        """⚠️ 放行的是**读** —— 签发仍限作者侧（DESIGNER / SYSTEM_ADMIN）。"""
        d, _ = await _issued(db_session, project_id)
        await _grant_project(db_session, _actor_id("chk"), project_id)

        resp = await strict_client.post(
            f"/api/v1/deliverables/{d.deliverable_id}/issue",
            headers=_token(subject="chk", role="CHECKER"),
            json={"version_purpose": "ISSUED_FOR_CONSTRUCTION"},
        )

        assert resp.status_code == 403, resp.text


class TestDeliverableListSignStatusFilter:
    """TODO-095：`?sign_status=` 的**词表校验**。

    ⚠️ **原行为**：端点收 `str` ⇒ ⇒ ⇒ 非法值**穿过 API 层** ⇒ ⇒ ⇒ 落到
    service 里裸比 PG 原生枚举列 ⇒ ⇒ ⇒ 表现介于「静默空表」与「DB 查询报错」
    ⇒ ⇒ ⇒ **未实测 ⇒ ⇒ ⇒ 不确定** ⇒ ⇒ ⇒ 契约上不可依赖。
    ⇒ ⇒ ⇒ 改成**枚举参数** ⇒ ⇒ ⇒ 非法值在**契约层**就被拒（422）⇒ ⇒ ⇒ 行为确定。
    """

    async def test_invalid_sign_status_is_422(
        self, strict_client, db_session, project_id
    ):
        """非法值 ⇒ 422（**不是** 200 空表 · **不是** 500）。"""
        await _issued(db_session, project_id)
        await _grant_project(db_session, _actor_id("chk"), project_id)

        resp = await strict_client.get(
            f"/api/v1/deliverables?project_id={project_id}&sign_status=NOT_A_STATUS",
            headers=_token(subject="chk", role="CHECKER"),
        )

        assert resp.status_code == 422, resp.text

    async def test_valid_sign_status_is_accepted_and_filters(
        self, strict_client, db_session, project_id
    ):
        """正对照：合法值 ⇒ 200 且**真的在筛**（不是「带参数但没筛」）。"""
        d, _ = await _issued(db_session, project_id)
        await _grant_project(db_session, _actor_id("chk"), project_id)

        hit = await strict_client.get(
            f"/api/v1/deliverables?project_id={project_id}&sign_status=PENDING",
            headers=_token(subject="chk", role="CHECKER"),
        )
        miss = await strict_client.get(
            f"/api/v1/deliverables?project_id={project_id}&sign_status=APPROVED",
            headers=_token(subject="chk", role="CHECKER"),
        )

        assert hit.status_code == 200, hit.text
        assert miss.status_code == 200, miss.text
        assert hit.json()["total"] >= 1
        assert miss.json()["total"] == 0, (
            "sign_status=APPROVED 却把 PENDING 的交付物也列出来了 ⇒ 过滤没生效"
        )
        assert d.sign_status.value == "PENDING"
