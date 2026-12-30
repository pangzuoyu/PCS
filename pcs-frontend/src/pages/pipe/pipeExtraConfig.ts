/**
 * PIPE 批 B 扩展计算面板的入口配置（纯数据 + 请求构造，无 JSX）。
 *
 * 12 个入口：单相管线 / 串联管线 / Eaton 持液率 / Cunliffe 集液器 /
 * API14E 冲蚀速度 / API14E 压降 / Salama-Venkatesh 冲蚀 / API14E 管径 /
 * API14E 选径链 / Beggs-Brill 持液率 / 无缝管壁厚 / 焊接管壁厚。
 */
import type { ColumnsType } from 'antd/es/table';

import { pipeCalcApi } from '../../api/pipeCalc';
import type {
  Api14eErosionCalcResponse,
  Api14eErosionRequest,
  Api14eErosionResultResponse,
  Api14ePipeChainCalcResponse,
  Api14ePipeChainRequest,
  Api14ePipeChainResultResponse,
  Api14ePipeSizeCalcResponse,
  Api14ePipeSizeRequest,
  Api14ePipeSizeResultResponse,
  Api14ePressureDropCalcResponse,
  Api14ePressureDropRequest,
  Api14ePressureDropResultResponse,
  BeggsBrillCalcResponse,
  BeggsBrillRequest,
  BeggsBrillResultResponse,
  CunliffeSlugCatcherCalcResponse,
  CunliffeSlugCatcherRequest,
  CunliffeSlugCatcherResultResponse,
  EatonHoldupCalcResponse,
  EatonHoldupRequest,
  EatonHoldupResultResponse,
  LineSizingCalcResponse,
  LineSizingRequest,
  LineSizingResultResponse,
  SalamaVenkateshErosionCalcResponse,
  SalamaVenkateshErosionRequest,
  SalamaVenkateshErosionResultResponse,
  WallThicknessSeamlessCalcResponse,
  WallThicknessSeamlessRequest,
  WallThicknessSeamlessResultResponse,
  WallThicknessWeldedCalcResponse,
  WallThicknessWeldedRequest,
  WallThicknessWeldedResultResponse,
} from '../../api/pipeCalcTypes';
import type { RecordActionModule } from '../../api/records';
import type { PsvRecordMeta } from '../psv/psvCalcUtils';

export type FormVal = string | number | null;

export interface ExtraField {
  name: string;
  label: string;
  kind: 'number' | 'text' | 'select';
  required?: boolean;
  step?: number;
  min?: number;
  options?: Array<{ value: string; label: string }>;
}

export interface BuildMeta {
  projectId: string;
  workspaceId: string;
  tag: string;
}

export interface ExtraEntry<Req, Calc, Rec extends PsvRecordMeta> {
  key: string;
  title: string;
  tagPrefix: string;
  recordType: RecordActionModule;
  api: {
    calculate: (req: Req) => Promise<Calc>;
    save: (req: Req) => Promise<Rec>;
    list: (projectId: string) => Promise<{ items: Rec[] }>;
  };
  fields: ExtraField[];
  defaults: Record<string, FormVal>;
  build: (form: Record<string, FormVal>, meta: BuildMeta) => Req;
  tableColumns?: ColumnsType<Rec>;
}

const num = (f: Record<string, FormVal>, k: string): number => {
  const v = f[k];
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : 0;
};

const optNum = (f: Record<string, FormVal>, k: string): number | null => {
  const v = f[k];
  if (v === null || v === undefined || v === '') return null;
  const n = typeof v === 'number' ? v : parseFloat(String(v));
  return Number.isFinite(n) ? n : null;
};

const str = (f: Record<string, FormVal>, k: string): string =>
  String(f[k] ?? '');

const base = (m: BuildMeta) => ({
  project_id: m.projectId,
  workspace_id: m.workspaceId,
  tag_number: m.tag,
});

// ---------------------------------------------------------------------------
// 结果字段中文标签（跨入口共用，未命中时回落字段名）
// ---------------------------------------------------------------------------

