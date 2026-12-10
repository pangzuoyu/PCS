# 批 S2k（前端）—— MerkelPage「存为结果」

> 状态：**待批准**（2026-12-10）。前置：批 S2j 已闭（后端 409/422 口径 + 4 个入参已进
> `src/types/cool_tower.ts`）。

## 用户裁决（2026-12-10 · AskUserQuestion）

| # | 议题 | 裁决 |
|---|---|---|
| D1 | `workspace_id` 来源 | **A · 自动取当前项目绑定的工作区**（`GET /workspaces` → `project_id === 当前项目`，FORMAL 优先）|
| D2 | `tag_number` | **A · 用户手填**（预填建议值，可改）|
| D3 | 落点 | **A · MerkelPage 内按钮 + 弹窗**（同路由 ⇒ **不加新路由 ⇒ 不动手册锚点**）|
| D4 | 字段集 | **B · 顺带选塔型**（`tower_type` 一并落库）|
| **D5** | **`tag_number` 唯一性**（用户 2026-12-10 追加：「要放到这批」）| **服务层前置查重 ⇒ 409 `COOL_TOWER_RESULT_TAG_DUPLICATE`**（详见下）|

### D5 的实测事实（⚠️ 更正原计划的错误说法）

原计划写「后端无唯一约束 ⇒ 重复位号会成功」⇒ **实测不成立**：

| 事实 | 实测 |
|---|---|
| DB 约束 `uq_cooling_tower_results_tag_per_project` | **已存在**（`pcs` / `pcs_test` 两库都有）⇒ **不需要新迁移** |
| 该约束的出处 | 迁移 `alembic/versions/p6_2_001_flare_cool_tower_psychro_results.py`（`uq_{table}_tag_per_project`）⇒ **新库从零建也有** |
| ORM 声明 | `app/models/calc.py:1072` `UniqueConstraint("project_id","tag_number")` ⇒ ORM ↔ DB 一致 |
| **真正的缺口** | `save_cool_tower_result` **没有前置查重** ⇒ 重复位号 ⇒ `session.flush()` 抛 `IntegrityError` ⇒ **未捕获 ⇒ 500**（不是可读的 409）|

⇒ ⇒ ⇒ **要补的是「服务层查重 + 错误映射」**，不是加约束。

**设计**（照 `COST_EST_DUPLICATE` / `REPORT_DEFINITION_DUPLICATE` 的先例 —— 重复 = 冲突 = **409**）：

1. `app/services/cool_tower/cool_tower_persist_service.py`
   - 新增 `_ensure_tag_unique(session, project_id, tag_number)` ⇒ SELECT 命中 ⇒ 抛
     `CoolTowerTagDuplicateError`（**新异常类** · 与 `CoolTowerMerkelMismatchError` 同形）。
   - `save_cool_tower_result` 在**建行之前**调用 ⇒ ⇒ ⇒ 重复 ⇒ **一行都不落**。
   - `flush()` 外加 `IntegrityError` **兜底**（并发窗口：两个请求同时用同一位号 ⇒
     前置查重都还没看到对方 ⇒ DB 约束兜住 ⇒ 兜底把它翻译成**同一个 409** ⇒ 不吐 500）。
2. `app/api/v1/cool_tower.py` ⇒ 新异常 ⇒ **409**（`CoolTowerPersistInputError` 那条是 422 ⇒ 不混）。
3. **PATCH 不用改**：`tag_number` 是 mixin 字段，**不在业务字段白名单** ⇒ PATCH 改不了它 ⇒
   重复只可能发生在 **create**。
4. meta 错误码**无需登记**：后端错误码是 `meta_service._scan_error_codes()` **AST 派生** ⇒
   本模块的码（`COOL_TOWER_MERKEL_MISMATCH` 等）本来就**不在**列表里（同族处理）。
5. 前端：`errorText` 已是 `code：message` ⇒ **零改动即可显示**；补 1 条页面用例 + mock 通道同样返 409。

## 范围

**前端 + D5 的一处后端服务层补丁 ⇒ 零契约变更 ⇒ 不滚 openapi baseline、不重生成类型。**

