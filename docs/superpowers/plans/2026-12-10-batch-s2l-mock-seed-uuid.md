# 批 S2l（前端）—— mock seed 的 id 契约化 + uuid 格式棘轮 + TODO-277

> 状态：**已执行**（2026-12-10 · 代码 commit `be53a20` · **未 push**）。前置：批 S2k 已闭（已 push）。
> ⇒ 落地结果见文末「## 八、落地结果（执行后补记 · 2026-12-10）」。
> 触发：`TODO-276`（mock `workspace_id` 非 UUID ⇒ 真库 422 ⇒ 浏览器回归只证明 mock 通道）
> + `TODO-277`（mock 的 POST 不写回 GET 列表）。
> **用户裁决（2026-12-10 · AskUserQuestion）**：
> **范围 = 连带整改全部 mock seed 的非 uuid id** · **id 取值 = 与已有 `WORKSPACE_ID` 统一**
> · **TODO-277 同批做**。

---

## 一、实测（动手前量的，不是台账抄的）

| 台账 / 假设 | 实测 |
|---|---|
| 「改 seed 会波及其它页面的 seed 断言（多处页面测试断言 `'ws-formal-001'`）」 | ❌ **不成立**：`'ws-formal-001'` 全仓只出现在 `tests/pages/admin/project_admin.test.tsx` 的 **2 处**，而那 2 处是它**自己的本地 fixture**（不是 seed）⇒ ⇒ ⇒ **改 seed 的测试影响面 = 0** |
| 「seed 的 id 只是不像 UUID」 | ⚠️ **更宽**：契约 `WorkspaceOut.workspace_id` 是 `format: uuid` ⇒ ⇒ ⇒ **mock 的 `GET /workspaces` 响应本身就是违约的**（不只是 create 请求）|
| 「为什么没人拦住」 | ✅ **根因**：`tests/mocks/handlers.test.ts` 与 `tests/mocks/contract_debt_193.test.ts` 的两个 ajv 实例**没注册 `uuid` 格式** ⇒ ajv v8 core **静默忽略未知 format**（实测：`format:'uuid'` 对 `'ws-formal-001'` 直接放行）⇒ ⇒ ⇒ 本仓**所有** uuid 违约都隐形 |
| 「只改 workspace 就够」 | ❌ 实测开启 uuid 校验后 **16 处**别的 seed 也违反 ⇒ ⇒ ⇒ 那是同一条洞的不同出口 |
| 「`GET /workspaces` 有契约校验」 | ❌ **没有** ⇒ 它在 devOnly ∩ 契约棘轮清单里，却**没有任何响应体校验** ⇒ ⇒ ⇒ 本批要补 |

### 开启 uuid 校验后的**精确整改清单**（实测 16 处红 ⇒ 就是待改字段）

| seed 文件 | 字段 | 现值 | 契约声明 |
|---|---|---|---|
| `seed/workspaces.ts` | `workspace_id` ×4 | `ws-formal-001` / `ws-formal-004` / `ws-personal-002` / `ws-temp-003` | uuid |
| `seed/workspaces.ts` | `checklist_id` ×10 | `cl-001`…`cl-010` | uuid |
| `seed/workspaces.ts` | `verified_by` | `'bob'` | uuid（⚠️ 契约要的是 uuid，**不是用户名**）|
| `seed/streams.ts` | `stream_id` ×5 / `id` ×3 | `s-101`…`s-105` | uuid |
| `seed/streams.ts` | `state_point_id` | — | uuid |
| `seed/streams.ts` | `record_id` ×3 | `pipe-p-1001` 等 | uuid |
| `seed/deliverables.ts` | `deliverable_id` ×2 | `d-1` / `d-2` | uuid |
| `seed/deliverables.ts` | `matrix_id` | `m-2` | uuid |
| `seed/deliverables.ts` | `version_id` / `current_version_id` | `v-2` | uuid |
| `seed/deliverables.ts` | `progress_id` ×2 | `p-1` / `p-2` | uuid |
| `seed/signFlow.ts` | `workflow_id` ×2 | `v-2` / `d-2` | uuid |
| `seed/signFlow.ts` | `actor_user_id` / `author_id` / `user_id` ×3 | `'alice'` / `'bob'` / `'u-1'` / `'u-2'` | uuid |
| `seed/signFlow.ts` | `audit_id` | `a-1` | uuid |
| `seed/signFlow.ts` | `comment_id` | `c-1` | uuid |
| `seed/signFlow.ts` | `record_id` | `r-1` | uuid |
| `seed/results.ts` | `id`（部分行）| 已是 UUID | ✔ 不用改 |

