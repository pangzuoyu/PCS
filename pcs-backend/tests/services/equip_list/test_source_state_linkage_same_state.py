"""**来源状态 ⇒ 设备同状态**联动（批 2 Task 8 · `TODO-301` ①② · 裁决 A3-①）。

## 为什么有这个文件

SPEC P7 §4.3「状态联动 ⇒ 设备进入**相同状态**」⇒ ⇒ ⇒ 裁决 A3-①「**按 SPEC
改实现**」⇒ ⇒ ⇒ 而此前实现是：

| 来源状态 | 旧实现 | SPEC / 裁决口径 |
|---|---|---|
| `STALE` | 设备 `CHECKED` ⇒ 标 `STALE` | 设备 ⇒ `STALE` ✅ 一致 |
| `CHANGED` | 设备 `CHECKED` ⇒ 标 **`STALE`** | 设备 ⇒ **`CHANGED`** ❌ 偏差 |
| `CHANGE_PENDING` | **不动** | 设备 ⇒ `CHANGE_PENDING` ❌ 偏差 |
| `OBSOLETE` | **不动**（终态不可逆） | 设备 ⇒ `OBSOLETE` + `equipment_status='D'` ❌ 偏差 |

⇒ ⇒ ⇒ 本文件把**四条映射**逐条钉住（⇒ 设备行**不出现来源没有的状态**）。

## 用例形状

来源 = `PumpResult`（PUMP 模块）+ 一台**关联设备**（`source_module='PUMP'` ∧
`source_record_id` 指来源）⇒ ⇒ ⇒ 跑一轮 `sync_equipment_sources`（5 分钟兜底
cron 的本体）⇒ ⇒ ⇒ 断言设备的 `sign_status`。

⚠️ **来源不是 `CHECKED`** ⇒ ⇒ ⇒ 自动同步**不会**另建设备行 ⇒ ⇒ ⇒ 断言的是
「**联动**的结果」而不是「建行 + 联动」的混合结果。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList
from app.services.equip_list.linkage import sync_equipment_sources

pytestmark = pytest.mark.asyncio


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


def _make_equipment(pump: PumpResult) -> EquipmentList:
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
        sign_status=RecordSignStatus9.CHECKED,
    )


async def _pair(db_session, *, source_status: RecordSignStatus9):
    """造「来源 + 关联设备」⇒ 返回 (来源, 设备)。"""
    pump = _make_pump(sign_status=source_status)
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump)
    db_session.add(eq)
    await db_session.flush()
    return pump, eq


# ---------------------------------------------------------------------------
# 四条映射
# ---------------------------------------------------------------------------


async def test_source_stale_maps_device_stale(db_session):
    """来源 `STALE` ⇒ 设备 `STALE`（**旧口径已是这个** ⇒ 回归护栏）。"""
    _pump, eq = await _pair(db_session, source_status=RecordSignStatus9.STALE)

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1, "来源 STALE ⇒ 设备没被联动"
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.STALE


async def test_source_change_pending_does_not_move_device(db_session):
    """批 6 · TODO-341：来源 `CHANGE_PENDING` ⇒ 设备**不动**。

    撤销计划外的 `CHANGE_PENDING → CHANGED` FSM 边与联动目标；来源只是
    进入「获准修改中」，设备侧不跟着进中间态。
    """
    _pump, eq = await _pair(db_session, source_status=RecordSignStatus9.CHANGE_PENDING)

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0, "来源 CHANGE_PENDING ⇒ 设备不应被联动"
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED


async def test_source_changed_maps_device_changed(db_session):
    """来源 `CHANGED` ⇒ 设备 **`CHANGED`**（**不是** `STALE` ⇒ 旧口径的偏差）。

    ⚠️ 旧实现把 `CHANGED` 与 `STALE` 一视同仁 ⇒ ⇒ ⇒ 设备落 `STALE` ⇒ ⇒ ⇒
    「已变更」与「已陈旧」在设备侧**分不开** ⇒ ⇒ ⇒ 设备台账表达不出差异。
    """
    _pump, eq = await _pair(db_session, source_status=RecordSignStatus9.CHANGED)

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1, "来源 CHANGED ⇒ 设备没被联动"
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHANGED


async def test_source_obsolete_maps_device_obsolete_and_equipment_status_d(db_session):
    """来源 `OBSOLETE` ⇒ 设备 `OBSOLETE` **且** `equipment_status='D'`（拆除）。

    ⚠️ 旧口径「不动」⇒ ⇒ ⇒ 来源作废了、设备还活着 ⇒ ⇒ ⇒ 设备台账继续对外
    呈现一台**已作废**的设备 ⇒ ⇒ ⇒ 这是本次裁决要治的偏差。

    ⚠️ `equipment_status='D'`（Delete/拆除）= 裁决 A3-① 明写的联动结果 ⇒ ⇒ ⇒
    设备行同时表达「签审终态 = OBSOLETE」与「生命周期 = 拆除」。
    """
    _pump, eq = await _pair(db_session, source_status=RecordSignStatus9.OBSOLETE)

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 1, "来源 OBSOLETE ⇒ 设备没被联动"
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.OBSOLETE
    assert eq.equipment_status == "D"
    assert eq.equipment_status_before_obsolete == "N", (
        "TODO-339：作废联动前必须保存原 equipment_status"
    )


# ---------------------------------------------------------------------------
# 不许**越界**联动
# ---------------------------------------------------------------------------


async def test_source_checked_does_not_move_device(db_session):
    """来源 `CHECKED` ⇒ 设备**不动**（自动恢复是 Task 9 的活儿 ⇒ 此处不许越界）。

    ⚠️ 「来源关闭 ⇒ 设备回 `CHECKED`」的**自动恢复**判据是「**重算哈希不变**」
    ⇒ ⇒ ⇒ 不是「来源状态 = CHECKED」⇒ ⇒ ⇒ 本 Task **只做同状态联动**
    ⇒ ⇒ ⇒ 「来源 CHECKED ⇒ 设备不动」这条得钉住（否则 Task 9 之前的实现
    会把设备拉回 `CHECKED` ⇒ ⇒ ⇒ 绕过人工 STALE 处置）。
    """
    _pump, eq = await _pair(db_session, source_status=RecordSignStatus9.CHECKED)

    result = await sync_equipment_sources(db_session)

    assert result["marked"] == 0
    await db_session.refresh(eq)
    assert eq.sign_status == RecordSignStatus9.CHECKED
    assert eq.equipment_status == "N"


# ---------------------------------------------------------------------------
# TODO-340 · 完整同状态矩阵（设备态 × 来源态）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("device_state", "source_state", "expected"),
    [
        # source STALE
        (RecordSignStatus9.CHECKED, RecordSignStatus9.STALE, RecordSignStatus9.STALE),
        (RecordSignStatus9.STALE, RecordSignStatus9.STALE, RecordSignStatus9.STALE),
        (RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.STALE, RecordSignStatus9.STALE),
        (RecordSignStatus9.CHANGED, RecordSignStatus9.STALE, RecordSignStatus9.STALE),
        # source CHANGED
        (RecordSignStatus9.CHECKED, RecordSignStatus9.CHANGED, RecordSignStatus9.CHANGED),
        (RecordSignStatus9.STALE, RecordSignStatus9.CHANGED, RecordSignStatus9.CHANGED),
        (RecordSignStatus9.CHANGED, RecordSignStatus9.CHANGED, RecordSignStatus9.CHANGED),
        # source OBSOLETE
        (RecordSignStatus9.CHECKED, RecordSignStatus9.OBSOLETE, RecordSignStatus9.OBSOLETE),
        (RecordSignStatus9.STALE, RecordSignStatus9.OBSOLETE, RecordSignStatus9.OBSOLETE),
        (RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.OBSOLETE, RecordSignStatus9.OBSOLETE),
        (RecordSignStatus9.CHANGED, RecordSignStatus9.OBSOLETE, RecordSignStatus9.OBSOLETE),
        # source CHANGE_PENDING ⇒ 设备不动（TODO-341）
        (RecordSignStatus9.CHECKED, RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.CHECKED),
        (RecordSignStatus9.STALE, RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.STALE),
        (RecordSignStatus9.CHANGED, RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.CHANGED),
        # CHANGE_PENDING 设备 + 来源 CHANGED：计划外边已撤 ⇒ 无直连转移，不动
        (
            RecordSignStatus9.CHANGE_PENDING,
            RecordSignStatus9.CHANGED,
            RecordSignStatus9.CHANGE_PENDING,
        ),
    ],
)
async def test_device_source_state_matrix(
    db_session, device_state, source_state, expected
):
    """设备态 × 来源态同状态矩阵（TODO-340 / TODO-341）。"""
    pump = _make_pump(sign_status=source_state)
    db_session.add(pump)
    await db_session.flush()
    eq = _make_equipment(pump)
    eq.sign_status = device_state
    db_session.add(eq)
    await db_session.flush()

    await sync_equipment_sources(db_session)

    await db_session.refresh(eq)
    assert eq.sign_status == expected
    if expected == RecordSignStatus9.OBSOLETE:
        assert eq.equipment_status == "D"
        if device_state != RecordSignStatus9.OBSOLETE:
            assert eq.equipment_status_before_obsolete is not None


async def test_change_pending_to_changed_linkage_edge_revoked():
    """TODO-341：撤销 `CHANGE_PENDING → CHANGED` 的 FSM 边与联动映射。"""
    from app.core.enums import StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS, LINK_TRANSITIONS

    assert (
        RecordSignStatus9.CHANGE_PENDING,
        StateTransition.MARK_CHANGED,
    ) not in ALLOWED_TRANSITIONS
    assert (
        RecordSignStatus9.CHANGE_PENDING,
        RecordSignStatus9.CHANGED,
    ) not in LINK_TRANSITIONS
    assert (
        RecordSignStatus9.CHECKED,
        RecordSignStatus9.CHANGE_PENDING,
    ) not in LINK_TRANSITIONS
