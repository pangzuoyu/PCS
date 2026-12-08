# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **90** 轮 · **批 Q** =
> **计算结果表写入时钉死基准大气压**（台账 **TODO-269** · 用户裁决 = 候选 B「钉」））
> ⇒ 台账还开 **55** 条 · 已关闭 **189** 条 · ⚠️ **批 Q 三个 commit 未 push**
> ⇒ ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 90 轮 · 批 Q · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **Q-1 · TODO-269 闭**（裁决 B「钉」）| 用户 2026-12-08 裁决 = **B 钉** · **两张表同批加列** · **钉的值取服务端**。落地：迁移 `alembic/versions/p10_015_calc_results_atmosphere_pa.py`（`down_revision = p10_014`）⇒ `psychro_results` + `cooling_tower_results` 同批加 `atmosphere_pa`（**Float · nullable** · **comment 与 ORM 逐字一致** · **不用 `op.Column`**）⇒ ORM `app/models/calc.py` 同步 ⇒ 写路径 `save_psychro_result` / `save_cool_tower_result` 调 `resolve_atmosphere_basis` **服务端钉死**（源 ∈ `PROJECT_BEDD` / `STANDARD` · **永不 REQUEST**）⇒ **客户端传值一律忽略**（请求体**不加**该字段 + 业务白名单里**没有**它 ⇒ 两道）⇒ **PATCH 不重钉**（溯源字段 create-only ⇒ 与 `coolprop_version` 同待遇）⇒ 响应回显 `atmosphere_pa` |
| **Q-2 · 回填** | `app/services/atmosphere.py::backfill_calc_results_atmosphere_pa` + 幂等脚本 `pcs-backend/scripts/backfill_calc_results_atmosphere_pa.py`（`--dry-run`）⇒ ⚠️ **一并 `backfill_record_hash`（两表全量）**（见 Q-4）⇒ 列入 `docs/deploy-prerequisites.md` ⑥（**上线前置**）|
| **Q-3 · 棘轮 23 例** | `tests/alembic/test_p10_015_calc_results_atmosphere_pa.py`（**11** · 含**运行时** `upgrade()`/`downgrade()` 断言 ⇒ 不存在的 API 当场炸）· `tests/services/test_calc_results_atmosphere_pa.py`（**12** · 钉 BEDD/标准 · 客户端传值被忽略 · PATCH 不重钉 · 响应回显 · 回填重算哈希 · 幂等）|
| **Q-4 · ⚠️ 本批真坑** | **加列 ⇒ 存量行 `record_hash` 全部过期**（`compute_record_hash` 遍历**全部**列）⇒ ⇒ ⇒ 首次 STALE_RESOLVED **误报** `hash_changed` ⇒ ⇒ ⇒ 三道闸门**全都看不见**（迁移不报错 · `alembic check` exit 0 · 单测内存 SQLite 没有存量行）⇒ ⇒ ⇒ 回填脚本**一并**重算 ⇒ 解法文档 `docs/solutions/database-issues/adding-column-invalidates-record-hash.md` · buglog `bug-2322`（fix_commit `150864c2`）|
| **Q-5 · 变异自证 5 处** | 全部**实测红**：M1 ORM 注释漂移（1 红）· M2 写路径不钉（4 红）· M3 客户端传值被接受（1 红）· M4 PATCH 重钉（1 红）· M5 回填不重算哈希（1 红）⇒ ⇒ ⇒ 全部还原（`diff` 校验）⇒ 还原后 23 passed |
| **闸门（车道逐条列名）** | 默认 **6868 passed**（205 skipped · 8 deselected · 1 xfailed · 778 s ⇒ 批 P 6845 **+23**）· **pcs_test 103 passed**（27 s）· PG **56 passed**（68 s）· E2E **40 passed**（18 s）· 视觉 **4 passed**（5 s）· 前端 typecheck 0 · lint 0 · **vitest 1198 passed**（135 files ⇒ ±0）· ruff 0 · SAST 未处置高危 0 · 裸字段 **71 ≤ 71** · `--check-baseline` 无漂移 · 迁移幂等 **0 violations / 154** · 文档闸 + 台账闸 RC=0（**还开 54 / 已闭 189**）· 告警规则 RC=0 · 镜像扫描 RC=0 |
| **迁移验证（两库 · 各独立进程）** | `pcs`（:5432）动手前停在 `p10_014` ⇒ 首次 `check` **exit 255**「Target database is not up to date」⇒ ⇒ ⇒ **那不是通过，是没跑成** ⇒ ⇒ ⇒ `upgrade head` ⇒ `current` = `p10_015 (head)` ⇒ `check` **exit 0** ⇒ **直查库**两列存在 · `double precision` · 可空 · comment 逐字。`pcs_test`（:5432 与 :5433 各一次）同结果 |
| **文档** | CHANGELOG 批 Q 条目（**契约 +2 可选字段**）· 计划 `docs/superpowers/plans/2026-12-08-batch-q-todo-269-pin-basis.md` · 解法（见 Q-4）· 台账 **TODO-269 已闭**（+**TODO-270** 新开 · merkel 接前端 = 批 R）· QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-q.md`（本地 · gitignore）|
| **提交（⚠️ 未 push）** | `150864c2` feat(backend) · `52f224cf` docs(batch-q) · `docs(wolf)`（buglog `bug-2322` + STATUS）|

**更早**：第 89 轮批 P = merkel 守卫用例**真测**（TODO-128 一个实例）· 第 88 轮批 O = **TODO-268** · 第 87 轮批 N = **TODO-265/266/267** · 第 86 轮批 M = **TODO-264**（`p10_014`）· 第 85 轮批 L = **TODO-260~263** · 第 84 轮批 K · 第 83 轮批 J · 第 82 轮 I · 第 81 轮 H · 第 80 轮 G · 第 79 轮 F · 第 78 轮 E · 第 77 轮 D · 第 76 轮 C · 第 75 轮 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 R —— merkel 接前端**（**TODO-270**）⇒ 后端 `MerkelResponse` 补 `atmosphere_source`（`resolve_atmosphere_basis` 现成返回 `(pa, source)`）⇒ 前端 `src/api/coolTower.ts` + `src/pages/cool_tower/MerkelPage.tsx`（**独立新页面** · 用户裁决）+ 路由 `src/App.tsx` + wrapper + 菜单 + MSW handler（**同步改 `tests/mocks/handlers.test.ts` 的精确等式清单**）⇒ 类型只能用 `export type … = components['schemas'][…]`（**手写 interface 会红**）⇒ Pa→kPa 显示。
2. ⏭ **批 S1 —— TODO-128 全量守卫（基建 + 102 个 request-pid 端点）**：修审计工具盲区（不认 `check_record_access_or_404` · 不认经本地 helper 的间接守卫）· 加**反向棘轮**（有守卫的端点必须登记）· `AUDITED_PROJECT_SCOPED_ENDPOINTS_MIN` 15→19 · URL 扫描扩到 `parametrize` · 泛型守卫套件（**无权 ⇒ 404** + **有权 ⇒ 非守卫 404 正向对照**）⇒ 造不出最小合法请求的进**显式手工清单**（不许静默跳过）。
3. ⏭ **批 S2+ —— 46 个 record-scoped / 间接端点**（records_actions 13 · deliverables 8 · cost_est 7 · supplier 6 · change_impact 3 · cool_tower 3 · open_channel 3 · heat 2 · checklist 1）。
4. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（批 Q 三个 commit 待 push）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q 三个 commit 未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` 跨 schema ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮（`_FakeOp`）。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量**（批 L：6 ⇒ 实测 16 · 批 M：写死四处 ⇒ **只一处** · 批 N：一条 TODO **两件事** · 批 O：**纯计算端点不落库 ⇒ 写路径扫描扫不到** · 批 P：**守卫代码存在** ≠ **守卫被测到** · 批 Q：台账说「收益 0」⇒ 用户裁决后**收益成立** ⇒ ⇒ ⇒ **台账是线索不是事实**）。
- ⚠️ **写路径一旦要读别的表 ⇒ 用 mock session 的老用例会红** ⇒ ⇒ ⇒ 修法是**给 mock 补上那个可 await 的读**（**不是**改生产代码迁就 mock）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
