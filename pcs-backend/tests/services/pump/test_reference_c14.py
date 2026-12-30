"""WS-CA-PR-015 泵选型汇总对账测试（Case 1 / Pump-SI / Pump-English）。"""
from __future__ import annotations

import dataclasses
import json
import math
from pathlib import Path

import pytest

from app.services.pump.pump_sizing_service import (
    PumpSizingInput,
    PumpSizingInputError,
    calc_pump_sizing,
)

_FIXTURE = Path(__file__).parent / "fixtures" / "reference_c14_pump_sizing.json"


def _load() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def _assert_close(actual: object, expected: object, rel: float) -> None:
    if expected is None:
        assert actual is None
        return
    if isinstance(expected, str):
        assert actual == expected
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        assert actual == expected
        return
    assert isinstance(actual, (int, float)) and isinstance(expected, (int, float))
    assert actual == pytest.approx(expected, rel=rel, abs=0.0)


@pytest.mark.parametrize("case", _load()["cases"], ids=lambda c: c["id"])
def test_reference_c14_pump_sizing_reconciliation(case: dict) -> None:
    inp = PumpSizingInput(**case["service_inputs"])
    result = calc_pump_sizing(inp)
    rel = case["tolerance"]["rel"]

    for field, expected in case["expected"].items():
        _assert_close(getattr(result, field), expected, rel)

    assert "xls_literal_cells" in result.formula_ref
    assert "specific_speed" in result.formula_ref


def test_reference_c14_pump_si_specific_speed_literal_diff() -> None:
    case = next(c for c in _load()["cases"] if c["id"] == "pump_si_water")
    result = calc_pump_sizing(PumpSizingInput(**case["service_inputs"]))
    xls_literal = case["xls_cached"]["D51_specific_impeller_speed"]
    # XLS D51 为字面值；标准 SI 公式计算值与其差约 0.155%
    assert result.specific_speed_si == pytest.approx(32.01713299752839, rel=1e-9)
    assert result.specific_speed_si == pytest.approx(xls_literal, rel=2e-3)


def test_reference_c14_english_case_vs_xls_cached_within_tolerance() -> None:
    case = next(c for c in _load()["cases"] if c["id"] == "pump_english_water")
    result = calc_pump_sizing(PumpSizingInput(**case["service_inputs"]))
    psi_per_kpa = 6.894757293168361
    hp_per_kw = 1.0 / 0.7456998715822702
    ns_to_si = 0.019362869465772446

    xls = case["xls_cached"]
    assert result.differential_pressure_kpa / psi_per_kpa == pytest.approx(
        xls["D44_differential_pressure_psi"], rel=0.002
    )
    assert result.hydraulic_power_kw * hp_per_kw == pytest.approx(
        xls["D46_hydraulic_power_hp"], rel=0.02
    )
    assert result.specific_speed_si / ns_to_si == pytest.approx(
        xls["D51_specific_speed_english"], rel=0.002
    )


def _base_input(**overrides: object) -> PumpSizingInput:
    base = PumpSizingInput(
        fluid_density_kg_m3=1000.0,
        fluid_viscosity_cp=1.0,
        vapor_pressure_kpa=2.0,
        flow_m3_h=20.0,
        suction_vessel_pressure_kpa=101.325,
        discharge_vessel_pressure_kpa=101.325,
        suction_liquid_level_m=3.0,
        discharge_liquid_level_m=20.0,
        pump_centre_elevation_m=0.5,
        discharge_line_dp_kpa=10.0,
    )
    return dataclasses.replace(base, **overrides)


@pytest.mark.parametrize(
    "overrides",
    [
        {"flow_m3_h": None, "mass_flow_kg_h": None},
        {"flow_m3_h": 20.0, "mass_flow_kg_h": 100.0},
        {"flow_m3_h": 0.0},
        {"mass_flow_kg_h": -1.0, "flow_m3_h": None},
        {"fluid_density_kg_m3": 0.0},
        {"fluid_viscosity_cp": 0.0},
        {"vapor_pressure_kpa": -1.0},
        {"design_flow_margin_pct": -1.0},
        {"suction_line_dp_kpa": -1.0},
        {"npsh_design_margin_m": -1.0},
        {"discharge_control_valve_allowance_kpa": -1.0},
        {"pump_efficiency": 0.0},
        {"pump_efficiency": 1.1},
        {"pump_speed_rpm": 0.0},
        {"number_of_stages": 0},
        {"impeller_diameter_mm": 0.0},
        {"npsh_required_m": 0.0},
        {"discharge_liquid_level_m": -50.0},
    ],
)
def test_reference_c14_invalid_inputs(overrides: dict) -> None:
    with pytest.raises(PumpSizingInputError):
        calc_pump_sizing(_base_input(**overrides))


def test_reference_c14_npsh_fail_when_required_exceeds_available() -> None:
    # 吸上高度低于泵中心 + 高蒸气压 → NPSHa 不足
    result = calc_pump_sizing(
        _base_input(
            suction_liquid_level_m=0.0,
            vapor_pressure_kpa=100.0,
            npsh_required_m=1.0,
        )
    )
    assert result.npsh_available_design_m < 0.0
    assert result.npsh_check_result == "FAIL"


def test_reference_c14_mass_flow_and_default_efficiency() -> None:
    result = calc_pump_sizing(
        _base_input(
            flow_m3_h=None,
            mass_flow_kg_h=20000.0,
            pump_efficiency=None,
            npsh_required_m=None,
        )
    )
    assert result.normal_flow_m3_h == pytest.approx(20.0)
    assert result.pump_efficiency == pytest.approx(
        calc_pump_sizing(_base_input()).pump_efficiency
    )
    assert result.npsh_margin_to_required_m is None


def test_reference_c14_result_is_frozen() -> None:
    result = calc_pump_sizing(_base_input())
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.design_flow_m3_h = 1.0  # type: ignore[misc]
    assert math.isfinite(result.specific_speed_si)
