"""WS-CA-PR-002 / 004 / 012 / 026 / 033 样表精确计算回归测试。"""
from __future__ import annotations

import pytest

from app.services.exceptions import PcsError
from app.services.flare.dispersion_service import (
    ExactDispersionInput,
    calc_exact_dispersion,
)
from app.services.flare.header_exact import HeaderExactInput, calc_header_exact
from app.services.flare.kod_exact import KodExactInput, calc_kod_exact
from app.services.flare.noise_service import (
    ExactFlareNoiseInput,
    calc_exact_flare_noise,
)
from app.services.flare.stack_radiation import (
    FlareStackExactInput,
    FlareTipExactInput,
    RadiationCaseInput,
    calc_flare_stack_exact,
    calc_flare_tip_exact,
)


def test_header_exact_matches_sample_ws_ca_pr_002() -> None:
    r = calc_header_exact(
        HeaderExactInput(
            pipe_inner_diameter_mm=200,
            pipe_roughness_mm=0.0457,
            pipe_length_m=600,
            std_gas_flow_sm3_d=4_210_000,
            pressure_kpa_abs=5570,
            mw_kg_kmol=17.95,
            gas_temperature_c=57.9,
            gas_viscosity_cp=0.014,
            specific_heat_ratio=1.23,
            pressure_mode="subtract_from_inlet",
        )
    )
    assert r.pressure_drop_kpa == pytest.approx(790.480408, abs=1e-3)
    assert r.outlet_pressure_kpa_abs == pytest.approx(4779.519592, abs=1e-3)
    assert r.inlet_density_kg_m3 == pytest.approx(39.9335, abs=1e-4)
    assert r.reynolds_number == pytest.approx(16_793_118.7, abs=1.0)
    assert r.friction_factor == pytest.approx(0.0141884, abs=1e-6)
    assert r.sonic_velocity_m_s == pytest.approx(434.4536, abs=1e-3)
    assert r.actual_velocity_inlet_m_s == pytest.approx(29.4369, abs=1e-3)
    assert len(r.sections) == 9
    assert all(s.length_m == pytest.approx(600 / 9, abs=1e-9) for s in r.sections)


def test_header_exact_matches_sample_ws_ca_pr_002_english() -> None:
    """WS-CA-PR-002 CompFlo-English 样例（4 in / 800 ft / 2 MMscfd / 121 psia）。

    XLS J31/J32/J33/J34 与明细行 48 自洽（单段 800 ft）；样表 SI 页 C33/C34
    汇总与 9 段明细不一致的问题不在本测试范围（样本只读，不改源文件）。
    """
    r = calc_header_exact(
        HeaderExactInput(
            pipe_inner_diameter_mm=4 * 25.4,
            pipe_roughness_mm=0.0018 * 25.4,
            pipe_length_m=800 * 0.3048,
            std_gas_flow_sm3_d=2e6 / 35.3147,
            pressure_kpa_abs=121 / 0.145038,
            mw_kg_kmol=22.77,
            gas_temperature_c=(100 - 32) * 5 / 9,
            gas_viscosity_cp=0.012,
            specific_heat_ratio=1.217,
        )
    )
    # 对齐 XLS English 页缓存值（英制→SI→英制换算回读）
    assert r.reynolds_number == pytest.approx(658_120.4592659216, rel=1e-12)
    assert r.friction_factor == pytest.approx(0.01721980028688586, rel=1e-12)
    assert r.pressure_drop_kpa * 0.145038 == pytest.approx(2.383270464319054, rel=1e-12)
    assert r.outlet_pressure_kpa_abs * 0.145038 == pytest.approx(
        118.61672953568095, rel=1e-12
    )
    assert r.inlet_compressibility == pytest.approx(0.966838233694882, rel=1e-12)
    assert r.outlet_compressibility == pytest.approx(0.9674984640197817, rel=1e-12)
    assert r.inlet_density_kg_m3 * 0.062428 == pytest.approx(
        0.47445833428573236, rel=1e-6
    )
    assert r.outlet_density_kg_m3 * 0.062428 == pytest.approx(
        0.4647957916248344, rel=1e-6
    )
    assert r.sonic_velocity_m_s / 0.3048 == pytest.approx(1220.0079209517, rel=1e-9)
    assert r.actual_velocity_inlet_m_s / 0.3048 == pytest.approx(
        33.55513969861228, rel=1e-9
    )
    assert len(r.sections) == 1
    assert r.sections[0].length_m / 0.3048 == pytest.approx(800.0, rel=1e-12)


