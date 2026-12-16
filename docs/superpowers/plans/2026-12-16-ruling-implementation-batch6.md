# 裁决实施批 F（前端治理批）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 给「项目模板」建前端治理入口（列表 + 建 + 提交/审批/发布/下架 + 状态徽标 + 错误码分流），并补 `asset_subtype` 让资产列表能分出模板资产。

**Architecture:** 后端只补两处契约（① 全状态模板列表端点 ② `AssetResponse.asset_subtype`）；前端新增一个页面 + 一个 api 模块 + 一条路由 + 一个菜单项。动作按钮的禁用规则**只是体验**，后端状态机是唯一的闸。

**Tech Stack:** FastAPI + SQLAlchemy async + Alembic（后端）· React + antd v5 + axios + vitest + MSW（前端）· PG 18

**Spec:** `docs/PCS-UI-SPEC.md`（§5.2 路由表已列 `/config/project-templates`；§5.1 菜单项按角色隐藏）· `docs/PCS-NOTE-SPEC-template-governance-proxy-gate-2026-12-15.md`（批 E 的 SPEC 修订登记）

**上游批:** 裁决实施批 E（`docs/superpowers/plans/2026-12-15-ruling-implementation-batch5.md`）· 已提交 `18664e30`

---

## Global Constraints

- **契约变更只许一处批末滚**：`AssetResponse` 加字段 + 新增列表端点 ⇒ 改完 ⇒ **批末**滚 `pcs-backend/docs/openapi-baseline.json` + `pcs-frontend/openapi.snapshot.json` + `src/types/api.d.ts`（G-08 钩子会自动重生成后 3 个）。
- **裸载荷棘轮 = 71（顶满）** ⇒ 新响应模型**必须**是命名模型（`ProjectTemplateSummary` 已是）⇒ **不许**新增裸 `dict` 响应。
- **端点路径逐字写在装饰器上**（`project_templates.py` 的 router **不设 prefix**）⇒ 新端点照样逐字写。
- **SYSTEM_ADMIN 一人全权**（裁决 E3）⇒ 5 个治理端点 + 列表端点**全部** `require_roles(user, "SYSTEM_ADMIN")` ⇒ 前端菜单项**只对 SYSTEM_ADMIN 显示**（不是点了吃 403）。
- **不动 `spec/`**（原件冻结）⇒ SPEC 修订登记走 `docs/PCS-NOTE-SPEC-*.md`。
- **不改 `project_templates.status` 的真相源**：仍是 `config_assets.status` 的**镜像列**（E1）⇒ 后端**不许**在本批改状态机。
- **前端真 token**：`useAuth.getState().accessToken`（`DEV_BEARER` 只是 fallback）。
- **错误分流用 `extractPcsError`**（`src/api/errors.ts`）⇒ 别自己抄一份扁平版。
- **前端测试用 MSW**（`src/mocks/`）⇒ 新页面的 api 调用**必须有 mock handler**，否则 vitest 打真网。

---

## Review Focus

| # | 输入 / 条件 | 合理行为 | 归 Task |
|---|---|---|---|
| 1 | 非 SYSTEM_ADMIN 打开 `/config/project-templates` | **看不到菜单入口**；直接敲 URL ⇒ 后端 403（前端提示「需 SYSTEM_ADMIN」），**不是**空白页 | T3 |
| 2 | 对 DRAFT 模板点「发布」 | 按钮**禁用**；若绕过 UI 直接打 API ⇒ **409 `TEMPLATE_BAD_TRANSITION`**（不是 500、不是静默成功） | T2/T4 |
| 3 | 存量模板**没有资产**（`asset_id IS NULL`，`p10_023` 之前建的） | 动作 ⇒ **409 `TEMPLATE_NO_ASSET`** ⇒ 页面提示「该模板没有配置资产，无法治理」**并刷新列表** | T2 |
| 4 | 治理页要看到 DRAFT/PENDING 的模板 | 列表**必须含全部 5 态**（不是只有 PUBLISHED）⇒ 否则运营**没法提交自己建的模板** | T1 |
| 5 | 资产列表里混着模板资产与普通资产 | 前端**能分辨**（子类列/标签）⇒ 不再「长得一样」 | T5 |
| 6 | 建模板时 `default_config` 必填 | 本批表单**允许留空**（7 段全 None ⇒ 合法）⇒ 运营**不必**先懂 7 段配置才能建模板 | T2 |

