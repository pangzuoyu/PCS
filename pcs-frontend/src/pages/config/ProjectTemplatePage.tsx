/**
 * ProjectTemplatePage —— 项目模板**治理页**（裁决实施批 F · TODO-314）。
 *
 * ## 这页解决什么
 *
 * `GET /project-templates` 是**向导**的「选模板」列表 ⇒ **只列 PUBLISHED**
 * （选到没人审核过的模板是事故）⇒ ⇒ ⇒ 治理侧**看不到** DRAFT / PENDING /
 * APPROVED / OBSOLETE ⇒ ⇒ ⇒ 本页的数据源是**另一个端点**
 * `GET /admin/project-templates`（**全 5 态** · SYSTEM_ADMIN）。
 *
 * ⚠️ **向导侧语义零变化** —— 两个端点并存，不是把既有端点改宽。
 *
 * ## 三条纪律
 *
 * 1. ⚠️ **按钮启用只按状态**（后端才是闸）—— 可点动作 = 后端转移表 ∩ 前端
 *    有端点的动作：`DRAFT→提交 / 作废 · PENDING→审批 · APPROVED→发布 / 作废 ·
 *    PUBLISHED→下架`。
 *    ⚠️ `DRAFT→作废` / `APPROVED→作废` **此前没暴露**（`TODO-321`）⇒ ⇒ ⇒
 *    现按**后端快照**给出（不再手抄表 ⇒ 抄不错）。
 * 2. ⚠️ **动作成功后用响应里的摘要就地更新该行**（不整表重取）—— 后端返回的
 *    就是权威状态（E1：单一真相源 = `config_assets.status`）。
 * 3. ⚠️ **失败按错误码分流**（不是一律「失败」）：
 *    409 ⇒ 状态可能已被别人改过 ⇒ **重新拉列表**；403 ⇒ 说人话（不是管理员）。
 */
import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { extractPcsError, isPermissionError } from '../../api/errors';
import {
  projectTemplatesApi,
  type ProjectTemplateSummary,
  type TemplateAction,
} from '../../api/projectTemplates';
import {
  CONFIG_STATUS_LABEL,
  CONFIG_STATUS_TAG_COLOR,
  configActionLabel,
  type ConfigAssetStatus,
} from '../../types/configAsset';
import {
  CONFIG_UI_ACTIONS,
  allowedActions,
} from '../../constants/configStateMachine';
import type { StrictColumns } from '../../types/strictColumns';

/** 模板状态的 5 态词表（= `config_assets.status` 那一份 · 裁决 E1）。 */
const STATUSES: readonly ConfigAssetStatus[] = [
  'DRAFT',
  'PENDING',
  'APPROVED',
  'PUBLISHED',
  'OBSOLETE',
];

/**
 * 每种状态**可点**的动作（= 后端转移表 ∩ 前端有端点的动作）。
 *
 * ⚠️ **单一真相源** = `src/constants/configStateMachine.ts`（**后端生成的快照**
 * ⇒ 后端 pytest 逐条比对）⇒ ⇒ ⇒ 本页**不再手抄**转移表
 * （裁决实施批 G · TODO-321 / TODO-326）。
 *
 * ⚠️ `DRAFT` 与 `APPROVED` **各有���个**可点动作（`obsolete` 也算数）——
 * 后端 `ConfigStateMachine.TRANSITIONS` 明确允许「草稿/已批准直接出局」。
 */
const ACTIONS: readonly TemplateAction[] = CONFIG_UI_ACTIONS;

/**
 * 是不是 **antd 的表单校验错误**（`validateFields()` 的 reject 值）。
 *
 * ⚠️ antd 的校验错误**带 `errorFields`** ⇒ ⇒ ⇒ 字段上**已经标红**了
 * ⇒ ⇒ ⇒ 不必再弹一条「操作失败」⇒ ⇒ ⇒ 只吞掉。
 * ⚠️ **业务错误不带 `errorFields`** ⇒ ⇒ ⇒ 它们照旧走 `extractPcsError`。
 */
