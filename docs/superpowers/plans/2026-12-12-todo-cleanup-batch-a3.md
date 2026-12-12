# 批 A3 —— 三条「例外 / 占位」清零（含未解决 1-6 **全部**本批解决）

> 前置：批 A2 段二（`272186e0`）已闭。
>
> **进度（2026-12-12）**：
> - **A3-1（T1 · 前端占位清零 + workspace 选择器）—— ✅ 已落地 · QA 闸门跑完**
> - **A3-2（T2 · schemas 下沉 + enums 全量迁移 + 7 层守卫）—— ⏳ 未开工**
> - **A3-3（T3 + T4 · core 清零 + task_names + 行为回归）—— ⏳ 未开工**

## Context（实测 · 2026-12-12）

| 条 | 台账原描述 | **实测** |
|---|---|---|
| `167` | 前端 76 处占位 id | **真面 = 9 页面文件 / 30 处**。`src/mocks/` 的 36 处是 **mock 自己的本地常量**（`src/mocks/seed/ids.ts:29` 自定义）⇒ 不是 `env.ts` 的消费者 ⇒ **不在范围** ⇒ 原「79 处」是**口径错** |
| `234` | `schemas` / `workers` 不受管 | `workers → {core,db,models,services}` ⇒ 零成本可加。`schemas → {models,services}`，其中 **5 处模块级**（4 文件）⇒ 照「schemas 不得依赖 services」写必红 ⇒ 先修方向。全仓**模块级 import 环 = 0** |
| `core → db` | allowlist 是「例外不是许可」 | core 向上依赖**共 4 处**：`core/errors.py` 3 处函数级（`app.db.session`×2 · `app.services.audit_service` · `app.services._sliding_window_rate_limit`）+ `core/ai_audit_middleware.py` **模块级**（`app.services.ai.arq_queue`）⇒ 搬走 ⇒ `_ALLOWED_CORE_CROSS_LAYER` **可删空** |

**用户裁决**（2026-12-12 · 三轮）：① `workspace_id` **一并做**（扩 store + **顶栏加 workspace 选择器** · UI + SPEC 修订）② `schemas` **下沉**（模型→`schemas/` · 常量→`core/`）③ `app/models/enums.py` → **`app/core/enums.py`** ④ core 清零**单独一段（A3-3）** ⑤ **「尚未解决 1-6 全部本批解决」**（含上版 1-4）。

## 层图（目标 · 七层）

| 层 | 允许 import | 禁 |
|---|---|---|
| `api` | services, schemas, models, db, core | **`workers`（任何层级）** |
| `workers` | services, schemas, models, db, core | `api` |
| `services` | schemas, models, db, core | **`api`、`workers`（任何层级）** |
| `schemas` | models, core | api, services, workers |
| `models` | db, core | api, services, schemas, workers |
| `db` | core | 其它 |
| `core` | core | **全部**（**任何层级**）|

⚠️ **workers 例外 = 0**（解决 4）：现状 3 处 `→ app.workers` 全是 **`# noqa: F401` 的「防呆检查」**（注释原文：「仍 import 一下：让『函数不存在』在**入队前**就炸」）⇒ 入队用的是**字符串任务名**（`pool.enqueue_job("execute_definition_task", ...)`）⇒ ⇒ ⇒ **不是注册依赖** ⇒ ⇒ ⇒ 把任务名常量下沉到 `core` 即可把 3 处 import **全删**（见 T4-b）⇒ ⇒ ⇒ 于是 workers 可**严格禁**（无需 allowlist、无「函数级不红」的口子）。

---

## T1 · 前端：占位 id 清零 + workspace 选择器（闭 `TODO-167` · 解决 1 · 2）

