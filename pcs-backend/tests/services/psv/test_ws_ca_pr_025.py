"""WS-CA-PR-025 AS 1210 / AS 1797 主路径逐格对账测试。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_BACKEND_ROOT = Path(__file__).resolve().parents[3]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.psv.as1210_as1797_service import (  # noqa: E402
    As1210As1797InputError,
    CvFailureInput,
    FireReliefInput,
    TubeRuptureInput,
    calc_control_valve_failure,
    calc_fire_relief,
    calc_tube_rupture,
)

_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "reference_c21_ws_ca_pr_025.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
TOL = 1e-9


def test_fire_relief_sample_matches_xls() -> None:
    block = REFERENCE["fire_relief"]
    result = calc_fire_relief(FireReliefInput(**block["input"]))
    for key, value in block["expected"].items():
        assert getattr(result, key) == pytest.approx(value, rel=TOL), key


def test_fire_relief_selected_as1210_path() -> None:
    block = REFERENCE["fire_relief"]
    payload = dict(block["input"], standard="AS1210")
    result = calc_fire_relief(FireReliefInput(**payload))
    expected = block["expected"]
    assert result.selected_relief_load_kg_hr == pytest.approx(
        expected["as_relief_load_kg_hr"], rel=TOL
    )
    assert result.selected_required_area_mm2 == pytest.approx(
        expected["as_required_area_mm2"], rel=TOL
    )
    assert result.selected_area_using_hysys_mm2 == pytest.approx(
        expected["as_area_using_hysys_mm2"], rel=TOL
    )


def test_fire_relief_non_wetted_gas_paths() -> None:
    block = REFERENCE["fire_relief"]
    payload = dict(block["input"], wetted_vessel=False)
    result = calc_fire_relief(FireReliefInput(**payload))
    assert result.api_wetted_area_m2 == 0.0
    assert result.as_wetted_area_m2 == pytest.approx(
        block["expected"]["as_wetted_area_m2"], rel=TOL
    )
    assert result.api_heat_absorption_kw == 0.0
    assert result.as_heat_absorption_kw == 0.0
    assert result.api_relief_load_kg_hr == 0.0
    assert result.as_relief_load_kg_hr == 0.0
    assert result.api_non_liquefied_relief_load_kg_hr > 0.0
    assert result.api_non_liquefied_required_area_mm2 > 0.0
    assert result.as_non_liquefied_relief_load_kg_hr > 0.0
    assert result.as_non_liquefied_required_area_mm2 > 0.0


def test_fire_relief_horizontal_wetted_area_branch() -> None:
    block = REFERENCE["fire_relief"]
    payload = dict(block["input"], orientation="H")
    result = calc_fire_relief(FireReliefInput(**payload))
    # API520 horizontal actual wetted area (level above centreline):
    assert result.api_wetted_area_m2 > 0.0
    # AS1210 horizontal height > 7500 mm branch uses the horizontal 7.5 m area.
    assert result.as_wetted_area_m2 == pytest.approx(
        39.3253069322022, rel=TOL
    )


def test_tube_rupture_sample_matches_xls() -> None:
    block = REFERENCE["tube_rupture"]
    result = calc_tube_rupture(TubeRuptureInput(**block["input"]))
    for key, value in block["expected"].items():
        if isinstance(value, str):
            assert getattr(result, key) == value, key
        else:
            assert getattr(result, key) == pytest.approx(value, rel=TOL), key


def test_tube_rupture_liquid_and_vapor_phase_branches() -> None:
    block = REFERENCE["tube_rupture"]
    exp = block["expected"]
    liquid = calc_tube_rupture(
        TubeRuptureInput(**dict(block["input"], phase_relieved="L"))
    )
    assert liquid.vapor_relief_rate_wv_kg_hr == 0.0
    assert liquid.relief_load_kg_hr > exp["liquid_relief_rate_wl_kg_hr"]
    assert liquid.required_area_mm2 == pytest.approx(
        liquid.liquid_only_required_area_mm2, rel=TOL
    )
    assert liquid.calculation_type == "N/A"

    vapor = calc_tube_rupture(
        TubeRuptureInput(**dict(block["input"], phase_relieved="V"))
    )
    assert vapor.relief_load_kg_hr == pytest.approx(
        exp["vapor_relief_rate_wv_kg_hr"], rel=TOL
    )
    assert vapor.required_area_mm2 == pytest.approx(
        exp["vapor_only_required_area_mm2"], rel=TOL
    )


def test_control_valve_failure_sample_matches_xls() -> None:
    block = REFERENCE["control_valve_failure"]
    result = calc_control_valve_failure(
        CvFailureInput(**block["input"])
    )
    for key, value in block["expected"].items():
        if isinstance(value, str):
            assert getattr(result, key) == value, key
        else:
            assert getattr(result, key) == pytest.approx(value, rel=TOL), key


def test_control_valve_failure_no_normal_liquid_branch() -> None:
    block = REFERENCE["control_valve_failure"]
    result = calc_control_valve_failure(
        CvFailureInput(
            **dict(block["input"], normal_liquid_rate_kg_hr=0.0)
        )
    )
    assert result.inlet_valve_failure_liquid_load_kg_hr == 0.0
    assert result.inlet_valve_failure_liquid_area_mm2 == 0.0
    assert result.inlet_valve_failure_vapor_load_kg_hr == pytest.approx(
        result.vapor_valve_capacity_kg_hr
        - result.blocked_vapor_outlet_load_kg_hr,
        rel=TOL,
    )
    assert result.inlet_valve_failure_vapor_area_mm2 > 0.0
    assert result.gas_blow_by_load_kg_hr == 0.0
    assert result.gas_blow_by_area_mm2 == 0.0


def test_validation_errors() -> None:
    block = REFERENCE["fire_relief"]
    with pytest.raises(As1210As1797InputError):
        calc_fire_relief(
            FireReliefInput(**dict(block["input"], overpressure_pct=22.0))
        )
    tblock = REFERENCE["tube_rupture"]
    with pytest.raises(As1210As1797InputError):
        calc_tube_rupture(
            TubeRuptureInput(**dict(tblock["input"], phase_relieved="X"))
        )
