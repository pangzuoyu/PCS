/**
 * 三相分离器计算页（SEP_EQUIP）。
 *
 * - POST /api/v1/sep-equip/three-phase-separator/calculate（200 只算）
 * - POST /api/v1/sep-equip/three-phase-separator/results（201 落库）
 * - GET  /api/v1/sep-equip/three-phase-separator/results?project_id=（列表）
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
  Table,
  Tag,
  Typography,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';

import { PageHeader } from '../../components/common/PageHeader';
import { batchCCalcApi } from '../../api/batchCCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  InstrumentSpacingRowResponse,
  ThreePhaseSeparatorCalcResponse,
  ThreePhaseSeparatorRequest,
  ThreePhaseSeparatorResultResponse,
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
  vessel_shape: 'VERTICAL' | 'HORIZONTAL' | 'SPHERICAL';
  diameter_m: number;
  length_m: number;
  head_type: 'HEMISPHERICAL' | '2:1_ELLIPTICAL' | 'TORISPHERICAL' | 'FLAT';
  oil_mass_rate_kg_d: number;
  water_mass_rate_kg_d: number;
  gas_mass_rate_kg_d: number;
  oil_density_kg_m3: number;
  water_density_kg_m3: number;
  gas_density_kg_m3: number;
  weir_height_m: number;
  oil_water_interface_target_m: number;
  imperial_units: boolean;
  weir_distance_from_outlet_m: number;
  slug_volume_m3: number;
}

const DEFAULT_FORM: FormState = {
  vessel_shape: 'HORIZONTAL',
  diameter_m: 3.0,
  length_m: 8.0,
  head_type: '2:1_ELLIPTICAL',
  oil_mass_rate_kg_d: 100000,
  water_mass_rate_kg_d: 50000,
  gas_mass_rate_kg_d: 20000,
  oil_density_kg_m3: 850,
  water_density_kg_m3: 1000,
  gas_density_kg_m3: 20,
  weir_height_m: 0.8,
  oil_water_interface_target_m: 0.4,
  imperial_units: false,
  weir_distance_from_outlet_m: 0,
  slug_volume_m3: 0,
};

const SHAPE_OPTIONS = [
  { value: 'VERTICAL', label: 'VERTICAL（立式）' },
  { value: 'HORIZONTAL', label: 'HORIZONTAL（卧式）' },
  { value: 'SPHERICAL', label: 'SPHERICAL（球形）' },
];

const HEAD_OPTIONS = [
  { value: 'HEMISPHERICAL', label: 'HEMISPHERICAL（半球）' },
  { value: '2:1_ELLIPTICAL', label: '2:1_ELLIPTICAL（2:1 椭圆）' },
  { value: 'TORISPHERICAL', label: 'TORISPHERICAL（碟形）' },
  { value: 'FLAT', label: 'FLAT（平封头）' },
];

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

export function ThreePhaseSeparatorPage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<ThreePhaseSeparatorResultResponse>(
    batchCCalcApi.listThreePhaseSeparator,
    effectiveProjectId,
    'TPS',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [result, setResult] = useState<ThreePhaseSeparatorCalcResponse | null>(null);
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

  const buildRequest = (): ThreePhaseSeparatorRequest | null => {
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
      const r = await batchCCalcApi.calculateThreePhaseSeparator(req);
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
      const saved = await batchCCalcApi.saveThreePhaseSeparator(req);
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
        'ThreePhaseSeparatorResult',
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
        { key: 'oil_vol_rate_m3_d', label: '油体积流量（m³/d）', value: fmtNum(result.oil_vol_rate_m3_d) },
        { key: 'water_vol_rate_m3_d', label: '水体积流量（m³/d）', value: fmtNum(result.water_vol_rate_m3_d) },
        { key: 'gas_vol_rate_m3_d', label: '气体积流量（m³/d）', value: fmtNum(result.gas_vol_rate_m3_d) },
        { key: 'oil_water_interface_m', label: '油水界面（m）', value: fmtNum(result.oil_water_interface_m) },
        { key: 'weir_height_required_m', label: '所需堰高（m）', value: fmtNum(result.weir_height_required_m) },
        { key: 'liquid_residence_time_min', label: '液相停留时间（min）', value: fmtNum(result.liquid_residence_time_min) },
        { key: 'gas_residence_time_s', label: '气相停留时间（s）', value: fmtNum(result.gas_residence_time_s) },
        { key: 'total_volume_m3', label: '总容积（m³）', value: fmtNum(result.total_volume_m3) },
        { key: 'oil_residence_time_min', label: '油相停留时间（min）', value: fmtNum(result.oil_residence_time_min) },
        { key: 'water_residence_time_min', label: '水相停留时间（min）', value: fmtNum(result.water_residence_time_min) },
        { key: 'souders_brown_vmax_m_s', label: 'Souders-Brown 最大气速（m/s）', value: fmtNum(result.souders_brown_vmax_m_s) },
        { key: 'gas_csa_min_m2', label: '气相最小截面积（m²）', value: fmtNum(result.gas_csa_min_m2) },
        { key: 'gas_csa_actual_m2', label: '气相实际截面积（m²）', value: fmtNum(result.gas_csa_actual_m2) },
        { key: 'nozzle_inlet_min_id_m', label: '入口接管最小内径（m）', value: fmtNum(result.nozzle_inlet_min_id_m) },
        { key: 'nozzle_vapour_outlet_min_id_m', label: '气相出口接管最小内径（m）', value: fmtNum(result.nozzle_vapour_outlet_min_id_m) },
        { key: 'nozzle_oil_outlet_min_id_m', label: '油出口接管最小内径（m）', value: fmtNum(result.nozzle_oil_outlet_min_id_m) },
        { key: 'nozzle_water_outlet_min_id_m', label: '水出口接管最小内径（m）', value: fmtNum(result.nozzle_water_outlet_min_id_m) },
        { key: 'slug_percent_of_control_volume', label: '段塞占控制容积（%）', value: fmtNum(result.slug_percent_of_control_volume) },
      ]
    : [];

  const spacingColumns: ColumnsType<InstrumentSpacingRowResponse> = [
    { title: '区段', dataIndex: 'segment', key: 'segment' },
    { title: '相态', dataIndex: 'phase', key: 'phase' },
    { title: '要求控制时间（min）', dataIndex: 'required_control_time_min', key: 'required_control_time_min', render: (v) => fmtNum(v) },
    { title: '最小控制高度（m）', dataIndex: 'min_control_height_m', key: 'min_control_height_m', render: (v) => fmtNum(v) },
    { title: '计算控制高度（m）', dataIndex: 'calc_control_height_m', key: 'calc_control_height_m', render: (v) => fmtNum(v) },
    { title: '累积高度（m）', dataIndex: 'cumulative_height_m', key: 'cumulative_height_m', render: (v) => fmtNum(v) },
    { title: '控制体积（m³）', dataIndex: 'control_volume_m3', key: 'control_volume_m3', render: (v) => fmtNum(v) },
    { title: '计算停留时间（min）', dataIndex: 'calc_residence_time_min', key: 'calc_residence_time_min', render: (v) => fmtNum(v) },
    { title: '差值（min）', dataIndex: 'diff_min', key: 'diff_min', render: (v) => fmtNum(v) },
  ];

  return (
    <div data-testid="three-phase-separator-page">
      {msgCtx}
      <PageHeader
        title="三相分离器计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="three-phase-separator-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="three-phase-separator-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="three-phase-separator-submit-review"
              onClick={() => void handleSubmitReview()}
              loading={submitting}
              disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
                data-testid="three-phase-separator-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（三相分离器）" size="small">
            <Form layout="vertical">
              <Form.Item label="容器型式" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="three-phase-separator-shape"
                  value={form.vessel_shape}
                  options={SHAPE_OPTIONS}
                  onChange={(v) => patch({ vessel_shape: v as FormState['vessel_shape'] })}
                />
              </Form.Item>
              <Form.Item label="直径（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-diameter"
                  value={form.diameter_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ diameter_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="长度（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-length"
                  value={form.length_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ length_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="封头类型" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="three-phase-separator-head"
                  value={form.head_type}
                  options={HEAD_OPTIONS}
                  onChange={(v) => patch({ head_type: v as FormState['head_type'] })}
                />
              </Form.Item>
              <Form.Item label="油质量流量（kg/d）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-oil-rate"
                  value={form.oil_mass_rate_kg_d}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ oil_mass_rate_kg_d: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="水质量流量（kg/d）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-water-rate"
                  value={form.water_mass_rate_kg_d}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ water_mass_rate_kg_d: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="气质量流量（kg/d）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-gas-rate"
                  value={form.gas_mass_rate_kg_d}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ gas_mass_rate_kg_d: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="油密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-oil-density"
                  value={form.oil_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ oil_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="水密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-water-density"
                  value={form.water_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ water_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="气密度（kg/m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-gas-density"
                  value={form.gas_density_kg_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ gas_density_kg_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="堰高（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-weir-height"
                  value={form.weir_height_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ weir_height_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="油水界面目标（m）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-interface"
                  value={form.oil_water_interface_target_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ oil_water_interface_target_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="堰距出口（m）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-weir-distance"
                  value={form.weir_distance_from_outlet_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ weir_distance_from_outlet_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="段塞体积（m³）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="three-phase-separator-slug"
                  value={form.slug_volume_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ slug_volume_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="three-phase-separator-imperial"
                  checked={form.imperial_units}
                  onChange={(e) => patch({ imperial_units: e.target.checked })}
                >
                  输出英制双单位
                </Checkbox>
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="three-phase-separator-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="three-phase-separator-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="three-phase-separator-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="液相停留时间（min）"
                      value={coerceNum(result.liquid_residence_time_min)}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="气相停留时间（s）"
                      value={coerceNum(result.gas_residence_time_s)}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="总容积（m³）"
                      value={coerceNum(result.total_volume_m3)}
                      precision={3}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag
                    color={result.is_residence_time_ok ? 'success' : 'warning'}
                    data-testid="three-phase-separator-residence-ok"
                  >
                    {result.is_residence_time_ok ? '停留时间满足' : '停留时间不足'}
                  </Tag>
                  {result.gas_flow_warnings.map((w) => (
                    <Tag key={w} color="warning">
                      {w}
                    </Tag>
                  ))}
                </div>
                <PsvKeyValueTable rows={rows} testId="three-phase-separator-values" />
                <div data-testid="three-phase-separator-spacing-table" style={{ marginTop: 12 }}>
                  <Typography.Text strong>仪表间距表</Typography.Text>
                  <Table<InstrumentSpacingRowResponse>
                    size="small"
                    rowKey={(r) => `${r.segment}-${r.phase}`}
                    pagination={false}
                    dataSource={result.instrument_spacing}
                    columns={spacingColumns}
                  />
                </div>
                <PsvFormulaRef
                  testId="three-phase-separator-formula-ref"
                  value={result.formula_ref}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="three-phase-separator-saved-info"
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
          testId="three-phase-separator-records-table"
          extraColumns={[
            { title: '液相停留（min）', dataIndex: 'liquid_residence_time_min', key: 'liquid_residence_time_min' },
            { title: '总容积（m³）', dataIndex: 'total_volume_m3', key: 'total_volume_m3' },
          ]}
        />
      </Card>
    </div>
  );
}

export default ThreePhaseSeparatorPage;
