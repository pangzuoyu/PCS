/**
 * 管道编号及物流代码（原「符号表」，SPEC §7.9.4）。
 *
 * 数据源 = 当前项目作用域下的有效物流代码：
 * - 项目级 `ProjectStreamSymbol`（可新增 / 编辑 / 删除）
 * - 继承自公司级的 PUBLISHED 符号（只读；可通过「继承公司符号」复制到项目）
 *
 * 后端端点见 `src/api/streamSymbols.ts`；写权限与后端同口径：
 * `PROCESS_CONTROLLER` / `SYSTEM_ADMIN`。
 */
import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Empty,
  Form,
  Input,
  Modal,
  Popconfirm,
  Space,
  Switch,
  Table,
  Tag,
  Typography,
  Upload,
} from 'antd';
import type { UploadFile } from 'antd';
import {
  CopyOutlined,
  DeleteOutlined,
  DownloadOutlined,
  EditOutlined,
  PlusOutlined,
  ReloadOutlined,
  UploadOutlined,
} from '@ant-design/icons';

import { PageHeader } from '../../components/common/PageHeader';
import { describePcsError } from '../../api/errors';
import {
  streamSymbolsApi,
  type MediumCodeImportResponse,
  type ProjectStreamSymbolRow,
} from '../../api/streamSymbols';
import { useAuth } from '../../store/auth';
import type { StrictColumns } from '../../types/strictColumns';

interface Props {
  /** 当前项目 id（路由层 `ProjectScopeGate` 提供，绝不用占位 id）。 */
  projectId: string;
}

interface SymbolFormValues {
  symbol: string;
  name: string;
  category?: string;
  is_active?: boolean;
}

const WRITE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const REVIEW_ROLES = ['REVIEWER', 'SYSTEM_ADMIN'] as const;

const IMPORT_ACTION_LABEL: Record<string, string> = {
  CREATED: '新增',
  UPDATED: '更新',
  SKIPPED: '跳过',
};

const STATUS_LABEL: Record<string, string> = {
  DRAFT: '草稿',
  PENDING: '审批中',
  APPROVED: '已批准',
  PUBLISHED: '已发布',
  OBSOLETE: '已作废',
  INHERITED: '继承',
};

const STATUS_COLOR: Record<string, string> = {
  DRAFT: 'default',
  PENDING: 'processing',
  APPROVED: 'cyan',
  PUBLISHED: 'green',
  OBSOLETE: 'red',
  INHERITED: 'blue',
};

type ModalState =
  | { mode: 'create' }
  | { mode: 'edit'; row: ProjectStreamSymbolRow }
  | null;

