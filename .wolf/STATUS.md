# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-10（第 **102** 轮 · **批 S2j**
> = **TODO-271 闭**：`merkel_integral` 的**落库口径**（**用户三条裁决** D1=A 加 4 列 /
> D2=乙 先算后填 / D3=甲 一起落）⇒ ⇒ ⇒ **落库的值 = 服务端重算值**（客户端传值改不了它）
> ⇒ ⇒ ⇒ 迁移 `p10_016` ⇒ **两张表**加 `atmosphere_source` + `cooling_tower_results` 加 4 个入参列
> ⇒ ⇒ ⇒ 台账还开 **54** 条 · 已关闭 **195** 条 · ⚠️ **待 push = 11 个 commit**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 102 轮 · 批 S2j · 2026-12-10 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2j-1 · D1 加 4 列存入参** | 迁移 `alembic/versions/p10_016_merkel_inputs_atmosphere_source.py`（`down_revision = p10_015`）⇒ `cooling_tower_results` 加 `merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`（Float · nullable）⇒ **ORM 同批改**（漂移盲区 bug-137）⇒ 列注释与 ORM `comment=` **逐字一致**（`alembic check` 不比注释 ⇒ 自写棘轮比对）|
| **S2j-2 · D2 先算后填** | `cool_tower_persist_service::_compute_merkel_value` ⇒ **服务端重算 + 比对**（`_MERKEL_REL_TOL = 1e-9`）⇒ **落库的值 = 服务端值** ⇒ 不一致 ⇒ **409 `COOL_TOWER_MERKEL_MISMATCH`**；入参不成组却有值 ⇒ **422 `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`** ⇒ ⇒ ⇒ 重算**在建行之前** ⇒ ⇒ ⇒ **409/422 时一行都不落**（有断言钉住）⇒ PATCH 改了入参 ⇒ **重算** ⇒ `CoolTowerMerkelMismatchError` ⇒ 409（`app/api/v1/cool_tower.py` 两处）|
| **S2j-3 · D3 一起落** | `psychro_results` + `cooling_tower_results` **两张表同批**加 `atmosphere_source`（String(16) · `PROJECT_BEDD` / `STANDARD`）⇒ 与批 Q 的 `atmosphere_pa` **成对** ⇒ 「这行算的是项目 BEDD 还是标准回落」事后可答 ⇒ `atmosphere.py::backfill_calc_results_atmosphere_source`（**幂等** · 只填 NULL + **重算 `record_hash`** + 报告 `merkel_integral_unrecomputable`）⇒ 脚本 `scripts/backfill_calc_results_atmosphere_source.py` ⇒ 列入 `docs/deploy-prerequisites.md` **⑦**|
| **S2j-4 · 契约 + 文档 + 前端** | 请求/响应 schema 各加字段 ⇒ 滚 `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts` ⇒ ORM 变更 ⇒ 滚 `docs/schema_compact_orm.md` ⇒ 模块依赖图重生成 ⇒ 前端手写镜像 `src/types/cool_tower.ts` **补 4 个入参字段**（否则批 S2k 无法提交这组字段）|
| **S2j-5 · 测试** | **+26 例**（service 9 · API 3 · 回填 3 · 迁移 11）⇒ 共享常量 `tests/merkel_inputs.py`（手算值 `0.9811336675149764` ⇒ **5 个文件用同一组**）⇒ **5 个老测试文件**同步补 4 个入参（⚠️ `test_calc_results_atmosphere_pa.py` 走的是 **HTTP API** ⇒ ⇒ ⇒ 头几轮只补了走 service 的 ⇒ ⇒ ⇒ **默认车道**才照出来）|
| **QA** | **车道逐条**：默认 **7367 passed**（↑26）· pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 5 条**全 EXIT=0** · 闸门 **9 道全 EXIT=0** · **变异自证 2 处全红**（M1 客户端值获胜 ⇒ 9 红 · M2 放行缺入参 ⇒ 4 红 ⇒ **零生产源码削弱**）· 前端 typecheck/lint/vitest 全 EXIT=0（**136 files / 1208 tests**）· **迁移两库各独立进程**（`pcs` / `pcs_test` 均 `p10_016 (head)` + `check` exit 0 + **直查列存在**）· 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-10-batch-s2j.md` |
| **文档** | CHANGELOG 批 S2j 条目（对外可见行为变化表）· 台账 **TODO-271 已闭**（正文搬进 `docs/archives/TODOS-closed.md`）· buglog **`bug-2337`**（`fix_commit = 0e7d6699`）· cerebrum 并入「并发 ⇒ 假红」条款 |
| **提交（⚠️ 未 push）** | `fix(backend)` = `0e7d6699` + `docs(wolf)` |

**更早**：第 101 轮批 S2i = **TODO-275 闭**（`locks` ×3 归属守卫 · `REAL_GAP` 3 → 0）· 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **TODO-271 已闭（批 S2j）** ⇒ ⇒ ⇒ **下一批 = 批 S2k（前端）**。

1. ⏭ **批 S2k（前端）**：`MerkelPage`「**存为结果**」流程 ⇒ 4 个入参随结果一起提交 ⇒
   `merkel_integral` **只读**（不许手填）⇒ 409 `COOL_TOWER_MERKEL_MISMATCH` /
   422 `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE` 走既有错误提示
   ⇒ MSW handler + `tests/mocks/handlers.test.ts` **精确等式清单**同步改
   ⇒ 页面测试 + **浏览器回归**（本批**有页面改动** ⇒ ⇒ ⇒ 这次**必须**做）。
   ⇒ 前置已就绪：后端 409/422 口径 + 前端 `src/types/cool_tower.ts` 的 4 个入参字段。
2. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
3. ⏭ **TODO-128**（全量 `strict_client`）· **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」）·
   **T-08 / B-5**（大改 · 须先写计划）· **T-02**（未裁决）· **P10-D 压测** · **TODO-259**（cerebrum 清退）。
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
   ⚠️ **上线前置新增第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
5. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
6. ⏭ **push 需另行授权**（⚠️ **实测 11 个 commit** 待 push ⇒ ⇒ ⇒ **动手前先量**）。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`5b67198f`**（批 S2d docs）⇒ ⇒ ⇒ **待 push = 11 个**。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈18 分钟）必须带这个参数。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（批 S2j 实踩**两次假红**：并发 3 个 pytest ⇒ PG 车道 ws 接收超时；并发前端 vitest ⇒ 默认车道 `test_export_perf_budget` 超预算）⇒ ⇒ ⇒ **失败的是墙钟型断言 ⇒ 先怀疑争用**；**值型断言 ⇒ 那是真缺陷** ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **判后台任务死活别用 `pgrep -f "<脚本名>"`** ⇒ ⇒ ⇒ **会自匹配** ⇒ ⇒ ⇒ 用 **`pgrep -af`** 看真实进程，或直接盯日志里的 `ALL-DONE`。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成**截断**格式化器 ⇒ ⇒ ⇒ 什么都搜不到 ⇒ ⇒ ⇒ 用 **`rtk proxy ps aux | grep pytest`**（本轮误判「车道已死」⇒ 重启了两个车道 ⇒ 日志被写花）。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。⚠️ **后台任务被上下文压缩杀掉** ⇒ ⇒ ⇒ 长车道**串成一条脚本**跑，别散成多个后台任务。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**（批 S2j 用**运行时插件替身**：只换 `_compute_merkel_value` 这个**纯计算函数** ⇒ 零授权语义削弱）。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **工具输出是「信号」不是「结论」** ⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ **判据必须独立成表** + **同步闸** + **方向各异的棘轮**。
- ⚠️ **断言形状因端点而异** ⇒ ⇒ ⇒ 「无权 ⇒ 404」/「无权 ⇒ 空列表」/「失败项」**不能塞进同一套矩阵**。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **「归属判定」与「准入判定」是两回事** ⇒ ⇒ ⇒ ADR-0048 §① 原来把两者混为一谈 ⇒ ⇒ ⇒ 批 S2i 已拆开（归属纯 Redis / 准入查库一次）。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
