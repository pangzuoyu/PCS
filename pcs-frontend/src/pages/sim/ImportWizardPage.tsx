/**
 * ImportWizardPage — SIM 物流导入向导（P45-3-1 / Task 28 极简版 · **TODO-243 接上真链路**）。
 *
 * SPEC §7.7.3：
 * - 4 步骤：上传 → 字段映射 → 预览 → 确认
 * - 每步可前进/后退/跳过/确认
 *
 * ## TODO-243：此前是**纯骨架**（零网络调用）
 *
 * ⇒ ⇒ ⇒ 后端 Excel 模板的「模板信息」sheet（`template_version`）
 * 与预览里的 `warnings`（含 TODO-244 的**多余列点名**）在前端**看不见**
 * ⇒ ⇒ ⇒ 用户不知道自己上传的是哪个版本的文件、也不知道丢了哪几列。
 *
 * ⇒ ⇒ ⇒ 现在：上传 ⇒ **真调** `POST /imports/excel/preview`
 * ⇒ ⇒ ⇒ ⇒ 预览步骤显示**模板版本** + **warnings**
 * ⇒ ⇒ ⇒ 「下载模板」⇒ 真调 `GET /imports/excel/template`
 * ⇒ ⇒ ⇒ 「确认导入」⇒ 有 `import_id` 时真调 `POST /imports/excel/commit`
 *
 * 字段映射步：V1 由后端模板/解析规则自动完成，页面只读展示已映射的 SIM 字段
 * 与首条示例值（自定义列映射仍留后续版本）；上传成功后先进入字段映射步，
 * 用户确认映射后前进到预览步。
 */
import { useState } from 'react';
import { Alert, Button, Empty, Radio, Space, Steps, Table, Tag, Typography, Upload } from 'antd';
import { InboxOutlined } from '@ant-design/icons';

import { importApi, type StreamImportResult } from '../../api/imports';
import { errorText } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';

const { Dragger } = Upload;

interface Props {
  /**
   * 用户点了「确认导入」。
   *
   * ⚠️ **语义 = 「用户确认了」**（不是「导入成功了」）⇒ ⇒ ⇒
   * **不论**有没有可提交的内容都会调 ⇒ ⇒ ⇒ 父组件用它做收尾（如刷新列表）。
   */
  onConfirm?: () => void;
}

type SourceKind = 'excel' | 'proii';

const STEP_ITEMS = [
  { title: '上传', description: '上传 Excel / CSV 或 PRO/II 文件' },
  { title: '字段映射', description: '映射到 SIM 字段' },
  { title: '预览', description: '预览待导入数据' },
  { title: '确认', description: '确认导入' },
];

/**
 * 导入结果的 **Alert 类型**（TODO-300 #8）。
 *
 * ⚠️ 此前**恒** `success` ⇒ ⇒ ⇒ 「一条都没落库」也弹**绿色**「导入完成」
 * ⇒ ⇒ ⇒ 用户以为成功 ⇒ ⇒ ⇒ 静默丢数据。
 *
 * | 情形 | 类型 |
 * |---|---|
 * | 三项计数**全 0** | `error`（啥也没落库）|
 * | 落库 **0** 条（但有不可靠/跳过）| `error`（一条都没成）|
 * | 有落库 **且**有不可靠/跳过 | `warning` |
 * | 全部落库 | `success` |
 */
function resultAlertType(result: StreamImportResult): 'success' | 'warning' | 'error' {
  const { committed_count, unreliable_count, skipped_count } = result;
  if (committed_count <= 0) return 'error';
  if (unreliable_count > 0 || skipped_count > 0) return 'warning';
  return 'success';
}


/**
 * 预览内容（**契约里是裸 dict** ⇒ 这里只取**要显示的**那几个字段）。
 *
 * ⚠️ `preview` 在契约里是 `{[key: string]: unknown}` ⇒ ⇒ ⇒ 读字段**必须**
 * **防御性**（类型不保证 · 后端可能换形状）⇒ ⇒ ⇒ 缺的一律**兜底**。
 */
