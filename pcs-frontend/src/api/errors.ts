/**
 * 统一错误信封的解析（P9B-1 · SPEC §6.21 P9A-LCK-006）。
 *
 * ## 为什么不放在 axios 响应拦截器里直接弹窗
 *
 * 规格要求 409 **按 `basis` 三值分流**：不同 basis 文案不同、**动作也不同**
 * （「放弃我的修改并刷新」vs 「联系管理员」）⇒ 分流必须发生在**组件状态**里，
 * 而不是拦截器里弹一个框。拦截器只保留它该管的事（401 清会话）。
 *
 * ## 为什么页面级的 `extractPcsError` 不够
 *
 * 既有 10+ 个页面各自抄了一份扁平版（只取 `code` / `message`）。
 * 而冲突对象在 **`detail.conflict`**（嵌套），扁平版**取不到 `basis`**
 * ⇒ 分流无从谈起。
 *
 * ⚠️ 本仓的信封是 `{code, message, detail, trace_id}`
 * （后端 `app/core/errors.py::ErrorResponse` 全局异常处理器产出）。
 */
import type { components } from '../types/api';

/** 409 冲突详情（生成类型，见后端 `ConflictDetail`）。 */
export type ConflictDetail = components['schemas']['ConflictDetail'];

/** 后端统一错误信封。 */
export interface PcsErrorEnvelope {
  code?: string;
  message?: string;
  detail?: unknown;
  trace_id?: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

/**
 * 取 axios 错误里的信封（`err.response.data`）。
 *
 * 返回 `null` 而不是抛：调用点常在错误分支里，不能让解析器再抛一次。
 */
export function extractPcsError(err: unknown): PcsErrorEnvelope | null {
  if (!isRecord(err)) return null;
  const response = err['response'];
  if (!isRecord(response)) return null;
  const data = response['data'];
  if (!isRecord(data)) return null;
  return data as PcsErrorEnvelope;
}

/** AI 端点角色不足（项目内需 DESIGNER / PROJECT_LEAD）—— 独立错误码（TODO-346）。 */
export const AI_PROJECT_ROLE_FORBIDDEN = 'AI_PROJECT_ROLE_FORBIDDEN';

/** 通用项目角色不足（矩阵绑定等）—— 与 AI 码分流，勿混用。 */
export const PROJECT_ROLE_FORBIDDEN = 'PROJECT_ROLE_FORBIDDEN';

/**
 * 是否是 AI 端点的**项目角色不足** 403（独立码 `AI_PROJECT_ROLE_FORBIDDEN`）。
 *
 * ⚠️ 通用 `PROJECT_ROLE_FORBIDDEN`（矩阵绑定等）**不算** —— 按码分流，
 * 不要按 HTTP 403 一刀切（TODO-346）。
 */
export function isAiProjectRoleForbidden(err: unknown): boolean {
  return extractPcsError(err)?.code === AI_PROJECT_ROLE_FORBIDDEN;
}

/**
 * 是否是**权限**错误（HTTP 403）。
 *
 * ⚠️ 后端有**两个**403 来源，**都要认**：
 * 1. `require_roles` 抛 `HTTPException(403)` ⇒ 全局 handler 渲染成
 *    `{code: 'HTTP_403'}`（`app/core/errors.py`）；
 * 2. `current_actor` 抛 `PcsError(status=403)` ⇒ `code` 是业务码
 *    （如 `INVALID_ROLE`）⇒ **光看 code 认不出**。
 * ⇒ 一律再查一次 **HTTP 状态码**。
 */
export function isPermissionError(err: unknown): boolean {
  const envelope = extractPcsError(err);
  if (envelope?.code === 'HTTP_403') return true;
  if (isRecord(err)) {
    const response = err['response'];
    if (isRecord(response) && response['status'] === 403) return true;
  }
  return false;
}

/**
 * 取后端错误原文（`{code, message}` 信封，code 存在才带前缀）—— 前端不自造文案。
 * ⚠️ 评审 #7：此前同一函数在 DeliverableSignDialog / DeliverableProgressPage
 * 各复制一份 ⇒ 统一到这里（与 describePcsError 的差别：无信封时返回**纯
 * fallback**，不编造 `HTTP_500：` 前缀）。
 *
 * ## 什么时候用哪个（评审 #2：此前这两个 helper 的文档是**错位**的）
 *
 * | helper | 403 的呈现 | 用在哪 |
 * |---|---|---|
 * | `errorText` | **原样**给后端原文（可能带 `HTTP_403：` 前缀） | 不需要按状态分流的地方 |
 * | `describePcsError` | **改写**成「无权查看：…」 | 需要把「无权」与「空」区分开的地方（RF-12） |
 *
 * ⚠️ 403 的「改写」规则**只**在 `describePcsError` 里实现 —— 本函数**不**
 * 做状态分流（它就是「原样拿后端原文」）。此前那段 403 规则被**错挂**在
 * 本函数头上（插进来的新函数把 docblock 与实现分开了）⇒ 下一个维护者会
 * 以为 `errorText` 会把 403 改写，而它**不会**。
 */
export function errorText(err: unknown, fallback: string): string {
  const envelope = extractPcsError(err);
  if (envelope?.message) {
    return envelope.code ? `${envelope.code}：${envelope.message}` : envelope.message;
  }
  return fallback;
}

/**
 * 错误提示文案（**统一**）—— 按 HTTP 状态**分流**。
 *
 * ⚠️ 403 ⇒ 「无权查看：…」而不是 `HTTP_403：需要角色 [...]` ——
 *    前者说清了**发生了什么**，后者只给了一个机器码；而且 403 与「查出来是空」
 *    **必须区分开**（空表会被读成「没有数据」⇒ RF-12）。
 *
 * ⚠️ **`permissionVerb`（TODO-127）**：默认「无权查看」对**读**操作是对的，
 *    对**写**操作是错的（用户看到「无权查看」但他刚才在提交 ⇒ 困惑）。
 *    ⇒ 写操作（如批量提交校对）传自己的动词，**默认行为不变**
 *    （其余几十个调用点**无感**）。
 */
export function describePcsError(
  err: unknown,
  fallback: string,
  permissionVerb = '无权查看',
): string {
  const envelope = extractPcsError(err);
  const code = envelope?.code ?? 'HTTP_500';
  const message = envelope?.message ?? fallback;
  if (isPermissionError(err)) return `${permissionVerb}：${message}`;
  return `${code}：${message}`;
}

/**
 * 取 409 编辑冲突的详情（`detail.conflict`）。
 *
 * - 非冲突错误（404 / 500 / 网络错误）⇒ `null`
 * - 是 409 但 `detail` 缺失或形状不对 ⇒ `null`（**不抛**）
 * - `basis` 不在约定的三值里 ⇒ **仍返回**，但 `basis` 原样透传
 *   ⇒ 组件层按「未知 basis」的兜底文案处理，不静默当成「无冲突」
 */
export function extractConflict(err: unknown): ConflictDetail | null {
  const envelope = extractPcsError(err);
  if (!envelope) return null;
  if (envelope.code !== 'RECORD_EDIT_CONFLICT') return null;
  const detail = envelope.detail;
  if (!isRecord(detail)) return null;
  const conflict = detail['conflict'];
  if (!isRecord(conflict)) return null;
  return conflict as unknown as ConflictDetail;
}

/** 409 弹窗按 `basis` 分流的三种情形（SPEC §6.21 P9A-LCK-006 的表）。 */
export type ConflictKind = 'record_hash' | 'updated_at' | 'no_baseline' | 'unknown';

/**
 * 把 `basis` 归成三值 + 兜底。
 *
 * ⚠️ `unknown` 这一档是**故意**的：后端若新增第四个 basis，前端必须显示
 * 「说不清」而不是**误报成「无冲突」**。
 */
export function conflictKind(basis: string | null | undefined): ConflictKind {
  switch (basis) {
    case 'record_hash':
    case 'updated_at':
    case 'no_baseline':
      return basis;
    default:
      return 'unknown';
  }
}
