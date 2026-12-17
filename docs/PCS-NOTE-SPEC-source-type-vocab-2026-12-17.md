# PCS-NOTE — `streams.source_type` 的**值域**以代码为准（13 值）（2026-12-17 · 裁决 A4）

> **日期**: 2026-12-17
> **触发**: `TODOS.md` **TODO-288**（`spec/` 里 `source_type` 的词表值域与代码的 13 值长期不一致）
> · 裁决 `docs/ce-decisions/2026-12-17-open-item-rulings.md` **A4**（**人裁** 2026-12-17）
> · 实施计划 `docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md` Task 5
> **代码载体**: `pcs-backend/app/core/enums.py::StreamSourceType`（**唯一真相源**）
> **影响范围**: `streams.source_type`（`String(30)`）· `stream_state_points.source_type`
> （**同一份词表** · `ck_stream_state_points_source_type`）· **零行为变化**（代码一个字不动）
> **状态**: ✅ SPEC 修订**登记**完成（`spec/` 原件**未改** ⇒ 改法见 §4 ⇒ 留待 SPEC 修订批机械应用）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

`spec/` 里的 `source_type` 值域写的是 **3~4 个**（`MANUAL_ENTRY` / `COMMON_DB` /
`CALCULATED` / `ASSUMED` / `EXTERNAL_INPUT`）⇒ ⇒ ⇒ 而**代码里根本不存在这 4 个值**
⇒ ⇒ ⇒ **以代码为准**（13 值）⇒ ⇒ ⇒ 零行为变化、不迁存量。

## 1. SPEC 原件说（**待改处 · 3 处 · 精确到行**）

| # | 文件 | 行 | 现在写的 |
|---|---|---|---|
| ① | `spec/PCS-DICT-005：Streams组成与物性子结构字典.md` | **559** | `source_type` **enum** `MANUAL_ENTRY / COMMON_DB / CALCULATED` |
| ② | `spec/PCS-DICT-009.md`（PSV/安全阀数据表字典） | **22–27**（§1.3 颜色/来源标记约定） | 颜色图例的「PCS source_type」列 = `MANUAL_ENTRY`（🟢）/ `CALCULATED`（🔵）/ `ASSUMED`（🔴）/ `EXTERNAL_INPUT`（🩷）/ `CALCULATED`（⚪） |
| ③ | `spec/工艺专用综合计算软件——合并数据字典.md` | **149 · 185** | `source_type` enum `SIM_IMPORT/MANUAL/LAB/FLASH_CALCULATED/DEVICE_CALCULATED` ⇒ **值都对**，但**只列了 13 里的 5 个**（**漏列**而非**写错**） |

⚠️ **③ 是「漏列」不是「写错」** ⇒ ⇒ ⇒ 改它 = 补全，**不涉及语义变更**。

## 2. 代码真值（`app/core/enums.py::StreamSourceType` · **13 值**）

| 组 | 值 |
|---|---|
| 人工/导入来源（3） | `SIM_IMPORT` · `MANUAL` · `LAB` |
| 设备计算出口流（10） | `FLASH_CALCULATED` · `PIPE_CALCULATED` · `PUMP_CALCULATED` · `PIPE_NET_CALCULATED` · `VESSEL_CALCULATED` · `SEP_EQUIP_CALCULATED` · `PSV_CALCULATED` · `HEAT_CALCULATED` · `RESTRICTION_CALCULATED` · `DEVICE_CALCULATED` |

⚠️ **拼写已于 2026-12-12 统一**（`MANUAL_ENTRY` → `MANUAL` · `LAB_REPORT` → `LAB`，
**成员名与值同时改** · 迁移 `p10_017` 回填 · 前后端同批上线）
⇒ ⇒ ⇒ 登记见 `docs/PCS-NOTE-SPEC-source-type-vocab-rename-2026-12-12.md`
⇒ ⇒ ⇒ **本 NOTE 只管「值域」，不管「拼写」**（两件事不要混）。

## 3. 差异原因（**为什么不是反过来改代码**）

