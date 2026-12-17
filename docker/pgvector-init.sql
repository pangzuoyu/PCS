-- pgvector 扩展初始化（TODO-147）
--
-- ⚠️ **为什么需要这个文件**：`document_chunks.embedding_vector` 的列类型是
--    `vector`（迁移 `p10_028`）⇒ ⇒ ⇒ 库里必须**先有** `vector` 类型
--    ⇒ ⇒ ⇒ 而 `pgvector/pgvector` 镜像**不自动建扩展**
--    ⇒ ⇒ ⇒ 新克隆的库会在 `alembic upgrade head` 时报
--    `type "vector" does not exist` ⇒ ⇒ ⇒ 迁移**不建扩展**
--    （`CREATE EXTENSION` 要 superuser ⇒ 应用账号建不了 ⇒ 属 DBA 前置）。
--
-- ⚠️ **只在「首次初始化」时跑**（PG 官方镜像的 `/docker-entrypoint-initdb.d/`
--    语义：**只有数据目录为空时**才执行）⇒ ⇒ ⇒ 已有卷的实例需**手工**补建：
--      docker compose exec postgres-pgtest psql -U pcs -d pcs_pgtest \
--        -c "CREATE EXTENSION IF NOT EXISTS vector;"
--
-- ⚠️ 本文件在 compose 里挂给 `postgres` 与 `postgres-pgtest` **两个**服务
--    ⇒ ⇒ ⇒ 宿主机集群（apt `18-main`）**不走这里** ⇒ ⇒ ⇒ 那台机按
--    `docs/adr/signatures/dba-pgvector-install-request.md` 的 DBA 清单走。

CREATE EXTENSION IF NOT EXISTS vector;
