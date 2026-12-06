# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 74 轮：
> **QA 遗留清理** —— 5 处 docstring raw 化 + dev 的 **mock 会话可刷新恢复**）
> ⇒ 台账还开 **51 条** · ⚠️ 本批**未 push**（等授权）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 74 轮 · 2026-12-06 · ⚠️ **未 push**）—— **QA 遗留清理**（后端 docstring + 前端会话恢复）

| 任务 | 落地 |
|---|---|
| **① docstring `SyntaxWarning`** | QA 报告只列 **2 处** ⇒ ⇒ ⇒ **实测 5 处**（全量复扫 `app/`+`tests/`+`scripts/`）⇒ ⇒ ⇒ 全部改 `r"""`（内容与语义一字未改）⇒ ⇒ ⇒ 复扫 remaining = **0** · ruff `All checks passed!` · commit `ed1d21e` · bug-2284 |
| **② mock 会话刷新恢复** | 症状：整页刷新后 `/sim/streams`、`/deliverables/progress` 弹回 `/login`（**不报错不红** ⇒ bug-2132 当年「e2e 改走菜单点击」= **绕开**了症状）⇒ ⇒ ⇒ 做法：另存**不是凭据**的标记（mock 通道存**用户名**，`sessionStorage`）⇒ `RequireAuth` 无 token 时**同步**读标记并在 mock 通道恢复（重打 `mock-login` + `/auth/me`）⇒ 新增 `src/mocks/mode.ts::isMockMode()`（`main.tsx` 与 `RequireAuth` **共用同一判据**）⇒ `clearSession()`（登出/401）**必须**连标记一起清 ⇒ ⇒ ⇒ commit `62045c1` · bug-2285 · 解法文档 `docs/solutions/frontend-issues/in-memory-token-session-cannot-survive-reload.md` |
| **③ 新增测试 8 例** | `tests/store/mock_session.test.ts`（5：只存用户名 / 往返 / 清 / **`clearSession` 必清标记** / 存储抛异常不炸）+ `tests/components/require_auth.test.tsx`（3：有标记⇒恢复 / 无标记⇒弹登录页 / 失败⇒清标记且**只试一次**）|
| **闸门（车道逐条列名）** | 默认 **6384 passed / 200 skipped / 8 deselected / 1 xfailed**（749 s）· **pcs_test 101 passed / 0 skipped**（27.8 s）· PG **53 passed**（54.3 s）· E2E **40 passed**（18.5 s）· 视觉 **4 passed**（5.2 s）· 前端 typecheck clean · lint RC=0 · **vitest 1181 passed**（134 文件）· Playwright mock **23 passed** · **真后端 9 passed**（首轮 3/9 ⇒ 根因 `pcs_pgtest` 缺流程级种子 ⇒ 灌 `seed_e2e_flows.py` 后 9/9 绿）· SAST RC=0 · 裸字段 RC=0 · **OpenAPI `--check-baseline` RC=0（无漂移）** · 文档闸 + 台账闸 RC=0 · ⚠️ **PG 与 E2E 顺序跑**（互斥 ⇒ 同一库 DDL 锁）⇒ 中间撞到「**残留 `serve_e2e_backend.sh` 持 `flock`**」⇒ 停掉后复跑才过 |

