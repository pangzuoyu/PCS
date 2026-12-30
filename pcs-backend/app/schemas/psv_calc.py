"""PSV 批 A 计算结果 Pydantic 请求/响应模型。

五个入口（每入口 POST calculate / POST results / GET results）：
- ``/psv/breathing-valve``          → `BreathingValve*`（024 normal/thermal → 呼吸阀）
- ``/psv/api2000-normal-venting``   → `Api2000NormalVenting*`
- ``/psv/api2000-wetted-area``      → `Api2000WettedArea*`
- ``/psv/api2000-emergency``        → `Api2000Emergency*`（可选 wetted_area 几何块）
- ``/psv/as1210-overpressure``      → `As1210Overpressure*`

约定：
- 请求字段名 = 服务入参 dataclass 字段名（落库用 ORM 列名，端点/persist 显式映射）；
- 响应字段名 = ORM 列名（平铺，入参列 + 结果列）；
- dict 字段全部带类型（OpenAPI 门禁裸字段基线 27）。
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

TankTypeLit = Literal["HORIZONTAL", "VERTICAL", "SPHERE"]
HeadTypeLit = Literal["FLAT", "SEMI_ELLIPSOIDAL", "TORISPHERICAL", "HEMISPHERICAL"]
Api2000ScenarioLit = Literal["NORMAL", "EMERGENCY", "FIRE", "VACUUM"]
As1210ScenarioLit = Literal["TUBE_RUPTURE", "CONTROL_VALVE_FAILURE", "FIRE_CASE"]
CvFailureModeLit = Literal["AIR_FAIL", "SIGNAL_FAIL", "POWER_FAIL"]
FireCaseStandardLit = Literal["API_521", "AS_1210", "Jet fire"]
CapacityBasisLit = Literal["relief_sizing", "fire_case", "max"]


# ---------------------------------------------------------------------------
# 公共基类
# ---------------------------------------------------------------------------


class _PsvPersistRequestFields(BaseModel):
    """落库公共字段：项目 / 工作区 / 位号 / 签审态。"""

    model_config = _REQUEST_CFG
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str = Field(
        ..., min_length=1, max_length=50, description="位号（项目内唯一）"
    )
    sign_status: str = Field("DRAFT", description="签审状态 9 态（默认 DRAFT）")


class _NormalVentingResultFields(BaseModel):
    """024 normal/thermal 结果字段（呼吸阀选型与正常通风共用）。"""

    normal_inbreathing_m3_h: float = Field(..., description="正常吸入 m³/h")
    normal_outbreathing_m3_h: float = Field(..., description="正常呼出 m³/h")
    thermal_inbreathing_m3_h: float = Field(..., description="热吸入 F34 m³/h")
    thermal_inbreathing_table_m3_h: float = Field(..., description="热吸入表值 m³/h")
    thermal_inbreathing_best_fit_m3_h: float = Field(
        ..., description="热吸入最佳拟合 m³/h"
    )
    thermal_inbreathing_selected_m3_h: float = Field(
        ..., description="热吸入选定值 m³/h"
    )
    thermal_outbreathing_m3_h: float | None = Field(
        None, description="热呼出 F36 m³/h"
    )
    thermal_outbreathing_table_m3_h: float = Field(
        ..., description="热呼出表值 m³/h"
    )
    thermal_outbreathing_selected_m3_h: float = Field(
        ..., description="热呼出选定值 m³/h"
    )
    total_normal_inbreathing_m3_h: float = Field(
        ..., description="总正常吸入 m³/h"
    )
    total_normal_outbreathing_m3_h: float = Field(
        ..., description="总正常呼出 m³/h"
    )
    total_normal_venting_m3_h: float = Field(..., description="总正常通风 m³/h")
    total_normal_venting_basis: str = Field(
        ..., description="通风控制侧（inbreathing/outbreathing）"
    )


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
# 1. 呼吸阀选型 /psv/breathing-valve
# ---------------------------------------------------------------------------


class BreathingValveRequest(_PsvPersistRequestFields):
    """呼吸阀选型请求（024 normal/thermal → API 2000 选型）。"""

    tank_capacity_m3: float = Field(..., description="储罐容量 m³")
    max_liquid_outflow_m3_h: float = Field(..., description="最大液体流出 m³/h")
    max_liquid_inflow_m3_h: float = Field(..., description="最大液体流入 m³/h")
    flash_point_above_37p8_c: bool = Field(
        True, description="闪点/沸点高于 37.8°C"
    )
    thermal_inbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热吸入 m³/h（缺省用服务默认）"
    )
    thermal_outbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热呼出 m³/h（缺省用服务默认）"
    )
    p_design_pa: float = Field(..., description="储罐设计压力 Pa")


class BreathingValveCalcResponse(_NormalVentingResultFields):
    """呼吸阀选型计算结果（只算，不落库）。"""

    venting_formula_ref: dict[str, str] = Field(..., description="024 公式溯源")
    pressure_setting_pa: float = Field(..., description="正压起跳压力 Pa")
    vacuum_setting_pa: float = Field(..., description="负压起跳压力 Pa")
    recommended_size_inches: str = Field(..., description="推荐尺寸 inches")
    inbreath_capacity_m3h: float = Field(..., description="吸气能力 m³/h")
    outbreath_capacity_m3h: float = Field(..., description="排气能力 m³/h")
    required_inbreath_m3h: float = Field(..., description="所需吸气量 m³/h")
    required_outbreath_m3h: float = Field(..., description="所需排气量 m³/h")
    capacity_sufficient: bool = Field(..., description="所选尺寸是否满足需求")
    valve_formula_ref: dict[str, str] = Field(..., description="选型公式溯源")


class BreathingValveResultResponse(_RecordMetaResponse, BreathingValveCalcResponse):
    """呼吸阀选型结果记录（POST/GET /psv/breathing-valve/results）。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "breathing_valve_id"),
        description="breathing_valve_results.breathing_valve_id（PK）",
    )
    tank_capacity_m3: float | None = Field(None, description="入参：储罐容量 m³")
    max_liquid_outflow_m3_h: float | None = Field(
        None, description="入参：最大液体流出 m³/h"
    )
    max_liquid_inflow_m3_h: float | None = Field(
        None, description="入参：最大液体流入 m³/h"
    )
    flash_point_above_37p8_c: bool | None = Field(
        None, description="入参：闪点/沸点分类"
    )
    input_thermal_inbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热吸入 m³/h"
    )
    input_thermal_outbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热呼出 m³/h"
    )
    p_design_pa: float | None = Field(None, description="入参：储罐设计压力 Pa")


