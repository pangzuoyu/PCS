"""PIPE 批 B：12 个入口 × calculate / results / GET results 端点契约测试。

覆盖：
- 11 个单入口 + 串联管线（calculate 返回列表 / results 一次落 N 行）
- calculate 只算不落库；results 201 落库（record_hash / 列表可见）
- 同项目 tag 撞号 → 409 PIPE_TAG_CONFLICT
- sign_status 非法 → 422 PIPE_CALC_SIGN_STATUS_INVALID
- 壁厚派生 t_nominal_mm / schedule + 非标准 OD → 422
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


def _line_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "LS-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "fluid_phase": "LIQUID",
            "inlet_pressure_kpa": 500.0,
            "viscosity_cp": 1.0,
            "inner_diameter_mm": 100.0,
            "roughness_m": 0.000046,
            "mass_flow_kg_h": 36_000.0,
            "density_kg_m3": 1000.0,
            "straight_length_m": 100.0,
        }
    )
    b.update(ov)
    return b


def _eaton_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "EH-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "pipe_diameter_m": 0.1,
            "pressure_kpa_abs": 5000.0,
            "base_pressure_kpa_abs": 101.325,
            "gas_flow_m3_s": 0.5,
            "liquid_flow_m3_s": 0.01,
            "liquid_viscosity_pa_s": 0.001,
            "liquid_density_kg_m3": 800.0,
            "surface_tension_n_m": 0.03,
            "pipe_length_m": 1000.0,
        }
    )
    b.update(ov)
    return b


def _cunliffe_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "CS-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "initial_gas_flow_mm3_d": 2.0,
            "final_gas_flow_mm3_d": 1.0,
            "initial_liquid_holdup_m3": 50.0,
            "final_liquid_holdup_m3": 20.0,
            "initial_condensate_rate_m3_h": 10.0,
            "final_condensate_rate_m3_h": 5.0,
        }
    )
    b.update(ov)
    return b


def _api14e_erosion_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AE-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "rho_mix_kg_m3": 50.0,
            "service_type": "CONTINUOUS",
            "mass_flow_kg_s": 20.0,
            "pipe_diameter_m": 0.15,
        }
    )
    b.update(ov)
    return b


def _api14e_dp_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AD-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "mass_flow_kg_s": 20.0,
            "rho_mix_kg_m3": 50.0,
            "pipe_diameter_m": 0.15,
            "equivalent_length_m": 100.0,
        }
    )
    b.update(ov)
    return b


def _salama_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "SV-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "mass_flow_kg_s": 20.0,
            "rho_mix_kg_m3": 50.0,
            "pipe_diameter_m": 0.15,
            "equivalent_length_m": 100.0,
            "erosion_rate_mpy": 5.0,
            "material_hardness_kpa": 200_000.0,
            "sand_flow_rate": 0.01,
            "erosive_wear_coefficient": 2e-9,
            "impingement_angle_coefficient": 1.0,
            "dimensional_correction_factor": 1.0,
        }
    )
    b.update(ov)
    return b


def _api14e_size_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AZ-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "mass_flow_kg_s": 20.0,
            "rho_L_kg_m3": 800.0,
            "rho_V_kg_m3": 20.0,
            "void_fraction": 0.5,
            "c_factor": 122.0,
        }
    )
    b.update(ov)
    return b


def _api14e_chain_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "AC-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "oil_flow_m3_d": 1000.0,
            "gas_oil_ratio_m3_m3": 100.0,
            "oil_specific_gravity": 0.85,
            "gas_specific_gravity": 0.65,
            "inlet_pressure_barg": 50.0,
            "inlet_temperature_c": 40.0,
            "gas_compressibility": 0.9,
            "c_factor": 122.0,
            "nominal_size_in": "4",
            "schedule": "SCH 40",
            "equivalent_length_m": 100.0,
        }
    )
    b.update(ov)
    return b


def _beggs_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "BB-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "v_sl_m_s": 0.1,
            "v_sg_m_s": 3.0,
            "pipe_diameter_m": 0.1,
            "pipe_inclination_deg": 0.0,
            "rho_L_kg_m3": 800.0,
            "rho_V_kg_m3": 20.0,
            "mu_L_pa_s": 0.001,
            "mu_V_pa_s": 1.5e-5,
            "sigma_n_m": 0.03,
        }
    )
    b.update(ov)
    return b


def _wall_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str = "WT-001", **ov: Any
) -> dict[str, Any]:
    b = _base(project_id, workspace_id, tag)
    b.update(
        {
            "P_MPa": 1.0,
            "D_mm": 114.3,
            "S_MPa": 138.0,
            "E": 1.0,
            "Y": 0.4,
            "c_mm": 1.0,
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
# 单入口（11 个）统一契约
# ---------------------------------------------------------------------------

_CASES = [
    ("line-sizing", _line_body, "friction_drop_kpa"),
    ("eaton-holdup", _eaton_body, "liquid_holdup_fraction"),
    ("cunliffe-slug-catcher", _cunliffe_body, "liquid_accumulation_bbl"),
    ("api14e-erosion-velocity", _api14e_erosion_body, "v_e_m_s"),
    ("api14e-pressure-drop", _api14e_dp_body, "pressure_drop_total_kpa"),
    ("salama-venkatesh-erosion", _salama_body, "v_e_m_s"),
    ("api14e-pipe-size", _api14e_size_body, "d_min_m"),
    ("api14e-pipe-chain", _api14e_chain_body, "selected_nominal_size_in"),
    ("beggs-brill", _beggs_body, "h_l_theta"),
    ("wall-thickness-seamless", _wall_body, "t_calc_mm"),
    ("wall-thickness-welded", _wall_body, "t_calc_mm"),
]


@pytest.mark.parametrize("slug,builder,field", _CASES)
async def test_calc_save_list(
    strict_client,
    sample_user_token,
    project_id,
    workspace_id,
    slug: str,
    builder,
    field: str,
) -> None:
    body = builder(project_id, workspace_id)
    r = await strict_client.post(
        f"/api/v1/pipe/{slug}/calculate", json=body, headers=_auth(sample_user_token)
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert field in calc

    r = await strict_client.get(
        f"/api/v1/pipe/{slug}/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["items"] == []

    r = await strict_client.post(
        f"/api/v1/pipe/{slug}/results", json=body, headers=_auth(sample_user_token)
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["record_hash"] and len(rec["record_hash"]) == 16
    assert rec["tag_number"] == body["tag_number"]

    r = await strict_client.get(
        f"/api/v1/pipe/{slug}/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1 and data["items"][0]["id"] == rec["id"]


async def test_line_sizing_custom_drop_and_fittings(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _line_body(
        project_id,
        workspace_id,
        tag="LS-002",
        fittings=[{"type": "elbow_90", "K": 0.3, "quantity": 2}],
        pressure_drop_items_kpa=[5.0, 3.0],
    )
    r = await strict_client.post(
        "/api/v1/pipe/line-sizing/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert calc["fittings_equivalent_length_m"] >= 0
    assert calc["custom_pressure_drop_kpa"] == pytest.approx(8.0)

    r = await strict_client.post(
        "/api/v1/pipe/line-sizing/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["fittings"][0]["type"] == "elbow_90"
    assert rec["pressure_drop_items_kpa"] == [5.0, 3.0]


# ---------------------------------------------------------------------------
# 串联管线
# ---------------------------------------------------------------------------


async def test_linked_lines_calc_and_save_multi_rows(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    first = _line_body(project_id, workspace_id)
    second = _line_body(project_id, workspace_id, linked_to_previous=True)
    for k in ("project_id", "workspace_id", "tag_number"):
        first.pop(k)
        second.pop(k)
    body = {
        **_base(project_id, workspace_id, "CHAIN-001"),
        "lines": [first, second],
    }
    r = await strict_client.post(
        "/api/v1/pipe/line-sizing/chain/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    calc = r.json()
    assert len(calc) == 2
    assert calc[1]["inlet_pressure_kpa"] == pytest.approx(calc[0]["outlet_pressure_kpa"])

    r = await strict_client.post(
        "/api/v1/pipe/line-sizing/chain/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    rows = r.json()
    assert [x["tag_number"] for x in rows] == ["CHAIN-001-01", "CHAIN-001-02"]
    assert [x["chain_index"] for x in rows] == [0, 1]
    assert all(x["chain_tag"] == "CHAIN-001" for x in rows)
    assert all(x["record_hash"] for x in rows)

    r = await strict_client.get(
        "/api/v1/pipe/line-sizing/chain/results",
        params={"project_id": str(project_id)},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200 and r.json()["total"] == 2

    # 撞号 → 409
    r = await strict_client.post(
        "/api/v1/pipe/line-sizing/chain/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PIPE_TAG_CONFLICT"


# ---------------------------------------------------------------------------
# 壁厚派生字段 / 错误分支
# ---------------------------------------------------------------------------


async def test_wall_thickness_derived_fields(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    for slug, extra in (
        ("wall-thickness-seamless", {}),
        ("wall-thickness-welded", {"W": 1.0}),
    ):
        body = _wall_body(project_id, workspace_id, tag=f"WT-{slug[-3:]}", **extra)
        r = await strict_client.post(
            f"/api/v1/pipe/{slug}/calculate",
            json=body,
            headers=_auth(sample_user_token),
        )
        assert r.status_code == 200, r.text
        calc = r.json()
        assert calc["t_calc_mm"] > 0
        assert calc["t_nominal_mm"] >= calc["t_calc_mm"]
        assert calc["schedule"]

        r = await strict_client.post(
            f"/api/v1/pipe/{slug}/results",
            json=body,
            headers=_auth(sample_user_token),
        )
        assert r.status_code == 201, r.text
        rec = r.json()
        assert rec["t_nominal_mm"] == pytest.approx(calc["t_nominal_mm"])
        assert rec["schedule"] == calc["schedule"]


async def test_wall_thickness_nonstandard_od_rejected(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _wall_body(project_id, workspace_id, D_mm=123.0)
    r = await strict_client.post(
        "/api/v1/pipe/wall-thickness-seamless/calculate",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text


async def test_tag_conflict_409(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _eaton_body(project_id, workspace_id)
    r = await strict_client.post(
        "/api/v1/pipe/eaton-holdup/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    r = await strict_client.post(
        "/api/v1/pipe/eaton-holdup/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PIPE_TAG_CONFLICT"


async def test_invalid_sign_status_422(
    strict_client, sample_user_token, project_id, workspace_id
) -> None:
    body = _eaton_body(project_id, workspace_id, sign_status="NOPE")
    r = await strict_client.post(
        "/api/v1/pipe/eaton-holdup/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "PIPE_CALC_SIGN_STATUS_INVALID"


async def test_cross_project_list_404(strict_client, sample_user_token) -> None:
    r = await strict_client.get(
        "/api/v1/pipe/eaton-holdup/results",
        params={"project_id": str(uuid.uuid4())},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text
