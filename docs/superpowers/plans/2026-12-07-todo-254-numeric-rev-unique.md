# 批 G —— TODO-254「`deliverable_versions` 的 rev 唯一性下沉到 DB」

## 一、实测基础（动手前量的）

| 项 | 实测 |
|---|---|
| 写点 | `DeliverableVersion(` 在 `app/` 里**只有 1 处**（`deliverable_service.py:680` `create_version_row`）|
| 调用方 | **只有 2 个**：`issue`（持 D 锁）· `create_change_notice`（本事务新建行 ⇒ 未提交 ⇒ 无交错）|
| rev 来源 | `_next_rev` = 已有版本**最大整数** + 1 ⇒ 纯数字、单调 ⇒ 同一交付物内天然不重 |
| DB 现状 | `deliverable_versions` **只有** PK + 普通索引 `ix_deliverable_versions_deliverable_id`（全量 schema 迁移 `dd47298c9c38` 建的）⇒ **无任何 rev 唯一约束** |
| 存量 | `pcs` / `pcs_test@5433` / `pcs_pgtest@5433` **各 0 行** ⇒ 建索引不会撞存量重复 |
| head | `p10_009` ⇒ 新迁移 `p10_010` |

## 二、约束形状：**只约束数字 rev**（部分唯一索引）

```sql
CREATE UNIQUE INDEX uq_deliverable_versions_numeric_rev
  ON deliverable_versions (deliverable_id, rev)
  WHERE rev ~ '^[0-9]+$';                 -- PG
-- SQLite：WHERE rev <> '' AND rev NOT GLOB '*[^0-9]*'
```

### 为什么**不能**用整串唯一约束 `(deliverable_id, rev)`

用户裁决 + **外部标准 REF-STD-0038《Revision Sequence Standard》**（Reference Organization）
两条独立理由：

1. **用户**：同一交付物内**字母 rev 可重复**（A1、A2 都能出现）⇒ ⇒ ⇒ 整串唯一会误伤合法业务。
2. **标准**：到 **Rev 0** 时，之前的 **A/B/C 会从 revision history 里删掉** ⇒ ⇒ ⇒ **删掉 A 之后可以再发一个新的 A** ⇒ ⇒ ⇒ 字母版在 DB 层面**允许重复**。
   ⇒ ⇒ ⇒ 推论（写进迁移 docstring）：若将来实现「trim 历史」，**绝不能删数字 rev**（删了就可能被复用）。

### 为什么**只**约束数字 rev 是对的

标准原文：**「Alpha revisions … for drawing/document development and numerical
revisions for finalized versions」** + as-built 一栏写着 **「One numerical rev higher
than last」** ⇒ ⇒ ⇒ **数字版在每个文件内严格 +1** ⇒ ⇒ ⇒ **「同一交付物的数字 rev 唯一」
是这份标准自己的不变量** ⇒ ⇒ ⇒ 部分唯一索引正是它的 DB 投影。

⇒ 复合 rev（标准的 `0A` / `1A` / `AR` / `0R`，用户的 `A1` / `A2`）**都含字母**
⇒ ⇒ ⇒ 谓词必须用 `^[0-9]+$`（**整串纯数字**）⇒ ⇒ ⇒ 不能用 `^[0-9]`（否则 "0A" 被误当数字）。

### 与 PCS 现状的对齐（这份标准此前在仓库里**零引用**）

- `version_purpose` 本来就照它建的：`ISSUED_FOR_DESIGN / PURCHASE / CONSTRUCTION / USE / BID` ↔ 标准的六种用途
- `deliverables.current_rev` 的列注释写着 **「A/B/0/1/AS-BUILT/X」** ↔ 标准的 rev 集合

## 三、做法

1. **迁移** `alembic/versions/p10_010_deliverable_versions_numeric_rev_unique.py`
   （`revision = "p10_010"` · `down_revision = "p10_009"`）
   - 先**查重并响亮失败**（照抄 p9_008 的 `RAISE EXCEPTION` 形状）⇒ ⇒ ⇒ **不许静默删业务数据**
   - 再 `CREATE UNIQUE INDEX IF NOT EXISTS`（幂等 ⇒ 过 `check_migration_idempotency.py`）
   - `downgrade()` = `DROP INDEX IF EXISTS`
2. **ORM** `app/models/deliverable.py::DeliverableVersion` 加 `__table_args__`
   ⇒ ⚠️ **必须同时给 `sqlite_where`**（照抄 `app/models/report.py:93` 的教训：
   只写 `postgresql_where` 时 SQLite 上生成的是**无谓词**的唯一索引 ⇒ 单测库比真库严
   ⇒ 造出「测试红、生产绿」的假故障）
   ⇒ ⚠️ 迁移与 ORM **必须同批**（漂移盲区 bug-137）
