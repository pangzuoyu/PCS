"""PSV 泄放面积测试（API 520 / HG/T 20570.2-95 / 两相流）。"""
from __future__ import annotations

import math

import pytest

from app.services.psv import (
    ReliefAreaInput,
    calc_relief_area,
    calc_relief_area_api520_gas,
    calc_relief_area_api520_liquid,
    calc_relief_area_api520_two_phase,
    calc_relief_area_hg20570,
    calc_relieving_pressure_pa,
)
from app.services.psv.relief_area_service import PsvReliefAreaInputError

# P_set=200 kPa(g) → P_relief = 101325 + 200000×1.1 = 321325 Pa(a)
_BASE_GAS_INPUT = ReliefAreaInput(
    relief_mass_flow_kgs=5.0,
    phase="GAS",
    P_back_pa=100_000.0,
    P_set_pa=200_000.0,
    T_k=350.0,
    M_kg_per_mol=0.029,
    Z=1.0,
    k_cp_ratio=1.4,
)

# P_set=300 kPa(g) → P_relief = 101325 + 300000×1.1 = 431325 Pa(a)
_BASE_LIQUID_INPUT = ReliefAreaInput(
    relief_mass_flow_kgs=10.0,
    phase="LIQUID",
    P_back_pa=100_000.0,
    P_set_pa=300_000.0,
    rho_L_kg_m3=850.0,
)


# ---------- 泄放压力 ----------

def test_relieving_pressure_from_set_and_overpressure():
    assert calc_relieving_pressure_pa(set_pressure_pa=200_000.0) == pytest.approx(321_325.0)
    assert calc_relieving_pressure_pa(
        set_pressure_pa=200_000.0, overpressure_pct=0.25
    ) == pytest.approx(101_325.0 + 200_000.0 * 1.25)
    assert calc_relieving_pressure_pa(
        set_pressure_pa=1.0, P_relief_pa=500_000.0
    ) == 500_000.0


def test_relieving_pressure_validation():
    with pytest.raises(PsvReliefAreaInputError):
        calc_relieving_pressure_pa(set_pressure_pa=0.0)
    with pytest.raises(PsvReliefAreaInputError):
        calc_relieving_pressure_pa(set_pressure_pa=100_000.0, overpressure_pct=-0.1)
    with pytest.raises(PsvReliefAreaInputError):
        calc_relieving_pressure_pa(set_pressure_pa=1.0, P_relief_pa=-1.0)


# ---------- API 520 气体 ----------

def test_api520_gas_basic_uses_relieving_pressure_absolute():
    """P1 必须是泄放压力绝对压，不是背压。"""
    r = calc_relief_area_api520_gas(_BASE_GAS_INPUT)

    R = 8.314462618
    isentropic = math.sqrt(1.4 * ((2.0 / 2.4) ** 6))
    p_relief = 321_325.0
    G_c = 0.975 * p_relief * math.sqrt(0.029 / (R * 350.0)) * isentropic
    expected = 5.0 / G_c
    assert math.isclose(r.area_required_m2, expected, rel_tol=1e-4)
    assert math.isclose(
        r.orifice_diameter_m,
        math.sqrt(4.0 * expected / math.pi),
        rel_tol=1e-4,
    )
    assert r.orifice_table_status == "exact"
    assert r.formula_ref.standard == "API_520"
    assert r.formula_ref.version == "9th"
    assert r.formula_ref.clause == "§5.6.3"


def test_api520_gas_W_proportional_and_pressure_inverse():
    r_base = calc_relief_area_api520_gas(_BASE_GAS_INPUT)
    r_double_w = calc_relief_area_api520_gas(ReliefAreaInput(
        relief_mass_flow_kgs=10.0, phase="GAS", P_back_pa=100_000.0,
        P_set_pa=200_000.0, T_k=350.0, M_kg_per_mol=0.029,
        Z=1.0, k_cp_ratio=1.4,
    ))
    assert math.isclose(r_double_w.area_required_m2, r_base.area_required_m2 * 2.0, rel_tol=1e-6)

    r_double_press = calc_relief_area_api520_gas(ReliefAreaInput(
        relief_mass_flow_kgs=5.0, phase="GAS", P_back_pa=100_000.0,
        P_set_pa=400_000.0, T_k=350.0, M_kg_per_mol=0.029,
        Z=1.0, k_cp_ratio=1.4,
    ))
    assert r_double_press.area_required_m2 < r_base.area_required_m2
    assert math.isclose(
        r_base.area_required_m2 / r_double_press.area_required_m2,
        (101_325.0 + 400_000.0 * 1.1) / 321_325.0,
        rel_tol=1e-6,
    )