---

## Task 0: 后端契约 —— 全状态模板列表端点

**Files:**
- Modify: `pcs-backend/app/api/v1/project_templates.py`（新端点）
- Modify: `pcs-backend/app/services/project_template_service.py`（`ProjectTemplateService` 旁加一个 classmethod）
- Test: `pcs-backend/tests/api/v1/test_project_template_governance_api.py`（既有文件，追加用例）

**Interfaces:**
- Consumes: `ProjectTemplateSummary`（既有）、`ProjectTemplateGovernance.to_summary`（既有）
- Produces: `GET /api/v1/admin/project-templates` → `response_model=list[ProjectTemplateSummary]`，**5 态全列**（按 `name` 排序）

- [ ] **Step 1: 写失败的测试**

追加到 `pcs-backend/tests/api/v1/test_project_template_governance_api.py`：

```python
async def test_admin_list_returns_all_five_statuses(
    strict_client, sample_admin_token, db_session, ...
):
    # 造 5 个模板，各处于一个状态（用 ProjectTemplateGovernance.transition 推进）
    r = await strict_client.get("/api/v1/admin/project-templates",
                                headers=_auth(sample_admin_token))
    assert r.status_code == 200
    assert {row["status"] for row in r.json()} == {
        "DRAFT", "PENDING", "APPROVED", "PUBLISHED", "OBSOLETE"}
```

同时追加一条「非 SYSTEM_ADMIN ⇒ 403」的用例（复用既有 admin token / 普通 token 夹具的写法）。

- [ ] **Step 2: 跑测试确认失败**

`cd pcs-backend && uv run pytest tests/api/v1/test_project_template_governance_api.py -x -q`
Expected: FAIL（404 / 405，路由不存在）

- [ ] **Step 3: 实现**

service 侧加一个 classmethod，**照抄 `list_published` 的形状**（批量取默认等级 ⇒ 无 N+1），差别只有一处：`where(ProjectTemplate.status == ConfigStatus.PUBLISHED.value)` 改成 **`status.in_([5 态])`**。

⚠️ **不要改 `list_published`** —— 它是**向导侧**的「选模板」列表 ⇒ 只列 PUBLISHED 是**有意的**（docstring 里写明理由）。

端点侧照抄既有治理端点的形状：`require_roles(user, "SYSTEM_ADMIN")` + `response_model=list[ProjectTemplateSummary]` + `summary=` 写明「SYSTEM_ADMIN · 裁决实施批 F」。

⚠️ **零裸字段**：返回 `list[ProjectTemplateSummary]` ⇒ 裸字段数不变（71）。

- [ ] **Step 4: 跑测试确认通过**

同 Step 2 命令 ⇒ Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add pcs-backend/app/api/v1/project_templates.py \
        pcs-backend/app/services/project_template_service.py \
        pcs-backend/tests/api/v1/test_project_template_governance_api.py
git commit -m "feat(batch-f): 全状态模板列表端点（治理页的数据源）"
```

---

## Task 1: 前端 api 模块 + 页面

**Files:**
- Create: `pcs-frontend/src/api/projectTemplates.ts`
- Create: `pcs-frontend/src/pages/config/ProjectTemplatePage.tsx`
- Create: `pcs-frontend/src/mocks/projectTemplates.ts`
- Test: `pcs-frontend/tests/api/project_templates_api.test.ts`
- Test: `pcs-frontend/tests/pages/config/ProjectTemplatePage.test.tsx`

**Interfaces:**
- Consumes: `components['schemas']['ProjectTemplateSummary']`（生成类型 · T0 之后契约里有 `ProjectTemplateSummary`）
- Produces: `projectTemplatesApi.listAll()` / `.create(body)` / `.transition(id, action)`，其中 `action ∈ 'submit'|'approve'|'publish'|'obsolete'`

- [ ] **Step 1: 写失败的测试**

`tests/api/project_templates_api.test.ts`：MSW 起 handler ⇒ 断言
- `listAll()` ⇒ 请求打到 `/api/v1/admin/project-templates` ⇒ 返回数组
- `transition(id, 'publish')` ⇒ 请求打到 `/api/v1/project-templates/{id}/publish`（**注意前缀不同**：列表在 `/admin/` 下，动作在 `/project-templates/` 下）

`tests/pages/project_template_page.test.tsx`：渲染页 ⇒ 断言
- 状态徽标：5 态各一个 Tag，`data-status` 属性等于后端状态串
- 按钮启用规则：DRAFT 行只有「提交」可点；PENDING 行只有「审批」可点；APPROVED 行只有「发布」可点；PUBLISHED 行只有「下架」可点
- 错误分流：mock 返回 409 `TEMPLATE_BAD_TRANSITION` ⇒ 页面出现该错误文案 **且列表被刷新**（重新打了列表请求）

- [ ] **Step 2: 跑测试确认失败**

`cd pcs-frontend && npm run test -- project_template` ⇒ Expected: FAIL（模块不存在）

- [ ] **Step 3: 实现 api 模块**

照抄 `src/api/admin.ts` 的形状（axios `api` 实例 + `.then((r) => r.data)` + `components['schemas'][...]` 取类型）：

```ts
export type ProjectTemplateSummary = components['schemas']['ProjectTemplateSummary'];
export type TemplateAction = 'submit' | 'approve' | 'publish' | 'obsolete';

