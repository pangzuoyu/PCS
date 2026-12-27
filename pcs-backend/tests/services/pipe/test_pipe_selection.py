"""管道选型服务测试（按流速 / 按允许压降 + 管道等级内径解析）。"""
from __future__ import annotations

import pytest

from app.services.pipe.pipe_selection_service import (
    allowed_dns_for_pipe_class,
    derive_flow_conditions,
    resolve_pipe_size,
    size_by_dp,
    size_by_velocity,
    size_pipe,
)
from app.services.pipe.sizing_service import (
    PipeSizingConvergenceError,
    PipeSizingInputError,
)

_BASE = {
    "max_mass_flow_kg_h": 36000.0,  # 10 kg/s = 0.01 m³/s @ rho=1000
    "density_kg_m3": 1000.0,
    "viscosity_cp": 1.0,
    "roughness_mm": 0.046,
}


def test_resolve_pipe_size_matches_standard_tables():
    r40 = resolve_pipe_size(100, "SCH40")
    assert r40.od_mm == 114.3
    assert r40.inner_diameter_mm == 102.26
    assert r40.schedule_label == "SCH40"
    assert r40.wall_source == "pipe_class"

    fallback = resolve_pipe_size(100, "SCH999")
    assert fallback.schedule_label == "STD"
    assert fallback.wall_source == "standard"
    assert fallback.inner_diameter_mm == 102.26

    explicit = resolve_pipe_size(100, "5.0")
    assert explicit.wall_source == "explicit_mm"
    assert explicit.inner_diameter_mm == 104.3


def test_allowed_dns_prefers_dn_series_range():
    assert allowed_dns_for_pipe_class({"min": 50, "max": 100}, {"15": "SCH40"}) == [
        50, 65, 80, 100,
    ]
    assert allowed_dns_for_pipe_class(None, {"50": "SCH40", "100": "SCH40"}) == [50, 100]
    assert len(allowed_dns_for_pipe_class(None, None)) == 32


def test_size_by_velocity_uses_actual_inner_diameter():
    flow = derive_flow_conditions({**_BASE, "target_velocity_m_s": 2.0})
    outcome = size_by_velocity(flow, 2.0, allowed_dns_for_pipe_class(None, None))
    # 所需 D=79.79mm；DN80 STD 内径 77.92 不够 → DN100 (102.26)
    assert outcome.required_diameter_mm == pytest.approx(79.788, rel=1e-3)
    assert outcome.recommended_dn == 100
    assert outcome.candidate.inner_diameter_mm == 102.26
    assert outcome.candidate.velocity_m_s == pytest.approx(
        0.01 / (3.141592653589793 * 0.10226**2 / 4), rel=1e-4
    )


def test_size_by_dp_picks_first_satisfying_dn():
    flow = derive_flow_conditions({**_BASE, "allowable_dp_per_100m_kpa": 30.0})
    outcome = size_by_dp(
        flow, 30.0, allowed_dns_for_pipe_class({"min": 15, "max": 300}, None)
    )
    assert outcome.recommended_dn == 100
    assert outcome.candidate.dp_per_100m_kpa <= 30.0
    assert outcome.allowable_dp_per_100m_kpa == 30.0


def test_size_by_dp_raises_when_no_dn_satisfies():
    flow = derive_flow_conditions({**_BASE, "allowable_dp_per_100m_kpa": 0.001})
    with pytest.raises(PipeSizingConvergenceError):
        size_by_dp(flow, 0.001, [15, 20, 25])


def test_invalid_inputs_raise_input_error():
    flow = derive_flow_conditions({**_BASE, "density_kg_m3": 0.0})
    with pytest.raises(PipeSizingInputError):
        size_by_velocity(flow, 2.0, [100])
    with pytest.raises(PipeSizingInputError):
        size_pipe({**_BASE, "target_velocity_m_s": 0.0}, "velocity")


def test_size_pipe_honours_class_dn_range():
    outcome = size_pipe(
        {**_BASE, "target_velocity_m_s": 2.0},
        "velocity",
        pipe_class=type(
            "PC",
            (),
            {
                "dn_series_json": {"min": 125, "max": 150},
                "sch_series_json": {"125": "SCH40", "150": "SCH40"},
            },
        )(),
    )
    assert outcome.recommended_dn == 125
