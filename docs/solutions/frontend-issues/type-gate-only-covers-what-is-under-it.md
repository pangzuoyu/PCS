---
module: pcs-frontend 的 dataIndex 编译期闸（src/types/strictColumns.ts）
date: 2026-12-05
problem_type: frontend_issue
component: frontend / typescript
severity: medium
symptoms:
  - "**8 处嵌套 `dataIndex`**（`PsvComputePage` 4 处 + `StreamLineageTab` 4 处）**压根不在编译期闸的覆盖范围内** ⇒ ⇒ ⇒ 写错一个段名**完全静默**"
  - "后果与 bug-180 **同形**：**整列在生产上是空的**（`dataIndex` 指向不存在的字段 ⇒ antd 渲染空）"
  - "⚠️ **没有任何测试会红**：那 8 处在闸外 ⇒ 类型错、组件测试、浏览器回归**都绿**"
  - "闸本身**没坏** —— 坏的是**覆盖面**（闸只管「已经在闸下的列」）"
root_cause: type_gate_covers_only_what_is_under_it
resolution_type: test_and_source_fix
framework_version: TypeScript 5.x / React 18 / antd 5.20
related_components:
  - frontend
  - typescript
tags:
  - silent-drift
  - false-green
  - type-gate
  - coverage
  - dataIndex
---

# 类型闸只管「**已经在闸下**的东西」⇒ ⇒ ⇒ 覆盖面要**另有一条**闸

## 1. 现象

`StrictColumns<T>`（`src/types/strictColumns.ts`）把 `dataIndex` 收窄到
「行类型的 key」⇒ ⇒ ⇒ **拼错的字段名**编译期就红（bug-180 的形态）✔。

⚠️ **但实测发现**：全仓**全部 8 处嵌套 `dataIndex`** 所在的两个文件
（`PsvComputePage` · `StreamLineageTab`）**根本没用** `StrictColumns`
⇒ ⇒ ⇒ 它们的 `dataIndex` 是 antd 的 `string | string[]`
⇒ ⇒ ⇒ ⇒ **闸管不到它们** ⇒ ⇒ ⇒ ⇒ 写错一个段名**完全静默**。

⇒ ⇒ ⇒ 这不是「闸写错了」，是「**闸没覆盖到**」——
⇒ ⇒ ⇒ **一个类型闸只能约束已经套上它的类型**。

## 2. 为什么 antd 自己的类型也救不了（**探针实测**）

antd v5 的 `DataIndex<T>` 里有这一支：

```ts
(SpecialString<T> | number)[]      // ⇒ 任意 string[] 都合法
```

⇒ ⇒ ⇒ `ColumnsType<Row>` 里的 `['mid','name']`（**段间路径不存在**）**照样过**
⇒ ⇒ ⇒ ⇒ **antd 的类型不是「闸」** ⇒ ⇒ ⇒ 想要闸 ⇒ ⇒ ⇒ **必须自己写**。

⚠️ 但 `StrictColumns` 的数组形式（`DeepKeys<T>[]`）也**只校验「每段都是某层的 key」**
⇒ ⇒ ⇒ 「段名合法但**路径不存在**」抓不住 ⇒ ⇒ ⇒ ⇒ **这就是 TODO-045 记的已知边界**。

## 3. 修法（三件一起，缺一件都不成立）

### ① `path()`：**逐层 `keyof` 推导**的路径构造器

```ts
export function path<
  T,
  K1 extends keyof T & string,
  K2 extends keyof NonNullable<T[K1]> & string,   // ← 依赖前一段的类型
>(obj: T, k1: K1, k2: K2): [K1, K2] & { readonly [PATH_BRAND]: T };
```

⇒ ⇒ ⇒ `path(r, 'mid', 'name')` ⇒ `name` 必须 ∈ `keyof T['mid']`
⇒ ⇒ ⇒ **段间路径不存在 ⇒ 类型错误** ✔。

⚠️ **helper 内部不许有 `as`** —— 那只是把洞从闸挪进 helper
⇒ ⇒ ⇒ 本实现**零 `as`**（探针实测 4 个反例全部红）。

### ② `dataIndex` **不再接受裸数组**

```ts
dataIndex?: DeepKeys<T> | [DeepKeys<T>] | PathTupleOf<T>;
```

⇒ ⇒ ⇒ 裸数组 `['entry','typo']`（写错）**与** `['mid','name']`（路径不存在）
⇒ ⇒ ⇒ ⇒ **都红** ⇒ ⇒ ⇒ ⇒ **TODO-045 的已知边界到此关闭**。

⚠️ **标记里带 `T`**（不是 `unknown`）⇒ ⇒ ⇒ 「拿错对象去 `path()`」也会红。

### ③ **棘轮**：src/ 里不许有「裸的嵌套数组」`dataIndex`

⚠️ **这是最关键的一条** —— ①② 只对**已经在闸下**的列有效
⇒ ⇒ ⇒ 若没有 ③ ⇒ ⇒ ⇒ 下一个嵌套列又会**从闸外溜进来**
⇒ ⇒ ⇒ ⇒ **类型闸的覆盖面要另有一条闸**（本仓的
`tests/types/strictColumns.test.ts` 扫源码）。

## 4. 守卫（`tests/types/strictColumns.test.ts` · 15 例）

- 形状：合法单段 / 合法嵌套（走 `path()`）通过；
- **反向**：`path()` 拒「拼错的段」+ 拒「**段间路径不存在**」；
- **翻转**：原「已知边界：抓不住」那条用例**保留但翻转**
  （TODO-045 要求「别当重复而删掉」⇒ 保留 + 写明为什么翻转）；
- **棘轮**：src/ 里没有裸的嵌套数组 `dataIndex`
  ⇒ ⚠️ 扫描前**先剥注释**（否则本闸 docstring 里的**示例**会被当成真用法）。

⇒ ⇒ ⇒ **变异验证 3 处**：把 `dataIndex` 退回宽松形式 ⇒ tsc 红 ·
放松 `path()` 的逐层约束 ⇒ tsc 红（`@ts-expect-error` 变成未使用）·
把生产站点退回裸数组 ⇒ tsc 红 **且** 棘轮红。

## 5. 泛化（下次遇到同类闸）

1. **先问覆盖面**：类型闸只管**已经套上它的类型** ⇒ ⇒ ⇒ **覆盖面要另测**
   （本仓的形状：源码扫描棘轮）。
2. **闸的强度 vs 闸的覆盖**：两者**独立** ⇒ ⇒ ⇒ 「闸写得更严」**不能**替代
   「把漏在外面的列纳进来」。
3. **反例要选「闸宣称能抓、实际抓不住」的那种** ⇒ ⇒ ⇒ 本批用的是
   「段名合法但路径不存在」（**旧闸放行 / 新闸拒绝**）⇒ ⇒ ⇒ 翻转它才证明闸真的变强。
