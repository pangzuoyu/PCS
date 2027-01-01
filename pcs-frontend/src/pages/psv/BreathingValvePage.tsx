/**
 * PSV 呼吸阀选型页（024 normal/thermal → API 2000 选型）。
 *
 * - POST /api/v1/psv/breathing-valve/calculate（200 只算）
 * - POST /api/v1/psv/breathing-valve/results（201 落库）
 * - GET  /api/v1/psv/breathing-valve/results?project_id=（列表）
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
  Space,
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { psvCalcApi } from '../../api/psvCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  BreathingValveCalcResponse,
  BreathingValveRequest,
  BreathingValveResultResponse,
} from '../../api/psvCalcTypes';
import {
  PsvFormulaRef,
  PsvKeyValueTable,
  PsvRecordsTable,
} from './psvCalcShared';
import {
  coerceNum,
  fmtNum,
  pcsErrorMessage,
  usePsvRecords,
  type SavedInfo,
} from './psvCalcUtils';

interface FormState {
  tank_capacity_m3: number;
  max_liquid_outflow_m3_h: number;
  max_liquid_inflow_m3_h: number;
  flash_point_above_37p8_c: boolean;
  thermal_inbreathing_selected_m3_h: number | null;
  thermal_outbreathing_selected_m3_h: number | null;
  p_design_pa: number;
}

const DEFAULT_FORM: FormState = {
  tank_capacity_m3: 100,
  max_liquid_outflow_m3_h: 50,
  max_liquid_inflow_m3_h: 50,
  flash_point_above_37p8_c: true,
  thermal_inbreathing_selected_m3_h: null,
  thermal_outbreathing_selected_m3_h: null,
  p_design_pa: 1000,
};

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

export function BreathingValvePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<BreathingValveResultResponse>(
    psvCalcApi.listBreathingValve,
    effectiveProjectId,
    'BV',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [result, setResult] = useState<BreathingValveCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<FormState>) => setForm((prev) => ({ ...prev, ...p }));
  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const buildRequest = (): BreathingValveRequest | null => {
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
      tank_capacity_m3: form.tank_capacity_m3,
      max_liquid_outflow_m3_h: form.max_liquid_outflow_m3_h,
      max_liquid_inflow_m3_h: form.max_liquid_inflow_m3_h,
      flash_point_above_37p8_c: form.flash_point_above_37p8_c,
      thermal_inbreathing_selected_m3_h: form.thermal_inbreathing_selected_m3_h,
      thermal_outbreathing_selected_m3_h:
        form.thermal_outbreathing_selected_m3_h,
      p_design_pa: form.p_design_pa,
    };
  };

  const handleCalculate = async () => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await psvCalcApi.calculateBreathingValve(req);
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
      const saved = await psvCalcApi.saveBreathingValve(req);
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
      await recordActionsApi.submitApproval('BreathingValveResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      recordList.refresh();
      msgApi.success('已提交校审');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  const ventingRows = result
    ? [
        {
          key: 'thermal_inbreathing_m3_h',
          label: '热吸入 F34（m³/h）',
          value: fmtNum(result.thermal_inbreathing_m3_h),
        },
        {
          key: 'thermal_inbreathing_table_m3_h',
          label: '热吸入表值（m³/h）',
          value: fmtNum(result.thermal_inbreathing_table_m3_h),
        },
        {
          key: 'thermal_inbreathing_best_fit_m3_h',
          label: '热吸入最佳拟合（m³/h）',
          value: fmtNum(result.thermal_inbreathing_best_fit_m3_h),
        },
        {
          key: 'thermal_inbreathing_selected_m3_h',
          label: '热吸入选定值（m³/h）',
          value: fmtNum(result.thermal_inbreathing_selected_m3_h),
        },
        {
          key: 'thermal_outbreathing_m3_h',
          label: '热呼出 F36（m³/h）',
          value: fmtNum(result.thermal_outbreathing_m3_h),
        },
        {
          key: 'thermal_outbreathing_table_m3_h',
          label: '热呼出表值（m³/h）',
          value: fmtNum(result.thermal_outbreathing_table_m3_h),
        },
        {
          key: 'thermal_outbreathing_selected_m3_h',
          label: '热呼出选定值（m³/h）',
          value: fmtNum(result.thermal_outbreathing_selected_m3_h),
        },
        {
          key: 'total_normal_inbreathing_m3_h',
          label: '总正常吸入（m³/h）',
          value: fmtNum(result.total_normal_inbreathing_m3_h),
        },
        {
          key: 'total_normal_outbreathing_m3_h',
          label: '总正常呼出（m³/h）',
          value: fmtNum(result.total_normal_outbreathing_m3_h),
        },
      ]
    : [];

  return (
    <div data-testid="breathing-valve-page">
      {msgCtx}
      <PageHeader
        title="PSV 呼吸阀选型"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="breathing-valve-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="breathing-valve-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="breathing-valve-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={
                !result || savedInfo?.status === 'IN_APPROVAL' || saving
              }
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="breathing-valve-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（024 normal/thermal + API 2000 选型）" size="small">
            <Form layout="vertical">
              <Form.Item label="储罐容量（m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="breathing-valve-tank-capacity"
                  value={form.tank_capacity_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ tank_capacity_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="最大液体流出（m³/h）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="breathing-valve-outflow"
                  value={form.max_liquid_outflow_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ max_liquid_outflow_m3_h: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="最大液体流入（m³/h）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="breathing-valve-inflow"
                  value={form.max_liquid_inflow_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ max_liquid_inflow_m3_h: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="储罐设计压力（Pa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="breathing-valve-p-design"
                  value={form.p_design_pa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ p_design_pa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="breathing-valve-flash-point"
                  checked={form.flash_point_above_37p8_c}
                  onChange={(e) =>
                    patch({ flash_point_above_37p8_c: e.target.checked })
                  }
                >
                  闪点/沸点高于 37.8°C
                </Checkbox>
              </Form.Item>
              <Form.Item
                label="热吸入选定值（m³/h，可选；缺省用服务默认）"
                style={{ marginBottom: 8 }}
              >
                <InputNumber
                  data-testid="breathing-valve-thermal-in"
                  value={form.thermal_inbreathing_selected_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ thermal_inbreathing_selected_m3_h: v ?? null })
                  }
                />
              </Form.Item>
              <Form.Item
                label="热呼出选定值（m³/h，可选；缺省用服务默认）"
                style={{ marginBottom: 8 }}
              >
                <InputNumber
                  data-testid="breathing-valve-thermal-out"
                  value={form.thermal_outbreathing_selected_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ thermal_outbreathing_selected_m3_h: v ?? null })
                  }
                />
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined}
                label="位号（保存结果时必填，同一项目内唯一）"
                style={{ marginBottom: 4 }}
              >
                <Input
                  data-testid="breathing-valve-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="breathing-valve-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="breathing-valve-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={6}>
                    <Statistic
                      title="推荐尺寸（in）"
                      value={result.recommended_size_inches}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="吸气能力（m³/h）"
                      value={coerceNum(result.inbreath_capacity_m3h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="排气能力（m³/h）"
                      value={coerceNum(result.outbreath_capacity_m3h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="总正常通风（m³/h）"
                      value={coerceNum(result.total_normal_venting_m3_h)}
                      precision={1}
                    />
                  </Col>
                </Row>
                <Row gutter={16} style={{ marginTop: 16 }}>
                  <Col span={6}>
                    <Statistic
                      title="所需吸气（m³/h）"
                      value={coerceNum(result.required_inbreath_m3h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="所需排气（m³/h）"
                      value={coerceNum(result.required_outbreath_m3h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="正压起跳压力（Pa）"
                      value={coerceNum(result.pressure_setting_pa)}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="负压起跳压力（Pa）"
                      value={coerceNum(result.vacuum_setting_pa)}
                      precision={1}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  {result.capacity_sufficient ? (
                    <Tag color="success" data-testid="breathing-valve-capacity-sufficient">
                      能力满足
                    </Tag>
                  ) : (
                    <Tag color="warning" data-testid="breathing-valve-capacity-insufficient">
                      能力不足（已回落 12"）
                    </Tag>
                  )}
                  <Tag data-testid="breathing-valve-venting-basis">
                    通风控制侧：{result.total_normal_venting_basis}
                  </Tag>
                </div>
                <PsvKeyValueTable
                  rows={ventingRows}
                  testId="breathing-valve-venting-table"
                />
                <PsvFormulaRef
                  testId="breathing-valve-venting-formula-ref"
                  value={result.venting_formula_ref}
                />
                <PsvFormulaRef
                  testId="breathing-valve-valve-formula-ref"
                  value={result.valve_formula_ref}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="breathing-valve-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写储罐条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>

      <Card
        title="历史记录"
        size="small"
        style={{ marginTop: 16 }}
        data-testid="breathing-valve-records-card"
      >
        {recordList.listError && (
          <Typography.Text type="danger">
            {recordList.listError}
          </Typography.Text>
        )}
        <PsvRecordsTable
          rows={recordList.records}
          loading={recordList.loading}
          testId="breathing-valve-records-table"
          extraColumns={[
            { title: '推荐尺寸', dataIndex: 'recommended_size_inches', key: 'recommended_size_inches' },
            { title: '总正常通风', dataIndex: 'total_normal_venting_m3_h', key: 'total_normal_venting_m3_h' },
          ]}
        />
      </Card>
    </div>
  );
}

export default BreathingValvePage;
