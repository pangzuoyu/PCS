# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-12（第 **108** 轮 · **批 A2 段二**
> = **T6** 分层守卫加 `db` 层 + **T7** 前端三路由走真项目作用域 · **T9** 段一已闭（段二只复核）
> ⇒ ⇒ ⇒ 台账**未闭任何条**（`TODO-234` / `TODO-167` 只加复核注记 · 都保留）
> ⇒ ⇒ ⇒ 台账还开 **52** 条 · 已关闭 **207** 条 · 归档正文 **183** 条
> ⇒ ⇒ ⇒ ⚠️ **未 push**（代码 commit `272186e0` · `origin/main` = `84a1d41d`）
> ⇒ ⇒ ⇒ 批末闸门**全绿**（四车道 7434/57/40/4 · 台账/文档/SAST/契约/载荷/迁移/告警 7 道 exit 0
> · 前端 139 文件 1236 测试 · 浏览器回归通过 · 变异自证 2/2 打红）⇒ **CRITICAL / HIGH = 0**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 A2 段一 + 段二均已闭（未 push）** ⇒ ⇒ ⇒ **下一批候选**（**均须先写计划 + 用户批准**）：

1. ⭕ **`TODO-239②` 后端词表校验（非法值 422）** —— 要改契约 ⇒ 滚 `openapi-baseline.json`
   + 前端类型重生成 ⇒ ⇒ ⇒ **建议与 `TODO-046`（其它表的裸串词表）同批**。
2. ⭕ **`TODO-167` 余 71 处代码引用占位 id** —— 段二只清 `routeWrappers` 3 处 ⇒
   `src/pages` 12 文件 + `src/mocks` 8 文件 ⇒ ⇒ ⇒ 逐页换法 = 照 `ProjectScopeGate` 形状
   （**props 必须同批改必填** ⇒ 否则页面里留静默回退）。
3. ⭕ **`TODO-234` 余 `schemas` / `workers` 两层** —— 段二只加了 `db` ⇒ 加前先量**真双向依赖**
   （`core ↔ db` 那种 ⇒ **allowlist + 写原因**，不是 ban）。
4. ⭕ **`TODO-285`** —— `CLAUDE.md` 的 SAST / 镜像漏洞扫描闸门**路径写错**
   （实际在**仓根** `scripts/`）⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ **假绿** ⇒ 改 `CLAUDE.md` 需授权。
5. ⭕ **`TODO-221` / `TODO-223`（镜像重建 / 镜像漏洞扫描）** —— 首次跑要**联网拉漏洞库 + docker**
   ⇒ ⇒ ⇒ 同批最划算 ⇒ ⇒ ⇒ 段一/段二的镜像扫描闸门都**没跑**。
6. ⭕ **`TODO-280`** —— PG 车道 `test_ws_delivers_notification_published_by_another_worker`
   **偶发红**（Redis 抖动）⇒ 段二**未复现** ⇒ ⇒ ⇒ **先量偶发率**（连跑 N 轮）；
   要收敛就**收紧触发条件**，**不放宽超时**。
7. ⭕ **`TODO-283②` / `TODO-284` / `TODO-206`** —— 改 SQL 列注释 = **改 schema**
   ⇒ ⇒ ⇒ **留迁移批**（两库各跑一次 `alembic check`，**独立进程** + 直查库）。
8. ⭕ **`TODO-274`**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ 须先写计划）。
9. ⭕ **`TODO-278`**（其余 **5 类结果记录**的 mock POST 仍无状态）。
10. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
    ⚠️ **上线前置第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
11. ⭕ **`TODO-259`** —— `.wolf/cerebrum.md` 体积 ≈23k token（目标 ≤24k）⇒ 需**专门会话**逐条判
    「是否仍适用」⇒ 整段归档（**不删**）⇒ ⇒ ⇒ **不在「落一批」的会话里顺手做**。
12. ⚠️ **批 S2l / S2m / T1 / A1 / A2 段一+段二 的 commit 均未 push** ⇒ ⇒ ⇒ **push 需另行授权**。

