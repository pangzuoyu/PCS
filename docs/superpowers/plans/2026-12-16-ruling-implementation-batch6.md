# 裁决实施批 F（前端治理批）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** ① 给「项目模板」建前端治理入口（列表 + 建 + 提交/审批/发布/下架 + 状态徽标 + 错误码分流）② 补 `asset_subtype` 让资产列表能分出模板资产 ③ **把「绿灯可能是跳过换来的」变成红灯**（默认车道 skip 闸）④ 夹具收敛续（`tests/` 全树不再自动补授权）。

**Architecture:** 后端补两处契约（① 全状态模板列表端点 ② `AssetResponse.asset_subtype`）；前端新增一个页面 + 一个 api 模块 + 一条路由 + 一个菜单项；**流程侧**加一条默认车道入口脚本 + 两条守卫（skip 闸 / 夹具棘轮扩到全树）。动作按钮的禁用规则**只是体验**，后端状态机是唯一的闸。

**✅ 裁决（2026-12-16 · 人裁）**：待裁 7 条**全部有结论** —— ① ~⑤ 采推荐 ⑥ `TODO-319` ⑦ `TODO-320` **并入本批** ⇒ ⇒ ⇒ **本计划可执行**。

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
- **默认车道从本批起只有一个入口**：`cd pcs-backend && bash scripts/pytest_default.sh` ⇒ ⇒ ⇒ **裸 `uv run pytest` 不再是入口**（它没有 fail-closed 闸）。
- **skip 预算**：`pcs-backend/scripts/default_lane_skip_baseline.txt` = 默认车道的 skip 数**上限** ⇒ ⇒ ⇒ **涨了必须显式改基线文件**（改动在 diff 里看得见）⇒ ⇒ ⇒ 迁夹具**不许**改 skip 数（涨了 = 迁错了）。
- **夹具棘轮扩到 `tests/` 全树**：基线 = 全树用 `client` 的文件数（当前 **27**）⇒ ⇒ ⇒ **只许降不许涨**（每迁一个降一个）。

---

## Review Focus

| # | 输入 / 条件 | 合理行为 | 归 Task |
|---|---|---|---|
| 1 | 非 SYSTEM_ADMIN 打开 `/config/project-templates` | **看不到菜单入口**；直接敲 URL ⇒ 后端 403（前端提示「需 SYSTEM_ADMIN」），**不是**空白页 | T0/T2 |
| 2 | 对 DRAFT 模板点「发布」 | 按钮**禁用**；若绕过 UI 直接打 API ⇒ **409 `TEMPLATE_BAD_TRANSITION`**（不是 500、不是静默成功） | T1/T4 |
| 3 | 存量模板**没有资产**（`asset_id IS NULL`，`p10_023` 之前建的） | 动作 ⇒ **409 `TEMPLATE_NO_ASSET`** ⇒ 页面提示「该模板没有配置资产，无法治理」**并刷新列表** | T1 |
| 4 | 治理页要看到 DRAFT/PENDING 的模板 | 列表**必须含全部 5 态**（不是只有 PUBLISHED）⇒ 否则运营**没法提交自己建的模板** | T0 |
| 5 | 资产列表里混着模板资产与普通资产 | 前端**能分辨**（子类列/标签）⇒ 不再「长得一样」 | T3 |
| 6 | 建模板时 `default_config` 必填 | 本批表单**允许留空**（7 段全 None ⇒ 合法）⇒ 运营**不必**先懂 7 段配置才能建模板 | T1 |
| 7 | **Redis 没起**时跑默认车道 | 判**红灯**（不是「跳过一堆 ⇒ 照样绿」）⇒ ⇒ ⇒ 依赖真 Redis 的用例**必须真跑** | T5 |
| 8 | 默认车道的 skip 数比上批**多了** | 判**红灯** ⇒ ⇒ ⇒ 「多出来的 skip」必须被解释（基线文件显式改 + 报告写明） | T5 |
| 9 | `tests/services/**` 里的用例走**项目维度**端点 | 无授权 ⇒ **404**（不是「client 自动补授权 ⇒ 照样过」）⇒ ⇒ ⇒ 端点缺守卫**当场红** | T6 |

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

## Task 5: 默认车道的 **skip fail-closed 闸**（TODO-319）

**Files:**
- Create: `pcs-backend/scripts/pytest_default.sh`
- Create: `pcs-backend/scripts/default_lane_skip_baseline.txt`
- Create: `pcs-backend/tests/scripts/test_pytest_default_gate.py`
- Modify: `pcs-backend/CLAUDE.md`（批末闸门清单：默认车道入口 + skip 数口径）

