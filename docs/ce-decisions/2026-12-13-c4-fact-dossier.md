# C4 裁决单 · 事实底稿（2026-12-13）

> **性质**：**只给事实**。每条列出「现状（可核对的文件:行号）· 关键约束 · 客观可选项 · 影响面 · 缺什么才能定」。
> **不含建议、不排序、不代填**。台账正文来源 = `TODOS.md`（各条 `### TODO-xxx` 段）+
> `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` §C4。
> **采集时点**：2026-12-13 · 仓库 HEAD = `311d12b0`（main）。
> ⚠️ 底稿里所有代码行号以采集时点为准；`TODOS.md` 自述的多处「已过期」订正已按 **2026-12-11 批 A1 实测**采信。

---

## TODO-220 —— react-router v6 → v7

**现状**：
- 前端装的是 **v6**：`pcs-frontend/package.json` → `"react-router-dom": "^6.26.0"`；实测 `node_modules/react-router` = **6.30.6**、`react-router-dom` = **6.30.6**（无 `react-router` 直依赖，走 `react-router-dom` 传递）。
- 路由实现：`pcs-frontend/src/App.tsx:1` `import { RouterProvider, createBrowserRouter } from 'react-router-dom'`；`:60` `const router = createBrowserRouter([` ⇒ **`path:` 条目 55 条**；`:170` `<RouterProvider router={router} />`。
- 全仓**不用** `matchPath` / `matchRoutes` 直接 API（`pcs-frontend/src/**` 内 grep 零命中）⇒ 但 `createBrowserRouter` 内部走的就是 `matchRoutes`。
- `redirect()` **零调用**（实测 `pcs-frontend/src/**` grep 无 `redirect(`）；`useNavigate` / `<Link>` 共 16 处命中（`LoginPage` / `StreamManualWizardPage` / `StreamListPage` / `ProjectWizardPage` / `ReportDefinitionEditorPage` / `ReportDefinitionListPage` / `ReportExecutePage` / `MainLayout`）。
- 浏览器里可见信号：控制台有 React Router 的 **v7 future flag 警告**（`v7_startTransition`）⇒ 记录在 `docs/production-readiness-F4-evidence.md:169-172`。
- 现状处置表：`docs/production-readiness-F4-evidence.md:161-164` 有一行 `react-router | 6.x | 不变 | 2（moderate）`。

**关键约束**（`npm audit --json` 实测 · 2026-12-13 · 只读未改锁文件）：
- `react-router` 包级 severity = **high**，受影响区间 `6.0.0 - 7.18.2`；`react-router-dom` = moderate，区间 `6.0.0-alpha.0 - 7.17.0`。
- 4 条 advisory（与台账一致）：
  | advisory | 严重度 | 内容 | 修复门槛 |
  |---|---|---|---|
  | `GHSA-wrjc-x8rr-h8h6` | moderate | `<Link>`/`useNavigate` 反斜杠绕过 ⇒ open redirect | ≥ 7.18.0 |
  | `GHSA-337j-9hxr-rhxg` | moderate | `deserializeErrors()` 任意构造器注入（SSR hydration 路径）| ≥ 7.18.0 |
  | `GHSA-7m2v-44vx-v55w` | moderate | `redirect()` 路径 tab 字符绕过（绕 CVE-2026-53669 / CVE-2026-40181）| ≥ 7.18.3 |
  | **`GHSA-x8j4-g9rr-8j87`** | **high** | `matchPath`/`matchRoutes` 尾斜杠处理 **多项式时间 ReDoS** | ≥ 7.18.3 |
- `npm audit` 给的 `fixAvailable` = `react-router-dom@7.18.7`，标 `isSemVerMajor: true` ⇒ **跨大版本（v6→v7）**。
- ⚠️ 全仓 npm audit 总数（2026-12-13 实测）= **22 条**（moderate 15 / high 3 / critical 4 / low 0）⇒ 大头在 **dev 依赖**（`@vitest/ui` critical、`cross-spawn` critical×2、`@typescript-eslint/*` moderate×6、`@vitest/mocker` moderate）⇒ **与 react-router 无关**（台账口径是 `npm audit --production`，只算生产依赖）。
- 台账自述的可达性判据（2026-12-11 逐条重判）：#1 需用户可控串喂 `to=`（本仓导航目标全是常量路由 ⇒ 当前不可达）；#2 限 SSR hydration（本仓纯 SPA `createRoot` ⇒ 不可达）；#3 限 `redirect()`（零调用 ⇒ 不可达）；**#4（ReDoS·high）判为「可达但未量化」** —— 因为 `createBrowserRouter` 的路由匹配跑在 `matchRoutes` 上，而**浏览器地址栏路径用户可控**。
- 现有前端测试资产：`pcs-frontend/tests/**/*.test.*` **148 个文件**；`npm run test` = vitest run、`npm run typecheck`、`npm run lint`（自带 `--max-warnings 0`）。

**可选项**（客观做法与后果，不排序）：
- A) **升 v7**（独立重构批）：改 `pcs-frontend/package.json` + 锁文件 ⇒ 需逐条核对 55 条路由 + `RouterProvider`/`createBrowserRouter`/`errorElement`/data API 语义变化 ⇒ 需跑全量 vitest（148 文件）+ typecheck + lint + **浏览器回归**（批末必跑，CLAUDE.md 规定前端有改动 ⇒ 浏览器回归含在批内）。破坏面：v6→v7 破坏性变更（future flag 警告显示行为差异）。
- B) **豁免 + 登记**：写进 `docs/production-readiness-F4-evidence.md` 的处置表；台账要求**理由按 4 条逐条写实**（前 3 条写「当前不可达」+ 触发条件；**第 4 条 high 写「可达但未量化」**）⇒ ⇒ ⇒ 不能沿用「两条都不可达」的旧口径。不改代码 ⇒ 零回归成本，但 high 那条在台账上长期挂着。
- C) **只做影响面量化**：不改版本，先测「多长尾斜杠 URL ⇒ 最坏匹配耗时」/ 定 URL 长度上限（网关/反代层）⇒ 把 #4 从「未量化」变成有数据。仓库里**当前没有**这类测量代码。

**影响面**：`pcs-frontend/package.json` · `package-lock.json` · `src/App.tsx`（路由表）· 8 个用 `useNavigate`/`<Link>` 的页面 · 契约闸 `npm run api:check`（不改 API 则不受影响）· 批末浏览器回归 · `docs/production-readiness-F4-evidence.md` 处置表。

**缺什么才能定**：
- 升级的**时间窗**（是否现在开一个破坏性重构批；是否有版本发布冻结期）。
- 是否有**网关/反代**可加 URL 长度限制（决定选项 C 可行性）⇒ 仓内无网关配置。
- 是否有外部/用户可控的跳转入口（影响 #1/#3 的可达性重判）。

---

## TODO-219 —— 模板产出是纯文本还是 HTML（决定 `autoescape`）

**现状**：
- `pcs-backend/app/services/template_service.py:48` ⇒ `self.jinja = Environment(undefined=StrictUndefined)` ⇒ **未传 `autoescape`** ⇒ Jinja2 默认 `False` ⇒ bandit **B701（HIGH）**。
- 渲染入口 `template_service.py:91-107`（`self.jinja.from_string(body).render(**context)`）。
- **可达性实测（2026-12-13 复核）**：`TemplateService` 在 `app/` 下的引用全部是**同名词**（`PipeCodeTemplateService` / `ProjectTemplateService` / `project_template.py` 的 `ProjectTemplateConfig`）⇒ **真** `TemplateService(` 的实例化只出现在 3 个**测试**文件：`pcs-backend/tests/models/test_htri_template_schema.py`、`pcs-backend/tests/seeds/test_detail_templates.py`、`pcs-backend/tests/services/test_template_service.py`。`app/api/v1/` 下**零** `template_files` 端点 ⇒ **HTTP 路径上不可达**（与台账一致）。
- 豁免落点：`scripts/sast_exemptions.json` **唯一真相源**里**只有 1 条**豁免（`test_id=B701` / `path=pcs-backend/app/services/template_service.py` / `severity=HIGH` / `todo=TODO-219`）⇒ 写明「当前不可达」「打开 autoescape=True 是产品语义变更（模板产出是文本还是 HTML 至今无定义）」。
- 闸门机制：`scripts/check_sast.py` 三条判据 —— **C1** bandit 报的 HIGH 必须在豁免台账里；**C2** 豁免指向的 HIGH 若已不存在 ⇒ 失败（**豁免必须删**）；**C4** 豁免挂的 TODO 必须在 `TODOS.md` 里还开着 ⇒ ⇒ ⇒ **本条一旦从 `TODOS.md` 移除，闸门会红**（`TODOS.md` 台账被裁时必须同步删豁免）。

**关键约束**：
- 打开 `autoescape=True` 会把上下文值里的 `&`/`<`/`>` 转义 ⇒ 现有断言（`tests/services/test_template_service.py`）会红（台账举例：`P&ID` ⇒ `P&amp;ID`）。
- 模板的实际用途：**报表正文**（`template_files` 表 + `TemplateFile` / 报告模板）⇒ 产出既是给人读的文本，也可能被前端直接当 HTML 渲染 ⇒ 这是产品口径，仓内无定义。
- bandit 仍会报 B701 ⇒ 若判定为「文本」，按台账指引需 `# nosec B701` + 注释说明（bandit 豁免写法）。

**可选项**：
- A) **纯文本**（`autoescape=False` 显式声明）：显式写 `Environment(undefined=StrictUndefined, autoescape=False)` + 理由注释 + `# nosec B701` ⇒ bandit 仍报但被 nosec 压掉；**但** `scripts/check_sast.py` 的 C2 判据是「豁免指向的 HIGH 是否还在」⇒ nosec 后 C1（bandit 报出）不再命中 ⇒ 需同步从 `sast_exemptions.json` 删掉这条 ⇒ **必须同时改豁免台账**，否则 C2 红。
- B) **HTML**（`autoescape=select_autoescape(...)` 或 `True`）：模板上下文值被转义 ⇒ 需要同步改 `tests/services/test_template_service.py` 的现有断言（`P&ID` 类）⇒ 影响面 = 模板 service + 其测试 + 下游渲染消费方。
- C) **按产物分型**（如报告正文走文本、HTML 片段走 autoescape）：需在 `TemplateService` 上加参数/按扩展名分流 ⇒ 改动面比 A/B 大，且需定义「产物类型」这第三种口径。

