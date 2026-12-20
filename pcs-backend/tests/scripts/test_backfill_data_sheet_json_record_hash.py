"""批 4b 回填脚本（`TODO-026`）· 加列后把过期的哈希 / 血缘基线刷回来。

覆盖：
- `record_hash` 重算（加列 ⇒ 存量行哈希载荷变了 ⇒ 不刷会误报 hash_changed）
- `vessel_results` 的 CIA 基线刷新（`change_diff_json["hash"]` = 全列哈希）
- `change_diff_json["record_hash"]` 一并刷新（`change_impact` 拿它跟当前令牌比）
- 幂等（跑两遍 ⇒ 值不变）
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.enums import RecordSignStatus9, StreamSignStatus
from app.models.calc import (
    CostEstResult,
    FiltrationResult,
    PumpResult,
    RestrictionResult,
    SepEquipResult,
    VesselResult,
)
from app.models.project import Project, Stream, Workspace
from app.schemas.stream import StreamCreate
from app.services.calc_lineage import (
    backfill_record_hash,
    compute_content_hash,
    compute_record_hash,
    finalize_calc_record,
)
from app.services.lineage import LineageTracker, _compute_hash
from app.services.vessel import vessel_persist
from app.services.vessel.vessel_service import (
    VesselHydraulicsInput,
    VesselSizingInput,
)
from scripts.backfill_data_sheet_json_record_hash import _refresh_lineage_baselines

pytestmark = pytest.mark.asyncio

_STALE_HASH = "0" * 16


@pytest.fixture
async def checked_stream(db) -> Stream:
    """CHECKED 状态 Stream（vessel 计算入口要求）。"""
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="回填测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db.add(proj)
    await db.flush()

    from app.services.stream_service import StreamService

    sp, _ = await StreamService.create(
        db,
        StreamCreate(
            project_id=proj.project_id,
            workspace_id=proj.workspace_id,
            stream_name="S-BF-101",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            temp=80.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"74-98-6": 0.3, "106-97-8": 0.7},
        ),
        actor=uuid.uuid4(),
    )
    sp.sign_status = StreamSignStatus.CHECKED
    await db.commit()
    await db.refresh(sp)
    return sp


def _sizing_input() -> VesselSizingInput:
    return VesselSizingInput(
        vessel_type="VERTICAL",
        rho_L_kg_m3=850.0,
        rho_V_kg_m3=1.2,
        liquid_flow_m3_s=0.005,
        vapor_flow_m3_s=0.5,
        residence_time_min=5.0,
        K_factor_ms=0.03,
    )


def _hydraulics_input() -> VesselHydraulicsInput:
    return VesselHydraulicsInput(
        D_m=2.0,
        L_m=5.0,
        h0_m=1.0,
        d_orifice_m=0.05,
        Cd_orifice=0.62,
        Q_in_liquid_m3_s=0.005,
        d_overflow_m=0.1,
        h_overflow_m=1.0,
        Cd_overflow=0.62,
        orientation="vertical",
        thermal_breathing_factor=1.0,
    )


async def _make_result(db, stream: Stream) -> VesselResult:
    data = await vessel_persist.persist_vessel_calculate(
        db,
        source_stream_id=stream.stream_id,
        sizing_input=_sizing_input(),
        hydraulics_input=_hydraulics_input(),
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(VesselResult).where(VesselResult.vessel_id == data["calc_id"])
        )
    ).scalar_one()
    return row


async def _latest_lineage(db, row: VesselResult):
    tracker = LineageTracker(db)
    return await tracker.latest(
        record_type="VesselResult", record_id=row.vessel_id
    )


async def test_backfill_refreshes_record_hash_and_baseline(db, checked_stream) -> None:
    """加列后的存量行：哈希与血缘基线都刷成当前值。"""
    row = await _make_result(db, checked_stream)

    # 模拟「加列了、还没回填」的存量状态：哈希与基线都是旧值
    row.record_hash = _STALE_HASH
    entry = await _latest_lineage(db, row)
    entry.change_diff_json = {
        **(entry.change_diff_json or {}),
        "hash": "old-full-hash",
        "record_hash": _STALE_HASH,
    }
    await db.commit()

    # 回填
    assert await backfill_record_hash(db, VesselResult) == 1
    assert await _refresh_lineage_baselines(db, VesselResult) == 1
    await db.commit()

    await db.refresh(row)
    assert row.record_hash == compute_record_hash(row)
    assert row.record_hash != _STALE_HASH

    entry = await _latest_lineage(db, row)
    diff = entry.change_diff_json or {}
    assert diff["hash"] == _compute_hash(row)
    assert diff["record_hash"] == row.record_hash
    assert diff["content_hash"] == compute_content_hash(row)


async def test_backfill_is_idempotent(db, checked_stream) -> None:
    """回填跑两遍 ⇒ 值不变（可重复执行）。"""
    row = await _make_result(db, checked_stream)
    row.record_hash = _STALE_HASH
    await db.commit()

    for _ in range(2):
        await backfill_record_hash(db, VesselResult)
        await _refresh_lineage_baselines(db, VesselResult)
        await db.commit()
        await db.refresh(row)

    first_hash = row.record_hash
    first_baseline = (await _latest_lineage(db, row)).change_diff_json["hash"]

    await backfill_record_hash(db, VesselResult)
    await _refresh_lineage_baselines(db, VesselResult)
    await db.commit()
    await db.refresh(row)

    assert row.record_hash == first_hash
    assert (await _latest_lineage(db, row)).change_diff_json["hash"] == first_baseline


# ---------------------------------------------------------------------------
# 批 R1 · #4/#19/#20：STALE 标注不污染 / 7 表覆盖 / content_hash 刷新
# ---------------------------------------------------------------------------


async def _calc_baseline(db, record):
    from app.services.lineage import _record_pk

    baselines = await LineageTracker(db).latest_baseline_many(
        record_type=record.__class__.__name__,
        record_ids=[_record_pk(record)],
    )
    return baselines.get(_record_pk(record))


async def test_backfill_leaves_stale_annotation_untouched_and_record_stale(
    db, checked_stream
) -> None:
    """STALE 标注行不被注入 hash，回填 + 扫描后记录仍 STALE（#4）。"""
    from datetime import UTC, datetime, timedelta

    from app.models.system import DataLineage
    from app.services.cia_engine import CIAEngine

    row = await _make_result(db, checked_stream)
    row.sign_status = RecordSignStatus9.STALE
    row.record_hash = _STALE_HASH
    db.add(
        DataLineage(
            record_type="VesselResult",
            record_id=row.vessel_id,
            source="CIA",
            change_summary="hash mismatch → STALE",
            change_diff_json={"old": "a", "new": "b"},
            occurred_at=datetime.now(UTC) + timedelta(seconds=5),
        )
    )
    await db.commit()

    assert await backfill_record_hash(db, VesselResult) == 1
    assert await _refresh_lineage_baselines(db, VesselResult) == 1
    await db.commit()

    annotation = (
        await db.execute(
            select(DataLineage)
            .where(
                DataLineage.record_id == row.vessel_id,
                DataLineage.source == "CIA",
            )
            .order_by(DataLineage.occurred_at.desc())
        )
    ).scalars().first()
    assert annotation is not None
    assert "hash" not in (annotation.change_diff_json or {})

    await CIAEngine(db).scan_stale()
    await db.refresh(row)
    assert row.sign_status == RecordSignStatus9.STALE


