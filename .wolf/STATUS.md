# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **130** 轮 ·
> **人核落地段收口**（M1 / M4 / M5 全核）⇒ 台账 **还开 35 / 已闭 288**
> ⇒ ⇒ ⇒ **「批 3 前先解人核」那条警告已撤**（人核清零 ⇒ 不再阻塞迁移上线）
> ⇒ 闸门**逐条全绿**：默认 **8056 passed / 394 skipped（= 新预算）** · PG **66** · E2E **56** ·
> `pcs_test` **104** · 视觉 **4** · 前端 vitest **163 文件 / 1387 用例** · **11 条仓内闸门全 exit 0** ·
> **两库 `alembic check` 独立进程各 0**（直查 `p10_030`）· 浏览器 **15 路由全绿**
> ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **执行「完全清理」批 3**（前端入口 + 依赖升级 · **3 条**：`TODO-312` / `290` / `220`）

总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 3」段
⇒ 批 2 实施计划 = `docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`（**已落地**）
⇒ 裁决 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`。

### 批 3 的人裁（2026-12-19 · `pangzy`）⇒ **已定，别再问**

| # | 裁 | 内容 |
|---|---|---|
| **B3-1** | **发布入口角色** | **后端也认项目角色** ⇒ 发布端点的闸 =「全局角色 **或** 项目内角色」⇒ 忠于 P2（「项目内 `PROJECT_LEAD` / `DESIGNER`」）**且**不缩小现有授权面 |
| **B3-2** | **窗口声明留痕** | 落**审计行**（**已存在**：`EQUIP_LIST_PUBLISH_REQUESTED` · `detail` 带 `window` 快照 + `accepted_window`）⇒ 零 schema 变更、零迁移 |
| **B3-3** | **批 3 内部顺序** | **先 `TODO-220`（router v7）→ 再 `TODO-312`（发布向导）** ⇒ 浏览器回归只跑一遍 |

⚠️ **B3-1 的触发事实**（不是猜的）：**全局角色表（`users.roles` · 7 值）里没有 `PROJECT_LEAD`**
⇒ 它只在**项目侧**（`user_projects.role_in_project` · 6 值）
⇒ 而发布端点用**全局**闸 `require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")`
⇒ ⇒ **纯项目内 `PROJECT_LEAD` 的人必然 403** ⇒ 与 P2 字面冲突。

### 批 3 勘察结论（已实测，不是设想）

- `TODO-290` **只差一处**：`pcs-backend/scripts/serve_e2e_backend.sh:71` 硬编码 `PCS_ENABLE_MOCK_LOGIN=true`
  ⇒ 改 `${PCS_ENABLE_MOCK_LOGIN:-true}`（环境可覆盖）+ 守卫 + README；前端通道开关 `VITE_ENABLE_MOCK` **已存在**。
- `TODO-220`：`react-router-dom ^6.26.0`（装的是 **6.30.6**）⇒ 目标 **≥ 7.18.3**（4 条 advisory · 含 **high** `matchPath`/`matchRoutes` 尾斜杠 ReDoS）
  ⇒ **26 个文件**用到（`MemoryRouter`/`useNavigate`/`useParams`/`Outlet`/`Navigate`/`Link` ⇒ v7 都在）
  ⇒ 浏览器回归**必测五处**：`RequireAuth` / 路由守卫 / 断线兜底 / 404 路由 / 登录后跳转。
- `TODO-312`：端点 `POST /api/v1/equipment-list/publish` **已在契约里**；`src/api/equipList.ts` **无封装**
  ⇒ 前端要补 `publish()` + **单独一页**发布向导（窗口秒数 / 理由 / 预览 / 409 `detail` 渲染）
  ⇒ 409 的 9 个码（`EQUIP_LIST_PUBLISH_*`）**都带 `detail` = `window.as_dict()`
  ⇒ 「哪几台在窗口里」的数据**已经在响应里**（`syncing_equipment_ids` / `need_recalc_equipment_ids` /
  ⇒ ⇒ `not_checked_equipment_ids` / `unknown_source_equipment_ids` · 各 ≤ 20 个样本 + 计数）。

**批 2 / 人核落地段的遗留风险（待人裁，不阻塞批 3）**：
- ⚠️ **血缘覆盖只有 3/8 模块**（`PUMP` / `VESSEL` / `PSV` 真有血缘）⇒ **没有血缘的来源永远判不出 STALE**
  ⇒ **`TODO-306` 与 `TODO-301`③ 只能「部分闭」** ⇒ 剩下 4 模块要判 STALE ⇒ 得换**基线机制** ⇒ **`TODO-336`**。