**影响面**：`pcs-backend/app/services/template_service.py` · `pcs-backend/tests/services/test_template_service.py` · `scripts/sast_exemptions.json`（唯一真相源）· `scripts/check_sast.py` 的 C2/C4 判据连带 · 下游模板消费方（报表生成）。

**缺什么才能定**：
- **模板产物的真实消费方式**（前端是否 `dangerouslySetInnerHTML` 渲染模板产出）⇒ 仓内前端**未见**模板渲染页 ⇒ 需产品口径确认。
- 模板文件里是否存在**故意含 HTML 片段**的模板（`template_files` 表当前行数需在真库量）。

---

## TODO-147 —— 是否引入 pgvector + `embedding_vector` 维度

**现状**：
- **没有** pgvector：仓内唯一的 `CREATE EXTENSION` 是 `btree_gist`（`pcs-backend/alembic/versions/p5_0_5_psv_multi_standard.py:45`）⇒ 零 `vector` 扩展。
- `document_chunks.embedding_vector` 的 DB 类型是 **`JSONB`**：`pcs-backend/app/models/system.py:183` ⇒ `Mapped[list | None] = mapped_column(JSONB, comment="pgvector 落库后转 vector")`；对应迁移 `pcs-backend/alembic/versions/dd47298c9c38_v3_1_full_schema_53_tables_adr_0023.py:406`。
- compose 用 **`postgres:18-alpine`**（`docker-compose.yml:3` 与 `:27` 的 `postgres-pgtest`）⇒ **不带** vector 扩展 ⇒ 要装得换镜像（如 `pgvector/pgvector:pg18`）⇒ 动 compose + 部署拓扑。
- `docs/RUNBOOK.md:297-309` 有「§3.3 pgvector 迁移失败」一节，明写「**本仓当前没有 pgvector 依赖**」「本仓的迁移不会因为 pgvector 失败」。
- SPEC 侧：`spec/PCS-SPEC-P10 V1.3.1 …md` 的 **V1.1 修订明确「pgvector 不写死 1536」**；`P10-OPEN-002`「pgvector 的向量维度选择？」⇒ 状态**待确定**（责任人=数据库工程师）。旧 SPEC（`spec/工艺专用…Web版 P10.md:197`）仍写 `ALTER TABLE document_chunks ADD COLUMN embedding vector(1536)` ⇒ **旧 SPEC 与权威 V1.3.1 冲突**。
- **零下游影响**：`app/` 下**无任何一处**真的调 embedding（台账实测）；架构守卫 `pcs-backend/tests/architecture/test_no_direct_ai_sdk.py` **禁止** import `openai`/`ollama`/`vllm`/`langchain`。
- 历史裁决：2026-12-11 用户已裁「**维持现状**（不建扩展、不改列类型）」⇒ 本条**保持开启**只做事实订正。

**关键约束**：
- 建扩展 = 换 Postgres 镜像 ⇒ 动 `docker-compose.yml` 两处 + 可能影响 CI（`.github/workflows/` 只有 `check-api-drift.yml`）⇒ 属于**改部署拓扑**。
- 改列类型 JSONB→vector 需要**迁移**（`alembic/versions/`）⇒ 触发 CLAUDE.md 的「ORM vs 迁移漂移」纪律（两库各跑一次 `alembic check` + 直查库）。
- `docs/RUNBOOK.md` §3.3 的现存文本假设「无 pgvector」⇒ 装了扩展后该节要改。

**可选项**：
- A) **继续不装**（维持现状）：`embedding_vector` 保持 JSONB ⇒ 零迁移零 compose 改动；代价 = SPEC §3.2.1(2)「`CREATE EXTENSION IF NOT EXISTS vector`」持续偏离 ⇒ 偏离登记保持在案。
- B) **装扩展但先不改列类型**：换镜像（如带 vector 的 pg18 变体）⇒ `CREATE EXTENSION IF NOT EXISTS vector` 落进迁移 ⇒ 列仍 JSONB ⇒ 后续改列时零扩展依赖；代价 = 换镜像本身是部署拓扑改动 + 需回归全库。
- C) **一次做完**（装扩展 + 改列类型 + 定维度）：需要先定维度（见下）⇒ 维度数不可从仓内推导 ⇒ 依赖真用的 embedding 模型。

**影响面**：`docker-compose.yml`（2 个 postgres 服务 + 部署文档）· `pcs-backend/app/models/system.py:183` · `pcs-backend/alembic/versions/`（新迁移）· `docs/RUNBOOK.md` §3.3 · `docs/deploy-prerequisites.md` · CI（若有 PG 车道镜像引用）。

**缺什么才能定**：
- **维度数值**：仓内零 embedding 调用 ⇒ 只能由「将来实际用的 embedding 模型」决定（OpenAI text-embedding-3 = 1536；本地模型各不同）⇒ 需人指定模型或明示「按模型动态定」。
- **是否已有本地 embedding 推理设施**（GPU / Ollama / vLLM）⇒ `P10-OPEN-001`（GPU 资源是否申请）状态**待确认** ⇒ 本条实际依赖那条。

---

## TODO-150 —— AI 端点的权限模型

**现状**：
- AI 端点共 **5 个**，全在 `pcs-backend/app/api/v1/ai/routes.py`：`/ai/intent`（`:131`）· `/ai/knowledge-search`（`:148`）· `/ai/equipment-recommend`（`:164`）· `/ai/explain`（`:180`）· `/ai/document-extract`（`:196`）。
- 每个端点的依赖**只有两个**：`user: Annotated[_Actor, Depends(current_actor)]`（认证）+ `_guard: Annotated[None, Depends(_ai_egress_guard)]`（出口守卫）⇒ **零角色闸** ⇒ 契约里**没有 403 分支**（只有 401 / 501 / 503）。
- `_ai_egress_guard`（`routes.py:73`）三条 503：`AI_ENDPOINT_NOT_CONFIGURED`（`:103`）· `AI_INTERNAL_CIDRS_INVALID`（`:111`）· `AI_ENDPOINT_NOT_INTERNAL`（`:119`）。
- 角色闸的**现有工具**：`pcs-backend/app/api/v1/config.py:111` `require_roles(user, *allowed_roles)`（抛 `PcsError`）。
- **三份角色词表**（`TODOS.md` TODO-150 / ADR-0050 §① 自述已漂移）：
  - 全局/token 白名单 `ALLOWED_ROLES` = **7 值**（`config.py:93-103`）：`DESIGNER` `PROCESS_CONTROLLER` `REVIEWER` `APPROVER` `SYSTEM_ADMIN` `VIEWER` `CHECKER`。
  - 项目级 `VALID_PROJECT_ROLES` = **6 值**（`pcs-backend/app/services/user_project_service.py:42-49`）：`DESIGNER` `CHECKER` `APPROVER` `REVIEWER` `VIEWER` `PROJECT_LEAD`。
  - ADR-0050 §② 的**能力表**（`docs/adr/0050-…md:141-150`）8 行含 `DATA_ADMIN`（**不在** `ALLOWED_ROLES`）。
- ADR-0050 状态 = **proposed（待评审）**（`docs/adr/0050-…md:3`）⇒ `can_sign()` 尚未落地（`can_sign` 在 ADR 里是设计，`app/` 内无实现）。
- SPEC 已落一段口径：**`spec/PCS-SPEC-P10 V1.3.1 …md` §3.2.1(1.1)**（V1.3.2 新增 · 2026-12-11）⇒ **预留期 = 认证即可**；**真开 AI 前 = 强制落角色闸**（连同 403 补进契约）作为**上线前置**；**不写死角色集合**。

**关键约束**：
- 「真开 AI」是触发点 ⇒ 现在定角色集合与 ADR-0050 一起定，避免冲突（SPEC 已如此规定）。
- 契约无 403 分支 ⇒ 加角色闸要同时改 OpenAPI（`routes.py` 的 `_AI_501` 响应表）+ 重新滚契约基线（`export_openapi.py` → `gen-api-types.sh` → `check-api-drift.sh`）。
- `ALLOWED_ROLES` 是**模块级常量**（`config.py:86-93` 的注释明写这是为防「手抄一份漏一个」而提的）⇒ 新增角色闸应复用 `require_roles(user, *ALLOWED_ROLES)` 或指定子集。
- `DATA_ADMIN` 的归属未收敛（`ALLOWED_ROLES` 里没有；`admin_users.py:190` 有注记）⇒ 角色集合一旦写死会固化这个分歧。

**可选项**（每种都只列做法与客观后果）：
- A) **按全局角色白名单**：复用 `ALLOWED_ROLES`（7 值）⇒ 任何已登录用户仍可调（除无 token）⇒ 契约要加 403 分支但实际不拦。
- B) **按全局角色子集**（例如只允许部分角色）⇒ 需要在仓内**新增一份**该子集常量（`config.py`）⇒ 与 ADR-0050 能力表的一致性需对齐。
- C) **按项目角色 + 项目授权**（走 `user_projects` 的 `VALID_PROJECT_ROLES` + 项目级守卫）⇒ 需要项目上下文（AI 端点当前无 `project_id` 概念）⇒ 端点签名要变。
- D) **与 ADR-0050 的能力位对齐**（如 `can_create`/`can_review` 之外的第三位 `can_use_ai`）⇒ 依赖 ADR-0050 落地（现为 proposed）⇒ 时间上串行。

**影响面**：`pcs-backend/app/api/v1/ai/routes.py`（5 个端点 + `_AI_501` 契约表）· `pcs-backend/app/api/v1/config.py`（`require_roles` / 可能新增常量）· OpenAPI 契约 + `pcs-frontend` 生成的 `api.d.ts`（`npm run api:gen` + 漂移闸 `check-api-drift.sh`）· SPEC §3.2.1(1.1) 需同步（写死角色集合的场合）· 与 ADR-0050 的关系。

