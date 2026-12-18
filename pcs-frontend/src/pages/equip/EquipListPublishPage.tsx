/**
 * EquipListPublishPage —— 设备表发布向导（ADR-0025 · 批 3 · `TODO-312`）。
 *
 * ## 它是什么
 *
 * 后端 `POST /api/v1/equipment-list/publish` 是 ADR-0025 的闸：
 * 「设备一览表发布时**必须等待 CIA 扫描完成** **或** **显式声明接受窗口期**」
 * ⇒ ⇒ ⇒ 本页把那两条路做成**一个向导**：
 *
 * - **默认（不声明）**：后端在窗口开着时 **409**
 *   （`EQUIP_LIST_PUBLISH_WINDOW_OPEN`）⇒ ⇒ ⇒ 本页把 409 的 `detail`
 *   （**窗口快照**）渲染出来 ⇒ ⇒ ⇒ 用户看得见「哪几台还没跟上」；
 * - **勾选「声明接受窗口期」**：带上 `accept_window`（≤300 秒 + 理由）
 *   ⇒ ⇒ ⇒ 放行（进入**交付物签署链**）。
 *
 * ⚠️ **硬阻断声明也救不了**（后端闸的顺序：内容闸在窗口闸**之前**）：
 * 待重算 / 未签审 / 来源未知 ⇒ 一律 409 ⇒ ⇒ ⇒ 声明窗口**过不去**。
 *
 * ## 预览是**咨询性**的（**不是**真相源）
 *
 * 预览由**客户端**聚合当前项目的设备行 ⇒ 「同步中 / 待重算 / 未签审」三类
 * 与后端 `publish.py` **逐字一致** ⇒ ⇒ ⇒ 但「**来源未知**」客户端**算不出来**
 * （前端没有后端那 8 个来源模块的真值 ⇒ 前端的来源清单只有 6 项）
 * ⇒ ⇒ ⇒ **服务端 409 的 `detail` 才是真相**（详见本批 NOTE）。
 *
 * ## 权限（B3-1）
 *
 * 后端闸 =「全局角色 **或** 项目内角色」⇒ ⇒ ⇒ 前端**逐字镜像**
 * （`src/constants/equipPublish.ts`）⇒ ⚠️ **不能**用 `RequireRole`
 * （它只认全局角色 ⇒ 纯项目内 `PROJECT_LEAD` 会被误判成无权）。
 */
import { useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Form,
  Input,
  InputNumber,
  Result,
  Space,
  Spin,
  Switch,
  Typography,
} from 'antd';

import { equipListApi } from '../../api/equipList';
import type {
  EquipmentListPublishRequest,
  EquipmentListPublishResponse,
  EquipListItem,
  PublishWindowSnapshot,
} from '../../api/equipList';
import { errorText, extractPcsError } from '../../api/errors';
import { canPublish } from '../../constants/equipPublish';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useAuth } from '../../store/auth';
import type { RecordSignStatus } from '../../types/records';

/** 窗口上限（后端 `app/services/equip_list/publish.py::MAX_WINDOW_SECONDS`）。 */
const MAX_WINDOW_SECONDS = 300;

/** 预览一次最多取的行数（后端 `GET /equipment-list` 的 `limit` 上限 500）。 */
const PREVIEW_LIMIT = 500;

/**
 * 「同步中」的来源状态 —— 与后端
 * `publish_readiness.py::SYNCING_SOURCE_STATES` **逐字一致**。
 */
const SYNCING_SOURCE_STATES: readonly RecordSignStatus[] = [
  'STALE',
  'CHANGE_PENDING',
  'CHANGED',
];

/** 表单值（两个字段**只在勾了「声明」时**才存在）。 */
interface PublishFormValues {
  window_seconds?: number;
  reason?: string;
}

/** 客户端预览的聚合结果。 */
interface PreviewSummary {
  total: number;
  syncing: number;
  needRecalc: number;
  notChecked: number;
}

