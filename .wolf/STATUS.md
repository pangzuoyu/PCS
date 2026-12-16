# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-16（第 **122** 轮 ·
> **裁决实施批 F（前端治理批）落地完毕** —— `TODO-314` + `TODO-317` + `TODO-312`
> + `TODO-319` + `TODO-320` ⇒ 五车道全绿 + 评审 HIGH 全修 ⇒ **CRITICAL 0 / HIGH 0**
> ⇒ 台账 **还开 45 / 已闭 255** ⇒ ⚠️ **工作树已提交**（批 F 共 8 笔 · 末笔 `9c823b7a`）
> ⇒ **只在 `main`（本地）· 未 push**。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ 裁决实施批 **A / B / C / D / E / F 六批都已落地并过批末闸门** ⇒ ⇒ ⇒ **批 G 待定**
⇒ ⇒ ⇒ 下一批的候选项（**都还没写计划** ⇒ 需先写计划 + 经批准）：

1. ⭕ **前端小批** —— **`TODO-326`**（mock 与后端状态机 / 错误码**没有跨语言对表测试**
   ⇒ 本批评审**实测已抄错四处** ⇒ 建议「后端导出 JSON 快照 ⇒ 前端测试消费」）
   · **`TODO-323`**（mock 的 `category` 与 `asset_subtype` **一起**对齐真实语义）
   · **`TODO-322`**（`AssetListPage` 的「编辑」是死 prop）· **`TODO-321`**（治理页没暴露
   `DRAFT→作废` / `APPROVED→作废`）
2. ⭕ **大件（单独排时间窗）**：`TODO-220` react-router v7（连带浏览器回归）· `TODO-287` 换 **trixie**
   （两 Dockerfile + 重解 digest + 全量回归）· `TODO-026` 12 类 `data_sheet_json`（登记 SPEC 修订）· `TODO-040` 图形层
3. ⭕ **镜像** `TODO-292` / `TODO-293` · **存量回填** `TODO-297`（**不得重写文件**）· **交人残留** `TODO-224`（RPO 无界）
4. ⭕ **产品裁决待定**：`TODO-315`（`customer_approval_attachment_required` 删列 vs 接线）
   · **治理页可见范围**（现在只对 SYSTEM_ADMIN 开放 ⇒ 「运营」看不到）

⇒ **批次流程**：计划 → 评审 → 实现 → **批末闸门**（车道**逐条列名 + skip 数** + 仓内闸门 + 两库 `alembic check` + 前端回归）
⇒ 报告落 `.gstack/qa-reports/`（**gitignored**）⇒ **关键结论同步进 `TODOS.md`**（报告不随仓库分发）。

---

## ✅ Done（第 122 轮 · **裁决实施批 F**（前端治理批）· 2026-12-16 · **工作树已提交**）

