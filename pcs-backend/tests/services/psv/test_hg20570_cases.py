"""HG/T 20570.2-95 §7 事故工况泄放量公式单元测试。"""
from __future__ import annotations

import math

import pytest

from app.services.psv import (
    ClosedValveInput,
    CvFailureInput,
    ExcessiveHeatInput,
    MaxVaporFlowInput,
    PowerFailureInput,
    PsvRuptureDiscRequiredError,
    PsvScenarioApplicabilityError,
    ReactionRunawayInput,
    TubeRuptureInput,
    calc_closed_valve_case,
    calc_cooling_failure_case,
    calc_cv_failure_case,
    calc_excessive_heat_input_case,
    calc_non_condensable_case,
    calc_power_failure_case,
    calc_reaction_runaway_case,
    calc_tube_rupture_case,
    calc_volatile_ingress_case,
)
from app.services.psv.other_cases_service import PsvOtherCaseInputError

R_GAS = 8.314462618


def test_closed_valve_outlet_closed_takes_max_normal_flow():
    out = calc_closed_valve_case(
        ClosedValveInput(
            mode="OUTLET_CLOSED", max_normal_flow_kgs=2.5, rho_kg_m3=800.0
        )
    )
    assert out.relief_mass_flow_kgs == pytest.approx(2.5)
    assert out.relief_volume_flow_m3s == pytest.approx(2.5 / 800.0)
    assert out.formula_ref.clause == "§7.0.1.1"


def test_closed_valve_both_emergency_closed_uses_thermal_expansion():
    alpha, heat, cp, rho = 1.0e-4, 100_000.0, 4186.8, 1000.0
    out = calc_closed_valve_case(
        ClosedValveInput(
            mode="BOTH_EMERGENCY_CLOSED",
            alpha_v_per_c=alpha,
            heat_input_w=heat,
            specific_heat_j_per_kg_k=cp,
            rho_L_kg_m3=rho,
        ),
        standard="HG",
    )
    expected_q = alpha * heat / (1000.0 * 1.0 * cp)
    assert out.relief_volume_flow_m3s == pytest.approx(expected_q)
    assert out.relief_mass_flow_kgs == pytest.approx(expected_q * rho)
    assert out.formula_ref.standard == "HG_T_20570.2"
    assert out.formula_ref.clause == "§7.0.1"


def test_cooling_failure_and_non_condensable_take_max_vapor_flow():
    for fn, clause in (
        (calc_cooling_failure_case, "§7.0.2"),
        (calc_non_condensable_case, "§7.0.4.1"),
    ):
        out = fn(MaxVaporFlowInput(max_vapor_flow_kgs=3.2, rho_kg_m3=2.0))
        assert out.relief_mass_flow_kgs == pytest.approx(3.2)
        assert out.relief_volume_flow_m3s == pytest.approx(1.6)
        assert out.formula_ref.clause == clause


def test_power_failure_pump_stop_and_air_cooler_factor():
    pump = calc_power_failure_case(
        PowerFailureInput(mode="PUMP_STOP", vapor_inflow_kgs=4.0, rho_kg_m3=2.0)
    )
    assert pump.relief_mass_flow_kgs == pytest.approx(4.0)
    assert pump.formula_ref.clause == "§7.0.3.1"

    cooler = calc_power_failure_case(
        PowerFailureInput(
            mode="AIR_COOLER_NO_LOUVERS",
            normal_max_vapor_flow_kgs=8.0,
            rho_kg_m3=2.0,
        )
    )
    assert cooler.relief_mass_flow_kgs == pytest.approx(6.0)
    assert cooler.formula_ref.clause == "§7.0.3.2"


def test_cv_failure_outlet_closed_takes_max_normal_flow():
    out = calc_cv_failure_case(
        CvFailureInput(mode="OUTLET_CLOSED", normal_flow_kgs=1.8, rho_kg_m3=2.5)
    )
    assert out.relief_mass_flow_kgs == pytest.approx(1.8)
    assert out.formula_ref.clause == "§7.0.5.1"


def test_cv_failure_gas_formula_eq_7_0_5():
    cv1, cv2, p_h, g_g, temp = 100.0, 10.0, 2.0, 2.0, 300.0
    out = calc_cv_failure_case(
        CvFailureInput(
            mode="INLET_FAIL_OPEN_GAS",
            cv_full_open=cv1,
            cv_min_flow=cv2,
            p_high_mpa=p_h,
            gas_density_kg_m3=g_g,
            relieving_temp_k=temp,
            high_pressure_design_mpa=3.0,
            low_pressure_design_mpa=1.0,
        )
    )
    expected_kgh = 3171.3 * (cv1 - cv2) * p_h * math.sqrt(g_g / temp)
    assert out.relief_mass_flow_kgs == pytest.approx(expected_kgh / 3600.0)
    assert out.relief_volume_flow_m3s == pytest.approx(expected_kgh / 3600.0 / g_g)
    assert "§7.0.5.2(1)" in out.formula_ref.clause


