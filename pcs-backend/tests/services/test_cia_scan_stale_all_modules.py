"""CIA 哈希扫描扩到**全部 8 个来源模块**（批 2 Task 7 · `TODO-306`）。

## 为什么要这个文件

`TODO-306`：`scan_stale` 此前**只扫 `PipingResult`** ⇒ ⇒ ⇒ 设备来源模块
（PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL）
**永远不会被哈希扫描自动标 STALE** ⇒ ⇒ ⇒ 「数据改了但设备表看不出来」。

⇒ ⇒ ⇒ 真相源是 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`
（**不手抄第二张表**）⇒ ⇒ ⇒ 本文件**参数化跑 8 个模块**。

## 每条用例必须自备「基线」（否则它会在**错的地方**绿 ⇒ ⇒ ⇒ 假绿）

`_scan_one_class` 的比对是「**当前** `_compute_hash(row)` vs **血缘里**的
baseline hash」⇒ ⇒ ⇒ `latest is None` ⇒ **直接 `continue`**
⇒ ⇒ ⇒ 用例里**必须**造出两样东西：

1. 一行 `sign_status == CHECKED` 的来源记录；
2. 一行 `data_lineage`（`record_type` = 该 ORM 类名 · `record_id` = 该行主键 ·
   `change_diff_json = {"hash": <基线>}`）。

⇒ ⇒ ⇒ 基线怎么造才算「贴近真实」：`finalize_calc_record` 的顺序是
**先** `record.record_hash = compute_record_hash(record)` **再**写血缘
（`change_diff["hash"] = _compute_hash(record)`）⇒ ⇒ ⇒ 基线**含** `record_hash`
列的参与 ⇒ ⇒ ⇒ 用例照这个顺序造（先落 `record_hash`、再算基线）⇒ ⇒ ⇒
随后**改一个数据列**（模拟「算完之后数据被改了」）⇒ ⇒ ⇒ 当前哈希 ≠ 基线
⇒ ⇒ ⇒ 扫描判得出来。

⚠️ **不许**拿「随手写的 64 个 0」当基线 ⇒ ⇒ ⇒ 那与真实形状不符 ⇒ ⇒ ⇒
用例会钉住一个现实中不成立的口径。

⚠️ **全用例只用 `flush()`、不 `commit()`** —— `commit()` 会 expire 掉实例
⇒ ⇒ ⇒ 随后 `setattr` 会触发同步刷新 ⇒ ⇒ ⇒ async 下 `MissingGreenlet`。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from app.core.enums import RecordSignStatus9
from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# 造一行「最小但合法」的记录
# ---------------------------------------------------------------------------


def _value_for(col, tag: str) -> object:
    """给一个 NOT NULL 且无默认值的列造值。"""
    kind = type(col.type).__name__
    if kind == "JSONB":
        return {"_probe": tag}
    if kind == "Float":
        return 0.0
    if kind == "Integer":
        return 0
    if kind == "Boolean":
        return False
    if kind == "Uuid":
        return uuid.uuid4()
    # String ⇒ 唯一值（`tag_number` 上有唯一约束 ⇒ 不能重）
    return f"{tag}-{col.name}-{uuid.uuid4().hex[:8]}"


def _data_column(cols, tag: str):
    """挑一个「**数据列**」—— 用例用它模拟「算完之后数据被改了」。

    ⚠️ 优先 **NOT NULL 的 JSONB**（真实计算结果就住那儿）⇒ ⇒ ⇒
    其次 NOT NULL 的 Float ⇒ ⇒ ⇒ 最后退到 NOT NULL 的非 `tag_number` String
    （COOL_TOWER / PSYCHRO 只有它俩）⇒ ⇒ ⇒ **不挑 nullable 列**
    （nullable 的 JSONB 可能是「顺手填的空壳」⇒ 不贴近真实）。
    """
    for want in ("JSONB", "Float"):
        for col in cols:
            if type(col.type).__name__ == want and not col.nullable:
                return col
    for col in cols:
        if (
            type(col.type).__name__ == "String"
            and not col.nullable
            and col.name != "tag_number"
        ):
            return col
    raise AssertionError(f"{tag} 找不到可改的数据列")


def _make_row(cls, db_session, *, tag: str, sign_status=RecordSignStatus9.CHECKED):
    """造一行记录（**不含**血缘 —— 血缘另造，见 `_write_baseline`）。"""
    cols = list(cls.__table__.columns)
    kwargs = {}
    for col in cols:
        if col.primary_key or col.default is not None or col.server_default is not None:
            continue
        if not col.nullable:
            kwargs[col.name] = _value_for(col, tag)
    row = cls(sign_status=sign_status, **kwargs)
    db_session.add(row)
    return row


def _pk_of(row) -> uuid.UUID:
    """取主键值（**不硬编码 pk 列名** ⇒ 换表不用改用例）。"""
    return getattr(row, row.__mapper__.primary_key[0].key)


async def _write_baseline(db_session, row) -> str:
    """按 `finalize_calc_record` 的顺序造基线血缘 ⇒ 返回基线哈希。

    顺序：**先**落 `record_hash`（`compute_record_hash`）⇒ **再**算
    `_compute_hash`（血缘里存的就是它）⇒ ⇒ ⇒ 这才是生产里的形状。
    """
    from app.models.system import DataLineage
    from app.services.calc_lineage import compute_record_hash
    from app.services.lineage import _compute_hash

    await db_session.flush()
    row.record_hash = compute_record_hash(row)
    await db_session.flush()
    baseline = _compute_hash(row)

    db_session.add(
        DataLineage(
            record_type=row.__class__.__name__,
            record_id=_pk_of(row),
            source="CALC",
            change_summary="baseline",
            change_diff_json={"hash": baseline},
            occurred_at=datetime.now(UTC),
        )
    )
    await db_session.flush()
    return baseline


async def _mutate_data(db_session, row, *, tag: str) -> None:
    """改一个数据列（模拟「算完之后数据被改了」）⇒ 当前哈希 ≠ 基线。"""
    cols = list(row.__class__.__table__.columns)
    col = _data_column(cols, tag)
    if type(col.type).__name__ == "JSONB":
        setattr(row, col.name, {"_probe": tag, "changed": True})
    elif type(col.type).__name__ == "Float":
        setattr(row, col.name, 1.25)
    else:
        setattr(row, col.name, f"{tag}-changed-{uuid.uuid4().hex[:8]}")
    await db_session.flush()


async def _sign_status_of(db_session, cls, pk) -> str:
    row = await db_session.get(cls, pk)
    assert row is not None
    return row.sign_status.value


# ---------------------------------------------------------------------------
# 一 · 8 个模块**各**能被哈希扫描判出 STALE
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", SOURCE_MODULE_SPECS, ids=lambda s: s.module)
async def test_scan_stale_marks_each_source_module(db_session, spec):
    """该模块的行：哈希与血缘基线不符 ⇒ **被标 STALE**。"""
    from app.services.cia_engine import CIAEngine

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await _write_baseline(db_session, row)
    await _mutate_data(db_session, row, tag=spec.module)

    pk = _pk_of(row)
    marked = await CIAEngine(db_session).scan_stale()

    assert marked == 1, f"{spec.module} 的行没被标 STALE（marked={marked}）"
    assert (
        await _sign_status_of(db_session, spec.orm_cls, pk)
        == RecordSignStatus9.STALE.value
    )


# ---------------------------------------------------------------------------
# 二 · 一条**失败**不炸整轮（savepoint 隔离）
# ---------------------------------------------------------------------------


async def test_scan_stale_isolates_per_record_savepoint(db_session, monkeypatch):
    """同一模块两行：一条被状态机拒 ⇒ 跳过 ⇒ **另一条照标**。

    ⚠️ 批 6 · TODO-340 补齐同状态矩阵后 `CHANGED → STALE` 变为合法边 ⇒
    用例用 monkeypatch 模拟状态机对 `PUMP-bad` 抛 `InvalidTransition`，
    守的仍是「**被拒的那条不炸掉整轮**」（savepoint 逐条隔离）。
    """
    from app.services.cia_engine import CIAEngine
    from app.services.state_machine import InvalidTransition

    original = CIAEngine._mark_stale

    async def fake_mark_stale(self, record, reason):
        if getattr(record, "tag_number", "").startswith("PUMP-bad"):
            raise InvalidTransition("CHANGED", "simulated-reject")
        return await original(self, record, reason)

    monkeypatch.setattr(CIAEngine, "_mark_stale", fake_mark_stale)

    spec = next(s for s in SOURCE_MODULE_SPECS if s.module == "PUMP")

    ok_row = _make_row(
        spec.orm_cls, db_session, tag="PUMP-ok", sign_status=RecordSignStatus9.CHECKED
    )
    await _write_baseline(db_session, ok_row)
    await _mutate_data(db_session, ok_row, tag="PUMP-ok")

    bad_row = _make_row(
        spec.orm_cls, db_session, tag="PUMP-bad", sign_status=RecordSignStatus9.CHANGED
    )
    await _write_baseline(db_session, bad_row)
    await _mutate_data(db_session, bad_row, tag="PUMP-bad")

    ok_pk = _pk_of(ok_row)
    bad_pk = _pk_of(bad_row)

    marked = await CIAEngine(db_session).scan_stale()

    assert marked == 1, "被拒的那条把整轮带崩了（或两条都标了）"
    assert (
        await _sign_status_of(db_session, spec.orm_cls, ok_pk)
        == RecordSignStatus9.STALE.value
    )
    assert (
        await _sign_status_of(db_session, spec.orm_cls, bad_pk)
        == RecordSignStatus9.CHANGED.value
    )


# ---------------------------------------------------------------------------
# 三 · 覆盖面**不许**悄悄缩小（`PipingResult` 仍在扫）
# ---------------------------------------------------------------------------


async def test_scan_stale_still_scans_piping_result(db_session):
    """⚠️ **不许**把 `PipingResult` 扫没了（它**不在**设备来源模块表内）。

    ⇒ ⇒ ⇒ 扩到 8 模块是**加**，不是**换** ⇒ ⇒ ⇒ 管网计算结果照旧能被标 STALE。
    """
    from app.models.calc import PipingResult
    from app.services.cia_engine import CIAEngine

    row = _make_row(PipingResult, db_session, tag="PIPE")
    await _write_baseline(db_session, row)
    await _mutate_data(db_session, row, tag="PIPE")

    pk = _pk_of(row)
    marked = await CIAEngine(db_session).scan_stale()
    assert marked == 1, "PipingResult 不再被扫了（覆盖面缩小 ⇒ 回归）"

    assert (
        await _sign_status_of(db_session, PipingResult, pk)
        == RecordSignStatus9.STALE.value
    )


# ---------------------------------------------------------------------------
# 四 · 批量取基线（`TODO-337` N+1）· CIA 标注行不遮蔽 CALC 基线（`TODO-344`）
# ---------------------------------------------------------------------------


async def test_scan_stale_uses_batch_baseline_lookup(db_session, monkeypatch):
    """扫描不再逐行调 `tracker.latest()`（N+1 ⇒ 单次批量查询）。"""
    from app.services.cia_engine import CIAEngine
    from app.services.lineage import LineageTracker

    async def _boom(*args, **kwargs):
        raise AssertionError("扫描仍逐行调用 latest()（N+1 未消除）")

    monkeypatch.setattr(LineageTracker, "latest", _boom)

    spec = next(s for s in SOURCE_MODULE_SPECS if s.module == "PUMP")
    for tag in ("PUMP-batch-a", "PUMP-batch-b"):
        row = _make_row(spec.orm_cls, db_session, tag=tag)
        await _write_baseline(db_session, row)
        await _mutate_data(db_session, row, tag=tag)

    marked = await CIAEngine(db_session).scan_stale()
    assert marked == 2


async def test_cia_mark_stale_row_does_not_shadow_calc_baseline(db_session):
    """CIA 标 `STALE` 落的那条血缘（无 `hash` 键）不遮蔽 CALC 基线。

    场景：行被标 `STALE` 后恢复为 `CHECKED`，随后数据又变化 ⇒ 仍应再次
    判出 `STALE`（此前最新血缘是 CIA 标注行 ⇒ 取不到基线 ⇒ 永远漏判）。
    """
    from app.services.cia_engine import CIAEngine

    spec = next(s for s in SOURCE_MODULE_SPECS if s.module == "PUMP")
    row = _make_row(spec.orm_cls, db_session, tag="PUMP-shadow")
    await _write_baseline(db_session, row)
    await _mutate_data(db_session, row, tag="PUMP-shadow")
    pk = _pk_of(row)

    engine = CIAEngine(db_session)
    assert await engine.scan_stale() == 1

    # 模拟人工恢复为 CHECKED（不走状态机，单测只关心扫描基线查找）
    fresh = await db_session.get(spec.orm_cls, pk)
    assert fresh is not None
    fresh.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()

    # 再改一次数据 ⇒ 有基线就应再次标 STALE
    await _mutate_data(db_session, fresh, tag="PUMP-shadow-again")

    assert await engine.scan_stale() == 1
    assert (
        await _sign_status_of(db_session, spec.orm_cls, pk)
        == RecordSignStatus9.STALE.value
    )
