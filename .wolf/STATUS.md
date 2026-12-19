# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **134** 轮 ·
> **批 4 残余清理收口** ⇒ 台账 **还开 33 / 已闭 298 / 归档 273** ⇒ 闭 5 条
> `TODO-026` / `347` / `355` / `356` / `357` · `TODO-039` 仍开（残余 **32** 裸字段）·
> 五车道逐条绿（默认 **8169 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 11 条仓内闸门全 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_032`）·
> 前端 typecheck/lint 0 · vitest **166 / 1416** · `api:check` 0 · `api:audit-types` 0（MANUAL 0）·
> 浏览器 8 路由 200 · 0 console error · **无新增 TODO** · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 4 已彻底收口 · 等待用户指定下一批**

- 批 4 主体：**4a** `a37d19cd`（裸字段 71 → 50）· **4b** `39d2811d`（`data_sheet_json` 7/12）·
  **4c** `d6eba2fa`（85 类型全契约 · `TODO-289` 闭）· **4d** `27106a8f`（PIPE_NET · `TODO-040` 闭）·
  **残余清理**（本轮）：A6 六簇 `result` 具名模型（`app/schemas/calc_results.py`）· 裸字段 **50 → 38 → 32**
  （新增 `_has_typed_map` 口径）· `PipeClass.sch_series_json: dict[str,str]` · RF-6 等 footer 挂载 · 契约/前端 mock 同步。
- 下一批候选（待用户定）：`TODO-039` 残余 **32** 裸字段（下一步 `PSV` DICT-009 第三部分 10 键）·
  批 3/2 遗留（`TODO-350`~`354` · `TODO-306`/`301`③/`341`/`338`/`346`/`348`）。
- `TODO-026` 已闭：7 落地 + 8 裁决不做（5 现有同形列 · 2 无 DICT 章节 · 1 HEAT 无 `data_sheet_json` 透传载体）。

### 待人裁

（无）—— 原 `TODO-356` 口径（已裁「类型化 map 不算裸」）、`TODO-347` flake（改等挂载不加超时）均已落。

---

## ✅ Done（第 134 轮 · **批 4 残余清理** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **A6 六簇** | 新建 `pcs-backend/app/schemas/calc_results.py`；pump / pipe / flash / psv / sep_equip / vessel `result` 改具名模型（`PayloadBase` `extra=allow` + `exclude_if=none_is_absent`）· `TODO-355` 路径订正为 `POST /pipe/calc-chain`（原写 `/pipe-net/solve` `edge_flows`）|
| **裸字段闸** | `check_openapi_payload_coverage.py` 新增 `_has_typed_map` · 基线 **50 → 32** · 实测 **146/178（82.0%）· 490 schemas · 32 裸** |
| **TODO-357** | `config_domain.py` `sch_series_json: Mapped[dict[str, str]]` + 测试 + fixture 同步 |
| **TODO-347** | `ProjectTemplatePage.test.tsx` 先 `waitFor` `.ant-modal-footer .ant-btn-primary` 再点（未放宽超时）|
| **TODO-026** | 7 落地 + 8 裁决不做写入 NOTE §2/§7；**HEAT 口径订正**：有 `import-htri`/`weight-estimate` 但无 `ache_data_sheet_json` 透传载体；`GET /heat/{id}` 与报表 `HEAT_RESULTS` 仍可输出数据表 |
| **前端** | 契约重生成 + mock 补全（vessel / sep-equip / psv）· 全绿 |
| **闸门** | 11 条全 exit 0 · 两库 alembic 独立进程 0 + 直查 `p10_032` · 浏览器 login 200 → 8 路由 200 · 0 console error |
| **前情** | 批 4 主体 `a37d19cd`/`39d2811d`/`d6eba2fa`/`27106a8f` · 批 3 `3e7d5eb3` · 批 2 `d445c34b` · 批 1 `8cf98409` |
| **报告** | `.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4-cleanup.md`（本机）|

⚠️ **未 push**（按用户指令）。

---

## Context

- 分支 `main` · 工作树本轮参考提交 `fix(batch4): 清理批 4 残余` · **未 push**。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（本轮 368 modules）。
- ⚠️ **新表接 `finalize_calc_record` 先补 `record_hash` 列** · **必须先 flush 再收口**（CLAUDE.md 计算落库约定）。
