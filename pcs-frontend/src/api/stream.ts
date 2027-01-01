/**
 * SIM 物流 API 客户端（P9B-3 · T6/T7/T8 扩展）。
 *
 * ⚠️ **只有一个列表方法**（TODO-109 · 2026-12-13）：
 * `list`（**契约派生** `StreamResponse` + 四项筛选）⇒ ⇒ ⇒ 物流列表页（T6）
 * 与 Vessel / SepEquip / Heat / Cv 四个计算页**共用**。
 *
 * ⚠️ **此前还有一个 `listByProject`**（**手写轻量子集** `StreamListItem` · 5 字段）
 * ⇒ ⇒ ⇒ 它的 `tag_number` **不在契约里**（物流是**流量**不是设备，
 * 位号是 `TaggedRecordMixin` 给**计算记录**的 NOT NULL 唯一字段）
 * ⇒ ⇒ ⇒ 四个计算页的 Select 标签**恒为 `undefined`**
 * ⇒ ⇒ ⇒ 而 mock 的 seed 也不带它 ⇒ ⇒ ⇒ **假绿**（组件测试注入的 fixture 有）。
 * ⇒ ⇒ ⇒ **已删** ⇒ ⇒ ⇒ 标签改用 **`stream_name`**（契约里它叫「**管段物流号**」）。
 *
 * ⚠️ 类型**契约派生** —— 手写副本缺几十个必填字段 ⇒ 后端加字段前端静默丢。
 */
import { api } from './client';
import type { components } from '../types/api';
import type { Stream } from '../types/stream';

export type { Stream };

/** 批量提交校对的响应（**契约派生** · P9B-3b）。 */
export type StreamBatchSubmitResponse = components['schemas']['StreamBatchSubmitResponse'];
/** 批量里成功的一条（契约派生）。 */
export type StreamBatchSucceeded = components['schemas']['BatchSucceededItem'];
/** 批量里失败的一条（契约派生）。 */
export type StreamBatchFailed = components['schemas']['BatchFailedItem'];

/** 契约的 `StreamSource`（4 值 · 录入通道）。 */
export type StreamSource = components['schemas']['StreamSource'];
/** 契约的 `StreamCaseType`（4 值 · 设计工况）。 */
export type StreamCaseType = components['schemas']['StreamCaseType'];
/** 契约的 `StreamSignStatus`（9 态）。 */
export type StreamSignStatus = components['schemas']['StreamSignStatus'];

/**
 * 校核记录（**契约派生** · TODO-112）。
 *
 * ⚠️ **过滤在后端**（`GET /streams/{id}/review-log` 只返回
 * SUBMIT_FOR_CHECK / PASS_CHECK / REJECT_CHECK 三条）⇒ 前端**不得**再过滤
 * 一遍（两处过滤 = 两个口径 = 迟早漂移）。
 */
export type ReviewLogItem = components['schemas']['ReviewLogItem'];

/**
 * 列表筛选（SPEC §7.7.1：工况 / 相态 / 状态 / 来源，**后端按 AND 组合**）。
 *
 * ⚠️ 四个字段名与后端 Query 参数**逐字一致**（`case_type` / `phase` /
 * `sign_status` / `source`）—— 改名会让筛选「看着生效其实没筛」。
 */
export interface StreamListFilters {
  case_type?: StreamCaseType;
  phase?: components['schemas']['StreamPhase'];
  sign_status?: StreamSignStatus;
  source?: StreamSource;
}

/** 契约的 `ValidateStreamResponse`（校验三色）。 */
export type ValidateStreamResponse = components['schemas']['ValidateStreamResponse'];

/**
 * 写入载荷 —— **契约派生**（字段名取自 `StreamBase` · TODO-110 已闭）。
 *
 * ⚠️ 契约里 `CreateStreamRequest.payload` 现在**已具名**（`$ref StreamBase`）
 * ⇒ ⇒ ⇒ 这里引用**请求**侧的那个 schema（不是响应侧的 `StreamResponse`）
 * ⇒ ⇒ ⇒ 后端改字段名前端**不会静默失配**。
 */
