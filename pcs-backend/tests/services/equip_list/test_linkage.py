"""设备联动清扫（ADR-0025 · 裁决实施批 C · `TODO-238` Task 3）。

## 为什么有这个文件

ADR-0025 承诺「设备联动最终一致性窗口 ≤ 5 分钟」⇒ ⇒ ⇒ 需要一轮**周期性的**
「来源 ↔ 设备」状态对齐清扫 ⇒ ⇒ ⇒ 而此前 cron **只调 `scan_stale`**
⇒ ⇒ ⇒ 那个窗口是**空的**。

## 规则（SPEC P7 §4.3「状态联动」）

| 来源状态 | 设备动作 |
|---|---|
| `STALE` / `CHANGED` | 设备 `CHECKED` ⇒ 标 `STALE` |
| `CHANGE_PENDING` | 不动（设备数据仍与来源一致 ⇒ 前端「同步中」标记正确） |
| `OBSOLETE` | 不动（FSM 里 `OBSOLETE` 是终态 ⇒ 自动置位不可逆） |
| `CHECKED` | 不动（联动**不自动恢复**） |
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList
from app.services.equip_list.linkage import sync_equipment_sources

pytestmark = pytest.mark.asyncio


def _make_pump(**overrides) -> PumpResult:
    base = dict(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-1001",
        sign_status=RecordSignStatus9.STALE,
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
    base.update(overrides)
    return PumpResult(**base)


def _make_equipment(pump: PumpResult, **overrides) -> EquipmentList:
    base = dict(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="PUMP",
        equipment_name=f"E-{pump.tag_number}",
        tag_number=f"E-{pump.tag_number}",
        source_module="PUMP",
        source_record_id=pump.pump_id,
        sign_status=RecordSignStatus9.CHECKED,
    )
    base.update(overrides)
    return EquipmentList(**base)


@pytest_asyncio.fixture
async def pump_and_equipment(db_session):
    """来源 PUMP（STALE）+ 一台 CHECKED 的设备。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump)
    db_session.add(eq)
    await db_session.flush()
    await db_session.refresh(eq)
    return pump, eq


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


async def test_来源STALE_设备被联动为STALE(db_session, pump_and_equipment):
    """来源 STALE ⇒ 设备 CHECKED ⇒ MARK_STALE ⇒ STALE。"""
    pump, eq = pump_and_equipment

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


async def test_来源CHANGED_设备被联动为STALE(db_session, pump_and_equipment):
    """来源 CHANGED（数据已变）⇒ 同样要联动。"""
    pump, eq = pump_and_equipment
    pump.sign_status = RecordSignStatus9.CHANGED
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


@pytest.mark.parametrize(
    "source_status",
    [
        RecordSignStatus9.CHECKED,
        RecordSignStatus9.CHANGE_PENDING,
        RecordSignStatus9.OBSOLETE,
    ],
)
async def test_来源非陈旧_设备不动(db_session, pump_and_equipment, source_status):
    """来源 CHECKED / CHANGE_PENDING / OBSOLETE ⇒ 设备**不动**。"""
    pump, eq = pump_and_equipment
    pump.sign_status = source_status
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_设备本身非CHECKED_不动(db_session, pump_and_equipment):
    """设备不在 CHECKED（DRAFT）⇒ 清扫不碰它（也不计数失败）。"""
    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.DRAFT
    assert eq.actual_data_status == "NOT_ENTERED"


async def test_来源记录缺失_设备不动(db_session, pump_and_equipment):
    """来源记录查不到（已删）⇒ 设备不动（不炸）。"""
    pump, eq = pump_and_equipment
    pump_id = pump.pump_id
    await db_session.delete(pump)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_非已知模块的设备不被牵连(db_session, pump_and_equipment):
    """source_module 不在真相源内的设备行 ⇒ 不牵连（不炸）。"""
    pump, eq = pump_and_equipment
    eq.source_module = "OTHER"
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_空库_清扫无事可做(db_session):
    """没有任何设备行 ⇒ 0 标记。"""
    result = await sync_equipment_sources(db_session)
    assert result["marked"] == 0
    assert result["sources"] == 0