export const BATCH_B_FIELD_LABELS: Record<string, string> = {
  // 管线
  inner_diameter_mm: '内径 (mm)',
  outer_diameter_mm: '外径 (mm)',
  wall_thickness_mm: '壁厚 (mm)',
  density_kg_m3: '入口密度 (kg/m³)',
  outlet_density_kg_m3: '出口密度 (kg/m³)',
  mass_flow_kg_h: '质量流量 (kg/h)',
  volumetric_flow_m3_h: '入口体积流量 (m³/h)',
  outlet_volumetric_flow_m3_h: '出口体积流量 (m³/h)',
  reynolds: '雷诺数',
  friction_factor: '摩擦系数',
  flow_regime: '流型',
  confidence: '置信度',
  inlet_velocity_m_s: '入口流速 (m/s)',
  outlet_velocity_m_s: '出口流速 (m/s)',
  pressure_drop_kpa_per_100m: '压降 (kPa/100m)',
  design_pressure_drop_kpa_per_100m: '设计压降 (kPa/100m)',
  straight_length_m: '直管长度 (m)',
  fittings_equivalent_length_m: '管件当量长度 (m)',
  total_equivalent_length_m: '总当量长度 (m)',
  friction_drop_kpa: '摩擦压降 (kPa)',
  design_friction_drop_kpa: '设计摩擦压降 (kPa)',
  static_head_dp_kpa: '静压头压降 (kPa)',
  custom_pressure_drop_kpa: '自定义压降 (kPa)',
  design_total_drop_kpa: '设计总压降 (kPa)',
  inlet_pressure_kpa: '入口压力 (kPa)',
  outlet_pressure_kpa: '出口压力 (kPa)',
  cumulative_design_total_drop_kpa: '累计设计总压降 (kPa)',
  pressure_drop_pct_of_inlet: '压降占入口压力 (%)',
  noise_velocity_limit_m_s: '噪声流速限值 (m/s)',
  sonic_velocity_m_s: '声速 (m/s)',
  erosional_velocity_limit_m_s: '冲蚀流速限值 (m/s)',
  chain_tag: '链位号',
  chain_index: '链序号',
  // Eaton
  v_sg_m_s: '气相表观速度 (m/s)',
  v_sl_m_s: '液相表观速度 (m/s)',
  v_sg_ft_s: '气相表观速度 (ft/s)',
  v_sl_ft_s: '液相表观速度 (ft/s)',
  n_lv: '液相速度数 N_Lv',
  n_gv: '气相速度数 N_Gv',
  n_d: '管径数 N_D',
  n_l: '液相黏度数 N_L',
  n_e: '持液率数 N_e',
  liquid_holdup_fraction: '持液率',
  holdup_volume_m3: '持液体积 (m³)',
  ne_in_valid_range: 'N_e 在有效范围',
  // Cunliffe
  initial_gas_flow_mmscf_d: '初始气量 (MMscf/d)',
  final_gas_flow_mmscf_d: '最终气量 (MMscf/d)',
  initial_liquid_holdup_bbl: '初始持液量 (bbl)',
  final_liquid_holdup_bbl: '最终持液量 (bbl)',
  initial_condensate_rate_bbl_h: '初始凝析油量 (bbl/h)',
  final_condensate_rate_bbl_h: '最终凝析油量 (bbl/h)',
  initial_gor_bbl_mmscf: '初始气油比 (bbl/MMscf)',
  final_gor_bbl_mmscf: '最终气油比 (bbl/MMscf)',
  initial_water_rate_bbl_h: '初始水量 (bbl/h)',
  final_water_rate_bbl_h: '最终水量 (bbl/h)',
  initial_total_liquid_rate_m3_h: '初始总液量 (m³/h)',
  final_total_liquid_rate_m3_h: '最终总液量 (m³/h)',
  initial_total_liquid_rate_bbl_h: '初始总液量 (bbl/h)',
  final_total_liquid_rate_bbl_h: '最终总液量 (bbl/h)',
  initial_liquid_residence_time_h: '初始液体停留时间 (h)',
  final_liquid_residence_time_h: '最终液体停留时间 (h)',
  incremental_liquid_flowrate_m3_h: '增量液流量 (m³/h)',
  incremental_liquid_flowrate_bbl_h: '增量液流量 (bbl/h)',
  transition_period_flowrate_m3_h: '过渡期流量 (m³/h)',
  transition_period_flowrate_bbl_h: '过渡期流量 (bbl/h)',
  max_liquid_outflow_rate_bbl_h: '最大排液速率 (bbl/h)',
  liquid_accumulation_m3: '积液量 (m³)',
  liquid_accumulation_bbl: '积液量 (bbl)',
  // 两相冲刷 / 管径
  v_e_m_s: '冲蚀速度阈值 (m/s)',
  actual_v_m_s: '实际流速 (m/s)',
  is_erosion_safe: '冲蚀安全',
  pressure_drop_per_length_kpa_m: '单位长度压降 (kPa/m)',
  pressure_drop_total_kpa: '总压降 (kPa)',
  d_min_m: '最小管径 (m)',
  v_turner_m_s: 'Turner 液泛速度 (m/s)',
  is_liquid_unloading_safe: '排液安全',
  // API14E 选径链
  rho_mix_kg_m3: '混合密度 (kg/m³)',
  d_min_mm: '最小管径 (mm)',
  selected_pipe_table_index: '选中管表索引',
  selected_nominal_size_in: '选中公称尺寸 (in)',
  selected_od_mm: '选中外径 (mm)',
  selected_wall_thickness_mm: '选中壁厚 (mm)',
  selected_id_mm: '选中内径 (mm)',
  selected_schedule: '选中壁厚等级',
  total_mass_flow_kg_h: '总质量流量 (kg/h)',
  v_inlet_m_s: '入口流速 (m/s)',
  v_outlet_m_s: '出口流速 (m/s)',
  pressure_drop_per_length_bar_per_m: '单位长度压降 (bar/m)',
  pressure_drop_total_bar: '总压降 (bar)',
  mawp_barg: 'MAWP (barg)',
  // Beggs-Brill
  flow_pattern: '流型',
  h_l_theta0: '水平持液率',
  h_l_theta: '倾斜管持液率',
  froude_number: '弗劳德数',
  is_beggs_brill_valid: 'Beggs-Brill 适用',
  // 壁厚
  t_calc_mm: '计算壁厚 (mm)',
  t_nominal_mm: '名义壁厚 (mm)',
  schedule: '壁厚等级',
};