export const projectTemplatesApi = {
  listAll: () => api.get<ProjectTemplateSummary[]>('/admin/project-templates').then(r => r.data),
  create: (body: CreateProjectTemplateRequest) =>
    api.post<ProjectTemplateSummary>('/project-templates', body).then(r => r.data),
  transition: (templateId: string, action: TemplateAction) =>
    api.post<ProjectTemplateSummary>(`/project-templates/${templateId}/${action}`).then(r => r.data),
};
```

⚠️ `create` 的请求体类型 `CreateProjectTemplateRequest` 是**生成类型**；⚠️ `default_config` 在**契约里是必填** ⇒ 本批表单**始终**传 `{}`（7 段全 None ⇒ 合法）。

- [ ] **Step 4: 实现页面**

照抄 `src/pages/config/AssetListPage.tsx` 的形状（antd `Table` + `Tag` + `Space` + `StrictColumns` + `data-testid`）：

- 列：名称 / 行业 / 版本 / **状态徽标**（5 态 Tag，色板**复用** `AssetListPage` 的 `STATUS_TAG_COLOR` 口径：`DRAFT=default · PENDING=blue · APPROVED=cyan · PUBLISHED=green · OBSOLETE=default`）/ 清单条目数 / 操作
- 操作按钮的启用规则**只按状态**（后端才是闸）：
  `DRAFT→提交` · `PENDING→审批` · `APPROVED→发布` · `PUBLISHED→下架` · `OBSOLETE→无`
- 「新建模板」按钮 ⇒ antd `Modal` + `Form`，字段**只有 4 个**：名称 / 行业 / 版本 / 默认单位制（默认 `SI`）⇒ 提交时 `default_config: {}`（**本批不做 7 段配置表单** —— 见待裁 #2）
- 动作成功后**用响应里的 `ProjectTemplateSummary` 就地更新该行**（不整表重取）；动作失败 ⇒ 读 `extractPcsError(err)` ⇒ 按 `code` 分流：

| 后端码 | HTTP | 前端表现 |
|---|---|---|
| `TEMPLATE_BAD_TRANSITION` / `TEMPLATE_NO_ASSET` | 409 | 「当前状态不允许该操作」+ **重新拉列表**（状态可能已被别人改过）|
| `TEMPLATE_NOT_FOUND` | 404 | 「模板不存在」+ 重新拉列表 |
| `HTTP_403` / `INVALID_ROLE` | 403 | 「该操作需要 SYSTEM_ADMIN」 |

- [ ] **Step 5: MSW handler**

`src/mocks/projectTemplates.ts`：GET `/api/v1/admin/project-templates`（返 5 态各一行）+ POST 4 个动作端点（返改后状态）+ POST `/api/v1/project-templates`（201）。在 `src/mocks/handlers.ts` 里注册。

- [ ] **Step 6: 跑测试确认通过**

`cd pcs-frontend && npm run test -- project_template` ⇒ Expected: PASS

- [ ] **Step 7: 提交**

```bash
git add pcs-frontend/src/api/projectTemplates.ts \
        pcs-frontend/src/pages/config/ProjectTemplatePage.tsx \
        pcs-frontend/src/mocks/projectTemplates.ts \
        pcs-frontend/tests/api/project_templates_api.test.ts \
        pcs-frontend/tests/pages/config/ProjectTemplatePage.test.tsx
