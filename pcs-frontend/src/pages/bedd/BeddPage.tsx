/**
 * BeddPage — BEDD 文档（P10-H · T2 · TODO-195 · SPEC §7.5）。
 *
 * ## 数据源与形状
 *
 * - 生效文档：`GET /projects/{project_id}/bedd`（含待处理版本摘要）
 * - 表单：`GET /meta/ui-schema/bedd`（分组 Tab 编辑）
 * - 写路径：手工保存 / 文件导入都先创建新版本并送审，批准后生效
 * - 审批：`RecordActions` 复用通用 9 态工作流（module=BeddRevision）
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Drawer,
  Modal,
  Space,
  Spin,
  Table,
  Tabs,
  Tag,
  Typography,
  Upload,
  message,
} from 'antd';
import type { UploadFile } from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { RecordActions } from '../../components/common/RecordActions';
import { StateBadge } from '../../components/common/StateBadge';
import { SchemaForm, type UiSchemaField } from '../../components/common/SchemaForm';
import {
  beddApi,
  type BeddChangeItem,
  type BeddDocument,
  type BeddImportPreviewResponse,
  type BeddRevisionResponse,
  type BeddRevisionSummary,
} from '../../api/pms';
import { metaApi } from '../../api/meta';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useAuth } from '../../store/auth';
import { projectsApi } from '../../api/projects';
import { UnitSystemSwitch } from './UnitSystemSwitch';
import {
  ElectricalSpecsEditor,
  UtilityStreamsEditor,
  type ElectricalSpec,
  type UtilityStreamSpec,
} from './UtilityEditors';
import type { UnitSystem } from '../../utils/units';
import type { RecordSignStatus } from '../../types/records';

/** 分组 key → 中文 Tab 名（与后端 `BEDD_GROUP_LABELS` 一致 ⇒ ⇒ 顺序也一致）。 */
const GROUP_LABELS: Record<string, string> = {
  meteorology: '气象',
  hydrology_geology: '水文地质',
  seismic: '地震',
  utilities: '公用工程',
  emission_limits: '排放限值',
  design_criteria: '设计准则',
  safety_fire: '安全消防',
  flare: '火炬',
  interface_conditions: '界面条件',
};

const MAX_IMPORT_BYTES = 20 * 1024 * 1024;
const IMPORT_ACCEPT = '.pdf,.docx,.xlsx';

const CHANGE_LABEL: Record<string, string> = {
  added: '新增',
  changed: '修改',
  removed: '删除',
};
/** 深色主题下的差异高亮：半透明底色 + 明确文字色，避免浅色底上的灰字不可读。 */
const CHANGE_COLOR: Record<string, string> = {
  added: 'rgba(82, 196, 26, 0.18)',
  changed: 'rgba(250, 173, 20, 0.18)',
  removed: 'rgba(255, 77, 79, 0.18)',
};
const DIFF_TEXT_COLOR = '#E6EDF3';
const STRUCTURED_WIDGETS = new Set(['UtilityStreams', 'ElectricalSpecs']);

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) {
    if (value.length === 0) return '—';
    if (value.every((item) => typeof item !== 'object' || item === null)) {
      return value.map((item) => formatValue(item)).join('、');
    }
    return value
      .map((item) => {
        if (item && typeof item === 'object') {
          const record = item as Record<string, unknown>;
          const label = record.name ?? record.stream_name ?? record.key ?? JSON.stringify(record);
          const key = record.key;
          return key && label !== key ? `${String(label)}（${String(key)}）` : String(label);
        }
        return String(item);
      })
      .join('；');
  }
  if (typeof value === 'object') {
    return Object.entries(value as Record<string, unknown>)
      .map(([k, v]) => `${k}: ${typeof v === 'object' ? JSON.stringify(v) : String(v)}`)
      .join('\n');
  }
  return JSON.stringify(value);
}

interface DiffTableProps {
  items: BeddChangeItem[];
  testId: string;
}

