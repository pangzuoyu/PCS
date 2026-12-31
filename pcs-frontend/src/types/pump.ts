/**
 * PUMP 模块类型（P45-3-7 / Task 34，按详细计算表补充输入项）。
 *
 * 输入：基础信息（设备位号/用途/介质/Duty/物性/设计流量裕量）
 *     + 泵规格（泵类型/中心线标高/转速/吸入叶轮形式/NPSH 裕量/扬程裕量）
 *     + 吸入口（容器压力/液位/管径/管道长度/管件当量长度/可选管道号）
 *     + 排出口（容器压力/静扬程/液位标高/管径/管道长度/管件/设备与流量元件压降）
 *     + 流量（normal/min/design）+ 效率（泵/电机）+ 控制阀压降
 * 输出：流量 / 吸入口与排出口压力扬程 / NPSH / 扬程 / 功率 / 设计压力 /
 *     控制阀 Kv / 当量长度 / 压降分段。
 */

export interface PumpGeneral {
  equipment_number: string;
  service: string;
  fluid_pumped: string;
  /** 兼容字段：Duty 由正常 / 最小 / 最大三工况核算结果展示，不再作为单值输入。 */
  duty: string;
  fluid_temperature_c: number;
  max_temperature_c: number;
  viscosity_cp: number;
  density_kg_m3: number;
  vapour_pressure_kpa: number;
  normal_mass_flow_kg_h: number;
  design_margin_flow_pct: number;
  /** 额定流量系数（额定流量 / 正常流量，样本默认 1.1） */
  rated_flow_factor?: number;
  /** 最小流量系数（最小流量 / 正常流量，样本默认 0.5） */
  min_flow_factor?: number;
  /** 动粘度修正系数（高粘度修正用） */
  viscosity_correction_factor?: number;
}

export interface PumpSpecs {
  pump_type: 'CENTRIFUGAL' | 'MIXED_FLOW' | 'AXIAL' | 'RECIPROCATING' | 'POSITIVE_DISPLACEMENT';
  centre_line_elevation_m: number;
  speed_rpm: number;
  suction_impeller_type: 'SINGLE_SUCTION' | 'DOUBLE_SUCTION';
  npsh_design_margin_m: number;
  required_npsh_m: number;
  design_margin_head_pct: number;
  api610_type?: string;
  max_allowable_installation_height_m?: number;
  motor_model?: string;
  motor_rated_power_kw?: number;
  motor_voltage_v?: number;
  annual_operating_hours?: number;
  working_standby?: string;
  design_pressure_mpa?: number;
}

export interface PumpSuction {
  vessel_pressure_mpa: number;
  /** 吸入液位标高（m，相对基准）；与泵中心线标高相减得静吸入高度。 */
  liquid_level_m: number;
  pipe_dn: number;
  fittings_json: Record<string, number>;
  /** 可选：从管道计算模块（管道一览）选取的管道号。 */
  pipe_no?: string;
  pipe_length_m?: number;
  fittings_equivalent_length_m?: number;
  equipment_dp_kpa?: number;
  /** 管件规格/类型/数量（后端按 K 计算局部阻力） */
  fittings?: import('../utils/fittings').FittingRow[];
  roughness_mm?: number;
  /** 入口过滤器/设备分项压降 (kPa) */
  strainer_dp_kpa?: number;
}

/** 泵排出口条件：容器压力/液位/长度/管件/设备压降；DN 与净扬程由计算得出。 */
export interface PumpDischarge {
  vessel_pressure_mpa: number;
  /** @deprecated 计算得出；兼容旧输入保留可选 */
  static_head_m?: number;
  /** 计算得出（管径选型）；兼容旧数据保留可选 */
  pipe_dn?: number;
  fittings_json: Record<string, number>;
  /** 可选：从管道计算模块（管道一览）选取的管道号。 */
  pipe_no?: string;
  /** 排出液位标高（m，相对基准）；据此计算静扬程。 */
  liquid_level_elevation_m?: number;
  pipe_length_m?: number;
  fittings_equivalent_length_m?: number;
  equipment_dp_kpa?: number;
  flow_element_dp_kpa?: number;
  fittings?: import('../utils/fittings').FittingRow[];
  roughness_mm?: number;
  /** 样本分项压降：加热炉/容器/换热器/空冷器/蒸汽发生器/混合设备/过滤设备/孔板/流量计/调节阀 (kPa) */
  equipment_dp_items?: Record<string, number>;
}

/** 泵厂家性能曲线输入（对应样本曲线压头/效率/NPSHr 段）。 */
export interface PumpCurveInput {
  rated_flow_m3_h: number;
  rated_head_m: number;
  rated_efficiency: number;
  npshr_m: number;
  shutoff_head_m: number;
}

/** 后端 PumpChainResult 关键字段（透明展示）。 */
export interface PumpBackendResult {
  selection?: {
    pump_type?: string;
    api610_type?: string;
    specific_speed_ns?: number;
    specific_speed_class?: string;
    selected_speed_rpm?: number;
    estimated_power_kw?: number;
    estimated_efficiency?: number;
    operating_point?: [number, number] | number[];
    confidence?: string;
    check_result?: string;
    check_result_reason?: string | null;
  };
  npsha?: {
    npsha_m?: number;
    h_friction_m?: number;
    h_fittings_m?: number;
    h_elevation_m?: number;
    margin_m?: number;
    margin_pct?: number;
    check_result?: string;
    check_result_reason?: string | null;
  };
  operating_point?: {
    flow_m3_s?: number;
    head_m?: number;
    efficiency?: number;
    npshr_m?: number;
    distance_from_rated_pct?: number;
  };
  margin_m?: number;
  margin_pct?: number;
  deviation_from_rated_pct?: number;
  overall_confidence?: string;
  overall_check_result?: string;
  overall_check_result_reason?: string | null;
  suction_chain?: PumpChainLite;
  discharge_chain?: PumpChainLite;
  system?: PumpSystemBackendResult;
}

