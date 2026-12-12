# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-12（第 **109** 轮 · **批 A3-1**
> = 前端项目作用域收口 + 顶栏工作区选择器 · **已闭**）
> ⇒ ⇒ ⇒ 台账**未闭任何条**（`TODO-167` 只更新口径注记 · 仍 🟡）⇒ 台账还开 **52** 条 · 已关闭 **207** 条
> ⇒ ⇒ ⇒ ⚠️ **未 push**（代码 commit `3a4059a8` · `origin/main` = `84a1d41d`）
> ⇒ ⇒ ⇒ 批末闸门**全绿**（四车道 7435/57/40/4 · 闸门 10 道 exit 0 · 前端 141 文件 1249 测试
> · 浏览器回归通过 · 变异自证 5 例打红）⇒ **CRITICAL / HIGH / MEDIUM = 0**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 A3-1 已闭（未 push）** ⇒ ⇒ ⇒ **下一段 = A3-2（须先写计划 + 用户批准）**：

1. ⭕ **A3-2 = T2（后端 `schemas` 下沉 + `enums` 全量迁移 + 7 层守卫）** —— 计划已写好：
   `docs/superpowers/plans/2026-12-12-todo-cleanup-batch-a3.md` §T2 ⇒ ⇒ ⇒ **三件事**：
   - **T2-a 5 处下沉**（`services/report/style.py` 4 模型 → `schemas/report_style.py`；
     `services/notifications/payload.py` 2 模型 → `schemas/notifications.py`；
     `EXPORT_FORMATS` → `core/formats.py`；`MAX_ROWS_CEILING` → `core/limits.py`；
     `COMMON_FIELDS`/`ESTIMATABLE_FIELDS` → `core/property_fields.py`，**带行为的类
     `PropertyAutoCompleter` 留 services**）⇒ ⇒ ⇒ **`schemas → services` 变 0** ⇒ **不需要 allowlist**
   - **T2-b `app/models/enums.py` → `app/core/enums.py`**（712 行 · 32 个 enum）⇒
     **全仓机械替换**（`app/` 86 文件 + tests + scripts）⇒ ⇒ ⇒ **删掉旧文件**
     （漏改 = 响亮 ImportError，不是静默 shim）⇒ ⇒ ⇒ `schemas ⊄ imports(models)` **可禁**
   - **T2-c 守卫扩七层**（`api`/`workers`/`services`/`schemas`/`models`/`db`/`core`）
     + `gen_module_dependencies.py` 的 `GUARDED_LAYERS` 同步 ⇒ 依赖图重生成
2. ⭕ **A3-3 = T3 + T4**（core 向上依赖清零 ⇒ `_ALLOWED_CORE_CROSS_LAYER` 删除 ·
   `core/ai_audit_middleware.py` 改**构造注入** · `app/core/task_names.py` · **行为回归测试**）—— **较高风险**
   ⇒ ⇒ ⇒ **须单独批准**（审计 / 限流的**行为**搬家）
3. ⭕ **`TODO-167`** 仍 🟡 —— `src/pages` 已清零（裸 `PROJECT_ID` = **0**），余 `src/mocks/` 36（**mock 本地常量**）
   + `env.ts` 4（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名只剩文档收益）⇒ **本条保留**
4. ⭕ **`TODO-280`** —— PG 车道 WS 用例**偶发红**（A3-1 首跑红 · 复跑绿）⇒ **偶发率仍未量** ⇒ 另立一轮
5. ⭕ **`TODO-221`** —— 镜像扫描系统层 **28 条 HIGH/CRITICAL** ⇒ 根因 = **基础镜像没钉 digest** ⇒ 本批只跑闸门
6. ⭕ **`TODO-285`** —— `CLAUDE.md` 的 SAST / 镜像扫描路径写成 `pcs-backend/scripts/…` ⇒ 实际在**仓根** `scripts/`
   ⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ **假绿** ⇒ 改 `CLAUDE.md` **需授权**
7. ⭕ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
8. ⚠️ **批 S2l / S2m / T1 / A1 / A2 / A3-1 的 commit 均未 push** ⇒ ⇒ ⇒ **push 需另行授权**

---

