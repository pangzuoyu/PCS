# 批 A3 —— 三条「例外 / 占位」清零

> 前置：批 A2 段二（`272186e0` · 未 push）已闭。本计划**待批准**，**未开工**。

## Context（实测依据 · 2026-12-12）

段二留下三条「不是修完、只是写清楚」的债。三条的**真实形状**与台账原描述有出入 ⇒ 先量后裁：

| 条 | 台账原描述 | **实测** |
|---|---|---|
| `167` | 前端 76 处占位 id | **真面 = 9 个页面文件 / 30 处**。`src/mocks/` 的 36 处是 **mock 自己的本地常量**（`src/mocks/seed/ids.ts:29` 自己定义）⇒ **不是 `env.ts` 的消费者** ⇒ **不在本条范围** ⇒ 之前把 79 处算成「候选面」是**口径错** |
| `234` | `schemas` / `workers` 不受管 | `workers → {core,db,models,services}` ⇒ **零成本**可加（禁 `api` 一条即可）。`schemas → {models, services}`，其中 **5 处是模块级**（4 文件）⇒ 若照「schemas 不得依赖 services」写 ⇒ 必红 ⇒ **要先把方向修对**。全仓**模块级 import 环实测 0 个** ⇒ 现状健康但方向反 |
| `core → db` | allowlist 是「例外不是许可」 | core 向上依赖**共 4 处**：`core/errors.py` 3 处懒导入（`app.db.session` ×2 · `app.services.audit_service` · `app.services._sliding_window_rate_limit`）+ `core/ai_audit_middleware.py` 的 `app.services.ai.arq_queue`（**模块级**）⇒ ⇒ ⇒ 搬走这 4 处 ⇒ `_ALLOWED_CORE_CROSS_LAYER` **可删空** ⇒ 例外**彻底消除**（不是加注释）|

**用户裁决**（2026-12-12）：① `workspace_id` **一并做**（扩 store 暴露 `workspaceId`）② `schemas` **下沉**（模型搬 `schemas/` · 常量搬 `core/`）③ core 清零**单独一段**。

---

## T1 · 前端：占位 project id 清零（闭 `TODO-167`）

**范围** = 9 个页面文件 / 30 处（`src/mocks/` 不在内）：

| 文件 | 处数 | 形态 |
|---|---|---|
| `pages/heat/HeatComputePage.tsx` | 7 | `listByProject` + `project_id` + `workspace_id` ×2 |
| `pages/cv/CvComputePage.tsx` | 6 | 同 Heat |
| `pages/deliverables/DeliverableProgressPage.tsx` | 4 | `listProjectBindings` / `versionSequence` / 查询参数 |
| `pages/deliverables/SignatureMatrixPage.tsx` | 3 | `bind` / `unbind` |
| `pages/util/CoolingWaterPage.tsx` | 3 | `project_id \|\| PROJECT_ID` |
| `pages/util/EnergySummaryAggregatePage.tsx` | 2 | `project_id \|\| PROJECT_ID` |
| `pages/results/ResultListPage.tsx` | 2 | 查询参数 |
| `pages/sep_equip/SepEquipComputePage.tsx` | 2 | `listByProject` |
| `pages/vessel/VesselComputePage.tsx` | 2 | `listByProject` |

**T1-a · store 扩 `workspaceId`**

- `src/store/projectScope.ts` 增 `currentWorkspaceId`；
- 口径 = `GET /workspaces` 候选里**属于当前项目**的**第一个** workspace
  ⇒ ⇒ ⇒ 契约有 `workspace_id`（`app/schemas/workspace.py:41`）⇒ 零后端改动；
- ⚠️ **多 workspace 时取第一个** = 需要登记的口径（不是「用户选的那个」⇒ 顶栏没有 workspace 选择器）。

**T1-b · 页面改法**

- 组件级页面（要 props）⇒ 照 `ProjectScopeGate` 形状 ⇒ **路由层**传真 id；
- 页面自取数的 ⇒ `useProjectScope()` ⇒ **拿不到作用域就不发请求**（不是发占位）；
- ⚠️ **props 与路由必须同批改**（段二教训：只改一侧 ⇒ 静默回退）。

**T1-c · 守卫（棘轮）**

