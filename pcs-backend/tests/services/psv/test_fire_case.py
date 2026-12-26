"""PSV 外部火灾工况测试（API 521 / GB/T 150.1 / HG/T 20570.2）。

标准依据：
- API 521 7th Ed. §4.4.13.2.4.2 Eq.7/8：Q = C·F·A_w^0.82，
  C = 43200（有足够排水/消防）或 70900（无足够排水/消防）。
- GB/T 150.1-2011 附录 B.7.4、GB/T 150.1-2024 附录 B 火灾工况、
  HG/T 20570.2-95 §7.0.10：无保温与保温火灾泄放量公式。
"""
from __future__ import annotations

import math

import pytest

from app.services.psv import (
    FireCaseInput,
    calc_fire_case,
    calc_fire_case_api521,
    calc_fire_case_gb150_v2011,
    calc_fire_case_gb150_v2024,
    calc_fire_case_hg20570,
)

_BASE_INPUT = FireCaseInput(
    D_m=2.0,
    H_m=6.0,
    liquid_level_fraction=0.5,
    environment_factor_F=1.0,
    h_fg_j_per_kg=350_000.0,
    adequate_drainage_and_firefighting=True,
)


def test_api521_vertical_uses_actual_liquid_height():
    """立式：A_w = π·D·(H·f)，Q = 43200·F·A_w^0.82（充分排水）。"""
    result = calc_fire_case_api521(_BASE_INPUT)

    expected_a = math.pi * 2.0 * 3.0
    expected_q = 43_200.0 * (expected_a ** 0.82)
    assert math.isclose(result.wetted_area_m2, expected_a, rel_tol=1e-9)
    assert math.isclose(result.heat_input_w, expected_q, rel_tol=1e-9)
    assert math.isclose(result.relief_mass_flow_kgs, expected_q / 350_000.0, rel_tol=1e-9)
    assert result.c_factor == 43_200.0
    assert result.formula_ref.standard == "API_521"
    assert result.formula_ref.version == "7th"
    assert result.formula_ref.clause == "§4.4.13.2.4.2 Eq.7/8 & Table 5"


def test_api521_inadequate_drainage_uses_conservative_constant():
    inp = FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        adequate_drainage_and_firefighting=False,
    )
    r_cons = calc_fire_case_api521(inp)
    r_adequate = calc_fire_case_api521(_BASE_INPUT)

    assert r_cons.c_factor == 70_900.0
    assert math.isclose(
        r_cons.heat_input_w / r_adequate.heat_input_w,
        70_900.0 / 43_200.0,
        rel_tol=1e-9,
    )


def test_api521_wetted_height_capped_at_7_6m():
    """立式液位高度超过 7.6 m 时润湿高度取 7.6 m。"""
    inp = FireCaseInput(
        D_m=2.0, H_m=12.0, liquid_level_fraction=1.0,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        adequate_drainage_and_firefighting=True,
    )
    r = calc_fire_case_api521(inp)
    assert math.isclose(r.wetted_area_m2, math.pi * 2.0 * 7.6, rel_tol=1e-9)

    elevated = FireCaseInput(
        D_m=2.0, H_m=12.0, liquid_level_fraction=1.0,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        adequate_drainage_and_firefighting=True,
        bottom_elevation_m=2.0,
    )
    r_elev = calc_fire_case_api521(elevated)
    assert math.isclose(r_elev.wetted_area_m2, math.pi * 2.0 * 5.6, rel_tol=1e-9)


def test_api521_F_factor_scales_heat_input():
    inp_scaled = FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=2.0, h_fg_j_per_kg=350_000.0,
        adequate_drainage_and_firefighting=True,
    )
    r_normal = calc_fire_case_api521(_BASE_INPUT)
    r_scaled = calc_fire_case_api521(inp_scaled)
    assert math.isclose(r_scaled.heat_input_w, r_normal.heat_input_w * 2.0, rel_tol=1e-9)
    assert r_scaled.F_factor == 2.0


def test_api521_h_fg_inverse_proportional():
    r_low = calc_fire_case_api521(FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=200_000.0,
        adequate_drainage_and_firefighting=True,
    ))
    r_high = calc_fire_case_api521(FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=400_000.0,
        adequate_drainage_and_firefighting=True,
    ))
    assert math.isclose(r_low.heat_input_w, r_high.heat_input_w, rel_tol=1e-9)
    assert math.isclose(r_low.relief_mass_flow_kgs, r_high.relief_mass_flow_kgs * 2.0, rel_tol=1e-9)


