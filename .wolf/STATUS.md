# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **137** 轮 ·
> **批 6 / 状态联动与自动恢复** 闭 **7** 条：`TODO-301`/`342`/`343`/`345`/`339`/`340`/`341` ·
> 台账 **还开 20 / 已闭 311 / 归档 286** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8196 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 12 条仓内闸门 exit 0 · 两库 `alembic check` 独立进程各 0（直查 `p10_033` · 新列存在）·
> 前端 typecheck/lint 0 · vitest **167 / 1419** · `api:check` 0 · `api:audit-types` 0（MANUAL 0） ·
> 浏览器 login 200 → 6 路由 200（含 404 页）· 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 6 已收口 · 剩余 20 条还开 Todo 待用户指定下一批**

- 批 6 改动：状态机同状态矩阵 + 撤销 `CHANGE_PENDING→CHANGED` 联动 · 内容哈希自动恢复（TODO-342/343）· 人工恢复联动设备（TODO-345）· 作废前状态留存/回填（TODO-339）· 新迁移 `p10_033`。
- 尚未解决：`TODO-336`（4 个模块缺少血缘基线，按裁决保留）；其余还开 20 条维持既有裁决/待裁状态。
- 其他候选：`TODO-353`（预览计数后端化，独立批）· `TODO-354`（LDAP 前端表单，「另议」）· `PsvResult` DICT-009 第三部分 10 键。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch6.md`（本机）。

### 待人裁 / 约束

- **未 push**（按用户指令）。
- 批 5 提交：`97f86d62` / `e42675a9` / `92107136`（已 push）；批 6 改动**未提交**，待 review/提交指令。

---

## ✅ Done（第 137 轮 · **批 6 / 状态联动与自动恢复 7 条** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **TODO-343/342** | `compute_content_hash`（排除工作流列）· 重算落库比对旧 STALE 基线，相同恢复旧记录（原位/追加行）· 带 `content_hash` 的基线扫描不再推断恢复 |
| **TODO-345** | 显式人工 `RESOLVE_STALE_NO_CHANGE` 传播同项目设备 `CHECKED` |
| **TODO-339** | 作废联动前保存 `equipment_status_before_obsolete` · 恢复端点回填并清空 · 迁移 `p10_033`（两库已应用并直查列存在）|
| **TODO-340/341** | 补齐设备×来源同状态直连矩阵 · 撤销 `CHANGE_PENDING→CHANGED` 联动边 · 来源 `CHANGE_PENDING` ⇒ 设备不动 |
| **闸门** | 模块依赖图重生成 · 状态机 seed 重生成（26 迁移）· `schema_compact_orm.md` 重生成 · 12 条仓内闸门全 exit 0 · 裸字段 0 · 迁移幂等 0 violations / 172 |
| **验证** | 五车道逐条绿（默认 8196 / skip 394 = 预算 · PG 66 · E2E 56 · pcs_test 104 · 视觉 4）· 前端 167 文件 / 1419 用例 |
| **首轮失败** | 默认车道 3 failed：seed 漂移 / compact ORM 漂移 / `CostEstResult` 无 `sign_status` 误入恢复 ⇒ 已修并全量复跑绿 |
| **台账** | 闭 7 条（301/342/343/345/339/340/341）· 还开 20 / 已闭 311 / 归档 286 · `check_todo_ledger.py` exit 0 · 无新增 TODO |
| **前情** | 批 5：`97f86d62`/`e42675a9`/`92107136` · 批 4：`a37d19cd` 等 · 批 3 `9158be81` · 批 2 `d445c34b` · 批 1 `8cf98409` |

---

## Context

- 分支 `main` · 本批改动**未提交 / 未 push**（等用户指令）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ 新增 ORM 列后：**迁移 + `schema_compact_orm.md` + 前端状态机 seed** 都可能漂移，默认车道有守卫用例会红。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**。
- ⚠️ **前端 ESLint 10 = flat config**（`pcs-frontend/eslint.config.js`）· 无 `.eslintrc.cjs`。
