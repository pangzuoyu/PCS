/**
 * PSV API 2000 正常/热呼吸 + 润湿面积面板（由 BreathingValveHubPage 的两个 Tab 承载，
 * 各自独立的计算/保存/记录）。
 *
 * 正常/热呼吸：
 * - POST /api/v1/psv/api2000-normal-venting/calculate|results
 * - GET  /api/v1/psv/api2000-normal-venting/results?project_id=
 * 润湿面积：
 * - POST /api/v1/psv/api2000-wetted-area/calculate|results
 * - GET  /api/v1/psv/api2000-wetted-area/results?project_id=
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
  Tag,
  Typography,
} from 'antd';

import { psvCalcApi } from '../../api/psvCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  Api2000NormalVentingCalcResponse,
  Api2000NormalVentingRequest,
  Api2000NormalVentingResultResponse,
  Api2000WettedAreaCalcResponse,
  Api2000WettedAreaRequest,
  Api2000WettedAreaResultResponse,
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

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

const TANK_TYPE_OPTIONS = [
  { value: 'HORIZONTAL', label: 'HORIZONTAL（卧式）' },
  { value: 'VERTICAL', label: 'VERTICAL（立式）' },
  { value: 'SPHERE', label: 'SPHERE（球罐）' },
];

const HEAD_TYPE_OPTIONS = [
  { value: 'FLAT', label: 'FLAT（平封头）' },
  { value: 'SEMI_ELLIPSOIDAL', label: 'SEMI_ELLIPSOIDAL（椭圆）' },
  { value: 'TORISPHERICAL', label: 'TORISPHERICAL（碟形）' },
  { value: 'HEMISPHERICAL', label: 'HEMISPHERICAL（半球）' },
];

// ---------------------------------------------------------------------------
// Tab 1 正常/热呼吸
// ---------------------------------------------------------------------------

interface NormalFormState {
  tank_capacity_m3: number;
  max_liquid_outflow_m3_h: number;
  max_liquid_inflow_m3_h: number;
  flash_point_above_37p8_c: boolean;
  thermal_inbreathing_selected_m3_h: number | null;
  thermal_outbreathing_selected_m3_h: number | null;
}

const DEFAULT_NORMAL_FORM: NormalFormState = {
  tank_capacity_m3: 100,
  max_liquid_outflow_m3_h: 50,
  max_liquid_inflow_m3_h: 50,
  flash_point_above_37p8_c: true,
  thermal_inbreathing_selected_m3_h: null,
  thermal_outbreathing_selected_m3_h: null,
};

export function NormalVentingPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<Api2000NormalVentingResultResponse>(
    psvCalcApi.listApi2000NormalVenting,
    effectiveProjectId,
    'NV',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<NormalFormState>(DEFAULT_NORMAL_FORM);
  const [result, setResult] = useState<Api2000NormalVentingCalcResponse | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<NormalFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): Api2000NormalVentingRequest | null => {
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
    };
  };

  const handleCalculate = async () => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await psvCalcApi.calculateApi2000NormalVenting(req);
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
      const saved = await psvCalcApi.saveApi2000NormalVenting(req);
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
      await recordActionsApi.submitApproval(
        'Api2000NormalVentingResult',
        info.id,
      );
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
        { key: 'normal_inbreathing_m3_h', label: '正常吸入（m³/h）', value: fmtNum(result.normal_inbreathing_m3_h) },
        { key: 'normal_outbreathing_m3_h', label: '正常呼出（m³/h）', value: fmtNum(result.normal_outbreathing_m3_h) },
        { key: 'thermal_inbreathing_m3_h', label: '热吸入 F34（m³/h）', value: fmtNum(result.thermal_inbreathing_m3_h) },
        { key: 'thermal_inbreathing_table_m3_h', label: '热吸入表值（m³/h）', value: fmtNum(result.thermal_inbreathing_table_m3_h) },
        { key: 'thermal_inbreathing_best_fit_m3_h', label: '热吸入最佳拟合（m³/h）', value: fmtNum(result.thermal_inbreathing_best_fit_m3_h) },
        { key: 'thermal_inbreathing_selected_m3_h', label: '热吸入选定值（m³/h）', value: fmtNum(result.thermal_inbreathing_selected_m3_h) },
        { key: 'thermal_outbreathing_m3_h', label: '热呼出 F36（m³/h）', value: fmtNum(result.thermal_outbreathing_m3_h) },
        { key: 'thermal_outbreathing_table_m3_h', label: '热呼出表值（m³/h）', value: fmtNum(result.thermal_outbreathing_table_m3_h) },
        { key: 'thermal_outbreathing_selected_m3_h', label: '热呼出选定值（m³/h）', value: fmtNum(result.thermal_outbreathing_selected_m3_h) },
        { key: 'total_normal_inbreathing_m3_h', label: '总正常吸入（m³/h）', value: fmtNum(result.total_normal_inbreathing_m3_h) },
        { key: 'total_normal_outbreathing_m3_h', label: '总正常呼出（m³/h）', value: fmtNum(result.total_normal_outbreathing_m3_h) },
      ]
    : [];

  return (
    <div data-testid="api2000-normal-venting-panel">
      {msgCtx}
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="api2000-normal-venting-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="api2000-normal-venting-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="api2000-normal-venting-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="api2000-normal-venting-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（API 2000 normal/thermal）" size="small">
            <Form layout="vertical">
              <Form.Item label="储罐容量（m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-normal-venting-tank-capacity"
                  value={form.tank_capacity_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ tank_capacity_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="最大液体流出（m³/h）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-normal-venting-outflow"
                  value={form.max_liquid_outflow_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ max_liquid_outflow_m3_h: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="最大液体流入（m³/h）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-normal-venting-inflow"
                  value={form.max_liquid_inflow_m3_h}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ max_liquid_inflow_m3_h: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="api2000-normal-venting-flash-point"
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
                  data-testid="api2000-normal-venting-thermal-in"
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
                  data-testid="api2000-normal-venting-thermal-out"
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
                  data-testid="api2000-normal-venting-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card
            title="结果"
            size="small"
            data-testid="api2000-normal-venting-result-card"
          >
            {error && (
              <Typography.Text
                type="danger"
                data-testid="api2000-normal-venting-error"
              >
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="总正常通风（m³/h）"
                      value={coerceNum(result.total_normal_venting_m3_h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="总正常吸入（m³/h）"
                      value={coerceNum(result.total_normal_inbreathing_m3_h)}
                      precision={1}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="总正常呼出（m³/h）"
                      value={coerceNum(result.total_normal_outbreathing_m3_h)}
                      precision={1}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag data-testid="api2000-normal-venting-basis">
                    通风控制侧：{result.total_normal_venting_basis}
                  </Tag>
                </div>
                <PsvKeyValueTable
                  rows={rows}
                  testId="api2000-normal-venting-values"
                />
                <PsvFormulaRef
                  testId="api2000-normal-venting-formula-ref"
                  value={result.formula_ref}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="api2000-normal-venting-saved-info"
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

      <Card title="历史记录" size="small" style={{ marginTop: 16 }}>
        {recordList.listError && (
          <Typography.Text type="danger">{recordList.listError}</Typography.Text>
        )}
        <PsvRecordsTable
          rows={recordList.records}
          loading={recordList.loading}
          testId="api2000-normal-venting-records-table"
          extraColumns={[
            { title: '总正常通风', dataIndex: 'total_normal_venting_m3_h', key: 'total_normal_venting_m3_h' },
          ]}
        />
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab 2 润湿面积
// ---------------------------------------------------------------------------

interface WettedFormState {
  tank_type: 'HORIZONTAL' | 'VERTICAL' | 'SPHERE';
  diameter_mm: number;
  shell_length_mm: number;
  elevation_mm: number;
  head_type:
    | 'FLAT'
    | 'SEMI_ELLIPSOIDAL'
    | 'TORISPHERICAL'
    | 'HEMISPHERICAL';
  base_exposed_pct: number;
}

const DEFAULT_WETTED_FORM: WettedFormState = {
  tank_type: 'HORIZONTAL',
  diameter_mm: 2400,
  shell_length_mm: 6000,
  elevation_mm: 0,
  head_type: 'FLAT',
  base_exposed_pct: 0,
};

export function WettedAreaPanel({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<Api2000WettedAreaResultResponse>(
    psvCalcApi.listApi2000WettedArea,
    effectiveProjectId,
    'WA',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<WettedFormState>(DEFAULT_WETTED_FORM);
  const [result, setResult] = useState<Api2000WettedAreaCalcResponse | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<WettedFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): Api2000WettedAreaRequest | null => {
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
      const r = await psvCalcApi.calculateApi2000WettedArea(req);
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
      const saved = await psvCalcApi.saveApi2000WettedArea(req);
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
      await recordActionsApi.submitApproval(
        'Api2000WettedAreaResult',
        info.id,
      );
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
        { key: 'shell_wetted_area_m2', label: '筒体润湿面积（m²）', value: fmtNum(result.shell_wetted_area_m2) },
        { key: 'head_wetted_area_m2', label: '封头润湿面积（m²）', value: fmtNum(result.head_wetted_area_m2) },
        { key: 'wetted_to_9140_m2', label: '液位至 9.14 m 润湿面积（m²）', value: fmtNum(result.wetted_to_9140_m2) },
        { key: 'total_75pct_m2', label: '75% 总量（m²）', value: fmtNum(result.total_75pct_m2) },
        { key: 'sphere_55pct_m2', label: '球罐 55%（m²）', value: fmtNum(result.sphere_55pct_m2) },
      ]
    : [];

  return (
    <div data-testid="api2000-wetted-area-panel">
      {msgCtx}
      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="api2000-wetted-area-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="api2000-wetted-area-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="api2000-wetted-area-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="api2000-wetted-area-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（API 2000 润湿面积）" size="small">
            <Form layout="vertical">
              <Form.Item label="储罐型式" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="api2000-wetted-area-tank-type"
                  value={form.tank_type}
                  options={TANK_TYPE_OPTIONS}
                  onChange={(v) => patch({ tank_type: v })}
                />
              </Form.Item>
              <Form.Item label="直径（mm）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-wetted-area-diameter"
                  value={form.diameter_mm}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ diameter_mm: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="筒体长度（mm）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-wetted-area-shell-length"
                  value={form.shell_length_mm}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ shell_length_mm: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="安装标高（mm）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-wetted-area-elevation"
                  value={form.elevation_mm}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ elevation_mm: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="封头型式" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="api2000-wetted-area-head-type"
                  value={form.head_type}
                  options={HEAD_TYPE_OPTIONS}
                  onChange={(v) => patch({ head_type: v })}
                />
              </Form.Item>
              <Form.Item label="底部暴露百分比（%）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-wetted-area-base-exposed"
                  value={form.base_exposed_pct}
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ base_exposed_pct: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined}
                label="位号（保存结果时必填，同一项目内唯一）"
                style={{ marginBottom: 4 }}
              >
                <Input
                  data-testid="api2000-wetted-area-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card
            title="结果"
            size="small"
            data-testid="api2000-wetted-area-result-card"
          >
            {error && (
              <Typography.Text
                type="danger"
                data-testid="api2000-wetted-area-error"
              >
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={12}>
                    <Statistic
                      title="润湿面积（m²）"
                      value={coerceNum(result.wetted_area_m2)}
                      precision={3}
                    />
                  </Col>
                  <Col span={12}>
                    <Statistic title="计算方法" value={result.method} />
                  </Col>
                </Row>
                <PsvKeyValueTable rows={rows} testId="api2000-wetted-area-values" />
                <PsvFormulaRef
                  testId="api2000-wetted-area-formula-ref"
                  value={result.formula_ref}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="api2000-wetted-area-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写储罐几何后点击「计算」。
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
          testId="api2000-wetted-area-records-table"
          extraColumns={[
            { title: '润湿面积 m²', dataIndex: 'wetted_area_m2', key: 'wetted_area_m2' },
          ]}
        />
      </Card>
    </div>
  );
}
