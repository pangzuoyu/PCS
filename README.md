# PCS — 工艺专用综合计算软件

Web 版工艺计算平台：模拟数据导入 → 工艺计算 → 校审签章 → 计算书自动生成。

工艺室场景下的管道、泵、安全阀、闪蒸等工艺计算全流程系统，按两层模型组织：**计算记录**（数据正确性门禁）与**交付物**（发布签署）。术语集见 [`CONTEXT.md`](./CONTEXT.md)。

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | React 18 + TypeScript + Vite + Ant Design 5 + Zustand |
| 后端 | FastAPI 0.115 + SQLAlchemy 2.0 (async) + Alembic + Pydantic v2 |
| 数据库 | PostgreSQL 18 + Redis 7 |
| 鉴权 | LDAP（authlib + ldap3 + PyJWT） |
| 工艺计算 | `chemicals` / `fluids` / `thermo`（ChEDL 生态，本地 vendored） |
| 工程规范 | HG/T 20570.6 / ASME B31.3 / Crane TP-410 / Idelchik Handbook |
| 包管理 | `uv`（Python 3.12+）/ `npm` |
| 容器 | Docker Compose（postgres / redis / openldap） |

## 仓库结构

```
PCS/
├── pcs-backend/              # FastAPI 后端
│   ├── app/
│   │   ├── api/v1/           # REST 端点
│   │   ├── services/         # 业务逻辑（flash/pipe/pipe_net/...）
│   │   ├── models/           # SQLAlchemy ORM
│   │   ├── core/             # 配置、异常基类、门禁
│   │   └── db/               # 会话、引擎
│   ├── alembic/versions/     # 数据库迁移
│   ├── tests/                # pytest（单测 + 集成）
│   ├── vendor/               # ChEDL 本地副本（fluids/thermo/chemicals）
│   └── pyproject.toml
├── pcs-frontend/             # React + TS 前端
│   └── src/
├── docs/
│   ├── adr/                  # 架构决策记录
│   ├── PCS-PLAN-*.md         # 实施计划
│   ├── PCS-P*-CLOSE-REPORT.md
│   ├── ce-code-review/       # 代码评审产物归档（每轮一个目录：report.md + 证据链）
│   ├── solutions/            # 已记录的问题解法（按 problem_type 分目录）
│   └── archives/             # 归档（含 TODOS-closed.md · 已关闭条目的正文）
├── TODOS.md                  # 延后工作清单（**只留还开着的** · 编号是追溯索引）
├── .wolf/                    # OpenWolf 状态（STATUS / cerebrum / buglog）
├── spec/                     # 需求规格 / 数据字典
├── sample/                   # PRO/II 工程实例（不入 git）
├── infra/                    # 部署相关
├── docker-compose.yml
├── CONTEXT.md                # 项目术语表（ubiquitous language）
└── CLAUDE.md                 # 开发规约
```

## 快速开始

### 1. 启动基础设施

```bash
docker compose up -d              # postgres + redis + openldap
docker compose up -d worker       # ARQ worker（报表异步生成 + 3 个 cron）
```

### 2. 后端

```bash
cd pcs-backend
uv sync
uv run alembic upgrade head       # 应用数据库迁移
uv run uvicorn app.main:app --reload --port 8000
```

⚠️ **mock 登录（`POST /api/v1/auth/mock-login`）默认关** —— 它给四个固定用户名
签发**任意 role claim** 的 token ⇒ 那是一条**完整的鉴权旁路** ⇒ 启用条件
**双闸**：① `ENV != production` ② 显式 `PCS_ENABLE_MOCK_LOGIN=true`。
⇒ dev 要用就在 `pcs-backend/.env` 里加一行（`.env.example` 里已带）；
⚠️ 生产环境里设成 `true` ⇒ **启动即失败**（部署期断言）。
⚠️ **存量开发机升级后要补这一行**（`.env` 不入库 ⇒ 拉新代码**不会**自动带上）⇒
不补 ⇒ mock 登录直接 **403 `MOCK_DISABLED`**（默认关是刻意的）。

#### ARQ worker（可选，容器）

`docker-compose.yml` 里的 `worker` 服务跑报表异步生成（`generate_report_task`、
`execute_definition_task`）与三个 cron（`scan-stale-full` / `-incremental` /
`reclaim-stale-report-tasks`）。**API 不依赖它** —— 只有异步报表这条路要它。

不想用容器时，本地跑同一条命令即可（2026-10-13 的 P8 端到端验证就是这么跑的）：

```bash
cd pcs-backend
uv run arq app.workers.worker.WorkerSettings
```

两个注意点：

- **首次启动容器会在容器内建 venv**（源码是只读挂载，venv 放在 `/opt/venv`，
  以免容器里的 `uv sync` 重建宿主机 `pcs-backend/.venv`）。这一步要联网。
- **worker 是唯一渲染 PDF 的进程**，需要 `pcs-backend/fonts/NotoSansSC-Regular.ttf`
  （由 `uv run python scripts/build_report_font.py` 生成，已 gitignore）。
  镜像里 `apt install fonts-noto-cjk` **不管用** —— 装出来的是 `.ttc` + CFF 轮廓，
  reportlab 报 `TTFError: postscript outlines are not supported`。
  缺字体时 worker 照样能启动，**只在渲染 PDF 时失败**，所以启动前先自检：
  `uv run python scripts/check_report_font.py`

### 3. 前端

```bash
cd pcs-frontend
npm install
npm run dev                       # 默认 http://localhost:5173
```