git commit -m "feat(batch-f): 项目模板治理页（列表 + 5 动作 + 状态徽标 + 错误分流）"
```

---

## Task 2: 路由 + 菜单（挂上线）

**Files:**
- Modify: `pcs-frontend/src/pages/routeWrappers.tsx`（加 `ProjectTemplateRoute`）
- Modify: `pcs-frontend/src/App.tsx`（加路由）
- Modify: `pcs-frontend/src/layouts/MainLayout.tsx`（加菜单项）

**Interfaces:**
- Consumes: `ProjectTemplatePage`（T1 产出）
- Produces: 路由 `/config/project-templates`（**SPEC §5.2 路由表逐字一致**）

- [ ] **Step 1: 加 route wrapper**

照抄 `AssetListRoute` 的形状（`useFetch` 拿列表 ⇒ 页面）。⚠️ `useFetch` 是 routeWrappers 里的**模块私有**函数 ⇒ 新 wrapper 就在同文件里写。

⚠️ **列表要带 token** ⇒ `useFetch` 内部已带会话 token（bug-2169 修过）⇒ 直接用。

- [ ] **Step 2: 加路由**

`App.tsx` 的「基础配置」组内加：

```tsx
{ path: 'config/project-templates', element: <ProjectTemplateRoute /> },
```

⚠️ **路径逐字**：`/config/project-templates`（SPEC §5.2）⇒ **不叫** `/config/templates`（那是「模板文件」）。

- [ ] **Step 3: 加菜单项**

`MainLayout.tsx` 的 `group('基础配置', 'config', [...])` 内加：

```tsx
{ key: '/config/project-templates', label: '项目模板' },
```

⚠️ **只对 SYSTEM_ADMIN 显示** ⇒ `buildMenuItems(isSystemAdmin)` 已经收了这个参数 ⇒ 参照既有的「用户管理」写法（**在 `isSystemAdmin ? [...] : []` 的分支里**）⇒ 普通用户**看不到入口**。

- [ ] **Step 4: 验证**

`cd pcs-frontend && npm run typecheck && npm run lint` ⇒ Expected: 0

- [ ] **Step 5: 提交**

```bash
git add pcs-frontend/src/pages/routeWrappers.tsx pcs-frontend/src/App.tsx \
        pcs-frontend/src/layouts/MainLayout.tsx
git commit -m "feat(batch-f): 模板治理页挂路由与菜单（仅 SYSTEM_ADMIN 可见）"
```

---

## Task 3: `AssetResponse.asset_subtype`（TODO-317）

**Files:**
- Modify: `pcs-backend/app/schemas/config.py`（`AssetResponse` 加一个可空字段）
- Modify: `pcs-frontend/src/pages/config/AssetListPage.tsx`（加「子类」列）
- Test: `pcs-backend/tests/api/v1/test_config_assets_list.py`（追加用例）
- Test: `pcs-frontend/tests/pages/config/AssetListPage.test.tsx`（**既有文件** · 追加用例）

**Interfaces:**
- Consumes: `config_assets.asset_subtype`（**列已存在** · 批 E 的 `p10_023` 写的取值 `PROJECT_TEMPLATE`）
- Produces: `AssetResponse.asset_subtype: str | None`

- [ ] **Step 1: 写失败的测试**

后端：GET `/api/v1/config/assets` ⇒ 某行的 `asset_subtype == "PROJECT_TEMPLATE"`（造一条带 `asset_subtype` 的资产）。
前端：资产列表渲染出子类标签。

- [ ] **Step 2: 跑测试确认失败**

⇒ Expected: FAIL（字段不存在 ⇒ KeyError / 渲染不出）

- [ ] **Step 3: 实现**

后端 `AssetResponse` 加：

```python
asset_subtype: str | None = Field(
    None,
    description="资产子类（PROJECT_TEMPLATE 等；NULL = 未细分）",
)
```

⚠️ **加可空字段 ⇒ 不改既有字段的顺序/语义** ⇒ 只加一行。
✅ **不用改装配代码** —— `GET /config/assets` 的实现是 `[AssetResponse.model_validate(r) for r in rows]`（`app/api/v1/config.py:222`）⇒ 加上 `from_attributes` 就会**自动映射** ORM 的 `ConfigAsset.asset_subtype`（列已存在 · `app/models/config_domain.py:68`）。

前端 `AssetListPage`：加一列「子类」⇒ `row.asset_subtype ?? '—'`；并在「操作」列的「查看」之外**不**加新按钮（发布动作见 Task 4）。

- [ ] **Step 4: 跑测试确认通过**

⇒ Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add pcs-backend/app/schemas/config.py pcs-frontend/src/pages/config/AssetListPage.tsx \
        pcs-backend/tests/api/v1/test_config_assets_list.py \
        pcs-frontend/tests/pages/config/AssetListPage.test.tsx
git commit -m "feat(batch-f): AssetResponse 带 asset_subtype（模板资产可分辨）"
```

