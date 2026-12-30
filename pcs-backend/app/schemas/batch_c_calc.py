"""批 C 计算结果 Pydantic 请求/响应模型（6 入口）。

约定同 ``pipe_calc.py``：
- 请求字段名 = 服务入参 dataclass 字段名；
- 响应字段名 = ORM 列名（平铺）；
- dict / list 字段全部带类型（OpenAPI 门禁裸字段基线）。
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

_REQUEST_CFG = ConfigDict(extra="forbid", protected_namespaces=())
_RESPONSE_CFG = ConfigDict(
    from_attributes=True, populate_by_name=True, extra="ignore"
)

VesselShapeLit = Literal["VERTICAL", "HORIZONTAL", "SPHERICAL"]
HeadTypeLit = Literal["HEMISPHERICAL", "2:1_ELLIPTICAL", "TORISPHERICAL", "FLAT"]
CurveSourceLit = Literal["CTI", "MANUFACTURER"]


class _BatchCPersistRequestFields(BaseModel):
    """落库公共字段：项目 / 工作区 / 位号 / 签审态。"""

    model_config = _REQUEST_CFG
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str = Field(
        ..., min_length=1, max_length=50, description="位号（项目内唯一）"
    )
    sign_status: str = Field("DRAFT", description="签审状态 9 态（默认 DRAFT）")


class _CalcResponseBase(BaseModel):
    """纯计算响应（从 service dataclass 校验）。"""

    model_config = _RESPONSE_CFG


class _RecordMetaResponse(BaseModel):
    """结果记录公共元字段（id 在各子类按 PK 列名声明）。"""

    model_config = _RESPONSE_CFG
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str = Field(..., description="位号")
    sign_status: str = Field(..., description="签审状态 9 态")
    record_hash: str | None = Field(None, description="record_hash（16 hex）")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime | None = Field(None, description="更新时间")


# ---------------------------------------------------------------------------
# 1. PIPE_NET 浪涌压力 /pipe-net/surge-pressure
# ---------------------------------------------------------------------------


class SurgePressureRequest(_BatchCPersistRequestFields):
    """浪涌压力请求。"""

    fluid_density_kg_m3: float = Field(..., description="流体密度 kg/m³")
    fluid_bulk_modulus_pa: float = Field(..., description="流体体积模量 Pa")
    pipe_diameter_m: float = Field(..., description="管内径 m")
    flow_velocity_m_s: float = Field(..., description="流速 m/s")
    valve_close_time_s: float = Field(..., description="关阀时间 s")
    pipe_length_m: float = Field(1000.0, description="管长 m")
    wall_thickness_m: float = Field(0.0, description="壁厚 m")
    pipe_material: str = Field("X65", description="管材等级")
    imperial_units: bool = Field(False, description="英制双单位输出")
    config_option: Literal[1, 2, 3] = Field(2, description="锚固配置 1/2/3")
    poisson_ratio: float = Field(0.3, description="泊松比 μ")


class SurgePressureCalcResponse(_CalcResponseBase):
    """浪涌压力计算结果。"""

    wave_speed_m_s: float = Field(..., description="波速 m/s")
    surge_pressure_pa: float = Field(..., description="浪涌压力 Pa")
    critical_close_time_s: float = Field(..., description="临界关阀时间 s")
    is_joukowsky_applicable: bool = Field(..., description="Joukowsky 适用")
    imperial_conversion: dict[str, float] | None = Field(
        None, description="英制换算"
    )
    formula_ref: dict[str, str] = Field(..., description="公式溯源")
    anchor_coefficient_b: float | None = Field(None, description="锚固系数 B")
    is_thin_walled: bool | None = Field(None, description="是否薄壁")
    is_slow_closing: bool = Field(False, description="是否缓闭")
    warning: str | None = Field(None, description="警告")


class SurgePressureResultResponse(_RecordMetaResponse, SurgePressureCalcResponse):
    """浪涌压力结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "surge_pressure_id"),
        description="surge_pressure_results.surge_pressure_id（PK）",
    )
    fluid_density_kg_m3: float | None = Field(None, description="入参：流体密度 kg/m³")
    fluid_bulk_modulus_pa: float | None = Field(None, description="入参：体积模量 Pa")
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    flow_velocity_m_s: float | None = Field(None, description="入参：流速 m/s")
    valve_close_time_s: float | None = Field(None, description="入参：关阀时间 s")
    pipe_length_m: float | None = Field(None, description="入参：管长 m")
    wall_thickness_m: float | None = Field(None, description="入参：壁厚 m")
    pipe_material: str | None = Field(None, description="入参：管材等级")
    imperial_units: bool | None = Field(None, description="入参：英制输出")
    config_option: int | None = Field(None, description="入参：锚固配置")
    poisson_ratio: float | None = Field(None, description="入参：泊松比")


