"""批 I 的**版本序列**与**版本目的闸**（TODO-255 / 256 · SUP-004 §3.1/§3.2/§3.5）。

## 断什么

批 I 之前：

- rev 的**唯一产出者**只产**纯数字**（`max(数字)+1`）⇒ ⇒ ⇒ 开发段
  （A/B/C）、复合版（`1A`）、信息参考版（`-INFO`）、特殊后缀版（`1R`）
  **一个都发不出来**；
- `projects.version_sequence_*` 三列是**写而不读**的死配置 ⇒ ⇒ ⇒
  项目级版本序列**没有任何约束力**；
- 「作废」与「签发」共用一个入口 ⇒ ⇒ ⇒ 可以签发出一行 `rev='X'` 的版本；
- `deliverable_versions.customer_approval_date` 是**死列**（全仓零写入）。

## 这组测试钉住的行为

| # | 行为 | 期望 |
|---|---|---|
| B-1 | 开发类目的首版 | rev = `A` |
| B-2 | 开发类目的第二版 | rev = `B` |
| B-3 | 正式版之后的内部检查 | rev = `1A` |
| B-4 | 信息参考版 | rev = `1-INFO`（**不消费**正式版号）|
| B-5 | 竣工版 | rev = 数字（`2`）|
| B-6 | 作废目的签发 | 409 `DELIVERABLE_VOID_NOT_ISSUABLE`（**零版本行**）|
| B-7 | 项目允许目的清单外的目的 | 409 `VERSION_PURPOSE_NOT_ALLOWED` |
| B-8 | 项目跳过开发段 | 409 `VERSION_ALPHA_DISABLED` |
| B-9 | 项目特殊后缀 | rev 带后缀（`1R`）|
| B-10 | 签发时的版本说明 | 落 `deliverables.version_description` |
| B-11 | 矩阵含**必需** CUSTOMER 步骤却无客户批准日期 | 409 `CUSTOMER_APPROVAL_DATE_REQUIRED` |
| B-12 | 签 CUSTOMER 步骤 | **自动记** `customer_approval_date`（版本 + 交付物）|

⚠️ **为什么闸判据是「矩阵含 CUSTOMER 步骤」而不是「版本目的」** ——
PCS 内置矩阵**没有** CUSTOMER 步骤 ⇒ ⇒ ⇒ 若按目的判（「正式版必填」）
⇒ ⇒ ⇒ **每一次**正式批准都会被拒 ⇒ ⇒ ⇒ 契约爆炸。
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.models.project import Project, Workspace
from app.services.deliverable_service import DeliverableService

pytestmark = pytest.mark.asyncio

_FORMAL_STEPS = [
    {
        "step_order": 1,
        "sign_role": "CHECKER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    }
]

#: 含**必需** CUSTOMER 步骤的两步矩阵（客户可跳过 ⇒ 跳过也要有客户批准日期）
_CUSTOMER_STEPS = [
    {
        "step_order": 1,
        "sign_role": "CUSTOMER",
        "required": True,
        "can_self_check": True,
        "can_skip": True,
    },
    {
        "step_order": 2,
        "sign_role": "APPROVER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    },
]


async def _matrix(
    db: AsyncSession,
    project_id: uuid.UUID,
    steps: list[dict] | None = None,
) -> uuid.UUID:
    matrix = SignatureMatrix(
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=steps if steps is not None else _FORMAL_STEPS,
        status="ACTIVE",
    )
    db.add(matrix)
    await db.flush()
    db.add(
        ProjectSignatureMatrixBinding(
            project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
        )
    )
    await db.flush()
    return matrix.matrix_id


async def _deliverable(
    db: AsyncSession, project_id: uuid.UUID, matrix_id: uuid.UUID
) -> Deliverable:
    deliverable = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=f"CB-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="待签发计算书",
        current_rev="0",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status=DeliverableSignStatus.DRAFT,
    )
    db.add(deliverable)
    await db.flush()
    return deliverable


async def _project_with_config(
    db: AsyncSession,
    project_id: uuid.UUID,
    *,
    allowed_purposes: list[str] | None = None,
    skip_alpha: bool = False,
    special_suffixes: list[str] | None = None,
) -> Project:
    """给 `project_id` 补一行 `projects`（带版本序列配置）。

    ⚠️ `project_id` fixture **只建 UserProject**（不建 projects 行）⇒ ⇒ ⇒
    这里显式补一行，否则配置**无处可放**。
    """
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    project = Project(
        project_id=project_id,
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="版本序列测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
        version_sequence_allowed_purposes=allowed_purposes,
        version_sequence_skip_alpha_versions=skip_alpha or None,
        version_sequence_special_suffixes=special_suffixes,
    )
    db.add(project)
    await db.flush()
    return project


async def _issue(
    db: AsyncSession, deliverable: Deliverable, purpose: str, *, description: str = ""
):
    return await DeliverableService.issue(
        db,
        deliverable_id=deliverable.deliverable_id,
        version_purpose=purpose,
        actor_user_id=uuid.uuid4(),
        version_description=description,
    )


# ---------------------------------------------------------------------------
# B-1 ~ B-5：rev 的产出者
# ---------------------------------------------------------------------------


async def test_first_development_rev_is_letter_a(db_session, project_id):
    """B-1：开发类目的首个版本 = `A`（不是数字 1）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    version = await _issue(db_session, deliverable, "INTERNAL_REVIEW")

    assert version.rev == "A"
    assert deliverable.current_rev == "A"


