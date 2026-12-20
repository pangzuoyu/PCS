# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-20（第 **141** 轮 ·
> **批 10 / 剩余 TODO 清零 · 上线前事项迁移** · 闭 **11** 条：`TODO-147/148/224/225/226/328/329/331/338/348/354` ·
> 台账 **还开 0 / 已闭 331 / 归档 306** · **无新增 TODO** · 纯文档/台账，无代码/迁移改动 ·
> 五车道逐条绿（默认 **8249 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 9 条仓内闸门 + G-08 exit 0 · 两库 `alembic check` 独立进程各 0（直查均 `p10_034`）·
> 前端 typecheck/lint 0 · vitest **167 / 1425**（`--maxWorkers=4` 全绿；默认并行有既有 20s 超时抖动）·
> 浏览器 login 200 → 核心路由可达 · 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **TODO 台账已清零 · 等待用户指定上线前准备 / 发布动作**

- 批 10 改动：剩余 11 条 TODO 全部结案归档；其中 6 条上线前事项迁入 `README.md §2.7` 与 `docs/RUNBOOK.md §1.5`（应急联系人、周期备份/RPO、告警静默/升级、内网 CIDR、pgvector 维度、真实 LDAP 前端表单）；同步 `release-checklist` / `go-no-go-template` / `deploy-prerequisites` / `F5` / `F6`。
- 尚未解决：上线前由 IT/运营/发布负责人签认或填写的事项见 `README.md §2.7` / `RUNBOOK.md §1.5`（不挂开发 TODO）；`util-linux` 3 HIGH 为已知上游残余；前端慢测在 20 核默认并行下偶发超 20s（`--maxWorkers=4` 全绿）。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-20-batch10.md`（本机）。

### 待人裁 / 约束

- **未 push**（按用户指令）。
- 批 7 提交：`3d5f1c95` · 批 8 提交：`0f68b6d0` · 批 9 提交：`42ef93a6`；批 10 待本地提交。

---

## ✅ Done（第 141 轮 · **批 10 / 剩余 TODO 清理** · 2026-12-20）

| 段 | 落地 |
|---|---|
| **上线前事项迁移** | `README.md §2.7` + `RUNBOOK.md §1.5` 承载 6 项上线前待定/已知运营缺口；运维/上线文档同步去 TODO 指代 |
| **纯结案 5 条** | TODO-328/329/331/338/348 维持既有裁决与口径，`TODOS.md` 结案归档 |
| **台账** | open 11 行移除（保留空表头）→ **0 OPEN**；已关闭 320 → **331**；11 条正文移入 `docs/archives/TODOS-closed.md`；`check_todo_ledger.py` exit 0 · 无新增 TODO |
| **验证** | 默认 8249 / skip 394（= 预算）· PG 66 · E2E 56 · pcs_test 104 · 视觉 4 · 各闸/G-08 exit 0 · 两库 alembic check 0（`p10_034`）· 前端 167/1425（降并行）· 浏览器 0 error |
| **文档/报告** | 批 10 计划文档 + QA 报告（本机 gitignored） |

---

## Context

- 分支 `main` · 批 10 改动待本地提交 / **未 push**（等用户指令）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**；新增带项目守卫端点先进 `POSITIVE_CASES`（见 cerebrum 批 9 教训）。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `scripts/pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ 新增 ORM 列后：**迁移 + `schema_compact_orm.md` + 前端状态机 seed** 都可能漂移；哈希相关列需同时排除出 `record_hash`/`content_hash`（见 cerebrum「CIA 哈希基线」）。
- ⚠️ 本机端口 8000 是 `mineru-api` ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ 改 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成。
- ⚠️ 前端 ESLint 10 = flat config（`pcs-frontend/eslint.config.js`）· 无 `.eslintrc.cjs`。
