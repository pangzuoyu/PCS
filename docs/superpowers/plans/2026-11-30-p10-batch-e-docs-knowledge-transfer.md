# P10-E 实施计划：用户文档 + 知识转移（10.5 + 10.6）· 2026-11-30

> **来源**：`docs/superpowers/plans/2026-11-04-p10-master-plan.md` §二「P10-E」·
> SPEC `spec/PCS-SPEC-P10 V1.3.1 …` **§3.2.5**（P10-DOC-001 · 用户文档）·
> **§3.2.6**（P10-KT-001 · 知识转移）
> **人裁**：2026-11-30（「P10-E开始」⇒ ⇒ ⇒ **开工**）
> **性质**：**文档批**（+ 一个 CI 闸门）⇒ ⇒ ⇒ 几乎不改业务代码
> **状态**：🔵 **进行中**（E0 = 本计划 · 已写）

---

## 一、SPEC 要什么（逐条抄 ⇒ ⇒ ⇒ 不加不减）

### §3.2.5 用户文档（P10-DOC-001）

| # | 交付物 | SPEC 的章节要求 | 验收 |
|---|---|---|---|
| 1 | **用户手册** | 系统简介 · 快速入门 · **各模块操作**（PMS/SIM/PIPE/PUMP/PSV/VESSEL/HEAT/CV/UTIL）· 报表生成 · **签署流程（按 SUP-007 两层签署重写：记录层 / 交付物 Rev / 签署矩阵 / 代录）** · 常见问题 | 覆盖**所有**模块 · 签署章节按 SUP-007 |
| 2 | **管理员手册** | 系统部署 · 用户管理（**AD 同步 / 角色分配**）· 配置管理 · 审计日志 · 备份恢复 · 故障排查 | 覆盖 AD 同步 / 配置 / 审计 / 备份 / 故障排查 |
| 3 | **FAQ** | 登录认证 / 计算错误 / 签署流程 / 导入导出 / 权限 / AI 未启用 / 状态页 / 备份恢复 | **≥20 条** |
| 4 | **培训材料** | PPT 课件 · 操作视频脚本 · 练习数据 · 讲师手册 | 清单**全部**交付 |

⇒ ⇒ ⇒ **合并前 gate**：文档未完成不得合并 P10。

### §3.2.6 知识转移（P10-KT-001）

| # | 交付物 | 要求 |
|---|---|---|
| 1 | **架构文档** | 系统组件和交互 |
| 2 | **模块依赖图** | 可视化 |
| 3 | **ADR** | 覆盖关键决策（**仓里已有 40 份** ⇒ 本批做**补齐审计**）|
| 4 | **Runbook** | 日常运维 · 故障处理 · 应急 ⇒ ⇒ ⇒ **且必须含**：**AI_ENABLED 切换** · **CIDR 校验失败** · **pgvector 迁移失败** · **PgBouncer 故障** · **备份恢复** · **回滚** |
| 5 | **代码注释** | **interrogate** 统计 · **核心模块 ≥50%** · **CI gate**（双 gate：全仓 + 核心模块，各 fail-under=50）|

---

## 二、仓里现状（**2026-11-30 实测** ⇒ ⇒ ⇒ 不是照抄 SPEC）

