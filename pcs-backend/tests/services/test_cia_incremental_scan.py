"""CIA 增量扫描（since）与 latest_baseline_many SQL 一致性（批 R3 · #15/#16）。"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.system import DataLineage

pytestmark = pytest.mark.asyncio


def _make_pump(*, project_id=None) -> PumpResult:
    return PumpResult(
        pump_id=uuid.uuid4(),
        project_id=project_id or uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        tag_number=f"P-{uuid.uuid4().hex[:6]}",
        sign_status=RecordSignStatus9.DRAFT,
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


async def _seed_pump_with_baseline(db_session, *, baseline_at: datetime, project_id=None):
    from app.services.calc_lineage import finalize_calc_record

    pump = _make_pump(project_id=project_id)
    db_session.add(pump)
    await finalize_calc_record(
        db_session,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    pump.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()
    await db_session.execute(
        update(DataLineage)
        .where(
            DataLineage.record_type == "PumpResult",
            DataLineage.record_id == pump.pump_id,
        )
        .values(occurred_at=baseline_at)
    )
    pump.basic_info_json = {"changed": True}
    pump.updated_at = baseline_at
    await db_session.flush()
    return pump


async def test_since_skips_old_record_and_scans_recent_one(db_session):
    from app.services.cia_engine import CIAEngine

    now = datetime.now(UTC)
    old = await _seed_pump_with_baseline(
        db_session, baseline_at=now - timedelta(hours=1)
    )
    recent = await _seed_pump_with_baseline(db_session, baseline_at=now)

    engine = CIAEngine(db_session)
    marked = await engine.scan_stale(since=now - timedelta(minutes=2))
    await db_session.flush()

    assert marked == 1
    assert old.sign_status == RecordSignStatus9.CHECKED
    assert recent.sign_status == RecordSignStatus9.STALE


async def test_project_id_filter_pushes_into_sql(db_session):
    from app.services.cia_engine import CIAEngine

    now = datetime.now(UTC)
    pid_a = uuid.uuid4()
    pid_b = uuid.uuid4()
    pump_a = await _seed_pump_with_baseline(
        db_session, baseline_at=now, project_id=pid_a
    )
    pump_b = await _seed_pump_with_baseline(
        db_session, baseline_at=now, project_id=pid_b
    )

    engine = CIAEngine(db_session)
    marked = await engine.scan_stale(project_id=pid_a, since=now - timedelta(minutes=2))
    await db_session.flush()

    assert marked == 1
    assert pump_a.sign_status == RecordSignStatus9.STALE
    assert pump_b.sign_status == RecordSignStatus9.CHECKED


async def test_latest_baseline_many_picks_latest_hash_row_in_sql(db_session):
    from app.services.lineage import LineageTracker

    now = datetime.now(UTC)
    rec_a = uuid.uuid4()
    rec_b = uuid.uuid4()
    rec_other_type = uuid.uuid4()

    def _lineage(record_id, occurred_at, diff, *, record_type="PumpResult"):
        return DataLineage(
            record_type=record_type,
            record_id=record_id,
            source="CALC",
            change_summary="x",
            change_diff_json=diff,
            occurred_at=occurred_at,
        )

    db_session.add_all(
        [
            _lineage(rec_a, now - timedelta(minutes=5), {"hash": "old", "content_hash": "old"}),
            _lineage(rec_a, now - timedelta(minutes=3), {"old": "x", "new": "y"}),
            _lineage(rec_a, now - timedelta(minutes=1), {"hash": "new", "content_hash": "new"}),
            _lineage(rec_b, now - timedelta(minutes=2), {"hash": None, "content_hash": "c"}),
            _lineage(rec_b, now - timedelta(minutes=4), {"hash": "b-hash"}),
            _lineage(rec_other_type, now, {"hash": "other"}),
            _lineage(rec_b, now, None, record_type="PumpResult"),
        ]
    )
    await db_session.flush()

    baselines = await LineageTracker(db_session).latest_baseline_many(
        record_type="PumpResult",
        record_ids=[rec_a, rec_b, uuid.uuid4()],
    )

    assert set(baselines) == {rec_a, rec_b}
    assert baselines[rec_a].change_diff_json["hash"] == "new"
    assert baselines[rec_b].change_diff_json["hash"] == "b-hash"
