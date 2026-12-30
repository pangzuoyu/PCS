"""PIPE 批 B 计算结果 Pydantic 请求/响应模型（12 入口）。

约定同 ``psv_calc.py``：
- 请求字段名 = 服务入参 dataclass 字段名（壁厚入口直接对应函数形参）；
- 响应字段名 = ORM 列名（平铺）；
- dict 字段全部带类型（OpenAPI 门禁裸字段基线）。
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

FittingTypeLit = Literal[
    "elbow_90",
    "elbow_45",
    "tee_branch",
    "tee_through",
    "valve_gate",
    "valve_ball",
    "valve_check",
    "valve_globe",
    "valve_butterfly",
    "strainer",
    "reducer",
    "expander",
    "entrance",
    "exit",
]
LineFluidPhaseLit = Literal["LIQUID", "GAS"]
FittingsMethodLit = Literal["K", "EQ_LENGTH"]
ServiceTypeLit = Literal[
    "CONTINUOUS",
    "INTERMITTENT",
    "CORROSIVE_CONTINUOUS",
    "CORROSIVE_INTERMITTENT",
]


class _PipePersistRequestFields(BaseModel):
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
# 1. 单相管线 /pipe/line-sizing 与串联管线 /pipe/line-sizing/chain
# ---------------------------------------------------------------------------


class PipeFittingModel(BaseModel):
    """管件（Fitting dataclass 的 Pydantic 镜像）。"""

    model_config = _REQUEST_CFG
    type: FittingTypeLit = Field(..., description="管件类型")
    K: float | None = Field(None, description="显式局部阻力系数")
    quantity: int = Field(1, description="数量")
    eq_length_key: str | None = Field(None, description="当量长度表 key")


class LineSizingFields(BaseModel):
    """LineSizingInput 字段（单线与串联每行共用）。"""

    model_config = _REQUEST_CFG
    fluid_phase: LineFluidPhaseLit = Field(..., description="流体相态")
    inlet_pressure_kpa: float = Field(..., description="入口压力 kPaa")
    viscosity_cp: float = Field(..., description="动力粘度 cP")
    inlet_temperature_c: float | None = Field(None, description="入口温度 °C")
    inner_diameter_mm: float | None = Field(None, description="显式内径 mm")
    nominal_size_mm: float | None = Field(None, description="公称直径 DN mm")
    nominal_size_in: str | float | int | None = Field(
        None, description="公称尺寸 NPS in（如 2 / 1 1/2）"
    )
    schedule: str = Field("STD", description="壁厚系列")
    roughness_m: float | None = Field(None, description="显式绝对粗糙度 m")
    pipe_material: str | int | None = Field(None, description="管材")
    mass_flow_kg_h: float | None = Field(None, description="质量流量 kg/h")
    volumetric_flow_m3_h: float | None = Field(None, description="体积流量 m³/h")
    density_kg_m3: float | None = Field(None, description="密度覆盖 kg/m³")
    molecular_weight: float | None = Field(None, description="气体分子量 kg/kmol")
    compressibility: float | None = Field(None, description="气体压缩因子 Z")
    gas_k: float | None = Field(None, description="气体绝热指数 Cp/Cv")
    design_margin_pct: float = Field(0.0, description="设计裕量 %")
    straight_length_m: float = Field(0.0, description="直管长度 m")
    elevation_change_m: float = Field(0.0, description="标高变化 m")
    fittings: list[PipeFittingModel] = Field(
        default_factory=list, description="管件列表"
    )
    fittings_method: FittingsMethodLit = Field("K", description="K 或 EQ_LENGTH")
    pressure_drop_items_kpa: list[float] = Field(
        default_factory=list, description="自定义压降项 kPa"
    )
    erosional_c_factor: float = Field(122.0, description="冲蚀常数 C")
    linked_to_previous: bool = Field(False, description="是否接上一条出口")


class LineSizingRequest(_PipePersistRequestFields, LineSizingFields):
    """POST /pipe/line-sizing 请求。"""


class LinkedLinesRequest(_PipePersistRequestFields):
    """POST /pipe/line-sizing/chain 请求（每行一条记录）。"""

    lines: list[LineSizingFields] = Field(..., min_length=1, description="管线列表")


class LineSizingCalcResponse(_CalcResponseBase):
    """单相管线计算结果。"""

    inner_diameter_mm: float = Field(..., description="内径 mm")
    outer_diameter_mm: float | None = Field(None, description="外径 mm")
    wall_thickness_mm: float | None = Field(None, description="壁厚 mm")
    density_kg_m3: float = Field(..., description="密度 kg/m³")
    outlet_density_kg_m3: float = Field(..., description="出口密度 kg/m³")
    mass_flow_kg_h: float = Field(..., description="质量流量 kg/h")
    volumetric_flow_m3_h: float = Field(..., description="体积流量 m³/h")
    outlet_volumetric_flow_m3_h: float = Field(..., description="出口体积流量 m³/h")
    reynolds: float = Field(..., description="雷诺数")
    friction_factor: float = Field(..., description="摩擦系数")
    flow_regime: str = Field(..., description="流态")
    confidence: str = Field(..., description="置信度")
    inlet_velocity_m_s: float = Field(..., description="入口流速 m/s")
    outlet_velocity_m_s: float = Field(..., description="出口流速 m/s")
    pressure_drop_kpa_per_100m: float = Field(..., description="压降梯度 kPa/100m")
    design_pressure_drop_kpa_per_100m: float = Field(
        ..., description="设计压降梯度 kPa/100m"
    )
    straight_length_m: float = Field(..., description="直管长度 m")
    fittings_equivalent_length_m: float = Field(..., description="管件当量长度 m")
    total_equivalent_length_m: float = Field(..., description="总当量长度 m")
    friction_drop_kpa: float = Field(..., description="摩擦压降 kPa")
    design_friction_drop_kpa: float = Field(..., description="设计摩擦压降 kPa")
    static_head_dp_kpa: float = Field(..., description="静压头 kPa")
    custom_pressure_drop_kpa: float = Field(..., description="自定义压降 kPa")
    design_total_drop_kpa: float = Field(..., description="设计总压降 kPa")
    inlet_pressure_kpa: float = Field(..., description="入口压力 kPa")
    outlet_pressure_kpa: float = Field(..., description="出口压力 kPa")
    cumulative_design_total_drop_kpa: float = Field(
        ..., description="累计设计总压降 kPa"
    )
    pressure_drop_pct_of_inlet: float = Field(..., description="压降占入口压力 %")
    noise_velocity_limit_m_s: float | None = Field(None, description="噪声限 m/s")
    sonic_velocity_m_s: float | None = Field(None, description="声速 m/s")
    erosional_velocity_limit_m_s: float | None = Field(None, description="冲蚀限 m/s")
    warnings: list[str] = Field(..., description="警告列表")


class LineSizingResultResponse(_RecordMetaResponse, LineSizingCalcResponse):
    """单相管线结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "line_sizing_id"),
        description="line_sizing_results.line_sizing_id（PK）",
    )
    fluid_phase: str | None = Field(None, description="入参：流体相态")
    input_inlet_pressure_kpa: float | None = Field(None, description="入参：入口压力 kPaa")
    viscosity_cp: float | None = Field(None, description="入参：粘度 cP")
    inlet_temperature_c: float | None = Field(None, description="入参：入口温度 °C")
    input_inner_diameter_mm: float | None = Field(None, description="入参：内径 mm")
    nominal_size_mm: float | None = Field(None, description="入参：DN mm")
    nominal_size_in: str | None = Field(None, description="入参：NPS in")
    schedule: str | None = Field(None, description="入参：壁厚系列")
    roughness_m: float | None = Field(None, description="入参：粗糙度 m")
    pipe_material: str | None = Field(None, description="入参：管材")
    input_mass_flow_kg_h: float | None = Field(None, description="入参：质量流量 kg/h")
    input_volumetric_flow_m3_h: float | None = Field(None, description="入参：体积流量 m³/h")
    input_density_kg_m3: float | None = Field(None, description="入参：密度 kg/m³")
    molecular_weight: float | None = Field(None, description="入参：分子量")
    compressibility: float | None = Field(None, description="入参：压缩因子")
    gas_k: float | None = Field(None, description="入参：绝热指数")
    design_margin_pct: float | None = Field(None, description="入参：设计裕量 %")
    elevation_change_m: float | None = Field(None, description="入参：标高变化 m")
    fittings: list[PipeFittingModel] | None = Field(None, description="入参：管件列表")
    fittings_method: str | None = Field(None, description="入参：管件方法")
    pressure_drop_items_kpa: list[float] | None = Field(None, description="入参：自定义压降")
    erosional_c_factor: float | None = Field(None, description="入参：冲蚀常数 C")
    linked_to_previous: bool | None = Field(None, description="入参：是否接上一条")