| 交付物 | 现状 | 缺口 |
|---|---|---|
| 用户手册 | ❌ **零**（`docs/` 下无手册目录）| 全写 |
| 管理员手册 | ❌ **零** | 全写 |
| FAQ | ❌ **零** | 全写（≥20 条）|
| 培训材料 | ❌ **零** | 全写（**PPT 形态待裁** ⇒ 见 §五）|
| 架构文档 | ❌ **零**（`README.md` 330 行是**开发向**的 · `CONCEPTS.md` 170 行是**词汇表**）| 全写 |
| 模块依赖图 | ❌ **零**（`docs/PCS-PLAN-*.md` 里是**单模块**图）| 全写 |
| ADR | ✅ **40 份**（`docs/adr/`）⇒ ⇒ ⇒ **索引在 `docs/adr/README.md`** | 只做**补齐审计** |
| Runbook | 🟡 **半份**（`docs/deploy-prerequisites.md` = **部署前置清单** ⇒ ≠ Runbook）| 写 Runbook（可复用它的命令）|
| **interrogate** 注释闸 | ❌ **工具没装**（`pyproject.toml` 里**没有**）⇒ ⇒ ⇒ 但**实测覆盖率已过线**：`app/` **92.9%** · 核心四目录 **92.3%** ⇒ ⇒ ⇒ ⇒ **只做接线，不补注释** | 装 + 配置 + 双 gate + 接 CI |

⚠️ **`app/modules` 不存在**（仓里 `app/` = `api` · `core` · `db` · `models` · `schemas` · `seeds` · `services` · `workers`）
⇒ ⇒ ⇒ SPEC 的「核心模块（`app/core`、`app/modules`、`app/services`、`app/api`）」要改 ⇒ ⇒ ⇒ 见 §四 **D-E1**。

---

## 三、批次划分（**按依赖** ⇒ ⇒ ⇒ 每批可独立验收）

| 批 | 内容 | 产出 | 前置 | 可并行 |
|---|---|---|---|---|
| **E0** | 本计划 + 偏离登记 + 验收口径 | 本文件 | —— | —— |
| **E1** | **架构文档** + **模块依赖图** | `docs/ARCHITECTURE.md`（组件 / 交互 / 部署拓扑）· `docs/architecture/module-dependencies.md`（**可再生成**的依赖图 + 生成脚本）| E0 | ✅ 与 E3 并行 |
| **E2** | **Runbook** | `docs/RUNBOOK.md`（日常运维 / 故障处理 / 应急 · **SPEC 点名的 6 条逐条写**）| E1 | |
| **E3** | **interrogate 双 gate** | `pyproject.toml`（dev 依赖 + `[tool.interrogate]`）· `scripts/check_docstring_coverage.sh`（**两个 gate**）· 接到**现有** CI 工作流 | E0 | ✅ 与 E1 并行 |
| **E4** | **用户手册** | `docs/manual/user-guide.md`（系统简介 / 快速入门 / 各模块操作 / 报表生成 / 签署流程（SUP-007 两层）/ 常见问题）| E1 | ✅ 与 E2/E3 并行 |
| **E5** | **管理员手册** | `docs/manual/admin-guide.md`（部署 / 用户管理 / 配置管理 / 审计 / 备份恢复 / 故障排查）| E2 | |
| **E6** | **FAQ ≥20 条** | `docs/manual/faq.md` | E4 · E5 | |
| **E7** | **培训材料** | `docs/training/`（课件大纲 / 视频脚本 / 练习数据指针 / 讲师手册）| E4 | |
| **E8** | **收口** | `scripts/check_docs_complete.sh`（**合并前 gate**）· ADR 补齐审计 · SPEC 偏离回写 · 账簿（STATUS/TODOS/buglog）| E1~E7 | |

**顺序**：E0 →（E1 + E3 并行）→ E2 →（E4 + E5 并行）→ E6 · E7 → E8

---

## 四、偏离登记（**必须回写 SPEC** —— 总纲 §三 的纪律）