- `COMMON_DB` —— **没人定义过它是什么来源** ⇒ ⇒ ⇒ 代码不收它是对的
  （若以 SPEC 为准 ⇒ 词表里会多一个**永远没人填**的值 ⇒ 与 `TODO-301` 同族的「死词表」）。
- `CALCULATED` / `ASSUMED` / `EXTERNAL_INPUT` —— 它们描述的是「**数据来源性质**」
  （人工输入 / 假设值 / 专业填写），而 `source_type` 描述的是「**数据怎么算出来的**」
  ⇒ ⇒ ⇒ **不是同一个维度** ⇒ ⇒ ⇒ 塞进同一列就是**两套语义混一列**。
- 代码里 10 个 `*_CALCULATED` 出口流由 `app/services/outlet_stream.py` 产出
  ⇒ ⇒ ⇒ 契约 description **历史上只列了 5 个**（漏了 10 个里的其余）⇒ ⇒ ⇒
  「照 description 收窄枚举」会把 13 个合法值砍成 3 个 ⇒ ⇒ ⇒ 这正是**词表不许只写在散文里**的原因。

## 4. 生效范围 + **待改处的确切改法**（SPEC 修订批机械应用）

⚠️ **本批不改 `spec/` 原件**（计划 Global Constraints）⇒ ⇒ ⇒ 以下是**改法**，
由 SPEC 修订批逐条应用（届时**两份数据字典一起升版**：`PCS-DICT-005` · `PCS-DICT-009`）：

| # | 改成 |
|---|---|
| ① | `source_type` **enum** = 上面 13 值（**全列**，别再列 5 个） |
| ② | §1.3 颜色图例的「PCS source_type」列：🟢 → `MANUAL`（其余 4 色的**来源性质**改用**文字**表达，如「自动计算」/「待确认」/「专业填写」⇒ ⇒ ⇒ **不硬塞进 `source_type`**）|
| ③ | 两行 enum 补全为 13 值 |

## 5. 不许动的东西（**边界**）

- **`checklist.source_type` 是另一套词表**（`LAB_REPORT` 是它的合法值）
  ⇒ ⇒ ⇒ **一个字都不许动**（见 `StreamSourceType` 的 docstring 末段）。
- `streams.source`（**录入通道** 4 态：`MANUAL` / `SIM_IMPORT` / `LAB` / `EXCEL`）
  与 `source_type`（产出方式 13 态）**语义正交** ⇒ ⇒ ⇒ **不合并**。
- **零行为变化**：代码、契约、数据库**全不动**（`streams.source_type` 是 `String(30)`）
  ⇒ ⇒ ⇒ 不需要迁移。
- ⚠️ **数据库这一侧已经在拦**：两列上都有 **CHECK 约束**
  （`ck_streams_source_type` · `ck_stream_state_points_source_type`）
  ⇒ ⇒ ⇒ 取值**由枚举生成**（不是第二份手写清单）⇒ ⇒ ⇒
  **写 `COMMON_DB` / `ASSUMED` 这类值会被 DB 直接拒** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 「以 SPEC 为准」在**数据库层面就已经不成立** ⇒ ⇒ ⇒ 本裁决只是把**文档**追平。
- ⚠️ **`stream_state_points.source_type` 用的是同一份词表**（bug-2368 的教训：
  `p10_017` 回填时漏了第二张表 ⇒ 补了 `p10_019`）⇒ ⇒ ⇒ 本 NOTE 的 13 值**两张表都适用**。

## 6. 残留（登记 ⇒ 不在本批闭）

- `spec/` 三处的**实际改字 + 两份数据字典升版** ⇒ ⇒ ⇒ 属 **SPEC 修订批**
  （与 `TODO-283①` 的「spec/ 原件改名留待 SPEC 修订批」同族处理）。
  ⇒ ⇒ ⇒ **本文 + §4 的改法** = 口径已定 ⇒ ⇒ ⇒ 「以哪个为准」**不再有歧义** ✓
  ⇒ ⇒ ⇒ 台账 `TODO-288` 记为**部分闭**（口径闭 · 字面修订留批）。
