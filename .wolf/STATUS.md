# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-16（第 **124** 轮 ·
> **裁决实施批 H（ADR 措辞 + 列注释迁移 + 脚本 + mock 角色）落地完毕** —— `TODO-302` + `TODO-303`
> + `TODO-310` + `TODO-283②` + `TODO-284①` + `TODO-324` + `TODO-325`
> ⇒ 五车道全绿 + 12 条仓内闸门全 0 ⇒ **CRITICAL 0 / HIGH 0**
> ⇒ 台账 **还开 35 / 已闭 265** ⇒ ⚠️ **工作树待提交**（批 H 共 4 笔代码 + 台账/留痕）
> ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A / B / C / D / E / F / G / H 八批都已落地并过批末闸门** ⇒ ⇒ ⇒ **下一批待定**
⇒ ⇒ ⇒ 下一批的候选项（**都还没写计划** ⇒ 需先写计划 + 经批准）：

1. ⭕ **产品裁决待定**：**治理页可见范围**（现在只对 SYSTEM_ADMIN 开放 ⇒ 「运营」看不到）
   · **「附件可选」真接线**（`proxy` 凭证字段可省 —— 批 G 按裁决**只拒不做**）
   · `projects.customer_approval_attachment_required` **列仍无读取方**（批 G 保证它恒为 True；
   将来若确认「附件恒必填」⇒ 删列需另开迁移 + SPEC 修订说明）
   · `data_lineage.source` **加约束（`Enum` / `CHECK`）** ⇒ ⇒ ⇒ **词表要人裁**
   （批 H 只对齐了**注释** ⇒ ⇒ ⇒ 刻意**没加约束** ⇒ ⇒ ⇒ 加了就把词表焊死）
2. ⭕ **大件（单独排时间窗）**：`TODO-220` react-router v7（连带浏览器回归）· `TODO-287` 换 **trixie**
   （两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（登记 SPEC 修订）· `TODO-040` 图形层
3. ⭕ **镜像** `TODO-292` / `TODO-293` · **存量回填** `TODO-297`（**不得重写文件**）· **交人残留** `TODO-224`
4. ⭕ **半闭的两条**：`TODO-283` ①（spec / ADR-0012 / 两份数据字典的**纯文档改名**
   ⇒ 并进下一次 SPEC 修订批）· `TODO-284` ②（加约束 ⇒ **待人裁词表**）

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 124 轮 · **裁决实施批 H**（ADR 措辞 + 列注释迁移 + 脚本 + mock 角色）· 2026-12-16 · **工作树待提交**）

