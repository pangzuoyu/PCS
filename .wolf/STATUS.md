# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **100** 轮 · **批 S2h**
> = **TODO-129 闭**：`role_only`/`none` 候选**逐个判定** ⇒ 建**判据表**（115 条判定）
> + **同步闸**（候选 112 ⇄ 判定 115 不一致 ⇒ 非零退出）⇒ ⇒ ⇒ **修 4 条真缺口**
> ⇒ ⇒ ⇒ `locks` ×3 与 ADR-0048 冲突 ⇒ ⇒ ⇒ **只登记 `TODO-275`** ⇒ 守卫端点 **212 → 217**）
> ⇒ 台账还开 **56** 条 · 已关闭 **193** 条 · ⚠️ **待 push = 8 个 commit**（批 S2e 两个 + 批 S2f 两个 + 批 S2g 两个 + 批 S2h 两个；⚠️ 批 S2d 及以前**已 push** ⇒ `origin/main` = `5b67198f`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 100 轮 · 批 S2h · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2h-1 · 判据表 + 同步闸** | `pcs-backend/scripts/guard_candidate_verdicts.py`（**115** 条判定 · 六个码：`NO_GUARD_NEEDED` 98 · `GUARD_IN_SERVICE` 6 · `REAL_GAP` 3 · `FILTERED_LIST` 3 · `DELIBERATE_RELAXED` 2 · `RESOLVED` 3）+ `scripts/audit_guard_candidates.py`（**候选 ⇄ 判定必须一致** ⇒ 不一致 ⇒ **非零退出** ⇒ 新端点**不会静默漏判**）⇒ ⇒ ⇒ **候选 ≠ 真缺口**这件事**落成了工具**，不再靠人脑 |
| **S2h-2 · 修 4 条真缺口** | ① `POST /restriction/calculate`（此前**一个闸都没有** ⇒ 匿名 POST 可落库）⇒ 补角色闸 + 项目守卫 ⇒ 无权 **404** `Project not found: {id}` ② `GET /projects/{id}/imports/excel/template` ⇒ 守卫**前置**到 `_load_project` **之前** ⇒ 无权 **404** ③ `POST /equip-lib/settle` ⇒ 新增 `_guard_source_equipment` ⇒ 非法 id / 行不存在 / 无权 ⇒ **同一句** `EquipmentList not found: {id}`（**逐字同形** ⇒ 枚举不出来）④ `GET /imports/expired` ⇒ 改**按项目过滤**（新 `authorized_project_ids`）⇒ **不是** 404 守卫 ⇒ 进 `LEDGER_ONLY_ENDPOINTS` 台账 |
| **S2h-3 · 审计工具第 7 条盲区** | `AUTHZ_GUARDS += check_user_project_access`（**服务层 classmethod** ⇒ 批 S2g 的「形状二」**只认** `Cls(...).m()` ⇒ 看不见）⇒ 守卫端点 **212 → 214** ⇒ 那 2 条此前**从没有过任何断言** ⇒ 进 **S2 矩阵**（`tests/guard_matrix_s2h_specs.py`）⇒ 守卫端点总计 **212 → 217** |
| **S2h-4 · 三条方向各异的棘轮** | `VERDICT_BASELINE=115`（**只增**）· `REAL_GAP_MAX=3`（**只减** · 恰好 = `locks` ×3 ⇒ 将来修了**必须降到 0**）· `CANDIDATE_MAX=115`（**只减**）|
| **S2h-5 · 只登记不动手** | `locks` ×3（`acquire`/`renew`/`release`）**不查记录的项目归属** ⇒ 能锁**别人项目**的记录 ⇒ ⇒ ⇒ **与 ADR-0048「锁判定不查库」冲突** ⇒ ⇒ ⇒ 新登记 **`TODO-275`**（候选：甲 加守卫 / 乙 改 ADR / 丙 不动 + 文档说清）|
| **QA** | **车道逐条**：默认 **7327 passed** · pcs_test / PG / E2E / 视觉 见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-09-batch-s2h.md` · 闸门 8 道 · **变异自证 5 处全红** · 前端 typecheck/lint/vitest 全 EXIT=0（**136 files / 1208 tests**）|
| **文档** | CHANGELOG 批 S2h 条目 · 解法文档 `docs/solutions/testing-issues/candidate-gap-is-not-a-real-gap.md` · 台账 **TODO-129 已闭**（正文搬进 `docs/archives/TODOS-closed.md`）· **新登记 `TODO-275`** · buglog **`bug-2331`~`bug-2335`** |
| **提交（⚠️ 未 push）** | `fix(backend)` + `docs(wolf)` 两个 commit |

**更早**：第 99 轮批 S2g = **TODO-273**（service 层盲区 · 守卫端点 186 → 212）· 第 98 轮批 S2f = **TODO-272**（`cv` 缺省 ⇒ 422 而非 500）+ 同族普查 · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **TODO-129 已闭（批 S2h）** ⇒ ⇒ ⇒ 余下的**都是「要人拍」**的 ⇒ ⇒ ⇒ **下一轮先问**。

1. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须用户批准）：**计划已写** `docs/superpowers/plans/2026-12-09-todo-271-merkel-integral.md` ⇒ 三个裁决点 **D1**（落库形态 A 加 4 列 / B 塞 `input_json` / C 不落库）· **D2**（手填路径 甲 禁用手填 / 乙 先算后填 / 丙 都留）· **D3**（`atmosphere_source` 一起落 甲 / 乙 不落）⇒ ⇒ ⇒ **未获批准前不得改实现**。
2. ⏭ **TODO-275**（`locks` ×3 的归属裁决 · 甲/乙/丙）⇒ ⇒ ⇒ 与 ADR-0048 二选一 ⇒ ⇒ ⇒ **裁决后 `REAL_GAP_MAX` 降到 0**。
3. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
4. ⏭ **TODO-128**（全量 `strict_client`）· **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」）· **T-08 / B-5**（大改 · 须先写计划）· **T-02**（未裁决）· **P10-D 压测** · **TODO-259**（cerebrum 清退）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（⚠️ **实测 8 个 commit** 待 push ⇒ ⇒ ⇒ **动手前先量**）。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`5b67198f`**（批 S2d docs）⇒ ⇒ ⇒ **待 push = 8 个**。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根 ⇒ 根目录跑会 file-not-found）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈21 分钟）必须带这个参数。⚠️ **别用 `ps` 判后台任务死活** ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ 计数恒 0 ⇒ **假「没跑」** ⇒ 用 **`pgrep -af`**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。⚠️ **后台任务被上下文压缩杀掉**（进程没了但 output 仍 0 字节）⇒ ⇒ ⇒ 长车道**串成一条脚本**跑，别散成多个后台任务。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ 修盲区时要问「有没有**反向用例**钉住它」⇒ ⇒ ⇒ 批 S2g 的 M2 抓到「**常量摆设**」⇒ ⇒ ⇒ 批 S2h 的 M5 钉住「**服务层 classmethod 谓词**」这条盲区。
- ⚠️ **工具输出是「信号」不是「结论」** ⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ **判据必须独立成表** + **同步闸** + **方向各异的棘轮**（判定只增 / 真缺口只减 / 候选只减）。
- ⚠️ **断言形状因端点而异** ⇒ ⇒ ⇒ 「无权 ⇒ 404」/「无权 ⇒ 空列表」/「失败项」**不能塞进同一套矩阵** ⇒ ⇒ ⇒ 过滤型列表走 `LEDGER_ONLY_ENDPOINTS` 台账。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它（⚠️ 但 `UserProjectService.check_user_project_access` **没有**这个 bypass ⇒ 那类端点**可以**用 SYSTEM_ADMIN 过角色闸）。
- ⚠️ **真缺口撞上「已裁定的架构形状」⇒ 只登记不动手** ⇒ ⇒ ⇒ 否则**架构裁决**被偷偷变成**实现细节**（批 S2h · `locks` ×3 ⇒ `TODO-275`）。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
