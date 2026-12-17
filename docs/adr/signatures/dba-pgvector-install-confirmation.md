# DBA 执行确认：pgvector 扩展已装（宿主机 apt 集群 18-main · 两库 + 车道实例）

> **对应请求**：`docs/adr/signatures/dba-pgvector-install-request.md`
> · **确认日期**：2026-12-17
> · **关联**：裁决 A8（只落机制、维度后定）· 实施计划 Task 6（`TODO-147`）

---

## 一、实测结果（2026-12-17）

| 库 | 实例 | 扩展 | 版本 | 证据 |
|---|---|---|---|---|
| `pcs`（开发库） | 宿主机 apt 集群 `18-main` · 5432 | ✅ 已装 | **0.8.1** | `select extname, extversion from pg_extension` ⇒ `('vector', '0.8.1')` |
| `pcs_test`（第二库） | 同集群 · 5432 | ✅ 已装 | **0.8.1** | 同上 ⇒ `('vector', '0.8.1')` |
| `pcs_pgtest`（PG/E2E 车道） | compose `pgvector/pgvector:pg18` · 5433 | ✅ 已装 | **1.0.0** | 容器内 `pg_extension` ⇒ `('vector', '1.0.0')` |
| `pcs_test`（pcs_test 车道） | 同上 · 5433 | ✅ 已装 | **1.0.0** | 同上 |

⚠️ **两个实例的扩展版本不同**（0.8.1 vs 1.0.0）⇒ ⇒ ⇒ **本仓用不到版本特性**
⇒ ⇒ ⇒ 列**不加 typmod** ⇒ ⇒ ⇒ 两版的 `vector` 行为一致 ⇒ ⇒ ⇒ **不阻塞**（登记在案）。

## 二、业务侧验证（PCS 侧执行 · 全绿）

| 检查 | 结果 |
|---|---|
| `alembic upgrade head`（`pcs`） | ✅ 到 `p10_028 (head)` |
| `alembic upgrade head`（`pcs_test` · **独立进程**） | ✅ 到 `p10_028 (head)` |
| `alembic check`（`pcs`） | ✅ exit **0**（`No new upgrade operations detected`）|
| `alembic check`（`pcs_test` · **独立进程**） | ✅ exit **0** |
| 直查 `document_chunks.embedding_vector` 的 `udt_name`（两库） | ✅ **`vector`**（不是 `USER-DEFINED`）|
| `downgrade p10_027` → `upgrade head` 环（`pcs`） | ✅ 通过（迁移可逆）|
| 临时列 `embedding_vector_tmp` 残留 | ✅ 0（升完就删）|

⚠️ `alembic check` 的输出里有一行
`Couldn't determine database type for column 'document_chunks.embedding_vector'`
⇒ ⇒ ⇒ 那是 alembic **不认识 PG 的 `vector` 类型**（它不是 PG 内置类型）
⇒ ⇒ ⇒ ⇒ 比较时两侧都「未知」⇒ ⇒ ⇒ **不产生假漂移** ✓
⇒ ⇒ ⇒ 但**同一类别的漂移（DB 是 `jsonb`、ORM 是 `vector`）仍会被报出来** ✓

## 三、三条车道（pgvector 落地后 · 全绿）

| 车道 | 入口 | 结果 |
|---|---|---|
| PG | `bash scripts/pytest_pg.sh` | ✅ **64 passed** |
| E2E | `bash scripts/pytest_e2e.sh` | ✅ **56 passed** |
| pcs_test | `bash scripts/pytest_pcs_test.sh` | ✅ **104 passed** |

⚠️ **PG 车道第一次跑是红的（19 条）** ⇒ ⇒ ⇒ 根因 **不是** 扩展没装
⇒ ⇒ ⇒ 是「隔离 schema 场景下 `vector` 解析不到」⇒ ⇒ ⇒
迁移改成**动态取扩展所在 schema**（`pg_extension.extnamespace`）⇒ ⇒ ⇒ DDL 写成
`<schema>.vector` ⇒ ⇒ ⇒ 与 `search_path` 无关 ✓（修法见迁移 docstring）

## 四、签字栏

| 角色 | 操作 | 日期 | 签字 |
|---|---|---|---|
| DBA / sudo | 2.1 安装 `postgresql-18-pgvector` | 2026-12-17 | ✅ 已完成（扩展 `0.8.1`） |
| DBA / superuser | 2.2 两库 `CREATE EXTENSION vector` | 2026-12-17 | ✅ 已完成（`pcs` / `pcs_test` 均 `0.8.1`） |
| 业务方（PCS） | 2.3 / 2.4 验证可用 | 2026-12-17 | ✅ 已完成 |
| 业务方（PCS） | 三、迁移 + `alembic check` + 直查列类型 | 2026-12-17 | ✅ 已完成 |

## 五、仍然要留给运维的（**每个新环境都要做**）

⚠️ **PG 扩展是 per-database 的** ⇒ ⇒ ⇒ 新环境 / 新库都要有
⇒ ⇒ ⇒ 判定 + 处置见 `docs/deploy-prerequisites.md`「**附 · pgvector 扩展**」
⇒ ⇒ ⇒ compose 侧首次初始化自动建（`docker/pgvector-init.sql`）
⇒ ⇒ ⇒ **已有卷**的实例要手工补建（命令在同一节里）。