**Interfaces:**
- Consumes: `pcs-backend/scripts/pytest_pg.sh`（**形状模板**：三道 fail-closed 闸）
- Produces: `bash scripts/pytest_default.sh` = 默认车道的**唯一入口**

⚠️ **为什么必须有它（TODO-319 的证据）** —— 批 E 的默认车道**前 3 轮**的「绿」里
`test_edit_lock_api.py` 的 **8 个用例**一直 `pytest.skip`（理由 = 真 Redis 没起）
⇒ ⇒ ⇒ **那 8 条从来没真跑过** ⇒ ⇒ ⇒ Redis 一起来就集体 404 ⇒ ⇒ ⇒
**绿灯不携带信息**。⇒ ⇒ ⇒ 默认车道补同款闸。

⚠️ **默认车道与 PG 车道的 skip 口径不同** ⇒ ⇒ ⇒ **不能照抄「零 skip」**：
默认车道**故意** skip 掉整批 `pg` 用例（`conftest.py::pytest_collection_modifyitems`
的规则 ② ⇒ 默认车道零连真 PG）⇒ ⇒ ⇒ 所以默认车道的闸是 **「skip 预算」**
（≤ 基线），不是「零 skip」。

- [ ] **Step 1: 写失败的守卫测试**

Create `pcs-backend/tests/scripts/test_pytest_default_gate.py`（照 `tests/scripts/test_pytest_pg_gate.py` 的形状）：
- 脚本存在且**可执行**
- **Redis 没起 ⇒ 非零退出** + 提示里含 `redis`（用 `DEFAULT_COMPOSE_PROJECT=pcs_absent_project` 模拟 ⇒ 照 PG 闸门那套）
- **收集到 0 个测试 ⇒ 非零退出**（用环境变量覆盖测试选择器 ⇒ 收集到 0）
- **skip 超预算 ⇒ 非零退出**（把基线**临时**压到 0 ⇒ 必红）
- 基线文件存在且内容是**整数**

- [ ] **Step 2: 跑测试确认失败**

`cd pcs-backend && uv run pytest tests/scripts/test_pytest_default_gate.py -q`
Expected: FAIL（脚本不存在）

- [ ] **Step 3: 实现脚本**

照 `scripts/pytest_pg.sh` 的形状，但**四道闸**：

| 闸 | 判据 | 失败文案要点 |
|---|---|---|
| ① **外部服务前置** | `docker compose ps` 里 `redis` **running** | 「redis 没起 ⇒ 依赖真 Redis 的用例会 skip ⇒ ⇒ ⇒ 绿灯不携带信息 ⇒ ⇒ ⇒ 先起 redis」 |
| ② **收集到 0** | 收集数 > 0 | 「收集到 0 个测试不是通过」 |
| ③ **墙钟超时** | 默认 **2400s**（批 E 实测 20:24 ⇒ 2 倍余量） | 「挂死 ⇒ 不可判定 ⇒ 判红」 |
| ④ **skip 预算** | `skipped` 数 ≤ `default_lane_skip_baseline.txt` | 「skip 数超预算 ⇒ 有用例从『跑过』变成『跳过』⇒ ⇒ ⇒ 解释它或改基线」 |

⚠️ **不许**在这条车道里 `export PCS_TEST_LANE=1` ⇒ 那会让 `pg`/`e2e` 用例也跑 ⇒
默认车道「零连真 PG / 真 Redis 隔离」就没了 ⇒ ⇒ ⇒ **只加闸，不改隔离**。

⚠️ **deselected ≠ skipped**（那是 marker 过滤掉的）⇒ 只看**摘要行**（`tail -1`）。
⚠️ **skip 明细落盘**：用 `-rs` 把「谁被 skip」写进 `.tmp/default_lane_skips.txt`
⇒ ⇒ ⇒ 批末闸门可以直接引用（**「多少 passed」看不出「该跑的没跑」**）。

- [ ] **Step 4: 写基线文件**

`pcs-backend/scripts/default_lane_skip_baseline.txt` = `386`（批 E 权威值 · Redis 起着时）
⇒ 文件里**只放一个整数**（脚本按 `int` 读）⇒ 注释另起一行以 `#` 开头。

- [ ] **Step 5: 跑守卫测试确认通过**

同 Step 2 ⇒ Expected: PASS