function DiffTable({ items, testId }: DiffTableProps): JSX.Element {
  return (
    <Table<BeddChangeItem>
      data-testid={testId}
      size="small"
      pagination={false}
      rowKey={(row) => `${row.group}.${row.field}`}
      dataSource={items}
      onRow={(row) => ({
        style: {
          background: CHANGE_COLOR[row.change_type] ?? CHANGE_COLOR.changed,
          color: DIFF_TEXT_COLOR,
        },
      })}
      columns={[
        {
          title: '分组',
          dataIndex: 'group_label',
          width: 100,
        },
        {
          title: '字段',
          dataIndex: 'label',
          width: 160,
        },
        {
          title: '变化',
          dataIndex: 'change_type',
          width: 72,
          render: (kind: string) => (
            <Tag
              color={
                kind === 'added' ? 'green' : kind === 'removed' ? 'red' : 'gold'
              }
            >
              {CHANGE_LABEL[kind] ?? kind}
            </Tag>
          ),
        },
        {
          title: '原值',
          dataIndex: 'old_value',
          render: (value: unknown) => (
            <Typography.Paragraph
              style={{ marginBottom: 0, whiteSpace: 'pre-wrap', color: DIFF_TEXT_COLOR }}
              ellipsis={{ rows: 3, expandable: true }}
            >
              {formatValue(value)}
            </Typography.Paragraph>
          ),
        },
        {
          title: '新值',
          dataIndex: 'new_value',
          render: (value: unknown) => (
            <Typography.Paragraph
              style={{ marginBottom: 0, whiteSpace: 'pre-wrap', color: DIFF_TEXT_COLOR }}
              ellipsis={{ rows: 3, expandable: true }}
            >
              {formatValue(value)}
            </Typography.Paragraph>
          ),
        },
      ]}
    />
  );
}

