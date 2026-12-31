"""换热器工艺计算请求/响应模型（POST /api/v1/heat/calculate）。"""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

_REQUEST_CFG = ConfigDict(extra="forbid", protected_namespaces=(), allow_inf_nan=False)
_RESPONSE_CFG = ConfigDict(from_attributes=True, populate_by_name=True, extra="ignore")

HeatCalcMethod = Literal["LMTD", "EPSILON_NTU", "RATING"]
HeatArrangement = Literal["counterflow", "parallel", "shell_and_tube", "air_cooler"]
HeatTubeSide = Literal["hot", "cold"]
HeatLayoutAngle = Literal[30, 45, 60, 90]
HeatAirSideCorrelation = Literal[
    "esdu_high_fin", "esdu_low_fin", "briggs_young", "ganguli_vdi"
]


class HeatSideSchema(BaseModel):
    """单侧物流参数；geometry 存在时必须同时提供 rho/mu/k。"""

    model_config = _REQUEST_CFG

    mass_flow_kg_s: float = Field(..., gt=0, description="质量流量 kg/s")
    cp_j_kg_k: float = Field(..., gt=0, description="比热容 J/(kg·K)")
    rho_kg_m3: float | None = Field(None, gt=0, description="密度 kg/m³（传热/压降必需）")
    mu_pa_s: float | None = Field(None, gt=0, description="动力粘度 Pa·s（传热/压降必需）")
    k_w_m_k: float | None = Field(None, gt=0, description="导热系数 W/(m·K)（传热/压降必需）")
    fouling_m2_k_w: float = Field(
        0.0, ge=0, description="污垢热阻 m²·K/W（管程按内表面基准，壳程按外表面基准）"
    )


class HeatGeometrySchema(BaseModel):
    """管壳式换热器几何参数（SI 单位）。"""

    model_config = _REQUEST_CFG

    tube_od_m: float = Field(..., gt=0, description="换热管外径 m")
    tube_thickness_m: float = Field(..., gt=0, description="换热管壁厚 m")
    tube_length_m: float = Field(..., gt=0, description="换热管有效长度 m")
    tube_count: int = Field(..., ge=1, description="换热管总数")
    pitch_m: float = Field(..., gt=0, description="管中心距 m")
    shell_id_m: float = Field(..., gt=0, description="壳体内径 m")
    baffle_spacing_m: float = Field(..., gt=0, description="折流板间距 m")
    tube_passes: int = Field(1, ge=1, description="管程数")
    layout_angle_deg: HeatLayoutAngle = Field(30, description="布管角度（30/45/60/90）")
    baffle_count: int | None = Field(None, ge=0, description="折流板数；缺省按管长/间距推算")
    wall_conductivity_w_m_k: float = Field(16.0, gt=0, description="管壁导热系数 W/(m·K)")
    tube_side: HeatTubeSide = Field("hot", description="走管程的物流（hot/cold）")
    tube_roughness_m: float = Field(0.0, ge=0, description="管壁绝对粗糙度 m")


class HeatAirCoolerGeometrySchema(BaseModel):
    """空冷器翅片管束几何参数（SI 单位）；热工艺流体走管程、冷侧为空气。"""

    model_config = _REQUEST_CFG

    tube_od_m: float = Field(..., gt=0, description="换热管外径 m")
    tube_thickness_m: float = Field(..., gt=0, description="换热管壁厚 m")
    tube_length_m: float = Field(..., gt=0, description="换热管有效长度 m")
    tube_rows: int = Field(..., ge=1, description="沿空气流动方向的管排数")
    tubes_per_row: int = Field(..., ge=1, description="每排管数")
    tube_passes: int = Field(..., ge=1, description="管程数")
    pitch_normal_m: float = Field(..., gt=0, description="垂直气流方向管中心距 m")
    pitch_parallel_m: float = Field(..., gt=0, description="平行气流方向管中心距 m")
    fin_height_m: float = Field(..., gt=0, description="翅片高度（自裸管外壁起）m")
    fin_thickness_m: float = Field(..., gt=0, description="翅片厚度 m")
    fin_density_per_m: float = Field(..., gt=0, description="翅片密度 片/m")
    fin_conductivity_w_m_k: float = Field(205.0, gt=0, description="翅片导热系数 W/(m·K)")
    wall_conductivity_w_m_k: float = Field(16.0, gt=0, description="管壁导热系数 W/(m·K)")
    parallel_bays: int = Field(1, ge=1, description="并联跨数")
    bundles_per_bay: int = Field(1, ge=1, description="每跨管束数")
    corbels: bool = Field(False, description="是否设置侧挡板（corbels）")
    tube_roughness_m: float = Field(0.0, ge=0, description="管内壁绝对粗糙度 m")
    air_side_correlation: HeatAirSideCorrelation = Field(
        "esdu_high_fin",
        description="空气侧传热关联式；esdu_low_fin 同时采用低翅片压降关联，其余采用高翅片压降关联",
    )