---

## ✅ Done（第 108 轮 · 批 A2 段二 · 2026-12-12 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **A2-T6 · `TODO-234`（部分）** | `tests/architecture/test_imports.py`：`LAYERS` 加 `db` ⇒ 新增 `test_db_does_not_import_upper_layers`（`db` 只许依赖 `core`）⇒ 实测 `app/db` 4 文件只 import `app.core` ⇒ 今天满足 ⇒ ⚠️ **计划前提「`core → db` 禁止」是错的** ⇒ `core/errors.py` **函数体内**懒导入 `app.db.session` ⇒ **`core ↔ db` 是真双向依赖** ⇒ 处置 = **显式 allowlist**（`_ALLOWED_CORE_CROSS_LAYER = {services, db}` + docstring 写明原因）⇒ `scripts/gen_module_dependencies.py` 加 `GUARDED_LAYERS` ⇒ 依赖图重生成（+6/-5）|
| **A2-T7 · `TODO-167`（部分）** | `routeWrappers.tsx` 新增 `ProjectScopeGate`（形状照 `PipeLineListRoute`）⇒ 三个路由（`StreamListRoute` / `StreamManualWizardRoute` / `PsvStandardProfileRoute`）走 `useProjectScope()` ⇒ **拿不到真 id 就不发请求**（`*‑scope-error` / `*-scope-loading`）⇒ 同批把两个页面 props 从「可选 + `projectId = PROJECT_ID` 兜底」改成**必填**（只改路由会留**静默回退**）⇒ 裸 `PROJECT_ID` **79 → 73**（含 2 处注释 ⇒ **代码引用 71**）|
| **A2-T9 · 台账** | 段一已闭（`282`/`283`/`284`/`055`/`144`/`223`）⇒ 段二只**复核** ⇒ `TODO-234` / `TODO-167` 各加**复核注记**（都**保留**）⇒ 台账仍 52 开 / 207 闭 / 归档 183 · `check_todo_ledger.py` exit 0 |
| **A2-段二 · 执行期踩到的坑** | ① **计划前提可能与代码事实相反** ⇒ ⇒ ⇒ 分层守卫的规则形状（禁/允许）要由**实测依赖图**决定 ⇒ ⇒ ⇒ **禁**会逼你改坏生产代码 ② **vitest 配置放 `/tmp`** ⇒ `import 'vitest/config'` **MODULE_NOT_FOUND**（vite 按**配置文件位置**解析）⇒ ⇒ ⇒ 配置改成**零 import 的纯对象** + 显式 `root` ⇒ ⇒ ⇒ 后端那条 `PYTHONPATH=… -p mutplugin` 不受此限 |
| **A2-段二 · 批末闸门（逐条列名）** | **四车道**：默认 **7434 passed**（段一 7433 ⇒ **+1** = 新守卫）· PG **57 passed** · E2E **40 passed** · 视觉 **4 passed**（PG/E2E **串行未并发** · 期间未改源码）· **闸门 7 道**：台账 exit 0 · 文档 exit 0 · SAST exit 0（高危未处置 = 0）· 载荷覆盖 116/187（裸字段 71 = 基线）· 迁移幂等 0/155 · **G-08 契约绿**（四阶段重生成后 `git status` 无差异 ⇒ **不滚基线**）· 告警规则 exit 0 · ⚠️ **镜像扫描没跑**（要联网拉漏洞库 ⇒ 留 `TODO-223`/`221`）· **前端**：typecheck clean · lint clean · vitest **139 文件 / 1236 测试**（+6）· **浏览器回归**：login 200 · dashboard 渲染 · `/sim/streams` 200（**表格 5 条物流**）· `/sim/streams/new` 200（向导 7 步）· `/psv/standard-profile` 200（**标准配置表**）· 控制台仅 React Router future-flag 提示 ⇒ **无 antd/React/TS error** · **无 404** · **变异自证 2/2 打红**（T6 pytest 运行时插件 · T7 vitest 运行时插件 ⇒ **仓库零改动**）⇒ **CRITICAL / HIGH = 0** |
| **A2-段二 · 文档** | 计划文档回填「执行结果 · 段二」+ 尚未解决更新 · QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a2-seg2.md`（本地 · `.gstack/` 已 gitignore）· buglog **`bug-2357`**~**`bug-2359`**（`fix_commit` = `272186e0`）· 解法文档 **2 份**（`layer-guard-must-allowlist-real-cycles.md` · `placeholder-project-id-fallback-hides-real-404.md`）|
| **提交（⚠️ 未 push）** | `272186e0`（代码 + 测试 + 台账 + 文档 + 解法）· buglog 3 条 + STATUS（**紧随其后的那个提交** · 本文件不自指 SHA）|

**更早**：第 107 轮批 A2 段一 = **闭 5 条 + 登记 1 条**（未 push）· 第 106 轮批 T1 = **闭 2 条 + 订正 17 处 + 登记 3 条**（未 push）· 第 105 轮批 S2m = **守卫的三个洞**（未 push）· 第 104 轮批 S2l = **mock seed id 契约化 + uuid 棘轮 + mock store**（未 push）· 第 103 轮批 S2k（已 push）· 第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 批 S1 · 第 91 批 R = **TODO-270** · 第 90 批 Q = **TODO-269** · 第 89 批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`84a1d41d`** ⇒ ⇒ ⇒ 批 S2l / S2m / T1 / A1 / A2 段一+段二 的 commit **全未 push** ⇒ ⇒ ⇒ 实时条数看 `git log --oneline origin/main..HEAD`（**别在文档里手写条数**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**；**`check_sast.py` / `scan_image_vulns.py` 在仓库根 `scripts/`**（⚠️ `CLAUDE.md` 写错 ⇒ `TODO-285`）；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（假红都是**墙钟型**断言 ⇒ 先怀疑争用；**值型断言 ⇒ 那就是真缺陷**）⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **闸门脚本别与任何车道并发跑**；只读文档类检查不碰 DB ⇒ 可与车道并发。**跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成截断格式化器 ⇒ 用 **`rtk proxy ps`**；判活直接盯**日志 mtime**（`stat -c %y`）+ **字节增长**。
- ⚠️ **`pytest -q` 的进度百分比会因缓冲而滞后** ⇒ ⇒ ⇒ **别按百分比估 ETA** ⇒ ⇒ ⇒ 看**字节增长**。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异不许改活仓库文件**（不许为了造证据而临时削弱生产守卫）⇒ ⇒ ⇒ 改成**运行时插件**（进程内换机制 ⇒ 仓库零改动）⇒ ⚠️ 前端侧：vitest 配置放 `/tmp` 时**不能 import 仓库的包** ⇒ 用**零 import 纯对象** + 显式 `root`。
- ⚠️ **规则形状（禁 / 允许）由实测依赖图决定** ⇒ ⇒ ⇒ 「理想分层图」与真实图冲突时 ⇒ 真例外**显式 allowlist + 写明原因** ⇒ ⇒ ⇒ **不许为了让守卫变绿而改坏生产代码**。
- ⚠️ **占位值 = 假绿的温床** ⇒ 任何「拿不到真值就用一个常量顶上」的地方 ⇒ 先问「**这个常量在测试里会不会命中 mock？**」⇒ 会 ⇒ 生产上就是 404 而测试永远不会告诉你。
- ⚠️ **跨仓守卫的跳过条件只能是「那个包整个不在」** ⇒ ⇒ ⇒ **包在但文件不在 ⇒ 必须失败** ⇒ 否则守卫会静默消失。
- ⚠️ **OpenAPI 里可空查询参数是 `anyOf`** ⇒ 读 `maxLength`/`minimum` 前**必须摊开**；FastAPI 还会多出一个 `authorization` **header** 参数 ⇒ 按 `in == "query"` 过滤。
- ⚠️ 规则类知识都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已近体积目标 ⇒ 见 TODO-259）。
- ⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的** ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）⇒ ⇒ ⇒ 正文只留**判据**，细节指 `docs/solutions/`。
