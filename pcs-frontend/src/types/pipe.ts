/**
 * PIPE 模块类型（P45-3-5 / Task 32）。
 *
 * SPEC §7.11.2：
 * - 设计阶段 BASIC / DETAIL
 * - 输入：物流 + 管道号 + 长度 + 起终点 + 管件 + 设计条件 + 等级 + 绝热 + 粗糙度 + 许用压降
 * - 输出：管径 / 壁厚 / 压降 / 流速 / 流型 / 两相流子结果
 * - 一览表行（41 列，design_stage 切换）
 *
 * TODO(api-migration): 当前为 V1 极简版前端 mock props shape；PipeCalculate
 * 端点（P5-1）冻结后由 src/types/api.d.ts 替换。
 */

import type { components } from './api';

export type PipeDesignStage = 'BASIC' | 'DETAIL';

/** 管件（弯头/三通/大小头等）：类型 + 数量 + 尺寸（DN 字符串）。 */
export interface PipeFitting {
  type: string;
  quantity: number;
  size: string;
  K?: number;
}

export type PipeFlowMode = 'SINGLE' | 'TWO_PHASE';

/** 管段计算入参：源流 + 管段号 + 长度 + 起终点 + PID 参考 + 管件列表 + 设计条件 + 管子等级 + 绝热/粗糙度 + 许用压降。 */
export interface PipeInput {
  stream_id: string;
  pipe_no: string;
  length_m: number;
  /** 管段高差 (m，正=向上)：用于压降校核静压头及高级模式预填 */
  elevation_change_m?: number;
  /** 设计余量 (%)：高级模式（WS-CA-PR-001）预填 */
  design_margin_pct?: number;
  start_point: string;
  end_point: string;
  pid_ref?: string;
  fittings: PipeFitting[];
  design_pressure_mpa: number;
  design_temperature_c: number;
  corrosion_allowance_mm: number;
  pipe_class_id: string;
  insulation_code?: string;
  insulation_thickness_mm?: number;
  heat_trace?: boolean;
  roughness_mm: number;
  allowable_dp_kpa: number;
  /** 核算流程：单相 / 混相 */
  flow_mode?: PipeFlowMode;
  /** 样本单相流核算输入 */
  fluid_name?: string;
  fluid_character?: string;
  pipe_type?: string;
  pipe_grade?: string;
  operating_temperature_c?: number;
  operating_pressure_bar?: number;
  vapour_fraction?: number;
  normal_mass_flow_kg_h?: number;
  max_flow_factor?: number;
  max_mass_flow_kg_h?: number;
  density_kg_m3?: number;
  viscosity_cst?: number;
  viscosity_cp?: number;
  max_flow_m3_h?: number;
  normal_flow_m3_h?: number;
  inner_diameter_mm?: number;
  selected_dn?: number;
  velocity_limit_m_s?: number;
  allowable_dp_per_100m_kpa?: number;
  /** 混相流核算输入 */
  gas_mass_flow_kg_h?: number;
  gas_density_kg_m3?: number;
  gas_viscosity_cp?: number;
  gas_adiabatic_index?: number;
  liquid_mass_flow_kg_h?: number;
  liquid_density_kg_m3?: number;
  liquid_viscosity_cp?: number;
  surface_tension_dyne_cm?: number;
  inlet_pressure_bar?: number;
  outlet_pressure_bar?: number;
  homogeneous_density_kg_m3?: number;
  /** 流型核算附加显示 */
  max_allow_velocity_m_s?: number;
}

/** 两相流流型（6 种）：分层 STRATIFIED / 波状 WAVE / 环状 ANNULAR / 弹状 SLUG / 雾状 MIST / 无 NONE。 */
export type TwoPhasePattern =
  | 'STRATIFIED' | 'WAVE' | 'ANNULAR' | 'SLUG' | 'MIST' | 'NONE';

/** 两相流计算结果：流型 + 持液率 liquid_holdup（0~1）。 */
export interface TwoPhaseResult {
  pattern: Exclude<TwoPhasePattern, 'NONE'>;
  liquid_holdup: number;
}

/** 管段计算结果：管径 + 壁厚 + 压降 + 两相流流型/持液率。 */
export interface PipeResult {
  diameter_mm: number;
  wall_thickness_mm: number;
  dp_kpa: number;
  velocity_m_s: number;
  flow_pattern: TwoPhasePattern;
  two_phase?: TwoPhaseResult;
  /** 后端 /pipe/calc-chain 原始结果字段 */
  chain_result_id?: string;
  outlet_stream_id?: string;
  record_hash?: string;
  total_dp_pa?: number;
  total_length_m?: number;
  total_K?: number;
  dp_per_segment_pa?: number[];
  need_two_phase?: boolean;
  reynolds?: number;
  friction_factor?: number;
  outlet_pressure_pa?: number;
  pressure_gradient_kpa_m?: number;
  flow_regimes?: string[];
  check_result?: string;
  check_result_reason?: string | null;
  confidence?: string;
  equivalent_length_m?: number;
  dp_per_100m_kpa?: number;
  mass_flow_kg_s?: number;
  mass_flow_kg_h?: number;
  density_kg_m3?: number;
  viscosity_cp?: number;
  friction_factor_raw?: number;
  reynolds_raw?: number;
  max_flow_m3_h?: number;
  liquid_velocity_m_s?: number;
  gas_velocity_m_s?: number;
  erosion_velocity_m_s?: number;
}

/** 管道一览表行（V1 极简：BASIC 15 列 / DETAIL 扩展至 25 列）。 */
/**
 * 管道一览表的一行 = **契约类型**（2026-11-19 · P10-C · T2 · TODO-159）。
 *
 * ⚠️ **此前这里手写了一份 25 列**（含 `length_m` / `dp_kpa` / `velocity_m_s` /
 * `pipe_class_detail` 四个**后端根本没有的列**）⇒ ⇒ 页面在真后端下那四列
 * 永远是 `undefined` ⇒ ⇒ 「幽灵字段」。
 *
 * ⇒ ⇒ 现在：**契约类型**（`GET /projects/{project_id}/pipe-line-list` 的响应）
 * ⇒ ⇒ 列清单 = **SPEC §7.11.2「管道一览表列（完整）」43 列**逐条对应
 * `piping_results` ⇒ ⇒ 契约变 ⇒ `tsc` 立刻红，不会再有第二份。
 */
export type PipeLineListRow = components['schemas']['PipeLineListRow'];