class SurgePressureResultListResponse(BaseModel):
    """浪涌压力结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[SurgePressureResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


class SurgeLiquidReferenceRow(BaseModel):
    """Table 1 流体参考行。"""

    model_config = _RESPONSE_CFG
    liquid: str = Field(..., description="流体名称")
    bulk_modulus_mn_m2: list[float] = Field(..., description="体积模量 [min,max] MN/m²")
    density_kg_m3: list[float] = Field(..., description="密度 [min,max] kg/m³")
    sonic_velocity_m_s: list[float] = Field(..., description="声速 [min,max] m/s")


class SurgeMaterialReferenceRow(BaseModel):
    """Table 2 管材参考行。"""

    model_config = _RESPONSE_CFG
    material: str = Field(..., description="管材名称")
    youngs_modulus_gn_m2: list[float] = Field(..., description="弹性模量 [min,max] GN/m²")
    poisson_ratio: list[float] = Field(..., description="泊松比 [min,max]")


class SurgeReferenceResponse(BaseModel):
    """浪涌参考表。"""

    model_config = _RESPONSE_CFG
    liquids: list[SurgeLiquidReferenceRow] = Field(..., description="流体参考表")
    materials: list[SurgeMaterialReferenceRow] = Field(..., description="管材参考表")


# ---------------------------------------------------------------------------
# 2. SEP_EQUIP 三相分离器 /sep-equip/three-phase-separator
# ---------------------------------------------------------------------------


class ThreePhaseSeparatorRequest(_BatchCPersistRequestFields):
    """三相分离器请求。"""

    vessel_shape: VesselShapeLit = Field(..., description="容器型式")
    diameter_m: float = Field(..., description="直径 m")
    length_m: float = Field(..., description="长度 m")
    head_type: HeadTypeLit = Field(..., description="封头类型")
    oil_mass_rate_kg_d: float = Field(..., description="油质量流量 kg/d")
    water_mass_rate_kg_d: float = Field(..., description="水质量流量 kg/d")
    gas_mass_rate_kg_d: float = Field(..., description="气质量流量 kg/d")
    oil_density_kg_m3: float = Field(..., description="油密度 kg/m³")
    water_density_kg_m3: float = Field(..., description="水密度 kg/m³")
    gas_density_kg_m3: float = Field(..., description="气密度 kg/m³")
    weir_height_m: float = Field(..., description="堰高 m")
    oil_water_interface_target_m: float = Field(..., description="油水界面目标 m")
    imperial_units: bool = Field(False, description="英制双单位输出")
    weir_distance_from_outlet_m: float = Field(0.0, description="堰距出口 m")
    slug_volume_m3: float = Field(0.0, description="段塞体积 m³")


class InstrumentSpacingRowResponse(BaseModel):
    """仪表间距表单行。"""

    model_config = _RESPONSE_CFG
    segment: str = Field(..., description="区段")
    phase: str = Field(..., description="相态")
    required_control_time_min: float | None = Field(None, description="要求控制时间 min")
    min_control_height_m: float = Field(..., description="最小控制高度 m")
    calc_control_height_m: float = Field(..., description="计算控制高度 m")
    cumulative_height_m: float = Field(..., description="累积高度 m")
    control_volume_m3: float | None = Field(None, description="控制体积 m³")
    calc_residence_time_min: float | None = Field(None, description="计算停留时间 min")
    diff_min: float | None = Field(None, description="差值 min")


class ThreePhaseSeparatorCalcResponse(_CalcResponseBase):
    """三相分离器计算结果。"""

    oil_vol_rate_m3_d: float = Field(..., description="油体积流量 m³/d")
    water_vol_rate_m3_d: float = Field(..., description="水体积流量 m³/d")
    gas_vol_rate_m3_d: float = Field(..., description="气体积流量 m³/d")
    oil_water_interface_m: float = Field(..., description="油水界面 m")
    weir_height_required_m: float = Field(..., description="所需堰高 m")
    liquid_residence_time_min: float = Field(..., description="液相停留时间 min")
    gas_residence_time_s: float = Field(..., description="气相停留时间 s")
    is_residence_time_ok: bool = Field(..., description="停留时间是否满足")
    total_volume_m3: float = Field(..., description="总容积 m³")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")
    oil_residence_time_min: float | None = Field(None, description="油相停留时间 min")
    water_residence_time_min: float | None = Field(None, description="水相停留时间 min")
    souders_brown_vmax_m_s: float = Field(..., description="Souders-Brown 最大气速 m/s")
    gas_csa_min_m2: float = Field(..., description="气相最小截面积 m²")
    gas_csa_actual_m2: float | None = Field(None, description="气相实际截面积 m²")
    gas_flow_warnings: list[str] = Field(..., description="气相流警告")
    nozzle_inlet_min_id_m: float = Field(..., description="入口接管最小内径 m")
    nozzle_vapour_outlet_min_id_m: float = Field(..., description="气相出口接管最小内径 m")
    nozzle_oil_outlet_min_id_m: float = Field(..., description="油出口接管最小内径 m")
    nozzle_water_outlet_min_id_m: float = Field(..., description="水出口接管最小内径 m")
    instrument_spacing: list[InstrumentSpacingRowResponse] = Field(
        ..., description="仪表间距表"
    )
    slug_percent_of_control_volume: float | None = Field(
        None, description="段塞占控制容积 %"
    )


class ThreePhaseSeparatorResultResponse(_RecordMetaResponse, ThreePhaseSeparatorCalcResponse):
    """三相分离器结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "three_phase_separator_id"),
        description="three_phase_separator_results.three_phase_separator_id（PK）",
    )
    vessel_shape: str | None = Field(None, description="入参：容器型式")
    diameter_m: float | None = Field(None, description="入参：直径 m")
    length_m: float | None = Field(None, description="入参：长度 m")
    head_type: str | None = Field(None, description="入参：封头类型")
    oil_mass_rate_kg_d: float | None = Field(None, description="入参：油质量流量 kg/d")
    water_mass_rate_kg_d: float | None = Field(None, description="入参：水质量流量 kg/d")
    gas_mass_rate_kg_d: float | None = Field(None, description="入参：气质量流量 kg/d")
    oil_density_kg_m3: float | None = Field(None, description="入参：油密度 kg/m³")
    water_density_kg_m3: float | None = Field(None, description="入参：水密度 kg/m³")
    gas_density_kg_m3: float | None = Field(None, description="入参：气密度 kg/m³")
    weir_height_m: float | None = Field(None, description="入参：堰高 m")
    oil_water_interface_target_m: float | None = Field(
        None, description="入参：油水界面目标 m"
    )
    imperial_units: bool | None = Field(None, description="入参：英制输出")
    weir_distance_from_outlet_m: float | None = Field(
        None, description="入参：堰距出口 m"
    )
    slug_volume_m3: float | None = Field(None, description="入参：段塞体积 m³")


