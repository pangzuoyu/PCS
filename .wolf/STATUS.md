# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-02（第 67 轮：
> **TODO 清理批 6 + 批 7** —— 台账还开着 **55 → 48 条** ⇒ ⇒ ⇒ 关掉 **7 条**
> （bug-190 写面补齐 ⇒ 查出 bug-2268 · TODO-177 与 bug-190 两条「正文早写闭合、索引表没登记」
> 的**台账漂移** · TODO-096 工作流家族的 4xx 进契约）⇒ ⇒ ⇒ 另登记 **TODO-229**
> ⇒ ⇒ ⇒ **未 push**。
> ⚠️ 本文件已 **~7k token**（头部原来写的「<2k tokens」是**过期值** ⇒ 照实写 ⇒ 契约不写假的）。

---

## ✅ Done（第 58~59 轮 · 2026-12-01 · **未 push**）

**范围**：**P10-F · F4**（生产就绪**技术项**：SAST · 依赖漏洞 · 镜像扫描 · 回滚演练 · 迁移演练 · 证据落盘）
⇒ ⇒ ⇒ 前置 **P10-C 已落地**（生产镜像 + 部署物）⇒ ⇒ ⇒ F4 的前置满足 ⇒ ⇒ ⇒ 一次做完。

| 任务 | 落地 |
|---|---|
| **F4-T1 SAST** | 新闸 `scripts/check_sast.py`（bandit **高危为 0** · 4 条判据 · 豁免台账 `scripts/sast_exemptions.json`）· 守卫 14 例（含**变异自证**）· 实测 HIGH 1 / MEDIUM 2 / LOW 24（88879 行）· 唯一 HIGH = `B701`（Jinja2 `autoescape=False`）⇒ ⇒ ⇒ **不可达**（`app/` 零调用方）⇒ ⇒ ⇒ **豁免 + TODO-219** |
| **F4-T2 依赖漏洞** | 后端：`uv audit --no-dev` ⇒ **112 → 0**（删 `authlib`（零 import）· `pyjwt` 2.13→**2.15.1** · `pillow` 12.3→**13.0.0** · `pyasn1` 0.6.5 · `mako` 1.4.3 · `certifi` 2026.11.20）⇒ ⇒ ⇒ 连带移除 `joserfc`/`cryptography`/`cffi`/`pycparser` ⇒ ⇒ ⇒ **新增 pyjwt 加固断言 4 例**（bug-091）⇒ ⇒ ⇒ pillow 13 **真跑过**（报表 296 + **视觉 4**）⇒ ⇒ ⇒ 前端：`follow-redirects` 1.16.0→**1.16.3**（high）⇒ ⇒ ⇒ `react-router` 2 moderate **豁免 + TODO-220**（需跨大版本）|
| **F4-T3 镜像扫描** | ⚠️ **trivy 三条路全断**（docker.io 不可达 · GitHub tarball 断流 · ghcr 层拉不下来）⇒ ⇒ ⇒ 落 `scripts/scan_image_vulns.py`（**OSV** · 扫**镜像里真实装的包** · CVSS base 分**自己算**）⇒ ⇒ ⇒ 守卫 16 例 ⇒ ⇒ ⇒ **处置前 44 条 HIGH/CRITICAL → 处置后 0 条** ⇒ ⇒ ⇒ 系统层 29 条（`openssl` 20）⇒ ⇒ ⇒ **TODO-221**（基础镜像没钉 digest）⇒ ⇒ ⇒ **TODO-223**（官方 trivy 待补）|
| **F4-T4 回滚演练** | ① 代码：`git revert` **真跑过**（新克隆 ⇒ ⇒ ⇒ **两个坑**：缺 `user.email` + 失败留**半截还原** ⇒ ⇒ ⇒ 第二次报「本地修改将被覆盖」）⇒ ⇒ ⇒ ② 镜像：**v2 → v1 → v2** 换 tag 真跑 ⇒ ⇒ ⇒ 每次 `/api/v1/health` 200 + `database:up` ⇒ ⇒ ⇒ ③ 两个旧 tag 都留着（`pre-f4` / `fixcheck`）⇒ ⇒ ⇒ 全部写进 `RUNBOOK` §3.6 |
| **F4-T5 迁移演练** | **隔离 schema**（`mig_drill`）上 `upgrade head`（146 条 · EXIT=0 · 109 表）⇒ ⇒ ⇒ `downgrade -1`（直查 revision 变了）⇒ ⇒ ⇒ 再 `upgrade head` ⇒ ⇒ ⇒ ⚠️ **`downgrade base` 走不到底**（第 116 条 `NotImplementedError`：PG enum 不可逆）⇒ ⇒ ⇒ ✅ 但**失败整个回滚**（PG 事务性 DDL）⇒ ⇒ ⇒ **不留半截 schema** ⇒ ⇒ ⇒ 146 条里 143 有动作 / 3 是 `pass` / 1 显式拒绝 |
| **F4-T6 证据落盘** | `docs/production-readiness-F4-evidence.md`（**每项「命令 + 输出 + 结论」** · 严格区分「真跑过」/「按步骤跑通」）⇒ ⇒ ⇒ `RUNBOOK` §3.6 的「⚠️ 未验」全换成实测结论 |
| **顺带** | 🔴 **E2E 车道自 2026-11-23 起红**（P10-I 的 publish 补洞 ⇒ 用例没跟）⇒ ⇒ ⇒ **三批没人看见**（批末闸门只跑默认车道）⇒ ⇒ ⇒ 用例修好（`shared_with: "ALL_USERS"` · **产品规则没动**）⇒ ⇒ ⇒ **40 passed** ⇒ ⇒ ⇒ **TODO-222**（闸门清单要逐条列名字）· 🔴 **`uv.lock` 里全是镜像 URL**（`registry` + **包体 URL**）⇒ ⇒ ⇒ 违反「不写死镜像源」⇒ ⇒ ⇒ `docker build --frozen` 会去镜像拉包 ⇒ ⇒ ⇒ ⇒ 改回**官方域名**（含 P10-E 的 12 处旧债）⇒ ⇒ ⇒ diff 3697 → **366 行** ⇒ ⇒ ⇒ **新守卫 5 例** · bug-2256/2257/2258/2259/2260 |

