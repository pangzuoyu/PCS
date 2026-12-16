# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-16（第 **123** 轮 ·
> **裁决实施批 G（未解决问题 1~5 收口批）落地完毕** —— `TODO-326` + `TODO-323` + `TODO-322`
> + `TODO-321` + `TODO-315` ⇒ 五车道全绿 + 12 条仓内闸门全 0 ⇒ **CRITICAL 0 / HIGH 0**
> ⇒ 台账 **还开 40 / 已闭 260** ⇒ ⚠️ **工作树已提交**（批 G 共 3 笔代码 + 1 笔台账）
> ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A / B / C / D / E / F / G 七批都已落地并过批末闸门** ⇒ ⇒ ⇒ **下一批待定**
⇒ ⇒ ⇒ 下一批的候选项（**都还没写计划** ⇒ 需先写计划 + 经批准）：

1. ⭕ **产品裁决待定**：**治理页可见范围**（现在只对 SYSTEM_ADMIN 开放 ⇒ 「运营」看不到）
   · **「附件可选」真接线**（`proxy` 凭证字段可省 —— 批 G 按裁决**只拒不做**）
   · `projects.customer_approval_attachment_required` **列仍无读取方**（批 G 保证它恒为 True；
   将来若确认「附件恒必填」⇒ 删列需另开迁移 + SPEC 修订说明）
2. ⭕ **大件（单独排时间窗）**：`TODO-220` react-router v7（连带浏览器回归）· `TODO-287` 换 **trixie**
   （两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（登记 SPEC 修订）· `TODO-040` 图形层
3. ⭕ **镜像** `TODO-292` / `TODO-293` · **存量回填** `TODO-297`（**不得重写文件**）· **交人残留** `TODO-224`
4. ⭕ **已登记待修**：`TODO-324`（默认车道**失败路径**不落 skip 明细）· `TODO-325`（治理页**无前端角色守卫**）

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 123 轮 · **裁决实施批 G**（未解决问题 1~5 收口批）· 2026-12-16 · **工作树已提交**）

