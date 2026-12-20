"""追加式重算的内容哈希恢复（批 6 · TODO-342/343 · 裁决 A 口径）。

- 新计算结果落库时，用新内容哈希与同项目 + 同逻辑键（位号 / line_no）的旧
  `STALE` 记录旧基线比对 ⇒ 相同恢复旧记录（含设备联动），不同保持 `STALE`。
- 原地重算：`STALE` 记录的旧基线内容哈希 == 新内容哈希 ⇒ 恢复；不同 ⇒ 留
  `STALE` 且后续扫描不得再把它拉回（带 `content_hash` 的基线不是恢复依据）。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList

pytestmark = pytest.mark.asyncio


def _make_pump(
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    sign_status: RecordSignStatus9,
    basic_info_json: dict | None = None,
) -> PumpResult:
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag_number,
        sign_status=sign_status,
        approval_depth=2,
        basic_info_json=basic_info_json or {},
        fluid_properties_json={},
        flow_rates_json={},
        suction_calculation_json={},
        discharge_calculation_json={},
        differential_pressure_json={},
        design_pressure_json={},
        power_consumption_json={},
    )


def _make_equipment(pump: PumpResult, *, sign_status: RecordSignStatus9) -> EquipmentList:
    return EquipmentList(
        equipment_id=uuid.uuid4(),
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="PUMP",
        equipment_name=f"E-{pump.tag_number}",
        tag_number=f"E-{pump.tag_number}",
        source_module="PUMP",
        source_record_id=pump.pump_id,
        equipment_status="N",
        sign_status=sign_status,
    )


async def _finalize(db_session, pump: PumpResult) -> None:
    from app.services.calc_lineage import finalize_calc_record

    await finalize_calc_record(
        db_session,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db_session.flush()


async def _sign_status(db_session, record) -> str:
    from app.models.calc import PumpResult as _Pump
    from app.models.equipment import EquipmentList as _Eq

    model = _Pump if isinstance(record, _Pump) else _Eq
    pk_col = (
        _Pump.pump_id if model is _Pump else _Eq.equipment_id
    )
    row = await db_session.get(model, getattr(record, pk_col.key))
    assert row is not None
    return row.sign_status.value


async def test_new_row_same_content_recovers_old_stale_and_device(db_session):
    """新行内容 == 旧 STALE 基线 ⇒ 旧记录与设备都回 `CHECKED`。"""
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    old = _make_pump(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="P-100",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(old)
    await _finalize(db_session, old)
    old.sign_status = RecordSignStatus9.STALE
    eq = _make_equipment(old, sign_status=RecordSignStatus9.STALE)
    db_session.add(eq)
    await db_session.flush()

    new = _make_pump(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="P-100",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(new)
    await _finalize(db_session, new)

    assert await _sign_status(db_session, old) == RecordSignStatus9.CHECKED.value
    assert await _sign_status(db_session, eq) == RecordSignStatus9.CHECKED.value
    assert eq.equipment_status == "N"


async def test_new_row_changed_content_keeps_old_stale(db_session):
    """新行内容 != 旧 STALE 基线 ⇒ 旧记录与设备都保持 `STALE`。"""
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    old = _make_pump(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="P-200",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(old)
    await _finalize(db_session, old)
    old.sign_status = RecordSignStatus9.STALE
    eq = _make_equipment(old, sign_status=RecordSignStatus9.STALE)
    db_session.add(eq)
    await db_session.flush()

    new = _make_pump(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="P-200",
        sign_status=RecordSignStatus9.CHECKED,
        basic_info_json={"changed": True},
    )
    db_session.add(new)
    await _finalize(db_session, new)

    assert await _sign_status(db_session, old) == RecordSignStatus9.STALE.value
    assert await _sign_status(db_session, eq) == RecordSignStatus9.STALE.value


async def test_in_place_recalc_same_content_recovers(db_session):
    """原地重算且内容不变 ⇒ 旧记录恢复 `CHECKED`。"""
    pump = _make_pump(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-300",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(pump)
    await _finalize(db_session, pump)
    pump.sign_status = RecordSignStatus9.STALE
    await db_session.flush()

    await _finalize(db_session, pump)

    assert await _sign_status(db_session, pump) == RecordSignStatus9.CHECKED.value


async def test_in_place_recalc_changed_content_stays_stale_and_scan_skips(
    db_session,
):
    """原地重算内容变了 ⇒ 保持 `STALE`；后续扫描不得按旧口径误恢复。"""
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-400",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(pump)
    await _finalize(db_session, pump)
    pump.sign_status = RecordSignStatus9.STALE
    pump.basic_info_json = {"changed": True}
    await db_session.flush()

    await _finalize(db_session, pump)
    assert await _sign_status(db_session, pump) == RecordSignStatus9.STALE.value

    await CIAEngine(db_session).scan_stale()
    assert await _sign_status(db_session, pump) == RecordSignStatus9.STALE.value


async def test_auto_recover_publishes_notifications_after_commit(
    db_session, monkeypatch
) -> None:
    """自动恢复产生的 NEED_RECALC 通知经 pending 透传，提交后才 publish（#26）。"""
    import asyncio

    from app.core.enums import NotificationKind
    from app.schemas.notification import NotificationPayload
    from app.services.calc_lineage import finalize_calc_record
    from app.services.cia_engine import CIAEngine

    payload = NotificationPayload.from_detail(
        recipient_id=uuid.uuid4(),
        kind=NotificationKind.EQUIPMENT_NEED_RECALC,
        title="需要重算",
        body="设备连续失败",
    )

    async def fake_auto_recover(self, record, cls):
        self._pending_notifications.append(payload)
        return True

    published: list = []

    async def fake_publish(pending):
        published.append(list(pending))

    import app.services.notifications.notify as notify_mod

    monkeypatch.setattr(CIAEngine, "_auto_recover", fake_auto_recover)
    monkeypatch.setattr(notify_mod, "publish", fake_publish)

    pump = _make_pump(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-500",
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(pump)
    await finalize_calc_record(
        db_session,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db_session.flush()
    pump.sign_status = RecordSignStatus9.STALE
    await db_session.flush()

    pending = await finalize_calc_record(
        db_session,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    assert pending == [payload]
    assert published == []

    await db_session.commit()
    for _ in range(5):
        await asyncio.sleep(0)
    assert published == [[payload]]