3. **滚 `pcs-backend/docs/schema_compact_orm.md`**（ORM 变了 ⇒ 必须滚）
   ⇒ ⚠️ 契约零变化 ⇒ **不滚** `openapi-baseline.json`
4. **三库各独立进程**：`alembic upgrade head` + `alembic check`（退出码 **255** 不是 1）
   ⇒ ⇒ ⇒ 且**直查库**确认索引存在 + revision 真的变了（alembic settings 是 pydantic 缓存实例 ⇒ 同进程换库**不生效**）
5. **测试**
   - `tests/alembic/test_p10_010_numeric_rev_unique.py`：ORM 声明 / 迁移文件形状 / 查重失败分支 / **字母 rev 放行**
   - 运行时用例（默认车道 SQLite 也生效）：**同交付物同数字 rev ⇒ IntegrityError** ·
     **同交付物同字母 rev ⇒ 允许** · 不同交付物同数字 rev ⇒ 允许
   - **变异自证**：把 ORM 的 `sqlite_where` 去掉 ⇒ 「字母 rev 放行」那条必须红；
     把谓词放宽成 `^[0-9]` ⇒ 「复合 rev 重复」那条必须红（**鉴别器**）
   - **真 PG 车道**（`tests/services/test_deliverable_versions_numeric_rev_unique_pg.py`）：
     ⚠️ SQLite 的 `GLOB` 谓词**只是** PG 那个正则的近似 ⇒ ⇒ ⇒ 「SQLite 上绿」
     **证明不了**「PG 上绿」⇒ ⇒ ⇒ 真 PG 上验三件只有真库能验的事：
     ① 数字 rev 重复**被拒** · ② 字母 / 复合 / 跨交付物**放行** ·
     ③ **两个连接并发**插同一个 `(deliverable_id, rev)` ⇒ **恰好一个成功**
     （这正是 `_next_rev`「先查后写」挡不住的窗口）
     ⇒ ⇒ ⇒ 另**直查 `pg_indexes`** 验索引**带谓词存在**（不信 ORM 的声明）
6. **闸门**：五条车道逐条列名 + 闸门全跑 · 台账闭 TODO-254 · QA 报告 · **不 push**

## 四、尚未解决的问题

1. **整串唯一约束被否 ⇒ TODO-254 的原始表述（「没有 `(deliverable_id, rev)` 唯一约束」）已不准确** ⇒ ⇒ ⇒ 闭 TODO 时**改写 What**，写明落的是「**数字 rev** 唯一」而非整串。
2. **PCS 无「X = Issued for Void / Cancellation」的版本产出**（标准的 X 栏）⇒ ⇒ ⇒ `cancel_change_notice` 现在只把 `sign_status` 置 `OBSOLETE`，不产生 X 版 ⇒ ⇒ ⇒ **登记为遗留，本批不做**。
3. **PCS 无字母版（A/B/C）产出者** ⇒ ⇒ ⇒ `_next_rev` 只出数字 ⇒ ⇒ ⇒ 开发阶段由 `version_purpose` 承载 ⇒ ⇒ ⇒ **登记为遗留，本批不做**。
4. ~~**`alembic check` 能否正确比对「带谓词的部分索引」**~~ ⇒ ⇒ ⇒ **已验：三库各独立进程 RC=0**（PG 谓词与 SQLite 谓词文本不同，但 `alembic check` 比的是**结构**不是文本）⇒ ⇒ ⇒ 且**直查库**确认索引带谓词存在。
5. **DB 兜底触发时 `issue` 会 500**（IntegrityError 未被映射）⇒ ⇒ ⇒ 当前 D 锁已挡住并发 issue ⇒ ⇒ ⇒ 真实并发不会撞上 ⇒ ⇒ ⇒ **本批不加 catch**（不可达路径不做防御）⇒ ⇒ ⇒ 登记为遗留。
6. **REF-STD-0038 在仓库里零引用** ⇒ ⇒ ⇒ 本批是它**第一次**进仓库（迁移 docstring 引用）⇒ ⇒ ⇒ 但**整份标准**（签署要求矩阵、Rev 0 删历史等）与 PCS 的差距**远大于本批** ⇒ ⇒ ⇒ **已登记三条**：TODO-255（无字母版产出者）· TODO-256（无 X=Void 版本产出）· TODO-257（全文差距未系统对齐）⇒ ⇒ ⇒ **不在工程批里顺手对齐**（那是改行为 ⇒ 须产品裁决）。
7. **新增遗留**：DB 兜底真被触发时 `issue` 会 **500**（IntegrityError 未映射）⇒ ⇒ ⇒ 当前 D 锁已挡住并发 `issue` ⇒ ⇒ ⇒ 真并发**撞不上** ⇒ ⇒ ⇒ 本批**不加 catch**（不可达路径不做防御）⇒ ⇒ ⇒ 登记进 TODO-254 的残余清单。
