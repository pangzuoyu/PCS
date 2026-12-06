# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 72 轮：
> **TODO 清理批 8** —— 真库专属车道 `pcs_test` + 默认车道不再写开发库）
> ⇒ 台账还开 **49 条** · **未 push**（`e9bd1114` 起）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 72 轮 · 2026-12-06 · **未 push**）—— **TODO 清理批 8**（后端批）

| 任务 | 落地 |
|---|---|
| **实测（先量后做）** | TODO-032 条目写「真库测试文件迁 SQLite fixture · 4 文件」⇒ 实测 **27~32 个文件**用 `get_async_session_factory`；其中 **22 文件 / 50 个用例**带 `_ONLY_PCS_TEST` 守卫 ⇒ ⇒ ⇒ **在默认 / PG / E2E 三条车道都永远 skip** ⇒ ⇒ ⇒ **50 个用例从来没跑过**（守卫只**拦**不**放**）⇒ ⇒ ⇒ **真债不是「迁 fixture」，是「给它们一个能住的车道」** |
| **根因** | 守卫的判据只看**库名后缀** `pcs_test`，而仓里三条车道的库名是 `pcs` / `pcs_pgtest` / `pcs_pgtest` ⇒ ⇒ **没有一条车道命中** ⇒ ⇒ 且守卫只是 `skipif` ⇒ ⇒ pytest **无法选中**它们 ⇒ ⇒ 即使手工指 `DATABASE_URL` 也跑不起来 ⇒ ⇒ **「收集得到」≠「跑过」** |
| **修法（三件）** | ① **让库名去迁就守卫**：在 PG 实例（`:5433`）建库 **`pcs_test`**（判据只看库名 ⇒ 主机/端口无关 ⇒ **22 个文件一个字都不用改**）· 新 `pcs_test` marker ⇒ ⇒ 唯一入口 `bash scripts/pytest_pcs_test.sh`（复用 `pytest_pg.sh` 的三道 fail-closed 闸：实例在 · 收集>0 · **不许有 skip**）⇒ ⇒ 实测 **99 passed / 0 skipped**（连跑 3 次同结果 ⇒ 与数据无关）② **默认车道不再写开发库**：**23 个用例**裸调真 factory ⇒ 每次跑漏 2 行 `config_assets` 进开发库 `pcs` ⇒ ⇒ 全部加守卫 ⇒ ⇒ 实测整条默认车道（12 min）前后 `config_assets` **1276 → 1276**、`max(created_at)` 不变 ⇒ **零写入** ③ **判据一处真相源**：`tests/lane_guards.py::pcs_test_only(reason)` 把 **skipif 闸门 + `pcs_test` marker 绑死**（拆不开 ⇒ 「只拦不放」的形状回不来）⇒ ⇒ 22 份手抄判据 + 第 3 份（读 `os.environ` 的 `test_sync_service.py`）全部收敛 |
| **棘轮（3 条 AST 规则，各做变异验证）** | `tests/architecture/test_no_unguarded_real_db.py`：① 碰到真 factory 的用例**必须**有守卫（e2e marker 除外）② `_ONLY_PCS_TEST` **只能**来自 `pcs_test_only` ③ 凡用 `pcs_test` 做判据的 `skipif` **必须**引用共享判据 ⇒ ⇒ 三条各改坏一次 ⇒ 实测红 ⇒ 复原 ⇒ 3 passed |
| **round-trip 改成自建 scratch 库** | `tests/models/test_alembic_roundtrip.py` 过去直接跑在**环境库**上 ⇒ 结果**依赖库里有没有数据**（1 行 `piping_results` 就能撞 FK 弄红）⇒ ⇒ 现每次现建空库 `pcs_rt_<uuid>`（跑完即删）⇒ ⇒ **与数据无关** |
| **闸门（车道逐条列名）** | 默认 **6384 passed / 199 skipped / 8 deselected / 1 xfailed**（722s · 基线 6409/171 ⇒ Δ = −28 新跳过 + 3 新棘轮，**已对账**）· **pcs_test 99 passed / 0 skipped** · PG **53 passed** · E2E **40 passed** · 视觉 **4 passed** · SAST / 镜像漏洞 / 告警规则 / OpenAPI 裸字段 / 模块依赖 / 文档闸 / 台账闸 全 RC=0 · ⚠️ `ruff check app tests` **312 errors（批前批后**完全相同** ⇒ 既存红，非本批引入）|