export type StreamCreatePayload = Pick<
  components['schemas']['StreamBase'],
  | 'stream_name'
  | 'description'
  | 'case_type'
  | 'data_mode'
  | 'phase'
  | 'temp'
  | 'press'
  | 'mass_flow'
  | 'molar_flow'
  | 'composition_json'
  | 'pseudo_components_json'
>;

/**
 * 状态点载荷 —— **契约派生**（TODO-110 已闭）。
 *
 * ⚠️ 契约里 state-points 的 body 现在**已具名**（`$ref StreamStatePointBase`）
 * ⇒ ⇒ ⇒ 这里引用契约而不是手写副本 ⇒ ⇒ ⇒ 后端改字段名前端**不会静默失配**。
 */
export type StatePointPayload = components['schemas']['StreamStatePointBase'];

/**
 * 物性（`GET /streams/{id}/properties`）—— **契约派生**（TODO-111）。
 *
 * ⚠️ 后端响应模型**早已具名**（`StreamPropertiesResponse`：4 个物性袋 +
 * `stream_id`）⇒ ⇒ ⇒ 这里引用契约而不是手写副本
 * ⇒ ⇒ ⇒ 后端加字段前端**不会静默失配**。
 */
export type StreamProperties = components['schemas']['StreamPropertiesResponse'];

/**
 * 状态点（`GET /streams/{id}/state-points`）—— **契约派生**（TODO-111）。
 *
 * ⚠️ 后端响应模型**早已具名**（`StreamStatePointResponse`）⇒ ⇒ ⇒ 引用契约。
 * ⚠️ 渲染层仍按**防御性**读（`?? '—'`）—— 契约说必填 ≠ 每一行都有值
 * （端点 `response_model_exclude_unset=True` ⇒ 缺字段的行不会被补齐）。
 */
export type StreamStatePoint = components['schemas']['StreamStatePointResponse'];

/**
 * 血缘节点（`GET /lineage/{record_type}/{record_id}/graph` 的一项）——
 * **契约派生**（P9B-4 T0-D · TODO-111 的一半）。
 *
 * ⚠️ 此前是**手写**副本 ⇒ 后端改字段前端**静默失配** ⇒ 换成契约派生。
 */
export type LineageNode = components['schemas']['LineageNode'];

/**
 * 血缘图的根节点 —— **契约派生**。
 *
 * ⚠️ **`record_type='streams'` 入口下 root 是**合成**的**（`data_lineage` 表里
 * 没有这一行）⇒ 它的 `source` = **物流来源**（录入通道：`MANUAL` /
 * `SIM_IMPORT` / `EXCEL` / `LAB`）；而**节点**的 `source` = **计算来源**
 * （`CALC` 等）⇒ **两套词表** ⇒ 前端**不得混用**（见血缘 Tab 的 tooltip）。
 */
export type LineageRoot = components['schemas']['LineageRoot'];

/** 血缘图 —— **契约派生**（`{root, upstream, downstream}` 三键）。 */
export type LineageGraph = components['schemas']['LineageGraphResponse'];

