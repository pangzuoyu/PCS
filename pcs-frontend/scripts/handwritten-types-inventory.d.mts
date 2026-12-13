/**
 * `handwritten-types-inventory.mjs` 的类型声明（给 TS 侧用）。
 *
 * ⚠️ 逻辑在 `.mjs`（**node 直接跑**的 CLI 脚本）⇒ TS 读不了源码
 * （本仓 tsconfig 没开 `allowJs`）⇒ 这里手写一份**同名**声明。
 * ⚠️ 两边**必须同步**：改了 `.mjs` 的导出 ⇒ 同步改这里。
 */
export interface InventoryRow {
  /** 类型名（与生成 schema 同名才会进清单）。 */
  name: string;
  /** 手写声明的种类。 */
  kind: 'interface' | 'type';
  /** 定义文件（相对前端仓根）。 */
  file: string;
  /** 定义文件之外的引用次数 ⇒ 0 即「零消费方」。 */
  consumers: number;
  /** 三档判据（+ 已契约派生这一支）。 */
  tier: 'DEAD' | 'REEXPORT' | 'CONTRACT' | 'MANUAL';
  /** 判据的**具体原因**（人工核清单时看这个）。 */
  reason: string;
  /** 契约里该 schema 的字段数。 */
  contractFields: number;
  /** 手写侧的字段数（`type` 别名抽不出 ⇒ `null`）。 */
  handwrittenFields: number | null;
  /** 手写有、契约无的字段。 */
  unknownFields: string[];
  /** 粗分类对不上的字段。 */
  typeMismatches: string[];
}

export interface RatchetBaseline {
  /** 当前与契约同名的手写类型清单（**不许涨**）。 */
  names: string[];
  /** 每个名字当时的档位（用来抓「退化」）。 */
  tiers: Record<string, string>;
  [k: string]: unknown;
}

export interface RatchetResult {
  /** 必须红的问题。 */
  problems: string[];
  /** 只提示（基线可以更新了）的改进。 */
  hints: string[];
}

export declare const ROOT: string;
export declare function loadContract(): Record<string, unknown>;
export declare function deref(
  node: unknown,
  api: Record<string, unknown>,
  depth?: number,
): Record<string, unknown> | null;
export declare function schemaFields(
  api: Record<string, unknown>,
  name: string,
): { props: string[]; required: string[] } | null;
export declare function handwrittenTypes(): Map<
  string,
  { name: string; kind: string; file: string }
>;
export declare function consumerCount(
  name: string,
  defFile: string,
  files: string[],
): number;
export declare function handwrittenFields(
  file: string,
  kind: string,
  name: string,
): { fields: string[]; required: string[]; types: Record<string, string> } | null;
export declare function aliasBody(file: string, name: string): string | null;
export declare function isContractDerived(body: string | null): boolean;
export declare function typeKind(tsType: string): string;
export declare function contractTypeKind(
  api: Record<string, unknown>,
  schemaName: string,
  prop: string,
): string;
export declare function collectInventory(): InventoryRow[];
export declare function loadBaseline(): RatchetBaseline;
export declare function checkRatchet(
  rows: InventoryRow[],
  baseline: RatchetBaseline,
): RatchetResult;
