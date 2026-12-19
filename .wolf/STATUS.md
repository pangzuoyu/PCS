# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **138** 轮 ·
> **批 7 / 无血缘模块 hash 快照基线** 闭 **2** 条：`TODO-336` / `TODO-306` ·
> 台账 **还开 18 / 已闭 313 / 归档 288** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8234 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 12 条仓内闸门 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_034` · 5 表新列存在）·
> 前端 typecheck/lint 0 · vitest **167 / 1419** · `api:check` 0 · `api:audit-types` 0（MANUAL 0） ·
> 浏览器 login 200 → 6 路由 200（含 404 页）· 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 7 已收口 · 剩余 18 条还开 Todo 待用户指定下一批**

- 批 7 改动：5 张结果表（CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL / HEAT）新增 `hash_snapshot` 扫描基线列（迁移 `p10_034`）· CIA 扫描无血缘基线时回退快照比对（`compute_content_hash`）· 写入侧统一定版 · 38 条新用例。
- 尚未解决：其余 18 条维持既有裁决/待裁状态；`util-linux` 3 HIGH 为已知上游残余。
- 其他候选：`TODO-353`（预览计数后端化，独立批）· `TODO-354`（LDAP 前端表单，「另议」）· `PsvResult` DICT-009 第三部分 10 键。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch7.md`（本机）。

### 待人裁 / 约束

- **未 push**（按用户指令）。
- 批 6 提交：`f7be1216`（已 push）；批 7 改动本地提交，待 push 指令。

---

## ✅ Done（第 138 轮 · **批 7 / 无血缘模块 hash 快照基线 2 条** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **TODO-336/306** | 5 表加 `hash_snapshot`（可空 String(64)）· 迁移 `p10_034`（含列注释）· 存量 NULL 首扫播种、STALE 不自动恢复、标 STALE 后推进快照 |
| **快照口径** | 存 `compute_content_hash`（避免状态流转假 STALE）· 列排除出 `record_hash` / `content_hash` / `_compute_hash`（既有基线不漂移）|
| **写入侧** | `finalize_calc_record` 统一盖快照（含 HEAT 两条路径）· `CvService.persist_calculate` · COOL_TOWER/PSYCHRO/OPEN_CHANNEL PATCH 更新后重盖（仅此 3 模块有更新端点）|
| **验证** | 默认 8234 / skip 394（= 预算）· PG 66 · E2E 56 · pcs_test 104 · 视觉 4 · 前端 167/1419 · 新增 38 用例 |
| **闸门** | 12 条仓内闸门全 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_034` · 5/5 列）· 迁移幂等 0 violations / 173 · 裸字段 0 |
| **台账** | 闭 2 条（306/336）· 还开 18 / 已闭 313 / 归档 288 · `check_todo_ledger.py` exit 0 · 无新增 TODO |
| **前情** | 批 6：`f7be1216` · 批 5：`97f86d62`/`e42675a9`/`92107136` · 批 4：`a37d19cd` 等 |

---

## Context

- 分支 `main` · 本批改动已本地提交 / **未 push**（等用户指令）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ 新增 ORM 列后：**迁移 + `schema_compact_orm.md` + 前端状态机 seed** 都可能漂移；哈希相关列需同时排除出 `record_hash`/`content_hash`（见 cerebrum「CIA 哈希基线」）。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**。
- ⚠️ **前端 ESLint 10 = flat config**（`pcs-frontend/eslint.config.js`）· 无 `.eslintrc.cjs`。