class BreathingValveResultListResponse(BaseModel):
    """呼吸阀选型结果列表响应（GET /psv/breathing-valve/results）。"""

    model_config = ConfigDict(extra="ignore")
    items: list[BreathingValveResultResponse] = Field(
        ..., description="BreathingValveResult 列表"
    )
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 2. API 2000 正常/热呼吸 /psv/api2000-normal-venting
# ---------------------------------------------------------------------------


class Api2000NormalVentingRequest(_PsvPersistRequestFields):
    """API 2000 正常/热呼吸请求。"""

    tank_capacity_m3: float = Field(..., description="储罐容量 m³")
    max_liquid_outflow_m3_h: float = Field(..., description="最大液体流出 m³/h")
    max_liquid_inflow_m3_h: float = Field(..., description="最大液体流入 m³/h")
    flash_point_above_37p8_c: bool = Field(
        True, description="闪点/沸点高于 37.8°C"
    )
    thermal_inbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热吸入 m³/h（缺省用服务默认）"
    )
    thermal_outbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热呼出 m³/h（缺省用服务默认）"
    )


class Api2000NormalVentingCalcResponse(_NormalVentingResultFields):
    """API 2000 正常/热呼吸计算结果。"""

    formula_ref: dict[str, str] = Field(..., description="024 公式溯源")


