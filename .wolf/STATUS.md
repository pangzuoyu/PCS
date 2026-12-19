# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-19（第 **132** 轮 ·
> **批 4a 收口**（后端载荷 schema · `TODO-039` 第 1 部分）⇒ 台账 **还开 40 / 已闭 291**
> ⇒ 闸门**逐条全绿**：默认 **8100 passed / 394 skipped（= 预算）** · PG **66** · E2E **56** ·
> `pcs_test` **104** · 视觉 **4** · 前端 vitest **165 文件 / 1400 用例** · **11 条仓内闸门全 exit 0** ·
> **两库 `alembic check` 独立进程各 0**（直查 `p10_030` · 110 表）· 浏览器 **56 路由全 200**
> ⇒ ⇒ ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **批 4 的下一个子批 = 4b**（`TODO-026` · 数据展开）

实施计划 = `docs/superpowers/plans/2026-12-19-cleanup-batch4-implementation.md`「Task 2 · 子批 4b」
⇒ 总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 4」段
⇒ 裁决 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`（B4-1 拆 4 子批 / B4-3 试点先行）。

| 子批 | 条目 | 内容 | 卡点 |
|---|---|---|---|
| **4a ✅ 本轮** | `TODO-039` | 8 个端点载荷裸类型 ⇒ 补后端 schema | **A6 簇未做 ⇒ `TODO-039` 不闭**（`TODO-355`）|
| **4b ← 下一个** | `TODO-026` | **12 个**结果类加 `data_sheet_json` 列 + 幂等迁移 + 子结构断言（≈100+ 子结构）| ① **先做 4~6 类试点**（B4-3）② **契约新增字段 ⇒ 裸字段计数会涨 ⇒ 逐条登记豁免** ③ 需 SPEC 修订 NOTE |
| 4c | `TODO-289` | **68 个**同名手写类型：① DEAD 0 · ② REEXPORT 23 · ②b CONTRACT 17 · ③ **MANUAL 45（人工核）** | ③ **依赖 4a/4b 的最终契约 ⇒ 不能提前**（否则核两遍）|
| 4d | `TODO-040` | `PIPE_NET` = reactflow + dagre ⇒ 拓扑图 + 环路检测 + 序列化 | ⚠️ **视觉大改** ⇒ 连带浏览器回归（`/pipe-net` 截图对比）|

### 待人裁

1. **`TODO-356` · 裸字段闸口径** —— 闸把**类型化 map**（`dict[str, float]`）也计成裸 ⇒ 残余 50 笔里约 **18 笔是假账** ⇒ 改口径 = **放松闸** ⇒ 需人裁。
2. **`TODO-347` · 前端负载型 flake** —— 要不要给治理页用例统一加 `waitFor` 超时参数？（修它 = 改超时 = 放宽闸 ⇒ 需人裁）
3. **`TODO-289` ③ 45 条 MANUAL** —— 总纲 §287「工作量未估 ⇒ 可能单批装不下 ⇒ 需人决定是否在批内再拆」。

### 批 4a 遗留（**不阻塞**4b，但都在台账里）

`TODO-355`（A6 簇 · 6 个 calc-chain `result`）· `TODO-356`（闸口径）· `TODO-357`（`sch_series_json` ORM 注解 vs 实际 dict）·
`TODO-347`（RF-6 flake）· 批 3 遗留 `TODO-350/351/352/353/354` · 批 2 遗留 `TODO-306`/`301`③/`341`/`338`/`346`/`348`/`347`。

---

## ✅ Done（第 132 轮 · **批 4a 收口** · 2026-12-19）

| 段 | 落地 |
|---|---|
| **载荷债（六簇）** | 新增 `app/schemas/payload_base.py`（`PayloadBase` = `extra="allow"` ⇒ 未知键保留；`none_is_absent` = `exclude_if` 谓词 ⇒ None 键不落盘）+ `app/schemas/heat.py` ⇒ 21 个裸字段补上具名 Pydantic 模型 ⇒ **裸字段 71 → 50**（A1 明渠断面 11 schema 共用 `OpenChannelCrossSection` · A2 HEAT `input_json`/`output_json` · A3 重量 `segments`/`formula_ref` · A4 换热器类别 · A5 烟气组分 · A7 `DnSeries`）|
| **⚠️ 关键手法** | **不用 `model_serializer`**（它会**替换序列化 schema** ⇒ OpenAPI 退化成裸 object ⇒ **把要消灭的东西又造回来**）⇒ 改用 `Field(..., exclude_if=none_is_absent)` ⇒ 只影响序列化输出、**不动 JSON schema** ⇒ `properties` 得以保留。`exclude_if` 需 **Pydantic ≥ 2.13**（实装 2.13.5 · `uv.lock` 已钉 · `uv lock --check` exit 0）|
| **行为不变（三条守门）** | ① 未知键**不丢**（`extra="allow"`，不是 `"ignore"`）⇒ `record_hash` 不变 ② 缺键**不写成 null**（`exclude_if`）⇒ `changed_fields` diff 不被 null 噪声污染 ③ 响应形状对规范数据**逐字节相同** ⇒ **零迁移 · 零 ORM 变更 · 零运行时行为变更** |
| **测试** | 新增 `tests/api/v1/test_open_channel_payload_schema.py`（15）+ `tests/api/v1/test_payload_schema_clusters.py`（20）⇒ 默认车道 **8100**（批 3 = 8065 ⇒ **+35**）· skip **394 = 预算**（未涨）|
| **闸门** | 五条车道**逐条 exit 0**（默认 8100/394 · PG 66 · E2E 56 · `pcs_test` 104 · 视觉 4，**严格串行**）⇒ **11 条仓内闸门逐条 exit 0**（SAST HIGH 0 · 两镜像各 21 条/3 HIGH 全在 `util-linux` ⇒ 应用层 0）⇒ **两库 `alembic check` 独立进程各 0**（直查 `p10_030` · 110 表）⇒ 前端 typecheck **0** / lint **0** / vitest **165 / 1400**（= baseline）/ `api:check` **0** / `api:audit-types` **0**（棘轮 85 未涨）⇒ 浏览器 **56 路由全 200**（0 console error · 0 4xx/5xx）+ mock 登录落 `/` 仪表盘渲染 |
| **前端 flake 归因** | `ProjectTemplatePage` RF-6 首轮红 ⇒ **归因实验**：同一棵树 **3 红后 2 绿** ⇒ 不可复现 ⇒ **不是内容因果**；反证链（`src/` 零处读 snapshot · `api.d.ts` 全 `import type` 运行时零加载 · vitest `isolate:true`+`forks` 无共享状态 · 总时长新旧一致）⇒ **坐实负载型 flake**（本机外部 `bun` 常驻 **140% CPU**）⇒ **不放宽任何超时** ⇒ 证据回写 `TODO-347` |
| **台账** | 新登记 **3** 条（`TODO-355` A6 簇未做 · `TODO-356` 闸把类型化 map 也计成裸 ⇒ 50 笔里约 18 笔假账 · `TODO-357` `sch_series_json` ORM 注解 `Mapped[list]` vs 实际 dict）⇒ **`TODO-039` 保持开着**（正文已写明 4a 进展与「为何不闭」）⇒ 台账 **还开 40 / 已闭 291** ⇒ `check_todo_ledger.py` exit 0 |
| **计划** | `2026-12-19-cleanup-batch4-implementation.md` Task 1 的 8 个 Step + Task 5 的 6 个 Step 全翻 `[x]` ⇒ 另加两节「实际落地与计划草图的差异」（Task 1 六条 / Task 5 在 4a 的四条出入）|
| **前情** | 第 131 轮批 3 收口（`3e7d5eb3`）· 第 130 轮人核落地段（`47850df7`）· 第 129 轮批 2（`d445c34b`）· 第 128 轮批 1（`8cf98409`）· 更早见 git log |

⚠️ **未 push**（按用户指令）· QA 报告 = `.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4a.md`（**gitignore ⇒ 只落本地** ⇒ 关键结论已同步进 `TODOS.md`）。

---

## Context

- 分支 `main` · 工作树含本批改动 · **未 push**。
- ⚠️ **默认车道 skip 预算 = 394**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ **只许减不许涨** ⇒ 涨了**必须**逐条定位 + 在文件内写明来源。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**；入口**只有** `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`（默认车道绿**证明不了**它们跑过）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · `.env` 口令**不上命令行**。
- ⚠️ **别与车道并发别的 CPU 任务**（`bug-2412`）· **跑测途中改源 ⇒ 证据作废** · **判退出码不接管道**（`| tail` ⇒ `$?` 是 `tail` 的）· **别用 `git checkout <commit> --detach`** · **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **harness 的后台 Bash 跑长命令会被杀** ⇒ 跑车道用 `setsid nohup … & disown` ⇒ 并用 `Monitor` 盯结果行。
- ⚠️ **本机端口 8000 是 `mineru-api`（不是 PCS 后端）** ⇒ 浏览器回归走 **mock 通道**（`VITE_ENABLE_MOCK` 默认开 ⇒ MSW 拦截 ⇒ 不需后端）。
- ⚠️ **本机有外部 `bun` 进程常驻 ~140% CPU** ⇒ **vitest / pytest 有负载型 flake** ⇒ 「全量 + 单跑」双跑 + 归因实验（**不许偷偷放宽超时**）· 已登记 `TODO-347` / `bug-2411` / `bug-2412`。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红（`bug-2349` / `bug-2407`）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 捷径 `sessionStorage['pcs.mockSession']='dan'` ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）⇒ ⚠️ **mock 的 `/user-projects/me` 对每个身份返回静态项目角色** ⇒ **「无权看不到入口」在浏览器不可复现**（只能靠单测）。
- ⚠️ **本仓的「映射表只装旧值 → 新值」**：「确认不改」= **零条映射** ⇒ 写成 `（X → X）` 恒等映射**是错的**（守卫会挡掉）。
