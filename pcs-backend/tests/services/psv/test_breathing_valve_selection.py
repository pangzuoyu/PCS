"""批 A 服务层：024 normal/thermal 通风量 → 呼吸阀选型组合入口。"""
from __future__ import annotations

import pytest

from app.services.psv.api2000_normal_venting_service import (
    Api2000NormalVentingInput,
    Api2000NormalVentingInputError,
    calc_api2000_normal_venting,
)
from app.services.psv.breathing_valve_service import (
    BreathingValveInput,
    PsvBreathingValveInputError,
    calc_breathing_valve_api2000,
    calc_breathing_valve_from_normal_venting,
)

# 024 锚点（参考测试 reference_c20_api2000.json）
_ANCHOR = Api2000NormalVentingInput(
    tank_capacity_m3=1000.0,
    max_liquid_outflow_m3_h=500.0,
    max_liquid_inflow_m3_h=500.0,
    flash_point_above_37p8_c=True,
)
_P_DESIGN = 10000.0


def test_selection_venting_matches_direct_call() -> None:
    """组合入口的 venting 对象与直接调用逐字段相同。"""
    direct = calc_api2000_normal_venting(_ANCHOR)
    result = calc_breathing_valve_from_normal_venting(_ANCHOR, _P_DESIGN)
    assert result.venting == direct
    assert result.venting.total_normal_inbreathing_m3_h == pytest.approx(639.0, rel=1e-9)
    assert result.venting.total_normal_outbreathing_m3_h == pytest.approx(606.0, rel=1e-9)


def test_selection_valve_matches_direct_call_no_double_factor() -> None:
    """选型等价于直接调用（thermal_breathing_factor=1.0，无双重放大）。"""
    result = calc_breathing_valve_from_normal_venting(_ANCHOR, _P_DESIGN)
    # 639 in / 606 out → 3" (600/850) 不够 → 4" (1100/1500)
    assert result.valve.recommended_size_inches == "4"
    assert result.valve.inbreath_capacity_m3h == 1100.0
    assert result.valve.outbreath_capacity_m3h == 1500.0
    assert result.valve.pressure_setting_pa == pytest.approx(_P_DESIGN * 0.9)
    assert result.valve.vacuum_setting_pa == pytest.approx(_P_DESIGN * 0.05)
    assert result.valve.required_inbreath_m3h == pytest.approx(639.0, rel=1e-9)
    assert result.valve.required_outbreath_m3h == pytest.approx(606.0, rel=1e-9)
    assert result.valve.capacity_sufficient is True

    direct = calc_breathing_valve_api2000(
        BreathingValveInput(
            inbreath_flow_m3h=result.venting.total_normal_inbreathing_m3_h,
            outbreath_flow_m3h=result.venting.total_normal_outbreathing_m3_h,
            P_design_pa=_P_DESIGN,
            thermal_breathing_factor=1.0,
        )
    )
    assert result.valve == direct


def test_selection_over_capacity_falls_back_to_12_inch() -> None:
    """需求超 12\" 能力（10000/13500）→ 选 12\" 且 capacity_sufficient=False。"""
    result = calc_breathing_valve_from_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=1000.0,
            max_liquid_outflow_m3_h=14000.0,
            max_liquid_inflow_m3_h=0.0,
        ),
        10000.0,
    )
    assert result.venting.total_normal_inbreathing_m3_h == pytest.approx(
        0.94 * 14000.0 + 169.0, rel=1e-9
    )
    assert result.valve.recommended_size_inches == "12"
    assert result.valve.inbreath_capacity_m3h == 10000.0
    assert result.valve.outbreath_capacity_m3h == 13500.0
    assert result.valve.capacity_sufficient is False


def test_selection_invalid_design_pressure_raises() -> None:
    with pytest.raises(PsvBreathingValveInputError):
        calc_breathing_valve_from_normal_venting(_ANCHOR, 0.0)


def test_selection_zero_totals_raise() -> None:
    """thermal selected = 0 且进出料 = 0 → 需求为 0 → 422。"""
    zero = Api2000NormalVentingInput(
        tank_capacity_m3=1000.0,
        max_liquid_outflow_m3_h=0.0,
        max_liquid_inflow_m3_h=0.0,
        thermal_inbreathing_selected_m3_h=0.0,
        thermal_outbreathing_selected_m3_h=0.0,
    )
    with pytest.raises(PsvBreathingValveInputError):
        calc_breathing_valve_from_normal_venting(zero, _P_DESIGN)


def test_selection_propagates_venting_validation_error() -> None:
    bad = Api2000NormalVentingInput(-1.0, 0.0, 0.0)
    with pytest.raises(Api2000NormalVentingInputError):
        calc_breathing_valve_from_normal_venting(bad, _P_DESIGN)
