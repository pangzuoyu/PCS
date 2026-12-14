# 裁决实施批 A —— 实施台账（仓内留痕）

> **批次**: 2026-12-14 · 裁决实施批 A
> **计划**: `docs/superpowers/plans/2026-12-14-ruling-implementation-batch1.md`
> **裁决单**: `docs/ce-decisions/2026-12-14-open-item-rulings.md`（人裁 2026-12-14）
> **批末 HEAD**: `5743088d`（含评审修复两提交 + 评审 MINOR 登记）
>
> ⚠️ **为什么有这份文件**：实施台账原本只落在 `.superpowers/sdd/…/progress.md`
> ⇒ ⇒ ⇒ **`.superpowers/` 是 gitignore** ⇒ ⇒ ⇒ SDD 工作区一删，裁决记录就没了
> ⇒ ⇒ ⇒ 本文件是台账的**仓内留痕**（原文逐字复制，未改一字）。

---

# SDD ledger — plan: docs/superpowers/plans/2026-12-14-ruling-implementation-batch1.md

裁决实施批 A（2026-12-14）· inline 执行 · TDD · 批末 QA 闸门。

Pre-flight: Task 2 与 Task 3 都碰 `app/api/v1/report.py` 之外的契约产物（openapi baseline / api.d.ts）
⇒ Task 2（词表扫描面）与 Task 3（match 类型）**都要滚契约** ⇒ ⇒ ⇒ **滚一次即可**（放 Task 3 末尾）
⇒ ⇒ ⇒ 顺序：Task 1（纯后端 · 不碰契约）→ Task 2（碰 meta 响应？**不碰** —— `/meta/error-codes` 返回
`list[ErrorCodeItem]` · 无 enum ⇒ **契约零变化**）→ Task 3（碰 verify 响应类型 ⇒ **滚契约**）。

