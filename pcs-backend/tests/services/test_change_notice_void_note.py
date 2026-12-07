"""作废附记（批 I · TODO-256 · 用户 2026-12-07 裁决 **D-1**）。

## 为什么要有这一列

D-1 裁的是「**作废不产生 X 版**」⇒ ⇒ ⇒ 撤销一件事在版本历史里**不留痕**
⇒ ⇒ ⇒ 「为什么这张单作废了」只剩 `audit_logs` 里的**机器可读**记录
⇒ ⇒ ⇒ 人要看懂「作废原因 / 谁作废的 / 什么时候」得翻审计日志。

⇒ ⇒ ⇒ `deliverables.void_note` 存**给人看的那一份**（原因 + 操作人 + 时间）。

⚠️ **不产生版本行**是 D-1 的**另一半**（另一半由 `issue` 拒 `VOID` 目的实现
⇒ 见 `tests/services/test_deliverable_version_sequence_batch_i.py`）。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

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


async def _notice(
    db: AsyncSession, project_id: uuid.UUID
) -> tuple[Deliverable, uuid.UUID]:
    """一张**开着**的变更单（交付物 + 版本行 + 记录绑定）。"""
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
    deliverable = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CHANGE_NOTICE",
        scope_type="CUSTOM",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=f"CN-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="变更单",
        current_rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        sign_status=DeliverableSignStatus.PENDING,
    )
    db.add(deliverable)
    await db.flush()
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        version_description="变更单版本",
        record_snapshot_json={"record_count": 1},
        signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    record_id = uuid.uuid4()
    db.add(
        DeliverableRecordBinding(
            deliverable_version_id=version.version_id,
            record_type=_RECORD_TYPE,
            record_id=record_id,
            record_hash="h",
            old_record_hash_before_change="h0",
        )
    )
    await db.flush()
    return deliverable, record_id


async def test_cancel_writes_void_note(db_session, project_id):
    """作废 ⇒ `deliverables.void_note` 写下「原因 + 操作人 + 时间」。"""
    deliverable, record_id = await _notice(db_session, project_id)
    actor = uuid.uuid4()

    await ChangeNoticeService.cancel_change_notice(
        db_session,
        record_type=_RECORD_TYPE,
        record_id=record_id,
        actor_user_id=actor,
        reason="客户取消该变更",
    )

    note = deliverable.void_note
    assert note is not None, "作废必须留下**给人看**的附记"
    assert "客户取消该变更" in note
    assert str(actor) in note


async def test_cancel_leaves_no_new_version_row(db_session, project_id):
    """⚠️ D-1 的另一半：作废**不产生版本行**（版本数不变）。"""
    deliverable, record_id = await _notice(db_session, project_id)

    async def _version_count() -> int:
        return int(
            await db_session.scalar(
                select(func.count())
                .select_from(DeliverableVersion)
                .where(
                    DeliverableVersion.deliverable_id == deliverable.deliverable_id
                )
            )
        )

    before = await _version_count()

    await ChangeNoticeService.cancel_change_notice(
        db_session,
        record_type=_RECORD_TYPE,
        record_id=record_id,
        actor_user_id=uuid.uuid4(),
        reason="作废",
    )

    assert await _version_count() == before
    assert deliverable.sign_status == DeliverableSignStatus.OBSOLETE
