/**
 * AS 2360.1.1 控制阀页（两 Tab，各自独立计算 / 保存 / 列表 / 校审）：
 *
 * - AS 2360 Limit：  /cv/as-2360-limit/{calculate,results}
 * - AS 2360 Sizing： /cv/as-2360-sizing/{calculate,results}
 */
import { useState } from 'react';
import {
  Button,
  Card,
  Checkbox,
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
import { batchCCalcApi } from '../../api/batchCCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  As2360LimitCalcResponse,
  As2360LimitRequest,
  As2360LimitResultResponse,
  As2360SizingCalcResponse,
  As2360SizingRequest,
  As2360SizingResultResponse,
} from '../../api/batchCCalcTypes';
import {
  PsvFormulaRef,
  PsvKeyValueTable,
  PsvRecordsTable,
} from '../psv/psvCalcShared';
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
// Tab 1 Limit
// ---------------------------------------------------------------------------

interface LimitFormState {
  orifice_diameter_m: number;
  inlet_pressure_kpa: number;
  outlet_pressure_kpa: number;
  fluid_density_kg_m3: number;
  gas_specific_heat_ratio: number;
  mass_flow_kg_s: number;
  imperial_units: boolean;
}

const DEFAULT_LIMIT_FORM: LimitFormState = {
  orifice_diameter_m: 0.05,
  inlet_pressure_kpa: 1000,
  outlet_pressure_kpa: 500,
  fluid_density_kg_m3: 10,
  gas_specific_heat_ratio: 1.4,
  mass_flow_kg_s: 1,
  imperial_units: false,
};

