# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-20（第 **139** 轮 ·
> **批 8 / 发布与签署矩阵** 闭 **6** 条：`TODO-327` / `332` / `333` / `334` / `335` / `346` ·
> 台账 **还开 12 / 已闭 319 / 归档 294** · **无新增 TODO** ·
> 五车道逐条绿（默认 **8240 / 394 skipped = 预算** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**）·
> 12 条仓内闸门 exit 0 · 两库 `alembic check` 独立进程各 0（直查均 `p10_034`）·
> 前端 typecheck/lint 0 · vitest **167 / 1424** · `api:check` 0 · `api:audit-types` 0（MANUAL 0）·
> 浏览器 login 200 → 7 路由 200（含 404 页）· 0 console error · **未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 8 已收口 · 剩余 12 条还开 Todo 待用户指定下一批**

- 批 8 改动：AI 角色不足独立码 `AI_PROJECT_ROLE_FORBIDDEN` · 批准链矩阵豁免 11 值 `version_purpose` 校验（签发矩阵仍严格）· 签署矩阵页拆「批准链绑定 / 签发绑定」两页签且批准链隐藏版本目的 · 设备台账两阶段发布段 B 复核指纹（409 `EQUIP_LIST_LEDGER_CHANGED`）· 交付物列表/详情标注 `superseded` / `superseded_by_deliverable_id` · 前端「现行状态」列。
- 尚未解决：其余 12 条维持既有裁决/待裁状态；`util-linux` 3 HIGH 为已知上游残余。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-20-batch8.md`（本机）。

### 待人裁 / 约束

- **未 push**（按用户指令）。
- 批 7 提交：`3d5f1c95`；批 8 改动本地提交，待 push 指令。

---

## ✅ Done（第 139 轮 · **批 8 / 发布与签署矩阵 6 条** · 2026-12-20）

| 段 | 落地 |
|---|---|
| **TODO-346** | AI 端点角色不足改独立码 `AI_PROJECT_ROLE_FORBIDDEN`（通用 `PROJECT_ROLE_FORBIDDEN` 保留给矩阵绑定）；前端 `errors.ts` 按码分流 |
| **TODO-327/332** | 批准链矩阵（`doc_type == "RECORD"`）豁免 11 值 `version_purpose`；签发矩阵仍严格；`DEFAULT_RECORD_3_LEVEL` 注释明确仅批准链默认；文档同步 |
| **TODO-333** | 签署矩阵页拆两页签「批准链绑定 / 签发绑定」；批准链矩阵隐藏版本目的字段并显示豁免提示 |
| **TODO-334** | 交付物列表/详情新增 `superseded` / `superseded_by_deliverable_id`（`EQUIP_LIST` 按项目×类型最新为现行版）；前端进度页加「现行状态」列 |
| **TODO-335** | 设备台账两阶段发布：段 A 存 `equipment_ledger_hash`，段 B 内容闸后比对，变化 409 `EQUIP_LIST_LEDGER_CHANGED`；旧版本无指纹跳过 |
| **验证** | 默认 8240 / skip 394（= 预算）· PG 66 · E2E 56 · pcs_test 104 · 视觉 4 · 前端 167/1424 · 各闸 exit 0 |
| **台账** | 闭 6 条（327/332/333/334/335/346）· 还开 12 / 已闭 319 / 归档 294 · `check_todo_ledger.py` exit 0 · 无新增 TODO |
| **前情** | 批 7：`3d5f1c95` · 批 6：`f7be1216` · 批 5：`97f86d62` 等 |

---

## Context

- 分支 `main` · 本批改动已本地提交 / **未 push**（等用户指令）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `scripts/pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道** · **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ 新增 ORM 列后：**迁移 + `schema_compact_orm.md` + 前端状态机 seed** 都可能漂移；哈希相关列需同时排除出 `record_hash`/`content_hash`（见 cerebrum「CIA 哈希基线」）。
- ⚠️ 本机端口 8000 是 `mineru-api` ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ 改 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成。
- ⚠️ 前端 ESLint 10 = flat config（`pcs-frontend/eslint.config.js`）· 无 `.eslintrc.cjs`。