| # | SPEC 原文 | 仓里实际 | 裁决（2026-11-30）| 回写位置 |
|---|---|---|---|---|
| **D-E1** | 核心模块 = `app/core` · `app/modules` · `app/services` · `app/api` | **没有 `app/modules`** ⇒ ⇒ ⇒ 实际分层是 `api` · `core` · `db` · `models` · `schemas` · `seeds` · `services` · `workers` | 核心集合改为 **`app/core` · `app/services` · `app/api`**（+ `app/models` 附核）⇒ ⇒ ⇒ 实测 **92.3%** ≥ 50 ✔ | SPEC §3.2.6 |
| **D-E2** | interrogate **CI gate** | 本仓**不新建流水线**（既有裁决：CI 只做「让现有闸门覆盖新代码」）⇒ ⇒ ⇒ 现有工作流只有 `check-api-drift.yml` | interrogate 接到**现有** `check-api-drift.yml`（**新 step**）⇒ ⇒ ⇒ 不新建 workflow | SPEC §3.2.6 |
| **D-E3** | 培训材料含 **PPT 课件** | 仓里**无 PPT 产出管线**（无 pptx 工具链 ⇒ ⇒ ⇒ 生成二进制 PPT 是**新增依赖**）| 产出**课件大纲（Markdown）**⇒ ⇒ ⇒ **PPT 二进制另议**（§五 待裁）| SPEC §3.2.5 |
| **D-E4** | 用户手册「各模块操作」= PMS/SIM/PIPE/PUMP/PSV/VESSEL/HEAT/CV/UTIL（**9 个**）| 前端实际 **15+ 页**（还有 `bedd` · `deliverables` · `results` · `psychro` · `sep_equip` · `pipe_class` · `equip` · `flash` …）| 手册以 SPEC 的 **9 个为主章节**，**其余页**归入「其他模块（速查表）」⇒ ⇒ ⇒ ⇒ 验收口径 = **每个前端路由都有落点**（由 E8 的 gate 查）| SPEC §3.2.5 |
| **D-E5** | 培训材料含**练习数据** | 仓里**已有**可复用的种子（`scripts/seed_e2e_data.py` · `scripts/seed_e2e_flows.py` · `scripts/seed_project_templates.py`）⇒ ⇒ ⇒ **不另造数据** | 培训材料**指向现成种子**（含「怎么起栈 + 怎么清干净」）⇒ ⇒ ⇒ 零新数据 | SPEC §3.2.5 |

---

## 五、人裁待定（**开工前/过程中需要人拍板**）

| # | 问题 | 现状 | 建议 | 归属 |
|---|---|---|---|---|
| **Q-E1** | **PPT 课件**要不要真的 `.pptx` 二进制？| 无工具链 ⇒ ⇒ ⇒ 产出 Markdown 大纲 | **先出 Markdown 大纲**（可导入 PPT）⇒ ⇒ ⇒ 二进制另开一批 | E7 前 |
| **Q-E2** | 手册的**读者**是谁？（工艺工程师？信息化的工程师？）| SPEC 表格写「工艺工程师（最终用户）· 系统管理员 · 运维工程师」⇒ ⇒ ⇒ 三类读者 | 手册**按读者分三份**（用户 / 管理员 / Runbook）⇒ ⇒ ⇒ 本批就按这个分 | E4 前 |
| **Q-E3** | **「通知选人」口径**（总纲 §四之二 P10-E 的附带项 · TODO-134）| mock 登录**不落库** ⇒ ⇒ ⇒ `roles=[]` ⇒ ⇒ ⇒ 通知选人**选不到他**⇒ ⇒ ⇒ P9B-4 已把「真实登录**覆盖**写 `users.roles`」⇒ ⇒ ⇒ 口径 = **真实登录身份** | 管理员手册里**写清**（通知选人 = 该用户**真实登录**后的身份 ⇒ ⇒ ⇒ mock 账号**不是**生产口径）⇒ ⇒ ⇒ ⇒ **本批只写文档**，不改代码 | E5 |
| **Q-E4** | 「停用用户**立即生效**」这条（总纲 §〇-3 明确要求 **P10-E 的手册清单项**）| P9B-4 T0-B 已落地（actor 层判 `users.status`）⇒ ⇒ ⇒ 停用后**在手 token 下一次请求即 401**（此前「30 分钟窗口」已**不成立**）| 进**管理员手册 + FAQ**（两条）⇒ ⇒ ⇒ ⇒ 别让运维按旧口径理解 | E5 · E6 |