export function BeddPage(): JSX.Element {
  const { projectId, loading: scopeLoading, error: scopeError } = useProjectScope();
  const role = useAuth((s) => s.role);
  const reviewerOnly =
    role === 'CHECKER' || role === 'REVIEWER' || role === 'APPROVER';
  const [fields, setFields] = useState<UiSchemaField[]>([]);
  /** 分组 key → {字段 key: 值} */
  const [doc, setDoc] = useState<Record<string, Record<string, unknown>>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [pending, setPending] = useState<BeddRevisionSummary | null>(null);
  const [activeVersionNo, setActiveVersionNo] = useState<number | null>(null);
  const [activeAppliedAt, setActiveAppliedAt] = useState<string | null>(null);
  const [msg, msgCtx] = message.useMessage();
  // ⚠️ **单位制**（P10-K · W-4）—— 默认取项目的默认显示单位制
  const [projectUnitSystem, setProjectUnitSystem] = useState<UnitSystem>('SI');
  const [unitSystem, setUnitSystem] = useState<UnitSystem>('SI');

  // 导入预览
  const [importOpen, setImportOpen] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [preview, setPreview] = useState<BeddImportPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // 版本历史
  const [historyOpen, setHistoryOpen] = useState(false);
  const [revisions, setRevisions] = useState<BeddRevisionSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [selectedRevision, setSelectedRevision] =
    useState<BeddRevisionResponse | null>(null);

  const reload = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const [schema, res, project] = await Promise.all([
        metaApi.uiSchema('bedd'),
        beddApi.get(projectId),
        projectsApi.get(projectId).catch(() => null),
      ]);
      if (project?.unit_system) {
        setProjectUnitSystem(project.unit_system);
        setUnitSystem(project.unit_system);
      }
      setFields(schema.fields ?? []);
      const pendingSummary = (res.pending_revision ?? null) as BeddRevisionSummary | null;
      // 有进行中的待审批/退回版本时展示该版本的内容，而不是只显示尚未生效的旧文档
      let document = (res.document ?? {}) as Record<string, unknown>;
      if (pendingSummary?.revision_id) {
        try {
          const detail = await beddApi.getRevision(projectId, pendingSummary.revision_id);
          if (detail.document) {
            document = detail.document as Record<string, unknown>;
          }
        } catch {
          // 版本详情读取失败时回退到生效文档，不阻塞页面
        }
      }
      const next: Record<string, Record<string, unknown>> = {};
      for (const [group, values] of Object.entries(document)) {
        if (values && typeof values === 'object') {
          next[group] = { ...(values as Record<string, unknown>) };
        }
      }
      setDoc(next);
      setPending(pendingSummary);
      setActiveVersionNo(res.active_version_no ?? null);
      setActiveAppliedAt(res.active_applied_at ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'BEDD 文档加载失败');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  /** 按分组切 uiSchema 字段（路径前缀 = 分组）⇒ ⇒ 一个分组一个 Tab。 */
  const groups = useMemo(() => {
    const byGroup = new Map<string, UiSchemaField[]>();
    for (const field of fields) {
      const [group, ...rest] = field.path.split('.');
      if (rest.length === 0) continue;
      const bare: UiSchemaField = { ...field, path: rest.join('.') };
      byGroup.set(group, [...(byGroup.get(group) ?? []), bare]);
    }
    return [...byGroup.entries()];
  }, [fields]);

  // 只有进行中的版本阻塞新建；已退回版本可重提，也可继续修改后创建新版本
  const locked =
    pending?.sign_status === 'DRAFT' || pending?.sign_status === 'IN_APPROVAL';
  // 校对/审核角色只读：可查看待审批版本并执行审批动作，但不能编辑或提交新版本
  const readOnly = locked || reviewerOnly;

  async function handleSave(): Promise<void> {
    if (!projectId || readOnly) return;
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {};
      for (const [group, values] of Object.entries(doc)) {
        const cleaned = Object.fromEntries(
          Object.entries(values).filter(
            ([, v]) =>
              v !== null &&
              v !== undefined &&
              v !== '' &&
              !(Array.isArray(v) && v.length === 0),
          ),
        );
        if (Object.keys(cleaned).length > 0) payload[group] = cleaned;
      }
      await beddApi.put(projectId, payload as BeddDocument);
      msg.success('已创建待审批版本，批准后生效');
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '保存失败');
    } finally {
      setSaving(false);
    }
  }

  function resetImport(): void {
    setImportFile(null);
    setFileList([]);
    setPreview(null);
    setPreviewLoading(false);
    setSubmitting(false);
  }

  async function runPreview(file: File): Promise<void> {
    if (!projectId) return;
    const lower = file.name.toLowerCase();
    if (!['.pdf', '.docx', '.xlsx'].some((suffix) => lower.endsWith(suffix))) {
      msg.error('仅支持 .pdf、.docx、.xlsx 格式');
      resetImport();
      return;
    }
    if (file.size > MAX_IMPORT_BYTES) {
      msg.error('文件超过 20 MB 上限');
      resetImport();
      return;
    }
    setImportFile(file);
    setPreview(null);
    setPreviewLoading(true);
    try {
      const result = await beddApi.importPreview(projectId, file);
      setPreview(result);
      if ((result.diff ?? []).length === 0) {
        msg.info('文件内容与当前生效版本一致，没有变化');
      }
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '文件解析失败');
      resetImport();
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleConfirmImport(): Promise<void> {
    if (!projectId || !preview || !importFile || previewLoading) return;
    setSubmitting(true);
    try {
      await beddApi.createRevision(projectId, {
        document: preview.proposed_document as BeddDocument,
        source_type: 'IMPORT',
        source_filename: preview.source_filename,
        source_format: preview.format,
        source_extract: preview.source_extract as Record<string, unknown> | null,
        warnings: preview.warnings as Array<Record<string, string>> | null,
      });
      msg.success('已导入并创建待审批版本，批准后生效');
      setImportOpen(false);
      resetImport();
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '导入失败');
    } finally {
      setSubmitting(false);
    }
  }

  async function loadRevisions(): Promise<void> {
    if (!projectId) return;
    setHistoryLoading(true);
    try {
      const res = await beddApi.listRevisions(projectId);
      setRevisions(res.items ?? []);
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '版本历史加载失败');
    } finally {
      setHistoryLoading(false);
    }
  }

  async function openHistory(): Promise<void> {
    setSelectedRevision(null);
    setHistoryOpen(true);
    await loadRevisions();
  }

  async function selectRevision(revisionId: string): Promise<void> {
    if (!projectId) return;
    try {
      setSelectedRevision(await beddApi.getRevision(projectId, revisionId));
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '版本详情加载失败');
    }
  }

  if (scopeError) {
    return (
      <div data-testid="bedd-page">
        <PageHeader title="BEDD 文档" module="CONFIG" actions={null as unknown as undefined} />
        <Alert
          type="warning"
          showIcon
          data-testid="bedd-scope-error"
          message="没有可用的项目作用域"
          description={scopeError}
        />
      </div>
    );
  }

  const previewDiff = preview?.diff ?? [];
  const previewWarnings = preview?.warnings ?? [];

  return (
    <div data-testid="bedd-page">
      <PageHeader
        title="BEDD 文档"
        module="CONFIG"
        actions={
          <Space>
            <Button
              data-testid="bedd-history"
              disabled={!projectId || scopeLoading}
              onClick={() => void openHistory()}
            >
              版本历史
            </Button>
            <Button
              data-testid="bedd-import"
              disabled={!projectId || scopeLoading || readOnly}
              onClick={() => {
                resetImport();
                setImportOpen(true);
              }}
            >
              导入
            </Button>
            <Button
              type="primary"
              data-testid="bedd-save"
              loading={saving}
              disabled={!projectId || scopeLoading || readOnly}
              onClick={() => void handleSave()}
            >
              保存
            </Button>
          </Space>
        }
      />

      {error ? (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 16 }}
          data-testid="bedd-error"
          message="BEDD 文档加载失败"
          description={error}
        />
      ) : null}

      {pending ? (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 16 }}
          data-testid="bedd-pending"
          message={
            <Space wrap>
              <span>
                {locked ? '待审批版本' : '已退回版本'} v{pending.version_no}
              </span>
              <StateBadge
                status={pending.sign_status as RecordSignStatus}
                module="CONFIG"
                showStep
                step={pending.approval_step ?? 1}
                depth={pending.approval_depth ?? 1}
              />
              <span>共 {pending.change_count} 项变化（{pending.source_type === 'IMPORT' ? '文件导入' : '手工保存'}）</span>
            </Space>
          }
          description={
            <Space direction="vertical" style={{ width: '100%' }}>
              <Typography.Text type="secondary">
                {locked
                  ? '当前展示待审批版本的内容（只读）；批准后才会写入生效文档，待处理期间不能再次保存或导入。'
                  : '当前展示已退回版本的内容；可重新提交审批，或修改后创建新版本。'}
              </Typography.Text>
              {projectId ? (
                <RecordActions
                  module="BeddRevision"
                  recordId={pending.revision_id}
                  signStatus={pending.sign_status}
                  projectId={projectId}
                  onDone={() => void reload()}
                />
              ) : null}
            </Space>
          }
        />
      ) : null}

      <Space style={{ marginBottom: 12 }} wrap>
        <UnitSystemSwitch
          value={unitSystem}
          onChange={setUnitSystem}
          projectDefault={projectUnitSystem}
          fields={fields}
        />
        <Typography.Text type="secondary" data-testid="bedd-active-version">
          {activeVersionNo
            ? `当前生效版本 v${activeVersionNo}${activeAppliedAt ? `（${activeAppliedAt.slice(0, 10)} 批准）` : ''}`
            : '尚未有已批准版本'}
        </Typography.Text>
      </Space>

      <Spin spinning={loading}>
        <Tabs
          data-testid="bedd-tabs"
          items={groups.map(([group, groupFields]) => {
            const structuredFields = groupFields.filter((field) =>
              STRUCTURED_WIDGETS.has(field.widget),
            );
            const formFields = groupFields.filter(
              (field) => !STRUCTURED_WIDGETS.has(field.widget),
            );
            const groupDoc = doc[group] ?? {};
            const utilityField = structuredFields.find(
              (field) => field.widget === 'UtilityStreams',
            );
            const electricalField = structuredFields.find(
              (field) => field.widget === 'ElectricalSpecs',
            );
            return {
              key: group,
              label: GROUP_LABELS[group] ?? group,
              children: (
                <Space direction="vertical" style={{ width: '100%' }} size="middle">
                  {utilityField ? (
                    <div data-testid={`bedd-structured-${utilityField.path}`}>
                      <Typography.Text strong style={{ display: 'block', marginBottom: 8 }}>
                        {utilityField.label}
                      </Typography.Text>
                      <UtilityStreamsEditor
                        value={groupDoc[utilityField.path] as UtilityStreamSpec[] | undefined}
                        disabled={readOnly}
                        onChange={(next) =>
                          setDoc((prev) => ({
                            ...prev,
                            [group]: {
                              ...(prev[group] ?? {}),
                              [utilityField.path]: next,
                            },
                          }))
                        }
                      />
                    </div>
                  ) : null}
                  {electricalField ? (
                    <div data-testid={`bedd-structured-${electricalField.path}`}>
                      <Typography.Text strong style={{ display: 'block', marginBottom: 8 }}>
                        {electricalField.label}
                      </Typography.Text>
                      <ElectricalSpecsEditor
                        value={groupDoc[electricalField.path] as ElectricalSpec[] | undefined}
                        disabled={readOnly}
                        onChange={(next) =>
                          setDoc((prev) => ({
                            ...prev,
                            [group]: {
                              ...(prev[group] ?? {}),
                              [electricalField.path]: next,
                            },
                          }))
                        }
                      />
                    </div>
                  ) : null}
                  {formFields.length > 0 ? (
                    <SchemaForm
                      schema={{
                        schema_version: '1.0.0',
                        resource: `bedd.${group}`,
                        fields: formFields,
                      }}
                      value={groupDoc}
                      unitSystem={unitSystem}
                      disabled={readOnly}
                      onChange={(values) => {
                        const preserved = Object.fromEntries(
                          structuredFields
                            .filter((field) => field.path in groupDoc)
                            .map((field) => [field.path, groupDoc[field.path]]),
                        );
                        setDoc((prev) => ({
                          ...prev,
                          [group]: { ...values, ...preserved },
                        }));
                      }}
                    />
                  ) : null}
                </Space>
              ),
            };
          })}
        />
      </Spin>

      <Modal
        title="导入 BEDD / Basis of Design"
        open={importOpen}
        width={960}
        okText="确认导入并提交审批"
        cancelText="取消"
        confirmLoading={submitting}
        okButtonProps={{
          disabled: !preview || previewDiff.length === 0 || previewLoading || readOnly,
          'data-testid': 'bedd-import-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'bedd-import-cancel' }}
        onOk={() => void handleConfirmImport()}
        onCancel={() => {
          setImportOpen(false);
          resetImport();
        }}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <Typography.Text type="secondary">
            支持 .pdf（含扫描件 OCR）、.docx、.xlsx，大小不超过 20 MB。解析只预览变化，确认后创建待审批版本。
          </Typography.Text>
          <Upload
            data-testid="bedd-import-upload"
            accept={IMPORT_ACCEPT}
            maxCount={1}
            fileList={fileList}
            beforeUpload={(file) => {
              setFileList([{ uid: file.uid, name: file.name, status: 'done' }]);
              void runPreview(file as File);
              return false;
            }}
            onRemove={() => {
              resetImport();
              return false;
            }}
          >
            <Button data-testid="bedd-import-select">选择文件</Button>
          </Upload>

          {previewLoading ? (
            <Spin tip="正在解析并对比当前生效文档…">
              <div style={{ minHeight: 60 }} />
            </Spin>
          ) : null}

          {preview && !previewLoading ? (
            <>
              <Space wrap>
                <Typography.Text strong>
                  {preview.source_filename}（{preview.format.toUpperCase()}）
                </Typography.Text>
                <Tag color={previewDiff.length > 0 ? 'gold' : 'default'}>
                  {previewDiff.length > 0
                    ? `${previewDiff.length} 项变化`
                    : '无变化'}
                </Tag>
                {previewDiff.map((item) => (
                  <Tag key={`${item.group}.${item.field}`} color="blue">
                    {item.group_label} · {item.label}
                  </Tag>
                ))}
              </Space>

              {previewWarnings.length > 0 ? (
                <Alert
                  type="warning"
                  showIcon
                  data-testid="bedd-import-warnings"
                  message={`解析告警（${previewWarnings.length}）`}
                  description={
                    <ul style={{ margin: 0, paddingLeft: 18 }}>
                      {previewWarnings.slice(0, 10).map((w, idx) => (
                        <li key={`${w.label}-${idx}`}>
                          {w.label}：{w.message}
                        </li>
                      ))}
                    </ul>
                  }
                />
              ) : null}

              <DiffTable items={previewDiff} testId="bedd-diff-table" />
            </>
          ) : null}
        </Space>
      </Modal>

      <Drawer
        title="BEDD 版本历史"
        width={760}
        open={historyOpen}
        onClose={() => setHistoryOpen(false)}
      >
        <Table<BeddRevisionSummary>
          data-testid="bedd-revision-table"
          size="small"
          rowKey="revision_id"
          loading={historyLoading}
          pagination={false}
          dataSource={revisions}
          onRow={(row) => ({
            onClick: () => void selectRevision(row.revision_id),
            style: { cursor: 'pointer' },
          })}
          columns={[
            { title: '版本', dataIndex: 'version_no', width: 70, render: (v: number) => `v${v}` },
            {
              title: '状态',
              dataIndex: 'sign_status',
              width: 120,
              render: (status: string) => (
                <StateBadge status={status as RecordSignStatus} module="CONFIG" />
              ),
            },
            { title: '变化项', dataIndex: 'change_count', width: 80 },
            {
              title: '来源',
              dataIndex: 'source_type',
              width: 90,
              render: (type: string) => (type === 'IMPORT' ? '文件导入' : '手工保存'),
            },
            { title: '文件', dataIndex: 'source_filename' },
            {
              title: '创建时间',
              dataIndex: 'created_at',
              render: (v: string | null) => (v ? v.slice(0, 19).replace('T', ' ') : '—'),
            },
          ]}
        />
        {selectedRevision ? (
          <div style={{ marginTop: 16 }} data-testid="bedd-revision-detail">
            <Typography.Title level={5}>
              版本 v{selectedRevision.version_no} 的变化
            </Typography.Title>
            <DiffTable
              items={selectedRevision.diff ?? []}
              testId="bedd-revision-diff-table"
            />
          </div>
        ) : null}
      </Drawer>

      {msgCtx}
    </div>
  );
}

export default BeddPage;
