/**
 * `dataIndex` 的编译期闸（2026-10-19，TODO-041）。
 *
 * ## 要防的失效形态
 *
 * bug-180：管道等级页在生产上整页空白。根因不是断言写错，是
 * `PipeClassListPage` 的列定义读 `dataIndex: 'pipe_class_id'`（手写类型的
 * 字段名），而契约 `PipeClassResponse` 里是 `class_id`。**整列在生产上是空的。**
 *
 * 而这个洞的类型层面成因是：antd 把 `ColumnType<T>['dataIndex']` 定成
 * `string | string[]` —— **不是 `keyof T`**。于是
 * ```ts
 * const columns: ColumnsType<PipeClass> = [{ dataIndex: 'pipe_class_id' }]
 * ```
 * **完全通过类型检查**，而 6 条组件测试全绿（fixture 与被测对象共用同一份
 * 手写类型，互相验证、互不设防）。
 *
 * ⇒ 属性访问（`row.class_name`）是**抓得住**的，`dataIndex` 抓不住 ——
 * 而没有 `render` 的列，值的唯一来源就是 `dataIndex`。
 *
 * ## 为什么用「深 key 路径」而不是只收 `keyof T`
 *
 * antd 支持 `dataIndex: ['result', 'relief_scenario']` 这样的嵌套路径
 * （本仓 `PsvComputePage` 有 4 处）。只用 `keyof T` 会把那 4 处全打红，
 * 于是人很自然地去加 `as` —— 而 `as` 就是把闸拆掉。
 *
 * `DeepKeys<T>` 递归收集整棵树的 key，数组形式要求**每一段都是树中某层的 key**。
 * 它抓不住「段间路径不存在」（`['result','orifice','nope']` 会过，因为 `nope`
 * 若在别层出现过），但能抓住真正的书写错误 —— 而那才是 bug-180 的形态。
 * 已用探针实测：`dataIndex: 'nope'` 与 `['result','nope']` 都红。
 *
 * ## 为什么不写 `readonly`
 *
 * antd 的 `dataIndex` 是**可变**数组（`string[]`）。写成 `readonly DeepKeys<T>[]`
 * 会让 `StrictColumns<T>` 不再可赋值给 `ColumnsType<T>`，`Table` 直接报错 ——
 * 那是把闸变成了障碍，人就会去绕它。可赋值性是这套设计的前提，不是巧合。
 *
 * ## ⚠️ 嵌套路径必须走 `path()`（2026-12-05 · TODO-045 收口）
 *
 * ⚠️ **实测发现（TODO-045 收口时）**：仓里**全部 8 处**嵌套 `dataIndex`
 * （`PsvComputePage` 4 处 + `StreamLineageTab` 4 处）**压根不在本闸的覆盖范围内**
 * —— 那两个文件**没用** `StrictColumns` ⇒ ⇒ ⇒ 它们的 `dataIndex` 是
 * antd 的 `string | string[]` ⇒ ⇒ ⇒ **写错一个段名完全静默**
 * ⇒ ⇒ ⇒ 而那正是 bug-180 的形态（**整列在生产上是空的**）。
 *
 * ⇒ ⇒ ⇒ 两件事一起做（缺一件都不成立）：
 * ① **覆盖**：那两个文件的列数组改用 `StrictColumns<T>`；
 * ② **形状**：`dataIndex` 的数组形式**不再接受裸数组** ⇒ 只有
 *    `path()` 的产物（带**路径证明**）才合法 ⇒ ⇒ ⇒ 裸数组
 *    `['entry','typo']` / `['mid','name']`（段间路径不存在）**都红**。
 *
 * ⇒ ⇒ ⇒ `path()` 内部**必须真的是逐层 `keyof` 推导**（**不许 `as`**）——
 * 那才是「洞从闸挪进 helper」的失败形态。
 */
import type { ColumnType } from 'antd/es/table';

/**
 * 递归收集 T 的所有层级的 key（含嵌套对象）。
 *
 * ⚠️ **`string extends keyof T` 那一支不能省**（2026-10-19，加它之前闸是失效的）。
 *
 * 契约类型里几乎每张表都有 JSONB 列，openapi-typescript 把它们生成为
 * `{ [key: string]: number }` 之类的**索引签名类型**。而索引签名类型的
 * `keyof` 是 `string | number` —— 递归进去之后并集里就混进了一个 `string`，
 * 于是 `DeepKeys<T>` **塌成 `string`，任何 dataIndex 都合法**。
 *
 * 实测：`PipeClassResponse.allowable_stress_json` 一个字段就足以让
 * `dataIndex: 'pipe_class_id'`（bug-180 的形态）通过类型检查。
 *
 * ⇒ 索引签名容器**不贡献任何 key**（`never`）。代价：无法对 JSONB 列的
 * 子键做路径检查（`['allowable_stress_json', '250']` 会红）—— 那本来就不该
 * 出现在表格 dataIndex 里，需要时用 `render` 显式取。
 *
 * ⚠️⚠️ **数组也当叶子**（2026-11-19 · P10-C · T2 暴露）：
 *
 * `keyof string[]` = `number | "length" | "push" | "map" | … | [Symbol.iterator]`
 * ⇒ ⇒ 递归进**数组**字段 ⇒ ⇒ `DeepKeys<T>` 里混进 `number`、一堆数组方法名
 * ⇒ ⇒ **还有 `unique symbol`** ⇒ ⇒
 * ⇒ ⇒ ① 闸**失效**（`dataIndex: 'push'` 居然合法）；
 * ⇒ ⇒ ② 更糟：`StrictColumn<T>` **不再可赋值给** antd 的 `ColumnType<T>`
 * （`dataIndex` 的类型对不上）⇒ ⇒ 用 `StrictColumns` 的页面**编译不过**。
 *
 * ⇒ ⇒ 数组**不贡献任何 key**（`never`）⇒ ⇒ 数组字段的**字段名本身**
 * 仍可用（`keyof T` 那一支管着）⇒ ⇒ 只是不递归进它的下标与方法名。
 *
 * 实测触发者：`PipeLineListRow.cleaning_method`（`string[]`）。
 */