| 段 | 落地 |
|---|---|
| **Task 0**（`TODO-314`）| 后端新增 `GET /admin/project-templates`（**全 5 态** · SYSTEM_ADMIN）⇒ 前端**治理页** `/config/project-templates`（列表 + 每态一个动作 + 状态徽标 + **错误码分流**）|
| **Task 1**（`TODO-317`）| `AssetResponse` 加 **`asset_subtype`**（可空）⇒ 契约产物四处同步滚（`docs/openapi.json` · `openapi-baseline.json` · `pcs-frontend/openapi.snapshot.json` · `src/types/api.d.ts`）|
| **Task 2**（`TODO-312`）| 配置资产接上**提交 / 审批 / 发布 / 下架**（`src/api/configAssets.ts` + `AssetListPage` 四按钮 · 单一真相源 = `config_assets.status`）|
| **Task 3**（`TODO-319`）| 默认车道的**唯一入口** `scripts/pytest_default.sh` + **skip fail-closed 闸**（skip 数 ≤ 预算 386 ⇒ 「绿灯」不再是「跳过换来的」）|
| **Task 4**（`TODO-320`）| 夹具棘轮**扩到 `tests/` 全树** + 迁完 **24** 个文件 ⇒ 用 `client` 的文件数 **27 → 3** |
| **评审修复轮** | **CRITICAL 0 / HIGH 1** + MEDIUM 4 + LOW 3 ⇒ **本批全修**：**H1** 夹具守卫**扫描根错一级**（`parents[1]`= `tests/api/` ⇒ 守卫恒绿 ⇒ 改 `parents[2]` + 加**形状自检**）· **M1** mock 401 域码（`HTTP_401` ⇒ 应为 `MISSING_BEARER` ⇒ 否则会话过期在 dev 跳不回登录页）· **M2** mock `approve` 漏了 CATEGORY_2 **双段签** · **M3** 模板 mock 信封**缺字段** · **M4** 模板 mock `obsolete` **比后端更严** · **L1** 治理页校验失败**冒未处理 rejection** · **L2** 403 文案**写死 SYSTEM_ADMIN** |
| **批末闸门** | 车道 **5 条全 EXIT=0**：默认 **7826**（skip **386 = 预算** = 上批）· PG **63** · E2E **56** · `pcs_test` **103** · 视觉 **4** ⇒ 闸门 **12 条全 0**（SAST 高危 0 · 裸载荷 71 = 基线 · 迁移幂等 0/162）⇒ **两库 `alembic check` 各 0**（`p10_023 (head)` · 独立进程 · 直查库）⇒ 前端 typecheck/lint 0 + vitest **155 文件 / 1343** + 浏览器回归绿（配置资产全链 4×200 · 治理页 201 · 控制台无 error · 无 404/5xx）|
| **台账/留痕** | `TODOS.md` **还开 45 / 已闭 255** ⇒ 新登记 **`TODO-321..326`** ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch6.md` ⇒ 缺陷 **bug-2393..2398** |
| **前情** | 批 E（`TODO-206`/`219`/`141`）· 批 D · 批 C · 批 A/B 见 git log |

⚠️ **默认车道跑了 3 轮**：① **1 failed**（`bug-2394` · **CPU 争抢造成的假红** ⇒ 单独重跑 0.24s 通过）
② **被我主动中止**（评审 HIGH 说「守卫扫描根错一级」⇒ 改了源 ⇒ **证据作废** ⇒ 不浪费 21 分钟）
⇒ ⇒ ⇒ ③ = **7826** ⇒ ⇒ ⇒ **只有第 3 轮是权威值**。
⚠️ **本批带出两条流程级教训** ⇒ `TODO-326`（mock 与后端**没有跨语言对表测试**）
+ `bug-2395`（**守卫的「执法范围」可以差一级而数值看不出来** ⇒ 范围性声明**必须**配**形状自检**）。

---

## Context

- 分支 `main` · **工作树干净**（批 F 已提交 8 笔）· **未 push**。
- ⚠️ **PG 与 E2E 互斥**（同一 `pcs_pgtest`）⇒ **严格串行**（PG 先）⇒ 入口**只有** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 在默认车道被**静默 skip** ⇒ 默认绿**证明不了**它们跑过）。
- ⚠️ **车道用「独立日志 + 以 `EXIT=` 行为完成标记」** ⇒ 百分比行不是证据 ⇒ 别让两个进程写同一日志。
- ⚠️ **别与车道并发别的 CPU 任务**（假红=墙钟型）· **跑测途中改源 ⇒ 证据作废** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效**）⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · 永不用 `Config.set_main_option('sqlalchemy.url', …)` · ⚠️ `:5432` 与 `:5433` 的 `pcs_test` **是两个库**。
- ⚠️ 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）· 改契约 ⇒ 滚 `openapi-baseline.json` · 改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`（否则 `check_docs_complete.sh` 红）。
- ⚠️ `tests/api/v1/**` 新文件 ⇒ **`strict_client`**（`client` 把项目守卫 mock 成永远 True）⇒ 它**不补授权** ⇒ 须显式 `grant_actor_project("<token 的 sub>", project_id)` ⇒ 否则 404；⚠️ **迁移不能只改夹具名** ⇒ 逐例补授权（批 E 漏 **6** 个文件 ⇒ bug-2389/2391/2392）。
- ⚠️ **夹具守卫的扫描根 = `parents[2]`**（=`tests/`）⇒ 再写成 `parents[1]` ⇒ 只扫 `tests/api/` ⇒ **守卫恒绿** ⇒ ⇒ ⇒ 「范围性声明」必须配**形状自检**（`test_自检_扫描根是整个tests树`）。
- ⚠️ **mock 与后端的对应面**（本批实测抄错四处）：**401 域码**（`MISSING_BEARER` 不是 `HTTP_401`）·
  **`approve` 走 `record_approval`**（**不查** TRANSITIONS · CATEGORY_2 **双段签**）·
  **错误信封四件套**（`code`/`message`/`detail`/`trace_id`）· **obsolete 三个来源态**（DRAFT / APPROVED / PUBLISHED）。
- ⚠️ **Redis 起着时 lane 才覆盖全** ⇒ 车道结论**必须写 skip 数**并与上批对比（⇒ `TODO-319` · 预算 386）。
- ⚠️ **别用 `git checkout <commit> --detach`**（曾卡死会话）· **不 push** · **不改 `spec/` 原件** · 规则类知识**并进已有条目** · **归档 ≠ 作废** · **别用行号引用**。