**更早**：第 73 轮 = **TODO 清理批 9**（并发用例真 PG 车道 + 序号自清理 + ruff 312 红全清 · ✅ 已 push）· 第 72 轮 = **TODO 清理批 8**（真库车道 `pcs_test`）· 第 71 轮 = **TODO-119** · 第 70 轮 = **TODO-045** · 第 69 轮 = **TODO-229** · 第 68 轮 = **TODO-227** · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 10**（还开 **51** 条）⚠️ **「🟢 小修」清单实测不准** ⇒ ⇒ ⇒
   **动手前先量**（连续三轮教训：TODO-045 写「4 处」实测 8 处；TODO-032 写「4 文件」实测 27~32 个）：
   - **TODO-035**（物流校验 22 条）⇒ ⚠️ **扩展点不存在**（`conflict_resolver.py` **0 个 `def check_`**）
     ⇒ ⇒ ⇒ **动手前必须先裁决扩展点形态** ⇒ ⇒ ⇒ **交人裁**；
   - **TODO-034**（Excel 模板版本）⇒ **功能**（新字段 + 校验 + 错误码）⇒ ⇒ ⇒ 不是小修；
   - **TODO-014**（设备「同步中」标记）⇒ ⚠️ **前端拿不到判定的第二个事实** ⇒ ⇒ ⇒ **先要后端加派生字段**
     ⇒ ⇒ ⇒ **后端契约变更** ⇒ ⇒ ⇒ 不是小修；
   - **TODO-100** ⇒ **下一轮 ce-code-review 的 scope 指令**
     ⇒ ⚠️ 实测：2026-11-02 之后的 **5 份评审报告都没覆盖**那三项 ⇒ ⇒ ⇒ **触发条件从未兑现**；
   - ✅ **已闭**：TODO-045（第 70 轮）· **TODO-119**（第 71 轮）· **TODO-032**（第 72 + 73 轮 · **全闭**）。
   - **TODO-235**（🟠 · 第 74 轮登记）：真后端 Playwright 车道**种子手工灌**
     ⇒ 没有「起库→迁移→灌种子→起后端」单入口 ⇒ 每个重建过 `pcs_pgtest` 的人都要重新发现；
   - **TODO-236**（🟡 · 第 74 轮登记）：真后端通道**强制 mock 登录** ⇒ **真实 LDAP 登录路径无端到端覆盖**；
   - **TODO-237**（🟡 · 第 74 轮登记）：车道锁「残留进程占锁」只做人工规避 ⇒ 报错不告诉你是谁。
2. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ 给 Version 加锁修不了）
   ⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ 可能死锁 ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. ⚠️ **推送**：批 9 已 push（`de65e6ac` + `e5819cf8`）⇒ **第 74 轮（`ed1d21e` + `62045c1`）未 push** ⇒ **需用户授权**才推
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **四条车道**（**每条都得单独跑**，`pg`/`e2e`/`pcs_test` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）。
- ⚠️ **守卫必须自带可达性** ⇒ `skipif` 只保证「不误伤」，**不保证「会跑」** ⇒ ⇒ 判据只看**库名** ⇒ ⇒
  **改库名就能激活一批用例**（比改 N 个文件便宜两个数量级）。
- ⚠️ **断言 ≠ 机制被证明** ⇒ ⇒ ⇒ 端到端并发断言可能**对缺陷不敏感**（交错由事件循环决定）
  ⇒ ⇒ ⇒ 必须另有一条**直接**证明机制的用例（持锁 + 断言被挡 + `pg_locks` 佐证）⇒ ⇒ ⇒ 且**变异要跑对文件**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**。
- ⚠️ **E501 按显示宽度算**（CJK 2 列）⇒ ⇒ ⇒ `len()` / `awk length` **都骗人** ⇒ ⇒ ⇒ 只信 `ruff check`。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死**
  （`receive_json()` 无超时）⇒ 先查 `dbsize`（=0 就不用管）
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
  ⇒ ⚠️ **`rtk proxy ps`**：rtk 会折叠 `ps` 输出 ⇒ 判「进程还在不在」要用 `rtk proxy ps -ef`
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **新测试文件不许自建 ASGI client**（strict_client 棘轮）⇒ 先看 conftest 有没有 `client` / `strict_client`
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（`from … import` ⇒ spy 源模块是 no-op ⇒ **恒绿** ⇒ 假闸门 · bug-2131）
- ⚠️ **「报告/清单里写了 N 处」不是事实** ⇒ ⇒ ⇒ 缺陷清单**必须自己复扫**（本轮 QA 写 2 处 ⇒ 实测 5 处）
- ⚠️ **前端会话只存内存（刻意）** ⇒ ⇒ ⇒ 刷新掉登录是**设计**不是缺陷 ⇒ ⇒ ⇒ 要「免重登」只能存**不是凭据**的东西
  （本轮：mock 通道存**用户名** ⇒ 真后端通道 `isMockMode()` 为假 ⇒ **绝不恢复**）