def test_header_exact_rejects_invalid_input() -> None:
    with pytest.raises(PcsError):
        calc_header_exact(
            HeaderExactInput(
                pipe_inner_diameter_mm=0,
                pipe_roughness_mm=0.0457,
                pipe_length_m=600,
                std_gas_flow_sm3_d=4_210_000,
                pressure_kpa_abs=5570,
                mw_kg_kmol=17.95,
                gas_temperature_c=57.9,
                gas_viscosity_cp=0.014,
                specific_heat_ratio=1.23,
            )
        )


def test_flare_tip_exact_matches_sample_ws_ca_pr_004() -> None:
    r = calc_flare_tip_exact(
        FlareTipExactInput(
            flow_sm3_h=232651.065721061,
            mw_kg_kmol=46.1,
            flowing_temp_c=150,
            air_temp_c=16,
            lel_vol_pct=2.1,
            specific_heat_ratio=1.1,
            tip_pressure_kpa_abs=108,
            wind_speed_kmh=32.2,
            mach=0.5,
        )
    )
    assert r.tip_diameter_m == pytest.approx(0.884537, abs=1e-6)
    assert r.sonic_velocity_m_s == pytest.approx(289.7416, abs=1e-3)
    assert r.jet_velocity_m_s == pytest.approx(144.8708, abs=1e-3)
    assert r.lel_concentration_factor == pytest.approx(0.5413264, abs=1e-6)
    assert r.jet_wind_thrust_parameter_m == pytest.approx(80.2639, abs=1e-3)


def test_flare_stack_exact_matches_sample_ws_ca_pr_004() -> None:
    r = calc_flare_stack_exact(
        FlareStackExactInput(
            flow_sm3_h=232651.065721061,
            mw_kg_kmol=46.1,
            flowing_temp_c=150,
            air_temp_c=16,
            lel_vol_pct=2.1,
            hvn_mj_sm3=97.51645,
            specific_heat_ratio=1.1,
            tip_pressure_kpa_abs=108,
            wind_speed_kmh=32.2,
            mach=0.5,
            fraction_radiated=0.3,
            transmissivity=1.0,
            radiation_cases=(
                RadiationCaseInput(9.46, 0.0, None, "personnel"),
                RadiationCaseInput(6.31, 0.0, 45.7, "emergency"),
                RadiationCaseInput(4.73, 0.0, 45.7, "property"),
            ),
        )
    )
    assert r.tip_diameter_m == pytest.approx(0.884537, abs=1e-6)
    assert r.heat_release_kw == pytest.approx(6_300_000, rel=1e-5)
    assert r.flame_center_horizontal_m == pytest.approx(18.6624, abs=1e-3)
    assert r.flame_center_vertical_m == pytest.approx(32.8076, abs=1e-3)
    heights = [c.stack_tip_height_m for c in r.cases]
    assert heights[0] == pytest.approx(93.2823, abs=1e-3)
    assert heights[1] == pytest.approx(119.1936, abs=1e-3)
    assert heights[2] == pytest.approx(143.4487, abs=1e-3)
    assert r.required_stack_height_m == pytest.approx(143.4487, abs=1e-3)
    # 工况 1 水平距离留空 ⇒ 取火焰中心 xc
    assert r.cases[0].horizontal_distance_m == pytest.approx(18.6624, abs=1e-3)
    assert r.cases[1].horizontal_distance_m == pytest.approx(45.7)


