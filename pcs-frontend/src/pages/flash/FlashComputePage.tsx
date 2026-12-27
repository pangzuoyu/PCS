/**
 * FlashComputePage — FLASH 计算界面（P45-3-4 / Task 31）。
 *
 * SPEC §7.11.1：
 * - 物流选择（DRAFT 可预览计算，CHECKED 可正式计算）
 * - 热力学方法（PR / SRK / NRTL / IAPWS_IF97）
 * - 计算类型（PT / PH / PS / BUBBLE_POINT / DEW_POINT）
 * - 条件输入：T/P 或 H/S
 * - 计算按钮触发 → 结果卡片（汽化分率 + 双组成 + 焓熵 + K 值）
 * - 不收敛 → 红色警告 + 建议切换方法
 *
 * Props：
 *   streams?: 物流列表（测试注入）；缺省按项目作用域自取
 *   onCalculate?: 计算函数（测试注入）；缺省调用 flashApi
 */
import { useState } from 'react';
import { useAutoRecalcOnStreamChecked } from '../../hooks/useAutoRecalcOnStreamChecked';
import { computeStreamLabel, useComputeStreams, type ComputeStreamLite } from '../../hooks/useComputeStreams';
import { isCalcSelectableStreamStatus } from '../../types/stream';
import { flashApi } from '../../api/flash';
import { errorText } from '../../api/errors';
import { recordActionsApi } from '../../api/recordActions';
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Form,
  InputNumber,
  message,
  Radio,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import type {
  FlashCalcType,
  FlashInput,
  FlashResult,
  ThermoMethod,
} from '../../types/flash';

interface Props {
  /**可选：未注入时按项目作用域自取。*/
  streams?: ComputeStreamLite[];
  /**
   * 可选计算函数（测试注入）。缺省走真实 `flashApi.calculate`。
   * 失败可返回 `null`/`undefined` 或抛错，都走页面错误分支。
   */
  onCalculate?: (
    input: FlashInput,
    stream?: ComputeStreamLite,
  ) => FlashResult | null | undefined | Promise<FlashResult | null | undefined>;
}

const THERMO_OPTIONS: { value: ThermoMethod; label: string }[] = [
  { value: 'PR', label: 'PR (Peng-Robinson)' },
  { value: 'SRK', label: 'SRK (Soave-Redlich-Kwong)' },
  { value: 'NRTL', label: 'NRTL (活度系数)' },
  { value: 'IAPWS_IF97', label: 'IAPWS-IF97 (水/蒸汽)' },
];

const CALC_OPTIONS: { value: FlashCalcType; label: string }[] = [
  { value: 'PT', label: 'PT 闪蒸' },
  { value: 'PH', label: 'PH 闪蒸' },
  { value: 'PS', label: 'PS 闪蒸' },
  { value: 'BUBBLE_POINT', label: '泡点' },
  { value: 'DEW_POINT', label: '露点' },
];