### 4. 测试

```bash
# 后端（⚠️ 跑之前先起 Redis：ws / broadcaster 系列失败 = 环境未起，不是回归）
cd pcs-backend
docker compose up -d redis
uv run pytest -q                    # baseline 5626 passed / 77 skipped / 1 xfailed
uv run ruff check .                 # 0 错为目标

# 前端（pcs-frontend/）
npm run test                        # baseline 1046 tests / 115 files
npm run typecheck                   # = tsc --noEmit，0 错为目标
npm run lint                        # eslint . --max-warnings 0，0 错为目标

# OpenAPI 契约门禁（G-08，每批末必跑；--check-baseline 需先滚 baseline）
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline
```

#### E2E 两条通道（Playwright）

| 通道 | 脚本 | 前端端口 | MSW | 需要后端？ |
|---|---|---|---|---|
| **mock**（默认） | `npm run e2e` | 5173 | **开** | 否 |
| **真后端** | `npm run e2e:real` | 5174 | **关** | **是**（+ 库 + 种子数据） |

⚠️ **两个 server 各起各的**（`playwright.config.ts` 的 `webServer` 数组）⇒
「真后端」通道在**结构上不可能**是 mock（之前靠 env 开关 ⇒ `--project=real-backend`
不带 env 时会**打到 MSW** ⇒ 假绿 · 2026-11-12 评审 H-3）。

```bash
# ① 测试栈（postgres-pgtest + migrate + seed 三个一次性任务；连的是 pcs_pgtest 库）
#    ⚠️ **migrate 不能省** —— 全仓没有别的东西迁移 pcs_pgtest ⇒ 全新机器上那个库
#    是**空 schema** ⇒ seed 第一句就 `relation "workspaces" does not exist`。
docker compose --profile test up -d
docker compose --profile test run --rm migrate
docker compose --profile test run --rm seed

# ② 后端 —— ⚠️ **三件事必须同时对**（库 · mock 登录 · 端口），少一件的症状
#    都是「登录失败」或「表格永远没行」⇒ **极难定位**
#    ⇒ ⇒ 这三件**收进一个脚本**（P10-B 评审 #23）：
#      · `DATABASE_URL` ⇒ **被 seed 的那个库**（`pcs_pgtest` · 宿主 5433）
#        —— 不设 ⇒ 后端读 `.env` ⇒ 连的是**开发库 `pcs`** ⇒ 种子在 A 库、
#          后端在 B 库 ⇒ **两边不是同一个库** ⇒ 项目守卫的端点全 404
#      · `PCS_ENABLE_MOCK_LOGIN=true`（mock 登录**默认关** ⇒ 双闸）
#      · 端口 **8001**（与前端默认代理**成对**）
#    ⚠️ 口令**走环境变量**（`POSTGRES_PASSWORD`）⇒ 不写进命令行 ⇒ 不进 shell 历史
cd pcs-backend && bash scripts/serve_e2e_backend.sh

# ③ 跑真后端通道（前端默认代理到 **8001**、项目 id 默认 = flows 项目 ⇒
#    不用手工 export；要覆盖才设 VITE_PROJECT_ID / VITE_API_PROXY_TARGET）
cd pcs-frontend && npm run e2e:real
```

⚠️ **占位项目 id ⇒ fail-fast**（`e2e/global-setup.ts`）—— 真后端通道若带着
`00000000-…` 那个占位 id ⇒ 查一个不存在的项目 ⇒ 表格永远没行、axios 也不报错
⇒ ⇒ **整条通道全绿而它从没碰过被 seed 的数据** ⇒ ⇒ 跑之前就拦住并打印跑法。

⚠️ **真后端通道固定用 5174 且 `reuseExistingServer: false`** ⇒ 5174 上已有进程 ⇒
**硬失败**（宁可失败，也不要复用错配置的 server）⇒ 先停掉旧 vite。
⚠️ **要连 `pcs_test` 跑迁移/测试时，别把口令写在命令行上**（会被权限分类器拦，
且口令会进 shell 历史）⇒ 用 `CLAUDE.md`「测试前检查」里的**进程内派生 URL**
配方（`dotenv_values('.env')` 读口令 ⇒ 只改 `os.environ`）。
⚠️ **验多个库 ⇒ 每库一个独立进程**（alembic 的 `settings` 是 pydantic 缓存实例 ⇒
同进程第二次改 `DATABASE_URL` 不生效 ⇒ 两遍都打印同一个 `(head)` ⇒ 输出无法
区分）⇒ 且**必须直查库**（`alembic_version` + 目标列存在性），不能只信命令输出。

## 当前进度

### ✅ 已闭环批次