- [ ] **Step 6: 改 `pcs-backend/CLAUDE.md` 的批末闸门清单**

- 默认车道入口：`cd pcs-backend && uv run pytest` ⇒ 改成 **`cd pcs-backend && bash scripts/pytest_default.sh`（唯一入口）**
- 车道结论**必须**写 **skip 数** + 与上批**对比**（上批 386）⇒ 「skip 变少 = 有用例从跳过变成跑过 ⇒ 那是**加覆盖**，不是退化」
- 「外部服务没起 ⇒ skip」⇒ 判**红灯**，不是绿灯
- ⚠️ **散文里不许写 `〔判据=…〕`**（判据形态只由 `<!-- GATE-LIST -->` 块承载 ⇒ 否则语义闸打红）

- [ ] **Step 7: 跑文档闸门**

`python3 scripts/check_claude_md_gate_paths.py` + `python3 scripts/check_claude_md_gate_semantics.py`
⇒ Expected: exit 0（新增的 `scripts/pytest_default.sh` 路径必须**真实存在** ⇒ 路径闸会核）

- [ ] **Step 8: 提交**

```bash
git add pcs-backend/scripts/pytest_default.sh \
        pcs-backend/scripts/default_lane_skip_baseline.txt \
        pcs-backend/tests/scripts/test_pytest_default_gate.py \
        pcs-backend/CLAUDE.md
git commit -m "feat(batch-f): 默认车道 skip fail-closed 闸（TODO-319）"
```

---

## Task 6: 夹具收敛续 —— 棘轮扩到 `tests/` 全树（TODO-320）

**Files:**
- Modify: `pcs-backend/tests/api/v1/test_client_fixture_usage_guard.py`（扫描根改全树）
- Modify: **24 个**用 `client` 的测试文件（清单见下）

**Interfaces:**
- Consumes: `grant_actor_project` / `grant_project` 夹具 · `strict_client` fixture
- Produces: 守卫扫**全 `tests/` 树** ⇒ `CLIENT_FILE_BASELINE = 27`（当前全树用量）⇒ **只许降**

⚠️ **批 E 的教训（bug-2389 / bug-2391 / bug-2392）** —— 迁夹具**不能只改夹具名** ⇒
⇒ ⇒ 每个走**项目维度**的请求都要**逐例**补 `UserProject` 授权 ⇒ ⇒ ⇒
批量改名**必漏**（批 E 漏了 6 个文件）⇒ ⇒ ⇒ 本 Task **必须逐文件定向跑**。

**当前用 `client` 的 24 个非 `api/v1` 文件**（AST 实测 · 2026-12-16）：

```
tests/core/test_validation_echo_truncation.py
tests/services/common/test_heating_value_calc.py
tests/services/cv/test_flashing_correction.py
tests/services/pipe/test_pipe_chain.py
tests/services/psychro/test_glycol_dehydration.py
tests/services/psychro/test_glycol_dehydration_api.py
tests/services/test_ai_settings.py
tests/services/test_atmosphere.py
tests/services/test_calc_results_atmosphere_pa.py
tests/services/test_pipe_class_import.py
tests/services/test_pressure_unit_hint.py
tests/test_audit_query.py
tests/test_auth.py
tests/test_change_impact.py
tests/test_checklist.py
tests/test_deliverables_api.py
tests/test_dual_engine.py
tests/test_health.py
tests/test_lineage_api.py
tests/test_rbac_audit.py
tests/test_records.py
tests/test_token_issuer_endpoints.py
tests/test_workspace.py
tests/test_workspace_archive.py
```

- [ ] **Step 1: 守卫的扫描根改全树**

`API_V1_DIR = Path(__file__).resolve().parent` ⇒ 改成 `TESTS_DIR = Path(__file__).resolve().parents[1]`
⇒ 棘轮 `CLIENT_FILE_BASELINE = 27`（全树当前用量）⇒ **只许降不许涨**。

⚠️ **「跳过自己」**那段按**文件名**排除 ⇒ 扫全树后**依然**排除本文件 ⇒ 不用改。
⚠️ **先 grep 引用**：`API_V1_DIR` / `CLIENT_FILE_BASELINE` 可能被别的文件引用
（`tests/test_strict_client_ratchet.py` 之类）⇒ ⇒ ⇒ **一起改**，否则那些守卫红。

- [ ] **Step 2: 跑守卫确认它红了**

`cd pcs-backend && uv run pytest tests/api/v1/test_client_fixture_usage_guard.py -q`
Expected: **口径闸红**（24 个新文件用了 `client` 却没 `# client-ok:` 理由）⇒ 这正是要清的

