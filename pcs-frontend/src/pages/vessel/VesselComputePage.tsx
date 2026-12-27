/**
 * VesselComputePage — VESSEL 容器计算界面（P5-1-4 / Task 5）。
 *
 * SPEC §7.11.3（V1.0 仅列模块名，详细字段以 plan + 后端 OpenAPI 为准）：
 * - 物流选择（DRAFT 可预览计算，CHECKED 可正式计算）
 * - 容器类型 VERTICAL / HORIZONTAL / WITH_DEMISTER
 * - sizing：ρ_L / ρ_V / Q_L / Q_V / 停留时间（0=默认）/ K 因子
 * - hydraulics：D/L/h0/d_orifice/Cd_orifice/Q_in/d_overflow/h_overflow/Cd_overflow/orientation
 * - 计算按钮触发 → 结果卡片（sizing + hydraulics 合并 result）
 *
 * V1：单 Page 渲染 sizing + hydraulics 两个 Card。
 */
import { useEffect, useState } from 'react';
import { useAutoRecalcOnStreamChecked } from '../../hooks/useAutoRecalcOnStreamChecked';
import { isCalcSelectableStreamStatus } from '../../types/stream';
import type { JSX } from 'react';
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
  Spin,
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { vesselApi } from '../../api/vessel';
import { recordActionsApi } from '../../api/recordActions';
import { streamApi } from '../../api/stream';
import { useProjectScope } from '../../hooks/useProjectScope';
import { ScopeNotice } from '../../components/common/ScopeNotice';
import type {
  VesselCalculateRequest,
  VesselCalculateResponse,
  VesselCalculateResultResponse,
  VesselHydraulics,
  VesselOrientation,
  VesselSizing,
  VesselType,
} from '../../types/vessel';

interface StreamLite {
  stream_id: string;
  /**
   * 物流号（契约里叫「**管段物流号**」= `stream_name`）。
   *
   * ⚠️ 此前这里是 `tag_number` —— **契约里根本没有那个字段**
   * （物流是**流量**不是设备）⇒ ⇒ ⇒ 标签**恒为 `undefined`**
   * ⇒ ⇒ ⇒ TODO-109 改成 `stream_name`（= 真标识）。
   */
  stream_name: string;
  /**可选：父组件注入时携带。*/
  sign_status?: string;
}

interface Props {
  /**可选：父组件注入时优先用（向后兼容 P5-1 测试）；未注入则走 streamApi。*/
  streams?: StreamLite[];
  /**可选：父组件注入时优先用（向后兼容 P5-1 测试）；未注入则走 vesselApi。*/
  onCalculate?: (
    req: VesselCalculateRequest,
  ) => VesselCalculateResultResponse | VesselCalculateResponse | undefined;
}

/**后端 PcsError envelope 解析（与 HeatComputePage 同模式）。*/
interface PcsErrorEnvelope {
  code?: string;
  message?: string;
}
function extractPcsError(err: unknown): PcsErrorEnvelope {
  if (err && typeof err === 'object' && 'response' in err) {
    const data = (err as { response?: { data?: PcsErrorEnvelope } }).response?.data;
    if (data && typeof data === 'object') return data;
  }
  return {};
}

/**安全数值化：后端字段可能是 number / 数字字符串 / null / undefined；
 * Number("abc") → NaN 会被 antd Statistic 显示为 "NaN" 误导工艺计算结果。
 * 此处统一 parseFloat + 兜底 fallback，避免 NaN leak 到 UI。
 */
function coerceNum(v: unknown, fallback = 0): number {
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : fallback;
}

const VESSEL_TYPE_OPTIONS: { value: VesselType; label: string }[] = [
  { value: 'VERTICAL', label: '立式容器' },
  { value: 'HORIZONTAL', label: '卧式容器' },
  { value: 'WITH_DEMISTER', label: '带除沫器' },
];

const DEFAULT_SIZING: VesselSizing = {
  vessel_type: 'VERTICAL',
  rho_L_kg_m3: 850,
  rho_V_kg_m3: 1.2,
  liquid_flow_m3_s: 0.005,
  vapor_flow_m3_s: 0.5,
  residence_time_min: 5.0,
  K_factor_ms: 0.10,
};

const DEFAULT_HYDRAULICS: VesselHydraulics = {
  D_m: 1.0,
  L_m: 3.0,
  h0_m: 1.5,
  d_orifice_m: 0.05,
  Cd_orifice: 0.62,
  Q_in_liquid_m3_s: 0.005,
  d_overflow_m: 0.08,
  h_overflow_m: 1.0,
  Cd_overflow: 0.62,
  orientation: 'vertical',
  thermal_breathing_factor: 1.0,
};

