---
module: pcs-backend · Alembic 迁移（词表改名一族）
date: 2026-12-14
problem_type: database_issue
component: migration
severity: high
symptoms:
  - "词表改名迁移 `p10_017` 应用成功 ⇒ `alembic check` exit 0 ⇒ **单测照绿**"
  - "但 `stream_state_points.source_type`（**同一份** `StreamSourceType` 词表）**没回填**"
  - "⇒ 存量旧拼写（`MANUAL_ENTRY` / `LAB_REPORT`）**写得进去** ⇒ ⇒ ⇒ 读的时候枚举校验失败 ⇒ ⇒ ⇒ **500（不是 422）**"
root_cause: vocab_change_migration_enumerated_columns_not_vocabulary
resolution_type: migration_and_audit
framework_version: SQLAlchemy 2.x / Alembic / PostgreSQL 18 / Pydantic v2
related_components:
  - migration
  - orm
  - api
tags:
  - vocabulary
  - enum
  - migration-gap
  - coverage-map
  - 500-not-422
---

# 词表改名的迁移必须按**词表**（不是按列）枚举落点

## 1. 缺陷形状

`p10_017_stream_source_vocab_rename.py`（`MANUAL_ENTRY`→`MANUAL` · `LAB_REPORT`→`LAB`）
改的列是：

- `streams.source_type`
- `audit_logs.resource_type`
- `record_comments.record_type`
- `data_lineage.record_type`

**漏了** `stream_state_points.source_type` —— 它用的是**同一份** `StreamSourceType`
（`app/schemas/stream.py::StreamStatePointBase.source_type` **必填** ⇒ Pydantic 按枚举校验
⇒ **响应模型也按枚举校验**）。

⇒ 漏掉的那一列：**没有回填，也没有 CHECK** ⇒ ⇒ ⇒ 旧拼写写得进去
⇒ ⇒ ⇒ 读的时候枚举校验失败 ⇒ ⇒ ⇒ **500（不是 422）**。

## 2. 为什么默认车道 + `alembic check` 都发现不了

| 手段 | 为什么漏 |
|---|---|
| 单测（内存 SQLite · 从 ORM metadata 建表） | 表是**新建**的 ⇒ **没有存量旧拼写** ⇒ 枚举校验永远过 |
| `alembic check`（exit 0） | 比的是 **ORM ↔ 当前 schema**；该列**既没回填也没 CHECK** ⇒ ORM 声明与 DB 现状**一致** ⇒ 出口 0 |
| 真库回放迁移 | 迁移**本身没错**（它该改的都改了）⇒ ⇒ 缺陷在**迁移的覆盖面**，不在迁移的执行 |

⇒ ⇒ ⇒ 真正的闸是**「这份词表还有谁在用」**这张**覆盖图**（人工/半自动枚举），
不是任何一条自动化命令。

## 3. 修法

**新开一条修订**（`p10_019_stream_state_points_source_vocab.py`）⇒ **不改** `p10_017`：

- `p10_017` **已在两个开发库上应用过** ⇒ ⇒ ⇒ 改它 ⇒ 已部署的库**重放**时行为变化
  ⇒ ⇒ ⇒ 与同批的 `p10_018` 同理 ⇒ ⇒ ⇒ **新开修订**。
- `p10_019` 做两件事：**回填旧拼写** + **按枚举装 CHECK**。

## 4. 可复用的做法

1. **先画覆盖图**：一份词表 ⇒ `grep` 出**所有**持它的列（ORM 属性 + DB 列）⇒ 列成表 ⇒ 逐个对照迁移。
2. **「必填 + 按枚举校验」的列** ⇒ 缺回填 ⇒ 存量数据在**读**时炸 ⇒ **写**路径的 422 挡不住 ⇒
   ⇒ ⇒ 症状是 **500** ⇒ 定位时先怀疑「读侧枚举校验」。
3. **改已应用过的迁移 ⇒ 一律新开修订**（本仓 `pcs` / `pcs_test` 两个库都在 `p10_019`）。
4. 校验手段：**逐库独立进程**跑 `alembic check`（退出码 **255** = 有漂移）+ **直查 `alembic_version`**
   ⇒ 别信单进程内改 `DATABASE_URL` 的结果。

## 5. 相关

- 缺陷记录：`.wolf/buglog.json` 的 `bug-2368`
- 迁移：`pcs-backend/alembic/versions/p10_017_stream_source_vocab_rename.py` · `p10_018_streams_source_check_from_enum.py` · `p10_019_stream_state_points_source_vocab.py`
- 同类工作流模式：`docs/solutions/workflow-patterns/enum-vocabulary-must-have-one-source.md`
