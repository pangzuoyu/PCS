# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **135** 轮 ·
> **`TODO-039` 闭** ⇒ 残余 32 裸字段 **32 → 0** · 基线 `0` · 裸字段 **178/178（100.0%）** ·
> 台账 **还开 32 / 已闭 299 / 归档 274** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8170 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 11 条仓内闸门全 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_032`）·
> 前端 typecheck/lint 0 · vitest **166 / 1416** · `api:check` 0 · `api:audit-types` 0（MANUAL 0）·
> 浏览器 login 200 → **11** 受影响路由可达 · 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 4 已彻底收口（含 `TODO-039`）· 等待用户指定下一批**

- 批 4：**4a** `a37d19cd`（裸字段 71 → 50）· **4b** `39d2811d` · **4c** `d6eba2fa`（`TODO-289` 闭）·
  **4d** `27106a8f`（`TODO-040` 闭）· **残余清理** `961b4df3`（A6 / 闸口径 / ORM / flake）·
  **TODO-039 闭**（本轮：27 个 `dict[str, JsonValue]` + 5 个具体值 map + `ValidationError.ctx` 后处理 · 32 字段回归测试）。
- 下一候选（待用户定）：`PsvResult`（DICT-009 第三部分 10 键）· 批 3/2 遗留
  （`TODO-350`~`354` · `TODO-306`/`301`③/`341`/`338`/`346`/`348`）。
- HEAT `ache_data_sheet_json` 无透传载体（`GET /heat/{id}` 与报表可输出）。

### 待人裁

（无）

---

## ✅ Done（第 135 轮 · **`TODO-039` 残余 32 裸字段清零** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **TODO-039** | 残余 32 个裸 object/array → 27 个 `dict[str, JsonValue]` · 5 个具体值类型 map（`dict[str,float]` 组分/耗量 · `dict[str,list[str]]` orphan_records · `dict[str,str]` 管段）· 框架 `ValidationError.ctx` 由 `type_framework_validation_error_ctx` 补类型 |
| **闸门** | `BASELINE_BARE_FIELDS` **32 → 0** · 实测 **178/178（100.0%）· 491 schemas · 0 裸** · 新增 32 字段回归测试逐字段钉住 |
| **契约** | `openapi.json` / `openapi.snapshot.json` / `api.d.ts` 重生成 · `gate_08_openapi_contract.sh` exit 0 · 前端 `api:check` / `api:audit-types`（MANUAL 0）通过 |
| **验证** | 五车道逐条绿（默认 8170 / skip 394 = 预算 · PG 66 · E2E 56 · pcs_test 104 · 视觉 4）· 11 条仓内闸门全 exit 0 · 两库 alembic 独立进程 0 + 直查 `p10_032` |
| **浏览器** | login 200 → mock 登录 200 → 11 受影响路由可达 · 0 console error · 0 非预期 4xx/5xx |
| **台账** | 闭 `TODO-039` · 还开 32 / 已闭 299 / 归档 274 · `check_todo_ledger.py` exit 0 · 无新增 TODO |
| **前情** | 批 4 `a37d19cd`/`39d2811d`/`d6eba2fa`/`27106a8f`/`961b4df3` · 批 3 `3e7d5eb3` · 批 2 `d445c34b` · 批 1 `8cf98409` |
| **报告** | `.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4-todo039.md`（本机）|

⚠️ **未 push**（按用户指令）。

---

## Context

- 分支 `main` · 本轮提交待落（`fix(batch4): 残余 32 裸字段归零（TODO-039 闭）`）· **未 push**。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（本轮未增删模块，`check_docs_complete.sh` 已验一致）。
- ⚠️ **`JsonValue` 只是契约类型**（运行时仍是普通 dict/list/primitive）；`dict[str, JsonValue]` 使闸门认为已类型化 map。
