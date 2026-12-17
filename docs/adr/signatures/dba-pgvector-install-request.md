# DBA 执行请求：安装 pgvector 扩展（宿主机 apt 集群 18-main · 两库）

**请求人**：PCS 「完全清理」批 1 协调
**请求日期**：2026-12-17
**优先级**：P0（阻塞 批 1 Task 6 = `TODO-147` · pgvector 机制落地）
**关联**：裁决 `docs/ce-decisions/2026-12-17-open-item-rulings.md` A8（只落机制、维度后定）
· 实施计划 `docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md` Task 0.1 / Task 6
· 先例：`docs/adr/signatures/dba-btree-gist-install-request.md`

---

## 一、背景

`document_chunks.embedding_vector` 现为 `JSONB`（`app/models/system.py:225`），按裁决 A8 改为
pgvector 的 `vector` 类型 —— **不加 typmod**（维度后定 ⇒ 不锁维度）。

**⚠️ 迁移 `p10_028` 会「自己试一次」建扩展**：`CREATE EXTENSION IF NOT EXISTS vector`
⇒ ⇒ ⇒ **PG 的扩展是 per-database 的** ⇒ ⇒ ⇒ 「一个库装一次」**不覆盖**别的库
（scratch 库 / 将来新建的库）⇒ ⇒ ⇒ 所以迁移必须能自己建
⇒ ⇒ ⇒ **但那需要 superuser** ⇒ ⇒ ⇒ 业务用户 `pcs` 的 `rolsuper = false`
（2026-12-17 实测）⇒ ⇒ ⇒ **DBA 先建好 = 最省事**，否则：

- `alembic upgrade head` 在建扩展处**明确报错**（迁移把它翻译成指回本文的错误，不是静默跳过）；
- `uv run alembic check` 退出码 **255**（有漂移）⇒ 两库 `alembic check` 全红。

⇒ ⇒ ⇒ ⚠️ **已装时**，`CREATE EXTENSION IF NOT EXISTS` 对**非 superuser 也成功**
（PG 先判「已存在」再判权限 · 2026-12-17 实测）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 已按本文建好的两个库，迁移跑起来**不受影响** ✓

**已实测的事实**（2026-12-17）：

| 事实 | 值 |
|---|---|
| 宿主机集群 | apt 集群 `18/main`（`/usr/lib/postgresql/18/bin/postgres -D /var/lib/postgresql/18/main`）· 监听 **5432** |
| 开发库 | `pcs`（`.env` 的 `DATABASE_URL` ⇒ `localhost:5432/pcs`）⇒ **走宿主机集群** |
| 第二库 | `pcs_test`（同集群 · 5432）|
| PG/E2E 车道实例 | compose `postgres-pgtest`（`pgvector/pgvector:pg18` · **5433**）⇒ **不走宿主机** ⇒ **由镜像变更解决**（见 §五）|
| `pcs` 权限 | `rolsuper = false` ⇒ 建不了扩展 |
| `vector` 可用性 | ⚠️ **本文执行后 = 已装**（宿主机两库 `0.8.1` · 车道实例 `1.0.0`）⇒ ⇒ ⇒ 详见 `dba-pgvector-install-confirmation.md` |
| `document_chunks` 行数 | **0 行** ⇒ JSONB⇒vector **无数据风险**（但迁移仍走「临时列」保数据路径 ⇒ 见迁移 docstring） |

⚠️ 宿主机与 compose 的 `postgres` 服务**争 5432** ⇒ 实际生效的是**宿主机集群**
⇒ compose 里 `postgres` 服务的镜像变更只对「宿主机不在线」的新克隆有效 ⇒ **本请求针对宿主机**。

---

## 二、执行清单（请 DBA / 具备 sudo 权限者执行）

### 2.1 安装扩展包（宿主机 · sudo）

```bash
sudo apt-get install -y postgresql-18-pgvector
```

**预期**：`postgresql-18-pgvector` **候选版本 `0.8.1-2ubuntu0.1`**（2026-12-17 `apt-cache policy` 实测）
⇒ 安装后提供 `vector` 扩展的 control 文件。

### 2.2 在两库建扩展（以 postgres / superuser 执行）

