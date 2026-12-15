# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-15（第 **120** 轮 ·
> **裁决实施批 D 落地完毕**（`TODO-240` 发布端点 + 发布期闸 · 3 任务 + 评审修复轮 + 批末闸门）
> ⇒ 五车道全绿 ⇒ **CRITICAL 0 / HIGH 0** ⇒ 台账 **还开 39 / 已闭 248**
> ⇒ ⚠️ **只在 `main`（本地）· 未 push**。规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A / B / C / D 四批都已落地并过批末闸门** ⇒ ⇒ ⇒ **下一段 = 配置面批**：

1. ⭕ **配置面批（下一个就它）**
   - **`TODO-206`** 挂 config 资产 ⇒ ⚠️ **须先定 `ProjectTemplate.status` 与 `ConfigAsset.status` 的单一真相源**
     （两处各写各的 ⇒ 状态机分叉）⇒ **产品/架构裁决，勿由实现代裁**
   - **`customer_approval_config`**：按项目配置落地（深审代录闸）⇒ 需产品给配置项与默认值
   - **`TODO-219`** 开 autoescape ⇒ ⚠️ **连带删 `sast_exemptions.json` 那条豁免**，否则 SAST 闸（C2）红
2. ⭕ **大件（单独排时间窗）**：`TODO-220` 升 react-router v7（**连带浏览器回归**：路由逐条 200）·
   `TODO-287` 换 **trixie**（两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（**登记 SPEC 修订**）· `TODO-040` 图形层 + 拓扑持久化
3. ⭕ **镜像**：`TODO-292` 排除 vendored Rust GUI 目录 · `TODO-293` pip 6 条 CVE
4. ⭕ **存量回填**：`TODO-297` `report_files.file_sha256`（**不得重写文件**）
5. ⭕ **夹具收敛**：`TODO-141` 全量迁 `strict_client`（**棘轮只许降**：102）· `TODO-288` / `TODO-289` / `TODO-290` / `TODO-284` / `TODO-283`
6. ⭕ **交人残留（非代码）**：`TODO-224` 备份（RPO 无界 = 已知接受的风险）

⇒ **新批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 120 轮 · **裁决实施批 D**（`TODO-240`）· 2026-12-15 · 本地未 push）

| 段 | 落地 |
|---|---|
| **Task 1-2** | **发布期闸** `app/services/equip_list/publish.py`（两级判据：待重算硬阻断 409 `…RECALC_REQUIRED` + 同步中窗口阻断 409 `…WINDOW_OPEN`；显式声明窗口 ≤300 秒 + 必填理由 ⇒ **语义校验全在 service 层** ⇒ 一条件一码）· **端点** `POST /api/v1/equipment-list/publish`（三角色 + 项目守卫 404 同形 + 发布件 = 设备一览表 XLSX `report_files` + 审计 `EQUIP_LIST_PUBLISHED` · **零 Schema 变更**）⇒ `5bb74dfd` / `dea74136` |
| **Task 3** | 闭 `TODO-240` + **SPEC 修订登记** `docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md`（ADR-0025 **引用漂移**逐条核对：P1 实为 V1.2、§3.2.5 是「工作区管理」、「设备一览」0 命中）⇒ `40954857` |
| **评审修复轮** | Standards + Spec 两轴 ⇒ **HIGH 1 + MEDIUM 8** 同趟修完 ⇒ `594048cc`。**HIGH = TOCTOU**：闸读判据**不加锁** ⇒ 交付件 ≠ 被判过的那份 ⇒ ✅ **判据表自己加锁**（`apply_row_lock` = `with_for_update` + `populate_existing`，`order_by(equipment_id)`）⇒ 锁持有到提交（bug-2387）。MEDIUM：一条件两码 ⇒ 合并 + `reason` 缺省空串（bug-2388）· 同码同形状（一律带 `detail`）· 发布件 ctx 取 `projects`（`rev` 留空 ⇒ 编版本号是假信息）· `published_at` = 本次发布时刻 · 只取 5 列 · 窗口快照单一出口 · 产物下沉 service |
| **口径修正** | 300 秒上限**不是** ADR-0025（`:13` 的「≤ 5 分钟」= **CIA 传播容忍度**，非声明上限）⇒ 改口径为「计划 D3 **人裁**」⇒ `TODO-310` ⇒ `a122bd7e` |
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7791**（基线 7759 ⇒ +32）· pcs_test 103 · **PG 63** · **E2E 56** · 视觉 4（⚠️ 第一轮默认 7776 因**跑测途中改源**作废 ⇒ 重跑取权威值）· 闸门 **12 条 + G-08（含 `--check-baseline`）全 0**（裸载荷 71 = 基线）· **两库 `alembic check` 各 0**（`p10_022 (head)` · 独立进程 · 直查库）· 前端 typecheck/lint 0 + vitest **150 文件 / 1308** + 浏览器 login/dashboard/`/equipment-list`/`/sim/streams`/`/bedd` 可达 · 控制台无 error · mock 与 meta 5 端点全 200 |
| **台账/留痕** | `TODOS.md` **还开 39 / 已闭 248** ⇒ 新登记 **`TODO-310..313`**（ADR 措辞 · 闸边界**待产品裁决** · 前端无发布入口 · 闸判据读全量加载）⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch4.md` ⇒ 结论同步 `43a33326` · 缺陷记 **bug-2387/2388** · 复用形状 `docs/solutions/workflow-patterns/publish-gate-must-lock-its-criterion-table.md` · cerebrum 补 **B/C/F** 三条 |
| **前情** | 批 C（`TODO-238`）来源模块真相源 + CIA 传播 8 模块 + `sync_equipment_sources` + 5 分钟 cron + auto_sync 接线；批 A/B 见 git log |

---

## Context

- 分支 `main` · **本地未 push**（`origin/main` 仍 `4aa24eaf`）⇒ 四批 50+ commits 待推。
- ⚠️ **PG 车道与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **车道用「独立日志 + 以 `EXIT=` 行为完成标记」** ⇒ 百分比行不是证据 ⇒ **别让两个进程写同一日志** ⇒ 换文件名。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型 ⇒ 独占复跑）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效** ⇒ 假绿）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库** ⇒ 报告写清端口。
- ⚠️ 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）· 改契约 ⇒ 滚 `openapi-baseline.json` · 改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`（否则 `check_docs_complete.sh` 红）。
- ⚠️ `tests/api/v1/**` 新文件 ⇒ 用 **`strict_client`**（`client` 把项目守卫 mock 成永远 True）⇒ `strict_client` 不补授权 ⇒ 须显式 `grant_actor_project(sub, project_id)` ⇒ 否则 404；`client` 文件数是**只许降**的棘轮（102）。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件** · 规则类知识**并进已有条目**（零新条目）· **归档 ≠ 作废** · **别用行号引用**。
