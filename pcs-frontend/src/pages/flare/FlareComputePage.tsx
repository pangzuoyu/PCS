/**
 * FLARE 火炬系统计算页（总管 / KOD + 水封 / 火炬高度与热辐射 / 火炬头）。
 *
 * 计算采用 exact 模式，输入字段按 API 521 / 样表 WS-CA-PR-002/004/012 对齐；
 * 支持从 BEDD、物流、热值与安全数据自动取值并保留来源标注，允许手工覆盖。
 */
import { useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Form,
  Input,
  InputNumber,
  message,
  Row,
  Select,
  Space,
  Statistic,
  Tabs,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { flareApi } from '../../api/flare';
import { recordActionsApi } from '../../api/recordActions';
import { extractPcsError } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import type { FlareAutoFillResponse } from '../../api/flare';
import type {
  CalculationMode,
  FlareDispersionRequest,
  FlareDispersionResponse,
  FlareResultCreateRequest,
  FlareTipRequest,
  FlareTipResponse,
  HeaderSizingRequest,
  HeaderSizingResponse,
  KodSizingRequest,
  KodSizingResponse,
  FlareNoiseRequest,
  FlareNoiseResponse,
  StackDesignRequest,
  StackDesignResponse,
  StabilityClass,
} from '../../types/flare';

type FlareTab = 'header' | 'kod' | 'stack' | 'tip' | 'dispersion' | 'noise';
type StackSaveType = 'STACK_HEIGHT' | 'RADIATION';

type CalcContext =
  | { kind: 'header'; request: HeaderSizingRequest; response: HeaderSizingResponse }
  | { kind: 'kod'; request: KodSizingRequest; response: KodSizingResponse }
  | {
      kind: 'stack';
      request: StackDesignRequest;
      response: StackDesignResponse;
      calcType: StackSaveType;
    }
  | { kind: 'tip'; request: FlareTipRequest; response: FlareTipResponse }
  | { kind: 'dispersion'; request: FlareDispersionRequest; response: FlareDispersionResponse }
  | { kind: 'noise'; request: FlareNoiseRequest; response: FlareNoiseResponse };

interface RadiationCaseForm {
  name: string;
  max_allowable_radiation_kw_m2: number;
  solar_radiation_kw_m2: number;
  horizontal_distance_m: number | null;
}

interface HeaderForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  exact_pipe_inner_diameter_mm: number;
  exact_pipe_roughness_mm: number;
  exact_pipe_length_m: number;
  exact_std_gas_flow_sm3_d: number;
  exact_pressure_kpa_abs: number;
  mw_kg_kmol: number;
  exact_gas_temperature_c: number;
  exact_gas_viscosity_cp: number;
  exact_specific_heat_ratio: number;
  exact_pressure_mode: 'subtract_from_inlet' | 'add_to_outlet';
}

interface KodForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  exact_liquid_mass_flow_kgh: number;
  exact_vapor_mass_flow_kgh: number;
  liquid_density_kg_m3: number;
  vapor_density_kg_m3: number;
  exact_vapor_viscosity_cp: number;
  exact_droplet_diameter_micron: number;
  exact_vessel_diameter_m: number;
  exact_vessel_length_m: number;
  exact_vapor_passes: number;
  exact_slops_volume_m3: number;
  exact_liquid_holdup_min: number;
  exact_drag_coefficient: number;
  exact_gravity_m_s2: number;
  header_pressure_pa: number;
  seal_pot_pressure_pa: number;
  water_density_kg_m3: number;
  safety_factor: number;
  surge_pressure_pa: number;
}

interface StackForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  exact_flow_sm3_h: number;
  exact_mw_kg_kmol: number;
  exact_flowing_temp_c: number;
  exact_air_temp_c: number;
  exact_lel_vol_pct: number;
  exact_hvn_mj_sm3: number;
  exact_specific_heat_ratio: number;
  exact_tip_pressure_kpa_abs: number;
  exact_wind_speed_kmh: number;
  exact_mach: number;
  exact_fraction_radiated: number;
  exact_transmissivity: number;
  exact_radiation_cases: RadiationCaseForm[];
}

interface TipForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  mw_kg_kmol: number;
  exact_flow_sm3_h: number;
  exact_flowing_temp_c: number;
  exact_air_temp_c: number;
  exact_lel_vol_pct: number;
  exact_wind_speed_kmh: number;
  exact_mach: number;
  exact_tip_pressure_kpa_abs: number;
  exact_specific_heat_ratio: number;
}

interface DispersionForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  exact_atmospheric_pressure_mbar: number;
  exact_ambient_temperature_c: number;
  exact_stack_temperature_c: number;
  molecular_weight_kg_kmol: number;
  exact_emission_rate_kg_s: number;
  exact_stack_diameter_m: number;
  exact_wind_speed_m_s: number;
  exact_stack_height_m: number;
  exact_stability_class: StabilityClass;
  exact_downwind_distance_m: number;
  exact_crosswind_distance_m: number;
  exact_vertical_distance_m: number;
}

interface NoiseForm {
  standard_profile_code: string;
  calculation_mode: CalculationMode;
  exact_flare_height_ft: number;
  exact_receiver_distance_ft: number;
  exact_flare_gas_flow_mmscfd: number | null;
  exact_lhv_btu_scf: number | null;
  exact_flare_gas_mass_lbm_h: number;
  exact_lhv_btu_lbm: number;
  exact_thermoacoustic_efficiency: number;
  exact_low_freq_falloff_db_oct: number;
  exact_high_freq_falloff_db_oct: number;
}

const DEFAULT_TAG = 'FLARE-01';
const PROFILE_OPTIONS = ['API_521', 'GB_50160', 'ISO_23251'].map((v) => ({
  value: v,
  label: v,
}));

const DEFAULT_CASES: RadiationCaseForm[] = [
  { name: '人员允许', max_allowable_radiation_kw_m2: 9.46, solar_radiation_kw_m2: 0, horizontal_distance_m: null },
  { name: '紧急允许', max_allowable_radiation_kw_m2: 6.31, solar_radiation_kw_m2: 0, horizontal_distance_m: 45.7 },
  { name: '厂界/设备', max_allowable_radiation_kw_m2: 4.73, solar_radiation_kw_m2: 0, horizontal_distance_m: 45.7 },
];

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

function finiteOrNull(v: unknown): number | null {
  const n = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(n) ? n : null;
}

