"""PSV 其他有标准闭式解的泄放工况。

当前仅保留有明确标准公式的液体热膨胀工况：
- API 521 7th Ed. §4.4.12 Eq. 2（SI）：
    q = α_v · Φ / (1000 · d · c)   m³/s
  α_v 体膨胀系数 1/°C，Φ 热输入 W，d 相对密度（水=1），c 比热 J/(kg·K)。
- HG/T 20570.2-95 §7.0.1：
    V = B · H / (Gl · Cp)   m³/h
  B 体膨胀系数 1/°C，H 最大热输入 kJ/h，Gl 液体密度 kg/m³，Cp 比热 kJ/(kg·°C)。
  两式单位换算后等价。

阀门关闭段塞、反应失控等无统一闭式公式的工况不在此服务中伪造公式；
由 profile 能力门在 API 层明确拒绝。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.services.exceptions import PcsError

StandardCode = Literal["API", "HG"]


@dataclass(frozen=True)
class OtherCaseFormulaRef:
    standard: str
    version: str
    clause: str


@dataclass(frozen=True)
class ThermalExpansionInput:
    """液体热膨胀（封闭液体受热）工况输入。

    - alpha_v_per_c: 体膨胀系数 1/°C
    - heat_input_w: 最大正常热输入 W
    - specific_heat_j_per_kg_k: 定压比热 J/(kg·K)
    - relative_density: 相对密度 d（相对水，API 521）；缺省由 rho_L_kg_m3/1000 推
    - rho_L_kg_m3: 液体密度 kg/m³（HG Gl）；缺省由 d×1000 推
    """

    alpha_v_per_c: float
    heat_input_w: float
    specific_heat_j_per_kg_k: float = 4186.8
    relative_density: float | None = None
    rho_L_kg_m3: float | None = None


@dataclass(frozen=True)
class ThermalExpansionResult:
    relief_mass_flow_kgs: float
    relief_volume_flow_m3s: float
    rho_L_kg_m3: float
    formula_ref: OtherCaseFormulaRef


class PsvOtherCaseInputError(PcsError):
    """PSV 其他工况输入不合法（422）。"""

    code = "PSV_INPUT_ERROR"
    status = 422


def _resolve_properties(inp: ThermalExpansionInput) -> tuple[float, float]:
    """返回 (relative_density, rho_L_kg_m3)，并校验一致性。"""
    if inp.relative_density is not None and inp.relative_density <= 0:
        raise PsvOtherCaseInputError(
            f"relative_density={inp.relative_density} 必须 > 0"
        )
    if inp.rho_L_kg_m3 is not None and inp.rho_L_kg_m3 <= 0:
        raise PsvOtherCaseInputError(f"rho_L_kg_m3={inp.rho_L_kg_m3} 必须 > 0")
    if inp.relative_density is None and inp.rho_L_kg_m3 is None:
        raise PsvOtherCaseInputError(
            "relative_density 与 rho_L_kg_m3 至少提供一个"
        )
    relative_density = (
        inp.relative_density
        if inp.relative_density is not None
        else inp.rho_L_kg_m3 / 1000.0  # type: ignore[operator]
    )
    rho_l = (
        inp.rho_L_kg_m3
        if inp.rho_L_kg_m3 is not None
        else relative_density * 1000.0
    )
    return relative_density, rho_l


def _validate(inp: ThermalExpansionInput) -> None:
    if inp.alpha_v_per_c <= 0:
        raise PsvOtherCaseInputError(
            f"alpha_v_per_c={inp.alpha_v_per_c} 必须 > 0"
        )
    if inp.heat_input_w <= 0:
        raise PsvOtherCaseInputError(
            f"heat_input_w={inp.heat_input_w} 必须 > 0"
        )
    if inp.specific_heat_j_per_kg_k <= 0:
        raise PsvOtherCaseInputError(
            f"specific_heat_j_per_kg_k={inp.specific_heat_j_per_kg_k} 必须 > 0"
        )


def calc_thermal_expansion_case_api521(
    inp: ThermalExpansionInput,
) -> ThermalExpansionResult:
    """API 521 7th Ed. §4.4.12 Eq. 2 液体热膨胀泄放量。"""
    _validate(inp)
    d, rho_l = _resolve_properties(inp)
    volume_flow_m3s = (
        inp.alpha_v_per_c
        * inp.heat_input_w
        / (1000.0 * d * inp.specific_heat_j_per_kg_k)
    )
    return ThermalExpansionResult(
        relief_mass_flow_kgs=volume_flow_m3s * rho_l,
        relief_volume_flow_m3s=volume_flow_m3s,
        rho_L_kg_m3=rho_l,
        formula_ref=OtherCaseFormulaRef(
            standard="API_521",
            version="7th",
            clause="§4.4.12 Eq.2",
        ),
    )


def calc_thermal_expansion_case_hg20570(
    inp: ThermalExpansionInput,
) -> ThermalExpansionResult:
    """HG/T 20570.2-95 §7.0.1 液体膨胀泄放量。"""
    _validate(inp)
    _, rho_l = _resolve_properties(inp)
    heat_kj_per_h = inp.heat_input_w * 3.6
    cp_kj_per_kg_c = inp.specific_heat_j_per_kg_k / 1000.0
    volume_flow_m3h = (
        inp.alpha_v_per_c
        * heat_kj_per_h
        / (rho_l * cp_kj_per_kg_c)
    )
    volume_flow_m3s = volume_flow_m3h / 3600.0
    return ThermalExpansionResult(
        relief_mass_flow_kgs=volume_flow_m3s * rho_l,
        relief_volume_flow_m3s=volume_flow_m3s,
        rho_L_kg_m3=rho_l,
        formula_ref=OtherCaseFormulaRef(
            standard="HG_T_20570.2",
            version="1995",
            clause="§7.0.1",
        ),
    )


def calc_thermal_expansion_case(
    inp: ThermalExpansionInput,
    *,
    standard: StandardCode = "API",
    version: str = "",
) -> ThermalExpansionResult:
    if standard == "API":
        return calc_thermal_expansion_case_api521(inp)
    if standard == "HG":
        return calc_thermal_expansion_case_hg20570(inp)
    raise PsvOtherCaseInputError(
        f"standard={standard} version={version} 无热膨胀工况公式"
    )


__all__ = [
    "OtherCaseFormulaRef",
    "ThermalExpansionInput",
    "ThermalExpansionResult",
    "calc_thermal_expansion_case",
    "calc_thermal_expansion_case_api521",
    "calc_thermal_expansion_case_hg20570",
    "PsvOtherCaseInputError",
]
