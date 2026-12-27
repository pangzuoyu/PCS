"""火炬精确模式（WS-CA-PR 样表）与自动取值 API 契约测试。"""
from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.asyncio

_AUTH_HEADERS = {"Authorization": "Bearer {token}"}


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_header_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "mw_kg_kmol": 17.95,
        "exact_pipe_inner_diameter_mm": 200,
        "exact_pipe_roughness_mm": 0.0457,
        "exact_pipe_length_m": 600,
        "exact_std_gas_flow_sm3_d": 4_210_000,
        "exact_pressure_kpa_abs": 5570,
        "exact_gas_temperature_c": 57.9,
        "exact_gas_viscosity_cp": 0.014,
        "exact_specific_heat_ratio": 1.23,
        "exact_pressure_mode": "subtract_from_inlet",
    }
    r = await strict_client.post(
        "/api/v1/flare/header-sizing",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert data["diameter_m"] == pytest.approx(0.2)
    assert data["exact"]["pressure_drop_kpa"] == pytest.approx(790.480408, abs=1e-3)
    assert data["exact"]["outlet_pressure_kpa_abs"] == pytest.approx(4779.519592, abs=1e-3)
    assert len(data["exact"]["sections"]) == 9
    assert "WS-CA-PR-002" in data["formula_ref"]


async def test_kod_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "liquid_density_kg_m3": 496.6,
        "vapor_density_kg_m3": 2.9,
        "exact_liquid_mass_flow_kgh": 14040,
        "exact_vapor_mass_flow_kgh": 76680,
        "exact_vapor_viscosity_cp": 0.01,
        "exact_droplet_diameter_micron": 300,
        "exact_vessel_diameter_m": 2.44,
        "exact_vessel_length_m": 5.79,
        "exact_vapor_passes": 1,
        "exact_slops_volume_m3": 1.89,
        "exact_liquid_holdup_min": 30,
        "exact_drag_coefficient": 1.3,
        "exact_gravity_m_s2": 9.8,
        "header_pressure_pa": 200000,
        "seal_pot_pressure_pa": 0,
    }
    r = await strict_client.post(
        "/api/v1/flare/kod-sizing",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert data["kod"]["diameter_m"] == pytest.approx(3.620176, abs=1e-4)
    assert data["kod"]["u_perm_m_s"] == pytest.approx(0.7135631, abs=1e-6)
    assert data["exact"]["minimum_drum_length_m"] == pytest.approx(4.57378, abs=1e-4)
    assert data["water_seal"]["h_seal_m"] == pytest.approx(
        200000 / (1000 * 9.81), abs=1e-6
    )


async def test_stack_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "exact_flow_sm3_h": 232651.065721061,
        "exact_mw_kg_kmol": 46.1,
        "exact_flowing_temp_c": 150,
        "exact_air_temp_c": 16,
        "exact_lel_vol_pct": 2.1,
        "exact_hvn_mj_sm3": 97.51645,
        "exact_specific_heat_ratio": 1.1,
        "exact_tip_pressure_kpa_abs": 108,
        "exact_wind_speed_kmh": 32.2,
        "exact_mach": 0.5,
        "exact_fraction_radiated": 0.3,
        "exact_transmissivity": 1.0,
        "exact_radiation_cases": [
            {
                "name": "personnel",
                "max_allowable_radiation_kw_m2": 9.46,
                "horizontal_distance_m": None,
            },
            {
                "name": "emergency",
                "max_allowable_radiation_kw_m2": 6.31,
                "horizontal_distance_m": 45.7,
            },
            {
                "name": "property",
                "max_allowable_radiation_kw_m2": 4.73,
                "horizontal_distance_m": 45.7,
            },
        ],
    }
    r = await strict_client.post(
        "/api/v1/flare/stack-design",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert data["stack_height"]["h_stack_m"] == pytest.approx(143.4487, abs=1e-3)
    assert data["exact"]["required_stack_height_m"] == pytest.approx(143.4487, abs=1e-3)
    heights = [c["stack_tip_height_m"] for c in data["exact"]["cases"]]
    assert heights == pytest.approx([93.2823, 119.1936, 143.4487], abs=1e-3)


async def test_tip_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "mw_kg_kmol": 46.1,
        "exact_flow_sm3_h": 232651.065721061,
        "exact_flowing_temp_c": 150,
        "exact_air_temp_c": 16,
        "exact_lel_vol_pct": 2.1,
        "exact_wind_speed_kmh": 32.2,
        "exact_mach": 0.5,
        "exact_tip_pressure_kpa_abs": 108,
        "exact_specific_heat_ratio": 1.1,
    }
    r = await strict_client.post(
        "/api/v1/flare/tip",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert data["tip_diameter_m"] == pytest.approx(0.884537, abs=1e-6)
    assert data["tip_velocity_m_s"] == pytest.approx(144.8708, abs=1e-3)
    assert data["exact"]["lel_concentration_factor"] == pytest.approx(0.5413264, abs=1e-6)


async def test_exact_mode_missing_fields_422(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    r = await strict_client.post(
        "/api/v1/flare/tip",
        json={"project_id": str(project.project_id), "calculation_mode": "exact"},
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 422


async def test_auto_fill_endpoint_from_bedd(
    make_granted_project,
    strict_client,
    sample_user_token,
    db_session,
) -> None:
    project = await make_granted_project("test-user")
    project.bedd_json = {
        "meteorology": {
            "temperature": 16.0,
            "wind": 9.0,
            "pressure": 101.3,
            "solar_radiation": 500.0,
        },
        "flare": {"back_pressure": 110.0, "flare_flow": 100000.0},
    }
    await db_session.commit()
    r = await strict_client.post(
        "/api/v1/flare/auto-fill",
        json={"project_id": str(project.project_id)},
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["project_id"] == str(project.project_id)
    assert data["fields"]["air_temp_c"]["value"] == 16.0
    assert data["fields"]["air_temp_c"]["source"] == "BEDD"
    assert data["fields"]["wind_speed_kmh"]["value"] == pytest.approx(32.4)
    assert data["fields"]["solar_radiation_kw_m2"]["value"] == pytest.approx(0.5)
    assert data["fields"]["pressure_kpa_abs"]["value"] == 110.0
    assert data["fields"]["std_gas_flow_sm3_d"]["value"] == pytest.approx(2_400_000.0)


async def test_auto_fill_endpoint_cross_project_no_grant_404(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("other-user")
    r = await strict_client.post(
        "/api/v1/flare/auto-fill",
        json={"project_id": str(project.project_id)},
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 404


async def test_auto_fill_endpoint_missing_stream_404(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    r = await strict_client.post(
        "/api/v1/flare/auto-fill",
        json={
            "project_id": str(project.project_id),
            "stream_id": str(uuid.uuid4()),
        },
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 404, r.text
    assert r.json().get("code") == "FLARE_STREAM_NOT_FOUND"


async def test_dispersion_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "exact_atmospheric_pressure_mbar": 1013,
        "exact_ambient_temperature_c": 20,
        "exact_stack_temperature_c": -20,
        "molecular_weight_kg_kmol": 13.668499188201094,
        "exact_emission_rate_kg_s": 6.5,
        "exact_stack_diameter_m": 0.254,
        "exact_wind_speed_m_s": 7,
        "exact_stack_height_m": 8.266,
        "exact_stability_class": "D",
        "exact_downwind_distance_m": 49,
        "exact_crosswind_distance_m": 0,
        "exact_vertical_distance_m": 17.8,
    }
    r = await strict_client.post(
        "/api/v1/flare/dispersion",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert "WS-CA-PR-026" in data["formula_ref"]
    exact = data["exact"]
    assert exact["air_density_kg_m3"] == pytest.approx(1.203614, abs=1e-5)
    assert exact["gas_density_kg_m3"] == pytest.approx(0.657842, abs=1e-5)
    assert exact["stack_exit_velocity_m_s"] == pytest.approx(195.0, abs=1e-2)
    assert exact["sigma_y_m"] == pytest.approx(3.320293, abs=1e-5)
    assert exact["sigma_z_m"] == pytest.approx(2.541848, abs=1e-5)
    assert exact["plume_rise_m"] == pytest.approx(9.842614, abs=1e-4)
    assert exact["effective_height_m"] == pytest.approx(18.108614, abs=1e-4)
    assert exact["concentration_g_m3"] == pytest.approx(17.382344, abs=1e-4)
    assert exact["ground_concentration_g_m3"] == pytest.approx(3.335991e-10, rel=1e-3)
    assert exact["max_concentration_g_m3"] == pytest.approx(0.507696, abs=1e-4)


async def test_dispersion_legacy_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "legacy",
        "gas_release_rate_kg_s": 1.0,
        "molecular_weight_kg_kmol": 16.0,
        "release_height_m": 10.0,
        "wind_speed_m_s": 5.0,
        "pasquill_stability_class": "D",
        "ambient_temperature_k": 293.15,
        "downwind_distance_m": 100.0,
    }
    r = await strict_client.post(
        "/api/v1/flare/dispersion",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "legacy"
    assert data["pasquill_stability_used"] == "D"
    assert data["sigma_y_m"] > 0
    assert data["sigma_z_m"] > 0
    assert data["r_injury_m"] > 0
    assert data["formula_refs"]["concentration"]


async def test_noise_exact_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "exact",
        "exact_flare_height_ft": 200,
        "exact_receiver_distance_ft": 200,
        "exact_flare_gas_mass_lbm_h": 208400,
        "exact_lhv_btu_lbm": 12153,
    }
    r = await strict_client.post(
        "/api/v1/flare/noise",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "exact"
    assert "WS-CA-PR-033" in data["formula_ref"]
    exact = data["exact"]
    assert exact["calorific_value_btu_h"] == pytest.approx(2_532_685_200, rel=1e-9)
    assert exact["heat_release_kw"] == pytest.approx(742287.5733, abs=1e-2)
    assert exact["sound_power_total_db"] == pytest.approx(148.7057219, abs=1e-5)
    assert exact["sound_power_500hz_db"] == pytest.approx(145.2326840, abs=1e-5)
    assert exact["band_pwl_db"][0] == pytest.approx(111.2326840, abs=1e-5)
    assert exact["band_spl_db"][0] == pytest.approx(61.7017841, abs=1e-5)
    assert data["sound_pressure_level_dbA"] == pytest.approx(97.8554054, abs=1e-5)


async def test_noise_legacy_endpoint(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    body = {
        "project_id": str(project.project_id),
        "calculation_mode": "legacy",
        "flame_power_kw": 10000,
        "receiver_distance_m": 100,
        "frequency_hz": 500,
        "directivity_factor_db": 3,
        "event_duration_min": 1,
        "n_events_per_24h": 1,
    }
    r = await strict_client.post(
        "/api/v1/flare/noise",
        json=body,
        headers=_headers(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["calculation_mode"] == "legacy"
    assert data["sound_pressure_level_dbA"] == pytest.approx(137.85, abs=1e-6)
    assert data["leq_24h_dbA"] < data["sound_pressure_level_dbA"]
    assert data["formula_refs"]["source_power"]


async def test_dispersion_noise_validation_and_guard(
    make_granted_project, strict_client, sample_user_token
) -> None:
    project = await make_granted_project("test-user")
    other = await make_granted_project("other-user")
    r422 = await strict_client.post(
        "/api/v1/flare/dispersion",
        json={"project_id": str(project.project_id), "calculation_mode": "exact"},
        headers=_headers(sample_user_token),
    )
    assert r422.status_code == 422
    r404 = await strict_client.post(
        "/api/v1/flare/noise",
        json={
            "project_id": str(other.project_id),
            "calculation_mode": "legacy",
            "flame_power_kw": 1000,
            "receiver_distance_m": 50,
        },
        headers=_headers(sample_user_token),
    )
    assert r404.status_code == 404
