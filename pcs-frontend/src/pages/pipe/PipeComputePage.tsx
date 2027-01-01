/**
 * PipeComputePage — PIPE 计算界面（接入后端 /pipe/calc-chain）。
 *
 * 三个计算目的（顶部 Segmented 切换）：
 * 1. 按经济/安全流速选管径：调用后端 /pipe/sizing（method=velocity）；
 * 2. 按允许压降选管径：调用后端 /pipe/sizing（method=dp）；
 * 3. 所选管径压降校核：按所选 DN 调用后端 /pipe/calc-chain 计算总压降并校核限值。
 *
 * 输入条件分组：物流 / 几何 / 管件 / 单相流 / 混相流 / 设计条件 / 绝热。
 *
 * 结果展示：选型推荐 DN（目的 1/2）或管径、压降、流速、雷诺数、摩擦系数、
 * 当量长度、100m 压降、流型、出口压力、校核结果与置信度（目的 3）。
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Col,
  Descriptions,
  Form,
  Input,
  InputNumber,
  message,
  Row,
  Segmented,
  Select,
  Space,
  Statistic,
  Tabs,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { api } from '../../api/client';
import { PipeExtraEntry } from './PipeExtraEntry';
import { PipeExtraPanel } from './PipeExtraPanel';
import { lineSizingEntry, type FormVal } from './pipeExtraConfig';
import { errorText } from '../../api/errors';
import { recordActionsApi } from '../../api/recordActions';
import { useAutoRecalcOnStreamChecked } from '../../hooks/useAutoRecalcOnStreamChecked';
import {
  computeStreamLabel,
  useComputeStreams,
  type ComputeStreamLite,
} from '../../hooks/useComputeStreams';
import { buildPipeStreamPatch } from '../../utils/pipeStreamPrefill';
import {
  allowedDnsForPipeClass,
  pickDnForClass,
  resolvePipeSize,
  type PipeClassSizingInfo,
} from '../../utils/pipeSizes';
import {
  buildPipeSizingRequest,
  type PipeSizingResult,
} from '../../utils/pipeSizing';
import { useProjectScope } from '../../hooks/useProjectScope';
import {
  pipeCodesApi,
  type PipeCodeFormatDefinition,
} from '../../api/pipeCodes';
import {
  streamSymbolsApi,
  type ProjectStreamSymbolRow,
} from '../../api/streamSymbols';
import { normalizeFormat } from '../pipe_class/codeFormat';
import {
  formatPipeSize,
  isMaterialSegment,
  isPipeClassSegment,
  isPipeSizeSegment,
  pipeCodeSegmentKey,
} from '../../utils/pipeCode';
import { isCalcSelectableStreamStatus, resolveStreamPhase, streamPhaseLabel } from '../../types/stream';
import type {
  PipeFitting,
  PipeFlowMode,
  PipeInput,
  PipeResult,
  TwoPhasePattern,
} from '../../types/pipe';
import {
  FITTING_OPTIONS,
  fittingEquivalentLengthM,
  fittingsKSum,
  toApiFittings,
  type FittingKind,
} from '../../utils/fittings';

interface PipeClassLite extends PipeClassSizingInfo {
  pipe_class_id: string;
  code: string;
  class_name?: string;
  material?: string;
  material_standard?: string;
  base_material?: string | null;
}

/** 按所选管道等级与 DN 推导内径（等级壁厚 → 标准 STD 回退）。 */
function applyPipeSize(
  prev: Partial<PipeInput>,
  pipeClasses: PipeClassLite[],
  classId: string | undefined,
  requestedDn?: number,
): Partial<PipeInput> {
  const cls = pipeClasses.find((p) => p.pipe_class_id === classId);
  const allowed = allowedDnsForPipeClass(cls);
  const dn = pickDnForClass(requestedDn ?? prev.selected_dn ?? 100, allowed);
  const schedule = cls?.sch_series_json?.[String(dn)] ?? null;
  const size = resolvePipeSize(dn, schedule);
  return {
    ...prev,
    pipe_class_id: cls?.pipe_class_id,
    pipe_grade: cls?.pipe_class_id,
    selected_dn: dn,
    inner_diameter_mm: size.innerDiameterMm ?? prev.inner_diameter_mm,
  };
}

interface Props {
  pipeClasses: PipeClassLite[];
  streams?: ComputeStreamLite[];
  onCalculate?: (input: PipeInput) => PipeResult | null | undefined;
  onWriteBack?: (input: PipeInput, result: PipeResult) => void;
}

const FLOW_PATTERN_LABEL: Record<TwoPhasePattern, string> = {
  STRATIFIED: '分层流',
  WAVE: '波浪流',
  ANNULAR: '环状流',
  SLUG: '段塞流',
  MIST: '雾状流',
  NONE: '单相',
};

type PipePurpose = 'velocity' | 'dp' | 'pressure_drop';

const PURPOSE_META: Record<
  PipePurpose,
  { label: string; description: string; empty: string; action: string }
> = {
  velocity: {
    label: '① 按流速选管径',
    description:
      '按经济流速或安全流速与流量反算所需内径，并在当前管道等级允许的标准 DN 中选取满足要求的最小管径。',
    empty: '输入目标流速后点击「按流速选管径」',
    action: '按流速选管径',
  },
  dp: {
    label: '② 按允许压降选管径',
    description:
      '逐档计算当前等级标准 DN 的 100m 压降，选取满足允许压降限值的最小管径。',
    empty: '输入允许压降后点击「按允许压降选管径」',
    action: '按允许压降选管径',
  },
  pressure_drop: {
    label: '③ 所选管径压降校核',
    description:
      '选择管径 DN，调用后端计算该管径下的总压降、流速、雷诺数，并校核允许压降与流速限值。',
    empty: '选择管径后点击「计算压降」',
    action: '计算压降',
  },
};

const DEFAULT_INPUT: Partial<PipeInput> = {
  roughness_mm: 0.046,
  length_m: 100,
  elevation_change_m: 0,
  design_margin_pct: 0,
  allowable_dp_kpa: 50,
  allowable_dp_per_100m_kpa: 50,
  velocity_limit_m_s: 3,
  design_pressure_mpa: 1.6,
  design_temperature_c: 60,
  corrosion_allowance_mm: 1.5,
  flow_mode: 'SINGLE',
  fluid_character: '液体',
  pipe_type: '工艺管道',
  operating_temperature_c: 25,
  operating_pressure_bar: 5,
  vapour_fraction: 0,
  normal_mass_flow_kg_h: 10000,
  max_flow_factor: 1.1,
  density_kg_m3: 1000,
  viscosity_cst: 1,
  viscosity_cp: 1,
  inner_diameter_mm: 100,
  selected_dn: 100,
  gas_mass_flow_kg_h: 0,
  gas_density_kg_m3: 10,
  gas_viscosity_cp: 0.02,
  gas_adiabatic_index: 1.4,
  liquid_mass_flow_kg_h: 10000,
  liquid_density_kg_m3: 1000,
  liquid_viscosity_cp: 1,
  surface_tension_dyne_cm: 20,
  inlet_pressure_bar: 5,
  outlet_pressure_bar: 4.5,
  fittings: [],
};

function normalizePattern(p: string | null | undefined): TwoPhasePattern {
  if (p === 'STRATIFIED' || p === 'WAVE' || p === 'ANNULAR' || p === 'SLUG' || p === 'MIST') {
    return p;
  }
  return 'NONE';
}

/** 把主页面当前物流/管径/粗糙度/长度预填为步骤③高级模式（WS-CA-PR-001 单相管线）的初始值。 */
function buildAdvancedLineSizingInitialForm(
  input: Partial<PipeInput>,
): Partial<Record<string, FormVal>> {
  const isGas = (input.vapour_fraction ?? 0) > 0.5 || input.fluid_character === '气体';
  const massFlow =
    input.max_mass_flow_kg_h && input.max_mass_flow_kg_h > 0
      ? input.max_mass_flow_kg_h
      : (input.normal_mass_flow_kg_h ?? 0) * (input.max_flow_factor ?? 1.1);
  const pressureKpa =
    (input.inlet_pressure_bar ?? input.operating_pressure_bar ?? 0) * 100 + 101.325;
  const form: Partial<Record<string, FormVal>> = {
    fluid_phase: isGas ? 'GAS' : 'LIQUID',
    inlet_pressure_kpa: pressureKpa,
    viscosity_cp: input.viscosity_cp ?? 1,
    inlet_temperature_c: input.operating_temperature_c ?? null,
    inner_diameter_mm: input.inner_diameter_mm ?? input.selected_dn ?? 100,
    roughness_m: (input.roughness_mm ?? 0.046) / 1000,
    straight_length_m: input.length_m ?? 100,
    elevation_change_m: input.elevation_change_m ?? 0,
    design_margin_pct: input.design_margin_pct ?? 0,
  };
  if (massFlow > 0) form.mass_flow_kg_h = massFlow;
  if (input.density_kg_m3 && input.density_kg_m3 > 0) {
    form.density_kg_m3 = input.density_kg_m3;
  }
  return form;
}