> ✅ **A3-1 已落地（2026-12-12）** ⇒ 实测口径与计划**有出入**，以下以实测为准：
>
> | 项 | 计划估 | **实测** |
> |---|---|---|
> | 页面文件 | 9 文件 / 30 处 | **12 文件**（含 `routeWrappers.tsx` 3 处 · A2 段二遗留）|
> | `src/pages` 裸 `PROJECT_ID` | 30 | **0**（清零）|
> | `src/mocks` | 不在范围 | **36 裸**（各文件本地常量）⇒ 确认**不在范围** |
> | `src/constants/env.ts` | — | **4 裸**（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名仅文档收益）|
>
> **契约变更**：`ProjectOut.workspace_id`（uuid · **required**）⇒ 后端 `_to_out()` 返它
> ⇒ 基线已滚 + 前端类型已重生成（`gate_08_openapi_contract.sh` exit 0）。
>
> **落地形状**：
> - 12 个页面文件全部改走 `useProjectScope()` ⇒ **拿不到作用域 ⇒ 零请求** + `<ScopeNotice>`；
> - `workspace_id` **不再借 `project_id`**（旧 `workspace_id || projId` 废止）⇒ 缺作用域 ⇒ **硬阻断**；
> - **提交时读**作用域值（不是 mount 时定格）⇒ 切换即时生效；
> - 顶栏第二个 `Select`（`data-testid="workspace-selector"`）⇒ 候选 = 项目自带 FORMAL
>   ∪ 我自己拥有且挂该项目下的工作区 ⇒ **别人的 PERSONAL/TEMPORARY 刻意不给**
>   ⇒ **无候选 ⇒ 不渲染**；
> - SPEC **V2.25 → V2.26**（§3.2 候选口径 + §12.4 修订行）。
>
> **棘轮**（`pcs-frontend/tests/pages/projectScopeRatchet.test.tsx` · 7 例）：
> ① 静态 `src/pages/**` 裸 `PROJECT_ID` = **0** ② 动态「无作用域 ⇒ 零请求」
> ③ 提交体是真值 ④ **切换 ⇒ `workspace_id` 跟着变** ⑤ 冷页（冷却水子表）同样零请求。
>
> **变异自证**（`/tmp` 副本 · 仓库零改动）：把 HEAT 页改回占位 id
> ⇒ **5 例红 / 2 例过**（静态棘轮 + 3 条动态断言同时红）⇒ ⇒ ⇒ 棘轮**真的会响**。

**范围** = 9 页面文件 / 30 处（`src/mocks/` 不在内）：

| 文件 | 处数 | 形态 |
|---|---|---|
| `pages/heat/HeatComputePage.tsx` | 7 | `listByProject` + `project_id` + `workspace_id`×2 |
| `pages/cv/CvComputePage.tsx` | 6 | 同 Heat |
| `pages/deliverables/DeliverableProgressPage.tsx` | 4 | `listProjectBindings` / `versionSequence` / 查询参数 |
| `pages/deliverables/SignatureMatrixPage.tsx` | 3 | `bind` / `unbind` |
| `pages/util/CoolingWaterPage.tsx` | 3 | `project_id \|\| PROJECT_ID` |
| `pages/util/EnergySummaryAggregatePage.tsx` | 2 | 同上 |
| `pages/results/ResultListPage.tsx` | 2 | 查询参数 |
| `pages/sep_equip/SepEquipComputePage.tsx` | 2 | `listByProject` |
| `pages/vessel/VesselComputePage.tsx` | 2 | `listByProject` |

**T1-a · store 暴露 workspace（解决 1）**

⚠️ **实测**：`GET /workspaces` 对非 admin **只列自己拥有的**（`workspaces.py:96` + `owner_id` 闸）⇒ ⇒ ⇒ 别人建的项目 ⇒ 拿不到它的工作区 ⇒ ⇒ ⇒ 光靠 `/workspaces` **不够**。

⇒ **候选 = 两个来源的并集**：

| 来源 | 端点 | 覆盖 | 代价 |
|---|---|---|---|
| ① **项目自带的正式工作区** | `GET /projects/{id}` ⇒ **`ProjectOut.workspace_id`**（**后端新增字段**）| 任何被授权的用户都拿得到 | **契约变更**（加字段）⇒ 滚 baseline + 前端类型重生成 |
| ② **我自己拥有**且挂该项目下的工作区 | `GET /workspaces`（现有那一次）| 我的 PERSONAL / TEMPORARY | 零 |

