"""批 A 服务层：AS 1210 超压聚合（sizing / fire_case / max 三选一）。"""
from __future__ import annotations

import pytest

from app.services.psv.as1210_overpressure_service import (
    As1210InputError,
    As1210ReliefInput,
    FireCaseInput,
    calc_as1210_overpressure,
    calc_as1210_relief_sizing,
    calc_fire_case,
)

_RELIEF = As1210ReliefInput(
    mawp_kpa=1000.0,
    tube_rupture_mass_kg_s=0.1,
    control_valve_failure_mode="AIR_FAIL",
    fire_case_wetted_area_m2=10.0,
    as1210_pressure_factor=1.21,
    scenario="TUBE_RUPTURE",
)
_FIRE = FireCaseInput(
    wetted_area_m2=10.0,
    latent_heat_kj_kg=300.0,
    environment_factor_F=1.0,
    fire_case_standard="API_521",
)


def test_composite_parts_match_direct_calls() -> None:
    result = calc_as1210_overpressure(_RELIEF, _FIRE, "max")
    assert result.relief == calc_as1210_relief_sizing(_RELIEF)
    assert result.fire_case == calc_fire_case(_FIRE)
    assert result.capacity_basis == "max"


def test_composite_basis_relief_sizing() -> None:
    result = calc_as1210_overpressure(_RELIEF, _FIRE, "relief_sizing")
    assert result.selected_capacity_kg_s == result.relief.required_relief_capacity_kg_s


def test_composite_basis_fire_case() -> None:
    result = calc_as1210_overpressure(_RELIEF, _FIRE, "fire_case")
    assert result.selected_capacity_kg_s == result.fire_case.required_mass_flow_kg_s


def test_composite_basis_max_picks_larger() -> None:
    result = calc_as1210_overpressure(_RELIEF, _FIRE, "max")
    assert result.selected_capacity_kg_s == max(
        result.relief.required_relief_capacity_kg_s,
        result.fire_case.required_mass_flow_kg_s,
    )
    assert result.fire_case.required_mass_flow_kg_s > result.relief.required_relief_capacity_kg_s


def test_composite_zero_fire_input_yields_zero() -> None:
    """全零 FireCaseInput → 0.0 不抛错；max 取 sizing。"""
    zero = calc_fire_case(FireCaseInput())
    assert zero.required_mass_flow_kg_s == 0.0
    result = calc_as1210_overpressure(_RELIEF, FireCaseInput(), "max")
    assert result.selected_capacity_kg_s == result.relief.required_relief_capacity_kg_s


def test_composite_rejects_unknown_basis() -> None:
    with pytest.raises(As1210InputError):
        calc_as1210_overpressure(_RELIEF, _FIRE, "bogus")  # type: ignore[arg-type]


def test_composite_rejects_zero_mawp() -> None:
    bad = As1210ReliefInput(
        mawp_kpa=0.0,
        tube_rupture_mass_kg_s=0.1,
        control_valve_failure_mode="AIR_FAIL",
        fire_case_wetted_area_m2=10.0,
        as1210_pressure_factor=1.21,
        scenario="TUBE_RUPTURE",
    )
    with pytest.raises(As1210InputError):
        calc_as1210_overpressure(bad, _FIRE)
