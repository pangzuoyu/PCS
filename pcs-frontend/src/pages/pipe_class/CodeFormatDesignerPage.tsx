/**
 * 代码格式设计器（SPEC §7.9.5 · 项目作用域 / 公司级模板管理）。
 *
 * `scope='project'` 时数据源 = 当前项目的 `ProjectPipeCodeConfig`；
 * `scope='company'` 时数据源 = 公司级 `PipeCodeTemplate`：
 * - 列出 / 新建 / 编辑 / 删除项目级管道代码格式
 * - 6 类段：stream_symbol / auto_increment / enum / free_text / constant / delimiter
 * - FMT-V01..V09 实时校验 + 示例代码实时预览
 * - 5 态流转：DRAFT → PENDING → APPROVED → PUBLISHED / OBSOLETE
 *
 * 写权限与后端同口径：PROCESS_CONTROLLER / SYSTEM_ADMIN；
 * 审批（approve/reject）需 REVIEWER / SYSTEM_ADMIN。
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  List,
  Modal,
  Popconfirm,
  Select,
  Space,
  Spin,
  Tag,
  Typography,
  Upload,
} from 'antd';
import type { UploadFile } from 'antd';
import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  CopyOutlined,
  DeleteOutlined,
  DownloadOutlined,
  PlusOutlined,
  ReloadOutlined,
  SaveOutlined,
  UploadOutlined,
} from '@ant-design/icons';

import { PageHeader } from '../../components/common/PageHeader';
import { describePcsError } from '../../api/errors';
import { streamSymbolsApi } from '../../api/streamSymbols';
import {
  pipeCodesApi,
  type PipeCodeConfigAction,
  type PipeCodeConfigStatus,
  type PipeCodeFormatDefinition,
  type PipeCodeFormatSegment,
  type PipeCodeSegmentType,
  type PipeCodeTemplateRow,
  type ProjectPipeCodeConfigRow,
} from '../../api/pipeCodes';
import { useAuth } from '../../store/auth';
import {
  SEGMENT_TYPES,
  SEGMENT_TYPE_LABEL,
  defaultFormat,
  formatForSave,
  newSegment,
  normalizeFormat,
  previewCodeFormat,
  validateCodeFormat,
} from './codeFormat';

interface Props {
  /** 当前项目 id（路由层 `ProjectScopeGate` 提供；公司级模板不需要）。 */
  projectId?: string;
  /** 页面作用域：项目级配置（默认）或公司级模板管理。 */
  scope?: 'project' | 'company';
}

interface SymbolOption {
  symbol: string;
  name: string;
}

const WRITE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const REVIEW_ROLES = ['REVIEWER', 'SYSTEM_ADMIN'] as const;
const APPROVER_ROLES = ['APPROVER', 'SYSTEM_ADMIN'] as const;
const OBSOLETE_ROLES = ['PROCESS_CONTROLLER', 'REVIEWER', 'SYSTEM_ADMIN'] as const;

const STATUS_LABEL: Record<PipeCodeConfigStatus, string> = {
  DRAFT: '草稿',
  PENDING: '审批中',
  APPROVED: '已批准',
  PUBLISHED: '已发布',
  OBSOLETE: '已作废',
};

const STATUS_COLOR: Record<PipeCodeConfigStatus, string> = {
  DRAFT: 'default',
  PENDING: 'processing',
  APPROVED: 'cyan',
  PUBLISHED: 'green',
  OBSOLETE: 'red',
};

function hasRole(role: string | null, allowed: readonly string[]): boolean {
  return role !== null && allowed.includes(role);
}

/** 公司模板与项目配置在编辑器里的行形状统一（仅编辑相关字段）。 */
function templateAsConfig(row: PipeCodeTemplateRow): ProjectPipeCodeConfigRow {
  return {
    config_id: row.template_id,
    project_id: '',
    source_template_id: null,
    config_name: row.template_name,
    format_definition_json: row.format_definition_json,
    snapshot_json: null,
    status: row.status,
    created_at: row.created_at,
    updated_at: row.updated_at ?? undefined,
  };
}

function updateAt(
  segments: PipeCodeFormatSegment[],
  idx: number,
  patch: Partial<PipeCodeFormatSegment>,
): PipeCodeFormatSegment[] {
  return segments.map((seg, i) => (i === idx ? { ...seg, ...patch } : seg));
}

