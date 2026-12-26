"""PSV 多工况叠加聚合测试（仅支持有标准公式的工况）。"""
from __future__ import annotations

import pytest

from app.services.psv import ReliefAggregateInput, ReliefCase, calc_relief_aggregate
from app.services.psv.fire_case_service import FireCaseFormulaRef
from app.services.psv.other_cases_service import OtherCaseFormulaRef
from app.services.psv.relief_aggregator_service import PsvAggregateInputError

_FIRE_REF = FireCaseFormulaRef(
    standard="API_521", version="7th", clause="§4.4.13.2.4.2 Eq.7/8 & Table 5"
)
_THERMAL_REF = OtherCaseFormulaRef(standard="API_521", version="7th", clause="§4.4.12 Eq.2")


@pytest.mark.parametrize("scenario", ["FIRE", "THERMAL_EXPANSION"])
def test_single_case_dominant_is_self(scenario):
    case = ReliefCase(
        scenario=scenario,  # type: ignore[arg-type]
        relief_mass_flow_kgs=1.5,
        relief_volume_flow_m3s=1.25,
        formula_ref=_FIRE_REF,
    )
    r = calc_relief_aggregate(ReliefAggregateInput(cases=(case,)))
    assert r.max_relief_mass_flow_kgs == 1.5
    assert r.max_relief_volume_flow_m3s == 1.25
    assert r.dominant_scenario == scenario
    assert r.case_count == 1


def test_multi_case_takes_max_not_sum():
    cases = (
        ReliefCase(
            "FIRE", relief_mass_flow_kgs=5.0, relief_volume_flow_m3s=4.0,
            formula_ref=_FIRE_REF,
        ),
        ReliefCase(
            "THERMAL_EXPANSION", relief_mass_flow_kgs=1.2,
            relief_volume_flow_m3s=1.0, formula_ref=_THERMAL_REF,
        ),
    )
    r = calc_relief_aggregate(ReliefAggregateInput(cases=cases))
    assert r.max_relief_mass_flow_kgs == 5.0
    assert r.max_relief_volume_flow_m3s == 4.0
    assert r.dominant_scenario == "FIRE"
    assert r.max_relief_mass_flow_kgs < 5.0 + 1.2
    assert r.cases == cases


def test_dominant_scenario_thermal_expansion():
    cases = (
        ReliefCase(
            "FIRE", relief_mass_flow_kgs=2.0, relief_volume_flow_m3s=1.5,
            formula_ref=_FIRE_REF,
        ),
        ReliefCase(
            "THERMAL_EXPANSION", relief_mass_flow_kgs=10.0,
            relief_volume_flow_m3s=8.0, formula_ref=_THERMAL_REF,
        ),
    )
    r = calc_relief_aggregate(ReliefAggregateInput(cases=cases))
    assert r.dominant_scenario == "THERMAL_EXPANSION"


def test_tie_takes_first():
    cases = (
        ReliefCase(
            "FIRE", relief_mass_flow_kgs=5.0, relief_volume_flow_m3s=4.0,
            formula_ref=_FIRE_REF,
        ),
        ReliefCase(
            "THERMAL_EXPANSION", relief_mass_flow_kgs=5.0,
            relief_volume_flow_m3s=4.0, formula_ref=_THERMAL_REF,
        ),
    )
    r = calc_relief_aggregate(ReliefAggregateInput(cases=cases))
    assert r.dominant_scenario == "FIRE"


def test_empty_cases_raises():
    with pytest.raises(PsvAggregateInputError) as exc_info:
        calc_relief_aggregate(ReliefAggregateInput(cases=()))
    assert exc_info.value.code == "PSV_INPUT_ERROR"
    assert exc_info.value.status == 422


def test_negative_mass_flow_raises():
    case = ReliefCase(
        "FIRE", relief_mass_flow_kgs=-1.0, relief_volume_flow_m3s=0.0,
        formula_ref=_FIRE_REF,
    )
    with pytest.raises(PsvAggregateInputError):
        calc_relief_aggregate(ReliefAggregateInput(cases=(case,)))


def test_unsupported_scenario_raises():
    with pytest.raises(PsvAggregateInputError):
        calc_relief_aggregate(ReliefAggregateInput(cases=(ReliefCase(
            "BLOCKED_OUTLET",  # type: ignore[arg-type]
            relief_mass_flow_kgs=1.0,
            relief_volume_flow_m3s=1.0,
            formula_ref=_FIRE_REF,
        ),)))


def test_all_zero_dominant_is_first():
    cases = (
        ReliefCase(
            "FIRE", relief_mass_flow_kgs=0.0, relief_volume_flow_m3s=0.0,
            formula_ref=_FIRE_REF,
        ),
        ReliefCase(
            "THERMAL_EXPANSION", relief_mass_flow_kgs=0.0,
            relief_volume_flow_m3s=0.0, formula_ref=_THERMAL_REF,
        ),
    )
    r = calc_relief_aggregate(ReliefAggregateInput(cases=cases))
    assert r.max_relief_mass_flow_kgs == 0.0
    assert r.dominant_scenario == "FIRE"
