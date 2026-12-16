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
 * - 状态机：`app/services/config_state_machine.py::ConfigStateMachine.TRANSITIONS`
 *   —— DRAFT → submit → PENDING → approve → APPROVED → publish → PUBLISHED；
 *   DRAFT / APPROVED / PUBLISHED 也可**直接** obsolete（后端 TRANSITIONS 原样）
 * - 错误信封：后端这些端点抛 `HTTPException` ⇒ 全局 handler 渲染成
 *   `{code: "HTTP_<状态码>", message, detail: null, trace_id: ""}`
 *   （`app/api/v1/_exception_handlers.py`）⇒ ⇒ ⇒ mock **逐字同形**
 *   ⇒ ⇒ ⇒ 前端 `extractPcsError` 拿到的 `message` 与真后端**一样**。
 *
 * ⚠️ **为什么 mock 里也守状态机**：否则 mock 通道「什么都能点」⇒ ⇒ ⇒
 * 页面的按钮启用规则（每态只有一两个动作可点）在 dev 里**验不到**。
 */
import { http, HttpResponse } from 'msw';

import { isAuthed } from './fixtures';
import { seedAssets } from './seed/config';
import type { ConfigAsset, ConfigAssetStatus } from '../types/configAsset';

/** 四个流转动作（= 状态机的转移名）。 */
export type ConfigAssetAction = 'submit' | 'approve' | 'publish' | 'obsolete';

/**
 * 动作 → 目标状态（照抄后端 `ConfigStateMachine.TRANSITIONS`）。
 *
 * ⚠️ **obsolete 有三个来源态**（DRAFT / APPROVED / PUBLISHED）——
 * 后端 TRANSITIONS 明确允许「任意态出局」，只留 PUBLISHED 会让 mock
 * 比真后端**更严**⇒ ⇒ ⇒ dev 里「草稿直接下架」点不动而真后端能点。
 */
const TARGET: Record<
  ConfigAssetAction,
  Partial<Record<ConfigAssetStatus, ConfigAssetStatus>>
> = {
  submit: { DRAFT: 'PENDING' },
  approve: { PENDING: 'APPROVED' },
  publish: { APPROVED: 'PUBLISHED' },
  obsolete: { DRAFT: 'OBSOLETE', APPROVED: 'OBSOLETE', PUBLISHED: 'OBSOLETE' },
};

/**
 * mock 通道的**内存态**（转移会改它 ⇒ 「点一下状态就变了」在 dev 里也成立）。
 *
 * ⚠️ **必须与 seed 解耦**（`{...r}` 逐条复制）⇒ ⇒ ⇒ 转移改不到 seed ⇒ ⇒ ⇒
 * 契约形状校验（拿 seed 去 ajv）永远拿到**原始**数据。
 */
let rows: ConfigAsset[] = seedAssets.map((r) => ({ ...r }));

/** 复位（测试用 · 与 `src/mocks/store.ts::resetMockStores` 同一份纪律）。 */
export function resetConfigAssetMocks(): void {
  rows = seedAssets.map((r) => ({ ...r }));
}

/** 当前行（**只读快照**）—— 供 `GET /api/v1/config/assets` 的 handler 读取。 */
export function configAssetRows(): ConfigAsset[] {
  return rows.map((r) => ({ ...r }));
}

/** 后端 `HTTPException` 的信封形状（全局 handler 渲染成这个）。 */
function errorEnvelope(status: number, message: string) {
  return { code: `HTTP_${status}`, message, detail: null, trace_id: '' };
}

/** 一次状态转移（4 个动作端点共用 · 与后端状态机同形）。 */
function transition(
  request: Request,
  assetId: string,
  action: ConfigAssetAction,
): Response {
  if (!isAuthed(request)) {
    return HttpResponse.json(errorEnvelope(401, '缺少 Bearer 令牌'), { status: 401 });
  }
  const row = rows.find((r) => r.asset_id === assetId);
  if (!row) {
    return HttpResponse.json(errorEnvelope(404, `未找到 asset ${assetId}`), { status: 404 });
  }
  const next = TARGET[action]?.[row.status];
  if (!next) {
    return HttpResponse.json(
      errorEnvelope(409, `${row.status} → ${action} 不允许`),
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
