"""POST /api/v1/heat/calculate 契约测试（换热器工艺计算）。"""
from __future__ import annotations

import uuid
from typing import Any

import pytest

from app.core.security import create_access_token

_HOT = {
    "mass_flow_kg_s": 2.0,
    "cp_j_kg_k": 4180.0,
    "rho_kg_m3": 990.0,
    "mu_pa_s": 0.0007,
    "k_w_m_k": 0.62,
    "fouling_m2_k_w": 0.0001,
}
_COLD = {
    "mass_flow_kg_s": 3.0,
    "cp_j_kg_k": 4180.0,
    "rho_kg_m3": 1000.0,
    "mu_pa_s": 0.001,
    "k_w_m_k": 0.6,
    "fouling_m2_k_w": 0.0002,
}
_GEOMETRY = {
    "tube_od_m": 0.019,
    "tube_thickness_m": 0.002,
    "tube_length_m": 3.0,
    "tube_count": 100,
    "pitch_m": 0.025,
    "shell_id_m": 0.5,
    "baffle_spacing_m": 0.3,
    "tube_passes": 2,
    "layout_angle_deg": 30,
    "tube_side": "hot",
}


def _body(project_id: uuid.UUID, **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "project_id": str(project_id),
        "method": "LMTD",
        "arrangement": "counterflow",
        "hot_inlet_c": 90.0,
        "cold_inlet_c": 20.0,
        "hot_outlet_c": 60.0,
        "cold_outlet_c": 40.0,
        "hot": _HOT,
        "cold": _COLD,
    }
    body.update(overrides)
    return body


