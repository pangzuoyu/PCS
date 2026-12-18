"""发布期**四类边界硬阻断**（批 2 Task 4 · `TODO-311` · 裁决 A1 ① · 严闸）。

裁决原文：「设备 `sign_status` 非 `CHECKED` ⇒ **硬阻断**；来源未知 ⇒ **硬阻断**；
项目**零设备行** ⇒ **硬阻断**；窗口**实际年龄**超限 ⇒ **硬阻断**」。

⇒ ⇒ ⇒ **四个码全是 409** ⇒ ⇒ ⇒ 且**显式声明救不了** ⇒ ⇒ ⇒
声明**只**能覆盖「尚未收敛」，**不能**覆盖「已经超龄」。

⚠️ **判据与盘点清单同源**（`app/services/equip_list/publish_readiness.py`）
⇒ ⇒ ⇒ 「清单说干净、闸拦下」结构上不可能发生。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.core.errors import PcsError
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList
from app.services.equip_list.publish import (
    MAX_WINDOW_SECONDS,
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
    sign_status=RecordSignStatus9.CHECKED,
    change_pending_since: datetime | None = None,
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
        change_pending_since=change_pending_since,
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
# ③ 零设备行 ⇒ 硬阻断
# ---------------------------------------------------------------------------


async def test_零设备_硬阻断(db_session):
    """项目一行设备都没有 ⇒ 一览表会是**空表** ⇒ 不许发布（409）。"""
    project_id = uuid.uuid4()

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_NO_EQUIPMENT"
    assert exc.value.status == 409


async def test_零设备_声明也救不了(db_session):
    """严闸 ⇒ 显式声明**不能**让空表发布出去。"""
    project_id = uuid.uuid4()

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=60, reason="接受"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_NO_EQUIPMENT"


# ---------------------------------------------------------------------------
# ① 设备非 CHECKED ⇒ 硬阻断
# ---------------------------------------------------------------------------


async def test_设备非CHECKED_硬阻断(db_session):
    """设备 `sign_status` = DRAFT（未签审）⇒ 409。"""
    project_id = uuid.uuid4()
    await _add(
        db_session,
        _make_pump(project_id),
        sign_status=RecordSignStatus9.DRAFT,
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED"
    assert exc.value.status == 409


async def test_设备非CHECKED_声明也救不了(db_session):
    """「含未签审设备」不能靠标注兜底 ⇒ 声明无效。"""
    project_id = uuid.uuid4()
    await _add(
        db_session,
        _make_pump(project_id),
        sign_status=RecordSignStatus9.DRAFT,
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=60, reason="接受"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED"


async def test_设备非CHECKED_先于来源未知报(db_session):
    """⚠️ **判定顺序**：①（非 CHECKED）先于 ②（来源未知）⇒ 一个请求一个码。"""
    project_id = uuid.uuid4()
    await _add(
        db_session,
        _make_pump(project_id),
        sign_status=RecordSignStatus9.DRAFT,
        source_module=None,
        source_record_id=None,
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED"


# ---------------------------------------------------------------------------
# ② 来源未知 ⇒ 硬阻断
# ---------------------------------------------------------------------------


async def test_来源模块为空_硬阻断(db_session):
    """来源模块为空 ⇒ 无法证明收敛 ⇒ 409。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id), source_module=None, source_record_id=None)

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN"
    assert exc.value.status == 409