**缺什么才能定**：
- **AI 能力挂在哪个角色上**（产品/权限语义）⇒ 三份词表尚未收敛。
- **是否按项目隔离**（AI 是全局能力还是项目级能力）。
- ADR-0050 的评审与落地时间 ⇒ 决定是「先定角色集合」还是「等 ADR-0050 一并落」。

---

## TODO-206 —— `project_templates` 的运营与发布流程

**现状**：
- 模型：`pcs-backend/app/models/config_domain.py:195-275` `ProjectTemplate`。
  - `status` 默认 `ProjectTemplateStatus.DRAFT.value`（`:234-236`），CHECK `ck_project_templates_status` = `('DRAFT','PUBLISHED','OBSOLETE')`（`:266-269`）⇒ **3 值词表，不是** config 资产那套 5 态。
  - `asset_id` FK → `config_assets.asset_id`，**nullable**（`:237-239`）⇒ 本批模板**不挂** config 资产 ⇒ 「与治理状态机重复」只剩这**一半**。
  - 另有 `unit_system` / `bedd_defaults_json` / `pipe_code_template_id` 等列。
- 词表：`pcs-backend/app/core/enums.py:247` `class ProjectTemplateStatus`（`DRAFT`/`PUBLISHED`/`OBSOLETE`；注释 `:251` 明写「模板**不走** config 资产那套审核流」）。
- config 资产治理层：`config_domain.py:64-71` `ConfigAsset.status` 默认 `"DRAFT"`（`ConfigStatus`）+ `asset_subtype`（`String(30)`，注释列的取值 = `PIPE_CLASS`/`STREAM_SYMBOL`/`PIPE_CODE_TEMPLATE`）⇒ **无 `PROJECT_TEMPLATE` 取值**。
- config 资产**有**完整状态机端点（`pcs-backend/app/api/v1/config.py`）：`POST /assets`（`:215`）· `/assets/{id}/submit`（`:295`）· `/approve`（`:319`）· `/publish`（`:349`）· `/obsolete`（`:390`）⇒ 角色闸：建/提交 = `DESIGNER`/`PROCESS_CONTROLLER`/`SYSTEM_ADMIN`（`:222`/`:302`）；**批准/发布/下架** = `PROCESS_CONTROLLER`/`SYSTEM_ADMIN`（`:330`/`:359`/`:397`）⇒ 仓内**已有一套「谁发布」的角色先例**。
- 模板侧端点（`pcs-backend/app/api/v1/project_templates.py`）：`GET /project-templates`（`:49`，**只列 `PUBLISHED`**，`require_roles(user, "SYSTEM_ADMIN")` 在 `:64`）· `POST /projects/{project_id}/apply-template`（`:68`，`SYSTEM_ADMIN` 在 `:93`）⇒ **没有发布端点、没有下架端点**。
- 唯一写 `PUBLISHED` 的地方：`pcs-backend/scripts/seed_project_templates.py`（`:277` 建行 · `:289` 写 `PUBLISHED`；`:251` 另有 `status="PUBLISHED"` 的 config 资产行）。
- 两库 `project_templates` 都是 **0 行**（台账实测）⇒ 「已发布」无现状可参照。
- `config_state_machine.py`（`pcs-backend/app/services/config_state_machine.py`）= config 资产那套 5 态机（`SUBMIT/APPROVE/REJECT/PUBLISH/OBSOLETE`）。

**关键约束**：
- 词表已定 3 值（`DRAFT`/`PUBLISHED`/`OBSOLETE`）且有 CHECK ⇒ 若改词表要写迁移。
- 两条真相源并存：`ProjectTemplate.status`（3 值）与 `ConfigAsset.status`（5 态）⇒ 若模板挂 config 资产，则两套状态机要同步 ⇒ 需要定义映射。
- 现有 API 的 `GET` 只列 `PUBLISHED` 是**有意为之**（`:60-62` 注释：避免用户选到「没人审核过」的模板）⇒ 若允许 `DRAFT` 模板可见，这条要改。

**可选项**：
- A) **模板独立运营**（不挂 config 资产）：补「建/发布/下架」三个端点 + 角色闸（可参照 config 资产的 `PROCESS_CONTROLLER`/`SYSTEM_ADMIN` 先例）⇒ `asset_id` 继续留空、`asset_subtype` 不加值 ⇒ 改动面小，但「模板要不要审核」这道闸由谁定仍要写。
- B) **模板挂 config 资产**（`asset_id` 填上 + `asset_subtype` 加 `PROJECT_TEMPLATE`）⇒ 复用 5 态机与 approve/publish/obsolete 端点 ⇒ 需要定义 `ProjectTemplate.status` 与 `ConfigAsset.status` 的**单一真相源**（或明确「模板状态派生自资产状态」）。
- C) **继续只由 seed 写 PUBLISHED**（运营流程 = 运维改脚本 + 重跑 seed）⇒ 零代码，但发布动作不可审计、无发布人、无下架入口。
- D) **下架语义**：用 `OBSOLETE`（模板词表已有）还是别的（软删 / 从 `GET` 结果里排除）⇒ 影响「已用过模板的项目」是否受影响。

**影响面**：`pcs-backend/app/models/config_domain.py`（`ProjectTemplate` + `ConfigAsset.asset_subtype`）· `pcs-backend/app/api/v1/project_templates.py`（增删端点 + 角色闸）· `pcs-backend/app/api/v1/config.py`（若走 B 需确认资产端点能否承载模板）· `pcs-backend/scripts/seed_project_templates.py`（若发布流程变了，seed 要改）· `pcs-backend/app/core/enums.py`（`ProjectTemplateStatus`）· OpenAPI 契约 + 前端 `api.d.ts`（`GET /project-templates` 的过滤口径）· 迁移（若改词表 / 加 `asset_subtype` CHECK）。

**缺什么才能定**：
- **谁建模板**（谁有「起草」权）与**谁发布**（谁有「上架」权）—— 需组织角色定义（现有端点已用 `SYSTEM_ADMIN`，但 `config_assets` 的发布先例是 `PROCESS_CONTROLLER`/`SYSTEM_ADMIN` ⇒ 两个先例并存）。
- **模板要不要走审批**（若走 ⇒ 谁审）⇒ 这是流程语义，仓内无。
- **下架后已应用模板的项目怎么办**（数据语义）。

---

## TODO-224 —— 周期性备份（RPO ≤ 30 min）

**现状**：
- **唯一的备份手段是一条手动命令**：`pcs-backend/scripts/backup_restore_drill.py --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump`（`docs/RUNBOOK.md:96-98`；脚本真路径 = `pcs-backend/scripts/backup_restore_drill.py`，台账已订正「仓根 `scripts/` 下没有这个文件」）。
- **零周期机制**：全仓无 cron / systemd timer / compose 备份服务（实测 `**/*.{yml,yaml,sh,service,timer,toml}` 中「cron」只命中 `docker-compose.yml` 的**注释**与 `vendor/`）；`docs/RUNBOOK.md:106` 自述「上面的命令**要人去跑** ⇒ ⇒ ⇒ 全仓**没有** cron / systemd timer / 备份服务」。
- 演练脚本做的是**校验性** dump→restore→断言（恢复库 revision == code head · `alembic check` exit 0 · 关键表行数一致），任一不满足则**非零退出**（`pcs-backend/scripts/backup_restore_drill.py:1-13`）。
- ⚠️ **worker 镜像里没有 `pg_dump`** ⇒ 不能把备份塞进 ARQ worker 的 cron（台账订正）⇒ 备份必须跑在**宿主或专用备份容器**。
- ⚠️ 演练脚本自身的三条历史缺陷已修（buglog bug-2232「`backup_restore_drill.py` **零测试**」⇒ 已补 `pcs-backend/tests/scripts/test_backup_restore_drill.py`（11 条 · 打桩 `_run`/`_scalar` ⇒ 不用真 PG）· bug-2234「断言①文案说 == code head，代码比的是源库」⇒ 现比 **code head**（独立进程跑 `alembic heads`）· bug-2236「行数比对在 dump 之后读源库 ⇒ 并发写入即误报丢数据」⇒ 现取 **dump 之前**的计数（`before`））⇒ 失败即**非零退出**。
- 现状与 SPEC 的差距：SPEC 要求 **RPO ≤ 30 min / RTO ≤ 2h**（`spec/PCS-SPEC-P10 V1.3.1 …md:1043`）⇒ RTO 侧**实测 7 秒达标**（F5-T2），**RPO 侧不达标**（`docs/production-readiness-F5-evidence.md:73`「RPO 无界」）。
- ⚠️ 演练脚本默认 **dump 落临时目录** ⇒ `docs/deploy-prerequisites.md:11-12` 明写「同批交付的 `backup_restore_drill.py` **产不出可留存的备份**（dump 落在临时目录 ⇒ 演练完连恢复点都不剩）」⇒ 要留恢复点**必须显式传 `--keep-dump`**。
- **SPEC 已有的备份策略口径**（可参照的「既有决策」）：`P10-OPEN-004`「生产环境的备份策略是否已有标准？」⇒ 建议 = **每日全量 + 每 15 分钟 WAL 日志**，RPO ≤ 30 min，责任人 = 运维工程师，状态 **已确认**（`spec/PCS-SPEC-P10 V1.3.1 …md:1437`）。旧 SPEC 同条（`spec/工艺专用…Web版 P10.md:630`）措辞相同。
- 发布清单已把「留恢复点」列为 **⓪ 不可跳过**（`docs/deploy-prerequisites.md:8`）。

**关键约束**：
- 周期 ≤ 30 min ⇒ 若按 SPEC 的「每日全量 + 每 15 分钟 WAL」⇒ 需要 **WAL 归档**（`archive_mode` + `archive_command`）⇒ 改 Postgres 配置 + 存储后端 ⇒ 与「装什么 / 存哪」两个问题耦合。
- 若只做周期全量 dump ⇒ 周期必须 ≤ 30 min ⇒ 全量 dump 每 30 min 一次的成本/IO 需评估。
- 存本机 = 同一次故障就没了 ⇒ 异机/对象存储是「真正的恢复点」。

