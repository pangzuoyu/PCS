/**
 * 设备编号模板设计器（公司级 / 项目级）。
 *
 * - 公司级：EQUIPMENT_CODE_TEMPLATE 模板列表 + 导入 / 下载标准模板 / 5 态流
 * - 项目级：项目配置列表 + 从公司模板 fork / 导入 / 5 态流
 * - 4 类段：enum / free_text / constant / delimiter
 * - EQP-V01..V08 实时校验 + 示例编号实时预览
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Col,
  Empty,
  Input,
  List,
  Modal,
  Popconfirm,
  Row,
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
import {
  equipmentCodesApi,
  type EquipmentCodeConfigAction,
  type EquipmentCodeConfigStatus,
  type EquipmentCodeFormatDefinition,
  type EquipmentCodeFormatSegment,
  type EquipmentCodeSegmentType,
  type EquipmentCodeTemplateRow,
  type ProjectEquipmentCodeConfigRow,
} from '../../api/equipmentCodes';
import { useAuth } from '../../store/auth';
import {
  SEGMENT_TYPES,
  SEGMENT_TYPE_LABEL,
  defaultEquipmentFormat,
  equipmentFormatForSave,
  newEquipmentSegment,
  normalizeEquipmentFormat,
  previewEquipmentCode,
  validateEquipmentFormat,
} from './equipmentCodeFormat';

interface Props {
  projectId?: string;
  scope?: 'project' | 'company';
}

const WRITE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const REVIEW_ROLES = ['REVIEWER', 'SYSTEM_ADMIN'] as const;
const APPROVER_ROLES = ['APPROVER', 'SYSTEM_ADMIN'] as const;
const OBSOLETE_ROLES = ['PROCESS_CONTROLLER', 'REVIEWER', 'SYSTEM_ADMIN'] as const;

const STATUS_LABEL: Record<EquipmentCodeConfigStatus, string> = {
  DRAFT: '草稿',
  PENDING: '审批中',
  APPROVED: '已批准',
  PUBLISHED: '已发布',
  OBSOLETE: '已作废',
};

const STATUS_COLOR: Record<EquipmentCodeConfigStatus, string> = {
  DRAFT: 'default',
  PENDING: 'processing',
  APPROVED: 'cyan',
  PUBLISHED: 'green',
  OBSOLETE: 'red',
};

function hasRole(role: string | null, allowed: readonly string[]): boolean {
  return role !== null && allowed.includes(role);
}

function templateAsConfig(row: EquipmentCodeTemplateRow): ProjectEquipmentCodeConfigRow {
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

function reorder(
  segments: EquipmentCodeFormatSegment[],
  idx: number,
  dir: -1 | 1,
): EquipmentCodeFormatSegment[] {
  const target = idx + dir;
  if (target < 0 || target >= segments.length) return segments;
  const next = [...segments];
  [next[idx], next[target]] = [next[target], next[idx]];
  return next.map((seg, i) => ({ ...seg, position: i + 1 }));
}

function removed(
  segments: EquipmentCodeFormatSegment[],
  idx: number,
): EquipmentCodeFormatSegment[] {
  return segments
    .filter((_, i) => i !== idx)
    .map((seg, i) => ({ ...seg, position: i + 1 }));
}

function withNewType(
  seg: EquipmentCodeFormatSegment,
  type: EquipmentCodeSegmentType,
  globalSeparator: string,
): EquipmentCodeFormatSegment {
  const next: EquipmentCodeFormatSegment = { ...seg, type };
  if (type === 'enum') {
    next.values = seg.values && seg.values.length > 0 ? seg.values : ['A', 'B'];
    next.length = seg.length || 1;
  }
  if (type === 'constant') {
    next.value = seg.value ?? '';
    next.length = seg.length || 1;
  }
  if (type === 'free_text') next.length = seg.length || 1;
  if (type === 'delimiter') {
    next.separator = seg.separator ?? (globalSeparator || '-');
  }
  return next;
}

export function EquipmentCodeDesignerPage({
  projectId,
  scope = 'project',
}: Props): JSX.Element {
  const isCompany = scope === 'company';
  const role = useAuth((s) => s.role);
  const canWrite = hasRole(role, WRITE_ROLES);
  const canReview = hasRole(role, REVIEW_ROLES);
  const canApprovePublish = hasRole(role, APPROVER_ROLES);
  const canObsolete = hasRole(role, OBSOLETE_ROLES);

  const [configs, setConfigs] = useState<ProjectEquipmentCodeConfigRow[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [format, setFormat] = useState<EquipmentCodeFormatDefinition>({
    separator: '',
    segments: [],
  });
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
  const [importName, setImportName] = useState('EQUIPMENT_NUMBERING');
  const [importFiles, setImportFiles] = useState<UploadFile[]>([]);
  const [importError, setImportError] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);
  const [importSummary, setImportSummary] = useState<string | null>(null);
  const [templateLoading, setTemplateLoading] = useState(false);

  const [forkOpen, setForkOpen] = useState(false);
  const [forkTemplates, setForkTemplates] = useState<EquipmentCodeTemplateRow[]>([]);
  const [forkTemplateId, setForkTemplateId] = useState<string>('');
  const [forkName, setForkName] = useState('');
  const [forkError, setForkError] = useState<string | null>(null);
  const [forking, setForking] = useState(false);

  const load = useCallback(
    async (preferredId?: string): Promise<void> => {
      setLoading(true);
      setLoadError(null);
      try {
        let rows: ProjectEquipmentCodeConfigRow[];
        if (isCompany) {
          rows = (await equipmentCodesApi.listTemplates()).map(templateAsConfig);
        } else {
          if (!projectId) throw new Error('未选择项目');
          rows = await equipmentCodesApi.listProject(projectId);
        }
        setConfigs(rows);
        const target =
          rows.find((row) => row.config_id === preferredId) ?? rows[0] ?? null;
        setSelectedId(target?.config_id ?? null);
        setFormat(
          target
            ? normalizeEquipmentFormat(target.format_definition_json)
            : { separator: '', segments: [] },
        );
      } catch (err) {
        setConfigs([]);
        setLoadError(describePcsError(err, '加载设备编号模板失败'));
      } finally {
        setLoading(false);
      }
    },
    [isCompany, projectId],
  );

  useEffect(() => {
    void load();
  }, [load]);

  const selected = configs.find((row) => row.config_id === selectedId) ?? null;
  const status = selected?.status ?? null;
  const editable =
    selected !== null && canWrite && (status === 'DRAFT' || status === 'PENDING');

  const issues = useMemo(() => validateEquipmentFormat(format), [format]);
  const hasErrors = issues.some((issue) => issue.severity === 'ERROR');
  const preview = useMemo(() => previewEquipmentCode(format), [format]);

  const createNameIssue = useMemo(() => {
    if (!createOpen) return null;
    const name = newName.trim();
    if (!name) {
      return { rule: 'EQP-V02', message: '名称不能为空' };
    }
    if (configs.some((row) => row.config_name === name)) {
      return { rule: 'EQP-V02', message: `已存在同名模板 ${name}` };
    }
    return null;
  }, [createOpen, configs, newName]);

  function selectConfig(row: ProjectEquipmentCodeConfigRow): void {
    setSelectedId(row.config_id);
    setFormat(normalizeEquipmentFormat(row.format_definition_json));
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
        ? await equipmentCodesApi.createTemplate({
            template_name: newName.trim(),
            format_definition_json: defaultEquipmentFormat(),
            version: '1',
          })
        : await equipmentCodesApi.create(projectId ?? '', {
            config_name: newName.trim(),
            format_definition_json: defaultEquipmentFormat(),
          });
      setCreateOpen(false);
      await load('config_id' in created ? created.config_id : created.template_id);
    } catch (err) {
      setCreateError(describePcsError(err, '新建失败', '无权新建'));
    } finally {
      setCreating(false);
    }
  }

  function openImport(): void {
    setImportName('EQUIPMENT_NUMBERING');
    setImportFiles([]);
    setImportError(null);
    setImportOpen(true);
  }

  async function handleDownloadTemplate(): Promise<void> {
    setActionError(null);
    setTemplateLoading(true);
    try {
      const blob = isCompany
        ? await equipmentCodesApi.downloadCompanyTemplate()
        : await equipmentCodesApi.downloadTemplate(projectId ?? '');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'equipment-numbering-template.xlsx';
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
      setImportError('请先选择要导入的设备编号规格文件');
      return;
    }
    if (!importName.trim()) {
      setImportError('请输入模板名称');
      return;
    }
    setImporting(true);
    setImportError(null);
    try {
      if (isCompany) {
        const res = await equipmentCodesApi.importTemplate(file, importName.trim());
        setImportOpen(false);
        setImportSummary(
          `已导入公司模板 ${res.template_name}（${res.segment_count} 段）` +
            (res.warnings.length > 0 ? `；${res.warnings.join('；')}` : ''),
        );
        await load(res.template_id);
      } else {
        const res = await equipmentCodesApi.importFile(
          projectId ?? '',
          file,
          importName.trim(),
        );
        setImportOpen(false);
        setImportSummary(
          `已导入配置 ${res.config_name}（${res.segment_count} 段）` +
            (res.warnings.length > 0 ? `；${res.warnings.join('；')}` : ''),
        );
        await load(res.config_id);
      }
    } catch (err) {
      setImportError(describePcsError(err, '导入设备编号规格失败', '无权导入'));
    } finally {
      setImporting(false);
    }
  }

  async function openFork(): Promise<void> {
    setForkTemplateId('');
    setForkName('');
    setForkError(null);
    setForkOpen(true);
    try {
      const templates = await equipmentCodesApi.listTemplates();
      const published = templates.filter((t) => t.status === 'PUBLISHED');
      const options = published.length > 0 ? published : templates;
      setForkTemplates(options);
      setForkTemplateId(options[0]?.template_id ?? '');
    } catch (err) {
      setForkError(describePcsError(err, '加载公司模板失败'));
    }
  }

  async function handleFork(): Promise<void> {
    if (!forkTemplateId || !forkName.trim()) {
      setForkError('请选择公司模板并填写配置名');
      return;
    }
    setForking(true);
    setForkError(null);
    try {
      const created = await equipmentCodesApi.fork(projectId ?? '', {
        template_id: forkTemplateId,
        config_name: forkName.trim(),
      });
      setForkOpen(false);
      await load(created.config_id);
    } catch (err) {
      setForkError(describePcsError(err, '从公司模板创建失败', '无权创建'));
    } finally {
      setForking(false);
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
        ? await equipmentCodesApi.createTemplate({
            template_name: nextCopyName(selected.config_name),
            format_definition_json: equipmentFormatForSave(format),
            version: '1',
          })
        : await equipmentCodesApi.create(projectId ?? '', {
            config_name: nextCopyName(selected.config_name),
            format_definition_json: equipmentFormatForSave(format),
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
        await equipmentCodesApi.updateTemplate(selected.config_id, {
          format_definition_json: equipmentFormatForSave(format),
        });
      } else {
        await equipmentCodesApi.update(projectId ?? '', selected.config_id, {
          format_definition_json: equipmentFormatForSave(format),
        });
      }
      await load(selected.config_id);
    } catch (err) {
      setActionError(describePcsError(err, '保存配置失败', '无权保存'));
    } finally {
      setSaving(false);
    }
  }

  async function handleAction(action: EquipmentCodeConfigAction): Promise<void> {
    if (!selected) return;
    if (isCompany && action === 'reject') return;
    setActionError(null);
    setBusyAction(action);
    try {
      if (isCompany) {
        await equipmentCodesApi.transitionTemplate(
          selected.config_id,
          action as Exclude<EquipmentCodeConfigAction, 'reject'>,
        );
      } else {
        await equipmentCodesApi.transition(projectId ?? '', selected.config_id, action);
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
        await equipmentCodesApi.removeTemplate(selected.config_id);
      } else {
        await equipmentCodesApi.remove(projectId ?? '', selected.config_id);
      }
      await load();
    } catch (err) {
      setActionError(describePcsError(err, '删除配置失败', '无权删除'));
    } finally {
      setBusyAction(null);
    }
  }

  function patchSegment(idx: number, patch: Partial<EquipmentCodeFormatSegment>): void {
    setFormat((prev) => ({
      ...prev,
      segments: prev.segments.map((seg, i) => (i === idx ? { ...seg, ...patch } : seg)),
    }));
  }

  function renderConfigRow(row: ProjectEquipmentCodeConfigRow): JSX.Element {
    const isSelected = row.config_id === selectedId;
    return (
      <List.Item
        data-testid="equipment-code-config-row"
        data-config-id={row.config_id}
        data-status={row.status}
        onClick={() => selectConfig(row)}
        style={{
          cursor: 'pointer',
          paddingInline: 8,
          background: isSelected ? 'var(--color-fill-secondary, #fafafa)' : undefined,
          borderInline: isSelected
            ? '2px solid var(--color-primary, #1677ff)'
            : '2px solid transparent',
        }}
      >
        <Space>
          <Typography.Text strong={isSelected}>{row.config_name}</Typography.Text>
          <Tag color={STATUS_COLOR[row.status]}>{STATUS_LABEL[row.status] ?? row.status}</Tag>
        </Space>
      </List.Item>
    );
  }

  function renderSegmentRow(seg: EquipmentCodeFormatSegment, idx: number): JSX.Element {
    return (
      <List.Item
        data-testid="equipment-code-segment-row"
        data-segment-index={idx}
        actions={[
          <Button
            key="up"
            size="small"
            icon={<ArrowUpOutlined />}
            data-testid="equipment-code-segment-up"
            disabled={!editable || idx === 0}
            onClick={() =>
              setFormat((prev) => ({
                ...prev,
                segments: reorder(prev.segments, idx, -1),
              }))
            }
          />,
          <Button
            key="down"
            size="small"
            icon={<ArrowDownOutlined />}
            data-testid="equipment-code-segment-down"
            disabled={!editable || idx === format.segments.length - 1}
            onClick={() =>
              setFormat((prev) => ({
                ...prev,
                segments: reorder(prev.segments, idx, 1),
              }))
            }
          />,
          <Button
            key="del"
            size="small"
            danger
            icon={<DeleteOutlined />}
            data-testid="equipment-code-segment-delete"
            disabled={!editable}
            onClick={() =>
              setFormat((prev) => ({
                ...prev,
                segments: removed(prev.segments, idx),
              }))
            }
          />,
        ]}
      >
        <Space wrap>
          <Tag color="blue">{idx + 1}</Tag>
          <Select<EquipmentCodeSegmentType>
            data-testid="equipment-code-segment-type"
            size="small"
            style={{ width: 110 }}
            disabled={!editable}
            value={seg.type}
            options={SEGMENT_TYPES.map((type) => ({
              value: type,
              label: SEGMENT_TYPE_LABEL[type],
            }))}
            onChange={(type) => patchSegment(idx, withNewType(seg, type, format.separator))}
          />
          <Input
            data-testid="equipment-code-segment-key"
            size="small"
            style={{ width: 160 }}
            placeholder="段 key"
            disabled={!editable}
            value={seg.key}
            onChange={(e) => patchSegment(idx, { key: e.target.value })}
          />
          {seg.type !== 'delimiter' && (
            <Input
              data-testid="equipment-code-segment-length"
              size="small"
              type="number"
              min={1}
              max={50}
              style={{ width: 75 }}
              placeholder="长度"
              disabled={!editable}
              value={String(seg.length ?? 1)}
              onChange={(e) =>
                patchSegment(idx, { length: Number(e.target.value) || 1 })
              }
            />
          )}
          {seg.type === 'enum' && (
            <Input
              data-testid="equipment-code-segment-values"
              size="small"
              style={{ width: 200 }}
              placeholder="枚举值，逗号分隔：R,V,T"
              disabled={!editable}
              value={(seg.values ?? []).join(',')}
              onChange={(e) =>
                patchSegment(idx, { values: e.target.value.split(',') })
              }
            />
          )}
          {seg.type === 'constant' && (
            <Input
              data-testid="equipment-code-segment-value"
              size="small"
              style={{ width: 130 }}
              placeholder="常量值"
              disabled={!editable}
              value={seg.value ?? ''}
              onChange={(e) => patchSegment(idx, { value: e.target.value })}
            />
          )}
          {seg.type === 'free_text' && (
            <Input
              data-testid="equipment-code-segment-regex"
              size="small"
              style={{ width: 170 }}
              placeholder="正则（可选）"
              disabled={!editable}
              value={seg.regex ?? ''}
              onChange={(e) => patchSegment(idx, { regex: e.target.value })}
            />
          )}
          {seg.type === 'delimiter' && (
            <Input
              data-testid="equipment-code-segment-delimiter"
              size="small"
              style={{ width: 100 }}
              placeholder="分隔符值"
              disabled={!editable}
              value={seg.separator ?? format.separator}
              onChange={(e) => patchSegment(idx, { separator: e.target.value })}
            />
          )}
          {seg.type !== 'delimiter' && (
            <Checkbox
              data-testid="equipment-code-segment-required"
              disabled={!editable}
              checked={seg.required !== false}
              onChange={(e) => patchSegment(idx, { required: e.target.checked })}
            >
              必填
            </Checkbox>
          )}
        </Space>
      </List.Item>
    );
  }

  const canPublish = isCompany ? canApprovePublish : canWrite;

  return (
    <div data-testid="equipment-code-designer-page">
      <PageHeader
        title={isCompany ? '公司级设备编号模板' : '设备编号模板设计器'}
        actions={
          <>
            <Button
              icon={<ReloadOutlined />}
              data-testid="equipment-code-refresh"
              loading={loading}
              onClick={() => void load(selectedId ?? undefined)}
            >
              刷新
            </Button>
            <Button
              icon={<DownloadOutlined />}
              data-testid="equipment-code-download-template"
              loading={templateLoading}
              onClick={() => void handleDownloadTemplate()}
            >
              下载导入模板
            </Button>
            <Button
              icon={<UploadOutlined />}
              data-testid="equipment-code-import-open"
              disabled={!canWrite}
              onClick={openImport}
            >
              导入规格
            </Button>
            {!isCompany && (
              <Button
                icon={<CopyOutlined />}
                data-testid="equipment-code-fork-open"
                disabled={!canWrite}
                onClick={() => void openFork()}
              >
                从公司模板创建
              </Button>
            )}
            <Button
              type="primary"
              icon={<PlusOutlined />}
              data-testid="equipment-code-create-open"
              disabled={!canWrite}
              onClick={openCreate}
            >
              新建
            </Button>
          </>
        }
      />

      {loadError && <Alert type="error" showIcon message={loadError} style={{ marginBottom: 12 }} />}
      {importSummary && (
        <Alert
          type="success"
          showIcon
          closable
          message={importSummary}
          onClose={() => setImportSummary(null)}
          style={{ marginBottom: 12 }}
        />
      )}
      {actionError && (
        <Alert
          type="error"
          showIcon
          closable
          message={actionError}
          onClose={() => setActionError(null)}
          style={{ marginBottom: 12 }}
        />
      )}

      <Spin spinning={loading}>
        <Row gutter={16}>
          <Col span={7}>
            <Card title={isCompany ? '公司模板' : '项目配置'} size="small">
              {configs.length === 0 && !loading ? (
                <Empty description={isCompany ? '暂无公司级模板' : '暂无项目级配置'} />
              ) : (
                <List
                  data-testid="equipment-code-config-list"
                  size="small"
                  dataSource={configs}
                  renderItem={renderConfigRow}
                />
              )}
            </Card>
          </Col>
          <Col span={17}>
            {selected ? (
              <>
                <Card
                  size="small"
                  title={
                    <Space>
                      <span>{selected.config_name}</span>
                      <Tag color={STATUS_COLOR[selected.status]}>
                        {STATUS_LABEL[selected.status] ?? selected.status}
                      </Tag>
                    </Space>
                  }
                  style={{ marginBottom: 16 }}
                  actions={[
                    <Button
                      key="save"
                      type="primary"
                      size="small"
                      icon={<SaveOutlined />}
                      data-testid="equipment-code-save"
                      loading={saving}
                      disabled={!editable || hasErrors}
                      onClick={() => void handleSave()}
                    >
                      保存
                    </Button>,
                    <Button
                      key="copy"
                      size="small"
                      icon={<CopyOutlined />}
                      data-testid="equipment-code-copy"
                      loading={busyAction === 'copy'}
                      disabled={!canWrite || hasErrors}
                      onClick={() => void handleSaveAsCopy()}
                    >
                      另存副本
                    </Button>,
                    ...(status === 'DRAFT'
                      ? [
                          <Button
                            key="submit"
                            size="small"
                            data-testid="equipment-code-action-submit"
                            loading={busyAction === 'submit'}
                            disabled={!canWrite || hasErrors}
                            onClick={() => void handleAction('submit')}
                          >
                            提交
                          </Button>,
                        ]
                      : []),
                    ...(status === 'PENDING'
                      ? [
                          <Button
                            key="approve"
                            size="small"
                            data-testid="equipment-code-action-approve"
                            loading={busyAction === 'approve'}
                            disabled={!canReview}
                            onClick={() => void handleAction('approve')}
                          >
                            批准
                          </Button>,
                          ...(!isCompany
                            ? [
                                <Button
                                  key="reject"
                                  size="small"
                                  data-testid="equipment-code-action-reject"
                                  loading={busyAction === 'reject'}
                                  disabled={!canReview}
                                  onClick={() => void handleAction('reject')}
                                >
                                  驳回
                                </Button>,
                              ]
                            : []),
                        ]
                      : []),
                    ...(status === 'APPROVED'
                      ? [
                          <Button
                            key="publish"
                            size="small"
                            type="primary"
                            data-testid="equipment-code-action-publish"
                            loading={busyAction === 'publish'}
                            disabled={!canPublish}
                            onClick={() => void handleAction('publish')}
                          >
                            发布
                          </Button>,
                        ]
                      : []),
                    ...(status !== 'OBSOLETE'
                      ? [
                          <Button
                            key="obsolete"
                            size="small"
                            data-testid="equipment-code-action-obsolete"
                            loading={busyAction === 'obsolete'}
                            disabled={!canObsolete}
                            onClick={() => void handleAction('obsolete')}
                          >
                            作废
                          </Button>,
                        ]
                      : []),
                    ...(canWrite
                      ? [
                          <Popconfirm
                            key="delete"
                            title="确认删除该配置？"
                            onConfirm={() => void handleDelete()}
                          >
                            <Button
                              size="small"
                              danger
                              icon={<DeleteOutlined />}
                              data-testid="equipment-code-delete"
                              loading={busyAction === 'delete'}
                            >
                              删除
                            </Button>
                          </Popconfirm>,
                        ]
                      : []),
                  ]}
                >
                  <Space direction="vertical" style={{ width: '100%' }} size={12}>
                    <Space>
                      <Typography.Text type="secondary">默认分隔符</Typography.Text>
                      <Input
                        data-testid="equipment-code-separator"
                        style={{ width: 120 }}
                        placeholder="如 -（空 = 不分隔）"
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
                        data-testid="equipment-code-segments"
                        size="small"
                        dataSource={format.segments.map((seg, idx) => ({ seg, idx }))}
                        renderItem={(item) => renderSegmentRow(item.seg, item.idx)}
                      />
                    )}
                    <Button
                      type="dashed"
                      icon={<PlusOutlined />}
                      data-testid="equipment-code-segment-add"
                      disabled={!editable}
                      onClick={() =>
                        setFormat((prev) => ({
                          ...prev,
                          segments: [...prev.segments, newEquipmentSegment(prev.segments)],
                        }))
                      }
                    >
                      添加段
                    </Button>
                  </Space>
                </Card>

                <Card title="实时预览" size="small" style={{ marginBottom: 16 }}>
                  <Typography.Text
                    data-testid="equipment-code-preview"
                    style={{ fontFamily: 'var(--font-mono, monospace)', fontSize: 16 }}
                  >
                    {preview || '（空）'}
                  </Typography.Text>
                </Card>

                <Card title="格式校验（EQP-V01..V08）" size="small">
                  {issues.length === 0 ? (
                    <Tag color="success" data-testid="equipment-code-validation-ok">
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
                          data-testid="equipment-code-issue"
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
          </Col>
        </Row>
      </Spin>

      <Modal
        title="新建设备编号模板"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        onOk={() => void handleCreate()}
        confirmLoading={creating}
        okButtonProps={{ disabled: Boolean(createNameIssue) }}
        okText="创建"
        cancelText="取消"
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Input
            data-testid="equipment-code-create-name"
            placeholder={isCompany ? '模板名称，如 CLIENT_EQP' : '配置名，如 CLIENT_EQP'}
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          {createNameIssue && (
            <Alert
              type="error"
              showIcon
              message={`${createNameIssue.rule}：${createNameIssue.message}`}
            />
          )}
          {createError && <Alert type="error" showIcon message={createError} />}
        </Space>
      </Modal>

      <Modal
        title="从公司模板创建项目配置"
        open={forkOpen}
        onCancel={() => setForkOpen(false)}
        onOk={() => void handleFork()}
        confirmLoading={forking}
        okText="创建"
        cancelText="取消"
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Select
            style={{ width: '100%' }}
            placeholder="选择公司模板"
            value={forkTemplateId || undefined}
            onChange={(v) => setForkTemplateId(v)}
            options={forkTemplates.map((t) => ({
              value: t.template_id,
              label: `${t.template_name}（${STATUS_LABEL[t.status] ?? t.status}）`,
            }))}
            notFoundContent="暂无公司模板"
          />
          <Input
            data-testid="equipment-code-fork-name"
            placeholder="项目配置名"
            value={forkName}
            onChange={(e) => setForkName(e.target.value)}
          />
          {forkError && <Alert type="error" showIcon message={forkError} />}
        </Space>
      </Modal>

      <Modal
        title="导入设备编号规格"
        open={importOpen}
        onCancel={() => setImportOpen(false)}
        onOk={() => void handleImport()}
        confirmLoading={importing}
        okText="导入"
        cancelText="取消"
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Typography.Text type="secondary">
            支持 .doc / .docx / .xlsx / .xls / .txt。导入后生成 DRAFT 草稿。
          </Typography.Text>
          <Input
            data-testid="equipment-code-import-name"
            placeholder={isCompany ? '模板名称' : '配置名'}
            value={importName}
            onChange={(e) => setImportName(e.target.value)}
          />
          <Upload
            accept=".doc,.docx,.xlsx,.xls,.txt"
            maxCount={1}
            fileList={importFiles}
            beforeUpload={(file) => {
              setImportError(null);
              setImportFiles([file]);
              if (!importName.trim()) {
                setImportName(file.name.replace(/\.[^.]+$/, ''));
              }
              return false;
            }}
            onRemove={() => {
              setImportFiles([]);
              return true;
            }}
          >
            <Button icon={<UploadOutlined />} data-testid="equipment-code-import-select">
              选择文件
            </Button>
          </Upload>
          {importError && (
            <Alert
              type="error"
              showIcon
              message={importError}
              data-testid="equipment-code-import-error"
            />
          )}
        </Space>
      </Modal>
    </div>
  );
}

export default EquipmentCodeDesignerPage;