export type DeepKeys<T> = T extends readonly unknown[]
  ? never
  : T extends object
    ? string extends keyof T
      ? never
      : keyof T | { [K in keyof T]-?: DeepKeys<T[K]> }[keyof T]
    : never;

/** `dataIndex` 收窄到「行类型的 key 或由 key 组成的路径」的列定义。 */
export type StrictColumn<T> = Omit<ColumnType<T>, 'dataIndex'> & {
  // ⚠️ **数组形式不再接受裸数组**（2026-12-05 · TODO-045）——
  //    `[DeepKeys<T>]` = **单元素**数组（antd 也支持）·
  //    `PathTupleOf<T>` = `path()` 的产物（**带路径证明**）·
  //    ⇒ ⇒ ⇒ 裸数组 `['entry','typo']`（写错）**与**
  //    ⇒ ⇒ ⇒ `['mid','name']`（**段间路径不存在**）**都红**。
  //    ⇒ ⇒ ⇒ 旧边界（数组形式只校验「每段都是某层的 key」）**到此关闭**。
  dataIndex?: DeepKeys<T> | [DeepKeys<T>] | PathTupleOf<T>;
};

/**
 * 「路径证明」的**标记**（`unique symbol` ⇒ 外部造不出来）。
 *
 * ⚠️ 标记里放的是**行类型 T** ⇒ ⇒ ⇒ `path()` 拿到的对象类型与**列的行类型**
 * 必须**兼容** ⇒ ⇒ ⇒ 「拿错对象去 path()」会被**类型系统**挡住
 * ⇒ ⇒ ⇒ ⇒ 而不是靠「调用方记得传对」。
 */
declare const PATH_BRAND: unique symbol;

/**
 * `path()` 的产物：**可变**元组 + 路径标记（仍可赋值给 antd 的 `string[]`）。
 *
 * ⚠️ **为什么标记里带 `T`**：见上面 `PATH_BRAND` 的说明 ⇒ ⇒ ⇒ 跨类型错配会红。
 * ⚠️ **为什么是 `string[]` 而不是 `readonly string[]`**：antd 的 `dataIndex`
 * 是**可变**数组 ⇒ 写成 readonly 会让 `StrictColumns<T>` 不再可赋值给
 * `ColumnsType<T>` ⇒ ⇒ ⇒ 闸变成障碍 ⇒ ⇒ ⇒ 人就会去绕它（见文件头「为什么不写 readonly」）。
 */
export type PathTupleOf<T> = { readonly [PATH_BRAND]: T } & string[];

/**
 * 构造「**真的存在**」的嵌套路径（**逐层 `keyof` 推导**）。
 *
 * ## 为什么需要它（TODO-045）
 *
 * `DeepKeys<T>[]` 只能校验「每一段都是树中某层的 key」⇒ ⇒ ⇒
 * 「段名合法但**路径不存在**」抓不住（`['mid','name']` 会过）⇒ ⇒ ⇒
 * 而那正是 TODO-045 记的**已知边界**。
 *
 * ## 它怎么把边界关掉
 *
 * 每一段的约束**依赖前一段的类型**：
 * `K2 extends keyof NonNullable<T[K1]>` ⇒ ⇒ ⇒
 * `path(r, 'mid', 'name')` ⇒ `name` 必须 ∈ `keyof T['mid']`
 * ⇒ ⇒ ⇒ 段间路径不存在 ⇒ **类型错误** ✔。
 *
 * ⚠️ **helper 内部不许有 `as`** —— 那只是把洞从闸挪进 helper。
 * 本实现**没有任何** `as`（探针实测：4 个反例全部红）。
 */
export function path<T, K1 extends keyof T & string>(
  obj: T,
  k1: K1,
): [K1] & { readonly [PATH_BRAND]: T };
export function path<
  T,
  K1 extends keyof T & string,
  K2 extends keyof NonNullable<T[K1]> & string,
>(
  obj: T,
  k1: K1,
  k2: K2,
): [K1, K2] & { readonly [PATH_BRAND]: T };
export function path<
  T,
  K1 extends keyof T & string,
  K2 extends keyof NonNullable<T[K1]> & string,
  K3 extends keyof NonNullable<NonNullable<T[K1]>[K2]> & string,
>(
  obj: T,
  k1: K1,
  k2: K2,
  k3: K3,
): [K1, K2, K3] & { readonly [PATH_BRAND]: T };
export function path(_obj: unknown, ...keys: string[]): string[] {
  return keys;
}

/**
 * 列定义数组。**可赋值给 antd 的 `ColumnsType<T>`**，所以
 * `<Table<T> columns={cols} />` 照常工作 —— 换这个类型不需要改任何调用处。
 */
export type StrictColumns<T> = StrictColumn<T>[];

/**
 * 便于在页面里写 `strictColumns<Foo>([...])` 的形式（不写泛型参数时
 * 由实参推断 T）。
 *
 * 本仓页面一律用 `const columns: StrictColumns<Row> = [...]` 的显式形式，
 * 因为**泛型必须显式写出**才能在列数组里引用行类型的成员 ——
 * `columns.map(c => c.dataIndex)` 这类写法在推断出来的 T 上拿不到精确类型。
 */
export function strictColumns<T>(cols: StrictColumns<T>): StrictColumns<T> {
  return cols;
}