def test_kod_exact_matches_sample_ws_ca_pr_012() -> None:
    r = calc_kod_exact(
        KodExactInput(
            liquid_mass_flow_kgh=14040,
            liquid_density_kg_m3=496.6,
            vapor_mass_flow_kgh=76680,
            vapor_density_kg_m3=2.9,
            vapor_viscosity_cp=0.01,
            droplet_diameter_micron=300,
            vessel_diameter_m=2.44,
            vessel_length_m=5.79,
            vapor_passes=1,
            slops_volume_m3=1.89,
            liquid_holdup_min=30,
            drag_coefficient=1.3,
            gravity_m_s2=9.8,
        )
    )
    assert r.dropout_velocity_m_s == pytest.approx(0.7135631, abs=1e-6)
    assert r.minimum_diameter_m == pytest.approx(3.620176, abs=1e-4)
    assert r.minimum_drum_length_m == pytest.approx(4.573780, abs=1e-4)
    assert r.liquid_slops_height_m == pytest.approx(1.39682, abs=1e-4)
    assert r.vapor_velocity_m_s == pytest.approx(3.849391, abs=1e-4)
    assert r.minimum_length_from_dropout_m == pytest.approx(5.62754, abs=1e-3)


def test_kod_exact_rejects_impossible_vessel() -> None:
    with pytest.raises(PcsError):
        calc_kod_exact(
            KodExactInput(
                liquid_mass_flow_kgh=100_000,
                liquid_density_kg_m3=1000,
                vapor_mass_flow_kgh=1000,
                vapor_density_kg_m3=2,
                vapor_viscosity_cp=0.01,
                droplet_diameter_micron=300,
                vessel_diameter_m=0.5,
                vessel_length_m=1.0,
                slops_volume_m3=10,
                liquid_holdup_min=60,
            )
        )


def test_dispersion_exact_matches_sample_ws_ca_pr_026() -> None:
    r = calc_exact_dispersion(
        ExactDispersionInput(
            atmospheric_pressure_mbar=1013,
            ambient_temperature_c=20,
            stack_temperature_c=-20,
            molecular_weight_kg_kmol=13.668499188201094,
            emission_rate_kg_s=6.5,
            stack_diameter_m=0.254,
            wind_speed_m_s=7.0,
            stack_height_m=8.266,
            stability_class="D",
            downwind_distance_m=49.0,
            crosswind_distance_m=0.0,
            vertical_distance_m=17.8,
        )
    )
    assert r.air_density_kg_m3 == pytest.approx(1.203614, abs=1e-5)
    assert r.gas_density_kg_m3 == pytest.approx(0.657842, abs=1e-5)
    assert r.stack_exit_velocity_m_s == pytest.approx(195.0, abs=1e-6)
    assert r.sigma_y_m == pytest.approx(3.320293, abs=1e-5)
    assert r.sigma_z_m == pytest.approx(2.541848, abs=1e-5)
    assert r.plume_rise_m == pytest.approx(9.842614, abs=1e-4)
    assert r.effective_height_m == pytest.approx(18.108614, abs=1e-4)
    assert r.concentration_g_m3 == pytest.approx(17.382344, abs=1e-4)
    assert r.ground_concentration_g_m3 == pytest.approx(3.335991e-10, rel=1e-4)
    assert r.max_concentration_g_m3 == pytest.approx(0.507696, abs=1e-5)


def test_noise_exact_matches_sample_ws_ca_pr_033() -> None:
    r = calc_exact_flare_noise(
        ExactFlareNoiseInput(
            flare_height_ft=200,
            receiver_distance_ft=200,
            flare_gas_mass_lbm_h=208400,
            lhv_btu_lbm=12153,
        )
    )
    assert r.calorific_value_btu_h == pytest.approx(2_532_685_200, rel=1e-9)
    assert r.heat_release_kw == pytest.approx(742_287.573271, abs=1e-4)
    assert r.sound_power_total_db == pytest.approx(148.7057219, abs=1e-5)
    assert r.sound_power_500hz_db == pytest.approx(145.2326840, abs=1e-5)
    # 样表低频按倍频程阶数衰减：31.5 Hz = 500 Hz - 4×8.5 dB
    assert r.band_pwl_db[0] == pytest.approx(111.2326840, abs=1e-5)
    assert r.band_pwl_db[1] == pytest.approx(119.7326840, abs=1e-5)
    assert r.band_spl_db[0] == pytest.approx(61.7017841, abs=1e-5)
    assert r.sound_pressure_level_dbA == pytest.approx(97.8554054, abs=1e-5)
