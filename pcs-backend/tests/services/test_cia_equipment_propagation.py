"""CIA → 设备联动传播（ADR-0025 · 裁决实施批 C · `TODO-238` Task 2）。

## 覆盖

- 传播按**真相源**（`source_modules`）路由到 8 个模块
  —— 此前 `propagate_to_equipment` 只认 `PipingResult` ⇒ 而设备行的
  `source_module` 只可能是那 8 个模块 ⇒ ⇒ ⇒ 传播**恒返回 0**。
- 模块不匹配的设备**不被牵连**。
- 设备已在 {STALE / CHANGE_PENDING / CHANGED / OBSOLETE} ⇒ **空操作**
  （不算失败 —— 设备已不在当前态，无需再处置）。
- **连续扫描失败 3 次** ⇒ `actual_data_status=NEED_RECALC`
  —— 计数持久化在 `audit_logs`（ADR-0025「零 Schema 变更」⇒ 不加列）。
- **成功一次 ⇒ 连续计数复位**。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.enums import ActualDataStatus, AuditAction, RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList
from app.models.system import AuditLog
from app.services.cia_engine import CIAEngine

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------


def _make_pump(**overrides) -> PumpResult:
    base = dict(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-1001",
        sign_status=RecordSignStatus9.CHECKED,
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
    """一个 PUMP 来源 + 一台已 CHECKED 的设备（source_module='PUMP'）。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump)
    db_session.add(eq)
    await db_session.flush()
    await db_session.refresh(eq)
    return pump, eq


async def _cia_audits(db, equipment_id: uuid.UUID) -> list[AuditLog]:
    rows = (
        await db.execute(
            select(AuditLog)
            .where(
                AuditLog.action == AuditAction.CIA_NOTIFIED.value,
                AuditLog.resource_type == "equipment_list",
                AuditLog.resource_id == str(equipment_id),
            )
        )
    ).scalars().all()
    # ⚠️ **按 `seq` 排**（不按 `occurred_at`）：同一事务内时间戳相同（PG 事务
    # 时间戳 / SQLite 秒级）⇒ ⇒ ⇒ 按时间排等于按插入顺序 ⇒ ⇒ ⇒ 理论 flaky。
    return sorted(
        rows, key=lambda r: (r.detail_json or {}).get("seq", 0)
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


async def test_真模块_传播命中_设备变STALE(db_session, pump_and_equipment):
    """PUMP 来源 STALE ⇒ 设备被状态机标 STALE（ADR-0025 的联动本体）。"""
    pump, eq = pump_and_equipment

    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 1
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE
    # 成功不写失败审计（无失败 ⇒ 无 SCAN_FAILED 行）
    assert await _cia_audits(db_session, eq.equipment_id) == []


async def test_模块不匹配的设备不被牵连(db_session, pump_and_equipment):
    """设备行的 source_module 与来源模块不一致 ⇒ 传播命中 0 台。"""
    pump, eq = pump_and_equipment
    eq.source_module = "VESSEL"
    await db_session.flush()

    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_未知记录类型返回0(db_session):
    """不在真相源内的记录类型 ⇒ 传播 0（不抛）。"""
    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="FlashResult", record_id=uuid.uuid4()
    )
    assert n == 0


async def test_来源记录不存在返回0(db_session, pump_and_equipment):
    """来源记录查不到 ⇒ 传播 0（不抛）。"""
    _, eq = pump_and_equipment
    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=uuid.uuid4()
    )
    assert n == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_设备已在STALE_算空操作_不算失败(db_session, pump_and_equipment):
    """设备已是 STALE ⇒ 空操作（不重复标记、不写失败审计）。"""
    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.STALE
    await db_session.flush()

    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 0
    assert await _cia_audits(db_session, eq.equipment_id) == []