---

## Task 4: 配置资产的「提交 / 发布 / 作废」接线（TODO-312）

**Files:**
- Modify: `pcs-frontend/src/pages/config/AssetListPage.tsx`
- Test: `pcs-frontend/tests/pages/config/AssetListPage.test.tsx`

**Interfaces:**
- Consumes: **既有**端点 `POST /api/v1/config/assets/{asset_id}/{submit|approve|publish|obsolete}`（**零后端改动**）· `AssetResponse`
- Produces: 资产行上的 4 个动作按钮（按 5 态启用）

- [ ] **Step 1: 写失败的测试**

断言：DRAFT 行的「提交」可点；PUBLISHED 行的「发布」**禁用**（PENDING 才能发布）；点「提交」⇒ 打了 `POST /api/v1/config/assets/{id}/submit`。

- [ ] **Step 2: 跑测试确认失败** ⇒ FAIL

- [ ] **Step 3: 实现**

在 `AssetListPage` 的「操作」列加 4 个按钮（`submit` / `approve` / `publish` / `obsolete`），启用规则与模板治理页**同一张表**（DRAFT→提交 · PENDING→审批 · APPROVED→发布 · PUBLISHED→下架）。

⚠️ **调用方**：资产列表现在是 `useFetch('/api/v1/config/assets')` ⇒ **只读**；动作需要 **mutation** ⇒ 用 axios `api`（`src/api/client.ts`）⇒ **不要**用 `useFetch`（它是只读的 GET 通道）。

⚠️ **既有 props**（`onEdit` / `onApprove` / `onVersion`）是 `AssetListRoute` **没传**的死 props ⇒ 本 Task **不动它们**（不动不是我改的代码）⇒ 新按钮自己发请求。

- [ ] **Step 4: 跑测试确认通过** ⇒ PASS

- [ ] **Step 5: 提交**

```bash
git add pcs-frontend/src/pages/config/AssetListPage.tsx \
        pcs-frontend/tests/pages/config/AssetListPage.test.tsx
git commit -m "feat(batch-f): 配置资产接上提交/审批/发布/下架（TODO-312）"
```

---

## Task 5: 契约滚动 + 批末闸门

**Files:**
- Modify: `pcs-backend/docs/openapi-baseline.json`（**批末滚一次**）
- Modify: `pcs-backend/docs/openapi.json` + `pcs-frontend/openapi.snapshot.json` + `pcs-frontend/src/types/api.d.ts`（G-08 钩子自动重生成）
- Modify: `TODOS.md`（关 TODO-314 / 317 / 312 · 新登记遗留）
- Create: `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch6.md`

- [ ] **Step 1: 滚 baseline**

```bash
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py
```
⚠️ 裸字段数**必须还是 71** ⇒ 若涨了 ⇒ 有端点漏了命名响应模型 ⇒ **回去改**。
再滚 `pcs-backend/docs/openapi-baseline.json`（G-08 门禁 `--check-baseline` 的口径）。

- [ ] **Step 2: 跑五条车道（逐条列名 + skip 数 + 与上批对比）**