### 改动清单

**后端（D5 · 2 个生产文件 + 测试）**

0. `app/services/cool_tower/cool_tower_persist_service.py` —— `_ensure_tag_unique` + `CoolTowerTagDuplicateError` +
   `save_cool_tower_result` 建行前调用 + `flush()` 的 `IntegrityError` 兜底。
   `app/api/v1/cool_tower.py` —— 新异常 ⇒ **409**。
   （**无迁移** · **无 ORM 改动** · **无契约改动**）

**前端（6 个文件）**

1. **`src/api/coolTower.ts`** —— 加 `createCoolTowerResult(req)` ⇒ `POST /cool-tower/results`。
   请求类型**直接用契约** `components['schemas']['CoolTowerResultCreateRequest']`
   ⇒ **不新增手写类型**（手写镜像 `CoolingTowerResultCreateRequest` 与契约**不同名**
   ⇒ 不撞棘轮，但本批**不消费**它 ⇒ 保持原样不动）。
2. **`src/pages/cool_tower/MerkelPage.tsx`**
   - 结果卡片加「**存为结果**」按钮（仅 `result` 存在时可用）。
   - 弹窗（antd `Modal`）：位号输入（必填，预填 `CT-MERKEL-01`）+ 塔型 `Select`（必填、无默认）。
   - 提交体：`project_id` · `workspace_id` · `tag_number` · `calc_type='MERKEL'` ·
     `standard_profile_code='CTI_ATC_105'` · `sign_status='DRAFT'` · `tower_type` ·
     `merkel_integral = result.kav_l`（**只读**：页面**不提供**该输入框）·
     `merkel_t1_c/t2_c/ia_kj_kg/l_g_ratio`（4 个入参**成组**）。
   - `workspace_id` 解析不到 ⇒ 按钮**禁用** + 提示「当前项目没有工作区」。
   - 成功 ⇒ antd `message` 提示 + 显示落库的 `record_id`；失败 ⇒ `errorText(err, '保存失败')`
     ⇒ **409 `COOL_TOWER_MERKEL_MISMATCH` / 422 `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`
     自动带 code 前缀**（`errorText` 已是 `code：message` 形状）。
3. **`src/mocks/handlers.ts`** —— 新增 `POST /api/v1/cool-tower/results` handler（devOnly 组）
   ⇒ 201 + `CoolTowerResultResponse` 形状（含 4 个入参 + `atmosphere_pa` + `atmosphere_source`）。
4. **`tests/mocks/handlers.test.ts`** —— **精确等式清单不动**（`/api/v1/cool-tower/results`
   已在清单内 —— GET 引入的 ⇒ **路径集合不变**）⇒ 但**补 ajv 校验**：
   新写「取 201 schema」的 helper（照 207 那条先例）⇒ 校验 POST 响应体形状。
5. **`tests/pages/cool_tower/MerkelPage.test.tsx`** —— 新增用例：
   提交体字段全（含 4 个入参 + `merkel_integral = kav_l`）· 页面上**无** `merkel_integral` 输入框 ·
   409 / 422 ⇒ 显示 `code：message` · 无工作区 ⇒ 按钮禁用。
6. **`tests/api/coolTower.test.ts`（新）** —— api 层：路径 / 方法 / 请求体透传。

### 明确不做

- 不改后端 · 不滚 baseline · 不加路由 ⇒ 不动 `check_route_doc_coverage` 的手册锚点。
- 不动 `tag_number` 唯一性（后端**没有**唯一约束 ⇒ 重复位号会成功 ⇒ 登记遗留）。

## ⚠️ 实施时的**事实修正**（2026-12-10）

⚠️ **上面「明确不做」的后半句是错的** ⇒ ⇒ ⇒ 用户当场追加了 D5：

