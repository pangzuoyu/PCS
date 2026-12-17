# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-17（第 **127** 轮 ·
> **「完全清理」总计划已排** ⇒ 台账还开 **30 条**逐条落到 **4 批 + 交人清单**（用户追加要求：
> **分批尽量少**）⇒ 计划落 `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`（提交 `80046062`）
> ⇒ ⇒ ⇒ **零悬空**（用台账自身解析器 `check_todo_ledger.py::parse_ledger` 对过 ⇒ 漏 = 0）
> ⇒ 上一轮 **裁决实施批 J** 全闭（`TODO-305` + `TODO-316`）· 五车道全绿 + 16 闸门全 0
> ⇒ 台账 **还开 30 / 已闭 270** ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **执行「完全清理」批 1**（基础设施 + 技术债 + 文档口径 · **12 条**）⇒
实施计划 ✅ 已落 ⇒ **`docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md`**
（**Task 0~9 · Step 粒度**）⇒ 总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 1」段
⇒ **Task 0 是人工前置（3 件）· 未做完 Task 6 必红**。

**批 1 条目**：`TODO-307`（**仅 I6** · M8 移批 2）· `TODO-300`（#7 通用 `ErrorResponse`）· `TODO-318`（L1+L2）
· `TODO-313`（发布闸判据下推 SQL 聚合）· `TODO-286`（`_Actor` 下沉 `services`）· `TODO-293`（镜像 `pip` CVE）
· `TODO-287`（系统层残余 + 重建节奏）· `TODO-292`（vendored Rust GUI `Cargo.lock` 9 条
⇒ 真实路径 **`pcs-backend/vendor/CoolProp/wrappers/GUI/src-tauri/`** · ⚠️ 台账正文写的 `app/vendor/…` **不存在**）
· `TODO-147`（pgvector 机制 · **维度后定** ⇒ 列**不锁 typmod**）· `TODO-288`（`source_type` 值域 · **以代码为准**）
· `TODO-283`①（`record_approval_config` → `record_approval` 文档改名）· `TODO-304`（VESSEL TypeCode **固定 `V`**）。

**批 1 判据**：五车道逐条列名 + skip 数（≤ 387）· 16 闸门逐条 exit 0 · 两库 `alembic check` 各 0
（独立进程 + 直查库）· 前端三闸 clean（动了契约 ⇒ 必重跑）· 浏览器回归全绿 ·
镜像证据（pip 自身 0 条 + Rust 9 条清零 + `check_base_image_pin.py` 0）。

**已知缺口 / 风险**：
- ⚠️ `TODO-313` 改 SQL 聚合 ⇒ **不许用 `LIMIT` 截断**（漏判 = 假绿）⇒ 守卫要「聚合 ≡ 全量判定」一例。
- ⚠️ `TODO-300` #7 是**契约变更** ⇒ 裸字段不得超基线 **71**。
- ⚠️ `TODO-147` 换 **DB 镜像**（带 vector）+ `TODO-287/292` 换**应用基础镜像**（trixie）
  ⇒ **一次重建、一次重解 digest**（不并发）⇒ 换发行版 ⇒ **必跑**全量回归。
- ⚠️ `TODO-287` 的**定期重建节奏值**待人给。
- ⚠️ **`TODO-307` 拆两半**：M8 移批 2 ⇒ 与 `TODO-306`（哈希扫描扩 8 模块）**必须同批** ⇒ 否则
  **行为窗口**（8 模块已标 STALE · 设备联动仍按旧口径）⇒ ⇒ ⇒ 批 1 只闭 I6。
- ⚠️ **Task 0 前置 ✅ 全部就绪**（2026-12-17 16:5x · 三件全解）：
  ① pgvector 扩展 —— **已装**：apt `postgresql-18-pgvector` **0.8.1-2ubuntu0.1** + 两库
  `CREATE EXTENSION vector;` ⇒ 实测两库 `vector 0.8.1` 且距离算子可用（口令临时文件已删）
  ⇒ ⚠️ 留档：本机 PG **18.7** · `extension_control_path` **本机没有** ⇒ **无免 root 路径**
  ② **trixie digest ✅ 已解析** ⇒ `sha256:aaa014c13a1440b307ca45e18a8e70258f3045b48ca5f54ad29b90bd83446eb2`
  （经 Docker Hub `astral/uv` 解析 ⇒ **与 ghcr 逐字同源** ⇒ 不用改 repo 名）
  ③ 定期重建节奏值 —— ✅ **已定**：「**生产定，开发阶段不需要指定**」⇒ `TODO-287` 本批**全闭**
  ⇒ ⇒ ⇒ 台账还开 30 → **17**（`TODO-307` 留 M8 一半在批 2）。
- ⚠️ **docker build 外部基础镜像 ⇒ 权限分类器拦** ⇒ Task 7 需**用户显式授权**。

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 16 闸门逐条退出码
+ 两库 `alembic check` **独立进程** + 前端三闸 + 浏览器回归）⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）
⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

