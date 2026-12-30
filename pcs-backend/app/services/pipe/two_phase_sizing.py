"""API 14E 两相流管道尺寸（SPEC §3.2.2 V1.8）。

公式：
  ρ_mix = ρ_L·(1-ε) + ρ_V·ε
  V_e = C / √ρ_mix（API 14E 5th Ed §4.3.2 Eq.4）
  D_min = √(4·m / (π·ρ_mix·V_e))（连续性方程 + 冲蚀速度边界）

校核：
  - 临界携液（Turner 1966，气相主导 ε>0.5）：
      V_turner = 5.46·(σ·g·(ρ_L-ρ_V)/ρ_V²)^0.25
      is_safe = (V_g >= V_turner) 其中 V_g = m / (ρ_V·π·D_min²/4)
  - 液相主导 ε≤0.5：跳过 Turner 校核（v_turner=0, is_safe=True）

Imperial 双单位（仅 imperial_units=True）：
  d_in = d_min_m / 0.0254
  v_ft_s = v_m_s / 0.3048

覆盖范围（Worley 16.3 WS-CA-PR-005 对照）：
- 已覆盖：ρ_mix、V_e、d_min（SI/Imperial）、Turner 临界携液校核、
  calc_api14e_pipe_chain（最小 ID → 按管表选径 → 实际流速 → API 14E 压降，
  E32/E34/E35/E38–E47，批 6 新增）；选径复用 `pipe_selection_service`
  的 005 口径表（22" SCH80 保持旧表 ID 501.84）。
- 未覆盖：MAWP 校核、XLS 管表区外的自定义 Pipe Class；XLS 选径行标签与
  尺寸矛盾时以查表区为准。
- 算法族差异：与 `two_phase_service` 的 L-M-Baker 压降属不同方法族。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError
from app.services.pipe.pipe_selection_service import resolve_nps_pipe

_SURFACE_TENSION_WATER_AIR_DEFAULT: Final[float] = 0.02  # N/m（水-气 25°C）
_GRAVITY: Final[float] = 9.81  # m/s²


class Api14ePipeSizingInputError(PcsError):
    """API 14E 管道尺寸输入不合法（422）。"""

    code = "API14E_SIZING_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class Api14ePipeSizingInput:
    """API 14E 管道尺寸输入。"""

    mass_flow_kg_s: float
    rho_L_kg_m3: float
    rho_V_kg_m3: float
    void_fraction: float
    c_factor: float
    surface_tension_n_m: float = _SURFACE_TENSION_WATER_AIR_DEFAULT
    imperial_units: bool = False


@dataclass(frozen=True)
class Api14ePipeSizingResult:
    """API 14E 管道尺寸结果。"""

    d_min_m: float
    v_e_m_s: float
    v_turner_m_s: float
    is_liquid_unloading_safe: bool
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def _validate_input(inp: Api14ePipeSizingInput) -> None:
    """校验输入：F5 极端值 + F2 void_fraction 边界。"""
    if inp.mass_flow_kg_s <= 0:
        raise Api14ePipeSizingInputError(
            f"mass_flow={inp.mass_flow_kg_s} 必须 > 0"
        )
    if inp.rho_L_kg_m3 <= 0 or inp.rho_V_kg_m3 <= 0:
        raise Api14ePipeSizingInputError(
            f"密度必须 > 0（ρ_L={inp.rho_L_kg_m3}, ρ_V={inp.rho_V_kg_m3}）"
        )
    if not (0.0 <= inp.void_fraction <= 1.0):
        raise Api14ePipeSizingInputError(
            f"void_fraction={inp.void_fraction} 越界 [0,1]"
        )
    if not (50.0 <= inp.c_factor <= 250.0):
        raise Api14ePipeSizingInputError(
            f"C 因子={inp.c_factor} 越界 [50,250]"
        )


def calc_api14e_pipe_size(inp: Api14ePipeSizingInput) -> Api14ePipeSizingResult:
    """按 API 14E 计算最小管径 + Turner 临界携液校核。"""
    _validate_input(inp)
    rho_mix = (
        inp.rho_L_kg_m3 * (1.0 - inp.void_fraction)
        + inp.rho_V_kg_m3 * inp.void_fraction
    )
    v_e = inp.c_factor / math.sqrt(rho_mix)
    d_min = math.sqrt(
        4.0 * inp.mass_flow_kg_s / (math.pi * rho_mix * v_e)
    )

    # Turner 1966 临界携液（气相主导 ε>0.5；液相主导返回 0 + safe）
    if inp.void_fraction > 0.5:
        v_turner = 5.46 * (
            inp.surface_tension_n_m
            * _GRAVITY
            * (inp.rho_L_kg_m3 - inp.rho_V_kg_m3)
            / inp.rho_V_kg_m3**2
        ) ** 0.25
        v_g = inp.mass_flow_kg_s / (
            inp.rho_V_kg_m3 * math.pi * d_min**2 / 4.0
        )
        is_safe = v_g >= v_turner
    else:
        v_turner = 0.0
        is_safe = True

    imperial = None
    if inp.imperial_units:
        imperial = {
            "d_min_in": d_min / 0.0254,
            "v_e_ft_s": v_e / 0.3048,
            "v_turner_ft_s": v_turner / 0.3048,
        }

    return Api14ePipeSizingResult(
        d_min_m=d_min,
        v_e_m_s=v_e,
        v_turner_m_s=v_turner,
        is_liquid_unloading_safe=is_safe,
        imperial_conversion=imperial,
        formula_ref={
            "rho_mix": "ρ_mix = ρ_L(1-ε) + ρ_V·ε",
            "erosion_velocity": "V_e = C / √ρ_mix [API 14E 5th Ed §4.3.2 Eq.4]",
            "pipe_diameter": "D_min = √(4m/(π·ρ_mix·V_e)) [连续性方程]",
            "turner_critical_velocity": (
                "V_turner = 5.46·(σg(ρ_L-ρ_V)/ρ_V²)^0.25 "
                "[Turner 1966，气相主导 ε>0.5]"
            ),
        },
    )


# ---------------------------------------------------------------------------
# WS-CA-PR-005 扩展：API14E_SI 选径链（最小 ID → 管表选径 → 实际流速 → 压降）
# ---------------------------------------------------------------------------

# XLS API14E_SI 内部单位换算常数（恢复自原表公式文本，保留原精度）
_BBL_PER_M3: Final[float] = 0.1589873
_FT3_PER_BBL: Final[float] = 5.614583
_FT3_PER_BBL_VOL: Final[float] = 5.614
_PSIG_PER_BAR: Final[float] = 14.50377
_LB_PER_KG: Final[float] = 0.4535924
_LBFT3_PER_KGM3: Final[float] = 16.01846
_PSI_TO_BAR: Final[float] = 0.06894757
_C_TO_FT_S_FACTOR: Final[float] = 0.819737
_FT_TO_M: Final[float] = 0.3048


@dataclass(frozen=True)
class Api14ePipeChainInput:
    """WS-CA-PR-005 API14E_SI 选径链输入（E20–E44 cell 口径）。"""

    oil_flow_m3_d: float
    gas_oil_ratio_m3_m3: float
    oil_specific_gravity: float
    gas_specific_gravity: float
    inlet_pressure_barg: float
    inlet_temperature_c: float
    gas_compressibility: float
    c_factor: float
    nominal_size_in: str
    schedule: str
    equivalent_length_m: float
    assumed_mawp_barg: float = 29.0 / 14.5
    imperial_units: bool = False


@dataclass(frozen=True)
class Api14ePipeChainResult:
    rho_mix_kg_m3: float
    v_e_m_s: float
    d_min_mm: float
    selected_pipe_table_index: int
    selected_nominal_size_in: str
    selected_od_mm: float
    selected_wall_thickness_mm: float
    selected_id_mm: float
    selected_schedule: str
    total_mass_flow_kg_h: float
    v_inlet_m_s: float
    v_outlet_m_s: float
    is_erosion_safe: bool
    pressure_drop_per_length_bar_per_m: float
    pressure_drop_total_bar: float
    mawp_barg: float
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


def _validate_chain_input(inp: Api14ePipeChainInput) -> None:
    if inp.oil_flow_m3_d <= 0:
        raise Api14ePipeSizingInputError(
            f"oil_flow_m3_d={inp.oil_flow_m3_d} 必须 > 0"
        )
    if inp.gas_oil_ratio_m3_m3 < 0:
        raise Api14ePipeSizingInputError(
            f"gas_oil_ratio={inp.gas_oil_ratio_m3_m3} 不能为负"
        )
    if inp.oil_specific_gravity <= 0 or inp.gas_specific_gravity <= 0:
        raise Api14ePipeSizingInputError("油/气相对密度必须 > 0")
    if inp.inlet_pressure_barg <= 0:
        raise Api14ePipeSizingInputError(
            f"inlet_pressure_barg={inp.inlet_pressure_barg} 必须 > 0"
        )
    if inp.gas_compressibility <= 0:
        raise Api14ePipeSizingInputError(
            f"gas_compressibility={inp.gas_compressibility} 必须 > 0"
        )
    if not (50.0 <= inp.c_factor <= 250.0):
        raise Api14ePipeSizingInputError(
            f"C 因子={inp.c_factor} 越界 [50,250]"
        )
    if inp.equivalent_length_m <= 0:
        raise Api14ePipeSizingInputError(
            f"equivalent_length_m={inp.equivalent_length_m} 必须 > 0"
        )


def calc_api14e_pipe_chain(inp: Api14ePipeChainInput) -> Api14ePipeChainResult:
    """WS-CA-PR-005 API14E_SI 选径链（XLS L20–L47 公式逐格复现）。"""
    _validate_chain_input(inp)
    try:
        pipe = resolve_nps_pipe(inp.nominal_size_in, inp.schedule)
    except ValueError as exc:
        raise Api14ePipeSizingInputError(str(exc)) from exc

    oil_bbl_d = inp.oil_flow_m3_d / _BBL_PER_M3
    gor_scf_bbl = inp.gas_oil_ratio_m3_m3 * _FT3_PER_BBL
    gas_mmscf_d = oil_bbl_d * gor_scf_bbl / 1e6
    p_psig = inp.inlet_pressure_barg * _PSIG_PER_BAR
    t_f = inp.inlet_temperature_c * 1.8 + 32.0
    z = inp.gas_compressibility

    rho_lbft3 = (
        12409.0 * inp.oil_specific_gravity * (p_psig + 14.7)
        + 2.7 * gor_scf_bbl * inp.gas_specific_gravity * (p_psig + 14.7)
    ) / (
        198.7 * (p_psig + 14.7)
        + gor_scf_bbl * (t_f + 460.0) * z
    )
    rho_mix = rho_lbft3 * _LBFT3_PER_KGM3

    h33 = inp.c_factor * _C_TO_FT_S_FACTOR
    h34_ft_s = h33 / math.sqrt(rho_lbft3)
    v_e_m_s = h34_ft_s * _FT_TO_M

    gas_expansion = (
        9.35
        + z * (gor_scf_bbl * (t_f + 460.0)) / (21.25 * (p_psig + 14.7))
    )
    d_min_in = math.sqrt(
        (gas_expansion / h34_ft_s) * (oil_bbl_d / 1000.0) * (4.0 / math.pi)
    )
    d_min_mm = d_min_in * 25.4

    id_in = pipe.inner_diameter_mm / 25.4
    length_ft = inp.equivalent_length_m / _FT_TO_M
    mass_lb_h = (
        (oil_bbl_d / 24.0) * 62.3 * 35.31 * 0.15899 * inp.oil_specific_gravity
        + (gas_mmscf_d * 1e6 / 24.0) * inp.gas_specific_gravity * 0.076288
    )
    total_mass_flow_kg_h = mass_lb_h * _LB_PER_KG
    dp_psi = (
        (5.0 * mass_lb_h**2) / (1e6 * id_in**5 * rho_lbft3)
    ) * (length_ft / 100.0)
    dp_bar = dp_psi * _PSI_TO_BAR

    q_gas_inlet_ft3_h = (
        ((gas_mmscf_d * 1e6 / 24.0) * (460.0 + t_f) * 14.7)
        / (520.0 * (14.7 + p_psig))
        * z
    )
    q_oil_ft3_h = oil_bbl_d * _FT3_PER_BBL_VOL / 24.0
    q_gas_outlet_ft3_h = (
        ((gas_mmscf_d * 1e6 / 24.0) * (460.0 + t_f) * 14.7)
        / (520.0 * (14.7 + (p_psig - dp_psi)))
        * z
    )
    v_in_ft_s = (
        (q_gas_inlet_ft3_h + q_oil_ft3_h) * 144.0 * 4.0
    ) / (3.14 * id_in**2 * 3600.0)
    v_out_ft_s = (
        (q_oil_ft3_h + q_gas_outlet_ft3_h) * 144.0 * 4.0
    ) / (3.14 * id_in**2 * 3600.0)
    v_in_m_s = v_in_ft_s * _FT_TO_M
    v_out_m_s = v_out_ft_s * _FT_TO_M

    imperial = None
    if inp.imperial_units:
        imperial = {
            "v_e_ft_s": h34_ft_s,
            "d_min_in": d_min_in,
            "v_inlet_ft_s": v_in_ft_s,
            "v_outlet_ft_s": v_out_ft_s,
            "pressure_drop_psi": dp_psi,
            "pressure_drop_psi_per_100ft": dp_psi / (length_ft / 100.0),
        }
    return Api14ePipeChainResult(
        rho_mix_kg_m3=rho_mix,
        v_e_m_s=v_e_m_s,
        d_min_mm=d_min_mm,
        selected_pipe_table_index=pipe.table_index,
        selected_nominal_size_in=pipe.nominal_size_in,
        selected_od_mm=pipe.od_mm,
        selected_wall_thickness_mm=pipe.wall_thickness_mm,
        selected_id_mm=pipe.inner_diameter_mm,
        selected_schedule=pipe.schedule_label,
        total_mass_flow_kg_h=total_mass_flow_kg_h,
        v_inlet_m_s=v_in_m_s,
        v_outlet_m_s=v_out_m_s,
        is_erosion_safe=v_in_m_s <= v_e_m_s and v_out_m_s <= v_e_m_s,
        pressure_drop_per_length_bar_per_m=dp_bar / inp.equivalent_length_m,
        pressure_drop_total_bar=dp_bar,
        mawp_barg=inp.assumed_mawp_barg,
        imperial_conversion=imperial,
        formula_ref={
            "rho_mix": (
                "WS-CA-PR-005 API14E_SI H32: 油气混合物密度 "
                "lb/ft³→kg/m³（×16.01846）"
            ),
            "erosion_velocity": (
                "WS-CA-PR-005 API14E_SI H33/H34: "
                "V_e=(C·0.819737)/√ρ ×0.3048 m/s"
            ),
            "min_pipe_id": (
                "WS-CA-PR-005 API14E_SI H35: "
                "D_min=√(((9.35+Z·GOR·(T+460)/(21.25·(P+14.7)))/V_e)"
                "·(Q_o/1000)·4/π) in → mm"
            ),
            "selected_pipe": (
                "WS-CA-PR-005 API14E_SI J41/J42/J43 管表 L25:Z57 "
                "→ pipe_selection_service.resolve_nps_pipe"
            ),
            "velocity": (
                "WS-CA-PR-005 API14E_SI H45/H46: "
                "v=((Q_g+Q_o)·144·4)/(3.14·ID_in²·3600) ft/s → m/s"
            ),
            "pressure_drop": (
                "WS-CA-PR-005 API14E_SI H47: "
                "ΔP=(5·ṁ_lb²)/(1e6·ID_in⁵·ρ_lbft³)·(L_ft/100) psi → bar"
            ),
            "mawp": "WS-CA-PR-005 API14E_SI E36: MAWP=29/14.5 barg (assumed)",
        },
    )


__all__ = [
    "Api14ePipeSizingInput",
    "Api14ePipeSizingResult",
    "Api14ePipeSizingInputError",
    "Api14ePipeChainInput",
    "Api14ePipeChainResult",
    "calc_api14e_pipe_size",
    "calc_api14e_pipe_chain",
]