---

## 六、Global Constraints

- **分支 `main`** · **不要建 worktree** · **不要 `git checkout <commit> --detach`** · **不得擅自 push**。
- ⚠️ **CI 不新建流水线**（既有裁决）⇒ ⇒ ⇒ interrogate gate 是**现有**工作流里的**新 step**。
- ⚠️ **文档里的命令必须能跑** ⇒ ⇒ ⇒ 手册/Runbook 里的每条命令**要么实测过、要么标注「未验」** ⇒ ⇒ ⇒ 不许写没验过的命令。
- ⚠️ **口径唯一真相源** ⇒ ⇒ ⇒ 手册引用的**词表 / 状态 / 角色**一律指向 `docs/PCS-UI-SPEC.md` · `CONCEPTS.md` · `app/models/enums.py` ⇒ ⇒ ⇒ **不手抄第二份**（与「注册表别手写第二份」同族纪律）。
- ⚠️ **每批落地后跑 gstack-qa**（浏览器回归 + 报告落 `.gstack/qa-reports/`）。
- ⚠️ **手册里的敏感值** ⇒ ⇒ ⇒ 只写**占位**（口令/密钥写「由运维注入」⇒ ⇒ ⇒ 不落真值）。

---

## 七、尚未解决的问题（随批更新）

| # | 问题 | 状态（2026-11-30 批末）|
|---|---|---|
| 1 | **Q-E1** PPT 二进制要不要真做 | ✅ **按建议执行**（先 Markdown 大纲）⇒ ⇒ ⇒ **偏离 D-E3 / SPEC D42 已登记** ⇒ ⇒ ⇒ ⇒ `.pptx` **另开一批** |
| 2 | **Q-E2** 手册读者分层 | ✅ **按建议执行**（三份分册：用户手册 / 管理员手册 / Runbook）⇒ ⇒ ⇒ FAQ 作为第四份 |
| 3 | **D-E3** SPEC 回写位置 | ✅ **已回写** ⇒ ⇒ ⇒ `spec/PCS-SPEC-P10 V1.3.1 ….md` 第六部分新增 **D41~D45** |
| 4 | 手册的**篇幅** | ✅ 定为「**主章节 + 速查表**」⇒ ⇒ ⇒ 用户手册 9 个 SPEC 模块为主 + 「其它常用模块」一节 |
| 5 | **Q-E3** 通知选人口径 | ✅ **本批只写文档**（管理员手册 §2 角色分配 + FAQ）⇒ ⇒ ⇒ **不改代码** |
| 6 | **Q-E4** 停用用户立即生效 | ✅ **进了管理员手册 §2.2 + FAQ 两条** ⇒ ⇒ ⇒ 含**已知边界**（遗留行） |
| 7 | **D-E4**「每个前端路由都有落点」由 E8 gate 查 | ⚠️ **未实现** ⇒ ⇒ ⇒ gate 只查文件/行数/FAQ 条数/ADR 索引/依赖图 ⇒ ⇒ ⇒ ⇒ **路由落点靠人工核对** ⇒ ⇒ ⇒ ⇒ ⇒ **登记 TODO-215** |

---

## 八、落地记录（2026-11-30）

### 8.1 交付物清单（全部实测）

