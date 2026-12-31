"""HEAT 换热器工艺计算 service 单元测试（ht 1.2.0 经 chedl_wrapper）。"""
from __future__ import annotations

import math

import pytest

from app.services.heat.heat_calc_service import (
    HeatAirCoolerGeometryInput,
    HeatCalcError,
    HeatCalcInput,
    HeatGeometryInput,
    HeatSideInput,
    calc_heat_exchanger,
)

_WATER_HOT = HeatSideInput(
    mass_flow_kg_s=2.0,
    cp_j_kg_k=4180.0,
    rho_kg_m3=990.0,
    mu_pa_s=0.0007,
    k_w_m_k=0.62,
    fouling_m2_k_w=0.0001,
)
_WATER_COLD = HeatSideInput(
    mass_flow_kg_s=3.0,
    cp_j_kg_k=4180.0,
    rho_kg_m3=1000.0,
    mu_pa_s=0.001,
    k_w_m_k=0.60,
    fouling_m2_k_w=0.0002,
)
_GEOMETRY = HeatGeometryInput(
    tube_od_m=0.019,
    tube_thickness_m=0.002,
    tube_length_m=3.0,
    tube_count=100,
    pitch_m=0.025,
    shell_id_m=0.5,
    baffle_spacing_m=0.3,
    tube_passes=2,
    layout_angle_deg=30,
    tube_side="hot",
)


def _lmtd_input(**overrides) -> HeatCalcInput:
    base = dict(
        method="LMTD",
        hot=_WATER_HOT,
        cold=_WATER_COLD,
        hot_inlet_c=90.0,
        cold_inlet_c=20.0,
        hot_outlet_c=60.0,
        cold_outlet_c=40.0,
        arrangement="counterflow",
    )
    base.update(overrides)
    return HeatCalcInput(**base)


# ---------------------------------------------------------------------------
# LMTD / 热平衡
# ---------------------------------------------------------------------------


def test_lmtd_counterflow_core_values():
    r = calc_heat_exchanger(_lmtd_input())
    q_expected = 2.0 * 4180.0 * (90.0 - 60.0)
    lmtd_expected = ((90.0 - 40.0) - (60.0 - 20.0)) / math.log(
        (90.0 - 40.0) / (60.0 - 20.0)
    )
    assert r.duty_w == pytest.approx(q_expected)
    assert r.q_hot_w == pytest.approx(q_expected)
    assert r.q_cold_w == pytest.approx(q_expected)
    assert r.energy_balance_error_percent == pytest.approx(0.0, abs=1e-9)
    assert r.lmtd_k == pytest.approx(lmtd_expected, rel=1e-6)
    assert r.ft_correction == pytest.approx(1.0)
    assert r.mtd_k == pytest.approx(lmtd_expected, rel=1e-6)
    assert r.ua_required_w_k == pytest.approx(q_expected / lmtd_expected, rel=1e-6)
    assert r.effectiveness == pytest.approx(q_expected / (2.0 * 4180.0 * 70.0))
    assert r.ntu > 0.0
    # 未给几何 → 几何字段为空并带 warning
    assert r.u_service_w_m2_k is None
    assert r.area_available_m2 is None
    assert any("未提供几何参数" in w for w in r.warnings)


def test_lmtd_parallel_uses_parallel_end_temperatures():
    r = calc_heat_exchanger(_lmtd_input(arrangement="parallel"))
    lmtd_expected = ((90.0 - 20.0) - (60.0 - 40.0)) / math.log(70.0 / 20.0)
    assert r.lmtd_k == pytest.approx(lmtd_expected, rel=1e-6)
    assert r.ft_correction == pytest.approx(1.0)


def test_lmtd_shell_and_tube_ft_reduces_mtd_and_shell_count_helps():
    r1 = calc_heat_exchanger(
        _lmtd_input(arrangement="shell_and_tube", shell_count=1)
    )
    r2 = calc_heat_exchanger(
        _lmtd_input(arrangement="shell_and_tube", shell_count=2)
    )
    assert 0.0 < r1.ft_correction < 1.0
    assert 0.0 < r2.ft_correction < 1.0
    assert r1.mtd_k == pytest.approx(r1.lmtd_k * r1.ft_correction)
    assert r2.ft_correction >= r1.ft_correction
    assert r1.ua_required_w_k > r1.duty_w / r1.lmtd_k


