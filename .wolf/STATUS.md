# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **89** 轮 · **批 P** =
> **merkel 端点守卫用例真测**（台账 **TODO-128** 的一个实例））
> ⇒ 台账还开 **55** 条 · ✅ **批 I~M 已 push**（`origin/main` = `4c97f7ed`）· ⚠️ **批 N + 批 O + 批 P 均未 push**
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 89 轮 · 批 P · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **P-1 · TODO-128 实例**（merkel 端点守卫**恒绿**）| 批 N 的 `POST /api/v1/cool-tower/merkel` 5 条用例**全部**走**默认 `client`** ⇒ `tests/conftest.py` 的 `client` fixture 把 `UserProjectService.check_user_project_access` monkeypatch 成**永远 True** ⇒ ⇒ ⇒ **守卫断言是 no-op** ⇒ ⇒ ⇒ 该端点守卫**从未被测到**。**实测**：把守卫调用整段删掉，**旧文件 5/5 全绿**。处置：3 条端点用例换 `strict_client` + `grant_project`（种子 **ORM 直造**，不经 `client`）+ 新增**无权 ⇒ 404**（`code=HTTP_404` + `message="Project not found: {pid}"` ⇒ 与「不存在」**逐字同形**）+ 新增**正向对照（有权 ⇒ 200**）⇒ token 带 `user_id` claim（否则 `current_actor` 按 `uuid5(sub)` 派生 ⇒ 对不上授权行）。**零生产代码改动**（守卫代码本来就对 ⇒ 缺陷**只在测试**）|
| **P-2 · 棘轮** | `conftest.py::AUDITED_PROJECT_SCOPED_ENDPOINTS` 加 `/api/v1/cool-tower/merkel` ⇒ 下限 **14→15**；`STRICT_CLIENT_TEST_MIN` **214→219**。⚠️ 棘轮只扫**测试函数体里的 URL 字面量** ⇒ 用模块级常量**扫不到** ⇒ 必须**内联字面量** |
| **P-3 · 变异自证** | 2 处**实测全红**：守卫「**永远拒绝**」⇒ **正向对照 + 3 条授权用例红**（4 红）· **删掉守卫调用** ⇒ **404 用例红**（1 红）⇒ ⇒ ⇒ 只测「无权 ⇒ 404」**不够**（永远拒绝也能过）⇒ 必须配**正向对照** |
| **闸门（车道逐条列名）** | 默认 **6845 passed**（205 skipped · 8 deselected · 1 xfailed · 828 s · 批 O 6843 ⇒ **+2**）· **pcs_test 103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1198 passed**（135 files ⇒ **±0** · 本批零前端改动）· ruff 0 · SAST 未处置高危 0 · 裸字段 **71 ≤ 71** · `--check-baseline` **无漂移** · 迁移幂等 **0 violations / 153** · 文档闸 + 台账闸 RC=0（**还开 55 / 已闭 188 / 归档 165**）· 告警规则 RC=0 · 镜像扫描 RC=0（应用层未处置 0）· **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_014`（本批**零迁移**）|
| **文档** | 新解法 `docs/solutions/testing-issues/new-endpoint-must-be-born-with-strict-client.md`（含「守卫永远拒绝 ⇒ 旧文件 5/5 全绿」的实测证据）· `CHANGELOG.md` 批 P 条目（**对外可见变化 = 无**）· 计划 `docs/superpowers/plans/2026-12-08-batch-p-merkel-guard.md` §执行结果 · 台账 **TODO-128** 实例改写为「已修」（**TODO-128 本身仍开着**）+ **新开 TODO-269** · QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-p.md`（本地 · gitignore）|
| **提交（未 push）** | `cc6b3f68` test(backend) · 待发 docs(batch-p) · 待发 docs(wolf · buglog `bug-2321` + STATUS）⇒ ⚠️ **`origin/main` 仍是 `4c97f7ed`（批 M）** ⇒ 三批共 **9 个 commit** 待授权 |

**更早**：第 88 轮批 O = **TODO-268**（psychro 饱和水含量接项目 BEDD 基准）· 第 87 轮批 N = **TODO-265/266/267** · 第 86 轮批 M = **TODO-264**（写入时钉死基准 · 迁移 `p10_014`）· 第 85 轮批 L = **TODO-260~263** · 第 84 轮批 K · 第 83 轮批 J · 第 82 轮批 I · 第 81 轮批 H · 第 80 轮批 G · 第 79 轮批 F · 第 78 轮批 E · 第 77 轮批 D · 第 76 轮批 C · 第 75 轮批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 N + 批 O + 批 P 的 push**（⚠️ **三批共 9 个 commit 未 push** ⇒ `origin/main` 仍 `4c97f7ed`）⇒ ⇒ ⇒ 需用户授权。
2. ⏭ **TODO-269 待用户裁决**（「计算端点**钉不钉基准**」＝ 产品语义）⇒ 实测：`psychro_results` **没有** `atmosphere_pa` 列，且**落库路径前端零调用方**（MSW 无 `POST /psychro/results` handler）⇒ ⇒ ⇒ **现在钉 = 给没人走的路加迁移 ⇒ 收益 0** ⇒ ⇒ ⇒ 要改**须先写计划 + 用户批准**（三候选 A/B/C 已列在台账里）。
3. ⏭ **TODO-128 本身仍开着** —— 本批只销掉 **merkel 一个实例** ⇒ ⇒ ⇒ 其余端点**仍未审** ⇒ ⇒ ⇒ **改端点时必须一出生就用 `strict_client`**（否则守卫**从未被测到**）。
4. ⏭ **批 K 的 5 条残余**仍在（K-4 是 **WARN ⇒ 不拦入库**（要拦须另裁）· K-2 只做了交付物进度页 · K-6 「手动 rev 有效序列」**无运行时校验** · PG 车道有一条时序敏感 ws 用例 ⇒ 车道**顺序**跑）。
5. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ **旧裁决未被推翻** ⇒ 要改**须先写计划**。
6. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
7. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
8. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**。
9. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
10. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
11. ⏭ **merkel 端点接前端**（批 N 只给 API ⇒ 冷却塔结果页**仍不调用**它 ⇒ `merkel_integral` 仍是客户端填的值）⇒ 属**独立批次**（前端接线 + 落库口径）。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **PG 车道有一条时序敏感的 ws 用例** ⇒ **别与默认车道并发解读 PG 读数**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（批 M 重跑过一次；批 N 首跑 1 failed = docs 闸门当时还红 ⇒ 修完**全量重跑**）。
  ⚠️ **后台跑测试要用 `run_in_background` 且别接 `| tail`**（管道缓冲 ⇒ 输出文件到结束才落盘；看着像「死了」）。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；
  `check_openapi_payload_coverage.py` 同理（仓库根 ⇒ `ModuleNotFoundError: app`）⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
  ⚠️ **`alembic` 走 `uv run python` ⇒ 裸 `python3` 会缺 `psycopg`**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（批 N/O 各加了 import ⇒ docs 闸门红 ⇒ 重生成才绿）。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实（批 L：6 ⇒ 实测 16；批 M：四个模块写死 ⇒ 实测**只一处**；批 N：一条 TODO 里**两件不同的事**；批 O：**纯计算端点不落库 ⇒ 写路径扫描扫不到**；批 P：守卫**代码存在**≠守卫**被测到**）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