function isFormValidationError(err: unknown): boolean {
  return typeof err === 'object' && err !== null && 'errorFields' in err;
}

/** 后端状态串 → 词表里的状态（**未知状态返回 `null`**，不猜）。 */
function statusOf(status: string): ConfigAssetStatus | null {
  return (STATUSES as readonly string[]).includes(status)
    ? (status as ConfigAssetStatus)
    : null;
}

interface CreateFormValue {
  name: string;
  industry?: string;
  version: string;
  unit_system?: string;
}

const EMPTY_FORM: CreateFormValue = {
  name: '',
  industry: '',
  version: '1.0.0',
  unit_system: 'SI',
};

export function ProjectTemplatePage(): JSX.Element {
  const [items, setItems] = useState<ProjectTemplateSummary[]>([]);
  const [loading, setLoading] = useState(false);
  /** 动作错误（与列表错误分开 ⇒ 重拉列表不会把动作文案冲掉）。 */
  const [error, setError] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm<CreateFormValue>();

  const reload = useCallback(async (): Promise<void> => {
    setLoading(true);
    setLoadError(null);
    try {
      setItems(await projectTemplatesApi.listAll());
    } catch (err) {
      const env = extractPcsError(err);
      setLoadError(env?.message ?? '模板列表加载失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function runAction(row: ProjectTemplateSummary, action: TemplateAction): Promise<void> {
    setError(null);
    setBusyId(row.template_id);
    try {
      const updated = await projectTemplatesApi.transition(row.template_id, action);
      // ⚠️ **就地更新该行**（不整表重取）—— 后端返回的摘要就是权威状态。
      setItems((prev) =>
        prev.map((r) => (r.template_id === updated.template_id ? updated : r)),
      );
    } catch (err) {
      const env = extractPcsError(err);
      if (isPermissionError(err)) {
        setError('该操作需要 SYSTEM_ADMIN');
        return;
      }
      const code = env?.code;
      if (code === 'TEMPLATE_BAD_TRANSITION' || code === 'TEMPLATE_NO_ASSET') {
        setError('当前状态不允许该操作');
        // ⚠️ **重新拉列表** —— 状态可能已被别人改过 ⇒ 页面上的状态必须是真的。
        await reload();
        return;
      }
      if (code === 'TEMPLATE_NOT_FOUND') {
        setError('模板不存在');
        await reload();
        return;
      }
      setError(env?.message ?? '操作失败');
    } finally {
      setBusyId(null);
    }
  }

  async function save(): Promise<void> {
    setSaving(true);
    setError(null);
    try {
      // ⚠️ `validateFields()` 校验失败会 **reject** ⇒ ⇒ ⇒ **必须**待在 try 里
      // ⇒ ⇒ ⇒ 否则 reject 逃出 `save()`（`onOk={() => void save()}` 不接）
      // ⇒ ⇒ ⇒ 浏览器控制台出现 `Uncaught (in promise)` ⇒ ⇒ ⇒ 批末闸门
      // ⇒ ⇒ ⇒ 「控制台无 error」直接红（2026-12-16 评审 LOW 发现）。
      const values = await form.validateFields();
      await projectTemplatesApi.create({
        name: values.name,
        industry: values.industry ? values.industry : null,
        version: values.version,
        unit_system: values.unit_system ? values.unit_system : null,
        // ⚠️ `default_config` 在契约里**必填** ⇒ 始终显式传（7 段全 None ⇒ 合法）。
        default_config: {},
      });
      setOpen(false);
      form.resetFields();
      await reload();
    } catch (err) {
      // ⚠️ antd 的**表单校验**错误**已经在字段上标红**了 ⇒ ⇒ ⇒ 这里只吞掉
      // ⇒ ⇒ ⇒ （`errorFields` 是 antd 校验错误的形状 ⇒ 不是业务失败）
      if (isFormValidationError(err)) return;
      const env = extractPcsError(err);
      // ⚠️ 校验失败（422）时**不关弹窗** ⇒ 用户能改完再提交。
      setError(env?.message ?? '创建失败');
    } finally {
      setSaving(false);
    }
  }

  const columns: StrictColumns<ProjectTemplateSummary> = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (_: unknown, row: ProjectTemplateSummary) => (
        <Typography.Text data-testid="template-name">{row.name}</Typography.Text>
      ),
    },
    {
      title: '行业',
      dataIndex: 'industry',
      key: 'industry',
      width: 120,
      render: (v: string | null) => v ?? '—',
    },
    {
      title: '版本',
      dataIndex: 'version',
      key: 'version',
      width: 100,
      render: (v: string) => (
        <Tag style={{ fontFamily: 'var(--font-mono, monospace)' }}>{v}</Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (s: string) => {
        const known = statusOf(s);
        return (
          <Tag
            color={known ? CONFIG_STATUS_TAG_COLOR[known] : 'default'}
            data-testid="template-status"
            data-status={s}
          >
            {known ? CONFIG_STATUS_LABEL[known] : s}
          </Tag>
        );
      },
    },
    {
      title: '清单条目数',
      dataIndex: 'checklist_item_count',
      key: 'checklist_item_count',
      width: 110,
    },
    {
      title: '操作',
      key: 'actions',
      width: 260,
      render: (_: unknown, row: ProjectTemplateSummary) => {
        const known = statusOf(row.status);
        const allowed = known ? allowedActions(known) : [];
        return (
          <Space>
            {ACTIONS.map((action) => (
              <Button
                key={action}
                type="link"
                size="small"
                data-testid={`template-action-${action}`}
                disabled={!allowed.includes(action) || busyId === row.template_id}
                onClick={() => void runAction(row, action)}
              >
                {configActionLabel(action, row.status)}
              </Button>
            ))}
          </Space>
        );
      },
    },
  ];

  return (
    <div data-testid="project-template-page">
      <PageHeader
        title="项目模板"
        actions={
          <Space>
            <Button onClick={() => void reload()}>刷新</Button>
            <Button
              type="primary"
              data-testid="template-create-btn"
              onClick={() => {
                form.setFieldsValue(EMPTY_FORM);
                setOpen(true);
              }}
            >
              新建模板
            </Button>
          </Space>
        }
      />
      {loadError && (
        <Alert
          type="error"
          showIcon
          message={loadError}
          data-testid="template-load-error"
          style={{ marginBottom: 16 }}
        />
      )}
      {error && (
        <Alert
          type="error"
          showIcon
          message={error}
          data-testid="template-error"
          style={{ marginBottom: 16 }}
        />
      )}
      <Table<ProjectTemplateSummary>
        rowKey="template_id"
        columns={columns}
        dataSource={items}
        loading={loading}
        pagination={false}
        scroll={{ x: 'max-content' }}
        onRow={(record) => ({
          // ⚠️ `data-*` 属性必须**搭一个真属性**（antd 的 `onRow` 返回类型是
          // 「弱类型」⇒ 只有 `data-*` 时 TS 报「无共同属性」）⇒ 这里带 `className`。
          className: 'project-template-row',
          'data-testid': 'template-row',
          'data-template-id': record.template_id,
          'data-status': record.status,
        })}
      />

      <Modal
        title="新建项目模板"
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => void save()}
        confirmLoading={saving}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" initialValues={EMPTY_FORM}>
          <Form.Item
            name="name"
            label="模板名称"
            rules={[{ required: true, message: '请填模板名称' }]}
          >
            <Input placeholder="例：乙烯项目模板" />
          </Form.Item>
          <Form.Item name="industry" label="行业">
            <Input placeholder="例：CHEMICAL" />
          </Form.Item>
          <Form.Item name="version" label="版本">
            <Input placeholder="例：1.0.0" />
          </Form.Item>
          <Form.Item name="unit_system" label="默认单位制">
            <Select
              options={[
                { value: 'SI', label: 'SI' },
                { value: 'US', label: 'US' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

export default ProjectTemplatePage;
