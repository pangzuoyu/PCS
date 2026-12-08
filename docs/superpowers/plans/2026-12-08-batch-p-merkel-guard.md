# 批 P —— merkel 端点守卫用例（TODO-128 归属债）+ 「计算端点钉不钉基准」的裁决

## Context

批 O 的未决项两条：

1. ⚠️ **批 N 的 merkel 端点缺一条真守卫用例** —— `POST /api/v1/cool-tower/merkel`
   的 200 用例走**默认 `client`** ⇒ ⇒ ⇒ 守卫被 mock 成永远 True ⇒ ⇒ ⇒ **恒绿**
   ⇒ ⇒ ⇒ 该端点的**项目守卫从未被测到**。归属 = 台账 **TODO-128**。
2. **计算端点不钉死基准**（psychro 饱和水含量）⇒ 改 BEDD 气压后同一项目两次算出来的
   基准不同 ⇒ 与批 M 行级快照语义不同 ⇒ 靠响应回显 `atmosphere_source` 让用户看出。
   若要「钉死」⇒ 属**产品语义裁决** ⇒ **须先写计划 + 用户批准**。

### ⚠️ 动手前实测（台账的规模不可信 ⇒ 先量）

| 台账说的 | 实测 |
|---|---|
| 「merkel 端点守卫没被测到」| ✅ **成立** —— `test_cool_tower_merkel_api.py` 5 例**全部**用默认 `client`（无 `strict_client`）⇒ 守卫断言是 no-op |
| 「代码里守卫是有的」| ✅ **成立** —— `app/api/v1/cool_tower.py::calculate_merkel` 有 `check_project_access_or_404`（+ `require_roles`）⇒ ⇒ ⇒ **缺陷只在测试** ⇒ ⇒ ⇒ 本批**测试改动**，零生产代码 |
| 「SATURATION_W_CALC 的结果会落库」| ⚠️ **半成立** —— `PsychroResult` ORM 有 `SATURATION_W_CALC` 的**业务列**（`saturation_w_kg_kg` 等）⇒ 但**前端零调用方**：MSW **无** `POST /psychro/results` handler、`psychroApi` **不暴露** create ⇒ ⇒ ⇒ **落库路径今天没人走** ⇒ ⇒ ⇒ 「钉死基准」的**收益 = 0**（没有行可钉）|

⇒ ⇒ ⇒ **第 2 条（钉死）目前没有可落地的对象** ⇒ ⇒ ⇒ 本批**只写计划 + 登记**，
**不动**（详见「裁决」第 2 条）。

---

## 裁决

| # | 裁决 | 依据 |
|---|---|---|
| **P-1** | merkel 端点的 200 用例**全部**改用 `strict_client` + `grant_project`（种子数据用 **ORM 直造**，不经 `client`）| `strict_client` 每次请求前**还原真守卫**（`client` 的 monkeypatch 是函数级 ⇒ 混用会留**静默假绿**窗口）⇒ 守卫断言才有牙 |
| **P-2** | 补两条用例：**无权 ⇒ 404**（`code=HTTP_404` + `message="Project not found: {pid}"`）· **授权 ⇒ 200**（**正向对照**）| 只测「跨项目 ⇒ 404」⇒ **一个永远拒绝的守卫也能过** ⇒ ⇒ 必须配**正向对照** |
| **P-3** | 把 `/api/v1/cool-tower/merkel` 登记进 `tests/conftest.py::AUDITED_PROJECT_SCOPED_ENDPOINTS`（+ 下限 14→15）+ `STRICT_CLIENT_TEST_MIN` 提到**当前实际数** | 棘轮逐条盯 ⇒ 删掉这条断言 ⇒ **立刻红** |
| **P-4** | **不钉死基准**：饱和水含量**保持纯计算**（零迁移）· 台账登记「钉死 = 产品语义裁决」⇒ **待用户裁决** | 落库路径**零调用方**（实测）⇒ ⇒ ⇒ 现在改 = 给**没人走的路**加迁移 ⇒ ⇒ ⇒ 收益 0 · 成本（迁移 + ORM + 基线 + 前端类型）高 |

