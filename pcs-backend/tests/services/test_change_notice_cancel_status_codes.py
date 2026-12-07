"""作废变更单的**报错口径**（批 F · 用户裁决「统一成 409」）。

## 口径（裁决后）

| 情形 | 码 |
|---|---|
| 该记录**从来没有**变更单 | **404** `CHANGE_NOTICE_NOT_FOUND`（真·不存在）|
| 有变更单但**已关闭**（APPROVED / OBSOLETE）| **409** `CHANGE_NOTICE_ALREADY_CLOSED` |
| **竞态窗口**（探针说开着、锁定后被关掉）| **409** `CHANGE_NOTICE_ALREADY_CLOSED` |

⚠️ 批 E 之前「已关闭」走 **404** ⇒ ⇒ ⇒ 与竞态**不同形** ⇒ ⇒ ⇒ 用户要记两套码
⇒ ⇒ ⇒ 本批把「已关闭」并到 409 ⇒ ⇒ ⇒ **404 只剩「从来没有」这一种**。

## 为什么 404 不能全砍成 409

「从来没有单」与「有单但已关」是**两件事** ⇒ ⇒ ⇒ 404 保留给前者
⇒ ⇒ ⇒ 否则 `CHANGE_NOTICE_NOT_FOUND` 变成死码，且「不存在」与「已关闭」混成一种。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.services.change_notice_service import ChangeNoticeService

pytestmark = pytest.mark.asyncio

_RECORD_TYPE = "PIPE_RESULT"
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


async def _notice(
    db: AsyncSession,
    project_id: uuid.UUID,
    matrix_id: uuid.UUID,
    *,
    sign_status: DeliverableSignStatus,
    record_id: uuid.UUID | None = None,
) -> tuple[Deliverable, uuid.UUID]:
    """一张变更单（交付物 + 版本行 + 记录绑定）。

    ⚠️ `cancel_change_notice` 按 **binding** 找单 ⇒ 必须有绑定行。
    """
    deliverable = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type="CHANGE_NOTICE",
        scope_type="CUSTOM",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=f"CN-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="变更单",
        current_rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        sign_status=sign_status,
    )
    db.add(deliverable)
    await db.flush()
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        version_description="变更单版本",
        record_snapshot_json={"record_count": 1},
        signature_summary_json={"matrix_id": str(matrix_id), "steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    rid = record_id or uuid.uuid4()
    db.add(
        DeliverableRecordBinding(
            deliverable_version_id=version.version_id,
            record_type=_RECORD_TYPE,
            record_id=rid,
            record_hash="h",
            old_record_hash_before_change="h0",
        )
    )
    await db.flush()
    return deliverable, rid


async def test_cancel_without_any_notice_returns_404(db_session, project_id):
    """该记录**从来没有**变更单 ⇒ 404（真·不存在）。"""
    await _matrix(db_session, project_id)
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await ChangeNoticeService.cancel_change_notice(
            db_session,
            record_type=_RECORD_TYPE,
            record_id=uuid.uuid4(),
            actor_user_id=uuid.uuid4(),
            reason="没有单可作废",
        )

    assert exc.value.code == "CHANGE_NOTICE_NOT_FOUND"
    assert exc.value.status == 404


@pytest.mark.parametrize(
    "closed_status",
    [DeliverableSignStatus.APPROVED, DeliverableSignStatus.OBSOLETE],
)
async def test_cancel_of_an_already_closed_notice_returns_409(
    db_session, project_id, closed_status
):
    """有单但**已关闭** ⇒ **409**（与竞态窗口**同一码**）。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable, record_id = await _notice(
        db_session, project_id, matrix_id, sign_status=closed_status
    )
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await ChangeNoticeService.cancel_change_notice(
            db_session,
            record_type=_RECORD_TYPE,
            record_id=record_id,
            actor_user_id=uuid.uuid4(),
            reason="想作废一张已关闭的单",
        )

    assert exc.value.code == "CHANGE_NOTICE_ALREADY_CLOSED", (
        f"已关闭的单应报 409（实际 {exc.value.code}:{exc.value.status}）⇒ ⇒ ⇒ "
        f"口径与「竞态窗口」不一致"
    )
    assert exc.value.status == 409
    assert deliverable.doc_no in exc.value.message, (
        f"409 消息里应带上是哪张单（实际 {exc.value.message!r}）"
    )

    # ⚠️ **不许**改状态（本次作废不生效）
    await db_session.refresh(deliverable)
    assert deliverable.sign_status == closed_status


async def test_an_old_closed_notice_does_not_block_cancelling_the_open_one(
    db_session, project_id
):
    """**已关闭的旧单** + **开着的单**（同一记录）⇒ 只能作废**开着的那张**。

    ⚠️ 否则「补查已关闭的单」会把「有旧单」误判成「已关闭」⇒ ⇒ ⇒
    ⇒ ⇒ 明明有开着的单却报 409 ⇒ ⇒ ⇒ 用户**没法作废**。
    """
    matrix_id = await _matrix(db_session, project_id)
    record_id = uuid.uuid4()
    old_closed, _rid = await _notice(
        db_session,
        project_id,
        matrix_id,
        sign_status=DeliverableSignStatus.APPROVED,
        record_id=record_id,
    )
    open_notice, _rid = await _notice(
        db_session,
        project_id,
        matrix_id,
        sign_status=DeliverableSignStatus.PENDING,
        record_id=record_id,
    )
    await db_session.commit()

    result = await ChangeNoticeService.cancel_change_notice(
        db_session,
        record_type=_RECORD_TYPE,
        record_id=record_id,
        actor_user_id=uuid.uuid4(),
        reason="作废开着的那张",
    )

    assert result["deliverable_id"] == str(open_notice.deliverable_id)
    await db_session.refresh(open_notice)
    await db_session.refresh(old_closed)
    assert open_notice.sign_status == DeliverableSignStatus.OBSOLETE
    assert old_closed.sign_status == DeliverableSignStatus.APPROVED
