"""PSV 外部火灾工况泄放量计算。

标准依据：
- API 521 7th Ed. §4.4.13.2.4.2 Eq. 7/8（SI）：Q = C · F · A_w^0.82，
  C = 43 200（有足够排水/消防）或 70 900（无足够排水/消防）；炼油厂常见 7.6 m 润湿高度上限。
- GB/T 150.1-2011 附录 B.7.4 / GB/T 150.1-2024 附录 B 火灾工况：
    无保温 Ws = 2.55e5 · F · A^0.82 / q  (kg/h)
    有保温 Ws = 2.61 · (650 - t) · λ · A^0.82 / (δ · q)  (kg/h)
- HG/T 20570.2-95 §7.0.10：与 GB/T 150.1 同一火灾泄放量公式，作为 HG 路径溯源。

所有结果返回到 kg/s，热量返回到 W；公式溯源结构化。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final, Literal

from app.services.exceptions import PcsError

VesselShape = Literal["VERTICAL", "HORIZONTAL", "SPHERE"]
HeadType = Literal["HEMISPHERICAL", "ELLIPTICAL", "FLAT"]
StandardCode = Literal["API", "GB", "HG"]


@dataclass(frozen=True)
class FireCaseFormulaRef:
    """火灾工况公式溯源。"""

    standard: str
    version: str
    clause: str


@dataclass(frozen=True)
class FireCaseInput:
    """火灾工况输入（SI 单位）。

    - D_m: 容器直径 m
    - H_m: 立式高度 / 卧式长度 m（球罐忽略）
    - liquid_level_fraction: 正常液位占容器高度比例 [0, 1]
    - environment_factor_F: 环境因子 F（API 521 Table 5 / GB/T 150.1 B.7.4）
    - h_fg_j_per_kg: 气化潜热 J/kg
    - vessel_type: VERTICAL / HORIZONTAL / SPHERE
    - head_type: 卧式封头型式 HEMISPHERICAL / ELLIPTICAL / FLAT
    - adequate_drainage_and_firefighting: API 521 Eq.7/8 判据（False 取保守 70 900）
    - bottom_elevation_m: 容器底部距地面高度 m（润湿高度 7.6 m / 球罐 7.5 m 上限）
    - insulation_* / relieving_temperature_c: GB/HG 保温火灾工况必填
    - phase / rho_L_kg_m3: 体积流量换算用
    """

    D_m: float
    H_m: float
    liquid_level_fraction: float
    environment_factor_F: float
    h_fg_j_per_kg: float
    vessel_type: str = "VERTICAL"
    head_type: str = "ELLIPTICAL"
    adequate_drainage_and_firefighting: bool = False
    bottom_elevation_m: float = 0.0
    is_insulated: bool = False
    insulation_thickness_m: float | None = None
    insulation_conductivity_kj_per_m_h_c: float | None = None
    relieving_temperature_c: float | None = None
    phase: str = "VAPOR"
    rho_L_kg_m3: float = 800.0


@dataclass(frozen=True)
class FireCaseResult:
    wetted_area_m2: float
    heat_input_w: float
    relief_mass_flow_kgs: float
    relief_volume_flow_m3s: float
    h_fg_j_per_kg: float
    c_factor: float | None
    F_factor: float
    formula_ref: FireCaseFormulaRef


_API521_EXPONENT: Final[float] = 0.82
_API521_C_ADEQUATE_DRAINAGE: Final[float] = 43_200.0
_API521_C_INADEQUATE_DRAINAGE: Final[float] = 70_900.0
_API521_FIRE_EXPOSURE_HEIGHT_M: Final[float] = 7.6

_GB_FIRE_COEFFICIENT: Final[float] = 2.55e5
_GB_INSULATED_COEFFICIENT: Final[float] = 2.61
_GB_SPHERE_MIN_AREA_FACTOR: Final[float] = 1.57
_GB_SPHERE_EXPOSURE_HEIGHT_M: Final[float] = 7.5


class PsvFireCaseInputError(PcsError):
    """PSV 火灾工况输入不合法（422）。"""

    code = "PSV_INPUT_ERROR"
    status = 422


def _resolve_vessel_type(vessel_type: str) -> str:
    normalized = vessel_type.upper()
    if normalized not in ("VERTICAL", "HORIZONTAL", "SPHERE"):
        raise PsvFireCaseInputError(
            f"vessel_type={vessel_type} 不支持（VERTICAL / HORIZONTAL / SPHERE）",
            details={"vessel_type": vessel_type},
        )
    return normalized


def _resolve_head_type(head_type: str) -> str:
    normalized = head_type.upper()
    if normalized not in ("HEMISPHERICAL", "ELLIPTICAL", "FLAT"):
        raise PsvFireCaseInputError(
            f"head_type={head_type} 不支持（HEMISPHERICAL / ELLIPTICAL / FLAT）",
            details={"head_type": head_type},
        )
    return normalized


def _head_area_per_end(D: float, head_type: str) -> float:
    """单个封头外表面积 m²（按封头型式取几何近似）。"""
    if head_type == "HEMISPHERICAL":
        return math.pi * D * D / 2.0
    if head_type == "ELLIPTICAL":
        # 2:1 椭圆封头（标准椭圆）
        return 1.084 * D * D
    return math.pi * D * D / 4.0


def _wetted_area_api521(inp: FireCaseInput) -> float:
    vessel = _resolve_vessel_type(inp.vessel_type)
    D = inp.D_m
    if vessel == "VERTICAL":
        liquid_height = inp.H_m * inp.liquid_level_fraction
        exposed_height = max(
            0.0,
            min(liquid_height, _API521_FIRE_EXPOSURE_HEIGHT_M - inp.bottom_elevation_m),
        )
        return math.pi * D * exposed_height
    if vessel == "HORIZONTAL":
        # 卧式容器：润湿高度受 7.6 m 限制；按液位比例近似圆柱润湿弧长与封头润湿比例
        effective_height = max(
            0.0,
            min(D, _API521_FIRE_EXPOSURE_HEIGHT_M - inp.bottom_elevation_m),
        )
        liquid_fraction = min(1.0, effective_height / D) * inp.liquid_level_fraction
        # 圆截面被液位浸润的弧角 θ = 2·acos(1 - 2f)
        wetted_angle = 2.0 * math.acos(max(-1.0, min(1.0, 1.0 - 2.0 * liquid_fraction)))
        cylinder_area = 0.5 * wetted_angle * D * inp.H_m
        head_area = 2.0 * _head_area_per_end(D, _resolve_head_type(inp.head_type)) * liquid_fraction
        return cylinder_area + head_area
    # SPHERE：API 521 取最低 7.6 m 高度范围，且不小于 1.57 D²
    zone_height = max(
        0.0,
        min(D, _API521_FIRE_EXPOSURE_HEIGHT_M - inp.bottom_elevation_m),
    )
    cap_area = math.pi * D * zone_height
    return max(_GB_SPHERE_MIN_AREA_FACTOR * D * D, cap_area)


def _wetted_area_gb(inp: FireCaseInput) -> float:
    vessel = _resolve_vessel_type(inp.vessel_type)
    D = inp.D_m
    if vessel == "VERTICAL":
        return math.pi * D * inp.H_m * inp.liquid_level_fraction
    if vessel == "HORIZONTAL":
        head = _resolve_head_type(inp.head_type)
        if head == "HEMISPHERICAL":
            effective_length = inp.H_m
        elif head == "ELLIPTICAL":
            effective_length = inp.H_m + 0.3 * D
        else:
            effective_length = inp.H_m
        return math.pi * D * effective_length
    # 球罐：取 max(1.57 D², 距地 7.5 m 以下外表面)
    zone_height = max(
        0.0,
        min(D, _GB_SPHERE_EXPOSURE_HEIGHT_M - inp.bottom_elevation_m),
    )
    return max(
        _GB_SPHERE_MIN_AREA_FACTOR * D * D,
        math.pi * D * zone_height,
    )


def _volume_flow(relief_mass_flow_kgs: float, inp: FireCaseInput) -> float:
    if inp.phase == "LIQUID":
        return relief_mass_flow_kgs / inp.rho_L_kg_m3
    return relief_mass_flow_kgs / 1.2


def calc_fire_case_api521(inp: FireCaseInput) -> FireCaseResult:
    """API 521 7th Ed. §4.4.13.2.4.2 Eq.7/8 外部火灾泄放量。"""
    _validate(inp)
    A_w = _wetted_area_api521(inp)
    c_factor = (
        _API521_C_ADEQUATE_DRAINAGE
        if inp.adequate_drainage_and_firefighting
        else _API521_C_INADEQUATE_DRAINAGE
    )
    heat_input_w = c_factor * (A_w ** _API521_EXPONENT) * inp.environment_factor_F
    relief_mass_flow_kgs = heat_input_w / inp.h_fg_j_per_kg

    return FireCaseResult(
        wetted_area_m2=A_w,
        heat_input_w=heat_input_w,
        relief_mass_flow_kgs=relief_mass_flow_kgs,
        relief_volume_flow_m3s=_volume_flow(relief_mass_flow_kgs, inp),
        h_fg_j_per_kg=inp.h_fg_j_per_kg,
        c_factor=c_factor,
        F_factor=inp.environment_factor_F,
        formula_ref=FireCaseFormulaRef(
            standard="API_521",
            version="7th",
            clause="§4.4.13.2.4.2 Eq.7/8 & Table 5",
        ),
    )


def _gb_fire_case(
    inp: FireCaseInput,
    *,
    standard: str,
    version: str,
    clause: str,
) -> FireCaseResult:
    _validate(inp)
    A_w = _wetted_area_gb(inp)
    q_kj_per_kg = inp.h_fg_j_per_kg / 1000.0
    if not inp.is_insulated:
        ws_kg_per_h = (
            _GB_FIRE_COEFFICIENT
            * inp.environment_factor_F
            * (A_w ** _API521_EXPONENT)
            / q_kj_per_kg
        )
        c_factor = None
    else:
        if inp.relieving_temperature_c is None:
            raise PsvFireCaseInputError(
                "保温火灾工况必须提供 relieving_temperature_c（泄放压力下饱和温度 °C）"
            )
        if inp.insulation_thickness_m is None or inp.insulation_thickness_m <= 0:
            raise PsvFireCaseInputError(
                "保温火灾工况必须提供正数 insulation_thickness_m（m）"
            )
        if (
            inp.insulation_conductivity_kj_per_m_h_c is None
            or inp.insulation_conductivity_kj_per_m_h_c <= 0
        ):
            raise PsvFireCaseInputError(
                "保温火灾工况必须提供正数 insulation_conductivity_kj_per_m_h_c"
            )
        delta_t = max(0.0, 650.0 - inp.relieving_temperature_c)
        ws_kg_per_h = (
            _GB_INSULATED_COEFFICIENT
            * delta_t
            * inp.insulation_conductivity_kj_per_m_h_c
            * (A_w ** _API521_EXPONENT)
            / (inp.insulation_thickness_m * q_kj_per_kg)
        )
        c_factor = None

    relief_mass_flow_kgs = ws_kg_per_h / 3600.0
    return FireCaseResult(
        wetted_area_m2=A_w,
        heat_input_w=relief_mass_flow_kgs * inp.h_fg_j_per_kg,
        relief_mass_flow_kgs=relief_mass_flow_kgs,
        relief_volume_flow_m3s=_volume_flow(relief_mass_flow_kgs, inp),
        h_fg_j_per_kg=inp.h_fg_j_per_kg,
        c_factor=c_factor,
        F_factor=inp.environment_factor_F,
        formula_ref=FireCaseFormulaRef(standard=standard, version=version, clause=clause),
    )


def calc_fire_case_gb150_v2011(inp: FireCaseInput) -> FireCaseResult:
    """GB/T 150.1-2011 附录 B.7.4 火灾工况泄放量。"""
    return _gb_fire_case(
        inp,
        standard="GB_T_150.1-2011",
        version="2011",
        clause="附录B.7.4",
    )


def calc_fire_case_gb150_v2024(inp: FireCaseInput) -> FireCaseResult:
    """GB/T 150.1-2024 附录 B 火灾工况泄放量（公式沿用 B.7.4 体系）。"""
    return _gb_fire_case(
        inp,
        standard="GB_T_150.1-2024",
        version="2024",
        clause="附录B 火灾工况",
    )


def calc_fire_case_hg20570(inp: FireCaseInput) -> FireCaseResult:
    """HG/T 20570.2-95 §7.0.10 火灾工况泄放量。"""
    return _gb_fire_case(
        inp,
        standard="HG_T_20570.2",
        version="1995",
        clause="§7.0.10",
    )


def calc_fire_case(
    inp: FireCaseInput,
    *,
    standard: StandardCode = "API",
    version: str = "7th",
) -> FireCaseResult:
    if standard == "API":
        return calc_fire_case_api521(inp)
    if standard == "GB":
        if version == "2011":
            return calc_fire_case_gb150_v2011(inp)
        if version in ("2024", "7th", ""):
            return calc_fire_case_gb150_v2024(inp)
    if standard == "HG":
        return calc_fire_case_hg20570(inp)
    raise PsvFireCaseInputError(
        f"不支持的标准组合 standard={standard} version={version}",
        details={"standard": standard, "version": version},
    )


def _validate(inp: FireCaseInput) -> None:
    if inp.D_m <= 0:
        raise PsvFireCaseInputError(f"D_m={inp.D_m} 必须 > 0")
    if inp.H_m <= 0:
        raise PsvFireCaseInputError(f"H_m={inp.H_m} 必须 > 0")
    if not (0.0 <= inp.liquid_level_fraction <= 1.0):
        raise PsvFireCaseInputError(
            f"liquid_level_fraction={inp.liquid_level_fraction} 必须在 [0, 1]"
        )
    if inp.environment_factor_F < 0:
        raise PsvFireCaseInputError(
            f"environment_factor_F={inp.environment_factor_F} 必须 >= 0"
        )
    if inp.h_fg_j_per_kg <= 0:
        raise PsvFireCaseInputError(
            f"h_fg_j_per_kg={inp.h_fg_j_per_kg} 必须 > 0"
        )
    if inp.bottom_elevation_m < 0:
        raise PsvFireCaseInputError(
            f"bottom_elevation_m={inp.bottom_elevation_m} 必须 >= 0"
        )
    _resolve_vessel_type(inp.vessel_type)
    _resolve_head_type(inp.head_type)
    if inp.phase not in ("GAS", "VAPOR", "LIQUID"):
        raise PsvFireCaseInputError(
            f"phase={inp.phase!r} 不支持（GAS / VAPOR / LIQUID）"
        )
    if inp.phase == "LIQUID" and inp.rho_L_kg_m3 <= 0:
        raise PsvFireCaseInputError(
            f"phase=LIQUID 时 rho_L_kg_m3={inp.rho_L_kg_m3} 必须 > 0"
        )


__all__ = [
    "FireCaseInput",
    "FireCaseResult",
    "FireCaseFormulaRef",
    "calc_fire_case",
    "calc_fire_case_api521",
    "calc_fire_case_gb150_v2011",
    "calc_fire_case_gb150_v2024",
    "calc_fire_case_hg20570",
    "PsvFireCaseInputError",
]
