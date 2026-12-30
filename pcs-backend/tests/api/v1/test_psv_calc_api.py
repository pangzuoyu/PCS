"""PSV 批 A：5 个入口 × calculate / results / GET results 端点契约测试。

覆盖：
- 呼吸阀选型 /api2000-normal-venting / /api2000-wetted-area /
  /api2000-emergency（手动面积 + 几何块）/ /as1210-overpressure（三 basis）
- calculate 只算不落库；results 201 落库（record_hash / 列表可见）
- 同项目 tag 撞号 → 409 PSV_TAG_CONFLICT
- sign_status 非法 → 422 PSV_CALC_SIGN_STATUS_INVALID
- emergency 无面积来源 → 422
- 跨项目 list → 404（真守卫）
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


def _breathing_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "BV-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "tank_capacity_m3": 100.0,
            "max_liquid_outflow_m3_h": 10.0,
            "max_liquid_inflow_m3_h": 10.0,
            "p_design_pa": 101_325.0,
        }
    )
    b.update(ov)
    return b


def _normal_venting_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "NV-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "tank_capacity_m3": 100.0,
            "max_liquid_outflow_m3_h": 10.0,
            "max_liquid_inflow_m3_h": 10.0,
        }
    )
    b.update(ov)
    return b


def _wetted_area_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "WA-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "tank_type": "HORIZONTAL",
            "diameter_mm": 2000.0,
            "shell_length_mm": 5000.0,
        }
    )
    b.update(ov)
    return b


def _emergency_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "EM-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "tank_volume_m3": 100.0,
            "relief_wetted_area_m2": 50.0,
            "design_pressure_kpa": 10.0,
            "vacuum_pressure_kpa": 0.5,
            "scenario": "FIRE",
        }
    )
    b.update(ov)
    return b


def _as1210_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AS-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "relief_mawp_kpa": 1000.0,
            "relief_tube_rupture_mass_kg_s": 1.0,
            "relief_control_valve_failure_mode": "AIR_FAIL",
            "relief_fire_case_wetted_area_m2": 50.0,
            "relief_as1210_pressure_factor": 1.1,
            "relief_scenario": "FIRE_CASE",
            "fire_wetted_area_m2": 50.0,
            "fire_latent_heat_kj_kg": 100.0,
            "fire_case_standard": "API_521",
        }
    )
    b.update(ov)
    return b


@pytest.fixture(autouse=True)
async def _grant(project_id, grant_actor_project):
    await grant_actor_project("test-user", project_id)


def _auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


# ---------------------------------------------------------------------------
# breathing-valve
# ---------------------------------------------------------------------------


async def test_breathing_valve_calc_save_list(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _breathing_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/psv/breathing-valve/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert calc["recommended_size_inches"] in {"2", "3", "4", "6", "8", "10", "12"}
    assert "capacity_sufficient" in calc
    assert "required_inbreath_m3h" in calc

    r = await strict_client.get(
        "/api/v1/psv/breathing-valve/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["items"] == []

    r = await strict_client.post(
        "/api/v1/psv/breathing-valve/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["tag_number"] == "BV-001"
    assert rec["record_hash"] and len(rec["record_hash"]) == 16
    assert rec["p_design_pa"] == 101_325.0
    assert rec["recommended_size_inches"] == calc["recommended_size_inches"]

    r = await strict_client.get(
        "/api/v1/psv/breathing-valve/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1 and data["items"][0]["id"] == rec["id"]

    # 撞号 → 409
    r = await strict_client.post(
        "/api/v1/psv/breathing-valve/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PSV_TAG_CONFLICT"


async def test_breathing_valve_invalid_sign_status(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _breathing_body(project_id, workspace_id, sign_status="NOPE")
    r = await strict_client.post(
        "/api/v1/psv/breathing-valve/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "PSV_CALC_SIGN_STATUS_INVALID"


# ---------------------------------------------------------------------------
# api2000-normal-venting
# ---------------------------------------------------------------------------


async def test_normal_venting_calc_save_list(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _normal_venting_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/psv/api2000-normal-venting/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["total_normal_venting_m3_h"] > 0

    r = await strict_client.post(
        "/api/v1/psv/api2000-normal-venting/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["record_hash"] and rec["tag_number"] == "NV-001"

    r = await strict_client.get(
        "/api/v1/psv/api2000-normal-venting/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["total"] == 1


# ---------------------------------------------------------------------------
# api2000-wetted-area
# ---------------------------------------------------------------------------


async def test_wetted_area_calc_save_list(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _wetted_area_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/psv/api2000-wetted-area/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["wetted_area_m2"] > 0

    r = await strict_client.post(
        "/api/v1/psv/api2000-wetted-area/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["tank_type"] == "HORIZONTAL" and rec["record_hash"]

    r = await strict_client.get(
        "/api/v1/psv/api2000-wetted-area/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["total"] == 1


# ---------------------------------------------------------------------------
# api2000-emergency
# ---------------------------------------------------------------------------


async def test_emergency_manual_area_path(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _emergency_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/psv/api2000-emergency/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert calc["required_relief_rate_w"] > 0
    assert calc["wetted_area_m2"] is None
    assert calc["wetted_area_method"] is None

    r = await strict_client.post(
        "/api/v1/psv/api2000-emergency/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["wetted_area_m2"] is None
    assert rec["relief_wetted_area_m2"] == 50.0
    assert rec["record_hash"]


async def test_emergency_geometry_block_path(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _emergency_body(
        project_id,
        workspace_id,
        tag="EM-002",
        relief_wetted_area_m2=None,
        wetted_area={
            "tank_type": "HORIZONTAL",
            "diameter_mm": 2000.0,
            "shell_length_mm": 5000.0,
        },
    )
    r = await strict_client.post(
        "/api/v1/psv/api2000-emergency/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert calc["wetted_area_m2"] > 0
    assert calc["wetted_area_method"]

    r = await strict_client.post(
        "/api/v1/psv/api2000-emergency/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["wetted_area_m2"] == pytest.approx(calc["wetted_area_m2"])
    assert rec["relief_wetted_area_m2"] == pytest.approx(calc["wetted_area_m2"])
    assert rec["tank_type"] == "HORIZONTAL"


async def test_emergency_missing_area_rejected(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _emergency_body(project_id, workspace_id, relief_wetted_area_m2=None)
    r = await strict_client.post(
        "/api/v1/psv/api2000-emergency/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "PSV_CALC_PERSIST_INPUT_ERROR"


# ---------------------------------------------------------------------------
# as1210-overpressure
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("basis", ["relief_sizing", "fire_case", "max"])
async def test_as1210_three_capacity_bases(
    strict_client, sample_user_token, project_id, workspace_id, basis: str
) -> None:
    body = _as1210_body(
        project_id, workspace_id, tag=f"AS-{basis}", capacity_basis=basis
    )
    r = await strict_client.post(
        "/api/v1/psv/as1210-overpressure/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    s = calc["relief_required_relief_capacity_kg_s"]
    f = calc["fire_case_required_mass_flow_kg_s"]
    expected = {"relief_sizing": s, "fire_case": f, "max": max(s, f)}[basis]
    assert calc["selected_capacity_kg_s"] == pytest.approx(expected)
    assert calc["capacity_basis"] == basis

    r = await strict_client.post(
        "/api/v1/psv/as1210-overpressure/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["capacity_basis"] == basis
    assert rec["record_hash"]
    assert rec["relief_mawp_kpa"] == 1000.0
    assert rec["fire_latent_heat_kj_kg"] == 100.0


async def test_as1210_list(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _as1210_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/psv/as1210-overpressure/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    r = await strict_client.get(
        "/api/v1/psv/as1210-overpressure/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["total"] == 1


# ---------------------------------------------------------------------------
# 守卫：跨项目 list → 404
# ---------------------------------------------------------------------------


async def test_cross_project_list_404(strict_client, sample_user_token) -> None:
    other = uuid.uuid4()
    r = await strict_client.get(
        "/api/v1/psv/breathing-valve/results",
        params={"project_id": str(other)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text