def test_api521_horizontal_full_fill_equals_cylinder_plus_heads():
    inp = FireCaseInput(
        D_m=2.0, H_m=4.0, liquid_level_fraction=1.0,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        vessel_type="HORIZONTAL", head_type="HEMISPHERICAL",
        adequate_drainage_and_firefighting=True,
    )
    r = calc_fire_case_api521(inp)
    expected = math.pi * 2.0 * 4.0 + math.pi * 2.0 * 2.0
    assert math.isclose(r.wetted_area_m2, expected, rel_tol=1e-9)


def test_api521_horizontal_differs_from_vertical():
    base = dict(D_m=1.5, H_m=5.0, liquid_level_fraction=0.5,
                environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
                adequate_drainage_and_firefighting=True)
    r_v = calc_fire_case_api521(FireCaseInput(**base, vessel_type="VERTICAL"))
    r_h = calc_fire_case_api521(FireCaseInput(**base, vessel_type="HORIZONTAL"))
    assert r_h.wetted_area_m2 != r_v.wetted_area_m2


def test_api521_sphere_has_minimum_area_floor():
    inp = FireCaseInput(
        D_m=2.0, H_m=2.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        vessel_type="SPHERE", bottom_elevation_m=7.0,
        adequate_drainage_and_firefighting=True,
    )
    r = calc_fire_case_api521(inp)
    assert math.isclose(r.wetted_area_m2, 1.57 * 2.0 * 2.0, rel_tol=1e-9)


def test_gb2011_uninsulated_uses_gb_formula():
    """GB/T 150.1-2011：Ws = 2.55e5·F·A^0.82/q (kg/h)。"""
    r = calc_fire_case_gb150_v2011(_BASE_INPUT)
    a = math.pi * 2.0 * 3.0
    ws_kg_h = 2.55e5 * 1.0 * (a ** 0.82) / 350.0
    assert r.c_factor is None
    assert math.isclose(r.wetted_area_m2, a, rel_tol=1e-9)
    assert math.isclose(r.relief_mass_flow_kgs, ws_kg_h / 3600.0, rel_tol=1e-9)
    assert math.isclose(r.heat_input_w, (ws_kg_h / 3600.0) * 350_000.0, rel_tol=1e-9)
    assert r.formula_ref.standard == "GB_T_150.1-2011"
    assert r.formula_ref.version == "2011"
    assert r.formula_ref.clause == "附录B.7.4"


def test_gb2024_uninsulated_formula_and_ref():
    r = calc_fire_case_gb150_v2024(_BASE_INPUT)
    a = math.pi * 2.0 * 3.0
    ws_kg_h = 2.55e5 * (a ** 0.82) / 350.0
    assert math.isclose(r.relief_mass_flow_kgs, ws_kg_h / 3600.0, rel_tol=1e-9)
    assert r.formula_ref.standard == "GB_T_150.1-2024"
    assert r.formula_ref.version == "2024"
    assert r.formula_ref.clause == "附录B 火灾工况"


def test_gb_insulated_formula():
    """保温：Ws = 2.61·(650-t)·λ·A^0.82/(δ·q)。"""
    inp = FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        is_insulated=True,
        insulation_thickness_m=0.05,
        insulation_conductivity_kj_per_m_h_c=0.04,
        relieving_temperature_c=100.0,
    )
    r = calc_fire_case_gb150_v2011(inp)
    a = math.pi * 2.0 * 3.0
    ws = 2.61 * (650.0 - 100.0) * 0.04 * (a ** 0.82) / (0.05 * 350.0)
    assert math.isclose(r.relief_mass_flow_kgs, ws / 3600.0, rel_tol=1e-9)


@pytest.mark.parametrize("missing", [
    {"relieving_temperature_c": None},
    {"insulation_thickness_m": None},
    {"insulation_conductivity_kj_per_m_h_c": None},
])
def test_gb_insulated_requires_parameters(missing):
    from app.services.psv.fire_case_service import PsvFireCaseInputError

    params = dict(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        is_insulated=True,
        insulation_thickness_m=0.05,
        insulation_conductivity_kj_per_m_h_c=0.04,
        relieving_temperature_c=100.0,
    )
    params.update(missing)
    with pytest.raises(PsvFireCaseInputError):
        calc_fire_case_gb150_v2024(FireCaseInput(**params))


