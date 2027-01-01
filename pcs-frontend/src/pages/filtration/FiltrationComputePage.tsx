/**
 * 过滤计算页（Ruth 恒压 / Ruth 恒速 / Ergun 深层过滤）。
 *
 * - 计算只算不落库（200）；「保存」调 POST /filtration/results（201）；
 * - 「提交校审」自动保存后调 /records/FiltrationResult/{id}/submit-approval。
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
import { filtrationApi } from '../../api/filtration';
import { recordActionsApi } from '../../api/recordActions';
import { extractPcsError } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import type {
  ErgunCalcRequest,
  FilterType,
  FiltrationCreateRequest,
  FiltrationResultResponse,
  RuthConstantPressureCalcRequest,
  RuthConstantPressureCalcResponse,
  RuthConstantRateCalcRequest,
  RuthConstantRateCalcResponse,
  ErgunCalcResponse,
} from '../../types/filtration';

type FiltrationTab = 'pressure' | 'rate' | 'ergun';

type CalcResponse =
  | RuthConstantPressureCalcResponse
  | RuthConstantRateCalcResponse
  | ErgunCalcResponse;

type FiltrationForm = Omit<
  RuthConstantPressureCalcRequest,
  'project_id' | 'workspace_id' | 'tag_number'
>;

type CalcContext = {
  kind: FiltrationTab;
  request: FiltrationForm;
  response: CalcResponse;
};

const TAB_TO_FILTER_TYPE: Record<FiltrationTab, FilterType> = {
  pressure: 'RUTH_CONST_PRESSURE',
  rate: 'RUTH_CONST_RATE',
  ergun: 'ERGUN_DEEP_BED',
};

const MEDIA_OPTIONS = [
  { value: 'SAND', label: 'SAND（砂）' },
  { value: 'ANTHRACITE', label: 'ANTHRACITE（无烟煤）' },
  { value: 'CARBON', label: 'CARBON（活性炭）' },
  { value: 'RUTH_FILTER_CLOTH', label: 'RUTH_FILTER_CLOTH（滤布）' },
  { value: 'ERGUN_PACKING', label: 'ERGUN_PACKING（填料）' },
];

const DEFAULT_TAG = 'FILTER-01';

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

function emptyToNull(v: number | null | undefined): number | null {
  return v === undefined || v === null || !Number.isFinite(v) ? null : v;
}

export function FiltrationComputePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;

  const [tab, setTab] = useState<FiltrationTab>('pressure');
  const [result, setResult] = useState<CalcContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [tagNumber, setTagNumber] = useState(DEFAULT_TAG);
  const tagError = useEquipmentCodeTagError(effectiveProjectId, tagNumber);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    recordHash: string;
    tag: string;
    status: 'DRAFT' | 'IN_APPROVAL';
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState<FiltrationForm>({
    media_type: 'SAND',
    area: 10,
    cycle_time: 30,
    pressure_drop: 50000,
    cake_resistance_alpha: null,
    specific_resistance_r0: null,
    permeability_k: null,
    porosity_eps: null,
    filter_velocity: null,
  });

  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const handleTabChange = (key: string) => {
    setTab(key as FiltrationTab);
    setError(null);
    clearResult();
  };

  const handleCalculate = async () => {
    setError(null);
    if (!effectiveProjectId || !effectiveWorkspaceId) {
      setError('请先在顶栏选择项目和工作区');
      clearResult();
      return;
    }
    const tag = tagNumber.trim();
    if (!tag) {
      setError('请填写位号（计算请求必填）');
      clearResult();
      return;
    }
    if (tagError) {
      setError(tagError);
      clearResult();
      return;
    }
    setCalculating(true);
    try {
      const base = {
        project_id: effectiveProjectId,
        workspace_id: effectiveWorkspaceId,
        tag_number: tag,
        ...form,
      };
      let res: CalcResponse;
      if (tab === 'pressure') {
        const req: RuthConstantPressureCalcRequest = base;
        res = await filtrationApi.calculateRuthConstantPressure(req);
      } else if (tab === 'rate') {
        const req: RuthConstantRateCalcRequest = base;
        res = await filtrationApi.calculateRuthConstantRate(req);
      } else {
        const req: ErgunCalcRequest = base;
        res = await filtrationApi.calculateErgun(req);
      }
      setResult({ kind: tab, request: form, response: res });
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '计算失败');
      clearResult();
    } finally {
      setCalculating(false);
    }
  };

  const buildSaveRequest = (
    ctx: CalcContext,
    meta: { projectId: string; workspaceId: string; tagNumber: string },
  ): FiltrationCreateRequest => ({
    project_id: meta.projectId,
    workspace_id: meta.workspaceId,
    tag_number: meta.tagNumber,
    filter_type: TAB_TO_FILTER_TYPE[ctx.kind],
    media_type: ctx.request.media_type,
    area: ctx.request.area,
    cycle_time: ctx.request.cycle_time,
    pressure_drop: ctx.request.pressure_drop,
    cake_resistance_alpha: emptyToNull(ctx.request.cake_resistance_alpha),
    specific_resistance_r0: emptyToNull(ctx.request.specific_resistance_r0),
    permeability_k: emptyToNull(ctx.request.permeability_k),
    porosity_eps: emptyToNull(ctx.request.porosity_eps),
    filter_velocity: emptyToNull(
      ctx.response.filter_velocity ?? ctx.request.filter_velocity,
    ),
  });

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
      const saved: FiltrationResultResponse = await filtrationApi.saveResult(
        buildSaveRequest(result, {
          projectId: effectiveProjectId,
          workspaceId: effectiveWorkspaceId,
          tagNumber: tag,
        }),
      );
      const info = {
        id: saved.result_id,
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
      await recordActionsApi.submitApproval('FiltrationResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '提交校审失败');
    } finally {
      setSubmitting(false);
    }
  };

  const r = result?.response;
  return (
    <div data-testid="filtration-page">
      <PageHeader
        title="FILTRATION 过滤计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="filtration-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="filtration-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="filtration-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="filtration-save-status"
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
            <Form layout="vertical">
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（计算与保存必填）">
                <Input
                  data-testid="filtration-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                  placeholder={DEFAULT_TAG}
                />
              </Form.Item>
              <Tabs
                activeKey={tab}
                onChange={handleTabChange}
                items={[
                  { key: 'pressure', label: 'Ruth 恒压' },
                  { key: 'rate', label: 'Ruth 恒速' },
                  { key: 'ergun', label: 'Ergun 深层过滤' },
                ]}
              />
              <Form.Item label="过滤介质" required>
                <Select
                  data-testid="filtration-media-type"
                  value={form.media_type}
                  options={MEDIA_OPTIONS}
                  onChange={(v) => setForm((p) => ({ ...p, media_type: v }))}
                />
              </Form.Item>
              <Form.Item label="过滤面积（m²）" required>
                <InputNumber
                  data-testid="filtration-area"
                  value={form.area}
                  min={0.01}
                  step={0.5}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, area: v ?? 0 }))}
                />
              </Form.Item>
              <Form.Item label="过滤周期（min）" required>
                <InputNumber
                  data-testid="filtration-cycle-time"
                  value={form.cycle_time}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, cycle_time: v ?? 0 }))}
                />
              </Form.Item>
              <Form.Item label="压降（Pa）" required>
                <InputNumber
                  data-testid="filtration-pressure-drop"
                  value={form.pressure_drop}
                  min={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, pressure_drop: v ?? 0 }))}
                />
              </Form.Item>
              <Form.Item label="滤饼比阻 α（m/kg，可选）">
                <InputNumber
                  data-testid="filtration-alpha"
                  value={form.cake_resistance_alpha ?? null}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    setForm((p) => ({ ...p, cake_resistance_alpha: v ?? null }))
                  }
                />
              </Form.Item>
              <Form.Item label="滤材比阻 r0（1/m，可选）">
                <InputNumber
                  data-testid="filtration-r0"
                  value={form.specific_resistance_r0 ?? null}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    setForm((p) => ({ ...p, specific_resistance_r0: v ?? null }))
                  }
                />
              </Form.Item>
              <Form.Item label="渗透率 k（m²，Ergun 可选）">
                <InputNumber
                  data-testid="filtration-permeability"
                  value={form.permeability_k ?? null}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, permeability_k: v ?? null }))}
                />
              </Form.Item>
              <Form.Item label="孔隙率 ε（0~1，Ergun 可选）">
                <InputNumber
                  data-testid="filtration-porosity"
                  value={form.porosity_eps ?? null}
                  min={0}
                  max={1}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, porosity_eps: v ?? null }))}
                />
              </Form.Item>
              <Form.Item label="过滤速度（m/s，可选；恒压留空由服务端计算）">
                <InputNumber
                  data-testid="filtration-velocity"
                  value={form.filter_velocity ?? null}
                  min={0}
                  step={0.001}
                  style={{ width: '100%' }}
                  onChange={(v) => setForm((p) => ({ ...p, filter_velocity: v ?? null }))}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="filtration-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="filtration-error">
                {error}
              </Typography.Text>
            )}
            {r ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic title="过滤介质" value={r.media_type} />
                  </Col>
                  <Col span={8}>
                    <Statistic title="过滤面积（m²）" value={r.area} precision={3} />
                  </Col>
                  <Col span={8}>
                    <Statistic title="过滤周期（min）" value={r.cycle_time} precision={2} />
                  </Col>
                  <Col span={8}>
                    <Statistic title="压降（Pa）" value={r.pressure_drop} precision={1} />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="过滤速度（m/s）"
                      value={r.filter_velocity ?? '—'}
                      precision={r.filter_velocity != null ? 6 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="滤饼比阻 α"
                      value={r.cake_resistance_alpha ?? '—'}
                      precision={r.cake_resistance_alpha != null ? 4 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="滤材比阻 r0"
                      value={r.specific_resistance_r0 ?? '—'}
                      precision={r.specific_resistance_r0 != null ? 4 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="渗透率 k（m²）"
                      value={r.permeability_k ?? '—'}
                      precision={r.permeability_k != null ? 6 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="孔隙率 ε"
                      value={r.porosity_eps ?? '—'}
                      precision={r.porosity_eps != null ? 4 : undefined}
                    />
                  </Col>
                </Row>
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="filtration-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Alert
                  type="info"
                  showIcon
                  message="选择过滤计算类型、填写输入条件后点击「计算」。"
                />
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default FiltrationComputePage;
