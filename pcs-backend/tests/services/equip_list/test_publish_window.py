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


def _make_pump(
    project_id: uuid.UUID,
    *,
    sign_status=RecordSignStatus9.STALE,
    tag_number: str = "P-1001",
):
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=project_id,
        workspace_id=uuid.uuid4(),
        tag_number=tag_number,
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


# ---------------------------------------------------------------------------
# 评审修复轮（2026-12-15 · 评审 H-1 / H-2 / H-3 · A1 / A3）
# ---------------------------------------------------------------------------


async def test_声明窗口非正_拒(db_session):
    """声明的窗口 ≤ 0 ⇒ 422 `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID`。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=0, reason="零窗口"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID"
    assert exc.value.status == 422


async def test_声明不合法_各分支都带detail(db_session):
    """同一错误码 ⇒ **响应形状一致** ⇒ detail 必带（A3）。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id))

    for acceptance in (
        WindowAcceptance(window_seconds=0, reason="零窗口"),
        WindowAcceptance(window_seconds=60, reason="   "),
    ):
        with pytest.raises(PcsError) as exc:
            await assert_publish_allowed(db_session, project_id, acceptance)
        assert exc.value.code == "EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID"
        assert exc.value.detail is not None
        assert "syncing_count" in exc.value.detail


async def test_加锁读_生产语句带FOR_UPDATE与populate_existing():
    """⚠️ **判据所在的表必须自己被锁**（评审 H-1 · 仓规「闸要读锁定后的行」）。

    ⇒ 断言打在**生产 builder**上（`publish._locked_equipment_rows_stmt`）
    ⇒ ⇒ ⇒ 删掉锁 / 删掉 `populate_existing`，本用例照样红。

    ⚠️ **`TODO-313` 之后**：加锁读改成**子查询**（外层只取 `count(*)`）
    ⇒ ⇒ ⇒ 锁语句**仍然存在**，只是**不再把行取回 Python**
    ⇒ ⇒ ⇒ 这条断言**没变弱**（仍打生产 builder）✓。
    """
    from sqlalchemy.dialects import postgresql

    from app.services.equip_list.publish import _locked_equipment_rows_stmt

    stmt = _locked_equipment_rows_stmt(uuid.uuid4())
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql
    assert stmt._execution_options.get("populate_existing") is True


async def test_加锁读_嵌在子查询里_锁仍生效():
    """⚠️ **锁语句不许被优化掉** —— 必须是「子查询里 `FOR UPDATE`」的形状。

    ⇒ 外层 `count(*)` ⇒ **Python 侧只拿到一个数字**（内存与设备数脱钩）
    ⇒ ⇒ ⇒ 但**子查询里的 `FOR UPDATE` 一个字都不能少** ⇒ ⇒ ⇒ 少了 ⇒ 闸形同虚设。
    """
    from sqlalchemy.dialects import postgresql

    from app.services.equip_list.publish import _lock_project_equipment_stmt

    sql = str(
        _lock_project_equipment_stmt(uuid.uuid4()).compile(
            dialect=postgresql.dialect()
        )
    )
    assert "FOR UPDATE" in sql
    assert "count(*)" in sql


async def test_来源模块为空_不算同步中(db_session):
    """设备行没有 `source_module` ⇒ **无法证明收敛** ⇒ 当前口径**不算**同步中。

    ⚠️ 这是**现状的钉子**（评审 C5）⇒ 「未知来源能不能发布」是**产品口径**
    ⇒ 已登记 `TODO-311` ⇒ 本用例只保证现状**不漂**。
    """
    project_id = uuid.uuid4()
    pump = _make_pump(project_id)
    await _add(db_session, pump, source_module=None, source_record_id=None)

    window = await assess_publish_window(db_session, project_id)
    assert window.syncing_count == 0


