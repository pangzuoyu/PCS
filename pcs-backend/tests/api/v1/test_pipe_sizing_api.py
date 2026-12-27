"""POST /api/v1/pipe/sizing API 测试。"""
from __future__ import annotations

import pytest_asyncio

from app.models.config_domain import PipeClass


def _auth(tok):
    return {"Authorization": f"Bearer {tok}"}


_BODY = {
    "method": "velocity",
    "max_mass_flow_kg_h": 36000.0,
    "density_kg_m3": 1000.0,
    "viscosity_cp": 1.0,
    "target_velocity_m_s": 2.0,
}


@pytest_asyncio.fixture
async def granted(db_session, make_granted_project):
    return await make_granted_project("test-designer")


async def test_size_by_velocity_no_class(strict_client, sample_designer_token, granted):
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={**_BODY, "project_id": str(granted.project_id)},
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["method"] == "velocity"
    assert data["recommended_dn"] == 100
    assert data["candidate"]["inner_diameter_mm"] == 102.26
    assert data["candidate"]["dp_per_100m_kpa"] > 0
    assert 100 in data["allowed_dns"]


async def test_size_uses_pipe_class_restriction(
    strict_client, sample_designer_token, granted, db_session
):
    pc = PipeClass(
        class_id="PC-SCH40",
        class_name="测试等级",
        material_standard="GB/T 8163",
        corrosion_allowance=1.5,
        design_pressure=2.5,
        design_temperature=200.0,
        allowable_stress_json={"20": 130.0},
        dn_series_json={"min": 125, "max": 150},
        sch_series_json={"125": "SCH40", "150": "SCH40"},
        flange_class="PN25",
        source="COMPANY_STD",
        version="PC-V1.0",
    )
    db_session.add(pc)
    await db_session.commit()
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={
            **_BODY,
            "project_id": str(granted.project_id),
            "pipe_class_id": "PC-SCH40",
        },
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["recommended_dn"] == 125
    assert data["allowed_dns"] == [125, 150]


async def test_size_by_dp(strict_client, sample_designer_token, granted):
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={
            "project_id": str(granted.project_id),
            "method": "dp",
            "max_mass_flow_kg_h": 36000.0,
            "density_kg_m3": 1000.0,
            "viscosity_cp": 1.0,
            "allowable_dp_per_100m_kpa": 30.0,
        },
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["recommended_dn"] == 100
    assert data["allowable_dp_per_100m_kpa"] == 30.0


async def test_size_invalid_input_422(strict_client, sample_designer_token, granted):
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={**_BODY, "project_id": str(granted.project_id), "target_velocity_m_s": 0},
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "PIPE_SIZING_INPUT_ERROR"


async def test_size_unknown_class_404(strict_client, sample_designer_token, granted):
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={
            **_BODY,
            "project_id": str(granted.project_id),
            "pipe_class_id": "NO-SUCH",
        },
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 404


async def test_size_without_project_access_404(
    strict_client, sample_designer_token, make_granted_project
):
    other = await make_granted_project("someone-else")
    r = await strict_client.post(
        "/api/v1/pipe/sizing",
        json={**_BODY, "project_id": str(other.project_id)},
        headers=_auth(sample_designer_token),
    )
    assert r.status_code == 404
