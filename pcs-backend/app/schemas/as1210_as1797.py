"""AS 1210 / AS 1797（WS-CA-PR-025）请求/响应模型。"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FireStandardLit = Literal["API520", "AS1210", "AS1797"]
OrientationLit = Literal["V", "H"]
ReliefPhaseLit = Literal["V", "L", "B"]
TpSensitiveLit = Literal["T", "P"]
ScenarioLit = Literal["FIRE", "TUBE_RUPTURE", "CONTROL_VALVE_FAILURE"]


class FireReliefRequest(BaseModel):
    """火灾泄放：API 520 / AS 1210 双路径输入。"""

    model_config = ConfigDict(extra="forbid")
    standard: FireStandardLit = Field(..., description="选定标准 API520 / AS1210 / AS1797")
    design_pressure_kpag: float = Field(..., description="设计压力 kPag")
    overpressure_pct: float = Field(..., ge=0, le=21, description="超压 %")
    insulation_factor: float = Field(..., ge=0, le=1, description="保温/环境系数")
    orientation: OrientationLit = Field(..., description="设备方向 V 立式 / H 卧式")
    vessel_od_mm: float = Field(..., gt=0, description="容器外径 mm")
    vessel_tt_mm: float = Field(..., gt=0, description="容器切线长 mm")
    tan_line_above_grade_mm: float = Field(..., description="下切线离地高度 mm")
    liquid_level_above_grade_mm: float = Field(..., description="液位离地高度 mm")
    k_cp_cv: float = Field(..., description="绝热指数 k=Cp/Cv")
    molecular_weight: float = Field(..., gt=0, description="分子量")
    compressibility: float = Field(..., gt=0, le=1, description="压缩因子 Z")
    wetted_vessel: bool = Field(..., description="是否润湿容器")
    api_kd: float = Field(..., gt=0, description="API 520 泄放系数 Kd")
    api_latent_heat_kj_kg: float = Field(..., gt=0, description="API 路径汽化潜热 kJ/kg")
    api_well_drained: bool = Field(..., description="API 路径是否良好排放")
    api_relief_temp_c: float = Field(..., description="API 路径泄放温度 °C")
    api_kb: float = Field(..., gt=0, description="API 路径背压修正 Kb")
    as_kd: float = Field(..., gt=0, description="AS 1210 泄放系数 Kd")
    as_latent_heat_kj_kg: float = Field(..., gt=0, description="AS 路径汽化潜热 kJ/kg")
    as_well_drained: bool = Field(..., description="AS 路径是否良好排放")
    as_relief_temp_c: float = Field(..., description="AS 路径泄放温度 °C")
    as_kb: float = Field(..., gt=0, description="AS 路径背压修正 Kb")
    hysys_relief_load_api_kg_hr: float = Field(..., description="API HYSYS 对照泄放量 kg/hr")
    hysys_relief_load_as_kg_hr: float = Field(..., description="AS HYSYS 对照泄放量 kg/hr")
    operating_temp_c: float = Field(..., description="操作温度 °C")
    operating_pressure_kpag: float = Field(..., description="操作压力 kPag")
    wall_temp_c: float = Field(..., description="壁温 °C")
    input_relief_temp_c: float | None = Field(
        default=None, description="手输泄放温度 °C；缺省由压力比推算"
    )
    shell_specific_heat_kj_m3k: float = Field(..., gt=0, description="壳体比热 kJ/m3·K")
    shell_wall_thickness_mm: float = Field(..., gt=0, description="壁厚 mm")
    gas_relief_temp_c: float = Field(..., description="气相泄放温度 °C")
    min_operating_temp_at_dp_c: float = Field(..., description="设计压力下最低操作温度 °C")
    tp_sensitive: TpSensitiveLit = Field(..., description="T 温度敏感 / P 压力敏感")
    vessel_inlet_flow_lb_s: float = Field(..., description="容器入口流量 lb/s")
    fire_kd: float = Field(..., gt=0, description="火灾泄放系数 Kd")
    fire_kb: float = Field(..., gt=0, description="火灾背压修正 Kb")


class FireReliefResponse(BaseModel):
    relieving_pressure_kpaa: float
    api_coefficient: float
    as_coefficient: float
    api_wetted_area_m2: float
    as_wetted_area_m2: float
    api_heat_absorption_kw: float
    as_heat_absorption_kw: float
    api_relief_load_kg_hr: float
    as_relief_load_kg_hr: float
    api_required_area_mm2: float
    api_area_using_hysys_mm2: float
    as_required_area_mm2: float
    as_area_using_hysys_mm2: float
    selected_relief_load_kg_hr: float
    selected_required_area_mm2: float
    selected_area_using_hysys_mm2: float
    exposed_surface_area_m2: float
    api_non_liquefied_relief_load_kg_hr: float
    api_non_liquefied_required_area_mm2: float
    as_non_liquefied_relief_load_kg_hr: float
    as_non_liquefied_required_area_mm2: float
    vessel_volume_m3: float
    gas_density_kg_m3: float
    gas_mass_kg: float
    relief_constant_per_s: float


class TubeRuptureRequest(BaseModel):
    """AS 1797 管破裂（含闪蒸两相）输入。"""

    model_config = ConfigDict(extra="forbid")
    applicable: bool = Field(..., description="是否适用 AS1210/AS1797 管破裂计算")
    phase_relieved: ReliefPhaseLit = Field(..., description="泄放相态 V / L / B（闪蒸两相）")
    high_side_operating_pressure_kpag: float = Field(..., description="高压侧操作压力 kPag")
    low_side_operating_pressure_kpag: float = Field(..., description="低压侧操作压力 kPag")
    overpressure_pct: float = Field(..., ge=0, le=25, description="超压 %")
    tube_od_mm: float = Field(..., gt=0, description="管子外径 mm")
    tube_wall_thickness_mm: float = Field(..., gt=0, description="管壁厚 mm")
    high_side_design_pressure_kpag: float = Field(..., description="高压侧设计压力 kPag")
    low_side_design_pressure_kpag: float = Field(..., description="低压侧设计压力 kPag")
    relief_temp_c: float = Field(..., description="泄放温度 °C")
    liquid_density_kg_m3: float = Field(..., gt=0, description="液体密度 kg/m3")
    k_cp_cv: float = Field(..., gt=1, description="气相绝热指数 k")
    molecular_weight: float = Field(..., gt=0, description="气相分子量")
    compressibility: float = Field(..., gt=0, le=1, description="气相压缩因子 Z")
    expansion_factor_y: float = Field(..., gt=0, description="膨胀系数 Y")
    kd: float = Field(..., gt=0, description="泄放系数 Kd")
    kb: float = Field(..., gt=0, description="背压修正 Kb")
    kv: float = Field(..., gt=0, description="粘度修正 Kv")
    flow_coefficient_c: float = Field(..., gt=0, description="流量系数 C")
    vapor_fraction_pct: float = Field(..., ge=0, le=100, description="闪蒸气相质量分数 %")
    backpressure_kpaa: float = Field(..., ge=0, description="PSV 背压 kPaa")
    liquid_full_both_sides: bool = Field(..., description="两侧是否充满液体")


class TubeRuptureResponse(BaseModel):
    relieving_pressure_kpaa: float
    high_side_critical_flow_pressure_kpaa: float
    pressure_difference_kpa: float
    calculation_type: str
    tube_inside_csa_mm2: float
    liquid_relief_rate_wl_kg_hr: float
    gas_density_kg_m3: float
    vapor_relief_rate_wv_kg_hr: float
    vapor_flowrate_kg_hr: float
    liquid_flowrate_kg_hr: float
    psv_critical_flow_pressure_kpaa: float
    psv_calculation_type: str
    relief_load_kg_hr: float
    required_area_mm2: float
    vapor_required_area_mm2: float
    liquid_required_area_mm2: float
    liquid_only_required_area_mm2: float
    vapor_only_required_area_mm2: float
    as1210_relief_valve_area_mm2: float
    rupture_disc_area_mm2: float


class CvFailureRequest(BaseModel):
    """控制阀失效 / 出口堵塞输入。"""

    model_config = ConfigDict(extra="forbid")
    upstream_valve_cv: float = Field(..., gt=0, description="上游控制阀 Cv")
    cf: float = Field(..., gt=0, description="临界流系数 Cf")
    normal_vapor_rate_kg_hr: float = Field(..., ge=0, description="正常气相流量 kg/hr")
    normal_liquid_rate_kg_hr: float = Field(..., ge=0, description="正常液相流量 kg/hr")
    liquid_vapor_pressure_kpag: float = Field(..., ge=0, description="液体蒸气压 kPag")
    liquid_critical_pressure_kpag: float = Field(..., gt=0, description="液体临界压力 kPag")
    vessel_pressure_kpag: float = Field(..., ge=0, description="上游容器压力 kPag")
    design_pressure_kpag: float = Field(..., gt=0, description="设计压力 kPag")
    overpressure_pct: float = Field(..., ge=0, le=21, description="超压 %")
    relief_temp_c: float = Field(..., description="泄放温度 °C")
    kd: float = Field(..., gt=0, description="泄放系数 Kd")
    kb: float = Field(..., gt=0, description="背压修正 Kb")
    kv: float = Field(..., gt=0, description="粘度修正 Kv")
    k_cp_cv: float = Field(..., gt=1, description="气相绝热指数 k")
    molecular_weight: float = Field(..., gt=0, description="气相分子量")
    compressibility: float = Field(..., gt=0, le=1, description="气相压缩因子 Z")
    liquid_density_kg_m3: float = Field(..., gt=0, description="液体密度 kg/m3")
    backpressure_kpaa: float = Field(..., ge=0, description="PSV 背压 kPaa")


class CvFailureResponse(BaseModel):
    relieving_pressure_kpaa: float
    api_coefficient: float
    gas_density_kg_m3: float
    vapor_valve_capacity_kg_hr: float
    liquid_valve_capacity_kg_hr: float
    psv_calculation_type: str
    vapor_specific_gravity_factor: float
    expansion_factor_y: float
    expansion_factor_correction: float
    p1_bara: float
    p2_bara: float
    delta_p_bar: float
    subcritical_threshold_bar: float
    blocked_vapor_outlet_load_kg_hr: float
    blocked_vapor_outlet_area_mm2: float
    inlet_valve_failure_liquid_load_kg_hr: float
    inlet_valve_failure_liquid_area_mm2: float
    inlet_valve_failure_vapor_load_kg_hr: float
    inlet_valve_failure_vapor_area_mm2: float
    gas_blow_by_load_kg_hr: float
    gas_blow_by_area_mm2: float


class As1210As1797Request(BaseModel):
    """WS-CA-PR-025 计算请求：按 scenario 选择对应输入块。"""

    model_config = ConfigDict(extra="forbid")
    scenario: ScenarioLit = Field(..., description="FIRE / TUBE_RUPTURE / CONTROL_VALVE_FAILURE")
    fire: FireReliefRequest | None = None
    tube_rupture: TubeRuptureRequest | None = None
    control_valve_failure: CvFailureRequest | None = None

    @model_validator(mode="after")
    def _check_scenario_block(self) -> "As1210As1797Request":
        field_by_scenario = {
            "FIRE": "fire",
            "TUBE_RUPTURE": "tube_rupture",
            "CONTROL_VALVE_FAILURE": "control_valve_failure",
        }
        expected = field_by_scenario[self.scenario]
        if getattr(self, expected) is None:
            raise ValueError(f"scenario={self.scenario} 需要提供 {expected}")
        return self


class As1210As1797Response(BaseModel):
    scenario: ScenarioLit
    fire: FireReliefResponse | None = None
    tube_rupture: TubeRuptureResponse | None = None
    control_valve_failure: CvFailureResponse | None = None


__all__ = [
    "FireStandardLit",
    "OrientationLit",
    "ReliefPhaseLit",
    "TpSensitiveLit",
    "ScenarioLit",
    "FireReliefRequest",
    "FireReliefResponse",
    "TubeRuptureRequest",
    "TubeRuptureResponse",
    "CvFailureRequest",
    "CvFailureResponse",
    "As1210As1797Request",
    "As1210As1797Response",
]
