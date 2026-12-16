# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-16（第 **121** 轮 ·
> **裁决实施批 E（配置面批）落地完毕** —— `TODO-206` + `TODO-219` + `TODO-141` + 代录闸
> ⇒ 五车道全绿 ⇒ **CRITICAL 0 / HIGH 0** ⇒ 台账 **还开 43 / 已闭 251**
> ⇒ ⚠️ **工作树已提交**（3 笔：`18664e30` feat · `8d11948a` docs · `3c69178f` 计划）
> ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A / B / C / D / E 五批都已落地并过批末闸门** ⇒ ⇒ ⇒ **下一批 = 批 F（前端治理批）**
⇒ ⇒ ⇒ **计划已写好**（`docs/superpowers/plans/2026-12-16-ruling-implementation-batch6.md`）
⇒ ⇒ ⇒ ⚠️ **待人批准**（standing 规则：新计划须经批准才能执行）⇒ ⇒ ⇒ **现在不动手**：

1. ⭕ **批 F（前端治理批）** ⇦ **本批** —— **`TODO-314`** 模板治理页（列表 + 5 个动作 + 状态徽标 + 错误码分流）
   ⇒ 连带 **`TODO-317`**（`AssetResponse` 加 `asset_subtype` ⇒ 改响应契约 ⇒ 滚 baseline）· **`TODO-312`** 并入
   ⇒ ⚠️ **后端要补一个端点**：`GET /project-templates` **只列 PUBLISHED** ⇒ 治理页看不到 DRAFT/PENDING
   ⇒ ⇒ ⇒ 计划推荐**新增** `GET /admin/project-templates`（不动既有端点）
2. ⭕ **夹具收敛续** —— **`TODO-320`**：`tests/services/**` 等目录仍可用 `client`（`TODO-141` 收口范围只有 `tests/api/v1/**`）
3. ⭕ **流程改进（低成本 · 高收益）** —— **`TODO-319`**：默认车道缺 PG 那样的 **skip fail-closed 闸**
   ⇒ 「绿灯可能是 `skip` 换来的」⇒ 车道结论必须写 **skip 数**并与上批对比
4. ⭕ **大件（单独排时间窗）**：`TODO-220` react-router v7（连带浏览器回归）· `TODO-287` 换 **trixie**
   （两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（登记 SPEC 修订）· `TODO-040` 图形层
5. ⭕ **镜像** `TODO-292` / `TODO-293` · **存量回填** `TODO-297`（**不得重写文件**）· **交人残留** `TODO-224`（RPO 无界）

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 121 轮 · **裁决实施批 E**（配置面批）· 2026-12-16 · **工作树未提交**）

| 段 | 落地 |
|---|---|
| **Task 0**（`TODO-141`）| `tests/api/v1/**` 迁 `strict_client`：**102 → 3** 文件（3 个带 `# client-ok:`）⇒ 棘轮 = **3**（只许降）⇒ ⚠️ 范围只有 `tests/api/v1/**` ⇒ 残余 `TODO-320` |
| **Task 1**（`TODO-206`）| 迁移 **`p10_023`**：单一真相源 = **`config_assets.status`（5 态）**· `project_templates.status` 降为**镜像列**（同事务双写）· 回填资产+版本（**派生 id** ⇒ 模板↔资产 1:1）· 退役 `ProjectTemplateStatus` |
| **Task 2** | 治理 service + **5 端点**（`POST /project-templates` + `/{id}/{submit\|approve\|publish\|obsolete}`）⇒ **SYSTEM_ADMIN 一人全权** · 一次一转移 · 响应 `ProjectTemplateSummary`（**零裸字段** ⇒ 基线 71 未涨）|
| **Task 3** | 代录闸（E6）：`proxy_allowed=False` ⇒ **403 `PROXY_NOT_ALLOWED`**；**`NULL` ⇒ 放行**（fail-open）⇒ 闸在 **service 层** ⇒ **端点零改动 ⇒ 契约零变化** |
| **Task 4**（`TODO-219`）| `select_autoescape(('html','htm','xml'))` ⇒ 扩展名判（`.j2/.txt` 关）· **删 B701 豁免**（台账 0 条）· SPEC 修订登记 `docs/PCS-NOTE-SPEC-template-governance-proxy-gate-2026-12-15.md`（**不动 `spec/`**）|
| **评审修复轮** | **CRITICAL 0 / HIGH 4** 同趟修完：**H1** 状态机本地闸（跳级 ⇒ 409 `TEMPLATE_BAD_TRANSITION`）· **H2** BEDD 摊平收 `model_dump()`（原先**整段默认值静默丢失**）· **H3** seed 走治理层（不建资产 ⇒ 模板**永远不可运营**）· **H4** 迁移主键**派生 id**（同名同版本**共用资产**）⇒ LOW 2 ⇒ `TODO-318` |
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7813**（基线 7791 ⇒ **+22** = Redis 起来后真跑的那批 · skip 401→386）· pcs_test **103** · **PG 63** · **E2E 56** · 视觉 **4** ⇒ 闸门 **12 条全 0**（SAST 高危 0 · 裸载荷 71 = 基线 · 迁移幂等 0/162）⇒ **两库 `alembic check` 各 0**（`p10_023 (head)` · 独立进程 · 直查库）⇒ 前端 typecheck/lint 0 + vitest **150 文件 / 1308** + 浏览器 **50/50** 路由全 200 · 控制台无 error |
| **台账/留痕** | `TODOS.md` **还开 43 / 已闭 251** ⇒ 新登记 **`TODO-314..320`** ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch5.md` ⇒ 缺陷 **bug-2389/2390/2391/2392** ⇒ cerebrum 补 **C** 一条（skip 数）+ 归档 C 最旧一条 |
| **前情** | 批 D（`TODO-240`）· 批 C（`TODO-238`）· 批 A/B 见 git log |

⚠️ **默认车道跑了 4 轮，前 3 轮全作废**（每轮都在跑测期间改了源）：① **36 failed**（漏补授权 ×4 文件 + SAST 自测与 E9 冲突 + 判定表没跟上新端点）② **3 failed**（漏补授权 ×1 文件）③ **8 failed**（漏补授权 ×1 文件，**且此前一直靠「Redis 没起 ⇒ skip」藏着**）⇒ **只有第 4 轮是权威值**。

---

## Context

- 分支 `main` · **工作树干净**（批 E 已提交 3 笔）· **未 push**（`origin/main` 仍 `4aa24eaf`）。
- ⚠️ **批 F 计划待批准**（7 条待裁见计划文末）⇒ 批准后才动手。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **车道用「独立日志 + 以 `EXIT=` 行为完成标记」** ⇒ 百分比行不是证据 ⇒ 别让两个进程写同一日志。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效**）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库**。
- ⚠️ 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）· 改契约 ⇒ 滚 `openapi-baseline.json` · 改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`（否则 `check_docs_complete.sh` 红）。
- ⚠️ `tests/api/v1/**` 新文件 ⇒ **`strict_client`**（`client` 把项目守卫 mock 成永远 True）⇒ 它**不补授权** ⇒ 须显式 `grant_actor_project("<token 的 sub>", project_id)` ⇒ 否则 404；⚠️ **迁移不能只改夹具名** ⇒ 逐例补授权（批 E 漏 **6** 个文件 ⇒ bug-2389/2391/2392）。
- ⚠️ **Redis 起着时 lane 才覆盖全** ⇒ 车道结论**必须写 skip 数**并与上批对比（⇒ `TODO-319`）。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件** · 规则类知识**并进已有条目** · **归档 ≠ 作废** · **别用行号引用**。