- ⇒ ⇒ ⇒ **非 admin 也能拿到项目正式工作区** ⇒ 原「别人建的项目工作区不在候选」的缺口**关闭**；
- ⇒ 口径：**不暴露别人拥有的 PERSONAL / TEMPORARY**（那是别人的个人暂存区 ⇒ 刻意不给）—— 这是**刻意口径**，不是缺陷；
- store 增 `workspaces: {workspaceId, name, workspaceType, projectId}[]` · `currentWorkspaceId` · `selectWorkspace()`；
- 默认选中 = **项目自带的那个**（FORMAL）优先 ⇒ 其余按接口序；只列 `status=ACTIVE`；
- 换项目 ⇒ 重算 `currentWorkspaceId`；
- ⚠️ `GET /projects/{id}` **已经在拉**（取项目名）⇒ ⇒ ⇒ **零新增请求**。

**T1-b · 顶栏加 workspace 选择器**

- 项目下拉**右侧**加第二个 `Select`（`data-testid="workspace-selector"`）⇒ 候选 = 当前项目的 workspace；
- 标签按 SPEC §3.2：**FORMAL 绿标 / PERSONAL 灰标 / TEMPORARY 灰斜体**；
- 当前项目**无** workspace ⇒ 不渲染该下拉（不是空下拉）。

**T1-c · 页面改法 + 「不定格」（解决 2）**

- 组件级页面（要 props）⇒ 照 `ProjectScopeGate` 形状 ⇒ **路由层**传真 id；
- 页面自取数的 ⇒ `useProjectScope()` ⇒ **拿不到作用域就不发请求**（不是发占位）；
- ⚠️ **workspace_id 必须读「当前值」** ⇒ ⇒ ⇒ **不得在 mount 时定格**（`useState` 捕获 / `useEffect` 空依赖里取一次）⇒ ⇒ ⇒ 否则切换后提交体里还是旧 workspace ⇒ ⇒ ⇒ 消费 `workspaceId` 的组件**直接读 store**（zustand 值变 ⇒ 自动重渲染）；
- ⚠️ **props 与路由必须同批改**（段二教训：只改一侧 ⇒ 静默回退）。

**T1-d · 守卫（棘轮）**

- 每页 1 例「请求 URL **不含** `PLACEHOLDER_PROJECT_ID`」+「无作用域 ⇒ **零请求**」；
- **跨文件守卫**：`src/pages/**` 里**裸** `PROJECT_ID` 出现次数 = **0**（口径 = 排除 `PLACEHOLDER_` / `MOCK_` / `VITE_` 前缀）；
- **切换即生效**：改 store 的 `currentWorkspaceId` ⇒ 消费页下一次提交体的 `workspace_id` **跟着变**（1 例，热页 + 冷页各 1）。

**T1-e · SPEC 修订**（`docs/PCS-UI-SPEC.md`）

- §3.2 TopBar「工作区切换」行补：候选 = **项目自带正式工作区 ∪ 我自己拥有且挂该项目下的工作区** · 数据源 `GET /projects/{id}` + `GET /workspaces` · 只列 `ACTIVE` · 无候选则不显示；
- §12.4 加修订行 + **版本 V2.25 → V2.26**。

**T1-f · 变异自证**：把某页改回占位 ⇒ 该页断言必须红。

---

## T2 · 后端：`schemas` / `workers` 进守卫 + 方向下沉（闭 `TODO-234` · 解决 2 · 3）

**T2-a · 5 处下沉**（让 `schemas → services` 变 0 ⇒ **不需要 allowlist**）

