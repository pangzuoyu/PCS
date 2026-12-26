"""PSV 其他工况测试：仅保留有标准闭式解的液体热膨胀工况。

- API 521 7th Ed. §4.4.12 Eq.2：q = α_v·Φ/(1000·d·c)
- HG/T 20570.2-95 §7.0.1：V = B·H/(Gl·Cp)
两式单位换算后等价。无标准闭式公式的工况不在本服务伪造。
"""
from __future__ import annotations

import math

import pytest

from app.services.psv import (
    ThermalExpansionInput,
    calc_thermal_expansion_case,
    calc_thermal_expansion_case_api521,
    calc_thermal_expansion_case_hg20570,
)
from app.services.psv.other_cases_service import PsvOtherCaseInputError


def test_thermal_expansion_api521_formula():
    inp = ThermalExpansionInput(
        alpha_v_per_c=0.001,
        heat_input_w=100_000.0,
        specific_heat_j_per_kg_k=4186.8,
        relative_density=0.85,
    )
    r = calc_thermal_expansion_case_api521(inp)

    q = 0.001 * 100_000.0 / (1000.0 * 0.85 * 4186.8)
    assert math.isclose(r.relief_volume_flow_m3s, q, rel_tol=1e-12)
    assert math.isclose(r.relief_mass_flow_kgs, q * 850.0, rel_tol=1e-12)
    assert r.rho_L_kg_m3 == 850.0
    assert r.formula_ref.standard == "API_521"
    assert r.formula_ref.version == "7th"
    assert r.formula_ref.clause == "§4.4.12 Eq.2"


def test_thermal_expansion_hg20570_formula_and_equivalence():
    inp = ThermalExpansionInput(
        alpha_v_per_c=0.001,
        heat_input_w=100_000.0,
        specific_heat_j_per_kg_k=4186.8,
        relative_density=0.85,
    )
    r_api = calc_thermal_expansion_case_api521(inp)
    r_hg = calc_thermal_expansion_case_hg20570(inp)

    h_kj_h = 100_000.0 * 3.6
    v_m3_h = 0.001 * h_kj_h / (850.0 * (4186.8 / 1000.0))
    assert math.isclose(r_hg.relief_volume_flow_m3s, v_m3_h / 3600.0, rel_tol=1e-12)
    assert math.isclose(r_hg.relief_volume_flow_m3s, r_api.relief_volume_flow_m3s, rel_tol=1e-12)
    assert math.isclose(r_hg.relief_mass_flow_kgs, r_api.relief_mass_flow_kgs, rel_tol=1e-12)
    assert r_hg.formula_ref.standard == "HG_T_20570.2"
    assert r_hg.formula_ref.version == "1995"
    assert r_hg.formula_ref.clause == "§7.0.1"


def test_thermal_expansion_derives_density_from_either_field():
    from_d = ThermalExpansionInput(
        alpha_v_per_c=0.001, heat_input_w=100_000.0, relative_density=0.85,
    )
    from_rho = ThermalExpansionInput(
        alpha_v_per_c=0.001, heat_input_w=100_000.0, rho_L_kg_m3=850.0,
    )
    assert math.isclose(
        calc_thermal_expansion_case_api521(from_d).relief_volume_flow_m3s,
        calc_thermal_expansion_case_api521(from_rho).relief_volume_flow_m3s,
        rel_tol=1e-12,
    )


def test_thermal_expansion_dispatch():
    inp = ThermalExpansionInput(
        alpha_v_per_c=0.001, heat_input_w=100_000.0, relative_density=0.85,
    )
    assert calc_thermal_expansion_case(inp, standard="API").formula_ref.standard == "API_521"
    assert calc_thermal_expansion_case(inp, standard="HG").formula_ref.standard == "HG_T_20570.2"


def test_thermal_expansion_validation():
    bad_cases = [
        dict(alpha_v_per_c=0.0, heat_input_w=1000.0, relative_density=0.85),
        dict(alpha_v_per_c=0.001, heat_input_w=0.0, relative_density=0.85),
        dict(alpha_v_per_c=0.001, heat_input_w=1000.0, specific_heat_j_per_kg_k=0.0,
             relative_density=0.85),
        dict(alpha_v_per_c=0.001, heat_input_w=1000.0),
        dict(alpha_v_per_c=0.001, heat_input_w=1000.0, relative_density=-0.85),
        dict(alpha_v_per_c=0.001, heat_input_w=1000.0, rho_L_kg_m3=0.0),
    ]
    for params in bad_cases:
        with pytest.raises(PsvOtherCaseInputError):
            calc_thermal_expansion_case_api521(ThermalExpansionInput(**params))