/** 后端排出口系统计算结果（管径/阀压降/净扬程）。 */
export interface PumpSystemBackendResult {
  discharge_dn?: number;
  discharge_inner_diameter_mm?: number;
  discharge_required_diameter_mm?: number;
  discharge_velocity_m_s?: number;
  target_velocity_m_s?: number;
  suction_static_head_m?: number;
  discharge_static_head_m?: number;
  suction_line_dp_kpa?: number;
  suction_pressure_kpa?: number;
  discharge_line_dp_kpa?: number;
  discharge_equipment_dp_kpa?: number;
  discharge_flow_element_dp_kpa?: number;
  discharge_non_valve_dp_kpa?: number;
  control_valve_pressure_share?: number;
  control_valve_dp_kpa?: number;
  control_valve_kv?: number;
  discharge_pressure_kpa?: number;
  differential_pressure_kpa?: number;
  net_head_m?: number;
  design_margin_head_pct?: number;
  design_head_m?: number;
}

export interface PumpChainLite {
  total_dp_pa?: number;
  total_length_m?: number;
  total_K?: number;
  dp_per_segment_pa?: number[];
  need_two_phase?: boolean;
  velocity_m_s?: number;
  reynolds?: number;
  friction_factor?: number;
  flow_pattern?: string | null;
  outlet_pressure_pa?: number;
  pressure_gradient_kpa_m?: number;
  flow_regimes?: string[];
  check_result?: string;
  check_result_reason?: string | null;
  confidence?: string;
}

/** 泵流量三档：normal 正常工况 / min 最小工况 / design 设计工况（m³/h）。 */
export interface PumpFlow {
  normal: number;
  min: number;
  design: number;
}

/** 泵效率：pump 泵本体效率 + motor 电机效率（0~1 小数）。 */
export interface PumpEfficiency {
  pump: number;
  motor: number;
}

/** 泵计算入参：源流 ID + 基础信息/泵规格 + 吸入口/排出口 + 流量/效率。 */
export interface PumpInput {
  stream_id: string;
  general?: PumpGeneral;
  specs?: PumpSpecs;
  suction: PumpSuction;
  discharge: PumpDischarge;
  flow: PumpFlow;
  efficiency: PumpEfficiency;
  /** @deprecated 调节阀压降由后端按系统动态压降派生，不再作为输入 */
  control_valve_dp_kpa?: number;
  curve?: PumpCurveInput;
}

/** 压降段：段名 + 压降值 kPa（用于 pump_result.dp_breakdown 数组元素）。 */
export interface PumpDpSegment {
  segment: string;
  dp_kpa: number;
}

/** 泵计算结果：扬程 + NPSH + 功率 + 设计压力 + 控制阀 Kv + 压降明细。 */
/** 泵正常 / 最小 / 最大工况的 Duty 核算摘要。 */
export interface PumpDutyCase {
  key: 'normal' | 'min' | 'max';
  label: string;
  flow_m3_h: number;
  head_m?: number;
  power_kw?: number;
  npsh_available_m?: number;
  npsh_required_m?: number;
  check_result?: string;
}

export interface PumpResult {
  head_m: number;
  npsh_m: number;
  power_kw: number;
  design_pressure_mpa: number;
  control_valve_kv: number;
  equivalent_length_m: number;
  dp_breakdown: PumpDpSegment[];
  design_flow_m3_h: number;
  suction_pressure_mpa: number;
  suction_head_m: number;
  npsh_available_m: number;
  npsh_required_m: number;
  npsh_design_margin_m: number;
  discharge_pressure_mpa: number;
  discharge_head_m: number;
  differential_pressure_kpa: number;
  differential_head_m: number;
  /** 净扬程（压差扬程，计算得出） */
  net_head_m?: number;
  /** 排出口管径 DN（后端管径选型计算得出） */
  discharge_dn?: number;
  control_valve_dp_kpa?: number;
  hydraulic_power_kw: number;
  estimated_power_kw: number;
  /** 后端 calc-chain 原始结果（有则为真实后端计算） */
  backend?: PumpBackendResult;
  pump_result_id?: string;
  outlet_stream_id?: string;
  record_hash?: string;
  suction_equivalent_length_m?: number;
  discharge_equivalent_length_m?: number;
  suction_dp_kpa?: number;
  discharge_dp_kpa?: number;
  suction_velocity_m_s?: number;
  discharge_velocity_m_s?: number;
  suction_reynolds?: number;
  discharge_reynolds?: number;
  suction_friction_factor?: number;
  discharge_friction_factor?: number;
  shaft_power_kw?: number;
  motor_power_kw?: number;
  motor_selected_power_kw?: number;
  overall_check_result?: string;
  overall_check_result_reason?: string | null;
  overall_confidence?: string;
  curve_points?: PumpCurvePointResult[];
}

export interface PumpCurvePointResult {
  flow_m3_h: number;
  head_m: number;
  efficiency: number;
  npshr_m: number;
}