⚠️ **口径**：只整改**契约声明了 `format: uuid`** 的字段 ⇒ `class_id: 'pc-001'` /
`asset_id: 'a-...'` / `item_id`（已是 uuid）等**不动**（契约没要求 ⇒ 不制造无谓 diff）。
⇒ ⇒ ⇒ 「全量整改」的准确含义 = **契约声明 uuid 的字段全量整改**。

---

## 二、范围（三块）

### 块 1 · uuid 格式棘轮（**机制**）

- 两个 ajv 实例（`tests/mocks/handlers.test.ts` · `tests/mocks/contract_debt_193.test.ts`）
  各加一行 `ajv.addFormat('uuid', /…/)` ⇒ **零新依赖**（实测 `addFormat` 传 RegExp 可用）。
- ⚠️ **不是**装 `ajv-formats`（要改 `package.json` + lock ⇒ 换依赖 ⇒ 多一张牌）。
- ⇒ ⇒ ⇒ **以后任何 seed id 写错 ⇒ 立刻红**（含新端点、新 seed）。

### 块 2 · seed id 整改 + **id 常量化**（**数据**）

- ⚠️ **id 常量化是本批的关键设计**：现在 id 字面量**散落在 seed 之外**
  （`handlers.ts` 的 `resource_id: 's-102'` / `'r-1'` / `'u-2'` · `signFlow.ts` 的 `version_id ?? 'v-2'` ·
  `signatureMatrices.ts` 的 `matrix_id: 'm-2'` 与 `bindings` map · `routeWrappers.tsx` 的 `?? 's-101'`
  · `tests/mocks/change_notice_cancel.test.ts` 的 `makeRecordChanged('r-1')`）
  ⇒ ⇒ ⇒ 只改 seed 会**静默打断按 id 驱动的逻辑**（例如 PATCH 冲突场景按记录 id 分派）。
  ⇒ ⇒ ⇒ **每个 id 导出成常量**（`export const WS_FORMAL_PROJECT = '…'`）
  ⇒ ⇒ ⇒ 引用点一律用常量 ⇒ ⇒ ⇒ 改值只改一处 ⇒ ⇒ ⇒ **顺带消灭「字面量散落」这个隐患**。

### 块 3 · TODO-277（mock store 落库可回读）

- 新增 `src/mocks/store.ts`：**可变**的 `coolTowerResultStore`（初值 = `seedCoolTowerResults`）
  + `resetMockStores()`。
- handlers：`GET /cool-tower/results` 读 store · `POST` **追加**到 store（dup 检查也读 store）
  · `PATCH` 读 store。
- `tests/setup.ts` 的 `afterEach` ⇒ 调 `resetMockStores()` ⇒ ⇒ ⇒ **每个测试从干净状态开始**
  ⇒ ⇒ ⇒ 跨测试污染归零。
- ⚠️ **「每测试独立 store」的实现依据**：vitest **每个测试文件独立模块实例**
  ⇒ ⇒ ⇒ 文件之间本来就隔离 ⇒ ⇒ ⇒ **文件内**靠 `afterEach` reset ⇒ ⇒ ⇒ 够用
  （不需要 per-file store 工厂 ⇒ 改动面小得多）。

### 块 4 · 补 `GET /workspaces` 的响应体校验（**TODO-276 的直接棘轮**）

- 该端点**在契约里**（`WorkspaceOut[]`）却**从来没有响应体校验** ⇒ 本批补上
  （ajv + `WorkspaceOut` + uuid 格式）⇒ ⇒ ⇒ **工作区 id 再写错 ⇒ 立刻红**。

---

## 三、UUID 分配表（**按实体类型分段 ⇒ 互不撞**）

统一前缀 `00000000-0000-0000-0000-` + 12 位十六进制：

