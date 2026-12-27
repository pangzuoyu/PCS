/**
 * CV 控制阀 Cv 计算页（P6-5 前端补课 / 3 计算页之三）。
 *
 * SPEC §7.12 设备计算统一页面模式 + OpenAPI：
 * - POST /api/v1/cv/calculate（IEC 60534-2-1 Cv + P6-4 C-24 Masonelian fl）
 * - 输入：phase 分支（LIQUID：SG/ρ + dP_bar + Pv/Pc；GAS：M/Z/γ + dP_pa + xT）
 *   + project_id/workspace_id（**真值** · 批 A3 · T1-c ⇒ 来自 `useProjectScope`）
 *   + source_stream_id（CHECKED 物流锚点）
 * - 输出：Cv_calculated/Cv_selected + choked/cavitation/flashing + 噪音 +
 *   P6-4 三新字段（fl / flash_steam_rate_kg_s / masonelian_model，仅 LIQUID 填充）
 *
 * 页面模式与 VesselComputePage 同源：PageHeader + 输入 Card + 结果 Card +
 * streamApi 自取物流列表 + extractPcsError envelope 解析。
 */
import { useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Form,
  InputNumber,
  message,
  Row,
  Space,
  Select,
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { cvApi } from '../../api/cv';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useAutoRecalcOnStreamChecked } from '../../hooks/useAutoRecalcOnStreamChecked';
import {
  computeStreamLabel,
  useComputeStreams,
  type ComputeStreamLite,
} from '../../hooks/useComputeStreams';
import { isCalcSelectableStreamStatus, resolveStreamPhase } from '../../types/stream';
import { ScopeNotice } from '../../components/common/ScopeNotice';
import type {
  CvCalculateRequest,
  CvCalculateResponse,
  CvCalculateResultResponse,
  CvFluidPhase,
} from '../../types/cv';

/**后端 PcsError envelope 解析（与 VesselComputePage 同模式）。*/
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

/**安全数值化（NaN 兜底，与 VesselComputePage coerceNum 同模式）。*/
function coerceNum(v: unknown, fallback = 0): number {
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : fallback;
}

interface Props {
  /**可选：测试注入；未注入则走 cvApi。*/
  onCalculate?: (req: CvCalculateRequest) => CvCalculateResultResponse | undefined;
  /**可选：测试注入物流列表；未注入则走 streamApi。*/
  streams?: ComputeStreamLite[];
}

const PHASE_OPTIONS: { value: CvFluidPhase; label: string }[] = [
  { value: 'LIQUID', label: '液体 LIQUID' },
  { value: 'GAS', label: '气体 GAS' },
  { value: 'TWO_PHASE', label: '两相流 TWO_PHASE' },
];

/** 外部物流压力为 MPaG，Cv 引擎要绝压 Pa。 */
const ATM_MPA = 0.101325;
/** Stream.tvp 契约单位为 psi，Cv 引擎要 Pa。 */
const PSI_TO_PA = 6894.757293168;

function positive(v: number | null | undefined): number | null {
  return v != null && Number.isFinite(v) && v > 0 ? v : null;
}

function NumberField({
  label,
  testId,
  value,
  step = 1,
  min,
  disabled = false,
  extra,
  className,
  onChange = () => undefined,
}: {
  label: string;
  testId: string;
  value: number;
  step?: number;
  min?: number;
  disabled?: boolean;
  extra?: string;
  className?: string;
  onChange?: (v: number) => void;
}): JSX.Element {
  return (
    <Form.Item label={label} extra={extra} style={{ marginBottom: 8 }}>
      <InputNumber
        data-testid={testId}
        value={value}
        step={step}
        min={min}
        disabled={disabled}
        className={className}
        style={{ width: '100%' }}
        onChange={(v) => onChange(v ?? 0)}
      />
    </Form.Item>
  );
}

function BoolTag({ value, label }: { value: boolean; label: string }): JSX.Element {
  return value ? <Tag color="red">{label}</Tag> : <Tag>{label} 否</Tag>;
}