function buildSaveRequest(
  ctx: CalcContext,
  meta: { projectId: string; workspaceId: string; tagNumber: string },
): FlareResultCreateRequest {
  const base = {
    project_id: meta.projectId,
    workspace_id: meta.workspaceId,
    tag_number: meta.tagNumber,
    standard_profile_code: ctx.request.standard_profile_code ?? 'API_521',
    sign_status: 'DRAFT' as const,
  };
  switch (ctx.kind) {
    case 'header':
      return {
        ...base,
        calc_type: 'HEADER_SIZING',
        header_diameter_mm: finiteOrNull(ctx.response.diameter_m * 1000),
        header_mach: finiteOrNull(ctx.response.actual_mach),
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
    case 'kod':
      return {
        ...base,
        calc_type: 'KOD_SIZING',
        kod_diameter_mm: finiteOrNull(ctx.response.kod.diameter_m * 1000),
        water_seal_height_mm: finiteOrNull(ctx.response.water_seal.h_design_m * 1000),
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
    case 'stack':
      return {
        ...base,
        calc_type: ctx.calcType,
        stack_height_m: finiteOrNull(ctx.response.stack_height.h_stack_m),
        radiation_at_grade_kw_m2: finiteOrNull(ctx.response.radiation.q_at_receptor_kw_m2),
        radiation_limit_kw_m2: finiteOrNull(ctx.response.radiation.bedd_limit_kw_m2),
        pass: ctx.response.radiation.bedd_compliant,
        radiation_check_json: { ...ctx.response.radiation },
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
    case 'tip':
      return {
        ...base,
        calc_type: 'FLARE_TIP',
        flare_tip_diameter_mm: finiteOrNull(ctx.response.tip_diameter_m * 1000),
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
    case 'dispersion':
      return {
        ...base,
        calc_type: 'DISPERSION',
        input_json: { ...ctx.request },
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
    case 'noise':
      return {
        ...base,
        calc_type: 'NOISE',
        input_json: { ...ctx.request },
        output_json: { ...ctx.response },
      } as FlareResultCreateRequest;
  }
}

function SourceTag({ fieldKey, autoFill }: { fieldKey: string; autoFill: FlareAutoFillResponse | null }) {
  const f = autoFill?.fields?.[fieldKey];
  if (!f) return null;
  return (
    <Tag color="blue" style={{ marginLeft: 6 }}>
      {f.source}
    </Tag>
  );
}

function ExactResult({ exact }: { exact?: Record<string, unknown> | null }) {
  if (!exact) return null;
  const entries = Object.entries(exact).filter(
    ([, v]) => v !== null && v !== undefined && typeof v !== 'object',
  );
  const complex = Object.entries(exact).filter(
    ([, v]) => v !== null && v !== undefined && typeof v === 'object',
  );
  return (
    <div data-testid="flare-exact-result" style={{ marginTop: 16 }}>
      <Typography.Title level={5}>精确计算结果（样表口径）</Typography.Title>
      <Row gutter={[16, 12]}>
        {entries.map(([key, value]) => (
          <Col span={8} key={key}>
            <Statistic
              title={key}
              value={typeof value === 'number' ? Number(value.toFixed(6)) : String(value)}
            />
          </Col>
        ))}
      </Row>
      {complex.map(([key, value]) => (
        <div key={key} style={{ marginTop: 8 }}>
          <Typography.Text strong>{key}</Typography.Text>
          <pre style={{ margin: 0, whiteSpace: 'pre-wrap', fontSize: 12 }}>
            {JSON.stringify(value, null, 2)}
          </pre>
        </div>
      ))}
      {exact.formula_ref != null && <Tag style={{ marginTop: 8 }}>{String(exact.formula_ref)}</Tag>}
    </div>
  );
}

export function FlareComputePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;

  const [tab, setTab] = useState<FlareTab>('header');
  const [result, setResult] = useState<CalcContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [tagNumber, setTagNumber] = useState(DEFAULT_TAG);
  const tagError = useEquipmentCodeTagError(effectiveProjectId, tagNumber);
  const [streamId, setStreamId] = useState('');
  const [autoFill, setAutoFill] = useState<FlareAutoFillResponse | null>(null);
  const [autoFilling, setAutoFilling] = useState(false);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    recordHash: string;
    tag: string;
    status: 'DRAFT' | 'IN_APPROVAL';
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [stackCalcType, setStackCalcType] = useState<StackSaveType>('RADIATION');

  const [header, setHeader] = useState<HeaderForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    exact_pipe_inner_diameter_mm: 500,
    exact_pipe_roughness_mm: 0.05,
    exact_pipe_length_m: 600,
    exact_std_gas_flow_sm3_d: 5_583_625.58,
    exact_pressure_kpa_abs: 108,
    mw_kg_kmol: 46.1,
    exact_gas_temperature_c: 150,
    exact_gas_viscosity_cp: 0.012,
    exact_specific_heat_ratio: 1.1,
    exact_pressure_mode: 'subtract_from_inlet',
  });
  const [kod, setKod] = useState<KodForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    exact_liquid_mass_flow_kgh: 1000,
    exact_vapor_mass_flow_kgh: 10000,
    liquid_density_kg_m3: 800,
    vapor_density_kg_m3: 1.2,
    exact_vapor_viscosity_cp: 0.012,
    exact_droplet_diameter_micron: 300,
    exact_vessel_diameter_m: 3.62,
    exact_vessel_length_m: 4.57,
    exact_vapor_passes: 1,
    exact_slops_volume_m3: 0,
    exact_liquid_holdup_min: 30,
    exact_drag_coefficient: 1.3,
    exact_gravity_m_s2: 9.8,
    header_pressure_pa: 200000,
    seal_pot_pressure_pa: 101325,
    water_density_kg_m3: 1000,
    safety_factor: 1.5,
    surge_pressure_pa: 0,
  });
  const [stack, setStack] = useState<StackForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    exact_flow_sm3_h: 232651.065721061,
    exact_mw_kg_kmol: 46.1,
    exact_flowing_temp_c: 150,
    exact_air_temp_c: 16,
    exact_lel_vol_pct: 2.1,
    exact_hvn_mj_sm3: 97.51645,
    exact_specific_heat_ratio: 1.1,
    exact_tip_pressure_kpa_abs: 108,
    exact_wind_speed_kmh: 32.2,
    exact_mach: 0.5,
    exact_fraction_radiated: 0.3,
    exact_transmissivity: 1,
    exact_radiation_cases: DEFAULT_CASES,
  });
  const [tip, setTip] = useState<TipForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    mw_kg_kmol: 46.1,
    exact_flow_sm3_h: 232651.065721061,
    exact_flowing_temp_c: 150,
    exact_air_temp_c: 16,
    exact_lel_vol_pct: 2.1,
    exact_wind_speed_kmh: 32.2,
    exact_mach: 0.5,
    exact_tip_pressure_kpa_abs: 108,
    exact_specific_heat_ratio: 1.1,
  });
  const [dispersion, setDispersion] = useState<DispersionForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    exact_atmospheric_pressure_mbar: 1013,
    exact_ambient_temperature_c: 20,
    exact_stack_temperature_c: -20,
    molecular_weight_kg_kmol: 13.668499188201094,
    exact_emission_rate_kg_s: 6.5,
    exact_stack_diameter_m: 0.254,
    exact_wind_speed_m_s: 7,
    exact_stack_height_m: 8.266,
    exact_stability_class: 'D',
    exact_downwind_distance_m: 49,
    exact_crosswind_distance_m: 0,
    exact_vertical_distance_m: 17.8,
  });
  const [noise, setNoise] = useState<NoiseForm>({
    standard_profile_code: 'API_521',
    calculation_mode: 'exact',
    exact_flare_height_ft: 200,
    exact_receiver_distance_ft: 200,
    exact_flare_gas_flow_mmscfd: null,
    exact_lhv_btu_scf: null,
    exact_flare_gas_mass_lbm_h: 208400,
    exact_lhv_btu_lbm: 12153,
    exact_thermoacoustic_efficiency: 1e-6,
    exact_low_freq_falloff_db_oct: 8.5,
    exact_high_freq_falloff_db_oct: 2.8,
  });

  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const handleTabChange = (key: string) => {
    setTab(key as FlareTab);
    setError(null);
    clearResult();
  };

  const handleAutoFill = async () => {
    setError(null);
    if (!effectiveProjectId) {
      setError('请先在顶栏选择项目');
      return;
    }
    setAutoFilling(true);
    try {
      const res = await flareApi.autoFill({
        project_id: effectiveProjectId,
        stream_id: streamId.trim() || null,
        standard_profile_code: 'API_521',
      });
      setAutoFill(res);
      const val = (k: string) => finiteOrNull(res.fields?.[k]?.value);
      setHeader((p) => ({
        ...p,
        exact_pipe_inner_diameter_mm: val('pipe_inner_diameter_mm') ?? p.exact_pipe_inner_diameter_mm,
        exact_pipe_roughness_mm: val('pipe_roughness_mm') ?? p.exact_pipe_roughness_mm,
        exact_pipe_length_m: val('pipe_length_m') ?? p.exact_pipe_length_m,
        exact_std_gas_flow_sm3_d: val('std_gas_flow_sm3_d') ?? p.exact_std_gas_flow_sm3_d,
        exact_pressure_kpa_abs: val('pressure_kpa_abs') ?? p.exact_pressure_kpa_abs,
        mw_kg_kmol: val('mw_kg_kmol') ?? p.mw_kg_kmol,
        exact_gas_temperature_c: val('flowing_temp_c') ?? p.exact_gas_temperature_c,
        exact_gas_viscosity_cp: val('vapor_viscosity_cp') ?? p.exact_gas_viscosity_cp,
        exact_specific_heat_ratio: val('specific_heat_ratio') ?? p.exact_specific_heat_ratio,
      }));
      setKod((p) => ({
        ...p,
        exact_liquid_mass_flow_kgh: val('liquid_mass_flow_kgh') ?? p.exact_liquid_mass_flow_kgh,
        exact_vapor_mass_flow_kgh: val('vapor_mass_flow_kgh') ?? p.exact_vapor_mass_flow_kgh,
        liquid_density_kg_m3: val('liquid_density_kg_m3') ?? p.liquid_density_kg_m3,
        vapor_density_kg_m3: val('vapor_density_kg_m3') ?? p.vapor_density_kg_m3,
        exact_vapor_viscosity_cp: val('vapor_viscosity_cp') ?? p.exact_vapor_viscosity_cp,
        exact_droplet_diameter_micron: val('droplet_diameter_micron') ?? p.exact_droplet_diameter_micron,
        exact_vessel_diameter_m: val('vessel_diameter_m') ?? p.exact_vessel_diameter_m,
        exact_vessel_length_m: val('vessel_length_m') ?? p.exact_vessel_length_m,
        exact_slops_volume_m3: val('slops_volume_m3') ?? p.exact_slops_volume_m3,
        exact_liquid_holdup_min: val('liquid_holdup_min') ?? p.exact_liquid_holdup_min,
        exact_drag_coefficient: val('drag_coefficient') ?? p.exact_drag_coefficient,
      }));
      setStack((p) => {
        const cases = p.exact_radiation_cases.map((c) => ({ ...c }));
        const personnel = val('allowable_radiation_personnel_kw_m2');
        const emergency = val('allowable_radiation_emergency_kw_m2');
        const property = val('allowable_radiation_property_line_kw_m2') ?? val('allowable_radiation_kw_m2');
        if (personnel !== null) cases[0].max_allowable_radiation_kw_m2 = personnel;
        if (emergency !== null) cases[1].max_allowable_radiation_kw_m2 = emergency;
        if (property !== null) cases[2].max_allowable_radiation_kw_m2 = property;
        const solar = val('solar_radiation_kw_m2');
        if (solar !== null) cases.forEach((c) => { c.solar_radiation_kw_m2 = solar; });
        return {
          ...p,
          exact_flow_sm3_h: val('flow_sm3_h') ?? p.exact_flow_sm3_h,
          exact_mw_kg_kmol: val('mw_kg_kmol') ?? p.exact_mw_kg_kmol,
          exact_flowing_temp_c: val('flowing_temp_c') ?? p.exact_flowing_temp_c,
          exact_air_temp_c: val('air_temp_c') ?? p.exact_air_temp_c,
          exact_lel_vol_pct: val('lel_vol_pct') ?? p.exact_lel_vol_pct,
          exact_hvn_mj_sm3: val('hvn_mj_sm3') ?? p.exact_hvn_mj_sm3,
          exact_specific_heat_ratio: val('specific_heat_ratio') ?? p.exact_specific_heat_ratio,
          exact_tip_pressure_kpa_abs: val('tip_pressure_kpa_abs') ?? p.exact_tip_pressure_kpa_abs,
          exact_wind_speed_kmh: val('wind_speed_kmh') ?? p.exact_wind_speed_kmh,
          exact_mach: val('mach') ?? p.exact_mach,
          exact_fraction_radiated: val('fraction_radiated') ?? p.exact_fraction_radiated,
          exact_transmissivity: val('transmissivity') ?? p.exact_transmissivity,
          exact_radiation_cases: cases,
        };
      });
      setTip((p) => ({
        ...p,
        mw_kg_kmol: val('mw_kg_kmol') ?? p.mw_kg_kmol,
        exact_flow_sm3_h: val('flow_sm3_h') ?? p.exact_flow_sm3_h,
        exact_flowing_temp_c: val('flowing_temp_c') ?? p.exact_flowing_temp_c,
        exact_air_temp_c: val('air_temp_c') ?? p.exact_air_temp_c,
        exact_lel_vol_pct: val('lel_vol_pct') ?? p.exact_lel_vol_pct,
        exact_wind_speed_kmh: val('wind_speed_kmh') ?? p.exact_wind_speed_kmh,
        exact_mach: val('mach') ?? p.exact_mach,
        exact_tip_pressure_kpa_abs: val('tip_pressure_kpa_abs') ?? p.exact_tip_pressure_kpa_abs,
        exact_specific_heat_ratio: val('specific_heat_ratio') ?? p.exact_specific_heat_ratio,
      }));
      setDispersion((p) => {
        const atmKpa = val('atmospheric_pressure_kpa');
        return {
          ...p,
          exact_atmospheric_pressure_mbar: atmKpa !== null ? atmKpa * 10 : p.exact_atmospheric_pressure_mbar,
          exact_ambient_temperature_c: val('air_temp_c') ?? p.exact_ambient_temperature_c,
          exact_stack_temperature_c: val('flowing_temp_c') ?? p.exact_stack_temperature_c,
          molecular_weight_kg_kmol: val('mw_kg_kmol') ?? p.molecular_weight_kg_kmol,
          exact_wind_speed_m_s: val('wind_speed_m_s') ?? p.exact_wind_speed_m_s,
          exact_stack_height_m: val('flare_height_m') ?? p.exact_stack_height_m,
        };
      });
      message.success('已应用自动取值，可手工覆盖');
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '自动取值失败');
    } finally {
      setAutoFilling(false);
    }
  };

  const handleCalculate = async () => {
    setError(null);
    if (!effectiveProjectId) {
      setError('请先在顶栏选择项目');
      clearResult();
      return;
    }
    setCalculating(true);
    try {
      let ctx: CalcContext;
      if (tab === 'header') {
        const req: HeaderSizingRequest = { project_id: effectiveProjectId, ...header };
        const res = await flareApi.headerSizing(req);
        ctx = { kind: 'header', request: req, response: res };
      } else if (tab === 'kod') {
        const req: KodSizingRequest = { project_id: effectiveProjectId, ...kod };
        const res = await flareApi.kodSizing(req);
        ctx = { kind: 'kod', request: req, response: res };
      } else if (tab === 'stack') {
        const req: StackDesignRequest = { project_id: effectiveProjectId, ...stack };
        const res = await flareApi.stackDesign(req);
        ctx = { kind: 'stack', request: req, response: res, calcType: stackCalcType };
      } else if (tab === 'tip') {
        const req: FlareTipRequest = { project_id: effectiveProjectId, ...tip };
        const res = await flareApi.flareTip(req);
        ctx = { kind: 'tip', request: req, response: res };
      } else if (tab === 'dispersion') {
        const req: FlareDispersionRequest = { project_id: effectiveProjectId, ...dispersion };
        const res = await flareApi.dispersion(req);
        ctx = { kind: 'dispersion', request: req, response: res };
      } else {
        const req: FlareNoiseRequest = { project_id: effectiveProjectId, ...noise };
        const res = await flareApi.noise(req);
        ctx = { kind: 'noise', request: req, response: res };
      }
      setResult(ctx);
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '计算失败');
      clearResult();
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async () => {
    if (savedInfo) return savedInfo;
    if (!result) return null;
    if (!effectiveProjectId || !effectiveWorkspaceId) {
      setError('请先选择项目和工作区，再保存计算结果');
      return null;
    }
    const tag = tagNumber.trim();
    if (!tag) {
      setError('请填写位号（同一项目内唯一）');
      return null;
    }
    if (tagError) {
      setError(tagError);
      return null;
    }
    setSaving(true);
    setError(null);
    try {
      const saved = await flareApi.saveResult(
        buildSaveRequest(result, {
          projectId: effectiveProjectId,
          workspaceId: effectiveWorkspaceId,
          tagNumber: tag,
        }),
      );
      const info = {
        id: saved.id,
        recordHash: saved.record_hash ?? '',
        tag: saved.tag_number,
        status: 'DRAFT' as const,
      };
      setSavedInfo(info);
      message.success('计算结果已保存');
      return info;
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '保存失败');
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!result) return;
    if (savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval('FlareSystemResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '提交校审失败');
    } finally {
      setSubmitting(false);
    }
  };

  const num = (
    label: string, testid: string, value: number | null, onChange: (v: number) => void,
    sourceKey?: string, step = 1, min = 0,
  ) => (
    <Form.Item label={<span>{label}<SourceTag fieldKey={sourceKey ?? ''} autoFill={autoFill} /></span>} required>
      <InputNumber
        data-testid={testid}
        value={value ?? null}
        min={min}
        step={step}
        style={{ width: '100%' }}
        onChange={(v) => onChange(v ?? 0)}
      />
    </Form.Item>
  );

  const renderInputs = () => {
    if (tab === 'header') {
      return (
        <Form layout="vertical">
          <Form.Item label="标准 / 规范">
            <Select
              data-testid="flare-header-profile"
              value={header.standard_profile_code}
              options={PROFILE_OPTIONS}
              onChange={(v) => setHeader((p) => ({ ...p, standard_profile_code: v }))}
            />
          </Form.Item>
          {num('总管内径（mm）', 'flare-header-inner-diameter', header.exact_pipe_inner_diameter_mm, (v) => setHeader((p) => ({ ...p, exact_pipe_inner_diameter_mm: v })), 'pipe_inner_diameter_mm', 10, 1)}
          {num('管道粗糙度（mm）', 'flare-header-roughness', header.exact_pipe_roughness_mm, (v) => setHeader((p) => ({ ...p, exact_pipe_roughness_mm: v })), 'pipe_roughness_mm', 0.01, 0.001)}
          {num('总管长度（m）', 'flare-header-length', header.exact_pipe_length_m, (v) => setHeader((p) => ({ ...p, exact_pipe_length_m: v })), 'pipe_length_m', 10, 1)}
          {num('标况气量（Sm³/d）', 'flare-header-std-flow', header.exact_std_gas_flow_sm3_d, (v) => setHeader((p) => ({ ...p, exact_std_gas_flow_sm3_d: v })), 'std_gas_flow_sm3_d', 1000, 0)}
          {num('入口压力（kPa abs）', 'flare-header-pressure', header.exact_pressure_kpa_abs, (v) => setHeader((p) => ({ ...p, exact_pressure_kpa_abs: v })), 'pressure_kpa_abs', 1, 1)}
          {num('分子量（kg/kmol）', 'flare-header-mw', header.mw_kg_kmol, (v) => setHeader((p) => ({ ...p, mw_kg_kmol: v })), 'mw_kg_kmol', 0.1, 1)}
          {num('气体温度（°C）', 'flare-header-temperature', header.exact_gas_temperature_c, (v) => setHeader((p) => ({ ...p, exact_gas_temperature_c: v })), 'flowing_temp_c', 1, -100)}
          {num('气体粘度（cP）', 'flare-header-viscosity', header.exact_gas_viscosity_cp, (v) => setHeader((p) => ({ ...p, exact_gas_viscosity_cp: v })), 'vapor_viscosity_cp', 0.001, 0.0001)}
          {num('比热比 k', 'flare-header-k', header.exact_specific_heat_ratio, (v) => setHeader((p) => ({ ...p, exact_specific_heat_ratio: v })), 'specific_heat_ratio', 0.05, 1.01)}
          <Form.Item label="背压叠加方式">
            <Select
              value={header.exact_pressure_mode}
              options={[
                { value: 'subtract_from_inlet', label: '从入口绝压逐段扣除背压' },
                { value: 'add_to_outlet', label: '由出口绝压逐段累加' },
              ]}
              onChange={(v) => setHeader((p) => ({ ...p, exact_pressure_mode: v }))}
            />
          </Form.Item>
        </Form>
      );
    }
    if (tab === 'kod') {
      return (
        <Form layout="vertical">
          <Form.Item label="标准 / 规范">
            <Select
              data-testid="flare-kod-profile"
              value={kod.standard_profile_code}
              options={PROFILE_OPTIONS}
              onChange={(v) => setKod((p) => ({ ...p, standard_profile_code: v }))}
            />
          </Form.Item>
          {num('液相质量流量（kg/h）', 'flare-kod-liquid-flow', kod.exact_liquid_mass_flow_kgh, (v) => setKod((p) => ({ ...p, exact_liquid_mass_flow_kgh: v })), 'liquid_mass_flow_kgh', 100, 0)}
          {num('气相质量流量（kg/h）', 'flare-kod-vapor-flow', kod.exact_vapor_mass_flow_kgh, (v) => setKod((p) => ({ ...p, exact_vapor_mass_flow_kgh: v })), 'vapor_mass_flow_kgh', 100, 0)}
          {num('液相密度（kg/m³）', 'flare-kod-liquid-density', kod.liquid_density_kg_m3, (v) => setKod((p) => ({ ...p, liquid_density_kg_m3: v })), 'liquid_density_kg_m3', 10, 1)}
          {num('气相密度（kg/m³）', 'flare-kod-vapor-density', kod.vapor_density_kg_m3, (v) => setKod((p) => ({ ...p, vapor_density_kg_m3: v })), 'vapor_density_kg_m3', 0.1, 0.001)}
          {num('气相粘度（cP）', 'flare-kod-viscosity', kod.exact_vapor_viscosity_cp, (v) => setKod((p) => ({ ...p, exact_vapor_viscosity_cp: v })), 'vapor_viscosity_cp', 0.001, 0.0001)}
          {num('液滴直径（micron）', 'flare-kod-droplet', kod.exact_droplet_diameter_micron, (v) => setKod((p) => ({ ...p, exact_droplet_diameter_micron: v })), 'droplet_diameter_micron', 10, 1)}
          {num('KOD 直径（m）', 'flare-kod-diameter', kod.exact_vessel_diameter_m, (v) => setKod((p) => ({ ...p, exact_vessel_diameter_m: v })), 'vessel_diameter_m', 0.1, 0.1)}
          {num('KOD 长度（m）', 'flare-kod-length', kod.exact_vessel_length_m, (v) => setKod((p) => ({ ...p, exact_vessel_length_m: v })), 'vessel_length_m', 0.1, 0.1)}
          {num('气相通过次数', 'flare-kod-passes', kod.exact_vapor_passes, (v) => setKod((p) => ({ ...p, exact_vapor_passes: v })), undefined, 1, 1)}
          {num('污油体积（m³）', 'flare-kod-slops', kod.exact_slops_volume_m3, (v) => setKod((p) => ({ ...p, exact_slops_volume_m3: v })), 'slops_volume_m3', 0.1, 0)}
          {num('液体停留时间（min）', 'flare-kod-holdup', kod.exact_liquid_holdup_min, (v) => setKod((p) => ({ ...p, exact_liquid_holdup_min: v })), 'liquid_holdup_min', 1, 1)}
          {num('液滴拖曳系数', 'flare-kod-drag', kod.exact_drag_coefficient, (v) => setKod((p) => ({ ...p, exact_drag_coefficient: v })), 'drag_coefficient', 0.1, 0.1)}
          {num('重力加速度（m/s²）', 'flare-kod-gravity', kod.exact_gravity_m_s2, (v) => setKod((p) => ({ ...p, exact_gravity_m_s2: v })), undefined, 0.01, 0.01)}
          {num('总管压力（Pa）', 'flare-kod-header-pressure', kod.header_pressure_pa, (v) => setKod((p) => ({ ...p, header_pressure_pa: v })), undefined, 1000, 0)}
          {num('密封罐压力（Pa）', 'flare-kod-seal-pot-pressure', kod.seal_pot_pressure_pa, (v) => setKod((p) => ({ ...p, seal_pot_pressure_pa: v })), undefined, 1000, 0)}
          {num('水密度（kg/m³）', 'flare-kod-water-density', kod.water_density_kg_m3, (v) => setKod((p) => ({ ...p, water_density_kg_m3: v })), undefined, 10, 1)}
          {num('水封安全系数', 'flare-kod-safety-factor', kod.safety_factor, (v) => setKod((p) => ({ ...p, safety_factor: v })), undefined, 0.1, 1)}
          {num('浪涌压力（Pa）', 'flare-kod-surge-pressure', kod.surge_pressure_pa, (v) => setKod((p) => ({ ...p, surge_pressure_pa: v })), undefined, 1000, 0)}
        </Form>
      );
    }
    if (tab === 'stack') {
      const setCase = (idx: number, patch: Partial<RadiationCaseForm>) => {
        setStack((p) => ({
          ...p,
          exact_radiation_cases: p.exact_radiation_cases.map((c, i) => (i === idx ? { ...c, ...patch } : c)),
        }));
      };
      return (
        <Form layout="vertical">
          <Form.Item label="标准 / 规范">
            <Select
              data-testid="flare-stack-profile"
              value={stack.standard_profile_code}
              options={PROFILE_OPTIONS}
              onChange={(v) => setStack((p) => ({ ...p, standard_profile_code: v }))}
            />
          </Form.Item>
          {num('泄放气量（Sm³/h）', 'flare-stack-flow', stack.exact_flow_sm3_h, (v) => setStack((p) => ({ ...p, exact_flow_sm3_h: v })), 'flow_sm3_h', 1000, 0)}
          {num('分子量（kg/kmol）', 'flare-stack-mw', stack.exact_mw_kg_kmol, (v) => setStack((p) => ({ ...p, exact_mw_kg_kmol: v })), 'mw_kg_kmol', 0.1, 1)}
          {num('流动温度（°C）', 'flare-stack-flowing-temp', stack.exact_flowing_temp_c, (v) => setStack((p) => ({ ...p, exact_flowing_temp_c: v })), 'flowing_temp_c', 1, -100)}
          {num('环境空气温度（°C）', 'flare-stack-air-temp', stack.exact_air_temp_c, (v) => setStack((p) => ({ ...p, exact_air_temp_c: v })), 'air_temp_c', 1, -100)}
          {num('爆炸下限 LEL（%v/v）', 'flare-stack-lel', stack.exact_lel_vol_pct, (v) => setStack((p) => ({ ...p, exact_lel_vol_pct: v })), 'lel_vol_pct', 0.1, 0.01)}
          {num('净热值 HVn（MJ/Sm³）', 'flare-stack-hvn', stack.exact_hvn_mj_sm3, (v) => setStack((p) => ({ ...p, exact_hvn_mj_sm3: v })), 'hvn_mj_sm3', 0.1, 0.01)}
          {num('比热比 k', 'flare-stack-k', stack.exact_specific_heat_ratio, (v) => setStack((p) => ({ ...p, exact_specific_heat_ratio: v })), 'specific_heat_ratio', 0.05, 1.01)}
          {num('火炬头压力（kPa abs）', 'flare-stack-tip-pressure', stack.exact_tip_pressure_kpa_abs, (v) => setStack((p) => ({ ...p, exact_tip_pressure_kpa_abs: v })), 'tip_pressure_kpa_abs', 1, 1)}
          {num('设计风速（km/h）', 'flare-stack-wind', stack.exact_wind_speed_kmh, (v) => setStack((p) => ({ ...p, exact_wind_speed_kmh: v })), 'wind_speed_kmh', 1, 0)}
          {num('火炬头马赫数', 'flare-stack-mach', stack.exact_mach, (v) => setStack((p) => ({ ...p, exact_mach: v })), 'mach', 0.05, 0.01)}
          {num('辐射分率 F', 'flare-stack-f', stack.exact_fraction_radiated, (v) => setStack((p) => ({ ...p, exact_fraction_radiated: v })), 'fraction_radiated', 0.05, 0.01)}
          {num('大气透射率 τ', 'flare-stack-transmissivity', stack.exact_transmissivity, (v) => setStack((p) => ({ ...p, exact_transmissivity: v })), 'transmissivity', 0.05, 0.01)}
          <Typography.Text strong>辐射工况（允许辐射 kW/m² / 太阳辐射 kW/m² / 水平距离 m，留空取火焰中心 xc）</Typography.Text>
          {stack.exact_radiation_cases.map((c, idx) => (
            <Card key={c.name} size="small" style={{ marginTop: 8 }}>
              <Typography.Text>{c.name}</Typography.Text>
              <InputNumber
                style={{ width: '31%', margin: '6px 1%' }}
                min={0.01}
                value={c.max_allowable_radiation_kw_m2}
                onChange={(v) => setCase(idx, { max_allowable_radiation_kw_m2: v ?? 0 })}
              />
              <InputNumber
                style={{ width: '31%', margin: '6px 1%' }}
                min={0}
                value={c.solar_radiation_kw_m2}
                onChange={(v) => setCase(idx, { solar_radiation_kw_m2: v ?? 0 })}
              />
              <InputNumber
                style={{ width: '31%', margin: '6px 1%' }}
                min={0}
                value={c.horizontal_distance_m}
                onChange={(v) => setCase(idx, { horizontal_distance_m: v })}
              />
            </Card>
          ))}
          <Form.Item label="保存计算类型" style={{ marginTop: 12 }}>
            <Select
              data-testid="flare-stack-calc-type"
              value={stackCalcType}
              options={[
                { value: 'RADIATION', label: 'RADIATION（热辐射）' },
                { value: 'STACK_HEIGHT', label: 'STACK_HEIGHT（火炬高度）' },
              ]}
              onChange={(v) => setStackCalcType(v)}
            />
          </Form.Item>
        </Form>
      );
    }
    if (tab === 'dispersion') {
      return (
        <Form layout="vertical">
          <Form.Item label="标准 / 规范">
            <Select
              data-testid="flare-dispersion-profile"
              value={dispersion.standard_profile_code}
              options={PROFILE_OPTIONS}
              onChange={(v) => setDispersion((p) => ({ ...p, standard_profile_code: v }))}
            />
          </Form.Item>
          {num('大气压（mbar）', 'flare-dispersion-pressure', dispersion.exact_atmospheric_pressure_mbar, (v) => setDispersion((p) => ({ ...p, exact_atmospheric_pressure_mbar: v })), undefined, 1, 1)}
          {num('环境温度（°C）', 'flare-dispersion-ambient-temp', dispersion.exact_ambient_temperature_c, (v) => setDispersion((p) => ({ ...p, exact_ambient_temperature_c: v })), 'air_temp_c', 1, -100)}
          {num('烟气温度（°C）', 'flare-dispersion-stack-temp', dispersion.exact_stack_temperature_c, (v) => setDispersion((p) => ({ ...p, exact_stack_temperature_c: v })), 'flowing_temp_c', 1, -100)}
          {num('分子量（kg/kmol）', 'flare-dispersion-mw', dispersion.molecular_weight_kg_kmol, (v) => setDispersion((p) => ({ ...p, molecular_weight_kg_kmol: v })), 'mw_kg_kmol', 0.1, 1)}
          {num('排放速率（kg/s）', 'flare-dispersion-emission', dispersion.exact_emission_rate_kg_s, (v) => setDispersion((p) => ({ ...p, exact_emission_rate_kg_s: v })), undefined, 0.1, 0.001)}
          {num('烟囱直径（m）', 'flare-dispersion-diameter', dispersion.exact_stack_diameter_m, (v) => setDispersion((p) => ({ ...p, exact_stack_diameter_m: v })), undefined, 0.01, 0.001)}
          {num('风速（m/s）', 'flare-dispersion-wind', dispersion.exact_wind_speed_m_s, (v) => setDispersion((p) => ({ ...p, exact_wind_speed_m_s: v })), 'wind_speed_m_s', 0.1, 0.1)}
          {num('烟囱高度（m）', 'flare-dispersion-height', dispersion.exact_stack_height_m, (v) => setDispersion((p) => ({ ...p, exact_stack_height_m: v })), 'flare_height_m', 0.1, 0)}
          <Form.Item label="大气稳定度">
            <Select
              data-testid="flare-dispersion-stability"
              value={dispersion.exact_stability_class}
              options={['A', 'B', 'C', 'D', 'E', 'F'].map((v) => ({ value: v, label: v }))}
              onChange={(v) => setDispersion((p) => ({ ...p, exact_stability_class: v }))}
            />
          </Form.Item>
          {num('下风向距离（m）', 'flare-dispersion-downwind', dispersion.exact_downwind_distance_m, (v) => setDispersion((p) => ({ ...p, exact_downwind_distance_m: v })), undefined, 1, 0.1)}
          {num('横风向距离（m）', 'flare-dispersion-crosswind', dispersion.exact_crosswind_distance_m, (v) => setDispersion((p) => ({ ...p, exact_crosswind_distance_m: v })), undefined, 1, -10000)}
          {num('垂直距离（m）', 'flare-dispersion-vertical', dispersion.exact_vertical_distance_m, (v) => setDispersion((p) => ({ ...p, exact_vertical_distance_m: v })), undefined, 1, -10000)}
        </Form>
      );
    }
    if (tab === 'noise') {
      return (
        <Form layout="vertical">
          <Form.Item label="标准 / 规范">
            <Select
              data-testid="flare-noise-profile"
              value={noise.standard_profile_code}
              options={PROFILE_OPTIONS}
              onChange={(v) => setNoise((p) => ({ ...p, standard_profile_code: v }))}
            />
          </Form.Item>
          {num('火炬高度（ft）', 'flare-noise-height', noise.exact_flare_height_ft, (v) => setNoise((p) => ({ ...p, exact_flare_height_ft: v })), undefined, 10, 0)}
          {num('接收点距离（ft）', 'flare-noise-receiver', noise.exact_receiver_distance_ft, (v) => setNoise((p) => ({ ...p, exact_receiver_distance_ft: v })), undefined, 10, 0)}
          <Form.Item label="标况流量（MMscfd，可选）">
            <InputNumber
              data-testid="flare-noise-flow-mmscfd"
              value={noise.exact_flare_gas_flow_mmscfd}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setNoise((p) => ({ ...p, exact_flare_gas_flow_mmscfd: v }))}
            />
          </Form.Item>
          <Form.Item label="低位热值（Btu/scf，可选）">
            <InputNumber
              data-testid="flare-noise-lhv-scf"
              value={noise.exact_lhv_btu_scf}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setNoise((p) => ({ ...p, exact_lhv_btu_scf: v }))}
            />
          </Form.Item>
          {num('质量流量（lbm/h）', 'flare-noise-mass-flow', noise.exact_flare_gas_mass_lbm_h, (v) => setNoise((p) => ({ ...p, exact_flare_gas_mass_lbm_h: v })), undefined, 100, 0)}
          {num('低位热值（Btu/lbm）', 'flare-noise-lhv-lbm', noise.exact_lhv_btu_lbm, (v) => setNoise((p) => ({ ...p, exact_lhv_btu_lbm: v })), undefined, 100, 0)}
          {num('热声效率', 'flare-noise-efficiency', noise.exact_thermoacoustic_efficiency, (v) => setNoise((p) => ({ ...p, exact_thermoacoustic_efficiency: v })), undefined, 1e-7, 0.000001)}
          {num('低频衰减（dB/oct）', 'flare-noise-low-falloff', noise.exact_low_freq_falloff_db_oct, (v) => setNoise((p) => ({ ...p, exact_low_freq_falloff_db_oct: v })), undefined, 0.1, 0)}
          {num('高频衰减（dB/oct）', 'flare-noise-high-falloff', noise.exact_high_freq_falloff_db_oct, (v) => setNoise((p) => ({ ...p, exact_high_freq_falloff_db_oct: v })), undefined, 0.1, 0)}
        </Form>
      );
    }
    return (
      <Form layout="vertical">
        <Form.Item label="标准 / 规范">
          <Select
            data-testid="flare-tip-profile"
            value={tip.standard_profile_code}
            options={PROFILE_OPTIONS}
            onChange={(v) => setTip((p) => ({ ...p, standard_profile_code: v }))}
          />
        </Form.Item>
        {num('泄放气量（Sm³/h）', 'flare-tip-flow', tip.exact_flow_sm3_h, (v) => setTip((p) => ({ ...p, exact_flow_sm3_h: v })), 'flow_sm3_h', 1000, 0)}
        {num('分子量（kg/kmol）', 'flare-tip-mw', tip.mw_kg_kmol, (v) => setTip((p) => ({ ...p, mw_kg_kmol: v })), 'mw_kg_kmol', 0.1, 1)}
        {num('流动温度（°C）', 'flare-tip-flowing-temp', tip.exact_flowing_temp_c, (v) => setTip((p) => ({ ...p, exact_flowing_temp_c: v })), 'flowing_temp_c', 1, -100)}
        {num('环境空气温度（°C）', 'flare-tip-air-temp', tip.exact_air_temp_c, (v) => setTip((p) => ({ ...p, exact_air_temp_c: v })), 'air_temp_c', 1, -100)}
        {num('爆炸下限 LEL（%v/v）', 'flare-tip-lel', tip.exact_lel_vol_pct, (v) => setTip((p) => ({ ...p, exact_lel_vol_pct: v })), 'lel_vol_pct', 0.1, 0.01)}
        {num('设计风速（km/h）', 'flare-tip-wind', tip.exact_wind_speed_kmh, (v) => setTip((p) => ({ ...p, exact_wind_speed_kmh: v })), 'wind_speed_kmh', 1, 0)}
        {num('火炬头马赫数', 'flare-tip-mach', tip.exact_mach, (v) => setTip((p) => ({ ...p, exact_mach: v })), 'mach', 0.05, 0.01)}
        {num('火炬头压力（kPa abs）', 'flare-tip-pressure', tip.exact_tip_pressure_kpa_abs, (v) => setTip((p) => ({ ...p, exact_tip_pressure_kpa_abs: v })), 'tip_pressure_kpa_abs', 1, 1)}
        {num('比热比 k', 'flare-tip-k', tip.exact_specific_heat_ratio, (v) => setTip((p) => ({ ...p, exact_specific_heat_ratio: v })), 'specific_heat_ratio', 0.05, 1.01)}
      </Form>
    );
  };

  const renderResult = () => {
    if (!result || result.kind !== tab) return null;
    if (result.kind === 'header') {
      const r = result.response;
      return (
        <>
          <Row gutter={16}>
            <Col span={8}><Statistic title="总管直径（m）" value={r.diameter_m} precision={4} /></Col>
            <Col span={8}><Statistic title="截面积（m²）" value={r.area_m2} precision={5} /></Col>
            <Col span={8}><Statistic title="实际 Mach 数" value={r.actual_mach} precision={4} /></Col>
            <Col span={8}><Statistic title="气体密度（kg/m³）" value={r.gas_density_kg_m3} precision={4} /></Col>
            <Col span={8}><Statistic title="气流速度（m/s）" value={r.velocity_m_s} precision={3} /></Col>
            <Col span={8}><Statistic title="等温声速（m/s）" value={r.sound_speed_m_s} precision={3} /></Col>
          </Row>
          <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
          <ExactResult exact={r.exact} />
        </>
      );
    }
    if (result.kind === 'kod') {
      const r = result.response;
      return (
        <>
          <Row gutter={16}>
            <Col span={8}><Statistic title="KOD 直径（m）" value={r.kod.diameter_m} precision={4} /></Col>
            <Col span={8}><Statistic title="KOD 面积（m²）" value={r.kod.area_m2} precision={4} /></Col>
            <Col span={8}><Statistic title="液滴沉降速度（m/s）" value={r.kod.u_perm_m_s} precision={4} /></Col>
            <Col span={8}><Statistic title="实际气速（m/s）" value={r.kod.u_actual_m_s} precision={4} /></Col>
            <Col span={8}><Statistic title="水封高度（m）" value={r.water_seal.h_design_m} precision={4} /></Col>
            <Col span={8}><Statistic title="有效压差（Pa）" value={r.water_seal.delta_pressure_pa} precision={2} /></Col>
          </Row>
          <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
          <ExactResult exact={r.exact} />
        </>
      );
    }
    if (result.kind === 'stack') {
      const r = result.response;
      return (
        <>
          <Row gutter={16}>
            <Col span={8}><Statistic title="所需火炬高度（m）" value={r.stack_height.h_stack_m} precision={3} /></Col>
            <Col span={8}><Statistic title="地面辐射（kW/m²）" value={r.radiation.q_at_receptor_kw_m2} precision={4} /></Col>
            <Col span={8}><Statistic title="辐射限值（kW/m²）" value={r.radiation.bedd_limit_kw_m2} precision={3} /></Col>
            <Col span={8}><Statistic title="合规" value={r.radiation.bedd_compliant ? '是' : '否'} /></Col>
          </Row>
          <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
          <ExactResult exact={r.exact} />
        </>
      );
    }
    if (result.kind === 'dispersion') {
      const r = result.response;
      const exact = r.exact as Record<string, number> | null | undefined;
      return (
        <>
          <Row gutter={16}>
            <Col span={8}><Statistic title="中心线浓度（mol/m³）" value={r.centerline_conc_mol_m3 ?? undefined} precision={6} /></Col>
            <Col span={8}><Statistic title="σy（m）" value={r.sigma_y_m ?? exact?.sigma_y_m} precision={4} /></Col>
            <Col span={8}><Statistic title="σz（m）" value={r.sigma_z_m ?? exact?.sigma_z_m} precision={4} /></Col>
            {result.response.exact && (
              <>
                <Col span={8}><Statistic title="中心线浓度（g/m³）" value={exact?.concentration_g_m3} precision={4} /></Col>
                <Col span={8}><Statistic title="烟羽抬升（m）" value={exact?.plume_rise_m} precision={4} /></Col>
                <Col span={8}><Statistic title="有效高度（m）" value={exact?.effective_height_m} precision={4} /></Col>
                <Col span={8}><Statistic title="最大地面浓度（g/m³）" value={exact?.max_concentration_g_m3} precision={6} /></Col>
              </>
            )}
          </Row>
          <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
          <ExactResult exact={r.exact} />
        </>
      );
    }
    if (result.kind === 'noise') {
      const r = result.response;
      return (
        <>
          <Row gutter={16}>
            <Col span={8}><Statistic title="声压级 dB(A)" value={r.sound_pressure_level_dbA} precision={4} /></Col>
            <Col span={8}><Statistic title="Leq,24h dB(A)" value={r.leq_24h_dbA ?? undefined} precision={4} /></Col>
            <Col span={8}><Statistic title="火焰功率（kW）" value={r.flame_power_kw_used ?? undefined} precision={2} /></Col>
          </Row>
          <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
          <ExactResult exact={r.exact} />
        </>
      );
    }
    const r = result.response;
    return (
      <>
        <Row gutter={16}>
          <Col span={8}><Statistic title="火炬头直径（m）" value={r.tip_diameter_m} precision={4} /></Col>
          <Col span={8}><Statistic title="出口速度（m/s）" value={r.tip_velocity_m_s} precision={3} /></Col>
          <Col span={8}><Statistic title="实际 Mach 数" value={r.actual_mach} precision={4} /></Col>
          <Col span={8}><Statistic title="等温声速（m/s）" value={r.sound_speed_m_s} precision={3} /></Col>
          <Col span={8}><Statistic title="气体密度（kg/m³）" value={r.gas_density_kg_m3} precision={4} /></Col>
          <Col span={8}><Statistic title="质量流速（kg/(s·m²)）" value={r.mass_flux_kgs_m2} precision={3} /></Col>
        </Row>
        <div style={{ paddingTop: 12 }}><Tag>{r.formula_ref}</Tag></div>
        <ExactResult exact={r.exact} />
      </>
    );
  };

  const autoFields = autoFill?.fields ? Object.entries(autoFill.fields) : [];
  const canPersist = result !== null;

  return (
    <div data-testid="flare-page">
      <PageHeader
        title="FLARE 火炬系统计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="flare-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="flare-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!canPersist || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="flare-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={!canPersist || savedInfo?.status === 'IN_APPROVAL' || saving}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="flare-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card size="small" title="输入条件">
            <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）">
              <Input
                data-testid="flare-tag"
                value={tagNumber}
                onChange={(e) => setTagNumber(e.target.value)}
                placeholder={DEFAULT_TAG}
              />
            </Form.Item>
            <Form.Item label="来源物流 ID（自动取值可选）" style={{ marginBottom: 8 }}>
              <Input
                data-testid="flare-stream-id"
                value={streamId}
                onChange={(e) => setStreamId(e.target.value)}
                placeholder="物流 UUID（留空则仅从 BEDD 取值）"
              />
            </Form.Item>
            <Button
              data-testid="flare-auto-fill"
              onClick={() => void handleAutoFill()}
              loading={autoFilling}
              block
              style={{ marginBottom: 8 }}
            >
              从 BEDD / 物流自动取值
            </Button>
            {autoFill && (
              <div style={{ marginBottom: 8 }}>
                {autoFields.length > 0 && (
                  <Typography.Paragraph style={{ fontSize: 12, marginBottom: 4 }}>
                    {autoFields.map(([key, f]) => (
                      <Tag key={key} color="blue" style={{ marginBottom: 4 }}>
                        {f.label}={String(f.value)}
                        {f.unit ? ` ${f.unit}` : ''} · {f.source}
                      </Tag>
                    ))}
                  </Typography.Paragraph>
                )}
                {(autoFill.warnings ?? []).length > 0 && (
                  <Alert
                    type="warning"
                    showIcon
                    data-testid="flare-auto-fill-warnings"
                    message="自动取值告警"
                    description={(autoFill.warnings ?? []).join('；')}
                  />
                )}
              </div>
            )}
            <Tabs
              activeKey={tab}
              onChange={handleTabChange}
              items={[
                { key: 'header', label: '总管尺寸' },
                { key: 'kod', label: 'KOD + 水封' },
                { key: 'stack', label: '火炬高度 / 热辐射' },
                { key: 'tip', label: '火炬头（Tip）' },
                { key: 'dispersion', label: '扩散' },
                { key: 'noise', label: '噪声' },
              ]}
            />
            <div style={{ marginTop: 12 }}>{renderInputs()}</div>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="flare-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="flare-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                {renderResult()}
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="flare-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  选择计算类型、填写输入条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default FlareComputePage;
