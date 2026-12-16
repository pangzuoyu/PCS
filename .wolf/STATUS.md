# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-16（第 **125** 轮 ·
> **裁决实施批 I（TODO 清理批）落地完毕** —— `TODO-284②` + `TODO-291` + `TODO-297` **全闭**
> ⇒ 部分闭 `TODO-307` / `300` / `316` / `305` / `283①` / `318` ⇒ 不做 `TODO-286` / `312`
> ⇒ **五车道全绿 + 16 条仓内闸门全 0** ⇒ **CRITICAL 0 / HIGH 0**
> ⇒ 台账 **还开 32 / 已闭 268** ⇒ ⇒ ⇒ **已提交**（`cf32b95a` + `cb9b254b`）
> ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A~I 九批都已落地并过批末闸门** ⇒ ⇒ ⇒ **下一批待定**
⇒ ⇒ ⇒ 下一批的候选项（**都还没写计划** ⇒ 需先写计划 + 经批准）：

1. ⭕ **产品裁决待定**：**治理页可见范围**（现在只对 SYSTEM_ADMIN 开放 ⇒ 「运营」看不到）
   · **「附件可选」真接线**（`proxy` 凭证字段可省 —— 批 G 按裁决**只拒不做**）
   · `projects.customer_approval_attachment_required` **列仍无读取方**
   · **`TODO-305` 通知通道选型**（站内信 / 邮件 / 看板）⇒ ADR `0055` 已出**候选**（proposed · 待裁）
   ⇒ ⇒ ⇒ **通道选型是产品裁决 ⇒ 本仓不代裁** ⇒ ⇒ ⇒ ADR-0025 的「+ 告警」**至今只有 `logger.warning`**
   · **`TODO-316` 的 1276 行 `config_assets` 候选**（判定报告：**零可删** ⇒ 需人判断「是否本该存在」）
   · **`TODO-312`** 设备一览表发布动作的前端入口（409 `detail` 渲染口径未定）
2. ⭕ **大件（单独排时间窗）**：`TODO-220` react-router v7（连带浏览器回归）· `TODO-287` 换 **trixie**
   （两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（登记 SPEC 修订）· `TODO-040` 图形层
3. ⭕ **镜像** `TODO-292` / `TODO-293` · **存量回填** `TODO-297` 的 `--apply`（**不得重写文件**）· **交人残留** `TODO-224`
4. ⭕ **半闭的两条**：`TODO-283` ①（`spec/` 原件 / ADR-0012 / 两份数据字典的**纯文档改名**
   ⇒ 并进下一次 SPEC 修订批）· `TODO-300` #7（归 `TODO-096`）· `TODO-307` M8 / I6

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 125 轮 · **裁决实施批 I**（TODO 清理批）· 2026-12-16 · **已提交**）

