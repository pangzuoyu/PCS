/**
 * 配置资产（`config_assets`）的动作客户端（裁决实施批 F · Task 4）。
 *
 * ## 为什么不用 `useFetch`
 *
 * `useFetch`（`src/pages/routeWrappers.tsx` 的模块私有 hook）是**只读的 GET 通道**
 * ⇒ ⇒ ⇒ 动作（mutation）必须走 **axios `api`**（`src/api/client.ts`）
 * ⇒ ⇒ ⇒ 两者**不共用**通道 ⇒ ⇒ ⇒ 别把 `fetch` 硬塞进 `useFetch`。
 *
 * ## 端点是**既有**的（零后端改动）
 *
 * `POST /api/v1/config/assets/{asset_id}/{submit|approve|publish|obsolete}`
 * —— 状态机在 `app/services/config_state_machine.py`（DRAFT→PENDING→APPROVED→
 * PUBLISHED，任意态可 obsolete）。
 */
import { api } from './client';
import type { ConfigFlowAction } from '../constants/configStateMachine';
import type { components } from '../types/api';
import type { ConfigCategory } from '../types/configAsset';

export type ConfigAssetResponse = components['schemas']['AssetResponse'];

/** 四个流转动作（= 状态机的转移名 · **单一真相源**在 `constants/configStateMachine`）。 */
export type ConfigAssetAction = ConfigFlowAction;

/** 配置资产版本行（`GET /config/assets/{id}` 的 `versions[]`）。 */
export interface ConfigVersionRecord {
  version_id: string;
  asset_id: string;
  version_code: string;
  status: string;
  content_json: Record<string, unknown>;
  parent_version_id?: string | null;
  change_note?: string | null;
  created_by?: string | null;
  created_at?: string | null;
}

/** 配置资产审批记录（`GET /config/assets/{id}` 的 `approvals[]`）。 */
export interface ConfigApprovalRecord {
  approval_id: string;
  version_id?: string | null;
  approver_id?: string | null;
  approver_role: string;
  decision: string;
  comment?: string | null;
  created_at?: string | null;
}

/** 配置资产详情（资产 + 版本历史 + 当前版本审批记录）。 */
export interface ConfigAssetDetail {
  asset: ConfigAssetResponse;
  versions: ConfigVersionRecord[];
  approvals: ConfigApprovalRecord[];
}

export const configAssetsApi = {
  transition: (
    assetId: string,
    action: ConfigAssetAction,
  ): Promise<ConfigAssetResponse> =>
    api
      .post<ConfigAssetResponse>(`/config/assets/${assetId}/${action}`)
      .then((r) => r.data),

  detail: (assetId: string): Promise<ConfigAssetDetail> =>
    api.get<ConfigAssetDetail>(`/config/assets/${assetId}`).then((r) => r.data),

  approve: (assetId: string, comment?: string): Promise<ConfigAssetResponse> =>
    api
      .post<ConfigAssetResponse>(
        `/config/assets/${assetId}/approve`,
        comment ? { comment } : undefined,
      )
      .then((r) => r.data),

  reject: (assetId: string, comment?: string): Promise<ConfigAssetResponse> =>
    api
      .post<ConfigAssetResponse>(
        `/config/assets/${assetId}/reject`,
        comment ? { comment } : undefined,
      )
      .then((r) => r.data),

  /** 新建配置资产（首版内容随请求写入）。 */
  createAsset: (
    category: ConfigCategory,
    name: string,
    contentJson?: Record<string, unknown>,
  ): Promise<ConfigAssetResponse> =>
    api
      .post<ConfigAssetResponse>('/config/assets', {
        category,
        name,
        content_json: contentJson,
      })
      .then((r) => r.data),

  /** 为现有资产追加新版本（PUBLISHED 需改走 fork）。 */
  createVersion: (
    assetId: string,
    contentJson: Record<string, unknown>,
  ): Promise<ConfigVersionRecord> =>
    api
      .post<ConfigVersionRecord>(`/config/assets/${assetId}/versions`, {
        content_json: contentJson,
      })
      .then((r) => r.data),

  /** 从 PUBLISHED 资产分叉新版本（可同时写入新内容）。 */
  forkVersion: (
    assetId: string,
    contentJson: Record<string, unknown>,
    changeNote?: string | null,
  ): Promise<ConfigVersionRecord> =>
    api
      .post<ConfigVersionRecord>(`/config/assets/${assetId}/fork`, {
        content_json: contentJson,
        change_note: changeNote,
      })
      .then((r) => r.data),
};
