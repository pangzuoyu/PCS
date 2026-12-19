# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **136** 轮 ·
> **批 5 / 批 2/3 遗留清理** 闭 **5** 条：`TODO-350`/`352`/`337`/`344`/`351` ·
> 台账 **还开 27 / 已闭 304 / 归档 279** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8174 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 11 条仓内闸门全 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_032`）·
> 前端 typecheck/lint 0 · vitest **167 / 1419** · `api:check` 0 · `api:audit-types` 0（MANUAL 0）· `npm audit` **0** ·
> 浏览器 login 200 → 未知路由 404 页 + 受影响路由 200 · 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 5 已收口 · 剩余批 2/3 条目多待人裁 · 等待用户裁决/指定下一批**

- 批 5 提交：`97f86d62`（350/352）→ `e42675a9`（337/344）→ `92107136`（351）→ 本批文档锚点修复提交。
- 下一步候选：处理待裁的批 2/3 遗留（`TODO-301`/`342`/`343`/`345`/`339`/`340`/`341`/`306`/`334`~`336`/`338`/`327`~`333`/`346`/`348`）·
  `TODO-353`（预览计数后端化，独立批）· `TODO-354`（LDAP 前端表单，「另议」）· `PsvResult` DICT-009 第三部分 10 键。
- HEAT `ache_data_sheet_json` 无透传载体（`GET /heat/{id}` 与报表可输出）。

### 待人裁

- 批 2/3 剩余条目大多标注「待人裁」⇒ 未擅自决定（见 `TODOS.md` 还开 27 条）。

---

## ✅ Done（第 136 轮 · **批 5 / 批 2/3 遗留 5 条** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **TODO-350/352** | 来源词表抽 JSON 并与后端对齐（跨仓 AST 守卫）· `*` 未知路由 → `NotFoundPage` 404 页 · `user-guide.md §3.10` 补 `/*` 锚点 |
| **TODO-337/344** | `LineageTracker.latest_baseline_many()` 批量取基线（去 N+1）· 跳过无 `hash` 的 CIA 标注行（不再遮蔽 CALC 基线）· +2 用例 |
| **TODO-351** | 前端构建链升级（Vite 8.4.4 · Vitest 5.1.2 · ESLint 10 flat config）· `npm audit` **21 → 0** · RF-6 `waitFor` 5000ms 防 flake |
| **闸门** | 首次 `check_docs_complete.sh` 抓 `/*` 缺锚点 ⇒ 修复后 **11 条全 exit 0** · 裸字段 **178/178（100%）** · `alembic check` 两库独立进程 0 + 直查 `p10_032` |
| **验证** | 五车道逐条绿（默认 8174 / skip 394 = 预算 · PG 66 · E2E 56 · pcs_test 104 · 视觉 4）· 前端 167 文件 / 1419 用例 · `npm audit` 0 |
| **浏览器** | login 200 → dashboard · 未知路由 404 页 · `/equipment-list` 3/3 行 · `/sim/streams` `/deliverables/signature-matrices` `/pms` `/pipe-net` 200 · 0 console error · 0 非预期 4xx/5xx |
| **台账** | 闭 5 条（350/352/337/344/351）· 还开 27 / 已闭 304 / 归档 279 · `check_todo_ledger.py` exit 0 · 无新增 TODO |
| **前情** | 批 4：`a37d19cd`/`39d2811d`/`d6eba2fa`/`27106a8f`/`961b4df3`/`0c5aaa76` · 批 3 `9158be81` · 批 2 `d445c34b` · 批 1 `8cf98409` |
| **报告** | `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch5.md`（本机）|

⚠️ **未 push**（按用户指令）。

---

## Context

- 分支 `main` · 批 5 末提交 `92107136` + 文档锚点提交 · **未 push**。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（本轮未增删模块，`check_docs_complete.sh` 已验一致）。
- ⚠️ **`JsonValue` 只是契约类型**（运行时仍是普通 dict/list/primitive）；`dict[str, JsonValue]` 使闸门认为已类型化 map。
- ⚠️ **前端 ESLint 10 = flat config**（`pcs-frontend/eslint.config.js`）· 本批起无 `.eslintrc.cjs`。
