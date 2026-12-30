"""A6 计算链结果载荷 schema（`TODO-039` / `TODO-355`）。

6 个响应里的 `result` 字段此前是 `dict[str, Any]` ⇒ OpenAPI 裸 object ⇒
前端拿不到结构。字段集来自各服务层实际返回的 dataclass / dict，不是猜的。

响应结果本身不落库（落库的是各 ORM 行），`extra="allow"` 只用于兼容后续
新增字段时旧契约不拒。
"""
from __future__ import annotations

from pydantic import Field

from app.schemas.payload_base import PayloadBase, none_is_absent

# ───────────────────────────── PUMP · /pump/calc-chain ─────────────────────────────


class PumpSelectionPayload(PayloadBase):
    pump_type: str
    api610_type: str
    specific_speed_ns: float
    specific_speed_class: str
    selected_speed_rpm: float
    estimated_power_kw: float
    estimated_efficiency: float
    operating_point: list[float]
    confidence: str
    check_result: str
    check_result_reason: str | None


class NPSHaPayload(PayloadBase):
    npsha_m: float
    h_friction_m: float
    h_fittings_m: float
    h_elevation_m: float
    suction_confidence: str
    flow_regime_summary: dict[str, int]
    check_result: str
    check_result_reason: str | None
    margin_m: float | None = None
    margin_pct: float | None = None


class PumpCurveInterpPayload(PayloadBase):
    flow_m3_s: float
    head_m: float
    efficiency: float
    npshr_m: float
    is_rated_point: bool
    distance_from_rated_pct: float


class PumpSystemResultPayload(PayloadBase):
    discharge_dn: int
    discharge_inner_diameter_mm: float
    discharge_required_diameter_mm: float
    discharge_velocity_m_s: float
    target_velocity_m_s: float
    suction_static_head_m: float
    discharge_static_head_m: float
    suction_line_dp_kpa: float
    suction_pressure_kpa: float
    discharge_line_dp_kpa: float
    discharge_equipment_dp_kpa: float
    discharge_flow_element_dp_kpa: float
    discharge_non_valve_dp_kpa: float
    control_valve_pressure_share: float
    control_valve_dp_kpa: float
    control_valve_kv: float
    discharge_pressure_kpa: float
    differential_pressure_kpa: float
    net_head_m: float
    design_margin_head_pct: float
    design_head_m: float


class PumpChainResultPayload(PayloadBase):
    selection: PumpSelectionPayload
    npsha: NPSHaPayload
    operating_point: PumpCurveInterpPayload
    margin_m: float
    margin_pct: float
    deviation_from_rated_pct: float
    overall_confidence: str
    overall_check_result: str
    overall_check_result_reason: str | None
    suction_chain: PipeChainResultPayload | None = None
    discharge_chain: PipeChainResultPayload | None = None
    system: PumpSystemResultPayload | None = None


# ───────────────────────────── PIPE · /pipe/calc-chain ─────────────────────────────


class PipeChainResultPayload(PayloadBase):
    total_dp_pa: float
    total_length_m: float
    total_K: float
    dp_per_segment_pa: list[float]
    need_two_phase: bool
    velocity_m_s: float
    reynolds: float
    friction_factor: float
    flow_pattern: str | None
    outlet_pressure_pa: float
    pressure_gradient_kpa_m: float
    flow_regimes: list[str]
    check_result: str
    check_result_reason: str | None
    confidence: str


# ───────────────────────────── FLASH · /flash/calculate ─────────────────────────────


class FlashCalculateResultPayload(PayloadBase):
    """PT/PH/PS/SATURATION 四种结果形状的并集（未出现的键不输出）。"""

    vapor_fraction: float | None = Field(default=None, exclude_if=none_is_absent)
    y_vapor: list[float] | None = Field(default=None, exclude_if=none_is_absent)
    x_liquid: list[float] | None = Field(default=None, exclude_if=none_is_absent)
    P_Pa: float | None = Field(default=None, exclude_if=none_is_absent)
    other_var: float | None = Field(default=None, exclude_if=none_is_absent)
    h_fg_J_per_kg: float | None = Field(default=None, exclude_if=none_is_absent)
    T_sat_K: float | None = Field(default=None, exclude_if=none_is_absent)
    P_sat_Pa: float | None = Field(default=None, exclude_if=none_is_absent)
    enthalpy: float | None = Field(default=None, exclude_if=none_is_absent)
    entropy: float | None = Field(default=None, exclude_if=none_is_absent)


# ───────────────────────────── PSV · /psv/calculate ─────────────────────────────


class PsvFormulaRefPayload(PayloadBase):
    standard: str
    version: str
    clause: str


class PsvReliefCasePayload(PayloadBase):
    scenario: str
    relief_mass_flow_kgs: float
    relief_volume_flow_m3s: float
    formula_ref: PsvFormulaRefPayload


class PsvAggregatePayload(PayloadBase):
    max_relief_mass_flow_kgs: float
    max_relief_volume_flow_m3s: float
    dominant_scenario: str
    case_count: int


class PsvReliefAreaPayload(PayloadBase):
    area_required_m2: float
    orifice_diameter_m: float
    phase: str
    orifice_table_status: str
    formula_ref: PsvFormulaRefPayload


class PsvOrificePayload(PayloadBase):
    selected_size: str
    actual_area_m2: float
    required_area_m2: float
    oversize_ratio: float
    oversize_warning: str | None
    formula_ref: PsvFormulaRefPayload


class PsvFormulaRefsPayload(PayloadBase):
    fire_case_or_other: PsvFormulaRefPayload
    relief_area: PsvFormulaRefPayload
    orifice: PsvFormulaRefPayload
    dominant_scenario: str


