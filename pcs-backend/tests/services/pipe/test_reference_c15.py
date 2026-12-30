"""P6-6A Task 7：C-15 PIPE 持液率 vs Reference 真实算例 REF-CA-PR-016 对账测试。

数据源：sample/Process caculation from Reference/…/REF-CA-PR-016.xls（gitignored 只读）；
提取 dump：.superpowers/sdd/2026-09-27-p6-6a-reference-reconciliation/reference_dump/REF-CA-PR-016.json
fixture：tests/services/pipe/fixtures/reference_c15_holdup.json
（含 Reference 原始输入 cell 坐标、单位换算链、Ruling 4 mapping defect 登记、容差分级与放宽理由）

⚠️ **PLAN MAPPING DEFECT — Ruling 4**

XLS-PR-016 主体算法：Eaton 1967（湿气管线持液率经验式，参数 NLV/NGV/ND/NL/NE → RL）
                + Cunliffe 1978（slug catcher sizing，11 步法）。
PCS service `calc_beggs_brill_holdup`：Beggs-Brill 1973（H_L(0) + 倾角修正）
                + Mandhane 1975（流型图）+ Eaton-Flanning 1967（仅 Fr 范围校验）。

两套对'湿气管线持液率'目标物理量同数量级（XLS Eaton RL=0.1324 vs PCS h_L(0)≈0.1393，
QoM ratio 1.053），但**不同算法族不应预期严格数值相等**。本批对账范围收窄至：
  1. Input chain（VSG/VSL ft/s → m/s rel<1e-12，纯转换）；
  2. Sanity assertions（PCS service 返回合法结构：flow_pattern 枚举 / h_L ∈ (0,1) /
     Fr > 0 / formula_ref 键齐全 / 倾角 0 恒等）；
  3. OoM cross-validation（XLS Eaton RL=0.1324 ∈ PCS h_L(0) 区间 (0.01, 0.5)）。

Eaton's NLV/NGV/ND/NL/NE/RL 全 out_of_scope；Cunliffe slug catcher sizing 全 out_of_scope。

SPEC §5 分级：C-15 图版 5%（rel≤5e-2）；本批因 Ruling 4 mapping defect 不 assert 严格数值相等，
改用 OoM 区间断言覆盖图版 5% 容差（详见 fixture.root_cause_notes 'Ruling_4_*'）。

处置结论：全部通过，无 Ruling 1(a) 代码修复；root_cause_notes 登记 2 项
（Eaton vs Beggs-Brill 算法族映射缺陷 + ρ_V/μ_V XLS 未提供假设）+ out_of_scope 5 项
（Eaton NLV/NGV/ND/NL/NE / Eaton RL / Cunliffe slug catcher / 持液体积 / 倾角工况）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.pipe.eaton_cunliffe_service import (
    CunliffeSlugCatcherInput,
    EatonCunliffeInputError,
    EatonHoldupInput,
    calc_cunliffe_slug_catcher,
    calc_eaton_holdup,
)
from app.services.pipe.holdup_correlation import (
    BeggsBrillHoldupInput,
    calc_beggs_brill_holdup,
)

_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "reference_c15_holdup.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
_EC_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "reference_c15_eaton_cunliffe.json"
)
EC_REFERENCE = json.loads(_EC_FIXTURE_PATH.read_text(encoding="utf-8"))

# 单位换算常数（与 fixture.unit_conversion_factors 一致）
_FT_TO_M: float = 0.3048


def _case_ids() -> list[str]:
    return [c["id"] for c in REFERENCE["cases"]]


# ---------------------------------------------------------------------------
# 1) Input chain 验证（pure conversion，rel<1e-12）—— 不依赖 service
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", _case_ids())
def test_vsg_vsl_conversion_matches_xls(case_id: str) -> None:
    """XLS X20/X21 ft/s × 0.3048 m/ft 必须 bit-for-bit 复现 fixture.service_inputs.v_*。

    纯单位转换链（无算法介入），rel=1e-12 严格一致——防 fixture.service_inputs 中 m/s
    值非 XLS 原值（口径/单位漂移），属 tautology-proof。
    """
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    si = case["service_inputs"]
    xls = case["xls_inputs"]

    # VSG: X20 ft/s × 0.3048 m/ft → service_inputs.v_sg_m_s
    xls_vsg_ft = xls["X20_ft_per_s"]["value"]
    expected_vsg_m = xls_vsg_ft * _FT_TO_M
    assert si["v_sg_m_s"] == pytest.approx(expected_vsg_m, rel=1e-12), (
        f"{case_id}: v_sg_m_s={si['v_sg_m_s']!r} ≠ XLS X20×0.3048={expected_vsg_m!r}"
    )

    # VSL: X21 ft/s × 0.3048 m/ft → service_inputs.v_sl_m_s
    xls_vsl_ft = xls["X21_ft_per_s"]["value"]
    expected_vsl_m = xls_vsl_ft * _FT_TO_M
    assert si["v_sl_m_s"] == pytest.approx(expected_vsl_m, rel=1e-12), (
        f"{case_id}: v_sl_m_s={si['v_sl_m_s']!r} ≠ XLS X21×0.3048={expected_vsl_m!r}"
    )


# ---------------------------------------------------------------------------
# 2) Sanity assertions：PCS service 对 XLS 输入场景返回合法结构
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", _case_ids())
def test_beggs_brill_returns_valid_result_for_xls_scenario(case_id: str) -> None:
    """PCS service 对 XLS REF-PR-016 物理场景（湿气水平管）应返回合法结果结构。

    断言覆盖（不依赖数值精度）：
    - flow_pattern ∈ {SEGREGATED, INTERMITTENT, DISTRIBUTED, TRANSITION}
    - h_l_theta0 ∈ (0, 1) + h_l_theta ∈ (0, 1)
    - froude_number > 0
    - is_beggs_brill_valid ∈ {True, False}（XLS 场景 Fr≈30 > 10 → False）
    - formula_ref 含 4 键（mandhane_flow_pattern / beggs_brill_h_l /
      inclination_correction / eaton_flanning）
    - imperial_conversion is None（imperial_units=False）
    """
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    expected = case["expected"]
    result = calc_beggs_brill_holdup(BeggsBrillHoldupInput(**case["service_inputs"]))

    # flow_pattern 枚举断言
    assert result.flow_pattern in {
        "SEGREGATED", "INTERMITTENT", "DISTRIBUTED", "TRANSITION",
    }, f"{case_id}: 非法 flow_pattern={result.flow_pattern!r}"
    assert result.flow_pattern == expected["flow_pattern"], (
        f"{case_id}: flow_pattern={result.flow_pattern!r} ≠ 预期 {expected['flow_pattern']!r}"
    )

    # h_l_theta0 / h_l_theta ∈ (0, 1)
    assert 0.0 < result.h_l_theta0 < 1.0, (
        f"{case_id}: h_l_theta0={result.h_l_theta0!r} 越出 (0, 1)"
    )
    assert 0.0 < result.h_l_theta < 1.0, (
        f"{case_id}: h_l_theta={result.h_l_theta!r} 越出 (0, 1)"
    )

    # Fr > 0
    assert result.froude_number > 0.0, (
        f"{case_id}: froude_number={result.froude_number!r} ≤ 0"
    )

    # is_beggs_brill_valid 布尔（Fr≈30 > 10 → False，Eaton-Flanning 范围外）
    assert isinstance(result.is_beggs_brill_valid, bool), (
        f"{case_id}: is_beggs_brill_valid 非 bool: {type(result.is_beggs_brill_valid)}"
    )
    expected_valid = expected["is_beggs_brill_valid"]
    assert result.is_beggs_brill_valid is expected_valid, (
        f"{case_id}: is_beggs_brill_valid={result.is_beggs_brill_valid} "
        f"≠ 预期 {expected_valid}"
    )

    # formula_ref 含 4 键
    for k in expected["formula_ref_expected_keys"]:
        assert k in result.formula_ref, (
            f"{case_id}: formula_ref 缺键 {k!r}（实际 {sorted(result.formula_ref.keys())!r}）"
        )

    # imperial_conversion: imperial_units=False → None
    assert result.imperial_conversion is expected["imperial_conversion_expected"], (
        f"{case_id}: imperial_conversion={result.imperial_conversion!r} ≠ 预期 None"
    )


# ---------------------------------------------------------------------------
# 3) 倾角 0 恒等：h_L(θ=0) ≡ h_L(0)（exact）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", _case_ids())
def test_inclination_zero_identity(case_id: str) -> None:
    """XLS REF-PR-016 水平管工况（θ=0°）→ PCS h_L(θ) ≡ h_L(0)（exact 恒等）。

    service _beggs_brill_inclination_correction 对 |θ| < 1e-6° 走恒等分支
    (return h_l_theta0)。本 case pipe_inclination_deg=0.0 落在恒等分支。
    """
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    result = calc_beggs_brill_holdup(BeggsBrillHoldupInput(**case["service_inputs"]))

    assert result.h_l_theta == pytest.approx(result.h_l_theta0, rel=1e-15), (
        f"{case_id}: h_L(θ=0)={result.h_l_theta!r} ≠ h_L(0)={result.h_l_theta0!r}（倾角 0 应恒等）"
    )


# ---------------------------------------------------------------------------
# 4) OoM cross-validation：XLS Eaton RL ∈ PCS h_L(0) 区间
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", _case_ids())
def test_h_l_oom_cross_validation_eaton(case_id: str) -> None:
    """XLS Eaton RL=0.1324 与 PCS Beggs-Brill h_L(0) 应同数量级（OoM ratio ≈ 1）。

    Ruling 4 mapping defect——不 assert 严格数值相等。assert PCS h_L(0) ∈ (0.01, 0.5)，
    且 XLS Eaton RL=0.1324 落在该区间，证两套算法对'湿气管线持液率'目标物理量同数量级。
    """
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    result = calc_beggs_brill_holdup(BeggsBrillHoldupInput(**case["service_inputs"]))

    # PCS h_L(0) ∈ (0.01, 0.5) —— 工程合理 wet-gas holdup band
    assert 0.01 < result.h_l_theta0 < 0.5, (
        f"{case_id}: PCS h_L(0)={result.h_l_theta0!r} 越出 (0.01, 0.5) wet-gas band"
    )

    # XLS Eaton RL ∈ (0.01, 0.5) —— 同一 band 内（证同数量级）
    xls_eaton_RL = case["xls_tautology_expected"]["xls_eaton_RL"]
    band_lower = case["xls_tautology_expected"]["xls_eaton_RL_in_pcs_band_lower"]
    band_upper = case["xls_tautology_expected"]["xls_eaton_RL_in_pcs_band_upper"]
    assert band_lower < xls_eaton_RL < band_upper, (
        f"{case_id}: XLS Eaton RL={xls_eaton_RL!r} 越出 ({band_lower}, {band_upper}) band"
    )


# ---------------------------------------------------------------------------
# 5) Fr 数内部一致性（PCS 自检，不与 XLS 比）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", _case_ids())
def test_froude_number_consistency(case_id: str) -> None:
    """PCS Fr = V_m² / (g·D) 与输入应 rel=1e-2 一致（service 内部一致性自检）。

    XLS 不输出 Fr，无对账对象。rel=1e-2 是浮点精度门槛，不与 XLS 比。
    """
    case = next(c for c in REFERENCE["cases"] if c["id"] == case_id)
    si = case["service_inputs"]
    result = calc_beggs_brill_holdup(BeggsBrillHoldupInput(**si))

    # 独立手算 Fr
    g = 9.81
    v_m = si["v_sl_m_s"] + si["v_sg_m_s"]
    expected_fr = v_m**2 / (g * si["pipe_diameter_m"])
    assert result.froude_number == pytest.approx(expected_fr, rel=1e-2), (
        f"{case_id}: Fr={result.froude_number!r} ≠ 手算 {expected_fr!r}"
    )


# ---------------------------------------------------------------------------
# 6) 对账范围守卫：单 case 覆盖 + 5 out_of_scope 集合完整
# ---------------------------------------------------------------------------


def test_reference_c15_case_coverage_and_out_of_scope_ledger() -> None:
    """fixture 必须覆盖 XLS 全部 1 case（Calc sheet aggregate）。

    批 8 已补齐 Eaton 1967（含 NL/ND/NE/RL 与持液体积）及 Cunliffe 1978
    slug catcher sizing；原有 4 项 out_of_scope 已关闭，仅剩 XLS 未给出的
    倾斜管工况。
    """
    assert len(REFERENCE["cases"]) == 1
    case = REFERENCE["cases"][0]
    assert case["sheet"] == "Calc"
    assert case["id"] == "reference_pr016_wet_gas_horizontal"

    registered = {o["id"] for o in REFERENCE["out_of_scope"]}
    expected_ids = {"xls_inclined_pipe_cases"}
    assert registered == expected_ids, (
        f"out_of_scope 集合不符：已登记 {registered}，预期 {expected_ids}"
    )


# ---------------------------------------------------------------------------
# 7) Root-cause 登记守卫：Ruling 4 mapping defect + ρ_V/μ_V 假设必登记
# ---------------------------------------------------------------------------


def test_reference_c15_root_cause_notes_registered() -> None:
    """fixture.root_cause_notes 必须登记 2 项：Ruling 4 + ρ_V/μ_V 假设。

    Ruling 4（Eaton vs Beggs-Brill mapping defect）+ Ruling 1(b) 接口口径（XLS 不给 ρ_V/μ_V）
    ——非代码缺陷登记，仅防 fixture 演进时漂移。
    """
    registered = {n["id"] for n in REFERENCE["root_cause_notes"]}
    expected_ids = {
        "Ruling_4_mapping_defect_eaton_vs_beggs_brill",
        "rho_V_mu_V_assumed",
    }
    assert registered == expected_ids, (
        f"root_cause_notes 集合不符：已登记 {registered}，预期 {expected_ids}"
    )


# ---------------------------------------------------------------------------
# 8) fixture 结构守卫（基础健全性）
# ---------------------------------------------------------------------------


def test_reference_c15_fixture_structure_basics() -> None:
    """fixture JSON 顶层键健全性：source/mapping_defect/tolerance_policy/cases/
    root_cause_notes/out_of_scope 必齐；case 顶层键必齐。"""
    for k in (
        "source", "mapping_defect", "tolerance_policy",
        "cases", "root_cause_notes", "out_of_scope",
    ):
        assert k in REFERENCE, f"fixture 缺顶层键 {k!r}"
    assert "service" in REFERENCE["source"]
    assert len(REFERENCE["cases"]) == 1
    case = REFERENCE["cases"][0]
    for k in (
        "id",
        "sheet",
        "xls_inputs",
        "service_inputs",
        "input_assumptions",
        "expected",
        "xls_tautology_expected",
        "per_field_tolerance",
        "tolerance",
    ):
        assert k in case, f"case 缺顶层键 {k!r}"


# ---------------------------------------------------------------------------
# 9) 批 8：Eaton 1967 持液率逐项对账（NLV/NGV/ND/NL/NE → RL → holdup volume）
# ---------------------------------------------------------------------------


def test_eaton_holdup_matches_xls_all_fields() -> None:
    """Eaton 1967 参数与持液率/管存液体积逐项对账 WS-CA-PR-016 缓存值。"""
    eaton = EC_REFERENCE["eaton"]
    result = calc_eaton_holdup(EatonHoldupInput(**eaton["service_inputs"]))
    expected = eaton["expected"]
    rel = EC_REFERENCE["tolerance"]["rel"]

    for field in (
        "v_sg_ft_s",
        "v_sl_ft_s",
        "n_lv",
        "n_gv",
        "n_d",
        "n_l",
        "n_e",
        "liquid_holdup_fraction",
        "holdup_volume_m3",
    ):
        actual = getattr(result, field)
        assert actual == pytest.approx(expected[field], rel=rel), (
            f"eaton.{field}: {actual!r} ≠ XLS {expected[field]!r}"
        )

    assert result.ne_in_valid_range is expected["ne_in_valid_range"]
    assert result.ne_in_valid_range is True
    assert set(result.formula_ref) == {
        "eaton_parameters", "eaton_holdup", "holdup_volume",
    }


def test_eaton_holdup_invalid_ne_flagged() -> None:
    """NE 超出 0.006–0.7 经验范围时仍返回结果但 ne_in_valid_range=False。"""
    eaton = EC_REFERENCE["eaton"]
    inputs = dict(eaton["service_inputs"])
    # 大幅降低液量使 NLV→NE 远小于 0.006
    inputs["liquid_flow_m3_s"] = 1e-8
    result = calc_eaton_holdup(EatonHoldupInput(**inputs))
    assert 0 < result.n_e < 0.006
    assert result.ne_in_valid_range is False


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("pipe_diameter_m", 0.0),
        ("pipe_diameter_m", -1.0),
        ("pressure_kpa_abs", 0.0),
        ("base_pressure_kpa_abs", -1.0),
        ("gas_flow_m3_s", 0.0),
        ("liquid_flow_m3_s", -1.0),
        ("liquid_viscosity_pa_s", 0.0),
        ("liquid_density_kg_m3", 0.0),
        ("surface_tension_n_m", 0.0),
        ("pipe_length_m", 0.0),
    ],
)
def test_eaton_holdup_rejects_non_positive_inputs(
    field: str, bad_value: float,
) -> None:
    inputs = dict(EC_REFERENCE["eaton"]["service_inputs"])
    inputs[field] = bad_value
    with pytest.raises(EatonCunliffeInputError) as excinfo:
        calc_eaton_holdup(EatonHoldupInput(**inputs))
    assert excinfo.value.code == "EATON_CUNLIFFE_INPUT_ERROR"
    assert excinfo.value.status == 422
    assert field in str(excinfo.value)


def test_eaton_holdup_result_is_frozen() -> None:
    result = calc_eaton_holdup(
        EatonHoldupInput(**EC_REFERENCE["eaton"]["service_inputs"])
    )
    with pytest.raises(Exception):
        result.liquid_holdup_fraction = 0.5  # type: ignore[misc]


# ---------------------------------------------------------------------------
# 10) 批 8：Cunliffe 1978 slug catcher sizing 11 步逐项对账
# ---------------------------------------------------------------------------


def test_cunliffe_slug_catcher_matches_xls_all_fields() -> None:
    """Cunliffe 1978 全部中间量与最终液体积聚量逐项对账 WS-CA-PR-016。"""
    cunliffe = EC_REFERENCE["cunliffe"]
    result = calc_cunliffe_slug_catcher(
        CunliffeSlugCatcherInput(**cunliffe["service_inputs"])
    )
    rel = EC_REFERENCE["tolerance"]["rel"]

    for field, expected_value in cunliffe["expected"].items():
        actual = getattr(result, field)
        assert actual == pytest.approx(expected_value, rel=rel, abs=1e-12), (
            f"cunliffe.{field}: {actual!r} ≠ XLS {expected_value!r}"
        )
    assert len(cunliffe["expected"]) == 23
    assert set(result.formula_ref) == {
        "gas_conversion",
        "holdup_bbl",
        "rates_gor",
        "total_liquid",
        "residence_time",
        "incremental_flow",
        "transition_flow",
        "accumulation",
    }


def test_cunliffe_bbl_constant_is_xls_0_1589() -> None:
    """fixture 中 3305.12 m³ → 20800 bbl 整值证明使用 XLS 常数 0.1589。"""
    cunliffe = EC_REFERENCE["cunliffe"]
    result = calc_cunliffe_slug_catcher(
        CunliffeSlugCatcherInput(**cunliffe["service_inputs"])
    )
    assert result.initial_liquid_holdup_bbl == pytest.approx(20800.0, rel=1e-12)
    assert result.initial_condensate_rate_bbl_h == pytest.approx(400.0, rel=1e-12)


def test_cunliffe_with_nonzero_water_and_zero_max_outflow() -> None:
    """水流量非零时总液量 = 水 + 凝液；最大外输为 0 时积聚量 = 过渡期流量×停留时间。"""
    cunliffe = EC_REFERENCE["cunliffe"]
    inputs = dict(cunliffe["service_inputs"])
    inputs["initial_water_rate_m3_h"] = 5.0
    inputs["final_water_rate_m3_h"] = 7.5
    inputs["max_liquid_outflow_rate_m3_h"] = 0.0
    result = calc_cunliffe_slug_catcher(CunliffeSlugCatcherInput(**inputs))
    assert result.initial_total_liquid_rate_m3_h == pytest.approx(68.56)
    assert result.final_total_liquid_rate_m3_h == pytest.approx(115.56)
    assert result.initial_liquid_residence_time_h == pytest.approx(
        3305.12 / 68.56, rel=1e-12
    )
    assert result.liquid_accumulation_m3 == pytest.approx(
        result.transition_period_flowrate_m3_h
        * result.final_liquid_residence_time_h,
        rel=1e-12,
    )


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("initial_gas_flow_mm3_d", 0.0),
        ("final_gas_flow_mm3_d", -1.0),
        ("initial_liquid_holdup_m3", -1.0),
        ("final_liquid_holdup_m3", -1.0),
        ("initial_condensate_rate_m3_h", -1.0),
        ("final_condensate_rate_m3_h", -1.0),
        ("initial_water_rate_m3_h", -1.0),
        ("final_water_rate_m3_h", -1.0),
        ("max_liquid_outflow_rate_m3_h", -1.0),
    ],
)
def test_cunliffe_rejects_invalid_inputs(field: str, bad_value: float) -> None:
    inputs = dict(EC_REFERENCE["cunliffe"]["service_inputs"])
    inputs[field] = bad_value
    with pytest.raises(EatonCunliffeInputError) as excinfo:
        calc_cunliffe_slug_catcher(CunliffeSlugCatcherInput(**inputs))
    assert excinfo.value.code == "EATON_CUNLIFFE_INPUT_ERROR"
    assert excinfo.value.status == 422
    assert field in str(excinfo.value)


def test_cunliffe_rejects_zero_total_liquid_rate() -> None:
    inputs = dict(EC_REFERENCE["cunliffe"]["service_inputs"])
    inputs["initial_condensate_rate_m3_h"] = 0.0
    inputs["initial_water_rate_m3_h"] = 0.0
    with pytest.raises(EatonCunliffeInputError):
        calc_cunliffe_slug_catcher(CunliffeSlugCatcherInput(**inputs))


def test_cunliffe_result_is_frozen() -> None:
    result = calc_cunliffe_slug_catcher(
        CunliffeSlugCatcherInput(**EC_REFERENCE["cunliffe"]["service_inputs"])
    )
    with pytest.raises(Exception):
        result.liquid_accumulation_m3 = 0.0  # type: ignore[misc]
