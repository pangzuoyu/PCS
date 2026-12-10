# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-10（第 **104** 轮 · **批 S2l**
> = **前端**：mock seed 的 **id 契约化（uuid）** + **uuid 格式棘轮** + **mock store**
> （闭 `TODO-276` + `TODO-277` · **用户三条裁决**：全量整改 / 与 `WORKSPACE_ID` 统一 / TODO-277 同批）
> ⇒ ⇒ ⇒ 台账还开 **55** 条 · 已关闭 **197** 条 · ⚠️ **未 push**（代码 commit `be53a20`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 104 轮 · 批 S2l · 2026-12-10 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2l-1 · 机制层根因** | ⚠️ **ajv v8 core 静默忽略未注册的 `format`** ⇒ ⇒ ⇒ 契约里所有 `format: uuid` 声明**从未被执行** ⇒ ⇒ ⇒ 本仓**所有** uuid 违约（实测 **16 处**）都是**隐形的** ⇒ ⇒ ⇒ 修法（**零新依赖**）：**两个 ajv 实例**各加 `addFormat('uuid', …)` ⇒ ⇒ ⇒ **不装 `ajv-formats`** ⇒ ⇒ ⇒ 开启后立刻显形 16 处 |
| **S2l-2 · id 契约化 + 常量化** | 新建 `src/mocks/seed/ids.ts`：**id 常量表**（统一前缀 `00000000-0000-0000-0000-` + **12 位十六进制** ⇒ 段号区分实体族 ⇒ 绝不重号）+ `newMockUuid(prefix,n)`（运行期新建 id ⇒ 末段正好 12 位 ⇒ **合法 uuid**）⇒ 契约声明 uuid 的字段**全量整改**（16 处）⇒ 引用点（handlers / signatureMatrices / signFlow / routeWrappers / 测试）**一律用常量** ⇒ ⇒ ⇒ **改值只改一处**（此前 id 字面量散落在 seed 之外 ⇒ 改 seed 会**静默打断按 id 驱动的逻辑**）|
| **S2l-3 · 补响应体校验** | `GET /workspaces`（`WorkspaceOut[]`）**从无校验** ⇒ 补 ⇒ ⇒ ⇒ 批末审计追加 2 条：`GET /config/assets`（`AssetResponse[]`）· `PATCH /projects/{project_id}/status`（`ProjectOut` ⇒ 此前写死 `project_id: "p-mock"` ⇒ 违约）⇒ ⇒ ⇒ **实测推翻计划 §六-3 的假设**（`asset_id` **确实**是 uuid）|
| **S2l-4 · mock store（TODO-277）** | 新建 `src/mocks/store.ts`：`coolTowerResultStore`（模块级可变数组）+ `resetMockStores()` ⇒ `GET`/`PATCH`/`POST` **同读一个 store** ⇒ ⇒ ⇒ 「保存后列表页看到新行」成立 ⇒ `tests/setup.ts` 的 `afterEach` reset ⇒ **每测试独立**（vitest **每文件独立模块实例** ⇒ **文件内** reset 即够）|
| **S2l-5 · 测试** | 新文件 `tests/mocks/coolTowerStore.test.ts`（**3 例**）· 新文件 `tests/mocks/contract_uuid_fields_s2l.test.ts`（**2 例** · **真 MSW + 真 HTTP**）· `handlers.test.ts` 补 `GET /workspaces` 响应体校验（**1 例**）⇒ **+6** |
| **QA** | **车道逐条**：默认 **7373 passed**（±0）· pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 5 条**全 EXIT=0** · 闸门 **9 道全 EXIT=0**（**契约 regen 后 4 个契约文件零 diff** ⇒ **零契约变更**）· 前端 typecheck/lint/vitest 全 EXIT=0（**139 files / 1227 tests** · ↑6）· **浏览器回归通过**（login 200 · Merkel 0.9811 · POST 201 · **菜单 SPA 导航后列表见新行** · 重复位号 409 · `GET /workspaces` 的 id 是 uuid · 无 404 · 控制台无 antd/React/TS error）· **变异自证 2 处打红**（`ASSET_FORMULA` 改回非 uuid ⇒ 红 · 去掉 `store.push(created)` ⇒ 红 2 例）· 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2l.md` |
| **文档** | CHANGELOG 批 S2l 条目 · 台账闭 **TODO-276** + **TODO-277** ⇒ 开着 56 → 54 ⇒ ⇒ ⇒ 另按计划 §六-4 **登记 `TODO-278`**（其余 5 类结果记录的 mock POST 仍无状态）⇒ ⇒ ⇒ **实际开着 55**（已关闭 195 → **197**）· buglog **`bug-2339`**（uuid 隐形 + id 契约化 · `fix_commit = be53a20`）+ **`bug-2340`**（mock POST 无状态 · 同 SHA）· 计划文档状态 **待批准 → 已执行** + 落地结果节 |
| **提交（⚠️ 未 push）** | `feat(frontend)` = **`be53a20`** + `docs(wolf)` |

**更早**：第 103 轮批 S2k = **`MerkelPage` 存为结果 + 位号重复 409**（已 push）· 第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **批 S2l 已闭（未 push）** ⇒ ⇒ ⇒ **下一批 = 批 S2m = TODO-128 收尾半**（用户 2026-12-10 裁决：
**排在批 S2l 之后**）—— ⚠️ **须先写计划 + 用户批准**。

1. ⏭ **TODO-128 收尾半** —— 实测现状：**矩阵面已闭**（186 条守卫端点已覆盖 **185** · 余 1 条显式豁免
   `PATCH /workspaces/{workspace_id}/archive`）· **工具面已闭**（TODO-273 批 S2g）
   ⇒ ⇒ ⇒ **只剩最初那一半**：「**默认 `client` 改严格**（守卫不再 mock 成永远 True）
   + 旧 `client` 改名 `permissive_client` + **全量测试迁移**」
   ⇒ ⚠️ 规模大（改默认 ⇒ 旧用例从「恒绿」变「真跑守卫」⇒ 要逐个甄别：**是真缺陷还是用例本身越权**）
   ⇒ ⇒ ⇒ **须先写计划 + 用户批准**。
2. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
3. ⏭ **TODO-278**（本批新登记）：其余 **5 类结果记录**（psychro / flare / filtration / open-channel /
   cost-est）的 mock POST **仍无状态** ⇒ 「保存后列表页见新行」**只对冷却塔成立**。
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
   ⚠️ **上线前置第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
5. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
6. ⚠️ **push 需另行授权**（批 S2l 的 2 个 commit 停在本地）⇒ ⇒ ⇒ **动手前先量**
   `git rev-list --count origin/main..HEAD`。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`ea0e8e34`**（批 S2k docs）⇒ ⇒ ⇒ **待 push = 2**（批 S2l 的 `be53a20` + `docs(wolf)`）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈20 分钟）必须带这个参数。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（批 S2j 实踩**两次假红**：并发 3 个 pytest ⇒ PG 车道 ws 接收超时；并发前端 vitest ⇒ 默认车道 `test_export_perf_budget` 超预算）⇒ ⇒ ⇒ **失败的是墙钟型断言 ⇒ 先怀疑争用**；**值型断言 ⇒ 那是真缺陷** ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **判后台任务死活别用 `pgrep -f "<脚本名>"`** ⇒ ⇒ ⇒ **会自匹配** ⇒ ⇒ ⇒ 用 **`pgrep -af`** 看真实进程，或直接盯日志里的 `ALL-DONE`。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成**截断**格式化器 ⇒ ⇒ ⇒ 什么都搜不到 ⇒ ⇒ ⇒ 用 **`rtk proxy ps aux | grep pytest`**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落（批 S2k 实踩：车道跑中途改 `TODOS.md`/`CHANGELOG.md` ⇒ 2 例台账一致性测试红 ⇒ 计数改对后复跑绿）。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **antd 5.29 起 `destroyOnClose` 弃用**（**控制台报错**）⇒ 用 `destroyOnHidden`；静态 `message` import 在无 `<AntdApp>` 时告警（QA-2026-09-16-003）⇒ ⇒ ⇒ **改用卡片内 `Alert`**。
- ⚠️ **浏览器里点 antd `Select` 选项**：`.ant-select-item` 会**匹配多个** ⇒ 用 `.ant-select-dropdown .ant-select-item-option` + `browse js` 派发 `mousedown/mouseup/click`（直接 `click` 会 5s 超时）。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **工具输出是「信号」不是「结论」** ⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ **判据必须独立成表** + **同步闸** + **方向各异的棘轮**。
- ⚠️ **DB 有唯一约束 ≠ API 层已兑现**（批 S2k）⇒ ⇒ ⇒ 约束只保证「写不进去」⇒ ⇒ ⇒ 保证不了**错误可读** ⇒ ⇒ ⇒ 说「项目内唯一」之前 ⇒ 先问「**重复时用户看到什么**」。
- ⚠️ **「断言」形状因端点而异** ⇒ ⇒ ⇒ 「无权 ⇒ 404」/「无权 ⇒ 空列表」/「失败项」**不能塞进同一套矩阵**。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **ajv 的 `format` 要自己注册**（批 S2l）⇒ v8 core **静默忽略**未注册的 format ⇒ ⇒ ⇒ 契约里的 `format: uuid` **零约束力** ⇒ ⇒ ⇒ **任何新端点接进 ajv 校验 ⇒ 顺手确认 format 已注册**。
- ⚠️ **契约外的字段改名/改类型 ⇒ 页面会哑掉**（批 S2l：`verified_by` / `author_id` ⇒ uuid ⇒ 页面不再显示人名）⇒ ⇒ ⇒ **契约优先**（CLAUDE.md）⇒ ⇒ ⇒ 想保人名 ⇒ **改契约**（加 `username`）⇒ 那是另一件事。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
