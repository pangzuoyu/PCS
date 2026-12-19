# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **133** 轮 ·
> **完全清理批 4 收口**（4a/4b/4c/4d 全部提交）⇒ 台账 **还开 38 / 已闭 293 / 归档 268**
> ⇒ 本子批 4d 前端三闸全绿：typecheck **0** · lint **0** · vitest **166 文件 / 1416 passed** ·
> `api:check` **0** · `api:audit-types` **0** · 11 条仓内闸门全 exit 0 · 两库 `alembic check`
> 独立进程各 0（直查 `p10_032`）· 浏览器 `/pipe-net` 导入样例 **4 节点 / 3 边** + 环路高亮 · 0 console error
> ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**（HEAD `27106a8f`）。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 4 已收口 · 等待用户指定下一批**

- 批 4 四子批：**4a** `a37d19cd`（后端载荷 schema 71 → 50）· **4b** `39d2811d`（`data_sheet_json` 7/12）·
  **4c** `d6eba2fa`（85 同名类型全契约派生 · `TODO-289` 闭）· **4d** `27106a8f`（PIPE_NET reactflow/dagre · `TODO-040` 闭）。
- `TODO-039` / `TODO-026` 仍开（部分完成 · 见台账）。
- 下一批候选（待用户定）：`TODO-026` 残留（HEAT/PSV 等 8 个）· `TODO-039` A6 簇（`TODO-355`）·
  批 3/2 遗留（`TODO-350`~`354` · `TODO-306`/`301`③/`341`/`338`/`346`/`348`）。

### 待人裁

1. **`TODO-356` · 裸字段闸口径** —— 闸把类型化 map（`dict[str, float]`）也计成裸 ⇒ 残余 50 笔里约 **18 笔假账** ⇒ 改口径 = 放松闸 ⇒ 需人裁。
2. **`TODO-347` · 前端负载型 flake** —— 要不要给治理页用例统一加 `waitFor` 超时？（放宽闸 ⇒ 需人裁；4d 两轮全量均绿）

---

## ✅ Done（第 133 轮 · **批 4d 收口** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **4d（本轮）** | `PipeNetTopologyPage` V1 手写 SVG → **reactflow 画布 + dagre LR 布局**；新增纯函数 `cycleDetection.ts`（DFS 三色 · 自环/二元环）· `layout.ts` · `serialize.ts`（`{nodes, edges}` 无损往返）· 环路边红色高亮 + 环路警告 + JSON 导出/导入 · 依赖 `reactflow@^11.11.4` / `dagre@^0.8.5`（`npm audit` 21 不变）· 测试 纯函数 12 + 页面 18 = **30 例** · `tests/setup.ts` 补 ResizeObserver / DOMMatrixReadOnly stub |
| **4c** | 68 个手写类型迁契约（REEXPORT 23 · MANUAL 45：MIG 44 / FIX 1 / KEEP 0）⇒ 85 全 `CONTRACT` · 清单 `pcs-frontend/docs/handwritten-types-verdicts.md` · `TODO-289` 闭 |
| **4b** | 12 类中 **7 类**加 `data_sheet_json`（FILTRATION/COST_EST/SEP_EQUIP/VESSEL/RESTRICTION/CV/PUMP）· 8 残留 · `TODO-026` 不闭 |
| **4a** | 后端载荷 schema 六簇 ⇒ 裸字段 **71 → 50**（`PayloadBase` `extra=allow` + `exclude_if`）· A6 簇未做（`TODO-355`）· `TODO-039` 不闭 |
| **闸门（4d 批末）** | 11 条仓内闸门全 exit 0（SAST HIGH 0 · 两镜像应用层 0 · 裸字段 50 ≤ 50 · 迁移幂等 0 violations / 171 · G-08 通过）· 两库 `alembic check` 独立进程 0 + 直查 `p10_032` · 前端三闸全绿 · 浏览器回归（3 张截图在 `.gstack/qa-reports/pipe-net-2026-12-19-*.png`）|
| **后端五车道** | 4d 零后端改动 ⇒ 未重跑；4c 同后端树全绿：默认 **8160 / 394 skipped（= 预算）** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4** |
| **台账** | 闭 `TODO-040` · **无新增 TODO** · `slim_todos.py --write` + `check_todo_ledger.py` exit 0（38 / 293 / 268）|
| **报告** | `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch4d.md`（+ 4a/4b/4c 各一份本机）|
| **前情** | 批 4a `a37d19cd` · 批 4b `39d2811d` · 批 4c `d6eba2fa` · 批 3 `3e7d5eb3` · 批 2 `d445c34b` · 批 1 `8cf98409` |

⚠️ **未 push**（按用户指令）。

---

## Context

- 分支 `main` · HEAD `27106a8f` · 工作树干净 · **未 push**。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**。
- ⚠️ **本机端口 8000 是 `mineru-api`** ⇒ 浏览器回归走 **mock 通道**（vite 5173）。
- ⚠️ **本机外部 `bun` 常驻 ~140% CPU** ⇒ 负载型 flake（`TODO-347`）。
- ⚠️ **reactflow v11 在 jsdom**：需要 `ResizeObserver` + `DOMMatrixReadOnly` stub（已在 `tests/setup.ts`）；ResizeObserver 回调需**同步**触发否则既有同步断言拿不到边。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**。
