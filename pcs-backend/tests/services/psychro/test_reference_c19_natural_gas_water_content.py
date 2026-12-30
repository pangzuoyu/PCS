"""WS-CA-PR-019 天然气饱和水含量（Behr/Kazim + GPSA 酸气项）逐格对账测试。"""
from __future__ import annotations

import dataclasses
import json
import math
import sys
from pathlib import Path

import pytest

_BACKEND_ROOT = Path(__file__).resolve().parents[3]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.psychro import (  # noqa: E402
    NaturalGasWaterContentInput,
    NaturalGasWaterContentInputError,
    calc_natural_gas_water_content,
)

_FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "reference_c19_natural_gas_water_content.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
TOL = REFERENCE["tolerance"]


def _case_ids() -> list[str]:
    return [c["id"] for c in REFERENCE["cases"]]


def _case(case_id: str) -> dict:
    return next(c for c in REFERENCE["cases"] if c["id"] == case_id)


@pytest.mark.parametrize("case_id", _case_ids())
def test_case_matches_xls_values(case_id: str) -> None:
    case = _case(case_id)
    result = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(**case["service_inputs"])
    )
    conv = case["conversion_expected"]
    assert result.temperature_f == pytest.approx(conv["temperature_f"], rel=TOL)
    assert result.pressure_psia == pytest.approx(conv["pressure_psia"], rel=TOL)

    exp = case["expected"]
    assert result.correlation == exp["correlation"]
    assert result.hydrocarbon_water_content_lb_per_mmscf == pytest.approx(
        exp["hydrocarbon_water_content_lb_per_mmscf"], rel=TOL
    )
    assert result.co2_water_content_lb_per_mmscf == pytest.approx(
        exp["co2_water_content_lb_per_mmscf"], rel=TOL
    )
    assert result.h2s_water_content_lb_per_mmscf == pytest.approx(
        exp["h2s_water_content_lb_per_mmscf"], rel=TOL
    )
    assert result.water_content_lb_per_mmscf_wet_gas == pytest.approx(
        exp["water_content_lb_per_mmscf_wet_gas"], rel=TOL
    )
    assert result.water_content_mg_per_sm3_wet_gas == pytest.approx(
        exp["water_content_mg_per_sm3_wet_gas"], rel=TOL
    )
    assert result.temperature_in_range is exp["temperature_in_range"]
    assert result.pressure_in_range is exp["pressure_in_range"]
    assert result.acid_gas_in_range is exp["acid_gas_in_range"]
    assert list(result.warnings) == exp["warnings"]


@pytest.mark.parametrize("case_id", _case_ids())
def test_mg_conversion_uses_xls_factor(case_id: str) -> None:
    case = _case(case_id)
    result = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(**case["service_inputs"])
    )
    expected = result.water_content_lb_per_mmscf_wet_gas * 35.315 / 2.205
    assert result.water_content_mg_per_sm3_wet_gas == pytest.approx(
        expected, rel=1e-12
    )
    assert math.isfinite(result.water_content_mg_per_sm3_wet_gas)


@pytest.mark.parametrize("case_id", _case_ids())
def test_si_and_imperial_input_conversion(case_id: str) -> None:
    case = _case(case_id)
    si = case["service_inputs"]
    conv = case["conversion_expected"]
    assert si["temperature_c"] * 9.0 / 5.0 + 32.0 == pytest.approx(
        conv["temperature_f"], rel=1e-12
    )
    expected_psia = (si["pressure_kpa"] / 100.0) * 14.50377
    assert expected_psia == pytest.approx(conv["pressure_psia"], rel=1e-12)


def test_input_validation_errors() -> None:
    with pytest.raises(NaturalGasWaterContentInputError, match="temperature_c"):
        NaturalGasWaterContentInput(-300.0, 1000.0)
    with pytest.raises(NaturalGasWaterContentInputError, match="pressure_kpa"):
        NaturalGasWaterContentInput(50.0, 0.0)
    with pytest.raises(NaturalGasWaterContentInputError, match="co2_mol_pct"):
        NaturalGasWaterContentInput(50.0, 1000.0, co2_mol_pct=101.0)
    with pytest.raises(NaturalGasWaterContentInputError, match="h2s_mol_pct"):
        NaturalGasWaterContentInput(50.0, 1000.0, h2s_mol_pct=-1.0)
    with pytest.raises(NaturalGasWaterContentInputError, match="超过 100"):
        NaturalGasWaterContentInput(50.0, 1000.0, co2_mol_pct=70.0, h2s_mol_pct=40.0)


def test_limit_check_warnings() -> None:
    low_t = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(10.0, 10000.0)
    )
    assert low_t.temperature_in_range is False
    assert any("temperature" in w for w in low_t.warnings)

    low_p = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(50.0, 1000.0)
    )
    assert low_p.pressure_in_range is False
    assert any("pressure" in w for w in low_p.warnings)

    high_acid = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(50.0, 10000.0, 41.0, 0.0)
    )
    assert high_acid.acid_gas_in_range is False
    assert any("CO2+H2S" in w for w in high_acid.warnings)


def test_result_and_input_are_frozen() -> None:
    spec = NaturalGasWaterContentInput(50.0, 10000.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.temperature_c = 60.0  # type: ignore[misc]
    result = calc_natural_gas_water_content(spec)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.correlation = "X"  # type: ignore[misc]


def test_known_xls_cross_wiring_defect_is_registered() -> None:
    defect_ids = {d["id"] for d in REFERENCE["known_xls_defects"]}
    assert "gpsa_20_8_20_9_cross_wired" in defect_ids
    result = calc_natural_gas_water_content(
        NaturalGasWaterContentInput(50.0, 10000.0, 11.0, 3.0)
    )
    ref = result.formula_ref
    assert "corrected" in ref["known_defect"]
    assert "20-9" in ref["co2_component"]
    assert "20-8" in ref["h2s_component"]