Task 1: complete (commits c3ca60e4..eba7536e, tests: `pytest tests/test_deliverable_type_vocabulary.py tests/test_deliverables_api.py -q` → 24 passed)
Task 1: Ruling: `#7`（自由字符串 ⇒ 枚举参数 ⇒ 非法值 422）**不在本批** —— 词表刚统一、存量行值域未清 ⇒ ⇒ ⇒ 先统一，不收紧 —— 代价：词表与「实际允许值」之间仍有一道缺口（若有代码写了表外值，守卫抓不到）
Task 1: Ruling: Task 3 的迁移号由计划里的 `p10_021_report_files_file_sha256` 改为 **`p10_022`** —— `p10_021` 已被本任务的注释迁移占用 ⇒ ⇒ ⇒ 同号会撞断 alembic 链 —— 代价：计划文本与实际 revision 号不一致（已在本行登记）
Task 1: 迁移 `p10_021` 已在**两库**各跑一次（**独立进程**）⇒ ⇒ ⇒ 直查库确认：`pcs` / `pcs_test` 的 `alembic_version` = `p10_021`，`deliverables.deliverable_type` 列注释 = 新文案（**逐字**等于 ORM 注释）⇒ ⇒ ⇒ `alembic check` 在 `pcs_test` 上 exit 0（"No new upgrade operations detected"）
Task 1: Ruling: `alembic check` **不比**列注释（`alembic/env.py` 摘掉了 `alembic.autogenerate.comments` 插件）⇒ ⇒ ⇒ ORM 改注释对漂移闸门**不可见** ⇒ ⇒ ⇒ 必须手写一条**只改注释**的迁移把 DB 侧拉齐（先例 `p10_011`）—— 代价：多一条迁移（纯元数据 · 无数据风险）
Task 2: complete (commits eba7536e..9ac43b07, tests: `pytest tests/services/test_meta_error_code_vocabulary.py tests/e2e_flows/test_e2e_permission_matrix.py -q` → 见 Task 2/3 合并跑批「66 passed, 4 skipped」)
Task 2: Ruling: `require_roles` 失败码取 **域码 `ROLE_FORBIDDEN`**（而不是 `HTTP_403`）—— 裁决 #10 说「域码 + 补进 meta 词表」⇒ ⇒ ⇒ 域码才进得了词表（`HTTP_403` 是**推导**出来的）—— 代价：客户端若按字面量 `HTTP_403` 判 403 会漏（前端 `isPermissionError` 按 HTTP 状态判 ⇒ 不受影响）
Task 2: Ruling: meta 词表扫描器**扩面**到三处来源（`raise PcsError(code=…)` / `raise HTTPException(status_code=…)` ⇒ 推 `HTTP_<N>` / `JSONResponse(content=ErrorResponse(code=…))`）—— 裁决说「补进 meta 词表」，而**全局 handler 产出的码**（`VALIDATION_ERROR` / `INTERNAL_ERROR` / `RBAC_RATE_LIMITED`）**不在** `raise` 语句里 ⇒ ⇒ ⇒ 不扩面就永远进不了词表 —— 代价：扫描器要多认两种形态（已用测试钉住）
Task 2: Ruling: `GET /{id}/hash` **仍返 `content_hash`** —— 2026-10-08 裁决「校验结论不含任何哈希」只管**校验端点**；`/hash` 是审计端点 ⇒ ⇒ ⇒ 语义不变 —— 代价：`/hash` 的 `record_hash_digest` 仍是 canonical 摘要（不是渲染字节摘要）
Task 3: complete (commits 9ac43b07..1d685dea, tests: `pytest tests/api/v1/test_report.py tests/services/report/test_report_service.py -q` → 见合并跑批「66 passed, 4 skipped」)
Task 3: Ruling: `match` 改**三态**（`true` / `false` / `null`）而不是「存量行回填摘要」—— 迁移 §「为什么可空」已定 ⇒ ⇒ ⇒ 存量行说「**无法校验**」⇒ 语义上**不是**「不一致」 —— 代价：客户端要处理 `null`（前端类型已随契约滚成 `boolean | null`）
Task 4: Ruling: **按人裁改 404**（计划里的「不改码，闭条」作废）—— 人裁 §5 是**规格**，计划是我的论证 ⇒ 规格优先 ⇒ ⇒ ⇒ 且计划自己的论证有事实错误（它说「枚举向量没守住」，而代码里跨项目与真不存在**本就逐字同形**）—— 代价：契约要滚（OpenAPI + 基线 + `api.d.ts` + 前端快照）+ 前端要跟着改（axios 对 404 **抛异常** ⇒ 批次结果体会被丢掉 ⇒ 失败清单会丢）
Task 4: Ruling: 「改成 404」的**触发条件** = 批次里有**「不存在」族**条目（`SIM_STREAM_NOT_FOUND`）⇒ ⇒ ⇒ 跨项目与真不存在**同一个码** ⇒ ⇒ ⇒ 整体 404 也**天然同形**（无法区分「跨项目」与「不存在」）—— 代价：部分成功的批次也回 404 ⇒ 客户端**从状态码**看不出「部分成功」（人裁 §5「错则代价」已认这笔账）⇒ 我们的前端改为**从响应体**读清单
Task 4: Ruling: **同族端点 `POST /equipment-list/bulk-sync` 一并归一** —— 人裁 §5 写的是「批量端点**族**」，且 2026-12-12 清理计划把「要不要一并统一（属扩大面）」明确**交给人裁** ⇒ 本裁决即那个答案 —— 代价：它的失败项码从 `PROJECT_ACCESS_DENIED` 改成 `SOURCE_RECORD_NOT_FOUND`（**顺带堵住「无权同步项目 {project_id}」泄漏 project_id 的洞**）⇒ 前端无人消费该端点 ⇒ 影响面仅后端 + 契约
Task 4: complete (commits 1d685dea..775c841b, tests: `pytest tests/api/v1/test_stream_batch_submit.py tests/api/v1/test_stream_project_guard.py tests/api/v1/test_equip_list_access.py tests/api/v1/test_guard_matrix_s2.py tests/api/v1/test_user_projects_me_roles.py -q` → 295 passed, 112 skipped + 前端 `npx vitest run` → 147 files / 1298 passed + `npm run typecheck` / `npm run lint` clean + `gate_08_openapi_contract.sh --check-baseline` exit 0)
Final review: 全体分支评审（subagent reviewer）⇒ **1 Critical / 5 Important / 7 Minor / 8 declined / 10 verified-OK**（报告原文 `/tmp/rev_final.md`）
Final: fixed C-1（bulk-sync 失败清单按「被拒项在前」拼装 ⇒ 跨项目条目恒居首位 ⇒ 存在性枚举向量）— test_bulk_sync_failed_order_follows_the_request_order RED→GREEN, suite 7688/7688
Final: fixed I-1（单对象 sync：源记录不存在 ⇒ LookupError 冒泡成 500 ⇒ 404 唯一对应「存在但在别人项目」⇒ 可枚举）— test_sync_of_a_missing_source_record_is_404 RED→GREEN, suite 7688/7688
Final: fixed I-2（权威文档仍写旧口径 207/200）— 补 SPEC 修订登记 + 改 CLAUDE.md / PCS-UI-SPEC §7.7.1 / 知识库条目 / test docstring ⇒ 文档闸 exit 0
Final: fixed I-3（本批新造域码 SOURCE_RECORD_NOT_FOUND 不在 /meta/error-codes 词表）— test_source_record_not_found_is_in_the_vocabulary RED→GREEN, suite 7688/7688
Final: fixed I-4（词表扫描器认不出 `status.HTTP_429_TOO_MANY_REQUESTS` 属性形态 ⇒ 漏码）— test_http_429_is_in_the_vocabulary RED→GREEN, suite 7688/7688
Final: fixed I-5（存量 report_files.file_sha256 永远补不上 ⇒ verify 永久 match=null，缺口未登记）— 登记为 **TODO-297** ⇒ 台账闸 exit 0
Final: minor (deferred): M-1 同一批里 404 有两种写法（`stream_batch.py` 字面量 vs `equip_list.py` 的 `status.HTTP_404_NOT_FOUND`）⇒ 纯风格，无行为差
Final: minor (deferred): M-2 前端形状守卫抛裸 `Error` ⇒ 页面渲染成 `HTTP_500：批量提交校对失败`（机器码误导，实际可能是 404 信封）
Final: minor (deferred): M-3 词表扫描器的 `raise HTTPException` 分支不处理 f-string ⇒ `HTTP_422` 的 message 为空串（与 `PcsError` 分支质量不一致）
Final: minor (deferred): M-4 `HTTP_403` 的词表 message 取「同码最长」⇒ 显示的是 `workspaces.py` 的无关文案（纯展示）
Final: minor (deferred): M-5 `TODOS.md` 把扫描器描述成「枚举成员 · 抛码字面量 · 兜底白名单」⇒ 与实现不符 —— **本批随 I-3/I-4 一并更正**（那行描述的正是我刚改的扫描器 ⇒ 不改就是我自己的改动造成文档漂移）
Final: minor (deferred): M-6 mock 的 404 分支无契约校验覆盖（OpenAPI 的 404 无 content schema ⇒ 形状无机器校验）；另 mock 的 `total` 与真后端（去重后条数）有既有差异
Final: minor (deferred): M-7 OpenAPI 里两个批量端点的 404 只登记 description、无 model/content ⇒ 契约生成的客户端类型拿不到 404 体
Final: Ruling: 两条迁移是否真在 pcs / pcs_test 两库各跑过、alembic check 是否各 exit 0 —— 已在批内**独立进程**各跑一次并直查库确认 revision（`pcs` / `pcs_test` = `p10_022`）；评审不判是因为只读评审跑 alembic 需库口令且 `CLAUDE.md` 明令「同进程改 DATABASE_URL 不生效」⇒ 静态一致性由评审第 8 条兜底 —— 代价：若台账记录有误 ⇒ 漂移要到发布前清单（两库各跑一次）才再暴露一次
Final: Ruling: 四条车道（默认 / PG / E2E / 视觉）与闸门脚本是否真绿 —— 批末**实跑**（逐条列名 + 计数见 QA 报告）；评审不判因只读评审未跑测试 ⇒ 这是可复现的实跑证据 —— 代价：无
Final: Ruling: I-1 的 500 是代码阅读结论 —— 已由 `test_sync_of_a_missing_source_record_is_404` **实测**（RED 时 LookupError/500，GREEN 时 404 且文案与批量失败项逐字相同）⇒ 结论成立 —— 代价：无
Final: Ruling: DeliverableType 12 值是否与 spec 值域一致 —— 人裁 §1 已定「**以代码为准**」⇒ spec 原件不改；分歧由 `docs/PCS-NOTE-SPEC-deliverable-type-vocab-2026-12-14.md` 登记 ⇒ 成立 —— 代价：spec 仍写 CALC_BOOK ⇒ 外部读 spec 的人会看到旧值域（已登记）
Final: Ruling: 异步 worker / dup 指针行是否每条新行都拿到 file_sha256 —— **收口**：全仓只有两处 `ReportFile(` 构造（`report_service.py:422` PENDING 占位行 · `:718` SUCCEEDED 行）且无 bulk insert ⇒ ⇒ ⇒ 占位行在渲染完成时由 `_upsert_report_file` 的 existing 分支补上 `file_sha256`（`:714`）⇒ ⇒ ⇒ **每条「已完成」行都有** ⇒ ⇒ ⇒ 只剩「迁移前存量行」为 NULL（⇒ TODO-297）—— 代价：无（存量行的缺口已显式登记）
Final: Ruling: 404 响应体在真实部署链路上是否原样到达客户端 —— 仓内无网关/代理配置 ⇒ 属部署环境事实，仓内不可判 ⇒ 不改代码，登记为发布注意事项 —— 代价：若网关改写 404 体 ⇒ 前端形状守卫会判成「不是批次结果」而抛错（**保守失败**，不会误当成功）
Final: Ruling: 仓外消费者（其它系统/脚本按 2xx 读这两个批量端点）—— 仓内已清干净（无内部调用方、无脚本）⇒ 仓外不可判 ⇒ 登记为发布注意事项 —— 代价：仓外消费者若按 2xx 判成功 ⇒ 部分成功的批次会被当失败（人裁 §5「错则代价」已认这笔账）
Final: Ruling: 前端是否需要为 match=null 做展示 —— 仓内**无** verify 消费者 ⇒ 本批不做（零消费者 ⇒ 无展示需求）；契约已是 `boolean | null` —— 代价：仓外若有线上落地页展示 match ⇒ 需处理 null（已列入未解决问题）