def _headers(role: str = "DESIGNER", subject: str = "test-designer") -> dict[str, str]:
    token = create_access_token(subject=subject, role=role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_heat_calculate_lmtd_happy_path(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    r = await strict_client.post(
        "/api/v1/heat/calculate",
        json=_body(proj.project_id),
        headers=_headers(),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["method"] == "LMTD"
    assert data["duty_w"] == pytest.approx(250800.0)
    assert data["lmtd_k"] == pytest.approx(44.81420117724551, rel=1e-5)
    assert data["ft_correction"] == pytest.approx(1.0)
    assert data["ua_required_w_k"] > 0
    assert data["effectiveness"] > 0
    assert data["formula_ref"].startswith("ht==1.2.0")
    assert isinstance(data["warnings"], list)


@pytest.mark.asyncio
async def test_heat_calculate_geometry_rating_checks(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(
        proj.project_id,
        method="RATING",
        arrangement="shell_and_tube",
        geometry=_GEOMETRY,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["h_tube_w_m2_k"] > 0
    assert data["h_shell_w_m2_k"] > 0
    assert data["u_service_w_m2_k"] > 0
    assert data["area_available_m2"] > 0
    assert data["area_check_passed"] is True
    assert data["tube_count"] == 100
    assert data["tube_count_check_passed"] is True
    assert data["tube_pressure_drop_pa"] > 0
    assert data["shell_pressure_drop_pa"] > 0


@pytest.mark.asyncio
async def test_heat_calculate_epsilon_ntu(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(
        proj.project_id,
        method="EPSILON_NTU",
        ua_w_k=5000.0,
        hot_outlet_c=None,
        cold_outlet_c=None,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["method"] == "EPSILON_NTU"
    assert data["ua_available_w_k"] == pytest.approx(5000.0)
    assert 20.0 < data["cold_outlet_c"] < 90.0
    assert data["hot_outlet_c"] > data["cold_outlet_c"]


@pytest.mark.asyncio
async def test_heat_calculate_invalid_temperature_422(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(proj.project_id, hot_inlet_c=50.0, hot_outlet_c=60.0)
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "HEAT_INPUT_ERROR"


@pytest.mark.asyncio
async def test_heat_calculate_geometry_missing_properties_422(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    hot = {"mass_flow_kg_s": 2.0, "cp_j_kg_k": 4180.0}
    body = _body(
        proj.project_id,
        method="RATING",
        arrangement="shell_and_tube",
        geometry=_GEOMETRY,
        hot=hot,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "HEAT_INPUT_ERROR"


@pytest.mark.asyncio
async def test_heat_calculate_extra_field_forbidden_422(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(proj.project_id, unexpected="x")
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 422, r.text


@pytest.mark.asyncio
async def test_heat_calculate_project_guard_404(
    strict_client, make_granted_project
):
    proj = await make_granted_project("other-user")
    r = await strict_client.post(
        "/api/v1/heat/calculate",
        json=_body(proj.project_id),
        headers=_headers(),
    )
    assert r.status_code == 404, r.text
    assert r.json()["code"] == "PROJECT_NOT_FOUND"


@pytest.mark.asyncio
async def test_heat_calculate_role_guard_403(strict_client, make_granted_project):
    proj = await make_granted_project("test-designer")
    r = await strict_client.post(
        "/api/v1/heat/calculate",
        json=_body(proj.project_id),
        headers=_headers(role="VIEWER", subject="test-viewer"),
    )
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "ROLE_FORBIDDEN"


_AIR_PROCESS = {
    "mass_flow_kg_s": 4.0,
    "cp_j_kg_k": 2200.0,
    "rho_kg_m3": 850.0,
    "mu_pa_s": 0.002,
    "k_w_m_k": 0.13,
    "fouling_m2_k_w": 0.0002,
}
_AIR_COLD = {
    "mass_flow_kg_s": 10.0,
    "cp_j_kg_k": 1005.0,
    "rho_kg_m3": 1.0,
    "mu_pa_s": 1.8e-5,
    "k_w_m_k": 0.026,
}
_AIR_GEOMETRY = {
    "tube_od_m": 0.0254,
    "tube_thickness_m": 0.002,
    "tube_length_m": 3.0,
    "tube_rows": 4,
    "tubes_per_row": 20,
    "tube_passes": 2,
    "pitch_normal_m": 0.0635,
    "pitch_parallel_m": 0.055,
    "fin_height_m": 0.0127,
    "fin_thickness_m": 0.0004,
    "fin_density_per_m": 1.0 / 0.0023,
}


@pytest.mark.asyncio
async def test_heat_calculate_air_cooler_happy_path(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(
        proj.project_id,
        arrangement="air_cooler",
        hot=_AIR_PROCESS,
        cold=_AIR_COLD,
        hot_inlet_c=120.0,
        hot_outlet_c=100.0,
        cold_inlet_c=25.0,
        cold_outlet_c=25.0 + (4.0 * 2200.0 * 20.0) / (10.0 * 1005.0),
        air_cooler=_AIR_GEOMETRY,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["arrangement"] == "air_cooler"
    assert data["h_air_w_m2_k"] > 0.0
    assert data["u_service_w_m2_k"] > 0.0
    assert data["air_side_area_m2"] > data["area_available_m2"] > 0.0
    assert data["air_pressure_drop_pa"] > 0.0
    assert data["tube_pressure_drop_pa"] > 0.0
    assert data["tube_count"] == 80
    assert data["area_check_passed"] is True


@pytest.mark.asyncio
async def test_heat_calculate_air_cooler_requires_geometry_422(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(
        proj.project_id,
        arrangement="air_cooler",
        hot=_AIR_PROCESS,
        cold=_AIR_COLD,
        hot_inlet_c=120.0,
        hot_outlet_c=100.0,
        cold_inlet_c=25.0,
        cold_outlet_c=42.5,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "HEAT_INPUT_ERROR"


@pytest.mark.asyncio
async def test_heat_calculate_air_cooler_epsilon_ntu_rating(
    strict_client, make_granted_project
):
    proj = await make_granted_project("test-designer")
    body = _body(
        proj.project_id,
        method="RATING",
        arrangement="air_cooler",
        hot=_AIR_PROCESS,
        cold=_AIR_COLD,
        hot_inlet_c=120.0,
        cold_inlet_c=25.0,
        hot_outlet_c=None,
        cold_outlet_c=None,
        air_cooler=_AIR_GEOMETRY,
    )
    r = await strict_client.post(
        "/api/v1/heat/calculate", json=body, headers=_headers()
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["hot_outlet_c"] < 120.0
    assert data["cold_outlet_c"] > 25.0
    assert data["h_air_w_m2_k"] > 0.0
