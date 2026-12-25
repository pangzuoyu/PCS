/**
 * MSW mock —— 配置资产（`config_assets`）的**状态流转**四端点（裁决实施批 F）。
 *
 * ## 为什么必须有这组（2026-12-16 浏览器回归实测出来的缺陷）
 *
 * 批 F 交付了「提交 / 审批 / 发布 / 下架」的**前端入口**
 * （`src/api/configAssets.ts` + `AssetListPage`）⇒ ⇒ ⇒ 但 mock 通道
 * **没有**这 4 个端点 ⇒ ⇒ ⇒ dev 里点「提交」必然 **404**
 * （`POST /api/v1/config/assets/{id}/submit → 404`）⇒ ⇒ ⇒
 * 批末闸门「网络无 404」直接红 ⇒ ⇒ ⇒ **配置资产的流转在 dev 里根本没法用**。
 *
 * ## 形状与状态机**照抄后端**（不是照抄感觉）
 *
 * - 响应体：`AssetResponse`（`components['schemas']['AssetResponse']`）
 * - 状态机：**快照** `src/constants/configStateMachine.json`
 *   （**后端生成** ⇒ `app/services/config_state_machine.py::ConfigStateMachine.TRANSITIONS`
 *   ⇒ 后端 pytest 逐条比对）—— DRAFT → submit → PENDING → approve → APPROVED →
 *   publish → PUBLISHED；DRAFT / APPROVED / PUBLISHED 也可**直接** obsolete
 *   ⇒ ⇒ ⇒ 本文件**不再手抄**转移表（裁决实施批 G · TODO-326）
 * - **双段签**（快照的 `double_signoff_categories` = `{CATEGORY_2}`）：
 *   后端 `approve` 走 `record_approval`（**不查** TRANSITIONS）⇒ CATEGORY_2
 *   的资产**要两次 approve** 才进 APPROVED ⇒ ⇒ ⇒ mock 必须照抄，否则
 *   dev 里点一次就「已批准」而生产点完状态**不动**（2026-12-16 评审 MEDIUM）
 * - 错误信封：后端全局 handler 渲染成
 *   `{code, message, detail: null, trace_id: ""}`（`app/api/v1/_exception_handlers.py`）
 *   ⇒ ⇒ ⇒ mock **逐字同形** ⇒ ⇒ ⇒ 前端 `extractPcsError` 拿到的
 *   `message` 与真后端**一样**。
 *   ⚠️ **错误码按「后端真正抛的那个」填**（不是按状态码硬编）：
 *   401 来自 `current_actor` 的 `PcsError(code="MISSING_BEARER")`
 *   ⇒ ⇒ ⇒ 401 的 code 是 **`MISSING_BEARER`**（不是 `HTTP_401`）
 *   ⇒ ⇒ ⇒ 前端 `client.ts::SESSION_OVER_CODES` 白名单里只有 `MISSING_BEARER`
 *   ⇒ ⇒ ⇒ 写成 `HTTP_401` ⇒ ⇒ ⇒ **会话过期在 dev 通道跳不回登录页**。
 *   404 / 409 / 422 来自 `HTTPException` ⇒ code = `HTTP_<状态码>`。
 *   ⚠️ **这些码现在也从快照取**（`CONFIG_ERROR_CODES`）⇒ ⇒ ⇒ 不再手抄。
 *
 * ⚠️ **为什么 mock 里也守状态机**：否则 mock 通道「什么都能点」⇒ ⇒ ⇒
 * 页面的按钮启用规则（每态只有一两个动作可点）在 dev 里**验不到**。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from './auth';
import { seedAssets } from './seed/config';
import { ASSET_COEFF } from './seed/ids';
import {
  CONFIG_DOUBLE_SIGNOFF_CATEGORIES,
  CONFIG_ERROR_CODES,
  CONFIG_TRANSITIONS,
  CONFIG_UI_ACTIONS,
  isActionAllowed,
  targetOf,
  type ConfigFlowAction,
} from '../constants/configStateMachine';
import type { ConfigAsset, ConfigAssetStatus } from '../types/configAsset';

/** 四个流转动作（= 状态机的转移名 · **单一真相源**在 `constants/configStateMachine`）。 */
export type ConfigAssetAction = ConfigFlowAction;