def test_lmtd_energy_balance_warning():
    r = calc_heat_exchanger(_lmtd_input(cold_outlet_c=35.0))
    assert r.energy_balance_error_percent > 5.0
    assert any("热负荷偏差" in w for w in r.warnings)
    assert r.duty_w == pytest.approx((r.q_hot_w + r.q_cold_w) / 2.0)


def test_lmtd_invalid_temperature_direction_422():
    with pytest.raises(HeatCalcError) as exc:
        calc_heat_exchanger(_lmtd_input(hot_inlet_c=50.0, hot_outlet_c=60.0))
    assert exc.value.code == "HEAT_INPUT_ERROR"
    assert exc.value.status == 422


def test_lmtd_missing_outlets_rejected():
    with pytest.raises(HeatCalcError):
        calc_heat_exchanger(_lmtd_input(hot_outlet_c=None, cold_outlet_c=None))


# ---------------------------------------------------------------------------
# ε-NTU
# ---------------------------------------------------------------------------


def test_epsilon_ntu_counterflow_matches_analytical_formula():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="EPSILON_NTU",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            ua_w_k=5000.0,
            arrangement="counterflow",
        )
    )
    c_min = 2.0 * 4180.0
    c_max = 3.0 * 4180.0
    cr = c_min / c_max
    ntu = 5000.0 / c_min
    eff_expected = (1.0 - math.exp(-ntu * (1.0 - cr))) / (
        1.0 - cr * math.exp(-ntu * (1.0 - cr))
    )
    q_expected = eff_expected * c_min * (90.0 - 20.0)
    assert r.ntu == pytest.approx(ntu)
    assert r.effectiveness == pytest.approx(eff_expected, rel=1e-6)
    assert r.duty_w == pytest.approx(q_expected, rel=1e-6)
    assert r.hot_outlet_c == pytest.approx(90.0 - q_expected / c_min, rel=1e-6)
    assert r.cold_outlet_c == pytest.approx(
        20.0 + q_expected / c_max, rel=1e-6
    )
    assert r.lmtd_k > 0.0
    assert r.arrangement == "counterflow"


def test_epsilon_ntu_parallel_less_effective_than_counterflow():
    kw = dict(
        method="EPSILON_NTU",
        hot=_WATER_HOT,
        cold=_WATER_COLD,
        hot_inlet_c=90.0,
        cold_inlet_c=20.0,
        ua_w_k=5000.0,
    )
    cf = calc_heat_exchanger(HeatCalcInput(**kw, arrangement="counterflow"))
    pf = calc_heat_exchanger(HeatCalcInput(**kw, arrangement="parallel"))
    assert pf.effectiveness < cf.effectiveness
    assert pf.duty_w < cf.duty_w
    assert pf.hot_outlet_c > pf.cold_outlet_c


def test_epsilon_ntu_requires_ua_or_geometry_and_rejects_outlets():
    with pytest.raises(HeatCalcError):
        calc_heat_exchanger(
            HeatCalcInput(
                method="EPSILON_NTU",
                hot=_WATER_HOT,
                cold=_WATER_COLD,
                hot_inlet_c=90.0,
                cold_inlet_c=20.0,
            )
        )
    with pytest.raises(HeatCalcError):
        calc_heat_exchanger(
            HeatCalcInput(
                method="EPSILON_NTU",
                hot=_WATER_HOT,
                cold=_WATER_COLD,
                hot_inlet_c=90.0,
                cold_inlet_c=20.0,
                hot_outlet_c=60.0,
                cold_outlet_c=40.0,
                ua_w_k=5000.0,
            )
        )


# ---------------------------------------------------------------------------
# 几何传热 / 压降 / 面积 / 管数
# ---------------------------------------------------------------------------


