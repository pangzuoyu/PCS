/**
 * PumpComputePage — PUMP 计算界面（接入后端 /pump/calc-chain）。
 *
 * 输入与结果参照 `sample/pump cal.xlsx`：
 * 基础信息 / 物性 / 流量系数 / 泵规格 / 电机 / 吸入侧 / 排出侧 /
 * 管件（类型 + 规格 + 数量，按 Crane K 计算当量长度）/ 厂家曲线 /
 * 设计裕量与效率。
 */
import { useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Form,
  Input,
  InputNumber,
  message,
  Modal,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tabs,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { api } from '../../api/client';
import { errorText } from '../../api/errors';
import { recordActionsApi } from '../../api/recordActions';
import { useAutoRecalcOnStreamChecked } from '../../hooks/useAutoRecalcOnStreamChecked';
import {
  computeStreamLabel,
  useComputeStreams,
  type ComputeStreamLite,
} from '../../hooks/useComputeStreams';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeFormat, useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import { isCalcSelectableStreamStatus } from '../../types/stream';
import type {
  PumpBackendResult,
  PumpChainLite,
  PumpCurveInput,
  PumpDutyCase,
  PumpCurvePointResult,
  PumpDischarge,
  PumpDpSegment,
  PumpEfficiency,
  PumpFlow,
  PumpGeneral,
  PumpInput,
  PumpResult,
  PumpSpecs,
  PumpSuction,
} from '../../types/pump';
import type { PipeLineListRow } from '../../types/pipe';
import type { StrictColumns } from '../../types/strictColumns';
import {
  FITTING_OPTIONS,
  fittingEquivalentLengthM,
  fittingsKSum,
  toApiFittings,
  type FittingKind,
  type FittingRow,
} from '../../utils/fittings';

interface Props {
  /** 可选：未注入时按项目作用域自取。 */
  streams?: ComputeStreamLite[];
  onCalculate?: (input: PumpInput) => PumpResult | null | undefined;
  /** 失败时返回 `null` 或 `undefined` 都表示计算失败。 */
  onCreateOutletStream?: (input: PumpInput, result: PumpResult) => void;
}

const DEFAULT_GENERAL: PumpGeneral = {
  equipment_number: '',
  service: '',
  fluid_pumped: 'Water',
  duty: '1 x 100%',
  fluid_temperature_c: 25,
  max_temperature_c: 40,
  viscosity_cp: 1.0,
  density_kg_m3: 1000,
  vapour_pressure_kpa: 3.17,
  normal_mass_flow_kg_h: 0,
  design_margin_flow_pct: 10,
  rated_flow_factor: 1.1,
  min_flow_factor: 0.5,
  viscosity_correction_factor: 1.0,
};

const DEFAULT_SPECS: PumpSpecs = {
  pump_type: 'CENTRIFUGAL',
  centre_line_elevation_m: 0.6,
  speed_rpm: 1500,
  suction_impeller_type: 'SINGLE_SUCTION',
  npsh_design_margin_m: 1.0,
  required_npsh_m: 0.7,
  design_margin_head_pct: 10,
  api610_type: 'OH2',
  max_allowable_installation_height_m: 4.5,
  motor_model: '',
  motor_rated_power_kw: 0,
  motor_voltage_v: 380,
  annual_operating_hours: 8000,
  working_standby: '1 x 100%',
  design_pressure_mpa: 1.6,
};

const DEFAULT_CURVE: PumpCurveInput = {
  rated_flow_m3_h: 120,
  rated_head_m: 30,
  rated_efficiency: 0.7,
  npshr_m: 2.5,
  shutoff_head_m: 36,
};

/** Stream.tvp 契约单位为 psi，泵计算饱和蒸气压输入为 kPa。 */
const PSI_TO_KPA = 6.894757293168;

const DUTY_CASE_DEFS: { key: PumpDutyCase['key']; label: string }[] = [
  { key: 'normal', label: '正常工况' },
  { key: 'min', label: '最小工况' },
  { key: 'max', label: '最大工况（design）' },
];

function positive(v: number | null | undefined): number | null {
  return v != null && Number.isFinite(v) && v > 0 ? v : null;
}

/** 从所选物流读取基础信息可引用物性（缺省时返回 null，保留手工输入）。 */
function streamGeneralReadings(s: ComputeStreamLite | undefined) {
  if (!s) {
    return {
      fluidName: null as string | null,
      temp: null as number | null,
      density: null as number | null,
      viscosityCp: null as number | null,
      vapourPressureKpa: null as number | null,
      massFlow: null as number | null,
    };
  }
  const density =
    positive(s.liquid_density) ??
    (positive(s.specific_gravity) != null
      ? positive(s.specific_gravity)! * 1000
      : null);
  const dynamic = positive(s.liquid_viscosity_dynamic);
  const kinematic = positive(s.liquid_viscosity_kinematic);
  const viscosityCp =
    dynamic != null
      ? dynamic * 1000
      : kinematic != null && density != null
        ? kinematic * density * 1000
        : null;
  const vpRaw = positive(s.tvp) ?? positive(s.vapor_pressure);
  return {
    fluidName: computeStreamLabel(s),
    temp: s.temp != null && Number.isFinite(s.temp) ? s.temp : null,
    density,
    viscosityCp,
    vapourPressureKpa: vpRaw != null ? vpRaw * PSI_TO_KPA : null,
    massFlow: positive(s.mass_flow),
  };
}

const DEFAULT_SUCTION_FITTINGS: FittingRow[] = [
  { type: 'elbow_90', quantity: 2, size: 'DN100' },
  { type: 'valve_gate', quantity: 1, size: 'DN100' },
];

const DEFAULT_DISCHARGE_FITTINGS: FittingRow[] = [
  { type: 'elbow_90', quantity: 3, size: 'DN80' },
  { type: 'valve_check', quantity: 1, size: 'DN80' },
  { type: 'valve_gate', quantity: 1, size: 'DN80' },
];

const DEFAULT_INPUT: Partial<PumpInput> = {
  general: { ...DEFAULT_GENERAL },
  specs: { ...DEFAULT_SPECS },
  suction: {
    vessel_pressure_mpa: 0.1,
    liquid_level_m: 2.0,
    pipe_dn: 100,
    pipe_length_m: 10,
    equipment_dp_kpa: 0,
    strainer_dp_kpa: 0,
    roughness_mm: 0.046,
    fittings_json: {},
    fittings: DEFAULT_SUCTION_FITTINGS,
  },
  discharge: {
    vessel_pressure_mpa: 1.0,
    liquid_level_elevation_m: 15.6,
    pipe_length_m: 20,
    equipment_dp_kpa: 0,
    flow_element_dp_kpa: 0,
    roughness_mm: 0.046,
    fittings_json: {},
    fittings: DEFAULT_DISCHARGE_FITTINGS,
    equipment_dp_items: {},
  },
  flow: { normal: 100, min: 50, design: 120 },
  efficiency: { pump: 0.7, motor: 0.95 },
  curve: { ...DEFAULT_CURVE },
};

const G_ACCEL = 9.81;
const ATM_MPA = 0.101325;
const VALID_PUMP_TYPES = ['CENTRIFUGAL', 'MIXED_FLOW', 'AXIAL'] as const;
const VALID_API610 = ['OH2', 'OH3', 'BB1', 'BB3', 'VS1'] as const;

interface EqRow {
  key: string;
  item: string;
  suction: string;
  discharge: string;
}

const EQ_CATEGORIES: { key: string; label: string; types: FittingKind[] }[] = [
  { key: 'bends', label: '弯头', types: ['elbow_90', 'elbow_45'] },
  { key: 'valves', label: '阀门', types: ['valve_gate', 'valve_ball', 'valve_globe', 'valve_butterfly'] },
  { key: 'tee', label: '三通', types: ['tee_branch', 'tee_through'] },
  { key: 'reducer', label: '异径管', types: ['reducer', 'expander'] },
  { key: 'check', label: '止回阀', types: ['valve_check'] },
  { key: 'strainer', label: '过滤器', types: ['strainer'] },
  { key: 'other', label: '入口/出口', types: ['entrance', 'exit'] },
];

function fmtNum(v: number | null | undefined, digits = 2): string {
  return v == null || !Number.isFinite(v) ? '—' : v.toFixed(digits);
}

function eqFittingText(
  rows: FittingRow[] | undefined,
  types: FittingKind[],
  dnMm: number,
): string {
  const matched = (rows ?? []).filter((r) => types.includes(r.type) && r.quantity > 0);
  const qty = matched.reduce((sum, r) => sum + Math.max(0, r.quantity), 0);
  if (qty <= 0) return '—';
  const leq = fittingEquivalentLengthM(matched, dnMm / 1000, 0.02);
  return `${qty} 个 / ${leq.toFixed(2)} m`;
}

function eqSideTotal(
  rows: FittingRow[] | undefined,
  lengthM: number,
  dnMm: number,
  backendEq?: number,
): string {
  const leq =
    backendEq ?? fittingEquivalentLengthM(rows, dnMm / 1000, 0.02);
  return (Math.max(0, lengthM) + Math.max(0, leq)).toFixed(2) + ' m';
}

function calcPipeDpKpa(
  flowM3H: number,
  dnMm: number,
  lengthM: number,
  fittingsLeqM: number,
  densityKgM3: number,
  viscosityCp: number,
): number {
  if (flowM3H <= 0 || dnMm <= 0 || densityKgM3 <= 0) return 0;
  const d = dnMm / 1000;
  const area = (Math.PI * d * d) / 4;
  const v = flowM3H / 3600 / area;
  const mu = Math.max(viscosityCp, 0.001) * 1e-3;
  const re = (densityKgM3 * v * d) / mu;
  const f = re < 2300 ? 64 / Math.max(re, 1e-9) : 0.3164 / Math.pow(re, 0.25);
  const totalLength = Math.max(0, lengthM) + Math.max(0, fittingsLeqM);
  const dpPa = (f * (totalLength / d) * densityKgM3 * v * v) / 2;
  return dpPa / 1000;
}

function parsePipeDn(size: string, fallback: number): number {
  const dn = size.match(/DN\s*(\d+(?:\.\d+)?)/i) ?? size.match(/(\d+(?:\.\d+)?)/);
  if (!dn) return fallback;
  const n = Number(dn[1]);
  return Number.isFinite(n) && n > 0 ? n : fallback;
}

function curvePointsFor(
  curve: PumpCurveInput | undefined,
  designFlowM3H: number,
): PumpCurvePointResult[] {
  const c = curve ?? DEFAULT_CURVE;
  const ratedFlow = c.rated_flow_m3_h > 0 ? c.rated_flow_m3_h : Math.max(1, designFlowM3H);
  const maxFlow = Math.max(ratedFlow * 1.3, designFlowM3H * 1.15, ratedFlow + 1);
  const ratedHead = c.rated_head_m > 0 ? c.rated_head_m : 30;
  const shutoff = c.shutoff_head_m > 0 ? c.shutoff_head_m : ratedHead * 1.2;
  const eta = Math.min(1, Math.max(0.01, c.rated_efficiency > 0 ? c.rated_efficiency : 0.7));
  const npshr = c.npshr_m > 0 ? c.npshr_m : 2.5;
  return [
    { flow_m3_h: 0, head_m: shutoff, efficiency: Math.max(0.01, eta * 0.7), npshr_m: npshr },
    { flow_m3_h: ratedFlow, head_m: ratedHead, efficiency: eta, npshr_m: npshr },
    {
      flow_m3_h: maxFlow,
      head_m: Math.max(0.1, ratedHead * 0.6),
      efficiency: Math.max(0.01, eta * 0.85),
      npshr_m: npshr * 1.3,
    },
  ];
}

interface LocalEstimate {
  g: PumpGeneral;
  specs: PumpSpecs;
  rho: number;
  mu: number;
  designFlow: number;
  suctionEq: number;
  dischargeEq: number;
  suctionLineDp: number;
  suctionEquipmentDp: number;
  strainerDp: number;
  dischargeLineDp: number;
  dischargeEquipmentDp: number;
  flowElementDp: number;
  controlValveDp: number;
  suctionPressureKpa: number;
  suctionHead: number;
  npshAvailable: number;
  dischargePressureKpa: number;
  dischargeHead: number;
  diffKpa: number;
  diffHead: number;
  designHead: number;
  hydraulicPower: number;
  estimatedPower: number;
  shaftPower: number;
  suctionStaticHead: number;
  dischargeStaticHead: number;
}

function estimateLocal(input: PumpInput, suctionEq: number, dischargeEq: number): LocalEstimate {
  const g = input.general ?? DEFAULT_GENERAL;
  const specs = input.specs ?? DEFAULT_SPECS;
  const rho = g.density_kg_m3 > 0 ? g.density_kg_m3 : 1000;
  const mu = g.viscosity_cp > 0 ? g.viscosity_cp : 1.0;
  const designFlow =
    input.flow.design > 0
      ? input.flow.design
      : input.flow.normal * (1 + (g.design_margin_flow_pct ?? 0) / 100);

  const suctionLineDp = calcPipeDpKpa(
    designFlow,
    input.suction.pipe_dn,
    input.suction.pipe_length_m ?? 0,
    suctionEq,
    rho,
    mu,
  );
  const suctionEquipmentDp = input.suction.equipment_dp_kpa ?? 0;
  const strainerDp = input.suction.strainer_dp_kpa ?? 0;
  const dischargeLineDp = calcPipeDpKpa(
    designFlow,
    input.discharge.pipe_dn ?? 125,
    input.discharge.pipe_length_m ?? 0,
    dischargeEq,
    rho,
    mu,
  );
  // 调节阀压降不是输入值：按出口系统动态压降的阀权度 ≈ 1/3 派生
  // （ΔPv = S/(1-S) · ΔP_other；S=1/3 时 0.5 × 其他动态压降）。
  const itemsDp = Object.entries(input.discharge.equipment_dp_items ?? {}).reduce(
    (sum, [key, v]) =>
      key === 'control_valve' ? sum : sum + (Number.isFinite(v) ? v : 0),
    0,
  );
  const dischargeEquipmentDp = (input.discharge.equipment_dp_kpa ?? 0) + itemsDp;
  const flowElementDp = input.discharge.flow_element_dp_kpa ?? 0;
  const controlValveDp = (dischargeLineDp + dischargeEquipmentDp + flowElementDp) * 0.5;

  const centre = specs.centre_line_elevation_m;
  const suctionStaticHead = input.suction.liquid_level_m - centre;
  const suctionPressureKpa =
    input.suction.vessel_pressure_mpa * 1000 +
    (rho * G_ACCEL * suctionStaticHead) / 1000 -
    suctionLineDp -
    suctionEquipmentDp -
    strainerDp;
  const suctionHead = (suctionPressureKpa * 1000) / (rho * G_ACCEL);
  // 汽蚀余量必须用绝对压力：容器压力为表压 (MPaG)，先换算到绝压。
  const npshAvailable =
    ((suctionPressureKpa + ATM_MPA * 1000 - (g.vapour_pressure_kpa ?? 0)) * 1000) /
    (rho * G_ACCEL);

  const dischargeLevel =
    input.discharge.liquid_level_elevation_m ??
    centre + (input.discharge.static_head_m ?? 0);
  const dischargeStaticHead = dischargeLevel - centre;
  const dischargePressureKpa =
    input.discharge.vessel_pressure_mpa * 1000 +
    (rho * G_ACCEL * dischargeStaticHead) / 1000 +
    dischargeLineDp +
    dischargeEquipmentDp +
    flowElementDp +
    controlValveDp;
  const dischargeHead = (dischargePressureKpa * 1000) / (rho * G_ACCEL);

  const diffKpa = dischargePressureKpa - suctionPressureKpa;
  const diffHead = (diffKpa * 1000) / (rho * G_ACCEL);
  const designHead = diffHead * (1 + (specs.design_margin_head_pct ?? 0) / 100);
  const hydraulicPower = (diffKpa * designFlow) / 3600;
  const pumpEff = Math.min(1, Math.max(0.01, input.efficiency.pump || 0.7));
  const motorEff = Math.min(1, Math.max(0.01, input.efficiency.motor || 0.95));
  const shaftPower = hydraulicPower / pumpEff;
  const estimatedPower = shaftPower / motorEff;

  return {
    g,
    specs,
    rho,
    mu,
    designFlow,
    suctionEq,
    dischargeEq,
    suctionLineDp,
    suctionEquipmentDp,
    strainerDp,
    dischargeLineDp,
    dischargeEquipmentDp,
    flowElementDp,
    controlValveDp,
    suctionPressureKpa,
    suctionHead,
    npshAvailable,
    dischargePressureKpa,
    dischargeHead,
    diffKpa,
    diffHead,
    designHead,
    hydraulicPower,
    estimatedPower,
    shaftPower,
    suctionStaticHead,
    dischargeStaticHead,
  };
}

function localResult(
  input: PumpInput,
  est: LocalEstimate,
): PumpResult {
  const curvePoints = curvePointsFor(input.curve, est.designFlow);
  const totalLength =
    Math.max(0, input.suction.pipe_length_m ?? 0) +
    est.suctionEq +
    Math.max(0, input.discharge.pipe_length_m ?? 0) +
    est.dischargeEq;
  const dp_breakdown: PumpDpSegment[] = [
    { segment: '入口管道/管件', dp_kpa: est.suctionLineDp },
    { segment: '入口设备', dp_kpa: est.suctionEquipmentDp },
    { segment: '入口过滤器', dp_kpa: est.strainerDp },
    { segment: '出口管道/管件', dp_kpa: est.dischargeLineDp },
    { segment: '出口设备', dp_kpa: est.dischargeEquipmentDp },
    { segment: '流量元件', dp_kpa: est.flowElementDp },
    { segment: '控制阀（自动分配）', dp_kpa: est.controlValveDp },
  ];
  return {
    head_m: Math.round(est.designHead * 100) / 100,
    npsh_m: Math.round(est.npshAvailable * 100) / 100,
    power_kw: Math.round(est.estimatedPower * 100) / 100,
    design_pressure_mpa:
      (Math.max(est.dischargePressureKpa, est.suctionPressureKpa) / 1000) * 1.1,
    control_valve_kv:
      est.controlValveDp > 0
        ? Math.round((est.designFlow / Math.sqrt(est.controlValveDp)) * 10) / 10
        : 0,
    equivalent_length_m: totalLength,
    dp_breakdown,
    design_flow_m3_h: Math.round(est.designFlow * 100) / 100,
    suction_pressure_mpa: est.suctionPressureKpa / 1000,
    suction_head_m: est.suctionHead,
    npsh_available_m: est.npshAvailable,
    npsh_required_m: input.curve?.npshr_m ?? est.specs.required_npsh_m,
    npsh_design_margin_m: est.specs.npsh_design_margin_m,
    discharge_pressure_mpa: est.dischargePressureKpa / 1000,
    discharge_head_m: est.dischargeHead,
    differential_pressure_kpa: est.diffKpa,
    differential_head_m: est.diffHead,
    net_head_m: est.diffHead,
    discharge_dn: input.discharge.pipe_dn ?? 125,
    control_valve_dp_kpa: est.controlValveDp,
    hydraulic_power_kw: est.hydraulicPower,
    estimated_power_kw: est.estimatedPower,
    suction_equivalent_length_m: est.suctionEq,
    discharge_equivalent_length_m: est.dischargeEq,
    shaft_power_kw: est.shaftPower,
    motor_power_kw: est.estimatedPower,
    motor_selected_power_kw: est.specs.motor_rated_power_kw,
    curve_points: curvePoints,
  };
}

function NumField({
  label,
  testId,
  value,
  onChange,
  step,
  min,
  max,
  className,
  disabled,
  extra,
}: {
  label: string;
  testId?: string;
  value: number | undefined;
  onChange: (v: number) => void;
  step?: number;
  min?: number;
  max?: number;
  className?: string;
  disabled?: boolean;
  extra?: string;
}): JSX.Element {
  return (
    <Form.Item label={label} extra={extra}>
      <InputNumber
        data-testid={testId}
        value={value}
        step={step ?? 1}
        min={min}
        max={max}
        disabled={disabled}
        className={className}
        style={{ width: '100%' }}
        onChange={(v) => onChange(v ?? 0)}
      />
    </Form.Item>
  );
}

function FittingRowsEditor({
  prefix,
  rows,
  onChange,
}: {
  prefix: string;
  rows: FittingRow[];
  onChange: (rows: FittingRow[]) => void;
}): JSX.Element {
  const update = (idx: number, patch: Partial<FittingRow>) => {
    onChange(rows.map((r, i) => (i === idx ? { ...r, ...patch } : r)));
  };
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      {rows.map((row, idx) => (
        <Space key={idx} align="start" style={{ width: '100%' }} wrap>
          <Select
            style={{ width: 150 }}
            value={row.type}
            data-testid={`${prefix}-type-${idx}`}
            onChange={(v) => update(idx, { type: v })}
            options={FITTING_OPTIONS.map((o) => ({ value: o.value, label: o.label }))}
          />
          <Input
            style={{ width: 100 }}
            placeholder="规格/DN"
            value={row.size ?? ''}
            data-testid={`${prefix}-size-${idx}`}
            onChange={(e) => update(idx, { size: e.target.value })}
          />
          <InputNumber
            style={{ width: 90 }}
            min={1}
            value={row.quantity}
            data-testid={`${prefix}-qty-${idx}`}
            onChange={(v) => update(idx, { quantity: Math.max(1, v ?? 1) })}
            suffix="个"
          />
          <InputNumber
            style={{ width: 100 }}
            placeholder="K(选填)"
            value={row.K}
            onChange={(v) => update(idx, { K: v ?? undefined })}
          />
          <Button
            danger
            size="small"
            onClick={() => onChange(rows.filter((_, i) => i !== idx))}
          >
            删除
          </Button>
        </Space>
      ))}
      <Button
        type="dashed"
        data-testid={`${prefix}-add`}
        onClick={() =>
          onChange([...rows, { type: 'elbow_90', quantity: 1, size: '' }])
        }
      >
        + 添加管件
      </Button>
    </Space>
  );
}

