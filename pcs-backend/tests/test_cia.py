"""CIA 引擎 + 链式传播 + 设备联动测试（Sprint 3）。"""

from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.asyncio


def _make_pipe(**overrides):
    from app.models.calc import PipingResult

    base = dict(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-1",
        line_size='2"',
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-001",
        line_from="V-100",
        line_to="V-200",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC3",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="III",
    )
    base.update(overrides)
    return PipingResult(**base)


def _make_equipment(pipe, **overrides):
    from app.models.equipment import EquipmentList

    base = dict(
        project_id=pipe.project_id,
        workspace_id=pipe.workspace_id,
        equipment_name=f"E-{pipe.line_no}",
        type_code="PUMP",
        equipment_type_project_id=pipe.project_id,
        tag_number=f"E-{pipe.line_no}",
        source_module="PIPING",
        source_record_id=pipe.pipe_id,
    )
    base.update(overrides)
    return EquipmentList(**base)


def _set_signed(rec, sign_status):
    """把 record 设为指定 sign_status（绕过状态机，直接写字段）。"""
    rec.sign_status = sign_status
    return rec


async def _flush_full(session, *objs):
    """add + flush + refresh — 确保 record 全部 attrs 已加载，hash 计算稳定。"""
    for o in objs:
        session.add(o)
    await session.flush()
    for o in objs:
        await session.refresh(o)
    return objs


# === scan_stale ===

async def test_scan_no_records_returns_zero(db_session):
    from app.services.cia_engine import CIAEngine

    engine = CIAEngine(db_session)
    n = await engine.scan_stale()
    assert n == 0


async def test_scan_no_lineage_returns_zero(db_session):
    """记录存在但无血缘：scan 应跳过（无法比对）。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    _set_signed(pipe, RecordSignStatus9.CHECKED)
    await db_session.flush()
    n = await CIAEngine(db_session).scan_stale()
    assert n == 0


async def test_scan_marks_stale_on_hash_mismatch(db_session):
    """血缘 hash 与当前 hash 不一致 → MARK_STALE。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    _set_signed(pipe, RecordSignStatus9.CHECKED)
    await db_session.flush()

    # 写入"过时" hash 的血缘
    tracker = LineageTracker(db_session)
    await tracker.track(
        record=pipe,
        source="CALC",
        change_summary="baseline",
        change_diff={"hash": "stale_hash_xxx"},
    )
    # 修改 record hash 字段以触发 mismatch
    pipe.record_hash = "different"
    await db_session.flush()

    n = await CIAEngine(db_session).scan_stale()
    assert n == 1
    assert pipe.sign_status == RecordSignStatus9.STALE


