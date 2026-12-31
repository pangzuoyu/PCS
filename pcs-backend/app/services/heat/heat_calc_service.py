"""换热器工艺计算 service（LMTD / ε-NTU / 传热与压降 / 面积与管数校核）。

ADR-0030 决策 6/8：全部 ChEDL 内核（ht==1.2.0）经 ``app.services.chedl_wrapper``
调用，本模块禁止直接 ``import ht``。

三种方法：
- ``LMTD``：已知热/冷侧四个端温，按热平衡求 Q、LMTD、Ft、MTD、UA_required，
  并由效能反算 NTU；提供几何与物性时进一步做传热系数、压降、面积校核。
- ``EPSILON_NTU``：已知入口温度与 UA（显式输入或几何计算得到的 U_service·A），
  按 ε-NTU 求效能、Q 与出口温度；提供几何时附带压降/管数校核。
- ``RATING``：必须提供完整几何与两侧物性；四端温齐全时等同 LMTD 校核，
  仅给入口温度时按几何 UA 做 ε-NTU 预测。

单位统一为 SI：温度 °C（温差 K）、热负荷 W、传热系数 W/(m²·K)、
压降 Pa、长度/直径 m、质量流量 kg/s、粘度 Pa·s、导热系数 W/(m·K)。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from app.services import chedl_wrapper as _chedl
from app.services.exceptions import PcsError

CalcMethod = Literal["LMTD", "EPSILON_NTU", "RATING"]
Arrangement = Literal["counterflow", "parallel", "shell_and_tube", "air_cooler"]
TubeSide = Literal["hot", "cold"]
LayoutAngle = Literal[30, 45, 60, 90]
AirSideCorrelation = Literal["esdu_high_fin", "esdu_low_fin", "briggs_young", "ganguli_vdi"]

_FORMULA_REF = "ht==1.2.0 (ChEDL, via chedl_wrapper)"
_ENERGY_BALANCE_WARN_PERCENT = 5.0


class HeatCalcError(PcsError):
    """换热器计算输入/计算异常（422 HEAT_INPUT_ERROR）。"""

    code = "HEAT_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class HeatSideInput:
    """单侧工艺物流参数。"""

    mass_flow_kg_s: float
    cp_j_kg_k: float
    rho_kg_m3: float | None = None
    mu_pa_s: float | None = None
    k_w_m_k: float | None = None
    fouling_m2_k_w: float = 0.0


@dataclass(frozen=True)
class HeatGeometryInput:
    """管壳式换热器几何参数。"""

    tube_od_m: float
    tube_thickness_m: float
    tube_length_m: float
    tube_count: int
    pitch_m: float
    shell_id_m: float
    baffle_spacing_m: float
    tube_passes: int = 1
    layout_angle_deg: LayoutAngle = 30
    baffle_count: int | None = None
    wall_conductivity_w_m_k: float = 16.0
    tube_side: TubeSide = "hot"
    tube_roughness_m: float = 0.0


@dataclass(frozen=True)
class HeatAirCoolerGeometryInput:
    """空冷器翅片管束几何参数；热侧为管程工艺流体，冷侧为空气。"""

    tube_od_m: float
    tube_thickness_m: float
    tube_length_m: float
    tube_rows: int
    tubes_per_row: int
    tube_passes: int
    pitch_normal_m: float
    pitch_parallel_m: float
    fin_height_m: float
    fin_thickness_m: float
    fin_density_per_m: float
    fin_conductivity_w_m_k: float = 205.0
    wall_conductivity_w_m_k: float = 16.0
    parallel_bays: int = 1
    bundles_per_bay: int = 1
    corbels: bool = False
    tube_roughness_m: float = 0.0
    air_side_correlation: AirSideCorrelation = "esdu_high_fin"


@dataclass(frozen=True)
class HeatCalcInput:
    """换热器工艺计算输入。"""

    method: CalcMethod
    hot: HeatSideInput
    cold: HeatSideInput
    hot_inlet_c: float
    cold_inlet_c: float
    hot_outlet_c: float | None = None
    cold_outlet_c: float | None = None
    arrangement: Arrangement = "counterflow"
    shell_count: int = 1
    ua_w_k: float | None = None
    geometry: HeatGeometryInput | None = None
    air_cooler: HeatAirCoolerGeometryInput | None = None


@dataclass(frozen=True)
class HeatCalcResult:
    """换热器工艺计算结果（平铺字段，供 API 响应模型直接校验）。"""

    method: str
    arrangement: str
    hot_inlet_c: float
    hot_outlet_c: float
    cold_inlet_c: float
    cold_outlet_c: float
    duty_w: float
    q_hot_w: float
    q_cold_w: float
    energy_balance_error_percent: float
    c_hot_w_k: float
    c_cold_w_k: float
    c_min_w_k: float
    c_max_w_k: float
    cr: float
    lmtd_k: float
    ft_correction: float
    mtd_k: float
    effectiveness: float
    ntu: float
    ua_required_w_k: float | None
    ua_available_w_k: float | None
    u_service_w_m2_k: float | None
    u_clean_w_m2_k: float | None
    u_required_w_m2_k: float | None
    h_tube_w_m2_k: float | None
    h_tube_outer_w_m2_k: float | None
    h_shell_w_m2_k: float | None
    wall_resistance_m2_k_w: float | None
    fouling_tube_outer_m2_k_w: float | None
    fouling_shell_m2_k_w: float | None
    clean_resistance_m2_k_w: float | None
    service_resistance_m2_k_w: float | None
    area_available_m2: float | None
    area_required_m2: float | None
    area_margin_percent: float | None
    area_check_passed: bool | None
    tube_count: int | None
    tube_count_max: int | None
    tube_count_check_passed: bool | None
    tube_side: str | None
    tube_inner_diameter_m: float | None
    bundle_diameter_m: float | None
    shell_clearance_m: float | None
    baffle_count: int | None
    tube_flow_area_m2: float | None
    tube_velocity_m_s: float | None
    shell_velocity_m_s: float | None
    reynolds_tube: float | None
    reynolds_shell: float | None
    prandtl_tube: float | None
    prandtl_shell: float | None
    nusselt_tube: float | None
    nusselt_shell: float | None
    tube_friction_pressure_drop_pa: float | None
    tube_minor_pressure_drop_pa: float | None
    tube_pressure_drop_pa: float | None
    shell_pressure_drop_pa: float | None
    h_air_w_m2_k: float | None
    air_side_area_m2: float | None
    air_min_flow_area_m2: float | None
    air_face_area_m2: float | None
    air_area_increase_ratio: float | None
    air_velocity_m_s: float | None
    reynolds_air: float | None
    prandtl_air: float | None
    air_pressure_drop_pa: float | None
    warnings: list[str]
    formula_ref: str


# ---------------------------------------------------------------------------
# 校验辅助
# ---------------------------------------------------------------------------


def _finite(value: float, field: str) -> float:
    if not math.isfinite(value):
        raise HeatCalcError(f"{field} 必须为有限数值", details={"field": field})
    return float(value)


def _positive(value: float, field: str) -> float:
    v = _finite(value, field)
    if v <= 0.0:
        raise HeatCalcError(f"{field} 必须大于 0", details={"field": field})
    return v


def _non_negative(value: float, field: str) -> float:
    v = _finite(value, field)
    if v < 0.0:
        raise HeatCalcError(f"{field} 不能小于 0", details={"field": field})
    return v


def _validate_side(side: HeatSideInput, label: str, need_thermal: bool) -> None:
    _positive(side.mass_flow_kg_s, f"{label}.mass_flow_kg_s")
    _positive(side.cp_j_kg_k, f"{label}.cp_j_kg_k")
    _non_negative(side.fouling_m2_k_w, f"{label}.fouling_m2_k_w")
    if need_thermal:
        for name in ("rho_kg_m3", "mu_pa_s", "k_w_m_k"):
            v = getattr(side, name)
            if v is None:
                raise HeatCalcError(
                    f"计算传热系数/压降需要 {label}.{name}",
                    details={"field": f"{label}.{name}"},
                )
            _positive(v, f"{label}.{name}")


def _validate_geometry(g: HeatGeometryInput) -> None:
    do = _positive(g.tube_od_m, "geometry.tube_od_m")
    t = _positive(g.tube_thickness_m, "geometry.tube_thickness_m")
    if 2.0 * t >= do:
        raise HeatCalcError(
            "geometry.tube_thickness_m 过大，管内径必须大于 0",
            details={"field": "geometry.tube_thickness_m"},
        )
    _positive(g.tube_length_m, "geometry.tube_length_m")
    if g.tube_count < 1:
        raise HeatCalcError(
            "geometry.tube_count 必须 >= 1", details={"field": "geometry.tube_count"}
        )
    if g.tube_passes < 1:
        raise HeatCalcError(
            "geometry.tube_passes 必须 >= 1", details={"field": "geometry.tube_passes"}
        )
    pitch = _positive(g.pitch_m, "geometry.pitch_m")
    if pitch <= do:
        raise HeatCalcError(
            "geometry.pitch_m 必须大于 tube_od_m", details={"field": "geometry.pitch_m"}
        )
    shell_id = _positive(g.shell_id_m, "geometry.shell_id_m")
    if shell_id <= do:
        raise HeatCalcError(
            "geometry.shell_id_m 必须大于 tube_od_m", details={"field": "geometry.shell_id_m"}
        )
    _positive(g.baffle_spacing_m, "geometry.baffle_spacing_m")
    _positive(g.wall_conductivity_w_m_k, "geometry.wall_conductivity_w_m_k")
    _non_negative(g.tube_roughness_m, "geometry.tube_roughness_m")
    if g.baffle_count is not None and g.baffle_count < 0:
        raise HeatCalcError(
            "geometry.baffle_count 不能小于 0", details={"field": "geometry.baffle_count"}
        )
    if g.layout_angle_deg not in (30, 45, 60, 90):
        raise HeatCalcError(
            "geometry.layout_angle_deg 仅支持 30/45/60/90",
            details={"field": "geometry.layout_angle_deg"},
        )


def _validate_air_cooler_geometry(g: HeatAirCoolerGeometryInput) -> None:
    do = _positive(g.tube_od_m, "air_cooler.tube_od_m")
    t = _positive(g.tube_thickness_m, "air_cooler.tube_thickness_m")
    if 2.0 * t >= do:
        raise HeatCalcError(
            "air_cooler.tube_thickness_m 过大，管内径必须大于 0",
            details={"field": "air_cooler.tube_thickness_m"},
        )
    _positive(g.tube_length_m, "air_cooler.tube_length_m")
    for name in ("tube_rows", "tubes_per_row", "tube_passes", "parallel_bays", "bundles_per_bay"):
        if int(getattr(g, name)) < 1:
            raise HeatCalcError(
                f"air_cooler.{name} 必须 >= 1", details={"field": f"air_cooler.{name}"}
            )
    for name in ("pitch_normal_m", "pitch_parallel_m"):
        pitch = _positive(getattr(g, name), f"air_cooler.{name}")
        if pitch <= do:
            raise HeatCalcError(
                f"air_cooler.{name} 必须大于 tube_od_m",
                details={"field": f"air_cooler.{name}"},
            )
    _positive(g.fin_height_m, "air_cooler.fin_height_m")
    fin_t = _positive(g.fin_thickness_m, "air_cooler.fin_thickness_m")
    density = _positive(g.fin_density_per_m, "air_cooler.fin_density_per_m")
    if 1.0 / density <= fin_t:
        raise HeatCalcError(
            "air_cooler.fin_density_per_m 过大：翅片间距必须大于翅片厚度",
            details={"field": "air_cooler.fin_density_per_m"},
        )
    _positive(g.fin_conductivity_w_m_k, "air_cooler.fin_conductivity_w_m_k")
    _positive(g.wall_conductivity_w_m_k, "air_cooler.wall_conductivity_w_m_k")
    _non_negative(g.tube_roughness_m, "air_cooler.tube_roughness_m")
    if g.air_side_correlation not in (
        "esdu_high_fin",
        "esdu_low_fin",
        "briggs_young",
        "ganguli_vdi",
    ):
        raise HeatCalcError(
            f"不支持的 air_side_correlation：{g.air_side_correlation}",
            details={"field": "air_cooler.air_side_correlation"},
        )


def _arrangement_subtype(arrangement: str) -> str:
    if arrangement == "shell_and_tube":
        return "S&T"
    if arrangement in ("counterflow", "parallel"):
        return arrangement
    raise HeatCalcError(
        f"不支持的 flow arrangement：{arrangement}", details={"field": "arrangement"}
    )


# ---------------------------------------------------------------------------
# 温差 / 效能
# ---------------------------------------------------------------------------


def _check_temperature_direction(
    thi: float, tho: float, tci: float, tco: float, arrangement: str
) -> None:
    if not (thi > tho and tco > tci):
        raise HeatCalcError(
            "温度方向不合法：需满足 hot_inlet > hot_outlet 且 cold_outlet > cold_inlet",
            details={"field": "temperatures"},
        )
    if arrangement == "parallel":
        if thi <= tci or tho <= tco:
            raise HeatCalcError(
                "并流温度约束不满足：需 hot_inlet > cold_inlet 且 hot_outlet > cold_outlet",
                details={"field": "temperatures"},
            )
    else:
        if thi <= tco or tho <= tci:
            raise HeatCalcError(
                "逆流/管壳式/空冷器温度约束不满足：端温差必须均为正"
                "（hot_inlet > cold_outlet 且 hot_outlet > cold_inlet）",
                details={"field": "temperatures"},
            )


def _lmtd_ft_mtd(
    thi: float,
    tho: float,
    tci: float,
    tco: float,
    arrangement: str,
    shell_count: int,
    *,
    air_rows: int = 1,
    air_passes: int = 1,
) -> tuple[float, float, float]:
    try:
        if arrangement == "parallel":
            lmtd = _chedl.ht_LMTD(thi, tho, tci, tco, counterflow=False)
            ft = 1.0
        else:
            lmtd = _chedl.ht_LMTD(thi, tho, tci, tco, counterflow=True)
            if arrangement == "shell_and_tube":
                ft = _chedl.ht_F_LMTD_Fakheri(thi, tho, tci, tco, shells=shell_count)
            elif arrangement == "air_cooler":
                ft = _chedl.ht_Ft_aircooler(
                    thi, tho, tci, tco, Ntp=air_passes, rows=air_rows
                )
            else:
                ft = 1.0
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"温差/Ft 计算失败：{e}", details={"field": "temperatures"}) from e
    if not math.isfinite(lmtd) or lmtd <= 0.0:
        raise HeatCalcError("LMTD 非正，温度条件不合法", details={"field": "temperatures"})
    if not math.isfinite(ft) or ft <= 0.0:
        raise HeatCalcError(
            "LMTD 修正系数 Ft 非正（可能温度交叉或壳程数/温度条件不匹配）",
            details={"field": "arrangement"},
        )
    if ft > 1.0 + 1e-9:
        # ht.air_cooler.Ft_aircooler 为拟合式，部分工况可能略超 1（达 ~2.5%）
        if arrangement == "air_cooler" and ft <= 1.05:
            ft = 1.0
        else:
            raise HeatCalcError("LMTD 修正系数 Ft 超过 1，温度参数异常")
    ft = min(1.0, ft)
    return lmtd, ft, lmtd * ft


def _capacity_rates(hot: HeatSideInput, cold: HeatSideInput) -> tuple[float, float, float, float]:
    c_hot = _positive(hot.mass_flow_kg_s * hot.cp_j_kg_k, "hot.C")
    c_cold = _positive(cold.mass_flow_kg_s * cold.cp_j_kg_k, "cold.C")
    return c_hot, c_cold, min(c_hot, c_cold), max(c_hot, c_cold)


# ---------------------------------------------------------------------------
# 几何传热 / 压降 / 校核
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _GeometryThermal:
    tube_dp_pa: float
    shell_dp_pa: float
    values: dict[str, float | int | bool | None]


def _tube_and_shell_side(
    g: HeatGeometryInput, hot: HeatSideInput, cold: HeatSideInput
) -> tuple[HeatSideInput, HeatSideInput]:
    if g.tube_side == "hot":
        return hot, cold
    return cold, hot


def _layout_pitches(g: HeatGeometryInput) -> tuple[float, float]:
    """返回 (pitch_parallel/SL, pitch_normal/ST)，单位 m。"""
    p = g.pitch_m
    angle = g.layout_angle_deg
    if angle in (30, 60):
        return p * math.sqrt(3.0) / 2.0, p
    if angle == 45:
        return p / math.sqrt(2.0), p / math.sqrt(2.0)
    return p, p


def _calc_geometry(
    g: HeatGeometryInput,
    hot: HeatSideInput,
    cold: HeatSideInput,
) -> _GeometryThermal:
    _validate_geometry(g)
    tube_fluid, shell_fluid = _tube_and_shell_side(g, hot, cold)

    # 物性在 validate 阶段已确保非空
    assert tube_fluid.rho_kg_m3 is not None
    assert tube_fluid.mu_pa_s is not None
    assert tube_fluid.k_w_m_k is not None
    assert shell_fluid.rho_kg_m3 is not None
    assert shell_fluid.mu_pa_s is not None
    assert shell_fluid.k_w_m_k is not None

    rho_t, mu_t, k_t = tube_fluid.rho_kg_m3, tube_fluid.mu_pa_s, tube_fluid.k_w_m_k
    rho_s, mu_s, k_s = shell_fluid.rho_kg_m3, shell_fluid.mu_pa_s, shell_fluid.k_w_m_k
    do = g.tube_od_m
    di = do - 2.0 * g.tube_thickness_m
    length = g.tube_length_m
    passes = g.tube_passes

    area_available = g.tube_count * math.pi * do * length
    tube_flow_area = g.tube_count * math.pi / 4.0 * di * di

    # --- 管程 ---
    v_tube = tube_fluid.mass_flow_kg_s / (rho_t * tube_flow_area)
    re_tube = _chedl.reynolds_fluids(rho_t, v_tube, di, mu_t)
    pr_tube = _positive(tube_fluid.cp_j_kg_k * mu_t / k_t, "tube.Pr")
    try:
        nu_tube = _chedl.ht_Nu_conv_internal(re_tube, pr_tube, eD=g.tube_roughness_m / di, Di=di)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"管程 Nu 计算失败：{e}", details={"field": "geometry"}) from e
    if not math.isfinite(nu_tube) or nu_tube <= 0.0:
        raise HeatCalcError("管程 Nu 非正，无法计算管内传热系数")
    h_tube = nu_tube * k_t / di

    m_per_tube = tube_fluid.mass_flow_kg_s / g.tube_count
    try:
        tube_friction_dp = _chedl.one_phase_dP_fluids(
            m_per_tube, rho_t, mu_t, di, roughness=g.tube_roughness_m, L=length * passes
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"管程压降计算失败：{e}", details={"field": "geometry"}) from e
    # Kern 管程回弯/进出口局部阻力：4·Ntp·(ρv²/2)
    tube_minor_dp = 4.0 * passes * 0.5 * rho_t * v_tube * v_tube
    tube_dp = tube_friction_dp + tube_minor_dp

    # --- 壳程 ---
    shell_id = g.shell_id_m
    try:
        clearance = _chedl.ht_shell_clearance(DShell=shell_id)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"壳体内径间隙计算失败：{e}", details={"field": "geometry"}) from e
    bundle_d = shell_id - clearance
    if bundle_d <= do:
        raise HeatCalcError(
            "管束直径过小，无法布置换热管", details={"field": "geometry.shell_id_m"}
        )

    sl, st = _layout_pitches(g)
    if st <= do:
        raise HeatCalcError("横向管间距必须大于管外径", details={"field": "geometry.pitch_m"})
    shell_cross_area = shell_id * (st - do) * g.baffle_spacing_m / st
    if shell_cross_area <= 0.0:
        raise HeatCalcError("壳程流通面积非正，检查管间距/折流板间距/壳径")
    v_shell = shell_fluid.mass_flow_kg_s / (rho_s * shell_cross_area)
    re_shell = _chedl.reynolds_fluids(rho_s, v_shell, do, mu_s)
    pr_shell = _positive(shell_fluid.cp_j_kg_k * mu_s / k_s, "shell.Pr")
    tube_rows = max(1, int(math.floor(bundle_d / sl)))
    try:
        nu_shell = _chedl.ht_Nu_Grimison_tube_bank(re_shell, pr_shell, do, tube_rows, sl, st)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"壳程 Nu 计算失败：{e}", details={"field": "geometry"}) from e
    if not math.isfinite(nu_shell) or nu_shell <= 0.0:
        raise HeatCalcError("壳程 Nu 非正，无法计算壳侧传热系数")
    h_shell = nu_shell * k_s / do

    if g.baffle_count is not None:
        baffle_count = g.baffle_count
    else:
        baffle_count = max(0, int(math.floor(length / g.baffle_spacing_m)) - 1)
    try:
        shell_dp = _chedl.ht_dP_Kern(
            shell_fluid.mass_flow_kg_s,
            rho_s,
            mu_s,
            shell_id,
            g.baffle_spacing_m,
            g.pitch_m,
            do,
            baffle_count,
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"壳程压降计算失败：{e}", details={"field": "geometry"}) from e

    # --- 总传热系数（外表面基准）---
    h_tube_outer = h_tube * di / do
    wall_res = do * math.log(do / di) / (2.0 * g.wall_conductivity_w_m_k)
    fouling_tube_input = hot.fouling_m2_k_w if g.tube_side == "hot" else cold.fouling_m2_k_w
    fouling_shell = cold.fouling_m2_k_w if g.tube_side == "hot" else hot.fouling_m2_k_w
    fouling_tube_outer = fouling_tube_input * do / di
    r_clean = 1.0 / h_tube_outer + wall_res + 1.0 / h_shell
    r_service = r_clean + fouling_tube_outer + fouling_shell
    if (
        not math.isfinite(r_clean)
        or r_clean <= 0.0
        or not math.isfinite(r_service)
        or r_service <= 0.0
    ):
        raise HeatCalcError("总热阻计算异常（传热系数/污垢热阻不合法）")
    u_clean = 1.0 / r_clean
    u_service = 1.0 / r_service

    # --- 管数校核 ---
    try:
        max_tubes = _chedl.ht_Ntubes_Phadkeb(
            bundle_d, do, g.pitch_m, passes, angle=float(g.layout_angle_deg)
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"最大布管数计算失败：{e}", details={"field": "geometry"}) from e
    tube_count_ok = g.tube_count <= max_tubes

    values: dict[str, float | int | bool | None] = {
        "u_service_w_m2_k": u_service,
        "u_clean_w_m2_k": u_clean,
        "h_tube_w_m2_k": h_tube,
        "h_tube_outer_w_m2_k": h_tube_outer,
        "h_shell_w_m2_k": h_shell,
        "wall_resistance_m2_k_w": wall_res,
        "fouling_tube_outer_m2_k_w": fouling_tube_outer,
        "fouling_shell_m2_k_w": fouling_shell,
        "clean_resistance_m2_k_w": r_clean,
        "service_resistance_m2_k_w": r_service,
        "area_available_m2": area_available,
        "tube_count": g.tube_count,
        "tube_count_max": int(max_tubes),
        "tube_count_check_passed": tube_count_ok,
        "tube_side": g.tube_side,
        "tube_inner_diameter_m": di,
        "bundle_diameter_m": bundle_d,
        "shell_clearance_m": clearance,
        "baffle_count": baffle_count,
        "tube_flow_area_m2": tube_flow_area,
        "tube_velocity_m_s": v_tube,
        "shell_velocity_m_s": v_shell,
        "reynolds_tube": re_tube,
        "reynolds_shell": re_shell,
        "prandtl_tube": pr_tube,
        "prandtl_shell": pr_shell,
        "nusselt_tube": nu_tube,
        "nusselt_shell": nu_shell,
        "tube_friction_pressure_drop_pa": tube_friction_dp,
        "tube_minor_pressure_drop_pa": tube_minor_dp,
        "tube_pressure_drop_pa": tube_dp,
        "shell_pressure_drop_pa": shell_dp,
    }
    return _GeometryThermal(tube_dp_pa=tube_dp, shell_dp_pa=shell_dp, values=values)


def _calc_air_cooler_geometry(
    g: HeatAirCoolerGeometryInput,
    hot: HeatSideInput,
    cold: HeatSideInput,
) -> _GeometryThermal:
    """空冷器：热侧工艺流体走管程，冷侧空气横掠翅片管束。"""
    _validate_air_cooler_geometry(g)
    process, air = hot, cold
    assert process.rho_kg_m3 is not None
    assert process.mu_pa_s is not None
    assert process.k_w_m_k is not None
    assert air.rho_kg_m3 is not None
    assert air.mu_pa_s is not None
    assert air.k_w_m_k is not None

    rho_p, mu_p, k_p = process.rho_kg_m3, process.mu_pa_s, process.k_w_m_k
    rho_a, mu_a, k_a = air.rho_kg_m3, air.mu_pa_s, air.k_w_m_k
    do = g.tube_od_m
    di = do - 2.0 * g.tube_thickness_m
    passes = g.tube_passes
    length = g.tube_length_m

    try:
        geom = _chedl.air_cooler_geometry_fluids(
            tube_rows=g.tube_rows,
            tube_passes=passes,
            tubes_per_row=g.tubes_per_row,
            tube_length=length,
            tube_diameter=do,
            tube_thickness=g.tube_thickness_m,
            fin_thickness=g.fin_thickness_m,
            fin_height=g.fin_height_m,
            fin_density=g.fin_density_per_m,
            pitch_normal=g.pitch_normal_m,
            pitch_parallel=g.pitch_parallel_m,
            parallel_bays=g.parallel_bays,
            bundles_per_bay=g.bundles_per_bay,
            corbels=g.corbels,
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(
            f"空冷器几何计算失败：{e}", details={"field": "air_cooler"}
        ) from e

    total_tubes = int(geom["tube_count"])
    if total_tubes < 1:
        raise HeatCalcError("空冷器管数非正", details={"field": "air_cooler"})
    tubes_per_pass = total_tubes / float(passes)
    tube_flow_area = tubes_per_pass * math.pi / 4.0 * di * di

    # --- 管程（工艺流体）---
    v_tube = process.mass_flow_kg_s / (rho_p * tube_flow_area)
    re_tube = _chedl.reynolds_fluids(rho_p, v_tube, di, mu_p)
    pr_tube = _positive(process.cp_j_kg_k * mu_p / k_p, "tube.Pr")
    try:
        nu_tube = _chedl.ht_Nu_conv_internal(
            re_tube, pr_tube, eD=g.tube_roughness_m / di, Di=di
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"管程 Nu 计算失败：{e}", details={"field": "air_cooler"}) from e
    if not math.isfinite(nu_tube) or nu_tube <= 0.0:
        raise HeatCalcError("管程 Nu 非正，无法计算管内传热系数")
    h_tube = nu_tube * k_p / di
    try:
        tube_friction_dp = _chedl.one_phase_dP_fluids(
            process.mass_flow_kg_s / tubes_per_pass,
            rho_p,
            mu_p,
            di,
            roughness=g.tube_roughness_m,
            L=length * passes,
        )
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"管程压降计算失败：{e}", details={"field": "air_cooler"}) from e
    tube_minor_dp = 4.0 * passes * 0.5 * rho_p * v_tube * v_tube
    tube_dp = tube_friction_dp + tube_minor_dp

    # --- 空气侧（横掠翅片管束）---
    area_air = float(geom["area_air_side_m2"])
    area_min = float(geom["area_min_m2"])
    if area_air <= 0.0 or area_min <= 0.0:
        raise HeatCalcError("空气侧传热/最小流通面积非正", details={"field": "air_cooler"})
    v_air = air.mass_flow_kg_s / (rho_a * area_min)
    re_air = _chedl.reynolds_fluids(rho_a, v_air, do, mu_a)
    pr_air = _positive(air.cp_j_kg_k * mu_a / k_a, "air.Pr")
    air_kwargs = {
        "m": air.mass_flow_kg_s,
        "A": area_air,
        "A_min": area_min,
        "A_increase": float(geom["area_increase_ratio"]),
        "A_fin": float(geom["area_fin_m2"]),
        "A_tube_showing": float(geom["area_tube_showing_m2"]),
        "tube_diameter": do,
        "fin_diameter": float(geom["fin_diameter_m"]),
        "fin_thickness": g.fin_thickness_m,
        "bare_length": float(geom["bare_length_m"]),
        "pitch_parallel": float(geom["pitch_parallel_m"]),
        "pitch_normal": float(geom["pitch_normal_m"]),
        "tube_rows": g.tube_rows,
        "rho": rho_a,
        "Cp": air.cp_j_kg_k,
        "mu": mu_a,
        "k": k_a,
        "k_fin": g.fin_conductivity_w_m_k,
    }
    try:
        if g.air_side_correlation == "esdu_high_fin":
            h_air = _chedl.ht_h_ESDU_high_fin(**air_kwargs)
        elif g.air_side_correlation == "esdu_low_fin":
            h_air = _chedl.ht_h_ESDU_low_fin(**air_kwargs)
        elif g.air_side_correlation == "briggs_young":
            by_kwargs = {
                k: v
                for k, v in air_kwargs.items()
                if k not in ("pitch_parallel", "pitch_normal", "tube_rows")
            }
            h_air = _chedl.ht_h_Briggs_Young(**by_kwargs)
        else:
            h_air = _chedl.ht_h_Ganguli_VDI(**air_kwargs)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"空气侧传热系数计算失败：{e}", details={"field": "air_cooler"}) from e
    if not math.isfinite(h_air) or h_air <= 0.0:
        raise HeatCalcError(
            "空气侧传热系数非正，检查几何/空气物性", details={"field": "air_cooler"}
        )

    dp_kwargs = {
        "m": air.mass_flow_kg_s,
        "A_min": area_min,
        "A_increase": float(geom["area_increase_ratio"]),
        "flow_area_contraction_ratio": float(geom["flow_area_contraction_ratio"]),
        "tube_diameter": do,
        "pitch_parallel": float(geom["pitch_parallel_m"]),
        "pitch_normal": float(geom["pitch_normal_m"]),
        "tube_rows": g.tube_rows,
        "rho": rho_a,
        "mu": mu_a,
    }
    try:
        if g.air_side_correlation == "esdu_low_fin":
            air_dp = _chedl.ht_dP_ESDU_low_fin(
                **dp_kwargs,
                fin_height=float(geom["fin_height_m"]),
                bare_length=float(geom["bare_length_m"]),
            )
        else:
            air_dp = _chedl.ht_dP_ESDU_high_fin(**dp_kwargs)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        raise HeatCalcError(f"空气侧压降计算失败：{e}", details={"field": "air_cooler"}) from e
    if not math.isfinite(air_dp) or air_dp < 0.0:
        raise HeatCalcError("空气侧压降异常", details={"field": "air_cooler"})

    # --- 总传热系数（裸管外表面积基准；h_air 已含翅片效率与扩展面积）---
    h_tube_outer = h_tube * di / do
    wall_res = do * math.log(do / di) / (2.0 * g.wall_conductivity_w_m_k)
    fouling_tube_outer = process.fouling_m2_k_w * do / di
    fouling_air = air.fouling_m2_k_w
    r_clean = 1.0 / h_tube_outer + wall_res + 1.0 / h_air
    r_service = r_clean + fouling_tube_outer + fouling_air
    if not math.isfinite(r_service) or r_service <= 0.0:
        raise HeatCalcError("总热阻计算异常（传热系数/污垢热阻不合法）")
    u_clean = 1.0 / r_clean
    u_service = 1.0 / r_service
    area_available = float(geom["area_bare_tube_m2"])

    values: dict[str, float | int | bool | None] = {
        "u_service_w_m2_k": u_service,
        "u_clean_w_m2_k": u_clean,
        "h_tube_w_m2_k": h_tube,
        "h_tube_outer_w_m2_k": h_tube_outer,
        "h_shell_w_m2_k": None,
        "h_air_w_m2_k": h_air,
        "wall_resistance_m2_k_w": wall_res,
        "fouling_tube_outer_m2_k_w": fouling_tube_outer,
        "fouling_shell_m2_k_w": fouling_air,
        "clean_resistance_m2_k_w": r_clean,
        "service_resistance_m2_k_w": r_service,
        "area_available_m2": area_available,
        "tube_count": total_tubes,
        "tube_count_max": None,
        "tube_count_check_passed": None,
        "tube_side": "hot",
        "tube_inner_diameter_m": di,
        "bundle_diameter_m": None,
        "shell_clearance_m": None,
        "baffle_count": None,
        "tube_flow_area_m2": tube_flow_area,
        "tube_velocity_m_s": v_tube,
        "shell_velocity_m_s": None,
        "reynolds_tube": re_tube,
        "reynolds_shell": None,
        "prandtl_tube": pr_tube,
        "prandtl_shell": None,
        "nusselt_tube": nu_tube,
        "nusselt_shell": None,
        "tube_friction_pressure_drop_pa": tube_friction_dp,
        "tube_minor_pressure_drop_pa": tube_minor_dp,
        "tube_pressure_drop_pa": tube_dp,
        "shell_pressure_drop_pa": None,
        "air_side_area_m2": area_air,
        "air_min_flow_area_m2": area_min,
        "air_face_area_m2": float(geom["area_face_m2"]),
        "air_area_increase_ratio": float(geom["area_increase_ratio"]),
        "air_velocity_m_s": v_air,
        "reynolds_air": re_air,
        "prandtl_air": pr_air,
        "air_pressure_drop_pa": air_dp,
    }
    return _GeometryThermal(tube_dp_pa=tube_dp, shell_dp_pa=0.0, values=values)


# ---------------------------------------------------------------------------
# 主计算入口
# ---------------------------------------------------------------------------


def calc_heat_exchanger(inp: HeatCalcInput) -> HeatCalcResult:
    """换热器工艺计算主入口（纯函数，不落库）。"""
    if inp.method not in ("LMTD", "EPSILON_NTU", "RATING"):
        raise HeatCalcError(f"不支持的计算方法：{inp.method}", details={"field": "method"})
    if inp.arrangement not in ("counterflow", "parallel", "shell_and_tube", "air_cooler"):
        raise HeatCalcError(
            f"不支持的 flow arrangement：{inp.arrangement}", details={"field": "arrangement"}
        )
    if inp.shell_count < 1:
        raise HeatCalcError("shell_count 必须 >= 1", details={"field": "shell_count"})
    if inp.arrangement == "air_cooler":
        if inp.air_cooler is None:
            raise HeatCalcError(
                "arrangement=air_cooler 必须提供 air_cooler 几何参数",
                details={"field": "air_cooler"},
            )
        if inp.geometry is not None:
            raise HeatCalcError(
                "air_cooler 布置不能同时提供管壳式 geometry",
                details={"field": "geometry"},
            )
        _validate_air_cooler_geometry(inp.air_cooler)
    else:
        if inp.air_cooler is not None:
            raise HeatCalcError(
                "air_cooler 几何参数仅用于 arrangement=air_cooler",
                details={"field": "air_cooler"},
            )
        if inp.geometry is not None:
            _validate_geometry(inp.geometry)
    need_thermal = inp.geometry is not None or inp.air_cooler is not None
    _validate_side(inp.hot, "hot", need_thermal)
    _validate_side(inp.cold, "cold", need_thermal)

    thi = _finite(inp.hot_inlet_c, "hot_inlet_c")
    tci = _finite(inp.cold_inlet_c, "cold_inlet_c")
    if thi <= tci:
        raise HeatCalcError("hot_inlet_c 必须大于 cold_inlet_c", details={"field": "hot_inlet_c"})
    c_hot, c_cold, c_min, c_max = _capacity_rates(inp.hot, inp.cold)
    cr = c_min / c_max
    warnings: list[str] = []

    if inp.method == "LMTD" and (inp.hot_outlet_c is None or inp.cold_outlet_c is None):
        raise HeatCalcError("LMTD 方法需要 hot_outlet_c 与 cold_outlet_c")
    if inp.method == "EPSILON_NTU":
        if inp.hot_outlet_c is not None or inp.cold_outlet_c is not None:
            raise HeatCalcError("EPSILON_NTU 方法不接受出口温度输入")
        if inp.ua_w_k is None and inp.geometry is None and inp.air_cooler is None:
            raise HeatCalcError("EPSILON_NTU 方法需要 ua_w_k 或完整 geometry")
    if inp.method == "RATING":
        if inp.geometry is None and inp.air_cooler is None:
            raise HeatCalcError("RATING 方法必须提供 geometry 或 air_cooler")
        if (inp.hot_outlet_c is None) != (inp.cold_outlet_c is None):
            raise HeatCalcError(
                "RATING 方法的 hot_outlet_c 与 cold_outlet_c 必须同时提供或同时缺省"
            )

    geom_values: dict[str, float | int | bool | None] | None = None
    if inp.geometry is not None:
        geom = _calc_geometry(inp.geometry, inp.hot, inp.cold)
        geom_values = geom.values
        if geom.tube_dp_pa < 0 or geom.shell_dp_pa < 0:
            raise HeatCalcError("压降结果为负，检查几何/物性输入")
    elif inp.air_cooler is not None:
        geom = _calc_air_cooler_geometry(inp.air_cooler, inp.hot, inp.cold)
        geom_values = geom.values
        if geom.tube_dp_pa < 0:
            raise HeatCalcError("压降结果为负，检查几何/物性输入")

    air_rows = inp.air_cooler.tube_rows if inp.air_cooler is not None else 1
    air_passes = inp.air_cooler.tube_passes if inp.air_cooler is not None else 1

    # 不同方法分支
    if inp.method == "EPSILON_NTU" or (inp.method == "RATING" and inp.hot_outlet_c is None):
        if inp.ua_w_k is not None:
            ua_available = _positive(inp.ua_w_k, "ua_w_k")
        else:
            assert geom_values is not None
            ua_available = float(geom_values["u_service_w_m2_k"]) * float(
                geom_values["area_available_m2"]
            )
        ntu = _chedl.ht_NTU_from_UA(ua_available, c_min)
        if not math.isfinite(ntu) or ntu <= 0.0:
            raise HeatCalcError("NTU 非正，检查 UA 与 Cmin")
        if inp.arrangement == "air_cooler":
            try:
                p1 = _chedl.ht_temperature_effectiveness_air_cooler(
                    c_hot / c_cold,
                    ua_available / c_hot,
                    rows=air_rows,
                    passes=air_passes,
                    coerce=False,
                )
            except (ValueError, ZeroDivisionError, OverflowError) as e:
                raise HeatCalcError(
                    f"空冷器 ε-NTU 效能计算失败：{e}", details={"field": "air_cooler"}
                ) from e
            if not math.isfinite(p1) or p1 <= 0.0:
                raise HeatCalcError("空冷器效能计算结果越界，检查 NTU/热容流率/管排数/管程数")
            q = p1 * c_hot * (thi - tci)
            eff = q / (c_min * (thi - tci))
        else:
            try:
                eff = _chedl.ht_effectiveness_from_NTU(
                    ntu,
                    cr,
                    subtype=_arrangement_subtype(inp.arrangement),
                    n_shell_tube=inp.shell_count if inp.arrangement == "shell_and_tube" else None,
                )
            except (ValueError, ZeroDivisionError, OverflowError) as e:
                raise HeatCalcError(
                    f"ε-NTU 效能计算失败：{e}", details={"field": "arrangement"}
                ) from e
            if not math.isfinite(eff) or eff <= 0.0 or eff > 1.0 + 1e-9:
                raise HeatCalcError("效能计算结果越界，检查 NTU/Cr/arrangement")
            eff = min(1.0, eff)
            q = eff * c_min * (thi - tci)
        if not math.isfinite(eff) or eff <= 0.0 or eff > 1.0 + 1e-9:
            raise HeatCalcError("效能计算结果越界，检查 NTU/Cr/arrangement")
        eff = min(1.0, eff)
        tho = thi - q / c_hot
        tco = tci + q / c_cold
        q_hot = c_hot * (thi - tho)
        q_cold = c_cold * (tco - tci)
        balance_err = 0.0
        _check_temperature_direction(thi, tho, tci, tco, inp.arrangement)
        lmtd, ft, mtd = _lmtd_ft_mtd(
            thi,
            tho,
            tci,
            tco,
            inp.arrangement,
            inp.shell_count,
            air_rows=air_rows,
            air_passes=air_passes,
        )
        if inp.ua_w_k is not None and geom_values is not None:
            warnings.append(
                "同时提供 ua_w_k 与 geometry：ε-NTU 采用显式 ua_w_k，几何仅用于传热/压降/管数校核"
            )
        ua_required: float | None = None
        area_required: float | None = None
        area_margin: float | None = None
        area_check: bool | None = None
        u_required: float | None = None
    else:
        assert inp.hot_outlet_c is not None and inp.cold_outlet_c is not None
        tho = _finite(inp.hot_outlet_c, "hot_outlet_c")
        tco = _finite(inp.cold_outlet_c, "cold_outlet_c")
        _check_temperature_direction(thi, tho, tci, tco, inp.arrangement)
        q_hot = c_hot * (thi - tho)
        q_cold = c_cold * (tco - tci)
        q = 0.5 * (q_hot + q_cold)
        if q <= 0.0:
            raise HeatCalcError("热负荷非正，检查温度与热容流率")
        balance_err = abs(q_hot - q_cold) / max(abs(q), 1e-12) * 100.0
        if balance_err > _ENERGY_BALANCE_WARN_PERCENT:
            warnings.append(
                f"热/冷侧热负荷偏差 {balance_err:.2f}% 超过 "
                f"{_ENERGY_BALANCE_WARN_PERCENT:.0f}%，请核对流量或 Cp；当前取两侧平均值"
            )
        lmtd, ft, mtd = _lmtd_ft_mtd(
            thi,
            tho,
            tci,
            tco,
            inp.arrangement,
            inp.shell_count,
            air_rows=air_rows,
            air_passes=air_passes,
        )
        ua_required = q / mtd
        eff = q / (c_min * (thi - tci))
        if eff > 1.0 + 1e-6:
            raise HeatCalcError(
                "计算效能超过 1（给定温度/热容流率组合不满足能量守恒）",
                details={"field": "temperatures"},
            )
        eff = min(1.0, max(0.0, eff))
        if eff <= 0.0:
            raise HeatCalcError("计算效能非正，检查温度输入")
        if inp.arrangement == "air_cooler":
            ntu = _chedl.ht_NTU_from_UA(ua_required, c_min)
        else:
            try:
                ntu = _chedl.ht_NTU_from_effectiveness(
                    eff,
                    cr,
                    subtype=_arrangement_subtype(inp.arrangement),
                    n_shell_tube=inp.shell_count if inp.arrangement == "shell_and_tube" else None,
                )
            except (ValueError, ZeroDivisionError, OverflowError) as e:
                raise HeatCalcError(f"NTU 反算失败：{e}", details={"field": "temperatures"}) from e
        ua_available = None
        u_required = None
        area_required = None
        area_margin = None
        area_check = None
        if geom_values is not None:
            u_service = float(geom_values["u_service_w_m2_k"])
            area_avail = float(geom_values["area_available_m2"])
            ua_available = u_service * area_avail
            u_required = ua_required / area_avail
            area_required = ua_required / u_service
            area_margin = (area_avail - area_required) / area_required * 100.0
            area_check = area_avail >= area_required
            geom_values["ua_available_w_k"] = ua_available
            geom_values["u_required_w_m2_k"] = u_required
            geom_values["area_required_m2"] = area_required
            geom_values["area_margin_percent"] = area_margin
            geom_values["area_check_passed"] = area_check
            if not area_check:
                warnings.append(
                    f"面积不足：可用 {area_avail:.3f} m² < 需求 {area_required:.3f} m²"
                    f"（余量 {area_margin:.1f}%）"
                )

    if geom_values is not None and geom_values.get("tube_count_check_passed") is False:
        warnings.append(
            f"管数超限：给定 {geom_values['tube_count']} 根 > "
            f"壳径/布管最大 {geom_values['tube_count_max']} 根"
        )
    if geom_values is None and inp.method in ("LMTD", "EPSILON_NTU", "RATING"):
        if inp.method == "EPSILON_NTU":
            warnings.append(
                "未提供几何参数：仅完成 ε-NTU 热力计算，未做传热系数/压降/面积/管数校核"
            )
        elif inp.method == "LMTD":
            warnings.append(
                "未提供几何参数：仅完成 LMTD/热负荷计算，未做传热系数/压降/面积/管数校核"
            )

    base = dict(
        method=inp.method,
        arrangement=inp.arrangement,
        hot_inlet_c=thi,
        hot_outlet_c=tho,
        cold_inlet_c=tci,
        cold_outlet_c=tco,
        duty_w=q,
        q_hot_w=q_hot,
        q_cold_w=q_cold,
        energy_balance_error_percent=balance_err,
        c_hot_w_k=c_hot,
        c_cold_w_k=c_cold,
        c_min_w_k=c_min,
        c_max_w_k=c_max,
        cr=cr,
        lmtd_k=lmtd,
        ft_correction=ft,
        mtd_k=mtd,
        effectiveness=eff,
        ntu=ntu,
        ua_required_w_k=ua_required,
        ua_available_w_k=ua_available,
        u_service_w_m2_k=None,
        u_clean_w_m2_k=None,
        u_required_w_m2_k=u_required,
        h_tube_w_m2_k=None,
        h_tube_outer_w_m2_k=None,
        h_shell_w_m2_k=None,
        wall_resistance_m2_k_w=None,
        fouling_tube_outer_m2_k_w=None,
        fouling_shell_m2_k_w=None,
        clean_resistance_m2_k_w=None,
        service_resistance_m2_k_w=None,
        area_available_m2=None,
        area_required_m2=area_required,
        area_margin_percent=area_margin,
        area_check_passed=area_check,
        tube_count=None,
        tube_count_max=None,
        tube_count_check_passed=None,
        tube_side=None,
        tube_inner_diameter_m=None,
        bundle_diameter_m=None,
        shell_clearance_m=None,
        baffle_count=None,
        tube_flow_area_m2=None,
        tube_velocity_m_s=None,
        shell_velocity_m_s=None,
        reynolds_tube=None,
        reynolds_shell=None,
        prandtl_tube=None,
        prandtl_shell=None,
        nusselt_tube=None,
        nusselt_shell=None,
        tube_friction_pressure_drop_pa=None,
        tube_minor_pressure_drop_pa=None,
        tube_pressure_drop_pa=None,
        shell_pressure_drop_pa=None,
        h_air_w_m2_k=None,
        air_side_area_m2=None,
        air_min_flow_area_m2=None,
        air_face_area_m2=None,
        air_area_increase_ratio=None,
        air_velocity_m_s=None,
        reynolds_air=None,
        prandtl_air=None,
        air_pressure_drop_pa=None,
        warnings=warnings,
        formula_ref=_FORMULA_REF,
    )
    if geom_values is not None:
        base.update(geom_values)
    # 保持 dataclass 字段稳定
    return HeatCalcResult(**base)
