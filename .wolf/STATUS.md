# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 71 轮：
> **TODO-119 闭合** —— 加锁读统一到 `app/db/locking.py`
> ⇒ 台账还开 **49 条** · **未 push**（`e9bd1114` 起）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 71 轮 · 2026-12-06 · **未 push**）—— **TODO-119 闭合**（后端批）

| 任务 | 落地 |
|---|---|
| **实测（先量后做）** | 条目写「加锁读只泛化了物流一种记录型表」⇒ 实测 `app/` 里 `with_for_update()` 共 **4 处 / 5 个调用点**（**已漂移**）⇒ ⇒ ⇒ **其中 2 处正在违反一条站着的铁律**（C-1 / bug-2122 · `cerebrum.md:478`：「凡 `with_for_update()` 的 select 都必须带 `populate_existing=True`」——加锁读的目的就是读「锁住的那一行」）⇒ ⇒ ⇒ 那两处**今天无害**（没人预读过那两行 ⇒ identity map 里没旧副本）⇒ ⇒ ⇒ **但离 C-1 只差一次预读** ⇒ ⇒ ⇒ ⇒ C-1 的后果 = 「行锁形同虚设 ⇒ 并发两次都成功」⇒ **静默、只在并发下现形** ⇒ ⇒ ⇒ ⇒ 且 `next_value` 是**读-改-写**（`current_value += 1`）⇒ 陈旧读 ⇒ **增量丢一次** ⇒ 并发取号**重号** |
| **根因（不是「那 2 处写错了」）** | **分叉本身** —— 同一机制 4 处各写各的 ⇒ 铁律**全靠人记住** ⇒ 实测准确率 **2/4** ⇒ 而抄错的那份在 diff 里**看着完全正常** ⇒ ⇒ ⇒ **没有任何东西会红** ⇒ ⚠️ 铁律**早就是 bug-2122 的修复点、已写进 cerebrum** ⇒ ⇒ ⇒ ⇒ **写进文档 ≠ 有护栏** |
| **修法（三件一起）** | ① **共用核心** `app/db/locking.py::apply_row_lock(stmt)` ⇒ `with_for_update()` 与 `populate_existing=True` **绑死** ⇒ ⚠️ **无**「只加锁不 populate」开关 ⇒ **语句级**（进语句/出语句 ⇒ 访问检查仍**早于**加锁）⇒ 零 `app.*` import ⇒ **不新增分层边** ② ⚠️ **机制与条件分离**（用户 2026-12-06 裁决）⇒ 核心只管「**怎么锁**」⇒ 各站点保留「**锁哪一行**」（单 PK / mapper 派生 PK / **复合 WHERE**）⇒ **差异在条件不在机制** ③ ⚠️ **静态棘轮**（最关键）`tests/architecture/test_no_hand_rolled_for_update.py` ⇒ `app/` 里**唯一**能写 `with_for_update()` 的地方是核心 ⇒ 手写一条 ⇒ **立刻红**（含裸 SQL `text("... FOR UPDATE")`）|
| **4 处全部迁移** | 站点 1/2 保留既有 builder（现有守卫**不用改**继续有效）· 站点 3/4 **抽具名 builder**（`build_version_for_update_stmt` / `build_sequence_for_update_stmt`）⇒ `cerebrum.md:1016` 要求方言级断言打**生产语句** ⇒ ⇒ ⇒ ⇒ **顺带补上 `populate_existing`**（站点 3/4）|
| **守卫 24 例** | 核心单元 7 · 棘轮 7（含 4 条负控 + 2 条「别误伤」）· 站点 3 的 4（含**陈旧读行为**）· 站点 4 的 6（含复合 WHERE + 接线 ×2）· 站点 2 **补** 1 条 `populate_existing` ⇒ **变异验证 6 处实测全红**（核心去 populate **8 红** · 核心去 for_update **8 红** · 站点 3 绕过 **3 红** · 站点 4 绕过 **4 红** · `app/` 手写 ⇒ 棘轮红 · 站点 2 去 populate **2 红**）|
| **闸门** | 默认车道 **6409 passed**（+25 ⇒ 恰等于新增守卫数 · 13m16s）· PG **53 passed / 0 skipped** · E2E **40 passed / 0 skipped** · 视觉 **4 passed** · 前端 typecheck/lint clean · **132 files / 1173 passed**（前端零改动）· ruff 本批文件 clean · SAST 未处置 = 0 · OpenAPI 裸字段 EXIT=0 · A-08 `--check-baseline` **无漂移**（本批不改契约 ⇒ 不重生成 baseline）· 模块依赖图已重生成 + `--check` exit 0 · 文档闸 / 台账闸 exit 0（**49 开 / 159 闭**）· **浏览器回归**：login 200 · 仪表盘渲染 · `/deliverables/progress` 与 `/sim/streams` 可达 · 控制台 **0 error** · **216 请求全 2xx/3xx** |