```
cd pcs-backend && uv run pytest                              # 默认车道
cd pcs-backend && bash scripts/pytest_pg.sh                  # PG 车道（**唯一入口**）
cd pcs-backend && bash scripts/pytest_e2e.sh                 # E2E 车道（**唯一入口**）
cd pcs-backend && uv run pytest -m visual                    # 视觉车道
```
⚠️ **PG 与 E2E 互斥 ⇒ 严格串行**（同一个 `pcs_pgtest`）。
⚠️ 每条车道**独立日志 + 以 `EXIT=` 行为完成标记** ⇒ 百分比行不是证据。
⚠️ **skip 数必须与上批对比**（上批：默认 386 skipped）⇒ 「绿」可能是跳过换来的（`TODO-319`）。

- [ ] **Step 3: 跑仓内闸门（12 条，逐条记退出码）**

`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` ·
`check_sast.py` · `scan_image_vulns.py`（**两个镜像**：`pcs-backend:local` 与 `pcs-backend:worker --system-only`）·
`check_base_image_pin.py` · `pcs-backend/scripts/check_alert_rules.sh` ·
`pcs-backend/scripts/check_openapi_payload_coverage.py`（**后端 venv 的解释器**）·
`pcs-backend/scripts/check_migration_idempotency.py`（**带 `pcs-backend/` 前缀**）·
`gate_08_openapi_contract.sh --check-baseline` · `scripts/check_todo_ledger.py`

- [ ] **Step 4: 两库 `alembic check`（独立进程 + 直查库）**

本批**无新迁移** ⇒ 两库都应停在 `p10_023 (head)`。⚠️ 一库一进程（`settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查 `alembic_version`**。

- [ ] **Step 5: 前端回归**

`npm run typecheck` · `npm run lint` · `npm run test`（≥ 上批 baseline：150 files / 1308 tests）
⇒ 浏览器（`CI=1 ~/.claude/skills/gstack/browse/dist/browse`）：login 200 → 仪表盘 → **`/config/project-templates` 可达且渲染** → 逐个动作点一遍 ⇒ 控制台无 antd/React/TS error ⇒ 网络无 404/5xx。

- [ ] **Step 6: 报告 + 台账**

报告落 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch6.md`（**gitignored**）⇒
**关键结论同步进 `TODOS.md`**（报告不随仓库分发）。
⇒ **CRITICAL 0 / HIGH 0** 才能收工。

- [ ] **Step 7: 提交**

```bash
git add pcs-backend/docs pcs-frontend/openapi.snapshot.json pcs-frontend/src/types/api.d.ts TODOS.md
git commit -m "docs(batch-f): 契约滚动 + 批末闸门结论"
```

---

## 尚未解决的问题（待裁）

| # | 问题 | 推荐 |
|---|---|---|
| 1 | **全状态列表端点的形状** —— 新端点 `GET /admin/project-templates`，还是给既有 `GET /project-templates` 加 `?status=` 参数？ | **新端点**（批 E 特意把既有端点限定为「只列 PUBLISHED · 供向导选」⇒ 混在一起会让那条 docstring 的理由失效） |
| 2 | **建模板表单的深度** —— 本批只做 4 个字段（名称/行业/版本/单位制）+ 空 `default_config`，还是做**完整 7 段配置表单**？ | **只做 4 个字段**（7 段表单 = 一整个页面 + 互斥校验 UX ⇒ 独立批） |
| 3 | **是否把 `TODO-312` 合并进本批**（Task 4）？ | **合并**（端点已存在 ⇒ 纯前端 ⇒ 同一个治理面） |
| 4 | **契约变更的滚动时机** —— `AssetResponse` 加字段 + 新端点 ⇒ 要滚 baseline | **批末一次**（本批只有一处契约变更） |
| 5 | **治理页的可见范围** —— 5 个端点全限 SYSTEM_ADMIN ⇒ 若「运营」不是 SYSTEM_ADMIN，运营**永远看不到这个页面** | 本批**只对 SYSTEM_ADMIN 开放**（照 E3 裁决）；若要放开 ⇒ **产品裁决**（改 ACL = 改契约 + 改 SPEC） |
| 6 | **`TODO-319`（默认车道的 skip fail-closed 闸）** —— 本批**不做** | 仍开着 ⇒ 车道结论继续**逐条写 skip 数** |
| 7 | **`TODO-320`（`tests/services/**` 仍可用 `client`）** —— 本批**不做** | 仍开着 |