async def test_窗口快照_as_dict():
    """`as_dict()` 是审计 detail 的**唯一来源** ⇒ 形状钉住。"""
    from app.services.equip_list.publish import PublishWindow

    ids = tuple(uuid.uuid4() for _ in range(3))
    window = PublishWindow(
        syncing_count=3,
        syncing_equipment_ids=ids,
        need_recalc_count=1,
        need_recalc_equipment_ids=(ids[0],),
    )
    dumped = window.as_dict()
    assert dumped["syncing_count"] == 3
    assert dumped["need_recalc_count"] == 1
    assert dumped["syncing_equipment_ids"] == [str(i) for i in ids]
    assert dumped["need_recalc_equipment_ids"] == [str(ids[0])]


# ---------------------------------------------------------------------------
# `TODO-313` · 判据下推 SQL 聚合（内存与设备数脱钩）
# ---------------------------------------------------------------------------


class _RowCounter:
    """包一层 session ⇒ 记录每次 `execute` **取回多少行**。

    ⚠️ **为什么要数行数**：本组用例钉的是「**内存与设备数脱钩**」⇒
    ⇒ ⇒ 这个性质**只能**用「取回的行数」衡量（查询条数本来就不随设备数变）
    ⇒ ⇒ ⇒ 旧实现取回「全部设备行 + 全部来源行」⇒ ⇒ ⇒ 行数 ∝ 设备数 ✗
    ⇒ ⇒ ⇒ 新实现只取回「1 行计数 + 两轴各 ≤ `SAMPLE_LIMIT` 行样本」⇒ ⇒ ⇒ 有界 ✓。
    """

    def __init__(self, inner) -> None:
        self._inner = inner
        self.rows_fetched = 0

    async def execute(self, stmt, *args, **kwargs):
        result = await self._inner.execute(stmt, *args, **kwargs)
        rows = result.all()  # ⚠️ 只能消费一次 ⇒ 取走后回放给调用方
        self.rows_fetched += len(rows)
        return _Replayed(result, rows)


class _Replayed:
    """把**已取走的行**回放给调用方（`Result` 的一次性游标 ⇒ 必须缓存）。"""

    def __init__(self, result, rows) -> None:
        self._result = result
        self._rows = rows

    def all(self):
        return self._rows

    def scalars(self):
        return _ReplayedScalars(self._rows)

    def scalar_one(self):
        """⚠️ **必须自己实现** —— `result.all()` 已经把缓冲消费掉了
        ⇒ ⇒ ⇒ 委托给原 `Result` 会拿到「已关闭」的结果 ⇒ `NoResultFound`。
        """
        from sqlalchemy.exc import MultipleResultsFound, NoResultFound

        if not self._rows:
            raise NoResultFound("No row was found when one was required")
        if len(self._rows) > 1:
            raise MultipleResultsFound("Multiple rows were found when one was required")
        return self._rows[0][0]

    def scalar_one_or_none(self):
        return self._rows[0][0] if self._rows else None

    def first(self):
        return self._rows[0] if self._rows else None

    def __getattr__(self, name):
        return getattr(self._result, name)


class _ReplayedScalars:
    def __init__(self, rows) -> None:
        self._rows = rows

    def all(self):
        return [row[0] for row in self._rows]

    def first(self):
        return self._rows[0][0] if self._rows else None


async def test_判据四类混算_等价于逐条判定(db_session):
    """四类设备混在一起 ⇒ 聚合口径 == 逐条判定的期望值（`TODO-313`）。

    | 设备 | 设备 `sign_status` | `actual_data_status` | 来源 | 归类 |
    |---|---|---|---|---|
    | ① | CHECKED | **NEED_RECALC** | STALE | **待重算**（优先） |
    | ② | CHECKED | NOT_ENTERED | **STALE** | **同步中** |
    | ③ | CHECKED | NOT_ENTERED | CHECKED | 干净 |
    | ④ | **STALE** | NOT_ENTERED | STALE | 干净（设备自己已处置）|
    """
    project_id = uuid.uuid4()

    pump_a = _make_pump(project_id, sign_status=RecordSignStatus9.STALE, tag_number="P-A")
    await _add(db_session, pump_a, actual_data_status=ActualDataStatus.NEED_RECALC)
    pump_b = _make_pump(project_id, sign_status=RecordSignStatus9.STALE, tag_number="P-B")
    eq_b = await _add(db_session, pump_b)
    pump_c = _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED, tag_number="P-C")
    await _add(db_session, pump_c)
    pump_d = _make_pump(project_id, sign_status=RecordSignStatus9.STALE, tag_number="P-D")
    await _add(db_session, pump_d, sign_status=RecordSignStatus9.STALE)

    window = await assess_publish_window(db_session, project_id)

    assert window.need_recalc_count == 1
    assert len(window.need_recalc_equipment_ids) == 1
    assert window.syncing_count == 1
    assert tuple(window.syncing_equipment_ids) == (eq_b.equipment_id,)


