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

export type ConfigAssetResponse = components['schemas']['AssetResponse'];

/** 四个流转动作（= 状态机的转移名 · **单一真相源**在 `constants/configStateMachine`）。 */
export type ConfigAssetAction = ConfigFlowAction;

export const configAssetsApi = {
  transition: (
    assetId: string,
    action: ConfigAssetAction,
  ): Promise<ConfigAssetResponse> =>
    api
      .post<ConfigAssetResponse>(`/config/assets/${assetId}/${action}`)
      .then((r) => r.data),
};