| 段 | 落地 |
|---|---|
| **Task 0**（`TODO-302` / `TODO-303` / `TODO-310`）| **ADR-0025 追加「修订记录」小节**（ADR-0002：ADR 记历史 ⇒ **不重写正文**）⇒ ① 只记**失败**与**失败后的复位** ② `remarks` ⇒ `detail_json.reason` ③ SPEC 引用改指 **P8 `:157` / P7 `:189` / P8 `:165`** + 补「窗口期上限 **300 秒**」⇒ **零代码变更** |
| **Task 1**（`TODO-283②` / `TODO-284①`）| 两处 ORM 列注释对齐真实值 + 迁移 **`p10_025`**（`COMMENT ON COLUMN` · dollar-quoted · 幂等）⇒ **两库 `alembic check` 各 0**（独立进程）⇒ **直查库**验注释真值 ⇒ ⚠️ **`alembic check` 不比列注释** |
| **Task 2**（`TODO-324`）| `scripts/pytest_default.sh` 的 skip 明细落盘**挪到任何 `rc` 判定之前**（失败路径也落盘）+ 守门测试 `test_skip_detail_is_persisted_on_failure` |
| **Task 3**（`TODO-325` · **人裁「mock 认角色 · 治本」**）| 新增 `src/mocks/auth.ts`：`mock-login` token = **`mock-jwt-token:<用户名>`** ⇒ mock 认 actor ⇒ 治理 5 端点 + `/admin/users` 4 端点照后端 `require_roles("SYSTEM_ADMIN")` 判 **401 `MISSING_BEARER`** / **403 `ROLE_FORBIDDEN`** ⇒ `/auth/me` 不再硬编码 alice ⇒ **零契约变更** |
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7837**（skip **386 = 预算** = 上批）· PG **63** · E2E **56** · `pcs_test` **103** · 视觉 **4** ⇒ 闸门 **12 条全 0**（SAST 高危 0 · 裸载荷 71 = 基线 ⇒ **零契约变更** · 迁移幂等 **0/164**）⇒ **两库 `alembic check` 各 0**（`p10_025 (head)` · 独立进程 · 直查库验注释）⇒ 前端 typecheck/lint 0 + vitest **158 文件 / 1359** + 浏览器回归绿（8 路由全渲染 · **DESIGNER 打治理端点 ⇒ 403** · dan ⇒ 200 · 控制台无 error · 无 404/5xx）|
| **台账/留痕** | `TODOS.md` **还开 35 / 已闭 265**（闭 5 · 部分闭 2）⇒ 批 H 收口段已写入 ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch8.md` |
| **前情** | 批 G（`TODO-326`/`323`/`322`/`321`/`315`）· 批 F（`TODO-314`/`317`/`319`/`320`）· 批 E（`TODO-206`/`219`/`141`）· 批 D · 批 C · 批 A/B 见 git log |

⚠️ **台账口径订正**：批 F 的标题原先列了 `TODO-312` ⇒ ⇒ ⇒ 但批 F 落地的是**配置资产**治理面
⇒ ⇒ ⇒ **`TODO-312`（设备一览表的发布动作在前端无入口）本批未做** ⇒ ⇒ ⇒ **仍开着**
⇒ ⇒ ⇒ 批 H 已改掉那个标题（正文里也早有订正段）。
⚠️ **本批的一条实施取舍**（已写进计划文档）：`TODO-284` ① 的列注释 =
**保留 `USER` / `AI`**（装饰器路径默认值 · 当前无写入方）+ **删掉三个零写入值**
（`UPLINK` / `IMPORT` / `REPLAY`）⇒ ⇒ ⇒ **不加 `CHECK` 约束** ⇒ ⇒ ⇒
理由 = 词表**待人裁** ⇒ ⇒ ⇒ 加约束就把词表**焊死** ⇒ ⇒ ⇒ 违背「待人裁」。

---

## Context

- 分支 `main` · **工作树待提交** · **未 push**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **车道用「独立日志 + 以 `EXIT=` 行为完成标记」** ⇒ 百分比行不是证据 ⇒ 别让两个进程写同一日志。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效**）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库**。
- ⚠️ **改列注释 ⇒ `alembic check` 查不出来**（comments 插件关着）⇒ ⇒ ⇒ 必须**直查库**
  （`col_description` · `pg_class` ⋈ `pg_attribute`）⇒ ⇒ ⇒ ⚠️ **参数后面不能跟 `::`**
  （psycopg 会当转型语法 ⇒ 语法错 · `bug-2399`）。
- ⚠️ **给失败路径的提示指路 ⇒ ⇒ ⇒ 证据的落盘点必须在 `rc` 判定之前**（否则提示指向空文件 · `TODO-324`）。
- ⚠️ **mock 要认角色 ⇒ ⇒ ⇒ token 编码 actor**（`mock-jwt-token:<用户名>`）⇒ ⇒ ⇒
  **未知 / 旧格式 token ⇒ 落最低权限**（老常量 ⇒ `alice`/DESIGNER）⇒ ⇒ ⇒ **绝不提权**。
- ⚠️ **ADR 的措辞订正 ⇒ ⇒ ⇒ 进「修订记录」**（ADR-0002）⇒ ⇒ ⇒ **不重写正文** ⇒ ⇒ ⇒
  改 `spec/` 原件是**另一条路**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）· 改契约 ⇒ 滚 `openapi-baseline.json` · **新增/改模块 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（否则默认车道红 · `bug-2349`）。
- ⚠️ **新增/删除模块后必须跑 `cd pcs-backend && uv run python scripts/gen_module_dependencies.py`** —— 这是批 G 第 1 轮假红的唯一根因。
- ⚠️ `tests/api/v1/**` 新文件 ⇒ **`strict_client`**（`client` 把项目守卫 mock 成永远 True）⇒ 它**不补授权** ⇒ 须显式 `grant_actor_project("<token 的 sub>", project_id)` ⇒ 否则 404；⚠️ **迁移不能只改夹具名** ⇒ 逐例补授权。
- ⚠️ **夹具守卫的扫描根 = `parents[2]`**（=`tests/`）⇒ 再写成 `parents[1]` ⇒ 只扫 `tests/api/` ⇒ **守卫恒绿** ⇒ ⇒ ⇒ 「范围性声明」必须配**形状自检**。
- ⚠️ **跨语言契约快照**（批 G 立）⇒ 跨语言值**不许手抄**：后端导出 JSON ⇒ 前端导入 ⇒
  后端 pytest 逐条比对（两层 skipif：**包不在 ⇒ 跳过；包在但文件不在 ⇒ 失败**）⇒ 漂移**结构上不可能**。
- ⚠️ **mock 与后端的对应面**（批 F 实测抄错四处）：**401 域码**（`MISSING_BEARER` 不是 `HTTP_401`）·
  **`approve` 走 `record_approval`**（**不查** TRANSITIONS · CATEGORY_2 **双段签**）·
  **错误信封四件套**（`code`/`message`/`detail`/`trace_id`）· **obsolete 三个来源态**（DRAFT / APPROVED / PUBLISHED）·
  **角色**（治理 / ADMIN 端点 = `SYSTEM_ADMIN` · 批 H 起 mock 也认）。
- ⚠️ **Redis 起着时 lane 才覆盖全** ⇒ 车道结论**必须写 skip 数**并与上批对比（⇒ `TODO-319` · 预算 386）。
- ⚠️ **镜像扫描的口径**：`pcs-backend:local` 构建于 2026-12-12 ⇒ **早于批 F/G/H** ⇒ 应用层扫描**没覆盖**近三批代码 ⇒ 归 `TODO-287`（定期重建节奏未定）。
- ⚠️ **浏览器回归要登 `dan`**（SYSTEM_ADMIN）⇒ 治理页才有菜单项 ⇒ 捷径：`sessionStorage['pcs.mockSession']='dan'`
  ⇒ ⇒ ⇒ ⚠️ **仪表盘路由是 `/`**（**不是** `/dashboard` ⇒ 后者是 404）。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件** · 规则类知识**并进已有条目** · **归档 ≠ 作废** · **别用行号引用**。
