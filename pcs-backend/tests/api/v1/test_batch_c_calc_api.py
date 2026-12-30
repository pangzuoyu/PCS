"""批 C：6 个入口 × calculate / results / GET results + 参考端点契约测试。

覆盖：
- calculate 只算不落库；results 201 落库（record_hash / 列表可见）
- 同项目 tag 撞号 → 409（各域 <DOMAIN>_TAG_CONFLICT）
- sign_status 非法 → 422 BATCH_C_SIGN_STATUS_INVALID
- HEM 非法入参 → 422 RESTRICTION_HEM_INPUT_ERROR（裸 ValueError 转换）
- 浪涌参考表端点返回 liquids / materials
- 跨项目 list → 404
"""
from __future__ import annotations

import uuid
from typing import Any

import pytest


def _base(project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str) -> dict[str, Any]:
    return {
        "project_id": str(project_id),
        "workspace_id": str(workspace_id),
        "tag_number": tag,
    }


def _surge_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "SP-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "fluid_density_kg_m3": 1000.0,
            "fluid_bulk_modulus_pa": 2.2e9,
            "pipe_diameter_m": 0.5,
            "flow_velocity_m_s": 2.0,
            "valve_close_time_s": 5.0,
        }
    )
    b.update(ov)
    return b


def _three_phase_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "TP-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "vessel_shape": "HORIZONTAL",
            "diameter_m": 3.0,
            "length_m": 8.0,
            "head_type": "2:1_ELLIPTICAL",
            "oil_mass_rate_kg_d": 100000.0,
            "water_mass_rate_kg_d": 50000.0,
            "gas_mass_rate_kg_d": 5000.0,
            "oil_density_kg_m3": 850.0,
            "water_density_kg_m3": 1000.0,
            "gas_density_kg_m3": 20.0,
            "weir_height_m": 0.8,
            "oil_water_interface_target_m": 0.4,
        }
    )
    b.update(ov)
    return b


def _as2360_limit_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AL-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "orifice_diameter_m": 0.05,
            "inlet_pressure_kpa": 1000.0,
            "outlet_pressure_kpa": 500.0,
            "fluid_density_kg_m3": 10.0,
            "gas_specific_heat_ratio": 1.4,
            "mass_flow_kg_s": 2.0,
        }
    )
    b.update(ov)
    return b


def _as2360_sizing_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AS-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "mass_flow_kg_s": 2.0,
            "inlet_pressure_kpa": 1000.0,
            "differential_pressure_kpa": 100.0,
            "dynamic_viscosity_pa_s": 1.8e-5,
            "pipe_inside_diameter_m": 0.1,
            "fluid_density_kg_m3": 10.0,
            "gas_specific_heat_ratio": 1.4,
        }
    )
    b.update(ov)
    return b


def _hem_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "HEM-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "Cd": 0.6,
            "A_m2": 0.001,
            "dP_pa": 1.0e5,
            "rho_l_kg_m3": 850.0,
            "rho_v_kg_m3": 10.0,
            "x_vapor_outlet": 0.1,
        }
    )
    b.update(ov)
    return b


def _tower_curve_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "TC-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update({"c": 1.5, "m": 0.7, "l_g_ratio": 1.2})
    b.update(ov)
    return b


@pytest.fixture(autouse=True)
async def _grant(project_id, grant_actor_project):
    await grant_actor_project("test-user", project_id)


def _auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


_CASES = [
    ("/pipe-net/surge-pressure", _surge_body, "wave_speed_m_s"),
    ("/sep-equip/three-phase-separator", _three_phase_body, "total_volume_m3"),
    ("/cv/as-2360-limit", _as2360_limit_body, "sonic_velocity_m_s"),
    ("/cv/as-2360-sizing", _as2360_sizing_body, "orifice_diameter_m"),
    ("/restriction/hem", _hem_body, "G_hem_kg_s"),
    ("/cool-tower/tower-curve", _tower_curve_body, "kav_l"),
]


@pytest.mark.parametrize("prefix,builder,field", _CASES)
async def test_calc_save_list(
    strict_client,
    sample_user_token,
    project_id,
    workspace_id,
    prefix: str,
    builder,
    field: str,
) -> None:
    body = builder(project_id, workspace_id)
    r = await strict_client.post(
        f"/api/v1{prefix}/calculate", json=body, headers=_auth(sample_user_token)
    )
    assert r.status_code == 200, r.text
    assert field in r.json()

    r = await strict_client.get(
        f"/api/v1{prefix}/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["items"] == []

    r = await strict_client.post(
        f"/api/v1{prefix}/results", json=body, headers=_auth(sample_user_token)
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["record_hash"] and len(rec["record_hash"]) == 16
    assert rec["tag_number"] == body["tag_number"]

    r = await strict_client.get(
        f"/api/v1{prefix}/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1 and data["items"][0]["id"] == rec["id"]


async def test_surge_reference(strict_client, sample_user_token) -> None:
    r = await strict_client.get(
        "/api/v1/pipe-net/surge-pressure/reference", headers=_auth(sample_user_token)
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data["liquids"]) >= 1 and len(data["materials"]) >= 1
    row = data["liquids"][0]
    assert len(row["bulk_modulus_mn_m2"]) == 2
    mat = data["materials"][0]
    assert len(mat["youngs_modulus_gn_m2"]) == 2


async def test_three_phase_instrument_spacing_roundtrip(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _three_phase_body(project_id, workspace_id, tag="TP-002")
    r = await strict_client.post(
        "/api/v1/sep-equip/three-phase-separator/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert isinstance(rec["instrument_spacing"], list)
    assert isinstance(rec["gas_flow_warnings"], list)


async def test_tag_conflict_409(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _surge_body(project_id, workspace_id, tag="SP-DUP")
    r = await strict_client.post(
        "/api/v1/pipe-net/surge-pressure/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    r = await strict_client.post(
        "/api/v1/pipe-net/surge-pressure/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "SURGE_PRESSURE_TAG_CONFLICT"


async def test_invalid_sign_status_422(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _tower_curve_body(project_id, workspace_id, tag="TC-BAD", sign_status="NOPE")
    r = await strict_client.post(
        "/api/v1/cool-tower/tower-curve/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "BATCH_C_SIGN_STATUS_INVALID"


async def test_hem_invalid_input_422(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _hem_body(project_id, workspace_id, tag="HEM-BAD", x_vapor_outlet=1.5)
    r = await strict_client.post(
        "/api/v1/restriction/hem/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "RESTRICTION_HEM_INPUT_ERROR"

    r = await strict_client.post(
        "/api/v1/restriction/hem/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "RESTRICTION_HEM_INPUT_ERROR"


async def test_cross_project_list_404(
    strict_client, sample_user_token, workspace_id
) -> None:
    other = uuid.uuid4()
    r = await strict_client.get(
        "/api/v1/pipe-net/surge-pressure/results",
        params={"project_id": str(other)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text