function eqLengthFromChain(
  chain: PumpChainLite | undefined,
  pipeDnMm: number,
  fallback: number,
): number {
  const f = chain?.friction_factor ?? 0;
  const k = chain?.total_K ?? 0;
  if (f > 0 && k > 0) return (k * (pipeDnMm / 1000)) / f;
  return fallback;
}

export function PumpComputePage({
  streams: streamsProp,
  onCalculate,
  onCreateOutletStream,
}: Props): JSX.Element {
  const streams = useComputeStreams(streamsProp);
  const { projectId, workspaceId } = useProjectScope();
  const [pipeLines, setPipeLines] = useState<PipeLineListRow[]>([]);
  const [input, setInput] = useState<Partial<PumpInput>>({
    ...DEFAULT_INPUT,
    general: { ...DEFAULT_GENERAL },
    specs: { ...DEFAULT_SPECS },
    suction: { ...DEFAULT_INPUT.suction!, fittings: [...DEFAULT_SUCTION_FITTINGS] },
    discharge: {
      ...DEFAULT_INPUT.discharge!,
      fittings: [...DEFAULT_DISCHARGE_FITTINGS],
      equipment_dp_items: {},
    },
    flow: { ...DEFAULT_INPUT.flow! },
    efficiency: { ...DEFAULT_INPUT.efficiency! },
    curve: { ...DEFAULT_CURVE },
  });
  const { format: equipmentFormat } = useEquipmentCodeFormat(projectId);
  const pumpEquipmentNo = input.general?.equipment_number ?? '';
  const equipmentTagError = useEquipmentCodeTagError(projectId, pumpEquipmentNo);
  const [result, setResult] = useState<PumpResult | null>(null);
  const [resultOpen, setResultOpen] = useState(false);
  const [dutyCases, setDutyCases] = useState<PumpDutyCase[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [calcBody, setCalcBody] = useState<Record<string, unknown> | null>(null);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    outletStreamId: string;
    recordHash: string;
    status: 'DRAFT' | 'IN_APPROVAL';
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    api
      .get<PipeLineListRow[]>(`/projects/${projectId}/pipe-line-list`)
      .then((r) => {
        if (!cancelled) setPipeLines(Array.isArray(r.data) ? r.data : []);
      })
      .catch(() => {
        if (!cancelled) setPipeLines([]);
      });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));
  const selectedStream = streams.find((s) => s.stream_id === input.stream_id);
  const streamRead = streamGeneralReadings(selectedStream);
  const general = input.general ?? DEFAULT_GENERAL;
  const generalRef = {
    fluid: streamRead.fluidName != null && general.fluid_pumped === streamRead.fluidName,
    temp: streamRead.temp != null && general.fluid_temperature_c === streamRead.temp,
    maxTemp: streamRead.temp != null && general.max_temperature_c === streamRead.temp,
    density: streamRead.density != null && general.density_kg_m3 === streamRead.density,
    viscosity: streamRead.viscosityCp != null && general.viscosity_cp === streamRead.viscosityCp,
    vapour:
      streamRead.vapourPressureKpa != null &&
      general.vapour_pressure_kpa === streamRead.vapourPressureKpa,
    massFlow:
      streamRead.massFlow != null &&
      general.normal_mass_flow_kg_h === streamRead.massFlow,
  };
  const dutyRows: PumpDutyCase[] = DUTY_CASE_DEFS.map((def) => {
    const saved = dutyCases.find((c) => c.key === def.key);
    const plannedFlow =
      def.key === 'normal'
        ? input.flow?.normal ?? 0
        : def.key === 'min'
          ? input.flow?.min ?? 0
          : input.flow?.design ?? 0;
    return (
      saved ?? {
        key: def.key,
        label: def.label,
        flow_m3_h: plannedFlow,
      }
    );
  });

  const patchGeneral = (p: Partial<PumpGeneral>) =>
    setInput((s) => ({ ...s, general: { ...(s.general ?? DEFAULT_GENERAL), ...p } }));
  const patchSpecs = (p: Partial<PumpSpecs>) =>
    setInput((s) => ({ ...s, specs: { ...(s.specs ?? DEFAULT_SPECS), ...p } }));
  const patchSuction = (p: Partial<PumpSuction>) =>
    setInput((s) => ({ ...s, suction: { ...s.suction!, ...p } }));
  const patchDischarge = (p: Partial<PumpDischarge>) =>
    setInput((s) => ({ ...s, discharge: { ...s.discharge!, ...p } }));
  const patchFlow = (p: Partial<PumpFlow>) =>
    setInput((s) => ({ ...s, flow: { ...s.flow!, ...p } }));
  const patchEfficiency = (p: Partial<PumpEfficiency>) =>
    setInput((s) => ({ ...s, efficiency: { ...s.efficiency!, ...p } }));
  const patchCurve = (p: Partial<PumpCurveInput>) =>
    setInput((s) => ({ ...s, curve: { ...(s.curve ?? DEFAULT_CURVE), ...p } }));

  const suctionEq = fittingEquivalentLengthM(
    input.suction?.fittings,
    (input.suction?.pipe_dn ?? 100) / 1000,
  );
  const dischargeEq = fittingEquivalentLengthM(
    input.discharge?.fittings,
    (input.discharge?.pipe_dn ?? 125) / 1000,
  );

  const selectStream = (streamId: string) => {
    const s = streams.find((x) => x.stream_id === streamId);
    setInput((prev) => {
      const next: Partial<PumpInput> = { ...prev, stream_id: streamId };
      if (s) {
        const r = streamGeneralReadings(s);
        const general = { ...(prev.general ?? DEFAULT_GENERAL) };
        if (r.fluidName) general.fluid_pumped = r.fluidName;
        if (r.temp != null) {
          general.fluid_temperature_c = r.temp;
          // 最高温度不得低于介质温度；无物流专用最高温度字段时跟随所选物流温度。
          general.max_temperature_c = r.temp;
        }
        if (r.density != null) general.density_kg_m3 = r.density;
        if (r.viscosityCp != null) general.viscosity_cp = r.viscosityCp;
        if (r.vapourPressureKpa != null) {
          general.vapour_pressure_kpa = r.vapourPressureKpa;
        }
        if (r.massFlow != null) general.normal_mass_flow_kg_h = r.massFlow;
        next.general = general;
        const flow = { ...(prev.flow ?? DEFAULT_FLOW_FALLBACK) };
        if (r.massFlow != null && general.density_kg_m3 > 0) {
          const vol = r.massFlow / general.density_kg_m3;
          if (vol > 0) {
            flow.normal = vol;
            flow.min = vol * (general.min_flow_factor ?? 0.5);
            flow.design = flow.normal * (general.rated_flow_factor ?? 1.1);
          }
        }
        next.flow = flow;
        if (s.press != null) {
          next.suction = {
            ...(prev.suction ?? DEFAULT_INPUT.suction!),
            vessel_pressure_mpa: s.press,
          };
        }
      }
      return next;
    });
    setDutyCases([]);
  };

  const selectPipe = (side: 'suction' | 'discharge', pipeNo: string | undefined) => {
    const row = pipeLines.find((p) => p.pipe_no === pipeNo);
    if (side === 'suction') {
      patchSuction({
        pipe_no: pipeNo,
        ...(row ? { pipe_dn: parsePipeDn(row.size, input.suction?.pipe_dn ?? 100) } : {}),
      });
    } else {
      // 排出口管径 DN 由后端按流速选型计算，不从管道一览反填为输入
      patchDischarge({ pipe_no: pipeNo });
    }
  };

  const buildChainRef = (
    side: 'suction' | 'discharge',
    est: LocalEstimate,
    finalInput: PumpInput,
  ) => {
    const pipe = side === 'suction' ? finalInput.suction : finalInput.discharge;
    const dnM = Math.max(0.001, (pipe.pipe_dn || (side === 'suction' ? 100 : 125)) / 1000);
    const tempK = (est.g.fluid_temperature_c ?? 25) + 273.15;
    const inletPressurePa =
      (pipe.vessel_pressure_mpa + ATM_MPA + (est.rho * G_ACCEL * (side === 'suction' ? est.suctionStaticHead : est.dischargeStaticHead)) / 1e6) *
      1e6;
    return {
      inlet_pressure_pa: side === 'suction'
        ? (finalInput.suction.vessel_pressure_mpa + ATM_MPA) * 1e6
        : Math.max(inletPressurePa, 101325),
      inlet_temperature_K: tempK,
      parallel_branches: 1,
      segments: [
        {
          fluid_phase: 'LIQUID',
          mass_flow_kg_s: Math.max(1e-6, (est.designFlow / 3600) * est.rho),
          density_kg_m3: est.rho,
          viscosity_pa_s: Math.max(1e-6, est.mu * 1e-3),
          pipe_diameter_m: dnM,
          pipe_roughness_m: Math.max(0, (pipe.roughness_mm ?? 0.046) / 1000),
          length_m: Math.max(0, pipe.pipe_length_m ?? 0),
          inclination_deg: 0,
          elevation_change_m: 0,
          fittings: toApiFittings(pipe.fittings),
        },
      ],
    };
  };

  const buildPumpBody = (finalInput: PumpInput, est: LocalEstimate, responseTag: string) => {
    const curve = finalInput.curve ?? DEFAULT_CURVE;
    const plateFlow =
      curve.rated_flow_m3_h > 0 ? curve.rated_flow_m3_h : est.designFlow;
    const points = curvePointsFor(curve, est.designFlow).map((p) => ({
      flow_m3_s: Math.max(0, p.flow_m3_h) / 3600,
      head_m: p.head_m,
      efficiency: p.efficiency,
      npshr_m: p.npshr_m,
    }));
    const pumpType = VALID_PUMP_TYPES.includes(
      est.specs.pump_type as (typeof VALID_PUMP_TYPES)[number],
    )
      ? est.specs.pump_type
      : 'CENTRIFUGAL';
    const api610 = VALID_API610.includes(
      (est.specs.api610_type ?? 'OH2') as (typeof VALID_API610)[number],
    )
      ? (est.specs.api610_type ?? 'OH2')
      : 'OH2';
    const pumpTag =
      est.g.equipment_number.trim() ||
      computeStreamLabel(
        streams.find((s) => s.stream_id === finalInput.stream_id) ?? {
          stream_id: finalInput.stream_id,
          sign_status: 'DRAFT',
        },
      ) ||
      'P-001';
    return {
      project_id: projectId,
      workspace_id: workspaceId,
      source_stream_id: finalInput.stream_id,
      tag_number: responseTag,
      flow_m3_s: est.designFlow / 3600,
      fluid_density_kg_m3: est.rho,
      fluid_viscosity_pa_s: Math.max(1e-6, est.mu * 1e-3),
      pump_curve: {
        pump_tag: pumpTag,
        pump_type: pumpType,
        api610_type: api610,
        speed_rpm: est.specs.speed_rpm > 0 ? est.specs.speed_rpm : 1500,
        points,
        rated_flow_m3_s: plateFlow / 3600,
        rated_head_m: curve.rated_head_m > 0 ? curve.rated_head_m : 30,
        rated_efficiency: Math.min(
          1,
          Math.max(0.01, curve.rated_efficiency > 0 ? curve.rated_efficiency : 0.7),
        ),
      },
      vapor_pressure_pa: Math.max(0, est.g.vapour_pressure_kpa ?? 0) * 1000,
      system_pressure_pa:
        (finalInput.suction.vessel_pressure_mpa + ATM_MPA) * 1e6,
      suction_pipe_chain: buildChainRef('suction', est, finalInput),
      discharge_pipe_chain: buildChainRef('discharge', est, finalInput),
      speed_rpm: est.specs.speed_rpm > 0 ? est.specs.speed_rpm : 1500,
      elevation_change_m: est.specs.centre_line_elevation_m - finalInput.suction.liquid_level_m,
      efficiency_target:
        finalInput.efficiency.pump > 0 && finalInput.efficiency.pump <= 1
          ? finalInput.efficiency.pump
          : undefined,
      system_input: {
        suction_vessel_pressure_mpa: finalInput.suction.vessel_pressure_mpa,
        discharge_vessel_pressure_mpa: finalInput.discharge.vessel_pressure_mpa,
        suction_liquid_level_m: finalInput.suction.liquid_level_m,
        discharge_liquid_level_m:
          finalInput.discharge.liquid_level_elevation_m ??
          est.specs.centre_line_elevation_m + (finalInput.discharge.static_head_m ?? 0),
        pump_centre_elevation_m: est.specs.centre_line_elevation_m,
        suction_pipe_dn_mm: finalInput.suction.pipe_dn,
        suction_pipe_length_m: finalInput.suction.pipe_length_m ?? 0,
        suction_fittings: toApiFittings(finalInput.suction.fittings),
        suction_roughness_mm: finalInput.suction.roughness_mm ?? 0.046,
        suction_equipment_dp_kpa: finalInput.suction.equipment_dp_kpa ?? 0,
        suction_strainer_dp_kpa: finalInput.suction.strainer_dp_kpa ?? 0,
        discharge_pipe_length_m: finalInput.discharge.pipe_length_m ?? 0,
        discharge_fittings: toApiFittings(finalInput.discharge.fittings),
        discharge_roughness_mm: finalInput.discharge.roughness_mm ?? 0.046,
        discharge_equipment_dp_kpa: finalInput.discharge.equipment_dp_kpa ?? 0,
        discharge_flow_element_dp_kpa: finalInput.discharge.flow_element_dp_kpa ?? 0,
        discharge_equipment_items_dp_kpa: Object.fromEntries(
          Object.entries(finalInput.discharge.equipment_dp_items ?? {}).filter(
            ([key]) => key !== 'control_valve',
          ),
        ),
        design_margin_head_pct: est.specs.design_margin_head_pct ?? 0,
        target_velocity_m_s: 3.0,
      },
    };
  };

  const handleCalculate = async () => {
    if (!input.stream_id) {
      setError('请选择物流');
      return;
    }
    if (equipmentFormat && !pumpEquipmentNo.trim()) {
      setError('请输入设备编号');
      return;
    }
    if (equipmentTagError) {
      setError(equipmentTagError);
      return;
    }
    setError(null);
    const finalInput: PumpInput = {
      ...(input as PumpInput),
      suction: {
        ...(input.suction as PumpSuction),
        fittings_equivalent_length_m: suctionEq,
      },
      discharge: {
        ...(input.discharge as PumpDischarge),
        fittings_equivalent_length_m: dischargeEq,
      },
    };
    const est = estimateLocal(finalInput, suctionEq, dischargeEq);
    const caseFlow = (key: PumpDutyCase['key']) =>
      key === 'normal'
        ? finalInput.flow?.normal ?? 0
        : key === 'min'
          ? finalInput.flow?.min ?? 0
          : finalInput.flow?.design ?? 0;
    const caseLocal = (
      def: { key: PumpDutyCase['key']; label: string },
      flow: number,
    ): PumpDutyCase => {
      if (!(flow > 0)) return { key: def.key, label: def.label, flow_m3_h: flow };
      const ci: PumpInput = {
        ...finalInput,
        flow: { ...finalInput.flow, design: flow },
      };
      const e = estimateLocal(ci, suctionEq, dischargeEq);
      return {
        key: def.key,
        label: def.label,
        flow_m3_h: flow,
        head_m: Math.round(e.designHead * 100) / 100,
        power_kw: Math.round(e.estimatedPower * 100) / 100,
        npsh_available_m: Math.round(e.npshAvailable * 100) / 100,
        npsh_required_m: ci.curve?.npshr_m ?? e.specs.required_npsh_m,
      };
    };
    try {
      if (onCalculate) {
        const r = onCalculate(finalInput);
        if (!r) {
          setError('计算失败：返回空');
          setResult(null);
          setResultOpen(false);
          return;
        }
        setCalcBody(null);
        setSavedInfo(null);
        const maxCase: PumpDutyCase = {
          key: 'max',
          label: '最大工况（design）',
          flow_m3_h: r.design_flow_m3_h ?? est.designFlow,
          head_m: r.head_m,
          power_kw: r.power_kw,
          npsh_available_m: r.npsh_available_m,
          npsh_required_m: r.npsh_required_m,
          check_result: r.overall_check_result,
        };
        setDutyCases(
          DUTY_CASE_DEFS.map((def) =>
            def.key === 'max' ? maxCase : caseLocal(def, caseFlow(def.key)),
          ),
        );
        setResult(r);
        setResultOpen(true);
        return;
      }
      if (!projectId || !workspaceId) {
        setError('缺少项目 / 工作区上下文，无法调用后端计算');
        return;
      }
      if (est.designFlow <= 0) {
        setError('设计流量必须大于 0');
        return;
      }
      if (est.designHead <= 0) {
        setError('计算扬程必须大于 0（请检查出入口压力 / 静扬程 / 压降）');
        return;
      }
      setCalculating(true);
      const tag =
        finalInput.general?.equipment_number.trim() ||
        computeStreamLabel(
          streams.find((s) => s.stream_id === finalInput.stream_id) ?? {
            stream_id: finalInput.stream_id,
            sign_status: 'DRAFT',
          },
        );
      const body = buildPumpBody(finalInput, est, tag);
      const { data } = await api.post<{
        result: PumpBackendResult;
      }>('/pump/calc-chain', body);
      const r = data.result ?? {};
      const selection = r.selection;
      const npsha = r.npsha;
      const op = r.operating_point;
      const sc = r.suction_chain;
      const dc = r.discharge_chain;
      const sys = r.system;
      const dischargeDnMm =
        sys?.discharge_inner_diameter_mm ?? finalInput.discharge.pipe_dn ?? 125;
      const suctionEqRes = eqLengthFromChain(sc, finalInput.suction.pipe_dn, suctionEq);
      const dischargeEqRes = eqLengthFromChain(dc, dischargeDnMm, dischargeEq);
      const suctionDp =
        sys?.suction_line_dp_kpa ??
        (sc?.total_dp_pa != null ? sc.total_dp_pa / 1000 : est.suctionLineDp);
      const dischargeDp =
        sys?.discharge_line_dp_kpa ??
        (dc?.total_dp_pa != null ? dc.total_dp_pa / 1000 : est.dischargeLineDp);
      const valveDp = sys?.control_valve_dp_kpa ?? est.controlValveDp;
      const designHead = sys?.design_head_m ?? est.designHead;
      const netHead = sys?.net_head_m ?? est.diffHead;
      const curvePoints = curvePointsFor(finalInput.curve, est.designFlow);
      const selectedShaft = selection?.estimated_power_kw ?? est.shaftPower;
      const motorEff = Math.min(1, Math.max(0.01, finalInput.efficiency.motor || 0.95));
      const motorPower = selectedShaft / motorEff;
      const hydraulicPower =
        sys?.differential_pressure_kpa != null
          ? (sys.differential_pressure_kpa * est.designFlow) / 3600
          : est.hydraulicPower;
      const out: PumpResult = {
        ...localResult(finalInput, est),
        head_m: Math.round(designHead * 100) / 100,
        net_head_m: netHead,
        differential_head_m: netHead,
        differential_pressure_kpa: sys?.differential_pressure_kpa ?? est.diffKpa,
        suction_pressure_mpa:
          sys?.suction_pressure_kpa != null
            ? sys.suction_pressure_kpa / 1000
            : est.suctionPressureKpa / 1000,
        discharge_pressure_mpa:
          sys?.discharge_pressure_kpa != null
            ? sys.discharge_pressure_kpa / 1000
            : est.dischargePressureKpa / 1000,
        discharge_dn: sys?.discharge_dn ?? finalInput.discharge.pipe_dn,
        control_valve_dp_kpa: valveDp,
        control_valve_kv:
          sys?.control_valve_kv ??
          (valveDp > 0 ? Math.round((est.designFlow / Math.sqrt(valveDp)) * 10) / 10 : 0),
        hydraulic_power_kw: hydraulicPower,
        npsh_m: Math.round((npsha?.npsha_m ?? est.npshAvailable) * 100) / 100,
        power_kw: Math.round(motorPower * 100) / 100,
        npsh_available_m: npsha?.npsha_m ?? est.npshAvailable,
        npsh_required_m: op?.npshr_m ?? finalInput.curve?.npshr_m ?? est.specs.required_npsh_m,
        estimated_power_kw: motorPower,
        shaft_power_kw: selectedShaft,
        motor_power_kw: motorPower,
        motor_selected_power_kw: est.specs.motor_rated_power_kw,
        equivalent_length_m:
          Math.max(0, finalInput.suction.pipe_length_m ?? 0) +
          suctionEqRes +
          Math.max(0, finalInput.discharge.pipe_length_m ?? 0) +
          dischargeEqRes,
        suction_equivalent_length_m: suctionEqRes,
        discharge_equivalent_length_m: dischargeEqRes,
        suction_dp_kpa: suctionDp,
        discharge_dp_kpa: dischargeDp,
        suction_velocity_m_s: sc?.velocity_m_s,
        discharge_velocity_m_s: sys?.discharge_velocity_m_s ?? dc?.velocity_m_s,
        suction_reynolds: sc?.reynolds,
        discharge_reynolds: dc?.reynolds,
        suction_friction_factor: sc?.friction_factor,
        discharge_friction_factor: dc?.friction_factor,
        dp_breakdown: [
          { segment: '入口管道/管件', dp_kpa: suctionDp },
          { segment: '入口设备', dp_kpa: est.suctionEquipmentDp },
          { segment: '入口过滤器', dp_kpa: est.strainerDp },
          { segment: '出口管道/管件', dp_kpa: dischargeDp },
          {
            segment: '出口设备',
            dp_kpa: sys?.discharge_equipment_dp_kpa ?? est.dischargeEquipmentDp,
          },
          {
            segment: '流量元件',
            dp_kpa: sys?.discharge_flow_element_dp_kpa ?? est.flowElementDp,
          },
          { segment: '控制阀（自动分配）', dp_kpa: valveDp },
        ],
        backend: r,
        overall_check_result: r.overall_check_result,
        overall_check_result_reason: r.overall_check_result_reason,
        overall_confidence: r.overall_confidence,
        curve_points: curvePoints,
      };
      const maxCase: PumpDutyCase = {
        key: 'max',
        label: '最大工况（design）',
        flow_m3_h: est.designFlow,
        head_m: out.head_m,
        power_kw: out.power_kw,
        npsh_available_m: out.npsh_available_m,
        npsh_required_m: out.npsh_required_m,
        check_result: out.overall_check_result,
      };
      const extraCases = await Promise.all(
        DUTY_CASE_DEFS.filter((def) => def.key !== 'max').map(async (def) => {
          const flow = caseFlow(def.key);
          if (!(flow > 0)) return caseLocal(def, flow);
          const ci: PumpInput = {
            ...finalInput,
            flow: { ...finalInput.flow, design: flow },
          };
          const caseEst = estimateLocal(ci, suctionEq, dischargeEq);
          try {
            const { data: caseData } = await api.post<{ result: PumpBackendResult }>(
              '/pump/calc-chain',
              buildPumpBody(ci, caseEst, tag),
            );
            const cr = caseData.result ?? {};
            const cShaft = cr.selection?.estimated_power_kw ?? caseEst.shaftPower;
            return {
              key: def.key,
              label: def.label,
              flow_m3_h: flow,
              head_m: cr.system?.design_head_m ?? Math.round(caseEst.designHead * 100) / 100,
              power_kw: Math.round((cShaft / motorEff) * 100) / 100,
              npsh_available_m:
                cr.npsha?.npsha_m ?? Math.round(caseEst.npshAvailable * 100) / 100,
              npsh_required_m:
                cr.operating_point?.npshr_m ??
                ci.curve?.npshr_m ??
                caseEst.specs.required_npsh_m,
              check_result: cr.overall_check_result,
            } satisfies PumpDutyCase;
          } catch {
            return caseLocal(def, flow);
          }
        }),
      );
      setDutyCases(
        DUTY_CASE_DEFS.map((def) =>
          def.key === 'max'
            ? maxCase
            : extraCases.find((c) => c.key === def.key) ?? caseLocal(def, caseFlow(def.key)),
        ),
      );
      setCalcBody(body);
      setSavedInfo(null);
      setResult(out);
      setResultOpen(true);
    } catch (e: unknown) {
      setError(errorText(e, e instanceof Error ? e.message : '未知错误'));
      setCalcBody(null);
      setSavedInfo(null);
      setDutyCases([]);
      setResult(null);
      setResultOpen(false);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<typeof savedInfo> => {
    if (savedInfo) return savedInfo;
    if (!calcBody) return null;
    setSaving(true);
    setError(null);
    try {
      const { data } = await api.post<{
        pump_result_id: string;
        outlet_stream_id: string;
        record_hash: string;
        sign_status: string;
      }>('/pump/results', calcBody);
      const info = {
        id: data.pump_result_id,
        outletStreamId: data.outlet_stream_id,
        recordHash: data.record_hash,
        status: 'DRAFT' as const,
      };
      setSavedInfo(info);
      setResult((prev) =>
        prev
          ? {
              ...prev,
              pump_result_id: data.pump_result_id,
              outlet_stream_id: data.outlet_stream_id,
              record_hash: data.record_hash,
            }
          : prev,
      );
      message.success('计算结果已保存');
      return info;
    } catch (e: unknown) {
      setError(errorText(e, e instanceof Error ? e.message : '保存失败'));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!calcBody) return;
    if (savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval('PumpResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (e: unknown) {
      setError(errorText(e, e instanceof Error ? e.message : '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  useAutoRecalcOnStreamChecked({
    streams,
    streamId: input.stream_id,
    hasResult: result !== null,
    onRecalc: () => void handleCalculate(),
  });

  const dpColumns: StrictColumns<PumpDpSegment> = [
    { title: '段', dataIndex: 'segment' },
    {
      title: '压降 (kPa)',
      dataIndex: 'dp_kpa',
      render: (v: number) => v.toFixed(2),
    },
  ];

  const curveColumns: StrictColumns<PumpCurvePointResult> = [
    {
      title: '流量 (m³/h)',
      dataIndex: 'flow_m3_h',
      render: (v: number) => v.toFixed(2),
    },
    {
      title: '扬程 (m)',
      dataIndex: 'head_m',
      render: (v: number) => v.toFixed(2),
    },
    {
      title: '效率',
      dataIndex: 'efficiency',
      render: (v: number) => v.toFixed(3),
    },
    {
      title: 'NPSHr (m)',
      dataIndex: 'npshr_m',
      render: (v: number) => v.toFixed(2),
    },
  ];

  const pipeOptions = pipeLines.map((p) => ({
    value: p.pipe_no,
    label: `${p.pipe_no} · ${p.size}${p.fluid_name ? ` · ${p.fluid_name}` : ''}`,
  }));

  const suctionPipe = pipeLines.find((p) => p.pipe_no === input.suction?.pipe_no);
  const dischargePipe = pipeLines.find((p) => p.pipe_no === input.discharge?.pipe_no);
  const backend = result?.backend;
  const checkColor = (v: string | undefined) =>
    v === 'PASS' ? 'green' : v === 'FAIL' ? 'red' : 'orange';

  // 样本格式（Pump Calculation 计算书）所需的展示数据
  const gDisplay = input.general ?? DEFAULT_GENERAL;
  const specsDisplay = input.specs ?? DEFAULT_SPECS;
  const flowDisplay = input.flow ?? DEFAULT_FLOW_FALLBACK;
  const rhoDisplay = gDisplay.density_kg_m3 > 0 ? gDisplay.density_kg_m3 : 1000;
  const suctionDnMm = input.suction?.pipe_dn ?? 100;
  const dischargeInnerDnMm =
    backend?.system?.discharge_inner_diameter_mm ??
    input.discharge?.pipe_dn ??
    125;
  const suctionLengthM = Math.max(0, input.suction?.pipe_length_m ?? 0);
  const dischargeLengthM = Math.max(0, input.discharge?.pipe_length_m ?? 0);
  const suctionStaticHeadM =
    (input.suction?.liquid_level_m ?? specsDisplay.centre_line_elevation_m) -
    specsDisplay.centre_line_elevation_m;
  const dischargeStaticHeadM =
    backend?.system?.discharge_static_head_m ??
    (input.discharge?.liquid_level_elevation_m ??
      specsDisplay.centre_line_elevation_m +
        (input.discharge?.static_head_m ?? 0)) -
      specsDisplay.centre_line_elevation_m;
  const suctionEquipDpKpa =
    (input.suction?.equipment_dp_kpa ?? 0) +
    (input.suction?.strainer_dp_kpa ?? 0);
  const suctionLineDpKpa = result?.suction_dp_kpa ?? 0;
  const suctionTotalDpKpa = suctionLineDpKpa + suctionEquipDpKpa;
  const suctionTotalDpM =
    (suctionTotalDpKpa * 1000) / (rhoDisplay * G_ACCEL);
  const suctionMinHeadM = suctionStaticHeadM - suctionTotalDpM;
  const dischargeItemsDpKpa = Object.entries(
    input.discharge?.equipment_dp_items ?? {},
  ).reduce(
    (sum, [key, v]) =>
      key === 'control_valve' ? sum : sum + (Number.isFinite(v) ? v : 0),
    0,
  );
  const dischargeEquipDpKpa =
    (input.discharge?.equipment_dp_kpa ?? 0) +
    dischargeItemsDpKpa +
    (input.discharge?.flow_element_dp_kpa ?? 0);
  const dischargeLineDpKpa = result?.discharge_dp_kpa ?? 0;
  const valveDpKpa = result?.control_valve_dp_kpa ?? 0;
  const dischargeTotalDpKpa =
    dischargeLineDpKpa + dischargeEquipDpKpa + valveDpKpa;
  const dischargeTotalDpM =
    (dischargeTotalDpKpa * 1000) / (rhoDisplay * G_ACCEL);
  const netHeadM = result?.net_head_m ?? result?.differential_head_m ?? 0;
  const vapourPressureMpa = (gDisplay.vapour_pressure_kpa ?? 0) / 1000;
  const npshMarginM =
    (result?.npsh_available_m ?? 0) - (result?.npsh_required_m ?? 0);
  const pumpEffPct = (input.efficiency?.pump ?? 0.7) * 100;
  const motorEffPct = (input.efficiency?.motor ?? 0.95) * 100;
  const eqRows: EqRow[] = [
    {
      key: 'dn',
      item: '管径 DN',
      suction: `DN${fmtNum(suctionDnMm, 0)}`,
      discharge:
        result?.discharge_dn != null
          ? `DN${result.discharge_dn}（内径 ${fmtNum(dischargeInnerDnMm, 1)} mm）`
          : '计算后生成',
    },
    {
      key: 'service',
      item: '管线号',
      suction: input.suction?.pipe_no || '—',
      discharge: input.discharge?.pipe_no || '—',
    },
    {
      key: 'tube',
      item: '直管',
      suction: `${suctionLengthM.toFixed(1)} m`,
      discharge: `${dischargeLengthM.toFixed(1)} m`,
    },
    ...EQ_CATEGORIES.map((cat) => ({
      key: cat.key,
      item: cat.label,
      suction: eqFittingText(input.suction?.fittings, cat.types, suctionDnMm),
      discharge: eqFittingText(
        input.discharge?.fittings,
        cat.types,
        dischargeInnerDnMm,
      ),
    })),
    {
      key: 'total',
      item: '合计',
      suction: eqSideTotal(
        input.suction?.fittings,
        suctionLengthM,
        suctionDnMm,
        result?.suction_equivalent_length_m,
      ),
      discharge: eqSideTotal(
        input.discharge?.fittings,
        dischargeLengthM,
        dischargeInnerDnMm,
        result?.discharge_equivalent_length_m,
      ),
    },
  ];
  const eqColumns: StrictColumns<EqRow> = [
    { title: '项目', dataIndex: 'item', width: 86 },
    { title: '吸入', dataIndex: 'suction' },
    { title: '排出', dataIndex: 'discharge' },
  ];

  return (
    <div data-testid="pump-compute-page">
      <PageHeader
        title="PUMP 计算"
        module="PUMP"
        actions={
          <Space>
            <Button
              data-testid="pump-calculate"
              loading={calculating}
              onClick={() => void handleCalculate()}
            >
              计算
            </Button>
            {result && !resultOpen && (
              <Button data-testid="pump-view-result" onClick={() => setResultOpen(true)}>
                查看结果
              </Button>
            )}
            <Button
              data-testid="pump-save"
              loading={saving}
              disabled={!result || !calcBody || Boolean(savedInfo) || submitting}
              onClick={() => void handleSave()}
            >
              保存
            </Button>
            <Button
              type="primary"
              data-testid="pump-submit-review"
              loading={submitting}
              disabled={
                !result ||
                !calcBody ||
                savedInfo?.status === 'IN_APPROVAL' ||
                saving
              }
              onClick={() => void handleSubmitReview()}
            >
              提交校审
            </Button>
            <Button
              data-testid="pump-create-outlet"
              disabled={!result}
              onClick={() => result && onCreateOutletStream?.(input as PumpInput, result)}
            >
              创建出口物流
            </Button>
            {savedInfo && (
              <Tag
                data-testid="pump-save-status"
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'default'}
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      {error && (
        <Alert
          type="error"
          message={error}
          data-testid="pump-error"
          style={{ marginBottom: 12 }}
        />
      )}

      <Row gutter={16}>
        <Col span={24}>
          <Card title="输入条件" size="small">
            <Tabs
              data-testid="pump-input-tabs"
              defaultActiveKey="suction"
              items={[
                {
                  key: 'suction',
                  label: <span data-testid="pump-tab-suction">吸入口</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item label="物流" required>
                        <Select
                          data-testid="pump-stream-select"
                          placeholder="选择物流（DRAFT / CHECKED）"
                          value={input.stream_id}
                          onChange={selectStream}
                          options={calcStreams.map((s) => ({
                            value: s.stream_id,
                            label: computeStreamLabel(s),
                          }))}
                        />
                      </Form.Item>
                      <Form.Item label="入口管道号（取自管道计算模块，可选）">
                        <Select
                          data-testid="pump-suction-pipe-no"
                          allowClear
                          showSearch
                          optionFilterProp="label"
                          placeholder="选择管道号"
                          value={input.suction?.pipe_no}
                          onChange={(v) => selectPipe('suction', v)}
                          options={pipeOptions}
                        />
                        {suctionPipe && (
                          <Typography.Text type="secondary" data-testid="pump-suction-pipe-info">
                            {suctionPipe.size} · {suctionPipe.material}
                            {suctionPipe.pipe_class ? ` · ${suctionPipe.pipe_class}` : ''}
                          </Typography.Text>
                        )}
                      </Form.Item>
                      <NumField
                        label="容器压力 (MPa)"
                        testId="pump-suction-p"
                        value={input.suction?.vessel_pressure_mpa}
                        step={0.05}
                        onChange={(v) => patchSuction({ vessel_pressure_mpa: v })}
                      />
                      <NumField
                        label="吸入液位标高 (m，相对基准)"
                        testId="pump-suction-level"
                        value={input.suction?.liquid_level_m}
                        step={0.1}
                        onChange={(v) => patchSuction({ liquid_level_m: v })}
                      />
                      <NumField
                        label="管径 DN"
                        testId="pump-suction-dn"
                        value={input.suction?.pipe_dn}
                        onChange={(v) => patchSuction({ pipe_dn: v })}
                      />
                      <NumField
                        label="入口管道长度 (m)"
                        testId="pump-suction-pipe-length"
                        value={input.suction?.pipe_length_m}
                        step={0.5}
                        min={0}
                        onChange={(v) => patchSuction({ pipe_length_m: v })}
                      />
                      <Form.Item label="入口管件（类型 / 规格 / 数量，K 自动计算）">
                        <FittingRowsEditor
                          prefix="pump-suction-fitting"
                          rows={input.suction?.fittings ?? []}
                          onChange={(rows) => patchSuction({ fittings: rows })}
                        />
                        <Typography.Text type="secondary">
                          K 合计 <span className="value-calculated">{fittingsKSum(input.suction?.fittings).toFixed(2)}</span>
                        </Typography.Text>
                      </Form.Item>
                      <Form.Item label="入口管件当量长度 (m，按 K·D/f 自动计算)">
                        <InputNumber
                          data-testid="pump-suction-fittings-length"
                          value={Math.round(suctionEq * 100) / 100}
                          disabled
                          className="value-calculated"
                          style={{ width: '100%' }}
                        />
                      </Form.Item>
                      <NumField
                        label="入口粗糙度 (mm)"
                        testId="pump-suction-roughness"
                        value={input.suction?.roughness_mm}
                        step={0.001}
                        min={0}
                        onChange={(v) => patchSuction({ roughness_mm: v })}
                      />
                      <NumField
                        label="入口设备压降 (kPa)"
                        testId="pump-suction-equipment-dp"
                        value={input.suction?.equipment_dp_kpa}
                        step={1}
                        min={0}
                        onChange={(v) => patchSuction({ equipment_dp_kpa: v })}
                      />
                      <NumField
                        label="入口过滤器压降 (kPa)"
                        testId="pump-suction-strainer-dp"
                        value={input.suction?.strainer_dp_kpa}
                        step={1}
                        min={0}
                        onChange={(v) => patchSuction({ strainer_dp_kpa: v })}
                      />
                    </Form>
                  ),
                },
                {
                  key: 'discharge',
                  label: <span data-testid="pump-tab-discharge">排出口</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item label="出口管道号（取自管道计算模块，可选）">
                        <Select
                          data-testid="pump-discharge-pipe-no"
                          allowClear
                          showSearch
                          optionFilterProp="label"
                          placeholder="选择管道号"
                          value={input.discharge?.pipe_no}
                          onChange={(v) => selectPipe('discharge', v)}
                          options={pipeOptions}
                        />
                        {dischargePipe && (
                          <Typography.Text type="secondary" data-testid="pump-discharge-pipe-info">
                            {dischargePipe.size} · {dischargePipe.material}
                            {dischargePipe.pipe_class ? ` · ${dischargePipe.pipe_class}` : ''}
                          </Typography.Text>
                        )}
                      </Form.Item>
                      <NumField
                        label="容器压力 (MPa)"
                        testId="pump-discharge-p"
                        value={input.discharge?.vessel_pressure_mpa}
                        step={0.05}
                        onChange={(v) => patchDischarge({ vessel_pressure_mpa: v })}
                      />
                      <NumField
                        label="排出液位标高 (m，相对基准；未填用静扬程)"
                        testId="pump-discharge-level"
                        value={input.discharge?.liquid_level_elevation_m}
                        step={0.5}
                        onChange={(v) => patchDischarge({ liquid_level_elevation_m: v })}
                      />
                      <Form.Item label="静扬程 (m，按排出液位与泵中心线自动计算)">
                        <InputNumber
                          data-testid="pump-discharge-head"
                          value={
                            (input.discharge?.liquid_level_elevation_m ??
                              (input.specs?.centre_line_elevation_m ??
                                DEFAULT_SPECS.centre_line_elevation_m)) -
                            (input.specs?.centre_line_elevation_m ??
                              DEFAULT_SPECS.centre_line_elevation_m)
                          }
                          disabled
                          className="value-calculated"
                          style={{ width: '100%' }}
                        />
                      </Form.Item>
                      <Form.Item label="管径 DN（按设计流量与目标流速自动计算）">
                        <InputNumber
                          data-testid="pump-discharge-dn"
                          value={result?.discharge_dn}
                          placeholder="计算后生成"
                          disabled
                          className="value-calculated"
                          style={{ width: '100%' }}
                        />
                      </Form.Item>
                      <NumField
                        label="出口管道长度 (m)"
                        testId="pump-discharge-pipe-length"
                        value={input.discharge?.pipe_length_m}
                        step={0.5}
                        min={0}
                        onChange={(v) => patchDischarge({ pipe_length_m: v })}
                      />
                      <Form.Item label="出口管件（类型 / 规格 / 数量，K 自动计算）">
                        <FittingRowsEditor
                          prefix="pump-discharge-fitting"
                          rows={input.discharge?.fittings ?? []}
                          onChange={(rows) => patchDischarge({ fittings: rows })}
                        />
                        <Typography.Text type="secondary">
                          K 合计 <span className="value-calculated">{fittingsKSum(input.discharge?.fittings).toFixed(2)}</span>
                        </Typography.Text>
                      </Form.Item>
                      <Form.Item label="出口管件当量长度 (m，按 K·D/f 自动计算)">
                        <InputNumber
                          data-testid="pump-discharge-fittings-length"
                          value={Math.round(dischargeEq * 100) / 100}
                          disabled
                          className="value-calculated"
                          style={{ width: '100%' }}
                        />
                      </Form.Item>
                      <NumField
                        label="出口粗糙度 (mm)"
                        testId="pump-discharge-roughness"
                        value={input.discharge?.roughness_mm}
                        step={0.001}
                        min={0}
                        onChange={(v) => patchDischarge({ roughness_mm: v })}
                      />
                      <NumField
                        label="出口设备压降 (kPa)"
                        testId="pump-discharge-equipment-dp"
                        value={input.discharge?.equipment_dp_kpa}
                        step={1}
                        min={0}
                        onChange={(v) => patchDischarge({ equipment_dp_kpa: v })}
                      />
                      <NumField
                        label="流量元件压降 (kPa)"
                        testId="pump-discharge-flow-element-dp"
                        value={input.discharge?.flow_element_dp_kpa}
                        step={1}
                        min={0}
                        onChange={(v) => patchDischarge({ flow_element_dp_kpa: v })}
                      />
                      <Form.Item label="出口设备分项压降 (kPa，按样本分项)">
                        <Space direction="vertical" style={{ width: '100%' }}>
                          {[
                            ['heater', '加热炉'],
                            ['vessel', '容器'],
                            ['exchanger', '换热器'],
                            ['air_cooler', '空冷器'],
                            ['steam_generator', '蒸汽发生器'],
                            ['mixer', '混合设备'],
                            ['filter', '过滤设备'],
                            ['orifice', '孔板'],
                            ['flow_meter', '流量计'],
                          ].map(([key, label]) => (
                            <Space key={key}>
                              <Typography.Text style={{ width: 90, display: 'inline-block' }}>
                                {label}
                              </Typography.Text>
                              <InputNumber
                                size="small"
                                min={0}
                                value={input.discharge?.equipment_dp_items?.[key] ?? 0}
                                onChange={(v) =>
                                  patchDischarge({
                                    equipment_dp_items: {
                                      ...(input.discharge?.equipment_dp_items ?? {}),
                                      [key]: v ?? 0,
                                    },
                                  })
                                }
                              />
                            </Space>
                          ))}
                        </Space>
                      </Form.Item>
                    </Form>
                  ),
                },
                {
                  key: 'flow',
                  label: <span data-testid="pump-tab-flow">流量 / 效率</span>,
                  children: (
                    <Form layout="vertical">
                      <NumField
                        label="流量 normal (m³/h)"
                        testId="pump-flow-normal"
                        value={input.flow?.normal}
                        onChange={(v) => patchFlow({ normal: v })}
                      />
                      <NumField
                        label="流量 min (m³/h)"
                        testId="pump-flow-min"
                        value={input.flow?.min}
                        onChange={(v) => patchFlow({ min: v })}
                      />
                      <NumField
                        label="流量 design (m³/h)"
                        testId="pump-flow-design"
                        value={input.flow?.design}
                        onChange={(v) => patchFlow({ design: v })}
                      />
                      <NumField
                        label="Design Margin, Flow (%)"
                        testId="pump-flow-margin"
                        value={input.general?.design_margin_flow_pct}
                        step={1}
                        min={0}
                        onChange={(v) => patchGeneral({ design_margin_flow_pct: v })}
                      />
                      <NumField
                        label="Rated Flow Factor"
                        testId="pump-rated-flow-factor"
                        value={input.general?.rated_flow_factor}
                        step={0.05}
                        min={0}
                        onChange={(v) => patchGeneral({ rated_flow_factor: v })}
                      />
                      <NumField
                        label="Min Flow Factor"
                        testId="pump-min-flow-factor"
                        value={input.general?.min_flow_factor}
                        step={0.05}
                        min={0}
                        onChange={(v) => patchGeneral({ min_flow_factor: v })}
                      />
                      <NumField
                        label="Viscosity Correction Factor"
                        testId="pump-viscosity-correction"
                        value={input.general?.viscosity_correction_factor}
                        step={0.05}
                        min={0}
                        onChange={(v) => patchGeneral({ viscosity_correction_factor: v })}
                      />
                      <NumField
                        label="泵效率"
                        testId="pump-eff-pump"
                        value={input.efficiency?.pump}
                        min={0}
                        max={1}
                        step={0.05}
                        onChange={(v) => patchEfficiency({ pump: v })}
                      />
                      <NumField
                        label="电机效率"
                        testId="pump-eff-motor"
                        value={input.efficiency?.motor}
                        min={0}
                        max={1}
                        step={0.05}
                        onChange={(v) => patchEfficiency({ motor: v })}
                      />
                      <Form.Item label="调节阀压降 (kPa，按出口动态压降自动分配)">
                        <InputNumber
                          data-testid="pump-cv-dp"
                          value={result?.control_valve_dp_kpa}
                          placeholder="计算后生成"
                          disabled
                          className="value-calculated"
                          style={{ width: '100%' }}
                        />
                      </Form.Item>
                    </Form>
                  ),
                },
                {
                  key: 'curve',
                  label: <span data-testid="pump-tab-curve">泵曲线</span>,
                  children: (
                    <Form layout="vertical">
                      <NumField
                        label="额定流量 (m³/h)"
                        testId="pump-curve-rated-flow"
                        value={input.curve?.rated_flow_m3_h}
                        step={10}
                        min={0}
                        onChange={(v) => patchCurve({ rated_flow_m3_h: v })}
                      />
                      <NumField
                        label="额定扬程 (m)"
                        testId="pump-curve-rated-head"
                        value={input.curve?.rated_head_m}
                        step={1}
                        min={0}
                        onChange={(v) => patchCurve({ rated_head_m: v })}
                      />
                      <NumField
                        label="额定效率 (0~1)"
                        testId="pump-curve-rated-eff"
                        value={input.curve?.rated_efficiency}
                        step={0.05}
                        min={0}
                        max={1}
                        onChange={(v) => patchCurve({ rated_efficiency: v })}
                      />
                      <NumField
                        label="额定点 NPSHr (m)"
                        testId="pump-curve-npshr"
                        value={input.curve?.npshr_m}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchCurve({ npshr_m: v })}
                      />
                      <NumField
                        label="关死点扬程 (m)"
                        testId="pump-curve-shutoff"
                        value={input.curve?.shutoff_head_m}
                        step={1}
                        min={0}
                        onChange={(v) => patchCurve({ shutoff_head_m: v })}
                      />
                      <Typography.Text type="secondary">
                        后端按 3 点曲线（关死点 / 额定点 / 最大流量点）线性插值。
                      </Typography.Text>
                    </Form>
                  ),
                },
                {
                  key: 'general',
                  label: <span data-testid="pump-tab-general">基础信息</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item
                        label="Equipment Number"
                        validateStatus={equipmentTagError ? 'error' : undefined}
                        help={equipmentTagError ?? undefined}
                      >
                        <Input
                          data-testid="pump-equipment-no"
                          value={input.general?.equipment_number}
                          onChange={(e) => patchGeneral({ equipment_number: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="Service">
                        <Input
                          data-testid="pump-service"
                          value={input.general?.service}
                          onChange={(e) => patchGeneral({ service: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item
                        label="Fluid Pumped"
                        extra={streamRead.fluidName != null ? '自动取自所选物流' : undefined}
                      >
                        <Input
                          data-testid="pump-fluid-pumped"
                          className={generalRef.fluid ? 'value-reference' : undefined}
                          disabled={streamRead.fluidName != null}
                          value={input.general?.fluid_pumped}
                          onChange={(e) => patchGeneral({ fluid_pumped: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="Duty（正常 / 最小 / 最大工况）">
                        <div data-testid="pump-duty" style={{ display: 'grid', gap: 6 }}>
                          {dutyRows.map((row) => (
                            <div
                              key={row.key}
                              style={{ display: 'flex', alignItems: 'center', gap: 8 }}
                            >
                              <span style={{ width: 120, flexShrink: 0 }}>{row.label}</span>
                              <Input
                                data-testid={`pump-duty-${row.key}`}
                                readOnly
                                className="value-calculated"
                                value={
                                  row.head_m != null
                                    ? `Q ${fmtNum(row.flow_m3_h, 2)} m³/h · H ${fmtNum(row.head_m, 2)} m · NPSHa ${fmtNum(row.npsh_available_m, 2)} m · NPSHr ${fmtNum(row.npsh_required_m, 2)} m · P ${fmtNum(row.power_kw, 2)} kW${row.check_result ? ` · 校核 ${row.check_result}` : ''}`
                                    : `Q ${fmtNum(row.flow_m3_h, 2)} m³/h（待计算）`
                                }
                              />
                            </div>
                          ))}
                        </div>
                      </Form.Item>
                      <NumField
                        label="介质温度 (°C)"
                        testId="pump-fluid-temp"
                        className={generalRef.temp ? 'value-reference' : undefined}
                        disabled={streamRead.temp != null}
                        extra={streamRead.temp != null ? '自动取自所选物流' : undefined}
                        value={input.general?.fluid_temperature_c}
                        onChange={(v) => {
                          const maxT = input.general?.max_temperature_c ?? v;
                          patchGeneral(
                            v > maxT
                              ? { fluid_temperature_c: v, max_temperature_c: v }
                              : { fluid_temperature_c: v },
                          );
                        }}
                      />
                      <NumField
                        label="最高温度 (°C)"
                        testId="pump-max-temp"
                        className={generalRef.maxTemp ? 'value-reference' : undefined}
                        value={input.general?.max_temperature_c}
                        min={input.general?.fluid_temperature_c}
                        onChange={(v) =>
                          patchGeneral({
                            max_temperature_c: Math.max(
                              v,
                              input.general?.fluid_temperature_c ?? v,
                            ),
                          })
                        }
                      />
                      <NumField
                        label="粘度 @ T (cP)"
                        testId="pump-viscosity"
                        className={generalRef.viscosity ? 'value-reference' : undefined}
                        disabled={streamRead.viscosityCp != null}
                        extra={streamRead.viscosityCp != null ? '自动取自所选物流' : undefined}
                        value={input.general?.viscosity_cp}
                        step={0.05}
                        min={0}
                        onChange={(v) => patchGeneral({ viscosity_cp: v })}
                      />
                      <NumField
                        label="密度 @ T (kg/m³)"
                        testId="pump-density"
                        className={generalRef.density ? 'value-reference' : undefined}
                        disabled={streamRead.density != null}
                        extra={
                          streamRead.density != null
                            ? selectedStream?.liquid_density != null
                              ? '自动取自所选物流'
                              : '由所选物流相对密度换算'
                            : undefined
                        }
                        value={input.general?.density_kg_m3}
                        step={10}
                        min={0}
                        onChange={(v) => patchGeneral({ density_kg_m3: v })}
                      />
                      <NumField
                        label="饱和蒸气压 @ max T (kPa)"
                        testId="pump-vapour-pressure"
                        className={generalRef.vapour ? 'value-reference' : undefined}
                        disabled={streamRead.vapourPressureKpa != null}
                        extra={
                          streamRead.vapourPressureKpa != null
                            ? '自动取自所选物流（psi → kPa）'
                            : undefined
                        }
                        value={input.general?.vapour_pressure_kpa}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchGeneral({ vapour_pressure_kpa: v })}
                      />
                      <NumField
                        label="正常质量流量 (kg/h)"
                        testId="pump-mass-flow"
                        className={generalRef.massFlow ? 'value-reference' : undefined}
                        disabled={streamRead.massFlow != null}
                        extra={streamRead.massFlow != null ? '自动取自所选物流' : undefined}
                        value={input.general?.normal_mass_flow_kg_h}
                        step={100}
                        min={0}
                        onChange={(v) => patchGeneral({ normal_mass_flow_kg_h: v })}
                      />
                    </Form>
                  ),
                },
                {
                  key: 'specs',
                  label: <span data-testid="pump-tab-specs">泵规格</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item label="Pump Type">
                        <Select
                          data-testid="pump-type"
                          value={input.specs?.pump_type}
                          onChange={(v) => patchSpecs({ pump_type: v })}
                          options={[
                            { value: 'CENTRIFUGAL', label: '离心泵 (Centrifugal)' },
                            { value: 'MIXED_FLOW', label: '混流泵 (Mixed Flow)' },
                            { value: 'AXIAL', label: '轴流泵 (Axial)' },
                            { value: 'RECIPROCATING', label: '往复泵 (Reciprocating)' },
                            { value: 'POSITIVE_DISPLACEMENT', label: '容积泵 (Positive Displacement)' },
                          ]}
                        />
                      </Form.Item>
                      <Form.Item label="API 610 泵型">
                        <Select
                          data-testid="pump-api610-type"
                          value={input.specs?.api610_type}
                          onChange={(v) => patchSpecs({ api610_type: v })}
                          options={VALID_API610.map((v) => ({ value: v, label: v }))}
                        />
                      </Form.Item>
                      <NumField
                        label="Pump Centre Line Elevation (m above grade)"
                        testId="pump-centre-elevation"
                        value={input.specs?.centre_line_elevation_m}
                        step={0.1}
                        onChange={(v) => patchSpecs({ centre_line_elevation_m: v })}
                      />
                      <NumField
                        label="Max Allowable Installation Height (m)"
                        testId="pump-max-install-height"
                        value={input.specs?.max_allowable_installation_height_m}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchSpecs({ max_allowable_installation_height_m: v })}
                      />
                      <NumField
                        label="Pump Speed (rpm)"
                        testId="pump-speed"
                        value={input.specs?.speed_rpm}
                        step={50}
                        min={0}
                        onChange={(v) => patchSpecs({ speed_rpm: v })}
                      />
                      <Form.Item label="Pump Suction Impeller Type">
                        <Select
                          data-testid="pump-impeller-type"
                          value={input.specs?.suction_impeller_type}
                          onChange={(v) => patchSpecs({ suction_impeller_type: v })}
                          options={[
                            { value: 'SINGLE_SUCTION', label: '单吸 (Single Suction)' },
                            { value: 'DOUBLE_SUCTION', label: '双吸 (Double Suction)' },
                          ]}
                        />
                      </Form.Item>
                      <NumField
                        label="NPSH Design Margin (m)"
                        testId="pump-npsh-margin"
                        value={input.specs?.npsh_design_margin_m}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchSpecs({ npsh_design_margin_m: v })}
                      />
                      <NumField
                        label="Required NPSH (m)"
                        testId="pump-npsh-required"
                        value={input.specs?.required_npsh_m}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchSpecs({ required_npsh_m: v })}
                      />
                      <NumField
                        label="Design Margin, Head (%)"
                        testId="pump-head-margin"
                        value={input.specs?.design_margin_head_pct}
                        step={1}
                        min={0}
                        onChange={(v) => patchSpecs({ design_margin_head_pct: v })}
                      />
                      <Form.Item label="Motor Model">
                        <Input
                          data-testid="pump-motor-model"
                          value={input.specs?.motor_model}
                          onChange={(e) => patchSpecs({ motor_model: e.target.value })}
                        />
                      </Form.Item>
                      <NumField
                        label="Motor Rated Power (kW)"
                        testId="pump-motor-rated-power"
                        value={input.specs?.motor_rated_power_kw}
                        step={1}
                        min={0}
                        onChange={(v) => patchSpecs({ motor_rated_power_kw: v })}
                      />
                      <NumField
                        label="Motor Voltage (V)"
                        testId="pump-motor-voltage"
                        value={input.specs?.motor_voltage_v}
                        step={10}
                        min={0}
                        onChange={(v) => patchSpecs({ motor_voltage_v: v })}
                      />
                      <NumField
                        label="Annual Operating Hours (h)"
                        testId="pump-annual-hours"
                        value={input.specs?.annual_operating_hours}
                        step={100}
                        min={0}
                        onChange={(v) => patchSpecs({ annual_operating_hours: v })}
                      />
                      <Form.Item label="Working / Standby">
                        <Input
                          data-testid="pump-working-standby"
                          value={input.specs?.working_standby}
                          onChange={(e) => patchSpecs({ working_standby: e.target.value })}
                        />
                      </Form.Item>
                      <NumField
                        label="Design Pressure (MPa)"
                        testId="pump-design-pressure"
                        value={input.specs?.design_pressure_mpa}
                        step={0.1}
                        min={0}
                        onChange={(v) => patchSpecs({ design_pressure_mpa: v })}
                      />
                    </Form>
                  ),
                },
              ]}
            />
          </Card>
        </Col>

      </Row>

      <Modal
        open={resultOpen}
        onCancel={() => setResultOpen(false)}
        footer={null}
        width="min(1200px, 92vw)"
        style={{ top: 24 }}
        title="计算结果"
        data-testid="pump-result-modal"
      >
        <div style={{ maxHeight: '72vh', overflowY: 'auto', paddingRight: 8 }}>
          {result && (
            <Card size="small" className="calc-result" data-testid="pump-result-card" bordered={false}>
              <Space direction="vertical" size={16} style={{ width: '100%' }}>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="设计流量 (m³/h)"
                      value={result.design_flow_m3_h}
                      precision={2}
                      data-testid="pump-result-design-flow"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="扬程 (m)"
                      value={result.head_m}
                      precision={2}
                      data-testid="pump-result-head"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="NPSH Available (m)"
                      value={result.npsh_available_m}
                      precision={2}
                      data-testid="pump-result-npsh"
                    />
                  </Col>
                </Row>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="功率 (kW)"
                      value={result.estimated_power_kw}
                      precision={2}
                      data-testid="pump-result-power"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="水力功率 (kW)"
                      value={result.hydraulic_power_kw}
                      precision={2}
                      data-testid="pump-result-hydraulic-power"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="NPSH Required (m)"
                      value={result.npsh_required_m}
                      precision={2}
                      data-testid="pump-result-npsh-required"
                    />
                  </Col>
                </Row>

                {result.overall_check_result && (
                  <Space>
                    <Typography.Text>整体校核：</Typography.Text>
                    <Tag color={checkColor(result.overall_check_result)} data-testid="pump-result-check">
                      {result.overall_check_result}
                    </Tag>
                    {result.overall_confidence && (
                      <Tag data-testid="pump-result-confidence">{result.overall_confidence}</Tag>
                    )}
                    {result.overall_check_result_reason && (
                      <Typography.Text type="secondary">
                        {result.overall_check_result_reason}
                      </Typography.Text>
                    )}
                  </Space>
                )}

                <div data-testid="pump-duty-cases">
                  <Table<PumpDutyCase>
                    size="small"
                    rowKey="key"
                    pagination={false}
                    bordered
                    title={() => 'Duty 分工况核算（正常 / 最小 / 最大）'}
                    dataSource={dutyCases}
                    columns={[
                      { title: '工况', dataIndex: 'label' },
                      {
                        title: '流量 (m³/h)',
                        dataIndex: 'flow_m3_h',
                        render: (v: number) => fmtNum(v, 2),
                      },
                      {
                        title: '扬程 (m)',
                        dataIndex: 'head_m',
                        render: (v?: number) => (v != null ? fmtNum(v, 2) : '—'),
                      },
                      {
                        title: 'NPSHa (m)',
                        dataIndex: 'npsh_available_m',
                        render: (v?: number) => (v != null ? fmtNum(v, 2) : '—'),
                      },
                      {
                        title: 'NPSHr (m)',
                        dataIndex: 'npsh_required_m',
                        render: (v?: number) => (v != null ? fmtNum(v, 2) : '—'),
                      },
                      {
                        title: '功率 (kW)',
                        dataIndex: 'power_kw',
                        render: (v?: number) => (v != null ? fmtNum(v, 2) : '—'),
                      },
                      {
                        title: '校核',
                        dataIndex: 'check_result',
                        render: (v?: string) =>
                          v ? <Tag color={checkColor(v)}>{v}</Tag> : '—',
                      },
                    ]}
                  />
                </div>

                <Descriptions
                  size="small"
                  column={4}
                  data-testid="pump-result-details"
                  title="泵计算书（按样本格式）"
                >
                  <Descriptions.Item label="SERVICE">
                    {gDisplay.service || '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="ITEM / TAG">
                    {gDisplay.equipment_number || '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="FLUID">
                    {gDisplay.fluid_pumped || '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="操作温度 (℃)">
                    {fmtNum(gDisplay.fluid_temperature_c, 1)}
                  </Descriptions.Item>
                  <Descriptions.Item label="密度 (kg/m³)">
                    {fmtNum(gDisplay.density_kg_m3, 1)}
                  </Descriptions.Item>
                  <Descriptions.Item label="粘度 (cP)">
                    {fmtNum(gDisplay.viscosity_cp, 2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="汽化压力 (MPa)">
                    {fmtNum(vapourPressureMpa, 4)}
                  </Descriptions.Item>
                  <Descriptions.Item label="流量 QN / Qmin / QD (m³/h)">
                    {fmtNum(flowDisplay.normal, 1)} / {fmtNum(flowDisplay.min, 1)} /{' '}
                    {fmtNum(flowDisplay.design, 1)}
                  </Descriptions.Item>
                </Descriptions>

                <Row gutter={12} align="top">
                  <Col span={8}>
                    <Card
                      size="small"
                      title="当量长度计算"
                      data-testid="pump-calc-equivalent-length"
                    >
                      <Table<EqRow>
                        size="small"
                        rowKey="key"
                        columns={eqColumns}
                        dataSource={eqRows}
                        pagination={false}
                        bordered
                      />
                    </Card>
                  </Col>

                  <Col span={8}>
                    <Card
                      size="small"
                      title="吸入 / 排出压降"
                      data-testid="pump-calc-pressure-drop"
                    >
                      <Descriptions size="small" column={1} colon>
                        <Descriptions.Item label="吸入管路压降 (line)">
                          {fmtNum(suctionLineDpKpa, 2)} kPa /{' '}
                          {fmtNum(
                            (suctionLineDpKpa * 1000) / (rhoDisplay * G_ACCEL),
                            2,
                          )}{' '}
                          m
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入设备 / 过滤器">
                          {fmtNum(suctionEquipDpKpa, 2)} kPa /{' '}
                          {fmtNum(
                            (suctionEquipDpKpa * 1000) / (rhoDisplay * G_ACCEL),
                            2,
                          )}{' '}
                          m
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入总压降">
                          {fmtNum(suctionTotalDpKpa, 2)} kPa /{' '}
                          {fmtNum(suctionTotalDpM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="排出管路压降 (line)">
                          {fmtNum(dischargeLineDpKpa, 2)} kPa /{' '}
                          {fmtNum(
                            (dischargeLineDpKpa * 1000) / (rhoDisplay * G_ACCEL),
                            2,
                          )}{' '}
                          m
                        </Descriptions.Item>
                        <Descriptions.Item label="排出设备 / 流量元件">
                          {fmtNum(dischargeEquipDpKpa, 2)} kPa /{' '}
                          {fmtNum(
                            (dischargeEquipDpKpa * 1000) /
                              (rhoDisplay * G_ACCEL),
                            2,
                          )}{' '}
                          m
                        </Descriptions.Item>
                        <Descriptions.Item label="调节阀（自动分配）">
                          {fmtNum(valveDpKpa, 2)} kPa /{' '}
                          {fmtNum(
                            (valveDpKpa * 1000) / (rhoDisplay * G_ACCEL),
                            2,
                          )}{' '}
                          m
                        </Descriptions.Item>
                        <Descriptions.Item label="排出总压降">
                          {fmtNum(dischargeTotalDpKpa, 2)} kPa /{' '}
                          {fmtNum(dischargeTotalDpM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="调节阀 Kv">
                          {fmtNum(result.control_valve_kv, 2)}
                        </Descriptions.Item>
                        <Descriptions.Item label="调节阀分配规则">
                          阀权度 S≈1/3，ΔPv = 0.5 × 其他出口动态压降
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入流速 / 雷诺数">
                          {fmtNum(result.suction_velocity_m_s, 2)} m/s /{' '}
                          {result.suction_reynolds != null
                            ? result.suction_reynolds.toFixed(0)
                            : '—'}
                        </Descriptions.Item>
                        <Descriptions.Item label="排出流速 / 雷诺数">
                          {fmtNum(result.discharge_velocity_m_s, 2)} m/s /{' '}
                          {result.discharge_reynolds != null
                            ? result.discharge_reynolds.toFixed(0)
                            : '—'}
                        </Descriptions.Item>
                      </Descriptions>
                    </Card>
                  </Col>

                  <Col span={8}>
                    <Card
                      size="small"
                      title="压力 / 扬程计算链"
                      data-testid="pump-calc-chain"
                    >
                      <Descriptions size="small" column={1} colon>
                        <Descriptions.Item label="1  最低吸入液位标高">
                          {fmtNum(input.suction?.liquid_level_m, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="2  泵中心线标高">
                          {fmtNum(specsDisplay.centre_line_elevation_m, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="3  吸入管路总压降">
                          {fmtNum(suctionTotalDpM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="4  最小吸入液柱 = 1−2−3">
                          {fmtNum(suctionMinHeadM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="5  吸入容器操作压力">
                          {fmtNum(input.suction?.vessel_pressure_mpa, 3)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="6  最小吸入压力 = 4+5">
                          {fmtNum(result.suction_pressure_mpa, 3)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="7  操作条件汽化压力">
                          {fmtNum(vapourPressureMpa, 4)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="8  有效 NPSH = 6−7">
                          {fmtNum(result.npsh_available_m, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="NPSH 裕量 (NPSHa−NPSHr)">
                          {fmtNum(npshMarginM, 2)} m（要求 ≥{' '}
                          {fmtNum(specsDisplay.npsh_design_margin_m, 1)} m）
                        </Descriptions.Item>
                        <Descriptions.Item label="9  排出容器 / 界面压力">
                          {fmtNum(input.discharge?.vessel_pressure_mpa, 3)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="10  泵轴以上静扬程">
                          {fmtNum(dischargeStaticHeadM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="11  排出系统总压降">
                          {fmtNum(dischargeTotalDpM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="12  排出压力 = 9+10+11">
                          {fmtNum(result.discharge_pressure_mpa, 3)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="14  差压 = 12−6">
                          {fmtNum(result.differential_pressure_kpa, 2)} kPa
                        </Descriptions.Item>
                        <Descriptions.Item label="净扬程">
                          {fmtNum(netHeadM, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="设计扬程（含裕量）">
                          {fmtNum(result.head_m, 2)} m
                        </Descriptions.Item>
                        <Descriptions.Item label="泵设计压力">
                          {fmtNum(result.design_pressure_mpa, 3)} MPa
                        </Descriptions.Item>
                        <Descriptions.Item label="泵效率 / 电机效率">
                          {fmtNum(pumpEffPct, 1)}% / {fmtNum(motorEffPct, 1)}%
                        </Descriptions.Item>
                        <Descriptions.Item label="轴功率 BHP">
                          {fmtNum(result.shaft_power_kw, 2)} kW
                        </Descriptions.Item>
                        <Descriptions.Item label="电机吸收功率">
                          {fmtNum(result.motor_power_kw ?? result.estimated_power_kw, 2)} kW
                        </Descriptions.Item>
                        <Descriptions.Item label="选用电机功率">
                          {fmtNum(result.motor_selected_power_kw, 2)} kW
                        </Descriptions.Item>
                      </Descriptions>
                    </Card>
                  </Col>
                </Row>

                {backend && (
                  <Descriptions
                    size="small"
                    column={2}
                    title="后端计算结果（泵选型 / 曲线插值 / NPSHa）"
                    data-testid="pump-backend-details"
                  >
                    {backend.selection && (
                      <>
                        <Descriptions.Item label="泵型">
                          {backend.selection.pump_type}
                        </Descriptions.Item>
                        <Descriptions.Item label="API 610 泵型">
                          {backend.selection.api610_type}
                        </Descriptions.Item>
                        <Descriptions.Item label="比转速 ns">
                          {backend.selection.specific_speed_ns?.toFixed(2)}
                        </Descriptions.Item>
                        <Descriptions.Item label="比转速分类">
                          {backend.selection.specific_speed_class}
                        </Descriptions.Item>
                        <Descriptions.Item label="选用转速 (rpm)">
                          {backend.selection.selected_speed_rpm?.toFixed(0)}
                        </Descriptions.Item>
                        <Descriptions.Item label="估算效率">
                          {backend.selection.estimated_efficiency?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="选型校核">
                          <Tag color={checkColor(backend.selection.check_result)}>
                            {backend.selection.check_result}
                          </Tag>
                        </Descriptions.Item>
                        <Descriptions.Item label="选型置信度">
                          {backend.selection.confidence}
                        </Descriptions.Item>
                        {backend.selection.check_result_reason && (
                          <Descriptions.Item label="选型原因" span={2}>
                            {backend.selection.check_result_reason}
                          </Descriptions.Item>
                        )}
                      </>
                    )}
                    {backend.npsha && (
                      <>
                        <Descriptions.Item label="NPSHa (m)">
                          {backend.npsha.npsha_m?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="NPSH 裕量 (m / %)">
                          {backend.npsha.margin_m?.toFixed(2) ?? '—'} /{' '}
                          {backend.npsha.margin_pct?.toFixed(1) ?? '—'}%
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入摩擦水头 (m)">
                          {backend.npsha.h_friction_m?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入管件水头 (m)">
                          {backend.npsha.h_fittings_m?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="吸入高程差 (m)">
                          {backend.npsha.h_elevation_m?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="NPSH 校核">
                          <Tag color={checkColor(backend.npsha.check_result)}>
                            {backend.npsha.check_result}
                          </Tag>
                        </Descriptions.Item>
                        {backend.npsha.check_result_reason && (
                          <Descriptions.Item label="NPSH 原因" span={2}>
                            {backend.npsha.check_result_reason}
                          </Descriptions.Item>
                        )}
                      </>
                    )}
                    {backend.operating_point && (
                      <>
                        <Descriptions.Item label="运行点流量 (m³/h)">
                          {backend.operating_point.flow_m3_s != null
                            ? (backend.operating_point.flow_m3_s * 3600).toFixed(2)
                            : '—'}
                        </Descriptions.Item>
                        <Descriptions.Item label="运行点扬程 (m)">
                          {backend.operating_point.head_m?.toFixed(2)}
                        </Descriptions.Item>
                        <Descriptions.Item label="运行点效率">
                          {backend.operating_point.efficiency?.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="运行点 NPSHr (m)">
                          {backend.operating_point.npshr_m?.toFixed(2)}
                        </Descriptions.Item>
                        <Descriptions.Item label="偏离额定点 (%)">
                          {backend.operating_point.distance_from_rated_pct?.toFixed(1)}
                        </Descriptions.Item>
                        <Descriptions.Item label="偏离额定点 / 裕量 (%)">
                          {backend.deviation_from_rated_pct?.toFixed(1) ?? '—'} /{' '}
                          {backend.margin_pct?.toFixed(1) ?? '—'}%
                        </Descriptions.Item>
                      </>
                    )}
                    {result.suction_dp_kpa != null && (
                      <Descriptions.Item label="后端入口链压降 (kPa)">
                        {result.suction_dp_kpa.toFixed(2)}
                      </Descriptions.Item>
                    )}
                    {result.discharge_dp_kpa != null && (
                      <Descriptions.Item label="后端出口链压降 (kPa)">
                        {result.discharge_dp_kpa.toFixed(2)}
                      </Descriptions.Item>
                    )}
                    {result.pump_result_id && (
                      <Descriptions.Item label="结果 ID">
                        {result.pump_result_id}
                      </Descriptions.Item>
                    )}
                    {result.outlet_stream_id && (
                      <Descriptions.Item label="出口物流 ID">
                        {result.outlet_stream_id}
                      </Descriptions.Item>
                    )}
                    {result.record_hash && (
                      <Descriptions.Item label="记录哈希" span={2}>
                        {result.record_hash}
                      </Descriptions.Item>
                    )}
                  </Descriptions>
                )}

                <Table<PumpDpSegment>
                  size="small"
                  rowKey="segment"
                  columns={dpColumns}
                  dataSource={result.dp_breakdown}
                  pagination={false}
                  data-testid="pump-dp-breakdown"
                />

                {result.curve_points && result.curve_points.length > 0 && (
                  <Table<PumpCurvePointResult>
                    size="small"
                    rowKey="flow_m3_h"
                    columns={curveColumns}
                    dataSource={result.curve_points}
                    pagination={false}
                    data-testid="pump-curve-table"
                    title={() => '泵曲线输入点'}
                  />
                )}
              </Space>
            </Card>
          )}
        </div>
      </Modal>
    </div>
  );
}

const DEFAULT_FLOW_FALLBACK: PumpFlow = { normal: 100, min: 50, design: 120 };

export default PumpComputePage;