| 从 | 搬什么 | 到 | 留下 |
|---|---|---|---|
| `services/report/style.py` | `ReportStyle` · `HeaderFooterConfig` · `Margins` · `TableStyle`（**模型**）| `schemas/report_style.py` | `heat_detail_styles` · `resolve` 留 services |
| `services/notifications/payload.py` | `NotificationDetail` · `NotificationPayload`（**模型**）| `schemas/notifications.py` | 载荷拼装留 services |
| `services/report/watermark.py` | `EXPORT_FORMATS`（**常量**）| `core/formats.py` | `render_csv` 留 services |
| `services/report/definition_service.py` | `MAX_ROWS_CEILING`（**常量**）| `core/limits.py` | 其余留 services |
| `services/property_auto_complete.py` | `COMMON_FIELDS` · `ESTIMATABLE_FIELDS`（**公开常量**）| `core/property_fields.py` | `PropertyAutoCompleter` 类留 services（**带行为** ⇒ 不下沉）|

- ⚠️ **旧路径留 re-export**（`services/report/style.py` 里 `from app.schemas.report_style import ReportStyle`）⇒ 不破现有 import ⇒ 方向是 **services → schemas**（合法）；
- ⚠️ `schemas/property.py` 的「唯一真相源 = `PropertyAutoCompleter` 的字段集」注释要改（真相源搬到 `core/property_fields.py` ⇒ 类从那里读 ⇒ 仍是**单一真相源**，只是位置变了）；
- ⚠️ **带行为的类不被 schema 依赖**（解决 2 的机制）—— 本批靠「**行为留 services + 数据下沉 core**」拆开 ⇒ ⇒ ⇒ **`schemas` 层只许依赖「纯数据」（常量 / 模型 / 无状态函数）」** ⇒ ⇒ ⇒ 这条口径写进守卫 docstring + `docs/solutions/`（**不是** allowlist）。

**T2-b · enums 全量下沉 + 删 shim**（解决 3）

⚠️ **实测**：导入面 **86 个 `app/` 内文件** + 约 30 个 `tests/` / `scripts/` 文件 ⇒ 上版「94 处 / 32 文件」是**低估值** ⇒ ⇒ ⇒ 靠 shim 挡住 ⇒ shim 会长回去 ⇒ ⇒ ⇒ **本批改成彻底迁移**：

| 步骤 | 做什么 |
|---|---|
| ① | `app/models/enums.py`（712 行 · 32 个 `str, Enum` + `to_value`）⇒ 搬到 **`app/core/enums.py`**（**零依赖** ⇒ 不 import app.models）|
| ② | **全仓机械替换** `from app.models.enums import` ⇒ `from app.core.enums import`（`app/` 86 文件 + `tests/` + `scripts/`）|
| ③ | **删掉 `app/models/enums.py`** ⇒ ⇒ ⇒ 任何漏改的地方**直接 ImportError**（响亮失败，不是静默走 shim）|
| ④ | 守卫测试：`app/` 内 `app.models.enums` 引用数 = **0**（棘轮 ⇒ 以后长不回来）|

- ⇒ ⇒ ⇒ `schemas → models` **实测 8 个文件全部只 import `app.models.enums`** ⇒ 下沉后**归零** ⇒ ⇒ ⇒ **可禁 `schemas ⊄ imports(models)`**（原「不对称待裁决」**裁掉**：models 不再被 schemas 依赖）；
- ⇒ ⇒ ⇒ `models → core` 成为合法边（ORM 文件 import `core.enums`）⇒ 守卫 `models` 行允许 `core`；
- ⚠️ `app/core/enums.py` **不得** import `app.models` ⇒ 否则 core 又有了向上依赖。

**T2-c · 守卫扩七层**

- `LAYERS` = `("api","workers","services","schemas","models","db","core")`；
- 规则按上文层图（workers 例外 = 0 ⇒ **无 allowlist** ⇒ 守卫**不必**区分模块级 / 函数级）；
- `gen_module_dependencies.py` 的 `GUARDED_LAYERS` 同步 ⇒ 依赖图重生成。

---

## T3 · 后端：core 向上依赖清零（allowlist 删除）