| 批 | 范围 | 状态 |
|---|---|---|
| 批 0 | P4-0-1/0-2/0-3 数据层 + 审计字段 + 计算入口守卫 | CLOSED |
| 批 1 | P4-1 FLASH（thermo 封装 + 8 calc + API + 落库 + 状态点联动 + SIM 反向写入） | CLOSED |
| 批 2 | P4-2 PIPE（sizing + wall_thickness + 单相压降 + 两相压降 + 链式管道 + outlet_stream） | CLOSED |
| 批 3 | P4-3 PIPE_NET（拓扑模型 + Hardy-Cross 求解器 + API + 落库） | CLOSED |
| 批 4 | P4-4 PUMP（选型 + NPSHa + 曲线插值 + PUMP 链 + 出口物流） | CLOSED |
| P4-TASK0 | 本体论（@lineage D4/D5 + RECORD_TYPE_REGISTRY 完整化 + physical_semantics + importlinter D8 + CI 三方比对基础） | CLOSED |
| **P4.5 批 3** | **前端计算模块 + 项目向导（SIM 物流详情/导入向导、PIPE_CLASS 等级/符号表、COMMON 物性查询/许用应力/毒性爆炸、FLASH/PIPE/PUMP 计算界面、PIPE_NET 拓扑 V1、PMS/BEDD/项目向导；前端测试 ~131 项）** | **CLOSED 2026-09-16** |
| **P5 (a)** | P0 MEDIUM 5 项收口（sync dispose + trace_id 传播 + bug-098 修复） | CLOSED |
| **P5 (b)** | MEDIUM 滚动首批 4 项（proii_parser / PsvPilotOperated / PsvRuptureDisc / alembic backfill / ACHE EnthalpyTable 校验） | CLOSED |
| **P5 (c)** | MEDIUM 滚动次批 5 项（APP ErrorBoundary / VESSEL/SEP PROJECT_ID / VESSEL NaN 兜底 / VESSEL/SEP sign_status 去伪造） | CLOSED |
| **P5 (d)~(g)** | MEDIUM 滚动第三~六批 共 33 项（累计 MEDIUM 48 项全部收口） | CLOSED |
| **P5 (h)** | **LOW/INFO 滚动首批 105 项**（38 个 `docs(p5c-low)` commit，覆盖 7 api/v1 + 7 service + 1 core 文件、11 schema 文件 159 字段中文 description、alembic E501 修复；全栈 ruff 0 错 + pytest 2225 passed） | **CLOSED 2026-09-18** |
| **P6-0/1/2/3** | **工艺覆盖增补（COMMON 加热值 C-06 + VESSEL 重量 C-08 + 部分体积 C-12 + PSYCHRO 饱和 W C-17 + CV Masonelian fl C-24 + 4 张 CONFIG 表 + 6 个新 API）**；pytest 1976+ → 2418 baseline + 3208 after P6-5 | **CLOSED** |
| **P6-4** | **P6-0/1/2/3 增补 5 项 🔴 必做**（COMMON 加热值 CONFIG 表 + VESSEL 重量 service + VESSEL 部分体积 + PSYCHRO 饱和 W + CV Masonelian fl；4 alembic 迁移 + 6 service + 6 API + 24 测试 + GPSA/API 黄金 fixture） | **CLOSED** |
| **P6-5** | **PSYCHRO 增补 3 项**（C-16 甘醇脱水 TEG-only v3 + C-17 显式水含量 + C-18 Hammerschmidt 水合物抑制；V1.3 → V1.5 → V1.6 SPEC 修订 + Hammerschmidt K 标度 OPEN-P6-6A-3 fix + Nielsen 缺口登记 OPEN-P6-6A-11） | **CLOSED 2026-09-23** |
| **P6-6A** | **Reference C-21/C-19/C-16 全栈交付**（15 commits：OPEN-P6-6A-3 K scale fix + OPEN-P6-6A-4 Cd/Y_cr^0.5 + OPEN-P6-6A-7 Y_cr@r_c + 11 Rulings 闭环；C-21 PSV fire coeff API 521 §3.4 + AS 1210 §4.4 path (a) + Ruling 14 ΔH_vap + Ruling 15 fire_case coeff/exp；C-19 排污孔板 sizing inverse POST API；C-16 glycol dehydration v4 Ruling 5 OUT_OF_SCOPE 12 fields + ADR-0045 Rev A K=7.1187 单点标定 + Day-0 Gate 形式决策 + brentq 逆 dewpoint + Linear placeholder 三铁律 + JSON 启动期加载；post-merge spot-check 376 psv + 11 glycol integration tests PASS） | **CLOSED 2026-09-28** |
| **P6-6B** | **数据源替换批（13 commits）**：9 张 CONFIG 表 metadata 闭环（compound_heating_values T1 64 行 / pipe_E_modulus T3 8 行 / pasquill_sigma T4 6 行 / api521_thresholds T5 2 行 / iso9613 T6 4 行 / hammerschmidt_K T7 5 行 / nielsen_1988_params T8 7 行 + service 备选 path / glycol_dehydration_full_system T9 10 行 + OUT_OF_SCOPE docs 引用 / delta_h_vap_natural_gas T12 2 行 + service 双字段切换 / drain_orifice_Cd_Y_cr T13 6 行 + service feature flag + R=1 fix 集成）；OPEN-P6-4-1 关闭 + OPEN-P6-6A-4/5 形式关闭 + OPEN-P6-6A-6 部分关闭；T2 _VALVE_LIBRARY 真实 Kb 推迟到上线后（OPEN-P6-4-2）；T10/T11 service 集成路径决策待工程团队；G-08 phase 1-4 全过、pytest 各模块 0 break、ruff 0 errors on touched files、pcs_test head `p6_6b_013_drain_orifice_Cd_Y_cr` | **CLOSED 2026-09-28** |
| **P6-7** | **服务集成批（10 commits active，T5 + T2 partial）**：工艺室 3 批交付物服务代码集成 + ADR-0045 Rev B 实施；C-08 V1.2 redesign 路径（A）→ 两相分离器 sizing imperial 测试；C-18 Nielsen 1988 完整方程组 + gas_composition + brine（OPEN-P6-6A-11 闭环）；C-24 CV Masonelian 3-model + 24 厂商库（OPEN-P6-4-4 部分关闭）；T10 字段名 `_c` → `_f` + 派生（OPEN-P6-6A-3 真正关闭）；T11 fire_case 分 path + 放弃 2.457（OPEN-P6-6A-5 真正关闭）；Bukacek 1990 T<60°F 延伸（OPEN-P6-6A-9.4 闭环）；C-16 Behr baseline 选择（OPEN-P6-6A-9.3 + 9.5 部分关闭）；AS 1210 path (b) + Jet fire（OPEN-P6-6A-10 代码侧就位）；pytest 386+ psv / 35+ psychro 各模块 0 break / ruff touched files 0 errors / vitest 548/548 / schema sync test_table_count 88 → 93 | **CLOSED 2026-10-31** |
| **P6-8** | **glycol dehydration service 集成批（5 commits active）**：工艺室 2026-10-31 4 子模块计算逻辑服务集成 + ADR-0045 Rev B 实施；Reboiler Duty 完整焓平衡 + WARNING `TEG_CIRCULATION_RATE_UNVERIFIED` + Stripping Gas Rate GPSA §20.4 Eq.20-5 + v5 plan Antoine + Full Column Diameter K=7.1121 6 工况标定 + Lean Glycol Concentration GPSA Fig 20-4 4 数据点插值；API 端点 4 outputs + WARNING 字段 + OpenAPI regen drift=0；OPEN-P6-6A-6 代码侧闭环；3 项 limitation 待工艺室 2026-11-15 对账（Reboiler Duty TEG 循环量 / Antoine 系数 DIPPR 验证 / Lean Glycol 完整曲线） | **CLOSED 2026-11-15** |
| **P6-9** | **Behr grid 查表 + 双线性插值 PICKUP（3 commits active）**：工艺室第三批交付 v3 修复 OPEN-P6-6A-9.5（Katz 5-param 失败二次，废弃 4-param / 5-param / Behr 3-param 经验公式拟合，改用查表 + 双线性插值）；general + high_acid grid 7 T × 4 P = 56 节点；服务代码升级 `_calc_behr_water_content_lb_per_mmscf` 返回 `(w, warnings)` 元组，T≥60°F grid 查表 + 双线性插值，T<60°F 保留 Bukacek 1990；XLS E20 残差 1.29% < 5% 容差；pytest 84/84 PASS；OPEN-P6-6A-9.5 代码侧闭环（工艺 + 代码 双闭环）；OPEN-P6-4-4 fixture 修复 v2 一致性校验 | **CLOSED 2026-09-29** |
| **P6-9-PICKUP-2** | **ce-code-review P5+P6 修复批（5 commits active）**：架构组 2026-10-31 接受 "NOT READY TO MERGE" 裁决；CRITICAL F1 lean-glycol else-branch + F2 SGR 公式反转（GPSA §20.4 Eq.20-5）+ F3 C-24 reconciliation service x 显式 + consistency check + F4 t_wall_mm → t_wall_m 单位歧义；HIGH F1 nielsen dead code + F2 `_USE_XLS_CD_Y_CR` feature flag 接入；MEDIUM F3 untracked test file commit；3513+ passed（1 pre-existing T2 fail 豁免）+ ruff 0 new errors；OPEN 队列影响：OPEN-P6-4-4 ⚠️ partial closure + OPEN-P6-9-PICKUP-2-1/2 新增 F2/t_wall 复盘 + OPEN-P6-6A-10 工艺室 2026-11-15 关闭 | **CLOSED 2026-11-15** |
| **P6-9-PICKUP-4** | **ce-code-review P5+P6 残留 debt 闭环（4 commits active）**：9 pre-existing pytest failures 修复（psychro schema drift + 4 类 DB drift，`f9f1360`）+ 5 ruff errors 清零（calibrate_behr_coefficients.py rebase）+ 21 LOW/INFO 项 4 维分类（5 PROCo + 8 HYG + 6 DOC + 2 REF，`15b6edd`/`6271db7`）+ 工艺室 2026-11-15 交付对账预留位（OPEN-P6-6A-10 / OPEN-P6-9-PICKUP-2-1/2 等 5 项状态字段 + 前置条件，`b15512a`）；3515 passed / ruff 0 errors / vitest 548 持平 / G-08 drift=0；下游推荐 P6-9-PICKUP-5（工艺对账 + 重构 ~2.0 天）+ P6-9-PICKUP-6（HYG+DOC 14 项 ~1.0 天）；ce-code-review P5+P6 summary 详见 [`docs/P6-9-PICKUP-4.md`](./docs/P6-9-PICKUP-4.md) | **CLOSED 2026-09-30** |
| **P8** | **报表生成 + REPORT_BUILDER（17 个端点）**：`/report/generate` + `/report/{id}/download\|hash\|status` + `/report/verify/{id}`（二维码验签）+ `/report/styles` 四操作（增 / 改 / 激活 / 修订）+ `/report-builder/{datasources,definitions}`（定义 CRUD + publish / obsolete + 异步 execute + 执行状态轮询）；前端 4 页（`ReportDefinitionListPage` / `ReportDefinitionEditorPage` / `ReportExecutePage` / `ReportStylePage`）+ ARQ 异步渲染 worker + 报告样式 5 态版本链 | **CLOSED 2026-10-13** |
| **P9A** | **P9 后端 lane（四条 lane 全闭环 + Z 收口）**：**A 身份**（`users.token_version` + 停用即刻作废 + AD 同步 cron + `/admin/users` 三端点）· **B 交付物写面 + 观测层**（`issue` / `sign-step` / `customer-approval/proxy` + records 9 端点 + 批注 + `workflow_progress` 同步写与读 API）· **C 通知待办**（`notifications` 建表 + `NotificationChannel` 抽象 + WS 推送走 Redis pub/sub + ARQ 30 天清理 + 待办实时计算）· **D 编辑锁 + CIA**（Redis 锁三端点 + 降级放行 + 409 契约与编辑审计 + `cost_est` 补 `record_hash` + CIA 哈希判定分流）· **Z 收口**（OpenAPI 冻结至 `p9_008`：**247 paths / 348 schemas** / 0 删除；裸字段仍 71） | **CLOSED 2026-10-21** |
| **P9B-1** | **结果记录页与编辑锁（前端）**：6 类结果记录页（从零建）+ 编辑锁 UI（取锁 / 60s 心跳 / 他人持锁只读化 / 降级横幅）+ 409 弹窗（按 `basis` 三值分流）+ PATCH 回传 `expected_hash` + CIA 确认动作；API 层类型化模块描述符 + 清掉 18 个漂移的手写类型；最终评审修掉 1 Critical + 5 Important（表单空白 / 哈希泄漏 / 锁泄漏 / 无宿主横幅 / 分页截断 / 未捕获 rejection） | **CLOSED 2026-10-21** |
| **P9B-2** | **签署流程 + ADMIN 前端**：送审批准链从项目 `RECORD` 矩阵推导（**契约破坏性变更**：`submit-approval` 不再收 `approval_role` / `approval_depth`）+ 交付物级签署写面（签发 / 签署 / 代录）+ 记录操作栏（meta 状态机驱动 + 门禁前置）+ 交付物进度页接聚合端点 + 动作时间线 + ADMIN 用户管理页 + 审计日志筛选与导出 + 交付物工作流进度聚合端点 + 按项目守卫的编辑审计读端点；随后落 minor 批（B~F） | **CLOSED 2026-10-28** |
| **P9B-2R** | **P9B-2 整批评审的修复批**：11 reviewer + 独立验证（6 confirmed / 2 rejected-as-pre-existing）⇒ 1 P1（审批链**提交时冻结快照** + 每步重断言提交人 + 写路径行锁 · 迁移 `p9_014` × 20 表）+ 建项目三守卫（FORMAL 422 / 重号 409 / 默认矩阵 savepoint 兜底）+ 审计分页决胜列 + `p9_013` 真跑引擎与降级环 + 前端修复组 + A-3 词表合一 + 8 项清理批 | **CLOSED 2026-10-31** |
| **P9B-2F** | **follow-up 评审的修复批**：复审 8 reviewer + 独立验证（8/8 confirmed）⇒ 17 条 actionable 全修（1 P1 + 12 P2 + 4 P3）—— 行锁**可观测**（方言级 SQL 断言 + 接线断言 · 5 处变异实测）+ 存量行自审防护（从审计流水反推提交人 + 首次触达冻结）+ `sign_status` 词表进契约 + p9_014 表清单守卫 + SPEC V2.5 登记 + 未知 `workflow_type` 降级 + 列表信封契约派生；另批内自审发现并修掉「审计反推取错行」的自造缺陷（bug-2120）。pytest 5405 / vitest 989 / G-08 四阶段全过 / 三库 `p9_014`（每库独立进程 + 直查库）/ 浏览器 QA 0C-0H-0M | **CLOSED 2026-11-02** |
| **P9B-3** | **系统参数页 + 物流列表页 + 手动创建向导 + 物流详情 7 Tab**：系统参数后端（批量原子 PUT + 审计）与前端页（一次保存 = 一个 PUT）+ 物流列表页（工具栏 / 四项筛选按 AND 组合 / 单条提交校对）+ **物流手动创建向导**（7 步 · 校验阻断 → 写入 DRAFT → 提交校对）+ 物流详情页 7 Tab（含校核记录）+ 组成合计门禁（100±0.5%）+ `streams.source` 列（4 值录入通道 + 迁移 `p9_015`）；整批评审修复（并发提交校对的新鲜读 + 详情页未知状态降级）| **CLOSED 2026-11-03** |
| **P9B-3b** | **批量「提交校对」**（后端 207 Multi-Status + 前端多选与摘要弹窗）：批次端点 `POST /streams/batch-submit`（D1~D6 语义：去重 / 幂等 / 部分成功 / 预演 / 上限）+ 行锁断言（方言级 + `populate_existing` + PG 车道真并发）+ 前端多选 + 结果摘要（含「本来就在审批中」幂等提示）+ e2e；另修 2 条实现缺陷（**提前返回路径不释放行锁** ⇒ 死锁环 / **失败条目的部分写入泄漏**）+ 整批评审的 7 条 Minor（TODO-121~127）| **CLOSED 2026-11-03** |
| **P9B-4 紧急批次** | **物流面项目守卫补齐**（TODO-112/114/118）：`strict_client` 测试基建（**不** mock 项目守卫）+ 10 个物流读端点 + 6 个状态转移端点 + 批量端点 + 血缘守卫注册表（`streams` 不再跳过）+ 新增 `GET /streams/{id}/review-log`（**开口子**，非修补）；跨项目一律 **404**（与「不存在」**逐字同形**）| **CLOSED 2026-11-09** |
| **P9B-4 体验批** | **物流面 UX 与收口**（10 commits · TODO-108/116/132~136）：**停用立即生效**（actor 层判 `users.status` · ADR-0046 §⑤同 commit 改写）+ **工作区归属**（`create_stream` 一律用项目的工作区）+ **血缘按源引用查**（注册表**派生** · 键=类名 · 未知类型 fail-closed · 同形合成 root · 具名 schema）+ **roles 补写**（真实登录**覆盖**）+ **mock 登录双闸**（顺手救回一条**一直绿着的空转部署断言**）+ **「只重试失败项」**（失败清单常驻）+ **「引用 📎×N」**（口径钉死 + 两条聚合）；整支评审 **Critical 0 · Important 3 全闭合**；pytest 5626 / vitest 1046 / G-08 四阶段全过 / PG 车道 5 / 浏览器 QA 0C-0H-0M | **CLOSED 2026-11-11** |


