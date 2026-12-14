# PCS-NOTE — `deliverables.deliverable_type` 词表统一的 **SPEC 修订登记**（2026-12-14 · 裁决实施批 A）

> **日期**: 2026-12-14
> **触发**: `TODOS.md` **TODO-291 #8**（`deliverable_type` 词表三处不一致）
> · 裁决 `docs/ce-decisions/2026-12-14-open-item-rulings.md`（**人裁** 2026-12-14）
> · 实施计划 `docs/superpowers/plans/2026-12-14-ruling-implementation-batch1.md` Task 1
> **代码载体**: 枚举 `pcs-backend/app/core/enums.py::DeliverableType` ·
> 迁移 `pcs-backend/alembic/versions/p10_021_deliverable_type_comment.py` ·
> 守卫 `pcs-backend/tests/test_deliverable_type_vocabulary.py`
> **影响范围**: `deliverable_type` 的**四处副本**（见 §1）· `spec/` 下 2 份文档的词表行
> **状态**: 已落代码并测试

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

`deliverable_type` 的词表曾有**四份互相不一致的副本** ⇒ ⇒ ⇒ 前端照描述理解、
后端按另一套存 ⇒ ⇒ ⇒ 「拼错 ⇒ 200 + 空列表 ⇒ 用户以为没有交付物」。

⇒ 裁决（**以代码为准**）：建**一份**权威词表（`DeliverableType` 枚举）⇒ ⇒ ⇒
其余副本**全部引用它** ⇒ ⇒ ⇒ 清单不再被抄第二遍。

---

## 1. 四份副本（改前 ⇒ 改后）

| # | 位置 | 改前 | 改后 |
|---|---|---|---|
| 1 | `app/models/deliverable.py` 列注释 | 抄出来的清单（含**笔误** `CALC_BOOK` · 漏 `EQUIP_DATASHEET`/`PURCHASE_LIST`）| 「取值词表见 `app.core.enums.DeliverableType`（唯一真相源）」|
| 2 | DB 里 `deliverables.deliverable_type` 列注释 | 同上（历史迁移 `dd47298c9c38` 写进去的）| 同上（迁移 `p10_021` 改）|
| 3 | `app/schemas/deliverable.py` 字段描述 | `CALCULATION_BOOK/`**`DRAWING`**`/CHANGE_NOTICE 等` | **由枚举派生**（12 值全列 · 无 `DRAWING`）|
| 4 | 代码实际写入 | `CALCULATION_BOOK` / `CHANGE_NOTICE` | **不动**（= 裁决基准）|

---

## 2. 权威词表（12 值 · **以代码为准**）

```
PIPE_LIST · EQUIP_LIST · CALCULATION_BOOK · PUMP_DATASHEET · PSV_DATASHEET ·
HEAT_DATASHEET · VESSEL_DATASHEET · EQUIP_DATASHEET · PURCHASE_LIST ·
UTIL_SUMMARY · CHANGE_NOTICE · CUSTOM_REPORT
```

---

## 3. 已登记的 SPEC 行**分歧**（**不改 `spec/` 原件**）

| 文件 | 行 | SPEC 写的 | 裁决 |
|---|---|---|---|
| `spec/工艺专用综合计算软件——合并数据字典.md` | 880（`DeliverableType` 行）| `CALC_BOOK` | ⇒ 代码为准 ⇒ **`CALCULATION_BOOK`**（**笔误修正**）|
| `spec/工艺专用综合计算软件需求规格说明书 Web版 P0.md` | 242 | `CALC_BOOK` · **漏** `EQUIP_DATASHEET`/`PURCHASE_LIST`·含 `CUSTOM_REPORT` | ⇒ 同上 ⇒ 补齐两值 |

⇒ ⚠️ **值域本身**（除笔误与漏项外）**与 SPEC 一致** ⇒ ⇒ ⇒ 本次**不是不兼容改名**
⇒ ⇒ ⇒ **不需要数据回填** ⇒ ⇒ ⇒ 前后端**可分别上线**。

---

## 4. **刻意不做**的两件事

| 不做 | 为什么 |
|---|---|
| **不做**入参校验（自由串 ⇒ 枚举参数 ⇒ 非法值 422）| ⇒ **TODO-291 #7**（另议）⇒ 词表刚统一、存量行值域未清 ⇒ ⇒ ⇒ **先统一，不收紧** ⇒ 否则历史行会突然 422 |
| **不加** `DRAWING` 到词表 | 它是**签署矩阵的 `doc_type`**（校审层级 spec），不是交付物类型 ⇒ 混进来会让「签哪一层」和「交付什么」两件事分不清 |

---

## 5. 上线口径

⚠️ **列注释是纯元数据**（`alembic check` **不比**注释 —— `alembic/env.py` 摘掉了
`alembic.autogenerate.comments` 插件 · 2026-10-07 用户裁决）⇒ ⇒ ⇒ 本次**无数据风险**、
**无回填**、**前后端可分别上线**。

⚠️ 但**必须**跑迁移 `p10_021`（否则 DB 里仍写着带笔误的旧清单 ⇒ 读 `psql \d deliverables`
的人会拿到**骗人的**词表）⇒ ⇒ ⇒ 两库各跑一次 `alembic upgrade head`（**独立进程**）。