**更早**：第 71 轮 = **TODO-119**（加锁读统一到 `app/db/locking.py`）· 第 70 轮 = **TODO-045** · 第 69 轮 = **TODO-229** · 第 68 轮 = **TODO-227** · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 9**（还开 **49** 条）⚠️ **「🟢 小修」清单实测不准** ⇒ ⇒ ⇒
   **动手前先量**（连续两轮教训：TODO-045 写「4 处」实测 8 处；TODO-032 写「4 文件」实测 27~32 个）：
   - **TODO-035**（物流校验 22 条）⇒ ⚠️ **扩展点不存在**（`conflict_resolver.py` **0 个 `def check_`**）
     ⇒ ⇒ ⇒ **动手前必须先裁决扩展点形态** ⇒ ⇒ ⇒ **交人裁**；
   - **TODO-034**（Excel 模板版本）⇒ **功能**（新字段 + 校验 + 错误码）⇒ ⇒ ⇒ 不是小修；
   - **TODO-014**（设备「同步中」标记）⇒ ⚠️ **前端拿不到判定的第二个事实** ⇒ ⇒ ⇒ **先要后端加派生字段**
     ⇒ ⇒ ⇒ **后端契约变更** ⇒ ⇒ ⇒ 不是小修；
   - **TODO-100** ⇒ **下一轮 ce-code-review 的 scope 指令**
     ⇒ ⚠️ 实测：2026-11-02 之后的 **5 份评审报告都没覆盖**那三项 ⇒ ⇒ ⇒ **触发条件从未兑现**；
   - ✅ **已闭**：TODO-045（第 70 轮）· **TODO-119**（第 71 轮）· **TODO-032 大部分**（第 72 轮 · 只剩 1 例）。
2. ⏭ **TODO-032 剩余 1 例**：`tests/services/equip_list/test_sync_service.py::test_sync_from_source_concurrent_same_tag_serializes`
   ⇒ 并发 advisory lock 用例 ⇒ 它的 `db_engine`/`db_session` 是 **SQLite** ⇒ ⇒ 结构上跑不了
   ⇒ ⇒ 需要**车道专用的真 PG session 对**（两个真连接 + 真 `pg_advisory_xact_lock`）⇒ ⇒ ⇒ 另批处理。
3. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ 给 Version 加锁修不了）
   ⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ 可能死锁 ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径 · TODO-226 应急联系人
6. **推送**：`e9bd1114` 起**未 push**（以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ 需**用户授权**
7. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **四条车道**（**每条都得单独跑**，`pg`/`e2e` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）。
- ⚠️ **守卫必须自带可达性** ⇒ `skipif` 只保证「不误伤」，**不保证「会跑」** ⇒ ⇒ 判据只看**库名** ⇒ ⇒
  **改库名就能激活一批用例**（比改 N 个文件便宜两个数量级）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死**
  （`receive_json()` 无超时）⇒ 先查 `dbsize`（=0 就不用管）
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
  ⇒ ⚠️ **`rtk proxy ps`**：rtk 会折叠 `ps` 输出 ⇒ 判「进程还在不在」要用 `rtk proxy ps -ef`
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **新测试文件不许自建 ASGI client**（strict_client 棘轮）⇒ 先看 conftest 有没有 `client` / `strict_client`
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（`from … import` ⇒ spy 源模块是 no-op ⇒ **恒绿** ⇒ 假闸门 · bug-2131）
