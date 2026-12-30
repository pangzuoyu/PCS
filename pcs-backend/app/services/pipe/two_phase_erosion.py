"""API 14E 两相流冲蚀速度（SPEC §3.2.1 V1.8）。

公式：V_e = C / √ρ_mix（API 14E 5th Ed §4.3.2 Eq.4）
   C 因子（按服务类型，SPEC §3.2.1 表 3.2.1）：
     连续 service = 122
     间歇 service = 152.5
     耐蚀连续     = 183~244（默认 200）
     耐蚀间歇     = 305
   ρ_mix：两相流体积加权平均密度

Imperial 双单位（仅 imperial_units=True）：
   V_e(ft/s) = V_e(m/s) / 0.3048

Q-5（OpenWolf 登记）：C 因子 CONFIG 表未建，本批用 SYNTHETIC_TEST_DATA + confirmed_by 占位

覆盖范围（Worley 16.3 WS-CA-PR-003 对照）：
- 已覆盖：API 14E 冲蚀速度 V_e=C/√ρ（SI/Imperial）、API 14E 压降
  （calc_api14e_pressure_drop，均相密度 + Darcy-Weisbach）、Salama & Venkatesh
  冲蚀速度（calc_salama_venkatesh_erosion_velocity，批 6 新增）。
- 未覆盖：XLS 其它经验校核项；本模块不提供两相流型/持液率。
- 算法族差异：PCS 既有两相压降走 `two_phase_service` 的 L-M-Baker，
  与 API 14E 压降公式不互相替代；`calc_api14e_pressure_drop` 为独立函数，
  不改写既有两相服务。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final, Literal

from app.services.exceptions import PcsError

# C 因子默认值（按服务类型，SPEC §3.2.1 表 3.2.1 SI）
ServiceType = Literal[
    "CONTINUOUS",
    "INTERMITTENT",
    "CORROSIVE_CONTINUOUS",
    "CORROSIVE_INTERMITTENT",
]
_C_FACTOR_BY_SERVICE: Final[dict[str, float]] = {
    "CONTINUOUS": 122.0,
    "INTERMITTENT": 152.5,
    "CORROSIVE_CONTINUOUS": 200.0,
    "CORROSIVE_INTERMITTENT": 305.0,
}


class Api14eErosionInputError(PcsError):
    code = "API14E_EROSION_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class Api14eErosionInput:
    rho_mix_kg_m3: float
    service_type: ServiceType  # 决定 C 因子默认；显式 c_factor 非 None 时覆盖
    c_factor: float | None = None  # None 时按 service_type 查 _C_FACTOR_BY_SERVICE
    mass_flow_kg_s: float = 0.0
    pipe_diameter_m: float = 0.1
    imperial_units: bool = False


@dataclass(frozen=True)
class Api14eErosionResult:
    v_e_m_s: float
    actual_v_m_s: float
    is_erosion_safe: bool
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def _resolve_c_factor(inp: Api14eErosionInput) -> float:
    """解析 C 因子：显式 c_factor 非 None 时覆盖，否则按 service_type 查 dict。"""
    if inp.c_factor is not None:
        return inp.c_factor
    return _C_FACTOR_BY_SERVICE[inp.service_type]


def _validate_input(inp: Api14eErosionInput) -> None:
    if inp.rho_mix_kg_m3 <= 0:
        raise Api14eErosionInputError(f"ρ_mix={inp.rho_mix_kg_m3} 必须 > 0")
    c = _resolve_c_factor(inp)
    if not (50.0 <= c <= 400.0):
        raise Api14eErosionInputError(f"C 因子={c} 越界（API 14E 范围 50~400）")
    if inp.mass_flow_kg_s < 0:
        raise Api14eErosionInputError(f"mass_flow={inp.mass_flow_kg_s} 不能为负")
    if inp.pipe_diameter_m <= 0:
        raise Api14eErosionInputError(f"diameter={inp.pipe_diameter_m} 必须 > 0")


def calc_api14e_erosion_velocity(inp: Api14eErosionInput) -> Api14eErosionResult:
    _validate_input(inp)
    c = _resolve_c_factor(inp)
    v_e = c / math.sqrt(inp.rho_mix_kg_m3)
    q_m3_s = inp.mass_flow_kg_s / inp.rho_mix_kg_m3
    a_m2 = math.pi * inp.pipe_diameter_m**2 / 4.0
    v_actual = q_m3_s / a_m2
    is_safe = v_actual < v_e

    imperial = None
    if inp.imperial_units:
        imperial = {
            "v_e_ft_s": v_e / 0.3048,
            "actual_v_ft_s": v_actual / 0.3048,
        }

    return Api14eErosionResult(
        v_e_m_s=v_e,
        actual_v_m_s=v_actual,
        is_erosion_safe=is_safe,
        imperial_conversion=imperial,
        formula_ref={
            "erosion_velocity": "V_e = C / √ρ_mix [API 14E 5th Ed §4.3.2 Eq.4]",
            "c_factor_by_service": (
                "SPEC §3.2.1 表 3.2.1: CONTINUOUS=122 / INTERMITTENT=152.5 "
                "/ CORROSIVE_CONTINUOUS=183~244 / CORROSIVE_INTERMITTENT=305"
            ),
        },
    )


# ---------------------------------------------------------------------------
# WS-CA-PR-003 扩展：API 14E 两相压降 + Salama & Venkatesh 冲蚀速度
# ---------------------------------------------------------------------------

# XLS API14E (SI) 经验压降常数：DP/L[kPa/m] = 930.93·MF[kg/h]²/(ID[mm]⁵·ρ[kg/m³])
_API14E_DP_SI_CONSTANT: Final[float] = 930.93
_SALAMA_GRAVITY: Final[float] = 9.8  # XLS 用 9.8（非 9.81）
_SALAMA_PARTICLE_COEFFICIENT: Final[float] = 0.65
_PSI_TO_KPA: Final[float] = 6.894757293168361
_FT_TO_M: Final[float] = 0.3048


@dataclass(frozen=True)
class Api14ePressureDropInput:
    """API 14E 均相两相压降输入（XLS API14E (SI) r17-r22）。"""

    mass_flow_kg_s: float
    rho_mix_kg_m3: float
    pipe_diameter_m: float
    equivalent_length_m: float
    imperial_units: bool = False


@dataclass(frozen=True)
class Api14ePressureDropResult:
    pressure_drop_per_length_kpa_m: float
    pressure_drop_total_kpa: float
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def calc_api14e_pressure_drop(
    inp: Api14ePressureDropInput,
) -> Api14ePressureDropResult:
    """API 14E 均相压降（XLS 930.93 经验式；等价 Darcy f≈0.01488）。"""
    if inp.mass_flow_kg_s < 0:
        raise Api14eErosionInputError(
            f"mass_flow={inp.mass_flow_kg_s} 不能为负"
        )
    if inp.rho_mix_kg_m3 <= 0:
        raise Api14eErosionInputError(f"ρ_mix={inp.rho_mix_kg_m3} 必须 > 0")
    if inp.pipe_diameter_m <= 0:
        raise Api14eErosionInputError(
            f"diameter={inp.pipe_diameter_m} 必须 > 0"
        )
    if inp.equivalent_length_m < 0:
        raise Api14eErosionInputError(
            f"equivalent_length={inp.equivalent_length_m} 不能为负"
        )
    mf_kg_h = inp.mass_flow_kg_s * 3600.0
    id_mm = inp.pipe_diameter_m * 1000.0
    dp_per_m = (
        _API14E_DP_SI_CONSTANT
        * mf_kg_h**2
        / (id_mm**5 * inp.rho_mix_kg_m3)
    )
    dp_total = dp_per_m * inp.equivalent_length_m
    imperial = None
    if inp.imperial_units:
        imperial = {
            "pressure_drop_psi_per_100ft": (
                dp_per_m
                * (100.0 * _FT_TO_M)
                / _PSI_TO_KPA
            ),
        }
    return Api14ePressureDropResult(
        pressure_drop_per_length_kpa_m=dp_per_m,
        pressure_drop_total_kpa=dp_total,
        imperial_conversion=imperial,
        formula_ref={
            "pressure_drop": (
                "WS-CA-PR-003 API14E (SI) L21/L22: "
                "DP/L=930.93·MF²/(ID⁵·ρ) kPa/m; DP=DP/L·Le"
            ),
            "homogeneous_density": "ρ_mix（均相混合密度，输入）",
        },
    )


@dataclass(frozen=True)
class SalamaVenkateshErosionInput:
    """Salama & Venkatesh（OTC 4485, 1983）冲蚀速度输入。"""

    mass_flow_kg_s: float
    rho_mix_kg_m3: float
    pipe_diameter_m: float
    equivalent_length_m: float
    erosion_rate_mpy: float
    material_hardness_kpa: float
    sand_flow_rate: float
    erosive_wear_coefficient: float
    impingement_angle_coefficient: float
    dimensional_correction_factor: float
    imperial_units: bool = False


@dataclass(frozen=True)
class SalamaVenkateshErosionResult:
    v_e_m_s: float
    actual_v_m_s: float
    is_erosion_safe: bool
    pressure_drop_per_length_kpa_m: float
    pressure_drop_total_kpa: float
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def calc_salama_venkatesh_erosion_velocity(
    inp: SalamaVenkateshErosionInput,
) -> SalamaVenkateshErosionResult:
    """Salama & Venkatesh 冲蚀速度 + API 14E 压降（XLS Sal&Vent (SI) r23-r28）。"""
    if inp.mass_flow_kg_s < 0:
        raise Api14eErosionInputError(
            f"mass_flow={inp.mass_flow_kg_s} 不能为负"
        )
    if inp.rho_mix_kg_m3 <= 0:
        raise Api14eErosionInputError(f"ρ_mix={inp.rho_mix_kg_m3} 必须 > 0")
    if inp.pipe_diameter_m <= 0:
        raise Api14eErosionInputError(
            f"diameter={inp.pipe_diameter_m} 必须 > 0"
        )
    for name, value in (
        ("erosion_rate_mpy", inp.erosion_rate_mpy),
        ("material_hardness_kpa", inp.material_hardness_kpa),
        ("sand_flow_rate", inp.sand_flow_rate),
        ("erosive_wear_coefficient", inp.erosive_wear_coefficient),
        ("impingement_angle_coefficient", inp.impingement_angle_coefficient),
        ("dimensional_correction_factor", inp.dimensional_correction_factor),
    ):
        if value <= 0:
            raise Api14eErosionInputError(f"{name}={value} 必须 > 0")

    area_m2 = math.pi * inp.pipe_diameter_m**2 / 4.0
    v_e = math.sqrt(
        (
            inp.erosion_rate_mpy
            * _SALAMA_GRAVITY
            * inp.material_hardness_kpa
            * area_m2
        )
        / (
            inp.erosive_wear_coefficient
            * _SALAMA_PARTICLE_COEFFICIENT
            * inp.sand_flow_rate
            * inp.impingement_angle_coefficient
            * inp.dimensional_correction_factor
        )
    )
    q_m3_s = inp.mass_flow_kg_s / inp.rho_mix_kg_m3
    actual_v = q_m3_s / area_m2
    dp_per_m = (
        _API14E_DP_SI_CONSTANT
        * (inp.mass_flow_kg_s * 3600.0) ** 2
        / ((inp.pipe_diameter_m * 1000.0) ** 5 * inp.rho_mix_kg_m3)
    )
    dp_total = dp_per_m * inp.equivalent_length_m

    imperial = None
    if inp.imperial_units:
        imperial = {
            "v_e_ft_s": v_e / _FT_TO_M,
            "actual_v_ft_s": actual_v / _FT_TO_M,
            "pressure_drop_psi_per_100ft": (
                dp_per_m * (100.0 * _FT_TO_M) / _PSI_TO_KPA
            ),
        }
    return SalamaVenkateshErosionResult(
        v_e_m_s=v_e,
        actual_v_m_s=actual_v,
        is_erosion_safe=actual_v < v_e,
        pressure_drop_per_length_kpa_m=dp_per_m,
        pressure_drop_total_kpa=dp_total,
        imperial_conversion=imperial,
        formula_ref={
            "erosion_velocity": (
                "WS-CA-PR-003 Sal&Vent (SI) L26: "
                "V_e=√((h·9.8·P·A)/(K·0.65·Ws·b·A_dim))"
            ),
            "pressure_drop": (
                "WS-CA-PR-003 Sal&Vent (SI) L27/L28: "
                "DP/L=930.93·MF²/(ID⁵·ρ) kPa/m; DP=DP/L·Le"
            ),
            "source": "Salama & Venkatesh, OTC 4485 (1983)",
        },
    )


__all__ = [
    "Api14eErosionInput",
    "Api14eErosionResult",
    "Api14eErosionInputError",
    "Api14ePressureDropInput",
    "Api14ePressureDropResult",
    "SalamaVenkateshErosionInput",
    "SalamaVenkateshErosionResult",
    "calc_api14e_erosion_velocity",
    "calc_api14e_pressure_drop",
    "calc_salama_venkatesh_erosion_velocity",
]
