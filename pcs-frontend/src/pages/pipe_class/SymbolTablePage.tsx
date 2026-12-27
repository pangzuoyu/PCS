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
    setImportError(null);
    setImportOpen(true);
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

  async function handleImport(): Promise<void> {
    const entry = importFiles[0];
    const file = entry?.originFileObj ?? (entry instanceof File ? entry : null);
    if (!file) {
      setImportError('请先选择要导入的 Excel 文件');
      return;
    }
    setImporting(true);
    setImportError(null);
    try {
      const res = await streamSymbolsApi.importFile(projectId, file);
      setImportResult(res);
      setImportOpen(false);
      await load();
    } catch (err) {
      setImportError(describePcsError(err, '导入介质代码失败', '无权导入'));
    } finally {
      setImporting(false);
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
      width: 170,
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
        if (!canWrite) {
          return <Typography.Text type="secondary">—</Typography.Text>;
        }
        return (
          <Space size={4}>
            <Button
              size="small"
              icon={<EditOutlined />}
              data-testid="symbol-edit"
              data-symbol={row.symbol}
              onClick={() => openEdit(row)}
            >
              编辑
            </Button>
            <Popconfirm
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
            </Popconfirm>
          </Space>
        );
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
          message={`介质代码导入完成：新增 ${importResult.created}，更新 ${importResult.updated}，跳过 ${importResult.skipped}`}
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
        title="导入介质代码"
        okText="开始导入"
        cancelText="取消"
        confirmLoading={importing}
        okButtonProps={{ 'data-testid': 'symbol-import-confirm' }}
        cancelButtonProps={{ 'data-testid': 'symbol-import-cancel' }}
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
            message="支持 PPG 原始介质代码表及标准模板（.xls / .xlsx）"
            description="自动识别 PROCESS / UTILITY 工作表与 Code / Medium 列，去除首尾空白；重复代码保留首次出现项。标准模板含 PROCESS / UTILITY / 说明 三个工作表。"
          />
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
              setImportFiles([file]);
              return false;
            }}
            onRemove={() => {
              setImportFiles([]);
              return true;
            }}
          >
            <Button icon={<UploadOutlined />} data-testid="symbol-import-select">
              选择文件
            </Button>
          </Upload>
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
