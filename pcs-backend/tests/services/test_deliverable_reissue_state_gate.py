"""`issue` 的**状态闸** —— 已批准 / 已作废的交付物**不再签发新版本**
（TODO-252）。

## 断什么（**单请求内的逻辑洞**，不是竞态）

`issue` 的幂等闸只问「有没有**同 version_purpose** 的版本」⇒ ⇒ ⇒ 换
**另一个**版本目的（`ISSUED_FOR_CONSTRUCTION` → `AS_BUILT`）闸**不命中**
⇒ ⇒ ⇒ 而 `create_version_row` **无条件**把 `sign_status` 写成 `PENDING`
⇒ ⇒ ⇒ **已批准的交付物被降回「签署中」**
⇒ ⇒ ⇒ 而它的绑定记录早已被 `close_on_approved` 关成 `CHECKED`
⇒ ⇒ ⇒ ⇒ **单与记录对不上**（单在签、记录已生效）。

⚠️ **行锁挡不住这个**：批 E 的 D 行锁只消除**交错**，消除不了**次序错误**
⇒ ⇒ ⇒ 只能靠**闸**。

## 三层断言（缺一层 ⇒ 「把闸删了」仍可能全绿）

① **闸真的拦**（APPROVED / OBSOLETE ⇒ 409 `DELIVERABLE_NOT_REISSUABLE`）
   —— 且**不留版本行**、**不改状态**（半途而废比不拦更坏）；
② **既有契约零变化**（同目的重复签发仍返回**原码**
   `DELIVERABLE_ALREADY_ISSUED`）⇒ ⇒ ⇒ 闸**放在幂等探针之后**才有这条；
③ **闸不许过拦**（DRAFT 仍可签发 · PENDING + 另一个目的仍可签发 ·
   退回成 DRAFT 后仍可再签发）⇒ ⇒ ⇒ 闸只挡**终态**。

⚠️ **本文件是 service 层**（默认车道 · 内存 SQLite）⇒ ⇒ ⇒ 不需要真 PG。
"""
from __future__ import annotations

import uuid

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
from app.services.deliverable_service import DeliverableService

pytestmark = pytest.mark.asyncio

_STEPS = [
    {
        "step_order": 1,
        "sign_role": "DESIGNER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    }
]


async def _matrix(db: AsyncSession, project_id: uuid.UUID) -> uuid.UUID:
    """签署矩阵 + 项目绑定（`issue` 的 `_assert_matrix_bound` 要它）。"""
    matrix = SignatureMatrix(
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=_STEPS,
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
    db: AsyncSession,
    project_id: uuid.UUID,
    matrix_id: uuid.UUID,
    *,
    sign_status: DeliverableSignStatus = DeliverableSignStatus.DRAFT,
    version_purpose: str = "ISSUED_FOR_CONSTRUCTION",
) -> Deliverable:
    """一张交付物（`current_rev='0'` = 草稿位 · 尚无版本行）。"""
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
        version_purpose=version_purpose,
        sign_status=sign_status,
    )
    db.add(deliverable)
    await db.flush()
    return deliverable


async def _existing_version(
    db: AsyncSession,
    deliverable_id: uuid.UUID,
    *,
    rev: str = "1",
    version_purpose: str = "ISSUED_FOR_CONSTRUCTION",
) -> DeliverableVersion:
    """一条**已存在的版本行**（用来造「幂等探针命中」的前置）。"""
    version = DeliverableVersion(
        deliverable_id=deliverable_id,
        rev=rev,
        version_purpose=version_purpose,
        version_description=f"已有版本 rev={rev}",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    return version


async def _issue(
    db: AsyncSession, deliverable_id: uuid.UUID, version_purpose: str
) -> DeliverableVersion:
    return await DeliverableService.issue(
        db,
        deliverable_id=deliverable_id,
        version_purpose=version_purpose,
        actor_user_id=uuid.uuid4(),
    )


# ---------------------------------------------------------------------------
# ① 闸真的拦（APPROVED / OBSOLETE）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "terminal",
    [DeliverableSignStatus.APPROVED, DeliverableSignStatus.OBSOLETE],
)
async def test_issue_rejects_on_terminal_sign_status(
    db_session, project_id, terminal
):
    """⚠️ **已批准 / 已作废** ⇒ 409 `DELIVERABLE_NOT_REISSUABLE`。

    ⚠️ 用**另一个**版本目的发起（`AS_BUILT`）⇒ ⇒ ⇒ 这样**幂等闸不命中**
    ⇒ ⇒ ⇒ 拦得住的**只有**状态闸 ⇒ ⇒ ⇒ 否则本用例是假绿。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(
        db_session, project_id, matrix_id, sign_status=terminal
    )
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable.deliverable_id, "AS_BUILT")

    assert exc.value.code == "DELIVERABLE_NOT_REISSUABLE", exc.value.code
    assert exc.value.status == 409, exc.value.status


@pytest.mark.parametrize(
    "terminal",
    [DeliverableSignStatus.APPROVED, DeliverableSignStatus.OBSOLETE],
)
async def test_rejected_issue_leaves_no_trace(
    db_session, project_id, terminal
):
    """⚠️ 被拒的签发 ⇒ **不留版本行**、**不改交付物状态**。

    ⚠️ 「半途而废」比「不拦」更坏：留下版本行 ⇒ 交付物说「已签发 rev 1」
    而状态还停在 APPROVED ⇒ ⇒ ⇒ 单与版本历史对不上。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(
        db_session, project_id, matrix_id, sign_status=terminal
    )
    deliverable_id = deliverable.deliverable_id
    await db_session.commit()

    with pytest.raises(PcsError):
        await _issue(db_session, deliverable_id, "AS_BUILT")
    await db_session.rollback()

    versions = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == deliverable_id
            )
        )
    ).scalars().all()
    assert versions == [], f"被拒的签发仍留下了版本行：{[v.rev for v in versions]}"

    fresh = await db_session.get(Deliverable, deliverable_id)
    assert fresh is not None
    assert fresh.sign_status == terminal, (
        f"被拒的签发改了状态（{fresh.sign_status}）⇒ ⇒ ⇒ 闸是**半途**生效的"
    )
    assert fresh.current_rev == "0", "被拒的签发推进了 current_rev"


