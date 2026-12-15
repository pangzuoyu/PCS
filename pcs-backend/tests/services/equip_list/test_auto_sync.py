"""自动同步接线（SPEC P9 §3.2.5「CHECKED 触发同步的总开关」· `TODO-238` Task 4）。

## 为什么有这个文件

SPEC P9 §3.2.5 列了「是否允许自动同步设备表 | 启用/禁用（**CHECKED 触发同步的总开关**）| 启用」
⇒ ⇒ ⇒ 系统参数 `equip_list.auto_sync_enabled` **必须被消费**（此前它零消费方 ⇒ 是空的）。

## 三条规则

1. **自动创建**：来源 `CHECKED` + 模块 `auto_sync=True` + **设备行缺失** ⇒ 创建设备行。
2. **只创建、不覆盖**：`sync_from_source` 的更新路径会把 `STALE` 设备拉回 `CHECKED`
   ⇒ ⇒ ⇒ 绕过人工 STALE 处置 ⇒ ⇒ ⇒ 已有设备行（按**两种键**命中）一律**跳过**。
3. **开关只闸「自动创建」**：关掉它 ⇒ **不自动创建**，但**状态联动清扫照跑**
   （SPEC P7 §4.3 把「自动同步」与「状态联动」列成**两行**）。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.enums import RecordSignStatus9
from app.models.calc import PsychroResult, PumpResult
from app.models.equipment import EquipmentList
from app.models.system import SystemSetting
from app.services.equip_list.linkage import sync_equipment_sources

pytestmark = pytest.mark.asyncio


def _make_pump(**overrides) -> PumpResult:
    base = dict(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-2001",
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


def _make_psychro(**overrides) -> PsychroResult:
    base = dict(
        psychro_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="GT-2001",
        sign_status=RecordSignStatus9.CHECKED,
        calc_type="HUMIDITY_RATIO",
        approval_depth=2,
    )
    base.update(overrides)
    return PsychroResult(**base)


async def _devices(session) -> list[EquipmentList]:
    rows = (await session.execute(select(EquipmentList))).scalars().all()
    return list(rows)


# ---------------------------------------------------------------------------
# 1 · 自动创建
# ---------------------------------------------------------------------------


async def test_来源CHECKED_无设备行_自动创建(db_session):
    """来源 PUMP 已 CHECKED 且**没有设备行** ⇒ 清扫自动创建一台设备。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 1
    devices = await _devices(db_session)
    assert len(devices) == 1
    eq = devices[0]
    assert eq.source_module == "PUMP"
    assert eq.source_service == "pump_service"
    assert eq.source_record_id == pump.pump_id
    assert eq.tag_number == pump.tag_number
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_来源非CHECKED_不自动创建(db_session):
    """来源不是 CHECKED ⇒ 不自动创建（自动同步只认 CHECKED 触发）。"""
    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 0
    assert await _devices(db_session) == []


async def test_自动同步关闭模块_PSYCHRO_不自动创建(db_session):
    """C-16：甘醇脱水塔（PSYCHRO）默认**不**自动进设备表。"""
    psychro = _make_psychro()
    db_session.add(psychro)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 0
    assert await _devices(db_session) == []


# ---------------------------------------------------------------------------
# 2 · 只创建、不覆盖
# ---------------------------------------------------------------------------


async def test_已有STALE设备行_不被拉回CHECKED(db_session):
    """已有设备行是 STALE（人工处置过）⇒ **不动** ⇒ 不被自动同步拉回 CHECKED。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = EquipmentList(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="P",
        equipment_name="E-P-2001",
        tag_number=pump.tag_number,
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pump.pump_id,
        sign_status=RecordSignStatus9.STALE,
    )
    db_session.add(eq)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


async def test_同位号已有他源设备行_不被覆盖(db_session):
    """同 `(project_id, tag_number)` 已有**别的来源**的设备行 ⇒ 不覆盖、不新建。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = EquipmentList(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="P",
        equipment_name="E-manual",
        tag_number=pump.tag_number,
        source_module=None,
        source_record_id=None,
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(eq)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 0
    devices = await _devices(db_session)
    assert len(devices) == 1
    assert devices[0].source_module is None


# ---------------------------------------------------------------------------
# 3 · 开关
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def auto_sync_off(db_session):
    """把 `equip_list.auto_sync_enabled` 置 False。"""
    db_session.add(
        SystemSetting(
            setting_key="equip_list.auto_sync_enabled",
            setting_value_json=False,
            description="test",
        )
    )
    await db_session.flush()
    return db_session


async def test_开关关闭_不自动创建(db_session, auto_sync_off):
    """总开关关 ⇒ 不自动创建设备行。"""
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 0
    assert await _devices(db_session) == []


async def test_开关关闭_状态联动仍跑(db_session, auto_sync_off):
    """总开关只闸「自动创建」⇒ **状态联动清扫照跑**（SPEC P7 §4.3 两行规则）。"""
    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await db_session.flush()
    eq = EquipmentList(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="P",
        equipment_name="E-P-2001",
        tag_number="E-P-2001",
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pump.pump_id,
        sign_status=RecordSignStatus9.CHECKED,
    )
    db_session.add(eq)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


# ---------------------------------------------------------------------------
# 4 · 整支评审修复（2026-12-15 · Critical C1 / Important I1·I2·I3·I5·I6）
# ---------------------------------------------------------------------------


async def test_create_only_已有设备行_不覆盖不拉回(db_session):
    """`create_only=True` ⇒ 锁内复查到已有行 ⇒ **不动它**（不拉回 CHECKED）。

    ⚠️ 评审 I2：清扫的「缺失」预检在 **advisory lock 之外** ⇒ ⇒ ⇒ 预检后、
    拿锁前若有人工/接口同步建了行（且已标 STALE）⇒ ⇒ ⇒ 不带 `create_only`
    就会走 UPDATE 路径 ⇒ ⇒ ⇒ **把人工 STALE 处置拉回 CHECKED**。
    """
    from app.services.equip_list.sync_service import sync_from_source

    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = EquipmentList(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="P",
        equipment_name="E-P-2001",
        tag_number=pump.tag_number,
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pump.pump_id,
        sign_status=RecordSignStatus9.STALE,
    )
    db_session.add(eq)
    await db_session.flush()

    out = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pump.pump_id,
        db=db_session,
        create_only=True,
    )

    assert out is None
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE
    assert eq.equipment_status is None or eq.equipment_status != "E"