### ⏳ 待启动批次

- **P9B-4 遗留的迁移批**（TODO-143）：两处**缺索引**
  （`streams.upstream_stream_id` + `data_lineage(source_ref_type, source_ref_id)`
  ⇒ 列表聚合与血缘 Tab 都是顺序扫描）⇒ **要改 `alembic/versions/*`** ⇒ 独立批。
  另有 TODO-138（`TwoPhaseResult` 无 `project_id` ⇒ 血缘永久 404）、
  TODO-141（全量测试迁 `strict_client`）、
  TODO-142（review-log `rowKey` 可能撞）。
  ✅ 已闭：TODO-140（设备引用**维持不计入** 📎×N · 触发式重开）、
  TODO-143-3（`reference_count` **只算同项目** · 零迁移已落地）。
- **P10（总纲）**：运维手册（P10-E）尚未开工 ⇒「**停用立即生效**」这条运维须知
  登记在案，出手册时必须写进去。
- **P9B-3 残余**：SPEC §7.20 的「AI 开关 / Prompt 模板 / 角色分配」几页仍未落地
  （TODO-092 同面）。
- **P6-7**（OPEN-P6-6A-6 后续）：glycol dehydration service 4 子模块扩展（reboiler / stripping / full column / lean glycol）+ T9 CONFIG 典型工况范围已就位
- **OPEN-P6-6A-9.1~9.4**（P6-6B 工程团队接管）：C-16 glycol 工程任务（30× 差异根因完整验证 / K=7.1187 多工况标定 / 真 Wichert-Aziz 非线性形式 / brentq low-T Bukacek 1990 extension）
- **OPEN-P6-6A-10**（P6-6B 工程团队接管）：PSV C-21 AS 1210 §4.4 path (b) gas/vapor m·Y_p + Jet fire 110,000 W/m²（V1.12 docs 主题预留）
- **OPEN-P6-6A-11**（P6-6B 工程团队接管）：C-18 Nielsen 方程覆盖缺口（MeOH ≤50 wt% 切 Nielsen + WARNING，~1.0 天，**P6-6B T8 已部分落地 Nielsen 备选 path，A/B/C 精度待工艺工程师二次核对**）
- **P6-6B T10/T11 决策路径**（工程团队接管）：Hammerschmidt K_F→K_C service 集成 + API 521 → AS 1210 service 集成