async def test_scan_does_not_commit_partial_transition_on_failure(db_session, monkeypatch):
    """#9: 转移中途失败不得把半应用的 `sign_status` 提交。

    `StateMachineService.transition` 先改 `sign_status` 并在 `state_machine.py:348`
    flush，**之后**才做快照与审计（`:349+`）。此后任何异常（快照写失败、审计插入撞
    约束、连接丢失）都让 ORM 对象已在 session 中被改坏；`cia_engine.py` 的裸
    `except Exception: continue` 跳到下一条，末尾 `await self.session.flush()`
    把 STALE 标记连同残缺状态一起提交 —— 无审计行、无快照。

    本次 diff 之前，被吞掉的调用在抛错前不写任何东西，吞掉是无害的；把它改走
    `emit_event`（会插入 claim 并让 FSM 在 `:348` flush）才让半写变得可达。
    """
    from app.core.enums import RecordSignStatus9
    from app.models.calc import PipingResult
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    _set_signed(pipe, RecordSignStatus9.CHECKED)
    await db_session.flush()
    await LineageTracker(db_session).track(
        record=pipe, source="CALC", change_summary="baseline",
        change_diff={"hash": "stale_hash_xxx"},
    )
    pipe.record_hash = "different"
    await db_session.flush()

    # 先存主键: savepoint 回滚会把 pipe 置为 expired, 之后任何属性访问都会触发
    # async 引擎下的同步懒加载 (MissingGreenlet)
    pid = pipe.pipe_id
    calls: list = []

    async def _half_applied_then_fail(self, record, reason: str) -> bool:
        """模拟 FSM 已把 sign_status 改坏并 flush，随后审计阶段失败。"""
        calls.append(record)
        record.sign_status = RecordSignStatus9.STALE
        await db_session.flush()
        raise RuntimeError("审计阶段失败（模拟）")

    monkeypatch.setattr(CIAEngine, "_mark_stale", _half_applied_then_fail)

    # except 已收窄为 (InvalidTransition, RoleForbidden)：非预期错误不再被静默吞掉，
    # 直接上抛 —— 否则上游 bug 会被「继续处理下一条」掩盖成正常结果。
    with pytest.raises(RuntimeError):
        await CIAEngine(db_session).scan_stale()
    await db_session.flush()          # 复刻 cia_engine 末尾那次 flush

    assert calls, "替换的 _mark_stale 根本没被调用 —— 测试没测到东西"
    # savepoint 回滚后该对象被 expire；async 引擎下属性访问会触发同步懒加载
    # (MissingGreenlet)，故显式 await 查询库里真实值
    from sqlalchemy import select

    fresh = (
        await db_session.execute(
            select(PipingResult).where(PipingResult.pipe_id == pid)
        )
    ).scalar_one()
    assert fresh.sign_status == RecordSignStatus9.CHECKED, (
        f"失败后 sign_status 变成 {fresh.sign_status} —— 半应用转移落库了"
    )


async def test_scan_no_mismatch_no_mark(db_session):
    """hash 一致时不标记。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker, _compute_hash

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    _set_signed(pipe, RecordSignStatus9.CHECKED)
    await db_session.flush()
    # onupdate=func.now() 已写入 DB；refresh 让 state.dict 同步
    await db_session.refresh(pipe)

    current = _compute_hash(pipe)
    await LineageTracker(db_session).track(
        record=pipe,
        source="CALC",
        change_diff={"hash": current},
    )
    n = await CIAEngine(db_session).scan_stale()
    assert n == 0
    assert pipe.sign_status == RecordSignStatus9.CHECKED


async def test_scan_project_id_filter(db_session):
    """scan_stale(project_id=...) 应只扫指定 project。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    p1 = _make_pipe(project_id=uuid.uuid4(), line_no="P-A")
    p2 = _make_pipe(project_id=uuid.uuid4(), line_no="P-B")
    await _flush_full(db_session, p1, p2)
    for p in (p1, p2):
        _set_signed(p, RecordSignStatus9.CHECKED)
    await db_session.flush()

    tracker = LineageTracker(db_session)
    for p, hh in ((p1, "x"), (p2, "y")):
        await tracker.track(record=p, source="CALC", change_diff={"hash": hh})
    for p in (p1, p2):
        p.record_hash = "diff"
    await db_session.flush()

    n = await CIAEngine(db_session).scan_stale(project_id=p1.project_id)
    assert n == 1