async def test_清扫遇坏数据_不炸整轮_其余照常创建(db_session, monkeypatch):
    """一条来源写库失败（真实 DB 错误 ⇒ 事务被污染）⇒ **其余来源照常创建**。

    ⚠️ 评审 I3：逐行 `except` **不回滚** ⇒ ⇒ ⇒ 失败的 flush 让 session 进入
    「需回滚」状态 ⇒ ⇒ ⇒ 后续每个候选都抛 `PendingRollbackError`（又被同一
    `except` 吞掉）⇒ ⇒ ⇒ 整轮**静默零创建** ⇒ ⇒ ⇒ 末尾 commit 才炸。
    ⇒ ⇒ ⇒ 正确做法：**每行一个 savepoint**（`begin_nested`）⇒ 失败只回滚那一行。
    """
    from sqlalchemy.exc import IntegrityError

    from app.services.equip_list import linkage

    bad = _make_pump(tag_number="P-BAD")
    good = _make_pump(tag_number="P-GOOD")
    db_session.add_all([bad, good])
    await db_session.flush()

    real_sync = linkage.sync_from_source

    async def _fake(*, source_module, source_service, source_record_id, db, **kw):
        if source_record_id == bad.pump_id:
            # 真实 DB 错误：主键冲突 ⇒ 事务被污染
            db.add(
                PumpResult(
                    pump_id=bad.pump_id,
                    project_id=bad.project_id,
                    workspace_id=bad.workspace_id,
                    tag_number="DUP",
                    sign_status=RecordSignStatus9.CHECKED,
                    approval_depth=1,
                    basic_info_json={},
                    fluid_properties_json={},
                    flow_rates_json={},
                    suction_calculation_json={},
                    discharge_calculation_json={},
                    differential_pressure_json={},
                    design_pressure_json={},
                    power_consumption_json={},
                )
            )
            await db.flush()
            raise IntegrityError("INSERT", {}, Exception("dup"))
        return await real_sync(
            source_module=source_module,
            source_service=source_service,
            source_record_id=source_record_id,
            db=db,
            **kw,
        )

    monkeypatch.setattr(linkage, "sync_from_source", _fake)

    result = await linkage.sync_equipment_sources(db_session)

    assert result["created"] == 1
    devices = await _devices(db_session)
    assert [d.tag_number for d in devices] == ["P-GOOD"]


async def test_VESSEL_sizing子服务_source_service取专用名(db_session):
    """C-08（sizing 6 列有值）⇒ `source_service=two_phase_separator_sizing_service`。

    ⚠️ 评审 I1：SPEC P7 §4.3「C-08/C-07/C-10 三个 VESSEL 子服务的设备记录
    共用 TypeCode 组 D/V/T/R，**由 `source_service` 字段区分**」
    ⇒ ⇒ ⇒ 写模块级通用值（`vessel_service`）等于把这个字段废掉。
    """
    from app.models.calc import VesselResult

    vessel = VesselResult(
        vessel_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="V-3001",
        sign_status=RecordSignStatus9.CHECKED,
        approval_depth=2,
        input_json={},
        output_json={},
        vmax_m_s=1.5,
        csa_min_m2=2.0,
    )
    db_session.add(vessel)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 1
    devices = await _devices(db_session)
    assert devices[0].source_service == "two_phase_separator_sizing_service"


async def test_VESSEL_非sizing_source_service取模块默认(db_session):
    """C-07（非 sizing）⇒ `source_service=vessel_service`（本仓真实服务名）。"""
    from app.models.calc import VesselResult

    vessel = VesselResult(
        vessel_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="V-3002",
        sign_status=RecordSignStatus9.CHECKED,
        approval_depth=2,
        input_json={},
        output_json={},
    )
    db_session.add(vessel)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)

    assert result["created"] == 1
    devices = await _devices(db_session)
    assert devices[0].source_service == "vessel_service"


async def test_清扫取全局锁_两轮不重叠(db_session, monkeypatch):
    """评审 I6：清扫入口取**全局 advisory lock** ⇒ 两轮不会重叠。"""
    from app.services.equip_list import linkage

    calls: list[tuple] = []

    async def _spy(session, *, record_table, record_id):
        calls.append((record_table, record_id))

    monkeypatch.setattr(linkage, "acquire_record_lock", _spy)

    await linkage.sync_equipment_sources(db_session)

    assert calls == [("equip_list_sweep", "global")]