interface PreviewSummary {
  /** 模板版本（`null` = 文件**没标**版本 ⇒ 显示「未标注」，**不猜**）。 */
  templateVersion: string | null;
  /** PRO/II 收敛状态（Excel 无此概念 ⇒ `null`）。 */
  convergenceStatus: string | null;
  /** 解析/冲突告警（含 TODO-244 的**多余列点名**）。 */
  warnings: string[];
  /** 预览阶段 ConflictResolver 的结构化冲突（BLOCK 会阻断 commit）。 */
  conflicts: PreviewConflict[];
  /** 待导入物流条数。 */
  streamCount: number;
  /** 自动映射后的 SIM 字段（按 union 键生成，取首条非空值作示例）。 */
  mappedFields: MappingField[];
}

interface PreviewConflict {
  level: 'BLOCK' | 'WARN' | 'INFO';
  code: string;
  message: string;
  streamName?: string;
  field?: string;
}

interface MappingField {
  key: string;
  label: string;
  value: string;
}

const MAPPING_FIELD_LABEL: Record<string, string> = {
  stream_name: '物流名称',
  phase: '相态',
  raw_phase: '原始相态',
  temp: '温度 (°C)',
  press: '压力 (MPaG)',
  mass_flow: '质量流量 (kg/h)',
  composition_json: '组成（摩尔分率）',
  case_type: '工况类型',
  data_mode: '数据模式',
  source: '来源通道',
  source_type: '产出方式',
  import_source_version: '来源版本',
  import_original_row: '原始行号',
  atmosphere_pa: '基准大气压 (Pa)',
  is_unreliable: '不可靠标记',
  is_mixed_phase: '混合相标记',
};

function formatMappingValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'boolean') return value ? '是' : '否';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

function buildMappedFields(streams: unknown[]): MappingField[] {
  const records = streams.filter(
    (s): s is Record<string, unknown> => typeof s === 'object' && s !== null,
  );
  const keys: string[] = [];
  for (const r of records) {
    for (const k of Object.keys(r)) {
      if (!keys.includes(k)) keys.push(k);
    }
  }
  return keys.map((key) => {
    let sample: unknown;
    for (const r of records) {
      if (r[key] !== null && r[key] !== undefined && r[key] !== '') {
        sample = r[key];
        break;
      }
    }
    return { key, label: MAPPING_FIELD_LABEL[key] ?? key, value: formatMappingValue(sample) };
  });
}

function summarizePreview(preview: Record<string, unknown> | undefined): PreviewSummary {
  const rawVersion = preview?.template_version;
  const version =
    typeof rawVersion === 'string' && rawVersion.trim() !== '' ? rawVersion.trim() : null;
  const rawConvergence = preview?.convergence_status;
  const convergence =
    typeof rawConvergence === 'string' && rawConvergence.trim() !== '' && rawConvergence !== 'N/A'
      ? rawConvergence.trim()
      : null;
  const rawWarnings = preview?.warnings;
  const warnings = Array.isArray(rawWarnings) ? rawWarnings.map((w) => String(w)) : [];
  const conflicts = parseConflicts(preview?.conflict_report);
  const rawStreams = preview?.preview_streams;
  const streamCount = Array.isArray(rawStreams) ? rawStreams.length : 0;
  const mappedFields = buildMappedFields(Array.isArray(rawStreams) ? rawStreams : []);
  return {
    templateVersion: version,
    convergenceStatus: convergence,
    warnings,
    conflicts,
    streamCount,
    mappedFields,
  };
}