class Api2000NormalVentingResultResponse(
    _RecordMetaResponse, Api2000NormalVentingCalcResponse
):
    """正常/热呼吸结果记录（POST/GET /psv/api2000-normal-venting/results）。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api2000_normal_venting_id"),
        description="api2000_normal_venting_results.api2000_normal_venting_id（PK）",
    )
    tank_capacity_m3: float | None = Field(None, description="入参：储罐容量 m³")
    max_liquid_outflow_m3_h: float | None = Field(
        None, description="入参：最大液体流出 m³/h"
    )
    max_liquid_inflow_m3_h: float | None = Field(
        None, description="入参：最大液体流入 m³/h"
    )
    flash_point_above_37p8_c: bool | None = Field(
        None, description="入参：闪点/沸点分类"
    )
    input_thermal_inbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热吸入 m³/h"
    )
    input_thermal_outbreathing_selected_m3_h: float | None = Field(
        None, description="入参：选定热呼出 m³/h"
    )


class Api2000NormalVentingResultListResponse(BaseModel):
    """正常/热呼吸结果列表响应。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api2000NormalVentingResultResponse] = Field(
        ..., description="Api2000NormalVentingResult 列表"
    )
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 3. API 2000 润湿面积 /psv/api2000-wetted-area
# ---------------------------------------------------------------------------


class Api2000WettedAreaBlock(BaseModel):
    """润湿面积几何块（wetted-area 请求；emergency 请求可选嵌套）。"""

    model_config = _REQUEST_CFG
    tank_type: TankTypeLit = Field(..., description="储罐型式")
    diameter_mm: float = Field(..., description="直径 mm")
    shell_length_mm: float = Field(..., description="筒体长度 mm")
    elevation_mm: float = Field(0.0, description="安装标高 mm")
    head_type: HeadTypeLit = Field("FLAT", description="封头型式")
    base_exposed_pct: float = Field(0.0, description="底部暴露百分比")


class Api2000WettedAreaRequest(_PsvPersistRequestFields):
    """API 2000 润湿面积请求。"""

    tank_type: TankTypeLit = Field(..., description="储罐型式")
    diameter_mm: float = Field(..., description="直径 mm")
    shell_length_mm: float = Field(..., description="筒体长度 mm")
    elevation_mm: float = Field(0.0, description="安装标高 mm")
    head_type: HeadTypeLit = Field("FLAT", description="封头型式")
    base_exposed_pct: float = Field(0.0, description="底部暴露百分比")


class Api2000WettedAreaCalcResponse(BaseModel):
    """API 2000 润湿面积计算结果。"""

    wetted_area_m2: float = Field(..., description="润湿面积 m²")
    shell_wetted_area_m2: float | None = Field(
        None, description="筒体润湿面积 m²"
    )
    head_wetted_area_m2: float | None = Field(None, description="封头润湿面积 m²")
    wetted_to_9140_m2: float | None = Field(
        None, description="液位至 9.14 m 润湿面积 m²"
    )
    total_75pct_m2: float | None = Field(None, description="75% 总量 m²")
    sphere_55pct_m2: float | None = Field(None, description="球罐 55% m²")
    method: str = Field(..., description="计算方法")
    formula_ref: dict[str, str] = Field(..., description="润湿面积公式溯源")


class Api2000WettedAreaResultResponse(
    _RecordMetaResponse, Api2000WettedAreaCalcResponse
):
    """润湿面积结果记录（POST/GET /psv/api2000-wetted-area/results）。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api2000_wetted_area_id"),
        description="api2000_wetted_area_results.api2000_wetted_area_id（PK）",
    )
    tank_type: str | None = Field(None, description="入参：储罐型式")
    diameter_mm: float | None = Field(None, description="入参：直径 mm")
    shell_length_mm: float | None = Field(None, description="入参：筒体长度 mm")
    elevation_mm: float | None = Field(None, description="入参：安装标高 mm")
    head_type: str | None = Field(None, description="入参：封头型式")
    base_exposed_pct: float | None = Field(
        None, description="入参：底部暴露百分比"
    )


class Api2000WettedAreaResultListResponse(BaseModel):
    """润湿面积结果列表响应。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api2000WettedAreaResultResponse] = Field(
        ..., description="Api2000WettedAreaResult 列表"
    )
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 4. API 2000 紧急泄放 /psv/api2000-emergency
# ---------------------------------------------------------------------------