def _minimal_row(cls, tag: str):
    """给 4 张非扫描表造一行最小合法记录。"""
    kwargs: dict = {}
    for col in cls.__table__.columns:
        if col.primary_key or col.default is not None or col.server_default is not None:
            continue
        if col.nullable:
            continue
        kind = type(col.type).__name__
        if kind == "JSONB":
            val = {"_probe": tag}
        elif kind in ("Float", "Numeric"):
            val = 0.0
        elif kind == "Integer":
            val = 0
        elif kind == "Boolean":
            val = False
        elif kind == "Uuid":
            val = uuid.uuid4()
        else:
            val = f"{tag}-{col.name}-{uuid.uuid4().hex[:8]}"
        kwargs[col.name] = val
    return cls(**kwargs)


@pytest.mark.parametrize(
    "model",
    [FiltrationResult, CostEstResult, SepEquipResult, RestrictionResult],
    ids=lambda m: m.__name__,
)
async def test_backfill_makes_non_scan_tables_confirm_no_change(db, model) -> None:
    """4 张非 CIA 扫描表也刷新基线 ⇒ confirm 判定 NO_CHANGE（#19）。"""
    from app.api.v1.change_impact import _classify_change
    from app.services.lineage import _record_pk

    row = _minimal_row(model, model.__name__)
    db.add(row)
    await db.flush()
    await finalize_calc_record(
        db,
        row,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db.flush()
    entry = await _calc_baseline(db, row)
    assert entry is not None
    entry.change_diff_json = {
        **(entry.change_diff_json or {}),
        "hash": "old-full-hash",
        "record_hash": _STALE_HASH,
        "content_hash": "old-content-hash",
    }
    row.record_hash = _STALE_HASH
    await db.commit()

    assert await backfill_record_hash(db, model) == 1
    assert await _refresh_lineage_baselines(db, model) == 1
    await db.commit()
    await db.refresh(row)

    decision, _basis, *_rest = await _classify_change(db, row)
    assert decision == "NO_CHANGE"
    assert _record_pk(row) is not None


async def test_backfill_content_hash_allows_identical_recalc_to_recover(db) -> None:
    """STALE 记录回填刷 content_hash 后，同内容重算自动恢复（#20）。"""
    pump = PumpResult(
        pump_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number=f"P-{uuid.uuid4().hex[:6]}",
        sign_status=RecordSignStatus9.STALE,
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
    db.add(pump)
    await db.flush()
    await finalize_calc_record(
        db,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db.flush()
    entry = await _calc_baseline(db, pump)
    assert entry is not None
    entry.change_diff_json = {
        **(entry.change_diff_json or {}),
        "hash": "old-full-hash",
        "record_hash": _STALE_HASH,
        "content_hash": "old-content-hash",
    }
    pump.record_hash = _STALE_HASH
    await db.commit()

    assert await backfill_record_hash(db, PumpResult) == 1
    assert await _refresh_lineage_baselines(db, PumpResult) == 1
    await db.commit()
    await db.refresh(pump)
    refreshed = await _calc_baseline(db, pump)
    assert refreshed is not None
    assert refreshed.change_diff_json["content_hash"] == compute_content_hash(pump)

    await finalize_calc_record(
        db,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db.flush()
    await db.refresh(pump)
    assert pump.sign_status == RecordSignStatus9.CHECKED


async def test_backfill_does_not_add_content_hash_to_legacy_baseline(
    db, checked_stream
) -> None:
    """旧 hash-only 基线回填时保持无 content_hash 键（条件刷新）。"""
    row = await _make_result(db, checked_stream)
    entry = await _latest_lineage(db, row)
    diff = dict(entry.change_diff_json or {})
    diff.pop("content_hash", None)
    entry.change_diff_json = diff
    await db.commit()

    assert await backfill_record_hash(db, VesselResult) == 1
    assert await _refresh_lineage_baselines(db, VesselResult) == 1
    await db.commit()
    entry = await _calc_baseline(db, row)
    assert entry is not None
    assert "content_hash" not in (entry.change_diff_json or {})
