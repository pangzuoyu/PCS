# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-20（第 **140** 轮 ·
> **批 9 / TODO-353 预览计数后端化** · 闭 **1** 条：`TODO-353` ·
> 台账 **还开 11 / 已闭 320 / 归档 295** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8249 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 9 条仓内闸门 + G-08 exit 0 · 两库 `alembic check` 独立进程各 0（直查均 `p10_034`）·
> 前端 typecheck/lint 0 · vitest **167 / 1425** · `api:check` 0 · `api:audit-types` 0（MANUAL 0）·
> 浏览器 login 200 → 8 路由 200（含发布向导、404 页）· 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 9 已收口 · 剩余 11 条还开 Todo 待用户指定下一批**

- 批 9 改动：新增只读 `GET /api/v1/equipment-list/publish/preview?project_id=...`（`PublishWindowSnapshot` · 与发布闸同判据 · `assess_publish_window(lock=False)` 不加行锁）· 前端删除 `summarize`/判据常量改调后端预览 · 四类计数含「来源未知」显示真实数字 · 跨仓守卫扩到角色/判据来源/前端不得复刻 · OpenAPI 283 paths / 491 schemas 已同步。
- 尚未解决：其余 11 条维持既有裁决/待裁状态（TODO-350 来源筛选 6 vs 8 仍开）；`util-linux` 3 HIGH 为已知上游残余。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-20-batch9.md`（本机）。

### 待人裁 / 约束

- **未 push**（按用户指令）。
- 批 7 提交：`3d5f1c95` · 批 8 提交：`0f68b6d0`；批 9 改动本地提交，待 push 指令。

---

## ✅ Done（第 140 轮 · **批 9 / TODO-353** · 2026-12-20）

| 段 | 落地 |
|---|---|
| **后端只读预览** | `publish.py::assess_publish_window(..., lock=False)` + `equip_list.py::preview_equipment_list_publish`：权限与发布一致（全局角色回落项目角色 → 项目守卫 404），复用发布闸判据不加锁 |
| **前端删复刻** | `equipListApi.preview()`；页面直接渲染快照四类计数（来源未知真实数字），删除 `summarize` 与判据常量、下界提示；mock 复用 `buildPublishWindow` |
| **跨仓守卫** | 发布/预览角色一致 · 预览 AST 复用 `assess_publish_window(lock=False)` + `to_window_snapshot` · 前端不得含判据 token 且须调 `equipListApi.preview` |
| **守卫矩阵** | 新预览端点加入 `test_guard_matrix_strict.py::POSITIVE_CASES`（首轮 skip 395 ⇒ 修后 394，**未抬预算**）|
| **契约/文档** | 导出 OpenAPI 并同步 baseline/snapshot/`api.d.ts`；更新 publish wizard NOTE；关 TODO-353 并归档；新增批 9 计划文档 |
| **验证** | 默认 8249 / skip 394（= 预算）· PG 66 · E2E 56 · pcs_test 104 · 视觉 4 · 前端 167/1425 · 各闸/G-08 exit 0 · 两库 alembic check 0（`p10_034`）|
| **台账** | 闭 1 条（353）· 还开 11 / 已闭 320 / 归档 295 · `check_todo_ledger.py` exit 0 · 无新增 TODO |

---

## Context

- 分支 `main` · 本批改动已本地提交 / **未 push**（等用户指令）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**；新增带项目守卫端点先进 `POSITIVE_CASES`（见 cerebrum 批 9 教训）。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `scripts/pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ 新增 ORM 列后：**迁移 + `schema_compact_orm.md` + 前端状态机 seed** 都可能漂移；哈希相关列需同时排除出 `record_hash`/`content_hash`（见 cerebrum「CIA 哈希基线」）。
- ⚠️ 本机端口 8000 是 `mineru-api` ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ 改 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成。
- ⚠️ 前端 ESLint 10 = flat config（`pcs-frontend/eslint.config.js`）· 无 `.eslintrc.cjs`。
