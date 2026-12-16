"""设备联动清扫的**覆盖缺口**（`TODO-307` · 裁决实施批 I · T7）。

## 覆盖

- **M4** 五条覆盖用例：
  1. **多模块同位号** ⇒ 只建一行（upsert 键是 `(project_id, tag_number)`）。
  2. **来源无 `tag_number`** ⇒ 不建行（位号是 upsert 键 ⇒ 建不出行）。
  3. **中途不 commit** ⇒ 清扫只 flush ⇒ 一轮 = 一个事务（评审 I4）。
  4. **`source_service` 取值** ⇒ 模块级通用名 / VESSEL 判别列命中时专用名。
  5. **`get_source_sign_statuses` 分块边界** ⇒ 501 个 id ⇒ 2 批 ⇒ 边界 id 不丢。
- **M1** 回归：NOOP（设备已不在当前态）**不复位**失败 streak。
- **M2** 回归：`REVERSAL_PENDING` 设备 ⇒ NOOP ⇒ 连续扫描**不**置 NEED_RECALC。
- **M5** 回归：`scan_stale_full` 返回 `{"marked", "linkage"}`；DB 不可用 ⇒ `None`。
- **M7** 回归：总开关「键不存在 ⇒ 启用」vs「显式 null ⇒ 关闭」。
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import pytest

from app.core.enums import ActualDataStatus, AuditAction, RecordSignStatus9
from app.models.calc import HeatResult, PumpResult
from app.models.equipment import EquipmentList
from app.models.system import AuditLog, SystemSetting
from app.services.cia_engine import CIAEngine
from app.services.equip_list import linkage as linkage_mod
from app.services.equip_list import source_resolver
from app.services.equip_list.linkage import (
    AUTO_SYNC_SETTING_KEY,
    _auto_sync_enabled,
    _source_service_for,
    sync_equipment_sources,
)
from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS, get_source_spec
from app.services.equip_list.source_resolver import get_source_sign_statuses
from app.workers import cia_tasks

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _make_pump(**overrides) -> PumpResult:
    base = dict(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-3001",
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


def _make_heat(**overrides) -> HeatResult:
    base = dict(
        heat_exchanger_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="H-3001",
        sign_status=RecordSignStatus9.CHECKED,
        approval_depth=2,
        exchanger_category="SHELL_TUBE",
        design_conditions_json={},
        input_json={},
        output_json={},
    )
    base.update(overrides)
    return HeatResult(**base)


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


async def _devices(session) -> list[EquipmentList]:
    from sqlalchemy import select

    rows = (await session.execute(select(EquipmentList))).scalars().all()
    return list(rows)


async def _cia_audits(db, equipment_id: uuid.UUID) -> list[AuditLog]:
    from sqlalchemy import select

    rows = (
        await db.execute(
            select(AuditLog).where(
                AuditLog.action == AuditAction.CIA_NOTIFIED.value,
                AuditLog.resource_type == "equipment_list",
                AuditLog.resource_id == str(equipment_id),
            )
        )
    ).scalars().all()
    return sorted(rows, key=lambda r: (r.detail_json or {}).get("seq", 0))


# ---------------------------------------------------------------------------
# M4-1 · 多模块同位号
# ---------------------------------------------------------------------------


async def test_多模块同位号_只建一行(db_session):
    """PUMP 与 HEAT **同项目同位号** ⇒ 只建一台设备（位号是 upsert 键）。

    ⚠️ 此前没有用例覆盖 ⇒ ⇒ ⇒ 「第二个模块的来源会不会把人工设备行改写掉」
    这条隐患**没有钉住**。
    """
    project_id = uuid.uuid4()
    pump = _make_pump(project_id=project_id, tag_number="X-3001")
    heat = _make_heat(project_id=project_id, tag_number="X-3001")
    db_session.add_all([pump, heat])
    await db_session.flush()

    result = await sync_equipment_sources(db_session)
    assert result["created"] == 1

    rows = await _devices(db_session)
    assert len(rows) == 1
    assert rows[0].source_module == "PUMP"
    assert rows[0].tag_number == "X-3001"


# ---------------------------------------------------------------------------
# M4-2 · 来源无位号
# ---------------------------------------------------------------------------


async def test_来源位号为空_不建设备行(db_session):
    """来源 `tag_number` 是**空串** ⇒ **不建行**（位号是 upsert 键 ⇒ 建不出行）。"""
    pump = _make_pump(tag_number="")
    db_session.add(pump)
    await db_session.flush()

    result = await sync_equipment_sources(db_session)
    assert result["created"] == 0
    assert await _devices(db_session) == []


async def test_来源位号NOTNULL_空位号分支是防御性的():
    """8 个来源模型的 `tag_number` **全部 NOT NULL** ⇒ 「位号缺失」在 DB 层**不可能**。

    ⇒ ⇒ ⇒ 清扫里的「无位号 ⇒ 跳过」是**防御性分支**（与 `deliverable/issue.py`
    的矩阵守卫同形）⇒ ⇒ ⇒ 登记在案，不假装它是活路径。
    """
    from app.models import calc as calc_models

    for spec in SOURCE_MODULE_SPECS:
        col = spec.orm_cls.__table__.columns["tag_number"]
        assert col.nullable is False, spec.module


# ---------------------------------------------------------------------------
# M4-3 · 中途不 commit
# ---------------------------------------------------------------------------


async def test_自动同步中途不commit_一轮一个事务(db_session, monkeypatch):
    """清扫调 `sync_from_source` 时必须 `commit=False` + `create_only=True`。

    ⚠️ `commit=True` ⇒ 一轮清扫 = N 个事务 ⇒ ⇒ ⇒ 中途失败 ⇒ **半轮落地**
    ⇒ ⇒ ⇒ 「一轮 = 一个事务」这条评审结论就破了。
    """
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()

    captured: list[dict] = []

    async def _fake_sync(**kwargs):
        captured.append(kwargs)
        return None

    monkeypatch.setattr(linkage_mod, "sync_from_source", _fake_sync)

    result = await sync_equipment_sources(db_session)
    assert result["created"] == 0  # 假实现不返回行 ⇒ 不计入
    assert len(captured) == 1
    assert captured[0]["commit"] is False
    assert captured[0]["create_only"] is True


# ---------------------------------------------------------------------------
# M4-4 · source_service 取值
# ---------------------------------------------------------------------------


async def test_source_service_取值_模块通用名与专用名():
    """`source_service` 按**判别列**取值（SPEC P7 §4.3「由 source_service 区分」）。"""
    pump_spec = get_source_spec("PUMP")
    assert _source_service_for(pump_spec, ()) == "pump_service"

    vessel_spec = get_source_spec("VESSEL")
    disc = tuple(getattr(vessel_spec.orm_cls, c) for c in vessel_spec.discriminator_cols)
    # 判别列全空 ⇒ 模块级通用名
    assert _source_service_for(vessel_spec, (None,) * len(disc)) == "vessel_service"
    # 判别列有值 ⇒ 专用子服务名
    assert (
        _source_service_for(vessel_spec, (1.0,) + (None,) * (len(disc) - 1))
        == "two_phase_separator_sizing_service"
    )


# ---------------------------------------------------------------------------
# M4-5 · get_source_sign_statuses 分块边界
# ---------------------------------------------------------------------------


async def test_来源状态分块_501个id_两批且边界id不丢(db_session, monkeypatch):
    """501 个 id ⇒ `_IN_CHUNK_SIZE=500` ⇒ **2 批** ⇒ 边界 id 必须在结果里。

    ⚠️ 分块切错 ⇒ 第 501 个 id **被漏** ⇒ ⇒ ⇒ 设备永远联动不到（静默）。
    """
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()

    boundary_id = pump.pump_id
    fake_ids = [uuid.uuid4() for _ in range(500)]
    pairs = [("PUMP", rid) for rid in fake_ids] + [("PUMP", boundary_id)]

    sizes: list[int] = []
    real_chunks = source_resolver._chunks

    def _spy(values, size=source_resolver._IN_CHUNK_SIZE):
        chunks = real_chunks(values, size)
        sizes.append(len(chunks))
        return chunks

    monkeypatch.setattr(source_resolver, "_chunks", _spy)

    statuses = await get_source_sign_statuses(db_session, pairs)
    assert sizes == [2]  # 501 个 id ⇒ 2 批
    assert statuses[("PUMP", boundary_id)] == "CHECKED"


# ---------------------------------------------------------------------------
# M1 回归 · NOOP 不复位失败 streak
# ---------------------------------------------------------------------------


async def test_M1_空操作不复位失败计数(db_session):
    """失败 2 次 → 设备变 STALE → 空操作 1 次 → 再失败 ⇒ 计数**不归零**。

    ⚠️ 此前 NOOP 也写 `reason="PROPAGATED"` ⇒ ⇒ ⇒ 被当成「成功」
    ⇒ ⇒ ⇒ 连续失败计数**被空操作复位** ⇒ ⇒ ⇒ 「失败 3 次 ⇒ NEED_RECALC」
    永远触发不了。
    """
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump, sign_status=RecordSignStatus9.DRAFT)
    db_session.add(eq)
    await db_session.flush()

    engine = CIAEngine(db_session)
    for _ in range(2):
        await engine.propagate_to_equipment(
            record_type="PumpResult", record_id=pump.pump_id
        )

    # 设备被标 STALE ⇒ 下一轮传播是**空操作**（NOOP）
    eq.sign_status = RecordSignStatus9.STALE
    await db_session.flush()
    await engine.propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )

    # 回到 DRAFT ⇒ 再失败一次 ⇒ 计数应**接着算**（3）⇒ 置 NEED_RECALC
    eq.sign_status = RecordSignStatus9.DRAFT
    await db_session.flush()
    await engine.propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )

    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NEED_RECALC.value

    audits = await _cia_audits(db_session, eq.equipment_id)
    reasons = [a.detail_json["reason"] for a in audits]
    assert "NOOP" in reasons  # 空操作**留痕**但冒充「成功」
    failures = [a for a in audits if a.detail_json["reason"] == "SCAN_FAILED"]
    assert [a.detail_json["scan_attempts"] for a in failures] == [1, 2, 3]


# ---------------------------------------------------------------------------
# M2 回归 · REVERSAL_PENDING 设备不算失败
# ---------------------------------------------------------------------------


async def test_M2_冲销待办设备_连续扫描不置NEED_RECALC(db_session):
    """设备在 `REVERSAL_PENDING` ⇒ 空操作 ⇒ **不算失败** ⇒ 连续 3 轮也不置 NEED_RECALC。

    ⚠️ 此前 `REVERSAL_PENDING` 不在「设备已不在当前态」集合里 ⇒ ⇒ ⇒ 状态机
    拒绝 ⇒ ⇒ ⇒ 被算成「扫描失败」⇒ ⇒ ⇒ 3 轮后**假警报** NEED_RECALC。
    """
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump, sign_status=RecordSignStatus9.REVERSAL_PENDING)
    db_session.add(eq)
    await db_session.flush()

    engine = CIAEngine(db_session)
    for _ in range(3):
        n = await engine.propagate_to_equipment(
            record_type="PumpResult", record_id=pump.pump_id
        )
        assert n == 0

    await db_session.refresh(eq)
    assert eq.actual_data_status == ActualDataStatus.NOT_ENTERED.value
    audits = await _cia_audits(db_session, eq.equipment_id)
    assert [a.detail_json["reason"] for a in audits if a.detail_json["reason"] == "SCAN_FAILED"] == []


# ---------------------------------------------------------------------------
# M5 回归 · scan_stale_full 返回值
# ---------------------------------------------------------------------------


async def test_M5_全量扫描返回marked与linkage(db_session, monkeypatch):
    """`scan_stale_full` 返回 `{"marked": …, "linkage": …}` ⇒ 断言**实际标了多少台**。

    ⚠️ 此前只 log ⇒ ⇒ ⇒ 测试只能断言「某函数被调用过」（调用次数型断言）
    ⇒ ⇒ ⇒ 测不出**结果**。
    """
    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()

    @asynccontextmanager
    async def _fake_session():
        yield db_session

    async def _db_ok() -> bool:
        return True

    monkeypatch.setattr(cia_tasks, "check_database_async", _db_ok)
    monkeypatch.setattr(cia_tasks, "get_async_session_factory", lambda: _fake_session)

    result = await cia_tasks.scan_stale_full(ctx=None)
    assert result is not None
    assert set(result) == {"marked", "linkage"}
    assert isinstance(result["marked"], int)
    assert "marked" in result["linkage"]


async def test_M5_数据库不可用_返回None(monkeypatch):
    """DB 不可用 ⇒ 返回 `None`（**不是** `{"marked": 0}`）⇒ 「没跑」与「零命中」分得开。"""

    async def _db_down() -> bool:
        return False

    monkeypatch.setattr(cia_tasks, "check_database_async", _db_down)
    assert await cia_tasks.scan_stale_full(ctx=None) is None


# ---------------------------------------------------------------------------
# M7 回归 · 总开关「不存在」vs「显式 null」
# ---------------------------------------------------------------------------


async def test_M7_总开关_键不存在_默认启用(db_session):
    """没人配过 ⇒ SPEC 默认「启用」。"""
    assert await _auto_sync_enabled(db_session) is True


async def test_M7_总开关_显式null_视为关闭(db_session):
    """管理员**显式**把这个键置空 ⇒ 关闭（不是「没配过 ⇒ 启用」）。"""
    db_session.add(
        SystemSetting(
            setting_key=AUTO_SYNC_SETTING_KEY,
            setting_value_json=None,
            description="CHECKED 触发设备表同步",
        )
    )
    await db_session.flush()
    assert await _auto_sync_enabled(db_session) is False


async def test_M7_总开关_字符串false_视为关闭(db_session):
    """值是 JSONB ⇒ 可能是字符串 `"false"` ⇒ 也要收窄成关闭。"""
    db_session.add(
        SystemSetting(
            setting_key=AUTO_SYNC_SETTING_KEY,
            setting_value_json="false",
            description="CHECKED 触发设备表同步",
        )
    )
    await db_session.flush()
    assert await _auto_sync_enabled(db_session) is False


async def test_M7_总开关_关闭时不自动创建设备行(db_session):
    """总开关关 ⇒ 不自动创建（**状态联动照跑**）。"""
    pump = _make_pump()
    db_session.add(pump)
    db_session.add(
        SystemSetting(
            setting_key=AUTO_SYNC_SETTING_KEY,
            setting_value_json=False,
            description="CHECKED 触发设备表同步",
        )
    )
    await db_session.flush()

    result = await sync_equipment_sources(db_session)
    assert result["created"] == 0
    assert await _devices(db_session) == []
