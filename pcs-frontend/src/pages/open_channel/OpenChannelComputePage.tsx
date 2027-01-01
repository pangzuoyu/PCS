/**
 * 明渠计算页（Manning / 断面水力要素 / 临界水深与 Froude 数 / 水跃）。
 *
 * - 计算只算不落库（200）；「保存」调 POST /open-channel/results（201）；
 * - 「提交校审」自动保存后调 /records/OpenChannelResult/{id}/submit-approval。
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
import { openChannelApi } from '../../api/openChannel';
import { recordActionsApi } from '../../api/recordActions';
import { extractPcsError } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import type {
  CriticalCalcRequest,
  CriticalCalcResponse,
  JumpCalcRequest,
  JumpCalcResponse,
  ManningCalcRequest,
  ManningCalcResponse,
  OpenChannelCreateRequest,
  OpenChannelCrossSection,
  OpenChannelResultResponse,
  SectionCalcRequest,
  SectionCalcResponse,
} from '../../types/open-channel';

type OpenChannelTab = 'manning' | 'section' | 'critical' | 'jump';
type CalcResponse =
  | ManningCalcResponse
  | SectionCalcResponse
  | CriticalCalcResponse
  | JumpCalcResponse;

interface OpenChannelForm {
  channel_type: string;
  bottom_width: number | null;
  side_slope: number | null;
  diameter: number | null;
  flow_rate: number;
  depth: number;
  velocity: number;
  slope: number;
  manning_n: number | null;
  hydraulic_radius: number | null;
  critical_depth: number | null;
  froude_number: number | null;
  jump_type: string | null;
  conjugate_depth: number | null;
  energy_loss: number | null;
}

type CalcContext = { kind: OpenChannelTab; form: OpenChannelForm; response: CalcResponse };

const DEFAULT_TAG = 'CHANNEL-01';
const CHANNEL_TYPE_OPTIONS = [
  { value: 'RECT', label: '矩形（RECT）' },
  { value: 'TRAP', label: '梯形（TRAP）' },
  { value: 'CIRC', label: '圆形（CIRC）' },
];
const JUMP_TYPE_OPTIONS = [
  { value: 'FREE', label: 'FREE（自由水跃）' },
  { value: 'SUBMERGED', label: 'SUBMERGED（淹没水跃）' },
];

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

function numOrNull(v: number | null | undefined): number | null {
  return v === undefined || v === null || !Number.isFinite(v) ? null : v;
}

function buildCrossSection(form: OpenChannelForm): OpenChannelCrossSection {
  if (form.channel_type === 'RECT') {
    return { bottom_width: numOrNull(form.bottom_width) };
  }
  if (form.channel_type === 'TRAP') {
    return {
      bottom_width: numOrNull(form.bottom_width),
      side_slope: numOrNull(form.side_slope),
    };
  }
  return { diameter: numOrNull(form.diameter) };
}

function responseToRequest(
  res: CalcResponse,
  meta: { projectId: string; workspaceId: string; tagNumber: string },
): OpenChannelCreateRequest {
  return {
    project_id: meta.projectId,
    workspace_id: meta.workspaceId,
    tag_number: meta.tagNumber,
    channel_type: res.channel_type,
    cross_section_json: res.cross_section_json,
    flow_rate: res.flow_rate,
    depth: res.depth,
    velocity: res.velocity,
    slope: res.slope,
    critical_depth: numOrNull(res.critical_depth),
    froude_number: numOrNull(res.froude_number),
    manning_n: numOrNull(res.manning_n),
    hydraulic_radius: numOrNull(res.hydraulic_radius),
    jump_type: res.jump_type ?? null,
    conjugate_depth: numOrNull(res.conjugate_depth),
    energy_loss: numOrNull(res.energy_loss),
  };
}

export function OpenChannelComputePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;

  const [tab, setTab] = useState<OpenChannelTab>('manning');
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

  const [form, setForm] = useState<OpenChannelForm>({
    channel_type: 'RECT',
    bottom_width: 2,
    side_slope: 1.5,
    diameter: 1,
    flow_rate: 5,
    depth: 1,
    velocity: 1,
    slope: 0.001,
    manning_n: 0.013,
    hydraulic_radius: null,
    critical_depth: null,
    froude_number: null,
    jump_type: null,
    conjugate_depth: null,
    energy_loss: null,
  });

  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const handleTabChange = (key: string) => {
    setTab(key as OpenChannelTab);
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
        channel_type: form.channel_type,
        cross_section_json: buildCrossSection(form),
        flow_rate: form.flow_rate,
        depth: form.depth,
        velocity: form.velocity,
        slope: form.slope,
        critical_depth: numOrNull(form.critical_depth),
        froude_number: numOrNull(form.froude_number),
        manning_n: numOrNull(form.manning_n),
        hydraulic_radius: numOrNull(form.hydraulic_radius),
        jump_type: form.jump_type,
        conjugate_depth: numOrNull(form.conjugate_depth),
        energy_loss: numOrNull(form.energy_loss),
      };
      let res: CalcResponse;
      if (tab === 'manning') {
        const req: ManningCalcRequest = base;
        res = await openChannelApi.calculateManning(req);
      } else if (tab === 'section') {
        const req: SectionCalcRequest = base;
        res = await openChannelApi.calculateSection(req);
      } else if (tab === 'critical') {
        const req: CriticalCalcRequest = base;
        res = await openChannelApi.calculateCritical(req);
      } else {
        const req: JumpCalcRequest = base;
        res = await openChannelApi.calculateJump(req);
      }
      setResult({ kind: tab, form, response: res });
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
      const saved: OpenChannelResultResponse = await openChannelApi.saveResult(
        responseToRequest(result.response, {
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
      await recordActionsApi.submitApproval('OpenChannelResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '提交校审失败');
    } finally {
      setSubmitting(false);
    }
  };

  const update = <K extends keyof OpenChannelForm>(key: K, value: OpenChannelForm[K]) =>
    setForm((p) => ({ ...p, [key]: value }));

  const r = result?.response;
  const isJump = result?.kind === 'jump';
  const isCritical = result?.kind === 'critical';

  return (
    <div data-testid="open-channel-page">
      <PageHeader
        title="OPEN CHANNEL 明渠计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="open-channel-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="open-channel-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="open-channel-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="open-channel-save-status"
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
                  data-testid="open-channel-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                  placeholder={DEFAULT_TAG}
                />
              </Form.Item>
              <Tabs
                activeKey={tab}
                onChange={handleTabChange}
                items={[
                  { key: 'manning', label: 'Manning' },
                  { key: 'section', label: '断面水力要素' },
                  { key: 'critical', label: '临界水深 / Froude' },
                  { key: 'jump', label: '水跃' },
                ]}
              />
              <Form.Item label="断面类型" required>
                <Select
                  data-testid="open-channel-channel-type"
                  value={form.channel_type}
                  options={CHANNEL_TYPE_OPTIONS}
                  onChange={(v) => update('channel_type', v)}
                />
              </Form.Item>
              {(form.channel_type === 'RECT' || form.channel_type === 'TRAP') && (
                <Form.Item label="底宽 b（m）" required>
                  <InputNumber
                    data-testid="open-channel-bottom-width"
                    value={form.bottom_width ?? null}
                    min={0}
                    style={{ width: '100%' }}
                    onChange={(v) => update('bottom_width', v ?? null)}
                  />
                </Form.Item>
              )}
              {form.channel_type === 'TRAP' && (
                <Form.Item label="边坡 m（水平:垂直）" required>
                  <InputNumber
                    data-testid="open-channel-side-slope"
                    value={form.side_slope ?? null}
                    min={0}
                    step={0.1}
                    style={{ width: '100%' }}
                    onChange={(v) => update('side_slope', v ?? null)}
                  />
                </Form.Item>
              )}
              {form.channel_type === 'CIRC' && (
                <Form.Item label="管径 d（m）" required>
                  <InputNumber
                    data-testid="open-channel-diameter"
                    value={form.diameter ?? null}
                    min={0}
                    style={{ width: '100%' }}
                    onChange={(v) => update('diameter', v ?? null)}
                  />
                </Form.Item>
              )}
              <Form.Item label="流量 Q（m³/s）" required>
                <InputNumber
                  data-testid="open-channel-flow-rate"
                  value={form.flow_rate}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => update('flow_rate', v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="水深 h（m）" required>
                <InputNumber
                  data-testid="open-channel-depth"
                  value={form.depth}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => update('depth', v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="流速 v（m/s）" required>
                <InputNumber
                  data-testid="open-channel-velocity"
                  value={form.velocity}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => update('velocity', v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="坡度 S（m/m）" required>
                <InputNumber
                  data-testid="open-channel-slope"
                  value={form.slope}
                  min={0}
                  step={0.0001}
                  style={{ width: '100%' }}
                  onChange={(v) => update('slope', v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="Manning 糙率 n（可选）">
                <InputNumber
                  data-testid="open-channel-manning-n"
                  value={form.manning_n ?? null}
                  min={0.001}
                  step={0.001}
                  style={{ width: '100%' }}
                  onChange={(v) => update('manning_n', v ?? null)}
                />
              </Form.Item>
              {tab === 'jump' && (
                <>
                  <Form.Item label="水跃类型（可选）">
                    <Select
                      data-testid="open-channel-jump-type"
                      allowClear
                      value={form.jump_type ?? undefined}
                      options={JUMP_TYPE_OPTIONS}
                      onChange={(v) => update('jump_type', v ?? null)}
                    />
                  </Form.Item>
                  <Form.Item label="共轭水深（m，可选）">
                    <InputNumber
                      data-testid="open-channel-conjugate-depth"
                      value={form.conjugate_depth ?? null}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => update('conjugate_depth', v ?? null)}
                    />
                  </Form.Item>
                  <Form.Item label="能量损失（m，可选）">
                    <InputNumber
                      data-testid="open-channel-energy-loss"
                      value={form.energy_loss ?? null}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => update('energy_loss', v ?? null)}
                    />
                  </Form.Item>
                </>
              )}
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="open-channel-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="open-channel-error">
                {error}
              </Typography.Text>
            )}
            {r ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic title="断面类型" value={r.channel_type} />
                  </Col>
                  {isJump ? (
                    <>
                      <Col span={8}>
                        <Statistic title="水跃类型" value={r.jump_type ?? '—'} />
                      </Col>
                      <Col span={8}>
                        <Statistic
                          title="共轭水深（m）"
                          value={r.conjugate_depth ?? '—'}
                          precision={r.conjugate_depth != null ? 4 : undefined}
                        />
                      </Col>
                      <Col span={8}>
                        <Statistic
                          title="能量损失（m）"
                          value={r.energy_loss ?? '—'}
                          precision={r.energy_loss != null ? 4 : undefined}
                        />
                      </Col>
                    </>
                  ) : (
                    <>
                      <Col span={8}>
                        <Statistic
                          title="流量 Q（m³/s）"
                          value={r.flow_rate}
                          precision={4}
                        />
                      </Col>
                      <Col span={8}>
                        <Statistic
                          title="流速 v（m/s）"
                          value={r.velocity}
                          precision={4}
                        />
                      </Col>
                      <Col span={8}>
                        <Statistic
                          title="水力半径 R（m）"
                          value={r.hydraulic_radius ?? '—'}
                          precision={r.hydraulic_radius != null ? 4 : undefined}
                        />
                      </Col>
                      <Col span={8}>
                        <Statistic title="水深 h（m）" value={r.depth} precision={4} />
                      </Col>
                      {isCritical && (
                        <>
                          <Col span={8}>
                            <Statistic
                              title="临界水深（m）"
                              value={r.critical_depth ?? '—'}
                              precision={r.critical_depth != null ? 4 : undefined}
                            />
                          </Col>
                          <Col span={8}>
                            <Statistic
                              title="Froude 数"
                              value={r.froude_number ?? '—'}
                              precision={r.froude_number != null ? 4 : undefined}
                            />
                          </Col>
                        </>
                      )}
                    </>
                  )}
                  <Col span={8}>
                    <Statistic title="坡度 S" value={r.slope} precision={6} />
                  </Col>
                  {r.manning_n != null && (
                    <Col span={8}>
                      <Statistic title="Manning n" value={r.manning_n} precision={4} />
                    </Col>
                  )}
                </Row>
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="open-channel-saved-info"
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
                  message="选择明渠计算类型、填写输入条件后点击「计算」。"
                />
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default OpenChannelComputePage;