class Api2000EmergencyRequest(_PsvPersistRequestFields):
    """API 2000 紧急泄放请求。

    ``wetted_area`` 几何块可选：有则先算润湿面积再算泄放（组合入口）；
    无则走原 ``calc_api2000_relief_capacity``，此时 ``relief_wetted_area_m2`` 必填。
    """

    tank_volume_m3: float = Field(..., description="储罐容积 m³")
    relief_wetted_area_m2: float | None = Field(
        None, description="手填润湿面积 m²（wetted_area 块缺省时必填）"
    )
    design_pressure_kpa: float = Field(..., description="设计压力 kPa")
    vacuum_pressure_kpa: float = Field(..., description="真空压力 kPa")
    fire_heat_input_w: float | None = Field(None, description="火灾热输入 W")
    environment_factor: float = Field(1.0, description="环境系数 F")
    scenario: Api2000ScenarioLit = Field("FIRE", description="工况")
    imperial_units: bool = Field(False, description="是否英制输出")
    latent_heat_kj_kg: float | None = Field(None, description="汽化潜热 kJ/kg")
    relieving_temp_c: float | None = Field(None, description="泄放温度 °C")
    molecular_weight_g_mol: float | None = Field(None, description="分子量 g/mol")
    wetted_area: Api2000WettedAreaBlock | None = Field(
        None, description="润湿面积几何块（可选）"
    )


class Api2000EmergencyCalcResponse(BaseModel):
    """API 2000 紧急泄放计算结果（wetted_area 块缺省时 geometry 结果字段为 None）。"""

    wetted_area_m2: float | None = Field(None, description="几何块润湿面积 m²")
    shell_wetted_area_m2: float | None = Field(
        None, description="筒体润湿面积 m²"
    )
    head_wetted_area_m2: float | None = Field(None, description="封头润湿面积 m²")
    wetted_to_9140_m2: float | None = Field(
        None, description="液位至 9.14 m 润湿面积 m²"
    )
    total_75pct_m2: float | None = Field(None, description="75% 总量 m²")
    sphere_55pct_m2: float | None = Field(None, description="球罐 55% m²")
    wetted_area_method: str | None = Field(None, description="润湿面积计算方法")
    wetted_area_formula_ref: dict[str, str] | None = Field(
        None, description="润湿面积公式溯源"
    )
    required_relief_rate_w: float = Field(..., description="所需泄放量 W")
    required_relief_rate_m3_h: float = Field(
        ..., description="所需泄放体积流量 m³/h"
    )
    air_equivalent_nm3_h: float | None = Field(
        None, description="空气当量 Nm³/h"
    )
    scenario_used: str = Field(..., description="实际工况")
    formula_used: str = Field(..., description="实际公式标识")
    imperial_conversion: dict[str, float] | None = Field(
        None, description="英制换算输出"
    )
    relief_formula_ref: dict[str, str] = Field(..., description="泄放公式溯源")