def test_api520_gas_P_back_only_requires_less_than_relief_pressure():
    inp = ReliefAreaInput(
        relief_mass_flow_kgs=5.0, phase="GAS",
        P_back_pa=100_000.0, P_set_pa=10_000.0,  # P_set < P_back, 但 P_relief > P_back
        T_k=350.0, M_kg_per_mol=0.029,
    )
    assert calc_relief_area_api520_gas(inp).area_required_m2 > 0

    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_gas(ReliefAreaInput(
            relief_mass_flow_kgs=5.0, phase="GAS",
            P_back_pa=321_325.0, P_set_pa=200_000.0,
            T_k=350.0, M_kg_per_mol=0.029,
        ))


@pytest.mark.parametrize("override", [
    {"T_k": 0.0},
    {"M_kg_per_mol": 0.0},
    {"Z": 0.0},
    {"k_cp_ratio": 1.0},
    {"P_back_pa": 0.0},
])
def test_api520_gas_invalid_inputs_raise(override):
    params = dict(
        relief_mass_flow_kgs=5.0, phase="GAS",
        P_back_pa=100_000.0, P_set_pa=200_000.0,
        T_k=350.0, M_kg_per_mol=0.029, Z=1.0, k_cp_ratio=1.4,
    )
    params.update(override)
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_gas(ReliefAreaInput(**params))


def test_api520_gas_wrong_phase_raises():
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_gas(_BASE_LIQUID_INPUT)


def test_api520_gas_M_and_T_dependence():
    r_air = calc_relief_area_api520_gas(_BASE_GAS_INPUT)
    r_h2 = calc_relief_area_api520_gas(ReliefAreaInput(
        relief_mass_flow_kgs=5.0, phase="GAS", P_back_pa=100_000.0,
        P_set_pa=200_000.0, T_k=350.0, M_kg_per_mol=0.002, k_cp_ratio=1.41,
    ))
    assert 3.5 < r_h2.area_required_m2 / r_air.area_required_m2 < 4.0

    r_hot = calc_relief_area_api520_gas(ReliefAreaInput(
        relief_mass_flow_kgs=5.0, phase="GAS", P_back_pa=100_000.0,
        P_set_pa=200_000.0, T_k=800.0, M_kg_per_mol=0.029, k_cp_ratio=1.4,
    ))
    assert math.isclose(
        r_hot.area_required_m2 / r_air.area_required_m2,
        math.sqrt(800.0 / 350.0),
        rel_tol=1e-6,
    )


# ---------- API 520 液体 ----------

def test_api520_liquid_basic_uses_relieving_pressure():
    r = calc_relief_area_api520_liquid(_BASE_LIQUID_INPUT)
    delta_p = 431_325.0 - 100_000.0
    expected = 10.0 / (0.975 * math.sqrt(2.0 * 850.0 * delta_p))
    assert math.isclose(r.area_required_m2, expected, rel_tol=1e-4)
    assert r.formula_ref.clause == "§5.6.4"
    assert r.orifice_table_status == "exact"


def test_api520_liquid_invalid_backpressure_and_density():
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_liquid(ReliefAreaInput(
            relief_mass_flow_kgs=10.0, phase="LIQUID",
            P_back_pa=431_325.0, P_set_pa=300_000.0, rho_L_kg_m3=850.0,
        ))
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_liquid(ReliefAreaInput(
            relief_mass_flow_kgs=10.0, phase="LIQUID",
            P_back_pa=100_000.0, P_set_pa=300_000.0, rho_L_kg_m3=0.0,
        ))


def test_api520_liquid_overpressure_changes_area():
    r_vessel = calc_relief_area_api520_liquid(_BASE_LIQUID_INPUT)
    r_piping = calc_relief_area_api520_liquid(ReliefAreaInput(
        relief_mass_flow_kgs=10.0, phase="LIQUID",
        P_back_pa=100_000.0, P_set_pa=300_000.0,
        rho_L_kg_m3=850.0, overpressure_pct=0.25,
    ))
    assert r_piping.area_required_m2 < r_vessel.area_required_m2


