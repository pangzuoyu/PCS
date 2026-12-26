"""PSV 进出口管线压降校核单元测试（复用压力管道计算服务）。"""
from __future__ import annotations

import pytest

from app.services.psv.line_pressure_drop import (
    PsvLinePressureDropParams,
    calc_psv_line_pressure_drop,
)


def _base_kwargs(**overrides):
    kwargs = dict(
        inlet_size="2 inch",
        outlet_size="3 inch",
        medium="GAS",
        relief_mass_flow_kgs=0.5,
        relief_volume_flow_m3s=0.05,
        set_pressure_pa=500_000.0,
        overpressure_pct=0.10,
        back_pressure_pct=0.0,
        superimposed_pressure_pa=0.0,
        valve_type="SPRING_LOADED",
        stream_props={
            "temp": 60.0,
            "molecular_weight": 30.0,
            "vapor_density": 12.0,
            "vapor_viscosity": 1.2e-5,
        },
    )
    kwargs.update(overrides)
    return kwargs


def test_line_pressure_drop_gas_small_flow_passes():
    res = calc_psv_line_pressure_drop(**_base_kwargs())
    assert res["source"] == "PIPE_PRESSURE_DROP_SERVICE"
    assert res["fluid_phase"] == "GAS"
    assert res["inlet"]["size"] == "2 inch"
    assert res["outlet"]["size"] == "3 inch"
    assert res["inlet"]["dp_total_pa"] > 0
    assert res["outlet"]["dp_total_pa"] > 0
    assert res["check_result"] == "PASS"
    assert res["warnings"] == []


def test_line_pressure_drop_large_flow_fails_with_warning():
    res = calc_psv_line_pressure_drop(
        **_base_kwargs(
            relief_volume_flow_m3s=0.1,
            line_params=PsvLinePressureDropParams(
                inlet_length_m=50.0, outlet_length_m=50.0
            ),
            stream_props={
                "temp": 60.0,
                "molecular_weight": 30.0,
                "vapor_density": 50.0,
                "vapor_viscosity": 1e-5,
            },
        )
    )
    assert res["check_result"] == "FAIL"
    assert res["inlet"]["check_result"] == "FAIL"
    assert any("超过限值" in w for w in res["warnings"])


def test_line_pressure_drop_liquid_fast_path():
    res = calc_psv_line_pressure_drop(
        **_base_kwargs(
            medium="LIQUID",
            relief_volume_flow_m3s=0.01,
            stream_props={
                "liquid_density": 850.0,
                "liquid_viscosity_dynamic": 2e-3,
            },
        )
    )
    assert res["fluid_phase"] == "LIQUID"
    assert res["inlet"]["reynolds"] > 0
    assert res["check_result"] in ("PASS", "FAIL")


def test_line_pressure_drop_two_phase_warns():
    res = calc_psv_line_pressure_drop(
        **_base_kwargs(medium="TWO_PHASE", relief_volume_flow_m3s=0.02)
    )
    assert res["fluid_phase"] == "TWO_PHASE"
    assert res["check_result"] == "WARNING"
    assert res["inlet"]["need_two_phase"] is True
    assert any("两相" in w for w in res["warnings"])
