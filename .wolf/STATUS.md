# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-18（第 **129** 轮 ·
> **「完全清理」批 2 已收口**）⇒ 台账 **还开 37 / 已闭 286**
> ⇒ 批末闸门**逐条全绿**：默认 **8056 passed / 392 skipped（= 预算）** · PG **64** · E2E **56** ·
> `pcs_test` **104** · 视觉 **4** · 前端 vitest **163 文件 / 1387 用例** · **11 条仓内闸门全 exit 0** ·
> **两库 `alembic check` 独立进程各 0**（直查 `p10_030`）· 浏览器 **15 路由全绿**
> （alice⇒403 · 无 404/5xx）⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ **批 2 实施计划全部 Step 已翻 `[x]`** + 追加「落地实况」块。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **执行「完全清理」批 3**（前端入口 + 依赖升级 · **3 条**：`TODO-312` / `290` / `220`）

总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 3」段
⇒ 批 2 实施计划 = `docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`（**已落地**）
⇒ 裁决 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`。

⚠️ **开批 3 前建议先解「人核」**（不阻塞批 3 的代码工作，但**阻塞迁移上线**）：
**M1 / M4 / M5 未核字** ⇒ 待核表 `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §4
⇒ 条目 = **`TODO-330`**；M1 补核前 **`DESIGN` 一行都不能进库**（进了 fail-loud 迁移当场炸 ⇒ 这是设计意图）。

⚠️ **`TODO-349`（新登记）**：PG 测试栈 `pcs_pgtest` 的**存量旧值**（旧种子写的 `DESIGN`）会卡住
fail-loud 的 `p10_029` ⇒ 需要一条**可脚本化**的清理路径 ⇒ ⚠️ **不是**「给 `DESIGN` 加映射」
⇒ 且 `seed_e2e_flows.py --reset` **救不了**（purge 走 ORM metadata ⇒ 查还没建的新表 ⇒ 死锁）。

**批 2 遗留的风险（待人裁，不阻塞批 3）**：
- ⚠️ **血缘覆盖只有 3/8 模块**（`PUMP` / `VESSEL` / `PSV` 真有血缘）⇒ **没有血缘的来源永远判不出 STALE**
  ⇒ **`TODO-306` 与 `TODO-301`③ 只能「部分闭」** ⇒ 剩下 4 模块要判 STALE ⇒ 得换**基线机制** ⇒ **`TODO-336`**。
- ⚠️ **枚举 13 → 15 项是计划外新增**（`MARK_CHANGED` / `RESTORE_FROM_OBSOLETE`）⇒ ADR-0002 / ADR-0024
  说「13 项（锁定）」⇒ ⇒ ⇒ **`TODO-341`**（本批只钉计数，**不替人裁**）。
- ⚠️ **`TODO-338`**（`confirm-recalc` 扫描是**全局**的 · 本批把它放大到 9 张表 · **不是**本批引入）
  · **`TODO-346`**（共享错误码词表里 `PROJECT_ROLE_FORBIDDEN` 的文案被 AI 的角色集覆盖）
  · **`TODO-348`**（AI 端点「已认证 + 无项目上下文」**501 → 403** ⇒ 对外可见的契约变更）

**后续队列**：批 3（前端入口 + 依赖升级）→ 批 4（载荷债 + 数据展开 + 图形层 · 4 条）
⇒ B 组 4 条**交人**（不动代码 ⇒ 不阻塞任何批）。

---

## ✅ Done（第 129 轮 · **「完全清理」批 2 收口** · 2026-12-18）