async def test_second_development_rev_is_next_letter(db_session, project_id):
    """B-2：开发段按字母递增（A → B）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "INTERNAL_REVIEW")
    version = await _issue(db_session, deliverable, "CUSTOMER_REVIEW")

    assert version.rev == "B"


async def test_development_rev_after_formal_carries_numeric_prefix(db_session, project_id):
    """B-3：正式版之后的内部检查 = `1A`。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")
    version = await _issue(db_session, deliverable, "INTERNAL_REVIEW")

    assert version.rev == "1A"


async def test_information_only_rev_is_marked_and_does_not_consume_number(
    db_session, project_id
):
    """B-4：信息参考版 = `1-INFO`，且**不消费**正式版号。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")
    info = await _issue(db_session, deliverable, "INFORMATION_ONLY")
    assert info.rev == "1-INFO"

    formal = await _issue(db_session, deliverable, "ISSUED_FOR_USE")
    assert formal.rev == "2"


async def test_as_built_uses_numeric_rev(db_session, project_id):
    """B-5：竣工版走**数字** rev（REF-STD-038：as-built = 数字 +1）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")
    version = await _issue(db_session, deliverable, "AS_BUILT")

    assert version.rev == "2"


# ---------------------------------------------------------------------------
# B-6 ~ B-9：版本目的闸
# ---------------------------------------------------------------------------


async def test_void_purpose_cannot_be_issued(db_session, project_id):
    """B-6：作废**不产生版本行**（用户 2026-12-07 裁决 D-1）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable, "VOID")

    assert exc.value.code == "DELIVERABLE_VOID_NOT_ISSUABLE"
    assert exc.value.status == 409
    rows = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == deliverable.deliverable_id
            )
        )
    ).scalars().all()
    assert rows == [], "被拒的签发不许留下版本行"


async def test_purpose_outside_project_allow_list_is_rejected(db_session, project_id):
    """B-7：项目允许目的清单外的目的 ⇒ 409。"""
    await _project_with_config(
        db_session, project_id, allowed_purposes=["ISSUED_FOR_CONSTRUCTION"]
    )
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable, "INTERNAL_REVIEW")

    assert exc.value.code == "VERSION_PURPOSE_NOT_ALLOWED"
    assert exc.value.status == 409


async def test_empty_allow_list_means_unrestricted(db_session, project_id):
    """B-7 的反面：空列表 = **不限制**（不是「什么都不允许」）。"""
    await _project_with_config(db_session, project_id, allowed_purposes=[])
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    version = await _issue(db_session, deliverable, "INTERNAL_REVIEW")

    assert version.rev == "A"


async def test_skip_alpha_versions_rejects_development_purpose(db_session, project_id):
    """B-8：项目跳过开发段 ⇒ 开发类目的签发被拒。"""
    await _project_with_config(db_session, project_id, skip_alpha=True)
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable, "INTERNAL_REVIEW")

    assert exc.value.code == "VERSION_ALPHA_DISABLED"
    assert exc.value.status == 409


async def test_special_suffix_is_applied_to_rev(db_session, project_id):
    """B-9：项目配了特殊后缀 ⇒ 产出的 rev 带后缀。"""
    await _project_with_config(db_session, project_id, special_suffixes=["R"])
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    version = await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    assert version.rev == "1R"


async def test_purpose_gates_do_not_steal_the_existing_error_codes(db_session, project_id):
    """⚠️ **位置就是契约**（`new-guard-must-not-steal-existing-error-code.md`）。

    新闸放在幂等探针**之前** ⇒ ⇒ ⇒ 同参数重复签发会返回**新码**
    ⇒ ⇒ ⇒ 既有前端按 `DELIVERABLE_ALREADY_ISSUED` 分支 ⇒ **契约被破坏**。

    ⇒ ⇒ ⇒ 即便项目的允许列表**不含**这个已签发过的目的，也必须**先**返原码。
    """
    project = await _project_with_config(
        db_session,
        project_id,
        allowed_purposes=["ISSUED_FOR_CONSTRUCTION", "ISSUED_FOR_USE"],
    )
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    # ⚠️ 项目后来把允许列表改成**不含**这个已签发过的目的
    project.version_sequence_allowed_purposes = ["ISSUED_FOR_USE"]
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    assert exc.value.code == "DELIVERABLE_ALREADY_ISSUED", (
        "同参数重复签发必须仍返**原码** ⇒ ⇒ ⇒ 新闸挪到探针之前就破坏了契约"
    )


# ---------------------------------------------------------------------------
# B-10：版本说明
# ---------------------------------------------------------------------------


async def test_version_description_is_copied_to_deliverable(db_session, project_id):
    """B-10：签发时的版本说明落 `deliverables.version_description`（SUP-004 §4.1）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION", description="首版说明")

    assert deliverable.version_description == "首版说明"


