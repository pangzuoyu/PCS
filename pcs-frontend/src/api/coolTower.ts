/**
 * COOL_TOWER 计算 API 客户端（批 R · TODO-270）。
 *
 * 按 UI SPEC §7.12 + 后端 OpenAPI（`app/api/v1/cool_tower.py`）：
 * - POST /api/v1/cool-tower/merkel
 *   （MerkelRequest → MerkelResponse；§3.2.4.1 P6-CT-001 Chebyshev 4 点法）
 *
 * ⚠️ **基准大气压由服务端决定**（项目 BEDD ⇒ 回落标准 101325）⇒ ⇒ ⇒
 * **客户端不传气压** ⇒ ⇒ ⇒ 响应回显 `atmosphere_pa` + `atmosphere_source`。
 *
 * 错误通过 PcsError envelope 抛出（api client 统一处理 401）：
 * - MERKEL_INPUT_ERROR 422（t1 ≤ t2 等）
 * - 404（无项目访问权 ⇒ 与「不存在」逐字同形）
 */
import { api } from './client';
import type { MerkelRequest, MerkelResponse } from '../types/cool_tower';

export const coolTowerApi = {
  /**POST /cool-tower/merkel（Merkel 冷却数 KaV/L）。*/
  calculateMerkel: (req: MerkelRequest): Promise<MerkelResponse> =>
    api.post<MerkelResponse>('/cool-tower/merkel', req).then((r) => r.data),
};