| 段 | 落地 |
|---|---|
| **批 2 实施** | 8 条 A 组裁决落地：`TODO-311` · `TODO-309` · `TODO-308` · `TODO-299` · `TODO-301`（①②③）· `TODO-306`（哈希扫描扩 8 模块）· `TODO-150`（AI 端点 = 项目角色 + 403 分支）· `TODO-307`（**仅 M8** `propagate_to_equipment`）⇒ ⇒ ⇒ 台账 **还开 20 → 37 · 已闭 280 → 286**（**6 条整闭 + 2 条部分闭**）⇒ ⚠️ **不按计划写的「12」硬凑**（残差已拆成 `TODO-336` / `341~345`）|
| **Task 2b（批 2 主体）** | **签发链矩阵粒度改造**：新表 `project_issuance_matrix_bindings`（迁移 `p10_030` · UNIQUE(project_id, doc_type, version_purpose)）· `resolve_issuance_matrix` 三级解析（项目绑定 → 全局内置）· `issue.py` 签发链改按**解析出的矩阵**判定 · 逐值相等闸 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH` · 11 值守卫 · 前端矩阵页加「类型 × 目的」维度 + 签发绑定区 ⇒ ⚠️ `deliverables.matrix_id` **保留 NOT NULL**（语义降级为「默认矩阵」· **不再参与签发判定**）|
| **批末闸门** | **五条车道逐条 exit 0**：默认 **8056 passed / 392 skipped**（= 预算 · 上批 7924/388 ⇒ **+132 passed · skip +4 = 全部「加覆盖」**· 逐条归因见报告 §1.1）· PG **64** · E2E **56** · `pcs_test` **104** · 视觉 **4** ⇒ **11 条仓内闸门全 exit 0**（裸字段 **71 = 基线** · 迁移 **169** 条 0 violations）⇒ **两库 `alembic check` 各 0**（独立进程 · 直查 `p10_030`）⇒ 前端 typecheck **0** / lint **0** / vitest **163 文件 / 1387** ⇒ 浏览器回归**全绿**（**11 常规 + 4 admin** 路由 · alice⇒403 逐字 · **0 × 4xx/5xx** · 5199 请求 / 5197 × 200）|
| **⚠️ 「批末 HIGH = 0」是修出来的** | 批内**首跑红**在**三条车道**上各暴露一批 ⇒ 共 **5 个 HIGH**（默认 **2** · E2E **1** · PG **2**）⇒ **全部**「首跑红 ⇒ 定位 ⇒ 批内修 ⇒ 复跑绿」⇒ ⇒ ⇒ **没有一条是「把断言改松 / 放宽闸」** ⇒ 偏离登记 **D10~D13**（D12 = 计划 Task 11 文件清单漏两个 E2E 文件 · D13 = 计划 Task 13 车道清单没覆盖「PG 测试栈可能是旧种子状态」）⇒ ⇒ ⇒ ⚠️ HIGH-4 最值得记：**fail-loud 迁移在测试栈里真的炸过一次**（旧种子写的 `DESIGN` ⇒ `p10_029` `raise RuntimeError` ⇒ `p10_030` 上不去 ⇒ 新表不存在）⇒ ⇒ ⇒ **没有**给 `NORMALIZE_MAP` 加 `DESIGN`（M1 未核 ⇒ 不代裁产品口径）⇒ ⇒ ⇒ 登记 **`TODO-349`**|
| **台账 / 留痕** | `TODOS.md` 加「批 2 已收口」块（口径 + 5 个 HIGH + 4 条新登记 + 下一批指针）· `docs/archives/TODOS-closed.md` 归档 · `check_todo_ledger.py` **exit 0**（**37 开 / 286 闭 / 归档正文 261**）· 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md`（**gitignored** · 本地）· 计划文件 Step 全翻 `[x]` + 「落地实况」块|
| **前情** | 第 128 轮**批 1 已收口**（`8cf98409` · 7924/388）· 批 2 计划已落（commits `3ba1d45c` / `c00ca3a4` / `6310d406`）· 第 127 轮总计划已排 · 更早批见 git log |

---

## Context

- 分支 `main` · **未 push**（本地 HEAD = 批 2 收口 commit）。
- ⚠️ **默认车道 skip 预算 = 392**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨** ⇒ 涨了要写明来源。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **harness 的后台 Bash 跑长命令会被杀**（跑测 20 分钟 ⇒ 进程组被回收 ⇒ 日志 0 字节、无输出）⇒ ⇒ ⇒ 跑车道**用 `setsid nohup … & disown`** 分离 ⇒ ⇒ ⇒ 并用 `Monitor` 盯完成。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）。