const SKIP_RESULT_KEYS = new Set([
  'formula_ref',
  'imperial_conversion',
  'warnings',
]);

export interface ResultRow {
  key: string;
  label: string;
  value: string;
}

/** 把 calculate 响应展开成键值表行（跳过溯源 / 换算 / 警告）。 */
export function resultRowsFrom(calc: object): ResultRow[] {
  const rows: ResultRow[] = [];
  for (const [k, v] of Object.entries(calc as Record<string, unknown>)) {
    if (SKIP_RESULT_KEYS.has(k)) continue;
    if (v === null || v === undefined) continue;
    if (typeof v === 'number') {
      rows.push({ key: k, label: BATCH_B_FIELD_LABELS[k] ?? k, value: fmt(v) });
    } else if (typeof v === 'boolean') {
      rows.push({
        key: k,
        label: BATCH_B_FIELD_LABELS[k] ?? k,
        value: v ? '是' : '否',
      });
    } else if (typeof v === 'string') {
      rows.push({ key: k, label: BATCH_B_FIELD_LABELS[k] ?? k, value: v });
    }
  }
  return rows;
}

function fmt(v: number): string {
  if (Number.isInteger(v)) return String(v);
  return Math.abs(v) >= 1e-3 ? v.toFixed(4) : v.toExponential(3);
}

// ---------------------------------------------------------------------------
// 1. 单相管线
// ---------------------------------------------------------------------------

const PHASE_OPTIONS = [
  { value: 'LIQUID', label: '液相 (LIQUID)' },
  { value: 'GAS', label: '气相 (GAS)' },
];

export const lineSizingEntry: ExtraEntry<
  LineSizingRequest,
  LineSizingCalcResponse,
  LineSizingResultResponse
> = {
  key: 'line-sizing',
  title: '单相管线水力计算',
  tagPrefix: 'LS',
  recordType: 'LineSizingResult',
  api: pipeCalcApi.lineSizing,
  fields: [
    { name: 'fluid_phase', label: '流体相态', kind: 'select', required: true, options: PHASE_OPTIONS },
    { name: 'inlet_pressure_kpa', label: '入口压力 (kPa)', kind: 'number', required: true, min: 0 },
    { name: 'viscosity_cp', label: '动力黏度 (cP)', kind: 'number', required: true, min: 0 },
    { name: 'inlet_temperature_c', label: '入口温度 (°C)', kind: 'number' },
    { name: 'inner_diameter_mm', label: '内径 (mm)', kind: 'number', required: true, min: 0 },
    { name: 'roughness_m', label: '绝对粗糙度 (m)', kind: 'number', min: 0, step: 0.00001 },
    { name: 'mass_flow_kg_h', label: '质量流量 (kg/h)', kind: 'number', required: true, min: 0 },
    { name: 'density_kg_m3', label: '密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'straight_length_m', label: '直管长度 (m)', kind: 'number', required: true, min: 0 },
    { name: 'elevation_change_m', label: '高差 (m)', kind: 'number' },
    { name: 'design_margin_pct', label: '设计余量 (%)', kind: 'number', min: 0 },
    { name: 'erosional_c_factor', label: '冲蚀系数 C', kind: 'number', min: 0 },
  ],
  defaults: {
    fluid_phase: 'LIQUID',
    inlet_pressure_kpa: 500,
    viscosity_cp: 1.0,
    inlet_temperature_c: null,
    inner_diameter_mm: 100,
    roughness_m: 0.000046,
    mass_flow_kg_h: 36000,
    density_kg_m3: 1000,
    straight_length_m: 100,
    elevation_change_m: 0,
    design_margin_pct: 0,
    erosional_c_factor: 122,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    fluid_phase: str(f, 'fluid_phase') as LineSizingRequest['fluid_phase'],
    inlet_pressure_kpa: num(f, 'inlet_pressure_kpa'),
    viscosity_cp: num(f, 'viscosity_cp'),
    inlet_temperature_c: optNum(f, 'inlet_temperature_c'),
    inner_diameter_mm: num(f, 'inner_diameter_mm'),
    schedule: 'STD',
    roughness_m: optNum(f, 'roughness_m'),
    mass_flow_kg_h: num(f, 'mass_flow_kg_h'),
    density_kg_m3: num(f, 'density_kg_m3'),
    straight_length_m: num(f, 'straight_length_m'),
    elevation_change_m: num(f, 'elevation_change_m'),
    design_margin_pct: num(f, 'design_margin_pct'),
    fittings_method: 'K',
    erosional_c_factor: num(f, 'erosional_c_factor'),
    linked_to_previous: false,
  }),
  tableColumns: [
    { title: '摩擦压降 (kPa)', dataIndex: 'friction_drop_kpa', key: 'friction_drop_kpa' },
  ],
};