### 已落地工艺能力

- **闪蒸（FLASH）**：PT/PH/PS_FLASH + BUBBLE_P/T + DEW_P/T + SATURATION（4 thermo 体系：PRMIX / SRKMIX / NRTL / CoolProp iapws95）
- **管道**：预定流速法 / 设定压力降法（HG/T 20570.6-95）+ ASME B31.3 壁厚 + 18 OD 档 Sch 表 + 单相 Darcy-Weisbach + 两相 Lockhart-Martinelli-Baker
- **管网**：拓扑校验 + Hardy-Cross 流量分配 + 节点压力回推
- **精度护栏**：3 流态分支（LAMINAR / TRANSITION 2000–4000 强制 WARNING / TURBULENT）+ confidence HIGH/MEDIUM/LOW + Crane TP-410 K 表 reynolds_applicable 标注 + get_fitting_k Re 参数预留（P5+ Hooper 2-K / Darby 3-K 接入）
- **COMMON 物性 + 加热值**（P6-4 C-06）：GPSA FIG. 23-2 化合物热值 HHV/LHV 双单位 + 化学计量空气 + 烟气组成（CO₂/H₂O/N₂/SO₂）+ Mendeleev 自研 fallback；64 种化合物 seed + `compound_heating_values` CONFIG 表
- **VESSEL 重量 + 部分体积**（P6-4 C-08/C-12）：立/卧/球 × 4 封头 5 段累加（shell cylinder + heads + nozzles + skirt/saddle）+ 4 封头部分体积 + 润湿面积 + 质量 iteration Newton/bisection
- **PSYCHRO 饱和 W + 甘醇脱水 + 水合物抑制**（P6-4/5/6A C-17/C-16/C-18）：
  - 饱和水含量 = RH=1.0 直调 CoolProp HAPropsSI（ASHRAE RP-1845 溯源）
  - FULL 甘醇脱水系统（`POST /psychro/glycol-dehydration/calculate`）：TEG only + 12 OUT_OF_SCOPE fields（water_dewpoint_f / adjusted_dewpoint_f / lean_glycol_concentration / stripping_gas_scf_per_gal_teg / column_diameter_full_in / column_height_ft / number_of_transfer_units / mass_h2o_removed_lb_s / reboiler_duty_btu_hr / column_csa_ft2 / dewpoint_unavailable_reason / acid_gas_corrected）+ Behr 逆算 + ADR-0045 Rev A K=7.1187 + Linear placeholder 三铁律
  - 水合物抑制 Hammerschmidt 1934 温降公式（MeOH ≤25 wt% / EG ≤60-70 wt%）；Nielsen 方程待 OPEN-P6-6A-11 补