def test_rating_geometry_heat_transfer_pressure_drop_and_checks():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="RATING",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            hot_outlet_c=60.0,
            cold_outlet_c=40.0,
            arrangement="shell_and_tube",
            geometry=_GEOMETRY,
        )
    )
    # 几何派生量
    do = _GEOMETRY.tube_od_m
    di = do - 2.0 * _GEOMETRY.tube_thickness_m
    assert r.tube_inner_diameter_m == pytest.approx(di)
    assert r.area_available_m2 == pytest.approx(
        _GEOMETRY.tube_count * math.pi * do * _GEOMETRY.tube_length_m
    )
    assert r.tube_flow_area_m2 == pytest.approx(
        _GEOMETRY.tube_count * math.pi / 4.0 * di * di
    )
    # 传热系数与热阻一致性
    assert r.h_tube_w_m2_k > 0 and r.h_shell_w_m2_k > 0
    assert r.h_tube_outer_w_m2_k == pytest.approx(
        r.h_tube_w_m2_k * di / do
    )
    r_clean_expected = (
        1.0 / r.h_tube_outer_w_m2_k
        + r.wall_resistance_m2_k_w
        + 1.0 / r.h_shell_w_m2_k
    )
    assert r.clean_resistance_m2_k_w == pytest.approx(r_clean_expected)
    assert r.u_clean_w_m2_k == pytest.approx(1.0 / r_clean_expected)
    assert r.u_service_w_m2_k < r.u_clean_w_m2_k
    assert r.service_resistance_m2_k_w > r.clean_resistance_m2_k_w
    # 面积校核
    assert r.area_required_m2 == pytest.approx(
        r.ua_required_w_k / r.u_service_w_m2_k
    )
    assert r.u_required_w_m2_k == pytest.approx(
        r.ua_required_w_k / r.area_available_m2
    )
    assert r.area_check_passed is True
    assert r.area_margin_percent > 0
    # 压降/流速/雷诺数/Nu
    assert r.tube_velocity_m_s > 0
    assert r.shell_velocity_m_s > 0
    assert r.reynolds_tube > 0 and r.reynolds_shell > 0
    assert r.nusselt_tube > 0 and r.nusselt_shell > 0
    assert r.tube_friction_pressure_drop_pa > 0
    assert r.tube_minor_pressure_drop_pa > 0
    assert r.tube_pressure_drop_pa == pytest.approx(
        r.tube_friction_pressure_drop_pa + r.tube_minor_pressure_drop_pa
    )
    assert r.shell_pressure_drop_pa > 0
    # 管数校核
    assert r.tube_count == _GEOMETRY.tube_count
    assert r.tube_count_max is not None
    assert r.tube_count_max >= _GEOMETRY.tube_count
    assert r.tube_count_check_passed is True
    assert r.baffle_count == math.floor(3.0 / 0.3) - 1


def test_rating_small_geometry_fails_area_check_with_warning():
    small = HeatGeometryInput(
        tube_od_m=0.019,
        tube_thickness_m=0.002,
        tube_length_m=0.5,
        tube_count=20,
        pitch_m=0.025,
        shell_id_m=0.3,
        baffle_spacing_m=0.2,
        tube_passes=1,
    )
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="LMTD",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            hot_outlet_c=60.0,
            cold_outlet_c=40.0,
            arrangement="shell_and_tube",
            geometry=small,
        )
    )
    assert r.area_check_passed is False
    assert r.area_margin_percent < 0
    assert any("面积不足" in w for w in r.warnings)


def test_geometry_tube_count_over_limit_fails_check_with_warning():
    crowded = HeatGeometryInput(
        tube_od_m=0.019,
        tube_thickness_m=0.002,
        tube_length_m=3.0,
        tube_count=1000,
        pitch_m=0.025,
        shell_id_m=0.5,
        baffle_spacing_m=0.3,
        tube_passes=2,
    )
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="RATING",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            hot_outlet_c=60.0,
            cold_outlet_c=40.0,
            arrangement="shell_and_tube",
            geometry=crowded,
        )
    )
    assert r.tube_count == 1000
    assert r.tube_count_max is not None and r.tube_count_max < 1000
    assert r.tube_count_check_passed is False
    assert any("管数超限" in w for w in r.warnings)


def test_geometry_requires_thermal_properties():
    hot_no_rho = HeatSideInput(mass_flow_kg_s=2.0, cp_j_kg_k=4180.0)
    with pytest.raises(HeatCalcError) as exc:
        calc_heat_exchanger(
            HeatCalcInput(
                method="RATING",
                hot=hot_no_rho,
                cold=_WATER_COLD,
                hot_inlet_c=90.0,
                cold_inlet_c=20.0,
                hot_outlet_c=60.0,
                cold_outlet_c=40.0,
                geometry=_GEOMETRY,
            )
        )
    assert exc.value.code == "HEAT_INPUT_ERROR"


