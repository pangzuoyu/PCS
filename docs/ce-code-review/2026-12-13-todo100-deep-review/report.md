# 深审报告 —— PE-1 交付物问题面（TODO-100 / TODO-282 兜底执行）

## 范围与方法

**审查对象（4 个文件，全部逐行读过）**

| 文件 | 行数 | 读法 |
|---|---|---|
| `pcs-backend/tests/api/v1/test_deliverable_issue.py` | 494 | 全文 |
| `pcs-backend/app/api/v1/deliverables.py` | 550 | 全文 |
| `pcs-backend/app/api/v1/record_edits.py` | 101 | 全文 |
| `pcs-backend/app/schemas/record_edits.py` | 47 | 全文 |

**作上下文阅读（不扩散）**：`app/services/deliverable_service.py`、
`app/services/deliverable/{issue,numbering,proxy,query,sign}.py`、
`app/api/v1/_guard.py`、`app/api/v1/_errors.py`、`app/api/v1/_exception_handlers.py`、
`app/api/v1/records_actions.py`、`app/api/v1/config.py`、`app/schemas/deliverable*.py`、
`app/models/{deliverable,system}.py`、`app/services/{edit_guard,todo_service,state_machine,signature_matrix_service}.py`。

> ⚠️ **方法学说明**：审查期间**有另一个会话正在重构服务层** ——
> `app/services/deliverable_service.py` 由 1864 行的单体被拆成
> `app/services/deliverable/` 包（`issue/numbering/proxy/query/sign` 五个 mixin），
> **未提交**（`git status` 显示 `M pcs-backend/app/services/deliverable_service.py`
> + `?? pcs-backend/app/services/deliverable/`）。
> ⇒ 本报告里 service 层的引用**以新包为准**；逻辑逐字未变（纯重构）。
> ⇒ 为避免与该会话抢文件，本报告的**变异自证只落在 `app/api/v1/deliverables.py`
> 与测试文件**上（两者在审查期间 `git status` 干净），未触碰正在被改写的服务层文件。

**规则依据**：`CLAUDE.md`（仓根 + `pcs-backend/CLAUDE.md` 内容）、`.claude/rules/openwolf.md`、
`.wolf/cerebrum.md`（只读了顶部索引表命中的条目）。

**验证纪律**（每条 finding 都在代码里核实过，无「看起来可能」）：

