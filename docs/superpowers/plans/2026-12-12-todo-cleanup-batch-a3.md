# 批 A3 —— 三条「例外 / 占位」清零（含未解决 1-6）

> 前置：批 A2 段二（`272186e0` · 未 push）已闭。本计划**待批准**，**未开工**。

## Context（实测 · 2026-12-12）

| 条 | 台账原描述 | **实测** |
|---|---|---|
| `167` | 前端 76 处占位 id | **真面 = 9 页面文件 / 30 处**。`src/mocks/` 的 36 处是 **mock 自己的本地常量**（`src/mocks/seed/ids.ts:29` 自定义）⇒ 不是 `env.ts` 的消费者 ⇒ **不在范围** ⇒ 原「79 处」是**口径错** |
| `234` | `schemas` / `workers` 不受管 | `workers → {core,db,models,services}` ⇒ 零成本可加。`schemas → {models,services}`，其中 **5 处模块级**（4 文件）⇒ 照「schemas 不得依赖 services」写必红 ⇒ 先修方向。全仓**模块级 import 环 = 0** |
| `core → db` | allowlist 是「例外不是许可」 | core 向上依赖**共 4 处**：`core/errors.py` 3 处函数级（`app.db.session`×2 · `app.services.audit_service` · `app.services._sliding_window_rate_limit`）+ `core/ai_audit_middleware.py` **模块级**（`app.services.ai.arq_queue`）⇒ 搬走 ⇒ `_ALLOWED_CORE_CROSS_LAYER` **可删空** |

**用户裁决**（2026-12-12 · 两轮）：① `workspace_id` **一并做**（扩 store + **顶栏加 workspace 选择器** · UI + SPEC 修订）② `schemas` **下沉**（模型→`schemas/` · 常量→`core/`）③ `app/models/enums.py` → **`app/core/enums.py`**（`models` 留 re-export shim）④ core 清零**单独一段（A3-3）** ⑤ **「尚未解决 1-6 本批全解决」**。

## 层图（目标 · 七层）

| 层 | 允许 import | 禁 |
|---|---|---|
| `api` | services, schemas, models, db, core | `workers`（**模块级**）|
| `workers` | services, schemas, models, db, core | `api` |
| `services` | schemas, models, db, core | `api`、`workers`（**模块级**）|
| `schemas` | models, core | api, services, workers |
| `models` | db, core | api, services, schemas, workers |
| `db` | core | 其它 |
| `core` | core | **全部**（**任何层级**）|

⚠️ **`api → workers` / `services → workers` 现状 = 函数内注册 ARQ 任务体**（`api/v1/report.py:160` · `services/report/arq_queue.py:84` · `services/ai/arq_queue.py:103`）⇒ ⇒ ⇒ **模块级禁** · 函数级**允许但须列名 + 写原因**（= 未解决 4 的口径）⇒ ⇒ ⇒ 守卫要**区分模块级 / 函数级**（现 `_collect_imports` 用 `ast.walk` ⇒ 一律算依赖 ⇒ 须扩成两级）。

---

## T1 · 前端：占位 id 清零 + workspace 选择器（闭 `TODO-167` · 解决 1）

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

**T1-a · store 扩 workspace**（`src/store/projectScope.ts`）

- 候选工作区 = **同一次 `GET /workspaces`** 的响应（现在只取 `project_id` ⇒ 改成取全字段 `WorkspaceOut`）⇒ 零新增请求；
- `workspaces: {workspaceId, name, workspaceType, projectId}[]` · `currentWorkspaceId` · `selectWorkspace()`；
- 口径：`currentWorkspaceId` = **当前项目下**的工作区；默认取 **FORMAL 优先 · 其余按接口序**（`WorkspaceOut.workspace_type` = FORMAL/PERSONAL/TEMPORARY · `status` = ACTIVE/ARCHIVED ⇒ **只列 ACTIVE**）；
- 换项目 ⇒ 重算 `currentWorkspaceId`；
- ⚠️ **口径登记**：非 admin 时 `GET /workspaces` 带 `owner_id` ⇒ 只看得到**自己拥有**的工作区 ⇒ 别人建的项目工作区**不在候选**（后端授权面，非前端能补）⇒ 登记。

**T1-b · 顶栏加 workspace 选择器**（`src/components/common/ProjectSelector.tsx`）