| 段 | 落地 |
|---|---|
| **Task 0**（`TODO-326`）| **跨语言契约快照**：后端 `app/services/config_contract.py` 导出 JSON（转移表 / 目标态 / 双段签 / 错误码 / **AST 派生的 `category_subtypes`**）⇒ 前端 `src/constants/configStateMachine.{json,ts}` **导入**它（不再手抄）⇒ 后端 `tests/architecture/test_frontend_config_contract.py` + 前端 `tests/constants/configStateMachine.test.ts` **双向对表** ⇒ 漂移即红 |
| **Task 1**（`TODO-321`）| 治理页 + 资产页暴露 `DRAFT→作废` / `APPROVED→作废`（零契约变更）· `obsolete` 文案按状态分：`DRAFT/APPROVED` ⇒ 「作废」，`PUBLISHED` ⇒ 「下架」|
| **Task 2**（`TODO-323`）| mock 种子 `category` / `asset_subtype` 按**真实语义**对齐（判据 = **后端 AST 派生**，不是手抄）· 补一条 `CATEGORY_5` + `PIPE_CODE_TEMPLATE` ⇒ 5 态在 mock 通道里验得到 |
| **Task 3**（`TODO-322`）| `AssetListPage` 的「编辑」按钮 + `onEdit` prop **删掉**（后端**没有**编辑端点 ⇒ 死 prop）|
| **Task 4**（`TODO-315`）| `attachment_required=false` ⇒ **422 `TEMPLATE_CONFIG_INVALID`**（产品裁决：**显式拒绝 False**）· **零契约变更** · 迁移 `p10_024`（**纯数据修复**：模板配置 / 模板镜像 / 项目列 三处 ⇒ `false` → `true`，**`NULL` 不动**）|
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7836**（skip **386 = 预算** = 上批）· PG **63** · E2E **56** · `pcs_test` **103** · 视觉 **4** ⇒ 闸门 **12 条全 0**（SAST 高危 0 · 裸载荷 71 = 基线 ⇒ **零契约变更** · 迁移幂等 **0/163**）⇒ **两库 `alembic check` 各 0**（`p10_024 (head)` · 独立进程 · 直查库）⇒ 前端 typecheck/lint 0 + vitest **157 文件 / 1355** + 浏览器回归绿（7 路由 200 · 按钮矩阵逐格对齐 · 两条 `obsolete` POST 200 · 控制台无 error · 无 404/5xx）|
| **台账/留痕** | `TODOS.md` **还开 40 / 已闭 260** ⇒ 批 G 收口段已写入 ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch7.md`|
| **前情** | 批 F（`TODO-314`/`317`/`312`/`319`/`320`）· 批 E（`TODO-206`/`219`/`141`）· 批 D · 批 C · 批 A/B 见 git log |

⚠️ **默认车道跑了 2 轮**：第 1 轮 **1 failed**（`test_gate_exits_zero` ⇒ 文档闸 exit 1
⇒ 根因 = 新增模块让 `docs/architecture/module-dependencies.md` **过期** ⇒ 重生成后闸门 exit 0 · 同 `bug-2349`）
⇒ ⇒ ⇒ 第 2 轮 = **7836** ⇒ ⇒ ⇒ **第 2 轮才是权威值**。
⚠️ **本批的两条实施偏离**（已写进计划文档）：
① `TODO-315` 的拒绝点**从 pydantic `field_validator` 改成 service 层手抛域码**
⇒ ⇒ ⇒ 理由：pydantic 的 `ValidationError` 会被框架翻成 `VALIDATION_ERROR` ⇒ ⇒ ⇒ **域码丢失**
⇒ ⇒ ⇒ 前端分不出「配置非法」与「字段缺失」；
② `TODO-323` 的判据**从手抄期望表改成后端 AST 派生** ⇒ ⇒ ⇒ 理由：手抄表就是 `TODO-326`
说的那类「两边都绿」的漂移源 ⇒ ⇒ ⇒ 本批顺手把它消灭。

---

## Context

- 分支 `main` · **工作树已提交** · **未 push**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **车道用「独立日志 + 以 `EXIT=` 行为完成标记」** ⇒ 百分比行不是证据 ⇒ 别让两个进程写同一日志。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效**）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库**。
- ⚠️ 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）· 改契约 ⇒ 滚 `openapi-baseline.json` · **新增/改模块 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（否则默认车道红 · `bug-2349`）。
- ⚠️ **新增/删除模块后必须跑 `cd pcs-backend && uv run python scripts/gen_module_dependencies.py`** —— 这是批 G 第 1 轮假红的唯一根因。
- ⚠️ `tests/api/v1/**` 新文件 ⇒ **`strict_client`**（`client` 把项目守卫 mock 成永远 True）⇒ 它**不补授权** ⇒ 须显式 `grant_actor_project("<token 的 sub>", project_id)` ⇒ 否则 404；⚠️ **迁移不能只改夹具名** ⇒ 逐例补授权。
- ⚠️ **夹具守卫的扫描根 = `parents[2]`**（=`tests/`）⇒ 再写成 `parents[1]` ⇒ 只扫 `tests/api/` ⇒ **守卫恒绿** ⇒ ⇒ ⇒ 「范围性声明」必须配**形状自检**。
- ⚠️ **跨语言契约快照**（本批新立的模式）⇒ 跨语言值**不许手抄**：后端导出 JSON ⇒ 前端导入 ⇒
  后端 pytest 逐条比对（两层 skipif：**包不在 ⇒ 跳过；包在但文件不在 ⇒ 失败**）⇒ 漂移**结构上不可能**。
- ⚠️ **mock 与后端的对应面**（批 F 实测抄错四处）：**401 域码**（`MISSING_BEARER` 不是 `HTTP_401`）·
  **`approve` 走 `record_approval`**（**不查** TRANSITIONS · CATEGORY_2 **双段签**）·
  **错误信封四件套**（`code`/`message`/`detail`/`trace_id`）· **obsolete 三个来源态**（DRAFT / APPROVED / PUBLISHED）。
- ⚠️ **Redis 起着时 lane 才覆盖全** ⇒ 车道结论**必须写 skip 数**并与上批对比（⇒ `TODO-319` · 预算 386）。
- ⚠️ **镜像扫描的口径**：`pcs-backend:local` 构建于 2026-12-12 ⇒ **早于批 F/G** ⇒ 应用层扫描**没覆盖**近两批代码 ⇒ 归 `TODO-287`（定期重建节奏未定）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 治理页才有菜单项 ⇒ 捷径：`sessionStorage['pcs.mockSession']='dan'`。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件** · 规则类知识**并进已有条目** · **归档 ≠ 作废** · **别用行号引用**。
