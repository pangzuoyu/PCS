/**
 * 设备台账 API 客户端（EQUIP_LIST · SPEC §7.13 · P10-C · T3）。
 *
 * ## 为什么它是**单独一个**模块（而不是塞进 `records.ts`）
 *
 * 设备台账是**独立实体**（`equipment_list` 表）：它不是「某次计算的结果」，
 * 而是**被各模块同步过来的设备主数据**（PUMP / VESSEL / HEAT / PSV / CV /
 * MANUAL 六个来源）⇒ ⇒ 与「结果记录域」不是一回事 ⇒ ⇒ 单独一个客户端。
 *
 * ⚠️ **形状以契约为准**：`EquipListListResponse` = `{items, total, limit, offset}`
 * （`src/types/api.d.ts` 生成）⇒ ⇒ 不手写副本。
 */
import { api } from './client';
import type { components } from '../types/api';

/** 设备台账的一行（契约 `EquipListResponse`）。 */
export type EquipListItem = components['schemas']['EquipListResponse'];

/** 设备台账列表响应（契约 `EquipListListResponse`）。 */
export type EquipListListResponse = components['schemas']['EquipListListResponse'];

/**
 * 设备状态**码值**（契约组件 `EquipmentStatus` · N/E/D/M/F）。
 *
 * ⚠️ 2026-12-13 之前这个过滤参数在契约里是**裸 `string`** ⇒ 类型层派生不出来
 * ⇒ ⇒ ⇒ 前端只能靠 `src/constants/equipmentStatus.json` + 跨仓守卫（TODO-239①）。
 * ⇒ ⇒ ⇒ 后端把参数**枚举化**之后（TODO-239②）⇒ ⇒ ⇒ 契约里有了**具名组件**
 * ⇒ ⇒ ⇒ 这里直接派生 ⇒ ⇒ ⇒ **类型层**就挡得住非法状态码。
 */
export type EquipmentStatusCode = components['schemas']['EquipmentStatus'];

/** 列表查询参数（**全部可选** —— 后端据此过滤）。 */
export interface EquipListParams {
  project_id?: string;
  workspace_id?: string;
  source_module?: string;
  sign_status?: string;
  equipment_status?: EquipmentStatusCode;
  limit?: number;
  offset?: number;
}

/**
 * 发布请求（契约 `EquipmentListPublishRequest`）。
 *
 * ⚠️ **从契约派生**（不手写副本）⇒ ⇒ ⇒ 契约改了这里自动跟着改
 * ⇒ ⇒ ⇒ 也 ⇒ ⇒ ⇒ 「手写类型基线」闸（`scripts/audit-handwritten-types.mjs`）
 * 不会因为这里多出一份副本而红。
 */
export type EquipmentListPublishRequest = components['schemas']['EquipmentListPublishRequest'];

/** 发布响应（契约 `EquipmentListPublishResponse`）。 */
export type EquipmentListPublishResponse = components['schemas']['EquipmentListPublishResponse'];

/** 动力配置引用的 BEDD 电力规格快照（契约 `EquipmentPowerReference`）。 */
export type EquipmentPowerReference = components['schemas']['EquipmentPowerReference'];

/** 设置/清除动力配置请求（契约 `EquipmentPowerReferenceRequest`）。 */
export type EquipmentPowerReferenceRequest =
  components['schemas']['EquipmentPowerReferenceRequest'];

/**
 * 发布窗口快照（契约 `PublishWindowSnapshot`）。
 *
 * ⚠️ **409 的 `detail` 就是它**（`EQUIP_LIST_PUBLISH_*` 九个码都带）
 * ⇒ ⇒ ⇒ 前端靠它渲染「哪几台在窗口里」（4 类计数 + ≤20 个 id 样本）；
 * 预览端点 `GET /equipment-list/publish/preview` 也返回同一形状。
 */
export type PublishWindowSnapshot = components['schemas']['PublishWindowSnapshot'];

/** 显式声明的窗口（契约 `PublishWindowAcceptanceRequest`）。 */
export type PublishWindowAcceptanceRequest = components['schemas']['PublishWindowAcceptanceRequest'];

export const equipListApi = {
  /** GET /api/v1/equipment-list（分页 + 6 维过滤）。 */
  list: (params: EquipListParams = {}): Promise<EquipListListResponse> =>
    api.get<EquipListListResponse>('/equipment-list', { params }).then((r) => r.data),

  /** GET /api/v1/equipment-list/{equipment_id}（单条）。 */
  get: (equipmentId: string): Promise<EquipListItem> =>
    api.get<EquipListItem>(`/equipment-list/${equipmentId}`).then((r) => r.data),

  /** PATCH /api/v1/equipment-list/{id}/power-reference（引用 BEDD 电力规格定义）。 */
  setPowerReference: (
    equipmentId: string,
    body: EquipmentPowerReferenceRequest,
  ): Promise<EquipListItem> =>
    api
      .patch<EquipListItem>(`/equipment-list/${equipmentId}/power-reference`, body)
      .then((r) => r.data),

  /** GET /api/v1/equipment-list/publish/preview（发布前 4 类计数 · 服务端判据）。 */
  preview: (projectId: string): Promise<PublishWindowSnapshot> =>
    api
      .get<PublishWindowSnapshot>('/equipment-list/publish/preview', {
        params: { project_id: projectId },
      })
      .then((r) => r.data),

  /**
   * POST /api/v1/equipment-list/publish（发布设备一览表）。
   *
   * ⚠️ **两段式**（裁决 2026-12-17 A1③）：本端点**只发起签署链**
   * ⇒ ⇒ ⇒ 响应里 `sign_state=PENDING` ⇒ ⇒ ⇒ **发布件还没产出**
   * ⇒ ⇒ ⇒ （产出在签署链最后一步 · 后端侧）。
   * ⚠️ 失败时后端抛 **409**（窗口开着 / 待重算 …）⇒ ⇒ ⇒ `detail` 带窗口快照
   * ⇒ ⇒ ⇒ ⇒ axios 默认只收 2xx ⇒ ⇒ ⇒ **前端必须自己接 409**（`catch` 里读）。
   */
  publish: (body: EquipmentListPublishRequest): Promise<EquipmentListPublishResponse> =>
    api.post<EquipmentListPublishResponse>('/equipment-list/publish', body).then((r) => r.data),
};
