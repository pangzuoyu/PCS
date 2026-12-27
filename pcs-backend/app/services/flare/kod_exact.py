"""严格按 WS-CA-PR-012 的水平式火炬分液罐（KOD）尺寸与液滴沉降计算。"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.services.exceptions import PcsError


class KodExactInputError(PcsError):
    code = "KOD_EXACT_INPUT_ERROR"
    status = 422


_FORMULA_REF = "WS-CA-PR-012 Rev.1 (Horizontal Flare Knock Out Drum Sizing)"


@dataclass(frozen=True)
class KodExactInput:
    liquid_mass_flow_kgh: float
    liquid_density_kg_m3: float
    vapor_mass_flow_kgh: float
    vapor_density_kg_m3: float
    vapor_viscosity_cp: float
    droplet_diameter_micron: float
    vessel_diameter_m: float
    vessel_length_m: float
    vapor_passes: int = 1
    slops_volume_m3: float = 0.0
    liquid_holdup_min: float = 30.0
    drag_coefficient: float = 1.3
    gravity_m_s2: float = 9.8


@dataclass(frozen=True)
class KodExactResult:
    liquid_flow_m3_s: float
    vapor_flow_m3_s: float
    droplet_diameter_m: float
    drag_reynolds_squared: float
    dropout_velocity_m_s: float
    required_area_m2: float
    minimum_diameter_m: float
    liquid_volume_m3: float
    gas_disengagement_length_m: float
    minimum_drum_length_m: float
    total_cross_section_area_m2: float
    slops_area_m2: float
    inlet_liquid_area_m2: float
    gas_flow_area_m2: float
    liquid_slops_height_m: float
    gas_flow_height_m: float
    liquid_dropout_time_s: float
    vapor_velocity_m_s: float
    minimum_length_from_dropout_m: float
    l_over_d_ratio: float
    formula_ref: str = _FORMULA_REF


def _segment_area(radius: float, height: float) -> float:
    if height <= 0:
        return 0.0
    if height >= 2.0 * radius:
        return math.pi * radius * radius
    x = radius - height
    return (
        radius * radius * math.acos(max(-1.0, min(1.0, x / radius)))
        - x * math.sqrt(max(0.0, 2.0 * radius * height - height * height))
    )


def _height_for_area(radius: float, target_area: float) -> float:
    lo, hi = 0.0, 2.0 * radius
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if _segment_area(radius, mid) < target_area:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    return (lo + hi) / 2.0


def calc_kod_exact(inp: KodExactInput) -> KodExactResult:
    for name in (
        "liquid_mass_flow_kgh",
        "liquid_density_kg_m3",
        "vapor_mass_flow_kgh",
        "vapor_density_kg_m3",
        "vapor_viscosity_cp",
        "droplet_diameter_micron",
        "vessel_diameter_m",
        "vessel_length_m",
        "drag_coefficient",
        "gravity_m_s2",
    ):
        if getattr(inp, name) <= 0:
            raise KodExactInputError(f"{name} 必须 > 0")
    if inp.liquid_density_kg_m3 <= inp.vapor_density_kg_m3:
        raise KodExactInputError("液相密度必须大于气相密度")
    if inp.vapor_passes < 1:
        raise KodExactInputError("vapor_passes 必须 ≥ 1")
    if inp.liquid_holdup_min < 0 or inp.slops_volume_m3 < 0:
        raise KodExactInputError("持液时间与污液体积不得为负")

    q_l = inp.liquid_mass_flow_kgh / inp.liquid_density_kg_m3 / 3600.0
    q_v = inp.vapor_mass_flow_kgh / inp.vapor_density_kg_m3 / 3600.0
    d_m = inp.droplet_diameter_micron * 1e-6
    c_re2 = (
        0.13
        * 1e8
        * inp.vapor_density_kg_m3
        * d_m**3
        * (inp.liquid_density_kg_m3 - inp.vapor_density_kg_m3)
        / inp.vapor_viscosity_cp**2
    )
    u_c = 1.15 * math.sqrt(
        inp.gravity_m_s2
        * d_m
        * (inp.liquid_density_kg_m3 - inp.vapor_density_kg_m3)
        / (inp.vapor_density_kg_m3 * inp.drag_coefficient)
    )
    a_req = q_v / u_c
    d_min = math.sqrt(4.0 * a_req / math.pi)
    v_liq = q_l * inp.liquid_holdup_min * 60.0 + inp.slops_volume_m3
    l_gas = max(d_min, 1.0)
    l_min = (
        (v_liq - math.pi * d_min**3 / 24.0) * 4.0 / (math.pi * d_min**2)
        + l_gas
    )
    a_total = math.pi * inp.vessel_diameter_m**2 / 4.0
    a_slops = inp.slops_volume_m3 / inp.vessel_length_m
    a_liq = q_l * inp.liquid_holdup_min * 60.0 / inp.vessel_length_m
    a_gas = a_total - (a_slops + a_liq)
    if a_gas <= 0:
        raise KodExactInputError("罐径/罐长不足以提供气相流通面积")
    radius = inp.vessel_diameter_m / 2.0
    h_liq = _height_for_area(radius, a_slops + a_liq)
    h_gas = inp.vessel_diameter_m - h_liq
    if h_gas <= 0:
        raise KodExactInputError("液位过高，气相高度 ≤ 0")
    dropout_time = h_gas / u_c
    u_v = (q_v / inp.vapor_passes) / a_gas
    l_min_dropout = u_v * dropout_time * inp.vapor_passes
    return KodExactResult(
        liquid_flow_m3_s=q_l,
        vapor_flow_m3_s=q_v,
        droplet_diameter_m=d_m,
        drag_reynolds_squared=c_re2,
        dropout_velocity_m_s=u_c,
        required_area_m2=a_req,
        minimum_diameter_m=d_min,
        liquid_volume_m3=v_liq,
        gas_disengagement_length_m=l_gas,
        minimum_drum_length_m=l_min,
        total_cross_section_area_m2=a_total,
        slops_area_m2=a_slops,
        inlet_liquid_area_m2=a_liq,
        gas_flow_area_m2=a_gas,
        liquid_slops_height_m=h_liq,
        gas_flow_height_m=h_gas,
        liquid_dropout_time_s=dropout_time,
        vapor_velocity_m_s=u_v,
        minimum_length_from_dropout_m=l_min_dropout,
        l_over_d_ratio=inp.vessel_length_m / inp.vessel_diameter_m,
    )


__all__ = [
    "KodExactInputError",
    "KodExactInput",
    "KodExactResult",
    "calc_kod_exact",
]