function parseConflicts(raw: unknown): PreviewConflict[] {
  if (typeof raw !== 'object' || raw === null) return [];
  const report = raw as Record<string, unknown>;
  const buckets: Array<{ key: string; level: PreviewConflict['level'] }> = [
    { key: 'blocks', level: 'BLOCK' },
    { key: 'warnings', level: 'WARN' },
    { key: 'infos', level: 'INFO' },
  ];
  const out: PreviewConflict[] = [];
  for (const { key, level } of buckets) {
    const list = report[key];
    if (!Array.isArray(list)) continue;
    for (const item of list) {
      if (typeof item !== 'object' || item === null) continue;
      const rec = item as Record<string, unknown>;
      const levelRaw = typeof rec.level === 'string' ? rec.level.toUpperCase() : level;
      out.push({
        level:
          levelRaw === 'BLOCK' || levelRaw === 'WARN' || levelRaw === 'INFO'
            ? levelRaw
            : level,
        code: typeof rec.code === 'string' ? rec.code : '',
        message: typeof rec.message === 'string' ? rec.message : '',
        streamName: typeof rec.stream_name === 'string' ? rec.stream_name : undefined,
        field: typeof rec.field === 'string' ? rec.field : undefined,
      });
    }
  }
  return out;
}

/**
 * ⚠️ **统一走 `src/api/errors.ts` 的 `errorText`**（评审 MINOR · 2026-12-14）。
 *
 * 此前这个文件**自己抄了一份** `errorText(e)`（只取 `e.message`）⇒ ⇒ ⇒
 * axios 的 `e.message` 是 `"Request failed with status code 422"`
 * ⇒ ⇒ ⇒ **后端的中文原文被顶掉**（用户看到机器串，看不懂哪里错了）。
 *
 * ⇒ 改用共享实现：信封里有 `message` ⇒ 显示**后端原文**（带 code 前缀）；
 * 没有信封（网络错误等）⇒ 显示**调用点自己的兜底文案**（全仓同一口径）。
 */

