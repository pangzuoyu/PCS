"""泵排出口系统计算单测：DN 选型 / 调节阀压降派生 / 净扬程。"""
from __future__ import annotations

import pytest

from app.services.pipe.pressure_drop_service import Fitting
from app.services.pump.pump_system_service import (
    CONTROL_VALVE_PRESSURE_SHARE,
    PumpSystemInput,
    PumpSystemInputError,
    calc_pump_system,
)


def _input(**overrides: object) -> PumpSystemInput:
    base = PumpSystemInput(
        flow_m3_s=120.0 / 3600.0,
        density_kg_m3=1000.0,
        viscosity_pa_s=1.0e-3,
        suction_vessel_pressure_mpa=0.1,
        discharge_vessel_pressure_mpa=1.0,
        suction_liquid_level_m=2.0,
        discharge_liquid_level_m=15.6,
        pump_centre_elevation_m=0.6,
        suction_pipe_dn_mm=100.0,
        suction_pipe_length_m=10.0,
        suction_fittings=[
            Fitting(type="elbow_90", quantity=2),
            Fitting(type="valve_gate", quantity=1),
        ],
        discharge_pipe_length_m=20.0,
        discharge_fittings=[
            Fitting(type="elbow_90", quantity=3),
            Fitting(type="valve_check", quantity=1),
            Fitting(type="valve_gate", quantity=1),
        ],
        design_margin_head_pct=10.0,
    )
    return PumpSystemInput(**{**base.__dict__, **overrides})


def test_discharge_dn_sized_by_velocity() -> None:
    result = calc_pump_system(_input())
    assert result.discharge_dn == 125
    assert result.discharge_inner_diameter_mm >= result.discharge_required_diameter_mm
    assert result.discharge_velocity_m_s <= result.target_velocity_m_s


def test_control_valve_dp_derived_not_input() -> None:
    result = calc_pump_system(_input(discharge_equipment_items_dp_kpa={"control_valve": 9999.0}))
    # control_valve 分项被忽略；阀压降由非阀动态压降按阀权度派生
    assert result.discharge_non_valve_dp_kpa == pytest.approx(
        result.discharge_line_dp_kpa
        + result.discharge_equipment_dp_kpa
        + result.discharge_flow_element_dp_kpa
    )
    assert result.control_valve_pressure_share == CONTROL_VALVE_PRESSURE_SHARE
    assert result.control_valve_dp_kpa == pytest.approx(
        result.discharge_non_valve_dp_kpa
        * CONTROL_VALVE_PRESSURE_SHARE
        / (1.0 - CONTROL_VALVE_PRESSURE_SHARE)
    )
    # S = 1/3 时阀压降 = 0.5 × 其他动态压降（不是 70%）
    assert result.control_valve_dp_kpa == pytest.approx(
        0.5 * result.discharge_non_valve_dp_kpa
    )


def test_net_head_and_design_head() -> None:
    result = calc_pump_system(_input())
    expected_net = (
        (result.discharge_pressure_kpa - result.suction_pressure_kpa)
        * 1000.0
        / (1000.0 * 9.80665)
    )
    assert result.net_head_m == pytest.approx(expected_net)
    assert result.design_head_m == pytest.approx(result.net_head_m * 1.10)
    assert result.discharge_static_head_m == pytest.approx(15.0)
    assert result.suction_static_head_m == pytest.approx(1.4)


def test_invalid_flow_rejected() -> None:
    with pytest.raises(PumpSystemInputError):
        calc_pump_system(_input(flow_m3_s=0.0))
