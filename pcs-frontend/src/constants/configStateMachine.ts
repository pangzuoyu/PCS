/**
 * 治理面（**配置资产** + **项目模板**）的状态机 / 错误码 —— **唯一真相源**。
 *
 * ⚠️ `configStateMachine.json` 是**后端生成**的
 * （`pcs-backend/app/services/config_contract.py` ⇒ 由
 * `pcs-backend/tests/architecture/test_frontend_config_contract.py` 逐条比对）
 * ⇒ ⇒ ⇒ **不许手抄**。
 *
 * ⚠️ **为什么**：批 F 的评审**实测抄错四处**（401 域码 · CATEGORY_2 双段签 ·
 * 错误信封四件套 · `obsolete` 的三个来源态）⇒ ⇒ ⇒ 手抄的后端**必然**会漂
 * ⇒ ⇒ ⇒ dev 里「能点」而生产 409 ⇒ ⇒ ⇒ 缺陷**只在浏览器回归里才显形**。
 *
 * ⚠️ **形状照 `src/constants/equipmentStatus.json`**（TODO-239 的先例）：
 * **后端生成 → 前端入库 → 后端 pytest 逐条比对** ⇒ ⇒ ⇒ 漂移即红。
 */
import raw from './configStateMachine.json';

/** 快照的形状（与后端 `config_state_machine_contract()` 一致）。 */
interface ConfigStateMachineSnapshot {
  transitions: Record<string, string[]>;
  targets: Record<string, string>;
  double_signoff_categories: string[];
  error_codes: Record<string, string>;
  category_subtypes: Record<string, string[]>;
}

const snapshot = raw as ConfigStateMachineSnapshot;

/**
 * 前端**有入口**的流转动作（= 后端动作里挑出「有端点」的那些）。
 *
 * ⚠️ 后端 `PENDING` 还允许 `REJECT`（→ DRAFT）⇒ ⇒ ⇒ 但**没有**对应端点
 * （`/config/assets/{id}/reject` 不存在）⇒ ⇒ ⇒ 不在前端露出。
 */
export const CONFIG_UI_ACTIONS = ['submit', 'approve', 'publish', 'obsolete'] as const;

export type ConfigFlowAction = (typeof CONFIG_UI_ACTIONS)[number];

/** 状态 → 允许的动作（**后端枚举值·大写**）。 */
export const CONFIG_TRANSITIONS: Readonly<Record<string, readonly string[]>> =
  snapshot.transitions;

/** 动作（枚举值·大写）→ 目标状态。 */
export const CONFIG_ACTION_TARGET: Readonly<Record<string, string>> = snapshot.targets;

/** 要**两次**审批的类别（后端 `DOUBLE_SIGNOFF_CATEGORIES`）。 */
export const CONFIG_DOUBLE_SIGNOFF_CATEGORIES: ReadonlySet<string> = new Set(
  snapshot.double_signoff_categories,
);

/** 治理面用到的错误码（槽位 → 后端真正的码）。 */
export const CONFIG_ERROR_CODES: Readonly<Record<string, string>> = snapshot.error_codes;

/**
 * 类别 → 该类别**真正用到的**子类（**AST 派生**的后端真身）。
 *
 * ⚠️ **不在表里的类别 ⇒ 不细分**（`asset_subtype` 必须是 `null`）——
 * 例如 `CATEGORY_6`（复用设备库）后端**不写** `asset_subtype`。
 */
export const CONFIG_CATEGORY_SUBTYPES: Readonly<Record<string, readonly string[]>> =
  snapshot.category_subtypes;

/**
 * 某个 (类别, 子类) 组合**后端认不认**。
 *
 * ⚠️ 类别在表里 ⇒ 子类必须在该类别的集合里；类别不在表里 ⇒ 子类必须是 `null`。
 */
export function isCategorySubtypeValid(category: string, subtype: string | null): boolean {
  const allowed = CONFIG_CATEGORY_SUBTYPES[category];
  if (!allowed) return subtype === null;
  return subtype !== null && allowed.includes(subtype);
}

/**
 * 某个状态**可点**的动作（= 后端转移表 ∩ 前端有端点的动作）。
 *
 * ⚠️ 顺序 = `CONFIG_UI_ACTIONS` 的顺序（⇒ 按钮顺序稳定）。
 */
export function allowedActions(status: string): ConfigFlowAction[] {
  const allowed = CONFIG_TRANSITIONS[status] ?? [];
  return CONFIG_UI_ACTIONS.filter((a) => allowed.includes(a.toUpperCase()));
}

/** 某个动作是否在某个状态被后端允许。 */
export function isActionAllowed(status: string, action: string): boolean {
  return (CONFIG_TRANSITIONS[status] ?? []).includes(action.toUpperCase());
}

/**
 * 动作 → 目标状态（**后端语义**：`submit→PENDING` 等）。
 *
 * ⚠️ `approve` 的**许可**不在这张表里（后端 `approve` 走 `record_approval`
 * ⇒ **不查** TRANSITIONS）⇒ ⇒ ⇒ 这里给的是**结果**，不是**许可**。
 */
export function targetOf(action: string): string | undefined {
  return CONFIG_ACTION_TARGET[action.toUpperCase()];
}