/**
 * 动作 → 目标状态（**从后端快照派生**，不是手抄）。
 *
 * ⚠️ 快照 = `src/constants/configStateMachine.json`（后端生成 · 后端 pytest
 * 逐条比对）⇒ ⇒ ⇒ **抄错即漂移**（批 F 实测抄错四处）。
 *
 * ⚠️ **obsolete 有三个来源态**（DRAFT / APPROVED / PUBLISHED）——
 * 后端 TRANSITIONS 明确允许「任意态出局」，只留 PUBLISHED 会让 mock
 * 比真后端**更严**⇒ ⇒ ⇒ dev 里「草稿直接下架」点不动而真后端能点。
 *
 * ⚠️ **approve 不在这张表里** ⇒ ⇒ ⇒ 它走 `record_approval`（**不查** TRANSITIONS）
 * ⇒ ⇒ ⇒ 语义另有一支（见 `approveTarget`）。
 */
const TARGET: Record<
  ConfigAssetAction,
  Partial<Record<ConfigAssetStatus, ConfigAssetStatus>>
> = (() => {
  const out = {} as Record<
    ConfigAssetAction,
    Partial<Record<ConfigAssetStatus, ConfigAssetStatus>>
  >;
  for (const action of CONFIG_UI_ACTIONS) {
    const perStatus: Partial<Record<ConfigAssetStatus, ConfigAssetStatus>> = {};
    // ⚠️ `approve` 的**许可**不查 TRANSITIONS（后端 `record_approval`）
    // ⇒ ⇒ ⇒ 它由 `approveTarget` 单独管 ⇒ ⇒ ⇒ 这里**不给它**任何来源态。
    if (action !== 'approve') {
      for (const status of Object.keys(CONFIG_TRANSITIONS)) {
        if (isActionAllowed(status, action)) {
          perStatus[status as ConfigAssetStatus] = targetOf(action) as ConfigAssetStatus;
        }
      }
    }
    out[action] = perStatus;
  }
  return out;
})();

/**
 * mock 通道的**内存态**（转移会改它 ⇒ 「点一下状态就变了」在 dev 里也成立）。
 *
 * ⚠️ **必须与 seed 解耦**（`{...r}` 逐条复制）⇒ ⇒ ⇒ 转移改不到 seed ⇒ ⇒ ⇒
 * 契约形状校验（拿 seed 去 ajv）永远拿到**原始**数据。
 */
let rows: ConfigAsset[] = seedAssets.map((r) => ({ ...r }));

/**
 * 各资产已登记的**审批段数**（双段签用）。
 *
 * ⚠️ 后端 `record_approval` 是「插一行 approval ⇒ 重新查该 version 的
 * 所有 approval ⇒ 两段都 APPROVED 才进 APPROVED」⇒ ⇒ ⇒ mock 用**计数器**
 * 照抄这个判定（计数只随 `resetConfigAssetMocks` 复位）。
 */
const approvals = new Map<string, number>();

/** 各版本内容（`assetId:versionCode` → content_json；保存/分叉时写入）。 */
const contents = new Map<string, Record<string, unknown>>();

/** 复位（测试用 · 与 `src/mocks/store.ts::resetMockStores` 同一份纪律）。 */
export function resetConfigAssetMocks(): void {
  rows = seedAssets.map((r) => ({ ...r }));
  approvals.clear();
  contents.clear();
  // 系数表默认内容（dev 通道打开 /config/coefficient-editor 即可编辑，不是空表）
  contents.set(`${ASSET_COEFF}:v2`, {
    rows: [
      {
        row_id: 'r1',
        condition: 'T 20~150℃',
        factor_a: 1.2,
        factor_b: 0.35,
        source: 'TEMA RGP-T-2.4',
      },
      {
        row_id: 'r2',
        condition: 'T > 150℃',
        factor_a: 1.45,
        factor_b: 0.4,
        source: 'TEMA RGP-T-2.4',
      },
    ],
  });
}