```bash
psql -U postgres -d pcs      -c "CREATE EXTENSION IF NOT EXISTS vector;"
psql -U postgres -d pcs_test -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

**预期输出**（两库各 1 行）：
```
CREATE EXTENSION
```

### 2.3 验证扩展可用（业务用户视角 · 免 sudo）

```bash
psql -U pcs -h localhost -d pcs      -c "SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name='vector';"
psql -U pcs -h localhost -d pcs_test -c "SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name='vector';"
```

**预期输出**（两库各 1 行 · `installed_version` 非空）：
```
      name       | default_version | installed_version
-----------------+-----------------+-------------------
 vector          | 0.8.1           | 0.8.1
```

### 2.4 验证业务用户可使用该类型（免 sudo）

```bash
psql -U pcs -h localhost -d pcs -c "SELECT 'v'::vector IS NOT NULL AS ok;"
```

**预期输出**：
```
 ok
----
 t
```

---

## 三、DBA 执行完毕后，业务方可做的验证（由 PCS 侧执行）

```bash
cd pcs-backend
uv run alembic upgrade head          # 含 p10_028（列改 vector · 不加 typmod）
uv run alembic check                 # 期望 exit 0（**退出码是 255 = 有漂移**，不是 1）
```

**直查列类型**（两库各一次 · **一库一进程** ⇒ 绝不 `Config.set_main_option('sqlalchemy.url', …)`）：

```sql
SELECT column_name, udt_name
FROM information_schema.columns
WHERE table_name = 'document_chunks' AND column_name = 'embedding_vector';
```

**期望**：`udt_name = 'vector'`（⚠️ 不是 `USER-DEFINED` —— `vector` 是**已注册**的基类型）。

---

## 四、回退预案

| 情形 | 处置 |
|---|---|
| 2.1 装包失败（源里没有 `postgresql-18-pgvector`） | **停工交人**（不许用 `CREATE EXTENSION` 硬试）⇒ 批 1 Task 6 顺延，`TODO-147` 保持开着 |
| 2.2 建扩展失败（权限/已存在） | `already exists` 可忽略；其它报错 ⇒ 停下交人 |
| 需要**撤销**（迁移已上） | **顺序不可颠倒**：① 先把列改回 `JSONB`（`ALTER TABLE document_chunks ALTER COLUMN embedding_vector TYPE JSONB USING embedding_vector::JSONB`）② 再 `DROP EXTENSION vector;` ⇒ ⚠️ **先 DROP 扩展会因列依赖失败** |

---

## 五、不在本请求范围内（由 PCS 侧代码变更解决）

- **compose 的 `postgres` / `postgres-pgtest` 服务镜像** ⇒ 改 `pgvector/pgvector:pg18`
  （digest `sha256:63e9cea029fb69c2afb405eadc3e39e40d0619028d7745d203c04fd3352d3f2d`）
  ⇒ ⇒ ⇒ **PG / E2E 车道所在的 `postgres-pgtest`（5433）靠这个拿到 `vector`** ⇒ 镜像不变 ⇒ 该车道必红。
- **CI**（`.github/workflows/check-api-drift.yml`）的 `postgres:18` ⇒ 同一镜像同 digest。

---

## 六、签字栏

| 角色 | 操作 | 日期 | 签字 |
|---|---|---|---|
| DBA / sudo | 2.1 安装 `postgresql-18-pgvector` | 2026-12-__ | ________________ |
| DBA / superuser | 2.2 两库 `CREATE EXTENSION vector` | 2026-12-__ | ________________ |
| 业务方（PCS） | 2.3 / 2.4 验证可用 | 2026-12-__ | ________________ |
| 业务方（PCS） | 三、迁移 + `alembic check` + 直查列类型 | 2026-12-__ | ________________ |

执行完毕后，请将确认版归档至 `docs/adr/signatures/dba-pgvector-install-confirmation.md`
（含扩展版本号 + 签字时间）。

---

## 七、关联文件

- `docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md` — Task 0.1（前置）/ Task 6（落地）
- `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md` — 批 1 段（`TODO-147`）
- `docs/ce-decisions/2026-12-17-open-item-rulings.md` — 裁决 A8（只落机制、维度后定）
- `docs/adr/signatures/dba-btree-gist-install-request.md` — 同形状先例（PG 16 → 18 的版本迁移背景）
