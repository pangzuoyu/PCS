# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 73 轮：
> **TODO 清理批 9** —— 并发用例真 PG 车道 + 序号自清理 + **ruff 312 红全清**）
> ⇒ 台账还开 **48 条** · **未 push**（`e9bd1114` 起）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 73 轮 · 2026-12-06 · **未 push**）—— **TODO 清理批 9**（后端批 · 闭合 TODO-032）

| 任务 | 落地 |
|---|---|
| **① 并发用例 ⇒ 真 PG 车道** | `tests/services/equip_list/test_sync_service_concurrent_pg.py`（新文件）· 原用例用 `db_engine`/`db_session`（**任何车道里都是 SQLite**）⇒ 结构上跑不了 `pg_advisory_xact_lock` ⇒ ⇒ 自建 session 对（`get_async_session_factory()` ⇒ asyncpg ⇒ **两个独立连接**）+ setup 行写进**真 PG**（SQLite 里的行 PG 看不见）⇒ ⇒ 清理按 `workspaces` ↔ `projects` **互相引用**的 FK 顺序（先摘 `project_id` 再删 project）⇒ ⇒ 归 `pcs_test` 车道 |
| **② 「断言 ≠ 机制被证明」** | ⚠️ **变异实测**：端到端那条（两路并发 `sync_from_source` ⇒ 同 tag 只有 1 行 + 状态 `E`）对「锁没了」**不敏感**（no-op 锁照样绿 ⇒ 两路 SELECT 的交错由事件循环决定）⇒ ⇒ 补一条**直接**证明机制的用例（连接 A 显式持锁不提交 ⇒ 断言 B **被挡住** + `pg_locks` 有 `granted=false` ⇒ A 提交后 B 立刻拿到）⇒ ⇒ 变异实测**红** ⇒ ⇒ 端到端那条的 docstring **如实标注**「不敏感」 |
| **③ `template_version_seq` 自清理** | 它是**全局** `max+1` ⇒ 不删行就**永久**推高 ⇒ 用例 finally 删自己建的行（先 `template_files` 后 `config_assets`）+ 断言**全局 max 回到原值**（变异实测红：`assert 8 == (8+1)`）|
| **④ 跨 event loop 的引擎** | `get_async_session_factory()` 是模块级单例 ⇒ 引擎活过创建它的 loop ⇒ asyncpg 报「Future attached to a different loop」⇒ 加 autouse `dispose_engines_async` 夹具 |
| **⑤ ruff 312 红全清** | `uv run ruff check app tests` ⇒ **All checks passed!** ⇒ 根因：**E501 按显示宽度算**（CJK 2 列 ⇒ `len()`/`awk length` 都骗人）· docstring 里的 **Markdown 表格没法折行** ⇒ 统一改 bullet · 顺带 UP041（`asyncio.TimeoutError` ⇒ `TimeoutError`）|
| **闸门（车道逐条列名）** | 默认 **6384 passed / 200 skipped / 8 deselected / 1 xfailed**（749 s）· **pcs_test 101 passed / 0 skipped** · PG **53 passed** · E2E **40 passed** · 视觉 **4 passed** · SAST / 镜像漏洞 / 告警规则 / 裸字段 / 模块依赖 / 文档闸 / 台账闸 全 RC=0 · ⚠️ **OpenAPI baseline 有 1 处漂移**（equipment-list 的 description 因表格改 bullet）⇒ 已按闸门规则**滚动更新** baseline ⇒ `--check-baseline` RC=0 |

**更早**：第 72 轮 = **TODO 清理批 8**（真库车道 `pcs_test`）· 第 71 轮 = **TODO-119** · 第 70 轮 = **TODO-045** · 第 69 轮 = **TODO-229** · 第 68 轮 = **TODO-227** · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 10**（还开 **48** 条）⚠️ **「🟢 小修」清单实测不准** ⇒ ⇒ ⇒
   **动手前先量**（连续三轮教训：TODO-045 写「4 处」实测 8 处；TODO-032 写「4 文件」实测 27~32 个）：
   - **TODO-035**（物流校验 22 条）⇒ ⚠️ **扩展点不存在**（`conflict_resolver.py` **0 个 `def check_`**）
     ⇒ ⇒ ⇒ **动手前必须先裁决扩展点形态** ⇒ ⇒ ⇒ **交人裁**；
   - **TODO-034**（Excel 模板版本）⇒ **功能**（新字段 + 校验 + 错误码）⇒ ⇒ ⇒ 不是小修；
   - **TODO-014**（设备「同步中」标记）⇒ ⚠️ **前端拿不到判定的第二个事实** ⇒ ⇒ ⇒ **先要后端加派生字段**
     ⇒ ⇒ ⇒ **后端契约变更** ⇒ ⇒ ⇒ 不是小修；
   - **TODO-100** ⇒ **下一轮 ce-code-review 的 scope 指令**
     ⇒ ⚠️ 实测：2026-11-02 之后的 **5 份评审报告都没覆盖**那三项 ⇒ ⇒ ⇒ **触发条件从未兑现**；
   - ✅ **已闭**：TODO-045（第 70 轮）· **TODO-119**（第 71 轮）· **TODO-032**（第 72 + 73 轮 · **全闭**）。
2. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ 给 Version 加锁修不了）
   ⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ 可能死锁 ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. **推送**：`e9bd1114` 起**未 push**（以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ 需**用户授权**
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