class ThreePhaseSeparatorResultListResponse(BaseModel):
    """三相分离器结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[ThreePhaseSeparatorResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 3. CV AS 2360.1.1 Limit /cv/as-2360-limit
# ---------------------------------------------------------------------------


class As2360LimitRequest(_BatchCPersistRequestFields):
    """AS 2360.1.1 Limit 请求。"""

    orifice_diameter_m: float = Field(..., description="孔板直径 m")
    inlet_pressure_kpa: float = Field(..., description="入口压力 kPa")
    outlet_pressure_kpa: float = Field(..., description="出口压力 kPa")
    fluid_density_kg_m3: float = Field(..., description="流体密度 kg/m³")
    gas_specific_heat_ratio: float = Field(..., description="绝热指数 k")
    mass_flow_kg_s: float = Field(..., description="质量流量 kg/s")
    imperial_units: bool = Field(False, description="英制双单位输出")


class As2360LimitCalcResponse(_CalcResponseBase):
    """AS 2360.1.1 Limit 计算结果。"""

    orifice_diameter_in: float = Field(..., description="孔板直径 in")
    is_limit_applicable: bool = Field(..., description="Limit 适用")
    sonic_velocity_m_s: float = Field(..., description="声速 m/s")
    critical_pressure_ratio: float = Field(..., description="临界压比")
    actual_pressure_ratio: float = Field(..., description="实际压比")
    is_choked: bool = Field(..., description="是否阻塞流")
    warning_message: str | None = Field(None, description="警告")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class As2360LimitResultResponse(_RecordMetaResponse, As2360LimitCalcResponse):
    """AS 2360.1.1 Limit 结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "as_2360_limit_id"),
        description="as_2360_limit_results.as_2360_limit_id（PK）",
    )
    orifice_diameter_m: float | None = Field(None, description="入参：孔板直径 m")
    inlet_pressure_kpa: float | None = Field(None, description="入参：入口压力 kPa")
    outlet_pressure_kpa: float | None = Field(None, description="入参：出口压力 kPa")
    fluid_density_kg_m3: float | None = Field(None, description="入参：流体密度 kg/m³")
    gas_specific_heat_ratio: float | None = Field(None, description="入参：绝热指数")
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class As2360LimitResultListResponse(BaseModel):
    """AS 2360.1.1 Limit 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[As2360LimitResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 4. CV AS 2360.1.1 Sizing /cv/as-2360-sizing
# ---------------------------------------------------------------------------


class As2360SizingRequest(_BatchCPersistRequestFields):
    """AS 2360.1.1 Sizing 请求。"""

    mass_flow_kg_s: float = Field(..., description="质量流量 kg/s")
    inlet_pressure_kpa: float = Field(..., description="入口压力 kPa")
    differential_pressure_kpa: float = Field(..., description="差压 kPa")
    dynamic_viscosity_pa_s: float = Field(..., description="动力黏度 Pa·s")
    pipe_inside_diameter_m: float = Field(..., description="管道内径 m")
    fluid_density_kg_m3: float = Field(..., description="流体密度 kg/m³")
    gas_specific_heat_ratio: float = Field(..., description="绝热指数 k")
    fluid_type: str = Field("Gas", description="流体类型 Gas/Liquid")
    tapping_type: str = Field("Flange", description="取压方式 Flange/Corner")
    imperial_units: bool = Field(False, description="英制双单位输出")
    max_iterations: int = Field(100, description="最大迭代次数")
    tolerance: float = Field(1e-12, description="收敛容差")


class As2360SizingCalcResponse(_CalcResponseBase):
    """AS 2360.1.1 Sizing 计算结果。"""

    beta_ratio: float = Field(..., description="直径比 β")
    expansion_factor: float = Field(..., description="膨胀系数 ε")
    reynolds_number: float = Field(..., description="雷诺数")
    discharge_coefficient: float = Field(..., description="流出系数 C")
    orifice_diameter_m: float = Field(..., description="孔板直径 m")
    orifice_diameter_mm: float = Field(..., description="孔板直径 mm")
    orifice_diameter_in: float = Field(..., description="孔板直径 in")
    pressure_loss_pa: float = Field(..., description="压力损失 Pa")
    pressure_loss_kpa: float = Field(..., description="压力损失 kPa")
    max_velocity_m_s: float = Field(..., description="最大流速 m/s")
    sonic_velocity_m_s: float | None = Field(None, description="声速 m/s")
    pressure_ratio_t: float = Field(..., description="压比 τ")
    relative_tapping_l1: float = Field(..., description="相对取压距离 L1")
    relative_tapping_l2: float = Field(..., description="相对取压距离 L2")
    is_limit_applicable: bool = Field(..., description="Limit 适用")
    critical_pressure_ratio: float = Field(..., description="临界压比")
    is_choked: bool = Field(..., description="是否阻塞流")
    limits_checklist: dict[str, str] = Field(..., description="限值检查清单")
    iterations: int = Field(..., description="迭代次数")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class As2360SizingResultResponse(_RecordMetaResponse, As2360SizingCalcResponse):
    """AS 2360.1.1 Sizing 结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "as_2360_sizing_id"),
        description="as_2360_sizing_results.as_2360_sizing_id（PK）",
    )
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    inlet_pressure_kpa: float | None = Field(None, description="入参：入口压力 kPa")
    differential_pressure_kpa: float | None = Field(None, description="入参：差压 kPa")
    dynamic_viscosity_pa_s: float | None = Field(None, description="入参：动力黏度 Pa·s")
    pipe_inside_diameter_m: float | None = Field(None, description="入参：管道内径 m")
    fluid_density_kg_m3: float | None = Field(None, description="入参：流体密度 kg/m³")
    gas_specific_heat_ratio: float | None = Field(None, description="入参：绝热指数")
    fluid_type: str | None = Field(None, description="入参：流体类型")
    tapping_type: str | None = Field(None, description="入参：取压方式")
    imperial_units: bool | None = Field(None, description="入参：英制输出")
    max_iterations: int | None = Field(None, description="入参：最大迭代次数")
    tolerance: float | None = Field(None, description="入参：收敛容差")