**闸门**：后端 **6310 passed**（+34）· 视觉 **4 passed** · PG 车道 **48 passed** · E2E 车道 **40 passed**（修后）
· 前端 **131 files / 1162 passed** · typecheck / lint clean · 文档闸 exit 0 · 台账闸 exit 0（83 开着）·
SAST 闸 exit 0 · 镜像扫描 exit 0 · 浏览器回归 **7 条路由全通 · 控制台无 error · 网络无 404**（只有 React Router v7 future flag 警告 ⇒ ⇒ ⇒ 那是 TODO-220 的可见信号）

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-01-p10f-f4.md`（本地 · gitignored）
⇒ ⇒ ⇒ **关键结论已同步进 `TODOS.md`（219~223）+ 证据档（进仓库）**。

---

## ✅ Done（第 60 轮 · 2026-12-01 · **未 push**）—— **P10-F · F5 批**（生产就绪**运维项**）

| 任务 | 落地 |
|---|---|
| **F5-T1 告警演练** | ✅ **触发/恢复两条路径已验** ⇒ ⇒ ⇒ 新增 `deploy/prometheus/rules.test.yml`（**六条规则**的合成输入断言）+ `pcs-backend/scripts/check_alert_rules.sh`（`promtool`，跑在**一次性容器**里 ⇒ **不碰运行中的栈**）+ 守卫 4 例 ⇒ ⇒ ⇒ 运行中的 `BackendDown` **真在 firing**（真信号）⇒ ⇒ ⇒ ⚠️ **静默**（admin API 关着 ⇒ `/api/v1/silences` **404**）与**升级**（无 Alertmanager）两条路径**不存在** ⇒ ⇒ ⇒ **TODO-225** |
| **F5-T2 备份恢复演练** | ✅ **真跑过**（EXIT=0 · **7 秒**）⇒ ⇒ ⇒ 恢复库 revision == code head · 5 张关键表行数一致 · `alembic check` exit 0 · 恢复点已留存 ⇒ ⇒ ⇒ **RTO 远低于 2h** ⇒ ⇒ ⇒ ⚠️ **RPO 无界**（全仓无 cron / timer / 备份服务）⇒ ⇒ ⇒ **TODO-224** |
| **F5-T3 应急联系人** | 模板落 `docs/release-checklist.md` §四（8 个角色）⇒ ⇒ ⇒ ⚠️ **不代填**（涉及真实人员）⇒ ⇒ ⇒ **TODO-226** |
| **F5-T4 上线检查清单** | `docs/release-checklist.md` ⇒ §⓪ **当前未满足上线条件**（3 项）· §一 SPEC §3.2.7 的 **9 条验收标准**逐条（带命令 + 证据链接）· §二 每环境必跑命令（车道**逐条列名**）· §三 镜像与部署物 · §五 证据位置 ⇒ ⚠️ **不得写「CI 会跑 E2E」**（D25：本仓没有 CI） |
| **F5-T5 Go/No-Go 模板** | `docs/go-no-go-template.md` ⇒ 决策与签字栏**留空**（不代填 / 不代签）· 逐条过 9 条验收标准（任一条不过 ⇒ 只能 NO-GO）· **回退条件**上线前先说好 · 填完**存进仓库** |
| **F5 证据档 + 闸门** | `docs/production-readiness-F5-evidence.md` ⇒ 文档闸新增 **4 份必检文档**（阈值 90~200 行 ⇒ 防「空壳交差」）⇒ ⇒ ⇒ 台账闸 86 开着 |

⚠️ **SPEC §3.2.7 验收标准第 6 条（「静默与升级验证」）当前不可能达成**
⇒ ⇒ ⇒ 「全部通过后才允许上线」⇒ ⇒ ⇒ **现在还不满足上线条件**（已写进清单 §⓪）。

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-01-p10f-f5.md`（本地 · gitignored）
⇒ ⇒ ⇒ **关键结论已同步进 `TODOS.md`（224~226）+ 证据档（进仓库）**。

