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


def _make_pump(project_id: uuid.UUID, *, sign_status=RecordSignStatus9.STALE):
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=project_id,
        workspace_id=uuid.uuid4(),
        tag_number="P-1001",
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

    ⇒ 断言打在**生产 builder**上（`publish._locked_equipment_stmt`）
    ⇒ ⇒ ⇒ 删掉锁 / 删掉 `populate_existing`，本用例照样红。
    """
    from sqlalchemy.dialects import postgresql

    from app.services.equip_list.publish import _locked_equipment_stmt

    stmt = _locked_equipment_stmt(uuid.uuid4())
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql
    assert stmt._execution_options.get("populate_existing") is True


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
