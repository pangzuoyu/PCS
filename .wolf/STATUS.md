# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-11（第 **105** 轮 · **批 S2m**
> = **后端**：**TODO-128 收尾半** —— 前向棘轮 + 默认 `client` 真跑守卫 + 报表样式读面 IDOR
> （**用户四项裁决**：路线 = **A + D** / 记录域 111 条也进棘轮 / 补授权 = 补授权行 + 连带补父行 /
> `report/styles` 的 IDOR 本批修）⇒ ⇒ ⇒ 守卫端点 **186 → 225**
> ⇒ ⇒ ⇒ 台账还开 **56** 条 · 已关闭 **198** 条 · ⚠️ **未 push**（代码 commit `818d76ea`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 S2m 已闭（未 push）** ⇒ ⇒ ⇒ **下一批候选**（**均须先写计划 + 用户批准**）：

1. ⭕ **`TODO-279`**（本批新登记）—— `GET /report-builder/executions/{task_id}`
   调 `DefinitionService.get` 时**漏传 `actor_roles`** ⇒ SYSTEM_ADMIN 轮询 ⇒ **404**
   ⇒ ⇒ ⇒ **口径不一致，非越权** ⇒ ⇒ ⇒ 修法**一行**（其余 12 处都传了）⇒ ⇒ ⇒ **但须先写测试**
   ⇒ ⇒ ⇒ **独立小批**最省事。
2. ⭕ **`TODO-274`**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ **契约变更** ⇒ 须先写计划）。
3. ⭕ **`TODO-278`**（其余 **5 类结果记录**的 mock POST **仍无状态** ⇒「保存后到列表页看到新行」只对冷却塔成立）。
4. ⭕ **`TODO-280`**（本批新登记）—— PG 车道
   `test_ws_delivers_notification_published_by_another_worker` **偶发红**（Redis 抖动 ⇒ 10s 接收超时）
   ⇒ ⇒ ⇒ **先量偶发率**；要收敛就**收紧触发条件**，**不放宽超时**（那会把 `TODO-251` 的「有界」还回去）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
   ⚠️ **上线前置第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
6. ⭕ **`TODO-259`** —— `.wolf/cerebrum.md` **体积 ≈51k token**（目标 ≤24k ⇒ 欠 ≈27k）
   ⇒ ⇒ ⇒ 需**专门会话**逐条判「是否仍适用」⇒ 整段归档（**不删**）
   ⇒ ⇒ ⇒ **不在「落一批」的会话里顺手做**。
7. ⚠️ **批 S2l / S2m 的 commit 均未 push**（`origin/main` = `ea0e8e34`）⇒ ⇒ ⇒ **push 需另行授权**。

---