export function ImportWizardPage({ onConfirm }: Props): JSX.Element {
  const { projectId } = useProjectScope();
  const [step, setStep] = useState(0);
  const [sourceKind, setSourceKind] = useState<SourceKind>('excel');
  const [outFile, setOutFile] = useState<File | null>(null);
  const [inpFile, setInpFile] = useState<File | null>(null);
  const [importId, setImportId] = useState<string | null>(null);
  const [summary, setSummary] = useState<PreviewSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<StreamImportResult | null>(null);

  /** 切换导入来源 ⇒ 清空上一来源的预览状态。 */
  const handleSourceChange = (kind: SourceKind): void => {
    setSourceKind(kind);
    setOutFile(null);
    setInpFile(null);
    setImportId(null);
    setSummary(null);
    setResult(null);
    setError(null);
    setStep(0);
  };

  /** 上传 ⇒ 预览（stateful）⇒ 落 `sim_imports` ⇒ 拿到 `import_id`。 */
  const handleUpload = async (file: File): Promise<void> => {
    if (!projectId) {
      setError('没有可用的项目作用域（先在顶栏选一个项目）');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await importApi.previewExcel(projectId, file);
      setImportId(res.import_id);
      setSummary(summarizePreview(res.preview));
      setStep(1);
    } catch (e) {
      setError(errorText(e, '上传失败'));
    } finally {
      setBusy(false);
    }
  };

  /** PRO/II 预览：`.out` 必选、`.inp` 可选。 */
  const handleProiiPreview = async (): Promise<void> => {
    if (!projectId) {
      setError('没有可用的项目作用域（先在顶栏选一个项目）');
      return;
    }
    if (!outFile) {
      setError('请先选择 PRO/II .out 输出文件');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await importApi.previewProii(projectId, outFile, inpFile);
      setImportId(res.import_id);
      setSummary(summarizePreview(res.preview));
      setStep(1);
    } catch (e) {
      setError(errorText(e, '上传失败'));
    } finally {
      setBusy(false);
    }
  };

  /** 下载 Excel 模板（后端生成 v2 单工作表转置模板）。 */
  const handleDownload = async (): Promise<void> => {
    if (!projectId) {
      setError('没有可用的项目作用域（先在顶栏选一个项目）');
      return;
    }
    setError(null);
    try {
      const blob = await importApi.downloadTemplate(projectId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'pcs_stream_import_template.xlsx';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(errorText(e, '模板下载失败'));
    }
  };

  /** 确认导入（stateful commit）⇒ 有 `import_id` 时才真提交。 */
  const handleConfirm = async (): Promise<void> => {
    onConfirm?.();
    if (!projectId || !importId) return;
    setBusy(true);
    setError(null);
    try {
      const res =
        sourceKind === 'proii'
          ? await importApi.commitProii(projectId, importId)
          : await importApi.commitExcel(projectId, importId);
      setResult(res);
    } catch (e) {
      setError(errorText(e, '导入失败'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="import-wizard-page">
      <Typography.Title level={3}>SIM 物流导入向导</Typography.Title>

      <Steps
        data-testid="import-wizard-steps"
        current={step}
        items={STEP_ITEMS.map((s, i) => ({
          title: s.title,
          description: s.description,
          key: i,
        }))}
      />

      {error && (
        <Alert
          data-testid="import-wizard-error"
          type="error"
          showIcon
          message={error}
          style={{ marginTop: 16 }}
        />
      )}

      <div style={{ marginTop: 24, minHeight: 240 }}>
        {step === 0 && (
          <div data-testid="import-wizard-step-upload">
            <Space direction="vertical" style={{ width: '100%' }}>
              <Radio.Group
                data-testid="import-wizard-source"
                value={sourceKind}
                onChange={(e) => handleSourceChange(e.target.value as SourceKind)}
              >
                <Radio value="excel" data-testid="import-wizard-source-excel">
                  Excel 模板（.xlsx）
                </Radio>
                <Radio value="proii" data-testid="import-wizard-source-proii">
                  PRO/II 输出文件（.out / .inp）
                </Radio>
              </Radio.Group>

              {sourceKind === 'excel' ? (
                <>
                  <Button
                    data-testid="import-wizard-download-template"
                    onClick={() => void handleDownload()}
                    disabled={!projectId}
                  >
                    下载 Excel 模板
                  </Button>
                  <Dragger
                    multiple={false}
                    disabled={busy}
                    accept=".xlsx,.csv"
                    beforeUpload={(file) => {
                      void handleUpload(file as unknown as File);
                      return false;
                    }}
                  >
                    <p className="ant-upload-drag-icon">
                      <InboxOutlined />
                    </p>
                    <p>点击或拖拽文件到此区域上传（仅 Excel / CSV）</p>
                  </Dragger>
                </>
              ) : (
                <div data-testid="import-wizard-proii-upload">
                  <Space direction="vertical" style={{ width: '100%' }}>
                    <Dragger
                      data-testid="import-wizard-out-upload"
                      multiple={false}
                      disabled={busy}
                      accept=".out"
                      fileList={outFile ? [{ uid: '-out', name: outFile.name }] : []}
                      beforeUpload={(file) => {
                        setOutFile(file as unknown as File);
                        return false;
                      }}
                    >
                      <p className="ant-upload-drag-icon">
                        <InboxOutlined />
                      </p>
                      <p>
                        上传 PRO/II <strong>.out</strong> 输出文件（必选）
                      </p>
                    </Dragger>
                    <Dragger
                      data-testid="import-wizard-inp-upload"
                      multiple={false}
                      disabled={busy}
                      accept=".inp"
                      fileList={inpFile ? [{ uid: '-inp', name: inpFile.name }] : []}
                      beforeUpload={(file) => {
                        setInpFile(file as unknown as File);
                        return false;
                      }}
                    >
                      <p className="ant-upload-drag-icon">
                        <InboxOutlined />
                      </p>
                      <p>
                        上传 PRO/II <strong>.inp</strong> 输入文件（可选；仅 .out 也可解析）
                      </p>
                    </Dragger>
                    <Button
                      type="primary"
                      data-testid="import-wizard-proii-preview"
                      loading={busy}
                      disabled={!outFile || !projectId}
                      onClick={() => void handleProiiPreview()}
                    >
                      解析并预览
                    </Button>
                  </Space>
                </div>
              )}
            </Space>
          </div>
        )}
        {step === 1 && (
          <div data-testid="import-wizard-step-mapping">
            {summary && summary.mappedFields.length > 0 ? (
              <Space direction="vertical" style={{ width: '100%' }}>
                <Alert
                  type="info"
                  showIcon
                  message="字段映射已按导入模板自动完成（V1 只读；自定义映射规则留后续版本）"
                />
                <Table
                  data-testid="import-wizard-mapping-table"
                  size="small"
                  rowKey="key"
                  pagination={false}
                  columns={[
                    { title: 'SIM 字段', dataIndex: 'label', key: 'label' },
                    { title: '字段键', dataIndex: 'key', key: 'key' },
                    { title: '映射值（示例）', dataIndex: 'value', key: 'value' },
                  ]}
                  dataSource={summary.mappedFields}
                />
              </Space>
            ) : summary ? (
              <Empty description="预览结果中没有可映射的物流字段" />
            ) : (
              <Empty description="请先上传文件以查看自动字段映射" />
            )}
          </div>
        )}
        {step === 2 && (
          <div data-testid="import-wizard-step-preview">
            {summary ? (
              <Space direction="vertical" style={{ width: '100%' }}>
                {sourceKind === 'excel' ? (
                  <div data-testid="import-wizard-template-version">
                    模板版本：
                    <Typography.Text strong>
                      {summary.templateVersion ?? '未标注'}
                    </Typography.Text>
                  </div>
                ) : (
                  <div data-testid="import-wizard-convergence">
                    收敛状态：
                    <Typography.Text strong>
                      {summary.convergenceStatus ?? '未标注'}
                    </Typography.Text>
                  </div>
                )}
                <div data-testid="import-wizard-stream-count">
                  待导入物流：<strong>{summary.streamCount}</strong> 条
                </div>
                <div data-testid="import-wizard-warnings">
                  {summary.warnings.length === 0 ? (
                    <Typography.Text type="secondary">无告警</Typography.Text>
                  ) : (
                    <ul style={{ margin: 0, paddingLeft: 20 }}>
                      {summary.warnings.map((w) => (
                        <li key={w}>{w}</li>
                      ))}
                    </ul>
                  )}
                </div>
                {summary.conflicts.length > 0 && (
                  <Space direction="vertical" style={{ width: '100%' }}>
                    {summary.conflicts.some((c) => c.level === 'BLOCK') && (
                      <Alert
                        type="error"
                        showIcon
                        data-testid="import-wizard-blocks"
                        message="存在阻止导入的冲突，请修正源文件后重新上传预览"
                      />
                    )}
                    <Table
                      data-testid="import-wizard-conflicts"
                      size="small"
                      rowKey={(c) =>
                        `${c.level}-${c.code}-${c.streamName ?? ''}-${c.field ?? ''}-${c.message}`
                      }
                      pagination={false}
                      columns={[
                        {
                          title: '级别',
                          dataIndex: 'level',
                          width: 80,
                          render: (level: PreviewConflict['level']) => (
                            <Tag color={level === 'BLOCK' ? 'red' : level === 'WARN' ? 'orange' : 'blue'}>
                              {level}
                            </Tag>
                          ),
                        },
                        { title: '物流', dataIndex: 'streamName', width: 120, render: (v?: string) => v ?? '—' },
                        { title: '字段', dataIndex: 'field', width: 120, render: (v?: string) => v ?? '—' },
                        { title: '代码', dataIndex: 'code', width: 140, render: (v: string) => v || '—' },
                        { title: '说明', dataIndex: 'message' },
                      ]}
                      dataSource={summary.conflicts}
                    />
                  </Space>
                )}
              </Space>
            ) : (
              <Empty description="尚未生成预览" />
            )}
          </div>
        )}
        {step === 3 && (
          <div data-testid="import-wizard-step-confirm">
            {result === null ? (
              <Empty
                data-testid="import-wizard-confirm-hint"
                description={
                  summary?.conflicts.some((c) => c.level === 'BLOCK')
                    ? '存在阻止导入的冲突，请返回上一步查看并修正源文件后重新上传'
                    : '确认后提交导入；不可靠 / 跳过的物流将在结果中逐项计数'
                }
              />
            ) : (
              <Alert
                type={resultAlertType(result)}
                data-testid="import-result-alert"
                data-alert-type={resultAlertType(result)}
                showIcon
                message={
                  /* ⚠️ **文案跟着类型走** —— 「导入完成」配**红色**是自相矛盾 */
                  resultAlertType(result) === 'error'
                    ? `导入未完成：成功落库 ${result.committed_count} 条`
                    : `导入完成：成功落库 ${result.committed_count} 条`
                }
                /* ⚠️ antd v5 的 `Alert` **不渲染 children** ⇒ ⇒ ⇒ 用 `description` */
                description={
                  /* ⚠️ **三个计数全显示**（TODO-296 · 裁决 2026-12-14 §6）——
                    契约里 `committed_count` / `unreliable_count` / `skipped_count`
                    **一直都有**，此前页面**只显示**第一个 ⇒ ⇒ ⇒ 「有 3 条不可靠」
                    用户看不到 ⇒ ⇒ ⇒ **零值也显示**（隐藏「跳过 0 条」= 用户
                    不知道还有这一档）⇒ ⇒ ⇒ **非零高亮**。 */
                  <>
                  <Space data-testid="import-result-counts" size="small" wrap>
                    <Tag
                      color={result.committed_count > 0 ? 'green' : undefined}
                      data-testid="import-result-committed"
                      data-nonzero={result.committed_count > 0 ? 'true' : 'false'}
                    >
                      成功落库 {result.committed_count}
                    </Tag>
                    <Tag
                      color={result.unreliable_count > 0 ? 'orange' : undefined}
                      data-testid="import-result-unreliable"
                      data-nonzero={result.unreliable_count > 0 ? 'true' : 'false'}
                    >
                      不可靠 {result.unreliable_count}
                    </Tag>
                    <Tag
                      /* ⚠️ **不设色**（TODO-300 #8）—— antd v5 **无 `grey` 预设** ⇒
                      * 「灰」只能是**无色默认**；而 `gold`（金色）语义留给
                      * 「不可靠」那一档（orange）⇒ ⇒ ⇒ 跳过档**不带颜色**，
                      * 非零与否看 `data-nonzero` + 数字本身。 */
                      color={undefined}
                      data-testid="import-result-skipped"
                      data-nonzero={result.skipped_count > 0 ? 'true' : 'false'}
                    >
                      跳过 {result.skipped_count}
                    </Tag>
                  </Space>
                  {result.warnings && result.warnings.length > 0 && (
                    <ul data-testid="import-result-warnings">
                      {result.warnings.map((w) => (
                        <li key={w}>{w}</li>
                      ))}
                    </ul>
                  )}
                  </>
                }
              />
            )}
          </div>
        )}
      </div>

      <Space style={{ marginTop: 16 }}>
        <Button
          data-testid="import-wizard-prev"
          disabled={step === 0}
          onClick={() => setStep((s) => Math.max(0, s - 1))}
        >
          上一步
        </Button>
        {step < STEP_ITEMS.length - 1 ? (
          <Button
            type="primary"
            data-testid="import-wizard-next"
            onClick={() => setStep((s) => Math.min(STEP_ITEMS.length - 1, s + 1))}
          >
            下一步
          </Button>
        ) : (
          <Button
            type="primary"
            data-testid="import-wizard-confirm"
            loading={busy}
            disabled={Boolean(summary?.conflicts.some((c) => c.level === 'BLOCK'))}
            onClick={() => void handleConfirm()}
          >
            确认导入
          </Button>
        )}
      </Space>
    </div>
  );
}

export default ImportWizardPage;