class As2360SizingResultListResponse(BaseModel):
    """AS 2360.1.1 Sizing 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[As2360SizingResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 5. RESTRICTION HEM /restriction/hem
# ---------------------------------------------------------------------------


class RestrictionHemRequest(_BatchCPersistRequestFields):
    """限制装置 HEM 请求。"""

    Cd: float = Field(..., description="流出系数 Cd")
    A_m2: float = Field(..., description="节流面积 m²")
    dP_pa: float = Field(..., description="压差 Pa")
    rho_l_kg_m3: float = Field(..., description="液相密度 kg/m³")
    rho_v_kg_m3: float = Field(..., description="气相密度 kg/m³")
    x_vapor_outlet: float = Field(..., description="出口气相分率")


class RestrictionHemCalcResponse(_CalcResponseBase):
    """限制装置 HEM 计算结果。"""

    G_hem_kg_s: float = Field(..., description="HEM 流量 kg/s")
    rho_hem_kg_m3: float = Field(..., description="均相密度 kg/m³")
    F_t: float = Field(..., description="Moody 滑脱因子")
    x_vapor_outlet: float = Field(..., description="出口气相分率")


class RestrictionHemResultResponse(_RecordMetaResponse, RestrictionHemCalcResponse):
    """限制装置 HEM 结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "restriction_hem_id"),
        description="restriction_hem_results.restriction_hem_id（PK）",
    )
    Cd: float | None = Field(None, description="入参：流出系数")
    A_m2: float | None = Field(None, description="入参：节流面积 m²")
    dP_pa: float | None = Field(None, description="入参：压差 Pa")
    rho_l_kg_m3: float | None = Field(None, description="入参：液相密度 kg/m³")
    rho_v_kg_m3: float | None = Field(None, description="入参：气相密度 kg/m³")


