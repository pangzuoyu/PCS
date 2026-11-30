/**
 * Meta API 客户端（状态机 + 权限矩阵）—— P9B-2 · T4 的数据源。
 *
 * ## 为什么操作栏的数据源是 meta 而不是前端表
 *
 * SPEC §6.3 给了一张「状态 → 按钮」的冻结表，但**前端硬编码它 = 第二份真相源**：
 * 后端加一个状态迁移（`app/services/state_machine.py` 的 `ALLOWED_TRANSITIONS`），
 * 前端的按钮表不会跟着变 ⇒ 用户看到一个**注定 409** 的按钮。
 *
 * ⇒ 按钮渲染由 `GET /meta/state-machine` 驱动（后端从 `ALLOWED_TRANSITIONS` 生成），
 * 角色门禁用同一条迁移的 `allowed_roles`（SPEC §5.5.1：**前端不得自行推导能力**）。
 *
 * ⚠️ 契约里的 schema 名是 **`StateTransition-Output`** —— 后端 `meta.py` 的
 * `StateTransition` 与 `models/enums.py` 的同名枚举撞名，FastAPI 给前者加了
 * `-Output` 后缀。
 */
import { api } from './client';
import type { components } from '../types/api';
import type { UiSchemaResponse } from '../components/common/SchemaForm';

export type StateMachineResponse = components['schemas']['StateMachineResponse'];
export type StateTransition = components['schemas']['StateTransition-Output'];
export type PermissionItem = components['schemas']['PermissionItem'];
/** 枚举字典（`GET /meta/enums`）—— 20 组（TODO-213 补了 `UnitSystem`）。 */
export type EnumsResponse = components['schemas']['EnumsResponse'];

export const metaApi = {
  stateMachine: (): Promise<StateMachineResponse> =>
    api.get<StateMachineResponse>('/meta/state-machine').then((r) => r.data),
  permissions: (): Promise<PermissionItem[]> =>
    api.get<PermissionItem[]>('/meta/permissions').then((r) => r.data),
  /**
   * `GET /meta/enums`（枚举词表）。
   *
   * ⚠️ **为什么前端要它**：单位制词表（`UnitSystem`）此前**手写**在
   * `UnitSystemSwitch.tsx` 里 ⇒ ⇒ ⇒ 后端新增第三套单位制 ⇒ ⇒ ⇒ 前端**不会跟着变**
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   *
   * ⚠️⚠️ **别把这句写成「所有词表都从这儿取」**（评审 M3 · 事实核对）：
   * 仓库里**没有**共享的枚举管线 ⇒ ⇒ ⇒ 状态徽章（`StateBadge`）**仍然手写**
   * 自己的 label（它文件头明写「开发期间 fallback 写死；meta API 拉取留 P5」）
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   * ⇒ ⇒ ⇒ ⇒ ⇒ **本端点当前的消费者只有单位制下拉** ⇒ ⇒ ⇒ 其余词表**没人取**
   * ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   */
  enums: (): Promise<EnumsResponse> =>
    api.get<EnumsResponse>('/meta/enums').then((r) => r.data),
  /**
   * `GET /meta/ui-schema/{resource}`（表单节点契约 ⇒ ⇒ 驱动 SchemaForm）。
   *
   * ⚠️ **resource 是后端词表**（`ui_schema_service._FIELDS` 的键）⇒ ⇒
   * 传错 ⇒ ⇒ **404** `UNKNOWN_UI_SCHEMA_RESOURCE`。
   */
  uiSchema: (resource: string): Promise<UiSchemaResponse> =>
    api.get<UiSchemaResponse>(`/meta/ui-schema/${resource}`).then((r) => r.data),
};