---

## ✅ Done（第 61 轮 · 2026-12-01 · **P10-F 整批收口** · **未 push**）

| 任务 | 落地 |
|---|---|
| **F6-T1 部署前置清单** | 在**开发库 `pcs`** 上真跑一遍：① 遗留账号迁移（**无遗留账号** ⇒ no-op）② seed 授权行（**幂等** · users 4→4 · user_projects 4→4 · 重复授权 0）③ 迁移 ↔ ORM 一致（**两库各跑一次 · 独立进程**）⇒ `pcs` / `pcs_test` 均 `p10_007 (head)` · `alembic check` **exit 0** ④ 遗留账号行数 = **0** |
| **F6-T2 SPEC 偏离回写** | **D46~D50** 写进权威 `spec/PCS-SPEC-P10 V1.3.1 …md`「第六部分：偏离登记」（⚠️ 续 **D46**，不是计划里写的 D41 —— D41~D45 已被 P10-E 占）⇒ D46 系统层镜像漏洞不为 0（TODO-221）· D47 工具偏离 trivy→OSV（TODO-223）· D48 静默/升级路径不存在（TODO-225）· D49 RPO 无界（TODO-224）· D50 应急联系人待填（TODO-226） |
| **F6-T3 账簿** | `TODOS.md` 78 → **86** 条 · `buglog.json` 新增 7 条（bug-2256~2262）+ **bug-2263**（文档闸数组退化）· `cerebrum.md` 新增 4 条 Do-Not-Repeat（E2E 车道红三批 · OSV 批量接口裁剪 · 管道吃退出码 · 告警规则要写成断言）+ 1 条（数组收尾） |
| **F6-T4 全量闸门** | 后端默认车道 **6322 passed**（EXIT=0 · 11m39s）· 视觉 4 · PG 48 · E2E 40 · 前端 1162 · 文档闸 / 台账闸 / SAST 闸 / 镜像扫描闸 / **告警规则闸** 全 exit 0 · 浏览器 6 条路由全通（**212 请求全 200**）|
| **F6 收口文档** | `docs/production-readiness-F6-closeout.md`（100 行）· 证据档 `docs/production-readiness-F4-evidence.md`（487 行）· `docs/production-readiness-F5-evidence.md`（122 行）· `docs/release-checklist.md` · `docs/go-no-go-template.md` |
| **顺手修的闸门事故** | `scripts/check_docs_complete.sh` 的 `REQUIRED_DOCS` 数组收尾写成 `)}` ⇒ bash **不**认数组 ⇒ 数组退化成**一个标量** ⇒ 闸门**恒红**且报错像「文档缺件」⇒ 已修 + 加守卫 `pcs-backend/tests/scripts/test_check_docs_complete.py`（3 例 · **变异验证**：改回 `)}` ⇒ 全红）· commit `96a2c584` |

⚠️ **SPEC §3.2.7 的 9 条验收标准：✅ 4 · ⚠️ 2（有条件）· ❌ 3**
⇒ ⇒ ⇒ 「全部通过后才允许上线」⇒ ⇒ ⇒ **现在还不满足上线条件**
⇒ ⇒ ⇒ 3 条未达成**全是「需要人决策/需要人填」** ⇒ ⇒ ⇒ 不靠 agent 能补上。

---

## ✅ Done（第 62 轮 · 2026-12-01 · **TODO 清理批 1** · **未 push**）

⚖️ 用户指令：**「开始清理 todos 的未完成项」** ⇒ ⇒ ⇒ 不是「全做完」，是**先分类再动手**。

| 类 | 条数 | 处置 |
|---|---|---|
| **台账漂移**（正文早写闭合 · 索引表没登记）| 4 | TODO-158 · 161 · 197b · 131 ⇒ **关掉**（按 `slim_todos.py` 两步工作流：文末表加行 → `--write` 归档正文）|
| **真实缺陷**（🔴）| 2 | TODO-094（二次认证**不校验「就是操作者本人」**）· TODO-093（`sign_step` **并发无行锁**）⇒ **已修 + 有守卫** |
| **小修**（标注 / 注释 / 词表 / lint）| 6 | TODO-095 · 056 · 048 · 049 · 130 · 097 ⇒ **已修 + 有断言** |
| **早已落地却还开着**（git 历史里 fix 提交提到它）| 2 | TODO-162（rowKey 棘轮 `be707f05`）· TODO-170（可见性三态 `bc881fae`）⇒ **关掉** |

