"""P6-6A Task 12 + 2026-12-28 Worley 024 修订: C-20 PSV API 2000 7th 储罐通风 vs REF-CA-PR-024 对账。

数据源: REF-CA-PR-024.xls（gitignored 只读）; fixture:
tests/services/psv/fixtures/reference_c20_api2000.json

2026-12-28 修订（用户裁决 Worley 空气当量口径更准确）：
  - FIRE Q_W = 43192·F·A_wet^0.82 与 XLS F19 差 0.0185%（经验 1% 内）。
  - 新增 air_equivalent_nm3_h = 881.55·Q_W·F/(1000·L)·sqrt((T+273.15)/MW)：
    用 XLS Q_W 代入精确等于 F24=67259.06397059662 Nm³/h air；
    PCS Q_W 代入得 67246.60858837981（与 XLS 差 0.0185%）。
  - 旧 required_relief_rate_m3_h = Q_W×0.86 保留为 legacy 兼容字段，非空气当量。
  - 仍 OUT_OF_SCOPE：VACUUM / EMERGENCY（无 XLS 基准）、Pcrit（不适用）。

2026-12-29 批 2 修订（024 normal / thermal 全表补齐）：
  - 新服务 api2000_normal_venting_service：normal in/out (0.94 / 1.01 / 2.02)、
    thermal in (F34 阶梯 + Table 2B 四次最佳拟合 + Table 2B 表值)、thermal out
    (F36 闪点分类 + Table 2B D/E 列)、total normal venting = MAX(in, out)、
    润湿面积块（horizontal / vertical / sphere × 4 封头）。
  - 锚点：F29=470、F32=505、F34=183.487162086、F35=169、F37=101、F38=639；
    Awet=1148.64481397、端头 79.396 / 110.188 / 85.118 / 158.813、shell 414.851、
    球 55% 388.772。
  - out_of_scope 移除 normal / thermal / 润湿面积条目，仅保留 VACUUM/EMERGENCY
    与 Pcrit。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

_BACKEND_ROOT = Path(__file__).resolve().parents[3]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.psv.api2000_emergency_service import (  # noqa: E402
    Api2000ReliefInput,
    calc_api2000_relief_capacity,
)
from app.services.psv.api2000_normal_venting_service import (  # noqa: E402
    Api2000NormalVentingInput,
    Api2000NormalVentingInputError,
    Api2000WettedAreaInput,
    calc_api2000_normal_venting,
    calc_api2000_wetted_area,
)

_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "reference_c20_api2000.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))


def _build_input(case: dict) -> Api2000ReliefInput:
    """Build Api2000ReliefInput from case.service_inputs."""
    si = case["service_inputs"]
    return Api2000ReliefInput(
        tank_volume_m3=si["tank_volume_m3"],
        wetted_area_m2=si["wetted_area_m2"],
        design_pressure_kpa=si["design_pressure_kpa"],
        vacuum_pressure_kpa=si["vacuum_pressure_kpa"],
        fire_heat_input_w=si["fire_heat_input_w"],
        vessel_geometry=si["vessel_geometry"],
        environment_factor=si["environment_factor"],
        scenario=si["scenario"],
        imperial_units=si["imperial_units"],
        latent_heat_kj_kg=si.get("latent_heat_kj_kg"),
        relieving_temp_c=si.get("relieving_temp_c"),
        molecular_weight_g_mol=si.get("molecular_weight_g_mol"),
    )


# ============================================================================
# 1) Q_W — FIRE scenario direct overlap (经验 1% 容差, actual 0.0185%)
# ============================================================================


def test_fire_Q_W_matches_xls_F19_within_experience_1pct() -> None:
    """FIRE scenario Q_W = 43192·F·A^0.82 SI matches XLS F19 within 经验 1% per SPEC §5.

    XLS F19 = 13958413.732670628 W (XLS computes Q_W from API 2000 7th §3.4 SI formula).
    PCS service: Q_W = 43192 × 1.0 × 1148.6448139687682^0.82 = 13955828.84 W.
    Diff = 0.0185% — within 经验 1% 容差 per SPEC §5.

    This is the **DIRECT OVERLAP** field per Ruling 8 single scenario overlap.
    Q_W formula is identical in PCS ↔ XLS API 2000 7th §3.4 (imperial 21000·F·A_ft2^0.82
    × 0.293071 = 43192 SI strict conversion).
    """
    case = REFERENCE["cases"][0]
    si = case["service_inputs"]
    exp = case["expected"]

    # Hand-compute PCS Q_W from A_wet and F input
    A = si["wetted_area_m2"]
    F = si["environment_factor"]
    expected_Q_W_pcs = 43192.0 * F * (A ** 0.82)

    # Fixture expected value
    fixture_Q_W = exp["pcs_Q_W_expected_algebraic"]
    xls_Q_W = exp["xls_Q_W"]

    # Tautology: PCS hand-computation vs fixture expected (algebraic identity)
    # Note: rel=1e-10 (not 1e-12) to absorb JSON-stored value precision
    assert expected_Q_W_pcs == pytest.approx(fixture_Q_W, rel=1e-10), (
        f"手算 Q_W={expected_Q_W_pcs!r} ≠ fixture Q_W={fixture_Q_W!r}"
    )

    # PCS service call
    inp = _build_input(case)
    result = calc_api2000_relief_capacity(inp)

    # 1) Q_W matches PCS algebraic identity EXACT (rel=1e-10 to absorb JSON precision)
    assert result.required_relief_rate_w == pytest.approx(expected_Q_W_pcs, rel=1e-10), (
        f"PCS Q_W={result.required_relief_rate_w!r} ≠ FIRE formula={expected_Q_W_pcs!r}"
    )

    # 2) Q_W matches XLS F19 within 经验 1% (actual 0.0185% diff — Ruling 8 direct overlap)
    rel_diff = abs(result.required_relief_rate_w - xls_Q_W) / xls_Q_W
    assert rel_diff <= 0.01, (
        f"PCS Q_W={result.required_relief_rate_w!r} vs XLS F19={xls_Q_W!r}"
        f" rel_diff={rel_diff:.4%} > 经验 1% 容差 per SPEC §5"
    )

    # 3) Q_W ≈ 1.4e7 W — physical sanity (large tank fire venting requires ~MW heat removal)
    assert 1e7 < result.required_relief_rate_w < 2e7, (
        f"Q_W={result.required_relief_rate_w!r} 不在 (1e7, 2e7) W 物理范围"
    )


# ============================================================================
# 2) air_equivalent_nm3_h — 已对账 XLS F24；legacy m3_h 保留兼容
# ============================================================================


def test_air_equivalent_matches_xls_F24_and_legacy_field_preserved() -> None:
    """Worley F24 空气当量公式已实现为 air_equivalent_nm3_h，旧字段保留为 legacy。

    XLS F24 = 881.55·Q_W·F/(1000·L)·sqrt((T+273.15)/MW)
            = 67259.06397059662 Nm³/h air（用 XLS F19 的 Q_W 代入，恒等式 rel≤1e-9）。
    PCS service 用自身 Q_W=13955828.841238646（与 XLS 差 0.0185%）得到
    air_equivalent_nm3_h=67246.60858837981，与 XLS F24 相对差 0.0185%（经验 1% 内）。
    旧 required_relief_rate_m3_h=Q_W×0.86 保留旧值，但非空气当量。
    """
    case = REFERENCE["cases"][0]
    si = case["service_inputs"]
    exp = case["expected"]

    # 1) XLS F24 公式恒等式（用 XLS Q_W）
    xls_air = (
        881.55 * exp["xls_Q_W"] * si["environment_factor"]
        / (1000.0 * si["latent_heat_kj_kg"])
        * math.sqrt(
            (si["relieving_temp_c"] + 273.15) / si["molecular_weight_g_mol"]
        )
    )
    assert xls_air == pytest.approx(exp["xls_Q_m3_h_air"], rel=1e-9)

    # 2) PCS service 输出 air_equivalent_nm3_h
    inp = _build_input(case)
    result = calc_api2000_relief_capacity(inp)
    assert result.air_equivalent_nm3_h is not None
    assert result.air_equivalent_nm3_h == pytest.approx(
        exp["pcs_air_equivalent_expected"], rel=1e-10
    )
    rel_diff = abs(result.air_equivalent_nm3_h - exp["xls_Q_m3_h_air"]) / exp["xls_Q_m3_h_air"]
    assert rel_diff <= 0.01

    # 3) legacy 字段保留旧口径 Q_W×0.86，非空气当量
    expected_legacy = (
        43192.0 * si["environment_factor"]
        * (si["wetted_area_m2"] ** 0.82) * 0.86
    )
    assert result.required_relief_rate_m3_h == pytest.approx(
        expected_legacy, rel=1e-10
    )
    assert result.required_relief_rate_m3_h > 100 * result.air_equivalent_nm3_h

    # 4) formula_ref 登记空气当量公式
    assert "881.55" in result.formula_ref["air_equivalent_formula"]


# ============================================================================
# 3) scenario_used — EXACT string 'FIRE'
# ============================================================================


def test_scenario_used_matches_FIRE() -> None:
    """scenario_used = 'FIRE' — EXACT string match (Ruling 8 single scenario overlap).

    PCS service sets scenario_used = inp.scenario; input scenario = 'FIRE'.
    XLS REF-PR-024 'Emergency Venting' block (C10) corresponds to PCS FIRE scenario.
    """
    case = REFERENCE["cases"][0]

    inp = _build_input(case)
    result = calc_api2000_relief_capacity(inp)

    # 1) scenario_used EXACT match 'FIRE'
    assert result.scenario_used == "FIRE", (
        f"scenario_used={result.scenario_used!r} 应 'FIRE' (Ruling 8 single scenario overlap)"
    )

    # 2) scenario_used is a string
    assert isinstance(result.scenario_used, str), (
        f"scenario_used type={type(result.scenario_used).__name__} 应 str"
    )


# ============================================================================
# 4) formula_used — EXACT non-empty string containing '43192' + 'API 2000'
# ============================================================================


def test_formula_used_non_empty_and_contains_43192_api2000() -> None:
    """formula_used non-empty string containing '43192' + 'API 2000 7th §3.4 SI'.

    PCS service formula_used for FIRE scenario: 'Q(W) = 43192·F·A^0.82 [API 2000 7th §3.4 SI]'.
    XLS uses identical formula (API 2000 7th §3.4 imperial→SI strict conversion).
    """
    case = REFERENCE["cases"][0]

    inp = _build_input(case)
    result = calc_api2000_relief_capacity(inp)

    # 1) formula_used is non-empty string
    assert isinstance(result.formula_used, str), (
        f"formula_used type={type(result.formula_used).__name__} 应 str"
    )
    assert len(result.formula_used) > 0, (
        f"formula_used={result.formula_used!r} 空字符串"
    )

    # 2) formula_used contains '43192' (SI coefficient)
    assert "43192" in result.formula_used, (
        f"formula_used={result.formula_used!r} 应包含 '43192' (SI coefficient)"
    )

    # 3) formula_used contains 'API 2000'
    assert "API 2000" in result.formula_used, (
        f"formula_used={result.formula_used!r} 应包含 'API 2000'"
    )

    # 4) formula_used contains 'A^0.82' (FIRE formula exponent)
    assert "0.82" in result.formula_used, (
        f"formula_used={result.formula_used!r} 应包含 '0.82' (FIRE exponent)"
    )


# ============================================================================
# 5) Service structure sanity + formula_ref + Ruling 8 registration
# ============================================================================


def test_service_returns_valid_result_for_xls_api2000_fire_scenario() -> None:
    """PCS service 对 XLS REF-PR-024 物理场景 (API 2000 FIRE) 应返回合法结果。

    Sanity assertions (independent of value precision — Ruling 8 single scenario overlap):
      - required_relief_rate_w > 0 (FIRE formula)
      - required_relief_rate_m3_h > 0 (FIRE formula × 0.86)
      - scenario_used = 'FIRE'
      - formula_used contains '43192' + 'API 2000'
      - imperial_conversion = None (imperial_units=False)
      - formula_ref keys: fire/vacuum/emergency/wetted_area_source
      - formula_ref.fire_formula 包含 '43192'
      - 不抛异常 (F2 validation passes: V>0, A≥0, P≥0, F∈[0,1])
    """
    case = REFERENCE["cases"][0]

    inp = _build_input(case)

    # 不抛异常
    result = calc_api2000_relief_capacity(inp)

    # Q_W > 0 (FIRE formula)
    assert result.required_relief_rate_w > 0.0, (
        f"Q_W={result.required_relief_rate_w!r} 应 > 0 (FIRE formula)"
    )
    assert math.isfinite(result.required_relief_rate_w), (
        f"Q_W={result.required_relief_rate_w!r} 不应 inf"
    )

    # Q_m3_h > 0 (Q_W × 0.86)
    assert result.required_relief_rate_m3_h > 0.0, (
        f"Q_m3_h={result.required_relief_rate_m3_h!r} 应 > 0"
    )
    assert math.isfinite(result.required_relief_rate_m3_h), (
        f"Q_m3_h={result.required_relief_rate_m3_h!r} 不应 inf"
    )

    # scenario_used = 'FIRE'
    assert result.scenario_used == "FIRE"

    # formula_used contains '43192' + 'API 2000'
    assert "43192" in result.formula_used
    assert "API 2000" in result.formula_used

    # imperial_conversion = None (imperial_units=False)
    assert result.imperial_conversion is None, (
        f"imperial_conversion={result.imperial_conversion!r} (imperial_units=False 应 None)"
    )

    # formula_ref keys
    formula_ref = result.formula_ref
    for key in (
        "fire_formula",
        "vacuum_formula",
        "emergency_formula",
        "wetted_area_source",
    ):
        assert key in formula_ref, f"formula_ref 缺键 {key!r}"

    # formula_ref.fire_formula 包含 '43192'
    assert "43192" in formula_ref["fire_formula"], (
        f"formula_ref.fire_formula={formula_ref['fire_formula']!r} 应包含 '43192'"
    )

    # formula_ref.wetted_area_source 提到 inp.wetted_area_m2 (因为 vessel_geometry=None)
    assert "wetted_area_m2" in formula_ref["wetted_area_source"].lower() or (
        "inp.wetted_area_m2" in formula_ref["wetted_area_source"]
    ), (
        f"formula_ref.wetted_area_source={formula_ref['wetted_area_source']!r} "
        f"应提到 inp.wetted_area_m2 (因为 vessel_geometry=None)"
    )


# ============================================================================
# 6) Ruling 8 registration: mapping_defect + root_cause_notes + out_of_scope 必齐
# ============================================================================


def test_reference_c20_root_cause_notes_registered() -> None:
    """fixture.root_cause_notes 必须登记 11 项 (Ruling 8 + 10 子项)."""
    registered = {n["id"] for n in REFERENCE["root_cause_notes"]}
    expected_ids = {
        "Ruling_8_single_scenario_overlap_air_equivalent_reconciled_2026_12_28",
        "xls_normal_venting_F38_639_Nm3h_air_delegates_to_breathing_valve_service",
        "xls_thermal_venting_F34_F36_best_fit_curve",
        "xls_max_outflow_inflow_F28_F30_normal_venting",
        "xls_tank_capacity_F33_normal_venting_input",
        "xls_flash_or_boiling_point_F31_P42_P43",
        "xls_wetted_area_computation_P8_S28",
        "xls_head_type_table_Q24_S28",
        "xls_multiple_scenarios_fire_vacuum_emergency",
        "xls_elevation_F14_liquid_level_implied_in_wetted_area",
        "xls_pcrit_critical_flow_not_applicable_to_api2000",
    }
    assert registered == expected_ids, (
        f"root_cause_notes 集合不符: 已登记 {registered}, 预期 {expected_ids}"
    )


def test_reference_c20_out_of_scope_ledger_complete() -> None:
    """fixture.out_of_scope 登记 2 项（normal/thermal/润湿面积批 2 已覆盖）."""
    registered = {o["id"] for o in REFERENCE["out_of_scope"]}
    expected_ids = {
        "xls_multiple_scenarios_vacuum_emergency_thermal",
        "xls_pcrit_critical_flow_not_in_api2000_scope",
    }
    assert registered == expected_ids, (
        f"out_of_scope 集合不符: 已登记 {registered}, 预期 {expected_ids}"
    )


def test_reference_c20_ruling_8_registration_complete() -> None:
    """Ruling 8 三层注册一致性：空气当量已对账，legacy 字段与单工况重叠仍登记。"""
    ruling_id = "Ruling_8_single_scenario_overlap_air_equivalent_reconciled_2026_12_28"
    assert REFERENCE["mapping_defect"]["ruling_id"] == ruling_id

    primary_note = next(
        n for n in REFERENCE["root_cause_notes"] if n["id"] == ruling_id
    )
    finding_lower = primary_note["finding"].lower()
    assert "single scenario" in finding_lower or "fire" in finding_lower
    assert "air-equivalent" in finding_lower or "air equivalent" in finding_lower
    assert "0.0185%" in finding_lower or "经验 1%" in finding_lower

    oos_ids = {o["id"] for o in REFERENCE["out_of_scope"]}
    assert "xls_Q_m3_h_air_equivalent_conversion_F24_67259" not in oos_ids

    impl = REFERENCE["mapping_defect"]["implication"].lower()
    assert "air_equivalent_nm3_h" in impl or "air-equivalent" in impl
    assert "legacy" in impl
    assert "single scenario" in impl or "fire" in impl


def test_reference_c20_fixture_structure_basics() -> None:
    """fixture JSON 顶层键健全性: source/mapping_defect/tolerance_policy/unit_conversion_factors/
    xls_workbook/cases/root_cause_notes/out_of_scope 必齐; case 顶层键必齐。"""
    for k in (
        "source",
        "mapping_defect",
        "tolerance_policy",
        "unit_conversion_factors",
        "normal_thermal",
        "wetted_area",
        "xls_workbook",
        "cases",
        "root_cause_notes",
        "out_of_scope",
    ):
        assert k in REFERENCE, f"fixture 缺顶层键 {k!r}"
    assert "service" in REFERENCE["source"]
    assert "ruling_id" in REFERENCE["mapping_defect"]
    _ruling_id_ck = (
        "Ruling_8_single_scenario_overlap_air_equivalent_reconciled_2026_12_28"
    )
    assert REFERENCE["mapping_defect"]["ruling_id"] == _ruling_id_ck
    assert len(REFERENCE["cases"]) == 1, (
        f"cases={len(REFERENCE['cases'])} (XLS REF-PR-024 是 single case)"
    )

    # unit_conversion_factors 必含 3 项 + xls_unit_check_* 多项
    ucf = REFERENCE["unit_conversion_factors"]
    for k in (
        "mm_to_m",
        "bar_to_kpa",
        "kj_per_kg_to_j_per_kg",
        "xls_unit_check_F11",
        "xls_unit_check_F12",
        "xls_unit_check_F17",
        "xls_unit_check_F18",
        "xls_unit_check_F19",
        "xls_unit_check_F24",
        "xls_unit_check_F33",
    ):
        assert k in ucf, f"unit_conversion_factors 缺键 {k!r}"

    # single case 顶层键必齐
    case = REFERENCE["cases"][0]
    for k in (
        "id",
        "sheet",
        "xls_inputs",
        "xls_outputs",
        "service_inputs",
        "input_assumptions",
        "expected",
        "per_field_tolerance",
        "tolerance",
    ):
        assert k in case, f"case 缺顶层键 {k!r}"

# ============================================================================
# 7) 2026-12-29 批 2：normal / thermal 全表（F28–F38）
# ============================================================================


def test_normal_thermal_matches_xls_F29_F32_F34_F35_F37_F38() -> None:
    """XLS Calculation Sheet F28–F38 与 calc_api2000_normal_venting 逐字段对账。

    F29 = 0.94×F28 = 470；F32 = 1.01×F30 = 505；F34 = 四次最佳拟合 183.487；
    F35 选表值 169；F37 选表值（闪点>37.8°C 列）101；F38 = MAX(169+470, 101+505)
    = 639；basis = inbreathing。
    """
    block = REFERENCE["normal_thermal"]
    inp = Api2000NormalVentingInput(**block["service_inputs"])
    result = calc_api2000_normal_venting(inp)
    exp = block["expected"]

    assert result.normal_inbreathing_m3_h == pytest.approx(
        exp["normal_inbreathing_m3_h"], rel=1e-9
    )
    assert result.normal_outbreathing_m3_h == pytest.approx(
        exp["normal_outbreathing_m3_h"], rel=1e-9
    )
    assert result.thermal_inbreathing_m3_h == pytest.approx(
        exp["thermal_inbreathing_m3_h"], rel=1e-9
    )
    assert result.thermal_inbreathing_table_m3_h == pytest.approx(
        exp["thermal_inbreathing_table_m3_h"], rel=1e-9
    )
    assert result.thermal_inbreathing_best_fit_m3_h == pytest.approx(
        exp["thermal_inbreathing_best_fit_m3_h"], rel=1e-9
    )
    assert result.thermal_inbreathing_selected_m3_h == pytest.approx(
        exp["thermal_inbreathing_selected_m3_h"], rel=1e-9
    )
    assert result.thermal_outbreathing_m3_h is None
    assert result.thermal_outbreathing_table_m3_h == pytest.approx(
        exp["thermal_outbreathing_table_m3_h"], rel=1e-9
    )
    assert result.thermal_outbreathing_selected_m3_h == pytest.approx(
        exp["thermal_outbreathing_selected_m3_h"], rel=1e-9
    )
    assert result.total_normal_inbreathing_m3_h == pytest.approx(
        exp["total_normal_inbreathing_m3_h"], rel=1e-9
    )
    assert result.total_normal_outbreathing_m3_h == pytest.approx(
        exp["total_normal_outbreathing_m3_h"], rel=1e-9
    )
    assert result.total_normal_venting_m3_h == pytest.approx(
        exp["total_normal_venting_m3_h"], rel=1e-9
    )
    assert result.total_normal_venting_basis == exp["total_normal_venting_basis"]

    # fixture XLS 输出锚点
    xls = block["xls_outputs"]
    assert result.total_normal_venting_m3_h == pytest.approx(
        xls["F38_total_normal_venting_Nm3h"], rel=1e-9
    )
    for key in (
        "normal_inbreathing",
        "normal_outbreathing",
        "thermal_inbreathing",
        "thermal_outbreathing",
        "total_normal_venting",
    ):
        assert key in result.formula_ref


def test_normal_thermal_best_fit_and_step_anchors() -> None:
    """F34 阶梯 ≤200 与四次最佳拟合锚点；Table 2B 27 档含 3180 断点。"""
    anchors = REFERENCE["normal_thermal"]["best_fit_polynomial_anchors"]
    steps = REFERENCE["normal_thermal"]["f34_step_strap_anchors"]

    # 0 m³：最佳拟合列 = -10.3799049662，F34 阶梯 = 1.69
    r0 = calc_api2000_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=0.0,
            max_liquid_outflow_m3_h=0.0,
            max_liquid_inflow_m3_h=0.0,
        )
    )
    assert r0.thermal_inbreathing_best_fit_m3_h == pytest.approx(
        anchors["capacity_0_m3"], rel=1e-9
    )
    assert r0.thermal_inbreathing_m3_h == pytest.approx(steps["10_m3"], rel=1e-9)

    for cap, key in ((10.0, "10_m3"), (20.0, "20_m3"), (100.0, "100_m3"), (200.0, "200_m3")):
        r = calc_api2000_normal_venting(
            Api2000NormalVentingInput(
                tank_capacity_m3=cap,
                max_liquid_outflow_m3_h=0.0,
                max_liquid_inflow_m3_h=0.0,
            )
        )
        assert r.thermal_inbreathing_m3_h == pytest.approx(steps[key], rel=1e-9)

    # 1000 m³：最佳拟合 183.48716208573154
    r1000 = calc_api2000_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=1000.0,
            max_liquid_outflow_m3_h=0.0,
            max_liquid_inflow_m3_h=0.0,
        )
    )
    assert r1000.thermal_inbreathing_best_fit_m3_h == pytest.approx(
        anchors["capacity_1000_m3"], rel=1e-9
    )

    # Table 2B 27 档 + 3180 m³ 断点
    summary = REFERENCE["normal_thermal"]["table_2b_summary"]
    rows_1000 = summary["capacity_1000_m3"]
    assert r1000.thermal_inbreathing_table_m3_h == pytest.approx(
        rows_1000["inbreathing_table_nm3_h"], rel=1e-9
    )
    assert r1000.thermal_outbreathing_table_m3_h == pytest.approx(
        rows_1000["outbreathing_fp_gt_37p8_table_nm3_h"], rel=1e-9
    )

    r3180 = calc_api2000_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=3180.0,
            max_liquid_outflow_m3_h=0.0,
            max_liquid_inflow_m3_h=0.0,
        )
    )
    rows_3180 = summary["capacity_3180_m3"]
    assert r3180.thermal_inbreathing_best_fit_m3_h == pytest.approx(
        rows_3180["inbreathing_best_fit_nm3_h"], rel=1e-9
    )
    assert r3180.thermal_outbreathing_table_m3_h == pytest.approx(
        rows_3180["outbreathing_fp_gt_37p8_table_nm3_h"], rel=1e-9
    )


def test_normal_thermal_flash_point_below_37p8_uses_2p02() -> None:
    """FPBP=2（闪点<37.8°C）: normal out=2.02×流入，F36=F34，表列 E=B，basis=out。"""
    result = calc_api2000_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=1000.0,
            max_liquid_outflow_m3_h=500.0,
            max_liquid_inflow_m3_h=500.0,
            flash_point_above_37p8_c=False,
        )
    )
    assert result.normal_outbreathing_m3_h == pytest.approx(2.02 * 500.0, rel=1e-12)
    assert result.thermal_outbreathing_m3_h == pytest.approx(
        result.thermal_inbreathing_m3_h, rel=1e-12
    )
    assert result.thermal_outbreathing_table_m3_h == pytest.approx(
        result.thermal_inbreathing_table_m3_h, rel=1e-12
    )
    assert result.total_normal_outbreathing_m3_h == pytest.approx(
        1010.0 + 169.0, rel=1e-9
    )
    assert result.total_normal_venting_m3_h == pytest.approx(1179.0, rel=1e-9)
    assert result.total_normal_venting_basis == "outbreathing"


def test_normal_thermal_selected_overrides() -> None:
    """用户选定值（XLS F35/F37）覆盖表值并参与 F38。"""
    result = calc_api2000_normal_venting(
        Api2000NormalVentingInput(
            tank_capacity_m3=1000.0,
            max_liquid_outflow_m3_h=500.0,
            max_liquid_inflow_m3_h=500.0,
            flash_point_above_37p8_c=True,
            thermal_inbreathing_selected_m3_h=169.0,
            thermal_outbreathing_selected_m3_h=101.0,
        )
    )
    assert result.thermal_inbreathing_selected_m3_h == 169.0
    assert result.thermal_outbreathing_selected_m3_h == 101.0
    assert result.total_normal_venting_m3_h == pytest.approx(639.0, rel=1e-9)


def test_normal_thermal_input_validation() -> None:
    """负容量 / 负流量 / 负选定值 → Api2000NormalVentingInputError (422)。"""
    bad_inputs = [
        Api2000NormalVentingInput(-1.0, 0.0, 0.0),
        Api2000NormalVentingInput(100.0, -1.0, 0.0),
        Api2000NormalVentingInput(100.0, 0.0, -1.0),
        Api2000NormalVentingInput(
            100.0, 0.0, 0.0, thermal_inbreathing_selected_m3_h=-1.0
        ),
        Api2000NormalVentingInput(
            100.0, 0.0, 0.0, thermal_outbreathing_selected_m3_h=-1.0
        ),
    ]
    for inp in bad_inputs:
        with pytest.raises(Api2000NormalVentingInputError):
            calc_api2000_normal_venting(inp)


# ============================================================================
# 8) 2026-12-29 批 2：润湿面积块（horizontal / vertical / sphere）
# ============================================================================


def test_wetted_area_horizontal_matches_xls_F18_and_head_table() -> None:
    """卧式罐 H=5000/Ø15000/L=25000: F18=T22=1148.6448；四封头端头 S25–S28。"""
    block = REFERENCE["wetted_area"]
    xls = block["xls_outputs"]
    base_inputs = block["service_inputs"]

    result = calc_api2000_wetted_area(Api2000WettedAreaInput(**base_inputs))
    assert result.wetted_area_m2 == pytest.approx(
        xls["T22_horizontal_wetted_m2"], rel=1e-9
    )
    assert result.wetted_area_m2 == pytest.approx(1148.6448139687682, rel=1e-9)
    assert result.shell_wetted_area_m2 == pytest.approx(
        xls["R16_shell_m2"], rel=1e-9
    )
    assert result.total_75pct_m2 == pytest.approx(
        xls["R20_75pct_total_m2"], rel=1e-9
    )
    assert result.head_wetted_area_m2 == pytest.approx(
        xls["S25_flat_head_m2"], rel=1e-9
    )
    assert result.wetted_to_9140_m2 == pytest.approx(
        414.85098651589783 + 79.3960047113421, rel=1e-9
    )
    assert result.method == "75% of total surface area"

    head_cases = (
        ("FLAT", xls["S25_flat_head_m2"]),
        ("SEMI_ELLIPSOIDAL", xls["S26_semi_ellipsoidal_head_m2"]),
        ("TORISPHERICAL", xls["S27_torispherical_head_m2"]),
        ("HEMISPHERICAL", xls["S28_hemispherical_head_m2"]),
    )
    for head_type, expected_head in head_cases:
        params = dict(base_inputs)
        params["head_type"] = head_type
        r = calc_api2000_wetted_area(Api2000WettedAreaInput(**params))
        assert r.head_wetted_area_m2 == pytest.approx(expected_head, rel=1e-9), (
            f"head_type={head_type}"
        )
        # 三种非平封头的 75% 总表面积均应超过 9140 高度内表面积
        assert r.wetted_area_m2 == pytest.approx(0.75 * (
            math.pi * 15000.0 * 25000.0 / 1e6
            + 2.0 * (
                math.pi * (15000.0 / 1000.0) ** 2 / 4.0
                if head_type == "FLAT"
                else (
                    math.pi / 2.0 * (15000.0 / 1000.0) ** 2
                    if head_type == "HEMISPHERICAL"
                    else {
                        "SEMI_ELLIPSOIDAL": 1.09,
                        "TORISPHERICAL": 0.842,
                    }[head_type] * (15000.0 / 1000.0) ** 2
                )
            )
        ), rel=1e-9)


def test_wetted_area_vertical_and_sphere_anchors() -> None:
    """立式 Y15 与球形 AC15/AC16/AE18 锚点。"""
    block = REFERENCE["wetted_area"]
    xls = block["xls_outputs"]

    vertical = calc_api2000_wetted_area(
        Api2000WettedAreaInput(
            tank_type="VERTICAL",
            diameter_mm=15000.0,
            shell_length_mm=25000.0,
            elevation_mm=5000.0,
            base_exposed_pct=0.0,
        )
    )
    # tan+H=30000 >= 9140 → π·D·(9140-H)/1e6
    assert vertical.wetted_area_m2 == pytest.approx(
        math.pi * 15000.0 * (9140.0 - 5000.0) / 1e6, rel=1e-12
    )
    assert vertical.wetted_area_m2 == pytest.approx(195.09290378792616, rel=1e-9)

    sphere = calc_api2000_wetted_area(
        Api2000WettedAreaInput(
            tank_type="SPHERE",
            diameter_mm=15000.0,
            shell_length_mm=0.0,
            elevation_mm=5000.0,
        )
    )
    assert sphere.sphere_55pct_m2 == pytest.approx(
        xls["AC16_sphere_55pct_m2"], rel=1e-9
    )
    assert sphere.wetted_to_9140_m2 == pytest.approx(
        xls["AC15_sphere_to_9140_m2"], rel=1e-9
    )
    assert sphere.wetted_area_m2 == pytest.approx(
        xls["AE18_sphere_wetted_m2"], rel=1e-9
    )
    assert sphere.method == "55% of total surface area"

    # 球体完全在 9140 mm 以内 → AC15 = π·(diam/1000)²
    sphere_low = calc_api2000_wetted_area(
        Api2000WettedAreaInput(
            tank_type="SPHERE",
            diameter_mm=5000.0,
            shell_length_mm=0.0,
            elevation_mm=0.0,
        )
    )
    assert sphere_low.wetted_to_9140_m2 == pytest.approx(
        math.pi * 5.0**2, rel=1e-12
    )
    assert sphere_low.sphere_55pct_m2 == pytest.approx(0.55 * math.pi * 5.0**2, rel=1e-12)
    assert sphere_low.wetted_area_m2 == pytest.approx(math.pi * 5.0**2, rel=1e-12)
    assert sphere_low.method == "surface area to 9140 mm above grade"


def test_wetted_area_input_validation() -> None:
    """非法几何输入 → Api2000NormalVentingInputError (422)。"""
    bad_inputs = [
        Api2000WettedAreaInput("HORIZONTAL", 0.0, 1000.0, 0.0),
        Api2000WettedAreaInput("HORIZONTAL", 1000.0, 0.0, 0.0),
        Api2000WettedAreaInput("VERTICAL", 1000.0, 1000.0, -1.0),
        Api2000WettedAreaInput("VERTICAL", 1000.0, 1000.0, 0.0, base_exposed_pct=101.0),
    ]
    for inp in bad_inputs:
        with pytest.raises(Api2000NormalVentingInputError):
            calc_api2000_wetted_area(inp)
    # 球罐不需要 shell_length
    ok_sphere = calc_api2000_wetted_area(
        Api2000WettedAreaInput("SPHERE", 5000.0, 0.0, 0.0)
    )
    assert ok_sphere.wetted_area_m2 > 0
