# STATUS — PCS

> Last updated: 2026-12-30（后端-only 计算接 API：批 A + 批 B 落地 · **未 commit/push**）。
> 规则类知识见 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **等待用户验收批 A/B，或确认开批 C**

- 计划：`docs/superpowers/plans/2026-12-29-backend-only-calc-api-frontend.md`。
- 批 A（PSV 5 表/15 端点/4 页）+ 批 B（pipe 12 表/36 端点/`PipeComputePage` 扩展计算 6-Tab 面板）已完成，未 commit。
- 批 C（尚未开始）：其余 5 模块 6 表 18 端点 + 1 参考端点 + 6 页（浪涌 / 三相分离器 / AS 2360 ×2 / 限制装置 HEM+页 / 塔曲线）。
- QA 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-30-backend-only-calc-batchA.md` · `…-batchB.md`。

---

## ✅ Done（本轮 · 2026-12-30）

| 段 | 落地 |
|---|---|
| **批 B 后端** | 12 入口 / 36 端点（`/api/v1/pipe/*`）· 12 表迁移 `p10_044` · `pipe_calc_persist.py`（`finalize_calc_record` 收口）· registry 44 类 |
| **批 B 前端** | `src/api/pipeCalc*.ts` · `pages/pipe/pipeExtraConfig.ts` / `PipeExtraEntry.tsx` / `PipeExtraPanel.tsx` 挂入 `PipeComputePage`「扩展计算」Tab · mock 36 端点 · `PipeExtraPanel.test.tsx` |
| **车道（串行）** | 默认 **9051 passed / 469 skipped / 0 failed**（预算 469）· PG **67** · E2E **56** · 视觉 **4** · 前端 vitest **200 files / 1671 passed** · typecheck/lint clean |
| **迁移** | `pcs` / `pcs_test` 独立进程直查均 `p10_044` 且目标列在 · `alembic check` 两库 exit 0 · idempotency 0 violations（183） |
| **闸门** | OpenAPI 356 paths/643 schemas · `check_docs_complete.sh` exit 0（含 TODO 台账 0 开 332 闭）· payload coverage exit 0 · SAST/alert/api-drift 全绿 |
| **浏览器** | 5173 real-backend：12 入口 calculate 200 · 单相/串联保存 201 + 列表 200 + 提交校审 200 · 壁厚查许用应力 200 |
| **文档** | `user-guide.md` §3.3 · `CHANGELOG.md` ×2 · `README.md` · `TODOS.md` 新增 `TODO-358`（LOW，既有 `InputNumber addonAfter` 弃用告警） |
| **TODO-358 关闭** | `PipeComputePage.tsx` / `PumpComputePage.tsx` `addonAfter="个"` → `suffix="个"`；`NumField` 移除未用 prop；`TODOS.md` 0 开 332 闭（归档同步） |
| **批 A 遗留收尾** | 旧路由 `/psv/api2000-normal-venting` · `/psv/api2000-emergency` `<Navigate replace>` 到合并页对应 Tab（`BreathingValveHubPage` 支持 `?tab=`）；`user-guide.md` 补锚点 |
| **审批流 mock + e2e** | 新增 `src/mocks/domains/approvalStore.ts`（两级 CHECKER→APPROVER 状态机）· `signFlow.ts` 接入 · `psvCalc.ts` 5 类型保存后注册 · 新增 `e2e/approval_flow.spec.ts`（alice 提交 → bob/carol 通过 ⇒ CHECKED；NV 退回 ⇒ CHECK_REJECTED） |
| **e2e 配置修复** | `playwright.config.ts` 两个 webServer 加 `--bypass-lock`（vite 8 command-lock 拦截同项目双 dev server） |
| **本轮验证** | typecheck / lint clean · 定向 vitest 26 files / 208 passed · `approval_flow.spec.ts` 2 passed · 全量 mock e2e 23 passed / 2 failed（`deliverable_sign.spec.ts` 既有失败：期望 `d-1`/`d-2` 而 mock 返回 `CB-001`/`CB-002`，与本轮无关）· `check_docs_complete.sh` exit 0 |

---

## Context

- 分支 `main` · 最新已提交 HEAD `4e37a6fb`（本轮改动全部未提交）。
- ⚠️ 默认车道 skip 预算 = **469**（`pcs-backend/scripts/default_lane_skip_baseline.txt`，批 B +36 守卫端点）。
- 后台仍在跑：后端 8001（批 B 代码）；前端 5173 dev server 已停（跑 e2e 前 TaskStop）。
- ⚠️ 真实后端模式下 `page.goto`/硬刷新会掉 `/login`（mock session 不恢复）⇒ 浏览器回归走 `/login` 登录后侧栏菜单 SPA 导航。
- ⚠️ PG 与 E2E 互斥；入口只有 `scripts/pytest_pg.sh` / `pytest_e2e.sh`；不 `git checkout --detach`。
- ⚠️ 本机 Playwright 缓存无 chromium 1260（`npx playwright install chromium` 下载未完成）⇒ 临时 config 用 `channel: 'chrome'` 跑通；临时文件已删。
- 尚未解决：`deliverable_sign.spec.ts` 两条既有失败（mock 交付物 id 与 spec 期望不一致）；批 C 尚未开始。
