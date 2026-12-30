"""WS-CA-PR-016 湿气管线持液率与 slug catcher sizing（Eaton 1967 + Cunliffe 1978）。

两部分独立计算：
  1. Eaton (1967) 湿气管线持液率：
     NLV/NGV/ND/NL → NE → RL → 管内存液体积
  2. Cunliffe (1978) 11 步 slug catcher sizing：
     初始/最终稳态气量、持液量、凝液/水流量 → GOR、总液量、停留时间、
     增量流量、过渡期流量 → 最大外输流量下的液体积聚量

Eaton 相关式常数基于英制经验单位（Vsl/Vsg ft/s、D in、den lb/ft3、
st dyne/cm、u cP、P/Pb 比值）；输入为 SI，内部按 XLS 表的换算常数转回
英制代入，以保证与 WS-CA-PR-016 逐格一致。
Cunliffe 部分按 XLS 使用 0.1589 m³/bbl（非精确 API 桶常数 0.1589873），
已在 formula_ref 登记。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError

_FT_PER_M: Final[float] = 1.0 / 0.3048
_INCH_PER_M: Final[float] = 1.0 / 0.0254
_LB_FT3_PER_KG_M3: Final[float] = 1.0 / 16.018
_DYNE_CM_PER_N_M: Final[float] = 1000.0
_CP_PER_PA_S: Final[float] = 1000.0
_MMSCF_PER_MMSM3: Final[float] = 35.315
_M3_PER_BBL: Final[float] = 0.1589
_EATON_NE_MIN: Final[float] = 0.006
_EATON_NE_MAX: Final[float] = 0.7


class EatonCunliffeInputError(PcsError):
    """Eaton / Cunliffe 输入非法（422）。"""

    code = "EATON_CUNLIFFE_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class EatonHoldupInput:
    """Eaton (1967) 湿气管线持液率输入（SI 单位）。"""

    pipe_diameter_m: float
    pressure_kpa_abs: float
    base_pressure_kpa_abs: float
    gas_flow_m3_s: float
    liquid_flow_m3_s: float
    liquid_viscosity_pa_s: float
    liquid_density_kg_m3: float
    surface_tension_n_m: float
    pipe_length_m: float


@dataclass(frozen=True)
class EatonHoldupResult:
    """Eaton (1967) 湿气管线持液率结果。"""

    v_sg_m_s: float
    v_sl_m_s: float
    v_sg_ft_s: float
    v_sl_ft_s: float
    n_lv: float
    n_gv: float
    n_d: float
    n_l: float
    n_e: float
    liquid_holdup_fraction: float
    holdup_volume_m3: float
    ne_in_valid_range: bool
    formula_ref: dict[str, str]


@dataclass(frozen=True)
class CunliffeSlugCatcherInput:
    """Cunliffe (1978) slug catcher sizing 输入（SI / 表列单位）。

    gas flow 单位百万标方/天（MMsm3/d，表 V38）；
    持液量与流量单位 m³、m³/h。
    """

    initial_gas_flow_mm3_d: float
    final_gas_flow_mm3_d: float
    initial_liquid_holdup_m3: float
    final_liquid_holdup_m3: float
    initial_condensate_rate_m3_h: float
    final_condensate_rate_m3_h: float
    initial_water_rate_m3_h: float = 0.0
    final_water_rate_m3_h: float = 0.0
    max_liquid_outflow_rate_m3_h: float = 0.0


@dataclass(frozen=True)
class CunliffeSlugCatcherResult:
    """Cunliffe (1978) slug catcher sizing 结果（11 步全部中间与最终量）。"""

    initial_gas_flow_mmscf_d: float
    final_gas_flow_mmscf_d: float
    initial_liquid_holdup_bbl: float
    final_liquid_holdup_bbl: float
    initial_condensate_rate_bbl_h: float
    final_condensate_rate_bbl_h: float
    initial_gor_bbl_mmscf: float
    final_gor_bbl_mmscf: float
    initial_water_rate_bbl_h: float
    final_water_rate_bbl_h: float
    initial_total_liquid_rate_m3_h: float
    final_total_liquid_rate_m3_h: float
    initial_total_liquid_rate_bbl_h: float
    final_total_liquid_rate_bbl_h: float
    initial_liquid_residence_time_h: float
    final_liquid_residence_time_h: float
    incremental_liquid_flowrate_m3_h: float
    incremental_liquid_flowrate_bbl_h: float
    transition_period_flowrate_m3_h: float
    transition_period_flowrate_bbl_h: float
    max_liquid_outflow_rate_bbl_h: float
    liquid_accumulation_m3: float
    liquid_accumulation_bbl: float
    formula_ref: dict[str, str]


def _validate_eaton(inp: EatonHoldupInput) -> None:
    for fld in (
        "pipe_diameter_m",
        "pressure_kpa_abs",
        "base_pressure_kpa_abs",
        "gas_flow_m3_s",
        "liquid_flow_m3_s",
        "liquid_viscosity_pa_s",
        "liquid_density_kg_m3",
        "surface_tension_n_m",
        "pipe_length_m",
    ):
        if getattr(inp, fld) <= 0:
            raise EatonCunliffeInputError(f"{fld} 必须 > 0")


def calc_eaton_holdup(inp: EatonHoldupInput) -> EatonHoldupResult:
    """WS-CA-PR-016 第一部分：Eaton (1967) 湿气管线持液率。"""
    _validate_eaton(inp)

    pipe_area_m2 = math.pi * inp.pipe_diameter_m**2 / 4.0
    v_sg_m_s = inp.gas_flow_m3_s / pipe_area_m2
    v_sl_m_s = inp.liquid_flow_m3_s / pipe_area_m2
    v_sg_ft_s = v_sg_m_s * _FT_PER_M
    v_sl_ft_s = v_sl_m_s * _FT_PER_M

    diameter_in = inp.pipe_diameter_m * _INCH_PER_M
    density_lb_ft3 = inp.liquid_density_kg_m3 * _LB_FT3_PER_KG_M3
    sigma_dyne_cm = inp.surface_tension_n_m * _DYNE_CM_PER_N_M
    viscosity_cp = inp.liquid_viscosity_pa_s * _CP_PER_PA_S

    n_lv = (
        1.938
        * v_sl_ft_s
        * (density_lb_ft3 / sigma_dyne_cm) ** 0.25
    )
    n_gv = (
        1.938
        * v_sg_ft_s
        * (density_lb_ft3 / sigma_dyne_cm) ** 0.25
    )
    n_d = (
        120.87
        / 12.0
        * diameter_in
        * (density_lb_ft3 / sigma_dyne_cm) ** 0.5
    )
    n_l = (
        0.1573
        * viscosity_cp
        * (1.0 / (density_lb_ft3 * sigma_dyne_cm**3)) ** 0.25
    )
    pressure_ratio = inp.pressure_kpa_abs / inp.base_pressure_kpa_abs
    n_e = (
        (n_lv**0.575 / (n_gv * n_d**0.0277))
        * pressure_ratio**0.05
        * (n_l / 0.00226) ** 0.1
    )
    ln_a = math.log(n_e)
    liquid_holdup_fraction = (
        0.7726
        + 0.264 * ln_a
        + 0.005081 * ln_a**2
        - 0.005968 * ln_a**3
        - 0.0005052 * ln_a**4
    )
    holdup_volume_m3 = (
        liquid_holdup_fraction
        * inp.pipe_length_m
        * pipe_area_m2
    )

    return EatonHoldupResult(
        v_sg_m_s=v_sg_m_s,
        v_sl_m_s=v_sl_m_s,
        v_sg_ft_s=v_sg_ft_s,
        v_sl_ft_s=v_sl_ft_s,
        n_lv=n_lv,
        n_gv=n_gv,
        n_d=n_d,
        n_l=n_l,
        n_e=n_e,
        liquid_holdup_fraction=liquid_holdup_fraction,
        holdup_volume_m3=holdup_volume_m3,
        ne_in_valid_range=_EATON_NE_MIN < n_e < _EATON_NE_MAX,
        formula_ref={
            "eaton_parameters": (
                "WS-CA-PR-016 H25-H29: NLV=1.938*Vsl*(den/st)^0.25, "
                "NGV=1.938*Vsg*(den/st)^0.25, ND=120.87/12*D*(den/st)^0.5, "
                "NL=0.1573*u*(1/(den*st^3))^0.25, "
                "NE=(NLV^0.575/(NGV*ND^0.0277))*(P/Pb)^0.05*(NL/0.00226)^0.1"
            ),
            "eaton_holdup": (
                "WS-CA-PR-016 H30 Eaton (1967): RL=0.7726+0.264*ln(NE)"
                "+0.005081*ln(NE)^2-0.005968*ln(NE)^3-0.0005052*ln(NE)^4"
                "（适用 0.006<NE<0.7）"
            ),
            "holdup_volume": (
                "WS-CA-PR-016 H33: V=RL*L*1000*(pi*(D_mm/1000)^2/4)"
            ),
        },
    )


def _validate_cunliffe(inp: CunliffeSlugCatcherInput) -> None:
    for fld in ("initial_gas_flow_mm3_d", "final_gas_flow_mm3_d"):
        if getattr(inp, fld) <= 0:
            raise EatonCunliffeInputError(f"{fld} 必须 > 0")
    for fld in (
        "initial_liquid_holdup_m3",
        "final_liquid_holdup_m3",
        "initial_condensate_rate_m3_h",
        "final_condensate_rate_m3_h",
        "initial_water_rate_m3_h",
        "final_water_rate_m3_h",
        "max_liquid_outflow_rate_m3_h",
    ):
        if getattr(inp, fld) < 0:
            raise EatonCunliffeInputError(f"{fld} 不能为负")
    if inp.initial_condensate_rate_m3_h + inp.initial_water_rate_m3_h <= 0:
        raise EatonCunliffeInputError("初始总液流量必须 > 0")
    if inp.final_condensate_rate_m3_h + inp.final_water_rate_m3_h <= 0:
        raise EatonCunliffeInputError("最终总液流量必须 > 0")


def calc_cunliffe_slug_catcher(
    inp: CunliffeSlugCatcherInput,
) -> CunliffeSlugCatcherResult:
    """WS-CA-PR-016 第二部分：Cunliffe (1978) 11 步 slug catcher sizing。"""
    _validate_cunliffe(inp)

    initial_gas_mmscf = inp.initial_gas_flow_mm3_d * _MMSCF_PER_MMSM3
    final_gas_mmscf = inp.final_gas_flow_mm3_d * _MMSCF_PER_MMSM3
    initial_holdup_bbl = inp.initial_liquid_holdup_m3 / _M3_PER_BBL
    final_holdup_bbl = inp.final_liquid_holdup_m3 / _M3_PER_BBL
    initial_cond_bbl_h = (
        inp.initial_condensate_rate_m3_h / _M3_PER_BBL
    )
    final_cond_bbl_h = inp.final_condensate_rate_m3_h / _M3_PER_BBL
    initial_gor = initial_cond_bbl_h * 24.0 / initial_gas_mmscf
    final_gor = final_cond_bbl_h * 24.0 / final_gas_mmscf
    initial_water_bbl_h = inp.initial_water_rate_m3_h / _M3_PER_BBL
    final_water_bbl_h = inp.final_water_rate_m3_h / _M3_PER_BBL

    initial_total_m3_h = (
        inp.initial_water_rate_m3_h
        + inp.initial_condensate_rate_m3_h
    )
    final_total_m3_h = (
        inp.final_water_rate_m3_h + inp.final_condensate_rate_m3_h
    )
    initial_total_bbl_h = initial_water_bbl_h + initial_cond_bbl_h
    final_total_bbl_h = final_water_bbl_h + final_cond_bbl_h

    initial_residence_h = (
        inp.initial_liquid_holdup_m3 / initial_total_m3_h
    )
    final_residence_h = inp.final_liquid_holdup_m3 / final_total_m3_h

    incremental_m3_h = (
        inp.initial_liquid_holdup_m3 - inp.final_liquid_holdup_m3
    ) / final_residence_h
    incremental_bbl_h = incremental_m3_h / _M3_PER_BBL
    transition_m3_h = incremental_m3_h + final_total_m3_h
    transition_bbl_h = incremental_bbl_h + final_total_bbl_h
    max_outflow_bbl_h = inp.max_liquid_outflow_rate_m3_h / _M3_PER_BBL
    accumulation_m3 = (
        transition_m3_h - inp.max_liquid_outflow_rate_m3_h
    ) * final_residence_h
    accumulation_bbl = accumulation_m3 / _M3_PER_BBL

    return CunliffeSlugCatcherResult(
        initial_gas_flow_mmscf_d=initial_gas_mmscf,
        final_gas_flow_mmscf_d=final_gas_mmscf,
        initial_liquid_holdup_bbl=initial_holdup_bbl,
        final_liquid_holdup_bbl=final_holdup_bbl,
        initial_condensate_rate_bbl_h=initial_cond_bbl_h,
        final_condensate_rate_bbl_h=final_cond_bbl_h,
        initial_gor_bbl_mmscf=initial_gor,
        final_gor_bbl_mmscf=final_gor,
        initial_water_rate_bbl_h=initial_water_bbl_h,
        final_water_rate_bbl_h=final_water_bbl_h,
        initial_total_liquid_rate_m3_h=initial_total_m3_h,
        final_total_liquid_rate_m3_h=final_total_m3_h,
        initial_total_liquid_rate_bbl_h=initial_total_bbl_h,
        final_total_liquid_rate_bbl_h=final_total_bbl_h,
        initial_liquid_residence_time_h=initial_residence_h,
        final_liquid_residence_time_h=final_residence_h,
        incremental_liquid_flowrate_m3_h=incremental_m3_h,
        incremental_liquid_flowrate_bbl_h=incremental_bbl_h,
        transition_period_flowrate_m3_h=transition_m3_h,
        transition_period_flowrate_bbl_h=transition_bbl_h,
        max_liquid_outflow_rate_bbl_h=max_outflow_bbl_h,
        liquid_accumulation_m3=accumulation_m3,
        liquid_accumulation_bbl=accumulation_bbl,
        formula_ref={
            "gas_conversion": (
                "WS-CA-PR-016 N39=N38*35.315（MMsm3/d→MMscf/d）"
            ),
            "holdup_bbl": (
                "WS-CA-PR-016 N42=N41/0.1589（XLS 桶常数 0.1589 m³/bbl）"
            ),
            "rates_gor": (
                "WS-CA-PR-016 N45=N44/0.1589，"
                "N47=N45*24/N39（bbl/MMscf）"
            ),
            "total_liquid": "WS-CA-PR-016 N52=N49+N44，N53=N50+N45",
            "residence_time": "WS-CA-PR-016 N55=N41/N52，S55=S41/S52",
            "incremental_flow": (
                "WS-CA-PR-016 N57=(N41-S41)/S55，N58=N57/0.1589"
            ),
            "transition_flow": "WS-CA-PR-016 N60=N57+S52，N61=N58+S53",
            "accumulation": (
                "WS-CA-PR-016 N63=最大外输流量；"
                "N64=N63/0.1589；N66=(N60-N63)*S55；N67=N66/0.1589"
            ),
        },
    )


__all__ = [
    "CunliffeSlugCatcherInput",
    "CunliffeSlugCatcherResult",
    "EatonCunliffeInputError",
    "EatonHoldupInput",
    "EatonHoldupResult",
    "calc_cunliffe_slug_catcher",
    "calc_eaton_holdup",
]