| 段 | 落地 |
|---|---|
| **T1**（`TODO-284②` · 裁决 R1/R9）| `data_lineage.source` 加 **CHECK**（`CALC`/`CIA`/`USER`/`AI`）⇒ ORM `CheckConstraint(name="data_lineage_source_chk")` + 迁移 **`p10_026`** ⇒ **两库 `alembic check` 各 0**（独立进程）+ **直查库**验约束真值 ⇒ 词表**已焊死** |
| **T2**（`TODO-283①`）| **不改 `spec/` 原件** ⇒ 出 NOTE `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md` + ADR-0012 **追加「修订记录」** ⇒ ① 仍开着 |
| **T3/T4**（前端 admin 面）| mock 通道**多角色 ACL**（401 `MISSING_BEARER` / 403 `ROLE_FORBIDDEN`）+ `RequireRole.tsx` **路由守卫**（UX 层 · 安全边界在后端）⇒ 实测 **alice 访问 admin 路由的请求数 = 0**（守卫**在发请求前**拦住）|
| **T5**（`TODO-291` 全闭）| `record_edits` 补 `responses=WORKFLOW_ERRORS` + `_READ_ROLES` 加 **CHECKER**；`deliverable_type` 改**枚举**（非法值 **422**）⇒ ⚠️ 枚举校验在**幂等探针之前** ⇒ 合法重复请求仍返回 `DELIVERABLE_ALREADY_ISSUED` |
| **T6** | 交付物矩阵闸补断言 · `list_actions` 去掉 `func.lower()`（**精确匹配**）· `meta_service` 词表选取改**确定性**（与扫描顺序无关）· NOOP 不复位 streak · `REVERSAL_PENDING` 归 NOOP · `get_setting_entry` 区分「不存在」与「显式 null」|
| **T7**（`TODO-297` 全闭）| `scripts/backfill_report_file_sha256.py`（**默认 dry-run** · `--apply` · **绝不重写文件** · 缺失⇒NULL · 路径逃逸⇒缺失 · 幂等）+ 7 条守卫用例 |
| **T8**（`TODO-316` 部分闭）| `scripts/report_config_asset_garbage.py`（**只报告不删** · 8 张子表引用计数）⇒ 实测 **1276 候选 · 0 可删** ⇒ 删除**待人裁** |
| **索引**（`TODO-307` #8）| 迁移 **`p10_027`**：`audit_logs (resource_type, resource_id)` 复合索引（`if_not_exists=True`）|
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7888**（skip **387 = 预算** · 上批 386 ⇒ **+1 = 新增 PG 专属用例** · 非退化 · PG 车道 63⇒64 反证）· PG **64** · E2E **56** · `pcs_test` **103** · 视觉 **4** ⇒ 闸门 **16 条全 0** ⇒ **两库 `alembic check` 各 0**（`p10_027 (head)` · 独立进程 · 直查库验 CHECK + 索引）⇒ 前端 typecheck/lint 0 + vitest **161 文件 / 1379** + 浏览器回归绿（9 常规路由 + 4 admin 路由 · alice ⇒ 403 页 · 无 404/5xx）|
| **台账/留痕** | `TODOS.md` **还开 32 / 已闭 268**（闭 3 · 部分闭 6 · 不做 2）⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch9.md`（**gitignored**）⇒ 提交 `cf32b95a`（实现）+ `cb9b254b`（buglog 3 条 · 带 `fix_commit`）|
| **前情** | 批 H（`TODO-302`/`303`/`310`/`283②`/`284①`/`324`/`325`）· 批 G（`TODO-326`/`323`/`322`/`321`/`315`）· 批 F（`TODO-314`/`317`/`319`/`320`）· 批 E（`TODO-206`/`219`/`141`）· 批 D · 批 C · 批 A/B 见 git log |

---

## Context

- 分支 `main` · **工作树干净** · **未 push**（本地提交 `cf32b95a` / `cb9b254b`）。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **默认车道的 skip 预算是「≤ 基线 · 只许减」** ⇒ ⇒ ⇒ **skip 变多要先分清「退化」与「新增专属标记的用例」** ⇒ ⇒ ⇒ 靠 **PG 车道的 fail-closed 计数**反证 ⇒ ⇒ ⇒ 抬基线须在 `scripts/default_lane_skip_baseline.txt` 内**写明来源**（本批 +1 = `test_p10_026_data_lineage_source_check.py` · 预算 387）。
- ⚠️ **ORM `CheckConstraint` 在内存 SQLite 单测里**也**生效** ⇒ ⇒ ⇒ 「DB 不可能」的用例要改写成**断言异常**（别构造 DB 不可能场景）。
- ⚠️ **后台等待器 `pgrep -f <模式>` 会自匹配自己的命令行** ⇒ ⇒ ⇒ 永远等不到 ⇒ ⇒ ⇒ 模式要选**不含自身命令行**的串，或直接读车道日志尾部。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效**）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库**。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **契约真变了 ⇒ G-08 会 exit 1** ⇒ ⇒ ⇒ 滚 `pcs-backend/docs/openapi-baseline.json` ⇒ ⇒ ⇒ **连带重生成** `pcs-frontend/openapi.snapshot.json` 与 `src/types/api.d.ts` ⇒ ⇒ ⇒ **前端三闸必须重跑**。
- ⚠️ **改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`**（否则默认车道红）· **新增/改模块 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（`bug-2349`）。
- ⚠️ **mock 与后端的对应面**：**401 域码**（`MISSING_BEARER` 不是 `HTTP_401`）· **错误信封四件套**（`code`/`message`/`detail`/`trace_id`）· **角色**（治理 / ADMIN 端点 = `SYSTEM_ADMIN`）· token 编码 actor（`mock-jwt-token:<用户名>`）⇒ **未知 / 旧格式 token ⇒ 落最低权限** ⇒ **绝不提权**。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 治理页才有菜单项 ⇒ 捷径：`sessionStorage['pcs.mockSession']='dan'` ⇒ ⇒ ⇒ 仪表盘路由是 `/`（**不是** `/dashboard`）。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）· 规则类知识**并进已有条目** · **归档 ≠ 作废** · **别用行号引用**。