def test_epsilon_ntu_with_geometry_uses_service_u_times_area():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="EPSILON_NTU",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            arrangement="shell_and_tube",
            geometry=_GEOMETRY,
        )
    )
    assert r.ua_available_w_k == pytest.approx(
        r.u_service_w_m2_k * r.area_available_m2
    )
    assert r.ntu == pytest.approx(r.ua_available_w_k / r.c_min_w_k)
    assert r.tube_count_check_passed is True
    assert r.area_check_passed is None
    assert r.area_required_m2 is None


def test_epsilon_ntu_explicit_ua_overrides_geometry_with_warning():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="EPSILON_NTU",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            ua_w_k=4321.0,
            geometry=_GEOMETRY,
        )
    )
    assert r.ua_available_w_k == pytest.approx(4321.0)
    assert any("显式 ua_w_k" in w for w in r.warnings)


def test_rating_requires_geometry():
    with pytest.raises(HeatCalcError):
        calc_heat_exchanger(
            HeatCalcInput(
                method="RATING",
                hot=_WATER_HOT,
                cold=_WATER_COLD,
                hot_inlet_c=90.0,
                cold_inlet_c=20.0,
                hot_outlet_c=60.0,
                cold_outlet_c=40.0,
            )
        )


def test_rating_prediction_without_outlets_uses_geometry_ua():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="RATING",
            hot=_WATER_HOT,
            cold=_WATER_COLD,
            hot_inlet_c=90.0,
            cold_inlet_c=20.0,
            arrangement="shell_and_tube",
            geometry=_GEOMETRY,
        )
    )
    assert r.duty_w > 0
    assert r.ua_available_w_k == pytest.approx(
        r.u_service_w_m2_k * r.area_available_m2
    )
    assert r.area_required_m2 is None


# ---------------------------------------------------------------------------
# 空冷器
# ---------------------------------------------------------------------------

_AIR = HeatSideInput(
    mass_flow_kg_s=10.0,
    cp_j_kg_k=1005.0,
    rho_kg_m3=1.0,
    mu_pa_s=1.8e-5,
    k_w_m_k=0.026,
)
_PROCESS = HeatSideInput(
    mass_flow_kg_s=4.0,
    cp_j_kg_k=2200.0,
    rho_kg_m3=850.0,
    mu_pa_s=0.002,
    k_w_m_k=0.13,
    fouling_m2_k_w=0.0002,
)
_AIR_GEOMETRY = HeatAirCoolerGeometryInput(
    tube_od_m=0.0254,
    tube_thickness_m=0.002,
    tube_length_m=3.0,
    tube_rows=4,
    tubes_per_row=20,
    tube_passes=2,
    pitch_normal_m=0.0635,
    pitch_parallel_m=0.055,
    fin_height_m=0.0127,
    fin_thickness_m=0.0004,
    fin_density_per_m=1.0 / 0.0023,
)


def test_air_cooler_lmtd_with_geometry_checks():
    q_hot = 4.0 * 2200.0 * (120.0 - 100.0)
    tco = 25.0 + q_hot / (10.0 * 1005.0)
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="LMTD",
            arrangement="air_cooler",
            hot=_PROCESS,
            cold=_AIR,
            hot_inlet_c=120.0,
            hot_outlet_c=100.0,
            cold_inlet_c=25.0,
            cold_outlet_c=tco,
            air_cooler=_AIR_GEOMETRY,
        )
    )
    do = _AIR_GEOMETRY.tube_od_m
    di = do - 2.0 * _AIR_GEOMETRY.tube_thickness_m
    assert r.duty_w == pytest.approx(q_hot, rel=1e-6)
    assert 0.0 < r.ft_correction <= 1.0
    assert r.mtd_k == pytest.approx(r.lmtd_k * r.ft_correction)
    assert r.tube_count == 80
    assert r.area_available_m2 == pytest.approx(80 * math.pi * do * 3.0)
    assert r.tube_flow_area_m2 == pytest.approx(40 * math.pi / 4.0 * di * di)
    assert r.h_tube_w_m2_k > 0.0
    assert r.h_air_w_m2_k > 0.0
    assert r.h_tube_outer_w_m2_k == pytest.approx(r.h_tube_w_m2_k * di / do)
    assert r.air_side_area_m2 > r.area_available_m2
    assert r.air_min_flow_area_m2 > 0.0
    assert r.air_face_area_m2 > r.air_min_flow_area_m2
    assert r.air_area_increase_ratio > 1.0
    assert r.air_velocity_m_s > 0.0
    assert r.reynolds_air > 0.0 and r.prandtl_air > 0.0
    assert r.tube_pressure_drop_pa > 0.0
    assert r.air_pressure_drop_pa > 0.0
    assert r.area_check_passed is True
    assert r.u_service_w_m2_k < r.u_clean_w_m2_k
    assert r.tube_count_check_passed is None