---

## 做法

### 后端（**只改测试**）

1. `tests/api/v1/test_cool_tower_merkel_api.py`：
   - 加 `_tok(user_id)` helper（token 带 `user_id` claim ⇒ `current_actor` 直接取它，
     **不**靠 `uuid5(sub)` 派生 ⇒ 授权行的 user_id 与 token 一致）；
   - `make_project` 继续用 **ORM 直造**（`db` fixture）——⚠️ **不经 `client`**；
   - 3 条端点用例（`uses_project_bedd` / `non_standard` / `422`）换 `strict_client`
     + `grant_project`；
   - 新增 `test_merkel_unauthorized_project_is_404`（**无权** ⇒ 404 · 逐字同形）；
   - 新增 `test_merkel_authorized_project_is_200`（**正向对照** ⇒ 200 + `atmosphere_pa`）。
   - 未登录用例（401）**保留 `client`**（鉴权在守卫**之前** ⇒ 与守卫无关）。
2. `tests/conftest.py`：`AUDITED_PROJECT_SCOPED_ENDPOINTS` +1 条 ⇒
   `AUDITED_PROJECT_SCOPED_ENDPOINTS_MIN` 14→**15** ⇒ `STRICT_CLIENT_TEST_MIN` → **新实际数**。

### 测试（**变异自证** —— 每条棘轮都要看见它红）

| # | 变异 | 应当变红 |
|---|---|---|
| A | 守卫改成「永远拒绝」 | **正向对照**（授权 ⇒ 200）⇒ 变红 |
| B | 去掉守卫调用 | **无权 ⇒ 404** ⇒ 变红 |

⇒ ⇒ ⇒ 两条**都还原** ⇒ ⇒ ⇒ 复跑全绿。

### 文档

3. `TODOS.md`：TODO-128 的实例登记**改写为「已修」**；新开一条「计算端点钉不钉基准」
   （🟡 · **待产品裁决** · 附实测「落库路径零调用方」）。
4. `CHANGELOG.md` 批 P 条目 · `.wolf/buglog.json` 一条（`fix_commit` 必填）·
   `.wolf/STATUS.md` 重写 · QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-p.md`。

---

## 执行结果（2026-12-08）

### 落地清单

| # | 项 | 结果 |
|---|---|---|
| 1 | `tests/api/v1/test_cool_tower_merkel_api.py` | ✅ 3 条端点用例换 `strict_client` + `grant_project`（种子 **ORM 直造**）· 新增 **无权 ⇒ 404** + **正向对照（有权 ⇒ 200）** · 端点 URL **字面量内联**（棘轮靠**扫测试函数体里的 URL 字面量** ⇒ 用常量会扫不到）⇒ **7 例** |
| 2 | `tests/conftest.py` | ✅ `AUDITED_PROJECT_SCOPED_ENDPOINTS` +1（`/api/v1/cool-tower/merkel`）⇒ 下限 14→**15** · `STRICT_CLIENT_TEST_MIN` 214→**219** |
| 3 | 生产代码 | ✅ **零改动**（守卫代码本来就对 ⇒ 缺陷只在测试）|
| 4 | 台账 | ✅ TODO-128 的实例登记改写为「**已修**」+ 新开 `TODO-269`（钉不钉基准 · **待裁决**）⇒ 还开 **54 → 55** · 已闭 **188** · 归档 **165** |
| 5 | 文档 | ✅ `CHANGELOG.md` 批 P 条目 · 解法 `docs/solutions/testing-issues/new-endpoint-must-be-born-with-strict-client.md` |
| 6 | QA | ✅ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-p.md` |

### 变异自证（2 处 · 实测全红）

| # | 变异 | 变红的用例 |
|---|---|---|
| A | 守卫改成「**永远拒绝**」（`has_access = False`）| `test_merkel_authorized_project_is_200`（**正向对照**）+ 3 条授权用例 ⇒ **4 红** |
| B | **删掉守卫调用**（`check_project_access_or_404` 整段移除）| `test_merkel_unauthorized_project_is_404` ⇒ **1 红** |

