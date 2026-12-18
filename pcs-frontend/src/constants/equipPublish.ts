/**
 * 设备表发布的**角色口径**（批 3 · `TODO-312` · 裁决 B3-1）。
 *
 * ## 为什么是**一份 JSON**
 *
 * 后端发布端点（`pcs-backend/app/api/v1/equip_list.py::publish_equipment_list`）
 * 的闸是「**全局角色 或 项目内角色**」⇒ ⇒ ⇒ 两份角色清单
 * （全局 3 值 + 项目 2 值）⇒ ⇒ ⇒ 前后端各写一份就是**两份真相**
 * ⇒ ⇒ ⇒ 一边改了另一边不知道 ⇒ ⇒ ⇒ 前端照样显示入口 ⇒ ⇒ ⇒ 用户点进去吃 **403**。
 *
 * ⇒ ⇒ ⇒ 词表落成 **JSON**（`equipPublishRoles.json`）⇒ ⇒ ⇒ 后端守卫
 * `pcs-backend/tests/architecture/test_equip_publish_roles.py` **逐条比对**
 * ⇒ ⇒ ⇒ **两边漂移即红**（与 `equipmentStatus.json` 的既有先例同形）。
 *
 * ⚠️ **触发事实**（不是猜的）：全局角色表（`users.roles` · 7 值）里
 * **没有** `PROJECT_LEAD` ⇒ ⇒ ⇒ 它只在**项目侧**
 * （`user_projects.role_in_project` · 6 值）⇒ ⇒ ⇒ 只看全局闸的话，
 * 纯项目负责人**必然 403** ⇒ ⇒ ⇒ 与 P2（「项目内 `PROJECT_LEAD` / `DESIGNER`」）
 * **字面冲突** ⇒ ⇒ ⇒ 这就是 B3-1「后端也认项目角色」的由来。
 */
import EQUIP_PUBLISH_ROLES from './equipPublishRoles.json';

/** 全局角色白名单（与后端 `require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")` 逐字一致）。 */
export const GLOBAL_PUBLISH_ROLES: readonly string[] = EQUIP_PUBLISH_ROLES.global;

/** 项目内角色白名单（与后端 `_PUBLISH_PROJECT_ROLES` 逐字一致）。 */
export const PROJECT_PUBLISH_ROLES: readonly string[] = EQUIP_PUBLISH_ROLES.project;

/**
 * 有没有发布权 —— **全局角色 或 项目内角色**（B3-1）。
 *
 * ⚠️ **不能用** `RequireRole`（`src/components/RequireRole.tsx`）—— 它**只**看
 * 全局角色 ⇒ ⇒ ⇒ 纯项目内 `PROJECT_LEAD`（全局只有 `VIEWER`）会被**误判**成无权
 * ⇒ ⇒ ⇒ 入口被藏掉 ⇒ ⇒ ⇒ 与后端 403 口径**不一致**。
 *
 * @param globalRole 全局角色（`useAuth` 的 `role`）。
 * @param projectRole 当前项目里的角色（`user_projects.role_in_project` · 可为 `null`）。
 */
export function canPublish(
  globalRole: string | null | undefined,
  projectRole: string | null | undefined,
): boolean {
  if (globalRole && GLOBAL_PUBLISH_ROLES.includes(globalRole)) return true;
  if (projectRole && PROJECT_PUBLISH_ROLES.includes(projectRole)) return true;
  return false;
}
