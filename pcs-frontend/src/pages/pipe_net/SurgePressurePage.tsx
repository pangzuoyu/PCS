/**
 * 管网浪涌压力页（PIPE_NET）。
 *
 * - POST /api/v1/pipe-net/surge-pressure/calculate（200 只算）
 * - POST /api/v1/pipe-net/surge-pressure/results（201 落库）
 * - GET  /api/v1/pipe-net/surge-pressure/results?project_id=（列表）
 * - GET  /api/v1/pipe-net/surge-pressure/reference（参考表）
 */
import { useEffect, useState } from 'react';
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
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { batchCCalcApi } from '../../api/batchCCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  SurgePressureCalcResponse,
  SurgePressureRequest,
  SurgePressureResultResponse,
  SurgeReferenceResponse,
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

interface FormState {
  fluid_density_kg_m3: number;
  fluid_bulk_modulus_pa: number;
  pipe_diameter_m: number;
  flow_velocity_m_s: number;
  valve_close_time_s: number;
  pipe_length_m: number;
  wall_thickness_m: number;
  pipe_material: string;
  imperial_units: boolean;
  config_option: 1 | 2 | 3;
  poisson_ratio: number;
}

const DEFAULT_FORM: FormState = {
  fluid_density_kg_m3: 1000,
  fluid_bulk_modulus_pa: 2.2e9,
  pipe_diameter_m: 0.3,
  flow_velocity_m_s: 2,
  valve_close_time_s: 5,
  pipe_length_m: 1000,
  wall_thickness_m: 0.01,
  pipe_material: 'X65',
  imperial_units: false,
  config_option: 2,
  poisson_ratio: 0.3,
};

const CONFIG_OPTIONS = [
  { value: 1, label: '1：仅上游锚固' },
  { value: 2, label: '2：全程锚固' },
  { value: 3, label: '3：膨胀节' },
];

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