def test_cv_failure_gas_rejects_when_two_thirds_criterion_fails():
    with pytest.raises(PsvScenarioApplicabilityError) as exc:
        calc_cv_failure_case(
            CvFailureInput(
                mode="INLET_FAIL_OPEN_GAS",
                cv_full_open=100.0,
                cv_min_flow=10.0,
                p_high_mpa=2.0,
                gas_density_kg_m3=2.0,
                relieving_temp_k=300.0,
                high_pressure_design_mpa=3.0,
                low_pressure_design_mpa=2.0,
            )
        )
    assert exc.value.code == "PSV_SCENARIO_NOT_APPLICABLE"


def test_cv_failure_liquid_full_open_plus_margin_minus_normal_flow():
    cv, dp, rho_l, normal = 100.0, 0.1, 1000.0, 1.0
    out = calc_cv_failure_case(
        CvFailureInput(
            mode="INLET_FAIL_OPEN_LIQUID",
            cv_full_open=cv,
            delta_p_mpa=dp,
            rho_l_kg_m3=rho_l,
            normal_flow_kgs=normal,
        )
    )
    full_open_m3h = 2.735 * cv * math.sqrt(dp / (rho_l / 1000.0))
    expected_kgs = (1.1 * full_open_m3h * rho_l - normal * 3600.0) / 3600.0
    assert out.relief_mass_flow_kgs == pytest.approx(expected_kgs)
    assert out.relief_volume_flow_m3s == pytest.approx(expected_kgs / rho_l)


def test_cv_failure_liquid_flashing_warning():
    out = calc_cv_failure_case(
        CvFailureInput(
            mode="INLET_FAIL_OPEN_LIQUID",
            cv_full_open=100.0,
            delta_p_mpa=0.1,
            rho_l_kg_m3=1000.0,
            normal_flow_kgs=1.0,
            p1_mpa=1.0,
            pv_mpa=0.95,
        )
    )
    assert any("闪蒸" in w for w in out.warnings)


def test_excessive_heat_input_vaporization_and_liquid_expansion():
    vapor = calc_excessive_heat_input_case(
        ExcessiveHeatInput(
            mode="VAPORIZATION",
            excess_heat_input_w=1_000_000.0,
            latent_heat_j_per_kg=500_000.0,
            gas_density_kg_m3=2.0,
        )
    )
    assert vapor.relief_mass_flow_kgs == pytest.approx(2.0)
    assert vapor.relief_volume_flow_m3s == pytest.approx(1.0)

    expansion = calc_excessive_heat_input_case(
        ExcessiveHeatInput(
            mode="LIQUID_EXPANSION",
            excess_heat_input_w=100_000.0,
            alpha_v_per_c=1.0e-4,
            rho_L_kg_m3=1000.0,
        ),
        standard="HG",
    )
    expected_q = 1.0e-4 * 100_000.0 / (1000.0 * 1.0 * 4186.8)
    assert expansion.relief_volume_flow_m3s == pytest.approx(expected_q)
    assert "§7.0.6" in expansion.formula_ref.clause


def test_tube_rupture_liquid_formula_and_cap():
    d, rho_l, dp, normal = 25.0, 1000.0, 1.0, 100.0
    out = calc_tube_rupture_case(
        TubeRuptureInput(
            mode="LIQUID",
            tube_inner_diameter_mm=d,
            high_side_normal_flow_kgs=normal,
            high_pressure_design_mpa=3.0,
            low_pressure_design_mpa=1.0,
            delta_p_mpa=dp,
            rho_l_kg_m3=rho_l,
        )
    )
    expected_kgh = 5.6 * d**2 * math.sqrt(rho_l * dp)
    assert out.relief_mass_flow_kgs == pytest.approx(expected_kgh / 3600.0)
    assert "§7.0.8" in out.formula_ref.clause

    capped = calc_tube_rupture_case(
        TubeRuptureInput(
            mode="LIQUID",
            tube_inner_diameter_mm=d,
            high_side_normal_flow_kgs=1.0,
            high_pressure_design_mpa=3.0,
            low_pressure_design_mpa=1.0,
            delta_p_mpa=dp,
            rho_l_kg_m3=rho_l,
        )
    )
    assert capped.relief_mass_flow_kgs == pytest.approx(1.0)
    assert any("取较小值" in w for w in capped.warnings)