# ---------- API 520 两相流 ----------

def _tp_input(**overrides) -> ReliefAreaInput:
    params = dict(
        relief_mass_flow_kgs=5.0, phase="TWO_PHASE",
        P_back_pa=100_000.0, P_set_pa=200_000.0,
        omega=0.5, rho_L_kg_m3=1000.0, rho_g_kg_m3=0.6,
        T_k=350.0, M_kg_per_mol=0.029,
    )
    params.update(overrides)
    return ReliefAreaInput(**params)


def test_api520_two_phase_omega_scaling():
    r_gas = calc_relief_area_api520_gas(_BASE_GAS_INPUT)
    r_zero = calc_relief_area_api520_two_phase(_tp_input(omega=0.0))
    assert math.isclose(r_zero.area_required_m2, r_gas.area_required_m2, rel_tol=1e-6)

    r_half = calc_relief_area_api520_two_phase(_tp_input(omega=0.5))
    expected = r_gas.area_required_m2 / math.sqrt(0.5 + 0.5 * 0.6 / 1000.0)
    assert math.isclose(r_half.area_required_m2, expected, rel_tol=1e-6)

    r_one = calc_relief_area_api520_two_phase(_tp_input(omega=1.0))
    expected_one = r_gas.area_required_m2 / math.sqrt(0.6 / 1000.0)
    assert math.isclose(r_one.area_required_m2, expected_one, rel_tol=1e-6)


def test_api520_two_phase_rho_g_fallback_and_validation():
    rho_g = 101_325.0 * 0.018 / (8.314462618 * 400.0)
    base = dict(
        relief_mass_flow_kgs=5.0, phase="TWO_PHASE",
        P_back_pa=101_325.0, P_set_pa=200_000.0,
        omega=0.3, rho_L_kg_m3=1000.0, T_k=400.0, M_kg_per_mol=0.018,
    )
    r_explicit = calc_relief_area_api520_two_phase(ReliefAreaInput(**base, rho_g_kg_m3=rho_g))
    r_fallback = calc_relief_area_api520_two_phase(ReliefAreaInput(**base))
    assert math.isclose(r_explicit.area_required_m2, r_fallback.area_required_m2, rel_tol=1e-6)

    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_api520_two_phase(_tp_input(omega=1.5))


# ---------- HG/T 20570.2-95 气体 / 蒸汽 / 液体 ----------

def test_hg20570_gas_area_formula():
    r = calc_relief_area_hg20570(_BASE_GAS_INPUT)
    p_relief_mpa = 321_325.0 / 1e6
    w_kgh = 5.0 * 3600.0
    x = 520.0 * math.sqrt(1.4 * ((2.0 / 2.4) ** 6))
    area_mm2 = 13.16 * w_kgh * math.sqrt(1.0 * 350.0 / 29.0) / (
        0.975 * x * p_relief_mpa * 1.0
    )
    assert math.isclose(r.area_required_m2, area_mm2 * 1e-6, rel_tol=1e-9)
    assert math.isclose(
        r.orifice_diameter_m,
        math.sqrt(4.0 * r.area_required_m2 / math.pi),
        rel_tol=1e-12,
    )
    assert r.formula_ref.standard == "HG_T_20570.2"
    assert r.formula_ref.version == "1995"
    assert r.formula_ref.clause == "§8.0.3-2"


def test_hg20570_gas_subcritical_rejected():
    inp = ReliefAreaInput(
        relief_mass_flow_kgs=5.0, phase="GAS",
        P_back_pa=200_000.0, P_set_pa=200_000.0,  # P_relief=0.321 MPa, 临界压比≈0.528 → P*≈0.17 MPa
        T_k=350.0, M_kg_per_mol=0.029, k_cp_ratio=1.4,
    )
    with pytest.raises(PsvReliefAreaInputError, match="临界流"):
        calc_relief_area_hg20570(inp)


