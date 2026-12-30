"""Worley WS-CA-PR-001 单相管线水力计算（SI 口径）。

对齐 XLS `Final` sheet Line 1（E 列）的完整公式链：

- 密度（Gas，无用户覆盖）：ρ = P_kPa·MW / (8.3145·Z·(T+273.15))
- 管表：NPS/DN × schedule → OD/WT/ID（`tables.lookup_*_dimensions`）
- 粗糙度：`pipe_material` 查表或显式 `roughness_m`
- 质量/体积流：`Q = m/ρ`（kg/h, m³/h）
- 静压头：ΔP_static = ρ·9.81·Δz / 1000（kPa；g=9.81，用入口密度）
- Re = D·m_h / (3600·A·μ)，A = πD²/4（D 单位 mm 时同 XLS C75）
- 摩擦梯度（kPa/100 m，纯直管）：复用 `calc_pressure_drop`（L=100 dummy，
  fittings 空）取 f / Re / 流态 / confidence / dp_total_kpa_per_100m
- 当量长度：
  - `fittings_method="K"`（默认）：L_eq = ΣK·D/f（与 K 法局部阻力等价）
  - `fittings_method="EQ_LENGTH"`：查 `fittings_equivalent_length.json`
    （XLS D34:D52）；入口/出口/用户 K 按 K·D/f（XLS D60:D64）
- 摩擦压降：ΔP_f = gradient × (L_straight + L_eq) / 100（XLS E80 第一项）
- 设计裕量：仅作用于摩擦压降（XLS E78 = E77×(1+margin/100)；E80 中
  static 与自定义项不加裕量）
- 总压降：ΔP_total = ΔP_f·(1+margin/100) + ΔP_static + Σ自定义项
- 出口压力：P_out = P_in − ΔP_total；出口密度：Gas = P_out/P_in·ρ_in，
  Liquid = ρ；出口体积流 = m/ρ_out；出口流速按同一内径（无变径）
- 速度校核（仅 Gas；Liquid 返回 None 且无警告）：
  - Noise Limit = 198.5·ρ^-0.506 (m/s)
  - Sonic Velocity = √(k·8314.5/MW·(T+273.15)) (m/s)
  - Erosional Velocity = C/√ρ（C 默认 122）
  - 警告：SONIC VELOCITY EXCEEDED AT OUTLET（出口 v ≥ 声速）、
    NOISE LIKELY（入口 v > 噪声限）、EROSION LIKELY（入口 v > 冲蚀限）、
    DARCY EQN NOT VALID（ΔP_total/P_in > 10%，仅 Gas）
- 多支路联动：`calc_linked_lines` 逐条计算；第 i 条 `linked_to_previous=True`
  时入口压力 = 上一条出口压力、累计设计压降 = 上一条累计 + 本条。

覆盖范围（Worley 16.3 WS-CA-PR-001 对照）：
- 已覆盖：NPS/DN × schedule 管表、管材粗糙度表、理想气体密度、质量/体积流量、
  Re/f/流态、K 与 EQ_LENGTH 双当量长度模式、静压头、设计裕量（仅摩擦项）、
  自定义压降项、出口压力/密度/流速、噪声/声速/冲蚀速度限与 4 条警告、
  calc_linked_lines 多支路联动。
- 未覆盖：Pipe Specs 自定义 Pipe Class、异径管/扩径当量长度（XLS 表为空）、
  英制单位（XLS E8=1）、XLS Lines 2–5（空模板，无输入）。
- 算法族差异：见下节与 `calc_pressure_drop` 的差异登记。

与 PCS 既有 `calc_pressure_drop` 的差异（口径登记）：
- 层流阈值统一按 PCS `calc_pressure_drop` 的 `flow_regime`（Re<2000 层流，
  2000~4000 过渡，>4000 湍流）；XLS C76 用 2100，Line 1 Re=336.8 深在层流区，
  两口径结果无差异。
- XLS E85/E87/E94 因 `OR(C57,C58)` 空串返回 #VALUE!（无变径时本应等于入口
  ID / 入口流速 / 无警告）；本服务按 `E85=C17` 推导出口 ID 与流速，并在
  fixture `root_cause_notes` 登记。
- 变径/扩径当量长度（XLS V207:BC240 为空）与 Pipe Specs 自定义管表不在范围。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final, Literal, Sequence

from app.services.pipe._line_sizing.tables import (
    default_eq_length_key,
    k_based_length_k,
    lookup_dn_dimensions,
    lookup_equivalent_length,
    lookup_nps_dimensions,
    lookup_pipe_roughness,
)
from app.services.pipe.pressure_drop_service import (
    Fitting,
    FlowRegime3,
    PipeSegment,
    PressureDropConfidence,
    PressureDropInputError,
    calc_pressure_drop,
    get_fitting_k,
)

_XLS_G: Final[float] = 9.81
_XLS_R_GAS: Final[float] = 8.3145
_XLS_KELVIN: Final[float] = 273.15

SONIC_WARNING: Final[str] = "SONIC VELOCITY EXCEEDED AT OUTLET"
NOISE_WARNING: Final[str] = "NOISE LIKELY"
EROSION_WARNING: Final[str] = "EROSION LIKELY"
DARCY_WARNING: Final[str] = "DARCY EQN NOT VALID"

FittingsMethod = Literal["K", "EQ_LENGTH"]
LineFluidPhase = Literal["LIQUID", "GAS"]


@dataclass(frozen=True)
class LineSizingInput:
    """单相管线输入（SI / 工程常用单位，与 001 SI sheet 对齐）。

    Attributes:
        fluid_phase: "LIQUID" 或 "GAS"
        inlet_pressure_kpa: 入口压力 kPaa
        viscosity_cp: 动力粘度 cP（XLS C30）
        inlet_temperature_c: 入口温度 °C（Gas 理想密度/声速需要）
        inner_diameter_mm: 显式内径 mm（优先级最高；否则按 nominal+schedule 查表）
        nominal_size_mm: 公称直径 DN mm（XLS 以 mm 查表）
        nominal_size_in: 公称尺寸 NPS in（如 "2"、"1 1/2"）
        schedule: 壁厚系列（"STD" / "XS" / "XXS" / "SCH40"...）
        roughness_m: 显式绝对粗糙度 m
        pipe_material: 管材（code / key / 名称，查粗糙度表）
        mass_flow_kg_h: 质量流量 kg/h（与 volumetric_flow_m3_h 二选一）
        volumetric_flow_m3_h: 实际体积流量 m³/h
        density_kg_m3: 密度覆盖 kg/m³（XLS C27；Liquid 必填）
        molecular_weight: 气体分子量 kg/kmol
        compressibility: 气体压缩因子 Z
        gas_k: 气体绝热指数 Cp/Cv（声速用）
        design_margin_pct: 设计裕量 %
        straight_length_m: 直管长度 m
        elevation_change_m: 标高变化 m（XLS C70，向上为正）
        fittings: 管件列表
        fittings_method: "K" 或 "EQ_LENGTH"
        pressure_drop_items_kpa: 自定义压降项 kPa（XLS E65/E66）
        erosional_c_factor: 冲蚀常数 C（XLS C92，默认 122）
        linked_to_previous: 多支路联动时是否接上一条出口
    """

    fluid_phase: LineFluidPhase
    inlet_pressure_kpa: float
    viscosity_cp: float
    inlet_temperature_c: float | None = None
    inner_diameter_mm: float | None = None
    nominal_size_mm: float | None = None
    nominal_size_in: str | float | int | None = None
    schedule: str = "STD"
    roughness_m: float | None = None
    pipe_material: str | int | None = None
    mass_flow_kg_h: float | None = None
    volumetric_flow_m3_h: float | None = None
    density_kg_m3: float | None = None
    molecular_weight: float | None = None
    compressibility: float | None = None
    gas_k: float | None = None
    design_margin_pct: float = 0.0
    straight_length_m: float = 0.0
    elevation_change_m: float = 0.0
    fittings: tuple[Fitting, ...] = ()
    fittings_method: FittingsMethod = "K"
    pressure_drop_items_kpa: tuple[float, ...] = ()
    erosional_c_factor: float = 122.0
    linked_to_previous: bool = False


@dataclass(frozen=True)
class LineSizingResult:
    """单相管线结果（001 口径；压降单位 kPa）。"""

    inner_diameter_mm: float
    outer_diameter_mm: float | None
    wall_thickness_mm: float | None
    density_kg_m3: float
    outlet_density_kg_m3: float
    mass_flow_kg_h: float
    volumetric_flow_m3_h: float
    outlet_volumetric_flow_m3_h: float
    reynolds: float
    friction_factor: float
    flow_regime: FlowRegime3
    confidence: PressureDropConfidence
    inlet_velocity_m_s: float
    outlet_velocity_m_s: float
    pressure_drop_kpa_per_100m: float
    design_pressure_drop_kpa_per_100m: float
    straight_length_m: float
    fittings_equivalent_length_m: float
    total_equivalent_length_m: float
    friction_drop_kpa: float
    design_friction_drop_kpa: float
    static_head_dp_kpa: float
    custom_pressure_drop_kpa: float
    design_total_drop_kpa: float
    inlet_pressure_kpa: float
    outlet_pressure_kpa: float
    cumulative_design_total_drop_kpa: float
    pressure_drop_pct_of_inlet: float
    noise_velocity_limit_m_s: float | None
    sonic_velocity_m_s: float | None
    erosional_velocity_limit_m_s: float | None
    warnings: tuple[str, ...]


def _resolve_geometry(
    inp: LineSizingInput,
) -> tuple[float, float | None, float | None, float | None]:
    """返回 (ID_mm, OD_mm, WT_mm, nominal_size_mm)。"""
    nominal_dn: float | None = None
    od: float | None = None
    wt: float | None = None

    if inp.inner_diameter_mm is not None:
        d_mm = float(inp.inner_diameter_mm)
        if inp.nominal_size_in is not None:
            dims = lookup_nps_dimensions(inp.nominal_size_in, inp.schedule)
            od, wt, nominal_dn = (
                dims.outer_diameter_mm,
                dims.wall_thickness_mm,
                dims.dn_mm,
            )
        elif inp.nominal_size_mm is not None:
            nominal_dn = float(inp.nominal_size_mm)
            try:
                dims = lookup_dn_dimensions(inp.nominal_size_mm, inp.schedule)
                od, wt = dims.outer_diameter_mm, dims.wall_thickness_mm
            except PressureDropInputError:
                od = wt = None
    elif inp.nominal_size_in is not None:
        dims = lookup_nps_dimensions(inp.nominal_size_in, inp.schedule)
        d_mm, od, wt, nominal_dn = (
            dims.inner_diameter_mm,
            dims.outer_diameter_mm,
            dims.wall_thickness_mm,
            dims.dn_mm,
        )
    elif inp.nominal_size_mm is not None:
        dims = lookup_dn_dimensions(inp.nominal_size_mm, inp.schedule)
        d_mm, od, wt, nominal_dn = (
            dims.inner_diameter_mm,
            dims.outer_diameter_mm,
            dims.wall_thickness_mm,
            dims.dn_mm,
        )
    else:
        raise PressureDropInputError(
            "必须提供 inner_diameter_mm 或 nominal_size_mm / nominal_size_in"
        )

    if d_mm <= 0:
        raise PressureDropInputError(
            f"inner_diameter_mm={d_mm} 必须 > 0",
            details={"inner_diameter_mm": d_mm},
        )
    return d_mm, od, wt, nominal_dn


def _resolve_density(inp: LineSizingInput, inlet_pressure_kpa: float) -> float:
    if inp.density_kg_m3 is not None:
        rho = float(inp.density_kg_m3)
    elif inp.fluid_phase == "LIQUID":
        raise PressureDropInputError(
            "LIQUID 必须提供 density_kg_m3（XLS C27 输入密度）"
        )
    else:
        if inp.molecular_weight is None or inp.compressibility is None:
            raise PressureDropInputError(
                "GAS 无密度覆盖时必须提供 molecular_weight 与 compressibility"
            )
        if inp.inlet_temperature_c is None:
            raise PressureDropInputError(
                "GAS 无密度覆盖时必须提供 inlet_temperature_c"
            )
        if inp.molecular_weight <= 0 or inp.compressibility <= 0:
            raise PressureDropInputError(
                "molecular_weight / compressibility 必须 > 0"
            )
        rho = (
            inlet_pressure_kpa
            * inp.molecular_weight
            / _XLS_R_GAS
            / inp.compressibility
            / (inp.inlet_temperature_c + _XLS_KELVIN)
        )
    if rho <= 0:
        raise PressureDropInputError(
            f"密度={rho} 必须 > 0", details={"density_kg_m3": rho}
        )
    return rho


def _resolve_flow(inp: LineSizingInput, rho: float) -> tuple[float, float]:
    """返回 (mass_flow_kg_h, volumetric_flow_m3_h)。"""
    if inp.mass_flow_kg_h is not None and inp.volumetric_flow_m3_h is not None:
        raise PressureDropInputError(
            "mass_flow_kg_h 与 volumetric_flow_m3_h 只能给一个"
        )
    if inp.mass_flow_kg_h is not None:
        m_h = float(inp.mass_flow_kg_h)
        if m_h < 0:
            raise PressureDropInputError(f"mass_flow_kg_h={m_h} 不能为负")
        return m_h, m_h / rho
    if inp.volumetric_flow_m3_h is not None:
        q_h = float(inp.volumetric_flow_m3_h)
        if q_h < 0:
            raise PressureDropInputError(f"volumetric_flow_m3_h={q_h} 不能为负")
        return q_h * rho, q_h
    raise PressureDropInputError(
        "必须提供 mass_flow_kg_h 或 volumetric_flow_m3_h"
    )


def _fittings_eq_length(
    inp: LineSizingInput,
    *,
    d_m: float,
    f: float,
    reynolds: float,
    nominal_dn: float | None,
) -> float:
    if inp.fittings_method not in ("K", "EQ_LENGTH"):
        raise PressureDropInputError(
            f"未识别的 fittings_method={inp.fittings_method!r}"
        )
    if not inp.fittings:
        return 0.0
    total = 0.0
    for fit in inp.fittings:
        if fit.quantity < 1:
            raise PressureDropInputError(
                f"fitting {fit.type!r} quantity={fit.quantity} 必须 ≥ 1"
            )
        if f <= 0.0:
            # 零流量：局部阻力为 0，当量长度记 0（XLS 零流量时 E77=0）
            continue
        if inp.fittings_method == "K":
            if fit.K is not None:
                k_val = float(fit.K)
            else:
                k_val, _ = get_fitting_k(
                    fit.type, diameter_m=d_m, reynolds=reynolds
                )
            total += k_val * d_m / f * fit.quantity
        else:  # EQ_LENGTH
            if fit.K is not None:
                total += float(fit.K) * d_m / f * fit.quantity
            elif fit.eq_length_key is not None or nominal_dn is not None:
                key = fit.eq_length_key or default_eq_length_key(
                    fit.type, nominal_dn if nominal_dn is not None else 0.0
                )
                k_based = k_based_length_k(key)
                if k_based is not None:
                    total += k_based * d_m / f * fit.quantity
                else:
                    if nominal_dn is None:
                        raise PressureDropInputError(
                            "EQ_LENGTH 查表需要 nominal_size_mm 或 nominal_size_in"
                        )
                    total += (
                        lookup_equivalent_length(nominal_dn, key) * fit.quantity
                    )
            else:
                raise PressureDropInputError(
                    "EQ_LENGTH 模式需要 nominal_size_mm / nominal_size_in "
                    "或显式 eq_length_key / K"
                )
    return total


def _calc_line(
    inp: LineSizingInput,
    *,
    inlet_pressure_kpa: float,
    prior_cumulative_kpa: float,
    linked: bool,
) -> LineSizingResult:
    if inp.fluid_phase not in ("LIQUID", "GAS"):
        raise PressureDropInputError(
            f"fluid_phase={inp.fluid_phase!r} 未识别；支持 'LIQUID' / 'GAS'"
        )
    if inlet_pressure_kpa <= 0:
        raise PressureDropInputError(
            f"inlet_pressure_kpa={inlet_pressure_kpa} 必须 > 0"
        )
    if inp.viscosity_cp <= 0:
        raise PressureDropInputError(
            f"viscosity_cp={inp.viscosity_cp} 必须 > 0"
        )
    if inp.straight_length_m < 0:
        raise PressureDropInputError(
            f"straight_length_m={inp.straight_length_m} 不能为负"
        )
    if inp.design_margin_pct < 0:
        raise PressureDropInputError(
            f"design_margin_pct={inp.design_margin_pct} 不能为负"
        )

    d_mm, od_mm, wt_mm, nominal_dn = _resolve_geometry(inp)
    d_m = d_mm / 1000.0

    if inp.roughness_m is not None:
        roughness_m = float(inp.roughness_m)
    elif inp.pipe_material is not None:
        roughness_m = lookup_pipe_roughness(inp.pipe_material)
    else:
        raise PressureDropInputError(
            "必须提供 roughness_m 或 pipe_material"
        )
    if roughness_m < 0:
        raise PressureDropInputError(f"roughness_m={roughness_m} 不能为负")

    rho = _resolve_density(inp, inlet_pressure_kpa)
    m_h, q_h = _resolve_flow(inp, rho)
    mu_pa_s = inp.viscosity_cp * 1.0e-3
    q_m3s = q_h / 3600.0

    # 复用 P4-2-3 核心：L=100 dummy、无 fittings → dp_total_kpa_per_100m 即纯摩擦梯度
    core_seg = PipeSegment(
        L_m=100.0,
        D_m=d_m,
        roughness_m=roughness_m,
        fluid_density=rho,
        fluid_viscosity=mu_pa_s,
        flow_rate_m3s=q_m3s,
        fittings=[],
    )
    core = calc_pressure_drop(
        core_seg, P1_pa=inlet_pressure_kpa * 1000.0, fluid_phase=inp.fluid_phase
    )
    f = core.friction_factor
    reynolds = core.reynolds
    # XLS E77 的 kPa/100 m 梯度公式（常数 113.2 / 625.3 为 XLS 取整值，
    # 与精确 Darcy 换算常数 1131768 / 6254394 相差 ±0.02%，按 001 原样复现）。
    # 层流分支 E77=T77*100=113.2·μ_cP·10000·m_h/(D_mm⁴·ρ)；
    # 湍流分支 E77=T76*100=625.3·f·10000·m_h²/(D_mm⁵·ρ)。
    # 流态判据统一复用 calc_pressure_drop 的 flow_regime（Re<2000 层流），
    # 不再单独使用 XLS C76 的 2100。
    if m_h == 0.0:
        gradient = 0.0
    elif core.flow_regime == "LAMINAR":
        gradient = (
            113.2 * inp.viscosity_cp * 10000.0 * m_h / (d_mm ** 4 * rho)
        )
    else:
        gradient = (
            625.3 * f * 10000.0 * m_h ** 2 / (d_mm ** 5 * rho)
        )

    area_m2 = math.pi * d_m ** 2 / 4.0
    v_in = q_m3s / area_m2

    eq_len = _fittings_eq_length(
        inp, d_m=d_m, f=f, reynolds=reynolds, nominal_dn=nominal_dn
    )
    total_eq_len = inp.straight_length_m + eq_len

    friction_drop = gradient * total_eq_len / 100.0
    margin_factor = 1.0 + inp.design_margin_pct / 100.0
    design_gradient = gradient * margin_factor
    design_friction_drop = friction_drop * margin_factor
    static_head = rho * _XLS_G * inp.elevation_change_m / 1000.0
    custom_drop = float(sum(float(x) for x in inp.pressure_drop_items_kpa))
    design_total = design_friction_drop + static_head + custom_drop

    outlet_p = inlet_pressure_kpa - design_total
    if inp.fluid_phase == "GAS" and outlet_p <= 0:
        raise PressureDropInputError(
            f"设计总压降 {design_total:.6g} kPa 使出口压力 ≤ 0（XLS 对应 #DIV/0!）",
            details={
                "inlet_pressure_kpa": inlet_pressure_kpa,
                "design_total_drop_kpa": design_total,
            },
        )
    if inp.fluid_phase == "LIQUID":
        outlet_rho = rho
    else:
        outlet_rho = outlet_p / inlet_pressure_kpa * rho
    q_out_h = m_h / outlet_rho
    v_out = (q_out_h / 3600.0) / area_m2
    pct = design_total / inlet_pressure_kpa * 100.0

    cumulative = prior_cumulative_kpa + design_total if linked else design_total

    noise_limit: float | None = None
    sonic: float | None = None
    erosional: float | None = None
    warnings: list[str] = []
    if inp.fluid_phase == "GAS":
        noise_limit = 198.5 * rho ** -0.506
        if (
            inp.gas_k is not None
            and inp.molecular_weight is not None
            and inp.inlet_temperature_c is not None
        ):
            sonic = math.sqrt(
                inp.gas_k
                * 8314.5
                / inp.molecular_weight
                * (inp.inlet_temperature_c + _XLS_KELVIN)
            )
        erosional = inp.erosional_c_factor / math.sqrt(rho)
        if sonic is not None and v_out >= sonic:
            warnings.append(SONIC_WARNING)
        if v_in > noise_limit:
            warnings.append(NOISE_WARNING)
        if v_in > erosional:
            warnings.append(EROSION_WARNING)
        if pct > 10.0:
            warnings.append(DARCY_WARNING)

    return LineSizingResult(
        inner_diameter_mm=d_mm,
        outer_diameter_mm=od_mm,
        wall_thickness_mm=wt_mm,
        density_kg_m3=rho,
        outlet_density_kg_m3=outlet_rho,
        mass_flow_kg_h=m_h,
        volumetric_flow_m3_h=q_h,
        outlet_volumetric_flow_m3_h=q_out_h,
        reynolds=reynolds,
        friction_factor=f,
        flow_regime=core.flow_regime,
        confidence=core.confidence,
        inlet_velocity_m_s=v_in,
        outlet_velocity_m_s=v_out,
        pressure_drop_kpa_per_100m=gradient,
        design_pressure_drop_kpa_per_100m=design_gradient,
        straight_length_m=inp.straight_length_m,
        fittings_equivalent_length_m=eq_len,
        total_equivalent_length_m=total_eq_len,
        friction_drop_kpa=friction_drop,
        design_friction_drop_kpa=design_friction_drop,
        static_head_dp_kpa=static_head,
        custom_pressure_drop_kpa=custom_drop,
        design_total_drop_kpa=design_total,
        inlet_pressure_kpa=inlet_pressure_kpa,
        outlet_pressure_kpa=outlet_p,
        cumulative_design_total_drop_kpa=cumulative,
        pressure_drop_pct_of_inlet=pct,
        noise_velocity_limit_m_s=noise_limit,
        sonic_velocity_m_s=sonic,
        erosional_velocity_limit_m_s=erosional,
        warnings=tuple(warnings),
    )


def calc_line_sizing(inp: LineSizingInput) -> LineSizingResult:
    """单线水力计算（001 口径）。`linked_to_previous` 在单线调用时忽略。"""
    return _calc_line(
        inp,
        inlet_pressure_kpa=inp.inlet_pressure_kpa,
        prior_cumulative_kpa=0.0,
        linked=False,
    )


def calc_linked_lines(
    inputs: Sequence[LineSizingInput],
) -> tuple[LineSizingResult, ...]:
    """多支路联动：逐条计算，`linked_to_previous=True` 的线继承上一条出口压力。

    - 第 0 条永远用自身 `inlet_pressure_kpa`
    - 第 i>0 条：linked ⇒ 入口压力 = 上一条 `outlet_pressure_kpa`，
      累计设计压降 = 上一条 `cumulative_design_total_drop_kpa` + 本条总压降；
      非 linked ⇒ 用自身入口压力，累计 = 本条总压降（XLS H81 公式）。
    """
    results: list[LineSizingResult] = []
    prev: LineSizingResult | None = None
    for idx, inp in enumerate(inputs):
        linked = idx > 0 and inp.linked_to_previous
        if linked:
            assert prev is not None
            res = _calc_line(
                inp,
                inlet_pressure_kpa=prev.outlet_pressure_kpa,
                prior_cumulative_kpa=prev.cumulative_design_total_drop_kpa,
                linked=True,
            )
        else:
            res = _calc_line(
                inp,
                inlet_pressure_kpa=inp.inlet_pressure_kpa,
                prior_cumulative_kpa=0.0,
                linked=False,
            )
        results.append(res)
        prev = res
    return tuple(results)