def test_tube_rupture_liquid_flashing_warning():
    out = calc_tube_rupture_case(
        TubeRuptureInput(
            mode="LIQUID",
            tube_inner_diameter_mm=25.0,
            high_side_normal_flow_kgs=100.0,
            high_pressure_design_mpa=3.0,
            low_pressure_design_mpa=0.4,
            high_pressure_mpa=2.4,
            low_pressure_mpa=0.4,
            rho_l_kg_m3=1000.0,
            vapor_pressure_mpa=0.6,
        )
    )
    assert any("闪蒸" in w for w in out.warnings)


@pytest.mark.parametrize(
    ("p_high", "p_low", "regime"),
    [(2.0, 0.2, "临界流"), (1.0, 0.8, "亚临界流")],
)
def test_tube_rupture_gas_critical_and_subcritical(p_high, p_low, regime):
    d, mw, temp, k, z, cd, normal = 10.0, 0.029, 300.0, 1.4, 1.0, 0.62, 100.0
    out = calc_tube_rupture_case(
        TubeRuptureInput(
            mode="GAS",
            tube_inner_diameter_mm=d,
            high_side_normal_flow_kgs=normal,
            high_pressure_design_mpa=3.0,
            low_pressure_design_mpa=1.0,
            high_pressure_mpa=p_high,
            low_pressure_mpa=p_low,
            molecular_weight_kg_per_mol=mw,
            relieving_temp_k=temp,
            k_cp_ratio=k,
            z_factor=z,
            discharge_coefficient=cd,
        )
    )
    area = math.pi * (d / 1000.0) ** 2 / 4.0
    p1_pa = p_high * 1.0e6
    ratio = p_low / p_high
    r_crit = (2.0 / (k + 1.0)) ** (k / (k - 1.0))
    if ratio <= r_crit:
        g_flux = (
            cd
            * p1_pa
            * math.sqrt(mw / (z * R_GAS * temp))
            * math.sqrt(k * (2.0 / (k + 1.0)) ** ((k + 1.0) / (k - 1.0)))
        )
    else:
        term = (2.0 * k / (k - 1.0)) * (
            ratio ** (2.0 / k) - ratio ** ((k + 1.0) / k)
        )
        g_flux = cd * p1_pa * math.sqrt(mw / (z * R_GAS * temp) * term)
    assert out.relief_mass_flow_kgs == pytest.approx(g_flux * area)
    assert any(regime in w for w in out.warnings)
    assert out.formula_ref.standard == "HG_T_20570.2 / API_520"


def test_tube_rupture_rejects_when_two_thirds_criterion_fails():
    with pytest.raises(PsvScenarioApplicabilityError):
        calc_tube_rupture_case(
            TubeRuptureInput(
                mode="LIQUID",
                tube_inner_diameter_mm=25.0,
                high_side_normal_flow_kgs=100.0,
                high_pressure_design_mpa=3.0,
                low_pressure_design_mpa=2.1,
                delta_p_mpa=1.0,
                rho_l_kg_m3=1000.0,
            )
        )


def test_volatile_ingress_requires_rupture_disc():
    with pytest.raises(PsvRuptureDiscRequiredError) as exc:
        calc_volatile_ingress_case()
    assert exc.value.code == "PSV_RUPTURE_DISC_REQUIRED"
    assert exc.value.status == 422


def test_reaction_runaway_requires_rupture_disc_unless_approved_kinetics():
    with pytest.raises(PsvRuptureDiscRequiredError):
        calc_reaction_runaway_case(ReactionRunawayInput())

    with pytest.raises(PsvRuptureDiscRequiredError):
        calc_reaction_runaway_case(
            ReactionRunawayInput(
                has_validated_kinetics=True,
                owner_and_constructor_approved=False,
                kinetics_relief_mass_flow_kgs=2.0,
            )
        )

    with pytest.raises(PsvOtherCaseInputError):
        calc_reaction_runaway_case(
            ReactionRunawayInput(
                has_validated_kinetics=True,
                owner_and_constructor_approved=True,
            )
        )

    out = calc_reaction_runaway_case(
        ReactionRunawayInput(
            has_validated_kinetics=True,
            owner_and_constructor_approved=True,
            kinetics_relief_mass_flow_kgs=2.0,
            rho_kg_m3=2.0,
        )
    )
    assert out.relief_mass_flow_kgs == pytest.approx(2.0)
    assert out.relief_volume_flow_m3s == pytest.approx(1.0)
    assert out.formula_ref.clause.startswith("§7.0.9.2")
