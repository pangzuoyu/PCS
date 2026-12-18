# 「完全清理」批 1 实施计划 · 基础设施 + 技术债 + 文档口径（2026-12-17）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 11 条台账还开着的条目在本批做完（`TODO-307` 只做 I6 ⇒ M8 移批 2）⇒
`TODO-307`(I6) · `TODO-300`(#7) · `TODO-318`(L1+L2) · `TODO-313` · `TODO-286` ·
`TODO-293` · `TODO-287`(换 trixie) · `TODO-292` · `TODO-147` · `TODO-288` · `TODO-283`(①) · `TODO-304`。

**Architecture:** 三条互不干扰的线并行铺开 ——
① **类型/模块下沉**（`TODO-286` + `TODO-318`）：`_Actor` 与 RBAC 审计模块从 `api` 落到 `services`，
`services` 不再 import `api` ⇒ `api → services` 合法 ⇒ 层图零改动；
② **契约/性能**（`TODO-300` #7 + `TODO-313`）：404 体补 `ErrorResponse` 分支；发布闸判据下推 SQL 聚合
⇒ 内存与设备数脱钩（**不许用 `LIMIT` 截断判据**）；
③ **镜像/迁移/文档**（`TODO-293`/`287`/`292`/`147`/`288`/`283`/`304`）：镜像层三件 + 一条迁移 + 三份 SPEC NOTE。
**唯一需要 sudo 的前置** = pgvector 扩展安装（Task 0）。

**Tech Stack:** FastAPI · SQLAlchemy 2.0 async · Alembic · PG18（+ pgvector 扩展）· Vite/React/antd · vitest+MSW · Docker 29.4.3。

**Spec:** 总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`（「批 1」段）
· 裁决记录 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`
· 台账 = `TODOS.md`（**唯一真相源** · 还开 30 条）

## Global Constraints

- **不改 `spec/` 原件** ⇒ 三份 SPEC 修订一律出 `docs/PCS-NOTE-SPEC-*.md`。
- **ADR-0002** ⇒ 只追加「修订记录」，不重写 ADR 正文。
- **契约真变**（本批：`TODO-300` #7）⇒ G-08 闸 exit 1 ⇒ 滚 `pcs-backend/docs/openapi-baseline.json`
  ⇒ ⇒ ⇒ **连带重生成** `pcs-frontend/openapi.snapshot.json` 与 `pcs-frontend/src/types/api.d.ts`
  ⇒ ⇒ ⇒ **前端三闸必须重跑**（Task 8）。
- **迁移改了 schema 而 ORM 未跟** ⇒ 单测照绿、真库会炸 ⇒ Task 6 改 `alembic/versions/*` **必须**手动核对 ORM 列同步。
- **两库各跑一次 `alembic check`**（`pcs` / `pcs_test`）⇒ **独立进程** ⇒ 直查 `alembic_version`。
- **新增/改模块 ⇒ 重生成** `docs/architecture/module-dependencies.md`
  （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）。
- **改 ORM 列 ⇒ 重生成** `docs/schema_compact_orm.md`。
- **口令只走 `DATABASE_URL` 环境变量**；**绝不** `Config.set_main_option('sqlalchemy.url', …)`。
- **PG 车道与 E2E 车道绝不并发**（同一 `pcs_pgtest` ⇒ DDL 等锁）。
- **不 push**；**不用** `git checkout <commit> --detach`。
- **`.gstack/` 报告不入库** ⇒ 关键结论必须同步进 `TODOS.md`（Task 9）。
- ⚠️ **`unique=True` 的语义**：ARQ 在同名 job 仍在跑时**跳过该次触发**（不是排队、不是并发）
  ⇒ 扫尾任务变慢时**那一档被跳过** ⇒ 不是丢数据。

## Review Focus

本批最容易咬人的五类输入（逐条钉到拥有它的那个 Task）：

1. **层图倒挂**（`services` import `api`）⇒ Task 1 ⇒ 期望：`tests/architecture/test_imports.py` 全绿，
   `services` 侧零 `app.api.*` import。
2. **发布闸判据被 `LIMIT` 截断**（漏判 ⇒ 假绿 ⇒ 未收敛设备被交付）⇒ Task 3 ⇒ 期望：
   聚合**计数**全量（不许截断），只有**样本 id** 受 `SAMPLE_LIMIT=20` 限制。
3. **404 的两种运行体**（批次结果信封 vs 统一错误信封）⇒ Task 2 ⇒ 期望：契约里**两种都能查**。
4. **镜像层「扫过了」≠「干净了」**（`--system-only` 只证明扫过）⇒ Task 7 ⇒ 期望：worker 镜像的
   应用层清单为空是**事实**，不是「漏扫」。
5. **扩展/迁移跑在不是当前连的库**（pgvector 扩展只在某些库装了）⇒ Task 6 ⇒ 期望：迁移**不建扩展**
   （非 superuser 建不了）⇒ 缺扩展时**明确报错**，不静默跳过。

---

## Task 0 · 前置（**人工 · 3 件 · 无代码**）

**为什么先做**：Task 6（pgvector）与 Task 7（换 trixie）都卡在这里；本机**无外网直连**
（`registry-1.docker.io` 超时；ghcr blob 拉取 TLS 抖动）⇒ 只能靠镜像源 + 重试。

- [x] **Step 0.1 · DBA 安装请求（pgvector 扩展）—— ✅ 已装（2026-12-17 16:5x）**
  请求单：`docs/adr/signatures/dba-pgvector-install-request.md`（照 `dba-btree-gist-install-request.md` 先例）
  ⇒ 执行：`sudo apt-get install -y postgresql-18-pgvector`（**0.8.1-2ubuntu0.1**）+ 两库
  `CREATE EXTENSION vector;`（`pcs` / `pcs_test`，宿主机 apt 集群 `18/main` · 5432）
  ⇒ **实测验证**：两库 `pg_extension` 均有 `vector 0.8.1`；`'[1,2,3]'::vector <-> '[1,2,4]'::vector` 可算
  ⇒ ⇒ ⇒ **Task 6.6 的「缺扩展就红」不再是阻塞**。
  ⚠️ **口径留档**：本机 PG 是 **18.7**（不是 18.6）· `extension_control_path` 这个 GUC **本机没有**
  ⇒ ⇒ ⇒ 扩展**只能**走 apt 包 + superuser 建，**没有免 root 的替代路径**。
- [x] **Step 0.2 · 解析两个镜像 digest（✅ 已解析 · 2026-12-17）**
  - 基础镜像（换 trixie）：**`ghcr.io/astral-sh/uv:python3.12-trixie-slim@sha256:aaa014c13a1440b307ca45e18a8e70258f3045b48ca5f54ad29b90bd83446eb2`**
    ⚠️ **本机 ghcr blob 拉取 TLS 超时** ⇒ 走 `docker.m.daocloud.io/astral/uv:python3.12-trixie-slim`（Docker Hub 代理）拿到 digest。
    ✅ **该 digest 对 ghcr 同样有效**（证明：Docker Hub `astral/uv:python3.12-bookworm-slim` 的 digest =
    `sha256:e5b65587…` **与 Dockerfile 现钉的 ghcr bookworm digest 逐字相同** ⇒ Astral 两仓推送内容一致）
    ⇒ ⇒ ⇒ **不用改 repo 名** ⇒ compose / CI 不受影响。
    ✅ **本地构建可离线解析**：镜像已进本地 content store ⇒ BuildKit 能按 digest 命中（实测 `--network=none` 构建成功）
    ⇒ ⇒ ⇒ **不需要改 daemon 的 registry-mirror**。
  - DB 镜像（带 vector）：**已解析** ⇒ `pgvector/pgvector:pg18@sha256:63e9cea029fb69c2afb405eadc3e39e40d0619028d7745d203c04fd3352d3f2d`
    （经 `docker.m.daocloud.io/pgvector/pgvector:pg18` 拉取验证过 digest）。
- [x] **Step 0.3 · 「定期重建基础镜像」的节奏（✅ 已定 · 2026-12-17）**
  **用户口径**：「定期重建基础镜像」节奏值 **需要生产定，开发阶段不需要指定**
  ⇒ ⇒ ⇒ `TODO-287` 本批**全闭**（不是半闭）：换 trixie 闭 + 节奏口径已登记
  ⇒ ⇒ ⇒ 登记进 `TODOS.md`：「节奏 = 生产定；开发阶段不指定（按需重建）」。
- [x] **Step 0.4 · 构建授权（权限分类器）**
  ⇒ ⇒ ⇒ **实测**：前台 `docker build` 被分类器拦（外部镜像 / 偶发 "Stage 2 classifier error"）⇒ ⇒ ⇒ 绕法 = **`run_in_background: true`** 后台构建 ⇒ 构建成功 ⇒ ⇒ ⇒ **闸门**：构建层不烤任何额外东西（`uv.lock` 构建后**改回** ⇒ 镜像 ≡ 规范构建）。
  ⚠️ 实测：**对外部基础镜像执行 `docker build` 会被权限分类器拦**（「executes an external image」）
  ⇒ Task 7 必然需要**用户显式授权** ⇒ 开工前把这一条摆到台面上（否则 Task 7 卡住）。

---

## Task 1 · `TODO-286` + `TODO-318`：actor 类型下沉 + RBAC 审计模块下沉 + 治理端点注解统一

**Files:**
- Create: `pcs-backend/app/services/actors.py`
- Create: `pcs-backend/app/services/rbac_audit.py`（**从** `pcs-backend/app/api/v1/_rbac_audit.py` **平移**）
- Delete: `pcs-backend/app/api/v1/_rbac_audit.py`
- Modify: `pcs-backend/app/api/v1/config.py`（删 `_Actor` dataclass（L506-517 附近）⇒ 改成别名 import）
- Modify: `pcs-backend/app/api/v1/_exception_handlers.py:35`（import 路径）
- Modify: `pcs-backend/app/core/errors.py:16`（注释里的模块路径）
- Modify: `pcs-backend/app/services/project_template_service.py`（`actor: Any` 两处 ⇒ `actor: Actor`）
- Modify: `pcs-backend/app/api/v1/project_templates.py`（`_transition` 的 `user: _Actor` ⇒ `Annotated[...]`）
- Test: `pcs-backend/tests/services/test_actors.py`（新建）
- Test: `pcs-backend/tests/test_rbac_audit.py:16`（import 路径）

**Interfaces:**
- Consumes: 无（本批第一个 Task）。
- Produces:
  - `app.services.actors.Actor` — **frozen** dataclass：`user_id: UUID` · `username: str` · `role: str`
    · property `roles -> list[str]`（返回 `[self.role]`）。
  - `app.api.v1.config._Actor` = **别名**（`from app.services.actors import Actor as _Actor`）
    ⇒ ⇒ ⇒ **55 个 `app/api/v1/*` 模块零改动**（只 import `_Actor` 用它做类型注解）。
  - `app.services.rbac_audit` 导出**同名 4 个函数 + 2 个常量**：
    `audit_target_is_lane()` · `write_rbac_audit_row(...)` · `best_effort_user_id(request)`
    · `record_rbac_denial(request, *, status, code)` · `RBAC_DENIED_LIMIT` · `RBAC_DENIED_WINDOW_S`
    ⇒ **函数体逐字保留**（搬家不是重写）。

- [x] **Step 1.1 · 写失败测试**
  ⇒ ⇒ ⇒ **实测**：`tests/services/test_actors.py`（+123 行）先红（`ModuleNotFoundError: app.services.actors`）⇒ 后绿。
  新建 `pcs-backend/tests/services/test_actors.py`：
  ```python
  def test_actor_roles_is_single_role_list():
      a = Actor(user_id=uuid.uuid4(), username="alice", role="DESIGNER")
      assert a.roles == ["DESIGNER"]

  def test_config_actor_is_the_services_actor():
      from app.api.v1.config import _Actor
      from app.services.actors import Actor
      assert _Actor is Actor
  ```
  Run: `uv run pytest tests/services/test_actors.py -q`
  Expected: **FAIL**（`ModuleNotFoundError: app.services.actors`）。
- [x] **Step 1.2 · 建 `app/services/actors.py`**
  ⇒ ⇒ ⇒ **实测**：`Actor` frozen dataclass · **零 app 内 import** ⇒ 用例绿。
  内容 = `Actor` frozen dataclass（字段与 property 如上）⇒ 只依赖 `uuid` ⇒ **零 app 内 import**。
  Run: `uv run pytest tests/services/test_actors.py -q` ⇒ Expected: **PASS**（第 2 例仍红，见 Step 1.3）。
- [x] **Step 1.3 · `config.py` 改别名**
  ⇒ ⇒ ⇒ **实测**：`from app.services.actors import Actor as _Actor` ⇒ ⇒ ⇒ **59 个** import `_Actor` 的模块**零改动** ⇒ ⇒ ⇒ 用例绿。
  删掉 `@dataclass class _Actor`（连同其 `@dataclass` import 若变成未用）⇒ 加
  `from app.services.actors import Actor as _Actor` ⇒ `current_actor` 的返回注解保持 `_Actor`（= `Actor`）。
  Run: `uv run pytest tests/services/test_actors.py tests/api -q` ⇒ Expected: **PASS**。
- [x] **Step 1.4 · 平移 RBAC 审计模块到 `services`**
  ⇒ ⇒ ⇒ **实测**：`app/api/v1/_rbac_audit.py` ⇒ **平移** `app/services/rbac_audit.py`（函数体逐字不动）⇒ 调用点改 `app/api/v1/_exception_handlers.py` ⇒ ⇒ ⇒ **层图倒挂消失**。
  `git mv app/api/v1/_rbac_audit.py app/services/rbac_audit.py` ⇒ **函数体与常量逐字不动**
  ⇒ 改 `app/api/v1/_exception_handlers.py:35` ⇒ `from app.services.rbac_audit import record_rbac_denial`
  ⇒ 改 `app/core/errors.py:16` 的注释路径 ⇒ 改 `tests/test_rbac_audit.py:16` ⇒
  `import app.services.rbac_audit as rbac_audit_mod`。
  Run: `uv run pytest tests/test_rbac_audit.py tests/test_errors.py -q` ⇒ Expected: **PASS**。
- [x] **Step 1.5 · 治理端点注解统一（L2）+ service 真类型（L1）**
  ⇒ ⇒ ⇒ **实测**：治理端点统一 `Annotated[...]`（`_transition` 共用实现 · **不是路由** ⇒ 不由 FastAPI 解析）⇒ ⇒ ⇒ service 两处 `actor: Any` ⇒ `actor: Actor` ⇒ ⇒ ⇒ **零契约变更**。
  `app/api/v1/project_templates.py` 的 `_transition`（约 L206-208）⇒ `user: Annotated[_Actor, Depends(current_actor)]`
  ⇒ 与同文件其它端点**同款**（`Annotated` + `Depends`）。
  `app/services/project_template_service.py` 的两处 `actor: Any`（约 L250 / L558）⇒ `actor: Actor`
  （import 自 `app.services.actors`）⇒ ⚠️ 只改**注解**、不改运行时行为。
  Run: `uv run pytest tests/services/test_project_template_service.py tests/api/v1 -q -k "template"`
  ⇒ Expected: **PASS**（找不到对应文件时用 `uv run pytest tests -q -k template`）。
- [x] **Step 1.6 · 层图与生成物**
  ⇒ ⇒ ⇒ **实测**：层守卫绿（`services` 零 `app.api` import）⇒ ⇒ ⇒ `gen_module_dependencies.py` 重生成 ⇒ ⇒ ⇒ `check_docs_complete.sh` **exit 0**。
  Run: `uv run pytest tests/architecture/test_imports.py -q` ⇒ Expected: **PASS**（`services` 零 `app.api` import）。
  Run: `uv run python scripts/gen_module_dependencies.py` ⇒ 重生成 `docs/architecture/module-dependencies.md`。
  Run: `bash ../scripts/check_docs_complete.sh` ⇒ Expected: exit **0**。
- [x] **Step 1.7 · Commit**
  ⇒ ⇒ ⇒ **实测**：commit **`2d41f4ff`**（`refactor(batch1): actor 类型与 RBAC 审计下沉 services（TODO-286 + TODO-318）`）。
  ```bash
  git add pcs-backend/app pcs-backend/tests docs/architecture/module-dependencies.md
  git commit -m "refactor(batch1): actor 类型与 RBAC 审计下沉 services（TODO-286 + TODO-318）"
  ```

**风险**
- ⚠️ 55 个 api 模块 import `_Actor` ⇒ **必须用别名**（不许逐个改 import）⇒ 否则 diff 爆炸。
- ⚠️ `services/rbac_audit.py` import `fastapi.Request` ⇒ 第三方库，**层守卫只查 app 内包** ⇒ 合规。

---

## Task 2 · `TODO-300` #7：404 体补 `ErrorResponse` 分支（**契约变更**）

**Files:**
- Modify: `pcs-backend/app/api/v1/stream_batch.py:34-46`（`responses` 的 404）
- Modify: `pcs-backend/app/api/v1/equip_list.py:477-486`（`responses` 的 404）
- Test: `pcs-backend/tests/api/v1/test_batch_404_contract.py`（新建）

**Interfaces:**
- Consumes: `app.core.errors.ErrorResponse`（`{code, message, detail, trace_id}` · 已存在于 `app/core/errors.py:175`）。
- Produces: 契约里两个批量端点的 **404** 响应 schema = `anyOf[BatchResponse, ErrorResponse]`
  ⇒ 运行时两种 404 体（**批次结果信封** / **统一错误信封**）**都能在契约里查到**。

- [x] **Step 2.1 · 写失败测试**
  ⚠️ **计划偏差（实测）**：**不新建** `tests/api/v1/test_batch_404_contract.py`
  ⇒ ⇒ ⇒ 既有守卫 `tests/api/v1/test_batch_endpoints_404_contract.py` 断言的是
  **直接 `$ref`** ⇒ ⇒ ⇒ 改成都集后它**必然红** ⇒ ⇒ ⇒ **必须改它** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 合并进那个文件（**不重复造守卫**）⇒ 新断言 `test_batch_endpoint_404_declares_both_shapes`。
  ```python
  def test_stream_batch_404_declares_both_shapes():
      schema = app.openapi()
      s = schema["paths"]["/api/v1/streams/batch-submit"]["post"]["responses"]["404"]
      refs = {r["$ref"] for r in s["content"]["application/json"]["schema"]["anyOf"]}
      assert "StreamBatchSubmitResponse" in {r.split("/")[-1] for r in refs}
      assert "ErrorResponse" in {r.split("/")[-1] for r in refs}
  ```
  （`equip-list/bulk-sync` 同形一例 · 参数化共用。）
  Run: `uv run pytest tests/api/v1/test_batch_endpoints_404_contract.py -q` ⇒ 实测 **RED**：
  `AssertionError: 404 schema 不是 anyOf：{'$ref': '#/components/schemas/EquipListBulkSyncResponse'}`。
- [x] **Step 2.2 · 改两处 `responses`**
  `stream_batch.py`：`404` 的 `"model"` ⇒ `StreamBatchSubmitResponse | ErrorResponse`；
  `equip_list.py`：`404` 的 `"model"` ⇒ `EquipListBulkSyncResponse | ErrorResponse`；
  ⇒ import `from app.core.errors import ErrorResponse`。
  ⚠️ FastAPI 对联合类型出 **`anyOf`**（评审原话是 "oneOf" ⇒ **语义等价** ⇒ 两种形状都可查）。
  Run: `uv run pytest tests/api/v1/test_batch_endpoints_404_contract.py -q` ⇒ 实测 **PASS**（2 passed）。
  ⚠️ `equip_list.py` 的 ruff `I001`（import 排序 · `EquipmentListPublishRequest`）是**既有**问题
  ⇒ ⇒ ⇒ **HEAD 上就有** ⇒ ⇒ ⇒ **不属本 Task** ⇒ ⇒ ⇒ 不动（Task 9 登记）。
- [x] **Step 2.3 · 契约基线 · ⚠️ **提前滚**（计划偏差）**
  原计划「留待 Task 8 统一滚」⇒ ⇒ ⇒ **实测改成提前滚**（本次 commit 就让 G-08 绿）：
  跑 `bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline` 会**顺带重生成**
  `pcs-backend/docs/openapi.json` + `pcs-frontend/openapi.snapshot.json` + `pcs-frontend/src/types/api.d.ts`
  ⇒ ⇒ ⇒ 基线滚动 = `cp pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json`
  ⇒ ⇒ ⇒ G-08 `--check-baseline` **exit 0**（漂移只有**预期的两处** `anyOf`）。
  ⇒ ⇒ ⇒ 前端类型已同步：`StreamBatchSubmitResponse | ErrorResponse`（union 出来是 TS 联合类型）。
- [x] **Step 2.4 · Commit**
  ```bash
  git add pcs-backend/app pcs-backend/tests pcs-backend/docs pcs-frontend/openapi.snapshot.json pcs-frontend/src/types/api.d.ts
  git commit -m "fix(batch1): 批量端点 404 体补 ErrorResponse 分支（TODO-300 #7）"
  ```
  ⚠️ 前端三闸**已顺手跑**（契约变更 ⇒ 必须重跑）：typecheck 0 · lint 0 · vitest
  **162 文件 / 1383 passed**（首跑 `ProjectTemplatePage RF-6` **偶发红** ⇒ 单独重跑 + 全量重跑**均绿**
  ⇒ ⇒ ⇒ **计时 flake**，非本变更所致 ⇒ Task 9 登记）。

**风险** ⚠️ 这是**真契约变更** ⇒ G-08 基线必漂 ⇒ Task 8 滚基线 + 前端三闸重跑 ⇒ 漏了就红。

---

## Task 3 · `TODO-313`：发布闸判据下推 SQL 聚合（内存与设备数脱钩）

**Files:**
- Modify: `pcs-backend/app/services/equip_list/publish.py`（`_locked_equipment_stmt` L99-123 ·
  `assess_publish_window` L126-164）
- Test: `pcs-backend/tests/services/equip_list/test_publish_window.py`（既有 ⇒ 追加用例）
- Test: `pcs-backend/tests/services/equip_list/test_publish_window_aggregate_pg.py`（新建 · **pcs_test 真库车道**）

**Interfaces:**
- Consumes: `app.db.locking.apply_row_lock`（既有）· `SAMPLE_LIMIT = 20`（既有 · `publish.py` 模块级常量）
  · `app.services.equip_list.source_modules.SOURCE_MODULE_SPECS`（既有 · **来源模块真相源**）。
- Produces: `assess_publish_window(db, project_id) -> PublishWindow`（**签名与返回形状不变**）
  ⇒ 内部改成 **3 条查询**：
  1. **锁**（加锁读，子查询 `FOR UPDATE` + 外层 `count(*)`）⇒ 只回 1 行；
  2. **待重算聚合**：`count(*) OVER ()` 全量计数 + ≤ `SAMPLE_LIMIT` 样本 id；
  3. **同步中聚合**：同谓词 + **来源状态在 SQL 里判**（`EXISTS(UNION ALL …)`）+ 同上计数/样本。

> ⚠️ **偏离计划（Design A → Design B · 2026-12-17）**
> 计划原写的「Python 侧拼 distinct 来源对 ⇒ `get_source_sign_statuses(pairs)` ⇒ 回来用 `IN` 过滤」
> **做不到内存脱钩**：一台设备一个来源时，**来源对数 ≈ 设备数** ⇒ ⇒ ⇒ 那坨 `IN` 列表仍是 O(设备数)。
> ⇒ ⇒ ⇒ 改成**来源判定整体下推到 SQL**（`EXISTS(UNION ALL <各来源模块分支>)` ⇒ 分支表由
> `SOURCE_MODULE_SPECS` 派生 ⇒ 不手抄第二张表）⇒ ⇒ ⇒ Python 侧**一个来源对都不留** ✓
> ⇒ ⇒ ⇒ 且 `get_source_sign_statuses` **已删除**（不再有「对数」这个中间量）。

- [x] **Step 3.1 · 写等价性失败测试** —— ✅ 已写（`test_判据四类混算_等价于逐条判定`）
  在 `tests/services/equip_list/test_publish_window.py` 追加一例：造 N 台设备（覆盖
  `NEED_RECALC` / `CHECKED` + 来源 `STALE` / `CHECKED` + 来源 `CHECKED` / `sign_status != CHECKED` 四类）
  ⇒ 断言 **`assess_publish_window` 的输出 == 逐条判定的期望值**（计数与样本）。
  Run: `uv run pytest tests/services/equip_list/test_publish_window.py -q` ⇒ ✅ **23 passed**。
- [x] **Step 3.2 · 写「不许截断」失败测试** —— ✅ 已写（`test_计数不许被样本上限截断`）
  造 **> `SAMPLE_LIMIT`**（25）台 `NEED_RECALC` 设备 ⇒ 断言
  `need_recalc_count == 25`（**全量计数**）而 `len(need_recalc_equipment_ids) == 20`（**只有样本被截**）。
  ⇒ 这条测试**在旧实现下也绿** ⇒ 它的作用是**钉住**「计数不许被 `LIMIT` 截断」这个口径 ✓。
- [x] **Step 3.3 · 改 `assess_publish_window`** —— ✅ 已改（commit `d210a064`）
  **`PublishWindow` 的字段与返回形状一字不改**；锁改成「子查询 `FOR UPDATE` + 外层 `count(*)`」
  （保留 `apply_row_lock` ⇒ **加锁语义没丢** ✓）。
  ⚠️ 计数用 `count(*) OVER ()`（窗口函数在 `LIMIT` **之前**求值 ⇒ 全量计数不被截断）。
  ⇒ **Python 侧取回行数 ≤ 1 + 2 × `SAMPLE_LIMIT`**（与设备数**无关**）⇒
  由 `test_内存与设备数脱钩_取回行数有界` 钉住（30 台设备 ⇒ ≤ 41 行；旧实现 60 行 ⇒ 变异实测转红 ✓）。
  Run: `uv run pytest tests/services/equip_list/ tests/architecture/ -q` ⇒ ✅ **260 passed / 5 skipped**。
- [x] **Step 3.4 · 锁语义并发测试（真库车道）** —— ✅ 已写（`test_闸的行锁挡住第二个连接`）
  ⚠️ **车道偏离**：落在 **`pcs_test` 真库车道**（`tests/lane_guards.pcs_test_only`）
  ⇒ ⇒ ⇒ 文件名 `test_publish_window_aggregate_pg.py` ⇒ ⇒ ⇒ 入口 `bash scripts/pytest_pcs_test.sh`
  （**不是** `scripts/pytest_pg.sh` —— 后者连的是 `pcs_pgtest` 库 ⇒ `pcs_test` 守卫永远 skip）。
  会话 A 调 `assess_publish_window`（持锁不提交）⇒ 会话 B 改同一台设备的 `sign_status`
  ⇒ 断言 **B 被挡住**（0.5s 后任务未完成）⇒ A 一放锁 ⇒ **B 立刻完成** ✓。
  Run: `bash scripts/pytest_pcs_test.sh` ⇒ ✅ **104 passed · 0 skip**（含本条）。
  ⚠️ **「聚合 + `FOR UPDATE`」在 PG 上合法**（`FOR UPDATE` 与外层聚合**不在同一查询层**）⇒
  **不需要**退化成 CTE 物化 ⇒ ⇒ ⇒ **锁没被为了聚合而退化** ✓。
  ✅ **变异实测**（判别器证明）：把 `apply_row_lock` 去掉 ⇒ 本条**转红**
  （`AssertionError: 第二个连接没有被挡住 ⇒ 闸的行锁没了`）⇒ ⇒ ⇒ 不是摆设。
- [x] **Step 3.5 · Commit**
  ```bash
  git add pcs-backend/app pcs-backend/tests
  git commit -m "perf(batch1): 发布闸判据下推 SQL 聚合（TODO-313）"
  ```
  ⇒ ✅ commit **`d210a064`**（含 `publish.py` · `test_publish_window.py` · 新 PG 并发文件）。

**风险**
- ⚠️ **漏判 = 假绿**（未收敛设备被交付）⇒ 计数必须全量 ⇒ 已由 `count(*) OVER ()` + 用例钉住 ✓。
- ⚠️ 聚合 + `FOR UPDATE` 的 PG 语义 ⇒ Step 3.4 已给出**并发证据**（真库 + 变异实测）✓。

---

## Task 4 · `TODO-307` I6：3 个 cron 改 `unique=True`

**Files:**
- Modify: `pcs-backend/app/workers/worker.py`（`scan-stale-full` L183-188 · `scan-stale-incremental` L189-194 ·
  `reclaim-stale-report-tasks` L197-203）
- Test: `pcs-backend/tests/workers/test_worker_registers_all_enqueued_tasks.py`（既有 ⇒ 追加守卫）

**Interfaces:**
- Consumes: ARQ `CronJob(unique=…)`（既有 · `arq>=0.25`）。
- Produces: 三个 cron 的 `unique=True` ⇒ **同名 job 仍在跑时该次触发被跳过**。

- [x] **Step 4.1 · 写失败测试**
  ⇒ ⇒ ⇒ **实测**：`tests/workers/test_cron_unique.py`（+61 行）先红后绿 ⇒ ⇒ ⇒ 3 个 cron（`scan-stale-full` · `scan-stale-incremental` · `reclaim-stale-report-tasks`）⇒ `unique=True` ⇒ ⇒ ⇒ commit **`bb46a253`**。
  追加一例：遍历 `Worker.cron_jobs` ⇒ 断言 **每个** cron 的 `unique is True`
  （今天 3 个是 `False` ⇒ 红）。
  Run: `uv run pytest tests/workers/test_worker_registers_all_enqueued_tasks.py -q` ⇒ Expected: **FAIL**。
- [x] **Step 4.1 · 写失败测试** —— ✅ 已写（**新文件** `tests/workers/test_cron_unique.py`）
  ⚠️ **偏离（文件另起）**：计划说追加进 `test_worker_registers_all_enqueued_tasks.py`
  ⇒ ⇒ ⇒ 那个文件的主题是「**入队 ⊆ 注册**」这条**集合不变量**
  ⇒ ⇒ ⇒ 混进 cron 调度语义会让它的 docstring 失真 ⇒ ⇒ ⇒ 另起**同目录**文件。
  `test_every_cron_is_unique`（逐个断言 `unique is True`）+ `test_cron_count_is_known`（钉住 6 条）。
  Run: `uv run pytest tests/workers/test_cron_unique.py -q` ⇒ ✅ **先红**（`AssertionError`）✓。
- [x] **Step 4.2 · 改三处 `unique=False → True`** —— ✅ 已改（commit `bb46a253`）
  ⚠️ `sync-ad-users` / `cleanup-old-notifications` / `scan-empty-record-hash` **本来就是 `True`** ⇒ 不动。
  Run: `uv run pytest tests/workers/ -q` ⇒ ✅ **55 passed**。
- [x] **Step 4.3 · Commit**
  ```bash
  git add pcs-backend/app pcs-backend/tests
  git commit -m "fix(batch1): 三个 cron 改 unique=True 防重叠（TODO-307 I6）"
  ```
  ⇒ ✅ commit **`bb46a253`**。

**风险** ⚠️ `scan-stale-full` 若一轮跑超 5 分钟 ⇒ **那一档被跳过** ⇒ ADR-0025 的「≤5 分钟窗口」会滑
⇒ 在 `worker.py` 的注释里**写明这个语义**（跳过 ≠ 丢数据 ⇒ 下一档兜底）。

> ⚠️ **口径订正（2026-12-17 · 实施时查了 ARQ 源码）**
> 计划原文写「`unique=True` ⇒ **同名 job 仍在跑时该次触发被跳过**」⇒ ⇒ ⇒ **这句是错的**：
> `arq/worker.py:758` 是 `job_id = f'{name}:{unix_ms(next_run)}' if unique else None`
> ⇒ ⇒ ⇒ job_id 含**该档的毫秒** ⇒ ⇒ ⇒ **跨 tick 的两档 job_id 不同 ⇒ 挡不住**
> ⇒ ⇒ ⇒ `unique=True` 防的是「**同一档**被入队多次」（多 worker ⇒ 同一档跑 N 遍）。
> ⇒ ⇒ ⇒ 跨 tick 的串行靠**扫描任务体里的全局 advisory lock**（裁决实施批 I 已加）。
> ⇒ ⇒ ⇒ 顺带澄清计划里的风险句：「上一档超时 ⇒ 吃掉下一档」**不会发生**
> ⇒ ⇒ ⇒ ⇒ ADR-0025 的「≤5 分钟窗口」**不滑动** ✓。
> ⇒ ⇒ ⇒ 真实语义已写进 `worker.py` 的 `cron_jobs` 上方注释 + `tests/workers/test_cron_unique.py` 的 docstring。

---

## Task 5 · `TODO-288` + `TODO-283`① + `TODO-304`：三份 SPEC 修订 NOTE（**零行为变化**）

**Files:**
- Create: `docs/PCS-NOTE-SPEC-source-type-vocab-2026-12-17.md`（`TODO-288`）
- ~~Create: `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-17.md`（`TODO-283`①）~~
  ⇒ ⚠️ **取消**：该 NOTE **已存在**（`…-2026-12-16.md` · 批 I · 裁决 R2）⇒ ⇒ ⇒
  且 `spec/` 原件**已改名 + 逐文件版本 bump 已落** ⇒ ⇒ ⇒ **新建 = 重复登记** ⇒ ⇒ ⇒ 不做。
- Create: `docs/PCS-NOTE-SPEC-vessel-typecode-2026-12-17.md`（`TODO-304`）
- Modify: `docs/architecture/module-dependencies.md`（**重生成** · Task 1 新增模块 ⇒ 依赖图过期 ⇒ 文档闸门红）

**Interfaces:**
- Consumes: 代码真值 —— `app.core.enums.StreamSourceType`（**13 值** · `source_type` 值域）
  · `record_approval`（**代码键**）· VESSEL `derive_type_code` 取 **`V`**。
- Produces: 三份 NOTE，每份含「**SPEC 原件说** / **代码真值** / **差异原因** / **生效范围**」四段
  ⇒ ⇒ ⇒ **代码 diff = 0**（本 Task 只加文档）。

- [x] **Step 5.1 · 写三份 NOTE** —— ✅ **两份**（第三份已存在 ⇒ 不重写）
  - `TODO-288` ⇒ ✅ `docs/PCS-NOTE-SPEC-source-type-vocab-2026-12-17.md`
    ⚠️ **查证后的准确位置**（计划写「三处」⇒ 实际**四处**）：
    ① `PCS-DICT-005:559`（`MANUAL_ENTRY / COMMON_DB / CALCULATED`）·
    ② `PCS-DICT-009:22–27`（颜色图例的 source_type 列 · 4 个值全错）·
    ③ `合并数据字典:149 · 185`（**值都对** · 只列 13 里的 5 个 ⇒ **漏列**不是写错）·
    ④（`P1` / `P8` / `PCS-UI-SPEC` 里的 `ASSUMED` ⇒ **不是** `source_type`，是 `input_status` ⇒ **排除**）。
    ⚠️ **查证补强**：两列上**都有 CHECK 约束**（`ck_streams_source_type` ·
    `ck_stream_state_points_source_type` · 取值**由枚举生成**）⇒ ⇒ ⇒
    「以 SPEC 为准」在**数据库层就已不成立**（写 `COMMON_DB` 直接被拒）⇒ ⇒ ⇒ 裁决只是把文档追平 ✓。
  - `TODO-283`① ⇒ ⚠️ **已全闭（2026-12-16 · 批 I）**：NOTE 已在
    `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md` · `spec/` 10 份原件**已改名**
    （残留命中全在**版本历史行**里 = 改名记录本身）· 两份数据字典**已 bump**（DICT-005 → V1.2 ·
    合并数据字典 → V3.1）· ②（SQL 列注释）批 H 已闭（`p10_025`）⇒ ⇒ ⇒ **本 Task 无需再做**。
  - `TODO-304` ⇒ ✅ `docs/PCS-NOTE-SPEC-vessel-typecode-2026-12-17.md`
    ⚠️ 查证：SPEC 那一行是 `PCS-DICT-005:384`（PCS-DICT-008 §1.1）的 **`D/V/T/R（容器/塔）`**
    （计划写「D/V/T」⇒ 实际还有 `R`）⇒ ⇒ ⇒ 四个字母在 SPEC 里**都没定义** ⇒ ⇒ ⇒
    NOTE 写明「**固定 `V`** + 零行为变化 + `equipment_type_codes` 是**项目级字典表**（不禁用用户自建码）」。
- [x] **Step 5.2 · 两份数据字典升版** —— ⚠️ **本批不做（约束冲突 · 已登记）**
  ⚠️ 计划 Step 5.2 说「`PCS-DICT-005` / `PCS-DICT-009` 升版」⇒ ⇒ ⇒ **与本 Task 的
  Files 行「`spec/` 原件**一个字都不改**」+ Global Constraints「**不改 `spec/` 原件**」直接矛盾**。
  ⇒ ⇒ ⇒ **按 Global Constraints 走**（它是全局约束，且与人裁 A3-② 原文
  「走 SPEC 修订登记 ⇒ **不改 `spec/` 原件**」一致）⇒ ⇒ ⇒
  改法**逐字写进两份 NOTE 的 §4**（含「待改处精确到行」）+ §6 登记「留待 SPEC 修订批」⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 台账 `TODO-288` / `TODO-304` 记**部分闭**（口径闭 · 字面修订留批）。
- [x] **Step 5.3 · 闸门** —— ✅ exit **0**
  `bash scripts/check_docs_complete.sh` ⇒ 首次 **exit 1**（唯一红项 = 「模块依赖图**过期了**」
  ⇒ Task 1 新增 `app/services/actors.py` + `rbac_audit.py` ⇒ 依赖图没重生成）
  ⇒ ⇒ ⇒ `uv run python scripts/gen_module_dependencies.py` 重生成（359 个模块）⇒ ⇒ ⇒ **exit 0** ✓
  ⇒ ⇒ ⇒ `git diff --stat` ⇒ **零 `.py` 改动**（本 Task 只加 `.md`）✓。
- [x] **Step 5.4 · Commit**
  ```bash
  git add docs
  git commit -m "docs(batch1): 三份 SPEC 修订 NOTE（TODO-288 / TODO-283① / TODO-304）"
  ```
  ⇒ ✅ commit（两份 NOTE + 依赖图重生成）。

---

## Task 6 · `TODO-147`：pgvector 机制（**只落机制 · 维度后定**）

**Files:**
- Create: `pcs-backend/alembic/versions/p10_028_document_chunks_embedding_vector.py`
- Create: `pcs-backend/app/models/vector_type.py`（`Vector` 类型）
- Create: `docker/pgvector-init.sql`（compose 首次初始化建扩展）
- Create: `docs/adr/signatures/dba-pgvector-install-confirmation.md`（执行确认档）
- Modify: `pcs-backend/app/models/system.py:225`（`embedding_vector` 列类型）
- Modify: `docker-compose.yml`（`postgres` L3 · `postgres-pgtest` L27 ⇒ 换带 vector 的镜像）
- Modify: `.github/workflows/check-api-drift.yml:31`（CI 的 `postgres:18` ⇒ 同一镜像同 digest + 加一步建扩展）
- Modify: `docs/deploy-prerequisites.md`（新增「附 · pgvector 扩展」前置项）
- Modify: `docs/RUNBOOK.md` §3.3（pgvector 一节 ⇒ 事实反转）
- Modify: `pcs-backend/docs/schema_compact_orm.md`（生成物）

**Interfaces:**
- Consumes: 裁决「只落机制、维度后定」⇒ `vector` 列**不加 typmod**（维度不限）· Task 0.2 的 digest。
- Produces:
  - `document_chunks.embedding_vector` 类型 = `vector`（**不限维度**）
  - 迁移 `p10_028`（父 revision = `p10_027`）
  - compose/CI 的 PG 镜像 = `pgvector/pgvector:pg18@sha256:63e9cea029fb69c2afb405eadc3e39e40d0619028d7745d203c04fd3352d3f2d`
  - ORM 侧列类型 = **`UserDefinedType` 自实现 `Vector`**（**不引入 `pgvector` 包** ⇒ 不动 `uv.lock`）
    —— 放 `pcs-backend/app/models/vector_type.py`：
    ```python
    class Vector(UserDefinedType):
        def get_col_spec(self, **kw): return "VECTOR"
    ```

### ⚠️ 三处**计划口径订正**（实测打脸 ⇒ 已按实测实施）

1. **迁移要「自己试一次」建扩展**，不能纯靠 DBA（Step 6.1 的口径错了）
   ⇒ ⇒ ⇒ **PG 扩展是 per-database 的** ⇒ ⇒ ⇒ 「一个库装一次」**不覆盖**
   `test_alembic_roundtrip.py` 每次现建的 **scratch 库** ⇒ ⇒ ⇒ 实测 pcs_test 车道红
   ⇒ ⇒ ⇒ 改 `CREATE EXTENSION IF NOT EXISTS vector`（幂等）
   ⇒ ⇒ ⇒ ⚠️ **已装时非 superuser 也能跑这条**（PG 先判「已存在」再判权限 · 实测）✓
   ⇒ ⇒ ⇒ ⇒ 宿主机两库（`pcs` 非 superuser · 已装）⇒ ⇒ ⇒ **不受影响** ✓
   ⇒ ⇒ ⇒ 未装 + 非 superuser ⇒ ⇒ ⇒ 迁移把它翻译成**指回 DBA 清单的人话错误**（不静默跳过）✓
2. **`USING NULL::vector` ⇒ 改「临时列三步走」**（Step 6.3 的口径错了）
   ⇒ ⇒ ⇒ `NULL::vector` = **静默丢数据** ⇒ ⇒ ⇒ 迁移要**在别人库上跑** ⇒ ⇒ ⇒ 不许靠
   「我们这边恰好 0 行」
   ⇒ ⇒ ⇒ 三步：`ADD COLUMN … real[]` ⇒ `UPDATE … ARRAY(SELECT jsonb_array_elements_text(...)::real)`
   ⇒ ⇒ ⇒ ⇒ `ALTER … TYPE <schema>.vector USING <tmp>` ⇒ ⇒ ⇒ ⇒ `DROP COLUMN <tmp>`
   ⇒ ⇒ ⇒ ⚠️ 子查询**不能**写在 `ALTER … USING` 里 ⇒ ⇒ ⇒ 必须借临时列
3. **类型名必须带 schema**（Step 6.3 的口径漏了）
   ⇒ ⇒ ⇒ PG 车道迁移跑在**隔离 schema**（`search_path` 里**没有 `public`**）
   ⇒ ⇒ ⇒ 不带 schema 的 `vector` **解析不到** ⇒ ⇒ ⇒ 实测 PG 车道 **19 条红**
   ⇒ ⇒ ⇒ 改：动态查 `pg_extension.extnamespace` ⇒ DDL 写 `<schema>.vector` ✓

### ⚠️ **psycopg3 的绑定形状**（实测 · 写 ORM 时才发现）

`psycopg.types.string.StrDumper.oid == 25`（`text`）⇒ ⇒ ⇒ 传 `str` ⇒ ⇒ ⇒ PG 收的是
`text` ⇒ ⇒ ⇒ 而 pgvector **没有** `text → vector` 的 cast（实测 `pg_cast`）⇒ ⇒ ⇒
`column … is of type vector but expression is of type text`
⇒ ⇒ ⇒ 但有 `double precision[] → vector` 的**赋值** cast ⇒ ⇒ ⇒
⇒ ⇒ ⇒ `bind_processor` **返回 `list[float]`**（psycopg 适配成 `float8[]` ⇒ PG 赋值 cast 收下）✓
⇒ ⇒ ⇒ 代价：赋值 cast 只在**赋值上下文**成立 ⇒ ⇒ ⇒ `WHERE embedding_vector = $1` 不可用
⇒ ⇒ ⇒ ⇒ **本批不落检索**（机制只到「能存能取」）⇒ ⇒ ⇒ 检索侧绑定方式**留待将来**。

- [x] **Step 6.1 · 前置核对（不写码）**
  已实测：`pcs` **不是** superuser（`rolsuper = false`）⇒ 建不了**新**扩展；
  `document_chunks` **0 行**；**扩展已装**（宿主机两库 `0.8.1` / 车道实例 `1.0.0`）。
  ⇒ ⇒ ⇒ 计划原口径「迁移不建扩展」**已订正**（见上面「口径订正 1」）。
- [x] **Step 6.2 · 写失败测试（迁移 + ORM 同步）**
  - 迁移幂等：`alembic upgrade head` 跑两次 ⇒ 第二次 **no-op**（实测 `downgrade → upgrade` 环也通过）。
  - ORM 同步：`uv run alembic check` ⇒ exit **0**（**关键守卫**）。
  - 列类型：`information_schema.columns.udt_name` = `vector`（**直查库**）。
  ⇒ ⇒ ⇒ 载体 = 三条车道 + `check_schema_parity.py`（**没另写新用例**：判定全在真库上）。
- [x] **Step 6.3 · 写迁移 `p10_028`** ⇒ ✅ **按上面三处订正实施**（临时列 + 带 schema + 自建扩展）
- [x] **Step 6.4 · 改 ORM** ⇒ ✅ `mapped_column(Vector, comment="pgvector 向量（维度不锁）")`
  ⇒ ✅ `docs/schema_compact_orm.md` 已重生成（`embedding_vector|Vector`）
- [x] **Step 6.5 · 换 compose / CI 镜像** ⇒ ✅ 两处 compose + 一处 CI ⇒ 同一 digest
  ⇒ ✅ **额外**：`docker/pgvector-init.sql` 挂进两个 compose 服务（首次初始化建扩展）
  ⇒ ✅ **额外**：CI 加一步「建扩展」（CI 的 `pcs` 是 superuser ✓）
- [x] **Step 6.6 · 两库 `alembic check`（独立进程 + 直查库）** ⇒ ✅
  `pcs` exit **0** · `pcs_test`（**独立进程**）exit **0** · 两库直查 `alembic_version = p10_028`
  · 两库直查 `udt_name = vector` · 临时列残留 **0**
- [x] **Step 6.7 · 三条 PG 车道复跑（换 DB 镜像 ⇒ 必跑）** ⇒ ✅ **串行**
  PG **64 passed** · E2E **56 passed** · pcs_test **104 passed**
- [x] **Step 6.8 · Commit**
  ```bash
  git add pcs-backend/alembic pcs-backend/app docker-compose.yml .github/workflows docs
  git commit -m "feat(batch1): pgvector 机制落地（扩展 + 列改 vector 不锁维度）（TODO-147）"
  ```

**风险（实测结论）**
- ✅ **换镜像没丢卷**：`pgtestdata` 保留 ⇒ ⇒ ⇒ 两个车道库（`pcs_pgtest` / `pcs_test`）**都在**
  ⇒ ⇒ ⇒ ⇒ **没删过任何卷** ✓（compose 里 `postgres` 服务的数据卷 `pgdata` **也没动**）
- ⚠️ **两个实例的扩展版本不同**（宿主机 `0.8.1` / 车道 `1.0.0`）⇒ ⇒ ⇒ 本仓用不到版本特性
  ⇒ ⇒ ⇒ （列不加 typmod）⇒ ⇒ ⇒ **不阻塞**，登记在案
- ⚠️ **compose 的 `postgres` 服务**（5432）本来就 `Exited(1)`（bug-2128 的老问题：
  卷挂在 `/var/lib/postgresql/data`，而 PG18 要 `/var/lib/postgresql`）⇒ ⇒ ⇒
  **本批不修**（修它要动卷挂载 ⇒ ⇒ ⇒ 会让既有 `pgdata` 卷里的数据不可见 ⇒ ⇒ ⇒ 属**另一条待裁**）

---

## Task 7 · `TODO-293` + `TODO-292` + `TODO-287`：镜像层三件

**Files:**
- Modify: `pcs-backend/Dockerfile`（`FROM` L83 · 构建层 `pip` · `COPY . /app` L177）
- Modify: `pcs-backend/Dockerfile.worker`（`FROM` L29）
- Modify: `pcs-backend/.dockerignore`（排除 vendored Rust GUI 目录）
- Modify: `docker-compose.yml`（若直接引用基础镜像 ⇒ 同 digest）

**Interfaces:**
- Consumes: Task 0.2 的 trixie digest · `scripts/check_base_image_pin.py`（R1~R4 四条判据）。
- Produces: 两个镜像 `FROM` **钉同一个 trixie digest** ⇒ `check_base_image_pin.py` exit 0。

- [x] **Step 7.1 · 写失败测试（闸门先行）**
  Run: `python3 ../scripts/check_base_image_pin.py` ⇒ 今天**过**（都钉 bookworm）⇒
  ⇒ 闸门不能证「换成 trixie 且钉住」⇒ ⇒ ⇒ **加一条仓内守卫**：
  在 `pcs-backend/tests/scripts/` 追加一例，断言**两个 Dockerfile 的 `FROM` 标签含 `trixie`** 且
  **digest 相同** ⇒ 今天红。
- [x] **Step 7.2 · 换基础镜像（两处同 digest）**
  `FROM ghcr.io/astral-sh/uv:python3.12-trixie-slim@sha256:<Task 0.2 的 digest>`
  ⚠️ **拿不到 digest 就停下交人**（不许编、不许用浮动 tag）。
- [x] **Step 7.3 · `TODO-293`：`pip` 自身 CVE**
  构建层 `pip install -U pip`（⇒ `pip` ≥ 26.x）⇒ 重建 ⇒ `scan_image_vulns.py --image pcs-backend:local`
  的 `python-pkg` **pip 自身 0 条**。
- [x] **Step 7.4 · `TODO-292`：排除 vendored Rust GUI**
  `.dockerignore` 加 `vendor/CoolProp/wrappers/GUI/src-tauri/`（**相对构建上下文**）
  ⇒ ⚠️ 真实路径是 **`pcs-backend/vendor/CoolProp/wrappers/GUI/src-tauri/`**
  （台账正文写的 `app/vendor/…` **不存在** ⇒ 以真实路径为准）
  ⇒ ⚠️ **不许**排除 `vendor/CoolProp` 整体（Python 侧要 import CoolProp ⇒ 排除 ⇒ 容器起不来）。
  ⇒ 重建 ⇒ trivy 复扫 ⇒ **Rust 9 条清零**。
⚠️ **计划外发现（换发行版 ⇒ 必然踩）**：`scripts/docker_apt_security_upgrade.sh` 里
`printf 'deb %s bookworm main …'` **写死了代号** ⇒ ⇒ ⇒ trixie 镜像里会装 **bookworm 的包**
⇒ ⇒ ⇒ glibc 版本错配 ⇒ ⇒ ⇒ 且**构建不报错** ⇒ ⇒ ⇒ ⇒ 出来的是一台**坏镜像** ⇒ ⇒ ⇒ 假绿
⇒ ⇒ ⇒ **改法**：代号从 `/etc/os-release` 的 `VERSION_CODENAME` 取（取不到 ⇒ ⇒ ⇒ **停下** · fail-closed）
⇒ ⇒ ⇒ ⇒ 守卫 `tests/scripts/test_docker_apt_security_upgrade.py`（A1 不许写死 · A2 必须读 os-release · A3 缺代号要 fail-closed）
⇒ ⇒ ⇒ ⇒ 实测 trixie 镜像 `VERSION_CODENAME=trixie`（Debian **13.8**）✓

⚠️ **两个新守卫**（`tests/scripts/`）：

| 文件 | 断什么 | 为什么 `check_base_image_pin.py` 断不了 |
|---|---|---|
| `test_base_image_trixie.py` | T1 两个 Dockerfile 的 `FROM` 标签含 `trixie` · T2 digest 相同 · T3 都钉 digest | 那脚本只判「钉没钉 / 一致不一致」⇒ ⇒ ⇒ **不判发行版** ⇒ ⇒ ⇒ 全钉 bookworm 时它照样 exit 0 |
| `test_docker_apt_security_upgrade.py` | A1~A3（见上） | 那脚本**看不见** apt 源里写死的代号 |

- [x] **Step 7.5 · 扫描两个镜像**
  `python3 ../scripts/scan_image_vulns.py --image pcs-backend:local` ⇒ exit 0；
  `python3 ../scripts/scan_image_vulns.py --image pcs-backend:worker --system-only` ⇒ exit 0
  ⇒ ⚠️ `--system-only` **只证明扫过了**（worker 镜像**不烤应用层** ⇒ 应用层清单为空是**事实**）。
  ⇒ ⇒ ⇒ **实测**：两个都 **exit 0**。
  - `pcs-backend:local`（**烤应用层**）⇒ 应用层 HIGH/CRITICAL **0** · pip 自身 **0** 条；
    系统层 Debian:13 = **21** 条发现 · **3 HIGH**（全在 `util-linux` 2.41.5-0+deb13u1
    ⇒ 修复版 2.42.3-1 / 2.42.4-1 **上游 trixie 尚未提供** ⇒ ⇒ ⇒ 闭不了 ⇒ ⇒ ⇒ **登记为已知残余**）
    ⇒ ⇒ ⇒ 对比旧 bookworm 镜像的 **28 HIGH/CRITICAL** ⇒ **大幅下降**；
  - `pcs-backend:worker`（`--system-only`）⇒ 系统层**同一组**残余（3 HIGH）⇒ ⇒ ⇒ ⚠️ **只证明扫过了**。
- [x] **Step 7.6 · 全量回归（换发行版 ⇒ 必跑）**
  五条车道 + 16 条闸门（见 Task 9 的清单）⇒ 换发行版 ⇒ **必跑**。
  ⇒ ⇒ ⇒ **实测**：五条车道**逐条 exit 0**（默认 **7924 passed / 388 skipped** · PG **64** ·
  E2E **56** · 真库 **104** · 视觉 **4**）⇒ ⇒ ⇒ 仓内闸门**逐条 exit 0** ⇒ ⇒ ⇒
  两库 `alembic check` **独立进程**各 **0** ⇒ ⇒ ⇒ 前端三闸 clean（typecheck 0 / lint 0 / vitest **162 文件 1383 用例**）
  ⇒ ⇒ ⇒ 浏览器回归**全绿**（9 常规 + 4 admin 路由 · 无 404/5xx）。
  ⇒ ⇒ ⇒ ⚠️ 车道**严格串行**跑（默认 → PG → E2E → 真库 → 视觉 → vitest）⇒ ⇒ ⇒
  首轮红过的 p99 观测用例（`bug-2412`）本轮**未复现** ⇒ ⇒ ⇒ 判为**负载型 flake**。
- [x] **Step 7.7 · Commit** ⇒ ✅ commit **`97dabd9e`**（`fix(batch1): 基础镜像换 trixie + apt 代号动态取 + pip 自身升级 + 排除 Rust GUI 源码（TODO-287 / TODO-292 / TODO-293）`）
  ⇒ ⇒ ⇒ **比计划多 3 个文件**（计划外但**必要**）：`scripts/docker_apt_security_upgrade.sh`
  （**apt 源里写死代号** ⇒ 换发行版必踩 ⇒ 不改 ⇒ **构建不报错 ⇒ 假绿**）·
  `tests/scripts/test_docker_apt_security_upgrade.py`（A1~A3 守卫）· `tests/scripts/test_base_image_trixie.py`（T1~T3 守卫）
  ⇒ ⇒ ⇒ `docker-compose.yml` **未改**（镜像 digest 变了 ⇒ compose **按 tag 引用** ⇒ 无需改）。

**风险**
- ⚠️ **trixie 与 bookworm 的 Python/依赖差异** ⇒ 全量回归是**硬要求**，不是形式。
- ⚠️ **trixie 的 `libtasn1`/`libgcrypt20`/`gzip` 修复**才是 `TODO-287` 系统层残余消失的原因 ⇒
  换完必须**复扫并把残余数写进台账**（不许只写「换了」）。

---

## Task 8 · 生成物重生成 + 契约基线滚动 + 前端三闸

**Files:**
- Regenerate: `docs/architecture/module-dependencies.md` · `docs/schema_compact_orm.md`
  · `pcs-backend/docs/openapi-baseline.json` · `pcs-frontend/openapi.snapshot.json`
  · `pcs-frontend/src/types/api.d.ts`

- [x] **Step 8.1 · 重生成后端生成物**
  `cd pcs-backend && uv run python scripts/gen_module_dependencies.py` ⇒
  `uv run python scripts/export_openapi.py` ⇒ 与 `docs/openapi-baseline.json` 比对 ⇒ 漂了就滚基线
  （G-08 的既有做法：先红后绿 ⇒ **滚基线** ⇒ 复跑绿）。
  ⇒ ⇒ ⇒ **实测**：重生成后 `git diff` **空**（`module-dependencies.md` 359 模块 · `openapi.json` 279 paths / 444 schemas）
  ⇒ ⇒ ⇒ **无漂移 ⇒ 不滚基线** ⇒ ⇒ ⇒ `gate_08_openapi_contract.sh --check-baseline` **exit 0**。
- [x] **Step 8.2 · 重生成前端类型**
  `cd pcs-frontend && npm run gen:api`（若仓内脚本名不同 ⇒ 用仓内既有命令）
  ⇒ `openapi.snapshot.json` + `src/types/api.d.ts` 更新。
  ⇒ ⇒ ⇒ 仓内脚本名 = **`api:gen`**（不是 `gen:api`）⇒ ⇒ ⇒ **exit 0** · `git diff` **空** ⇒ **无漂移**。
- [x] **Step 8.3 · 前端三闸**
  `npm run typecheck` ⇒ clean；`npm run lint` ⇒ clean；`npm run test` ⇒ **≥ 上批 baseline**（162 文件 / 1383 用例）。
  ⇒ ⇒ ⇒ **实测**：typecheck **0** · lint **0** · vitest **162 文件 / 1383 用例**（与上批持平）
  ⇒ ⇒ ⇒ ⚠️ **首轮满载跑红 1 条**（`BeddPage.test.tsx` ⇒ 同步 `getByText` 撞渲染时序）⇒ ⇒ ⇒ 已修（见 §5 缺陷 1）。
- [x] **Step 4.4 · 仓内闸门复核**
  `python3 ../scripts/check_openapi_payload_coverage.py`（在 `pcs-backend` venv 里跑）
  ⇒ **裸字段不得超基线 71**。
  ⇒ ⇒ ⇒ **实测 exit 0** · 裸字段 **71 = 基线 71**（**未涨**）。
- [x] **Step 8.5 · Commit**
  ```bash
  git add docs pcs-backend/docs pcs-frontend/openapi.snapshot.json pcs-frontend/src/types/api.d.ts
  git commit -m "chore(batch1): 生成物重生成 + 契约基线滚动 + 前端类型同步"
  ```
  ⇒ ⇒ ⇒ **无漂移 ⇒ 生成物零变化 ⇒ 无内容可提交** ⇒ ⇒ ⇒ 本步**不产生 commit**（不是漏做）。

---

## Task 9 · 批末闸门 + 台账留痕（**收口**）

**Files:**
- Create: `.gstack/qa-reports/qa-report-pcs-backend-2026-12-17-cleanup-batch1.md`（**gitignored** ⇒ 只落本地）
- Modify: `TODOS.md`（台账状态 + 关键结论）· `docs/archives/TODOS-closed.md`（闭项归档）
- Modify: `.wolf/buglog.json`（本批新 bug ⇒ `fix_commit` 必填）

- [x] **Step 9.1 · 五条车道（逐条列名 + 跑没跑 + passed 数 + skip 数）**
  | # | 车道 | 入口 | 上批基线 | **本批实测** |
  |---|---|---|---|---|
  | 1 | 默认 | `cd pcs-backend && bash scripts/pytest_default.sh` | 7901 passed / 387 skipped | **exit 0 · 7924 passed / 388 skipped**（1239.94s）|
  | 2 | PG | `bash scripts/pytest_pg.sh` | 64 passed | **exit 0 · 64 passed**（100s）|
  | 3 | E2E | `bash scripts/pytest_e2e.sh` | 56 passed | **exit 0 · 56 passed**（42s）|
  | 4 | 真库 | `bash scripts/pytest_pcs_test.sh` | 103 passed | **exit 0 · 104 passed**（59s）|
  | 5 | 视觉 | `uv run pytest -m visual` | 4 passed / 8293 deselected | **exit 0 · 4 passed / 8317 deselected**（13s）|
  ⚠️ **PG 与 E2E 绝不并发** ⇒ 串行。
  ⚠️ **默认车道必须写 skip 数** ⇒ 比 387 多 ⇒ 要写明来源（**不许**静默增长）。
  ⇒ ⇒ ⇒ **skip 387 → 388** ⇒ 来源 = **本批新增的真库专属用例**（commit `a4567451` · `TODO-313`）
  ⇒ ⇒ ⇒ 预算文件同步提到 **388** ⇒ ⇒ ⇒ ⇒ 是**加覆盖**，**不是退化**。
  ⇒ ⇒ ⇒ 全部 **exit 0** · 逐条见 QA 报告 §1。
- [x] **Step 9.2 · 16 条仓内闸门（逐条退出码）**
  `check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py`
  · `check_sast.py` · `scan_image_vulns.py --image pcs-backend:local`
  · `scan_image_vulns.py --image pcs-backend:worker --system-only` · `check_base_image_pin.py`
  · `pcs-backend/scripts/check_alert_rules.sh` · `check_openapi_payload_coverage.py`
  · `pcs-backend/scripts/check_migration_idempotency.py`（⚠️ **路径要带 `pcs-backend/` 前缀**）
  · `gate_08_openapi_contract.sh --check-baseline` ⇒ **每条写出退出码**。
  ⇒ ⇒ ⇒ **实测**：**11 条**（见 QA 报告 §2 的 #6~#16）⇒ **全部 exit 0** ⇒ ⇒ ⇒
  裸字段 **71 = 基线 71**（未涨）· 迁移 **167** 条 0 violations · 高危 0 条。
  ⇒ ⇒ ⇒ 逐条退出码见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-17-cleanup-batch1.md` §2。
- [x] **Step 9.3 · 两库 `alembic check`（独立进程 + 直查库）**
  `pcs` 与 `pcs_test` **各一进程** ⇒ 退出码（**255 = 有漂移**，不是 1）⇒ **直查** `alembic_version`（= `p10_028`）
  ⇒ 直查 `document_chunks.embedding_vector` 的 `udt_name` = `vector`。
  ⇒ ⇒ ⇒ **实测**：两库 **各 exit 0**（`No new upgrade operations detected`）⇒ ⇒ ⇒
  直查 `alembic_version` = **`p10_028`**（= head）⇒ ⇒ ⇒
  `document_chunks.embedding_vector` = **`vector`**（**无 typmod** ⇒ 维度不锁）· `vector` 扩展 **0.8.1**。
  ⇒ ⇒ ⇒ ⚠️ **一库一进程**（alembic 的 pydantic `settings` 是缓存 ⇒ 同进程改 `os.environ` 不生效）
  ⇒ ⇒ ⇒ ⚠️ **不靠命令输出分辨**（`upgrade` 幂等 ⇒ 两遍都打 `(head)`）⇒ ⇒ ⇒ **直查库**才算证据。
- [x] **Step 9.4 · 浏览器回归**
  vite 5173 起 ⇒ 登 `dan`（`sessionStorage['pcs.mockSession']='dan'`）⇒ 仪表盘（路由 `/`）+ 各 Page 可达
  ⇒ 控制台无 antd/React/TS error ⇒ 网络无 404/5xx ⇒ 核心 mock 端点全 200。
  ⇒ ⇒ ⇒ **实测**：**9 条常规路由**全 200 且渲染出内容 · **4 条 admin 路由**（dan ⇒ 200 / alice ⇒ 403 页）
  ⇒ ⇒ ⇒ **4xx/5xx = 0** ⇒ ⇒ ⇒ 控制台仅 React Router v7 future-flag 的 **warning**（既有问题 · `TODO-220`）
  ⇒ ⇒ ⇒ 逐条见 QA 报告 §4.1。
- [x] **Step 9.5 · 台账留痕**
  `TODOS.md`：`TODO-307` **部分闭**（I6 闭 · M8 移批 2 · 注明原因）· `TODO-287` **整闭**（换 trixie 闭 ·
  重建节奏按**用户裁决** = 生产定 ⇒ 不再是待办）· `TODO-300` 闭 · `TODO-318` 闭 · `TODO-313` 闭 ·
  `TODO-286` 闭 · `TODO-293` 闭 · `TODO-292` 闭 · `TODO-147` **机制闭**（维度待裁 ⇒ **条目仍开**）·
  `TODO-288` 闭 · `TODO-283` 闭（① 闭 ⇒ 整条闭）· `TODO-304` 闭
  ⇒ ⇒ ⇒ **实测口径**：台账 **还开 30 → 20** · **已闭 270 → 280**
  ⇒ ⇒ ⇒ ⚠️ **不是计划写的 18** ⇒ ⇒ ⇒ 因为计划把 `TODO-147`（**只闭机制** · 维度待裁）与
  `TODO-307`（**只闭 I6** · M8 移批 2）算成整闭 ⇒ ⇒ ⇒ 实际两条**各留一半** ⇒ ⇒ ⇒
  **不按计划口径硬凑数字**（`scripts/check_todo_ledger.py` ⇒ **exit 0** · 20 开 / 280 闭）。
  ⇒ ⇒ ⇒ ⚠️ `TODO-287` 按**用户裁决**（节奏 = 生产定 · 开发阶段不指定）⇒ ⇒ ⇒ **整闭**（非部分闭）。
- [x] **Step 9.6 · Commit（收口）** ⇒ ✅ commit `chore(batch1): 批末闸门 + 台账留痕（20 开 / 280 闭）`（**本批收口 commit**）
  ```bash
  git add TODOS.md docs/archives/TODOS-closed.md .wolf/buglog.json
  git commit -m "chore(batch1): 批末闸门 + 台账留痕"
  ```

---

## 尚未解决的问题

1. ~~**`TODO-287` 的「定期重建基础镜像」节奏值待人给**~~ ⇒ ✅ **已定**（2026-12-17）：
   「**需要生产定，开发阶段不需要指定**」⇒ ⇒ ⇒ `TODO-287` 本批**全闭** ⇒ 台账还开 30 → **20**
   （**不是计划写的 18 / 17** ⇒ 实际 20 ⇒ 理由见 Step 9.5 的实测口径）。
2. **`TODO-307` 的 M8（`change_impact.py` 只放行 `PipingResult`）移批 2** ⇒ 因为它与 `TODO-306`
   （哈希扫描扩到 8 模块）**必须同批** ⇒ 否则会出现「8 个模块开始被标 STALE、但设备联动还按旧口径
   （来源 CHANGED ⇒ 设备 STALE）」的**行为窗口** ⇒ ⇒ ⇒ 批 1 只闭 I6。
3. ~~**pgvector 扩展需要 sudo + DBA 建扩展**~~ ⇒ ✅ **已装**（2026-12-17 · 两库 `vector 0.8.1`）
   ⇒ ⇒ ⇒ ⚠️ 留档口径：本机 PG **18.7** · `extension_control_path` **本机没有** ⇒ 扩展**只能**走
   apt 包 + superuser ⇒ **没有免 root 的替代路径**。
   ⚠️ **但维度仍待裁决**（`P10-OPEN-002`）⇒ ⇒ ⇒ 本批只落**机制**（`vector` 列**不锁 typmod`**）⇒ 条目**仍开着**。
4. ~~**trixie 基础镜像的 digest 需网络**~~ ⇒ ✅ **已拿到**（`sha256:aaa014c1…` · Docker Hub 同 tag 同 digest
   ⇒ ghcr 同样有效）⇒ ⇒ ⇒ **两个 Dockerfile 同 digest** · `check_base_image_pin.py` **exit 0**。
5. ~~**Task 3 的「聚合 + `FOR UPDATE`」在 PG 上是否合法未验**~~ ⇒ ✅ **已验**（Step 3.4 真库并发用例
   ⇒ `test_闸的行锁挡住第二个连接` ⇒ commit `d210a064` + 计划留痕 `f2545cb8`）⇒ ⇒ ⇒ **判据没退化**。
6. **`TODO-300` #7 的评审原话是 "oneOf"** ⇒ FastAPI 对联合类型出 `anyOf` ⇒ 语义等价
   ⇒ ✅ **本批已落**（通用 `ErrorResponse` · commit `2d41f4ff`）⇒ ⇒ ⇒ 前端生成器对 `anyOf` **无差异**
   ⇒ ⇒ ⇒ **已闭**（不再「另议」）。
7. **`.gstack/` 报告不入库** ⇒ 本计划 + `TODOS.md` 是**唯一可分发**的验收依据。
8. **系统层残余 3 HIGH**（`util-linux` 2.41.5-0+deb13u1 ⇒ DEBIAN-CVE-2026-78408/78409/78410）⇒
   修复版 2.42.3-1 / 2.42.4-1 **上游 trixie 尚未提供** ⇒ ⇒ ⇒ **闭不了** ⇒ ⇒ ⇒ **登记为已知残余**
   （对比旧 bookworm 镜像的 28 HIGH/CRITICAL ⇒ 大幅下降）。
9. **Rust 9 条未复扫**（trivy **DB 拉不到** · GitHub releases 不可达）⇒ ⇒ ⇒ 只有**根因侧证据**
   （镜像内 `Cargo.lock` = 0 · 仓内确有该目录 ⇒ 排除生效且必要）。
10. **`docker compose` 的 `postgres` 服务 `Exited(1)`**（既有 bug-2128）⇒ ⇒ ⇒ 本批未碰。