1. 默认车道定向 pytest：`cd pcs-backend && uv run pytest tests/api/v1/test_deliverable_issue.py -q`
   ⇒ **基线 17 passed**（8.1s）。**未跑** `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（独占库），
   未跑全量 pytest。
2. **4 次变异自证**（全部已还原，见文末「变异台账」）。
3. live OpenAPI（`app.openapi()`，不读导出的 `docs/openapi.json`——那份已滞后：
   两个被审路径在导出产物里**根本不存在**）对比错误声明与词表。
4. `app.services.meta_service.get_error_codes()`（AST 派生 253 条）核对错误码词表。

---

## 发现

| # | 严重级别 | 位置 | 一句话 | 失败场景（具体输入/状态 → 错误结果） | 修法建议 |
|---|---|---|---|---|---|
| 1 | **HIGH** | `app/api/v1/deliverables.py:391`（`require_roles(actor, *_ISSUE_ROLES)`）；`_ISSUE_ROLES` 定义在 `:87` | **代录客户批准的端点角色闸与 ADR-0007 冲突** ⇒ 含 CUSTOMER 步骤的签署矩阵**只有「非签发人的 DESIGNER」或「SYSTEM_ADMIN」能闭合** | 项目负责人 / 文控 / 审定（ADR-0007 点名的代录人，对应 PROCESS_CONTROLLER / REVIEWER / APPROVER）调 `POST /deliverables/{id}/customer-approval/proxy` ⇒ 在 `require_roles` 就 **403 `HTTP_403`**；而 DESIGNER 若正是该版本的签发人（`version.created_by`）⇒ service 层再拒 **403 `PROXY_RECORDER_IS_DESIGNER`** ⇒ ⇒ **CUSTOMER 这一步在正常账号下无路可走**。全仓**没有** `CUSTOMER` 全局角色（`app/api/v1/mock_auth.py` 只有 DESIGNER/CHECKER/APPROVER/SYSTEM_ADMIN）⇒ `sign_step` 也无法代签该步 ⇒ **代理端点是唯一闭环**，而它的闸是死的 | ① 角色闸从「作者侧」改为 ADR-0007 的**代录角色**（项目负责人/文控/审定）或按项目配置；② ADR-0007 明确要求的「代录权限在 `customer_approval_config` 中配置」**至今未实现**（该串全仓只出现在 `app/models/config_domain.py:211` 的「尚未拆出」注释里）⇒ 要么落地该配置，要么在 ADR 上记一条「v1 暂用固定角色集」的裁决。⚠️ 此条含**意图歧义**（端点 docstring 明确写着「签发/代录需要的角色 —— 只有作者侧能签发」）⇒ 建议按「先裁决、后修码」处理 |
| 2 | **HIGH** | `tests/api/v1/test_deliverable_issue.py:14-19`（头注）+ `app/api/v1/deliverables.py:291-296` | **本文件对「写端点缺项目守卫」完全失明**（空洞绿灯）—— 头注自认，但**没有任何替代断言** | 把 `issue_deliverable` 里的 `await _authorize(db, actor, deliverable_id)` **整行删掉**（⇒ 任何项目的 DESIGNER 都能给**别人项目的交付物**签发版本、改它的 `sign_status`/`doc_no`/`current_rev`）⇒ **本文件 17 个用例全绿**（变异 M1 实测）。仓级缓解：`tests/api/v1/test_guard_matrix_strict.py::test_matrix_covers_every_request_pid_endpoint` 会红（M1 下该文件 **1 failed / 191 passed**）——但那是**结构台账**红，不是**行为断言**红 | 把本文件迁到 `strict_client`（头注里 TODO-141 已经在规划这一步）并补一条「**无权用户签发 ⇒ 404 且 code 与 msg 逐字同形**」的行为断言；棘轮台账（`AUDITED_PROJECT_SCOPED_ENDPOINTS`）同步加 `/api/v1/deliverables/{deliverable_id}/issue` |
| 3 | **HIGH** | `app/schemas/deliverable_write.py::DeliverableIssueResponse`（`sign_status: str` / `version_purpose: str`）；`app/api/v1/deliverables.py:312` | **签发响应是同族三个响应模型里唯一丢掉词表的那个** ⇒ 契约里是裸 `{"type":"string"}`，词表漂移**抓不到它**；而它的取值**也无人断言** | live spec 实测：`DeliverableIssueResponse.sign_status` = `{"type":"string"}`，而 `DeliverableSnapshotResponse.sign_status` / `DeliverableResponse.sign_status` 都是 `$ref: DeliverableSignStatus`（带 `enum` 词表）⇒ 前端/生成客户端在**签发**这个响应上拿不到词表 ⇒ 只能手写一份 union（正是 PE-1 当初要消灭的东西）。叠加：把 `issue_deliverable` 的 `sign_status=` 写死成 `"APPROVED"`（真实值是 `PENDING`）⇒ **本文件 17 用例仍全绿**（变异 M3 实测）⇒ 前端会把「签署中」显示成「已批准」而无人发现 | ① `DeliverableIssueResponse.sign_status` 改成 `DeliverableSignStatus`（同族一致）⇒ 契约自带词表；② `version_purpose` 改成 `deliverable_write.VersionPurpose`（请求侧已是 13 值 `Literal`，响应侧却裸 str）；③ 补一条断言 `resp.json()["sign_status"] == "PENDING"` |
| 4 | **MEDIUM** | `tests/api/v1/test_deliverable_issue.py:472-494`（`test_snapshot_sign_status_is_bare_value`） | snapshot 的 `sign_status` **只验形状、不验词表** ⇒ 值写错也没人发现 | 把 snapshot 端点的 `sign_status=` 写死成 `"APPROVED"`（真实值 `PENDING`）⇒ 断言 `"." not in value` 与 `value == value.upper()` **照样成立** ⇒ **本文件 17 用例全绿**（变异 M2 实测）⇒ 签署页显示「已批准」而实际在签署中 | 断言改成 `assert snap.json()["sign_status"] == "PENDING"`（或 `in DeliverableSignStatus` 的值集合）—— 现在的 `value.upper()` 对任何大写词都成立 |
| 5 | **MEDIUM** | `tests/api/v1/test_deliverable_issue.py:380` | `assert doc_no.startswith(str(project_id)) or "-" in doc_no` —— **右操作数恒真** ⇒ 整条断言是空转 | 把 `startswith` 的参数换成 `"__IMPOSSIBLE__"` ⇒ 因为模板 `segments_json` 里必有字面量 `"-"` ⇒ 右操作数恒真 ⇒ **17 用例仍全绿**（变异 M4 实测）⇒ **`project_no` 段渲染成空串（`numbering.py` 里 `tokens["project_no"]` 变 `""`）这个真缺陷永远抓不到** | 断言改成 `assert doc_no.startswith(f"{project.project_no}-")`（或先断言 `project_no` 落在模板首段）；`or "-" in doc_no` 这条兜底删掉 |
| 6 | **MEDIUM** | `app/api/v1/record_edits.py:45-49`（路由声明） | **`record_edits` 端点没声明 `responses=WORKFLOW_ERRORS`** ⇒ 契约里它的错误响应形状是错的 | live spec 实测：`GET /records/{module}/{record_id}/edits` 只声明 **200/422**（422 = FastAPI 默认 `HTTPValidationError`），而同族 `GET /deliverables/{deliverable_id}` 声明 **200/400/401/403/404/409/422** 且 4xx 指向统一信封 `ErrorResponse{code,message,detail,trace_id}` ⇒ 而该端点**实际**会返回 401（未登录）/403（角色）/404（`RECORD_NOT_FOUND`）⇒ 契约消费者按 `HTTPValidationError` 解析 ⇒ 解析不到 `code` | 加 `responses=WORKFLOW_ERRORS`（`app/api/v1/_errors.py`），与 `deliverables.py` 逐字同口径（TODO-096 整族原则） |
| 7 | **MEDIUM** | `app/api/v1/deliverables.py:131-134`（`deliverable_type: str \| None = Query(...)`） | **`deliverable_type` 是自由字符串** ⇒ 非法值静默返回空表（而同一端点的 `sign_status` 已按 TODO-095 改成枚举） | `GET /deliverables?project_id=P&deliverable_type=CALC_BOOK`（拼错，模型注释里正是这个词）⇒ **200 + 空 items** ⇒ 前端渲染成「该项目没有交付物」，用户以为数据丢了（这正是 TODO-095 想消灭的形态） | 按 TODO-095 的同一口径改成枚举参数（词表见 `DeliverableType`）；非法值在契约层 422 |
| 8 | **MEDIUM** | `app/models/deliverable.py:53-57`（注释）vs `app/schemas/deliverable.py:33`（描述）vs 代码 | **`deliverable_type` 词表三处不一致** | 模型注释写 `PIPE_LIST/EQUIP_LIST/**CALC_BOOK**/PUMP_DATASHEET/…`；schema 描述写 `**CALCULATION_BOOK**/**DRAWING**/CHANGE_NOTICE 等`；而代码里实际用的是 `CALCULATION_BOOK` 与 `CHANGE_NOTICE`（`DRAWING` 全仓无写入）⇒ 前端照 schema 描述写 union ⇒ 与后端永远对不上 | 定一份权威词表（枚举/常量），模型注释、schema 描述、代码三处引用它 |
| 9 | **MEDIUM** | `app/services/deliverable/issue.py`（`_assert_matrix_bound`） | **签署矩阵的 `version_purpose` / `doc_type` 从不与交付物比对** ⇒ 「矩阵按版本目的选步骤」是**死词表** | `_assert_matrix_bound` 只查 `(project_id, matrix_id)`；`SignatureMatrix.version_purpose` / `doc_type` 全仓**只被回显**（`app/api/v1/signature_matrices.py:101-102`），从不参与任何判定 ⇒ 项目按 `(project, module=RECORD)` 绑**一条**矩阵 ⇒ 拿「ISSUED_FOR_CONSTRUCTION 的矩阵」去签「ISSUED_FOR_USE 的版本」，步骤照旧（测试文件自己的说法：「矩阵按 version_purpose 选步骤，猜错就是静默签错文件」——**这一步没实现**） | ① 要么在 `_assert_matrix_bound` 增「矩阵的 `version_purpose`/`doc_type` 与本次签发目的/交付物类型相符」的闸（不匹配 ⇒ 409）；② 要么明确记录「矩阵按 (project, module) 绑定 ⇒ 目的不分链」，并把 `version_purpose`/`doc_type` 两列从「选择键」降级为「描述」 |
| 10 | **MEDIUM** | `app/api/v1/_exception_handlers.py:75-99` + `app/api/v1/config.py:111-121` | **本审查面里所有 403 / 422 的信封码都不在 meta 错误码词表里** | `require_roles` 抛 `HTTPException` ⇒ 渲染成 `code="HTTP_403"`；框架校验 ⇒ `code="VALIDATION_ERROR"`；实测 `get_error_codes()`（253 条，AST 派生）**两者都不在** ⇒ 前端按 `/meta/error-codes` 驱动分流（SPEC 的做法）时**无分支可走**；且 422 的 `message` 是固定英文 `request validation failed`（仓内其它错误是中文文案） | 让 `require_roles` 抛 `PcsError(code=...)`（域码），并把 `HTTP_403`/`VALIDATION_ERROR` 补进 meta 词表 |
| 11 | **MEDIUM** | `app/api/v1/record_edits.py:74-83`；`app/services/deliverable/query.py::list_actions` | **两个审计查询都吃不到索引**：`audit_logs` 只有 `action` / `occurred_at` 索引与 `detail_json` 的 GIN，**没有 `(resource_type, resource_id)`**；且 `list_actions` 还用 `func.lower(resource_type)` ⇒ 索引即使有也用不上 | `GET /records/{module}/{record_id}/edits`（按 action+resource_type+resource_id 三列过滤）与 `GET /deliverables/{id}/actions` ⇒ 每次**全表扫** `audit_logs`；审计表是唯一单调增长的表 ⇒ 数据量越大越慢 | 加 `(resource_type, resource_id)` 复合索引（迁移 + ORM 同步，注意 CLAUDE.md 的**漂移盲区**：`alembic check` 只在当前库上成立 ⇒ 两库各跑一次）；`list_actions` 去掉 `lower()` 或改成大小写不敏感的存值 |
| 12 | **LOW** | `app/api/v1/deliverables.py:95-118`（`_authorize`）与其 4 个调用点 | `_authorize` 已经把行取出来并返回，调用点却**再取一次**（`get_deliverable` / `issue` / `sign-step` / `proxy`） | `_authorize` 返回值被丢弃 ⇒ 同一行取两遍；`db.get` 命中 identity map ⇒ **不多发 SQL**（只有 `issue` 走 `FOR UPDATE` 那条是真发 SQL）⇒ 纯冗余，但读代码的人会以为「鉴权用的行」与「改的行」不是同一行（`_authorize` 的 docstring 正是这么解释的） | 用 `_authorize` 的返回值，别再 `get_or_404` |
| 13 | **LOW** | `app/api/v1/record_edits.py:42`（`_READ_ROLES`） | **不含 CHECKER** —— 与同批 `deliverables.py:70-77` 因同一理由补 CHECKER 的裁决不一致 | 9 态机里 CHECKER 是「校核人」（`PASS_CHECK`/`REJECT_CHECK`），也是签署矩阵常见第 1 步 ⇒ 校核人要判断「别人改了什么」却打不开编辑历史 ⇒ 403；`deliverables.py` 当初正是为此把 CHECKER 补进读角色（P9B-2 最终评审 HIGH-4，用户 2026-10-27 裁决放行） | 与 `deliverables.py` 对齐补 CHECKER（编辑历史仍受项目守卫约束 ⇒ 不跨项目泄露） |
| 14 | **LOW** | `app/api/v1/deliverables.py:295, 342, 395`（三处 `deliverable_row = await DeliverableService.get_or_404(...)`） | 工作区门禁拿的行是**另取**的一份 ⇒ 与 `_authorize` 里的行重复（同样命中 identity map，不多发 SQL） | 三处写端点在 `_authorize` 之后重复取行，逻辑上依赖「两次取到同一行」；一旦将来 `_authorize` 改成加锁读，这里就会读到旧副本 | 同 #12，一并复用返回值 |

### 变异台账（4 次 · 全部已还原）

| 编号 | 变异内容 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| **M1** | 删掉 `issue_deliverable` 里的 `await _authorize(db, actor, deliverable_id)`（跨项目签发不设防） | 本文件应变红 | **17 passed**（全绿） | 本文件测不出写端点缺守卫（#2） |
| **M2** | snapshot 端点 `sign_status=` 写死 `"APPROVED"`（真实值 `PENDING`） | 词表断言应红 | **17 passed** | snapshot 的词表没被钉住（#4） |
| **M3** | 签发响应 `sign_status=` 写死 `"APPROVED"`（真实值 `PENDING`） | 值断言应红 | **17 passed** | 签发响应的取值与词表都没被钉住（#3） |
| **M4** | 测试里 `doc_no.startswith(str(project_id))` ⇒ `startswith("__IMPOSSIBLE__")` | 该断言应红 | **17 passed** | 该断言空转（#5） |

**还原确认**：每次变异后立即 `cp /tmp/….bak` 回原文件；结束时 `git status --short`
对 `pcs-backend/app/api/v1/deliverables.py` 与 `pcs-backend/tests/api/v1/test_deliverable_issue.py`
**均无输出**（= 与 HEAD 逐字一致）。

> ⚠️ **原计划中的第 5 次变异（把 `numbering.py` 的 `project_no` 段渲染成空串）未执行** ——
> 该文件正被另一会话的重构改写（新建未跟踪文件）⇒ 改它有覆盖他人工作的风险
> ⇒ 改用 **M4**（在测试文件内做等效变异）达成同一证明。

---

## 结论：这三个面覆盖够不够

**不够 —— 但缺口的形状很清楚，不是「整体没测」。**

| 维度 | 覆盖情况 | 结论 |
|---|---|---|
| 正确性 | issue 的 rev/编号/幂等/状态闸都有断言，且**断言到了码**（`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_MATRIX_UNBOUND` / `DELIVERABLE_NOT_FOUND` / `NUMBERING_TEMPLATE_UNKNOWN_TOKEN`）—— 这部分**扎实** | 够 |
| 授权与项目守卫 | 代码侧**是对的**：`_authorize` 用 `DELIVERABLE_NOT_FOUND` + 同句文案 ⇒ 404 与「不存在」**逐字同形**；`record_edits` 走 `load_record` ⇒ `RECORD_NOT_FOUND` 同形。仓级还有 `tests/guard_matrix_common.py` 的 strict 矩阵逐端点断言 | 代码够；**本文件不够**（#2） |
| 事务与提交纪律 | `issue` / `sign_step` / `record_customer_approval_proxy` 在 **service 层 commit**，端点不 commit —— 与 `docs/ARCHITECTURE.md` §1.2「业务层拥有事务边界 / API 层只做协议层」**一致** ⇒ **无违规**。`create_version_row` 只 flush（供变更单同事务组合）⇒ 形状正确 | 够 |
| 并发 | `issue` / `sign_step` 走 `apply_row_lock`（`FOR UPDATE` + `populate_existing`）⇒ 幂等探针 / rev / 状态闸在同一锁窗口内 ⇒ 设计正确。**遗留**：`record_customer_approval_proxy` 仍用 `db.get` 无锁（写的是 `customer_approval_*` 列，与 `sign_step` 写的 `sign_status` 不同列 ⇒ 无 lost-update）⇒ 可接受但**未登记** | 基本够 |
| 契约漂移 | **有真缺口**：签发响应丢词表（#3）、`record_edits` 端点错误声明缺失（#6） | **不够** |
| 测试质量 | **本文件是本次审查里最弱的一环**：4 次变异**全部绿灯** ⇒ 改行为照样绿（#2/#3/#4/#5） | **不够** |
| 错误码词表 | 在审面用到的 29 个业务码**全部**在 `/meta/error-codes`（253 条）里；但框架层的 `HTTP_403` / `VALIDATION_ERROR` **不在**（#10） | 基本够 |

**一句话**：**代码面（授权、事务、并发）基本站得住；契约面有两处真缺口；测试面有系统性的「空洞绿灯」** ——
本文件的断言集中在「成功路径的状态码 + 少数几个码」，而**所有「值」与「词表」都没有钉**，
**所有「越权」在本文件里都不可见**（靠仓级 strict 矩阵兜底）。

---

## 未覆盖 / 未审到的部分（如实登记）

1. **服务层正在被另一会话重构**（`deliverable_service.py` → `app/services/deliverable/` 包，**未提交**）。
   本报告读到的 service 逻辑（issue/sign/proxy/numbering）逐行核过，但**行号会随该重构漂移**；
   报告里给的是**新路径 + 函数名**，未给旧行号。
2. **`record_edits` 端点本身**不在本次的 4 个文件里，但它是审查对象之一 ⇒ 本报告对它的结论
   （#6 契约、#13 角色、#11 索引）都基于**实读该文件 + 实跑 live spec**；其**测试文件**
   `tests/api/v1/test_record_edits_endpoint.py` 我只扫了断言清单（它对 404/422 的码有断言），
   **未做逐条深审**。
3. **未审**：`deliverables.py` 之外的 `deliverable_*` 端点族（`sign-step` / `proxy` 的**测试文件**
   `test_deliverable_sign_step.py`、`test_deliverable_customer_approval_proxy.py`）—— 只为核实
   #1（角色闸）而扫过断言清单，**未做变异自证**。
4. **未审**：前端（`pcs-frontend`）对该族响应的消费方式；本次只核了**契约与词表**，
   没有核「前端是否真的按 meta 驱动分流」—— #10 的「前端无分支可走」是**由契约推出的推论**，
   未在前端代码里验证。
5. **未审**：`audit_logs` 的**保留期/归档**策略（#11 的索引建议没有考虑数据量上限与清理作业）。
6. **未审**：`deliverable_versions` 与 `deliverables` 的**编号唯一性在真 PG 上的并发行为**
   （`SELECT … FOR UPDATE` 的语义）—— 文件头注已声明那条走 [→E2E] 真 PG 车道，
   本次**不跑** PG/E2E 车道（独占同一个库）。
7. **未能验证**：`DeliverableIssueRequest.rev`（手动版本号）的两条错误码
   （`VERSION_CODE_INVALID` / `VERSION_CODE_NOT_IN_SEQUENCE`）在本文件里**零断言** ——
   但实测它们由 `tests/api/v1/test_version_sequence_contract.py` 覆盖 ⇒ 属**分工**，不记为缺陷。
8. **遗留疑点（未裁决）**：#1 的意图（代录角色到底该是作者侧还是 ADR 点名的项目负责人/文控/审定）
   需要**用户裁决**才能定修法；本报告只登记事实与两种解读。