/**
 * 客户端聚合 —— 口径**逐字照后端**（`publish.py` / `publish_readiness.py`）。
 *
 * ⚠️ 「未签审」这一类**不**排除「待重算」（后端 `non_checked_predicate()` 就是
 * `sign_status != CHECKED`）⇒ ⇒ ⇒ 一行可以同时落进两类 ⇒ ⇒ ⇒ 这里也**不**排除
 * ⇒ ⇒ ⇒ 两边的计数**逐字对得上**。
 */
function summarize(rows: EquipListItem[]): PreviewSummary {
  let syncing = 0;
  let needRecalc = 0;
  let notChecked = 0;
  for (const row of rows) {
    const isNeedRecalc = row.actual_data_status === 'NEED_RECALC';
    const isChecked = row.sign_status === 'CHECKED';
    const source = row.source_sign_status;
    // ⚠️ 后端 `_syncing_stmt` = `sign_status == CHECKED` ∧ `actual_data_status != NEED_RECALC`
    //    ∧ **来源**已变（`source_sign_status`）⇒ ⇒ ⇒ 三个条件缺一不可。
    if (
      !isNeedRecalc &&
      isChecked &&
      source != null &&
      SYNCING_SOURCE_STATES.includes(source)
    ) {
      syncing += 1;
    }
    if (isNeedRecalc) needRecalc += 1;
    if (!isChecked) notChecked += 1;
  }
  return { total: rows.length, syncing, needRecalc, notChecked };
}

/** 从 409 的 `detail` 里取窗口快照（形状不对 ⇒ `null`，不编）。 */
function asWindowSnapshot(detail: unknown): PublishWindowSnapshot | null {
  if (typeof detail !== 'object' || detail === null) return null;
  const d = detail as Partial<PublishWindowSnapshot>;
  if (typeof d.syncing_count !== 'number' || typeof d.need_recalc_count !== 'number') return null;
  return d as PublishWindowSnapshot;
}

/** 窗口快照的 4 类（**分类与字段名都逐字照后端**）。 */
function windowCategories(w: PublishWindowSnapshot): {
  key: string;
  label: string;
  count: number;
  ids: string[];
}[] {
  return [
    { key: 'syncing', label: '同步中', count: w.syncing_count, ids: w.syncing_equipment_ids ?? [] },
    { key: 'need-recalc', label: '待重算', count: w.need_recalc_count, ids: w.need_recalc_equipment_ids ?? [] },
    { key: 'not-checked', label: '未签审（非 CHECKED）', count: w.not_checked_count, ids: w.not_checked_equipment_ids ?? [] },
    { key: 'unknown-source', label: '来源未知', count: w.unknown_source_count, ids: w.unknown_source_equipment_ids ?? [] },
  ];
}