**可选项**（每项只列做法 + 客观代价）：
- A) **宿主 cron**（调 `backup_restore_drill.py --keep-dump`）：改动最小（新增 crontab 文件或文档命令）⇒ 但 cron 不在仓内 ⇒ 属部署物（Dockerfile/compose 无 cron 容器 ⇒ 需在宿主配）。
- B) **systemd timer**（同样调脚本）：同上 + 需要 `.timer`/`.service` 单元文件 ⇒ 同样属部署物。
- C) **compose 里加 `backup` 服务**（新镜像/新 service，带 cron 或循环执行）：⇒ 改 `docker-compose.yml` + 需能装 `pg_dump` 的镜像（worker 镜像没有）⇒ 部署拓扑变更。
- D) **WAL 归档 + 周期全量**（按 SPEC `P10-OPEN-004`）：⇒ 改 Postgres 配置（`archive_mode` 等）+ 备份存储 + 恢复演练要新增「PITR」路径 ⇒ 覆盖面最大。
- E) **维持现状（不落周期机制）** ⇒ 2026-12-11 用户已裁「**暂不考虑周期备份**」⇒ 本条保持开启。

**影响面**：`docker-compose.yml`（若 C）· `pcs-backend/scripts/backup_restore_drill.py`（可能要拆出「只备份」与「演练」两个模式）· `docs/RUNBOOK.md` §1.4 / §3.5 · `docs/deploy-prerequisites.md` ⓪ · `docs/release-checklist.md` §二 ⑤ · `docs/production-readiness-F5-evidence.md` · Postgres 配置（若 D）。

**缺什么才能定**：
- **备份存哪**（本机 / 异机 / 对象存储）⇒ 取决于可用的存储设施与凭据（仓内无）。
- **能跑 cron / systemd 的宿主**是否存在 ⇒ 决定 A/B/C 可行性。
- **WAL 归档的接受度**（需不需要 PITR，还是全量 dump 够）⇒ 影响是否要改 Postgres 配置。
- **保留份数 / 保留天数**。

---

## TODO-225 —— 装不装 Alertmanager（告警静默 / 升级路径）

**现状**：
- 监控栈 = **Prometheus + Grafana 两个容器**（`docker-compose.yml:273` `prom/prometheus:v3.5.0` · `:301` `grafana/grafana:12.1.0`）⇒ **无 Alertmanager 容器**。
- `deploy/prometheus/prometheus.yml` **全文无 `alerting:` 段** ⇒ 无路由/接收器配置；文件里明写「⚠️ **告警不外发**（人裁 2026-11-24 · 裁决 ⑤）⇒ ⇒ ⇒ **不配 Alertmanager** ⇒ ⇒ ⇒ 告警只出现在 Prometheus 自己的 `/alerts` 面板」。
- 告警规则 **6 条**（`deploy/prometheus/rules.yml`）：`BackendDown`（`:35`，for 2m）· `BackendHighErrorRate`（`:44`，5m）· `BackendHighLatency`（`:55`，5m）· `ArqQueueBacklog`（`:68`，10m）· `ArqQueueUnmeasurable`（`:88`，5m）· `StateMachineTransitionFailures`（`:97`，5m）。
- 规则**有**可执行断言：`deploy/prometheus/rules.test.yml`（203 行 · `promtool test rules` ⇒ SUCCESS）。
- **静默路径不存在**：`web.enable-admin-api = false` ⇒ `POST /api/v1/silences` ⇒ **404**（`docs/production-readiness-F5-evidence.md:16`）⇒ 且 compose 的 prometheus `command:`（`:296-298`）**只**给了 `--storage.tsdb.path` 与 `--storage.tsdb.retention.time=15d` ⇒ **未**显式写 `--web.enable-admin-api=false` ⇒ 该值来自**镜像默认**（Prometheus 默认 `false`）。
- **热重载**：`web.enable-lifecycle` 默认 false ⇒ 改规则**不能热重载** ⇒ 只能重建容器（台账记录）。
- ⚠️ **运行中栈的现场证据已不可复现**（2026-12-12 订正）：`pcs-prometheus-1` 那套栈已不存在 ⇒ 「触发/恢复」的可复现证据只剩 `promtool test rules`（合成输入）⇒ 重新演练时**必须重跑**。
- SPEC 验收标准第 6 条：「监控告警演练成功，**静默与升级验证**」⇒ 当前**不可能达成**（`docs/production-readiness-F5-evidence.md:42-44`）。
- 顺带：`docs/release-checklist.md:159` 的「告警接收人」格已注明「⚠️ 无 Alertmanager ⇒ 告警只在面板上 ⇒ TODO-225」。

**关键约束**：
- 装 Alertmanager = **新增一个 compose 服务**（`prom/alertmanager:vX`）+ 写 `alertmanager.yml`（route + receiver）+ 在 `prometheus.yml` 加 `alerting: alertmanagers:` ⇒ 改部署拓扑（需回归 compose 起来 + 规则断言仍绿）。
- 接收器类型需定（邮件 / webhook / IM）⇒ 依赖可用的外发通道与凭据 ⇒ 邮件还要 SMTP（`P10-OPEN-003`「SMTP 服务器」状态 **待确认**）。
- 开 `--web.enable-admin-api` 也能静默，但 `/api/v1/admin/tsdb/*` **可删 TSDB** ⇒ 安全面变大（且 Prometheus **不映射宿主端口**，`:271` 「不映射宿主端口 ⇒ 只在 compose 内网可达」⇒ 暴露面限于 compose 内网）。
- `docs/RUNBOOK.md` 已有 Prometheus 相关章节；`docs/deploy-prerequisites.md` 有「附 · 监控栈」一节（`:252`）。

**可选项**：
- A) **装 Alertmanager**：一次解决静默 + 升级两条路；代价 = 多一个容器 + 接收器配置 + 需要外发通道（SMTP/webhook）。
- B) **只开 `--web.enable-admin-api`**：能静默；代价 = TSDB 删除面暴露（限于 compose 内网）+ **仍无升级**（没人被通知）。
- C) **维持现状**：告警只落面板 ⇒ 人得盯面板；SPEC 第 6 条验收仍不达成。
- D) **装 Alertmanager 但先不配接收器**（只落 `/alerts` 面板 + 静默能力）⇒ 比 A 少一步外部依赖，但「升级」仍不达成。
- 2026-12-11 用户已裁「**暂不落**（不装 Alertmanager）」⇒ 本条保持开启。

**影响面**：`docker-compose.yml`（prometheus 服务加 `alerting` 依赖 + 新 alertmanager 服务）· `deploy/prometheus/prometheus.yml`（加 `alerting:` 段）· 新增 `deploy/alertmanager/alertmanager.yml` · `deploy/prometheus/rules.test.yml`（断言是否要扩展到接收器链路）· `docs/RUNBOOK.md` · `docs/deploy-prerequisites.md`「附 · 监控栈」· `docs/release-checklist.md` §四「告警接收人」格。

**缺什么才能定**：
- **告警外发通道**（SMTP？webhook？企业 IM？）与凭据 ⇒ `P10-OPEN-003` 状态**待确认** ⇒ 依赖 IT。
- **告警接收人角色**（`P10-OPEN-005`「告警通知对象」建议 = 系统管理员 + 值班运维，状态**待确认**）⇒ 与 TODO-226 耦合。
- 是否有可用的**外部监控/日志平台**要接管（若有，Alertmanager 可能不需要）。

---

## TODO-226 —— 应急联系人（真实人员，不代填）

**现状**：
- 模板**已就位**：`docs/release-checklist.md:147-164` §四「应急联系人（**模板 · 待人填**）」，表格 **8 行**（`:151-160`）：
  | 角色 | 姓名 | 联系方式 | 响应时限 | 备注 |
  |---|---|---|---|---|
  | 值班工程师（一线）| | | 首响 ≤ 15 min | |
  | 升级联系人（二线）| | | ≤ 30 min | |
  | 研发负责人（三线）| | | ≤ 60 min | |
  | DBA（库 / 迁移）| | | | |
  | 运维（部署 / 镜像）| | | | |
  | **备份接收人** | | | | ⚠️ 周期性备份缺失 ⇒ TODO-224 ⇒ 备份**没人收** |
  | **告警接收人**| | | | ⚠️ 无 Alertmanager ⇒ 告警只在面板上 ⇒ TODO-225 |
  | **上线批准人**（Go/No-Go 签字）| | | | 见 `docs/go-no-go-template.md` |
- 表格**全部空着**；`docs/release-checklist.md:23`（验收表第 3 条）与 `:40`（第 8 条）都标 ❌ **TODO-226**。
- 台账要求填的 5 项内容：① 值班角色（按角色即可，名字可后补）② 升级路径（二线→负责人）③ 各角色联系方式（电话 / IM）④ **备份与告警的接收人** ⑤ 谁有权批准上线（Go/No-Go 签字人）。
- ⚠️ **④ 被 225 + 224 阻塞**（2026-12-11 订正）：告警侧无外发出口 ⇒ 填了也收不到；备份侧无周期机制 ⇒ 填了也没有东西可收 ⇒ **④ 现在填是空的** ⇒ **①②③⑤ 不依赖这两条，可先填**。
- SPEC 验收标准第 8 条 = 「应急联系人明确」（`docs/release-checklist.md:40`）。

**关键约束**：
- **代填 = 编造**（`TODOS.md` 明写）⇒ 姓名与联系方式只能由人给。
- `docs/release-checklist.md:162-163` 自己的口径：「**『按角色』先定下来**（名字可后补）⇒ ⇒ ⇒ 但**接收人不能空**」。
- Go/No-Go 签字模板已存在：`docs/go-no-go-template.md`。

**可选项**（就「填法」而言，客观做法）：
- A) **只填角色，不填姓名**（①②③⑤ 的角色层 + 响应时限；姓名字段留待后补）⇒ 满足「按角色即可」的口径。
- B) **全表填实名**（含电话/IM）⇒ 需人提供真实联系方式。
- C) **①②③⑤ 先填 + ④ 标注「待 224/225 落地」** ⇒ 与台账订正一致 ⇒ ④ 那两行保留但注明机制缺失。

