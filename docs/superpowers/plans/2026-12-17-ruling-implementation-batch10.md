# 裁决实施批 J —— TODO-305 站内信通道 + TODO-316 判定口径

> **For agentic workers:** 按 Task 顺序执行；每 Task 走「先写测试 → 跑红 → 最小实现 → 跑绿 → 提交」。

**Goal:** 把 ADR-0025 的「+ 告警」接到**现有站内信通道**（TODO-305 闭），并修正 `config_assets` 垃圾判定的引用口径（TODO-316 部分闭）。

**Architecture:** 告警触发点唯一（`cia_engine._record_scan_outcome` 的 streak≥3 分支）⇒ 写 `notifications` 行（`InAppChannel`）⇒ **提交之后**才 `publish`（WS 推送）。不新增表、不新增通道实现、不改契约。

**Tech Stack:** FastAPI · SQLAlchemy async · alembic · Prometheus（不涉及）· vitest/MSW（不涉及）

**Spec:** `docs/adr/0055-notification-channel-options.md`（本批改 Status 为 accepted）· `docs/adr/0049-notification-and-todo-data-model.md`（补「修订记录」）· `docs/adr/0025-*.md`（不改正文）

## Global Constraints

- 通道 = **站内信**（用户 2026-12-17 裁决）⇒ **不加** `NotificationChannel` 协议方法、**不加**新表、**不改** openapi 契约（`kind` 列是 `String(40)`）。
- 推送（`publish`）**必须在 commit 之后**（ADR-0049 §①）⇒ ⇒ ⇒ `notify_role` 只 flush。
- 收件人 = 项目内**全局角色 `DESIGNER`** 且有该项目授权（`resolve_role_recipients` 语义）⇒ 零人 ⇒ 静默（`notify_role` 不抛）。
- `NotificationKind` 加第 5 个成员 ⇒ **先回 ADR-0049 补记**（该枚举 docstring 明写此纪律）⇒ ⇒ ⇒ **ADR-0055 改 Status**。
- 去重口径 = **仅「状态首次进入 NEED_RECALC」时发一次**（`already` 判定已在代码里）⇒ ⇒ ⇒ 不重复刷屏。
- TODO-316：**本批不删任何数据**（用户 2026-12-17 裁决「全留」）⇒ 只改**报告口径**。
- 口令只走 `DATABASE_URL` 环境变量；**不 push**；**不改 `spec/` 原件**。

## Review Focus

- 设备已处于 NEED_RECALC 时再失败 ⇒ **不得**重复发通知（刷屏）—— 用例：第二次 streak 提升时不产生通知行。
- 无人有 `DESIGNER` 角色 ⇒ **不抛异常**、不写行 —— 用例：项目无授权用户时零通知、扫描仍成功。
- 通知行与 `audit_logs` 同一事务 ⇒ 审计写失败时通知**不得**已落库 —— 用例：审计写抛异常 ⇒ 该轮无通知行。
- worker 里 commit **失败** ⇒ **不得**推送（phantom notification）—— 用例：commit 抛异常 ⇒ `publish` 未被调用。
- 残留行自引用（asset ← 兄弟 template_file）⇒ 判**可删**；业务表引用 ⇒ 判**不可删** —— 用例各一。

---

### Task 1 · TODO-316 判定口径修正

**Files:**
- Modify: `pcs-backend/scripts/report_config_asset_garbage.py`
- Test: `pcs-backend/tests/scripts/test_report_config_asset_garbage.py`（新建）

**Interfaces:**
- Consumes: 现有 8 张子表引用统计逻辑
- Produces: 报告新增一节「真引用」——引用者本身属候选集（残留行）时**不计**为引用

- [ ] **Step 1: 写失败测试**：候选 asset 只被同属候选集的 `template_files` 行引用 ⇒ 判「零真引用（可删）」；被 `config_versions` 引用 ⇒ 判「有真引用（不可删）」。
- [ ] **Step 2: 跑测试 ⇒ 失败**（当前逻辑把兄弟残留算成引用）
- [ ] **Step 3: 实现**：判定引用时先查「引用者的 asset_id 是否也在候选集」⇒ 是 ⇒ 跳过
- [ ] **Step 4: 跑测试 ⇒ 通过**
- [ ] **Step 5: 对真库跑一次报告** ⇒ 输出「可删（零真引用）= 1276（pcs）/ 34（pcs_test）」，**不删**
- [ ] **Step 6: 提交**

### Task 2 · ADR 裁决落纸

**Files:**
- Modify: `docs/adr/0055-notification-channel-options.md`（Status → accepted · 记用户裁决 2026-12-17）
- Modify: `docs/adr/0049-*.md`（**追加**「修订记录」段：第 5 个 kind 的依据 —— 不改正文）
- Modify: `docs/adr/README.md`（0055 摘要改「accepted」）