- 新测试：每页「请求 URL **不含** `PLACEHOLDER_PROJECT_ID`」+「无作用域 ⇒ **零请求**」；
- **跨文件守卫**：扫 `src/pages/**` 里**裸** `PROJECT_ID` 出现次数 = **0** ⇒ 日后新增一处即红；
- ⚠️ 口径 = **裸** `PROJECT_ID`（排除 `PLACEHOLDER_` / `MOCK_` / `VITE_` 前缀）⇒ 复用段二的正则。

**T1-d · 变异自证**：把某页改回占位 ⇒ 该页断言必须红。

---

## T2 · 后端：`schemas` / `workers` 进守卫 + 方向下沉（闭 `TODO-234`）

**T2-a · 新层级口径**

```
api → services → schemas → models → db → core        （schemas 在 services 与 models 之间）
workers ⇒ 与 api 同层（顶层）· 只禁 api
```

⚠️ `api → workers` 与 `services → workers` 存在，但都是**函数内**导入（注册 ARQ 任务体 · `# noqa: F401`）⇒ **模块级环 = 0** ⇒ 不禁。

**T2-b · `schemas` 的 5 处下沉**（让方向变对 ⇒ **不需要 allowlist**）

| 从 | 搬什么 | 到 | 留下的 |
|---|---|---|---|
| `services/report/style.py` | `ReportStyle` · `HeaderFooterConfig` · `Margins` · `TableStyle`（**模型**）| `schemas/report_style.py` | `heat_detail_styles` · `resolve`（函数）留 services |
| `services/notifications/payload.py` | `NotificationDetail` · `NotificationPayload`（**模型**）| `schemas/notifications.py` | 载荷拼装逻辑留 services |
| `services/report/watermark.py` | `EXPORT_FORMATS`（**常量**）| `core/formats.py` | `render_csv` 留 services |
| `services/report/definition_service.py` | `MAX_ROWS_CEILING`（**常量**）| `core/limits.py` | 其余留 services |
| `services/property_auto_complete.py` | `COMMON_FIELDS` · `ESTIMATABLE_FIELDS`（**公开常量**）| `core/property_fields.py` | `PropertyAutoCompleter` 类本身留 services（**带行为** ⇒ 不下沉）|

- ⚠️ **旧路径留 re-export**（`services/report/style.py` 里 `from app.schemas.report_style import ReportStyle`）⇒ 不破现有 import ⇒ 且 re-export 方向是 **services → schemas**（合法）；
- ⚠️ `schemas/property.py` 的「唯一真相源 = `PropertyAutoCompleter` 的字段集」注释要改（真相源搬到 `core/property_fields.py` ⇒ 类从那里读 ⇒ 仍是**单一真相源**，只是位置变了）；
- ⇒ 下沉后 `schemas → services` = **0** ⇒ **无 allowlist**。

**T2-c · 守卫**

- `LAYERS` 扩到 **7 层**：`api · services · schemas · models · db · core · workers`；
- 逐层规则：api 禁 workers 之外的上层？⇒ **api 禁 `api` 自反**之外 ⇒ 具体：
  - `api ⊄ imports(api)`（自反忽略）· `services ⊄ imports(api)` · `schemas ⊄ imports(services, api)` · `models ⊄ imports(services, schemas, api)` · `db ⊄ imports(models, schemas, services, api)` · `core ⊄ imports(任何上层)` · `workers ⊄ imports(api)`；
- ⚠️ `models ⊄ imports(schemas)` —— 实测 `models → schemas` = **0** ⇒ 禁得住；
- ⚠️ `db ⊄ imports(models)` —— 实测 `db → {core}` ⇒ 禁得住；
- `gen_module_dependencies.py` 的 `GUARDED_LAYERS` 同步 ⇒ 依赖图重生成。

---

## T3 · 后端：core 向上依赖清零（allowlist 删除）

**T3-a · `core/errors.py` 的 3 处搬走**

| 现在 | 搬到 |
|---|---|
| `_audit_target_is_lane()`（读库判车道隔离）| `app/api/v1/_rbac_audit.py` |
| `_write_rbac_audit_row()`（写 `audit_logs`）| 同上 |
| `_record_rbac_denial()`（per-IP 滑动窗口限流）| 同上 |