**影响面**：`docs/release-checklist.md` §四（唯一落点）· `docs/production-readiness-F5-evidence.md` F5-T3 段（填完后要回填结论）· `docs/release-checklist.md` §⓪ 与 §一 的 ❌ 标记（填完要改状态）· 与 TODO-224 / TODO-225 的耦合。

**缺什么才能定**：
- **真实人员信息**：姓名 + 电话/IM（仓库里**完全没有**，且**不许**代填）。
- 每个角色的**响应时限**是否照模板（15 / 30 / 60 min）还是另定。
- 「上线批准人」在单人开发现实下是谁。

---

## TODO-287 —— 镜像系统层残余 6 条 HIGH/CRITICAL（换发行版 vs 显式接受 + 重建节奏）

**现状**：
- 两个生产镜像的 `FROM` 都**已钉 digest**：`pcs-backend/Dockerfile:83` 与 `pcs-backend/Dockerfile.worker:29` ⇒ 都是 `ghcr.io/astral-sh/uv:python3.12-bookworm-slim@sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58` ⇒ **Debian 12 bookworm**。
- 系统层漏洞由**构建时装 apt 安全更新**吸收：`pcs-backend/scripts/docker_apt_security_upgrade.sh`（**fail-closed**：apt 连续失败 3 次 ⇒ 构建失败）⇒ 两个 Dockerfile 都调它（脚本 docstring 明写「钉 digest 修不了这个 ⇒ 钉住只是**冻结**（冻结住 28 条漏洞）」）。
- 残余（台账实测 · `scripts/scan_image_vulns.py`）：系统层 HIGH/CRITICAL **29 → 6** ⇒ 残余 6 条：`gzip` 1.12-1 · `libtasn1-6` 6.5.3-1+deb12u1 · `libgcrypt20` 1.10.1-3（**这 3 个的修复只在 trixie**）· `openssl` ×3（3.0.22-1~deb12u2 已装 ⇒ 余下 3 条属别的 CVE 组合）。
- 扫描工具是 **OSV**（不是 trivy；trivy 在本机拿不到 —— `scripts/scan_image_vulns.py:1-23`）⇒ **首次要联网拉漏洞库**。
- 闸门形态（**关键约束**）：系统层**不设「= 0」的闸**（`scripts/scan_image_vulns.py:28-34`：应用层 HIGH/CRITICAL = 0 是判据；系统层**报告全部**，处置结论写进证据文档）⇒ 理由写在脚本 docstring：「会逼人做**假的承诺**」⇒ **不许**把系统层写成「必须 0」。
- 钉法守卫：`scripts/check_base_image_pin.py`（R1–R4）：每个 `Dockerfile*` 的 `FROM` 必须钉 digest · **全部钉同一个** · compose 引用的基础镜像也钉同一个 · 每个 Dockerfile 都得被 compose 用上 ⇒ ⇒ ⇒ **换发行版需同步改 digest 并保持一致**。
- 基础镜像**仓库源**：`ghcr.io/astral-sh/uv`（**不是** Debian 官方镜像）⇒ 「换 trixie」= 找 `uv:python3.12-trixie-slim` 变体（存在与否需实测）⇒ digest 需重新解析。
- 「定期重建基础镜像」的节奏**未定**（`TODO-221` 原文第 2 条 · 已归档在 `docs/archives/TODOS-closed.md:8437+`）⇒ 属**流程**（发布节奏）。
- 现状口径（`docs/production-readiness-F4-evidence.md`）：系统层 62 条（CRITICAL 3 / HIGH 26 / MODERATE 29 / LOW 4）⇒ 处置结论 = 登记 TODO-221（现已闭 · 残余转 TODO-287）。

**关键约束**：
- 换发行版 = **生产部署拓扑变更** ⇒ 需完整回归（compose 起得来 + 迁移 + 车道 + 浏览器回归），且 Python 依赖在 trixie 上的兼容性需实测（`uv sync --frozen` 的 wheel 可用性）。
- 系统层**没有「= 0」的闸** ⇒ 「显式接受这 6 条」在闸门层面**不需要改任何代码**（只需在证据文档登记）⇒ 这是「接受」这条路线的**低代码成本**事实。
- 「重建节奏」若定为周期性 ⇒ 需要有人/有 CI 触发重建 + 扫描 ⇒ 仓内**无 CI 流水线**（`.github/workflows/` 只有 `check-api-drift.yml`；CI/CD 已按单人开发裁决**放弃**）⇒ 节奏 = **人工流程**。

**可选项**：
- A) **换发行版到 trixie**：需改两个 `Dockerfile` 的 `FROM` + **重解 digest** + 更新 `check_base_image_pin.py` 的期望（所有 Dockerfile 同一 digest）⇒ 需回归 + trixie 上的 wheel/依赖实测。
- B) **显式接受这 6 条**：在证据文档登记风险（写清哪 6 条 · 为什么接受 · 什么条件下重新评估）⇒ **零代码改动**（系统层本无 = 0 闸）⇒ 风险留在台账上。
- C) **接受 + 定期重建节奏**（B + 定节奏）：节奏靠人工（无 CI）⇒ 需要写进某份运维文档（如 `docs/RUNBOOK.md`）或发布清单。
- D) **接受 + 换镜像源/镜像变体（不换发行版）**：看是否有 trixie 之外的 debian-slim 变体带更新包 ⇒ 同样受 R1–R4 约束。

**影响面**：`pcs-backend/Dockerfile` · `pcs-backend/Dockerfile.worker` · `scripts/check_base_image_pin.py`（期望 digest + 「同一 digest」判据）· `docker-compose.yml`（若 compose 直接引用基础镜像 —— 当前 worker 改为自建，需复核）· `scripts/scan_image_vulns.py`（判定结论落 `docs/production-readiness-F4-evidence.md` 或新证据文档）· `docs/RUNBOOK.md`（若定节奏）· 全量回归（应用层 + PG/E2E 车道 + 浏览器回归，因镜像变）。

**缺什么才能定**：
- **重建节奏**（多久重建一次 / 触发条件）⇒ 属发布流程，仓内无。
- **是否有资源做发行版升级的回归**（单人开发 + 无 CI ⇒ 回归成本全在人）。
- trixie 上依赖是否可用（需实测，仓内无记录）。

---

## TODO-148 —— 内网网段清单（IT 提供）

**现状**：
- **机制已 100% 落地**（2026-12-11 批 A1 实测）：
  - `pcs-backend/app/core/ai_cidr.py:53` —— `INTERNAL_CIDRS` 解析（必须是逗号分隔 CIDR，例 `10.0.0.0/8,192.168.0.0/16`）⇒ 非法即启动报错（`pcs-backend/app/api/v1/health.py:93` 的 `INTERNAL_CIDRS` 非法分支）。
  - `pcs-backend/app/api/v1/ai/routes.py:73` `_ai_egress_guard` —— **每次 AI 请求时**的出口守卫（因为 `ai_enabled` 是运行时开关 ⇒ 「启动时校验」在 AI 默认关时是空转）⇒ 三个 503 码：`AI_ENDPOINT_NOT_CONFIGURED`（`:103`）· `AI_INTERNAL_CIDRS_INVALID`（`:111`）· `AI_ENDPOINT_NOT_INTERNAL`（`:119`）。
  - 配置落点：`pcs-backend/.env.example:27-28`（`AI_ENDPOINT=` / `INTERNAL_CIDRS=10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`）⇒ ⚠️ **这行是示例值**（RFC1918 私有段），不是真实内网。
  - `pcs-backend/app/services/system_setting_service.py:66` —— DB 侧 `system_settings.ai_endpoint`（**优先于** env）。
  - `docs/deploy-prerequisites.md:210-250`「附 · AI 内网出口配置（TODO-148 · **真开 AI 前**才需要）」，含三项 503 的说明与「改了要重启（不是运行时开关）」。
- `.env.example` 里的 `ADMIN_GROUP:SYSADMIN` 已订正为 `SYSTEM_ADMIN`（`SYSADMIN` 不在 `ALLOWED_ROLES` ⇒ 照抄会登录 403 `INVALID_ROLE`）。
- 现有告警：`pcs-backend/app/api/v1/health.py:93` 注释指向 `INTERNAL_CIDRS` 非法。

**关键约束**：
- **清单本身不影响本批交付**（机制已在）⇒ 本条只剩「内容」。
- 网段**越宽越危险**（`docs/deploy-prerequisites.md:239`：它决定「AI 能不能把数据发出去」）⇒ 填 RFC1918 全段等于「私有网随便发」。
- `INTERNAL_CIDRS` 是**部署级配置** ⇒ 改了要重启。

**可选项**（就「清单怎么给」而言）：
- A) **沿用 `.env.example` 的 RFC1918 默认值**（`10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`）⇒ 零改动，但等于「所有私有网都算内网」。
- B) **填真实内网网段**（IT 给）⇒ 更精确 ⇒ 需要 IT 提供清单。
- C) **填更窄的清单**（只填 AI 服务所在的网段）⇒ 需知道 AI 服务的实际地址规划。

**影响面**：`pcs-backend/.env.example` · `docs/deploy-prerequisites.md`「附 · AI 内网出口配置」· 部署 env（每环境）· `pcs-backend/app/core/ai_cidr.py`（若要改解析口径）。

**缺什么才能定**：
- **真实内网网段**（IT 提供 —— `P10-OPEN-010`「内网 CIDR 清单」责任人=运维工程师，状态**待确认**）⇒ 仓库里没有。
- AI 服务将部署在哪个网段（决定是 C 还是 B）。

---

## TODO-026 —— P5 模块平铺字段 / `data_sheet_json` 展开（**范围**裁决）