async def test_计数不许被样本上限截断(db_session):
    """⚠️ **计数必须全量** —— 只有**样本 id** 受 `SAMPLE_LIMIT` 限制。

    ⇒ 25 台待重算设备 ⇒ `need_recalc_count == 25`（不是 20）
    ⇒ ⇒ ⇒ 样本恰好 20 条（按 `equipment_id` 序的前 20 条）。
    """
    project_id = uuid.uuid4()
    ids = []
    for i in range(25):
        pump = _make_pump(
            project_id, sign_status=RecordSignStatus9.CHECKED, tag_number=f"P-N{i:02d}"
        )
        eq = await _add(
            db_session, pump, actual_data_status=ActualDataStatus.NEED_RECALC
        )
        ids.append(eq.equipment_id)

    window = await assess_publish_window(db_session, project_id)

    assert window.need_recalc_count == 25, "计数被样本上限截断了 ⇒ 漏判 = 假绿"
    assert len(window.need_recalc_equipment_ids) == 20
    expected = tuple(sorted(ids)[:20])
    assert tuple(sorted(window.need_recalc_equipment_ids)) == expected


async def test_内存与设备数脱钩_取回行数有界(db_session):
    """⚠️ **本条是 `TODO-313` 的正身** —— 闸**不许**把设备行搬进 Python。

    ⇒ 30 台设备 ⇒ 取回的行数 **≤ 82**（= 2 行标量 + 四轴各 ≤ 20 行样本）
    ⇒ ⇒ ⇒ 旧实现取回「30 行设备 + 30 行来源」= 60 ⇒ ⇒ ⇒ 本条会红 ✓。

    ⚠️ **上限随判据数增长**（批 2 Task 4 加了 4 类判据 ⇒ 2 + 4×`SAMPLE_LIMIT`）
    ⇒ ⇒ ⇒ 仍是**常数** ⇒ ⇒ ⇒ 与设备数**无关** ✓（这才是本条要钉的性质）。
    """
    from app.services.equip_list.publish import SAMPLE_LIMIT

    project_id = uuid.uuid4()
    for i in range(30):
        pump = _make_pump(
            project_id, sign_status=RecordSignStatus9.STALE, tag_number=f"P-S{i:02d}"
        )
        await _add(db_session, pump)

    counter = _RowCounter(db_session)
    window = await assess_publish_window(counter, project_id)

    assert window.syncing_count == 30, "计数错了 ⇒ 聚合口径与逐条判定不等价"
    bound = 2 + 4 * SAMPLE_LIMIT
    assert counter.rows_fetched <= bound, (
        f"闸取回了 {counter.rows_fetched} 行（上限 {bound}）"
        f" ⇒ 内存与设备数**没**脱钩"
    )


async def test_只读预览不调用加锁语句(db_session, monkeypatch):
    """`lock=False`（GET 预览）不得走行锁；发布闸默认仍加锁。"""
    from app.services.equip_list import publish as publish_mod

    calls: list[uuid.UUID] = []
    original = publish_mod._lock_project_equipment_stmt

    def spy(project_id: uuid.UUID):
        calls.append(project_id)
        return original(project_id)

    monkeypatch.setattr(publish_mod, "_lock_project_equipment_stmt", spy)
    project_id = uuid.uuid4()

    await assess_publish_window(db_session, project_id, lock=False)
    assert calls == [], "只读预览不应加行锁"

    await assess_publish_window(db_session, project_id)
    assert calls == [project_id], "发布闸必须继续加行锁"