async def test_long_version_description_is_truncated_to_column_width(db_session, project_id):
    """⚠️ 列宽 200 ⇒ 超长必须**截断**（PG 上超长会 500）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)

    await _issue(
        db_session, deliverable, "ISSUED_FOR_CONSTRUCTION", description="x" * 500
    )

    assert deliverable.version_description is not None
    assert len(deliverable.version_description) == 200


# ---------------------------------------------------------------------------
# B-11 / B-12：客户批准日期
# ---------------------------------------------------------------------------


async def test_signing_customer_step_records_approval_date(db_session, project_id):
    """B-12：签 CUSTOMER 步骤 ⇒ **自动记**客户批准日期（版本 + 交付物）。"""
    matrix_id = await _matrix(db_session, project_id, steps=_CUSTOMER_STEPS)
    deliverable = await _deliverable(db_session, project_id, matrix_id)
    version = await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")
    designer = uuid.uuid4()

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SIGN",
        actor_user_id=designer,
        actor_role="CUSTOMER",
    )

    assert version.customer_approval_date is not None
    assert deliverable.customer_approval_date == version.customer_approval_date


async def test_approval_is_blocked_without_customer_approval_date(db_session, project_id):
    """B-11：矩阵含**必需** CUSTOMER 步骤却没有客户批准日期 ⇒ 不许批准。"""
    matrix_id = await _matrix(db_session, project_id, steps=_CUSTOMER_STEPS)
    deliverable = await _deliverable(db_session, project_id, matrix_id)
    version = await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    # 客户步骤**跳过**（矩阵允许跳过）⇒ 没有自动记日期
    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SKIP",
        actor_user_id=uuid.uuid4(),
        actor_role="CUSTOMER",
    )

    with pytest.raises(PcsError) as exc:
        await DeliverableService.sign_step(
            db_session,
            deliverable_id=deliverable.deliverable_id,
            version_id=version.version_id,
            step_index=2,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="APPROVER",
        )

    assert exc.value.code == "CUSTOMER_APPROVAL_DATE_REQUIRED"
    assert exc.value.status == 409
    assert deliverable.sign_status == DeliverableSignStatus.PENDING


async def test_approval_passes_once_customer_approval_date_is_recorded(
    db_session, project_id
):
    """B-11 的反面：客户批准日期**有** ⇒ 批准放行。"""
    matrix_id = await _matrix(db_session, project_id, steps=_CUSTOMER_STEPS)
    deliverable = await _deliverable(db_session, project_id, matrix_id)
    version = await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SKIP",
        actor_user_id=uuid.uuid4(),
        actor_role="CUSTOMER",
    )

    # 代录路径（或系统内直签）先记下日期
    version.customer_approval_date = date(2026, 12, 7)
    await db_session.commit()

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=2,
        decision="SIGN",
        actor_user_id=uuid.uuid4(),
        actor_role="APPROVER",
    )

    assert deliverable.sign_status == DeliverableSignStatus.APPROVED


async def test_matrix_without_customer_step_is_not_blocked(db_session, project_id):
    """⚠️ 判据是「**矩阵含** CUSTOMER 步骤」⇒ 内置矩阵（无 CUSTOMER）不受影响。"""
    matrix_id = await _matrix(db_session, project_id, steps=_FORMAL_STEPS)
    deliverable = await _deliverable(db_session, project_id, matrix_id)
    version = await _issue(db_session, deliverable, "ISSUED_FOR_CONSTRUCTION")

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SIGN",
        actor_user_id=uuid.uuid4(),
        actor_role="CHECKER",
    )

    assert deliverable.sign_status == DeliverableSignStatus.APPROVED
