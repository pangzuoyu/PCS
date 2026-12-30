"""AS 2360.1.1 节流装置 Limit 校核（SPEC §3.6.1 + §3.7.1 V1.1）。

边界条件（SPEC §3.7.1）：
  - d < 1in (25.4mm) 触发 Limit 校核
  - 单相无闪蒸假设
  - 声速理想气体（γ 在 1.2~1.4 范围）
  - SI/Imperial 双单位验收

公式（理想气体）：
  - 声速 a = √(γ·R·T/M) = √(γ·P/ρ)
  - 临界压比 r_c = (2/(γ+1))^(γ/(γ-1))
  - 阻塞流 G_max = C·A·P₁·√(γ·M/(R·T)·(2/(γ+1))^((γ+1)/(γ-1)))

Q-9：d<1in CONFIG 表（AS_LIMIT_FACTOR）由 P6-14 接管。

参考标准：AS 2360.1.1-1993 (R2016) §4.2.3 Limit Factor。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError

# AS 2360.1.1 Limit 触发阈值：1 inch = 0.0254 m
_D_LIMIT_IN_M: Final[float] = 0.0254

# γ 物理边界：单原子气体 γ=5/3≈1.67（理论上限），双原子 γ≈1.4
# 1.05 是工程下限（防止 γ→1 时 r_c 公式数值不稳定）
_GAMMA_MIN: Final[float] = 1.05
_GAMMA_MAX: Final[float] = 1.67

# Imperial 单位换算
_M_PER_FT: Final[float] = 0.3048
_KPA_PER_PSIA: Final[float] = 0.1450377


class As2360InputError(PcsError):
    """AS 2360.1.1 输入校验失败（422）。"""

    code = "AS_2360_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class As2360LimitInput:
    """AS 2360.1.1 Limit 校核输入（frozen dataclass）。"""

    orifice_diameter_m: float
    inlet_pressure_kpa: float
    outlet_pressure_kpa: float
    fluid_density_kg_m3: float
    gas_specific_heat_ratio: float
    mass_flow_kg_s: float
    imperial_units: bool = False


@dataclass(frozen=True)
class As2360LimitResult:
    """AS 2360.1.1 Limit 校核结果（frozen dataclass）。"""

    orifice_diameter_in: float
    is_limit_applicable: bool
    sonic_velocity_m_s: float
    critical_pressure_ratio: float
    actual_pressure_ratio: float
    is_choked: bool
    warning_message: str | None
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def _validate_input(inp: As2360LimitInput) -> None:
    """F5：极值校验（必填参数均必须正数）。"""
    if inp.orifice_diameter_m <= 0:
        raise As2360InputError(
            f"d={inp.orifice_diameter_m} 必须 > 0"
        )
    if inp.inlet_pressure_kpa <= 0:
        raise As2360InputError(
            f"P₁={inp.inlet_pressure_kpa} 必须 > 0"
        )
    if inp.outlet_pressure_kpa < 0:
        raise As2360InputError(
            f"P₂={inp.outlet_pressure_kpa} 不能为负"
        )
    if inp.fluid_density_kg_m3 <= 0:
        raise As2360InputError("密度必须 > 0")
    if inp.mass_flow_kg_s <= 0:
        raise As2360InputError(
            f"质量流量={inp.mass_flow_kg_s} 必须 > 0"
        )
    # F2：γ 物理边界 [1.05, 1.67]
    if not (_GAMMA_MIN <= inp.gas_specific_heat_ratio <= _GAMMA_MAX):
        raise As2360InputError(
            f"γ={inp.gas_specific_heat_ratio} 越界 [{_GAMMA_MIN}, {_GAMMA_MAX}]"
        )


def calc_as_2360_1_1_limit(inp: As2360LimitInput) -> As2360LimitResult:
    """AS 2360.1.1 节流装置 Limit 校核（SPEC §3.6.1 + §3.7.1 V1.1）。

    触发条件：d < 1in (25.4mm) 建议查表 AS 2360.1.1 Limit Factor C_L；
    本批 Q-9 占位仅 warning，不阻塞。

    计算项：
      - sonic_velocity_m_s：理想气体声速 a = √(γ·P₁/ρ)
      - critical_pressure_ratio：等熵临界压比 r_c
      - is_choked：P₂/P₁ ≤ r_c → 阻塞流
      - imperial_conversion：sonic_velocity_ft_s + inlet_pressure_psia（仅当请求）

    Args:
        inp: As2360LimitInput（frozen）

    Returns:
        As2360LimitResult（frozen）

    Raises:
        As2360InputError: 输入校验失败（F2 γ 越界、F5 非正极值）
    """
    _validate_input(inp)

    d_in = inp.orifice_diameter_m / _D_LIMIT_IN_M
    # F2 boundary：strict < 1in（d=1in exactly 不触发 Limit）
    is_limit = d_in < 1.0

    # 声速（理想气体）：a = √(γ·P₁/ρ)（P₁ 为绝对压力）
    p1_pa = inp.inlet_pressure_kpa * 1000.0
    a = math.sqrt(inp.gas_specific_heat_ratio * p1_pa / inp.fluid_density_kg_m3)

    # 临界压比 r_c = (2/(γ+1))^(γ/(γ-1))（仅气相）
    gamma = inp.gas_specific_heat_ratio
    r_c = (2.0 / (gamma + 1.0)) ** (gamma / (gamma - 1.0))

    # 实际压比 P₂/P₁
    p_ratio = inp.outlet_pressure_kpa / inp.inlet_pressure_kpa
    # 阻塞判断：P₂/P₁ ≤ r_c
    is_choked = p_ratio <= r_c

    warning = None
    if is_limit:
        warning = (
            f"AS 2360.1.1 Limit: orifice d={d_in:.3f}in < 1in，"
            f"建议查表 AS 2360.1.1 Limit Factor C_L（CONFIG 表未命中，"
            f"使用合成占位 Q-9）"
        )

    imperial = None
    if inp.imperial_units:
        imperial = {
            "sonic_velocity_ft_s": a / _M_PER_FT,
            "inlet_pressure_psia": inp.inlet_pressure_kpa * _KPA_PER_PSIA,
        }

    return As2360LimitResult(
        orifice_diameter_in=d_in,
        is_limit_applicable=is_limit,
        sonic_velocity_m_s=a,
        critical_pressure_ratio=r_c,
        actual_pressure_ratio=p_ratio,
        is_choked=is_choked,
        warning_message=warning,
        imperial_conversion=imperial,
        formula_ref={
            "sonic_velocity": "a = √(γ·P₁/ρ) [理想气体声速]",
            "critical_pressure_ratio": "r_c = (2/(γ+1))^(γ/(γ-1)) [等熵临界压比]",
            "limit_threshold": "d < 1in (25.4mm) 触发 AS 2360.1.1 Limit [SPEC §3.7.1]",
            "as_standard": "AS 2360.1.1-1993 (R2016) §4.2.3 Limit Factor",
        },
    )


# ============================================================================
# 完整 Orifice Sizing（WS-CA-PR-007 SI sheet 逐格对齐）
# ============================================================================

_KPA_TO_PA: Final[float] = 1000.0
_PA_TO_PSI: Final[float] = 1.0 / 6894.757293168361
_PSI_TO_PA: Final[float] = 6894.757293168361

# XLS WS-CA-PR-007 SI sheet Limits 阈值（逐字保留 XLS 公式）
_LIMIT_T_MIN: Final[float] = 0.75
# ⚠️ XLS B48 标签写 "ReD ≥ 3150"，但 I48 公式实际是 31500.75；按公式值对齐
_LIMIT_RED_MIN: Final[float] = 31500.75
_LIMIT_D_MIN_MM: Final[float] = 12.5
_LIMIT_PIPE_D_MIN_MM: Final[float] = 50.0
_LIMIT_PIPE_D_MAX_MM: Final[float] = 1000.0
_LIMIT_BETA_MIN: Final[float] = 0.2
_LIMIT_BETA_MAX: Final[float] = 0.75
_CORNER_RED_LOW: Final[float] = 5000.0
_CORNER_RED_HIGH: Final[float] = 10000.0
_FLANGE_RED_FACTOR: Final[float] = 1260.0
_BETA_MIN_ITER: Final[float] = 1e-6
_BETA_MAX_ITER: Final[float] = 0.999999

_TAPPING_LABELS: Final[dict[str, str]] = {
    "flange": "Flange",
    "corner": "Corner",
    "d & d/2": "D & D/2",
}
_FLUID_LABELS: Final[dict[str, str]] = {
    "gas": "Gas",
    "liquid": "Liquid",
}


@dataclass(frozen=True)
class As2360SizingInput:
    """AS 2360.1.1 孔板完整 sizing 输入（frozen dataclass，内部 SI 单位）。

    单位：qm kg/s、P1 kPa(abs)、dP kPa、μ Pa·s、D m、ρ kg/m³、k 无量纲。
    """

    mass_flow_kg_s: float
    inlet_pressure_kpa: float
    differential_pressure_kpa: float
    dynamic_viscosity_pa_s: float
    pipe_inside_diameter_m: float
    fluid_density_kg_m3: float
    gas_specific_heat_ratio: float
    fluid_type: str = "Gas"
    tapping_type: str = "Flange"
    imperial_units: bool = False
    max_iterations: int = 100
    tolerance: float = 1e-12


@dataclass(frozen=True)
class As2360SizingResult:
    """AS 2360.1.1 孔板完整 sizing 结果（frozen dataclass）。"""

    beta_ratio: float
    expansion_factor: float
    reynolds_number: float
    discharge_coefficient: float
    orifice_diameter_m: float
    orifice_diameter_mm: float
    orifice_diameter_in: float
    pressure_loss_pa: float
    pressure_loss_kpa: float
    max_velocity_m_s: float
    sonic_velocity_m_s: float | None
    pressure_ratio_t: float
    relative_tapping_l1: float
    relative_tapping_l2: float
    is_limit_applicable: bool
    critical_pressure_ratio: float
    is_choked: bool
    limits_checklist: dict[str, str]
    iterations: int
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def _validate_sizing_input(inp: As2360SizingInput) -> tuple[str, str]:
    """校验 sizing 输入并返回规范化的 (fluid_type, tapping_type)。"""
    if inp.mass_flow_kg_s <= 0:
        raise As2360InputError(f"质量流量={inp.mass_flow_kg_s} 必须 > 0")
    if inp.inlet_pressure_kpa <= 0:
        raise As2360InputError(f"P₁={inp.inlet_pressure_kpa} 必须 > 0")
    if inp.differential_pressure_kpa <= 0:
        raise As2360InputError(f"dP={inp.differential_pressure_kpa} 必须 > 0")
    if inp.differential_pressure_kpa >= inp.inlet_pressure_kpa:
        raise As2360InputError(
            f"dP={inp.differential_pressure_kpa} 必须 < P₁={inp.inlet_pressure_kpa}"
        )
    if inp.dynamic_viscosity_pa_s <= 0:
        raise As2360InputError("动力黏度必须 > 0")
    if inp.pipe_inside_diameter_m <= 0:
        raise As2360InputError("管道内径 D 必须 > 0")
    if inp.fluid_density_kg_m3 <= 0:
        raise As2360InputError("流体密度必须 > 0")
    if inp.max_iterations < 1:
        raise As2360InputError("max_iterations 必须 ≥ 1")
    if inp.tolerance <= 0:
        raise As2360InputError("tolerance 必须 > 0")

    fluid = _FLUID_LABELS.get(str(inp.fluid_type).strip().lower())
    if fluid is None:
        raise As2360InputError(
            f"fluid_type={inp.fluid_type!r} 仅支持 'Gas' / 'Liquid'"
        )
    tapping = _TAPPING_LABELS.get(str(inp.tapping_type).strip().lower())
    if tapping is None:
        raise As2360InputError(
            f"tapping_type={inp.tapping_type!r} 仅支持 'Flange' / 'Corner' / 'D & D/2'"
        )
    if fluid == "Gas" and not (
        _GAMMA_MIN <= inp.gas_specific_heat_ratio <= _GAMMA_MAX
    ):
        raise As2360InputError(
            f"γ={inp.gas_specific_heat_ratio} 越界 "
            f"[{_GAMMA_MIN}, {_GAMMA_MAX}]"
        )
    if fluid == "Liquid" and inp.gas_specific_heat_ratio <= 0:
        raise As2360InputError("gas_specific_heat_ratio 必须 > 0")
    return fluid, tapping


def _relative_tapping(tapping: str, pipe_diameter_m: float) -> tuple[float, float]:
    if tapping == "D & D/2":
        return 1.0, 0.47
    if tapping == "Corner":
        return 0.0, 0.0
    d_in = pipe_diameter_m / _D_LIMIT_IN_M
    l_rel = 1.0 / d_in
    return l_rel, l_rel


def _orifice_coefficient(
    beta: float,
    reynolds: float,
    l1: float,
    l2: float,
) -> float:
    capped_l1 = min(0.039, 0.09 * l1)
    return (
        0.5959
        + 0.0312 * beta**2.1
        - 0.184 * beta**8
        + 0.0029 * beta**2.5 * (1.0e6 / reynolds) ** 0.75
        + capped_l1 * beta**4 / (1.0 - beta**4)
        - 0.0337 * l2 * beta**3
    )


def _expansion_factor(
    beta: float,
    fluid_type: str,
    d_pressure_pa: float,
    inlet_pressure_pa: float,
    gamma: float,
) -> float:
    if fluid_type == "Liquid":
        return 1.0
    return 1.0 - (0.41 + 0.35 * beta**4) * d_pressure_pa / (
        gamma * inlet_pressure_pa
    )


def _iterate_beta(
    inp: As2360SizingInput,
    fluid_type: str,
    tapping: str,
    reynolds: float,
) -> tuple[float, float, float, float, int]:
    """固定点迭代求 β；返回 (beta, C, e, d_m, iterations)。"""
    p1_pa = inp.inlet_pressure_kpa * _KPA_TO_PA
    dp_pa = inp.differential_pressure_kpa * _KPA_TO_PA
    l1, l2 = _relative_tapping(tapping, inp.pipe_inside_diameter_m)

    def evaluate(beta: float) -> tuple[float, float, float]:
        c_val = _orifice_coefficient(beta, reynolds, l1, l2)
        e_val = _expansion_factor(
            beta, fluid_type, dp_pa, p1_pa, inp.gas_specific_heat_ratio
        )
        denominator = (
            e_val
            * (math.pi / 4.0)
            * c_val
            * math.sqrt(2.0 * dp_pa * inp.fluid_density_kg_m3)
        )
        d_val = math.sqrt(
            inp.mass_flow_kg_s
            * math.sqrt(1.0 - beta**4)
            / denominator
        )
        return c_val, e_val, d_val

    beta = 0.25
    for iteration in range(1, inp.max_iterations + 1):
        c_val, e_val, d_val = evaluate(beta)
        beta_new = d_val / inp.pipe_inside_diameter_m
        if not (_BETA_MIN_ITER < beta_new < _BETA_MAX_ITER):
            raise As2360InputError(
                f"Sizing β={beta_new} 越界 (0, 1)，输入工况不可解"
            )
        if abs(beta_new - beta) <= inp.tolerance:
            return beta_new, c_val, e_val, d_val, iteration
        beta = beta_new
    raise As2360InputError(
        f"Sizing β 迭代未收敛（{inp.max_iterations} 次，tolerance={inp.tolerance}）"
    )


def _sizing_limits_checklist(
    pressure_ratio: float,
    reynolds: float,
    d_mm: float,
    pipe_diameter_m: float,
    beta: float,
    tapping: str,
    fluid_type: str,
    max_velocity: float,
    sonic_velocity: float | None,
) -> dict[str, str]:
    pipe_diameter_mm = pipe_diameter_m * 1000.0

    def verdict(ok: bool) -> str:
        return "OK" if ok else "Limit"

    return {
        "pressure_ratio_t_min_0_75": verdict(pressure_ratio >= _LIMIT_T_MIN),
        "reynolds_min_31500_75": verdict(reynolds >= _LIMIT_RED_MIN),
        "orifice_diameter_min_12_5_mm": verdict(d_mm >= _LIMIT_D_MIN_MM),
        "pipe_diameter_50_to_1000_mm": verdict(
            _LIMIT_PIPE_D_MIN_MM <= pipe_diameter_mm <= _LIMIT_PIPE_D_MAX_MM
        ),
        "beta_ratio_0_2_to_0_75": verdict(
            _LIMIT_BETA_MIN <= beta <= _LIMIT_BETA_MAX
        ),
        "corner_tappings_re_low": (
            verdict(reynolds >= _CORNER_RED_LOW)
            if tapping == "Corner" and _LIMIT_BETA_MIN <= beta <= 0.45
            else "N/A"
        ),
        "corner_tappings_re_high": (
            verdict(reynolds >= _CORNER_RED_HIGH)
            if tapping == "Corner" and beta > 0.45
            else "N/A"
        ),
        "flange_tappings_re_min": (
            verdict(reynolds >= _FLANGE_RED_FACTOR * beta**2 * pipe_diameter_mm)
            if tapping != "Corner"
            else "N/A"
        ),
        "subsonic_flow": (
            verdict(
                sonic_velocity is not None and max_velocity < sonic_velocity
            )
            if fluid_type == "Gas"
            else "N/A"
        ),
    }


def calc_as_2360_1_1_sizing(inp: As2360SizingInput) -> As2360SizingResult:
    """AS 2360.1.1 孔板完整 sizing（迭代求 β/d，含 Limits 校核）。"""
    fluid_type, tapping = _validate_sizing_input(inp)
    p1_pa = inp.inlet_pressure_kpa * _KPA_TO_PA
    dp_pa = inp.differential_pressure_kpa * _KPA_TO_PA
    reynolds = 4.0 * inp.mass_flow_kg_s / (
        math.pi * inp.dynamic_viscosity_pa_s * inp.pipe_inside_diameter_m
    )
    pressure_ratio = (p1_pa - dp_pa) / p1_pa
    l1, l2 = _relative_tapping(tapping, inp.pipe_inside_diameter_m)

    beta, c_val, e_val, d_m, iterations = _iterate_beta(
        inp, fluid_type, tapping, reynolds
    )
    d_mm = d_m * 1000.0
    dw_pa = (1.0 - beta**1.9) * dp_pa
    max_velocity = 4.0 * inp.mass_flow_kg_s / (
        inp.fluid_density_kg_m3
        * beta**2
        * math.pi
        * inp.pipe_inside_diameter_m**2
        * c_val
    )
    sonic = (
        math.sqrt(inp.gas_specific_heat_ratio * p1_pa / inp.fluid_density_kg_m3)
        if fluid_type == "Gas"
        else None
    )
    gamma = inp.gas_specific_heat_ratio
    critical_ratio = (2.0 / (gamma + 1.0)) ** (gamma / (gamma - 1.0))
    is_choked = pressure_ratio <= critical_ratio
    checklist = _sizing_limits_checklist(
        pressure_ratio,
        reynolds,
        d_mm,
        inp.pipe_inside_diameter_m,
        beta,
        tapping,
        fluid_type,
        max_velocity,
        sonic,
    )
    imperial = None
    if inp.imperial_units:
        imperial = {
            "orifice_diameter_in": d_m / _D_LIMIT_IN_M,
            "pipe_inside_diameter_in": inp.pipe_inside_diameter_m / _D_LIMIT_IN_M,
            "pressure_loss_psi": dw_pa * _PA_TO_PSI,
            "max_velocity_ft_s": max_velocity / _M_PER_FT,
            "inlet_pressure_psia": inp.inlet_pressure_kpa * _KPA_PER_PSIA,
        }
        if sonic is not None:
            imperial["sonic_velocity_ft_s"] = sonic / _M_PER_FT

    return As2360SizingResult(
        beta_ratio=beta,
        expansion_factor=e_val,
        reynolds_number=reynolds,
        discharge_coefficient=c_val,
        orifice_diameter_m=d_m,
        orifice_diameter_mm=d_mm,
        orifice_diameter_in=d_m / _D_LIMIT_IN_M,
        pressure_loss_pa=dw_pa,
        pressure_loss_kpa=dw_pa / 1000.0,
        max_velocity_m_s=max_velocity,
        sonic_velocity_m_s=sonic,
        pressure_ratio_t=pressure_ratio,
        relative_tapping_l1=l1,
        relative_tapping_l2=l2,
        is_limit_applicable=(d_m / _D_LIMIT_IN_M) < 1.0,
        critical_pressure_ratio=critical_ratio,
        is_choked=is_choked,
        limits_checklist=checklist,
        iterations=iterations,
        imperial_conversion=imperial,
        formula_ref={
            "pressure_ratio": "t = (P1 - dP)/P1 [AS 2360.1.1 §6.3.3]",
            "beta_ratio": "β = d/D（固定点迭代）[AS 2360.1.1 §8.3.2.1]",
            "expansion_factor": "ε = 1 - (0.41 + 0.35 β^4) dP/(k P1) [Gas]; 1 [Liquid] [§8.3.2.2]",
            "relative_tapping": "Flange: L1=L2=1/D_in; D & D/2: L1=1, L2=0.47; Corner: 0, 0 [§8.3.1.1]",
            "reynolds_number": "ReD = 4 qm/(π μ D) [§3.3.2]",
            "discharge_coefficient": "C = 0.5959 + 0.0312 β^2.1 - 0.184 β^8 + 0.0029 β^2.5 (10^6/ReD)^0.75 + min(0.039, 0.09 L1) β^4/(1-β^4) - 0.0337 L2 β^3 [§8.3.2.1]",
            "orifice_diameter": "d = sqrt(qm sqrt(1-β^4)/(ε (π/4) C sqrt(2 dP ρ))) [§8.3.2.1]",
            "pressure_loss": "Dw = (1 - β^1.9) dP [§8.4.1]",
            "max_velocity": "Vmax = 4 qm/(ρ β^2 π D^2 C)",
            "sonic_velocity": "a = sqrt(k P1/ρ) [Gas]",
            "limits": "AS 2360.1.1 §8.3.1 Limits checklist（XLS WS-CA-PR-007 SI B47-B57）；XLS B48 标签写 ReD≥3150 但公式阈值 31500.75，按公式值对齐",
            "as_standard": "AS 2360.1.1-1993 (R2016) §6.3.3 / §8.3 / §8.4",
        },
    )


__all__ = [
    "As2360LimitInput",
    "As2360LimitResult",
    "As2360SizingInput",
    "As2360SizingResult",
    "As2360InputError",
    "calc_as_2360_1_1_limit",
    "calc_as_2360_1_1_sizing",
]