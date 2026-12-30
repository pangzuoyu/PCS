"""FLARE_SYS Pydantic 请求/响应模型。

按 Pydantic v2 + OpenAPI 一致性要求：
- 所有字段带 Field description（中文） + example
- 默认值与 API 521 §5.15.4 / §5.15.3 / §5.15.5 / §7.4.2.2 / §7.4.2.3
  保守口径一致

端点：
- Task 20：POST /api/v1/flare/header-sizing：req HeaderSizingRequest / resp HeaderSizingResponse
- Task 21：POST /api/v1/flare/kod-sizing：req KodSizingRequest / resp KodSizingResponse
- Task 22：POST /api/v1/flare/stack-design：req StackDesignRequest / resp StackDesignResponse
- Task 23：POST /api/v1/flare/tip + CRUD /api/v1/flare/results

不写 DB（header_sizing / kod_sizing / stack_design 是计算，落库由 Task 23
flare_persist 统一处理）。
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.edit_conflict import EditBaselineMixin


class HeaderSizingRequest(BaseModel):
    """FLARE_SYS header_sizing 请求。

    字段（按 API 521 §5.15.4 火炬总管 Mach 数法 + 等温可压缩管流所需输入）：

    - project_id: 项目 ID（与 Task 19 aggregate_flare_load 隔离键一致）
    - standard_profile_code: 项目标准（默认 API_521；GB/T 暂不开放）
    - relief_mass_flow_kgs: 总泄放质量流量 kg/s（>0）
    - avg_temperature_k: 管内平均温度 K（>0）
    - avg_pressure_pa: 管内平均压力 Pa（>0）
    - mw_kg_kmol: 气体分子量 kg/kmol（>0）
    - specific_heat_ratio: 比热比 k = cp/cv（>1.0）
    - target_mach: 目标 Mach 数（默认 0.5 保守，范围 [0.05, 1.0]）
    """

    project_id: uuid.UUID = Field(
        ..., description="项目 ID（来自 Task 19 aggregate_flare_load 隔离键）"
    )
    standard_profile_code: str = Field(
        "API_521", description="项目标准（API_521 / GB/T）"
    )
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy",
        description="计算模式：legacy=简化 Mach 反求直径；exact=WS-CA-PR-002 等温可压缩管流校核",
    )
    relief_mass_flow_kgs: float | None = Field(
        None, gt=0, description="总泄放质量流量 kg/s"
    )
    avg_temperature_k: float | None = Field(None, gt=0, description="管内平均温度 K")
    avg_pressure_pa: float | None = Field(None, gt=0, description="管内平均压力 Pa")
    mw_kg_kmol: float | None = Field(None, gt=0, description="气体分子量 kg/kmol")
    specific_heat_ratio: float | None = Field(
        None, gt=1.0, description="比热比 k = cp/cv"
    )
    target_mach: float = Field(
        0.5, ge=0.05, le=1.0, description="目标 Mach 数（默认 0.5 保守）"
    )
    # exact（WS-CA-PR-002）输入
    exact_pipe_inner_diameter_mm: float | None = Field(None, gt=0, description="总管内径 mm")
    exact_pipe_roughness_mm: float | None = Field(None, ge=0, description="管道绝对粗糙度 mm")
    exact_pipe_length_m: float | None = Field(None, gt=0, description="总管长度 m")
    exact_std_gas_flow_sm3_d: float | None = Field(None, gt=0, description="标况气量 Sm³/d")
    exact_pressure_kpa_abs: float | None = Field(None, gt=0, description="入口/出口绝压 kPa(abs)")
    exact_gas_temperature_c: float | None = Field(None, description="管内温度 °C")
    exact_gas_viscosity_cp: float | None = Field(None, gt=0, description="气体粘度 cP")
    exact_specific_heat_ratio: float | None = Field(None, gt=1.0, description="比热比 k")
    exact_pressure_mode: Literal["subtract_from_inlet", "add_to_outlet"] = Field(
        "subtract_from_inlet", description="已知压力是入口压（减）还是出口压（加）"
    )

    @model_validator(mode="after")
    def _check_header_mode(self) -> HeaderSizingRequest:
        if self.calculation_mode == "legacy":
            need = {
                "relief_mass_flow_kgs": self.relief_mass_flow_kgs,
                "avg_temperature_k": self.avg_temperature_k,
                "avg_pressure_pa": self.avg_pressure_pa,
                "mw_kg_kmol": self.mw_kg_kmol,
                "specific_heat_ratio": self.specific_heat_ratio,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("legacy 模式缺少字段: " + ", ".join(missing))
        else:
            need = {
                "exact_pipe_inner_diameter_mm": self.exact_pipe_inner_diameter_mm,
                "exact_pipe_roughness_mm": self.exact_pipe_roughness_mm,
                "exact_pipe_length_m": self.exact_pipe_length_m,
                "exact_std_gas_flow_sm3_d": self.exact_std_gas_flow_sm3_d,
                "exact_pressure_kpa_abs": self.exact_pressure_kpa_abs,
                "exact_gas_temperature_c": self.exact_gas_temperature_c,
                "exact_gas_viscosity_cp": self.exact_gas_viscosity_cp,
                "exact_specific_heat_ratio": self.exact_specific_heat_ratio,
                "mw_kg_kmol": self.mw_kg_kmol,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("exact 模式缺少字段: " + ", ".join(missing))
        return self


class HeaderSizingResponse(BaseModel):
    """FLARE_SYS header_sizing 响应。

    字段（按 API 521 §5.15.4 反算输出）：

    - diameter_m: 总管直径 m
    - area_m2: 总管截面积 m²
    - actual_mach: 实际 Mach 数（应等于 target_mach）
    - mass_flux_kgs_m2: 质量流速 G kg/(s·m²)
    - velocity_m_s: 气流速度 m/s
    - sound_speed_m_s: 等温声速 m/s
    - gas_density_kg_m3: 管内气体密度 kg/m³（等温理想气体）
    - formula_ref: 公式溯源标记
    - project_id: 回显请求 project_id（前端 audit）
    - standard_profile_code: 回显请求 standard_profile_code
    """

    diameter_m: float = Field(..., description="总管直径 m")
    area_m2: float = Field(..., description="总管截面积 m²")
    actual_mach: float = Field(..., description="实际 Mach 数（应等于 target_mach）")
    mass_flux_kgs_m2: float = Field(
        ..., description="质量流速 G kg/(s·m²)"
    )
    velocity_m_s: float = Field(..., description="气流速度 m/s")
    sound_speed_m_s: float = Field(..., description="等温声速 m/s")
    gas_density_kg_m3: float = Field(
        ..., description="管内气体密度 kg/m³（等温理想气体）"
    )
    formula_ref: str = Field(..., description="公式溯源标记（API_521_§5.15.4）")
    project_id: uuid.UUID = Field(..., description="回显请求 project_id")
    standard_profile_code: str = Field(..., description="回显请求 standard_profile_code")
    calculation_mode: str = Field("legacy", description="计算模式")
    exact: dict[str, Any] | None = Field(None, description="WS-CA-PR-002 精确计算结果")


# ───────────────────────────── Task 21 kod_sizing ─────────────────────────────


class KodSizingRequest(BaseModel):
    """FLARE_SYS kod_sizing 请求（KOD + Water Seal 合并调用）。

    字段（按 API 521 §5.15.3 Souders-Brown + §5.15.5 Water Seal 所需输入）：

    - project_id: 项目 ID（与 Task 19/20 隔离键一致）
    - standard_profile_code: 项目标准（默认 API_521；GB/T 暂不开放）

    KOD（Souders-Brown）：
    - vapor_mass_flow_kgs: 闪蒸气质量流量 kg/s（来自 Task 19）
    - vapor_density_kg_m3: 蒸气密度 kg/m³（工况下）
    - liquid_density_kg_m3: 液滴密度 kg/m³（必须 > vapor_density 否则无气液分离）
    - k_sb_m_s: Souders-Brown 系数 m/s（默认 0.3 保守，范围 (0, 2.0]）

    Water Seal：
    - header_pressure_pa: 总管在 water seal 处压力 Pa（来自 Task 20）
    - seal_pot_pressure_pa: seal pot 下游压力 Pa（大气压常 101325）
    - water_density_kg_m3: 水封液密度 kg/m³（默认 1000 纯水）
    - gravity_m_s2: 重力加速度 m/s²（默认 9.81）
    - safety_factor: 设计安全系数（默认 1.5；API 521 推荐 1.25–2.0）
    - surge_pressure_pa: 浪涌工况额外压力 Pa（默认 0）
    """

    project_id: uuid.UUID = Field(
        ..., description="项目 ID（与 Task 19/20 隔离键一致）"
    )
    standard_profile_code: str = Field(
        "API_521", description="项目标准（API_521 / GB/T）"
    )
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy", description="计算模式：legacy=Souders-Brown；exact=WS-CA-PR-012 KOD 尺寸"
    )
    # KOD 输入
    vapor_mass_flow_kgs: float | None = Field(
        None, gt=0, description="闪蒸气质量流量 kg/s（来自 Task 19）"
    )
    vapor_density_kg_m3: float | None = Field(
        None, gt=0, description="蒸气密度 kg/m³（工况下）"
    )
    liquid_density_kg_m3: float | None = Field(None, gt=0, description="液滴密度 kg/m³")
    k_sb_m_s: float = Field(
        0.3,
        gt=0,
        le=2.0,
        description="Souders-Brown 系数 m/s（典型 0.1–0.4，默认 0.3 保守）",
    )
    # Water Seal 输入
    header_pressure_pa: float | None = Field(
        None, gt=0, description="总管在 water seal 处压力 Pa（来自 Task 20）"
    )
    seal_pot_pressure_pa: float | None = Field(
        None, ge=0, description="seal pot 下游压力 Pa（大气压常 101325）"
    )
    # exact（WS-CA-PR-012）输入
    exact_liquid_mass_flow_kgh: float | None = Field(None, gt=0, description="液相质量流量 kg/h")
    exact_vapor_mass_flow_kgh: float | None = Field(None, gt=0, description="气相质量流量 kg/h")
    exact_vapor_viscosity_cp: float | None = Field(None, gt=0, description="气相粘度 cP")
    exact_droplet_diameter_micron: float | None = Field(None, gt=0, description="液滴直径 micron")
    exact_vessel_diameter_m: float | None = Field(None, gt=0, description="KOD 直径 m")
    exact_vessel_length_m: float | None = Field(None, gt=0, description="KOD 长度 m")
    exact_vapor_passes: int = Field(1, ge=1, description="气相通过次数")
    exact_slops_volume_m3: float = Field(0.0, ge=0, description="污油体积 m³")
    exact_liquid_holdup_min: float = Field(30.0, gt=0, description="液体停留时间 min")
    exact_drag_coefficient: float = Field(1.3, gt=0, description="液滴拖曳系数")
    exact_gravity_m_s2: float = Field(9.8, gt=0, description="重力加速度 m/s²")
    water_density_kg_m3: float = Field(
        1000.0, gt=0, description="水封液密度 kg/m³（默认 1000 纯水）"
    )
    gravity_m_s2: float = Field(
        9.81, gt=0, description="重力加速度 m/s²（默认 9.81）"
    )
    safety_factor: float = Field(
        1.5,
        ge=1.0,
        description="设计安全系数（API 521 推荐 1.25–2.0，默认 1.5）",
    )
    surge_pressure_pa: float = Field(
        0.0, ge=0, description="浪涌工况额外压力 Pa（默认 0）"
    )


    @model_validator(mode="after")
    def _check_kod_mode(self) -> KodSizingRequest:
        if self.calculation_mode == "legacy":
            need = {
                "vapor_mass_flow_kgs": self.vapor_mass_flow_kgs,
                "vapor_density_kg_m3": self.vapor_density_kg_m3,
                "liquid_density_kg_m3": self.liquid_density_kg_m3,
                "header_pressure_pa": self.header_pressure_pa,
                "seal_pot_pressure_pa": self.seal_pot_pressure_pa,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("legacy 模式缺少字段: " + ", ".join(missing))
        else:
            need = {
                "exact_liquid_mass_flow_kgh": self.exact_liquid_mass_flow_kgh,
                "exact_vapor_mass_flow_kgh": self.exact_vapor_mass_flow_kgh,
                "vapor_density_kg_m3": self.vapor_density_kg_m3,
                "liquid_density_kg_m3": self.liquid_density_kg_m3,
                "exact_vapor_viscosity_cp": self.exact_vapor_viscosity_cp,
                "exact_droplet_diameter_micron": self.exact_droplet_diameter_micron,
                "exact_vessel_diameter_m": self.exact_vessel_diameter_m,
                "exact_vessel_length_m": self.exact_vessel_length_m,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("exact 模式缺少字段: " + ", ".join(missing))
        return self


class WaterSealInfo(BaseModel):
    """Water Seal 子结果（API 521 §5.15.5）。"""

    h_seal_m: float = Field(..., description="最小液封高度 m")
    h_design_m: float = Field(..., description="设计液封高度 m（含 safety_factor）")
    delta_pressure_pa: float = Field(..., description="有效压差 Pa")
    formula_ref: str = Field(..., description="公式溯源标记（API_521_§5.15.5）")


class KodInfo(BaseModel):
    """KOD 子结果（API 521 §5.15.3 Souders-Brown）。"""

    diameter_m: float = Field(..., description="KOD 直径 m")
    area_m2: float = Field(..., description="KOD 流通截面积 m²")
    u_perm_m_s: float = Field(..., description="允许蒸气速度 m/s")
    u_actual_m_s: float = Field(
        ..., description="实际蒸气速度 m/s（数学恒等 u_perm，合规自检）"
    )
    limit_ratio: float = Field(
        ..., description="Souders-Brown 极限比 u_actual / u_perm（应 == 1.0）"
    )
    formula_ref: str = Field(..., description="公式溯源标记（API_521_§5.15.3）")


class KodSizingResponse(BaseModel):
    """FLARE_SYS kod_sizing 响应（KOD + Water Seal 综合）。

    字段：

    - kod: KOD 子结果（KodInfo；API 521 §5.15.3）
    - water_seal: Water Seal 子结果（WaterSealInfo；API 521 §5.15.5）
    - project_id: 回显请求 project_id（前端 audit）
    - standard_profile_code: 回显请求 standard_profile_code
    - formula_ref: 综合公式溯源标记 "API_521_§5.15.3+§5.15.5"
    """

    kod: KodInfo = Field(..., description="KOD 子结果")
    water_seal: WaterSealInfo = Field(..., description="Water Seal 子结果")
    project_id: uuid.UUID = Field(..., description="回显请求 project_id")
    standard_profile_code: str = Field(..., description="回显请求 standard_profile_code")
    formula_ref: str = Field(
        ..., description="公式溯源标记（API_521_§5.15.3+§5.15.5）"
    )
    calculation_mode: str = Field("legacy", description="计算模式")
    exact: dict[str, Any] | None = Field(None, description="WS-CA-PR-012 精确计算结果")


# ───────────────────────────── Task 22 stack_design ─────────────────────────────


class StackDesignRequest(BaseModel):
    """FLARE_SYS stack_design 请求（stack_height + radiation_check 合并调用）。

    字段（按 API 521 §7.4.2.2 Stack Height + §7.4.2.3 Thermal Radiation +
    BEDD 限值校验所需输入）：

    - project_id: 项目 ID（与 Task 19/20/21 隔离键一致）
    - standard_profile_code: 项目标准（默认 API_521；GB/T 暂不开放）

    Stack Height 输入（API 521 §7.4.2.2）：
    - total_heat_release_mw: 总热释放速率 MW（来自 Task 19 推导）
    - stability_class: Pasquill-Gifford 大气稳定度（A–F，默认 D 中性）
    - h_min_engineering_m: 工程最小高度 m（默认 10，范围 [5, 200]）
    - wind_speed_m_s: 设计风速 m/s（默认 5，范围 [0, 50]）

    Radiation Check 输入（API 521 §7.4.2.3 + BEDD）：
    - q_radiated_mw: 火焰辐射热释放 MW（Q_total × fraction_rad，>0）
    - receptor_distance_m: 受体距火炬底水平距离 m（property line，>0）
    - flame_height_m: 火焰长度 m（None 则自动 0.5×H_stack，ge=0）
    - tilt_angle_deg: 火焰倾斜角 度（默认 0 无风，范围 [0, 90]）
    - bedd_limit_kw_m2: BEDD 限值 kW/m²（property line 4.73 / personnel 6.31 /
      emergency 12.6，默认 4.73）
    """

    project_id: uuid.UUID = Field(
        ..., description="项目 ID（与 Task 19/20/21 隔离键一致）"
    )
    standard_profile_code: str = Field(
        "API_521", description="项目标准（API_521 / GB/T）"
    )
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy", description="计算模式：legacy=简化浮升/点源；exact=API 521 C.3 / WS-CA-PR-004"
    )
    # Stack Height 输入
    total_heat_release_mw: float | None = Field(
        None, gt=0, description="总热释放速率 MW（来自 Task 19 aggregate_flare_load）"
    )
    stability_class: str = Field(
        "D", description="Pasquill-Gifford 大气稳定度等级（A-F，默认 D 中性）"
    )
    h_min_engineering_m: float = Field(
        10.0, ge=5.0, le=200.0, description="工程最小高度 m（默认 10，范围 [5, 200]）"
    )
    wind_speed_m_s: float = Field(
        5.0, ge=0, le=50.0, description="设计风速 m/s（默认 5，范围 [0, 50]）"
    )
    # Radiation Check 输入
    q_radiated_mw: float | None = Field(
        None, gt=0, description="火焰辐射热释放 MW（Q_total × fraction_rad）"
    )
    receptor_distance_m: float | None = Field(
        None, gt=0, description="受体距火炬底水平距离 m（property line）"
    )
    flame_height_m: float | None = Field(
        None, ge=0, description="火焰长度 m（None 则自动 0.5×H_stack）"
    )
    tilt_angle_deg: float = Field(
        0.0, ge=0, le=90.0, description="火焰倾斜角 度（默认 0 无风）"
    )
    bedd_limit_kw_m2: float = Field(
        4.73,
        gt=0,
        description=(
            "BEDD 限值 kW/m²（property line 4.73 / personnel 6.31 / "
            "emergency 12.6，默认 4.73）"
        ),
    )
    # exact（API 521 C.3 / WS-CA-PR-004）输入
    exact_flow_sm3_h: float | None = Field(None, gt=0, description="泄放气量 Sm³/h")
    exact_mw_kg_kmol: float | None = Field(None, gt=0, description="气体分子量 kg/kmol")
    exact_flowing_temp_c: float | None = Field(None, description="流动温度 °C")
    exact_air_temp_c: float | None = Field(None, description="环境空气温度 °C")
    exact_lel_vol_pct: float | None = Field(None, gt=0, le=100, description="爆炸下限 %v/v")
    exact_hvn_mj_sm3: float | None = Field(None, gt=0, description="净热值 MJ/Sm³")
    exact_specific_heat_ratio: float | None = Field(None, gt=1.0, description="比热比 k")
    exact_tip_pressure_kpa_abs: float | None = Field(None, gt=0, description="火炬头压力 kPa(abs)")
    exact_wind_speed_kmh: float | None = Field(None, ge=0, description="设计风速 km/h")
    exact_mach: float | None = Field(None, gt=0, le=1, description="火炬头马赫数")
    exact_fraction_radiated: float | None = Field(None, gt=0, le=1, description="辐射分率 F")
    exact_transmissivity: float | None = Field(None, gt=0, le=1, description="大气透射率 τ")
    exact_radiation_cases: list[dict[str, Any]] | None = Field(
        None,
        description=(
            "允许辐射工况数组 "
            "[{name,max_allowable_radiation_kw_m2,solar_radiation_kw_m2,horizontal_distance_m}]"
        ),
    )

    @model_validator(mode="after")
    def _check_stack_mode(self) -> StackDesignRequest:
        if self.calculation_mode == "legacy":
            need = {
                "total_heat_release_mw": self.total_heat_release_mw,
                "q_radiated_mw": self.q_radiated_mw,
                "receptor_distance_m": self.receptor_distance_m,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("legacy 模式缺少字段: " + ", ".join(missing))
        else:
            need = {
                "exact_flow_sm3_h": self.exact_flow_sm3_h,
                "exact_mw_kg_kmol": self.exact_mw_kg_kmol,
                "exact_flowing_temp_c": self.exact_flowing_temp_c,
                "exact_air_temp_c": self.exact_air_temp_c,
                "exact_lel_vol_pct": self.exact_lel_vol_pct,
                "exact_hvn_mj_sm3": self.exact_hvn_mj_sm3,
                "exact_specific_heat_ratio": self.exact_specific_heat_ratio,
                "exact_tip_pressure_kpa_abs": self.exact_tip_pressure_kpa_abs,
                "exact_wind_speed_kmh": self.exact_wind_speed_kmh,
                "exact_mach": self.exact_mach,
                "exact_fraction_radiated": self.exact_fraction_radiated,
                "exact_transmissivity": self.exact_transmissivity,
                "exact_radiation_cases": self.exact_radiation_cases,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("exact 模式缺少字段: " + ", ".join(missing))
        return self


class StackHeightInfo(BaseModel):
    """Stack Height 子结果（API 521 §7.4.2.2）。"""

    h_stack_m: float = Field(..., description="推荐火炬高度 m（max(h_min, h_eff)）")
    h_effective_m: float = Field(..., description="有效高度 m（含 dispersion_factor）")
    buoyancy_rise_m: float = Field(
        ..., description="浮升抬升 ΔH_buoy m（1.5 × √Q_total）"
    )
    dispersion_factor: float = Field(
        ..., description="Pasquill-Gifford 修正因子（依 stability_class）"
    )
    formula_ref: str = Field(..., description="公式溯源标记（API_521_§7.4.2.2）")


class RadiationCheckInfo(BaseModel):
    """Radiation Check 子结果（API 521 §7.4.2.3 + BEDD）。"""

    q_at_receptor_w_m2: float = Field(..., description="受体处辐射强度 W/m²")
    q_at_receptor_kw_m2: float = Field(..., description="受体处辐射强度 kW/m²（常用）")
    bedd_compliant: bool = Field(
        ..., description="是否满足 BEDD 限值（True = q ≤ bedd_limit）"
    )
    bedd_limit_kw_m2: float = Field(..., description="BEDD 限值 kW/m²（输入阈值）")
    flame_center_height_m: float = Field(..., description="火焰中心高度 m")
    slant_distance_m: float = Field(..., description="受体处斜距 R m")
    formula_ref: str = Field(
        ..., description="公式溯源标记（API_521_§7.4.2.3+BEDD）"
    )


class StackDesignResponse(BaseModel):
    """FLARE_SYS stack_design 响应（stack_height + radiation_check 综合）。

    字段：
    - stack_height: Stack Height 子结果（StackHeightInfo；API 521 §7.4.2.2）
    - radiation: Radiation Check 子结果（RadiationCheckInfo；API 521 §7.4.2.3 + BEDD）
    - project_id: 回显请求 project_id（前端 audit）
    - standard_profile_code: 回显请求 standard_profile_code
    - formula_ref: 综合公式溯源标记 "API_521_§7.4.2.2+§7.4.2.3"
    """

    stack_height: StackHeightInfo = Field(..., description="Stack Height 子结果")
    radiation: RadiationCheckInfo = Field(..., description="Radiation Check 子结果")
    project_id: uuid.UUID = Field(..., description="回显请求 project_id")
    standard_profile_code: str = Field(..., description="回显请求 standard_profile_code")
    formula_ref: str = Field(
        ..., description="公式溯源标记（API_521_§7.4.2.2+§7.4.2.3）"
    )
    calculation_mode: str = Field("legacy", description="计算模式")
    exact: dict[str, Any] | None = Field(None, description="API 521 C.3 / WS-CA-PR-004 精确结果")


__all__ = [
    "HeaderSizingRequest",
    "HeaderSizingResponse",
    "KodSizingRequest",
    "KodSizingResponse",
    "KodInfo",
    "WaterSealInfo",
    "StackDesignRequest",
    "StackDesignResponse",
    "StackHeightInfo",
    "RadiationCheckInfo",
    # Task 23 — flare_tip + flare_persist
    "FlareTipRequest",
    "FlareTipResponse",
    "FlareResultCreateRequest",
    "FlareResultUpdateRequest",
    "FlareResultResponse",
    "FlareResultListResponse",
]

# ───────────────────────────── Task 23 flare_tip ──────────────────────────────


class FlareTipRequest(BaseModel):
    """FLARE_SYS flare_tip 请求（API 521 §5.15.6）。

    字段（按 API 521 §5.15.6 火炬尖端 tip 速度计算输入）：

    - project_id: 项目 ID（与 Task 19/20/21/22 隔离键一致）
    - standard_profile_code: 项目标准（默认 API_521）
    - header_diameter_m: 火炬总管直径 m（>0；来自 Task 20 header_sizing）
    - mw_kg_kmol: 气体分子量 kg/kmol（>0）
    - tip_temperature_k: 尖端温度 K（>0，工况下）
    - tip_pressure_pa: 尖端压力 Pa（>0，火炬入口压力）
    - specific_heat_ratio: 比热比 k = cp/cv（>1.0）
    - target_mach: 目标 Mach 数（默认 0.2 尖端亚音速，范围 [0.05, 1.0]）
    """

    project_id: uuid.UUID = Field(
        ..., description="项目 ID（与 Task 19/20/21/22 隔离键一致）"
    )
    standard_profile_code: str = Field(
        "API_521", description="项目标准（API_521 / GB/T）"
    )
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy", description="计算模式：legacy=等温声速；exact=WS-CA-PR-004 火炬头喷气"
    )
    header_diameter_m: float | None = Field(
        None, gt=0, description="火炬总管直径 m（来自 Task 20 header_sizing）"
    )
    mw_kg_kmol: float | None = Field(None, gt=0, description="气体分子量 kg/kmol")
    tip_temperature_k: float | None = Field(None, gt=0, description="尖端温度 K（工况下）")
    tip_pressure_pa: float | None = Field(
        None, gt=0, description="尖端压力 Pa（火炬入口压力）"
    )
    specific_heat_ratio: float | None = Field(
        None, gt=1.0, description="比热比 k = cp/cv"
    )
    target_mach: float = Field(
        0.2,
        ge=0.05,
        le=1.0,
        description="目标 Mach 数（尖端亚音速默认 0.2，范围 [0.05, 1.0]）",
    )
    # exact（WS-CA-PR-004）输入
    exact_flow_sm3_h: float | None = Field(None, gt=0, description="泄放气量 Sm³/h")
    exact_flowing_temp_c: float | None = Field(None, description="流动温度 °C")
    exact_air_temp_c: float | None = Field(None, description="空气温度 °C")
    exact_lel_vol_pct: float | None = Field(None, gt=0, le=100, description="爆炸下限 %v/v")
    exact_wind_speed_kmh: float | None = Field(None, ge=0, description="风速 km/h")
    exact_mach: float | None = Field(None, gt=0, le=1, description="火炬头马赫数")
    exact_tip_pressure_kpa_abs: float | None = Field(None, gt=0, description="火炬头压力 kPa(abs)")
    exact_specific_heat_ratio: float | None = Field(None, gt=1.0, description="比热比 k")

    @model_validator(mode="after")
    def _check_tip_mode(self) -> FlareTipRequest:
        if self.calculation_mode == "legacy":
            need = {
                "header_diameter_m": self.header_diameter_m,
                "mw_kg_kmol": self.mw_kg_kmol,
                "tip_temperature_k": self.tip_temperature_k,
                "tip_pressure_pa": self.tip_pressure_pa,
                "specific_heat_ratio": self.specific_heat_ratio,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("legacy 模式缺少字段: " + ", ".join(missing))
        else:
            need = {
                "exact_flow_sm3_h": self.exact_flow_sm3_h,
                "mw_kg_kmol": self.mw_kg_kmol,
                "exact_flowing_temp_c": self.exact_flowing_temp_c,
                "exact_air_temp_c": self.exact_air_temp_c,
                "exact_lel_vol_pct": self.exact_lel_vol_pct,
                "exact_wind_speed_kmh": self.exact_wind_speed_kmh,
                "exact_mach": self.exact_mach,
                "exact_tip_pressure_kpa_abs": self.exact_tip_pressure_kpa_abs,
                "exact_specific_heat_ratio": self.exact_specific_heat_ratio,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("exact 模式缺少字段: " + ", ".join(missing))
        return self


class FlareTipResponse(BaseModel):
    """FLARE_SYS flare_tip 响应（API 521 §5.15.6）。

    字段（按 API 521 §5.15.6 输出）：
    - tip_diameter_m: 尖端直径 m（与 header 同径；单点 tip 假设）
    - tip_area_m2: 尖端流通面积 m²
    - tip_velocity_m_s: 尖端目标速度 m/s（= M_target × a）
    - actual_mach: 实际 Mach 数（恒等于 target_mach）
    - sound_speed_m_s: 等温声速 m/s
    - gas_density_kg_m3: 管内气体密度 kg/m³
    - mass_flux_kgs_m2: 质量流速 G kg/(s·m²)
    - formula_ref: 公式溯源标记 "API_521_§5.15.6"
    - project_id: 回显请求 project_id（前端 audit）
    - standard_profile_code: 回显请求 standard_profile_code
    """

    tip_diameter_m: float = Field(..., description="尖端直径 m")
    tip_area_m2: float = Field(..., description="尖端流通面积 m²")
    tip_velocity_m_s: float = Field(..., description="尖端目标速度 m/s")
    actual_mach: float = Field(
        ..., description="实际 Mach 数（恒等于 target_mach）"
    )
    sound_speed_m_s: float = Field(..., description="等温声速 m/s")
    gas_density_kg_m3: float = Field(..., description="管内气体密度 kg/m³")
    mass_flux_kgs_m2: float = Field(..., description="质量流速 G kg/(s·m²)")
    formula_ref: str = Field(
        ..., description="公式溯源标记（API_521_§5.15.6）"
    )
    project_id: uuid.UUID = Field(..., description="回显请求 project_id")
    standard_profile_code: str = Field(
        ..., description="回显请求 standard_profile_code"
    )
    calculation_mode: str = Field("legacy", description="计算模式")
    exact: dict[str, Any] | None = Field(None, description="WS-CA-PR-004 火炬头精确结果")


# ───────────────────────────── Task 23 flare_persist ───────────────────────────


class FlareResultCreateRequest(BaseModel):
    """FlareSystemResult 创建请求（POST /flare/results）。

    字段按 FlareSystemResult ORM 列名（Task 18，P6-2 实施）平铺 —— save_flare_result
    service 直接 ``**payload`` 喂给 ORM，字段名必须与列名严格一致：

    - project_id: 项目 ID（RecordMixin FK → projects.project_id）
    - workspace_id: 工作区 ID（业务隔离）
    - tag_number: 位号（TaggedRecordMixin NOT NULL；项目内唯一）
    - standard_profile_code: 项目标准（默认 "API_521"；C-07 String(16) 锁定）
    - calc_type: 计算类型（RELIEF_SUMMARY/HEADER_SIZING/KOD_SIZING/STACK_HEIGHT/
      RADIATION/FLARE_TIP/DISPERSION/NOISE；String(32) NOT NULL）
    - sign_status: 签审状态（默认 DRAFT）

    18 业务字段（FlareSystemResult __table__ 排除 PK + mixin 字段）：
    - total_relief_load_kg_h: 总泄放质量流量 kg/h
    - header_diameter_mm: 总管直径 mm（来自 Task 20）
    - header_mach: 总管实际 Mach 数（应等于 target_mach）
    - header_pressure_drop_kpa: 总管压降 kPa
    - kod_diameter_mm: KOD 直径 mm（来自 Task 21）
    - water_seal_height_mm: 水封高度 mm（来自 Task 21）
    - stack_height_m: 火炬高度 m（来自 Task 22）
    - stack_diameter_m: 火炬直径 m
    - radiation_at_grade_kw_m2: 地面辐射 kW/m²（来自 Task 22）
    - radiation_limit_kw_m2: BEDD 限值 kW/m²（来自 Task 22）
    - pass_: 辐射校验 PASS/FAIL（SPEC §3.2.3）
    - flare_tip_diameter_mm: 尖端直径 mm（来自 tip 计算）
    - steam_for_smokeless_kg_h: 无烟蒸汽消耗 kg/h
    - radiation_check_json: 辐射校验完整产物（PCS-DICT-005 §3.1）
    - input_json: 入参（业务子结构）
    - output_json: 出参（业务子结构）
    """

    # 溯源 + 隔离（mixin 必填）
    project_id: uuid.UUID = Field(..., description="项目 ID（FK → projects）")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID（业务隔离）")
    tag_number: str = Field(
        ..., min_length=1, max_length=50, description="位号（TaggedRecordMixin NOT NULL）"
    )
    standard_profile_code: str = Field(
        "API_521", description="项目标准（默认 API_521）"
    )
    calc_type: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description=(
            "计算类型（RELIEF_SUMMARY/HEADER_SIZING/KOD_SIZING/STACK_HEIGHT/"
            "RADIATION/FLARE_TIP/DISPERSION/NOISE）"
        ),
    )
    sign_status: str = Field(
        "DRAFT",
        description=(
            "签审状态（DRAFT / IN_APPROVAL / CHECKED / CHECK_REJECTED / "
            "STALE / CHANGE_PENDING / CHANGED / REVERSAL_PENDING / OBSOLETE）"
        ),
    )

    # 18 业务字段（按 ORM 列名平铺；service layer **payload 喂给 ORM）
    total_relief_load_kg_h: float | None = Field(
        None, description="总泄放质量流量 kg/h"
    )
    header_diameter_mm: float | None = Field(None, description="总管直径 mm")
    header_mach: float | None = Field(None, description="总管 Mach 数")
    header_pressure_drop_kpa: float | None = Field(None, description="总管压降 kPa")
    kod_diameter_mm: float | None = Field(None, description="KOD 直径 mm")
    water_seal_height_mm: float | None = Field(None, description="水封高度 mm")
    stack_height_m: float | None = Field(None, description="火炬高度 m")
    stack_diameter_m: float | None = Field(None, description="火炬直径 m")
    radiation_at_grade_kw_m2: float | None = Field(
        None, description="地面辐射 kW/m²"
    )
    radiation_limit_kw_m2: float | None = Field(
        None, description="BEDD 限值 kW/m²"
    )
    pass_: bool | None = Field(
        None,
        alias="pass",
        description="辐射校验 PASS/FAIL（SPEC §3.2.3）",
    )
    flare_tip_diameter_mm: float | None = Field(
        None, description="尖端直径 mm（来自 tip 计算）"
    )
    steam_for_smokeless_kg_h: float | None = Field(
        None, description="无烟蒸汽消耗 kg/h"
    )
    radiation_check_json: dict | None = Field(
        None, description="辐射校验完整产物（PCS-DICT-005 §3.1）"
    )
    input_json: dict | None = Field(None, description="入参（业务子结构）")
    output_json: dict | None = Field(None, description="出参（业务子结构）")

    model_config = ConfigDict(populate_by_name=True)


class FlareResultUpdateRequest(EditBaselineMixin):
    """FlareSystemResult 更新请求（PATCH /flare/results/{id}）。

    字段子集（PATCH 仅允许业务字段；不可改 sign_status / tag_number / 溯源等）
    """

    calc_type: str | None = Field(None, max_length=32, description="计算类型")
    total_relief_load_kg_h: float | None = Field(
        None, description="总泄放质量流量 kg/h"
    )
    header_diameter_mm: float | None = Field(None, description="总管直径 mm")
    header_mach: float | None = Field(None, description="总管 Mach 数")
    header_pressure_drop_kpa: float | None = Field(
        None, description="总管压降 kPa"
    )
    kod_diameter_mm: float | None = Field(None, description="KOD 直径 mm")
    water_seal_height_mm: float | None = Field(None, description="水封高度 mm")
    stack_height_m: float | None = Field(None, description="火炬高度 m")
    stack_diameter_m: float | None = Field(None, description="火炬直径 m")
    radiation_at_grade_kw_m2: float | None = Field(
        None, description="地面辐射 kW/m²"
    )
    radiation_limit_kw_m2: float | None = Field(
        None, description="BEDD 限值 kW/m²"
    )
    pass_: bool | None = Field(
        None, alias="pass", description="辐射校验 PASS/FAIL"
    )
    flare_tip_diameter_mm: float | None = Field(None, description="尖端直径 mm")
    steam_for_smokeless_kg_h: float | None = Field(
        None, description="无烟蒸汽消耗 kg/h"
    )
    radiation_check_json: dict | None = Field(
        None, description="辐射校验完整产物"
    )
    input_json: dict | None = Field(None, description="入参")
    output_json: dict | None = Field(None, description="出参")

    model_config = ConfigDict(populate_by_name=True)


class FlareResultResponse(BaseModel):
    """FlareSystemResult 单条响应（GET /flare/results/{id} 与 POST 201 body）。

    字段：溯源（id / project_id / workspace_id / tag_number / standard_profile_code
    / calc_type / sign_status / record_hash）+ 18 业务字段 + 时间戳。

    字段映射（ORM → schema）：
    - ORM flare_id → schema id（PK 重命名；前端统一用 id）
    - ORM pass → schema pass_（保留 ORM 别名）
    """

    model_config = ConfigDict(
        from_attributes=True, populate_by_name=True, serialize_by_alias=True
    )

    id: uuid.UUID = Field(..., description="flare_system_results.flare_id（PK）")
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str = Field(..., description="位号")
    standard_profile_code: str = Field(..., description="项目标准")
    calc_type: str = Field(..., description="计算类型")
    sign_status: str = Field(..., description="签审状态 9 态")
    record_hash: str | None = Field(
        None, description="record_hash（ADR-0028 §决策 4 reflection；16 hex）"
    )
    # 18 业务字段
    total_relief_load_kg_h: float | None = Field(None, description="kg/h")
    header_diameter_mm: float | None = Field(None, description="总管直径 mm")
    header_mach: float | None = Field(None, description="总管 Mach 数")
    header_pressure_drop_kpa: float | None = Field(None, description="总管压降 kPa")
    kod_diameter_mm: float | None = Field(None, description="KOD 直径 mm")
    water_seal_height_mm: float | None = Field(None, description="水封高度 mm")
    stack_height_m: float | None = Field(None, description="火炬高度 m")
    stack_diameter_m: float | None = Field(None, description="火炬直径 m")
    radiation_at_grade_kw_m2: float | None = Field(
        None, description="地面辐射 kW/m²"
    )
    radiation_limit_kw_m2: float | None = Field(None, description="BEDD kW/m²")
    pass_: bool | None = Field(
        None,
        validation_alias="pass",
        serialization_alias="pass",
        description="辐射校验 PASS/FAIL",
    )
    flare_tip_diameter_mm: float | None = Field(None, description="尖端直径 mm")
    steam_for_smokeless_kg_h: float | None = Field(
        None, description="无烟蒸汽消耗 kg/h"
    )
    radiation_check_json: dict | None = Field(
        None, description="辐射校验完整产物"
    )
    input_json: dict | None = Field(None, description="入参")
    output_json: dict | None = Field(None, description="出参")

    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime | None = Field(None, description="更新时间")

    @model_validator(mode="before")
    @classmethod
    def _from_orm_rename(cls, data: Any) -> Any:
        """ORM → schema 字段映射：ORM flare_id → schema id。

        支持 dict 输入（来自 model_validate(record, from_attributes=True) 透传
        的 ORM 属性访问）；attr 输入（record.xxx）也走同样的 getattr。
        """
        if data is None:
            return data
        # from_attributes=True 时，data 可能是 ORM 对象或 dict
        flare_id = getattr(data, "flare_id", None)
        if flare_id is not None and not isinstance(data, dict):
            # ORM 对象：直接 setattr 等价于属性赋值（常量字符串 by ruff B010）
            try:
                data.id = flare_id  # noqa: B010
            except AttributeError:
                # 不可 set（如 MagicMock 已被 frozen）→ 转 dict 处理
                if hasattr(data, "__dict__"):
                    d = dict(data.__dict__)
                    d["id"] = flare_id
                    return d
        return data


class FlareResultListResponse(BaseModel):
    """FlareSystemResult 列表响应（GET /flare/results）。

    字段：
    - items: FlareResultResponse 列表
    - total: 命中条数（受 sign_status_filter 影响；OBSOLETE 等门禁态被过滤）
    - limit / offset: 分页参数回显
    """

    items: list[FlareResultResponse] = Field(
        ..., description="FlareSystemResult 列表"
    )
    total: int = Field(..., description="命中条数（默认 DRAFT/CHECKED filter）")
    limit: int = Field(..., description="分页上限")
    offset: int = Field(..., description="分页偏移")

class FlareAutoFillRequest(BaseModel):
    """GET/POST 火炬输入自动取值请求。"""

    project_id: uuid.UUID = Field(..., description="项目 ID")
    stream_id: uuid.UUID | None = Field(None, description="来源物流 ID（可选）")
    standard_profile_code: str = Field("API_521", description="标准配置")


class FlareAutoFillField(BaseModel):
    key: str = Field(..., description="字段键（前端/计算请求映射键）")
    value: Any = Field(..., description="建议值")
    source: str = Field(..., description="来源：BEDD / STREAM / HEATING_VALUE / SAFETY_DB / RELIEF")
    source_path: str = Field(..., description="来源字段路径")
    label: str = Field(..., description="中文标签")
    unit: str | None = Field(None, description="单位")
    overridable: bool = Field(True, description="是否允许手工覆盖")


class FlareAutoFillResponse(BaseModel):
    fields: dict[str, FlareAutoFillField] = Field(default_factory=dict, description="自动取值字段")
    stream: dict[str, Any] | None = Field(None, description="采用的物流摘要")
    warnings: list[str] = Field(default_factory=list, description="取值告警")
    project_id: uuid.UUID = Field(..., description="项目 ID")


__all__.extend([
    "FlareAutoFillRequest",
    "FlareAutoFillField",
    "FlareAutoFillResponse",
])


# ───────────────────────────── 扩散 / 噪声 ────────────────────────────────────

StabilityLiteral = Literal["A", "B", "C", "D", "E", "F"]


class DispersionRequest(BaseModel):
    """POST /flare/dispersion 请求（legacy 高斯扩散 / exact WS-CA-PR-026）。"""

    project_id: uuid.UUID = Field(..., description="项目 ID")
    standard_profile_code: str = Field("API_521", description="项目标准")
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy", description="legacy=API 521 点源高斯; exact=WS-CA-PR-026"
    )
    # legacy
    gas_release_rate_kg_s: float | None = Field(None, gt=0, description="气体释放速率 kg/s")
    molecular_weight_kg_kmol: float | None = Field(None, gt=0, description="分子量 kg/kmol")
    release_height_m: float | None = Field(None, ge=0, description="释放高度 m")
    wind_speed_m_s: float | None = Field(None, gt=0, description="风速 m/s")
    pasquill_stability_class: StabilityLiteral | None = Field(None, description="稳定度 A-F")
    ambient_temperature_k: float | None = Field(None, gt=0, description="环境温度 K")
    downwind_distance_m: float | None = Field(None, gt=0, description="下风向距离 m")
    # exact（WS-CA-PR-026）
    exact_atmospheric_pressure_mbar: float | None = Field(None, gt=0, description="大气压 mbar")
    exact_ambient_temperature_c: float | None = Field(None, description="环境温度 °C")
    exact_stack_temperature_c: float | None = Field(None, description="烟气温度 °C")
    exact_emission_rate_kg_s: float | None = Field(None, gt=0, description="排放速率 kg/s")
    exact_stack_diameter_m: float | None = Field(None, gt=0, description="烟囱直径 m")
    exact_wind_speed_m_s: float | None = Field(None, gt=0, description="风速 m/s")
    exact_stack_height_m: float | None = Field(None, ge=0, description="烟囱高度 m")
    exact_stability_class: StabilityLiteral = Field("D", description="稳定度 A-F")
    exact_downwind_distance_m: float | None = Field(None, gt=0, description="下风向距离 m")
    exact_crosswind_distance_m: float = Field(0.0, description="横风向距离 m")
    exact_vertical_distance_m: float = Field(0.0, description="垂直距离 m")

    @model_validator(mode="after")
    def _check_dispersion_mode(self) -> DispersionRequest:
        if self.calculation_mode == "legacy":
            need = {
                "gas_release_rate_kg_s": self.gas_release_rate_kg_s,
                "molecular_weight_kg_kmol": self.molecular_weight_kg_kmol,
                "release_height_m": self.release_height_m,
                "wind_speed_m_s": self.wind_speed_m_s,
                "pasquill_stability_class": self.pasquill_stability_class,
                "ambient_temperature_k": self.ambient_temperature_k,
                "downwind_distance_m": self.downwind_distance_m,
            }
        else:
            need = {
                "exact_atmospheric_pressure_mbar": self.exact_atmospheric_pressure_mbar,
                "exact_ambient_temperature_c": self.exact_ambient_temperature_c,
                "exact_stack_temperature_c": self.exact_stack_temperature_c,
                "molecular_weight_kg_kmol": self.molecular_weight_kg_kmol,
                "exact_emission_rate_kg_s": self.exact_emission_rate_kg_s,
                "exact_stack_diameter_m": self.exact_stack_diameter_m,
                "exact_wind_speed_m_s": self.exact_wind_speed_m_s,
                "exact_stack_height_m": self.exact_stack_height_m,
                "exact_downwind_distance_m": self.exact_downwind_distance_m,
            }
        missing = [k for k, v in need.items() if v is None]
        if missing:
            raise ValueError(f"{self.calculation_mode} 模式缺少字段: " + ", ".join(missing))
        return self


class DispersionResponse(BaseModel):
    """POST /flare/dispersion 响应（legacy 字段与 exact 载荷二选一）。"""

    project_id: uuid.UUID = Field(..., description="回显项目 ID")
    standard_profile_code: str = Field(..., description="回显标准")
    calculation_mode: str = Field("legacy", description="计算模式")
    formula_ref: str = Field(..., description="公式溯源标记")
    formula_refs: dict[str, str] | None = Field(None, description="legacy 分项公式溯源")
    centerline_conc_mol_m3: float | None = Field(None, description="中心线浓度 mol/m³")
    sigma_y_m: float | None = Field(None, description="σy m")
    sigma_z_m: float | None = Field(None, description="σz m")
    heat_intensity_kw_m2: float | None = Field(None, description="参考点热强度 kW/m²")
    r_injury_m: float | None = Field(None, description="致伤半径 m")
    r_lethality_m: float | None = Field(None, description="致死半径 m")
    pasquill_stability_used: str | None = Field(None, description="采用稳定度")
    exact: dict[str, Any] | None = Field(None, description="WS-CA-PR-026 精确结果")


class NoiseRequest(BaseModel):
    """POST /flare/noise 请求（legacy API 521 §6.4 / exact WS-CA-PR-033）。"""

    project_id: uuid.UUID = Field(..., description="项目 ID")
    standard_profile_code: str = Field("API_521", description="项目标准")
    calculation_mode: Literal["legacy", "exact"] = Field(
        "legacy", description="legacy=API 521 点源; exact=WS-CA-PR-033 声谱"
    )
    # legacy
    flame_power_kw: float | None = Field(None, gt=0, description="火焰功率 kW")
    receiver_distance_m: float | None = Field(None, gt=0, description="接收距离 m")
    frequency_hz: float = Field(500.0, gt=0, description="频率 Hz")
    atmospheric_absorption_db_per_km: float | None = Field(
        None, ge=0, description="大气吸收 dB/km（空=默认）"
    )
    directivity_factor_db: float = Field(3.0, description="指向性修正 dB")
    event_duration_min: float = Field(1.0, gt=0, description="事件持续时间 min")
    n_events_per_24h: int = Field(1, ge=1, description="24h 事件次数")
    # exact（WS-CA-PR-033）
    exact_flare_height_ft: float | None = Field(None, ge=0, description="火炬高度 ft")
    exact_receiver_distance_ft: float | None = Field(None, ge=0, description="接收点距离 ft")
    exact_flare_gas_flow_mmscfd: float | None = Field(None, description="火炬气流量 MMscfd")
    exact_lhv_btu_scf: float | None = Field(None, description="低位热值 Btu/scf")
    exact_flare_gas_mass_lbm_h: float | None = Field(None, description="火炬气质量流量 lbm/h")
    exact_lhv_btu_lbm: float | None = Field(None, description="低位热值 Btu/lbm")
    exact_thermoacoustic_efficiency: float = Field(1e-6, gt=0, description="热声效率")
    exact_low_freq_falloff_db_oct: float = Field(8.5, description="低频衰减 dB/oct")
    exact_high_freq_falloff_db_oct: float = Field(2.8, description="高频衰减 dB/oct")

    @model_validator(mode="after")
    def _check_noise_mode(self) -> NoiseRequest:
        if self.calculation_mode == "legacy":
            need = {
                "flame_power_kw": self.flame_power_kw,
                "receiver_distance_m": self.receiver_distance_m,
            }
            missing = [k for k, v in need.items() if v is None]
            if missing:
                raise ValueError("legacy 模式缺少字段: " + ", ".join(missing))
        else:
            need = {
                "exact_flare_height_ft": self.exact_flare_height_ft,
                "exact_receiver_distance_ft": self.exact_receiver_distance_ft,
            }
            missing = [k for k, v in need.items() if v is None]
            vol_ok = (
                self.exact_flare_gas_flow_mmscfd is not None
                and self.exact_lhv_btu_scf is not None
            )
            mass_ok = (
                self.exact_flare_gas_mass_lbm_h is not None
                and self.exact_lhv_btu_lbm is not None
            )
            if not vol_ok and not mass_ok:
                missing.append(
                    "(exact_flare_gas_flow_mmscfd+exact_lhv_btu_scf) 或 "
                    "(exact_flare_gas_mass_lbm_h+exact_lhv_btu_lbm)"
                )
            if missing:
                raise ValueError("exact 模式缺少字段: " + ", ".join(missing))
        return self


class NoiseResponse(BaseModel):
    """POST /flare/noise 响应。"""

    project_id: uuid.UUID = Field(..., description="回显项目 ID")
    standard_profile_code: str = Field(..., description="回显标准")
    calculation_mode: str = Field("legacy", description="计算模式")
    formula_ref: str = Field(..., description="公式溯源标记")
    formula_refs: dict[str, str] | None = Field(None, description="legacy 分项公式溯源")
    sound_pressure_level_dbA: float = Field(..., description="A 声级 dB(A)")
    leq_24h_dbA: float | None = Field(None, description="24h 等效声级 dB(A)")
    flame_power_kw_used: float | None = Field(None, description="采用火焰功率 kW")
    directivity_factor_db_used: float | None = Field(None, description="采用指向性 dB")
    exact: dict[str, Any] | None = Field(None, description="WS-CA-PR-033 精确结果")


__all__.extend([
    "DispersionRequest",
    "DispersionResponse",
    "NoiseRequest",
    "NoiseResponse",
])
