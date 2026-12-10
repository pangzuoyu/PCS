/**
 * COOL_TOWER 计算 API 客户端（批 R · TODO-270 · 批 S2k「存为结果」）。
 *
 * 按 UI SPEC §7.12 + 后端 OpenAPI（`app/api/v1/cool_tower.py`）：
 * - POST /api/v1/cool-tower/merkel
 *   （MerkelRequest → MerkelResponse；§3.2.4.1 P6-CT-001 Chebyshev 4 点法）
 * - POST /api/v1/cool-tower/results
 *   （CoolTowerResultCreateRequest → CoolTowerResultResponse；**落库**）
 *
 * ⚠️ **基准大气压由服务端决定**（项目 BEDD ⇒ 回落标准 101325）⇒ ⇒ ⇒
 * **客户端不传气压** ⇒ ⇒ ⇒ 响应回显 `atmosphere_pa` + `atmosphere_source`。
 *
 * 错误通过 PcsError envelope 抛出（api client 统一处理 401）：
 * - MERKEL_INPUT_ERROR 422（t1 ≤ t2 等）
 * - 404（无项目访问权 ⇒ 与「不存在」逐字同形）
 * - ⚠️ **批 S2j · TODO-271**：`COOL_TOWER_MERKEL_MISMATCH` 409
 *   （提交值与服务端重算值不一致）· `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE` 422
 * - ⚠️ **批 S2k · D5**：`COOL_TOWER_RESULT_TAG_DUPLICATE` 409（同项目内位号重复）
 */
import { api } from './client';
import type {
  CoolTowerResultCreateRequest,
  CoolTowerResultResponse,
  MerkelRequest,
  MerkelResponse,
} from '../types/cool_tower';

export const coolTowerApi = {
  /**POST /cool-tower/merkel（Merkel 冷却数 KaV/L）。*/
  calculateMerkel: (req: MerkelRequest): Promise<MerkelResponse> =>
    api.post<MerkelResponse>('/cool-tower/merkel', req).then((r) => r.data),

  /**
   * POST /cool-tower/results（**落库** —— 批 S2k「MerkelPage 存为结果」）。
   *
   * ⚠️ **4 个入参必须与 `merkel_integral` 成组提交**（批 S2j · 裁决 D2-乙）
   * ⇒ ⇒ ⇒ 服务端才重算 + 比对 ⇒ ⇒ ⇒ 缺一 ⇒ **422**
   * ⇒ ⇒ ⇒ 不一致 ⇒ **409** ⇒ ⇒ ⇒ **一行都不落**。
   *
   * ⚠️ `merkel_integral` 传**服务端算出来的值**（页面上是**只读**的）
   * ⇒ ⇒ ⇒ 客户端**改不了**它（传了别的值 ⇒ 409）。
   */
  createCoolTowerResult: (
    req: CoolTowerResultCreateRequest,
  ): Promise<CoolTowerResultResponse> =>
    api.post<CoolTowerResultResponse>('/cool-tower/results', req).then((r) => r.data),
};