| 段 | 实体 | 取值 |
|---|---|---|
| `…0001` / `…0002` | 项目（既有）| `000000000001` / `000000000002`（**不动**）|
| `…0002` | **工作区（项目 0001 绑定的 FORMAL）** | `000000000002`（**与 results/equipment seed 已用的 `WORKSPACE_ID` 统一** ⇒ 两个 id 家族合并 ⇒ mock 数据自洽）|
| `…00f1/f2/f3` | 其余三个工作区 | `0000000000f1`（FORMAL 未占用）/ `…00f2`（PERSONAL）/ `…00f3`（TEMPORARY）|
| `…0101`–`…0105` | stream | `s-101`…`s-105` |
| `…0201`– | state point | |
| `…0301`–`…030a` | checklist | `cl-001`…`cl-010` |
| `…0401`/`…0402` | deliverable | `d-1` / `d-2` |
| `…0501` | signature matrix | `m-2` |
| `…0601` | version | `v-2` |
| `…0701`/`…0702` | progress | `p-1` / `p-2` |
| `…0801`– | user | `alice` / `bob` / `u-1` / `u-2` |
| `…0901` | audit | `a-1` |
| `…0a01` | comment | `c-1` |
| `…0b01` | record | `r-1` |
| `…3333…` / `…4444…` / `…8888…` | equipment / result / 既有 | **不动** |

⚠️ **两处必须核对**：`version_id`（`…0601`）与 `comment_id`（`…0a01`）等**同段不同实体**
⇒ 每段**只给一个实体类型** ⇒ ⇒ ⇒ 绝不重号。

---

## 四、改动清单（文件级）

**前端 mock 数据**
1. `src/mocks/seed/workspaces.ts` —— 4 个 `workspace_id` + 10 个 `checklist_id` + `verified_by`
   ⇒ **导成常量**。
2. `src/mocks/seed/streams.ts` —— `stream_id` / `id` / `state_point_id` / `record_id` ⇒ 常量化。
3. `src/mocks/seed/deliverables.ts` —— `deliverable_id` / `matrix_id` / `version_id` / `progress_id`。
4. `src/mocks/seed/signFlow.ts` —— `workflow_id` / `version_id` / `user_id` / `author_id` /
   `actor_user_id` / `audit_id` / `comment_id` / `record_id`。
5. `src/mocks/signatureMatrices.ts` —— `matrix_id` + `bindings` map ⇒ 用常量。
6. `src/mocks/handlers.ts` —— `resource_id` 三处 + 通知/待办 seed + **GET/POST/PATCH 走 store**。
7. `src/mocks/signFlow.ts` —— `version_id ?? 'v-2'` ⇒ 常量。
8. `src/mocks/store.ts`（**新**）—— 可变 store + `resetMockStores()`。

**前端页面/路由**
9. `src/pages/routeWrappers.tsx:265` —— `?? 's-101'` ⇒ 常量。

**测试**
10. `tests/setup.ts` —— `afterEach` ⇒ `resetMockStores()`。
11. `tests/mocks/handlers.test.ts` —— ① 加 uuid 格式 ② **补 `GET /workspaces` 响应体校验**
    ③ 6 类结果记录列表的期望改成 store。
12. `tests/mocks/contract_debt_193.test.ts` —— 加 uuid 格式。
13. `tests/mocks/change_notice_cancel.test.ts` —— `'r-1'` ⇒ 常量。

⚠️ **测试里的本地 fixture 不动**（`'u-1'` / `'d-1'` / `'c-1'` / `'a-1'` 等是**输入**不是**响应体**
⇒ ⇒ ⇒ 不受契约格式约束 ⇒ ⇒ ⇒ **无谓 diff 一律不做**）。

---

## 五、验证（本批闸门）

- **前端**：`npm run typecheck` · `npm run lint` · `npm run test`（≥ baseline **1221**）。
- **后端**：本批**零后端改动** ⇒ 仍跑 **5 条车道（逐条列名 + 每条写「跑没跑 + 多少 passed」）**
  + **9 道闸门**（照批 S2j/S2k 的口径）。
- **浏览器回归（**seed 改了 ⇒ mock 通道多个页面受影响 ⇒ 必须做**）**：
  login 200 · dashboard · 工作区切换 · `/cool-tower/merkel` 计算 ⇒「存为结果」⇒ **201**
  ⇒ **到结果列表页能看到新行**（**TODO-277 的直接证据**）· 重复位号 ⇒ **409** ·
  控制台无 antd/React/TS error · 无 404。