export const streamApi = {
  /**
   * 物流列表（**契约派生** + 四项筛选）。
   *
   * ⚠️ **唯一**的列表方法（TODO-109）⇒ ⇒ ⇒ 物流列表页与四个计算页
   * （Vessel / SepEquip / Heat / Cv）**共用**它 ⇒ ⇒ ⇒ 返回形状 = 契约的
   * `StreamResponse` ⇒ ⇒ ⇒ **标签用 `stream_name`**（契约叫它「管段物流号」）。
   */
  list: (projectId: string, filters: StreamListFilters = {}): Promise<Stream[]> =>
    api
      .get<Stream[]>(`/projects/${projectId}/streams`, { params: filters })
      .then((r) => r.data),

  /**
   * 单条**提交校对**（DRAFT → IN_APPROVAL）。
   *
   * ⚠️ 与工具栏那条「批量提交校对」（⏳ P9B-3b）**不是同一件事**。
   * ⚠️ 组成合计不在 100±0.5% ⇒ 后端 422 `SIM_STREAM_COMPOSITION_OUT_OF_RANGE`
   * ⇒ **状态不变**（前端据此提示，不改徽章）。
   */
  submitForReview: (streamId: string): Promise<unknown> =>
    api.post(`/streams/${streamId}/submit`).then((r) => r.data),

  /**
   * 批量**提交校对**（`POST /streams/batch-submit` · 207 Multi-Status）。
   *
   * ⚠️ **207 是 2xx ⇒ axios 不抛异常** ⇒ 部分失败**不会**进 catch ⇒
   * 调用方**必须自己看** `failed` 数组（`failed.length > 0` ⇒ 有条没成）。
   * ⚠️ 与行操作那条「校对」（`submitForReview`，单条）**不是同一件事**。
   *
   * ⚠️⚠️ **404 也要当结果收下**（人裁 2026-12-14 §5 · 口径归一）：
   * 后端在「批次里有**不存在 / 跨项目**的条目」时把**整体状态码**改成
   * **404**（与单对象端点同一条规则）⇒ ⇒ ⇒ **响应体仍是批次结果**
   * （`succeeded` / `failed` 两张清单）⇒ ⇒ ⇒ 若按 axios 默认（只收 2xx）
   * ⇒ ⇒ ⇒ **抛异常** ⇒ ⇒ ⇒ 失败清单**整份丢失** ⇒ ⇒ ⇒ 用户看不到
   * 「哪几条没成」⇒ ⇒ ⇒ 重试入口（P9B-4 的 hook）也就没了。
   */
  batchSubmitForReview: (
    streamIds: string[],
    dryRun = false,
  ): Promise<StreamBatchSubmitResponse> =>
    api
      .post<StreamBatchSubmitResponse>(
        '/streams/batch-submit',
        {
          stream_ids: streamIds,
          dry_run: dryRun,
        },
        {
          validateStatus: (s) => s === 207 || s === 404,
        },
      )
      .then((r) => {
        const data = r.data as StreamBatchSubmitResponse;
        // ⚠️ 404 **也可能**是错误信封（不是批次结果）⇒ ⇒ ⇒ 形状不对就抛
        //    （否则调用方会在 `res.failed.map` 上炸出看不懂的 TypeError）。
        if (!Array.isArray(data?.succeeded) || !Array.isArray(data?.failed)) {
          // ⚠️⚠️ **带上信封**（TODO-298 · M-2）：此前抛**裸 Error** ⇒ 页面
          //    渲染成「HTTP_500：批量提交校对失败」⇒ ⇒ ⇒ **后端真码 / 真文案
          //    被丢掉**（用户看到的是前端自造的假码）⇒ ⇒ ⇒ 这里把
          //    `response.data` 挂上 ⇒ 页面照常 `describePcsError` ⇒ 显示原文。
          const raw = (data ?? {}) as unknown as Record<string, unknown>;
          const code = typeof raw.code === 'string' ? raw.code : `HTTP_${r.status}`;
          const message =
            typeof raw.message === 'string'
              ? raw.message
              : '批量提交校对失败：响应不是批次结果';
          const err = new Error(message) as Error & {
            response: { status: number; data: { code: string; message: string } };
          };
          err.response = { status: r.status, data: { code, message } };
          throw err;
        }
        return data;
      }),
  /** 批准待校审物流（IN_APPROVAL → CHECKED）。 */
  approve: (streamId: string): Promise<unknown> =>
    api.post(`/streams/${streamId}/approve`).then((r) => r.data),

  /** 拒绝待校审物流（IN_APPROVAL → CHECK_REJECTED；reason 必填）。 */
  reject: (streamId: string, reason: string): Promise<unknown> =>
    api.post(`/streams/${streamId}/reject`, { reason }).then((r) => r.data),

  /** 发起变更（CHECKED → CHANGE_PENDING，ADR-0002）。 */
  initiateChange: (streamId: string, reason?: string): Promise<unknown> =>
    api
      .post(`/streams/${streamId}/initiate-change`, { reason: reason ?? null })
      .then((r) => r.data),

  /** 删除物流（仅 DRAFT ⇒ 硬删除；204 No Content）。 */
  delete: (streamId: string): Promise<void> =>
    api.delete(`/streams/${streamId}`).then(() => undefined),

  /** 提交作废校审（非 DRAFT ⇒ IN_APPROVAL，校审通过后才 OBSOLETE；reason 必填）。 */
  obsolete: (streamId: string, reason: string): Promise<unknown> =>
    api.post(`/streams/${streamId}/obsolete`, { reason }).then((r) => r.data),

  /**
   * 校验（POST /projects/{id}/streams/validate）—— **写入前**的门禁。
   *
   * ⚠️ 返回的 `blocks` / `warnings` / `infos` 是**裸 object 数组**（契约无结构）
   * ⇒ 前端**防御性**读 `code` / `message`。
   */
  validate: (
    projectId: string,
    payload: StreamCreatePayload,
  ): Promise<ValidateStreamResponse> =>
    api
      .post<ValidateStreamResponse>(`/projects/${projectId}/streams/validate`, { payload })
      .then((r) => r.data),

  /** 写入 DRAFT（POST /projects/{id}/streams）。 */
  create: (projectId: string, payload: StreamCreatePayload): Promise<Stream> =>
    api.post<Stream>(`/projects/${projectId}/streams`, { payload }).then((r) => r.data),

  /** 状态点（POST /streams/{id}/state-points）。 */
  createStatePoint: (streamId: string, payload: StatePointPayload): Promise<unknown> =>
    api.post(`/streams/${streamId}/state-points`, payload).then((r) => r.data),

  /** 物性（GET /streams/{id}/properties）。 */
  properties: (streamId: string): Promise<StreamProperties> =>
    api.get<StreamProperties>(`/streams/${streamId}/properties`).then((r) => r.data),

  /** 状态点（GET /streams/{id}/state-points）。 */
  statePoints: (streamId: string): Promise<StreamStatePoint[]> =>
    api.get<StreamStatePoint[]>(`/streams/${streamId}/state-points`).then((r) => r.data),

  /** 血缘图（GET /lineage/{record_type}/{record_id}/graph）。 */
  lineageGraph: (recordType: string, recordId: string): Promise<LineageGraph> =>
    api.get<LineageGraph>(`/lineage/${recordType}/${recordId}/graph`).then((r) => r.data),

  /**
   * 校核记录（**只读** · 契约派生 · TODO-112）。
   *
   * ⚠️ **后端已过滤**（只返回 SUBMIT_FOR_CHECK / PASS_CHECK / REJECT_CHECK
   * 三条）⇒ 前端**不得**再过滤一遍。
   * ⚠️ 跨项目 ⇒ 404（与「不存在」同形）⇒ 调用方按普通错误处理。
   */
  fetchReviewLog: (streamId: string): Promise<ReviewLogItem[]> =>
    api.get<ReviewLogItem[]>(`/streams/${streamId}/review-log`).then((r) => r.data),

  /**
   * 物性估算（POST /streams/{id}/properties/estimate）。
   *
   * ⚠️ **失败不阻塞**提交校对（用户裁决 2：估算���增强，不是门禁）⇒ 调用方
   * 自行决定「提示后继续」。
   */
  estimateProperties: (streamId: string, casList: string[]): Promise<unknown> =>
    api
      .post(`/streams/${streamId}/properties/estimate`, { cas_list: casList })
      .then((r) => r.data),
};
