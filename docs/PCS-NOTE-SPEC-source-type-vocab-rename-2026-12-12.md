# PCS-NOTE — `streams.source_type` 词表拼写统一的 **SPEC 修订登记**（2026-12-12 · 清理计划 §1.1）

> **日期**: 2026-12-12（清理计划批 1 · §1.1）
> **触发**: `TODOS.md` TODO-105 / TODO-106 / TODO-107（三条合并闭）·
> `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` §1.1（工程评审裁决 **D3**）
> **决策文档**: `docs/adr/0054-stream-source-vs-source-type-vocabulary.md`（accepted）
> **代码载体**: 迁移 `pcs-backend/alembic/versions/p10_017_stream_source_vocab_rename.py` ·
> 枚举 `pcs-backend/app/core/enums.py::StreamSourceType`
> **影响范围**: `spec/` 下 4 份文档的 `source_type` 词表行 · `pcs-backend/app/schemas/checklist.py`
> （**不动**）
> **状态**: 已落代码并测试（批 1 · §1.1）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。

---

## 0. 一句话

`streams.source_type`（**产出方式** 13 值）里的 3 个人工/导入值里，有 **2 个拼写**
与 `streams.source`（**录入通道** 4 值）**不一致** ⇒ 本次**统一拼写**：

| 概念 | 改前（`source_type` 侧） | 改后 | `source` 侧（**不动**）|
|---|---|---|---|
| 手工录入 | `MANUAL_ENTRY` | **`MANUAL`** | `MANUAL` |
| 化验报告 | `LAB_REPORT` | **`LAB`** | `LAB` |
| 模拟导入 | `SIM_IMPORT` | `SIM_IMPORT`（**已同名**）| `SIM_IMPORT` |

⇒ **两列仍然正交**（`source` 答「入口」· `source_type` 答「产出」）⇒ **不合并**。

---

## 1. 已改的 SPEC 行（拼写统一 · 逐字改）

| 文件 | 行 | 改后 |
|---|---|---|
| `spec/工艺专用综合计算软件——合并数据字典.md` | `streams.source_type` 词表行 | `SIM_IMPORT/MANUAL/LAB/FLASH_CALCULATED/DEVICE_CALCULATED` |
| `spec/工艺专用综合计算软件——合并数据字典.md` | `piping_results.source_type` 词表行 | `SIM_IMPORT/MANUAL/FLASH_CALCULATED/DEVICE_CALCULATED` |
| `spec/工艺专用综合计算软件——合并数据字典.md` | `StreamStatePointSourceType` 枚举行 | `SIM_IMPORT, MANUAL, FLASH_CALCULATED, DEVICE_CALCULATED` |
| `spec/PCS-REQ-2026-002-SUP-008…md` | `import_source_type` 的 `DEFAULT` | `DEFAULT 'MANUAL'`（原 `'MANUAL_ENTRY'`）|
| `spec/工艺专用综合计算软件需求规格说明书 Web版 P3.md` | P3-OPEN-005 的现状陈述 | 「现有 `source_type` 复用 SIM_IMPORT/MANUAL」 |

---

## 2. **没改**的 SPEC 行（**另一套词表** · 一个字都不许动）

| 文件 | 行 | 为什么不动 |
|---|---|---|
| `pcs-backend/app/schemas/checklist.py:55` | `checklist.source_type` 的 description（`DESIGN_DOC`/**`LAB_REPORT`**/`VENDOR_DATA`/`ENGINEER_ASSUMPTION`）| ⚠️ **这是另一套词表** ⇒ `LAB_REPORT` 在那儿是**合法值** ⇒ 改名会**破坏契约** |
| `spec/PCS-DICT-005：Streams组成与物性子结构字典.md:560` | `source_type enum MANUAL_ENTRY / COMMON_DB / CALCULATED` | ⚠️ **这套词表与代码的 13 值本来就不一致**（`COMMON_DB` / `CALCULATED` 代码里**不存在**）⇒ 属**另一族失真**（见 §3）⇒ 顺手改 `MANUAL_ENTRY` 会让它**看起来更对**而其实仍然错 ⇒ **不动** |
| `spec/PCS-DICT-009.md:23` | 颜色/来源标记表的 `PCS source_type` 列（`MANUAL_ENTRY`/`CALCULATED`/`ASSUMED`/`EXTERNAL_INPUT`）| ⚠️ 同上 —— `psv_results` 的**颜色标记**词表，与 `streams.source_type` **不是**一回事 |

---

## 3. 登记的**剩余失真**（**不在本批范围** ⇒ 登记成新 TODO）

`spec/` 里 `source_type` 的**词表行**与代码的 **13 值**长期**不一致**
（`COMMON_DB` / `CALCULATED` / `ASSUMED` / `EXTERNAL_INPUT` 在代码里**都不存在**）
⇒ ⇒ ⇒ 这是「**同一概念多份定义**」的**另一族**（不是拼写问题，是**值域**问题）
⇒ ⇒ ⇒ 归 **`TODO-288`**（新登记）⇒ 本批**只统一拼写**，**不动值域**。

---

## 4. 上线口径

⚠️ **本次是**不兼容改名**（工程评审 **D13-C** 同族口径）⇒ 数据由迁移 `p10_017` 回填 ⇒
**后端与前端必须同批上线**（前端若还用旧键 ⇒ 契约层直接报错 ⇒ **不会静默写坏数据**）。

⚠️ **迁移步骤顺序不可换**：`DROP CONSTRAINT → UPDATE ×2 → ADD CONSTRAINT`
（PG 的 CHECK **即时校验** ⇒ 两侧都被夹死）⇒ 详见 **ADR-0054 决策 4**。