- [ ] **Step 3: 逐文件迁移（24 个）**

每个文件两条路：
- **不走项目维度端点** ⇒ 纯改夹具名 `client` → `strict_client`（零补授权）
- **走项目维度端点** ⇒ 改夹具名 **+** 显式补授权：
  - JWT 只带 `sub`（用户名）⇒ `grant_actor_project("<sub>", project_id)`
  - JWT 带 `user_id` claim / 合成 id ⇒ **`grant_project(user_id, project_id)`**
    （⚠️ 用错 ⇒ **挂错人 ⇒ 恒 404** ⇒ 这正是批 E 的坑）

⚠️ **授权行要挂在「记录自己的 `project_id`」上**（不是随手一个项目）⇒
⇒ ⇒ 需要先回查那一行的 `project_id`（照 `tests/api/v1/test_edit_lock_api.py::_seed_and_grant` 的形状）。

- [ ] **Step 4: 每迁一个 ⇒ 棘轮 −1**

改 `CLIENT_FILE_BASELINE`（27 → 26 → …）⇒ ⇒ ⇒ 迁一个降一个 ⇒ **数量不会反弹**。

- [ ] **Step 5: 定向跑这 27 个文件**

```bash
cd pcs-backend && uv run pytest tests/api/v1/test_client_fixture_usage_guard.py \
  tests/core/test_validation_echo_truncation.py \
  tests/services/common/test_heating_value_calc.py \
  ... （上面清单的其余 22 个） ...
```
⇒ Expected: 全绿，且 **skip 数不涨**（迁夹具**不该**改 skip 数 ⇒ 涨了 ⇒ **迁错了** ⇒ 回去查）

- [ ] **Step 6: 跑全量默认车道（经 Task 5 的脚本）**

`cd pcs-backend && bash scripts/pytest_default.sh`
⇒ Expected: exit 0（**skip 数 ≤ 基线**）

- [ ] **Step 7: 提交**

```bash
git add pcs-backend/tests
git commit -m "feat(batch-f): 夹具棘轮扩到全树并迁完 24 个文件（TODO-320）"
```

---

## Task 7: 契约滚动 + 批末闸门

**Files:**
- Modify: `pcs-backend/docs/openapi-baseline.json`（**批末滚一次**）
- Modify: `pcs-backend/docs/openapi.json` + `pcs-frontend/openapi.snapshot.json` + `pcs-frontend/src/types/api.d.ts`（G-08 钩子自动重生成）
- Modify: `TODOS.md`（关 **TODO-312 / 314 / 317 / 319 / 320** · 新登记遗留）
- Create: `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch6.md`

- [ ] **Step 1: 滚 baseline**

```bash
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py
```
⚠️ 裸字段数**必须还是 71** ⇒ 若涨了 ⇒ 有端点漏了命名响应模型 ⇒ **回去改**。
再滚 `pcs-backend/docs/openapi-baseline.json`（G-08 门禁 `--check-baseline` 的口径）。

- [ ] **Step 2: 跑五条车道（逐条列名 + skip 数 + 与上批对比）**

```
cd pcs-backend && bash scripts/pytest_default.sh             # 默认车道（**唯一入口** · Task 5 新增）
cd pcs-backend && bash scripts/pytest_pg.sh                  # PG 车道（**唯一入口**）
cd pcs-backend && bash scripts/pytest_e2e.sh                 # E2E 车道（**唯一入口**）
cd pcs-backend && uv run pytest -m visual                    # 视觉车道
```
⚠️ **PG 与 E2E 互斥 ⇒ 严格串行**（同一个 `pcs_pgtest`）。
⚠️ 每条车道**独立日志 + 以 `EXIT=` 行为完成标记** ⇒ 百分比行不是证据。
⚠️ **skip 数必须与上批对比**（上批：默认 **386** skipped）⇒ 「绿」可能是跳过换来的。
⚠️ **默认车道从本批起走脚本**（Task 5）⇒ 它自己带四道 fail-closed 闸
（Redis 前置 / 收集到 0 / 墙钟超时 / **skip 预算**）⇒ ⇒ ⇒ 绿灯**不再可能是跳过换来的**。
⚠️ **skip 预算超了 ⇒ 先解释再改基线** ⇒ 基线文件的改动必须**在 diff 里看得见**。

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

## 裁决记录（2026-12-16 · 人裁）—— 7 条全部有结论