# ---------------------------------------------------------------------------
# ② 既有契约零变化（闸在幂等探针**之后**）
# ---------------------------------------------------------------------------


async def test_same_purpose_on_approved_still_returns_the_original_code(
    db_session, project_id
):
    """⚠️ **同目的**重复签发 ⇒ 仍返回 **`DELIVERABLE_ALREADY_ISSUED`**
    （不是新码）⇒ ⇒ ⇒ 既有契约**零变化**。

    ⚠️ 这条由「闸放在幂等探针之后」保证 ⇒ ⇒ ⇒ 若把闸**前移**
    ⇒ ⇒ ⇒ 老调用方看到的 code 变了 ⇒ ⇒ ⇒ **破坏性变更**。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(
        db_session, project_id, matrix_id, sign_status=DeliverableSignStatus.APPROVED
    )
    await _existing_version(db_session, deliverable.deliverable_id)
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await _issue(db_session, deliverable.deliverable_id, "ISSUED_FOR_CONSTRUCTION")

    assert exc.value.code == "DELIVERABLE_ALREADY_ISSUED", exc.value.code
    assert exc.value.status == 409, exc.value.status


# ---------------------------------------------------------------------------
# ③ 闸不许过拦
# ---------------------------------------------------------------------------


async def test_draft_can_still_be_issued(db_session, project_id):
    """⚠️ **草稿态**照常签发（闸只挡**终态**）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(db_session, project_id, matrix_id)
    await db_session.commit()

    version = await _issue(
        db_session, deliverable.deliverable_id, "ISSUED_FOR_CONSTRUCTION"
    )

    assert version.rev == "1"
    fresh = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert fresh is not None
    assert fresh.sign_status == DeliverableSignStatus.PENDING
    assert fresh.current_rev == "1"


async def test_pending_can_still_issue_another_purpose(db_session, project_id):
    """⚠️ **签署中**再签发**另一个版本目的** ⇒ 仍合法（rev 递增）。

    ⚠️ 「不同版本目的 = 不同版本 ⇒ rev 递增」是**既定语义**
    （`tests/api/v1/test_deliverable_issue.py::test_second_purpose_gets_rev_two`）
    ⇒ ⇒ ⇒ 闸**不许**把 PENDING 一起挡掉。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(
        db_session, project_id, matrix_id, sign_status=DeliverableSignStatus.PENDING
    )
    await _existing_version(db_session, deliverable.deliverable_id)
    await db_session.commit()

    version = await _issue(db_session, deliverable.deliverable_id, "AS_BUILT")

    assert version.rev == "2", "PENDING + 另一个目的必须仍能签发"


async def test_returned_to_draft_can_be_reissued(db_session, project_id):
    """⚠️ **退回成 DRAFT** 后必须能**再签发**同一目的。

    ⚠️ 这是既有语义（`issue` 的幂等判据 =「有**未退回**的版本」）
    ⇒ ⇒ ⇒ 闸不许把这条路堵死 ⇒ ⇒ ⇒ 否则变更单被驳回一次就**永久卡死**。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _deliverable(
        db_session, project_id, matrix_id, sign_status=DeliverableSignStatus.DRAFT
    )
    await _existing_version(db_session, deliverable.deliverable_id)
    await db_session.commit()

    version = await _issue(
        db_session, deliverable.deliverable_id, "ISSUED_FOR_CONSTRUCTION"
    )

    assert version.rev == "2", "退回后必须能再签发（rev 递增）"