**T3-a · `core/errors.py` 的 3 处搬走**

| 现在 | 搬到 |
|---|---|
| `_audit_target_is_lane()`（读库判车道隔离）| `app/api/v1/_rbac_audit.py` |
| `_write_rbac_audit_row()`（写 `audit_logs`）| 同上 |
| `_record_rbac_denial()`（per-IP 滑动窗口限流）| 同上 |

- ⚠️ 这 3 个函数**只在 `core/errors.py` 内部被调**（`:172` · `:319` · `:343`）⇒ ⇒ ⇒ **调用点也一起搬**（异常 handler 注册处）⇒ ⇒ ⇒ `core/errors.py` 只留「造错误响应」；
- ⚠️ `core/errors.py` 的 docstring（第 6-7 行 · 宣称自己管 RBAC 审计 + 限流）要跟着改。

**T3-b · `core/ai_audit_middleware.py` 的模块级 import 搬走**

- `from app.services.ai.arq_queue import enqueue_ai_audit_log`（**模块级**）⇒ 改成**构造注入**（middleware 构造函数收一个可调用）⇒ 由 `main.py` 注入实现；
- ⇒ ⇒ ⇒ core **零**向上依赖（任何层级）⇒ `_ALLOWED_CORE_CROSS_LAYER` **整体删除**。

**T3-c · `core/acl.py` 的两处跨层 docstring 引用修掉**

- `:14` 提 `app.models.project.User` · `:24` 表格里列 `app/services/report/definition_service.py` ⇒ ⇒ ⇒ 都改成**不点名跨层路径**（写「ORM User」/「报告定义服务」）⇒ ⇒ ⇒ 注释不会随搬家腐烂。

---

## T4 · workers 口径 + A3-3 行为回归（解决 4 · 6）

**T4-a · workers 严格禁（解决 4）**

- 新增 **`app/core/task_names.py`**：3 个**任务名常量**（`REPORT_TASK = "generate_report_task"` · `REPORT_BUILDER_TASK = "execute_definition_task"` · `AI_AUDIT_TASK = "write_ai_audit_log"`）⇒ core 是最底层 ⇒ 合法；
- 3 处 `# noqa: F401` 的 `from app.workers.… import …` ⇒ **删掉**，改用 `core.task_names` 的常量 ⇒ ⇒ ⇒ `api`/`services` → `workers` = **0（任何层级）**；
- ⚠️ **保「入队前就炸」的 fail-fast 语义** ⇒ 由**守卫测试**接管：断言 `core.task_names` 的每个常量值 ∈ `WorkerSettings.functions` 里各函数的 `__name__` 集合 ⇒ ⇒ ⇒ 函数名写错 ⇒ **测试红**（原语义是运行期早炸，现在提前到测试期）⇒ ⇒ ⇒ 更强；
- ⇒ ⇒ ⇒ 守卫写成：`api` / `services` **任何层级**不得 import `app.workers` ⇒ **零例外** ⇒ ⇒ ⇒ 原「函数级不红」的口子**消失**。

**T4-b · A3-3 行为回归测试**（解决 6 · 审计 / 限流搬家 ⇒ **行为必须不变**）

| 断言 | 口径 |
|---|---|
| RBAC 拒绝 ⇒ **审计行仍写**（`audit_logs` 有行 · actor / detail 对得上）| 搬家后**行数与字段**不变 |
| per-IP 超限 ⇒ 仍 **429**（状态码 + 错误码）| 不放宽阈值 |
| 车道隔离早退仍生效（pytest 下**不写真库**）| `_audit_target_is_lane` 的早退分支 |

⇒ ⇒ ⇒ **车道 + 浏览器双重确认**：默认 / PG / E2E 车道**逐条列名** + 浏览器回归（403 路径能观察到审计写入）。

**T4-c · 两条口径写进守卫 docstring**