export function SymbolTablePage({ projectId }: Props): JSX.Element {
  const role = useAuth((s) => s.role);
  const canWrite = role !== null && (WRITE_ROLES as readonly string[]).includes(role);
  const canReview =
    role !== null && (REVIEW_ROLES as readonly string[]).includes(role);

  const [rows, setRows] = useState<ProjectStreamSymbolRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [modal, setModal] = useState<ModalState>(null);
  const [modalError, setModalError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [forking, setForking] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [formKey, setFormKey] = useState(0);
  const [form] = Form.useForm<SymbolFormValues>();
  const [importOpen, setImportOpen] = useState(false);
  const [importFiles, setImportFiles] = useState<UploadFile[]>([]);
  const [importing, setImporting] = useState(false);
  const [importError, setImportError] = useState<string | null>(null);
  const [importPreview, setImportPreview] = useState<MediumCodeImportResponse | null>(null);
  const [importResult, setImportResult] = useState<MediumCodeImportResponse | null>(null);
  const [templateLoading, setTemplateLoading] = useState(false);

  const load = useCallback(async (): Promise<void> => {
    setLoading(true);
    setLoadError(null);
    try {
      setRows(await streamSymbolsApi.listProject(projectId));
    } catch (err) {
      setRows([]);
      setLoadError(describePcsError(err, '加载物流代码失败'));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void load();
  }, [load]);

  function openCreate(): void {
    setModalError(null);
    setActionError(null);
    setFormKey((n) => n + 1);
    setModal({ mode: 'create' });
  }

  function openEdit(row: ProjectStreamSymbolRow): void {
    setModalError(null);
    setActionError(null);
    setFormKey((n) => n + 1);
    setModal({ mode: 'edit', row });
  }

  function closeModal(): void {
    setModal(null);
    setModalError(null);
  }

  async function handleSubmit(values: SymbolFormValues): Promise<void> {
    setSaving(true);
    setModalError(null);
    try {
      if (modal?.mode === 'edit' && modal.row.project_symbol_id) {
        await streamSymbolsApi.update(projectId, modal.row.project_symbol_id, {
          name: values.name.trim(),
          category: values.category?.trim() ?? '',
          is_active: values.is_active ?? true,
          override: {},
        });
      } else {
        const category = values.category?.trim();
        await streamSymbolsApi.create(projectId, {
          symbol: values.symbol.trim(),
          name: values.name.trim(),
          category: category ? category : null,
        });
      }
      closeModal();
      await load();
    } catch (err) {
      setModalError(describePcsError(err, '保存物流代码失败', '无权保存'));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(row: ProjectStreamSymbolRow): Promise<void> {
    if (!row.project_symbol_id) return;
    setActionError(null);
    setBusyId(row.project_symbol_id);
    try {
      await streamSymbolsApi.remove(projectId, row.project_symbol_id);
      await load();
    } catch (err) {
      setActionError(describePcsError(err, '删除物流代码失败', '无权删除'));
    } finally {
      setBusyId(null);
    }
  }

  function openImport(): void {
    setImportFiles([]);
    setImportPreview(null);
    setImportError(null);
    setImportOpen(true);
  }

  function closeImport(): void {
    setImportOpen(false);
    setImportPreview(null);
    setImportError(null);
  }

  async function handleDownloadTemplate(): Promise<void> {
    setActionError(null);
    setTemplateLoading(true);
    try {
      const blob = await streamSymbolsApi.downloadTemplate(projectId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'medium-code-template.xlsx';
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

  function selectedImportFile(): File | null {
    const entry = importFiles[0];
    return entry?.originFileObj ?? (entry instanceof File ? entry : null);
  }

  async function handlePreviewImport(): Promise<void> {
    const file = selectedImportFile();
    if (!file) {
      setImportError('请先选择要导入的 Excel 文件');
      return;
    }
    setImporting(true);
    setImportError(null);
    try {
      const res = await streamSymbolsApi.previewImport(projectId, file);
      setImportPreview(res);
    } catch (err) {
      setImportError(describePcsError(err, '解析介质代码失败', '无权导入'));
    } finally {
      setImporting(false);
    }
  }

  async function handleSaveImport(): Promise<void> {
    const file = selectedImportFile();
    if (!file) {
      setImportError('请先选择要导入的 Excel 文件');
      return;
    }
    setImporting(true);
    setImportError(null);
    try {
      const res = await streamSymbolsApi.importFile(projectId, file);
      setImportResult(res);
      closeImport();
      await load();
    } catch (err) {
      setImportError(describePcsError(err, '保存介质代码草稿失败', '无权保存'));
    } finally {
      setImporting(false);
    }
  }

  async function handleTransition(
    row: ProjectStreamSymbolRow,
    action: 'submit' | 'approve' | 'reject' | 'publish',
  ): Promise<void> {
    if (!row.project_symbol_id) return;
    const labels = {
      submit: '提交校审失败',
      approve: '审核通过失败',
      reject: '退回失败',
      publish: '发布失败',
    };
    setActionError(null);
    setBusyId(row.project_symbol_id);
    try {
      await streamSymbolsApi.transition(projectId, row.project_symbol_id, action);
      await load();
    } catch (err) {
      setActionError(describePcsError(err, labels[action], '无权操作'));
    } finally {
      setBusyId(null);
    }
  }

  async function handleSubmitDrafts(): Promise<void> {
    const drafts = rows.filter(
      (row) =>
        row.source === 'PROJECT' &&
        row.project_symbol_id &&
        row.status === 'DRAFT',
    );
    if (drafts.length === 0) return;
    setActionError(null);
    setBusyId('submit-all');
    try {
      for (const row of drafts) {
        await streamSymbolsApi.transition(
          projectId,
          row.project_symbol_id!,
          'submit',
        );
      }
    } catch (err) {
      setActionError(describePcsError(err, '提交校审失败', '无权提交'));
    } finally {
      setBusyId(null);
      await load();
    }
  }

  async function handleCopyToProject(row: ProjectStreamSymbolRow): Promise<void> {
    setActionError(null);
    setBusyId(row.symbol);
    try {
      await streamSymbolsApi.create(projectId, {
        symbol: row.symbol,
        name: row.name,
        category: row.category,
      });
      await load();
    } catch (err) {
      setActionError(describePcsError(err, '复制为项目物流代码失败', '无权新增'));
    } finally {
      setBusyId(null);
    }
  }

  async function handleFork(): Promise<void> {
    setActionError(null);
    setForking(true);
    try {
      await streamSymbolsApi.fork(projectId);
      await load();
    } catch (err) {
      setActionError(describePcsError(err, '继承公司符号失败', '无权继承'));
    } finally {
      setForking(false);
    }
  }

  const columns: StrictColumns<ProjectStreamSymbolRow> = [
    {
      title: '符号',
      dataIndex: 'symbol',
      width: 140,
      render: (v: string) => (
        <span style={{ fontFamily: 'var(--font-mono, monospace)' }}>{v}</span>
      ),
    },
    {
      title: '描述',
      dataIndex: 'name',
    },
    {
      title: '分类',
      dataIndex: 'category',
      width: 140,
      render: (v: string | null) => v || '—',
    },
    {
      title: '来源',
      dataIndex: 'source',
      width: 110,
      render: (source: ProjectStreamSymbolRow['source']) => (
        <Tag
          color={source === 'PROJECT' ? 'blue' : 'default'}
          data-testid="symbol-source"
          data-source={source}
        >
          {source === 'PROJECT' ? '项目' : '公司（继承）'}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 150,
      render: (status: string, row: ProjectStreamSymbolRow) => (
        <Space size={4}>
          <Tag
            color={STATUS_COLOR[status] ?? 'default'}
            data-testid="symbol-status"
            data-status={status}
          >
            {STATUS_LABEL[status] ?? status}
          </Tag>
          {!row.is_active && <Tag data-testid="symbol-inactive">已停用</Tag>}
        </Space>
      ),
    },
    {
      title: '操作',
      width: 240,
      render: (_: unknown, row: ProjectStreamSymbolRow) => {
        if (row.source !== 'PROJECT' || !row.project_symbol_id) {
          if (!canWrite) {
            return <Typography.Text type="secondary">只读继承</Typography.Text>;
          }
          return (
            <Space size={4}>
              <Typography.Text type="secondary">只读继承</Typography.Text>
              <Button
                size="small"
                icon={<CopyOutlined />}
                data-testid="symbol-copy"
                data-symbol={row.symbol}
                loading={busyId === row.symbol}
                onClick={() => void handleCopyToProject(row)}
              >
                复制到项目
              </Button>
            </Space>
          );
        }
        const buttons: JSX.Element[] = [];
        if (canWrite && row.status === 'DRAFT') {
          buttons.push(
            <Button
              key="edit"
              size="small"
              icon={<EditOutlined />}
              data-testid="symbol-edit"
              data-symbol={row.symbol}
              onClick={() => openEdit(row)}
            >
              编辑
            </Button>,
            <Button
              key="submit"
              size="small"
              loading={busyId === row.project_symbol_id}
              data-testid="symbol-submit"
              data-symbol={row.symbol}
              onClick={() => void handleTransition(row, 'submit')}
            >
              提交校审
            </Button>,
            <Popconfirm
              key="delete"
              title={`删除物流代码「${row.symbol}」？`}
              okText="删除"
              cancelText="取消"
              okButtonProps={{
                danger: true,
                'data-testid': 'symbol-delete-confirm',
              }}
              onConfirm={() => handleDelete(row)}
            >
              <Button
                size="small"
                danger
                icon={<DeleteOutlined />}
                loading={busyId === row.project_symbol_id}
                data-testid="symbol-delete"
                data-symbol={row.symbol}
              >
                删除
              </Button>
            </Popconfirm>,
          );
        }
        if (canReview && row.status === 'PENDING') {
          buttons.push(
            <Button
              key="approve"
              size="small"
              loading={busyId === row.project_symbol_id}
              data-testid="symbol-approve"
              data-symbol={row.symbol}
              onClick={() => void handleTransition(row, 'approve')}
            >
              通过
            </Button>,
            <Button
              key="reject"
              size="small"
              loading={busyId === row.project_symbol_id}
              data-testid="symbol-reject"
              data-symbol={row.symbol}
              onClick={() => void handleTransition(row, 'reject')}
            >
              退回
            </Button>,
          );
        }
        if (canWrite && row.status === 'APPROVED') {
          buttons.push(
            <Button
              key="publish"
              size="small"
              loading={busyId === row.project_symbol_id}
              data-testid="symbol-publish"
              data-symbol={row.symbol}
              onClick={() => void handleTransition(row, 'publish')}
            >
              发布
            </Button>,
          );
        }
        if (buttons.length === 0) {
          return <Typography.Text type="secondary">—</Typography.Text>;
        }
        return <Space size={4}>{buttons}</Space>;
      },
    },
  ];

  const editingRow = modal?.mode === 'edit' ? modal.row : null;
  const initialValues: SymbolFormValues = editingRow
    ? {
        symbol: editingRow.symbol,
        name: editingRow.name,
        category: editingRow.category ?? '',
        is_active: editingRow.is_active,
      }
    : { symbol: '', name: '', category: '', is_active: true };

  return (
    <div data-testid="symbol-table-page">
      <PageHeader
        title="管道编号及物流代码"
        actions={
          <>
            <Button
              icon={<ReloadOutlined />}
              data-testid="symbol-refresh"
              loading={loading}
              onClick={() => void load()}
            >
              刷新
            </Button>
            <Button
              href="/pipe-class/code-format"
              data-testid="symbol-code-format-link"
            >
              管道编号规则
            </Button>
            {canWrite && (
              <Button
                icon={<DownloadOutlined />}
                data-testid="symbol-template-download"
                loading={templateLoading}
                onClick={() => void handleDownloadTemplate()}
              >
                下载标准模板
              </Button>
            )}
            {canWrite && (
              <Button
                icon={<UploadOutlined />}
                data-testid="symbol-import"
                onClick={openImport}
              >
                导入介质代码
              </Button>
            )}
            {canWrite && (
              <Button
                data-testid="symbol-fork"
                loading={forking}
                onClick={() => void handleFork()}
              >
                继承公司符号
              </Button>
            )}
            {canWrite &&
              rows.some(
                (row) =>
                  row.source === 'PROJECT' &&
                  row.project_symbol_id &&
                  row.status === 'DRAFT',
              ) && (
                <Button
                  data-testid="symbol-submit-drafts"
                  loading={busyId === 'submit-all'}
                  onClick={() => void handleSubmitDrafts()}
                >
                  提交草稿校审
                </Button>
              )}
            {canWrite && (
              <Button
                type="primary"
                icon={<PlusOutlined />}
                data-testid="symbol-add"
                onClick={openCreate}
              >
                新增物流代码
              </Button>
            )}
          </>
        }
      />

      {importResult && (
        <Alert
          type={importResult.warnings.length > 0 || importResult.skipped > 0 ? 'warning' : 'success'}
          showIcon
          closable
          message={`介质代码已保存为草稿：新增 ${importResult.created}，更新 ${importResult.updated}，跳过 ${importResult.skipped}`}
          description={
            importResult.warnings.length > 0 ? (
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {importResult.warnings.map((w, i) => (
                  <li key={`${i}-${w}`}>{w}</li>
                ))}
              </ul>
            ) : undefined
          }
          data-testid="symbol-import-result"
          style={{ marginBottom: 12 }}
          onClose={() => setImportResult(null)}
        />
      )}

      {actionError && (
        <Alert
          type="error"
          showIcon
          closable
          message={actionError}
          data-testid="symbol-action-error"
          style={{ marginBottom: 12 }}
          onClose={() => setActionError(null)}
        />
      )}

      {loadError ? (
        <Alert
          type="error"
          showIcon
          message="物流代码加载失败"
          description={loadError}
          data-testid="symbol-load-error"
        />
      ) : (
        <Table<ProjectStreamSymbolRow>
          rowKey={(row) =>
            row.project_symbol_id ? `project:${row.project_symbol_id}` : `company:${row.symbol}`
          }
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={false}
          size="middle"
          locale={{
            emptyText: (
              <Empty description="暂无物流代码" data-testid="symbol-empty" />
            ),
          }}
          onRow={(record) =>
            ({
              'data-testid': 'symbol-row',
              'data-symbol': record.symbol,
            }) as React.HTMLAttributes<HTMLElement>
          }
        />
      )}

      <Modal
        open={modal !== null}
        destroyOnHidden
        title={modal?.mode === 'edit' ? '编辑物流代码' : '新增物流代码'}
        okText="保存"
        cancelText="取消"
        confirmLoading={saving}
        okButtonProps={{ 'data-testid': 'symbol-modal-save' }}
        cancelButtonProps={{ 'data-testid': 'symbol-modal-cancel' }}
        onOk={() => form.submit()}
        onCancel={closeModal}
      >
        <Form<SymbolFormValues>
          key={formKey}
          form={form}
          layout="vertical"
          initialValues={initialValues}
          onFinish={(values) => void handleSubmit(values)}
          preserve={false}
        >
          <Form.Item
            label="符号"
            name="symbol"
            rules={[
              { required: true, message: '请输入符号' },
              { max: 50, message: '符号不超过 50 个字符' },
            ]}
          >
            <Input
              data-testid="symbol-form-symbol"
              disabled={modal?.mode === 'edit'}
              placeholder="例如 P、WW"
            />
          </Form.Item>
          <Form.Item
            label="描述"
            name="name"
            rules={[
              { required: true, message: '请输入描述' },
              { max: 200, message: '描述不超过 200 个字符' },
            ]}
          >
            <Input data-testid="symbol-form-name" placeholder="例如 PROCESS FLUID" />
          </Form.Item>
          <Form.Item label="分类" name="category">
            <Input data-testid="symbol-form-category" placeholder="例如 PROCESS" />
          </Form.Item>
          {modal?.mode === 'edit' && (
            <Form.Item label="启用" name="is_active" valuePropName="checked">
              <Switch data-testid="symbol-form-active" />
            </Form.Item>
          )}
        </Form>
        {modalError && (
          <Alert
            type="error"
            showIcon
            message={modalError}
            data-testid="symbol-modal-error"
            style={{ marginTop: 12 }}
          />
        )}
      </Modal>

      <Modal
        open={importOpen}
        title={importPreview ? '确认保存介质代码草稿' : '导入介质代码'}
        okText={importPreview ? '保存草稿' : '解析预览'}
        cancelText="取消"
        confirmLoading={importing}
        okButtonProps={{
          'data-testid': importPreview ? 'symbol-import-save' : 'symbol-import-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'symbol-import-cancel' }}
        onOk={() =>
          importPreview
            ? void handleSaveImport()
            : void handlePreviewImport()
        }
        onCancel={closeImport}
        width={importPreview ? 720 : 520}
      >
        <Space direction="vertical" style={{ width: '100%' }} size={12}>
          <Alert
            type="info"
            showIcon
            message="支持 PPG 原始介质代码表及标准模板（.xls / .xlsx）"
            description="先解析预览（不写入数据库），确认无误后保存为草稿；保存后再到列表提交校审。标准模板含 PROCESS / UTILITY / 说明 三个工作表。"
          />
          {!importPreview && (
            <>
              <Button
                icon={<DownloadOutlined />}
                data-testid="symbol-import-template-download"
                loading={templateLoading}
                onClick={() => void handleDownloadTemplate()}
              >
                下载标准模板
              </Button>
              <Upload
                accept=".xls,.xlsx"
                maxCount={1}
                fileList={importFiles}
                beforeUpload={(file) => {
                  if (!/\.(xls|xlsx)$/i.test(file.name)) {
                    setImportError('只支持 .xls / .xlsx 文件');
                    return Upload.LIST_IGNORE;
                  }
                  if (file.size > 10 * 1024 * 1024) {
                    setImportError('文件超过 10 MB 上限');
                    return Upload.LIST_IGNORE;
                  }
                  setImportError(null);
                  setImportPreview(null);
                  setImportFiles([file]);
                  return false;
                }}
                onRemove={() => {
                  setImportFiles([]);
                  setImportPreview(null);
                  return true;
                }}
              >
                <Button icon={<UploadOutlined />} data-testid="symbol-import-select">
                  选择文件
                </Button>
              </Upload>
            </>
          )}
          {importPreview && (
            <>
              <Alert
                type={
                  importPreview.warnings.length > 0 || importPreview.skipped > 0
                    ? 'warning'
                    : 'success'
                }
                showIcon
                message={`解析完成：新增 ${importPreview.created}，更新 ${importPreview.updated}，跳过 ${importPreview.skipped}`}
                description={
                  importPreview.warnings.length > 0 ? (
                    <ul style={{ margin: 0, paddingLeft: 18 }}>
                      {importPreview.warnings.map((w, i) => (
                        <li key={`${i}-${w}`}>{w}</li>
                      ))}
                    </ul>
                  ) : undefined
                }
                data-testid="symbol-import-preview"
              />
              <Table
                rowKey={(item) => item.code}
                size="small"
                pagination={{ pageSize: 8, hideOnSinglePage: true }}
                dataSource={importPreview.items}
                columns={[
                  { title: '代码', dataIndex: 'code', width: 100 },
                  { title: '描述', dataIndex: 'name' },
                  { title: '分类', dataIndex: 'category', width: 100 },
                  {
                    title: '动作',
                    dataIndex: 'action',
                    width: 80,
                    render: (value: string) =>
                      IMPORT_ACTION_LABEL[value] ?? value,
                  },
                  {
                    title: '说明',
                    dataIndex: 'reason',
                    render: (value: string | null) => value || '—',
                  },
                ]}
              />
            </>
          )}
          {importError && (
            <Alert
              type="error"
              showIcon
              message={importError}
              data-testid="symbol-import-error"
            />
          )}
        </Space>
      </Modal>
    </div>
  );
}

export default SymbolTablePage;
