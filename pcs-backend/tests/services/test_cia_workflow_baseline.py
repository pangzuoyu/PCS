"""CIA 扫描按 content_hash 比较 + 审批流转刷新基线（批 R1 · #3）。"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult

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


async def test_approved_record_stays_checked_and_business_change_marks_stale(
    db_session,
):
    from app.services.calc_lineage import finalize_calc_record
    from app.services.cia_engine import CIAEngine
    from app.services.state_machine import StateMachineService, StateTransition

    pump = _make_pump(sign_status=RecordSignStatus9.DRAFT)
    db_session.add(pump)
    await finalize_calc_record(
        db_session,
        pump,
        source_stream_ids=[uuid.uuid4()],
        formula_version="test-v1",
    )
    await db_session.flush()

    fsm = StateMachineService(db_session)
    await fsm.transition(
        record=pump,
        transition=StateTransition.SUBMIT_FOR_CHECK,
        actor_user_id=uuid.uuid4(),
        actor_role="DESIGNER",
    )
    await fsm.transition(
        record=pump,
        transition=StateTransition.PASS_CHECK,
        actor_user_id=uuid.uuid4(),
        actor_role="CHECKER",
    )
    await db_session.flush()
    assert pump.sign_status == RecordSignStatus9.CHECKED

    engine = CIAEngine(db_session)
    assert await engine.scan_stale() == 0
    await db_session.flush()
    assert pump.sign_status == RecordSignStatus9.CHECKED

    pump.basic_info_json = {"changed": True}
    await db_session.flush()
    assert await engine.scan_stale() == 1
    await db_session.flush()
    assert pump.sign_status == RecordSignStatus9.STALE