export function VesselComputePage({
  streams: streamsProp,
  onCalculate: onCalculateProp,
}: Props): JSX.Element {
  const [streamId, setStreamId] = useState<string | undefined>();
  const [sizing, setSizing] = useState<VesselSizing>(DEFAULT_SIZING);
  const [hydraulics, setHydraulics] = useState<VesselHydraulics>(DEFAULT_HYDRAULICS);
  const [result, setResult] = useState<VesselCalculateResultResponse | null>(null);
  const [calcBody, setCalcBody] = useState<VesselCalculateRequest | null>(null);
  const [savedInfo, setSavedInfo] = useState<{
    id: string;
    outletStreamId: string;
    recordHash: string;
    status: 'DRAFT' | 'IN_APPROVAL';
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [fetchedStreams, setFetchedStreams] = useState<StreamLite[] | null>(null);
  const [streamsLoading, setStreamsLoading] = useState(false);

  // ⚠️ **项目作用域**（批 A3 · T1-c）⇒ ⇒ ⇒ 真值，不是占位 id
  const { projectId, error: scopeError } = useProjectScope();

  // OPEN-4-1：未注入 streams 时走 streamApi 自取（CHECKED 过滤在 Mock seed 阶段跳过）
  useEffect(() => {
    if (streamsProp !== undefined) return;
    // ⚠️ **拿不到作用域 ⇒ 零请求**（不是发占位 id ⇒ 那是生产上的 404）
    if (!projectId) return;
    let cancelled = false;
    const load = () =>
      streamApi
        .list(projectId)
        .then((list) => {
          if (cancelled) return;
          // 仅展示 DRAFT / CHECKED；其他状态由后端 /vessel/calculate 403 兜底。
          setFetchedStreams(
            list.map((s) => ({
              stream_id: s.stream_id,
              stream_name: s.stream_name,
              sign_status: s.sign_status,
            })),
          );
        })
        .catch(() => {
          if (cancelled) return;
          setFetchedStreams([]);
        });
    setStreamsLoading(true);
    void load().finally(() => {
      if (!cancelled) setStreamsLoading(false);
    });
    // 轮询以感知 DRAFT → CHECKED，联动自动重算
    const timer = window.setInterval(() => void load(), 5000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [streamsProp, projectId]);

  const streams = streamsProp ?? fetchedStreams ?? [];
  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));

  const handleCalculate = async () => {
    if (!streamId) {
      setError('请选择物流');
      return;
    }
    setError(null);
    setCalculating(true);
    const req: VesselCalculateRequest = {
      source_stream_id: streamId,
      sizing,
      hydraulics,
    };
    try {
      let r: VesselCalculateResultResponse | VesselCalculateResponse | undefined;
      if (onCalculateProp) {
        r = onCalculateProp(req);
      } else {
        r = await vesselApi.calculate(req);
      }
      if (!r) {
        setError('计算失败：返回空');
        setResult(null);
        setCalcBody(null);
        setSavedInfo(null);
        return;
      }
      setResult({ result: r.result });
      setCalcBody(req);
      setSavedInfo(null);
    } catch (err: unknown) {
      const env = extractPcsError(err);
      const code = env.code ?? '';
      if (code === 'STREAM_NOT_CHECKED') {
        setError('所选物流状态不可用于计算（仅 DRAFT/CHECKED 可计算）');
      } else {
        setError(env.message ?? '计算失败');
      }
      setResult(null);
      setCalcBody(null);
      setSavedInfo(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<typeof savedInfo> => {
    if (savedInfo) return savedInfo;
    if (!calcBody) return null;
    setSaving(true);
    setError(null);
    try {
      const data = await vesselApi.saveResult(calcBody);
      const info = {
        id: data.calc_id,
        outletStreamId: data.outlet_stream_id,
        recordHash: data.record_hash,
        status: 'DRAFT' as const,
      };
      setSavedInfo(info);
      message.success('计算结果已保存');
      return info;
    } catch (err: unknown) {
      const env = extractPcsError(err);
      setError(env.message ?? '保存失败');
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!calcBody) return;
    if (savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval('VesselResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      message.success('已提交校审');
    } catch (err: unknown) {
      const env = extractPcsError(err);
      setError(env.message ?? '提交校审失败');
    } finally {
      setSubmitting(false);
    }
  };

  useAutoRecalcOnStreamChecked({
    streams,
    streamId,
    hasResult: result !== null,
    onRecalc: handleCalculate,
  });

  // ⚠️ **没有作用域 ⇒ 不渲染业务区**（拿不到就**不发**请求，不是发占位 id）
  if (scopeError || !projectId) {
    return (
      <div data-testid="vessel-compute-page">
        <PageHeader title="VESSEL 容器计算" module="VESSEL" actions={null} />
        <ScopeNotice error={scopeError} />
      </div>
    );
  }

  return (
    <div data-testid="vessel-compute-page">
      <PageHeader
        title="VESSEL 容器计算"
        module="VESSEL"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="vessel-calculate"
              onClick={handleCalculate}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="vessel-save"
              loading={saving}
              disabled={!result || !calcBody || Boolean(savedInfo) || submitting}
              onClick={() => void handleSave()}
            >
              保存
            </Button>
            <Button
              type="primary"
              data-testid="vessel-submit-review"
              loading={submitting}
              disabled={
                !result ||
                !calcBody ||
                savedInfo?.status === 'IN_APPROVAL' ||
                saving
              }
              onClick={() => void handleSubmitReview()}
            >
              提交校审
            </Button>
            {savedInfo && (
              <Tag
                data-testid="vessel-save-status"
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
                  data-testid="vessel-stream-select"
                  placeholder={streamsLoading ? '加载物流中…' : '选择物流（DRAFT / CHECKED）'}
                  value={streamId}
                  onChange={setStreamId}
                  loading={streamsLoading}
                  disabled={streamsLoading}
                  options={calcStreams.map((s) => ({
                    value: s.stream_id,
                    label: s.stream_name,
                  }))}
                />
              </Form.Item>

              <Card type="inner" title="Sizing（容器尺寸）" size="small" style={{ marginBottom: 12 }}>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <Form.Item label="容器类型">
                    <Radio.Group
                      data-testid="vessel-type"
                      value={sizing.vessel_type}
                      onChange={(e) =>
                        setSizing((s) => ({
                          ...s,
                          vessel_type: e.target.value as VesselType,
                        }))
                      }
                    >
                      <Space direction="vertical">
                        {VESSEL_TYPE_OPTIONS.map((o) => (
                          <Radio key={o.value} value={o.value}>
                            {o.label}
                          </Radio>
                        ))}
                      </Space>
                    </Radio.Group>
                  </Form.Item>
                  <NumberRow
                    label="ρ_L (kg/m³)"
                    testId="vessel-rho-L"
                    value={sizing.rho_L_kg_m3}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, rho_L_kg_m3: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="ρ_V (kg/m³)"
                    testId="vessel-rho-V"
                    value={sizing.rho_V_kg_m3}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, rho_V_kg_m3: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="Q_L (m³/s)"
                    testId="vessel-q-L"
                    step={0.001}
                    value={sizing.liquid_flow_m3_s}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, liquid_flow_m3_s: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="Q_V (m³/s)"
                    testId="vessel-q-V"
                    step={0.01}
                    value={sizing.vapor_flow_m3_s}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, vapor_flow_m3_s: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="停留时间 (min, 0=默认)"
                    testId="vessel-residence"
                    value={sizing.residence_time_min}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, residence_time_min: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="K 因子 (m/s)"
                    testId="vessel-K"
                    step={0.01}
                    value={sizing.K_factor_ms}
                    onChange={(v) =>
                      setSizing((s) => ({ ...s, K_factor_ms: v ?? 0 }))
                    }
                  />
                </Space>
              </Card>

              <Card type="inner" title="Hydraulics（流体力学）" size="small">
                <Space direction="vertical" style={{ width: '100%' }}>
                  <NumberRow
                    label="D (m)"
                    testId="vessel-D"
                    value={hydraulics.D_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, D_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="L (m)"
                    testId="vessel-L"
                    value={hydraulics.L_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, L_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="h0 (m)"
                    testId="vessel-h0"
                    value={hydraulics.h0_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, h0_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="d_orifice (m)"
                    testId="vessel-d-orifice"
                    step={0.001}
                    value={hydraulics.d_orifice_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, d_orifice_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="Cd_orifice"
                    testId="vessel-Cd-orifice"
                    step={0.01}
                    value={hydraulics.Cd_orifice}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, Cd_orifice: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="Q_in (m³/s)"
                    testId="vessel-Q-in"
                    step={0.001}
                    value={hydraulics.Q_in_liquid_m3_s}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, Q_in_liquid_m3_s: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="d_overflow (m)"
                    testId="vessel-d-overflow"
                    step={0.001}
                    value={hydraulics.d_overflow_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, d_overflow_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="h_overflow (m)"
                    testId="vessel-h-overflow"
                    value={hydraulics.h_overflow_m}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, h_overflow_m: v ?? 0 }))
                    }
                  />
                  <NumberRow
                    label="Cd_overflow"
                    testId="vessel-Cd-overflow"
                    step={0.01}
                    value={hydraulics.Cd_overflow}
                    onChange={(v) =>
                      setHydraulics((s) => ({ ...s, Cd_overflow: v ?? 0 }))
                    }
                  />
                  <Form.Item label="朝向">
                    <Radio.Group
                      data-testid="vessel-orientation"
                      value={hydraulics.orientation}
                      onChange={(e) =>
                        setHydraulics((s) => ({
                          ...s,
                          orientation: e.target.value as VesselOrientation,
                        }))
                      }
                    >
                      <Radio value="vertical">vertical</Radio>
                      <Radio value="horizontal">horizontal（触发 orientation_warning）</Radio>
                    </Radio.Group>
                  </Form.Item>
                </Space>
              </Card>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="vessel-result-card">
            <Spin spinning={calculating}>
            {error && (
              <Alert
                type="error"
                message={error}
                data-testid="vessel-error"
                style={{ marginBottom: 12 }}
              />
            )}
            {!result && !error && (
              <Typography.Text type="secondary">点击「计算」开始</Typography.Text>
            )}
            {result && (() => {
              const sizingResult = (
                (result.result.sizing as Record<string, unknown> | undefined) ??
                result.result
              );
              const hydraulicsResult = (
                (result.result.hydraulics as Record<string, unknown> | undefined) ??
                result.result
              );
              return (
              <Space direction="vertical" size={16} style={{ width: '100%' }}>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="V_max (m/s)"
                      value={coerceNum(sizingResult['V_max_ms'])}
                      precision={3}
                      data-testid="vessel-v-max"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="D_min (m)"
                      value={coerceNum(sizingResult['D_min_m'])}
                      precision={3}
                      data-testid="vessel-d-min"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="持液量 (m³)"
                      value={coerceNum(sizingResult['liquid_volume_m3'])}
                      precision={2}
                    />
                  </Col>
                </Row>

                <Descriptions size="small" column={2}>
                  <Descriptions.Item label="check">
                    {renderCheckTag(sizingResult['check_result'])}
                  </Descriptions.Item>
                  <Descriptions.Item label="置信度">
                    <Tag color="blue">
                      {String(sizingResult['confidence'] ?? 'MEDIUM')}
                    </Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="Q_orifice (m³/s)">
                    {coerceNum(hydraulicsResult['Q_orifice_m3_s']).toPrecision(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="Q_overflow (m³/s)">
                    {coerceNum(hydraulicsResult['Q_overflow_m3_s']).toPrecision(3)}
                  </Descriptions.Item>
                  <Descriptions.Item label="t_drainage (min)">
                    {coerceNum(hydraulicsResult['t_drainage_min'] ?? sizingResult['t_drainage_min']).toFixed(2)}
                  </Descriptions.Item>
                </Descriptions>

                {typeof hydraulicsResult['orientation_warning'] === 'string' && (
                  <Alert
                    type="warning"
                    message={String(hydraulicsResult['orientation_warning'])}
                    data-testid="vessel-orientation-warning"
                  />
                )}
              </Space>
              );
            })()}
            </Spin>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

interface NumberRowProps {
  label: string;
  testId: string;
  value: number;
  step?: number;
  onChange: (v: number | null) => void;
}

function NumberRow({
  label,
  testId,
  value,
  step,
  onChange,
}: NumberRowProps): JSX.Element {
  return (
    <Form.Item label={label} style={{ marginBottom: 8 }}>
      <InputNumber
        data-testid={testId}
        value={value}
        step={step}
        style={{ width: '100%' }}
        onChange={onChange}
      />
    </Form.Item>
  );
}

function renderCheckTag(value: unknown): JSX.Element {
  const v = String(value ?? 'PASS');
  if (v === 'PASS') return <Tag color="green">PASS</Tag>;
  if (v === 'WARNING') return <Tag color="orange" data-testid="vessel-warning">WARNING</Tag>;
  return <Tag color="red">FAIL</Tag>;
}

export default VesselComputePage;