export function SurgePressurePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<SurgePressureResultResponse>(
    batchCCalcApi.listSurgePressure,
    effectiveProjectId,
    'SURGE',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [reference, setReference] = useState<SurgeReferenceResponse | null>(null);
  const [result, setResult] = useState<SurgePressureCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  useEffect(() => {
    batchCCalcApi
      .getSurgeReference()
      .then((r) => setReference(r))
      .catch(() => setReference(null));
  }, []);

  const patch = (p: Partial<FormState>) => setForm((prev) => ({ ...prev, ...p }));
  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const applyLiquid = (name: string) => {
    const row = reference?.liquids.find((l) => l.liquid === name);
    if (!row) return;
    const avg = (xs: number[]) => (xs[0] + xs[xs.length - 1]) / 2;
    patch({
      fluid_density_kg_m3: avg(row.density_kg_m3),
      fluid_bulk_modulus_pa: avg(row.bulk_modulus_mn_m2) * 1e6,
    });
    clearResult();
  };

  const applyMaterial = (name: string) => {
    const row = reference?.materials.find((m) => m.material === name);
    patch({
      pipe_material: name,
      poisson_ratio: row
        ? (row.poisson_ratio[0] + row.poisson_ratio[row.poisson_ratio.length - 1]) / 2
        : form.poisson_ratio,
    });
    clearResult();
  };

  const buildRequest = (): SurgePressureRequest | null => {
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
      const r = await batchCCalcApi.calculateSurgePressure(req);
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
      const saved = await batchCCalcApi.saveSurgePressure(req);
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
      await recordActionsApi.submitApproval('SurgePressureResult', info.id);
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
        { key: 'wave_speed_m_s', label: '波速（m/s）', value: fmtNum(result.wave_speed_m_s) },
        { key: 'surge_pressure_pa', label: '浪涌压力（Pa）', value: fmtNum(result.surge_pressure_pa) },
        { key: 'critical_close_time_s', label: '临界关阀时间（s）', value: fmtNum(result.critical_close_time_s) },
        { key: 'anchor_coefficient_b', label: '锚固系数 B', value: fmtNum(result.anchor_coefficient_b) },
        { key: 'config_option', label: '锚固配置', value: String(form.config_option) },
      ]
    : [];

  return (
    <div data-testid="surge-pressure-page">
      {msgCtx}
      <PageHeader
        title="管网浪涌压力"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="surge-pressure-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="surge-pressure-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="surge-pressure-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="surge-pressure-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（浪涌压力）" size="small">
            <Form layout="vertical">
              <Form.Item label="参考流体（自动填密度/体积模量）" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="surge-pressure-liquid-ref"
                  allowClear
                  placeholder="选择参考流体"
                  options={(reference?.liquids ?? []).map((l) => ({
                    value: l.liquid,
                    label: l.liquid,
                  }))}
                  onChange={(v) => v && applyLiquid(v)}
                />
              </Form.Item>
              <Form.Item label="参考管材" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="surge-pressure-material-ref"
                  allowClear
                  placeholder="选择参考管材"
                  options={(reference?.materials ?? []).map((m) => ({
                    value: m.material,
                    label: m.material,
                  }))}
                  onChange={(v) => v && applyMaterial(v)}
                />
              </Form.Item>
              <Form.Item label="流体密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-density"
                  value={form.fluid_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fluid_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="体积模量（Pa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-bulk-modulus"
                  value={form.fluid_bulk_modulus_pa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fluid_bulk_modulus_pa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="管内径（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-diameter"
                  value={form.pipe_diameter_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ pipe_diameter_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="流速（m/s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-velocity"
                  value={form.flow_velocity_m_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ flow_velocity_m_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="关阀时间（s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-close-time"
                  value={form.valve_close_time_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ valve_close_time_s: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="管长（m）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-length"
                  value={form.pipe_length_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ pipe_length_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="壁厚（m）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-wall"
                  value={form.wall_thickness_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ wall_thickness_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="管材等级" style={{ marginBottom: 8 }}>
                <Input
                  data-testid="surge-pressure-material"
                  value={form.pipe_material}
                  onChange={(e) => patch({ pipe_material: e.target.value })}
                />
              </Form.Item>
              <Form.Item label="泊松比 μ" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="surge-pressure-poisson"
                  value={form.poisson_ratio}
                  min={0}
                  max={0.5}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ poisson_ratio: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="锚固配置" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="surge-pressure-config"
                  value={form.config_option}
                  options={CONFIG_OPTIONS}
                  onChange={(v) => patch({ config_option: v as 1 | 2 | 3 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="surge-pressure-imperial"
                  checked={form.imperial_units}
                  onChange={(e) => patch({ imperial_units: e.target.checked })}
                >
                  输出英制双单位
                </Checkbox>
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="surge-pressure-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="surge-pressure-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="surge-pressure-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="波速（m/s）"
                      value={coerceNum(result.wave_speed_m_s)}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="浪涌压力（Pa）"
                      value={coerceNum(result.surge_pressure_pa)}
                      precision={1}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="临界关阀时间（s）"
                      value={coerceNum(result.critical_close_time_s)}
                      precision={3}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag
                    color={result.is_joukowsky_applicable ? 'success' : 'warning'}
                    data-testid="surge-pressure-joukowsky"
                  >
                    {result.is_joukowsky_applicable ? 'Joukowsky 适用' : 'Joukowsky 不适用'}
                  </Tag>
                  {result.is_slow_closing && <Tag color="blue">缓闭</Tag>}
                  {result.is_thin_walled === true && <Tag>薄壁</Tag>}
                  {result.is_thin_walled === false && <Tag>厚壁</Tag>}
                  {result.warning && (
                    <Tag color="warning" data-testid="surge-pressure-warning">
                      {result.warning}
                    </Tag>
                  )}
                </div>
                <PsvKeyValueTable rows={rows} testId="surge-pressure-values" />
                <PsvFormulaRef testId="surge-pressure-formula-ref" value={result.formula_ref} />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="surge-pressure-saved-info"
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
          testId="surge-pressure-records-table"
          extraColumns={[
            { title: '浪涌压力（Pa）', dataIndex: 'surge_pressure_pa', key: 'surge_pressure_pa' },
            { title: '波速（m/s）', dataIndex: 'wave_speed_m_s', key: 'wave_speed_m_s' },
          ]}
        />
      </Card>
    </div>
  );
}

export default SurgePressurePage;
