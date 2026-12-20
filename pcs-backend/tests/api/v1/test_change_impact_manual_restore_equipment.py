"""显式人工恢复来源 STALE 时联动设备回 CHECKED（批 6 · TODO-345）。"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.core.security import create_access_token
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList

pytestmark = pytest.mark.asyncio


def _auth_headers(user_id: uuid.UUID, role: str = "CHECKER") -> dict[str, str]:
    token = create_access_token(
        subject="test-change-impact-manual-restore",
        role=role,
        extra={"user_id": str(user_id)},
    )
    return {"Authorization": f"Bearer {token}"}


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


async def test_manual_no_change_restore_propagates_device_checked(
    strict_client, db_session, user_id, grant_project
):
    pump = _make_pump(sign_status=RecordSignStatus9.STALE)
    db_session.add(pump)
    await db_session.flush()
    eq = EquipmentList(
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
        sign_status=RecordSignStatus9.STALE,
    )
    db_session.add(eq)
    await db_session.commit()
    await grant_project(user_id, pump.project_id, username="manual-restore-test")

    r = await strict_client.post(
        f"/api/v1/change-impact/PumpResult/{pump.pump_id}/manual-adjust",
        json={"decision": "NO_CHANGE", "reason": "人工核对：结果未变"},
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"

    await db_session.refresh(pump)
    await db_session.refresh(eq)
    assert pump.sign_status == RecordSignStatus9.CHECKED
    assert eq.sign_status == RecordSignStatus9.CHECKED
    assert eq.equipment_status == "N"

    # 批 R1 · #1：人工 NO_CHANGE 结掉 STALE 后写入 content_hash 基线；
    # 连续两轮扫描不得把它重新标回 STALE。
    from app.services.cia_engine import CIAEngine

    for _ in range(2):
        assert await CIAEngine(db_session).scan_stale() == 0
        await db_session.flush()
        await db_session.refresh(pump)
        await db_session.refresh(eq)
        assert pump.sign_status == RecordSignStatus9.CHECKED
        assert eq.sign_status == RecordSignStatus9.CHECKED