class HeatCalcRequest(BaseModel):
    """换热器工艺计算请求。"""

    model_config = _REQUEST_CFG

    project_id: uuid.UUID = Field(..., description="项目 ID（项目访问守卫）")
    method: HeatCalcMethod = Field(..., description="计算方法：LMTD / EPSILON_NTU / RATING")
    arrangement: HeatArrangement = Field(
        "counterflow", description="流动布置：counterflow / parallel / shell_and_tube / air_cooler"
    )
    shell_count: int = Field(1, ge=1, description="串联壳程数（shell_and_tube 用）")
    hot_inlet_c: float = Field(..., description="热侧入口温度 °C")
    cold_inlet_c: float = Field(..., description="冷侧入口温度 °C")
    hot_outlet_c: float | None = Field(None, description="热侧出口温度 °C（LMTD 必填）")
    cold_outlet_c: float | None = Field(None, description="冷侧出口温度 °C（LMTD 必填）")
    ua_w_k: float | None = Field(
        None, gt=0, description="显式总传热系数·面积 UA（W/K）；EPSILON_NTU 可用"
    )
    hot: HeatSideSchema = Field(..., description="热侧物流参数（空冷器时为管程工艺流体）")
    cold: HeatSideSchema = Field(..., description="冷侧物流参数（空冷器时为空气）")
    geometry: HeatGeometrySchema | None = Field(
        None, description="管壳式几何参数；提供后执行传热系数/压降/面积/管数校核"
    )
    air_cooler: HeatAirCoolerGeometrySchema | None = Field(
        None, description="空冷器几何参数；arrangement=air_cooler 时必填"
    )