// ---------------------------------------------------------------------------
// 2. Eaton 持液率
// ---------------------------------------------------------------------------

export const eatonHoldupEntry: ExtraEntry<
  EatonHoldupRequest,
  EatonHoldupCalcResponse,
  EatonHoldupResultResponse
> = {
  key: 'eaton-holdup',
  title: 'Eaton 持液率',
  tagPrefix: 'EH',
  recordType: 'EatonHoldupResult',
  api: pipeCalcApi.eatonHoldup,
  fields: [
    { name: 'pipe_diameter_m', label: '管内径 (m)', kind: 'number', required: true, min: 0 },
    { name: 'pressure_kpa_abs', label: '操作压力 (kPa, 绝压)', kind: 'number', required: true, min: 0 },
    { name: 'base_pressure_kpa_abs', label: '基准压力 (kPa, 绝压)', kind: 'number', required: true, min: 0 },
    { name: 'gas_flow_m3_s', label: '气相流量 (m³/s)', kind: 'number', required: true, min: 0 },
    { name: 'liquid_flow_m3_s', label: '液相流量 (m³/s)', kind: 'number', required: true, min: 0 },
    { name: 'liquid_viscosity_pa_s', label: '液相黏度 (Pa·s)', kind: 'number', required: true, min: 0, step: 0.0001 },
    { name: 'liquid_density_kg_m3', label: '液相密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'surface_tension_n_m', label: '表面张力 (N/m)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_length_m', label: '管长 (m)', kind: 'number', required: true, min: 0 },
  ],
  defaults: {
    pipe_diameter_m: 0.1,
    pressure_kpa_abs: 5000,
    base_pressure_kpa_abs: 101.325,
    gas_flow_m3_s: 0.5,
    liquid_flow_m3_s: 0.01,
    liquid_viscosity_pa_s: 0.001,
    liquid_density_kg_m3: 800,
    surface_tension_n_m: 0.03,
    pipe_length_m: 1000,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    pipe_diameter_m: num(f, 'pipe_diameter_m'),
    pressure_kpa_abs: num(f, 'pressure_kpa_abs'),
    base_pressure_kpa_abs: num(f, 'base_pressure_kpa_abs'),
    gas_flow_m3_s: num(f, 'gas_flow_m3_s'),
    liquid_flow_m3_s: num(f, 'liquid_flow_m3_s'),
    liquid_viscosity_pa_s: num(f, 'liquid_viscosity_pa_s'),
    liquid_density_kg_m3: num(f, 'liquid_density_kg_m3'),
    surface_tension_n_m: num(f, 'surface_tension_n_m'),
    pipe_length_m: num(f, 'pipe_length_m'),
  }),
  tableColumns: [
    { title: '持液率', dataIndex: 'liquid_holdup_fraction', key: 'liquid_holdup_fraction' },
  ],
};

// ---------------------------------------------------------------------------
// 3. Cunliffe slug catcher
// ---------------------------------------------------------------------------

export const cunliffeEntry: ExtraEntry<
  CunliffeSlugCatcherRequest,
  CunliffeSlugCatcherCalcResponse,
  CunliffeSlugCatcherResultResponse
> = {
  key: 'cunliffe',
  title: 'Cunliffe 集液器',
  tagPrefix: 'CS',
  recordType: 'CunliffeSlugCatcherResult',
  api: pipeCalcApi.cunliffeSlugCatcher,
  fields: [
    { name: 'initial_gas_flow_mm3_d', label: '初始气量 (MMm³/d)', kind: 'number', required: true, min: 0 },
    { name: 'final_gas_flow_mm3_d', label: '最终气量 (MMm³/d)', kind: 'number', required: true, min: 0 },
    { name: 'initial_liquid_holdup_m3', label: '初始持液量 (m³)', kind: 'number', required: true, min: 0 },
    { name: 'final_liquid_holdup_m3', label: '最终持液量 (m³)', kind: 'number', required: true, min: 0 },
    { name: 'initial_condensate_rate_m3_h', label: '初始凝析油量 (m³/h)', kind: 'number', required: true, min: 0 },
    { name: 'final_condensate_rate_m3_h', label: '最终凝析油量 (m³/h)', kind: 'number', required: true, min: 0 },
    { name: 'initial_water_rate_m3_h', label: '初始水量 (m³/h)', kind: 'number', min: 0 },
    { name: 'final_water_rate_m3_h', label: '最终水量 (m³/h)', kind: 'number', min: 0 },
    { name: 'max_liquid_outflow_rate_m3_h', label: '最大排液速率 (m³/h)', kind: 'number', min: 0 },
  ],
  defaults: {
    initial_gas_flow_mm3_d: 2.0,
    final_gas_flow_mm3_d: 1.0,
    initial_liquid_holdup_m3: 50,
    final_liquid_holdup_m3: 20,
    initial_condensate_rate_m3_h: 10,
    final_condensate_rate_m3_h: 5,
    initial_water_rate_m3_h: 0,
    final_water_rate_m3_h: 0,
    max_liquid_outflow_rate_m3_h: 0,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    initial_gas_flow_mm3_d: num(f, 'initial_gas_flow_mm3_d'),
    final_gas_flow_mm3_d: num(f, 'final_gas_flow_mm3_d'),
    initial_liquid_holdup_m3: num(f, 'initial_liquid_holdup_m3'),
    final_liquid_holdup_m3: num(f, 'final_liquid_holdup_m3'),
    initial_condensate_rate_m3_h: num(f, 'initial_condensate_rate_m3_h'),
    final_condensate_rate_m3_h: num(f, 'final_condensate_rate_m3_h'),
    initial_water_rate_m3_h: num(f, 'initial_water_rate_m3_h'),
    final_water_rate_m3_h: num(f, 'final_water_rate_m3_h'),
    max_liquid_outflow_rate_m3_h: num(f, 'max_liquid_outflow_rate_m3_h'),
  }),
  tableColumns: [
    { title: '积液量 (m³)', dataIndex: 'liquid_accumulation_m3', key: 'liquid_accumulation_m3' },
  ],
};