class LineSizingResultListResponse(BaseModel):
    """单相管线结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[LineSizingResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


class LinkedLineSizingResultResponse(LineSizingResultResponse):
    """串联管线单行结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "linked_line_sizing_id"),
        description="linked_line_sizing_results.linked_line_sizing_id（PK）",
    )
    chain_tag: str = Field(..., description="用户位号（链分组）")
    chain_index: int = Field(..., description="链内序号（0 起）")


class LinkedLineSizingResultListResponse(BaseModel):
    """串联管线结果列表（按 chain_tag 归组）。"""

    model_config = ConfigDict(extra="ignore")
    items: list[LinkedLineSizingResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 3. Eaton 持液率 /pipe/eaton-holdup
# ---------------------------------------------------------------------------


class EatonHoldupRequest(_PipePersistRequestFields):
    """Eaton (1967) 湿气管线持液率请求。"""

    pipe_diameter_m: float = Field(..., description="管内径 m")
    pressure_kpa_abs: float = Field(..., description="运行压力 kPa(a)")
    base_pressure_kpa_abs: float = Field(..., description="基准压力 kPa(a)")
    gas_flow_m3_s: float = Field(..., description="气相流量 m³/s")
    liquid_flow_m3_s: float = Field(..., description="液相流量 m³/s")
    liquid_viscosity_pa_s: float = Field(..., description="液相粘度 Pa·s")
    liquid_density_kg_m3: float = Field(..., description="液相密度 kg/m³")
    surface_tension_n_m: float = Field(..., description="表面张力 N/m")
    pipe_length_m: float = Field(..., description="管长 m")


class EatonHoldupCalcResponse(_CalcResponseBase):
    """Eaton 持液率计算结果。"""

    v_sg_m_s: float = Field(..., description="气相表观速度 m/s")
    v_sl_m_s: float = Field(..., description="液相表观速度 m/s")
    v_sg_ft_s: float = Field(..., description="气相表观速度 ft/s")
    v_sl_ft_s: float = Field(..., description="液相表观速度 ft/s")
    n_lv: float = Field(..., description="液相速度数 N_LV")
    n_gv: float = Field(..., description="气相速度数 N_GV")
    n_d: float = Field(..., description="管径数 N_D")
    n_l: float = Field(..., description="液相粘度数 N_L")
    n_e: float = Field(..., description="Eaton 数 N_E")
    liquid_holdup_fraction: float = Field(..., description="持液率")
    holdup_volume_m3: float = Field(..., description="持液体积 m³")
    ne_in_valid_range: bool = Field(..., description="N_E 是否在有效范围")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class EatonHoldupResultResponse(_RecordMetaResponse, EatonHoldupCalcResponse):
    """Eaton 持液率结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "eaton_holdup_id"),
        description="eaton_holdup_results.eaton_holdup_id（PK）",
    )
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    pressure_kpa_abs: float | None = Field(None, description="入参：运行压力 kPa(a)")
    base_pressure_kpa_abs: float | None = Field(None, description="入参：基准压力 kPa(a)")
    gas_flow_m3_s: float | None = Field(None, description="入参：气相流量 m³/s")
    liquid_flow_m3_s: float | None = Field(None, description="入参：液相流量 m³/s")
    liquid_viscosity_pa_s: float | None = Field(None, description="入参：液相粘度 Pa·s")
    liquid_density_kg_m3: float | None = Field(None, description="入参：液相密度 kg/m³")
    surface_tension_n_m: float | None = Field(None, description="入参：表面张力 N/m")
    pipe_length_m: float | None = Field(None, description="入参：管长 m")


class EatonHoldupResultListResponse(BaseModel):
    """Eaton 持液率结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[EatonHoldupResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 4. Cunliffe slug catcher /pipe/cunliffe-slug-catcher
# ---------------------------------------------------------------------------


class CunliffeSlugCatcherRequest(_PipePersistRequestFields):
    """Cunliffe (1978) slug catcher sizing 请求。"""

    initial_gas_flow_mm3_d: float = Field(..., description="初始气量 MMsm³/d")
    final_gas_flow_mm3_d: float = Field(..., description="最终气量 MMsm³/d")
    initial_liquid_holdup_m3: float = Field(..., description="初始持液量 m³")
    final_liquid_holdup_m3: float = Field(..., description="最终持液量 m³")
    initial_condensate_rate_m3_h: float = Field(..., description="初始凝液量 m³/h")
    final_condensate_rate_m3_h: float = Field(..., description="最终凝液量 m³/h")
    initial_water_rate_m3_h: float = Field(0.0, description="初始水量 m³/h")
    final_water_rate_m3_h: float = Field(0.0, description="最终水量 m³/h")
    max_liquid_outflow_rate_m3_h: float = Field(0.0, description="最大排液量 m³/h")


class CunliffeSlugCatcherCalcResponse(_CalcResponseBase):
    """Cunliffe slug catcher 计算结果。"""

    initial_gas_flow_mmscf_d: float = Field(..., description="初始气量 MMscf/d")
    final_gas_flow_mmscf_d: float = Field(..., description="最终气量 MMscf/d")
    initial_liquid_holdup_bbl: float = Field(..., description="初始持液量 bbl")
    final_liquid_holdup_bbl: float = Field(..., description="最终持液量 bbl")
    initial_condensate_rate_bbl_h: float = Field(..., description="初始凝液量 bbl/h")
    final_condensate_rate_bbl_h: float = Field(..., description="最终凝液量 bbl/h")
    initial_gor_bbl_mmscf: float = Field(..., description="初始气油比 bbl/MMscf")
    final_gor_bbl_mmscf: float = Field(..., description="最终气油比 bbl/MMscf")
    initial_water_rate_bbl_h: float = Field(..., description="初始水量 bbl/h")
    final_water_rate_bbl_h: float = Field(..., description="最终水量 bbl/h")
    initial_total_liquid_rate_m3_h: float = Field(..., description="初始总液量 m³/h")
    final_total_liquid_rate_m3_h: float = Field(..., description="最终总液量 m³/h")
    initial_total_liquid_rate_bbl_h: float = Field(..., description="初始总液量 bbl/h")
    final_total_liquid_rate_bbl_h: float = Field(..., description="最终总液量 bbl/h")
    initial_liquid_residence_time_h: float = Field(..., description="初始停留时间 h")
    final_liquid_residence_time_h: float = Field(..., description="最终停留时间 h")
    incremental_liquid_flowrate_m3_h: float = Field(..., description="增量液量 m³/h")
    incremental_liquid_flowrate_bbl_h: float = Field(..., description="增量液量 bbl/h")
    transition_period_flowrate_m3_h: float = Field(..., description="过渡期流量 m³/h")
    transition_period_flowrate_bbl_h: float = Field(..., description="过渡期流量 bbl/h")
    max_liquid_outflow_rate_bbl_h: float = Field(..., description="最大排液量 bbl/h")
    liquid_accumulation_m3: float = Field(..., description="积液量 m³")
    liquid_accumulation_bbl: float = Field(..., description="积液量 bbl")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class CunliffeSlugCatcherResultResponse(
    _RecordMetaResponse, CunliffeSlugCatcherCalcResponse
):
    """Cunliffe slug catcher 结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "cunliffe_slug_catcher_id"),
        description="cunliffe_slug_catcher_results.cunliffe_slug_catcher_id（PK）",
    )
    initial_gas_flow_mm3_d: float | None = Field(None, description="入参：初始气量 MMsm³/d")
    final_gas_flow_mm3_d: float | None = Field(None, description="入参：最终气量 MMsm³/d")
    initial_liquid_holdup_m3: float | None = Field(None, description="入参：初始持液量 m³")
    final_liquid_holdup_m3: float | None = Field(None, description="入参：最终持液量 m³")
    initial_condensate_rate_m3_h: float | None = Field(None, description="入参：初始凝液量 m³/h")
    final_condensate_rate_m3_h: float | None = Field(None, description="入参：最终凝液量 m³/h")
    initial_water_rate_m3_h: float | None = Field(None, description="入参：初始水量 m³/h")
    final_water_rate_m3_h: float | None = Field(None, description="入参：最终水量 m³/h")
    max_liquid_outflow_rate_m3_h: float | None = Field(None, description="入参：最大排液量 m³/h")


class CunliffeSlugCatcherResultListResponse(BaseModel):
    """Cunliffe slug catcher 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[CunliffeSlugCatcherResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 5. API 14E 冲蚀速度 /pipe/api14e-erosion-velocity
# ---------------------------------------------------------------------------


class Api14eErosionRequest(_PipePersistRequestFields):
    """API 14E 冲蚀速度请求。"""

    rho_mix_kg_m3: float = Field(..., description="混合密度 kg/m³")
    service_type: ServiceTypeLit = Field(..., description="工况类型")
    c_factor: float | None = Field(None, description="C 因子（缺省按 service_type）")
    mass_flow_kg_s: float = Field(0.0, description="质量流量 kg/s")
    pipe_diameter_m: float = Field(0.1, description="管内径 m")
    imperial_units: bool = Field(False, description="英制双单位输出")


class Api14eErosionCalcResponse(_CalcResponseBase):
    """API 14E 冲蚀速度计算结果。"""

    v_e_m_s: float = Field(..., description="冲蚀速度 m/s")
    actual_v_m_s: float = Field(..., description="实际流速 m/s")
    is_erosion_safe: bool = Field(..., description="是否安全")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class Api14eErosionResultResponse(_RecordMetaResponse, Api14eErosionCalcResponse):
    """API 14E 冲蚀速度结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api14e_erosion_id"),
        description="api14e_erosion_results.api14e_erosion_id（PK）",
    )
    rho_mix_kg_m3: float | None = Field(None, description="入参：混合密度 kg/m³")
    service_type: str | None = Field(None, description="入参：工况类型")
    c_factor: float | None = Field(None, description="入参：C 因子")
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class Api14eErosionResultListResponse(BaseModel):
    """API 14E 冲蚀速度结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api14eErosionResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 6. API 14E 压降 /pipe/api14e-pressure-drop
# ---------------------------------------------------------------------------


class Api14ePressureDropRequest(_PipePersistRequestFields):
    """API 14E 均相两相压降请求。"""

    mass_flow_kg_s: float = Field(..., description="质量流量 kg/s")
    rho_mix_kg_m3: float = Field(..., description="混合密度 kg/m³")
    pipe_diameter_m: float = Field(..., description="管内径 m")
    equivalent_length_m: float = Field(..., description="当量长度 m")
    imperial_units: bool = Field(False, description="英制双单位输出")


class Api14ePressureDropCalcResponse(_CalcResponseBase):
    """API 14E 压降计算结果。"""

    pressure_drop_per_length_kpa_m: float = Field(..., description="压降梯度 kPa/m")
    pressure_drop_total_kpa: float = Field(..., description="总压降 kPa")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class Api14ePressureDropResultResponse(
    _RecordMetaResponse, Api14ePressureDropCalcResponse
):
    """API 14E 压降结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api14e_pressure_drop_id"),
        description="api14e_pressure_drop_results.api14e_pressure_drop_id（PK）",
    )
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    rho_mix_kg_m3: float | None = Field(None, description="入参：混合密度 kg/m³")
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    equivalent_length_m: float | None = Field(None, description="入参：当量长度 m")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class Api14ePressureDropResultListResponse(BaseModel):
    """API 14E 压降结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api14ePressureDropResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 7. Salama & Venkatesh 冲蚀速度 /pipe/salama-venkatesh-erosion
# ---------------------------------------------------------------------------


class SalamaVenkateshErosionRequest(_PipePersistRequestFields):
    """Salama & Venkatesh 冲蚀速度请求。"""

    mass_flow_kg_s: float = Field(..., description="质量流量 kg/s")
    rho_mix_kg_m3: float = Field(..., description="混合密度 kg/m³")
    pipe_diameter_m: float = Field(..., description="管内径 m")
    equivalent_length_m: float = Field(..., description="当量长度 m")
    erosion_rate_mpy: float = Field(..., description="允许冲蚀速率 mpy")
    material_hardness_kpa: float = Field(..., description="材料硬度 kPa")
    sand_flow_rate: float = Field(..., description="砂流量")
    erosive_wear_coefficient: float = Field(..., description="冲蚀磨损系数")
    impingement_angle_coefficient: float = Field(..., description="冲击角系数")
    dimensional_correction_factor: float = Field(..., description="尺寸修正系数")
    imperial_units: bool = Field(False, description="英制双单位输出")


class SalamaVenkateshErosionCalcResponse(_CalcResponseBase):
    """Salama & Venkatesh 冲蚀速度计算结果。"""

    v_e_m_s: float = Field(..., description="冲蚀速度 m/s")
    actual_v_m_s: float = Field(..., description="实际流速 m/s")
    is_erosion_safe: bool = Field(..., description="是否安全")
    pressure_drop_per_length_kpa_m: float = Field(..., description="压降梯度 kPa/m")
    pressure_drop_total_kpa: float = Field(..., description="总压降 kPa")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class SalamaVenkateshErosionResultResponse(
    _RecordMetaResponse, SalamaVenkateshErosionCalcResponse
):
    """Salama & Venkatesh 冲蚀速度结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "salama_venkatesh_erosion_id"),
        description="salama_venkatesh_erosion_results.salama_venkatesh_erosion_id（PK）",
    )
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    rho_mix_kg_m3: float | None = Field(None, description="入参：混合密度 kg/m³")
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    equivalent_length_m: float | None = Field(None, description="入参：当量长度 m")
    erosion_rate_mpy: float | None = Field(None, description="入参：允许冲蚀速率 mpy")
    material_hardness_kpa: float | None = Field(None, description="入参：材料硬度 kPa")
    sand_flow_rate: float | None = Field(None, description="入参：砂流量")
    erosive_wear_coefficient: float | None = Field(None, description="入参：冲蚀磨损系数")
    impingement_angle_coefficient: float | None = Field(None, description="入参：冲击角系数")
    dimensional_correction_factor: float | None = Field(None, description="入参：尺寸修正系数")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class SalamaVenkateshErosionResultListResponse(BaseModel):
    """Salama & Venkatesh 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[SalamaVenkateshErosionResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 8. API 14E 管径 /pipe/api14e-pipe-size
# ---------------------------------------------------------------------------


class Api14ePipeSizeRequest(_PipePersistRequestFields):
    """API 14E 最小管径 + Turner 校核请求。"""

    mass_flow_kg_s: float = Field(..., description="质量流量 kg/s")
    rho_L_kg_m3: float = Field(..., description="液相密度 kg/m³")
    rho_V_kg_m3: float = Field(..., description="气相密度 kg/m³")
    void_fraction: float = Field(..., description="空隙率")
    c_factor: float = Field(..., description="C 因子")
    surface_tension_n_m: float = Field(0.02, description="表面张力 N/m（默认水-气 0.02）")
    imperial_units: bool = Field(False, description="英制双单位输出")


class Api14ePipeSizeCalcResponse(_CalcResponseBase):
    """API 14E 管径计算结果。"""

    d_min_m: float = Field(..., description="最小管径 m")
    v_e_m_s: float = Field(..., description="冲蚀速度 m/s")
    v_turner_m_s: float = Field(..., description="Turner 临界速度 m/s")
    is_liquid_unloading_safe: bool = Field(..., description="是否满足携液")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class Api14ePipeSizeResultResponse(_RecordMetaResponse, Api14ePipeSizeCalcResponse):
    """API 14E 管径结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api14e_pipe_size_id"),
        description="api14e_pipe_size_results.api14e_pipe_size_id（PK）",
    )
    mass_flow_kg_s: float | None = Field(None, description="入参：质量流量 kg/s")
    rho_L_kg_m3: float | None = Field(None, description="入参：液相密度 kg/m³")
    rho_V_kg_m3: float | None = Field(None, description="入参：气相密度 kg/m³")
    void_fraction: float | None = Field(None, description="入参：空隙率")
    c_factor: float | None = Field(None, description="入参：C 因子")
    surface_tension_n_m: float | None = Field(None, description="入参：表面张力 N/m")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class Api14ePipeSizeResultListResponse(BaseModel):
    """API 14E 管径结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api14ePipeSizeResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 9. API 14E 选径链 /pipe/api14e-pipe-chain
# ---------------------------------------------------------------------------


class Api14ePipeChainRequest(_PipePersistRequestFields):
    """API 14E 选径链请求。"""

    oil_flow_m3_d: float = Field(..., description="产油量 m³/d")
    gas_oil_ratio_m3_m3: float = Field(..., description="气油比 m³/m³")
    oil_specific_gravity: float = Field(..., description="原油相对密度")
    gas_specific_gravity: float = Field(..., description="气体相对密度")
    inlet_pressure_barg: float = Field(..., description="入口压力 barg")
    inlet_temperature_c: float = Field(..., description="入口温度 °C")
    gas_compressibility: float = Field(..., description="气体压缩因子")
    c_factor: float = Field(..., description="C 因子")
    nominal_size_in: str = Field(..., description="公称尺寸 in")
    schedule: str = Field(..., description="壁厚系列")
    equivalent_length_m: float = Field(..., description="当量长度 m")
    assumed_mawp_barg: float = Field(2.0, description="假定 MAWP barg")
    imperial_units: bool = Field(False, description="英制双单位输出")


class Api14ePipeChainCalcResponse(_CalcResponseBase):
    """API 14E 选径链计算结果。"""

    rho_mix_kg_m3: float = Field(..., description="混合密度 kg/m³")
    v_e_m_s: float = Field(..., description="冲蚀速度 m/s")
    d_min_mm: float = Field(..., description="最小管径 mm")
    selected_pipe_table_index: int = Field(..., description="选中管表索引")
    selected_nominal_size_in: str = Field(..., description="选中公称尺寸 in")
    selected_od_mm: float = Field(..., description="选中外径 mm")
    selected_wall_thickness_mm: float = Field(..., description="选中壁厚 mm")
    selected_id_mm: float = Field(..., description="选中内径 mm")
    selected_schedule: str = Field(..., description="选中壁厚系列")
    total_mass_flow_kg_h: float = Field(..., description="总质量流量 kg/h")
    v_inlet_m_s: float = Field(..., description="入口流速 m/s")
    v_outlet_m_s: float = Field(..., description="出口流速 m/s")
    is_erosion_safe: bool = Field(..., description="是否满足冲蚀")
    pressure_drop_per_length_bar_per_m: float = Field(..., description="压降梯度 bar/m")
    pressure_drop_total_bar: float = Field(..., description="总压降 bar")
    mawp_barg: float = Field(..., description="MAWP barg")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class Api14ePipeChainResultResponse(
    _RecordMetaResponse, Api14ePipeChainCalcResponse
):
    """API 14E 选径链结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api14e_pipe_chain_id"),
        description="api14e_pipe_chain_results.api14e_pipe_chain_id（PK）",
    )
    oil_flow_m3_d: float | None = Field(None, description="入参：产油量 m³/d")
    gas_oil_ratio_m3_m3: float | None = Field(None, description="入参：气油比 m³/m³")
    oil_specific_gravity: float | None = Field(None, description="入参：原油相对密度")
    gas_specific_gravity: float | None = Field(None, description="入参：气体相对密度")
    inlet_pressure_barg: float | None = Field(None, description="入参：入口压力 barg")
    inlet_temperature_c: float | None = Field(None, description="入参：入口温度 °C")
    gas_compressibility: float | None = Field(None, description="入参：气体压缩因子")
    c_factor: float | None = Field(None, description="入参：C 因子")
    nominal_size_in: str | None = Field(None, description="入参：公称尺寸 in")
    schedule: str | None = Field(None, description="入参：壁厚系列")
    equivalent_length_m: float | None = Field(None, description="入参：当量长度 m")
    assumed_mawp_barg: float | None = Field(None, description="入参：假定 MAWP barg")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class Api14ePipeChainResultListResponse(BaseModel):
    """API 14E 选径链结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api14ePipeChainResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 10. Beggs-Brill 持液率 /pipe/beggs-brill
# ---------------------------------------------------------------------------


class BeggsBrillRequest(_PipePersistRequestFields):
    """Beggs-Brill 持液率 + Mandhane 流型请求。"""

    v_sl_m_s: float = Field(..., description="液相表观速度 m/s")
    v_sg_m_s: float = Field(..., description="气相表观速度 m/s")
    pipe_diameter_m: float = Field(..., description="管内径 m")
    pipe_inclination_deg: float = Field(..., description="倾角 °")
    rho_L_kg_m3: float = Field(..., description="液相密度 kg/m³")
    rho_V_kg_m3: float = Field(..., description="气相密度 kg/m³")
    mu_L_pa_s: float = Field(..., description="液相粘度 Pa·s")
    mu_V_pa_s: float = Field(..., description="气相粘度 Pa·s")
    sigma_n_m: float = Field(..., description="表面张力 N/m")
    imperial_units: bool = Field(False, description="英制双单位输出")


class BeggsBrillCalcResponse(_CalcResponseBase):
    """Beggs-Brill 持液率计算结果。"""

    flow_pattern: str = Field(..., description="流型")
    h_l_theta0: float = Field(..., description="水平管持液率")
    h_l_theta: float = Field(..., description="倾角修正持液率")
    froude_number: float = Field(..., description="Froude 数")
    is_beggs_brill_valid: bool = Field(..., description="适用范围校验")
    imperial_conversion: dict[str, float] | None = Field(None, description="英制换算")
    formula_ref: dict[str, str] = Field(..., description="公式溯源")


class BeggsBrillResultResponse(_RecordMetaResponse, BeggsBrillCalcResponse):
    """Beggs-Brill 持液率结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "beggs_brill_holdup_id"),
        description="beggs_brill_holdup_results.beggs_brill_holdup_id（PK）",
    )
    v_sl_m_s: float | None = Field(None, description="入参：液相表观速度 m/s")
    v_sg_m_s: float | None = Field(None, description="入参：气相表观速度 m/s")
    pipe_diameter_m: float | None = Field(None, description="入参：管内径 m")
    pipe_inclination_deg: float | None = Field(None, description="入参：倾角 °")
    rho_L_kg_m3: float | None = Field(None, description="入参：液相密度 kg/m³")
    rho_V_kg_m3: float | None = Field(None, description="入参：气相密度 kg/m³")
    mu_L_pa_s: float | None = Field(None, description="入参：液相粘度 Pa·s")
    mu_V_pa_s: float | None = Field(None, description="入参：气相粘度 Pa·s")
    sigma_n_m: float | None = Field(None, description="入参：表面张力 N/m")
    imperial_units: bool | None = Field(None, description="入参：英制输出")


class BeggsBrillResultListResponse(BaseModel):
    """Beggs-Brill 结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[BeggsBrillResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 11. 无缝管壁厚 /pipe/wall-thickness-seamless
# ---------------------------------------------------------------------------


class WallThicknessSeamlessRequest(_PipePersistRequestFields):
    """ASME B31.3 无缝管壁厚请求。"""

    P_MPa: float = Field(..., description="设计压力 MPa")
    D_mm: float = Field(..., description="管外径 mm（须命中标准 OD 表）")
    S_MPa: float = Field(..., description="许用应力 MPa")
    E: float = Field(1.0, description="质量系数")
    Y: float = Field(0.4, description="温度系数")
    c_mm: float = Field(0.0, description="腐蚀裕度 mm")


class WallThicknessSeamlessCalcResponse(_CalcResponseBase):
    """无缝管壁厚计算结果。"""

    t_calc_mm: float = Field(..., description="计算壁厚 mm")
    t_nominal_mm: float = Field(..., description="公称壁厚 mm")
    schedule: str = Field(..., description="圆整标准 Sch")


class WallThicknessSeamlessResultResponse(
    _RecordMetaResponse, WallThicknessSeamlessCalcResponse
):
    """无缝管壁厚结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "wall_thickness_seamless_id"),
        description="wall_thickness_seamless_results.wall_thickness_seamless_id（PK）",
    )
    P_MPa: float | None = Field(None, description="入参：设计压力 MPa")
    D_mm: float | None = Field(None, description="入参：管外径 mm")
    S_MPa: float | None = Field(None, description="入参：许用应力 MPa")
    E: float | None = Field(None, description="入参：质量系数")
    Y: float | None = Field(None, description="入参：温度系数")
    c_mm: float | None = Field(None, description="入参：腐蚀裕度 mm")


class WallThicknessSeamlessResultListResponse(BaseModel):
    """无缝管壁厚结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[WallThicknessSeamlessResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 12. 焊接管壁厚 /pipe/wall-thickness-welded
# ---------------------------------------------------------------------------


class WallThicknessWeldedRequest(WallThicknessSeamlessRequest):
    """ASME B31.3 焊接管壁厚请求。"""

    W: float = Field(1.0, description="焊缝接头强度减弱系数")


class WallThicknessWeldedCalcResponse(WallThicknessSeamlessCalcResponse):
    """焊接管壁厚计算结果。"""


class WallThicknessWeldedResultResponse(_RecordMetaResponse, WallThicknessWeldedCalcResponse):
    """焊接管壁厚结果记录。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "wall_thickness_welded_id"),
        description="wall_thickness_welded_results.wall_thickness_welded_id（PK）",
    )
    P_MPa: float | None = Field(None, description="入参：设计压力 MPa")
    D_mm: float | None = Field(None, description="入参：管外径 mm")
    S_MPa: float | None = Field(None, description="入参：许用应力 MPa")
    E: float | None = Field(None, description="入参：质量系数")
    Y: float | None = Field(None, description="入参：温度系数")
    W: float | None = Field(None, description="入参：焊缝减弱系数")
    c_mm: float | None = Field(None, description="入参：腐蚀裕度 mm")


class WallThicknessWeldedResultListResponse(BaseModel):
    """焊接管壁厚结果列表。"""

    model_config = ConfigDict(extra="ignore")
    items: list[WallThicknessWeldedResultResponse] = Field(..., description="结果列表")
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")