- **变异自证**（≥2 处）：
  ① 把某条 seed id 改回非 UUID ⇒ **uuid 棘轮必须红**；
  ② 把 store 的 append 去掉 ⇒ **TODO-277 的新用例必须红**。
- QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2l.md`（gitignore ⇒ 结论同步台账/STATUS）。
- **台账**：闭 `TODO-276` + `TODO-277` ⇒ 开着 **56 → 54**。
- **commit 不 push**（push 需另行授权；当前待 push **0**）。

---

## 六、尚未解决的问题

1. ⚠️ **`verified_by` / `author_id` / `actor_user_id` 契约要 uuid** ⇒ mock 现在给的是**用户名**
   （`'bob'` / `'alice'`）⇒ ⇒ ⇒ 转成 uuid 后**页面不再显示人名**（只显示一串 uuid）
   ⇒ ⇒ ⇒ **可读性下降，但契约优先**（CLAUDE.md：与 SPEC 冲突时以 OpenAPI 为准）。
   ⇒ 若要保留人名 ⇒ **契约变更**（`username` 字段）⇒ ⇒ ⇒ 那是另一件事，本批不做。
2. ⚠️ **`conflictByScenario(record_id)` 这类「按 id 分派」的逻辑**散在 `handlers.ts`
   ⇒ ⇒ ⇒ 改 id 时**必须同步** ⇒ ⇒ ⇒ 本批用**常量**根治 ⇒ ⇒ ⇒ 但仍需浏览器回归兜底
   （PATCH 冲突场景在 UI 上是否还触发）。
3. ⚠️ **`class_id` / `asset_id` 等契约没声明 uuid 的字段**本批**不动** ⇒ ⇒ ⇒ 「全量整改」的口径
   = **契约声明 uuid 的字段** ⇒ ⇒ ⇒ 若你要求「连契约没声明的也一起 UUID 化」⇒ 说一声。
4. ⚠️ **`TODO-277` 只覆盖冷却塔结果**。其它 5 类结果记录（psychro / flare / filtration /
   open-channel / cost-est）的 mock POST 同样**无状态** ⇒ ⇒ ⇒ 本批**不顺手做**
   （改动面 ×6 ⇒ 收益递减）⇒ ⇒ ⇒ 登记为遗留。
5. ⚠️ **后端 5 车道本批零改动** ⇒ 预期与批 S2k 同 ⇒ ⇒ ⇒ 仍**逐条跑、逐条列名**
   （「不许只写车道绿」）。

---

## 七、后续队列（用户 2026-12-10 裁决）

✅ **TODO-128 排在批 S2l 之后**。

⚠️ **TODO-128 现在的实际形状**（实测，2026-12-10）：**矩阵面已闭**（守卫端点基线 186 条，
已覆盖 **185** · 余 1 条 = 显式豁免的 `PATCH /workspaces/{workspace_id}/archive` ·
批 S2e 的 commit 标题即「TODO-128 收尾」）· **工具面已闭**（TODO-273 由批 S2g 闭）。
⇒ ⇒ ⇒ **还开着的只剩最初那一半**：「**默认 `client` 改严格**（守卫不再 mock 成永远 True）
+ 旧 `client` 改名 `permissive_client` + **全量测试迁移**」。
⚠️ 那半的规模：改默认 ⇒ **全仓旧用例**可能从「恒绿」变成「真跑守卫」⇒ ⇒ ⇒ 大概率要**分批**
+ 逐个甄别（是真缺陷 还是 用例本身越权）⇒ ⇒ ⇒ **须先写计划 + 用户批准**再动手。

---

## 八、落地结果（执行后补记 · 2026-12-10）

### 与计划的偏差（**实测推翻计划假设**）

| 计划写的 | 实测 | 处置 |
|---|---|---|
| §六-3「`class_id` / `asset_id` 等**契约没声明 uuid** 的字段本批不动」 | ❌ **错一半**：`AssetResponse.asset_id` **就是 `format: uuid`**（直读 `docs/openapi.json`）⇒ 且 `GET /api/v1/config/assets` **在契约里**（响应 = `AssetResponse[]`）⇒ ⇒ ⇒ 「契约声明 uuid 的字段全量整改」这条口径**要求**改它 | **纳入本批**（`ASSET_FORMULA/COEFF/TMPL/PROJ/STD` 五个常量）|
| §六-3 同上 | ✅ `PipeClassResponse.class_id` 确实**没**声明 uuid（`maxLength 20` 字符串）⇒ ⇒ ⇒ 改它是制造无谓 diff | **不动** |
| §六-3 同上 | ✅ `seed/streams.ts` 的 `seedLineageNodes[].id` / `seedChangeImpact.records[].record_id` 是**前端私有类型** ⇒ 无契约声明 | **不动** |
| §六-4「台账闭 2 条 ⇒ 开着 56 → 54」 | ⚠️ 计划同时要求**登记 1 条遗留**（§六-4 第 4 点 ⇒ 其余 5 类结果记录）⇒ ⇒ ⇒ 闭 2 + 登记 1 ⇒ **实际开着 55** | 按计划登记 `TODO-278` |
| — | ➕ **批末审计追加发现**：`PATCH /api/v1/projects/{project_id}/status` 的响应体写死 `project_id: "p-mock"` ⇒ `ProjectOut.project_id` 是 uuid ⇒ ⇒ ⇒ **同样违约** ⇒ 且此前**同样从无响应体校验** | 一并改 + 补校验 |

### 落地清单

- `src/mocks/seed/ids.ts`（新）—— id 常量表（统一前缀 `00000000-0000-0000-0000-` + 12 位十六进制 ⇒ 段号区分实体族 ⇒ 绝不重号）
  + `newMockUuid(prefix, n)`（运行期新建 id ⇒ 末段正好 12 位十六进制 ⇒ **合法 uuid**）
- **两个 ajv 实例注册 `uuid` 格式**（零新依赖 ⇒ 不装 `ajv-formats`）⇒ 立刻显形 **16 处**违约 ⇒ 全量整改
- `src/mocks/store.ts`（新）—— `coolTowerResultStore` + `resetMockStores()`；`tests/setup.ts` 的 `afterEach` reset
- `GET /workspaces` 响应体校验（`WorkspaceOut[]`）+ 批末审计追加的 2 条（`GET /config/assets` · `PATCH /projects/{id}/status`）
- 测试：`tests/mocks/coolTowerStore.test.ts`（3 例）· `tests/mocks/contract_uuid_fields_s2l.test.ts`（2 例）· `handlers.test.ts` 补 1 例

### 验证

- 前端：`typecheck` / `lint` clean · `vitest` **139 files / 1227 tests**（baseline 1221 ⇒ **+6**）
- 后端 5 车道（逐条）：默认 **7373** · pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 全 EXIT=0
- 9 闸门全 EXIT=0（**契约 regen 后 4 个契约文件 git status 全空** ⇒ **零契约变更**）
- 变异自证 **2 处**（`ASSET_FORMULA` 改回非 uuid ⇒ 红 · 去掉 `store.push(created)` ⇒ 红 2 例）⇒ 还原后复跑全绿
- 浏览器回归：login 200 · dashboard · Merkel 0.9811 · POST 201 · **菜单 SPA 导航后列表见新行** · 重复位号 409 · `GET /workspaces` 的 id 是 uuid · 无 404 · 控制台无 antd/React/TS error
- QA 报告：`.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2l.md`

### 遗留（本批登记）

- `TODO-278` —— 其余 **5 类结果记录**（psychro / flare / filtration / open-channel / cost-est）的 mock POST **仍无状态**
- ⚠️ **可读性观察（未登记台账）**：`verified_by` / `author_id` / `actor_user_id` 契约要 uuid ⇒ 页面不再显示人名 ⇒ 契约优先（§六-1 已预告）；antd `Select` 的 ReactNode label 会额外渲染一个取 **value** 的无障碍镜像节点 ⇒ 读屏软件会读到 uuid（批前读的是 `'ws-formal-001'` ⇒ 同样是**不透明 id** ⇒ **不是新缺陷**）

### 提交

- 代码：`be53a20`（`feat(frontend): 批 S2l …`）· **未 push**（push 需另行授权）