**后续队列**：批 2（A 组裁决落地 · 7 条 · ⚠️ **唯一硬阻塞 = 存量矩阵归一逐条人核**）→
批 3（前端入口 + 依赖升级 · 3 条）→ 批 4（载荷债 + 数据展开 + 图形层 · 4 条）
⇒ B 组 4 条**交人**（不动代码 ⇒ 不阻塞任何批）。

---

## ✅ Done（第 127 轮 · **「完全清理」总计划** · 2026-12-17 · **已提交 `80046062`**）

| 段 | 落地 |
|---|---|
| **总计划** | `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md` ⇒ **30 条 → 4 批 + 交人清单**（12/7/3/4 + 4）⇒ 序 **1→2→3→4 串行**（真实文件/契约冲突）⇒ 每批钉判据 + 风险 + 未解问题 |
| **覆盖自证** | 用 `check_todo_ledger.py::parse_ledger` 取还开 30 条 ⇒ 与计划比对 ⇒ **漏 = 0**（`TODO-002`/`041` 已闭 = 有意提及）|
| **台账同步** | `TODOS.md` 加 2026-12-17 总计划块（批次归属 + 顺序 + 唯一硬阻塞 + 基线滚 4 轮）|
| **闸门** | `check_docs_complete.sh` 0 · `check_todo_ledger.py` 0（还开 30 / 已闭 270）· `check_claude_md_gate_paths.py` 0 · `check_claude_md_gate_semantics.py` 0 |
| **前情** | 第 126 轮 **裁决实施批 J** 全闭（`TODO-305` 站内信 · `TODO-316` 判定口径）· 批 I/H/G/F/E/D/C/A/B 见 git log |

## ✅ Done（第 126 轮 · **裁决实施批 J** · 2026-12-17 · **已提交**）

| 段 | 落地 |
|---|---|
| **T1**（`TODO-316`）| `scripts/report_config_asset_garbage.py` 判定口径修正：**自引用对不算真引用** ⇒ 垃圾单元 =「**一对**」⇒ 4 条守卫测试 |
| **T2**（`TODO-305` · ADR 落纸）| ADR `0055` 转 **accepted**（裁决**追加文末** · 正文保留）+ ADR-0049 **补记**第 5 个 `NotificationKind`（`EQUIPMENT_NEED_RECALC`）+ `docs/adr/README.md` |
| **T3**（`TODO-305` · 接线）| 后端 CIA 引擎告警 ⇒ **站内信**（复用 `InAppChannel`）· worker **commit 之后**才 `publish`（收集箱）· 通知写失败 ⇒ savepoint + catch（**不炸扫描轮**）· 前端 kind 标签/配色 · 后端 8 条 + 前端 4 条测试 ⇒ **零迁移、零契约变更**（`notifications.kind` = `String(40)`）|
| **裁决落纸** | `docs/ce-decisions/2026-12-17-open-item-rulings-request.md`（请求单）+ `…-open-item-rulings.md`（**裁决记录**：A 组 8 条 + C 组 4 条 + D 组 + **实施参数 P1~P4**）|
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7901**（skip **387 = 预算** ⇒ 未增 ⇒ 非退化）· PG **64** · E2E **56** · `pcs_test` **103** · 视觉 **4** ⇒ 闸门 **16 条全 0** ⇒ **两库 `alembic check` 各 0**（独立进程 · 直查库 `p10_027 (head)`）⇒ 前端 typecheck **0** / lint **0** / vitest **162 文件 / 1383** ⇒ 浏览器回归**全绿**（8 常规路由 + 4 admin 路由 · alice⇒403 逐字「需要角色 SYSTEM_ADMIN（当前 DESIGNER）」· 无 404/5xx · 控制台仅 React Router v7 warning）|
| **台账/留痕** | `TODOS.md` **还开 30 / 已闭 270**（`check_todo_ledger.py` exit 0）⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-17-ruling-batch10.md`（**gitignored**）⇒ `module-dependencies.md` 重生成（359 模块 · **生成物**）⇒ G-08 基线滚一次（kind description 四值→五值）⇒ 前端三闸重跑 |
| **前情** | 批 I（`TODO-284②`/`291`/`297` 全闭）· 批 H · 批 G · 批 F · 批 E · 批 D · 批 C · 批 A/B 见 git log |

---

## Context

- 分支 `main` · **未 push**（本地提交 `95347bbf` / `cd10e00d` / `44fee060` + 收口提交）。
- ⚠️ **枚举守卫 `NotificationKind` = 5 值** ⇒ 新增触发源**必须先回 ADR-0049 记一笔**（守卫会红）。
- ⚠️ **通知推送必须在 `session.commit()` 之后** ⇒ ⇒ ⇒ 否则是 phantom notification ⇒ ⇒ ⇒ `publish()` 只在 commit 后调。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **默认车道 skip 预算只许减不许涨**（`scripts/default_lane_skip_baseline.txt` = 387）⇒ 涨了要写明来源。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务** · **跑测途中改源 ⇒ 证据作废** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）。