def test_hg20570_steam_area_formula():
    inp = ReliefAreaInput(
        relief_mass_flow_kgs=1.0, phase="GAS",
        P_back_pa=100_000.0, P_set_pa=500_000.0,
        is_steam=True, Ksh=1.1, KN=0.9,
    )
    r = calc_relief_area_hg20570(inp)
    p_relief_mpa = (101_325.0 + 500_000.0 * 1.1) / 1e6
    area_mm2 = 0.19 * 3600.0 / (0.975 * p_relief_mpa * 1.1 * 0.9)
    assert math.isclose(r.area_required_m2, area_mm2 * 1e-6, rel_tol=1e-9)
    assert r.formula_ref.clause == "§8.0.3-5"


def test_hg20570_liquid_area_formula_vessel_vs_piping():
    r_vessel = calc_relief_area_hg20570(_BASE_LIQUID_INPUT)
    r_piping = calc_relief_area_hg20570(ReliefAreaInput(
        relief_mass_flow_kgs=10.0, phase="LIQUID",
        P_back_pa=100_000.0, P_set_pa=300_000.0,
        rho_L_kg_m3=850.0, installation_type="PIPING",
    ))
    p_relief_mpa = 431_325.0 / 1e6
    p_back_mpa = 0.1
    v_m3_h = 10.0 / 850.0 * 3600.0
    area_mm2_vessel = 0.196 * v_m3_h / 0.65 * math.sqrt(850.0 / (p_relief_mpa - p_back_mpa))
    area_mm2_piping = 0.196 * v_m3_h / 0.62 * math.sqrt(850.0 / (p_relief_mpa - p_back_mpa))
    assert math.isclose(r_vessel.area_required_m2, area_mm2_vessel * 1e-6, rel_tol=1e-9)
    assert math.isclose(r_piping.area_required_m2, area_mm2_piping * 1e-6, rel_tol=1e-9)
    assert r_vessel.formula_ref.clause == "§8.0.3-6"
    assert r_vessel.orifice_table_status == "exact"


def test_hg20570_rejects_two_phase_and_bad_inputs():
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_hg20570(_tp_input())
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_hg20570(ReliefAreaInput(
            relief_mass_flow_kgs=0.0, phase="GAS",
            P_back_pa=100_000.0, P_set_pa=200_000.0,
        ))
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area_hg20570(ReliefAreaInput(
            relief_mass_flow_kgs=5.0, phase="GAS",
            P_back_pa=100_000.0, P_set_pa=200_000.0,
            Kb=0.0,
        ))


# ---------- 分发 ----------

def test_dispatch_routes_api_and_hg():
    api_gas = calc_relief_area(_BASE_GAS_INPUT, standard="API")
    assert api_gas.formula_ref.standard == "API_520"
    assert api_gas.formula_ref.clause == "§5.6.3"

    api_liquid = calc_relief_area(_BASE_LIQUID_INPUT, standard="API")
    assert api_liquid.formula_ref.clause == "§5.6.4"

    api_tp = calc_relief_area(_tp_input(), standard="API")
    assert api_tp.formula_ref.clause == "Annex C.2.2"

    for standard in ("GB", "HG"):
        hg = calc_relief_area(_BASE_GAS_INPUT, standard=standard)
        assert hg.formula_ref.standard == "HG_T_20570.2"
        assert hg.formula_ref.clause == "§8.0.3-2"


def test_dispatch_invalid_W_and_standard():
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area(ReliefAreaInput(
            relief_mass_flow_kgs=0.0, phase="GAS",
            P_back_pa=100_000.0, P_set_pa=200_000.0,
        ), standard="API")
    with pytest.raises(PsvReliefAreaInputError):
        calc_relief_area(_BASE_GAS_INPUT, standard="CUSTOM")  # type: ignore[arg-type]


def test_formula_refs_structured():
    cases = [
        (calc_relief_area_api520_gas(_BASE_GAS_INPUT), "API_520", "9th", "§5.6.3"),
        (calc_relief_area_api520_liquid(_BASE_LIQUID_INPUT), "API_520", "9th", "§5.6.4"),
        (calc_relief_area_api520_two_phase(_tp_input()), "API_520", "9th", "Annex C.2.2"),
        (calc_relief_area_hg20570(_BASE_GAS_INPUT), "HG_T_20570.2", "1995", "§8.0.3-2"),
    ]
    for result, standard, version, clause in cases:
        assert result.formula_ref.standard == standard
        assert result.formula_ref.version == version
        assert result.formula_ref.clause == clause