**更早**：第 70 轮 = **TODO-045**（`dataIndex` 闸：边界关闭 + 覆盖面补齐）· 第 69 轮 = **TODO-229**（422 契约对齐运行时）· 第 68 轮 = **TODO-227**（`seed_e2e_flows --reset` ⇒ 共用核心）· 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 8**（还开 **49** 条）⚠️ **「🟢 小修」清单实测不准** ⇒ ⇒ ⇒
   **动手前先量**（连续两轮教训：TODO-045 写「4 处」实测 8 处；TODO-032 写「4 文件」实测 31 个）：
   - **TODO-032**（真库测试文件迁 SQLite fixture）⇒ **实测 31 个文件**用 `get_async_session_factory`
     ⇒ 其中 **29 个**的用例被 `skipif(pcs_test)` **永久跳过**（默认车道 **71 个 skipped**）
     ⇒ ⇒ ⇒ 真正的债是**那 71 个从不跑** ⇒ 迁移是**全目录工程**（不是 4 文件修补）；
   - **TODO-035**（物流校验 22 条）⇒ ⚠️ **扩展点不存在**（`conflict_resolver.py` **0 个 `def check_`**）
     ⇒ ⇒ ⇒ **动手前必须先裁决扩展点形态** ⇒ ⇒ ⇒ **交人裁**；
   - **TODO-034**（Excel 模板版本）⇒ **功能**（新字段 + 校验 + 错误码）⇒ ⇒ ⇒ 不是小修；
   - **TODO-014**（设备「同步中」标记）⇒ ⚠️ **前端拿不到判定的第二个事实** ⇒ ⇒ ⇒ **先要后端加派生字段**
     ⇒ ⇒ ⇒ **后端契约变更** ⇒ ⇒ ⇒ 不是小修；
   - **TODO-100** ⇒ **下一轮 ce-code-review 的 scope 指令**
     ⇒ ⚠️ 实测：2026-11-02 之后的 **5 份评审报告都没覆盖**那三项 ⇒ ⇒ ⇒ **触发条件从未兑现**；
   - ✅ **已闭**：TODO-045（第 70 轮）· **TODO-119**（本轮）。
2. ⏭ **本轮登记的 5 条新台账**（TODO-230~234）⇒ ⚠️ **TODO-230 是真缺陷**：
   `sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行（`api/v1/deliverables.py:341` 预读 · 该行**从不加锁**）
   ⇒ ⇒ ⇒ **给 Version 加锁修不了它** ⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ 可能死锁 ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. **推送**：`e9bd1114` 起**未 push**（以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ 需**用户授权**
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`
   （`cp pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json`）

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量**（TODO-045 写「4 处」实际 8 处；TODO-032 写「4 文件」实际 31 个）
  ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**。
- ⚠️ **cerebrum 的铁律也可能只写在文档里、没有任何护栏** ⇒ ⇒ ⇒ 「写对了」≠「有护栏」
  ⇒ ⇒ ⇒ ⇒ **凡是「必须成对出现」的写法 ⇒ 抽共用核心 + 静态棘轮**（本轮 TODO-119 的教训）。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ `docker compose --profile pg up -d` 会因 **openldap 镜像**拉不动整体失败
  ⇒ **只起 `postgres-pgtest` + `redis`**（`docker compose up -d postgres-pgtest redis`）
  ⇒ ⚠️ **Redis DB 9 的陈旧状态会让 PG 车道挂死**（`receive_json()` 无超时）⇒ 先查 `dbsize`（=0 就不用管）
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
  ⇒ ⚠️ **`rtk proxy ps`**：rtk 会折叠 `ps` 输出 ⇒ 判「进程还在不在」要用 `rtk proxy ps -ef`
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
  · 默认车道零连真 PG ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh` · **PG 与 E2E 车道互斥**
- ⚠️ **新测试文件不许自建 ASGI client**（strict_client 棘轮）⇒ 先看 conftest 有没有 `client` / `strict_client`
- ⚠️ **pre-commit hook 会自动跑 A-08 契约闸**（改了 openapi/schemas 就触发 ⇒ 会重新生成产物）
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（`from … import` ⇒ spy 源模块是 no-op ⇒ **恒绿** ⇒ 假闸门 · bug-2131）