async def test_scan_skips_non_tracked_states(db_session):
    """DRAFT/STALE 状态不参与扫描。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    _set_signed(pipe, RecordSignStatus9.DRAFT)
    await db_session.flush()

    await LineageTracker(db_session).track(
        record=pipe, source="CALC", change_diff={"hash": "x"}
    )
    pipe.record_hash = "y"
    await db_session.flush()
    n = await CIAEngine(db_session).scan_stale()
    assert n == 0


# === propagate ===

async def test_propagate_no_lineage_returns_zero(db_session):
    from app.services.cia_engine import CIAEngine

    pipe = _make_pipe()
    db_session.add(pipe)
    await db_session.flush()
    n = await CIAEngine(db_session).propagate(
        record_type="PipingResult", record_id=pipe.pipe_id
    )
    assert n == 0


async def test_propagate_marks_downstream_stale(db_session):
    """下游 record 被标 STALE。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    tracker = LineageTracker(db_session)
    parent = await tracker.track(record=pipe, source="USER")
    # 下游 record：通过 parent_lineage_id 关联（同一 record，但独立 lineage）
    child_rec = _make_pipe(line_no="P-CHILD")
    await _flush_full(db_session, child_rec)
    child_lineage = await tracker.track(
        record=child_rec, source="AI"
    )
    child_lineage.parent_lineage_id = parent.lineage_id
    await db_session.flush()
    _set_signed(child_rec, RecordSignStatus9.CHECKED)
    await db_session.flush()

    n = await CIAEngine(db_session).propagate(
        record_type="PipingResult", record_id=pipe.pipe_id
    )
    assert n == 1
    assert child_rec.sign_status == RecordSignStatus9.STALE


async def test_propagate_dedup(db_session):
    """同一 record 被多条 parent 引用时只标一次。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    tracker = LineageTracker(db_session)
    # 两条 parent_lineage_id 都指向同一 child lineage
    parent1 = await tracker.track(record=pipe, source="USER")
    parent2 = await tracker.track(record=pipe, source="CIA")
    child_rec = _make_pipe(line_no="P-CDUP")
    await _flush_full(db_session, child_rec)
    c1 = await tracker.track(record=child_rec, source="AI")
    c2 = await tracker.track(record=child_rec, source="CALC")
    c1.parent_lineage_id = parent1.lineage_id
    c2.parent_lineage_id = parent2.lineage_id
    await db_session.flush()
    _set_signed(child_rec, RecordSignStatus9.CHECKED)
    await db_session.flush()

    n = await CIAEngine(db_session).propagate(
        record_type="PipingResult", record_id=pipe.pipe_id
    )
    # c1 和 c2 都是 child_rec 的 lineage；mark 一次后第二次 state machine 拒绝
    assert n == 1


# === propagate_to_equipment（ADR-0025）===
#
# ⚠️ **路由按真相源**（2026-12-15 · `TODO-238`）：来源记录的**类名** → 模块
# ⇒ ⇒ ⇒ 命中 `source_module == 模块` 的设备行。
# ⚠️ 旧实现只认 `PipingResult` ⇒ 而设备行的 `source_module` 只可能是那 8 个模块
# ⇒ ⇒ ⇒ 传播恒返回 0（**死路径**）。
# ⚠️ 失败计数 / NEED_RECALC / 计数复位的用例在
# `tests/services/test_cia_equipment_propagation.py`（ADR-0025 语义专档）。


def _make_pump(**overrides):
    """PumpResult 来源行（PUMP 是设备联动的一个真模块）。"""
    from app.models.calc import PumpResult

    base = dict(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number="P-1001",
        sign_status="CHECKED",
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


def _make_pump_equipment(pump, **overrides):
    """source_module='PUMP' 的 EquipmentList 行。"""
    from app.models.equipment import EquipmentList

    base = dict(
        project_id=pump.project_id,
        workspace_id=pump.workspace_id,
        equipment_type_project_id=pump.project_id,
        type_code="PUMP",
        equipment_name=f"E-{pump.tag_number}",
        tag_number=f"E-{pump.tag_number}",
        source_module="PUMP",
        source_record_id=pump.pump_id,
    )
    base.update(overrides)
    return EquipmentList(**base)


async def test_propagate_to_equipment_no_match(db_session):
    """PipingResult **不是**来源模块（设备表只挂那 8 个模块）⇒ 传播 0。"""
    from app.services.cia_engine import CIAEngine

    pipe = _make_pipe()
    db_session.add(pipe)
    await db_session.flush()
    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PipingResult", record_id=pipe.pipe_id
    )
    assert n == 0


async def test_propagate_to_equipment_marks_linked(db_session):
    """PUMP 来源 ⇒ 设备被状态机标 STALE（ADR-0025 的联动本体）。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine

    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_pump_equipment(pump, sign_status=RecordSignStatus9.CHECKED)
    db_session.add(eq)
    await db_session.flush()

    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 1
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


