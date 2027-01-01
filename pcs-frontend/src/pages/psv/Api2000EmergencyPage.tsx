/**
 * PSV API 2000 紧急泄放页。
 *
 * - POST /api/v1/psv/api2000-emergency/calculate|results
 * - GET  /api/v1/psv/api2000-emergency/results?project_id=
 * 润湿面积来源二选一：手填 m² 或几何块（由后端先算润湿面积再算泄放）。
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
  Radio,
  Row,
  Select,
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
  Api2000EmergencyCalcResponse,
  Api2000EmergencyRequest,
  Api2000EmergencyResultResponse,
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

const SCENARIO_OPTIONS = [
  { value: 'NORMAL', label: 'NORMAL' },
  { value: 'EMERGENCY', label: 'EMERGENCY' },
  { value: 'FIRE', label: 'FIRE' },
  { value: 'VACUUM', label: 'VACUUM' },
];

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

type WettedSource = 'manual' | 'geometry';

interface FormState {
  tank_volume_m3: number;
  design_pressure_kpa: number;
  vacuum_pressure_kpa: number;
  scenario: 'NORMAL' | 'EMERGENCY' | 'FIRE' | 'VACUUM';
  environment_factor: number;
  imperial_units: boolean;
  fire_heat_input_w: number | null;
  latent_heat_kj_kg: number | null;
  relieving_temp_c: number | null;
  molecular_weight_g_mol: number | null;
  wetted_source: WettedSource;
  relief_wetted_area_m2: number | null;
  tank_type: 'HORIZONTAL' | 'VERTICAL' | 'SPHERE';
  diameter_mm: number;
  shell_length_mm: number;
  elevation_mm: number;
  head_type: 'FLAT' | 'SEMI_ELLIPSOIDAL' | 'TORISPHERICAL' | 'HEMISPHERICAL';
  base_exposed_pct: number;
}

const DEFAULT_FORM: FormState = {
  tank_volume_m3: 100,
  design_pressure_kpa: 10,
  vacuum_pressure_kpa: 0.5,
  scenario: 'FIRE',
  environment_factor: 1.0,
  imperial_units: false,
  fire_heat_input_w: null,
  latent_heat_kj_kg: null,
  relieving_temp_c: null,
  molecular_weight_g_mol: null,
  wetted_source: 'manual',
  relief_wetted_area_m2: 10,
  tank_type: 'HORIZONTAL',
  diameter_mm: 2400,
  shell_length_mm: 6000,
  elevation_mm: 0,
  head_type: 'FLAT',
  base_exposed_pct: 0,
};

export function Api2000EmergencyPage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<Api2000EmergencyResultResponse>(
    psvCalcApi.listApi2000Emergency,
    effectiveProjectId,
    'AE',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [result, setResult] = useState<Api2000EmergencyCalcResponse | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<FormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): Api2000EmergencyRequest | null => {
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
    if (form.wetted_source === 'manual' && form.relief_wetted_area_m2 == null) {
      setError('请填写润湿面积（m²）或改用几何块计算');
      return null;
    }
    const useGeometry = form.wetted_source === 'geometry';
    return {
      project_id: effectiveProjectId,
      workspace_id: effectiveWorkspaceId,
      tag_number: tag,
      sign_status: 'DRAFT',
      tank_volume_m3: form.tank_volume_m3,
      relief_wetted_area_m2: useGeometry
        ? null
        : form.relief_wetted_area_m2,
      design_pressure_kpa: form.design_pressure_kpa,
      vacuum_pressure_kpa: form.vacuum_pressure_kpa,
      fire_heat_input_w: form.fire_heat_input_w,
      environment_factor: form.environment_factor,
      scenario: form.scenario,
      imperial_units: form.imperial_units,
      latent_heat_kj_kg: form.latent_heat_kj_kg,
      relieving_temp_c: form.relieving_temp_c,
      molecular_weight_g_mol: form.molecular_weight_g_mol,
      wetted_area: useGeometry
        ? {
            tank_type: form.tank_type,
            diameter_mm: form.diameter_mm,
            shell_length_mm: form.shell_length_mm,
            elevation_mm: form.elevation_mm,
            head_type: form.head_type,
            base_exposed_pct: form.base_exposed_pct,
          }
        : null,
    };
  };

  const handleCalculate = async () => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await psvCalcApi.calculateApi2000Emergency(req);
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
      const saved = await psvCalcApi.saveApi2000Emergency(req);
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
      await recordActionsApi.submitApproval('Api2000EmergencyResult', info.id);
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
        { key: 'required_relief_rate_w', label: '所需泄放量（W）', value: fmtNum(result.required_relief_rate_w) },
        { key: 'required_relief_rate_m3_h', label: '所需泄放体积流量（m³/h）', value: fmtNum(result.required_relief_rate_m3_h) },
        { key: 'air_equivalent_nm3_h', label: '空气当量（Nm³/h）', value: fmtNum(result.air_equivalent_nm3_h) },
        { key: 'scenario_used', label: '实际工况', value: result.scenario_used },
        { key: 'formula_used', label: '实际公式', value: result.formula_used },
        { key: 'wetted_area_m2', label: '几何块润湿面积（m²）', value: fmtNum(result.wetted_area_m2) },
        { key: 'shell_wetted_area_m2', label: '筒体润湿面积（m²）', value: fmtNum(result.shell_wetted_area_m2) },
        { key: 'head_wetted_area_m2', label: '封头润湿面积（m²）', value: fmtNum(result.head_wetted_area_m2) },
        { key: 'wetted_to_9140_m2', label: '液位至 9.14 m 润湿面积（m²）', value: fmtNum(result.wetted_to_9140_m2) },
        { key: 'total_75pct_m2', label: '75% 总量（m²）', value: fmtNum(result.total_75pct_m2) },
        { key: 'sphere_55pct_m2', label: '球罐 55%（m²）', value: fmtNum(result.sphere_55pct_m2) },
        { key: 'wetted_area_method', label: '润湿面积方法', value: result.wetted_area_method ?? '—' },
      ]
    : [];

  return (
    <div data-testid="api2000-emergency-page">
      {msgCtx}
      <PageHeader
        title="PSV API 2000 紧急泄放"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="api2000-emergency-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="api2000-emergency-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="api2000-emergency-submit-review"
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
                data-testid="api2000-emergency-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（API 2000 紧急泄放）" size="small">
            <Form layout="vertical">
              <Form.Item label="储罐容积（m³）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-tank-volume"
                  value={form.tank_volume_m3}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ tank_volume_m3: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="设计压力（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-design-pressure"
                  value={form.design_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ design_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="真空压力（kPa，正值）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-vacuum-pressure"
                  value={form.vacuum_pressure_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ vacuum_pressure_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="工况" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="api2000-emergency-scenario"
                  value={form.scenario}
                  options={SCENARIO_OPTIONS}
                  onChange={(v) => patch({ scenario: v })}
                />
              </Form.Item>
              <Form.Item label="环境系数 F" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-environment-factor"
                  value={form.environment_factor}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ environment_factor: v ?? 1 })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="api2000-emergency-imperial-units"
                  checked={form.imperial_units}
                  onChange={(e) => patch({ imperial_units: e.target.checked })}
                >
                  输出英制换算
                </Checkbox>
              </Form.Item>
              <Form.Item label="火灾热输入（W，可选）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-fire-heat-input"
                  value={form.fire_heat_input_w}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_heat_input_w: v ?? null })}
                />
              </Form.Item>
              <Form.Item label="汽化潜热（kJ/kg，可选）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-latent-heat"
                  value={form.latent_heat_kj_kg}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ latent_heat_kj_kg: v ?? null })}
                />
              </Form.Item>
              <Form.Item label="泄放温度（°C，可选）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-relieving-temp"
                  value={form.relieving_temp_c}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ relieving_temp_c: v ?? null })}
                />
              </Form.Item>
              <Form.Item label="分子量（g/mol，可选）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="api2000-emergency-molecular-weight"
                  value={form.molecular_weight_g_mol}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ molecular_weight_g_mol: v ?? null })}
                />
              </Form.Item>

              <Form.Item label="润湿面积来源" style={{ marginBottom: 8 }}>
                <Radio.Group
                  data-testid="api2000-emergency-wetted-source"
                  value={form.wetted_source}
                  onChange={(e) => patch({ wetted_source: e.target.value })}
                  optionType="button"
                  buttonStyle="solid"
                  options={[
                    { value: 'manual', label: '手填 m²' },
                    { value: 'geometry', label: '几何块计算' },
                  ]}
                />
              </Form.Item>
              {form.wetted_source === 'manual' ? (
                <Form.Item
                  label="润湿面积（m²）"
                  required
                  style={{ marginBottom: 8 }}
                >
                  <InputNumber
                    data-testid="api2000-emergency-wetted-area"
                    value={form.relief_wetted_area_m2}
                    min={0}
                    style={{ width: '100%' }}
                    onChange={(v) =>
                      patch({ relief_wetted_area_m2: v ?? null })
                    }
                  />
                </Form.Item>
              ) : (
                <>
                  <Form.Item label="储罐型式" style={{ marginBottom: 8 }}>
                    <Select
                      data-testid="api2000-emergency-tank-type"
                      value={form.tank_type}
                      options={TANK_TYPE_OPTIONS}
                      onChange={(v) => patch({ tank_type: v })}
                    />
                  </Form.Item>
                  <Form.Item label="直径（mm）" style={{ marginBottom: 8 }}>
                    <InputNumber
                      data-testid="api2000-emergency-diameter"
                      value={form.diameter_mm}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => patch({ diameter_mm: v ?? 0 })}
                    />
                  </Form.Item>
                  <Form.Item label="筒体长度（mm）" style={{ marginBottom: 8 }}>
                    <InputNumber
                      data-testid="api2000-emergency-shell-length"
                      value={form.shell_length_mm}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => patch({ shell_length_mm: v ?? 0 })}
                    />
                  </Form.Item>
                  <Form.Item label="安装标高（mm）" style={{ marginBottom: 8 }}>
                    <InputNumber
                      data-testid="api2000-emergency-elevation"
                      value={form.elevation_mm}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => patch({ elevation_mm: v ?? 0 })}
                    />
                  </Form.Item>
                  <Form.Item label="封头型式" style={{ marginBottom: 8 }}>
                    <Select
                      data-testid="api2000-emergency-head-type"
                      value={form.head_type}
                      options={HEAD_TYPE_OPTIONS}
                      onChange={(v) => patch({ head_type: v })}
                    />
                  </Form.Item>
                  <Form.Item label="底部暴露百分比（%）" style={{ marginBottom: 8 }}>
                    <InputNumber
                      data-testid="api2000-emergency-base-exposed"
                      value={form.base_exposed_pct}
                      min={0}
                      max={100}
                      style={{ width: '100%' }}
                      onChange={(v) => patch({ base_exposed_pct: v ?? 0 })}
                    />
                  </Form.Item>
                </>
              )}
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined}
                label="位号（保存结果时必填，同一项目内唯一）"
                style={{ marginBottom: 4 }}
              >
                <Input
                  data-testid="api2000-emergency-tag"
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
            data-testid="api2000-emergency-result-card"
          >
            {error && (
              <Typography.Text
                type="danger"
                data-testid="api2000-emergency-error"
              >
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="所需泄放量（W）"
                      value={coerceNum(result.required_relief_rate_w)}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="所需体积流量（m³/h）"
                      value={coerceNum(result.required_relief_rate_m3_h)}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="空气当量（Nm³/h）"
                      value={coerceNum(result.air_equivalent_nm3_h)}
                      precision={2}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag data-testid="api2000-emergency-scenario-used">
                    工况：{result.scenario_used}
                  </Tag>
                  <Tag data-testid="api2000-emergency-formula-used">
                    公式：{result.formula_used}
                  </Tag>
                </div>
                <PsvKeyValueTable
                  rows={rows}
                  testId="api2000-emergency-values"
                />
                <PsvFormulaRef
                  testId="api2000-emergency-relief-formula-ref"
                  value={result.relief_formula_ref}
                />
                <PsvFormulaRef
                  testId="api2000-emergency-wetted-area-formula-ref"
                  value={result.wetted_area_formula_ref}
                />
                <PsvFormulaRef
                  testId="api2000-emergency-imperial-conversion"
                  value={result.imperial_conversion}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="api2000-emergency-saved-info"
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
          testId="api2000-emergency-records-table"
          extraColumns={[
            { title: '所需泄放量 W', dataIndex: 'required_relief_rate_w', key: 'required_relief_rate_w' },
            { title: '工况', dataIndex: 'scenario_used', key: 'scenario_used' },
          ]}
        />
      </Card>
    </div>
  );
}

export default Api2000EmergencyPage;