class Api2000EmergencyResultResponse(
    _RecordMetaResponse, Api2000EmergencyCalcResponse
):
    """紧急泄放结果记录（POST/GET /psv/api2000-emergency/results）。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "api2000_emergency_id"),
        description="api2000_emergency_results.api2000_emergency_id（PK）",
    )
    tank_type: str | None = Field(None, description="入参：储罐型式")
    diameter_mm: float | None = Field(None, description="入参：直径 mm")
    shell_length_mm: float | None = Field(None, description="入参：筒体长度 mm")
    elevation_mm: float | None = Field(None, description="入参：安装标高 mm")
    head_type: str | None = Field(None, description="入参：封头型式")
    base_exposed_pct: float | None = Field(
        None, description="入参：底部暴露百分比"
    )
    tank_volume_m3: float | None = Field(None, description="入参：储罐容积 m³")
    relief_wetted_area_m2: float | None = Field(
        None, description="入参：泄放计算用润湿面积 m²"
    )
    design_pressure_kpa: float | None = Field(
        None, description="入参：设计压力 kPa"
    )
    vacuum_pressure_kpa: float | None = Field(
        None, description="入参：真空压力 kPa"
    )
    fire_heat_input_w: float | None = Field(None, description="入参：火灾热输入 W")
    environment_factor: float | None = Field(None, description="入参：环境系数 F")
    scenario: str | None = Field(None, description="入参：工况")
    imperial_units: bool | None = Field(None, description="入参：是否英制输出")
    latent_heat_kj_kg: float | None = Field(None, description="入参：汽化潜热 kJ/kg")
    relieving_temp_c: float | None = Field(None, description="入参：泄放温度 °C")
    molecular_weight_g_mol: float | None = Field(
        None, description="入参：分子量 g/mol"
    )


class Api2000EmergencyResultListResponse(BaseModel):
    """紧急泄放结果列表响应。"""

    model_config = ConfigDict(extra="ignore")
    items: list[Api2000EmergencyResultResponse] = Field(
        ..., description="Api2000EmergencyResult 列表"
    )
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


# ---------------------------------------------------------------------------
# 5. AS 1210/1797 超压 /psv/as1210-overpressure
# ---------------------------------------------------------------------------


class As1210OverpressureRequest(_PsvPersistRequestFields):
    """AS 1210/1797 超压计算请求（sizing + 火灾工况 + 容量口径三选一）。"""

    # sizing 入参
    relief_mawp_kpa: float = Field(..., description="MAWP kPa")
    relief_tube_rupture_mass_kg_s: float = Field(
        ..., description="管破裂泄放质量流量 kg/s"
    )
    relief_control_valve_failure_mode: CvFailureModeLit = Field(
        ..., description="控制阀失效模式"
    )
    relief_fire_case_wetted_area_m2: float = Field(
        ..., description="火灾工况润湿面积 m²（sizing）"
    )
    relief_as1210_pressure_factor: float = Field(..., description="AS 1210 压力因子")
    relief_scenario: As1210ScenarioLit = Field(..., description="sizing 工况")
    relief_environment_factor: float = Field(1.0, description="sizing 环境系数")
    relief_delta_h_vap_kj_kg: float = Field(2260.0, description="sizing 汽化潜热 kJ/kg")
    relief_use_xls_convention: bool = Field(False, description="sizing XLS 约定")
    relief_fire_case_coefficient: float = Field(43192.0, description="sizing 火况系数")
    relief_fire_case_exponent: float = Field(0.82, description="sizing 火况指数")
    relief_fire_case_standard: FireCaseStandardLit = Field(
        "API_521", description="sizing 火况标准"
    )
    relief_imperial_units: bool = Field(False, description="sizing 英制输出")
    # 火灾工况入参
    fire_wetted_area_m2: float = Field(0.0, description="火况润湿面积 m²")
    fire_latent_heat_kj_kg: float = Field(0.0, description="火况汽化潜热 kJ/kg")
    fire_environment_factor_F: float = Field(1.0, description="火况环境系数 F")
    fire_case_standard: FireCaseStandardLit = Field(
        "API_521", description="火况标准"
    )
    fire_m_gas_stored_kg: float = Field(0.0, description="气体储罐质量 kg")
    fire_c_w_kj_per_m3_k: float = Field(0.0, description="壁面体积热容 kJ/(m³·K)")
    fire_t_wall_m: float = Field(0.0, description="壁厚 m")
    fire_t_o_k: float = Field(0.0, description="设计温度 K")
    fire_t_r_k: float = Field(0.0, description="泄放温度 K")
    fire_m_p_prime_kg_s: float = Field(0.0, description="其他泄放流量 kg/s")
    # 容量口径
    capacity_basis: CapacityBasisLit = Field(
        "max", description="容量口径：relief_sizing / fire_case / max"
    )


class As1210OverpressureCalcResponse(BaseModel):
    """AS 1210/1797 超压计算结果（sizing + 火灾工况 + 所选容量）。"""

    relief_required_set_pressure_kpa: float = Field(..., description="设定压力 kPa")
    relief_required_relief_capacity_kg_s: float = Field(
        ..., description="sizing 所需泄放容量 kg/s"
    )
    relief_as_standard: str = Field(..., description="适用标准条款")
    relief_pressure_factor: float = Field(..., description="实际压力因子")
    relief_imperial_conversion: dict[str, float] | None = Field(
        None, description="sizing 英制换算输出"
    )
    relief_formula_ref: dict[str, str | float | bool | None] = Field(
        ..., description="sizing 公式溯源"
    )
    fire_case_required_mass_flow_kg_s: float = Field(
        ..., description="火况所需质量流量 kg/s"
    )
    fire_case_formula_ref: dict[str, str | float | bool | None] = Field(
        ..., description="火况公式溯源"
    )
    capacity_basis: str = Field(..., description="容量口径")
    selected_capacity_kg_s: float = Field(..., description="所选泄放容量 kg/s")


class As1210OverpressureResultResponse(
    _RecordMetaResponse, As1210OverpressureCalcResponse
):
    """超压结果记录（POST/GET /psv/as1210-overpressure/results）。"""

    id: uuid.UUID = Field(
        ...,
        validation_alias=AliasChoices("id", "as1210_overpressure_id"),
        description="as1210_overpressure_results.as1210_overpressure_id（PK）",
    )
    relief_mawp_kpa: float | None = Field(None, description="入参：MAWP kPa")
    relief_tube_rupture_mass_kg_s: float | None = Field(
        None, description="入参：管破裂质量流量 kg/s"
    )
    relief_control_valve_failure_mode: str | None = Field(
        None, description="入参：控制阀失效模式"
    )
    relief_fire_case_wetted_area_m2: float | None = Field(
        None, description="入参：火灾工况润湿面积 m²（sizing）"
    )
    relief_as1210_pressure_factor: float | None = Field(
        None, description="入参：AS 1210 压力因子"
    )
    relief_scenario: str | None = Field(None, description="入参：sizing 工况")
    relief_environment_factor: float | None = Field(
        None, description="入参：sizing 环境系数"
    )
    relief_delta_h_vap_kj_kg: float | None = Field(
        None, description="入参：sizing 汽化潜热 kJ/kg"
    )
    relief_use_xls_convention: bool | None = Field(
        None, description="入参：sizing XLS 约定"
    )
    relief_fire_case_coefficient: float | None = Field(
        None, description="入参：sizing 火况系数"
    )
    relief_fire_case_exponent: float | None = Field(
        None, description="入参：sizing 火况指数"
    )
    relief_fire_case_standard: str | None = Field(
        None, description="入参：sizing 火况标准"
    )
    relief_imperial_units: bool | None = Field(
        None, description="入参：sizing 英制输出"
    )
    fire_wetted_area_m2: float | None = Field(
        None, description="入参：火况润湿面积 m²"
    )
    fire_latent_heat_kj_kg: float | None = Field(
        None, description="入参：火况汽化潜热 kJ/kg"
    )
    fire_environment_factor_F: float | None = Field(
        None, description="入参：火况环境系数 F"
    )
    fire_case_standard: str | None = Field(None, description="入参：火况标准")
    fire_m_gas_stored_kg: float | None = Field(
        None, description="入参：气体储罐质量 kg"
    )
    fire_c_w_kj_per_m3_k: float | None = Field(
        None, description="入参：壁面体积热容 kJ/(m³·K)"
    )
    fire_t_wall_m: float | None = Field(None, description="入参：壁厚 m")
    fire_t_o_k: float | None = Field(None, description="入参：设计温度 K")
    fire_t_r_k: float | None = Field(None, description="入参：泄放温度 K")
    fire_m_p_prime_kg_s: float | None = Field(
        None, description="入参：其他泄放流量 kg/s"
    )


class As1210OverpressureResultListResponse(BaseModel):
    """超压结果列表响应。"""

    model_config = ConfigDict(extra="ignore")
    items: list[As1210OverpressureResultResponse] = Field(
        ..., description="As1210OverpressureResult 列表"
    )
    total: int = Field(..., description="命中条数")
    skip: int = Field(..., description="分页偏移")
    limit: int = Field(..., description="分页上限")


__all__ = [
    "Api2000EmergencyCalcResponse",
    "Api2000EmergencyRequest",
    "Api2000EmergencyResultListResponse",
    "Api2000EmergencyResultResponse",
    "Api2000NormalVentingCalcResponse",
    "Api2000NormalVentingRequest",
    "Api2000NormalVentingResultListResponse",
    "Api2000NormalVentingResultResponse",
    "Api2000WettedAreaBlock",
    "Api2000WettedAreaCalcResponse",
    "Api2000WettedAreaRequest",
    "Api2000WettedAreaResultListResponse",
    "Api2000WettedAreaResultResponse",
    "As1210OverpressureCalcResponse",
    "As1210OverpressureRequest",
    "As1210OverpressureResultListResponse",
    "As1210OverpressureResultResponse",
    "BreathingValveCalcResponse",
    "BreathingValveRequest",
    "BreathingValveResultListResponse",
    "BreathingValveResultResponse",
]
