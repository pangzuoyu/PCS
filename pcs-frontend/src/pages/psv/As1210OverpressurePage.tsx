/**
 * PSV AS 1210/1797 超压页（sizing + 火灾工况 + 容量口径三选一）。
 *
 * - POST /api/v1/psv/as1210-overpressure/calculate|results
 * - GET  /api/v1/psv/as1210-overpressure/results?project_id=
 */
import { useState } from 'react';
import {
  Button,
  Card,
  Checkbox,
  Col,
  Divider,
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
  As1210OverpressureCalcResponse,
  As1210OverpressureRequest,
  As1210OverpressureResultResponse,
  CapacityBasis,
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

const CV_FAILURE_OPTIONS = [
  { value: 'AIR_FAIL', label: 'AIR_FAIL（气源失效）' },
  { value: 'SIGNAL_FAIL', label: 'SIGNAL_FAIL（信号失效）' },
  { value: 'POWER_FAIL', label: 'POWER_FAIL（电源失效）' },
];

const SCENARIO_OPTIONS = [
  { value: 'TUBE_RUPTURE', label: 'TUBE_RUPTURE（管破裂）' },
  { value: 'CONTROL_VALVE_FAILURE', label: 'CONTROL_VALVE_FAILURE（控制阀失效）' },
  { value: 'FIRE_CASE', label: 'FIRE_CASE（火灾工况）' },
];

const FIRE_STANDARD_OPTIONS = [
  { value: 'API_521', label: 'API 521' },
  { value: 'AS_1210', label: 'AS 1210' },
  { value: 'Jet fire', label: 'Jet fire' },
];

const CAPACITY_BASIS_OPTIONS: Array<{ value: CapacityBasis; label: string }> = [
  { value: 'relief_sizing', label: '取 sizing 容量' },
  { value: 'fire_case', label: '取 fire_case 容量' },
  { value: 'max', label: '取两者较大值' },
];

interface FormState {
  // sizing
  relief_mawp_kpa: number;
  relief_tube_rupture_mass_kg_s: number;
  relief_control_valve_failure_mode: 'AIR_FAIL' | 'SIGNAL_FAIL' | 'POWER_FAIL';
  relief_fire_case_wetted_area_m2: number;
  relief_as1210_pressure_factor: number;
  relief_scenario: 'TUBE_RUPTURE' | 'CONTROL_VALVE_FAILURE' | 'FIRE_CASE';
  relief_environment_factor: number;
  relief_delta_h_vap_kj_kg: number;
  relief_use_xls_convention: boolean;
  relief_fire_case_coefficient: number;
  relief_fire_case_exponent: number;
  relief_fire_case_standard: 'API_521' | 'AS_1210' | 'Jet fire';
  relief_imperial_units: boolean;
  // fire case
  fire_wetted_area_m2: number;
  fire_latent_heat_kj_kg: number;
  fire_environment_factor_F: number;
  fire_case_standard: 'API_521' | 'AS_1210' | 'Jet fire';
  fire_m_gas_stored_kg: number;
  fire_c_w_kj_per_m3_k: number;
  fire_t_wall_m: number;
  fire_t_o_k: number;
  fire_t_r_k: number;
  fire_m_p_prime_kg_s: number;
  // 口径
  capacity_basis: CapacityBasis;
}

const DEFAULT_FORM: FormState = {
  relief_mawp_kpa: 1000,
  relief_tube_rupture_mass_kg_s: 0.5,
  relief_control_valve_failure_mode: 'AIR_FAIL',
  relief_fire_case_wetted_area_m2: 100,
  relief_as1210_pressure_factor: 1.1,
  relief_scenario: 'FIRE_CASE',
  relief_environment_factor: 1.0,
  relief_delta_h_vap_kj_kg: 2260,
  relief_use_xls_convention: false,
  relief_fire_case_coefficient: 43192,
  relief_fire_case_exponent: 0.82,
  relief_fire_case_standard: 'API_521',
  relief_imperial_units: false,
  fire_wetted_area_m2: 0,
  fire_latent_heat_kj_kg: 0,
  fire_environment_factor_F: 1,
  fire_case_standard: 'API_521',
  fire_m_gas_stored_kg: 0,
  fire_c_w_kj_per_m3_k: 0,
  fire_t_wall_m: 0,
  fire_t_o_k: 0,
  fire_t_r_k: 0,
  fire_m_p_prime_kg_s: 0,
  capacity_basis: 'max',
};

export function As1210OverpressurePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<As1210OverpressureResultResponse>(
    psvCalcApi.listAs1210Overpressure,
    effectiveProjectId,
    'AS',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [result, setResult] =
    useState<As1210OverpressureCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<FormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): As1210OverpressureRequest | null => {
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
      const r = await psvCalcApi.calculateAs1210Overpressure(req);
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
      const saved = await psvCalcApi.saveAs1210Overpressure(req);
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
        'As1210OverpressureResult',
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
        { key: 'selected_capacity_kg_s', label: '所选泄放容量（kg/s）', value: fmtNum(result.selected_capacity_kg_s) },
        { key: 'capacity_basis', label: '容量口径', value: result.capacity_basis },
        { key: 'relief_required_relief_capacity_kg_s', label: 'sizing 所需泄放容量（kg/s）', value: fmtNum(result.relief_required_relief_capacity_kg_s) },
        { key: 'relief_required_set_pressure_kpa', label: '设定压力（kPa）', value: fmtNum(result.relief_required_set_pressure_kpa) },
        { key: 'fire_case_required_mass_flow_kg_s', label: 'fire_case 所需质量流量（kg/s）', value: fmtNum(result.fire_case_required_mass_flow_kg_s) },
        { key: 'relief_as_standard', label: '适用标准条款', value: result.relief_as_standard },
        { key: 'relief_pressure_factor', label: '实际压力因子', value: fmtNum(result.relief_pressure_factor) },
      ]
    : [];

  const basisLabel =
    CAPACITY_BASIS_OPTIONS.find((o) => o.value === result?.capacity_basis)
      ?.label ?? result?.capacity_basis ?? '';

  return (
    <div data-testid="as1210-overpressure-page">
      {msgCtx}
      <PageHeader
        title="PSV AS 1210/1797 超压"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="as1210-overpressure-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="as1210-overpressure-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo) || submitting}
            >
              保存
            </Button>
            <Button
              data-testid="as1210-overpressure-submit-review"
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
                data-testid="as1210-overpressure-save-status"
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（AS 1210/1797 超压）" size="small">
            <Form layout="vertical">
              <Divider orientation="left" style={{ margin: '4px 0 8px' }}>
                Sizing 入参
              </Divider>
              <Form.Item label="MAWP（kPa）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-mawp"
                  value={form.relief_mawp_kpa}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ relief_mawp_kpa: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="管破裂泄放质量流量（kg/s）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-tube-rupture"
                  value={form.relief_tube_rupture_mass_kg_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_tube_rupture_mass_kg_s: v ?? 0 })
                  }
                />
              </Form.Item>
              <Form.Item label="控制阀失效模式" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as1210-cv-failure-mode"
                  value={form.relief_control_valve_failure_mode}
                  options={CV_FAILURE_OPTIONS}
                  onChange={(v) =>
                    patch({ relief_control_valve_failure_mode: v })
                  }
                />
              </Form.Item>
              <Form.Item label="火灾工况润湿面积（m²，sizing）" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire-wetted-area"
                  value={form.relief_fire_case_wetted_area_m2}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_fire_case_wetted_area_m2: v ?? 0 })
                  }
                />
              </Form.Item>
              <Form.Item label="AS 1210 压力因子" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-pressure-factor"
                  value={form.relief_as1210_pressure_factor}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_as1210_pressure_factor: v ?? 0 })
                  }
                />
              </Form.Item>
              <Form.Item label="sizing 工况" required style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as1210-scenario"
                  value={form.relief_scenario}
                  options={SCENARIO_OPTIONS}
                  onChange={(v) => patch({ relief_scenario: v })}
                />
              </Form.Item>
              <Form.Item label="sizing 环境系数" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-env-factor"
                  value={form.relief_environment_factor}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_environment_factor: v ?? 1 })
                  }
                />
              </Form.Item>
              <Form.Item label="sizing 汽化潜热（kJ/kg）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-delta-h-vap"
                  value={form.relief_delta_h_vap_kj_kg}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_delta_h_vap_kj_kg: v ?? 2260 })
                  }
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="as1210-use-xls-convention"
                  checked={form.relief_use_xls_convention}
                  onChange={(e) =>
                    patch({ relief_use_xls_convention: e.target.checked })
                  }
                >
                  XLS 约定
                </Checkbox>
              </Form.Item>
              <Form.Item label="sizing 火况系数" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire-coefficient"
                  value={form.relief_fire_case_coefficient}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_fire_case_coefficient: v ?? 43192 })
                  }
                />
              </Form.Item>
              <Form.Item label="sizing 火况指数" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire-exponent"
                  value={form.relief_fire_case_exponent}
                  min={0}
                  step={0.01}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ relief_fire_case_exponent: v ?? 0.82 })
                  }
                />
              </Form.Item>
              <Form.Item label="sizing 火况标准" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as1210-fire-case-standard"
                  value={form.relief_fire_case_standard}
                  options={FIRE_STANDARD_OPTIONS}
                  onChange={(v) => patch({ relief_fire_case_standard: v })}
                />
              </Form.Item>
              <Form.Item style={{ marginBottom: 8 }}>
                <Checkbox
                  data-testid="as1210-imperial-units"
                  checked={form.relief_imperial_units}
                  onChange={(e) =>
                    patch({ relief_imperial_units: e.target.checked })
                  }
                >
                  输出英制换算
                </Checkbox>
              </Form.Item>

              <Divider orientation="left" style={{ margin: '4px 0 8px' }}>
                火灾工况入参
              </Divider>
              <Form.Item label="火况润湿面积（m²）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-wetted-area"
                  value={form.fire_wetted_area_m2}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_wetted_area_m2: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="火况汽化潜热（kJ/kg）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-latent-heat"
                  value={form.fire_latent_heat_kj_kg}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_latent_heat_kj_kg: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="火况环境系数 F" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-env-factor"
                  value={form.fire_environment_factor_F}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) =>
                    patch({ fire_environment_factor_F: v ?? 1 })
                  }
                />
              </Form.Item>
              <Form.Item label="火况标准" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="as1210-fire2-standard"
                  value={form.fire_case_standard}
                  options={FIRE_STANDARD_OPTIONS}
                  onChange={(v) => patch({ fire_case_standard: v })}
                />
              </Form.Item>
              <Form.Item label="气体储罐质量（kg）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-m-gas"
                  value={form.fire_m_gas_stored_kg}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_m_gas_stored_kg: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="壁面体积热容 c_w（kJ/(m³·K)）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-c-w"
                  value={form.fire_c_w_kj_per_m3_k}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_c_w_kj_per_m3_k: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="壁厚 t_wall（m）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-t-wall"
                  value={form.fire_t_wall_m}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_t_wall_m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="设计温度 T_o（K）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-t-o"
                  value={form.fire_t_o_k}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_t_o_k: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="泄放温度 T_r（K）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-t-r"
                  value={form.fire_t_r_k}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_t_r_k: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="其他泄放流量 m_p'（kg/s）" style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="as1210-fire2-m-p-prime"
                  value={form.fire_m_p_prime_kg_s}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ fire_m_p_prime_kg_s: v ?? 0 })}
                />
              </Form.Item>

              <Divider orientation="left" style={{ margin: '4px 0 8px' }}>
                容量口径
              </Divider>
              <Form.Item style={{ marginBottom: 8 }}>
                <Radio.Group
                  data-testid="as1210-capacity-basis"
                  value={form.capacity_basis}
                  onChange={(e) => patch({ capacity_basis: e.target.value })}
                  optionType="button"
                  buttonStyle="solid"
                  options={CAPACITY_BASIS_OPTIONS}
                />
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined}
                label="位号（保存结果时必填，同一项目内唯一）"
                style={{ marginBottom: 4 }}
              >
                <Input
                  data-testid="as1210-tag"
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
            data-testid="as1210-overpressure-result-card"
          >
            {error && (
              <Typography.Text
                type="danger"
                data-testid="as1210-overpressure-error"
              >
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="所选泄放容量（kg/s）"
                      value={coerceNum(result.selected_capacity_kg_s)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="sizing 容量（kg/s）"
                      value={coerceNum(result.relief_required_relief_capacity_kg_s)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="fire_case 流量（kg/s）"
                      value={coerceNum(result.fire_case_required_mass_flow_kg_s)}
                      precision={4}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12 }}>
                  <Tag
                    color="blue"
                    data-testid="as1210-capacity-basis-used"
                  >
                    容量口径：{basisLabel}
                  </Tag>
                </div>
                <PsvKeyValueTable
                  rows={rows}
                  testId="as1210-overpressure-values"
                />
                <PsvFormulaRef
                  testId="as1210-relief-formula-ref"
                  value={result.relief_formula_ref}
                />
                <PsvFormulaRef
                  testId="as1210-fire-case-formula-ref"
                  value={result.fire_case_formula_ref}
                />
                <PsvFormulaRef
                  testId="as1210-imperial-conversion"
                  value={result.relief_imperial_conversion}
                />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="as1210-overpressure-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写条件并选择容量口径后点击「计算」。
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
          testId="as1210-overpressure-records-table"
          extraColumns={[
            { title: '所选容量 kg/s', dataIndex: 'selected_capacity_kg_s', key: 'selected_capacity_kg_s' },
            { title: '口径', dataIndex: 'capacity_basis', key: 'capacity_basis' },
          ]}
        />
      </Card>
    </div>
  );
}

export default As1210OverpressurePage;