| # | 问题 | 裁决 |
|---|---|---|
| 1 | **全状态列表端点的形状** | ✅ **新端点** `GET /admin/project-templates`（批 E 特意把既有端点限定为「只列 PUBLISHED · 供向导选」⇒ 混在一起会让那条 docstring 的理由失效）⇒ **Task 0** |
| 2 | **建模板表单的深度** | ✅ **只做 4 个字段**（名称/行业/版本/单位制）+ 空 `default_config`（7 段表单 = 一整个页面 + 互斥校验 UX ⇒ 独立批）⇒ **Task 1** |
| 3 | **是否把 `TODO-312` 合并进本批** | ✅ **合并**（端点已存在 ⇒ 纯前端 ⇒ 同一个治理面）⇒ **Task 4** |
| 4 | **契约变更的滚动时机** | ✅ **批末一次**（本批只有一处契约变更）⇒ **Task 7** |
| 5 | **治理页的可见范围** | ✅ 本批**只对 SYSTEM_ADMIN 开放**（照 E3 裁决）⇒ **Task 2**；若将来要放开 ⇒ **产品裁决**（改 ACL = 改契约 + 改 SPEC） |
| 6 | **`TODO-319`（默认车道的 skip fail-closed 闸）** | ✅ **并入本批** ⇒ **Task 5** |
| 7 | **`TODO-320`（`tests/` 全树仍可用 `client`）** | ✅ **并入本批** ⇒ **Task 6** |

⇒ ⇒ ⇒ **7 条全裁 ⇒ 本计划可执行**（无阻塞项）。

## 尚未解决的问题（**本批实施期仍需盯的**）

| # | 事项 | 归属 |
|---|---|---|
| 1 | **`TODO-315`**（`projects.customer_approval_attachment_required` 无消费者）—— **产品裁决**（删列 vs 接线） | 不在本批 ⇒ 仍开着 |
| 2 | **`TODO-316`**（存量 `config_assets` 垃圾行 1276 条）—— 需先出「哪些行可删」的判定报告 | 不在本批 ⇒ 仍开着 |
| 3 | **`TODO-318`**（批 E 的 2 条 LOW 残留）—— 等 `TODO-286`（RBAC 下沉 services） | 不在本批 ⇒ 仍开着 |
| 4 | **治理页的可见范围**：本批只对 SYSTEM_ADMIN 开放 ⇒ 若「运营」不是 SYSTEM_ADMIN ⇒ 他们**看不到**这个页面 | **产品裁决**（改 ACL = 改契约 + 改 SPEC）⇒ 登记 |
| 5 | **skip 基线是环境相关**（`sample/` 文件、`pg` 标记）⇒ 换机器/清 `sample/` ⇒ skip 数会变 ⇒ ⇒ ⇒ 基线**按本机口径**记 ⇒ 换机器要重取 | Task 5 Step 4 |
| 6 | **`TODO-321`** —— 治理页**没暴露** `DRAFT→作废` / `APPROVED→作废` 两个动作（后端允许）⇒ 页面纪律「每态只给一个动作」的有意取舍 | 不在本批 ⇒ 仍开着 |
| 7 | **`TODO-322`** —— `AssetListPage` 的「编辑」按钮是**死 prop**（`onEdit` 调用方没传）⇒ 点了没反应 | 不在本批 ⇒ 仍开着 |
| 8 | **`TODO-323`** —— MSW mock 的**配置资产**没有 `asset_subtype` ⇒ dev「子类」列恒显「—」⇒ 修它要**一起**对齐 mock 的 `category`（否则固化矛盾） | 不在本批 ⇒ 仍开着 |
| 9 | **`TODO-324`** —— 默认车道**失败路径**不落 skip 明细 ⇒ 失败提示指向**空文件**（一行挪位；改了要重跑 21 分钟 ⇒ 本批不动）| 不在本批 ⇒ 仍开着 |
| 10 | **`TODO-325`** —— 治理页路由**无前端角色守卫** ⇒ dev 的 mock 对非 SYSTEM_ADMIN 也返数据（沿用仓内「菜单隐藏 + 后端 ACL」既有约定）| 不在本批 ⇒ 仍开着 |
| 11 | **`TODO-326`** —— mock 与后端状态机 / 错误码**没有跨语言对表测试** ⇒ 抄错时两边都绿（本批评审已抄错四处 ⇒ 每次都靠人工评审才发现 ⇒ 不可持续）| 不在本批 ⇒ 仍开着 |