async def test_连续失败三次_置NEED_RECALC(db_session, pump_and_equipment):
    """设备在 DRAFT ⇒ 状态机拒绝 MARK_STALE ⇒ 连续 3 次失败 ⇒ NEED_RECALC。"""
    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()

    engine = CIAEngine(db_session)
    for _ in range(3):
        await engine.propagate_to_equipment(
            record_type="PumpResult", record_id=pump.pump_id
        )

    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NEED_RECALC.value

    audits = await _cia_audits(db_session, eq.equipment_id)
    assert [a.detail_json["reason"] for a in audits] == ["SCAN_FAILED"] * 3
    assert [a.detail_json["scan_attempts"] for a in audits] == [1, 2, 3]


async def test_连续失败两次_不置NEED_RECALC(db_session, pump_and_equipment):
    """失败 2 次 ⇒ 不置 NEED_RECALC（阈值是 3）。"""
    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()

    engine = CIAEngine(db_session)
    for _ in range(2):
        await engine.propagate_to_equipment(
            record_type="PumpResult", record_id=pump.pump_id
        )

    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NOT_ENTERED.value
    audits = await _cia_audits(db_session, eq.equipment_id)
    assert [a.detail_json["scan_attempts"] for a in audits] == [1, 2]


async def test_联动抛非预期异常_算扫描失败_连续三次置NEED_RECALC(
    db_session, pump_and_equipment, monkeypatch
):
    """联动过程抛**非预期异常** ⇒ 算「扫描失败」⇒ 连续 3 次 ⇒ NEED_RECALC。

    ⚠️ 此前 `propagate_equipment_rows` 把异常**吞掉**（记日志后 `continue`）
    ⇒ ⇒ ⇒ **不写失败审计** ⇒ ⇒ ⇒ 而清扫路径只选 `CHECKED` 的设备行
    ⇒ ⇒ ⇒ 状态机不会拒绝 ⇒ ⇒ ⇒ **唯一能产生「扫描失败」的场合就是异常**
    ⇒ ⇒ ⇒ 于是 ADR-0025「扫描失败 3 次 ⇒ NEED_RECALC」在生产上**永不触发**。
    """
    pump, eq = pump_and_equipment

    async def _boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(CIAEngine, "_mark_stale", _boom)

    engine = CIAEngine(db_session)
    for _ in range(3):
        await engine.propagate_to_equipment(
            record_type="PumpResult", record_id=pump.pump_id
        )

    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NEED_RECALC.value
    audits = await _cia_audits(db_session, eq.equipment_id)
    assert [a.detail_json["scan_attempts"] for a in audits] == [1, 2, 3]


async def test_成功一次_连续计数复位(db_session, pump_and_equipment):
    """失败 1 次 → 成功 1 次 → 再失败 ⇒ 计数**复位**为 1（不是 2）。"""
    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()

    engine = CIAEngine(db_session)
    await engine.propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )

    # 设备被人工置回 CHECKED ⇒ 下一次传播成功
    eq.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()
    n = await engine.propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 1

    # 再失败一次 ⇒ 计数复位（scan_attempts == 1，而不是 2）
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()
    await engine.propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )

    audits = await _cia_audits(db_session, eq.equipment_id)
    failures = [a for a in audits if a.detail_json["reason"] == "SCAN_FAILED"]
    assert [a.detail_json["scan_attempts"] for a in failures] == [1, 1]
    # 成功那一次也留痕（PROPAGATED）⇒ 计数复位可审计
    assert any(a.detail_json["reason"] == "PROPAGATED" for a in audits)
    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NOT_ENTERED.value


async def test_连续失败三次_记告警日志(db_session, pump_and_equipment, caplog):
    """ADR-0025 的「+ **告警**」⇒ 达阈值时必须留一条 **WARNING** 日志。

    ⚠️ 评审 I7：此前只落了 `actual_data_status` + 审计行 ⇒ **没有任何告警**
    ⇒ ⇒ ⇒ 运维看不到「哪台设备的数据需要重算」。
    """
    import logging

    pump, eq = pump_and_equipment
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()

    engine = CIAEngine(db_session)
    with caplog.at_level(logging.WARNING, logger="app.services.cia_engine"):
        for _ in range(3):
            await engine.propagate_to_equipment(
                record_type="PumpResult", record_id=pump.pump_id
            )

    warns = [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
    assert any("需重算" in m for m in warns), warns