def test_air_cooler_epsilon_ntu_predicts_outlets():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="EPSILON_NTU",
            arrangement="air_cooler",
            hot=_PROCESS,
            cold=_AIR,
            hot_inlet_c=120.0,
            cold_inlet_c=25.0,
            air_cooler=_AIR_GEOMETRY,
        )
    )
    assert r.duty_w > 0.0
    assert r.hot_outlet_c < 120.0
    assert r.cold_outlet_c > 25.0
    assert 0.0 < r.effectiveness < 1.0
    assert r.ntu == pytest.approx(
        r.ua_available_w_k / r.c_min_w_k
    )
    assert r.area_check_passed is None
    assert r.warnings == []


def test_air_cooler_rating_without_outlets_predicts():
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="RATING",
            arrangement="air_cooler",
            hot=_PROCESS,
            cold=_AIR,
            hot_inlet_c=120.0,
            cold_inlet_c=25.0,
            air_cooler=_AIR_GEOMETRY,
        )
    )
    assert r.hot_outlet_c == pytest.approx(92.4608283571816)
    assert r.cold_outlet_c == pytest.approx(49.113901537990245)
    assert r.area_check_passed is None


@pytest.mark.parametrize(
    "correlation",
    ["esdu_high_fin", "esdu_low_fin", "briggs_young", "ganguli_vdi"],
)
def test_air_cooler_air_side_correlations(correlation):
    g = HeatAirCoolerGeometryInput(
        **{**_AIR_GEOMETRY.__dict__, "air_side_correlation": correlation}
    )
    r = calc_heat_exchanger(
        HeatCalcInput(
            method="RATING",
            arrangement="air_cooler",
            hot=_PROCESS,
            cold=_AIR,
            hot_inlet_c=120.0,
            cold_inlet_c=25.0,
            air_cooler=g,
        )
    )
    assert r.h_air_w_m2_k > 0.0
    assert r.air_pressure_drop_pa > 0.0
    assert r.u_service_w_m2_k > 0.0


def test_air_cooler_input_validation_errors():
    base = dict(
        method="LMTD",
        hot=_PROCESS,
        cold=_AIR,
        hot_inlet_c=120.0,
        hot_outlet_c=100.0,
        cold_inlet_c=25.0,
        cold_outlet_c=42.5,
    )
    with pytest.raises(HeatCalcError, match="air_cooler"):
        calc_heat_exchanger(HeatCalcInput(**base, arrangement="air_cooler"))
    with pytest.raises(HeatCalcError, match="不能同时提供"):
        calc_heat_exchanger(
            HeatCalcInput(
                **base,
                arrangement="air_cooler",
                geometry=_GEOMETRY,
                air_cooler=_AIR_GEOMETRY,
            )
        )
    with pytest.raises(HeatCalcError, match="仅用于"):
        calc_heat_exchanger(
            HeatCalcInput(**base, arrangement="counterflow", air_cooler=_AIR_GEOMETRY)
        )
    bad = HeatAirCoolerGeometryInput(
        **{**_AIR_GEOMETRY.__dict__, "fin_density_per_m": 5000.0}
    )
    with pytest.raises(HeatCalcError, match="翅片间距"):
        calc_heat_exchanger(
            HeatCalcInput(**base, arrangement="air_cooler", air_cooler=bad)
        )


def test_air_cooler_unsupported_rows_passes_for_epsilon_ntu():
    bad = HeatAirCoolerGeometryInput(**{**_AIR_GEOMETRY.__dict__, "tube_passes": 3})
    with pytest.raises(HeatCalcError, match="ε-NTU"):
        calc_heat_exchanger(
            HeatCalcInput(
                method="EPSILON_NTU",
                arrangement="air_cooler",
                hot=_PROCESS,
                cold=_AIR,
                hot_inlet_c=120.0,
                cold_inlet_c=25.0,
                air_cooler=bad,
            )
        )