interface AdvancedPipeTableMapping {
  schedule: string;
  pipe_material?: string;
  nominal_size_mm?: number;
}

/**
 * 从主页面所选管道等级 / 管表映射 WS-CA-PR-001 专用参数：
 * - schedule：所选 DN 在等级 sch_series_json 中的壁厚系列（缺失回退 STD）
 * - pipe_material：等级材料代码
 * - nominal_size_mm：所选 DN（内径仍由主页面显式传入）
 */
function buildAdvancedPipeTableMapping(
  input: Partial<PipeInput>,
  pipeClasses: PipeClassLite[],
): AdvancedPipeTableMapping {
  const cls = pipeClasses.find((p) => p.pipe_class_id === input.pipe_class_id);
  const dn = input.selected_dn ?? null;
  const rawSchedule =
    dn != null ? (cls?.sch_series_json?.[String(dn)] ?? null) : null;
  const size = dn != null ? resolvePipeSize(dn, rawSchedule) : null;
  const material =
    cls?.material ?? cls?.base_material ?? cls?.material_standard ?? null;
  return {
    schedule: size?.scheduleLabel ?? 'STD',
    ...(material ? { pipe_material: material } : {}),
    ...(dn != null ? { nominal_size_mm: dn } : {}),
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
}: {
  label: string;
  testId?: string;
  value: number | undefined;
  onChange: (v: number) => void;
  step?: number;
  min?: number;
  max?: number;
}): JSX.Element {
  return (
    <Form.Item label={label}>
      <InputNumber
        data-testid={testId}
        value={value}
        step={step ?? 1}
        min={min}
        max={max}
        style={{ width: '100%' }}
        onChange={(v) => onChange(v ?? 0)}
      />
    </Form.Item>
  );
}

function FittingRows({
  rows,
  onChange,
}: {
  rows: PipeFitting[];
  onChange: (rows: PipeFitting[]) => void;
}): JSX.Element {
  const update = (idx: number, patch: Partial<PipeFitting>) => {
    onChange(rows.map((r, i) => (i === idx ? { ...r, ...patch } : r)));
  };
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      {rows.map((row, idx) => (
        <Space key={idx} align="start" style={{ width: '100%' }}>
          <Select
            style={{ width: 180 }}
            value={row.type}
            data-testid={`pipe-fitting-type-${idx}`}
            onChange={(v) => update(idx, { type: v })}
            options={FITTING_OPTIONS.map((o) => ({ value: o.value, label: o.label }))}
          />
          <InputNumber
            style={{ width: 100 }}
            min={1}
            value={row.quantity}
            data-testid={`pipe-fitting-qty-${idx}`}
            onChange={(v) => update(idx, { quantity: Math.max(1, v ?? 1) })}
            suffix="个"
          />
          <Input
            style={{ width: 110 }}
            placeholder="规格/DN"
            value={row.size}
            onChange={(e) => update(idx, { size: e.target.value })}
          />
          <InputNumber
            style={{ width: 110 }}
            placeholder="K(选填)"
            value={row.K}
            onChange={(v) => update(idx, { K: v ?? undefined })}
          />
          <Button danger size="small" onClick={() => onChange(rows.filter((_, i) => i !== idx))}>
            删除
          </Button>
        </Space>
      ))}
      <Button
        type="dashed"
        data-testid="pipe-add-fitting"
        onClick={() =>
          onChange([...rows, { type: 'elbow_90', quantity: 1, size: '' }])
        }
      >
        + 添加管件
      </Button>
    </Space>
  );
}