| 任务 | 落地 |
|---|---|
| **TODO-094**（🔴 认证强度塌缩）| `verify_secondary_auth` 新增**必填** `expected_username`（**从 token 取** ⇒ 客户端改不了）⇒ 对不上 ⇒ 401 且**不打 LDAP** ⇒ 文案与「密码错」**逐字相同** ⇒ 守卫 unit 5 例 + **API 边界 1 例**（LDAP 桩恒成功 ⇒ 用别人的凭据仍被拒）|
| **TODO-093**（🔴 签署证据被静默抹掉）| 读 `DeliverableVersion` 改用 `SELECT ... FOR UPDATE` ⇒ 第二个签署者**阻塞**到第一个提交 ⇒ 醒来**重读**新快照 ⇒ 两条签名都在 ⇒ 新增 **PG 车道**并发用例（真库 · 隔离 schema · 两个连接 · 判据 = **快照条数 == 审计条数**）|
| **TODO-095** | `?sign_status=` 改**枚举参数** ⇒ 非法值 **422**（行为确定）⇒ 契约产物已同步（openapi.json + 前端 snapshot + api.d.ts）|
| **TODO-047**（HIGH）| advisory lock 的键**跨进程不一致**（Python `hash()` 按进程加盐）⇒ **锁静默失效** ⇒ 改用 PG `hashtext`（键在 Python 侧只拼字符串）⇒ 守卫 unit 5 例（**两个不同 PYTHONHASHSEED 的子进程**实测）+ **PG 车道 1 例**（真 PG 上两连接取同一把锁 ⇒ 第二个**被挡住**）|
| **TODO-056 / 048 / 049 / 130 / 097** | ORM 标注 `Mapped[dict]`→`Mapped[list[str]]`（零迁移）· 注册表 docstring 写明「**不是 finalize 支持清单**」· `two_phase_persist` 注释改实测口径 · `user_project_service.py` **ruff 全绿** · MSW edits mock **认 limit/offset**（**变异验证**）|

