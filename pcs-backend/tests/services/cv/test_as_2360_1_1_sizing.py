"""AS 2360.1.1 孔板完整 sizing 补充测试（Liquid / 取压方式 / 校验/收敛）。"""
from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from app.services.cv import as_2360_1_1_service
from app.services.cv.as_2360_1_1_service import (
    As2360InputError,
    As2360SizingInput,
    As2360SizingResult,
    calc_as_2360_1_1_sizing,
)

_BASE = dict(
    mass_flow_kg_s=10.0,
    inlet_pressure_kpa=1000.0,
    differential_pressure_kpa=50.0,
    dynamic_viscosity_pa_s=1.0e-3,
    pipe_inside_diameter_m=0.1,
    fluid_density_kg_m3=998.0,
    gas_specific_heat_ratio=1.4,
)


def test_liquid_sizing_uses_unity_expansion_and_no_sonic() -> None:
    result = calc_as_2360_1_1_sizing(
        As2360SizingInput(**_BASE, fluid_type="Liquid")
    )
    assert result.expansion_factor == pytest.approx(1.0, rel=1e-12)
    assert result.sonic_velocity_m_s is None
    assert result.limits_checklist["subsonic_flow"] == "N/A"
    assert 0.0 < result.beta_ratio < 1.0
    assert result.orifice_diameter_m == pytest.approx(
        result.beta_ratio * _BASE["pipe_inside_diameter_m"], rel=1e-12
    )


def test_corner_tapping_checklist_marks_flange_rows_na() -> None:
    result = calc_as_2360_1_1_sizing(
        As2360SizingInput(**_BASE, fluid_type="Liquid", tapping_type="Corner")
    )
    assert result.relative_tapping_l1 == 0.0
    assert result.relative_tapping_l2 == 0.0
    assert result.limits_checklist["flange_tappings_re_min"] == "N/A"
    corners = {
        result.limits_checklist["corner_tappings_re_low"],
        result.limits_checklist["corner_tappings_re_high"],
    }
    assert corners <= {"OK", "Limit", "N/A"}
    assert corners != {"N/A"}


def test_d_and_d_half_tapping_uses_exact_fractions() -> None:
    result = calc_as_2360_1_1_sizing(
        As2360SizingInput(**_BASE, fluid_type="Liquid", tapping_type="D & D/2")
    )
    assert result.relative_tapping_l1 == 1.0
    assert result.relative_tapping_l2 == 0.47
    assert result.limits_checklist["flange_tappings_re_min"] in {"OK", "Limit"}


@pytest.mark.parametrize(
    "overrides",
    [
        {"differential_pressure_kpa": 1000.0},
        {"differential_pressure_kpa": 0.0},
        {"dynamic_viscosity_pa_s": 0.0},
        {"pipe_inside_diameter_m": 0.0},
        {"fluid_type": "Plasma"},
        {"tapping_type": "Unknown"},
        {"fluid_type": "Gas", "gas_specific_heat_ratio": 2.0},
        {"max_iterations": 0},
        {"tolerance": 0.0},
    ],
)
def test_invalid_sizing_inputs_raise(overrides: dict) -> None:
    kwargs = {**_BASE, **overrides}
    with pytest.raises(As2360InputError):
        calc_as_2360_1_1_sizing(As2360SizingInput(**kwargs))


def test_sizing_raises_when_iteration_not_converged() -> None:
    with pytest.raises(As2360InputError, match="未收敛"):
        calc_as_2360_1_1_sizing(
            As2360SizingInput(**_BASE, max_iterations=1, tolerance=1e-12)
        )


def test_sizing_result_and_input_are_frozen() -> None:
    inp = As2360SizingInput(**_BASE)
    result = calc_as_2360_1_1_sizing(inp)
    assert isinstance(result, As2360SizingResult)
    with pytest.raises(FrozenInstanceError):
        inp.mass_flow_kg_s = 2.0  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        result.beta_ratio = 0.1  # type: ignore[misc]


def test_sizing_exported() -> None:
    assert "calc_as_2360_1_1_sizing" in as_2360_1_1_service.__all__
    assert "As2360SizingInput" in as_2360_1_1_service.__all__
    assert "As2360SizingResult" in as_2360_1_1_service.__all__