/** 取某资产某版本的内容（缺省给可读占位）。 */
function contentOf(row: ConfigAsset, code: string): Record<string, unknown> {
  return contents.get(`${row.asset_id}:${code}`) ?? { name: row.name, version: code };
}

/** 生成新版本号（v1/v2/... 续号）。 */
function nextVersionCode(row: ConfigAsset): string {
  const current = row.current_version ?? 'v1';
  const num = Number(current.replace(/^v/i, ''));
  return `v${Number.isFinite(num) && num >= 1 ? num + 1 : 1}`;
}

/** 当前行（**只读快照**）—— 供 `GET /api/v1/config/assets` 的 handler 读取。 */
export function configAssetRows(): ConfigAsset[] {
  return rows.map((r) => ({ ...r }));
}

/**
 * 流转端点的**允许角色**（**照抄后端** `app/api/v1/config.py`）。
 *
 * ⚠️ `submit` 与 `approve|publish|obsolete` **角色集不同**
 * ⇒ ⇒ ⇒ 后端 `submit` 是 `DESIGNER` 也许、`approve` 起**要 `PROCESS_CONTROLLER`**。
 */
const ASSET_EDIT_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const ASSET_APPROVE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

/**
 * `approve` 的目标状态（照抄后端 `ConfigStateMachine.record_approval`）。
 *
 * ⚠️ **后端 approve 不查 TRANSITIONS** ⇒ ⇒ ⇒ 它是「**插一行 approval** ⇒
 * 判定状态」，不是「按转移表走」：
 * - **双段签**（CATEGORY_2）：两段都 APPROVED 才进 APPROVED
 *   ⇒ ⇒ ⇒ **第一段签完状态不变**（仍 PENDING）⇒ ⇒ ⇒ 计数不到 2 就**原地不动**。
 * - **单层**（其它类别）：一次 APPROVED 即进 APPROVED（**允许从 DRAFT 跳级**，
 *   后端就是这么写的 ⇒ mock 不比它更严）。
 *
 * @returns 目标状态（`approve` **不产生 409** —— 后端 `approve` 也不按转移表拦）。
 */
function approveTarget(row: ConfigAsset): ConfigAssetStatus {
  if (CONFIG_DOUBLE_SIGNOFF_CATEGORIES.has(row.category)) {
    const count = (approvals.get(row.asset_id) ?? 0) + 1;
    approvals.set(row.asset_id, count);
    // ⇒ ⇒ ⇒ 两段都签过 ⇒ APPROVED；否则**状态不变**（等下一段签）
    return count >= 2 ? 'APPROVED' : row.status;
  }
  // ⇒ ⇒ ⇒ 单层：后端 record_approval 不校验当前状态 ⇒ 一次即过
  return 'APPROVED';
}

/** 一次状态转移（4 个动作端点共用 · 与后端状态机同形）。 */
function transition(
  request: Request,
  assetId: string,
  action: ConfigAssetAction,
): Response {
  // ⚠️ **角色守卫**（照后端 `require_roles`）—— 无 token ⇒ 401 `MISSING_BEARER`
  //    ⇒ ⇒ ⇒ 角色不够 ⇒ 403 `ROLE_FORBIDDEN`（**不是** 200「照办」）
  const allowed =
    action === 'submit' ? ASSET_EDIT_ROLES : ASSET_APPROVE_ROLES;
  const denied = requireMockRole(request, allowed);
  if (denied) return denied;
  const row = rows.find((r) => r.asset_id === assetId);
  if (!row) {
    return HttpResponse.json(
      errorEnvelope(CONFIG_ERROR_CODES.not_found, `未找到 asset ${assetId}`),
      { status: 404 },
    );
  }
  const next = action === 'approve' ? approveTarget(row) : TARGET[action]?.[row.status];
  if (!next) {
    // ⚠️ 文案照抄后端 `InvalidTransitionError`：`{status} → {ConfigTransition.value}`
    // ⇒ ⇒ ⇒ 动作名用**大写枚举值**（PUBLISH / APPROVE / SUBMIT / OBSOLETE）
    return HttpResponse.json(
      errorEnvelope(
        CONFIG_ERROR_CODES.bad_transition,
        `${row.status} → ${action.toUpperCase()} 不允许`,
      ),
      { status: 409 },
    );
  }
  const updated: ConfigAsset = { ...row, status: next };
  rows = rows.map((r) => (r.asset_id === assetId ? updated : r));
  return HttpResponse.json(updated);
}