class PsvLineSectionPayload(PayloadBase):
    side: str
    size: str
    diameter_m: float
    length_m: float
    fittings_k: float
    flow_rate_m3s: float
    fluid_density_kg_m3: float
    fluid_viscosity_pa_s: float
    limit_pct: float
    dp_friction_pa: float | None = None
    dp_fittings_pa: float | None = None
    dp_total_pa: float | None = None
    dp_total_kpa: float | None = None
    dp_pct_of_set: float | None = None
    built_up_backpressure_pct: float | None = None
    friction_factor: float | None = None
    reynolds: float | None = None
    flow_regime: str | None = None
    confidence: str | None = None
    need_two_phase: bool | None = None
    check_result: str
    warnings: list[str]


class PsvLinePressureDropParamsPayload(PayloadBase):
    inlet_length_m: float
    outlet_length_m: float
    inlet_fittings_k: float
    outlet_fittings_k: float
    roughness_m: float


class PsvLinePressureDropPayload(PayloadBase):
    source: str
    standard: str
    fluid_phase: str
    inlet: PsvLineSectionPayload
    outlet: PsvLineSectionPayload
    params: PsvLinePressureDropParamsPayload
    warnings: list[str]
    check_result: str


class PsvSelectionRecommendationPayload(PayloadBase):
    """HG/T 20570.2 资料 3.1–3.8 安全阀选型建议 / 校验条目。"""

    rule_id: str
    title: str
    applicable: bool
    required: bool
    satisfied: bool | None
    message: str
    suggested_lift_type: str | None = Field(default=None, exclude_if=none_is_absent)
    suggested_has_lever: bool | None = Field(default=None, exclude_if=none_is_absent)
    suggested_has_radiator: bool | None = Field(default=None, exclude_if=none_is_absent)
    suggested_bonnet_type: str | None = Field(default=None, exclude_if=none_is_absent)
    suggested_valve_type: str | None = Field(default=None, exclude_if=none_is_absent)
    suggested_backup_valve: bool | None = Field(default=None, exclude_if=none_is_absent)
    suggested_rupture_disc_position: str | None = Field(
        default=None, exclude_if=none_is_absent
    )


class PsvCalculateResultPayload(PayloadBase):
    relief_scenario: str
    relief_case: PsvReliefCasePayload
    aggregate: PsvAggregatePayload
    relief_area: PsvReliefAreaPayload
    orifice: PsvOrificePayload
    set_pressure_pa: float
    blowdown_fraction: float
    inlet_size: str
    outlet_size: str
    inlet_size_source: str
    outlet_size_source: str
    line_pressure_drop: PsvLinePressureDropPayload
    standard_profile_code: str
    standard_version: str
    standard_refs_json: dict[str, PsvFormulaRefPayload]
    formula_ref_json: PsvFormulaRefsPayload
    valve_type: str
    body_material: str
    bellows_material: str | None
    flange_class: str
    back_pressure_type: str
    back_pressure_pct: float
    overpressure_pct: float
    kb_factor: float
    kb_source: str | None
    valve_brand: str | None
    cdtp_applied: bool
    cdtp_set_pressure_pa: float | None
    rupture_disc_position: str
    rupture_disc_kc: float | None
    fire_protection: bool
    candidates: list[str]
    lift_type: str | None = Field(default=None, exclude_if=none_is_absent)
    has_lever: bool | None = Field(default=None, exclude_if=none_is_absent)
    has_radiator: bool | None = Field(default=None, exclude_if=none_is_absent)
    bonnet_type: str | None = Field(default=None, exclude_if=none_is_absent)
    selection_recommendations: list[PsvSelectionRecommendationPayload] = Field(
        default_factory=list
    )
    warnings: list[str]


# ───────────────────────────── SEP_EQUIP · /sep-equip/calculate ─────────────────────────────


class CycloneResultPayload(PayloadBase):
    D_cylinder_m: float
    inlet_width_m: float
    inlet_height_m: float
    pressure_drop_pa: float
    efficiency_pct: float | None
    method: str


class MistEliminatorResultPayload(PayloadBase):
    pad_area_m2: float
    pad_thickness_mm: float
    pressure_drop_pa: float
    K_factor_ms: float
    velocity_check_ok: bool


class GravitySeparatorResultPayload(PayloadBase):
    settling_velocity_ms: float
    re_particle: float
    region: str
    chamber_length_m: float
    chamber_width_m: float
    separator_type: str


SepEquipCalculateResult = (
    CycloneResultPayload | MistEliminatorResultPayload | GravitySeparatorResultPayload
)


# ───────────────────────────── VESSEL · /vessel/calculate ─────────────────────────────


class VesselSizingPayload(PayloadBase):
    V_max_ms: float
    D_min_m: float
    liquid_volume_m3: float
    vessel_type: str
    K_factor_ms: float
    residence_time_min: float
    check_result: str
    confidence: str


class VesselHydraulicsPayload(PayloadBase):
    empty_time_s: float
    overflow_ok: bool
    level_volume_curve_json: str
    vent_capacity_m3_s: float
    applicable_orientation: str


class TwoPhaseSeparatorSizingPayload(PayloadBase):
    oil_vol_rate_bbl_d: float
    water_vol_rate_bbl_d: float
    gas_vol_rate_mmscfd: float
    gas_vol_rate_std_mmscfd: float
    mixed_density_kg_m3: float
    vmax_m_s: float
    csa_min_m2: float
    csa_actual_m2: float
    nozzle_inlet_min_id_m: float
    nozzle_outlet_min_id_m: float
    control_height_m: float
    control_volume_m3: float
    residence_time_s: float
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]


class VesselCalculateResultPayload(PayloadBase):
    sizing: VesselSizingPayload
    hydraulics: VesselHydraulicsPayload
    sizing_spec: TwoPhaseSeparatorSizingPayload | None
