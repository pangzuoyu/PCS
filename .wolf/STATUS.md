# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-18（第 **128** 轮 ·
> **「完全清理」批 1 已收口**（commit `8cf98409`）⇒ 台账 **还开 20 / 已闭 280**
> ⇒ 批末闸门**逐条全绿**：默认 **7924 passed / 388 skipped（= 预算）** · PG **64** · E2E **56** ·
> `pcs_test` **104** · 视觉 **4** · 前端 vitest **162 文件 / 1383 用例** · **11 条仓内闸门全 exit 0** ·
> **两库 `alembic check` 独立进程各 0**（直查 `p10_028` · `vector 0.8.1`）· 浏览器 **13 路由全绿**
> （alice⇒403 · 无 404/5xx）⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ **批 2 实施计划已落**（13 个 Task · commits `3ba1d45c` / `c00ca3a4` / `6310d406`）。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **执行「完全清理」批 2**（A 组裁决落地 · 后端+契约 · **8 条**）⇒
实施计划 ✅ 已落 ⇒ **`docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`**
（**Task 0~12 · Step 粒度**）⇒ 总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 2」段
⇒ 裁决 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`（A1/A2/A3-①/A5 + 实施参数 P1/P3/P4）。

**批 2 条目**：`TODO-311` · `TODO-309` · `TODO-308` · `TODO-299` · `TODO-301`（①②③）
· `TODO-306`（哈希扫描扩 8 模块）· `TODO-150`（AI 端点 = 项目角色）· `TODO-307`（**仅 M8**）。

**批 2 判据**：五车道逐条列名 + skip 数（≤ **388**）· 11 条仓内闸门逐条 exit 0 · 两库 `alembic check`
各 0（**独立进程 + 直查库**）· 前端三闸 clean（**契约动了 ⇒ 必重跑**）· 浏览器回归全绿 ·
台账 **20 → 12**（⚠️ **实际口径以落地为准** ⇒ 不按计划数字硬凑）。

**⚠️ 唯一硬阻塞 = Task 0 人工前置**：**存量矩阵归一映射逐条人核**（P3 语义映射已给 · 存量逐条待核）
⇒ ⇒ ⇒ **未核完 ⇒ Task 2 不得上线迁移** ⇒ ⇒ ⇒ Task 3 的比对会把未核的行**全部拦死**。

**已知缺口 / 风险（计划「尚未解决的问题」12 条 · 摘要）**：
- ⚠️ **血缘覆盖只有 3/8 模块**（`PUMP` / `VESSEL` / `PSV` 真有血缘 · `HEAT` 一支有一支没有 ·
  `CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` **无血缘行**）⇒ ⇒ ⇒ **没有血缘的来源永远判不出 STALE**
  ⇒ ⇒ ⇒ ⇒ **`TODO-306` 与 `TODO-301`③ 只能「部分闭」** ⇒ ⇒ ⇒ ⇒ 剩下 4 模块要判 STALE
  ⇒ ⇒ ⇒ ⇒ 得换**基线机制**（它们**没有源流 id**）⇒ ⇒ ⇒ ⇒ **新设计 ⇒ 待裁**。
- ⚠️ **Task 3 已知必红 4 处**（**改用例口径，不许放宽比对**）：`test_deliverable_matrix_scope_gate.py:140/:157`
  + `test_deliverable_issue.py:219/:252` + `test_e2e_deliverable_rev.py:104`。
- ⚠️ **Task 2 归一 4 处工厂值**：`signature_matrix_service.py:874`（`PUBLISHED`）·
  `project_template_service.py:534`（`DRAFT`）· `seed_e2e_flows.py:709`（`DESIGN` · **E2E 车道会红**）·
  `seed_e2e_flows.py:759`（`DESIGN` · 不在 13 值词表内）⇒ ⇒ ⇒ 一条 `grep -rn 'version_purpose="' app/ scripts/` 看全。
- ⚠️ **Task 11 的 AI 闸序固定**：`current_actor`(401) → `_ai_egress_guard`(503) → `_ai_project_role_guard`(403) → 501
  ⇒ ⇒ ⇒ 「已认证 + 无项目上下文」**从 501 变 403** = **对外可见的契约变更**（前端零调用方 ⇒ 影响外部脚本）。
- ⚠️ **Task 4** 来源未知 ⇒ 拦下手工录入设备（`source_module` 为空 ⇒ 无法发布）⇒ 本批按裁决严闸，**没开后门**。
- ⚠️ **Task 7 夹具**：必须**造 `data_lineage` 行 + 差异的 `change_diff_json["hash"]`** ⇒ 否则走
  `latest is None` 分支 ⇒ **假绿**。

**后续队列**：批 3（前端入口 + 依赖升级 · 3 条）→ 批 4（载荷债 + 数据展开 + 图形层 · 4 条）
⇒ B 组 4 条**交人**（不动代码 ⇒ 不阻塞任何批）。

---

## ✅ Done（第 128 轮 · **「完全清理」批 1 收口** · 2026-12-17~18 · **已提交 `8cf98409`**）

| 段 | 落地 |
|---|---|
| **批 1 实施** | 12 条落地：**10 条整闭**（`TODO-287` 按用户裁决「节奏 = 生产定」整闭 · `300` · `318` · `313` · `286` · `293` · `292` · `288` · `283` · `304`）+ **2 条部分闭**（`TODO-147` 只闭**机制** · 维度待裁 `P10-OPEN-002` ⇒ 条目仍开；`TODO-307` 只闭 **I6** · **M8 移批 2**）⇒ ⇒ ⇒ 台账 **还开 30 → 20 · 已闭 270 → 280** ⇒ ⚠️ **不按计划口径硬凑数字**（计划写 18）|
| **Task 7 镜像批** | 基础镜像换 **trixie**（两 Dockerfile **同 digest** `sha256:aaa014c1…`）· `pip` 自身升级 ⇒ **0 条** · `.dockerignore` 排除 vendored Rust GUI ⇒ Rust 9 条清零 · ⚠️ **计划外必要改动**：`docker_apt_security_upgrade.sh` 的 apt 源**写死 `bookworm`** ⇒ 改从 `/etc/os-release` 的 `VERSION_CODENAME` 取（取不到 ⇒ fail-closed）⇒ 不改 ⇒ **构建不报错 ⇒ 假绿** · 新增 2 个守卫（`test_base_image_trixie.py` T1~T3 / `test_docker_apt_security_upgrade.py` A1~A3）|
| **Task 1/6** | `_Actor` 下沉 `app/services/actors.py`（**59 个** import `_Actor` 的模块**零改动**）· RBAC 审计模块平移 `app/api/v1/_rbac_audit.py` → `app/services/rbac_audit.py` ⇒ 层图倒挂消失 · `TODO-300` #7 通用 `ErrorResponse`（FastAPI 出 `anyOf` ⇒ 前端生成器**无差异**）|
| **批末闸门** | **五条车道逐条 exit 0**：默认 **7924 passed / 388 skipped**（= 预算 · 上批 7901/387 ⇒ **+23 passed · skip +1 = 新增真库专属用例 ⇒ 加覆盖**）· PG **64** · E2E **56** · `pcs_test` **104**（上批 103 ⇒ **+1**）· 视觉 **4** ⇒ **11 条仓内闸门全 exit 0**（裸字段 **71 = 基线** · 迁移 **167** 条 0 violations）⇒ **两库 `alembic check` 各 0**（独立进程 · 直查 `p10_028` · `vector 0.8.1`）⇒ 前端 typecheck **0** / lint **0** / vitest **162 文件 / 1383** ⇒ 浏览器回归**全绿**（**9 常规 + 4 admin** 路由 · alice⇒403 逐字「需要角色 SYSTEM_ADMIN（当前 DESIGNER）」· **无 404/5xx** · 控制台仅 React Router v7 warning）|
| **台账 / 留痕** | `TODOS.md` 加「批 1 已收口」块（口径 + 3 条已知残余 + 下一批指针）· `docs/archives/TODOS-closed.md` 归档 · `check_todo_ledger.py` **exit 0**（20 开 / 280 闭 / 归档正文 255）· 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-17-cleanup-batch1.md`（**gitignored**）|
| **新 buglog** | `bug-2408`（apt 源写死代号 ⇒ 假绿）· `bug-2409`（`uv.lock` 钉绝对 wheel URL ⇒ 换源只能改 lock 的 URL 前缀）· `bug-2410`（trivy DB 拉不到 ⇒ 只有根因侧证据）· `bug-2411`（满载下同步 `getByText` 假红 ⇒ 等**内容**不是等**容器**；判退出码**绕管道**）· `bug-2412`（p99 观测用例**负载型 flake** ⇒ 一轮红**不能定性** ⇒ 车道**严格串行**）|
| **批 2 计划** | `docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`（**1043 行 · 13 个 Task**）⇒ commits `3ba1d45c` / `c00ca3a4` / `6310d406`（补 E2E 种子矩阵 purpose 归一）⇒ 含「尚未解决的问题」**12 条**|
| **前情** | 第 127 轮「完全清理」**总计划已排**（`80046062` · 30 条 → 4 批 + 交人清单 · 零悬空）· 第 126 轮**裁决实施批 J** 全闭（`TODO-305` / `316`）· 更早批 I~A 见 git log |

---

## Context

- 分支 `main` · **未 push**（本地 `8cf98409` / `6310d406` / `c00ca3a4` / `3ba1d45c` / `dded7524` / `97dabd9e` …）。
- ⚠️ **默认车道 skip 预算 = 388**（`scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨** ⇒ 涨了要写明来源。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）。
