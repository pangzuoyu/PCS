"""三相分离器（油水气）尺寸计算（SPEC §3.4.3 V1.5）。

5 段计算：
  1. 三相体积流量（油/水/气各自 m³/d）
  2. 堰板高度 H_w（控制油水界面）
  3. 油水界面位置（SPEC §3.4.3 Eq.1）
  4. 停留时间 t_r（液相 ≥ 5 min，气相 ≥ 10 s）
  5. 体积校核

调用 C-12 公共服务（D7 接口冻结）：
  - calc_partial_volume（D7 接口冻结）算 H_total 体积

覆盖范围（Worley 16.3 WS-CA-PR-011 对照）：
- 已覆盖：三相流量、堰高/油水界面、合并液相停留时间（保留）、油/水停留时间
  分开计算（NLL→NIL / NIL→BOV）、Souders-Brown Vmax 与气相 CSA 校核
  （不足时 INSUFFICIENT GAS FLOW CSA 警告）、四喷嘴最小 ID、11 段仪表间距表、
  slug 占控制容积比例（批 5 新增）。
- 未覆盖：VBA GoalSeek 宏 `Res_Time()` 迭代路径（样例行无需调整，out_of_scope）；
  XLS 下其它非样例工况。
- 算法族差异：既有合并液相停留时间字段保留，与 XLS 油相单独口径并存。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError
from app.services.vessel.vessel_service import (
    HeadType,
    PartialVolumeInput,
    VesselShape,
    calc_partial_volume,
)

_RESIDENCE_TIME_LIQUID_MIN: Final[float] = 5.0
_RESIDENCE_TIME_GAS_S: Final[float] = 10.0

# WS-CA-PR-011 扩展口径（Separator sheet r37-r75）
_SOUDERS_BROWN_K_M_S: Final[float] = 0.05
_MAX_INLET_MOMENTUM_KG_S2: Final[float] = 1000.0
_MAX_OUTLET_MOMENTUM_KG_S2: Final[float] = 3750.0
_MAX_OUTLET_VELOCITY_M_S: Final[float] = 1.0
_SECONDS_PER_DAY: Final[float] = 86400.0
_MINUTES_PER_DAY: Final[float] = 1440.0
# 仪表间距表段高（自 BOV 向上；末三段特殊：weir 段上沿=weir_height，气相段上沿=D）
_INSTRUMENT_BOTTOM_SUM_M: Final[float] = 1.0  # 0.3+0.15+0.2+0.2+0.15
_INSTRUMENT_WEIR_MIN_M: Final[float] = 0.15
_INSTRUMENT_ABOVE_WEIR_SUM_M: Final[float] = 0.7  # 0.15+0.2+0.2+0.15
_INSTRUMENT_GAS_MIN_M: Final[float] = 0.3

# (段名, Phase, 要求控制时间 min, 最小控制高度 m)，自 BOV 向上
_INSTRUMENT_ROWS_BOTTOM_UP: Final[tuple[tuple[str, str, float | None, float], ...]] = (
    ("BOV to LiALL", "Water", None, 0.3),
    ("LiALL to LiAL", "Water", 1.0, 0.15),
    ("LiAL to NiL", "Water", 1.5, 0.2),
    ("NiL to LiAH", "Water", 1.5, 0.2),
    ("LiAH to LiAHH", "Water", 1.0, 0.15),
    ("LiAHH to Weir/LALL", "Oil/Water", None, 0.15),
    ("Weir/LALL to LAL", "Oil", 1.0, 0.15),
    ("LAL to NLL", "Oil", 1.5, 0.2),
    ("NLL to LAH", "Oil", 1.5, 0.2),
    ("LAH to LAHH", "Oil", 1.0, 0.15),
    ("LAHH to TOV", "Gas", None, 0.3),
)

# Imperial 单位换算
_M3_TO_FT3: Final[float] = 35.3147


class ThreePhaseSeparatorError(PcsError):
    """三相分离器输入校验失败（422）。"""

    code = "THREE_PHASE_SEPARATOR_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class ThreePhaseSeparatorInput:
    """三相分离器输入（frozen dataclass）。

    物理量 SI 单位：
      - 长度 m，质量流量 kg/d，密度 kg/m³。
    """

    vessel_shape: VesselShape
    diameter_m: float
    length_m: float
    head_type: HeadType
    oil_mass_rate_kg_d: float
    water_mass_rate_kg_d: float
    gas_mass_rate_kg_d: float
    oil_density_kg_m3: float
    water_density_kg_m3: float
    gas_density_kg_m3: float
    weir_height_m: float
    oil_water_interface_target_m: float
    imperial_units: bool = False
    # WS-CA-PR-011 扩展输入（缺省保持既有调用不变）
    weir_distance_from_outlet_m: float = 0.0
    slug_volume_m3: float = 0.0


@dataclass(frozen=True)
class InstrumentSpacingRow:
    """WS-CA-PR-011 r57-r69 仪表间距表单行（frozen）。"""

    segment: str
    phase: str
    required_control_time_min: float | None
    min_control_height_m: float
    calc_control_height_m: float
    cumulative_height_m: float
    control_volume_m3: float | None
    calc_residence_time_min: float | None
    diff_min: float | None


@dataclass(frozen=True)
class ThreePhaseSeparatorResult:
    """三相分离器结果（frozen dataclass）。"""

    oil_vol_rate_m3_d: float
    water_vol_rate_m3_d: float
    gas_vol_rate_m3_d: float
    oil_water_interface_m: float
    weir_height_required_m: float
    liquid_residence_time_min: float
    gas_residence_time_s: float
    is_residence_time_ok: bool
    total_volume_m3: float
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]
    # WS-CA-PR-011 扩展输出（竖向/几何不满足 11 段阶梯时为 None/空）
    oil_residence_time_min: float | None
    water_residence_time_min: float | None
    souders_brown_vmax_m_s: float
    gas_csa_min_m2: float
    gas_csa_actual_m2: float | None
    gas_flow_warnings: tuple[str, ...]
    nozzle_inlet_min_id_m: float
    nozzle_vapour_outlet_min_id_m: float
    nozzle_oil_outlet_min_id_m: float
    nozzle_water_outlet_min_id_m: float
    instrument_spacing: tuple[InstrumentSpacingRow, ...]
    slug_percent_of_control_volume: float | None


def _validate_input(inp: ThreePhaseSeparatorInput) -> None:
    """F2 + F5：几何/流量/密度 + weir_height 边界校验。"""
    if inp.diameter_m <= 0:
        raise ThreePhaseSeparatorError(
            f"diameter_m={inp.diameter_m} 必须 > 0"
        )
    if inp.length_m < 0:
        raise ThreePhaseSeparatorError(
            f"length_m={inp.length_m} 必须 ≥ 0"
        )
    for fld in (
        "oil_mass_rate_kg_d",
        "water_mass_rate_kg_d",
        "gas_mass_rate_kg_d",
    ):
        if getattr(inp, fld) < 0:
            raise ThreePhaseSeparatorError(f"{fld} 不能为负")
    if (
        inp.oil_density_kg_m3 <= 0
        or inp.water_density_kg_m3 <= 0
        or inp.gas_density_kg_m3 <= 0
    ):
        raise ThreePhaseSeparatorError("油/水/气密度必须 > 0")
    # F2 boundary：weir_height 严格 0 < H_w < D
    if not (0.0 < inp.weir_height_m < inp.diameter_m):
        raise ThreePhaseSeparatorError(
            f"weir_height={inp.weir_height_m} 越界 (0, D={inp.diameter_m})"
        )
    if inp.oil_water_interface_target_m < 0:
        raise ThreePhaseSeparatorError(
            "oil_water_interface_target_m 不能为负"
        )
    if not (0.0 <= inp.weir_distance_from_outlet_m <= inp.length_m):
        raise ThreePhaseSeparatorError(
            f"weir_distance_from_outlet_m={inp.weir_distance_from_outlet_m} "
            f"越界 [0, length_m={inp.length_m}]"
        )
    if inp.slug_volume_m3 < 0:
        raise ThreePhaseSeparatorError("slug_volume_m3 不能为负")


def _circular_segment_area(diameter_m: float, height_m: float) -> float:
    """水平圆筒液相高度 h 对应的弓形截面积（m²）。"""
    if height_m <= 0.0:
        return 0.0
    r = diameter_m / 2.0
    if height_m >= diameter_m:
        return math.pi * r * r
    return (
        r * r * math.acos((r - height_m) / r)
        - (r - height_m) * math.sqrt(max(0.0, 2.0 * r * height_m - height_m * height_m))
    )


def _horizontal_head_partial_one(
    inp: ThreePhaseSeparatorInput, height_m: float
) -> float:
    """水平容器单端封头的部分体积（calc_partial_volume 返回两端之和 / 2）。"""
    pv = calc_partial_volume(
        PartialVolumeInput(
            D_m=inp.diameter_m,
            L_m=0.0,
            head_type=inp.head_type,
            H_m=height_m,
            n_vessels=1,
            vessel_shape="HORIZONTAL",
        )
    )
    return pv.head_volume_m3 / 2.0


def _upstream_band_volume(
    inp: ThreePhaseSeparatorInput, h_lo: float, h_hi: float, upstream_length_m: float
) -> float:
    """堰上游段（单端封头 + 筒体 upstream_length）h_lo→h_hi 体积（Vband_RT 口径）。"""
    cyl_area = _circular_segment_area(inp.diameter_m, h_hi) - _circular_segment_area(
        inp.diameter_m, h_lo
    )
    head = _horizontal_head_partial_one(inp, h_hi) - _horizontal_head_partial_one(
        inp, h_lo
    )
    return cyl_area * upstream_length_m + head


def _full_band_volume(inp: ThreePhaseSeparatorInput, h_lo: float, h_hi: float) -> float:
    """全容器（两端封头 + 全长筒体）h_lo→h_hi 体积（Vband_Inst 口径）。"""
    def _partial(h: float) -> float:
        return calc_partial_volume(
            PartialVolumeInput(
                D_m=inp.diameter_m,
                L_m=inp.length_m,
                head_type=inp.head_type,
                H_m=h,
                n_vessels=1,
                vessel_shape="HORIZONTAL",
            )
        ).partial_volume_m3

    return _partial(h_hi) - _partial(h_lo)


def calc_three_phase_separator(
    inp: ThreePhaseSeparatorInput,
) -> ThreePhaseSeparatorResult:
    """三相分离器（油水气）尺寸计算（SPEC §3.4.3 V1.5）。

    计算项：
      - 三相体积流量（油/水/气 m³/d）
      - 油水界面位置 H_ow = H·(ρ_w - ρ_oil)/(ρ_w - ρ_g)（SPEC §3.4.3 Eq.1 反推 H_total）
      - 堰板高度（按 weir_height_m 校核）
      - 停留时间：液 5 min / 气 10 s（GPSA §4.4）
      - 体积校核：调用 C-12 calc_partial_volume（D7 冻结）

    Args:
        inp: ThreePhaseSeparatorInput（frozen）

    Returns:
        ThreePhaseSeparatorResult（frozen）

    Raises:
        ThreePhaseSeparatorError: 输入校验失败（F2 weir_height 越界、F5 极值）
    """
    _validate_input(inp)

    # 1. 三相体积流量（油/水/气 m³/d）
    q_oil = inp.oil_mass_rate_kg_d / inp.oil_density_kg_m3
    q_water = inp.water_mass_rate_kg_d / inp.water_density_kg_m3
    q_gas = inp.gas_mass_rate_kg_d / inp.gas_density_kg_m3
    q_liquid = q_oil + q_water

    # 2. 油水界面（SPEC §3.4.3 Eq.1 反推 H_total）
    # H_total = H_ow · (ρ_w - ρ_g) / (ρ_w - ρ_oil)
    h_total = inp.oil_water_interface_target_m * (
        inp.water_density_kg_m3 - inp.gas_density_kg_m3
    ) / (inp.water_density_kg_m3 - inp.oil_density_kg_m3)

    # 3. 容器几何最大可用高度 h_max
    # Z-2 v5：移除 Final[...]（mypy warning），普通 dict 即可
    head_depth_map = {
        "HEMISPHERICAL": lambda D: D / 2.0,
        "2:1_ELLIPTICAL": lambda D: D / 4.0,
        "TORISPHERICAL": lambda D: 0.169 * D,
        "FLAT": lambda D: 0.0,
    }
    head_depth = head_depth_map[inp.head_type](inp.diameter_m)
    if inp.vessel_shape == "HORIZONTAL":
        h_max = inp.diameter_m
    else:
        h_max = inp.diameter_m + 2.0 * head_depth
    if h_total > h_max:
        raise ThreePhaseSeparatorError(
            f"H_total={h_total:.3f}m > h_max={h_max:.3f}m（油水界面目标越界）"
        )

    h_ow = inp.oil_water_interface_target_m
    h_w_required = inp.weir_height_m

    # 4. 调用 C-12 calc_partial_volume（D7 冻结）算液体体积
    pv_inp = PartialVolumeInput(
        D_m=inp.diameter_m,
        L_m=inp.length_m,
        head_type=inp.head_type,
        H_m=h_total,
        n_vessels=1,
        vessel_shape=inp.vessel_shape,
    )
    pv_result = calc_partial_volume(pv_inp)
    v_total = pv_result.total_volume_m3
    v_liquid_part = pv_result.partial_volume_m3

    # 5. 停留时间（液/气）
    t_r_liquid_min = (
        v_liquid_part / q_liquid * 1440.0 if q_liquid > 0 else float("inf")
    )
    t_r_gas_s = (
        v_total / q_gas * 86400.0 if q_gas > 0 else float("inf")
    )
    is_ok = (
        t_r_liquid_min >= _RESIDENCE_TIME_LIQUID_MIN
        and t_r_gas_s >= _RESIDENCE_TIME_GAS_S
    )

    # 6. WS-CA-PR-011 扩展（Separator r37-r75）
    q_oil_m3_s = q_oil / _SECONDS_PER_DAY
    q_water_m3_s = q_water / _SECONDS_PER_DAY
    q_gas_m3_s = q_gas / _SECONDS_PER_DAY
    q_total_vol_m3_d = q_oil + q_water + q_gas
    total_mass_kg_d = (
        inp.oil_mass_rate_kg_d
        + inp.water_mass_rate_kg_d
        + inp.gas_mass_rate_kg_d
    )
    rho_mix = (
        total_mass_kg_d / q_total_vol_m3_d if q_total_vol_m3_d > 0 else 0.0
    )

    # Souders-Brown 气相空间截面校核（J38-J41；XLS ρ_L 取油密度 J22）
    vmax = _SOUDERS_BROWN_K_M_S * math.sqrt(
        max(
            0.0,
            (inp.oil_density_kg_m3 - inp.gas_density_kg_m3)
            / inp.gas_density_kg_m3,
        )
    )
    csa_min = q_gas_m3_s / vmax if vmax > 0 else float("inf")
    csa_actual: float | None = None
    gas_warnings: list[str] = []
    if inp.vessel_shape == "HORIZONTAL":
        gas_height = inp.diameter_m - (
            inp.weir_height_m + _INSTRUMENT_ABOVE_WEIR_SUM_M
        )
        if gas_height < _INSTRUMENT_GAS_MIN_M:
            gas_warnings.append(
                "Gas Flow Area Height Less Than Minimum Allowable"
            )
        if 0.0 < gas_height < inp.diameter_m:
            csa_actual = _circular_segment_area(inp.diameter_m, gas_height)
    if csa_actual is not None and csa_actual < csa_min:
        gas_warnings.append("INSUFFICIENT GAS FLOW CSA")

    # 喷嘴最小内径（L46/L47、AB46/AB47、L52/AB52）
    if q_total_vol_m3_d > 0 and rho_mix > 0:
        v_inlet = math.sqrt(_MAX_INLET_MOMENTUM_KG_S2 / rho_mix)
        nozzle_inlet_id = math.sqrt(
            4.0 * (q_total_vol_m3_d / _SECONDS_PER_DAY)
            / (math.pi * v_inlet)
        )
    else:
        nozzle_inlet_id = 0.0
    v_vapour = math.sqrt(
        _MAX_OUTLET_MOMENTUM_KG_S2 / inp.gas_density_kg_m3
    )
    nozzle_vapour_id = math.sqrt(
        4.0 * q_gas_m3_s / (math.pi * v_vapour)
    )
    nozzle_oil_id = math.sqrt(
        4.0 * q_oil_m3_s
        / (math.pi * _MAX_OUTLET_VELOCITY_M_S)
    )
    nozzle_water_id = math.sqrt(
        4.0 * q_water_m3_s
        / (math.pi * _MAX_OUTLET_VELOCITY_M_S)
    )

    # 11 段仪表间距表 + 油/水单独停留时间 + slug（r57-r75）
    instrument_rows: tuple[InstrumentSpacingRow, ...] = ()
    oil_rt: float | None = None
    water_rt: float | None = None
    slug_pct: float | None = None
    if inp.vessel_shape == "HORIZONTAL":
        weir_seg_ok = (
            inp.weir_height_m - _INSTRUMENT_BOTTOM_SUM_M
            >= _INSTRUMENT_WEIR_MIN_M - 1e-12
        )
        gas_seg_ok = (
            inp.diameter_m
            > inp.weir_height_m + _INSTRUMENT_ABOVE_WEIR_SUM_M
        )
        if weir_seg_ok and gas_seg_ok:
            upstream_length = (
                inp.length_m - inp.weir_distance_from_outlet_m
            )
            rows_bottom: list[InstrumentSpacingRow] = []
            cum_by_name: dict[str, float] = {}
            vol_by_name: dict[str, float] = {}
            h_lo = 0.0
            for idx, (
                segment,
                phase,
                req_time,
                min_height,
            ) in enumerate(_INSTRUMENT_ROWS_BOTTOM_UP):
                if idx == 5:  # LiAHH to Weir/LALL
                    calc_height = (
                        inp.weir_height_m - _INSTRUMENT_BOTTOM_SUM_M
                    )
                elif idx == 10:  # LAHH to TOV
                    calc_height = inp.diameter_m - (
                        inp.weir_height_m + _INSTRUMENT_ABOVE_WEIR_SUM_M
                    )
                else:
                    calc_height = min_height
                h_hi = h_lo + calc_height
                vol: float | None
                if phase == "Gas":
                    vol = None
                elif h_hi <= inp.weir_height_m + 1e-12:
                    vol = _upstream_band_volume(
                        inp, h_lo, h_hi, upstream_length
                    )
                else:
                    vol = _full_band_volume(inp, h_lo, h_hi)
                rt: float | None = None
                if req_time is not None and vol is not None:
                    if phase == "Water" and q_water > 0:
                        rt = vol * _MINUTES_PER_DAY / q_water
                    elif phase == "Oil" and q_oil > 0:
                        rt = vol * _MINUTES_PER_DAY / q_oil
                diff = (
                    rt - req_time
                    if (rt is not None and req_time is not None)
                    else None
                )
                rows_bottom.append(
                    InstrumentSpacingRow(
                        segment=segment,
                        phase=phase,
                        required_control_time_min=req_time,
                        min_control_height_m=min_height,
                        calc_control_height_m=calc_height,
                        cumulative_height_m=h_hi,
                        control_volume_m3=vol,
                        calc_residence_time_min=rt,
                        diff_min=diff,
                    )
                )
                cum_by_name[segment] = h_hi
                if vol is not None:
                    vol_by_name[segment] = vol
                h_lo = h_hi
            instrument_rows = tuple(reversed(rows_bottom))

            nil_height = cum_by_name["LiAL to NiL"]
            nll_height = cum_by_name["LAL to NLL"]
            if q_water > 0:
                water_rt = (
                    _upstream_band_volume(
                        inp, 0.0, nil_height, upstream_length
                    )
                    * _MINUTES_PER_DAY
                    / q_water
                )
            if q_oil > 0:
                oil_rt = (
                    _upstream_band_volume(
                        inp, nil_height, nll_height, upstream_length
                    )
                    * _MINUTES_PER_DAY
                    / q_oil
                )
            cv_nll_lah = vol_by_name["NLL to LAH"]
            if cv_nll_lah > 0:
                slug_pct = (
                    inp.slug_volume_m3 * 100.0 / cv_nll_lah
                )

    # Imperial 双单位（仅当请求）
    imperial = None
    if inp.imperial_units:
        imperial = {
            "oil_vol_rate_ft3_d": q_oil * _M3_TO_FT3,
            "water_vol_rate_ft3_d": q_water * _M3_TO_FT3,
            "gas_vol_rate_ft3_d": q_gas * _M3_TO_FT3,
        }

    return ThreePhaseSeparatorResult(
        oil_vol_rate_m3_d=q_oil,
        water_vol_rate_m3_d=q_water,
        gas_vol_rate_m3_d=q_gas,
        oil_water_interface_m=h_ow,
        weir_height_required_m=h_w_required,
        liquid_residence_time_min=t_r_liquid_min,
        gas_residence_time_s=t_r_gas_s,
        is_residence_time_ok=is_ok,
        total_volume_m3=v_total,
        imperial_conversion=imperial,
        formula_ref={
            "oil_water_interface": (
                "H_ow = H·(ρ_w - ρ_oil)/(ρ_w - ρ_g) [SPEC §3.4.3 Eq.1]"
            ),
            "residence_time": "GPSA §4.4 液 5 min / 气 10 s",
            "vessel_partial_volume": "调用 C-12 calc_partial_volume (D7 冻结)",
            "volumetric_flow": "Q = m_dot / ρ",
            "separate_residence_time": (
                "WS-CA-PR-011 K71/K72: 堰上游段 Vband_RT / Q × 60"
            ),
            "souders_brown_gas_csa": (
                "WS-CA-PR-011 J39-J41: Vmax=K·√((ρ_oil−ρ_gas)/ρ_gas); "
                "min CSA=Q_gas/Vmax; actual=水平气相弓形截面"
            ),
            "nozzle_sizing": (
                "WS-CA-PR-011 L46/L47, AB46/AB47, L52/AB52: "
                "v=√(N/ρ); ID=√(4Q/(πv))"
            ),
            "instrument_spacing": (
                "WS-CA-PR-011 r57-r69: Vband_Inst(全容器) / "
                "Vband_RT(堰上游单端封头+筒体)"
            ),
            "slug_volume": "WS-CA-PR-011 F75: S21×100 / CV_9 (NLL–LAH)",
        },
        oil_residence_time_min=oil_rt,
        water_residence_time_min=water_rt,
        souders_brown_vmax_m_s=vmax,
        gas_csa_min_m2=csa_min,
        gas_csa_actual_m2=csa_actual,
        gas_flow_warnings=tuple(gas_warnings),
        nozzle_inlet_min_id_m=nozzle_inlet_id,
        nozzle_vapour_outlet_min_id_m=nozzle_vapour_id,
        nozzle_oil_outlet_min_id_m=nozzle_oil_id,
        nozzle_water_outlet_min_id_m=nozzle_water_id,
        instrument_spacing=instrument_rows,
        slug_percent_of_control_volume=slug_pct,
    )


__all__ = [
    "InstrumentSpacingRow",
    "ThreePhaseSeparatorInput",
    "ThreePhaseSeparatorResult",
    "ThreePhaseSeparatorError",
    "calc_three_phase_separator",
]