// ---------------------------------------------------------------------------
// 4. API14E 冲蚀速度
// ---------------------------------------------------------------------------

const SERVICE_TYPE_OPTIONS = [
  { value: 'CONTINUOUS', label: '连续 (CONTINUOUS)' },
  { value: 'INTERMITTENT', label: '间歇 (INTERMITTENT)' },
  { value: 'CORROSIVE_CONTINUOUS', label: '腐蚀连续 (CORROSIVE_CONTINUOUS)' },
  { value: 'CORROSIVE_INTERMITTENT', label: '腐蚀间歇 (CORROSIVE_INTERMITTENT)' },
];

export const api14eErosionEntry: ExtraEntry<
  Api14eErosionRequest,
  Api14eErosionCalcResponse,
  Api14eErosionResultResponse
> = {
  key: 'api14e-erosion',
  title: 'API14E 冲蚀速度',
  tagPrefix: 'AE',
  recordType: 'Api14eErosionResult',
  api: pipeCalcApi.api14eErosion,
  fields: [
    { name: 'rho_mix_kg_m3', label: '混合密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'service_type', label: '工况类型', kind: 'select', required: true, options: SERVICE_TYPE_OPTIONS },
    { name: 'c_factor', label: 'C 系数（缺省按工况）', kind: 'number', min: 0 },
    { name: 'mass_flow_kg_s', label: '质量流量 (kg/s)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_diameter_m', label: '管内径 (m)', kind: 'number', required: true, min: 0 },
  ],
  defaults: {
    rho_mix_kg_m3: 50,
    service_type: 'CONTINUOUS',
    c_factor: null,
    mass_flow_kg_s: 20,
    pipe_diameter_m: 0.15,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    rho_mix_kg_m3: num(f, 'rho_mix_kg_m3'),
    service_type: str(f, 'service_type') as Api14eErosionRequest['service_type'],
    c_factor: optNum(f, 'c_factor'),
    mass_flow_kg_s: num(f, 'mass_flow_kg_s'),
    pipe_diameter_m: num(f, 'pipe_diameter_m'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '实际流速 (m/s)', dataIndex: 'actual_v_m_s', key: 'actual_v_m_s' },
    { title: '冲蚀安全', dataIndex: 'is_erosion_safe', key: 'is_erosion_safe' },
  ],
};

// ---------------------------------------------------------------------------
// 5. API14E 压降
// ---------------------------------------------------------------------------

export const api14ePressureDropEntry: ExtraEntry<
  Api14ePressureDropRequest,
  Api14ePressureDropCalcResponse,
  Api14ePressureDropResultResponse
> = {
  key: 'api14e-pressure-drop',
  title: 'API14E 压降',
  tagPrefix: 'AD',
  recordType: 'Api14ePressureDropResult',
  api: pipeCalcApi.api14ePressureDrop,
  fields: [
    { name: 'mass_flow_kg_s', label: '质量流量 (kg/s)', kind: 'number', required: true, min: 0 },
    { name: 'rho_mix_kg_m3', label: '混合密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_diameter_m', label: '管内径 (m)', kind: 'number', required: true, min: 0 },
    { name: 'equivalent_length_m', label: '当量长度 (m)', kind: 'number', required: true, min: 0 },
  ],
  defaults: {
    mass_flow_kg_s: 20,
    rho_mix_kg_m3: 50,
    pipe_diameter_m: 0.15,
    equivalent_length_m: 100,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    mass_flow_kg_s: num(f, 'mass_flow_kg_s'),
    rho_mix_kg_m3: num(f, 'rho_mix_kg_m3'),
    pipe_diameter_m: num(f, 'pipe_diameter_m'),
    equivalent_length_m: num(f, 'equivalent_length_m'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '总压降 (kPa)', dataIndex: 'pressure_drop_total_kpa', key: 'pressure_drop_total_kpa' },
  ],
};

// ---------------------------------------------------------------------------
// 6. Salama-Venkatesh 冲蚀速度
// ---------------------------------------------------------------------------

export const salamaEntry: ExtraEntry<
  SalamaVenkateshErosionRequest,
  SalamaVenkateshErosionCalcResponse,
  SalamaVenkateshErosionResultResponse
> = {
  key: 'salama',
  title: 'Salama-Venkatesh 冲蚀速度',
  tagPrefix: 'SV',
  recordType: 'SalamaVenkateshErosionResult',
  api: pipeCalcApi.salamaVenkatesh,
  fields: [
    { name: 'mass_flow_kg_s', label: '质量流量 (kg/s)', kind: 'number', required: true, min: 0 },
    { name: 'rho_mix_kg_m3', label: '混合密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_diameter_m', label: '管内径 (m)', kind: 'number', required: true, min: 0 },
    { name: 'equivalent_length_m', label: '当量长度 (m)', kind: 'number', required: true, min: 0 },
    { name: 'erosion_rate_mpy', label: '允许冲蚀速率 (mpy)', kind: 'number', required: true, min: 0 },
    { name: 'material_hardness_kpa', label: '材料硬度 (kPa)', kind: 'number', required: true, min: 0 },
    { name: 'sand_flow_rate', label: '砂流量 (kg/s)', kind: 'number', required: true, min: 0 },
    { name: 'erosive_wear_coefficient', label: '磨损系数', kind: 'number', required: true, min: 0 },
    { name: 'impingement_angle_coefficient', label: '冲击角系数', kind: 'number', required: true, min: 0 },
    { name: 'dimensional_correction_factor', label: '尺寸修正系数', kind: 'number', required: true, min: 0 },
  ],
  defaults: {
    mass_flow_kg_s: 20,
    rho_mix_kg_m3: 50,
    pipe_diameter_m: 0.15,
    equivalent_length_m: 100,
    erosion_rate_mpy: 5,
    material_hardness_kpa: 200000,
    sand_flow_rate: 0.01,
    erosive_wear_coefficient: 2e-9,
    impingement_angle_coefficient: 1.0,
    dimensional_correction_factor: 1.0,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    mass_flow_kg_s: num(f, 'mass_flow_kg_s'),
    rho_mix_kg_m3: num(f, 'rho_mix_kg_m3'),
    pipe_diameter_m: num(f, 'pipe_diameter_m'),
    equivalent_length_m: num(f, 'equivalent_length_m'),
    erosion_rate_mpy: num(f, 'erosion_rate_mpy'),
    material_hardness_kpa: num(f, 'material_hardness_kpa'),
    sand_flow_rate: num(f, 'sand_flow_rate'),
    erosive_wear_coefficient: num(f, 'erosive_wear_coefficient'),
    impingement_angle_coefficient: num(f, 'impingement_angle_coefficient'),
    dimensional_correction_factor: num(f, 'dimensional_correction_factor'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '实际流速 (m/s)', dataIndex: 'actual_v_m_s', key: 'actual_v_m_s' },
    { title: '冲蚀安全', dataIndex: 'is_erosion_safe', key: 'is_erosion_safe' },
  ],
};

// ---------------------------------------------------------------------------
// 7. API14E 管径
// ---------------------------------------------------------------------------

export const api14ePipeSizeEntry: ExtraEntry<
  Api14ePipeSizeRequest,
  Api14ePipeSizeCalcResponse,
  Api14ePipeSizeResultResponse
> = {
  key: 'api14e-pipe-size',
  title: 'API14E 最小管径',
  tagPrefix: 'AZ',
  recordType: 'Api14ePipeSizeResult',
  api: pipeCalcApi.api14ePipeSize,
  fields: [
    { name: 'mass_flow_kg_s', label: '质量流量 (kg/s)', kind: 'number', required: true, min: 0 },
    { name: 'rho_L_kg_m3', label: '液相密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'rho_V_kg_m3', label: '气相密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'void_fraction', label: '空隙率', kind: 'number', required: true, min: 0, step: 0.1 },
    { name: 'c_factor', label: 'C 系数', kind: 'number', required: true, min: 0 },
    { name: 'surface_tension_n_m', label: '表面张力 (N/m)', kind: 'number', min: 0 },
  ],
  defaults: {
    mass_flow_kg_s: 20,
    rho_L_kg_m3: 800,
    rho_V_kg_m3: 20,
    void_fraction: 0.5,
    c_factor: 122,
    surface_tension_n_m: 0.03,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    mass_flow_kg_s: num(f, 'mass_flow_kg_s'),
    rho_L_kg_m3: num(f, 'rho_L_kg_m3'),
    rho_V_kg_m3: num(f, 'rho_V_kg_m3'),
    void_fraction: num(f, 'void_fraction'),
    c_factor: num(f, 'c_factor'),
    surface_tension_n_m: num(f, 'surface_tension_n_m'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '最小管径 (m)', dataIndex: 'd_min_m', key: 'd_min_m' },
  ],
};

// ---------------------------------------------------------------------------
// 8. API14E 选径链
// ---------------------------------------------------------------------------

export const api14ePipeChainEntry: ExtraEntry<
  Api14ePipeChainRequest,
  Api14ePipeChainCalcResponse,
  Api14ePipeChainResultResponse
> = {
  key: 'api14e-pipe-chain',
  title: 'API14E 选径链',
  tagPrefix: 'AC',
  recordType: 'Api14ePipeChainResult',
  api: pipeCalcApi.api14ePipeChain,
  fields: [
    { name: 'oil_flow_m3_d', label: '油流量 (m³/d)', kind: 'number', required: true, min: 0 },
    { name: 'gas_oil_ratio_m3_m3', label: '气油比 (m³/m³)', kind: 'number', required: true, min: 0 },
    { name: 'oil_specific_gravity', label: '油相对密度', kind: 'number', required: true, min: 0, step: 0.01 },
    { name: 'gas_specific_gravity', label: '气相对密度', kind: 'number', required: true, min: 0, step: 0.01 },
    { name: 'inlet_pressure_barg', label: '入口压力 (barg)', kind: 'number', required: true, min: 0 },
    { name: 'inlet_temperature_c', label: '入口温度 (°C)', kind: 'number', required: true },
    { name: 'gas_compressibility', label: '气体压缩系数', kind: 'number', required: true, min: 0, step: 0.1 },
    { name: 'c_factor', label: 'C 系数', kind: 'number', required: true, min: 0 },
    { name: 'nominal_size_in', label: '公称尺寸 (in)', kind: 'text', required: true },
    { name: 'schedule', label: '壁厚等级', kind: 'text', required: true },
    { name: 'equivalent_length_m', label: '当量长度 (m)', kind: 'number', required: true, min: 0 },
    { name: 'assumed_mawp_barg', label: '假定 MAWP (barg)', kind: 'number', min: 0 },
  ],
  defaults: {
    oil_flow_m3_d: 1000,
    gas_oil_ratio_m3_m3: 100,
    oil_specific_gravity: 0.85,
    gas_specific_gravity: 0.65,
    inlet_pressure_barg: 50,
    inlet_temperature_c: 40,
    gas_compressibility: 0.9,
    c_factor: 122,
    nominal_size_in: '4',
    schedule: 'SCH 40',
    equivalent_length_m: 100,
    assumed_mawp_barg: 2,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    oil_flow_m3_d: num(f, 'oil_flow_m3_d'),
    gas_oil_ratio_m3_m3: num(f, 'gas_oil_ratio_m3_m3'),
    oil_specific_gravity: num(f, 'oil_specific_gravity'),
    gas_specific_gravity: num(f, 'gas_specific_gravity'),
    inlet_pressure_barg: num(f, 'inlet_pressure_barg'),
    inlet_temperature_c: num(f, 'inlet_temperature_c'),
    gas_compressibility: num(f, 'gas_compressibility'),
    c_factor: num(f, 'c_factor'),
    nominal_size_in: str(f, 'nominal_size_in'),
    schedule: str(f, 'schedule'),
    equivalent_length_m: num(f, 'equivalent_length_m'),
    assumed_mawp_barg: num(f, 'assumed_mawp_barg'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '选中公称尺寸', dataIndex: 'selected_nominal_size_in', key: 'selected_nominal_size_in' },
    { title: '冲蚀安全', dataIndex: 'is_erosion_safe', key: 'is_erosion_safe' },
  ],
};

// ---------------------------------------------------------------------------
// 9. Beggs-Brill 持液率
// ---------------------------------------------------------------------------

export const beggsBrillEntry: ExtraEntry<
  BeggsBrillRequest,
  BeggsBrillCalcResponse,
  BeggsBrillResultResponse
> = {
  key: 'beggs-brill',
  title: 'Beggs-Brill 持液率',
  tagPrefix: 'BB',
  recordType: 'BeggsBrillHoldupResult',
  api: pipeCalcApi.beggsBrill,
  fields: [
    { name: 'v_sl_m_s', label: '液相表观速度 (m/s)', kind: 'number', required: true, min: 0 },
    { name: 'v_sg_m_s', label: '气相表观速度 (m/s)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_diameter_m', label: '管内径 (m)', kind: 'number', required: true, min: 0 },
    { name: 'pipe_inclination_deg', label: '管道倾角 (°)', kind: 'number', required: true },
    { name: 'rho_L_kg_m3', label: '液相密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'rho_V_kg_m3', label: '气相密度 (kg/m³)', kind: 'number', required: true, min: 0 },
    { name: 'mu_L_pa_s', label: '液相黏度 (Pa·s)', kind: 'number', required: true, min: 0, step: 0.0001 },
    { name: 'mu_V_pa_s', label: '气相黏度 (Pa·s)', kind: 'number', required: true, min: 0, step: 0.000001 },
    { name: 'sigma_n_m', label: '表面张力 (N/m)', kind: 'number', required: true, min: 0 },
  ],
  defaults: {
    v_sl_m_s: 0.1,
    v_sg_m_s: 3.0,
    pipe_diameter_m: 0.1,
    pipe_inclination_deg: 0,
    rho_L_kg_m3: 800,
    rho_V_kg_m3: 20,
    mu_L_pa_s: 0.001,
    mu_V_pa_s: 0.000015,
    sigma_n_m: 0.03,
  },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    v_sl_m_s: num(f, 'v_sl_m_s'),
    v_sg_m_s: num(f, 'v_sg_m_s'),
    pipe_diameter_m: num(f, 'pipe_diameter_m'),
    pipe_inclination_deg: num(f, 'pipe_inclination_deg'),
    rho_L_kg_m3: num(f, 'rho_L_kg_m3'),
    rho_V_kg_m3: num(f, 'rho_V_kg_m3'),
    mu_L_pa_s: num(f, 'mu_L_pa_s'),
    mu_V_pa_s: num(f, 'mu_V_pa_s'),
    sigma_n_m: num(f, 'sigma_n_m'),
    imperial_units: false,
  }),
  tableColumns: [
    { title: '流型', dataIndex: 'flow_pattern', key: 'flow_pattern' },
    { title: '持液率', dataIndex: 'h_l_theta', key: 'h_l_theta' },
  ],
};