- **CV Masonelian fl + 阀门厂库**（P6-4 C-24）：3 模型并存（Masonelian 1973 Eq.5 + Chapman-Jans + Tong）+ 24 阀门厂组合 GL/BALL × MASONELIAN/FISHER/CROSBY/IMO/DRESSER + flash_steam_rate
- **PSV 火灾泄放**（P6-6A-5 C-21）：API 521 §3.4 default 43192 + AS 1210 §4.4 path (a) 7.2×10⁴ 液化 + fire_case coeff/exp 双字段（Ruling 15 闭环）；path (b) gas/vapor + Jet fire 110,000 W/m² 待 OPEN-P6-6A-10
- **限制孔板（Restriction）**（P6-6A-4/7 C-19）：Cd/Y_cr^0.5 + Newton/bisection sizing inverse POST API + Y_cr@r_c 物理修正（bug-105）
- **血缘与哈希**：record_hash 数值规范化 16 hex + DataLineage 只追加 + finalize_calc_record 统一收口
- **前端模块**（P4.5 批 3 + P6-5 补课 + P8 报表 + P9A 通知/待办）：SIM 物流导入向导 + 详情页 / PIPE_CLASS 等级 + 符号表 + 代码格式设计器 / COMMON 物性查询 + 许用应力 + 毒性爆炸 + 加热值（`HeatingValuePage`）/ FLASH/PIPE/PUMP 计算界面 / PIPE_NET 拓扑 V1（手写 SVG）/ PMS 管道材料规格 + BEDD 文档 + 项目向导 / PSYCHRO 饱和水含量（`SaturationWaterContentPage`）/ CV 控制阀（`CvComputePage`，含 Masonelian fl 3 字段）/ **P8 报表 4 页**（`ReportDefinitionListPage` / `ReportDefinitionEditorPage` / `ReportExecutePage` / `ReportStylePage`）；StateBadge 9 态 + SignatureMatrix 共享组件 + ModuleLayout 2×2 网格 + NotificationCenter（待办 / 变更 / 系统 / 全部 四分组，红点取契约 `unread_count`）；**vitest 725 passed / 75 files**
- **报表与计算书生成**（P8）：`POST /report/generate` 走 ARQ 异步渲染 →
  `GET /report/{id}/status` 轮询 → `/download` / `/hash` 取件 →
  `/report/verify/{id}` 二维码验签；**报表样式 5 态版本链**（增 / 改 / 激活 / 修订，
  激活态唯一）+ REPORT_BUILDER 定义（数据源 → 字段 → 过滤 → 排序 → 分组 → 样式）→
  异步执行 → 执行状态轮询
