"""HG/T 20570.2-95 §7 事故工况泄放量计算（除外部火灾外）。

覆盖条款：
- §7.0.1 阀门误关闭（出口关闭按最大正常流量；两端关闭按液体膨胀式 7.0.1）
- §7.0.2 循环水故障（进入塔顶冷凝器的最大蒸汽量）
- §7.0.3 电力故障（回流泵停按事故蒸汽量；无百叶空冷器按正常最大蒸汽量 75%）
- §7.0.4 不凝气积累（同 7.0.2 最大蒸汽量）
- §7.0.5 控制阀故障（出口全闭取最大正常流量；入口全开气相式 7.0.5；液相全开
  流量减正常流量，全开流量按 IEC 60534-2-1 液体公式并加 10% 裕量）
- §7.0.6 过度热量输入（液体按 7.0.1 膨胀式；蒸发按 Q/h_fg 热量衡算）
- §7.0.7 易挥发物料进入高温系统（应设爆破片，不适用安全阀计算）
- §7.0.8 换热器管破裂（低压侧设计压力 < 2/3 高压侧为触发条件；液相式 7.0.8，
  取计算值与高压侧正常流量较小值；气相按可压缩孔口临界/亚临界式）
- §7.0.9 化学反应失控（应设爆破片；仅专利方提供经验证动力学关联式且经
  专利所有者和建设方同意时可按动力学推算泄放量）

所有计算均不提供任意手填 W：需要工艺流量的场景要求输入明确的工艺参数，
并保留公式来源与告警。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from app.services.psv.other_cases_service import (
    OtherCaseFormulaRef,
    PsvOtherCaseInputError,
    StandardCode,
    ThermalExpansionInput,
    calc_thermal_expansion_case,
)

_R_GAS = 8.314462618


def _hg_ref(clause: str) -> OtherCaseFormulaRef:
    return OtherCaseFormulaRef(standard="HG_T_20570.2", version="1995", clause=clause)


@dataclass(frozen=True)
class ScenarioReliefResult:
    relief_mass_flow_kgs: float
    relief_volume_flow_m3s: float
    formula_ref: OtherCaseFormulaRef
    rho_L_kg_m3: float | None = None
    warnings: tuple[str, ...] = ()


class PsvRuptureDiscRequiredError(PsvOtherCaseInputError):
    """标准要求设置爆破片，不适用安全阀泄放量计算（422）。"""

    code = "PSV_RUPTURE_DISC_REQUIRED"


class PsvScenarioApplicabilityError(PsvOtherCaseInputError):
    """工况触发条件不满足（422）。"""

    code = "PSV_SCENARIO_NOT_APPLICABLE"


def _validate_positive(name: str, value: float | None) -> float:
    if value is None:
        raise PsvOtherCaseInputError(f"{name} 必填")
    if value <= 0:
        raise PsvOtherCaseInputError(f"{name}={value} 必须 > 0")
    return value


def _validate_non_negative(name: str, value: float | None) -> float:
    if value is None:
        raise PsvOtherCaseInputError(f"{name} 必填")
    if value < 0:
        raise PsvOtherCaseInputError(f"{name}={value} 不能为负")
    return value


def _resolve_liquid_density(
    *,
    rho_kg_m3: float | None = None,
    rho_L_kg_m3: float | None = None,
    relative_density: float | None = None,
) -> float:
    rho = rho_L_kg_m3 if rho_L_kg_m3 is not None else rho_kg_m3
    if relative_density is not None and relative_density <= 0:
        raise PsvOtherCaseInputError(
            f"relative_density={relative_density} 必须 > 0"
        )
    if rho is not None and rho <= 0:
        raise PsvOtherCaseInputError(f"rho_L_kg_m3={rho} 必须 > 0")
    if rho is None and relative_density is None:
        raise PsvOtherCaseInputError("rho_L_kg_m3 与 relative_density 至少提供一个")
    if rho is not None:
        return rho
    assert relative_density is not None
    return relative_density * 1000.0


def _volume_from_mass(
    mass_kgs: float,
    rho: float | None,
    *,
    label: str = "rho_kg_m3",
) -> float:
    if rho is None:
        return 0.0
    if rho <= 0:
        raise PsvOtherCaseInputError(f"{label}={rho} 必须 > 0")
    return mass_kgs / rho


def _check_two_thirds_criterion(
    *,
    high_pressure_design_mpa: float | None,
    low_pressure_design_mpa: float | None,
    clause: str,
) -> None:
    if high_pressure_design_mpa is None or low_pressure_design_mpa is None:
        return
    if high_pressure_design_mpa <= 0:
        raise PsvOtherCaseInputError("high_pressure_design_mpa 必须 > 0")
    if low_pressure_design_mpa <= 0:
        raise PsvOtherCaseInputError("low_pressure_design_mpa 必须 > 0")
    if low_pressure_design_mpa >= (2.0 / 3.0) * high_pressure_design_mpa:
        raise PsvScenarioApplicabilityError(
            f"{clause} 要求低压侧设计压力 < 2/3 高压侧设计压力"
            f"（当前 {low_pressure_design_mpa} >= "
            f"{2.0 / 3.0 * high_pressure_design_mpa:.3f} MPa），"
            "不满足该工况触发条件"
        )


# ---------------------------------------------------------------------------
# §7.0.1 阀门误关闭
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ClosedValveInput:
    mode: Literal["OUTLET_CLOSED", "BOTH_EMERGENCY_CLOSED"] = "OUTLET_CLOSED"
    max_normal_flow_kgs: float | None = None
    rho_kg_m3: float | None = None
    alpha_v_per_c: float | None = None
    heat_input_w: float | None = None
    specific_heat_j_per_kg_k: float = 4186.8
    relative_density: float | None = None
    rho_L_kg_m3: float | None = None


def calc_closed_valve_case(
    inp: ClosedValveInput,
    *,
    standard: StandardCode = "HG",
    version: str = "",
) -> ScenarioReliefResult:
    if inp.mode == "OUTLET_CLOSED":
        mass = _validate_positive("max_normal_flow_kgs", inp.max_normal_flow_kgs)
        return ScenarioReliefResult(
            relief_mass_flow_kgs=mass,
            relief_volume_flow_m3s=_volume_from_mass(mass, inp.rho_kg_m3),
            rho_L_kg_m3=inp.rho_kg_m3,
            formula_ref=_hg_ref("§7.0.1.1"),
        )
    if inp.mode == "BOTH_EMERGENCY_CLOSED":
        if inp.alpha_v_per_c is None or inp.heat_input_w is None:
            raise PsvOtherCaseInputError(
                "BOTH_EMERGENCY_CLOSED 需填写 alpha_v_per_c 与 heat_input_w"
            )
        rho_l = inp.rho_L_kg_m3
        if rho_l is None and inp.rho_kg_m3 is not None:
            rho_l = inp.rho_kg_m3
        thermal = calc_thermal_expansion_case(
            ThermalExpansionInput(
                alpha_v_per_c=inp.alpha_v_per_c,
                heat_input_w=inp.heat_input_w,
                specific_heat_j_per_kg_k=inp.specific_heat_j_per_kg_k,
                relative_density=inp.relative_density,
                rho_L_kg_m3=rho_l,
            ),
            standard=standard,
            version=version,
        )
        return ScenarioReliefResult(
            relief_mass_flow_kgs=thermal.relief_mass_flow_kgs,
            relief_volume_flow_m3s=thermal.relief_volume_flow_m3s,
            rho_L_kg_m3=thermal.rho_L_kg_m3,
            formula_ref=thermal.formula_ref,
        )
    raise PsvOtherCaseInputError(f"未知 mode={inp.mode}")


# ---------------------------------------------------------------------------
# §7.0.2 / §7.0.4 冷却水故障 / 不凝气积累
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MaxVaporFlowInput:
    max_vapor_flow_kgs: float | None = None
    rho_kg_m3: float | None = None


def _calc_max_vapor_flow(
    inp: MaxVaporFlowInput,
    clause: str,
) -> ScenarioReliefResult:
    mass = _validate_positive("max_vapor_flow_kgs", inp.max_vapor_flow_kgs)
    return ScenarioReliefResult(
        relief_mass_flow_kgs=mass,
        relief_volume_flow_m3s=_volume_from_mass(mass, inp.rho_kg_m3),
        formula_ref=_hg_ref(clause),
    )


def calc_cooling_failure_case(inp: MaxVaporFlowInput) -> ScenarioReliefResult:
    """§7.0.2 循环水故障：泄放量 = 正常工况进入冷凝器的最大蒸汽量。"""
    return _calc_max_vapor_flow(inp, "§7.0.2")


def calc_non_condensable_case(inp: MaxVaporFlowInput) -> ScenarioReliefResult:
    """§7.0.4.1 不凝气积累：泄放量与 §7.0.2 相同。"""
    return _calc_max_vapor_flow(inp, "§7.0.4.1")


# ---------------------------------------------------------------------------
# §7.0.3 电力故障
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PowerFailureInput:
    mode: Literal["PUMP_STOP", "AIR_COOLER_NO_LOUVERS"] = "PUMP_STOP"
    vapor_inflow_kgs: float | None = None
    normal_max_vapor_flow_kgs: float | None = None
    rho_kg_m3: float | None = None


def calc_power_failure_case(inp: PowerFailureInput) -> ScenarioReliefResult:
    if inp.mode == "PUMP_STOP":
        mass = _validate_positive("vapor_inflow_kgs", inp.vapor_inflow_kgs)
        ref = _hg_ref("§7.0.3.1")
    elif inp.mode == "AIR_COOLER_NO_LOUVERS":
        base = _validate_positive(
            "normal_max_vapor_flow_kgs", inp.normal_max_vapor_flow_kgs
        )
        mass = 0.75 * base
        ref = _hg_ref("§7.0.3.2")
    else:
        raise PsvOtherCaseInputError(f"未知 mode={inp.mode}")
    return ScenarioReliefResult(
        relief_mass_flow_kgs=mass,
        relief_volume_flow_m3s=_volume_from_mass(mass, inp.rho_kg_m3),
        formula_ref=ref,
    )


# ---------------------------------------------------------------------------
# §7.0.5 控制阀故障
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CvFailureInput:
    mode: Literal[
        "OUTLET_CLOSED", "INLET_FAIL_OPEN_GAS", "INLET_FAIL_OPEN_LIQUID"
    ] = "OUTLET_CLOSED"
    normal_flow_kgs: float | None = None
    cv_full_open: float | None = None
    cv_min_flow: float = 0.0
    p_high_mpa: float | None = None
    gas_density_kg_m3: float | None = None
    relieving_temp_k: float | None = None
    delta_p_mpa: float | None = None
    rho_l_kg_m3: float | None = None
    relative_density: float | None = None
    rho_kg_m3: float | None = None
    high_pressure_design_mpa: float | None = None
    low_pressure_design_mpa: float | None = None
    p1_mpa: float | None = None
    pv_mpa: float | None = None


def calc_cv_failure_case(inp: CvFailureInput) -> ScenarioReliefResult:
    if inp.mode == "OUTLET_CLOSED":
        mass = _validate_positive("normal_flow_kgs", inp.normal_flow_kgs)
        rho = inp.rho_kg_m3 if inp.rho_kg_m3 is not None else inp.rho_l_kg_m3
        return ScenarioReliefResult(
            relief_mass_flow_kgs=mass,
            relief_volume_flow_m3s=_volume_from_mass(mass, rho),
            rho_L_kg_m3=rho,
            formula_ref=_hg_ref("§7.0.5.1"),
        )

    if inp.mode == "INLET_FAIL_OPEN_GAS":
        _check_two_thirds_criterion(
            high_pressure_design_mpa=inp.high_pressure_design_mpa,
            low_pressure_design_mpa=inp.low_pressure_design_mpa,
            clause="HG/T 20570.2 §7.0.5.2(1)",
        )
        cv1 = _validate_positive("cv_full_open", inp.cv_full_open)
        cv2 = _validate_non_negative("cv_min_flow", inp.cv_min_flow)
        if cv1 <= cv2:
            raise PsvOtherCaseInputError(
                f"cv_full_open={cv1} 必须大于 cv_min_flow={cv2}"
            )
        p_h = _validate_positive("p_high_mpa", inp.p_high_mpa)
        g_g = _validate_positive("gas_density_kg_m3", inp.gas_density_kg_m3)
        temp_k = _validate_positive("relieving_temp_k", inp.relieving_temp_k)
        # HG/T 20570.2-95 式(7.0.5)：w = 3171.3 (Cv1 - Cv2) P_h sqrt(G_g / T)  kg/h
        mass_kgh = 3171.3 * (cv1 - cv2) * p_h * math.sqrt(g_g / temp_k)
        mass_kgs = mass_kgh / 3600.0
        return ScenarioReliefResult(
            relief_mass_flow_kgs=mass_kgs,
            relief_volume_flow_m3s=mass_kgs / g_g,
            formula_ref=_hg_ref("§7.0.5.2(1) Eq.(7.0.5)"),
        )

    if inp.mode == "INLET_FAIL_OPEN_LIQUID":
        cv = _validate_positive("cv_full_open", inp.cv_full_open)
        delta_p = _validate_positive("delta_p_mpa", inp.delta_p_mpa)
        rho_l = _resolve_liquid_density(
            rho_L_kg_m3=inp.rho_l_kg_m3,
            relative_density=inp.relative_density,
        )
        normal_flow = _validate_non_negative("normal_flow_kgs", inp.normal_flow_kgs)
        sg = rho_l / 1000.0
        # IEC 60534-2-1 液体全开流量：Q(m³/h) = 2.735 Cv sqrt(ΔP(MPa)/SG)
        full_open_m3h = 2.735 * cv * math.sqrt(delta_p / sg)
        # 专文/工程口径：全开流量加 10% 安全裕量
        max_capacity_kgh = 1.1 * full_open_m3h * rho_l
        relief_kgh = max_capacity_kgh - normal_flow * 3600.0
        if relief_kgh <= 0:
            raise PsvOtherCaseInputError(
                f"控制阀全开最大通过量（含 10% 裕量）{max_capacity_kgh:.3f} kg/h "
                f"不大于正常流量 {normal_flow * 3600.0:.3f} kg/h，无有效泄放量"
            )
        mass_kgs = relief_kgh / 3600.0
        warnings: list[str] = []
        if (
            inp.p1_mpa is not None
            and inp.pv_mpa is not None
            and inp.p1_mpa - delta_p < inp.pv_mpa
        ):
            warnings.append(
                "控制阀后压力低于高压侧液体蒸气压，存在闪蒸；"
                "需按 API 520 两相流（HEM/ω）校核泄放面积"
            )
        return ScenarioReliefResult(
            relief_mass_flow_kgs=mass_kgs,
            relief_volume_flow_m3s=mass_kgs / rho_l,
            rho_L_kg_m3=rho_l,
            formula_ref=_hg_ref(
                "§7.0.5.2(2)（全开流量按 IEC 60534-2-1 液体公式 + 10% 裕量）"
            ),
            warnings=tuple(warnings),
        )

    raise PsvOtherCaseInputError(f"未知 mode={inp.mode}")


# ---------------------------------------------------------------------------
# §7.0.6 过度热量输入
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ExcessiveHeatInput:
    mode: Literal["VAPORIZATION", "LIQUID_EXPANSION"] = "VAPORIZATION"
    excess_heat_input_w: float | None = None
    latent_heat_j_per_kg: float | None = None
    gas_density_kg_m3: float | None = None
    alpha_v_per_c: float | None = None
    specific_heat_j_per_kg_k: float = 4186.8
    relative_density: float | None = None
    rho_L_kg_m3: float | None = None


def calc_excessive_heat_input_case(
    inp: ExcessiveHeatInput,
    *,
    standard: StandardCode = "HG",
    version: str = "",
) -> ScenarioReliefResult:
    if inp.mode == "VAPORIZATION":
        heat = _validate_positive("excess_heat_input_w", inp.excess_heat_input_w)
        latent = _validate_positive(
            "latent_heat_j_per_kg", inp.latent_heat_j_per_kg
        )
        mass = heat / latent
        return ScenarioReliefResult(
            relief_mass_flow_kgs=mass,
            relief_volume_flow_m3s=_volume_from_mass(mass, inp.gas_density_kg_m3),
            formula_ref=_hg_ref("§7.0.6（蒸发量按 Q/h_fg 热量衡算）"),
        )
    if inp.mode == "LIQUID_EXPANSION":
        if inp.alpha_v_per_c is None or inp.excess_heat_input_w is None:
            raise PsvOtherCaseInputError(
                "LIQUID_EXPANSION 需填写 alpha_v_per_c 与 excess_heat_input_w"
            )
        thermal = calc_thermal_expansion_case(
            ThermalExpansionInput(
                alpha_v_per_c=inp.alpha_v_per_c,
                heat_input_w=inp.excess_heat_input_w,
                specific_heat_j_per_kg_k=inp.specific_heat_j_per_kg_k,
                relative_density=inp.relative_density,
                rho_L_kg_m3=inp.rho_L_kg_m3,
            ),
            standard=standard,
            version=version,
        )
        ref = thermal.formula_ref
        if standard == "HG":
            ref = _hg_ref("§7.0.6（膨胀量按§7.0.1式）")
        return ScenarioReliefResult(
            relief_mass_flow_kgs=thermal.relief_mass_flow_kgs,
            relief_volume_flow_m3s=thermal.relief_volume_flow_m3s,
            rho_L_kg_m3=thermal.rho_L_kg_m3,
            formula_ref=ref,
        )
    raise PsvOtherCaseInputError(f"未知 mode={inp.mode}")


# ---------------------------------------------------------------------------
# §7.0.8 换热器管破裂
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TubeRuptureInput:
    mode: Literal["LIQUID", "GAS"] = "LIQUID"
    tube_inner_diameter_mm: float | None = None
    high_side_normal_flow_kgs: float | None = None
    high_pressure_design_mpa: float | None = None
    low_pressure_design_mpa: float | None = None
    high_pressure_mpa: float | None = None
    low_pressure_mpa: float | None = None
    delta_p_mpa: float | None = None
    rho_l_kg_m3: float | None = None
    relative_density: float | None = None
    molecular_weight_kg_per_mol: float | None = None
    relieving_temp_k: float | None = None
    k_cp_ratio: float | None = None
    z_factor: float = 1.0
    discharge_coefficient: float = 0.62
    vapor_pressure_mpa: float | None = None


def _cap_by_high_side_flow(
    formula_mass_kgs: float,
    high_side_normal_flow_kgs: float,
) -> tuple[float, tuple[str, ...]]:
    if formula_mass_kgs > high_side_normal_flow_kgs:
        return high_side_normal_flow_kgs, (
            f"管破裂公式计算值 {formula_mass_kgs:.6g} kg/s 大于高压侧正常流量 "
            f"{high_side_normal_flow_kgs:.6g} kg/s，按 §7.0.8.2 取较小值",
        )
    return formula_mass_kgs, ()


def _calc_tube_rupture_liquid(inp: TubeRuptureInput) -> ScenarioReliefResult:
    d_mm = _validate_positive("tube_inner_diameter_mm", inp.tube_inner_diameter_mm)
    normal = _validate_positive(
        "high_side_normal_flow_kgs", inp.high_side_normal_flow_kgs
    )
    delta_p = inp.delta_p_mpa
    if delta_p is None:
        if inp.high_pressure_mpa is None or inp.low_pressure_mpa is None:
            raise PsvOtherCaseInputError(
                "液相管破裂需提供 delta_p_mpa，或同时提供 high_pressure_mpa 与 "
                "low_pressure_mpa"
            )
        delta_p = inp.high_pressure_mpa - inp.low_pressure_mpa
    delta_p = _validate_positive("delta_p_mpa", delta_p)
    rho_l = _resolve_liquid_density(
        rho_L_kg_m3=inp.rho_l_kg_m3,
        relative_density=inp.relative_density,
    )
    # HG/T 20570.2-95 式(7.0.8)：W = 5.6 d² sqrt(G_l ΔP)  kg/h
    formula_kgh = 5.6 * d_mm**2 * math.sqrt(rho_l * delta_p)
    formula_kgs = formula_kgh / 3600.0
    mass, cap_warnings = _cap_by_high_side_flow(formula_kgs, normal)
    warnings = list(cap_warnings)
    if (
        inp.low_pressure_mpa is not None
        and inp.vapor_pressure_mpa is not None
        and inp.low_pressure_mpa < inp.vapor_pressure_mpa
    ):
        warnings.append(
            "低压侧压力低于高压侧液体蒸气压，破裂后闪蒸形成两相流；"
            "需按 API 520 HEM/ω 法校核两相泄放面积"
        )
    return ScenarioReliefResult(
        relief_mass_flow_kgs=mass,
        relief_volume_flow_m3s=mass / rho_l,
        rho_L_kg_m3=rho_l,
        formula_ref=_hg_ref("§7.0.8.2-§7.0.8.3 Eq.(7.0.8)"),
        warnings=tuple(warnings),
    )


def _calc_tube_rupture_gas(inp: TubeRuptureInput) -> ScenarioReliefResult:
    d_mm = _validate_positive("tube_inner_diameter_mm", inp.tube_inner_diameter_mm)
    normal = _validate_positive(
        "high_side_normal_flow_kgs", inp.high_side_normal_flow_kgs
    )
    p_high = _validate_positive("high_pressure_mpa", inp.high_pressure_mpa)
    p_low = _validate_positive("low_pressure_mpa", inp.low_pressure_mpa)
    if p_low >= p_high:
        raise PsvOtherCaseInputError(
            f"low_pressure_mpa={p_low} 必须小于 high_pressure_mpa={p_high}"
        )
    mw = _validate_positive(
        "molecular_weight_kg_per_mol", inp.molecular_weight_kg_per_mol
    )
    temp_k = _validate_positive("relieving_temp_k", inp.relieving_temp_k)
    k = inp.k_cp_ratio
    if k is None or k <= 1.0:
        raise PsvOtherCaseInputError(
            f"k_cp_ratio={k} 必须 > 1（理想气体可压缩孔口公式）"
        )
    z = _validate_positive("z_factor", inp.z_factor)
    cd = _validate_positive("discharge_coefficient", inp.discharge_coefficient)
    if cd > 1.0:
        raise PsvOtherCaseInputError("discharge_coefficient 必须 <= 1")
    area_m2 = math.pi * (d_mm / 1000.0) ** 2 / 4.0
    p1_pa = p_high * 1.0e6
    p2_pa = p_low * 1.0e6
    ratio = p2_pa / p1_pa
    r_crit = (2.0 / (k + 1.0)) ** (k / (k - 1.0))
    if ratio <= r_crit:
        # 临界流（API 520 可压缩孔口公式）
        g_flux = (
            cd
            * p1_pa
            * math.sqrt(mw / (z * _R_GAS * temp_k))
            * math.sqrt(k * (2.0 / (k + 1.0)) ** ((k + 1.0) / (k - 1.0)))
        )
        regime = "临界流"
    else:
        # 亚临界流
        term = (2.0 * k / (k - 1.0)) * (
            ratio ** (2.0 / k) - ratio ** ((k + 1.0) / k)
        )
        g_flux = cd * p1_pa * math.sqrt(mw / (z * _R_GAS * temp_k) * term)
        regime = "亚临界流"
    formula_kgs = g_flux * area_m2
    mass, cap_warnings = _cap_by_high_side_flow(formula_kgs, normal)
    rho_g = p1_pa * mw / (z * _R_GAS * temp_k)
    warnings = list(cap_warnings)
    warnings.append(f"高压侧气体管破裂按可压缩孔口{regime}计算")
    return ScenarioReliefResult(
        relief_mass_flow_kgs=mass,
        relief_volume_flow_m3s=mass / rho_g,
        formula_ref=OtherCaseFormulaRef(
            standard="HG_T_20570.2 / API_520",
            version="1995 / 9th",
            clause=(
                "§7.0.8.2-§7.0.8.3（取计算值与正常流量较小值）；"
                "气相按 API 520 §5.6.3 可压缩孔口临界/亚临界式"
            ),
        ),
        warnings=tuple(warnings),
    )


def calc_tube_rupture_case(inp: TubeRuptureInput) -> ScenarioReliefResult:
    _check_two_thirds_criterion(
        high_pressure_design_mpa=inp.high_pressure_design_mpa,
        low_pressure_design_mpa=inp.low_pressure_design_mpa,
        clause="HG/T 20570.2 §7.0.8.1",
    )
    if inp.mode == "LIQUID":
        return _calc_tube_rupture_liquid(inp)
    if inp.mode == "GAS":
        return _calc_tube_rupture_gas(inp)
    raise PsvOtherCaseInputError(f"未知 mode={inp.mode}")


# ---------------------------------------------------------------------------
# §7.0.7 易挥发物料进入高温系统 / §7.0.9 化学反应失控
# ---------------------------------------------------------------------------


def calc_volatile_ingress_case() -> ScenarioReliefResult:
    raise PsvRuptureDiscRequiredError(
        "HG/T 20570.2-95 §7.0.7.2：易挥发物料进入高温系统时泄放量无法确定且"
        "压力升高迅速，安装安全阀不合适，应设置爆破片"
    )


@dataclass(frozen=True)
class ReactionRunawayInput:
    has_validated_kinetics: bool = False
    owner_and_constructor_approved: bool = False
    kinetics_relief_mass_flow_kgs: float | None = None
    rho_kg_m3: float | None = None


def calc_reaction_runaway_case(
    inp: ReactionRunawayInput,
) -> ScenarioReliefResult:
    if not (inp.has_validated_kinetics and inp.owner_and_constructor_approved):
        raise PsvRuptureDiscRequiredError(
            "HG/T 20570.2-95 §7.0.9.1：放热反应失控（飞温）时安全阀在反应时间"
            "和泄放速率上均不能满足要求，应设置爆破片；仅在专利所有者提供准确"
            "化学反应动力学关联式并经受建设方同意时才可设置安全阀（§7.0.9.2）"
        )
    mass = _validate_positive(
        "kinetics_relief_mass_flow_kgs", inp.kinetics_relief_mass_flow_kgs
    )
    return ScenarioReliefResult(
        relief_mass_flow_kgs=mass,
        relief_volume_flow_m3s=_volume_from_mass(mass, inp.rho_kg_m3),
        formula_ref=_hg_ref("§7.0.9.2（经批准的反应动力学推算泄放量）"),
    )


__all__ = [
    "ScenarioReliefResult",
    "PsvRuptureDiscRequiredError",
    "PsvScenarioApplicabilityError",
    "ClosedValveInput",
    "MaxVaporFlowInput",
    "PowerFailureInput",
    "CvFailureInput",
    "ExcessiveHeatInput",
    "TubeRuptureInput",
    "ReactionRunawayInput",
    "calc_closed_valve_case",
    "calc_cooling_failure_case",
    "calc_non_condensable_case",
    "calc_power_failure_case",
    "calc_cv_failure_case",
    "calc_excessive_heat_input_case",
    "calc_tube_rupture_case",
    "calc_volatile_ingress_case",
    "calc_reaction_runaway_case",
]