// ---------------------------------------------------------------------------
// 10. 无缝管壁厚
// ---------------------------------------------------------------------------

const WALL_BASE_FIELDS: ExtraField[] = [
  { name: 'P_MPa', label: '设计压力 P (MPa)', kind: 'number', required: true, min: 0, step: 0.1 },
  { name: 'D_mm', label: '外径 D (mm)', kind: 'number', required: true, min: 0, step: 0.1 },
  { name: 'S_MPa', label: '许用应力 S (MPa)', kind: 'number', required: true, min: 0 },
  { name: 'E', label: '焊接接头系数 E', kind: 'number', min: 0, step: 0.05 },
  { name: 'Y', label: '温度系数 Y', kind: 'number', min: 0, step: 0.1 },
  { name: 'c_mm', label: '附加裕量 c (mm)', kind: 'number', min: 0, step: 0.1 },
];

const WALL_DEFAULTS: Record<string, FormVal> = {
  P_MPa: 1.0,
  D_mm: 114.3,
  S_MPa: 138.0,
  E: 1.0,
  Y: 0.4,
  c_mm: 1.0,
};

export const wallSeamlessEntry: ExtraEntry<
  WallThicknessSeamlessRequest,
  WallThicknessSeamlessCalcResponse,
  WallThicknessSeamlessResultResponse