| 批 | 交付物 | 状态 |
|---|---|---|
| **E1** | `docs/ARCHITECTURE.md`（312 行）· `docs/architecture/module-dependencies.md`（391 行 · **可再生成**）· `pcs-backend/scripts/gen_module_dependencies.py`（AST 扫 import · `--check` 漂移闸）| ✅ |
| **E2** | `docs/RUNBOOK.md`（460 行 · **SPEC 点名的 6 条逐条写**：AI_ENABLED 切换 · CIDR 校验失败 · pgvector 迁移失败 · PgBouncer 故障 · 备份恢复 · 回滚）| ✅ |
| **E3** | `pyproject.toml`（`interrogate>=1.7` + `[tool.interrogate]`）· `pcs-backend/scripts/check_docstring_coverage.py`（**双 gate**）· `pcs-backend/tests/scripts/test_check_docstring_coverage.py`（6 passed）· CI 新 step | ✅ **实测 96.4% / 96.4% 双 gate 过** |
| **E4** | `docs/manual/user-guide.md`（308 行 · 9 个 SPEC 模块 + 速查表）| ✅ |
| **E5** | `docs/manual/admin-guide.md`（254 行 · 含 AD 同步 / 角色 / 审计 / 备份 / 排障）| ✅ |
| **E6** | `docs/manual/faq.md`（299 行 · **33 条** ≥ 20）| ✅ |
| **E7** | `docs/training/`（课件大纲 272 · 视频脚本 154 · 练习数据 134 · 讲师手册 152）| ✅ |
| **E8** | `scripts/check_docs_complete.sh`（**合并前 gate** · 实测 exit 0）· `docs/adr/README.md` 补齐审计 · SPEC 偏离回写 D41~D45 · TODO-214 | ✅ |

### 8.2 关键实测数字

| 指标 | 值 | 怎么验的 |
|---|---|---|
| interrogate 全仓覆盖率 | **96.4%** | `uv run python scripts/check_docstring_coverage.py` |
| interrogate 核心模块覆盖率 | **96.4%** | 同上（双 gate）|
| FAQ 条数 | **33** | `grep -c '^### Q\.'` |
| ADR 文件数 | **39**（索引**补齐前漏 12 份** ⇒ 已补）| `docs/adr/README.md` 审计 |
| 文档闸门 | **exit 0** | `bash scripts/check_docs_complete.sh` |
| 后端 `alembic current` | `p10_007 (head)` | 本机开发库 |
| 后端全量测试 | **6241 passed · 166 skipped · 7 deselected · 1 xfailed**（11:56）| `uv run pytest` |
| 前端单测 | **130 files / 1151 tests passed**（58 s）| `npm run test` |
| 浏览器回归 | **48 条路由全通** · 500 个请求**全 200** · 控制台只有 1 条既有 Router 警告 | gstack browse |

### 8.3 本批**没有**做的事（**别假装做过**）

- ⚠️ **`.pptx` 二进制没做**（D-E3 / SPEC D42）⇒ ⇒ ⇒ 交付的是**课件大纲**。
- ⚠️ **独立的练习数据文件没做**（D-E5 / SPEC D43）⇒ ⇒ ⇒ 交付的是**指针**（指向仓里已有的种子）。
- ⚠️ **CI 没新建流水线**（D-E2）⇒ ⇒ ⇒ 两个 gate 都是**现有** `check-api-drift.yml` 里的**新 step**。
- ⚠️ **「每个前端路由都有落点」没有自动化**（见 §七 第 7 条 ⇒ TODO-215）。
- ⚠️ **P10-C 观测栈没补 ADR**（TODO-214）⇒ ⇒ ⇒ 决策现在只在代码 docstring + 计划文件里。

### 8.4 账簿（**E8 的最后一项**）

| 账簿 | 落点 |
|---|---|
| **STATUS** | `.wolf/STATUS.md`（`/handoff` 重生成）|
| **QA 报告** | `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-30-p10e-docs.md`（本地 · `.gstack/` 已 gitignore）|
| **TODOS** | `TODOS.md` ⇒ 新增 **TODO-214**（P10-C 观测栈无 ADR）· **TODO-215**（前端路由落点无自动闸）|
| **cerebrum** | `.wolf/cerebrum.md` ⇒ 新增一条 Do-Not-Repeat：**`uv lock` 走官方源会超时 ⇒ 用镜像解析 + 手工改回官方 URL** |
| **buglog** | 本批**无产品缺陷**（只改了新增的脚本/文档）⇒ ⇒ ⇒ 不记 |