- 项目下拉**右侧**加第二个 `Select`（`data-testid="workspace-selector"`）⇒ 候选 = 当前项目的 workspace；
- 标签按 SPEC §3.2：**FORMAL 绿标 / PERSONAL 灰标 / TEMPORARY 灰斜体**；
- 当前项目**无** workspace ⇒ 不渲染该下拉（不是空下拉）；
- 切换 ⇒ 只改 store ⇒ 消费 `workspace_id` 的页面自动跟着变（**不重载页面** ⇒ 与 SPEC「切换后全局刷新」的既有口径一致：项目切换本身会重取数据）。

**T1-c · 页面改法**

- 组件级页面（要 props）⇒ 照 `ProjectScopeGate` 形状 ⇒ **路由层**传真 id；
- 页面自取数 ⇒ `useProjectScope()` ⇒ **拿不到作用域就不发请求**（不是发占位）；
- `workspace_id` 参数 ⇒ 取 `currentWorkspaceId` ⇒ **没有就不发该请求**；
- ⚠️ **props 与路由必须同批改**（段二教训：只改一侧 ⇒ 静默回退）。

**T1-d · 守卫（棘轮）**

- 新测试：每页「请求 URL **不含** `PLACEHOLDER_PROJECT_ID`」+「无作用域 ⇒ **零请求**」；
- **跨文件守卫**：扫 `src/pages/**` 里**裸** `PROJECT_ID` 出现次数 = **0**（口径 = 排除 `PLACEHOLDER_` / `MOCK_` / `VITE_` 前缀）；
- workspace：顶栏切换 ⇒ 消费页的 `workspace_id` 跟着变（1 例）。

**T1-e · SPEC 修订**（`docs/PCS-UI-SPEC.md`）

- §3.2 TopBar「工作区切换」行补：候选 = **当前项目下**的工作区 · 数据源 `GET /workspaces` · 只列 `status=ACTIVE` · 无候选则不显示；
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
- ⚠️ **带行为的类不被 schema 依赖**（解决 2）—— 本批靠「**行为留 services + 数据下沉 core**」拆开 ⇒ ⇒ ⇒ **`schemas` 层只许依赖「纯数据」（常量 / 模型 / 无状态函数）」** ⇒ ⇒ ⇒ 这条口径写进守卫 docstring + `docs/solutions/`（**不是** allowlist）。

**T2-b · enums 下沉**（解决 3）

- `app/models/enums.py`（712 行 · 32 个 `str, Enum` + `to_value`）⇒ 搬到 **`app/core/enums.py`**；
- `app/models/enums.py` 留 **re-export shim**（`from app.core.enums import *` + 显式 `__all__`）⇒ ⇒ ⇒ **94 个导入点 / 32 个文件零改动**；
- ⇒ ⇒ ⇒ `schemas → models` **实测 8 个文件全部只 import `app.models.enums`** ⇒ 下沉后 **归零** ⇒ ⇒ ⇒ **可禁 `schemas ⊄ imports(models)`**（原口径是「不对称待裁决」⇒ 本批**裁掉**：models 不再被 schemas 依赖）；
- ⇒ ⇒ ⇒ `models → core` 成为合法边（shim 引入）⇒ 守卫 `models` 行允许 `core`。

**T2-c · 守卫扩七层**

- `LAYERS` = `("api","workers","services","schemas","models","db","core")`；
- 规则按上文层图；**新增模块级 / 函数级区分**（`_collect_imports` 扩成返回 `{module_deps, all_deps}`）；
- `services → workers` / `api → workers` 的**函数级**例外 ⇒ 落成**列名 allowlist**（3 处 + 写明「ARQ 任务体注册」）；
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

**T3-c · `core/acl.py` 的两处跨层 docstring 引用修掉**（解决 5）

- `:14` 提 `app.models.project.User` · `:24` 表格里列 `app/services/report/definition_service.py` ⇒ ⇒ ⇒ 都改成**不点名跨层路径**（写「ORM User」/「报告定义服务」）⇒ ⇒ ⇒ 注释不会随搬家腐烂。

---

## T4 · A3-3 的行为回归 + 口径明文化（解决 4 · 6）

**T4-a · A3-3 行为回归测试**（解决 6 · 审计 / 限流搬家 ⇒ **行为必须不变**）

| 断言 | 口径 |
|---|---|
| RBAC 拒绝 ⇒ **审计行仍写**（`audit_logs` 有行 · actor/detail 对得上）| 搬家后**行数与字段**不变 |
| per-IP 超限 ⇒ 仍 **429**（状态码 + 错误码）| 不放宽阈值 |
| 车道隔离早退仍生效（pytest 下**不写真库**）| `_audit_target_is_lane` 的早退分支 |

⇒ ⇒ ⇒ **车道 + 浏览器双重确认**：默认车道 / PG 车道 / E2E 车道**逐条列名** + 浏览器回归（403 路径能观察到审计写入）。

