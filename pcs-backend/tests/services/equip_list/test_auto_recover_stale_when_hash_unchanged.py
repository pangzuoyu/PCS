"""「重算哈希不变 ⇒ 自动恢复 `CHECKED`」（批 2 Task 9 · `TODO-301` ③ · 裁决 A3-①）。

## 裁决原文（`docs/ce-decisions/2026-12-17-open-item-rulings.md`）

> 来源 `STALE` 且**重算哈希不变** ⇒ **联动恢复** `CHECKED`（自动，不走人工）。

## 判据（**只有一条**，来源与设备共用）

`_compute_hash(row)`（**含** `sign_status` 列）== **血缘最新行**里的
`change_diff["hash"]` ⇒ ⇒ ⇒ 内容没变 ⇒ ⇒ ⇒ 恢复 `CHECKED`。

⚠️ **不许**拿「扫不到 lineage」（`latest is None`）当恢复理由 ⇒ ⇒ ⇒
否则刚被标 `STALE` 的记录会立刻被拉回来 ⇒ ⇒ ⇒ 抖动 ⇒ ⇒ ⇒ 用例钉死：
`latest is None` ⇒ **不动**（见 `test_stale_without_lineage_is_not_recovered`）。

⚠️ 判据**含** `sign_status` 列 ⇒ ⇒ ⇒ 基线必须是「记录当时就是 `STALE`」
时算出来的 ⇒ ⇒ ⇒ 用例照 `finalize_calc_record` 的顺序造
（先落 `record_hash`、**再**算基线）⇒ ⇒ ⇒ 与生产形状一致。

## 三条用例（+ 一条守卫）

| 用例 | 钉住什么 |
|---|---|
| `test_stale_with_unchanged_hash_auto_recovers` | 哈希不变 ⇒ 回 `CHECKED` |
| `test_stale_with_changed_hash_stays_stale` | 哈希变了 ⇒ **仍 `STALE`**（不许被顺手改绿）|
| `test_device_follows_source_recovery` | 来源回 `CHECKED` ⇒ 设备（`STALE`）跟着回 `CHECKED` |
| `test_stale_without_lineage_is_not_recovered` | 扫不到血缘 ⇒ **不动**（不许拿「没基线」当恢复理由）|
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# 造数据
# ---------------------------------------------------------------------------


def _make_pump(*, sign_status: RecordSignStatus9) -> PumpResult:
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number=f"P-{uuid.uuid4().hex[:6]}",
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


async def _write_baseline(db_session, pump: PumpResult) -> str:
    """按 `finalize_calc_record` 的顺序造基线血缘 ⇒ 返回基线哈希。

    顺序：**先**落 `record_hash`（`compute_record_hash`）⇒ **再**算
    `_compute_hash`（血缘里存的就是它）⇒ ⇒ ⇒ 这才是生产里的形状。

    ⚠️ 中间那次 `refresh` 是**关键** ⇒ ⇒ ⇒ `created_at` / `updated_at` 这类
    `server_default` / `onupdate` 列必须**从库里取回**才能算 ⇒ ⇒ ⇒ 否则
    用例里的基线与扫描时的当前哈希**形状不同** ⇒ ⇒ ⇒ 用例会因「假不一致」
    而绿/红 ⇒ ⇒ ⇒ 钉不住真口径。
    """
    from app.models.system import DataLineage
    from app.services.calc_lineage import compute_record_hash
    from app.services.lineage import _compute_hash

    await db_session.flush()
    pump.record_hash = compute_record_hash(pump)
    await db_session.flush()
    await db_session.refresh(pump)
    baseline = _compute_hash(pump)

    db_session.add(
        DataLineage(
            record_type=pump.__class__.__name__,
            record_id=pump.pump_id,
            source="CALC",
            change_summary="recalc baseline",
            change_diff_json={"hash": baseline},
            occurred_at=datetime.now(UTC),
        )
    )
    await db_session.flush()
    return baseline


async def _mutate_data(db_session, pump: PumpResult) -> None:
    """改一个数据列（模拟「重算之后数据又变了」）⇒ 当前哈希 ≠ 基线。"""
    pump.basic_info_json = {"_probe": "changed", "changed": True}
    await db_session.flush()


async def _sign_status_of(db_session, pump: PumpResult) -> str:
    row = await db_session.get(PumpResult, pump.pump_id)
    assert row is not None
    return row.sign_status.value


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


async def test_stale_with_unchanged_hash_auto_recovers(db_session):
    """来源 `STALE` + **重算后哈希没变** ⇒ 自动回 `CHECKED`（**不走人工**）。"""
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await _write_baseline(db_session, pump)

    await CIAEngine(db_session).scan_stale()

    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.CHECKED.value
    ), "哈希没变却没自动恢复"


async def test_stale_with_changed_hash_stays_stale(db_session):
    """来源 `STALE` + **重算后哈希变了** ⇒ **仍 `STALE`**（等人工处置）。

    ⚠️ 这条**不许**被顺手改绿 ⇒ ⇒ ⇒ 「哈希变了还自动恢复」= 无条件放开
    ⇒ ⇒ ⇒ 与裁决「重算哈希不变 ⇒ 恢复」完全相反。
    """
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await _write_baseline(db_session, pump)
    await _mutate_data(db_session, pump)

    await CIAEngine(db_session).scan_stale()

    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.STALE.value
    ), "哈希变了还自动恢复 ⇒ 判据被放宽了"


async def test_stale_without_lineage_is_not_recovered(db_session):
    """来源 `STALE` + **扫不到血缘** ⇒ **不动**（不许拿「没基线」当恢复理由）。"""
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await db_session.flush()

    await CIAEngine(db_session).scan_stale()

    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.STALE.value
    ), "没有血缘基线就恢复 ⇒ 没有判据"


async def test_device_follows_source_recovery(db_session):
    """来源自动恢复 ⇒ 设备（`STALE`）跟着回 `CHECKED`（**联动**恢复）。

    ⚠️ 设备侧的判据**同样**是「哈希不变」⇒ ⇒ ⇒ **不是**「来源状态 = CHECKED」
    ⇒ ⇒ ⇒ 来源**人工**恢复（不走哈希判据）时**不许**把设备拉回来
    ⇒ ⇒ ⇒ 绕过人工 STALE 处置（见
    `tests/services/equip_list/test_source_state_linkage_same_state.py`
    的 `test_source_checked_does_not_move_device`）。
    """
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await _write_baseline(db_session, pump)
    eq = _make_equipment(pump, sign_status=RecordSignStatus9.STALE)
    db_session.add(eq)
    await db_session.flush()

    await CIAEngine(db_session).scan_stale()

    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.CHECKED.value
    ), "来源没自动恢复"
    await db_session.refresh(eq)
    assert (
        eq.sign_status == RecordSignStatus9.CHECKED
    ), "来源恢复了，设备没跟着恢复"
    assert eq.equipment_status == "N", "恢复不该改设备生命周期状态"


async def test_recovered_record_does_not_flap_back_to_stale(db_session):
    """恢复后**再扫一轮** ⇒ 仍 `CHECKED`（不许抖动）。

    ⚠️ `_compute_hash` **含** `sign_status` 列 ⇒ ⇒ ⇒ 恢复把 `STALE` 改成
    `CHECKED` 后当前哈希随之改变 ⇒ ⇒ ⇒ **必须刷新基线** ⇒ ⇒ ⇒ 否则**下一轮**
    扫描会拿「`STALE` 态的基线」比「`CHECKED` 态的当前值」⇒ ⇒ ⇒ 又把它标回
    `STALE` ⇒ ⇒ ⇒ 抖动（恢复等于没做 ⇒ ⇒ ⇒ 每分钟一次 `STALE` ⇄ `CHECKED`）。
    """
    from app.services.cia_engine import CIAEngine

    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await _write_baseline(db_session, pump)

    engine = CIAEngine(db_session)
    await engine.scan_stale()
    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.CHECKED.value
    ), "第一轮没恢复"

    marked = await engine.scan_stale()

    assert marked == 0, "第二轮又把恢复的记录标回 STALE 了 ⇒ ⇒ ⇒ 抖动"
    assert (
        await _sign_status_of(db_session, pump)
        == RecordSignStatus9.CHECKED.value
    ), "恢复后又被标回 STALE ⇒ ⇒ ⇒ 抖动"