- ❌ 原判：「后端**没有**唯一约束 ⇒ 重复位号会成功」
- ✅ 实测（直查 `pcs` / `pcs_test` 两库）：约束 **早就有** ——
  `uq_cooling_tower_results_tag_per_project (project_id, tag_number)`
  ⇒ 由迁移 `p6_2_001` 建 ⇒ ⇒ ⇒ **不需要新迁移** ⇒ ⇒ ⇒ 重复位号**写不进第二行**。
- ⚠️ 真正的缺口：`save_cool_tower_result` **没有前置查重** ⇒ 撞约束时 `flush()` 抛
  `IntegrityError` ⇒ 端点上没人接 ⇒ ⇒ ⇒ **HTTP 500**（用户只看到「服务器错误」，
  不知道是**位号重复了**）。
⇒ ⇒ ⇒ **D5（用户裁决「要放到这批」）**：前置查重 ⇒ **409
`COOL_TOWER_RESULT_TAG_DUPLICATE`** + 可读文案（**一行都不落**）
+ `IntegrityError` **兜底**（并发窗口 ⇒ 翻成同一个 409 ⇒ 不吐 500）。

⚠️ 另外两处实施期的**修正**：
1. **契约里没有 `CoolingTowerResultCreateRequest`** ⇒ 只有 `CoolTowerResultCreateRequest`
   ⇒ 前端类型别名按**契约的**名字写（原先手写 interface 用的名字是错的）。
2. mock 的 `mockMerkelResponse.kav_l` 原是四舍五入值 `0.9811` ⇒ 与后端 `rel_tol=1e-9`
   的重算值（`0.9811336675149764`）**比不过** ⇒ ⇒ ⇒ 改成后端的精确值
   ⇒ ⇒ ⇒ 「计算 → 存为结果」在 **mock 通道**上也成立。

## 验证（本批闸门）

- 前端：`npm run typecheck` · `npm run lint` · `npm run test`（≥ 上批 baseline **1208**）。
- 后端：**5 条车道逐条列名 + 每条写「跑没跑 + 多少 passed」**（本批零后端改动 ⇒ 预期与 S2j 同）
  + **9 道闸门**（载荷覆盖 / 契约漂移 / 迁移幂等 等）。
- **浏览器回归（本批有页面改动 ⇒ 必须做）**：login 200 → `/sim/cool-tower/merkel` →
  计算 → 存为结果 → 弹窗填位号 + 选塔型 → 提交 ⇒ **控制台无 antd/React/TS error** ·
  **无 404**（含 `GET /workspaces`）。
- 变异自证：至少 1 处（如「只提交 `merkel_integral` 不提交 4 个入参」的路径必须被断言打红）。
- QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2k.md`（gitignore ⇒ 结论同步 `TODOS.md` / STATUS）。
- **commit 不 push**（push 需另行授权；当前待 push **12** 个 commit）。

## 尚未解决的问题

1. ⚠️ **mock 通道的 `workspace_id` 不是 UUID**（seed 用 `'ws-formal-001'`）⇒ 真库会 422
   ⇒ ⇒ ⇒ 浏览器回归只证明 mock 通道，**不证明真库能落**（改 seed 会波及其它页面的 seed 断言
   ⇒ **本批不动**，登记遗留）。
2. ⚠️ **重复位号 ⇒ 409**（D5，**已做**）：DB 约束**已存在** ⇒ 本批补**服务层查重 + 错误映射**
   ⇒ **并发窗口**（两个请求同时用同一位号）靠 DB 约束兜底 ⇒ `IntegrityError` 兜底翻成同一 409
   ⇒ **不吐 500**。（PATCH 改不了 `tag_number` ⇒ 只有 create 有这条风险。）
3. **「存为结果」成功后不跳转结果列表**（只提示 + 显示位号）—— 假定如此，需要改口径请说。
   ⇒ ⚠️ 连带：mock 的 `POST /cool-tower/results` **不把新行加进 `GET` 的列表**
   ⇒ ⇒ ⇒ mock 通道上「保存后到列表页看到新行」**看不到**（真库能看到）⇒ 登记遗留。
4. **塔型无默认值**（必选）—— 假定如此。
5. **`TODO-274`**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 须先写计划 + 用户批准）——
   **本批不做**。