export const configAssetTransitionHandlers = [
  http.post('/api/v1/config/assets/:asset_id/submit', ({ request, params }) =>
    transition(request, params.asset_id as string, 'submit')),
  http.post('/api/v1/config/assets/:asset_id/approve', ({ request, params }) =>
    transition(request, params.asset_id as string, 'approve')),
  http.post('/api/v1/config/assets/:asset_id/publish', ({ request, params }) =>
    transition(request, params.asset_id as string, 'publish')),
  http.post('/api/v1/config/assets/:asset_id/obsolete', ({ request, params }) =>
    transition(request, params.asset_id as string, 'obsolete')),
];

/** 生成详情里的版本历史（当前版本 + 上一版本，供审批面板做对比）。 */
function detailVersions(row: ConfigAsset): Array<{
  version_id: string;
  asset_id: string;
  version_code: string;
  status: string;
  content_json: Record<string, unknown>;
  parent_version_id: null;
  change_note: string | null;
  created_by: string;
  created_at: string;
}> {
  const current = row.current_version ?? 'v1';
  const num = Number(current.replace(/^v/i, ''));
  const codes = Number.isFinite(num) && num > 1 ? [current, `v${num - 1}`] : [current];
  return codes.map((code, i) => ({
    version_id: `${row.asset_id}-${code}`,
    asset_id: row.asset_id,
    version_code: code,
    status: i === 0 ? row.status : 'APPROVED',
    content_json: contentOf(row, code),
    parent_version_id: null,
    change_note: i === 0 ? '当前版本' : '上一版本',
    created_by: 'mock-user',
    created_at: i === 0 ? '2026-12-20T10:00:00' : '2026-12-19T10:00:00',
  }));
}

/** 详情端点 + 驳回端点（审批面板用；不在 OpenAPI 快照 ⇒ 走 dev-only 组）。 */
export const configApprovalMockHandlers = [
  http.get('/api/v1/config/assets/:asset_id', ({ request, params }) => {
    const denied = requireMockRole(request, ASSET_EDIT_ROLES);
    if (denied) return denied;
    const row = rows.find((r) => r.asset_id === params.asset_id);
    if (!row) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.not_found, `未找到 asset ${params.asset_id}`),
        { status: 404 },
      );
    }
    const count = approvals.get(row.asset_id) ?? 0;
    const approvalRows = Array.from({ length: count }, (_, i) => ({
      approval_id: `${row.asset_id}-approval-${i + 1}`,
      version_id: `${row.asset_id}-${row.current_version ?? 'v1'}`,
      approver_id: `approver-${i + 1}`,
      approver_role: 'PROCESS_CONTROLLER',
      decision: 'APPROVED',
      comment: null,
      created_at: '2026-12-20T11:00:00',
    }));
    return HttpResponse.json({
      asset: row,
      versions: detailVersions(row),
      approvals: approvalRows,
    });
  }),
  http.post('/api/v1/config/assets/:asset_id/reject', ({ request, params }) => {
    const denied = requireMockRole(request, ASSET_APPROVE_ROLES);
    if (denied) return denied;
    const row = rows.find((r) => r.asset_id === params.asset_id);
    if (!row) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.not_found, `未找到 asset ${params.asset_id}`),
        { status: 404 },
      );
    }
    if (row.status !== 'PENDING') {
      return HttpResponse.json(
        errorEnvelope(
          CONFIG_ERROR_CODES.bad_transition,
          `${row.status} → REJECT 不允许`,
        ),
        { status: 409 },
      );
    }
    const updated: ConfigAsset = { ...row, status: 'DRAFT' };
    rows = rows.map((r) => (r.asset_id === row.asset_id ? updated : r));
    return HttpResponse.json(updated);
  }),
];