- **带行为的类**（解决 2 的机制）：「`schemas` 层只许依赖**纯数据**」+「带行为的类留在 `services` · 其**数据**下沉到 `core`」+ 本批实例（`PropertyAutoCompleter` → `core/property_fields.py`）；
- **workers**（解决 4）：「workers = **顶层**，与 api 同层」+「`api`/`services` → `workers` **零依赖**（任务名走 `core.task_names` 常量）」。

---

## T5 · 台账

- **闭 `TODO-167`** —— 前端 9 文件清零 + 顶栏 workspace 选择器 + **订正计数口径**（`src/mocks` 36 处是 mock 本地常量 ⇒ 不在本条范围）；
- **闭 `TODO-234`** —— 7 层全进守卫 + `schemas` 方向修对（**不是** allowlist）+ `enums` **全量下沉 + 删 shim**（残留 import 直接 ImportError ⇒ 不会静默长回来）；
- **新登记**：① `ProjectOut` 加 `workspace_id` ⇒ **契约变更**（加字段）⇒ 已在本批滚 baseline + 重生成前端类型 ② 任务名常量与 worker 函数名**两处** ⇒ 靠守卫测试同步 ③ 非 admin 拿不到**别人**的 PERSONAL/TEMPORARY（刻意口径）。

---

## 验证

```
① python3 scripts/check_todo_ledger.py                    exit 0
② bash scripts/check_docs_complete.sh                     exit 0
③ python3 scripts/check_sast.py（仓根！）                  exit 0
④ 车道（逐条列名 · PG 与 E2E 串行 · 跑车道期间不改源码）
   默认 uv run pytest ≥ 7434（段二基线）· PG scripts/pytest_pg.sh
   · E2E scripts/pytest_e2e.sh · 视觉 -m visual
⑤ 前端 npm run typecheck / lint（脚本口径）/ test ≥ 139 文件 1236 测试
⑥ 契约：export_openapi → gen-api-types → check-api-drift → payload coverage
   ⇒ ⚠️ ProjectOut 加 workspace_id = **加字段** ⇒ 契约**有**变化
   ⇒ ⇒ ⇒ 批末 cp openapi.json openapi-baseline.json（+ 前端类型重生成）
⑦ 新增用例（先 RED → GREEN）：
   - 前端：9 个页面各 1 例「请求不含占位 id」+「无作用域 ⇒ 零请求」
   - 前端：跨文件棘轮（src/pages 裸 PROJECT_ID = 0）
   - 前端：顶栏 workspace 选择器（渲染 / 无候选不渲染 / **非 admin 也有项目工作区**）
   - 前端：切 workspace ⇒ 提交体 workspace_id 跟着变（不定格）
   - 后端：schemas 不 import services / models（守卫红→绿）
   - 后端：app 内 app.models.enums 引用 = 0（棘轮）
   - 后端：core.task_names 常量 ∈ WorkerSettings.functions（fail-fast 转测试期）
   - 后端：core 零向上依赖 + 审计行仍写 + 限流仍 429 + 车道隔离早退
⑧ 变异自证（/tmp 运行时插件 · 仓库零改动）：
   - 把某页改回占位 ⇒ 该页用例红
   - 把 schemas 的下沉 import 改回 services ⇒ 分层守卫红
   - 把 core 的 audit 懒导入改回模块级 ⇒ core 守卫红
```

---

## 执行顺序（**三段 · 每段末跑 QA 闸门**）

| 段 | 内容 | 风险 |
|---|---|---|
| **A3-1** | T1（前端占位清零 + store 暴露 workspace + 顶栏选择器 + SPEC）| 低-中（**前端 + `ProjectOut` 加字段** ⇒ 契约变更 ⇒ 滚 baseline）|
| **A3-2** | T2（schemas 下沉 + **enums 全量迁移 + 删 shim** + 7 层守卫）| 中（**大 diff · 机械替换** · 字段不变）|
| **A3-3** | T3 + T4（core 清零 + allowlist 删除 + task_names + 行为回归）| **较高**（审计 / 限流的**行为**搬家 ⇒ 必须保行为）|

---