- **用户身份模型**（P9A-A · ADR-0046）：`users` 表落地（uuid5 派生 ⇒ 主键）+
  `token_version`（停用 / 改角色 ⇒ **在手令牌即刻失效**）+ LDAP 登录共用签发路径 +
  AD 同步（每日凌晨 cron + 离职检测）与 `/admin/users`（列表 / 停用 / 手动同步）
- **交付物签署写面**（P9A-B · ADR-0047）：`issue`（原子 `doc_no` 分配）/
  `sign-step` / `customer-approval/proxy`（代录 + 二次认证）+ 记录侧 9 端点
  （提交审批 / 审批步 / 弃用 / 请求撤销 / 撤销裁决 / 放弃变更 + 批注）
- **观测层**（P9A-B · ADR-0047）：`workflow_progress` **同步写 + 同事务**
  （写入层锁在 service 层 ⇒ cron 驱动的状态变更也**不隐形**）+ 读 API
  （`GET /workflow-progress/{type}/{id}`）+ 5 态枚举
- **通知与待办**（P9A-C · ADR-0049）：`notifications` 建表（部分索引）+ 通道抽象
  （`NotificationChannel`，只有 `deliver()` 一个方法）+ WS 推送走 **Redis pub/sub**
  （跨进程正确）+ 30 天 ARQ 清理 + **待办实时计算**（不建表 —— 真值是
  「签署矩阵当前步骤 × 当前用户角色」）
- **编辑锁（两层）**（P9A-D · ADR-0048）：**体验层** Redis 锁三端点
  （acquire / renew / release，30min TTL，Redis 挂了 ⇒ **降级放行** + 橙色横幅）；
  **正确性层** `record_hash` 16 hex 比对 ⇒ 保存冲突返 **409**
  （按 `basis` 三值分流：`record_hash` / `updated_at` / `no_baseline`）+ 编辑审计
  （`changed_fields` 字段名列表）
