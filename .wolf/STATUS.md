# STATUS — PCS

> Last updated: 2026-12-30（后端-only 计算接 API：批 A/B/C 全部完成；批 C **未 commit/push**）。
> 规则类知识见 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **等待用户验收批 C；确认后 commit / push**

- 计划：`docs/superpowers/plans/2026-12-29-backend-only-calc-api-frontend.md`。
- 批 A（PSV 5 表/15 端点/4 页）+ 批 B（pipe 12 表/36 端点/扩展计算面板）已提交（HEAD `0539d4a4`）。
- 批 C（已完成 · 未 commit）：其余 5 模块 6 表 18 端点 + 1 参考端点 + 5 页（浪涌 / 三相分离器 / AS 2360 ×2 / 限制装置 HEM+页 / 冷却塔特性曲线）。
- QA 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-30-backend-only-calc-batchC.md`（批 A/B 同目录）。

---

## ✅ Done（本轮 · 2026-12-30 · 批 C）

| 段 | 落地 |
|---|---|
| **批 C 后端** | 6 表迁移 `p10_045_batch_c_calc_results.py`（`down_revision=p10_044`）· `app/schemas/batch_c_calc.py` · `app/services/batch_c_calc_persist.py`（`finalize_calc_record` 收口）· `app/api/v1/batch_c_calc.py`（18 计算端点 + `GET /pipe-net/surge-pressure/reference`）· registry 50 类 |
| **批 C 前端** | `src/api/batchCCalc*.ts` / `restriction.ts` · 5 页（`SurgePressurePage` / `ThreePhaseSeparatorPage` / `As2360Page` / `RestrictionPage` / `TowerCurvePage`）· 路由/菜单/records/mock · 5 个页面测试文件 · e2e 路由 5 条 |
| **车道（串行）** | 默认 **9099 passed / 487 skipped / 0 failed**（预算 487）· PG **67** · E2E **56** · 视觉 **4** · 前端 vitest **205 files / 1682 passed** · typecheck/lint clean |
| **迁移** | `pcs` / `pcs_test` 独立进程直查均 `p10_045`、6 表 12 列在 · `alembic check` 两库 exit 0 · idempotency 0 violations（184） |
| **闸门** | OpenAPI 369 paths/671 schemas · `check_docs_complete.sh` exit 0（72 路由有手册落点）· payload coverage 27/298（≤27）· SAST/alert/api-drift 全绿 |
| **浏览器** | 5173 real-backend + 8001：5 新页可达 · 4 个 calculate 实际 200（surge/three-phase/as2360-limit/tower-curve）· 无 404/500 · 控制台无 error |
| **棘轮/文档同步** | record_hash 表数 48→54 · `p10_045._TABLES` 改为字符串元组供 p9_014 AST 豁免识别 · 新增参考端点判定 `NO_GUARD_NEEDED`（VERDICT 131 / CANDIDATE 120）· 词表 +6 calc_type · 重生成 module-dependencies / schema_compact_orm · user-guide 补 5 锚点 |
| **既有失败修复** | `pcs-frontend/e2e/deliverable_sign.spec.ts` 两条既有失败已修（2 passed · 未提交） |
| **清理** | 临时 `pcs-frontend/.pw-qa.config.ts` 已删 · QA 进程已停 · `.tmp-psv.png` 未动 |

---

## Context

- 分支 `main` · 最新已提交 HEAD `0539d4a4`（批 A+B）· 批 C 全部改动**未提交**。
- ⚠️ 默认车道 skip 预算 = **487**（批 C +18 守卫端点；`scripts/default_lane_skip_baseline.txt`）。
- ⚠️ 真实后端模式下 `page.goto`/硬刷新会掉 `/login` ⇒ 浏览器回归走 `/login` 登录后 SPA pushState/菜单导航。
- ⚠️ PG 与 E2E 互斥；入口只有 `scripts/pytest_pg.sh` / `pytest_e2e.sh`；不 `git checkout --detach`。
- 尚未解决：批 C 18 个受守卫端点尚未登记进 `POSITIVE_CASES`（同批 A/B 口径，属加覆盖项）；批 C 待用户验收后提交。
