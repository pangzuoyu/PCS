"""严格按 WS-CA-PR-002 Rev.2 的等温可压缩气体管流压降计算。

复刻样表 VBA ``IsoComprFlo``：Z 多项式迭代、Churchill 摩擦系数、按 1%–2%
压降分段逐段更新压力/密度/压缩因子。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from app.services.exceptions import PcsError


class HeaderExactInputError(PcsError):
    code = "HEADER_EXACT_INPUT_ERROR"
    status = 422


_FORMULA_REF = "WS-CA-PR-002 Rev.2 / GPSA 10th Ed. §17 (Isothermal Compressible Flow)"
PressureMode = Literal["subtract_from_inlet", "add_to_outlet"]


@dataclass(frozen=True)
class HeaderExactInput:
    pipe_inner_diameter_mm: float
    pipe_roughness_mm: float
    pipe_length_m: float
    std_gas_flow_sm3_d: float
    pressure_kpa_abs: float
    mw_kg_kmol: float
    gas_temperature_c: float
    gas_viscosity_cp: float
    specific_heat_ratio: float
    pressure_mode: PressureMode = "subtract_from_inlet"


@dataclass(frozen=True)
class HeaderSectionResult:
    length_m: float
    distance_m: float
    compressibility: float
    density_kg_m3: float
    velocity_m_s: float
    pressure_drop_kpa: float
    final_pressure_kpa_abs: float


@dataclass(frozen=True)
class HeaderExactResult:
    cross_section_area_m2: float
    mass_flow_kg_h: float
    inlet_pressure_kpa_abs: float
    inlet_compressibility: float
    inlet_density_kg_m3: float
    reynolds_number: float
    friction_factor: float
    pressure_drop_kpa: float
    outlet_pressure_kpa_abs: float
    outlet_compressibility: float
    outlet_density_kg_m3: float
    sonic_velocity_m_s: float
    actual_velocity_inlet_m_s: float
    sections: tuple[HeaderSectionResult, ...]
    formula_ref: str = _FORMULA_REF


def _z_factor(p_psia: float, t_f: float, mw: float) -> float:
    p8 = p_psia
    t1 = t_f + 460.0
    c1, c2, c3 = 0.0000000106, -0.0000036134, 0.0004496963
    c4, c5, c6 = -0.0236610712, 0.3058399435, 20.95757462
    c7, c8, c9 = 0.0000013983, -0.0004484495, 0.0551254596
    c10, c11, c12 = -3.193472703, 80.77130529, 2.851643295
    c13, c14, c15 = 622.0510872, 49.25385462, 0.930291
    d1 = 10.73 * t1**1.5
    d2 = 10.73 * t1
    d3 = 10.73 * t1 / p8
    a1 = (
        c1 * mw**6 + c2 * mw**5 + c3 * mw**4 + c4 * mw**3
        + c5 * mw**2 + c6 * mw
    )
    if mw > 30.07:
        a2 = c7 * mw**5 + c8 * mw**4 + c9 * mw**3 + c10 * mw**2 + c11 * mw
    else:
        a2 = c12 * mw + c13
    a5 = (
        c14 * a1**2.5 / (a2 * d1)
        - c15 * a1 / a2
        - (c15 * a1 / a2) ** 2 * p8 / d2
    )
    a4 = c14 * a1**3.5 * c15 / (a2**2 * d1)
    for _ in range(100):
        a6 = d3**3 * p8 / d2 - d3**2 + d3 * a5 - a4
        a7 = 3.0 * p8 * d3**2 / d2 - 2.0 * d3 + a5
        if a7 == 0:
            raise HeaderExactInputError("压缩因子迭代发散")
        a8 = d3 - a6 / a7
        if abs(a8 - d3) < 0.0001:
            return p8 * a8 / d2
        d3 = a8
    raise HeaderExactInputError("压缩因子迭代未收敛")


def _churchill_friction(re: float, diameter_in: float, roughness_in: float) -> float:
    a = (-2.457 * math.log((7.0 / re) ** 0.9 + 0.27 * roughness_in / diameter_in)) ** 16
    b = (37530.0 / re) ** 16
    return 8.0 * ((8.0 / re) ** 12 + 1.0 / (a + b) ** 1.5) ** (1.0 / 12.0)


def calc_header_exact(inp: HeaderExactInput) -> HeaderExactResult:
    for name in (
        "pipe_inner_diameter_mm",
        "pipe_length_m",
        "std_gas_flow_sm3_d",
        "pressure_kpa_abs",
        "mw_kg_kmol",
        "gas_viscosity_cp",
    ):
        if getattr(inp, name) <= 0:
            raise HeaderExactInputError(f"{name} 必须 > 0")
    if inp.pipe_roughness_mm < 0:
        raise HeaderExactInputError("pipe_roughness_mm 不得为负")
    if inp.specific_heat_ratio <= 1.0:
        raise HeaderExactInputError("specific_heat_ratio 必须 > 1")
    if inp.pressure_mode not in ("subtract_from_inlet", "add_to_outlet"):
        raise HeaderExactInputError(f"未知 pressure_mode: {inp.pressure_mode}")

    d_in = inp.pipe_inner_diameter_mm / 25.4
    k_in = inp.pipe_roughness_mm / 25.4
    length_ft = inp.pipe_length_m / 0.3048
    q_mmscfd = inp.std_gas_flow_sm3_d * 35.3147 / 1e6
    p_given_psia = inp.pressure_kpa_abs * 0.145038
    t_f = inp.gas_temperature_c * 9.0 / 5.0 + 32.0
    mw = inp.mw_kg_kmol
    u_cp = inp.gas_viscosity_cp

    p1 = p_given_psia
    v_st = 10.7316 * (60.0 + 459.67) / (14.7 * mw)
    w_lb_h = q_mmscfd * 1_000_000.0 / (24.0 * v_st)
    sonic_ft_s = 223.0 * math.sqrt(inp.specific_heat_ratio * (t_f + 460.0) / mw)
    z = _z_factor(p1, t_f, mw)
    z_first = z
    v = 10.7316 * (459.67 + t_f) * z / (p1 * mw)
    v_first = v
    area_ft2 = 0.25 * 3.1415926 * (d_in / 12.0) ** 2
    s = (w_lb_h * v / 3600.0) / area_ft2
    s_inlet = s
    re = (d_in / 12.0) * (1.0 / v) * s / (u_cp / 1000.0 * 0.671969)
    f = _churchill_friction(re, d_in, k_in)
    l1 = length_ft
    l2 = 0.0
    sections: list[HeaderSectionResult] = []
    subtract = inp.pressure_mode == "subtract_from_inlet"
    for _ in range(100000):
        for _ in range(1000):
            dp_psi = (w_lb_h**2 * v) * (0.000336 * (l1 / 100.0) * f / d_in**5)
            if dp_psi > 0.02 * p1:
                l1 /= 3.0
            elif dp_psi < 0.01 * p1:
                if l1 == length_ft:
                    break
                l1 *= 1.009
            else:
                break
            if l1 <= 1e-12:
                raise HeaderExactInputError("分段长度收敛失败")
        remaining = length_ft - l2
        if remaining <= 0:
            break
        # 复刻 WS-CA-PR-002 VBA：dp 按内层循环选定的 L1 计算，
        # 最后一段只把记录长度截到剩余长度。
        if l2 + l1 > length_ft:
            l1 = remaining
        l2 += l1
        s = (w_lb_h * v / 3600.0) / area_ft2
        if s - sonic_ft_s > 0.1:
            raise HeaderExactInputError("管内流速超过声速")
        p1 = p1 - dp_psi if subtract else p1 + dp_psi
        sections.append(
            HeaderSectionResult(
                length_m=l1 * 0.3048,
                distance_m=l2 * 0.3048,
                compressibility=z,
                density_kg_m3=(1.0 / v) * 16.018463,
                velocity_m_s=s * 0.3048,
                pressure_drop_kpa=dp_psi / 0.145038,
                final_pressure_kpa_abs=p1 / 0.145038,
            )
        )
        z = _z_factor(p1, t_f, mw)
        v = 10.7316 * (459.67 + t_f) * z / (p1 * mw)
        if l2 >= length_ft:
            break
    else:
        raise HeaderExactInputError("压力分段循环未收敛")

    dp_total_psi = abs(p1 - p_given_psia)
    p_second, z_second, v_second = p1, z, v
    if subtract:
        pin, zin, vin = p_given_psia, z_first, v_first
        pout, zout, vout = p_second, z_second, v_second
    else:
        pin, zin, vin = p_second, z_second, v_second
        pout, zout, vout = p_given_psia, z_first, v_first
    return HeaderExactResult(
        cross_section_area_m2=math.pi * (inp.pipe_inner_diameter_mm / 1000.0) ** 2 / 4.0,
        mass_flow_kg_h=w_lb_h / 2.20462,
        inlet_pressure_kpa_abs=pin / 0.145038,
        inlet_compressibility=zin,
        inlet_density_kg_m3=(1.0 / vin) * 16.018463,
        reynolds_number=re,
        friction_factor=f,
        pressure_drop_kpa=dp_total_psi / 0.145038,
        outlet_pressure_kpa_abs=pout / 0.145038,
        outlet_compressibility=zout,
        outlet_density_kg_m3=(1.0 / vout) * 16.018463,
        sonic_velocity_m_s=sonic_ft_s * 0.3048,
        actual_velocity_inlet_m_s=s_inlet * 0.3048,
        sections=tuple(sections),
    )


__all__ = [
    "HeaderExactInputError",
    "PressureMode",
    "HeaderExactInput",
    "HeaderSectionResult",
    "HeaderExactResult",
    "calc_header_exact",
]