async def test_来源模块不在八模块内_硬阻断(db_session):
    """来源模块是 `NOT_A_MODULE`（不在 8 模块真相源内）⇒ 409。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id), source_module="NOT_A_MODULE")

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN"


# ---------------------------------------------------------------------------
# ④ 窗口实际年龄超限 ⇒ 硬阻断（声明救不了）
# ---------------------------------------------------------------------------


async def test_窗口超龄_硬阻断(db_session):
    """最老未收敛来源已超过 `MAX_WINDOW_SECONDS` ⇒ 409。"""
    project_id = uuid.uuid4()
    old = datetime.now(UTC) - timedelta(seconds=MAX_WINDOW_SECONDS + 100)
    await _add(
        db_session,
        _make_pump(project_id, sign_status=RecordSignStatus9.STALE, change_pending_since=old),
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(db_session, project_id, None)
    assert exc.value.code == "EQUIP_LIST_PUBLISH_WINDOW_EXPIRED"
    assert exc.value.status == 409


async def test_窗口超龄_声明也救不了(db_session):
    """⚠️ **严闸的核心**：声明**只**能覆盖「尚未收敛」，**不能**覆盖「已经超龄」。

    ⇒ ⇒ ⇒ 即使给一份**合法**的声明（60 秒 + 理由）⇒ 仍是 409 超龄。
    """
    project_id = uuid.uuid4()
    old = datetime.now(UTC) - timedelta(seconds=MAX_WINDOW_SECONDS + 100)
    await _add(
        db_session,
        _make_pump(project_id, sign_status=RecordSignStatus9.STALE, change_pending_since=old),
    )

    with pytest.raises(PcsError) as exc:
        await assert_publish_allowed(
            db_session,
            project_id,
            WindowAcceptance(window_seconds=60, reason="业主同意"),
        )
    assert exc.value.code == "EQUIP_LIST_PUBLISH_WINDOW_EXPIRED"
    assert exc.value.status == 409


async def test_窗口未超龄_声明可放行(db_session):
    """未超龄（但仍开着）⇒ 声明**有效** ⇒ 放行 ⇒ 反证「超龄」才是拦截点。"""
    project_id = uuid.uuid4()
    fresh = datetime.now(UTC) - timedelta(seconds=10)
    await _add(
        db_session,
        _make_pump(project_id, sign_status=RecordSignStatus9.STALE, change_pending_since=fresh),
    )

    window = await assert_publish_allowed(
        db_session,
        project_id,
        WindowAcceptance(window_seconds=60, reason="业主同意"),
    )
    assert window.syncing_count == 1
    assert window.window_age_seconds is not None
    assert window.window_age_seconds < MAX_WINDOW_SECONDS


# ---------------------------------------------------------------------------
# 健康项目 ⇒ 放行
# ---------------------------------------------------------------------------


async def test_健康项目_放行(db_session):
    """设备 CHECKED + 来源 CHECKED + 来源模块合法 ⇒ 放行。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED))

    window = await assert_publish_allowed(db_session, project_id, None)
    assert window.total_equipment_count == 1
    assert window.not_checked_count == 0
    assert window.unknown_source_count == 0
    assert window.window_age_seconds is None


# ---------------------------------------------------------------------------
# 事实字段（窗口快照）
# ---------------------------------------------------------------------------


async def test_窗口快照_四类事实都带得上(db_session):
    """⚠️ **事实先于判定** ⇒ 快照要能说清「为什么被拦」。

    ⇒ 两台设备：① 来源模块为空（判据 ②）② 来源已变且超龄（判据 ④）
    ⇒ ⇒ ⇒ 两类事实**同时**出现在同一份快照里。
    """
    project_id = uuid.uuid4()
    old = datetime.now(UTC) - timedelta(seconds=MAX_WINDOW_SECONDS + 100)

    await _add(
        db_session,
        _make_pump(project_id, tag_number="P-UNK"),
        source_module=None,
        source_record_id=None,
    )
    await _add(
        db_session,
        _make_pump(
            project_id,
            sign_status=RecordSignStatus9.STALE,
            change_pending_since=old,
            tag_number="P-OLD",
        ),
    )

    window = await assess_publish_window(db_session, project_id)
    assert window.total_equipment_count == 2
    assert window.not_checked_count == 0
    assert window.unknown_source_count == 1
    assert len(window.unknown_source_equipment_ids) == 1
    assert window.window_age_seconds is not None
    assert window.window_age_seconds > MAX_WINDOW_SECONDS
    assert window.oldest_change_at is not None


async def test_窗口年龄_无未收敛来源时为None(db_session):
    """⚠️ `None` = 「没有未收敛的来源」⇒ **不是** 0（0 会与「刚变」混淆）。"""
    project_id = uuid.uuid4()
    await _add(db_session, _make_pump(project_id, sign_status=RecordSignStatus9.CHECKED))

    window = await assess_publish_window(db_session, project_id)
    assert window.window_age_seconds is None
    assert window.oldest_change_at is None