async def test_propagate_to_equipment_other_module_not_affected(db_session):
    """source_module 与来源模块不一致的设备不被影响。"""
    from app.services.cia_engine import CIAEngine

    pump = _make_pump()
    db_session.add(pump)
    await db_session.flush()
    eq = _make_pump_equipment(pump, source_module="OTHER")
    db_session.add(eq)
    await db_session.flush()
    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="PumpResult", record_id=pump.pump_id
    )
    assert n == 0


async def test_propagate_to_equipment_other_type_returns_zero(db_session):
    """不在真相源内的记录类型直接返回 0。"""
    from app.services.cia_engine import CIAEngine

    n = await CIAEngine(db_session).propagate_to_equipment(
        record_type="FlashResult", record_id=uuid.uuid4()
    )
    assert n == 0


# === _load_record ===

async def test_load_record_piping(db_session):
    from app.services.cia_engine import CIAEngine

    pipe = _make_pipe()
    db_session.add(pipe)
    await db_session.flush()
    loaded = await CIAEngine(db_session)._load_record(
        "PipingResult", pipe.pipe_id
    )
    assert loaded is not None
    assert loaded.pipe_id == pipe.pipe_id


async def test_load_record_unknown_type(db_session):
    from app.services.cia_engine import CIAEngine

    loaded = await CIAEngine(db_session)._load_record(
        "Unknown", uuid.uuid4()
    )
    assert loaded is None


async def test_load_record_missing(db_session):
    from app.services.cia_engine import CIAEngine

    loaded = await CIAEngine(db_session)._load_record(
        "PipingResult", uuid.uuid4()
    )
    assert loaded is None


# === mark_stale_then_propagate ===

async def test_mark_stale_then_propagate_returns_counts(db_session):
    """高层函数返回 propagate + equipment 计数。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import mark_stale_then_propagate
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    parent = await LineageTracker(db_session).track(record=pipe, source="USER")
    child = _make_pipe(line_no="P-CP")
    await _flush_full(db_session, child)
    cl = await LineageTracker(db_session).track(record=child, source="AI")
    cl.parent_lineage_id = parent.lineage_id
    await db_session.flush()
    _set_signed(child, RecordSignStatus9.CHECKED)
    await db_session.flush()

    eq = _make_equipment(pipe)
    db_session.add(eq)
    await db_session.flush()

    result = await mark_stale_then_propagate(
        db_session,
        record_type="PipingResult",
        record_id=pipe.pipe_id,
    )
    assert result["propagated"] == 1
    # equipment 计数 = 0（EquipmentList 无 sign_status，状态机拒绝）但调用不抛错
    assert result["equipment"] == 0


# === 错误恢复 ===

async def test_scan_handles_state_machine_rejection(db_session):
    """MARK_STALE 被状态机拒绝时，scan 不应崩溃。"""
    from app.core.enums import RecordSignStatus9
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    pipe = _make_pipe()
    await _flush_full(db_session, pipe)
    # 已是 STALE — MARK_STALE 不再合法
    _set_signed(pipe, RecordSignStatus9.STALE)
    pipe.record_hash = "stale_hash"
    await db_session.flush()
    await LineageTracker(db_session).track(
        record=pipe, source="CALC", change_diff={"hash": "baseline"}
    )
    n = await CIAEngine(db_session).scan_stale()
    assert n == 0  # 被状态机拒绝


# === CIA_TRACKED_TYPES 常量 ===

async def test_tracked_types_includes_piping_flash():
    from app.services.cia_engine import CIA_TRACKED_TYPES

    assert "PipingResult" in CIA_TRACKED_TYPES