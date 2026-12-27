/**
 * FLARE 火炬系统计算页（总管 / KOD + 水封 / 火炬高度与热辐射 + BEDD / 火炬头）。
 *
 * - 计算只算不落库（200）；「保存」调 POST /flare/results（201）；
 * - 「提交校审」自动保存后调 /records/FlareSystemResult/{id}/submit-approval。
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
import type {
  FlareResultCreateRequest,
  FlareTipRequest,
  FlareTipResponse,
  HeaderSizingRequest,
  HeaderSizingResponse,
  KodSizingRequest,
  KodSizingResponse,
  StackDesignRequest,
  StackDesignResponse,
} from '../../types/flare';

type FlareTab = 'header' | 'kod' | 'stack' | 'tip';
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
  | { kind: 'tip'; request: FlareTipRequest; response: FlareTipResponse };

type HeaderForm = Omit<HeaderSizingRequest, 'project_id'>;
type KodForm = Omit<KodSizingRequest, 'project_id'>;
type StackForm = Omit<StackDesignRequest, 'project_id'>;
type TipForm = Omit<FlareTipRequest, 'project_id'>;

const DEFAULT_TAG = 'FLARE-01';
const PROFILE_OPTIONS = ['API_521', 'GB_50160', 'ISO_23251'].map((v) => ({
  value: v,
  label: v,
}));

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
    standard_profile_code: ctx.request.standard_profile_code,
    sign_status: 'DRAFT',
    input_json: { ...ctx.request },
  };
  switch (ctx.kind) {
    case 'header':
      return {
        ...base,
        calc_type: 'HEADER_SIZING',
        header_diameter_mm: finiteOrNull(ctx.response.diameter_m * 1000),
        header_mach: finiteOrNull(ctx.response.actual_mach),
        output_json: { ...ctx.response },
      };
    case 'kod':
      return {
        ...base,
        calc_type: 'KOD_SIZING',
        kod_diameter_mm: finiteOrNull(ctx.response.kod.diameter_m * 1000),
        water_seal_height_mm: finiteOrNull(ctx.response.water_seal.h_design_m * 1000),
        output_json: { ...ctx.response },
      };
    case 'stack':
      return {
        ...base,
        calc_type: ctx.calcType,
        stack_height_m: finiteOrNull(ctx.response.stack_height.h_stack_m),
        radiation_at_grade_kw_m2: finiteOrNull(
          ctx.response.radiation.q_at_receptor_kw_m2,
        ),
        radiation_limit_kw_m2: finiteOrNull(
          ctx.response.radiation.bedd_limit_kw_m2,
        ),
        pass: ctx.response.radiation.bedd_compliant,
        radiation_check_json: { ...ctx.response.radiation },
        output_json: { ...ctx.response },
      };
    case 'tip':
      return {
        ...base,
        calc_type: 'FLARE_TIP',
        flare_tip_diameter_mm: finiteOrNull(ctx.response.tip_diameter_m * 1000),
        output_json: { ...ctx.response },
      };
  }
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
    relief_mass_flow_kgs: 10,
    avg_temperature_k: 400,
    avg_pressure_pa: 200000,
    mw_kg_kmol: 20,
    specific_heat_ratio: 1.3,
    target_mach: 0.5,
  });
  const [kod, setKod] = useState<KodForm>({
    standard_profile_code: 'API_521',
    vapor_mass_flow_kgs: 5,
    vapor_density_kg_m3: 1.2,
    liquid_density_kg_m3: 800,
    k_sb_m_s: 0.3,
    header_pressure_pa: 200000,
    seal_pot_pressure_pa: 101325,
    water_density_kg_m3: 1000,
    gravity_m_s2: 9.81,
    safety_factor: 1.5,
    surge_pressure_pa: 0,
  });
  const [stack, setStack] = useState<StackForm>({
    standard_profile_code: 'API_521',
    total_heat_release_mw: 50,
    stability_class: 'D',
    h_min_engineering_m: 10,
    wind_speed_m_s: 5,
    q_radiated_mw: 30,
    receptor_distance_m: 100,
    flame_height_m: null,
    tilt_angle_deg: 0,
    bedd_limit_kw_m2: 4.73,
  });
  const [tip, setTip] = useState<TipForm>({
    standard_profile_code: 'API_521',
    header_diameter_m: 0.5,
    mw_kg_kmol: 20,
    tip_temperature_k: 400,
    tip_pressure_pa: 110000,
    specific_heat_ratio: 1.3,
    target_mach: 0.2,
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
      } else {
        const req: FlareTipRequest = { project_id: effectiveProjectId, ...tip };
        const res = await flareApi.flareTip(req);
        ctx = { kind: 'tip', request: req, response: res };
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
          <Form.Item label="泄放质量流量（kg/s）" required>
            <InputNumber
              data-testid="flare-header-mass-flow"
              value={header.relief_mass_flow_kgs}
              min={0}
              step={0.5}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, relief_mass_flow_kgs: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="管内平均温度（K）" required>
            <InputNumber
              data-testid="flare-header-temperature"
              value={header.avg_temperature_k}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, avg_temperature_k: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="管内平均压力（Pa）" required>
            <InputNumber
              data-testid="flare-header-pressure"
              value={header.avg_pressure_pa}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, avg_pressure_pa: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="分子量（kg/kmol）" required>
            <InputNumber
              data-testid="flare-header-mw"
              value={header.mw_kg_kmol}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, mw_kg_kmol: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="比热比 k" required>
            <InputNumber
              data-testid="flare-header-k"
              value={header.specific_heat_ratio}
              min={1.01}
              step={0.05}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, specific_heat_ratio: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="目标 Mach 数" required>
            <InputNumber
              data-testid="flare-header-mach"
              value={header.target_mach}
              min={0.05}
              max={1}
              step={0.05}
              style={{ width: '100%' }}
              onChange={(v) => setHeader((p) => ({ ...p, target_mach: v ?? 0 }))}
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
          <Form.Item label="蒸气质量流量（kg/s）" required>
            <InputNumber
              data-testid="flare-kod-vapor-flow"
              value={kod.vapor_mass_flow_kgs}
              min={0}
              step={0.5}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, vapor_mass_flow_kgs: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="蒸气密度（kg/m³）" required>
            <InputNumber
              data-testid="flare-kod-vapor-density"
              value={kod.vapor_density_kg_m3}
              min={0}
              step={0.1}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, vapor_density_kg_m3: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="液滴密度（kg/m³）" required>
            <InputNumber
              data-testid="flare-kod-liquid-density"
              value={kod.liquid_density_kg_m3}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, liquid_density_kg_m3: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="Souders-Brown 系数 K（m/s）" required>
            <InputNumber
              data-testid="flare-kod-ksb"
              value={kod.k_sb_m_s}
              min={0.01}
              max={2}
              step={0.05}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, k_sb_m_s: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="总管压力（Pa）" required>
            <InputNumber
              data-testid="flare-kod-header-pressure"
              value={kod.header_pressure_pa}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, header_pressure_pa: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="密封罐压力（Pa）" required>
            <InputNumber
              data-testid="flare-kod-seal-pot-pressure"
              value={kod.seal_pot_pressure_pa}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, seal_pot_pressure_pa: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="水密度（kg/m³）" required>
            <InputNumber
              data-testid="flare-kod-water-density"
              value={kod.water_density_kg_m3}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, water_density_kg_m3: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="重力加速度（m/s²）" required>
            <InputNumber
              data-testid="flare-kod-gravity"
              value={kod.gravity_m_s2}
              min={0}
              step={0.01}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, gravity_m_s2: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="安全系数" required>
            <InputNumber
              data-testid="flare-kod-safety-factor"
              value={kod.safety_factor}
              min={1}
              step={0.1}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, safety_factor: v ?? 1 }))}
            />
          </Form.Item>
          <Form.Item label="浪涌压力（Pa）" required>
            <InputNumber
              data-testid="flare-kod-surge-pressure"
              value={kod.surge_pressure_pa}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setKod((p) => ({ ...p, surge_pressure_pa: v ?? 0 }))}
            />
          </Form.Item>
        </Form>
      );
    }
    if (tab === 'stack') {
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
          <Form.Item label="总热释放速率（MW）" required>
            <InputNumber
              data-testid="flare-stack-heat-release"
              value={stack.total_heat_release_mw}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, total_heat_release_mw: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="大气稳定度（Pasquill-Gifford）" required>
            <Select
              data-testid="flare-stack-stability"
              value={stack.stability_class}
              options={['A', 'B', 'C', 'D', 'E', 'F'].map((v) => ({ value: v, label: v }))}
              onChange={(v) => setStack((p) => ({ ...p, stability_class: v }))}
            />
          </Form.Item>
          <Form.Item label="工程最小火炬高度（m）" required>
            <InputNumber
              data-testid="flare-stack-hmin"
              value={stack.h_min_engineering_m}
              min={5}
              max={200}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, h_min_engineering_m: v ?? 10 }))}
            />
          </Form.Item>
          <Form.Item label="风速（m/s）" required>
            <InputNumber
              data-testid="flare-stack-wind"
              value={stack.wind_speed_m_s}
              min={0}
              max={50}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, wind_speed_m_s: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="辐射热释放速率（MW）" required>
            <InputNumber
              data-testid="flare-stack-q-radiated"
              value={stack.q_radiated_mw}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, q_radiated_mw: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="受体距离（m）" required>
            <InputNumber
              data-testid="flare-stack-receptor-distance"
              value={stack.receptor_distance_m}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, receptor_distance_m: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="火焰长度（m，留空按 API 521 估算）">
            <InputNumber
              data-testid="flare-stack-flame-height"
              value={stack.flame_height_m ?? null}
              min={0}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, flame_height_m: v ?? null }))}
            />
          </Form.Item>
          <Form.Item label="火焰倾斜角（°）" required>
            <InputNumber
              data-testid="flare-stack-tilt"
              value={stack.tilt_angle_deg}
              min={0}
              max={90}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, tilt_angle_deg: v ?? 0 }))}
            />
          </Form.Item>
          <Form.Item label="BEDD 辐射限值（kW/m²）" required>
            <InputNumber
              data-testid="flare-stack-bedd-limit"
              value={stack.bedd_limit_kw_m2}
              min={0.1}
              step={0.1}
              style={{ width: '100%' }}
              onChange={(v) => setStack((p) => ({ ...p, bedd_limit_kw_m2: v ?? 4.73 }))}
            />
          </Form.Item>
          <Form.Item label="保存计算类型">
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
        <Form.Item label="总管直径（m）" required>
          <InputNumber
            data-testid="flare-tip-header-diameter"
            value={tip.header_diameter_m}
            min={0}
            step={0.05}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, header_diameter_m: v ?? 0 }))}
          />
        </Form.Item>
        <Form.Item label="分子量（kg/kmol）" required>
          <InputNumber
            data-testid="flare-tip-mw"
            value={tip.mw_kg_kmol}
            min={0}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, mw_kg_kmol: v ?? 0 }))}
          />
        </Form.Item>
        <Form.Item label="尖端温度（K）" required>
          <InputNumber
            data-testid="flare-tip-temperature"
            value={tip.tip_temperature_k}
            min={0}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, tip_temperature_k: v ?? 0 }))}
          />
        </Form.Item>
        <Form.Item label="尖端压力（Pa）" required>
          <InputNumber
            data-testid="flare-tip-pressure"
            value={tip.tip_pressure_pa}
            min={0}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, tip_pressure_pa: v ?? 0 }))}
          />
        </Form.Item>
        <Form.Item label="比热比 k" required>
          <InputNumber
            data-testid="flare-tip-k"
            value={tip.specific_heat_ratio}
            min={1.01}
            step={0.05}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, specific_heat_ratio: v ?? 0 }))}
          />
        </Form.Item>
        <Form.Item label="目标 Mach 数" required>
          <InputNumber
            data-testid="flare-tip-mach"
            value={tip.target_mach}
            min={0.05}
            max={1}
            step={0.05}
            style={{ width: '100%' }}
            onChange={(v) => setTip((p) => ({ ...p, target_mach: v ?? 0 }))}
          />
        </Form.Item>
      </Form>
    );
  };

  const renderResult = () => {
    if (!result || result.kind !== tab) return null;
    if (result.kind === 'header') {
      const r = result.response;
      return (
        <Row gutter={16}>
          <Col span={8}>
            <Statistic title="总管直径（m）" value={r.diameter_m} precision={4} />
          </Col>
          <Col span={8}>
            <Statistic title="截面积（m²）" value={r.area_m2} precision={5} />
          </Col>
          <Col span={8}>
            <Statistic title="实际 Mach 数" value={r.actual_mach} precision={4} />
          </Col>
          <Col span={8}>
            <Statistic title="质量流速（kg/(s·m²)）" value={r.mass_flux_kgs_m2} precision={3} />
          </Col>
          <Col span={8}>
            <Statistic title="气流速度（m/s）" value={r.velocity_m_s} precision={3} />
          </Col>
          <Col span={8}>
            <Statistic title="等温声速（m/s）" value={r.sound_speed_m_s} precision={3} />
          </Col>
          <Col span={8}>
            <Statistic title="气体密度（kg/m³）" value={r.gas_density_kg_m3} precision={4} />
          </Col>
          <Col span={16}>
            <div style={{ paddingTop: 12 }}>
              <Tag>{r.formula_ref}</Tag>
            </div>
          </Col>
        </Row>
      );
    }
    if (result.kind === 'kod') {
      const r = result.response;
      return (
        <>
          <Typography.Title level={5}>KOD（Souders-Brown）</Typography.Title>
          <Row gutter={16}>
            <Col span={8}>
              <Statistic title="KOD 直径（m）" value={r.kod.diameter_m} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="KOD 面积（m²）" value={r.kod.area_m2} precision={5} />
            </Col>
            <Col span={8}>
              <Statistic title="允许速度（m/s）" value={r.kod.u_perm_m_s} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="实际速度（m/s）" value={r.kod.u_actual_m_s} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="极限比" value={r.kod.limit_ratio} precision={4} />
            </Col>
            <Col span={8}>
              <div style={{ paddingTop: 12 }}>
                <Tag>{r.kod.formula_ref}</Tag>
              </div>
            </Col>
          </Row>
          <Typography.Title level={5} style={{ marginTop: 16 }}>
            Water Seal
          </Typography.Title>
          <Row gutter={16}>
            <Col span={8}>
              <Statistic title="最小液封高度（m）" value={r.water_seal.h_seal_m} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="设计液封高度（m）" value={r.water_seal.h_design_m} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="有效压差（Pa）" value={r.water_seal.delta_pressure_pa} precision={1} />
            </Col>
          </Row>
          <Typography.Text type="secondary">{r.formula_ref}</Typography.Text>
        </>
      );
    }
    if (result.kind === 'stack') {
      const r = result.response;
      return (
        <>
          {r.radiation.bedd_compliant ? (
            <Alert
              type="success"
              showIcon
              message="BEDD 辐射合规"
              data-testid="flare-stack-bedd-status"
              style={{ marginBottom: 12 }}
            />
          ) : (
            <Alert
              type="error"
              showIcon
              message="BEDD 辐射超限"
              description={`受体处 ${r.radiation.q_at_receptor_kw_m2.toFixed(3)} kW/m² > 限值 ${r.radiation.bedd_limit_kw_m2} kW/m²`}
              data-testid="flare-stack-bedd-status"
              style={{ marginBottom: 12 }}
            />
          )}
          <Typography.Title level={5}>火炬高度（Stack Height）</Typography.Title>
          <Row gutter={16}>
            <Col span={8}>
              <Statistic title="推荐火炬高度（m）" value={r.stack_height.h_stack_m} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="有效高度（m）" value={r.stack_height.h_effective_m} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="浮升抬升（m）" value={r.stack_height.buoyancy_rise_m} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="扩散因子" value={r.stack_height.dispersion_factor} precision={4} />
            </Col>
            <Col span={16}>
              <div style={{ paddingTop: 12 }}>
                <Tag>{r.stack_height.formula_ref}</Tag>
              </div>
            </Col>
          </Row>
          <Typography.Title level={5} style={{ marginTop: 16 }}>
            热辐射校验（BEDD）
          </Typography.Title>
          <Row gutter={16}>
            <Col span={8}>
              <Statistic title="受体处辐射强度（kW/m²）" value={r.radiation.q_at_receptor_kw_m2} precision={4} />
            </Col>
            <Col span={8}>
              <Statistic title="受体处辐射强度（W/m²）" value={r.radiation.q_at_receptor_w_m2} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="BEDD 限值（kW/m²）" value={r.radiation.bedd_limit_kw_m2} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="火焰中心高度（m）" value={r.radiation.flame_center_height_m} precision={2} />
            </Col>
            <Col span={8}>
              <Statistic title="斜距 R（m）" value={r.radiation.slant_distance_m} precision={2} />
            </Col>
            <Col span={8}>
              <div style={{ paddingTop: 12 }}>
                <Tag>{r.radiation.formula_ref}</Tag>
              </div>
            </Col>
          </Row>
        </>
      );
    }
    const r = result.response;
    return (
      <Row gutter={16}>
        <Col span={8}>
          <Statistic title="火炬头直径（m）" value={r.tip_diameter_m} precision={4} />
        </Col>
        <Col span={8}>
          <Statistic title="尖端流通面积（m²）" value={r.tip_area_m2} precision={5} />
        </Col>
        <Col span={8}>
          <Statistic title="尖端速度（m/s）" value={r.tip_velocity_m_s} precision={3} />
        </Col>
        <Col span={8}>
          <Statistic title="实际 Mach 数" value={r.actual_mach} precision={4} />
        </Col>
        <Col span={8}>
          <Statistic title="等温声速（m/s）" value={r.sound_speed_m_s} precision={3} />
        </Col>
        <Col span={8}>
          <Statistic title="气体密度（kg/m³）" value={r.gas_density_kg_m3} precision={4} />
        </Col>
        <Col span={8}>
          <Statistic title="质量流速（kg/(s·m²)）" value={r.mass_flux_kgs_m2} precision={3} />
        </Col>
        <Col span={16}>
          <div style={{ paddingTop: 12 }}>
            <Tag>{r.formula_ref}</Tag>
          </div>
        </Col>
      </Row>
    );
  };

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
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="flare-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={
                !result ||
                savedInfo?.status === 'IN_APPROVAL' ||
                saving
              }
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
            <Form.Item label="位号（保存结果时必填，同一项目内唯一）">
              <Input
                data-testid="flare-tag"
                value={tagNumber}
                onChange={(e) => setTagNumber(e.target.value)}
                placeholder={DEFAULT_TAG}
              />
            </Form.Item>
            <Tabs
              activeKey={tab}
              onChange={handleTabChange}
              items={[
                { key: 'header', label: '总管尺寸' },
                { key: 'kod', label: 'KOD + 水封' },
                { key: 'stack', label: '火炬高度 / 热辐射（BEDD）' },
                { key: 'tip', label: '火炬头（Tip）' },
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