> = {
  key: 'wall-seamless',
  title: '无缝管壁厚',
  tagPrefix: 'WTS',
  recordType: 'WallThicknessSeamlessResult',
  api: pipeCalcApi.wallThicknessSeamless,
  fields: WALL_BASE_FIELDS,
  defaults: WALL_DEFAULTS,
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    P_MPa: num(f, 'P_MPa'),
    D_mm: num(f, 'D_mm'),
    S_MPa: num(f, 'S_MPa'),
    E: num(f, 'E'),
    Y: num(f, 'Y'),
    c_mm: num(f, 'c_mm'),
  }),
  tableColumns: [
    { title: '计算壁厚 (mm)', dataIndex: 't_calc_mm', key: 't_calc_mm' },
    { title: '名义壁厚 (mm)', dataIndex: 't_nominal_mm', key: 't_nominal_mm' },
    { title: '壁厚等级', dataIndex: 'schedule', key: 'schedule' },
  ],
};

export const wallWeldedEntry: ExtraEntry<
  WallThicknessWeldedRequest,
  WallThicknessWeldedCalcResponse,
  WallThicknessWeldedResultResponse
> = {
  key: 'wall-welded',
  title: '焊接管壁厚',
  tagPrefix: 'WTW',
  recordType: 'WallThicknessWeldedResult',
  api: pipeCalcApi.wallThicknessWelded,
  fields: [
    ...WALL_BASE_FIELDS,
    { name: 'W', label: '焊缝系数 W', kind: 'number', min: 0, step: 0.05 },
  ],
  defaults: { ...WALL_DEFAULTS, W: 1.0 },
  build: (f, m) => ({
    ...base(m),
    sign_status: 'DRAFT',
    P_MPa: num(f, 'P_MPa'),
    D_mm: num(f, 'D_mm'),
    S_MPa: num(f, 'S_MPa'),
    E: num(f, 'E'),
    Y: num(f, 'Y'),
    c_mm: num(f, 'c_mm'),
    W: num(f, 'W'),
  }),
  tableColumns: [
    { title: '计算壁厚 (mm)', dataIndex: 't_calc_mm', key: 't_calc_mm' },
    { title: '名义壁厚 (mm)', dataIndex: 't_nominal_mm', key: 't_nominal_mm' },
    { title: '壁厚等级', dataIndex: 'schedule', key: 'schedule' },
  ],
};
