# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **131** 轮 ·
> **批 3 收口**（前端入口 + 依赖升级 · 3 条）⇒ 台账 **还开 37 / 已闭 291**
> ⇒ 闸门**逐条全绿**：默认 **8065 passed / 394 skipped（= 预算）** · PG **66** · E2E **56** ·
> `pcs_test` **104** · 视觉 **4** · 前端 vitest **165 文件 / 1400 用例** · **11 条仓内闸门全 exit 0** ·
> **两库 `alembic check` 独立进程各 0**（直查 `p10_030` · 110 表）· 浏览器 **56 路由全绿**
> ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **执行「完全清理」批 4**（载荷债 + 数据展开 + 图形层 · **最后一批** · 4 条）

总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 4」段（§234~266）
⇒ 批 1/2/3 实施计划 = `docs/superpowers/plans/2026-12-1{7,9}-cleanup-batch{1,2,3}-implementation.md`（**均已落地**）
⇒ 裁决 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`。

### 批 4 条目与**先后次序**（总纲 §241~248）

| # | 条目 | 内容 | 关键约束 |
|---|---|---|---|
| ① | `TODO-039` | 8 个端点载荷是**裸类型** ⇒ 补载荷 schema（**后端**任务，不是前端）| **必须先于** `TODO-289` ⇒ 否则换 import 全线崩**且单位错 TS 照样绿** |
| ② | `TODO-026` | **12 个**结果类加 `data_sheet_json` 列 + 迁移（幂等）+ 子结构断言 ⇒ ≈ **100+ 个**子结构 | 需**登记 SPEC 修订**（`docs/PCS-NOTE-SPEC-*.md`）· 契约新增字段 ⇒ 裸字段计数会涨 ⇒ **逐条登记豁免** |
| ③ | `TODO-289` | **68 个**同名手写类型：① `DEAD` 0 · ② `REEXPORT` 23（机械改）· ②b `CONTRACT` 17（不动）· ③ `MANUAL` **45**（**人工核**）| 工具 = `pcs-frontend/scripts/handwritten-types-inventory.mjs` + 基线 `handwritten-types-baseline.json` ⇒ **棘轮只许降不许涨** |
| ④ | `TODO-040` | `PIPE_NET` 完整版 = 引入 **reactflow + dagre** ⇒ 拓扑图 + 环路检测 + 序列化 | ⚠️ **视觉大改** ⇒ 连带浏览器回归（`/pipe-line` 截图对比）|

### 待人裁（**批 4 开批前先问**）

1. **`TODO-289` ③ 45 个人工核** ⇒ 总纲 §287「工作量未估 ⇒ 可能单批装不下 ⇒ **需人决定是否在批内再拆**（不新增批次）」。
2. **`TODO-026` 的 SPEC 修订登记**（12 类 `data_sheet_json` 的子结构清单）⇒ 总纲 §290「未动手前无法预写」。

### 批 3 遗留（**不阻塞**批 4，但都还在台账里）

`TODO-350`（来源筛选下拉 6 vs 8）· `TODO-351`（audit 21 条）· `TODO-352`（404 默认页）·
`TODO-353`（判据两份真相）· `TODO-354`（LDAP 表单 = `TODO-290` 的另一半）·
批 2 遗留：`TODO-306` / `TODO-301`③（血缘覆盖 3/8 ⇒ `TODO-336`）· `TODO-341`（枚举 13→15 与 ADR 不符）·
`TODO-338` / `346` / `348` / `347`。

**后续队列**：批 4 ⇒ B 组 4 条**交人**（不动代码 ⇒ 不阻塞任何批：`TODO-224` / `225` / `226` / `148`）。

---

## ✅ Done（第 131 轮 · **批 3 收口** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **TODO-290** | `pcs-backend/scripts/serve_e2e_backend.sh` 的 `PCS_ENABLE_MOCK_LOGIN` 改成 `${PCS_ENABLE_MOCK_LOGIN:-true}`（环境可覆盖）⇒ 守卫 `tests/scripts/test_serve_e2e_backend_mock_login_switch.py`（2 条）⇒ README 一行。⚠️ **口径订正**：mock 关 ⇒ **403 `MOCK_DISABLED`**（**不是 404**）· commit `2f167584` |
| **TODO-220** | `react-router-dom` `^6.26.0` ⇒ **`^7.18.3`**（实装 7.18.8）⇒ **零代码改动**（`createBrowserRouter`/`RouterProvider` 在 v7 同名同义）⇒ v6 future-flag console 警告消失。**react-router 簇 4 条 advisory（含 high `GHSA-x8j4-g9rr-8j87`）全清** ⇒ `npm audit` 23 ⇒ **21**（critical 5 全在 vite 链 ⇒ 不进生产镜像）· commit `9249bc12` |
| **B3-1**（后端） | 发布端点的闸 =「全局角色 **或** 项目内角色」⇒ 全局分支**必须保持字面量调用**（`/meta/permissions` 靠 **AST** 扫它）⇒ 项目分支 `require_project_role(..., ("DESIGNER","PROJECT_LEAD"))` ⇒ 契约补 **403 `PROJECT_ROLE_FORBIDDEN`** ⇒ 滚 openapi 基线 + 重生成 snapshot/`api.d.ts` |
| **TODO-312** | 新页 `pcs-frontend/src/pages/equip/EquipListPublishPage.tsx`（417 行）⇒ 预览 3 类（客户端复刻）+ **「来源未知」显示「服务端判定」而不是编数字**（前端算不出）⇒ 409 路径渲染**窗口快照表**（真相源 = 服务端 `detail`）⇒ 声明路径（≤300s + 理由必填）⇒ 200。入口按角色隐藏（`canPublish(globalRole, projectRole)`）⇒ 角色表落 **`src/constants/equipPublishRoles.json`** + **跨仓 AST 守卫** `pcs-backend/tests/architecture/test_equip_publish_roles.py` ⇒ **零 schema / 零契约变化** · SPEC 修订登记进 `docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md`（**UI-SPEC 原件未动**）· commit `9158be81` |
| **闸门** | 五条车道**逐条 exit 0**：默认 **8065 passed / 394 skipped（= 预算）** · PG **66** · E2E **56** · `pcs_test` **104** · 视觉 **4**（**批末重跑** ⇒ 证据晚于后端 commit）⇒ **11 条仓内闸门逐条 exit 0**（SAST HIGH 0 · 两镜像各 21 条/3 HIGH 全在 `util-linux` ⇒ 应用层 0）⇒ **两库 `alembic check` 独立进程各 0**（直查 `p10_030` · 110 表）⇒ 前端 typecheck **0** / lint **0** / vitest **165 / 1400**（基线 163/1387 ⇒ **+2 文件 / +13 用例** = 加覆盖）⇒ 浏览器 **56 路由全绿**（0 console error · 0 4xx/5xx）+ **router v7 五处**（RequireAuth⇒`/login` · admin 守卫 403 逐字 · 断线兜底 toast 不崩 · 404 默认页 · 登录后跳 `/`）+ 发布向导 **409 / 声明**两条路径走通 |
| **台账** | 闭 **3** 条（`TODO-312`/`290`/`220`）⇒ 新登记 **4** 条（`TODO-351`/`352`/`353`/`354`）+ 批内发现的 `TODO-350` ⇒ 台账 **还开 37 · 已闭 291** ⇒ `check_todo_ledger.py` exit 0 · 计划 **33 个 Step 全翻 `[x]`** · commit `3e7d5eb3` |
| **前情** | 第 130 轮**人核落地段**（`47850df7`）· 第 129 轮批 2（`d445c34b`）· 第 128 轮批 1（`8cf98409`）· 更早见 git log |

⚠️ **未 push**（按用户指令）· QA 报告 = `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch3.md`（**gitignore ⇒ 只落本地** ⇒ 关键结论已同步进 `TODOS.md`）。

---

## Context

- 分支 `main` · 工作树**干净** · **未 push**（本地 HEAD = `3e7d5eb3`）。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨** ⇒ 涨了**必须**逐条定位 + 在文件内写明来源。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **harness 的后台 Bash 跑长命令会被杀**（跑测 20 分钟 ⇒ 进程组被回收 ⇒ 日志 0 字节、无输出）⇒ ⇒ ⇒ 跑车道**用 `setsid nohup … & disown`** 分离 ⇒ ⇒ ⇒ 并用 `Monitor` 盯 `DEFAULT_RC=`。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）⇒ ⚠️ **mock 的 `/user-projects/me` 对每个身份返回静态项目角色** ⇒ **「无权看不到入口」在浏览器不可复现**（只能靠单测）。
- ⚠️ **本仓的「映射表只装旧值 → 新值」**：「确认不改」= **零条映射** ⇒ 写成 `（X → X）` 恒等映射**是错的**（守卫会挡掉）。