class HeatCalcResponse(BaseModel):
    """换热器工艺计算结果。"""

    model_config = _RESPONSE_CFG

    method: str = Field(..., description="采用的计算方法")
    arrangement: str = Field(..., description="流动布置")
    hot_inlet_c: float = Field(..., description="热侧入口温度 °C")
    hot_outlet_c: float = Field(..., description="热侧出口温度 °C")
    cold_inlet_c: float = Field(..., description="冷侧入口温度 °C")
    cold_outlet_c: float = Field(..., description="冷侧出口温度 °C")
    duty_w: float = Field(..., description="换热量 W")
    q_hot_w: float = Field(..., description="热侧热负荷 W")
    q_cold_w: float = Field(..., description="冷侧热负荷 W")
    energy_balance_error_percent: float = Field(..., description="热平衡偏差 %")
    c_hot_w_k: float = Field(..., description="热侧热容流率 W/K")
    c_cold_w_k: float = Field(..., description="冷侧热容流率 W/K")
    c_min_w_k: float = Field(..., description="最小热容流率 W/K")
    c_max_w_k: float = Field(..., description="最大热容流率 W/K")
    cr: float = Field(..., description="热容流率比 Cmin/Cmax")
    lmtd_k: float = Field(..., description="对数平均温差 LMTD K")
    ft_correction: float = Field(..., description="LMTD 修正系数 Ft")
    mtd_k: float = Field(..., description="修正平均温差 MTD = LMTD·Ft K")
    effectiveness: float = Field(..., description="换热效能 ε")
    ntu: float = Field(..., description="传热单元数 NTU")
    ua_required_w_k: float | None = Field(None, description="LMTD 所需 UA W/K")
    ua_available_w_k: float | None = Field(None, description="可用 UA W/K")
    u_service_w_m2_k: float | None = Field(None, description="运行态总传热系数 W/(m²·K)")
    u_clean_w_m2_k: float | None = Field(None, description="清洁总传热系数 W/(m²·K)")
    u_required_w_m2_k: float | None = Field(None, description="LMTD 所需总传热系数 W/(m²·K)")
    h_tube_w_m2_k: float | None = Field(
        None, description="管程对流传热系数（管内表面基准）W/(m²·K)"
    )
    h_tube_outer_w_m2_k: float | None = Field(
        None, description="管程对流传热系数（外表面基准）W/(m²·K)"
    )
    h_shell_w_m2_k: float | None = Field(None, description="壳程对流传热系数（外表面基准）W/(m²·K)")
    wall_resistance_m2_k_w: float | None = Field(None, description="管壁热阻（外表面基准）m²·K/W")
    fouling_tube_outer_m2_k_w: float | None = Field(
        None, description="管程污垢热阻（外表面基准）m²·K/W"
    )
    fouling_shell_m2_k_w: float | None = Field(None, description="壳程污垢热阻 m²·K/W")
    clean_resistance_m2_k_w: float | None = Field(
        None, description="清洁总热阻（外表面基准）m²·K/W"
    )
    service_resistance_m2_k_w: float | None = Field(
        None, description="运行总热阻（外表面基准）m²·K/W"
    )
    area_available_m2: float | None = Field(None, description="可用传热面积（管外表面）m²")
    area_required_m2: float | None = Field(None, description="LMTD 所需传热面积 m²")
    area_margin_percent: float | None = Field(None, description="面积余量 %")
    area_check_passed: bool | None = Field(None, description="面积校核是否通过")
    tube_count: int | None = Field(None, description="给定换热管数")
    tube_count_max: int | None = Field(None, description="壳径/布管允许最大管数")
    tube_count_check_passed: bool | None = Field(None, description="管数校核是否通过")
    tube_side: str | None = Field(None, description="走管程的物流")
    tube_inner_diameter_m: float | None = Field(None, description="换热管内径 m")
    bundle_diameter_m: float | None = Field(None, description="管束外径 m")
    shell_clearance_m: float | None = Field(None, description="TEMA 壳体内径-管束间隙 m")
    baffle_count: int | None = Field(None, description="折流板数")
    tube_flow_area_m2: float | None = Field(None, description="管程总流通面积 m²")
    tube_velocity_m_s: float | None = Field(None, description="管程流速 m/s")
    shell_velocity_m_s: float | None = Field(None, description="壳程最大横流速度 m/s")
    reynolds_tube: float | None = Field(None, description="管程雷诺数")
    reynolds_shell: float | None = Field(None, description="壳程雷诺数")
    prandtl_tube: float | None = Field(None, description="管程普朗特数")
    prandtl_shell: float | None = Field(None, description="壳程普朗特数")
    nusselt_tube: float | None = Field(None, description="管程努塞尔数")
    nusselt_shell: float | None = Field(None, description="壳程努塞尔数")
    tube_friction_pressure_drop_pa: float | None = Field(None, description="管程摩擦压降 Pa")
    tube_minor_pressure_drop_pa: float | None = Field(
        None, description="管程回弯/进出口局部压降 Pa"
    )
    tube_pressure_drop_pa: float | None = Field(None, description="管程总压降 Pa")
    shell_pressure_drop_pa: float | None = Field(None, description="壳程压降（Kern）Pa")
    h_air_w_m2_k: float | None = Field(
        None, description="空冷器空气侧传热系数（裸管外表面积基准，已含翅片效率）W/(m²·K)"
    )
    air_side_area_m2: float | None = Field(None, description="空气侧总扩展传热面积（翅片+裸管）m²")
    air_min_flow_area_m2: float | None = Field(None, description="空气侧最小流通面积 m²")
    air_face_area_m2: float | None = Field(None, description="空气侧迎风面积 m²")
    air_area_increase_ratio: float | None = Field(
        None, description="空气侧总表面积/裸管外表面积"
    )
    air_velocity_m_s: float | None = Field(None, description="空气侧最小流通截面流速 m/s")
    reynolds_air: float | None = Field(None, description="空气侧雷诺数")
    prandtl_air: float | None = Field(None, description="空气侧普朗特数")
    air_pressure_drop_pa: float | None = Field(None, description="空气侧管束压降 Pa")
    warnings: list[str] = Field(..., description="计算警告列表")
    formula_ref: str = Field(..., description="公式/内核溯源")


__all__ = [
    "HeatCalcMethod",
    "HeatArrangement",
    "HeatTubeSide",
    "HeatLayoutAngle",
    "HeatAirSideCorrelation",
    "HeatSideSchema",
    "HeatGeometrySchema",
    "HeatAirCoolerGeometrySchema",
    "HeatCalcRequest",
    "HeatCalcResponse",
]