**现状**：
- `pcs-backend/app/models/calc.py` 里 **13 个结果类**带 `input_json`/`output_json` 容器 ⇒ 其中**只有 `CoolingTowerResult`** 额外有 `data_sheet_json`（`:1064` · DICT-007 §SUP-012 的 14 子结构 · 类注释 `:1000-1004`）。
- 实测（2026-12-13 · 按类逐个扫 `input_json`/`output_json`/`data_sheet_json`）：**带 `data_sheet_json` 的只有 `CoolingTowerResult`**；带 `input_json`+`output_json` 但**无** `data_sheet_json` 的有 **12 个**：`FlashResult` · `PipeNetworkResult` · `PumpResult` · `FlareSystemResult` · `VesselResult` · `TwoPhaseResult` · `SepEquipResult` · `HeatResult` · `CvResult` · `RestrictionResult` · `PsychroResult` · `ThermosiphonCirculationResult`。
  ⚠️ 台账原文写「其余 **12** 个仍是纯容器」⇒ **与实测一致**（13 − 1 = 12）。台账另列的「Vessel:424 · SepEquip:677 · Heat:703 · Cv:831 · Restriction:943 · Flare:400 · PipeNetwork:139」为 2026-12-11 复核的**列定义行**，与本次逐类扫描结论不冲突（两套都是「无 data_sheet_json」）。
- SPEC 侧的**原始计划口径**：`spec/PCS-DICT-ALL-003 V3.4.md:131`「⏭️ **P5 各模块开发时** ⇒ vessel / heat / cv / restriction / flare / cooling / sep / filtration / open_channel 逐个展开平铺字段或 `data_sheet_json` ⇒ **9 表** ⇒ 各模块开发时顺带」⇒ **cooling 已做** ⇒ 剩 **8 表**。
- `spec/工艺专用…Web版 P3.md:547`「TODO-026 | P5 模块平铺字段/data_sheet_json 展开（**9 表**）| P5 各模块开发期」。
- DICT-007 的**增补文档**（SPEC 已定义好 JSON 结构的部分）：`spec/PCS-DICT-007-SUP-004`（CV/RESTRICTION 平铺字段 + 阀门设计条件等）· `SUP-005` · `SUP-006` · `SUP-011`（PUMP `turbine_data_sheet_json`）· `SUP-012`（COOLING，已落）· `SUP-013` · `SUP-014`（COST_EST）。⇒ **不是所有模块的 JSON 结构都已定义**（需逐个查 SUP 文档是否覆盖）。
- 模板可抄：`CoolingTowerResult`（`calc.py:1000-1080`）已按 DICT-007 §SUP-012 加了 14 子结构。
- 关联债务：`TODO-048`（`CostEstResult` 缺列 · `RecordMixin`）· `TODO-024`（`equipment_list` 补 ~56 列）· `TODO-025`（`pump_results` 补 6 列 · **已在 P4 Task 0 落**）。

**关键约束**：
- 加列 = **写迁移**（`alembic/versions/`）⇒ 触发「ORM ↔ 迁移」漂移纪律（两库各跑 `alembic check` + 直查库）。
- 「平铺字段」与「`data_sheet_json`」是**两种形状**：前者是**真·列**（可查、可索引），后者是 JSONB 容器（查询受限）⇒ 选哪种是**产品/查询需求**驱动的，不是实现偏好。
- 已落 `pump_results` 的 6 列先例（`TODO-025`）说明「平铺」这条路在别的表上已走通。
- SPEC 的 9 表清单与仓内 13 个结果类**不是同一个集合**（仓内还有 `FlashResult`/`TwoPhaseResult`/`ThermosiphonCirculationResult` 等不在 P5 清单里）⇒ 「范围」的歧义正在这里。

**可选项**（就范围而言，客观做法 + 后果）：
- A) **按 SPEC 原清单做完 8 表**（vessel / heat / cv / restriction / flare / sep / filtration / open_channel）⇒ 与 SPEC 一致 ⇒ 但 8 表 × (JSON 结构 + 迁移 + ORM + 测试) 量大 ⇒ 台账已提示「裁完可能再拆 2–3 批」。
- B) **按仓内 12 个无 `data_sheet_json` 的类全做**（含 SPEC 清单外的 `Flash`/`TwoPhase`/`Thermosiphon`）⇒ 与仓内实际缺口一致 ⇒ 但**超出 SPEC 授权** ⇒ 需要 SPEC 修订登记。
- C) **先做「平铺字段」子集**（先不加 JSONB 容器，只加常用查询列）⇒ 改动面小、可分批 ⇒ 但与 SPEC 的「`data_sheet_json` 展开」不完全对齐。
- D) **按模块开发顺带**（SPEC 原意：各模块开发时顺带）⇒ 不单独开批 ⇒ 但当前没有 P5 模块开发排期 ⇒ 等于不落地。

**影响面**：`pcs-backend/app/models/calc.py`（8~12 个类）· `pcs-backend/alembic/versions/`（多次迁移）· `spec/PCS-DICT-007-SUP-*`（JSON 结构来源）· `pcs-frontend/src/types/api.d.ts`（契约派生类型 ⇒ 需 `npm run api:gen` + 漂移闸）· `scripts/check_openapi_payload_coverage.py`（裸字段 ≤ 基线）· SPEC 修订登记。

**缺什么才能定**：
- **哪些模块现在就要用**（业务侧需求）⇒ 无查询需求时展开即无用债。
- **平铺字段 vs JSONB** 的取舍：是「可查询」还是「保结构」优先。
- **每个模块的 JSON 结构**是否已在 `PCS-DICT-007-SUP-*` 里定义（未定义的需先补 SPEC）。

---

## TODO-040 —— PIPE_NET 完整版（reactflow / 布局 / 环路检测 / 序列化）

**现状**：
- **前端**：`pcs-frontend/src/pages/pipe_net/PipeNetTopologyPage.tsx`（**232 行**）⇒ **手写 SVG**；文件头注释（`:8-9`）明写「V1：手写 SVG 渲染节点 + 边；**不引入 reactflow**（依赖 ~200KB，留 PIPE_NET 完整功能时再装；本任务为**骨架**）」。
- `pcs-frontend/package.json` ⇒ **无** `reactflow` / `@xyflow/react` / `dagre` / `elkjs` 依赖（实测：过滤 `reactflow|react-flow|dagre|elkjs|xyflow` ⇒ **零命中**）。
- 前端类型 `pcs-frontend/src/types/pipeNet.ts`（**44 行**）⇒ `PipeNetNode`（`node_id`/`tag_number`/`label`/`kind`（EQUIPMENT|JUNCTION|INLET|OUTLET）/`x`,`y` 0..100 画布坐标）· `PipeNetEdge`（`edge_id`/`pipe_no`/`from_node_id`/`to_node_id`）· `PipeNetGraph` · `PipeNetValidation`（`orphans`/`duplicate_tags`/`cycles: string[][]`）。⚠️ 文件头 `:9-10` 有 TODO：`V1 极简版前端 mock props shape；P5-1 PipeNetTopology 端点冻结后由 src/types/api.d.ts 替换` ⇒ **当前形状是 mock props**，不是契约。
- 前端校验是 **mock**：`PipeNetTopologyPage.tsx:49` `defaultValidation` ⇒ 只找**孤立点** + **重复 tag**；`:48` 注释明写「**V1 mock 校验**」⇒ **环路检测前端没有**（`cycles` 字段在类型里但不由这段算出）。
- **后端已有相当能力**（与台账「PIPE_NET 完整版」的表述有出入）：
  - `pcs-backend/app/services/pipe_net/topology_service.py`（11.1K）⇒ `validate_topology(inp)`（`:225`）+ `_count_components` ⇒ **后端有拓扑校验**。
  - `pcs-backend/app/services/pipe_net/solver_service.py`（34.9K）⇒ 含 **`_find_independent_loops`**（环路检测）· `_find_lca` · `_hardy_cross_step`（流量分配迭代）· `_reconstruct_pressures` · `_build_edge_solvers` · `solve_network` ⇒ **后端求解器已有 Hardy-Cross + 环路处理**。
  - `pcs-backend/app/services/pipe_net/pipe_net_persist.py`（6.4K）+ `surge_pressure.py`（6.5K）。
  - `pcs-backend/app/api/v1/pipe_net.py`（366 行）⇒ **只有 1 个端点**：`POST /solve`（`:279-284`）⇒ **没有拓扑 CRUD / 序列化端点**。
  - 模型 `pcs-backend/app/models/calc.py:130-140` `PipeNetworkResult` ⇒ 只有 `input_json` / `output_json` **两个 JSONB 容器**（无平铺列、无独立 topology 表）。
- SPEC 侧：`spec/PCS-REQ-2026-DF-001：P4模块数据流架构规范.md` 定义了 PIPE_NET 的数据流（`PIPE → PIPE_NET`、拓扑含 `pipe_record_id` 引用 `PipingResults`、`dependency_type` 四值、`PIPE_NET` 不重复计算单管压降）；`spec/PCS-DICT-007…md:77-78`「第五部分：PIPE_NET 模块（pipe_network_results）·（V2.0 原有内容：`topology_json` / `convergence_log_json` / `flow_distribution_json`）」⇒ **SPEC 的三个 JSON 容器与仓里单个 `input_json`/`output_json` 不是一一对应**。
- 口径差异：台账原文只写「`package.json` 无 reactflow/dagre/elkjs 依赖；`PipeNetTopologyPage.tsx` 仍手写 SVG」⇒ **前端侧属实**；但「完整版」若含后端，仓里**已有求解器与环路检测** ⇒ **真正缺的是**：前端的 reactflow 图形编辑 + 自动布局 + 环路可视化 + **拓扑的持久化/序列化端点** + 与 `api.d.ts` 契约对齐。

**关键约束**：
- 装 reactflow（~200KB，按页面注释的估计）⇒ 影响前端 bundle 与 `package.json`/`package-lock.json`。
- 前端 `PipeNetGraph` 是 **mock props shape** ⇒ 接真后端要先定**契约**（拓扑 JSON 的形状、节点/边的 ID 约定）⇒ 需 SPEC + OpenAPI + `api.d.ts` 滚基线。
- 后端 `PipeNetworkResult` 只有两个 JSONB 容器 ⇒ 「序列化」要么塞进 `input_json`，要么加列/加表（迁移）。
- SPEC 说拓扑里要有 `pipe_record_id` 引用 `PipingResults`（`PCS-REQ-2026-DF-001`）⇒ 前端节点/边模型**当前没有**这个字段 ⇒ 契约要加。
- `P5-1 PipeNetTopology` 端点是 SPEC 提到的待冻结点（`pipeNet.ts:9-10` TODO）⇒ 与 `P5` 排期耦合。