**T4-b · workers 口径写进守卫 docstring**（解决 4）

- 「workers = **顶层**，与 api 同层」+「`api`/`services` → `workers` **只许函数内**（ARQ 任务体注册）⇒ 模块级**禁**」+ 例外 3 处**列名 + 原因**。

**T4-c · 「带行为的类」口径写进守卫 docstring**（解决 2）

- 「`schemas` 层只许依赖**纯数据**」+「带行为的类留在 `services` · 其**数据**下沉到 `core`」+ 本批实例（`PropertyAutoCompleter` → `core/property_fields.py`）。

---

## T5 · 台账

- **闭 `TODO-167`** —— 前端 9 文件清零 + 顶栏 workspace 选择器 + **订正计数口径**（`src/mocks` 36 处是 mock 本地常量 ⇒ 不在本条范围）；
- **闭 `TODO-234`** —— 7 层全进守卫 + `schemas` 方向修对（**不是** allowlist）+ `enums` 下沉（`models/enums.py` 留 shim ⇒ 94 导入点零改动）；
- **新登记**：① 非 admin 时 workspace 候选只含**自己拥有**的工作区（后端授权面）② `app/services/**` 里「带行为的类」被 schema 依赖 ⇒ 本批用「数据下沉 core」拆开（口径已写进守卫）③ `core` 的跨层 docstring 引用已清（无债）。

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
   ⇒ 下沉**不改字段** ⇒ 契约零变化 ⇒ 不滚 openapi-baseline.json（要实测确认）
⑦ 新增用例（先 RED → GREEN）：
   - 前端：9 个页面各 1 例「请求不含占位 id」+「无作用域 ⇒ 零请求」
   - 前端：跨文件棘轮（src/pages 裸 PROJECT_ID = 0）
   - 前端：顶栏 workspace 选择器（渲染 / 切换 ⇒ 消费页 workspace_id 跟着变 / 无候选 ⇒ 不渲染）
   - 后端：schemas 下沉后「schemas 不 import services / models」守卫红→绿
   - 后端：workers 进守卫（模块级禁 workers · 函数级 3 处例外列名）
   - 后端：core 清零后「core 零向上依赖」守卫 + 审计行仍写 + 限流仍 429 + 车道隔离早退
⑧ 变异自证（/tmp 运行时插件 · 仓库零改动）：
   - 把某页改回占位 ⇒ 该页用例红
   - 把 schemas 的下沉 import 改回 services ⇒ 分层守卫红
   - 把 core 的 audit 懒导入改回模块级 ⇒ core 守卫红
```

---

## 执行顺序（**三段 · 每段末跑 QA 闸门**）

| 段 | 内容 | 风险 |
|---|---|---|
| **A3-1** | T1（前端占位清零 + store 扩 workspace + 顶栏选择器 + SPEC 修订）| 低（前端 · 契约零变化）|
| **A3-2** | T2（schemas 下沉 + enums 下沉 + 7 层守卫）| 中（后端 import 面广 · 字段不变 ⇒ 契约零变化）|
| **A3-3** | T3 + T4（core 清零 + allowlist 删除 + 行为回归）| **较高**（审计 / 限流的**行为**搬家 ⇒ 必须保行为）|

---

## 尚未解决

1. **workspace 候选面** —— 非 admin 只看得到**自己拥有**的工作区 ⇒ 别人建的项目工作区不在下拉里（后端授权面，本批不扩）
2. **workspace 切换不触发全局刷新** —— 本批只改 store ⇒ 消费页靠 `useProjectScope` 重渲染；已有页面若**只在 mount 时**取一次 workspace ⇒ 切换后不跟着变 ⇒ 逐页核（未取到就登记）
3. **`models/enums.py` shim 是过渡态** —— 94 个导入点仍指 `app.models.enums` ⇒ 日后新代码应直接引 `app.core.enums`（需一条棘轮，否则 shim 会长回去）
4. **`api`/`services` → `workers` 的函数级例外** —— 3 处列名在守卫里 ⇒ 日后新增函数级 import **不红**（只红模块级）⇒ 要不要连函数级也禁（会破 ARQ 注册模式）是**未裁**的取舍
5. **A3-3 行为回归的「车道隔离早退」** —— pytest 下不写真库 ⇒ 该分支只有**单测**证据 ⇒ 真库行为靠 PG 车道间接验
6. **批 S2l / S2m / T1 / A1 / A2 仍未 push**（`origin/main` = `84a1d41d`）⇒ 需另行授权