export function FlashComputePage({ streams: streamsProp, onCalculate }: Props): JSX.Element {
  const streams = useComputeStreams(streamsProp);
  const [input, setInput] = useState<Partial<FlashInput>>({
    thermo_method: 'PR',
    calc_type: 'PT',
  });
  const [result, setResult] = useState<FlashResult | null>(null);
  const [calcContext, setCalcContext] = useState<{
    input: FlashInput;
    stream?: ComputeStreamLite;
  } | null>(null);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    outletStreamId: string;
    recordHash: string;
    status: 'DRAFT' | 'IN_APPROVAL';
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));

  const handleCalculate = async () => {
    if (!input.stream_id) {
      setError('请选择物流');
      return;
    }
    setError(null);
    setSavedInfo(null);
    setCalculating(true);
    const finalInput = input as FlashInput;
    const selectedStream = streams.find((s) => s.stream_id === finalInput.stream_id);
    try {
      const r = onCalculate
        ? await onCalculate(finalInput, selectedStream)
        : await flashApi.calculate(finalInput, selectedStream?.composition_json);
      if (!r) {
        setError('计算失败：返回空');
        setResult(null);
        setCalcContext(null);
        return;
      }
      setResult(r);
      setCalcContext({ input: finalInput, stream: selectedStream });
    } catch (e: unknown) {
      setError(errorText(e, e instanceof Error ? e.message : '计算失败'));
      setResult(null);
      setCalcContext(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<typeof savedInfo> => {
    if (savedInfo) return savedInfo;
    if (!calcContext) return null;
    setSaving(true);
    setError(null);
    try {
      const r = await flashApi.saveResult(
        calcContext.input,
        calcContext.stream?.composition_json,
      );
      if (!r.calc_id) {
        setError('保存失败：未返回计算记录 ID');
        return null;
      }
      const info = {
        id: r.calc_id,
        outletStreamId: r.outlet_stream_id ?? '',
        recordHash: r.record_hash ?? '',
        status: 'DRAFT' as const,
      };
      setResult(r);
      setSavedInfo(info);
      message.success('计算结果已保存');
      return info;
    } catch (e: unknown) {
      setError(errorText(e, '保存失败'));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!calcContext || submitting) return;
    if (savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = savedInfo ?? (await handleSave());
      if (!info) return;
      await recordActionsApi.submitApproval('FlashResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (e: unknown) {
      setError(errorText(e, '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleAutoRecalc = () => {
    void handleCalculate();
  };

  useAutoRecalcOnStreamChecked({
    streams,
    streamId: input.stream_id,
    hasResult: result !== null,
    onRecalc: handleAutoRecalc,
  });

  const compColumns = [
    {
      title: '组分',
      dataIndex: 'component',
      width: 120,
    },
    {
      title: '液相',
      dataIndex: 'liquid',
      render: (v: number) => v.toFixed(4),
    },
    {
      title: '汽相',
      dataIndex: 'vapor',
      render: (v: number) => v.toFixed(4),
    },
    {
      title: 'K 值',
      dataIndex: 'k',
      render: (v: number) => v.toFixed(3),
    },
  ];

  const compRows = result
    ? Object.keys(result.liquid_composition).map((k) => ({
        key: k,
        component: k,
        liquid: result.liquid_composition[k],
        vapor: result.vapor_composition[k] ?? 0,
        k: result.k_values[k] ?? 0,
      }))
    : [];

  return (
    <div data-testid="flash-compute-page">
      <PageHeader
        title="FLASH 计算"
        module="FLASH"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="flash-calculate"
              loading={calculating}
              onClick={() => void handleCalculate()}
            >
              计算
            </Button>
            <Button
              data-testid="flash-save"
              loading={saving}
              disabled={!result || !calcContext || Boolean(savedInfo) || submitting}
              onClick={() => void handleSave()}
            >
              保存
            </Button>
            <Button
              type="primary"
              data-testid="flash-submit-review"
              loading={submitting}
              disabled={
                !result ||
                !calcContext ||
                savedInfo?.status === 'IN_APPROVAL' ||
                saving
              }
              onClick={() => void handleSubmitReview()}
            >
              {savedInfo?.status === 'IN_APPROVAL' ? '已提交校审' : '提交校审'}
            </Button>
            {savedInfo && (
              <Tag
                data-testid="flash-save-status"
                color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'default'}
              >
                {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
              </Tag>
            )}
          </Space>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件" size="small">
            <Form layout="vertical">
              <Form.Item label="物流" required>
                <Select
                  data-testid="flash-stream-select"
                  placeholder="选择物流（DRAFT / CHECKED）"
                  value={input.stream_id}
                  onChange={(v) => setInput((s) => ({ ...s, stream_id: v }))}
                  options={calcStreams.map((s) => ({
                    value: s.stream_id,
                    label: computeStreamLabel(s),
                  }))}
                />
              </Form.Item>

              <Form.Item label="热力学方法">
                <Radio.Group
                  data-testid="flash-thermo"
                  value={input.thermo_method}
                  onChange={(e) =>
                    setInput((s) => ({ ...s, thermo_method: e.target.value as ThermoMethod }))
                  }
                >
                  <Space direction="vertical">
                    {THERMO_OPTIONS.map((o) => (
                      <Radio key={o.value} value={o.value}>
                        {o.label}
                      </Radio>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>

              <Form.Item label="计算类型">
                <Radio.Group
                  data-testid="flash-calc-type"
                  value={input.calc_type}
                  onChange={(e) =>
                    setInput((s) => ({ ...s, calc_type: e.target.value as FlashCalcType }))
                  }
                >
                  <Space direction="vertical">
                    {CALC_OPTIONS.map((o) => (
                      <Radio key={o.value} value={o.value}>
                        {o.label}
                      </Radio>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>

              {(input.calc_type === 'PT' ||
                input.calc_type === 'PH' ||
                input.calc_type === 'PS' ||
                input.calc_type === 'BUBBLE_POINT' ||
                input.calc_type === 'DEW_POINT') && (
                <Space>
                  <Form.Item label="T (K)">
                    <InputNumber
                      data-testid="flash-t-k"
                      value={input.t_k}
                      onChange={(v) => setInput((s) => ({ ...s, t_k: v ?? undefined }))}
                    />
                  </Form.Item>
                  <Form.Item label="P (MPa)">
                    <InputNumber
                      data-testid="flash-p-mpa"
                      value={input.p_mpa}
                      onChange={(v) => setInput((s) => ({ ...s, p_mpa: v ?? undefined }))}
                    />
                  </Form.Item>
                </Space>
              )}
              {input.calc_type === 'PH' && (
                <Form.Item label="H (kJ/kg)">
                  <InputNumber
                    data-testid="flash-h"
                    value={input.h_kj_kg}
                    onChange={(v) => setInput((s) => ({ ...s, h_kj_kg: v ?? undefined }))}
                  />
                </Form.Item>
              )}
              {input.calc_type === 'PS' && (
                <Form.Item label="S (kJ/(kg·K))">
                  <InputNumber
                    data-testid="flash-s"
                    value={input.s_kj_kg_k}
                    onChange={(v) => setInput((s) => ({ ...s, s_kj_kg_k: v ?? undefined }))}
                  />
                </Form.Item>
              )}
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="flash-result-card">
            {error && (
              <Alert
                type="error"
                message={error}
                data-testid="flash-error"
                style={{ marginBottom: 12 }}
              />
            )}
            {!result && !error && (
              <Typography.Text type="secondary">点击「计算」开始</Typography.Text>
            )}
            {result && (
              <Space direction="vertical" size={16} style={{ width: '100%' }}>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="汽化分率"
                      value={result.vapor_fraction}
                      precision={4}
                      data-testid="flash-vapor-fraction"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="H (kJ/kg)"
                      value={result.h_kj_kg ?? '—'}
                      precision={typeof result.h_kj_kg === 'number' ? 2 : undefined}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="S (kJ/(kg·K))"
                      value={result.s_kj_kg_k ?? '—'}
                      precision={typeof result.s_kj_kg_k === 'number' ? 3 : undefined}
                    />
                  </Col>
                </Row>

                <Descriptions size="small" column={1}>
                  <Descriptions.Item label="收敛">
                    {result.converged ? (
                      <Tag color="green">已收敛</Tag>
                    ) : (
                      <Tag color="red" data-testid="flash-not-converged">
                        未收敛 — 建议切换热力学方法（如改 NRTL / IAPWS-IF97）
                      </Tag>
                    )}
                  </Descriptions.Item>
                  {result.saturation_t_k != null && (
                    <Descriptions.Item label="饱和温度 (K)">
                      {result.saturation_t_k}
                    </Descriptions.Item>
                  )}
                  {result.saturation_p_pa != null && (
                    <Descriptions.Item label="饱和压力 (Pa)">
                      {result.saturation_p_pa}
                    </Descriptions.Item>
                  )}
                  {savedInfo && (
                    <Descriptions.Item label="计算记录">
                      <Space>
                        <Tag color="green">已保存</Tag>
                        <Typography.Text type="secondary">
                          {savedInfo.id}
                          {savedInfo.recordHash ? ` · hash ${savedInfo.recordHash}` : ''}
                        </Typography.Text>
                      </Space>
                    </Descriptions.Item>
                  )}
                </Descriptions>

                <Table
                  size="small"
                  rowKey="key"
                  columns={compColumns}
                  dataSource={compRows}
                  pagination={false}
                  locale={{ emptyText: '当前计算类型不返回组成数据' }}
                  data-testid="flash-composition-table"
                />
              </Space>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default FlashComputePage;