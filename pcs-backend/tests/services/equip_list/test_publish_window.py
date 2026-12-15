"""发布期闸（ADR-0025 · 裁决实施批 D · `TODO-240` Task 1）。

ADR-0025：「设备一览表（EQUIP_LIST）发布时**必须等待 CIA 扫描完成**
或**显式声明接受窗口期**」。

闸的两级（计划 D2）：

| 事实 | 含义 | 处置 |
|---|---|---|
| `actual_data_status == NEED_RECALC` | CIA **连续扫描失败 3 次** ⇒ 数据本身待重算 ⇒ 扫描**不会**自行完成 | **硬阻断**（409）|
| 来源 ∈ {STALE, CHANGE_PENDING, CHANGED} 且设备仍 `CHECKED` | ADR 的「**同步中**」中间态 ⇒ 传播窗口仍开着 | **窗口阻断**（409），除非显式声明接受 |

⚠️ 「同步中」的判据**必须与前端一致**（`EquipmentListPage.tsx` 的 `syncTag`）
⇒ ⇒ ⇒ 两处看的是**同一份事实**（设备自己的 `sign_status` + 来源记录的 `sign_status`）。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.core.errors import PcsError
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList
from app.services.equip_list.publish import (
    WindowAcceptance,
    assert_publish_allowed,
    assess_publish_window,
)

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _make_pump(project_id: uuid.UUID, *, sign_status=RecordSignStatus9.STALE):
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=project_id,
        workspace_id=uuid.uuid4(),
        tag_number="P-1001",
        sign_status=sign_status,
        approval_depth=2,
        basic_info_json={},
        fluid_properties_json={},
        flow_rates_json={},
        suction_calculation_json={},
        discharge_calculation_json={},
        differential_pressure_json={},
        design_pressure_json={},
        power_consumption_json={},
    )


def _make_equipment(
    pump: PumpResult,
    *,
    sign_status=RecordSignStatus9.CHECKED,
    actual_data_status=ActualDataStatus.NOT_ENTERED,
    **overrides,
):
    base = dict(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="PUMP",
        equipment_name=f"E-{pump.tag_number}",
        tag_number=f"E-{pump.tag_number}",
        source_module="PUMP",
        source_record_id=pump.pump_id,
        sign_status=sign_status,
        actual_data_status=actual_data_status,
    )
    base.update(overrides)
    return EquipmentList(**base)


async def _add(db, pump: PumpResult, **eq_kwargs) -> EquipmentList:
    db.add(pump)
    await db.flush()
    eq = _make_equipment(pump, **eq_kwargs)
    db.add(eq)
    await db.flush()
    await db.refresh(eq)
    return eq


# ---------------------------------------------------------------------------
# assess_publish_window
# ---------------------------------------------------------------------------


async def test_空项目_窗口干净(db_session):
    """没有任何设备行 ⇒ 窗口与待重算都是 0。"""
    window = await assess_publish_window(db_session, uuid.uuid4())
    assert window.syncing_count == 0
    assert window.need_recalc_count == 0


@pytest.mark.parametrize(
    "source_status",
    [
        RecordSignStatus9.STALE,
        RecordSignStatus9.CHANGE_PENDING,
        RecordSignStatus9.CHANGED,
    ],
)
async def test_来源已变_设备仍CHECKED_算同步中(db_session, source_status):
    """来源已 STALE/CHANGE_PENDING/CHANGED 且设备仍 CHECKED ⇒ 同步中。"""
    project_id = uuid.uuid4()
    pump = _make_pump(project_id, sign_status=source_status)
    await _add(db_session, pump)

    window = await assess_publish_window(db_session, project_id)
    assert window.syncing_count == 1
    assert len(window.syncing_equipment_ids) == 1


async def test_来源仍CHECKED_不算同步中(db_session):
    """来源未变 ⇒ 没有窗口。"""
    project_id = uuid.uuid4()
    pump = _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED)
    await _add(db_session, pump)

    window = await assess_publish_window(db_session, project_id)
    assert window.syncing_count == 0


async def test_设备自身已非CHECKED_不算同步中(db_session):
    """设备已 STALE（联动已处置）⇒ 不是「同步中」中间态（与前端判据一致）。"""
    project_id = uuid.uuid4()
    pump = _make_pump(project_id, sign_status=RecordSignStatus9.STALE)
    await _add(db_session, pump, sign_status=RecordSignStatus9.STALE)

    window = await assess_publish_window(db_session, project_id)
    assert window.syncing_count == 0


async def test_需重算_单独计数(db_session):
    """`actual_data_status == NEED_RECALC` ⇒ 待重算计数（不是同步中）。"""
    project_id = uuid.uuid4()
    pump = _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED)
    await _add(db_session, pump, actual_data_status=ActualDataStatus.NEED_RECALC)

    window = await assess_publish_window(db_session, project_id)
    assert window.need_recalc_count == 1
    assert window.syncing_count == 0


async def test_跨项目不串(db_session):
    """别的项目的同步中行不影响本项目。"""
    project_id = uuid.uuid4()
    other_id = uuid.uuid4()
    await _add(db_session, _make_pump(other_id))

    window = await assess_publish_window(db_session, project_id)
    assert window.syncing_count == 0


# ---------------------------------------------------------------------------
# assert_publish_allowed
# ---------------------------------------------------------------------------


async def test_窗口干净_放行(db_session):
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED))

    window = await assert_publish_allowed(db_session, project_id, None)
    assert window.syncing_count == 0


async def test_窗口开着_无声明_拒(db_session):
    """窗口开着且没声明 ⇒ 409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN`。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_WINDOW_OPEN"
    assert exc.value.status == 409


async def test_窗口开着_显式声明_放行(db_session):
    """显式声明接受窗口（≤300 秒 + 理由）⇒ 放行。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    window = await assert_publish_allowed(
        db_session,
        project_id,
        WindowAcceptance(window_seconds=120, reason="业主同意带窗口发布"),
    )
    assert window.syncing_count == 1


async def test_窗口开着_声明超上限_拒(db_session):
    """声明的窗口 > 300 秒（ADR 的 ≤5 分钟）⇒ 422。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=301, reason="太久了"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG"
    assert exc.value.status == 422


async def test_窗口开着_声明无理由_拒(db_session):
    """声明没有理由 ⇒ 422（不接受「无理由接受陈旧数据」）。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session, project_id, WindowAcceptance(window_seconds=60, reason="  ")
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID"
    assert exc.value.status == 422


async def test_需重算_硬阻断_声明窗口也不放行(db_session):
    """`NEED_RECALC` 是**硬阻断** ⇒ 声明窗口也救不了（数据本身待重算）。"""
    project_id = uuid.uuid4()
    await _add(
        db_session,
        _make_pump(project_id),
        actual_data_status=ActualDataStatus.NEED_RECALC,
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=60, reason="接受"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_RECALC_REQUIRED"
    assert exc.value.status == 409
