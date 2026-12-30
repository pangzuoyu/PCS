"""WS-CA-PR-008 立式两相分离器 sizing（纯计算）。

按 REF-CA-PR-008 Rev.3 SI 表逐格实现：
  1. 油/气/水体积流量、混合液密度、入口混合密度
  2. Souders-Brown Vmax、最小气相截面积、气相载荷直径
  3. 选定直径与截面积、实际 K 值
  4. 除雾器/内件/入口段切线高度与 BTL→LALL→LAL→NLL→LAH→LAHH 液位分段
  5. slug 占控制容积百分比
  6. 入口 / 气相出口 / 液相出口喷嘴最小内径

与既有服务的关系：
- `two_phase_separator_sizing_service` 是水平容器 REF-CA-PR-010 的 5 段流程，
  不含立式液位分段、除雾器/内件切线高度、slug 容积与喷嘴尺寸，故不复用。
- 本模块为 SI 口径。English 表可按精确单位换算为 SI 输入后调用；两表差异来源
  为英寸/毫米取整粒度（已在 reference fixture 登记）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError

_R_UNIVERSAL: Final[float] = 8.314  # J/(mol·K)，对齐 XLS SI 表
_KELVIN_OFFSET: Final[float] = 273.0  # XLS 用 273 + T(°C)
_MM_PER_M: Final[float] = 1000.0
_AUTO_DIAMETER_INCREMENT_MM: Final[float] = 10.0  # XLS ROUNDUP(...,-1)


class VerticalTwoPhaseSeparatorInputError(PcsError):
    """立式两相分离器 sizing 输入非法（422）。"""

    code = "VERTICAL_TWO_PHASE_SEPARATOR_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class VerticalTwoPhaseSeparatorInput:
    """WS-CA-PR-008 立式两相分离器输入（SI 单位）。

    流量为质量流量 kg/h（气相可用标准体积流量 + 分子量折算），密度 kg/m³，
    长度/直径 mm，速度 m/s，K 因子 m/s，时间 min，slug 容积 m³，
    喷嘴动量限值 rmV² 单位 kg/(m·s²)（XLS 列 M48/M51）。
    """

    # 物流输入
    oil_mass_flow_kg_h: float
    vapour_standard_flow_m3_h: float
    water_mass_flow_kg_h: float
    vapour_molecular_weight_kg_kmol: float
    oil_density_kg_m3: float
    vapour_density_kg_m3: float
    water_density_kg_m3: float
    standard_temperature_c: float = 15.6
    standard_pressure_kpa: float = 101.325

    # 分离器选型输入
    k_factor_m_s: float = 0.3
    slug_capacity_m3: float = 0.5
    manual_diameter_mm: float | None = None
    demister_installed: bool = True
    lah_to_lahh_min: float = 1.0
    lal_to_lah_min: float = 3.0
    lall_to_lal_min: float = 1.0

    # 指定最小高度/间距（mm；默认值对齐 008 SI 表 T27/T28/T29/T32/T35~T39）
    min_demister_to_top_tangent_mm: float = 150.0
    min_demister_allowance_mm: float = 150.0
    min_inlet_to_demister_mm: float = 600.0
    min_inlet_to_top_no_demister_mm: float = 900.0
    min_lah_to_lahh_mm: float = 150.0
    min_half_holdup_mm: float = 200.0
    min_lall_to_lal_mm: float = 150.0
    min_lahh_to_inlet_mm: float = 300.0
    bottom_to_lall_mm: float = 300.0

    # 喷嘴限值与指定最小内径
    inlet_device_rmv2_limit: float = 1500.0
    vapour_outlet_rmv2_limit: float = 3750.0
    liquid_outlet_velocity_limit_m_s: float = 1.0
    inlet_nozzle_specified_min_id_mm: float = 500.0
    vapour_outlet_specified_min_id_mm: float = 400.0
    liquid_outlet_specified_min_id_mm: float = 100.0


@dataclass(frozen=True)
class VerticalTwoPhaseSeparatorResult:
    """WS-CA-PR-008 立式两相分离器计算结果（SI 单位，长度含 mm 标注）。"""

    vapour_mass_flow_kg_h: float
    vapour_standard_flow_m3_h: float
    vapour_vol_flow_m3_h: float
    oil_vol_flow_m3_h: float
    water_vol_flow_m3_h: float
    vapour_vol_flow_m3_s: float
    mixed_liquid_vol_flow_m3_s: float
    mixed_liquid_density_kg_m3: float
    mixture_inlet_density_kg_m3: float
    sqrt_density_ratio: float
    max_allowable_velocity_m_s: float
    required_vapour_area_m2: float
    vapour_handling_diameter_mm: float
    diameter_used_mm: float
    vessel_cross_section_m2: float
    actual_k_m_s: float
    height_demister_to_top_tangent_mm: float | None
    demister_allowance_mm: float | None
    height_inlet_to_top_mm: float
    inlet_nozzle_allowance_mm: float
    height_lahh_to_inlet_mm: float
    height_lah_to_lahh_mm: float
    height_nll_to_lah_mm: float
    height_lal_to_nll_mm: float
    height_lall_to_lal_mm: float
    height_btl_to_lall_mm: float
    total_liquid_height_mm: float
    total_tan_tan_height_mm: float
    l_over_d_ratio: float
    slug_volume_pct_control: float
    slug_volume_warning: bool
    inlet_nozzle_required_velocity_m_s: float
    inlet_nozzle_min_id_mm: float
    inlet_nozzle_selected_id_mm: float
    vapour_outlet_required_velocity_m_s: float
    vapour_outlet_min_id_mm: float
    vapour_outlet_selected_id_mm: float
    liquid_outlet_required_velocity_m_s: float
    liquid_outlet_min_id_mm: float
    liquid_outlet_selected_id_mm: float
    formula_ref: dict[str, str]


def _excel_round(value: float, digits: int = 0) -> float:
    """Excel ROUND：四舍五入（half away from zero）。"""
    factor = 10.0**digits
    return math.floor(abs(value) * factor + 0.5) / factor * (
        1.0 if value >= 0 else -1.0
    )


def _excel_round_up(value: float, digits: int = 0) -> float:
    """Excel ROUNDUP：远离零方向向上取整。"""
    factor = 10.0**digits
    return math.ceil(abs(value) * factor - 1e-12) / factor * (
        1.0 if value >= 0 else -1.0
    )


def _validate_input(inp: VerticalTwoPhaseSeparatorInput) -> None:
    if inp.oil_mass_flow_kg_h < 0:
        raise VerticalTwoPhaseSeparatorInputError("oil_mass_flow_kg_h 不能为负")
    if inp.water_mass_flow_kg_h < 0:
        raise VerticalTwoPhaseSeparatorInputError("water_mass_flow_kg_h 不能为负")
    if inp.oil_mass_flow_kg_h + inp.water_mass_flow_kg_h <= 0:
        raise VerticalTwoPhaseSeparatorInputError("油水总质量流量必须 > 0")
    if inp.vapour_standard_flow_m3_h <= 0:
        raise VerticalTwoPhaseSeparatorInputError(
            "vapour_standard_flow_m3_h 必须 > 0"
        )
    if inp.vapour_molecular_weight_kg_kmol <= 0:
        raise VerticalTwoPhaseSeparatorInputError(
            "vapour_molecular_weight_kg_kmol 必须 > 0"
        )
    for fld in ("oil_density_kg_m3", "vapour_density_kg_m3", "water_density_kg_m3"):
        if getattr(inp, fld) <= 0:
            raise VerticalTwoPhaseSeparatorInputError(f"{fld} 必须 > 0")
    if inp.standard_pressure_kpa <= 0:
        raise VerticalTwoPhaseSeparatorInputError("standard_pressure_kpa 必须 > 0")
    if inp.standard_temperature_c <= -_KELVIN_OFFSET:
        raise VerticalTwoPhaseSeparatorInputError(
            "standard_temperature_c 低于绝对零度"
        )

    oil_vol = inp.oil_mass_flow_kg_h / inp.oil_density_kg_m3
    water_vol = inp.water_mass_flow_kg_h / inp.water_density_kg_m3
    total_liquid_mass = inp.oil_mass_flow_kg_h + inp.water_mass_flow_kg_h
    mixed_liquid_density = total_liquid_mass / (oil_vol + water_vol)
    if mixed_liquid_density <= inp.vapour_density_kg_m3:
        raise VerticalTwoPhaseSeparatorInputError(
            "混合液密度必须大于气相密度（SQRT 项非正）"
        )

    if inp.k_factor_m_s <= 0:
        raise VerticalTwoPhaseSeparatorInputError("k_factor_m_s 必须 > 0")
    if inp.slug_capacity_m3 < 0:
        raise VerticalTwoPhaseSeparatorInputError("slug_capacity_m3 不能为负")
    if inp.manual_diameter_mm is not None and inp.manual_diameter_mm <= 0:
        raise VerticalTwoPhaseSeparatorInputError("manual_diameter_mm 必须 > 0")
    for fld in ("lah_to_lahh_min", "lal_to_lah_min", "lall_to_lal_min"):
        if getattr(inp, fld) <= 0:
            raise VerticalTwoPhaseSeparatorInputError(f"{fld} 必须 > 0")
    for fld in (
        "min_demister_to_top_tangent_mm",
        "min_demister_allowance_mm",
        "min_inlet_to_demister_mm",
        "min_inlet_to_top_no_demister_mm",
        "min_lah_to_lahh_mm",
        "min_half_holdup_mm",
        "min_lall_to_lal_mm",
        "min_lahh_to_inlet_mm",
        "bottom_to_lall_mm",
    ):
        if getattr(inp, fld) < 0:
            raise VerticalTwoPhaseSeparatorInputError(f"{fld} 不能为负")
    for fld in (
        "inlet_device_rmv2_limit",
        "vapour_outlet_rmv2_limit",
        "liquid_outlet_velocity_limit_m_s",
        "inlet_nozzle_specified_min_id_mm",
        "vapour_outlet_specified_min_id_mm",
        "liquid_outlet_specified_min_id_mm",
    ):
        if getattr(inp, fld) <= 0:
            raise VerticalTwoPhaseSeparatorInputError(f"{fld} 必须 > 0")


def calc_vertical_two_phase_separator(
    inp: VerticalTwoPhaseSeparatorInput,
) -> VerticalTwoPhaseSeparatorResult:
    """执行 WS-CA-PR-008 立式两相分离器 sizing。"""
    _validate_input(inp)

    # 1. 气相质量流量（XLS M10）与三相体积流量
    vapour_mass_flow = (
        inp.vapour_standard_flow_m3_h
        * (
            inp.standard_pressure_kpa
            * 1000.0
            * inp.vapour_molecular_weight_kg_kmol
            / (
                _R_UNIVERSAL
                * (_KELVIN_OFFSET + inp.standard_temperature_c)
            )
        )
        / 1000.0
    )
    vapour_standard_flow = (
        vapour_mass_flow
        * 1000.0
        / inp.vapour_molecular_weight_kg_kmol
        * _R_UNIVERSAL
        * (_KELVIN_OFFSET + inp.standard_temperature_c)
        / (inp.standard_pressure_kpa * 1000.0)
    )
    vapour_vol_h = vapour_mass_flow / inp.vapour_density_kg_m3
    oil_vol_h = inp.oil_mass_flow_kg_h / inp.oil_density_kg_m3
    water_vol_h = inp.water_mass_flow_kg_h / inp.water_density_kg_m3
    mixed_liquid_density = (
        inp.oil_mass_flow_kg_h + inp.water_mass_flow_kg_h
    ) / (oil_vol_h + water_vol_h)
    vapour_vol_s = vapour_vol_h / 3600.0
    mixed_liquid_vol_s = (oil_vol_h + water_vol_h) / 3600.0
    mixture_inlet_density = (
        vapour_mass_flow
        + inp.oil_mass_flow_kg_h
        + inp.water_mass_flow_kg_h
    ) / (vapour_vol_h + oil_vol_h + water_vol_h)

    # 2. Souders-Brown 气相载荷
    sqrt_density_ratio = math.sqrt(
        (mixed_liquid_density - inp.vapour_density_kg_m3)
        / inp.vapour_density_kg_m3
    )
    max_allowable_velocity = inp.k_factor_m_s * sqrt_density_ratio
    required_vapour_area = vapour_vol_s / max_allowable_velocity
    vapour_handling_diameter_mm = _MM_PER_M * math.sqrt(
        4.0 * required_vapour_area / math.pi
    )

    # 3. 选定直径 / 截面积 / 实际 K
    if inp.manual_diameter_mm is None:
        diameter_used_mm = _excel_round_up(
            vapour_handling_diameter_mm, -1
        )
    else:
        diameter_used_mm = inp.manual_diameter_mm
    vessel_cross_section_m2 = (
        math.pi * diameter_used_mm**2 / 4.0 / 1e6
    )
    actual_k_m_s = vapour_vol_s / (
        sqrt_density_ratio * vessel_cross_section_m2
    )

    # 4. 顶部切线/除雾器/入口高度
    if inp.demister_installed:
        height_demister_to_top = max(
            inp.min_demister_to_top_tangent_mm,
            _excel_round(0.15 * diameter_used_mm, 0),
        )
        demister_allowance = inp.min_demister_allowance_mm
        height_inlet_to_top = _excel_round(
            max(
                inp.min_inlet_to_demister_mm,
                (0.85 * diameter_used_mm + 150.0)
                - demister_allowance
                - height_demister_to_top,
            ),
            0,
        )
    else:
        height_demister_to_top = None
        demister_allowance = None
        height_inlet_to_top = _excel_round(
            max(
                inp.min_inlet_to_top_no_demister_mm,
                0.7 * diameter_used_mm,
            ),
            0,
        )
    inlet_nozzle_allowance = _excel_round(
        inp.inlet_nozzle_specified_min_id_mm, 0
    )
    height_lahh_to_inlet = _excel_round_up(
        max(
            300.0,
            0.3 * diameter_used_mm,
            inp.min_lahh_to_inlet_mm,
        ),
        0,
    )

    # 5. 液位分段（BTL → LALL → LAL → NLL → LAH → LAHH）
    liquid_vol_h = oil_vol_h + water_vol_h
    height_lah_to_lahh = max(
        inp.min_lah_to_lahh_mm,
        _excel_round(
            (liquid_vol_h / 60.0)
            * 1000.0
            * inp.lah_to_lahh_min
            / vessel_cross_section_m2,
            0,
        ),
    )
    height_nll_to_lah = max(
        inp.min_half_holdup_mm,
        _excel_round(
            ((liquid_vol_h / 60.0) * (inp.lal_to_lah_min / 2.0))
            * 1000.0
            / vessel_cross_section_m2,
            0,
        ),
    )
    height_lal_to_nll = max(
        inp.min_half_holdup_mm,
        _excel_round(
            (liquid_vol_h / 60.0)
            * 1000.0
            * (inp.lal_to_lah_min / 2.0)
            / vessel_cross_section_m2,
            0,
        ),
    )
    height_lall_to_lal = max(
        inp.min_lall_to_lal_mm,
        _excel_round(
            (liquid_vol_h / 60.0)
            * 1000.0
            * inp.lall_to_lal_min
            / vessel_cross_section_m2,
            0,
        ),
    )
    height_btl_to_lall = inp.bottom_to_lall_mm
    total_liquid_height = (
        height_lah_to_lahh
        + height_nll_to_lah
        + height_lal_to_nll
        + height_lall_to_lal
        + height_btl_to_lall
    )

    # 6. slug 占 NLL~LAH 控制容积百分比
    slug_pct = (
        inp.slug_capacity_m3
        * 100.0
        / (vessel_cross_section_m2 * height_nll_to_lah / 1000.0)
    )

    # 7. 总切线高与 L/D
    total_tan_tan_height = total_liquid_height + sum(
        h
        for h in (
            height_demister_to_top,
            demister_allowance,
            height_inlet_to_top,
            inlet_nozzle_allowance,
            height_lahh_to_inlet,
        )
        if h is not None
    )
    l_over_d_ratio = _excel_round(
        total_tan_tan_height / diameter_used_mm, 1
    )

    # 8. 喷嘴最小内径
    inlet_nozzle_required_velocity = math.sqrt(
        inp.inlet_device_rmv2_limit / mixture_inlet_density
    )
    inlet_nozzle_min_id = _MM_PER_M * math.sqrt(
        4.0
        * (vapour_vol_s + mixed_liquid_vol_s)
        / (math.pi * inlet_nozzle_required_velocity)
    )
    vapour_outlet_required_velocity = math.sqrt(
        inp.vapour_outlet_rmv2_limit / inp.vapour_density_kg_m3
    )
    vapour_outlet_min_id = _MM_PER_M * math.sqrt(
        4.0
        * vapour_vol_s
        / (math.pi * vapour_outlet_required_velocity)
    )
    liquid_outlet_required_velocity = (
        inp.liquid_outlet_velocity_limit_m_s
    )
    liquid_outlet_min_id = _MM_PER_M * math.sqrt(
        4.0
        * mixed_liquid_vol_s
        / (math.pi * liquid_outlet_required_velocity)
    )

    formula_ref = {
        "vapour_flow": (
            "WS-CA-PR-008 SI 行10: M10=M13*(101325*MW/(8.314*(273+T_std)))/1000"
            "（P std kPa→Pa，R=8.314）"
        ),
        "volumetric_and_density": (
            "WS-CA-PR-008 SI AE12=AE10/AE11 等；AE14 混合液密度、AE16 入口混合密度"
        ),
        "vapour_sizing": (
            "WS-CA-PR-008 SI 行17-21: Vmax=K*SQRT((rhoL-rhoV)/rhoV)，"
            "Amin=Q/Vmax，D=1000*SQRT(4*Amin/pi)，D_used=ROUNDUP(D,-1)"
        ),
        "heights": (
            "WS-CA-PR-008 SI 行27-40: 顶部段 M27/M28/M29(:M45)、"
            "液位段 M35-M39 与总液高 M40"
        ),
        "slug": (
            "WS-CA-PR-008 SI G43=slug*100/(AE21*M36/1000)（NLL→LAH 控制容积）"
        ),
        "total_height": (
            "WS-CA-PR-008 SI M45=M40+SUM(M27:M32)，AI45=ROUND(M45/M21,1)"
        ),
        "nozzles": (
            "WS-CA-PR-008 SI 行48-55: 入口 V=SQRT(rmVm2/rho_in)，"
            "气相出口 V=SQRT(rvVv2/rhoV)，液相出口 V=1 m/s；"
            "ID=1000*SQRT(4*Q/(pi*V))"
        ),
    }

    return VerticalTwoPhaseSeparatorResult(
        vapour_mass_flow_kg_h=vapour_mass_flow,
        vapour_standard_flow_m3_h=vapour_standard_flow,
        vapour_vol_flow_m3_h=vapour_vol_h,
        oil_vol_flow_m3_h=oil_vol_h,
        water_vol_flow_m3_h=water_vol_h,
        vapour_vol_flow_m3_s=vapour_vol_s,
        mixed_liquid_vol_flow_m3_s=mixed_liquid_vol_s,
        mixed_liquid_density_kg_m3=mixed_liquid_density,
        mixture_inlet_density_kg_m3=mixture_inlet_density,
        sqrt_density_ratio=sqrt_density_ratio,
        max_allowable_velocity_m_s=max_allowable_velocity,
        required_vapour_area_m2=required_vapour_area,
        vapour_handling_diameter_mm=vapour_handling_diameter_mm,
        diameter_used_mm=diameter_used_mm,
        vessel_cross_section_m2=vessel_cross_section_m2,
        actual_k_m_s=actual_k_m_s,
        height_demister_to_top_tangent_mm=height_demister_to_top,
        demister_allowance_mm=demister_allowance,
        height_inlet_to_top_mm=height_inlet_to_top,
        inlet_nozzle_allowance_mm=inlet_nozzle_allowance,
        height_lahh_to_inlet_mm=height_lahh_to_inlet,
        height_lah_to_lahh_mm=height_lah_to_lahh,
        height_nll_to_lah_mm=height_nll_to_lah,
        height_lal_to_nll_mm=height_lal_to_nll,
        height_lall_to_lal_mm=height_lall_to_lal,
        height_btl_to_lall_mm=height_btl_to_lall,
        total_liquid_height_mm=total_liquid_height,
        total_tan_tan_height_mm=total_tan_tan_height,
        l_over_d_ratio=l_over_d_ratio,
        slug_volume_pct_control=slug_pct,
        slug_volume_warning=slug_pct > 100.0,
        inlet_nozzle_required_velocity_m_s=inlet_nozzle_required_velocity,
        inlet_nozzle_min_id_mm=inlet_nozzle_min_id,
        inlet_nozzle_selected_id_mm=inp.inlet_nozzle_specified_min_id_mm,
        vapour_outlet_required_velocity_m_s=(
            vapour_outlet_required_velocity
        ),
        vapour_outlet_min_id_mm=vapour_outlet_min_id,
        vapour_outlet_selected_id_mm=(
            inp.vapour_outlet_specified_min_id_mm
        ),
        liquid_outlet_required_velocity_m_s=(
            liquid_outlet_required_velocity
        ),
        liquid_outlet_min_id_mm=liquid_outlet_min_id,
        liquid_outlet_selected_id_mm=(
            inp.liquid_outlet_specified_min_id_mm
        ),
        formula_ref=formula_ref,
    )


__all__ = [
    "VerticalTwoPhaseSeparatorInput",
    "VerticalTwoPhaseSeparatorInputError",
    "VerticalTwoPhaseSeparatorResult",
    "calc_vertical_two_phase_separator",
]