export function EquipListPublishPage(): JSX.Element {
  const role = useAuth((s) => s.role);
  const { projectId, projects, loading: scopeLoading, error: scopeError } = useProjectScope();
  // ⚠️ **项目内角色**从作用域清单里取当前项目那一条（`role_in_project`）
  // ⇒ ⇒ ⇒ 没有授权行时是 `null`（不是空串、不是别的项目的角色）。
  const roleInProject = useMemo(
    () => projects.find((p) => p.projectId === projectId)?.roleInProject ?? null,
    [projects, projectId],
  );
  const allowed = canPublish(role, roleInProject);

  const [form] = Form.useForm<PublishFormValues>();
  const [declare, setDeclare] = useState(false);
  const [rows, setRows] = useState<EquipListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState<EquipmentListPublishResponse | null>(null);
  const [failure, setFailure] = useState<{
    message: string;
    window: PublishWindowSnapshot | null;
  } | null>(null);

  // ⚠️ **无权 ⇒ 一个请求都不发**（预览也不发）⇒ ⇒ ⇒ 页面直接给 403。
  useEffect(() => {
    if (!allowed || !projectId) return;
    let cancelled = false;
    setPreviewLoading(true);
    equipListApi
      .list({ project_id: projectId, limit: PREVIEW_LIMIT })
      .then((res) => {
        if (cancelled) return;
        setRows(res.items ?? []);
        setTotal(res.total ?? 0);
        setPreviewError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setRows([]);
        setPreviewError(errorText(err, '设备台账预览加载失败'));
      })
      .finally(() => {
        if (!cancelled) setPreviewLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [allowed, projectId]);

  const preview = useMemo(() => summarize(rows), [rows]);

  function onToggleDeclare(next: boolean): void {
    setDeclare(next);
    // ⚠️ 关掉声明 ⇒ 把旧值**清掉**（否则会带着上一轮的窗口秒数/理由走）。
    if (!next) form.resetFields(['window_seconds', 'reason']);
  }

  async function onFinish(values: PublishFormValues): Promise<void> {
    if (!projectId) return;
    setSubmitting(true);
    setSuccess(null);
    setFailure(null);
    const body: EquipmentListPublishRequest = { project_id: projectId };
    // ⚠️ **字段名逐字**：`window_seconds` / `reason`（不是 camelCase）
    // ⇒ ⇒ ⇒ 写成 camelCase ⇒ FastAPI **静默忽略** ⇒ 后端拿不到声明 ⇒ 409。
    if (declare) {
      body.accept_window = {
        window_seconds: Number(values.window_seconds),
        reason: (values.reason ?? '').trim(),
      };
    }
    try {
      const res = await equipListApi.publish(body);
      setSuccess(res);
    } catch (err: unknown) {
      // ⚠️ **文案取后端 message 原文**（前端不拼接、不自造）。
      setFailure({
        message: errorText(err, '设备表发布失败'),
        window: asWindowSnapshot(extractPcsError(err)?.detail),
      });
    } finally {
      setSubmitting(false);
    }
  }

  if (scopeError) {
    return (
      <Alert
        type="warning"
        showIcon
        message="没有可用的项目作用域"
        description={scopeError}
        data-testid="equip-list-publish-scope-error"
      />
    );
  }

  // ⚠️ **作用域还在解析** ⇒ 显示加载态（不是「无权」）⇒ ⇒ 否则会先闪一个 403。
  if (scopeLoading || !projectId) {
    return <Spin data-testid="equip-list-publish-scope-loading" />;
  }

  if (!allowed) {
    return (
      <div data-testid="equip-list-publish-forbidden">
        <Result
          status="403"
          title="无权发布设备表"
          subTitle="发布需要全局角色（DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN）或项目内角色（DESIGNER / PROJECT_LEAD）之一。"
        />
      </div>
    );
  }

  const truncated = total > rows.length;

  return (
    <div data-testid="equip-list-publish-page">
      <Typography.Title level={3} style={{ marginTop: 0 }}>
        设备表发布
      </Typography.Title>
      <Typography.Paragraph type="secondary">
        发布设备一览表时，要么等来源扫描完成，要么显式声明接受窗口期（≤ 300 秒）。
      </Typography.Paragraph>

      <Card title="发布前预览" size="small" style={{ marginBottom: 16 }}>
        {previewError ? (
          <Alert type="error" showIcon message={previewError} data-testid="equip-list-publish-preview-error" />
        ) : previewLoading ? (
          <Spin data-testid="equip-list-publish-preview-loading" />
        ) : (
          <>
            <Descriptions bordered size="small" column={2}>
              <Descriptions.Item label="设备总数">
                <span data-testid="equip-list-publish-preview-total">{preview.total}</span>
              </Descriptions.Item>
              <Descriptions.Item label="同步中">
                <span data-testid="equip-list-publish-preview-syncing">{preview.syncing}</span>
              </Descriptions.Item>
              <Descriptions.Item label="待重算">
                <span data-testid="equip-list-publish-preview-need-recalc">{preview.needRecalc}</span>
              </Descriptions.Item>
              <Descriptions.Item label="未签审">
                <span data-testid="equip-list-publish-preview-not-checked">{preview.notChecked}</span>
              </Descriptions.Item>
              <Descriptions.Item label="来源未知" span={2}>
                <span data-testid="equip-list-publish-preview-unknown-source">—（服务端判定）</span>
              </Descriptions.Item>
            </Descriptions>
            {truncated ? (
              <Typography.Paragraph type="warning" style={{ marginTop: 8, marginBottom: 0 }}>
                预览只覆盖前 {rows.length} / 共 {total} 行 ⇒ 上述计数是下界（最终以服务端判定为准）。
              </Typography.Paragraph>
            ) : null}
          </>
        )}
      </Card>

      <Card title="发布" size="small">
        <Form<PublishFormValues> form={form} layout="vertical" onFinish={onFinish}>
          <Form.Item label="声明接受窗口期">
            <Space>
              <Switch
                data-testid="equip-list-publish-declare-switch"
                checked={declare}
                onChange={onToggleDeclare}
              />
              <Typography.Text type="secondary">
                勾选后需填写窗口秒数与理由；不勾选则必须等来源扫描完成。
              </Typography.Text>
            </Space>
          </Form.Item>
          {declare ? (
            <>
              <Form.Item
                name="window_seconds"
                label="窗口秒数"
                rules={[{ required: true, message: '请填写窗口秒数' }]}
              >
                <InputNumber
                  data-testid="equip-list-publish-window-seconds"
                  min={1}
                  max={MAX_WINDOW_SECONDS}
                  precision={0}
                  style={{ width: 160 }}
                />
              </Form.Item>
              <Form.Item
                name="reason"
                label="声明理由"
                rules={[{ required: true, whitespace: true, message: '请写明「谁、为什么」' }]}
              >
                <Input.TextArea
                  data-testid="equip-list-publish-reason"
                  rows={3}
                  maxLength={500}
                  showCount
                />
              </Form.Item>
            </>
          ) : null}
          <Button
            type="primary"
            htmlType="submit"
            loading={submitting}
            data-testid="equip-list-publish-submit"
          >
            发起发布
          </Button>
        </Form>
      </Card>

      {success ? (
        <Card
          title="发布结果"
          size="small"
          style={{ marginTop: 16 }}
          data-testid="equip-list-publish-success"
        >
          <Descriptions bordered size="small" column={1}>
            <Descriptions.Item label="交付物编号">{success.doc_no}</Descriptions.Item>
            <Descriptions.Item label="版本">{success.rev}</Descriptions.Item>
            <Descriptions.Item label="签署状态">{success.sign_state}</Descriptions.Item>
          </Descriptions>
          <Typography.Paragraph type="secondary" style={{ marginTop: 8, marginBottom: 0 }}>
            已发起签署（sign_state=PENDING）⇒ 交付物尚未生成，产出在签署链最后一步。
          </Typography.Paragraph>
        </Card>
      ) : null}

      {failure ? (
        <div data-testid="equip-list-publish-failure" style={{ marginTop: 16 }}>
          <Alert
            type="error"
            showIcon
            message={failure.message}
            description={
              failure.window
                ? '窗口开着（来源已变、设备未跟上）⇒ 如需带窗口发布，请勾选「声明接受窗口期」并填写窗口秒数与理由。'
                : undefined
            }
          />
          {failure.window ? (
            <Descriptions
              bordered
              size="small"
              column={1}
              style={{ marginTop: 8 }}
              data-testid="equip-list-publish-window"
            >
              {windowCategories(failure.window).map((c) => (
                <Descriptions.Item key={c.key} label={c.label}>
                  <div data-testid={`equip-list-publish-window-${c.key}`}>
                    <Typography.Text strong>{c.count} 台</Typography.Text>
                    {c.ids.length > 0 ? (
                      <Typography.Text type="secondary" style={{ marginLeft: 8 }}>
                        {c.ids.join('、')}
                      </Typography.Text>
                    ) : null}
                  </div>
                </Descriptions.Item>
              ))}
            </Descriptions>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export default EquipListPublishPage;