- **状态机双轨**（DRAFT/IN_APPROVAL/CHECKED/CHECK_REJECTED/STALE/CHANGE_PENDING/CHANGED/REVERSAL_PENDING/OBSOLETE，StateMachineService.transition 驱动）+ 资源级 5 态机（DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE，ConfigStateMachine 驱动公司模板 + 项目级轻量状态机）
- **配置资产**：公司管号模板 / 管架 / 流股符号三资源均挂 ConfigAsset（V1.4 §0.5 INT-OPEN-01），走 fork → project → 5 态机全流程；FMT-9 条规则验证 + PSV-22 字段完整闭环
- **OpenAPI 契约门禁 G-08**：3 阶段 regen + 1 阶段 baseline 一致性（`pcs-backend/scripts/gate_08_openapi_contract.sh`），**247 paths / 348 schemas / 0 drift**（baseline 已滚动至 `p9_008`）；pre-commit 自动跑
- **文档完整度**（P5 批 h LOW/INFO 滚动 + P6-6A SPEC V1.11→V1.12 wording-only 6 修订）：38 个 `docs(p5c-low)` commit 闭环 105 项公共 API docstring；V1.12 wording 增补 C-16 12 result fields + C-19 Rulings 12/13 闭环链 + C-17 OPEN ID fix + C-21 OPEN-P6-6A-10 新立 + ATT-02 标题同步

### Backlog（OPEN 队列）

- **OPEN-P6-4-2**（P6-6B 入批）：Kb 厂商真实数据（LESER / Consolidated / AG），PSV C-08 Kb 替换
- **OPEN-P6-4-3**（P6-6B 入批）：C-08 vessel 模块 Imperial 单位（lb/ft³）支持范围
- **OPEN-P6-4-4**（P6-6B 入批）：C-24 CV Masonelian fl / Chapman-Jans / Tong 模型与商业软件（Masonelian 官方）正式对账
- **OPEN-P6-6A-6**（待 P6-7）：T8 full glycol dehydration system as new PCS service 扩展
- **OPEN-P6-6A-9.1~9.4**（P6-6B 工程团队接管）：C-16 glycol 工程任务 4 子项（30× 根因 / K 多工况标定 / 真 Wichert-Aziz / brentq low-T）
- **OPEN-P6-6A-10**（P6-6B 入批）：PSV C-21 AS 1210 §4.4 path (b) gas/vapor + Jet fire
- **OPEN-P6-6A-11**（P6-6B 入批）：C-18 Nielsen 方程覆盖缺口，~1.0 天
- **历史 backlog**：Hooper 2-K / Darby 3-K 低 Re K 值修正（get_fitting_k Re 参数预留位）；`fluids.two_phase` Beggs-Brill 交叉校核；`fluids.fittings` K_from_f 交叉校核；ChEDL 版本锁定 ADR（fluids / thermo / chemicals 频繁更新，需复现性）；P4-2-6 热损失 + 混合黏度；PIPE_NET 完整版（reactflow 拖拽 / 自动布局 / 环路检测 / 序列化）

详细收口报告见 `docs/PCS-P*-CLOSE-REPORT.md`；延后项见 [`TODOS.md`](./TODOS.md)。

## 核心约定

- **两层模型**（ADR-0001）：计算记录（数据门禁 9 态：DRAFT / IN_APPROVAL / CHECKED / CHECK_REJECTED / STALE / CHANGE_PENDING / CHANGED / REVERSAL_PENDING / OBSOLETE）+ 交付物（签署矩阵）
- **物流与设备连接**（ADR-0019~0022）：设备是物流间的转换函数，不是一条物流的内部环节；出口物流由设备计算自动创建（`source_type=DEVICE_CALCULATED`，`sign_status=DRAFT`）
- **位号终身唯一**：管道号 / 设备位号一旦分配终身占用（含 OBSOLETE），永不释放复用
- **实质变更**：以重算后 record_hash 是否变化为准，不以上游数据是否变动为准
- **并发保护两层**（ADR-0048）：**体验层** = Redis 编辑锁（让人知道「谁在改」，Redis 挂了 ⇒
  降级放行 + 横幅）；**正确性层** = `record_hash` 比对（真冲突由后端裁定）。
  ⚠️ **保存必须带基线**（`expected_hash`）—— 不带 ⇒ 409：放行等于「保护可以不存在」
- **观测层写入点锁在 service 层**（ADR-0047）：cron 驱动的状态变更也必须留下观测行
  ⇒ 写在 API 层会让 cron 驱动的变更在观测层**系统性隐形**（不报错、不告警）
- **三处历史**：变更前快照 / 交付物版本绑定 / 审计日志（废除 xxx_History 快照流水表）
- **批准链在提交时冻结**（P9B-2R / P9B-2F）：`submit-approval` 把当时的链
  （矩阵 id + 角色序列 + **提交人身份**）冻进记录行 `approval_chain_snapshot`
  ⇒ 中间步骤**只读快照**，中途重绑矩阵 / 矩阵被禁用**动不了**已提交记录的链；
  **每一步**都重断言提交人 ⇒ 提交人批不了自己的记录。
  ⚠️ 快照列落地**前**就在审批中的**存量行**（`IS NULL`）⇒ 从**审计流水**
  （`RECORD_TRANSITION` / `SUBMIT_FOR_CHECK`）反推提交人并**首次触达就冻结**
  ⇒ 查不到提交人 ⇒ **响亮 409**，不放行「查不到就当没有提交人」。

详见 [`CONTEXT.md`](./CONTEXT.md) 与 [`docs/adr/`](./docs/adr/)。

## 开发规约

- 全程中文注释与报错；枚举值 / 代码标识英文
- 提交约定式（`feat/fix/refactor/test/docs/chore`）
- ruff 0 错为合并前置
- 单人开发直提 main，无 worktree（用户长期裁决）
- 每个 task 一 commit；每批一收口报告

详见 [`CLAUDE.md`](./CLAUDE.md) 与项目内 `.claude/rules/`。

## 许可证

仓库代码仅供学习与个人研究使用。PRO/II 工程实例位于 `sample/`（不入 git）。