**可选项**（就范围而言）：
- A) **只做前端图形层**（reactflow + dagre 自动布局 + 环路高亮），数据仍走 mock props / 现有 `POST /solve` ⇒ 不动后端契约 ⇒ 范围最小。
- B) **前端图形层 + 拓扑持久化端点**（增 CRUD + 序列化 API + `PipeNetworkResult` 存储形状定案）⇒ 前后端同批 ⇒ 需迁移（若加列/表）+ 契约滚基线。
- C) **先只对齐契约**（定拓扑 JSON 形状 + 后端 `topology_json`/`convergence_log_json`/`flow_distribution_json` 三容器落地 + 前端类型改契约派生）⇒ 不装 reactflow ⇒ 把「图形化」留到下一批。
- D) **维持现状**（骨架 + mock）⇒ 零成本，但 SPEC 的 PIPE_NET 完整功能始终缺。

**影响面**：`pcs-frontend/package.json` + 锁文件 · `pcs-frontend/src/pages/pipe_net/PipeNetTopologyPage.tsx` · `pcs-frontend/src/types/pipeNet.ts`（→ `api.d.ts`）· `pcs-backend/app/api/v1/pipe_net.py`（端点）· `pcs-backend/app/services/pipe_net/` · `pcs-backend/app/models/calc.py:130`（存储形状）· `alembic/versions/`（若加列/表）· SPEC `PCS-REQ-2026-DF-001` + `PCS-DICT-007` 第五部分 · 浏览器回归（前端改动）。

**缺什么才能定**：
- **PIPE_NET 完整版要包含哪些**（图形编辑？持久化？求解器前端化？）—— 需产品/业务范围定义。
- **拓扑 JSON 的权威形状**（SPEC 的三容器 vs 仓里的 `input_json`/`output_json`）⇒ 需 SPEC 裁决。
- 是否有真实管网项目要用（决定优先级）。

---

## TODO-238 —— ADR-0025 的传播机制（不存在）

**现状**（台账逐条实测 · 2026-12-06 批 A）：
- `pcs-backend/app/services/cia_engine.py:248` `propagate_to_equipment` 是**唯一**把来源状态联动到设备行的函数 ⇒ `:262` 第一行 `if record_type != "PipingResult": return 0` ⇒ **只处理 PIPING**。
- `pcs-backend/app/services/equip_list/source_resolver.py:36-45` `_MODULE_DISPATCH` = **8 个模块**：`PUMP` `VESSEL` `HEAT` `PSV` `CV` `COOL_TOWER` `PSYCHRO` `OPEN_CHANNEL` ⇒ **PIPING 不在其中** ⇒ 同步路径写不出 PIPING 的设备行 ⇒ 两条路互不相交 ⇒ **传播函数在生产上永远返回 0**。
- `cia_engine.py:132` `scan_stale` ⇒ `:135` `for cls in (PipingResult,)` ⇒ **只扫 `PipingResult`**，且**从不调** `propagate_to_equipment`。
- cron 侧：`pcs-backend/app/workers/cia_tasks.py` ⇒ `scan_stale_incremental`（`:18`，每 1 分钟）· `scan_stale_full`（`:31`，每 5 分钟）⇒ **都只调 `engine.scan_stale()`** ⇒ **定时任务不触发设备联动**。
- `cia_engine.py:482` `mark_stale_then_propagate` ⇒ 另一入口 ⇒ 只被 `pcs-backend/app/api/v1/change_impact.py:323` 调用 ⇒ **手动**确认变更才联动。
- `scan_attempts` 参数（`cia_engine.py:253` 默认 0）⇒ **无任何调用方传值** ⇒ ADR-0025 的「CIA 扫描失败 3 次 ⇒ `actual_data_status=NEED_RECALC`」分支**永不触发**（`cia_engine.py:287` 判 `>= 3`）。
- `equip_list.auto_sync_enabled`（`pcs-backend/app/services/system_setting_service.py:38`）⇒ 系统设置默认值 ⇒ **零消费方**（实测：全仓只有该定义 + `pcs-frontend/src/mocks/systemSettings.ts` 一处 mock）。
- 前端已有「同步中」标记（批 A · TODO-014 落地）：`pcs-frontend/src/pages/equip/EquipmentListPage.tsx:74`（ADR-0025 的「设备同步中」标记注释）· `:112`（文案「同步中」）· `:253`（「不显示任何标记」（不是「同步中」，是「不知道」））。
- ADR-0025 本身（`docs/adr/0025-equipment-eventual-consistency-window.md`，status **accepted** · 2026-09-01）要求：cron 1 分钟增量 + 5 分钟兜底全量 ⇒ ≤ **5 分钟**窗口；扫描失败 3 次 ⇒ `NEED_RECALC` + 审计 `CIA_NOTIFIED`/`SCAN_FAILED` + 告警；设备一览表发布时必须等扫描完成或显式声明窗口期。

**关键约束**：
- ADR-0025 是 **accepted** ⇒ 现在实现的「≤5 分钟窗口」在**语义上是空的**（设备行几乎永远 CHECKED ⇒ 「同步中」要么不出现、要么长期为真）。
- 扩展传播到 8 个模块 ⇒ 需要 `_MODULE_DISPATCH` 成为**共享真相源**（它现在在 `equip_list` 包内，是**同步路径**的映射，不是传播路径的）⇒ 需要提取/共享。
- `scan_attempts` 需要**真的记录扫描次数**（cron 得记录）⇒ 需要一个持久化位置（DB 列？`audit_logs`？内存？）⇒ 现在**无**。
- `auto_sync_enabled` 零消费 ⇒ 要么接线（= 设备行当独立记录走 CIA），要么明确废弃该设置项。

**可选项**（台账已列 ①②③，补充客观后果）：
- A) **扩展 `propagate_to_equipment` 到 8 个模块**（把 `_MODULE_DISPATCH` 提成共享真相源）⇒ 传播链真的通 ⇒ 「≤5 分钟窗口」才有意义 ⇒ 改动面：`cia_engine.py` + `source_resolver.py` + 设备行来源映射 + 测试。
- B) **设备行当独立记录走 CIA**（不靠来源联动）⇒ 设备行自己被扫描、自己 STALE ⇒ 不依赖传播链 ⇒ 需定义「设备行」的 CIA 参与方式（`source_module` 值域要扩到含 PIPING？）。
- C) **A + B 的混合**（部分模块传播、部分独立）⇒ 需逐模块裁决。
- 附属：`scan_attempts` 的**来源**（cron 计数存哪 / 谁传）⇒ 未定；`auto_sync_enabled` 是否接线 / 废弃 ⇒ 未定。

**影响面**：`pcs-backend/app/services/cia_engine.py` · `pcs-backend/app/services/equip_list/source_resolver.py` · `pcs-backend/app/workers/cia_tasks.py` · `pcs-backend/app/api/v1/change_impact.py:323` · `pcs-backend/app/models/equipment.py`（`source_module` / `actual_data_status`）· `pcs-backend/app/services/system_setting_service.py:38` · `pcs-frontend/src/pages/equip/EquipmentListPage.tsx`（标记语义）· 设备数据一致性相关测试。

**缺什么才能定**：
- **联动范围**（哪些模块算「来源变化 ⇒ 设备行变化」）—— 台账明写这是**产品语义**。
- **设备行的独立性**（设备行是「派生」还是「独立事实」）⇒ 决定 A/B。
- `scan_attempts` 的**计数来源与持久化位置**。

---

## TODO-240 —— ADR-0025 的发布期要求（发布窗口期）

**现状**：
- ADR-0025（accepted）原文两条（`docs/adr/0025-equipment-eventual-consistency-window.md`）：
  - 「**设备一览表（EQUIP_LIST）发布时**（P1.2 交付物）必须**等待 CIA 扫描完成或显式声明接受窗口期**」；
  - 「设备一览表发布的 **SPEC-P1 V1.3 §3.2.5** 需**声明窗口期**」。
