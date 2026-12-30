"""WS-CA-PR-008 立式两相分离器 sizing 逐格对账测试（2026-12-28 批 7）。"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from app.services.vessel.vertical_two_phase_separator_service import (
    VerticalTwoPhaseSeparatorInput,
    VerticalTwoPhaseSeparatorInputError,
    calc_vertical_two_phase_separator,
)

_FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "reference_c08_vertical_two_phase_separator.json"
)


def _load() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def _case(case_id: str) -> dict:
    return next(c for c in _load()["cases"] if c["id"] == case_id)


def test_reference_c08_si_exact_reconciliation() -> None:
    case = _case("vertical_two_phase_separator_si")
    result = calc_vertical_two_phase_separator(
        VerticalTwoPhaseSeparatorInput(**case["service_inputs"])
    )
    rel = case["tolerance"]["rel"]
    for field, expected in case["xls_cached_si"].items():
        actual = getattr(result, field)
        if expected is None:
            assert actual is None
        elif isinstance(expected, bool):
            assert actual is expected
        else:
            assert actual == pytest.approx(expected, rel=rel, abs=0.0), field

    for key in (
        "vapour_flow",
        "volumetric_and_density",
        "vapour_sizing",
        "heights",
        "slug",
        "total_height",
        "nozzles",
    ):
        assert key in result.formula_ref


def test_reference_c08_english_vs_xls_converted_within_rounding_tolerance() -> None:
    case = _case("vertical_two_phase_separator_english")
    result = calc_vertical_two_phase_separator(
        VerticalTwoPhaseSeparatorInput(**case["service_inputs"])
    )
    for field, expected in case["xls_cached_english_converted_si"].items():
        actual = getattr(result, field)
        assert actual == pytest.approx(expected, rel=case["tolerance"]["rel"]), field

    # 最大偏差来源：English 表 M32 按英寸 ROUNDUP（13 in=330.2 mm）而 SI 服务
    # 按整毫米 ROUNDUP（321 mm），相对偏差 ≈ 2.79%。
    xls_m32 = case["xls_cached_english_converted_si"]["height_lahh_to_inlet_mm"]
    assert result.height_lahh_to_inlet_mm == pytest.approx(321.0, rel=1e-12)
    assert abs(result.height_lahh_to_inlet_mm - xls_m32) / xls_m32 == pytest.approx(
        0.0278619, rel=1e-3
    )


def test_reference_c08_no_demister_branch() -> None:
    inp = VerticalTwoPhaseSeparatorInput(
        **_case("vertical_two_phase_separator_si")["service_inputs"],
        demister_installed=False,
    )
    result = calc_vertical_two_phase_separator(inp)
    assert result.height_demister_to_top_tangent_mm is None
    assert result.demister_allowance_mm is None
    assert result.height_inlet_to_top_mm == pytest.approx(900.0)
    # 2260 + 900 + 500 + 321 = 3981 mm
    assert result.total_tan_tan_height_mm == pytest.approx(3981.0)
    assert result.l_over_d_ratio == pytest.approx(3.7)


def test_reference_c08_manual_diameter_override_and_slug_warning() -> None:
    base = _case("vertical_two_phase_separator_si")["service_inputs"]
    result = calc_vertical_two_phase_separator(
        VerticalTwoPhaseSeparatorInput(
            **base, manual_diameter_mm=1200.0, slug_capacity_m3=5.0
        )
    )
    assert result.diameter_used_mm == pytest.approx(1200.0)
    assert result.vessel_cross_section_m2 == pytest.approx(
        3.141592653589793 * 1.2**2 / 4.0
    )
    assert result.slug_volume_warning is True


def _base(**overrides: object) -> VerticalTwoPhaseSeparatorInput:
    data = dict(_case("vertical_two_phase_separator_si")["service_inputs"])
    data.update(overrides)
    return VerticalTwoPhaseSeparatorInput(**data)


@pytest.mark.parametrize(
    "overrides",
    [
        {"oil_mass_flow_kg_h": -1.0},
        {"oil_mass_flow_kg_h": 0.0, "water_mass_flow_kg_h": 0.0},
        {"vapour_standard_flow_m3_h": 0.0},
        {"vapour_molecular_weight_kg_kmol": 0.0},
        {"oil_density_kg_m3": 0.0},
        {"vapour_density_kg_m3": 0.0},
        {"water_density_kg_m3": 0.0},
        {"vapour_density_kg_m3": 800.0},
        {"k_factor_m_s": 0.0},
        {"slug_capacity_m3": -1.0},
        {"manual_diameter_mm": 0.0},
        {"lah_to_lahh_min": 0.0},
        {"lal_to_lah_min": 0.0},
        {"lall_to_lal_min": 0.0},
        {"min_half_holdup_mm": -1.0},
        {"bottom_to_lall_mm": -1.0},
        {"inlet_device_rmv2_limit": 0.0},
        {"vapour_outlet_rmv2_limit": 0.0},
        {"liquid_outlet_velocity_limit_m_s": 0.0},
        {"inlet_nozzle_specified_min_id_mm": 0.0},
    ],
)
def test_reference_c08_invalid_inputs(overrides: dict) -> None:
    with pytest.raises(VerticalTwoPhaseSeparatorInputError):
        calc_vertical_two_phase_separator(_base(**overrides))


def test_reference_c08_result_is_frozen() -> None:
    result = calc_vertical_two_phase_separator(_base())
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.diameter_used_mm = 1.0  # type: ignore[misc]