def test_gb_geometry_horizontal_elliptical_and_hemispherical():
    base = dict(D_m=2.0, H_m=4.0, liquid_level_fraction=0.5,
                environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
                vessel_type="HORIZONTAL")
    r_e = calc_fire_case_gb150_v2011(FireCaseInput(**base, head_type="ELLIPTICAL"))
    r_h = calc_fire_case_gb150_v2011(FireCaseInput(**base, head_type="HEMISPHERICAL"))
    assert math.isclose(r_e.wetted_area_m2, math.pi * 2.0 * (4.0 + 0.3 * 2.0), rel_tol=1e-9)
    assert math.isclose(r_h.wetted_area_m2, math.pi * 2.0 * 4.0, rel_tol=1e-9)


def test_gb_vertical_uses_liquid_height():
    inp = FireCaseInput(
        D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
    )
    r = calc_fire_case_gb150_v2011(inp)
    assert math.isclose(r.wetted_area_m2, math.pi * 2.0 * 3.0, rel_tol=1e-9)


def test_gb_sphere_floor_and_hg_identity():
    inp = FireCaseInput(
        D_m=2.0, H_m=2.0, liquid_level_fraction=0.5,
        environment_factor_F=1.0, h_fg_j_per_kg=350_000.0,
        vessel_type="SPHERE", bottom_elevation_m=7.0,
    )
    r_gb = calc_fire_case_gb150_v2011(inp)
    r_hg = calc_fire_case_hg20570(inp)
    assert math.isclose(r_gb.wetted_area_m2, 1.57 * 2.0 * 2.0, rel_tol=1e-9)
    assert math.isclose(r_gb.relief_mass_flow_kgs, r_hg.relief_mass_flow_kgs, rel_tol=1e-9)
    assert r_hg.formula_ref.standard == "HG_T_20570.2"
    assert r_hg.formula_ref.version == "1995"
    assert r_hg.formula_ref.clause == "§7.0.10"


def test_dispatch_routes_standards():
    assert calc_fire_case(_BASE_INPUT, standard="API").formula_ref.standard == "API_521"
    assert calc_fire_case(_BASE_INPUT, standard="GB", version="2011").formula_ref.version == "2011"
    assert calc_fire_case(_BASE_INPUT, standard="GB", version="2024").formula_ref.version == "2024"
    assert calc_fire_case(_BASE_INPUT, standard="GB").formula_ref.version == "2024"
    assert calc_fire_case(_BASE_INPUT, standard="HG").formula_ref.standard == "HG_T_20570.2"


def test_dispatch_unsupported_combination_raises():
    from app.services.psv.fire_case_service import PsvFireCaseInputError

    with pytest.raises(PsvFireCaseInputError) as exc_info:
        calc_fire_case(_BASE_INPUT, standard="GB", version="2010")
    assert exc_info.value.code == "PSV_INPUT_ERROR"
    assert exc_info.value.status == 422


def test_api_and_gb_are_independent():
    r_api = calc_fire_case_api521(_BASE_INPUT)
    r_gb = calc_fire_case_gb150_v2024(_BASE_INPUT)
    assert r_api.heat_input_w != r_gb.heat_input_w
    assert r_api.formula_ref.standard != r_gb.formula_ref.standard


def test_input_validation_boundaries():
    from app.services.psv.fire_case_service import PsvFireCaseInputError

    bad_cases = [
        dict(D_m=0.0),
        dict(H_m=0.0),
        dict(liquid_level_fraction=1.5),
        dict(environment_factor_F=-1.0),
        dict(h_fg_j_per_kg=0.0),
        dict(bottom_elevation_m=-1.0),
        dict(vessel_type="CUBIC"),
        dict(head_type="CONICAL"),
    ]
    base = dict(D_m=2.0, H_m=6.0, liquid_level_fraction=0.5,
                environment_factor_F=1.0, h_fg_j_per_kg=350_000.0)
    for override in bad_cases:
        params = {**base, **override}
        with pytest.raises(PsvFireCaseInputError):
            calc_fire_case_api521(FireCaseInput(**params))
