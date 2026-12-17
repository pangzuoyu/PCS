# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-17（第 **126** 轮 ·
> **裁决实施批 J 落地完毕** —— `TODO-305`（ADR-0025 告警接**站内信** · ADR-0055 accepted）**全闭**
> · `TODO-316`（配置资产垃圾判定口径修正 · **全留、删除动作取消**）**全闭**
> ⇒ ⇒ ⇒ **五车道全绿 + 16 条仓内闸门全 0** ⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0**
> ⇒ 台账 **还开 30 / 已闭 270** ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **排出「完全清理计划」**（用户 2026-12-17 指令）⇒ 把台账**还开 30 条**逐条落到
**可执行的实施批次**（含裁决已定的 A 组 8 条 + C 组 4 条 + D 组 15 条 + B 组 4 条交人）
⇒ **计划文件**落 `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`
⇒ **验收**：① 30 条**逐条有归属批次**（无「悬空」）
② 每批次钉**判据**（跑什么 + 退出码 + 对比基线）
③ 标出**仍需人给内容**的（B 组 4 条 + A6 表单 + P3 存量矩阵映射核对）
④ 计划文件过 `scripts/check_docs_complete.sh` + 台账闸 exit 0。

**已知缺口（写进计划）**：
- **A1**（设备一览表发布链）= **严闸 + 走签署矩阵** ⇒ 发布端点要对**无矩阵绑定**的项**明确报错**（不静默放行）
  ⇒ 且实施前**先跑存量口径比对**（把「存量里本来就不该发的」显式登记）
- **A2**（矩阵版本目的词表）⇒ 加第二道比对（409）⇒ **必须放在幂等探针与状态闸之后** ⇒ 契约零变化
  ⇒ **存量矩阵词表归一**需迁移（映射表 P3 **待人核**）
- **A3-①**（状态联动按 SPEC 改实现）⇒ **必须同时做 `TODO-306`**（哈希扫描覆盖全部来源模块）否则「自动恢复」永不触发
  ⇒ `OBSOLETE` 自动置位**不可逆** ⇒ 须补**人工恢复路径**
- **A5**（AI 权限 = 项目角色 `DESIGNER` + `PROJECT_LEAD`）⇒ 契约**补 403 分支** + 角色集合进 `/meta/error-codes`
- **A7**（react-router v7 ≥ 7.18.3）⇒ **破坏性升级** ⇒ 必须连带浏览器回归
- **A8**（pgvector）⇒ 只落机制、**维度后定** ⇒ 换带 vector 的镜像 + 列 JSONB⇒vector
- **A6**（LDAP）⇒ 只加**通道开关**；**前端口令表单另议**（本轮**已知缺口**）

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 16 闸门逐条退出码
+ 两库 `alembic check` **独立进程** + 前端三闸 + 浏览器回归）⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）
⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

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