- [ ] **Step 1**: 0055 补「裁决」段（通道 = 站内信 · 收件人 = DESIGNER · 去重 = 首次 · kind = `EQUIPMENT_NEED_RECALC`）⇒ Status `accepted`
- [ ] **Step 2**: ADR-0049 追加「修订记录」
- [ ] **Step 3**: README 清单行同步
- [ ] **Step 4**: 提交

### Task 3 · 告警接站内信

**Files:**
- Modify: `pcs-backend/app/core/enums.py`（`NotificationKind` 加 `EQUIPMENT_NEED_RECALC`）
- Modify: `pcs-backend/app/services/cia_engine.py`（`_record_scan_outcome` 发通知 + 收集 pending）
- Modify: `pcs-backend/app/workers/cia_tasks.py`（commit 之后 `publish`）
- Modify: `pcs-frontend/src/api/notifications.ts`（kind 文案/颜色映射 + 「四值」注释改五值）
- Test: `pcs-backend/tests/services/test_cia_alert_notification.py`（新建）

**Interfaces:**
- Consumes: `notify_role(db, role, kind, title, body, detail, project_id)`（既有）
- Produces: `CIAEngine.pending_notifications`（`list[NotificationPayload]`，只读属性）

- [ ] **Step 1: 写失败测试**（4 条，见 Review Focus 第 1/2/3 条）
- [ ] **Step 2: 跑测试 ⇒ 失败**
- [ ] **Step 3: 实现**（枚举 + `_record_scan_outcome` 分支 + engine 收集 pending）
- [ ] **Step 4: 跑测试 ⇒ 通过**
- [ ] **Step 5: worker 侧 commit 后 publish**（失败则不推）+ 对应用例
- [ ] **Step 6: 前端 kind 映射** + `npm run typecheck` / `lint` / `test`
- [ ] **Step 7: 提交**

### Task 4 · 批末闸门 + 台账

- [ ] **Step 1: 五条车道逐条跑**（默认 / PG / E2E / pcs_test / 视觉）⇒ 逐条写「跑没跑 + 多少 passed + skip 数」
- [ ] **Step 2: 16 条仓内闸门逐条跑** ⇒ 逐条写退出码
- [ ] **Step 3: 两库 `alembic check`**（独立进程 + 直查库）
- [ ] **Step 4: 前端三闸 + 浏览器回归**
- [ ] **Step 5: QA 报告**落 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-17-ruling-batch10.md`（gitignored）
- [ ] **Step 6: `TODOS.md`**（TODO-305 闭 / TODO-316 闭 ⇒ **偏离原计划**：原写「部分闭」⇒ 用户裁决「全留，只修判定口径」⇒ 删除动作取消 ⇒ 两条都闭）⇒ `slim_todos.py --write` ⇒ `check_todo_ledger.py` exit 0
- [ ] **Step 7: `cerebrum.md` + `buglog.json`（带 `fix_commit`）+ `STATUS.md`（`/handoff`）**
- [ ] **Step 8: commit（不 push）**

---

## 尚未解决的问题

1. **收件人只发 `DESIGNER`** ⇒ 项目里若只有 `SYSTEM_ADMIN` 在管设备 ⇒ 他收不到（`resolve_role_recipients` 只认**全局角色**）⇒ 是否要追加第二个角色（`PROCESS_CONTROLLER`？）**待产品裁**。
2. **通知只在「首次进入 NEED_RECALC」时发** ⇒ 设备**长期**不重算 ⇒ 只提醒一次 ⇒ 是否需要周期性重提醒**待裁**。
3. **前端 kind 文案是硬编码映射**（`src/api/notifications.ts`）⇒ 后端新增第 5 个 kind ⇒ 前端必须同步 ⇒ 存在「后端加了前端没加 ⇒ 显示空白」的漂移面（本批只手工同步，无自动棘轮）。
4. **TODO-316 的 1276 + 34 对残留仍在库里**（用户裁决「全留，只修判定口径」）⇒ ⇒ ⇒ **删除动作已取消**（本批不删任何数据）⇒ ⇒ ⇒ 期间 `template_version_seq` 的全局 `max` 仍被这些行**顶住**（历史遗留 ⇒ 新建模板的起始序号会偏大）⇒ ⇒ ⇒ **清理仍是待人裁的独立动作**。
5. **ADR-0025 的告警目前只在设备联动清扫路径（worker 5 分钟 cron）上产生** ⇒ API 触发的扫描路径（`change_impact`）**不产生**该通知（该路径不走 `_record_scan_outcome`）⇒ 是否要补**待裁**。