## ✅ Done（第 105 轮 · 批 S2m · 2026-12-11 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2m-1 · T1 审计工具两处盲区** | `scripts/audit_list_endpoints.py` ⇒ 认**任意** `APIRouter` 变量名 + 按**装饰器所在的那个变量**取前缀（`sim_imports_query.py` 的 `@project_router.get` 此前**整条漏掉**）· 跨模块解析补**实例方法**形状（`DefinitionService(db).get(...)`）⇒ 5 条由 `role_only` 变 `authz` ⇒ ⇒ ⇒ **守卫端点 186 → 225**（S1 106 → **112** · S2 已覆盖 79 → **112** · S2 台账**仍是 1** 条）⇒ ⇒ ⇒ 225 = 112 + 1 + 112 ⇒ **无一遗漏** |
| **S2m-2 · T2 前向棘轮** | 新文件 `tests/api/v1/test_project_scope_forward_ratchet.py`（**11 例**）⇒ 端点集合**现场**从 `app.openapi()` 生成（**不用**导出的 `docs/openapi.json` ⇒ 忘了 regen 也不瞎）+ 审计工具**两源交叉** ⇒ **5 条规则** + **参数名必须分类** + **豁免清单下限棘轮**（只增不减）⇒ ⇒ ⇒ **新端点漏守卫 ⇒ 立刻红** |
| **S2m-3 · T3 报表样式读面 IDOR** | `app/api/v1/report.py` ⇒ 单条 `GET /styles/{style_id}` 项目级改调 `check_project_access_or_404`（**无权**与「不存在」**逐字同形**）· 公司级仍仅 SYSTEM_ADMIN（403）· 列表改用 `authorized_project_ids`（**一次**查 ⇒ 逐行纯内存 ⇒ **零 N+1**）· 顺带修「缺 `style` 字段 ⇒ 500」（`default_factory=dict` ⇒ 裸 dict ⇒ `AttributeError`）⇒ ⇒ ⇒ **契约仅 `description` 变化** ⇒ 滚 `openapi-baseline.json` |
| **S2m-4 · T4 路线 D（默认 `client` 真跑守卫）** | `tests/conftest.py` ⇒ 包装**真**守卫 + 无权 ⇒ **自动补一条 `UserProject`**（`role=DESIGNER` · `granted_by=None` · **不 commit** · savepoint 内 INSERT）⇒ **已有行（含 revoked）一律不动**（撤销语义保住）· 连带补 `users` 行（`ensure_user_row`）· `projects` 行**仅在 FK 真报错时**补（连带 `workspaces` 行 ⇒ 循环 FK）· 配套 **`no_auto_grant`** opt-out + 规格测试 `test_client_auto_grant.py`（**4 条语义**）· 查询数断言**分两桶**（业务 ≤3/≤5 **不变** · 授权层 ≤6 每请求常数）⇒ ⚠️ 首跑 **257 红** ⇒ 收敛到 **2 例** ⇒ ⇒ ⇒ 远低于「>20 例 ⇒ 拆批」阈值 ⇒ **不拆批** |
| **S2m-5 · QA** | 车道**逐条**：默认 **7408 passed**（基线 7373 ⇒ **+35**）· pcs_test **103** · PG **56**（**首跑 1 红** ⇒ Redis 抖动 ⇒ 复跑绿 ⇒ 登记 `TODO-280`）· E2E **40** · 视觉 **4** ⇒ 5 条全 EXIT=0 · 闸门 **9 道全 EXIT=0** · 前端 typecheck/lint/vitest 全绿（**139 files / 1227 tests** · 持平）· **变异自证 3 处打红**（新增漏守卫端点 ⇒ 棘轮红 2 例 · 关掉自动补授权 ⇒ 红 1 例 · 删一条豁免 ⇒ 下限棘轮红 2 例）· 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-11-batch-s2m.md` |
| **S2m-6 · 文档** | CHANGELOG 批 S2m 条目 · 台账闭 **TODO-128**（正文搬进 `docs/archives/TODOS-closed.md`）⇒ 已关闭 197 → **198** · 新登记 **`TODO-279`** + **`TODO-280`** ⇒ 开着 55 → **56** · buglog **`bug-2341`**（审计工具盲区 · `818d76e`）**`bug-2342`**（前向棘轮 · `f48d923`）**`bug-2343`**（样式 IDOR · `5666de0`）**`bug-2344`**（宽松测试替身 · `e42fe5f`）· 解法文档 2 份（`audit-tool-blind-spot-router-vars-and-class-methods.md` · `permissive-test-client-hides-guard-defects.md`）· 计划文档状态 **待批准 → 已执行** |
| **提交（⚠️ 未 push）** | `818d76ea`（工具）· `f48d923e`（棘轮）· `5666de03`（IDOR）· `e42fe5fb`（路线 D）· `53a5de36` / `bd0b41a6` / `1dd2b37d`（文档 + 契约基线）· `5cb0548f`（收尾：台账 TODO-280 + CHANGELOG + STATUS + 计划落地结果）· `6139505a`（收尾二：**cerebrum 并入两条教训**（零新条目）+ `TODO-259` 体积上修 + anatomy/memory）· `35f77b17`（STATUS 同步）|

**更早**：第 104 轮批 S2l = **mock seed id 契约化 + uuid 棘轮 + mock store**（未 push）· 第 103 轮批 S2k = **MerkelPage 存为结果 + 位号重复 409**（已 push）· 第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 批 S1 · 第 91 批 R = **TODO-270** · 第 90 批 Q = **TODO-269** · 第 89 批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`ea0e8e34`**（批 S2k docs）⇒ ⇒ ⇒ **批 S2l + S2m 的 commit 全未 push** ⇒ ⇒ ⇒ 实时条数看 `git log --oneline origin/main..HEAD`（**别在文档里手写条数** ⇒ 每次 commit 自己 +1 ⇒ 永远追不上）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈20 分钟）必须带这个参数。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（批 S2j 实踩**两次假红**：并发 3 个 pytest ⇒ PG 车道 ws 接收超时；并发前端 vitest ⇒ 默认车道 `test_export_perf_budget` 超预算）⇒ ⇒ ⇒ **失败的是墙钟型断言 ⇒ 先怀疑争用**；**值型断言 ⇒ 那是真缺陷** ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **判后台任务死活别用 `pgrep -f "<脚本名>"`** ⇒ ⇒ ⇒ **会自匹配** ⇒ ⇒ ⇒ 用 **`pgrep -af`** 看真实进程，或直接盯日志里的 `ALL-DONE`。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成**截断**格式化器 ⇒ ⇒ ⇒ 什么都搜不到 ⇒ ⇒ ⇒ 用 **`rtk proxy ps aux | grep pytest`**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落（批 S2k 实踩：车道跑中途改 `TODOS.md`/`CHANGELOG.md` ⇒ 2 例台账一致性测试红 ⇒ 计数改对后复跑绿）。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **antd 5.29 起 `destroyOnClose` 弃用**（**控制台报错**）⇒ 用 `destroyOnHidden`；静态 `message` import 在无 `<AntdApp>` 时告警（QA-2026-09-16-003）⇒ ⇒ ⇒ **改用卡片内 `Alert`**。
- ⚠️ **浏览器里点 antd `Select` 选项**：`.ant-select-item` 会**匹配多个**⇒ 用 `.ant-select-dropdown .ant-select-item-option` + `browse js` 派发 `mousedown/mouseup/click`（直接 `click` 会 5s 超时）。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的观察点**（批 S2m 实测：改成「新增一条漏守卫的端点」⇒ 等价且更贴近真实威胁）。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **工具输出是「信号」不是「结论」** ⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ **判据必须独立成表** + **同步闸** + **方向各异的棘轮**。
- ⚠️ **DB 有唯一约束 ≠ API 层已兑现**（批 S2k）⇒ ⇒ ⇒ 约束只保证「写不进去」⇒ ⇒ ⇒ 保证不了**错误可读** ⇒ ⇒ ⇒ 说「项目内唯一」之前 ⇒ 先问「**重复时用户看到什么**」。
- ⚠️ **「断言」形状因端点而异** ⇒ ⇒ ⇒ 「无权 ⇒ 404」/「无权 ⇒ 空列表」/「失败项」**不能塞进同一套矩阵**。
- ⚠️ **`client` fixture 现在**真跑守卫**（批 S2m · 路线 D）⇒ ⇒ ⇒ 无权 ⇒ **自动补授权** ⇒ ⇒ ⇒ 断言「无权 ⇒ 404」的用例**必须**用 `strict_client` 或 `no_auto_grant` ⇒ ⇒ ⇒ 否则**假绿**（bug-2321 的口径**没变**）。
- ⚠️ **静态分析的假阴性头号来源 = 「按名字识别」**（批 S2m）⇒ ⇒ ⇒ 路由变量名 / 函数名都**不能当保证** ⇒ ⇒ ⇒ 改成按类型 / 按所在对象识别 ⇒ ⇒ ⇒ 且**「看不见」本身必须是个错误**（规则 4）。
- ⚠️ **枚举的输入源要「现场」而非「产物」**（批 S2m）⇒ ⇒ ⇒ 导出的 `openapi.json` 会滞后 ⇒ ⇒ ⇒ 忘了 regen ⇒ 新端点无人看管 ⇒ ⇒ ⇒ 棘轮改从 `app.openapi()` 现场生成 + 双源交叉。
- ⚠️ **ajv 的 `format` 要自己注册**（批 S2l）⇒ v8 core **静默忽略**未注册的 format ⇒ ⇒ ⇒ 契约里的 `format: uuid` **零约束力** ⇒ ⇒ ⇒ **任何新端点接进 ajv 校验 ⇒ 顺手确认 format 已注册**。
- ⚠️ **契约外的字段改名/改类型 ⇒ 页面会哑掉**（批 S2l：`verified_by` / `author_id` ⇒ uuid ⇒ 页面不再显示人名）⇒ ⇒ ⇒ **契约优先**（CLAUDE.md）⇒ ⇒ ⇒ 想保人名 ⇒ **改契约**（加 `username`）⇒ 那是另一件事。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
- ⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的** ⇒ ⇒ ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）⇒ ⇒ ⇒ 正文只留**判据**，细节指 `docs/solutions/`。