/** 公式编辑器等页面的保存端点（新建资产 / 新版本 / 分叉；dev-only）。 */
export const configAssetAuthoringMockHandlers = [
  http.post('/api/v1/config/assets', async ({ request }) => {
    const denied = requireMockRole(request, ASSET_EDIT_ROLES);
    if (denied) return denied;
    const body = (await request.json().catch(() => ({}))) as {
      category?: ConfigAsset['category'];
      name?: string;
      content_json?: Record<string, unknown>;
    };
    const assetId =
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? `00000000-0000-4000-8000-${crypto.randomUUID().slice(-12)}`
        : `00000000-0000-4000-8000-${Date.now().toString(16).padStart(12, '0')}`;
    const row: ConfigAsset = {
      asset_id: assetId,
      category: body.category ?? 'CATEGORY_2',
      asset_subtype: null,
      name: body.name ?? '未命名资产',
      status: 'DRAFT',
      current_version: 'v1',
    };
    rows = [...rows, row];
    contents.set(`${assetId}:v1`, body.content_json ?? {});
    return HttpResponse.json(row, { status: 201 });
  }),
  http.post('/api/v1/config/assets/:asset_id/versions', async ({ request, params }) => {
    const denied = requireMockRole(request, ASSET_EDIT_ROLES);
    if (denied) return denied;
    const row = rows.find((r) => r.asset_id === params.asset_id);
    if (!row) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.not_found, `未找到 asset ${params.asset_id}`),
        { status: 404 },
      );
    }
    if (row.status === 'PUBLISHED') {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.bad_transition, 'PUBLISHED asset 必须用 /fork 创建新版本'),
        { status: 409 },
      );
    }
    const body = (await request.json().catch(() => ({}))) as {
      content_json?: Record<string, unknown>;
    };
    const code = nextVersionCode(row);
    contents.set(`${row.asset_id}:${code}`, body.content_json ?? {});
    const updated: ConfigAsset = { ...row, current_version: code };
    rows = rows.map((r) => (r.asset_id === row.asset_id ? updated : r));
    return HttpResponse.json(
      {
        version_id: `${row.asset_id}-${code}`,
        asset_id: row.asset_id,
        version_code: code,
        status: 'DRAFT',
        content_json: body.content_json ?? {},
        parent_version_id: `${row.asset_id}-${row.current_version ?? 'v1'}`,
        change_note: null,
        created_by: 'mock-user',
        created_at: new Date().toISOString(),
      },
      { status: 201 },
    );
  }),
  http.post('/api/v1/config/assets/:asset_id/fork', async ({ request, params }) => {
    const denied = requireMockRole(request, ASSET_EDIT_ROLES);
    if (denied) return denied;
    const row = rows.find((r) => r.asset_id === params.asset_id);
    if (!row) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.not_found, `未找到 asset ${params.asset_id}`),
        { status: 404 },
      );
    }
    if (row.status !== 'PUBLISHED') {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.bad_transition, '只能 fork PUBLISHED 版本'),
        { status: 409 },
      );
    }
    const body = (await request.json().catch(() => ({}))) as {
      content_json?: Record<string, unknown>;
      change_note?: string | null;
    };
    const code = nextVersionCode(row);
    const content =
      body.content_json ?? contentOf(row, row.current_version ?? 'v1');
    contents.set(`${row.asset_id}:${code}`, content);
    const updated: ConfigAsset = { ...row, current_version: code, status: 'DRAFT' };
    rows = rows.map((r) => (r.asset_id === row.asset_id ? updated : r));
    return HttpResponse.json(
      {
        version_id: `${row.asset_id}-${code}`,
        asset_id: row.asset_id,
        version_code: code,
        status: 'DRAFT',
        content_json: content,
        parent_version_id: `${row.asset_id}-${row.current_version ?? 'v1'}`,
        change_note: body.change_note ?? null,
        created_by: 'mock-user',
        created_at: new Date().toISOString(),
      },
      { status: 201 },
    );
  }),
];
