# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-10（第 **101** 轮 · **批 S2i**
> = **TODO-275 闭**：`locks` ×3 加**记录归属守卫**（**用户裁决 = 甲「加守卫」**）⇒ ⇒ ⇒
> 真缺口 `REAL_GAP` **3 → 0**（`REAL_GAP_MAX` 兑现为 0）⇒ ⇒ ⇒ 守卫端点 **217 → 220**
> ⇒ ⇒ ⇒ **ADR-0048 §① 修订**（「锁判定不查库」⇒ **归属判定**纯 Redis + **准入判定**查库一次）
> ⇒ 台账还开 **55** 条 · 已关闭 **194** 条 · ⚠️ **待 push = 10 个 commit**（批 S2e 两个 + 批 S2f 两个
> + 批 S2g 两个 + 批 S2h 两个 + 批 S2i 两个；⚠️ 批 S2d 及以前**已 push** ⇒ `origin/main` = `5b67198f`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 101 轮 · 批 S2i · 2026-12-10 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2i-1 · `locks` ×3 加归属守卫** | `pcs-backend/app/api/v1/locks.py` 新增 `_guard_record_ownership()` ⇒ 经 `capability_of(record_type)` 取模型 ⇒ **查一次 DB** 拿 `project_id` ⇒ `check_record_access_or_404(...)` ⇒ **无授权 ⇒ 404**，且与「记录不存在」**逐字同形**（同一句 `"{record_type} not found: {id}"` ⇒ 枚举不出记录是否存在）⇒ 守卫接在 `_require_editable_record_type` 之后、**碰 Redis 之前**（否则受害方已被踢成只读 ⇒ 拒绝服务）⇒ `renew` 端点新增 `db` 依赖 |
| **S2i-2 · ADR-0048 §① 修订** | 原文「锁判定不查库」**作废** ⇒ 拆成「**归属判定**纯 Redis（锁的语义不变）+ **准入判定**查库一次」⇒ 附判定/在哪查表 · 代价 · **可证伪条件**（若锁 key 将来带 `project_id`，这次查库可省） |
| **S2i-3 · 判定表 + 三条棘轮** | `locks` ×3 判定 `REAL_GAP` → `RESOLVED`（判定表 115 条不变）⇒ 棘轮 **`REAL_GAP_MAX` 3 → 0**（兑现批 S2h 的「将来修了必须降到 0」）· `CANDIDATE_MAX` 112 → **109** · `VERDICT_BASELINE=115`（只增）⇒ 候选表 ⇄ 判定表**仍同步**（候选 109 · 判定 115） |
| **S2i-4 · 测试** | `tests/api/v1/test_locks_guard_s2i.py` **新**（6 例 · `strict_client` 真授权行）：未授权 acquire/renew/release ⇒ 404 · 与「不存在」**逐字同形**（同 id 跑两次比对 `code`/`message`）· **正向对照**（有权 ⇒ **不是** 404 ⇒ 解药「永远拒绝」）· **委派 spy** 证明三个端点**都**接了守卫（`calls == [record_type] * 3`）⇒ 新增 `tests/lock_seed.py`（守卫下**随机 id 一律 404** ⇒ 种子收敛到一处）· S2 规格 **106 → 109** |
| **QA** | **车道逐条**：默认 **7341 passed**（↑14）· pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 5 条**全 EXIT=0** · 闸门 **9 道全 EXIT=0** · **变异自证 2 处全红**（零生产源码改动）· 前端 typecheck/lint/vitest 全 EXIT=0（**136 files / 1208 tests**）· 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-10-batch-s2i.md` |
| **文档** | CHANGELOG 批 S2i 条目 · ADR-0048 修订 · 台账 **TODO-275 已闭**（正文搬进 `docs/archives/TODOS-closed.md`）· **TODO-271 的三条裁决已写进正文**（D1=A 加 4 列 · D2=乙 先算后填 · D3=甲 一起落 ⇒ **下一批 S2j**）· buglog **`bug-2336`** |
| **提交（⚠️ 未 push）** | `fix(backend)` = `89c88ef` + `docs(wolf)` |

**更早**：第 100 轮批 S2h = **TODO-129 闭**（判据表 115 条 + 同步闸 + 修 4 条真缺口）· 第 99 轮批 S2g = **TODO-273**（service 层盲区 · 守卫端点 186 → 212）· 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **TODO-275 已闭（批 S2i）** ⇒ ⇒ ⇒ **下一批 = 批 S2j = TODO-271**（裁决已拿到 ⇒ 可以动手）。

1. ⏭ **批 S2j —— TODO-271 `merkel_integral` 落库**（**裁决已定 · 无需再问**）：
   **D1 = A 加 4 列**（`merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`）
   · **D2 = 乙 先算后填**（服务端重算并比对 ⇒ 不一致 ⇒ **409**）
   · **D3 = 甲 一起落**（`psychro_results` + `cooling_tower_results` 各加 `atmosphere_source`）
   ⇒ 计划 `docs/superpowers/plans/2026-12-09-todo-271-merkel-integral.md`
   ⇒ 草稿在 `/tmp/s2j/`（迁移 `p10_016` + 回填脚本 + 2 个测试文件）
   ⇒ ⚠️ 加列 ⇒ 既有行 `record_hash` 全失效 ⇒ 必须 `backfill_record_hash` + 幂等回填脚本
   ⇒ ⇒ 列入 `docs/deploy-prerequisites.md` ⑦
   ⇒ ⚠️ 契约变更 ⇒ 滚 `openapi.json` / baseline / 前端 snapshot / `api.d.ts`
   ⇒ ⚠️ 4 个老测试文件**手填** `merkel_integral` ⇒ 要一起改
2. ⏭ **批 S2k（前端）**：`MerkelPage`「存为结果」流程 · `merkel_integral` **只读** ·
   MSW handler + `tests/mocks/handlers.test.ts` **精确等式清单** ⇒ 页面测试 + 浏览器回归。
3. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
4. ⏭ **TODO-128**（全量 `strict_client`）· **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」）·
   **T-08 / B-5**（大改 · 须先写计划）· **T-02**（未裁决）· **P10-D 压测** · **TODO-259**（cerebrum 清退）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（⚠️ **实测 10 个 commit** 待 push ⇒ ⇒ ⇒ **动手前先量**）。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`5b67198f`**（批 S2d docs）⇒ ⇒ ⇒ **待 push = 10 个**。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈21 分钟）必须带这个参数。
- ⚠️ **判后台任务死活别用 `pgrep -f "<脚本名>"`** ⇒ ⇒ ⇒ **会自匹配**（等待循环的命令行里就含那个名字）⇒ ⇒ ⇒ **永远等不到** ⇒ ⇒ ⇒ 用 **`pgrep -af`** 看真实进程，或直接盯日志里的 `ALL-DONE`。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。⚠️ **后台任务被上下文压缩杀掉** ⇒ ⇒ ⇒ 长车道**串成一条脚本**跑，别散成多个后台任务。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**（批 S2i 用**委派 spy**：照常执行原守卫、只记录调用 ⇒ 语义零削弱）。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **工具输出是「信号」不是「结论」** ⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ **判据必须独立成表** + **同步闸** + **方向各异的棘轮**（判定只增 / 真缺口只减 / 候选只减）。
- ⚠️ **断言形状因端点而异** ⇒ ⇒ ⇒ 「无权 ⇒ 404」/「无权 ⇒ 空列表」/「失败项」**不能塞进同一套矩阵** ⇒ ⇒ ⇒ 过滤型列表走 `LEDGER_ONLY_ENDPOINTS` 台账。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它（⚠️ 但 `UserProjectService.check_user_project_access` **没有**这个 bypass ⇒ 那类端点**可以**用 SYSTEM_ADMIN 过角色闸）。
- ⚠️ **「归属判定」与「准入判定」是两回事** ⇒ ⇒ ⇒ ADR-0048 §① 原来把两者混为一谈 ⇒ ⇒ ⇒ 批 S2i 已拆开（归属纯 Redis / 准入查库一次）。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