⚠️ **额外证据（把旧测试文件 stash 回去）**：在**变异 B**（删守卫）下，
**旧测试文件 5/5 全绿** ⇒ ⇒ ⇒ 证实原先的守卫断言**确实是 no-op**。

### 车道结果（逐条）

| 车道 | 结果 |
|---|---|
| 默认（内存 SQLite）| ✅ **6845 passed**（205 skipped · 8 deselected · 1 xfailed · 828s）⇒ 基线 6843 **+2** |
| `pcs_test` | ✅ **103 passed**（28s）⇒ 基线 **±0** |
| PG（`pcs_pgtest`）| ✅ **56 passed**（68s）⇒ 基线 **±0** |
| E2E | ✅ **40 passed**（19s）⇒ 基线 **±0** |
| 视觉 | ✅ **4 passed**（5s）⇒ 基线 **±0** |
| 前端 | 135 文件 / **1198 用例**（基线 1198 ⇒ **±0**）· typecheck clean · lint clean |

⚠️ **PG 与 E2E 顺序跑**（同一库 ⇒ DDL 等锁 ⇒ 互斥）。
⚠️ **双库 alembic**（一库一进程 + 直查库）：`pcs` ⇒ `p10_014` · `pcs_test` ⇒ `p10_014` · 两库 `check` **exit 0**。

---

## 尚未解决的问题（**执行后**）

1. ⚠️ **批 N + 批 O + 批 P 都没 push**（`origin/main` 仍 `4c97f7ed`）⇒ ⇒ ⇒ **9 个 commit 待授权**。
2. ⚠️ **TODO-128 本身仍开着** —— 本批只销掉 **merkel 一个实例** ⇒ ⇒ ⇒ 其余端点**仍未审**。
3. ⚠️ **TODO-269 待裁决**（「计算端点钉不钉基准」）⇒ ⇒ ⇒ 实测：**落库路径前端零调用方**
   ⇒ ⇒ ⇒ 现在钉 = 给**没人走的路**加迁移 ⇒ ⇒ ⇒ 收益 0 ⇒ ⇒ ⇒ **要改须先写计划 + 用户批准**。
4. ⚠️ **merkel 端点仍未接前端**（批 N 只给 API ⇒ 冷却塔结果页**不调用**它）⇒ 属独立批次。
5. 批 K 的 5 条残余 · TODO-069 冲突 · T-08/B-5 · T-02 · P10-D 压测 · TODO-259 ·
   上线前置 3 项（TODO-224/225/226）⇒ **本批不动**。

---

## 尚未解决的问题（**执行前**就要知道的）

1. ⚠️ **批 N + 批 O + 批 P 都没 push**（`origin/main` 仍 `4c97f7ed`）⇒ ⇒ ⇒ **9 个 commit 待授权**。
2. ⚠️ **本批只修 merkel 一个端点** —— 台账 TODO-128 说的是「**全测试**迁移 `strict_client`」
   ⇒ ⇒ ⇒ 本批**不闭 TODO-128**（只销掉这一个实例）⇒ ⇒ ⇒ 债**仍在**。
3. ⚠️ **「计算端点钉不钉基准」本批**只登记、不裁决** —— 若将来要钉 ⇒ 需
   **新迁移**（`psychro_results` 加 `atmosphere_pa` 列）+ ORM + 基线 + 前端类型
   ⇒ ⇒ ⇒ **须先写计划 + 用户批准**。
4. ⚠️ **`PsychroResult` 的落库路径前端零调用方** ⇒ ⇒ ⇒ 「钉死」在**用户可见层面**
   目前**无处可钉** ⇒ ⇒ ⇒ 真要钉之前**先**把落库接线做出来更划算。
5. 批 K 的 5 条残余 · TODO-069 冲突 · T-08/B-5 · T-02 · P10-D 压测 · TODO-259 ·
   上线前置 3 项（TODO-224/225/226）⇒ **本批不动**。