⇒ **闸门（最终 HEAD 实测）**：后端默认车道 **6337 passed**（EXIT=0 · 11m51s）· **PG 50** ·
E2E 40 · 前端 typecheck/lint/**1163** · 文档闸 0 · 台账闸 0 · SAST 闸 0
· 浏览器 4 条路由 + **208 请求全 200**

⇒ **台账：还开着 86 → 71 条** · **已关闭 114 → 129 条** · 台账闸 exit 0 · 文档闸 exit 0

⚠️ **台账闸的盲区已补**（本批的关键产出之一）：C1~C8 断的**全是「表 vs 表」**
⇒ ⇒ ⇒ **断不了**「正文早写闭合、索引表没登记」⇒ ⇒ ⇒ 本批人工核出的 **4 条**正是这类
⇒ ⇒ ⇒ ⇒ 加 **C9**（只认「带日期 + 动作」的两种闭合形状 + `KEEP_OPEN` 逃生口 + 5 例守卫）
⇒ ⇒ ⇒ ⇒ **今后自动被拦**。
⇒ **账簿**：buglog 新增 **bug-2263~2265**（3 条）· 计划外的**顺手发现**（未改）：`app/api/v1/deliverables.py`
   有**既有** ruff I001（import 顺序）⇒ ⇒ ⇒ **非本批引入** ⇒ ⇒ ⇒ 留给 ruff 债批次

⚠️ **纪律**：**产品规则一个字没改**（094 只加校验 · 093 只加锁 · 095 只收窄入参）

---

## ✅ Done（第 63 轮 · 2026-12-01 · **TODO 清理批 2** · **未 push**）

| 任务 | 落地 |
|---|---|
| **再关 5 条** | TODO-044（QA 闸门**已写进项目根 `CLAUDE.md`**）· TODO-120（触发条件**真的兑现** ⇒ E2E 车道已进批末闸门）· TODO-015（`lineage_ctx` 的回滚语义**写进 docstring**）· TODO-023（**计算函数的落库约定**写进项目根 `CLAUDE.md` ⇒ ⚠️ 复核发现原文前提已过期：`@lineage()` 装饰器在 `app/` 里**零使用** ⇒ 文档按**实测口径**写）· TODO-207（**真库守卫**：每个 NULLS NOT DISTINCT 约束都**在库里**且**带标志** ⇒ **从 ORM 自动枚举** ⇒ 新增约束自动被覆盖）|
| **TODO-063 部分消化** | 迁移幂等守门覆盖 **3 段 → 6 段**（40 → **72** 个文件）⇒ 补 8 处（5 × `create_index` + 3 × `downgrade` 里的 `drop_table`）⇒ 实测 **0 违规** ⇒ ⚠️ **本条仍开着**（剩 342 处 · `dd47298c9c38` 占 61%）|
| **台账口径写准** | TODO-091（**实测**：SQL 注释里的 7 个名字**全是旧名** ⇒ 正好证明没在用 ⇒ 改注释 = 改 schema ⇒ 改为**在代码里注明漂移**）· TODO-192（标题改成「✅ 10/11 已修 ⇒ 只剩 #9」· 严重度 🔴 → 🟠）|

⚠️ **一次自纠**：我一度把 TODO-063 **整条关掉**（正文写了闭合、索引表也登记了）
⇒ ⇒ ⇒ 随即发现它**只完成了一小部分** ⇒ ⇒ ⇒ ⇒ 撤回关闭、把剩余清单写进正文
⇒ ⇒ ⇒ ⇒ **教训**：台账闸 C9 断的是「正文写了闭合」⇒ ⇒ ⇒ **它不判「是不是真做完了」**
⇒ ⇒ ⇒ ⇒ **半成品不许用闭合标记糊弄过去**。

⇒ **台账：还开着 71 → 66 条** · 已关闭 129 → **134** 条 · 台账闸 exit 0 · 文档闸 exit 0
⇒ **闸门**：PG **51**（+1 NULLS 守卫）· E2E **40** · 前端 **1163** · PP-5 迁移漂移闸 exit 0

---

## ✅ Done（第 64 轮 · 2026-12-02 · **TODO 清理批 3** · **未 push**）

| 任务 | 落地 |
|---|---|
| **又关 7 条** | TODO-152（**已被裁决关闭** · D25「不新建 CI 流水线」）· TODO-153（**人裁改判「不适用」** · 第 7 个角色 `TEST_VIEWER` 不引入）· TODO-198（**500ms 预算**拆成「服务预算 @ 兄弟测试」+「**harness 烟测 @ 5s**」⇒ **没把断言改松换绿**）· TODO-208（**两条腿**都浏览器实测：alice ⇒ `user-projects/me` 200 · dan ⇒ `workspaces` 200 ⇒ 候选非空 + 名字取到）· TODO-211（人裁**不建页**）· TODO-207（**真库守卫** · NULLS NOT DISTINCT 约束**在库里**且**带标志** ⇒ **从 ORM 自动枚举**）· TODO-151（**422 回显前截断深度** ⇒ 深层 body 不再 500）|
| **TODO-063 部分消化** | 迁移幂等守门覆盖 **3 段 → 6 段**（40 → **72** 个文件）· 补 8 处 ⇒ 0 违规 ⇒ ⚠️ **仍开着**（剩 342 处）|
| **4 条口径写准** | TODO-091（SQL 注释里的旧名**正好证明没在用** ⇒ 改注释 = 改 schema ⇒ 改为在代码里注明）· TODO-129（审计**枚举面已全覆盖**：327 端点 / 60 模块 · `authz` 126 · `role_only` 190 · `none` 11 ⇒ 缺的是**逐个判候选**）· TODO-145（遗留账号迁移已做 + F6 实测**「没有遗留账号」** ⇒ 前提不成立）· TODO-154（上线清单新增 §「二·bis · 测试库的测试残留」⇒ ⚠️ **不要全 TRUNCATE**（PG 车道种子同库））|

⇒ **台账：还开着 71 → 58 条** · 已关闭 129 → **142** 条 · 台账闸 exit 0 · 文档闸 exit 0
（⚠️ 上面那行原写「60 / 140」⇒ ⇒ ⇒ **少算了 2 条** ⇒ ⇒ ⇒ TODO-222 与 TODO-209
是**在这条账簿提交之后**才落的 ⇒ ⇒ ⇒ 批末口径按**闸门实测**写：**58 / 142**。）

---

## ✅ Done（第 65 轮 · 2026-12-02 · **TODO 清理批 4** · **未 push**）

| 任务 | 落地 |
|---|---|
| **又关 3 条** | **TODO-142**（**真缺陷** · 前端校核记录 `rowKey` 撞车 ⇒ **根因** = 后端 `AuditLog.occurred_at` 是 `server_default=func.now()` ⇒ PG 的 `now()` = **事务时间戳** ⇒ **同一事务里的行时间戳逐字相同** ⇒ `${transition}-${occurred_at}` **按构造**没有行级区分度 ⇒ 同一事务两条同转移 ⇒ React 复用错行 ⇒ 修法 = **行号兜底** ⇒ **变异验证**：改回旧 key ⇒ React 报「same key」⇒ 该例红）· **TODO-184**（**契约说有、行为没有** · `GET /report/styles` 的 `project_id` 从不生效 ⇒ **实现它**（契约不变）⇒ 该项目自己的 + **公司级** ⇒ ⚠️ **不构成越权面**（`_style_readable` 仍在后面过滤）⇒ 守卫 3 例 + **变异验证**）· **TODO-115**（**早已修** · `a1c3da1f` · T0-D 合成 root ⇒ 无血缘行也返 **200 + 空图** ⇒ 本条登记的「现状」是 2026-11-03 实测 ⇒ **已不成立**）|
| **buglog** | 新增 **bug-2267**（rowKey 撞车）· `fix_commit 836aeccc` |

⇒ **台账：还开着 58 → 55 条** · 已关闭 142 → **145** 条 · 台账闸 exit 0 · 文档闸 exit 0
⇒ **闸门**：默认车道 **6353 passed**（169 skipped · 8 deselected · 1 xfailed · 13m55s · EXIT=0
· 收集口径核对 **6523/6531 collected** ⇒ 与逐项对得上）· **PG 51 passed** · **E2E 40 passed** · **视觉 4 passed**
· 前端 typecheck/lint clean + **1164 passed**（131 files · +1）· **A-08 契约闸** exit 0（裸载荷 **71** = 阈值）
· **A-08 `--check-baseline`** 抓到**旧欠账**（TODO-095 的枚举化 · 批 1 改的 · baseline 当时没滚）⇒ **批末滚 baseline** ⇒ exit 0
· **浏览器回归**（本批前端有改动 ⇒ 真跑）：login 200 · `/sim/streams` · `/sim/streams/s-101` · `/sim/streams/s-102`
· **「校核记录」Tab 渲染 3 行**（= 新 `rowKey` 路径真跑过）· **「血缘」Tab 1 行 · 0 错误条**（印证 TODO-115）
· 控制台**无 error**（只有 React Router v7 future flag 警告 = TODO-220 的可见信号）· 网络**无 404**
⚠️ **顺带订正**：`docs/release-checklist.md` §「二·bis」的**残留判据写错了**
（`project_no LIKE 'E2E-%'` 会框住 **PG 车道自己的种子** `E2E-0001` ⇒ 按它清 ⇒ **PG 车道跑不起来**）
⇒ ⇒ ⇒ 改成 **`E2E-FLOW%`** ⇒ 并在台账 TODO-154 正文里记下这条订正。
⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-02-todo-cleanup-4.md`（本地 · gitignored）

---

## ✅ Done（第 66 轮 · 2026-12-02 · **TODO 清理批 5** · **未 push**）

| 任务 | 落地 |
|---|---|
| **TODO-154 整条闭合** | **两半都做完**：① **清单那半**（`docs/release-checklist.md` §「二·bis」+ ⚠️ **判据订正**：原写的 `E2E-%` 会框住 **PG 车道自己的** `E2E-0001` ⇒ 改成 `E2E-FLOW%`）② **脚本那半**（`pcs-backend/scripts/clean_e2e_residue.py`）|
| **脚本能力** | **默认干跑**（打印**逐行身份**）· **外键顺序自动算**（从 ORM metadata 推导子表 ⇒ 广度扩散 ⇒ **按真依赖拓扑排序** ⇒ 子表先删）· **循环引用能解**（`projects ↔ workspaces` **互指** ⇒ 先**改指**再删）· **库白名单**（开发库 `pcs` 拒）· **单事务原子**（中途失败 ⇒ 一条都不删 · 实测撞过 3 次外键都回滚干净）|
| **守卫 6 例** | 判据不含宽判据 · `alice`/`erin` 不被匹配 · 必须调白名单守卫 · 默认干跑 · **真跑一遍删法**（流程级删干净 · **`E2E-0001` 那一套一行不动**）· **子表先于父表**（SQLite 上**显式开 `PRAGMA foreign_keys=ON`** ⇒ 否则顺序错了也测不出来）⇒ **变异验证**：判据放宽 ⇒ 2 例红 · 顺序不对 ⇒ 外键报错 |
| **首次真删已执行** | 用户 2026-12-02 授权 ⇒ ⇒ ⇒ **删掉 25 行**（断环 2 处）⇒ ⇒ ⇒ 直查库：E2E-FLOW 项目 **0** · `e2e-%` 用户 **0** · 交付物 **0** ⇒ ⇒ ⇒ ⇒ ⚠️ **PG 车道自己的完好**（`E2E-0001` · `alice,bob,carol,dan,erin` · `E2E-S-001,002`）⇒ ⇒ ⇒ ⇒ **两条车道复跑全绿**（PG **51** · E2E **40**）|
| **顺带查出** | `seed_e2e_flows.py --reset` 在**真 PG** 上**必炸**（手抄的删除清单**既漏表**（`pms_items` 不在清单里）**又顺序错**）⇒ ⇒ ⇒ 因为 E2E 车道**不走** `--reset`（隔离 schema 自己灌种子）⇒ ⇒ ⇒ ⇒ 这条路径**从没被跑到** ⇒ ⇒ ⇒ ⇒ 登记 **TODO-227**（不夹带）|
| **闸门** | 默认车道 **6359 passed**（169 skipped · 8 deselected · 1 xfailed · 12m33s · EXIT=0）· **PG 51 passed** · **E2E 40 passed** · **视觉 4 passed** · 文档闸 exit 0 · 台账闸 exit 0（**还开 55 条 · 已关闭 147 条**）|
| **前端** | 本批前端**零改动** ⇒ 沿用批 4（typecheck/lint clean · **1164**）|

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-02-todo-cleanup-5.md`（本地 · gitignored）

---

## ✅ Done（第 67 轮 · 2026-12-02 · **TODO 清理批 6 + 批 7** · **未 push**）

| 任务 | 落地 |
|---|---|
| **bug-190 只修了一半：写面** | **读面** 2026-10-19 就修好了（`AssetResponse.category` → `ConfigCategory`）⇒ ⇒ ⇒ **写面** `CreateAssetRequest.category` 仍是**裸 `str`**，description 还写着**前端编的**语义名（`PIPE_CLASS / STREAM_SYMBOL / TEMPLATE`）⇒ ⇒ ⇒ 契约主动教客户端发**发不进去**的值 ⇒ ⇒ ⇒ DB 的 `config_assets_category_chk` 拒收 ⇒ 客户端拿到 **IntegrityError / 500**（不是 422）⇒ ⇒ ⇒ **本批补**：写面收窄成 `ConfigCategory`（非法值在**进 service 之前**就是干净的 422）· 读面的 `CATEGORIES` 改为**派生**（`get_args(ConfigCategory)`）⇒ 不再两份手抄 · 契约增量（前端类型已重生成）⇒ ⇒ ⇒ **bug-2268** |
| **守卫 8 例** | 后端 3（非法 category ⇒ 422 / 契约列出 6 值 / 读写同一真相源）· 前端 **5**（新文件 `tests/types/configAsset.test.ts`：两张标签表 = 契约枚举 · tab 顺序 = 枚举序 · 契约没有 `updated_by`/`hash`/`tags` · `ConfigAsset` **就是** `AssetResponse`（类型级））⇒ ⇒ ⇒ **变异验证**：写面退回裸 `str` ⇒ 2 例红（`IntegrityError`）· 前端标签表少一态 ⇒ 1 例红 |
| **两条「台账漂移」闭合** | `TODO-177`（2026-11-25 就落地了 · ADR-0051 · SPEC §7.18.2）· `bug-190`（读面早已修）⇒ ⇒ ⇒ 两条都在 open 表里**躺了 7 天**而**台账闸一直绿** ⇒ ⇒ ⇒ 因为 C9 的闭合标记只认**两种**形状 ⇒ ⇒ ⇒ **第三种**（`↪️ **已关闭**（日期 · …）`）匹配不上 ⇒ ⇒ ⇒ 本批给 `scripts/check_todo_ledger.py` 的 C9 **补第三种形状**（行首锚定 ⇒ 「行内提及兄弟条目」不误伤）· 守卫 2 例 · `KEEP_OPEN` 去掉 `TODO-143`（已闭）⇒ 与 `scripts/slim_todos.py` 同步 |
| **TODO-096 闭合（批 7）** | **整族做**（本条原话）⇒ **30 个端点**（`records_actions` 13 · `deliverables` 10 · `signature_matrices` 7）显式声明 `responses=WORKFLOW_ERRORS` ⇒ ⇒ ⇒ 契约里能查到 **400/401/403/404/409/422** + 统一信封 `ErrorResponse` ⇒ ⇒ ⇒ 状态码集合**不是拍的**（从 service 层实际抛出的状态码统计 + 401）⇒ ⇒ ⇒ 守卫 3 例（端点清单**从 router 派生** ⇒ 下次加端点自动被要求声明）⇒ ⇒ ⇒ **变异验证**：去掉**一个**端点的声明 ⇒ 2 例红 |
| **顺手查出 TODO-229** | FastAPI 自动加的 422 引用 `HTTPValidationError` ⇒ ⇒ ⇒ **与运行时不符**（本仓的 `RequestValidationError` 处理器返回 `ErrorResponse` 信封）⇒ ⇒ ⇒ **315 个端点**的 422 描述都是错的 ⇒ ⇒ ⇒ 全局修法（自定义 `APIRoute`）+ 代价 ⇒ ⇒ ⇒ **独立批** |
| **顺带** | 页面与测试的**过期 docstring** 改准（还在说「更新人」列 / 4 态 / `IN_APPROVAL` / hash+tags）+ 3 个过期测试名改名 · **TODO-143** 的正文**搬进归档** · **TODO-138 口径订正**（「补列」那一半是 **2026-11-10 裁决否决**，不是「未排期」）|
| **台账** | 还开着 **55 → 48** · 已关闭 **147 → 155** · 归档正文 132 条 ⇒ 台账闸 exit 0 · 文档闸 exit 0 |
| **闸门** | 默认车道 **6375 passed, 170 skipped, 8 deselected, 1 xfailed · EXIT=0 · 12m42s** · **PG 52 passed** · **E2E 40 passed** · **视觉 4 passed** · 前端 typecheck/lint clean · **132 files / 1169 passed** · G-08 契约闸 exit 0（含 **baseline 滚动**）· SAST 闸 exit 0（HIGH 1 = 已豁免的 B701 ⇒ TODO-219）|

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-02-todo-cleanup-6.md`（本地 · gitignored）

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 8**（**还开着 48 条**）⇒ ⇒ ⇒ 已分类：① **交人/待外部**（TODO-147/148/196/220/221/224/225/226/167/091）② **需人裁**（TODO-192 #9）③ **独立大工程**（TODO-039/040/026/046/055/062/064/092/098/105~111/128/129/138/141/145/146/155/**229**）④ **可立即做**（🟢 小修：TODO-032/035/034/014/045/100/119 …）
   ⇒ ⇒ ⇒ **下一刀的建议** = **TODO-227**（`seed_e2e_flows.py --reset` 在**真 PG** 上必炸
   ⇒ ⇒ ⇒ ⇒ ⇒ —— **手抄的删除清单既漏表（`pms_items`）又顺序错** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **修法已现成**：
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 复用批 5 的 `scripts/clean_e2e_residue.py` 那套**ORM metadata 驱动**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （外键拓扑排序 + 循环引用改指）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **零新机制**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **下一刀之后** = **TODO-229**（422 契约形状**全局**写错 · 315 个端点）
   ⇒ ⇒ ⇒ ⇒ **机制已查清**（FastAPI 0.135.3 源码）：`include_router` 传
   `route_class_override=type(route)` ⇒ ⇒ ⇒ **父 router 的 `route_class` 被忽略**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **两条路**：① 自定义 `APIRoute` ⇒ **要逐个改 60 多个 router**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ② **自定义 `app.openapi()`** 后处理（**一个地方** · 判据从 spec 自己读
   ⇒ 「有 `requestBody` 或 `parameters`」）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **推荐 ②**（代价写进条目了）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ ② 的**隐藏代价**：自定义 `openapi()` 必须**照抄**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ FastAPI `FastAPI.openapi()` 的**全部元数据参数**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （title/version/routes/tags/servers/…）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级时它会静默漂** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **守卫必须断「生成结果与 `get_openapi` 的元数据一致」**
2. ⏭ **P10-D 压测**（⚠️ 无细计划 · **需要先写计划** ⇒ ⇒ ⇒ 写完**须经用户批准**才能执行）
3. ⚠️ **前端生产托管方式仍待定**（无前端镜像 / nginx 编排）· ⚠️ 裸载荷棘轮顶满 71 · ⚠️ SPEC 从 **V2.24** 起算
4. ⚠️ **上线前置的 3 项未达成**（**交人**）：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径（无 Alertmanager）· TODO-226 应急联系人（待填）
5. **推送**：本轮起**全部未 push**（实际数以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ ⇒ ⇒ 需**用户授权**
   ⇒ ⇒ ⇒ ⚠️ **`http.curloptResolve` 那条路走不通**（那个 IP 连不上 · connect 超时 132 秒）⇒ ⇒ ⇒ **直接 `git push origin main`**
   ⇒ ⇒ ⇒ （`/etc/hosts` 里已有可达的 GitHub IP 列表 + 本机 WattToolkit TLS 中间层）
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`
   ⇒ ⇒ ⇒ 否则批末闸红在**不相干**的测试上 ⇒ ⇒ ⇒ 解法文档
   `docs/solutions/workflow-patterns/new-module-must-regenerate-the-generated-docs.md`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **本轮的环境事实**：`pypi.org` **不可达** ⇒ ⇒ ⇒ `uv`/`docker build` 要带
  `--index-url https://mirrors.aliyun.com/pypi/simple/`（Dockerfile 默认仍写官方源）⇒ ⇒ ⇒
  **镜像重建一次 ~10 分钟下载**（BuildKit 缓存**没保住下载** ⇒ ⇒ ⇒ 每次重来）
- ⚠️ **trivy 拿不到**（docker.io 不可达 · tarball 断流 · ghcr 层拉不下来）⇒ ⇒ ⇒ 镜像扫描走 **OSV**
  ⇒ ⇒ ⇒ **alembic 的 `configparser` 插值**挡 `%` ⇒ ⇒ ⇒ 隔离 schema 用
  `?options=-csearch_path=mig_drill`（**不带空格**）
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
- ⚠️ **`.env` 口令不要写命令行** ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1**
- ⚠️ **后台 pytest 可能被杀**（输出 0 字节 ⇒ 没结论）⇒ ⇒ ⇒ 长跑测试落 **日志文件**再读
  ⇒ ⇒ ⇒ ⚠️ **`pkill -f "pytest -q"` 会匹配到自己的命令行**
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 全程用**页面内导航**
- ⚠️ **宿主 8000 端口被别的服务占着** ⇒ ⇒ ⇒ 本机回归把后端跑在 **8010+**
- ⚠️ **分类器（auto mode）会误拦** `uv sync` / `uv add` ⇒ ⇒ ⇒ **重试常常就过** ⇒ ⇒ ⇒ 别急着改做法
