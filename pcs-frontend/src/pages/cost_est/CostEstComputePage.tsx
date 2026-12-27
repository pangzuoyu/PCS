/**
 * 成本估算计算页（六成法则 / CEPCI 指数调整 / 设备成本关联式）。
 *
 * - 计算只算不落库（200）；「保存」调 POST /cost-est/results（201）；
 * - CostEstResult 不接入校审工作流 ⇒ 本页只有「保存」，没有「提交校审」。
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
import { costEstApi } from '../../api/costEst';
import { extractPcsError } from '../../api/errors';
import type {
  CepciAdjustmentCalcRequest,
  CostCorrelationCalcRequest,
  CostEstCreateRequest,
  CostEstResultResponse,
  SixTenthsRuleCalcRequest,
} from '../../types/cost-est';

type CostTab = 'six-tenths' | 'cepci' | 'correlation';

interface CostCalcResponse {
  estimated_cost: number;
  currency: string;
  cost_index_year: number;
  base_cost?: number | null;
  base_year?: number | null;
  correlation_source?: string | null;
  cepci_index_base?: number | null;
  cepci_index_target?: number | null;
  scaling_exponent?: number | null;
  equipment_id: string;
}

type CalcResponse = CostCalcResponse;

interface CostForm {
  equipment_id: string;
  equipment_type: string;
  reference_cost: number;
  reference_cepci: number;
  target_cepci: number;
  scaling_exponent: number;
  scale_parameter: number;
  correlation_source: string;
  currency: string;
  cost_index_year: number;
  base_cost: number | null;
  base_year: number | null;
}

type CalcContext = { kind: CostTab; form: CostForm; response: CalcResponse };

const DEFAULT_EQUIPMENT_ID = '88888888-8888-8888-8888-888888888888';
const CURRENCY_OPTIONS = ['USD', 'CNY', 'EUR'].map((v) => ({ value: v, label: v }));
const EQUIPMENT_TYPE_OPTIONS = [
  { value: 'TOWER', label: 'TOWER（塔器）' },
  { value: 'VESSEL', label: 'VESSEL（容器）' },
  { value: 'HEAT_EXCHANGER', label: 'HEAT_EXCHANGER（换热器）' },
  { value: 'PUMP', label: 'PUMP（泵）' },
  { value: 'COMPRESSOR', label: 'COMPRESSOR（压缩机）' },
  { value: 'PIPING', label: 'PIPING（管道）' },
];

function numOrNull(v: number | null | undefined): number | null {
  return v === undefined || v === null || !Number.isFinite(v) ? null : v;
}

export function CostEstComputePage(): JSX.Element {
  const [tab, setTab] = useState<CostTab>('six-tenths');
  const [result, setResult] = useState<CalcContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    recordHash: string;
    equipmentId: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState<CostForm>({
    equipment_id: DEFAULT_EQUIPMENT_ID,
    equipment_type: 'TOWER',
    reference_cost: 100000,
    reference_cepci: 600,
    target_cepci: 800,
    scaling_exponent: 0.6,
    scale_parameter: 1,
    correlation_source: 'GUTHRIE',
    currency: 'USD',
    cost_index_year: 2019,
    base_cost: null,
    base_year: null,
  });

  const update = <K extends keyof CostForm>(key: K, value: CostForm[K]) =>
    setForm((p) => ({ ...p, [key]: value }));

  const clearResult = () => {
    setResult(null);
    setSavedInfo(null);
  };

  const handleTabChange = (key: string) => {
    setTab(key as CostTab);
    setError(null);
    clearResult();
  };

  const handleCalculate = async () => {
    setError(null);
    const equipmentId = form.equipment_id.trim();
    if (!equipmentId) {
      setError('请填写设备 ID（equipment_id）');
      clearResult();
      return;
    }
    setCalculating(true);
    try {
      const common = {
        equipment_id: equipmentId,
        currency: form.currency,
        cost_index_year: form.cost_index_year,
        base_cost: numOrNull(form.base_cost),
        base_year: numOrNull(form.base_year),
      };
      let res: CalcResponse;
      if (tab === 'six-tenths') {
        const req: SixTenthsRuleCalcRequest = {
          ...common,
          reference_cost: form.reference_cost,
          reference_cepci: form.reference_cepci,
          target_cepci: form.target_cepci,
          scaling_exponent: form.scaling_exponent,
          // 计算接口要求 estimated_cost 字段存在；六成法则由服务端计算覆盖
          estimated_cost: form.reference_cost,
        };
        res = await costEstApi.sixTenthsRule(req);
      } else if (tab === 'cepci') {
        const req: CepciAdjustmentCalcRequest = {
          ...common,
          reference_cost: form.reference_cost,
          reference_cepci: form.reference_cepci,
          target_cepci: form.target_cepci,
          estimated_cost: form.reference_cost,
        };
        res = await costEstApi.cepciAdjustment(req);
      } else {
        const req: CostCorrelationCalcRequest = {
          ...common,
          equipment_type: form.equipment_type,
          scale_parameter: form.scale_parameter,
          correlation_source: form.correlation_source,
          estimated_cost: form.reference_cost,
        };
        res = await costEstApi.costCorrelation(req);
      }
      setResult({ kind: tab, form: { ...form, equipment_id: equipmentId }, response: res });
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '计算失败');
      clearResult();
    } finally {
      setCalculating(false);
    }
  };

  const buildSaveRequest = (ctx: CalcContext): CostEstCreateRequest => {
    const res = ctx.response;
    return {
      equipment_id: res.equipment_id,
      estimated_cost: res.estimated_cost,
      currency: res.currency,
      cost_index_year: res.cost_index_year,
      base_cost: numOrNull(res.base_cost),
      base_year: numOrNull(res.base_year),
      cepci_index_base: numOrNull(res.cepci_index_base),
      cepci_index_target: numOrNull(res.cepci_index_target),
      correlation_source: res.correlation_source ?? null,
      scaling_exponent:
        ctx.kind === 'six-tenths'
          ? numOrNull(res.scaling_exponent ?? ctx.form.scaling_exponent)
          : null,
    };
  };

  const handleSave = async () => {
    if (savedInfo) return savedInfo;
    if (!result) return null;
    setSaving(true);
    setError(null);
    try {
      const saved: CostEstResultResponse = await costEstApi.saveResult(
        buildSaveRequest(result),
      );
      const info = {
        id: saved.result_id,
        recordHash: saved.record_hash ?? '',
        equipmentId: saved.equipment_id,
      };
      setSavedInfo(info);
      message.success('估算结果已保存');
      return info;
    } catch (err: unknown) {
      setError(extractPcsError(err)?.message ?? '保存失败');
      return null;
    } finally {
      setSaving(false);
    }
  };

  const r = result?.response;
  return (
    <div data-testid="cost-est-page">
      <PageHeader
        title="COST EST 成本估算计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="cost-est-calculate"
              onClick={() => void handleCalculate()}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="cost-est-save"
              onClick={() => void handleSave()}
              loading={saving}
              disabled={!result || Boolean(savedInfo)}
            >
              保存
            </Button>
            {savedInfo && (
              <Tag color="green" data-testid="cost-est-save-status">
                已保存
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card size="small" title="输入条件">
            <Form layout="vertical">
              <Form.Item label="设备 ID（equipment_id）" required>
                <Input
                  data-testid="cost-est-equipment-id"
                  value={form.equipment_id}
                  onChange={(e) => update('equipment_id', e.target.value)}
                  placeholder={DEFAULT_EQUIPMENT_ID}
                />
              </Form.Item>
              <Tabs
                activeKey={tab}
                onChange={handleTabChange}
                items={[
                  { key: 'six-tenths', label: '六成法则' },
                  { key: 'cepci', label: 'CEPCI 调整' },
                  { key: 'correlation', label: '成本关联式' },
                ]}
              />
              {tab !== 'correlation' && (
                <>
                  <Form.Item label="参考设备成本" required>
                    <InputNumber
                      data-testid="cost-est-reference-cost"
                      value={form.reference_cost}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => update('reference_cost', v ?? 0)}
                    />
                  </Form.Item>
                  <Form.Item label="参考 CEPCI" required>
                    <InputNumber
                      data-testid="cost-est-reference-cepci"
                      value={form.reference_cepci}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => update('reference_cepci', v ?? 0)}
                    />
                  </Form.Item>
                  <Form.Item label="目标 CEPCI" required>
                    <InputNumber
                      data-testid="cost-est-target-cepci"
                      value={form.target_cepci}
                      min={0}
                      style={{ width: '100%' }}
                      onChange={(v) => update('target_cepci', v ?? 0)}
                    />
                  </Form.Item>
                </>
              )}
              {tab === 'six-tenths' && (
                <Form.Item label="规模放大指数（六成法则 = 0.6）" required>
                  <InputNumber
                    data-testid="cost-est-scaling-exponent"
                    value={form.scaling_exponent}
                    min={0}
                    max={2}
                    step={0.05}
                    style={{ width: '100%' }}
                    onChange={(v) => update('scaling_exponent', v ?? 0.6)}
                  />
                </Form.Item>
              )}
              {tab === 'correlation' && (
                <>
                  <Form.Item label="设备类型" required>
                    <Select
                      data-testid="cost-est-equipment-type"
                      value={form.equipment_type}
                      options={EQUIPMENT_TYPE_OPTIONS}
                      onChange={(v) => update('equipment_type', v)}
                    />
                  </Form.Item>
                  <Form.Item label="规模参数" required>
                    <InputNumber
                      data-testid="cost-est-scale-parameter"
                      value={form.scale_parameter}
                      min={0}
                      step={0.1}
                      style={{ width: '100%' }}
                      onChange={(v) => update('scale_parameter', v ?? 0)}
                    />
                  </Form.Item>
                  <Form.Item label="关联式来源" required>
                    <Input
                      data-testid="cost-est-correlation-source"
                      value={form.correlation_source}
                      onChange={(e) => update('correlation_source', e.target.value)}
                      placeholder="GUTHRIE"
                    />
                  </Form.Item>
                </>
              )}
              <Form.Item label="币种" required>
                <Select
                  data-testid="cost-est-currency"
                  value={form.currency}
                  options={CURRENCY_OPTIONS}
                  onChange={(v) => update('currency', v)}
                />
              </Form.Item>
              <Form.Item label="成本指数年份" required>
                <InputNumber
                  data-testid="cost-est-year"
                  value={form.cost_index_year}
                  min={1900}
                  max={2200}
                  style={{ width: '100%' }}
                  onChange={(v) => update('cost_index_year', v ?? 2019)}
                />
              </Form.Item>
              <Form.Item label="基准成本（可选）">
                <InputNumber
                  data-testid="cost-est-base-cost"
                  value={form.base_cost ?? null}
                  min={0}
                  style={{ width: '100%' }}
                  onChange={(v) => update('base_cost', v ?? null)}
                />
              </Form.Item>
              <Form.Item label="基准年份（可选）">
                <InputNumber
                  data-testid="cost-est-base-year"
                  value={form.base_year ?? null}
                  min={1900}
                  max={2200}
                  style={{ width: '100%' }}
                  onChange={(v) => update('base_year', v ?? null)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="cost-est-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="cost-est-error">
                {error}
              </Typography.Text>
            )}
            {r ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title={`估算成本（${r.currency}）`}
                      value={r.estimated_cost}
                      precision={2}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic title="币种" value={r.currency} />
                  </Col>
                  <Col span={8}>
                    <Statistic title="成本指数年份" value={r.cost_index_year} />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="基准成本"
                      value={r.base_cost ?? '—'}
                      precision={r.base_cost != null ? 2 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic title="基准年份" value={r.base_year ?? '—'} />
                  </Col>
                  <Col span={8}>
                    <Statistic title="设备 ID" value={r.equipment_id} />
                  </Col>
                  {r.correlation_source != null && (
                    <Col span={8}>
                      <Statistic title="关联式来源" value={r.correlation_source} />
                    </Col>
                  )}
                  {r.cepci_index_base != null && (
                    <Col span={8}>
                      <Statistic
                        title="CEPCI 基准指数"
                        value={r.cepci_index_base}
                        precision={2}
                      />
                    </Col>
                  )}
                  {r.cepci_index_target != null && (
                    <Col span={8}>
                      <Statistic
                        title="CEPCI 目标指数"
                        value={r.cepci_index_target}
                        precision={2}
                      />
                    </Col>
                  )}
                  {r.scaling_exponent != null && (
                    <Col span={8}>
                      <Statistic
                        title="规模指数"
                        value={r.scaling_exponent}
                        precision={4}
                      />
                    </Col>
                  )}
                </Row>
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="cost-est-saved-info"
                  >
                    已保存记录：equipment_id={savedInfo.equipmentId}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Alert
                  type="info"
                  showIcon
                  message="选择估算方法、填写输入条件后点击「计算」。成本估算不支持校审流程，仅保存。"
                />
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default CostEstComputePage;
