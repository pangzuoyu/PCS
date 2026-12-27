"""严格按 API RP 521 4th Ed. Para C.3 / WS-CA-PR-004 的火炬高度与辐射计算。

与旧 ``stack_design.py`` 的简化浮升/点源模型并存；旧模型保留以兼容历史请求。
本模块复刻样表 WS-CA-PR-004 SI 表：火焰中心坐标由 API 521 Chart C-2A/C-3B
拟合式（样表 VBA UDF X/Y）求取，再反算各辐射工况所需火炬高度。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.services.exceptions import PcsError


class FlareStackInputError(PcsError):
    code = "FLARE_STACK_INPUT_ERROR"
    status = 422


_FORMULA_REF = "API RP 521 4th Ed. Para C.3 / WS-CA-PR-004"


@dataclass(frozen=True)
class RadiationCaseInput:
    """单个允许辐射工况。"""

    max_allowable_radiation_kw_m2: float
    solar_radiation_kw_m2: float = 0.0
    horizontal_distance_m: float | None = None
    name: str = "case"


@dataclass(frozen=True)
class FlareStackExactInput:
    flow_sm3_h: float
    mw_kg_kmol: float
    flowing_temp_c: float
    air_temp_c: float
    lel_vol_pct: float
    hvn_mj_sm3: float
    specific_heat_ratio: float
    tip_pressure_kpa_abs: float
    wind_speed_kmh: float
    mach: float
    fraction_radiated: float
    transmissivity: float
    radiation_cases: tuple[RadiationCaseInput, ...]


@dataclass(frozen=True)
class RadiationCaseResult:
    name: str
    max_allowable_radiation_kw_m2: float
    solar_radiation_kw_m2: float
    net_allowable_radiation_kw_m2: float
    distance_to_flame_center_m: float
    horizontal_distance_m: float
    stack_tip_height_m: float
    xc_m: float
    yc_m: float


@dataclass(frozen=True)
class FlareStackExactResult:
    mass_flow_kg_h: float
    hvn_mj_kg: float
    tip_diameter_m: float
    sonic_velocity_m_s: float
    jet_velocity_m_s: float
    lel_concentration_factor: float
    jet_wind_thrust_parameter_m: float
    flame_center_horizontal_m: float
    flame_center_vertical_m: float
    heat_release_kw: float
    cases: tuple[RadiationCaseResult, ...]
    required_stack_height_m: float
    formula_ref: str = _FORMULA_REF


def _chart_x(jet_wind_thrust_m: float, cl_prime: float) -> float:
    """API 521 Chart C-2A，输入/输出均为 ft。"""
    a = jet_wind_thrust_m / 0.3048
    b = cl_prime
    la = math.log(a)
    lb = math.log(b)
    if a <= 30:
        d1 = (
            -0.0030906431931 * la**3
            - 0.00015667640436 * la**2
            + 0.0091157253185 * la
            - 1.0465267693
        )
        x = math.exp(d1 * lb + 0.92201621737 * la - 1.6320016747)
    else:
        d1 = (
            0.000016198818958 * la**6
            - 0.00044884332845 * la**5
            + 0.0045450722504 * la**4
            - 0.019126679211 * la**3
            + 0.018890069895 * la**2
            + 0.054774853529 * la
            - 0.1169795265
        )
        d2 = (
            0.00023504832158 * la**6
            - 0.005921628039 * la**5
            + 0.054703500963 * la**4
            - 0.21236583589 * la**3
            + 0.21724378999 * la**2
            + 0.44960521432 * la
            - 1.9882721938
        )
        x = math.exp(
            d1 * lb**2 + d2 * lb + 1.0013947772 * la - 2.3678938038
        )
    return x * 0.3048


def _chart_y(jet_wind_thrust_m: float, cl_prime: float) -> float:
    """API 521 Chart C-3B，输入/输出均为 ft。"""
    a = jet_wind_thrust_m / 0.3048
    b = cl_prime
    la = math.log(a)
    lb = math.log(b)
    d1 = (
        -0.00041611711777 * la**3
        + 0.0036412871405 * la**2
        - 0.0082572417599 * la
        - 0.01787971791
    )
    d2 = (
        0.0015616387424 * la**3
        - 0.020369698793 * la**2
        + 0.067810617272 * la
        - 0.45810744607
    )
    y = math.exp(
        d1 * lb**2 + d2 * lb + 0.99453990178 * la - 1.1272354884
    )
    return y * 0.3048


def calc_flare_stack_exact(inp: FlareStackExactInput) -> FlareStackExactResult:
    if not inp.radiation_cases:
        raise FlareStackInputError("至少需要一个辐射工况")
    for name in (
        "flow_sm3_h",
        "mw_kg_kmol",
        "lel_vol_pct",
        "hvn_mj_sm3",
        "tip_pressure_kpa_abs",
        "wind_speed_kmh",
        "mach",
        "fraction_radiated",
        "transmissivity",
    ):
        if getattr(inp, name) <= 0:
            raise FlareStackInputError(f"{name} 必须 > 0")
    if inp.specific_heat_ratio <= 1.0:
        raise FlareStackInputError("specific_heat_ratio 必须 > 1")
    tj = inp.flowing_temp_c + 273.0
    w = 101.325 / (8.3144 * 288.15) * inp.mw_kg_kmol * inp.flow_sm3_h
    hvn_kg = inp.hvn_mj_sm3 * (8.314 * 288.0) / (101.3 * inp.mw_kg_kmol)
    dj = math.sqrt(
        0.1161
        * (w / 3600.0)
        / (inp.tip_pressure_kpa_abs * inp.mach)
        * math.sqrt(tj / (inp.specific_heat_ratio * inp.mw_kg_kmol))
    )
    u_sonic = 91.2 * math.sqrt(inp.specific_heat_ratio * tj / inp.mw_kg_kmol)
    uj = u_sonic * inp.mach
    u_inf = inp.wind_speed_kmh / 3.6
    cl_prime = (
        inp.lel_vol_pct / 100.0 * (uj / u_inf) * (inp.mw_kg_kmol / 28.966)
    )
    djr = (
        dj
        * (uj / u_inf)
        * math.sqrt(288.0 * inp.mw_kg_kmol / tj)
    )
    q_kw = (w / 3600.0) * hvn_kg * 1000.0
    try:
        xc = _chart_x(djr, cl_prime)
        yc = _chart_y(djr, cl_prime)
    except (ValueError, OverflowError) as exc:
        raise FlareStackInputError(
            f"火焰中心坐标计算失败（djR={djr:.4g}, CL'={cl_prime:.4g}）"
        ) from exc

    cases: list[RadiationCaseResult] = []
    for case in inp.radiation_cases:
        if case.max_allowable_radiation_kw_m2 <= case.solar_radiation_kw_m2:
            raise FlareStackInputError("允许辐射必须大于太阳辐射")
        k_net = case.max_allowable_radiation_kw_m2 - case.solar_radiation_kw_m2
        distance = math.sqrt(
            inp.transmissivity
            * inp.fraction_radiated
            * q_kw
            / (4.0 * math.pi * k_net)
        )
        r = case.horizontal_distance_m if case.horizontal_distance_m is not None else xc
        if r < 0:
            raise FlareStackInputError("horizontal_distance_m 必须 ≥ 0")
        delta = r - xc
        if abs(delta) >= distance:
            raise FlareStackInputError(
                f"工况 {case.name}: 水平距离 {r} m 超出允许斜距 {distance:.3f} m"
            )
        h = math.sqrt(max(0.0, distance**2 - delta**2)) - yc
        cases.append(
            RadiationCaseResult(
                name=case.name,
                max_allowable_radiation_kw_m2=case.max_allowable_radiation_kw_m2,
                solar_radiation_kw_m2=case.solar_radiation_kw_m2,
                net_allowable_radiation_kw_m2=k_net,
                distance_to_flame_center_m=distance,
                horizontal_distance_m=r,
                stack_tip_height_m=h,
                xc_m=xc,
                yc_m=yc,
            )
        )
    return FlareStackExactResult(
        mass_flow_kg_h=w,
        hvn_mj_kg=hvn_kg,
        tip_diameter_m=dj,
        sonic_velocity_m_s=u_sonic,
        jet_velocity_m_s=uj,
        lel_concentration_factor=cl_prime,
        jet_wind_thrust_parameter_m=djr,
        flame_center_horizontal_m=xc,
        flame_center_vertical_m=yc,
        heat_release_kw=q_kw,
        cases=tuple(cases),
        required_stack_height_m=max(c.stack_tip_height_m for c in cases),
    )


@dataclass(frozen=True)
class FlareTipExactInput:
    flow_sm3_h: float
    mw_kg_kmol: float
    flowing_temp_c: float
    air_temp_c: float
    lel_vol_pct: float
    specific_heat_ratio: float
    tip_pressure_kpa_abs: float
    wind_speed_kmh: float
    mach: float


@dataclass(frozen=True)
class FlareTipExactResult:
    mass_flow_kg_h: float
    tip_diameter_m: float
    sonic_velocity_m_s: float
    jet_velocity_m_s: float
    lel_concentration_factor: float
    jet_wind_thrust_parameter_m: float
    formula_ref: str = _FORMULA_REF


def calc_flare_tip_exact(inp: FlareTipExactInput) -> FlareTipExactResult:
    """WS-CA-PR-004 火炬头出口直径/喷气速度/动量参数。"""
    for name in (
        "flow_sm3_h", "mw_kg_kmol", "lel_vol_pct",
        "tip_pressure_kpa_abs", "wind_speed_kmh", "mach",
    ):
        if getattr(inp, name) <= 0:
            raise FlareStackInputError(f"{name} 必须 > 0")
    if inp.specific_heat_ratio <= 1.0:
        raise FlareStackInputError("specific_heat_ratio 必须 > 1")
    tj = inp.flowing_temp_c + 273.0
    w = 101.325 / (8.3144 * 288.15) * inp.mw_kg_kmol * inp.flow_sm3_h
    dj = math.sqrt(
        0.1161 * (w / 3600.0)
        / (inp.tip_pressure_kpa_abs * inp.mach)
        * math.sqrt(tj / (inp.specific_heat_ratio * inp.mw_kg_kmol))
    )
    u_sonic = 91.2 * math.sqrt(inp.specific_heat_ratio * tj / inp.mw_kg_kmol)
    uj = u_sonic * inp.mach
    u_inf = inp.wind_speed_kmh / 3.6
    cl_prime = inp.lel_vol_pct / 100.0 * (uj / u_inf) * (inp.mw_kg_kmol / 28.966)
    djr = dj * (uj / u_inf) * math.sqrt(288.0 * inp.mw_kg_kmol / tj)
    return FlareTipExactResult(
        mass_flow_kg_h=w,
        tip_diameter_m=dj,
        sonic_velocity_m_s=u_sonic,
        jet_velocity_m_s=uj,
        lel_concentration_factor=cl_prime,
        jet_wind_thrust_parameter_m=djr,
    )


__all__ = [
    "FlareStackInputError",
    "RadiationCaseInput",
    "FlareStackExactInput",
    "RadiationCaseResult",
    "FlareStackExactResult",
    "calc_flare_stack_exact",
    "FlareTipExactInput",
    "FlareTipExactResult",
    "calc_flare_tip_exact",
]
