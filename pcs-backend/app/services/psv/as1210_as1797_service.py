"""WS-CA-PR-025 AS 1210 / AS 1797 主路径计算。

覆盖 Worley 16.3 ``WS-CA-PR-025.xls`` SI sheet 的三大计算块：

1. 火灾泄放（API 520 液化气 / 非液化气 + AS 1210 液化气 / 非液化气
   双路径，含润湿/暴露面积、Kd/Kb 面积、HYSYS 流量面积对照）；
2. AS 1797 管破裂（临界流压力、液/气/闪蒸两相泄放量、气液分配与面积）；
3. 控制阀失效 / 出口堵塞（阀门气液容量、阻塞气相、入口阀失效、气体串流）。

既有 ``as1210_overpressure_service.py`` 的 MAWP / 压力系数 1.10/1.20 设定压力
与简化火灾路径保持不变；本模块专用于 WS-CA-PR-025 的逐格工程口径。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final, Literal

from app.services.exceptions import PcsError

_STD_API: Final = "API520"
_STD_AS: Final = "AS1210"
_STD_AS1797: Final = "AS1797"


class As1210As1797InputError(PcsError):
    """WS-CA-PR-025 输入校验失败（422）。"""

    code = "AS1210_AS1797_INPUT_ERROR"
    status = 422


FireStandard = Literal["API520", "AS1210", "AS1797"]
Orientation = Literal["V", "H"]
ReliefPhase = Literal["V", "L", "B"]
TpSensitive = Literal["T", "P"]


@dataclass(frozen=True)
class FireReliefInput:
    standard: FireStandard
    design_pressure_kpag: float
    overpressure_pct: float
    insulation_factor: float
    orientation: Orientation
    vessel_od_mm: float
    vessel_tt_mm: float
    tan_line_above_grade_mm: float
    liquid_level_above_grade_mm: float
    k_cp_cv: float
    molecular_weight: float
    compressibility: float
    wetted_vessel: bool
    api_kd: float
    api_latent_heat_kj_kg: float
    api_well_drained: bool
    api_relief_temp_c: float
    api_kb: float
    as_kd: float
    as_latent_heat_kj_kg: float
    as_well_drained: bool
    as_relief_temp_c: float
    as_kb: float
    hysys_relief_load_api_kg_hr: float
    hysys_relief_load_as_kg_hr: float
    operating_temp_c: float
    operating_pressure_kpag: float
    wall_temp_c: float
    input_relief_temp_c: float | None
    shell_specific_heat_kj_m3k: float
    shell_wall_thickness_mm: float
    gas_relief_temp_c: float
    min_operating_temp_at_dp_c: float
    tp_sensitive: TpSensitive
    vessel_inlet_flow_lb_s: float
    fire_kd: float
    fire_kb: float


@dataclass(frozen=True)
class FireReliefResult:
    relieving_pressure_kpaa: float
    api_coefficient: float
    as_coefficient: float
    api_wetted_area_m2: float
    as_wetted_area_m2: float
    api_heat_absorption_kw: float
    as_heat_absorption_kw: float
    api_relief_load_kg_hr: float
    as_relief_load_kg_hr: float
    api_required_area_mm2: float
    api_area_using_hysys_mm2: float
    as_required_area_mm2: float
    as_area_using_hysys_mm2: float
    selected_relief_load_kg_hr: float
    selected_required_area_mm2: float
    selected_area_using_hysys_mm2: float
    exposed_surface_area_m2: float
    api_non_liquefied_relief_load_kg_hr: float
    api_non_liquefied_required_area_mm2: float
    as_non_liquefied_relief_load_kg_hr: float
    as_non_liquefied_required_area_mm2: float
    vessel_volume_m3: float
    gas_density_kg_m3: float
    gas_mass_kg: float
    relief_constant_per_s: float


@dataclass(frozen=True)
class TubeRuptureInput:
    applicable: bool
    phase_relieved: ReliefPhase
    high_side_operating_pressure_kpag: float
    low_side_operating_pressure_kpag: float
    overpressure_pct: float
    tube_od_mm: float
    tube_wall_thickness_mm: float
    high_side_design_pressure_kpag: float
    low_side_design_pressure_kpag: float
    relief_temp_c: float
    liquid_density_kg_m3: float
    k_cp_cv: float
    molecular_weight: float
    compressibility: float
    expansion_factor_y: float
    kd: float
    kb: float
    kv: float
    flow_coefficient_c: float
    vapor_fraction_pct: float
    backpressure_kpaa: float
    liquid_full_both_sides: bool


@dataclass(frozen=True)
class TubeRuptureResult:
    relieving_pressure_kpaa: float
    high_side_critical_flow_pressure_kpaa: float
    pressure_difference_kpa: float
    calculation_type: str
    tube_inside_csa_mm2: float
    liquid_relief_rate_wl_kg_hr: float
    gas_density_kg_m3: float
    vapor_relief_rate_wv_kg_hr: float
    vapor_flowrate_kg_hr: float
    liquid_flowrate_kg_hr: float
    psv_critical_flow_pressure_kpaa: float
    psv_calculation_type: str
    relief_load_kg_hr: float
    required_area_mm2: float
    vapor_required_area_mm2: float
    liquid_required_area_mm2: float
    liquid_only_required_area_mm2: float
    vapor_only_required_area_mm2: float
    as1210_relief_valve_area_mm2: float
    rupture_disc_area_mm2: float


@dataclass(frozen=True)
class CvFailureInput:
    upstream_valve_cv: float
    cf: float
    normal_vapor_rate_kg_hr: float
    normal_liquid_rate_kg_hr: float
    liquid_vapor_pressure_kpag: float
    liquid_critical_pressure_kpag: float
    vessel_pressure_kpag: float
    design_pressure_kpag: float
    overpressure_pct: float
    relief_temp_c: float
    kd: float
    kb: float
    kv: float
    k_cp_cv: float
    molecular_weight: float
    compressibility: float
    liquid_density_kg_m3: float
    backpressure_kpaa: float


@dataclass(frozen=True)
class CvFailureResult:
    relieving_pressure_kpaa: float
    api_coefficient: float
    gas_density_kg_m3: float
    vapor_valve_capacity_kg_hr: float
    liquid_valve_capacity_kg_hr: float
    psv_calculation_type: str
    vapor_specific_gravity_factor: float
    expansion_factor_y: float
    expansion_factor_correction: float
    p1_bara: float
    p2_bara: float
    delta_p_bar: float
    subcritical_threshold_bar: float
    blocked_vapor_outlet_load_kg_hr: float
    blocked_vapor_outlet_area_mm2: float
    inlet_valve_failure_liquid_load_kg_hr: float
    inlet_valve_failure_liquid_area_mm2: float
    inlet_valve_failure_vapor_load_kg_hr: float
    inlet_valve_failure_vapor_area_mm2: float
    gas_blow_by_load_kg_hr: float
    gas_blow_by_area_mm2: float


def _api_coefficient(k: float) -> float:
    if k == 1.0:
        return 315.0
    return 520.0 * math.sqrt(
        k * (2.0 / (k + 1.0)) ** ((k + 1.0) / (k - 1.0))
    )


def _as_coefficient(k: float) -> float:
    if k == 1.0:
        return 2.4
    return 3.948 * math.sqrt(
        k * (2.0 / (k + 1.0)) ** ((k + 1.0) / (k - 1.0))
    )


def _as_wetted_area(
    orientation: Orientation,
    d_mm: float,
    tt_mm: float,
    tan_line_mm: float,
    level_mm: float,
    centerline_mm: float,
) -> float:
    d = d_mm / 1000.0
    tt = tt_mm / 1000.0
    if level_mm < 7620.0:
        return math.pi * d * ((tt + 0.5 * d) + d * 0.19)
    if orientation == "V":
        return math.pi * d * (
            (7500.0 - tan_line_mm + 0.25 * d_mm) / 1000.0 + d * 0.19 / 2.0
        )
    arg = 2.0 * (7500.0 - centerline_mm) / d_mm
    acos_arg = math.acos(max(-1.0, min(1.0, arg)))
    cylinder = (math.pi - acos_arg) * d * tt
    head = (
        (math.pi / 4.0 - (1.0 / 8.0) * (2.0 * acos_arg - math.sin(2.0 * acos_arg)))
        * d**2
        * 2.0
        * 1.09
        * 4.0
        / math.pi
    )
    return cylinder + head


def _api_wetted_area(
    orientation: Orientation,
    d_mm: float,
    tt_mm: float,
    tan_line_mm: float,
    level_mm: float,
    centerline_mm: float,
) -> float:
    d = d_mm / 1000.0
    head = 1.09 * d**2
    if orientation == "V":
        top_mm = 7500.0 if level_mm > 7500.0 else level_mm
        return math.pi * d * ((top_mm - tan_line_mm) / 1000.0) + head
    top_mm = 7500.0 if level_mm > 7500.0 else level_mm
    arg = 2.0 * (top_mm - centerline_mm) / d_mm
    acos_arg = math.acos(max(-1.0, min(1.0, arg)))
    cylinder = (math.pi - acos_arg) * d * (tt_mm / 1000.0)
    head_h = (
        (math.pi / 4.0 - (1.0 / 8.0) * (2.0 * acos_arg - math.sin(2.0 * acos_arg)))
        * d**2
        * 2.0
        * 1.09
        * 4.0
        / math.pi
    )
    return cylinder + head_h


def _api_area_from_load(
    load_kg_hr: float,
    coeff: float,
    kd: float,
    kb: float,
    p_kpaa: float,
    temp_c: float,
    mw: float,
    z: float,
) -> float:
    return (
        math.sqrt((temp_c * 9.0 / 5.0 + 492.0) * z / mw)
        * load_kg_hr
        / (0.45359 * coeff * kd * (p_kpaa / 6.8948) * kb)
        * 645.16
    )


def _as_area_from_load(
    load_kg_hr: float,
    coeff: float,
    kd: float,
    kb: float,
    p_kpaa: float,
    temp_c: float,
    mw: float,
    z: float,
) -> float:
    return load_kg_hr / (
        0.9117
        * coeff
        * kb
        * kd
        * math.sqrt(
            p_kpaa
            / 1000.0
            / (z * 8.314 * (temp_c + 273.15) / (mw * p_kpaa))
        )
    )


def _validate_fire(inp: FireReliefInput) -> None:
    if inp.overpressure_pct < 0 or inp.overpressure_pct > 21:
        raise As1210As1797InputError(
            f"overpressure_pct={inp.overpressure_pct} 必须在 0~21%"
        )
    if inp.insulation_factor < 0 or inp.insulation_factor > 1:
        raise As1210As1797InputError("insulation_factor 必须在 0~1")
    if inp.orientation not in ("V", "H"):
        raise As1210As1797InputError("orientation 必须是 V 或 H")
    if inp.vessel_od_mm <= 0 or inp.vessel_tt_mm <= 0:
        raise As1210As1797InputError("vessel_od_mm / vessel_tt_mm 必须 > 0")
    if inp.k_cp_cv <= 0.1 or inp.k_cp_cv > 2.0:
        raise As1210As1797InputError("k_cp_cv 必须在 (0.1, 2]")
    if inp.compressibility <= 0 or inp.compressibility > 1:
        raise As1210As1797InputError("compressibility 必须在 (0, 1]")
    if inp.standard.upper() not in (_STD_API, _STD_AS, _STD_AS1797):
        raise As1210As1797InputError(f"standard={inp.standard} 不受支持")


def calc_fire_relief(inp: FireReliefInput) -> FireReliefResult:
    _validate_fire(inp)

    p_kpaa = (
        inp.design_pressure_kpag * (1.0 + inp.overpressure_pct / 100.0) + 101.3
    )
    api_coeff = _api_coefficient(inp.k_cp_cv)
    as_coeff = _as_coefficient(inp.k_cp_cv)
    centerline_mm = inp.tan_line_above_grade_mm + inp.vessel_od_mm / 2.0

    api_area_raw = _api_wetted_area(
        inp.orientation,
        inp.vessel_od_mm,
        inp.vessel_tt_mm,
        inp.tan_line_above_grade_mm,
        inp.liquid_level_above_grade_mm,
        centerline_mm,
    )
    api_wetted = api_area_raw if inp.wetted_vessel else 0.0
    as_wetted = _as_wetted_area(
        inp.orientation,
        inp.vessel_od_mm,
        inp.vessel_tt_mm,
        inp.tan_line_above_grade_mm,
        inp.liquid_level_above_grade_mm,
        centerline_mm,
    )

    if inp.wetted_vessel:
        api_q = (
            (43.2 if inp.api_well_drained else 70.9)
            * inp.insulation_factor
            * api_wetted**0.82
        )
        as_q = (
            (43.2 if inp.as_well_drained else 72.0)
            * inp.insulation_factor
            * as_wetted**0.82
        )
        api_load = api_q / inp.api_latent_heat_kj_kg * 3600.0
        as_load = as_q / inp.as_latent_heat_kj_kg * 3600.0
        api_req_area = _api_area_from_load(
            api_load,
            api_coeff,
            inp.api_kd,
            inp.api_kb,
            p_kpaa,
            inp.api_relief_temp_c,
            inp.molecular_weight,
            inp.compressibility,
        )
        api_hysys_area = _api_area_from_load(
            inp.hysys_relief_load_api_kg_hr,
            api_coeff,
            inp.api_kd,
            inp.api_kb,
            p_kpaa,
            inp.api_relief_temp_c,
            inp.molecular_weight,
            inp.compressibility,
        )
        as_req_area = _as_area_from_load(
            as_load,
            as_coeff,
            inp.as_kd,
            inp.as_kb,
            p_kpaa,
            inp.as_relief_temp_c,
            inp.molecular_weight,
            inp.compressibility,
        )
        as_hysys_area = _as_area_from_load(
            inp.hysys_relief_load_as_kg_hr,
            as_coeff,
            inp.as_kd,
            inp.as_kb,
            p_kpaa,
            inp.as_relief_temp_c,
            inp.molecular_weight,
            inp.compressibility,
        )
    else:
        api_q = as_q = api_load = as_load = 0.0
        api_req_area = api_hysys_area = 0.0
        as_req_area = as_hysys_area = 0.0

    exposed_m2 = (
        math.pi * (inp.vessel_od_mm / 1000.0) * (inp.vessel_tt_mm / 1000.0)
        + 2.0 * 1.09 * (inp.vessel_od_mm / 1000.0) ** 2
    )
    relief_temp_used = (
        inp.input_relief_temp_c
        if inp.input_relief_temp_c is not None
        else p_kpaa
        / (inp.operating_pressure_kpag + 101.3)
        * (inp.operating_temp_c + 273.0)
        - 273.0
    )
    wall_temp_r = inp.wall_temp_c * 1.8 + 32.0 + 460.0
    relief_temp_r = relief_temp_used * 1.8 + 32.0 + 460.0
    p_psia = p_kpaa / 6.8948

    # 非液化气 API 520 热释放路径（G46，仅非润湿容器生效）。
    if inp.wetted_vessel:
        api_non_liq_load = 0.0
    else:
        api_non_liq_load = 0.45359 * (
            0.1406
            * math.sqrt(inp.molecular_weight * p_psia)
            * (
                exposed_m2
                / (0.3048**2)
                * (wall_temp_r - relief_temp_r) ** 1.25
                / relief_temp_r**1.1506
            )
        )

    # 容器气相容积 / 质量 / 保压泄放（AS 1210 非液化气路径）。
    inner_d_m = (inp.vessel_od_mm - 2.0 * inp.shell_wall_thickness_mm) / 1000.0
    vessel_volume = (
        math.pi * inner_d_m**3 / 12.0
        + math.pi * inner_d_m**2 / 4.0 * (inp.vessel_tt_mm / 1000.0)
    )
    gas_density = (
        p_kpaa
        * inp.molecular_weight
        / 8.314
        / inp.compressibility
        / (inp.gas_relief_temp_c + 273.1)
    )
    gas_mass = vessel_volume * gas_density
    if inp.tp_sensitive == "T":
        relief_const = 110000.0 / (
            inp.shell_specific_heat_kj_m3k
            * inp.shell_wall_thickness_mm
            * (inp.gas_relief_temp_c + 273.1)
        )
    else:
        relief_const = 10000.0 / (
            inp.shell_specific_heat_kj_m3k
            * inp.shell_wall_thickness_mm
            * (273.1 + inp.min_operating_temp_at_dp_c)
        )
    as_non_liq_load = (gas_mass * relief_const + inp.vessel_inlet_flow_lb_s) * 3600.0

    # N55：API 520 非液化气面积（软件按标准选择非液化气工况的数据）。
    if not inp.wetted_vessel:
        temp_for_non_liq = (
            relief_temp_used
            if inp.standard.upper() == _STD_API
            else inp.gas_relief_temp_c
        )
        load_for_non_liq = (
            api_non_liq_load
            if inp.standard.upper() == _STD_API
            else as_non_liq_load
        )
        api_non_liq_area = (
            math.sqrt((temp_for_non_liq * 9.0 / 5.0 + 492.0) * inp.compressibility / inp.molecular_weight)
            * load_for_non_liq
            / (
                0.4536
                * api_coeff
                * inp.fire_kd
                * p_psia
                * inp.fire_kb
            )
            * 645.2
        )
        as_non_liq_area = as_non_liq_load / (
            0.9117
            * as_coeff
            * inp.fire_kd
            * math.sqrt(p_kpaa / 1000.0 * gas_density)
        )
    else:
        api_non_liq_area = 0.0
        as_non_liq_area = 0.0

    standard = inp.standard.upper()
    if standard == _STD_API:
        sel_load = api_load
        sel_area = api_req_area
        sel_hysys_area = api_hysys_area
    else:
        sel_load = as_load
        sel_area = as_req_area
        sel_hysys_area = as_hysys_area

    return FireReliefResult(
        relieving_pressure_kpaa=p_kpaa,
        api_coefficient=api_coeff,
        as_coefficient=as_coeff,
        api_wetted_area_m2=api_wetted,
        as_wetted_area_m2=as_wetted,
        api_heat_absorption_kw=api_q,
        as_heat_absorption_kw=as_q,
        api_relief_load_kg_hr=api_load,
        as_relief_load_kg_hr=as_load,
        api_required_area_mm2=api_req_area,
        api_area_using_hysys_mm2=api_hysys_area,
        as_required_area_mm2=as_req_area,
        as_area_using_hysys_mm2=as_hysys_area,
        selected_relief_load_kg_hr=sel_load,
        selected_required_area_mm2=sel_area,
        selected_area_using_hysys_mm2=sel_hysys_area,
        exposed_surface_area_m2=exposed_m2,
        api_non_liquefied_relief_load_kg_hr=api_non_liq_load,
        api_non_liquefied_required_area_mm2=api_non_liq_area,
        as_non_liquefied_relief_load_kg_hr=as_non_liq_load,
        as_non_liquefied_required_area_mm2=as_non_liq_area,
        vessel_volume_m3=vessel_volume,
        gas_density_kg_m3=gas_density,
        gas_mass_kg=gas_mass,
        relief_constant_per_s=relief_const,
    )


def _validate_tube(inp: TubeRuptureInput) -> None:
    if inp.phase_relieved not in ("V", "L", "B"):
        raise As1210As1797InputError("phase_relieved 必须是 V / L / B")
    if inp.k_cp_cv <= 1.0:
        raise As1210As1797InputError("k_cp_cv 必须 > 1")
    if inp.tube_wall_thickness_mm * 2.0 >= inp.tube_od_mm:
        raise As1210As1797InputError("tube_wall_thickness_mm 过大")
    if inp.high_side_design_pressure_kpag <= inp.low_side_design_pressure_kpag:
        raise As1210As1797InputError("高压侧设计压力必须大于低压侧设计压力")
    if inp.liquid_density_kg_m3 <= 0 or inp.molecular_weight <= 0:
        raise As1210As1797InputError("液体密度 / 分子量必须 > 0")


def calc_tube_rupture(inp: TubeRuptureInput) -> TubeRuptureResult:
    _validate_tube(inp)

    p_low_relief = (
        inp.low_side_design_pressure_kpag
        * (1.0 + inp.overpressure_pct / 100.0)
        + 101.3
    )
    ratio_crit = (2.0 / (inp.k_cp_cv + 1.0)) ** (
        inp.k_cp_cv / (inp.k_cp_cv - 1.0)
    )
    high_crit_p = ratio_crit * (inp.high_side_operating_pressure_kpag + 101.3)
    if inp.phase_relieved == "L":
        delta_p = inp.high_side_operating_pressure_kpag + 101.3 - p_low_relief
    elif high_crit_p > p_low_relief:
        delta_p = inp.high_side_operating_pressure_kpag + 101.3 - high_crit_p
    else:
        delta_p = inp.high_side_operating_pressure_kpag + 101.3 - p_low_relief
    calc_type = (
        "N/A"
        if inp.phase_relieved == "L"
        else ("CRITICAL FLOW" if p_low_relief < high_crit_p else "NON CRITICAL FLOW")
    )

    inner_d = inp.tube_od_mm - 2.0 * inp.tube_wall_thickness_mm
    csa = math.pi * inner_d**2 / 4.0
    wl = (
        0.0
        if inp.phase_relieved == "V"
        else 2.0
        * 1.265
        * inner_d**2
        * inp.flow_coefficient_c
        * math.sqrt((delta_p / 100.0) * inp.liquid_density_kg_m3)
    )
    gas_density = (
        (inp.high_side_design_pressure_kpag + 101.3)
        * inp.molecular_weight
        / 8.314
        / (inp.relief_temp_c + 273.0)
        / inp.compressibility
    )
    wv = (
        0.0
        if inp.phase_relieved == "L"
        else 2.0
        * (
            1.265
            * inp.expansion_factor_y
            * inner_d**2
            * inp.flow_coefficient_c
            * math.sqrt((delta_p / 100.0) * gas_density)
        )
    )

    # 闪蒸两相气液分配（V83~Z93）。
    w86 = (
        1.265
        * inner_d**2
        * inp.flow_coefficient_c
        * math.sqrt(
            (inp.high_side_operating_pressure_kpag + 101.3 - p_low_relief)
            / 100.0
            * inp.liquid_density_kg_m3
        )
        / csa
    )
    w87 = (
        1.265
        * inp.expansion_factor_y
        * inner_d**2
        * inp.flow_coefficient_c
        * math.sqrt((delta_p / 100.0) * gas_density)
        / csa
    )
    w88 = 2.0 * csa
    ratio = inp.vapor_fraction_pct / 100.0
    av_per_area = ratio * w87
    al_per_area = ratio * w86
    x100 = (w88 * al_per_area) / (w87 + al_per_area - av_per_area)
    x101 = w88 - x100
    liquid_flow = w86 * x101
    vapor_flow = w87 * x100

    api_coeff = _api_coefficient(inp.k_cp_cv)
    psv_crit_p = ratio_crit * p_low_relief
    psv_type = (
        "N/A"
        if inp.phase_relieved == "L"
        else ("CRITICAL FLOW" if psv_crit_p > inp.backpressure_kpaa else "NON CRITICAL FLOW")
    )
    if inp.phase_relieved == "L":
        relief_load = wl
    elif inp.phase_relieved == "V":
        relief_load = wv
    else:
        relief_load = liquid_flow + vapor_flow

    # 单相 / 闪蒸所需面积。
    delta_p_liquid_psi = (
        1.25 * inp.low_side_design_pressure_kpag
        - (inp.backpressure_kpaa - 101.3)
    ) / 6.8948
    liquid_flow_gpm = wl / inp.liquid_density_kg_m3 / 60.0 * 1000.0 / 3.7854
    liquid_only_area = (
        liquid_flow_gpm
        / 38.0
        / 0.62
        / inp.kb
        / inp.kv
        * math.sqrt(inp.liquid_density_kg_m3 / 1000.0 / delta_p_liquid_psi)
        * 25.4**2
    )
    vapor_only_area = (
        wv
        * 2.204622622
        / api_coeff
        / inp.kd
        / (p_low_relief / 6.8948)
        / inp.kb
        * math.sqrt((inp.relief_temp_c * 1.8 + 492.0) * inp.compressibility / inp.molecular_weight)
        * 25.4**2
    )
    vapor_area = (
        vapor_flow
        * 2.204622622
        / api_coeff
        / inp.kd
        / (p_low_relief / 6.8948)
        / inp.kb
        * math.sqrt((inp.relief_temp_c * 1.8 + 492.0) * inp.compressibility / inp.molecular_weight)
    )
    liquid_flow_gpm_flash = (
        liquid_flow / inp.liquid_density_kg_m3 * 1000.0 / 3.7854 / 60.0
    )
    liquid_area = (
        liquid_flow_gpm_flash
        / 38.0
        / 0.62
        / inp.kb
        / inp.kv
        * math.sqrt(inp.liquid_density_kg_m3 / 1000.0 / delta_p_liquid_psi)
    )
    total_area_in2 = vapor_area + liquid_area
    if inp.phase_relieved == "L":
        required_area = liquid_only_area
    elif inp.phase_relieved == "V":
        required_area = vapor_only_area
    else:
        required_area = total_area_in2 * 25.4**2

    as_valve_area = (
        csa
        * 2.0
        / 1.1
        * (
            (inp.high_side_design_pressure_kpag / 1000.0 + 0.1)
            / (inp.low_side_design_pressure_kpag / 1000.0 + 0.1)
        )
    )
    rupture_disc_area = (
        2.0
        * csa
        * math.sqrt(
            (inp.high_side_design_pressure_kpag - inp.low_side_design_pressure_kpag)
            / inp.low_side_design_pressure_kpag
        )
        if inp.liquid_full_both_sides
        else 0.0
    )

    return TubeRuptureResult(
        relieving_pressure_kpaa=p_low_relief,
        high_side_critical_flow_pressure_kpaa=high_crit_p,
        pressure_difference_kpa=delta_p,
        calculation_type=calc_type,
        tube_inside_csa_mm2=csa,
        liquid_relief_rate_wl_kg_hr=wl,
        gas_density_kg_m3=gas_density,
        vapor_relief_rate_wv_kg_hr=wv,
        vapor_flowrate_kg_hr=vapor_flow,
        liquid_flowrate_kg_hr=liquid_flow,
        psv_critical_flow_pressure_kpaa=psv_crit_p,
        psv_calculation_type=psv_type,
        relief_load_kg_hr=relief_load,
        required_area_mm2=required_area,
        vapor_required_area_mm2=vapor_area * 25.4**2,
        liquid_required_area_mm2=liquid_area * 25.4**2,
        liquid_only_required_area_mm2=liquid_only_area,
        vapor_only_required_area_mm2=vapor_only_area,
        as1210_relief_valve_area_mm2=as_valve_area,
        rupture_disc_area_mm2=rupture_disc_area,
    )


def _validate_cv_failure(inp: CvFailureInput) -> None:
    if inp.k_cp_cv <= 1.0:
        raise As1210As1797InputError("k_cp_cv 必须 > 1")
    if inp.upstream_valve_cv <= 0:
        raise As1210As1797InputError("upstream_valve_cv 必须 > 0")
    if inp.liquid_density_kg_m3 <= 0 or inp.molecular_weight <= 0:
        raise As1210As1797InputError("液体密度 / 分子量必须 > 0")
    if inp.overpressure_pct < 0 or inp.overpressure_pct > 21:
        raise As1210As1797InputError("overpressure_pct 必须在 0~21%")
    if inp.liquid_vapor_pressure_kpag > inp.liquid_critical_pressure_kpag:
        raise As1210As1797InputError("液体蒸气压不能大于临界压力")


def calc_control_valve_failure(inp: CvFailureInput) -> CvFailureResult:
    _validate_cv_failure(inp)

    p_relief = (
        inp.design_pressure_kpag
        * (100.0 + inp.overpressure_pct)
        / 100.0
        + 101.325
    )
    api_coeff = _api_coefficient(inp.k_cp_cv)
    gas_density = (
        (inp.vessel_pressure_kpag + 101.3)
        * inp.molecular_weight
        / 8.314
        / (inp.relief_temp_c + 273.0)
        / inp.compressibility
    )
    specific_gravity = (
        inp.molecular_weight / 28.9 * 288.0 / (273.0 + inp.relief_temp_c)
    )
    p1_bara = (inp.vessel_pressure_kpag + 101.3) / 100.0
    p2_bara = p_relief / 100.0
    delta_p_bar = p1_bara - p2_bara
    y_value = (
        1.63
        / inp.cf
        * math.sqrt(max(0.0, (p1_bara - p2_bara) / p1_bara))
    )
    y_correction = y_value - 0.148 * y_value**3 if y_value < 1.5 else 1.0
    vapor_capacity = (
        inp.upstream_valve_cv
        * inp.cf
        * p1_bara
        * math.sqrt(specific_gravity)
        * y_correction
        / math.sqrt(inp.compressibility)
        / 54.5
        * 1000.0
    )
    liquid_sg = inp.liquid_density_kg_m3 / 1000.0
    vapor_pressure_bara = (inp.liquid_vapor_pressure_kpag + 101.3) / 100.0
    critical_pressure_bara = (
        inp.liquid_critical_pressure_kpag + 101.3
    ) / 100.0
    threshold = p1_bara - (
        0.96
        - 0.28 * math.sqrt(vapor_pressure_bara / critical_pressure_bara)
    ) * vapor_pressure_bara
    if delta_p_bar < threshold:
        liquid_capacity = (
            inp.upstream_valve_cv
            / 1.16
            * math.sqrt(liquid_sg * delta_p_bar)
            * 1000.0
        )
    else:
        liquid_capacity = (
            inp.upstream_valve_cv
            * inp.cf
            / 1.16
            * math.sqrt(liquid_sg * threshold)
            * 1000.0
        )

    psv_type = (
        "CRITICAL FLOW"
        if (inp.vessel_pressure_kpag + 101.3 - p_relief)
        > (
            (
                inp.vessel_pressure_kpag
                + 101.3
                - (
                    0.96
                    - 0.28
                    * math.sqrt(
                        (inp.liquid_vapor_pressure_kpag + 101.3)
                        / (inp.liquid_critical_pressure_kpag + 101.325)
                    )
                )
                * (inp.liquid_vapor_pressure_kpag + 101.3)
            )
            * inp.cf**2
        )
        else "SUB CRITICAL FLOW"
    )

    blocked_vapor_load = inp.normal_vapor_rate_kg_hr
    if inp.normal_liquid_rate_kg_hr <= 0.0:
        inlet_liq_load = 0.0
        inlet_vap_load = max(vapor_capacity - inp.normal_vapor_rate_kg_hr, 0.0)
        gas_blow_by_load = 0.0
    else:
        inlet_liq_load = max(
            liquid_capacity - inp.normal_liquid_rate_kg_hr, 0.0
        )
        inlet_vap_load = 0.0
        gas_blow_by_load = max(
            vapor_capacity - inp.normal_vapor_rate_kg_hr, 0.0
        )

    area_factor = (
        2.204622622
        / api_coeff
        / inp.kd
        / inp.kb
        / (p_relief / 6.8948)
        * math.sqrt(
            (inp.relief_temp_c * 1.8 + 492.0)
            * inp.compressibility
            / inp.molecular_weight
        )
        * 645.2
    )
    blocked_vapor_area = blocked_vapor_load * area_factor
    gas_blow_by_area = gas_blow_by_load * area_factor
    if inp.normal_liquid_rate_kg_hr <= 0.0:
        inlet_vap_area = (
            inlet_vap_load
            * 2.204622622
            / api_coeff
            / inp.kd
            / ((p_relief - 101.3) * 0.14314 + 14.7)
            / inp.kb
            * math.sqrt(
                (inp.relief_temp_c * 1.8 + 492.0)
                * inp.compressibility
                / inp.molecular_weight
            )
            * 645.2
        )
    else:
        inlet_vap_area = 0.0

    if inlet_liq_load > 0.0:
        gpm = (
            inlet_liq_load
            / inp.liquid_density_kg_m3
            / 60.0
            * 1000.0
            / 3.7854
        )
        set_psia = (inp.design_pressure_kpag + 101.3) / 6.8946
        back_psia = inp.backpressure_kpaa / 6.8946
        inlet_liq_area = (
            gpm
            / 38.0
            / 0.62
            / inp.kb
            / inp.kv
            * math.sqrt(
                inp.liquid_density_kg_m3
                / 1000.0
                / (1.25 * set_psia - back_psia)
            )
            * 645.2
        )
    else:
        inlet_liq_area = 0.0

    return CvFailureResult(
        relieving_pressure_kpaa=p_relief,
        api_coefficient=api_coeff,
        gas_density_kg_m3=gas_density,
        vapor_valve_capacity_kg_hr=vapor_capacity,
        liquid_valve_capacity_kg_hr=liquid_capacity,
        psv_calculation_type=psv_type,
        vapor_specific_gravity_factor=specific_gravity,
        expansion_factor_y=y_value,
        expansion_factor_correction=y_correction,
        p1_bara=p1_bara,
        p2_bara=p2_bara,
        delta_p_bar=delta_p_bar,
        subcritical_threshold_bar=threshold,
        blocked_vapor_outlet_load_kg_hr=blocked_vapor_load,
        blocked_vapor_outlet_area_mm2=blocked_vapor_area,
        inlet_valve_failure_liquid_load_kg_hr=inlet_liq_load,
        inlet_valve_failure_liquid_area_mm2=inlet_liq_area,
        inlet_valve_failure_vapor_load_kg_hr=inlet_vap_load,
        inlet_valve_failure_vapor_area_mm2=inlet_vap_area,
        gas_blow_by_load_kg_hr=gas_blow_by_load,
        gas_blow_by_area_mm2=gas_blow_by_area,
    )


__all__ = [
    "As1210As1797InputError",
    "FireStandard",
    "Orientation",
    "ReliefPhase",
    "TpSensitive",
    "FireReliefInput",
    "FireReliefResult",
    "TubeRuptureInput",
    "TubeRuptureResult",
    "CvFailureInput",
    "CvFailureResult",
    "calc_fire_relief",
    "calc_tube_rupture",
    "calc_control_valve_failure",
]