- ⚠️ **枚举 13 → 15 项是计划外新增** ⇒ ADR-0002 / ADR-0024 说「13 项（锁定）」⇒ ⇒ ⇒ **`TODO-341`**。
- ⚠️ **`TODO-338`**（`confirm-recalc` 扫描是**全局**的）· **`TODO-346`**（`PROJECT_ROLE_FORBIDDEN` 文案被 AI 角色集覆盖）
  · **`TODO-348`**（AI 端点「已认证 + 无项目上下文」**501 → 403**）· **`TODO-347`**（前端负载型 flake）。

**后续队列**：批 3 → 批 4（载荷债 + 数据展开 + 图形层 · 4 条）⇒ B 组 4 条**交人**（不动代码 ⇒ 不阻塞任何批）。

---

## ✅ Done（第 130 轮 · **人核落地段（M1 / M4 / M5）** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **人核** | `pangzy` / 2026-12-18 核字 **M1 / M4 / M5** ⇒ **未核清单清零（5 / 5）** ⇒ NOTE §7 + §8 第 9 条偏离登记 |
| **迁移** | `p10_029` 的 `NORMALIZE_MAP` **加 M1**（`DESIGN → ISSUED_FOR_DESIGN`）⇒ 存量 `DESIGN` 行**归一而不炸**（原先 fail-loud 当场炸）⇒ ⚠️ **M4 / M5 = 「确认不改」⇒ 零条映射**（那些值本就在 13 值词表内 ⇒ **不许**写成恒等映射）|
| **守卫改写** | `test_migration_does_not_map_unverified_design_value` ⇒ **`test_migration_maps_signed_off_legacy_values`**（M1/M2/M3 三条 + 不变量「映射的旧值 ∉ 13 值词表」⇒ 把恒等映射挡掉）；`test_migration_fails_loudly_on_unverified_legacy_purpose` 的例子 **从 `DESIGN` 换成 `LEGACY_OLD_PURPOSE`** ⇒ ⚠️ **`DESIGN` 已核 ⇒ 用它当「未核」的例子 ⇒ 语义反了 ⇒ 会骗人** ⇒ **「宁可失败也不猜」没被放宽** |
| **真库证据** | 新增 `pcs-backend/tests/scripts/test_p10_029_normalize_pg.py`（**PG 车道 · 2 条**）⇒ ① 真 PG 插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一 ⇒ **快照比对证明只改这一行**；② 真正未知的旧值 ⇒ **仍 `raise RuntimeError`** ⇒ ⇒ ⇒ 单测（内存 SQLite）证明不了真 PG 的 UPDATE + 事务语义 ⇒ **这条是真库那一半的证据** |
| **闸门** | 五条车道**逐条 exit 0**：默认 **8056 passed / 394 skipped**（22:09）· PG **66**（+2）· E2E **56** · `pcs_test` **104** · 视觉 **4** ⇒ ⚠️ 默认车道**首跑红**（skip 预算 394 > 392）⇒ **差额逐条定位**到新增的 2 条 PG 专属用例 ⇒ 按先例（批 I / 批 1 / 批 2）**抬基线 392 → 394 并在文件内写明来源** ⇒ **复跑 exit 0** ⇒ ⇒ ⇒ **阈值不是被放宽，是被记账** ⇒ **11 条仓内闸门全 exit 0** ⇒ **两库 `alembic check` 各 0**（独立进程 · 直查 `p10_030`）⇒ 前端 typecheck **0** / lint **0** / vitest **163 / 1387** ⇒ 浏览器 **15 路由全绿**（alice⇒403 逐字 · dan⇒4 条 admin 正常 · **0 × 4xx/5xx**）|
| **台账** | `TODO-330` · `TODO-349` **两条闭**（正文搬 `docs/archives/TODOS-closed.md`）⇒ 台账 **还开 37 → 35 · 已闭 286 → 288** ⇒ `check_todo_ledger.py` exit 0 |
| **前情** | 第 129 轮**批 2 已收口**（`d445c34b` · 8056/392）· 第 128 轮批 1（`8cf98409` · 7924/388）· 更早见 git log |

---

## Context

- 分支 `main` · **未 push**（本地 HEAD = 人核落地段收口 commit）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨** ⇒ 涨了**必须**逐条定位 + 在文件内写明来源。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **harness 的后台 Bash 跑长命令会被杀**（跑测 20 分钟 ⇒ 进程组被回收 ⇒ 日志 0 字节、无输出）⇒ ⇒ ⇒ 跑车道**用 `setsid nohup … & disown`** 分离 ⇒ ⇒ ⇒ 并用 `Monitor` 盯 `DEFAULT_RC=`。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）。
- ⚠️ **本仓的「映射表只装旧值 → 新值」**：「确认不改」= **零条映射** ⇒ 写成 `（X → X）` 恒等映射**是错的**（守卫会挡掉）。