function reorder(
  segments: PipeCodeFormatSegment[],
  idx: number,
  dir: -1 | 1,
): PipeCodeFormatSegment[] {
  const target = idx + dir;
  if (target < 0 || target >= segments.length) return segments;
  const next = [...segments];
  [next[idx], next[target]] = [next[target], next[idx]];
  return next.map((seg, i) => ({ ...seg, position: i + 1 }));
}

function removed(segments: PipeCodeFormatSegment[], idx: number): PipeCodeFormatSegment[] {
  return segments
    .filter((_, i) => i !== idx)
    .map((seg, i) => ({ ...seg, position: i + 1 }));
}

function withNewType(
  seg: PipeCodeFormatSegment,
  type: PipeCodeSegmentType,
  globalSeparator: string,
  symbolKeys: string[],
): PipeCodeFormatSegment {
  const next: PipeCodeFormatSegment = { ...seg, type };
  if (type === 'auto_increment') next.length = seg.length || 3;
  if (type === 'stream_symbol') {
    next.key = symbolKeys.includes(seg.key) ? seg.key : (symbolKeys[0] ?? seg.key);
    next.length = seg.length || 3;
  }
  if (type === 'enum') {
    next.values = seg.values && seg.values.length > 0 ? seg.values : ['A', 'B'];
    next.length = seg.length || 2;
  }
  if (type === 'constant') {
    next.value = seg.value ?? '';
    next.length = seg.length || 2;
  }
  if (type === 'free_text') next.length = seg.length || 4;
  if (type === 'delimiter') {
    next.separator = seg.separator ?? (globalSeparator || '-');
  }
  return next;
}

