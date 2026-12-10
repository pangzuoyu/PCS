# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-10（第 **103** 轮 · **批 S2k**
> = **前端**：`MerkelPage`「**存为结果**」+ **位号重复 ⇒ 409**（**用户四条裁决** D1=A 自动取工作区 /
> D2=A 手填位号 / D3=A 页内按钮+弹窗 / D4=B 顺带选塔型 + **D5** 追加「tag_number 唯一性放本批」）
> ⇒ ⇒ ⇒ 台账还开 **56** 条 · 已关闭 **195** 条 · ✅ **已 push**（`origin/main` = `ea0e8e34` · 待 push **0**）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 103 轮 · 批 S2k · 2026-12-10 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2k-1 · 后端 D5（位号重复 ⇒ 409）** | ⚠️ **实测更正原计划**：DB 约束 `uq_cooling_tower_results_tag_per_project (project_id, tag_number)` **早就有**（迁移 `p6_2_001` 建 ⇒ 两库都在）⇒ **不需要新迁移** ⇒ 真正缺口是**服务层没查重** ⇒ `IntegrityError` 未捕获 ⇒ **500** ⇒ ⇒ ⇒ 补 `CoolTowerTagDuplicateError`(409 · `COOL_TOWER_RESULT_TAG_DUPLICATE`) + `_ensure_tag_unique` **前置查重**（**建行之前** ⇒ **一行都不落**）+ `flush()` 的 `IntegrityError` **兜底**（并发窗口 ⇒ 翻成同一个 409 ⇒ **不吐 500** · 只认这一种约束 ⇒ 别的违约不误报）⇒ 端点 ⇒ **409**（**零契约变更** ⇒ 不滚 baseline）|
| **S2k-2 · 前端「存为结果」** | `MerkelPage` 结果卡片加按钮 + antd `Modal`（位号手填 + 塔型必选 + `merkel_integral` **只读**）⇒ 4 个入参**成组**提交（服务端重算比对）⇒ `workspace_id` 由 `GET /workspaces` **自动解析**（解析不到 ⇒ 按钮禁用 + 提示）⇒ 409/422 走 `errorText` ⇒ `code：message` ⇒ 成功用卡片内 `Alert`（⚠️ 不用静态 `message`）|
| **S2k-3 · 类型 + api + mock** | `src/types/cool_tower.ts` 手写 interface ⇒ **契约别名**（⚠️ 契约里只有 `CoolTowerResult*`，**没有** `CoolingTowerResult*` ⇒ 原手写镜像**名字就是错的**）⇒ `src/api/coolTower.ts` 加 `createCoolTowerResult` ⇒ `src/mocks/handlers.ts` 加 `POST /api/v1/cool-tower/results`（**201/409/422** 三态）+ `buildCoolTowerResult` ⇒ ⚠️ mock 的 `mockMerkelResponse.kav_l` 由 `0.9811` 改成后端精确值 **`0.9811336675149764`**（否则与 `rel_tol=1e-9` 比不过）|
| **S2k-4 · 测试** | 后端 **+6 例**（409 + 只落一行 / 跨项目 201 / service 层抛错且不落行 / 约束判据 3 例）· 前端页面 **+6 例**（共 14）+ api 层 **4 例**（新文件）+ `handlers.test.ts` 增 **ajv 201 形状校验**（路径清单**不变** ⇒ 精确等式棘轮不破）|
| **QA** | **车道逐条**：默认 **7373 passed**（↑6）· pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 5 条**全 EXIT=0** · 闸门 **9 道全 EXIT=0** · 前端 typecheck/lint/vitest 全 EXIT=0（**137 files / 1221 tests** · ↑13）· **浏览器回归双向通过**（201 成功 + 409 重复位号 ⇒ 弹窗保持打开 · 无 404 · 控制台无 antd/React/TS error）· **变异自证 1 处打红**（删 4 个入参 ⇒ `MerkelPage.test.tsx` "expected undefined to be 40" ⇒ 还原复跑 14 passed ⇒ **零生产源码削弱**）· 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2k.md` |
| **文档** | CHANGELOG 批 S2k 条目（含「500 ⇒ 409」行为变化表）· 台账 **+TODO-276**（mock `workspace_id` 非 UUID ⇒ 真库会 422 ⇒ 浏览器回归**只证明 mock 通道**）+ **+TODO-277**（mock POST 不写回 GET 列表）⇒ 开着 **56** · buglog **`bug-2338`**（`fix_commit = b1de4db7`）· cerebrum 并入「**DB 有唯一约束 ≠ API 层已兑现**」条款 |
| **提交（⚠️ 未 push）** | `feat(frontend)` = `b1de4db7` + `docs(wolf)` |

**更早**：第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **批 S2k 已闭** ⇒ ⇒ ⇒ **下一批待定**（先由用户点名）。

1. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
2. ⏭ **TODO-128**（全量 `strict_client`）· **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」）·
   **T-08 / B-5**（大改 · 须先写计划）· **T-02**（未裁决）· **P10-D 压测** · **TODO-259**（cerebrum 清退）。
3. ⏭ **TODO-276 / TODO-277**（本批新登记）：mock `workspace_id` 非 UUID ⇒ **真库会 422** ⇒
   ⇒ ⇒ 真库落库的「存为结果」**尚未在浏览器里证明过**（改 seed 会波及别页断言 ⇒ 本批**不动**）。
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
   ⚠️ **上线前置第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
5. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
6. ✅ **push 已获授权并完成**（批 S2k 的 15 个 commit 已上 `origin/main` = `ea0e8e34`）⇒ ⇒ ⇒ **下一批起仍默认「不 push」** ⇒ ⇒ ⇒ **动手前先量** `git rev-list --count origin/main..HEAD`。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`ea0e8e34`**（批 S2k docs）⇒ ⇒ ⇒ **待 push = 0**（✅ 已同步）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈18 分钟）必须带这个参数。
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
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