## ✅ Done（第 109 轮 · 批 A3-1 · 2026-12-12 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **A3-T1-a · 契约** | `ProjectOut` 加 `workspace_id`（uuid · **required**）= `projects.workspace_id`（项目自带 FORMAL）⇒ ⇒ ⇒ **非 admin 拿到项目工作区的唯一入口**（`GET /workspaces` 对非 admin **只列自己拥有的**）⇒ `_to_out()` 单点构造（4 个返回端点全走它）⇒ 基线已滚 + 前端类型已重生成（`gate_08` + `check-api-drift` exit 0）|
| **A3-T1-b · store** | `src/store/projectScope.ts` 增 `workspaces[]` / `currentWorkspaceId` / `selectWorkspace()` / `buildWorkspaces()` / `fetchWorkspaceDetail()` ⇒ 候选 = **项目 FORMAL** ∪ **我自己拥有且挂该项目下的工作区**（别人的 PERSONAL/TEMPORARY **刻意不给**）⇒ `wsSeq` 守卫防竞态 |
| **A3-T1-c · 12 个页面文件** | `heat` `cv` `vessel` `sep_equip` `deliverables/progress` `deliverables/signature-matrix` `results/list` `util/cooling-water` `util/energy-summary` `sim/streams` `sim/streams/new` `routeWrappers` ⇒ 全改走 `useProjectScope()` ⇒ ⇒ ⇒ **拿不到作用域 ⇒ 零请求 + `<ScopeNotice>`**（不是发占位）⇒ ⇒ ⇒ `workspace_id` **不再借 `project_id`**（旧 `workspace_id \|\| projId`）⇒ ⇒ ⇒ **提交时读**作用域值 ⇒ **切换即生效**（不是 mount 时定格）⇒ ⇒ ⇒ `src/pages` 裸 `PROJECT_ID` **= 0** |
| **A3-T1-d · 顶栏 + 棘轮** | `ProjectSelector` 第二个 `Select`（`data-testid="workspace-selector"` · 候选 0 ⇒ **不渲染**）· 棘轮 `tests/pages/projectScopeRatchet.test.tsx`（7 例：静态裸 `PROJECT_ID` = 0 · 无作用域零请求 · 提交体是真值 · **切换 ⇒ `workspace_id` 跟着变**）· `tests/components/common/workspaceSelector.test.tsx`（5 例）|
| **A3-批末闸门（逐条列名）** | **四车道**：默认 **7435 passed / 363 skipped / 8 deselected / 1 xfailed**（基线 7434 ⇒ **+1** = 新后端用例）· PG **57 passed**（**首跑 1 failed** = `test_ws_delivers_notification_published_by_another_worker` ⇒ 复跑绿 ⇒ **已知抖动 `TODO-280`**）· E2E **40 passed** · 视觉 **4 passed**（PG/E2E **串行未并发** · 期间未改源码）· **闸门 10 道**：台账 exit 0 · 文档 exit 0 · SAST exit 0（仓根 `scripts/`）· 镜像扫描 exit 0（应用层 0 条 HIGH/CRITICAL）· 告警规则 exit 0 · 载荷覆盖 exit 0（裸字段 42 未涨）· G-08 契约 exit 0 · API drift exit 0 · 迁移幂等 0/155 · **`alembic check` 两库各一独立进程 exit 0**（`pcs` / `pcs_test` 均 `p10_016 (head)` + **直查库**确认）· **前端**：typecheck clean · lint clean · vitest **141 文件 / 1249 测试**（上批 139/1236）· **浏览器回归**：login 200 · 仪表盘渲染 · **workspace 选择器渲染且候选 = FORMAL** · **19 条路由全可达** · HEAT 页无 `scope-error` · 控制台仅 React Router future-flag **warning**（零 error）· 应用自身 `api/v1/**` **零 404** · **变异自证 5 例红 / 2 例过**（`/tmp` 副本 · 仓库零改动）⇒ **CRITICAL / HIGH / MEDIUM = 0 · LOW 3** |
| **A3-文档** | `docs/PCS-UI-SPEC.md` **V2.25 → V2.26**（§3.2 候选口径 + §12.4 修订行）· `TODOS.md` `TODO-167` 口径更新（**保留** 🟡）· solutions 延伸一节（4 条教训）· 计划文档回填「A3-1 已落地」实测对照表 · buglog **`bug-2360`**（`fix_commit` = `3a4059a`）· QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a3-seg1.md`（本地 · `.gstack/` 已 gitignore）|
| **提交（⚠️ 未 push）** | `3a4059a8`（代码 + 测试 + 契约 + 台账 + 文档）· `986cc3d1`（buglog 回填 `fix_commit`）|

**更早**：第 108 轮批 A2 段二 = **分层守卫加 `db` 层 + 前端三路由走真作用域**（未 push）· 第 107 轮批 A2 段一 = **闭 5 条 + 登记 1 条**（未 push）· 第 106 轮批 T1 = **闭 2 条 + 订正 17 处 + 登记 3 条**（未 push）· 第 105 轮批 S2m = **守卫的三个洞**（未 push）· 第 104 轮批 S2l = **mock seed id 契约化 + uuid 棘轮 + mock store**（未 push）· 第 103 轮批 S2k（已 push）· 第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 批 S2g · 第 98 批 S2f · 第 97 批 S2e · 第 96 批 S2d · 第 95 批 S2c · 第 94 批 S2b · 第 93 批 S2 · 第 92 批 S1 · 第 91 批 R = **TODO-270** · 第 90 批 Q · 第 89 批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`84a1d41d`** ⇒ ⇒ ⇒ 批 S2l / S2m / T1 / A1 / A2 / A3-1 的 commit **全未 push** ⇒ ⇒ ⇒ 实时条数看 `git log --oneline origin/main..HEAD`（**别在文档里手写条数**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**；**`check_sast.py` / `scan_image_vulns.py` 在仓库根 `scripts/`**（⚠️ `CLAUDE.md` 写错 ⇒ `TODO-285`）；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（假红都是**墙钟型**断言 ⇒ 先怀疑争用；**值型断言 ⇒ 那就是真缺陷**）⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **闸门脚本别与任何车道并发跑**；只读文档类检查不碰 DB ⇒ 可与车道并发。**跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成截断格式化器 ⇒ 用 **`rtk proxy ps`**；判活直接盯**日志 mtime** + **字节增长**。**`pytest -q` 百分比会因缓冲滞后** ⇒ 别按百分比估 ETA。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异不许改活仓库文件**（不许为了造证据而临时削弱生产守卫）⇒ ⇒ ⇒ 改成**运行时插件**（进程内换机制 ⇒ 仓库零改动）⇒ ⚠️ 前端侧：vitest 配置放 `/tmp` 时**不能 import 仓库的包** ⇒ 用**零 import 纯对象** + 显式 `root`。
- ⚠️ **规则形状（禁 / 允许）由实测依赖图决定** ⇒ ⇒ ⇒ 「理想分层图」与真实图冲突时 ⇒ 真例外**显式 allowlist + 写明原因** ⇒ ⇒ ⇒ **不许为了让守卫变绿而改坏生产代码**。
- ⚠️ **占位值 = 假绿的温床** ⇒ 任何「拿不到真值就用一个常量顶上」的地方 ⇒ 先问「**这个常量在测试里会不会命中 mock？**」⇒ 会 ⇒ 生产上就是 404 而测试永远不会告诉你。
- ⚠️ **给既有测试文件加 `vi.mock` ⇒ 顺手核对 `vi` 是否已在 `from 'vitest'` 的 import 里**（本批真红过一次 ⇒ TS2304）。
- ⚠️ **跨仓守卫的跳过条件只能是「那个包整个不在」** ⇒ **包在但文件不在 ⇒ 必须失败**。
- ⚠️ **OpenAPI 里可空查询参数是 `anyOf`** ⇒ 读 `maxLength`/`minimum` 前**必须摊开**；FastAPI 还会多出一个 `authorization` **header** 参数 ⇒ 按 `in == "query"` 过滤。
- ⚠️ 规则类知识都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已近体积目标 ⇒ 见 TODO-259）。
- ⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的** ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）⇒ ⇒ ⇒ 正文只留**判据**，细节指 `docs/solutions/`。
