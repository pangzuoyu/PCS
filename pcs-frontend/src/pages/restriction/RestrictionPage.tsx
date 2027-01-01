/**
 * 限流装置页（三 Tab）：
 * - 限流装置计算：`POST /restriction/calculate`（201 落库，需选 source stream）
 * - 排污孔板 sizing：`POST /restriction/drain-orifice/size`（200 只算）
 * - HEM：`/restriction/hem/{calculate,results}`
 */
import { useEffect, useState } from 'react';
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
  Table,
  Tabs,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { batchCCalcApi } from '../../api/batchCCalc';
import { restrictionApi } from '../../api/restriction';
import { streamApi, type Stream } from '../../api/stream';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import type {
  DrainOrificeSizeRequest,
  DrainOrificeSizeResponse,
  RestrictionCalculateRequest,
  RestrictionCalculateResponse,
  RestrictionHemCalcResponse,
  RestrictionHemRequest,
  RestrictionHemResultResponse,
} from '../../api/batchCCalcTypes';
import { PsvKeyValueTable, PsvRecordsTable } from '../psv/psvCalcShared';
import {
  coerceNum,
  fmtNum,
  pcsErrorMessage,
  usePsvRecords,
  type SavedInfo,
} from '../psv/psvCalcUtils';

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

// ---------------------------------------------------------------------------
// Tab 1：限流装置计算（既有端点，201 落库）
// ---------------------------------------------------------------------------

interface RestrictionFormState {
  tag_number: string;
  design_stage: 'BASIC' | 'DETAIL';
  standard_profile_code: string;
  device_type: RestrictionCalculateRequest['device_type'];
  fluid_phase: 'LIQUID' | 'GAS';
  D_pipe_m: number;
  d_solved_m: number;
  Re_D: number;
  P1_pa: number;
  dP_pa: number;
  rho1: number;
  stages: number;
  source_stream_id: string;
  fluid: string;
  upstream_T_K: number;
  rho_l_kg_m3: number;
  rho_v_kg_m3: number;
  x_vapor_outlet: number;
}

const DEFAULT_RESTRICTION_FORM: RestrictionFormState = {
  tag_number: 'RES-001',
  design_stage: 'BASIC',
  standard_profile_code: 'ISO-5167',
  device_type: 'ORIFICE',
  fluid_phase: 'LIQUID',
  D_pipe_m: 0.1,
  d_solved_m: 0.05,
  Re_D: 100000,
  P1_pa: 500000,
  dP_pa: 50000,
  rho1: 1000,
  stages: 1,
  source_stream_id: '',
  fluid: 'WATER',
  upstream_T_K: 298.15,
  rho_l_kg_m3: 1000,
  rho_v_kg_m3: 1,
  x_vapor_outlet: 0,
};

const DEVICE_TYPE_OPTIONS = [
  { value: 'ORIFICE', label: 'ORIFICE（孔板）' },
  { value: 'VENTURI', label: 'VENTURI（文丘里）' },
  { value: 'NOZZLE', label: 'NOZZLE（喷嘴）' },
  { value: 'MULTI_STAGE', label: 'MULTI_STAGE（多级降压）' },
];

const DESIGN_STAGE_OPTIONS = [
  { value: 'BASIC', label: 'BASIC（基础设计）' },
  { value: 'DETAIL', label: 'DETAIL（详细设计）' },
];

const FLUID_PHASE_OPTIONS = [
  { value: 'LIQUID', label: 'LIQUID（液体）' },
  { value: 'GAS', label: 'GAS（气体）' },
];

function RestrictionCalcPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;

  const [form, setForm] = useState<RestrictionFormState>(DEFAULT_RESTRICTION_FORM);
  const tagError = useEquipmentCodeTagError(effectiveProjectId, form.tag_number);
  const [streams, setStreams] = useState<Stream[]>([]);
  const [streamsLoading, setStreamsLoading] = useState(false);
  const [streamsError, setStreamsError] = useState<string | null>(null);
  const [result, setResult] = useState<RestrictionCalculateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<RestrictionFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  useEffect(() => {
    setStreams([]);
    setStreamsError(null);
    setResult(null);
    setError(null);
    if (!effectiveProjectId) return;
    let cancelled = false;
    setStreamsLoading(true);
    streamApi
      .list(effectiveProjectId)
      .then((items) => {
        if (!cancelled) setStreams(items);
      })
      .catch((err: unknown) => {
        if (!cancelled) setStreamsError(pcsErrorMessage(err, '物流列表加载失败'));
      })
      .finally(() => {
        if (!cancelled) setStreamsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [effectiveProjectId]);

  const handleCalculate = async () => {
    setError(null);
    if (!effectiveProjectId || !effectiveWorkspaceId) {
      setError('请先选择项目和工作区');
      return;
    }
    if (tagError) {
      setError(tagError);
      return;
    }
    if (!form.source_stream_id) {
      setError('请选择源物流（source stream）');
      return;
    }
    const req: RestrictionCalculateRequest = {
      project_id: effectiveProjectId,
      workspace_id: effectiveWorkspaceId,
      tag_number: form.tag_number.trim() || null,
      design_stage: form.design_stage,
      standard_profile_code: form.standard_profile_code,
      device_type: form.device_type,
      fluid_phase: form.fluid_phase,
      D_pipe_m: form.D_pipe_m,
      d_solved_m: form.d_solved_m,
      Re_D: form.Re_D,
      P1_pa: form.P1_pa,
      dP_pa: form.dP_pa,
      rho1: form.rho1,
      stages: form.stages,
      source_stream_id: form.source_stream_id,
      fluid: form.fluid,
      upstream_T_K: form.upstream_T_K,
      rho_l_kg_m3: form.rho_l_kg_m3,
      rho_v_kg_m3: form.rho_v_kg_m3,
      x_vapor_outlet: form.x_vapor_outlet,
    };
    setCalculating(true);
    try {
      const r = await restrictionApi.calculate(req);
      setResult(r);
      msgApi.success('限流装置计算完成并已落库');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      setResult(null);
    } finally {
      setCalculating(false);
    }
  };

  const rows = result
    ? [
        { key: 'restriction_result_id', label: '结果 ID', value: result.restriction_result_id },
        { key: 'tag_number', label: '位号', value: result.tag_number },
        { key: 'device_type', label: '装置类型', value: result.device_type },
        { key: 'C_discharge', label: '流出系数 C', value: fmtNum(result.C_discharge) },
        { key: 'beta_ratio', label: '直径比 β', value: fmtNum(result.beta_ratio) },
        { key: 'epsilon', label: '膨胀系数 ε', value: fmtNum(result.epsilon) },
        { key: 'delta_P_pa', label: '压差（Pa）', value: fmtNum(result.delta_P_pa) },
        { key: 'P_sat_pa', label: '饱和压力（Pa）', value: fmtNum(result.P_sat_pa) },
        {
          key: 'vapor_fraction_at_outlet',
          label: '出口气相分率',
          value: fmtNum(result.vapor_fraction_at_outlet),
        },
        { key: 'model_used', label: '模型', value: result.model_used },
        { key: 'standard_profile_code', label: '标准', value: result.standard_profile_code },
        { key: 'record_hash', label: '记录哈希', value: result.record_hash },
        { key: 'outlet_stream_id', label: '出口物流 ID', value: result.outlet_stream_id },
      ]
    : [];

  return (
    <div data-testid="restriction-calc-panel">
      {msgCtx}
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 12 }}
        message="限流装置计算会直接落库并生成出口物流，需先选择源物流（source stream）。"
      />
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="restriction-calc-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        {result && (
          <Tag color="green" data-testid="restriction-calc-saved-info">
            已落库：{result.restriction_result_id}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（限流装置计算）" size="small">
            <Form layout="vertical">
              <Form.Item
                validateStatus={tagError ? 'error' : undefined}
                help={tagError ?? undefined}
                label="位号"
                style={{ marginBottom: 8 }}
              >
                <Input
                  data-testid="restriction-calc-tag"
                  value={form.tag_number}
                  onChange={(e) => patch({ tag_number: e.target.value })}
                />
              </Form.Item>
              <Form.Item label="源物流（source stream）" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="restriction-calc-source-stream"
                  value={form.source_stream_id || undefined}
                  loading={streamsLoading}
                  placeholder={streamsError ?? '选择源物流'}
                  status={streamsError ? 'error' : undefined}
                  options={streams.map((s) => ({
                    value: s.stream_id,
                    label: s.stream_name ?? s.stream_id,
                  }))}
                  onChange={(v) => patch({ source_stream_id: v })}
                />
              </Form.Item>
              <Form.Item label="设计阶段" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="restriction-calc-design-stage"
                  value={form.design_stage}
                  options={DESIGN_STAGE_OPTIONS}
                  onChange={(v) =>
                    patch({ design_stage: v as RestrictionFormState['design_stage'] })
                  }
                />
              </Form.Item>
              <Form.Item label="标准 profile" style={{ marginBottom: 8 }}>
                <Input
                  data-testid="restriction-calc-standard"
                  value={form.standard_profile_code}
                  onChange={(e) => patch({ standard_profile_code: e.target.value })}
                />
              </Form.Item>
              <Form.Item label="装置类型" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="restriction-calc-device-type"
                  value={form.device_type}
                  options={DEVICE_TYPE_OPTIONS}
                  onChange={(v) =>
                    patch({ device_type: v as RestrictionFormState['device_type'] })
                  }
                />
              </Form.Item>
              <Form.Item label="流体相态" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="restriction-calc-fluid-phase"
                  value={form.fluid_phase}
                  options={FLUID_PHASE_OPTIONS}
                  onChange={(v) =>
                    patch({ fluid_phase: v as RestrictionFormState['fluid_phase'] })
                  }
                />
              </Form.Item>
              <Form.Item label="管道内径 D（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-d-pipe"
                  value={form.D_pipe_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ D_pipe_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="孔径 d（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-d-solved"
                  value={form.d_solved_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ d_solved_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="雷诺数 Re_D" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-re-d"
                  value={form.Re_D}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ Re_D: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="上游绝压 P1（Pa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-p1"
                  value={form.P1_pa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ P1_pa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="压差 ΔP（Pa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-dp"
                  value={form.dP_pa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ dP_pa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="上游密度 ρ1（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-rho1"
                  value={form.rho1}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ rho1: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="降压级数" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-stages"
                  value={form.stages}
                  min={1}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ stages: v ?? 1 })}
                />
              </Form.Item>
              <Form.Item label="流体名" style={{ marginBottom: 8 }}>
                <Input
                  data-testid="restriction-calc-fluid"
                  value={form.fluid}
                  onChange={(e) => patch({ fluid: e.target.value })}
                />
              </Form.Item>
              <Form.Item label="上游温度（K）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-temp"
                  value={form.upstream_T_K}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ upstream_T_K: v ?? 298.15 })}
                />
              </Form.Item>
              <Form.Item label="液体密度（kg/m³）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-rho-l"
                  value={form.rho_l_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ rho_l_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="蒸汽密度（kg/m³）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-calc-rho-v"
                  value={form.rho_v_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ rho_v_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="出口气相分率" style={{ marginBottom: 4 }}>
                <InputNumber
                  data-testid="restriction-calc-x-vapor"
                  value={form.x_vapor_outlet}
                  min={0}
                  max={1}
                  step={0.05}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ x_vapor_outlet: v ?? 0 })}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="restriction-calc-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="restriction-calc-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="流出系数 C"
                      value={coerceNum(result.C_discharge)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="直径比 β"
                      value={coerceNum(result.beta_ratio)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="压差（Pa）"
                      value={coerceNum(result.delta_P_pa)}
                      precision={1}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag color={result.choked ? 'warning' : 'default'}>
                    {result.choked ? '阻塞流' : '非阻塞流'}
                  </Tag>
                  <Tag color={result.flashing ? 'warning' : 'default'}>
                    {result.flashing ? '闪蒸' : '无闪蒸'}
                  </Tag>
                </div>
                <PsvKeyValueTable rows={rows} testId="restriction-calc-values" />
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  选择源物流并填写条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab 2：排污孔板 sizing（200 只算）
// ---------------------------------------------------------------------------

interface DrainFormState {
  inlet_pressure_kpa: number;
  outlet_pressure_kpa: number;
  temperature_k: number;
  relief_flow_kg_s: number;
  compressibility_z: number;
  molecular_weight_kg_kmol: number;
  pipe_diameter_m: number;
  specific_heat_ratio: number;
  specific_gravity: number;
  discharge_coefficient: number;
  initial_d_m: number;
  tol: number;
  max_iter: number;
  imperial_units: boolean;
  safety_margin_pct: number;
}

const DEFAULT_DRAIN_FORM: DrainFormState = {
  inlet_pressure_kpa: 1000,
  outlet_pressure_kpa: 500,
  temperature_k: 300,
  relief_flow_kg_s: 1,
  compressibility_z: 1,
  molecular_weight_kg_kmol: 28.97,
  pipe_diameter_m: 0.1,
  specific_heat_ratio: 1.4,
  specific_gravity: 1,
  discharge_coefficient: 0.83932,
  initial_d_m: 0.015,
  tol: 1e-6,
  max_iter: 50,
  imperial_units: false,
  safety_margin_pct: 0,
};

function DrainOrificePanel(): JSX.Element {
  const [form, setForm] = useState<DrainFormState>(DEFAULT_DRAIN_FORM);
  const [result, setResult] = useState<DrainOrificeSizeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);

  const patch = (p: Partial<DrainFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const handleCalculate = async () => {
    setError(null);
    const req: DrainOrificeSizeRequest = { ...form };
    setCalculating(true);
    try {
      const r = await restrictionApi.drainOrificeSize(req);
      setResult(r);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      setResult(null);
    } finally {
      setCalculating(false);
    }
  };

  const rows = result
    ? [
        { key: 'orifice_diameter_m', label: '孔径（m）', value: fmtNum(result.orifice_diameter_m, 5) },
        { key: 'orifice_area_m2', label: '孔板面积（m²）', value: fmtNum(result.orifice_area_m2, 6) },
        { key: 'beta_ratio', label: '直径比 β', value: fmtNum(result.beta_ratio) },
        { key: 'ftp_factor', label: 'Ftp 修正系数', value: fmtNum(result.ftp_factor) },
        { key: 'y_cr_sqrt', label: 'Y_cr^0.5', value: fmtNum(result.y_cr_sqrt) },
        { key: 'critical_pressure_ratio', label: '临界压比', value: fmtNum(result.critical_pressure_ratio) },
        { key: 'actual_pressure_ratio', label: '实际压比', value: fmtNum(result.actual_pressure_ratio) },
        { key: 'iterations', label: '迭代次数', value: String(result.iterations) },
        { key: 'residual_kg_s', label: '残差（kg/s）', value: fmtNum(result.residual_kg_s, 6) },
        { key: 'ftp_family', label: 'Ftp 公式族', value: result.ftp_family },
      ]
    : [];

  const familyRows = result?.results_by_family
    ? Object.entries(result.results_by_family).map(([family, sol]) => ({
        key: family,
        family,
        orifice_diameter_m: sol.orifice_diameter_m,
        beta_ratio: sol.beta_ratio,
        is_choked: sol.is_choked,
        converged: sol.converged,
        iterations: sol.iterations,
      }))
    : [];

  return (
    <div data-testid="drain-orifice-panel">
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="drain-orifice-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（排污孔板 Sizing）" size="small">
            <Form layout="vertical">
              <Form.Item label="上游压力 P1（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-p1"
                  value={form.inlet_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ inlet_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="下游压力 P2（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-p2"
                  value={form.outlet_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ outlet_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="温度（K）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-temp"
                  value={form.temperature_k}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ temperature_k: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="泄放量 W（kg/s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-relief-flow"
                  value={form.relief_flow_kg_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ relief_flow_kg_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="可压缩系数 Z" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-z"
                  value={form.compressibility_z}
                  min={0.1}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ compressibility_z: v ?? 1 })}
                />
              </Form.Item>
              <Form.Item label="分子量 MW（kg/kmol）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-mw"
                  value={form.molecular_weight_kg_kmol}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ molecular_weight_kg_kmol: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="上游管径 D（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-pipe-d"
                  value={form.pipe_diameter_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ pipe_diameter_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="比热比 k" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-k"
                  value={form.specific_heat_ratio}
                  min={1}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ specific_heat_ratio: v ?? 1.4 })}
                />
              </Form.Item>
              <Form.Item label="相对密度 SG" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-sg"
                  value={form.specific_gravity}
                  min={0}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ specific_gravity: v ?? 1 })}
                />
              </Form.Item>
              <Form.Item label="流出系数 C" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-cd"
                  value={form.discharge_coefficient}
                  min={0}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ discharge_coefficient: v ?? 0.83932 })}
                />
              </Form.Item>
              <Form.Item label="初始孔径（m）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="drain-orifice-initial-d"
                  value={form.initial_d_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ initial_d_m: v ?? 0.015 })}
                />
              </Form.Item>
              <Form.Item label="安全裕量（%）" style={{ marginBottom: 4 }}>
                <InputNumber
                  data-testid="drain-orifice-safety-margin"
                  value={form.safety_margin_pct}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ safety_margin_pct: v ?? 0 })}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="drain-orifice-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="drain-orifice-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="孔径（m）"
                      value={coerceNum(result.orifice_diameter_m)}
                      precision={5}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="直径比 β"
                      value={coerceNum(result.beta_ratio)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="残差（kg/s）"
                      value={coerceNum(result.residual_kg_s)}
                      precision={6}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag color={result.is_choked ? 'warning' : 'default'}>
                    {result.is_choked ? '阻塞流' : '非阻塞流'}
                  </Tag>
                  <Tag color={result.converged ? 'success' : 'error'}>
                    {result.converged ? '已收敛' : '未收敛'}
                  </Tag>
                </div>
                <PsvKeyValueTable rows={rows} testId="drain-orifice-values" />
                {familyRows.length > 0 && (
                  <Table
                    data-testid="drain-orifice-family-table"
                    size="small"
                    pagination={false}
                    style={{ marginTop: 12 }}
                    rowKey="key"
                    dataSource={familyRows}
                    columns={[
                      { title: '公式族', dataIndex: 'family', key: 'family' },
                      {
                        title: '孔径（m）',
                        dataIndex: 'orifice_diameter_m',
                        key: 'orifice_diameter_m',
                        render: (v: number) => fmtNum(v, 5),
                      },
                      {
                        title: 'β',
                        dataIndex: 'beta_ratio',
                        key: 'beta_ratio',
                        render: (v: number) => fmtNum(v),
                      },
                      {
                        title: '阻塞流',
                        dataIndex: 'is_choked',
                        key: 'is_choked',
                        render: (v: boolean) => (v ? '是' : '否'),
                      },
                      {
                        title: '收敛',
                        dataIndex: 'converged',
                        key: 'converged',
                        render: (v: boolean) => (v ? '是' : '否'),
                      },
                    ]}
                  />
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab 3：HEM
// ---------------------------------------------------------------------------

interface HemFormState {
  Cd: number;
  A_m2: number;
  dP_pa: number;
  rho_l_kg_m3: number;
  rho_v_kg_m3: number;
  x_vapor_outlet: number;
}

const DEFAULT_HEM_FORM: HemFormState = {
  Cd: 0.6,
  A_m2: 0.01,
  dP_pa: 100000,
  rho_l_kg_m3: 1000,
  rho_v_kg_m3: 10,
  x_vapor_outlet: 0.1,
};

function RestrictionHemPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<RestrictionHemResultResponse>(
    batchCCalcApi.listRestrictionHem,
    effectiveProjectId,
    'HEM',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<HemFormState>(DEFAULT_HEM_FORM);
  const [result, setResult] = useState<RestrictionHemCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<HemFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): RestrictionHemRequest | null => {
    if (!effectiveProjectId || !effectiveWorkspaceId) {
      setError('请先选择项目和工作区');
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
    return {
      project_id: effectiveProjectId,
      workspace_id: effectiveWorkspaceId,
      tag_number: tag,
      sign_status: 'DRAFT',
      ...form,
    };
  };

  const handleCalculate = async () => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await batchCCalcApi.calculateRestrictionHem(req);
      setResult(r);
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      setResult(null);
      setSavedInfo(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<SavedInfo | null> => {
    if (savedInfo) return savedInfo;
    if (!result) return null;
    const req = buildRequest();
    if (!req) return null;
    setError(null);
    setSaving(true);
    try {
      const saved = await batchCCalcApi.saveRestrictionHem(req);
      const info: SavedInfo = {
        id: saved.id,
        recordHash: saved.record_hash ?? '',
        tag: saved.tag_number,
        status: 'DRAFT',
      };
      setSavedInfo(info);
      recordList.refresh();
      msgApi.success('计算结果已保存');
      return info;
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '保存失败'));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!result || savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval('RestrictionHemResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      recordList.refresh();
      msgApi.success('已提交校审');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  const rows = result
    ? [
        { key: 'G_hem_kg_s', label: 'G_hem（kg/s）', value: fmtNum(result.G_hem_kg_s, 6) },
        { key: 'rho_hem_kg_m3', label: 'ρ_hem（kg/m³）', value: fmtNum(result.rho_hem_kg_m3) },
        { key: 'F_t', label: 'F_t', value: fmtNum(result.F_t) },
        { key: 'x_vapor_outlet', label: '出口气相分率', value: fmtNum(result.x_vapor_outlet) },
      ]
    : [];

  return (
    <div data-testid="restriction-hem-panel">
      {msgCtx}
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="restriction-hem-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="restriction-hem-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="restriction-hem-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="restriction-hem-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（HEM）" size="small">
            <Form layout="vertical">
              <Form.Item label="流出系数 Cd" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-cd"
                  value={form.Cd}
                  min={0}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ Cd: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="流通面积 A（m²）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-area"
                  value={form.A_m2}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ A_m2: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="压差 ΔP（Pa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-dp"
                  value={form.dP_pa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ dP_pa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="液相密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-rho-l"
                  value={form.rho_l_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ rho_l_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="气相密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-rho-v"
                  value={form.rho_v_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ rho_v_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="出口气相分率（0~1）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="restriction-hem-x-vapor"
                  value={form.x_vapor_outlet}
                  min={0}
                  max={1}
                  step={0.05}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ x_vapor_outlet: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="restriction-hem-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="restriction-hem-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="restriction-hem-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="G_hem（kg/s）"
                      value={coerceNum(result.G_hem_kg_s)}
                      precision={6}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="ρ_hem（kg/m³）"
                      value={coerceNum(result.rho_hem_kg_m3)}
                      precision={3}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="F_t"
                      value={coerceNum(result.F_t)}
                      precision={4}
                    />
                  </Col>
                </Row>
                <PsvKeyValueTable rows={rows} testId="restriction-hem-values" />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="restriction-hem-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>

      <Card title="历史记录" size="small" style={{ marginTop: 16 }}>
        {recordList.listError && (
          <Typography.Text type="danger">{recordList.listError}</Typography.Text>
        )}
        <PsvRecordsTable
          rows={recordList.records}
          loading={recordList.loading}
          testId="restriction-hem-records-table"
          extraColumns={[
            { title: 'G_hem（kg/s）', dataIndex: 'G_hem_kg_s', key: 'G_hem_kg_s' },
            { title: 'ρ_hem（kg/m³）', dataIndex: 'rho_hem_kg_m3', key: 'rho_hem_kg_m3' },
          ]}
        />
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// 合并页
// ---------------------------------------------------------------------------

export function RestrictionPage({
  projectId,
  workspaceId,
}: Props): JSX.Element {
  const [tab, setTab] = useState<'restriction' | 'drain-orifice' | 'hem'>('restriction');
  return (
    <div data-testid="restriction-page">
      <PageHeader title="限流装置" actions={null} />
      <Tabs
        activeKey={tab}
        destroyOnHidden
        onChange={(k) => setTab(k as 'restriction' | 'drain-orifice' | 'hem')}
        items={[
          {
            key: 'restriction',
            label: '限流装置计算',
            children: (
              <RestrictionCalcPanel projectId={projectId} workspaceId={workspaceId} />
            ),
          },
          {
            key: 'drain-orifice',
            label: '排污孔板 Sizing',
            children: <DrainOrificePanel />,
          },
          {
            key: 'hem',
            label: 'HEM',
            children: (
              <RestrictionHemPanel projectId={projectId} workspaceId={workspaceId} />
            ),
          },
        ]}
      />
    </div>
  );
}

export default RestrictionPage;
