"""WS-CA-PR-010 Rev A 两相分离器 sizing 逐格对账测试（2026-12-28 批 3）。

fixture: fixtures/reference_c10_two_phase_separator.json
  - xls_outputs: xlrd 原样缓存值（全 double）
  - pcs_expected: calc_two_phase_separator_sizing 输出
  - 口径/公式差异登记在 root_cause_notes；
    2026-12-29 批 1 已修正：气体标准体积新增 gas_vol_rate_std_mmscfd（legacy 字段保留）、
    喷嘴 ID 公式原地改为 XLS 口径（v=√(N/ρ)、ID=√(4Q/(πv))）。

覆盖五段：
  1. 油/水/气体积流量 + 混合密度
  2. Souders-Brown Vmax
  3. 气相 CSA 85% 校核
  4. 喷嘴动量（入口/出口）
  5. 仪表控制高度 / 控制体积 / 停留时间
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from app.services.vessel.two_phase_separator_sizing_service import (
    TwoPhaseSeparatorSizingInput,
    calc_two_phase_separator_sizing,
)

FIXTURE = Path(__file__).parent / "fixtures" / "reference_c10_two_phase_separator.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))
CASE = DATA["cases"][0]
SI = CASE["service_inputs"]
XLS = CASE["xls_outputs"]
PCS = CASE["pcs_expected"]
DIFF = CASE["rel_diff_pct_pcs_vs_xls"]


def _input() -> TwoPhaseSeparatorSizingInput:
    return TwoPhaseSeparatorSizingInput(**SI)


def _rel(actual: float, expected: float) -> float:
    return abs(actual - expected) / abs(expected)


def _pct(actual: float, expected: float) -> float:
    return (actual - expected) / abs(expected) * 100.0


@pytest.fixture(scope="module")
def result():
    return calc_two_phase_separator_sizing(_input())


# ---------------------------------------------------------------------------
# 段 1 + 2：体积流量 / 混合密度
# ---------------------------------------------------------------------------


def test_reference_c10_stage1_volumetric_flows(result):
    assert _rel(result.oil_vol_rate_bbl_d, PCS["oil_vol_rate_bbl_d"]) < 1e-12
    assert _rel(result.water_vol_rate_bbl_d, PCS["water_vol_rate_bbl_d"]) < 1e-12
    assert _rel(result.gas_vol_rate_mmscfd, PCS["gas_vol_rate_mmscfd"]) < 1e-12
    assert _rel(result.gas_vol_rate_std_mmscfd, PCS["gas_vol_rate_std_mmscfd"]) < 1e-12
    assert _rel(result.gas_vol_rate_std_mmscfd, XLS["gas_vol_rate_mmscfd"]) < 1e-9

    # 油/水 bbl/d 与 XLS 仅差桶常数 0.1589873 vs 0.15897（-0.01088%）
    assert _rel(result.oil_vol_rate_bbl_d, XLS["oil_vol_rate_bbl_d"]) < 2e-4
    assert _rel(result.water_vol_rate_bbl_d, XLS["water_vol_rate_bbl_d"]) < 2e-4
    assert abs(_pct(result.oil_vol_rate_bbl_d, XLS["oil_vol_rate_bbl_d"]) - DIFF["oil_vol_rate_bbl_d"]) < 1e-9

    # 由 PCS bbl/d 回算的 m³/hr 与 XLS J28/M28 逐格一致
    oil_m3_hr = result.oil_vol_rate_bbl_d * 0.1589873 / 24.0
    water_m3_hr = result.water_vol_rate_bbl_d * 0.1589873 / 24.0
    assert _rel(oil_m3_hr, XLS["oil_vol_flow_m3_hr"]) < 1e-9
    assert _rel(water_m3_hr, XLS["water_vol_flow_m3_hr"]) < 1e-9

    # 气相：PCS 用工况密度 31.66 kg/m³ 而非 MW 标准体积（已知口径缺陷）
    gas_m3_hr = result.gas_vol_rate_mmscfd * 28316.85 / 24.0
    assert _rel(gas_m3_hr, XLS["gas_vol_flow_m3_hr_actual"]) < 1e-9
    assert DIFF["gas_vol_rate_mmscfd"] < -97.0


def test_reference_c10_stage2_mixed_density(result):
    assert _rel(result.mixed_density_kg_m3, XLS["mixed_density_kg_m3"]) < 1e-12
    assert _rel(result.mixed_density_kg_m3, PCS["mixed_density_kg_m3"]) < 1e-12


# ---------------------------------------------------------------------------
# 段 3 + 4：Vmax / CSA
# ---------------------------------------------------------------------------


def test_reference_c10_stage3_vmax(result):
    rho_liquid_mixed = XLS["liquid_mixed_density_kg_m3"]
    expected = SI["k_factor"] * math.sqrt(
        (rho_liquid_mixed - SI["gas_density_kg_m3"]) / SI["gas_density_kg_m3"]
    )
    assert _rel(result.vmax_m_s, expected) < 1e-12
    assert _rel(result.vmax_m_s, PCS["vmax_m_s"]) < 1e-12
    # XLS J40 用油密度 773 kg/m³，PCS 用油水混合液相密度 803.346 → +2.026%
    xls_vmax_by_oil = SI["k_factor"] * math.sqrt(
        (SI["oil_density_kg_m3"] - SI["gas_density_kg_m3"]) / SI["gas_density_kg_m3"]
    )
    assert _rel(xls_vmax_by_oil, XLS["vmax_m_s"]) < 1e-12
    assert abs(_pct(result.vmax_m_s, XLS["vmax_m_s"]) - DIFF["vmax_m_s"]) < 1e-9


def test_reference_c10_stage4_csa(result):
    gas_m3_d = SI["gas_mass_rate_kg_d"] / SI["gas_density_kg_m3"]
    expected_min = gas_m3_d / 86400.0 / (result.vmax_m_s * 0.85)
    assert _rel(result.csa_min_m2, expected_min) < 1e-12
    assert _rel(result.csa_min_m2, PCS["csa_min_m2"]) < 1e-12

    # XLS J41 无 0.85 因子
    xls_csa_min = (XLS["gas_vol_flow_m3_hr_actual"] / 3600.0) / XLS["vmax_m_s"]
    assert _rel(xls_csa_min, XLS["csa_min_m2"]) < 1e-9

    # PCS 实际 CSA = πD²/4（全截面）；XLS J42 为气相空间截面
    expected_actual = math.pi * SI["diameter_m"] ** 2 / 4.0
    assert _rel(result.csa_actual_m2, expected_actual) < 1e-12
    assert _rel(result.csa_actual_m2, PCS["csa_actual_m2"]) < 1e-12
    assert abs(_pct(result.csa_actual_m2, XLS["csa_actual_m2"]) - DIFF["csa_actual_m2"]) < 1e-9


# ---------------------------------------------------------------------------
# 段 5：喷嘴 / 控制高度 / 控制体积 / 停留时间
# ---------------------------------------------------------------------------


def test_reference_c10_stage5_nozzle_formula_reproduction(result):
    """XLS L47/L48 口径：v=√(N/ρ)，ID=√(4Q/(πv))。
    入口：Q_total（油+水+气工况体积）与 ρ_mix；出口：Q_gas 与 ρ_gas。"""
    q_oil_m3_s = SI["oil_mass_rate_kg_d"] / SI["oil_density_kg_m3"] / 86400.0
    q_water_m3_s = SI["water_mass_rate_kg_d"] / SI["water_density_kg_m3"] / 86400.0
    q_gas_m3_s = SI["gas_mass_rate_kg_d"] / SI["gas_density_kg_m3"] / 86400.0
    v_inlet = math.sqrt(SI["nozzle_inlet_momentum_limit_kg_m_s2"] / result.mixed_density_kg_m3)
    v_outlet = math.sqrt(SI["nozzle_outlet_momentum_limit_kg_m_s2"] / SI["gas_density_kg_m3"])
    expected_inlet = math.sqrt(4.0 * (q_oil_m3_s + q_water_m3_s + q_gas_m3_s) / (math.pi * v_inlet))
    expected_outlet = math.sqrt(4.0 * q_gas_m3_s / (math.pi * v_outlet))

    assert _rel(result.nozzle_inlet_min_id_m, expected_inlet) < 1e-12
    assert _rel(result.nozzle_outlet_min_id_m, expected_outlet) < 1e-12
    assert _rel(result.nozzle_inlet_min_id_m, PCS["nozzle_inlet_min_id_m"]) < 1e-12
    assert _rel(result.nozzle_outlet_min_id_m, PCS["nozzle_outlet_min_id_m"]) < 1e-12
    assert abs(DIFF["nozzle_inlet_min_id_m"]) < 1e-6
    assert abs(DIFF["nozzle_outlet_min_id_m"]) < 1e-6


def test_reference_c10_stage5_nozzle_matches_xls_formula(result):
    """XLS L47/L48 口径：ID = √(4·Q/(π·v))，v = √(N/ρ)；
    入口用总流量 + 混合密度，出口用气相流量 + 气相密度。PCS 现已一致。"""
    d_in = math.sqrt(
        4.0 * (XLS["total_vol_flow_m3_hr"] / 3600.0)
        / (math.pi * math.sqrt(SI["nozzle_inlet_momentum_limit_kg_m_s2"] / XLS["mixed_density_kg_m3"]))
    )
    assert _rel(d_in, XLS["nozzle_inlet_min_id_m"]) < 1e-9
    assert _rel(result.nozzle_inlet_min_id_m, d_in) < 1e-6
    d_out = math.sqrt(
        4.0 * (XLS["gas_vol_flow_m3_hr_actual"] / 3600.0)
        / (math.pi * math.sqrt(SI["nozzle_outlet_momentum_limit_kg_m_s2"] / SI["gas_density_kg_m3"]))
    )
    assert _rel(d_out, XLS["nozzle_outlet_min_id_m"]) < 1e-9
    assert _rel(result.nozzle_outlet_min_id_m, d_out) < 1e-6


def test_reference_c10_stage5_control_height_and_volume(result):
    assert _rel(result.control_height_m, PCS["control_height_m"]) < 1e-12
    assert _rel(result.control_volume_m3, PCS["control_volume_m3"]) < 1e-12
    assert _rel(result.residence_time_s, PCS["residence_time_s"]) < 1e-12

    q_total_m3_s = XLS["total_vol_flow_m3_hr"] / 3600.0
    h_c = SI["instrument_response_time_s"] * q_total_m3_s / result.csa_actual_m2
    assert _rel(result.control_height_m, h_c) < 1e-12

    # 控制高度 5.922 m > 容器总长 5.4+0.9 m → 退化为全容器总容积
    assert result.control_height_m > SI["length_m"]
    assert _rel(result.control_volume_m3, 15.268140296446397) < 1e-12
    assert _rel(result.residence_time_s, result.control_volume_m3 / q_total_m3_s) < 1e-12


# ---------------------------------------------------------------------------
# 差异登记守卫
# ---------------------------------------------------------------------------


def test_reference_c10_root_cause_notes_registered():
    note_ids = {n["id"] for n in DATA["root_cause_notes"]}
    assert note_ids == {
        "barrel_constant_0p15897_vs_0p1589873",
        "gas_mmscfd_standard_vs_actual_volume",
        "vmax_liquid_density_oil_vs_mixed",
        "csa_min_no_utilization_vs_0p85",
        "csa_actual_full_vs_vapor_space",
        "nozzle_id_formula_dimensional_defect",
        "control_single_height_vs_segmented_levels",
    }
    recorded_defects = {
        n["id"]: n["classification"]
        for n in DATA["root_cause_notes"]
        if "classification" in n
    }
    assert recorded_defects == {
        "gas_mmscfd_standard_vs_actual_volume": "FIXED_2026_12_29_DUAL_FIELD",
        "nozzle_id_formula_dimensional_defect": "FIXED_2026_12_29_IN_PLACE",
    }
    assert len(DATA["out_of_scope"]) >= 5
    # XLS 分段控制表的锚点值保留在 fixture 中
    segments = XLS["control_segments"]
    assert len(segments) == 6
    assert segments[0]["id"] == "LSHH_to_TOV"
    assert segments[-1]["id"] == "BOV_to_LALL"