export function CvComputePage({ onCalculate: onCalculateProp, streams: streamsProp }: Props): JSX.Element {
  const [streamId, setStreamId] = useState<string | undefined>();
  const [manualPhase, setManualPhase] = useState<CvFluidPhase>('LIQUID');

  const [qM3h, setQM3h] = useState(10);
  // ⚠️ **标况体积流量**（TODO-274 · 清理计划 §1.4）—— **GAS / TWO_PHASE 路径必填**
  // ⇒ ⇒ ⇒ 此前前端**只发 `Q_m3h`** ⇒ ⇒ ⇒ 而气相公式吃的是 `Q_Nm3h`
  // ⇒ ⇒ ⇒ ⇒ 后端放开气体相态后 ⇒ ⇒ ⇒ 前端必须补这个字段。
  const [qNm3h, setQNm3h] = useState(1000);
  const [p1Pa, setP1Pa] = useState(600000);
  const [p2Pa, setP2Pa] = useState(400000);
  const [t1K, setT1K] = useState(293.15);

  // LIQUID 分支
  const [sg, setSg] = useState(0.8);
  const [pvPa, setPvPa] = useState(2500);
  const [pcPa, setPcPa] = useState(22048320);
  const [fl, setFl] = useState(0.9);

  // GAS 分支
  const [m, setM] = useState(16.04);
  const [z, setZ] = useState(0.95);
  const [gamma, setGamma] = useState(1.3);
  const [xT, setXT] = useState(0.7);

  const [result, setResult] = useState<CvCalculateResultResponse | null>(null);
  const [calcBody, setCalcBody] = useState<CvCalculateRequest | null>(null);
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

  // ⚠️ **项目 / 工作区作用域**（批 A3 · T1-c）⇒ ⇒ ⇒ 真值，不是占位 id
  const { projectId, workspaceId, error: scopeError } = useProjectScope();

  const streams = useComputeStreams(streamsProp);
  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));
  const selectedStream = streams.find((s) => s.stream_id === streamId);

  // 相态、温度、压力与物性优先取自所选物流，避免重复输入。
  const resolvedStreamPhase = selectedStream ? resolveStreamPhase(selectedStream) : null;
  const streamPhase: CvFluidPhase | null =
    resolvedStreamPhase === 'LIQUID'
      ? 'LIQUID'
      : resolvedStreamPhase === 'VAPOR'
        ? 'GAS'
        : resolvedStreamPhase === 'MIXED'
          ? 'TWO_PHASE'
          : null;
  const phase = streamPhase ?? manualPhase;

  const streamTempK =
    selectedStream?.temp != null ? selectedStream.temp + 273.15 : null;
  const streamP1Pa =
    selectedStream?.press != null
      ? (selectedStream.press + ATM_MPA) * 1.0e6
      : null;
  const streamPvRaw = selectedStream?.tvp ?? selectedStream?.vapor_pressure;
  const streamPvPa = streamPvRaw != null ? streamPvRaw * PSI_TO_PA : null;
  const streamPcPa = positive(selectedStream?.critical_press);
  const streamSg =
    positive(selectedStream?.liquid_density) != null
      ? positive(selectedStream?.liquid_density)! / 1000
      : positive(selectedStream?.specific_gravity);
  const streamLiquidQ =
    positive(selectedStream?.liquid_actual_m3hr) ??
    positive(selectedStream?.actual_vol_flow) ??
    (positive(selectedStream?.liquid_mass_rate) != null &&
    positive(selectedStream?.liquid_density) != null
      ? positive(selectedStream?.liquid_mass_rate)! /
        positive(selectedStream?.liquid_density)!
      : null) ??
    (positive(selectedStream?.mass_flow) != null &&
    positive(selectedStream?.liquid_density) != null
      ? positive(selectedStream?.mass_flow)! /
        positive(selectedStream?.liquid_density)!
      : null);
  const streamGasQ =
    positive(selectedStream?.vapor_normal_m3hr) ??
    positive(selectedStream?.std_gas_flow) ??
    positive(selectedStream?.volumetric_flow);
  const streamM =
    positive(selectedStream?.molecular_weight) ??
    positive(selectedStream?.vapor_mw);
  const streamZ = positive(selectedStream?.vapor_z);

  const effectiveQ =
    phase === 'LIQUID' ? (streamLiquidQ ?? qM3h) : (streamGasQ ?? qNm3h);
  const effectiveP1 = streamP1Pa ?? p1Pa;
  const effectiveT1 = streamTempK ?? t1K;
  const effectiveSg = streamSg ?? sg;
  const effectivePv = streamPvPa ?? pvPa;
  const effectivePc = streamPcPa ?? pcPa;
  const effectiveM = streamM ?? m;
  const effectiveZ = streamZ ?? z;
  const dpPa = effectiveP1 - p2Pa;
  const dpBar = dpPa / 1.0e5;

  const handleCalculate = async () => {
    if (!streamId) {
      setError('请选择源物流');
      return;
    }
    if (dpPa <= 0) {
      setError('阀后绝压 P2 必须小于阀前绝压 P1');
      return;
    }
    // ⚠️ **没有工作区作用域 ⇒ 不发请求**（后端 schema 只校验 UUID 不验存在 ⇒
    //    发占位 id ⇒ 生产上必报 404 / MISMATCH）
    if (!projectId || !workspaceId) {
      setError('没有可用的项目/工作区作用域，无法计算');
      return;
    }
    setError(null);
    setCalculating(true);
    const req: CvCalculateRequest = {
      project_id: projectId,
      // ⚠️ **真值**（批 A3 · T1-c）—— 不再是「同源占位」
      workspace_id: workspaceId,
      design_stage: 'BASIC',
      standard_profile_code: 'IEC_60534',
      fluid_phase: phase,
      // ⚠️ **两个流量各走各的相态**（TODO-274）⇒ ⇒ ⇒ 不该的那个**显式置 null**
      // ⇒ ⇒ ⇒（缺省与显式 null 同形 ⇒ 后端都当「没给」）。
      Q_m3h: phase === 'LIQUID' ? effectiveQ : null,
      Q_Nm3h: phase === 'LIQUID' ? null : effectiveQ,
      P1_pa: effectiveP1,
      P2_pa: p2Pa,
      T1_k: effectiveT1,
      source_stream_id: streamId,
      // ⚠️ **TWO_PHASE 与 GAS 同分支**（后端 `cv_engine` 的分流：非 LIQUID ⇒ 气相）
      // ⇒ ⇒ ⇒ 前端**必须**给气相字段 ⇒ ⇒ ⇒ 否则后端 422「缺少必填参数」。
      ...(phase === 'LIQUID'
        ? {
            SG: effectiveSg,
            dP_bar: dpBar,
            Pv: effectivePv,
            Pc: effectivePc,
            FL: fl,
            FF: 0.96,
            xT: null,
          }
        : {
            SG: null,
            dP_bar: null,
            Pv: null,
            Pc: null,
            FL: null,
            FF: null,
            M: effectiveM,
            Z: effectiveZ,
            gamma,
            dP_pa: dpPa,
            xT,
          }),
    };
    try {
      const r = onCalculateProp ? onCalculateProp(req) : await cvApi.calculate(req);
      if (!r) {
        setError('计算失败：返回空');
        setResult(null);
        setCalcBody(null);
        setSavedInfo(null);
        return;
      }
      setResult(r);
      setCalcBody(req);
      setSavedInfo(null);
    } catch (err: unknown) {
      const env = extractPcsError(err);
      setError(env.message ?? '计算失败');
      setResult(null);
      setCalcBody(null);
      setSavedInfo(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async () => {
    if (savedInfo) return savedInfo;
    if (!calcBody) return null;
    setSaving(true);
    setError(null);
    try {
      const data: CvCalculateResponse = await cvApi.saveResult(calcBody);
      const info = {
        id: data.cv_result_id,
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
      await recordActionsApi.submitApproval('CvResult', info.id);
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
      <div data-testid="cv-compute-page">
        <PageHeader title="CV 控制阀计算" actions={null} />
        <ScopeNotice error={scopeError} />
      </div>
    );
  }

  return (
    <div data-testid="cv-compute-page">
      <PageHeader
        title="CV 控制阀计算"
        actions={
          <Space>
            <Button
              type="primary"
              data-testid="cv-calculate"
              onClick={handleCalculate}
              loading={calculating}
            >
              计算
            </Button>
            <Button
              data-testid="cv-save"
              loading={saving}
              disabled={!result || !calcBody || Boolean(savedInfo) || submitting}
              onClick={() => void handleSave()}
            >
              保存
            </Button>
            <Button
              type="primary"
              data-testid="cv-submit-review"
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
                data-testid="cv-save-status"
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
          <Card title="输入条件（IEC 60534-2-1 + C-24 Masonelian fl）" size="small">
            <Form layout="vertical">
              <Form.Item label="源物流（outlet.upstream_stream_id 锚点）" required>
                <Select
                  data-testid="cv-stream-select"
                  placeholder="选择物流"
                  value={streamId}
                  onChange={setStreamId}
                  options={calcStreams.map((s) => ({
                    value: s.stream_id,
                    label: computeStreamLabel(s),
                  }))}
                />
              </Form.Item>
              <Form.Item
                label="流体相态"
                required
                extra={streamPhase ? '自动取自所选物流相态' : undefined}
              >
                <Select
                  data-testid="cv-phase-select"
                  value={phase}
                  disabled={streamPhase != null}
                  className={streamPhase != null ? 'value-reference' : undefined}
                  onChange={(v) => setManualPhase(v)}
                  options={PHASE_OPTIONS}
                />
              </Form.Item>
              {phase === 'LIQUID' ? (
                <NumberField
                  label="体积流量 Q（m³/h）"
                  testId="cv-q"
                  value={effectiveQ}
                  step={1}
                  min={0}
                  disabled={streamLiquidQ != null}
                  className={streamLiquidQ != null ? 'value-reference' : undefined}
                  extra={streamLiquidQ != null ? '自动取自所选物流' : undefined}
                  onChange={setQM3h}
                />
              ) : (
                <NumberField
                  label="标况体积流量 Q（N·m³/h）"
                  testId="cv-q-nm3h"
                  value={effectiveQ}
                  step={10}
                  min={0}
                  disabled={streamGasQ != null}
                  className={streamGasQ != null ? 'value-reference' : undefined}
                  extra={streamGasQ != null ? '自动取自所选物流' : undefined}
                  onChange={setQNm3h}
                />
              )}
              <NumberField
                label="阀前绝压 P1（Pa）"
                testId="cv-p1"
                value={effectiveP1}
                step={10000}
                min={0}
                disabled={streamP1Pa != null}
                className={streamP1Pa != null ? 'value-reference' : undefined}
                extra={streamP1Pa != null ? '自动取自所选物流（MPaG → 绝压 Pa）' : undefined}
                onChange={setP1Pa}
              />
              <NumberField label="阀后绝压 P2（Pa）" testId="cv-p2" value={p2Pa} step={10000} min={0} onChange={setP2Pa} />
              <NumberField
                label="入口温度 T1（K）"
                testId="cv-t1"
                value={effectiveT1}
                step={1}
                min={0}
                disabled={streamTempK != null}
                className={streamTempK != null ? 'value-reference' : undefined}
                extra={streamTempK != null ? '自动取自所选物流' : undefined}
                onChange={setT1K}
              />

              {phase === 'LIQUID' && (
                <div data-testid="cv-liquid-fields">
                  <Typography.Title level={5} style={{ marginTop: 8 }}>
                    液相分支（LIQUID）
                  </Typography.Title>
                  <NumberField
                    label="相对密度 SG（ρ/1000）"
                    testId="cv-sg"
                    value={effectiveSg}
                    step={0.05}
                    min={0}
                    disabled={streamSg != null}
                    className={streamSg != null ? 'value-reference' : undefined}
                    extra={streamSg != null ? '自动取自所选物流' : undefined}
                    onChange={setSg}
                  />
                  <NumberField
                    label="压差 dP（bar）"
                    testId="cv-dp-bar"
                    value={dpBar}
                    step={0.1}
                    disabled
                    className="value-calculated"
                    extra="自动由 P1 − P2 计算"
                  />
                  <NumberField
                    label="蒸汽压 Pv（Pa，阻塞判定）"
                    testId="cv-pv"
                    value={effectivePv}
                    step={100}
                    min={0}
                    disabled={streamPvPa != null}
                    className={streamPvPa != null ? 'value-reference' : undefined}
                    extra={streamPvPa != null ? '自动取自所选物流' : undefined}
                    onChange={setPvPa}
                  />
                  <NumberField
                    label="临界压力 Pc（Pa，阻塞判定）"
                    testId="cv-pc"
                    value={effectivePc}
                    step={100000}
                    min={0}
                    disabled={streamPcPa != null}
                    className={streamPcPa != null ? 'value-reference' : undefined}
                    extra={streamPcPa != null ? '自动取自所选物流' : undefined}
                    onChange={setPcPa}
                  />
                  <NumberField label="FL 压力恢复系数（默认 0.9）" testId="cv-fl" value={fl} step={0.05} min={0} onChange={setFl} />
                </div>
              )}

              {phase !== 'LIQUID' && (
                <div data-testid="cv-gas-fields">
                  <Typography.Title level={5} style={{ marginTop: 8 }}>
                    气相分支（GAS{phase === 'TWO_PHASE' ? ' · TWO_PHASE 按气相近似' : ''}）
                  </Typography.Title>
                  <NumberField
                    label="分子量 M（kg/kmol）"
                    testId="cv-m"
                    value={effectiveM}
                    step={0.5}
                    min={0}
                    disabled={streamM != null}
                    className={streamM != null ? 'value-reference' : undefined}
                    extra={streamM != null ? '自动取自所选物流' : undefined}
                    onChange={setM}
                  />
                  <NumberField
                    label="压缩因子 Z"
                    testId="cv-z"
                    value={effectiveZ}
                    step={0.01}
                    min={0}
                    disabled={streamZ != null}
                    className={streamZ != null ? 'value-reference' : undefined}
                    extra={streamZ != null ? '自动取自所选物流' : undefined}
                    onChange={setZ}
                  />
                  <NumberField label="绝热指数 γ（Cp/Cv）" testId="cv-gamma" value={gamma} step={0.05} min={0} onChange={setGamma} />
                  <NumberField
                    label="压差 dP（Pa）"
                    testId="cv-dp-pa"
                    value={dpPa}
                    step={10000}
                    disabled
                    className="value-calculated"
                    extra="自动由 P1 − P2 计算"
                  />
                  <NumberField label="临界压差比 xT（典型 0.4~0.8）" testId="cv-xt" value={xT} step={0.05} min={0} onChange={setXT} />
                </div>
              )}
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" className="calc-result" data-testid="cv-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="cv-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={6}>
                    <Statistic title="计算 Cv" value={coerceNum(result.Cv_calculated)} precision={3} />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="选定 Cv（标准系列）"
                      value={result.Cv_selected != null ? coerceNum(result.Cv_selected) : '—'}
                      precision={3}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="噪音（dB(A)，IEC 60534-8-3）"
                      value={result.noise_sil_db != null ? coerceNum(result.noise_sil_db) : '—'}
                      precision={1}
                    />
                  </Col>
                  <Col span={6}>
                    <div style={{ paddingTop: 12 }}>
                      <BoolTag value={result.choked} label="阻塞流" />
                      <BoolTag value={result.cavitation} label="空化" />
                      <BoolTag value={result.flashing} label="闪蒸" />
                    </div>
                  </Col>
                </Row>

                <Typography.Title level={5} style={{ marginTop: 16 }}>
                  P6-4 Masonelian fl（C-24；仅 LIQUID 路径填充）
                </Typography.Title>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="Masonelian fl 修正系数"
                      value={result.fl != null ? coerceNum(result.fl) : '—'}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="闪蒸蒸汽量（kg/s）"
                      value={
                        result.flash_steam_rate_kg_s != null
                          ? coerceNum(result.flash_steam_rate_kg_s)
                          : '—'
                      }
                      precision={6}
                    />
                  </Col>
                  <Col span={8}>
                    <div style={{ paddingTop: 12 }}>
                      <Tag data-testid="cv-masonelian-model">
                        {result.masonelian_model ?? 'N/A（GAS 路径无闪蒸修正）'}
                      </Tag>
                    </div>
                  </Col>
                </Row>

                <Typography.Paragraph type="secondary" style={{ marginTop: 12 }}>
                  {savedInfo ? (
                    <>
                      记录 {savedInfo.id} · {result.standard_profile_code} ·{' '}
                      {result.design_stage} · hash {savedInfo.recordHash}
                    </>
                  ) : (
                    <>
                      {result.standard_profile_code} · {result.design_stage}（未保存）
                    </>
                  )}
                </Typography.Paragraph>

                {/* ⚠️ **近似说明**（TODO-274）—— TWO_PHASE 走的是**气相近似分支**
                    ⇒ ⇒ ⇒ 不显示 ⇒ ⇒ ⇒ 用户会把近似值当精确值用（静默降级）。*/}
                {result.approximation_note && (
                  <Alert
                    type="warning"
                    showIcon
                    style={{ marginTop: 8 }}
                    data-testid="cv-approximation-note"
                    message={result.approximation_note}
                  />
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  选择物流 + 相态后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default CvComputePage;
