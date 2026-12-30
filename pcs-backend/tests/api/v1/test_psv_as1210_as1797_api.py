"""WS-CA-PR-025 AS 1210 / AS 1797 API 端点测试。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

_FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "services"
    / "psv"
    / "fixtures"
    / "reference_c21_ws_ca_pr_025.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
_ENDPOINT = "/api/v1/psv/as1210-as1797/calculate"
_TOL = 1e-9


def _body(scenario: str, block: str) -> dict[str, Any]:
    field = "fire" if scenario == "FIRE" else block
    return {"scenario": scenario, field: REFERENCE[block]["input"]}


async def test_fire_scenario_200(strict_client, sample_user_token) -> None:
    r = await strict_client.post(
        _ENDPOINT,
        json=_body("FIRE", "fire_relief"),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["scenario"] == "FIRE"
    assert data["fire"]["relieving_pressure_kpaa"] == pytest.approx(2642.3)
    assert data["fire"]["api_required_area_mm2"] == pytest.approx(
        REFERENCE["fire_relief"]["expected"]["api_required_area_mm2"], rel=_TOL
    )
    assert data["tube_rupture"] is None


async def test_tube_rupture_scenario_200(strict_client, sample_user_token) -> None:
    r = await strict_client.post(
        _ENDPOINT,
        json=_body("TUBE_RUPTURE", "tube_rupture"),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["scenario"] == "TUBE_RUPTURE"
    assert data["tube_rupture"]["required_area_mm2"] == pytest.approx(
        REFERENCE["tube_rupture"]["expected"]["required_area_mm2"], rel=_TOL
    )


async def test_control_valve_failure_scenario_200(
    strict_client, sample_user_token
) -> None:
    r = await strict_client.post(
        _ENDPOINT,
        json=_body("CONTROL_VALVE_FAILURE", "control_valve_failure"),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["scenario"] == "CONTROL_VALVE_FAILURE"
    cv = data["control_valve_failure"]
    assert cv["vapor_valve_capacity_kg_hr"] == pytest.approx(
        REFERENCE["control_valve_failure"]["expected"]["vapor_valve_capacity_kg_hr"],
        rel=_TOL,
    )
    assert cv["gas_blow_by_area_mm2"] == pytest.approx(2009.58152680836, rel=_TOL)


async def test_missing_scenario_block_422(strict_client, sample_user_token) -> None:
    r = await strict_client.post(
        _ENDPOINT,
        json={"scenario": "FIRE"},
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"


async def test_service_validation_422(strict_client, sample_user_token) -> None:
    body = _body("FIRE", "fire_relief")
    body["fire"]["overpressure_pct"] = 50.0
    r = await strict_client.post(
        _ENDPOINT,
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"