## A3-2 落地实况（2026-12-12 · 与计划的偏离）

| 计划写的 | 实际做的 | 为什么 |
|---|---|---|
| T2-a：`services/notifications/payload.py` → **`schemas/notifications.py`** | → **`schemas/notification.py`**（**合并进已有的同名单数文件**）| 仓里**已有** `app/schemas/notification.py` ⇒ ⇒ ⇒ 再建一个 `notifications.py` ⇒ ⇒ ⇒ 两个近似模块名 ⇒ ⇒ ⇒ 迟早 import 错 |
| T2-b：枚举搬到 `core/enums.py` | 同上，**外加** `NotificationKind`（原住 `models/notification.py`）也搬进 `core/enums.py` | `NotificationPayload` 下沉 `schemas` 后要引 `NotificationKind` ⇒ ⇒ ⇒ 若它留在 `models` ⇒ ⇒ ⇒ **`schemas → models` 边又出现** ⇒ ⇒ ⇒ 守卫刚禁掉又长回来 ⇒ ⇒ ⇒ 一起下沉（`StrEnum` ⇒ `str(kind)` 仍是 `"SIGN_COMPLETED"`）|
| T4-a 在 A3-3 | **T4-a 提前到 A3-2** | 七层守卫一旦禁 `api`/`services` → `workers` ⇒ ⇒ ⇒ 那 **3 处 `# noqa: F401`** 立刻红 ⇒ ⇒ ⇒ 「守卫第一天就绿」要求 T4-a 与 T2-c 同批 ⇒ ⇒ ⇒ 提前 |
| （计划未提）| **补 `app/core/__init__.py`** | `gen_module_dependencies.py::_layers()` 按「有 `__init__.py`」判层 ⇒ ⇒ ⇒ `core` **整层从模块依赖图里消失** ⇒ ⇒ ⇒ SPEC §3.2.6 的交付物漏了最底层 |
| T2-c：守卫扩七层 | 同上，**外加** `_ALLOWED_CORE_CROSS_LAYER` **保留** `{services, db}` | `core/errors.py` 的破循环懒导入**不动**（A3-3 才清）⇒ ⇒ ⇒ 例外清单**逐条带原因**（延续 A2 段二的教训）|

⇒ ⇒ ⇒ **实测边数**：`schemas→services` 5→**0** · `schemas→models` 8→**0** · `api→workers` 3→**0** ·
`services→workers` 3→**0** · `workers→api` 0 ⇒ ⇒ ⇒ **五条是真禁**（不是 allowlist 撑着）⇒ ⇒ ⇒
剩余例外只有 `core→services`(4) / `core→db`(2) ⇒ ⇒ ⇒ **A3-3 清零**。

---

## A3-3 落地实况（2026-12-12 · 与计划的偏离）

