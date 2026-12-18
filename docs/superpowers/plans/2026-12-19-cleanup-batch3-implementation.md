# 完全清理 · 批 3 实施计划（前端入口 + 依赖升级）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 落地 3 条还开着条目 —— `TODO-312`（设备表发布向导页）· `TODO-290`（mock 登录通道开关可覆盖）· `TODO-220`（`react-router-dom` v6 → v7 ≥ 7.18.3）。

**Architecture:** 三条线彼此独立（后端脚本 / 依赖 / 前后端功能），按 **B3-3** 顺序执行：**先 router v7 → 再发布向导**，浏览器回归只跑一遍。发布向导的权限口径**前后端共用一张角色表**：全局角色 ∈ {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN} ∪ 项目内角色 ∈ {DESIGNER, PROJECT_LEAD}（B3-1）。

**Tech Stack:** 后端 FastAPI + SQLAlchemy 2.x async + alembic + pytest（5 车道）· 前端 React 18.3 + Vite 5.4 + antd 5 + zustand 4.5 + MSW 2.15 + vitest 2.1.9 + react-router-dom 7.18.x。

**Spec:** `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 3」段 · 裁决 `docs/ce-decisions/2026-12-17-open-item-rulings.md`（A6 / A7 + P2）· 人裁 `B3-1` / `B3-2` / `B3-3`（2026-12-19）· UI 规范 `docs/PCS-UI-SPEC.md`（V2.28）· 契约 `pcs-backend/docs/openapi-baseline.json` + `pcs-frontend/src/types/api.d.ts` · 台账 `TODOS.md`。

---

## Global Constraints

- ⚠️ **不改 `spec/` 原件** —— UI 规范的修订另出 `docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md`。
- ⚠️ **契约变更必须走全链** —— 加 `responses={403: …}` 分支 ⇒ 滚 `pcs-backend/docs/openapi-baseline.json` + 重生成 `pcs-frontend/openapi.snapshot.json` 与 `src/types/api.d.ts` ⇒ 再跑前端三闸。
- ⚠️ **新路由必须补手册锚点** —— `<a id="route-/equipment-list/publish"></a>` 落在 `docs/manual/user-guide.md`，否则 `scripts/check_route_doc_coverage.py` 红。
- ⚠️ **五条车道严格串行** —— PG 车道与 E2E 车道**绝不并发**（同一 `pcs_pgtest`）。
- ⚠️ **skip 预算 394 只许减不许涨**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）—— 涨了必须逐条定位 + 在文件内写明来源。
- ⚠️ **两库 `alembic check` 各跑一次、独立进程**（alembic `settings` 是 pydantic 缓存 ⇒ 换库要换进程）；退出码是 **255** 不是 1；「无输出」≠「一致」⇒ **直查库**；**绝不用** `Config.set_main_option('sqlalchemy.url', …)`；`.env` 口令**不上命令行**。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）。
- ⚠️ **入口不可见 ⇒ 一个请求都不许发**（判据 = 请求数 0）。
- ⚠️ **不 push**；**不** `git checkout <commit> --detach`；**判退出码不接管道**；**跑测途中改源 ⇒ 证据作废**；**不许偷偷放宽闸**。
- ⚠️ **前端单测与 `npm audit` 判据**：批 3 只清 **react-router 簇**（4 条 advisory）；其余 19 条（vite 8 / vitest 5 / eslint 10 / ws / cross-spawn / tinypool）**不在本批** ⇒ 登记 MEDIUM 到 `TODOS.md`。

---

## Review Focus

1. **router v7 的 `useNavigate` 与 future-flag 默认值** —— v7 把 v6 的 future flag 全部翻成默认（`v7_startTransition` 等）⇒ **登录后跳转**与**断线兜底**的时序会变 ⇒ 浏览器回归必须实点这两处，不能只看「页面能打开」。
2. **ReDoS advisory 的可达性** —— `GHSA-x8j4-g9rr-8j87` 命中 `matchPath` / `matchRoutes` ⇒ 路径来自地址栏（用户可控）⇒ 必须清掉，不能当「不可达」放过。
3. **B3-1 会把现有 403 用例翻面** —— `tests/conftest.py:773 grant_project` 的默认 `role_in_project="DESIGNER"` ⇒ 现有 `test_角色不足_403`（用 `role="VIEWER"` + 默认授权行）在新闸下**变成有权** ⇒ 必须改写而不是删掉。
4. **`/meta/permissions` 是 AST 扫描** —— `app/services/meta_service.py:9198 _scan_permissions` 扫的是**字面量** `require_roles(user, "X", "Y", …)` 调用 ⇒ 全局分支必须保持**字面量**写法（包在 try/except 里）⇒ 否则权限矩阵**少行**。
5. **409 的 `detail` 就是窗口快照** —— 9 个 `EQUIP_LIST_PUBLISH_*` 码的 `detail` = `window.as_dict()` ⇒ 页面必须渲染「**哪几台**在窗口里」（4 类计数 + ≤20 个 id 样本），不是只显示一个错误码。

---

## 落地图

| 条目 | Task |
|---|---|
| `TODO-220`（router v7） | Task 2 |
| `TODO-290`（mock 开关） | Task 1 |
| `TODO-312`（发布向导） | Task 3（后端闸 + 前端 API + mock）· Task 4（页面） |
| —— 前置快照 | Task 0 |
| —— 批末闸门 + 台账 + 报告 | Task 5 |

---

### Task 0: 前置快照 + 基线

**Files:**
- 不改源文件（只读）

**Interfaces:**
- Consumes: —
- Produces: 基线三数（typecheck / lint / vitest）与 `npm audit` 基数，供后续判据比对

- [x] **Step 1: 前端三闸基线**

Run（`pcs-frontend/`）：
```bash
npm run typecheck
npm run lint
npm run test
```
Expected: typecheck 0 · lint 0 · vitest **≥ 163 文件 / 1387 用例**（上批 baseline）。逐条记下实际数字。

- [x] **Step 2: `npm audit` 基数**

Run: `npm audit --json` ⇒ 解析 advisories 数组。
Expected: 总数 **23**（moderate 16 / high 2 / critical 5），其中 **react-router 簇 4 条**（含 high `GHSA-x8j4-g9rr-8j87`）⇒ 这是本批目标；其余 19 条登记 MEDIUM 到 `TODOS.md`。
⚠️ `fixAvailable` 有时是 bool ⇒ 解析时先 `isinstance(fa, dict)`。

- [x] **Step 3: 后端工作树干净 + 分支**

Run: `git status --short` ⇒ 期望为空。**不开新分支**（沿用 `main` 本地开发，不 push）。

---

### Task 1: `TODO-290` —— mock 登录通道开关可覆盖

**Files:**
- Modify: `pcs-backend/scripts/serve_e2e_backend.sh:71`
- Test: `pcs-backend/tests/scripts/test_serve_e2e_backend_mock_login_switch.py`（新建）
- Modify: `pcs-backend/README.md`（或 E2E RUNBOOK）—— 一行说明

**Interfaces:**
- Consumes: 现有 `tests/scripts/test_serve_e2e_backend_lock.py` 的 `lane_script_body` 读取器
- Produces: `PCS_ENABLE_MOCK_LOGIN` 环境变量可覆盖（默认 `true`）

- [x] **Step 1: 写失败测试**

新建 `pcs-backend/tests/scripts/test_serve_e2e_backend_mock_login_switch.py`，用 `lane_script_body` 读脚本正文，断言：
1. 正文**不含**字面量 `export PCS_ENABLE_MOCK_LOGIN=true`（不带 `${` 包裹的那种）
2. 正文**含** `export PCS_ENABLE_MOCK_LOGIN="${PCS_ENABLE_MOCK_LOGIN:-true}"`
3. 注释行里说明「默认开 · 可用环境变量关」

Run: `uv run pytest tests/scripts/test_serve_e2e_backend_mock_login_switch.py -v`
Expected: FAIL（当前是硬编码 `=true`）

- [x] **Step 2: 改脚本**

`pcs-backend/scripts/serve_e2e_backend.sh:71`：
```bash
export PCS_ENABLE_MOCK_LOGIN="${PCS_ENABLE_MOCK_LOGIN:-true}"
```
Run: `uv run pytest tests/scripts/test_serve_e2e_backend_mock_login_switch.py -v`
Expected: PASS

- [x] **Step 3: README / RUNBOOK 一行**

在 E2E 运行说明处写：`PCS_ENABLE_MOCK_LOGIN=false bash scripts/serve_e2e_backend.sh` ⇒ 关闭 mock 登录通道。

- [x] **Step 4: ⚠️ 口径订正登记**

计划里写的「开关关 ⇒ mock 端点 404」**与代码不符** —— 实际是 **403 `MOCK_DISABLED`**（`app/api/v1/mock_auth.py` 的双闸：非生产 **且** 显式 `PCS_ENABLE_MOCK_LOGIN=true`），且**已有**用例覆盖（`tests/test_mock_auth.py::test_mock_login_double_gate`）⇒ **不新增后端用例**，把订正写进 `TODOS.md` 的 `TODO-290` 落地记录。
⚠️ LDAP 登录**表单不在本批**（`TODO-290` 只做通道开关）⇒ 登记为该条目的残余。

- [x] **Step 5: Commit**

```bash
git add pcs-backend/scripts/serve_e2e_backend.sh pcs-backend/tests/scripts/test_serve_e2e_backend_mock_login_switch.py
git commit -m "feat(batch3): mock 登录通道开关可由环境变量覆盖（TODO-290）"
```

---

### Task 2: `TODO-220` —— `react-router-dom` v6 → v7

**Files:**
- Modify: `pcs-frontend/package.json`（`react-router-dom`: `^6.26.0` → `^7.18.3`）
- Modify: `pcs-frontend/package-lock.json`
- 可能 Modify: 26 个用到 router 的前端文件（仅在 typecheck 报错处）

**Interfaces:**
- Consumes: Task 0 的基线三数
- Produces: `react-router-dom` 7.18.x（解析到 7.18.8）

- [x] **Step 1: 升级依赖**

Run（`pcs-frontend/`）: `npm install react-router-dom@^7.18.3`
Expected: 安装 7.18.8；`package.json` 写 `^7.18.3`

- [x] **Step 2: typecheck 记破损点**

Run: `npm run typecheck`
Expected: 可能报错（v7 类型收紧）。逐条修：**只修真实破损**，不趁机重构。
⚠️ v7 默认把 v6 的 future flag 全开（`v7_startTransition` / `v7_relativeSplatPath` / `v7_fetcherPersist` / `v7_normalizeFormMethod` / `v7_partialHydration` / `v7_skipActionErrorRevalidation`）。
⚠️ `App.tsx` **无 splat 路由** ⇒ `v7_relativeSplatPath` 无影响。

- [x] **Step 3: lint + vitest**

Run: `npm run lint` ⇒ 0；`npm run test` ⇒ **≥ 163 文件 / 1387 用例**（不许低于基线；若因 router v7 行为变化导致既有断言失效 ⇒ **改断言到新语义并在 commit message 写明**，不许删用例）。

- [x] **Step 4: `npm audit` 复核**

Run: `npm audit --json`
Expected: react-router 簇 4 条**消失**；总 advisory 数下降 4（其余 19 条仍在 ⇒ 与 Task 0 登记一致）。
⚠️ **绝不** `npm audit fix --force`（会连带升级 vite/vitest/eslint 大版本 ⇒ 超出本批）。

- [x] **Step 5: 浏览器回归五处（router v7 专项）**

起 vite（`npm run dev`，端口 5173）⇒ 用 `~/.claude/skills/gstack/browse/dist/browse`（Linux 下 `CI=1`）实点：
1. `RequireAuth` —— 未登录访问受保护页 ⇒ 跳登录页
2. 路由守卫 —— 越权（alice 非 admin）访问 admin 路由 ⇒ 403 文案
3. 断线兜底 —— mock 后端不可达时的错误兜底页
4. 404 路由 —— 未知路径 ⇒ 404 页
5. 登录后跳转 —— mock 登录成功 ⇒ 落到仪表盘（`/`，**不是** `/dashboard`）
⚠️ 浏览器回归**留到批末一次跑**（B3-3）⇒ 本步只做「dev server 起得来 + 首页可渲染」的冒烟。

- [x] **Step 6: Commit**

```bash
git add pcs-frontend/package.json pcs-frontend/package-lock.json
git commit -m "feat(batch3): react-router-dom 升 v7.18.8（TODO-220）"
```

---

### Task 3: `TODO-312`（前半）—— 后端闸 + 前端 API 封装 + mock

**Files:**
- Modify: `pcs-backend/app/api/v1/equip_list.py`（`publish_equipment_list`）
- Test: `pcs-backend/tests/api/v1/test_equip_list_publish.py`（改写 + 新增）
- Modify: `pcs-frontend/src/api/equipList.ts`（补 `publish()` + 4 个类型）
- Modify: `pcs-frontend/src/types/api.d.ts`（若契约重生成后类型不一致则同步）
- Modify: `pcs-frontend/src/mocks/domains/contract.ts`（新增 `POST /api/v1/equipment-list/publish`）
- Test: `pcs-frontend/tests/api/equipList.publish.test.ts`（新建）

**Interfaces:**
- Consumes: `require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")`（`app/api/v1/config.py:111`，失败抛 `PcsError(code="ROLE_FORBIDDEN", status=403)`）· `require_project_role(db, *, user_id, project_id, allowed_roles, actor_roles)`（`app/api/v1/_guard.py:222`，失败抛 `PROJECT_ROLE_FORBIDDEN` 403；**无授权行时静默通过**）
- Produces: `equipListApi.publish(body: EquipmentListPublishRequest): Promise<EquipmentListPublishResponse>`

- [x] **Step 1: 改写现有 403 用例（B3-1 的直接后果）**

`pcs-backend/tests/api/v1/test_equip_list_publish.py::test_角色不足_403`：
当前用 `_tok(me, role="VIEWER")` + `grant_project(me, pid)`（默认 `role_in_project="DESIGNER"`）⇒ 在新闸下**变成有权** ⇒ 改写为
```python
grant_project(me, pid, role_in_project="REVIEWER")
```
Run: `uv run pytest tests/api/v1/test_equip_list_publish.py -v`
Expected: FAIL（当前后端只看全局角色 ⇒ REVIEWER 的项目角色也 403 ⇒ **可能仍 PASS**）⇒ ⇒ ⇒ **先跑，再按实际结果决定**：若 PASS ⇒ 说明 Step 3 未做前测试没抓住语义 ⇒ 需在 Step 3 落地后复跑确认它仍 PASS 且**新增的**正向用例从 FAIL 转 PASS。

- [x] **Step 2: 新增正向 / 反向用例**

同文件新增：
- `test_项目内PROJECT_LEAD可发布_200`：全局 `VIEWER` + 项目 `role_in_project="PROJECT_LEAD"` ⇒ 200
- `test_项目内DESIGNER可发布_200`：全局 `VIEWER` + 项目 `role_in_project="DESIGNER"` ⇒ 200
- `test_无授权行仍404`：全局 `VIEWER` + **不写** `user_projects` 行 ⇒ **404**（不是 403）⇒ 枚举面不变
- `test_项目内REVIEWER仍403`：全局 `VIEWER` + 项目 `REVIEWER` ⇒ 403
⇒ 200 路径需要 `_bind_matrix(db_session, pid)` 绑定矩阵 + `_mk_project(...)` 造数据（helper 已存在）。

- [x] **Step 3: 改后端闸**

`pcs-backend/app/api/v1/equip_list.py::publish_equipment_list`：
```python
try:
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
except PcsError as exc:
    if getattr(exc, "code", None) != "ROLE_FORBIDDEN":
        raise
    await require_project_role(
        db,
        user_id=user.user_id,
        project_id=body.project_id,
        allowed_roles=("DESIGNER", "PROJECT_LEAD"),
        actor_roles=list(user.roles),
    )
```
⚠️ **顺序不变**：全局闸在前、`check_project_access_or_404` 在后 ⇒ 既有 403/404 语义与枚举面不变。
⚠️ **字面量必须保留**：`require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")` 必须是**字面量调用** ⇒ `/meta/permissions`（`meta_service.py:9198 _scan_permissions` · AST 扫描）才不丢行。
⚠️ `require_project_role` 在**无授权行时静默通过** ⇒ 无权用户靠后续 `check_project_access_or_404` 落 404。

- [x] **Step 4: 后端测试全绿 + 权限矩阵不变**

Run: `uv run pytest tests/api/v1/test_equip_list_publish.py -v` ⇒ 全 PASS
Run: `uv run pytest tests/api/v1/test_meta_permissions.py -v`（若存在）⇒ 权限矩阵行数不变。

- [x] **Step 5: 前端 API 封装 + 类型**

`pcs-frontend/src/api/equipList.ts` 追加：
```ts
export interface EquipmentListPublishRequest {
  project_id: string;
  accept_window?: PublishWindowAcceptanceRequest | null;
}
export interface PublishWindowAcceptanceRequest {
  window_seconds: number;
  reason: string;
}
export interface PublishWindowSnapshot { /* 7 个必填计数 + 4 组 id 样本数组 + window_age_seconds? + oldest_change_at? */ }
export interface EquipmentListPublishResponse {
  deliverable_id: string;
  deliverable_version_id: string;
  doc_no: string;
  rev: string;
  sign_state: string;
  window: PublishWindowSnapshot;
  accepted_window?: PublishWindowAcceptanceRequest | null;
}
export const equipListApi = {
  // ...list / get 不动
  publish(body: EquipmentListPublishRequest) { return http.post<EquipmentListPublishResponse>('/api/v1/equipment-list/publish', body); },
};
```
⚠️ 类型与 `pcs-frontend/src/types/api.d.ts` 里已有的 `EquipmentListPublishRequest` / `EquipmentListPublishResponse` / `PublishWindowSnapshot` / `PublishWindowAcceptanceRequest` **同名** ⇒ 两处不能各写一份 ⇒ **以 `src/types/api.d.ts` 为准**，`src/api/equipList.ts` **从那里 import**（不许复制第二份定义）。

- [x] **Step 6: 契约变更（403 分支）⇒ 滚基线 + 重生成**

给 `@router.post("/publish", ...)` 补 `responses={403: …}`（描述 `ROLE_FORBIDDEN` / `PROJECT_ROLE_FORBIDDEN`）⇒ 契约变了 ⇒
1. 滚 `pcs-backend/docs/openapi-baseline.json`
2. 重生成 `pcs-frontend/openapi.snapshot.json` 与 `src/types/api.d.ts`
3. 跑 `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py` ⇒ exit 0（裸字段 ≤ 基线）

- [x] **Step 7: MSW mock**

`pcs-frontend/src/mocks/domains/contract.ts`：在 `GET /equipment-list` handler **之后**加 `POST /api/v1/equipment-list/publish`
⇒ ① 200 分支：返回完整 `EquipmentListPublishResponse`（所有必填字段齐）
⇒ ② 409 分支：返回带 `detail` = `window.as_dict()` 形状的 `EQUIP_LIST_PUBLISH_WINDOW_OPEN`（触发 409 渲染路径）
⚠️ **组内相对顺序是语义**（health → status → equipment-list → user-projects/me → projects/:id → …）⇒ 新 handler 必须紧跟 GET 之后。

- [x] **Step 8: 前端单测**

新建 `pcs-frontend/tests/api/equipList.publish.test.ts`：断言 `publish()` 打到 `/api/v1/equipment-list/publish` + body 原样 + 成功解析响应。

- [x] **Step 9: Commit**

```bash
git add pcs-backend/app/api/v1/equip_list.py pcs-backend/tests/api/v1/test_equip_list_publish.py \
        pcs-frontend/src/api/equipList.ts pcs-frontend/src/mocks/domains/contract.ts \
        pcs-frontend/tests/api/equipList.publish.test.ts pcs-frontend/openapi.snapshot.json \
        pcs-frontend/src/types/api.d.ts pcs-backend/docs/openapi-baseline.json
git commit -m "feat(batch3): 发布端点认项目角色（B3-1）+ 前端 publish 封装"
```

---

### Task 4: `TODO-312`（后半）—— 发布向导页

**Files:**
- Create: `pcs-frontend/src/pages/equip/EquipListPublishPage.tsx`
- Modify: `pcs-frontend/src/App.tsx`（新增路由 `equipment-list/publish`）
- Modify: `pcs-frontend/src/pages/equip/EquipmentListPage.tsx`（加发布入口按钮，按角色显隐）
- Modify: `pcs-frontend/src/layouts/MainLayout.tsx`（菜单入口，按角色显隐）
- Modify: `docs/manual/user-guide.md`（锚点 + 章节）
- Create: `docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md`
- Test: `pcs-frontend/tests/pages/equipListPublish.test.tsx`（新建）

**Interfaces:**
- Consumes: Task 3 的 `equipListApi.publish()` + 4 个类型 · `useProjectScope()`（`src/store/projectScope.ts` ⇒ `{projectId, projects, …}`，项目角色 = `projects.find(p => p.projectId === projectId)?.roleInProject`）
- Produces: 路由 `/equipment-list/publish`（页面组件 `EquipListPublishPage`）

- [x] **Step 1: 定义角色表（前后端共用口径，写成常量）**

> ⚠️ **实施时改形**（原计划：两个 `as const` 数组 ⇒ **改**成 **JSON + TS 包装 + 跨仓守卫**）
> ⇒ 理由：角色表要**逐字镜像**后端那组字面量 ⇒ ⇒ ⇒ 两份清单分居两个仓
> ⇒ ⇒ ⇒ 漂移**没有任何编译器能抓** ⇒ ⇒ ⇒ 而漂移的后果 = 有权的人吃 403 / 无权的人看得到入口
> ⇒ ⇒ ⇒ 照本仓既有形状（`test_equipment_status_vocabulary.py` / `test_admin_role_vocabulary.py`）
> ⇒ ⇒ ⇒ 落成 `src/constants/equipPublishRoles.json` + `src/constants/equipPublish.ts`
> ⇒ ⇒ ⇒ + 守卫 `pcs-backend/tests/architecture/test_equip_publish_roles.py`（**AST** 取后端那组 ⇒ 逐条比对）
> ⇒ ⇒ ⇒ ⚠️ **必须用 AST**（不能 import 后端常量）—— 全局分支必须保持**字面量调用**
> ⇒ ⇒ ⇒ （`/meta/permissions` 的 `_scan_permissions` 靠 AST 扫 `require_roles(...)` 出矩阵行）。

```ts
// src/constants/equipPublish.ts
import EQUIP_PUBLISH_ROLES from './equipPublishRoles.json';

export const GLOBAL_PUBLISH_ROLES: readonly string[] = EQUIP_PUBLISH_ROLES.global;
export const PROJECT_PUBLISH_ROLES: readonly string[] = EQUIP_PUBLISH_ROLES.project;

export function canPublish(globalRole: string | null | undefined,
                           projectRole: string | null | undefined): boolean;
```
⚠️ 后端口径 = 全局 `{DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN}` ∪ 项目 `{DESIGNER, PROJECT_LEAD}` ⇒ 前端必须**逐字镜像**。
⚠️ **`RequireRole` 用不了**（它只认全局角色 ⇒ 纯项目内 `PROJECT_LEAD` 会被误判成无权）⇒ ⇒ ⇒ 页面**自己判**。

- [x] **Step 2: 写页面骨架**

`pcs-frontend/src/pages/equip/EquipListPublishPage.tsx`：
- 标题「设备表发布」
- **预览**：客户端聚合当前项目设备表（沿用 `EquipmentListPage.tsx` 的 `syncTag` 口径：`source_sign_status ∈ {STALE, CHANGE_PENDING, CHANGED}` ∧ `sign_status === 'CHECKED'` ⇒ 同步中；`actual_data_status === 'NEED_RECALC'` ⇒ 待重算）⇒ **不新增后端端点**

> ⚠️ **实施时改形（表单）**：原计划 = 窗口秒数 + 理由**恒填**、`accept_window` **恒发**
> ⇒ ⇒ ⇒ **改**成 **声明可选**（`Switch` · 默认**关** ⇒ 请求体**不带** `accept_window`）
> ⇒ ⇒ ⇒ 理由：ADR-0025 的原文是「**必须等待 CIA 扫描完成 或 显式声明接受窗口期**」
> ⇒ ⇒ ⇒ ⇒ 「**或**」⇒ ⇒ ⇒ 数据干净时**恒填**声明 = 逼用户填一句**无意义的声明**
> ⇒ ⇒ ⇒ ⇒ 且那样 MSW mock 的 **409 分支永远走不到** ⇒ ⇒ ⇒ ⇒ 页面就没有「看得见哪几台没跟上」的价值。
> ⇒ ⇒ ⇒ 改后：**默认路 = 等扫描完成**（不声明 ⇒ 干净就放行 / 不干净就 409 + 窗口快照）
> ⇒ ⇒ ⇒ ⇒ **声明路 = 勾选后**窗口秒数（1~300）+ 理由**必填** ⇒ ⇒ ⇒ 勾选/取消时清掉旧值。

- **窗口秒数**：`InputNumber`，`min=1` `max=300`（后端 `MAX_WINDOW_SECONDS = 300`）· `precision=0`
- **理由**：`TextArea`，**必填**（`required` + `whitespace`）· `maxLength=500`
- **提交**：`equipListApi.publish({ project_id })` 或
  `equipListApi.publish({ project_id, accept_window: { window_seconds, reason } })`
  ⚠️ 字段名**逐字 snake_case**（写成 camelCase ⇒ FastAPI **静默忽略** ⇒ 后端拿不到声明 ⇒ 409）
- **成功**：显示 `doc_no` / `rev` / `sign_state`（=「已发起签署」⇒ **交付物尚未生成**）

- [x] **Step 3: 写 409 渲染**

后端 9 个 `EQUIP_LIST_PUBLISH_*` 码都带 `detail` = `window.as_dict()` ⇒ 页面必须渲染 4 类计数 + ≤20 个 id 样本：
同步中（`syncing_count` / `syncing_equipment_ids`）· 待重算（`need_recalc_count` / `need_recalc_equipment_ids`）· 未 CHECKED（`not_checked_count` / `not_checked_equipment_ids`）· 来源未知（`unknown_source_count` / `unknown_source_equipment_ids`）。
⚠️ 错误文案用后端 `message` **逐字**（`src/api/errors.ts` 的 `errorText(err, fallback)` ⇒ `${code}：${message}`）。
⚠️ **「来源未知」预览栏客户端算不出来**（前端没有后端那 8 个来源模块的真值 · 前端清单只有 6 项）
⇒ ⇒ ⇒ 预览那一栏显示「**—（服务端判定）**」⇒ ⇒ ⇒ **不编数字**（假 0 比不显示更坏）。
⚠️ 预览一次最多 **500** 行（`GET /equipment-list` 的 `limit` 上限）⇒ ⇒ ⇒ 计数是**下界** ⇒ 页面提示「只覆盖前 N / 共 M 行」。

- [x] **Step 4: 接路由**

`pcs-frontend/src/App.tsx`：新增 `{ path: 'equipment-list/publish', element: <EquipListPublishRoute /> }`（放在 `equipment-list` 之后）⇒ 同时补 `routeWrappers` 里的对应项（按现有 wrapper 模式）。
⚠️ `scripts/check_route_doc_coverage.py` 会扫 `App.tsx` 的 `path:` ⇒ 手册锚点必须补。
⇒ **落地**：wrapper `EquipListPublishRoute` 在 `routeWrappers.tsx` ⇒ **不套 `RequireRole`**（它只认全局角色）⇒ 权限**在页内自己判**。
⇒ `python3 scripts/check_route_doc_coverage.py` ⇒ 57 条路由全有落点 · exit 0。

- [x] **Step 5: 入口 + 角色显隐**

`EquipmentListPage.tsx` 与 `MainLayout.tsx` 各加一个「发布」入口 ⇒ **按 `canPublish` 显隐**（无权 ⇒ **不渲染** ⇒ 一个请求都不发 ⇒ 判据 = 请求数 0）。
⚠️ **`EquipmentListPage` 本身不在 Router 里**（既有测试裸渲染它）⇒ ⇒ ⇒ `useNavigate` 必须**隔离在子组件**（`PublishEntry`）⇒ ⇒ ⇒ 否则既有测试会炸。

- [x] **Step 6: 手册 + SPEC 修订 NOTE**

`docs/manual/user-guide.md`：加 `<a id="route-/equipment-list/publish"></a>` + 一节（前置条件 · 预览 4 类 · 窗口秒数上限 300 · 理由必填 · 成功含义 = 已发起签署 · 409 的 4 类含义）。
`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md`：登记 UI-SPEC V2.28 无此页 ⇒ 本页为新增，字段/枚举以 OpenAPI + meta API 为准。
⇒ **落地**：手册加 §3.10.3（§3.10 表里加一行锚点）；NOTE 另登记 **3 件事**：
① UI-SPEC 缺这一页（两处待补 + 改法）；② 预览的「来源未知」**客户端算不出来**（前端 6 项 vs 后端 8 模块 · `/meta/enums` 不暴露 · 契约是自由 `str`）⇒ **真相 = 服务端 409 的 detail**；③ 角色词表**跨仓镜像**（JSON + AST 守卫）。

- [x] **Step 7: 页面单测**

新建 `pcs-frontend/tests/pages/equipListPublish.test.tsx`：
1. 有权角色（全局 `DESIGNER`）⇒ 入口可见
2. 无权角色（全局 `VIEWER` + 项目 `REVIEWER`）⇒ **入口不可见 且 请求数 = 0**
3. 有权角色可见 ⇒ 提交 body 形状正确（`project_id` + `accept_window.window_seconds` + `accept_window.reason`）
4. 409 ⇒ 渲染 4 类计数（`syncing_count` 等）与 id 样本

⇒ **落地 9 例**（比计划多 5 例）：① 全局 `VIEWER` + 项目 `PROJECT_LEAD` ⇒ **可见**（B3-1 的关键一格）
② 无权 ⇒ `forbidden` + 请求数 **0** ③ 设备台账页入口 有/无 ④ 预览 4 类口径（含「未签审**不**排除待重算」）
⑤ 勾选声明 ⇒ body 逐字 ⑥ **不声明 ⇒ body 里没有 `accept_window`**（ADR-0025 的「或」）
⑦ 成功 ⇒ `doc_no` + `PENDING` ⑧ 409 ⇒ 4 类计数 + id 样本 + 后端 message 原文 ⑨ 无权时**不渲染提交按钮**。
⇒ 另有 `tests/layouts/MainLayout.test.tsx` +2 例（菜单项按角色显隐）· 后端守卫 `tests/architecture/test_equip_publish_roles.py` 4 例。

- [x] **Step 8: 前端三闸**

Run: `npm run typecheck` ⇒ 0 · `npm run lint` ⇒ 0 · `npm run test` ⇒ ≥ baseline。

- [x] **Step 9: Commit**

```bash
git add pcs-frontend/src/pages/equip/EquipListPublishPage.tsx pcs-frontend/src/App.tsx \
        pcs-frontend/src/pages/equip/EquipmentListPage.tsx pcs-frontend/src/layouts/MainLayout.tsx \
        pcs-frontend/src/constants/equipPublish.ts pcs-frontend/src/constants/equipPublishRoles.json \
        pcs-frontend/src/pages/routeWrappers.tsx \
        pcs-backend/tests/architecture/test_equip_publish_roles.py \
        docs/manual/user-guide.md docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md \
        pcs-frontend/tests/pages/equipListPublish.test.tsx pcs-frontend/tests/layouts/MainLayout.test.tsx
git commit -m "feat(batch3): 设备表发布向导页（TODO-312 · B3-2 审计留痕）"
```

---

### Task 5: 批末闸门 + 台账 + 报告

**Files:**
- Modify: `TODOS.md`（闭 `TODO-312` / `290` / `220`；正文搬 `docs/archives/TODOS-closed.md`；登记 19 条 advisory 债）
- Create: `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch3.md`

**Interfaces:**
- Consumes: Task 0~4 的全部产出
- Produces: 批末证据链（车道 / 闸门 / 浏览器 / 台账）

- [x] **Step 1: 五条车道（逐条列名 + 跑没跑 + passed + skip）**

严格串行（PG 与 E2E 绝不并发）：
```bash
cd pcs-backend && bash scripts/pytest_default.sh
cd pcs-backend && bash scripts/pytest_pg.sh
cd pcs-backend && bash scripts/pytest_e2e.sh
cd pcs-backend && bash scripts/pytest_pcs_test.sh
cd pcs-backend && uv run pytest -m visual
```
⚠️ 默认车道结论**必须写 skip 数**并与上批（394）对比 ⇒ skip 变多必须解释。
⚠️ 跑长车道用 `setsid nohup … & disown` + `Monitor`（harness 后台 Bash 会被回收）。

- [x] **Step 2: 11 条仓内闸门（逐条 exit 0）**

`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` · `check_sast.py` · `scan_image_vulns.py`（两镜像；`pcs-backend:worker` 加 `--system-only`）· `check_base_image_pin.py` · `check_alert_rules.sh` · `check_openapi_payload_coverage.py` · `check_migration_idempotency.py`（路径带 `pcs-backend/` 前缀）。

- [x] **Step 3: 两库 `alembic check`（独立进程 + 直查库）**

先 `uv run alembic current` 对比 `uv run alembic heads` ⇒ 再各库跑一次 `uv run alembic check` ⇒ **exit 255 = 真漂移**（不是 1）⇒ 换库**必须换进程** ⇒ 直查 `alembic_version` 确认 revision 真的变了。

- [x] **Step 4: 前端三闸 + `npm audit` 复核**

typecheck 0 · lint 0 · vitest ≥ baseline · `npm audit` 里 react-router 簇消失。

- [x] **Step 5: 浏览器回归（含 router v7 五处 + 发布向导）**

`CI=1 ~/.claude/skills/gstack/browse/dist/browse` ⇒ 15+ 路由全绿 · 控制台无 antd/React/TS error · 核心 mock 端点无 404 · 发布向导 409 路径可见 · 无权角色看不到入口。

- [x] **Step 6: 台账留痕**

闭 `TODO-312` / `TODO-290` / `TODO-220` ⇒ 正文搬 `docs/archives/TODOS-closed.md` ⇒ 台账里写明「口径订正：mock 关 ⇒ 403 `MOCK_DISABLED`（非 404）」+「LDAP 表单未做（`TODO-290` 残余）」+「19 条 advisory 债（vite/vitest/eslint 大版本升级）⇒ 新条目」。
Run: `python scripts/check_todo_ledger.py` ⇒ exit 0。

- [x] **Step 7: QA 报告**

`.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch3.md` ⇒ 含车道逐条数字 / 闸门逐条 exit code / 浏览器结果 / 遗留风险。

- [x] **Step 8: Commit（不 push）**

```bash
git add -A && git commit -m "chore(batch3): 批末闸门结论 + 台账闭 3 条（TODO-312/290/220）"
```
⚠️ **不 push**。

---

## 尚未解决的问题

1. **发布向导页未进 `docs/PCS-UI-SPEC.md`（V2.28 冻结）** —— 本批只出 NOTE 修订 ⇒ 是否回灌 SPEC 待人裁。
2. **`TODO-290` 的 LDAP 登录表单** —— 本批只做通道开关 ⇒ 表单仍是缺口。
3. **19 条非 react-router advisory** —— vite 8 / vitest 5 / eslint 10 的大版本升级 ⇒ 独立批（会连带改测试基建）。
4. **`deliverables.matrix_id` 语义降级为「默认矩阵」但仍 NOT NULL**（批 2 遗留）—— 是否 nullable / 删除待人裁。
5. **批 2 遗留风险**：`TODO-306` / `TODO-301`③（血缘覆盖 3/8）· `TODO-341`（枚举 13→15 与 ADR 不符）· `TODO-338` / `346` / `348` / `347`。