- 批 A（TODO-014）**只做了前端标记**（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx`）⇒ **发布流程本身未实现** ⇒ 台账明写「不在本批范围（⇒ ⇒ ⇒ 登记在此，不假装做了）」。
- **设备一览表侧无发布端点**：`pcs-backend/app/api/v1/equip_list.py` 的端点 = `GET ""`（`:159`）· `GET /{equipment_id}`（`:239`）· `DELETE /{equipment_id}`（`:282`）· `POST /{equipment_id}/sync`（`:376`）· `POST` bulk_sync（`:446`）⇒ **无 publish / release 端点** ⇒ 「发布时等扫描」这个闸**当前无处可挂**。
- 与 TODO-238 **强耦合**：扫描链路本身不触发设备联动 ⇒ 「等待扫描完成」现在**没有意义**。
- `SPEC-P1 V1.3 §3.2.5` 这条 SPEC 文本在 `spec/` 里**未搜到**（grep `3.2.5` + 「窗口/发布」只命中 P3 的 `P3-OPEN-011` 表）⇒ SPEC 侧引用可能已漂移（版本号需核对）。
- `equipment_list.actual_data_status` 的枚举（`pcs-backend/app/models/equipment.py:169-174`）= `NOT_ENTERED`/`PENDING_CONFIRM`/`CONFIRMED`/`NEED_RECALC`（`ActualDataStatus` native enum，注释明写「（ADR-0025）」）⇒ `NEED_RECALC` 已在列（零 schema 变更）。
- ADR-0025 还要求：扫描完成写 `audit_logs.action=CIA_NOTIFIED`（`cia_engine.py:289` 已实现该写法）。

**关键约束**：
- **顺序依赖**：TODO-240 依赖 TODO-238（传播链修好才有「等扫描完成」这个概念）。
- **无发布端点** ⇒ 要么新增发布端点（带闸），要么把闸加在**别的发布机制**上（若设备一览表作为**交付物**发布，则闸应挂在交付物发布流程上 —— 仓内有 `deliverable_service.py` 与 `deliverables.py` 端点族）⇒ **落点不同，代价差别大**。
- ADR 是 **accepted** ⇒ 「不实现」是**持续偏离**，不只是「未做」。
- `docs/release-checklist.md` 是发布前清单（§一 逐条核对 SPEC §3.2.7 的 9 条）⇒ 若窗口期声明要进发布流程，release-checklist 是天然落点。

**可选项**：
- A) **等 238 修完再做**（台账建议）⇒ 顺序：238 → 240。
- B) **只在发布清单里加一条人工声明**（不改代码）⇒ 「显式声明接受窗口期」由**人在发布确认里写** ⇒ 落点 `docs/release-checklist.md`（或 `docs/go-no-go-template.md`）⇒ 零代码，但依赖人执行。
- C) **新增发布端点并挂闸**（发布时真跑一次扫描 / 等扫描完成 / 显式传窗口期参数）⇒ 需要先确定「设备一览表怎么发布」（现在无发布端点）⇒ 范围可能显著超出 TODO-240。
- D) **改 SPEC-P1 §3.2.5 的口径**（若该条已漂移）⇒ SPEC 修订登记。

**影响面**：`pcs-backend/app/api/v1/equip_list.py`（若加发布端点）· 交付物发布链（`app/api/v1/deliverables.py` / `app/services/deliverable_service.py`）· `docs/release-checklist.md` · `docs/go-no-go-template.md` · SPEC-P1 §3.2.5（版本核对 + 可能修订）· ADR-0025 的符合性。

**缺什么才能定**：
- **「设备一览表发布」在仓里的确切机制**（无发布端点 ⇒ 走交付物？走导出？）⇒ 需产品/业务确认。
- **窗口期长度**（ADR 说 ≤5 分钟；「显式声明接受窗口期」能声明多长？由谁批？）⇒ 未定。
- TODO-238 的联动范围裁决（前置依赖）。

---

## TODO-286 —— RBAC 审计 / 限流下沉 `services`（触发条件未到）

**现状**：
- 三个函数现居 **`pcs-backend/app/api/v1/_rbac_audit.py`**（**159 行**）：`audit_target_is_lane()`（`:42`，pytest 下该不该写审计行的判据 = 真实连接 `current_database()`/`current_schema()`，先做 URL 预筛，fail-closed）· `write_rbac_audit_row()`（写 `RBAC_DENIED` 审计行，独立 session，best-effort）· `record_rbac_denial()`（per-IP 滑动窗口限流 ⇒ 返回是否超限 ⇒ 调用方回 429）。
- 限流参数（`_rbac_audit.py:38-39`）：`RBAC_DENIED_LIMIT = 5` · `RBAC_DENIED_WINDOW_S = 60.0`（注释：「F-P3-001 #5 · checklist 锁定 >5/min」）。
- 搬家的理由（文件头 `:1-16`）：这三件事**全是 I/O** ⇒ 按「带行为的留 services · 纯数据下沉 core/schemas」的口径**不属于 `core`**（`core` 是零依赖叶子层）⇒ 批 A3-3 搬到 api 层 ⇒ `core` 零向上依赖 ⇒ **`_ALLOWED_CORE_CROSS_LAYER` allowlist 整个删除**。
- 层图（`pcs-backend/tests/architecture/test_imports.py:3-13`）：`api → services · schemas · models · db · core`；`workers → services · schemas · models · db · core`；`services → schemas · models · db · core`；`schemas → core`；`models → db · core`；`db → core`；`core → core（只许自己）`⇒ **例外清单 = 空**（`:50-60`）⇒ 守卫是**真禁**不是「例外撑着」。
- 关键推论（`test_imports.py:38-42` 的口径②）：**`workers` 是顶层（与 `api` 平级）** ⇒ ⇒ ⇒ **worker 不能 import api** ⇒ ⇒ ⇒ 若 worker 侧要写 RBAC 审计，**唯一去处 = `services`**（不是 `core`）。
- 现状**自洽**（api 层自用 ⇒ 不违反任何层规则）⇒ 台账判风险 ⭕ **低**。
- 断言守卫：`tests/test_rbac_audit.py` 钉住行为（搬家不是重写 ⇒ 阈值/审计字段/车道隔离早退**逐字保留**）。

**关键约束**：
- 下沉到 `app/services/rbac_audit.py` 是 **`api → services`**（合法方向）⇒ **零层图改动** ⇒ 成本低。
- 但**现在下沉 = 把 api 层的东西搬去一个还没有消费者的层**（YAGNI）⇒ 台账明写「本批**不预做**」。
- **触发条件**：worker 侧出现 RBAC 审计/限流需求。仓内 `app/workers/` 目前**无** RBAC 审计调用（实测 `_rbac_audit` 只在 api 层）。

**可选项**：
- A) **现在下沉**到 `app/services/rbac_audit.py`（api 侧改为 import）⇒ 零层图改动 · 零行为变化（测试钉住）⇒ 但为一个不存在的消费者建层（YAGNI）。
- B) **维持现状**（等真有 worker 需求再搬）⇒ 现状自洽 · 零成本。
- C) **现在下沉且同时给 worker 接上**（即认定 worker 需要）⇒ 范围更大（要先有 worker 侧需求）。

**影响面**：`pcs-backend/app/api/v1/_rbac_audit.py`（→ `app/services/rbac_audit.py`）· `pcs-backend/app/api/v1/_exception_handlers.py`（异常处理器注册处一起搬 —— 台账指出 `core/errors.py` 搬家时**异常处理器注册处一起搬**）· `pcs-backend/tests/test_rbac_audit.py`（import 路径变更）· `pcs-backend/tests/architecture/test_imports.py`（层图不变 ⇒ 无需改）。

**缺什么才能定**：
- **worker 侧是否会需要 RBAC 审计/限流**（触发条件）⇒ 仓内无此需求 ⇒ 需人判断未来是否会做（与「worker 侧也要写」的假设是否成立）。
- 若会，需要**先有的具体 worker 场景**（哪个任务、哪类拒绝）⇒ 才能判断下沉是够还是还要改接口。

---

## 附 · 交叉事实速查

| 事实 | 位置 |
|---|---|
| 仓内唯一的 `CREATE EXTENSION` = `btree_gist` | `pcs-backend/alembic/versions/p5_0_5_psv_multi_standard.py:45` |
| Postgres = **18**（compose `postgres:18-alpine` · 开发库 `18-main`） | `docker-compose.yml:3,27` |
| 基础镜像 = `uv:python3.12-bookworm-slim` + 已钉 digest（2 处同 digest） | `pcs-backend/Dockerfile:83` · `Dockerfile.worker:29` |
| 镜像漏洞扫描 = OSV（trivy 拿不到）· 应用层 HIGH/CRITICAL=0 有闸 · 系统层无闸 | `scripts/scan_image_vulns.py:1-34` |
| SAST 豁免唯一真相源（现只有 1 条 · B701/TODO-219）· C1/C2/C4 三判据 | `scripts/sast_exemptions.json` · `scripts/check_sast.py:15-20` |
| 前端路由 = `createBrowserRouter`（`App.tsx:60`）· 55 条 path | `pcs-frontend/src/App.tsx` |
| 前端测试 = 148 个 `*.test.*`（`pcs-frontend/tests/**`） | — |
| 层图七层 · **例外清单为空** | `pcs-backend/tests/architecture/test_imports.py:3-60` |
| 告警规则 **6 条**（`deploy/prometheus/rules.yml`）· 有 `rules.test.yml` 断言 | — |
| compose 监控栈 = Prometheus + Grafana（**无 Alertmanager**） | `docker-compose.yml:273,301` |
| SPEC 已有的备份策略口径：**每日全量 + 每 15 分钟 WAL · RPO ≤ 30 min**（`P10-OPEN-004` 已确认） | `spec/PCS-SPEC-P10 V1.3.1 …md:1437` |
| SPEC `P10-OPEN-005` 告警通知对象 = 系统管理员 + 值班运维（**待确认**） | 同上 `:1438` |
| SPEC `P10-OPEN-010` 内网 CIDR 清单 = IT 提供（**待确认**） | 同上 `:1443` |
| SPEC `P10-OPEN-002` pgvector 维度（**待确定**）· V1.1 明确「不写死 1536」 | 同上 `:1435` · `:14` |
| 仓库无 CI 流水线（`.github/workflows/` 只有 `check-api-drift.yml`） | — |

---

## 附 · 本底稿**没有**回答的（需人给的输入清单）

1. **真实人员信息**：应急联系人 8 个角色的姓名 + 联系方式（TODO-226）· Go/No-Go 签字人。
2. **真实内网网段**（TODO-148）· AI 服务所在网段。
3. **告警外发通道**（TODO-225）· SMTP / webhook / IM 的可用性与凭据（`P10-OPEN-003` 待确认）。
4. **备份存储位置与保留策略**（TODO-224）· 是否有 WAL 归档设施（`P10-OPEN-004` 已有口径「每日全量 + 15 分钟 WAL」，但机制未落）。
5. **模板产物的产品口径**（TODO-219：文本 or HTML）· 模板是否含故意的 HTML 片段。
6. **角色语义**（TODO-150）· AI 能力挂哪个角色 · 是否按项目隔离 · 与 ADR-0050（proposed）的收敛时序。
7. **模板运营流程**（TODO-206）· 谁建 / 谁发布 / 谁审 / 下架语义 / 下架后已应用项目怎么办。
8. **发布与重建节奏**（TODO-287）· 镜像定期重建周期；TODO-240 的发布窗口期长度与批准人。
9. **范围语义**（TODO-026 / TODO-040）· 哪些模块/哪些能力现在就要 · 平铺字段 vs JSONB 的取舍。
10. **发布/时序约束**（TODO-220）· 是否有版本冻结期 · 是否有网关可加 URL 长度限制。
11. **触发条件判断**（TODO-286）· worker 侧是否会需要 RBAC 审计。
12. **资源/回归成本**（TODO-287 / TODO-226 / TODO-225）· 单人开发下能承担的回归与运维投入。
