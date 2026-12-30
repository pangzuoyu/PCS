"""WS-CA-PR-020 水合物抑制剂反算逐格对账测试。"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import pytest

_BACKEND_ROOT = Path(__file__).resolve().parents[3]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.psychro import (  # noqa: E402
    HydrateInhibitionError,
    HydrateInhibitionInverseInput,
    calc_hydrate_inhibition_inverse,
)

_FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "reference_c20_hydrate_inhibitor_inverse.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
TOL = REFERENCE["tolerance"]


@pytest.mark.parametrize(
    "case_id", [c["id"] for c in REFERENCE["cases"]]
)
def test_case_matches_xls_values(case_id: str) -> None:
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    result = calc_hydrate_inhibition_inverse(
        HydrateInhibitionInverseInput(**case["service_inputs"])
    )
    exp = case["expected"]
    for key, value in exp.items():
        assert getattr(result, key) == pytest.approx(value, rel=TOL), key
    assert (
        result.inhibitor_injection_rate_lb_hr
        == pytest.approx(
            result.inhibitor_injection_rate_kg_hr * 2.20462262185,
            rel=TOL,
        )
    )
    assert result.solution_inhibitor_wt_pct == pytest.approx(
        result.selected_inhibitor_wt_pct, rel=TOL
    )


def test_xls_selector_threshold() -> None:
    base = dict(free_water_flow_kg_hr=122.5)
    low = calc_hydrate_inhibition_inverse(
        HydrateInhibitionInverseInput(
            required_depression_c=5.0, **base
        )
    )
    high = calc_hydrate_inhibition_inverse(
        HydrateInhibitionInverseInput(
            required_depression_c=12.0, **base
        )
    )
    assert low.selected_model == "HAMMERSCHMIDT"
    assert high.selected_model == "NIELSEN"


def test_k_override() -> None:
    result = calc_hydrate_inhibition_inverse(
        HydrateInhibitionInverseInput(
            required_depression_c=5.0,
            free_water_flow_kg_hr=122.5,
            hydrate_inhibitor_type="MEOH",
            hammerschmidt_k_override=3000.0,
        )
    )
    assert result.hammerschmidt_k == 3000.0
    assert result.hammerschmidt_inhibitor_wt_pct == pytest.approx(
        100 * 32.04 * 5.0 / (3000.0 * 0.555555555555556 + 5.0 * 32.04),
        rel=TOL,
    )


def test_result_is_frozen() -> None:
    result = calc_hydrate_inhibition_inverse(
        HydrateInhibitionInverseInput(
            required_depression_c=12.0,
            free_water_flow_kg_hr=122.5,
        )
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.selected_model = "HAMMERSCHMIDT"  # type: ignore[misc]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"required_depression_c": 0.0, "free_water_flow_kg_hr": 1.0},
        {"required_depression_c": 2.0, "free_water_flow_kg_hr": 0.0},
        {
            "required_depression_c": 2.0,
            "free_water_flow_kg_hr": 1.0,
            "inlet_inhibitor_concentration_wt_pct": 0.0,
        },
        {
            "required_depression_c": 2.0,
            "free_water_flow_kg_hr": 1.0,
            "inlet_inhibitor_concentration_wt_pct": 101.0,
        },
        {
            "required_depression_c": 2.0,
            "free_water_flow_kg_hr": 1.0,
            "hammerschmidt_k_override": 0.0,
        },
    ],
)
def test_invalid_input_raises(kwargs: dict) -> None:
    with pytest.raises(HydrateInhibitionError):
        calc_hydrate_inhibition_inverse(
            HydrateInhibitionInverseInput(**kwargs)
        )


def test_inlet_concentration_below_required_raises() -> None:
    with pytest.raises(HydrateInhibitionError):
        calc_hydrate_inhibition_inverse(
            HydrateInhibitionInverseInput(
                required_depression_c=12.0,
                free_water_flow_kg_hr=122.5,
                inlet_inhibitor_concentration_wt_pct=20.0,
            )
        )
