"""批 A 服务层：024 润湿面积 → API 2000 紧急泄放组合入口。"""
from __future__ import annotations

import pytest

from app.services.psv.api2000_emergency_service import (
    Api2000InputError,
    Api2000ReliefInput,
    calc_api2000_emergency_with_wetted_area,
    calc_api2000_relief_capacity,
)
from app.services.psv.api2000_normal_venting_service import (
    Api2000WettedAreaInput,
    calc_api2000_wetted_area,
)

_AREA = Api2000WettedAreaInput(
    tank_type="HORIZONTAL",
    diameter_mm=15000.0,
    shell_length_mm=25000.0,
    elevation_mm=5000.0,
    head_type="FLAT",
    base_exposed_pct=0.0,
)


def _relief_input(wetted_area_m2: float = 0.0) -> Api2000ReliefInput:
    return Api2000ReliefInput(
        tank_volume_m3=1000.0,
        wetted_area_m2=wetted_area_m2,
        design_pressure_kpa=10.0,
        vacuum_pressure_kpa=0.0,
        fire_heat_input_w=None,
        environment_factor=1.0,
        scenario="FIRE",
        imperial_units=False,
        latent_heat_kj_kg=334.9,
        relieving_temp_c=15.6,
        molecular_weight_g_mol=86.17,
    )


def test_with_area_uses_024_wetted_area_anchor() -> None:
    result = calc_api2000_emergency_with_wetted_area(_AREA, _relief_input())
    assert result.wetted_area.wetted_area_m2 == pytest.approx(1148.6448139687682, rel=1e-9)
    assert result.relief.required_relief_rate_w == pytest.approx(13955828.84, rel=1e-6)
    assert result.relief.scenario_used == "FIRE"
    assert "024" in result.relief.formula_ref["wetted_area_source"] or (
        "wetted_area" in result.relief.formula_ref["wetted_area_source"]
    )


def test_with_area_relief_matches_direct_call() -> None:
    """组合入口的 relief 与手填 024 面积直接调用逐字段相同。"""
    area = calc_api2000_wetted_area(_AREA)
    direct = calc_api2000_relief_capacity(_relief_input(area.wetted_area_m2))
    result = calc_api2000_emergency_with_wetted_area(_AREA, _relief_input())
    assert result.relief == direct
    assert result.wetted_area == area


def test_with_area_rejects_vessel_geometry() -> None:
    """relief_input.vessel_geometry 与 024 润湿面积互斥 → Api2000InputError。"""
    bad = Api2000ReliefInput(
        tank_volume_m3=1000.0,
        wetted_area_m2=0.0,
        design_pressure_kpa=10.0,
        vacuum_pressure_kpa=0.0,
        fire_heat_input_w=None,
        vessel_geometry=_AREA,
    )
    with pytest.raises(Api2000InputError):
        calc_api2000_emergency_with_wetted_area(_AREA, bad)
