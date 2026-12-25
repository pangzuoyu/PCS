"""公用工程记录接入通用 9 态校审工作流测试。"""
from __future__ import annotations

import uuid

import pytest

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


def _tok(username: str, role: str = "DESIGNER") -> dict[str, str]:
    token = create_access_token(subject=username, role=role)
    return {"Authorization": f"Bearer {token}"}


async def _mk_project(db_session, owner_id: uuid.UUID):
    from app.models.project import Project, Workspace

    ws = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        owner_id=owner_id,
        name="util-workflow-test",
        status="ACTIVE",
    )
    db_session.add(ws)
    await db_session.flush()
    pid = uuid.uuid4()
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="util-workflow-test",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws.workspace_id,
        )
    )
    await db_session.commit()
    return pid, ws.workspace_id


async def _bind_matrix(db_session, pid: uuid.UUID):
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="RECORD",
        version_purpose="ISSUED_FOR_USE",
        steps=[{"step_order": 1, "sign_role": "CHECKER"}],
        status="ACTIVE",
    )
    await SignatureMatrixService.bind_to_project(
        db_session, project_id=pid, module="RECORD", matrix_id=matrix.matrix_id
    )
    await db_session.commit()


async def test_heat_exchange_creates_as_draft_and_can_submit_approval(
    strict_client, db_session, grant_actor_project
):
    me = uuid.uuid4()
    pid, wid = await _mk_project(db_session, me)
    await grant_actor_project("util-wf-heat", pid)
    await _bind_matrix(db_session, pid)
    headers = _tok("util-wf-heat")

    create = await strict_client.post(
        "/api/v1/util/heat-exchange-items",
        headers=headers,
        json={
            "project_id": str(pid),
            "workspace_id": str(wid),
            "equipment_tag": "CW-001",
            "steam_pressure_mpa_gauge": 0.5,
            "steam_quality_pct": 95.0,
            "return_condensate_pct": 80.0,
            "temperature_class": "LP",
            "steam_consumption_t_h": 10.0,
            "operating_hours_per_year": 8000.0,
        },
    )
    assert create.status_code == 201, create.text
    created = create.json()
    assert created["sign_status"] == "DRAFT"

    submit = await strict_client.post(
        f"/api/v1/records/UtilityHeatExchange/{created['id']}/submit-approval",
        headers=headers,
        json={},
    )
    assert submit.status_code == 200, submit.text
    assert submit.json()["from_status"] == "DRAFT"
    assert submit.json()["to_status"] == "IN_APPROVAL"

    listed = await strict_client.get(
        "/api/v1/util/heat-exchange-items",
        headers=headers,
        params={"project_id": str(pid)},
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()[0]["sign_status"] == "IN_APPROVAL"


async def test_energy_summary_submit_and_reaggregate_preserves_status(
    strict_client, db_session, grant_actor_project
):
    me = uuid.uuid4()
    pid, wid = await _mk_project(db_session, me)
    await grant_actor_project("util-wf-energy", pid)
    await _bind_matrix(db_session, pid)
    headers = _tok("util-wf-energy")

    body = {
        "project_id": str(pid),
        "workspace_id": str(wid),
        "business_year": 2026,
        "source": "CALCULATION",
    }
    agg = await strict_client.post(
        "/api/v1/util/energy-summary/aggregate", headers=headers, json=body
    )
    assert agg.status_code == 201, agg.text
    summary = agg.json()
    assert summary["sign_status"] == "DRAFT"

    submit = await strict_client.post(
        f"/api/v1/records/UtilityEnergySummary/{summary['id']}/submit-approval",
        headers=headers,
        json={},
    )
    assert submit.status_code == 200, submit.text
    assert submit.json()["to_status"] == "IN_APPROVAL"

    # 重新聚合走 upsert：业务字段更新，校审状态不得被覆盖回 DRAFT
    reaggregate = await strict_client.post(
        "/api/v1/util/energy-summary/aggregate", headers=headers, json=body
    )
    assert reaggregate.status_code == 201, reaggregate.text
    assert reaggregate.json()["sign_status"] == "IN_APPROVAL"