export function As2360LimitPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<As2360LimitResultResponse>(
    batchCCalcApi.listAs2360Limit,
    effectiveProjectId,
    'AS2360L',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<LimitFormState>(DEFAULT_LIMIT_FORM);
  const [result, setResult] = useState<As2360LimitCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<LimitFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));
  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const buildRequest = (): As2360LimitRequest | null => {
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
      const r = await batchCCalcApi.calculateAs2360Limit(req);
      setResult(r);
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      clearResult();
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
      const saved = await batchCCalcApi.saveAs2360Limit(req);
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
      await recordActionsApi.submitApproval('As2360LimitResult', info.id);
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
        { key: 'orifice_diameter_in', label: '孔板直径（in）', value: fmtNum(result.orifice_diameter_in) },
        { key: 'sonic_velocity_m_s', label: '声速（m/s）', value: fmtNum(result.sonic_velocity_m_s) },
        { key: 'critical_pressure_ratio', label: '临界压比', value: fmtNum(result.critical_pressure_ratio) },
        { key: 'actual_pressure_ratio', label: '实际压比', value: fmtNum(result.actual_pressure_ratio) },
      ]
    : [];

  return (
    <div data-testid="as2360-limit-panel">
      {msgCtx}
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="as2360-limit-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="as2360-limit-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="as2360-limit-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="as2360-limit-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（AS 2360 Limit）" size="small">
            <Form layout="vertical">
              <Form.Item label="孔板直径（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-orifice"
                  value={form.orifice_diameter_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ orifice_diameter_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="入口压力（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-p1"
                  value={form.inlet_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ inlet_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="出口压力（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-p2"
                  value={form.outlet_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ outlet_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="流体密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-density"
                  value={form.fluid_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fluid_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="绝热指数 k" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-k"
                  value={form.gas_specific_heat_ratio}
                  min={1}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ gas_specific_heat_ratio: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="质量流量（kg/s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-limit-mass-flow"
                  value={form.mass_flow_kg_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ mass_flow_kg_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="as2360-limit-imperial"
                  checked={form.imperial_units}
                  onChange={(e) => patch({ imperial_units: e.target.checked })}
                >
                  输出英制双单位
                </Checkbox>
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="as2360-limit-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="as2360-limit-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="as2360-limit-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="孔板直径（in）"
                      value={coerceNum(result.orifice_diameter_in)}
                      precision={3}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="临界压比"
                      value={coerceNum(result.critical_pressure_ratio)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="实际压比"
                      value={coerceNum(result.actual_pressure_ratio)}
                      precision={4}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag
                    color={result.is_limit_applicable ? 'success' : 'warning'}
                    data-testid="as2360-limit-applicable"
                  >
                    {result.is_limit_applicable ? 'Limit 适用' : 'Limit 不适用'}
                  </Tag>
                  <Tag color={result.is_choked ? 'warning' : 'default'}>
                    {result.is_choked ? '阻塞流' : '非阻塞流'}
                  </Tag>
                  {result.warning_message && (
                    <Tag color="warning">{result.warning_message}</Tag>
                  )}
                </div>
                <PsvKeyValueTable rows={rows} testId="as2360-limit-values" />
                <PsvFormulaRef testId="as2360-limit-formula-ref" value={result.formula_ref} />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="as2360-limit-saved-info"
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
          testId="as2360-limit-records-table"
          extraColumns={[
            { title: '孔板直径（in）', dataIndex: 'orifice_diameter_in', key: 'orifice_diameter_in' },
            { title: '阻塞流', dataIndex: 'is_choked', key: 'is_choked' },
          ]}
        />
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab 2 Sizing
// ---------------------------------------------------------------------------

interface SizingFormState {
  mass_flow_kg_s: number;
  inlet_pressure_kpa: number;
  differential_pressure_kpa: number;
  dynamic_viscosity_pa_s: number;
  pipe_inside_diameter_m: number;
  fluid_density_kg_m3: number;
  gas_specific_heat_ratio: number;
  fluid_type: 'Gas' | 'Liquid';
  tapping_type: 'Flange' | 'Corner';
  imperial_units: boolean;
  max_iterations: number;
  tolerance: number;
}

const DEFAULT_SIZING_FORM: SizingFormState = {
  mass_flow_kg_s: 1,
  inlet_pressure_kpa: 1000,
  differential_pressure_kpa: 50,
  dynamic_viscosity_pa_s: 1.8e-5,
  pipe_inside_diameter_m: 0.1,
  fluid_density_kg_m3: 10,
  gas_specific_heat_ratio: 1.4,
  fluid_type: 'Gas',
  tapping_type: 'Flange',
  imperial_units: false,
  max_iterations: 100,
  tolerance: 1e-12,
};

const FLUID_TYPE_OPTIONS = [
  { value: 'Gas', label: 'Gas（气体）' },
  { value: 'Liquid', label: 'Liquid（液体）' },
];

const TAPPING_OPTIONS = [
  { value: 'Flange', label: 'Flange（法兰取压）' },
  { value: 'Corner', label: 'Corner（角接取压）' },
];

export function As2360SizingPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<As2360SizingResultResponse>(
    batchCCalcApi.listAs2360Sizing,
    effectiveProjectId,
    'AS2360S',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<SizingFormState>(DEFAULT_SIZING_FORM);
  const [result, setResult] = useState<As2360SizingCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<SizingFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));
  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const buildRequest = (): As2360SizingRequest | null => {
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
      const r = await batchCCalcApi.calculateAs2360Sizing(req);
      setResult(r);
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      clearResult();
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
      const saved = await batchCCalcApi.saveAs2360Sizing(req);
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
      await recordActionsApi.submitApproval('As2360SizingResult', info.id);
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
        { key: 'beta_ratio', label: '直径比 β', value: fmtNum(result.beta_ratio) },
        { key: 'expansion_factor', label: '膨胀系数 ε', value: fmtNum(result.expansion_factor) },
        { key: 'reynolds_number', label: '雷诺数', value: fmtNum(result.reynolds_number) },
        { key: 'discharge_coefficient', label: '流出系数 C', value: fmtNum(result.discharge_coefficient) },
        { key: 'orifice_diameter_mm', label: '孔板直径（mm）', value: fmtNum(result.orifice_diameter_mm) },
        { key: 'orifice_diameter_in', label: '孔板直径（in）', value: fmtNum(result.orifice_diameter_in) },
        { key: 'pressure_loss_pa', label: '压力损失（Pa）', value: fmtNum(result.pressure_loss_pa) },
        { key: 'pressure_loss_kpa', label: '压力损失（kPa）', value: fmtNum(result.pressure_loss_kpa) },
        { key: 'max_velocity_m_s', label: '最大流速（m/s）', value: fmtNum(result.max_velocity_m_s) },
        { key: 'sonic_velocity_m_s', label: '声速（m/s）', value: fmtNum(result.sonic_velocity_m_s) },
        { key: 'pressure_ratio_t', label: '压比 τ', value: fmtNum(result.pressure_ratio_t) },
        { key: 'relative_tapping_l1', label: '相对取压距离 L1', value: fmtNum(result.relative_tapping_l1) },
        { key: 'relative_tapping_l2', label: '相对取压距离 L2', value: fmtNum(result.relative_tapping_l2) },
        { key: 'critical_pressure_ratio', label: '临界压比', value: fmtNum(result.critical_pressure_ratio) },
        { key: 'iterations', label: '迭代次数', value: String(result.iterations) },
      ]
    : [];

  const checklistRows = result
    ? Object.entries(result.limits_checklist).map(([k, v]) => ({
        key: k,
        label: k,
        value: v,
      }))
    : [];

  return (
    <div data-testid="as2360-sizing-panel">
      {msgCtx}
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="as2360-sizing-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="as2360-sizing-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="as2360-sizing-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="as2360-sizing-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（AS 2360 Sizing）" size="small">
            <Form layout="vertical">
              <Form.Item label="质量流量（kg/s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-mass-flow"
                  value={form.mass_flow_kg_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ mass_flow_kg_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="入口压力（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-p1"
                  value={form.inlet_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ inlet_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="差压（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-dp"
                  value={form.differential_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ differential_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="动力黏度（Pa·s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-viscosity"
                  value={form.dynamic_viscosity_pa_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ dynamic_viscosity_pa_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="管道内径（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-pipe-id"
                  value={form.pipe_inside_diameter_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ pipe_inside_diameter_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="流体密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-density"
                  value={form.fluid_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fluid_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="绝热指数 k" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-k"
                  value={form.gas_specific_heat_ratio}
                  min={1}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ gas_specific_heat_ratio: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="流体类型" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as2360-sizing-fluid-type"
                  value={form.fluid_type}
                  options={FLUID_TYPE_OPTIONS}
                  onChange={(v) => patch({ fluid_type: v as SizingFormState['fluid_type'] })}
                />
              </Form.Item>
              <Form.Item label="取压方式" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as2360-sizing-tapping"
                  value={form.tapping_type}
                  options={TAPPING_OPTIONS}
                  onChange={(v) => patch({ tapping_type: v as SizingFormState['tapping_type'] })}
                />
              </Form.Item>
              <Form.Item label="最大迭代次数" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-max-iter"
                  value={form.max_iterations}
                  min={1}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ max_iterations: v ?? 100 })}
                />
              </Form.Item>
              <Form.Item label="收敛容差" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as2360-sizing-tolerance"
                  value={form.tolerance}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ tolerance: v ?? 1e-12 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="as2360-sizing-imperial"
                  checked={form.imperial_units}
                  onChange={(e) => patch({ imperial_units: e.target.checked })}
                >
                  输出英制双单位
                </Checkbox>
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="as2360-sizing-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="as2360-sizing-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="as2360-sizing-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="孔板直径（mm）"
                      value={coerceNum(result.orifice_diameter_mm)}
                      precision={3}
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
                      title="压力损失（kPa）"
                      value={coerceNum(result.pressure_loss_kpa)}
                      precision={3}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag
                    color={result.is_limit_applicable ? 'success' : 'warning'}
                    data-testid="as2360-sizing-applicable"
                  >
                    {result.is_limit_applicable ? 'Limit 适用' : 'Limit 不适用'}
                  </Tag>
                  <Tag color={result.is_choked ? 'warning' : 'default'}>
                    {result.is_choked ? '阻塞流' : '非阻塞流'}
                  </Tag>
                </div>
                <PsvKeyValueTable rows={rows} testId="as2360-sizing-values" />
                <PsvKeyValueTable
                  rows={checklistRows}
                  testId="as2360-sizing-limits-checklist"
                />
                <PsvFormulaRef testId="as2360-sizing-formula-ref" value={result.formula_ref} />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="as2360-sizing-saved-info"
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
          testId="as2360-sizing-records-table"
          extraColumns={[
            { title: '孔板直径（mm）', dataIndex: 'orifice_diameter_mm', key: 'orifice_diameter_mm' },
            { title: '直径比 β', dataIndex: 'beta_ratio', key: 'beta_ratio' },
          ]}
        />
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// 合并页
// ---------------------------------------------------------------------------

export function As2360Page({
  projectId,
  workspaceId,
}: Props): JSX.Element {
  const [tab, setTab] = useState<'limit' | 'sizing'>('limit');
  return (
    <div data-testid="as2360-page">
      <PageHeader title="AS 2360.1.1 控制阀" actions={null} />
      <Tabs
        activeKey={tab}
        destroyOnHidden
        onChange={(k) => setTab(k as 'limit' | 'sizing')}
        items={[
          {
            key: 'limit',
            label: 'Limit 校核',
            children: (
              <As2360LimitPanel projectId={projectId} workspaceId={workspaceId} />
            ),
          },
          {
            key: 'sizing',
            label: 'Sizing 选型',
            children: (
              <As2360SizingPanel projectId={projectId} workspaceId={workspaceId} />
            ),
          },
        ]}
      />
    </div>
  );
}

export default As2360Page;