export function PipeComputePage({
  pipeClasses,
  streams: streamsProp,
  onCalculate,
  onWriteBack,
}: Props): JSX.Element {
  const streams = useComputeStreams(streamsProp);
  const { projectId, workspaceId, unitSystem = 'SI' } = useProjectScope();
  const [input, setInput] = useState<Partial<PipeInput>>(() => ({
    ...DEFAULT_INPUT,
    fittings: [],
    ...applyPipeSize(
      { selected_dn: DEFAULT_INPUT.selected_dn },
      pipeClasses,
      pipeClasses[0]?.pipe_class_id,
      DEFAULT_INPUT.selected_dn,
    ),
  }));
  const [result, setResult] = useState<PipeResult | null>(null);
  const [sizingResult, setSizingResult] = useState<PipeSizingResult | null>(null);
  const [purpose, setPurpose] = useState<PipePurpose>('velocity');
  const [advancedMode, setAdvancedMode] = useState(false);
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
  const [publishedFormat, setPublishedFormat] = useState<PipeCodeFormatDefinition | null>(null);
  const [streamSymbols, setStreamSymbols] = useState<ProjectStreamSymbolRow[]>([]);
  const [segmentInputs, setSegmentInputs] = useState<Record<string, string>>({});
  const [codeConfigLoaded, setCodeConfigLoaded] = useState(false);
  const pipeCodeCacheRef = useRef<{ key: string; code: string } | null>(null);

  const patch = (p: Partial<PipeInput>) => setInput((s) => ({ ...s, ...p }));

  const handlePurposeChange = (next: PipePurpose) => {
    setPurpose(next);
    setAdvancedMode(false);
    setSizingResult(null);
    setResult(null);
    setError(null);
    setCalcBody(null);
    setSavedInfo(null);
  };

  const isAdvancedMode =
    purpose === 'pressure_drop' &&
    advancedMode &&
    (input.flow_mode ?? 'SINGLE') === 'SINGLE';

  useEffect(() => {
    if ((input.flow_mode ?? 'SINGLE') === 'TWO_PHASE') setAdvancedMode(false);
  }, [input.flow_mode]);

  useEffect(() => {
    setInput((prev) => {
      const classId = prev.pipe_class_id ?? pipeClasses[0]?.pipe_class_id;
      const next = applyPipeSize(prev, pipeClasses, classId, prev.selected_dn);
      if (
        next.pipe_class_id === prev.pipe_class_id &&
        next.pipe_grade === prev.pipe_grade &&
        next.selected_dn === prev.selected_dn &&
        next.inner_diameter_mm === prev.inner_diameter_mm
      ) {
        return prev;
      }
      return next;
    });
  }, [pipeClasses]);

  useEffect(() => {
    if (!projectId) {
      setPublishedFormat(null);
      setStreamSymbols([]);
      setCodeConfigLoaded(true);
      return;
    }
    let active = true;
    setCodeConfigLoaded(false);
    void Promise.resolve()
      .then(async () => {
        const rows = await pipeCodesApi.listProject(projectId);
        if (!Array.isArray(rows)) return null;
        const projectPublished = rows
          .filter((r) => r?.status === 'PUBLISHED')
          .sort((a, b) =>
            String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')),
          )[0];
        if (projectPublished) {
          return normalizeFormat(projectPublished.format_definition_json);
        }
        const templates = await pipeCodesApi.listTemplates();
        const companyPublished = (Array.isArray(templates) ? templates : [])
          .filter((t) => t?.status === 'PUBLISHED')
          .sort((a, b) =>
            String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')),
          )[0];
        return companyPublished
          ? normalizeFormat(companyPublished.format_definition_json)
          : null;
      })
      .then((format) => {
        if (!active) return;
        setPublishedFormat(format);
        pipeCodeCacheRef.current = null;
        if (format) {
          setInput((prev) =>
            prev.pipe_no ? { ...prev, pipe_no: undefined } : prev,
          );
        }
      })
      .catch(() => {
        if (active) setPublishedFormat(null);
      })
      .finally(() => {
        if (active) setCodeConfigLoaded(true);
      });
    void Promise.resolve()
      .then(() => streamSymbolsApi.listProject(projectId, true))
      .then((rows) => {
        if (!active) return;
        setStreamSymbols(
          (Array.isArray(rows) ? rows : []).filter((s) => s?.is_active !== false),
        );
      })
      .catch(() => {
        if (active) setStreamSymbols([]);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const pipeCodeSegments = useMemo(
    () => publishedFormat?.segments ?? [],
    [publishedFormat],
  );
  const hasPublishedFormat = Boolean(publishedFormat && pipeCodeSegments.length > 0);

  const materialOptions = useMemo(() => {
    const seen = new Set<string>();
    const out: { value: string; label: string }[] = [];
    const add = (v?: string | null) => {
      if (v && !seen.has(v)) {
        seen.add(v);
        out.push({ value: v, label: v });
      }
    };
    for (const p of pipeClasses) {
      add(p.base_material);
      add(p.material_standard);
      add(p.material);
    }
    if (out.length === 0) {
      for (const p of pipeClasses) add(p.code);
    }
    return out;
  }, [pipeClasses]);

  const classOptions = useMemo(
    () =>
      pipeClasses.map((p) => ({
        value: p.pipe_class_id,
        label: p.class_name ? `${p.pipe_class_id} · ${p.class_name}` : p.code,
      })),
    [pipeClasses],
  );

  const effectiveSegmentInputs = useMemo(() => {
    const out: Record<string, string> = { ...segmentInputs };
    for (const seg of pipeCodeSegments) {
      const key = pipeCodeSegmentKey(seg);
      if (!key) continue;
      if (
        seg.type === 'delimiter' ||
        seg.type === 'constant' ||
        seg.type === 'auto_increment'
      ) {
        continue;
      }
      if (isPipeSizeSegment(seg)) {
        out[key] = '';
        continue;
      }
      if (seg.type === 'stream_symbol') {
        if (!out[key]) out[key] = streamSymbols[0]?.symbol ?? '';
      } else if (isMaterialSegment(seg)) {
        const valid = materialOptions.some((o) => o.value === out[key]);
        if (!valid) out[key] = materialOptions[0]?.value ?? '';
      } else if (isPipeClassSegment(seg) && classOptions.length > 0) {
        const valid =
          classOptions.some((o) => o.value === out[key]) ||
          Boolean(input.pipe_class_id && classOptions.some((o) => o.value === input.pipe_class_id));
        if (!valid) out[key] = input.pipe_class_id ?? classOptions[0]?.value ?? '';
      } else if (seg.type === 'enum' && seg.required && !out[key]) {
        out[key] = seg.values?.[0] ?? '';
      }
    }
    if (input.pipe_class_id) {
      for (const seg of pipeCodeSegments) {
        if (!isPipeClassSegment(seg)) continue;
        const key = pipeCodeSegmentKey(seg);
        if (!key) continue;
        if (classOptions.some((o) => o.value === input.pipe_class_id)) {
          out[key] = input.pipe_class_id;
        }
      }
    }
    return out;
  }, [segmentInputs, pipeCodeSegments, streamSymbols, materialOptions, classOptions, input.pipe_class_id]);

  const displayDn =
    purpose === 'velocity' || purpose === 'dp'
      ? sizingResult?.recommended_dn ?? input.selected_dn ?? 100
      : input.selected_dn ?? 100;

  const selectedStreamSymbol = (() => {
    const seg = pipeCodeSegments.find((s) => s.type === 'stream_symbol');
    if (!seg) return '';
    const key = pipeCodeSegmentKey(seg);
    return key ? effectiveSegmentInputs[key] ?? '' : '';
  })();

  const buildPipeCodeInput = (
    finalInput: PipeInput,
    dn: number,
  ): Record<string, string> => {
    const out: Record<string, string> = {
      pipe_size_mm: String(dn),
      selected_dn: String(dn),
    };
    if (finalInput.pipe_class_id) out.pipe_class_id = finalInput.pipe_class_id;
    let streamValue = '';
    for (const seg of pipeCodeSegments) {
      const key = pipeCodeSegmentKey(seg);
      if (!key) continue;
      if (
        seg.type === 'delimiter' ||
        seg.type === 'constant' ||
        seg.type === 'auto_increment'
      ) {
        continue;
      }
      if (isPipeSizeSegment(seg)) {
        out[key] = formatPipeSize(dn, unitSystem);
      } else if (seg.type === 'stream_symbol') {
        const v = effectiveSegmentInputs[key] || '';
        out[key] = v;
        if (!streamValue) streamValue = v;
      } else if (isMaterialSegment(seg)) {
        out[key] = effectiveSegmentInputs[key] || materialOptions[0]?.value || '';
      } else if (isPipeClassSegment(seg) && classOptions.length > 0) {
        out[key] =
          finalInput.pipe_class_id ||
          effectiveSegmentInputs[key] ||
          classOptions[0]?.value ||
          '';
      } else {
        out[key] = effectiveSegmentInputs[key] ?? '';
      }
    }
    if (streamValue) out.stream_symbol = streamValue;
    return out;
  };

  const ensurePipeCode = async (finalInput: PipeInput, dn: number): Promise<string> => {
    if (!projectId) throw new Error('缺少项目上下文，无法生成管道编号');
    const codeInputs = buildPipeCodeInput(finalInput, dn);
    const cacheKey = JSON.stringify({
      inputs: codeInputs,
      dn,
      unitSystem,
      segments: pipeCodeSegments.map((s) => [s.key, s.type, s.position]),
    });
    if (pipeCodeCacheRef.current?.key === cacheKey) {
      const cached = pipeCodeCacheRef.current.code;
      setInput((prev) => (prev.pipe_no === cached ? prev : { ...prev, pipe_no: cached }));
      return cached;
    }
    const { code } = await pipeCodesApi.generate({
      project_id: projectId,
      input_segments: codeInputs,
    });
    pipeCodeCacheRef.current = { key: cacheKey, code };
    setInput((prev) => ({ ...prev, pipe_no: code }));
    return code;
  };

  const handlePipeClassChange = (classId: string | undefined) => {
    setInput((prev) => applyPipeSize(prev, pipeClasses, classId, prev.selected_dn));
  };

  const handleDnChange = (dn: number) => {
    setInput((prev) => applyPipeSize(prev, pipeClasses, prev.pipe_class_id, dn));
  };

  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));

  const onSelectStream = (streamId: string) => {
    const s = streams.find((x) => x.stream_id === streamId);
    const next = s ? buildPipeStreamPatch(s) : { stream_id: streamId };
    setInput((prev) => ({ ...prev, ...next }));
  };

  const buildBackendBody = (finalInput: PipeInput) => {
    const mode: PipeFlowMode = finalInput.flow_mode ?? 'SINGLE';
    const lengthM = Math.max(0.001, finalInput.length_m);
    const diameterM = Math.max(
      0.001,
      (finalInput.inner_diameter_mm ?? finalInput.selected_dn ?? 100) / 1000,
    );
    const fittingRows = (finalInput.fittings ?? [])
      .filter((f) => f.quantity > 0)
      .map((f) => ({
        type: f.type as FittingKind,
        quantity: f.quantity,
        ...(f.K !== undefined ? { K: f.K } : {}),
      }));
    const roughnessM = Math.max(0, (finalInput.roughness_mm ?? 0.046) / 1000);
    const pBar = finalInput.operating_pressure_bar ?? finalInput.inlet_pressure_bar ?? 0;
    const inletPressurePa = pBar * 1e5 + 101325;
    const tempK = (finalInput.operating_temperature_c ?? 25) + 273.15;
    const tag = finalInput.pipe_no;

    if (mode === 'TWO_PHASE') {
      const gasKgH = finalInput.gas_mass_flow_kg_h ?? 0;
      const liquidKgH = finalInput.liquid_mass_flow_kg_h ?? 0;
      const gasKgS = gasKgH / 3600;
      const liquidKgS = liquidKgH / 3600;
      const totalKgS = gasKgS + liquidKgS;
      const gasRho = finalInput.gas_density_kg_m3 ?? 10;
      const liquidRho = finalInput.liquid_density_kg_m3 ?? 1000;
      const homogeneousRho =
        finalInput.homogeneous_density_kg_m3 && finalInput.homogeneous_density_kg_m3 > 0
          ? finalInput.homogeneous_density_kg_m3
          : (() => {
              const gasVol = gasRho > 0 ? gasKgS / gasRho : 0;
              const liqVol = liquidRho > 0 ? liquidKgS / liquidRho : 0;
              return gasVol + liqVol > 0 ? totalKgS / (gasVol + liqVol) : liquidRho;
            })();
      const liqVisc = Math.max(1e-6, (finalInput.liquid_viscosity_cp ?? 1) * 1e-3);
      const inp = finalInput.inlet_pressure_bar ?? pBar;
      return {
        project_id: projectId,
        workspace_id: workspaceId,
        source_stream_id: finalInput.stream_id,
        tag_number: tag,
        selected_dn: finalInput.selected_dn,
        pipe_class_id: finalInput.pipe_class_id,
        pipe_grade: finalInput.pipe_grade,
        fluid_code: selectedStreamSymbol || undefined,
        inlet_pressure_pa: inp * 1e5 + 101325,
        inlet_temperature_K: tempK,
        parallel_branches: 1,
        segments: [
          {
            fluid_phase: 'TWO_PHASE',
            mass_flow_kg_s: totalKgS,
            density_kg_m3: homogeneousRho,
            viscosity_pa_s: liqVisc,
            pipe_diameter_m: diameterM,
            pipe_roughness_m: roughnessM,
            length_m: lengthM,
            inclination_deg: 0,
            elevation_change_m: finalInput.elevation_change_m ?? 0,
            surface_tension_n_m: Math.max(
              1e-6,
              (finalInput.surface_tension_dyne_cm ?? 20) * 1e-3,
            ),
            liquid_density_kg_m3: liquidRho,
            liquid_viscosity_pa_s: liqVisc,
            gas_density_kg_m3: gasRho,
            gas_viscosity_pa_s: Math.max(1e-6, (finalInput.gas_viscosity_cp ?? 0.02) * 1e-3),
            liquid_mass_flow_kg_s: liquidKgS,
            gas_mass_flow_kg_s: gasKgS,
            fittings: [],
          },
        ],
      };
    }

    const maxMass =
      finalInput.max_mass_flow_kg_h && finalInput.max_mass_flow_kg_h > 0
        ? finalInput.max_mass_flow_kg_h
        : (finalInput.normal_mass_flow_kg_h ?? 0) * (finalInput.max_flow_factor ?? 1.1);
    const density = Math.max(0.001, finalInput.density_kg_m3 ?? 1000);
    const viscCp =
      finalInput.viscosity_cp ??
      ((finalInput.viscosity_cst ?? 1) * density) / 1000;
    const viscosity = Math.max(1e-6, viscCp * 1e-3);
    const fluidPhase = finalInput.vapour_fraction && finalInput.vapour_fraction > 0.5
      ? 'VAPOR'
      : 'LIQUID';
    return {
      project_id: projectId,
      workspace_id: workspaceId,
      source_stream_id: finalInput.stream_id,
      tag_number: tag,
      selected_dn: finalInput.selected_dn,
      pipe_class_id: finalInput.pipe_class_id,
      pipe_grade: finalInput.pipe_grade,
      fluid_code: selectedStreamSymbol || undefined,
      inlet_pressure_pa: inletPressurePa,
      inlet_temperature_K: tempK,
      parallel_branches: 1,
      segments: [
        {
          fluid_phase: fluidPhase,
          mass_flow_kg_s: maxMass / 3600,
          density_kg_m3: density,
          viscosity_pa_s: viscosity,
          pipe_diameter_m: diameterM,
          pipe_roughness_m: roughnessM,
          length_m: lengthM,
          inclination_deg: 0,
          elevation_change_m: finalInput.elevation_change_m ?? 0,
          fittings: toApiFittings(fittingRows),
        },
      ],
    };
  };

  const handleCalculate = async (
    overrideInput?: PipeInput,
    purposeOverride?: PipePurpose,
  ) => {
    const activePurpose = purposeOverride ?? purpose;
    let finalInput = overrideInput ?? (input as PipeInput);
    if (!finalInput.stream_id || (!hasPublishedFormat && !finalInput.pipe_no)) {
      setError('请选择物流并填写管道号');
      return;
    }
    setError(null);
    try {
      if (activePurpose === 'velocity' || activePurpose === 'dp') {
        if (!projectId) {
          setError('缺少项目上下文，无法调用后端选型计算');
          return;
        }
        setCalculating(true);
        const body = buildPipeSizingRequest(finalInput, projectId, activePurpose);
        const { data } = await api.post<PipeSizingResult>('/pipe/sizing', body);
        if (hasPublishedFormat) {
          const code = await ensurePipeCode(finalInput, data.recommended_dn);
          finalInput = { ...finalInput, pipe_no: code };
        }
        setSizingResult(data);
        setResult(null);
        setCalcBody(null);
        setSavedInfo(null);
        return;
      }
      setSizingResult(null);
      if (hasPublishedFormat) {
        const code = await ensurePipeCode(finalInput, finalInput.selected_dn ?? 100);
        finalInput = { ...finalInput, pipe_no: code };
      }
      if (onCalculate) {
        const r = onCalculate(finalInput);
        if (!r) {
          setError('计算失败：返回空');
          setResult(null);
          return;
        }
        setCalcBody(null);
        setSavedInfo(null);
        setResult(r);
        return;
      }
      if (!projectId || !workspaceId) {
        setError('缺少项目 / 工作区上下文，无法调用后端计算');
        return;
      }
      setCalculating(true);
      const body = buildBackendBody(finalInput);
      const { data } = await api.post<{
        result: Record<string, unknown>;
      }>('/pipe/calc-chain', body);
      const res = data.result as {
        total_dp_pa: number;
        total_length_m: number;
        total_K: number;
        dp_per_segment_pa: number[];
        need_two_phase: boolean;
        velocity_m_s: number;
        reynolds: number;
        friction_factor: number;
        flow_pattern: string | null;
        outlet_pressure_pa: number;
        pressure_gradient_kpa_m: number;
        flow_regimes: string[];
        check_result: string;
        check_result_reason: string | null;
        confidence: string;
      };
      const mode: PipeFlowMode = finalInput.flow_mode ?? 'SINGLE';
      const diameterMm = finalInput.inner_diameter_mm ?? finalInput.selected_dn ?? 100;
      const diameterM = diameterMm / 1000;
      const totalK = res.total_K ?? 0;
      const f = res.friction_factor ?? 0;
      const equiv =
        mode === 'SINGLE' && f > 0
          ? (totalK * diameterM) / f
          : fittingEquivalentLengthM(
              (finalInput.fittings ?? []).map((x) => ({
                type: x.type as FittingKind,
                quantity: x.quantity,
                K: x.K,
              })),
              diameterM,
              f || 0.02,
            );
      const pattern = normalizePattern(res.flow_pattern);
      const dpKpa = res.total_dp_pa / 1000;
      const dpPer100m =
        res.pressure_gradient_kpa_m > 0
          ? res.pressure_gradient_kpa_m * 100
          : (dpKpa * 100) / Math.max(0.001, finalInput.length_m);
      const maxMass =
        mode === 'TWO_PHASE'
          ? (finalInput.gas_mass_flow_kg_h ?? 0) + (finalInput.liquid_mass_flow_kg_h ?? 0)
          : finalInput.max_mass_flow_kg_h && finalInput.max_mass_flow_kg_h > 0
            ? finalInput.max_mass_flow_kg_h
            : (finalInput.normal_mass_flow_kg_h ?? 0) * (finalInput.max_flow_factor ?? 1.1);
      const density =
        mode === 'TWO_PHASE'
          ? finalInput.homogeneous_density_kg_m3 ?? finalInput.liquid_density_kg_m3 ?? 1000
          : finalInput.density_kg_m3 ?? 1000;
      const selectedClass = pipeClasses.find(
        (p) => p.pipe_class_id === finalInput.pipe_class_id,
      );
      const resolvedSize = finalInput.selected_dn
        ? resolvePipeSize(
            finalInput.selected_dn,
            selectedClass?.sch_series_json?.[String(finalInput.selected_dn)] ?? null,
          )
        : null;
      const out: PipeResult = {
        diameter_mm: diameterMm,
        wall_thickness_mm:
          resolvedSize?.wallThicknessMm ?? finalInput.corrosion_allowance_mm ?? 0,
        dp_kpa: dpKpa,
        velocity_m_s: res.velocity_m_s,
        flow_pattern: pattern,
        two_phase:
          mode === 'TWO_PHASE' && pattern !== 'NONE'
            ? { pattern: pattern as Exclude<TwoPhasePattern, 'NONE'>, liquid_holdup: 0 }
            : undefined,
        total_dp_pa: res.total_dp_pa,
        total_length_m: res.total_length_m,
        total_K: totalK,
        dp_per_segment_pa: res.dp_per_segment_pa,
        need_two_phase: res.need_two_phase,
        reynolds: res.reynolds,
        friction_factor: f,
        outlet_pressure_pa: res.outlet_pressure_pa,
        pressure_gradient_kpa_m: res.pressure_gradient_kpa_m,
        flow_regimes: res.flow_regimes,
        check_result: res.check_result,
        check_result_reason: res.check_result_reason,
        confidence: res.confidence,
        equivalent_length_m: equiv,
        dp_per_100m_kpa: dpPer100m,
        mass_flow_kg_s: maxMass / 3600,
        mass_flow_kg_h: maxMass,
        density_kg_m3: density,
        max_flow_m3_h: density > 0 ? maxMass / density : 0,
      };
      setCalcBody(body);
      setSavedInfo(null);
      setResult(out);
    } catch (e: unknown) {
      setError(errorText(e, e instanceof Error ? e.message : '计算失败'));
      setSizingResult(null);
      setCalcBody(null);
      setSavedInfo(null);
      setResult(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleApplySizing = () => {
    if (!sizingResult) return;
    const next = applyPipeSize(
      input,
      pipeClasses,
      input.pipe_class_id,
      sizingResult.recommended_dn,
    ) as PipeInput;
    setInput(next);
    setPurpose('pressure_drop');
    setSizingResult(null);
    message.success(
      `已采用 ${formatPipeSize(sizingResult.recommended_dn, unitSystem)}，开始校核管路压降`,
    );
    void handleCalculate(next, 'pressure_drop');
  };

  const handleSave = async (): Promise<typeof savedInfo> => {
    if (savedInfo) return savedInfo;
    if (!calcBody) return null;
    setSaving(true);
    setError(null);
    try {
      const { data } = await api.post<{
        chain_result_id: string;
        outlet_stream_id: string;
        record_hash: string;
        sign_status: string;
      }>('/pipe/results', calcBody);
      const info = {
        id: data.chain_result_id,
        outletStreamId: data.outlet_stream_id,
        recordHash: data.record_hash,
        status: 'DRAFT' as const,
      };
      setSavedInfo(info);
      setResult((prev) =>
        prev
          ? {
              ...prev,
              chain_result_id: data.chain_result_id,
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
      await recordActionsApi.submitApproval('PipingResult', info.id);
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

  const handleWriteBack = () => {
    if (!result) return;
    onWriteBack?.(input as PipeInput, result);
  };

  const fittingRows = (input.fittings ?? []) as PipeFitting[];
  const diameterM = ((input.inner_diameter_mm ?? input.selected_dn ?? 100) / 1000) || 0.1;
  const localEqLen =
    result?.equivalent_length_m ??
    fittingEquivalentLengthM(
      fittingRows.map((f) => ({
        type: f.type as FittingKind,
        quantity: f.quantity,
        K: f.K,
      })),
      diameterM,
      result?.friction_factor || 0.02,
    );
  const localK = result?.total_K ?? fittingsKSum(
    fittingRows.map((f) => ({
      type: f.type as FittingKind,
      quantity: f.quantity,
      K: f.K,
    })),
  );
  const isTwoPhaseMode = (input.flow_mode ?? 'SINGLE') === 'TWO_PHASE';
  const selectedClass = pipeClasses.find((p) => p.pipe_class_id === input.pipe_class_id);
  const allowedDns = allowedDnsForPipeClass(selectedClass);
  const selectedSchedule =
    input.selected_dn != null
      ? selectedClass?.sch_series_json?.[String(input.selected_dn)] ?? null
      : null;
  const selectedSize =
    input.selected_dn != null ? resolvePipeSize(input.selected_dn, selectedSchedule) : null;
  const sizeHint = selectedSize
    ? selectedSize.wallThicknessMm != null
      ? `外径 ${selectedSize.odMm?.toFixed(1) ?? '-'} mm − 2 × 壁厚 ${selectedSize.wallThicknessMm.toFixed(2)} mm（${selectedSize.scheduleLabel ?? 'STD'}，${selectedSize.wallSource === 'pipe_class' ? '等级表' : selectedSize.wallSource === 'explicit_mm' ? '等级表显式壁厚' : '标准 STD'}）`
      : '未找到标准壁厚，无法推导内径'
    : null;
  const calcButtonText = PURPOSE_META[purpose].action;
  const displayPipeSize = formatPipeSize(displayDn, unitSystem);

  const renderPipeCodeFields = () =>
    pipeCodeSegments.map((seg, idx) => {
      const key = pipeCodeSegmentKey(seg) || `seg-${idx}`;
      const testId = `pipe-code-seg-${key}`;
      if (seg.type === 'delimiter' || seg.type === 'constant') return null;
      if (seg.type === 'auto_increment') {
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label="流水号"
            extra="项目内自动递增，且不与已有管线编号重复"
          >
            <Input data-testid="pipe-code-seq" readOnly value="自动生成（不重复）" />
          </Form.Item>
        );
      }
      if (isPipeSizeSegment(seg)) {
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label="管径（来自计算结果）"
            extra="按项目单位制自动格式化，无需人工输入"
          >
            <Input data-testid="pipe-size-preview" readOnly value={displayPipeSize} />
          </Form.Item>
        );
      }
      if (seg.type === 'stream_symbol') {
        const options = streamSymbols.map((s) => ({
          value: s.symbol,
          label: s.name ? `${s.symbol} · ${s.name}` : s.symbol,
        }));
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label={`物流代码（${key}）`}
            required={seg.required}
          >
            <Select
              data-testid={testId}
              value={effectiveSegmentInputs[key] || undefined}
              onChange={(v) =>
                setSegmentInputs((prev) => ({ ...prev, [key]: v }))
              }
              options={options}
              placeholder={
                options.length > 0 ? '选择物流代码' : '项目未配置物流代码符号'
              }
              notFoundContent="项目未配置物流代码符号"
            />
          </Form.Item>
        );
      }
      if (isMaterialSegment(seg)) {
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label="材料代码（来自管道等级表）"
            required={seg.required}
          >
            <Select
              data-testid={testId}
              value={effectiveSegmentInputs[key] || undefined}
              onChange={(v) =>
                setSegmentInputs((prev) => ({ ...prev, [key]: v }))
              }
              options={materialOptions}
              disabled={materialOptions.length === 0}
              placeholder={
                materialOptions.length > 0
                  ? '选择管道等级表中的材料'
                  : '管道等级表为空'
              }
            />
          </Form.Item>
        );
      }
      if (isPipeClassSegment(seg)) {
        const options =
          classOptions.length > 0
            ? classOptions
            : (seg.values ?? []).map((v) => ({ value: v, label: v }));
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label="等级（来自管道等级表）"
            required={seg.required}
          >
            <Select
              data-testid={testId}
              value={effectiveSegmentInputs[key] || undefined}
              onChange={(v) =>
                setSegmentInputs((prev) => ({ ...prev, [key]: v }))
              }
              options={options}
              disabled={options.length === 0}
              placeholder={
                options.length > 0 ? '选择管道等级' : '管道等级表为空'
              }
            />
          </Form.Item>
        );
      }
      if (seg.type === 'enum') {
        return (
          <Form.Item
            key={`seg-${key}-${idx}`}
            label={`${key}（枚举）`}
            required={seg.required}
          >
            <Select
              data-testid={testId}
              value={effectiveSegmentInputs[key] || undefined}
              onChange={(v) =>
                setSegmentInputs((prev) => ({ ...prev, [key]: v }))
              }
              options={(seg.values ?? []).map((v) => ({ value: v, label: v }))}
            />
          </Form.Item>
        );
      }
      return (
        <Form.Item
          key={`seg-${key}-${idx}`}
          label={`${key}（人工输入）`}
          required={seg.required}
        >
          <Input
            data-testid={testId}
            value={effectiveSegmentInputs[key] ?? ''}
            onChange={(e) =>
              setSegmentInputs((prev) => ({ ...prev, [key]: e.target.value }))
            }
          />
        </Form.Item>
      );
    });

  type ResultCheck = { key: string; label: string; pass: boolean };
  const resultChecks: ResultCheck[] =
    result && purpose === 'pressure_drop'
      ? ([
          input.allowable_dp_kpa && input.allowable_dp_kpa > 0
            ? {
                key: 'dp',
                label: `总压降 ${result.dp_kpa.toFixed(2)} / ${input.allowable_dp_kpa} kPa`,
                pass: result.dp_kpa <= input.allowable_dp_kpa + 1e-6,
              }
            : null,
          input.allowable_dp_per_100m_kpa && input.allowable_dp_per_100m_kpa > 0
            ? {
                key: 'dp100',
                label: `100m 压降 ${(result.dp_per_100m_kpa ?? 0).toFixed(2)} / ${input.allowable_dp_per_100m_kpa} kPa`,
                pass:
                  (result.dp_per_100m_kpa ?? 0) <=
                  input.allowable_dp_per_100m_kpa + 1e-6,
              }
            : null,
          input.velocity_limit_m_s && input.velocity_limit_m_s > 0
            ? {
                key: 'velocity',
                label: `流速 ${result.velocity_m_s.toFixed(2)} / ${input.velocity_limit_m_s} m/s`,
                pass: result.velocity_m_s <= input.velocity_limit_m_s + 1e-6,
              }
            : null,
        ].filter((x): x is ResultCheck => x !== null))
      : [];

  const advancedInitialForm = useMemo(
    () => buildAdvancedLineSizingInitialForm(input),
    [input],
  );
  const advancedTableMapping = useMemo(
    () => buildAdvancedPipeTableMapping(input, pipeClasses),
    [input, pipeClasses],
  );
  const advancedLineSizingEntry = useMemo<typeof lineSizingEntry>(
    () => ({
      ...lineSizingEntry,
      build: (f, m) => ({
        ...lineSizingEntry.build(f, m),
        schedule: advancedTableMapping.schedule,
        ...(advancedTableMapping.pipe_material
          ? { pipe_material: advancedTableMapping.pipe_material }
          : {}),
        ...(advancedTableMapping.nominal_size_mm != null
          ? { nominal_size_mm: advancedTableMapping.nominal_size_mm }
          : {}),
        fittings_method: 'K' as const,
        fittings: toApiFittings(
          ((input.fittings ?? []) as PipeFitting[])
            .filter((x) => x.quantity > 0)
            .map((x) => ({
              type: x.type as FittingKind,
              quantity: x.quantity,
              ...(x.K !== undefined ? { K: x.K } : {}),
            })),
        ),
      }),
    }),
    [advancedTableMapping, input.fittings],
  );
  const advancedPanelKey = useMemo(
    () => JSON.stringify({ form: advancedInitialForm, fittings: input.fittings ?? [] }),
    [advancedInitialForm, input.fittings],
  );

  return (
    <div data-testid="pipe-compute-page">
      <PageHeader
        title="PIPE 计算"
        module="PIPE"
        actions={
          isAdvancedMode ? (
            <Tag color="blue" data-testid="pipe-advanced-badge">
              高级模式 · 单相管线（WS-CA-PR-001）
            </Tag>
          ) : (
            <Space>
              <Button
                data-testid="pipe-calculate"
                loading={calculating}
                onClick={() => void handleCalculate()}
              >
                {calcButtonText}
              </Button>
              <Button
                data-testid="pipe-save"
                loading={saving}
                disabled={!result || !calcBody || Boolean(savedInfo) || submitting}
                onClick={() => void handleSave()}
              >
                保存
              </Button>
              <Button
                type="primary"
                data-testid="pipe-submit-review"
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
                data-testid="pipe-writeback"
                disabled={!result}
                onClick={handleWriteBack}
              >
                写回状态点
              </Button>
              {savedInfo && (
                <Tag
                  data-testid="pipe-save-status"
                  color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'default'}
                >
                  {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
                </Tag>
              )}
            </Space>
          )
        }
      />

      <Row gutter={16}>
        <Col span={isAdvancedMode ? 24 : 12}>
          <Space direction="vertical" size={16} style={{ width: '100%' }}>
            <Card title="计算目的" size="small" data-testid="pipe-purpose-card">
              <Segmented
                block
                data-testid="pipe-purpose"
                value={purpose}
                onChange={(v) => handlePurposeChange(v as PipePurpose)}
                options={[
                  { value: 'velocity', label: PURPOSE_META.velocity.label },
                  { value: 'dp', label: PURPOSE_META.dp.label },
                  { value: 'pressure_drop', label: PURPOSE_META.pressure_drop.label },
                ]}
              />
              <Typography.Paragraph
                type="secondary"
                style={{ marginTop: 10, marginBottom: 12 }}
              >
                {PURPOSE_META[purpose].description}
              </Typography.Paragraph>
              {error && (
                <Alert
                  type="error"
                  message={error}
                  data-testid="pipe-error"
                  style={{ marginBottom: 12 }}
                />
              )}
              {purpose === 'velocity' && (
                <Form layout="vertical">
                  <NumField
                    label="目标流速（经济流速 / 安全流速，m/s）"
                    testId="pipe-velocity-limit"
                    value={input.velocity_limit_m_s}
                    step={0.1}
                    min={0.01}
                    onChange={(v) => patch({ velocity_limit_m_s: v })}
                  />
                </Form>
              )}
              {purpose === 'dp' && (
                <Form layout="vertical">
                  <NumField
                    label="允许压降 (kPa/100m)"
                    testId="pipe-sizing-dp-100m"
                    value={input.allowable_dp_per_100m_kpa}
                    step={1}
                    min={0.01}
                    onChange={(v) => patch({ allowable_dp_per_100m_kpa: v })}
                  />
                </Form>
              )}
              {purpose === 'pressure_drop' && (
                <Form layout="vertical">
                  <Form.Item label={`选用管径（${unitSystem === 'US' ? '英制 NPS' : 'DN'}）`} extra={sizeHint}>
                    <Select
                      data-testid="pipe-selected-dn"
                      value={input.selected_dn}
                      onChange={handleDnChange}
                      virtual={false}
                      options={allowedDns.map((dn) => ({
                        value: dn,
                        label: formatPipeSize(dn, unitSystem),
                      }))}
                    />
                  </Form.Item>
                  <Form.Item label="管道内径 (mm)（按等级表壁厚自动选取）">
                    <InputNumber
                      data-testid="pipe-inner-diameter"
                      value={input.inner_diameter_mm}
                      readOnly
                      controls={false}
                      className="value-calculated"
                      style={{ width: '100%' }}
                    />
                  </Form.Item>
                  <NumField
                    label="允许流速上限 (m/s)"
                    testId="pipe-velocity-limit"
                    value={input.velocity_limit_m_s}
                    step={0.1}
                    min={0}
                    onChange={(v) => patch({ velocity_limit_m_s: v })}
                  />
                  <Form.Item style={{ marginBottom: 4 }}>
                    <Checkbox
                      data-testid="pipe-advanced-mode"
                      checked={advancedMode}
                      disabled={(input.flow_mode ?? 'SINGLE') === 'TWO_PHASE'}
                      onChange={(e) => {
                        setAdvancedMode(e.target.checked);
                        setResult(null);
                        setSizingResult(null);
                        setError(null);
                        setCalcBody(null);
                        setSavedInfo(null);
                      }}
                    >
                      高级模式：单相管线水力计算（WS-CA-PR-001）
                    </Checkbox>
                    <Typography.Paragraph
                      type="secondary"
                      style={{ marginTop: 4, marginBottom: 0 }}
                    >
                      复用当前物流、管径、粗糙度、长度与管件输入，额外输出噪声/声速/冲蚀限值与警告，并支持保存、提交校审；仅支持单相流。
                    </Typography.Paragraph>
                  </Form.Item>
                </Form>
              )}
            </Card>

            <Card title="输入条件" size="small">
            <Tabs
              data-testid="pipe-input-tabs"
              defaultActiveKey="stream"
              items={[
                {
                  key: 'stream',
                  label: <span data-testid="pipe-input-tab-stream">物流</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item label="物流" required>
                        <Select
                          data-testid="pipe-stream-select"
                          placeholder="选择物流（DRAFT / CHECKED）"
                          value={input.stream_id}
                          onChange={onSelectStream}
                          options={calcStreams.map((s) => ({
                            value: s.stream_id,
                            label: `${computeStreamLabel(s)}${
                              resolveStreamPhase(s)
                                ? ` (${streamPhaseLabel(resolveStreamPhase(s))})`
                                : ''
                            }`,
                          }))}
                        />
                      </Form.Item>
                      {hasPublishedFormat ? (
                        <>
                          <Form.Item
                            label="管线编号（自动生成）"
                            required
                            extra="按项目已发布的管道编号格式自动拼接；管径取计算结果，流水号项目内唯一"
                          >
                            <Input
                              data-testid="pipe-no-input"
                              value={input.pipe_no ?? ''}
                              readOnly
                              placeholder="计算时自动生成"
                            />
                          </Form.Item>
                          <Space
                            direction="vertical"
                            style={{ width: '100%' }}
                            data-testid="pipe-code-builder"
                          >
                            {renderPipeCodeFields()}
                          </Space>
                        </>
                      ) : (
                        <Form.Item
                          label="管线编号"
                          required
                          extra={
                            codeConfigLoaded
                              ? '当前项目未发布管道编号格式，暂支持手动输入；请在项目配置中发布格式'
                              : undefined
                          }
                        >
                          <Input
                            data-testid="pipe-no-input"
                            value={input.pipe_no ?? ''}
                            onChange={(e) => patch({ pipe_no: e.target.value })}
                            placeholder="如 P-101-A"
                          />
                        </Form.Item>
                      )}
                      <Form.Item label="起点">
                        <Input
                          data-testid="pipe-start"
                          value={input.start_point ?? ''}
                          onChange={(e) => patch({ start_point: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="终点">
                        <Input
                          data-testid="pipe-end"
                          value={input.end_point ?? ''}
                          onChange={(e) => patch({ end_point: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="P&ID 参考">
                        <Input
                          data-testid="pipe-pid-ref"
                          value={input.pid_ref ?? ''}
                          onChange={(e) => patch({ pid_ref: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="核算类型">
                        <Select
                          data-testid="pipe-flow-mode"
                          value={input.flow_mode ?? 'SINGLE'}
                          onChange={(v) => patch({ flow_mode: v })}
                          options={[
                            { value: 'SINGLE', label: '单相流管径核算' },
                            { value: 'TWO_PHASE', label: '混相流管径核算' },
                          ]}
                        />
                      </Form.Item>
                    </Form>
                  ),
                },
                {
                  key: 'geometry',
                  label: <span data-testid="pipe-input-tab-geometry">几何</span>,
                  children: (
                    <Form layout="vertical">
                      <NumField
                        label="直管长度 (m)"
                        testId="pipe-length"
                        value={input.length_m}
                        step={1}
                        min={0}
                        onChange={(v) => patch({ length_m: v })}
                      />
                      <NumField
                        label="高程差 (m，正=向上)"
                        testId="pipe-elevation"
                        value={input.elevation_change_m ?? 0}
                        step={1}
                        onChange={(v) => patch({ elevation_change_m: v })}
                      />
                      <NumField
                        label="粗糙度 (mm)"
                        testId="pipe-roughness"
                        value={input.roughness_mm ?? 0.046}
                        step={0.001}
                        min={0}
                        onChange={(v) => patch({ roughness_mm: v })}
                      />
                      <NumField
                        label="许用总压降 (kPa)"
                        testId="pipe-allowable-dp"
                        value={input.allowable_dp_kpa}
                        step={1}
                        min={0}
                        onChange={(v) => patch({ allowable_dp_kpa: v })}
                      />
                    </Form>
                  ),
                },
                {
                  key: 'fittings',
                  label: '管件',
                  children: (
                    <Form layout="vertical">
                      <Form.Item
                        label="管件列表（类型 / 数量 / 规格；局部阻力按 Crane K 值计算）"
                      >
                        <FittingRows
                          rows={fittingRows}
                          onChange={(rows) => patch({ fittings: rows })}
                        />
                      </Form.Item>
                      <Descriptions size="small" column={2} className="calc-result" data-testid="pipe-fitting-summary">
                        <Descriptions.Item label="总局部阻力系数 K">
                          {localK.toFixed(3)}
                        </Descriptions.Item>
                        <Descriptions.Item label="管件当量长度 (m)">
                          {localEqLen.toFixed(2)}
                        </Descriptions.Item>
                      </Descriptions>
                    </Form>
                  ),
                },
                {
                  key: 'single',
                  label: '单相流',
                  children: (
                    <Form layout="vertical">
                      <Row gutter={12}>
                        <Col span={12}>
                          <Form.Item label="介质名称">
                            <Input
                              data-testid="pipe-fluid-name"
                              value={input.fluid_name ?? ''}
                              onChange={(e) => patch({ fluid_name: e.target.value })}
                            />
                          </Form.Item>
                        </Col>
                        <Col span={12}>
                          <Form.Item label="流体性质">
                            <Input
                              data-testid="pipe-fluid-character"
                              value={input.fluid_character ?? ''}
                              onChange={(e) => patch({ fluid_character: e.target.value })}
                            />
                          </Form.Item>
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="输送温度 (°C)"
                            testId="pipe-operating-temp"
                            value={input.operating_temperature_c}
                            step={1}
                            onChange={(v) => patch({ operating_temperature_c: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="操作压力 (bar)"
                            testId="pipe-operating-pressure"
                            value={input.operating_pressure_bar}
                            step={0.1}
                            min={0}
                            onChange={(v) => patch({ operating_pressure_bar: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="正常质量流量 (kg/h)"
                            testId="pipe-normal-mass-flow"
                            value={input.normal_mass_flow_kg_h}
                            step={100}
                            min={0}
                            onChange={(v) => patch({ normal_mass_flow_kg_h: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="最大流量系数"
                            testId="pipe-max-flow-factor"
                            value={input.max_flow_factor}
                            step={0.05}
                            min={0}
                            onChange={(v) => patch({ max_flow_factor: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="最大质量流量 (kg/h，留空按系数计算)"
                            testId="pipe-max-mass-flow"
                            value={input.max_mass_flow_kg_h}
                            step={100}
                            min={0}
                            onChange={(v) => patch({ max_mass_flow_kg_h: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="输送密度 (kg/m³)"
                            testId="pipe-density"
                            value={input.density_kg_m3}
                            step={10}
                            min={0.001}
                            onChange={(v) => patch({ density_kg_m3: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="动力粘度 (cP)"
                            testId="pipe-viscosity-cp"
                            value={input.viscosity_cp}
                            step={0.1}
                            min={0}
                            onChange={(v) => patch({ viscosity_cp: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="运动粘度 (cSt)"
                            testId="pipe-viscosity-cst"
                            value={input.viscosity_cst}
                            step={0.1}
                            min={0}
                            onChange={(v) =>
                              patch({
                                viscosity_cst: v,
                                viscosity_cp: (v * (input.density_kg_m3 ?? 1000)) / 1000,
                              })
                            }
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="汽化率 (0~1)"
                            testId="pipe-vapour-fraction"
                            value={input.vapour_fraction}
                            step={0.05}
                            min={0}
                            max={1}
                            onChange={(v) => patch({ vapour_fraction: v })}
                          />
                        </Col>
                      </Row>
                    </Form>
                  ),
                },
                {
                  key: 'multiphase',
                  label: '混相流',
                  children: (
                    <Form layout="vertical">
                      <Row gutter={12}>
                        <Col span={12}>
                          <NumField
                            label="气相质量流量 qmg (kg/h)"
                            testId="pipe-gas-mass-flow"
                            value={input.gas_mass_flow_kg_h}
                            step={100}
                            min={0}
                            onChange={(v) => patch({ gas_mass_flow_kg_h: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="气相密度 ρg (kg/m³)"
                            testId="pipe-gas-density"
                            value={input.gas_density_kg_m3}
                            step={0.1}
                            min={0.001}
                            onChange={(v) => patch({ gas_density_kg_m3: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="气相粘度 (cP)"
                            testId="pipe-gas-viscosity"
                            value={input.gas_viscosity_cp}
                            step={0.01}
                            min={0}
                            onChange={(v) => patch({ gas_viscosity_cp: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="绝热指数"
                            testId="pipe-gas-k"
                            value={input.gas_adiabatic_index}
                            step={0.05}
                            onChange={(v) => patch({ gas_adiabatic_index: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="液相质量流量 qml (kg/h)"
                            testId="pipe-liquid-mass-flow"
                            value={input.liquid_mass_flow_kg_h}
                            step={100}
                            min={0}
                            onChange={(v) => patch({ liquid_mass_flow_kg_h: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="液相密度 ρl (kg/m³)"
                            testId="pipe-liquid-density"
                            value={input.liquid_density_kg_m3}
                            step={10}
                            min={0.001}
                            onChange={(v) => patch({ liquid_density_kg_m3: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="液相粘度 (cP)"
                            testId="pipe-liquid-viscosity"
                            value={input.liquid_viscosity_cp}
                            step={0.1}
                            min={0}
                            onChange={(v) => patch({ liquid_viscosity_cp: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="表面张力 (dyne/cm)"
                            testId="pipe-surface-tension"
                            value={input.surface_tension_dyne_cm}
                            step={1}
                            min={0}
                            onChange={(v) => patch({ surface_tension_dyne_cm: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="进口压力 (bar)"
                            testId="pipe-inlet-pressure"
                            value={input.inlet_pressure_bar}
                            step={0.1}
                            min={0}
                            onChange={(v) => patch({ inlet_pressure_bar: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="出口压力 (bar)"
                            testId="pipe-outlet-pressure"
                            value={input.outlet_pressure_bar}
                            step={0.1}
                            min={0}
                            onChange={(v) => patch({ outlet_pressure_bar: v })}
                          />
                        </Col>
                        <Col span={12}>
                          <NumField
                            label="均相密度 (kg/m³，留空自动)"
                            testId="pipe-homogeneous-density"
                            value={input.homogeneous_density_kg_m3}
                            step={10}
                            min={0}
                            onChange={(v) => patch({ homogeneous_density_kg_m3: v })}
                          />
                        </Col>
                      </Row>
                    </Form>
                  ),
                },
                {
                  key: 'design',
                  label: <span data-testid="pipe-input-tab-design">设计条件</span>,
                  children: (
                    <Form layout="vertical">
                      <NumField
                        label="设计余量 (%)"
                        testId="pipe-design-margin"
                        value={input.design_margin_pct ?? 0}
                        step={1}
                        min={0}
                        onChange={(v) => patch({ design_margin_pct: v })}
                      />
                      <NumField
                        label="设计压力 (MPa)"
                        testId="pipe-design-p"
                        value={input.design_pressure_mpa}
                        step={0.1}
                        onChange={(v) => patch({ design_pressure_mpa: v })}
                      />
                      <NumField
                        label="设计温度 (°C)"
                        testId="pipe-design-t"
                        value={input.design_temperature_c}
                        step={5}
                        onChange={(v) => patch({ design_temperature_c: v })}
                      />
                      <NumField
                        label="腐蚀余量 (mm)"
                        testId="pipe-corrosion"
                        value={input.corrosion_allowance_mm}
                        step={0.5}
                        onChange={(v) => patch({ corrosion_allowance_mm: v })}
                      />
                      <Form.Item label="管道等级">
                        <Select
                          data-testid="pipe-class-select"
                          value={input.pipe_class_id}
                          onChange={handlePipeClassChange}
                          allowClear
                          placeholder="不使用管道等级（标准工程管径体系）"
                          options={pipeClasses.map((p) => ({
                            value: p.pipe_class_id,
                            label: p.code,
                          }))}
                        />
                      </Form.Item>
                      <Form.Item label="管道类型">
                        <Input
                          value={input.pipe_type ?? ''}
                          onChange={(e) => patch({ pipe_type: e.target.value })}
                        />
                      </Form.Item>
                      <Form.Item label="管道等级（来自等级表）">
                        <Input
                          data-testid="pipe-grade-display"
                          value={selectedClass?.code ?? ''}
                          readOnly
                          placeholder="由上方管道等级选择决定"
                        />
                      </Form.Item>
                      <Form.Item label="材料代码（来自等级表）">
                        <Input
                          data-testid="pipe-material-display"
                          value={
                            selectedClass?.material ??
                            selectedClass?.base_material ??
                            selectedClass?.material_standard ??
                            ''
                          }
                          readOnly
                          placeholder="由管道等级表决定"
                        />
                      </Form.Item>
                    </Form>
                  ),
                },
                {
                  key: 'insulation',
                  label: <span data-testid="pipe-input-tab-insulation">绝热</span>,
                  children: (
                    <Form layout="vertical">
                      <Form.Item label="绝热代号">
                        <Input
                          data-testid="pipe-insulation-code"
                          value={input.insulation_code ?? ''}
                          onChange={(e) => patch({ insulation_code: e.target.value })}
                        />
                      </Form.Item>
                      <NumField
                        label="绝热厚度 (mm)"
                        testId="pipe-insulation-thickness"
                        value={input.insulation_thickness_mm}
                        step={5}
                        min={0}
                        onChange={(v) => patch({ insulation_thickness_mm: v })}
                      />
                      <Form.Item label="伴热">
                        <Select
                          data-testid="pipe-heat-trace"
                          value={input.heat_trace ? 'yes' : 'no'}
                          onChange={(v) => patch({ heat_trace: v === 'yes' })}
                          options={[
                            { value: 'no', label: '无' },
                            { value: 'yes', label: '有' },
                          ]}
                        />
                      </Form.Item>
                    </Form>
                  ),
                },
                {
                  key: 'extra',
                  label: <span data-testid="pipe-input-tab-extra">扩展计算</span>,
                  children: (
                    <PipeExtraPanel
                      projectId={projectId}
                      workspaceId={workspaceId}
                    />
                  ),
                },
              ]}
            />
          </Card>
          {isAdvancedMode && (
            <Card
              title="高级模式：单相管线水力计算（WS-CA-PR-001）"
              size="small"
              data-testid="pipe-advanced-card"
            >
              <Alert
                type="info"
                showIcon
                message="已复用当前物流、管径、粗糙度、长度与管件输入作为初始值；高级模式结果与历史记录独立保存为 LineSizingResult。"
                style={{ marginBottom: 12 }}
              />
              <PipeExtraEntry
                key={advancedPanelKey}
                entry={advancedLineSizingEntry}
                projectId={projectId}
                workspaceId={workspaceId}
                initialForm={advancedInitialForm}
              />
            </Card>
          )}
          </Space>
        </Col>

        {!isAdvancedMode && (
        <Col span={12}>
          <Card title="结果" size="small" className="calc-result" data-testid="pipe-result-card">
            {!result && !sizingResult && !error && (
              <Typography.Text type="secondary">{PURPOSE_META[purpose].empty}</Typography.Text>
            )}
            {sizingResult && (
              <Space
                direction="vertical"
                size={14}
                style={{ width: '100%' }}
                data-testid="pipe-sizing-result"
              >
                <Alert
                  type="success"
                  showIcon
                  message={
                    sizingResult.method === 'velocity'
                      ? `按目标流速 ${sizingResult.target_velocity_m_s} m/s 计算：理论所需内径 ${sizingResult.required_diameter_mm.toFixed(2)} mm，推荐标准管径 ${formatPipeSize(sizingResult.recommended_dn, unitSystem)}`
                      : `满足允许压降 ≤ ${sizingResult.allowable_dp_per_100m_kpa} kPa/100m 的最小标准管径为 ${formatPipeSize(sizingResult.recommended_dn, unitSystem)}（实际 ${sizingResult.candidate.dp_per_100m_kpa.toFixed(2)} kPa/100m）`
                  }
                />
                <Row gutter={12}>
                  <Col span={8}>
                    <Statistic
                      title="推荐管径"
                      value={formatPipeSize(sizingResult.recommended_dn, unitSystem)}
                      data-testid="pipe-sizing-dn"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="实际内径 (mm)"
                      value={sizingResult.candidate.inner_diameter_mm}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="实际流速 (m/s)"
                      value={sizingResult.candidate.velocity_m_s}
                      precision={3}
                    />
                  </Col>
                </Row>
                <Row gutter={12}>
                  {sizingResult.method === 'velocity' ? (
                    <>
                      <Col span={8}>
                        <Statistic
                          title="理论所需内径 (mm)"
                          value={sizingResult.required_diameter_mm}
                          precision={2}
                        />
                      </Col>
                      <Col span={8}>
                        <Statistic
                          title="目标流速 (m/s)"
                          value={sizingResult.target_velocity_m_s}
                          precision={2}
                        />
                      </Col>
                    </>
                  ) : (
                    <Col span={8}>
                      <Statistic
                        title="允许 100m 压降 (kPa)"
                        value={sizingResult.allowable_dp_per_100m_kpa}
                        precision={2}
                      />
                    </Col>
                  )}
                  <Col span={8}>
                    <Statistic
                      title="100m 压降 (kPa)"
                      value={sizingResult.candidate.dp_per_100m_kpa}
                      precision={2}
                    />
                  </Col>
                </Row>
                <Descriptions size="small" column={2}>
                  <Descriptions.Item label="雷诺数 Re">
                    {sizingResult.candidate.reynolds.toFixed(0)}
                  </Descriptions.Item>
                  <Descriptions.Item label="摩擦系数 λ">
                    {sizingResult.candidate.friction_factor.toFixed(5)}
                  </Descriptions.Item>
                </Descriptions>
                <Button
                  type="primary"
                  data-testid="pipe-apply-dn"
                  onClick={handleApplySizing}
                >
                  采用 {formatPipeSize(sizingResult.recommended_dn, unitSystem)} 并校核压降
                </Button>
              </Space>
            )}
            {result && (
              <Space direction="vertical" size={14} style={{ width: '100%' }}>
                <Row gutter={12}>
                  <Col span={8}>
                    <Statistic
                      title="总压降 (kPa)"
                      value={result.dp_kpa}
                      precision={3}
                      data-testid="pipe-result-dp"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="流速 (m/s)"
                      value={result.velocity_m_s}
                      precision={3}
                      data-testid="pipe-result-velocity"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="100m 压降 (kPa)"
                      value={result.dp_per_100m_kpa ?? 0}
                      precision={2}
                      data-testid="pipe-result-dp100"
                    />
                  </Col>
                </Row>
                <Row gutter={12}>
                  <Col span={8}>
                    <Statistic
                      title="雷诺数 Re"
                      value={result.reynolds ?? 0}
                      precision={0}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="摩擦系数 λ"
                      value={result.friction_factor ?? 0}
                      precision={5}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="管径 (mm)"
                      value={result.diameter_mm}
                      precision={0}
                    />
                  </Col>
                </Row>

                <Descriptions size="small" column={2} data-testid="pipe-result-details">
                  <Descriptions.Item label="核算类型">
                    {isTwoPhaseMode ? '混相流' : '单相流'}
                  </Descriptions.Item>
                  <Descriptions.Item label="流型">
                    <Tag>{FLOW_PATTERN_LABEL[result.flow_pattern]}</Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="总局部阻力系数 K">
                    {(result.total_K ?? 0).toFixed(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="管件当量长度 (m)">
                    {(result.equivalent_length_m ?? 0).toFixed(2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="直管长度 (m)">
                    {(result.total_length_m ?? input.length_m ?? 0).toFixed(2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="压降梯度 (kPa/m)">
                    {(result.pressure_gradient_kpa_m ?? 0).toFixed(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="最大质量流量 (kg/h)">
                    {(result.mass_flow_kg_h ?? 0).toFixed(2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="最大体积流量 (m³/h)">
                    {(result.max_flow_m3_h ?? 0).toFixed(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="密度 (kg/m³)">
                    {(result.density_kg_m3 ?? input.density_kg_m3 ?? 0).toFixed(2)}
                  </Descriptions.Item>
                  <Descriptions.Item label="动力粘度 (cP)">
                    {(result.viscosity_cp ?? input.viscosity_cp ?? 0).toFixed(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="出口压力 (MPaA)">
                    {((result.outlet_pressure_pa ?? 0) / 1e6).toFixed(4)}
                  </Descriptions.Item>
                  <Descriptions.Item label="校核结果">
                    <Tag
                      color={
                        result.check_result === 'FAIL'
                          ? 'red'
                          : result.check_result === 'WARNING'
                            ? 'orange'
                            : 'green'
                      }
                    >
                      {result.check_result ?? '—'}
                      {result.check_result_reason ? `（${result.check_result_reason}）` : ''}
                    </Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="置信度">
                    {result.confidence ?? '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="流态">
                    {(result.flow_regimes ?? []).join(', ') || '—'}
                  </Descriptions.Item>
                  {resultChecks.length > 0 && (
                    <Descriptions.Item label="限值校核" span={2}>
                      <Space wrap data-testid="pipe-limit-checks">
                        {resultChecks.map((check) => (
                          <Tag key={check.key} color={check.pass ? 'green' : 'red'}>
                            {check.label} · {check.pass ? '达标' : '超限'}
                          </Tag>
                        ))}
                      </Space>
                    </Descriptions.Item>
                  )}
                </Descriptions>

                {result.two_phase && (
                  <Card size="small" title="两相流结果" data-testid="pipe-two-phase-card">
                    <Descriptions size="small" column={2}>
                      <Descriptions.Item label="流型">
                        {FLOW_PATTERN_LABEL[result.two_phase.pattern]}
                      </Descriptions.Item>
                      <Descriptions.Item label="持液率">
                        {result.two_phase.liquid_holdup}
                      </Descriptions.Item>
                    </Descriptions>
                  </Card>
                )}
              </Space>
            )}
          </Card>
        </Col>
        )}
      </Row>
    </div>
  );
}

export default PipeComputePage;