- ⚠️ **行为必须不变**：审计行仍写 · 限流仍 **429** · 车道隔离早退仍生效（pytest 下不写真库）；
- ⚠️ 这 4 个函数**只在 `core/errors.py` 内部被调**（`:172` · `:319` · `:343`）⇒ ⇒ ⇒ **调用点也一起搬**（异常 handler 注册处）⇒ ⇒ ⇒ `core/errors.py` 只留「造错误响应」；
- ⚠️ `core/errors.py` 的 docstring（第 6-7 行）要跟着改（它现在宣称自己管 RBAC 审计 + 限流）。

**T3-b · `core/ai_audit_middleware.py` 的模块级 import 搬走**

- `from app.services.ai.arq_queue import enqueue_ai_audit_log`（**模块级**）⇒ 改成**构造注入**（middleware 构造函数接收一个可调用）⇒ 由上层（`main.py` / `app/core/__init__`）注入实现；
- ⇒ ⇒ ⇒ core **零**向上依赖 ⇒ `_ALLOWED_CORE_CROSS_LAYER` **删空**（该常量整体删除）⇒ 守卫写成 `core ⊄ imports(除 core 外任何层)`。

---

## T4 · 台账

- **闭 `TODO-167`** —— 前端 9 文件清零 + **订正计数口径**（`src/mocks` 的 36 处是 mock 本地常量 ⇒ 不是本条范围）；
- **闭 `TODO-234`** —— 7 层全进守卫 + `schemas` 方向修对（**不是** allowlist）；
- 新登记 1 条：**`app/services/**` 里「带行为的类」被 schema 依赖**（本批 `PropertyAutoCompleter` 用「常量下沉」绕过 ⇒ 机制仍在）⇒ 登记为「未来同类需裁决」。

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
   - 后端：schemas 5 处下沉后「schemas 不 import services」守卫红/绿
   - 后端：core 清零后「core 不 import 上层」守卫 + 审计行仍写 + 限流仍 429
⑧ 变异自证（/tmp 运行时插件 · 仓库零改动）：
   - 把某页改回占位 ⇒ 该页用例红
   - 把 schemas 的下沉 import 改回 services ⇒ 分层守卫红
   - 把 core 的 audit 懒导入改回模块级 ⇒ core 守卫红
```

---

## 执行顺序（**三段 · 每段末跑 QA 闸门**）

| 段 | 内容 | 风险 |
|---|---|---|
| **A3-1** | T1（前端占位清零 + store 扩 workspaceId）| 低（前端 · 契约零变化）|
| **A3-2** | T2（schemas 下沉 + 7 层守卫）| 中（后端 import 面广 · 但字段不变 ⇒ 契约零变化）|
| **A3-3** | T3（core 清零 + allowlist 删除）| **较高**（审计 / 限流的**行为**搬家 ⇒ 必须保行为）|

---

## 尚未解决

1. **`workspace_id` 取「当前项目的第一个 workspace」** —— 多 workspace 时不是「用户选的那个」⇒ 顶栏**没有** workspace 选择器 ⇒ 要么补选择器，要么登记为口径
2. **`PropertyAutoCompleter` 这类「带行为的类」** —— 本批用「常量下沉」绕过 ⇒ 机制仍在 ⇒ 登记
3. **`schemas → models.enums`** —— 现状 8 个文件依赖 `app.models.enums` ⇒ 方向向下（合法）但**模型层被 schema 依赖** ⇒ 与 `models ⊄ imports(schemas)` 的禁令**不对称** ⇒ 待裁决
4. **`api → workers` / `services → workers`** —— 函数内注册 ARQ 任务体 ⇒ 本批**不禁** ⇒ 但它意味着「workers 不是纯顶层」⇒ 口径待明
5. **`core/acl.py`** —— docstring 里提到 `app/services/report/definition_service.py` ⇒ 只是**注释**⇒ 不算依赖 ⇒ 但注释会腐烂
6. **A3-3 的行为回归** —— 审计行 / 429 的**触发点**搬家 ⇒ 需要专门测试 + 浏览器/车道双重确认
7. **批 S2l / S2m / T1 / A1 / A2 仍未 push**（`origin/main` = `84a1d41d`）⇒ 需另行授权