export function CodeFormatDesignerPage({
  projectId,
  scope = 'project',
}: Props): JSX.Element {
  const isCompany = scope === 'company';
  const role = useAuth((s) => s.role);
  const canWrite = hasRole(role, WRITE_ROLES);
  const canReview = hasRole(role, REVIEW_ROLES);
  const canApprovePublish = hasRole(role, APPROVER_ROLES);
  const canObsolete = hasRole(role, OBSOLETE_ROLES);

  const [configs, setConfigs] = useState<ProjectPipeCodeConfigRow[]>([]);
  const [symbols, setSymbols] = useState<SymbolOption[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [format, setFormat] = useState<PipeCodeFormatDefinition>({
    separator: '',
    segments: [],
  });
  const [sampleSymbol, setSampleSymbol] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [createError, setCreateError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [importName, setImportName] = useState('LINE_NUMBERING');
  const [importFiles, setImportFiles] = useState<UploadFile[]>([]);
  const [importError, setImportError] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);
  const [importSummary, setImportSummary] = useState<string | null>(null);
  const [templateLoading, setTemplateLoading] = useState(false);

  const symbolKeys = useMemo(() => symbols.map((s) => s.symbol), [symbols]);

  const load = useCallback(
    async (preferredId?: string): Promise<void> => {
      setLoading(true);
      setLoadError(null);
      try {
        let rows: ProjectPipeCodeConfigRow[];
        let activeSymbols: SymbolOption[] = [];
        if (isCompany) {
          rows = (await pipeCodesApi.listTemplates()).map(templateAsConfig);
        } else {
          if (!projectId) throw new Error('未选择项目');
          const [projectRows, symbolRows] = await Promise.all([
            pipeCodesApi.listProject(projectId),
            streamSymbolsApi.listProject(projectId, true),
          ]);
          rows = projectRows;
          activeSymbols = symbolRows
            .filter((row) => row.is_active)
            .map((row) => ({ symbol: row.symbol, name: row.name }));
        }
        setConfigs(rows);
        setSymbols(activeSymbols);
        setSampleSymbol((prev) =>
          activeSymbols.some((s) => s.symbol === prev)
            ? prev
            : (activeSymbols[0]?.symbol ?? ''),
        );
        const target =
          rows.find((row) => row.config_id === preferredId) ?? rows[0] ?? null;
        setSelectedId(target?.config_id ?? null);
        setFormat(
          target
            ? normalizeFormat(target.format_definition_json)
            : { separator: '', segments: [] },
        );
      } catch (err) {
        setConfigs([]);
        setLoadError(describePcsError(err, '加载代码格式配置失败'));
      } finally {
        setLoading(false);
      }
    },
    [isCompany, projectId],
  );

  useEffect(() => {
    void load();
  }, [load]);

  const selected =
    configs.find((row) => row.config_id === selectedId) ?? null;
  const status = selected?.status ?? null;
  const editable =
    selected !== null && canWrite && (status === 'DRAFT' || status === 'PENDING');

  const issues = useMemo(
    () => validateCodeFormat(format, { symbolKeys }),
    [format, symbolKeys],
  );
  const hasErrors = issues.some((issue) => issue.severity === 'ERROR');
  const preview = useMemo(
    () => previewCodeFormat(format, sampleSymbol),
    [format, sampleSymbol],
  );

  const createNameIssue = useMemo(() => {
    if (!createOpen) return null;
    const existing = configs.map((row) => row.config_name);
    if (isCompany) {
      const name = newName.trim();
      if (!name) return { rule: 'FMT-V08', severity: 'ERROR' as const, message: '模板名不能为空' };
      if (existing.includes(name)) {
        return {
          rule: 'FMT-V08',
          severity: 'ERROR' as const,
          message: `已存在公司模板 ${name}`,
        };
      }
      return null;
    }
    const nameIssues = validateCodeFormat(defaultFormat(symbolKeys), {
      symbolKeys,
      checkConfigName: true,
      existingConfigNames: existing,
      configName: newName,
    }).filter((issue) => issue.rule === 'FMT-V08');
    return nameIssues[0] ?? null;
  }, [createOpen, symbolKeys, configs, newName, isCompany]);

  function selectConfig(row: ProjectPipeCodeConfigRow): void {
    setSelectedId(row.config_id);
    setFormat(normalizeFormat(row.format_definition_json));
    setActionError(null);
  }

  function openCreate(): void {
    setNewName('');
    setCreateError(null);
    setCreateOpen(true);
  }

  async function handleCreate(): Promise<void> {
    if (createNameIssue || creating) return;
    setCreating(true);
    setCreateError(null);
    try {
      const created = isCompany
        ? await pipeCodesApi.createTemplate({
            template_name: newName.trim(),
            format_definition_json: defaultFormat(symbolKeys),
            version: '1',
          })
        : await pipeCodesApi.create(projectId ?? '', {
            config_name: newName.trim(),
            format_definition_json: defaultFormat(symbolKeys),
          });
      setCreateOpen(false);
      await load('config_id' in created ? created.config_id : created.template_id);
    } catch (err) {
      setCreateError(describePcsError(err, '新建配置失败', isCompany ? '无权新建' : '无权新建'));
    } finally {
      setCreating(false);
    }
  }

  function openImport(): void {
    setImportName('LINE_NUMBERING');
    setImportFiles([]);
    setImportError(null);
    setImportOpen(true);
  }

  async function handleDownloadTemplate(): Promise<void> {
    setActionError(null);
    setTemplateLoading(true);
    try {
      const blob = isCompany
        ? await pipeCodesApi.downloadCompanyTemplate()
        : await pipeCodesApi.downloadTemplate(projectId ?? '');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'line-numbering-template.xlsx';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(describePcsError(err, '模板下载失败'));
    } finally {
      setTemplateLoading(false);
    }
  }

  async function handleImport(): Promise<void> {
    const entry = importFiles[0];
    const file = entry?.originFileObj ?? (entry instanceof File ? entry : null);
    if (!file) {
      setImportError('请先选择要导入的管道编号规格文件');
      return;
    }
    if (!importName.trim()) {
      setImportError('请输入配置名称');
      return;
    }
    setImporting(true);
    setImportError(null);
    try {
      if (isCompany) {
        const res = await pipeCodesApi.importTemplate(file, importName.trim());
        setImportOpen(false);
        setImportSummary(
          `已导入公司模板 ${res.template_name}（${res.segment_count} 段）` +
            (res.warnings.length > 0 ? `；${res.warnings.join('；')}` : ''),
        );
        await load(res.template_id);
      } else {
        const res = await pipeCodesApi.importFile(projectId ?? '', file, importName.trim());
        setImportOpen(false);
        setImportSummary(
          `已导入配置 ${res.config_name}（${res.segment_count} 段）` +
            (res.warnings.length > 0 ? `；${res.warnings.join('；')}` : ''),
        );
        await load(res.config_id);
      }
    } catch (err) {
      setImportError(describePcsError(err, '导入管道编号规格失败', '无权导入'));
    } finally {
      setImporting(false);
    }
  }

  function nextCopyName(base: string): string {
    const existing = new Set(configs.map((row) => row.config_name));
    const stem = base.replace(/_COPY(?:\d+)?$/i, '');
    let name = `${stem}_COPY`;
    let i = 2;
    while (existing.has(name)) {
      name = `${stem}_COPY${i}`;
      i += 1;
    }
    return name;
  }

  async function handleSaveAsCopy(): Promise<void> {
    if (!selected || !canWrite || hasErrors) return;
    setActionError(null);
    setBusyAction('copy');
    try {
      const created = isCompany
        ? await pipeCodesApi.createTemplate({
            template_name: nextCopyName(selected.config_name),
            format_definition_json: formatForSave(format),
            version: '1',
          })
        : await pipeCodesApi.create(projectId ?? '', {
            config_name: nextCopyName(selected.config_name),
            format_definition_json: formatForSave(format),
          });
      await load('config_id' in created ? created.config_id : created.template_id);
    } catch (err) {
      setActionError(describePcsError(err, '另存为新草稿失败', '无权新建'));
    } finally {
      setBusyAction(null);
    }
  }

  async function handleSave(): Promise<void> {
    if (!selected || !editable || hasErrors) return;
    setActionError(null);
    setSaving(true);
    try {
      if (isCompany) {
        await pipeCodesApi.updateTemplate(selected.config_id, {
          format_definition_json: formatForSave(format),
        });
      } else {
        await pipeCodesApi.update(projectId ?? '', selected.config_id, {
          format_definition_json: formatForSave(format),
        });
      }
      await load(selected.config_id);
    } catch (err) {
      setActionError(describePcsError(err, '保存配置失败', '无权保存'));
    } finally {
      setSaving(false);
    }
  }

  async function handleAction(action: PipeCodeConfigAction): Promise<void> {
    if (!selected) return;
    if (isCompany && action === 'reject') return;
    setActionError(null);
    setBusyAction(action);
    try {
      if (isCompany) {
        await pipeCodesApi.transitionTemplate(
        selected.config_id,
        action as Exclude<PipeCodeConfigAction, 'reject'>,
      );
      } else {
        await pipeCodesApi.transition(projectId ?? '', selected.config_id, action);
      }
      await load(selected.config_id);
    } catch (err) {
      setActionError(describePcsError(err, `${action} 操作失败`, '无权操作'));
    } finally {
      setBusyAction(null);
    }
  }

  async function handleDelete(): Promise<void> {
    if (!selected) return;
    setActionError(null);
    setBusyAction('delete');
    try {
      if (isCompany) {
        await pipeCodesApi.removeTemplate(selected.config_id);
      } else {
        await pipeCodesApi.remove(projectId ?? '', selected.config_id);
      }
      await load();
    } catch (err) {
      setActionError(describePcsError(err, '删除配置失败', '无权删除'));
    } finally {
      setBusyAction(null);
    }
  }

  function patchSegment(idx: number, patch: Partial<PipeCodeFormatSegment>): void {
    setFormat((prev) => ({
      ...prev,
      segments: updateAt(prev.segments, idx, patch),
    }));
  }

  function renderConfigRow(row: ProjectPipeCodeConfigRow): JSX.Element {
    const isSelected = row.config_id === selectedId;
    return (
      <List.Item
        data-testid="code-format-config-row"
        data-config-id={row.config_id}
        data-status={row.status}
        onClick={() => selectConfig(row)}
        style={{
          cursor: 'pointer',
          paddingInline: 8,
          background: isSelected ? 'var(--color-fill-secondary, #fafafa)' : undefined,
          borderInline: isSelected ? '2px solid var(--color-primary, #1677ff)' : '2px solid transparent',
        }}
      >
        <Space>
          <Typography.Text strong={isSelected}>{row.config_name}</Typography.Text>
          <Tag color={STATUS_COLOR[row.status]}>{STATUS_LABEL[row.status] ?? row.status}</Tag>
        </Space>
      </List.Item>
    );
  }

  function renderSegmentRow(seg: PipeCodeFormatSegment, idx: number): JSX.Element {
    const keyPlaceholder =
      seg.type === 'stream_symbol' && symbolKeys.length > 0
        ? `物流符号 key（${symbolKeys.join(' / ')}）`
        : '段 key';
    return (
      <List.Item
        data-testid="code-format-segment-row"
        data-segment-index={idx}
        actions={[
          <Button
            key="up"
            size="small"
            icon={<ArrowUpOutlined />}
            data-testid="code-format-segment-up"
            disabled={!editable || idx === 0}
            onClick={() =>
              setFormat((prev) => ({ ...prev, segments: reorder(prev.segments, idx, -1) }))
            }
          />,
          <Button
            key="down"
            size="small"
            icon={<ArrowDownOutlined />}
            data-testid="code-format-segment-down"
            disabled={!editable || idx === format.segments.length - 1}
            onClick={() =>
              setFormat((prev) => ({ ...prev, segments: reorder(prev.segments, idx, 1) }))
            }
          />,
          <Button
            key="del"
            size="small"
            danger
            icon={<DeleteOutlined />}
            data-testid="code-format-segment-delete"
            disabled={!editable}
            onClick={() =>
              setFormat((prev) => ({ ...prev, segments: removed(prev.segments, idx) }))
            }
          />,
        ]}
      >
        <Space wrap>
          <Tag color="blue">{idx + 1}</Tag>
          <Select<PipeCodeSegmentType>
            data-testid="code-format-segment-type"
            size="small"
            style={{ width: 120 }}
            disabled={!editable}
            value={seg.type}
            options={SEGMENT_TYPES.map((type) => ({
              value: type,
              label: SEGMENT_TYPE_LABEL[type],
            }))}
            onChange={(type) =>
              patchSegment(
                idx,
                withNewType(seg, type, format.separator, symbolKeys),
              )
            }
          />
          <Input
            data-testid="code-format-segment-key"
            size="small"
            style={{ width: 170 }}
            placeholder={keyPlaceholder}
            disabled={!editable}
            value={seg.key}
            onChange={(e) => patchSegment(idx, { key: e.target.value })}
          />
          {seg.type !== 'delimiter' && (
            <Input
              data-testid="code-format-segment-length"
              size="small"
              type="number"
              min={1}
              max={50}
              style={{ width: 80 }}
              placeholder="长度"
              disabled={!editable}
              value={String(seg.length ?? 1)}
              onChange={(e) => patchSegment(idx, { length: Number(e.target.value) || 1 })}
            />
          )}
          {seg.type === 'enum' && (
            <Input
              data-testid="code-format-segment-values"
              size="small"
              style={{ width: 200 }}
              placeholder="枚举值，逗号分隔：A,B,C"
              disabled={!editable}
              value={(seg.values ?? []).join(',')}
              onChange={(e) =>
                patchSegment(idx, { values: e.target.value.split(',') })
              }
            />
          )}
          {seg.type === 'constant' && (
            <Input
              data-testid="code-format-segment-value"
              size="small"
              style={{ width: 140 }}
              placeholder="常量值"
              disabled={!editable}
              value={seg.value ?? ''}
              onChange={(e) => patchSegment(idx, { value: e.target.value })}
            />
          )}
          {seg.type === 'free_text' && (
            <Input
              data-testid="code-format-segment-regex"
              size="small"
              style={{ width: 180 }}
              placeholder="正则（可选）"
              disabled={!editable}
              value={seg.regex ?? ''}
              onChange={(e) => patchSegment(idx, { regex: e.target.value })}
            />
          )}
          {seg.type === 'delimiter' && (
            <Input
              data-testid="code-format-segment-delimiter"
              size="small"
              style={{ width: 110 }}
              placeholder="分隔符值"
              disabled={!editable}
              value={seg.separator ?? format.separator}
              onChange={(e) => patchSegment(idx, { separator: e.target.value })}
            />
          )}
        </Space>
      </List.Item>
    );
  }

  return (
    <div data-testid="code-format-designer-page">
      <PageHeader
        title={isCompany ? '公司级管号模板' : '代码格式设计器'}
        actions={
          <>
            <Button
              icon={<ReloadOutlined />}
              data-testid="code-format-refresh"
              loading={loading}
              onClick={() => void load(selectedId ?? undefined)}
            >
              刷新
            </Button>
            {canWrite && (
              <Button
                icon={<DownloadOutlined />}
                data-testid="code-format-template-download"
                loading={templateLoading}
                onClick={() => void handleDownloadTemplate()}
              >
                下载标准模板
              </Button>
            )}
            {canWrite && (
              <Button
                icon={<UploadOutlined />}
                data-testid="code-format-import"
                onClick={openImport}
              >
                导入管道编号规则
              </Button>
            )}
            {canWrite && (
              <Button
                type="primary"
                icon={<PlusOutlined />}
                data-testid="code-format-config-create"
                onClick={openCreate}
              >
                新建配置
              </Button>
            )}
          </>
        }
      />

      {loadError && (
        <Alert
          type="error"
          showIcon
          message={loadError}
          data-testid="code-format-load-error"
          style={{ marginBottom: 16 }}
        />
      )}
      {importSummary && (
        <Alert
          type="success"
          showIcon
          closable
          message={importSummary}
          data-testid="code-format-import-result"
          onClose={() => setImportSummary(null)}
          style={{ marginBottom: 16 }}
        />
      )}
      {actionError && (
        <Alert
          type="error"
          showIcon
          closable
          message={actionError}
          data-testid="code-format-error"
          onClose={() => setActionError(null)}
          style={{ marginBottom: 16 }}
        />
      )}

      <Spin spinning={loading}>
        <Card
          title={isCompany ? '公司级模板' : '项目配置'}
          size="small"
          style={{ marginBottom: 16 }}
        >
          {configs.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={isCompany ? '暂无公司级管号模板' : '暂无项目级管道代码配置'}
              data-testid="code-format-config-empty"
            />
          ) : (
            <List
              data-testid="code-format-config-list"
              dataSource={configs}
              renderItem={renderConfigRow}
              style={{ maxHeight: 220, overflowY: 'auto' }}
            />
          )}
        </Card>

        {selected ? (
          <>
            <Card
              size="small"
              title={
                <Space>
                  <span>格式编辑：{selected.config_name}</span>
                  <Tag color={STATUS_COLOR[selected.status]}>
                    {STATUS_LABEL[selected.status] ?? selected.status}
                  </Tag>
                </Space>
              }
              extra={
                <Space wrap>
                  {canWrite && (
                    <Button
                      type="primary"
                      icon={<SaveOutlined />}
                      data-testid="code-format-save"
                      loading={saving}
                      disabled={!editable || hasErrors}
                      onClick={() => void handleSave()}
                    >
                      保存
                    </Button>
                  )}
                  {canWrite && !editable && (
                    <Button
                      icon={<CopyOutlined />}
                      data-testid="code-format-save-as-copy"
                      loading={busyAction === 'copy'}
                      disabled={hasErrors}
                      onClick={() => void handleSaveAsCopy()}
                    >
                      另存为新草稿
                    </Button>
                  )}
                  {status === 'DRAFT' && canWrite && (
                    <Button
                      data-testid="code-format-submit"
                      loading={busyAction === 'submit'}
                      onClick={() => void handleAction('submit')}
                    >
                      提交审批
                    </Button>
                  )}
                  {status === 'PENDING' && canReview && (
                    <>
                      <Button
                        data-testid="code-format-approve"
                        loading={busyAction === 'approve'}
                        onClick={() => void handleAction('approve')}
                      >
                        批准
                      </Button>
                      {!isCompany && (
                        <Button
                          danger
                          data-testid="code-format-reject"
                          loading={busyAction === 'reject'}
                          onClick={() => void handleAction('reject')}
                        >
                          退回
                        </Button>
                      )}
                    </>
                  )}
                  {status === 'APPROVED' && (isCompany ? canApprovePublish : canWrite) && (
                    <Button
                      type="primary"
                      data-testid="code-format-publish"
                      loading={busyAction === 'publish'}
                      onClick={() => void handleAction('publish')}
                    >
                      发布
                    </Button>
                  )}
                  {status !== 'OBSOLETE' && canObsolete && (
                    <Popconfirm
                      title="作废该配置？"
                      okText="作废"
                      cancelText="取消"
                      onConfirm={() => void handleAction('obsolete')}
                    >
                      <Button
                        danger
                        data-testid="code-format-obsolete"
                        loading={busyAction === 'obsolete'}
                      >
                        作废
                      </Button>
                    </Popconfirm>
                  )}
                  {status === 'DRAFT' && canWrite && (
                    <Popconfirm
                      title="删除该草稿配置？"
                      okText="删除"
                      cancelText="取消"
                      onConfirm={() => void handleDelete()}
                    >
                      <Button
                        danger
                        data-testid="code-format-delete"
                        loading={busyAction === 'delete'}
                      >
                        删除
                      </Button>
                    </Popconfirm>
                  )}
                </Space>
              }
              style={{ marginBottom: 16 }}
            >
              <Space direction="vertical" style={{ width: '100%' }} size={12}>
                <Space>
                  <Typography.Text type="secondary">默认分隔符</Typography.Text>
                  <Input
                    data-testid="code-format-separator"
                    style={{ width: 120 }}
                    placeholder="如 -"
                    disabled={!editable}
                    value={format.separator}
                    onChange={(e) =>
                      setFormat((prev) => ({ ...prev, separator: e.target.value }))
                    }
                  />
                  {!editable && (
                    <Typography.Text type="secondary">
                      当前状态 / 角色不可编辑
                    </Typography.Text>
                  )}
                </Space>

                {format.segments.length === 0 ? (
                  <Typography.Text type="secondary">暂无段，请添加</Typography.Text>
                ) : (
                  <List
                    data-testid="code-format-segments"
                    size="small"
                    dataSource={format.segments.map((seg, idx) => ({ seg, idx }))}
                    renderItem={(item) => renderSegmentRow(item.seg, item.idx)}
                  />
                )}
                <Button
                  type="dashed"
                  icon={<PlusOutlined />}
                  data-testid="code-format-segment-add"
                  disabled={!editable}
                  onClick={() =>
                    setFormat((prev) => ({
                      ...prev,
                      segments: [...prev.segments, newSegment(prev.segments)],
                    }))
                  }
                >
                  添加段
                </Button>
              </Space>
            </Card>

            <Card title="实时预览" size="small" style={{ marginBottom: 16 }}>
              <Space direction="vertical" style={{ width: '100%' }} size={8}>
                <Space>
                  <Typography.Text type="secondary">示例物流符号</Typography.Text>
                  <Input
                    data-testid="code-format-sample-symbol"
                    style={{ width: 140 }}
                    placeholder="如 P"
                    value={sampleSymbol}
                    onChange={(e) => setSampleSymbol(e.target.value)}
                  />
                  <Typography.Text type="secondary">
                    可用符号：{symbolKeys.length > 0 ? symbolKeys.join('、') : '暂无'}
                  </Typography.Text>
                </Space>
                <Typography.Text
                  data-testid="code-format-preview"
                  style={{ fontFamily: 'var(--font-mono, monospace)', fontSize: 16 }}
                >
                  {preview || '（空）'}
                </Typography.Text>
              </Space>
            </Card>

            <Card title="格式校验（FMT-V01..V09）" size="small">
              {issues.length === 0 ? (
                <Tag color="success" data-testid="code-format-validation-ok">
                  全部通过
                </Tag>
              ) : (
                <Space direction="vertical" style={{ width: '100%' }} size={8}>
                  {issues.map((issue) => (
                    <Alert
                      key={`${issue.rule}-${issue.message}`}
                      showIcon
                      type={issue.severity === 'ERROR' ? 'error' : 'warning'}
                      message={`${issue.rule}：${issue.message}`}
                      data-testid="code-format-issue"
                      data-rule={issue.rule}
                    />
                  ))}
                </Space>
              )}
            </Card>
          </>
        ) : (
          !loading && (
            <Card size="small">
              <Empty
                description={isCompany ? '请新建或选择公司级模板' : '请新建或选择项目级配置'}
              />
            </Card>
          )
        )}
      </Spin>

      <Modal
        open={createOpen}
        title={isCompany ? '新建公司级管号模板' : '新建管道代码配置'}
        onCancel={() => setCreateOpen(false)}
        footer={[
          <Button key="cancel" onClick={() => setCreateOpen(false)}>
            取消
          </Button>,
          <Button
            key="ok"
            type="primary"
            data-testid="code-format-create-submit"
            loading={creating}
            disabled={createNameIssue !== null}
            onClick={() => void handleCreate()}
          >
            创建
          </Button>,
        ]}
      >
        <Space direction="vertical" style={{ width: '100%' }} size={8}>
          <Input
            data-testid="code-format-create-name"
            placeholder={isCompany ? '全局唯一模板名，如 DEFAULT' : '项目内唯一配置名，如 DEFAULT'}
            value={newName}
            onChange={(e) => {
              setNewName(e.target.value);
              setCreateError(null);
            }}
          />
          <Typography.Text type="secondary">
            {isCompany
              ? '将创建初始格式（物流符号 + 自增序号，DRAFT），创建后可继续编辑并提交发布。'
              : '将创建初始格式（物流符号 + 自增序号，DRAFT），创建后可继续编辑。'}
          </Typography.Text>
          {createNameIssue && (
            <Alert
              type="error"
              showIcon
              message={createNameIssue.message}
              data-testid="code-format-create-name-error"
            />
          )}
          {createError && (
            <Alert
              type="error"
              showIcon
              message={createError}
              data-testid="code-format-create-error"
            />
          )}
        </Space>
      </Modal>

      <Modal
        open={importOpen}
        title={isCompany ? '导入公司级管号模板' : '导入管道编号规格'}
        okText="开始导入"
        cancelText="取消"
        confirmLoading={importing}
        okButtonProps={{ 'data-testid': 'code-format-import-confirm' }}
        cancelButtonProps={{ 'data-testid': 'code-format-import-cancel' }}
        onOk={() => void handleImport()}
        onCancel={() => {
          setImportOpen(false);
          setImportError(null);
        }}
      >
        <Space direction="vertical" style={{ width: '100%' }} size={12}>
          <Alert
            type="info"
            showIcon
            message="支持 PPG 管道编号规格 .doc/.docx 与标准模板 .xlsx"
            description={
              isCompany
                ? '参考规格将解析为 7 段：管径 - 介质代码 - 材料等级 - 单元分类 - 单元序号 - 管道序号(3位自增) - 保温/伴热代码；导入后生成公司级 DRAFT 模板，可继续编辑并保存。'
                : '参考规格将解析为 7 段：管径 - 介质代码 - 材料等级 - 单元分类 - 单元序号 - 管道序号(3位自增) - 保温/伴热代码；导入后生成 DRAFT 配置，可继续编辑并保存。'
            }
          />
          <Input
            data-testid="code-format-import-name"
            addonBefore={isCompany ? '模板名称' : '配置名称'}
            placeholder="例如 LINE_NUMBERING"
            value={importName}
            onChange={(e) => {
              setImportName(e.target.value);
              setImportError(null);
            }}
          />
          <Button
            icon={<DownloadOutlined />}
            data-testid="code-format-import-template-download"
            loading={templateLoading}
            onClick={() => void handleDownloadTemplate()}
          >
            下载标准模板
          </Button>
          <Upload
            accept=".doc,.docx,.xlsx,.xls,.txt"
            maxCount={1}
            fileList={importFiles}
            beforeUpload={(file) => {
              if (!/\.(doc|docx|xlsx|xls|txt)$/i.test(file.name)) {
                setImportError('只支持 .doc / .docx / .xlsx / .xls / .txt 文件');
                return Upload.LIST_IGNORE;
              }
              if (file.size > 10 * 1024 * 1024) {
                setImportError('文件超过 10 MB 上限');
                return Upload.LIST_IGNORE;
              }
              setImportError(null);
              setImportFiles([file]);
              return false;
            }}
            onRemove={() => {
              setImportFiles([]);
              return true;
            }}
          >
            <Button icon={<UploadOutlined />} data-testid="code-format-import-select">
              选择文件
            </Button>
          </Upload>
          {importError && (
            <Alert
              type="error"
              showIcon
              message={importError}
              data-testid="code-format-import-error"
            />
          )}
        </Space>
      </Modal>
    </div>
  );
}

export default CodeFormatDesignerPage;