class RestrictionHemResultListResponse(BaseModel):
    """限制装置 HEM 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[RestrictionHemResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 6. COOL_TOWER 特性曲线 /cool-tower/tower-curve
# ---------------------------------------------------------------------------


class TowerCurveRequest(_BatchCPersistRequestFields):
    """冷却塔特性曲线请求。"""

    c: float = Field(..., description="塔特性系数")
    m: float = Field(..., description="指数")
    l_g_ratio: float = Field(..., description="水气比 L/G")
    curve_source: CurveSourceLit = Field("CTI", description="曲线来源")


class TowerCurveCalcResponse(_CalcResponseBase):
    """冷却塔特性曲线计算结果。"""

    kav_l: float = Field(..., description="冷却数 KaV/L")
    curve_source: str = Field(..., description="曲线来源")
    formula_ref: str = Field(..., description="公式溯源")


class TowerCurveResultResponse(_RecordMetaResponse, TowerCurveCalcResponse):
    """冷却塔特性曲线结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "tower_curve_id"),
        description="tower_curve_results.tower_curve_id（PK）",
    )
    c: float | None = Field(None, description="入参：塔特性系数")
    m: float | None = Field(None, description="入参：指数")
    l_g_ratio: float | None = Field(None, description="入参：水气比 L/G")


class TowerCurveResultListResponse(BaseModel):
    """冷却塔特性曲线结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[TowerCurveResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")
