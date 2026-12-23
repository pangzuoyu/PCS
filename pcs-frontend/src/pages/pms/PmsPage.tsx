/**
 * PmsPage — PMS 管道材料规格（P10-H · T2 · TODO-195）。
 *
 * ## 数据源
 *
 * `GET /projects/{project_id}/pms`（**真端点**）⇒ ⇒ 项目作用域来自
 * `useProjectScope`（顶栏的选择器）⇒ ⇒ 换项目 ⇒ 这一页跟着换。
 *
 * ## 索引
 *
 * 列表里的管道材料等级索引列（INDEX）由后端根据等级明细**实时推导**
 * ⇒ ⇒ 新建/编辑/删除/导入等级后重新拉列表 ⇒ 索引自动更新。
 *
 * ## 签署
 *
 * 送审走**通用记录工作流**（`/records/PmsItem/{id}/submit-approval`）
 * ⇒ ⇒ 页面只给 **DRAFT** 行一个「提交审核」按钮 ⇒ ⇒ 状态由后端说了算。
 */
import { useCallback, useEffect, useState } from 'react';
import type { UploadFile } from 'antd';
import {
  Alert,
  Button,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
  Upload,
  message,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { StateBadge } from '../../components/common/StateBadge';
import {
  pmsApi,
  type PmsImportResponse,
  type PmsItem,
  type PmsItemCreate,
  type PmsItemDetail,
  type PmsSpec,
} from '../../api/pms';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type { RecordSignStatus } from '../../types/records';
import type { StrictColumns } from '../../types/strictColumns';
import { PmsDetailDrawer } from './PmsDetailDrawer';

const MAX_IMPORT_BYTES = 10 * 1024 * 1024;

const HAZARD_OPTIONS = [
  { value: 'LOW', label: '低' },
  { value: 'MEDIUM', label: '中' },
  { value: 'HIGH', label: '高' },
];

const HAZARD_COLOR: Record<string, string> = {
  LOW: 'blue',
  MEDIUM: 'gold',
  HIGH: 'red',
};

function isAcceptedFile(file: File): boolean {
  return /\.(doc|docx)$/i.test(file.name);
}

export function PmsPage(): JSX.Element {
  const { projectId, loading: scopeLoading, error: scopeError } = useProjectScope();
  const [items, setItems] = useState<PmsItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<PmsItem | null>(null);
  const [creating, setCreating] = useState(false);
  const [form] = Form.useForm<PmsItemCreate>();
  const [msg, msgCtx] = message.useMessage();

  const [importOpen, setImportOpen] = useState(false);
  const [importFiles, setImportFiles] = useState<UploadFile[]>([]);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<PmsImportResponse | null>(null);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detail, setDetail] = useState<PmsItemDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailSaving, setDetailSaving] = useState(false);

  const reload = useCallback(async () => {
    if (!projectId) {
      setItems([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await pmsApi.list(projectId);
      setItems(res.items ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'PMS 列表加载失败');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function handleSave(): Promise<void> {
    if (!projectId) return;
    const values = await form.validateFields();
    try {
      if (editing) {
        await pmsApi.update(projectId, editing.item_id, values);
        msg.success('已保存');
      } else {
        await pmsApi.create(projectId, values);
        msg.success('已新建（PMS 编号项目内唯一）');
      }
      setEditing(null);
      setCreating(false);
      form.resetFields();
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '保存失败');
    }
  }

  async function handleSubmitApproval(item: PmsItem): Promise<void> {
    try {
      await recordActionsApi.submitApproval('PmsItem', item.item_id, '提交审核');
      msg.success('已提交审核');
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '提交审核失败');
    }
  }

  async function handleDelete(item: PmsItem): Promise<void> {
    if (!projectId) return;
    try {
      await pmsApi.remove(projectId, item.item_id);
      msg.success('已删除');
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '删除失败');
    }
  }

  function openImportModal(): void {
    setImportFiles([]);
    setImportResult(null);
    setImportOpen(true);
  }

  function closeImportModal(): void {
    if (importing) return;
    setImportOpen(false);
    setImportFiles([]);
    setImportResult(null);
  }

  async function handleImportConfirm(): Promise<void> {
    if (importResult) {
      closeImportModal();
      return;
    }
    if (!projectId) return;
    const entry = importFiles[0];
    const file =
      entry?.originFileObj ?? (entry instanceof File ? entry : null);
    if (!file) {
      msg.warning('请先选择要导入的 Word 文件');
      return;
    }
    setImporting(true);
    try {
      const res = await pmsApi.importFile(projectId, file);
      setImportResult(res);
      msg.success(`导入 ${res.imported_count} 条，跳过 ${res.skipped_count} 条`);
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '导入失败');
    } finally {
      setImporting(false);
    }
  }

  async function openDetail(row: PmsItem): Promise<void> {
    if (!projectId) return;
    setDetailOpen(true);
    setDetail(null);
    setDetailLoading(true);
    try {
      const res = await pmsApi.get(projectId, row.item_id);
      setDetail(res);
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '等级明细加载失败');
      setDetailOpen(false);
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleSaveDetail(spec: PmsSpec): Promise<void> {
    if (!projectId || !detail) return;
    setDetailSaving(true);
    try {
      await pmsApi.update(projectId, detail.item_id, {
        pms_no: detail.pms_no,
        description: detail.description,
        pms_class: detail.pms_class,
        hazard_level: detail.hazard_level as PmsItemCreate['hazard_level'],
        spec,
      });
      msg.success('等级明细已保存');
      setDetailOpen(false);
      await reload();
    } catch (err) {
      msg.error(err instanceof Error ? err.message : '等级明细保存失败');
    } finally {
      setDetailSaving(false);
    }
  }

  const columns: StrictColumns<PmsItem> = [
    {
      title: 'PIPING CLASS',
      key: 'piping_class',
      width: 140,
      render: (_v: unknown, row: PmsItem) => (
        <span style={{ fontFamily: 'var(--font-mono, monospace)' }}>
          {row.index_row?.piping_class || row.pms_no}
        </span>
      ),
    },
    {
      title: 'SERVICE',
      key: 'service',
      width: 200,
      render: (_v: unknown, row: PmsItem) => row.index_row?.service || '—',
    },
    {
      title: 'FLUID',
      key: 'fluid',
      width: 180,
      render: (_v: unknown, row: PmsItem) =>
        (row.index_row?.fluid ?? []).join(' 或 ') || '—',
    },
    {
      title: 'Design PRESS (MPa)',
      key: 'design_pressure',
      width: 130,
      render: (_v: unknown, row: PmsItem) => row.index_row?.design_pressure || '—',
    },
    {
      title: 'Design TEMP (°C)',
      key: 'design_temperature',
      width: 130,
      render: (_v: unknown, row: PmsItem) => row.index_row?.design_temperature || '—',
    },
    {
      title: 'FLANGE RATING',
      key: 'flange_rating',
      width: 180,
      render: (_v: unknown, row: PmsItem) => row.index_row?.flange_rating || '—',
    },
    {
      title: 'C.A. (mm)',
      key: 'corrosion_allowance',
      width: 90,
      render: (_v: unknown, row: PmsItem) => row.index_row?.corrosion_allowance || '—',
    },
    {
      title: "BASIC MAT'L",
      key: 'basic_material',
      width: 150,
      render: (_v: unknown, row: PmsItem) => row.index_row?.basic_material || '—',
    },
    {
      title: 'NPS',
      key: 'nps',
      width: 130,
      render: (_v: unknown, row: PmsItem) => row.index_row?.nps || '—',
    },
    {
      title: 'hazard',
      dataIndex: 'hazard_level',
      width: 100,
      render: (h: string) => (
        <Tag color={HAZARD_COLOR[h] ?? 'default'} data-testid="pms-hazard">
          {h}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'sign_status',
      width: 110,
      // ⚠️ 契约里 `sign_status` 是**裸 string**（OpenAPI 不带词表）
      // ⇒ ⇒ 这里断言成仓内的 9 态 union（`types/records.ts`）。
      render: (s: string) => (
        <StateBadge status={s as RecordSignStatus} module="CONFIG" />
      ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 280,
      fixed: 'right',
      render: (_v: unknown, row: PmsItem) => (
        <Space>
          <Button
            size="small"
            data-testid="pms-detail"
            onClick={() => void openDetail(row)}
          >
            明细
          </Button>
          {row.sign_status === 'DRAFT' ? (
            <>
              <Button
                size="small"
                data-testid="pms-edit"
                onClick={() => {
                  setEditing(row);
                  form.setFieldsValue({
                    pms_no: row.pms_no,
                    description: row.description,
                    pms_class: row.pms_class,
                    hazard_level: row.hazard_level as PmsItemCreate['hazard_level'],
                  });
                }}
              >
                编辑
              </Button>
              <Button
                size="small"
                type="primary"
                data-testid="pms-submit"
                onClick={() => void handleSubmitApproval(row)}
              >
                提交审核
              </Button>
              <Popconfirm
                title={`删除 PMS 等级 ${row.pms_no}？`}
                okText="确认删除"
                cancelText="取消"
                onConfirm={() => void handleDelete(row)}
              >
                <Button size="small" danger data-testid="pms-delete">
                  删除
                </Button>
              </Popconfirm>
            </>
          ) : null}
        </Space>
      ),
    },
  ];

  if (scopeError) {
    return (
      <div data-testid="pms-page">
        <PageHeader title="PMS 管道材料规格" module="CONFIG" actions={null as unknown as undefined} />
        <Alert
          type="warning"
          showIcon
          data-testid="pms-scope-error"
          message="没有可用的项目作用域"
          description={scopeError}
        />
      </div>
    );
  }

  return (
    <div data-testid="pms-page">
      <PageHeader
        title="PMS 管道材料规格"
        module="CONFIG"
        actions={
          <Space>
            <Button
              data-testid="pms-import"
              disabled={!projectId || scopeLoading}
              onClick={openImportModal}
            >
              导入
            </Button>
            <Button
              type="primary"
              data-testid="pms-create"
              disabled={!projectId || scopeLoading}
              onClick={() => {
                setCreating(true);
                setEditing(null);
                form.resetFields();
              }}
            >
              新建
            </Button>
          </Space>
        }
      />

      {error ? (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 16 }}
          data-testid="pms-error"
          message="PMS 列表加载失败"
          description={error}
        />
      ) : null}

      <Table<PmsItem>
        rowKey="item_id"
        columns={columns}
        dataSource={items}
        loading={loading}
        pagination={false}
        size="small"
        scroll={{ x: 'max-content' }}
        locale={{ emptyText: '本项目还没有 PMS 条目' }}
      />

      <Modal
        open={creating || editing !== null}
        title={editing ? '编辑 PMS 条目' : '新建 PMS 条目'}
        onCancel={() => {
          setCreating(false);
          setEditing(null);
        }}
        onOk={() => void handleSave()}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" preserve={false}>
          <Form.Item
            name="pms_no"
            label="PMS 编号"
            rules={[{ required: true, message: 'PMS 编号必填' }]}
          >
            <Input data-testid="pms-form-no" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input data-testid="pms-form-desc" />
          </Form.Item>
          <Form.Item name="pms_class" label="pms_class">
            <Input data-testid="pms-form-class" />
          </Form.Item>
          <Form.Item name="hazard_level" label="危险等级">
            <Select options={HAZARD_OPTIONS} data-testid="pms-form-hazard" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        open={importOpen}
        title="导入管道等级（Word 模板）"
        onCancel={closeImportModal}
        onOk={() => void handleImportConfirm()}
        okText={importResult ? '完成' : '开始导入'}
        confirmLoading={importing}
        destroyOnHidden
        data-testid="pms-import-modal"
      >
        {importResult ? (
          <div data-testid="pms-import-result">
            <Alert
              type={importResult.skipped_count > 0 ? 'warning' : 'success'}
              showIcon
              message={`导入 ${importResult.imported_count} 条，跳过 ${importResult.skipped_count} 条`}
            />
            {(importResult.skipped ?? []).length > 0 ? (
              <ul data-testid="pms-import-skipped">
                {(importResult.skipped ?? []).map((s) => (
                  <li key={s.pms_no}>
                    {s.pms_no}：{s.reason}
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        ) : (
          <>
            <Upload
              accept=".doc,.docx"
              maxCount={1}
              fileList={importFiles}
              beforeUpload={(file) => {
                if (!isAcceptedFile(file)) {
                  msg.error('只支持 .doc / .docx 文件');
                  return Upload.LIST_IGNORE;
                }
                if (file.size > MAX_IMPORT_BYTES) {
                  msg.error('文件超过 10 MB 上限');
                  return Upload.LIST_IGNORE;
                }
                setImportFiles([file]);
                return false;
              }}
              onRemove={() => {
                setImportFiles([]);
                return true;
              }}
            >
              <Button>选择文件</Button>
            </Upload>
            <Alert
              type="info"
              showIcon
              style={{ marginTop: 12 }}
              message="支持管道材料等级分类表（.doc / .docx）"
              description="按 CLASS No. 逐等级导入等级头、P-T 组合与组件明细；同项目已存在的编号会跳过。"
            />
          </>
        )}
      </Modal>

      <PmsDetailDrawer
        open={detailOpen}
        detail={detail}
        loading={detailLoading}
        editable={detail?.sign_status === 'DRAFT'}
        saving={detailSaving}
        onClose={() => setDetailOpen(false)}
        onSave={(spec) => void handleSaveDetail(spec)}
      />

      {msgCtx}
    </div>
  );
}

export default PmsPage;