| 计划写的 | 实际做的 | 为什么 |
|---|---|---|
| T3-a：3 个函数搬到 `app/api/v1/_rbac_audit.py` | 同上，**外加 `best_effort_user_id`** 也搬 | 它是 `record_rbac_denial` 的伴生函数 ⇒ ⇒ ⇒ 拆开留两处没意义 |
| T3-a：「`core/errors.py` 只留造错误响应」 | **`install_exception_handlers` 也搬走** ⇒ ⇒ ⇒ 新模块 `app/api/v1/_exception_handlers.py` | 它是那 3 个函数的**调用点** ⇒ ⇒ ⇒ 留在 `core` ⇒ ⇒ ⇒ `core → api`（新违规）⇒ ⇒ ⇒ 只能一起搬（计划 §T3-a 已预告「调用点也一起搬」但没指出它本身也要出 `core`）|
| T3-a：函数名保持 `_` 前缀 | **去掉**前缀（`audit_target_is_lane` / `write_rbac_audit_row` / `record_rbac_denial`）| 模块本身已是私有的（`_rbac_audit`）⇒ ⇒ ⇒ 模块名承担了私有性 ⇒ ⇒ ⇒ 函数名再带 `_` 是冗余 |
| T3-b：注入 `enqueue_ai_audit_log` | **注入两个**：`enqueue_audit` + `derive_user_id` | `user_id` 的派生在 `app/services/token_issuer.py` ⇒ ⇒ ⇒ 留在 `core` 就是 `core → services` ⇒ ⇒ ⇒ 一起注入（**都是必填 kwargs** ⇒ 漏注入 ⇒ 启动即炸）|
| T4-b：行为回归 | 新增 `tests/api/v1/test_a3_3_layering_regression.py`（7 例）+ `tests/test_rbac_audit.py` 改指新模块 | 旧的 RBAC 用例本来就在钉行为 ⇒ ⇒ ⇒ **不重写**，只换 patch 目标 ⇒ ⇒ ⇒ 再补「注入必填 / 搬家后形状 / 车道早退」三条新断言 |
| （计划未提）| **12 个文件的 `install_exception_handlers` import 改写** + **6 处 docstring 路径引用**更新 | 搬家的必然连带（`main.py` · `conftest.py` · 9 个测试文件）|
| （计划未提）| `docs/architecture/module-dependencies.md` 重生成 | `core → db` / `core → services` 两条边**从图上消失** ⇒ ⇒ ⇒ `core` 现在只指向自己 |

⇒ ⇒ ⇒ **实测**：`_ALLOWED_CORE_CROSS_LAYER` **已删除** ⇒ `core` **零向上依赖**（`ast.walk` 口径 ⇒ 函数内懒导入也算）
⇒ ⇒ ⇒ 生成图里 `core --> db` / `core --> services` 两条边**都没了**。

---

## 尚未解决

1. **workspace 候选不含别人拥有的 PERSONAL / TEMPORARY** —— 刻意口径（别人的个人暂存区）⇒ 明确登记，不是缺陷
2. **`ProjectOut` 加 `workspace_id` 是契约变更** —— 本批滚 baseline + 前端类型重生成 ⇒ 消费方（其它服务）需跟进
3. ~~**任务名常量与 worker 函数名是两处**~~ —— **A3-2 已落地**：任务名在 `app/core/task_names.py`（零依赖）⇒ ⇒ ⇒ worker 侧改名 ⇒ ⇒ ⇒ **守卫测试**（`test_task_name_constants_are_all_registered_in_the_worker`）红 ⇒ ⇒ ⇒ 不是运行期才发现
4. **workspace 切换只影响「订阅了 workspaceId 的组件」** —— 其它页面不重取（口径：只重取用到它的）⇒ 逐页核
5. ~~**enums 全量迁移是大 diff**~~ —— **A3-2 已落地**（`app/models/enums.py` 已删 ⇒ 残留 import = ImportError）⇒ ⇒ ⇒ 风险已由四车道 + 守卫兜住
6. ~~**批 S2l / S2m / T1 / A1 / A2 / A3-1 / A3-2 / A3-3 仍未 push**~~ —— **已 push**（`origin/main` = `3a7e7e60` · 2026-12-12）⇒ ⇒ ⇒ 批 A3 **整体已上远端**
7. ~~**`core → services` / `core → db` 仍是 allowlist 例外**（6 处）~~ —— **A3-3 已闭**：`core` **零向上依赖** ⇒ ⇒ ⇒ `_ALLOWED_CORE_CROSS_LAYER` **已删除** ⇒ ⇒ ⇒ 「`core` 是最底层」**从「例外清单撑着」变成「真禁」** ⇒ ⇒ ⇒ 行为由 `tests/api/v1/test_a3_3_layering_regression.py`（7 例）+ `tests/test_rbac_audit.py` 钉住
8. **RBAC 审计 / 限流现在住在 api 层** —— 若日后 **worker** 也要写 RBAC 审计 ⇒ ⇒ ⇒ 它**不能** import `api`（层规则）⇒ ⇒ ⇒ 那时要**下沉到 `services`**（不是 core ⇒ core 不做 I/O）⇒ **本批不预做**
