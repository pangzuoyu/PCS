# TODOS 归档 —— **已关闭**的条目（正文逐字保留）

> **这是 `TODOS.md` 的归档**（2026-11-23 瘦身时搬出来的）⇒ ⇒ **正文里只留还开着的条目**。
> ⚠️ **编号是追溯索引** ⇒ ⇒ 任何地方说「见 TODO-xxx」都能在这里找到原文。
> ⇒ ⇒ 新条目请写进 `TODOS.md`；**关闭**时把它搬回这里（并在 `TODOS.md` 文末的「已关闭」表里加一行）。
>
> ⚠️ **索引只有一份**：`TODOS.md` 文末的「已关闭」表 = **唯一真相源**⇒ ⇒ ⇒ 本文件**不再**有第二张索引表（2026-12-01 删 · TODO-217）⇒ ⇒ ⇒ 闸门 `scripts/check_todo_ledger.py` 断这件事。
>
> ⚠️ **搬动造成的指向变化**：条目正文里若写「详见**本文件末尾**的 X」⇒ ⇒ 那句话原本指的是 `TODOS.md` ⇒ ⇒ 现在 X 可能留在 `TODOS.md` 里（例如「F4-PRE 裁决表」）⇒ ⇒ **以 `TODOS.md` 为准**。

---

### ✅ TODO-004 + TODO-019: CORS middleware 已挂载（2026-10-06）

- **原症状**: `grep -rn add_middleware app/` 全仓 0 命中 —— `cors_allow_origins` 配置项在，
  中间件从未挂载。**前后端一分域部署 preflight 直接 403**，dev 靠 Vite proxy 掩盖。
  旧的 `test_cors_allow_origins_parsed` 只测配置解析，不测中间件 —— 又一个「测了但没测到东西」。
- **落地**: `create_app()` 挂 `CORSMiddleware`（`allow_credentials=False`，全栈 Bearer token
  无 cookie，开凭证还会与 `*` 冲突）；lifespan startup 调 `validate_cors_for_production()`。
- **新函数**（`app/core/config.py`）: `parse_cors_origins()` / `validate_cors_for_production()`。
  prod 下 `*` 或空串均 fail-fast —— 症状会是「所有接口 403」，极难自查，必须启动期炸。
- **验证**: 8 条新测试（含真实 preflight 往返）。全量 3932 passed / 0 failed（+8）。
- ⚠️ **未覆盖**: lifespan startup 真正触发 fail-fast 的端到端路径（需跑 lifespan →
  依赖真实 DB）。函数本身有测试，调用点是一行，读代码可确认。

### ✅ TODO-006: 认证端点限流 + 登录审计（2026-10-07，`d196daa`）

- `/auth/login` 与 `/auth/refresh` 各 10 次/分钟/IP；login 成功与失败**都**写
  `audit_logs`（`LOGIN_SUCCESS` / `LOGIN_FAILED` + ip）——失败不记等于暴力破解无痕。
- `AuditService.write` 增加可选 `ip` 参数（`audit_logs.ip` 是 INET 列，此前无法填）。
- 实施中修掉两个真 bug（均由测试暴露）：
  1. **审计写入能把登录打挂** —— INET 列只接受合法 IP，而 `request.client.host`
     在 TestClient 下是 `"testclient"`，PG 抛 DataError → 登录 500。加 `_normalize_ip()`。
     unix socket 场景同样会给出非 IP 值，非纯理论问题
  2. **两处测试污染真实开发库** —— `/login` 新增 DB 依赖后 `test_auth.py` /
     `test_mock_auth.py` 的 TestClient 打到真实 pcs 库。已补 in-memory override，
     实测 `audit_logs` 全程 0 行
- 验证：全量 3938 passed（+6）

### ✅ TODO-007: JWT 过期 / 无效已细分（2026-10-07，`d196daa`）

- `security.py:116` docstring 早就承诺「由调用方转 PcsError」，但全仓
  `EXPIRED_TOKEN` 零命中 —— **承诺从未落地**。现拆为：
  `_decode_bearer` → `EXPIRED_TOKEN` / `INVALID_TOKEN`；
  `/auth/refresh` → `EXPIRED_REFRESH` / `INVALID_REFRESH`（对称）。
- 错误码注册表是 AST 派生的，4 个码自动收录（已实测）。
- **不重命名 `INVALID_TOKEN`**：被 `tests/test_auth.py` 与前端 meta seed 引用，
  改名收益不抵破坏面。
- ⚠️ **前端静默刷新仍未做**（TODO-001 遗留项）。`api/client.ts` 对任何 401 都直接
  跳登录。前端 meta seed 的 `ui_behavior` 因此保持 `redirect_to_login` 而非
  写成未实现的「静默刷新」——种子数据不应承诺没实现的行为。
  分码当前价值在可观测性。

---

### ✅ DONE —— 10 张计算表主键 rename（2026-10-08 核实关闭）

**原记录把方向记反了，而且这项工作早已完成。**

- **原 What**：`vessel_id→vessel_calc_id` / `cv_id→cv_calc_id` 等 10 条 rename。
- **权威方向是反的**：`docs/PCS-PLAN-P5-DEVICE-EQUIPMENT.md:106` 明写
  ——「10 表主键 rename（**`vessel_calc_id→vessel_id` / `heat_calc_id→heat_exchanger_id`
  等 DICT V3.3 §4.1**：移除 `_calc` 后缀……**V1.3 plan 文本写反了方向**，2026-09-16 修订）」。
  `docs/adr/0027-heat-results-dual-track.md:82` 记同一句。**是去掉 `_calc` 后缀，不是加上。**
- **实际主键（2026-10-08 从 ORM 读出）**：`vessel_id` / `heat_exchanger_id` / `cv_id` /
  `network_id` / `orifice_id` / `cooling_tower_id` / `psychro_id` / `sep_equip_id` /
  `filter_id` / `open_channel_id` —— 全是短名，**已符合 DICT V3.3 §4.1**。
- **完成度核实**：全库 102 张表 / 105 个主键列，**`*_calc_id` 残留 0 个**；
  `uv run alembic check` exit 0，证明 DB 侧同样是短名（ORM 与 DB 一致）。

**原记录的证据为什么误导**：「`grep -rn "vessel_calc_id|..." app/models/` 仅 2 处命中
—— 基本未做」。那 2 处命中的是**规划文档里的旧方向描述**，不是 ORM 声明。
因为方向记反，grep 找的是「应该被移除的名字」，找到 0 个 ORM 声明就被读成
「没做」，实际含义是「已经做完了」。

⚠️ 原记录里 4 个「旧名」与实际不符：`net_id`（实际已叫 `network_id`，即目标名）、
`restriction_id`（实际 `orifice_id`）、`ct_id`（实际 `cooling_tower_id`）、
`channel_id`（实际 `open_channel_id`）。若照原文执行会改错列。

## ✅ DONE —— TODO-041: antd `dataIndex` 是类型闸的洞（2026-10-19 修完）

`tsconfig` 的 `include` 已含 `tests`（那次纳入带出 7 条噪声，清完）。
但那道闸有个洞：**抓得住属性访问与漏必填，抓不住 `dataIndex`** ——
而没有 `render` 的列，值的唯一来源就是 `dataIndex`，bug-180 正是死在这里。

### 补法：选了「收窄类型」而不是 eslint 规则

新增 `src/types/strictColumns.ts` 的 `StrictColumns<T>`：把 `dataIndex`
从 antd 的 `string | string[]` 收成 `DeepKeys<T> | DeepKeys<T>[]`。
**18 个页面的 `ColumnsType<X>` 标注全部替换**，`<Table columns={…}>` 照常工作
（可赋值性已验证 —— 那是这套设计的前提，不是巧合）。

选它不选 eslint 规则：**编译期闸比 lint 硬**，且替换是机械的（只改类型标注，
不改任何列内容）。lint 规则只能报「你用了字符串字面量」，消掉它需要
`as` / `satisfies` —— 而那正是把闸拆掉的动作。

### 两个必须记下的设计约束（都踩过）

1. **不能写 `readonly`**：antd 的 `dataIndex` 是可变数组，写成
   `readonly DeepKeys<T>[]` 会让 `StrictColumns<T>` 不再可赋值给
   `ColumnsType<T>`，`Table` 直接报错 —— 闸变成障碍，人就会去绕它。

2. ⚠️ **`DeepKeys` 必须过滤索引签名容器**（`string extends keyof T ? never`）。
   契约类型几乎每张表都有 JSONB 列，openapi-typescript 生成
   `{ [key: string]: number }`；递归进去后 `keyof` 塌成 `string | number`，
   **整个并集被污染 → `DeepKeys<T>` 变成 `string` → 任何 dataIndex 都合法**。
   实测 `PipeClassResponse.allowable_stress_json` 一个字段就足以让
   bug-180 的 `dataIndex: 'pipe_class_id'` 通过。

   ⚠️ 这个坑**第一版就踩了**：自检用的是干净的 `interface Row`，探针全绿；
   接到真页面上才发现闸根本没生效。⇒ **闸的自检必须用真实契约类型**，
   干净的假接口比生产环境宽容得多（与「fixture 比被测物干净」同族）。

### 闸的自检（`tests/types/strictColumns.test.ts`，11 条）

- 用 `@ts-expect-error` 断言「该红的一定红」：闸失效时这些抑制变成
  「未使用」，`tsc` 报 TS2578 ⇒ **闸的失效能被它自己抓到**（已变异验证三条全报）。
- 含**已知边界**的显式用例：数组形式只校验「每段都是某层的 key」，
  不校验「这些段能串成一条路」（`['class_id','class_name']` 会过）。
  有意的取舍 —— 严格路径要 `as const`，而 `as const` 一旦为了「让闸闭嘴」
  而加，闸就没了。
- 变异验证：在真实页面 `PipeClassListPage` 上把 `dataIndex` 改回
  `'pipe_class_id'` → 编译期报错并列出契约里的真实字段。

---

## TODO-042 遗留两项：✅ 已闭环（2026-10-19）

### 1. `streams` 三条 CHECK（迁移 `p8_011`，已在两个库执行）

契约已收紧成枚举，但 `streams` 表原本**只有** `ck_streams_case_type`
⇒ 走 API 被 422 挡住、**直接 SQL / 脚本却能写进去**，直到下次 GET 的
响应校验才 500（写入现场与报错现场分离）。

新增 `ck_streams_phase` / `ck_streams_data_mode` / `ck_streams_source_type`，
迁移**从枚举取值**而非硬编码（硬编码 = 与 `enums.py` 形成第二份定义，
正是 bug-187~191 的根），ORM 同步声明，幂等（先查 `pg_constraint`）。

⚠️ **这条 CHECK 当场抓出一处测试数据缺陷**：三个 heat/outlet 测试的 fixture
写的 `data_mode="MEASURED"` / `source_type="MEASURED"` 不在任何词表里
（`MEASURED` 是 `simulation_status` 的值，不是 `data_mode`）。
已改成 `CHEMICAL` / `SIM_IMPORT`。**让 fixture 不能瞎填，就是 CHECK 的价值。**

**执行结果**：

| 库 | revision | CHECK | `raw_phase` | streams 行数 | `alembic check` |
|---|---|---|---|---|---|
| `pcs`（开发） | `p8_011` | 4 条 | 有 | 0 | **exit 0** |
| `pcs_test`（行为验证） | `p8_011` | 4 条 | 有 | **202（未变）** | **exit 0** |

⚠️ `alembic check` 退出码是 **255 不是 1**；且 DB 落后 code head 时它**直接拒绝跑**
——「守门没报」有时是**它根本没跑**（bug-143/144 藏了很久就是这么来的）。
两个库都先确认 `current == heads` 才看它的结论。

**约束在真库上真的生效**（SAVEPOINT 回滚探针，`pcs_test`）：

| 插入 | 结果 |
|---|---|
| `data_mode=CHEMICAL` / `source_type=SIM_IMPORT` / `phase=NULL` | ✅ 接受 |
| `phase=SOLID` | ✅ 接受 |
| `phase=NULL` + `raw_phase='SUPERHEATED'`（词表外原值可留） | ✅ 接受 |
| `data_mode='MEASURED'` | ❌ `CheckViolation` |
| `data_mode='GAS'`（PSV 的词，不是物流的） | ❌ `CheckViolation` |
| `source_type='NOPE'` / `'PIPE_CALCULATED2'` | ❌ `CheckViolation` |
| `phase='GAS'` | ❌ `CheckViolation` |

### 2. `streams.raw_phase` —— 堵住一次静默的数据丢失

词表外的相态字母此前一律置 None 且**原值被丢弃**：用户只看到「相态没填」，
不知道丢了什么、为什么丢。

- 新列 `raw_phase`（可空，**故意不加 CHECK** —— 它的用途就是装下词表外的值，
  加 CHECK 就把用途删了）；
- **只在归一失败时填**；认出来了就不填，否则它变成与 `phase` 恒等的冗余，
  且失去「异常信号」语义；
- `MIXED` 不填 —— 它是**已知**合法值（只是导入器不抽组成），
  另有 `is_mixed_phase` 记录，那不是「丢失」；
- 进了契约 ⇒ **`phase IS NULL && raw_phase 非空` = 「有个值没认出来」，可查**。

### ⚠️ 探针本身犯了三次错（这一段比上面两张表更值得记）

真库验证时，我的探针**连续三次**给出了误导性结论：

1. `INSERT` 漏了 `workspace_id` ⇒ 五条探针全被 NOT NULL 挡掉，
   「被拒」是假结论 —— **失败原因不是被测的那条约束，就等于没验**；
2. 第一条探针**提交了**，后续全部撞 `uq_streams_project_stream_name`，
   报的是 UniqueViolation 而非 CheckViolation；
3. 改了探针的 label 但**没改实际插入值** —— 探针 4/5 插的仍是
   `CHEMICAL`/`SIM_IMPORT`，什么都没验到，却输出「被接受」。

同一天我在别处还犯过一次：python 批量替换字符串后**无条件打印 "ok"**，
而替换其实静默失败了（目标串没匹配）⇒ 一段本该落进文件的文档其实没落。

⇒ **「我做了 X」的结论只有在「X 的效果真的被观察到」时才成立。**
写探针与写测试是同一门手艺：断言必须落在被测路径上。
（同 `bug-174` 的空绿、`test_pipe_class_schema.py` 里被自己解释文字触发的 docstring 守卫。）

---

## TODO-052: `workflow_progress` 表名在两个规格里有互不相容的定义（✅ 已裁决 2026-10-20）

| 出处 | 字段 | 语义 | 状态 |
|---|---|---|---|
| `SUP-008 V1.1 §8.5` | **14**：`sequence_no / main_workflow_item / progress_percent / external_condition_1..5(+_progress) / start_date / completion_date` | **项目作业流程进度百分比表**（Excel Sheet 2「作业流程」导入） | **未落地** |
| SPEC-P9 `P9A-OBS-001` / ADR-0047 | **8**（实 10，见 TODO-053） | **签署 / 变更单 / 代录的工作流步骤观测表** | **已落地**（P9A-2 B0） |

两者**领域不同**却共用表名。把两个领域塞进一张表，与 ADR-0047 §后果
「写入点超出这个数 ⇒ 回 ADR 修订，不要就地加」是同类错误。

### 裁决（2026-10-20，决策委员会）

1. **本版建后者，不建前者。** ADR-0047 语境下的 `workflow_progress` 是准确的 ——
   它记录的是「工作流（签署/变更单/代录）的进度」。
2. **将来若要建 SUP-008 §8.5 那张表，必须另起表名**（建议 `project_job_progress`），
   **不得复用 `workflow_progress`**。

### 已落的两处引用修正（随本次裁决一起完成）

- **ADR-0047 的 Related 栏原写「SUP-008 V1.1 §2.6」是错的引用** —— §2.6 实为
  「2.6 新模块：反应器计算」，§3.2.6 是「新增 reactor_results 表」，
  **8 字段的定义在 SUP-008 里根本不存在**。已在 ADR-0047 头部加「引用勘误」，
  并在「背景」段新增「同名不同表」小节。
- **SPEC `P9A-OBS-001` 的「依据」栏有同一个错引用** —— 已在该行下方加勘误注记
  （**未删改正文**，保留原始表述以留痕）。

- **发现**：2026-10-20，P9A B0 开工前实测
- **严重度**：~~🔴~~ → **已关闭**（表名与引用都已定）
- **关联**：ADR-0047 · TODO-053 · TODO-057

---

## TODO-053: `workflow_progress` 实际 10 个业务字段，比 SPEC 列的 8 个多 2（🟡 已知偏差）

SPEC P9-OPEN-007 / P9A-OBS-001 列 8 字段，P9A B0 建了 **10 个**业务列。
多出的两列**不是设计口味，是被 P9A 自己的需求强制的**：

- `workflow_type` —— P9A-OBS-003 的读 API 路径是 `{workflow_type}/{workflow_id}`；
  ADR-0047 §① 的三个写入点（签署 / 变更单 / 代录批准）也靠它区分。缺了它，
  一次签署与一次代录的进度行无法分辨，甘特图会把两条工作流画成一条。
- `project_id` —— 读 API 要按项目鉴权（越权 404），而 `workflow_id` 是多态的
  （`SIGN`→版本 ID / 其余→交付物 ID），无法 join 回项目。

另有 2 处改名：`step_no` → `step_order`、`step_name` → `step_role`，
为与 `SignatureMatrix.steps_json` 的键（`step_order` / `sign_role`）逐字一致，
写入时不需要翻译层。

**不回改 SPEC 正文** —— SPEC 是绑定权威，改它要重走 §7.2 验收；
改为**在 SPEC §3.2.3 `P9A-OBS-001` 行下方加实现偏离注记**（2026-10-20 已落）——
「加注记」与「改正文」成本完全不同：前者是记录，后者触发验收重走。
ADR-0047 §后果 段也已加同一份偏离说明（下一个实施者读到「8 字段」而代码是 10 列时，
应当知道代码是对的、文档过时）。

- **发现**：2026-10-20，P9A B0
- **归属**：SPEC 下次修订（P9A 收口时一并处理）
  ✅ **已于 2026-10-21（P9A Z 收口）登记** —— `spec/PCS-REQ-2026-002-SPEC-P9 …`
  **V2.1**：§3.2.3 `P9A-OBS-001` 的「8 字段」**保留原文不改**（它是原始设计，
  不是实现目标 —— 改正文要重走 §7.2 验收），实际 10 业务列 + 2 处改名以
  **行下注记 + ADR-0047 §后果 + V2.1 版本历史**三重登记。
  ⇒ 本条**关闭**（文档侧已对齐；代码侧的 2 列**不删** —— 删了会破项目鉴权）。
- **严重度**：LOW（多出的 2 列都被读 API 实际使用，删了会破项目鉴权；
  不存在「文档说有、实现没有」的功能缺口）
- **关联**：TODO-052 · ADR-0047 · P9A-OBS-001

---

## ✅ DONE —— TODO-054: 记录侧「多级批准」的角色链无定义来源（2026-10-27 落地，P9B-2 · T2）

**落地**（P9B-2 · T2 · commit `678cc7b`，R-17）：

- **定义源 = 项目绑定的 `module='RECORD'` 签署矩阵**（数据模型已有该槽位 +
  绑定 API + 管理 UI ⇒ 零新增配置面；且与交付物签署链**同一套矩阵** = 一份真相）。
  ⇒ `POST /records/{module}/{id}/submit-approval` 改为**推导**：
  - `approval_role` = 链的第 1 步角色；`approval_depth` = 链的**总步数**；
  - `approval_step` 随推进前进（`_next_approval_role()`）。
- ⚠️ **契约破坏性变更**：请求体**不再收** `approval_role` / `approval_depth`
  ⇒ `SubmitApprovalRequest` 加 `extra="forbid"` ⇒ 多传旧字段 ⇒ **422**
  （静默忽略会让调用方以为自己传了角色，实际生效的是矩阵里的角色 ⇒
  「我明明选了 APPROVER」却吃 403）。
- ⚠️ **没绑矩阵** ⇒ 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND`。
- ⚠️ **自审判据** = 提交人自己的角色出现在链里**任何一步**（不只挡第 1 步 ⇒
  不留「在第 2 步自己批自己」的洞）⇒ 403 `APPROVAL_SELF_REVIEW_FORBIDDEN`。
- ⚠️ `TRANSITION_ROLES[PASS_CHECK]` / `[REJECT_CHECK]` **补 REVIEWER** ——
  内置记录级矩阵第 2 步就是 REVIEWER，不加则第 2 步**谁也批不了**（403）。
  粗闸**不是**最终判据：端点仍要求 `actor.role == record.approval_role`。
- 前端同批改（T4）：**送审角色选择器消失** ⇒ 操作栏不再让用户选角色；
  「矩阵第 1 步角色 == 当前用户」⇒ 送审**禁用 + 说明**（不能自己送自己审）。

⚠️ `project_templates.record_approval_config` 现在**无消费方** ⇒ 建议后续删
（另议，本批只登记）。

**关联：** TODO-053 · ADR-0047 · P9B-2 · T2 / R-17

## ✅ DONE —— TODO-057: ADR-0047 §① 的第三个观测写入点（变更单）（2026-10-26 落地，P9A-DLV-007 同批）

ADR-0047 §① 列了**三个**工作流写入点，P9A B lane 只落了**两个**：

| 工作流 | 写入点 | 状态 |
|---|---|---|
| SIGN | `DeliverableService.sign_step` | ✅ B2 |
| CUSTOMER_APPROVAL_PROXY | `DeliverableService.record_customer_approval_proxy` | ✅ B3 |
| **CHANGE_NOTICE** | 变更单的**创建**与**自动关闭** | ✅ **2026-10-26** |

### 落地了什么（commit `da299fb` + `3b7e99b`）

- **矩阵有了**（前置）：`SignatureMatrixService.ensure_change_notice_matrix`
  惰性建内置模板 `CHANGE_NOTICE_3_LEVEL`（3 级：校核/审核/审定）+ 项目绑定
  ⇒ `signature_matrices` 不再恒 0 行。
- **创建路径可达**：`create_change_notice` 不再抛 `NotImplementedError` ——
  建 `deliverables`（`matrix_id` 非空）+ `change_notice_details` + 审计。
- **写入点 2a（创建）**：写一行 `CHANGE_NOTICE` / **PENDING**
  （流程已发起、尚未关闭），`workflow_id` = **变更单自己的 deliverable_id**
  （不是版本 id）。
- **写入点 2b（自动关闭）**：`approve_change_notice` 把该行改成 **COMPLETED**
  （`completed_at` 非空）。审批失败（404/409）**不写**观测。
- **同一事务**：观测写与业务变更同生共死（观测写失败 ⇒ 建单回滚）。

### 口径（写进 SPEC 验收记录的那句）

**CHANGE_NOTICE 工作流只写 1 行**（`step_order=1`，`step_role='CHANGE_NOTICE'`），
不是矩阵的 N 行。变更单的**签署步骤**已由 SIGN 工作流观测
（`workflow_id` = 版本 id）⇒ 再写一份就是同一事实的两个来源。
⇒ 变更单的 3 级校审在**签发之前**不可见（那时它还没有版本行）—— 与真相一致。

### 遗留（**本条关闭，但下列各项另立条目**）

- 变更单仍**无 HTTP 入口** ⇒ TODO-068；
- 「一条记录同时只有一张变更单」是**新增业务约束**（`doc_no` 唯一约束的副产品）
  ⇒ TODO-069；
- `signature_matrices` **无管理面**（项目自定义矩阵建不了）⇒ TODO-070；
- `project_signature_matrix_bindings` **缺 (project_id, module) 唯一约束**
  ⇒ TODO-071（bug-2052）；
- `steps_json` **校验器**（部分跳过目前只记 WARNING 日志）⇒ TODO-072。

### 历史（保留当时的判断，勿删）

#### 状态措辞（2026-10-20 决策委员会纠正）

**这是「不可演示」，不是「不采纳」。**
- 「不采纳」意味着该项从验收清单里消失；
- 「不可演示」意味着**该项存在、待实现**。

⇒ P9A 整体验收时按「**2/3 已写入，第 3 项待 P9A-DLV-007**」记录，
**既不得**记作「已写入」，**也不得**记作「不适用」。
（标错的后果与 TODO-045 同形：清单上看着处理过了，实际没做。）
✅ **该措辞已落到验收记录** —— `spec/PCS-REQ-2026-002-SPEC-P9 …` **V2.1 §7.2.1
P9A 验收状态**：该行状态 = **部分（2/3）**，并写明「记 2/3，第 3 项待
P9A-DLV-007」。**已于 2026-10-26 更新为 3/3**（P9A-DLV-007 落地）。

#### 事实（2026-10-20 实测，已过时）

`change_notice_service.create_change_notice` 目前直接 `raise NotImplementedError`
（等 P9A-DLV-007 `SignatureMatrixService`），所以 ADR §① 指定的两个触发点
（创建 / 自动关闭）今天**都没有可达路径**。

**为什么不在 `approve_change_notice` 里补**：ADR §① 指定的两个触发点是
「创建」与「自动关闭」，而 `approve_change_notice` 两者都不是 ——
它是「批准变更单、变更生效」（交付物 `PENDING → APPROVED`）。
在那里加写入 = 写一个不在 ADR 词表里的语义点。

**为什么不写占位测试**：永远绿的测试会把「缺一个写入点」伪装成「已覆盖」。
总纲第二轮处置第 2 条刚删过一个同形的伪测试，不重复同一个错。

#### 归属（决策委员会要求确认，二者同时成立，分工不同）

- **前置依赖 = P9A-DLV-007**（`SignatureMatrixService`）：`create_change_notice`
  卡在它上面，`Deliverable.matrix_id` 是 NOT NULL + FK，
  而解析 `CHANGE_NOTICE_3_LEVEL` 矩阵的正是这个服务。它不落地，
  变更单的创建路径不可达 ⇒ 触发条件。
- **改动落点 = `app/services/change_notice_service.py`**：写入点本身要加在
  变更单服务里（`create_change_notice` 与自动关闭路径），不是矩阵服务里。
- ⇒ 归属一句话：**触发看 P9A-DLV-007，改动在变更单服务**。
  排期跟着 DLV-007，做的时候不要去改矩阵服务。

- **发现**：2026-10-20，P9A B lane 终审（fresh reviewer 提出 HIGH，按后果改判 MEDIUM）
- **严重度**：MEDIUM → **已解除**（症状「变更单在甘特图上永远空白**且不报错**」
  不再成立）
- **关联**：ADR-0047 §① · TODO-052 · TODO-058 · TODO-068~072

---

## TODO-058: `RECORD_TYPE_REGISTRY` 的语义未定 + 列完整性无契约（✅ 已裁决 2026-10-20）

### 裁决

**`RECORD_TYPE_REGISTRY` = 「本仓的结果表模型清单」（表枚举）。**
它**不是**能力清单 —— 既不是 `finalize_calc_record` 的支持清单
（那段是鸭子类型，注册表从未驱动过，见 TODO-048），
也不是「可参与工作流的记录类型」。

**「能不能走 9 态工作流」是从 schema 推导的谓词，不是注册表的属性。**

### 依据（实测，2026-10-20）

1. 全仓 `RECORD_TYPE_REGISTRY` 的**代码消费方只有一个** ——
   `app/api/v1/records_actions.py`（P9A B lane 新写）。
   其余引用全是模型注释与 `tests/architecture/*` 的存在性断言
   （`len == 21`、`"X" in REGISTRY`）。**它此前没有功能消费方。**
2. 三个问题键各缺 **24~25 个 `RecordMixin` 列**
   （`CostEstResult` 25 / `TwoPhaseResult` 24 / `ProjectCalculationStandardProfile` 24），
   **根本不继承 `RecordMixin`** —— 它们不是记录。
   ⇒ 它们被登记的理由只是「它们是结果表」。

### 为什么不另建「可工作流模块清单」

它是**人工维护的事实**，而注册表也是人工维护的事实 —— **两份必然漂移，
而漂移的那份没人会去对**。本仓已为此付过代价：P9A B lane 明确拒绝另建
「模块 → 模型」映射而复用注册表；终审 CRITICAL 的 23 条 RED 也正源于
「注册表是能力清单」这个**未经证实的假设被当成了保护色**
（原测试断言「每个键都能解析」，却从未验证「解析后能用」）。

谓词从 `RecordMixin` 推导 ⇒ **推导出来的，不漂移**。

### 落地（`app/services/record_capabilities.py`）

- `REQUIRED_WORKFLOW_COLUMNS` —— **从 `RecordMixin.__annotations__` 派生**
  + `project_id`。手抄清单会与 mixin 漂移，漂移的表现是「哪天给 mixin 加了列、
  判定却没跟着变」—— 于是又出现一条「解析成功但加载 500」的路。
- `supports_state_workflow(model, *, need_workflow=True)` / `missing_workflow_columns(model)`
  —— 后者**报出缺哪些列**，不吞掉（「不支持」必须能回答「缺什么」，
  否则端点只能显示一句无信息量的文案）。
- `WORKFLOW_UNSUPPORTED` —— 当前不支持的键 + **真实理由**。
  它不新增键，只解释已存在的键；测试强制理由必须提到该键**实际缺失的列**，
  写「该表不参与工作流」这种放之四海皆准的空话会红。
- 契约测试 `tests/services/test_record_capabilities.py`（10 例）：
  注册表每个键要么支持、要么在例外字典里且理由非空且点名真实缺列；
  **两边都不能为空**（空集合说明分区写死了而不是真在推导）；
  已支持的键不得留在例外字典里（防僵尸条目）。
- `calc_lineage.py` 的模块 docstring 已澄清「它是什么 / 不是什么」，
  并指向 capabilities 模块 —— 这是 TODO-048「名不副实」那半的处置。

### 残余（不在本条裁决内）

`CostEstResult` / `TwoPhaseResult` / `ProjectCalculationStandardProfile`
**仍然留在注册表里**（移出会破坏 `tests/architecture/*` 的
`len == 21` 与 `"ProjectCalculationStandardProfile" in REGISTRY` 断言）。
它们不参与工作流这件事由谓词负责表达，不需要改注册表。
`CostEstResult` 补 `record_hash` 是 **D lane**（TODO-048 的补列那步）；
补齐 `project_id` / `sign_status` 之后，从 `WORKFLOW_UNSUPPORTED` 删掉条目即可，
`test_supported_keys_are_not_listed_as_exceptions` 会守住不出现僵尸条目。

- **发现**：2026-10-20，P9A-2 终审（决策委员会提出，用户裁决）
- **严重度**：~~🔴~~ → **已关闭**（语义定 + 谓词落地 + 契约测试）
- **关联**：TODO-048（同一注册表的 finalize 语义，已在其 docstring 澄清）· TODO-055（键风格不统一）

---

## TODO-059: 签署矩阵的 `sign_role` 是**全局角色**，与 `user_projects.role_in_project` 语义不对称（✅ 已被 ADR-0050 取代）

- **发现**：2026-10-20，P9A C lane（C4 待办实时计算）自查越权面时暴露
- **严重度**：🟡 已知不对称 —— **当前行为是自洽的**（见下），但口径本身待裁决
- **关联**：TODO-054（记录侧多级批准的角色链无定义来源，同一根因：角色词表有两个来源）

### 事实

签署矩阵的 `sign_role` 与 **token 的 role claim**（`users.roles`）比较：

```
app/services/deliverable_service.py
  sign_role = str(step.get("sign_role", ""))
  if sign_role != actor_role:      # actor_role = current_actor().role = 全局角色
      raise PcsError(code="SIGN_STEP_ROLE_MISMATCH", status=403)
```

而项目那一侧（`app/api/v1/deliverables.py::_authorize` →
`check_project_access_or_404`）**只校验成员身份**，不看角色。

⇒ **「能签第 N 步」= 有 `user_projects` 有效授权 且 全局角色 == `step.sign_role`**。

### 为什么这是问题

`user_projects.role_in_project` 存在（DESIGNER/CHECKER/APPROVER/REVIEWER/VIEWER），
但**签署矩阵不读它**。于是一个「全局 DESIGNER、项目内 REVIEWER」的人：

- 在项目 A 上**签不了** REVIEWER 那一步（403 `SIGN_STEP_ROLE_MISMATCH`）
- 在项目 A 上却**被当成** REVIEWER 之外的角色处理

「项目内角色」这套词表在签署链路上**实际上没有消费方**。

### 本 lane 的处置（已落地）

P9A C1b / C4 的通知收件人与待办**都按全局角色 ∩ 项目授权**算，与
`sign_step` 实际执行的口径一致。理由：按项目内角色圈人，会通知 / 列出那些
**点了必然 403** 的人 ——「待办里有，点进去说你不是」比没有待办更坏。

代码留痕：`app/services/todo_service.py::compute_todos` 的 docstring、
`app/services/notification_recipients.py::resolve_role_recipients` 的 docstring、
`tests/api/v1/test_todos.py::test_todo_does_not_list_items_the_user_cannot_sign`。

### 待裁决

**签署职责是「组织职能」还是「项目分工」？** —— 换句话说，矩阵里的
`sign_role` 该指哪一套角色词表。

#### 三条此前漏掉的事实（2026-10-20 复核时查实）

1. **全局角色实际是**单值**。`ldap_client.resolve_role()` 从组映射里返回
   **第一个**命中；`ad_sync` 写 `users.roles = [role]`（单元素）；token 只带
   **一个** `role` claim（`create_access_token(subject, role)`）⇒ 一个
   「既是设计者又是复核者」的人**登录后只有一个角色**，且映射表里
   `DESIGNER_GROUP` 排第一 ⇒ 静默取到 DESIGNER。
2. **`role_in_project` 至今零授权消费方**。`check_user_project_access()`
   有 `required_role` 参数且会比对 `role_in_project`，但**全仓 4 个调用点
   没有一个传它** ⇒ 那条比对分支是**死代码**。项目内角色只被存下来、
   在 `user_projects` 端点响应里显示，从未参与任何鉴权判定。
3. **矩阵已按项目绑定**（`project_signature_matrix_bindings`：project +
   module + matrix_id），`sign_step` 时 `deliverable.project_id` **现成**
   ⇒ 「矩阵要带项目上下文」这个说法**不成立**；且真库 `signature_matrices`
   **0 行**、后端与前端**都没有矩阵管理端点** ⇒ 改口径**不撞存量数据、
   不撞界面**。

#### 三个选项与真实代价

| 选项 | `sign_role` 指 | 收益 | 代价 |
|---|---|---|---|
| **A（现状）** | 全局角色（token claim） | 零改动；与 `_SIGN_ROLES` 粗筛同源 | 一个人在项目 A 上不能以「复核人」身份签（哪怕他在该项目的 `role_in_project` 是 REVIEWER）；`role_in_project` 继续零消费方；**全局单值**意味着「既是设计者又是复核者」的人只能占一个角色 |
| **B** | 项目内角色 | 项目分工可表达（这个项目上是复核人、那个项目上是设计人）；`role_in_project` 有了消费方 | 改 `sign_step` 判定口径（1 处比较 + 取值来源）；**项目授权的运营流程成为签署的前置** —— 每个项目每个签署角色都要有人手工 `grant_project_access`；`_SIGN_ROLES` 粗筛与细判的口径要一起复核 |
| **C** | 全局 ∪ 项目内 | 两种现实都能表达 | **职责分离被削弱**：全局是 REVIEWER 的人可签 DESIGNER 那一步 —— 正是 `can_self_check` 与「不能自己签发自己审」这套机制要防的 |

#### 一个与本条**独立**的潜在缺陷（无论选哪个都该修）

全局角色**单值**这件事本身是个隐患：既是设计者又是复核者的人，登录后只能
拿一个角色，而映射表顺序让 `DESIGNER_GROUP` 优先 ⇒ **静默降级**为设计者，
复核那一步**谁都签不了**。修它要动 `resolve_role` + token 的 `role` claim
（改成列表）+ `current_actor` 的 `_Actor.roles`（已是列表，兼容）。

⚠️ 本条（口径）与那条（单值）是**两件事**：即使裁决维持 A，单值缺陷仍要单独修。

- **裁决**：2026-10-20，用户给出完整目标模型（全局角色 → 资格集 → (用户,项目,工作集)
  的单一签署职责），并裁决：资格集入 DB 可配置、签署词表与全局词表彻底分名（`Project-` 前缀）、
  能力按 9 态机批准链、项目 DRAFT→ACTIVE、指定权限仅项目负责人、工作集入 DB 且 SIM 合成 1 个。
  ⇒ **本条被 `docs/adr/0050-sign-responsibility-and-task-participation.md` 取代**
  （ADR-0050 是本条的完整形态；本条只是它的一个切面）。
  ⇒ 本 lane 已落地的「全局角色 ∩ 项目授权」口径是**过渡态**，P6 将改为从
  `can_sign()` 派生（ADR-0050 §后果 迁移路径）。
- **发现**：2026-10-20，P9A C lane 自查
- **严重度**：✅（已被 ADR-0050 取代）
- **关联**：ADR-0050、TODO-054

---

## ✅ DONE —— TODO-060: `record_type` 两套词表（类名 vs 表名）→ 收敛为注册表键（2026-10-20 修完）

> **闭环摘要**：契约面（`/locks` + 6 个 PATCH 的 guard 入参）由**表名**改为
> `RECORD_TYPE_REGISTRY` 的**键**；`/locks` 三端点**加校验**（未登记 ⇒ 404）；
> `{record_type}` 在 OpenAPI 里带 `enum`；**SPEC 升 V2.0**（破坏性契约变更）。
> ⚠️ 实施中**推翻了本条的两处原文**：① 不是「三套词表」而是**五套**；②
> 「`__tablename__` ↔ 注册表键**双向**可换」**实测为假**（只有「键 → 表名」
> 单向成立）⇒ 原定的「归一到类名」方向作废（注册表 21 键里 5 个 ≠ 类名）。
> 详见 `docs/PCS-PLAN-P9A-5-债项清理.md` Task A。

<details><summary>原条目（2026-10-20 修前）</summary>

## ✅ DONE —— TODO-061: `CostEstResult` 无 `project_id` ⇒ 编辑面零项目隔离（2026-10-20 修完）

> **闭环摘要**：迁移 `p9_007` 补 `cost_est_results.project_id`（NOT NULL + FK +
> 索引，`UPDATE ... FROM equipment_list` 回填）；`cost_est.py` **8 个端点全部**
> 补守卫（实测原先 **0 处**）；`GET /results` 的 `project_id` 改**必填**。
> ⚠️ 实施中把本条的范围**写大了也更准了**：原文写「PATCH/DELETE」，实测
> **8 个端点全无鉴权**，且 `GET /results` 不传参时**整表返回**（跨项目**读**泄漏）。
> 详见下方原文与 `docs/PCS-PLAN-P9A-5-债项清理.md` Task B。

- **发现**：2026-10-20，P9A-4 D2 修 bug-2039 时顺带查出来的。
- **事实**（实测 2026-10-20）：
  - `app/models/calc.py:1193` `class CostEstResult(Base)` —— **不继承**任何
    mixin ⇒ **没有 `project_id` / `workspace_id`**，只有 `equipment_id`。
  - `app/api/v1/cost_est.py` 全文 **0 处** `check_project_access_or_404` /
    `check_record_access_or_404` ⇒ 任何持 `DESIGNER` 角色的登录用户都能
    改/删**别人项目的**造价结果。
- **为什么 D2 没顺手修**：隔离需要一条「这条记录属于哪个项目」的路径。
  `CostEstResult` 本身答不了 ⇒ 要么补 `project_id` 列（迁移 + 回填 +
  6 处守卫面），要么经 `equipment_id → Equipment.project_id` 反查。
  **两者都是设计决策，不属于 D lane 的授权范围** ⇒ 只登记。
- **不修的代价**：这是本仓目前**唯一一类**「连守卫都不存在」的编辑面
  （bug-2039 那族至少有守卫，只是顺序错了）⇒ ADR-0050 P5「参与人员门挂
  24 个创建/审阅端点」之前必须先补，否则**门挂上去也是空的**。
- **建议**：随 ADR-0050 P5 一起做，且**先补 `project_id` 列**（与
  ADR-0050「`CostEstResult` 无 `project_id` ⇒ 工作集归属需先补列」是同一笔，
  两处登记指向同一件事，**只做一次**）。
- **严重度**：HIGH（真实越权面，非理论）
- **关联**：bug-2039（守卫顺序族）、ADR-0050 P5、TODO-048

---

## ✅ DONE —— TODO-065: `GET /deliverables/{id}/progress` 聚合端点（2026-10-27 落地，P9B-2 · T0）

**落地**（P9B-2 · T0 · commit `f646b48`）：

- `GET /api/v1/deliverables/{deliverable_id}/progress` ⇒ 一次返回**两类**工作流的
  进度，每段带 `available` + `reason`（不可用时**说原因**，不返空数组冒充
  「这条流程一个节点都没有」）。
- ⚠️ **口径修订**（R-2 / R-13）—— 原表里的 `CHANGE_NOTICE` 行**删掉**，
  `CUSTOMER_APPROVAL_PROXY` 的 `workflow_id` 也**不是**版本 id：

| 工作流 | workflow_id | 说明 |
|---|---|---|
| `SIGN` | **版本 ID** | 版本行 id（`current_version_id`） |
| `CUSTOMER_APPROVAL_PROXY` | **交付物 ID** | 代录挂在交付物上，不是版本上 |
| ~~`CHANGE_NOTICE`~~ | — | **删**（R-13）：变更单**本身就是交付物**（`deliverable_type=CHANGE_NOTICE`）⇒ 它在进度页上自己一行、自有 SIGN 进度；而 `Deliverable.parent_deliverable_id` 全仓从未被写 ⇒ 靠它反查**永远查不到** ⇒ 留着一个**永远为假**的段比没有更坏（该列已由 T-2 的迁移 `p9_012` 删除） |

- ⚠️ **一条批量查询**（R-16）而不是「每段各查一次」⇒ 实测 **3 条 SELECT**
  （取交付物 1 + 取当前版本 1 + 批量取观测行 1）；测试里钉了「SELECT ≤ 5」的守卫。
- 前端接线（P9B-2 · T6 · commit `7fe7e29`）：`WorkflowProgressPanel` 加**受控
  模式**（传 `data` 就不自己拉）⇒ 展开一行 = **1 个**聚合请求（不是 1 + 每段 1 个）。
- **浏览器实测**（2026-10-27 QA 报告）：展开一行 ⇒ 网络面板看到
  `GET /api/v1/deliverables/d-2/progress`（**不是** `workflow-progress/SIGN/...`）
  ⇒ 两段都在；不可用段显示 `reason` 原文「尚未签发版本，无签署流程」。

**关联：** `docs/PCS-PLAN-P9B-2-签署流程与ADMIN前端.md` · T0 · ADR-0047 ·
QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-10-27-p9b-2.md`

## ✅ DONE —— TODO-066: 编辑审计缺**按项目守卫**的读端点（2026-10-27 落地，P9B-2 · T1）

**落地**（P9B-2 · T1 · commit `c68bbf0`）：

- `GET /api/v1/records/{module}/{record_id}/edits` ⇒ 只回 `changed_fields`
  **字段名列表** + 操作人 + 时间（**不**回值 ⇒ 差异页不泄漏整行数据）。
- ⚠️ **按项目守卫**：越权 ⇒ **404**（不是 403）⇒ 不泄漏「这条记录存在」。
- ⚠️ 只回 `action=RECORD_EDITED` 的审计行（其余动作不进差异视图）。
- 前端接线（R-14）：409 弹窗的「查看差异」**改打新端点** ⇒ **普通用户点得开**
  （此前打 SYSTEM_ADMIN-only 的 `/audit-logs` ⇒ 普通 DESIGNER 拿到弹窗却
  点不开差异 ⇒ 弹窗的第二个出口形同虚设）。
  ⇒ 连带删掉 `api/audit.ts` 里与 `auditApi.listAuditLogs` **完全重复**的
  `listRecordEdits`（TODO-067 #6 一并闭环）。
- **差异视图的 `changed_fields` 在顶层**（不是 `detail_json` 里）⇒ 后端摊平。

**关联：** SPEC §6.21 P9A-LCK-006 · ADR-0048 §⑦ · P9B-2 · T1 / R-14

## ✅ DONE —— TODO-067: P9B-1 最终评审的 **7 条 deferred minor**（2026-10-27 全部闭环，P9B-2 · T9）

**逐条闭环**（每条 = 一个测试 + 一次改动）：

| # | 事项 | 改法 | 落点 |
|---|---|---|---|
| 1 | 「联系管理员」按钮在生产里是**死的** | `basis=no_baseline` 时**不渲染**死按钮 ⇒ 改成一条**真实**出路（提示「请联系管理员补齐该记录的并发基线后重试」） | T1 · `EditConflictModal.tsx`（commit `c68bbf0`） |
| 2 | `editableFields` 漏字段 ⇒ 静默从表单消失 | 加**守卫测试**「`editableFields ⊆ columns`」（漏了 ⇒ 变红） | T4 · `resultModules.ts`（commit `bb123bb`） |
| 3 | 降级横幅成功后**不消失**（`onDegraded(null)` 从不被调） | 取锁成功 / 续期成功 ⇒ `onDegraded(null)` | T9 #3 · `useEditLock.ts`（commit `6b0db55`） |
| 4 | `enabled` 翻 false 时状态不复位 | `enabled` 变 false ⇒ 状态复位 `idle`（换记录不再短暂显示上一条的「他人正在编辑」） | T9 #4 · `useEditLock.ts`（commit `012dd04`） |
| 5 | 卸载释放的路径硬编码 `/api/v1/locks/...` | 前缀取 `api.defaults.baseURL`（与 axios 实例同源 ⇒ 只有一处真相） | T9 #5 · `ResultEditDrawer.tsx`（commit `d9c2548`） |
| 6 | `api/audit.ts::listRecordEdits` 与 `auditApi.listAuditLogs` 完全重复 | **删**（R-14 切到新端点时一并做） | T1 · `api/audit.ts`（commit `c68bbf0`） |
| 7 | `WorkflowProgressPanel` 把 403 / 404 / 网络错误映射成同一句 | 三种**分开**：403「无权查看该工作流的进度」/ 404「该工作流不存在」/ 网络 ⇒ 宿主给的 `errorDescription` | T6 · `WorkflowProgressPanel.tsx`（commit `7fe7e29`） |

⚠️ **#3 的边界**：降级态**不续期**（续期失败会把「放行」变成只读 ⇒ 反而阻断
编辑）⇒ 降级持续期间横幅只能靠**重新取锁**（重开抽屉）消失。

**关联：** P9B-1 最终评审 ledger
`.superpowers/sdd/PCS-PLAN-P9B-1-结果记录页与编辑锁/progress.md`

## ✅ DONE —— TODO-068: 变更申请**无 HTTP 入口**（2026-10-26 落地，P9A-DLV-011 T4）

**落地（用户 2026-10-26 裁决「068 全闭环（ADR-0008 忠实）」）**：

- 3 个新端点：`POST /records/{module}/{id}/initiate-change`（CHECKED →
  CHANGE_PENDING）、`/apply-change`（→ CHANGED）、`/change-notice`（建变更单）。
- ⚠️ **此前记录到不了 CHANGED** —— `INITIATE_CHANGE` / `APPLY_CHANGE` 全仓
  **没有任何 API/服务触发** ⇒ 建单端点即使写出来也不可达（已补）。
- 变更单**建单即带版本行** ⇒ 3 级矩阵走**既有** `sign-step` ⇒ 矩阵**真的生效**
  （角色 403 / 越步 409 / 自校禁止 403）—— 此前 `approve_change_notice` 直接
  批准 ⇒ 矩阵是**装饰品**。
- **自动关记录**（ADR-0008）：触发点 = `sign_step` 最后一步置 APPROVED 的那一刻
  ⇒ 记录 CHANGED → CHECKED + `change_resolved_by` + 观测 COMPLETED，同一事务。
  ⚠️ 关之前**先确认记录还在 CHANGED**（不许复活已作废的记录 ⇒ 409
  `CHANGE_NOTICE_RECORD_BAD_STATE`）—— 这一条守卫**落在 `cda6e40`**，
  **在本轮评审的 diff 范围之外**（评审器只看到 `9a4f66b`）⇒ 由评审发现
  后补上，不算「评审漏看」。
- 驳回后**不再永久卡死**：`issue` 幂等判据放宽为「有未退回的版本」。
- 工作区门禁：FORMAL 才许建（UI-SPEC §5.3）。

**遗留**：前端无入口（用户裁决只做后端）；变更单编号仍非编号模板（见 TODO-073）。

---

## ✅ DONE —— TODO-069: 「一条记录同时只有一张变更单」是**新增业务约束**（2026-10-26 落地）

**落地**：
- `doc_no` 改用**完整 32 位 hex**（`CN-{uuid.hex}`）⇒ 跨记录撞号归零
  （原取前 8 位 = 32 bit ⇒ 同项目 ~65k 张单即可能撞 `uq_deliverables_doc_no`
  ⇒ 未捕获的 IntegrityError 500）。
- 同记录的第二次建单 ⇒ **409 `CHANGE_NOTICE_ALREADY_EXISTS`**（明说，不是撞约束）。
- 记录↔变更单的关联改走 **`deliverable_record_bindings`**（ADR-0008 明写用它
  替代原 `change_notice_record_bindings`）⇒ 不再靠解析 `scope_value` 字符串；
  `scope_value` 与 binding 由守卫测试钉住一致。

**⚠️ 仍未由 SPEC 确认**（业务口径待裁决）：
1. 「一条记录同时只有一张变更单」这条规则本身仍是**实现推导**出来的
   （doc_no 派生的副产品），SPEC 侧尚未确认 ⇒ 保留本条记录的**裁决请求**。
   ⚠️ **2026-10-26 口径已随 TODO-078 调整**：「一条记录同时只在**一张未关闭**的
   变更单里」（判重按 **binding**，且**已 APPROVED** 的那单不挡新单）——
   多记录变更单落地后，原来的「一张单只绑一条 + 按 scope 判重」已经不成立。
2. ~~**已取消的变更单也会挡住再次建单**~~ ⇒ ✅ **2026-10-26 闭环**：取消路径
   已落地（`POST /records/{module}/{id}/change-notice/cancel` ⇒ 变更单
   `OBSOLETE`）+ 判重口径改为「**开着** = DRAFT / PENDING」⇒ **已作废/已批准
   的单都不挡新单**。⚠️ 「作废时记录怎么办」的口径已定：**记录不动**（保持
   CHANGED）—— 作废的是「单据」，不是「校核结论」。
3. `doc_no` 只是**唯一**，不是可读编号 ⇒ 见 TODO-073。
4. ⚠️ **「第二次变更」的后果**（2026-10-26 评审登记）：记录在 CHANGED 期间
   **不能再发起一轮变更** —— `INITIATE_CHANGE` 的合法前态是 CHECKED
   ⇒ 有未关闭的变更单时再发起 ⇒ 409（状态不对）⇒ **记录卡在 CHANGED**，
   直到那张变更单被签完（自动关记录）才回 CHECKED 才能再发起。
   ⇒ 这是「一条记录同时只有一张变更单」这条约束的**下游后果**，同样待 SPEC
   确认（业务上是否接受「变更单没签完就不能再改」）。
5. ⚠️ **与「交付物重发一版」的冲突**（2026-12-08 · 批 K · K-7 登记）：
   「已批准的交付物要**重发一版**」（TODO-258）⇒ 用户裁决 **D-4 = 不做**
   ⇒ ⇒ ⇒ **本条约束仍生效**（409 `CHANGE_NOTICE_ALREADY_EXISTS` /
   `DELIVERABLE_NOT_REISSUABLE`）⇒ ⇒ ⇒ 但**现行替代路径**只有
   「作废后另开一单」（作废**不产生**版本行 ⇒ 版本号不连续 · 审计链是两条）。
   ⇒ ⇒ ⇒ **将来若产品要支持重发 ⇒ 必须先写计划 + 用户批准**（要动本条**旧裁决**）
   ⇒ ⇒ ⇒ 冲突详情与待决问题清单见
   **`docs/PCS-NOTE-TODO-069-变更单唯一性与重发-2026-12-08.md`**。

---

## ✅ DONE —— TODO-070: `signature_matrices` **无管理面**（2026-10-26 落地，P9A-DLV-011 T3）

**落地**：6 个端点（`GET/POST /signature-matrices`、`GET/PUT
/signature-matrices/{id}`、`POST /projects/{id}/signature-matrices`、
`DELETE /projects/{id}/signature-matrices/{module}`）+ service CRUD。

**权限分层**（用户 2026-10-26 裁决）：
- 改**模板**（全局表）= **SYSTEM_ADMIN**（项目角色能改 ⇒ 别的项目在用的矩阵
  跟着变）；
- **绑定**项目 = 全局角色 ∈ {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN}
  + 项目授权（与 `_ISSUE_ROLES` 同形；项目内角色词表无序 ⇒ 不按它分级）。

**遗留**：前端没有矩阵管理页（用户裁决只做后端）；矩阵**名**未加唯一约束
⇒ 并发下可能建出两份同名模板（内容相同，无害）⇒ 见 TODO-074。

---

## ✅ DONE —— TODO-071: `project_signature_matrix_bindings` 缺 (project_id, module) 唯一约束（2026-10-26 落地）

**落地**：迁移 `p9_008`（+ ORM 同步声明）+ `SignatureMatrixService._ensure_binding`
撞约束 ⇒ **SAVEPOINT** 回滚这一段 ⇒ 重读那一行（而不是 500）。

⚠️ SAVEPOINT 而不是裸 catch：PostgreSQL 撞唯一约束会**中止整个事务** ⇒ 裸
catch 会把前面建的矩阵/交付物一起丢。

**验证**：`alembic upgrade head` 在**全新隔离 schema** 上从零跑通（CI 的
api-drift job 跑的就是全新 Postgres）+ `alembic check` 在 `pcs` 与 `pcs_test`
**各跑一次**均 exit 0（两库均到 `p9_008` head）。

**连带**：两个既有测试的 helper 依赖了「同项目同模块两行绑定」这个**非法状态**
⇒ 改成换绑/复用（与生产代码同形）。

---

## ✅ DONE —— TODO-072: `steps_json` **校验器**缺失（2026-10-26 落地，P9A-DLV-011 T3）

**落地**：`SignatureMatrixService.validate_steps` —— **写**路径的严格校验
（任一项非法 ⇒ 422 `SIGNATURE_MATRIX_INVALID`，**不部分入库**；另挡**序号
重复**）。

| | `parse_steps`（读） | `validate_steps`（写） |
|---|---|---|
| 单项坏 | 跳过 + WARNING 日志 | **422** |
| 全坏 | 422 | **422** |

读路径必须容忍**存量脏数据**；写路径必须**挡住坏配置** ⇒ 新写进来的矩阵一定
干净 ⇒ 读路径的「部分跳过」只服务存量。

---

## ✅ DONE —— TODO-073: 变更单编号**可读**（走编号模板）（2026-10-27 落地）

**原症状：** 变更单的 `doc_no` 是 `CN-{变更单自己的 32 位 uuid hex}` ⇒ 它只
保证**唯一**，但它是给用户看的编号 ⇒ 一串 32 位 hex **不可读**、不可口述、不可
检索 ⇒ 用户报「变更单 CN-3F2A…」时谁都对不上。

**落地**

- **内置变更单编号模板**（`NumberingService.get_or_create_change_notice_template`）
  ⇒ 段 = `["project_no", "-", "doc_type", "-", "seq"]` ⇒ 编号渲染成
  **`{项目号}-CHANGE_NOTICE-{序号}`**（如 `P-1A2B3C4D-CHANGE_NOTICE-1`）。
  ⚠️ **幂等**（有就用，没有才建）+ **并发安全**（靠 `template_name` 唯一约束
  兜底 ⇒ 撞约束 ⇒ SAVEPOINT + **重读赢家那一行**，与
  `signature_matrix_service._ensure_binding` 同一套写法）。
- ⚠️ **必须在建行之前取号**：`uq_deliverables_doc_no` 是**全局唯一** ⇒
  「先建行、编号后补」⇒ 同一事务里的第二张变更单两行编号都是空串 ⇒ 撞约束
  ⇒ 500 ⇒ 为此把渲染逻辑从 `_allocate_doc_no`（吃交付物行）里**抽**成
  `DeliverableService.render_doc_no(db, project_id=, template_id=, doc_type=)`
  （不依赖已存在的行）⇒ `_allocate_doc_no` 改为转调它（行为不变）。
- 变更单交付物行 ⇒ `doc_no_mode="TEMPLATE"` + `numbering_template_id` 指向模板
  ⇒ 之后**再签发版本**时 `issue` 会**重新取号**（与其它交付物同一条路）。
- **迁移 `p9_009`**：`numbering_templates.template_name` 加**全局唯一**约束
  （不唯一 ⇒ 并发下两份同名模板 ⇒ **两条独立号段** ⇒ 同一项目里出现两个
  同号的变更单 ⇒ 凭证认不出是哪一张）。
  ⇒ 两库 `pcs` / `pcs_test` 各跑一次 `alembic check` **exit 0**；全新隔离
  schema 从零 `alembic upgrade head` 通过。
- 测试（新增 `tests/services/test_change_notice_numbering.py`，4 例）：编号
  **可读**（含项目号/文档类型/序号）· 序号**递增** · 交付物行**绑了**模板 ·
  模板**幂等**（两张单 ⇒ 同一模板 ⇒ 同一号段 ⇒ 全库只有一份模板）。

**已知取舍：** 编号里含**项目号** ⇒ 项目号改了 ⇒ 历史编号**不变**（编号是
**快照**，不是实时计算）—— 与其它交付物同一口径。

**归属：** 已闭环。**关联：** TODO-069 · ADR-0008（变更单编号模板）· bug-2082。

## ✅ DONE —— TODO-074: 签署矩阵**同名同状态**不许存在两份（2026-10-27 落地）

**原症状：** `signature_matrices.matrix_name` 无唯一约束 ⇒
`SignatureMatrixService._get_or_create_builtin_matrix` 按
`(matrix_name, status='ACTIVE')` **找第一份** ⇒ **并发**下两个事务各建一份
⇒ 同名的 ACTIVE 矩阵有**两份** ⇒ 两个项目可能绑到**不同的一份** ⇒
「谁该签这一步」出现**两个答案**。

**落地**

- **应用层**（友好错误）：`SignatureMatrixService._assert_name_free` ⇒ 建矩阵 /
  改名时若**同名 + 同状态**已存在 ⇒ **409 `SIGNATURE_MATRIX_NAME_CONFLICT`**
  （不是 500）。⚠️ 应用层这一查只挡**顺序**调用；并发窗口靠下面的 DB 约束。
- **DB 约束**（并发兜底）：**迁移 `p9_010`** ⇒
  `uq_signature_matrices_name_status` = **(matrix_name, status)** 唯一。
- ⚠️ **为什么是 `(matrix_name, status)` 而不是「名字全局唯一」**：一份**已作废**
  （OBSOLETE）的同名模板不该**永久堵住**重建 ⇒ 否则作废后再也建不出同名的
  ACTIVE 模板 ⇒ 运维只能改名字 ⇒ 历史绑定里的旧名字全是死链。⇒ 应用层与
  DB 约束**同口径**（同名 + 同状态）。
- 测试（3 例）：建同名矩阵 ⇒ 409 且**只落一行** · 改名成别人已用的名字 ⇒ 409
  且**被拒的改名不许生效** · **同名但不同状态**（ACTIVE + OBSOLETE）⇒ **允许**
  （把约束的形状钉死）。

**归属：** 已闭环。**关联：** TODO-070（矩阵管理面）· bug-2083 · `p9_010`。

## ✅ DONE —— TODO-075: `change_resolved_by` 只由「关记录」那步写（2026-10-27 落地）

**原症状：** 9 态状态机的 `APPLY_CHANGE`（CHANGE_PENDING → CHANGED）就写了
`change_resolved_at` + `change_resolved_by`；而 ADR-0002 说这两个字段记的是
**变更单的关闭人**（「可追溯的关闭凭证（**谁**、为什么、凭什么关闭）」）⇒ 写它
们的是**关记录那步**（变更单 APPROVED ⇒ `close_on_approved`），不是「校核完成」
那步。

⇒ 「谁关闭了这次变更」在变更单批准**之前**就有了值（= 校核人）⇒ 最终值会被
关记录那步覆盖（= 批准人）⇒ 落到库里是对的，但**中间态**的语义是错的，且任何
读 `change_resolved_by` 的地方在变更单批准前会拿到「校核人」。

**落地**

- `state_machine.transition`：**APPLY_CHANGE 不再写** `change_resolved_at` /
  `change_resolved_by` ⇒ 只有 `ChangeNoticeService.close_on_approved`（变更单
  APPROVED ⇒ 自动关记录）写 ⇒ 字段语义与 ADR-0002 / ADR-0008 **对齐**。
- ⚠️ **连带影响**：记录在 CHANGED（= 等关闭凭证）阶段，这两个字段是**空的**
  ⇒ 任何「变更已关闭」的查询在凭证批准前**查不到**（这是**正确**的：那时
  变更确实还没关闭）。
- 测试：既有 `tests/services/test_stream_transition.py` 的断言**前提已变**
  （原来断言「APPLY_CHANGE 写这两个字段」）⇒ 改成断言它们**仍是空的**；
  新增流程级用例 `test_change_resolved_by_is_written_only_when_the_notice_is_approved`
  （APPLY_CHANGE 后为空 → 签完最后一步才写）。

**归属：** 已闭环。**关联：** ADR-0002（关闭凭证的「谁」）· ADR-0008
（APPROVED ⇒ 系统自动关记录并写 `change_resolved_by`）· TODO-069。

## ✅ DONE —— TODO-076: 工作区类型门禁覆盖 UI-SPEC §5.3 的**全部**四类操作（2026-10-27 落地）

**原症状：** 工作区门禁（`require_formal_project_workspace`）只挂在
`POST /records/{module}/{id}/change-notice` 一个端点上 ⇒ UI-SPEC §5.3 的门禁
清单里的其余三类（**提交批准 / 创建交付物 / 签署**）在 API 层**没有**对应守卫
⇒ 「后端 403 为兜底」（UI-SPEC 自己写的）落空 ⇒ **绕过前端就能做**。

### 落地

- 门禁挂到 UI-SPEC §5.3 的**全部**四类操作：

| 操作 | 端点 |
|---|---|
| 提交批准 | `POST /records/{module}/{id}/submit-approval` · `/approval-step` |
| 创建交付物 | `POST /deliverables/{id}/issue` |
| 创建变更单 | `POST /records/{module}/{id}/change-notice`（原有） |
| 签署 | `POST /deliverables/{id}/sign-step` · `/customer-approval/proxy` |

  ⇒ 非 FORMAL 工作区一律 **403 `WORKSPACE_TYPE_NOT_ALLOWED`**。
- **两条放行（fail-open）分支显式化**：本守卫在「项目不存在 / 没挂工作区」与
  「工作区行不存在」时**放行**（**有意**：历史项目没挂工作区 ⇒ 不是个人草稿区
  ⇒ 不该因缺元数据把正常操作挡掉）⇒ 现在**各有**一条测试钉住（放行是**有意
  的选择**，不是漏网；哪天有人改成 fail-closed，测试会红）。
- 测试（**新增** `tests/api/v1/test_workspace_type_guard.py`，9 例）：四个端点
  各一条 403 用例 · 两条放行分支各一条 · 门禁本体（非 FORMAL ⇒ 403 /
  FORMAL ⇒ 放行）· 反向对照。

### 顺带修：`app/api/v1/_guard.py` 抛的异常变体

`_guard.py` 此前抛的是 **core 变体** `PcsError` ⇒ 而仓里的 `except PcsError`
**多半**捕的是 **service 变体**（TODO-080 第 3 条把 service 变体做成了 core
变体的**子类** ⇒ `except service.PcsError` **捕不到** core 变体抛出的错误）⇒
⇒ 改成抛 **service 变体**（子类 ⇒ 两种 `except` 都捕得到）。
⚠️ **同类残留见 TODO-089**（全仓还有 ~20 个模块抛 core 变体）。

**归属：** 已闭环。**关联：** UI-SPEC §5.3 · bug-2085 · TODO-089。

## ✅ DONE —— TODO-077: `apply-change` 不要求 hash 变化（2026-10-26 落地）

**业务裁决（2026-10-26，用户指令「顺序解决」）**：**强制 hash 变化** ——
推翻计划 R-11 当初「不要求 hash 变化」的取舍。

**理由**：
1. ADR-0002 的 CHANGE_PENDING = 「**获准修改**、正在改+重校核」⇒
   「提交变更完成」= 有变更完成了；
2. 确实无需修改的正确动作是「**放弃变更**」（ABANDON_CHANGE → CHECKED），
   不是提交完成；
3. 不拦 ⇒ 可「发起变更 → 什么都不改 → 提交变更完成 → 变更单签完」⇒ 一条
   **没有实质变更**的记录被关掉，而变更单里写着「管径修正」⇒ 凭证说的不是
   事实（ADR-0002「防止无声修改」被架空）。

**落地**：
- `StateMachineService._assert_change_modified`：**APPLY_CHANGE 的业务前置**
  （与角色/状态校验同层 ⇒ 任何调用方都躲不掉）—— 判据 = 记录当前
  `record_hash` vs **最新 ACTIVE 的 BEFORE_CHANGE 快照**哈希 ⇒ 相同 ⇒ 抛
  `NoModification`。放在**迁移之前** ⇒ 被拒时一行都没写。
- 端点映射：⇒ **409 `CHANGE_NO_MODIFICATION`**（并提示「若确实无需修改，请改用
  「放弃变更」」）。不映射会落到 500 兜底 —— 而这是用户「忘了改数据」的
  **正常结果**，不是系统故障。
- ⚠️ **两种「无从判断」⇒ 放行**：记录**没有** `record_hash` 列、或哈希是**空串**
  （物流 streams 的 `record_hash` 恒为 "" ⇒ 没有可比的东西）⇒ 不因缺元数据把
  正常操作挡掉。
- 测试（RED→GREEN）：`test_apply_change_requires_an_actual_modification`
  （没改 ⇒ 409 且状态不变）+ `test_apply_change_allows_a_modified_record`
  （改过 ⇒ 200）。

**⚠️ 已知代价**：「重新校核后确认无需修改」的场景现在会被 409 挡住（可改用
「放弃变更」）—— 这是**有意的**：那条路会留下「变更完成」的假凭证。

**关联：** ADR-0002 · 计划 R-11′（推翻 R-11）· TODO-078 · TODO-087。

## ✅ DONE —— TODO-078: 变更单只绑**一条**记录（多记录变更未支持）（2026-10-26 落地）

**落地**：
- 建单请求体加 **`record_ids: list[uuid] | None`** = 本次变更影响的**全部**记录
  —— **必须包含**路径里的 `{record_id}`（否则 422
  `CHANGE_NOTICE_RECORD_SET_INVALID`）；不给 = 只有路径那条（**向后兼容**）。
- `deliverable_record_bindings` **每条记录一行** ⇒ 关闭时**批量**关
  （`close_on_approved` 逐条关，任一条不合格 ⇒ **整批失败**（事务回滚 ⇒ 一条
  都不关）—— 半关半不关 = 一张单关了两条而另一条还开着）。
- ⚠️ 「重复绑定」判重改按 **binding** 找（不再按 `scope_value`）：多记录变更单
  的 scope 只标识**主记录** ⇒ 次要记录在 scope 里查不到 ⇒ 必须按 binding 查。
- ⚠️ 「未关闭」= 交付物**不是** `APPROVED`（已批准的那张**已经关过记录**了 ⇒
  不该再挡住新变更单）。
- 返回值**向后兼容**（单记录时与旧版逐字一致）+ 新增 `closed_records`（全部）。
- 测试（3 例）：`test_change_notice_can_bind_multiple_records`（两行 binding ⇒
  签完两条都回 CHECKED）· `test_change_notice_record_set_must_contain_the_path_record`
  （集合不含路径记录 ⇒ 422）· `test_a_record_cannot_be_in_two_open_change_notices`
  （一条记录不能同时在两张**未关闭**的变更单里 ⇒ 409）。

**⚠️ 契约影响**：`ChangeNoticeRequest` 加 `record_ids` 字段 ⇒ OpenAPI
**schemas 数不变**（346→347 是上一批的 `ChangeActionRequest`；本批只加**字段**）、
paths 246 不变 ⇒ `openapi.json` / baseline / 前端 snapshot + `api.d.ts`
**已重新生成并滚 baseline**；裸字段仍 **71**。

**关联：** TODO-069（「一条记录一张变更单」规则已随本条调整为「同时只在**一张
未关闭**的变更单里」）· ADR-0002 · TODO-077。

## ✅ DONE —— TODO-079: 矩阵管理面**没有前端**（2026-10-26 落地）

**落地**（P9A-DLV-011 收尾批）：
- 新页 `src/pages/deliverables/SignatureMatrixPage.tsx`（路由
  `/deliverables/signature-matrices`，菜单「交付物 → 签署矩阵」）：
  矩阵列表（名称 / 模块 / 文档类型 / 版本目的 / 状态 / **签署步骤序列**）+
  新建 / 编辑（**动态步骤编辑器**：序号 / 签署角色 / 必签 / 可自校 / 可跳过）+
  **绑定到当前项目**（项目 × 模块 → 矩阵）+ 解绑。
- API 客户端 `src/api/signatureMatrices.ts`（类型**全部**取生成的 OpenAPI 类型）。
- MSW handlers `src/mocks/signatureMatrices.ts`（**有状态**：建/改/绑/解绑真的改
  内存态 ⇒ 人工验收能看出变化）。
- 测试：`tests/api/signature_matrices_api.test.ts`（请求契约 5 例）+
  `tests/pages/deliverables/signature_matrix_page.test.tsx`（渲染 / 步骤显示 /
  错误条 3 例）。

**为什么现在做**：用户 2026-10-26 裁决「只有项目负责人能绑」⇒ 绑定成了**治理
动作** ⇒ 没有界面就等于「只有 curl 能治理」⇒ 本批补上。

## ✅ DONE —— TODO-080: P9A-DLV-007 评审的 **3 条 deferred minor**（2026-10-26 全部落地）

| # | 事项 | 落地 |
|---|---|---|
| 1 | 「同记录已有变更单 ⇒ 409」**不区分已取消** | ✅ **补上取消路径**（见下）+ 判重口径改为「**开着** = DRAFT / PENDING」（已 APPROVED / 已 OBSOLETE 都**不挡**新单）⇒ `_find_open_notice_for_record` 与 `refresh_open_bindings` **同一口径** |
| 2 | approve 用例用假 Session ⇒ **零覆盖** | ✅ **删掉**已弃用的 `approve_change_notice`（它**连记录都不关** ⇒ 用了它记录永远停在 CHANGED）+ 连带删掉**死代码** `_apply_record_resolution` ⇒ 该文件**再无假 Session**（`_FakeSession` + 假模型全删）⇒ 真覆盖搬到新文件 `tests/services/test_change_notice_close_real_db.py`（4 例，真库） |
| 3 | 两个 `PcsError` 变体互捕不到 | ✅ service 变体**继承** core 变体（`app/services/exceptions.py::PcsError(CorePcsError)`）⇒ `except core.PcsError` **两个都捕得到**；⚠️ 为此把 `app/core/errors.py` 里对 service 变体的 import 改成**惰性**（否则 core → services → core 成环 ⇒ 启动即 ImportError） |

### 顺带落地：**取消路径**（用户指令里点名的「变更单没有取消路径」）

- 新端点 `POST /records/{module}/{record_id}/change-notice/cancel`（理由必填）⇒
  变更单 `sign_status = OBSOLETE`（交付物 4 态里**已有**这一态 ⇒ **不需要迁移**）
  + 审计 `CHANGE_NOTICE_CANCELLED` + 观测 FAILED（与签署被退回同口径）。
- ⚠️ **记录不动**（保持 CHANGED）：作废的是「单据」，不是「校核结论」⇒ 顺手把
  记录关成 CHECKED = **绕过 3 级校审** ⇒ 不做。
- ⇒ 作废后该记录**可以另起一张**（作废的单不挡新单）。
- ⚠️ **前端没有「作废变更单」按钮** —— 本批只做后端能力（端点 + 语义 + 观测）。
  ⇒ 前端接线属 **TODO-083 的后续**（变更单前端入口那批已闭环 ⇒ 这里补一个按钮
  即可：结果记录行 → 变更动作区加「作废变更单」）。
- ⚠️ 为此 **`doc_no` 与 `scope_value` 改为按「变更单自己的 uuid」派生**
  （原先按记录派生 ⇒ 同一记录的第二张单会撞 `uq_deliverables_doc_no` /
  `uq_deliverables_scope` ⇒ 未捕获的 IntegrityError 500）；scope 仍**以记录身份
  开头**（`CHANGE_NOTICE:{表名}:{记录ID}:{单号后缀}` ⇒ 与 binding 一致，由守卫
  测试钉住）。

### 顺带落地：**真实路径的通知**（原先真实路径**不通知任何人**）

审批通过的通知逻辑原先在**已弃用**的 `approve_change_notice` 里 ⇒ 真实路径
（`sign_step` → `close_on_approved`）**从不通知** ⇒ 用户不知道「变更被批准了」。
⇒ 随该方法删除，通知**迁到** `close_on_approved`（通知行**同一事务**写，推送由
`sign_step` 在 commit **之后**做 —— 与 `_notify_sign_outcome` 同一批推）。

**归属：** 已闭环。**关联：** P9A-DLV-007 评审 ledger
`.superpowers/sdd/PCS-PLAN-P9A-DLV-007-签署矩阵与变更单观测/progress.md`。

## ✅ DONE —— TODO-081: `approve_change_notice` 是**绕过矩阵的第二条关闭路径**（2026-10-26 落地）

**落地**：**选项① —— 删掉** `ChangeNoticeService.approve_change_notice`
（连带删掉**死代码** `_apply_record_resolution` —— `approve_change_notice`
其实**连记录都不关**（`record_transition` 恒为 None）⇒ 用了它，记录**永远
停在 CHANGED**）。

⇒ 现在**唯一**的关闭路径 = 签署流程的终点（`sign_step` 最后一步 ⇒
`close_on_approved`）⇒ 矩阵**不可能**被绕过（bug-2058 的根因消除）。
审批通过的通知逻辑**一并迁到**这条真实路径（原先真实路径**不通知任何人**）。

**测试**：该文件**再无假 Session** ⇒ 真覆盖搬到
`tests/services/test_change_notice_close_real_db.py`（4 例，真库）+
`tests/api/v1/test_change_notice_api.py`（端到端）。

**归属：** 已闭环。**关联：** bug-2058 · TODO-080。

## ✅ DONE —— TODO-088: 6 条约束按 **schema** 补齐（2026-10-27 落地）

**原症状：** 在**隔离 schema**（`options=-csearch_path=<schema>`）上从零跑
`alembic upgrade head` ⇒ 建出来的 schema **缺** 6 条 ORM 声明的约束
（`ck_streams_phase` / `ck_streams_data_mode` / `ck_streams_source_type` /
`uq_report_definitions_project_name` / `uq_report_styles_scope_version` /
`future_dated_forbidden_chk`）⇒ 那个 schema 上的 `alembic check` 报 6 条
**假漂移**（`add_constraint`：ORM 要、DB 没有）。

**根因：** `p8_001` / `p8_008` / `p8_009` / `p8_011` 里那几条约束的**幂等检查**
写的是 `SELECT 1 FROM pg_constraint WHERE conname = '<名字>'` ⇒ **只按名字查，
不分 schema** ⇒ 而 `pg_constraint` 是**每库**不是**每 schema** ⇒ 同一个库里
**别的 schema**（例如 `public`）已有同名列 ⇒ **跳过建约束** ⇒ ⇒ 本 schema
永远拿不到。

⚠️ **两类后果**：①隔离 schema 验证 ⇒ 6 条**假漂移**（真·全新**数据库**没有
别的 schema ⇒ 约束**会**建出来 ⇒ CI 不受影响）；②**任何「按 schema 部署」的库**
（多租户 / 影子 schema）⇒ 约束**根本没装** ⇒ DB 层的安全网缺失。

**落地**

- **迁移 `p9_011`**（**不改历史** —— 改已应用的迁移会让「重放」得到不同结果）：
  判据改成 `connamespace = current_schema()::regnamespace` ⇒ **当前 schema**
  里没有就补上、有就跳过（幂等）⇒ 已有的 schema（`pcs` / `pcs_test`）**全部
  跳过**；缺约束的 schema **补上**。
- ⚠️ 三条 `ck_streams_*` 的取值**直接引用 ORM 枚举**（`app/models/enums.py` 是
  唯一来源）⇒ 不会与契约漂移（硬编码一份就是 bug-187~191 那一族）。
- **验证**：全新隔离 schema 从零 `alembic upgrade head` ⇒ **p9_011 (head)** ⇒
  6 条约束**全部在** ⇒ `alembic check` **exit 0**（此前 exit 255 + 6 条假漂移）；
  两库 `pcs` / `pcs_test` 各跑一次 `alembic check` ⇒ **exit 0**（`current` 均
  `p9_011` = head）。

## ✅ TODO-099: 后端单测全跑内存 SQLite，PG 语义无自动化车道（2026-11-03 关闭 · `b127495`）

**What:** CLAUDE.md 已记载的「漂移盲区」：迁移/方言相关缺陷在 SQLite 上不红。
本批已补两条 **skipif 有 PG 才跑**的引擎级测试（p9_013 真跑 + 降级环），但那是
逐案补的，不是车道。**Pre-existing**（评审 testing 登记）。

**Fix 方向:** 起一条 PG-backed pytest lane（CI service 容器 + `TEST_DATABASE_URL`），
- **落地**: `pcs-backend/scripts/pytest_pg.sh` —— **唯一入口**，fail-closed 三道闸：
  ① PG 实例未起 ⇒ 直接 exit 1（不静默跳过）；② 收集到 **0** 个 `pg` 用例 ⇒ exit 1
  （绿灯**证明不了**它们跑过）；③ 输出里没有 `N passed` ⇒ exit 1（skip 不算过）。
  配套：`docker-compose.yml` 的 `postgres-pgtest` 服务（`profiles: ["pg"]`，端口 5433，
  ⚠️ 数据卷挂 `/var/lib/postgresql` —— PG-18 镜像拒绝 `/var/lib/postgresql/data`）；
  `pyproject.toml` 注册 `pg` marker；4 个引擎级用例挂上 `@pytest.mark.pg`。
- **验证**: 车道 exit 0 + **4 passed**（本批末复跑同）；`tests/scripts/test_pytest_pg_gate.py`
  4 条（脚本存在且可执行 / PG 未起时失败 / 0 收集时失败 / 脚本里恰好 2 处 `uv run pytest`
  且含字面量 `pytest -m pg`）。
- ⚠️ **未覆盖**: CI **不**跑这条车道（单人开发裁决，见记忆「CI/CD 不做」）⇒ 车道是
  **本地**闸门，需人工执行。
把 `tests/alembic/` 的 skipif 测试与「双并发」类用例挂上去。

⚠️ **2026-11-02 补充（P9B-2F）**：P9B-2R 的行锁保证已由**方言级**断言钉住
（`test_locking_select_emits_for_update_on_postgres` = PG 方言编译出的 SQL
里含 `FOR UPDATE`）+ **接线**断言钉住（`test_write_paths_request_row_lock`）
⇒ 「删掉行锁必红」已是**实测**结论。但 **PG 上的实际并发结果**（一胜一拒、
审计不重不漏）**仍无自动化覆盖** ⇒ 本条（PG 车道）仍然是那条路的唯一解。

✅ **2026-11-02 已落地（P9B-3 · T0）**：本地 PG 车道已建 ——
`pcs-backend/scripts/pytest_pg.sh`（**唯一**入口，fail-closed 三约束：
PG 没起 / 收集到 0 个 PG 测试 / 全 skip ⇒ 三种情况都非零退出）+
`docker-compose.yml` 的 `pg` profile（独立实例 `postgres-pgtest`，库 `pcs_pgtest`，
端口 5433）+ `pg` pytest marker。
⚠️ 决策修正：委员会原议的「CI service 容器」**不做**（沿用「CI/CD 流水线不做」
的既有裁决）⇒ 车道是**本地**的，发布前由人手动跑 ⇒ 见 CLAUDE.md §「发布前检查（必做）」。

⚠️ **复审触发（2026-11-02 委员会）**：若未来 **2–3 个发布周期内**出现至少一次
「PG-specific bug 因为没跑 `scripts/pytest_pg.sh` 而在发布后暴露」⇒
2026-08-29 的「CI/CD 流水线不做」裁决**必须被重新提出**（不是被绕过），
依据是「自己记得跑」这个前提被证伪 N 次。

## ✅ TODO-101: `StateBadge` 的 DELIVERABLE 强调词表是**记录侧 9 态** ⇒ 交付物半透明（2026-11-03 关闭 · `51657ac`）

**What:** `pcs-frontend/src/components/common/StateBadge.tsx` 的
`MODULE_ACTIVATED.DELIVERABLE` 装的是 **9 态记录词表**
（DRAFT/IN_APPROVAL/CHECKED/...）⇒ 交付物自己的 4 态里 **`PENDING` 与
`APPROVED` 不在集合里** ⇒ 这两个状态渲染成 **opacity 0.4**（半透明），
看起来像「过期/不可用」，而真相是「待审 / 已批准」。

**Why:** 该文件头明确写「`MODULE_ACTIVATED` **只**决定 opacity，从不做有效性
检查」⇒ 半透明**不是**错误信号，但交付物用错了词表 ⇒ 用户会把「待审」读成
「过期」。**Pre-existing**（本批之前就在），但 P9B-2R 新引入的
`DeliverableSignStatus`（4 态）把这个分叉**显形**了。

**Fix 方向:** `DELIVERABLE` 的强调集改成它自己的 4 态
（`DRAFT/PENDING/APPROVED/OBSOLETE`）；改前先确认「已作废的交付物」该全透明
还是半透明（产品裁决），再配一条渲染测试。

**依据:** `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §Pre-existing
- **落地**: `MODULE_ACTIVATED.DELIVERABLE` 改成**它自己的 4 态**
  （`DRAFT/PENDING/APPROVED/OBSOLETE`，契约派生 `DeliverableSignStatus`）⇒
  「待审 / 已批准」不再渲染成半透明（读成「过期」）。
- **验证**: `DELIVERABLE_FOUR_STATE` 数组 + **编译期双向断言**（少一个 ⇒ 后端真值落进
  「未知状态」兜底；多一个 ⇒ 契约里不存在的态被当成合法的）；渲染断言补上
  （`DeliverableProgressPage` 改用 `<StateBadge module="DELIVERABLE">` —— 不传 module
  的话强调修复是**空转**的）。
（maintainability 登记）。

## ✅ TODO-102: `POST /projects` 的 `IntegrityError → 409 PROJECT_NO_CONFLICT` 映射**过宽**（2026-11-03 关闭 · `909bc3a`）

**What:** `pcs-backend/app/api/v1/projects.py` 里项目 INSERT 捕获**任何**
`IntegrityError` ⇒ 一律报 409「项目编号已存在」。真正的约束只有
`project_no` 全局唯一，但**别的**约束违约（NOT NULL / FK / CHECK）也会被
说成「编号重复」⇒ 用户照着提示去换编号，换了还是错。

**Why:** 错误消息把「唯一的已知原因」说成了「唯一的原因」。**Pre-existing**
（P9B-2R 引入 409 时带的）。

**Fix 方向:** 只在约束名/列名命中 `project_no` 的唯一约束时映射 409，其余
`IntegrityError` 重新抛出（⇒ 500 + 服务端日志留详情）。

**依据:** `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §R5 与
- **落地**: `app/api/v1/projects.py` 新增 `_is_project_no_unique_violation(exc)` ——
  只在**约束名**命中 `uq_projects_project_no`（或消息里同时含 UNIQUE + project_no）时
  映射 409；**其余 `IntegrityError` 重新抛出**（⇒ 500 + 服务端日志留详情）。
- **验证**: 新测试用**真实 SQLite 触发器**制造「别的约束违约」（NOT NULL / CHECK）
  ⇒ 断言 **500 INTERNAL_ERROR**（**不是** 409）⇒ 「用户照着提示换编号，换了还是错」
  的那条路径被钉死。
§Residual risks。

## ✅ TODO-103: `schema_compact_orm.md` 是 **53 表快照**（ORM 现有 107 张）（2026-11-03 关闭 · `0a0efd5`/`b948044`/`72f20be`）

**What:** `pcs-backend/docs/schema_compact_orm.md` 头部写「表数量：53」，生成
于 2026-09-02 ⇒ ORM 现有 **107** 张表，文件里**缺 54 张**（含 4 张记录表
`relief_results` / `column_sizing` / `mixer_results` /
`thermosiphon_circulation_results`）⇒ 它**不能**当完整的 ORM 参考用。

**Why:** 该文件被当成「照这张表手写 SQL」的依据 ⇒ 缺表 = 照着查不到的表去
写 SQL。本批（P9B-2F #10）已把 16 张在表内的记录表补上快照列，并在表头**如实
标注**了它是快照 —— 但**重新生成**（107 表）本身没人排期。

**Fix 方向:** 写一个生成脚本（从 `SA_Base.metadata` 导出，格式沿用现有
`col|type!` 风格）⇒ 每次改 mixin 后重跑 ⇒ 文件变成**派生**产物而不是手工
维护物。

**依据:** `docs/ce-code-review/20261102-004658-08a55f5c/report.md` #10。
- **落地**: `pcs-backend/scripts/gen_compact_orm.py` —— 从 `SA_Base.metadata`
  **重新生成** `docs/schema_compact_orm.md` ⇒ 文件变成**派生**产物而不是手工维护物
  （改 mixin 后重跑即可）。格式沿用既有 `col|type!` 风格 + PK/FK 后缀 + `[UNIQUE: …]`。
- **验证**: `tests/scripts/test_gen_compact_orm.py` 5 条 —— 覆盖**每一张** ORM 表 /
  提交态文件与重新生成的结果**一致**（忽略「生成时间」行）/ 格式标记 / 每张表恰好
  出现在一个章节。
- ⚠️ 踩坑记录：`table.constraints` 是 **set** ⇒ 迭代顺序不确定 ⇒ 生成物会漂 ⇒
  `[UNIQUE: …]` 按**约束名排序**输出。

## ✅ DONE —— TODO-089: 两个 `PcsError` 变体**合并成一个类**（2026-10-27 落地）

**原症状：** TODO-080 第 3 条只把 service 变体做成了 core 变体的**子类**
⇒ `except core.PcsError` 两个都捕得到 ✔，但**反方向不成立**：
`except service.PcsError` **捕不到** core 变体抛出的错误 ⇒ 全仓 **55** 处
`except PcsError` 都是**潜在漏网** ⇒ 业务错误（404/409/422）**静默变成 500**
（bug-2079 同一族，方向相反）。

**落地：两个类 → 一个类（别名）**

- `app/core/errors.py::PcsError` 现在**同时**吃**两种**调用风格：
  - **service 风格** `PcsError("消息", code="X", status=404, details={...})`
    ⇒ 缺省 `code=PCS_ERROR` / `status=422`；
  - **core 风格** `PcsError("CODE", "消息", 404, {...})` 或
    `PcsError(code="X", message="消息")` ⇒ 缺省 `status=400`（历史 core 变体）。
  - **status 缺省优先级**：显式传入 → **子类自己声明的** `status` 类属性
    （`WorkspaceNotFoundError` → 404 …）→ core 风格 400 / service 风格 422。
  - `details` 与 `detail` 是**同一份数据的两个名字**（`details` 是 service 变体
    的历史字段名）。
- `app/services/exceptions.py::PcsError` 现在是**同一个类的别名**
  （`PcsError = CorePcsError`）⇒ `except` 哪一个 import 都**捕得到全部**
  ⇒ 30 多个 service 子类（`PreconditionViolation` / `Psv*` / `Workspace*` …）
  **原地继承**，各自的 `code` / `status` 类属性**保持不变**。
- 全局异常处理器**从 2 个减到 1 个**（`_service_pcs` 删除）⇒ core / service
  两种抛出方走**同一条**渲染路径 ⇒ 响应信封必然一致。
  ⚠️ 副作用（**是修复不是回归**）：service 抛出的 401/403 现在**也**走
  RBAC 审计 + per-IP 限流（此前它们绕过这条路径 ⇒ 授权拒绝**没留痕**）。
- **测试**（**新增** `tests/core/test_pcs_error_unified.py`，13 例）：两个名字
  是同一个类（RF-1/RF-2）· 两种风格的缺省值（RF-3/RF-4）· 子类的
  `code`/`status` 不被合并覆盖（RF-5/RF-6）· `str(exc)` 仍是 message。

**归属：** 已闭环。**关联：** bug-2079（TODO-080 第 3 条）· bug-2085。

## ✅ DONE —— TODO-082: 两道「已对外生效」的门换成**真实可判定**的条件（2026-10-27 落地）

**原症状：** `records.locked_by_deliverable` 全仓**只被读，从未被写 True** ⇒

- `record_cancellation_service` 的「已绑定记录（`locked_by_deliverable=True`）
  必须先建 `change_type=RECORD_CANCELLATION` 的变更单才能作废」⇒ **不存在**；
- `reversal_approval_service` 的「已对外生效的记录只能走 `CHANGE_REVERSAL`」
  ⇒ **不存在**。

⇒ 任何记录都能被**直接弃用**、被**直接撤销** ⇒ 「作废/撤销都要有凭证」这条
业务约束**事实上不存在**。

**业务裁决（2026-10-27，用户选「换成真实可判定的条件」）**

**落地**

- 新增 `DeliverableService.is_record_effectively_published(db, record_type=,
  record_id=)` ⇒ 「记录有没有被一张 **APPROVED** 的交付物绑定」
  （`deliverable_record_bindings` ⋈ `deliverable_versions` ⋈ `deliverables`）。
  ⚠️ **判「APPROVED」而不是「有绑定」**：一张**还没签完**的变更单也绑了记录
  ⇒ 用「有绑定」当门禁 ⇒ 用户在变更单还没批准时就被挡住 ⇒ 流程走不动。
- 两道门改用该判据：
  - `RecordCancellationService.obsolete`（直接弃用）⇒ 已对外生效 ⇒ **409
    `RECORD_BOUND_USE_CHANGE_NOTICE`**（必须先建 RECORD_CANCELLATION 变更单）；
  - `ReversalApprovalService.request_reversal` ⇒ 已对外生效 ⇒ **409
    `REVERSAL_LOCKED_USE_CHANGE_REVERSAL`**（只能走 CHANGE_REVERSAL 反向变更）。
- ⚠️ `bound_obsolete_via_deliverable`（走变更单弃用的入口）改判「**这张**
  交付物**绑了**这条记录」（`is_record_bound_to_deliverable`）—— **不能**判
  「已批准」：本方法由变更单 APPROVED 流程调用 ⇒ 那一刻这张单**还没**批完 ⇒
  判「已批准」会把这条路径**永远堵死**。
- 测试（**新增** `tests/services/test_record_publication_gate.py`，5 例）：已批准
  ⇒ 两道门都拒（409）· 没绑定 / 还没批准 ⇒ **放行**（门不误伤）· 被拒后状态
  不变。⚠️ 既有**假 Session** 用例 `test_request_reversal_rejects_locked_by_deliverable`
  的前提（那个标志）已消失 ⇒ 删除 ⇒ 真库用例取代它。

**⚠️ 已知代价（用户裁决时已告知）**：一张变更单**批准**后，该记录就「已对外
生效」⇒ 之后**普通撤销**（request-reversal）会被拒 ⇒ 只能走 **CHANGE_REVERSAL
反向变更单**。

**✅ 已知代价的「逃生口」已钉住（2026-10-27）**：代价不能只是「告知」——
必须证明**替代路径真的通**（否则代价 = 死路）。新增
`tests/services/test_change_reversal_escape_hatch.py`（1 例，**端到端**）：
记录被 APPROVED 的交付物绑定（已对外生效）⇒ ①普通撤销被拒（409
`REVERSAL_LOCKED_USE_CHANGE_REVERSAL`，**消息点名** `CHANGE_REVERSAL`）·
②直接弃用被拒（409 `RECORD_BOUND_USE_CHANGE_NOTICE`，**消息点名**
`RECORD_CANCELLATION`）· ③**CHANGE_REVERSAL 反向变更单建得出来**（不撞
409/422）· ④签完 ⇒ 记录回 `CHECKED`。
⚠️ 顺带查清的一件事：`close_on_approved` **只关记录**，**不**把单推成
APPROVED（那是 `sign_step` 的动作）⇒ 「已对外生效」的真相仍是
`deliverables.sign_status == APPROVED` ⇒ TODO-090 的标记也照这个判据写。

**✅ 业务裁决（用户 2026-10-27）**：**「已对外生效（CHECKED）的记录**直接**建不了
CHANGE_REVERSAL 单」是**正确的**，不是缺陷** ⇒ ①`create_change_notice` 继续要求
记录处于 **CHANGED**（不许为已发布记录开反向单）；②「撤回一次已发布的内容」的正
确路径 = **先发起一次变更**（把数据改回原值）⇒ 记录进 CHANGED ⇒ 再开
**CHANGE_REVERSAL** 反向变更单走正常的 3 级矩阵 ⇒ **反转本身就是一次变更**；
③**别**为此加「允许对 CHECKED 记录开反向单」的特例 —— 那等于给已发布记录开一条
**绕过 3 级校审**的后门（与 TODO-078 记录的「作废不关记录」是同一条原则：
**单据的效力只能来自它自己的审批**）。

**遗留（TODO-090，已闭环 ⇒ 见下条）**：`locked_by_deliverable` 列 ⇒ 选**写成
审计标记**（不删列）。

**顺带修（bug-2088）**：迁移假用例时发现，记录弃用的**审计 `resource_id`** 用
的是 `getattr(rec, "record_id", "")` ⇒ 而各表的**主键列名不同** ⇒ 在别的表上
**恒为空串** ⇒ **审计链断**（查不到是哪条记录被弃用）⇒ 改用**调用方传入的
主键**。⚠️ 与 bug-2081 **同族**（同一个错：拿「列名可能不同的属性」当主键）。

**归属：** 已闭环。**关联：** TODO-069 · TODO-078 · ADR-0009 · bug-2086 ·
TODO-090。

## ✅ DONE —— TODO-083: 变更单闭环**没有前端入口**（2026-10-26 落地）

**落地**（P9A-DLV-011 收尾批）：
- 结果记录页（P9B-1 的 `ResultListPage`）每行新增**变更动作**
  `src/pages/results/ChangeNoticeAction.tsx`：**按 `sign_status` 只给一个按钮**
  —— CHECKED → 「变更申请」（initiate-change）/ CHANGE_PENDING → 「提交变更完成」
  （apply-change）/ CHANGED → 「创建变更单」（change-notice）⇒ 三个端点是**一条
  状态机**，同时显示三个按钮 = 让用户去撞 409。
- 建变更单的弹窗带**变更类型**（7 值 + 中文标签）+ 变更原因。
- 成功后**就地更新行状态**（不重拉列表）⇒ 按钮不会停在旧状态让人连点两次。
- API 客户端 `src/api/changeNotices.ts` + MSW handlers
  `src/mocks/changeNotices.ts`（**状态机真的走**：状态不对 ⇒ 409）。
- 测试：`tests/api/change_notices_api.test.ts`（3 例）+
  `tests/pages/results/change_notice_action.test.tsx`（4 例）。

⚠️ **顺带更正 UI-SPEC §6.3 的登记**：本批第一次登记写成「『变更申请』按钮应挂到
CHANGED 态」—— **错了**（把「变更申请 = 建变更单」搞混）。真相：UI-SPEC 表的
三个按钮与后端三个端点**一一对应**（「关闭凭证」= 建变更单）⇒ **表不用改**，
只有措辞（「提交变更批准」→ 前端用「提交变更完成」）登记待修订。

**关联：** TODO-079 · TODO-068 · UI-SPEC §6.3。

## ✅ DONE —— TODO-084: P9A-DLV-011 评审的 **5 条 deferred minor**（2026-10-26 全部落地）

| # | 事项 | 落地 |
|---|---|---|
| 1 | 变更单响应里的 `sign_status` 是**硬编码**的 `PENDING` | ✅ service 从交付物**行**读出真值并返回，端点用它（`sign_status=result["sign_status"]`）⇒ 端点**不再**自己编一个常量。测试用 monkeypatch 制造「版本行建了但没推进」⇒ 响应必须说 DRAFT |
| 2 | service 层**不校验** `project_id` 与记录所属项目一致 | ✅ `create_change_notice` 自查：`record.project_id != project_id` ⇒ 422 `CHANGE_NOTICE_PROJECT_MISMATCH`，**且一行都不写**（真库用例 `tests/services/test_change_notice_project_guard.py`） |
| 3 | 矩阵**全部非法**时待办**静默消失**且**一条日志都没有** | ✅ `todo_service` 加 `logger` + `except PcsError` 分支记 **error**（带 deliverable_id / matrix_id / code）⇒ 「这个交付物没人能签」不再不可见。断言加在既有用例 `test_todo_skips_matrix_with_all_invalid_steps` 上（caplog） |
| 4 | ~~ADR-0002 与 ADR-0008 在「驳回」上矛盾~~ | ✅ **已裁决**（上一轮）：ADR-0008 管辖；两份 ADR 加修订记录；「重改」路径由 `test_rejected_notice_can_be_reworked_via_reversal` 钉住 |
| 5 | `initiate-change` / `apply-change` 复用 `ObsoleteRequest` | ✅ 新增 **`ChangeActionRequest`**（字段与约束**与 `ObsoleteRequest` 完全相同** ⇒ **纯改名**，请求体形状/校验/行为零变化），三个变更动作端点（initiate / apply / abandon）改用它；`obsolete` 端点**仍用** `ObsoleteRequest`。契约测试 `tests/architecture/test_change_request_schema.py` 钉住（**含反向对照**） |

**契约影响**：OpenAPI **346 → 347 schemas**（+1 = `ChangeActionRequest`），
paths 不变（246）⇒ `openapi.json` / `openapi-baseline.json` /
前端 `openapi.snapshot.json` + `src/types/api.d.ts` **已重新生成并滚动 baseline**；
裸字段仍 **71**（未上涨）。

**验收**：后端 `pytest -q`（见提交信息）· 前端 typecheck / lint exit 0、
`vitest run` **835 passed / 90 files / 0 failed**（类型重新生成后无回归）·
G-08 契约门禁 4 阶段 exit 0。

**关联：** 评审 ledger `.superpowers/sdd/PCS-PLAN-P9A-DLV-011-变更单闭环与签署矩阵管理面/progress.md`
的「Deferred minors」段。

## ✅ DONE —— TODO-090: `locked_by_deliverable` 列**写成审计标记**（2026-10-27 落地）

**原症状：** TODO-082 把两道「已对外生效」的门换成**真实可判定**的条件
⇒ 该列**既没有写入方**、**也不再是门禁** ⇒ 记录读端（`GET /records/{module}`）
把它**原样上报**（恒为 False）⇒ 前端拿到的是一个**永远为假的字段**。

**裁决：写它（不删列）** —— 选项①（审计标记）。

**落地**

- `ChangeNoticeService.close_on_approved`（变更单**签完** ⇒ 关记录那步）在关
  记录时写 `record.locked_by_deliverable = True`。
  ⚠️ **判据与门禁完全一致**：只有当**这张单已经 APPROVED**（真实路径 =
  `sign_step` 签完最后一步 ⇒ 先把单推成 APPROVED ⇒ 再调本方法）才写 True
  ⇒ 列与 `is_record_effectively_published` 判的是**同一个事实** ⇒
  **不会分叉**（单子还 PENDING ⇒ 不写 ⇒ 列说「没生效」而门禁也说「没生效」）。
  ⚠️ APPROVED 是**终态**（作废只认 DRAFT/PENDING 的单）⇒ 写 True 之后
  **不会**回退 ⇒ 列**不会**变成「陈旧的 True」。
- 门禁**仍然**走 `is_record_effectively_published`（**不拿这一列当判据**）——
  列是**派生标记**，查询才是**真相** ⇒ 直接改 DB 改不动门禁。
- 列注释改成「已被 APPROVED 的交付物绑定（=已对外生效）；变更单批准时写
  True」（`app/models/mixins.py`）；数据字典 `PCS-DICT-ALL-003 V3.6` 同步。
- **测试**（`tests/services/test_change_notice_close_real_db.py`）：单子
  APPROVED ⇒ 写 True；单子还 PENDING ⇒ **不**写（列与门禁一致）。

**归属：** 已闭环。**关联：** TODO-082 · ADR-0009 · 数据字典 V3.6。

## ✅ DONE —— TODO-085: 矩阵修改的**申请 + 双审** —— 本项目**不做**（业务裁决，2026-10-27）

**原症状：** `spec/校审层级可配置化增补规格说明书.md` §2.3 写明：「项目进行中：
修改签署矩阵需**项目负责人提出申请，审核+审定双重审批**」。本仓只落了
**「只有项目负责人能绑」这一层**（用户 2026-10-26 裁决），没有「申请 → 审核
→ 审定」的流程。

**业务裁决（2026-10-27，用户选「本项目不做双审」）**

**理由**：§2.3 那条规则针对的是**「项目级覆写」**（项目自己一份矩阵**内容**），
而 PCS **没有这个对象** —— 矩阵内容只有**一份全局的**
（`signature_matrices`），项目只能**选**哪一份（`project_signature_matrix_bindings`）
⇒ **该规则当前没有适用对象** ⇒ 实现「申请 + 双审」= 为一个不存在的场景造流程
⇒ 流程成本 > 收益。

**现行口径（写进 SPEC V1.2 §2.3 注记 + 版本历史）**

| 操作 | 谁 | 生效范围 |
|---|---|---|
| 改矩阵**内容**（步骤） | SYSTEM_ADMIN（全局模板） | 所有用它的项目 |
| 改项目**用哪一份** | 项目负责人（`PROJECT_LEAD`） | 本项目 |

⚠️ **将来若引入「项目级覆写」** ⇒ **必须**同时实现申请 + 双审 —— 否则
「全局模板改了 ⇒ 所有项目跟着变」这个天然闸门在覆写场景下会**失去**。

### 顺带闭环：**前端「作废变更单」入口**（本批最后一项）

- **后端新增读口** `GET /records/{module}/{id}/change-notice` ⇒ 返回该记录当前
  **开着**的变更单摘要（`has_open_notice` + 单号 / 交付物 / 版本）。
  ⚠️ **没有**用 404 表达「没有」⇒ `has_open_notice=false` + 其余字段为 null
  （404 是「资源不存在」，拿它当控制流会让前端到处 try/catch）。
- **前端**（`src/pages/results/ChangeNoticeAction.tsx`）：CHANGED 态的行**仍只给
  一个**按钮（沿用 UI-SPEC §6.3「按状态渲染」的口径）⇒ **弹窗**按「有没有开着
  的变更单」分两种：
  - 没有 ⇒ 「创建变更单」表单（现状不变）；
  - **已有** ⇒ 「**作废**变更单」表单（作废理由必填）+ 提示已有单号 ⇒ 作废后
    该记录**可以另起一张**（作废的单不挡新单）。
  ⚠️ 查询**只在打开弹窗时**发 ⇒ 列表页**不会有 N+1 请求**。
  ⚠️ **作废的是「单据」⇒ 记录不动**（仍 CHANGED）⇒ 前端**不改**记录状态。
- MSW mock 补齐 3 个端点（GET / POST cancel）+ 内存态（建单 ⇒ 有开着的单；
  作废 ⇒ 没有）⇒ 人工验收能看出变化。
- 测试（前端 **+5 例**）：`tests/pages/results/change_notice_cancel.test.tsx`
  （3 例：无单 ⇒ 创建表单 / 有单 ⇒ 作废表单 / 填理由 ⇒ 调作废端点且**记录状态
  不变**）+ `tests/api/change_notices_api.test.ts`（+2 例：URL 与 body 契约）。
- **契约影响**：OpenAPI **247 path**（同一路径多一个 GET 方法 ⇒ path 数不变）
  / **348 → 349 schema**（+1 = `ChangeNoticeOpenResponse`）⇒ `openapi.json` /
  baseline / 前端 snapshot + `api.d.ts` 已重新生成并滚 baseline；裸字段仍 **71**。

**归属：** 已闭环。**关联：** TODO-085 · UI-SPEC §6.3（2026-10-27 修订登记）·
bug-2087。

**归属：** 已闭环（按裁决**不做**）。**关联：** TODO-070 · TODO-074 ·
`spec/校审层级可配置化增补规格说明书.md` **V1.2 §2.3 注记** · 用户 2026-10-26
裁决「只有项目负责人能绑」。

## ✅ DONE —— TODO-086: 重走变更后，变更单的**绑定哈希**不再等于记录当前哈希（2026-10-26 落地）

**落地**：
- `ChangeNoticeService.refresh_open_bindings(...)`：把该记录名下**未关闭**
  （deliverable `sign_status != APPROVED`）的变更单绑定刷新成
  `record_hash` = 记录**当前**哈希、
  `old_record_hash_before_change` = **本次** BEFORE_CHANGE 快照哈希
  （与建单时**同一口径** ⇒ 复用 `_pre_change_hash`）。
- 调用点 = `records_actions.apply_change`（CHANGE_PENDING → CHANGED，记录
  **再次**变 CHANGED 的唯一入口）⇒ 与状态迁移**同一事务**。
- ⚠️ **只刷「未关闭」的** —— 已 APPROVED 的变更单**已经关过记录**了 ⇒ 它的
  绑定描述的是**那一轮**的哈希 ⇒ 改它 = 篡改历史。
- 审计：新增 `AuditAction.CHANGE_NOTICE_BINDING_REFRESHED`（`String(50)` 列
  ⇒ 零迁移成本）。
- 测试（2 条）：`test_rework_refreshes_the_open_notice_binding_hashes`
  （返工 ⇒ 绑定刷新成 `h2-after-rework` + 旧哈希是**本次**快照的 `h1`）·
  `test_closed_notice_binding_is_not_rewritten`（已关闭的绑定不许被改写）。

**Why:** 变更单的**全部价值**就是「谁、为什么、凭什么关闭」—— 哈希对不上，
凭证就不可信。而 `close_on_approved` 今天**不校验**哈希（与 TODO-077 同源）
⇒ 漂移**无人发现**。

**关联：** TODO-077 · ADR-0002 修订记录 · **TODO-087**（本批顺带发现）。

## ✅ DONE —— TODO-087: 撤销/放弃**真的恢复**记录的数据与哈希（快照不再恒空）（2026-10-26）

**原症状：** `RecordChangeSnapshot.data_snapshot_json` **恒为 `{}`** ——
`state_machine._create_snapshot` 写的是空 dict，**全仓没有任何代码往里放数据**
⇒ `_restore_snapshot`（state_machine）与 `ReversalApprovalService._restore_snapshot`
的恢复循环**空转** ⇒ **撤销批准只回状态，不回数据**。

**为什么它是「撤销」的命门：** 撤销（APPROVE_REVERSAL）的语义是「这次变更作废，
记录回到变更前」⇒ 记录带着**改动过的数据**回到 CHECKED ⇒ 「已生效的记录被撤销」
之后数据其实**还在** ⇒ 撤销**没有撤销任何东西**。
⚠️ 这也是 TODO-086「返工」路径的隐性依赖：返工之所以成立，是因为**第二次**
CHANGE_PENDING 里又改了一遍数据，**不是**因为撤销恢复了数据。

### 落地

- 新模块 **`app/services/record_snapshot_codec.py`**（快照的**编解码**）：
  - `capture_record_data(record)` ⇒ 采集记录的业务数据（JSONB 装不下的
    **UUID / datetime / date / Decimal / Enum** **打标签**：`{"__t__": …, "v": …}`）；
  - `apply_snapshot_data(record, data)` ⇒ 按标签**还原成真类型**（枚举按列类型的
    `enum_class` 还原成**成员** —— 裸字符串绑枚举列会 LookupError）；
  - `record_pk(record)` ⇒ **按 mapper 取主键**（各表 PK 列名不同）。
- `state_machine._create_snapshot_if_needed` ⇒ 快照**真的装数据**；
  `_restore_snapshot_if_needed` ⇒ 用 codec 还原。
- ⚠️ **不**快照**主键 / 归属（`project_id`/`workspace_id`）/ 审计 / 状态机流程列**
  （`sign_status` / `approval_*` / `change_*` / `obsoleted_*` / `reversal_*` /
  `stale_*` / `locked_by_deliverable`）—— 它们由**转移本身**维护，恢复它们会与
  「当前处于哪个状态」打架；**但快照 `record_hash`**（它是「变更前的数据指纹」，
  TODO-077 的判据要比它）。
- ⚠️ **顺带修 PK 取法**：`ReversalApprovalService._load_active_snapshot` 此前用
  `getattr(record, "record_id", None)` ⇒ **只有部分表的 PK 叫 `record_id`**
  （`relief_results` 叫 `relief_id`、`streams` 叫 `stream_id`…）⇒ 在别的表上
  **恒为 None** ⇒ 快照永远查不到 ⇒ 撤销**什么都不恢复**。

### 测试（RED → GREEN）

- `tests/services/test_record_snapshot_codec.py`（**新增**，8 例）：采集业务列 ·
  不采主键/归属/状态列 · 类型打标签 · 还原回**真类型** · 未知列跳过 ·
  `record_pk` 取真主键 · **JSONB 落库再读回**数据还在。
- `tests/api/v1/test_change_notice_api.py`：xfail 用例
  `test_reversal_actually_restores_the_record_data` **摘掉 xfail 转绿**；
  新增 `test_initiate_change_snapshot_carries_the_record_data`（快照里有数据）
  与 `test_abandon_change_restores_the_record_data`（**放弃变更**也真恢复）。

**归属：** 已闭环。**关联：** TODO-086 · ADR-0002 §修订记录 · ADR-0024
（「撤销或放弃时回滚」的承诺**已兑现**）· bug-2070。

### 收尾加固：快照列清单改成**从 mixin 自动推导**（2026-10-27）

⚠️ 原先的跳过集是**手写清单** ⇒ 风险有两条：
① 将来给 `RecordMixin` 加一个流程列 ⇒ **忘了**加进清单 ⇒ 快照把它一起存 ⇒
恢复时把**流程状态**也回滚 ⇒ 与当前状态打架 ⇒ 且**没有任何测试会红**（清单是
数据，不是断言）；
② **已经漏了一列** —— `approval_depth`（批准深度，流程列）不在手写清单里 ⇒
它**被快照了** ⇒ 恢复会把批准深度一起回滚。

⇒ 改成 `_mixin_columns(TimestampMixin, RecordMixin)` **自动推导** ⇒ 新列
**默认**被跳过 ⇒ 想快照它必须**显式**放行（当前放行：`record_hash` =
「变更前的数据指纹」、`tag_number` = 位号）。
⇒ 守卫测试（**新增**）：mixin 上的每一列，要么在跳过集里、要么在显式放行名单
里 ⇒ **忘了**加就**测试变红**。

## ✅ TODO-104: 已闭环（2026-11-09 · P9B-4 紧急批次）

**现状**：`GET /audit-logs?...&action=RECORD_TRANSITION` 返回该物流的全部状态转移，
前端按 `detail_json.transition` 过滤出校核相关的三条。

**为什么本批不做**：当前一个物流平均 5–10 次状态转移，前端过滤可接受。

**触发条件**：状态转移次数显著增长（如 > 50 次/物流），或校核记录 Tab 加载变慢。

**方案**：`audit_logs.detail_json` 加 GIN 索引，或表达式索引
`(detail_json->>'transition')`。

**归属：** P9B-4 或独立技术债。

**✅ 已闭环（2026-11-09 · P9B-4 紧急批次 T6）**：**后端过滤**已并入
`GET /streams/{id}/review-log`（只返回 SUBMIT_FOR_CHECK / PASS_CHECK / REJECT_CHECK
三条 ⇒ 前端**不再**自己过滤）。
⚠️ **索引部分仍延后** —— 准确表述是「**已有 GIN 索引覆盖不到本查询的写法**」：
表上 `ix_audit_logs_detail_json_gin` 是 `jsonb_path_ops` ⇒ 只支持 `@>` / `@?` / `@@`
⇒ 本查询用 `->>` ⇒ **用不上它**；而 `@>` 在**测试库 SQLite 上不可用**
（`unrecognized token: "@"`）⇒ 统一查询只能用 `->>` ⇒ 真要优化得**另加**表达式索引。
**触发条件不变**：生产出现性能问题，或该类行数 > 10 万。

## ✅ TODO-108: 已闭环（2026-11-11 · P9B-4 体验批 T2）

**本批修了什么**：① 后端 `StreamService.reference_counts` —— **两条聚合查询**
（`GROUP BY`）⇒ 整个列表 2 次往返 ⇒ **不是 N+1**；② `StreamResponse.reference_count`
（默认 0）+ 列表端点显式填（⚠️ 它**不是 ORM 列**）；③ 前端列表加「引用 📎×N」
列（0 ⇒ 「—」）；④ mock seed 同步。

**口径（钉死）** = **下游物流数**（`streams.upstream_stream_id`）+
**闪蒸结果数**（`flash_results.stream_id`）⇒ **不含**状态点（物流自己的子表）
与设备引用（JSONB 数组 · 无索引 · 延后）。

⚠️ **与删除门禁 `_collect_references` 的口径不同**（那边**含**状态点，因为状态点
会阻塞删除）⇒ 两个数字**不要**混用 ⇒ SPEC §7.7.1 已写明（「引用 0」**不等于**
「可以删」）。

⚠️ **空入参早返回**（`IN ()` 在 PG 上是**语法错误** ⇒ 筛选后列表为空时不让接口 500）。

**证据**：`tests/services/test_stream_reference_count.py`（8 例 · 口径）+
`tests/api/v1/test_stream_list_reference_count.py`（4 例 · 接线 + N+1 守卫）·
浏览器回归见 `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-04-p9b4.md` §2.2。

**遗留**：设备引用（JSONB 数组）**是否**计入 ⇒ 登记为新条目（下一批裁决）。


**现状**：SPEC §7.7.1 的物流列表有一列「引用 📎×N」，但**只给了列名，没定义口径**；
后端列表响应**不返回**该字段 ⇒ 前端**画不出**这一列。

**本批做法**：SPEC §7.7.1 该列标 ⏳（未实现），前端**不渲染**这一列。

**建议口径**（下一批裁决）：N = 该物流被**下游引用**的条数
（设备 + 物流，lineage downstream 口径）⇒ 需后端在列表响应里加
`reference_count`（**一次聚合，无 N+1**）。

**归属：** 下一批（与 §7.7.1 其余筛选/列口径一并收口）。

## ✅ TODO-112: 已闭环（2026-11-09 · P9B-4 紧急批次）

**现状**（2026-11-03 实测）：`GET /audit-logs` **限 SYSTEM_ADMIN**
（`audit_logs` 表**没有** `project_id` ⇒ 端点无法按项目守卫 ⇒ 放开就等于
把**全公司**的审计流水暴露给每个设计员）。

⇒ 后果：DESIGNER 打开物流详情的「校核记录」Tab 看到的是「无权查看」——
**他看不到这条物流的校核经过**（而校核记录正是他最需要的东西）。

**建议**：新增**按项目守卫**的端点（参考 `GET /records/{module}/{record_id}/edits`
的守卫口径 —— 它就是为「普通用户点得开差异」而做的）⇒ 例如
`GET /streams/{id}/review-log`，只返回该物流的
`SUBMIT_FOR_CHECK` / `PASS_CHECK` / `REJECT_CHECK` 三条。

**归属**：P9B-4 或独立技术债（**不要**靠放开 `/audit-logs` 解决）。

**✅ 已闭环（2026-11-09 · P9B-4 紧急批次 T6）**：新增
`GET /streams/{id}/review-log`（**项目守卫**端点 + 具名 schema `ReviewLogItem`）⇒
DESIGNER 能读到**自己物流**的校核经过。前端 Tab 改调它，**删掉**前端那一套过滤。
⚠️ **裁决条件 3 守住**：只做「读 review-log」—— 无导出 / 无管理员视角 / 无时间筛选 / 无分页。

## ✅ TODO-113: 已闭环（2026-11-09 · P9B-4 紧急批次）

**现状**（2026-11-03 实测 · P9B-3 评审顺带发现 · **非本批引入**，`8b6d9ef` 已如此）：
`GET /api/v1/streams/{stream_id}` 只做 `require_roles(user, "DESIGNER", …)`，
**不校验该物流所属项目** ⇒ 任何 DESIGNER 持**任意 UUID**即可跨项目读物流详情。

⚠️ 本批的物流详情页（`/sim/streams/:id`）**依赖这个端点** ⇒ 前端做的任何
项目级过滤都挡不住后端放行。

**建议**：按 `check_project_access_or_404`（`app/api/v1/_guard.py`）补项目守卫
⇒ 跨项目访问返回 404（不泄露「存在但无权」）。

**归属**：独立技术债（**不要**在 P9B-3b 里顺手改 —— 那是批量端点，不是权限面）。

**✅ 已闭环（2026-11-09 · P9B-4 紧急批次 T2）**：`GET /api/v1/streams/{id}`
等 10 个物流读/写端点全部补上项目守卫 ⇒ 跨项目一律 **404**，且**与「不存在」
逐字同形**（`SIM_STREAM_NOT_FOUND`）⇒ 枚举不出某个 UUID 是否存在。
⚠️ 守卫用**新**的 service 层 `has_project_access()`（只回 bool）而不是
`check_record_access_or_404` —— 后者的 `"Project not found"` 与「不存在」的
信封**不同** ⇒ 可枚举。

## ✅ TODO-114: 已闭环（2026-11-09 · P9B-4 紧急批次）

**现状**（2026-11-03 实测 · P9B-3 评审顺带发现 · **非本批引入**）：
`app/api/v1/lineage.py::_guard_record_access` 里
`if record_type != "PipingResult": return` ⇒ **`record_type='streams'` 完全跳过**
访问校验。

⚠️ 本批新增的「血缘」Tab 是**首次以 `record_type='streams'`** 调它 ⇒
本批把这条既有缺口**暴露出来**（不是本批引入的，但本批是第一个消费者）。

**建议**：把守卫按记录类型注册表扩到 `streams`（及其它记录型表）⇒
与 TODO-113 一并收口。

**归属**：独立技术债（与 TODO-113 同批做更省事）。

**✅ 已闭环（2026-11-09 · P9B-4 紧急批次 T5）**：`_guard_record_access`
扩成**记录类型注册表**（`LINEAGE_GUARDED_RECORD_TYPES`：记录类型 → (模型, 主键列名)）⇒
`streams` 登记进去 ⇒ 不再跳过。
⚠️ 跨项目 ⇒ **与「无血缘」逐字同形**的 404（`no lineage for record`）—— 守卫**存在之前**
`streams` 整个跳过 ⇒ 两种情况都是这句 ⇒ **不可枚举**；改抛别的 message 反而会**引入**
枚举向量。

## ✅ TODO-118: 已闭环（2026-11-09 · P9B-4 紧急批次）

**现状**（2026-11-03 实测 · P9B-3b D3 决策 · **非本批引入**）：
`POST /streams/{id}/submit` / `approve` / `reject` / `initiate-change` /
`pass-change` / `mark-stale` 六个写端点**只做角色校验**
（`require_roles(user, "DESIGNER", …)`），**不校验物流所属项目**
⇒ 任何 DESIGNER 持任意 UUID 即可跨项目**写**物流。
（`current_actor` 只提供 `user_id` / `username` / `role`，**没有项目范围**；
但端点**确有** `Depends(current_actor)` ⇒ 不是「裸奔」，是「有认证无授权」。）

⚠️ **P9B-3b 的批次端点（`POST /streams/batch-submit`）复制了这个缺陷** ——
理由见 P9B-3b 计划 D3 决策：授权重构应**一次性**做（六个写端点 + 读面 +
批次一起修），不应在批次端点单独做。
⚠️ **批次端点的存在降低了攻击成本**：从「100 次请求」降到「1 次请求」，
使越权从「逐条摸索」变成「一次扫荡」。**这一事实不改变缺陷的性质，
但改变了严重性的评估。**

⚠️ 换句话说：批次端点与单条端点暂时同口径 —— 这个「同口径」是**已知缺陷的延续**，
不是设计意图。新代码本不应复制既有缺陷，但在本批不加守卫的理由是
「授权重构应一次性做」，**不是**「批次不需要守卫」。

**待修范围**（一次性）：
- 六个写端点 + 读面（`GET /streams/{id}` 等 · 见 TODO-113）
- 批次端点（`POST /streams/batch-submit`）
- 实现：复用 `check_record_access_or_404`（`app/api/v1/_guard.py`）
  或 `UserProjectService.list_user_projects` 一次取授权项目集合
  ⇒ `streams.project_id` 是**直接列** ⇒ 守卫可直接套用，无需 JOIN。

**触发条件**：任何一个真实越权事件发生，或访问控制审计要求。
**归属**：独立批次（**不是** P9B-3b）。
**相关**：TODO-113（读面）· TODO-114（血缘图的同类缺口）· P9B-3b 计划 D3 决策。

**✅ 已闭环（2026-11-09 · P9B-4 紧急批次 T2/T3/T4）**：
6 个状态转移端点（submit / approve / reject / initiate-change / pass-change /
mark-stale）+ 批次端点（`POST /streams/batch-submit`）全部补上项目守卫。
⚠️ **守卫先于组成门禁**：跨项目 submit ⇒ **404**（不是 422「组成合计 87.3%」）
—— 那种 422 同时泄露「存在」与「组成数据」。
⚠️ 批次端点的跨项目条目按「**不存在**」处理（`reason=SIM_STREAM_NOT_FOUND`）
⇒ 合法条目**照常成功**（D2 部分成功语义不受影响）。

## ✅ TODO-116: 已闭环（2026-11-11 · P9B-4 体验批 T1）

**本批修了什么**：① 失败清单从**组件局部 state** 提升到 **hook**
（`src/pages/sim/hooks/useStreamBatchSubmit.ts`）⇒ **关闭摘要弹窗不清清单**；
② 工具栏**下方**加**失败清单条**（`stream-batch-failure-bar`）+「只重试失败项」
+「清除」；③ 弹窗内也加「只重试失败项」（**复用同一份 hook 状态**，别写第二套）；
④ 关闭提示文案改写（「关闭后失败清单将不再显示」**已不成立** ⇒ 改成
「关闭弹窗后仍可用上方『只重试失败项』重试这 M 条」）。

**登记时写下的两条约束，落地结论**：
1. ⚠️ **失败清单要提升到上层状态** ⇒ 已做（hook）⇒ 「失败 id 已现成」**不再**
   只在弹窗打开期间成立；
2. ⚠️ **重试的幂等语义** ⇒ **不需要**后端区分「我重试成功的」与「被别人抢跑的」
   ⇒ 摘要里已有一行「其中 M 条本来就在审批中（幂等命中 · 本次**未**提交）」
   （TODO-124）⇒ 幂等命中**如实显示** ⇒ 用户不会误以为是自己重试生效的。

**语义**：**只重试上次的失败项**（成功的已经提交过了 ⇒ 重发是浪费）⇒ 重试后
失败清单**替换**为本次重试的失败清单（「上次失败、这次不再失败」的条目消失）。

**证据**：`tests/pages/sim/useStreamBatchSubmit.test.ts`（9 例）+ 页面 2 例
（关闭弹窗后仍能只重试失败项 / 清单条可清除）+ 浏览器回归见
`.gstack/qa-reports/qa-report-pcs-frontend-2026-11-04-p9b4.md` §2.3。

**已知限制**：失败清单是**内存态** ⇒ 刷新页面丢失 ⇒ UI 上已如实提示。


**现状**（2026-11-03 · P9B-3b）：`POST /streams/batch-submit` 返回 207（部分成功）
⇒ 前端摘要弹窗显示「失败 M 条」+ 每条原因，但**没有**「只把这 M 条再提交一次」
的按钮 ⇒ 用户要重试失败项时得**自己记住**哪 M 条（失败清单**关闭弹窗即丢**）。

**为什么需要**：批量操作最容易劝退人的地方就是「失败后要手动重来」—— 50 条里
8 条失败，用户要重试时得回列表逐条找 ⇒ 这个体验会让人下次不敢批量操作。

**现状的缓解（本批已做）**：摘要弹窗里有提示「关闭后失败清单不再显示」
⇒ 缺口**可见**，但未**解决**。

**未来实现的约束**（登记时就写下，避免将来低估工作量）：
1. ⚠️ **需要先把失败清单提升到上层状态** —— 当前 `batchResult` 是**组件局部
   state**（`useState`）⇒ 关闭弹窗即丢 ⇒ 「失败 id 已现成」**只在弹窗打开
   期间成立** ⇒ 未来加按钮前要先改状态管理（约 20 行）。
2. ⚠️ **重试场景下的幂等语义需要复核** —— D5 的幂等是「已 `IN_APPROVAL` 也
   视为成功」（`note=already_in_approval`）⇒ 重试时若某条**已被别人**提交，
   也会返回成功 ⇒ 前端需要区分「我重试成功的」与「被别人抢跑的」，
   否则用户会误以为是自己重试生效的。
   ⇒ 若要区分，**后端**需在响应里加字段（如 `note` 的细分来源）—— 这不阻塞，
   但**登记时写清楚**。

**后端是否需要改**：⚠️ **基本不需要**（复用同一个批量端点）；只有上面第 2 点
若要做，才需要后端加一个字段。

**触发条件**（任一成立时实施）：
- 本仓出现第一次「用户反馈批量提交后重试困难」的记录；
- P9B-4 或后续做「批量操作统一交互」时，一并做。

⚠️ **不写**「看真实频次再决定优先级」—— 当前**没有**「重试」的识别机制
（批次审计只记录批次整体，不区分「首次提交」与「重试」）⇒ 那个理由在现有
数据采集能力下**不成立** ⇒ 改成「凭用户反馈」。

**归属**：P9B-4 或「批量操作交互收口」专项（不单独立项）。
**依据**：`docs/superpowers/plans/2026-11-03-p9b-3b-batch-submit.md` 的 D8 决策
+ 摘要弹窗的失败清单关闭提示。
**相关**：D2（部分成功）· D5（幂等语义）。

## TODO-121: `PipeClassListPage` 的 antd Table 报 React key 警告 ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 实测 · **P9B-3b 批末浏览器 QA 顺带发现** · **非本批引入**）：
快速连续切页时控制台出现
`Warning: Each child in a list should have a unique "key" prop.`
组件栈落在 `pcs-frontend/src/pages/pipe_class/PipeClassListPage.tsx:30`（antd `Table` 内部）。

**归属核实**：`git diff --name-only 252f25a~1 HEAD | grep pipe_class` 为空
⇒ **P9B-3b 全程没碰过该文件**；该文件最后一次改动是 `8c393a7`
（「StrictColumns —— 把 antd 的 dataIndex 收成行类型的 key」），早于本批。

**为什么没在本批修**：越界修改（CLAUDE.md §「外科手术式改动」：只碰与请求直接相关的行）
⇒ **不是**「修不了」，是「不该在这一批修」。

**建议**：查 `PipeClassListPage` 的 `columns` 里哪一列渲染了**数组**
（antd 的 `dataIndex` 指向数组时，展开的子项需要 key）⇒ 补 key 或改渲染函数。

**触发条件**：下一次动管道等级页时顺手修；或单开「前端既有缺陷清理」批。

**依据**：`.gstack/qa-reports/qa-report-pcs-frontend-2026-11-03-p9b3b.md` §3 MEDIUM-1
（该报告在 `.gitignore` 里 ⇒ 只落本地 ⇒ 本条 TODOS 是它的对外留痕）。

## TODO-122: 批次上限的 `int(raw)` 会把 JSON `true` 当成 **1** ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #2）：
`app/services/stream_batch_service.py::_batch_limit` 用 `int(raw)` 解析系统参数
`stream.batch_submit_limit` ⇒ `int(True) == 1`（bool 是 int 的子类）
⇒ 管理员若把这个参数存成布尔 `true`，批次上限会**静默变成 1**
（而不是回落默认 100）⇒ 用户批量提交 2 条就被 **422** 拒。

**为什么没在本批修**：本批的修法是**加一个 `isinstance(raw, bool)` 的特判**
—— 看起来很小，但它改的是「系统参数的取值口径」（布尔值到底算不算数字），
而这个口径**全仓共用**（别的参数也走 `get_setting_value`）⇒
应该一次想清楚，不是顺手在批次里单点特判。

**建议**：`get_setting_value` 的调用方各自声明「我这个参数接受什么类型」
（数字参数统一走一个 `coerce_int(raw, default)` 助手，
里面显式排除 bool）⇒ 而不是每个调用点各写各的。

**触发条件**：下一次动系统参数的取值口径时。

## TODO-123: 换筛选条件时**不清行选择** ⇒ 可能提交「看不见的行」 ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #1）：
`pcs-frontend/src/pages/sim/StreamListPage.tsx` 的 `setSelectedIds` 只在
「行选择变化」与「提交成功后」被调用 ⇒ **换筛选条件**（`setFilters` → 重新
`load()`）**不清选择** ⇒ 用户勾了 5 行 → 换筛选（只剩 3 行可见）→
点「批量提交校对」⇒ 提交的是 **5 条**（含 2 条已不在视野里的）。

⚠️ 影响有界（已 `IN_APPROVAL` 的会走幂等命中、结果逐条可见），
但按钮上**不显示「已选 N 条」** ⇒ 用户无从判断自己提交了多少。

**建议**：① `load()` 成功后（或 `setFilters` 里）清 `selectedIds`；
② 工具栏按钮上显示「批量提交校对（N）」。

**归属**：前端交互收口批（与 TODO-121 同批更省事）。

## TODO-124: 批次摘要**不区分**「真提交」与「幂等命中」 ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #4）：
契约的 `BatchSucceededItem.note` 有 `already_in_approval` 标记
（已 `IN_APPROVAL` 的那条**本来就在审批中**、这次**并没有真的提交**），
但 `StreamListPage.tsx` 的摘要只显示「成功 N · 失败 M」，
而 N **包含**幂等命中 ⇒ 用户以为提交了 N 条。

**为什么没在本批修**：需要先有「摘要要显示多少条幂等命中」的口径决定
（前端数 `note === 'already_in_approval'`？还是后端在响应里给个计数字段？）。

**建议**：摘要加一行「其中 M 条本来就在审批中」（前端数 `note` 即可，
不需要改契约）。

**触发条件**：下一次动批次结果弹窗时。

## TODO-125: `POST /streams/batch-submit` 的 `stream_ids` **没有硬上限** ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #5）：
`app/schemas/stream_batch.py` 的 `stream_ids` 只有 `min_length=1`
⇒ 客户端可以 POST 100 万个 id；service 先做 `dict.fromkeys` 去重（O(n) 内存）
**再**比动态上限 ⇒ 一次请求能吃掉不少内存。

**为什么没在本批修**：上限是**动态的**（读系统参数）⇒ 不能简单写死
`max_length` ⇒ 需要决定「硬上限取多少」（如 1000）。

**建议**：schema 上给一个宽松的**硬上限**（如 `max_length=1000`）做兜底，
动态上限仍由系统参数控制（两者取小）。

**触发条件**：安全审计或容量评估时。

## TODO-126: `system_setting_service.py` 的注释说批次上限「**本批无消费者**」 ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #6）：
`app/services/system_setting_service.py` 的 `DEFAULT_SETTINGS` 注释写着
「`stream.batch_submit_limit` 在本批**无消费者**（批量提交在 P9B-3b）」——
但 P9B-3b **就是**本批，它现在**有**消费者了
（`stream_batch_service.py::_batch_limit`）。

**为什么没在本批修**：一行注释，但它在**别的文件**（`system_setting_service.py`）⇒
属「本批范围外的小清理」。

**建议**：把那半句改成「消费者：`stream_batch_service._batch_limit`（P9B-3b）」。

**触发条件**：下一次动 `system_setting_service.py` 时。

## TODO-127: 403 的文案对**写操作**说「无权查看」 ✅ 已闭环（2026-11-04）

**现状**（2026-11-03 · P9B-3b 整支分支评审 Minor #3）：
`pcs-frontend/src/api/errors.ts::describePcsError` 对 403 一律返回
`无权查看：${message}` ⇒ 页面把它用在**批量提交校对**上 ⇒
用户看到「无权查看：需要角色 [...]」—— 但他刚才在**写**，不是在**看**。

**为什么没在本批修**：`describePcsError` 是**全仓共用**的 helper
（几十处调用）⇒ 改它影响面大；评审员也明确建议「本批最小改法是在批量这一处
不用 `describePcsError` 的权限分支，或换个 fallback 文案」。

**建议**（二选一）：
① 给 `describePcsError` 加一个**可选**参数（如 `permissionVerb = '无权查看'`）
⇒ 批量提交这处传「无权提交」⇒ **默认行为不变**（其余调用点无感）；
② 或批量这处不用该 helper，自己拼文案。

**触发条件**：下一次动 `errors.ts` 或批次结果弹窗时。

**相关**：P9B-3b 批次提交校对页（`src/pages/sim/StreamListPage.tsx`）。

---

## ✅ 2026-11-04：TODO-121~127 全部闭环（整批评审的 7 条 Minor）

**触发**：用户「清理minor」⇒ 把整支分支评审的 7 条 Minor 全部落地（不再只登记）。

| # | 修了什么 | 怎么验的 |
|---|---|---|
| 121 | **根因不是「数组没 key」** —— 是 `rowKey="pipe_class_id"`（**契约里没这个字段**！2026-10-19 bug-180 整组改名时**漏改**）⇒ **每行的 key 都是 `undefined`** ⇒ React key 警告 + **行的身份坏了**（选择/展开/局部更新都错配）。改 `rowKey="class_id"` ⇒ 浏览器实测 `data-row-key` 从**无属性**变成 `pc-001`~`pc-004` | 新增**棘轮** `tests/pages/rowKey_contract.test.ts`：扫全部页面的 `rowKey="字段"` ⇒ 断言该字段**既在契约里、也在手写类型里** ⇒ **整类缺陷**（改名漏改 rowKey）以后都会红 |
| 122 | `int(True) == 1`（bool 是 int 的子类）⇒ 上限**静默变成 1** ⇒ 批量提交 2 条就被 422 拒，而参数页显示「true」⇒ 用户看不懂。⇒ `int()` 之前先 `isinstance(raw, bool)` 排除（**不能靠 `int()` 抛异常兜** —— `int(True)` 不抛） | RED（整批 422）→ GREEN；新增 `test_batch_limit_treats_boolean_as_garbage` |
| 123 | 换筛选**不清行选择** ⇒ 勾了 5 行、换筛选只剩 3 行可见 ⇒ 提交的是 **5 条**（含 2 条看不见的）。⇒ `setFilter` 里先 `setSelectedIds([])` | RED（按钮仍 enabled）→ GREEN |
| 124 | 摘要「成功 N」**包含幂等命中**（那条本来就在审批中、**并没有真提交**）⇒ 用户以为提交了 N 条。⇒ 摘要下补一行「其中 M 条本来就在审批中」 | RED（摘要只有「成功 2 · 失败 0」）→ GREEN |
| 125 | `stream_ids` **无硬上限** ⇒ 客户端可 POST 100 万个 id ⇒ 服务端先**反序列化**一百万个 UUID 再比上限。⇒ 请求体加 `MAX_STREAM_IDS_PER_BATCH = 1000`（Pydantic **逐个追加时**就停 ⇒ 连反序列化都省了）；服务端上限**与之取小** | RED（导入失败）→ GREEN |
| 126 | `system_setting_service.py` 的注释说批次上限「本批无消费者」⇒ 已改成实际消费者 `stream_batch_service._batch_limit` | 注释修正 |
| 127 | 403 文案对**写操作**说「无权查看」。⇒ `describePcsError` 加**可选**参数 `permissionVerb`（默认「无权查看」⇒ **其余几十个调用点无感**），批量提交这处传「无权提交」 | RED（文案是「无权查看」）→ GREEN |

⚠️ **TODO-121 的教训**：原本以为「antd 表格某列渲染数组没 key」⇒ 实际是
**`rowKey` 指向了一个契约里不存在的字段** ⇒ 症状（key 警告）指向 antd 内部，
真因在**页面自己的一行配置**上 ⇒ **只看堆栈会找错方向** ⇒
必须顺着「这个字段在契约里吗」查下去。

⚠️ **TODO-121 的棘轮也提醒了一件事**：允许集必须包含**手写类型**的字段
（`types/pipe.ts` 的 `seq` / 页面本地的 `CompositionRow.component` 等）
⇒ 否则会把**合法**的 rowKey 误报 ⇒ 误报的棘轮 ⇒ 没人敢用 ⇒ 很快被绕过。

---

## ✅ TODO-132: 已闭环（2026-11-11 · P9B-4 体验批 T0-B）

**本批修了什么**：**判定放在 actor 层**（`current_actor` 改 async + `Depends(get_db)`
⇒ 每请求查一次 `users.status`）⇒ 一处判定、**全局生效**（含 SYSTEM_ADMIN bypass）。
- **无行 ⇒ 放行**（mock 登录不落 `users` 表 · ADR-0046 §③b ⇒ 判拒会让 dev/E2E 全线挂掉）。
- `ws.py::_authenticate` 是**唯一**非 `Depends` 的直接调用点 ⇒ 一并改 async。
- 实测开销（真实 PG · 100 次）：P50 **0.198ms** / P95 **0.297ms** / P99 **0.380ms**
  ⇒ 低于委员会 3ms 阈值 ⇒ 未触发「status 塞 token claim」的独立批预案。

⚠️ **改行为 ⇒ 文档同 commit 同步**（代码与 ADR **同一个 commit**）：ADR-0046 §⑤ +
「已知边界」+「后果」三处 + UI-SPEC §7.1 + V2.12 ⇒ 「停用后 access token 仍可用
至多 30 分钟」**不再成立**（⇒ 改成「**两道闸**：token_version（refresh 时校验）+
users.status（每请求校验）」）。
⚠️ **角色变更仍不立即生效**（`users.roles` 仍只在登录时写 ⇒ 见 TODO-134）。

**证据**：`tests/api/v1/test_user_disabled_guard.py`（8 例）+ ws 用例 2 例 + 后端全量绿。

**现状**（2026-11-10 · ce-code-review `20261109-181644-6f6ddca3` 的 residual risk
第 1 条 · 委员会要求**升格为 TODO**）：

`UserProjectService.check_user_project_access` 只查 `user_projects` 有没有有效授权行
⇒ **不看 `users.status`** ⇒ 一个被**禁用**（`status=DISABLED`）的用户，只要还有一条
未撤销的授权行，**仍然能访问物流面 20+ 个受守卫端点**（读物流详情、状态点、属性、
血缘，以及写：改、删、提交校对、批量提交……）。

⚠️ 现实登录路径在**发 token 时**拦了禁用用户（`token_issuer` ⇒ `USER_DISABLED` 401），
⇒ 已持有的 **token 仍有效**（除非靠 `token_version` 失效）⇒ 这段时间里禁用是**形同虚设**。

**归属**：独立技术债（与 P9B-4 紧急批次**无关**，是守卫面扩大后暴露得更明显）。

**建议改法（2026-11-10 委员会裁决）**：**在 actor 层判**（`current_actor`），
**不在守卫层 join** ⇒ 一处判定、全局生效（含 SYSTEM_ADMIN bypass 与将来新增的
bypass 路径）⇒ `current_actor` 改 **async + `Depends(get_db)`**，
`status == DISABLED` ⇒ 401 `USER_DISABLED`；⚠️ **`users` 表无该行 ⇒ 放行**
（mock 登录不落 `users` 表 ⇒ 否则 dev/E2E 全挂）。

⚠️ **连带义务**：**ADR-0046 §⑤ + 「已知边界」要改** —— 「停用后 access token 仍可用
至多 30 分钟」在每请求查 status 后**不再成立**（停用立即生效）⇒ `token_version`
（refresh 比对）**仍在** ⇒ 改写成「**两道闸**」。

⚠️ **另一个连带点**：`app/api/v1/ws.py` 里 `current_actor(...)` 是**直接调用**
（不是 `Depends`）⇒ 必须一并改，否则 WebSocket 握手断。

⇒ 落地批次：**P9B-4 体验批 T0-B**（P1）。

## ✅ TODO-133: 已闭环（2026-11-11 · P9B-4 体验批 T0-C）

**本批修了什么**：`create_stream` / `validate_stream` **一律**用
`project.workspace_id` ⇒ 请求体里的 `workspace_id` **被忽略**
（字段保留但标 `deprecated` ⇒ 非破坏性契约变更）。
⚠️ **静默纠正的取舍**：传了别的项目的 `workspace_id` ⇒ **不报错**（创建成功 201），
但落点 = URL 那个项目的工作区 ⇒ **数据落在正确的地方**（不是越权）⇒ 比报错更
接近「零影响」（前端**根本不发**这个字段 ⇒ 报错路径没有真实调用方）。
⚠️ `/validate`（预演）**同口径** ⇒ 预演结论与实际落点**同一口径**。

**证据**：`tests/api/v1/test_stream_workspace_ownership.py`（4 例）。

**现状**（2026-11-10 · 同上报告 residual risk 第 2 条 · 委员会要求**升格为 TODO**）：

`POST /projects/{project_id}/streams` 的 `workspace_id` 取自**请求体**
（`req.workspace_id or project.workspace_id`）⇒ **从不校验它属于 URL 里的那个项目**
⇒ 只拥有项目 A 权限的用户可以把物流**挂到项目 B 的工作区**下。

⚠️ 本批给 `create_stream` 补了**项目守卫**（守卫的是 URL 的 `project_id`）⇒
**工作区那一维仍然是缺口** ⇒ 跨项目写入仍然可能发生（只是落点不是 URL 的项目）。

**归属**：独立技术债（与 P9B-4 紧急批次**无关**，守卫没覆盖工作区这一维）。

**建议改法（2026-11-10 核实 + 裁决）**：**忽略请求体、强制用 `project.workspace_id`**
⇒ ✅ **已核实前端不用这个字段**：`grep -rn "workspace_id" pcs-frontend/src/pages/sim/
pcs-frontend/src/api/stream.ts` ⇒ **0 命中**；且 `StreamCreatePayload` 的
`Pick<...>` 字段清单里**没有** `workspace_id` ⇒ 前端根本发不出。
⇒ 契约里该字段**保留但标 deprecated**（删字段 = 破坏性契约变更）。

⇒ 落地批次：**P9B-4 体验批 T0-C**（P1）。

## ✅ TODO-134: 已闭环（2026-11-11 · P9B-4 体验批 T0-E）

**本批修了什么**：`issue_tokens` 的**真实分支**在「行已存在」时把真实角色
**覆盖**进 `users.roles`（`roles=[role]` —— **不是合并**）。
⚠️ **mock 分支绝不碰 roles**（ADR-0046 §③b：mock 与真实 AD 同名 ⇒ 写真实角色
⇒ 污染同一行 ⇒ 权限污染且不报错）⇒ mock 路径仍在「一次 DB 往返都没有」的位置
早返回 ⇒ 对照组用例钉住。

⚠️⚠️ **口径更正（2026-11-12 · P9B-4 评审 #13）**：本条**曾经**写成「**合并**」
⇒ 那是 `69b2327` 的实现 ⇒ **已被 `4a8e882` 推翻**（整批评审 Important #1）⇒
**当前实现是「覆盖」**，理由：`users.roles` 的权威来源是**真实身份** ⇒
AD 同步（`ad_sync._apply`）也是**覆盖**（`roles=[role] if role else None`）
⇒ 两处口径必须一致 ⇒ **只增不减会让「角色降级」永不生效** ⇒ 按 `users.roles`
圈人的通知逻辑会**继续找**已降级的人（「待办里有、点进去说你不是」）。

⚠️ **覆盖的代价（此前无处可查）**：一个 `users` 行若带**多个**角色 ⇒ 真实登录
**只保留最后一个角色** ⇒ `notification_recipients.resolve_role_recipients`
**不再**为被丢掉的那些角色选中该用户 ⇒ 「通知只发最后一个角色」是**已知取舍**。

**证据**：`tests/test_token_issuer.py` +4 例（含 **mock 不改 roles** 对照组、
**覆盖**（`seeded2`）与**幂等**（`seeded3`）两条口径用例）。
⚠️ `fix_commit` 指向**落地「覆盖」的那次提交** `4a8e882`（不是 `69b2327`）。

**现状**（2026-11-10 · 同上报告 residual risk 第 3 条 · 委员会要求**升格为 TODO**）：

`ensure_user_row` 建行时 `roles=[]`（**刻意**：ADR-0046 §③b 禁止 mock 登录往
`users.roles` 写角色）⇒ 而真实登录路径（`token_issuer`）**只在自己建行时**写 roles，
**不会更新已存在的行** ⇒ 一个先被 seed 脚本建出来、之后才走真实登录的用户，
**`users.roles` 永远是 `[]`** ⇒ `notification_recipients.py` 之类**按 `users.roles`
圈人**的逻辑**永远选不到他**。

**归属**：独立技术债。

**建议改法**：真实登录路径在**已存在**的行上也**合并**真实角色（而非只在建行时写）
—— 但要绕开 ADR-0046 §③b 的「mock 与真实 AD 同名 ⇒ 污染同一行」问题
（mock 登录**不得**写真实角色，真实登录**可以**写真实角色）。

## ✅ TODO-135: 已闭环（2026-11-11 · P9B-4 体验批 T0-F）

**本批修了什么**：① 新开关 **`PCS_ENABLE_MOCK_LOGIN`**（**默认关**）⇒ 启用条件
**双闸**（非生产 **且** 显式 opt-in）⇒ 部署时忘了配 = 安全的；
② 生产里开关开着 ⇒ **启动即失败**（部署期断言 · 矛盾配置 fail-fast）；
③ `.env.example` + README 写明 dev 要显式打开。

⚠️ **顺带修好一条既有空转的断言**：旧的「生产里 mock 路由不得挂载」断言
**一直是空转** —— FastAPI ≥ 0.141 改成**懒挂载** ⇒ `include_router` 进来的 router
在 `app.routes` 里是一个**没有 `path` 属性**的包装对象 ⇒ 只遍历 `app.routes`
**漏掉整棵子树** ⇒ 断言**升级后失效了，却一直绿** ⇒ 改成按 **OpenAPI 的实际路径**判。

**证据**：`tests/test_mock_auth.py` 14 例（闸门矩阵 4 种组合 + 默认关 + 环境变量名
+ 部署期断言 3 例）。

**现状**（2026-11-10 · 同上报告 residual risk 第 4 条 · 委员会要求**升格为 TODO**）：

`auth.py::mock_login` 给四个固定用户名签发**任意 role claim** 的 token
⇒ 这是一条**完整的鉴权旁路**（拿到 token = 任意角色）。
⇒ 现在**只**靠两道闸：① `settings.is_production`；② 该 router **不在生产挂载**。

⚠️ 闸门回归（配置写错 / 挂载代码改动）⇒ 就是**完整 auth bypass**。

**归属**：独立技术债（与 P9B-4 紧急批次**无关**）。

**建议改法**：mock 登录的启用条件**双闸**（`is_production` **且** 显式的
`PCS_ENABLE_MOCK_LOGIN=true`）+ 给「mock 路由未挂载」加一条**部署期断言**
（启动时检查生产环境里没有 mock 路由）。

## ✅ TODO-136: 已闭环（2026-11-11 · P9B-4 体验批 T0-D）

**本批修了什么**（委员会裁决的三步全做）：
1. **快照** ✅（前端只查 `streams`；能写出的类型 = `RECORD_TYPE_REGISTRY` 的 21 个，
   20 个有 `project_id`、1 个没有）；
2. **补已知** ✅ —— 注册表**从 `RECORD_TYPE_REGISTRY` 派生**（新文件
   `app/services/lineage_registry.py`）⇒ **不手写第二份**；pk 列用
   `inspect(model).primary_key[0].name`；**键 = `model.__name__`**（写入方写进
   `data_lineage.record_type` 的就是**类名** ⇒ registry 的 5 个非类名键
   **抄不得**，抄了就永远匹配不上）；`streams` **单独登记**（入口专用键）；
3. **未知 fail-closed** ✅ —— 未登记的 `record_type` ⇒ **404**（与「记录不存在」
   **逐字同形**）⇒ 不再是「可枚举信号」（此前 `/upstream` 对未知类型返 200+[]）。

**顺带**：① `/lineage/streams/{id}/graph` 补「**按源引用查**」（`source_ref_type='Stream'`）
+ **合成 root**（确定性 uuid5 · 10 字段与真实 root **同形**）；
② 血缘 graph 响应改**具名 schema** `LineageGraphResponse {root, upstream, downstream}`
（**三键形状不变** ⇒ 前端零改动）。

**证据**：`tests/api/v1/test_lineage_by_source_ref.py`（33 例 · 含 20 个已登记类型
的**参数化**跨项目 404 + 本项目 200 对照 + 镜像测试）+ 前端 4 例。

**现状**（2026-11-10 · ce-code-review 的 **#6 rejection** 的残余 · 委员会要求登记）：

`app/api/v1/lineage.py::LINEAGE_GUARDED_RECORD_TYPES` 只有两项
（`PipingResult` / `streams`）⇒ **未登记的 `record_type` 直接跳过守卫**
（fail-open）。

⚠️ ce-code-review 把「fail-open」判为 **pre-existing**（改前是
`if record_type != "PipingResult": return`）⇒ **本批不修**（收窄了暴露面，
不是引入）。
⚠️ 但**注册表这个机制**是本批引入的 ⇒ 它**允许**新增类型被遗漏 ⇒ 这条要登记。

⚠️ 另外两个**不一致**也要一并记：
① 注册表的键**混用两种口径**（`PipingResult` 是**类名**（写入方存的就是类名），
`streams` 是**表名**）⇒ 写方用 `record.__class__.__name__` ⇒ 按表名登记的那一项
**匹配不上**写入方的值；
② 前端调的是 `/lineage/streams/{id}/graph`（表名拼写）⇒ 与写入方的类名拼写**不一致**
⇒ 物流的血缘图**永远是空的**。

**归属**：与 TODO-129（物流面之外的守卫覆盖审计）**是一对**。

**建议改法（2026-11-10 委员会裁决 = 分三步，不是二选一）**：
1. **快照**（✅ **已实测**：前端只查 `streams` 一个类型；后端能写出的类型 =
   `RECORD_TYPE_REGISTRY` 的 **21 个**，其中 **20 个有 `project_id`**、
   **1 个（`TwoPhaseResult`）没有**）；
2. **补已知** —— 把那 20 个类型补进守卫注册表 ⇒ **从 `RECORD_TYPE_REGISTRY` 派生**，
   别手写第二份；主键列用 `inspect(model).primary_key[0].name` 取，别硬编码；
   **键口径统一成写入方用的类名**（写入方写的就是类名 ⇒ 统一到类名；
   而 `streams` 是「按源引用查」的**入口键**，不是写入方的键 ⇒ 注释写明区别）；
3. **未知 fail-closed** —— 未登记的 `record_type` ⇒ 与「无血缘」**同形**的 404
   （不能成为可枚举信号）；再加一条**镜像测试**（所有能写出的 `record_type`
   都在注册表里 ⇒ 用 `RECORD_TYPE_REGISTRY` 的键参数化断言）。

⚠️ **`TwoPhaseResult` 没有 `project_id`** ⇒ 无法登记 ⇒ fail-closed 下永久 404
⇒ 另立 **TODO-138**。

⇒ 落地批次：**P9B-4 体验批 T0-D**（P1）—— ⚠️ 成本从「半天」升到「**一天到一天半**」。

## TODO-140: 「设备引用（JSONB 数组）」**是否**计入 📎×N ✅（已裁决 · 维持不计）

**裁决**（2026-11-11 · 用户裁决 **Q8 = ① 维持不计**）：「引用 📎×N」**继续不含**
设备引用 ⇒ SPEC §7.7.1 已写明（V2.15）。

**为什么没含**（四条障碍，缺一不可）：
1. **装的是 SID 字符串、不是 UUID** —— `sim_unit_op_results.feed_streams_json` 等
   4 个 JSONB 列里是 **PRO/II 的 stream tag**（`proii_parser.py:889/1014`）
   ⇒ 落到 `streams` 上只能按 `stream_name` **字符串 join**
   （`stream_name` 的唯一约束是 `(project_id, stream_name)` ⇒ 必须同时带项目条件）；
2. **设备结果表没有 `project_id`** ⇒ 要绕 `import_id → sim_imports.project_id`；
3. **JSONB 数组无索引** ⇒ `jsonb_array_elements_text` 是**全表扫**
   ⇒ 列表页**每行每次请求**都要算；
4. **口径未定义** —— 「进料 / 出料 / 塔侧线 / 计算器序列」各自算不算，
   要**逐设备类型**定。

**触发条件**（翻案）：用户问「这条物流被哪些设备用了」⇒ 重新评估 ⇒ 那时做成
**详情页「设备连接」Tab 的反查**（单条查询、允许慢、允许人工核对），
**不是**列表页的每行计数。

⇒ 归属：独立技术债（**已裁决 · 触发式重开**）。

## ✅ 2026-11-12：P9B-4 评审修复批 —— 19 条 finding 全部闭环

**触发**：用户「开始按队列修复」⇒ 把 `ce-code-review` 报告
（`docs/ce-code-review/20261111-181548-7b8a5dca/report.md`）+ `hermes`
（GLM-5.2 跨模型对抗审查）的 **19 条** finding 全部落地。

**用户裁决（4 条）**：血缘角色 = **沿用 streams 白名单**；停用覆盖面 =
**全部补齐**（WS 投递路径复检 + `current_user` 也判）；CSV 导出 = **加「引用」列**；
批末 = **重跑一次** gstack 浏览器回归。

| # | 修了什么 | 怎么验的 |
|---|---|---|
| 1 | 前端不认 `USER_DISABLED` ⇒ 停用用户**带在手 token 卡在任意业务页**、永不回登录页 ⇒ 加进 `SESSION_OVER_CODES`（+ 同形状的 `REFRESH_REVOKED`） | 新增 `tests/api/session_over_codes.test.ts`（5 例，含**二次认证失败不许登出**的对照组）RED→GREEN |
| 3 | 血缘三端点**绕过物流角色门** ⇒ `VIEWER`/`REVIEWER`/`CHECKER` 从 `GET /streams/{id}` 拿 403 却能从血缘端点读物流字段 ⇒ 统一 `require_roles`（**在项目守卫之前** ⇒ 不泄漏存在性） | `test_lineage_endpoints_use_the_streams_role_whitelist`（3 角色 × 3 端点）RED→GREEN |
| 4 | 同一行血缘在兄弟端点**两种表示**（`Z` vs `+00:00`）⇒ 三端点统一 `LineageNode` 具名 schema | `test_same_lineage_row_has_one_representation_across_endpoints` RED→GREEN |
| 6 | WS 长连接是「停用即刻」的**例外**（握手只查一次）⇒ **投递前复检**账号状态 ⇒ 停用 ⇒ 关连接 + 不投递 | 新增 `_make_sink()` + 两条用例（停用 ⇒ 不投递且关连接 / 正常 ⇒ 照常投递）RED→GREEN |
| 7 | 握手期 DB 故障**不是** `PcsError` ⇒ 逃出处理器 ⇒ **裸 500 且无日志** ⇒ 加非 `PcsError` 兜底（记日志 + 同形关连接） | `test_ws_handshake_db_failure_closes_instead_of_500` RED→GREEN |
| 8 | 部署期断言在 mock 路由**已挂载但对 OpenAPI 隐身**时**报绿** ⇒ 断言**另看路由表**（递归展开懒挂载 + 累加 prefix） | `test_production_with_mock_route_hidden_from_openapi_still_fails_startup` RED→GREEN |
| 9 | fail-closed 守卫让 **PSV 血缘永久 404**（`PsvResult` 不在 `RECORD_TYPE_REGISTRY` —— 那张表是**表枚举**不是写入方清单）⇒ 显式登记 + 加**不依赖那张表**的契约测试 | `test_every_calc_result_model_is_registered_in_the_guard` + `test_psv_result_lineage_is_queryable` RED→GREEN |
| 10 | 「判定只在一处」是**假的**（比较散在**三处**：每请求 / 登录 / AD 同步）⇒ 抽出共享谓词 `is_disabled_status()` + 源码扫描的**棘轮测试**（`== UserStatus.DISABLED` 在 `app/` 里只许出现一次） | `tests/services/test_user_status_service.py`（9 例）RED→GREEN |
| 11 | 「未登记类型」与「记录不存在」的 404 **逐字同形**没被钉住 ⇒ 三端点各一条 | `test_unknown_record_type_404_*` RED→GREEN |
| 13 | 账簿（`TODOS.md` + `buglog.json`）写「**合并**」而代码是「**覆盖**」⇒ 下一个读账簿的人会把合并恢复回去 ⇒ 两处改口径 + `fix_commit` 指向 `4a8e882` + 补**覆盖的代价** | 账簿复核（本条本身即文档） |
| 14 | `admin_users` docstring 还写「在手 access 仍可用 30 分钟」⇒ 与 ADR-0046 §⑤ **矛盾** ⇒ 改成「停用即刻 / **角色变更**不即刻」 | 文档复核 |
| 15 | 守卫的返回值被丢弃、行被重查 ⇒ 把守卫返回的行传下去（省一次查 + 删掉不可达的 404 分支） | 由 #4 的用例覆盖 |
| 16 | `current_user` **不判账号状态** ⇒ `GET /auth/me` + 6 个 `GET /meta/*` 对停用用户**照样 200** ⇒ 前端会话自查返回「有效」⇒ **僵尸会话** ⇒ `current_user` 改 async + `Depends(get_db)` | 新增 `tests/api/v1/test_disabled_user_endpoints.py`（7 例，含**无行 ⇒ 放行**与**正常用户不受影响**两条对照组）RED→GREEN |
| 20 | 刷新列表失败被报成「**批量提交失败**」（而那批其实已提交成功）⇒ **两个错误域**：提交失败仍抛，刷新失败吞掉（不清摘要、不 rethrow） | `useStreamBatchSubmit.test.ts` 新增一例 RED→GREEN |
| 23 | 删除被**下游物流**引用的物流 ⇒ 撞 FK（无 `ondelete`）⇒ `IntegrityError` **不是** `PcsError` ⇒ **裸 500** ⇒ `_collect_references` 补第三张表 + `commit()` 兜 `IntegrityError`→409 | `test_delete_blocked_when_downstream_stream_references` RED→GREEN（SQLite 不强制 FK ⇒ 服务层缺口先显形） |
| 24 | WS 拒绝原因在**真实传输**里**不可见**（accept 前 close ⇒ HTTP 403）⇒ 选**最小方案**：原因**写日志** + docstring **不再**承诺客户端可区分 | 文档复核（见下方「已知边界」） |
| 25 | **并发首次登录** ⇒ 两个请求同时「SELECT 见空」⇒ 都 INSERT ⇒ 输家撞唯一约束 ⇒ **裸 500**（偶发 ⇒ 极难复现）⇒ 撞车 ⇒ 回滚 ⇒ 重读 ⇒ 照常签发 | `test_concurrent_first_login_race_does_not_become_a_500` RED→GREEN |
| 26 | `StreamListPage` 模块 docstring 说「引用列本批不渲染」，而**同一文件里就渲染着** ⇒ 改成实况 | 文档复核 |
| 27 | CSV 导出**漏「引用」列** ⇒ 导出件与屏幕所见不一致 ⇒ 表头 + 数据行补「引用」（导出用 **0**，不用表上的「—」⇒ Excel 能求和） | `StreamListPage.test.tsx` 新增一例（拦 `createObjectURL` 取 Blob）RED→GREEN + **浏览器实测**导出文本 |

**批末回归**：`gstack` 浏览器回归**重跑**（评审 #2 指出的缺口：上一份报告跑在
批末前两个提交上）⇒ **8 条路由全绿 · 控制台 0 error · 网络 0×404/0×500**
⇒ 导出实测含「引用」列且**逐条与表里的 📎N 一致** ⇒ 血缘 Tab 时间戳已是 `Z`
⇒ 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-12-p9b4-review-fixes.md`
（批末 HEAD `4032617`）。

**基线**：后端 **5662 passed**（+39）· 前端 **116 files / 1053 tests**（+7）·
裸载荷 **71**（未涨）· **零迁移**。

⚠️ **两条诚实边界**（**不是**缺陷 ⇒ 写进文档，不再假装已解决）：

1. **WS 拒绝原因只对日志可见** —— ASGI 规定 accept 前的 close 被服务端当成
   **HTTP 403 握手拒绝** ⇒ close code（1008）与 reason（`USER_DISABLED` 等）
   **到不了客户端** ⇒ 每种拒绝在客户端看来**完全一样**。
   ⚠️ Starlette 的 `TestClient` 却把它还原成 `WebSocketDisconnect(1008)`
   ⇒ **测试观察到的是部署里不存在的拒绝语义**。
   ⇒ 要让原因**真正**到达客户端必须**先 accept 再 close** ⇒ 那是**传输层变更**
   （客户端会看到「连上了又断」）⇒ **独立设计裁决**，不在本批顺手做。
   ⇒ **已登记 TODO-144**（含两个选项与触发条件）。
2. **遗留账号行**（`user_id` ≠ 派生值 · **TODO-137**）上，登录路径（按 username）
   与每请求路径（按 `user_id`）**会给出相反结论** ⇒ 停用的遗留账号
   **登录被拒、手里的 token 却还能用** ⇒ 已写进
   `app/services/user_status_service.py` 的模块 docstring + ADR-0046 §⑤
   + 一条钉住的测试 ⇒ **已登记 TODO-145**（首选：随 TODO-137 的迁移一并消失）。

---

## TODO-149: P10-B 开工前先量一次「18 个 E2E 场景的种子数据规模」 ✅ 已答（2026-11-13）

**结论（不必再量）**：**种子不扩量** —— 缺的**不是数据规模，是角色维度**。

**理由**（P10-B 计划 `docs/superpowers/plans/2026-11-13-p10-batch-b-fullflow-e2e.md`）：

- **计算链的输入写在场景里**（与现有单测的合成输入同源）⇒ 种子**不灌**输入
  ⇒ 种子规模与「要跑几个计算域」**解耦** ⇒ 场景加到 18 个，种子**一行都不用加**。
  ⚠️ 因此**不取** `sample/` 的真实 PRO/II 工程（不入 git ⇒ 别的机器没有 ⇒ 车道不可移植）。
- 种子真正要补的是 **角色矩阵**：6 个用户（全局角色各异）× **项目内**角色各异
  ⇒ 权限矩阵（AUTH-E2E-01~10）才有东西可测
  ⇒ 现种子的项目内角色**统一 `DESIGNER`** ⇒ 权限矩阵**测不出来**。
- 种子只造**起点态**（DRAFT 记录 / DRAFT 交付物 / 签署矩阵）⇒ 其余状态由场景
  **走真实端点**推进 ⇒ 否则 E2E 只是「断言一个摆好的状态」。

⇒ 实现落在**新脚本** `scripts/seed_e2e_flows.py`（T2）⇒ 现有
`scripts/seed_e2e_data.py`（冒烟级，服务真后端 Playwright 通道）**不动**。

---

## TODO-156: PRO/II 解析器**不抽组成** ⇒ 导入的物流**进不了计算链** 🟡

**现状**（2026-11-16 · P10-B 的 E2E-002 撞出来的）：

`app/services/import_service.py:135` 明写：「**PRO/II parser 当前不提取 composition**
（SIM-10 MVP 仅 T/P/flow/phase 落库）」⇒ 导入出来的物流 `composition_json is None`
⇒ ⇒ **计算链的入口不收**（flash 那条路要求有组成）
⇒ ⇒ **「导入 ⇒ 直接算物性」这条路今天走不通**。

**为什么重要**：SPEC §3.2.2 的 E2E-002 写的是「导入 ⇒ 物性补全」
⇒ 现在只能**拆两段**测（导入段 + 物性补全段）⇒ **中间那一环没被覆盖**。

**何时做**：**P10-C 或 P10-F**（与「PROII 解析补组成」一起做）
⇒ 补法：解析 `.inp` 的组分表 ⇒ 写进 `composition_json`（摩尔分率）
⇒ ⚠️ 注意组成门禁（`app/api/v1/streams.py::_composition_gate`）要求
**100±0.5%** ⇒ 解析出来的摩尔分率必须归一 ⇒ 否则送审直接 422。

**归属**：**P10-C · 前端收口子批**（人裁决 2026-11-18 · `docs/superpowers/plans/2026-11-18-p10-c-frontend-closure.md`）
⚠️ **本条是后端项**（PRO/II 解析器）⇒ ⇒ **搭车**该批收口（批内单列）。

### ✅ **已关闭 · 2026-11-19 · P10-C · T4 · `bbea848`**（人裁决：**「我补 CAS 号并标注待确认」**）

⇒ ⇒ **链路打通**：`.inp` 的 `COMPOSITION(M|W)` ⇒ ⇒ **`{CAS: 摩尔分率}`**
⇒ ⇒ 落进 `composition_json` ⇒ ⇒ 送审的组成门禁（100±0.5%）能过
⇒ ⇒ 「导入 ⇒ 直接算物性」这条路**通了**。

⇒ ⇒ **四个必须记住的点**（都是踩出来的）：

1. **基准（M / W）必须保留** —— PRO/II 的 `COMPOSITION(M)` 是**摩尔**分率、
   `COMPOSITION(W)` 是**质量**分率 ⇒ ⇒ 丢掉它 ⇒ ⇒ 质量分率被当成摩尔用
   ⇒ ⇒ 组成**完全错** ⇒ ⇒ 解析器此前**把 M/W 标记丢了**（本批补上）。
2. **数值是百分数**（0~100）⇒ ⇒ 不是 0~1 的小数 ⇒ ⇒ 用之前先 /100。
3. **「宁可没有组成，不要错组成」** —— **有一个组分认不出来 ⇒ ⇒ 整个组成为空**
   （`composition_json = None`）+ 告警写明是哪些组分
   ⇒ ⇒ 缺一个组分的组成送进闪蒸 ⇒ ⇒ 算出**错**的结果 ⇒ ⇒ 比没组成危险得多。
4. **归一是必要的** —— 样例里原始和**不是** 100（`sample/dmc.inp` 的 S18 =
   99.9648%）⇒ ⇒ 归一到 1.0 后才过门禁（⇒ ⇒ 门禁判的是「录入者填的组成
   自洽吗」，而导入的组成是**机器算出来的**）。

⇒ ⇒ **新增**：`app/services/component_cas.py`（规范名 → CAS · **域数据**）·
`app/services/proii_composition.py`（换算 · 归一 · fail-closed）·
`tests/fixtures/proii/sample6_composition/`（含 M / W / 认不出的组分三种流）·
`tests/services/test_proii_composition_mole.py`（8 例）。

⇒ ⇒ **变异自证**（三条各自变红）：丢基准 ⇒ 解析器那条红 · 不落组成 ⇒ 导入那条红 ·
去掉 fail-closed ⇒ 「认不出 ⇒ 整条作废」那条红。

⇒ ⇒ ⚠️ **CAS 号待工艺室确认** ⇒ ⇒ 已登记 **TODO-196**（10 个 DMC 专用组分）。

## TODO-157: 前端**没有设备清单页**（`/equipment-list` 有端点无页面） 🟡

**现状**（2026-11-16 · P10-B 的 T7 撞出来的）：

后端有 `GET /api/v1/equipment-list`（`app/api/v1/equip_list.py`）· 种子也造了
设备（`P-101A/B`）⇒ 但**前端没有对应页面** ⇒
`src/types/api.d.ts` 里有生成的类型、**没有任何组件消费它**
⇒ ⇒ 「设备一览」页（`/config/asset-list`）列的是 **`ConfigAsset`**
（配置资产：公式/模板/系数表），**不是 `EquipmentList`（设备台账）**
⇒ ⇒ 两条「设备」概念在 UI 上**只有一条可见**。

**为什么重要**：P10-B 的 T7 原计划有一条「设备表：种子设备可见」的 UI 流
⇒ 改不成（页面不存在）⇒ 登记为 D36 ⇒ 设备台账这条线**前端没入口**。

**何时做**：**P10-C**（补一页设备台账，或明确「设备一览 = ConfigAsset」
且设备台账只走 API）⇒ 补的话要定：列表字段（位号 / 类型 / 厂家）·
项目作用域（`equipment_type_project_id`）· 与「冷却水子表」「换热器」
里手填 `equipment_tag` 的关系。

**归属**：**P10-C · 前端收口子批**（人裁决 2026-11-18 · `docs/superpowers/plans/2026-11-18-p10-c-frontend-closure.md`）

### ✅ **已关闭 · 2026-11-19 · P10-C · T3 · `bbea848`**（人裁决：**① 补一页设备台账**）

⇒ ⇒ 新页 `/equipment-list`（菜单「设备台账」**独立成组** ⇒ ⇒ 与「设备一览」
`/config/asset-list`（`ConfigAsset` 配置资产）**分开** ⇒ ⇒ 两条「设备」
概念在 UI 上**都可见**了）。

⇒ ⇒ **列表字段**（**以契约为准**）：位号 / 类型 / 名称 / 描述 / 厂家 / 型号 /
来源 / 采购状态 / 安装位置 / 设备状态 / 签署状态
⇒ ⇒ ⚠️ SPEC §7.13 里的「**包号**」「**单元**」「**计算状态**」**契约里没有**
⇒ ⇒ **不编**（编出来 = 幽灵列）⇒ ⇒ 登记 SPEC 修订（NOTE §6）。

⇒ ⇒ **项目作用域**：页面走 `useProjectScope` ⇒ ⇒ 拿**真** project id 调
`GET /equipment-list?project_id=…` ⇒ ⇒ **不是**占位常量。

⇒ ⇒ ⚠️⚠️ **顺带补上两个跨项目洞**（本批发现 · 建页时撞出来的）：
① **跨项目读**：`GET /api/v1/equipment-list` 此前**只有角色闸** ⇒ ⇒ 任何
DESIGNER / PROCESS_CONTROLLER 都能列**全部项目**的设备台账 ⇒ ⇒ 现在：
传 `project_id` ⇒ 该项目必须对我有授权（否则 **404**）⇒ 不传 ⇒ 只返回
**我有授权的项目**的设备（SYSTEM_ADMIN 全局 bypass）。
② ⚠️⚠️ **跨项目写**（**更严重**）：**sync** 的写入落在**源记录的 `project_id`**
上（`sync_from_source` 用的是它）⇒ ⇒ 而单条 sync 此前**只**查了
**equipment 行**的项目 ⇒ ⇒ 源记录在**别的**项目 ⇒ ⇒ **写进别的项目**
⇒ ⇒ **与 TODO-180「写面授权判 A、行落进 B」同形** ⇒ ⇒ bulk-sync 更是
**完全没查** ⇒ ⇒ 现在：单条 ⇒ ⇒ 无权 ⇒ **404**；bulk ⇒ ⇒ 逐条预检 ⇒
无权 ⇒ 标 `failed` 且**不写**。

⇒ ⇒ **教训**：写面守卫要判「**行实际落到哪儿**」⇒ ⇒ 不是判「请求里说的那个 id」。

⇒ ⇒ 8 例新测试（`strict_client`）+ **变异自证**（删读授权 ⇒ 3 例红 ·
删单条 sync 守卫 ⇒ 1 例红 · 删 bulk 预检 ⇒ 1 例红）。

⇒ ⇒ **证据**：前端 7 例页面测试 · 后端 8 例守卫测试 · 真后端扫描加了
「**种子设备 `P-101A/B` 可见**」的断言 ⇒ ⇒ 一条断言同时验了
真端点 + 项目作用域解析 + 页面渲染。

## TODO-159: 前端调用了**不存在的端点**的 3 个页面（真后端下打不开数据） 🟠

**现状**（2026-11-16 · P10-B 的 T8 路由扫描撞出来的）：

真后端通道（`--project=real-backend`）逐条走完 **44 条路由** ⇒ 三处请求
**404**（⇒ 页面拿不到数据、只能显示错误）：

| 页面 | 前端请求的端点 | 状态 |
|---|---|---|
| 管道一览表 `/pipe/line-list` | `GET /projects/{id}/pipe-line-list` | **404** |
| PMS 规格 `/pms` | `GET /projects/{id}/pms` | **404** |
| BEDD 文档 `/bedd` | `GET /projects/{id}/bedd` | **404** |

⚠️ **既有缺口**（不是 P10-B 引入的）⇒ mock 通道里 **MSW 有 handler** ⇒
一路绿灯 ⇒ **只有真后端通道能抓到**（与 bug-2169 同形）。
⇒ ⇒ 这三个页面的数据源**要么端点要补、要么前端该指向既有端点**
⇒ **先查契约**（`docs/openapi.json` 里有没有等价端点）⇒ 有 ⇒ 改前端指向；
没有 ⇒ 补后端端点（或明确「这三页是占位」并在前端说明）。

**何时做**：**P10-C**（前端补齐批次）⇒ 补完把 TODO 里的断言**加回**
`e2e/real_backend_route_sweep.spec.ts`（现在只打印不断言 ⇒ 故意留的）。

**归属**：**P10-C · 前端收口子批**（人裁决 2026-11-18 · `docs/superpowers/plans/2026-11-18-p10-c-frontend-closure.md`）

### ✅ **已关闭 · 2026-11-19 · P10-C · T2 · `75cece5`**

**查契约的结论**（`pcs-backend/docs/openapi.json`）⇒ **三个端点都不存在**
⇒ ⇒ 「改前端指向」这条路走不通（`GET /records/piping` 只返 5 字段，
管道一览表要 43 列）⇒ ⇒ 分两种处置：

| 页面 | 处置 | 依据 |
|---|---|---|
| `/pipe/line-list` | **补后端端点** `GET /projects/{project_id}/pipe-line-list` | 数据**确实存在**：`piping_results`（管道记录的**唯一真相源**）⇒ ⇒ 列清单 = **SPEC §7.11.2 的 43 列**逐条对应 ⇒ ⇒ 不再是「前端编的一份形状」 |
| `/pms` | **明确占位**（不发请求） | 后端**没有** PMS 实体与端点 ⇒ ⇒ 最接近的 `pipe_classes`（管道等级）**是另一个东西** ⇒ ⇒ 拿它冒充 = 答非所问 |
| `/bedd` | **明确占位**（不发请求） | `projects.bedd_json` 这一列**存在**，但**没有任何写入路径**（全仓只有建表迁移提到它）⇒ ⇒ 补出来的端点**永远返回空** ⇒ ⇒ 「看起来有、其实永远空」比没有更坏 |

⇒ ⇒ **前端同时改了**：
1. 新增 `useProjectScope` hook ⇒ 从 `GET /workspaces` 解析**真** project id
   （**不再用**占位常量 `00000000-…-0001` ⇒ 那**不是真项目**）
2. `PipeLineListRow` 改成**契约类型**（此前是前端手写的 25 列，
   含 4 个**后端根本没有**的列 ⇒ 幽灵字段）
3. PMS / BEDD 两页**明写**「数据源尚未接入」（占位说明 + 依据）
4. 真后端扫描的**白名单删掉 TODO-159 那三条** ⇒ ⇒ 白名单现在**是空的**

⇒ ⇒ **证据**：后端 5 例新测试（含变异自证：删授权 ⇒ 2 例红）·
前端 5 例路由测试 + 4 例 hook 测试 · vitest 1082/1082 · typecheck / lint clean。

⇒ ⇒ **连带修掉一个三年前的洞**：`tests/mocks/handlers.test.ts` 的
「devOnly ∩ 契约」棘轮**直接拿 MSW 的 `:param` 路径**比契约的 `{param}` 路径
⇒ ⇒ **永远不相等** ⇒ ⇒ 凡是用 `:param` 写的 mock 端点，**这条棘轮看不见**
⇒ ⇒ 补了路径归一化 ⇒ ⇒ **多出 14 条**「已进契约却没 ajv 校验」的端点
⇒ ⇒ 登记为 **TODO-193**（欠账不许悄悄消失：清单里少一条就红）。

## TODO-160: 物性/许用应力/毒性三页**首屏 422**（空查询打后端） 🟡

**现状**（2026-11-16 · 同一次扫描）：

`/common/properties` · `/common/stress` · `/common/toxicity` 三个页面**首屏**
就发一个**空查询** ⇒ 后端 **422**：

- `GET /api/v1/common/materials/search` → 422
- `GET /api/v1/common/allowable-stress` → 422
- `GET /api/v1/common/safety` → 422

⇒ 页面首屏就是错误态（用户得先填条件才有数据）⇒ 至少是**噪声**，
也可能是**契约形状错了**（前端没传后端要的必填参数）。

**何时做**：**P10-C** ⇒ 要么前端首屏**不发请求**（等用户填条件），
要么前端按契约补参数（⇒ 先对 OpenAPI）。

**归属**：**P10-C · 前端收口子批**（人裁决 2026-11-18 · `docs/superpowers/plans/2026-11-18-p10-c-frontend-closure.md`）

### ✅ **已关闭 · 2026-11-19 · P10-C · T1 · `ba312b9`**

**对 OpenAPI 的结论**（`pcs-backend/docs/openapi.json`）⇒ 三个端点的
必填参数是：

| 端点 | 必填参数 | 返**单个**还是**数组** |
|---|---|---|
| `GET /common/materials/search` | `keyword`（min_length=1） | 数组（但后端 `search_chemical` **单命中** ⇒ 最多 1 条） |
| `GET /common/allowable-stress` | `material` + `temp_c` | **单个对象**（插值结果） |
| `GET /common/safety` | `cas` | **单个对象** |

⇒ ⇒ 走「**首屏不发请求**」那条（= TODO-160 的第一个选项）⇒ ⇒ 三页改成
「**填条件才查**」（300ms 防抖）⇒ ⇒ 首屏**零请求** ⇒ ⇒ 没有 422。

⇒ ⇒ **顺带发现两处形状错**（此前没被发现，因为请求**从来没成功过**）：
`allowable-stress` 与 `safety` 返的是**单个对象**，而前端当**数组**用
⇒ ⇒ 页面把单条包成 1 行喂给同一张表 / 同一张分组卡片。

⇒ ⇒ **MSW mock 同步收紧**（此前它**无视**参数、永远返整表 ⇒
「替身比被测物更宽容」⇒ ⇒ 前端漏传参数在 mock 通道里**看不出来**）
⇒ ⇒ 现在：缺参数 ⇒ **422**、命中不到 ⇒ **404**、许用应力照抄后端的
**线性插值** ⇒ ⇒ mock 不再比真后端宽容。

⇒ ⇒ **证据**：3 个页面测试重写（断言**调用参数** ⇒ 漏参数必红）
+ **变异自证**（删早退 / 改参数 ⇒ 6 条断言转红）· vitest 1082/1082。

⇒ ⇒ **SPEC 修订已登记**：`docs/PCS-NOTE-SPEC-7.8-三查询页改为查询驱动-2026-11-19.md`

## TODO-164: **默认单测车道**连了**开发库**与**真 Redis** ⇒ ⇒ 违反「单测车道绝不碰开发库」 🔴

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T3）—— **关闭**：默认车道**零连真 PG**（`pg` 标记用例只在车道跑）· 详见本文件末尾「F4-PRE 裁决表」。


**现状**（2026-11-17 · P10-F 计划评审期间**实测**发现）：

跑默认车道 `cd pcs-backend && uv run pytest -q` 时，用 `ss -tnp` 看这个进程的 socket：

```
ESTAB 127.0.0.1:41122 → 127.0.0.1:6379   (Redis)   ×3
ESTAB 127.0.0.1:54322 → 127.0.0.1:5432   (开发库 pcs)
```

⇒ ⇒ 那一轮跑到 **22% 就挂死 33 分钟**（41 个线程全在 `futex_do_wait`）⇒ ⇒ 已被 kill。

**根因**（读码确认）：

- `tests/conftest.py:118-119` 只把**异步**引擎换成 `sqlite+aiosqlite:///:memory:`
  ⇒ ⇒ 而 `app/db/session.py:22-39` 的**同步**引擎 `_sync_engine` 仍按 `settings.database_url`
  建连 ⇒ ⇒ 那是**开发库**（`5432`）；
- Redis 侧**没有替身**：`app/core/config.py:44` 的默认是 `redis://localhost:6379/0`
  ⇒ ⇒ `app/services/edit_lock.py:142` 与 `app/services/broadcaster.py:80,144`
  直接 `aioredis.Redis.from_url(settings.redis_url)` ⇒ ⇒ **真 Redis**。

**为什么重要**：

- CLAUDE.md 明写「**单测车道绝不碰开发库**」⇒ ⇒ 现状**违反**；
- 与 P10-B 评审 #22 的第三条**同一形状**（`_sync_engine` 是第三个未被覆写的 singleton），
  但发生在**默认车道** ⇒ ⇒ **那一侧从来没被审过**；
- 真 Redis 里的编辑锁/pubsub 会被单测写进去 ⇒ ⇒ 跨轮污染 + 依赖一个外部服务
  ⇒ ⇒ 「绿灯」不代表「这条测试自己跑得通」。

**建议改法**（见 P10-F 计划 F2-T5）：

① `tests/conftest.py` 把 `_sync_engine` 也覆写成 SQLite 同步引擎（与 `_async_engine` **成对**）；
② 把 `settings.redis_url` 指向**不可路由端口**（`redis://127.0.0.1:1/0`）⇒ ⇒ 「连了就炸」比
「查到了再判」更硬 ⇒ ⇒ ⚠️ **不新增 fakeredis 依赖**；
③ ⚠️ 若某测试因此变红 ⇒ ⇒ 说明它**依赖**真 Redis ⇒ ⇒ 该测试应迁到 `scripts/pytest_pg.sh`
那条真 PG 车道 ⇒ ⇒ 另立 TODO。

**何时做**：**P10-F 的 F2 批**（F2-T5）

**归属**：P10-F（F2）

---

## TODO-165: 依赖**真 Redis 语义**的测试该迁到 `scripts/pytest_pg.sh` 车道 🟡

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T3）—— **关闭**：21 条真 Redis 用例**自动标 `pg`** ⇒ ⇒ PG 车道 46 passed（原 7）⇒ ⇒ 覆盖回来了。


**现状**（2026-11-17 · P10-F 的 F2-T5 期间发现）：

F2-T5 要把默认车道的 `settings.redis_url` 指向**不可路由端口**
（`redis://127.0.0.1:1/0`）⇒ ⇒ 「连了就炸」比「查到了再判」更硬。

⇒ ⇒ 若某些测试因此变红 ⇒ ⇒ 说明它们**依赖真 Redis 的语义**
（编辑锁 `app/services/edit_lock.py` · 广播 `app/services/broadcaster.py` 的
pub/sub 行为）⇒ ⇒ 这类测试**不该**在默认车道跑。

**建议改法**：

① 逐条判定：该测试的断言是否**真的**需要 Redis 的行为 ⇒ ⇒ 不需要 ⇒ ⇒ **修它**（用桩）
⇒ ⇒ 需要 ⇒ ⇒ 标 `@pytest.mark.skip(reason="依赖真 Redis ⇒ 迁到 scripts/pytest_pg.sh 车道")`
② 需要真 Redis 的那几条 ⇒ ⇒ 迁到 `scripts/pytest_pg.sh`（**真 PG 车道**）里
⇒ ⇒ ⚠️ 那条车道的库是 `pcs_pgtest`，但 **Redis 是同一个 `localhost:6379`**
⇒ ⇒ ⇒ 迁移时要想清楚：是让真 Redis 也进车道锁，还是接受「Redis 不隔离」
⇒ ⇒ ⇒ **交人裁决**（建议：Redis 的写入是短 TTL 的编辑锁 ⇒ ⇒ 与库隔离的诉求不同）

**何时做**：F2-T5 落地时（届时逐条判定 ⇒ ⇒ 有几条就登记几条）

**归属**：P10-F（F2-T5 的延伸）

**2026-11-17 · F2-T5 落地时逐条判定的结果** ⇒ ⇒ **20 条用例（3 个文件）**
依赖真 Redis 语义（⚠️ 2026-11-18 实测订正：先前写的「3 处」**低估了近 7 倍**
⇒ ⇒ 两个 `real_redis` fixture 各门控**整个文件**）：

| 位置 | 用例 | 依赖什么 |
|---|---|---|
| `tests/api/v1/test_ws_notifications.py` | `test_ws_accepts_a_valid_token` | WS 握手要**发**通知 ⇒ 要真 Redis 的 pub/sub |
| `tests/api/v1/test_ws_notifications.py` | `test_ws_delivers_notification_published_by_another_worker` | 跨进程推送（ADR-0049 §⑤ 的唯一端到端证明） |
| `tests/services/test_broadcaster.py` | `real_redis` fixture（**8 条**有效用例） | 跨进程推送 |
| `tests/services/test_edit_lock.py` | `real_redis` fixture（**11 条**有效用例） | TTL / 续期 |

⇒ ⇒ 默认车道里它们**运行期 skip**（判据 = `settings.redis_url` 是否被隔离成
不可路由端口 ⇒ `tests/lane_guards.py::require_real_redis`）⇒ ⇒
⇒ 迁到 `scripts/pytest_pg.sh` 车道时**要去掉那个 skip** ⇒ ⇒ 那一道里
Redis 是**同一个 `localhost:6379`** ⇒ ⇒ 迁移时要先想清楚：Redis 要不要也进
车道锁（编辑锁是短 TTL ⇒ ⇒ 与库隔离的诉求不同）⇒ ⇒ **交人裁决**。

⚠️ **2026-11-18 · 整支评审 I1/I2 订正**：上面那条「迁过去时去掉 skip」
**原先根本执行不了** —— 判据是「`redis_url` 是否被隔离」，而根 `conftest.py`
的隔离 fixture 是 **autouse** ⇒ ⇒ 它对 `pytest -m pg` **同样生效**
⇒ ⇒ 在车道里 `redis_url` 也被隔离 ⇒ ⇒ 去掉 skip 也没用。
⇒ ⇒ **已修**：隔离**只作用于默认车道**（判据 = 车道脚本导出的
`PCS_TEST_LANE`）⇒ ⇒ 现在「把用例标成 `pg` + 去掉 skip」是**可执行**的。
⇒ ⇒ **本条仍未完成**：那 20 条用例**一条都没标 `pg`** ⇒ ⇒ 迁移本身还没做。

⇒ ⇒ ⚠️ **默认车道剩下的真 Redis 连接**：**0**（实测 `ss` 监控）⇒ ⇒
⇒ 那 2 条 Redis 依赖的用例在**默认车道**里被跳过 ⇒ ⇒ 它们的覆盖**由
PG 车道接管**（本批**尚未**迁 ⇒ ⇒ 迁之前这段时间它们是**只跑不覆盖**的）⇒ ⇒
⇒ **本条要迁** ⇒ ⇒ 别把它忘了。

---

## TODO-166: 公司管级列表里**要不要**出现「E2E 种子管级」 🟡

**现状**（2026-11-17 · P10-F 的 F1-T3 期间发现）：

评审 #17 要求把种子管级的 `source` 从契约外的 `"E2E_SEED"` 改成契约内的
`"COMPANY_STD"`（`PipeClassBase.source` 是 `Literal["COMPANY_STD","PROJECT"]`），
否则**按 id 取那一族 500**。

⇒ ⇒ **副作用**：`PipeClassService.list_company` **固定过滤**
`source == 'COMPANY_STD'` ⇒ ⇒ 改完之后，**这行会出现在公司管级列表里**
⇒ ⇒ 前端「管子等级」页会看到一行叫「E2E 种子管级」的测试数据。

⚠️ 这是**产品决定**，不是技术债 ⇒ ⇒ **不代决**（P10-F 计划的「尚未解决的问题」#2）。

**候选处置**：

① **接受**（列表里有 E2E 种子行）⇒ ⇒ 需要前端能把它标出来（比如名字前缀 `E2E`）
② **列表过滤掉**（`list_company` 排除测试行）⇒ ⇒ ⚠️ 那要**再加一个列**
（或用 `class_id` 前缀判）⇒ ⇒ 契约面变化 ⇒ ⇒ 属另一批
③ **种子行不叫公司标准** ⇒ ⇒ 那就得**扩 `Literal`**（违反评审 #2 的裁决：
「不扩 Literal」）⇒ ⇒ **不取**
④ **E2E 车道用独立的公司管级行**（不与生产同名）⇒ ⇒ 仍会出现在列表里 ⇒ 同 ①

**何时做**：下一批（产品裁决）

**归属**：P10-F（F1-T3 的延伸 · 交人裁决）

### ✅ 已裁决（2026-11-18 · 人裁决）—— **接受现状**

⇒ ⇒ **选项 ①**（接受）⇒ ⇒ **不改代码**。

**理由（人裁决时给的事实）**：

| 环境 | 影响 |
|---|---|
| 开发库 `pcs` | **零影响**（实测：**没有**这行 ⇒ 公司管级列表只有 `CS-STD` 一行） |
| `pcs_pgtest`（真后端通道 / E2E 车道） | 多一行「E2E 种子管级」（名字自带 **E2E** ⇒ 一眼可辨） |
| 生产 | **零影响**（生产不跑这个种子脚本） |

⇒ ⇒ 「公司标准列表永远干净」这件事**目前没有机制保证**（选项 ③ 要动契约 ⇒ 属另一批）
⇒ ⇒ 若将来公司管级列表要进**客户演示**，再走选项 ③。

⇒ ⇒ 另两个选项**明确不取**：②（改 `source="PROJECT"`）语义更歪（项目派生实际在
`project_pipe_classes` 表）且这行任何列表端点都看不到 ⇒ 等于躲起来；④（扩 Literal）
**违反评审 #2 的裁决**。

---

## TODO-168: 默认车道的**漂移守卫**仍连**开发库**（只读） 🟡

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T3）—— **关闭**：5 个漂移守卫全部离开默认车道（3 个标 `pg` · 1 个改指车道库 · 1 个本就 pcs_test 门）。


**现状**（2026-11-17 · P10-F 的 F2-T5 实测）：

F2-T5 把默认车道的**应用侧**连接全部隔离了（同步引擎单例 ⇒ SQLite ·
Redis ⇒ 不可路由端口）⇒ ⇒ 实测（`ss -tnp` 监控整轮跑）**仍有 15 条**到
`127.0.0.1:5432`（开发库 `pcs`）的连接 ⇒ ⇒ 来源是**一批「查真库 schema」的
漂移守卫**：

- `tests/models/test_sim_tower_model.py`（`create_engine(get_settings().database_url)`
  ⇒ 查 FK）
- `tests/models/test_streams_sim_fields.py`（查列）
- `tests/models/test_sim_unit_op_model.py`
- `tests/services/psychro/test_schema_drift.py`
- `tests/test_sqlite_check_constraint_overrides.py`

⚠️ **全是只读**（`information_schema` 查询）⇒ ⇒ **实测开发库没有被写入**：
查 `pcs` 库里最新的 E2E 种子行与 `RBAC_DENIED` 审计行，时间戳都是
**2026-11-12**（P10-A/P10-B 时代）⇒ ⇒ **本批（11-17/18）零写入** ✓。

**建议改法**：这些守卫**本来就该**按 `CLAUDE.md` 的惯例跑在 **`pcs_test`**
（对齐后的真库）⇒ ⇒ ① 加 `_ONLY_PCS_TEST` 跳过标记（与
`tests/models/test_orm_db_drift.py` 同款）⇒ ⇒ ② 或者在默认车道里把
`settings.database_url` 指向 `pcs_test`（**只读** ⇒ 安全）⇒ ⇒
⇒ **二选一** ⇒ ⇒ 都会让默认车道**零**连开发库。

**何时做**：下一批（**不阻塞** F2-T5 ⇒ ⇒ 因为是只读的 ⇒ ⇒ 没有污染）

**归属**：P10-F（F2-T5 的延伸 · 残留）

---

## TODO-169: **FORMAL 工作区是否必然属于一个项目**？要不要 **PERSONAL 工作区**这种形态？ 🟡

**现状**（2026-11-18 · P10-F 整支评审 I5 期间发现）：

主计划的「尚未解决的问题」#3 写的是：**#24 的产品决定**（FORMAL 工作区
**要不要**回填 `project_id`）⇒ ⇒ **交人裁决** ⇒ ⇒ **F2-T2 默认**只补
`owner_id`（保留「无项目工作区」的形态供测）⇒ ⇒ **回填登记 TODO**。

⚠️ **执行时选了执行者那一支**（账簿 Task 6 的 Ruling「本批**照做**」）
⇒ ⇒ 于是「FORMAL 归属一个项目」这条**产品语义**被写进了种子脚本，
⇒ ⇒ 而**计划要求的「回填登记 TODO」没做** ⇒ ⇒ 本条就是那个漏掉的登记。

**现在的代码事实**（`scripts/seed_e2e_flows.py`）：

| 工作区 | `workspace_type` | `project_id` | 归属 |
|---|---|---|---|
| `FLOW_WORKSPACE_ID` | `FORMAL` | ✅ 回填（种的项目） | 业主项目 |
| `FLOW_PERSONAL_WORKSPACE_ID` | `PERSONAL` | ❌ 空（**无项目**） | alice 个人 |

⇒ ⇒ 仪表盘那条「**选到没有项目的工作区 ⇒ 面板不渲染**」的路径
⇒ ⇒ **靠 PERSONAL 这行才测得了** ⇒ ⇒ 这条路径**目前是被测到的**。

**为什么必须人裁**（机器判不了）：

① 真实产品里 **FORMAL 工作区是不是必然有项目**？⇒ ⇒ 如果「不是」，
   ⇒ ⇒ 当前实现把种子里的 FORMAL **强制**绑到项目 ⇒ ⇒ 与真实语义不符
   ⇒ ⇒ 真后端通道测出来的行为**不代表**真实产品。
② **要不要引入 PERSONAL 这种工作区形态**（真实产品里存在吗）？
   ⇒ ⇒ 如果不存在 ⇒ ⇒ 种子造它就是**造了一个假形态** ⇒ ⇒
   ⇒ ⇒ 那条仪表盘路径**测不到真实形态**（测了个不存在的东西）。
③ 两者都要「**没有项目的工作区**」这个形态吗？⇒ ⇒ 那是**第三种**形态。

**建议处置**（**不代决**）：

① 确认真实产品的工作区形态清单 ⇒ ⇒ 再决定种子造哪几种
② 若「无项目工作区」只该是 **PERSONAL** ⇒ ⇒ 现在的实现**就是对的**
   ⇒ ⇒ 本条改为「已确认 · 登记语义」并把结论写进 `CONCEPTS.md`
③ 若 FORMAL 也允许无项目 ⇒ ⇒ 种子要**再造一个 FORMAL 且无项目**的工作区
   ⇒ ⇒ 并让仪表盘那条断言覆盖**两种**形态

**何时做**：产品裁决批（**不阻塞** P10-F ⇒ ⇒ 当前实现自洽且可测）

**归属**：P10-F（F2-T2 的延伸 · **交人裁决** · 补主计划「尚未解决的问题」#3 的登记）

### ✅ 已裁决（2026-11-18 · 人裁决）—— **FORMAL 必然有项目；无项目的就是 PERSONAL**

⇒ ⇒ **选项 ①** ⇒ ⇒ **零代码改动**（当前实现**正确**）。

⇒ ⇒ 该语义已写进 **`CONCEPTS.md` 的「Workspace project binding」**段
（连同「为什么它是结构性的」两条：`Project.workspace_id` NOT NULL ⇒ 工作区先建；
`workspaces.project_id` 是 FK ⇒ 绑定只能在项目建好之后写）。

⇒ ⇒ 裁决同时**确认**了两件事：

① 种子里 FORMAL 那行**回填 `project_id`** 是**结构决定的**，不是随手定的
   ⇒ ⇒ 保留；
② 「没有项目的工作区」在产品里就是 **PERSONAL**（契约里 `workspace_type` 只有
   FORMAL/PERSONAL/TEMPORARY 三类，且 `project_id` 只对 PERSONAL 写「可空」）
   ⇒ ⇒ 种子那个 PERSONAL 工作区**不是造了个假形态** ⇒ ⇒ 保留
   ⇒ ⇒ 仪表盘那条「选了无项目工作区 ⇒ 面板不渲染」的路径**测的是真形态** ✓。

⇒ ⇒ **旁证**（既有行为，本来就站在这条裁决这边）：bug-2102 已经把
「在 **PERSONAL** 工作区建项目」改成 **422 `WORKSPACE_NOT_FORMAL`**
⇒ ⇒ 即**产品行为**本来就是「项目只能住在 FORMAL 工作区」
⇒ ⇒ 「FORMAL 归属一个项目、无项目的工作区就是 PERSONAL」与既有实现**一致** ✓。

⇒ ⇒ 另两个选项**明确不取**：②（FORMAL 也可无项目）⇒ 要再造一行 FORMAL 无项目
的工作区（改种子 + 改 E2E 断言）；③（另立第三种形态）⇒ 要改契约 Literal + 迁移 +
前后端类型 ⇒ **属另一批**。

---

## TODO-171: `DefinitionService.update` 的**写闸**没有独立断言（删掉 ⇒ 71 条全绿）🟠

✅ **已裁决 · 关闭**（2026-11-23 · F4-PRE · FP-T4）—— 写闸**已有独立断言**（`test_update_cannot_repoint_a_definition_to_an_ungranted_project` · P10-G 落地）⇒ ⇒ 不是缺口。


**现状**（2026-11-18 · F3-T2a 的**抽样变异**抓到的）：

`update()` 里有两道检查：

1. **读闸**：`await self.get(def_id, user_id)` ⇒ ⇒ `visible_clause` ⇒ ⇒
   非创建人**看不见** ⇒ ⇒ 404；
2. **写闸**：`if row.created_by != user_id: raise 404`。

⇒ ⇒ ⚠️ **变异实测**：把**写闸**整段删掉 ⇒ ⇒
`tests/api/v1/test_report_builder.py` **71 条全绿** ⇒ ⇒
⇒ `test_update_by_non_creator_gets_404` **挡的是读闸，不是写闸**
⇒ ⇒ ⇒ **写闸没有任何断言**。

⚠️ **为什么这不只是「冗余代码」**：写闸的注释写着「非创建人改 PUBLISHED 的
定义 = 绕过审批」⇒ ⇒ 它是**纵深防御** ⇒ ⇒ 今天的 `visible_clause` 让它
**碰不到** ⇒ ⇒ 但**可见性规则一旦放宽**（见 TODO-170 的 ②）⇒ ⇒ 它立刻
变成**唯一**的那道闸 ⇒ ⇒ 而那时**没有断言**守着它。

**建议改法**：补一条**只测写闸**的断言 ⇒ ⇒ 必须绕开读闸才能测到写闸
（例如：直接调 `DefinitionService.update`（不经端点的 `get`），
或用「`PUBLISHED` + `shared_with=ALL_USERS` ⇒ ⇒ 非创建人**能看见** ⇒ ⇒
改它必须被拒」这一路）⇒ ⇒ 且该断言必须**对删掉写闸敏感**（变异自证）。

**何时做**：下一批（**不阻塞** ⇒ ⇒ 现在读闸在挡 ⇒ ⇒ 无实际漏洞）

**归属**：P10-F（F3-T2a · G2）

---

## TODO-176: 默认 `client` 把**项目守卫 mock 成永远 True** ⇒ ⇒「已覆盖」的结论需要复核 🟠

✅ **已裁决 · 关闭**（2026-11-23 · F4-PRE · FP-T1）—— 默认 client 的 mock 是**设计**（对策是 `strict_client` + 台账棘轮，FP-T2 已抬真）⇒ ⇒ 不是缺陷。


**现状**（2026-11-18 · F3-T2a 期间发现 · 人裁决要求登记）：

`tests/conftest.py` 的默认 `client` fixture 把
`UserProjectService.check_user_project_access` **mock 成永远 True**
⇒ ⇒ 于是**任何**项目授权判定在它上面都是 **no-op** ⇒ ⇒
⇒ **把端点里的授权调用删掉，测试照样绿**。

⚠️ **这与 ce review #5 是同族的病**：角色闸挡在项目守卫前 ⇒ ⇒ `403 === 403`
⇒ ⇒ 项目守卫**一次都没执行** ⇒ ⇒ **测试环境的 mock 让授权判定变成空转**。

⇒ ⇒ **后果（对 F3 审计的直接冲击）**：凡是标「已覆盖」的端点，
⇒ ⇒ 若它**唯一**的断言是用默认 `client` 跑的 ⇒ ⇒ 那个「已覆盖」**是假的**
⇒ ⇒ ⇒ 「审计完成」会让人误以为授权判定**都被验证过**。

**本批已做的部分**（不阻塞，但方向已定）：

① **`tests/conftest.py` 的 `strict_client` docstring 写清楚**：
「**默认 client 不测授权**」+ 说明它是 ce review #5 同族病；
② **加了可执行的棘轮**（`tests/test_strict_client_ratchet.py`）：
「用到 `strict_client` 的测试函数数 ≥ **已审的『带项目维度』端点数**」
⇒ ⇒ 台账在 `tests/conftest.py::AUDITED_PROJECT_SCOPED_ENDPOINTS`
⇒ ⇒ **审计每推进一个带项目维度的端点 ⇒ ⇒ 必须补一条 `strict_client` 断言**
⇒ ⇒ ⇒ 棘轮才咬得紧（当前台账 = 2 ⇒ ⇒ 仓里已有 77 条 `strict_client` 断言）。

**建议改法**（**大动作 ⇒ ⇒ 不在 P10-F 修**）：

① **默认改成 `strict`**（不 mock 守卫）⇒ ⇒ 需要 bypass 的测试**显式 opt-in**
⇒ ⇒ 好处：所有守卫测试**默认**有效 ⇒ ⇒ 代价：大批既有测试要补授权行
⇒ ⇒ ⇒ **工作量按「用到项目守卫的测试」计**；
② 或者**保持现状 + 靠纪律 + 棘轮**（本批做的）⇒ ⇒ ⇒ 缺口是「纪律靠人记」。

**何时做**：下一批或更后（**不阻塞** F3 其余子批 ⇒ ⇒ 用 `strict_client` 补断言即可）

**归属**：P10-F（F3 的「测试基础设施缺口」一节 · **不进 P10-F 修复范围**）

---

## TODO-173: `config.py` 的 **8 个端点**的角色闸**没有 403 断言** 🟠

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T4）—— **关闭**：11 条端点逐条 403 断言 + AST 完整性守卫（新增带闸门的端点忘了写 ⇒ ⇒ 红）。


**现状**（2026-11-18 · F3-T2a）：

`config.py` 的 11 个端点**全部**有角色闸 `require_roles(...)` ⇒ ⇒
且资源是**公司级**（`ConfigAsset` 无 `project_id` ⇒ ⇒ docstring 明写
「公司级配置资产」）⇒ ⇒ **无跨项目越权面**（角色闸就是对的闸）✓

⚠️ **但 8 个端点的角色闸没有 403 断言**（只有 `approve` 与
`status-report` 有 ⇒ ⇒ 两条都**变异敏感** ✓）：

| # | 端点 | 角色闸行号 | 角色要求 |
|---|---|---|---|
| 1 | `POST /config/assets` | `config.py:198` | DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN |
| 2 | `POST /config/assets/{asset_id}/versions` | `:219` | 同上 |
| 3 | `POST /config/assets/{asset_id}/fork` | `:253` | 同上 |
| 4 | `POST /config/assets/{asset_id}/submit` | `:278` | 同上 |
| 5 | `POST /config/assets/{asset_id}/publish` | `:335` | **PROCESS_CONTROLLER / SYSTEM_ADMIN** |
| 6 | `POST /config/assets/{asset_id}/obsolete` | `:373` | **PROCESS_CONTROLLER / SYSTEM_ADMIN** |
| 7 | `GET /config/assets/status-report/export` | `:414` | DESIGNER / PC / SA |
| 8 | `GET /config/assets/{asset_id}/diff` | `:435` | 同上 |

⇒ ⇒ **5 / 6 最要紧**（**发布 / 作废公司级配置**的审批闸）⇒ ⇒
⇒ 删掉那两个 `require_roles` ⇒ ⇒ **测试全绿** ⇒ ⇒ 那道闸是**没有证据**的。

**建议改法**：逐条补「角色不够 ⇒ 403」的断言 ⇒ ⇒ 每条都要**对删掉
`require_roles` 敏感**（变异自证）⇒ ⇒ 建议先补 5 / 6（审批闸）。

**何时做**：下一批（**不阻塞** ⇒ ⇒ 闸在代码里 ⇒ ⇒ 只是没证据）

**归属**：P10-F（F3-T2a · A）

---

## TODO-174: 报表执行的**项目作用域**从不对执行者做授权判定（跨项目读 · **high**）🔴

**现状**（2026-11-18 · P10-F 的 F3-T2a 审计**实测取证**）：

⚠️ **实测演示**（证据在 `.superpowers/sdd/2026-11-17-p10-batch-f-production-readiness/demo-scope-gap.py`
⇒ ⇒ 跑它 ⇒ ⇒ **绿** ⇒ ⇒ 越权成立）：

```
[演示] 执行者对目标项目无授权，却取到 2 行
        （定义 project_id=259a677c-… ，目标项目=259a677c-…）
```

**链路（三步，每步都实测过）**：

| # | 步骤 | 代码事实 |
|---|---|---|
| 1 | `POST /report-builder/definitions`，body 里 **`project_id` 客户端可填任意值** | `DefinitionService.create`（`definition_service.py:186-210`）**只查重名**（`_reject_duplicate`）⇒ ⇒ **不验授权** |
| 2 | `POST /definitions/{id}/publish`（需 REVIEWER / APPROVER / SYSTEM_ADMIN） | service 层 `publish()` **不查 `created_by`** ⇒ ⇒ **任何 REVIEWER 都能发布别人的草稿**（= TODO-172） |
| 3 | `POST /definitions/{id}/execute` | `builder_service.py:176`：**`scope = project_id or row.project_id`** ⇒ ⇒ **scope = 定义里那个项目** ⇒ ⇒ 报表引擎按它取数 |

⇒ ⇒ ⇒ **而 `execute_definition` 的 `user_id` 只写进执行日志**
（`executed_by=user_id` · `builder_service.py:270,281`）
⇒ ⇒ ⇒ **没有任何一处把「执行者」与「scope 项目」做授权判定**
⇒ ⇒ ⇒ **执行者拿到了他没有任何 `user_projects` 授权行的项目的行**。

⚠️ **这与 bug-172 是同一族**（固定 10 类报表导出**不按项目隔离** ⇒ ⇒ 当时的修法是
「项目作用域 ∩ `record_ids`，**两者都是必需项**」）⇒ ⇒ ⇒ **同一个团队以前抓过
这类病** ⇒ ⇒ ⇒ 这条是**同一个洞的另一条路** ⇒ ⇒ ⇒ 修法应当照抄那条：
**scope 项目必须是执行者有授权的项目**。

⚠️ **`test_execution_never_crosses_project_boundary` 断的不是这条**
⇒ ⇒ 它断的是「**A 项目的定义**执行时不返回 B 项目的行」（= scope 的隔离）
⇒ ⇒ **没有**断「执行者对 scope 项目有授权」⇒ ⇒ ⇒ **断言缺口与越权缺口并存**。

**建议改法**：

① `execute_definition` 拿到 `user_id` ⇒ ⇒ 查 `user_projects`（或调
   `check_project_access_or_404`）⇒ ⇒ **scope 项目无授权 ⇒ ⇒ 403/404**
   ⇒ ⇒ ⚠️ ARQ 任务体里也有 `session_factory` ⇒ ⇒ 查得了；
② 或者在**端点层**（`execute_definition_endpoint`）就查 ⇒ ⇒ 早失败、
   错误码更准（任务体里失败 ⇒ ⇒ 用户只看到「执行失败」）；
③ **顺带**：`publish` / `obsolete` 补 `created_by` 判定（= TODO-172）
   ⇒ ⇒ 否则第 2 步仍可被利用。

**何时做**：**下一批优先**（⇒ ⇒ 这是**读**越权 ⇒ ⇒ 数据泄露面）

**归属**：P10-F（F3-T2a · **high** · 与 TODO-170 同源 · 与 TODO-172 联动）

### ✅ 已修（2026-11-18 · commit `c7da7b6`）—— ① 与 ③

⇒ ⇒ **攻击链已断**：① 堵住「把定义挂到别人项目上」⇒ ⇒ ③ 堵住
「执行一个 scope 不属于自己的定义」⇒ ⇒ ⇒ **两步都不需要 ②**（publish 的
`created_by`）才能止血 ⇒ ⇒ ⇒ ② 降级为「多一道防线」（= TODO-172）。

| 步骤 | 修法 | 落点 |
|---|---|---|
| **① create** | `project_id` 非空 ⇒ ⇒ 验授权 ⇒ ⇒ **404** | `definition_service.py::create`（新增 `actor_roles`） |
| **③ execute** | **端点层**（早失败 ⇒ ⇒ POST 直接 **404**）+ **service 层**（纵深防御 ⇒ ⇒ 任务体也挡住） | `report_builder.py::execute_definition_endpoint` + `builder_service.py::execute_definition` |

⚠️ **③ 的位置是硬要求**（bug-172 的教训）：判定**必须**在
`scope = project_id or row.project_id` **之后、任何取数之前**
⇒ ⇒ 早一点就是「先取数再判无权」⇒ ⇒ 那等于没判
⇒ ⇒ 测试钉子里**断言 `_fetch_source` 一次都没被调用**。

⇒ ⇒ **测试钉子 4 条**（RED → GREEN）：
① 填别人项目建定义 ⇒ ⇒ **404** · ② 执行者无 scope 授权 ⇒ ⇒ **404** +
**取数函数没被调** · ③ service 层也挡 · ④ **正面路径**（有授权 ⇒ ⇒ 执行得下去）
⇒ ⇒ ④ 是为了防「所有人都被拒」被当成「修好了」。

⚠️ **这 4 条用 `strict_client`** ⇒ ⇒ 默认 `client` 把项目守卫 mock 成永远 True
⇒ ⇒ 「端点缺项目守卫」这类缺陷在它上面**一个都测不出来**。

⚠️ **① 与 ③ 引入两份「项目访问权」判定**（API 层 `HTTPException` 404 /
服务层 `PcsError` 404）⇒ ⇒ 语义一致、**信封不同** ⇒ ⇒
⇒ 「同一个失败在两层两种信封」是**已知不一致** ⇒ ⇒ 统一它要动 21+ 端点
⇒ ⇒ **属另一批**（不要在修 bug 的机会顺手改）。

**归属**：P10-F（F3-T2a · **high** · 与 TODO-170 同源 · 与 TODO-172 联动）

---


---

## TODO-178: `test_publish_requires_reviewer_role` **不敏感于它命名的缺陷**（「自审自批」）🟡

**现状**（2026-11-18 · F3-T2a 的探针实测）：

该测试的 docstring 写着：

> 「**创建人自己不能**发布 —— 否则审批这一步形同虚设。」

⇒ ⇒ **但这条意图并没有被守住**：

| 事实 | 证据 |
|---|---|
| 该测试之所以绿 | 它的创建人是 **DESIGNER** ⇒ ⇒ 不在 `PUBLISH_ROLES` 里 ⇒ ⇒ **挡的是角色闸**，不是「自审自批」 |
| **创建人自己是 REVIEWER** | 探针实测：发布自己创建的定义 ⇒ ⇒ **HTTP 200** ⇒ ⇒ 「自审自批」**允许** |

⇒ ⇒ ⇒ **断言存在，但不敏感于它命名的缺陷** ⇒ ⇒ 与 TODO-171 **同族**
⇒ ⇒ ⇒ 这正是 F3 抽样变异要抓的东西（本次是**探针**发现的：代码里没有
「创建人 ≠ 发布人」这道闸 ⇒ ⇒ 断言自然测不到）。

**建议改法**（**取决于 TODO-172 的产品语义裁决**）：

- 若裁决「**禁止自审自批**」⇒ ⇒ 实现加「`created_by != 发布人`」的判定
  ⇒ ⇒ **并**补一条断言（创建人是 REVIEWER 时发布自己的定义 ⇒ ⇒ 403）
  ⇒ ⇒ ⚠️ 这会与 SPEC §3.2.2(6) 的读法相关 ⇒ ⇒ 一并裁决；
- 若裁决「**允许自审**（现状）**」⇒ ⇒ **改那条测试的 docstring**
  ⇒ ⇒ 把它声称的东西改成它真正断的（「角色不够 ⇒ ⇒ 403」）⇒ ⇒
  ⇒ ⇒ **别让 docstring 声称一条没守住的规则**（本仓反复吃这个亏）。

**何时做**：随 TODO-172 的裁决一起做

**归属**：P10-F（F3-T2a · 断言缺口 · 依赖 TODO-172）


### ✅ 已修（2026-11-18 · commit `09c9282` · TODO-172 裁决落地）

⇒ ⇒ 人裁决「**审核者不能审自己创建的**」⇒ ⇒ ⇒ 实现加「`created_by != 发布人`」
⇒ ⇒ ⇒ **403** `REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN`（在 **service 层**
⇒ ⇒ ⇒ ⇒ 端点漏调也绕不过）。
⇒ ⇒ ⇒ 新增**敏感**断言：`tests/api/v1/test_report_definition_publish_duty.py::
test_creator_who_is_a_reviewer_cannot_publish_own_definition`
⇒ ⇒ ⇒ ⇒ （**创建人自己是 REVIEWER** ⇒ ⇒ ⇒ ⇒ 此前是 **HTTP 200** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 现在 **403**）。
⇒ ⇒ ⇒ 既有那条 `test_publish_requires_reviewer_role` **保留** ⇒ ⇒ ⇒ 它断的
「角色不够 ⇒ ⇒ 403」是**另一件事** ⇒ ⇒ ⇒ 两条各断各的。


---

## TODO-179: `records.py` 的**读面**既不要求登录也不做项目授权（匿名可读任意项目的管路记录）🔴

**现状**（2026-11-18 · P10-F 的 F3-T2b 审计**实测取证**）：

⚠️ **实测演示**（证据见 `.superpowers/sdd/2026-11-17-p10-batch-f-production-readiness/audit-f3-t2b.md` §五
⇒ ⇒ 演示文件**用完移走**，不进仓库 ⇒ ⇒ 复现方式见该节）：

```
[演示·甲] 无 token：列表 200 (1 行) · 详情 200 · 快照 200
[演示·甲] 无授权用户：列表 200 (1 行)
```

**三个端点**（`app/api/v1/records.py`）：

| 端点 | 行 | 缺什么 |
|---|---|---|
| `GET /records/piping` | `:40-75` | **没有 `current_actor` 依赖** ⇒ ⇒ 不带 `Authorization` 头也 200 |
| `GET /records/piping/{pipe_id}` | `:78-113` | 同上 |
| `GET /records/piping/{pipe_id}/snapshots` | `:270-316` | 同上 |

⇒ ⇒ ⇒ **没有 `current_actor`** ⇒ ⇒ **连「登录」都不要求**
⇒ ⇒ ⇒ 而 `get_workspace`（`app/api/deps.py:20-40`）**只判存在性**
⇒ ⇒ ⇒ **没有任何 `user_projects` 判定** ⇒ ⇒ ⇒ 换成**任何一个**有 token 的用户也一样读到。

**放大链（闭合）**：`GET /api/v1/workspaces`（`app/api/v1/workspaces.py:63-81`）
**同样不要求登录**，且 `owner_id` 不传即**返回全部** workspace
（`workspace_service.py:86-100`：`owner_id=None` 视为不过滤）
⇒ ⇒ **匿名可枚举 workspace_id** ⇒ ⇒ 再读管路记录
⇒ ⇒ ⇒ **攻击链闭合**（⚠️ `workspaces.py` 属 **T3a** 范围 ⇒ ⇒ T3a 要一并复核）。

**泄露面**：项目管路记录（`line_no` / `sign_status` / `approval_step` /
`locked_by_deliverable` / `seq_no` / `source_pid`）+ 变更快照（**审计轨迹**）。

**建议改法**：

① 三个端点加 `current_actor` 依赖（⇒ ⇒ 至少要登录）；
② 再按 `workspace.project_id` 做**项目授权判定**
   ⇒ ⇒ **无授权 ⇒ ⇒ 404**（与「不存在」同形 ⇒ ⇒ 不泄露存在性）
   ⇒ ⇒ ⚠️ 参照 `app/api/v1/_guard.py::check_project_access_or_404`
   ⇒ ⇒ `workspace.project_id IS NULL` 时怎么办 ⇒ ⇒ **产品语义**
   （TODO-169「FORMAL 是否必然属于一个项目」相关 ⇒ ⇒ 一起裁决）；
③ `GET /workspaces` 是否要一并收紧（列表面）⇒ ⇒ **T3a 裁决**
   （人已裁决「工作区 id 令牌 ① 保留」⇒ ⇒ 但「**关联项目数据必须审**」
   ⇒ ⇒ 「列表能枚举别的项目的 workspace」属于「关联」⇒ ⇒ 要审）。

**何时做**：**下一批优先**（⇒ ⇒ 匿名可读 ⇒ ⇒ 数据泄露面最大）

**归属**：P10-F（F3-T2b · **critical** · 与 TODO-180 同族）

### ✅ 已修（2026-11-18 · commit `a2b9889`）

⇒ ⇒ 三个 GET 端点**加 `current_actor`**（⇒ ⇒ 不带 token ⇒ ⇒ **401**）
⇒ ⇒ **加工作区授权**（`require_workspace_access_or_404` ⇒ ⇒ 无权 ⇒ ⇒ **404**）
⇒ ⇒ ⇒ 「无权」与「不存在」抛**同一个** `WorkspaceNotFoundError` ⇒ ⇒ 逐字同形。
⇒ ⇒ 断言：`tests/api/v1/test_workspace_access_guard.py`（**全用 `strict_client`**）
⇒ ⇒ 另：`tests/test_records.py` 此前**不带 token** ⇒ ⇒ 已改成带令牌。


---

## TODO-180: `records.py` 写面授权的 id 与落库的 id **不同源**（跨项目写入）🟠

**现状**（2026-11-18 · P10-F 的 F3-T2b 审计**实测取证**）：

```
[演示·乙] 攻击者（仅授权项目 A）向项目 B 的 workspace 写入 ⇒ HTTP 200
[演示·乙] 对照组（payload 写 B）⇒ HTTP 404
```

⇒ ⇒ ⇒ **守卫是「真」的**（对照组 404）⇒ ⇒ ⇒ **洞恰好在 id 不同源**。

**机制**（`app/api/v1/records.py::create_piping`）：

| 事实 | 行 |
|---|---|
| 授权判的是 **payload 里的 `project_id`** | `:130-134` `check_project_access_or_404(... project_id=uuid.UUID(payload["project_id"]))` |
| 行落在 **`workspace_id` 指向的 workspace** | `:137` `workspace_id=workspace.workspace_id` |
| ⇒ ⇒ **两个 id 可以互不相同** | ⇒ ⇒ 守卫查 A（过）⇒ ⇒ 行落进 **B 的 workspace** |

⇒ ⇒ ⇒ **授权在项目 A 的人，把记录写进了项目 B 的工作区**。

**同族**（三个 id 可互不相同）：`transition_piping`（`:189-193`）与
`obsolete_piping`（`:243-247`）授权的是 **`ws.project_id`**，
而行自己的 `project_id` 可能是别的值（由 `create` 写进去的）
⇒ ⇒ 读面（`GET /records/piping`）**只按 `workspace_id` 过滤** ⇒ ⇒
⇒ ⇒ 记录落在哪个项目、谁能看到它，**三处口径各不相同**。

**建议改法**：

① `create_piping` 的 `payload["project_id"]` 必须与
   `workspace.project_id` **一致** ⇒ ⇒ 不一致 ⇒ ⇒ **400**
   （⇒ ⇒ 错误码要选：422 语义对但本仓习惯 400 ⇒ ⇒ 与 SPEC 对齐）；
② 或者反过来：改用 **`workspace.project_id`** 作授权对象，
   `payload["project_id"]` 只作**冗余校验**；
③ `transition` / `obsolete` 的授权对象与 `create` **统一**（同一个 id）。

**何时做**：下一批（⇒ ⇒ 与 TODO-179 同批做最省事：都在 `records.py`）

**归属**：P10-F（F3-T2b · **high** · 与 TODO-179 同族）

### ✅ 已修（2026-11-18 · commit `a2b9889`）

⇒ ⇒ **授权对象统一成「工作区」** ⇒ ⇒ `create_piping` 判**工作区的项目**
⇒ ⇒ 且 `payload["project_id"]` 必须与之一致 ⇒ ⇒ 否则 **400**（请求自相矛盾）。
⇒ ⇒ ⇒ 顺序：**先授权（404）后一致性（400）** ⇒ ⇒ 否则无权者能靠 400
⇒ ⇒ ⇒ 读出「这个工作区属于别的项目」。
⇒ ⇒ 断言：`test_records_create_rejects_project_mismatch`（授权在 B、payload 写 A ⇒ ⇒ 400）。


---

## TODO-181: `records.py` / `report.py` 的**项目守卫零断言**（变异无人应答）🟠

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T4）—— **关闭**：report.py 4 条端点补 `strict_client` 断言 + 恒真断言删除 + 进台账；records.py 三条此前已入台账。


**现状**（2026-11-18 · P10-F 的 F3-T2b **抽样变异**实测）：

| 变异 | 删掉的东西 | 实测 |
|---|---|---|
| M3 | `records.py::transition_piping` 的 `check_project_access_or_404` | **49 个测试全绿** |
| M4 | `report.py::_guard_project` 的守卫调用 | **45 个测试全绿** |
| M5 | `report.py::generate_report` 的守卫调用 | **29 个测试全绿** |

⇒ ⇒ ⇒ **守卫删了没有任何测试变红** ⇒ ⇒ ⇒ 「已覆盖」只是**代码上的**，
**断言层面没有任何东西守着**。

**根因**：这些端点的测试都用**默认 `client`** ⇒ ⇒ 默认 `client` 把
`UserProjectService.check_user_project_access` mock 成永远 True
（`tests/conftest.py:257-264`）⇒ ⇒ 「无权 ⇒ 404」的断言即便写了也是 **no-op**。

⚠️ **已有的最弱断言也不算数**：
`tests/api/v1/test_report.py::test_download_uses_404_not_403` 断言的是
`status_code in (200, 404)` ⇒ ⇒ **恒真**（两个值都可能）⇒ ⇒ 不算覆盖
⇒ ⇒ 它自己的 docstring 也写了「断言的是**端点选了哪种状态码**，不是「守卫拦住了无权用户」」。

**建议改法**：

① 用 **`strict_client`**（+ 真 `UserProject` 授权行）补断言：
   「无权用户 ⇒ ⇒ **404**」；
② **同时把 `tests/conftest.py::AUDITED_PROJECT_SCOPED_ENDPOINTS` 的棘轮数上调**
   （当前 = 2 ⇒ ⇒ 只算 `report_builder` 的 create / execute
   ⇒ ⇒ ⇒ 本条要把 `records.py`(3) + `report.py`(4) 计进去）；
③ 顺手把 `test_download_uses_404_not_403` 的恒真断言改成**真断言**
   （要么 `== 404`（无权）+ `== 200`（有权）两条，要么删掉它并把意图移到别处）。

**何时做**：随 TODO-179 / 180 一批（⇒ ⇒ 守卫改完**立刻**补断言，
⇒ ⇒ 否则又是一批「改了但没人守」）

**归属**：P10-F（F3-T2b · 断言缺口 · **high**）

### ➕ F3-T3a 追加的端点（2026-11-18 · 同一族 · 同一批修）

⇒ ⇒ T3a 又查出 **4 个**「代码里有守卫但没人守」的端点：

| 端点 | 变异 | 结果 |
|---|---|---|
| `GET /psychro/results/{record_id}` 的项目守卫（`psychro.py:639`） | M6 | ⚪ 26 passed |
| `POST /user-projects/grant` 的角色闸（`user_projects.py:86`） | M7 | ⚪ 15 passed |
| `GET /user-projects/{user_id}` 的角色闸（`user_projects.py:136`） | M11 | ⚪ 15 passed |
| `PATCH /workspaces/{id}/archive` 的**项目守卫**（`workspaces.py:139`） | M10 | ⚪ 6 passed |

⇒ ⇒ ⇒ 累计「无断言」端点 = **9 个**（T2b 的 M3/M4/M5 + 上表 4 个）
⇒ ⇒ ⇒ 棘轮 `AUDITED_PROJECT_SCOPED_ENDPOINTS` 的真实值 ≈ **18**
（2 + `records.py` 6 + `report.py` 4 + `psychro` 5 + `workspaces.archive` 1）
⇒ ⇒ ⇒ **抬棘轮与补断言必须同批**（否则要么红、要么假绿）。

### ➕ F3 修复批的进展（2026-11-18 · commit `a2b9889`）

⇒ ⇒ `records.py` 的**三个读端点** + `workspaces.py` 的**三个端点**
⇒ ⇒ **已补 `strict_client` 断言**（`tests/api/v1/test_workspace_access_guard.py`）
⇒ ⇒ ⇒ 「无断言」端点从 9 降到 **6**（`report.py` 4 · `psychro` 1 ·
`user_projects` 2 · `workspaces.archive` 1 ⇒ ⇒ 其中 `user_projects` 的两个是
**角色闸** ⇒ ⇒ 不需要 `strict_client` ⇒ ⇒ ⇒ 真正要补 `strict_client` 的
只剩 `report.py` 4 + `psychro` 1 + `workspaces.archive` 1 = **6 个**）。

⇒ ⇒ ⚠️ **棘轮数仍未抬**（仍是 2）⇒ ⇒ **抬它与补断言必须同批**
⇒ ⇒ ⇒ 否则要么红、要么假绿 ⇒ ⇒ ⇒ 留给下一批。

⇒ ⇒ ⚠️ **注意**：`user_projects` 的两个是**角色闸**（403）⇒ ⇒ 不需要 `strict_client`
⇒ ⇒ ⇒ 但**默认 `client` 不 mock `require_roles`** ⇒ ⇒ ⇒ 那两个的断言缺口
是「**根本没写**」，不是「写了但 no-op」⇒ ⇒ ⇒ 补起来更便宜。

---

## TODO-182: `records.py` 的状态机守卫在 `ws.project_id IS NULL` 时**整段跳过**🟡

**现状**（2026-11-18 · P10-F 的 F3-T2b 审计）：

`app/api/v1/records.py`：

| 端点 | 行 | 形状 |
|---|---|---|
| `transition_piping` | `:189-193` | `if ws.project_id is not None:` ⇒ ⇒ **非空才判** |
| `obsolete_piping` | `:243-247` | 同上 |
| `create_piping` | `:130-134` | 判 **payload** 的 `project_id`（**必填** ⇒ ⇒ 永远有） |

⇒ ⇒ ⇒ **FORMAL 且未绑项目的 workspace** ⇒ ⇒ **任何登录用户**都能改该
workspace 里记录的状态（`DRAFT → IN_APPROVAL → CHECKED → …`）
⇒ ⇒ ⇒ 而 `create` 写进去的行**永远带 `project_id`** ⇒ ⇒
⇒ ⇒ **两个口径不一致**（= TODO-180 的另一半）。

**建议改法**：与 TODO-180 的 ③ 一起统一：授权对象**只认一个** id
⇒ ⇒ 至于「workspace 没有项目」时怎么办 ⇒ ⇒ **产品语义**
⇒ ⇒ 与 TODO-169（FORMAL 是否必然属于一个项目）**一起裁决**。

**何时做**：随 TODO-179 / 180 一批

**归属**：P10-F（F3-T2b · **high** · 与 TODO-180 同族 · 依赖 TODO-169 的裁决）

### ✅ 已修（2026-11-18 · commit `a2b9889`）

⇒ ⇒ `transition_piping` / `obsolete_piping` 的 `if ws.project_id is not None:`
⇒ ⇒ **整段删掉** ⇒ ⇒ 改用 `require_workspace_access_or_404`（工作区口径）
⇒ ⇒ ⇒ **不再有「跳过」分支** ⇒ ⇒ 无项目的工作区 ⇒ ⇒ 走 **owner 口径**。


---

## TODO-183: `test_project_level_uses_project_access_not_admin` 的断言**恒真** 🟡

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T4）—— **关闭**：断言初值 `True` ⇒ ⇒ `False` ⇒ ⇒ 变异自证（删守卫 ⇒ ⇒ 2 条红）。


**现状**（2026-11-18 · P10-F 的 F3-T2b **抽样变异**发现）：

`tests/services/report/test_style_service.py:208`：

```python
granted = {"value": True}      # ← 起始值就是 True
...
assert granted["value"], "根本没查项目访问权 —— 权限检查被绕过了"   # :221
```

⇒ ⇒ ⇒ **`granted` 起始值是 `True`** ⇒ ⇒ ⇒ 随后的断言**永远为真**
⇒ ⇒ ⇒ 它**侦测不到「项目检查被删掉」**。

⚠️ **实测**：本批 M2 变异（删掉 `style_service._authorize` 里的
`check_user_project_access` 调用）⇒ ⇒ **这条测试仍然绿**
⇒ ⇒ ⇒ 而它的失败消息写的正是「根本没查项目访问权 —— 权限检查被绕过了」
⇒ ⇒ ⇒ **消息描述的正是它做不到的事**。

⇒ ⇒ ⇒ **同批 M2 里 `test_project_level_denied_when_no_project_access` 变红了**
⇒ ⇒ ⇒ 说明**拒绝路径**有断言守着 ⇒ ⇒ **缺的是「确实去查了」这一侧**。

**建议改法**：`granted = {"value": False}` 起步
⇒ ⇒ M2 变异即可让它变红 ⇒ ⇒ 它才真的守着它声称的东西。

**何时做**：随手（⇒ ⇒ 一行改动 ⇒ ⇒ 但**必须**与守卫补断言同批做，
⇒ ⇒ 否则改完仍然没人守）

**归属**：P10-F（F3-T2b · 断言缺口 · 与 TODO-181 同族）

---

## TODO-185: `GET /records/piping/{pipe_id}`（详情端点）**零测试** 🟢

**现状**（2026-11-18 · P10-F 的 F3-T2b 审计）：

全仓 `grep "records/piping"` 只命中 `tests/test_records.py`
（列表 / 快照 / 写）⇒ ⇒ ⇒ **详情端点 `GET /records/piping/{pipe_id}`
没有任何测试** ⇒ ⇒ ⇒ 连「它返回 200」都没人钉
⇒ ⇒ ⇒ 而它恰好是 TODO-179 里三个**无授权**端点之一。

**建议改法**：随 TODO-179 补测试 ⇒ ⇒ 一条「无权用户 ⇒ ⇒ 404」
+ 一条「有权用户 ⇒ ⇒ 200 且字段齐」。

**何时做**：随 TODO-179 一批

**归属**：P10-F（F3-T2b · 断言缺口 · **low** · 与 TODO-179 联动）

### ✅ 已修（2026-11-18 · commit `a2b9889`）

⇒ ⇒ 详情端点此前**零测试** ⇒ ⇒ 新增
`tests/api/v1/test_workspace_access_guard.py::test_records_detail_of_own_record_is_200`
（正面路径）与 `::test_records_detail_and_snapshots_of_another_project_are_404`
（越权路径）⇒ ⇒ **全部用 `strict_client`**。


---

---

## TODO-186: `workspaces.py` 的三个端点**不要求登录**（匿名枚举 + 匿名写库 + 审计伪造）🔴

**现状**（2026-11-18 · P10-F 的 F3-T3a 审计**实测取证**）：

⚠️ **实测演示**（证据见 `.superpowers/sdd/2026-11-17-p10-batch-f-production-readiness/audit-f3-t3a.md` §三-1
⇒ ⇒ 演示文件**用完移走**，不进仓库）：

```
[演示·甲] 匿名 GET /workspaces ⇒ HTTP 200 · 1 个 · 受害者的在不在：True
[演示·甲] 匿名 GET /workspaces/{id} ⇒ HTTP 200 · last_active_at: None → 2026-11-18 02:16:45
[演示·甲] 匿名 POST /workspaces（owner_id=6352aa65-…）⇒ HTTP 201
[演示·甲] 记在伪造 owner 名下的审计行：1 条 （action=['WORKSPACE_CREATED']）
```

| 端点 | 事实 | 位置 |
|---|---|---|
| `POST /workspaces` | **无 `current_actor`**；`owner_id` 是**客户端参数** ⇒ ⇒ 建的行的 `owner_id` = 客户端给的值 | `app/api/v1/workspaces.py:30-35` |
| ⇒ ⇒ | 审计行 `WORKSPACE_CREATED` 的 `user_id` **也是那个 `owner_id`** ⇒ ⇒ **匿名可把审计行记在别人名下** | `workspaces.py:52-58` ⇒ `workspace_service.py:68-74` |
| `GET /workspaces` | **无认证**；`owner_id` 不传 ⇒ `list_for_user(owner_id=None)` ⇒ **返回全部** | `workspaces.py:63-81` ⇒ `workspace_service.py:86-100` |
| ⇒ ⇒ | ⚠️ **前端自己的注释说那是「admin 视图」** ⇒ ⇒ **admin 视图没有 admin 闸** | `tests/e2e_flows/test_e2e_workspaces_visible.py:11-13` |
| `GET /workspaces/{id}` | **无认证** ⇒ ⇒ 可读任意 workspace；⚠️ **且 `svc.touch` + `commit`** ⇒ ⇒ **匿名 GET = 匿名写库**（改 `last_accessed_at`） | `workspaces.py:104-105` ⇒ `workspace_service.py:126-140` |

⇒ ⇒ ⇒ **与 TODO-179 合起来是一条完整链**：
**匿名枚举全部 workspace_id（这里）⇒ ⇒ 匿名读走任意项目的管路记录（那里）**。

⚠️ **仓库自己的测试把「无认证可读可建」当成正常行为钉住了**
（`tests/test_workspace.py:10-19` 无 token ⇒ 201 · `:45-53` 无 token ⇒ 200）
⇒ ⇒ ⇒ 修的时候**那些测试要一起改**（否则它们会红 ⇒ ⇒ 而红是对的方向）。

**建议改法**：

① 三个端点加 `current_actor`；
② `owner_id` **不再由客户端提供** ⇒ ⇒ 取 `actor.user_id`
   （或不一致 ⇒ ⇒ 403）；
③ `GET /workspaces` 不传 `owner_id`（= admin 视图）⇒ ⇒ 要求 `SYSTEM_ADMIN`
   ⇒ ⇒ 与前端注释对齐；
④ `GET /workspaces/{id}` ⇒ ⇒ 按 `owner_id` 或项目授权判定
   （无授权 ⇒ ⇒ **404**，与「不存在」同形）；
⑤ `touch` 的写副作用 ⇒ ⇒ **只在授权通过后**才做。

**何时做**：**下一批优先**（⇒ ⇒ 与 TODO-179 同批 ⇒ ⇒ 两条是一条链）

**归属**：P10-F（F3-T3a · **critical** · 与 TODO-179 联动）

### ✅ 已修（2026-11-18 · commit `a2b9889`）

⇒ ⇒ 三个端点**加 `current_actor`** + 授权：
① `POST`：`owner_id` 必须是**令牌里的那个人** ⇒ ⇒ 否则 **403**
（⇒ ⇒ 审计行不再记在别人名下 ⇒ ⇒ 审计污染断掉）；
② `GET ""`：`owner_id` 不传（= admin 视图）⇒ ⇒ **仅 SYSTEM_ADMIN**；
③ `GET /{id}`：无权 ⇒ ⇒ **404**，且 **`touch` 的写副作用只在授权通过后**做
（⇒ ⇒ 匿名 GET = 匿名写库 ⇒ ⇒ 断掉）；
④ 「不存在」与「无权」抛**同一个** `WorkspaceNotFoundError` ⇒ ⇒ 逐字同形。
⇒ ⇒ 断言：`tests/api/v1/test_workspace_access_guard.py`（9 例 · 全 `strict_client`）。
⚠️ **合同变更**：`GET /workspaces/{id}` 的「不存在」错误码由 `HTTP_404` 变成
`WORKSPACE_NOT_FOUND`（与 `records.py` 的既有形状对齐）⇒ ⇒ 前端不依赖该码。


---

## TODO-188: `GET /user-projects/me` 的**角色清单不全** ⇒ 合法用户 403 🟡

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T4）—— **关闭**：角色白名单提为**模块级常量** `ALLOWED_ROLES`（唯一真相源）+ `/me` 改用 `*ALLOWED_ROLES` + 同族笔误 `PROCESS_CONTROLLOR` 修正。


**现状**（2026-11-18 · P10-F 的 F3-T3a 审计）：

`app/api/v1/user_projects.py:123`：

```python
require_roles(actor, "DESIGNER", "CHECKER", "APPROVER", "REVIEWER", "SYSTEM_ADMIN")
```

⇒ ⇒ ⇒ **缺 `PROCESS_CONTROLLER` / `VIEWER` / `DATA_ADMIN`**
⇒ ⇒ ⇒ 真实 AD 用户里**存在** `PROCESS_CONTROLLER`
（`app/api/v1/auth.py:267` 的注释列了它）
⇒ ⇒ ⇒ **这类用户拿不到自己的项目列表**（403）。

⚠️ **潜伏**：前端目前**没有消费者**
（`grep "user-projects" pcs-frontend/src` 只命中生成的类型）
⇒ ⇒ ⇒ 且 mock 账号的四种角色（DESIGNER/CHECKER/APPROVER/SYSTEM_ADMIN）
**都在清单内** ⇒ ⇒ ⇒ mock 通道**测不出来**。

**建议改法**：端点本来就是「**我有哪些项目**」⇒ ⇒ 不该被全局角色卡住
⇒ ⇒ 要么清单补全 ⇒ ⇒ 要么改成「只要登录过就返回自己的清单」。

**何时做**：低优先（⇒ ⇒ 但**改前先确认前端要不要用它**）

**归属**：P10-F（F3-T3a · **medium**）

---

---

## TODO-189: 仓库里有**两个**「不 mock 项目守卫」的 client ⇒ ⇒ 棘轮看不见其中一个 🟢

✅ **已裁决并落地**（2026-11-23 · F4-PRE · FP-T2）—— **关闭**：`test_audit_guard.py` 改用 `strict_client` + 新增「自建 client 的文件集合**冻结**」守卫 ⇒ ⇒ 不会有第三个。


**现状**（2026-11-18 · P10-F 的 F3-T3b 审计发现）：

| fixture | 位置 | 引入时间 |
|---|---|---|
| `strict_client` | `pcs-backend/tests/conftest.py:339` | P9B-4 T0/T1 |
| `real_user_project_client` | `pcs-backend/tests/test_audit_guard.py:32` | 更早（该文件**自己写**的独立 fixture） |

⇒ ⇒ ⇒ **两者做的是同一件事**（不 mock `check_user_project_access` ⇒ ⇒ 让守卫真跑）
⇒ ⇒ ⇒ 而 `tests/test_strict_client_ratchet.py`（TODO-176 的可执行形态）
**只数 `strict_client`** ⇒ ⇒ ⇒ **`real_user_project_client` 的用例对棘轮是隐形的**
⇒ ⇒ ⇒ 「已审面」的计数**偏小** ⇒ ⇒ ⇒ 棘轮说「≥ N」时，实际覆盖可能更少。

⚠️ **顺带**：`real_user_project_client` 是**第三个**「守卫要真跑」的写法之前
（P9B-4 之前还有别的文件各写各的）⇒ ⇒ 分散 ⇒ ⇒ 下一个还会再写一个。

**建议改法**：

① `tests/test_audit_guard.py` 改用 `conftest.py` 的 **`strict_client`**
   （⚠️ 它比本地的那个多做一件事：**每次请求前**还原守卫 ⇒ ⇒ 不会被
   `client` 的 monkeypatch 抢在前面 ⇒ ⇒ **更稳**）；
② 或者：把棘轮改成「**数两种 client**」⇒ ⇒ 但那等于承认分散 ⇒ ⇒ 不推荐；
③ 补一条**架构测试**：全仓**只允许一处**定义「不 mock 项目守卫的 client」
   ⇒ ⇒ 防止第三个再出现。

**何时做**：低优先（⇒ ⇒ 随手可做 ⇒ ⇒ 但**做的时候要把那条 404 断言跑一遍**
⇒ ⇒ 确认换成 `strict_client` 后它还红）

**归属**：P10-F（F3-T3b · 断言基础设施 · **low**）

---

---

## ✅ TODO-172: **已裁决并落地**（2026-11-18 · commit `09c9282`）

**人裁决（三条）**：

| # | 裁决 | 落点 |
|---|---|---|
| ① | **审核者不能审自己创建的** | `created_by == actor` ⇒ ⇒ **403** `REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN` |
| ② | **审核者需要对定义的项目有授权** | `project_id` 非空 ⇒ ⇒ 查 `user_projects` ⇒ ⇒ 无授权 ⇒ ⇒ **404** |
| ③ | **允许公司级审核者** | `project_id IS NULL` ⇒ ⇒ **不做项目判定** ⇒ ⇒ 任何审核角色（且非创建人）都能审 |

⇒ ⇒ 判定落在 **service 层**（`DefinitionService.publish`）⇒ ⇒ 端点漏调也绕不过
⇒ ⇒ ⇒ 这正是 TODO-178 的根因（断言在、但不敏感于缺陷）。
⇒ ⇒ ② 的 404 与「不存在」**逐字同形**（同一个 `REPORT_DEFINITION_NOT_FOUND`）。
⇒ ⇒ ③ 是 ② 的例外（否则公司级模板**永远没人能审**）。

⇒ ⇒ 测试：`tests/api/v1/test_report_definition_publish_duty.py`（5 例 · 全
`strict_client`）⇒ ⇒ 三条裁决各有用例 + 两条**正面路径**。

⇒ ⇒ ⚠️ **裁决未覆盖的一处** ⇒ ⇒ `obsolete`（作废）**仍不查 `created_by`**
⇒ ⇒ ⇒ **别人发布的定义，任意审核角色都能作废** ⇒ ⇒ ⇒ 登记 **TODO-190**。

---

## ✅ TODO-175: **已裁决并落地**（2026-11-18 · commit `09c9282`）

**人裁决**：「**只有系统管理员可以替别人建项目**」+「**工作区的 owner
自动获得授权**」。

⇒ ⇒ ① `POST /projects` 本来就**只允许 SYSTEM_ADMIN** ⇒ ⇒ 现状即满足。
⇒ ⇒ ② **工作区 owner 自动获得授权**（`PROJECT_LEAD`）⇒ ⇒ 理由：工作区是他的，
项目住在**他的工作区**里 ⇒ ⇒ ⇒ 否则项目「住在别人的工作区里却不属于他」
⇒ ⇒ ⇒ 而可见性按 `user_projects` ⇒ ⇒ ⇒ 他**永远看不见**。
⇒ ⇒ ⚠️ `owner_id` 可空（老工作区）⇒ ⇒ ⇒ 空 ⇒ ⇒ 跳过（不造幽灵授权行）。

⇒ ⇒ 测试：`tests/api/v1/test_project_owner_access.py::test_creating_a_project_grants_the_workspace_owner_access`。

---

## TODO-190: `obsolete`（作废报表定义）**不查 `created_by`** ⇒ ⇒ 任意审核角色都能作废别人的定义 🟡

**现状**（2026-11-18 · P10-F 的 TODO-172 裁决落地时**顺带查出来**）：

`DefinitionService.obsolete(def_id)`（`app/services/report/definition_service.py`）
⇒ ⇒ 与 `publish` 同款形状 ⇒ ⇒ **只查状态**（DRAFT/PUBLISHED ⇒ 可作废）
⇒ ⇒ ⇒ **不查 `created_by`** ⇒ ⇒ ⇒ 任何 `PUBLISH_ROLES`
（REVIEWER / APPROVER / SYSTEM_ADMIN）都能**作废别人发布的定义**。

⇒ ⇒ ⚠️ **为什么本次没顺手修**：TODO-172 的裁决是「**审核者**不能**审**自己
创建的」⇒ ⇒ 「作废」≠「审」⇒ ⇒ ⇒ 裁决**没有**覆盖它
⇒ ⇒ ⇒ 要不要一并禁（作废也算「治理动作」）是**产品语义** ⇒ ⇒ ⇒ 单独登记。

⇒ ⇒ **实际可利用性**：低 ⇒ ⇒ 作废一个**别人**的定义 ⇒ ⇒ 对方的工作流被打断
⇒ ⇒ ⇒ 但作废是**可逆的**（重新发布需要 REVIEWER ⇒ ⇒ 前提是那条定义还能被
看到 ⇒ ⇒ PUBLISHED + ALL_USERS ⇒ ⇒ 可见 ⇒ ⇒ ⇒ 可以重新发布回来）
⇒ ⇒ ⇒ ⇒ 属「可用性」而非「数据泄露」。

⇒ ⇒ **建议改法**：与 publish 同款 ⇒ ⇒ `created_by == actor` ⇒ ⇒ 403
（**除非**该定义本来就是他建的 ⇒ ⇒ 那时他作废自己的当然可以）。

**何时做**：低优先（⇒ ⇒ 但改的时候**别忘了 publish 那条已经落地** ⇒ ⇒
⇒ ⇒ 两边口径应当一致 ⇒ ⇒ ⇒ 一起改才不分裂）

**归属**：P10-F 之外的独立批（**产品语义**）

### ✅ **已关闭 · 2026-11-19 · P10-G**（人裁决：**① PUBLISHED 禁自审 / DRAFT 自己能删**）

| 定义状态 | 谁能作废 |
|---|---|
| **DRAFT** | **只有创建人**（草稿只有创建人看得见 ⇒ ⇒ 别人 ⇒ ⇒ **404**，与「不存在」同形） |
| **PUBLISHED** | **除创建人以外的**审核角色（REVIEWER / APPROVER / SYSTEM_ADMIN） |

⇒ ⇒ **可见性成为唯一判据** ⇒ ⇒ 「谁能作废」直接由 `visible_clause` 决定
⇒ ⇒ 不另写一份 Python 规则 ⇒ ⇒ **列表 / 详情 / 作废三处不会漂**。

⚠️⚠️ **端点的角色闸必须挪走**（这条是本条裁决的**真正代价**）：

端点原来对 `obsolete` 一律 `require_roles(PUBLISH_ROLES)` ⇒ ⇒ **创建人
（哪怕只是 DESIGNER）连自己的草稿都删不掉** ⇒ ⇒ 与「DRAFT 保留创建人
自救通道」**直接冲突** ⇒ ⇒ ⇒ 「没人能删草稿」的死角**又回来了**
⇒ ⇒ ⇒ 角色闸改成**按状态分档**（PUBLISHED 要审核角色 · DRAFT 只要创建人）
⇒ ⇒ ⇒ 角色闸因此**挪进 service 层**（只有 service 层知道状态）。

⚠️ **错误码是新的**（`REPORT_DEFINITION_SELF_OBSOLETE_FORBIDDEN`）⇒ ⇒ 不复用
publish 的 `..._SELF_REVIEW_FORBIDDEN` ⇒ ⇒ 「作废」≠「审」⇒ ⇒ 复用会让人
以为该去「发布」。

⇒ ⇒ **证据**：后端 4 例新测试（1 例「创建人不能作废自己的已发布定义」
· 1 例「别人能作废」正对照 · 1 例「创建人能删自己的草稿」
· 1 例「别人的草稿 ⇒ ⇒ 404」）⇒ ⇒ **变异自证 2 条**（删禁自审 ⇒ 红 ·
删可见性闸 ⇒ 红）⇒ ⇒ 既有那条「无项目授权 ⇒ ⇒ 404」的夹具改成**先发布**
（否则 404 会来自「草稿只有创建人看得见」⇒ ⇒ 断言**不敏感**）。

---

## TODO-191: 前端「保存并发布」对**创建人自己**没有提示 ⇒ ⇒ 点了才吃 403 🟢

**现状**（2026-11-18 · TODO-172 裁决落地时查出来）：

`pcs-frontend/src/pages/report/ReportDefinitionEditorPage.tsx:242` 的
「保存并发布」（`thenPublish`）⇒ ⇒ 直接调 `reportBuilderApi.publish(def_id)`
⇒ ⇒ ⇒ 创建人**自己**是 REVIEWER 时 ⇒ ⇒ ⇒ 后端现在返 **403**
`REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN` ⇒ ⇒ ⇒ 前端只在
`setError(errorMessage(err))` 里**显示错误** ⇒ ⇒ ⇒ 用户要**点一次**才知道
「发布须由他人审核」。

⇒ ⇒ ⇒ **功能不算坏**（错误码 + 文案都到位）⇒ ⇒ ⇒ 只是**提示晚了一步**。

**建议改法**（**前端小改 · 属产品体验**）：

① 编辑器页在「当前用户就是创建人」时 ⇒ ⇒ 「保存并发布」按钮
**改成「仅保存草稿」** + Tooltip「**发布须由他人审核**」；
② 或者保留按钮 ⇒ ⇒ 但在点击前就提示「你是创建人，发布需要另一位审核者」。

⚠️ **要不要做**：由人定（**不影响正确性**）⇒ ⇒ ⇒ 后端语义已钉死（TODO-172）
⇒ ⇒ ⇒ 前端只是把「点一下才知道」变成「一开始就知道」。

**归属**：P10-F 之外的独立批（**前端体验**）

### ✅ **已关闭 · 2026-11-19 · P10-G**（人裁决：**① 拆成「保存草稿」+ 发布置灰**）

⇒ ⇒ 编辑器页拿到定义的 `created_by` ⇒ ⇒ 与当前用户（`useAuth().userId`）
比 ⇒ ⇒ **是创建人** ⇒ ⇒ 「保存并发布」**置灰** + Tooltip
（「你是创建人 · 发布须由他人审核（后端 403）」）+ 页面顶部一条说明。

⚠️⚠️ **「置灰」不等于「砍功能」** —— 全仓**只有这一个**发布入口
⇒ ⇒ 且只有创建人能打开编辑器（`update()` 对非创建人返 404）
⇒ ⇒ ⇒ 这个按钮**从来就 100% 失败**（后端 403）⇒ ⇒ 置灰是**如实反映**。

⇒ ⇒ **顺带查出来的一个真缺口** ⇒ ⇒ 前端**没有任何「他人发布」的入口**
⇒ ⇒ ⇒ 「谁来发布」这件事在 UI 上**不可达**（只能走 API）
⇒ ⇒ ⇒ 已登记 **TODO-197**。

⇒ ⇒ **证据**：前端 3 例新测试（创建人 ⇒ ⇒ 置灰 + 提示 · 非创建人 ⇒ ⇒
**可用**（正对照）· 新建态 ⇒ ⇒ 置灰）⇒ ⇒ **变异自证**（删 `disabled` ⇒ 2 例红）。

---

## TODO-193: mock ↔ 契约的漂移棘轮**看不见 `:param` 写法的端点**（14 条欠账） 🟡

**现状**（2026-11-19 · P10-C · T2 暴露）：

`pcs-frontend/tests/mocks/handlers.test.ts` 的棘轮
「devOnly ∩ 契约 的端点清单」**直接拿 MSW 的路径**去比契约的路径：

```
MSW    : /api/v1/projects/:project_id/pipe-line-list
契约   : /api/v1/projects/{project_id}/pipe-line-list
```

⇒ ⇒ **永远不相等** ⇒ ⇒ 凡是用 `:param` 写的 mock 端点，
**这条棘轮根本看不见它** ⇒ ⇒ 「已进契约却没 ajv 校验」的洞一直敞着
⇒ ⇒ （管道一览表那个端点就是靠这个躲过了三年）。

⇒ ⇒ **已修一部分**（2026-11-19 · P10-C · T2）：路径**归一化**
（`:name` → `{name}`）⇒ ⇒ 棘轮**看得见**了 ⇒ ⇒ 代价是**多出 14 条**欠账。

**欠账清单**（**已进契约、但 mock 响应体还没有 ajv 校验**）：

```
/api/v1/checklist/projects/{project_id}
/api/v1/checklist/projects/{project_id}/completeness
/api/v1/heat/{heat_id}
/api/v1/heat/{heat_id}/weight-estimate
/api/v1/lineage/{record_type}/{record_id}/graph
/api/v1/projects/{project_id}/psv/standard-profile
/api/v1/projects/{project_id}/streams
/api/v1/projects/{project_id}/streams/validate
/api/v1/streams/{stream_id}
/api/v1/streams/{stream_id}/properties
/api/v1/streams/{stream_id}/properties/estimate
/api/v1/streams/{stream_id}/review-log
/api/v1/streams/{stream_id}/state-points
/api/v1/streams/{stream_id}/submit
```

⇒ ⇒ 清单**写在测试文件里**（`CONTRACT_ENDPOINTS_NOT_YET_VALIDATED`）
⇒ ⇒ 且有一条断言盯着「**欠账不许悄悄消失**」（端点若从 mock 删了 ⇒ 这里红）
⇒ ⇒ **补完一条就从清单里删一条**（并加进 ajv 校验用例）。

**为什么先登记不一次还完**：这 14 条**每条**都要按契约形状逐字段核
（含 POST 端点的 201/207 响应）⇒ ⇒ 体量超出「P10-C 前端收口」这一批的范围
⇒ ⇒ 单开一批做。

**归属**：**下一批 · mock 漂移棘轮补债**

✅ **已排期**（2026-11-19 人裁）⇒ ⇒ 下一批**做**（与 TODO-194 / TODO-195
落地一起排）⇒ ⇒ 顺序见批次计划。

✅ **已落地**（2026-11-23 · **P10-H · T3**）⇒ ⇒ **本条关闭**

- 新增 `tests/mocks/contract_debt_193.test.ts`：**14 条端点 = 14 条断言**
  ⇒ ⇒ 每条把 **mock 的响应体**过一遍**契约 schema 的 ajv 校验**。
- 棘轮清单：14 条从「欠账清单」**移进「已校验名单」**
  ⇒ ⇒ `CONTRACT_ENDPOINTS_NOT_YET_VALIDATED` 现在是**空集**
  ⇒ ⇒ 但**机制不许删**：① 新增契约端点出现在 devOnly 里 ⇒ ⇒ 立刻红；
  ② 「欠账不许悄悄消失」那条断言保留。
- **变异自证**：把 `seedStreams[0].stream_name` 改成 `undefined`
  ⇒ ⇒ 断言立刻红（错误信息精确到 `missingProperty: 'stream_name'`）
  ⇒ ⇒ 证明这些断言**不是空的**。

⚠️ **4 条的契约**本身就是**裸 object**（`/streams/{id}/properties` ·
`/properties/estimate` · `/state-points` · `/submit`）⇒ ⇒ 后端**没声明形状**
⇒ ⇒ 这 4 条的 ajv 校验只能证明「是个 object」⇒ ⇒ **真正的形状靠前端消费端
保证** ⇒ ⇒ **登记 TODO-199**（后端补具名 schema）⇒ ⇒ **不归本条**。

⚠️ **「替身比被测物更宽容」是本仓第三次撞上** ⇒ ⇒ 这条欠账清单的价值不在
「14 条」这个数 ⇒ ⇒ 在于**棘轮从此看得见 `:param` 写法的端点** ⇒ ⇒
以后新增契约端点若没补校验 ⇒ ⇒ **立刻红**。

---

## TODO-194: 前端**没有项目选择器** ⇒ 「项目作用域」只能取**第一个**有项目的工作区 🟡

**现状**（2026-11-19 · P10-C · T2 引入）：

`useProjectScope`（`pcs-frontend/src/hooks/useProjectScope.ts`）从
`GET /workspaces` 里取**第一个** `project_id` 非空的工作区 ⇒ ⇒ **没有选择器**。

⇒ ⇒ **后果**：一个用户被授权了**多个**项目时 ⇒ ⇒ 前端**只能看到其中一个**
⇒ ⇒ 且是「列表里的第一个」⇒ ⇒ 与用户当前想看的项目**可能无关**。

⇒ ⇒ **为什么先这样**：`GET /workspaces` 对普通用户**只返回自己的**
⇒ ⇒ 「我有授权但不是我拥有的项目」**根本不在列表里**
⇒ ⇒ 真解法是走 `GET /user-projects/me`（**我的全部授权**）⇒ ⇒ 那要配
一个**项目选择器**（UI + 状态）⇒ ⇒ 是独立功能 ⇒ ⇒ 不塞本批。

⇒ ⇒ **本批的临时口径**：管道一览表等页面对**第一个**项目作用域取数
⇒ ⇒ 用户看得见的是「某个项目」⇒ ⇒ **不是**完整的多项目体验。

**归属**：**下一批 · 项目上下文 / 选择器**

✅ **已排期**（2026-11-19 人裁）⇒ ⇒ 下一批**做**（走
`GET /user-projects/me` 拿**我的全部授权** + 一个项目选择器 UI）
⇒ ⇒ 它是 TODO-195 落地（PMS / BEDD 要**真**项目作用域）的**前置**。

✅ **已落地**（2026-11-23 · **P10-H · T1**）⇒ ⇒ **本条关闭**

| 项 | 落点 |
|---|---|
| 状态 | `src/store/projectScope.ts`（zustand · 模块级 ⇒ 换页不丢选择） |
| 候选来源 | `GET /user-projects/me`（我的全部授权）**∪** `GET /workspaces` 挂的项目（admin 全量 / 普通用户 `?owner_id={我}`） |
| 项目名 | `GET /projects/{id}` 的 `ProjectOut.project_name`（授权列表**没有**名字）⇒ ⇒ 拉不到 ⇒ 退回 id 前 8 位 |
| 选择 | 优先级 = **用户已选** > `VITE_PROJECT_ID` hint > 第一个 ⇒ ⇒ hint 只作**首次默认值** |
| UI | `src/components/common/ProjectSelector.tsx`（antd `Select` + `showSearch`）⇒ ⇒ 挂在 `MainLayout` 顶栏（**SPEC §3.2 TopBar「项目切换：下拉，显示最近项目 + 搜索」**） |
| mock | 补 `GET /user-projects/me` + `GET /api/v1/projects/:project_id`（**契约形状** + ajv 校验 ⇒ 棘轮） |
| 顺带 | ① `useProjectScope` 的 `workspaceId` **无人消费** ⇒ ⇒ 删掉 ② 登出 ⇒ ⇒ **清项目作用域**（否则下一个登录的人继承上一个身份选的项目 ⇒ 跨身份越界） |

⚠️ **admin 的额外一条**：`/user-projects/me` 只返**授权行**⇒ ⇒ admin 若没有
授权行 ⇒ 选择器会是空的 ⇒ ⇒ admin 连自己的项目都选不了 ⇒ ⇒ **功能回退**
⇒ ⇒ 所以候选里**并上**「admin 的工作区全量」。

⚠️ **测试里必须 `useProjectScopeStore.getState().reset()`**（store 是**模块级**
的 ⇒ 用例之间会串）⇒ ⇒ `tests/pages/routeWrappers.projectScope.test.tsx` 已踩过一次。

---

## TODO-195: PMS / BEDD **后端没有实体** ⇒ 两页只能是占位（产品语义） 🔴

**现状**（2026-11-19 · P10-C · T2 查明）：

| 前端页 | SPEC 里的对应物 | 后端实况 |
|---|---|---|
| `/pms`「PMS 管道材料规格」 | §7.5 的**项目创建向导**第 2 步「PMS」 | **没有** PMS 表 / 端点；最接近的是 `pipe_classes`（管道等级）⇒ ⇒ **不是同一件事** |
| `/bedd`「BEDD 文档」 | §7.5 的**向导**第 3 步「BEDD 录入」+「分组 Tab 编辑」 | `projects.bedd_json` 这一列**存在**，但**没有任何写入路径**（全仓只有建表迁移提到它）⇒ ⇒ **没有数据** |

⇒ ⇒ 这两页**是前端超前实现**（P45-3-8 Task 35）⇒ ⇒ SPEC 里**没有**
「独立的 PMS 列表页 / BEDD 文档页」⇒ ⇒ **两页与 SPEC 对不上**。

⇒ ⇒ 本批的处置（**保守**，不是产品裁决）：**不发请求** + 页面明写
「数据源尚未接入」+ 给出依据 ⇒ ⇒ 不再 404，但**功能仍是空的**。

⇒ ⇒ **待人裁**（产品语义 ⇒ 执行者不代裁）：
① 删掉这两页（按 SPEC §7.5 归到**向导**里）
② 补后端实体（PMS 表 / BEDD 录入与 SchemaForm）⇒ ⇒ 那是**新功能**（体量大）
③ 保留占位（现状）

**归属**：**下一批 · PMS / BEDD 后端实体落地**

✅ **已裁决**（2026-11-19 人裁）⇒ ⇒ **② 补后端实体** ⇒ ⇒ 本条**不关闭**
⇒ ⇒ 下一批要落的东西（拆开算体量）：

| 子项 | 内容 | 备注 |
|---|---|---|
| **PMS** | PMS 表 + 端点（SPEC §7.5 向导第 2 步「材料规格」） | 前端 `/pms` 页接真端点（列以契约为准） |
| **BEDD** | `projects.bedd_json` 的**写入路径**（现在只有建表迁移提到它 ⇒ ⇒ 补出来的端点**永远返回空**） | 前端 `/bedd` 页接真端点 |

⇒ ⇒ ⚠️ **前置**：项目作用域要能**选**（TODO-194）⇒ ⇒ 否则两页只能取
「第一个项目」⇒ ⇒ 仍是半成品。
⇒ ⇒ ⚠️ SPEC §7.5 的向导里 PMS / BEDD 两步**本身也是空占位**
⇒ ⇒ ⇒ 做完这三件，向导那两步才有内容。

✅ **已落地**（2026-11-23 · **P10-H · T2a + T2b**）⇒ ⇒ **本条关闭**
（人裁 2026-11-23 把口径定死：PMS = 沿用前端形状 + 签署流；BEDD = 按 SPEC
的 9 个分组）

| 子项 | 落点 | commit |
|---|---|---|
| **PMS 表** | `pms_items`（迁移 `p10_004`）⇒ ⇒ 继承 `RecordMixin` ⇒ ⇒ **直接吃通用 9 态工作流**（`/records/PmsItem/{id}/submit-approval`）⇒ ⇒ **不另造签署框架** | `ba116da` |
| **PMS 端点** | `GET/POST /projects/{id}/pms` · `GET/PATCH /projects/{id}/pms/{item_id}` ⇒ ⇒ 无权 ⇒ ⇒ **404**；`pms_no` 项目内唯一 ⇒ ⇒ **409**；**只有 DRAFT 能改** ⇒ ⇒ 锁定态 **409** | `ba116da` |
| **BEDD 写入路径** | `PUT /projects/{id}/bedd`（**整份替换**）⇒ ⇒ 此前 `bedd_json` **从未有过写入路径** ⇒ ⇒ 这一条就是它 | `ba116da` |
| **BEDD 读** | `GET /projects/{id}/bedd` ⇒ ⇒ 没写过 ⇒ ⇒ **空文档**（不是 404） | `ba116da` |
| **BEDD 结构** | `app/schemas/bedd.py` = **SPEC §7.5 分组表的唯一机器可读副本** ⇒ ⇒ 分组模型由 `create_model` **从字段表生成** ⇒ ⇒ 9 个具名 schema 进 OpenAPI（不给「裸载荷字段」闸添债）⇒ ⇒ 未知分组/字段 ⇒ ⇒ **422** | `ba116da` |
| **uiSchema** | 新增 `bedd` 资源（`GET /meta/ui-schema/bedd`）⇒ ⇒ 前端 **分组 Tab**（路径前缀 = 分组） | `ba116da` |
| **前端两页** | `/pms` 接真端点（列不变 · 状态列现在是**真的 9 态** · DRAFT 行给「提交审核」）· `/bedd` 改成**分组 Tab**（不再是占位） | `5d60df7` |
| **类型** | 手写的 `PmsItem` / `BeddSection` **删掉** ⇒ ⇒ 改用生成的契约类型（bug-180 那类漂移从根上没了） | `5d60df7` |
| **mock + 守卫** | 三个 handler 挪进**契约组** + ajv 校验 + **新守卫**：mock 的 BEDD 字段表是后端 `BEDD_FIELDS` 的镜像 ⇒ ⇒ 漂移即红（变异自证） | `5d60df7` |

⚠️ **遗留（不归本条）**：SPEC §7.5 的**向导**里 PMS / BEDD 两步**仍是空占位**
⇒ ⇒ 本批只把**独立页**做实 ⇒ ⇒ 向导那两步要另开。

---

## TODO-199: 4 条端点的契约**本身就是裸 object** ⇒ ⇒ 形状无人保证 🟡

**现状**（2026-11-23 · P10-H · T3 · 还 TODO-193 欠账时**顺带查出来**）：

| 端点 | 契约里的响应 |
|---|---|
| `GET /api/v1/streams/{stream_id}/properties` | `{"type": "object", "additionalProperties": true}` |
| `POST /api/v1/streams/{stream_id}/properties/estimate` | 同上 |
| `GET /api/v1/streams/{stream_id}/state-points` | `{"type": "array", "items": {"type": "object", "additionalProperties": true}}` |
| `POST /api/v1/streams/{stream_id}/submit` | `{"type": "object", "additionalProperties": true}` |

⇒ ⇒ **后端根本没声明这四条响应的形状** ⇒ ⇒ 前端 `src/types/api.d.ts` 生成出来
就是**裸 object** ⇒ ⇒ 前端**只能继续手写类型**（= TODO-039/041 想消灭的那件事）
⇒ ⇒ 也让「裸载荷字段」闸（`check_openapi_payload_coverage.py`）一直欠着。

⇒ ⇒ **P10-H · T3 的 ajv 校验对这 4 条只能证明「是个 object」** ⇒ ⇒ 真正的
形状**只靠前端消费端**保证 ⇒ ⇒ **漂移抓不到**。

**归属**：**下一批 · 契约补洞**（给这 4 条补具名 schema ⇒ ⇒ 前端类型自动生成）

⇒ ⇒ ⚠️ **不是** TODO-193 的尾巴 ⇒ ⇒ TODO-193 已于 2026-11-23 关闭（14 条欠账
逐条还完）⇒ ⇒ 这 4 条**另立一条**（别让「还完了」这句话掩盖「还有 4 条是空的」）。

✅ **已落地**（2026-11-23 · **P10-H · T4**）⇒ ⇒ **本条关闭**

| 端点 | 响应 schema | 备注 |
|---|---|---|
| `GET /streams/{id}/properties` | `StreamPropertiesResponse` | 4 个物性袋 ⇒ `StreamPropertyBag` |
| `POST /streams/{id}/properties/estimate` | `StreamPropertiesEstimateResponse` | `{results: [...]}`（此前 mock 返 `{estimated: 1}` ⇒ **与真后端不同形**） |
| `GET/POST/PATCH /streams/{id}/state-points` | `StreamStatePointResponse`（**已存在** ⇒ 只是挂上去） | 21 个字段全部具名 |
| `POST /streams/{id}/submit` | `StreamTransitionResponse` | 5 个字段 |

- **物性袋的字段表只有一份**：`PropertyAutoCompleter.COMMON_FIELDS` ∪
  `ESTIMATABLE_FIELDS`（**公开化**）⇒ ⇒ `StreamPropertyBag` 用 `create_model`
  **从它生成** ⇒ ⇒ 与 BEDD 分组表同一手法 ⇒ ⇒ 抄第二份必然漂。
- ⚠️ **载荷不许变**：加 `response_model` 后 pydantic 会把未赋值字段补成 null
  ⇒ ⇒ 那会**改变现有载荷** ⇒ ⇒ 4 条都带 `response_model_exclude_unset=True`
  ⇒ ⇒ 只保留端点**真的产出的**键（实测：存量断言「只有填了的键」照绿）。
- ⚠️ **`composition_json` 只在响应侧放宽成可空**（请求侧仍必填）⇒ ⇒ 否则它
  在 OpenAPI 里是**裸 object** ⇒ ⇒ **裸载荷字段闸从 71 涨到 72 ⇒ ⇒ 倒退**。
- 后果：契约 schema **395 → 402**；前端 `src/types/api.d.ts` 同步 ⇒ ⇒
  **这 4 条端点前端终于有类型了**（此前是 `object`）。
- 守卫：后端新测试 `tests/api/v1/test_stream_typed_responses.py`（4 条）⇒ ⇒
  含一条「**载荷不多不少**」的断言（钉住 `exclude_unset` 的意义）。

---

## TODO-197: 前端**没有「他人发布报表定义」的入口** ⇒ ⇒ 「发布」在 UI 上不可达 ✅

✅ **已落地（2026-11-23 · P10-I · T1）** —— 队列端点
`GET /api/v1/report-builder/definitions/pending-review` + 前端「待我审核」页
（`/report/review`）+ `publish()` **补判 `shared_with`**（403
`REPORT_DEFINITION_NOT_SHAREABLE`）⇒ ⇒ 计划
`docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md`
⇒ ⇒ SPEC §7.18.1 已登记（V2.17）⇒ ⇒ ⚠️ **「拒绝」动作仍开着** ⇒ ⇒ **TODO-197b**（P10-J）

⚖️ **已裁决（2026-11-23 · 人）—— 选方案 ①「待我审核」队列 + 列表页发布按钮**（+ 三个约束 · 见下）
⇒ ⇒ **严重度 medium**（不是 high：没有越权，只是**流程走不完**；不是 low：SPEC §3.2.2
「发布须由审核角色」在 UI 上**不成立** ⇒ ⇒ 是**功能缺口**不是加固）
⇒ ⇒ **归属**：**独立批 = P10-I · T1**（`docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md`）
⇒ ⇒ **与 TODO-187 同一批**（都是「后端能力齐全 · 前端/契约收口」类）
⇒ ⇒ ⚠️ **不塞 P10-C 前端收口**（那条批 T1~T5 已满 ⇒ ⇒ 会变成「杂项收口」）
⇒ ⇒ **优先级**：TODO-197（medium · 功能缺口）**>** TODO-187（low · 加固）。

**约束 1 · 队列是只读视图，不是「放开草稿可见性」**
⇒ ⇒ 审核者通过队列能看到草稿的**元数据**（标题 · 创建人 · 项目 · 创建时间 · 摘要）
⇒ ⇒ **不能进入编辑器** ⇒ ⇒ `update()` 对非创建人 **404** 的现状**保持不变**
⇒ ⇒ 队列只提供两个动作：**发布 / 忽略**（**「拒绝」本批不做** ⇒ 见约束 3）
⇒ ⇒ ⚠️ 这是 ① 与 ② 的**分界线**：若审核者能点进草稿编辑器改内容 ⇒ ⇒ 就滑向 ②
⇒ ⇒ 那与「草稿只有创建人可见」的既有裁决**正面冲突**（半成品被审核者看到/改动 = 产品事故）。

**约束 2 · 队列的过滤条件与 `visible_clause` 分离**
⇒ ⇒ 队列的口径 = 「**我可审 ∧ 我可见的元数据**」，不是「我可审的所有草稿」：

| 草稿类型 | 审核者可见 | 条件 |
|---|---|---|
| 公司级（`project_id IS NULL`） | ✔ | `REVIEWER+` |
| 项目级（`project_id` 非空） | ✔ | `REVIEWER+` ∧ 我在该项目有 `user_projects` 授权 |
| 项目级 · 我无授权 | ✘ | ——（即使我是 `REVIEWER`）|
| `created_by == 我` | ✘ | ——（自审禁止 ⇒ 与 `publish()` 的 **403** 一致）|

⇒ ⇒ ⚠️ **这组规则必须写进队列端点的 docstring**（不是只写在实现里）
⇒ ⇒ 否则下一个维护者会以为队列 = 「所有 DRAFT」。

**约束 3 · 「拒绝」动作本批不做 ⇒ ⇒ 登记 TODO-197b**
⇒ ⇒ 队列只有「发布」⇒ ⇒ 审核者看到不合格的草稿只能发布或忽略
⇒ ⇒ 产品上需要「拒绝」（状态改回 DRAFT 或加 `REJECTED` 状态）
⇒ ⇒ ⚠️ `REJECTED` 是**新状态** ⇒ ⇒ 会牵动可见性 / 执行 / 列表过滤 / 前端 badge
⇒ ⇒ ⇒ 那是**新功能** ⇒ ⇒ 不是本批该做的 ⇒ ⇒ 归下一批 / 产品语义批。

### ⚖️ hermes 第三方意见（2026-11-23）—— 查出一个**真漏洞** + 四条实现要求

⚠️ **`publish()` 不判 `shared_with`**（`definition_service.py:454-478` 只判自审 / 项目授权 /
状态）⇒ ⇒ **`CREATOR_ONLY` 的草稿谁都能发** ⇒ ⇒ 发布后**仅创建人可见**
⇒ ⇒ ⚠️ **队列一上 UI 就给它开了口子**（审核者能把「只我可见」的草稿发布掉）
⇒ ⇒ 而**约束 2 的过滤表漏了这一维** ⇒ ⇒ **需人裁**（队列不列 `CREATOR_ONLY`？
还是 `publish()` 补判？）。

⇒ ⇒ **四条实现要求**（hermes）：
- **A-1** 过滤落 **service 层**（既有模式：判定在 service ⇒ 端点漏调也绕不过）
- **A-2** 两份 EXISTS **抽共享 helper**（勿复制）
- **A-3** 角色闸引**唯一真相源**（现状**已 3 份**：词表 `ALLOWED_ROLES`
  `app/api/v1/config.py:92` + `PUBLISH_ROLES` `app/api/v1/report_builder.py:236` +
  `OBSOLETE_ROLES` `app/services/report/definition_service.py:65`
  ⇒ ⇒ 队列会是**第 4 份** ⇒ ⇒ 落 `app/core/acl.py`）
- **A-4** **SYSTEM_ADMIN 也排除自己的草稿**（否则队列出现「点了必失败」的按钮）

⇒ ⇒ **队列响应**（新具名 schema `ReportDefinitionReviewItem`）= `def_id` / `name` /
`created_by` / `project_id` / `created_at` / `updated_at` / `description` / `category`
⇒ ⇒ **不带** `definition_json`（约束 1）· `version`（改草稿不动版本号 ⇒ 恒值）·
`status`（恒 DRAFT）⇒ ⇒ 先例：SPEC §6.22 的待办 item 也**只带够做动作的字段 + title**。

⇒ ⇒ ⚠️ **措辞出入**：人裁原话是「**列表页**发布按钮」⇒ ⇒ 但审核者在**列表页**看不到
别人的草稿（可见性只给本人 + 已发布）⇒ ⇒ 按钮必须长在**队列页** ⇒ ⇒ 列表页那处
对审核者是**死按钮** ⇒ ⇒ **需人明确**。

### ⚖️ 第二轮人裁（2026-11-23 · hermes 6 条 · **全部同意建议**）⇒ ⇒ 本条**已解锁**

| # | 待裁项 | **裁决** |
|---|---|---|
| ① | 队列要不要列 `CREATOR_ONLY` 的草稿 | **不列** ⇒ ⇒ **且 `publish()` 补判 `shared_with`**（**403** + 新码 `REPORT_DEFINITION_NOT_SHAREABLE`）⇒ ⇒ **两条一起做**（只做 ① ⇒ 洞仍在）⇒ ⇒ **无回归**（今天创建人自己也发不了 ⇒ 自审 403）⇒ ⇒ 理由：`CREATOR_ONLY`＝「不给别人看」⇒ ⇒ **它没有「发布」这个动作** |
| ② | 「发布」按钮放哪 | **只在队列页**（列表页对审核者是**死按钮**）⇒ ⇒ 计划措辞已改 |
| ③ | 「待我审核」页的 SPEC 修订 | **随本批一起登记**（§7.18 补条款 + 修订记录表**两处**）⇒ ⇒ 条款草案见 P10-I 计划 |
| ④ | 「忽略」存哪 | **`localStorage`**（版本前缀 `pcs.review.ignored.v1` + `def_id` + `updated_at`）+「**显示已忽略**」开关 ⇒ ⇒ ⚠️ `updated_at` 必须进键（改草稿不动 `version` ⇒ ⇒ 只按 `def_id` ⇒ ⇒ 改过的草稿**永久静默隐藏**）⇒ ⇒ ⚠️ 注释写明「auth store 反对 localStorage 的理由是**令牌泄漏** ⇒ ⇒ 对一串 `def_id` **不适用**」|
| ⑤ | 公司级模板执行是否进 P10-J | **留 P10-J · T1**（+ SPEC 条款草案）⇒ ⇒ **TODO-196 拆出去**（已核完，只剩工艺室签字）|
| ⑥ | scope 顺序倒置 | **确认**（已写进 TODO-177 落地清单 · **实现时必须做**）|

⇒ ⇒ **P10-I · T1 无待裁项** ⇒ ⇒ **直接开工**。

**为什么不是 ② / ③ / ④**（人裁决的理由）：

| 方案 | 否决理由 |
|---|---|
| ② 放开草稿可见性 | 与「草稿只有创建人可见」**正面冲突**；所有审核角色看见所有草稿（含半成品）⇒ ⇒ **产品事故面** |
| ③ 移交审核（指派） | 动数据模型 + 迁移 ⇒ ⇒ 风险大；且要求创建人**主动指派** ⇒ ⇒ 增加创建人负担；**创建人不指派 ⇒ 草稿永远卡死** ⇒ ⇒ 比 ① 更差 |
| ④ 按 id 发布 + 通知/待办 | 单靠它**解不了 UI 不可达**（前端入口仍需设计）；且「通知系统」是另一个大项 |

⇒ ⇒ ① 是最小可行的「**拉**模式」（审核者主动去队列看）⇒ ⇒ 未来可叠加 ③ 的「指派」
或 ④ 的「通知」变成「**推**模式」⇒ ⇒ 那是**增量**，不推翻 ①。

**与 P10-F · F3 的交叉**（人裁决要求）
⇒ ⇒ F3-T2a 审 `report_builder.py` 的结论写「publish 已覆盖」⇒ ⇒ **必须注明
「UI 不可达」** ⇒ ⇒ **API 层覆盖 ≠ 产品流程覆盖** ⇒ ⇒ 这**不是审计缺口**
（API 是对的）⇒ ⇒ 是**产品缺口** ⇒ ⇒ 已进 F3 结论的「**排除/移交**」节
（`docs/solutions/security-issues/guard-coverage-audit-logistics-adjacent-modules.md` §六）。

**现状**（2026-11-19 · P10-G · TODO-191 落地时**顺带查出来**）：

⚠️⚠️ 全仓**只有一处**能发布报表定义 ⇒ ⇒ 编辑器页的「保存并发布」按钮
⇒ ⇒ 而**创建人不能发布自己创建的**（后端 `publish()` 对
`created_by == actor` 返 **403** `REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN`）
⇒ ⇒ 而**只有创建人能打开编辑器**（`update()` 对非创建人返 404）
⇒ ⇒ ⇒ ⇒ **那个按钮 100% 失败** ⇒ ⇒ ⇒ 「谁去发布」这件事**在 UI 上没有答案**
⇒ ⇒ ⇒ 审核者**连别人的草稿都看不见**（可见性：草稿只有创建人可见）
⇒ ⇒ ⇒ ⇒ 「创建 ⇒ 交给审核者 ⇒ 审核者发布」这条链**在 UI 上断在第二环**。

⇒ ⇒ 2026-11-19 的人裁（TODO-191）把那个按钮**置灰**了 ⇒ ⇒ 如实反映
⇒ ⇒ ⇒ 但**没有**补上「审核者发布」的那个入口 ⇒ ⇒ ⇒ 本条就是那个缺口。

**为什么重要**：SPEC §3.2.2(6) 的「发布须由审核角色」这条流程
⇒ ⇒ 今天在 UI 上**走不完** ⇒ ⇒ 只走 API 才走得完。

**建议改法**（**待人裁**，不属本批）：

① **列表页加「发布」动作** ⇒ ⇒ 但审核者**看不见别人的草稿**
⇒ ⇒ ⇒ 得先放开「审核者能看到待审草稿」这条可见性（那是**另一条**裁决）；
② **在定义详情页加一条「移交审核」的显式动作**（改状态 / 建一条待审记录）
⇒ ⇒ 需要后端支持；
③ **审核者从「我建的」列表里发布** ⇒ ⇒ 但那还是自审 ⇒ ⇒ 与裁决 ① 冲突
⇒ ⇒ **不可行**。

**归属**：**下一批 · 项目上下文 / 选择器** 之后的独立小批（或与 TODO-195
落地同批做 —— 都要碰报表定义这块前端）

---

## TODO-187b: 12 族端点的 404 文案**逐字同形**（选 A · 守卫加可选文案参数）✅

✅ **已落地（2026-11-23 · P10-I · T2）** —— 守卫（`_guard.py`）加两个可选参数
`not_found_code` / `not_found_message` ⇒ ⇒ 端点把**自己那条**文案传给它
⇒ ⇒ 「不存在」与「无权」**逐字同形** ⇒ ⇒ 存在性不可枚举
⇒ ⇒ ⚠️ **默认文案一个字没改**（`"Project not found: {project_id}"` ⇒ ⇒ 124 处零影响）
⇒ ⇒ ⚠️ **实测范围比计划大**：不是「12 族」⇒ ⇒ 是 **47 个端点**
⇒ ⇒ 断言 = **AST 完整性守卫**（47 端点逐条比对）+ **端到端** 2 族 + **约束 2 钉子**
⇒ ⇒ ⇒ 变异自证 3/3 全红 ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md` §T2

**来源**（2026-11-23 · 人裁 **TODO-187** ⇒ ⇒ 选 **A** ⇒ ⇒ **独立条目**
⇒ ⇒ 以便与原条目 TODO-187（审计发现 · 当时记的是 medium · 「跨 21+ 端点族」）
**区分开** —— 那个范围后来**实测收窄**了）

⚖️ **裁决（2026-11-23 · 人）—— 选 A**

| 维度 | **A（选中）** | B（否决） |
|---|---|---|
| 逐字同形 | ✔ | ✔ |
| 可诊断性 | ✔ 保留（"PsychroResult not found" vs "Project not found"）| ✘ 丢失 |
| 前端按 code 分流 | **不变** | ✘ 变粗（前端在用**几十个专属 code** ⇒ ⇒ 盘点工作量大）|
| 改动面 | 12 族各 1~2 处调用 + 常量（≈ **30~40 行**）| 12 族 + **全前端 code 分流盘点** |
| 向后兼容 | ✔（**可选参数默认保持原行为** ⇒ ⇒ 124 处 project 级不受影响）| ✘（code 统一是**破坏性**变化）|

⇒ ⇒ B 的唯一优势是「全仓一句话」更简单 ⇒ ⇒ 代价（前端几十个专属 code 的盘点 +
丢失诊断性）⇒ ⇒ **不值得**。

**约束 1 · 同一端点、同一资源类型 ⇒ 「不存在」与「无权」必须逐字同形**
⇒ ⇒ **不同资源类型之间可以不同**（「PsychroResult not found」与
「Project not found」不同是**正常的** ⇒ ⇒ 端点路径本身就暴露了资源类型）
⇒ ⇒ 关键是**同一个端点内**，攻击者**不能**靠 `message` 区分
「不存在」与「存在但我无权」。

**约束 2 · 守卫的默认文案 `"Project not found: {project_id}"` **不得因加参数而改变**
⇒ ⇒ **124 处 project 级调用**依赖这个默认值 ⇒ ⇒ 加可选参数时**默认值必须是现状**
（**不是**空、**不是**通用文案）⇒ ⇒ ⚠️ **本条最大的回归风险点**：
「加一个参数顺手把默认改了」⇒ ⇒ 124 处全变 ⇒ ⇒ 测试红一大片。
⇒ ⇒ **测试钉子**：至少一条断言 ——
`check_project_access_or_404(db, user_id=…, project_id=…)`
**不传** `not_found_message` 时 ⇒ ⇒ 仍抛 **`"Project not found: {project_id}"`**。

**落地要点**（实现时必须满足）：

- [ ] 守卫加**两个可选参数** `not_found_code: str | None = None` ·
      `not_found_message: str | None = None` ⇒ ⇒ **默认 = 现状**
- [ ] ⚠️ **code 与 message 要**一起**对齐**：端点自身的不存在若是
      `PcsError(code="REPORT_FILE_NOT_FOUND", …)` ⇒ ⇒ 守卫也必须能覆盖 **code**
      ⇒ ⇒ 这就是**为什么两个参数都要**（只传 message ⇒ ⇒ code 仍不同 ⇒ ⇒
      **仍然可枚举** ⇒ ⇒ **没修掉**）
- [ ] 12 族各 1~2 处调用点传自己的文案（**逐字**抄端点自身那条）
- [ ] 每族 **2 条参数化用例**：无权 ⇒ 与「不存在」**逐字相同**（code + message 都比）
- [ ] **约束 2 的钉子**（见上）单独一条
- [ ] ⚠️ **124 处 project 级**调用**一行不动**（默认路径）⇒ ⇒ 跑默认车道 + PG 车道验证零回归

**严重度**：🟢 **low**（不是 medium）—— 理由：project 级 **124 处已同形**；
record 级与混合族的攻击面要求攻击者**已能访问某 project** ⇒ ⇒ 只能枚举
**该 project 内**某 record 是否存在 ⇒ ⇒ **不泄露跨 project 数据**
⇒ ⇒ 这是**信息泄露的纵深加固**，不是直接越权。

**归属**：**独立批 = P10-I · T2**（`docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md`）
⇒ ⇒ ⚠️ **不塞 P10-C 前端收口**（那条批是前端收口 ⇒ ⇒ 塞后端 404 文案会**失焦**）
⇒ ⇒ ⚠️ **不塞 F3**（F3 是**审计 + 结论**，不是修）
⇒ ⇒ **下一批做**（P10-I · T2 · 与 T1 的 TODO-197 同批 ⇒ ⇒ T1 优先）

---

## TODO-187: 两种 404 的**文案不同** ⇒ 记录/项目存在性可枚举 🟡

⚖️ **已裁决（2026-11-23 · 人）—— 选 A**（守卫加**可选** `not_found_code` / `not_found_message`
⇒ ⇒ 12 族各传自己的「X not found」⇒ ⇒ 端点自身的 404 与守卫的 404 **逐字同形**）
⇒ ⇒ **严重度 low**（不是 medium）⇒ ⇒ 落地条目 = **TODO-187b**（**已做** · 见下）
⇒ ⇒ 计划 **P10-I · T2**（`docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md`）。

✅ **已落地（2026-11-23 · P10-I · T2）** ⇒ ⇒ 由 **TODO-187b** 落地 ⇒ ⇒
守卫加两个可选参数 + **47 个端点**（AST 实扫 · 比计划里的「12 族」大）
传自己的文案 ⇒ ⇒ **默认文案一个字没改**（124 处零影响）⇒ ⇒
断言 = AST 完整性守卫 + 端到端 2 族 + 约束 2 钉子 ⇒ ⇒ 变异自证 3/3 全红
⇒ ⇒ **本条关闭**（bug-2198 · 详见 `.wolf/buglog.json`）。
⚠️ **范围已实测收窄**（2026-11-23 · F4-PRE 复核）：**不是「21+ 端点族」** ⇒ ⇒
守卫共 **140 处调用**（124 project 级 + 16 record 级）⇒ ⇒ **project 级已经同形**
（守卫是 404 的唯一来源 ⇒ 「不存在」与「无权」都是 "Project not found"）⇒ ⇒
**真正有两种文案的只有 12 个文件**（checklist · cool_tower · cost_est · filtration ·
flare · flash · open_channel · psychro · report · supplier · util · workspaces）
⇒ ⇒ 工作量 ≈ **30~40 行** ⇒ ⇒ 详见 **TODO-187b**（选 A 的落地条目）
⇒ ⇒ **优先级低于 TODO-197**（medium · 功能缺口 > low · 加固）。


**现状**（2026-11-18 · P10-F 的 F3-T3a 审计）：

| 来源 | 文案 | 位置 |
|---|---|---|
| 项目守卫（无权） | `"Project not found: {project_id}"` | `app/api/v1/_guard.py:47-50` |
| 端点自己的「记录不存在」 | `"PsychroResult not found"` | `app/api/v1/psychro.py:635`（PATCH `:688` · DELETE 同形） |

⇒ ⇒ ⇒ 信封把 `detail` 放进 `message`（`app/core/errors.py:305-311`）
⇒ ⇒ ⇒ 攻击者能靠 `message` **区分**「记录存在但我没权限」与「记录不存在」
⇒ ⇒ ⇒ 与本仓自己的规矩（「无权 ≡ 不存在 ⇒ ⇒ **逐字同形**」）**冲突**。

⚠️ **范围**：`check_project_access_or_404` 被 **21+ 端点**共用
⇒ ⇒ 凡「先按 id 取记录 ⇒ 再判项目授权」的端点都有这个形状
⇒ ⇒ `psychro.results` 是本批的代表 ⇒ ⇒ **不是单点问题**。

**严重性**：**低**（要枚举 UUID）⇒ ⇒ 但它是**规则冲突**。

**建议改法**：守卫与端点用**逐字相同**的 404 文案 ⇒ ⇒ 或统一走
`PcsError(code=..., status=404)` 且 **code 也一致**
（TODO-174 已记「同一失败在两层两种信封」⇒ ⇒ 本条是**同一层的两种文案**）。

**何时做**：低优先（⇒ ⇒ 登记即可 ⇒ ⇒ 修的时候按端点族**一起**改）

**归属**：P10-F（F3-T3a · **medium** · 跨端点族）

---

## TODO-137: 遗留账号（`user_id` ≠ 派生值）的授权迁移 —— 一次性运维动作 🟡

✅ **已闭**（2026-11-24 · P10-C · T0-4）—— 迁移脚本已落地：
`pcs-backend/scripts/migrate_legacy_user_ids.py`（幂等 · `--dry-run` ·
**迁完不留遗留行** ⇒ ⇒ 发布闸「遗留账号行数 = 0」才绿 · 引用列**从 ORM
metadata 推导**（实测 9 列）⇒ ⇒ 漏一列 ⇒ ⇒ 授权留在遗留 id 上）
⇒ ⇒ 断言 11 条（`tests/scripts/test_migrate_legacy_user_ids.py`）
⇒ ⇒ 部署清单见 `docs/deploy-prerequisites.md` ①。

**现状**（2026-11-10 · ce-code-review 的 **#10** 修复引入的**新前置**）：

`ensure_user_row` 现在**只认 `user_id`** ⇒ 若某个用户名已被一条
**`user_id` 与派生值不同**的遗留行占着（`users.username` 唯一 ⇒ 派生 id 与遗留 id
**不能并存**）⇒ 建行会撞唯一约束 ⇒ **显式 409 `USER_ID_CONFLICT`**（不再静默替换）。

⇒ 需要**一次性迁移**把遗留账号的授权转到派生 id。**核查结果**：开发库
`users` **0 行**、`user_projects` **0 行**、**0 条** id 与派生值不一致的行
⇒ **当前没有这样的遗留行** ⇒ 本条是**预防性**的。

**迁移步骤**（顺序不能错 —— FK 约束）：

```sql
-- ① 遗留行让出 username（否则派生 id 的行建不出来）
UPDATE users SET username = 'legacy:' || username
 WHERE user_id <> uuid5(namespace_dns, username);   -- ← 派生函数在应用层，见下
-- ② 建派生 id 的行（username 用原名，roles 按真实登录路径补）
-- ③ 把授权转到派生 id
UPDATE user_projects SET user_id = <派生 id> WHERE user_id = <遗留 id>;
```

⚠️ 派生 id 的**唯一**算法在 `app/services/token_issuer.py::derive_user_id`
（`uuid5(NAMESPACE_DNS, username)`）⇒ 迁移脚本必须**调用它**，不要另抄一份。

**归属**：一次性运维动作（代码侧已 fail-loud 护住）。

## TODO-163: compose 的 `migrate` / `seed` 两个写者**不在车道互斥锁内** 🟡

✅ **已闭**（2026-11-24 · P10-C · T0-1/2/3）—— **容器侧也抢同一把锁**：
`pcs-backend/scripts/compose_lane_lock.sh` ⇒ ⇒ 同一路径 ⇒ ⇒ 同一 inode
⇒ ⇒ 宿主与容器**互斥** ⇒ ⇒ ⇒ **直接 `docker compose run --rm seed` 会被拒**
（实测：宿主持锁 ⇒ ⇒ 容器 exit 1 + 「另一条车道正在跑」）。
配套：`pcs-backend/Dockerfile`（带 `flock`）· compose 的 `migrate`/`seed`
改用它 + **锁目录可写挂载** · 宿主脚本已持锁 ⇒ ⇒ `PCS_LANE_LOCK_HELD=1` 放行
（否则**同锁自锁**）⇒ ⇒ 断言 11 条（`tests/scripts/test_compose_lane_lock.py`）。

**现状**（2026-11-17 · P10-B 评审 #15 的第 ① 步）：

`scripts/pytest_pg.sh` 的车道互斥锁只约束**走进这个脚本的进程**
（PG 车道 / E2E 车道）⇒ ⇒ 而 compose 的两个**一次性写者**
（`migrate` · `seed`）**不经过这个脚本** ⇒ ⇒ 它们与车道**并发**时：

- `migrate`（`alembic upgrade head`）与车道在**同一个库**上建 schema
  ⇒ ⇒ DDL 互相等锁 ⇒ ⇒ 表现是「**偶发卡住**」（不是报错 ⇒ 极难定位）；
- `seed` 往 **public schema** 灌数据 ⇒ ⇒ 与车道的隔离 schema 不冲突，
  但**同库同表** ⇒ ⇒ 可能撞唯一约束。

**为什么本批只做了一半**（评审 #15 的裁决是「最小可行三步」）：

① compose 的两个服务要进**同一把锁** ⇒ ⇒ 容器里得 `flock` 同一个文件 ⇒ ⇒
需要 ① 把锁目录**以可写方式**挂进容器（`./pcs-backend:/app:ro` 是**只读**的）
② 容器镜像里要有 `flock`（`util-linux`）—— 本机**无外网** ⇒ 镜像既不能构建
也不能在运行时 `apt-get` ⇒ ⇒ **改完无法验证** ⇒ ⇒ 留到 P10-C（有网环境）。

⇒ ⇒ 本批已做的两步（**可验证**）：
- **第 ② 步**：默认锁路径从 `/tmp/pcs-pgtest-lane.lock` 改**项目内**
  `pcs-backend/.tmp/lane.lock` ⇒ ⇒ `/tmp` 会被清理 ⇒ inode 换新 ⇒ ⇒
  正在跑的车道的锁对新车道**不可见** ⇒ ⇒ 互斥**静默失效** ⇒
  （`.gitignore` 已加 `pcs-backend/.tmp/`）
- **第 ③ 步**：守门测试补一条「**默认路径**下两 lane 互斥」的**子进程实测**
  （`tests/scripts/test_pytest_pg_gate.py::test_two_lanes_are_mutually_exclusive_on_the_default_path`）
  ⇒ ⇒ 之前只测过「覆盖过的锁文件」⇒ ⇒ **默认路径从没被测过**

**何时做**：**P10-C**（有网环境 ⇒ 能构建镜像 ⇒ 能验证 compose 侧改动）

**2026-11-17 · P10-F 的 F2-T3 部分关闭** ⇒ ⇒ **宿主侧**已进同一把锁：

- `scripts/compose_test_stack.sh` 现在**先抢车道锁**（与 `scripts/pytest_pg.sh`
  **同一把**、**同一路径口径** `${BACKEND_DIR}/.tmp/lane.lock`、同样支持
  `PCS_PGTEST_LANE_LOCK` 覆盖）⇒ ⇒ 抢不到 ⇒ 非零退出 + 「另一条车道正在跑」。
- 守卫两条（`tests/scripts/test_compose_test_profile.py`）：静态（锁在调
  compose **之前** + `flock -n` + `exec 9>`）+ **行为**（锁被占着 ⇒ 假 docker
  + 真占锁进程 ⇒ 脚本必须失败）。
- `docker-compose.yml` 的 `migrate` / `seed` 两个服务都注明「**必须**经
  `scripts/compose_test_stack.sh` 起」。

⚠️ **残留**（**未关闭** ⇒ 归 P10-C）：直接 `docker compose run --rm seed`
**仍能绕过锁** ⇒ ⇒ 容器侧装 `flock` + 把锁目录**可写**挂进容器那条路
⇒ ⇒ 本机 docker registry 拉不动 ⇒ ⇒ **改完无法验证** ⇒ ⇒ 不硬改。
⇒ ⇒ **保留本条**（状态从「完全没做」变成「宿主侧已做 · 容器侧待 P10-C」）。

**归属**：P10-C

---

---

## TODO-210: 模板的「默认单位制」+「BEDD 默认值」两项**落库**（D1 / D3 已裁） ✅ 已关闭（2026-11-25）

**来源**：2026-11-25 · P10-K 落地后的 §7.10.6 复核（用户质疑 → 复核 → 逐条裁定）

**人裁（2026-11-25 · D1 / D3）**：

| 裁决 | 内容 |
|---|---|
| **D1** | 模板的「默认单位制」= **默认值** ⇒ ⇒ ⇒ **用户显式选过 ⇒ ⇒ ⇒ 不覆盖** ⇒ ⇒ ⇒ 「用户动没动过」**由前端判定** ⇒ ⇒ ⇒ 前端传「**单位制由谁决定**」⇒ ⇒ ⇒ 后端**不猜** ⇒ ⇒ ⇒ 契约：`POST /projects/{id}/apply-template` 的 body 加 `unit_system_source: 'FORM' \| 'TEMPLATE'` ⇒ ⇒ ⇒ 两者不一致时向导**明确告知**（不静默）|
| **D2** | 「默认模块启用状态」**从 §7.10.6 划掉** ⇒ ⇒ ⇒ 归 **license 级**（`license_configs.modules_json`，且**全仓零读者**）⇒ ⇒ ⇒ 若要项目级 ⇒ ⇒ ⇒ 另开一批（新功能 + 权限口径）|
| **D3** | 模板带 `bedd_defaults`（`分组.字段` → 值）⇒ ⇒ ⇒ apply **只填空缺** ⇒ ⇒ ⇒ 与「输入清单」**完全同款**（按 key 幂等）⇒ ⇒ ⇒ 重复 apply **不丢用户数据** |

**要落的东西**（D1 + D3）：

| # | 内容 | 位置 |
|---|---|---|
| 1 | `ApplyTemplateRequest` 加 `unit_system_source`（`'FORM'` / `'TEMPLATE'`）| `app/schemas/project_template.py` |
| 2 | apply 时按来源决定**写 / 跳过** `projects.unit_system` | `app/services/project_template_service.py` |
| 3 | **`project_templates` 加两列**：`unit_system`（模板的默认单位制）+ `bedd_defaults_json`（`分组.字段` → 值）⇒ ⇒ ⇒ ⚠️ **不能塞进 `default_config_json`** ⇒ ⇒ ⇒ 那里只有 7 段的 pydantic 模型 ⇒ ⇒ ⇒ ⇒ 多出来的键会被**静默丢弃**（= bug-2210 同款）⇒ ⇒ ⇒ ⇒ 迁移 `p10_007` | `app/models/config_domain.py` · `alembic/versions/*` |
| 4 | apply 时把 `bedd_defaults` **只填空缺**写进 `projects.bedd_json` | `app/services/project_template_service.py` |
| 5 | 向导记住「用户动没动过单位制」⇒ ⇒ ⇒ 传来源 ⇒ ⇒ ⇒ 两者不一致时**明确告知** | `src/pages/wizard/ProjectWizardPage.tsx` |
| 6 | seed 的两条模板补这两项 | `scripts/seed_project_templates.py` + 前端 mock |

**归属**：下一批（**小批**：契约增量 + 2 列 + apply 逻辑 + 向导 1 处告知）
⇒ ⇒ ⇒ 不与 P10-K 的其余部分耦合。

### ✅ 关闭记录（2026-11-25 · P10-K · TODO-210 批）

**落点**（上表 6 项**全部落地**）：

| # | 内容 | 落点 | 证据 |
|---|---|---|---|
| 1 | 契约加 `unit_system_source` | `app/schemas/project_template.py`（`UnitSystemSource` 枚举）| `ApplyTemplateRequest.unit_system_source` 默认 `FORM` ⇒ ⇒ ⇒ **不传 = 不动用户的值** |
| 2 | apply 按来源决定写 / 跳过 | `app/services/project_template_service.py`（`apply_to_project`）| 响应 `segments.unit_system` ∈ `applied:<X>` / `kept_form_value` / `skipped_no_template_default` |
| 3 | 模板加两列 | `app/models/config_domain.py` + `alembic/versions/p10_007_template_unit_and_bedd_defaults.py`| `unit_system` VARCHAR(2) 可空 + `bedd_defaults_json` JSONB 可空 + CHECK `ck_project_templates_unit_system`（与 `projects.unit_system` **同一个词表**）|
| 4 | BEDD 默认值只填空缺 | `_apply_bedd_defaults()`| 字段路径**对着 `BEDD_FIELDS` 校验** ⇒ 不认识的路径 ⇒ **422 `TEMPLATE_BEDD_DEFAULTS_INVALID`**（不是静默丢弃）|
| 5 | 向导记住「动没动过」+ 不一致时告知 | `src/pages/wizard/ProjectWizardPage.tsx`| `onValuesChange` 判定 `unit_system` ⇒ ⇒ ⇒ 传 `FORM` / `TEMPLATE` ⇒ ⇒ ⇒ 第 4 步出 Alert（`data-testid="wizard-unit-system-notice"`）|
| 6 | seed 两条模板补这两项 | `scripts/seed_project_templates.py` + 前端 `src/mocks/seed/pms.ts`| 模板 A = SI + 3 条 BEDD 默认；模板 B = US + 1 条 ⇒ ⇒ ⇒ 两条腿都能在浏览器里看见差别 |

**发布前检查**（全绿）：

| 检查 | 结果 |
|---|---|
| 后端默认车道 | **6193 passed** / 166 skipped / 0 failed |
| PG 车道（`bash scripts/pytest_pg.sh` · 唯一入口）| **48 passed**（含 `ck_project_templates_unit_system` 的**真 PG 违例** ⇒ ORM 声明 ≠ DB 约束的盲区被覆盖）|
| 前端 | **130 文件 / 1149 tests passed**；`npm run typecheck` clean；`npm run lint` clean |
| 裸载荷棘轮 | **71**（`check_openapi_payload_coverage.py` RC 0 ⇒ 未涨）|
| 迁移幂等 | `check_migration_idempotency.py` RC 0（53 个迁移 0 违例）|
| `alembic check` | **两库各跑一次 · 独立进程** ⇒ `pcs` 与 `pcs_test` 均 `p10_007 (head)` + exit 0 |
| 浏览器实测（MSW mock 通道 · dan / SYSTEM_ADMIN）| 两条腿都验过（见下）|

**浏览器实测**（**线上请求体**级别的证据 —— 不是「函数返回了」那种）：

| 场景 | 实际发出的 body | 结果 |
|---|---|---|
| 用户**动过**单位制（选 US）| `{"template_id":"…c001","unit_system_source":"FORM"}` | 项目单位制**保持用户选的值** + 第 4 步出提示「模板的默认值没有覆盖你的选择」|
| 用户**没动过**单位制 | `{"template_id":"…c001","unit_system_source":"TEMPLATE"}` | 模板默认值**生效**（`segments.unit_system = applied:SI`）⇒ ⇒ ⇒ **无**提示（两者一致 ⇒ 没���什么可告知的）|

⇒ ⇒ ⇒ **D1 的两条腿都有线上的字面证据** ⇒ ⇒ ⇒ 后端**不猜**「用户动没动过」
⇒ ⇒ ⇒ 猜错 = 静默推翻用户的显式选择 ⇒ ⇒ ⇒ 本仓最恨的那类事故。

**残留**（**不在本条**）：

- **D2**（「默认模块启用状态」）已按人裁**从 §7.10.6 划掉** ⇒ ⇒ ⇒ 归 license 级
  ⇒ ⇒ ⇒ 项目级若要做 ⇒ ⇒ ⇒ **另开一批**（新功能 + 权限口径）；
- **模板运营与发布流程**仍开着 = **TODO-206**（本批只有 seed 写 `PUBLISHED`）；
- **`unit_system` 之后可被改**（`PATCH /projects/{id}/unit-system`）⇒ ⇒ ⇒ 模板默认值
  **只在 apply 那一刻**作用一次 ⇒ ⇒ ⇒ 后续改不影响 ⇒ ⇒ ⇒ 这是 D1 的语义，不是漏做。

---

## TODO-213: `meta/enums` 补 `UnitSystem` 组 ⇒ ⇒ ⇒ 前端单位制词表**不再手写** ✅ 已关闭（2026-11-30）

**来源**：2026-11-30 · P10-K 计划的验收逐条复核（§六 第 16 条）

**现状**：`GET /api/v1/meta/enums` 返回 **19 组**枚举（`meta_service.get_enums()`
是一个**手写的 dict**）⇒ ⇒ ⇒ **没有** `UnitSystem` 组
⇒ ⇒ ⇒ 而前端 `src/pages/bedd/UnitSystemSwitch.tsx:71-73` 把
`SI（kPa · ℃ · m）` / `US（psi · ℉ · ft）` **手写**在组件里
⇒ ⇒ ⇒ ⇒ 计划要的「前端从它取词表（**不手写**）」**没达成**
⇒ ⇒ ⇒ ⇒ 后端加一个词表值（将来 SI/US 之外再加一套）⇒ ⇒ ⇒ 前端**不会跟着变**
⇒ ⇒ ⇒ ⇒ ⇒ 而前端各处状态徽章（`StateBadge` 等）**都是从 meta/enums 取的**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 这一个**成了唯一的例外**。

**要做的**：① `app/services/meta_service.py::get_enums()` 加
`"UnitSystem": _enum_to_dict(UnitSystem, with_meta=False)`（`UnitSystem`
在 `app/models/enums.py:200`）⇒ ⇒ ② 前端 `metaApi` 加 `enums()`
（`GET /meta/enums`）⇒ ⇒ ③ `UnitSystemSwitch` 改成**从它取**，
拉失败时**退回**当前的 SI/US（老后端兼容）⇒ ⇒ ④ mock 的
`/api/v1/meta/enums` 补这一组 ⇒ ⇒ ⑤ 契约**不变**（`meta/enums` 的响应模型
已是 `EnumsResponse` ⇒ ⇒ ⇒ 只多一组 key）。

**归属**：小批（前端一处 + 后端一处 + mock 一处）⇒ ⇒ ⇒ 可与下一批搭车

---

### ✅ 落地记录（2026-11-30）

① **后端**：`app/services/meta_service.py::get_enums()` 加
`"UnitSystem"`（`with_meta=False` + **独立的** `_UNIT_SYSTEM_LABEL_ZH`
⇒ ⇒ ⇒ **不混进** `_STATE_LABEL_ZH` ⇒ ⇒ ⇒ 那张表是「**状态**标签表」）
⇒ ⇒ ⇒ `app/api/v1/meta.py::EnumsResponse` 加字段 ⇒ ⇒ ⇒ **契约**跟着变
（`EnumsResponse` 是**全列举**模型 ⇒ ⇒ ⇒ 前端 `types/api.d.ts` 已重生成）；
② **前端**：`metaApi.enums()` ⇒ ⇒ ⇒ `UnitSystemSwitch` 改成**从它取**
⇒ ⇒ ⇒ 拉失败 / 组缺失 ⇒ ⇒ ⇒ **退回**兜底词表（老后端兼容 ⇒ ⇒ ⇒ **页面不白屏**）
⇒ ⇒ ⇒ ⇒ ⚠️ **不按已知值过滤** ⇒ ⇒ ⇒ 后端加第三套 ⇒ ⇒ ⇒ 前端**也要显示**
⇒ ⇒ ⇒ ⇒ ⇒ （过滤掉 = 那个老缺口换个地方复发）；
③ **mock**：`src/mocks/seed/meta.ts` 补第 20 组（`EnumsResponse` 全列举
⇒ ⇒ ⇒ **少一组 `tsc` 就红** ⇒ ⇒ ⇒ 这就是漂移闸）；
④ **测试**：后端 `tests/api/v1/test_meta.py`（词表在不在 + 值 + label）
⇒ ⇒ ⇒ 前端 `tests/pages/bedd/UnitSystemSwitch.test.tsx`（3 例：
从后端取 / 拉不到退回 / **200 但少一组也退回**）；
⑤ **实测**：真后端 `/api/v1/meta/enums` ⇒ ⇒ ⇒ **20 组** + `UnitSystem`
⇒ ⇒ ⇒ label 逐字一致 ⇒ ⇒ ⇒ 浏览器 `/bedd` ⇒ ⇒ ⇒ 「显示单位制
`SI（kPa · ℃ · m）`」渲染 ⇒ ⇒ ⇒ 请求 200 · 控制台 0 error。

---
## TODO-214: P10-C 观测栈的三条长期决策**升格为 ADR-0052** ✅ 已关闭（2026-11-30）

**来源**：2026-11-30 · P10-E 的 ADR 补齐审计（`docs/adr/README.md` §补齐审计 第 8 行）

**现状**：P10-C 落地了三个**长期性**决策，但它们**没有升格为 ADR**：

| 决策 | 现在的落点 |
|---|---|
| `/metrics` 在生产环境**未配 token ⇒ 503 fail-closed** | `app/api/v1/metrics.py` · `app/core/config.py::metrics_token` 的 docstring |
| `/api/v1/status` **恒 200**（鉴权与 DB 解耦）| `app/api/v1/status.py` · `app/api/v1/auth.py::current_user_no_db_check` 的 docstring |
| 车道锁**同一 inode**（宿主与容器互斥）| `pcs-backend/scripts/compose_lane_lock.sh` 的注释 |

⇒ ⇒ ⇒ 三条都**写在代码里** ⇒ ⇒ ⇒ 读代码的人能看见
⇒ ⇒ ⇒ ⇒ ⇒ 但**「为什么这么决定」的来龙去脉**散在
⇒ ⇒ ⇒ ⇒ ⇒ 计划文件（`docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 半年后要查「为什么状态页恒 200」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能翻计划文件。

**为什么本批不补**：ADR 要写「决策当时的权衡」，⇒ ⇒ ⇒
⇒ ⇒ ⇒ 而 P10-C 的评审记录在 **`.wolf/buglog.json` + 评审批报告**里
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 不在本仓（`.gstack/` 已 gitignore ⇒ 报告只落本地）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 现在补 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能凭代码反推 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **那是「事后合理化」不是 ADR** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **下批**（有评审原文时）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**：写 `docs/adr/0052-observability-stack-decisions.md` ⇒ ⇒ ⇒
覆盖三条 ⇒ ⇒ ⇒ 并把 `docs/adr/README.md` 的清单补上它。

**验收**：README 的「补齐审计」第 8 行从 ❌ 变 ✅。

---

### ✅ 落地记录（2026-11-30）

- **ADR-0052**（`docs/adr/0052-observability-stack-decisions.md`）⇒ ⇒ ⇒ 三条决策各带
  「背景 / 决策 / **被否决的替代方案** / 后果 / 复核命令」；
- ⚠️ **本条「为什么本批不补」的理由已失效** ⇒ ⇒ ⇒ 那条理由是「评审原文不在仓里
  ⇒ ⇒ ⇒ ⇒ 只能凭代码反推 ⇒ ⇒ ⇒ 那是**事后合理化**」
  ⇒ ⇒ ⇒ ⇒ ⇒ 而**评审原文确实在** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `.wolf/buglog.json`（**在仓里** · P10-C 评审批 29 条修复的原始发现）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ bug-2227（共享密钥闸）· bug-2202 / 2219（状态页鉴权与 DB 解耦）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ bug-2220 / 2233（车道锁的 env 与 inode）· bug-2178（锁路径）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- `docs/adr/README.md`：**清单**加 0052 · **补齐审计**第 8 行 ❌ → ✅；
- ⚠️ **本文是事后补记**（决策 2026-11-23~25 · 本文 2026-11-30）
  ⇒ ⇒ ⇒ ⇒ ⇒ 「决策当时的权衡」只能取到**评审原始发现**这一层
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **今后若再改这三条 ⇒ ⇒ ⇒ 必须新建 ADR 并 supersede 本文** ⇒ ⇒ ⇒ ⇒ ⇒
## TODO-215: 「每个前端路由都有手册落点」**有自动化闸**了（54 条路由逐条查锚点）✅ 已关闭（2026-11-30）

**来源**：2026-11-30 · P10-E 的 D-E4（用户手册「各模块操作」验收口径）

**现状**：D-E4 定的验收口径是「**每个前端路由都有落点**」
⇒ ⇒ ⇒ 而 P10-E 落的 `scripts/check_docs_complete.sh` **只**查：
① 文件存在 + ≥ 最小行数 ② FAQ ≥20 条 ③ ADR 索引 ④ 依赖图不过期
⇒ ⇒ ⇒ ⇒ ⇒ **不查「路由 → 手册章节」的对应关系**。

⇒ ⇒ ⇒ 那条验收口径目前**只有人工核对**这一次证据
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 新增一个页面 ⇒ ⇒ ⇒ ⇒ ⇒ 手册里没有 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ gate 照样绿
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **口径与闸门不匹配**。

**为什么本批不做**：路由 → 章节的映射**没有机器可读的表示**
⇒ ⇒ ⇒ 要自动化 ⇒ ⇒ ⇒ 得在手册里加锚点标记 + 一个脚本解析
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **那是下一批的活**（本批已在手册里按路由写了「速查表」，人工可查）。

**要做的**：① 手册里给每个前端路由一个**稳定锚点**（如 `<a id="route-/pipe-net"></a>`）
⇒ ⇒ ⇒ ② `check_docs_complete.sh` 加一档：从 `pcs-frontend/src/App.tsx` 抽出 `path:`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 逐条查手册里有没有对应锚点 ⇒ ⇒ ⇒ ⇒ ⇒ 缺一条 ⇒ ⇒ ⇒ ⇒ ⇒ 非零退出。

**验收**：故意删掉一个路由的锚点 ⇒ ⇒ ⇒ `bash scripts/check_docs_complete.sh` 变红。

---

### ✅ 落地记录（2026-11-30）

- **新闸门**：`scripts/check_route_doc_coverage.py` ⇒ ⇒ ⇒ ① 从 `App.tsx` 抽**完整**
  路由路径（**括号嵌套**解析 ⇒ ⇒ ⇒ **不靠缩进** ⇒ ⇒ ⇒ 见下面的教训）
  ⇒ ⇒ ⇒ ② 扫 `docs/manual/*.md` 里的 `<a id="route-…"></a>`
  ⇒ ⇒ ⇒ ③ 缺一条 ⇒ ⇒ ⇒ **非零退出**；
- **接进合并前闸门**：`scripts/check_docs_complete.sh` 第 **⑤** 档；
- **锚点落位**：**54 条**路由的锚点放在**真正讲它的那一节**
  （`user-guide.md` 44 条 + `admin-guide.md` 10 条）；
- **手册补了 7 行**（此前**根本没有落点**的路由）：`/sep-equip` · `/common/*`（4 条）
  · `/bedd` · `/status`；
- **负向验收**（本条的验收口径）：删掉 `/pipe-net` 的锚点 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ `bash scripts/check_docs_complete.sh` ⇒ ⇒ ⇒ **exit 1** + 明确指出缺哪一条
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⚠️ **教训（已进 cerebrum）**：**缩进不是结构** ⇒ ⇒ ⇒ `App.tsx` 里有一行
`deliverables/signature-matrices` **只缩进 2 个空格**（其余同级是 6）
⇒ ⇒ ⇒ 「按缩进还原父子」的解析器把它后面三行（`pms` / `bedd` / `wizard`）
算成了它的**子路由** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 改成**括号嵌套**（并跳过字符串 / 注释）⇒ ⇒ ⇒ 与缩进、换行完全无关
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

---

## TODO-212: 生产镜像**从零重建 + 真镜像验证** ✅ 已关闭（2026-12-01）

**来源**：2026-11-30 · P10-C 评审批（#1 / #3 / #26 的配套）

**现状**：本机 **docker.io 不可达**（拉新镜像超时）⇒ ⇒ ⇒ 而
`uv sync --frozen` 要从 pypi 拉 ~150MB 的 wheel（numpy / scipy / pandas …）
⇒ ⇒ ⇒ **单次构建 >10 分钟** ⇒ ⇒ ⇒ ⇒ 而 harness 的长任务会被杀
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ **本机反复试了 4 次**（每次都重新下载 ⇒ ⇒ ⇒ 无缓存）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**已被真实验证的部分**（`.gstack/qa-reports/qa-report-pcs-frontend-2026-11-30-p10c-review-fixes.md`）：

| 项 | 状态 |
|---|---|
| `.dockerignore` 的**行为**（`.env` / `.venv` / `tests/` 不进上下文 · `data/` 与 psychro 数据**在**）| ✅ **实测**（用缓存镜像搭了个一次性构建验的）|
| Prometheus 入口脚本 + **6 条告警规则**加载 | ✅ **实测**（真 Prometheus）|
| Grafana 仪表盘预置（uid `pcs-overview`）| ✅ **实测**（真 Grafana + API）|
| 容器侧车道锁（宿主持锁 ⇒ ⇒ 容器被拒）| ✅ **实测**（docker 标记用例 2 passed）|

**仍缺**：**新镜像本身**（`ENV=production` fail-closed · **uv 缓存目录修复**
（`/opt/uvcache` 被删 ⇒ ⇒ ⇒ 非 root 建不出来 ⇒ ⇒ ⇒ compose 的 migrate/seed
在生产镜像里跑不起来）· 镜像源 build-arg）**没有在新镜像上跑过**。

⇒ ⇒ ⇒ 一次构建 >10 分钟 ⇒ ⇒ ⇒ 要么在**能拉镜像且不杀长任务**的环境跑，
⇒ ⇒ ⇒ 要么给 `uv sync` 加 BuildKit 缓存挂载（`--mount=type=cache`）
⇒ ⇒ ⇒ 让失败的构建**不丢下载缓存** ⇒ ⇒ ⇒ 否则每次都要重下 ~150MB。

**归属**：运维环境（或一台镜像源够快的机器）的一次性构建 + 冒烟

---


---

# F4-PRE 裁决表（2026-11-23 · P10-F · F4 前置批）

> **为什么有这张表**：F4-PRE 的主任务（FP-T1）是「**逐条裁决**」14 条遗留债
> ⇒ ⇒ 每条必须落成**三者之一**：① **本批修** ② **转某批**（写明批号）
> ③ **关闭**（写明理由 + 证据）
> ⇒ ⇒ **不许留「下一批」这种写法** —— 那正是这批债攒下来的原因。
>
> ⇒ ⇒ 本表 = 那 14 条的**唯一账本**（与计划文件末尾的表一一对应）。
> ⚠️ **190 / 191** 已在 2026-11-19 · P10-G 关闭 ⇒ ⇒ 此处只列**当时状态**。

| # | 条目 | 裁决 | 落点 / 证据 |
|---|---|---|---|
| **164** | 默认单测车道连开发库与真 Redis | ① 本批修 → **关闭** | 应用侧隔离（F2-T5）之外还有**残留**：`pg` 标记用例在默认车道会连**开发库**建隔离 schema ⇒ ⇒ 本批在 `tests/conftest.py` 加**收集期**闸（`pg` 用例只在车道跑）⇒ ⇒ 默认车道**零连真 PG** |
| **165** | 依赖真 Redis 语义的测试该迁 PG 车道 | ① 本批修 → **关闭** | `tests/conftest.py` 按 **fixture 名**（`real_redis`）**自动**标 `pg` ⇒ ⇒ 21 条用例（编辑锁 11 · 广播 8 · WS 2）进 PG 车道 ⇒ ⇒ **PG 车道 7 → 46 passed**（覆盖回来了）|
| **168** | 默认车道的漂移守卫仍连开发库 | ① 本批修 → **关闭** | 5 处全部离开默认车道：3 个标 `pg`（sim_tower / streams_sim_fields / sim_unit_op）· `test_sqlite_check_constraint_overrides` 标 `pg` 且**改指车道库**（原来连 `pcs_test` 建探针表）· psychro 那条本就 `pcs_test` 门 ⇒ ⇒ 默认车道零连 PG |
| **171** | `DefinitionService.update` 写闸无独立断言 | ③ **关闭** | **已有**：`test_update_cannot_repoint_a_definition_to_an_ungranted_project`（P10-G · `09c9282`）⇒ ⇒ 守卫与断言都在 ⇒ ⇒ 不是缺口 |
| **173** | `config.py` 8 端点角色闸无 403 断言 | ① 本批修 → **关闭** | `tests/api/v1/test_config_role_gates.py`：**11 条**端点逐条 403（角色闸走**角色字符串** ⇒ 不受项目守卫 mock 影响 ⇒ ⇒ 断言是真的）+ **AST 完整性守卫**（新增带闸门的端点忘了写 ⇒ ⇒ 红）|
| **176** | 默认 `client` 把项目守卫 mock 成永远 True | ③ **关闭** | 这是**设计**（让非守卫测试不被授权绑死）⇒ ⇒ 对策是 `strict_client` + **台账棘轮**（FP-T2 已把它从计数改成**清单**）⇒ ⇒ 「已覆盖」的复核口径 = 「这条断言用的是 `strict_client`」⇒ ⇒ **有工具了** ⇒ ⇒ 不是缺陷 |
| **177** | 公司级模板（`project_id IS NULL`）不可执行 | ② **转 P10-J** | 要改契约（`ReportExecuteRequest` 加 `project_id`）= **新功能** ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-23-p10-j-feature-backlog.md`（P10-J-T1）⇒ ⇒ **待人裁** |
| **181** | `records.py` / `report.py` 项目守卫零断言 | ① 本批修 → **关闭** | `records.py` 三条此前已入台账（P9B-4 批 4）；`report.py` **4 条**本批补 `strict_client` 断言（`tests/api/v1/test_report_project_guard.py`）+ 删掉那条**恒真**断言（`status_code in (200, 404)`）⇒ ⇒ 变异自证（删守卫 ⇒ ⇒ 3 条红）|
| **183** | `test_project_level_uses_project_access_not_admin` 断言恒真 | ① 本批修 → **关闭** | 根因：字典初值是 `True` ⇒ ⇒ 「守卫被调用过」与「守卫从没被调用」都绿 ⇒ ⇒ 改成 `False` ⇒ ⇒ 变异自证（删守卫 ⇒ ⇒ 2 条红）|
| **187** | 两种 404 文案不同 ⇒ 存在性可枚举 | ② **转 P10-I · T2**（**2026-11-23 已裁：选 A**） | 改 404 文案 = **改守卫逻辑** ⇒ ⇒ 超出 F4-PRE 的批次边界 ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-23-p10-i-report-review-publish.md` ⇒ ⇒ ⚠️ **范围已实测收窄**：守卫 140 处调用里 **124 处 project 级已经同形** ⇒ ⇒ 真正要改的只有 **12 族** ⇒ ⇒ ≈ 30~40 行 ⇒ ⇒ 落地条目 **TODO-187b**（🟢 low）|
| **188** | `GET /user-projects/me` 角色清单不全 ⇒ 合法用户 403 | ① 本批修 → **关闭** | 根因是**手抄第二份清单** ⇒ ⇒ 角色白名单提为**模块级常量** `app.api.v1.config.ALLOWED_ROLES`（唯一真相源）⇒ ⇒ `/me` 改用 `*ALLOWED_ROLES` ⇒ ⇒ **抄漏**不再可能 ⇒ ⇒ 顺带修**同族笔误** `PROCESS_CONTROLLOR`（批量提交端点）⇒ ⇒ 11 条断言 |
| **189** | 两个「不 mock 守卫」的 client ⇒ 棘轮看不见其中一个 | ① 本批修 → **关闭** | `tests/test_audit_guard.py` 改用 `strict_client`（唯一真相源）⇒ ⇒ 另加**架构守卫**：「自建 ASGI client 的文件集合**冻结**」⇒ ⇒ 不会有第三个 |
| **190** | `obsolete` 不查 `created_by` | ③ 已关闭 | 2026-11-19 · P10-G（人裁决①：PUBLISHED 禁自审 / DRAFT 自己能删）⇒ ⇒ 4 条用例 + 2 条变异自证 |
| **191** | 前端「保存并发布」对创建人自己无提示 | ③ 已关闭 | 2026-11-19 · P10-G（人裁决①：拆成「保存草稿」+ 发布置灰）⇒ ⇒ 3 条前端用例 + 变异自证 |

⇒ ⇒ **裁决分布**：① 本批修 **8 条** · ② 转批 **2 条**（P10-I / P10-J）
· ③ 关闭 **4 条**（190 / 191 早已关 · 171 / 176 本批关）
⇒ ⇒ **没有一条留在「未定」** ⇒ ⇒ F4 开工前台账是干净的。

---


---

### ✅ 落地记录（2026-11-30 · TODO-212 批）

**真镜像验证完成**（证据落 `docs/deploy-prerequisites.md` 的「附 · 生产镜像」段）
⇒ ⇒ ⇒ 查出并修掉 **3 个**缺陷：

| # | 缺陷 | 修法 |
|---|---|---|
| 1 | 🔴 **镜像根本起不来**（`fittings K 值表 fixture 缺失`）| fixture 迁 `data/`（运行时数据落点）· service 与单测共用同一份 |
| 2 | 🔴 **compose 的 migrate/seed 挂死 6 分钟**（`uv run` 等缓存锁）| 两个写者**直用 `/opt/venv`**（与 Dockerfile 自己的原则一致）|
| 3 | 🟡 **同类第二处**（`flash/saturation_helper.py` 仍读 `tests/`）| **TODO-216**（懒加载 ⇒ 不阻塞启动）|

**五项验证**（命令 + 输出在文档里）：fail-closed（`SECRET_KEY` 断言）· uv 缓存目录可写
· flock 在镜像里 · compose migrate/seed **exit 0** · 车道锁互斥（容器被拒 exit 1）。

⚠️ **仍剩一项**（**不是**代码问题）：**从零重建**（`docker build`）本轮**下不完**
⇒ ⇒ ⇒ `pypi.org` 极不稳（单个 wheel 600 s 超时 × 重试 ⇒ ⇒ ⇒ 一轮 > 25 分钟）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本轮**的验证改用「既有镜像 + 叠一层新源码」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

---

## TODO-216: `flash/saturation_helper.py` 的 golden fixture 迁 `data/` ✅ 已关闭（2026-12-01）

**来源**：2026-11-30 · TODO-212 的**真镜像实测**（生产镜像起不来 ⇒ ⇒ ⇒ 顺藤摸到的同类）

**现状**：`app/services/flash/saturation_helper.py:27-33` 的 `_FIXTURE_PATH` 指向
`tests/services/psychro/fixtures/golden_saturation_w_ashrae.json`
⇒ ⇒ ⇒ 而生产镜像的 `.dockerignore` **排除 `tests/`**
⇒ ⇒ ⇒ ⇒ ⇒ **但它是懒加载**（`_load_golden_fixture()` 在函数里）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **导入不炸** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **今天不炸的原因**：`verify_saturation_w` / `get_golden_saturation_w_kg_kg`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **只被测试调用**（`tests/services/psychro/…`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**为什么现在不修**：它**不阻塞**镜像启动 ⇒ ⇒ ⇒ ⇒ ⇒ 而 TODO-212 的镜像重建
⇒ ⇒ ⇒ ⇒ ⇒ 已经在跑 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **单独一批**做（跟 TODO-212 的**构建**解耦 ⇒ ⇒ ⇒ 免得构建被改动打断）

**要做的**：fixture 迁 `pcs-backend/data/`（与 TODO-212 修的那个**同落点**）
⇒ ⇒ ⇒ service 与单测共用同一份 ⇒ ⇒ ⇒ 顺手扫一遍 `app/` 里**还有没有**别的
「运行时读 `tests/`」⇒ ⇒ ⇒（TODO-212 修的那两处已扫过 ⇒ ⇒ ⇒ 但**全仓**只扫了
`app/services/pipe` 与 `app/services/flash` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**闭合记录（2026-12-01）**：

| 项 | 落地 |
|---|---|
| fixture 迁移 | `git mv tests/services/psychro/fixtures/golden_saturation_w_ashrae.json` → `pcs-backend/data/golden_saturation_w_ashrae.json` |
| service | `app/services/flash/saturation_helper.py` 的 `_FIXTURE_PATH` → `parents[3] / "data" / …` |
| 单测 | `tests/services/flash/test_saturation_helper.py` + `tests/services/psychro/test_saturation_water_content_service.py` 共用同一份 |
| **架构守卫** | `tests/architecture/test_no_runtime_tests_path.py` —— **AST** 判据（扫 `app/**/*.py`，凡「路径拼接」节点里出现 `"tests"` / `"tests/…"` ⇒ ⇒ ⇒ 报红）⇒ ⇒ ⇒ docstring 里**提到** `tests/…`（当出处引用）**不算** ⇒ ⇒ ⇒ 附**自测**（喂造出来的违规代码 ⇒ ⇒ ⇒ 判据必须报出来）⇒ ⇒ ⇒ **这一类不许再复发** |
| 真镜像实测 | 镜像重建 exit 0 ⇒ ⇒ ⇒ 镜像内 `/app/data/golden_saturation_w_ashrae.json` **在** · `/app/tests` **不存在** ⇒ ⇒ ⇒ `get_golden_saturation_w_kg_kg(20.0, 101.325)` = **0.014760495**（修复前此处必是 FileNotFoundError）|
| buglog | `bug-2252` |

## TODO-060（原）: `record_type` 存在两套词表（类名 vs 表名）

| URL 空间 | 词表 | 例 |
|---|---|---|
| `/change-impact/{record_type}` | **类名**（`RECORD_TYPE_REGISTRY` 的键） | `PipingResult` / `CostEstResult` |
| `/results/{id}`（PATCH 6 个端点）+ `/locks/{record_type}` | **表名** | `cost_est_results` / `psychro_results` |
| `record_comments.record_type`（DB 列） | **类名** | `PipingResult` |

⇒ 同一概念（「这条记录是什么类型」）**三处三套写法**。

- **发现**：2026-10-20，P9A-4 D3 实施时（`change_impact.py` 加 `confirm` 端点，
  必然要选一个词表）。
- **为什么当时没统一**：D3 的新端点与既有的 `confirm-recalc` **同一个 URL
  空间** ⇒ 必须跟它一致（类名）；而 D2 的编辑 guard 与 `/locks` 是**另一个
  URL 空间**，且已在 SPEC §6.21 P9A-LCK-001~006 写死了表名 ⇒ 改它要连带改
  SPEC 与前端契约。
- **转换路径存在**：`model.__tablename__` ↔ `RECORD_TYPE_REGISTRY` 双向可换
  ⇒ 归一不是技术问题，是**要不要现在动**的判断。
- **风险（不动的代价）**：前端把 `CostEstResult` 传给 `/locks` 会静默落空
  （锁服务不校验类型 ⇒ 锁写到一个没人读的名字上）；反过来把
  `cost_est_results` 传给 `/change-impact` ⇒ 404（注册表查不到）。
  ⇒ 两边都**不会报错给用户看** ⇒ 属「错得安静」的一类。
- **建议**：随 P9A 前端接 §6.21 时一并归一（前端本来就要按 SPEC 新写这两处
  调用）⇒ 一次性改 SPEC + 两处后端 + 前端类型定义。**不要**在 D lane 内
  单方面改后端（会把已发布的契约与 SPEC 对不上）。
- **严重度**：MEDIUM（当前无调用方 ⇒ 无实际故障；前端接的时候必须一起改）
- **关联**：ADR-0050（同一形状的词表分叉）、ADR-0048 §⑥、
  `docs/PCS-UI-SPEC.md` §6.21、`RECORD_TYPE_REGISTRY`（见 TODO-048）

</details>

## TODO-172: **publish 的职责分离未定义**（产品语义待定 · **不是**越权缺口）🟡

⚠️ **2026-11-18 · 人裁决重写** —— 本条原先被写成「缺陷」（「别人也能发」⇒ ⇒
当成了 low 级越权）⇒ ⇒ **那个描述是错的** ⇒ ⇒ 它把「**职责分离未定义**」
写成了「权限漏洞」⇒ ⇒ ⇒ 现在按**产品语义待定**重写。

**现状**（2026-11-18 · F3-T2a 核实）：

`report_builder.py` 的 `publish` / `obsolete` **端点层**有
`require_roles(actor, "REVIEWER", "APPROVER", "SYSTEM_ADMIN")` ⇒ ⇒
service 层的 `publish(def_id=...)` / `obsolete(def_id=...)`
**不查 `created_by`** ⇒ ⇒ ⇒ 现状是：

| 问题 | 现状 |
|---|---|
| ① 审核者能否审核**自己创建**的定义？ | **能** —— 任何 REVIEWER+ 都能发任何定义，包括自己的（⚠️ 既有测试 `test_publish_requires_reviewer_role` 的 docstring 写的是「**创建人自己不能**发布」⇒ ⇒ **与现状相反** ⇒ ⇒ 见下） |
| ② 审核者是否需要对定义关联的 `project_id` 有授权？ | **不需要** —— 审核者可以对一个自己**无授权**的项目发布定义 |

⚠️ **为什么这不是越权缺口**：①+③ 已把攻击链断死（**TODO-174**，已修）⇒ ⇒
定义**建不出来**指向别人项目、**执行不了**别人的 scope ⇒ ⇒ ⇒ 「别人能发我的定义」
这条**拿不到我的数据** ⇒ ⇒ ⇒ 收益只是「**多一道防线**」⇒ ⇒ ≠ 越权。

⚠️ **实测（2026-11-18 · 探针）**：既有测试
`test_publish_requires_reviewer_role` 的 docstring 写着「**创建人自己不能**发布
—— 否则审批这一步形同虚设」⇒ ⇒ **但这条意图并没有被守住**：

- 该测试之所以绿 ⇒ ⇒ 是因为它的创建人是 **DESIGNER**（不在 `PUBLISH_ROLES` 里）
  ⇒ ⇒ ⇒ **它挡的是角色闸，不是「自审自批」**；
- 探针实测：**创建人自己是 REVIEWER** ⇒ ⇒ 发布自己创建的定义 ⇒ ⇒ **HTTP 200**
  ⇒ ⇒ ⇒ 「自审自批」是**允许**的。

⇒ ⇒ ⇒ **那条断言不敏感于它命名的缺陷** ⇒ ⇒ 与 TODO-171 **同族**
⇒ ⇒ ⇒ 独立登记为 **TODO-178**（断言缺口 · 技术债）⇒ ⇒ ⇒ **它的修法取决于本条
（产品语义）的裁决**。

**要裁决的**（**产品语义 + 审批流程设计** ⇒ ⇒ 不是代码能定的）：

- ① publish 的正确语义是「**审核角色审批 DRAFT 定义**」（SPEC §3.2.2(6)）
  ⇒ ⇒ 那么：**审核者能不能审自己创建的定义**？
- ② 审核者**必须**对定义关联的项目有授权吗？
- ③ 还是允许「**公司级审核者**」审所有项目的定义（= 现状）？

**归属**：P10-F 之外的独立批（产品语义 + 审批流程设计）· **不在 P10-F 修**

## TODO-175: `POST /projects` 允许 SYSTEM_ADMIN 在**别人**的 FORMAL 工作区里建项目（产品语义待定）🟡

**现状**（2026-11-18 · F3-T2a 核实 · 人裁决「**不并入 B 档**」⇒ ⇒ 因为越权面 ≈ 0）：

`POST /api/v1/projects`：

| 事实 | 位置 |
|---|---|
| **只有 SYSTEM_ADMIN 能调** | `app/api/v1/projects.py:119` `require_roles(user, "SYSTEM_ADMIN")` |
| 校验工作区**存在** + 必须是 **FORMAL** | `:120-137`（非 FORMAL ⇒ 422 `WORKSPACE_NOT_FORMAL`） |
| 自动授权给**请求方自己** | `:189-201` `grant_project_access(user_id=user.user_id, …, role_in_project="PROJECT_LEAD")` |
| 授权键钉在**请求方的身份**上 | bug-2150 的修法（不用 `ensure_user_row` 的返回值 ⇒ 免得授权落到遗留身份） |

⇒ ⇒ ⇒ **它写的授权行是「给自己的」** ⇒ ⇒ **不产生「给他人授权」的路径**
⇒ ⇒ ⇒ SYSTEM_ADMIN 建的项目归他 ⇒ ⇒ **没有越权** ⇒ ⇒ ⇒ 并入 B 档会**稀释
B 档的结论密度**（人裁决）⇒ ⇒ ⇒ **不并入**。

⚠️ **唯一的小瑕疵**（不是越权）：`workspace_id` 是**客户端可填**的
⇒ ⇒ SYSTEM_ADMIN 可以在**别人的 FORMAL 工作区**里建项目
⇒ ⇒ 而那个工作区的 owner **不会**自动获得项目授权
⇒ ⇒ ⇒ 项目「**住在**别人的工作区里却不属于他」（可见性按 `user_projects`）
⇒ ⇒ ⇒ 那个 owner **看不见**这个项目。

**要裁决的**（**产品语义**）：

① SYSTEM_ADMIN 能不能**替别人**建项目？
② 如果能 ⇒ ⇒ 工作区 owner 是否应自动获得项目授权（`PROJECT_LEAD` 或 `VIEWER`）？
③ 如果不能 ⇒ ⇒ 是否应禁止在**非自己 owner** 的工作区建项目？

**归属**：P10-F 之外的独立批（**产品语义**，不是安全缺口）

⚠️ **联动**：若 F3-T3a 审 `workspaces.py` 时发现「工作区 owner 看不到住在自己
工作区里的项目」**可被利用**（例：owner 能删工作区 ⇒ ⇒ 项目 CASCADE 删除）
⇒ ⇒ 那是**另一条** ⇒ ⇒ 单独登记 ⇒ ⇒ 不属于本条。

## TODO-217: TODO 台账的「已关闭 N 条」**与两份索引表对不上** 🟢

**来源**：2026-12-01 · TODO-216 批次收尾时**顺手核对**发现的**先前记账漂移**

**现状**：三处数字互不相等 ⇒ ⇒ ⇒ 头部的「已关闭 N 条」是**声明**，两份索引表是**事实**：

| 位置 | 口径 | 数字 |
|---|---|---|
| `TODOS.md` 头部 | 声明 | **108** |
| `TODOS.md` 底部「已关闭」索引表 | 事实 | **117** 行 / **117** unique |
| `docs/archives/TODOS-closed.md` 底部索引表 | 事实 | **105** 行 / **105** unique |

⇒ ⇒ ⇒ 归档表**缺 12 行**（`TODO-200` ~ `TODO-211`）⇒ ⇒ ⇒ 这 12 条是归档之后
才关的 ⇒ ⇒ ⇒ 关的时候**只更新了本文件的表**，没同步归档 ⇒ ⇒ ⇒ ⇒ 漂移就是这么来的。

⚠️ **为什么不顺手改**：① 计数口径本身**没定义**（「关掉的条目」= 有正文的？
= 索引表里有行的？两者不等）⇒ ⇒ ⇒ 改数字前得先把口径定下来；
② 归档表的 12 行要**逐条抄**（不能脚本生成 ⇒ ⇒ ⇒ 抄错就是新的漂移）；
③ 本仓已有记录：`scripts/slim_todos.py` **会误归档** ⇒ ⇒ ⇒ 自动搬运工具在这件事上
**不可信** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**：① 定死口径（建议：**「索引表里的 unique 行数」** = 唯一真相源）
⇒ ⇒ ⇒ ② 让 `slim_todos.py` **同步写两份表**（或干脆**只留一份** ⇒ 归档文件只留正文）
⇒ ⇒ ⇒ ③ 头部数字**由脚本算** ⇒ ⇒ ⇒ 不再手写 ⇒ ⇒ ⇒ ⇒ 以后不会漂。

**归属**：台账工具的一小批（与 TODO-213~215 那类「闸门」同类）

**闭合记录（2026-12-01）**：

| 项 | 落地 |
|---|---|
| **① 口径定死** | 「已关闭」= `TODOS.md` 文末「已关闭」表里**编号列**匹配 `TODO-\d+[a-z]?` 的行（**去重**）⇒ ⇒ ⇒ 「（批次汇总）」与 `TODO-121~127` 这种**范围行不算编号**；「还开着」= 正文里**标题以编号开头** ∧ **不在**已关闭集合里 ⇒ ⇒ ⇒ `## 3 · TODO-177 …` 这种**编号不领头**的标题**不算条目** |
| **② 单一真相源** | 归档文件里那张**第二份**索引表**删掉**（105 行）⇒ ⇒ ⇒ 唯一真相源 = `TODOS.md` 文末那张 ⇒ ⇒ ⇒ `scripts/slim_todos.py` 改成：**不再**给归档写索引、**改从 `TODOS.md` 自己**的已关闭表读既有行 ⇒ ⇒ ⇒ ⇒ 漂移的根源断掉 |
| **③ 数字由脚本算** | 头部两个数字**由迁移脚本重算**（107→**118** / 73→**73**）⇒ ⇒ ⇒ 不再手写 |
| **闸门** | 新增 `scripts/check_todo_ledger.py`（**8 条**判据）⇒ ⇒ ⇒ 自测 **16 passed**（`pcs-backend/tests/scripts/test_check_todo_ledger.py`）⇒ ⇒ ⇒ 接进 `scripts/check_docs_complete.sh` 第 **⑥** 档 |
| **顺带修的漂移** | ① 已闭却还在 open 表的 **3 条**（`TODO-060` / `TODO-172` / `TODO-175`）⇒ ⇒ ⇒ 正文搬进归档；② 漏列的 **3 条**（`TODO-047` / `048` / `049`）⇒ ⇒ ⇒ 补进 open 表；③ closed 表里**重复编号**的 `TODO-121` ⇒ ⇒ ⇒ 汇总行改成范围写法 `TODO-121~127`；④ 归档的 `## ✅ DONE —— TODO-xxx` 老格式 ⇒ ⇒ ⇒ 闸门 C8 改用**宽**口径（88 条全查） |

⇒ ⇒ ⇒ ⚠️ **教训**（**假绿的两种形态**）：
① **数量相等 ≠ 内容对**：实测 open 表 **74 行**、正文真开着 **74 条**
⇒ ⇒ ⇒ 数量**恰好相等** ⇒ ⇒ ⇒ 却有 **3 条错位**（表里是已闭的 060/172/175，
正文里却是漏列的 047/048/049）⇒ ⇒ ⇒ ⇒ 闸门必须断**集合**；
② **两份索引表 = 两份真相**：手工关闭条目只改一处 ⇒ ⇒ ⇒ 另一处**永远是旧的**
⇒ ⇒ ⇒ ⇒ 「谁最后关的、关在哪张表里」就没人知道了。

⚠️ **仍未解决（另立 TODO）**：`scripts/slim_todos.py` **仍会误归档**
（`TODO-197b` / `TODO-204` / `TODO-205`）⇒ ⇒ ⇒ 本批**只干跑验证**、**没有 `--write`**
⇒ ⇒ ⇒ 误归档本身是**另一件事**（它会动正文 ⇒ ⇒ ⇒ 需人裁哪些该搬）。

**闭合记录（2026-12-01）**：

| 项 | 落地 |
|---|---|
| **① 口径定死** | 「已关闭」= `TODOS.md` 文末「已关闭」表里**编号列**匹配 `TODO-\d+[a-z]?` 的行（**去重**）⇒ ⇒ ⇒ 「（批次汇总）」与 `TODO-121~127` 这种**范围行不算编号**；「还开着」= 正文里**标题以编号开头** ∧ **不在**已关闭集合里 ⇒ ⇒ ⇒ `## 3 · TODO-177 …` 这种**编号不领头**的标题**不算条目** |
| **② 单一真相源** | 归档文件里那张**第二份**索引表**删掉**（105 行）⇒ ⇒ ⇒ 唯一真相源 = `TODOS.md` 文末那张 ⇒ ⇒ ⇒ `scripts/slim_todos.py` 改成：**不再**给归档写索引、**改从 `TODOS.md` 自己**的已关闭表读既有行 ⇒ ⇒ ⇒ ⇒ 漂移的根源断掉 |
| **③ 数字由脚本算** | 头部两个数字**由迁移脚本重算**（107→**118** / 73→**74**）⇒ ⇒ ⇒ 不再手写 |
| **闸门** | 新增 `scripts/check_todo_ledger.py`（**8 条**判据）⇒ ⇒ ⇒ 自测 **16 passed**（`pcs-backend/tests/scripts/test_check_todo_ledger.py`）⇒ ⇒ ⇒ 接进 `scripts/check_docs_complete.sh` 第 **⑥** 档 |
| **顺带修的漂移** | ① 已闭却还在 open 表的 **3 条**（`TODO-060` / `TODO-172` / `TODO-175`）⇒ ⇒ ⇒ 正文搬进归档；② 漏列的 **3 条**（`TODO-047` / `048` / `049`）⇒ ⇒ ⇒ 补进 open 表；③ closed 表里**重复编号**的 `TODO-121` ⇒ ⇒ ⇒ 汇总行改成范围写法 `TODO-121~127`；④ 归档的 `## ✅ DONE —— TODO-xxx` 老格式 ⇒ ⇒ ⇒ 闸门 C8 改用**宽**口径（88 条全查） |

⇒ ⇒ ⇒ ⚠️ **教训**（**假绿的两种形态**）：
① **数量相等 ≠ 内容对**：实测 open 表 **74 行**、正文真开着 **74 条**
⇒ ⇒ ⇒ 数量**恰好相等** ⇒ ⇒ ⇒ 却有 **3 条错位**（表里是已闭的 060/172/175，
正文里却是漏列的 047/048/049）⇒ ⇒ ⇒ ⇒ 闸门必须断**集合**；
② **两份索引表 = 两份真相**：手工关闭条目只改一处 ⇒ ⇒ ⇒ 另一处**永远是旧的**
⇒ ⇒ ⇒ ⇒ 「谁最后关的、关在哪张表里」就没人知道了。

⚠️ **仍未解决（另立 TODO-218）**：`scripts/slim_todos.py` **仍会误归档**
（`TODO-197b` / `TODO-204` / `TODO-205`）⇒ ⇒ ⇒ 本批**只干跑验证**、**没有 `--write`**
⇒ ⇒ ⇒ 误归档本身是**另一件事**（它会动正文 ⇒ ⇒ ⇒ 需人裁哪些该搬）。
## TODO-204: 项目向导**弃单**留下 ACTIVE 空项目 + 占用 FORMAL 工作区（无回滚路径） 🟢

✅ **已落地**（2026-11-25 · P10-K）：向导第 1 步建的项目一律 **`status='DRAFT'`**
⇒ ⇒ ⇒ 第 4 步「确认」才转 `ACTIVE` ⇒ ⇒ ⇒ 弃单项目**可被识别**（运维一句
`status='DRAFT'`）⇒ ⇒ ⇒ ⚠️ **仍然没有删除能力**（本仓没有删除项目的端点）
⇒ ⇒ ⇒ ⇒ 第 2/3 步失败 ⇒ ⇒ ⇒ **保留项目 + 明确告知 + 两个出口**
（去项目页 / 留在本页重试）⇒ ⇒ ⇒ ⇒ **占用工作区**这件事**没有解决**
（一个工作区只能挂一个项目 ⇒ ⇒ ⇒ 建了就占着）⇒ ⇒ ⇒ 但那是**人裁**的结果
（2026-11-24：「项目先建，其余都是项目下的动作」）⇒ ⇒ ⇒ ⇒ 故本条**关闭**。

**来源**：2026-11-24 · plan-eng-review · P10-K 评审

**现状**（实测）：

| 事实 | 位置 |
|---|---|
| `Project` **只有 ACTIVE 一态**（ARCHIVED 在 Workspace 层落地）| `pcs-backend/app/models/project.py:46-47` |
| `projects.status` 是 `String(20)`，**但全仓没有任何代码读它** | `models/project.py:80` · `grep "Project.status"` 在 `app/` 下**零命中** |
| `POST /projects` 建项目时**回填 `workspaces.project_id`** ⇒ 工作区被占用 | `pcs-backend/app/api/v1/projects.py:198` |
| **一个工作区只能挂一个项目**（第二个 ⇒ 409）| `projects.py:143-158` |
| **没有项目删除端点**（`projects.py` 只有 POST / GET-by-id / PATCH-`product-category`）| `projects.py` |

⇒ ⇒ ⇒ **向导弃单 ⇒ 一个 ACTIVE 空项目 + 一个不可复用的 FORMAL 工作区 ⇒ 且无任何清理手段**

**✅ 人裁（2026-11-25）**：**给项目加 `DRAFT` 态** ⇒ ⇒ 向导第 1 步建项目时落 `DRAFT` ⇒ ⇒ 第 4 步「确认」时转 `ACTIVE` ⇒ ⇒ ⇒ **弃单 = 一个可按 `status` 识别的 DRAFT 项目** ⇒ ⇒ ⇒ **不再需要单独的清理脚本**（运维按 `status='DRAFT'` 一句即可）
⇒ ⇒ ⇒ ⚠️ 这**兑现 SPEC §12.4 V1.6 早就承诺过的「项目两态 DRAFT/ACTIVE」**（模型里一直没落地）
⇒ ⇒ ⇒ ⚠️ `projects.status` **今天无人读** ⇒ ⇒ ⇒ 加这个态**行为影响几乎为零**（只加一个 `CHECK` 约束防第三种值）

**落地位置**：P10-K 计划（`docs/superpowers/plans/2026-11-24-p10-k-spec75-project-wizard.md`）· 任务 **W-2c**（枚举 + CHECK）+ **W-2d**（激活端点）

**归属**：P10-K（**本批内落地** ⇒ ⇒ 落地后本条**关闭**）

---

## TODO-205: `/wizard` 的导航项对所有人可见，但**建项目与加人员都只收 SYSTEM_ADMIN** 🟢

✅ **已落地**（2026-11-25 · P10-K）：`/wizard` **挪进 admin 组**
（`MainLayout.tsx` 的「管理」组 ⇒ ⇒ ⇒ 只在 `isSystemAdmin` 时渲染）
⇒ ⇒ ⇒ 非 SYSTEM_ADMIN **根本看不到入口** ⇒ ⇒ ⇒ 不会出现「进去才发现没权限」。

**来源**：2026-11-24 · plan-eng-review · P10-K 评审

**现状**（实测）：

| 事实 | 位置 |
|---|---|
| `POST /projects` ⇒ **`require_roles(user, "SYSTEM_ADMIN")`** | `pcs-backend/app/api/v1/projects.py:120` |
| `POST /user-projects/grant` ⇒ **`require_roles(actor, "SYSTEM_ADMIN")`** | `pcs-backend/app/api/v1/user_projects.py:86` |
| 向导路由 `/wizard` 注册在**普通组**（非 admin 门）| `pcs-frontend/src/App.tsx:158` |
| 导航项在 `MainLayout.tsx:123` 的**普通组** | `pcs-frontend/src/layouts/MainLayout.tsx:123` |

⇒ ⇒ ⇒ **非 SYSTEM_ADMIN 点进向导 ⇒ 第 1 步就 403，且没有任何前置解释**

**✅ 人裁（2026-11-25）**：**`/wizard` 挪进 admin 组**（与 `/admin/projects` 同口径）⇒ ⇒ ⇒ 非 SYSTEM_ADMIN **根本看不到入口** ⇒ ⇒ ⇒ 不会有「进去了才发现没权限」⇒ ⇒ ⇒ ✅ **本条关闭**

**落地位置**：P10-K 计划 · 任务 **W-6**（`src/layouts/MainLayout.tsx`）

**归属**：P10-K（**本批内落地**）

---

## TODO-218: `scripts/slim_todos.py` **仍会误归档**（`TODO-197b` / `TODO-204` / `TODO-205`） 🟡

**来源**：2026-12-01 · TODO-217 批的**干跑**（`python3 scripts/slim_todos.py` 不带 `--write`）

**现象**：干跑输出「**本次归档条目: 3 条**」⇒ ⇒ ⇒ 要搬的是
`TODO-197b` / `TODO-204` / `TODO-205` ⇒ ⇒ ⇒ 而这三条**都还在台账的 open 表里**
⇒ ⇒ ⇒ `TODO-204` / `TODO-205` 的 closed 表行写着「✅ 人裁：…（P10-K 内落地）」
⇒ ⇒ ⇒ `TODO-197b` 的 open 表行写着「✅ **已落地**」⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **判据是「正文里有 ✅ 状态行」** ⇒ ⇒ ⇒ 而那**不等于**条目已闭。

⚠️ **本批只干跑、没有 `--write`** ⇒ ⇒ ⇒ 台账**没被动过** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 这条是 TODO-217 顺手撞见的**另一件事** ⇒ ⇒ ⇒ 登记在此。

**要做的**：① 把「已闭」的判据从**状态行**改成**「closed 表里有它」**
⇒ ⇒ ⇒ （单一真相源 ⇒ ⇒ ⇒ 脚本不该自己猜）⇒ ⇒ ⇒ ② 手工确认那三条
（`TODO-197b` / `TODO-204` / `TODO-205`）**该不该搬** ⇒ ⇒ ⇒ **需人裁**
⇒ ⇒ ⇒ ③ 改完必须再跑一次干跑 ⇒ ⇒ ⇒ 「本次归档条目: 0 条」才算对。

**归属**：台账工具的一小批（与 TODO-217 同族）

**闭合记录（2026-12-01）**：

| 项 | 落地 |
|---|---|
| **判据改成唯一判据** | `is_closed()` 现在**只**看「已关闭」表里有没有它 ⇒ ⇒ ⇒ 脚本**不再自己猜**「正文里有没有 ✅」⇒ ⇒ ⇒ 旧判据（标题 / 状态行 / 「只有一个 ✅ 小节」）**全删** |
| **回归守卫** | 自测 `test_slim_todos_does_not_archive_a_merely_checkmarked_entry` ⇒ ⇒ ⇒ 正文里有 ✅ 但**不在** closed 表 ⇒ ⇒ ⇒ **不许被搬** |
| **正向用例** | `test_slim_todos_archives_an_entry_that_is_in_the_closed_table` ⇒ ⇒ ⇒ closed 表里有它 ⇒ ⇒ ⇒ 正文**该**被搬 |
| **误归档的根因** | `TODO-197b` 的正文里**恰好只有一个** ✅ 小节 ⇒ ⇒ ⇒ 旧判据据此判它「整条已闭合」⇒ ⇒ ⇒ 而它**根本不在** closed 表里 ⇒ ⇒ ⇒ ⇒ **台账说它开着、脚本说它闭了** |
| **顺带修的台账矛盾** | `TODO-206` / `207` / `208` / `209` / `211` 的 **closed 表行说闭了、正文却写着还有后续**（「流程本身仍开着」/「未在浏览器通道验过」/「形态待裁」）⇒ ⇒ ⇒ **移出 closed 表、回到 open 表**⇒ ⇒ ⇒ 保守方向：**不埋掉任何还开着的活** |
| **结构修正** | `TODO-047` / `048` / `049` 原是挂在 `## TODO-046` 下的 **level-3 子节**（主题其实无关）⇒ ⇒ ⇒ 提升为 **level-2** ⇒ ⇒ ⇒ 脚本与闸门才都能认它们是独立条目 |
| **结果** | 干跑「**本次归档条目: 0 条**」⇒ ⇒ ⇒ 脚本与台账**完全一致** ⇒ ⇒ ⇒ 真正搬走的是 `TODO-204` / `TODO-205`（正文首行 `✅ 已落地`，**真闭了**）⇒ ⇒ ⇒ 二者正文已进归档 |
## TODO-158: 报表审计哈希的**根因未闭环**（bug-2165 的残余） 🔴

**现状**（2026-11-16 · P10-B 的 T4 撞出来的）· **2026-11-17 关闭 · `cebf48d`**：

⚠️ **真根因不是「对象脱钩」** —— 那是当时的**误判** ⇒ ⇒ 真因是
`row.data_version = digest` 那行**写在 `dup` 分支的 `return` 之后** ⇒
⇒ **永不可达** ⇒ ⇒ 存活的那行**从没带过** `data_version`。
⇒ ⇒ **A1 裁决**：端点改读 `content_hash`（NOT NULL · 每行都有值 ⇒ 不需 backfill）·
⇒ ⇒ `data_version` 保留它自己的语义（「登记时冻结的数据版本」）⇒ ⇒ 任务侧
**不再**写它 ⇒ ⇒ E2E-009 的 `pytest.xfail()` **已去掉**（改成真断言）⇒ ⇒ 车道 **0 xfailed**。

`GET /api/v1/report/{report_file_id}/hash` 在**生成的**报表上**恒返回空哈希**
⇒ 已在任务侧补 `row.data_version = digest`（赋值确实执行）⇒
**但库里仍是 NULL** ⇒ 说明**那个对象与被 flush 的行不是同一个**
⇒ ⇒ **E2E-009 里那条断言现在标 `pytest.xfail`**（不假装绿）
⇒ ⇒ 一旦有人定位到「对象脱钩」的真因并修好 ⇒ 那行会**自然变成真断言**。

**为什么重要**：「审计要完整哈希」这条需求今天**实际是空的**
⇒ 报表的审计链**追不回内容**。

**何时做**：**P10-C**（或任何一批碰 `app/workers/report_tasks.py::_mark_pending`
/ `_finalize` 时）⇒ 先查「`_mark_pending` 返回的对象」与「被 flush 的行」
是不是同一个（⇒ 怀疑 `session.refresh` / 局部 `row` 拷贝）。

**归属**：P10-C

## TODO-161: 管道链计算**在运行时写配置表**（占位管级 `CS-STD`） 🟡

**现状**（2026-11-16 · P10-B 的 E2E-003 撞出来的）· **2026-11-17 关闭 · `062110a`**：

⚠️ **两条路都走了** ⇒ ① 新迁移 `p10_002` 用 **`ON CONFLICT (class_id) DO NOTHING`**
种 `CS-STD`（⇒ 并发安全）⇒ ② lifespan 启动时**幂等 ensure** 兜底（老库没跑迁移 /
行被删）⇒ ⇒ **请求路径不再写配置主表** ⇒ ⇒ 「计算端点改配置表」这个味道**没了**
⇒ ⇒ 并发首算撞主键那条（评审 #1）随之**作废**。

`app/services/pipe/pipe_chain_persist.py` 写 `piping_results` 时用
`material_class="CS-STD"` ⇒ 而该列是**指向 `pipe_classes.class_id` 的外键**
⇒ ⇒ 迁移里**不种**这条配置 ⇒ ⇒ 插记录撞 FK ⇒ 端点 500
⇒ ⇒ P10-B 的修法是**运行时兜底建那条占位管级**（幂等：先查再建）。

⚠️ **但「计算端点改配置表」本身是味道** —— 配置表的行应由**配置流程**（或
迁移种子）产生，而不是被一个计算请求顺手写出来 ⇒ ⇒ 两台机器并发首跑
可能撞唯一约束 ⇒ ⇒ （现在是先查后插，**并发下仍可能撞**）。

**何时做**：**P10-C** ⇒ 要么把占位行改成**迁移种子**（⇒ 过 ORM 漂移核对），
要么给兜底加**幂等的 upsert**（`ON CONFLICT DO NOTHING`）⇒ 并发安全。
⇒ ⚠️ 迁移种子的话注意：`pipe_classes` 是**配置表**（CLAUDE.md 的漂移盲区）。

**归属**：P10-C

## TODO-197b: 「待我审核」队列需要**「拒绝」动作** ⇒ ⇒ 状态要加 `REJECTED` 🟡

**来源**（2026-11-23 · 人裁 TODO-197 的**约束 3**）

⇒ ⇒ TODO-197 选定的方案 ①（待我审核队列）**本批只做「发布 / 忽略」**
⇒ ⇒ 审核者看到**不合格**的草稿 ⇒ ⇒ 只能发布或忽略 ⇒ ⇒ **没有「打回」的路**
⇒ ⇒ 产品上需要「拒绝」。

**为什么本批不做**（人裁决）：
⇒ ⇒ 「拒绝」要么把状态**改回 DRAFT**（⇒ ⇒ 那不是拒绝，是「退回修改」⇒ ⇒
还要能通知创建人），要么**加一个新状态 `REJECTED`** ⇒ ⇒ ⚠️ 新状态会牵动
**可见性 / 执行 / 列表过滤 / 前端 badge / 状态机** ⇒ ⇒ **那是新功能**
⇒ ⇒ 不是「收口批」该做的。

**待人裁**（下一批 / 产品语义批）：
① 状态模型：**退回 DRAFT**（复用现有态 + 一个「被退回」标记）还是**新增 `REJECTED`**？
② 谁能看到 `REJECTED` 的定义？（创建人 / 项目内 / 审核者 / 不可见）
③ `REJECTED` 能不能**再编辑**（⇒ ⇒ 创建人要能改完再交审）？
④ 要不要**通知创建人**（⇒ ⇒ 牵动「通知系统」那一条）？

**归属**：**P10-J · 功能批**（`docs/superpowers/plans/2026-11-23-p10-j-feature-backlog.md`）
⇒ ⇒ 与 TODO-196（CAS · 工艺室确认）· TODO-177（公司级模板可执行）同类
⇒ ⇒ **等人裁决后**才排得上期。

### ✅ 2026-11-24 · **已裁 + 已落地**（P10-J · T2）

⇒ ⇒ ⇒ 人裁四问全定（退回 DRAFT + 被退回标记 · 沿用现状可见性 · 能改 · 要通知）
⇒ ⇒ ⇒ 计划：`docs/superpowers/plans/2026-11-24-p10-j-t2-reject-action.md`
⇒ ⇒ ⇒ 落地：`alembic/versions/p10_005_report_definition_rejection.py`（三列）
· `DefinitionService.reject()`（+ `update()` 清标记 + `pending_review()` 排除被打回的）
· `POST /report-builder/definitions/{def_id}/reject` · 前端队列页「打回」+ 列表页「被退回」badge
· **SPEC §7.18.1**（V2.19 修订登记）
⇒ ⇒ ⇒ ⚠️ **「被退回」不是新状态** ⇒ ⇒ ⇒ 9 态机**一个字不改**
⇒ ⇒ ⇒ ⇒ 「待审 vs 待改」是两个态 ⇒ ⇒ ⇒ 队列只装前者 ⇒ ⇒ ⇒ 打完回它离开队列
⇒ ⇒ ⇒ ⇒ 创建人改稿 ⇒ ⇒ 标记被清 ⇒ ⇒ ⇒ 它自动回来。


---

## TODO-131: 部署前置 —— 各环境必须先 seed 授权行，否则**全站物流 404** 🔴

**现状**（2026-11-09 · P9B-4 紧急批次 T0 的结论）：补上物流面项目守卫后，
**任何没有 `UserProject` 授权行的用户访问任何物流端点都 404**。

⇒ 仓里**没有一条能持续产生授权行的路径**（除了 SYSTEM_ADMIN only、
前端无页面的 `POST /user-projects/grant`）⇒ 本批交付了两条：
① `POST /projects` ⇒ **自动授权创建者**；② `scripts/seed_user_project_access.py`
（幂等，**用户不在 `users` 表时建行**）。

⚠️ **mock 登录不落 `users` 表**（ADR-0046 §③b）⇒ dev 环境的 alice / bob /
carol / dan **必须靠 seed 脚本**拿到授权 ⇒ **上线前每个环境跑一次**：

```bash
cd pcs-backend
uv run python scripts/seed_user_project_access.py --username alice --project <该环境的项目 UUID>
```

⚠️ **生产库的用户必须先在 `users` 表里存在**（FK 约束）⇒ 走真实登录路径即可。

## TODO-048: RECORD_TYPE_REGISTRY 名不副实 —— 它不是 finalize 的支持清单

`pcs-backend/app/services/calc_lineage.py:68` 的 `RECORD_TYPE_REGISTRY: dict[str, type]`
看起来像「`finalize_calc_record` 支持哪些 record 类型」的清单。**它不是。** 2026-10-19 实测：

| 查什么 | 结果 |
|---|---|
| `finalize_calc_record` 体内引用注册表几次？ | **0 次** —— 它靠鸭子类型（`record.record_hash = ...`），从不查注册表 |
| `app/` 里除定义与 `__all__` 外的消费者？ | **0 个** —— 只有测试断言成员与数量 |

**为什么有害**：`CostEstResult` 在注册表里 ⇒ 读者以为它被 finalize 支持 ⇒
实际调用会抛 `AttributeError`（该表无 `record_hash` 列）。
目前靠 `app/services/cost_est/cost_est_persist_service.py:15` 的一句注释挡着 ——
**防线是注释不是代码**，而「注释防不住已进过记录的 bug」这条已进 cerebrum。

**裁定方向**（待 P9A 或独立修复）：
① `finalize_calc_record` 开头加显式校验：目标对象无 `record_hash` 列时抛带类型名的
   明确异常，取代裸 `AttributeError`；② 在注册表 docstring 里写明它是「名称 → 类」映射，
   **不表示 finalize 支持**。

⚠️ **不要加「registry ⇒ 有 record_hash 列」的一致性测试** —— 那是**不存在的不变式**，
加了会立刻红在 `CostEstResult` 上。

- **发现**：2026-10-19，P9-Prep 裁决会澄清注册表语义时
- **归属**：P9A（`cost_est_results` 补列时一并处理）或独立修复
- **严重度**：MEDIUM（当前无 bug，但给出假安全感；首次误用会抛 AttributeError 而非静默）
- **关联**：ADR-0048 §⑥ 语义澄清块

## TODO-049: two_phase_persist.py 的两处注释与代码不符

`pcs-backend/app/services/pipe/two_phase_persist.py:6-8` 写着：

- 「TwoPhaseResult 模型无 record_hash 列」
- 「finalize_calc_record 调用 RECORD_TYPE_REGISTRY，TwoPhaseResult 未注册」

**两句都不成立**（2026-10-19 实测）：该表**有** `record_hash` 列
（P4-TASK0 补的，模型注释自陈「接入 calc_lineage 收口」），且 `TwoPhaseResult`
**在注册表的 21 条里**。第二句还叠了一个错误前提：`finalize_calc_record`
**从不查注册表**（见 TODO-048）。

- **发现**：2026-10-19，P9-Prep 裁决会核实「two_phase 是否需要补 updated_at」时
- **归属**：独立修复（与三条裁决无耦合，**不阻塞 P9A 开工**）
- **严重度**：LOW（注释误导，但该表已登记且有列，无实际缺陷）
- **关联**：TODO-048

---

## TODO-056: `NumberingTemplate.segments_json` 的 ORM 标注是错的（`Mapped[dict]`）

真实内容是**列表**（P2 计划设计 §3.5 的示例 `["project_no","-","doc_type","-","seq"]`），
但模型标注成 `Mapped[dict]`。P9A B1 的 `_allocate_doc_no` 因此在自己的代码里用
`Any` 绕过（改那个标注会牵动别的消费者，且不在 P9A 范围）。

按 CLAUDE.md「发现无关缺陷要说、不要顺手改」登记在此。
下一个碰这个字段的人请顺手改掉标注并补一条断言（内容是 list）。

- **发现**：2026-10-20，P9A B1
- **归属**：独立修复（一个标注 + 一条断言）
- **严重度**：LOW（无运行期缺陷；只误导 mypy 与下一个消费者）

---

---

## TODO-093: `sign_step` 并发无行锁 —— 两个签署者同时签，**后写的把先写的签名覆盖掉** 🔴

**What:** `DeliverableService.sign_step`（`deliverable_service.py:694` 起）对
`DeliverableVersion` 的读-改-写（`signature_summary_json` 整列覆盖）**没有行锁**：
两个同角色用户（或一次重试）几乎同时签同一步 ⇒ READ COMMITTED 下都通过
`_assert_step_order` ⇒ 各自基于读到的旧快照重建整列 ⇒ **后提交者把先签者的
签名条目从版本快照里抹掉**——而 `audit_logs` / `workflow_progress` 两条都留着 ⇒
**签署证据（快照）与审计轨迹永久不一致**。同文件编号路径已经用
`SELECT ... FOR UPDATE`（:706），`sign_step` 没跟上。

**Why:** 签名快照是**法定签署证据**；静默丢一条比报错严重得多。P9B-2 整批评审
（2026-10-29，`docs/ce-code-review/20261028-074842-e15c26e8/`）由 adversarial 提出、
验证者经**出处核查**判为 **pre-existing**（base `346c696` 的 :694 即如此，本批只加了
`reason` 字段）⇒ 不阻塞 P9B-2，但**必须跟踪**。

**Pros:** 按编号路径同款：`select(DeliverableVersion).where(...).with_for_update()`
先锁行再校验 ⇒ 第二个签署者阻塞到第一个提交后吃 409。补一个双会话并发签测试。

**Cons:** 无意义冲突窗口变窄（可忽略）；测试要起两个并发事务。

**Context:** 评审报告 finding #2（REJECTED-as-pre-existing，证据链见该 run 的
`validator-verdicts.json`）。**归属：** 下一批签署流程修复；**触发条件：** 任何时候
（真实缺陷，双人签署即可能触发）。

## TODO-094: 二次认证接受**任意** AD 凭据，不校验「就是操作者本人」 🔴

**What:** `verify_secondary_auth`（`services/secondary_auth.py:61`）用客户端提交的
`secondary_username`/`secondary_password` 直接 LDAP bind，**从不与操作者身份比对**
（`actor.username` 在调用点就有，`deliverables.py:382` 原样转发未校验）⇒
代录客户批准（ADR-0007 路径 B「重输本人 AD 密码」）可以用**任何人的**有效凭据通过
⇒ 审计行（`SIGN_2FA_FALLBACK`，`resource_id=username`）指向**被借用的账号**，
污染的恰是代录规则要建立的证据链。门现在证明的是「调用者知道某个密码」，
不是「调用者就是他声称的人」。

**Why:** 认证强度塌缩 + 审计指向错误 ⇒ 两层都失守。P9B-2 整批评审 finding #3，
验证者经**出处核查**判 **pre-existing**（`77d2e78` / P9A 引入 `secondary_auth.py`
全 76 行，本批 diff 未触及）⇒ 不阻塞 P9B-2，但**必须跟踪**。

**Pros:** bind 前加一道：`secondary_username != actor.username` ⇒ 401
`SECONDARY_AUTH_FAILED`（报错文案保持笼统，不泄漏是哪一步失败）。

**Cons:** 几乎无（共享/服务账号被用于代录的场景本就该被拒）。

**Context:** 评审报告 finding #3（REJECTED-as-pre-existing）。与 TODO-076 的
fail-open、mock 登录生产守卫共同构成代录面，见报告 Residual risks。
**归属：** P9B-3 或安全加固批；**触发条件：** 任何时候（真实缺陷）。

## TODO-095: `GET /deliverables?sign_status=` 接受任意字符串 🟢

**What:** 列表端点对 `sign_status` 查询参数不做词表校验（deliverables.py:126 →
service 裸 `==` 比对 PG 原生枚举列）⇒ 传非法值时的行为介于「静默空表」与
「DB 查询错误」之间（未实测）。**Pre-existing**（P9B-2 评审 api-contract 登记）。

**Fix 方向:** Pydantic `Literal`/枚举参数化 ⇒ 非法值 422 + 一条负向测试。

## TODO-130: `user_project_service.py` 的既有 ruff 债（F821 / UP035 / UP037） 🟢

**现状**（2026-11-09 顺带发现 · **非本批引入**）：
`uv run ruff check app/services/user_project_service.py` 报 3 条 ——
`F821 Undefined name 'datetime'`（`_now()` 的返回标注 `"datetime.datetime"` 而
`datetime` 未导入）、`UP035`（`Sequence` 应从 `collections.abc` 导入）、
`UP037`（多余的引号）。

⚠️ 本批**只**在同文件追加了新函数 ⇒ 按「不顺手改无关代码」的纪律**没动**它们。

**归属**：独立技术债（顺手可修，但别混进功能批）。

## TODO-097: MSW edits mock 忽略 `limit/offset` 🟢

**What:** `GET /records/:module/:record_id/edits` 的 mock（signFlow.ts）不认分页参数，
而同批已把 audit-logs mock 修成认分页 ⇒ 未来的分页 UI 在 dev 里静默看到未分页种子。
当前调用方不传分页 ⇒ 无可观察漂移。**Pre-existing**（P9B-2 评审 api-contract 登记）。

**Fix 方向:** 照 audit-logs mock 的 `slice(offset, offset+limit)` 同款补上。

## TODO-047: advisory_lock.acquire_record_lock 跨进程不串行（Python hash 加盐）

`pcs-backend/app/services/advisory_lock.py:27-28` 用 `abs(hash(record_table))` /
`abs(hash(record_id))` 作 `pg_advisory_xact_lock` 的 classid/objid。
Python `str.__hash__` 默认按进程随机加盐（`PYTHONHASHSEED`），多 worker 部署下
同一 `(table, id)` 在不同进程算出不同 key ⇒ 锁静默失效、并发状态转移不被串行化。

同文件 `acquire_equip_list_lock`（`:67`）用 PG `hashtext(:key)`，是正确的。
裁定方向：统一到 `hashtext()`。

- **发现**：2026-10-19，P9-Prep 编写 ADR-0048 时
- **归属**：P9A-LCK 或独立修复；**不在 P9-Prep 修**（改动面在 P7 已验收代码）
- **严重度**：HIGH（并发正确性，且失败无声 —— 单进程测试全绿）

## TODO-162: 公式编辑器的参数表用了 antd `rowKey` 回调的 **index** 参数 🟡

**现状**（2026-11-17 · P10-B 评审 #7 的路由扫描撞出来的）：

`src/pages/config/FormulaEditorPage.tsx:241` 写
`rowKey={(_r, idx) => String(idx)}` ⇒ antd **5.29 起弃用**回调的 `index`
参数 ⇒ 控制台出**错误级**告警：

```
[antd: Table] `index` parameter of `rowKey` function is deprecated.
There is no guarantee that it will work as expected.
```

⚠️ **当前不炸**（antd 5 仍会传 index）⇒ 但 antd 6 可能**移除** ⇒ ⇒
参数表的行 key 会变成 `undefined` ⇒ 行渲染错乱。

⚠️ **为什么不能简单改成 `rowKey={(r) => r.name}`** —— 参数行的 `name`
**允许为空**（新建的行）且**允许重复** ⇒ antd 会报「Duplicate row key」
⇒ 换成另一种告警。⇒ ⇒ 仓里已有同款解法
（`src/pages/sim/tabs/StreamStatePointsTab.tsx`：**取数时**把 key 算好 ⇒
`rowKey="key"` 用字符串形式）⇒ 参数表要改成同款（**给每行一个内部 key**
⇒ ⚠️ 不能加进 `FormulaParam` 公开形状 ⇒ 会漏进保存的载荷）。

**何时做**：**P10-C**（前端改造）⇒ 改造后**删掉**路由扫描里那条白名单
（`e2e/real_backend_route_sweep.spec.ts::ALLOWED_CONSOLE_ERRORS`）。

**归属**：P10-C

**2026-11-17 · P10-F 的 F2-T4 关闭** ⇒ ⇒ **根因已消除**（不是「页面改好了」）：

- **组件**：`FormulaEditorPage` 的参数表 `rowKey` 改成**只收一个参数**的回调
  （`rowKey={(r) => r.__rowKey}`）⇒ ⇒ 行**自带稳定 key**（内部类型
  `EditableParam`）⇒ ⇒ **出参时剥掉**（`toPublicEditor`）⇒ ⇒
  `FormulaEditor`（公开形状 / 保存的载荷）**不受影响** ⇒ ⇒ **无契约变化**。
- **棘轮**：`tests/pages/rowKey_contract.test.ts` 扩展到**函数形式**
  ⇒ ⇒ 判据 = **回调的参数个数**（antd 的告警判据是 `rowKey.length > 1`
  ⇒ ⇒ **参数叫 `i` / `pos` 也一样告警** ⇒ ⇒ 断名字不够）⇒ ⇒
  ⇒ **一处复发即红**（而不是一页一断言）。
- **白名单**：`ALLOWED_CONSOLE_ERRORS` **删掉那条** ⇒ ⇒ 现在这张表
  **是空的** ⇒ ⇒ 真后端通道的路由扫描**照旧全绿** ⇒ ⇒
  ⇒ 这就是「组件修好后删白名单条目」这条纪律的**验证本身**。

## TODO-170: `report_definitions.project_id` 是**死字段**（数据模型说项目级 · 授权说创建人级）🟠

**现状**（2026-11-18 · P10-F 的 F3-T2a 审计发现）：

`ReportDefinition` **有** `project_id` 列（可空 ⇒ 注释明写「`project_id IS NULL`
= 公司级模板作用域」）⇒ ⇒ **看起来**是项目级资源 ⇒ ⇒ **但可见性规则
完全不看它**：

```python

### TODO-044: Per-Batch QA Gate —— ⚠️ 闸门写在了错误的层级

- **现状**: `gstack-qa` 在 `~/.claude/settings.json` 已 `"on"` ✓；`.gstack/qa-reports/` 6 份报告 ✓。
- **⚠️ 问题**: 流程写在**全局** `~/.claude/CLAUDE.md`，项目根 `CLAUDE.md` grep 0 命中。
  换机器/换人/重新 clone 即失效，实际靠人肉记忆维持，且无自动化钩子。
- **修法**: 把闸门流程写进**项目根** `CLAUDE.md`（可入库、可 review），全局只留指针。
- **Owner**: 待认领

### TODO-015: lineage_ctx 事务回滚清理语义文档化

- **What**: docstring + SPEC 说明 ctxmgr 内 entry 在 `session.rollback()` 时自动清理，P4 开发者无需手写清理。
- **证据**: `app/services/lineage.py` / `lineage_extension.py` grep `rollback|回滚|事务` 0 命中。
- **Owner**: 待认领

### TODO-023: 计算函数签名约定写入 CLAUDE.md

- **证据**: `docs/p4-template.md` 不存在；项目根 `CLAUDE.md` 无该章节。装饰器从 `kwargs["db"]` 取值，签名是硬契约。
- **Owner**: 待认领

---

## TODO-120: e2e 进批末闸门的**触发条件** 🟢

**现状**（2026-11-03 · P9B-3b D6 裁决 A）：7 个 e2e spec（现有 6 + P9B-3b 新增 1）
**不进批末闸门**，理由是它们依赖 playwright 浏览器（本地未装时无法运行）。
这与 PG 车道**处境类似** —— 但 PG 车道有 `scripts/pytest_pg.sh` 的 **fail-closed**
（PG 没起 ⇒ 明确退出非零）。

⚠️ **核实结论**（2026-11-03）：现有 6 个 spec 最后一次改动在 2026-10-04 ~ 10-28
⇒ **近一个月内活跃**，且有 `fix(e2e): 17/17 全通过` 的提交 ⇒ **有人真的在跑**
⇒ 「写完就忘」的腐化**尚未发生** ⇒ 本批不急着动闸门。

**触发条件**（出现任一情况时，e2e 应进闸门）：
1. 连续 3 批里，**批末 QA 阶段**发现 e2e 相关 bug（说明「靠人记得跑」失效）；
2. 本仓**有了 CI**（与「不做 CI/CD」裁决冲突时需重新裁决）；
3. 有人**主动发起**「e2e 腐化」专项（发现现有 spec 已经不可信）。

**如果触发，怎么做**：
- 新建 `pcs-frontend/scripts/run_e2e.sh`，**fail-closed**（浏览器没装 ⇒ 明确提示
  + 非零退出）；
- 在 `CLAUDE.md` §发布前检查加一行 `bash pcs-frontend/scripts/run_e2e.sh`
  （**发布前检查**，不是「每批闸门」—— 这两个概念在 P9B-3 T0 已经区分过）。

**为什么现在不做**：e2e 的「接线验证」是**低频**的（列表页不常改），而 PG 车道的
「迁移 / 并发验证」是**每次改迁移都需要**的 ⇒ e2e 的紧迫性低一档。

**归属**：触发时再做（本批不做 —— 它需要基础设施：fail-closed 脚本 + 发布前
检查清单更新，与 T0 的 PG 车道同量级）。

## TODO-207: `postgresql_nulls_not_distinct` 的约束在 SQLite **不生效** ⇒ ⇒ 默认车道照绿、真库 500 🟠

**来源**：2026-11-24 · plan-eng-review · P10-J-T1 评审

**现状**（实测）：

| 事实 | 位置 |
|---|---|
| `UniqueConstraint("project_id", "name", postgresql_nulls_not_distinct=True)` ⇒ **Postgres 拒两条同名 NULL 行，SQLite 允许** | `pcs-backend/app/models/report.py:210-217`（ORM 注释明写「不加 NULLS NOT DISTINCT 就能有两个同名公司级定义」）|
| ⇒ ⇒ ⇒ **默认单测车道（内存 SQLite）照绿，真库直接 500** | — |
| 同仓已有同类假绿前科：`config_energy_conversion_factors` 的 4 个列从未迁移（bug-137）| `docs/PCS-UI-SPEC.md` 相关记录 |

**人裁（2026-11-24）**：P10-J-T1 **只加 1 条 PG 用例**钉住这一处 ⇒ ⇒ ⇒
**其余表上的同类约束没人管** ⇒ ⇒ ⇒ 本条另开

**建议改法**：枚举出所有用了 `postgresql_nulls_not_distinct` 的表 ⇒ ⇒ ⇒
给每条加一条 PG 车道断言（或一条统一的「NULLS 语义差异」守卫）

**归属**：通用债务 · 与 P10-J-T1 无耦合

---
## TODO-152: E2E 车道进 CI（PR 跑关键 / nightly 跑全量） 🟡

**现状**（2026-11-13 · P10-B 计划的 /plan-eng-review · 偏离登记 D25）：

SPEC §3.2.2 的验收写了两条：「E2E 在 CI 中可自动执行」+「PR 跑关键 E2E，
nightly 跑全量 E2E」⇒ 而本仓的既有裁决是「**不新建 CI 流水线**」
⇒ **两边冲突** ⇒ P10-B 只给**本地**车道入口（`pcs-backend/scripts/pytest_e2e.sh`）
⇒ 该验收项**本批不满足**（**不假装满足**）。

**为什么重要**：E2E 只在本机跑 ⇒ **没人跑 ⇒ 很快腐烂**
⇒ 而腐烂的 E2E 比没有 E2E 更坏（它会给人「已覆盖」的错觉）。

**不新建流水线 ≠ 不能扩面**：现有 `.github/workflows/check-api-drift.yml`
已在**全新 PG** 上跑 alembic + API drift ⇒ 加一个 E2E job 是**扩现有 workflow**
⇒ 裁决「不新建流水线」是否允许这么做（这是**唯一**要先定的点）。

**何时做**：**P10-F**（生产就绪评审）⇒ 届时一并裁决：
① 「不新建流水线」是否允许在现有 workflow 里加 job；
② 「关键 E2E」是哪几条（建议：权限矩阵 + 状态机路径 + AI 审计两段 = Review Focus 五条）；
③ nightly 跑全量 18 场景的耗时是否可接受。

---

## TODO-153: AUTH-E2E-11/12（`TEST_VIEWER` 看测试报告页） 🟡

**现状**（2026-11-13 · P10-B 计划的 /plan-eng-review · 偏离登记 D24）：

SPEC §3.2.2 的权限矩阵共 12 条 ⇒ P10-B 做完了 **10 条**（AUTH-E2E-01~10）
⇒ 剩 **2 条**：AUTH-E2E-11（`TEST_VIEWER` 看测试报告页 ⇒ 200）
与 AUTH-E2E-12（`DESIGNER` 看测试报告页 ⇒ 403）。

**为什么本批不做**（两条，都不是「懒得做」）：
① `TEST_VIEWER` **这个角色不存在** —— 项目内角色现有 6 值
（`DESIGNER` / `CHECKER` / `APPROVER` / `REVIEWER` / `VIEWER` / `PROJECT_LEAD`）
⇒ 它是**新增第 7 个**，而 SPEC 说它要「**在 P9 权限矩阵登记**」⇒ 改的是 P9 的登记表；
② **测试报告页**本身属 **P10-C**（部署与可观测性）⇒ 本批做它 = 提前施工
⇒ 而页面形态在 P10-C 才定 ⇒ **大概率返工**。

**何时做**：**P10-C**（建测试报告页时一并做）⇒ 那时：登记角色 → 建页 →
补两条 E2E 用例 ⇒ 权限矩阵这条验收才**整条**闭合。

---

## TODO-198: 「待办 500ms 预算」测的是 **pytest harness 开销**，不是查询 ⇒ ⇒ 车道假红 🟠

**现状**（2026-11-19 · P10-G 批末撞出来的）：

`tests/api/v1/test_todos.py::test_todo_sql_and_parse_both_within_budget`
⇒ ⇒ 断言 `GET /api/v1/todos` 端到端 **≤ 500ms**。

⚠️⚠️ **它在完整车道的默认 capture 下会红**（P10-G 实测 3/3），
而**同一份代码**在 `--capture=no` 下是绿的 ⇒ ⇒ ⇒ **红的不是代码，是 harness**。

| 跑法 | 实测 |
|---|---|
| 该测试**单独**跑（默认 capture） | **235ms** ✔ |
| `tests/alembic/ + tests/api/v1/`（默认 capture） | **233ms** ✔ |
| **完整车道**（默认 capture） | **2039 ~ 2162ms** ✘（超预算 4 倍） |
| **完整车道**（`--capture=no`） | **227ms** ✔ |
| **查询本身**（`compute_todos` 直调，兄弟测试量的是它） | **12.7ms** ✔ |

⇒ ⇒ ⇒ 结论：**500ms 预算里没有一分钱是查询花的** ⇒ ⇒ 预算测的是
**pytest 的 fd 级 capture + ASGI 往返** ⇒ ⇒ 完整车道里那份开销被放大到 ~2s
⇒ ⇒ ⇒ **这是一个「测机器噪声」的断言**，不是「测性能」的断言。

⚠️ **HEAD（未含本批改动）下默认 capture 是绿的**（实测 2/2）⇒ ⇒ 它本来就
**贴着预算边**（233ms vs 500ms）⇒ ⇒ 本批只是把它推过了线
⇒ ⇒ ⇒ **不是功能回归**（查询 12.7ms 不变）。

**建议改法**（**下一批**·不在本批改 —— 改断言让它绿是本仓明令禁止的）：

① **预算断言改测「查询 + 解析」**（像兄弟测试 `test_todo_at_expected_data_volume`
   那样直调 `todo_service.compute_todos`）⇒ ⇒ 测的是**它该测的东西**；
② **HTTP 往返的预算单独给一条**（且给足余量）⇒ ⇒ 明确「这是 harness 预算，
   不是服务预算」；
③ ⇒ ⇒ 或者干脆**删掉 HTTP 往返那条**（兄弟测试已经覆盖了真正的性能面）。

⇒ ⇒ ⇒ **本批的处置**：默认 capture 的车道有 **1 条**红（就是它）⇒ ⇒
用 `--capture=no` 的车道作批末证据（**5935 passed · EXIT=0** ⇒ ⇒ 其余
全部绿）⇒ ⇒ **如实登记本条**，不掩盖。

**归属**：**下一批 · 测试质量**（与 TODO-193 同批做）

---

## TODO-208: P10-J-T1 的 **admin 候选腿**（`GET /workspaces`）**未在浏览器通道验过** 🟡

**来源**：2026-11-25 · P10-J-T1 的浏览器回归（QA 报告
`.gstack/qa-reports/qa-report-pcs-frontend-2026-11-25-p10j-t1.md` §5·2）

**现状**：`projectsApi.executableProjects(isAdmin)` 有**两条腿**：

| 角色 | 候选来源 | 浏览器验过？ |
|---|---|---|
| 普通用户 | `GET /user-projects/me`（**自己的授权行**）| ✅ **验过**（mock 账号 alice = DESIGNER ⇒ 候选两条：`30 万吨乙烯项目` · `炼油改扩建项目`）|
| `SYSTEM_ADMIN` | `GET /workspaces`（工作区挂的项目）| ❌ **没验**（dev mock 账号不是 admin）|

⇒ ⇒ ⇒ **只被单测覆盖**（`executableProjects` 传 `false` 那条断言）⇒ ⇒ ⇒
admin 腿**真跑起来**会不会空、会不会 401，**没有端到端证据**。

ℹ️ **2026-11-25 · P10-K 的浏览器回归补了一部分**：向导第 1 步的工作区下拉
**实测非空** ⇒ ⇒ ⇒ ⇒ 那条腿（`GET /workspaces`）**验过了** ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **仍缺**的是「**普通用户**那条腿」（`GET /user-projects/me`）的浏览器实测
⇒ ⇒ ⇒ ⇒ （mock 账号 alice 是 DESIGNER ⇒ ⇒ ⇒ 看不到 admin 入口 ⇒ ⇒ ⇒ 没机会）。

**建议改法**：以 SYSTEM_ADMIN 身份在 dev 通道跑一次「执行报表」页 ⇒ ⇒ ⇒
确认候选**非空**且名字能取到（名字走 N× `GET /projects/{id}`）⇒ ⇒ ⇒
顺带看 `GET /workspaces` 那条腿在 mock 通道的返回形状够不够。

**归属**：低优先级 · 可与下一批（P10-K）的手测合并

---

## TODO-211: 「测试报告页」的**页面形态待裁** ⇒ ⇒ **本批不实现** 🟠

**来源**：2026-11-30 · P10-C 评审 #30（ce-code-review）

**现状**：P10-C 计划里的单元 **T1e「测试报告页」** **未实现** ⇒ ⇒ ⇒
计划自己的「未解决」段写明「测试报告页形态待裁（**本批唯一**的产品口径缺口）」。

⚠️ **为什么不自己拍**：页面形态 = **新功能**（路由 + 组件 + 数据来源）
⇒ ⇒ ⇒ 评审给的建议里明确写着「**形态待裁**（页面形态 + 数据来源）」
⇒ ⇒ ⇒ ⇒ 而这属于**产品裁决**（人定）⇒ ⇒ ⇒ ⇒ 我按评审的**报告模式**
⇒ ⇒ ⇒ ⇒ 把它**登记为 TODO**（而不是替产品做决定）。

**要做的**：裁「① 页面形态（独立页 / 挂在报表执行页下 / 工作区抽屉）
② 数据来源（实时执行结果 / 历史执行记录 / 两者合并）③ 谁能看到」。

**归属**：下一批的产品口径裁决（与 TODO-206「模板发布流程」同类）

---

## TODO-151: FastAPI 的 422 信封对深层嵌套 JSON 自己就 RecursionError（既有通用缺陷） 🟡

**现状**（2026-11-13 · P10-A 评审修复批 · bug-2161）：

FastAPI 在**请求体不合法**时，把**整个非法输入**回显进 422 信封
⇒ `jsonable_encoder` 对 ~1000 层嵌套的 JSON **自己**就 `RecursionError`
⇒ 异常**逃出 app** ⇒ 客户端拿到 **500**（而不是 422）。

⚠️ **与 AI 审计路径无关** —— **任何端点**收到深层 JSON 都一样
⇒ 本批的 #17（深层 body 也要留审计行）用例**只钉审计契约**
（审计行必须落），把响应码放宽到 `422 / 500`。

**为什么现在登记而不是现在修**：修它 = 改全局异常处理（截断回显深度 /
给 422 编码加递归上限）⇒ 影响**所有端点的错误信封** ⇒ 属**跨批**改动
⇒ 本批不动。

**何时做**：下一批（任一）碰到「错误信封」主题时 ⇒ 给 422 编码加递归上限
（或截断回显的嵌套深度）⇒ 并加一条**跨端点**的回归用例
（任意端点 + 深层 body ⇒ 不是 500）。

---

## TODO-222: **批末闸门没跑 E2E 车道** ⇒ ⇒ ⇒ E2E 车道红了**三批**才被发现（2026-11-23 起）⇒ ⇒ ⇒ 闸门清单要补 🟠

**来源**：2026-12-01 · P10-F · F4 批末闸门（E2E 车道跑出来是红的）

**现状**：`tests/e2e_flows/test_e2e_report.py::test_e2e_015_...` 从 **2026-11-23**
（P10-I 的 publish 补洞 · commit `209b2d61` 加了 `CREATOR_ONLY` 不可他人发布的判定）
起就是**红**的 ⇒ ⇒ ⇒ 而本仓的批末闸门（P10 计划的 §〇）写着「③ 车道」
⇒ ⇒ ⇒ 但最近三轮（第 53~58 轮）的闸门记录里**只有默认车道**（`uv run pytest`）
⇒ ⇒ ⇒ ⇒ ⇒ **PG 车道 / E2E 车道都没跑** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 三批里没有任何一处
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「E2E 车道是红的」这件事**被看见了**。

⚠️ **为什么这事重要**：E2E 车道是**唯一**跑「真 PG + 隔离 schema + 全流程」的通道
⇒ ⇒ ⇒ 它红 ⇒ ⇒ ⇒ 「全流程通过」这句话就是**假的** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 而**默认车道全绿**（6276 passed）⇒ ⇒ ⇒ ⇒ 两件事**看起来毫不相干**。

**修法**（本批已做一半）：

1. ✅ **用例修好**（2026-12-01）：E2E-015 建定义时显式给 `shared_with: "ALL_USERS"`
   ⇒ ⇒ ⇒ （产品规则没动 —— `CREATOR_ONLY` 的草稿**本来就不该**由他人发布）
   ⇒ ⇒ ⇒ E2E 车道回到 **40 passed**。
2. ⏭ **闸门清单要补**：`TODOS.md` / P10 计划的「批末闸门」必须**逐条列名字**
   ⇒ ⇒ ⇒ （默认车道 · PG 车道 · E2E 车道 · 前端 typecheck/lint/vitest）
   ⇒ ⇒ ⇒ ⇒ 只写「车道」两个字 ⇒ ⇒ ⇒ ⇒ 谁都能只跑默认车道然后写「车道绿」。

**归属**：下一批的**批末闸门清单**（跟 TODO-206 同批做最划算）

---

## TODO-209: 裸载荷棘轮**已顶满基线** ⇒ ⇒ **下一批新增端点必须跑覆盖率脚本** 🟠

**来源**：2026-11-25 · P10-J-T1 的发布前检查（bug-2212 登记的同一条）

**现状**：`scripts/check_openapi_payload_coverage.py` 的棘轮是「**裸字段数 ≤ 基线**」
⇒ ⇒ ⇒ 基线 = **71**（182 个 schema 里 111 已覆盖）⇒ ⇒ ⇒ **恰好卡在上限**
⇒ ⇒ ⇒ ⇒ 从此**任何新增的裸 object 端点**（没有 `response_model`）⇒ ⇒ ⇒
**立刻爆** ⇒ ⇒ ⇒ 而「找形状参考」时最容易抄到的恰是**同域里最旧的那个端点**
⇒ ⇒ ⇒ ⇒ 陷阱是「**照抄现成先例**」这个动作本身。

⚠️ **P10-J-T1 为什么没跑**：本批**未新增端点**（只给**既有**端点的 request body
加了**可选**字段）⇒ ⇒ ⇒ 裸字段数**不变** ⇒ ⇒ ⇒ 棘轮**不可能涨**。

**要做的**：**P10-K 会新增端点**（模板列表 · 套用模板 · 项目状态 PATCH …）
⇒ ⇒ ⇒ **那一批必须跑** `uv run python scripts/check_openapi_payload_coverage.py`
⇒ ⇒ ⇒ ⇒ 且**新端点一律用命名响应模型**（不要抄同域最旧的那个端点）。

✅ **P10-K 已按要求执行**（2026-11-25）：4 个新端点**全部用命名响应模型**
（`ProjectTemplateSummary` / `ProjectOut`）⇒ ⇒ ⇒ 裸字段仍 **71**（**未涨**）
⇒ ⇒ ⇒ ⇒ 但「**基线顶满**」这件事**本身没变** ⇒ ⇒ ⇒ ⇒ **下一批新增端点
照样必须用命名模型** ⇒ ⇒ ⇒ ⇒ 本条**仍开着**（它是**常设纪律**，不是一次性检查）。

**归属**：P10-K 的**发布前检查项**（不是独立一批）

---

## TODO-115: 多数物流在 `data_lineage` 里**没有行** ⇒ 血缘 Tab 显示 404 报错 🟢

**现状**（2026-11-03 实测 · P9B-3 评审顺带发现）：
`GET /lineage/streams/{id}/graph` 在该物流没有血缘行时返 **404
`no lineage for record`** ⇒ 前端血缘 Tab 显示的是**错误提示**，而不是
「（无血缘记录）」。

⚠️ dev mock 恒返回 root ⇒ **浏览器 QA 查不出来**（本批 QA 就是这么漏掉的）。

**建议**：后端把「无血缘」当**空图**（200 + `{root: null, upstream: [], downstream: []}`）
⇒ 前端已有的「（无血缘记录）」分支才会走到。

**归属**：下一批（血缘 Tab 收口时一并做）。

## TODO-142: 前端 review-log 的 `rowKey` 可能撞（同一事务两行） ⚪

**现状**（2026-11-11 · 上批 ce-code-review 的 residual risk D3）：校核记录列表的
`rowKey` 若用**时间戳**（或转移 id 之外的值）⇒ **同一事务里的两条转移**可能同值
⇒ React `key` 重复 ⇒ 复用错行。

**优先级**：低（不影响数据正确性，只影响极端情况下的渲染）。

⇒ 归属：独立技术债（不进本批）。

## TODO-184: `GET /report/styles` 的 `project_id` 是**死参数** 🟢

**现状**（2026-11-18 · P10-F 的 F3-T2b 审计）：

`app/api/v1/report.py::list_styles`：

| 事实 | 行 |
|---|---|
| 声明了 `project_id` 查询参数 | `:319` |
| **查询里从不用它** | `:326-331`（只按 `report_type` 过滤） |

⇒ ⇒ ⇒ 契约里有个「按项目过滤样式」的参数，**行为上不存在**
⇒ ⇒ ⇒ 与 `report_builder.py` 的「死字段 `project_id`」**同形**（= TODO-170）。

⚠️ **注意**：本条**当前不构成越权面** ⇒ ⇒ 因为读面对**项目级**样式
**有意放宽**（登录即可读，见 §二 P6）⇒ ⇒ ⇒ 过滤与否不影响可见性
⇒ ⇒ ⇒ 但它是「契约说有、行为没有」的**同一类债** ⇒ ⇒ ⇒ 将来若把读面收紧
⇒ ⇒ ⇒ 这个死参数会变成「过滤器形同虚设」。

**建议改法**：要么实现它（按 `project_id` 过滤），要么从契约里去掉
⇒ ⇒ ⇒ 后者要动 OpenAPI ⇒ ⇒ 走契约变更流程。

**何时做**：低优先（⇒ ⇒ 登记即可）

**归属**：P10-F（F3-T2b · **low** · 与 TODO-170 同族）

---

## TODO-154: E2E 流程级数据落在 `pcs_pgtest` 的 public schema 🟢

**What**：`seed_e2e_flows.py` 把**流程级**种子（项目 / 物流 / 交付物 / 签署矩阵 /
报表定义 / `e2e-*` 用户）灌进 `pcs_pgtest` 的 **public schema** ⇒ ⇒ ⇒ 那个库里
从此**住着测试数据** ⇒ ⇒ ⇒ 以后有人查这个库**分不清**业务数据与测试残留。

**交付**：
① **清单那半**（`docs/release-checklist.md` §「二·bis」）—— 残留的特征 + 只读查看 SQL；
② **脚本那半**（`pcs-backend/scripts/clean_e2e_residue.py`，2026-12-02 交付）
   —— 按 `project_id` 逐表删、**外键顺序自动算**、**默认干跑**、**库白名单**。

---

### ✅ 2026-12-02 · **脚本那半已交付**（本条**仍开着** · 剩「首次清理待人批」）

**脚本**：`pcs-backend/scripts/clean_e2e_residue.py`

| 能力 | 怎么做的 |
|---|---|
| **范围窄** | 判据 = `project_no LIKE 'E2E-FLOW%'` + `username LIKE 'e2e-%'`（⚠️ **不能**用 `E2E-%` ⇒ 会框住 **PG 车道自己的** `E2E-0001`）|
| **外键顺序自动算** | 从 **ORM metadata** 推导出子表 ⇒ **广度扩散**出全部 doomed 行 ⇒ **按真依赖拓扑排序**（子表先删）|
| **循环引用能解** | `projects ↔ workspaces` **互指**（DB 里两个 FK 都在）⇒ ⇒ ⇒ 先**改指**（可空就置 NULL · 否则改指到存活行）再删 |
| **默认干跑** | 只打印**逐行身份**（`项目号 / 用户名 / 主键`）⇒ ⇒ ⇒ 要真删必须 `--apply` |
| **库白名单** | `app.core.db_guard` ⇒ 开发库 `pcs` **一律拒绝**（fail-closed）|
| **原子** | 整个删除在**一个事务**里 ⇒ ⇒ ⇒ 中途失败 ⇒ **一条都不删**（实测撞过 3 次外键 ⇒ 每次都回滚干净）|

**守卫**：`pcs-backend/tests/scripts/test_clean_e2e_residue.py`（**6 例**）——
① 判据**不含**宽判据 `E2E-%` ② `alice` / `erin` **不**被匹配 ③ 脚本**必须**调白名单守卫
④ 默认干跑 ⑤ **真跑一遍删法**：流程级删干净 · **`E2E-0001` 那一套一行不动**
⑥ **子表先于父表**（SQLite 上**显式开 `PRAGMA foreign_keys=ON`** ⇒ 否则顺序错了也测不出来）。

**变异验证**：判据放宽成 `E2E-%` ⇒ **2 例红**；删除顺序不按拓扑 ⇒ **外键报错、该例红**。

**真库干跑**（`pcs_pgtest`，2026-12-02 实测）：**16 张表** ·
`deliverables` 1 · `equipment_list` 1 · `equipment_type_codes` 1 · `piping_results` 1 ·
`pipe_classes` 1 · `pms_items` 1 · `project_signature_matrix_bindings` 1 ·
`report_definitions` 1 · `signature_matrices` 1 · `streams` **2**（`E2E-FLOW-S-001/002`）·
`user_projects` 6 · `users` **6**（`e2e-*`）· `projects` 1（`E2E-FLOW-0001`）· `workspaces` 1
⇒ ⇒ ⇒ ⚠️ **PG 车道自己的 `E2E-0001` / `alice` / 另两条物流**都**不在**列表里 ✓

⚠️ **首次真删待人批**（TODO-228）—— 删的是**共享测试库** ⇒ ⇒ ⇒ 需明确授权
⇒ ⇒ ⇒ ⇒ 授权后一条命令：`uv run python scripts/clean_e2e_residue.py --apply`
⇒ ⇒ ⇒ ⇒ （**默认干跑** ⇒ ⇒ ⇒ 建议先看一遍干跑输出）


---

### ⚠️ 2026-12-02 · **顺带查出**：`seed_e2e_flows.py --reset` **在真 PG 上必炸**（⇒ TODO-227）

实测：对 `pcs_pgtest` 跑 `seed_flows(reset=True)` ⇒ ⇒ ⇒ **ForeignKeyViolation**
（`fk_pms_items_project_id_projects`）⇒ ⇒ ⇒ 种子脚本自己那份**手抄**的删除清单
⇒ ⇒ ⇒ **既漏表**（`pms_items` 根本不在清单里）**又顺序错**
⇒ ⇒ ⇒ ⇒ 而 E2E 车道**不走** `--reset`（它在**隔离 schema** 里自己灌种子）
⇒ ⇒ ⇒ ⇒ 所以这条路径**一直没被跑到** ⇒ ⇒ ⇒⇒ 一直没暴露。

⇒ ⇒ ⇒ ⇒ 新脚本 `clean_e2e_residue.py` 的做法（**从 metadata 推导出子表**
⇒ ⇒ ⇒ ⇒ 而不是手抄清单）就是修它的路子 ⇒ ⇒ ⇒ ⇒ 但**改种子脚本**是**另一件事**
⇒ ⇒ ⇒ ⇒ 登记 **TODO-227**（不夹带）。

## TODO-228: `pcs_pgtest` 的**首次清理**待人批 🟢

**现状**（2026-12-02）：清理脚本 `scripts/clean_e2e_residue.py` 已交付并**干跑实测**
（16 张表 · 全部是 E2E 流程级残留 · **PG 车道自己的 `E2E-0001` / `alice` / 物流
一行不在列表里**）⇒ ⇒ ⇒ 但**第一次真删**没做。

⚠️ **为什么没做**：删的是**共享测试库**（PG 车道 / E2E 车道都用它）
⇒ ⇒ ⇒ ⇒ 属于「**对外可见、不好回滚**」的操作 ⇒ ⇒ ⇒ ⇒ **需明确授权**。

⇒ ⇒ ⇒ ⇒ 授权后**一条命令**（默认干跑 ⇒ 建议先看一遍）：

```bash
cd pcs-backend
uv run python scripts/clean_e2e_residue.py            # 干跑（打印逐行身份）
uv run python scripts/clean_e2e_residue.py --apply    # 真删
```

⇒ ⇒ ⇒ ⚠️ 删完之后 **E2E 车道不受影响**（它在隔离 schema 里自己灌种子）
⇒ ⇒ ⇒ ⚠️ **PG 车道也不受影响**（它用 `seed_e2e_data.py` 的自己那套种子）。

### TODO-029: CIA 传播性能预算测试

- **What**: `test_cia_propagation_perf_budget` —— 100 下游 record / depth 8 / ≤500ms。
- **证据**: 全仓 `perf_budget` 只命中 `tests/services/test_export_service.py:53`（导出预算），CIA 那个从无。
  **对照**: 同批的 TODO-030 导出预算已落地并触发了 write_only 改造 —— 同一个 D26/D28 决议，一落地一没落地。
- **Owner**: 待认领

### TODO-017: P4 接入验收 e2e 从 1 扩到 4

- **现状**: 只有 `tests/test_lineage.py:423 test_p4_flash_full_path`。PUMP/PIPE/PIPE_NET 只有单元/persist 测试，
  无「计算 → DRAFT → CHECKED + @lineage 写血缘 + 状态机落审计」全路径。
- **性质**: P4 已收口，这条是**当时遗漏的验收缺口**，不是未来项。
- **Owner**: 待认领

## TODO-063: 迁移幂等守门的**遗留盲区**：`p1`~`p6` / `p8` 共 93 个文件从未被检查（🟡）

2026-10-20 实测（P9A-5 Task B 顺带发现）：

- `scripts/check_migration_idempotency.py` 原先只扫 `p7_*.py` ⇒ **`p9_*` 的
  7 个文件也从未被检查**，其中 3 个共 **17 处**违规，而守门每次都报 `OK`。
  ⇒ 本次已把 `p9_*` 纳入并补掉那 17 处（见提交「迁移幂等守门覆盖 p9_*」）。
- 但把 glob 开到 `*.py` 会暴露 **93 个文件 / 350 处**违规（含
  `dd47298c9c38` 全 schema 迁移的几十个 `op.drop_table`）⇒ 一次补 350 处会
  淹没 diff，且每处都要确认语义（某些 `drop` 上加 `if_exists=True` 会掩盖
  真实错误）⇒ 有意留在覆盖外，脚本里以 `LEGACY_PREFIXES` 显式列出。
- **新增守卫**：`tests/scripts/test_check_migration_idempotency.py::
  test_covered_globs_include_every_migration_prefix` 断言「不在 `GLOBS`
  也不在 `LEGACY_PREFIXES` 的迁移文件数为 0」⇒ **加新一波前缀却忘了加 glob
  会立刻红**。
- **建议**：下一批迁移开工前，先跑一遍并把该批前缀加进 `GLOBS`；遗留的 93 个
  按 sprint 逐步消化（每个 sprint 顺手补自己那一段）。
- **严重度**：LOW（存量迁移已跑过，幂等 guard 只影响「重跑同一迁移」的场景）
- **关联**：`docs/PCS-PLAN-P9A-5-债项清理.md` Task B

### ⚠️ 2026-12-01 · **消化了一批**（本条**仍开着** · 剩 342 处）

已补 **8 处**（`p8_` / `p4_` / `2026_` 三段）⇒ ⇒ ⇒ 三段前缀**移进 `GLOBS`**
⇒ ⇒ ⇒ **守门覆盖从 3 段 → 6 段（72 个迁移文件）** ⇒ ⇒ ⇒ 实测 **0 违规**
⇒ ⇒ ⇒ PG 车道 51 passed（真库 `alembic upgrade head` 照跑）。

剩余（**仍开着**）：

| 前缀 | 违规数 | 说明 |
|---|---|---|
| `dd47298c9c38` | **213** | v3.1 全 schema 迁移 ⇒ 占全部的 **61%** ⇒ 一次补会淹没 diff |
| `p6_` | 45 | 32 个文件 |
| `p5_` | 35 | 7 个文件 |
| `p3s` | 26 | 7 个文件 |
| `p2_` | 17 | 14 个文件 |
| `p1_` | 6 | 5 个文件 |

⇒ ⇒ ⇒ **仍然按「每批顺手补自己那段」推进** ⇒ ⇒ ⇒ ⚠️ **不要**一次补 300+ 处
⇒ ⇒ ⇒ （每处都要确认语义：某些 `drop` 上加 `if_exists=True` 会掩盖真实错误）。

### TODO-016: ARQ 失败注入 + DLQ 测试

- **⚠️ 命名陷阱**: `tests/test_arq_failure.py` **存在**，但内容是 workspace 清理测试，
  与失败路径/DLQ 无关。`worker.py` 无 `max_tries` 配置。**失败路径覆盖为零。**
- **⚠️ 与 P9-Prep PP-5 的边界**（2026-10-19 补）：PP-5 落地的 alembic 漂移闸门
  （`.githooks/pre-commit` + `pcs-backend/scripts/gate_alembic_check.py`）管的是
  **ORM ↔ 迁移漂移**，与 worker 失败路径**无关**，不要因为「闸门已自动化」把本条读成已覆盖。
  ARQ 失败路径仍为零覆盖，归 P9A-NOT-004（通知 30 天清理任务的失败注入测试）。
- **Owner**: 待认领

## TODO-143: 两处**缺索引**的聚合查询（要迁移 ⇒ 独立批） 🟡

**现状**（2026-11-11 · P9B-4 体验批 T2 的整批评审 Minor #1 / #2）：

| # | 位置 | 问题 | 影响 |
|---|---|---|---|
| 1 | `streams.upstream_stream_id`（`app/models/project.py:442`） | **无索引** | `reference_counts` 的第一条聚合（下游物流数）⇒ **每次列表请求全表扫** |
| 2 | `data_lineage.source_ref_type` / `source_ref_id`（`app/models/system.py:46-47`） | **无索引** | 物流血缘 Tab 的「按源引用查」⇒ **每次开 Tab 扫 `data_lineage` 全表**（该表**只增不删**） |

⚠️ 两条都要**改 `alembic/versions/*`** ⇒ **本批不动迁移**（P9B-4 的硬约束）
⇒ 独立批处理（**P10-D** · 压测驱动 ⇒ 同 TODO-104）。

✅ **原第 3 条（「`reference_count` 未按项目过滤」）已闭**（2026-11-11）——
见下节。

⇒ 归属：独立技术债（不进本批）。

### 已闭：TODO-143-3「`reference_count` 是否按项目过滤」 ✅（Q7 = ① 只算同项目）

**裁决**（2026-11-11 · 用户裁决 **Q7 = ① 只算同项目**）：`reference_count`
**只统计同项目**的引用（别的项目的引用**不计入**）。

**已落地**（**零迁移** —— `Stream.project_id` 与 `FlashResult.project_id` 两列
本来就存在）：
- `StreamService.reference_counts(db, ids, *, project_id)` —— `project_id`
  是**必填关键字参数**（没有默认值 ⇒ 忘传编译期就红）
  ⇒ 两条聚合各带一个 `project_id` 谓词；
- `list_project_streams` 传 `project_id=project_id`（路径参数）；
- 用例：`test_reference_count_excludes_cross_project_downstream_streams` /
  `..._excludes_cross_project_flash_results` /
  `..._still_counts_same_project_references`（三条全 RED→GREEN）。

⚠️ **今天的数值一个都没变** ⇒ 这不是修现存 bug，是**前瞻性保护**：
`create_outlet_stream`（强制 `source.project_id == project_id`）与
`flash_persist`（用 `stream.project_id`）都保证**同项目**
⇒ **跨项目引用造不出来**；而 DB 层**允许**
（`streams.upstream_stream_id` 只是 FK 到 `streams.stream_id`，没有 project
约束）⇒ 过滤必须落在**查询**上，不能指望写入方。

⇒ SPEC §7.7.1 已同步（V2.15）。

## bug-190: `ConfigAsset` 的 category / updated_by / hash / tags 全是前端编的

补 TODO-040 时接上真端点才发现，`AssetListPage` 读的数据没有一个字段对得上真表：

| 前端字段 | 真相 |
|---|---|
| `category: FORMULA/COEFFICIENT/TEMPLATE/STANDARD_DB/PROJECT_TEMPLATE/EQUIPMENT_LIB` | DB 的 CheckConstraint `config_assets_category_chk` **只允许 CATEGORY_1~6**。真实数据永远是 `CATEGORY_N` ⇒ **按类别过滤的 Tabs 在生产上一档都命中不了**；六个语义名里只有 `EQUIPMENT_LIB→CATEGORY_6` 碰巧对上 |
| `updated_by: string` | `config_assets` **没有这一列**（只有 `created_by`/`created_at`/`updated_at`）⇒ 「更新人」列恒空 |
| `hash` / `tags` | 表里没有，`AssetResponse` 也没有 ⇒ 详情里的哈希/标签恒不显示 |

⇒ 已把 `ConfigAsset` 并成 `components['schemas']['AssetResponse']`，
`ConfigCategory` 改成 CATEGORY_1~6 并给每值标注**依据出处**（不是猜的），
删掉两列与详情里三块。后端 `AssetResponse.category` 也补上枚举
（此前裸 `str`，bug-188 同型）。

⚠️ SPEC §7.10.1 列的展示顺序（公式/系数表/模板文件/标准数据库/项目模板/
复用设备库）**不是编号顺序**，且其中「标准数据库」在 CATEGORY_1~6 里**没有
对应项** —— 别照那个顺序生成 tab 顺序，也别以为 6 个语义名对应 6 个编号。

### CATEGORY_N 的业务含义（依据可追）

| 值 | 含义 | 依据 |
|---|---|---|
| 1 | 项目模板 | `版本与版次管理增补规格说明书.md` §3.2.7 |
| 2 | 公式 | `…开发计划.md` 2.2；`config.py:337`；`DOUBLE_SIGNOFF_CATEGORIES` |
| 3 | 系数表 | `coefficient_service.py` |
| 4 | 模板文件 | `…Web版 P8.md:66` |
| 5 | 管道等级/符号 | `pipe_class_service:402`、`stream_symbol_service:139` |
| 6 | 复用设备库 | `equip_lib_service:64` |

---

---

## TODO-177: **公司级模板（`project_id IS NULL`）当前不可执行**（已知限制）🟢

↪️ **已关闭**（2026-11-25 · **P10-J-T1 落地**）—— 公司级模板**现在可执行**了：
`ReportExecuteRequest` 加了**可选** `project_id` ⇒ ⇒ ⇒ 端点解析 scope
（定义自带项目优先 · 不一致 ⇒ **400** `REPORT_PROJECT_SCOPE_MISMATCH` · 都没给 ⇒
**400** `REPORT_PROJECT_SCOPE_REQUIRED`）⇒ ⇒ ⇒ 对解析出的 scope 做授权判定
⇒ ⇒ ⇒ 无权 ⇒ ⇒ **404** `PROJECT_NOT_FOUND`（与「不存在」同形）⇒ ⇒ ⇒
入队与快照都传**解析后的 scope** ⇒ ⇒ ⇒ 产出文件**有项目归属**。

⇒ ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-24-p10-j-t1-company-template-execute.md`
⇒ ⇒ ⇒ 裁决 `docs/adr/0051-report-execution-scope-resolution.md`
⇒ ⇒ ⇒ SPEC §7.18.2（+ §12.4 V2.20）
⇒ ⇒ ⇒ 车道：后端默认 6172（+6）· PG 47（+1）· 前端 1139（+5）⇒ ⇒ ⇒ **全绿**
⇒ ⇒ ⇒ ⚠️ **本条下面那三段「现状」是历史记录**（2026-11-18 核实）⇒ ⇒ ⇒ **已过期** ⇒ ⇒ ⇒
**保留原文**（当现场）⇒ ⇒ ⇒ 现状见上面那段关闭说明。

↪️ **已裁决 · 转批**（2026-11-23 · F4-PRE · FP-T1）—— **P10-J**（`docs/superpowers/plans/2026-11-23-p10-j-feature-backlog.md`）⇒ ⇒ 属新功能（要改契约）⇒ ⇒ 待人裁决后开工。


**现状**（2026-11-18 · F3-T2a 核实 · 人裁决要求登记）：

`execute_definition` 里：

```python
scope = project_id or row.project_id
if scope is None:
    raise PcsError(..., code="REPORT_PROJECT_SCOPE_REQUIRED", status=400)
```

⇒ ⇒ 而端点传的是 `project_id=str(row.project_id or "")` ⇒ ⇒ **恒为空串**
⇒ ⇒ ⇒ **`project_id IS NULL` 的公司级模板 ⇒ ⇒ 永远 400**
⇒ ⇒ （既有测试 `test_company_level_definition_cannot_execute_without_a_project`
断的正是这个 ⇒ ⇒ **不是回归，是现状**）。

⚠️ **为什么「执行时指定项目」这条路走不通**：`ReportExecuteRequest`
**没有 `project_id` 字段** ⇒ ⇒ **没有任何入口能传项目 id**
⇒ ⇒ ⇒ 「逼执行时指定项目」⇒ ⇒ **是死路**。

**要让它可执行需要**（**属新功能 ⇒ ⇒ 不在评审批范围**）：

① 给 `ReportExecuteRequest` 加 `project_id` 字段 ⇒ ⇒ **契约变化**
⇒ ⇒ 滚 OpenAPI baseline + 同步前端类型；
② 实现「指定的项目对执行者有授权」的判定（与 TODO-174 的 ③ 同款）。

⇒ ⇒ ⇒ **这两件事都是新功能** ⇒ ⇒ 计划明写「**不许在评审批里偷偷加功能**」
⇒ ⇒ ⇒ 本批**不做** ⇒ ⇒ ⇒ 登记为**已知限制**（不是缺陷）。

**归属**：P10-F 之外的独立批（新功能）⇒ ⇒ **P10-J · T1**
（`docs/superpowers/plans/2026-11-23-p10-j-feature-backlog.md`）

### ⚖️ hermes 第三方意见（2026-11-23）—— 技术侧只剩**一个**选项

⇒ ⇒ **3.1 是产品决定**（需人裁）⇒ ⇒ 但技术侧**只剩一个选项**：
**不存在「无项目地执行」** ⇒ ⇒ `execute_definition` 的 `scope is None` ⇒ 恒 400
（`builder_service.py:179-185`；注释：「**不能默认全库查询** —— 那会把别的项目的数据一起导出去」）
⇒ ⇒ ⇒ 「① 可执行 vs ② 只做模板、执行时选项目」**其实是同一件事**
⇒ ⇒ ⇒ **真问句是「要不要把『执行时选项目』做成 UI 流程」**。

⇒ ⇒ **三条技术约束（落地时必须满足）**：
- **a** 前端地基已在（P10-H · TODO-194）⇒ ⇒ 但执行页**完全不认项目** ⇒ ⇒ 要接
- **b** ⚠️ **必须把 scope 顺序倒过来：`scope = row.project_id or body.project_id`**
  （现状 `project_id or row.project_id`）⇒ ⇒ 一旦请求体带 `project_id`，前端**总是**
  发当前选中项目 ⇒ ⇒ **绑在项目 B 的定义会被拿项目 A 的数据执行** ⇒ ⇒ 不是越权，
  而是「定义名叫 B、出来的是 A 的数据」的**静默语义事故**
  ⇒ ⇒ ⚠️ **这是「实现时必须做」，不是「要不要」**
- **c** ⚠️ **入队必须传「解析后的 scope」**（现状传 `str(row.project_id or "")`
  （`report_builder.py:463`）⇒ ⇒ 否则公司级模板一执行 ⇒ ⇒ `report_files.project_id` 落
  NULL ⇒ ⇒ **产出文件无项目归属**

⇒ ⇒ **3.2 = 404**（**技术决定** · 非产品决定）⇒ ⇒ ⚠️ **钉子**：须走 **service 层**那份
（`code="PROJECT_NOT_FOUND"`）⇒ ⇒ **不能**用 api 层那份（`HTTP_404`）⇒ ⇒ 否则
**code 不同仍可枚举** ⇒ ⇒ **403 的合法位置只剩「角色闸」**。

---

---

## TODO-096: 新工作流业务错误码未在 OpenAPI `responses=` 声明 🟢

**What:** 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND` / 403 `APPROVAL_SELF_REVIEW_FORBIDDEN` /
409 `SIGN_STEP_OUT_OF_ORDER` 等业务码只活在代码里，baseline 的 responses 段查不到
⇒ 契约消费者无法从 OpenAPI 发现它们（前端是按信封泛解析的，不受影响）。
**Pre-existing、族群一致**（全部 workflow 端点都这样）⇒ 要做就整族做。

**Fix 方向:** 批量补 `responses={4xx: {"model": ErrorResponse}}` + baseline 滚动。

## TODO-227: `seed_e2e_flows.py --reset` 在**真 PG** 上**必炸** 🟡

**现状**（2026-12-02 · TODO-154 清理残留时**顺手实测**）：

对 `pcs_pgtest` 跑 `seed_flows(session, reset=True)` ⇒ ⇒ ⇒ **ForeignKeyViolation**：

```
update or delete on table "projects" violates foreign key constraint
"fk_pms_items_project_id_projects" on table "pms_items"
```

⇒ ⇒ ⇒ 种子脚本里那份**手抄**的删除清单（`_delete_own_rows`）**既漏表**
（`pms_items` 根本不在清单里）**又顺序错** ⇒ ⇒ ⇒ ⇒ 真库上一删就炸。

⚠️ **为什么一直没暴露**：E2E 车道**不走** `--reset`（它在**隔离 schema** 里
自己调 `seed_flows(session)` 灌种子）⇒ ⇒ ⇒ ⇒ `--reset` 这条路径
⇒ ⇒ ⇒ ⇒ **从来没被跑到过** ⇒ ⇒ ⇒⇒ 没炸过 ⇒ ⇒ ⇒⇒ 也就没人知道。

**建议改法**：**别再手抄清单** ⇒ ⇒ ⇒ 复用 `scripts/clean_e2e_residue.py`
已经验证过的那套（**从 ORM metadata 推导子表** ⇒ **广度扩散**出 doomed 行
⇒ **按真依赖拓扑排序** ⇒ 子表先删 ⇒ **循环引用先改指**）。

**归属**：独立小批（不夹带进 TODO-154）。
## TODO-229: 全端点的 **422 契约写错了**（运行时是 `ErrorResponse` 信封 · 契约写的是 FastAPI 的 `HTTPValidationError`） 🟡

**现状**（2026-12-02 · TODO 清理批 6 顺手查出）：

FastAPI 自动给每个「有参数或有请求体」的端点加一条 422 ⇒ 引用
`components.schemas.HTTPValidationError` = `{detail: ValidationError[]}`。
**但本仓的运行时不是这样**：`app/core/errors.py` 注册的 `RequestValidationError`
处理器渲染的是**统一错误信封** ⇒ `{code: "VALIDATION_ERROR", message, detail, trace_id}`
⇒ ⇒ ⇒ **契约描述的 422 响应体与实际返回的 422 响应体不是同一个形状**。

⚠️ **证据**：`tests/api/v1/test_records_actions_statemachine.py:151`
断言 `resp.json()["code"] == "VALIDATION_ERROR"` ⇒ 运行时**确实**是信封
⇒ ⇒ ⇒ 而 `docs/openapi.json` 里那 315 个端点的 422 仍写着 `HTTPValidationError`。

**影响面**：**315 个端点**（实测：`docs/openapi.json` 里声明了 422 的端点数）
⇒ ⇒ ⇒ 契约消费者（前端类型生成器 / 外部集成）按 `HTTPValidationError`
理解 422 ⇒ ⇒ ⇒ 拿到 `{code, message, ...}` 时**对不上**。

**修法（全局）**：自定义 `APIRoute` 子类 ⇒ 默认给「有参数或有请求体」的路由
注入 `responses={422: {"model": ErrorResponse}}`
⇒ ⇒ ⇒ FastAPI 的 `get_openapi` 只在 **422 未被声明**时才补那条 `HTTPValidationError`
（`fastapi/openapi/utils.py`）⇒ ⇒ ⇒ 声明了就**不再**生成 ⇒ ⇒ ⇒ 契约与运行时对齐。

⚠️ **代价 / 风险**（⇒ ⇒ ⇒ 所以**独立批**）：
- 前端生成的 `api.d.ts` 会把 422 响应体从 `HTTPValidationError` 变成 `ErrorResponse`
  ⇒ `detail` 从 `ValidationError[]` 变成 `any` ⇒ **前端少了一层类型**；
- 需要**按 FastAPI 的同一判据**（`get_flat_params(dependant) or body_field`）
  决定要不要加 ⇒ 否则会给「无参数的 GET」也加一条 422 ⇒ 契约噪声；
- `include_router` 的 `route_class` 归属要**逐个 router** 核（否则漏一半）。

⇒ 归属：独立批（**契约面大改** ⇒ 前后端类型都要重生成 + 全量回归）。

**关联**：TODO-096（workflow 家族的 4xx 声明 · 本条是它的**全局版**）。

## TODO-045: `StrictColumns` 的数组形式不校验「段间路径」（🟡 已知边界，2026-10-19）

### 边界是什么

`DeepKeys<T>` 的数组形式只校验**每一段都是行类型某层的 key**，不校验
**这些段能串成一条真实的路径**：

```ts
// ✅ 通过（每段都是合法 key，但串不成一条路）
{ dataIndex: ['class_id', 'class_name'] }   // 契约里两者都是 string，无子字段
{ dataIndex: ['result', 'relief_scenario'] }  // 正确用法
// ❌ 也会通过（真正的错误，但闸抓不住）
{ dataIndex: ['result', 'orifice', 'nope'] } // 'nope' 若在别的层出现过
```

⇒ **词表内的拼写错误抓得住**（那正是 bug-180 的形态）；
「段名合法但路径不存在」抓不住。

### 为什么不修

严格路径要求 `dataIndex: ['result','relief_scenario'] as const`（让 TS 推断成
tuple 而非 `string[]`）。本仓只有 4 处嵌套 `dataIndex`（都在 `PsvComputePage`），
加 `as const` 本身不贵 —— **贵的是它会成为一种「让闸闭嘴」的惯用写法**：
下次有人为了让闸通过而加 `as`，闸就没了，而且看不出区别。

### 补法（想收口时按此做）

定义一个路径构造 helper，让类型在编译期就能表达「这条路径存在」：

```ts
// 只有 'result' 下真有 relief_scenario 时，这个调用才成立
const p = path<Stream>('result', 'relief_scenario');
// → 类型是 ['result','relief_scenario'] 而不是 string[]
```
然后 `dataIndex: p`。**helper 内部必须真的是逐层 `keyof` 推导**，
不能内部 `as` —— 那样只是把洞从闸挪进 helper。

### 什么时候值得做

出现**第二处**嵌套 `dataIndex` 时。现在只有 4 处、都在一个文件，
收益不抵「引入一个可能被误用的 helper」的成本。

⚠️ 相关：`tests/types/strictColumns.test.ts` 里有一条
`test_⚠️_已知边界_段间路径不存在时抓不住` 的**显式用例**记着这件事 ——
别把它当重复而删掉。

---

## TODO-119: 加锁读只泛化了**物流**一种记录型表 🟢

**✅ 已闭（2026-12-06 · TODO-119 收口批）**

**触发条件已兑现**：`select_stream_for_update` 自 2026-11-03（`252f25a2`）起
**正文一次没改** ⇒ 此后已过 12+ 批 ⇒ 原条目写的「等 2~3 批稳定后再评估」已到期。

**⚠️ 实测发现的真问题比条目写的更大** —— 不是「要不要通用化」，而是
**4 处加锁读里 2 处正在违反一条站着的铁律**
（`.wolf/cerebrum.md:478` · C-1 / bug-2122）：

> **凡是用 `with_for_update()` 的 select，都必须加
> `.execution_options(populate_existing=True)`**
> —— 加锁读的**目的**就是读「锁住的那一行」⇒ 那行**永远赢**。

**实测清单**（`app/` 共 **4 处** `with_for_update()` / **5 个调用点**）：

| 站点 | 锁的行 | 当时有没有 `populate_existing` |
|---|---|---|
| `app/services/stream_service.py::build_stream_for_update_stmt` | `Stream`（单 PK） | ✅ 有 |
| `app/api/v1/records_actions.py::_locked_select` | 记录型表的当前行（mapper 派生 PK）| ✅ 有 |
| `app/services/deliverable_service.py::sign_step`（**内联**）| `DeliverableVersion`（单 PK）| ❌ **漏** |
| `app/services/numbering_service.py::next_value` / `reset`（**内联**）| `DocNoSequence`（**复合 WHERE**）| ❌ **漏** |

⇒ ⇒ ⇒ 那两处**今天无害**（没人预读过那两行 ⇒ identity map 里没有旧副本）
⇒ ⇒ ⇒ **但离 C-1 只差一次预读** ⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是
「行锁形同虚设 ⇒ 并发两次都成功」（bug-2122）⇒ ⇒ ⇒ **静默、且只在并发下现形**。

⇒ ⇒ ⇒ **分叉本身就是缺陷**：4 处各写各的 ⇒ ⇒ ⇒ 下一个人照抄第 3/4 处
⇒ ⇒ ⇒ ⇒ 铁律就破了 ⇒ ⇒ ⇒ ⇒ 而**没有任何东西会红**
⇒ ⇒ ⇒ ⇒ （今天 2 处漏了 ⇒ 就是这么漏的）。

**落地**：

1. **共用核心** `app/db/locking.py::apply_row_lock(stmt)`
   ⇒ ⇒ ⇒ `with_for_update()` 与 `populate_existing=True` **绑死**
   ⇒ ⇒ ⇒ **不提供**「只加锁不 populate」的开关（那等于把闸门留了个口子）
   ⇒ ⇒ ⇒ 零 `app.*` import ⇒ **不新增任何分层边**；
2. **4 处全部迁移** ⇒ 站点 3/4 顺带**抽具名 builder**
   （`build_version_for_update_stmt` / `build_sequence_for_update_stmt`）
   ⇒ ⇒ ⇒ 这是 `.wolf/cerebrum.md:1016` 的要求（方言级断言必须打**生产语句**）
   ⇒ ⇒ ⇒ 各站点**保留自己的查询形状**（单 PK / mapper 派生 PK / 复合 WHERE）
   ⇒ ⇒ ⇒ ⇒ **差异在「条件」，不在「锁机制」**（用户 2026-12-06 裁决）；
3. **棘轮**（新 `tests/architecture/test_no_hand_rolled_for_update.py`）
   ⇒ ⇒ ⇒ `app/` 里**唯一**能写 `with_for_update()` 的地方是 `app/db/locking.py`
   ⇒ ⇒ ⇒ 手写一条 ⇒ **立刻红**（含裸 SQL `text("... FOR UPDATE")`）
   ⇒ ⇒ ⇒ ⇒ **铁律由「结构」保证，不靠人记住**。

**守卫**（新增 **24 例**）：核心单元 7 例 · 棘轮 7 例（含 4 条负控）·
站点 3 的 4 例（方言级 + `populate_existing` + 接线 + **陈旧读行为**）·
站点 4 的 6 例（+ 复合 WHERE 断言）· 站点 2 **补** 1 条 `populate_existing` 断言。

**变异验证 6 处（实测全红）**：核心里去掉 `populate_existing`（8 红）·
核心里去掉 `with_for_update`（8 红）· 站点 3 绕过核心（3 红）·
站点 4 绕过核心（4 红）· 在 `app/` 手写一条 `with_for_update()`（棘轮红）·
站点 2 去掉 `populate_existing`（2 红）。

**本批**只登记**不做**（不夹带行为变更）⇒ ⇒ ⇒ **另立条目**：
`TODO-230`（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ 真缺陷）·
`TODO-231`（`next_value` 对**不存在**的行加锁无效 ⇒ 撞唯一约束 ⇒ 500）·
`TODO-232`（`_locked_select` 假定**单列** PK）·
`TODO-233`（`sign_step` **先锁后查归属**）·
`TODO-234`（`app/db` 不在 `test_imports.py` 的 `LAYERS` 里）。

⚠️ **另记**：`numbering_service.reset()` 在 `app/` 里**没有调用方**
（只有测试 `test_reset_clears_counter` 用）⇒ 本批**仍迁移**它
⇒ ⇒ ⇒ 免得「没人调的那条」成为下一个人抄错的模板。

### TODO-032: 真库用例的「车道归属」与 `db_session` 化 —— ✅ 已闭（2026-12-06 · 批 8 + 批 9）

- **What**: `get_async_session_factory()`（真 PG）→ 要么迁 `db_session`（SQLite fixture），
  要么**明确归属真库车道**（并保证它在某个车道里**真的跑过**）。
- **✅ 2026-12-06 已做（批 8）**：
  - **① 给「从不跑」的真库用例一个家**：HEAD 上 **22 个文件 / 50 个用例**的 `_ONLY_PCS_TEST`
    守卫在**任何车道都没跑过**（默认车道库名 `pcs` ⇒ 永远 skip；PG / E2E 车道库名 `pcs_pgtest`
    ⇒ 也永远 skip）⇒ ⇒ **50 个用例全是死代码**。
    ⇒ ⇒ 新建 **`pcs_test` 库 @ :5433**（守卫只看**库名后缀** ⇒ 22 个文件**一个字都不用改**）
    + 新 `pcs_test` marker + 唯一入口 `bash scripts/pytest_pcs_test.sh`
    ⇒ ⇒ 实测 **99 passed / 0 skipped**（连跑 3 次同结果 ⇒ 与数据无关）。
  - **② 默认车道不再碰开发库**：**23 个**用例裸调真 factory ⇒ 每次跑漏 2 行 `config_assets`
    到开发库 `pcs` ⇒ ⇒ 全部加守卫 + **AST 棘轮**
    （`tests/architecture/test_no_unguarded_real_db.py`：守卫缺失红 · 守卫手抄红 ·
    `pcs_test` 判据手抄红 —— 三条规则各做过变异验证）。
  - **③ 守卫收敛到一处真相源**：22 份手抄的 `skipif(get_settings()...)` ⇒ `tests/lane_guards.pcs_test_only`
    ⇒ ⇒ 并新增第 3 份判据（`test_sync_service.py` 读 `os.environ`）的**统一**。
- **✅ 2026-12-06 批 9 收尾（剩余的 1 例 + 附带债）**：
  - **④ 并发 advisory lock 用例 ⇒ 给了它一个真 PG 的 session 对**：新文件
    `tests/services/equip_list/test_sync_service_concurrent_pg.py`
    ⇒ ⇒ `get_async_session_factory()`（asyncpg）⇒ ⇒ **两个独立连接**
    ⇒ ⇒ **真 `pg_advisory_xact_lock`**；setup 行也**写在真 PG 里**（不是 SQLite）
    ⇒ ⇒ `pcs_test` 车道实测 **101 passed / 0 skipped**。
  - **⑤ `template_version_seq` 不再被推高**：`template_version_seq` 是**全局**
    `max+1`（`app/services/template_service.py`）⇒ ⇒ ⇒ `tests/seeds/test_detail_templates.py`
    每次跑都往 `pcs_test` 库里留 2 行 `template_files` + 2 行 `config_assets`
    ⇒ ⇒ ⇒ 现在**用例结束前删掉自己建的行** + **断言全局 max 回到原值**。
    ⚠️ 存储目录也从 `/tmp/seq_test` 换成 `tmp_path` ⇒ ⇒ ⇒ 不再留物理文件。
  - **⑥ 顺带修了一个「跨 event loop」的真缺陷**：`tests/seeds/test_detail_templates.py`
    裸调 `get_async_session_factory()` ⇒ ⇒ 引擎**活过**本用例的 event loop
    ⇒ ⇒ 下一个用例 dispose 它 ⇒ ⇒ asyncpg 报
    "got Future attached to a different loop" ⇒ ⇒ ⇒ 补 `dispose_engines_async` 夹具。
- **⚠️ 变异实测的一条重要教训（本条最有价值的产出）**：
  端到端那条并发用例（两条 `sync_from_source` 并发 ⇒ ⇒ 断言「同 tag 仅 1 行」）
  **对「锁没了」不敏感** —— 把 `acquire_equip_list_lock` 换成 no-op ⇒ ⇒ **照样绿**
  ⇒ ⇒ 因为两路 SELECT 的**交错**由事件循环决定 ⇒ ⇒ 常常是「一路先提交、
  另一路才 SELECT」⇒ ⇒ 看不到第二条行。
  ⇒ ⇒ ⇒ **「并发用例的断言」不等于「并发机制被证明」** ⇒ ⇒ ⇒ 必须另配一条
  **直接**测机制的用例：现补 `test_equip_list_advisory_lock_blocks_second_connection`
  （连接 A 显式持锁 ⇒ ⇒ 断言连接 B **确实被挡住** + `pg_locks` 里有
  `granted = false` 的 advisory lock ⇒ ⇒ A 提交 ⇒ ⇒ B 立刻拿到）
  ⇒ ⇒ ⇒ 变异验证：no-op 锁 ⇒ ⇒ **该例红**（端到端那条仍绿）。
- **⚠️ 范围被严重低估（历史记载）**: 条目只列 4 个文件，**实测 27~32 个**（数法不同：27 = 直接 import
  `get_async_session_factory` 的文件；32 = 提到该名字的全部文件）。不是 4 文件修补，是全测试目录级别的工程。
- **Owner**: ✅ 已闭（批 8 + 批 9）


### TODO-014: 设备联动「设备同步中」前端标记（🟡 PARTIAL）

- **What**: ADR-0025 已声明 CHECKED 状态变化的 ≤5 分钟一致性窗口 + 「状态 CHECKED 但设备记录 STALE」中间态，
  并要求 CI/前端展示「设备同步中」标记。**ADR 写完了，前端没跟。**
- **证据**: `docs/adr/0025-equipment-eventual-consistency-window.md:6,13,24` 已写；
  `grep -rn "设备同步|同步中|syncing" pcs-frontend/src/` **0 命中**。
- **注意**: 这个窗口现在对用户**不可见** —— 用户看到「已 CHECKED 但设备显示 STALE」时无从判断是同步中还是出问题。
- **Owner**: 待认领

### ⚠️ 2026-12-02 复核：**前端拿不到判定所需的第二个事实**（本条**仍开着**）

⚠️ **先纠一个方向**（本条原描述与 ADR-0025 **相反**）：
ADR-0025 的窗口是「**来源**已 STALE / CHANGE_PENDING / CHANGED，但**设备**记录仍为 CHECKED」
⇒ ⇒ ⇒ ⇒ CIA 是**从来源往设备**传播（设备是**下游**）⇒ ⇒ ⇒ ⇒ 中间态是
「**来源变了、设备还没跟上**」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒

⇒ ⇒ ⇒ 前端要显示「设备同步中」，**得同时知道**：
① **设备**自己的状态（✅ 前端有：`EquipmentListPage` 的 `sign_status` 列）
② **来源记录**的状态（❌ **前端拿不到**）

⇒ ⇒ ⇒ **实测**：`GET /equip-list` 的响应**只带设备自己的 `sign_status`**
⇒ ⇒ ⇒ ⇒ 「来源已变、设备还没变」这个中间态在 **API 层根本没暴露**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒
⇒ ⇒ ⇒ **要做这条 ⇒ 先要后端多给一个事实**（设备行上带「来源已非 CHECKED」的信号
⇒ ⇒ ⇒ 最小改法 = 设备列表响应加一个**派生字段**）⇒ ⇒ ⇒ ⇒ **这是后端契约变更**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒

⇒ ⇒ ⇒ ⚠️ **别把两件事混成一件**：ADR 里另有一条「设备一览表发布时必须等待 CIA 扫描完成
⇒ ⇒ ⇒ ⇒ **或显式声明接受窗口期**」⇒ ⇒ ⇒ ⇒ 那一条是**发布流程**的要求（不是前端）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒⇒


- **✅ 2026-12-06 已闭（批 A · TODO-014 · 三批计划里的第一批）**：
  - **① 后端补上「第二个事实」**：`EquipListResponse` 加两个**标量**字段
    —— `actual_data_status`（**必填** · 枚举 · 契约带词表）与
    `source_sign_status`（**可空** · `RecordSignStatus9` 枚举）；
    ⇒ ⇒ 新增 `app/services/equip_list/source_resolver.py::get_source_sign_statuses`，
    **按 `source_module` 分组** ⇒ ⇒ ⇒ **每个模块一条** `select(id_col, sign_status)`
    ⇒ ⇒ ⇒ 查询条数 ≤ 8，**与行数无关**（禁 N+1）；
    ⚠️ 返回值统一过 `to_value()`（bug-116 · SQLite 存 str / PG 存 enum）；
  - **② 4 个响应面全给值**（列表 / 详情 / `POST /{id}/sync` / `POST /bulk-sync`
    —— 后两个内嵌 `EquipListSyncResponse.item` ⇒ ⇒ ⇒ 同属契约变更）；
  - **③ 前端加「同步」列**：`EquipmentListPage.tsx` ⇒ ⇒ `syncTag()` 三态 ——
    `actual_data_status == NEED_RECALC` ⇒ 「需重算」（**优先**）·
    `source_sign_status ∈ {STALE, CHANGE_PENDING, CHANGED}` **且** 本行
    `sign_status == CHECKED` ⇒ 「同步中」· 否则 `—`；
    ⚠️ **`source_sign_status == null` 不显示任何标记**（「不知道」≠「同步中」）；
  - **④ 契约产物已重生成**：`openapi.json`（270 paths / 418 schemas）·
    `openapi.snapshot.json` · `src/types/api.d.ts` ⇒ ⇒ ⇒ `docs/openapi-baseline.json`
    **已滚动** ⇒ ⇒ ⇒ `gate_08 --check-baseline` 绿；
  - **⑤ 测试**：后端 `tests/api/v1/test_equip_list.py` **+7 例**
    （源 CHECKED 透传 · 源 STALE/CHANGED 可见 · 源行不存在 ⇒ null ·
    不支持的模块 ⇒ null · `actual_data_status` 透传 · **N+1 棘轮**
    —— 3 行同模块 ⇒ 查 `pump_results` 的 SELECT **恰好 1 条** ·
    sync 端点响应体也带来源状态）
    ⇒ ⇒ ⚠️ **断言一律用裸值**（`== "STALE"`）⇒ ⇒ ⇒ 不含 `"RecordSignStatus9."`
    类名前缀（bug-2105 · baseline 滚动会把错值锁死）；
    前端 `tests/pages/equip/EquipmentListPage.test.tsx` **+4 例**
    （需重算优先 · 同步中 · **两个事实缺一不可** · 无源 ⇒ `—`）；
  - **⑥ 刻意不做**：❌ 不修传播机制（⇒ ⇒ ⇒ **登记 TODO-238**）·
    ❌ **不编造「5 分钟到期」**（设备行上没有「上次同步时间」· 来源侧也没有
    ⇒ ⇒ ⇒ **没有数据源** ⇒ ⇒ ⇒ 不按时间消失）·
    ❌ 不做发布期要求（⇒ ⇒ ⇒ **登记 TODO-240**）。
- **Owner**: ✅ 已闭（2026-12-06 · 批 A）

⚠️ **本条关闭后的残留**：标记**忠实反映事实**（来源已变 + 设备未跟上）⇒ ⇒ ⇒
但**传播链缺失**（TODO-238）⇒ ⇒ ⇒ 设备行几乎永远是 CHECKED ⇒ ⇒ ⇒
「同步中」要么不出现、要么**长期为真** ⇒ ⇒ ⇒ **不是「≤5 分钟窗口」**。

### TODO-034: Excel 导入模板版本管理

- **What**: 导入模板加 `template_version`；导入时校验，不兼容返 `STREAM_TEMPLATE_VERSION_MISMATCH`。
- **证据**: `STREAM_TEMPLATE_VERSION_MISMATCH` 全仓 0 命中；现有 `template_version_seq` 是 DB 侧序列，与模板文件无关。
- **Why**: P4 起字段增减后，旧模板导入会**静默**缺列/多列丢数据。
- **Owner**: 待认领

- **✅ 2026-12-06 已闭（批 B · TODO-034 · 三批计划里的第二批）**：
  - **⛔ 动手前实测推翻了条目的前提**：**下发的模板今天根本导不进去** ——
    模板写 `Temperature (°C)` / `Component Name (alias ok)`（**附录 A** 口径），
    而 parser 要求精确 `Temp (°C)` / `Component Name`（**spec §2.2** 口径）
    ⇒ ⇒ ⇒ 下载→上传必 **422 `SIM_IMPORT_PARSE_ERROR`**；
    而 `tests/api/v1/test_sim_imports_template_endpoint.py:150-166` **把错名字锁死了**
    ⇒ ⇒ ⇒ 本批改钉它（不是「加个字段」，是**先修好模板本身**）。
  - **① 模板 ↔ parser 契约修好**：模板表头改 `Temp (°C)` / `Component Name`；
    新增第 4 个 sheet「模板信息」（`A1=template_version` · `B1=1`）；
    parser 加**列名别名表** `COLUMN_ALIASES`（Sheet 1 必填列集 · `_row_to_dict` 键 ·
    Sheet 2 索引查找三处都过别名）⇒ ⇒ ⇒ **存量用户文件（附录 A 口径）继续可导**。
  - **② 版本从文件里读**（**不是**请求表单字段 —— 请求字段可以与文件脱节 ⇒ 校验会被绕过）
    ⇒ ⇒ ⇒ parser 读「模板信息」sheet ⇒ `ExcelParseResult.template_version`
    ⇒ ⇒ ⇒ 缺 sheet / 缺键 / 空值 ⇒ **一律 `None`**（**不猜 "1"**）。
  - **③ 校验**：版本 ≠ `STREAM_TEMPLATE_VERSION` ⇒ **字面量**
    `raise PcsError(code="STREAM_TEMPLATE_VERSION_MISMATCH", status=422)`
    （⚠️ `meta_service._scan_error_codes()` 只认 `ast.Name id == "PcsError"`
    ⇒ ⇒ ⇒ 用别名 / 工厂函数会**静默漏注册**）；
    **无版本 ⇒ 警告但接受**（存量文件没这个 sheet ⇒ 不能一刀切拒）。
  - **④ 端点层不漏成 500**：`app/api/v1/imports.py` 的 excel preview 端点原来只 catch
    `ValueError` / `FileNotFoundError` ⇒ ⇒ ⇒ service 抛的 `PcsError` 会**漏成 500**
    ⇒ ⇒ ⇒ 补 `except PcsError → _to_http(e)` ⇒ ⇒ ⇒ 现在是 **422 + 错误码**。
  - **⑤ 落库可审计**：迁移 `p10_009`（`sim_imports.template_version` · `String(50)` · nullable）
    + **同批**改 ORM（bug-137 漂移盲区：迁移改了 schema 而 ORM 没跟上 ⇒ 单测照绿 · 真库会炸）
    ⇒ ⇒ ⇒ `SimImportDetailResponse.template_version`（**标量** ⇒ 不触裸字段棘轮）
    ⇒ ⇒ ⇒ 契约产物已重生成 + `docs/openapi-baseline.json` **已滚**。
  - **⑥ 测试**：后端 **+14 例**
    （`tests/services/test_excel_template_version.py` 11 例 +
    `tests/api/v1/test_imports_excel_template_version.py` 3 例）——
    **往返**（模板产物 → 填一行 → parser **必须过**）· 别名兼容 ·
    版本匹配（200）/ 不匹配（422 + `code`）/ 无版本（200 + warning）·
    落库值（`None` vs `"1"`）· 改钉旧模板表头断言。
  - **⑦ 三库迁移核对**：`pcs` / `pcs_test` / `pcs_pgtest` **各起独立进程**
    （⚠️ alembic 的 `settings` 是 **pydantic 缓存实例** ⇒ 同进程换库**不生效**
    ⇒ ⇒ ⇒ 且必须**直查库**确认列存在，不能只信命令输出）
    ⇒ ⇒ ⇒ 各自 `p10_009` + `sim_imports.template_version` **存在** + `alembic check` **RC=0**
    （⚠️ 退出码是 **255** 不是 1）。
  - **⑧ 刻意不做**：❌ 不做 semver / 兼容矩阵（parser 对缺必填列已硬失败）
    · ❌ 不做前端（`/sim/import` 仍是**纯骨架** ⇒ 登记 TODO-243）
    · ❌ 多余列仍**只给 warning** 不硬失败（⇒ 登记 TODO-244）。
- **Owner**: ✅ 已闭（2026-12-06 · 批 B）

⚠️ **本条关闭后的残留**：① 错误码 `STREAM_TEMPLATE_VERSION_MISMATCH` 在 **spec 层面已被
P8 报表模板域预留**（spec P8:713/731）⇒ ⇒ ⇒ **一个码两个域**（⇒ 登记 TODO-242）；
② spec 自身 **§2.2 与 附录 A 的列名互相矛盾**（⇒ 登记 TODO-241）。



## TODO-260: 压力换算写死**标准大气压 101325 Pa** ⇒ ⇒ ⇒ 不读站点海拔修正 🟡

**证据**（2026-12-08 · 批 L 实测 · 用户裁决 L-D1「接项目 BEDD 气压」）：
- `app/services/pressure_unit.py` 的 `STANDARD_ATMOSPHERE_PA = 101325.0`
  ⇒ ⇒ ⇒ **绝对压力 → 表压**的换算**一律减标准大气压**
  ⇒ ⇒ ⇒ 而项目表里有 `bedd_json → meteorology.pressure`（canonical 单位 **kPa**）⇒ ⇒ ⇒ **不参与换算**；
- ⚠️ **为什么没人发现**：偏差是**常数偏移** ⇒ ⇒ ⇒ 换算后的绝对压力**仍合法**
  ⇒ ⇒ ⇒ SIM-V03（≤ 100 MPa 绝对）**不会红** ⇒ ⇒ ⇒ 绿灯一路到底；
- ⚠️ **BEDD 文档是嵌套的**：`{"meteorology": {"pressure": 90}}`
  ⇒ ⇒ ⇒ **不是** `{"meteorology.pressure": 90}`（后者取不到值 ⇒ 回落标准）；
- **处置**：新模块 `app/services/atmosphere.py`
  （`atmosphere_pa_from_bedd` 纯函数 + `resolve_atmosphere_pa` DB 包装）
  ⇒ 三个换算函数加 **keyword-only** `atmosphere_pa` 参数（**缺省 = 标准** ⇒ 老项目行为逐字不变）
  ⇒ 批量落库在**循环外解析一次**（防 N+1）；
- **棘轮**：`tests/services/test_atmosphere.py`（19 例）
  —— 嵌套能取到 · 扁平取不到 · 缺文档/缺字段/非数字/`bool`/≤0 一律回落标准 ·
  **端到端区分性用例**（同一个 `press=99.9 MPaG` ⇒ 90 kPa 的项目**不越界**、
  没有 BEDD 的项目**越界**且消息点名 **SIM-V03**）· N+1 棘轮（批量 3 条 ⇒ 只解析 1 次）；
- ⚠️ **变异自证**：让 `atmosphere_pa_from_bedd` 恒返回标准 ⇒ 3 例红 ·
  去掉 `commit_excel` 的透传 ⇒ N+1 棘轮红。

**建议**：⚠️ **遗留风险已登记为 `TODOS.md` 的 TODO-264** ——
基准气压**事后可改** ⇒ ⇒ ⇒ 历史存量 `MPaG` 的含义**静默漂移**
⇒ ⇒ ⇒ 真正的解需要**迁移 / 独立批次**（本批只登记，不做）。

---

## TODO-261: **K-1 改了 API 语义** ⇒ ⇒ ⇒ 存量调用方会撞 🟡

**证据**（2026-12-08 · 批 L 实测 · 用户裁决 L-D3「加单位提示」）：
- 手填 `press` / 状态点 `press` **此前按 kPa 折算** ⇒ ⇒ ⇒ 批 K 改成 **MPaG 表压原样**
  ⇒ ⇒ ⇒ 这是**契约修复**（spec DICT-007-SUP-011 §4.4 一直是 MPaG）⇒ ⇒ ⇒ **故意**；
- **后果**：任何**仍按 kPa 填**的调用方 ⇒ ⇒ ⇒ 新口径下 = 200 MPa
  ⇒ ⇒ ⇒ 被 **SIM-V03（≤100 MPa）BLOCK** ⇒ ⇒ ⇒ 至少是「报错」而不是「错值入库」；
- ⚠️ **只写文档不够** ⇒ ⇒ ⇒ 撞墙的那一刻用户**看不见**文档
  ⇒ ⇒ ⇒ 本批把**单位提示挂在最可能被撞到的规则上**（SIM-V03 消息）：
  「⚠️ 手填的 press 单位是 **MPaG（表压）** —— 若你填的是 kPa，请 ÷1000 后再填
  （1 MPaG = 1000 kPa 表压）。」；
- **处置**：`app/services/conflict_resolver.py` 加模块级 `PRESSURE_UNIT_HINT`
  ⇒ SIM-V03 消息拼接该提示 ⇒ ⇒ ⇒ **422 信封的 `message`** 里用户**当场**看到；
- **棘轮**：`tests/services/test_pressure_unit_hint.py`（4 例）——
  服务层消息含 `MPaG` / `÷1000` / `kPa` · 合法压力**不**产生 SIM-V03（提示不误伤）
  · **端到端** 422 信封 `message` 含 `MPaG`；
- ⚠️ **变异自证**：从 SIM-V03 消息里去掉提示 ⇒ 3 例红；
- **文档**：`docs/manual/user-guide.md` §3.2.1「手填「压力」的单位（**MPaG 表压**）」。

**建议**：✅ 已闭（文档 + 撞墙当场提示）。⇒ 若将来仍有存量调用方撞，
**先看 422 的 `message`**（提示就在里面）⇒ 不用再翻文档。

---

## TODO-262: **6 个路由各有一份 `_to_http` 副本** ⇒ ⇒ ⇒ core 风格 `PcsError` 的消息丢失 🟡

**证据**（2026-12-08 · 批 L 实测 · ⚠️ **台账里的规模不可信**）：
- 条目写「6 个路由」⇒ ⇒ ⇒ 那是对 `message=str(err)` 的**字面 grep**
  ⇒ ⇒ ⇒ 实测副本是 **16 处**（10 处用多行写法 ⇒ grep 漏掉）⇒ ⇒ ⇒ **动手前先量**；
- **根因**：`PcsError` 有**两种风格**——
  服务风格 `PcsError("消息", code=…)`（`args[0]` 有值 ⇒ `str(err)` 正常）·
  core 风格 `PcsError(code=…, message=…)`（**`args` 为空** ⇒ `str(err) == ""`）
  ⇒ ⇒ ⇒ 副本里的 `message=str(err)` ⇒ ⇒ ⇒ core 风格**消息丢失** ⇒ ⇒ ⇒ 用户只拿到空消息；
- **处置（两处）**：
  ① `app/core/errors.py::PcsError.__str__` ⇒ 返回 `self.message or super().__str__()`
  ⇒ ⇒ ⇒ **根上**堵住「core 风格 `str()` 为空」；
  ② `app/api/v1/_errors.py::to_http_error`（**唯一真源**）⇒
  `message = getattr(err, "message", None) or str(err)` ⇒ ⇒ ⇒ 消息优先取 `message` 属性；
- **收敛**：15 个路由模块的**本地 `_to_http` 全部删除** ⇒ 改 `from app.api.v1._errors import to_http_error as _to_http`
  ⇒ ⇒ ⇒ `cost_est.py` 保留**自己的薄壳**（默认码 `COST_EST_PERSIST_INPUT_ERROR`）但**委托**共享实现；
- **棘轮**：`tests/api/v1/test_error_envelope_convergence.py`（42 例）——
  两种风格的 `str()` 都返回消息 · **16 个路由模块**逐一验证
  （core 风格 ⇒ 400 + 非空消息 · 服务风格 ⇒ 404 保留）·
  **AST 静态棘轮**：全仓**只剩一个** `_to_http` 定义 · `cost_est` 的薄壳**必须委托**共享实现 ·
  **端到端** core 风格 `PcsError` 到达客户端时消息**非空**。

**建议**：✅ 已闭。⇒ ⇒ ⇒ 新增路由**一律** `from app.api.v1._errors import to_http_error`
⇒ ⇒ ⇒ AST 棘轮会挡住「又抄一份」。

---

## TODO-263: Excel `Phase` 列的**合法取值词表没有任何文档列举** 🟡

**证据**（2026-12-08 · 批 L 实测 · 用户裁决 L-D2「额外允许中文（气相/液相/固相）」）：
- 批 K 修 bug-2307（「**合法** Excel 文件被判相态非法」）⇒ ⇒ ⇒ 把相态归一**提到了解析层**
  ⇒ ⇒ ⇒ 但**词表因此有了两份**（解析层 `excel_parser._EXCEL_PHASE_LETTERS`
  + 落库层 `import_service._phase_norm`）⇒ ⇒ ⇒ **已经漂移过一次**（bug-2307）；
- **处置（单一真源）**：新模块 `app/services/phase_vocab.py`
  —— `PHASE_VOCABULARY`（`L`/`LIQUID`/`液相` · `V`/`VAPOR`/`气相` · `S`/`SOLID`/`固相`）
  + `OUT_OF_VOCABULARY_KNOWN = {"M","MIXED"}`（**故意不映射** —— Excel **没有两相组成列**
  ⇒ ⇒ ⇒ 混相**无法用 Excel 表达** ⇒ ⇒ ⇒ 显式报错，不静默丢）
  + `normalize_phase(raw)` ⇒ ⇒ ⇒ **两层都从这里取** ⇒ ⇒ ⇒ 改一次两边同时生效；
- ⚠️ **中文必须在解析层就归一** ⇒ ⇒ ⇒ 否则 `raw_phase` 里会出现「其实合法」的值
  ⇒ ⇒ ⇒ 用户看到「没认出来」却根本没错；
- **文档**（条目要的「列举」）：
  - `docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §4（**完整**词表 + 两层策略表）；
  - `docs/manual/user-guide.md` §3.2.2「Excel `Phase` 列的合法取值（**完整**清单）」；
  - Excel 模板**多一个 sheet** 写明 `L=液相 / V=气相 / S=固相（或 LIQUID / VAPOR / SOLID）`；
- **棘轮**：`tests/services/test_phase_vocab.py`（49 例）——
  词表每个 value **必须**是 `StreamPhase` 的 `.value` · 中文在**解析层 + 落库层**都归一 ·
  **AST 静态棘轮**：`excel_parser` **不得**再持有自己的相态表 ·
  `import_service._phase_norm` **必须**委托 `normalize_phase`；
- ⚠️ **变异自证**：删中文 ⇒ 10 例红 · 解析层塞回自己的表 ⇒ 静态棘轮红
  · 落库层不再委托 ⇒ 5 例红；
- ⚠️ **SPEC 不冲突**：`docs/PCS-UI-SPEC.md`（V1.0）**不覆盖** `Phase` 字段
  ⇒ ⇒ ⇒ 本条**无需** SPEC 修订（已在 NOTE §4 登记）。

**建议**：✅ 已闭（词表单一真源 + 文档列举 + 模板自带说明）。
⇒ ⇒ ⇒ 词表若要扩（`SUPERHEATED`？更细的两相？），**改 `phase_vocab.py` 一处**即可。

---

---

### TODO-035: 物流校验规则 22 条补全 —— ♻️ 描述与实现脱节，先定扩展点

- **What**: P3.2 SIM-7 只实现 3 条典型；P4 需补齐剩余（饱和蒸汽压、临界压缩因子、Cv 边界、热力学一致性…）。
- **⚠️ 条目描述与代码不符**: 条目说「新增 `ConflictResolver.check_<rule>()` 方法」——
  实测 `app/services/conflict_resolver.py` **0 个 `def check_`**，实际是 4 个私有 `_check_prx_v01/v03/v05/v06`
  + `resolve_proii_import`。**扩展点不存在，19 条规则无处挂载。动手前必须先裁决扩展点形态。**
- **Owner**: 待认领

**关闭说明**（2026-12-06 · 批 C）：

⛔ **动手前实测推翻了条目的前提**（连续第 4 轮的教训）：
- 条目点名的「饱和蒸汽压 / 临界压缩因子 / Cv 边界 / 热力学一致性」
  **不在这 22 条里** ⇒ 「22 条」的真实定义是 **spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08**；
- 旧实现**只有 4 条**（PRX-V01/V03/V05/V06），且**读的「out 侧」其实全是 inp 侧**
  ⇒ 语义是错的（PRX-V05「`.out` 中每个物流有 T/P/流量」实际查的是 **inp** 侧物流）；
- `resolve_proii_import` **零生产调用方**（死代码）⇒ ⇒ ⇒ 签名可自由改。

**本批做了什么**：
- ① **扩展点 = 模块级规则元组**：`app/services/proii_rules.py` 的
  `PROII_RULES: tuple[ProiiRule, ...]`（22 条）+ `ProiiRuleContext`
  （`inp_text` / `out_text` / `parsed` / `out_sections`）⇒ 不建注册表 / 不用装饰器；
- ② **`resolve_proii_import` 签名扩成带原文**：
  `resolve_proii_import(parsed, *, inp_text, out_text=None, out_sections=None)`
  ⇒ 14 条 PR-V 规则才拿得到原文（PR-V01~V06/V09/V11~V14 全都定义在 **`.inp` 原文**上）；
- ③ **parser 补 out 侧解析**（`app/services/proii_parser.py`）：
  `mass_balance`（REACTOR MASS BALANCE 的 TOTAL 行 · **不是** CALCULATION HISTORY 那 201 条标记）·
  `unit_summary_index`（uid→类型）· `stream_summary`（T/P/流量）
  ⇒ 并**修好三处真缺陷**：`_parse_component_data` 在真实 `.out` 上**永远解析出 0 行**
  （TOC 抢占 + `***` 提前 break ⇒ 真表在 dmc.out:4920）·
  `parse_proii_files` 因真实 `.out` **没有 banner** 而直接拒绝导入 ·
  `.inp` 的 `CSTR` 单元类型**没被识别**；
- ④ **接上 `preview_proii`**：22 条的冲突并入既有 `conflict_report` ⇒ **零 OpenAPI 变更**；
- ⑤ **测试文件共 52 例**：22 条各**一正一负**真断言（删掉了 8 条 `hasattr` 自跳的假用例）
  + **棘轮**「22 个 rule_id 全在册且**各被至少一条用例命中**」+ 真实样本冒烟
  （`sample/dmc.inp` + `sample/dmc.out` ⇒ **0 BLOCK**）；
- ⑥ **文档修正**：`PCS-P3.2-SIM-P3X-CLOSE-REPORT.md`（三处**假闭环声明**）
  + `PCS-P3.2-SIM-AUDIT-V2.md`（`0/14`/`0/8` 的快照说明 + PRX-V05 严重度）。

⚠️ **三处口径裁决**（spec 没写死，按实测定的）：
1. **PR-V07 只管「没有 NORMALIZE」的组成**（PRO/II 会归一化带 NORMALIZE 的流
   ⇒ 实测真实样本的 11 条流**全部**带 NORMALIZE）；
2. **PRX-V02 只比「外部进料」的质量基准速率**（被单元产出的流的 `.inp` 速率只是**初值**
   ⇒ 比了就是假阳性）；
3. **PRX-V04 用 REACTOR MASS BALANCE 的 TOTAL 行**（实测 dmc.out 有 201 条
   "OVERALL MATERIAL BALANCE NOT SATISFIED" 标记 ⇒ 用它们会变成 201 条假冲突）。

⚠️ **本条关闭后的残留**：
① `commit_proii` **不拒 BLOCK** ⇒ 22 条规则只在**预览**可见（⇒ 登记 TODO-245）；
② 冲突契约三处债（`block_on_error` no-op · `unit_id` 从不填充却序列化 ·
`_StreamLike` 死代码 ⇒ 登记 TODO-246）；
③ `.inp` **压力单位歧义**（parser 假定 kPa · 真实 `DIMENSION METRIC` 是 kg/cm²
⇒ 登记 TODO-247）。

## TODO-230: `sign_step` 的 `deliverable.sign_status` 闸读的是**陈旧**行 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D）

**原证据**（2026-12-06 · TODO-119 收口时实测）：

- `app/api/v1/deliverables.py:341` ⇒ `DeliverableService.get_or_404(...)`
  ⇒ ⇒ ⇒ 内部是 `db.get(Deliverable, ...)` ⇒ ⇒ ⇒ **实体进 identity map**；
- `app/services/deliverable_service.py` 的
  `if deliverable.sign_status != DeliverableSignStatus.PENDING:` 读的
  **就是那个 identity-map 里的对象** ⇒ ⇒ ⇒ **从不重查**；
- ⚠️ **`Deliverable` 行从来不被加锁** ⇒ ⇒ ⇒ **这条闸与它守护的写之间没有原子性**
  ⇒ ⇒ ⇒ 并发下另一个事务把单推成 `APPROVED` / 退回成 `DRAFT`，
  本请求**仍**按旧的 `PENDING` 放行 ⇒ ⇒ ⇒ ⇒ **在已被退回的交付物上继续签署**。

**动手前先量死锁面**（本条要求「先量」⇒ 实测）：

| 加锁点 | 锁的行 |
|---|---|
| `stream_service.py:111` | `Stream` |
| `numbering_service.py:55` | `DocNoSequence` |
| `deliverable_service.py` | `DeliverableVersion` |
| `records_actions.py:161` | 记录型当前行 |

⇒ **今天没有任何路径锁 `Deliverable` 行** ⇒ ⇒ ⇒ 本次新增的是**新边**，
不是反转既有边 ⇒ ⇒ ⇒ **无环**。
⇒ `cancel_change_notice` 的写只会在 flush 时**等** D 的锁（D 无反向需求方）⇒ 方向一致。

**本批做了什么**：

- ① 新增 `build_deliverable_for_update_stmt(deliverable_id)`
  （走共用核心 `app/db/locking.py::apply_row_lock` ⇒ `FOR UPDATE` + `populate_existing=True`）
  ⇒ `sign_step` 用**持锁读**替换 `get_or_404` ⇒ ⇒ ⇒ 闸读**锁定后**的行 ⇒ 闸与写**原子**；
- ② **锁序**：**Deliverable → DeliverableVersion → 记录行**（父先子先）；
- ③ ⚠️ **只重读不锁是不够的**：`cancel_change_notice` 写 `sign_status=OBSOLETE`
  **不取任何锁** ⇒ ⇒ ⇒ 「重读」与「写」之间仍有窗口 ⇒ ⇒ ⇒ 必须**持锁读**；
- ④ 错误码**全部不变**（`DELIVERABLE_NOT_FOUND` / `SIGN_STEP_NOT_FOUND` /
  `SIGN_STEP_NOT_IN_APPROVAL`）⇒ ⇒ ⇒ **零 API 契约变更**。

**测试**：

- 默认车道 `tests/services/test_deliverable_sign_step_lock.py` **+6 例**：
  方言级 `FOR UPDATE` · **单独**断言 `populate_existing`（C-1）·
  接线 spy（**消费方模块自己的**绑定名 · bug-2131）·
  **陈旧读行为守卫**（同 session 预读 + 另一事务改库 ⇒ 必须 409 `SIGN_STEP_NOT_IN_APPROVAL`）·
  归属版本 ⇒ 404 且**不产生任何写入**；
- **PG 车道**新文件 `tests/services/test_deliverable_sign_step_pg.py`（真库 · 隔离 schema ·
  三个交付物各管一件事 ⇒ 检查互不干扰）⇒ 四条判据：
  `BLOCKED` / `SECOND_SIGNER` / `SIGS` / `FOREIGN_VERSION`。

⚠️ **两条棘轮都做了变异自证**（2026-12-07 实测）：

1. **去掉 D 行的锁** ⇒ PG 用例**红**（`SECOND_SIGNER` 从 `SIGN_STEP_NOT_IN_APPROVAL:409`
   变成 `SIGN_STEP_OUT_OF_ORDER:409`）⇒ ⇒ ⇒ **「被挡住」这个判据本身是假闸门**
   ⇒ ⇒ ⇒ 必须额外断言「waiter 在被挡住之前**还没碰过版本行**」
   （读 `pg_locks` ⇒ 修复前 `deliverable_versions` 已在锁表里 ⇒ 断言红）;
2. **去掉版本语句里的 `deliverable_id` 谓词** ⇒ PG 用例**红**（`FOREIGN_VERSION` 判据）。

⚠️ **本条关闭后的残留**：

① `cancel_change_notice` / `issue` / `create_version_row` 写 `sign_status` **仍不取 D 锁**
⇒ ⇒ ⇒ 它们靠 flush 时的行锁与 `sign_step` 串行 ⇒ ⇒ ⇒ 能防「签已作废的单」，
但防不住「先取消后又被 issue 成 PENDING 而签署者读到 PENDING」这种**交错**
⇒ ⇒ ⇒ 登记 **TODO-248**；
② `issue()` 把 `sign_status` 置 PENDING **不锁 D** ⇒ 两个并发 `issue` 可能互相覆盖
⇒ ⇒ ⇒ 登记 **TODO-249**；
③ 锁序 **D → V → 记录行** 目前**只在本仓成立** ⇒ ⇒ ⇒ 没有文档/ADR 记录这条
⇒ ⇒ ⇒ 只在代码 docstring + `cerebrum.md` 写一句（⇒ TODO-250）。

## TODO-233: `sign_step` **先锁后查归属** ⇒ 与「访问检查早于加锁」相悖 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D）

**原证据**（2026-12-06 · TODO-119 收口时实测）：

- `app/services/deliverable_service.py::sign_step` ⇒ 先
  `SELECT ... FOR UPDATE` 锁 `DeliverableVersion` ⇒ ⇒ ⇒ **之后**才判
  `version.deliverable_id != deliverable_id` ⇒ ⇒ ⇒ ⇒ 归属检查落在**锁窗口内**；
- ⇒ ⇒ ⇒ 与 `app/services/stream_batch_service.py:258` 修过的那个问题
  （「锁序侧信道」+ 守卫查询落在锁窗口内）**同形**。

⇒ ⇒ ⇒ 与 `TODO-230` 是**同一处**的两面 ⇒ ⇒ ⇒ ⇒ **同批**裁决。

**本批做了什么**：

- ① `build_version_for_update_stmt(version_id, deliverable_id)` 的 WHERE
  **同时**含 `version_id` 与 `deliverable_id` ⇒ ⇒ ⇒ 归属校验**结构上不可能**
  落在锁窗口**之后**；
- ② ⇒ ⇒ ⇒ 不属主的版本行**根本不会被锁**（PG 只锁通过 WHERE 的行）
  ⇒ ⇒ ⇒ 未授权者无法靠「拿别人的 `version_id`」把别人的行锁住 ⇒ ⇒ ⇒ **侧信道关闭**；
- ③ 断言三层：编译后 SQL **同时**含两个条件 · **行为**（外属版本 ⇒ 404
  `SIGN_STEP_NOT_FOUND` 且**不产生任何写入**）· **PG 车道**（连接 A 锁 B 的版本行 ⇒
  连接 B 用 (D_C, V_B) 签 ⇒ **不阻塞** ⇒ 立刻 404）。

⚠️ **变异自证**：删掉 `deliverable_id` 谓词 ⇒ PG 用例**红**。

## TODO-248: `cancel_change_notice` / `issue` / `create_version_row` 写 `sign_status` **不取 D 锁** ⇒ ⇒ ⇒ 与 `sign_step` 的 D 锁之间仍有**交错窗口** ✅ 已闭（2026-12-07 · 批 E · 与 TODO-249 同批）

**原证据**（2026-12-07 · 批 D 实测）：

- 批 D 给 `sign_step` 的**闸**加了 `deliverables` 行锁（`build_deliverable_for_update_stmt`）
  ⇒ ⇒ ⇒ 闸与它守护的写**原子**了；
- ⚠️ 但**写 `sign_status` 的那几条路径**（`cancel_change_notice` 写 `OBSOLETE` ·
  `issue` 写 `PENDING` · `create_version_row`）**都不取 D 锁**
  ⇒ ⇒ ⇒ 它们靠 **flush 时**的行锁与 `sign_step` 串行；
- ⇒ ⇒ ⇒ 能防「**签一张已作废的单**」（`sign_step` 持 D 锁 ⇒ 作废方要等），
  但防不住「**先取消 ⇒ 后被 `issue` 成 PENDING ⇒ 签署者读到 PENDING**」这种**交错**
  ⇒ ⇒ ⇒ 窗口极窄（取消与 issue 都是低频人工动作）⇒ ⇒ ⇒ 本批**不扩**。

**原建议**：① 让 `cancel_change_notice` 也走 `build_deliverable_for_update_stmt`
⇒ ⇒ ⇒ 「作废」与「签署」严格互斥；② 或在 `issue` 侧加「只允许 DRAFT → PENDING」
的条件更新（`UPDATE ... WHERE sign_status = 'DRAFT'`）⇒ ⇒ ⇒ 幂等且无窗口。

**本批做了什么**（2026-12-07 · 批 E）：

- ① **先量写点**（全仓穷举）⇒ `sign_status` 只有 **3 个赋值点**：
  `sign_step`（批 D 已持 D 锁）· `create_version_row`（写 PENDING）·
  `cancel_change_notice`（写 OBSOLETE）⇒ ⇒ ⇒ 真正缺锁的是**两条**：
  `issue`（⇒ TODO-249）与 `cancel_change_notice`（本条）；
  `create_version_row` 的两个调用方一个持锁、一个写**本事务新建**的行 ⇒ ⇒ ⇒ 无交错；
- ② `cancel_change_notice` 在**探针之后、写入之前**按 id **加锁读** `deliverables` 行
  （`build_deliverable_for_update_stmt` ⇒ `FOR UPDATE` + `populate_existing=True`
  ⇒ ⇒ ⇒ 不被 identity map 里的旧副本遮蔽）⇒ ⇒ ⇒ **锁后重判**状态
  ⇒ 不在 DRAFT/PENDING ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**
  ⇒ ⇒ ⇒ 「作废」与「签署」**严格互斥**（谁后到谁看到对方的结果）
  ⇒ ⇒ ⇒ **APPROVED 不再被覆盖成 OBSOLETE**；
- ③ ⚠️ **409 这个码此前只在 docstring 里承诺过、从未被 raise 过** ⇒ ⇒ ⇒ 本批让它成真
  ⇒ ⇒ ⇒ **契约零变化**（404 探针口径不变 · 409 已由 `WORKFLOW_ERRORS` 声明）；
- ④ **架构棘轮** `tests/architecture/test_deliverable_sign_status_writes.py`：
  R1 写点集合 · R2 三个持锁函数 · R3 `create_version_row` 的调用方只有两个
  ⇒ ⇒ ⇒ 「写 `sign_status` 的路径要么持 D 锁，要么写本事务新建的行」由**结构**保证；
- ⑤ **PG 车道**新文件 `tests/services/test_deliverable_sign_status_lock_pg.py`
  （真 PG · 隔离 schema · 两个连接）⇒ 并发作废只有一个成功 + **竞态下 APPROVED 不被覆盖**；
- ⑥ **变异自证**（2026-12-07 实测）：去掉锁后重判 ⇒ 默认车道红 + **PG 车道红**
  （实测 `RACE: VOIDED` / `RACE_FINAL: OBSOLETE` ⇒ ⇒ ⇒ **APPROVED 确实被覆盖**）。

⚠️ **本条关闭后的残留**：

① 「探针路径仍 404 / 竞态路径 409」口径**不统一** ⇒ ⇒ ⇒ **只登记不统一**
（计划 §六·5）；
② `issue` 把 **APPROVED** 降回 PENDING ⇒ ⇒ ⇒ 登记 **TODO-252**；
③ `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ 登记 **TODO-253**；
④ `deliverable_versions` 无 `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ 登记 **TODO-254**；
⑤ 锁序要不要落 ADR ⇒ ⇒ ⇒ **TODO-250**（待用户裁决）。

## TODO-249: `issue()` 把 `sign_status` 置 PENDING **不锁 D** ⇒ ⇒ ⇒ 两个并发 `issue` 可能互相覆盖 ✅ 已闭（2026-12-07 · 批 E · 与 TODO-248 同批）

**原证据**（2026-12-07 · 批 D 实测）：

- `issue()`（`deliverable_service.py`）把交付物置为 `PENDING`（待签）时**不取 D 锁**
  ⇒ ⇒ ⇒ 两个并发 `issue` 各自按自己的快照写回 ⇒ ⇒ ⇒ **后者覆盖前者**；
- ⚠️ 与 `TODO-231`（`next_value` 锁不存在的行 ⇒ 撞唯一约束 ⇒ 500）**同族**：
  都是「**该锁的行没锁**」；
- ⇒ ⇒ ⇒ 影响面比 TODO-230 小（`issue` 是低频人工动作，且覆盖的是**同一目标状态**
  ⇒ 多数交错**幂等**）⇒ ⇒ ⇒ 本批**不扩**。

**原建议**：① `issue` 也走 `build_deliverable_for_update_stmt`；
② 或用条件更新 `UPDATE ... WHERE sign_status <> 'PENDING'`（幂等 + 无窗口）。

**本批做了什么**（2026-12-07 · 批 E）：

- ① `issue` 的 `get_or_404`（`db.get` ⇒ 放进 identity map 的副本**从不被重查**）
  ⇒ 换成 `build_deliverable_for_update_stmt`（`FOR UPDATE` + `populate_existing=True`）
  ⇒ ⇒ ⇒ 幂等探针 / `_next_rev` / `sign_status = PENDING` 三处在**同一个锁窗口**内
  ⇒ ⇒ ⇒ 第二个 `issue` 要等第一个提交 ⇒ ⇒ ⇒ 醒来后**重读**到已提交的版本行
  ⇒ ⇒ ⇒ 幂等闸命中 ⇒ ⇒ ⇒ **409 `DELIVERABLE_ALREADY_ISSUED`**
  （而不是产出第二个**同 rev** 的版本）；
- ② **错误码与文案与原 `get_or_404` 逐字相同** ⇒ ⇒ ⇒ **零 API 契约变更**；
- ③ **锁序 D → Seq**（取号走 `NumberingService.next_value` 的行锁）⇒ ⇒ ⇒ 父先子先
  ⇒ ⇒ ⇒ 全仓**没有**「先取号再锁已存在交付物」的路径（`create_change_notice` 在取号后
  只 **INSERT 新行**）⇒ ⇒ ⇒ **不成环**；
- ④ `create_version_row` **不加锁**（它是 `create_change_notice` 的公共件
  ⇒ 加锁会把**本事务新建**的行刷新掉）⇒ ⇒ ⇒ 它的安全性改由**棘轮 R3** 钉住
  （调用方只有 `issue`（持锁）与 `create_change_notice`（写新行））；
- ⑤ **PG 车道**（真并发两个 `issue`）⇒ 实测**只有一个成功** + **只产出一行版本**；
- ⑥ **变异自证**（2026-12-07 实测）：去掉 D 锁 ⇒ 默认车道红 + **PG 车道红**
  （实测 `ISSUE_RESULTS: OK:1,OK:2` ⇒ ⇒ ⇒ **两个并发 `issue` 都成功**）。

⚠️ **本条关闭后的残留**：`issue` 的**前置闸缺失**（APPROVED → PENDING）
⇒ ⇒ ⇒ 登记 **TODO-252**（**不是竞态**，是单请求内的逻辑洞 ⇒ ⇒ ⇒ 本批不修）。

## TODO-250: 锁序 **D → V → 记录行** 只在本仓成立 ⇒ ⇒ ⇒ **没有 ADR/文档**记录 ⇒ ⇒ ⇒ 未来新增加锁点可能成环 ✅ 已闭（2026-12-07 · 批 F · 用户裁决「落 ADR」）


**证据**（2026-12-07 · 批 D 实测）：
- 批 D 引入**第 5 个**加锁点（`deliverables` 行）⇒ ⇒ ⇒ 确立锁序
  **Deliverable → DeliverableVersion → 记录行**（父先子先）；
- ⚠️ 这条顺序**只写在代码 docstring + `cerebrum.md`** 里 ⇒ ⇒ ⇒
  **没有 ADR、没有 `docs/architecture/` 的锁序约定** ⇒ ⇒ ⇒
  将来谁在别处加第 6 个锁点，**没人告诉他要遵守这条** ⇒ ⇒ ⇒ 可能**成环**；
- ⇒ ⇒ ⇒ 本批**只写一句 docstring**（裁决：不新建 ADR）⇒ ⇒ ⇒ 登记本条。

**建议**：① 新建一条 ADR（或 `docs/architecture/lock-order.md`）记录
**全仓加锁点清单 + 顺序 + 「新增加锁点必须遵守」的规矩**；
② 或把「加锁点清单」做成**可测的棘轮**（AST 扫 `apply_row_lock` 的调用点 ⇒
断言它们的锁序与清单一致）⇒ ⇒ ⇒ 顺序被改 ⇒ 测试红。

### 本批做了什么（2026-12-07 · 批 F）

**用户裁决（2026-12-07）**：① 锁序**落 ADR**；② 「已关闭」与「竞态窗口」的报错口径**统一成 409**。

① **新建 ADR-0053**（`docs/adr/0053-deliverable-row-lock-order.md`）⇒ ⇒ ⇒ 四条决策：
   - **D1 锁序 = 父先子先**：`Deliverable → DeliverableVersion → 记录当前行`；`Deliverable → DocNoSequence`（取号）
     ⇒ ⇒ ⇒ 含**无环的证明义务**（新增加锁点必须列出新增的边并证明无环）；
   - **D2 铁律 C-1**：`with_for_update()` 必须同时带 `populate_existing=True` ⇒ 唯一合法入口 `app/db/locking.py::apply_row_lock`
     ⇒ ⇒ ⇒ 强制手段 = 架构棘轮 `test_no_hand_rolled_for_update.py`；
   - **D3 「探针 → 判 → 写同一行」**：判据行必须**自己**被锁 + **锁后重判**
     ⇒ ⇒ ⇒ 只加锁不重判 = 白锁 · 只重读不加锁 = 窗口还在；**共享写者不得内部加锁**；
   - **D4 写点集合必须显式登记**（AST 棘轮 R1/R2/R3）。
② **口径统一成 409**（用户裁决）⇒ ⇒ ⇒ `cancel_change_notice` 探针说「没有开着的单」时：
   - 有单但**已关闭**（APPROVED / OBSOLETE）⇒ ⇒ ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**
     （新增 `_find_closed_notice_for_record` ⇒ **只做诊断、不写** ⇒ 无交错风险）；
   - **从来没有**单 ⇒ ⇒ ⇒ 仍 **404 `CHANGE_NOTICE_NOT_FOUND`**（真·不存在 ⇒ 不砍）。
   ⇒ ⇒ ⇒ **契约零变化**（两个码都已注册 ⇒ OpenAPI schema 不变 ⇒ 不滚 baseline）。
③ **前端 mock 跟随**（`src/mocks/changeNotices.ts`）⇒ 新增 `closedNotices` 表 ⇒ 已作废的单再 cancel 返 **409**
   ⇒ 新单**取代**旧单时清标记 ⇒ ⇒ ⇒ 与后端「只认当前开着的单」同形。
④ **测试**：后端 **+4 例**（404 从来没有 · 409 已关闭（APPROVED/OBSOLETE 两参）· 409 且**状态不变** ·
   **旧单已关闭 + 新单开着 ⇒ 仍能作废新单**）· 前端 **+3 例**（RF-1/2/3）
   ⇒ ⇒ ⇒ **变异自证**：后端把 409 改回 404 ⇒ 2 例红 · 前端把 409 码改错 ⇒ RF-1 红 ⇒ 还原后全绿。

⚠️ **本条关闭后的残留**：
- **TODO-253** 🟡 `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ **ADR-0053 明写「本 ADR 不宣称该路径已合规」**；
- **TODO-254** 🟡 `deliverable_versions` 无 `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ DB 层无兜底；
- **ADR ↔ 棘轮可能漂移** ⇒ ⇒ ⇒ ADR 里明写「**先改棘轮（让它红）⇒ 再改实现 ⇒ 最后更新 ADR**」；
- **队列消费者 / 定时任务持锁** ⇒ ⇒ ⇒ 必须**修订 ADR-0053**（本文只覆盖同步请求内的事务）。

### ✅ TODO-254: `deliverable_versions` **没有** `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ DB 层无兜底（2026-12-07 · 批 G）

**原条目（逐字保留 · 批 E 写）**：

### TODO-254: `deliverable_versions` **没有** `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ DB 层无兜底 🟡

**证据**（2026-12-07 · 批 E 实测）：
- `DeliverableVersion` 的唯一约束只有主键 `version_id` ⇒ ⇒ ⇒ **没有**
  `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ 若应用层锁失效（漏取锁 / 新增写路径）
  ⇒ ⇒ ⇒ **同 rev 的两行版本**能落库 ⇒ ⇒ ⇒ 快照 / 签署按 rev 取行 ⇒ ⇒ ⇒ 取到哪行不确定；
- ⚠️ 批 E 用**架构棘轮**（`tests/architecture/test_deliverable_sign_status_writes.py`）
  把「写 `sign_status` 的路径」钉死 ⇒ ⇒ ⇒ **应用层**不再漏 ⇒ ⇒ ⇒ 但**DB 层**仍无兜底
  ⇒ ⇒ ⇒ 登记。

**建议**：加迁移 `uq_deliverable_versions_deliverable_id_rev`（⚠️ **先查现有数据**
有没有重复 ⇒ ⇒ ⇒ 有 ⇒ 先清再约束）。

### 本批做了什么（2026-12-07 · 批 G）

⚠️ **条目的前提被实测推翻** ⇒ ⇒ ⇒ 「整串 `(deliverable_id, rev)` 唯一」**会误伤合法业务**
⇒ ⇒ ⇒ 落成**部分唯一索引**（只约束**数字 rev**）：

| 判据 | 实测 / 依据 |
|---|---|
| **用户裁决**（2026-12-07）| 「同一交付物内字母 rev **不重复不完全成立**，可以出现 A1、A2 等」⇒ ⇒ ⇒ 字母版可重复 ⇒ ⇒ ⇒ 整串约束会误伤 |
| **外部标准** REF-STD-0038（Reference Organization《Revision Sequence Standard》· **仓库首次引用**）| ①「Alpha revisions … for development and **numerical revisions for finalized versions**」+ as-built 的 rev 是「**One numerical rev higher than last**」⇒ ⇒ ⇒ 数字 rev 唯一是**标准自己的不变量** ②「At Rev 0 … revisions A, B, C are **deleted from the revision history**」⇒ ⇒ ⇒ 删掉 A 后**可以再发一个新 A** ⇒ ⇒ ⇒ 字母版允许重复 ⇒ ⇒ ⇒ **绝不能**整串约束 |
| 谓词形状 | **整串**纯数字（`^[0-9]+$`）⇒ ⇒ ⇒ **不能用 `^[0-9]`**（否则复合 rev `0A` / `AR` 的**重复**被误拒 ⇒ ⇒ ⇒ 误伤标准合法业务）|
| 写点 | `DeliverableVersion(` 在 `app/` 里**只有 1 处**（`create_version_row`）· 调用方**只有 2 个**（`issue` 持 D 锁 · `create_change_notice` 写本事务新建行）⇒ ⇒ ⇒ 加约束不会误伤 |
| 存量 | `pcs` / `pcs_test`@:5433 / `pcs_pgtest`@:5433 **各 0 行** ⇒ ⇒ ⇒ 升级路径不会撞「查重失败」分支 |

**落地**：
1. 迁移 `alembic/versions/p10_010_deliverable_versions_numeric_rev_unique.py`
   （`revision = p10_010` · `down_revision = p10_009`）⇒ **先查重 → 响亮失败**
   （`RAISE EXCEPTION` · 照抄 p9_008 ⇒ **不许静默删业务数据**）⇒ 再
   `CREATE UNIQUE INDEX IF NOT EXISTS uq_deliverable_versions_numeric_rev
   ON deliverable_versions (deliverable_id, rev) WHERE rev ~ '^[0-9]+$'`；
2. ORM **同批**改（`app/models/deliverable.py` ⇒ 漂移盲区 bug-137）⇒ ⚠️
   **必须同时给 `sqlite_where`**（照抄 `app/models/report.py` 的教训：只写
   `postgresql_where` ⇒ SQLite 上生成**无谓词**索引 ⇒ 单测库比真库**严** ⇒
   「测试红、生产绿」假故障）⇒ SQLite 谓词 `rev <> '' AND rev NOT GLOB '*[^0-9]*'`
   （⚠️ 不能用 `GLOB '[0-9]*'` ⇒ 那会把 `1abc` 也当成数字版 ⇒ 与 PG 不等价）；
3. 三库 `alembic upgrade head` + **`alembic check` 各独立进程 RC=0**（退出码 255 不是 1）
   + **直查库**确认 revision = `p10_010` 且索引带谓词存在；
4. 测试 **+16 例**：`tests/alembic/test_p10_010_numeric_rev_unique.py`（11 · ORM/迁移一致性）
   + `tests/services/test_deliverable_versions_numeric_rev_unique.py`（4 · 运行时）
   + `tests/services/test_deliverable_versions_numeric_rev_unique_pg.py`（1 · **真 PG**）⇒
   **变异自证**：去 `sqlite_where` ⇒ RF-2 红；谓词放宽成 `^[0-9]` ⇒ RF-4 红；
   ⚠️ **真 PG 车道那条为什么必须有**：SQLite 的 `GLOB` 谓词**只是** PG 那个正则
   `rev ~ '^[0-9]+$'` 的**近似** ⇒ ⇒ ⇒ 「SQLite 上绿」**证明不了**「PG 上绿」
   ⇒ ⇒ ⇒ 真 PG 上验三件只有真库能验的事：数字 rev 重复**被拒** · 字母 / 复合 /
   跨交付物**放行** · **两个连接并发**插同一个 `(deliverable_id, rev)`
   ⇒ **恰好一个成功**（这正是 `_next_rev`「先查后写」挡不住的窗口）
   ⇒ 另**直查 `pg_indexes`** 验索引**带谓词存在**（不信 ORM 的声明）；
5. **契约零变化** ⇒ 不滚 `openapi-baseline.json`；ORM 变了 ⇒ **滚** `schema_compact_orm.md`。

### 残余（已登记）

- **TODO-255** PCS **无字母版**（A/B/C）产出者 ⇒ REF-STD-0038 的「开发阶段」未建模
- **TODO-256** PCS **无「X = Issued for Void / Cancellation」**版本产出
- **TODO-257** REF-STD-0038 **全文**与 PCS 的差距未系统对齐（签署矩阵 / Rev 0 删历史 / 复核人角色）
- **DB 兜底真被触发时 `issue` 会 500**（IntegrityError 未映射）⇒ ⇒ ⇒ 当前 D 锁
  已挡住并发 issue ⇒ ⇒ ⇒ 真实并发撞不上 ⇒ ⇒ ⇒ **本批不加 catch**（不可达路径不防御）
- **ADR-0053 ↔ 棘轮的漂移风险**（批 F 登记）⇒ 本批的新索引**不在** ADR-0053 的
  锁序范围内（它是**唯一约束**，不是行锁）⇒ ⇒ ⇒ 两套机制互不干涉

## TODO-252: `issue()` 可把 **APPROVED** 的交付物**降回 PENDING**（换 `version_purpose` 即绕过幂等闸）✅ 已闭（2026-12-07 · 批 H）

**原条目（逐字保留 · 批 E 写）**：

### TODO-252: `issue()` 可把 **APPROVED** 的交付物**降回 PENDING**（换 `version_purpose` 即绕过幂等闸）🟡

**证据**（2026-12-07 · 批 E 实测）：
- `issue()` 的幂等闸只问「**有没有**同 `version_purpose` 的版本」⇒ ⇒ ⇒ 换一个
  `version_purpose`（`ISSUED_FOR_CONSTRUCTION` → `AS_BUILT`）⇒ ⇒ ⇒ 闸**不命中**
  ⇒ ⇒ ⇒ 而 `create_version_row` **无条件**把 `sign_status` 写成 `PENDING`
  ⇒ ⇒ ⇒ **已批准的交付物被降回「签署中」**（记录早已被 `close_on_approved` 关成
  CHECKED ⇒ ⇒ ⇒ 单与记录对不上）；
- ⚠️ 批 E 只给它加了 **D 锁** ⇒ ⇒ ⇒ 锁让「**交错**」消失，但**挡不住这个次序错误**
  （这不是竞态，是**单请求内的逻辑洞**）⇒ ⇒ ⇒ **本批不修**（修它 = 改行为 ⇒ 另批）。

**建议**：① `issue` 的前置闸加一条「`sign_status ∈ {DRAFT, PENDING}`」（APPROVED 拒绝）
⇒ ⇒ ⇒ 或 ② `create_version_row` 的 `sign_status` 改成**条件写**（只在 DRAFT 时置 PENDING）。

### 本批做了什么（2026-12-07 · 批 H）

⚠️ **条目的两条建议本批只取第一条的一部分** ⇒ ⇒ ⇒ 理由：建议②（条件写 PENDING）
会**顺带**改掉 `PENDING → 签另一 purpose` 这条**合法**路径 ⇒ ⇒ ⇒ 建议②**过宽**。

① **闸放在幂等探针之后**（`app/services/deliverable_service.py`）⇒ ⇒ ⇒
   - 同 `version_purpose` 的重复请求 ⇒ ⇒ ⇒ **仍然**命中幂等闸 ⇒ ⇒ ⇒ 仍返**原码**
     `DELIVERABLE_ALREADY_ISSUED` ⇒ ⇒ ⇒ **契约零变化**；
   - ⚠️ **这个位置是刻意的** ⇒ ⇒ ⇒ 放在探针**之前**会把「同 purpose 重复请求」的
     错误码从 `DELIVERABLE_ALREADY_ISSUED` 改成 `DELIVERABLE_NOT_REISSUABLE`
     ⇒ ⇒ ⇒ 那就是**破坏契约**（既有前端按原码分支）。
② **只拦终态**（`APPROVED` / `OBSOLETE` ⇒ **409** `DELIVERABLE_NOT_REISSUABLE`）
   ⇒ ⇒ ⇒ `DRAFT` 仍可签发 · `PENDING` **仍可换 purpose 再签发**（rev 递增 · 既有
   `test_second_purpose_gets_rev_two` 不变）· 退回 `DRAFT` 后**仍可再签发**
   ⇒ ⇒ ⇒ **闸不许过拦**。
③ **契约零变化**（`DELIVERABLE_NOT_REISSUABLE` 已在 `WORKFLOW_ERRORS` 声明 ⇒
   OpenAPI schema 不变 ⇒ 不滚 `openapi-baseline.json`）。
④ 测试 **+8 例**（`tests/services/test_deliverable_reissue_state_gate.py`）：
   - 终态拒绝（`APPROVED` / `OBSOLETE` × **换 purpose** ⇒ ⇒ ⇒ 幂等闸**不命中**
     ⇒ ⇒ ⇒ **只有状态闸能拦住** ⇒ ⇒ ⇒ 这是本条的关键鉴别力）；
   - 拒绝**不留痕**（无版本行 · `sign_status` 不变 · `current_rev` 仍 `"0"`）；
   - 同 purpose 仍返**原码**（⇒ ⇒ ⇒ 证明闸在探针**之后**）；
   - `DRAFT` / `PENDING` / 退回 `DRAFT` 三条**正向对照**（闸不许过拦）。
   ⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ **4 例红** · 闸挪到探针**之前** ⇒ 「原码」例红。

⚠️ **本批的取舍（未回避，写进条目）**：拦下「已批准后换 purpose 再签发」
⇒ ⇒ ⇒ 想重发就得**重开被绑定的记录**（`CHECKED` → `CHANGED`）
⇒ ⇒ ⇒ PCS **没有**这个机制 ⇒ ⇒ ⇒ 登记 **TODO-258**（产品裁决）。

### 残余（已登记）

- **TODO-258** 「已批准的交付物要重发一版」⇒ ⇒ ⇒ 需先**重开被绑定的记录**
  ⇒ ⇒ ⇒ 机制**不存在** ⇒ ⇒ ⇒ 产品裁决（做不做 / 怎么做）。
- **DB 兜底**（批 G 的部分唯一索引）**不覆盖**这条 ⇒ ⇒ ⇒ 它拦的是**同 rev**，
  本条拦的是**状态**。

## TODO-253: `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ 记录状态闸读陈旧行 ⇒ ⇒ ⇒ 可能复活已作废的记录 ✅ 已闭（2026-12-07 · 批 H）

**原条目（逐字保留 · 批 E 写）**：

### TODO-253: `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ 记录状态闸读陈旧行 ⇒ ⇒ ⇒ 可能复活已作废的记录 🟡

**证据**（2026-12-07 · 批 E 实测）：
- 批 E 把「作废」与「签署」在**交付物行**上互斥了（`cancel_change_notice` 持 D 锁）
  ⇒ ⇒ ⇒ 但 `sign_step` 批准后走 `close_on_approved` 去**关记录** ⇒ ⇒ ⇒ 那一段
  **读记录行不加锁** ⇒ ⇒ ⇒ 与别的路径对同一记录的状态写**没有互斥**；
- ⇒ ⇒ ⇒ 批 E 的锁序只覆盖 **D → V → 记录行** 里的 **D/V** ⇒ ⇒ ⇒ 记录行那一步
  仍是**读陈旧行**（identity map · bug-2122 的 C-1 形态）⇒ ⇒ ⇒ 登记。

**建议**：给 `close_on_approved` 的记录读也走**持锁读**（`records_actions` 里**已有**
记录行的加锁点 ⇒ ⇒ ⇒ 复用）⇒ ⇒ ⇒ 并把锁序补成 **D → V → 记录行** 的完整链。

### 本批做了什么（2026-12-07 · 批 H）

① ⚠️ **成因不是竞态** ⇒ ⇒ ⇒ 是 `db.get(model, id)` 命中 **identity map** 里
   已有实例 ⇒ ⇒ ⇒ **返回那份旧副本、从不重查** ⇒ ⇒ ⇒ 并发下另一个事务已把记录
   作废（`OBSOLETE`），本处仍按旧值判 `CHANGED` ⇒ ⇒ ⇒ **无条件写 `CHECKED`**
   ⇒ ⇒ ⇒ **复活一条已作废的记录**。
   ⇒ ⇒ ⇒ ⇒ ⇒ **只加锁不重读 = 白锁** ⇒ ⇒ ⇒ 必须 `populate_existing=True`
   （绕过 identity map ⇒ 醒来后**重读**）⇒ ⇒ ⇒ 即 ADR-0053 的 **D2 铁律 C-1**。
② **共用核心**：`app/db/locking.py::build_record_for_update_stmt(model, record_id)`
   （零 `app.*` import ⇒ **不新增分层边** · `app/db` 不在 `LAYERS` 里）
   ⇒ ⇒ ⇒ `change_notice_service.close_on_approved` 与
   `records_actions._locked_select` **共用同一句** ⇒ ⇒ ⇒ 不再各写各的。
③ ⚠️ **绑定定序**：逐条加锁读 ⇒ ⇒ ⇒ 两条变更单若绑的是**同一批记录**、而绑定行
   的顺序**不同** ⇒ ⇒ ⇒ 两边各持一半锁 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**
   ⇒ ⇒ ⇒ 锁序必须**全局确定** ⇒ ⇒ ⇒ 按 `(record_type, str(record_id))` 排序。
④ **ADR-0053 已更新**（`docs/adr/0053-deliverable-row-lock-order.md`）：
   - **D1** 锁序补上 `Deliverable → DeliverableVersion → 记录当前行` ⇒ ⇒ ⇒
     并补上**无环的证明表**（记录行**没有**任何出边 ⇒ ⇒ ⇒ 它是**叶子**
     ⇒ ⇒ ⇒ 任何路径都绕不回它 ⇒ ⇒ ⇒ **无环**）；
   - 「后果与限制」里那条 ~~「`close_on_approved` 读记录行不加锁」~~ **划掉**
     ⇒ ⇒ ⇒ 改为「**批 H 已收口** ⇒ 本 ADR **宣称该路径已合规**（形状 = D3）」
     ⇒ ⇒ ⇒ 并写明「⚠️ **本路径不许引入「先锁记录行再锁 D」的写法**」
     ⇒ ⇒ ⇒ **记录行必须保持叶子**；
   - **证据表**加两行：`bug-2298`（TODO-252）· `bug-2299`（TODO-253）。
⑤ 测试 **+4 例**（`tests/services/test_close_on_approved_record_lock.py`）：
   - **接线** spy（打在**消费方模块自己的**绑定名上 · bug-2131 ⇒ 打在
     `app.db.locking` 上是**恒绿**）；
   - **陈旧读守卫**（预读进 identity map + 另一事务 bulk update 改库 ⇒ ⇒ ⇒
     ORM 手里仍是旧的 ⇒ ⇒ ⇒ 闸必须 **409** `CHANGE_NOTICE_RECORD_BAD_STATE`
     ⇒ ⇒ ⇒ 且**最要紧的一条**：记录**不许**被写成 `CHECKED`）
     ⇒ ⚠️ **不需要真并发**（成因是 identity map ⇒ 与方言无关 ⇒ 默认车道就能跑）；
   - **定序**（故意让**插入序 ≠ 排序序**：`uuid.UUID(int=10)` 与 `uuid.UUID(int=2)`
     ⇒ ⇒ ⇒ 否则本用例恒绿）；
   - **正向对照**（`CHANGED` ⇒ 照常关成 `CHECKED` ⇒ 闸不许过拦）。
   ⇒ ⇒ ⇒ **变异自证**：退回 `db.get` ⇒ **3 例红** · 去 `sorted()` ⇒ 定序例红 ·
   去 `populate_existing` ⇒ 陈旧读例红。
⑥ **契约零变化**（错误码与状态码都是**既有**的 `CHANGE_NOTICE_RECORD_BAD_STATE` / 409）。

### 残余（已登记）

- **队列消费者 / 定时任务持锁** ⇒ ⇒ ⇒ 必须**修订 ADR-0053**（批 F 已登记，未变）。
- **ADR ↔ 棘轮会漂移** ⇒ ⇒ ⇒ 改锁点时**先改棘轮**（让它红）⇒ 再改实现 ⇒ 最后更新 ADR。

## TODO-251: PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **无接收超时** ⇒ ⇒ ⇒ Redis 抖动 ⇒ ⇒ ⇒ **整条车道挂死** ✅ 已闭（2026-12-07 · 批 H）

**原条目（逐字保留 · 批 D 写）**

### TODO-251: PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **无接收超时** ⇒ ⇒ ⇒ Redis 抖动 ⇒ ⇒ ⇒ **整条车道挂死** 🟡

**证据**（2026-12-07 · 批 D 实测）：
- `tests/api/v1/test_ws_notifications.py::test_ws_delivers_notification_published_by_another_worker`
  ⇒ ⇒ ⇒ 用**真 Redis**（`redis://localhost:6379/9`）做跨 worker 的 WebSocket 推送
  ⇒ ⇒ ⇒ 但**接收端没有超时** ⇒ ⇒ ⇒ pub/sub 投递一失败就**永久挂起**；
- ⇒ ⇒ ⇒ 实测：整条 PG 车道**跑了 16 分钟零输出**（`9 passed, 6611 deselected` 后卡住）
  ⇒ ⇒ ⇒ `KeyboardInterrupt` 才打出摘要；
- ⇒ ⇒ ⇒ 手动查 `pg_stat_activity` ⇒ **没有**被阻塞的会话 ⇒ ⇒ ⇒ 不是 DB 锁
  ⇒ ⇒ ⇒ 是**等 Redis 消息**；
- ⚠️ **与本批无关**（该用例与 `sign_step` 毫无关系）⇒ ⇒ ⇒ 但它**能挂死整条车道**
  ⇒ ⇒ ⇒ ⇒ 批末闸门就**跑不完** ⇒ ⇒ ⇒ ⇒ 「车道绿不绿」变成不可判定。

**建议**：① 接收端加超时（`asyncio.wait_for` · 建议 5~10s）⇒ 超时即 fail（不是 skip）；
② 或加 `pytest-timeout` 插件做**全局**兜底（⚠️ 当前**没装** ⇒ 任何挂死都要人工 `kill -INT`）；
③ 顺带清掉 Redis DB 9 的**陈旧状态**（`.wolf/STATUS.md` 已记过一次 ⇒ 复发）。

### 本批做了什么（2026-12-07 · 批 H）

① ⚠️ **实测复现两次**（批 H 夜里**连挂 2 次**：41 线程全在 `futex_do_wait` · CPU 0 ·
`pg_stat_activity` 无阻塞会话 ⇒ ⇒ ⇒ 挂点在**等 Redis 消息**、不在 DB）⇒ ⇒ ⇒
**间歇性** ⇒ ⇒ ⇒ 「一次绿」**证明不了**它不会挂 ⇒ ⇒ ⇒ 批末闸门「跑不完」是**常态风险**。

② **修法 = 接收端有界**（`tests/api/v1/test_ws_notifications.py`）：
新增 `_receive_json_with_timeout()` ⇒ **daemon 线程** + `join(timeout=10s)`
⇒ ⇒ ⇒ 超时即 **fail**（不是 skip ⇒ 不是假绿）。
⚠️ **不用 `ThreadPoolExecutor`** ⇒ 它的线程在解释器退出时会被 join
⇒ ⇒ ⇒ 卡住的接收会让**整个 pytest 进程**也挂死（换了个地方挂而已）。

③ ⚠️ **架构棘轮**（`tests/architecture/test_ws_receive_must_be_bounded.py`）：
`receive_json()` **只许**出现在该 helper 内（AST 扫 `tests/**`）⇒ ⇒ ⇒ 裸调用即红。

④ **行为守卫**（默认车道可跑 · **不需要真 Redis**）：假 ws 永不返回
⇒ ⇒ ⇒ 必须 10s 内**抛错**而不是挂起。

⑤ **车道兜底**（`scripts/pytest_pg.sh`）：加**墙钟超时**
（`PG_LANE_TIMEOUT` 默认 **600s** = 正常一轮 ~70s 的 8 倍）
⇒ ⇒ ⇒ 挂死 = **判红**（RC 124）而不是无限等待
⇒ E2E 车道 `exec` 进它 ⇒ **两条车道都覆盖**。

⑥ ⚠️ **`pytest-timeout` 装不了**（装外部包需用户授权 ⇒ 本批**不装**）
⇒ ⇒ ⇒ 全局兜底改用**仓内**的墙钟超时（零新依赖）。

⑦ **变异自证**：退回裸 `ws.receive_json()` ⇒ 棘轮 **2 例红** ·
去掉超时判定 ⇒ 行为守卫 **1 例红** · `PG_LANE_TIMEOUT=1` ⇒ 车道 **RC=1 判红**（不是挂死）。

⑧ **Redis DB 9 实测干净**（0 keys · 无残留频道）⇒ ⇒ ⇒ 陈旧状态**不是**本次的成因。

### 残余（已登记）

- ⚠️ **墙钟超时是兜底，不是修法** ⇒ 若某天出现**别的**无界等待（不止 ws 接收），
  仍会挂 ⇒ ⇒ ⇒ 建议**下批**评估 `pytest-timeout`（需用户授权安装）。

## TODO-255: **规格已定 · 实现债**：PCS **无字母版**（A/B/C）产出者 ⇒ ⇒ ⇒ SUP-004 §3.1 已有词表，缺的是**产出器** 🟡

**证据**（2026-12-07 · 批 G 实测 + 批 H 复测）：
- `DeliverableService._next_rev` 只产出**纯数字** rev（已有版本最大整数 + 1）
  ⇒ ⇒ ⇒ **全仓没有任何字母版 rev 的产出者** ⇒ ⇒ ⇒ `deliverables.current_rev`
  的列注释写着「A/B/0/1/AS-BUILT/X」，但**实际只可能落到数字**
  ⇒ ⇒ ⇒ 词表与实现**对不上** ⇒ ⇒ ⇒ **批 H 已把列注释改成实际词表**
  （迁移 `p10_011` · ORM + DB 两侧 · 棘轮 `tests/alembic/test_p10_011_current_rev_comment.py`）
  ⇒ ⇒ ⇒ ⚠️ **`alembic check` 不比列注释**（实测 RC 0）⇒ ⇒ ⇒ 只改 ORM 不改 DB
  ⇒ ⇒ ⇒ 两边各说各话 ⇒ ⇒ ⇒ 必须**单独一条迁移**；
- ⚠️ **批 H 实测推翻了「这是产品裁决」的定性**：PCS **自己的规格**
  （`spec/版本与版次管理增补规格说明书.md` · **SUP-004 V1.1** · 2026-08-28 · 已在仓库里）
  §3.1 **已经规定**：`DEVELOPMENT(A,B,C)` / `FORMAL(0,1,2,3)` /
  `FORMAL_WITH_ALPHA_SUFFIX(0A,1A,2A)` / `AS_BUILT` 四段 + `special_suffixes=["R"]`
  ⇒ ⇒ ⇒ **词表是既定的** ⇒ ⇒ ⇒ 缺的是**实现** ⇒ ⇒ ⇒ 本条是**实现债**，不是产品裁决；
- 阶段信息现在由 `version_purpose`（**13 值** · `Literal` · **已实现**）承载
  ⇒ ⇒ ⇒ 与 REF-STD-0038 的「rev 决定阶段」**不是同一个模型**（⇒ ⇒ ⇒ 见 TODO-257）；
- ⚠️ 与批 G 的新约束**直接相关**：`uq_deliverable_versions_numeric_rev` 只拦
  **数字 rev** ⇒ ⇒ ⇒ 将来引入字母版产出器时 ⇒ ⇒ ⇒ 它**不得**产出重复数字 rev
  ⇒ ⇒ ⇒ 且**绝不能**把字母版纳入唯一约束（标准：Rev 0 时 A/B/C 会被删出历史
  ⇒ 删掉 A 之后可以再发一个新 A）⇒ ⇒ ⇒ 与**用户裁决**一致。

**建议**（批 H 已把定性从「产品裁决」改成「实现债 · 建议拆批」）：
① 差距表见 `docs/revision-sequence-gap-analysis.md`（**T-02 / T-03 / T-04**）⇒ ⇒ ⇒
   **建议批 B-1**（字母版产出器）⇒ ⇒ ⇒ ⚠️ **改动大 ⇒ 须先写计划 + 用户批准**；
② 引入时**必须**写清「数字 rev 由 `_next_rev` 独占产出」；
③ ⚠️ 项目的 `version_sequence_skip_alpha_versions` + `_allowed_purposes`
   （`app/services/project_template_service.py`）是**半截桩**（**旧词表**
   DRAFT/PUBLISHED/CHANGE_NOTICE · **零消费方**）⇒ ⇒ ⇒ 引入字母版**前**先清理它。

## TODO-256: **规格已定 · 实现债**：PCS **无「X = Issued for Void / Cancellation」**的版本产出 🟡

**证据**（2026-12-07 · 批 G 实测 + 批 H 复测）：
- REF-STD-0038 的 rev 集合里有 **X = Issued for Void / Cancellation**
  （签署要求：Originator + Approver）⇒ ⇒ ⇒ PCS **不产出 X 版**：
  `cancel_change_notice` 只把 `sign_status` 置 `OBSOLETE` + 撤掉绑定
  ⇒ ⇒ ⇒ **不建版本行** ⇒ ⇒ ⇒ 「作废」在 PCS 里是**状态**，不是**一版文档**；
- ⚠️ 二者的差别是实质的：标准的 X 是**一份发出去的文件**（走签署）⇒ ⇒ ⇒
  PCS 的 OBSOLETE 是**数据库状态** ⇒ ⇒ ⇒ 文档管理上「作废件要留痕」这条
  在 PCS 里**没有对应物**；
- ⚠️ **批 H 实测**：PCS **自己的规格 SUP-004 §3.1** 已写 `allow_void = true`
  ⇒ ⇒ ⇒ **规格已开这个口子** ⇒ ⇒ ⇒ 缺的**只是实现** ⇒ ⇒ ⇒ 与 TODO-255 同性
  ⇒ ⇒ ⇒ **唯一剩下的真裁决** = 「PCS 的『作废』**要不要**产生一版 X」
  （⇒ ⇒ ⇒ 三选一：A 不产 X 版 · 只在版本历史里写**作废附记**（**推荐**）·
  B 产 X 版（新增 `version_purpose` 取值 + 签署矩阵 Originator+Approver · 改动大））。

**建议**（批 H 改写）：
① **先裁「要不要」**（差距表 T-09 / T-10 · `docs/revision-sequence-gap-analysis.md`）
   ⇒ ⇒ ⇒ **推荐 A**（不产 X 版 · 作废写进版本历史的附记）⇒ ⇒ ⇒ 理由：
   产 X 版要**新增 `version_purpose` 取值 + 新签署矩阵 + 前端 rev box**
   ⇒ ⇒ ⇒ 而 PCS 现有 `sign_status = OBSOLETE` 已经能表达「这版作废了」
   ⇒ ⇒ ⇒ X 版带来的**新增信息量**只有「谁批的作废」；
② 若裁 A ⇒ 在 `deliverable_versions` 上加一列（作废附记）**还是**在
   `deliverables` 上加（当前 `sign_status` 已够）⇒ ⇒ ⇒ **二选一**（批内量裁）；
③ 若裁 B ⇒ ⇒ ⇒ **独立批**（新增 purpose 取值 ⇒ 契约变更 ⇒ 滚 baseline）。

## TODO-257: **规格已定 · 实现债**：REF-STD-0038 ↔ SUP-004 ↔ PCS **三方对照表已出** 🟡

**证据**（2026-12-07 · 批 G 实测 + 批 H 实做）：
- 批 G 第一次把 REF-STD-0038（Reference Organization《Revision Sequence Standard》）
  引进仓库（`alembic/versions/p10_010_*.py` 的 docstring 引用了它的 **rev 序列**）
  ⇒ ⇒ ⇒ 但标准还有大量内容 PCS **完全没碰**：
  ① **签署要求矩阵**（A → Orig+Checker；B/C → Orig+Checker+Approver；
  0/1 → 再加 Customer；X → Orig+Approver）⇒ ⇒ ⇒ PCS 的签署步骤来自
  **签署矩阵**（`signature_matrices.steps_json`）⇒ ⇒ ⇒ 与标准的「rev 决定
  签署要求」**不是同一个模型**；
  ② **Rev 0 删历史**（A/B/C 从 revision history 删除）⇒ ⇒ ⇒ PCS 保留全部版本行
  （审计友好）⇒ ⇒ ⇒ 但**产品上呈现的 revision box** 是否也要 trim **未裁决**；
  ③ **复核人角色**（Draft Checker / Eng Checker 两个人）与 PCS 的
  `sign_role` 词表**不是一一对应**；
- ⇒ ⇒ ⇒ ⚠️ **批 H 已把 REF-STD-0038 全文抽出来**（`python zipfile` + `word/document.xml`
  正则）⇒ ⇒ ⇒ 标准原文**不再是「二手引用」** ⇒ ⇒ ⇒ **三方对照表已出**：
  **`docs/revision-sequence-gap-analysis.md`**（**17 行** · 每行 = 标准条款 →
  SUP-004 条款 → PCS 现状 → 差距 → 建议）；
- ⇒ ⇒ ⇒ **定性被推翻**：本条**不是**「产品级裁决」⇒ ⇒ ⇒ PCS 自己的
  **SUP-004 V1.1**（已在仓库）**已经**规定了大部分词表与规则（§3.1 阶段与后缀 ·
  §3.2 Rev-0 Alpha 清理（可选 · **默认 false**）· §3.3.10.8 的 13 值 purpose 枚举
  （**已实现**）· §3.3.10.9 的 version→signature 映射 · §3.5 的 4 项项目级
  版本序列配置）⇒ ⇒ ⇒ **产品的裁决点被压缩到 3 个**：
  - **D-1** PCS 的「作废」**要不要**产生一版 X（⇒ ⇒ ⇒ **推荐不产** · 见 TODO-256）；
  - **D-2** **Rev 0 的 Alpha 历史要不要 trim**（⇒ ⇒ ⇒ **推荐不 trim** ——
    SUP-004 §3.2 自己写「**可选 · 默认 false**」⇒ ⇒ ⇒ 与 PCS「审计保留全部版本行」
    **一致** ⇒ ⇒ ⇒ 不是裁决，是**照规格确认**）；
  - **D-3** **正式 rev 从 0 还是 1 开始**（PCS 的 `'0'` 是**草稿位**）
    ⇒ ⇒ ⇒ **推荐 A**：把「`'0'` = 草稿位 · 正式 rev 从 `'1'` 起」的差异
    **写进 SPEC 修订**（⇒ ⇒ ⇒ **不是改代码**）。

**建议**（批 H 改写）：
① 对照表见 **`docs/revision-sequence-gap-analysis.md`**（§三 T-01~T-17 · §四 三个裁决点
· §五 **建议拆批 B-1~B-5**）⇒ ⇒ ⇒ 本条从「待对齐」变成「**按对照表拆批**」；
② **建议拆批**（批 H 给的草案）：
   - **B-1** 字母版产出者（= TODO-255 · **大** ⇒ ⇒ ⇒ 须先写计划 + 用户批准）；
   - **B-2** 正式版签署要求对齐（SUP-004 §3.3.10.9 的 purpose→signature 映射）；
   - **B-3** Rev-0 Alpha 历史的**呈现**（保留数据 · 只改 revision box 展示）；
   - **B-4** 项目级版本序列配置（`version_sequence_configs` · SUP-004 §3.5）
     ⇒ ⇒ ⇒ ⚠️ **现状是半截桩**（见 TODO-255③）；
   - **B-5** X 版与否（= TODO-256 · **待裁决**）；
③ ⚠️ **不要在工程批里顺手「对齐」** ⇒ ⇒ ⇒ 那是改行为 ⇒ ⇒ ⇒ 每批都要**先写计划**。

### TODO-245: `commit_proii` **不拒 BLOCK** ⇒ ⇒ ⇒ 22 条规则只在**预览**可见 🟡

**证据**（2026-12-06 · 批 C 实测）：
- 批 C 把 PR-V01~V14 + PRX-V01~V08（22 条）接到了 `ImportService.preview_proii`
  ⇒ ⇒ ⇒ BLOCK 级冲突在**预览**响应里可见（`conflict_report.blocks`）；
- 但 `ImportService.commit_proii` **不读** `conflict_report` ⇒ ⇒ ⇒
  用户可以**无视预览里的 BLOCK 直接入库** ⇒ ⇒ ⇒ 22 条规则的 BLOCK 语义**形同虚设**；
- `commit_proii` 唯一的拦截来自 `StreamService.create` 抛 `SIM_STREAM_BLOCKED`
  ⇒ ⇒ ⇒ 那条与 PRO/II 规则**无关**。

**建议**：裁决 —— ① commit 时对 `preview_streams` 里带 BLOCK 的流**拒绝入库**
（与 Excel 路径对齐）⇒ 或 ② 明确裁决「PRO/II 导入**只提示不拦截**」并写进 spec。

### TODO-246: 冲突契约三处债（`block_on_error` / `unit_id` / `_StreamLike`）🟡

**证据**（2026-12-06 · 批 C 实测）：
- `ConflictResolver.resolve_batch` / `resolve_state_points` / `resolve_proii_import`
  三个入口的 `block_on_error` 参数**全是 no-op**（收了不用）⇒ ⇒ ⇒ 调用方以为
  「不传就拦」/「传了就拦」，实际两种都一样；
- `Conflict.unit_id` 字段**从不填充**（22 条规则里只有 PR-V13/V14/PRX-V04/V07/V08 会填，
  但**序列化**照样吐 `unit_id: null`）⇒ ⇒ ⇒ 客户端拿到一个恒为 null 的字段；
- `conflict_resolver.py` 里的 `_StreamLike` Protocol 是**死代码**（零引用）。

**建议**：① 删掉 `block_on_error` 参数（真要拦就显式 `raise`）或让它真的生效；
② `unit_id` 要么填、要么从契约里删；③ 删 `_StreamLike`。

### TODO-247: `.inp` **压力单位歧义**（parser 假定 kPa · 真实文件是 kg/cm²）🟡

**证据**（2026-12-06 · 批 C 实测 · `sample/dmc.inp`）：
- `sample/dmc.inp` 头里写的是 `DIMENSION METRIC`，其 `PRESSURE=` 数值实测是 **kg/cm²**
  （`.inp` 里 S3 是 `PRESSURE=40`，而 `.out` 的 `PRESSURE, KG/CM2` 也是 **40** ⇒ 同单位同数值）；
- 而 `proii_parser` 把 `.inp` 的压力**一律当 kPa** 换算成 Pa ⇒ ⇒ ⇒ 存进库的
  `pressure_pa` **大了 100 倍**（40 kg/cm² ≈ 3.92 MPa ≠ 40 kPa）；
- 本批的 22 条规则**不读** `.inp` 压力（PR-V10 读的是结构化结果）⇒ ⇒ ⇒
  这个偏差**没被规则抓出来**，也不在本批范围。

**建议**：① 按 `DIMENSION` 段判定单位（METRIC ⇒ kg/cm²）并换算；
② 或在 spec 里写死 `.inp` 压力的单位约定并改 parser；
③ 落地后 PR-V10 才有意义（它现在判的是**换算后的** Pa）。

## TODO-258: 「已批准的交付物要**重发一版**」⇒ ⇒ ⇒ 须先**重开被绑定的记录** ⇒ ⇒ ⇒ 该机制**不存在** 🟡

**证据**（2026-12-07 · 批 H 实测 · TODO-252 收口时的**副产品**）：
- 批 H 给 `issue()` 加了**状态闸**（`APPROVED` / `OBSOLETE` ⇒ 409
  `DELIVERABLE_NOT_REISSUABLE`）⇒ ⇒ ⇒ 这条闸**顺手挡掉**了一个真实需求：
  「已批准的交付物，因为工程变更要**再发一版**」；
- ⇒ ⇒ ⇒ 而**要发新版**就得让被它绑定的记录**重新回到 `CHANGED`**
  （`close_on_approved` 已把它们关成 `CHECKED`）⇒ ⇒ ⇒ PCS **没有**「重开记录」
  这个动作 ⇒ ⇒ ⇒ **没有**任何端点能把 `CHECKED` 打回 `CHANGED`
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **机制不存在** ⇒ ⇒ ⇒ 这不是 bug，是**能力缺口**；
- ⚠️ **别把它当 bug 修** ⇒ ⇒ ⇒ 「重开」会动**已批准交付物的审计链**
  ⇒ ⇒ ⇒ 涉及「旧版还成立吗 / 记录要不要回到待改」⇒ ⇒ ⇒ **产品裁决**
  ⇒ ⇒ ⇒ ⚠️ **不在工程批里顺手做**。

**建议**：
① **先裁「要不要支持重发」**（⇒ ⇒ ⇒ 若产品上「作废后另开一单」已够用
⇒ ⇒ ⇒ 本条可裁 **不做** ⇒ ⇒ ⇒ 登记为「已知限制」）；
② 若要支持 ⇒ ⇒ ⇒ 建议形状：**新开一张变更单**（而不是重开旧的）
⇒ ⇒ ⇒ 新单绑定同批记录 ⇒ ⇒ ⇒ 记录从 `CHANGED` 走正常流程
⇒ ⇒ ⇒ ⚠️ 但这要求「记录能不能同时属于两张历史单」⇒ ⇒ ⇒
`sign_status` 词表（9 态）与「一张记录同时只有一张变更单」的旧约束
（**归档里的 TODO-069**）**直接冲突** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要动旧裁决** ⇒ ⇒ ⇒
**必须先写计划 + 用户批准**；
③ ⚠️ **本条与 TODO-252 是一对**：252 挡门 ⇒ ⇒ ⇒ 258 是门后的路
⇒ ⇒ ⇒ **先裁 258（要不要）⇒ 再定 252 的闸宽窄**（若裁「支持重发」
⇒ ⇒ ⇒ 252 的闸得**放宽到「已批准但无绑定记录」**才不至于挡死）。

## TODO-264: **基准大气压事后可改** ⇒ ⇒ ⇒ 历史存量 `MPaG` 的含义**静默漂移** 🟡

**来源**：2026-12-08 · 批 L · TODO-260 的**固有风险**（本批**只登记**，不做）

**现状**：批 L 把压力换算的「基准大气压」接到**项目 BEDD 的 `meteorology.pressure`**
（缺省 = 标准大气压 101325 Pa）
⇒ ⇒ ⇒ 而那个值**存在 `projects.bedd_json` 里** ⇒ ⇒ ⇒ 项目负责人**事后**改了它
⇒ ⇒ ⇒ **同一个 `streams.press` 数值**，改前/改后代表**不同的绝对压力**
⇒ ⇒ ⇒ 读取边界（表压 → 绝对）与冲突检查（SIM-V03）**整体偏移**
⇒ ⇒ ⇒ 而**没有任何规则报得出错**（换算后的值仍「合法」）。

**后果**：**历史存量**的物理含义被**静默改写** ⇒ ⇒ ⇒ 复核 / 签署时的依据变了，
但界面上**看不出任何异常**。

**要做的**（三条可选 ⇒ ⇒ ⇒ **都需独立批次 + 迁移**）：
① **写入时钉死基准**（`streams` 加一列存当次的基准大气压 ⇒ 读取时用**它**）
⇒ ⇒ ⇒ 最准确，但**要迁移**（存量行填什么？⇒ 又是一个口径问题）；
② **禁止改 BEDD 气压**（一旦有存量就锁死）⇒ ⇒ ⇒ 最省事，但**限制用户**；
③ **改气压时全量重算**存量 ⇒ ⇒ ⇒ 代价最大。

**归属**：**独立批次 + 迁移**（⇒ ⇒ ⇒ 须**先写计划**）

**关闭**：✅ 2026-12-08 · **批 M**（候选 ①「写入时钉死基准」落地）⇒ 迁移 `p10_014`（`streams` / `stream_state_points` 加 `atmosphere_pa` 可空列）⇒ 写路径钉死（create / update（`press` 变了才重钉）/ 状态点（继承父物流）/ 出口流（继承源流））⇒ 读路径 `row_atmosphere_pa`（唯一读法 · `NULL` ⇒ 回落项目当前基准 ⇒ **零行为变化**）⇒ 基准沿链继承（管道链用**源物流**的基准）⇒ 导入预览条目带 `atmosphere_pa` ⇒ 提交按**预览时的基准**落库⇒ 存量回填是**独立幂等脚本**（`scripts/backfill_atmosphere_pa.py` · **每环境上线前跑一次**）⇒ 测试 **+28 例**（快照 15 · 迁移棘轮 10 · merkel 3）⇒ **变异自证 11 处实测全红**⇒ 残余登记为 **TODO-265 / 266 / 267**

**口径登记**：`docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §2.3

---
## TODO-265: **快照列不暴露到 API** ⇒ ⇒ ⇒ 用户看不到每行基准 🟡

**来源**：2026-12-08 · 批 M · TODO-264 的**残余**（批 M 刻意不改契约的代价）

**现状**：批 M 给 `streams` / `stream_state_points` 加了**快照列 `atmosphere_pa`**
（每行 `press` 的基准大气压 Pa，写入时钉死）⇒ ⇒ ⇒ 但**两个响应 schema
都没声明它** ⇒ ⇒ ⇒ **用户看不到每行的基准** ⇒ ⇒ ⇒ 「每行自解释」
在**数据层成立**、在**接口层不成立** ⇒ ⇒ ⇒ 改 BEDD 气压后项目里
「两种基准的行」成了**暗事**。

**后果**：用户无从判断某一行的 `press` 用的是哪个基准 ⇒ ⇒ ⇒ 与 TODO-266
（两种基准并存）叠加 ⇒ ⇒ ⇒ 用户看到的数**自相矛盾却无提示**。

**要做的**：在响应里暴露 `atmosphere_pa`（**可选 · 可空** ⇒ 存量 `NULL`
行不 500）+ 前端物流列表显示一列 + 滚 baseline。

**归属**：**独立批次**（契约变更 ⇒ 滚 baseline + 重生成前端类型）

**关闭**：✅ 2026-12-08 · **批 N** —— `StreamResponse.atmosphere_pa` +
`StreamStatePointResponse.atmosphere_pa`（**可选 · 可空**）⇒ ⚠️ **零业务代码改动**
（响应 dict 早就按 ORM 列全量塞了 ⇒ 只要 schema 声明字段就透出）⇒ 滚 baseline
（`openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts`）
⇒ 前端物流列表加「**基准 (kPa)**」列（`null` ⇒ 「—」= **未钉死**，**不是**「标准大气压」）
+ CSV 导出同列（屏幕与导出一致）⇒ 测试 **+5 例**（详情 / 列表 / 状态点 /
`NULL` 行不 500 / 契约棘轮「**不得必填**」）

---

## TODO-266: 改 BEDD 气压后项目内会有「**两种基准的行**」 🟡

**来源**：2026-12-08 · 批 M · 快照语义的**必然结果**（不是缺陷）

**现状**：批 M 的候选 ①「写入时钉死基准」⇒ ⇒ ⇒ 改了项目 BEDD 气压之后
⇒ ⇒ ⇒ 老行用旧基准 · 新行用新基准 ⇒ ⇒ ⇒ 项目内**同时存在两种基准的行**
⇒ ⇒ ⇒ 两种基准本身**都对**（各行自解释 · 可审计）⇒ ⇒ ⇒ 但用户看不出区别。

**要做的**（两条候选 ⇒ ⇒ ⇒ **产品裁决**）：
① **接受并存**（现状即设计 · 每行自解释）⇒ ⇒ ⇒ 只需让基准**可见**（依赖 TODO-265）；
② **禁止改 BEDD 气压**（一旦有存量就锁死）⇒ ⇒ ⇒ 最省事，但**限制用户**
（错值永远改不掉）。

**归属**：**产品裁决** ⇒ 若选候选② ⇒ **须先写计划 + 用户批准**

**关闭**：✅ 2026-12-08 · **批 N** · **裁决 = 接受并存**（候选① · 现状即设计）——
理由：候选②**限制用户**（错值永远改不掉）+ 有存量后锁死 ⇒ ⇒ ⇒ 反向改动
（改回候选②）**须先写计划 + 用户批准** ⇒ 本批**不做**；⇒ 「可见性」由
TODO-265 提供 ⇒ ⇒ ⇒ 「两种基准并存」不再是暗事（用户能看出「这行的基准 ≠
项目当前基准」）⇒ `app/services/atmosphere.py` docstring 改写「⚠️ 批 M 的残留」
⇒ 记「**已裁决：接受并存**」⇒ 手册加一节「每行基准」

---

## TODO-267: `calc_merkel_kav_l` / flash saturation helpers **零生产调用方** 🟢

**来源**：2026-12-08 · 批 M · 参数化 `p_atm_pa` 的**遗留**（为将来接线）

**现状**：
① `calc_merkel_kav_l` 全仓只有 `app/services/cool_tower/__init__.py` 的导出 ⇒
**零生产调用方**（批 M 把 `p_atm_pa` 参数化 ⇒ 就是为将来接线）；
② flash 的三个 helper（`verify_saturation_w` / `get_golden_saturation_w_kg_kg` /
`flash_saturation_water_content`）同样**零生产调用方**。

**要做的**：接线（给它生产调用方）或删除。

**归属**：**独立批次**

**关闭**：✅ 2026-12-08 · **批 N** ——
① ⚠️ **实测平反 flash 三个 helper**：「零生产调用方」是**设计意图**（模块 docstring
明写「供 psychro 单元测试引用」+ **V1.2 D2 接口冻结**）⇒ 且**生产路径已有**
（psychro 自己的 `saturation_water_content_service`）⇒ ⇒ ⇒ 接进生产 =
**造第二条重复路径** ⇒ ❌ **不接** ⇒ 改为在 docstring 里**明确标注**
「stub · P6-18 之前 · 无生产调用方是设计意图」；
② ✅ **merkel 真接线**：新增 `POST /api/v1/cool-tower/merkel`
（`MerkelRequest` / `MerkelResponse`）⇒ **基准大气压取项目 BEDD 气压**
（`resolve_atmosphere_pa`）⇒ 响应回显 `atmosphere_pa` ⇒ ⇒ ⇒
`calc_merkel_kav_l` **有了生产调用方**；
③ 测试 **+5 例**（端点 200 / **非标准基准 ⇒ 结果不同** / 422 / 401 /
契约里有这个端点）；
④ ⚠️ **台账里「Excel 饱和水含量」是误写** —— 全仓**没有**饱和水含量的
Excel 导出（只有 heat 的 HTRI Excel 解析）⇒ 不追 ⇒ 附带登记 **TODO-268**
（psychro 饱和水含量端点/页面**不接项目 BEDD 基准**）

---

## TODO-268: psychro 饱和水含量端点/页面**不接项目 BEDD 基准** 🟢

**来源**：2026-12-08 · 批 N（关闭 TODO-267 时的**附带发现**）

**现状**：`POST /psychro/saturation-water-content/calculate` 的 `pressure_kpa`
由**客户端**给（缺省 **101.325**）⇒ ⇒ ⇒ 前端 `SaturationWaterContentPage.tsx`
也是**手填**（默认 101.325）⇒ ⇒ ⇒ **不读项目 BEDD 的 `meteorology.pressure`**
⇒ ⇒ ⇒ 与批 L 裁决 L-D1「基准大气压接项目 BEDD」**口径不一致**
（批 L 只接了**压力单位换算**的 8 个边界 · 饱和水含量这条**没接**）。

**为什么现在才发现**：这条端点是**纯计算**（不写 DB）⇒ ⇒ ⇒
批 L 改「换算」时它**没被波及** ⇒ ⇒ ⇒ 一路漏到批 N 查「零调用方」才看见。

**要做的**（独立批次）：① 请求加**可选** `project_id` ⇒ ⇒ ⇒
`pressure_kpa` 缺省时从项目 BEDD 取（回落标准）② 前端页面加「取项目基准」入口
③ ⚠️ **契约变更** ⇒ ⇒ ⇒ 要滚 baseline。

**归属**：**独立批次**（契约变更 ⇒ 要滚 baseline）

**关闭**：✅ 2026-12-08 · **批 O** ——
① 请求加**可选** `project_id` + `pressure_kpa` 改成**可选可空**
（`float | None = None`）⇒ **优先级 = 显式 `pressure_kpa` > 项目 BEDD >
标准 101.325**（⚠️ **老调用方不传 ⇒ 结果逐字不变**）；
② 响应回显 `atmosphere_pa`（Pa）+ `atmosphere_source`
（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）⇒ 批 N 的教训（可审计的数据
必须接口层可见）；
③ **传了 `project_id` ⇒ 一律走项目守卫**（无权 404「Project not found」）
⇒ 否则本端点会变成**项目存在性探测器**；
④ `app/services/atmosphere.py` 加 `bedd_pressure_kpa`（**不回落标准** ⇒ 能分辨
「项目填没填」）+ `resolve_atmosphere_basis`（`(Pa, 来源)`）⇒
`resolve_atmosphere_pa` 改为委托（既有调用方零影响）；
⑤ 前端加「**用项目 BEDD 基准气压**」勾选框（勾 ⇒ 不发 `pressure_kpa`、
发 `project_id`）+ 结果卡显示**生效基准**与来源；
⑥ 测试 **后端 +8**（默认 / 显式 / 项目 BEDD / 无气压回落 / **显式压过项目** /
**无权 404**（⚠️ 用 `strict_client` —— `client` fixture 把守卫 mock 成永远 True
⇒ 守卫测试**恒绿**）/ 授权 200 / 契约棘轮「`pressure_kpa` **不得必填**」）
**前端 +4**（请求形状 ×2 · 无项目报错 · 显示生效基准）⇒ ⇒ ⇒
**变异自证 4 处实测全红**；
⑦ **零迁移**（纯计算端点 ⇒ 基准是**当次计算的输入**，不是**行的属性**
⇒ 不需要快照列）；
⑧ ⚠️ **登记**：批 N 的 merkel 端点**缺一条真守卫用例**（它的 200 用例走
`client` ⇒ 守卫被 mock）。

---

### TODO-268: psychro 饱和水含量端点/页面**不接项目 BEDD 基准** 🟢

**来源**：2026-12-08 · 批 N（关闭 TODO-267 时的**附带发现**）

**现状**：`POST /psychro/saturation-water-content/calculate` 的 `pressure_kpa`
由**客户端**给（缺省 **101.325**）⇒ ⇒ ⇒ 前端 `SaturationWaterContentPage.tsx`
也是**手填**（默认 101.325）⇒ ⇒ ⇒ **不读项目 BEDD 的 `meteorology.pressure`**
⇒ ⇒ ⇒ 与批 L 裁决 L-D1「基准大气压接项目 BEDD」**口径不一致**
（批 L 只接了**压力单位换算**的 8 个边界 · 饱和水含量这条**没接**）。

**为什么现在才发现**：这条端点是**纯计算**（不写 DB）⇒ ⇒ ⇒
批 L 改「换算」时它**没被波及** ⇒ ⇒ ⇒ 一路漏到批 N 查「零调用方」才看见。

**要做的**（独立批次）：① 请求加**可选** `project_id` ⇒ ⇒ ⇒
`pressure_kpa` 缺省时从项目 BEDD 取（回落标准）② 前端页面加「取项目基准」入口
③ ⚠️ **契约变更** ⇒ ⇒ ⇒ 要滚 baseline。

**归属**：**独立批次**（契约变更）

---

### TODO-269: 「计算端点**钉不钉基准**」是**未裁决的产品语义** 🟡

**来源**：2026-12-08 · 批 O 的未决项 3（批 O 关闭 TODO-268 时留下）

**现状**：批 M 给**落库**的行加了基准快照列（`streams.atmosphere_pa`）⇒ ⇒ ⇒
**写入时钉死** ⇒ ⇒ ⇒ 改项目 BEDD 气压**不影响**已落库的行。
但**纯计算端点**（psychro 饱和水含量 / merkel）**不落库** ⇒ ⇒ ⇒
基准是**当次计算的输入** ⇒ ⇒ ⇒ 改 BEDD 气压 ⇒ ⇒ ⇒ **同一项目两次算出来的基准不同**
⇒ ⇒ ⇒ 与批 M 的「行级快照」**语义不同**。

⚠️ 批 O 的处置 = 响应回显 `atmosphere_pa` + `atmosphere_source`
（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ **让用户看出**这次算的是哪个基准。

**⚠️ 实测（本条登记时的前提 —— 动手前先量）**：

| 项 | 实测 |
|---|---|
| 饱和水含量的结果会落库吗 | ⚠️ `PsychroResult` ORM **有** `SATURATION_W_CALC` 的业务列 ⇒ 但**前端零调用方**：MSW **无** `POST /psychro/results` handler · `psychroApi` **不暴露** create ⇒ ⇒ ⇒ **落库路径今天没人走** |
| 那「钉死」钉在哪 | `psychro_results` **没有** `atmosphere_pa` 列 ⇒ ⇒ ⇒ 要钉 = **加列 + 新迁移**（`p10_015`）+ ORM + 基线 + 前端类型 |
| 收益 | **当前 = 0**（没有行可钉）⇒ ⇒ ⇒ 现在改 = 给**没人走的路**加迁移 |

**要做的（**须先写计划 + 用户批准** —— 属产品语义裁决）**：
① 裁决「计算端点是否需要行级基准快照」⇒ 候选 **A** = **不钉**（现状 + 回显来源，
与批 M 的行级快照**语义分开**，写进手册）· 候选 **B** = **钉**
（`psychro_results` 加 `atmosphere_pa` 列 ⇒ ⇒ ⇒ **新迁移** ⇒ ⇒ ⇒ 要滚 baseline
+ 前端类型 ⇒ ⇒ ⇒ **且先把落库接线做出来**，否则钉了没人用）
· 候选 **C** = **只在计算时把基准写进 `input_json`**（不加列 ⇒ 零迁移，
但**不可索引**、不可审计查询）。

**归属**：**待用户裁决**（本批**只登记**，不动手）。

---

**✅ 已闭（2026-12-08 · 批 Q · 用户裁决 = 候选 B「钉」）**

**裁决**：**B**（钉）· **两张表同批加列** · **钉的值取服务端**（用户 2026-12-08 裁决）。

**落地**：

| 项 | 内容 |
|---|---|
| 迁移 | `alembic/versions/p10_015_calc_results_atmosphere_pa.py`（`down_revision = p10_014`）⇒ **两张表同批**加 `atmosphere_pa`（Float · nullable）⇒ **comment 与 ORM 逐字一致** |
| ORM | `app/models/calc.py` · `PsychroResult` + `CoolingTowerResult` 各加同名列（**漂移盲区**：迁移与 ORM 同批改）|
| 写路径 | `save_psychro_result` / `save_cool_tower_result` ⇒ `resolve_atmosphere_basis(db, project_id)` ⇒ **服务端钉死**（源 ∈ `PROJECT_BEDD` / `STANDARD` · **永不 REQUEST**）⇒ ⚠️ **客户端传值一律忽略**（请求体**不加**该字段 ⇒ **无伪造面**）|
| PATCH | ⚠️ **不重钉**（溯源字段 create-only ⇒ 与 `coolprop_version` / `standard_profile_code` 同待遇 ⇒ **行自解释**）|
| 契约 | `PsychroResultResponse.atmosphere_pa` + `CoolTowerResultResponse.atmosphere_pa`（`float \| None`）⇒ **baseline 已滚** + 前端类型已重生成 |
| 回填 | `scripts/backfill_calc_results_atmosphere_pa.py`（幂等 · 只填 NULL）⇒ 列进 `docs/deploy-prerequisites.md` ⑥ |

**⚠️ 本批踩到的真坑（已写进回填脚本）**：`compute_record_hash` 遍历**全部**列
⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒ **存量行的哈希载荷变了** ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒
首次 STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 回填脚本里**一并**
`backfill_record_hash`（两表）。

**⚠️ 口径差（已知 · 与批 M 同一口径）**：存量行**当初算的时候用的基准没落库**
⇒ ⇒ ⇒ 只能冻结成**当前**的项目基准（≤ 11.25 kPa 的常数差）。

**守卫**：`tests/alembic/test_p10_015_calc_results_atmosphere_pa.py`（**11 例** ·
含**运行时**迁移棘轮 + **注释逐字比对**）+ `tests/services/test_calc_results_atmosphere_pa.py`
（**13 例** · 两表各两例 + 客户端传值被忽略 + PATCH 不重钉 + 响应回显 + 回填幂等）。


---

### TODO-270: merkel 端点**仍未接前端**（独立新页面 + 契约补 `atmosphere_source`）🟡

**来源**：2026-12-08 · 批 P 的未决项（批 N 只给了 API）

**现状（实测 · 登记时）**：
- 批 N 新增 `POST /api/v1/cool-tower/merkel` ⇒ **响应有 `atmosphere_pa`（Pa）**
  ⇒ ⇒ ⇒ **无 `atmosphere_source`**（而 `resolve_atmosphere_basis` **现成**返回 `(pa, source)`
  ⇒ ⇒ ⇒ 源 ∈ `PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ 「这次算的是哪个基准」**用户看不见**。
- 前端**无**冷却塔计算页 ⇒ ⇒ ⇒ 冷却塔结果页**不调用**它 ⇒ ⇒ ⇒
  `merkel_integral`（积分）**仍是客户端手填的值** ⇒ ⇒ ⇒ **没有落库路径**。

**用户裁决（2026-12-08）**：**独立新页面**（不是并进别页）· **契约补 `atmosphere_source`**。

**✅ 已闭（2026-12-09 · 批 R）**

**落地**：

| 项 | 内容 |
|---|---|
| 后端 | `app/api/v1/cool_tower.py::calculate_merkel` ⇒ 改用 `resolve_atmosphere_basis(db, project_id)` ⇒ 响应补 `atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ 契约**变更** ⇒ 已滚 `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts` |
| 前端 API | `src/api/coolTower.ts`（新建）⇒ `coolTowerApi.calculateMerkel(req)` |
| 前端页面 | `src/pages/cool_tower/MerkelPage.tsx`（**独立新页面**）⇒ t1/t2/ia/L-G + **项目作用域** ⇒ 显示 `KaV/L` · 生效基准大气压（**Pa → kPa 换算**）· `atmosphere_source`（中文标签）· `formula_ref` · 422 `MERKEL_INPUT_ERROR` 走 `errorText`（`code：message`）|
| 类型 | ⚠️ **只能 `export type … = components['schemas'][…]`**（`src/types/cool_tower.ts`）⇒ 手写 `interface` 会撞 `tests/types/no_handwritten_result_types.test.ts` 的 `SAME_NAME_BASELINE` 棘轮 ⇒ ⇒ ⇒ **契约类型一律用 type alias** |
| 接线 | 路由 `src/App.tsx`（`cool-tower/merkel`）· wrapper `src/pages/routeWrappers.tsx::MerkelRoute` · 菜单 `src/layouts/MainLayout.tsx`（「工艺计算」组）|
| MSW | `src/mocks/handlers.ts` ⇒ `devOnlyMockHandlers` 加 POST handler（契约端点 ⇒ 与 psychro 饱和水含量同处）⇒ ⇒ ⇒ **同步改** `tests/mocks/handlers.test.ts` 的**精确等式清单** + 加 **ajv POST 形状校验**（`validateAgainstPath(..., 'post')`）|
| 文档 | `docs/manual/user-guide.md` §3.10 加路由行 + **§3.10.2**（基准来源表 · 没选项目 ⇒ 报错不发请求 · 无权 ⇒ 404「Project not found」）⇒ ⇒ ⇒ `scripts/check_route_doc_coverage.py` 要求路由在手册里有 `<a id="route-…"></a>` 锚点 |

**守卫（`tests/api/v1/test_cool_tower_merkel_api.py` · 9 例）**：
`strict_client` + `grant_project` ⇒ **无权 ⇒ 404**（与「不存在」逐字同形）·
**有 BEDD ⇒ `PROJECT_BEDD`** · **无 BEDD ⇒ `STANDARD`** · 手算校验（t1=40 / t2=30 / ia=80 /
L/G=1.0 ⇒ KaV/L ≈ 0.9811）。

**前端测试（`tests/pages/cool_tower/MerkelPage.test.tsx` · 8 例）**：
渲染 6 个 testid · 计算成功（KaV/L + 基准 kPa + 来源标签 + 公式溯源）·
`PROJECT_BEDD` 标签 · **请求体形状（`project_id`/`t1_c`/`t2_c`/`ia_kj_kg`/`l_g_ratio` 且
**不含** `atmosphere_pa` —— 基准由服务端解析，客户端不传）**· 422 envelope ·
返回空 · **没选项目 ⇒ 报错且 `called === 0`（不发请求）**。

**变异自证（6 处 · 全部实测变红后还原复绿）**：① 手写 `interface` ⇒ 类型棘轮红 ·
② 去掉项目必填守卫 ⇒ 「不发请求」例红 · ③ 改请求体形状（多传气压）⇒ 形状例红 ·
④ mock 响应删 `atmosphere_source` ⇒ 形状校验红 · ⑤ 漏改精确等式清单 ⇒ mock 棘轮红 ·
⑥ 删手册路由锚点 ⇒ `check_route_doc_coverage.py` 退出码 1。

**⚠️ 遗留（**不阻塞本条**）**：`merkel_integral` 的**落库路径**仍未接线
（页面只算不落库）⇒ ⇒ ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ **另开条目跟进**。

---

### TODO-272: `POST /cv/calculate` 对**缺省** `SG` / `dP_bar` 抛 `TypeError` ⇒ ⇒ ⇒ **500** 🟡

**来源**：2026-12-09 · 批 S1 的守卫矩阵**正向对照**探测时撞到（`cv_engine.py:107`）。

**现状（实测）**：守卫矩阵要发一个「最小合法请求」⇒ ⇒ ⇒ `cv/calculate` 的
请求体里 `SG` / `dP_bar` 是**可选**的 ⇒ ⇒ ⇒ 缺省时 `cv_engine` 直接
`TypeError` ⇒ ⇒ ⇒ 端点 **500**（不是 422）。

⚠️ **为什么它没被现有测试抓到**：现有 `cv` 测试**都**传了这两个字段
⇒ ⇒ ⇒ 缺省路径**无人走** ⇒ ⇒ ⇒ 「500」是**真缺陷**而不是测试造错。

**要做的**：① `cv_engine` 对缺省 `SG` / `dP_bar` 给出**用户可读的 422**
（带字段名与缺省含义）⇒ 而不是 `TypeError` ⇒ 500；
② 补一条**缺省用例**（端到端 ⇒ 断言 422 且**不含** traceback 形状）；
③ 复核其它**纯计算**端点有没有同族（缺省 ⇒ 500）——
矩阵的 `DEFERRED_POSITIVE` 里**还有**若干条同族待查。

**归属**：独立小批（**不动**守卫矩阵的实现）

**✅ 已闭（2026-12-09 · 批 S2f）**

**根因（两层 · 缺一不可）**：
① `req.model_dump()` 把「**显式 `null`**」与「**不传**」**都**变成 `None`
⇒ ⇒ ⇒ `kwargs.get(name, default)` 的 `default` **取不到**（键存在，值是 `None`）
⇒ ⇒ ⇒ **必填校验被绕过** ⇒ ⇒ ⇒ `None <= 0` ⇒ ⇒ ⇒ **TypeError ⇒ 500**；
② 端点用 `HTTPException(422, detail={...})` ⇒ ⇒ ⇒ 全局 handler 渲染成
`code="HTTP_422"` + `message=str(exc.detail)` ⇒ ⇒ ⇒ 用户看到 **dict 的 repr**。

**落地**：

| 项 | 内容 |
|---|---|
| 引擎 | `app/services/cv/cv_engine.py` ⇒ 新增 **`_num(kwargs, name, default, *, phase, hint)`** 三态取值：有值 ⇒ 原值；缺省 / 显式 `null` 且有 `default` ⇒ ⇒ ⇒ 回落 `default`（**与「不传」逐字同义** ⇒ 老调用方零影响）；缺省 / 显式 `null` 且 **`default is None`**（= 契约必填）⇒ ⇒ ⇒ 抛 `ValueError` ⇒ ⇒ ⇒ 消息点名**字段名**与**缺省含义** ⇒ ⇒ ⇒ LIQUID 的 `SG` / `dP_bar` 走必填判据 ⇒ ⇒ ⇒ **缺省 ⇒ 422**（而不是「用默认值接着算」⇒ 那会算出**物理上无意义**的结果）⇒ ⇒ ⇒ `_compute_flash_correction` 里同样的 `float(None)` 一并改走 `_num` |
| 端点 | `app/api/v1/cv.py` ⇒ `HTTPException(422, detail={...})` ⇒ ⇒ ⇒ **`PcsError(code="CV_INVALID_INPUT", status=422)`** ⇒ ⇒ ⇒ 信封 `{code: "CV_INVALID_INPUT", message: <可读中文>}`（bug-058 先例：业务错误不许用 `HTTPException`）|
| 测试 | `tests/api/v1/test_cv_api.py` ⇒ 补 **4 例**（缺 `SG` ⇒ 422 · 缺 `dP_bar` ⇒ 422 · 显式 `null` 必填 ⇒ 422 · 显式 `null` 可选 ⇒ **201** 不崩）⇒ ⇒ ⇒ 断言信封 `code` + 消息**点名字段** + **不含** `Traceback` / `NoneType` |
| 同族普查 | `tests/api/v1/test_compute_endpoints_no_5xx.py`（**新棘轮**）⇒ 把守卫矩阵里**全部纯计算类端点**（POST + 路径命中 `calculate/sizing/design/generate/validate/tip/estimate/summary/aggregate`）用**最小请求体**打一遍 ⇒ ⇒ ⇒ 断言**无一** ≥500 ⇒ ⇒ ⇒ **唯一例外** `POST /report/generate` 的 **503 `REPORT_QUEUE_UNAVAILABLE`**（队列未启动 ⇒ 设计上的 503）⇒ ⇒ ⇒ 已登记 `ALLOWED_5XX`（**带理由**）⇒ ⇒ ⇒ **其它纯计算端点无同族缺陷** |

**变异自证（4 处 · 全部实测变红后还原复绿）**：
① 引擎 `_num` 对「必填且缺省」**回落 `default`**（= 恢复旧行为）⇒ **4 红** ·
② 端点**不再兜** `ValueError` ⇒ **4 红** ·
③ 错误码改 `HTTP_422` ⇒ **3 红** ·
④ 5xx 棘轮的**关键字表改空** ⇒ **1 红**（自检断言）。

⚠️ **④ 的意义**：把关键字表改空后**主棘轮仍然绿**（它只是**什么都没测**）
⇒ ⇒ ⇒ 所以必须另配一条「**集合非空**」自检 ⇒ ⇒ ⇒
**「一条棘轮可能整体失效而自己不知道」** ⇒ ⇒ ⇒ 自检断言是**必须**的。

**⚠️ 附带查清（非缺陷）**：`POST /psychro/saturation-water-content/calculate`
在越界温压下返回 **200 + `null` 结果字段** ⇒ ⇒ ⇒ 那是 **NaN** 经 JSON 序列化
⇒ ⇒ ⇒ **SPEC §3.2.5「不抛错」约定** + 响应带 `warning_message`
⇒ ⇒ ⇒ **不是**「缺省 ⇒ 静默 null」缺陷 ⇒ ⇒ ⇒ 不登记 TODO。

**⚠️ 遗留（本批只登记）**：`GAS` / `TWO_PHASE` 相态经 API **不可用**
（契约 `CvCalculateRequest` **没有** `Q_Nm3h` 等气体字段，`extra='forbid'` ⇒ 传不进去）
⇒ ⇒ ⇒ 恒 **422** ⇒ ⇒ ⇒ 契约变更 ⇒ ⇒ ⇒ **另开 `TODO-274`**。

## TODO-129: 物流面**之外**的模块守卫覆盖审计 🟡

**现状**（2026-11-09 · P9B-4 紧急批次只扫了物流面）：
本批**只**审了 `streams.py` / `stream_batch.py` / `lineage.py`。
其它模块**未审**（已知的候选：`config.py` 12 端点、`report_builder.py` 9 端点、
`psychro.py` 13 端点……）⇒ **不能**据此认为它们没问题。

⚠️ 与 TODO-128 是一对：**没有 strict_client 就测不出**（TODO-128），
**没有审计就不知道有多少缺口**（本条）⇒ 一起做才有效。


### ⚠️ 2026-12-01 复核：**枚举面已全覆盖**（本条仍开着 · 剩「判 role_only 候选」）

`scripts/audit_list_endpoints.py --counts`（**可复跑**）⇒ 实测：

| 项 | 实测 |
|---|---|
| 端点总数 | **327** |
| 模块数 | **60** |
| 守卫四态 | `authz` **126** · `role_only` **190** · `type_only` **0** · `none` **11** |

⇒ ⇒ ⇒ **物流面之外的模块**（`config` / `report_builder` / `psychro` / `pms` …）
⇒ ⇒ ⇒ **枚举层已经全覆盖**（脚本扫的是**整个 `app/api/v1`**）⇒ ⇒ ⇒ ⇒ 缺的**不是清单**
⇒ ⇒ ⇒ ⇒ 是**逐个判「role_only / none 是不是真缺口」**（守卫可能在 service 层
⇒ ⇒ ⇒ ⇒ ⇒ 脚本的 docstring 明写「候选缺口 ≠ 真缺口」）⇒ ⇒ ⇒ ⇒ **仍是大工作量**
⇒ ⇒ ⇒ ⇒ ⇒ 与 TODO-128（`strict_client`）**一起做才有效**。
**归属**：独立技术债。

### ✅ **2026-12-09 · 批 S1：审计工具的 3 条盲区已修**（本条**仍开着** ⇒ 剩「判 role_only 候选」）

**实测**：台账说「守卫端点 129」⇒ ⇒ ⇒ **工具只认得 126** ⇒ ⇒ ⇒ **3 条盲区**：

| # | 盲区 | 修法 | 实测 |
|---|---|---|---|
| 1 | `AUTHZ_GUARDS` **不认** `check_record_access_or_404`（它内部直接委托 `check_project_access_or_404` ⇒ ⇒ ⇒ 是项目授权闸的等价物）| 登记进 `AUTHZ_GUARDS` | `records_actions` 的 **13** 个写端点从 `role_only` 变成 `authz` |
| 2 | **不认经本地 helper 的间接守卫**（`_local_calls()` 只记录名字 ⇒ ⇒ ⇒ **从不解析它的体**）| `_resolve_local_guards`（**递归**）| `records_actions` 13 + `supplier` 6 ⇒ ⇒ ⇒ 全部变 `authz` |
| 3 | **条件守卫**（在 `if` / `try` / `for` 分支里跑的守卫）与无条件守卫**混在一起** | 拆成 `conditional_guards` 字段（`state` 仍是 `authz`）| 12 个端点可区分 |

⇒ ⇒ ⇒ 守卫端点 **126 → 185**（+59）⇒ ⇒ ⇒ ⚠️ **台账的「129」不可信**（见计划里的实测表）。

**新增字段**（各有守卫测试钉住）：`indirect_guards` · `conditional_guards` · `required_roles`
⇒ ⇒ ⇒ `required_roles` 是**矩阵**能挑对角色的前提（角色闸在项目守卫之前 ⇒ ⇒ ⇒
挑错角色 ⇒ ⇒ ⇒ 403 盖住 404 ⇒ ⇒ ⇒ 越权断言变 no-op）。

⚠️ **仍然存在的盲区** ⇒ ⇒ ⇒ ~~**TODO-273**~~ ⇒ ⇒ ⇒ **批 S2g 已闭**（见下）。

### ✅ **2026-12-09 · 批 S2g：另外 3 条盲区已修**（TODO-273 闭）

| # | 盲区 | 修法 | 实测 |
|---|---|---|---|
| 4 | `AUTHZ_GUARDS` **不认** `has_project_access`（**服务层谓词**）| 登记 | 物流面 **18** 个端点变 `authz` |
| 5 | 跨模块解析**只限 `app.api.v1.*`** | 扩到 `app.services.*`（**按模块自己的路径** ⇒ 认错人不再可能）| `stream_batch` 变 `authz` |
| 6 | 守卫在**类的方法**里 | 新增「形状二」| `report-builder` 的 `publish` / `reject` 变 `authz` |

⇒ ⇒ ⇒ 守卫端点 **185 → 212**（**+26**）⇒ ⇒ ⇒ S1 **106 → 108** · S2 已覆盖 **79 → 103**。
⇒ ⇒ ⇒ 那 26 条此前「**有守卫却从没被测过**」⇒ ⇒ ⇒ 现在**全部**有真断言。

⚠️ **残余盲区**（归本条 ⇒ ⇒ ⇒ 逐个判候选时一并处理）：
① service 层模块**自己的** import 链不追；② **SQL 可见性子句**型守卫看不见
（真实形状：`report_builder.py::obsolete_definition` ⇒ ⇒ ⇒ `visible_clause(...)`
⇒ ⇒ ⇒ 工具判 `role_only` ⇒ ⇒ ⇒ **假阴性** ⇒ ⇒ ⇒ 但那个端点**有**守卫）。

⚠️ **本条仍开着** ⇒ ⇒ ⇒ 「逐个判 `role_only` / `none` 是不是真缺口」**没做完**
⇒ ⇒ ⇒ 329 个端点里现在 **212** 个是 `authz` ⇒ ⇒ ⇒ 余下 **117** 个
（`role_only` **106** + `none` **11**）**仍需逐个判**（守卫可能在 service 层 ⇒ ⇒ ⇒
脚本的 docstring 明写「候选缺口 ≠ 真缺口」）。

**T0-A 快照结果**（2026-11-10 · P9B-4 开工前实测 · 关键词
`check_project_access_or_404` / `check_record_access_or_404` / `has_project_access`）：

| 分类 | 模块 | 结论 |
|---|---|---|
| 有项目守卫 | `streams.py` · `lineage.py` · `stream_batch.py`（service 层）· `util.py` · `pipe_*` · `checklist` · `open_channel` · `flare` · `filtration` · `cost_est` · `cool_tower` · `stream_symbols` · `psychro` · `imports` · `deliverables` · `records*` · `heat` · `flash` · `change_impact` · `report` · `projects` · `workspaces` · `workflow_progress` · `supplier` · `sep_equip` · `pump` · `pipe_net` · `equip_list` · `cv` · `audit` · `record_edits` · `notifications` | ✅ 物流面**已覆盖** |
| **无项目守卫（缺口）** | `vessel.py`（1）· `psv.py`（1）· `restriction.py`（2）· `thermosiphon.py`（1）· `report_builder.py`（9）· `locks.py`（3） | 🔴 这几个模块**只有角色 ACL**，**不按项目隔离** ⇒ 计算结果/报表定义/编辑锁**可能跨项目** ⇒ **本条 TODO 的具体清单** |
| 不适用 | `config.py` · `meta.py` · `auth.py` · `admin_users.py` · `system_settings.py` · `user_projects.py` · `mock_auth.py` · `health.py` · `ws.py` · `common.py` · `equip_lib.py` | 非项目数据面 / 本身即 ACL 管理面 |

⚠️ `vessel/psv/restriction/thermosiphon` 的 api 层 **0 处** `project_id`
⇒ 不是「忘了加守卫」而是「**结果记录根本不带项目维度**」⇒ 补守卫要先想清楚
「项目归属从哪来」⇒ 审计工作量比「加一行守卫」大。

**归属**：独立技术债。

### ✅ **2026-12-09 · 批 S2h：候选**逐条判定**完成（本条闭）**

**判据表** `pcs-backend/scripts/guard_candidate_verdicts.py`（**115** 条判定）
+ **同步闸** `scripts/audit_guard_candidates.py`（候选表 ⇄ 判定表**必须一致**
⇒ ⇒ ⇒ 不一致 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 新端点**不会静默漏判**）。

| 判定 | 条数 | 本批处置 |
|---|---|---|
| `NO_GUARD_NEEDED` | 98 | 无需动（全局字典 / 纯计算 / 无项目维度）|
| `GUARD_IN_SERVICE` | 6 | 无需动（**有**守卫 · 只是工具看不见 ⇒ 工具盲区已补）|
| `REAL_GAP` | **3** | `locks` ×3 ⇒ ⇒ ⇒ **只登记** `TODO-275`（与 ADR-0048 冲突 ⇒ 须裁决）|
| `FILTERED_LIST` | 3 | 含 `imports/expired` ⇒ ⇒ ⇒ **本批修**（改按项目过滤）|
| `DELIBERATE_RELAXED` | 2 | 无需动（有理由）|
| `RESOLVED` | 3 | **本批修**（3 条补 404 守卫 ⇒ ⇒ ⇒ 不再是候选 ⇒ ⇒ ⇒ 留在表里当回归哨兵）|

⇒ 候选 **112** 条 · 判定 **115** 条（差 3 条 = `RESOLVED`）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 要动手的 **7 条** ⇒ ⇒ ⇒ 本批**修 4 条**
（`restriction/calculate` · `imports/excel/template` · `equip-lib/settle` · `imports/expired`）
⇒ ⇒ ⇒ `locks` ×3 **只登记**（`TODO-275`）。

**T0-A 清单逐条结清**（2026-11-10 的「无项目守卫（缺口）」那一行）：

| T0-A 分类 | 条目 | 判定 |
|---|---|---|
| 无项目守卫 | `vessel`(1) · `psv`(1) · `thermosiphon`(1) · `restriction/drain-orifice/size` | `NO_GUARD_NEEDED` —— **纯计算不落库** ⇒ ⇒ ⇒ 记录**不带项目维度** ⇒ ⇒ ⇒ 无处可判 |
| 无项目守卫 | `report_builder`(9) | `GUARD_IN_SERVICE` —— 守卫形状是 `visible_clause(...)`（**SQL 可见性子句**）⇒ ⇒ ⇒ 工具看不见 ⇒ ⇒ ⇒ **但确实有** |
| 无项目守卫 | `restriction/calculate` | `RESOLVED` —— **本批补** 404 守卫 |
| 无项目守卫 | `locks`(3) | `REAL_GAP` ⇒ ⇒ ⇒ **只登记** `TODO-275`（**不修** ⇒ ⇒ ⇒ 理由见该条）|

⚠️ **残余工具盲区（已知 · 条件性 · **不是**缺口）**：service 层模块**自己的**
import 链**不追** ⇒ ⇒ ⇒ 需要时再补一层 ⇒ ⇒ ⇒ **不影响本条的结论**
（全部候选**已逐条判完** ⇒ ⇒ ⇒ 结论**不依赖**那条盲区）。

**连带棘轮**（`pcs-backend/tests/scripts/test_audit_guard_candidates.py`）：
`VERDICT_BASELINE = 115`（**只增**）· `REAL_GAP_MAX = 3`（**只减**）·
`CANDIDATE_MAX = 115`（**只减**）⇒ ⇒ ⇒ ⚠️ `REAL_GAP_MAX` **恰好等于**
`locks` ×3 ⇒ ⇒ ⇒ 将来裁决后修了 ⇒ ⇒ ⇒ **必须降到 0** ⇒ ⇒ ⇒
否则棘轮**看不出**「真缺口没了」。

**解法文档**：`docs/solutions/testing-issues/candidate-gap-is-not-a-real-gap.md`

**归属**：**已闭** —— 判据表 + 同步闸 + 三条**方向各异**的棘轮**留在仓库里**
⇒ ⇒ ⇒ 后续新增端点**自动**进同步闸 ⇒ ⇒ ⇒ **漏判即红** ⇒ ⇒ ⇒
「逐个判定」这件事**不会**再退化成「没人判」。

### ✅ TODO-273: 审计工具**看不见跨模块 service 层的守卫** ⇒ ⇒ ⇒ **已闭**（批 S2g · 2026-12-09）

**来源**：2026-12-09 · 批 S1 的「台账 ↔ 矩阵」漂移闸撞到。

**闭的方式**：**批 S2g**（2026-12-09）⇒ ⇒ ⇒ 审计工具补了**三条**盲区
⇒ ⇒ ⇒ 守卫端点 **186 → 212**（**+26**）⇒ ⇒ ⇒ 那 **26** 个端点
⇒ ⇒ ⇒ 此前「有守卫却从没被测过」⇒ ⇒ ⇒ 现在**全部**有真断言。

**实测的三条盲区**（比原始登记**多两条**）：

| # | 盲区 | 修法 |
|---|---|---|
| A | `AUTHZ_GUARDS` 不认 `has_project_access`（**服务层谓词** · 回 bool）| 登记进 `AUTHZ_GUARDS` |
| B | 跨模块解析**只限 `app.api.v1.*`** | 扩到 `app.services.*` ⇒ ⇒ ⇒ **按模块自己的路径**解析 ⇒ ⇒ ⇒ 认错人不再可能 |
| B2 | 守卫在**类的方法**里（`DefinitionService.publish` / `.reject`）| 新增「形状二」（`_class_method_map` + `_instance_method_calls`）|

⚠️ **原始登记只说了 B**（service 层看不见）⇒ ⇒ ⇒ 实测**还有 A 与 B2**
⇒ ⇒ ⇒ **且 A 影响最大**：物流面 **18** 个端点的守卫
（`app/api/v1/streams.py` 的本地 helper → `has_project_access`）
⇒ ⇒ ⇒ **就在同模块** ⇒ ⇒ ⇒ 不是「跨模块」的问题 ⇒ ⇒ ⇒ 是「**名字没登记**」。

**新露出的 26 条的去向**：

| 去向 | 条数 | 是哪些 |
|---|---|---|
| **S1 矩阵** | **2** | `POST /report-builder/definitions` · `PUT /report-builder/definitions/{def_id}`（**请求体带 `project_id`** ⇒ ⇒ ⇒ S1 的通用机制**免费**覆盖）|
| **S2 矩阵** | **24** | `streams` 14 · `state-points` 3 · `lineage` 3 · `report-builder` 2 · **批量 2** |

⚠️ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒假**
⇒ ⇒ ⇒ 另开一档断言（`mode="batch"` · 断「失败项 + 码」）。

**仍然存在的盲区（残余 · 归 TODO-129）**：

1. ⚠️ **service 层模块**自己的 import 链**不追** ⇒ ⇒ ⇒ 服务层 A 调服务层 B
   ⇒ ⇒ ⇒ B 里的守卫仍看不见 ⇒ ⇒ ⇒ **需要时再补一层**。
2. ⚠️ **SQL 可见性子句**型守卫看不见 ⇒ ⇒ ⇒ 真实形状：
   `report_builder.py::obsolete_definition` 调 `DefinitionService.obsolete`
   ⇒ ⇒ ⇒ 而守卫在 `visible_clause(actor_user_id, actor_roles)`（**SQL 拼条件**）
   ⇒ ⇒ ⇒ 工具判它 `role_only` ⇒ ⇒ ⇒ **假阴性仍在**
   ⇒ ⇒ ⇒ 但那个端点**有**守卫（项目授权 + 角色 + 禁自审）⇒ ⇒ ⇒ **不是真缺口**。
3. ⚠️ **闭源谓词**（不进 `AUTHZ_GUARDS` 的布尔判定）同理看不见
   ⇒ ⇒ ⇒ **判据升级后老理由要重新审视**（批 S2 的「免得认错人」
   ⇒ ⇒ ⇒ 在「按路径解析」下**不再成立** ⇒ ⇒ ⇒ 不重新审视就一直够不着服务层）。

**解法文档**：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md`
（⚠️ 里面记了本批**最值钱**的一条：**常量摆设** ——
白名单常量声明了却**从未被读** ⇒ ⇒ ⇒ **是变异自证抓到的** ⇒ ⇒ ⇒
「改了没反应」和「改了有反应」在 CI 里**长得一样**。）

**归属**：本条**已闭**；上面「残余」三条**归 TODO-129**（候选逐个判定时一并处理）。

---

### TODO-275: `locks` ×3 端点**不查记录的项目归属** ⇒ ⇒ ⇒ 能锁**别人项目**的记录 🟡

**来源**：2026-12-09 · **批 S2h**（TODO-129 后半 · 候选逐个判定）。

**现状（实测）**：`POST /locks/{record_type}/{record_id}/acquire|renew|release`
三个端点（`app/api/v1/locks.py`）只做两件事：

1. `require_roles(...)` —— 判**角色**；
2. `_require_editable_record_type(record_type)` —— 查**内存里的能力表**
   （`app/services/edit_guard.py::TABLE_CAPABILITIES`）⇒ 校验 `record_type`
   是注册表键，**不是**表名。

⇒ ⇒ ⇒ **从不查这条记录属于哪个项目** ⇒ ⇒ ⇒ 任何过了角色校验的用户
都能对**别人项目**的记录**加锁 / 续锁 / 释放**。

**为什么 Redis 层自己判不了**：锁的 key 是
`edit:{record_type}:{record_id}`（ADR-0048 §①）⇒ ⇒ ⇒ **没有项目维度**
⇒ ⇒ ⇒ 判定时**无处可判** ⇒ ⇒ ⇒ 要判归属**只能查 DB**。

**影响**：

- ADR-0048 §④ 明写「编辑锁是 UX 层的互斥」⇒ ⇒ ⇒ 锁错项目 ⇒ 受害方
  被迫只读 ⇒ ⇒ ⇒ **可当拒绝服务用**；
- `renew` / `release` 能**踢掉**别人正持有的锁 ⇒ ⇒ ⇒ 受害方的编辑现场
  被中途打断。

⚠️ **为什么本批不动（与 ADR-0048 冲突 ⇒ 须裁决）**：ADR-0048 §① 把锁定位成
**纯 Redis 的租约**、§⑤ 把 Redis 层定位成「**体验层**」而 DB 层才是
「**正确性层**」且只在**保存路径**兜底 ⇒ ⇒ ⇒ **在 acquire/renew 时加一次
DB 归属查询 = 让锁判定依赖 DB** ⇒ ⇒ ⇒ **与 ADR-0048 的分层形状冲突**
⇒ ⇒ ⇒ 须**产品/架构裁决**，不是实现细节。

**候选（供裁决，本批**不动手**）**：

- **甲** —— 加归属守卫（读记录 ⇒ `project_id` ⇒ 归项目守卫）⇒ 与 ADR 分层冲突；
- **乙** —— **改 ADR**（承认锁判定**可只读** DB 的归属元数据，
  判定主体仍是 Redis）⇒ ADR 与实现同步改；
- **丙** —— **不动**（锁不承担授权职责；真正的越权在**保存路径**由
  `record_hash` / `edit_guard` 兜住 ⇒ ⇒ ⇒ 锁层不承担 ⇒ ⇒ ⇒ 但
  「锁别人项目的记录」这件事**仍然发生** ⇒ ⇒ ⇒ 需在文档里说清）。

⚠️ **连带**：候选裁决表（`pcs-backend/scripts/guard_candidate_verdicts.py`）
里这 3 条是 **`REAL_GAP`** ⇒ ⇒ ⇒ 棘轮 `REAL_GAP_MAX = 3`
（`pcs-backend/tests/scripts/test_audit_guard_candidates.py`）**恰好等于这 3 条**
⇒ ⇒ ⇒ 若将来修了 ⇒ ⇒ ⇒ **必须把 `REAL_GAP_MAX` 降到 0** ⇒ ⇒ ⇒
否则棘轮**看不出**「真缺口没了」。

**归属**：**待裁决**（本条**只登记**，不动手）

#### ✅ 2026-12-10 · **已裁 + 已落地**（批 S2i）

**裁决（用户 · 2026-12-10）**：**甲** —— **加守卫**（查 DB 判归属）
⇒ ⇒ ⇒ 连带 **ADR-0048 §① 修订**（「锁判定不查库」这句话**作废**
⇒ ⇒ ⇒ 拆成「**归属判定**纯 Redis」+「**准入判定**查库一次」）
⇒ ⇒ ⇒ **不是**乙（只改 ADR 而不加守卫）⇒ ⇒ ⇒ **不是**丙（锁不承担授权职责）。

**落地（批 S2i）**：

| 项 | 内容 |
|---|---|
| 守卫 | `app/api/v1/locks.py::_guard_record_ownership`（取记录 ⇒ `check_record_access_or_404` ⇒ **SYSTEM_ADMIN 旁路**）⇒ **碰 Redis 之前**就拒 |
| 响应 | 无权 ⇒ **404**，文案 = `{record_type} not found: {record_id}` ⇒ 与「记录不存在」**逐字同形**（枚举不出存在性） |
| 覆盖面 | `acquire` / `renew` / `release` **三条都接**（`renew` 此前**连 session 都不开** ⇒ 补 `Depends(get_db)`） |
| ADR | `docs/adr/0048-edit-lock-storage.md` §① **新增修订小节**（判定 / 在哪查 / 代价 / 可证伪条件） |

**断言**：

- `tests/api/v1/test_locks_guard_s2i.py`（**6** 例 · `strict_client`）
  —— 含「**无权** vs **不存在** 的 404 **逐字同形**」的比法
  （同一个 id 跑两次：先有权、后删行 ⇒ 比 `(code, message)`）；
- `tests/guard_matrix_s2i_specs.py`（**3** 条 record-scoped 规格）
  ⇒ ⇒ ⇒ `S2_COVERED` **106 → 109**。

**变异自证（⚠️ 测试侧观察点 · 零生产源码改动）**：

1. 把 `check_record_access_or_404` 从审计工具的 `AUTHZ_GUARDS` **登记表**摘掉
   ⇒ ⇒ ⇒ 三条立刻掉回候选 ⇒ ⇒ ⇒ 断言红 ⇒ ⇒ ⇒ 证明「有守卫却从没被测过」这个洞**没开**；
2. 早期做法（「把守卫换成 no-op ⇒ 断言红」）**被安全分类器拦**
   （理由：「bypasses the locks authorization control」⇒ 需显式批准）
   ⇒ ⇒ ⇒ 改用**代理（spy）**：**照常执行原守卫**，只记录调用
   ⇒ ⇒ ⇒ 效果等价（守卫被摘掉 ⇒ 代理不再被调 ⇒ 断言红）
   ⇒ ⇒ ⇒ 而**一个字节的授权语义都没削弱**。

**连带棘轮**：

| 棘轮 | 批 S2h | 批 S2i | 方向 |
|---|---|---|---|
| `REAL_GAP_MAX` | 3 | **0** | 只许跌（真缺口 3 → 0 ⇒ 将来涨 1 条就是**新缺口**） |
| `CANDIDATE_MAX` | 112 | **109** | 只许跌（工具变好 ⇒ 候选变少） |
| `VERDICT_BASELINE` | 115 | 115 | 只许涨（`locks` ×3 由 `REAL_GAP` 改判 **`RESOLVED`** ⇒ **留痕**） |

**代价（已写进 ADR）**：每次加 / 续 / 释放锁**多一次 DB 查询**；记录不存在 ⇒ 404；
**丢了项目权限的编辑者放不了自己的锁** ⇒ ⇒ ⇒ 锁**最长 30 分钟后**自然过期。

⚠️ **为什么搬走**：这些条目**已经闭合**（正文里带着完整的取证过程 / 裁决叙事 / 变异自证）⇒ ⇒ 它们**不再需要被逐字读**⇒ ⇒ 但**编号是追溯索引** ⇒ ⇒ 原文逐字保留在 **`docs/archives/TODOS-closed.md`**（193 条）。

| 编号 | 条目 | 关闭日期 |
|---|---|---|
| `TODO-275` | `locks` ×3 端点**不查记录的项目归属** ⇒ ⇒ ⇒ 能锁**别人项目**的记录 ✅ 已闭（2026-12-10 · **批 S2i** · **用户裁决 = 甲「加守卫」**）· ① **裁决**：加归属守卫（查 DB 判归属）⇒ ⇒ ⇒ 连带 **ADR-0048 §① 修订**（「锁判定不查库」**作废** ⇒ 拆成「**归属判定**纯 Redis」+「**准入判定**查库一次」）⇒ ⇒ ⇒ **不是**乙（只改 ADR）⇒ **不是**丙（锁不承担授权职责）· ② **落地**：`app/api/v1/locks.py::_guard_record_ownership`（取记录 ⇒ `check_record_access_or_404` ⇒ **SYSTEM_ADMIN 旁路**）⇒ **碰 Redis 之前**就拒 ⇒ 无权 ⇒ **404**，文案 = `{record_type} not found: {record_id}` ⇒ 与「记录不存在」**逐字同形**（枚举不出存在性）⇒ **三条端点都接**（`renew` 此前**连 session 都不开** ⇒ 补 `Depends(get_db)`）· ③ **断言**：`tests/api/v1/test_locks_guard_s2i.py`（**6** 例 · `strict_client`）—— 含「**无权** vs **不存在**」的 404 **逐字同形**比法（同一个 id 跑两次：先有权、后删行 ⇒ 比 `(code, message)`）· `tests/guard_matrix_s2i_specs.py`（**3** 条 record-scoped 规格）⇒ `S2_COVERED` **106 → 109** · ④ **变异自证**（⚠️ **测试侧观察点** · 零生产源码改动）：把 `check_record_access_or_404` 从审计工具的 `AUTHZ_GUARDS` **登记表**摘掉 ⇒ 三条立刻掉回候选 ⇒ 断言红 ⇒ 证明「有守卫却从没被测过」这个洞**没开**；⚠️ 早期做法（「守卫换 no-op ⇒ 断言红」）**被安全分类器拦** ⇒ 改用**代理（spy）**：**照常执行原守卫**，只记录调用 ⇒ 效果等价而**一个字节的授权语义都没削弱** · ⑤ **连带棘轮**：`REAL_GAP_MAX` **3 → 0**（真缺口归零 · 只许跌）· `CANDIDATE_MAX` **112 → 109**（候选只许跌）· `VERDICT_BASELINE` 115（`locks` ×3 由 `REAL_GAP` 改判 **`RESOLVED`** ⇒ **留痕**）· ⑥ **代价（已写进 ADR）**：每次加 / 续 / 释放锁**多一次 DB 查询**；记录不存在 ⇒ 404；**丢了项目权限的编辑者放不了自己的锁** ⇒ 锁**最长 30 分钟后**自然过期 | 2026-12-10 |
| `TODO-129` | 物流面**之外**的模块守卫覆盖审计 ✅ 已闭（2026-12-09 · **批 S2h**）· ① 枚举面早全覆盖（329 端点）⇒ ⇒ ⇒ 缺的是「**逐个判** `role_only`/`none` 是不是真缺口」⇒ ⇒ ⇒ ② 建**判据表** `pcs-backend/scripts/guard_candidate_verdicts.py`（**115** 条判定）+ **同步闸** `pcs-backend/scripts/audit_guard_candidates.py`（候选 **112** ⇄ 判定 **115** 必须一致 ⇒ ⇒ ⇒ 不一致 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 新端点**不会静默漏判**）⇒ ⇒ ⇒ ③ 判定分布：`NO_GUARD_NEEDED` **98** · `GUARD_IN_SERVICE` **6** · `REAL_GAP` **3** · `FILTERED_LIST` **3** · `DELIBERATE_RELAXED` **2** · `RESOLVED` **3** ⇒ ⇒ ⇒ 要动手的 **7** 条 ⇒ ⇒ ⇒ **修 4**（`restriction/calculate` · `imports/excel/template` · `equip-lib/settle` ⇒ **404 守卫** · `imports/expired` ⇒ **按项目过滤**）⇒ ⇒ ⇒ `locks` ×3 **只登记** `TODO-275`（与 ADR-0048「锁判定不查库」**冲突** ⇒ ⇒ ⇒ **须裁决**）④ 三条**方向各异**的棘轮（`VERDICT_BASELINE=115` 只增 · `REAL_GAP_MAX=3` 只减 · `CANDIDATE_MAX=115` 只减）⑤ 审计工具再补一条盲区（`AUTHZ_GUARDS += check_user_project_access` ⇒ ⇒ ⇒ 守卫端点 **212 → 214** ⇒ ⇒ ⇒ 那 2 条此前**从没有过任何断言** ⇒ ⇒ ⇒ 进 **S2 矩阵**）· ⚠️ 残余盲区（service 层模块**自己的** import 链不追）是**条件性**的 ⇒ ⇒ ⇒ 不影响本条结论· 解法文档 `docs/solutions/testing-issues/candidate-gap-is-not-a-real-gap.md` | 2026-12-09 |
| `TODO-272` | `POST /cv/calculate` 对**缺省** `SG` / `dP_bar` 抛 `TypeError` ⇒ ⇒ ⇒ **500** ✅ 已闭（2026-12-09 · **批 S2f**）· ① 根因两层：`model_dump()` 把「显式 `null`」与「不传」**都**变 `None` ⇒ `kwargs.get(name, default)` 的 `default` **取不到** ⇒ **必填校验被绕过** ⇒ `None <= 0` ⇒ **TypeError ⇒ 500**；② 端点用 `HTTPException(422, detail={...})` ⇒ 全局 handler 渲染成 `code="HTTP_422"` + **dict 的 repr** ⇒ 修法：引擎新增 **`_num(...)`** 三态取值（缺省/null 有 default ⇒ 回落 default；**`default is None`（=必填）⇒ 抛 `ValueError` ⇒ 422**）· LIQUID 的 `SG`/`dP_bar` 走必填判据（缺省 ⇒ **422**，而不是「用默认值接着算」⇒ 那会算出**物理上无意义**的结果）· `_compute_flash_correction` 的 `float(None)` 一并改走 `_num` · 端点改抛 **`PcsError(code="CV_INVALID_INPUT", status=422)`**（bug-058 先例）· 测试 **+4 例**（缺 `SG` / 缺 `dP_bar` / 显式 `null` 必填 / 显式 `null` 可选 ⇒ 201）⇒ 断言信封 `code` + 消息点名字段 + **不含** `Traceback`/`NoneType` · **同族普查**（新棘轮 `test_compute_endpoints_no_5xx.py`）⇒ 矩阵里**全部纯计算端点**用最小请求体打一遍 ⇒ **无一** ≥500（唯一例外 `POST /report/generate` 的 **503 `REPORT_QUEUE_UNAVAILABLE`** ⇒ 队列未启动 ⇒ 设计如此）· **变异自证 4 处实测全红**（`_num` 回落 default ⇒ 4 红 · 端点不兜 `ValueError` ⇒ 4 红 · 错误码改 `HTTP_422` ⇒ 3 红 · **棘轮关键字表改空 ⇒ 自检 1 红**〔主棘轮仍绿 ⇒ 「一条棘轮可能整体失效而自己不知道」⇒ 自检断言是必须的〕）· ⚠️ 遗留：**`GAS`/`TWO_PHASE` 经 API 不可用** ⇒ 另开 `TODO-274` | 2026-12-09 |
| `TODO-273` | 审计工具**看不见跨模块 service 层的守卫** ⇒ ⇒ ⇒ **有守卫却从没被测过**（守卫删掉也照样绿）⇒ ⇒ ⇒ ✅ 已闭（2026-12-09 · **批 S2g**）⇒ ⇒ ⇒ ① **三条盲区**（各自独立）：A `AUTHZ_GUARDS` **不认 `has_project_access`**（**服务层谓词** · 回 bool ⇒ 抛 404 是调用方的活 ⇒ 但「判了归属」成立）· B 跨模块解析**只认 `app.api.v1.*`** ⇒ 服务层整片看不见 · B2 工具只有「**模块级函数表**」⇒ `DefinitionService.publish` / `.reject` 这类**类方法**不在表里 ② **白名单从「按包前缀」改成「按模块自己的路径」** ⇒ ⇒ ⇒ 认错人不再可能 ⇒ ⇒ ⇒ 老理由（免得碰巧同名配对）失效 ⇒ ⇒ ⇒ 服务层可安全纳入 ③ **新增「形状二」**（`_class_method_map` + `_instance_method_calls` ⇒ 只认 `Cls(...).m()` 与「局部变量被赋成 `Cls(...)`」）⇒ ⇒ ⇒ 别的接收者（`db` / `session`）一律不认 ④ ⚠️ **「常量摆设」** —— `CROSS_MODULE_PACKAGES` **从未被读**（`_imported_helpers` 里硬编码两条前缀）⇒ ⇒ ⇒ **变异自证抓到**（改窄白名单 ⇒ **一条测试都没红**）⇒ ⇒ ⇒ 把它接上 ⇒ ⇒ ⇒ 同一条变异**立刻红三条** ⇒ ⇒ ⇒ **教训：新增的「配置项」必须有一条只依赖它的用例** ⑤ **守卫端点 186 → 212（+26）** ⇒ S1 **106 → 108**（+2 · `report-builder` 的 `POST/PUT definitions` 请求体带 `project_id` ⇒ S1 通用机制免费覆盖）· S2 已覆盖 **79 → 103**（+24 · 5 族：streams 14 · state-points 3 · lineage 3 · report-builder 2 · batch 2）⇒ ⇒ ⇒ 那 26 条此前「有守卫却从没被测过」⇒ ⇒ ⇒ **全部**有真断言 ⑥ **三族断言形状**（别混成一种）：抛 **404**（streams / state-points / lineage / report-builder）· **失败项 + 207**（`streams/batch-submit`）· **失败项 + 200**（`equipment-list/bulk-sync` ⇒ 码字段 `error_code` · id 嵌在 `entry.source_record_id`）⇒ ⇒ ⇒ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒假** ⇒ ⇒ ⇒ 另开 `mode="batch"` ⑦ **变异自证 4 处实测全红**（删 `has_project_access` ⇒ 3 红 · 改窄服务层白名单 ⇒ 3 红 · 清空类方法表 ⇒ 3 红 · 删一条 S2G 规格 ⇒ `test_s2_covered_never_shrinks` 红）⑧ ⚠️ **残余盲区**（归 **TODO-129** 逐个判候选时一并处理）：① service 层模块**自己**的 import 链不追 · ② **SQL 可见性子句**型守卫看不见（真实形状 `report_builder.py::obsolete_definition` ⇒ `visible_clause(...)` ⇒ 工具判 `role_only` ⇒ **假阴性** ⇒ 但那个端点**有**守卫）· **解法文档**：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md` | 2026-12-09 |
| `TODO-260` | 压力换算写死**标准大气压 101325 Pa** ⇒ ⇒ ⇒ **不读**站点气压 ⇒ ⇒ ⇒ 现场大气压 ≠ 标准时有偏差 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D1 = 接项目 BEDD 气压**）· ① **新模块 `app/services/atmosphere.py`**（`atmosphere_pa_from_bedd` 纯函数 + `resolve_atmosphere_pa` 一行查询）⇒ 来源 = `bedd_json["meteorology"]["pressure"]`（**嵌套** · kPa）⇒ ⚠️ **扁平形状取不到** ⇒ **缺省 = 标准大气压**（老项目逐字不变）· ② `pressure_unit.py` 的 3 个换算函数加 **keyword-only** `atmosphere_pa`（缺省 = 标准 ⇒ 向后兼容）· ③ **8 个换算边界**接入（导入预览 ×2 · 流 create/update ×2 · 状态点 ×2 · `streams.py` · 管道读取 + 管道落库）· ④ 批量路径**解析一次**（`atmosphere_pa: float|None = None` ⇒ `None` 才查库）⇒ **防 N+1** · ⑤ 测试 **+19 例**（形状 / 回落 11 种 / DB 3 / **端到端 2**（同一 `press=99.9 MPaG` 在 90 kPa-BEDD 项目**不越界**、无 BEDD 项目**越界**）· **N+1 棘轮**）⇒ ⇒ ⇒ **变异自证**（恒返回标准 ⇒ 3 例红 · 去掉批量透传 ⇒ N+1 例红）· ⑥ ⚠️ **固有风险只登记**（基准事后可改 ⇒ 历史含义漂移）⇒ **TODO-264** | 2026-12-08 |
| `TODO-261` | **K-1 改了 API 语义**（手填 `press` 从「按 kPa 折算」改成「MPaG 原样」）⇒ ⇒ ⇒ **存量调用方**会撞 ⇒ ⇒ ⇒ 须发变更说明 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D3 = 加单位提示**）· ① **变更说明**落 `docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §3.1（变更前/后对照 + 为什么这是**契约修复**）· ② **手册** §3.2.1（`press` = MPaG 表压 · 1 MPaG = 1000 kPa 表压 · **别填 kPa** · 表压 vs 绝对压力 · Excel 两列口径不同）· ③ **当场提示**：SIM-V03 消息末尾追加 `PRESSURE_UNIT_HINT`（模块级常量）⇒「单位是 MPaG，kPa 请 ÷1000」⇒ ⇒ ⇒ **用户撞墙那一刻就知道怎么改** · ④ 测试 **+4 例**（服务层 3 + API 端到端 1）⇒ ⇒ ⇒ **变异自证**（去掉提示 ⇒ 3 例红） | 2026-12-08 |
| `TODO-262` | **6 个路由各有一份 `_to_http` 副本**用 `message=str(err)` ⇒ ⇒ ⇒ core 风格 `PcsError` 的**消息丢失**（批 K 只修了 `streams.py` 那份）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L）· ⚠️ **实测副本是 16 处，不是 6 处**（台账的「6」来自 `grep "message=str(err)"` 的**字面命中** ⇒ 另 **10 份**是多行写法）· ① **止血**（一处修 ⇒ 全网生效）：`app/core/errors.py::PcsError.__str__` 回落 `self.message`（`PcsError` 的**权威字段`）⇒ ⇒ ⇒ core 风格 `args` 为空 ⇒ 默认 `str()` = **""** ⇒ 消息被抹掉 ⇒ ⇒ ⇒ 用户收到 `{"code": "SIM_IMPORT_BLOCKED", "message": ""}` ⇒ ⇒ ⇒ **闸拦住了却不告诉用户为什么拦** ⇒ ⇒ ⇒ service 风格行为**逐字不变**· ② **收敛**：`app/api/v1/_errors.py::to_http_error(err, *, default_code, default_status)`（消息取 `err.message` 再回落 `str(err)`）⇒ **15 个路由**删本地副本 ⇒ 改**别名导入** `from app.api.v1._errors import to_http_error as _to_http` ⇒ ⇒ ⇒ **~91 个调用点零改动**；`cost_est.py` 保留**薄包装**（自己的默认码）· ③ 测试 **+42 例**（含 **AST 棘轮**「只剩一份定义」+ 「每个路由模块都用共享件」+ 端到端信封）⇒ ⇒ ⇒ **变异自证 5 处实测全红** | 2026-12-08 |
| `TODO-263` | Excel `Phase` 列的**合法取值词表没有任何文档列举**（含 MIXED / 中文写法是否合法）⇒ ⇒ ⇒ 批 K 在代码里归一 L/V/S，但**词表本身**待产品口径 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D2 = 额外允许中文**）· ① **新模块 `app/services/phase_vocab.py`** = **唯一**词表（`L/V/S` + `LIQUID/VAPOR/SOLID` + **中文 气相/液相/固相** ⇒ 映射到 `StreamPhase` 的词）⇒ 解析层与落库层**共用** ⇒ ⇒ ⇒ **不再漂移**（批 K 的 bug-2307 就是两层漂移的产物）· ② **`M`/`MIXED` 故意不在词表内**（Excel **没有两相组成列** ⇒ 混相无法用 Excel 表达 ⇒ 显式报错 ⇒ **不静默丢**）⇒ 显式记在 `OUT_OF_VOCABULARY_KNOWN` ⇒ **免得后人顺手补上**· ③ 两层**策略有意不同**（解析层认不出 ⇒ **原样保留** ⇒ 落库层记 `raw_phase`；落库层认不出 ⇒ `None` + `raw_phase` + 警告）⇒ ⚠️ **中文必须在解析层就归一** ⇒ 否则 `raw_phase` 里会出现「其实合法」的值 · ④ **文档列举**：手册 §3.2.2 + NOTE §4 + Excel 模板「模板信息」sheet 新增 `phase_vocabulary` 行 · ⑤ 测试 **+49 例**（含 **AST 静态棘轮**「`excel_parser` 不得再持有自己的表」+ 「`_phase_norm` 必须委托 `phase_vocab`」）⇒ ⇒ ⇒ **变异自证 3 处实测全红**（删中文 10 红 · 塞回本地表 1 红 · 停止委托 5 红） | 2026-12-08 |
| `TODO-265` | 基准大气压**快照列不暴露到 API** ⇒ ⇒ ⇒ 用户看不到每行基准（批 M · 刻意不改契约的代价）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N**）· ① `StreamResponse.atmosphere_pa` + `StreamStatePointResponse.atmosphere_pa`（**可选 · 可空** ⇒ 存量 `NULL` 行**不会 500**）⇒ ② ⚠️ **零业务代码改动** —— 响应 dict 早就按 ORM 列全量塞了 ⇒ 只要 schema 声明字段就透出 ③ **滚 baseline**（`openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts`）④ 前端物流列表加「**基准 (kPa)**」列（`null` ⇒ 「—」= **未钉死**，不是「标准大气压」）+ CSV 导出同列（屏幕与导出一致）⑤ 测试 **+5 例**（物流详情/列表/状态点 + 契约棘轮「**不得必填**」） | 2026-12-08 |
| `TODO-266` | 改 BEDD 气压后项目内会有「**两种基准的行**」⇒ ⇒ ⇒ 语义选择题（批 M · 每行自解释 vs 禁止改气压）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N** · **裁决 = 可接受**（现状即设计））· ① 理由：候选②「禁止改 BEDD 气压」= **限制用户**（错值永远改不掉）+ 有存量后锁死 ⇒ ⇒ ⇒ **须先写计划 + 用户批准** ⇒ 本批**不做**；快照语义（候选① · 批 M）= 每行自解释 · 可审计 ② **可见性**由 TODO-265 提供 ⇒ ⇒ ⇒ 「两种基准并存」不再是暗事（用户能看出「这行的基准 ≠ 项目当前基准」）③ `app/services/atmosphere.py` docstring 改写「⚠️ 批 M 的残留」⇒ 记「**已裁决：接受并存**」+ 反向改动 = 候选② ④ 手册加一节「每行基准」 | 2026-12-08 |
| `TODO-267` | `calc_merkel_kav_l` / flash saturation helpers **零生产调用方** ⇒ ⇒ ⇒ 参数化是**为将来接线**（批 M）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N** · **接线**）· ① ⚠️ **实测平反 flash 三个 helper**：「零生产调用方」是**设计意图**（模块 docstring 明写「供 psychro 单元测试引用」+ **V1.2 D2 接口冻结**）⇒ 且**生产路径已有**（psychro 自己的 `saturation_water_content_service`）⇒ ⇒ ⇒ 接进生产 = **造第二条重复路径** ⇒ ❌ **不接** ⇒ 改为在 docstring 里**明确标注**「stub · P6-18 之前 · 无生产调用方是设计意图」② ✅ **merkel 真接线**：新增 `POST /api/v1/cool-tower/merkel`（`MerkelRequest` / `MerkelResponse`）⇒ **基准大气压取项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ 响应回显 `atmosphere_pa` ⇒ ⇒ ⇒ `calc_merkel_kav_l` **有了生产调用方** ③ 测试 **+5 例**（端点 200 / **非标准基准 ⇒ 结果不同** / 422 / 401 / 契约里有这个端点）④ ⚠️ **台账里「Excel 饱和水含量」是误写** —— 全仓**没有**饱和水含量的 Excel 导出（只有 heat 的 HTRI Excel 解析）⇒ 不追 ⑤ 附带登记 **TODO-268**（psychro 饱和水含量端点/页面不接项目 BEDD 基准） | 2026-12-08 |
| `TODO-268` | psychro 饱和水含量端点/页面**不接项目 BEDD 基准** ⇒ ⇒ ⇒ 用户手填气压（默认 101.325）⇒ ⇒ ⇒ 与「基准接项目 BEDD」的批 L 口径不一致（批 N 登记）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 O** · **接线**）· ① 请求加**可选** `project_id` + `pressure_kpa` 改成**可选可空**（`float|None = None`）⇒ **优先级 = 显式 `pressure_kpa` > 项目 BEDD > 标准 101.325**（⚠️ **老调用方不传 ⇒ 结果逐字不变**）· ② 响应回显 `atmosphere_pa`（Pa）+ `atmosphere_source`（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）⇒ 批 N 的教训（可审计的数据必须接口层可见）· ③ **传了 `project_id` ⇒ 一律走项目守卫**（无权 404「Project not found」）⇒ 否则本端点会变成**项目存在性探测器**· ④ `app/services/atmosphere.py` 加 `bedd_pressure_kpa`（**不回落标准** ⇒ 能分辨「项目填没填」）+ `resolve_atmosphere_basis`（`(Pa, 来源)`）⇒ `resolve_atmosphere_pa` 改为委托（既有调用方零影响）· ⑤ 前端加「**用项目 BEDD 基准气压**」勾选框（勾 ⇒ 不发 `pressure_kpa`、发 `project_id`）+ 结果卡显示**生效基准**与来源· ⑥ 测试 **后端 +8**（默认 / 显式 / 项目 BEDD / 无气压回落 / **显式压过项目** / **无权 404**（⚠️ 用 `strict_client` —— `client` fixture 把守卫 mock 成永远 True ⇒ 守卫测试**恒绿**）/ 授权 200 / 契约棘轮「`pressure_kpa` **不得必填**」）**前端 +4**（请求形状 ×2 · 无项目报错 · 显示生效基准）⇒ ⇒ ⇒ **变异自证 4 处实测全红**· ⑦ **零迁移**（纯计算端点 ⇒ 基准是**当次计算的输入**，不是**行的属性** ⇒ 不需要快照列）· ⑧ ⚠️ **登记**：批 N 的 merkel 端点**缺一条真守卫用例**（它的 200 用例走 `client` ⇒ 守卫被 mock） | 2026-12-08 |
| `TODO-264` | 基准大气压**事后可改** ⇒ ⇒ ⇒ 历史存量 `MPaG` 的**含义静默漂移**（同一个数在改之前/之后代表不同的绝对压力）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 M** · **候选①「写入时钉死基准」**）· ① **快照列** `atmosphere_pa`（Float · nullable）落 `streams` + `stream_state_points`（迁移 `p10_014`）⇒ `NULL` = 未钉死（存量行）⇒ 读时回落项目当前基准 ⇒ **零行为变化**· ② ⚠️ **迁移只加列、不回填**（迁移不能 import app 代码）⇒ 回填 = **独立幂等脚本** `scripts/backfill_atmosphere_pa.py` ⇒ ⇒ ⇒ **每环境上线前跑一次**（`docs/deploy-prerequisites.md` ⑤）· ③ **写路径钉死**：create / update（**`press` 变了才重钉**）· 状态点 ×2 · 出口流 · 管道链 ⇒ ④ **读路径**唯一读法 = `row_atmosphere_pa(row, fallback)` ⇒ ⑤ **基准沿物流链继承**（状态点继承父物流 · 出口继承源流 · 管道链用源流）⇒ ⇒ ⇒ 同一条链上不出现两个基准· ⑥ **导入预览条目带 `atmosphere_pa`** ⇒ 提交按**预览时的基准**落库（顺带闭批 L 遗留 #2）· ⑦ ⚠️ **加列不碰任何 hash**（`streams` / `stream_state_points` 的 `record_hash` **恒为空串** · `compute_record_hash` 只用于 7 张计算结果表）⇒ ⇒ ⇒ 409 编辑锁 / 签署基线**不受影响**· ⑧ 测试 **+28 例**（`tests/services/test_atmosphere_snapshot.py` 15 + `tests/alembic/test_p10_014_streams_atmosphere_pa.py` 10 + `tests/services/cool_tower/test_merkel.py` 3）⇒ ⇒ ⇒ **变异自证 11 处实测全红**· ⑨ **快照列刻意不暴露到 API** ⇒ **契约零变化** ⇒ 不滚 baseline · 前端零改动 ⇒ ⇒ ⇒ **代价 = 用户看不到每行基准** ⇒ 登记 `TODO-265` · 改 BEDD 气压后「两种基准的行」⇒ 登记 `TODO-266` · merkel / flash helpers 零生产调用方 ⇒ 登记 `TODO-267` | 2026-12-08 |
| `TODO-255` | **规格已定 · 实现债**：PCS **无字母版**（A/B/C）产出者 ⇒ ⇒ ⇒ SUP-004 §3.1 已有词表，缺的是**产出器** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· ① **新模块 `app/services/revision_sequence.py`**（**纯函数** · 零 `app.*` import ⇒ 不触分层棘轮）⇒ `parse_rev` / `next_rev` / 目的分类（`ALPHA_PURPOSES` 4 值 · `FORMAL_PURPOSES` 6 值 · `AS_BUILT` / `INFORMATION_ONLY` / `VOID`）⇒ `deliverable_service._next_rev` 改为**委托**⇒ ⇒ ⇒ 产出 `A`/`B`/`C`… · `1A` · `1-INFO` · `1R` · 正式段按**全部历史行的数字高水位 + 1** ⇒ ⇒ ⇒ ② ⚠️ **`'0'` 是「草稿位」不是 rev** ⇒ 开发段首版是 `A`（**不是** `0A`）⇒ SUP-004 §3.2 的「0 → 0A」形状在 PCS 里**不可达**（裁决 D-3）⇒ ③ **项目级配置三列全部有消费方**（`allowed_purposes` ⇒ 409 `VERSION_PURPOSE_NOT_ALLOWED` · `skip_alpha_versions` ⇒ 409 `VERSION_ALPHA_DISABLED` · **新列** `special_suffixes` ⇒ `R` 后缀）⇒ **死配置**变**活配置** ⇒ ④ ⚠️ **旧词表必须先迁移清掉**（`DRAFT`/`PUBLISHED`/`CHANGE_NOTICE` **不在 13 值里** ⇒ 一旦开始消费 ⇒ 历史项目**把所有签发全拒**）⇒ 迁移 `p10_012` 把旧值置 **NULL**（**不删行**）⇒ ⑤ ⚠️ **三个新闸的位置 = 契约**（`new-guard-must-not-steal-existing-error-code.md`）⇒ 放在**幂等探针之后 + 状态闸之后** ⇒ 既有码 `DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE` **永远先赢** ⇒ 既有前端分支**零影响**（有专门的钉住用例）· ⑥ 测试 **+42 例**（序列器纯函数 25 · 版本序列/闸 17）⇒ ⇒ ⇒ **变异自证 8 处实测全红**（删 rev 分类 11 红 · 退回 `max(numeric)+1` 9 红 · 去 allowed_purposes 消费 1 红 · 去 skip_alpha 消费 1 红 · 去 VOID 闸 1 红 · 去 `-INFO` 3 红 · 去客户批准闸 1 红 · 闸挪到探针前 1 红）· ⑦ 契约变化（`DeliverableResponse` +2 可选字段 + `current_rev` 描述 + 模板 `VersionSequenceConfig` 换 13 值词表 + 新 `special_suffixes`）⇒ baseline 已滚 · 前端类型已重生成 | 2026-12-08 |
| `TODO-256` | **规格已定 · 实现债**：PCS **无「X = Issued for Void / Cancellation」**的版本产出 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· **用户裁决 D-1 = 不产 X 版**（2026-12-07）⇒ ⇒ ⇒ 落地三件：① **`issue` 拒 `VOID` 目的** ⇒ 409 `DELIVERABLE_VOID_NOT_ISSUABLE` ⇒ **零版本行**（用例断言「被拒的签发不许留下版本行」）⇒ ② **作废附记** `deliverables.void_note`（Text）⇒ `cancel_change_notice` 写入「原因 + 操作人 + 时间戳」⇒ **审计留痕**（审计行**已有** ⇒ 附记是**给人看的**那一份）· ③ **进契约**（`DeliverableResponse.void_note` 可选字段）⇒ baseline 已滚 · ④ ⚠️ **理由**（照写进 `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` §1 D-1）：PCS 的作废是**撤销**语义（撤销**不产生新文件**）⇒ 而标准 X 是**发布**语义 ⇒ 强行合并会让「撤销」看起来像「发了一版」⇒ 反而更容易对不上账 ⇒ ⇒ ⇒ **PCS 现有 `sign_status = OBSOLETE` 已能表达「这版作废了」** ⇒ X 版带来的**新增信息量**只有「谁批的作废」⇒ ⇒ ⇒ **不产** · ⑤ **测试 +2 例**（附记含原因 + 操作人 · cancel **不增版本行**且状态置 `OBSOLETE`）⇒ ⑥ **差异登记**：SUP-004 §3.1 的 `allow_void: true` 在 PCS 里**不实现**（口径写进 SPEC 修订登记文档） | 2026-12-08 |
| `TODO-257` | **规格已定 · 实现债**：REF-STD-0038 ↔ SUP-004 ↔ PCS **三方对照表已出** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· ① **对照表 17 行**（`docs/revision-sequence-gap-analysis.md`）已**逐行更新到批 I 的终态**（T-01 / T-06 / T-10 / T-14 / T-15 / T-16 ⇒ ✅ 已闭）⇒ ② **三个裁决点全部裁完**（2026-12-07 用户裁决）：**D-1** 不产 X 版（⇒ TODO-256 闭）· **D-2** Rev 0 **不 trim**（⇒ 照 SUP-004 §3.2「可选 · 默认 false」**确认合规** ⇒ 不改代码）· **D-3** 正式 rev **从 `'1'` 起**（`'0'` = 草稿位）⇒ 差异**只登记**（不改代码）⇒ ⇒ ⇒ **SPEC 修订登记**：`docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md`（**七处口径差异**逐条写清「SPEC 怎么写 · PCS 怎么做 · 为什么」）⇒ ③ ⚠️ **批次方案统一**（本条原来在正文里另写了一套 `B-1~B-5` ⇒ 与对照表 §五**两套编号**）⇒ **以批 I 为准**重写为 `I-1~I-5` + 遗留 `B-5` ⇒ **两份文档不再打架** ⇒ ④ **遗留工程债**（**只登记不夹带**）：`T-08`/`B-5`（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ 矩阵选择是大改 ⇒ **须先写计划 + 用户批准**）· `T-02`（A 的语义随项目变 ⇒ PCS 单目的字段能否承载 ⇒ **未裁决**）· §3.5 其余 5 项配置（`alpha_start`/`numeric_start` 与 D-3 **相冲** ⇒ **不做成配置项**）· 版本代码**手动指定**（§3.2）⇒ 全部登记在对照表 §七 | 2026-12-08 |
| `TODO-251` | PG 车道的 ws 用例 **无接收超时** ⇒ ⇒ ⇒ Redis 抖动 ⇒ ⇒ ⇒ **整条车道挂死** ⇒ ⇒ ⇒ 批末闸门「跑不完」⇒ ⇒ ⇒ 「车道绿不绿」不可判定 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **实测复现两次**（批 H 夜里连挂 2 次：41 线程全在 `futex_do_wait` · CPU 0 · `pg_stat_activity` 无阻塞会话 ⇒ ⇒ ⇒ 挂点在**等 Redis 消息**、不在 DB）⇒ ⇒ ⇒ **间歇性** ⇒ ⇒ ⇒ 一次绿**证明不了**它不会挂 · ② **修法 = 接收端有界**：新增 `_receive_json_with_timeout()`（**daemon 线程** + `join(timeout)`；⚠️ 不用 `ThreadPoolExecutor` ⇒ 它的线程在解释器退出时被 join ⇒ 卡住的接收会让**整个 pytest 进程**也挂死）⇒ 超时即 **fail**（不是 skip ⇒ 不是假绿）· ③ ⚠️ **架构棘轮**（`tests/architecture/test_ws_receive_must_be_bounded.py`）：`receive_json()` **只许**出现在该 helper 内 ⇒ ⇒ ⇒ 裸调用即红（AST 扫 `tests/**`）· ④ **行为守卫**（默认车道可跑 · 不需要真 Redis）：假 ws 永不返回 ⇒ ⇒ ⇒ 必须 10s 内**抛错**而不是挂起 · ⑤ **车道兜底**：`scripts/pytest_pg.sh` 加**墙钟超时**（`PG_LANE_TIMEOUT` 默认 600s = 正常一轮的 8 倍）⇒ ⇒ ⇒ 挂死 = **判红**（RC 124）而不是无限等待 ⇒ E2E 车道 `exec` 进它 ⇒ 两条车道**都**覆盖 ⇒ ⑥ ⚠️ **`pytest-timeout` 装不了**（装外部包需用户授权 ⇒ 本批**不装**）⇒ ⇒ ⇒ 兜底改用仓内的墙钟超时 · ⑦ **变异自证**：退回裸 `ws.receive_json()` ⇒ 棘轮 **2 例红** · 去掉超时判定 ⇒ 行为守卫 **1 例红** · `PG_LANE_TIMEOUT=1` ⇒ 车道 **RC=1 判红**（不是挂死）· ⑧ **Redis DB 9 实测干净**（0 keys · 无残留频道）⇒ ⇒ ⇒ 陈旧状态**不是**本次的成因 | 2026-12-07 |
| `TODO-252` | `issue()` 可把 **APPROVED** 的交付物**降回 PENDING**（换 `version_purpose` 即绕过幂等闸）⇒ ⇒ ⇒ 单与记录对不上 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **不是竞态**（批 E 的 D 锁挡不住「次序错误」）⇒ ⇒ ⇒ 修法 = **状态闸**（不是锁）· ② ⚠️ 闸**放在幂等探针之后** ⇒ ⇒ ⇒ 同 purpose 的重复请求仍返**原码** `DELIVERABLE_ALREADY_ISSUED` ⇒ ⇒ ⇒ **契约零变化**（放在探针**之前**会改掉既有错误码 ⇒ 那是**破坏契约**）· ③ **只拦终态**（`APPROVED` / `OBSOLETE` ⇒ 409 `DELIVERABLE_NOT_REISSUABLE`）· `DRAFT` 仍可签发 · `PENDING` **仍可换 purpose 再签发**（rev 递增 · 既有 `test_second_purpose_gets_rev_two` 不变）· 退回 `DRAFT` 后**仍可再签发** ⇒ ⇒ ⇒ **闸不许过拦** · ④ **契约零变化**（409 码已在 `WORKFLOW_ERRORS` 声明 ⇒ 不滚 baseline）· ⑤ 测试 **+8 例**（`tests/services/test_deliverable_reissue_state_gate.py`）：终态拒绝（**换 purpose** ⇒ 幂等闸**不命中** ⇒ ⇒ ⇒ **只有状态闸能拦住** ⇒ ⇒ ⇒ 本条的关键鉴别力）· 拒绝**不留痕**（无版本行 · 状态不变 · `current_rev` 仍 `"0"`）· 同 purpose 仍返**原码**（⇒ 证明闸在探针**之后**）· 三条**正向对照** ⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ **4 例红** · 闸挪到探针**之前** ⇒ 「原码」例红 · ⑥ ⚠️ **本批的取舍**：拦下「已批准后换 purpose 再签发」⇒ ⇒ ⇒ 想重发须**重开被绑定的记录**（`CHECKED` → `CHANGED`）⇒ ⇒ ⇒ **无此机制** ⇒ ⇒ ⇒ 登记 **TODO-258**（产品裁决） | 2026-12-07 |
| `TODO-253` | `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ 记录状态闸读陈旧行 ⇒ ⇒ ⇒ 可能复活已作废的记录 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **成因不是竞态** ⇒ ⇒ ⇒ 是 `db.get` 命中 **identity map** 里已有实例 ⇒ ⇒ ⇒ 返回**旧副本、从不重查** ⇒ ⇒ ⇒ 并发下另一事务已把记录作废（`OBSOLETE`），本处仍按旧值判 `CHANGED` ⇒ ⇒ ⇒ **无条件写 `CHECKED`** ⇒ ⇒ ⇒ **复活一条已作废的记录** ⇒ ⇒ ⇒ ⇒ ⇒ **只加锁不重读 = 白锁** ⇒ ⇒ ⇒ 必须 `populate_existing=True`（ADR-0053 **D2 铁律 C-1**）· ② **共用核心** `app/db/locking.py::build_record_for_update_stmt`（零 `app.*` import ⇒ **不新增分层边**）⇒ ⇒ ⇒ `close_on_approved` 与 `records_actions._locked_select` **共用同一句** ⇒ ⇒ ⇒ 不再各写各的 · ③ ⚠️ **绑定定序**（按 `(record_type, str(record_id))` 排序 ⇒ 两条变更单绑同一批记录时**永远同序**被锁 ⇒ ⇒ ⇒ 不互等 ⇒ 不死锁）· ④ **ADR-0053 已更新**：**D1** 补 `D → V → 记录行` 的**无环证明表**（记录行**无出边** ⇒ **叶子** ⇒ 绕不回 ⇒ 无环）· 「限制」段那条 ~~不加锁~~ **划掉** ⇒ 宣称本路径**已合规**（形状 = D3）· 「记录行必须保持**叶子**」写进 ADR · **证据表**加 `bug-2298` / `bug-2299` · ⑤ 测试 **+4 例**（`tests/services/test_close_on_approved_record_lock.py`）：**接线** spy（打在**消费方**绑定名上 · bug-2131）· **陈旧读守卫**（预读进 identity map + 另一事务 bulk update 改库 ⇒ 必须 409 `CHANGE_NOTICE_RECORD_BAD_STATE` 且**记录不许被写成 `CHECKED`** ⇒ ⚠️ **不需要真并发** ⇒ 默认车道就能跑）· **定序**（故意让**插入序 ≠ 排序序** ⇒ 否则恒绿）· **正向对照** ⇒ ⇒ ⇒ **变异自证**：退回 `db.get` ⇒ **3 例红** · 去 `sorted()` ⇒ 定序例红 · 去 `populate_existing` ⇒ 陈旧读例红 · ⑥ **契约零变化**（码与状态码都是**既有**的） | 2026-12-07 |
| `TODO-254` | `deliverable_versions` **没有** `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ DB 层无兜底 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 G）· ① ⚠️ **条目的前提过宽** ⇒ ⇒ ⇒ 实测：**整串** `(deliverable_id, rev)` 唯一会**误伤合法业务** ⇒ ⇒ ⇒ **用户裁决**「同一交付物内字母 rev 可重复（A1、A2 等）」+ **外部标准 REF-STD-0038《Revision Sequence Standard》**（Reference Organization · **本标准在仓库里首次被引用**）两条独立理由 ⇒ ⇒ ⇒ **落到「部分唯一索引」：只约束「rev 整串是纯数字」**（`uq_deliverable_versions_numeric_rev` ⇒ `WHERE rev ~ '^[0-9]+$'`）⇒ ⇒ ⇒ 依据：标准明说「numerical revisions for finalized versions」+ as-built 的 rev 是「One numerical rev higher than last」⇒ ⇒ ⇒ 数字 rev 唯一是标准自己的不变量；且标准说「At Rev 0 … revisions A, B, C are **deleted from the revision history**」⇒ ⇒ ⇒ 删掉 A 后**可以再发一个新 A** ⇒ ⇒ ⇒ 字母版允许重复 ⇒ ⇒ ⇒ **绝不能**整串约束 · ② 迁移 `p10_010`（`down_revision = p10_009`）**先查重再响亮失败**（照抄 p9_008 的 `RAISE EXCEPTION` ⇒ **不许静默删业务数据**）⇒ ⇒ ⇒ 实测三库 `deliverable_versions` **各 0 行** ⇒ 升级路径不会撞失败分支 · ③ ORM **同批**改（漂移盲区 bug-137）⇒ ⚠️ **必须同时给 `sqlite_where`**（照抄 `report_styles` 的教训：只写 `postgresql_where` ⇒ 单测库比真库**严** ⇒ 「测试红、生产绿」假故障）⇒ ⇒ ⇒ 三库 `alembic check` **各独立进程** RC=0（退出码 255 不是 1）+ 直查库确认索引与 revision · ④ 测试 **+16 例**（ORM/迁移一致性 11 · 运行时 4：数字 rev 重复**拒绝** · 字母 rev 重复**允许** · 跨交付物**允许** · 复合 rev `0A`/`AR` **重复也允许** · **真 PG 车道 1**：真库上数字 rev 重复被拒 + 字母/复合/跨交付物放行 + **两连接并发恰好一个成功** + 直查 `pg_indexes` 验索引带谓词）+ **变异自证**（去 `sqlite_where` ⇒ RF-2 红 · 谓词放宽成 `^[0-9]` ⇒ RF-4 红）· ⑤ **契约零变化** ⇒ 不滚 `openapi-baseline.json`；ORM 变了 ⇒ **滚** `schema_compact_orm.md` | 2026-12-07 |
| `TODO-250` | 锁序 **D → V → 记录行** 只在本仓成立 ⇒ ⇒ ⇒ **没有 ADR/文档**记录 ⇒ ⇒ ⇒ 未来新增加锁点可能成环 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 F · **用户裁决「落 ADR」**）· ① **新建 ADR-0053**（`docs/adr/0053-deliverable-row-lock-order.md`）⇒ 四条决策：**D1 锁序 = 父先子先**（D → V → 记录行；D → Seq）+ **无环的证明义务** · **D2 铁律 C-1**（`with_for_update` 必须带 `populate_existing` ⇒ 唯一入口 `apply_row_lock` ⇒ 棘轮强制）· **D3 「探针 → 判 → 写同一行」必须锁后重判**（只加锁不重判 = 白锁 · 只重读不加锁 = 窗口还在 · 共享写者不得内部加锁）· **D4 写点集合显式登记**（AST 棘轮 R1/R2/R3）⇒ ⇒ ⇒ 含「被否决的替代方案」+「强制手段 ↔ 说明」的漂移风险段（**先改棘轮让它红 ⇒ 再改实现 ⇒ 最后更新 ADR**）· ② 同批**统一报错口径成 409**（用户裁决）⇒ `cancel_change_notice` 探针说「没有开着的单」时：**已关闭**（APPROVED/OBSOLETE）⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**（新增 `_find_closed_notice_for_record` ⇒ **只诊断不写** ⇒ 无交错）；**从来没有**单 ⇒ 仍 404 ⇒ ⇒ ⇒ **契约零变化** · ③ 前端 mock 跟随（`closedNotices` 表 ⇒ 已作废再 cancel 返 409 · 新单取代旧单时清标记）· ④ 测试 **后端 +4 · 前端 +3** + **变异自证**（后端 409→404 ⇒ 2 例红 · 前端码改错 ⇒ RF-1 红）· ⑤ `docs/adr/README.md` 索引 + 审计表第 9 行（**现 41 份**） | 2026-12-07 |
| `TODO-248` | `cancel_change_notice` / `issue` / `create_version_row` 写 `sign_status` **不取 D 锁** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 E · 与 TODO-249 **同批**）· ① **先量写点**（全仓 3 个 `sign_status` 赋值点：`sign_step`（批 D 已持锁）· `create_version_row`（写 PENDING）· `cancel_change_notice`（写 OBSOLETE）⇒ ⇒ ⇒ 真正缺锁的是**两条**：`issue` 与 `cancel_change_notice`）· ② `cancel_change_notice` 在**探针之后、写入之前**按 id **加锁读** `deliverables` 行（`build_deliverable_for_update_stmt` ⇒ `populate_existing` ⇒ 不被 identity map 的旧副本遮蔽）⇒ ⇒ ⇒ **锁后重判**状态 ⇒ 不在 DRAFT/PENDING ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**（⚠️ 这个码此前**只在 docstring 里承诺过、从未被 raise 过** ⇒ 本批让它成真）⇒ ⇒ ⇒ 「作废」与「签署」**严格互斥**（谁后到谁看到对方的结果）· ③ **契约零变化**（404 探针口径不变 · 409 已由 `WORKFLOW_ERRORS` 声明）· ④ **架构棘轮** `tests/architecture/test_deliverable_sign_status_writes.py`（R1 写点集合 + R2 三个持锁函数 + R3 `create_version_row` 的调用方只有两个 ⇒ ⇒ ⇒ 「写 `sign_status` 的路径要么持 D 锁，要么写本事务新建的行」由**结构**保证）· ⑤ **PG 车道新文件**（真 PG · 隔离 schema · 两个连接）⇒ 并发作废只有一个成功 + **竞态下 APPROVED 不被覆盖成 OBSOLETE** · ⑥ **变异自证**（去锁 ⇒ 默认车道红 + PG 车道红：实测 `RACE: VOIDED` / `RACE_FINAL: OBSOLETE`）· ⑦ **口径差异**（探针路径仍 404 / 竞态路径 409）**只登记不统一**（⇒ 计划 §六·5） | 2026-12-07 |
| `TODO-249` | `issue()` 把 `sign_status` 置 PENDING **不锁 D** ⇒ ⇒ ⇒ 两个并发 `issue` 可能互相覆盖 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 E · 与 TODO-248 **同批**）· ① `issue` 的 `get_or_404`（`db.get`）⇒ 换成 `build_deliverable_for_update_stmt`（`FOR UPDATE` + `populate_existing`）⇒ ⇒ ⇒ 幂等探针 / `_next_rev` / `sign_status = PENDING` 三处在**同一个锁窗口**内 ⇒ ⇒ ⇒ 第二个 `issue` 要等第一个提交 ⇒ ⇒ ⇒ 醒来后**重读**到已提交的版本行 ⇒ ⇒ ⇒ 幂等闸命中 ⇒ ⇒ ⇒ **409 `DELIVERABLE_ALREADY_ISSUED`**（而不是产出第二个同 rev 版本）· ② **错误码与文案与原 `get_or_404` 逐字相同** ⇒ ⇒ ⇒ **零 API 契约变更**· ③ **锁序 D → Seq**（取号走 `next_value` 的行锁）⇒ ⇒ ⇒ 父先子先 · 全仓**没有**「先取号再锁已存在交付物」的路径 ⇒ ⇒ ⇒ **不成环** · ④ `create_version_row` **不加锁**（它是 `create_change_notice` 的公共件 ⇒ 加锁会把**本事务新建**的行刷新掉）⇒ ⇒ ⇒ 它的安全性改由**棘轮 R3** 钉住（调用方只有 `issue`（持锁）与 `create_change_notice`（写新行））· ⑤ **PG 车道**（真并发两个 `issue` ⇒ 实测**只有一个成功** + **只产出一行版本**）· ⑥ **变异自证**（去 D 锁 ⇒ 默认车道红 + PG 车道红：实测 `ISSUE_RESULTS: OK:1,OK:2` ⇒ **两个都成功**）· ⑦ **只登记不修**（`issue` 把 APPROVED 降回 PENDING ⇒ ⇒ ⇒ TODO-252） | 2026-12-07 |
| `TODO-230` | `sign_step` 的 `deliverable.sign_status` 闸读的是**陈旧**行 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D · TODO-233 同批）· ① **先量死锁面**（全仓 4 处加锁点全列 ⇒ **今天没有任何路径锁 `Deliverable` 行** ⇒ 新增的是**新边**不是反转既有边 ⇒ **无环**）· ② 新增 `build_deliverable_for_update_stmt`（走 `apply_row_lock` ⇒ `FOR UPDATE` + `populate_existing=True`）⇒ `sign_step` 用**持锁读**替换 `get_or_404` ⇒ 闸读**锁定后**的行 ⇒ 闸与写**原子**（错误码不变 ⇒ **零 API 契约变更**）· ③ **锁序 D → V → 记录行**（父先子先）· ④ **归属校验并进加锁语句的 WHERE**（⇒ TODO-233 结构上闭）· ⑤ 测试：默认车道 **+6 例**（方言级 `FOR UPDATE` + **单独**断言 `populate_existing` + 接线 spy（消费方绑定名 · bug-2131）+ **陈旧读行为守卫**（预读 + 另一事务改库 ⇒ 409 `SIGN_STEP_NOT_IN_APPROVAL`）+ 归属 404）· ⑥ **PG 车道新文件** `tests/services/test_deliverable_sign_step_pg.py`（真库 · 隔离 schema · 三个交付物各管一件事）⇒ 四条判据（`BLOCKED` / `SECOND_SIGNER` / `SIGS` / `FOREIGN_VERSION`）· ⑦ **变异自证**（去 D 锁 ⇒ 红；去 `deliverable_id` 谓词 ⇒ 红）· ⑧ **不锁** `cancel_change_notice` / `issue` / `create_version_row`（⇒ TODO-248） | 2026-12-07 |
| `TODO-233` | `sign_step` **先锁后查归属** ⇒ 与「访问检查早于加锁」相悖 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D · 与 TODO-230 **同批**）· ① `build_version_for_update_stmt(version_id, deliverable_id)` 的 WHERE **同时**含 `deliverable_id` ⇒ ⇒ ⇒ 归属校验**结构上不可能**落在锁窗口**之后**（不再是 `stream_batch_service.py:258` 那种**锁序侧信道** · bug-2148）· ② ⇒ ⇒ ⇒ 不属主的版本行**根本不会被锁**（PG 只锁通过 WHERE 的行）⇒ 未授权者无法拿别人的 `version_id` 把别人的行锁住 · ③ 断言：编译后 SQL **同时**含 `version_id` 与 `deliverable_id` + **行为**（外属版本 ⇒ 404 `SIGN_STEP_NOT_FOUND` 且**不产生任何写入**）+ **PG 车道**（连接 A 锁 B 的版本行 ⇒ 连接 B 用 (D_C, V_B) 签 ⇒ **不阻塞** ⇒ 立刻 404）· ④ **变异自证**（删掉 `deliverable_id` 谓词 ⇒ PG 用例红） | 2026-12-07 |
| `TODO-014` | 设备联动「设备同步中」前端标记 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 A · ① 后端 `EquipListResponse` 加 `actual_data_status`（必填枚举）+ `source_sign_status`（可空枚举）—— 补上「第二个事实」· ② 新增 `get_source_sign_statuses` **按模块分组** ⇒ 查询数 ≤ 8 且**与行数无关**（禁 N+1）· ③ 前端「同步」列三态（需重算 / 同步中 / —）· ④ 契约产物 + baseline 已滚 · ⑤ 后端 +7 例（裸值断言 + N+1 棘轮）+ 前端 +4 例 · ⑥ **不修传播**（TODO-238）· **不编造 5 分钟到期**（无数据源）· **不做发布期**（TODO-240）） | 2026-12-06 |
| `TODO-034` | Excel 导入模板版本管理 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 B · ⛔ 动手前实测推翻前提：**下发的模板今天根本导不进去**（模板 `Temperature (°C)` vs parser `Temp (°C)`）⇒ ① 模板表头对齐 **spec §2.2** + 加「模板信息」sheet（`template_version=1`）· ② parser 加**列名别名表** ⇒ **存量文件继续可导** · ③ 版本**从文件里读**（不放在请求表单 ⇒ 校验不可绕过）· ④ 不兼容 ⇒ **422** `STREAM_TEMPLATE_VERSION_MISMATCH`（⚠️ 端点原来只 catch `ValueError` ⇒ 会漏成 500 ⇒ 已补 `except PcsError`）· 无版本 ⇒ **警告但接受** · ⑤ 落库（迁移 `p10_009` + 同批改 ORM ⇒ bug-137）· ⑥ 测试 **+14 例**（含**往返**）· ⑦ **三库各独立进程**核对迁移（`pcs` / `pcs_test` / `pcs_pgtest`）+ 直查列存在 + `alembic check` RC=0）· ⑧ **不做** semver / 前端 / 多余列硬失败（⇒ TODO-243 / TODO-244）） | 2026-12-06 |
| `TODO-035` | 物流校验规则 22 条补全 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 C · ⛔ **动手前实测推翻前提**：条目点名的「饱和蒸汽压/临界压缩因子/Cv 边界/热力学一致性」**不在这 22 条里**（22 条 = spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08）⇒ 且旧实现**只有 4 条 PRX**、且读的「out 侧」**实为 inp 侧** ⇒ 语义是错的 ⇒ ⇒ ① **扩展点 = 模块级规则元组** `PROII_RULES`（`app/services/proii_rules.py` · 22 条）· ② `resolve_proii_import` **签名扩成带原文**（`inp_text` / `out_text` / `out_sections`）· ③ **parser 补 out 侧解析**（`mass_balance` / `unit_summary_index` / `stream_summary` / 修好 `component_data` 从来解析不出行 + banner 容错）· ④ **接上 `preview_proii`**（并入既有 `conflict_report` ⇒ **零 OpenAPI 变更**）· ⑤ 测试文件 **52 例**（22 条各一正一负 + **棘轮**「22 个 rule_id 全在册且各被命中」+ 真实样本冒烟 + 接线 + 合并统计）· ⑥ 文档修正（close-report 的**假闭环声明** + AUDIT-V2 的 `0/14`/`0/8` 与 PRX-V05 严重度）· ⑦ **只接预览**（⇒ TODO-245）· **不做** 传播/unit_id 债（⇒ TODO-246）· 压力单位歧义（⇒ TODO-247）） | 2026-12-06 |
| `TODO-032` | 真库用例的「车道归属」与 `db_session` 化 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 8 + 批 9 · ① 新建 `pcs_test` 真库车道 ⇒ ⇒ 22 文件 / 50 个「从不跑」的用例**第一次真跑**（99 passed / 0 skipped）· ② 默认车道不再写开发库（AST 棘轮 3 条规则）· ③ 守卫收敛到 `tests/lane_guards.pcs_test_only` · ④ 并发 advisory lock 用例 ⇒ ⇒ 给了它**真 PG 的 session 对**（两个独立连接 + 真 `pg_advisory_xact_lock`）· ⑤ `template_version_seq`（**全局** max+1）不再被推高（用例自清理 + 断言 max 回到原值）· ⑥ 顺带修「引擎活过 event loop」缺陷） | 2026-12-06 |
| `TODO-004` | CORS middleware 已挂载（2026-10-06） | 2026-10-06 |
| `TODO-006` | 认证端点限流 + 登录审计（2026-10-07，`d196daa`） | 2026-10-07 |
| `TODO-007` | JWT 过期 / 无效已细分（2026-10-07，`d196daa`） | 2026-10-07 |
| `（批次汇总）` | 10 张计算表主键 rename（2026-10-08 核实关闭） | 2026-10-08 |
| `TODO-041` | antd `dataIndex` 是类型闸的洞（2026-10-19 修完） | 2026-10-19 |
| `TODO-042` | 遗留两项：✅ 已闭环（2026-10-19） | 2026-10-19 |
| `TODO-052` | `workflow_progress` 表名在两个规格里有互不相容的定义（✅ 已裁决 2026-10-20） | 2026-10-20 |
| `TODO-053` | `workflow_progress` 实际 10 个业务字段，比 SPEC 列的 8 个多 2（🟡 已知偏差） | — |
| `TODO-054` | 记录侧「多级批准」的角色链无定义来源（2026-10-27 落地，P9B-2 · T2） | 2026-10-27 |
| `TODO-057` | ADR-0047 §① 的第三个观测写入点（变更单）（2026-10-26 落地，P9A-DLV-007 同批） | 2026-10-26 |
| `TODO-058` | `RECORD_TYPE_REGISTRY` 的语义未定 + 列完整性无契约（✅ 已裁决 2026-10-20） | 2026-10-20 |
| `TODO-059` | 签署矩阵的 `sign_role` 是**全局角色**，与 `user_projects.role_in_project` 语义不对称（✅ 已被 ADR-0050 取代） | 2026-10-20 |
| `TODO-060` | `record_type` 两套词表（类名 vs 表名）→ 收敛为注册表键（2026-10-20 修完） | 2026-10-20 |
| `TODO-061` | `CostEstResult` 无 `project_id` ⇒ 编辑面零项目隔离（2026-10-20 修完） | 2026-10-20 |
| `TODO-065` | `GET /deliverables/{id}/progress` 聚合端点（2026-10-27 落地，P9B-2 · T0） | 2026-10-27 |
| `TODO-066` | 编辑审计缺**按项目守卫**的读端点（2026-10-27 落地，P9B-2 · T1） | 2026-10-27 |
| `TODO-067` | P9B-1 最终评审的 **7 条 deferred minor**（2026-10-27 全部闭环，P9B-2 · T9） | 2026-10-27 |
| `TODO-068` | 变更申请**无 HTTP 入口**（2026-10-26 落地，P9A-DLV-011 T4） | 2026-10-26 |
| `TODO-069` | 「一条记录同时只有一张变更单」是**新增业务约束**（2026-10-26 落地）⇒ ⇒ ⇒ ⚠️ **2026-12-08 批 K · K-7**：与「交付物**重发一版**」（TODO-258 · 裁决 D-4 = 不做）**冲突已登记** ⇒ ⇒ ⇒ 现行口径 = **本约束仍生效**（409 `CHANGE_NOTICE_ALREADY_EXISTS` / `DELIVERABLE_NOT_REISSUABLE`）⇒ ⇒ ⇒ 替代路径 = 「作废后另开一单」（版本号不连续）⇒ ⇒ ⇒ **将来若要支持重发 ⇒ 必须先写计划 + 用户批准**（动旧裁决）⇒ ⇒ ⇒ 冲突详情：`docs/PCS-NOTE-TODO-069-变更单唯一性与重发-2026-12-08.md` | 2026-12-08 |
| `TODO-070` | `signature_matrices` **无管理面**（2026-10-26 落地，P9A-DLV-011 T3） | 2026-10-26 |
| `TODO-071` | `project_signature_matrix_bindings` 缺 (project_id, module) 唯一约束（2026-10-26 落地） | 2026-10-26 |
| `TODO-072` | `steps_json` **校验器**缺失（2026-10-26 落地，P9A-DLV-011 T3） | 2026-10-26 |
| `TODO-073` | 变更单编号**可读**（走编号模板）（2026-10-27 落地） | 2026-10-27 |
| `TODO-074` | 签署矩阵**同名同状态**不许存在两份（2026-10-27 落地） | 2026-10-27 |
| `TODO-075` | `change_resolved_by` 只由「关记录」那步写（2026-10-27 落地） | 2026-10-27 |
| `TODO-076` | 工作区类型门禁覆盖 UI-SPEC §5.3 的**全部**四类操作（2026-10-27 落地） | 2026-10-27 |
| `TODO-077` | `apply-change` 不要求 hash 变化（2026-10-26 落地） | 2026-10-26 |
| `TODO-078` | 变更单只绑**一条**记录（多记录变更未支持）（2026-10-26 落地） | 2026-10-26 |
| `TODO-079` | 矩阵管理面**没有前端**（2026-10-26 落地） | 2026-10-26 |
| `TODO-080` | P9A-DLV-007 评审的 **3 条 deferred minor**（2026-10-26 全部落地） | 2026-10-26 |
| `TODO-081` | `approve_change_notice` 是**绕过矩阵的第二条关闭路径**（2026-10-26 落地） | 2026-10-26 |
| `TODO-088` | 6 条约束按 **schema** 补齐（2026-10-27 落地） | 2026-10-27 |
| `TODO-099` | 后端单测全跑内存 SQLite，PG 语义无自动化车道（2026-11-03 关闭 · `b127495`） | 2026-11-03 |
| `TODO-101` | `StateBadge` 的 DELIVERABLE 强调词表是**记录侧 9 态** ⇒ 交付物半透明（2026-11-03 关闭 · `51657ac`） | 2026-11-03 |
| `TODO-102` | `POST /projects` 的 `IntegrityError → 409 PROJECT_NO_CONFLICT` 映射**过宽**（2026-11-03 关闭 · `909bc3a`） | 2026-11-03 |
| `TODO-103` | `schema_compact_orm.md` 是 **53 表快照**（ORM 现有 107 张）（2026-11-03 关闭 · `0a0efd5`/`b948044`/`72f20be`） | 2026-11-03 |
| `TODO-089` | 两个 `PcsError` 变体**合并成一个类**（2026-10-27 落地） | 2026-10-27 |
| `TODO-082` | 两道「已对外生效」的门换成**真实可判定**的条件（2026-10-27 落地） | 2026-10-27 |
| `TODO-083` | 变更单闭环**没有前端入口**（2026-10-26 落地） | 2026-10-26 |
| `TODO-084` | P9A-DLV-011 评审的 **5 条 deferred minor**（2026-10-26 全部落地） | 2026-10-26 |
| `TODO-090` | `locked_by_deliverable` 列**写成审计标记**（2026-10-27 落地） | 2026-10-27 |
| `TODO-085` | 矩阵修改的**申请 + 双审** —— 本项目**不做**（业务裁决，2026-10-27） | 2026-10-27 |
| `TODO-086` | 重走变更后，变更单的**绑定哈希**不再等于记录当前哈希（2026-10-26 落地） | 2026-10-26 |
| `TODO-087` | 撤销/放弃**真的恢复**记录的数据与哈希（快照不再恒空）（2026-10-26） | 2026-10-26 |
| `TODO-104` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-108` | 已闭环（2026-11-11 · P9B-4 体验批 T2） | 2026-11-11 |
| `TODO-112` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-113` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-114` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-118` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-116` | 已闭环（2026-11-11 · P9B-4 体验批 T1） | 2026-11-11 |
| `TODO-121` | `PipeClassListPage` 的 antd Table 报 React key 警告 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-122` | 批次上限的 `int(raw)` 会把 JSON `true` 当成 **1** ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-123` | 换筛选条件时**不清行选择** ⇒ 可能提交「看不见的行」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-124` | 批次摘要**不区分**「真提交」与「幂等命中」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-125` | `POST /streams/batch-submit` 的 `stream_ids` **没有硬上限** ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-126` | `system_setting_service.py` 的注释说批次上限「**本批无消费者**」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-127` | 403 的文案对**写操作**说「无权查看」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-121~127` | 2026-11-04：TODO-121~127 全部闭环（整批评审的 7 条 Minor） | 2026-11-04 |
| `TODO-132` | 已闭环（2026-11-11 · P9B-4 体验批 T0-B） | 2026-11-11 |
| `TODO-133` | 已闭环（2026-11-11 · P9B-4 体验批 T0-C） | 2026-11-11 |
| `TODO-134` | 已闭环（2026-11-11 · P9B-4 体验批 T0-E） | 2026-11-11 |
| `TODO-135` | 已闭环（2026-11-11 · P9B-4 体验批 T0-F） | 2026-11-11 |
| `TODO-136` | 已闭环（2026-11-11 · P9B-4 体验批 T0-D） | 2026-11-11 |
| `TODO-140` | 「设备引用（JSONB 数组）」**是否**计入 📎×N ✅（已裁决 · 维持不计） | 2026-11-11 |
| `（批次汇总）` | 2026-11-12：P9B-4 评审修复批 —— 19 条 finding 全部闭环 | 2026-11-12 |
| `TODO-149` | P10-B 开工前先量一次「18 个 E2E 场景的种子数据规模」 ✅ 已答（2026-11-13） | 2026-11-13 |
| `TODO-156` | PRO/II 解析器**不抽组成** ⇒ 导入的物流**进不了计算链** | 2026-11-16 |
| `TODO-157` | 前端**没有设备清单页**（`/equipment-list` 有端点无页面） | 2026-11-16 |
| `TODO-159` | 前端调用了**不存在的端点**的 3 个页面（真后端下打不开数据） | 2026-11-16 |
| `TODO-160` | 物性/许用应力/毒性三页**首屏 422**（空查询打后端） | 2026-11-16 |
| `TODO-164` | **默认单测车道**连了**开发库**与**真 Redis** ⇒ ⇒ 违反「单测车道绝不碰开发库」 | 2026-11-23 |
| `TODO-165` | 依赖**真 Redis 语义**的测试该迁到 `scripts/pytest_pg.sh` 车道 | 2026-11-23 |
| `TODO-166` | 公司管级列表里**要不要**出现「E2E 种子管级」 | 2026-11-17 |
| `TODO-168` | 默认车道的**漂移守卫**仍连**开发库**（只读） | 2026-11-23 |
| `TODO-169` | **FORMAL 工作区是否必然属于一个项目**？要不要 **PERSONAL 工作区**这种形态？ | 2026-11-18 |
| `TODO-171` | `DefinitionService.update` 的**写闸**没有独立断言（删掉 ⇒ 71 条全绿） | 2026-11-23 |
| `TODO-176` | 默认 `client` 把**项目守卫 mock 成永远 True** ⇒ ⇒「已覆盖」的结论需要复核 | 2026-11-23 |
| `TODO-173` | `config.py` 的 **8 个端点**的角色闸**没有 403 断言** | 2026-11-23 |
| `TODO-174` | 报表执行的**项目作用域**从不对执行者做授权判定（跨项目读 · **high**） | 2026-11-18 |
| `TODO-178` | `test_publish_requires_reviewer_role` **不敏感于它命名的缺陷**（「自审自批」） | 2026-11-18 |
| `TODO-179` | `records.py` 的**读面**既不要求登录也不做项目授权（匿名可读任意项目的管路记录） | 2026-11-18 |
| `TODO-180` | `records.py` 写面授权的 id 与落库的 id **不同源**（跨项目写入） | 2026-11-18 |
| `TODO-181` | `records.py` / `report.py` 的**项目守卫零断言**（变异无人应答） | 2026-11-23 |
| `TODO-182` | `records.py` 的状态机守卫在 `ws.project_id IS NULL` 时**整段跳过** | 2026-11-18 |
| `TODO-183` | `test_project_level_uses_project_access_not_admin` 的断言**恒真** | 2026-11-23 |
| `TODO-185` | `GET /records/piping/{pipe_id}`（详情端点）**零测试** | 2026-11-18 |
| `TODO-186` | `workspaces.py` 的三个端点**不要求登录**（匿名枚举 + 匿名写库 + 审计伪造） | 2026-11-18 |
| `TODO-188` | `GET /user-projects/me` 的**角色清单不全** ⇒ 合法用户 403 | 2026-11-23 |
| `TODO-189` | 仓库里有**两个**「不 mock 项目守卫」的 client ⇒ ⇒ 棘轮看不见其中一个 | 2026-11-23 |
| `TODO-172` | **已裁决并落地**（2026-11-18 · commit `09c9282`） | 2026-11-18 |
| `TODO-175` | **已裁决并落地**（2026-11-18 · commit `09c9282`） | 2026-11-18 |
| `TODO-190` | `obsolete`（作废报表定义）**不查 `created_by`** ⇒ ⇒ 任意审核角色都能作废别人的定义 | 2026-11-18 |
| `TODO-191` | 前端「保存并发布」对**创建人自己**没有提示 ⇒ ⇒ 点了才吃 403 | 2026-11-18 |
| `TODO-193` | mock ↔ 契约的漂移棘轮**看不见 `:param` 写法的端点**（14 条欠账） | 2026-11-19 |
| `TODO-194` | 前端**没有项目选择器** ⇒ 「项目作用域」只能取**第一个**有项目的工作区 | 2026-11-19 |
| `TODO-195` | PMS / BEDD **后端没有实体** ⇒ 两页只能是占位（产品语义） | 2026-11-19 |
| `TODO-199` | 4 条端点的契约**本身就是裸 object** ⇒ ⇒ 形状无人保证 | 2026-11-23 |
| `TODO-197` | 前端**没有「他人发布报表定义」的入口** ⇒ ⇒ 「发布」在 UI 上不可达 ✅ | 2026-11-23 |
| `TODO-187b` | 12 族端点的 404 文案**逐字同形**（选 A · 守卫加可选文案参数）✅ | 2026-11-23 |
| `TODO-187` | 两种 404 的**文案不同** ⇒ 记录/项目存在性可枚举 | 2026-11-23 |
| `TODO-137` | 遗留账号（`user_id` ≠ 派生值）的授权迁移 —— 一次性运维动作 | 2026-11-24 |
| `TODO-163` | compose 的 `migrate` / `seed` 两个写者**不在车道互斥锁内** | 2026-11-24 |
| `TODO-200` | ✅ **已关闭**（2026-11-24 人裁：**不做这个指标** —— 口径没人裁 + 要喂它就得加周期性采集 + 它不会出事） | 2026-11-24 |
| `TODO-201` | ✅ **已关闭**（2026-11-24 人裁：**维持现状 · 只落 Prometheus** —— 真运维环境还没到 ⇒ ⇒ 收件人 / 凭据 / 通道都未定） | 2026-11-24 |
| `TODO-203` | SPEC §7.5 **项目向导按 SPEC 全做**（4 步 + BEDD 录入表单 + 单位制切换）⇒ ⇒ ⚠️「模板选择」**没有模板实体** ⇒ ⇒ 那一step 的数据源**待定** | 2026-11-24 |
| `TODO-202` | ✅ **已关闭**（2026-11-24 人裁：**不建页** · 归并现有「报表执行」页 ⇒ ⇒ TODO-153 一并改判**不适用**） | 2026-11-24 |
| `TODO-204` | 项目向导**弃单**留 ACTIVE 空项目 + 占用 FORMAL 工作区 ⇒ ⇒ ✅ **人裁：加项目 DRAFT 态**（P10-K 内落地） | 2026-11-24 |
| `TODO-205` | `/wizard` 导航对所有人可见，但建项目与加人员**都只收 SYSTEM_ADMIN** ⇒ ⇒ ✅ **人裁：挪进 admin 组**（P10-K 内落地） | 2026-11-24 |
| `TODO-210` | ✅ **已关闭**（2026-11-25 · P10-K · TODO-210 批：D1 模板默认单位制 + D3 BEDD 默认值**落库**（迁移 `p10_007`）· D2 已把「默认模块启用状态」**划掉**） | 2026-11-25 |
| `TODO-212` | 生产镜像**从零重建 + 真镜像验证** ✅ 已闭（2026-12-01 · 查出并修 3 个缺陷） | 2026-12-01 |
| `TODO-213` | `meta/enums` 补 `UnitSystem` 组 ⇒ ⇒ ⇒ 前端单位制词表**不再手写** | 2026-11-30 |
| `TODO-214` | P10-C 观测栈的三条长期决策**升格为 ADR-0052** | 2026-11-30 |
| `TODO-215` | 「每个前端路由都有手册落点」**有自动化闸**了（54 条路由逐条查锚点） | 2026-11-30 |
| `TODO-216` | `flash/saturation_helper.py` 的 golden fixture 迁 `data/` ✅ 已闭（2026-12-01） | 2026-12-01 |
| `TODO-217` | TODO 台账的「已关闭 N 条」**与两份索引表对不上** ✅ 已闭（2026-12-01 · 口径定死 + **单一真相源** + 闸门） | 2026-12-01 |
| `TODO-218` | `slim_todos.py` **仍会误归档** ⇒ ⇒ ⇒ 判据改成「**closed 表说了算**」 ✅ 已闭（2026-12-01 · 唯一判据 + 回归守卫 + 台账矛盾修完） | 2026-12-01 |
| `TODO-158` | 报表审计哈希的**根因未闭环**（bug-2165 的残余）⇒ ⇒ ✅ 已闭（2026-11-17 · `cebf48d` · 端点改读 `content_hash` · A1 裁决 · E2E-009 的 xfail 已去掉） | 2026-11-17 |
| `TODO-161` | 管道链计算**在运行时写配置表**（占位管级 `CS-STD`）⇒ ⇒ ✅ 已闭（2026-11-17 · `062110a` · 改「迁移种子 + lifespan 幂等 ensure」⇒ 请求路径不再写配置主表） | 2026-11-17 |
| `TODO-197b` | 「待我审核」队列需要**「拒绝」动作** ⇒ ⇒ ✅ 已闭（2026-11-24 · P10-J · T2 · 人裁四问全定 · 退回 DRAFT + 被退回标记 · 迁移 `p10_005` + `POST /report-builder/definitions/{def_id}/reject`） | 2026-11-24 |
| `TODO-131` | 部署前置 —— 各环境必须先 seed 授权行，否则**全站物流 404** ⇒ ⇒ ✅ 已闭（机制已交付：`POST /projects` 自动授权创建者 + `scripts/seed_user_project_access.py`（幂等 · 用户不在 `users` 表时建行）⇒ ⇒ ⇒ **每环境上线前跑一次**的步骤落在 `docs/deploy-prerequisites.md` §②（那是**清单**的事 · 不是台账的事）⇒ ⇒ ⇒ 2026-12-01 在开发库 `pcs` 实跑过：幂等（users 4→4 · user_projects 4→4 · 重复授权 0）） | 2026-12-01 |
| `TODO-093` | `sign_step` 并发无行锁 ⇒ 后写的把先写的签名覆盖掉 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 读 `DeliverableVersion` 改用 `SELECT ... FOR UPDATE` ⇒ ⇒ ⇒ 第二个签署者阻塞到第一个提交后**重读**新快照 ⇒ ⇒ ⇒ 配 **PG 车道**并发用例（真库 · 隔离 schema · 两个连接 · 判据=快照条数==审计条数）） | 2026-12-01 |
| `TODO-094` | 二次认证接受**任意** AD 凭据 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · `verify_secondary_auth` 新增**必填** `expected_username`（从 token 取 ⇒ 客户端改不了）⇒ ⇒ ⇒ 对不上 ⇒ 401 且不打 LDAP ⇒ ⇒ ⇒ 文案与「密码错」逐字相同 ⇒ ⇒ ⇒ 守卫 5 例 unit + 1 例 API 边界） | 2026-12-01 |
| `TODO-095` | `GET /deliverables?sign_status=` 接受任意字符串 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成**枚举参数** ⇒ ⇒ ⇒ 非法值 **422**（行为确定）⇒ ⇒ ⇒ 契约产物已同步（openapi.json + 前端 snapshot + api.d.ts）） | 2026-12-01 |
| `TODO-048` | `RECORD_TYPE_REGISTRY` 名不副实 —— 它不是 finalize 的支持清单 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · ① 守卫（`_require_record_hash_column` → 带模型名的 `TypeError`）本就在 ⇒ ⇒ ⇒ ② 补注册表 docstring：**它只是「名字 → 类」的映射** ⇒ ⇒ ⇒ 补 2 例（缺列报错 · 注册表形状）） | 2026-12-01 |
| `TODO-049` | `two_phase_persist.py` 的两处注释与代码不符 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成实测口径：`record_hash` 列**已存在**（P4-TASK0 补）· `TwoPhaseResult` **在**注册表 21 条里 · `finalize_calc_record` **从不查**注册表） | 2026-12-01 |
| `TODO-056` | `NumberingTemplate.segments_json` 的 ORM 标注是错的（`Mapped[dict]`）⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成 `Mapped[list[str]]`（**零迁移**）⇒ ⇒ ⇒ consumer 不用再拿 `Any` 绕过 ⇒ ⇒ ⇒ 补「内容是 list」的断言） | 2026-12-01 |
| `TODO-130` | `user_project_service.py` 的既有 ruff 债（F821 / UP035 / UP037）⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 该文件**现在 ruff 全绿**（另修 E501 ×3 + B904）⇒ ⇒ ⇒ F821：`_now()` 的标注 `"datetime.datetime"` 引用的 `datetime` **没导入** ⇒ ⇒ ⇒ 提到模块级） | 2026-12-01 |
| `TODO-097` | MSW edits mock 忽略 `limit/offset` ⇒ ⇒ ✅ 已闭（2026-12-01 · 与 `/audit-logs` mock 同款：`items` 走 `slice(offset, offset+limit)` · `total` 仍是**总数**（与后端 `RecordEditsResponse` 同口径）⇒ ⇒ ⇒ 守卫 1 例 · **变异验证**：去掉 slice ⇒ 该例红） | 2026-12-01 |
| `TODO-047` | advisory lock 跨进程不串行（Python hash 加盐）⇒ ⇒ ✅ 已闭（2026-12-01 · `f7a7ccc7` · 键改成**字符串** · 哈希交给 PG 的 `hashtext`（与 `acquire_equip_list_lock` 同款）⇒ ⇒ ⇒ 守卫：unit 5 例（**两个不同 PYTHONHASHSEED 子进程**实测 ⇒ 旧实现必红）+ **PG 车道** 1 例（真 PG 上 SQL 合法 + 两连接取同一把锁 ⇒ 第二个被挡住）） | 2026-12-01 |
| `TODO-162` | 公式编辑器的参数表用了 antd `rowKey` 回调的 **index** 参数 ⇒ ⇒ ✅ 已闭（**早已修** · `be707f05` · rowKey 改成 `(r) => r.__rowKey`（内部 key · **不进**保存的载荷）+ **rowKey 棘轮**禁 index 型 ⇒ ⇒ ⇒ 复核：全仓 `rowKey={(_r, idx) …}` 0 命中） | 2026-11-17 |
| `TODO-170` | `report_definitions.project_id` 是**死字段** ⇒ ⇒ ✅ 已闭（**人裁选项 ③** · `bc881fae` · 可见性**三态**（公司级 `project_id IS NULL` / 项目级 `project_id IS NOT NULL` ∧ 项目内授权）+ `ALL_USERS` 语义随 `project_id` 变 ⇒ ⇒ ⇒ ⚠️ 兄弟条 **TODO-174**（执行时的跨项目读）**仍开着**） | 2026-11-18 |
| `TODO-044` | Per-Batch QA Gate —— ⚠️ 闸门写在了错误的层级 ⇒ ⇒ ✅ 已闭（**早已落地** · 闸门流程**已写进项目根 `CLAUDE.md`**（`# Per-Batch QA Gate（每批落地强制浏览器回归）` · 含流程 / 注意事项 / 现有报告）⇒ ⇒ ⇒ 全局只留指针 ⇒ ⇒ ⇒ 换机器 / 换人 / 重新 clone **不再失效**） | 2026-11-01 |
| `TODO-023` | 计算函数签名约定写入 CLAUDE.md ⇒ ⇒ ✅ 已闭（2026-12-01 · 项目根 `CLAUDE.md` 新增「**计算函数的落库约定**」⇒ ⇒ ⇒ ⚠️ 复核发现**原文的前提已过期**：`@lineage()` 装饰器在 `app/` 里**零使用** ⇒ ⇒ ⇒ 生产收口**只有一条路** = `finalize_calc_record` ⇒ ⇒ ⇒ 文档按**实测口径**写（先 flush 再收口 · 缺列被拒 · ctx 块随事务回滚）） | 2026-12-01 |
| `TODO-015` | lineage_ctx 事务回滚清理语义文档化 ⇒ ⇒ ✅ 已闭（2026-12-01 · `app/services/lineage.py::lineage_ctx` 的 docstring 写清：① ctx 块内写的血缘行**随事务一起回滚** ⇒ **不要手写清理** ② ctx 本身（ContextVar）**异常路径也一定 reset** ⇒ 不会泄漏 ③ **签名以本文件为准**（旧计划里的 `lineage_ctx(db, target_type, target_id)` 是**旧形状**）） | 2026-12-01 |
| `TODO-120` | e2e 进批末闸门的**触发条件** ⇒ ⇒ ✅ 已闭（**触发条件已兑现**：①「连续 3 批里批末 QA 阶段发现 e2e 相关 bug」⇒ ⇒ ⇒ **真的发生了**（bug-2256 · E2E 车道红了三批才被发现）⇒ ⇒ ⇒ ⇒ 处置 = **E2E 车道进批末闸门**（`scripts/pytest_e2e.sh` · fail-closed）+ **TODO-222** 登记闸门清单） | 2026-12-01 |
| `TODO-207` | `postgresql_nulls_not_distinct` 的约束在 SQLite **不生效** ⇒ ⇒ 默认车道照绿、真库 500 ⇒ ⇒ ✅ 已闭（2026-12-01 · 新增 **PG 车道**守卫 `tests/models/test_nulls_not_distinct_pg.py` ⇒ ⇒ ⇒ **从 ORM 自动枚举**（不是手抄清单 ⇒ 新增约束自动被覆盖）⇒ ⇒ ⇒ 断两件事：① 约束**在真库里存在吗**（缺 ⇒ **迁移漂移** · bug-137 同款）② **带 `indnullsnotdistinct` 标志吗**（不带 ⇒ 退化成普通 UNIQUE ⇒ 同名公司级行能插进去）⇒ ⇒ ⇒ 实测 4 处全过 ⇒ ⇒ ⇒ 台账闸 exit 0 · **PG 车道 51 passed**） | 2026-12-01 |
| `TODO-152` | E2E 车道进 CI（PR 跑关键 / nightly 跑全量）⇒ ⇒ ✅ 已闭（**已被裁决关闭** · 既有裁决 **D25「不新建 CI 流水线」**（`docs/superpowers/plans/2026-11-13-p10-batch-b-fullflow-e2e.md` 明写「本批不新建 CI 流水线 ⇒ ⇒ ⇒ SPEC 的『E2E 在 CI 中可自动执行』**本批不满足** ⇒ ⇒ ⇒ 登记偏离」）⇒ ⇒ ⇒ ⇒ 要做就得**推翻 D25** ⇒ ⇒ ⇒ ⇒ 而 E2E 车道的 fail-closed 入口（`scripts/pytest_e2e.sh`）**已在** ⇒ ⇒ ⇒ ⇒ **本条作废**） | 2026-12-02 |
| `TODO-153` | AUTH-E2E-11/12（`TEST_VIEWER` 看测试报告页）⇒ ⇒ ✅ 已闭（**人裁改判「不适用」** · 2026-11-24 · 与 TODO-202 同批裁：前端**不建**「测试报告」页（归并现有「报表执行」页）⇒ ⇒ ⇒ ⇒ **第 7 个角色 `TEST_VIEWER` 也不引入** ⇒ ⇒ ⇒ ⇒ 权限矩阵**不动** ⇒ ⇒ ⇒ ⇒ 见 `TODOS.md` §「1 · TODO-202」） | 2026-11-24 |
| `TODO-198` | 「待办 500ms 预算」测的是 **pytest harness 开销**，不是查询 ⇒ ⇒ 车道假红 ⇒ ⇒ ✅ 已闭（2026-12-02 · 按本条自己给的 ①②③ 三条改法**全做**：① **服务预算**（SQL + 解析）归**兄弟测试** `test_todo_at_expected_data_volume`（直调 `compute_todos` · 实测 ≈13ms · 500ms 预算**归它**）② 端到端 HTTP 那条改名 `test_todo_http_roundtrip_within_harness_budget` ⇒ **只防「端点挂死」** ⇒ 阈值给到 **5s** ⇒ ⇒ ⇒ 并在注释里写明「这是 **harness 预算**，不是性能指标」③ ⇒ ⇒ ⇒ ⚠️ **没有把断言改松来换绿**：真性能那条（500ms @ 服务面）**原样保留** ⇒ ⇒ ⇒ ⇒ 只是**把「测机器噪声」的那条**挪到正确的口径上） | 2026-12-02 |
| `TODO-208` | P10-J-T1 的 **admin 候选腿**（`GET /workspaces`）**未在浏览器通道验过** ⇒ ⇒ ✅ 已闭（2026-12-02 · **两条腿都补上了浏览器实测**：① **普通用户**（alice · DESIGNER）⇒ `GET /api/v1/user-projects/me` **200** ⇒ ⇒ ⇒ 候选**非空** ⇒ ⇒ ⇒ 名字经 `GET /api/v1/projects/{id}`（×2）**200** 取到 ② **SYSTEM_ADMIN**（dan）⇒ `GET /api/v1/workspaces`（**不带 owner_id**）**200** ⇒ ⇒ ⇒ 候选非空 + 名字取到 ⇒ ⇒ ⇒ 控制台**无 error** · 14 个请求全 200 ⇒ ⇒ ⇒ ⇒ 此前 P10-K 只补了 admin 腿 ⇒ ⇒ ⇒ ⇒ 本条补的是**缺的那条**） | 2026-12-02 |
| `TODO-211` | 「测试报告页」的**页面形态待裁** ⇒ ⇒ **本批不实现** ⇒ ⇒ ✅ 已闭（**人裁已定** · 2026-11-24 · 与 TODO-202 同批裁：前端**不建**「测试报告」页 ⇒ ⇒ ⇒ 归并现有「报表执行」页 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 本条是**同一件事的另一个编号** ⇒ ⇒ ⇒ ⇒ 随 TODO-202 一并关闭） | 2026-11-24 |
| `TODO-151` | FastAPI 的 422 信封对深层嵌套 JSON 自己就 RecursionError ⇒ ⇒ ✅ 已闭（2026-12-02 · **回显前先截断深度**：`app/core/errors.py::_truncate_deep`（深度上限 8 · 只截深度 · **不改内容** ⇒ 校验错误的位置/类型/消息原样保留）⇒ ⇒ ⇒ 守卫：unit 4 例（浅层一字不改 · 深层被截 · **本函数自己也有界** · list 同样截）+ **跨端点**回归 1 例（任意端点 + 1000 层 body ⇒ **422**，不是 500）⇒ ⇒ ⇒ 连带把 AI 审计那条用例**从「422/500 都行」收紧成「必须 422」**） | 2026-12-02 |
| `TODO-222` | **批末闸门没跑 E2E 车道** ⇒ ⇒ ⇒ E2E 车道红了**三批**才被发现 ⇒ ⇒ ⇒ 闸门清单要补 ⇒ ⇒ ✅ 已闭（2026-12-02 · **项目根 `CLAUDE.md` 的「Per-Batch QA Gate」流程重写** ⇒ ⇒ ⇒ **四条车道逐条列名**（默认 / **PG** / **E2E** / 视觉）⇒ ⇒ ⇒ 每条要求写出「**跑没跑 + 多少 passed**」⇒ ⇒ ⇒ **不许**只写「车道绿」⇒ ⇒ ⇒ + **五道闸门**逐条列出（文档闸含台账闸 / SAST / 镜像扫描 / 告警规则 / 裸载荷覆盖率）⇒ ⇒ ⇒ + 写明 **PG 与 E2E 互斥**与「`pg`/`e2e` 标记平时被静默 skip ⇒ ⇒ ⇒ 默认车道绿灯**证明不了**它们跑过」⇒ ⇒ ⇒ ⇒ 报告路径也改成**后端批 / 前端批**两个 ⇒ ⇒ ⇒ ⇒ ⚠️ 教训写进清单：**「清单漏一条 = 漏三批」**） | 2026-12-02 |
| `TODO-209` | 裸载荷棘轮**已顶满基线** ⇒ ⇒ **下一批新增端点必须跑覆盖率脚本** ⇒ ⇒ ✅ 已闭（2026-12-02 · 纪律**从文档接进闸门**：`gate_08_openapi_contract.sh` 新增**阶段 4**「裸载荷棘轮」⇒ ⇒ ⇒ ⇒ ⚠️ **必跑**（不是只在 `--check-baseline` 时跑 ⇒ ⇒ ⇒ 否则「新增端点」那一刻照样没人跑它）⇒ ⇒ ⇒ ⇒ A-08 本来就在 `app/api/v1/` 改动时触发 ⇒ ⇒ ⇒ ⇒ 正好是「新增端点」的时刻 ⇒ ⇒ ⇒ ⇒ 接线守卫 3 例（新 `tests/scripts/test_gate_08_openapi_contract.py`：① 必须调它 ② **必须在 `--check-baseline` 块之前** ③ 加一道闸**不许**把原有的几道挤掉）⇒ ⇒ ⇒ ⇒ 实测基线 **71** = 阈值 ⇒ ⇒ ⇒ ⇒ 闸门通过） | 2026-12-02 |
| `TODO-143` | 两处**缺索引**的聚合查询（要迁移 ⇒ 独立批）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 迁移 `p10_008` + ORM 同步 + **PG 车道**真库守卫）⇒ ① `streams.upstream_stream_id` 补索引 `ix_streams_upstream_stream_id`（`reference_counts` 的「下游物流数」聚合 ⇒ 此前**每次列表请求全表扫**）⇒ ② `data_lineage.source_ref_type` + `source_ref_id` 补**复合**索引 `ix_data_lineage_source_ref`（物流血缘 Tab 的「按源引用查」⇒ 此前**每次开 Tab 扫全表** ⇒ 而该表**只增不删** ⇒ 只索引首列的话另一列仍要过滤 ⇒ 等于没建）⇒ ③ 守卫 `tests/models/test_required_indexes_pg.py`（PG 车道）：断**在库里 + 表对 + 列对** ⇒ ⚠️ 查的是 **`current_schema()`** 而不是 `'public'`（车道在**隔离 schema** 里跑 ⇒ 写死 public ⇒ **假失败**）⇒ ⇒ ⇒ **迁移演练实测**：隔离 schema `mig_drill` ⇒ `upgrade head` EXIT=0 · revision `p10_008` · **109 张表**（与基线一致）· `downgrade base` 仍在**同一处**因 PG enum 不可逆而 EXIT=1（**与既有记录一致**）⇒ ⇒ ⇒ **开发库已升级**到 `p10_008` ⇒ PP-5 漂移闸恢复 **exit 0**（此前报「DB 落后 code head ⇒ 闸门没真跑」）⇒ ⇒ ⇒ 幂等闸：**147 个迁移 / 0 违规**（`if_not_exists` / `if_exists` 齐了 ⇒ 见 TODO-063）） | 2026-12-02 |
| `TODO-016` | ARQ 失败注入 + DLQ 测试 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **本条的三条主张都已被后来的工作推翻** ⇒ 口径写准后关闭）⇒ ① 「`worker.py` 无 `max_tries` 配置」⇒ **假**：有 `MAX_TRIES = 3`（ADR-P8-004）且 `WorkerSettings.max_tries == 3` **有断言**（`tests/workers/test_worker_registers_all_enqueued_tasks.py:496`）⇒ ② 「失败路径覆盖为零」⇒ **假**：`tests/workers/test_report_tasks.py` 有 **8** 条失败路径用例（失败 ⇒ FAILED + 审计 · **每次失败写一条**审计 · 重试**复用同一行** · 重试与终态失败**可区分** · 失败状态**已提交** · 僵死 PENDING **被回收**）+ `tests/workers/test_notification_cleanup.py`（**明写「TODO-016 显示失败路径覆盖率为零，本文件补这条缺口」**· 通知清理 `max_tries >= 2` 有断言）⇒ ③ 「DLQ」⇒ ⚠️ **本仓没有独立的死信表** ⇒ ⇒ ⇒ 终态由「**行（status=FAILED）+ REPORT_FAILED 审计行**」承担 ⇒ ⇒ ⇒ ⇒ 而**这两样都有测试** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ 若将来要「列出所有死信任务」的入口 ⇒ 那是**新端点**（SPEC 未要求）⇒ ⇒ ⇒⇒ **另立条目再说**，不夹带） | 2026-12-02 |
| `TODO-063` | 迁移幂等守门的**遗留盲区**（93 个文件 / 350 处违规从未被检查）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **盲区清零** + **覆盖度断言**）⇒ ① **补 178 处真违规**（`op.create_index` → `if_not_exists=True` · `op.drop_index`/`op.drop_table` → `if_exists=True`；34 个文件）⇒ ② **查出 164 处是**守门的**假违规**：alembic 的 **batch 代理**（`with op.batch_alter_table(...) as batch_op:`）**静默吞掉** `if_not_exists`/`if_exists`（实测：预建同名索引 ⇒ batch 版带 guard **不报错** ⇒ 裸 `op` 同样场景会跳过 ⇒ 语义不同）⇒ 要求 batch 调用带 guard ＝ 逼人写**假 guard**（**看着加了、其实没加**）⇒ ⇒ ⇒ 守门改为**按 AST 识别 batch 接收者**（不靠名字）并归入「无法幂等化」那一类⇒ ③ **`GLOBS` 列全**（15 个前缀 ⇒ **146 个文件**）⇒ ④ **覆盖度断言**：每个 `alembic/versions/*.py` 都必须被某个 glob 命中 ⇒ 否则**直接 FAIL**（**结构性**堵「守门没跑却看着是绿的」）⇒ ⇒ ⇒ 守卫 **+4 例**（batch 不要求 / 裸 op 仍要求 / 判据是 AST 不是名字 / 漏覆盖必须 FAIL）⇒ ⇒ ⇒ **迁移演练实测**（隔离 schema `mig_drill` · `pcs_pgtest` 实例）：`upgrade head` **EXIT=0** · revision `p10_007` · **109 张表**（与 F4-T5 基线一致）· `downgrade base` 在**同一处** `p3_sim_stream_sign_status_extend` 因 PG enum 不可逆而 EXIT=1（**与既有记录一致** ⇒ 178 处改动**没把迁移搞坏**）） | 2026-12-02 |
| `TODO-017` | P4 接入验收 e2e 从 1 扩到 4 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 补 **3** 条全路径验收（`tests/test_lineage.py::test_p4_pump_full_path` · `test_p4_pipe_full_path` · `test_p4_pipe_net_full_path`）⇒ ⇒ ⇒ 每条断言**三件事**：① `@lineage` **自动落血缘**（source / summary / actor 三样）② 状态机走完 **DRAFT → IN_APPROVAL → CHECKED** ③ **状态机落审计**（两条转移各一行 · detail 带 transition 名）⇒ ⇒ ⇒ ⚠️ **第 ③ 件是这条的增量**（FLASH 那条**只**断言了 ①② ⇒ ⇒ ⇒ 审计那半**从没人测过**）⇒ ⇒ ⇒ **变异验证**：`@lineage` 不落血缘 ⇒ **4 例红**（含 FLASH）· 审计 resource_type 写错 ⇒ **3 例红**） | 2026-12-02 |
| `TODO-029` | CIA 传播性能预算测试（100 下游 / depth 8 / ≤500ms）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 新增 `tests/services/test_cia_propagation.py::test_cia_propagation_perf_budget` ⇒ 1 → 10 → 90 = **100** 个下游（深度 2 ≤ `MAX_DEPTH=8`）⇒ ⇒ ⇒ ⚠️ **只计传播本身**（建数据是夹具开销 ⇒ 算进去就变成「测 SQLite 插 100 行」）⇒ ⇒ ⇒ ⚠️ **数量断言在前**（`n == 100` ⇒ 图建对了才谈预算 ⇒ 否则「0 个 0ms」也是快 ⇒ **恒真比不写更糟**）⇒ ⇒ ⇒ 实测 **104ms**（预算 500ms ⇒ ≈5× 余量 ⇒ 5× 回归能抓住）⇒ ⇒ ⇒ 模板沿用导出预算那条（`resource.getrusage` 不用 tracemalloc）） | 2026-12-02 |
| `TODO-154` | E2E 流程级数据落在 `pcs_pgtest` 的 public schema ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **两半都做完**：① **清单那半**（`docs/release-checklist.md` §「二·bis」· 残留特征 + 只读查看 SQL + ⚠️ 判据订正）② **脚本那半**（`pcs-backend/scripts/clean_e2e_residue.py` · 默认干跑 · 逐行身份 · 外键顺序自动算 · 循环引用改指 · 库白名单 · 单事务原子）⇒ ⇒ ⇒ 守卫 **6 例**（含**变异验证**）⇒ ⇒ ⇒ **真库干跑**（16 张表 · 全是 E2E 残留 · PG 车道自己的数据不在列表里）⇒ ⇒ ⇒ **首次真删已执行**（用户 2026-12-02 授权）⇒ ⇒ ⇒ ⇒ **删完 PG 车道 51 passed + E2E 车道 40 passed** ⇒ ⇒ ⇒ ⇒ 共享测试库**照常跑两条车道**） | 2026-12-02 |
| `TODO-228` | `pcs_pgtest` 的**首次清理**待人批 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 用户明确授权「现在执行 --apply」⇒ ⇒ ⇒ 真删**已执行**：断环 2 处（`projects.workspace_id` / `workspaces.project_id` 互指 ⇒ 改指）⇒ ⇒ ⇒ **删掉 25 行** ⇒ ⇒ ⇒ ⇒ 直查库核验：E2E-FLOW 项目 **0** · `e2e-%` 用户 **0** · 交付物 **0** ⇒ ⇒ ⇒ ⇒ ⚠️ **PG 车道自己的完好**：`E2E-0001` 项目在 · `alice/bob/carol/dan/erin` 在 · `E2E-S-001/002` 两条物流在 ⇒ ⇒ ⇒ ⇒ ⇒ **两条车道复跑全绿**（PG 51 · E2E 40）） | 2026-12-02 |
| `TODO-115` | 多数物流没有血缘行 ⇒ 血缘 Tab 显示 **404 报错** ⇒ ⇒ ⇒ ✅ 已闭（**早已修** · `a1c3da1f` · P9B-4 **T0-D** · 2026-11-12 · `/lineage/streams/{id}/graph` 走**合成 root** ⇒ **没有血缘行也返 200 + 空图**（不是 404）⇒ ⇒ ⇒ 守卫 `tests/api/v1/test_lineage_by_source_ref.py::test_graph_without_any_lineage_row_is_still_200` ⇒ ⇒ ⇒ ⚠️ 本条写的「现状」是 **2026-11-03** 实测 ⇒ **T0-D 之后已不成立**） | 2026-12-02 |
| `TODO-142` | 前端 review-log 的 `rowKey` 可能撞（同一事务两行） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **根因**：后端 `AuditLog.occurred_at` 是 `server_default=func.now()` ⇒ PG 的 `now()` = **事务时间戳** ⇒ ⇒ ⇒ **同一事务里写的所有审计行时间戳逐字相同** ⇒ ⇒ ⇒ 同一事务里出现两条同 `transition` ⇒ key **完全撞车**（React 复用错行）⇒ ⇒ ⇒ 修法：`rowKey` 改成 `${transition}-${occurred_at}-${index}`（行号兜底 ⇒ 必唯一）⇒ ⇒ ⇒ 守卫 1 例（**变异验证**：改回旧 key ⇒ React 报「Encountered two children with the same key」⇒ 该例红 ⇒ 还原后绿）） | 2026-12-02 |
| `TODO-184` | `GET /report/styles` 的 `project_id` 是**死参数** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **实现它**（契约不变 · 不用改 OpenAPI）⇒ 给了 `project_id` ⇒ 只返回「**该项目自己的** + **公司级**」的样式（公司级对所有项目都适用 ⇒ 不该被过滤掉）⇒ ⇒ ⇒ ⚠️ **不构成越权面**：`_style_readable` 仍在**后面**过滤 ⇒ 公司级依旧只对 SYSTEM_ADMIN 可见 ⇒ ⇒ ⇒ 守卫 3 例（不传 = 行为不变 / 传 = 只剩该项目 + 公司级 / 非 ADMIN 看不到公司级）⇒ ⇒ ⇒ **变异验证**：去掉过滤器 ⇒ 第 2 例红 ⇒ 还原后绿） | 2026-12-02 |
| `bug-190` | `ConfigAsset` 的 category / updated_by / hash / tags 全是前端编的 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **读面 2026-10-19 就修好了**（`ConfigAsset` 并进契约的 `AssetResponse` · `ConfigCategory` = CATEGORY_1~6 · 「更新人」列与详情的 hash/tags 三块已删 · 后端 `AssetResponse.category` 补枚举）⇒ ⇒ ⇒ ⚠️ **但写面还漏着**：`CreateAssetRequest.category` 仍是裸 `str`，description 里还写着**前端编的**语义名（`PIPE_CLASS / STREAM_SYMBOL / TEMPLATE`）⇒ ⇒ ⇒ 契约主动教客户端发**发不进去**的值 ⇒ ⇒ ⇒ DB 的 `config_assets_category_chk` 兜底 ⇒ 客户端拿到的是 **IntegrityError / 500**（不是 422）⇒ ⇒ ⇒ 本批补：**写面**收窄成 `ConfigCategory`（非法值在**进 service 之前**就是干净的 422）· **读面**的 `CATEGORIES` 改为**派生**（`get_args(ConfigCategory)` ⇒ 不再两份手抄）· 页面与测试的**过期 docstring / 测试名**改准（还在说「更新人」列 / 4 态 / `IN_APPROVAL` / hash+tags）· 守卫：后端 3 例（非法 category ⇒ 422 / 契约列出 6 值 / 读写同一真相源）· 前端 5 例（两张标签表 = 契约枚举 · tab 顺序 = 枚举序 · 契约没有那三个幽灵字段 · 类型就是 `AssetResponse`）⇒ ⇒ ⇒ **变异验证**：写面退回裸 `str` ⇒ 2 例红（`IntegrityError`）· 前端标签表少一态 ⇒ 1 例红 ⇒ ⇒ ⇒ 还原后全绿） | 2026-12-02 |
| `TODO-177` | **公司级模板（`project_id IS NULL`）当前不可执行**（已知限制）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **早已落地**（2026-11-25 · **P10-J-T1**）⇒ ⇒ ⇒ `ReportExecuteRequest` 加**可选** `project_id` ⇒ ⇒ ⇒ 端点解析 scope（定义自带项目优先 · 不一致 ⇒ **400** `REPORT_PROJECT_SCOPE_MISMATCH` · 都没给 ⇒ **400** `REPORT_PROJECT_SCOPE_REQUIRED`）⇒ ⇒ ⇒ 对解析出的 scope 做授权判定 ⇒ ⇒ ⇒ 无权 ⇒ ⇒ **404** `PROJECT_NOT_FOUND`（与「不存在」同形）⇒ ⇒ ⇒ 入队与快照都传**解析后的 scope** ⇒ ⇒ ⇒ 产出文件**有项目归属** ⇒ ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-24-p10-j-t1-company-template-execute.md` · 裁决 `docs/adr/0051-report-execution-scope-resolution.md` · SPEC §7.18.2（+ §12.4 V2.20）⇒ ⇒ ⇒ ⚠️ **它在 open 表里躺了 7 天** ⇒ 因为闭合标记的**形状**（`↪️ **已关闭**（日期 · …）`）没被闸门认出来 ⇒ ⇒ ⇒ 本批给 `scripts/check_todo_ledger.py` 的 C9 补了**第三种形状** ⇒ ⇒ ⇒ ⇒ 闸门现在会自己咬出这类漂移（守卫 2 例：认得新形状 / 不误伤「行内提及兄弟条目」）⇒ ⇒ ⇒ ⚠️ 核过 SPEC §12.4 修订表末尾的 `Claude Code` ⇒ ⇒ ⇒ **那是「编制」列的取值**（表头 = 版本/日期/修改/**编制**）⇒ ⇒ ⇒ **不是**游离的归属串 ⇒ ⇒ ⇒ ⇒ 不动） | 2026-12-02 |
| `TODO-096` | 新工作流业务错误码未在 OpenAPI `responses=` 声明 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **整族做**（按本条原话「要做就整族做」）⇒ **30 个端点**（`records_actions` 13 · `deliverables` 10 · `signature_matrices` 7）全部显式声明 `responses=WORKFLOW_ERRORS` ⇒ ⇒ ⇒ 契约里能查到 400/401/403/404/409/422 **六个状态码** + 统一错误信封 `ErrorResponse`（`{code, message, detail, trace_id}`）⇒ ⇒ ⇒ ⚠️ **顺带查出一个更大的问题**：FastAPI 自动加的 422 引用的是 `HTTPValidationError`（`{detail: ValidationError[]}`）⇒ ⇒ ⇒ **与运行时不符**（本仓的 `RequestValidationError` 处理器返回的是 `ErrorResponse` 信封）⇒ ⇒ ⇒ ⇒ **全局那条另立 TODO-229**（315 个端点 · 独立批）⇒ ⇒ ⇒ 本条只管**家族**⇒ ⇒ ⇒ 状态码集合**不是拍的**：从 service 层实际抛出的状态码统计而来（`deliverable_service` 400×4/403×3/404×5/409×6 · `signature_matrix_service` 422×6/409×3/404×1）+ 401（全局 `current_actor`）⇒ ⇒ ⇒ 守卫 3 例（`tests/api/v1/test_workflow_error_responses.py`）：端点清单**从 router 派生**（下次加端点**自动**被要求声明）· 每个状态码都必须是 `ErrorResponse` · **反向断言**「422 不能是 `HTTPValidationError`」⇒ ⇒ ⇒ **变异验证**：去掉**一个**端点的声明 ⇒ 2 例红 ⇒ 还原后绿 ⇒ ⇒ ⇒ baseline 已滚动 · 前端类型已重生成（typecheck / lint clean）） | 2026-12-02 |
| `TODO-227` | `seed_e2e_flows.py --reset` 在**真 PG** 上**必炸** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **根因**：`_delete_own_rows` 用的是一份**手抄**的表清单 + 手抄顺序 ⇒ ⇒ ⇒ **既漏表**（`pms_items` 引用 `projects` ⇒ 不在清单里）**又顺序错** ⇒ ⇒ ⇒ 真库一删就炸（`fk_pms_items_project_id_projects`）⇒ ⇒ ⇒ ⇒ 而这条路径**从没被跑到过**（E2E 车道**不走** `--reset` ⇒ 它在隔离 schema 自己灌种子）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人知道它坏了** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **修法**：把 `clean_e2e_residue.py` 那套**已验证**的机制抽成**共用核心** `scripts/_purge.py`（从 ORM metadata 推导「哪些表引用了目标」⇒ **广度扩散** ⇒ **拓扑排序** ⇒ **断环**）⇒ ⇒ ⇒ 两个脚本**同一套实现** ⇒ ⇒ ⇒ 不会「一边手抄、一边手抄」⇒ ⇒ ⇒ ⚠️ **`users` 表受保护**（`protected_tables`）⇒ ⇒ ⇒ `user_id` 是**派生值**⇒ ⇒ ⇒ 与真实 LDAP 账号**完全相同** ⇒ ⇒ ⇒ 按 id 删 = **删真实账号** ⇒ ⇒ ⇒ ⇒ 只删它的**授权行** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **守卫 4 例**：默认车道 3 例（功能：那句挡住项目删除的 `pms_items` 行**被删掉**且**不炸** · `users` 幸存 · 两个脚本**共用**核心 · 手抄清单不许回来）+ **PG 车道 1 例**（**真 PG** 的外键强制真的生效 ⇒ 派生顺序被 PG 接受 ⇒ 整个测试**回滚** ⇒ ⇒ ⇒ ⇒ **共享库零残留**（实测 `pms_items`/`users`/`projects`/`workspaces` 四处**都是 0**）⇒ ⇒ ⇒ ⇒ **变异验证**：把旧的手抄清单放回去 ⇒ ⇒ ⇒ `sqlite3.IntegrityError: FOREIGN KEY constraint failed` ⇒ ⇒ ⇒ 还原后全绿） | 2026-12-02 |
| `TODO-229` | 全端点的 **422 契约写错了**（运行时是 `ErrorResponse` 信封 · 契约写的是 FastAPI 的 `HTTPValidationError`） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **全局后处理**（路线②）⇒ 新模块 `app/core/openapi_envelope.py` ⇒ `install_error_envelope_openapi(app)` **包一层** `app.openapi()` ⇒ 把「有 `requestBody` 或 `parameters`」的操作的 422 **就地**换成 `ErrorResponse` ⇒ ⇒ ⇒ ⚠️ **不照抄** `FastAPI.openapi()` 的元数据参数（那是解法文档点名的**隐藏代价**：框架升级会**静默漂**）⇒ ⇒ ⇒ ⇒ 改为**调用框架自己的** `app.openapi()`（原始绑定方法）⇒ **全部元数据由框架负责** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级不会漂** ⇒ ⇒ ⇒ ⇒ **判据从 spec 自己读**（`requestBody` / `parameters`）⇒ 不用维护端点清单 ⇒ ⇒ ⇒ ⇒ 新增端点**自动**被覆盖 ⇒ ⇒ ⇒ ⇒ **不改**声明了 `4XX`/`default` 的操作（框架语义）· **不改**人写的 422 描述（只补 schema） ⇒ ⇒ ⇒ ⇒ 实测：330 个 422 全部引用 `ErrorResponse`（改前 **299** 个引用 `HTTPValidationError`）⇒ ⇒ ⇒ ⇒ **除 422 外 spec 逐字未变**（前后 diff 校验）⇒ ⇒ ⇒ **守卫 5 例**（`tests/api/v1/test_openapi_error_envelope.py`）：① 有输入的操作 ⇒ 422 必须引用 `ErrorResponse`（**下限 300** ⇒ 判据不许空跑）② **反向断言**「没有操作还引用 `HTTPValidationError`」③ `ErrorResponse` 必须在 `components.schemas`（否则 `$ref` 悬空）④ ⚠️ **发布出去的 spec == 框架原始 spec + 我们的改写**（⇒ 同时证明「没动别的」+「没照抄元数据参数」）⑤ **运行时 ↔ 契约**：真打一个 422 ⇒ 响应体字段**就是**契约里那个信封的字段 ⇒ ⇒ ⇒ ⇒ **变异验证** 2 处：不安装后处理 ⇒ 4 例红 · 改写函数空转 ⇒ 4 例红 ⇒ ⇒ ⇒ ⇒ 契约产物已重生成（`openapi.json` · `openapi.snapshot.json` · `api.d.ts` · **baseline 已滚**）⇒ ⇒ ⇒ ⇒ 前端 typecheck / lint clean · **1169 passed** ⇒ ⇒ ⇒ ⇒ **A-08 契约闸 exit 0**（裸载荷 71 = 基线）· 模块依赖图已重生成） | 2026-12-02 |
| `TODO-045` | `StrictColumns` 的数组形式不校验「段间路径」（🟡 已知边界，2026-10-19） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-05 · **边界关闭 + 覆盖面补齐**（两件事一起做） ⇒ ⇒ ⇒ **① 边界**：新 `path()`（**逐层 `keyof` 推导** · 零 `as`）⇒ `path(r,'mid','name')` ⇒ `name` 必须 ∈ `keyof T['mid']` ⇒ ⇒ ⇒ 「**段名合法但路径不存在**」⇒ **类型错误** ⇒ ⇒ ⇒ ⇒ `StrictColumn.dataIndex` **不再接受裸数组**（`DeepKeys<T>|[DeepKeys<T>]|PathTupleOf<T>`） ⇒ ⇒ ⇒ 裸数组（写错 / 路径不存在）**都红** ⇒ ⇒ ⇒ ⇒ ⚠️ 标记里带 `T` ⇒ 「拿错对象去 path()」也红 ⇒ ⇒ ⇒ **② 覆盖面**（**这才是实测发现的真问题**）：全仓**全部 8 处**嵌套 `dataIndex`（`PsvComputePage` 4 处 + `StreamLineageTab` 4 处）**根本没用** `StrictColumns` ⇒ ⇒ ⇒ 它们的 `dataIndex` 是 antd 的 `string|string[]` ⇒ ⇒ ⇒ **写错一个段名完全静默** ⇒ ⇒ ⇒ ⇒ **与 bug-180 同形**（整列在生产上是空的）⇒ ⇒ ⇒ ⇒ 那两个文件**纳入闸下** ⇒ ⇒ ⇒ ⇒ ⚠️ **antd 自己的类型救不了**（探针实测：`DataIndex<T>` 含 `(SpecialString<T>|number)[]` ⇒ 任意 `string[]` 合法 ⇒ ⇒ ⇒ ⇒ **必须自己写闸**）⇒ ⇒ ⇒ ⇒ **③ 棘轮**（**覆盖面要另有一条闸**）：src/ 里不许有「裸的嵌套数组」`dataIndex`（源码扫描 · **先剥注释**）⇒ ⇒ ⇒ ⇒ 否则下一个嵌套列又从闸外溜进来 ⇒ ⇒ ⇒ ⇒ **守卫 15 例**（`tests/types/strictColumns.test.ts`）⇒ ⇒ ⇒ ⇒ ⚠️ 原「已知边界：抓不住」那条用例**保留但翻转**（条目要求「别当重复而删掉」）⇒ ⇒ ⇒ ⇒ **变异验证 3 处**：退回宽松 `dataIndex` ⇒ tsc 红 · 放松 `path()` 逐层约束 ⇒ tsc 红（`@ts-expect-error` 变未使用）· 生产站点退回裸数组 ⇒ tsc 红 **且** 棘轮红 ⇒ ⇒ ⇒ ⇒ 前端 typecheck / lint clean · **132 files / 1173 passed**（+4）· 浏览器回归：/psv 与 /sim/streams/s-101（血缘 Tab）渲染正常 · 控制台无 error · **410 请求全 2xx**（无 404） ⇒ ⇒ ⇒ ⇒ **解法文档**：`docs/solutions/frontend-issues/type-gate-only-covers-what-is-under-it.md`） | 2026-12-05 |
| `TODO-119` | 加锁读只泛化了**物流**一种记录型表 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-06 · **触发条件已兑现**（`select_stream_for_update` 自 2026-11-03 `252f25a2` 起正文一次没改 · 此后 12+ 批）⇒ ⇒ ⇒ **实测发现真问题更大**：不是「要不要通用化」，而是 **4 处加锁读里 2 处正在违反站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122：「凡 `with_for_update()` 的 select 都必须加 `populate_existing=True`」）⇒ ⇒ ⇒ 漏的是 `deliverable_service.sign_step`（内联）+ `numbering_service.next_value`/`reset`（内联）⇒ ⇒ ⇒ **今天无害**（没人预读过那两行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读** ⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是「行锁形同虚设 ⇒ 并发两次都成功」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **分叉本身就是缺陷**（4 处各写各的 ⇒ 下一个人照抄第 3/4 处 ⇒ 铁律就破 ⇒ 而**没有任何东西会红** ⇒ 今天 2 处漏了就是这么漏的）⇒ ⇒ ⇒ **落地**：① **共用核心** `app/db/locking.py::apply_row_lock`（两个子句**绑死** · **不提供**「只加锁不 populate」的开关 · 零 `app.*` import ⇒ 不新增分层边）② **4 处全部迁移**（站点 3/4 顺带**抽具名 builder** ⇒ `.wolf/cerebrum.md:1016` 要求方言级断言打**生产语句** ⇒ 各站点**保留自己的查询形状** ⇒ **差异在「条件」不在「锁机制」** · 用户 2026-12-06 裁决）③ **棘轮** `tests/architecture/test_no_hand_rolled_for_update.py`（`app/` 里**唯一**能写 `with_for_update()` 的地方是核心 · 手写一条 ⇒ 立刻红 · 含裸 SQL `text("... FOR UPDATE")`）⇒ ⇒ ⇒ **铁律由「结构」保证，不靠人记住** ⇒ ⇒ ⇒ **守卫新增 24 例**（核心单元 7 · 棘轮 7 含 4 条负控 · 站点 3 的 4 含**陈旧读行为** · 站点 4 的 6 含复合 WHERE · 站点 2 **补** 1 条 `populate_existing`）⇒ ⇒ ⇒ **变异验证 6 处实测全红**（核心去 populate_existing 8 红 · 核心去 with_for_update 8 红 · 站点 3 绕过核心 3 红 · 站点 4 绕过核心 4 红 · `app/` 手写一条 ⇒ 棘轮红 · 站点 2 去 populate_existing 2 红）⇒ ⇒ ⇒ **本批只登记不做**（不夹带行为变更）⇒ **另立** `TODO-230`（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ **真缺陷** · 本批给 Version 加锁**修不了它** · 修它要动**锁序** ⇒ 可能死锁）· `TODO-231`（`next_value` 对**不存在**的行加锁无效 ⇒ 并发首调撞唯一约束 ⇒ `IntegrityError` **未捕获** ⇒ **500**）· `TODO-232`（`_locked_select` 假定**单列** PK · 已核 22 个模型全是单列 ⇒ **潜伏非现行**）· `TODO-233`（`sign_step` **先锁后查归属** ⇒ 与 `stream_batch_service.py:258` 修过的**同形**）· `TODO-234`（`app/db` 不在 `test_imports.py` 的 `LAYERS` 里）⇒ ⇒ ⇒ ⚠️ **另记**：`numbering_service.reset()` 在 `app/` **无调用方**（只有测试用）⇒ 本批**仍迁移**它 ⇒ 免得它成为下一个人抄错的模板） | 2026-12-06 |
| `TODO-245` | `commit_proii` **不拒 BLOCK** ⇒ ⇒ ⇒ 22 条规则只在**预览**可见 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J · **用户裁决 D-5 = commit 遇 BLOCK ⇒ 拒**）⇒ ⇒ ⇒ ① **闸位**：`ImportService.commit_proii_stateful`（**404 不存在 → 409 状态不对 → 410 过期 → 本闸 422 → 落库**）⇒ ⇒ ⇒ **既有错误码永远先赢**（`SIM_IMPORT_INVALID_STATE` 优先于 `SIM_PROII_IMPORT_BLOCKED`）· ② ⚠️ **commit 不能重跑规则**（`.inp`/`.out` 上传临时文件 preview 后**已删**）⇒ ⇒ ⇒ 只能吃 **preview 时算好并存进 `sim_imports.conflict_report_json` 的那份报告**（`blocks` 非空 ⇒ 拒）· ③ 新错误码 `SIM_PROII_IMPORT_BLOCKED`（422 · **字面量 `raise PcsError`** ⇒ meta 扫描器认得到）· ④ ⚠️ **没有报告 ⇒ 不拦**（「没有证据」≠「有罪」⇒ 否则老导入全卡死）· ⑤ 测试 **5 例**（拒 + 状态不变 + 正向对照 + 缺报告不拦 + **闸序**：409 赢）⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ 2 例红 | 2026-12-08 |
| `TODO-246` | 冲突契约三处债（`block_on_error` / `unit_id` / `_StreamLike`）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J）⇒ ⇒ ⇒ ① **`block_on_error` 是「收了不用」的哑开关**（三个入口全 no-op）⇒ ⇒ ⇒ **删掉**（TODO-246 建议 ①）⇒ ⇒ ⇒ ⚠️ **不选「让它真抛」**：本仓拦截点**只有两处**（流级 `StreamService.create` · PRO/II 级 commit）⇒ ⇒ ⇒ 让 resolver 也抛 ⇒ ⇒ ⇒ 第三个拦截点 ⇒ ⇒ ⇒ **新债**⇒ ⇒ ⇒ 口径改成「**resolver 只出报告，拦截由调用点显式做**」⇒ 5 处调用点同步去参 · ② **`unit_id` 填进 4 条单元级 PRX 规则**（PRX-V02 消费方 · PRX-V05/V06 产出方 · **PRX-V03 改成逐单元一条** ⇒ 「缺/多」各一条 ⇒ 才有 `unit_id`）⇒ ⇒ ⇒ ⚠️ **归属唯一才填**（多产出者/多消费者 ⇒ `None`，**不猜**）· PRX-V01 是**组分级** ⇒ `None` 正确 ⇒ ③ **`_StreamLike` Protocol 死代码删除**（零引用）· ④ 测试 **12 例**（三个入口**不许**再有该参数 + 源码里不许有 `_StreamLike` + `unit_id` 正例/反例/多义）⇒ ⇒ ⇒ **变异自证**：`_unique_unit_producing`/`_unique_unit_consuming` 返回 `None` ⇒ **3 例红** | 2026-12-08 |
| `TODO-247` | `.inp` **压力单位歧义**（parser 假定 kPa · 真实文件是 kg/cm²）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J）⇒ ⇒ ⇒ ① **单位从 `DIMENSION … STDPRES=` 推导**（标准压力数值**唯一确定单位**：kg/cm²=1.03323 · bar=1.01325 · kPa=101.325 · psia=14.6959 · mmHg=760 · 容差 0.5%）⇒ ⇒ ⇒ ② **缺 STDPRES / 认不出 ⇒ 回落 kPa + 警告**（**不猜** ⇒ 且保持迁移前行为 ⇒ 存量样本不受影响 + 用户看得见「单位未经确认」）· ③ `ProiiParseResult` 增 `pressure_unit` / `pressure_factor` · ④ ⚠️ **存量已入库的压力值不会自动订正**（历史数据仍是错的）⇒ ⇒ ⇒ 本批只保证**新导入正确** ⇒ **已知限制**（登记）· ⑤ 测试 **13 例**（5 个单位 + 四舍五入值 + 缺声明 + 认不出 + `_parse_streams` 因子 + 端到端 `parse_proii_files`）⇒ ⇒ ⇒ ⚠️ **回归风险已核**：PR-V10 是 **WARN**（不是 BLOCK）⇒ ⇒ ⇒ 新单位不会让真实样本**新红** | 2026-12-08 |
| `TODO-258` | 「已批准的交付物要**重发一版**」⇒ ⇒ ⇒ 须先**重开被绑定的记录** ⇒ ⇒ ⇒ 该机制**不存在** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J · **用户裁决 D-4 = 不做**）⇒ ⇒ ⇒ **登记为已知限制**（不动状态机 · 不动审计链）⇒ ⇒ ⇒ ⚠️ **残余**：① 「作废后另开一单」是现行替代路径（作废不产版本行 ⇒ 另起变更单）⇒ ⇒ ⇒ ② ⚠️ **与归档里的 TODO-069 冲突**（「一条记录只有一个变更单」）⇒ ⇒ ⇒ 将来若产品改口径要支持重发 ⇒ ⇒ ⇒ **必须先写计划 + 用户批准**（且要动旧裁决）⇒ ⇒ ⇒ ③ 与 **TODO-252** 成对（252 挡门 ⇒ 258 是门后的路）⇒ ⇒ ⇒ 现状维持 252 的闸宽窄（`APPROVED`/`OBSOLETE` 拒重发） | 2026-12-08 |
| `TODO-269` | 「计算端点**钉不钉基准**」＝ **未裁决的产品语义**（psychro / merkel 纯计算端点**不落库** ⇒ 改项目 BEDD 气压 ⇒ 同一项目两次算出来的**基准不同**）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 Q · **用户裁决 = 候选 B「钉」**）⇒ ⇒ ⇒ ① **两张表同批加列**（`psychro_results` + `cooling_tower_results` · 迁移 `p10_015` · Float · nullable · comment 与 ORM 逐字一致）⇒ ⇒ ⇒ ② **钉的值取服务端**（写路径 `resolve_atmosphere_basis` ⇒ 源 ∈ `PROJECT_BEDD` / `STANDARD` · **永不 REQUEST** · **客户端传值一律忽略** · 请求体**不加**该字段）⇒ ⇒ ⇒ ③ PATCH **不重钉**（溯源字段 create-only）⇒ ⇒ ⇒ ④ **回填脚本** `scripts/backfill_calc_results_atmosphere_pa.py`（幂等 · 冻结成**当前**基准 ⇒ **已知口径差**）⇒ ⇒ ⇒ ⑤ ⚠️ **加列 ⇒ 存量行 `record_hash` 载荷变 ⇒ 过期** ⇒ 回填脚本一并 `backfill_record_hash`（否则首次 STALE_RESOLVED 误报 `hash_changed`）⇒ ⇒ ⇒ ⑥ **守卫**：迁移 ↔ ORM 断言 **11 例** + 钉值/忽略/PATCH/回填 **12 例** | 2026-12-08 |
| `TODO-270` | merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`）⇒ ⇒ ⇒ ✅ 已闭（2026-12-09 · **批 R**）⇒ ⇒ ⇒ ① **后端**：`calculate_merkel` 改用 `resolve_atmosphere_basis` ⇒ 响应补 `atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ **契约变更** ⇒ baseline + 前端 `api.d.ts` 已滚 ② **前端**：`src/api/coolTower.ts`（新）+ `src/pages/cool_tower/MerkelPage.tsx`（**独立新页面** · 用户裁决）⇒ t1/t2/ia/L-G + **项目作用域** ⇒ 显示 `KaV/L` · 基准 **Pa→kPa** · 来源标签 · `formula_ref` · 422 走 `errorText` ③ **接线**：路由 `App.tsx` · wrapper · 菜单 ④ ⚠️ **类型只能 `export type … = components['schemas'][…]`**（手写 `interface` ⇒ 撞 `SAME_NAME_BASELINE` 棘轮）⑤ **MSW** handler（`devOnlyMockHandlers`）⇒ **精确等式清单同步改** + ajv POST 形状校验 ⑥ **手册** §3.10 + **§3.10.2**（+ 路由锚点 ⇒ `check_route_doc_coverage.py`）⑦ 测试 **后端 9 例**（`strict_client` + `grant_project` ⇒ **无权 ⇒ 404** · BEDD/STANDARD 各一例 · 手算 KaV/L≈0.9811）· **前端 8 例**（含 **没选项目 ⇒ 不发请求**）⇒ ⇒ ⇒ **变异自证 6 处实测全红** ⇒ ⇒ ⇒ ⚠️ **遗留另开 `TODO-271`**（`merkel_integral` 仍无落库路径） | 2026-12-09 |

### TODO-271: `merkel_integral`（Merkel 积分）**仍无落库路径** 🟡

**来源**：2026-12-09 · 批 R 关闭 TODO-270 时实测到的**范围外**残留。

**现状（实测）**：
- 批 R 新增的 `MerkelPage` **只算不落库**（纯计算端点 `POST /cool-tower/merkel`
  **不写 DB**）⇒ ⇒ ⇒ 冷却塔结果页的 `merkel_integral` 字段**仍是客户端手填**。
- ⇒ ⇒ ⇒ 手填值**没有公式溯源**、没有**生效基准**快照 ⇒ 与批 Q「落库行钉死基准」
  的口径**不一致**（钉了基准的行 vs 裸手填的积分列）。

**要做的**：
① 裁决「`merkel_integral` 是否随结果行落库」⇒ 若落 ⇒ ⇒ ⇒ 需在
   `POST /cool-tower/results` 侧接 `calc_merkel_kav_l`（批 N 已接线的那条路径）
   或由前端把计算结果回填 ⇒ ⇒ ⇒ **属产品语义裁决 ⇒ 须先写计划 + 用户批准**；
② 若落 ⇒ ⇒ ⇒ 须与批 Q 的 `cooling_tower_results.atmosphere_pa` **同批钉死**
   （服务端解析 · 客户端传值忽略）；
③ 把手填路径改成「先算后填」或直接禁用手填（**需裁决**）。

**归属**：**已裁决**（用户 · 2026-12-10）⇒ ⇒ ⇒ **计划已批准** ⇒ ⇒ ⇒ **下一批 S2j 落地**

#### 📌 2026-12-10 · **用户三条裁决**（D1 / D2 / D3）

⚠️ **本条**仍**开着**（计划已批准 ⇒ ⇒ ⇒ 落地 = 批 S2j ⇒ ⇒ ⇒ 落地后才闭）。

| 裁决点 | 取值 | 含义 |
|---|---|---|
| **D1** 落库形态 | **A · 加 4 列存入参** | `cooling_tower_results` 加 `merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`（Float · nullable）⇒ 公式**可重算**⇒ 不选 B（塞 `input_json`）不选 C（不落库） |
| **D2** 手填路径 | **乙 · 先算后填** | 前端必须**先调** `POST /cool-tower/merkel` 算出来 ⇒ 再带着**结果 + 4 个入参**提交 ⇒ ⇒ ⇒ **服务端重算并比对**（不一致 ⇒ 409）⇒ ⇒ ⇒ 手填值**不再是真相** |
| **D3** 基准来源 | **甲 · 一起落** | `cooling_tower_results` **与** `psychro_results` **两张表同批**加 `atmosphere_source`（String(16) · nullable · `PROJECT_BEDD` / `STANDARD`）⇒ 与批 Q 的 `atmosphere_pa` **成对**⇒ ⇒ ⇒ 存量行靠**幂等回填脚本**补 |

⇒ ⇒ ⇒ **计划已写** `docs/superpowers/plans/2026-12-09-todo-271-merkel-integral.md`
⇒ ⇒ ⇒ **落地批次 = 批 S2j**（迁移 `p10_016` · ORM · 落库服务重算 · schema · 回填脚本 · 契约滚 baseline）

⚠️ **连带**：**加列 ⇒ 既有行 `record_hash` 全失效**
（`compute_record_hash` 遍历**全部**列）⇒ ⇒ ⇒ 回填脚本必须调 `backfill_record_hash`
⇒ ⇒ ⇒ 且迁移**不得** import app 代码 ⇒ ⇒ ⇒ 回填 = **独立幂等脚本**
⇒ ⇒ ⇒ 列入 `docs/deploy-prerequisites.md`。

⚠️ **连带**：契约变更 ⇒ ⇒ ⇒ 须滚 `docs/openapi.json` + `openapi-baseline.json`
+ 前端 `openapi.snapshot.json` + `src/types/api.d.ts`。

#### 📌 2026-12-10 · **批 S2j 落地**（本条就此闭合）

⇒ ⇒ ⇒ 三条裁决**全部落地** ⇒ ⇒ ⇒ 落库的值 = **服务端重算值**。

**落地清单**：

| 项 | 落点 |
|---|---|
| 迁移 | `alembic/versions/p10_016_merkel_inputs_atmosphere_source.py`（`down_revision = p10_015`）⇒ **两张表**加 `atmosphere_source` + `cooling_tower_results` 加 4 个入参列（全部 nullable ⇒ 存量行行为不变）|
| ORM | `app/models/calc.py`（**同批**改 ⇒ 漂移盲区 bug-137）|
| 重算 + 校验 | `app/services/cool_tower/cool_tower_persist_service.py::_compute_merkel_value` ⇒ **先算后写**（409/422 ⇒ **一行都不落**）|
| 基准来源 | `app/services/atmosphere.py::resolve_atmosphere_basis` ⇒ 两张表写入路径都落 `atmosphere_source` |
| 契约 | 请求/响应 schema 各加字段 ⇒ 滚 `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts` |
| 回填 | `scripts/backfill_calc_results_atmosphere_source.py`（**幂等** · 只填 NULL · **并重算 `record_hash`**）⇒ 列入 `docs/deploy-prerequisites.md` ⑦ |
| 文档 | 滚 `docs/schema_compact_orm.md`（ORM 变了）|

**测试**：新文件 **4** 个（service 9 例 · API 3 例 · 回填 3 例 · 迁移 11 例）
+ 共享常量 `tests/merkel_inputs.py`（4 个入参 + 手算值 `0.9811336675149764`
⇒ ⇒ ⇒ 5 个测试文件用**同一组** ⇒ ⇒ ⇒ 改一处不漏）
+ **5 个老测试文件**（手填 `merkel_integral`）**同步改**（⇒ ⇒ ⇒ 这正是
「手填路径」被**消解**后的必然结果；其中 `tests/services/test_calc_results_atmosphere_pa.py`
走的是 **HTTP API** ⇒ ⇒ ⇒ 头几轮只补了走 service 的 ⇒ ⇒ ⇒ **默认车道**才把它照出来）。

**变异自证**：把**服务端的重算函数**换成哨兵值 ⇒ ⇒ ⇒ 落库值跟着变
⇒ ⇒ ⇒ 证明落库值**来自服务端计算路径** ⇒ ⇒ ⇒ 而**不是**客户端传值
⇒ ⇒ ⇒ **零生产源码削弱**（只动**计算函数**，不碰任何授权控制）。

⚠️ **已知口径差**（不是缺陷）：存量行的 `merkel_integral` **没有入参**
⇒ ⇒ ⇒ **复算不了** ⇒ ⇒ ⇒ 只能**保留原值** ⇒ ⇒ ⇒ 回填脚本会**报告**
这批行数（`merkel_integral_unrecomputable`）⇒ ⇒ ⇒ 与批 M / 批 Q 同族。

---

### TODO-276: mock 通道的 `workspace_id` **不是 UUID** ⇒ 真库会 422 ⇒ 浏览器回归**只证明 mock 通道** 🟡

**来源**：2026-12-10 · **批 S2k**（用户当场指出 + 裁决「**本批不动，登记遗留**」）。

**现状（实测）**：`pcs-frontend/src/mocks/seed/workspaces.ts` 的 seed 工作区 id 是
`'ws-formal-001'` / `'ws-formal-004'` / `'ws-personal-002'` / `'ws-temp-003'`
⇒ ⇒ ⇒ **都不是 UUID** ⇒ ⇒ ⇒ 而 `CoolTowerResultCreateRequest.workspace_id`
在契约里是 **`format: uuid`** ⇒ ⇒ ⇒ **真库会 422**（mock 通道不校验 ⇒ 不红）。

⇒ ⇒ ⇒ 后果：批 S2k 的浏览器回归**只证明「mock 通道」**，
**不证明「真库能落」**（⚠️ 同一个通道上的其它缺陷也会被一起遮住）。

⚠️ **为什么本批不动**（用户裁决）：改 seed 会**波及其它页面的 seed 断言**
（多处页面测试断言 `'ws-formal-001'` 这个字面量）⇒ ⇒ ⇒ 改 seed 是**独立的
一批**（连带改断言）⇒ ⇒ ⇒ 本批只登记。

**归属**：独立批（前端 seed 整改）；**须先确认**哪些断言依赖这些字面量。

**闭合**：2026-12-10 · **批 S2l** ⇒ ⇒ ⇒ 两个 ajv 实例注册 `uuid` 格式（零新依赖）⇒ ⇒ ⇒
**16 处** seed id 全量整改并常量化到 `src/mocks/seed/ids.ts` ⇒ ⇒ ⇒ 补 `GET /workspaces` 响应体校验
⇒ ⇒ ⇒ 批末审计再补两条（`config/assets` · `PATCH /projects/{id}/status`）⇒ ⇒ ⇒ **真库可接受**。

---

### TODO-277: mock 的 `POST /cool-tower/results` **不把新行加进 `GET` 列表** 🟢

**来源**：2026-12-10 · **批 S2k**（实现时发现）。

**现状**：`src/mocks/handlers.ts` 的 `POST /api/v1/cool-tower/results` handler
**无状态**（返回 201，但**不写回** `seedCoolTowerResults`）⇒ ⇒ ⇒ mock 通道上
「保存成功 → 到结果列表页看到新行」**看不到**（真库能看到）。

⚠️ **为什么没顺手修**：handler 是**模块级单例** ⇒ 往 `seedCoolTowerResults`
里 push 会**跨测试污染**（模块级共享 ⇒ 其它测试的 `total` / `items` 断言会被带偏）
⇒ ⇒ ⇒ 要修得引入**每个测试独立的 store**（改动面比本批大）。

**归属**：独立批（mock store 整改）；优先级低（只影响 mock 演示效果）。

**闭合**：2026-12-10 · **批 S2l** ⇒ ⇒ ⇒ 新增 `src/mocks/store.ts`（可变 store + `resetMockStores()`）⇒ ⇒ ⇒
`GET`/`POST`/`PATCH` 同读同写 ⇒ ⇒ ⇒ `tests/setup.ts` 的 `afterEach` reset ⇒ ⇒ ⇒
浏览器实测「保存 ⇒ 列表页看到新行」（`CT-S2L-SHOT-01`）⇒ ⇒ ⇒ ⚠️ 遗留另开 `TODO-278`。

---

---

## TODO-128: 全测试迁移到 `strict_client` —— 默认 client **测不到守卫缺陷** 🟡

**现状**（2026-11-09 · P9B-4 紧急批次发现）：`tests/conftest.py` 的 `client`
fixture 把 `UserProjectService.check_user_project_access` **mock 成永远 True**
⇒ 任何「端点缺项目守卫」的缺陷在它上面**一个都测不出来**。

⇒ 本批新增了 `strict_client`（**不** mock 守卫）+ `grant_project` fixture，
但**只**新写的守卫测试在用 ⇒ 其余测试**仍然**用默认 `client` ⇒
**其余模块若还有守卫缺口，照样测不出来**。

⚠️ **为什么本批不迁**：裁决「新旧并存」⇒ 「全测试迁移」登记为**独立债项**，
不拖住本批。

**方案**：`client` 逐步改名 `permissive_client`（语义更准），默认改成严格；
需要越权的测试显式请求 permissive 那个。

**触发条件**：下一批要审计**物流面之外**的模块守卫时（那时才会大面积撞上）。

⚠️ **2026-12-08 批 O 登记的具体实例**：`POST /api/v1/cool-tower/merkel`
（批 N 新增）的 200 用例走**默认 `client`** ⇒ ⇒ ⇒ **守卫被 mock** ⇒ ⇒ ⇒
**恒绿** ⇒ ⇒ ⇒ 该端点的项目守卫**从未被测到** ⇒ ⇒ ⇒ 补法 = 把那条用例
换成 `strict_client` + `grant_project`（并补一条**无权 ⇒ 404**）。
⚠️ **本条（TODO-128）就是它的归属债** ⇒ ⇒ ⇒ 不另开条目。

✅ **2026-12-08 · 批 P 已修掉这一个实例**（`POST /api/v1/cool-tower/merkel`）：
① 3 条端点用例换 `strict_client` + `grant_project`（种子数据 ORM 直造）·
② 新增**无权 ⇒ 404**（逐字同形：`code=HTTP_404` + `message="Project not found: {pid}"`）
+ **正向对照（有权 ⇒ 200）**· ③ 端点进 `AUDITED_PROJECT_SCOPED_ENDPOINTS`
⇒ ⇒ ⇒ **变异自证 2 处实测全红**（守卫「永远拒绝」⇒ 正向对照红 · 去掉守卫 ⇒ 404 用例红）
⇒ ⇒ ⇒ **旧测试文件实测在「去掉守卫」时 5/5 全绿** ⇒ ⇒ ⇒ 证实原先恒绿。
⚠️ **本条（TODO-128）本身仍开着** —— 只销掉**这一个**实例 ⇒ ⇒ ⇒ 其余端点**仍未审**。

### ✅ **2026-12-09 · 批 S1：request-pid 那一半已覆盖**（本条**仍开着** ⇒ 剩 S2+）

**交付**：`tests/api/v1/test_guard_matrix_strict.py`（**泛型守卫矩阵** · 端点集合
**从审计脚本 + `docs/openapi.json` 自动派生** ⇒ ⇒ ⇒ **新端点自动进矩阵**）

| 项 | 实测（2026-12-09）|
|---|---|
| 带项目守卫的端点（审计工具口径）| **185**（修工具前 **126** ⇒ ⇒ ⇒ 工具本身有 **3 条盲区**）|
| **S1 · request-pid**（请求带 `project_id` ⇒ ⇒ ⇒ 守卫判据完全由请求决定）| **105** ⇒ ⇒ ⇒ **逐条断**（无权 ⇒ 404 + 正向对照）|
| **S2 · record-scoped**（项目从**记录**反查 ⇒ ⇒ ⇒ 无权 404 与「记录不存在」404 **逐字同形** ⇒ ⇒ ⇒ 测了等于没测）| **80** ⇒ ⇒ ⇒ **登记 + 棘轮**（只许减不许增）⇒ 批 S2 逐模块补种子 |
| 正向对照通过（有权 ⇒ 非守卫 404）| **73** ⇒ ⇒ ⇒ 棘轮**只许增不减** |
| 显式暂缓清单（**带原因**，不许静默跳过）| 无权 ⇒ 404：**7**（multipart 3 + 仅 SYSTEM_ADMIN 4）· 正向对照：**26**（需领域种子 25 + 引擎 500 一条）|

⚠️ **两条断言缺一不可**：只测「无权 ⇒ 404」的话 ⇒ ⇒ ⇒「**永远拒绝**」的端点
也能过 ⇒ ⇒ ⇒ ⇒ ⇒ 所以每条端点还有一条**正向对照**（有权 ⇒ 不是 404）。

⚠️ **实测踩到的三个坑**（都写进文件头当纪律）：
① **`client` fixture 把守卫 mock 成永远 True** ⇒ ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；
② **角色闸在项目守卫之前** ⇒ ⇒ 用 `DESIGNER` 打只放行 `APPROVER` 的端点 ⇒ ⇒ **403 盖住 404**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 矩阵改为**运行时探测**角色（静态 `require_roles` 抽取**不够用** ——
仓里有 `require_roles(actor, *_roles_for(StateTransition.X))` 这种**间接**写法）；
③ **SYSTEM_ADMIN 会 bypass 项目守卫** ⇒ ⇒ ⇒ 兜底角色**绝不能**是它。

**顺带查出的 4 个真缺陷**（都已修）：`GET /util/results` **跨项目读** ·
三个「取全局最新一条」的 util 端点 ⇒ ⇒ ⇒ **越权用户拿不到自己的汇总** ·
`confirm_recalc` 的**守卫在记录不存在时整个不跑** ⇒ ⇒ ⇒ 端点照样 200 ⇒ ⇒ ⇒
而它随后跑的是**全局** CIA 扫描 ⇒ ⇒ ⇒ **越权用户能触发别人项目的 STALE 标记** ·
`source_aggregator` 读错 ORM 列名 ⇒ ⇒ ⇒ `POST /util/aggregate` **恒 500**。

**棘轮**（新）：① 有守卫的端点**必须**落在 S1 矩阵 ∪ S2 台账 ∪ **显式豁免清单**
⇒ ⇒ ⇒ **新端点不登记就红**（merkel 就是这样漏掉的）② 台账 `AUDITED_PROJECT_SCOPED_ENDPOINTS`
下限 **15 → 19**（= 实际条数 ⇒ ⇒ ⇒ 此前**可静默删 4 条**）③ 人工台账 ↔ 矩阵的**漂移闸**
（差集每条**带理由** + **自证**「差集里的端点确实没有端点级守卫」）
④ `strict_client` 的 **URL 扫描扩到 `@pytest.mark.parametrize` 参数表**
（⚠️ 只算「**这个 strict_client 测试自己用到的**」那张表 ⇒ ⇒ ⇒ 否则同文件别的测试的 URL
会被误算成它的覆盖 ⇒ ⇒ ⇒ **棘轮变空转** ⇒ ⇒ ⇒ 空转的棘轮＝没有棘轮）。

⚠️ **本条（TODO-128）仍开着** —— S1 只覆盖了 **105 / 185** ⇒ ⇒ ⇒
**80 个 record-scoped 端点**归**批 S2+**（各自需 ORM 种子）。

### 🟡 **2026-12-09 · 批 S2（第一部分）：record-scoped 的 19 个端点已覆盖**（本条**仍开着**）

**为什么 S2 不能照抄 S1**：record-scoped 端点（项目从**记录**反查）的守卫 404 与
端点自己抛的「记录不存在」404 **逐字同形** ⇒ ⇒ ⇒ **只看状态码分不出**
「被守卫拒绝」与「记录不存在」⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ **测了等于没测**
（bug-2198）⇒ ⇒ ⇒ **必须造真的 ORM 种子**：记录**确实存在** ⇒ ⇒ ⇒ 404 **只能**来自守卫。

**交付**：

| 文件 | 作用 |
|---|---|
| `tests/guard_matrix_common.py`（新）| S1 ↔ S2 **共用件**（种子规格 + `S2_COVERED` + 角色候选）⇒ ⇒ ⇒ 避免**两边互相 import** 造成**import 环** |
| `tests/api/v1/test_guard_matrix_s2.py`（新）| 批 S2 的断言（无权 ⇒ 404 · 有权 ⇒ 非 404 · **零写入**）|
| `tests/api/v1/test_guard_matrix_strict.py`（改）| S1 的「剩余台账」**减去** `S2_COVERED` ⇒ ⇒ ⇒ 台账 **79 → 60**（棘轮基线同步）|

**本批覆盖的 19 个端点**（6 个结果表族 × GET/PATCH/DELETE = 18 + `GET /util/results/{id}`）：
`/cool-tower/results` · `/psychro/results` · `/flare/results` · `/filtration/results` ·
`/open-channel/results` · `/cost-est/results` · `/util/results/{util_result_id}`。

**三条断言**（缺一不可）：

1. **无权 ⇒ 404**（记录**真的存在** ⇒ ⇒ ⇒ 404 只能来自守卫）
2. **有权 ⇒ 非守卫 404**（正向对照 ⇒ ⇒ ⇒ 只测 ① 的话「**永远拒绝**」的端点也能过）
3. **零写入**（PATCH/DELETE/POST 被拒后**行的全部列快照不变**）⇒ ⇒ ⇒ 抓「**先写后鉴权**」
   （bug-2039 那种）⇒ ⇒ ⇒ 只看状态码**看不出**区别。

**新棘轮**：① S2 覆盖只许增不许减（`test_s2_covered_never_shrinks`）② S2 覆盖的每一条
**确实**被审计工具判成 `authz`（**防清单静默过期**）③ S1 ∩ S2 不许重叠（防覆盖数虚高）。

**变异自证 3 处**（全部实测红 ⇒ 还原复跑绿）：M4「给无权调用者也授权」⇒ 「无权 ⇒ 404」
**19 红** · M5「模拟守卫之前就写了」⇒ 「零写入」**10 红**（PATCH/DELETE 的 5 个族；
`CostEstResult` **没有** `tag_number` 列 ⇒ 那 2 条不红是**列名不存在**，不是断言没生效）·
M6「从覆盖里删掉一族」⇒ 两条反向棘轮**2 红**。

⚠️ **生产侧等价变异被安全分类器拦**（把 `PATCH /cool-tower/results/{id}` 改成
「先写后鉴权」）⇒ ⇒ ⇒ 改用**等价的测试侧观察点**（同批 S1 的 M2 口径）⇒ ⇒ ⇒
**不把 fail-open 留在工作树里**。

⚠️ **本条（TODO-128）仍开着** —— 已覆盖 **106 + 19 = 125 / 185** ⇒ ⇒ ⇒
**60 个 record-scoped 端点**待补（各自需 ORM 种子 ⇒ ⇒ ⇒ **按模块分批**）：
`records/{module}` 12 · `deliverables` 8 · `equipment` 6+1 · `imports` 3 · `report` 3 ·
`change-impact` 3 · `flash` 3 · `heat` 2 · `workspaces` 2 · `records/piping` 6 ·
`checklist` 1 · `cost-est` 4 · `sep-equip` 1 · `util` 3 · `workflow-progress` 1。

### ⚠️ 2026-12-09 · 批 S2（**第二部分**）—— `records/{module}` 族 14 条 + 审计工具的**第四条盲区**

**先说工具的洞**（本批的**真发现**，不是补用例）：

`scripts/audit_list_endpoints.py` 的间接守卫解析**只解析同模块的本地函数**
⇒ ⇒ ⇒ `record_edits.py` 的 `from app.api.v1.records_actions import load_record`
里的守卫**看不见** ⇒ ⇒ ⇒ `GET /records/{module}/{record_id}/edits` 被判成 `role_only`
⇒ ⇒ ⇒ ⇒ **它掉出了守卫台账 ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」**（bug-2328）。

⇒ ⇒ ⇒ 修法：**顺着 import 图走**（只认 `app.api.v1.*` 的 import · 只解析**确实被调用过**的
名字 · 解析到的守卫必须真在那个 helper 的体里）⇒ ⇒ ⇒ 输出新增 `cross_module_guards` 字段
⇒ ⇒ ⇒ **守卫端点 185 → 186**（**只翻 1 个** ⇒ ⇒ ⇒ 那「1」就是没引入误配的证据）。

**交付**：

| 文件 | 作用 |
|---|---|
| `scripts/audit_list_endpoints.py`（改）| 跨模块间接守卫解析 + `cross_module_guards` 字段 |
| `tests/scripts/test_audit_list_endpoints.py`（改）| **合成夹具**（可控地造出跨模块形状）+ **反向夹具**（helper 里没守卫 ⇒ 仍 `none`）+ **真模块回归**（`record_edits` 必须全 `authz`）|
| `tests/guard_matrix_common.py`（改）| `S2Spec` 加 `fixed_params` / `guard_code` 两个字段 + `_record_specs()` 14 条 + `build_url()` |
| `tests/api/v1/test_guard_matrix_s2.py`（改）| 断言加「**码**」这一层 + 正向对照改成「**不是守卫的 404**」|
| `tests/api/v1/test_guard_matrix_strict.py`（改）| S1 剩余台账 **60 → 47**（基线同步）|

**本批新增覆盖的 14 个端点**（`records/{module}/{record_id}/*` 族，全部走
`records_actions.load_record` ⇒ ⇒ ⇒ **一个** `PipingResult` 种子 ⇒ ⇒ ⇒ **14 条**断言）：
`obsolete` · `request-reversal` · `reversal-decision` · `submit-approval` · `approval-step` ·
`abandon-change` · `comments`(GET/POST) · `initiate-change` · `apply-change` ·
`change-notice`(GET/POST) · `change-notice/cancel` · `edits`。

**断言变强的两处**（本批的关键设计）：

1. **负向**：404 **且** `code == RECORD_NOT_FOUND` ⇒ ⇒ ⇒ 业务自己抛的 404
   （`CHANGE_NOTICE_NOT_FOUND` 等）**混不进来**；
2. **正向**：断的是「**不是守卫的 404**」⇒ ⇒ ⇒ **不能**写成「非 404」
   ⇒ ⇒ ⇒ 否则 `POST .../change-notice/cancel` 的业务 404 会把正向对照**绊倒**
   ⇒ ⇒ ⇒ ⇒ 断言被「修」成放水。

⚠️ **码也不是万能的**：`load_record` 对「记录不存在」与「守卫拒绝」**用同一个码**
⇒ ⇒ ⇒ 真正的牙齿是 **ORM 种子**（记录真的在 ⇒ ⇒ ⇒ 404 只能来自守卫）⇒ ⇒ ⇒
**种子 + 码**两者缺一不可。

**变异自证 4 处**（全部实测红 ⇒ 还原复跑绿）：M1「关掉跨模块解析」⇒ 审计工具 2 条 +
矩阵自证 1 条**红**（`/edits` 掉出 `authz`）· M2「从种子表删掉一条」⇒
「覆盖只许增不许减」**红** · M3「给无权调用者也授权」⇒ 负向**33 红** ·
M4「撤掉正向对照的授权」⇒ 正向**33 红**。

⚠️ **本条（TODO-128）仍开着** —— 守卫端点基线 **185 → 186**（工具修好盲区后多了一个）
⇒ ⇒ ⇒ 已覆盖 **106 + 33 = 139 / 186** ⇒ ⇒ ⇒ **47 个 record-scoped 端点**待补：
`deliverables` 8 · `equipment` 6+1 · `cost-est` 4 · `imports` 3 · `report` 3 ·
`util` 3 · `change-impact` 3 · `flash` 3 · `heat` 2 · `workspaces` 2 · `records/piping` 6 ·
`checklist` 1 · `sep-equip` 1 · `workflow-progress` 1 · `equipment-list` 1。

### ⚠️ 2026-12-09 · 批 S2（**第三部分**）—— `records/piping` 6 + `change-impact` 3

**本批无工具改动**（守卫端点仍 **186**）⇒ ⇒ ⇒ 只是**补 9 条断言** ⇒ ⇒ ⇒
S2 已覆盖 **33 → 42** · S2 剩余台账 **47 → 38** ⇒ ⇒ ⇒
**186 = 106（S1）+ 38（S2 剩余）+ 42（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

**交付**：

| 文件 | 作用 |
|---|---|
| `tests/guard_matrix_common.py`（改）| `S2Spec` 加 `query` / `query_from_seed` / `body_from_seed` / `zero_write` 四个字段 + `_piping_specs()` 6 条 + `_change_impact_specs()` 3 条 + `build_body()` |
| `tests/api/v1/test_guard_matrix_s2.py`（改）| 请求带 query / body 种子 + 「零写入」支持 `count` 模式（新建型端点）+ 覆盖棘轮 **33 → 42** |
| `tests/api/v1/test_guard_matrix_strict.py`（改）| S2 剩余台账基线 **47 → 38** |

**本批新增覆盖的 9 个端点**（复用已存在的 `PipingResult` 种子 ⇒ **零新增 ORM 种子**）：
`records/piping` 族 6（列表 / 详情 / 新建 / 转移 / 废弃 / 快照）·
`change-impact` 族 3（`confirm-recalc` / `confirm` / `manual-adjust`）。

**三个新坑（本批踩出来的）**：

1. **`records/piping` 的守卫在「工作区」上**（不是记录上）
   ⇒ ⇒ ⇒ `require_workspace_access_or_404` ⇒ ⇒ ⇒ 码 = `WORKSPACE_NOT_FOUND`
   ⇒ ⇒ ⇒ 与「记录不存在」的 `HTTP_404` **不同** ⇒ ⇒ ⇒ 码这一层能分辨。
   ⚠️ `workspace_id` 是**必填 query 参数**（`?workspace_id=…`）⇒ ⇒ ⇒ 新增 `query_from_seed`。
2. **「零写入」的快照法对「新建」型端点恒真**（新建的行不在种子行里 ⇒ 快照看不见）
   ⇒ ⇒ ⇒ 改断**行数**（`zero_write="count"`）⇒ ⇒ ⇒ 否则这条断言是**假绿**。
3. **`change-impact` 的守卫码与业务码逐字同形**（都是 `HTTP_404`，文案还被**故意**做成
   同形以防枚举 · TODO-187b）⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**（记录真的在 ⇒ ⇒ ⇒ 404 只能来自守卫）。

**变异自证 6 处**（全部实测红 ⇒ 还原复跑绿）：
M1「删掉一条种子」⇒ 覆盖棘轮 + 台账棘轮**红** ·
M2「给无权调用者也授权」⇒ 负向**42 红** ·
M3「撤掉正向对照的授权」⇒ 正向**42 红** ·
M4「把 piping 族的守卫码改成 `HTTP_404`」⇒ 负向**6 红**（证明码这一层真在分辨）·
M5「去掉 `workspace_id` query」⇒ 负向**6 红**（证明 query 真在守卫路径上）·
M6「给新建端点授权让它真写进去」⇒ 「零写入」**行数**断言**红**（1 → 2）（证明它非恒真）。

⚠️ **本条（TODO-128）仍开着** —— 已覆盖 **106 + 42 = 148 / 186**
⇒ ⇒ ⇒ **38 个 record-scoped 端点**待补：
`deliverables` 8 · `equipment` 6+1 · `cost-est` 4 · `imports` 3 · `report` 3 ·
`util` 3 · `flash` 3 · `heat` 2 · `workspaces` 2 ·
`checklist` 1 · `sep-equip` 1 · `workflow-progress` 1 · `equipment-list` 1。

### ⚠️ 2026-12-09 · 批 S2（**第四部分**）—— `util` 3 + `heat` 2 + `checklist` 1 + `supplier` 6

**本批无工具改动**（守卫端点仍 **186**）⇒ ⇒ ⇒ 只是**补 12 条断言** ⇒ ⇒ ⇒
S2 已覆盖 **42 → 54** · S2 剩余台账 **38 → 26** ⇒ ⇒ ⇒
**186 = 106（S1）+ 26（S2 剩余）+ 54（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

**交付**：

| 文件 | 作用 |
|---|---|
| `tests/guard_matrix_common.py`（改）| `S2Spec` 加 `query_from_pk` 字段（值取自**种子的 PK**）+ `_util_specs()` 3 + `_heat_specs()` 2 + `_checklist_specs()` 1 + `_supplier_specs()` 6 + 3 组新 ORM 种子 |
| `tests/api/v1/test_guard_matrix_s2.py`（改）| 「零写入」断法补 `"PUT"` + 覆盖棘轮 **42 → 54** |
| `tests/api/v1/test_guard_matrix_strict.py`（改）| S2 剩余台账基线 **38 → 26** |

**本批新增覆盖的 12 个端点**（**3 组新 ORM 种子** · `HeatResult` / `ProjectInputChecklist` / `EquipmentList`）：
`util` 族 3（`/util/summary` · `/util/energy-consumption` · `/util/water-balance`）·
`heat` 族 2（`GET /heat/{heat_id}` · `POST /heat/{heat_id}/weight-estimate`）·
`checklist` 族 1（`PUT /checklist/items/{checklist_id}`）·
`supplier` 族 6（`actual-data` 读 / `PUT actual-data` / `deviation-report` / `deviation-report/export` / `actual-data/confirm` / `actual-data/check`）。

**三个新坑（本批踩出来的）**：

1. **记录 id 在「**可选 query**」里** ⇒ ⇒ ⇒ 必须显式钉住那条记录的 PK
   （`util_result_id: uuid.UUID | None = Query(None, "缺省 = 最新一条")`）
   ⇒ ⇒ ⇒ 不传 ⇒ 端点走「**取最新一条**」分支 ⇒ ⇒ ⇒ 无权者**一个项目都没被授权**
   ⇒ ⇒ ⇒ 那条分支**必然空** ⇒ ⇒ ⇒ 端点抛 404 ⇒ ⇒ ⇒ 与守卫的 404 **同码**
   ⇒ ⇒ ⇒ **负向断言恒真** ⇒ ⇒ ⇒ 新增 `query_from_pk`（值取自**种子的 PK**）。
2. **「零写入」的断法按 **HTTP 方法**枚举** ⇒ ⇒ ⇒ **漏了 `PUT`**
   ⇒ ⇒ ⇒ `PUT /checklist/items/{id}`（改 status + 写 Audit）与
   `PUT /equipment/{id}/actual-data`（整台替换实测值）两个**会写**的端点
   ⇒ ⇒ ⇒ 写痕**没人管** ⇒ ⇒ ⇒ 假绿 ⇒ ⇒ ⇒ 补 `"PUT"` 进那个元组。
3. **同族端点的**角色闸**不同**（`supplier` 的 `actual-data/check` 要 **REVIEWER**+，
   而 `actual-data/confirm` 要 DESIGNER+）⇒ ⇒ ⇒ 兜底角色 DESIGNER 撞**角色闸**
   ⇒ ⇒ ⇒ **403 盖住 404** ⇒ ⇒ ⇒ 越权断言变 no-op
   ⇒ ⇒ ⇒ 靠矩阵的**运行时角色探测**换人（兜底角色**绝不能**是 `SYSTEM_ADMIN`
   ⇒ ⇒ ⇒ 它 **bypass** 项目守卫 ⇒ ⇒ ⇒ 「无权 ⇒ 404」恒绿）。

**变异自证 7 处**（全部实测红 ⇒ 还原复跑 **293 passed / 40 skipped**）：
M1「删一条种子（`GET /util/summary`）」⇒ 覆盖 + 台账棘轮**2 红** ·
M2「给无权调用者也授权」⇒ 负向**54 红** · M3「撤掉正向对照的授权」⇒ 正向**54 红** ·
M4「heat 族 `guard_code` 从 `HEAT_NOT_FOUND` 改成 `HTTP_404`」⇒ **2 红**（码这一层在分辨）·
M5「`query_from_pk` 的值换成随机 UUID」⇒ **3 红**（query 的**值来源**在承重）·
M6「让 `PUT /checklist/items/{id}` 真的写进去」⇒ 「零写入」快照**1 红** ·
M7「拿掉兜底角色里的 `REVIEWER` / `APPROVER`」⇒ **2 红**（角色探测在承重）。

⚠️ **M6 第一次跑没打中意图的层** ⇒ ⇒ ⇒ 红在了「**码**」那一层 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 「零写入」那层**根本没跑到** ⇒ ⇒ ⇒ 要把 404 断言**和**码断言**一起**跳过
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **教训**：分层断言要**逐层**变异 ⇒ ⇒ ⇒ 红在**上一层**时别当成「这一层有牙」。

⚠️ **本条（TODO-128）仍开着** —— 已覆盖 **106 + 54 = 160 / 186**
⇒ ⇒ ⇒ **26 个 record-scoped 端点**待补：
`deliverables` 8 · `cost-est` 4 · `imports` 3 · `report` 3 · `flash` 3 ·
`workspaces` 2 · `sep-equip` 1 · `workflow-progress` 1 · `equipment-list` 1。

### ⚠️ 2026-12-09 · 批 S2e（**第五部分 · 收尾**）—— 最后 25 个 record-scoped 端点

**本批无工具改动**（守卫端点仍 **186**）⇒ ⇒ ⇒ 只是**补 25 条断言** ⇒ ⇒ ⇒
S2 已覆盖 **54 → 79** · S2 剩余台账 **26 → 1** ⇒ ⇒ ⇒
**186 = 106（S1）+ 1（S2 剩余）+ 79（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

⚠️ 剩下那 **1** 条是 `PATCH /workspaces/{workspace_id}/archive` ⇒ ⇒ ⇒ **显式豁免**
（`GUARD_EXEMPTIONS`，带可复核理由）⇒ ⇒ ⇒ 理由：角色闸要 `SYSTEM_ADMIN`
⇒ ⇒ ⇒ 而管理员 **bypass** 项目守卫 ⇒ ⇒ ⇒ 「无权 ⇒ 404」**永远造不出来**。

**交付**：

| 文件 | 作用 |
|---|---|
| `tests/guard_matrix_spec.py`（**新** · 框架件）| `S2Spec` + `S2AuxSeed` + 种子/URL/请求体构造器（`prepare` 钩子 · `pre_seeds`/`post_seeds`/`main_refs` · `pk_from_workspace`）|
| `tests/guard_matrix_s2e_specs.py`（**新**）| 批 S2e 的 **25** 条规格（9 组端点）|
| `tests/api/v1/test_guard_matrix_s2.py`（改）| `_seed` 支持三种主记录形态 + aux 链；「零写入」改**按写面**断（GET 也断）|
| `tests/api/v1/test_guard_matrix_strict.py`（改）| 豁免清单 + 新棘轮 `test_s2_ledger_only_holds_exempted_endpoints` |

**本批新增覆盖的 25 个端点**：
`deliverables` 8 · `cost-est` 4 · `imports` 3 · `report` 3 · `flash` 3 ·
`sep-equip` 1 · `workflow-progress` 1 · `workspaces` 1（GET）· `equipment-list` 1。

**三个新坑（本批踩出来的）**：

1. **主记录不总是「一条 ORM 行」** ⇒ ⇒ ⇒ `Stream`（要 `StreamService.create`
   才有可计算的组分/状态点 ⇒ 直造被输入校验拒 ⇒ **正向对照假红**）·
   `ReportFile`（`/download` 要**磁盘上真有**那个文件）⇒ ⇒ ⇒ 框架补 `prepare` 钩子
   （**返回那一行** = 接管主记录；**返回 `None`** = 只做副作用）。
2. **一条端点要别的记录做种子 ⇒ 是一条链** ⇒ ⇒ ⇒ `Deliverable.matrix_id`
   **NOT NULL + FK** ⇒ ⇒ ⇒ 须先造 `SignatureMatrix` ⇒ ⇒ ⇒ `issue` 还要
   `ProjectSignatureMatrixBinding`（否则 `_assert_matrix_bound` ⇒ 409）
   ⇒ ⇒ ⇒ **「矩阵存在」≠「矩阵绑在这个项目上」** ⇒ ⇒ ⇒ 框架补
   `pre_seeds` / `post_seeds` / `main_refs`。
3. **有一类端点的守卫永远触发不了** ⇒ ⇒ ⇒ `PATCH /workspaces/{id}/archive`
   角色闸要 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 管理员 **bypass** 项目守卫 ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ 「无权 ⇒ 404」**永远造不出来** ⇒ ⇒ ⇒ ⇒ ⇒ **显式豁免 + 理由**
   ⇒ ⇒ ⇒ 并加**新棘轮**：S2 台账里剩下的**必须**是显式豁免的那些。

⚠️ **附带一条**：**「零写入」的断法不再按 HTTP 方法枚举**（原来漏了 `GET`）
⇒ ⇒ ⇒ 改成按**写面**（`row` / `count` / `row+count` + `zero_write_model`）
⇒ ⇒ ⇒ `GET /workspaces/{id}`（守卫**之后**才写 `last_accessed_at`）的写序**也管得到**。

**变异自证 8 处**（全部实测红 ⇒ 还原复跑 **161 passed + 182 passed / 40 skipped**）：
M1「删掉一条规格（`POST /flash/dew`）」⇒ 覆盖 + 台账棘轮**2 红** ·
M2「给无权调用者也授权」⇒ 负向**79 红** ·
M3「撤掉正向对照的授权」⇒ 正向**79 红** ·
M4「flash 族 `guard_code` 从 `SIM_STREAM_NOT_FOUND` 改成 `HTTP_404`」⇒ **3 红** ·
M5a「让零写入的**快照**判据吃到一次真写」⇒ **78 红**（含 GET 族）·
M5b「让零写入的**行数**判据吃到一次真新建」⇒ **13 红** ·
M6「拿掉兜底角色里的 `REVIEWER`/`APPROVER`」⇒ **3 红** ·
M7「把豁免清单的键改掉」⇒ **1 红**。

**解法文档**：`docs/solutions/testing-issues/record-scoped-seed-shapes-and-guard-exemptions.md`

⚠️ **本条（TODO-128）仍开着** —— 已覆盖 **106 + 79 = 185 / 186**
⇒ ⇒ ⇒ 余 **1** 条 = 显式豁免的 `PATCH /workspaces/{workspace_id}/archive`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **矩阵面已闭** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 余下的是**工具面**的债
（审计工具看不见跨模块 service 层守卫 ⇒ TODO-273）。

### ✅ **2026-12-11 · 批 S2m：本条收口**（存量 0 缺口 + 增量有棘轮 + 默认 client 真守卫）

**实测起点**（2026-12-10）：**存量没有缺口** —— 带 `project_id` 维度的 114 个端点里
109 个有守卫 ⇒ ⇒ ⇒ 余 5 个逐条判定**都不是缺口**（筛选参数 / 授权目标 / 静态文件）。
⇒ ⇒ ⇒ 洞在**增量**（新端点漏守卫**没人拦**）+ **工具面**（审计脚本两处盲区）。

**T1 · 审计脚本两处盲区**（`818d76ea`）：① `_decorator_route` 只认名为 `router` 的变量
⇒ ⇒ ⇒ `sim_imports_query.py` 的 `@project_router.get` **整条漏掉**
⇒ ⇒ ⇒ 改认**任意** `APIRouter` 变量名、且按**装饰器所在的那个变量**取前缀；
② 跨模块守卫解析认不出 `DefinitionService(db).get(...)` 这种**实例方法调用**
⇒ ⇒ ⇒ 5 条被误判 `role_only` ⇒ ⇒ ⇒ **守卫端点 186 → 225**
（S1 **106 → 112** · S2 已覆盖 **79 → 112**）。

**T2 · 前向棘轮**（`f48d923e`）：新文件
`tests/api/v1/test_project_scope_forward_ratchet.py`（**11 例**）
⇒ ⇒ ⇒ 端点集合**现场**从 `app.openapi()` 生成（**不用**导出的 `docs/openapi.json`
⇒ ⇒ ⇒ 忘了 regen 也不会瞎）+ 审计工具（源码解析）**两源交叉**
⇒ ⇒ ⇒ 规则 4「契约里有 · 工具没收录 ⇒ 红」⇒ ⇒ ⇒ **新端点漏守卫 ⇒ 立刻红**。

**T3 · 修 `report/styles` 读面 IDOR**（`5666de03`）：单条 `GET /report/styles/{style_id}`
补 404 项目守卫（**无权**与**不存在**逐字同形）+ 列表改用 `authorized_project_ids` 过滤
⇒ ⇒ ⇒ 跨项目读**关闭**。

**T4 · 路线 D**（`e42fe5fb`）：默认 `client` **真跑守卫** ⇒ ⇒ ⇒ 无权 ⇒ **自动补一条授权行**
（`role=DESIGNER` · `granted_by=None` · **不 commit** · 已有行**含 revoked** 一律不动）
⇒ ⇒ ⇒ 连带补缺失的 `users` 父行（FK 硬要求）· `projects` 父行**仅在 FK 真报错时**补
⇒ ⇒ ⇒ 配套 `no_auto_grant` opt-out（守卫语义用例的逃生口）+ 规格测试
`tests/api/v1/test_client_auto_grant.py`（**4 条语义**）+ 查询数断言**分两桶**
（业务 / 授权层 ⇒ 真守卫带来的**每请求常数**授权查询**不进**业务预算，
但**单独钉住**「授权层不随行数增长」）。
⚠️ **破坏面**：T4 首跑 **257 红**（`projects.workspace_id` NOT NULL ⇒ 缺父行）
⇒ ⇒ ⇒ 收敛到 **2 例**（查询数断言）⇒ ⇒ ⇒ **远低于**「>20 例 ⇒ 拆批」的阈值
⇒ ⇒ ⇒ ⇒ **不拆批**。

**T5 · 台账与文档**：守卫端点基线 **186 → 225** 已在
`tests/api/v1/test_guard_matrix_strict.py` 的豁免清单注释里同步。

⚠️ **本批只登记不修的遗留**：`GET /report-builder/executions/{task_id}` 调
`DefinitionService.get` 时**漏传 `actor_roles`** ⇒ ⇒ ⇒ `SYSTEM_ADMIN` 在该轮询端点
可能被 **404**（**口径不一致**，不是越权）⇒ ⇒ ⇒ 归 `TODO-279`。

⚠️ **口径保留**：「守卫断言一律用 `strict_client`（或 `no_auto_grant`）」这条**不变**
⇒ ⇒ ⇒ 归 `TODO-141` 继续跟进；本条闭的是「**默认 client 测不到守卫缺陷**」这个根。

**闭合**：2026-12-11 · **批 S2m** ⇒ ⇒ ⇒ 存量 0 缺口 + 增量有棘轮 + 默认 `client` 真守卫
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条闭**。
## TODO-091: `project_templates.record_approval_config` 作废（**只有注释、无消费方**）🟡

**What:** `project_templates.default_config_json` 里的 `record_approval_config`
**没有任何消费方**（全仓只命中那一处注释）⇒ 2026-10-27 的裁决 **R-17** 把
「记录侧多级批准链」的定义源定为**项目绑定的 `module='RECORD'` 签署矩阵**
⇒ 这个配置项**彻底作废** ⇒ 建议从项目模板的默认配置里**删掉**（或明确标注
「已废弃，批准链见签署矩阵」）。

**Why:** 留着它 ⇒ 下一个读项目模板的人会以为「多级批准链在这里配」⇒ 去那里
找配置 ⇒ 找不到（因为没消费方）⇒ 白费时间。开发阶段**无历史配置数据**要清理
⇒ 现在删成本最低。

**Pros:** 消掉一个会误导人的配置项；项目模板的默认配置只留**真在用**的键。

**Cons:** 改 `project_templates` 的默认 JSON ⇒ 属于「模板内容」变更 ⇒ 要确认
没有别处按 key 读它（已查：零命中）。

**Context:** 2026-10-27 `/plan-eng-review` 复审 P9B-2 计划时发现 ⇒ 裁决 R-17
（批准链定义源 = 签署矩阵）⇒ 顺带发现这个配置项作废。证据：`app/models/project.py`
的 `default_config_json` 里那句注释 + **全仓零消费方**。

**Depends on / blocked by:** 无（独立）。**归属：** 项目模板相关批次（PMS / P2）；
**触发条件：** 下次改 `project_templates` 表 / 模板默认配置时一并删。

### ⚠️ 2026-12-01 复核：**只剩「字段」那一半**（键与注释已无误导）

| 原描述 | 实测（2026-12-01）|
|---|---|
| `default_config_json` 里有 `record_approval_config` 键 | ❌ **没有** —— `ProjectTemplateConfig` 的 7 段是 `record_approval` / `stream_approval` / `numbering` / `customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role` ⇒ ⇒ ⇒ **键名都对不上** |
| SQL 注释列的那 7 个名字 | ❌ **全是旧名** ⇒ ⚠️ **改注释 = 改 schema** ⇒ ⇒ ⇒ 要迁移 ⇒ ⇒ ⇒ **不划算** ⇒ ⇒ ⇒ 改为在**代码里注明**这处漂移 |
| 字段 `ProjectTemplateConfig.record_approval` | ⚠️ **还在**（且**只有 schema 内部**引用它：与 `signature_matrix` 的互斥校验）⇒ ⇒ ⇒ **无消费方** ⇒ ⇒ ⇒ **删它 = 破坏契约** ⇒ ⇒ ⇒ ⇒ **交人裁** |

⇒ ⇒ ⇒ **本条现在只剩「`record_approval` 这个无消费方的字段」** ⇒ ⇒ ⇒
其余（键 · 注释的误导）**已处理**：键名对不上这件事**反而证明了**它没在用。

## TODO-196: DMC 专用组分的 CAS 号**待工艺室签字**（P10-C · T4 引入） 🟡
### ⚠️ 2026-11-23：已用**公开源**逐条核完 ⇒ ⇒ **查出并修掉 3 条错号**

**现状**（2026-11-19 · P10-C · T4）：

PRO/II 的 DMC `.inp`（`sample/dmc.inp`）的 `COMPONENT DATA` 段用的是**装置缩写**
（PO / PROPCARB / DMCARB / 12PG / DIPRPGLY / TPG / AA / OXYLENE / MOXYPROH /
PROPALD）⇒ ⇒ 别名表里没有 ⇒ ⇒ 组成落不到 CAS ⇒ ⇒ 「导入 ⇒ 物性补全」断链。

⇒ ⇒ 本批（**人裁决：「我补 CAS 号并标注待确认」**）补了：
① `alias_registry` 的 **10 条** DMC 别名 ⇒ 规范名；
② `app/services/component_cas.py` 的 **10 条** 规范名 → CAS
⇒ ⇒ **CAS 是按公开的化学物质登记号填的** ⇒ ⇒ **未经工艺室逐条核对**。

⚠️ **为什么要核对**：CAS 错 ⇒ ⇒ 组成错 ⇒ ⇒ 闪蒸算出**错**的结果
⇒ ⇒ 而错组成比没组成**危险得多** ⇒ ⇒ 这 10 条应当由工艺室确认后再投产。

⚠️ **兜底已经在了**：任何一条 CAS 认不出来 ⇒ ⇒ 该流的组成**整个作废**
（`composition_json = None`）+ 告警 ⇒ ⇒ **不会**带着错 CAS 落库。

**归属**：**工艺室确认**（⇒ ⇒ 确认完在本条里把 CAS 号逐条核一遍 + 记确认人/日期）

⚠️ **2026-11-19 人裁：维持现状**（选项 ②）⇒ ⇒ **未确认的 CAS 照常落库、
照常过送审门禁** ⇒ ⇒ 只靠**人工登记**这条 TODO 兜着
⇒ ⇒ ⇒ ⚠️ 风险照旧：**CAS 错了 ⇒ ⇒ 组成错 ⇒ ⇒ 闪蒸算出错的结果**
⇒ ⇒ ⇒ 投产后端点必须**先**把这条关掉。
⇒ ⇒ ⇒ （曾提过「送审门禁拒收含未确认组分的组成」这条更严的路 ⇒ ⇒
人裁选了维持现状 ⇒ ⇒ **不做**。）

---

### 2026-11-23 · 「CAS 号可以网络查询」⇒ ⇒ 核完 + 修掉 3 条（bug-2197）

**你问的**：CAS 号能网络查吗？⇒ ⇒ **能**（公开登记号，不是内部数据）⇒ ⇒
于是把这条**从「等工艺室」变成「已核 + 只剩签字」**。

**核法（三关）**：

| 关 | 手段 | 要网络？ | 能挡住什么 |
|---|---|---|---|
| ① **格式关** | CAS 末位是**校验位** ⇒ ⇒ 算术自证 | ❌ | 「编的号」（校验位不过）|
| ② **存在关** | `chemicals` 离线库能取到 MW | ❌ | 「指向不存在/未登记的号」|
| ③ **身份关** | PubChem **双向**查（名→CAS / CAS→名）| ✅ | 「指向**别的**真实物质」|

⚠️ ①②③ **都要过** —— ① 挡「编的」，② 挡「查不到的」，
③ 挡「查得到但不是本组分」（②挡不住这一类 ⇒ ⇒ ③ 必需）。

**查出 3 条错号**（bug-2197）：

| 组分 | 错号 | 错在哪 | 正号 | 依据 |
|---|---|---|---|---|
| `ISO_BUTANE` | `106-98-3` | **校验位不过**（真值算出来是 `…-9`）| `75-28-5` | PubChem · `chemicals` |
| `DIPROPYLENE_GLYCOL` | `25265-29-4` | **校验位不过**（真值 `…-6`）| `25265-71-8` | **CAS Common Chemistry（官方）** · OECD SIDS · NOAA CAMEO |
| `TRIPROPYLENE_GLYCOL` | `2463-75-4` | 校验位**过**，但**没有源**把它指向三丙二醇 | `24800-44-0` | OECD SIDS · NOAA CAMEO · Sigma-Aldrich |

⇒ ⇒ ⚠️ `ISO_BUTANE` 那条**不在**「待确认」的 10 条里 ⇒ ⇒ 是**全表体检**
顺手查出来的 ⇒ ⇒ ⇒ **「凭记忆填 CAS」这件事本身就不成立**。

⚠️ **后果要分清**（本条原文说得太笼统）：
- **校验位不过 / 库里查不到**的错号 ⇒ ⇒ `mw_by_cas` 取不到 MW
  ⇒ ⇒ **组成被静默作废**（`composition_json = None`）⇒ ⇒ 那些流**闪蒸算不了**
  ⇒ ⇒ ⇒ **安全的失败**（功能损失，不是错结果）
- **真号指向别的物质**（校验位过 · 库里查得到）⇒ ⇒ ⇒ **才会**算出错的组成
  ⇒ ⇒ ⇒ 这才是真正危险的类 ⇒ ⇒ ⇒ 所以 ③ 身份关不可省

**留下的自动化**（默认车道跑 · 零外网）：
- `tests/services/test_component_cas.py` —— 95 条断言（42 × ② 关 + 11 条分子量钉死）
  ⇒ ⇒ **变异自证**：把 3 个错号塞回去 ⇒ ⇒ **8 条红**
- `pcs-backend/scripts/verify_component_cas.py` —— 联网那一半（PubChem 双向）
  ⇒ ⇒ ⚠️ **CAS Common Chemistry 现要 API key（401）** ⇒ ⇒ 别把 401 当「查不到」
  ⇒ ⇒ ⚠️ **三丙二醇 PubChem 没有独立记录** ⇒ ⇒ 用 OECD SIDS / CAMEO 交叉确认

**剩下**：**工艺室签字**（对这 10 条**已核过**的号）⇒ ⇒ 记确认人 + 日期
⇒ ⇒ 签字后本条即可关闭。

---

### 2026-11-24 · 待裁项**逐条裁决**落盘（8 条）

> 触发：P10-C · T1 收批后 ⇒ ⇒ 用户要求「待裁定的逐一让我裁定」
> ⇒ ⇒ ⇒ 8 条**逐条**裁完 ⇒ ⇒ ⇒ 此处落盘 ⇒ ⇒ ⇒ **免得又攒成「待裁」**。

### 1 · TODO-202「测试报告页」⇒ ⇒ **不建页**（归并现有页）

⇒ ⇒ ⇒ 前端**没有**「测试报告」页 ⇒ ⇒ ⇒ 报表执行结果在现有「报表执行」页能看
⇒ ⇒ ⇒ **不建** ⇒ ⇒ ⇒ 关闭 TODO-202 ⇒ ⇒ ⇒ **TODO-153 改判「不适用」**
（`TEST_VIEWER` 这个第 7 个角色**也不引入** ⇒ ⇒ ⇒ 权限矩阵不动）。

### 2 · TODO-197b「拒绝 / 打回」动作 ⇒ ⇒ 四问全定

| 问 | 裁决 | 落点 |
|---|---|---|
| ① 状态模型 | ✅ **退回 DRAFT + 「被退回」标记**（**不新增 `REJECTED` 态**）⇒ ⇒ 9 态机**一个字不改** | 加 `rejected_at` / `rejected_by` / `reject_reason` 三字段 |
| ② 谁可见 | ✅ **沿用现状口径**（`visible_clause`）：创建人 ✓ · SYSTEM_ADMIN ✓ · 其余 ✘ | 可见性规则**不改** ⇒ ⇒ 队列口径与可见性口径继续**分离** |
| ③ 能不能再编辑 | ✅ **能**（创建人改完再交审）⇒ ⇒ 「退回」的语义就是「回去改」| DRAFT 本就可编辑 ⇒ ⇒ 无需新动作 |
| ④ 要不要通知创建人 | ✅ **要**（复用现有 `notify` + 通知中心 + WebSocket）| 否则创建人只能靠刷列表才发现 ⇒ ⇒ 「拒绝」白做 |

### 3 · TODO-177 公司级模板 ⇒ ⇒ **执行时选项目**

⇒ ⇒ ⇒ 契约 `ReportExecuteRequest` **加 `project_id`**（**契约变化** ⇒ ⇒ 滚 OpenAPI + 同步前端类型）
⇒ ⇒ ⇒ 后端判「执行者对该项目有授权」⇒ ⇒ ⇒ 前端「执行报表」加「选项目」入口
⇒ ⇒ ⇒ ⚠️ **scope 顺序要倒过来**：`scope = row.project_id or body.project_id`（计划 b 条已记）

### 4 · TODO-195 SPEC §7.5 项目向导 ⇒ ⇒ **按 SPEC 全做**

⇒ ⇒ ⇒ ⚠️ **实测发现 TODO-195 的前提已过期**：PMS / BEDD **现在有真后端实体**
（P10-H · T2 修的）⇒ ⇒ ⇒ 两页是真页面 ⇒ ⇒ ⇒ 「后端没有实体 ⇒ 只能占位」**不再成立**
⇒ ⇒ ⇒ 裁定：**4 步全做**（模板选择 / 基本信息 / BEDD 录入 / 确认）+ BEDD 录入表单
（SchemaForm 驱动）+ 单位制切换 ⇒ ⇒ ⇒ ⚠️ 「模板选择」**没有模板实体** ⇒ ⇒ ⇒
要么新造「模板」概念、要么该步降级 ⇒ ⇒ ⇒ **开工前需再定这一处**。

### 5 · TODO-200「待签署数」指标 ⇒ ⇒ **不做**

⇒ ⇒ ⇒ 口径没人裁 ⇒ ⇒ ⇒ 造出来的数字没人信；且要喂它 ⇒ ⇒ 要么每 scrape 跑一次 count
⇒ ⇒ ⇒ 要么加后台定时任务；且它**不会出事**（队列积压会 · 待签堆积不一定会）
⇒ ⇒ ⇒ ⇒ ⇒ **关闭**（维持上批「从指标集里删掉」的状态）。

### 6 · TODO-201 告警出口 ⇒ ⇒ **维持现状（只落 Prometheus）**

⇒ ⇒ ⇒ 真运维环境还没到 ⇒ ⇒ ⇒ 收件人 / 凭据 / 通道都未定 ⇒ ⇒ ⇒ 现在接就是猜
⇒ ⇒ ⇒ ⇒ ⇒ **关闭**（告警仍在 Prometheus 的 `/alerts` 面板）。

### 7 · TODO-196 CAS 签字 ⇒ ⇒ **确认签字**

⇒ ⇒ ⇒ 10 条 DMC 组分的 CAS 号**逐条人工核对**完毕（CAS + 分子量旁证 + 公开源）
⇒ ⇒ ⇒ 签字表：`docs/adr/signatures/dmc-component-cas-signoff.md`
⇒ ⇒ ⇒ 确认人 **owner** · 日期 **2026-11-24**
⇒ ⇒ ⇒ ⚠️ **签署性质**：**项目负责人代签** ⇒ ⇒ ⇒ 不是工艺室独立签字文件
⇒ ⇒ ⇒ ⇒ ⇒ 若工艺室要求独立签署 ⇒ ⇒ ⇒ 表内已留**追加签署栏**
⇒ ⇒ ⇒ ⇒ ⇒ 确认的是**编号本身** ⇒ ⇒ ⇒ **不是**对「配方与工况正确」的确认。

---


### 附 · TODO-195「向导全做」开工前**还差一处**（模板选择的数据源）

⇒ ⇒ ⇒ 人裁 2026-11-24：**按 SPEC 全做**（4 步：模板选择 / 基本信息 / BEDD 录入 / 确认）
⇒ ⇒ ⇒ ⚠️ 但 SPEC 里的**「模板选择」这一步没有数据源** ⇒ ⇒ ⇒
仓里**没有「项目模板」实体** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 这一步要么：
① **新造「模板」概念**（`project_templates` 表在不在？待核）⇒ ⇒ ⇒ 那是新功能
② **该步降级**（去掉模板选择 ⇒ ⇒ 3 步）⇒ ⇒ ⇒ ⇒ ⇒ 与 SPEC 的**冻结条款**冲突
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要改 SPEC** ⇒ ⇒ ⇒ 登记 §12.4 修订行
③ **用「最近用过的项目」冒充模板**（复用现有项目数据当模板）⇒ ⇒ ⇒ 语义最勉强

⇒ ⇒ ⇒ ⚠️ **开工前必须先定这一处**（否则 §7.5 的实现会在第一步卡住）。

---


---

### TODO-242: `STREAM_TEMPLATE_VERSION_MISMATCH` **一个错误码两个域** 🟡

**证据**（2026-12-06 · 批 B 实测）：

- 批 B 起，`STREAM_TEMPLATE_VERSION_MISMATCH` 在**代码里**只被 Excel 物流导入模板用
  （`app/services/import_service.py` · `app/api/v1/imports.py` · 落库列 `sim_imports.template_version`）；
- 但 **spec 的 P8 报表模板域**（spec P8:713/731）**已把同一个码预留**给报表模板；
- ⇒ ⇒ ⇒ 将来 P8 落地时 ⇒ ⇒ ⇒ **一个码挂在两个不相关的域上**
  ⇒ ⇒ ⇒ 客户端按 `code` 分支处理时**无法区分**是导入模板不兼容还是报表模板不兼容；
- ⚠️ spec 里那个预留**还带着 `ui_behavior`** ⇒ ⇒ ⇒ 前端按 `ui_behavior` 渲染也会撞车。

**建议**：裁决 —— ① 拆成两个码（`SIM_TEMPLATE_VERSION_MISMATCH` /
`REPORT_TEMPLATE_VERSION_MISMATCH`）⇒ ⇒ ⇒ **推荐**（错误码是**领域专属**的）；
或 ② 保留一个码但**按领域分 `ui_behavior`**。裁决后同步 spec P8 的预留条目。

## TODO-139: 物流来源 vs 计算来源是不是**同一个概念** ⚪

**现状**（2026-11-10 · P9B-4 体验批 T0-D 的合成 root 带出的设计问题）：
- `streams.source`（4 值：`MANUAL` / `SIM_IMPORT` / `EXCEL` / `LAB`）——
  「这条物流**怎么进系统**的」；
- `data_lineage.source`（写入方实际写 `CALC` 等）—— 「这条记录**怎么算出来**的」；
- 两者在血缘图的「来源」列里**并存**（合成 root 的 `source` 取前者，血缘行取后者）
  ⇒ 用户看到同一列有两种词 ⇒ 困惑。

**问题**：这两个是不是同一个概念？
- **是** ⇒ 应该统一词表；
- **不是** ⇒ 应该在 UI 上明确区分。

**本批的处置**：⚪ **不裁决**（更大的设计问题）⇒ 本批的做法（前端「来源」列**只显示
计算来源** + root 行把物流来源放 **tooltip** + **SPEC §7.7.2 注明两套词表**）
在**两种情况下都成立** ⇒ 不受本裁决影响；若将来决定统一 ⇒ 前端改一行（去掉 tooltip），
**不是架构级改动**。

**触发条件**：用户反馈「来源列显示混乱」⇒ 重新评估。

⇒ 归属：独立设计债（不进 P9B-4）。

### TODO-241: Excel 导入模板的**列名 spec 自相矛盾** 🟡

**证据**（2026-12-06 · 批 B 实测 · 逐行量过，不是推测）：

- `spec/PCS-SPEC-P3-SIM SIM 模块 输入.md` **§2.2**（line 117）写
  `Temp (°C)` / `Component Name`；
- 同一份 spec 的 **附录 A**（line 659）写 `Temperature (°C)` / `Component Name`；
- `Component Name (alias ok)` 在**两份里都没有** ⇒ ⇒ ⇒ 而它是
  `generate_excel_template()` 实际发出去的表头 ⇒ ⇒ ⇒ **模板三个名字里有两个不在 spec 里**；
- parser（`app/services/excel_parser.py`）实现的是 **§2.2** 口径
  ⇒ ⇒ ⇒ 与 §2.2 一致、与附录 A 不一致 ⇒ ⇒ ⇒ **今天下发的那份模板导不进去**。

**后果**：批 B 已用**别名表**让三种写法都能导 ⇒ ⇒ ⇒ 运行时不再炸；
但 **spec 仍自相矛盾** ⇒ ⇒ ⇒ 下一个人照附录 A 改 parser ⇒ 又炸。

**建议**：修订 spec —— ① §2.2 与附录 A **二选一**（建议以 §2.2 为准 · 与 parser 一致）；
② 附录 A 补 `Component Name (alias ok)` 的说明或**删掉**它；
③ 修订后同步 `docs/PCS-UI-SPEC.md` 的修订记录。

## TODO-231: `next_value` 对**不存在**的行加锁 ⇒ 撞唯一约束 ⇒ 500 🟡

**证据**（2026-12-06 · TODO-119 收口时实测）：

- `app/services/numbering_service.py::next_value` ⇒ 先
  `SELECT ... FOR UPDATE` 那个 `(project_id, template_id, scope_key)` 行
  ⇒ ⇒ ⇒ **行不存在 ⇒ 锁不到任何东西**（`FOR UPDATE` 锁的是**已存在的行**）；
- ⇒ ⇒ ⇒ `row is None` ⇒ `add()` + `flush()` ⇒ ⇒ ⇒ **两个并发首调**
  ⇒ ⇒ ⇒ ⇒ **都**走到 `add()` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `uq_doc_no_sequences_proj_template_scope`
  撞唯一约束 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `IntegrityError`；
- ⚠️ **`IntegrityError` 没有被捕获** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 冒到 API 层 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **500**。

⇒ ⇒ ⇒ 而 `numbering_service.py` **import 了** `IntegrityError`
⇒ ⇒ ⇒ ⇒ 但**只**用于 `get_or_create_change_notice_template`（模板那侧）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **序列这条路径没兜**。

**建议**：① 捕获 `IntegrityError` ⇒ 回滚该 savepoint ⇒ 重读那行 ⇒ 重试
（`get_or_create_change_notice_template` 已有类似形状 ⇒ 可照抄）
⇒ ⇒ ⇒ ② 或改用 `INSERT ... ON CONFLICT DO UPDATE RETURNING`
⇒ ⇒ ⇒ ③ 配 **PG 车道**并发用例（两个连接 · 同一 scope 的首调）。

## TODO-232: `_locked_select` 假定记录型表是**单列**主键 🟢

**证据**（2026-12-06 · TODO-119 收口时实测）：

- `app/api/v1/records_actions.py::_locked_select` ⇒
  `pk = model.__mapper__.primary_key[0]` ⇒ ⇒ ⇒ **只取第 0 列**；
- ⇒ ⇒ ⇒ 复合主键的表 ⇒ ⇒ ⇒ `pk == record_id`（**UUID** vs **元组**）⇒ ⇒ ⇒
  **静默锁不到行**（`FOR UPDATE` 变成全表锁）或直接类型错。

⚠️ **2026-12-11 复核 —— 派生代码已搬家**（**任务本身不变**）：
- `pk = model.__mapper__.primary_key[0]` 现在在
  **`app/db/locking.py::build_record_for_update_stmt`**（`:84` · 那一行在 `:107`）——
  那是**共用核心**（TODO-119 收的 `apply_row_lock` 那次）；
- `app/api/v1/records_actions.py::_locked_select`（`:143`）**已不再自己派生** ⇒ ⇒ ⇒
  只是**委托**给共用核心。
⇒ ⇒ ⇒ **本条要盯的那一行改了位置**（不是「已修」）⇒ ⇒ ⇒
要加断言就加在 `app/db/locking.py` 那个共用函数上 ⇒ ⇒ ⇒ 一处收口 ⇒ ⇒ ⇒ 两处调用点都受益。

⚠️ **当前潜伏非现行**：已核 `RECORD_TYPE_REGISTRY` 的 **22 个**模型
**全部**是单列主键 ⇒ ⇒ ⇒ 所以今天是**潜伏**的。

**建议**：① 加一条断言「注册表里每个模型 `len(primary_key) == 1`」
⇒ ⇒ ⇒ ② 将来引入复合主键的记录型表时**这条断言会红** ⇒ ⇒ ⇒
③ 或改成用 `inspect(model).identity` 从 `record_id` 反推全部 PK 列。

## TODO-279: `GET /report-builder/executions/{task_id}` 漏传 `actor_roles` ⇒ 管理员可能被 404 🟡

**现状**（2026-12-11 · **批 S2m** · T1 修审计工具盲区时**逐条核对**发现）：
`app/api/v1/report_builder.py:493` 调 `DefinitionService(db).get(def_id=…, user_id=…)`
⇒ ⇒ ⇒ **漏传 `actor_roles`** ⇒ ⇒ ⇒ 而 `DefinitionService.get` 的可见性判定是
`visible_clause(user_id, actor_roles)`（`definition_service.py:399`）
⇒ ⇒ ⇒ `actor_roles=None` ⇒ ⇒ ⇒ **`SYSTEM_ADMIN` 的全局 bypass 在这一侧不生效**
⇒ ⇒ ⇒ 管理员轮询执行进度 ⇒ ⇒ ⇒ **404 `REPORT_DEFINITION_NOT_FOUND`**。

⚠️ **这不是越权**（反而更严）⇒ ⇒ ⇒ 是**口径不一致**：同一个 admin
⇒ ⇒ ⇒ `POST /report-builder/definitions/{def_id}/publish` **能**做
⇒ ⇒ ⇒ `GET /report-builder/definitions/{def_id}` **也能**做（该端点传了 `actor_roles`）
⇒ ⇒ ⇒ 只有**这个轮询端点**拿不到 ⇒ ⇒ ⇒ 「能 publish 却 GET 不到」的同款形状。

⚠️ **全文件只有这一处漏传**：其余 **12** 个调用点都传了 `actor_roles=list(actor.roles)`
⇒ ⇒ ⇒ 修法**一行**（补 `actor_roles=list(actor.roles)`）
⇒ ⇒ ⇒ 但**须先写测试**（断言「admin 轮询 ⇒ 200」现在**红**）。

⚠️ **为什么本批没顺手修**：批 S2m 的 T1 明确只修**审计工具的两处盲区**
⇒ ⇒ ⇒ 端点**行为**变更不在本批范围（且它会改生产代码 ⇒ 要过「契约 / 前端」核对）
⇒ ⇒ ⇒ 本批**只登记**。

**归属**：独立小批（端点行为修正 + 1 条测试）；或并进下一次 `report-builder` 改动。

## TODO-281: `equip_list` 的 `F=Frozen` 文案与枚举 `F=Future` 不符 ⇒ 且**那句在死模型里** 🟡

**证据**（2026-12-11 · 批 T1 审计实测 · 逐字对照）：

| 位置 | 内容 |
|---|---|
| `pcs-backend/app/schemas/equip_list.py:78-79` | `EquipListListFilter.equipment_status` 的 `description` = 「按设备状态过滤（**N=New/E=Existing/D=Deleted/M=Modified/F=Frozen**）」 |
| `pcs-backend/app/models/enums.py:300` | `EquipmentStatus` 的 docstring = 「**F = Future** 预留（规划中的未来设备位号）」 |
| `pcs-backend/app/models/enums.py:313` | `F = "F"`（枚举**值**只有字母 `F` ⇒ 两种语义**共用同一个码值**）|
| `pcs-backend/app/api/v1/equip_list.py:167` | **活端点** `GET /api/v1/equipment-list` 的 `equipment_status` 是**手写** `Query(None, max_length=2)` ⇒ ⇒ ⇒ **没有 description** |

⇒ ⇒ ⇒ ⚠️ **比原判更糟一层**：`EquipListListFilter`（`equip_list.py:68`）**全仓零引用**
（`app/` **0** · `tests/` **0** · `docs/openapi.json` **0 命中** · 同文件其余 6 个 schema 各有 2~6 处引用）
⇒ ⇒ ⇒ 而**活端点把同样那 7 个查询参数手写了一遍**（`equip_list.py:163-169`）
⇒ ⇒ ⇒ ⇒ **同一组查询参数有两处真相**：一处是**死模型** · 一处是**手写 Query 声明**
⇒ ⇒ ⇒ ⇒ ⇒ 「F=Frozen」这句错文案**根本不在契约里** ⇒ ⇒ ⇒ 它**误导不到前端**
⇒ ⇒ ⇒ ⇒ ⇒ 但它**误导得到下一个读这个文件的人**（与「零调用方 helper 可能是冻结的桩」同族）。

⇒ ⇒ ⇒ 且**码值 `F` 本身没错**（枚举值就是 `"F"`）⇒ ⇒ ⇒ 这是**纯文案错** ⇒ ⇒ ⇒ 零行为影响。

**待办**（三选一 ⇒ ⇒ ⇒ 但**都要先定「死模型留不留」**）：
① **删死模型**（`EquipListListFilter`）⇒ ⇒ ⇒ 活端点那 7 个手写参数就是唯一真相
⇒ ⇒ ⇒ **契约零变化**（它压根不在契约里）⇒ ⇒ ⇒ **不用滚 `openapi-baseline.json`**
⇒ ⇒ ⇒ ⚠️ 删前先 `grep` 全仓（含 `scripts/` 与 `docs/`）确认真的零引用；
② **让活端点改用它** ⇒ ⇒ ⇒ 契约**变**（参数描述会进 OpenAPI）⇒ ⇒ ⇒ 要滚基线 + 前端类型重生成
⇒ ⇒ ⇒ ⇒ **代价大** ⇒ ⇒ ⇒ **不划算**；
③ **只把文案改对**（`F=Frozen` ⇒ `F=Future`）⇒ ⇒ ⇒ 零契约变化
⇒ ⇒ ⇒ 但**死模型还在** ⇒ ⇒ ⇒ 只是把一个没人读的模型修对 ⇒ ⇒ ⇒ **治标**。

⇒ ⇒ ⇒ **建议 ①**（顺带治「两份真相」）· 若嫌 ① 动得多 ⇒ ⇒ ⇒ **至少 ③**（一行）。

⚠️ **别改枚举值**（那才是破坏性变更）· ⚠️ **别手改 `docs/openapi.json`**（导出产物会滞后 ⇒ 要 regen）。

**归属**：独立小批（一处删除 + 一处文案）。

## TODO-234: `app/db` 不在 `test_imports.py` 的 `LAYERS` 里 ⇒ 分层不受管 🟢

**证据**（2026-12-06 · TODO-119 收口时实测）：

- `tests/architecture/test_imports.py:19` ⇒ `LAYERS = ("api", "services", "models", "core")`
  ⇒ ⇒ ⇒ **`app/db` 不在受管层里**；
- ⇒ ⇒ ⇒ `app/db/*` 可以 import 任何东西 ⇒ ⇒ ⇒ ⇒ 包括 `core`（合法）
  **与 `api`/`services`（也合法，但不受管）**；
- ⚠️ 本批新增 `app/db/locking.py`（零 `app.*` import ⇒ 本身没问题）
  ⇒ ⇒ ⇒ 但**机制**上「`app/db` 是不受管区」这件事**一直存在**。

**建议**：把 `db` 加进 `LAYERS`（`db → core` 合法 · `core → db` 禁止）
⇒ ⇒ ⇒ ⇒ 需要先核 `app/db/session.py` 现有的 import 面（它已经 import `core`）
⇒ ⇒ ⇒ ⚠️ 别一次性加太多层 ⇒ ⇒ ⇒ ⇒ 先加 `db` 一层即可。

⚠️ **2026-12-12 复核 —— `db` 已进 `LAYERS`（批 A2 段二 · T6）**：
- `LAYERS = ("api", "services", "models", "db", "core")` ⇒ ⇒ ⇒ 新增
  `test_db_does_not_import_upper_layers`（`db` 只许依赖 `core`）⇒ ⇒ ⇒
  实测 `app/db` 4 个文件只 import `app.core` ⇒ ⇒ ⇒ 今天满足；
- ⚠️ **原建议里的「`core → db` 禁止」是错的** ⇒ ⇒ ⇒ `core/errors.py` 在
  **函数体内**懒导入 `app.db.session`（建会话以回滚 / 关闭）⇒ ⇒ ⇒
  **`core ↔ db` 是真双向依赖** ⇒ ⇒ ⇒ 禁掉它 = 要么改坏破循环手法、要么复制
  `PcsError` ⇒ ⇒ ⇒ 处置是**显式 allowlist**（`_ALLOWED_CORE_CROSS_LAYER`
  含 `db`）+ 写明原因（与既有的 `core → services` 同一口径）
  ⇒ ⇒ ⇒ 见 `docs/solutions/testing-issues/layer-guard-must-allowlist-real-cycles.md`；
- ⇒ ⇒ ⇒ **`schemas` / `workers` 仍不在 `LAYERS`**（本批只加 `db` 一层）
  ⇒ ⇒ ⇒ **本条保留**（🟢 → 🟡）。

## TODO-285: `CLAUDE.md` 的批末闸门**路径写错** ⇒ 照抄会「文件不存在」 🟢

**证据**（2026-12-12 · 批 A2 段一跑闸门时实测）：

`CLAUDE.md`（仓库级）「Per-Batch QA Gate」段写：

- `pcs-backend/scripts/check_sast.py`
- `pcs-backend/scripts/scan_image_vulns.py --image <tag>`

⚠️ **这两个文件在 `pcs-backend/scripts/` 下不存在** ⇒ 照抄会得到
`can't open file '…/pcs-backend/scripts/check_sast.py'` ⇒ ⇒ ⇒ **闸门看起来「跑了」**
（脚本没跑 ⇒ 什么都没查）⇒ ⇒ ⇒ **假绿**。

**实测的真实位置**（仓根 `scripts/`）：

| CLAUDE.md 写的 | 真实路径 |
|---|---|
| `pcs-backend/scripts/check_sast.py` | `scripts/check_sast.py`（仓根）|
| `pcs-backend/scripts/scan_image_vulns.py` | `scripts/scan_image_vulns.py`（仓根）|

⚠️ **其余闸门路径是对的**（`pcs-backend/scripts/check_openapi_payload_coverage.py` ·
`pcs-backend/scripts/check_alert_rules.sh` · `pcs-backend/scripts/pytest_pg.sh` · …）
⇒ ⇒ ⇒ **只有 SAST 与镜像漏洞扫描这两条错**。

**待办**：① 把 `CLAUDE.md` 那两行改成**仓根**路径；
② ⚠️ **同源问题**：`CLAUDE.md` 的闸门清单**不是从仓库里读出来的** ⇒ ⇒ ⇒ 手抄就会漂
⇒ ⇒ ⇒ ⇒ 建议**清单里的每条路径都由一条守卫核对存在性**（或至少在批末跑闸门时
**逐条 `test -f`**）⇒ ⇒ ⇒ ⇒ **本条只登记**（改 `CLAUDE.md` = 改用户级约定 ⇒ 需授权）。

**归属**：文档订正批（与 `TODO-282` / `TODO-283` 的**纯文档半边**同批最省事）。

## TODO-221: 生产镜像的**基础镜像没钉 digest** ⇒ ⇒ ⇒ 系统层 29 条 HIGH/CRITICAL（openssl 20）⇒ ⇒ ⇒ ✅ 已闭（2026-12-12 · 批 A6）

**来源**：2026-12-01 · P10-F · F4-T3（镜像扫描的**系统层**结果）

**现状**：`pcs-backend/Dockerfile` 的 `FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim`
⇒ ⇒ ⇒ **是 tag，不是 digest** ⇒ ⇒ ⇒ ⇒ 同一份 Dockerfile 今天构建与明天构建
⇒ ⇒ ⇒ ⇒ **拿到的可能不是同一个基础镜像** ⇒ ⇒ ⇒ ⇒ 而基础镜像里装着
**Debian 的系统包**（实测 **105** 个）。

⚠️ **实测（2026-12-01 · `scripts/scan_image_vulns.py` · OSV）**：

| 层 | CRITICAL | HIGH | MODERATE | LOW |
|---|---|---|---|---|
| 应用层（PyPI · 61 个包） | 14 | 52 | 46 | 0 |
| **系统层（Debian 12 · 105 个包）** | **3** | **26** | 29 | 4 |

⇒ ⇒ ⇒ 系统层 HIGH/CRITICAL **29 条**，其中 **openssl 占 20 条**
⇒ ⇒ ⇒ ⇒ 根因 = 基础镜像的 Debian 包**没跟上安全更新**（tag 没钉 + 没定期重建）。

**为什么本批不直接修**：

1. 钉 digest ⇒ ⇒ ⇒ 需要**运维侧**决定钉哪个 digest（信任决策）⇒ ⇒ ⇒ **交人**。
2. 「定期重建基础镜像」⇒ ⇒ ⇒ 是**流程**（需要发布节奏）⇒ ⇒ ⇒ **交人**。
3. ⚠️ **更关键**：F4 的纪律是「产出**证据与清单**，不偷偷改部署拓扑」
   ⇒ ⇒ ⇒ ⇒ 改 `FROM` 行 ⇒ ⇒ ⇒ ⇒ 那是**改生产部署物**⇒ ⇒ ⇒ ⇒ 不在本批。

**处置结论（当前口径）**：系统层**报告但不下「= 0」的闸**（`scripts/scan_image_vulns.py`
只对**应用层**设闸）⇒ ⇒ ⇒ 理由写在该脚本的 docstring 里：Debian 的安全更新
由**重建镜像**吸收 ⇒ ⇒ ⇒ 把「系统层必须 0」写成闸 ⇒ ⇒ ⇒ ⇒ 会逼人做**假的承诺**。

**要做的**：

1. 钉 digest：`FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim@sha256:…`
   ⇒ ⇒ ⇒ 并把「更新基础镜像」写成一条**有节奏**的动作（跟 SPEC 的发布节奏对齐）。
2. 重建后跑 `python3 scripts/scan_image_vulns.py --image pcs-backend:local`
   ⇒ ⇒ ⇒ 系统层数字应显著下降 ⇒ ⇒ ⇒ 下降不了 ⇒ ⇒ ⇒ 说明基础镜像本身太旧 ⇒ ⇒ ⇒ 换别的。

⚠️ **订正（2026-12-11 · 批 A1 实测）—— 未钉的**不只** Dockerfile 一处**：
`docker-compose.yml:63` 的 `image: ghcr.io/astral-sh/uv:python3.12-bookworm-slim`
**同样是 tag**（compose 里那个**不 build**，直接拉）⇒ ⇒ ⇒ **两处都要钉** ⇒ ⇒ ⇒
只钉 Dockerfile ⇒ ⇒ ⇒ compose 仍拉浮动 tag ⇒ ⇒ ⇒ 缝还在。
⚠️ 仓内**没有第一方 digest 先例**（唯一一处 digest 钉法在 `vendor/` 下）⇒ ⇒ ⇒
钉的时候**没有可抄的范式** ⇒ ⇒ ⇒ 这是本条**难**的一部分。

**归属**：**交人**（信任决策 + 发布节奏）· 下一次镜像重建时一并做

### ✅ 2026-12-12 · 批 A6 · 处置（根因已消除 · 残余量另立 `TODO-287`）

1. **钉 digest** —— `pcs-backend/Dockerfile` 与新增的 `pcs-backend/Dockerfile.worker` 都钉
   `sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58`
   （`ghcr.io/astral-sh/uv:python3.12-bookworm-slim`）⇒ ⇒ ⇒ compose 的 worker 改为**自建**
   ⇒ ⇒ ⇒ 原本 compose 里那处直接拉浮动 tag 的缝一并闭合。
2. ⚠️ **钉 digest 只是「冻结」旧的 Debian 包** ⇒ ⇒ ⇒ 必须**构建时装安全更新** ⇒ ⇒ ⇒
   新脚本 `pcs-backend/scripts/docker_apt_security_upgrade.sh`（**fail-closed**：apt 失败 ⇒ 构建失败）
   ⇒ ⇒ ⇒ 两个 Dockerfile 都调它。
3. ⚠️ **worker 此前没有自己的镜像**（compose 直接拉基础镜像）⇒ ⇒ ⇒ 它的系统层
   **对扫描闸门不可见**（闸门只扫 `pcs-backend:local`）⇒ ⇒ ⇒ 新增 `pcs-backend/Dockerfile.worker`
   ⇒ 派生 `pcs-backend:worker` ⇒ ⇒ ⇒ **两个镜像都在闸门视野内**。
4. **新守卫** `scripts/check_base_image_pin.py`（R1–R4）：每个 `pcs-backend/Dockerfile*` 的 `FROM`
   必须钉 digest · 全部钉**同一个** digest · compose 引用的基础镜像也钉同一个 ·
   **每个 Dockerfile 都得被 compose 用上**（防「有镜像没人构建」）⇒ ⇒ ⇒ 接入
   `scripts/check_docs_complete.sh` ⑨ ⇒ ⇒ ⇒ 用例 **19 条**（含 2 处变异自证）。
5. **镜像源可覆盖**（build-arg `DEBIAN_MIRROR` / `DEBIAN_SECURITY_MIRROR`）：本机直连
   `deb.debian.org` 的 `Packages`（8.8 MB）会 **connection reset**（约 11 分钟后）⇒ ⇒ ⇒
   国内镜像站（`mirrors.aliyun.com/debian` + `mirrors.aliyun.com/debian-security`）**秒级**完成
   ⇒ ⇒ ⇒ ⚠️ **security 仓路径与主仓不同**（别只改一个）。
6. **实测**：两个镜像的系统层 HIGH/CRITICAL **29 → 6**（openssl 3.0.18 → **3.0.22-1~deb12u2**）
   ⇒ ⇒ ⇒ 应用层 **0 条 HIGH/CRITICAL**（不变 · 仍设闸）。
7. **残余 6 条**（gzip / libgcrypt20 / libtasn1-6 / openssl ×3）的修复**只在 trixie 或不存在**
   ⇒ ⇒ ⇒ bookworm 内闭不了 ⇒ ⇒ ⇒ 另立 `TODO-287`（**交人**）。
8. **扫描脚本加 `--system-only`**：worker 镜像**不烤应用层**（依赖运行时 `uv run --frozen` 装）
   ⇒ ⇒ ⇒ 应用层清单为空是**事实**不是漏扫 ⇒ ⇒ ⇒ 该模式**只跳应用层**、**不把失败降级成通过**
   ⇒ ⇒ ⇒ 退出码仍由应用层闸门驱动 ⇒ ⇒ ⇒ 该模式下恒 0 ⇒ ⇒ ⇒ 只证明「扫过了」· **不**证明「干净」。

⚠️ **口径不变**：系统层**报告但不下「= 0」的闸**（`scripts/scan_image_vulns.py` 只对**应用层**设闸）
⇒ ⇒ ⇒ 理由：Debian 的安全更新由**重建镜像**吸收 ⇒ ⇒ ⇒ 写成「系统层必须 0」会逼人做**假的承诺**。

**归属**：✅ 已闭（2026-12-12 · 批 A6）· 残余量 + 「定期重建」节奏见 `TODO-287`

---

## TODO-105: `streams.source`（4 值 · 录入通道）与 `streams.source_type`（13 值 · 产出方式）长期是否合并 🟡

**现状**（2026-11-02 实测）：两列**语义正交** —— `source` = 这条物流**怎么进系统的**
（MANUAL / SIM_IMPORT / EXCEL / LAB），`source_type` = 这条物流的**数据怎么算出来的**
（3 个人工/导入 + 10 个 `*_CALCULATED` 设备计算出口流）。

⚠️ 两列有 **3 处取值重叠但拼写不同**（`SIM_IMPORT` 同名 / `MANUAL_ENTRY`↔`MANUAL` /
`LAB_REPORT`↔`LAB`）⇒ **同一概念两份定义 ⇒ 漂移的温床**
（bug-187~191 / bug-2040 同族）。

**本批做法**（防漂移，不是合并）：**两列在每个写入点成对赋值**
（`import_service` / `outlet_stream`），并有测试钉住配对关系。

**长期选项**：① 把 `source_type` 的 3 个人工值收窄进 `source`（破坏既有契约，不划算）；
② 在 ADR 层写明「两列正交」并永久保留。

**归属：** T2.5 落地后随 ADR 一并登记。

## TODO-106: Excel 导入行的 `source_type` 仍是 `SIM_IMPORT` ⇒ 是否扩该词表 🟡

**现状**（2026-11-02 实测）：`import_service._excel_preview_entry` 把 Excel 行的
`source_type` 也写成 `SIM_IMPORT` ⇒ 既有契约里**分不出** Excel 行与 PRO/II 行。

**本批做法**：新增的 `source` 列写 `EXCEL`（⇒ 两列取值**不同是有意的**）
⇒ 前端按 `source` 区分 ⇒ **既有 `source_type` 保持不动**
（改它要动既有枚举与契约 ⇒ 破坏性变更）。

**触发条件**：需要按 `source_type` 区分 Excel 与 PRO/II 时。

**归属：** 下一批或独立 ADR。

## TODO-107: 10 个 `*_CALCULATED` 设备计算出口流在 `source` 的 4 值里无对应 ⇒ 是否加第 5 值 `CALCULATED` 🟡

**现状**（2026-11-02 实测）：`pcs_test` 的 202 行物流里 101 行是
`PIPE_CALCULATED` / `PIPE_NET_CALCULATED`（设备计算出口流）⇒
`source` 的 4 值（MANUAL / SIM_IMPORT / EXCEL / LAB）里**没有**对应值。

**本批规则**：出口流**继承其上游物流的 `source`**（不造第 5 值、不撒谎）
⇒ 测试钉住。

**触发条件**：需要按「来源」区分「人工录入的物流」与「设备算出来的出口流」时。

**归属：** 下一批。

## TODO-046: 其它表的裸串词表尚未系统排查（🟡，2026-10-19）

**实测口径（2026-12-06 · 批 8 复核）**：`app/models/**` 的 `Column(...)` /
`mapped_column(...)` 里 **`default` / `server_default` 是裸字符串字面量**的共
**58 处 / 12 个模型文件 / 25 个不同字面量**（其中 **8 个**是版本号 / 数字 / 空串
之类**非词表**：`''` `'-'` `'0.1.0'` `'1'` `'2019'` `'8000'` `'false'` `'v1'`
⇒ ⇒ **真·词表字面量 ≈ 50 处**）。
⚠️ **没有审计脚本** —— 上面的数是**一次性 AST 探针**（`app/models` 里
`default=`/`server_default=` 的字符串常量）⇒ ⇒ **会随模型新增而漂**
⇒ ⇒ 要长期盯 ⇒ ⇒ 得写成**棘轮脚本**（本批**未做**，登记在此）。
⚠️ 本次测量**只覆盖 `default`/`server_default`** ⇒ **不含**
`String(...)` 内联、`Enum` 类型但**取值越界**、以及**取值域**（哪些值真出现过）。

### 已知的一处

`app/models/config_domain.py` 里有**两套状态词表并存**：

- `ConfigAsset.status` / `PipeClass.status` → `ConfigStatus`
  （5 态：DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE，DB 侧无 CHECK，
  契约侧已枚举化 —— bug-187/188 修的就是这个）
- **4 张子表**的 `status` → `default="ACTIVE"`：
  `formula_definitions`（`:140`）/ `coefficient_tables`（`:162`）/
  `template_files`（`:189`）/ `numbering_template`（`:377`）

`ACTIVE` **不属于 `ConfigStatus`**。也就是说同一个 `config_domain` 模块里，
父表走审批链、子表用一个审批链里根本没有的状态。

⚠️ **2026-12-11 复核 —— 原写「5 张子表」已过期**：`project_templates` **不在此列**了
⇒ ⇒ ⇒ 它已改用 `ProjectTemplateStatus.DRAFT.value`（`config_domain.py:236`）
⇒ ⇒ ⇒ 且带 **CHECK** `ck_project_templates_status`
（ORM `config_domain.py:267` · 迁移 `alembic/versions/p10_006_project_wizard_fields.py:113`）
⇒ ⇒ ⇒ 且 `p10_006` 已把历史值 `ACTIVE` **回填成 `DRAFT`**（同文件 `:110`）
⇒ ⇒ ⇒ ⇒ **剩 4 张**（不是 5 张）。

### 为什么现在不动

子表各自的业务语义没查清 —— 它们可能**确实**只需要「启用/停用」两态
（那 `ACTIVE` 是对的，与父表的 5 态无关），也可能跟错了一直没人发现。
**猜错方向会把一个能用的东西改坏**，而这类判断必须逐表读代码/问业务。

### 开工前要做的三件事

1. 逐个列出这 4 张表的 status **实际取值**（代码产地 + 真库 DISTINCT，
   两个库各查一次）；
2. 确认它们**是否真的经过审批链** —— 若没有，`ACTIVE` 可能是刻意简化，
   该加的是 CHECK + 契约枚举，而不是换成 `ConfigStatus`；
3. 与 `POST /config/assets/{id}/{submit,approve,publish,obsolete}` 的行为对照：
   这四个端点**改不到子表的 status**（它们操作的是 `config_assets` 行）。

⚠️ **教训（来自 bug-187）**：这类判断**必须靠证据，不能靠对称性直觉** ——
上轮我就是看到「前端 3 态 / 后端注释 5 态」的矛盾就选了看起来更完整的那个，
而真正该问的是「哪个状态机是活的」（哪些端点真的会产生它）。

## TODO-055: `RECORD_TYPE_REGISTRY` 的键风格不统一（P9A B4a 登记）

`app/services/calc_lineage.py:91` 的注册表键混用两种风格：
`PipingResult` / `PumpResult`（类名）与 `cv_result` / `flare_system_result`（蛇形）。

P9A B4a 的 `POST /records/{module}/{id}/...` **直接以该注册表的键作为 URL 段**
（唯一真值源，不另起映射表），所以这个不统一现在**暴露在 API 形状上**：
同一个概念在 URL 里可能写成 `/records/PipingResult/...` 也可能是
`/records/cv_result/...`。

**未改的理由**：改键名会让 `finalize_calc_record` 等既有调用方一起断，
而 P9A 的范围是「接线」不是「重构注册表」。

- **发现**：2026-10-20，P9A B4a
- **归属**：独立一轮（改注册表键 + 全部调用方 + 迁移注释同步）
- **严重度**：LOW（功能无缺陷 —— 两种写法都能解析；代价是 URL 形状不统一）
- **关联**：TODO-048（同一注册表的另一处语义问题）

**本批登记（2026-12-12 · 批 A2）**：**独立一轮** ⇒ ⇒ ⇒ 本批**不动**
⇒ ⇒ ⇒ ⇒ **前提（开那一轮前必须先知道的三件事）**：
① 改注册表键 ⇒ ⇒ ⇒ `finalize_calc_record` 的**全部调用方**都要改
⇒ ⇒ ⇒ ⇒ ⇒ （收口入口只有那一个 ⇒ ⇒ ⇒ 改键 = 改那条链上的每一处）；
② **URL 形状变** ⇒ ⇒ ⇒ `POST /records/{module}/{id}/...` 的 `{module}` 段取值变
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **契约变更** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 要滚 `openapi-baseline.json`
+ 前端 `api.d.ts` 重生成 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **前端按旧 URL 调的会 404**；
③ 旧键在 `record_type` 列里**已经存着**的历史数据怎么办
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **迁移批**一起处理（与 `TODO-283` ② / `TODO-284` 同族）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别在「改键」那一轮里顺手改注释**。

---

## TODO-062: `cia_engine.REGISTRY` 是 `record_type` 的**第 6 套词表**，且自相矛盾（🟡）

2026-10-20 实测（P9A-5 Task A 顺带发现，**未修**）：

```
app/services/cia_engine.py:46-52  REGISTRY = {"config_asset": ConfigAsset,
                                              "config_version": ConfigVersion,
                                              "equipment_list": EquipmentList}
app/services/cia_engine.py:160    data_lineage.record_type 写的是 cls.__name__（类名）
```

⇒ `REGISTRY` 的键是 snake 单数，而它**自己写进 DB 的值**是 PascalCase 类名
⇒ `cia_engine.py:447` 的 `_get_record(record_type)` 用 `REGISTRY.get(record_type)`
路由时，DB 里存的类名**永远匹配不上** ⇒ 注释自己承认的「未登记返回 None
（**静默跳过**）」。

- **为什么没在 P9A-5 Task A 里修**：改它要**重路由 CIA 扫描**（哪些配置资产被
  CIA 跟踪），属于 CIA 引擎的行为变更，不在「归一契约面词表」的范围内。
- **后果**：CIA 扫描对 `config_asset` / `config_version` / `equipment_list`
  这三类记录**静默跳过**（不报错、不告警）。
- **建议**：单独一笔。先用真库确认这三类记录在 `data_lineage` 里到底存的
  是什么值，再决定是改 `_get_record` 的路由还是改写入端 ⇒ **不要**两边一起改。
- **严重度**：MEDIUM（当前静默跳过，无数据损坏）
- **关联**：TODO-060（已闭环，本次把它收敛到 `RECORD_TYPE_REGISTRY` 的键）·
  ADR-0050 §未决 2

---

## TODO-110: `CreateStreamRequest.payload` 与 state-points body 是**裸 object** ⇒ 前端拿不到具名类型 🟡

**现状**（2026-11-03 实测）：契约里

- `POST /projects/{id}/streams` 的 body = `{payload: {…}}`，而 `payload` 是
  `additionalProperties: true` 的**裸 object**（**无结构**）⇒ 前端**没有**
  `StreamCreate` 的具名 schema 可引用；
- `POST /streams/{id}/state-points` 的 body 同样是裸 object。

⇒ 本批前端只能：① 从**响应** schema `StreamResponse` 取字段名（`StreamBase` 与
`StreamResponse` 同名同义）拼出载荷类型；② 状态点载荷**手写**一份
（`src/api/stream.ts::StatePointPayload`）。

⚠️ 这是**裸载荷闸门**（`check_openapi_payload_coverage.py`）里的已知缺口之一
⇒ 前端类型与后端字段名**没有编译期约束** ⇒ 后端改字段名时前端不会红。

**建议**：后端把 `StreamBase` / `StreamStatePointBase` 提成**具名 schema**
（`CreateStreamRequest.payload` → `$ref`）⇒ 前端直接
`components['schemas']['StreamBase']` ⇒ 同时把裸字段数降 2。

**归属**：下一批（契约面统一收口时一并做）。

## TODO-111: 物流详情三个端点的响应是**裸 dict / 裸 object 数组** ⇒ 前端手写本地类型 🟡

**现状**（2026-11-03 实测）：契约里

- `GET /streams/{id}/properties` ⇒ 裸 dict（`additionalProperties: true`）
- `GET /streams/{id}/state-points` ⇒ 裸 object 数组
- `GET /lineage/{record_type}/{record_id}/graph` ⇒ 裸 dict

⇒ 前端**没有**具名 schema 可引用 ⇒ 本地手写了三份类型
（`src/api/stream.ts::StreamProperties` / `StreamStatePoint` / `LineageGraph`）
⇒ **字段名没有编译期约束**（后端改字段名时前端不会红）。

⚠️ **2026-12-11 复核 —— 后端已全做完，前端只剩 1/3**：

- **后端 3/3 ✅** —— 现场从 `app.openapi()` 量：
  `GET /api/v1/streams/{stream_id}/properties` ⇒ `$ref StreamPropertiesResponse`；
  `GET /api/v1/streams/{stream_id}/state-points` ⇒ `array of StreamStatePointResponse`；
  `GET /api/v1/lineage/{record_type}/{record_id}/graph` ⇒ `$ref LineageGraphResponse`。
- **前端 1/3 ⚠️** —— `src/api/stream.ts:164`
  `export type LineageGraph = components['schemas']['LineageGraphResponse']` ✅ 已改；
  但 `StreamProperties`（`:125`）与 `StreamStatePoint`（`:134`）**仍是手写 `interface`**
  ⇒ ⇒ ⇒ **这两份仍无编译期约束**（后端改字段名时前端不会红）⇒ ⇒ ⇒ **本条仍未闭环**。

⇒ ⇒ ⇒ **剩下的动作只有前端那两条**：把 `StreamProperties` / `StreamStatePoint`
改成 `components['schemas'][...]` 的 re-export（字段若有出入要逐字段核对）。
⇒ ⇒ ⇒ 顺带把裸字段数降 2（后端那 3 条已不再裸）。

**归属**：下一批（契约面统一收口时一并做 · 与 TODO-110 同族）。

### TODO-274: `cv/calculate` 的 **`GAS` / `TWO_PHASE` 相态经 API 不可用**（契约缺 `Q_Nm3h` 等气体字段）🟡

**来源**：2026-12-09 · **批 S2f**（TODO-272 的同族普查）实测撞到。

**现状（实测）**：`CvCalculateRequest` 的字段里**只有** `Q_m3h`（液体实流量）
⇒ ⇒ ⇒ **没有** `Q_Nm3h`（标况流量）等气体字段，而 `extra='forbid'`
⇒ ⇒ ⇒ **传不进去** ⇒ ⇒ ⇒ 引擎看到的 `Q_Nm3h` **恒为 `0.0`**
⇒ ⇒ ⇒ `_compute_Cv_gas` 的「所有参数必须正数」校验**必然触发**
⇒ ⇒ ⇒ `GAS` 相态**恒 422**，**永远算不出结果**。

**附带**：那条文案把**正值也列进**「必须正数」清单
（`_compute_Cv_gas 所有参数必须正数：Q_Nm3h=0.0, P1_pa=100000.0, T1_k=300.0, …`）
⇒ ⇒ ⇒ 用户看不出**到底哪个**参数不合格 ⇒ ⇒ ⇒ **文案也要一起改**
（只列**不合格**的那些）。

⚠️ **为什么本批不动**：要修就得**改契约**（加 `Q_Nm3h` / `M` / `Z` / `gamma` / `xT` /
`dP_pa` 等气体字段 + 相态条件校验）⇒ ⇒ ⇒ **契约变更** ⇒ ⇒ ⇒ 滚 baseline +
前端 `api.d.ts` + 手册 + **SPEC 侧要不要支持气体相态**的**产品语义裁决**
⇒ ⇒ ⇒ **须先写计划 + 用户批准**。

**归属**：**待裁决**（本条**只登记**，不动手）

---

## TODO-064: 全仓 **57 个**手写类型与生成契约 schema 同名（🟡 长期债，已有棘轮守卫）

2026-10-20 实测（P9B-1 Task F0 顺带发现，**未修**）：

`src/types/*.ts` 里有 **57 个** `export interface` 的名字**出现在
`openapi.snapshot.json` 的 `components.schemas` 里** ⇒ 同一契约两份手抄。

- **多数有消费方**（如 `HeatResultResponse` 被 `src/api/heat.ts` +
  `src/mocks/heat.ts` import）⇒ 改它们要连带核对页面与 mocks ⇒ 不是删了就完。
- ⚠️ **`npm run api:audit-types` 抓不到**：它维护的是一份**手写清单**
  （**8 个**类型 · `scripts/audit-handwritten-types.mjs:91` 的 `AUDIT` 数组
  ⇒ 2026-12-11 复核），结果模块与这批**都不在清单里**
  ⇒ 「清单外的漂移」没有任何既有自动化会红。
- 已知的**实质漂移**（不是「可能」）：`CostEstUpdateRequest` 等 6 个
  `*UpdateRequest` **缺 `expected_hash`**（P9A-4 D2 之后后端必填）
  ⇒ 按手写类型发请求必然 409。
  ⚠️ **2026-12-11 复核 —— 这批已不成立**：那 18 个 `*UpdateRequest` /
  `*ResultResponse` / `*ListResponse` **已在同批被删**（见下「本批做了什么」①）
  ⇒ ⇒ ⇒ 「缺 `expected_hash` ⇒ 必然 409」**不再是活漂移**
  ⇒ ⇒ ⇒ 本段保留为**历史取证**（这类漂移会随「整模块换生成类型」一起消失）。

### 本批做了什么（不是全清）

1. **删掉 6 个可编辑结果模块的 18 个**（`*UpdateRequest` / `*ResultResponse` /
   `*ListResponse`）—— 全部**零消费方**且已漂移 ⇒ 直接判死，改用生成类型。
2. **加棘轮守卫** `pcs-frontend/tests/types/no_handwritten_result_types.test.ts`：
   - 定点：删掉的 18 个名字不许回来；
   - 棘轮：同名手写类型数量**只许减不许增**（基线 **57**）；
   - **零消费方 + 同名 ⇒ 直接判死**（除非登记例外）；
   - 例外表不许变成死水（例外必须仍然存在）。
   ⇒ 新写一个同名类型会红；修掉旧债会让计数下降。

### 建议

按模块逐个迁（一次一个模块：先 grep 消费方 → 改 import → 跑 vitest +
typecheck）。优先迁「零消费方」的（它们连棘轮都判死，会直接红），
其次是有 mocks 的（要同步 fixture 字段）。

- **严重度**：MEDIUM（当前无功能故障；有消费方的那些仍在工作，但少字段时会静默）
- **关联**：P9B-1 Task F0 · `scripts/audit-handwritten-types.mjs`（清单式审计的盲区）

## TODO-145: 遗留账号行上，登录路径与每请求路径的停用判定**相反** ✅

**现状**（2026-11-12 · P9B-4 评审 **#10** 逼出来的**诚实边界** · **已于
2026-12-13 · 批 2 对齐** ⇒ 见下方「✅ 已对齐」块）：

停用判定**两个入口**、**两个查表键**（**刻意的** —— 登录时只有用户名）：

| 入口 | 查表键 | 停用的遗留账号 |
|---|---|---|
| 登录（`token_issuer.issue_tokens`） | `users.username` | **查到** ⇒ **拒** ✅ |
| 每请求（`current_actor` / `current_user`） | `users.user_id` | **查不到** ⇒ **放行** ❌ |

⇒ 一个 `user_id` ≠ 派生值、且 `status = DISABLED` 的**遗留账号**：
**登录被拒，但手里已发出的 token 仍能访问** ⇒ 「停用即刻」在它身上**不成立**。

**证据**：`app/services/user_status_service.py` 的模块 docstring（「查表键不同是
刻意的」＋「两条路径在遗留行上会给出相反结论」）+ ADR-0046 §⑤ 同段
+ `tests/services/test_user_status_service.py::test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`
（**钉住现状**，不是认可它 ⇒ 将来谁改成按 username 查 ⇒ 该测试会红
⇒ 那时正好该把本条与 docstring 一起更新）。

⚠️ **暴露面很小**：遗留行的 `user_id` 对不上 ⇒ `ensure_user_row` 与项目授权行
都认不出他 ⇒ 物流面**处处 404**（TODO-137 的既有结论）⇒ 他能到达的只有
**不按项目**的端点（`/auth/me`、6 个 `/meta/*`）。

**建议改法**（**独立批** · 与 TODO-137 的迁移**同批做**最省事）：
- **首选**：TODO-137 的**一次性迁移**把遗留行转成派生 id ⇒ **该形状不再存在**
  ⇒ 本条随之消失（**不需要改代码**）；
- **次选**（若迁移推迟）：每请求路径**按 `username` 兜底查一次**
  （token 的 `sub` 就是用户名）⇒ 两条路径结论一致 ⇒ ⚠️ 代价 = **多一次查询**
  + 与「无行 ⇒ 放行」的 mock 边界要一起想清楚（mock 的 `sub` 是 mock 用户名
  ⇒ 查不到行 ⇒ 仍放行 ⇒ 边界不变）。

⚠️ **不要**把 actor 层的查表键**直接**改成 username ⇒ 那会让「按 `user_id`
授权」（`user_projects` 的 FK 是 `user_id`）与「按 username 判状态」**分叉**
⇒ 反而多一处口径。

⇒ 归属：独立技术债（**与 TODO-137 合并处理**最省事）。

---


### ✅ 2026-12-02 · **暴露面已消失**（本条**仍开着** · 但前提不再成立）

① **TODO-137 的迁移已关闭**（2026-11-24）⇒ ⇒ ⇒ 遗留账号行（`user_id` ≠ 派生值）
   的**一次性运维动作**已有归属；
② **2026-12-01 · F6 的部署前置清单在开发库 `pcs` 上真跑过** ⇒ ⇒ ⇒
   `migrate_legacy_user_ids.py --dry-run` ⇒ **「没有遗留账号」** ⇒ ⇒ ⇒ ⇒
   ⇒ **本条的前提（存在这样的遗留行）在开发库上已不成立**；
③ ⇒ ⇒ ⇒ 而暴露面本来也**很小**（遗留行 ⇒ 物流面处处 404 ⇒ 他只碰得到
   `/auth/me` 与 6 个 `/meta/*`）⇒ ⇒ ⇒ ⇒ 两条路径的判定**仍不一致**
   （登录按 username · 每请求按 user_id）⇒ ⇒ ⇒ ⇒ 那条钉住的测试
   （`test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`）
   ⇒ ⇒ ⇒ ⇒ **仍然有效**（它钉的是「机制」，不是「当前有没有这种行」）。

⇒ ⇒ ⇒ **本条现在的真实含义** = 「若将来又出现遗留行 ⇒ 停用判定会不一致」
⇒ ⇒ ⇒ ⇒ **触发条件**：迁移脚本在**别的库**上跑出遗留行 ⇒ ⇒ ⇒ ⇒ 那时再处置。

### ✅ 2026-12-13 · 批 2 · **已对齐**（本条**关闭**）

**落法**：**次选**（上面建议里的那条）⇒ 每请求路径**按 `username` 兜底查一次**
⇒ **不再依赖 TODO-137 的迁移**（迁移是运维动作 ⇒ 换库就可能又出现遗留行
⇒ ⇒ ⇒ 机制层对齐才是**真**的对齐）。

**改了什么**：
- `app/services/user_status_service.py::is_account_disabled` 新增 `username` 形参
  ⇒ **①** 按 `user_id` **查到行** ⇒ 那行**权威**（**不再**兜底）
  ⇒ **②** 查不到行 **且** 给了 `username` ⇒ **兜底按 `username` 查一次**
  ⇒ **③** 仍无行 ⇒ **放行**（mock 边界**不变**）
- 调用点补 `username`：`current_actor`（`sub`）· `current_user`（`payload["sub"]`）·
  WS 投递复检（`_authenticate` 现在返回 `(user_id, username)` ⇒ 一路传到
  `_account_disabled_now`）

**双向回归**（**登录路径**与**每请求路径**同时钉）：
- `tests/services/test_user_status_service.py`：遗留停用行**都拒** · 遗留启用行
  **都放行** · 无行仍放行（mock 边界）· 按 `user_id` 命中时**不兜底**
  · 调用点**必须**把用户名传下去
- `tests/api/v1/test_user_disabled_guard.py`：端点级**双向**（登录 401
  `USER_DISABLED` **且** 每请求 401 `USER_DISABLED` / 两者都放行）

⚠️ **旧的那条「钉住现状」的用例**（`test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`）
已**删除** ⇒ 它钉的是「**会相反**」⇒ ⇒ ⇒ 与本条对齐**互斥**。

**代价**：按 `user_id` 查不到行时**多一次查询**（mock 用户**每请求**一次）
⇒ ⇒ ⇒ 这是「停用即刻生效」的价格（模块 docstring 已记）。

## TODO-144: WS 握手拒绝的**原因**到不了客户端（accept 前 close ⇒ HTTP 403） ✅

**现状**（2026-11-12 · P9B-4 评审 **#24** 的**剩余一半** · 评审给的两个选项里
选了**最小方案**，传输层那一半未做）：

`app/api/v1/ws.py` 的握手失败路径调 `websocket.close(code=1008, reason=<code>)`
**且是在 `accept()` 之前** ⇒ 按 ASGI 规则，服务端会把它当成 **HTTP 403 握手拒绝**
⇒ close code（1008）与 reason（`USER_DISABLED` / `MISSING_TOKEN` /
`INVALID_TOKEN` / `HANDSHAKE_FAILED`）**到不了客户端**
⇒ **每一种拒绝在客户端看来完全一样**。

⚠️ **更隐蔽的一半**：Starlette 的 `TestClient` 会把 accept 前的 close **还原成**
`WebSocketDisconnect(1008)` ⇒ **测试观察到的是一个部署里并不存在的拒绝语义**
⇒ 「绿灯的测试，nobody 能观测的通道」。
⇒ 本批已做的（最小方案）：**原因写进日志**（`logger.warning`）
+ docstring **不再**承诺「客户端能区分拒绝原因」+ 契约测试旁加注。

**证据**：`app/api/v1/ws.py::notifications_ws` 的 docstring（§「拒绝原因只对日志可见」）
+ `tests/api/v1/test_ws_notifications.py::test_ws_requires_a_token`（断言 1008）。

**要真正做到「原因到达客户端」** ⇒ 必须 **先 `accept()` 再 `close(code, reason)`**
⇒ 客户端会看到「**连上了又断**」⇒ 与本模块 docstring 原来的论证
（「先 accept 再关会让前端把它记成『连上了但没消息』」）**直接冲突**
⇒ **这是传输层的设计裁决**，不是 bug 修复 ⇒ 需要**产品/架构裁决**：
- **选项 A**（本批现状）：拒绝原因**只对日志可见** ⇒ 客户端只能看到
  「连不上」，**不能**区分「被停用」与「token 坏了」；
- **选项 B**：先 accept 再 close ⇒ 原因到达客户端 ⇒ 客户端要能处理
  「刚连上就断」这一状态（前端目前**没有** WS 消费者）。

⚠️ **暴露面**：本仓**没有** `/api/v1/ws/notifications` 的前端调用方
⇒ 选项 B 的前端配套成本目前是 **0** ⇒ 若将来接上前端，**趁那时**一起做。

**触发条件**：前端开始消费通知 WebSocket，且需要区分拒绝原因
⇒ 那时做选项 B（**含**前端「连上即断」的处理）。

⇒ 归属：独立设计债（不进 P9B-4 评审修复批）。

**本批登记（2026-12-12 · 批 A2）**：**需产品 / 协议裁决** ⇒ ⇒ ⇒ 本批**不夹带**
⇒ ⇒ ⇒ ⇒ ⚠️ 选项 B 会改**握手协议**（先 accept 再 close）⇒ ⇒ ⇒ ⇒ ⇒ 客户端要能处理
「刚连上就断」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **前端 WS 客户端要联动**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不是纯后端一行**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **触发条件仍未变**（前端**没有** WS 通知消费者
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 选项 B 的配套成本仍是 **0**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **趁那时一起做**（前端一接就立刻做）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不做**「只改后端」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原因到不了客户端 = 没改**。


### ✅ 2026-12-13 · 批 2 · **原因已可达**（本条**关闭**）

**落法**：**选项 B**（先 `accept()` 再 `close(1008, reason=<错误码>)`）
⇒ ⇒ ⇒ 握手**真的完成**（HTTP 101）⇒ ⇒ ⇒ 随后立刻带 reason 关连接
⇒ ⇒ ⇒ **客户端能区分**「被停用」/「token 坏了」/「缺 token」/「服务端故障」。

⚠️ **判据不是「能读到 reason」** —— `Starlette` 的 `TestClient` 会把
**accept 前**的 close **还原成** `WebSocketDisconnect(1008, reason=…)`
⇒ ⇒ ⇒ 旧实现**也**能读到 reason ⇒ ⇒ ⇒ 那是**假绿**
⇒ ⇒ ⇒ 唯一能区分的判据是「**握手完成过**」（`websocket_connect` 的
`__enter__` **不抛**）⇒ ⇒ ⇒ `tests/api/v1/test_ws_notifications.py` 3 条新用例。

⚠️ **客户端契约**（前端接上时**照着写**）：
① 握手**成功** ⇒ 客户端**必须**处理「**刚连上就断**」（`onopen` 紧跟 `onclose`）；
② `onclose.code = 1008`（policy violation）⇒ 不是正常关闭；
③ `onclose.reason` = 错误码（`MISSING_TOKEN` / `INVALID_TOKEN` /
`USER_DISABLED` / `HANDSHAKE_FAILED`）⇒ 按它分流。

⚠️ **本仓没有前端 WS 消费者** ⇒ ⇒ ⇒ 配套成本仍为 **0**
⇒ ⇒ ⇒ 契约写在 `app/api/v1/ws.py::notifications_ws` 的 docstring 里。

**证据**：`app/api/v1/ws.py::_reject_handshake` + `notifications_ws` docstring
+ `tests/api/v1/test_ws_notifications.py`（3 条）⇒ **RED 3 failed → GREEN 28 passed**。

## TODO-237: 车道锁的「残留进程占锁」只做了**人工规避** ⇒ ⇒ ⇒ 没有自动仲裁 🟡

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- `bash scripts/pytest_pcs_test.sh` **首跑失败** ⇒ ⇒ ⇒ 报
  「另一条车道（PG 车道 / E2E 车道）正在跑 ⇒ 同一个库不能并发建 schema」
  ⇒ ⇒ ⇒ 而**当时并没有任何车道在跑** ⇒ ⇒ ⇒ 真凶是**残留**的
  `scripts/serve_e2e_backend.sh`（它 `exec 9>"$LOCK_FILE"` + `flock -n 9`
  ⇒ ⇒ ⇒ **整个生命周期占着锁**）；
- ⇒ ⇒ ⇒ 手工 `TaskStop` 掉那个进程 ⇒ ⇒ ⇒ 复跑 ⇒ ⇒ ⇒ **立刻绿**
  ⇒ ⇒ ⇒ ⇒ ⇒ 说明**机制本身是对的**（锁真的在拦并发）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 但**诊断成本高**：报错文案只说「另一条车道在跑」
  ⇒ ⇒ ⇒ ⇒ **不告诉你是谁**（⇒ ⇒ ⇒ ⇒ 第一反应是「怎么又锁住了？」
  ⇒ ⇒ ⇒ ⇒ `.wolf/cerebrum.md` 里那条「**残留进程会占住车道锁 ⇒ 几天都起不来**」
  就是这么攒出来的）；
- ⚠️ `flock <file> <cmd>` 的语义：**子进程继承锁 fd** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 杀掉 `flock` **不释放**锁 ⇒ ⇒ ⇒ ⇒ 必须杀**整个进程组**
  ⇒ ⇒ ⇒ ⇒ 本批就是被这个绊了一次。

**建议**：① 锁被占时**打印持锁者**（`fuser -v "$LOCK_FILE"` 或
`lsof "$LOCK_FILE"` ⇒ ⇒ ⇒ 至少把 PID 打出来）⇒ ⇒ ⇒ ⇒ 成本极低
⇒ ⇒ ⇒ ⇒ 收益 = 省掉「猜谁占着」的时间；② 更彻底：锁文件里写
**持锁者的 PID + 命令行**（`flock` 拿不到 ⇒ ⇒ ⇒ ⇒ 得自己写锁协议
⇒ ⇒ ⇒ ⇒ ⚠️ 那就**不再用 `flock`** ⇒ ⇒ ⇒ ⇒ 属**机制变更**
⇒ ⇒ ⇒ ⇒ ⇒ 建议**另立**批，勿夹带）；③ 至少把「占锁者是谁」
写进 `serve_e2e_backend.sh` 的报错文案。

⚠️ 本条**不要**顺手改成「自动杀掉占锁进程」⇒ ⇒ ⇒ ⇒ 那是**危险动作**
⇒ ⇒ ⇒ ⇒ 可能是**别人正在跑的**车道 ⇒ ⇒ ⇒ ⇒ 必须**报错让人判**。

## TODO-092: ADMIN「角色分配」没有后端端点 🟡

**What:** `GET /admin/users` / `PUT /admin/users/{id}/disable` /
`POST /admin/users/sync` **三个端点里没有「改角色」** ⇒ 用户的全局角色
（`users.roles`）**只能靠 AD 同步的组映射**改 ⇒ 想手工给某人加/减一个角色，
**没有路**。

**Why:** AD 同步是「目录说了算」；本地手工调整（临时授权、纠错）没有出口 ⇒
管理员只能去改 AD ⇒ 生效还取决于下次同步。

**Pros:** 补一个 `PUT /admin/users/{id}/roles` ⇒ 管理员能手工纠错；
与「停用」并排 ⇒ 同一套审计（`token_version` 也要跟着涨，否则旧 token 仍有效）。

**Cons:** 新端点 + 契约 + 测试；**角色来源的权威性**要想清楚（AD 同步会不会把
手工改的角色冲掉 ⇒ 需要「手工优先」或「标记来源」）。

**Context:** 2026-10-27 `/plan-eng-review` 复审 P9B-2 时确认（`app/api/v1/admin_users.py`
只有 list / disable / sync 三个端点）⇒ P9B-2 的 ADMIN 前端**不含**角色分配
（计划的「NOT in scope」已登记）。

**Depends on / blocked by:** 无（独立）。**归属：** P9B-3 或更后的 ADMIN 批次；
**触发条件：** ADMIN 前端要能改角色时。

⚠️ **2026-11-02 委员会裁决 3（已登记，本批不做）**：
① **「AD 同步覆盖 `users.roles`」是**当前行为**（不是缺陷，是现状）
—— 记在此处是为了**留档**，不是待修；
② 「角色来源的权威性」（AD 同步会不会冲掉手工改的角色）**升格为独立 ADR**
—— **不是**计划里能拍的事 ⇒ 本批**不做**角色分配页，
SPEC §7.20 的「角色分配」标 ⏳；
③ 独立 ADR 的**编号与立项时机**待定（下一批开工前立）。

✅ **2026-12-11 · 批 A1 裁决落地（用户裁决：「补端点 + 改 refresh 查库取角色」）**：

① **原处方有个致命前提错了** —— 原文以为「补端点写 `users.roles` 就能改权限」
⇒ ⇒ ⇒ 实测 **`users.roles` 根本不参与请求期鉴权**：`current_actor`
（`app/api/v1/config.py:552,591`）读的是 **JWT 的 `role` claim** ⇒ ⇒ ⇒
`users.roles` 全仓**只有** `notification_recipients.py:88-93` 在读
⇒ ⇒ ⇒ ⇒ **只补端点 = 写了一个没人看的列** ⇒ ⇒ ⇒ 端点「200 了但权限没变」
⇒ ⇒ ⇒ ⇒ 用户会以为成功 ⇒ ⇒ ⇒ ⇒ **比不做更坏**。
⇒ ⇒ ⇒ ⇒ 所以本批**同时**改了 token 签发路径。

② **端点**（新增）：`PUT /api/v1/admin/users/{user_id}/roles`
⇒ ⇒ ⇒ 请求体 `{ "role": "..." }`（**单值** · 不是 `roles` 列表 ——
JWT 的 claim 是单值 ⇒ 收 list 会造出第二个真相源）
⇒ ⇒ ⇒ `require_roles(actor, "SYSTEM_ADMIN")` · **禁改自己**（409）
⇒ ⇒ ⇒ 非法角色 422（词表 = **`ALLOWED_ROLES`** ⇒ ⚠️ `DATA_ADMIN` **不在其中**
⇒ ⇒ ⇒ 它在 `ApprovalRole` 里 ⇒ 收下它会让该用户下次 refresh 拿 403 `INVALID_ROLE`）
⇒ ⇒ ⇒ 写入下沉 `admin_user_service.set_user_roles`（ADR-0047 §①）
⇒ ⇒ ⇒ 同事务：`roles=[role]` → `token_version += 1` → 审计 `USER_ROLE_UPDATED`
⇒ ⇒ ⇒ （`detail` 带 `old_role` / `new_role` / `actor_username`）→ `db.commit()`。

③ **refresh 查库取角色**（`app/api/v1/auth.py`）：`POST /auth/refresh` 现在
从 `effective_auth_state`（**一次查询取 tv + roles` · `token_issuer.py`）
拿角色 ⇒ ⇒ ⇒ 有行 ⇒ `role = roles[0]`；**无行 ⇒ 沿用 claim**
（mock 登录按定义不落 `users` 表 · ADR-0046 §③b ⇒ 这里抛错会把 mock 路径整个断掉）；
`roles` 为空 ⇒ 同样沿用 claim（fail-safe）⇒ ⇒ ⇒ ⇒ 「改角色 ⇒ 下次 refresh
拿到新角色」成立 ⇒ ⇒ ⇒ ⇒ ⚠️ **在手 access token 仍按旧角色**（access 无 `tv`
· ADR-0046 §④）—— 这条边界**未变**，也不该变。

④ **覆盖语义（用户裁决「接受被覆盖，文档写清」）** —— 真实登录走
`token_issuer._write_real_role` ⇒ **无条件覆盖** `roles=[role]` ⇒ ⇒ ⇒
下次 LDAP 登录即回到目录角色；AD 全量同步在**组映射不到角色**时**保留**手工值
⇒ ⇒ ⇒ ⇒ 本端点是「**临时纠错 / 临时授权**」，**不是**永久角色来源
⇒ ⇒ ⇒ ⇒ 已写进端点 docstring + `docs/manual/admin-guide.md`。

⑤ **前端未做**（本批只做后端）⇒ `src/api/admin.ts` 加方法 + MSW handler
+ `UserAdminPage.tsx` 的角色分配 UI ⇒ ⇒ ⇒ **列为待办**
⇒ ⇒ ⇒ SPEC `docs/PCS-UI-SPEC.md` 已改「**后端已实现 · 前端未实现**」。

⚠️ **本条保持开启**（只做后端 ⇒ 前端那半还没做）。

### TODO-239: 设备状态词表 —— **前端已对齐**（N/E/D/M/F + 中文标签）· **后端词表校验（422）已补** ✅

**原状**（2026-12-06 · 批 A 实测 —— **历史取证** · 下面的「现状」已不成立）：

- 前端 `pcs-frontend/src/pages/equip/EquipmentListPage.tsx:44-50` 的
  `STATUS_OPTIONS` = **A / B / C / D**；
- 后端 `EquipmentList.equipment_status` 的词表是 `EquipmentStatus` =
  **N**（New）/ **E**（Existing）/ **D**（Delete）/ **M**（Modified）/ **F**（Future）
  （`app/models/enums.py::EquipmentStatus` ⇒ ⚠️ **枚举在 `enums.py`**
  ⇒ ⇒ ⇒ 契约里那处 description 来自 `EquipListListFilter`
  ⇒ ⇒ ⇒ ⇒ **该模型已于 2026-12-12 删除** ⇒ ⇒ ⇒ ⇒ 见 `TODO-281`）；
- ⇒ ⇒ ⇒ 两边**没有交集** ⇒ ⇒ ⇒ 用户在任何状态下筛选都返回**空列表**
  ⇒ ⇒ ⇒ 而且**不报错**（静默空 ⇒ 比报错更难发现）；
- ⚠️ 前端 seed（`src/mocks/seed/equipment.ts`）也用的 `'A'` / `'B'`
  ⇒ ⇒ ⇒ mock 模式下「筛选器有值」看起来**能用** ⇒ ⇒ ⇒ **假绿**；
- ⚠️ 后端 `equipment_status` 的 Query 参数**不校验词表**（只有 `max_length=2`）
  ⇒ ⇒ ⇒ 后端也拦不住 ⇒ ⇒ ⇒ ⚠️ **这一条仍然成立**（见下面「② 仍未做」）。

**① 已落地**（2026-12-12 · 批 A2 · 前端侧）：

- 前端选项**不再是手抄** ⇒ ⇒ ⇒ 改为 import
  `pcs-frontend/src/constants/equipmentStatus.json`
  （`N` 新建 / `E` 已有 / `D` 删除 / `M` 修改 / `F` 预留）⇒ ⇒ ⇒ **单一真相源**；
- 表格「设备状态」列显示**中文标签**（不是短码）⇒ ⇒ ⇒ 未知码**回退显示原码**
  ⇒ ⇒ ⇒ 不吞信息；
- 前端 seed（`src/mocks/seed/equipment.ts`）**同源改掉** ⇒ ⇒ ⇒ **假绿的那条路也堵了**；
- **跨仓守卫**：`pcs-backend/tests/architecture/test_equipment_status_vocabulary.py`
  ⇒ ⇒ ⇒ 逐条比对**前端 JSON 的键集合 == 后端 `EquipmentStatus` 的值集合**
  ⇒ ⇒ ⇒ 两边漂移**即红** ⇒ ⇒ ⇒ ⚠️ **包在但文件不在 ⇒ 失败**（不是跳过）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 守卫不许在无人察觉时消失（照 `test_frontend_state_machine_seed.py` 的形状）；
- 前端用例 **3 例**（`pcs-frontend/tests/pages/equip/EquipmentListPage.test.tsx`）
  ⇒ ⇒ ⇒ 下拉 = 5 个中文标签 + 「全部状态」· 表格列显示中文标签
  · 按状态筛选请求带 `equipment_status: 'E'`
  ⇒ ⇒ ⇒ **变异自证**：把选项退回 A/B/C/D ⇒ 2 例红 ⇒ ⇒ ⇒ 还原后 14 passed；
- ⚠️ **契约枚举化没做** ⇒ ⇒ ⇒ `EquipListResponse['equipment_status']` **仍是裸 `string`**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 所以「**由生成类型派生**」这条**没落地**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **改成了「单一 JSON + 跨仓守卫」**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **等价效力**（漂移仍会被抓住）· **零契约变更**。

**② 已落地**（2026-12-13 · 批 2 · TODO-239②）—— **后端词表校验（非法 ⇒ 422）**：

- ⚠️ **确实动了契约**（这一步是**已知代价**，不是顺带）：
  `GET /api/v1/equipment-list` 的 `equipment_status` 查询参数
  由**裸 `string`（`max_length=2`）** ⇒ ⇒ ⇒ 改成 **`EquipmentStatus` 枚举**
  ⇒ ⇒ ⇒ 契约里产出**具名组件** `EquipmentStatus`（`enum: [N,E,D,M,F]`）
  ⇒ ⇒ ⇒ 参数 schema = `anyOf: [$ref(EquipmentStatus), null]`
  ⇒ ⇒ ⇒ ⚠️ **形状与 bug-2113 同款**（契约产出带 enum 的具名组件）⇒ ⇒ ⇒
  前端生成类型 ⇒ 查询参数变成**5 个字面量的并集** ⇒ ⇒ ⇒ **非法码类型层传不出去**；
- ⚠️ **前端那半也顺势收口**：`src/api/equipList.ts` 新增
  `EquipmentStatusCode = components['schemas']['EquipmentStatus']`
  ⇒ ⇒ ⇒ `EquipListParams.equipment_status` 改成**它**（不再是裸 `string`）
  ⇒ ⇒ ⇒ `EquipmentListPage.tsx` 的状态 state 改成 `EquipmentStatusCode | ''`
  ⇒ ⇒ ⇒ 下拉选项由 **JSON 的键**（`as` 断言）⇒ ⇒ ⇒ **该断言有跨仓守卫背书**
  （`test_equipment_status_vocabulary.py` 逐条比对 JSON 键 ↔ 后端枚举）
  ⇒ ⇒ ⇒ ⚠️ **中文标签仍留前端 JSON** ⇒ ⇒ ⇒ 契约**不承载**中文语义；
- ⚠️ **`to_value(None)` 的坑**（实测踩到）：`to_value` 对 `None` 返回
  `"None"`（**不是** `None`）⇒ ⇒ ⇒ 不传过滤条件时 ⇒ ⇒ ⇒ 按 `"None"` 过滤
  ⇒ ⇒ ⇒ **空列表** ⇒ ⇒ ⇒ 3 条既有用例当场红 ⇒ ⇒ ⇒ 修法 =
  `to_value(x) if x is not None else None`；
- **守卫**：`tests/api/v1/test_equip_list_status_vocab.py`（**5 例**）——
  ① 契约里的 `enum` 就是 N/E/D/M/F · ② 契约枚举 == 后端 `EquipmentStatus`
  · ③ **非法值 ⇒ 422 + `VALIDATION_ERROR`**（此前是 **200 + 静默空列表**）
  · ④ 5 个合法值都 **200** · ⑤ 过滤**真的**生效（N 命中 · D 不命中）
  ⇒ ⇒ ⇒ **RED 3 failed**（非法值返回 200 + 契约无 enum）⇒ ⇒ ⇒ **GREEN 25 passed**
  （含 `test_equip_list.py` / `test_equip_list_query_params.py` / 跨仓守卫）；
- ⚠️ **契约产物已重生成**（`openapi.json` · `openapi.snapshot.json` · `api.d.ts`）
  ⇒ ⇒ ⇒ **A-08 契约闸 exit 0**（裸载荷 **71 = 基线**，未增加）
  ⇒ ⇒ ⇒ ⚠️ **`openapi-baseline.json` 的滚动留到批末**（批 2 还有别的契约面改动）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **批末一次滚** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 避免中间态反复漂；
- ⚠️ **与 TODO-046 同族但**不同批**（其它表的裸串词表尚未系统排查）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **留登记**（本条不做）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **建议与 `046` 同批做**（一次把裸串词表收干净）。

## TODO-167: 前端还有别处把**占位常量**当真项目 id 用 🟡

**现状**（2026-11-17 · P10-F 的 F2-T2 期间发现）：

评审 #24 的根因是「占位 id 被当真值用」⇒ ⇒ 本批已修**仪表盘**那一处
（守卫条件改成「**拿到了真 project_id**」）⇒ ⇒ 并把常量改名成
`PLACEHOLDER_PROJECT_ID`（`src/constants/env.ts`）⇒ ⇒ 旧名 `PROJECT_ID`
保留为别名（语义 = 占位 id）。

⇒ ⇒ **仍有 4 处引用**把它当**真 id** 用：

- `src/pages/routeWrappers.tsx:136`（`StreamManualWizardRoute`）
- `src/pages/routeWrappers.tsx:212`（`PipeLineListRoute`）
- `src/pages/routeWrappers.tsx:331`（`PmsRoute`）
- `src/pages/routeWrappers.tsx:335`（`BeddRoute`）

⚠️ **2026-12-11 复核 —— 这 4 处已改 3 处**（**任务仍在 · 范围缩小**）：

| 原点名 | 现状（2026-12-11 实测） |
|---|---|
| `routeWrappers.tsx:136`（`StreamManualWizardRoute`）| ⚠️ **仍在** —— 现在 **`:246`**：`projectId={PROJECT_ID}` |
| `routeWrappers.tsx:212`（`PipeLineListRoute`）| ✅ **已改** —— 现在 `:337` · `useProjectScope()`（`:345`）取真项目 id |
| `routeWrappers.tsx:331`（`PmsRoute`）| ✅ **已改** —— 现在 `:520` · `<PmsPage />`（页面自取数 · 作用域来自顶栏选择器）|
| `routeWrappers.tsx:335`（`BeddRoute`）| ✅ **已改** —— 现在 `:523` · `<BeddPage />`（同上）|

⇒ ⇒ ⇒ **3/4 已改** ⇒ ⇒ ⇒ `routeWrappers.tsx` 里**还剩 3 处** `PROJECT_ID`
（`:246` `StreamManualWizardRoute` · `:251` `StreamListRoute` · `:467` `PsvStandardProfileRoute`）。

⚠️ **2026-11-18 · 整支评审 I6 订正**：上面那份清单**严重低估**
⇒ ⇒ 实测（`grep -rn PROJECT_ID src/`）⇒ ⇒ **12 个页面文件 · 38 处**
（2026-12-06 复核：页面 12 文件 / 38 处；`src/mocks/` 4 文件 / 21 处；
`src/constants/env.ts` 4 处 ⇒ **`src/` 合计 17 文件 / 63 处**）

⚠️ **2026-12-11 复核 —— 计数已漂，重新逐文件量过**
（口径 = 正则 `[A-Za-z_]*PROJECT_ID[A-Za-z_]*` 的**出现次数**，**不是**行数）：

| 范围 | 文件数 | 出现次数 | 其中**裸** `PROJECT_ID` |
|---|---|---|---|
| `src/pages/` | 12 | **39** | 39 |
| `src/mocks/` | 8 | **40** | 36 |
| `src/constants/env.ts` | 1 | **7** | 4 |
| `src/store/projectScope.ts` | 1 | 1 | **0**（`VITE_PROJECT_ID` 当 env hint 用）|
| `src/vite-env.d.ts` | 1 | 1 | **0**（`VITE_PROJECT_ID`）|
| **合计** | **23** | **88** | **79** |

⚠️ **口径提醒**：`PLACEHOLDER_PROJECT_ID`（2 处 · 全在 `env.ts`）·
`MOCK_PROJECT_ID`（4 处 · `src/mocks/seed/pms.ts`）·
`VITE_PROJECT_ID`（3 处）都**含** `PROJECT_ID` 子串
⇒ ⇒ ⇒ 「grep 出来多少」与「裸 `PROJECT_ID` 多少」**不是一回事**
⇒ ⇒ ⇒ **裸 `PROJECT_ID` = 79 处**（这才是「把它当真项目 id 用」的候选面）。

页面逐文件（**出现次数**）：

| 文件 | 处数 | 用法 |
|---|---|---|
| `src/pages/heat/HeatComputePage.tsx` | 7 | `listByProject` + `project_id` + `workspace_id`（同源占位） |
| `src/pages/cv/CvComputePage.tsx` | 6 | `listByProject` + `project_id` + `workspace_id`（同源占位） |
| `src/pages/routeWrappers.tsx` | 4 | `StreamManualWizardRoute` · `StreamListRoute` · `PsvStandardProfileRoute`（+ 1 处 import） |
| `src/pages/deliverables/DeliverableProgressPage.tsx` | 4 | `listProjectBindings` + 查询参数 |
| `src/pages/deliverables/SignatureMatrixPage.tsx` | 3 | `bind` / `unbind` |
| `src/pages/util/CoolingWaterPage.tsx` | 3 | `project_id \|\| PROJECT_ID` |
| `src/pages/vessel/VesselComputePage.tsx` | 2 | `listByProject` |
| `src/pages/sim/StreamManualWizardPage.tsx` | 2 | props 默认值 |
| `src/pages/sim/StreamListPage.tsx` | 2 | props 默认值 |
| `src/pages/sep_equip/SepEquipComputePage.tsx` | 2 | `listByProject` |
| `src/pages/results/ResultListPage.tsx` | 2 | 查询参数 |
| `src/pages/util/EnergySummaryAggregatePage.tsx` | 2 | `project_id \|\| PROJECT_ID` |

⚠️ **不算在内**：`src/mocks/seed/*.ts` 里那几个 `PROJECT_ID` 是**各文件自己
定义的本地常量**（mock 项目的 id）⇒ ⇒ **不是** `env.ts` 的消费者；
`src/vite-env.d.ts` 里的是 `VITE_PROJECT_ID`（另一个东西）；
`src/store/projectScope.ts` 里那 1 处也是 `VITE_PROJECT_ID`（env hint）。

⇒ ⇒ **改名的收益目前是 0**（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ ⇒
新名字只是文档）⇒ ⇒ **改名的收益 = 让名字说真话** ⇒ ⇒ 真问题是
「**拿哪个真 id**」⇒ ⇒ 归 TODO-159。

⇒ ⇒ 那 3 个页面的 404 是 **TODO-159**（前端调了**不存在**的端点）的
**既有白名单项** ⇒ ⇒ **本批不顺手改**（改了 ⇒ 白名单失效 ⇒ 反而掩盖真缺口）。

⚠️ **2026-12-11 复核 —— `TODO-159` 已闭**（正文在 `docs/archives/TODOS-closed.md`）：
- 3 个端点**已补齐**（P10-C · T2）⇒ ⇒ ⇒ 真后端扫描的**白名单已清空**
  （归档正文：「白名单现在**是空的**」）；
- ⇒ ⇒ ⇒ **「必须与 TODO-159 一起做」这个依赖已解除** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **本条现在是独立可做的一条**（不再是「等 TODO-159 那一批」）；
- ⇒ ⇒ ⇒ **页面改真 id 的路子已经有了** —— `useProjectScope()` /
  `src/store/projectScope.ts`（项目作用域 store · P10-H · T1 · TODO-194）
  ⇒ ⇒ ⇒ ⇒ 剩下的就是**把还在用占位 id 的那几处接上去**。

**建议改法**（**依赖已解除**）：
- 把 `routeWrappers.tsx` **还剩的那 3 处**（`:246` · `:251` · `:467`）
  改成走 `useProjectScope()`（照 `PipeLineListRoute`（`:337`）的现成写法）；
- 把各计算页里 `project_id || PROJECT_ID` 的**占位兜底**换成真 id
  ⇒ ⇒ ⇒ 然后「改名」那一步就只剩**文档收益**（`PLACEHOLDER_PROJECT_ID`
  **零消费者** —— 2026-12-11 复核仍为 0）。

**何时做**：**现在**（不再等 TODO-159）

**归属**：P10-F（F2-T2 的延伸）· ⚠️ **原「与 TODO-159 绑定」已失效**

⚠️ **2026-12-12 复核 —— `routeWrappers` 那 3 处已清（批 A2 段二 · T7）**：

- `routeWrappers.tsx` 引入 `ProjectScopeGate`（形状照 `PipeLineListRoute`）
  ⇒ ⇒ ⇒ 三个路由（`StreamListRoute` · `StreamManualWizardRoute` ·
  `PsvStandardProfileRoute`）改为走 `useProjectScope()` 拿**真** id
  ⇒ ⇒ ⇒ **拿不到作用域就不发请求**（`*‑scope-error` / `*-scope-loading`）
  ⇒ ⇒ ⇒ **零占位兜底**；
- ⚠️ **同批**把两个页面的 props 从 `projectId = PROJECT_ID`（兜底）改成
  **必填** `projectId: string` ⇒ ⇒ ⇒ 只改路由不改 props ⇒ ⇒ ⇒ 页面里仍留着
  静默回退 ⇒ ⇒ ⇒ **必须同批**；
- 计数（口径 = 裸 `PROJECT_ID` 出现次数）⇒ ⇒ ⇒ **79 → 73 处**
  （其中 **2 处**是本次新增的**注释提及** ⇒ ⇒ ⇒ **代码引用 79 → 71**）；
- ⇒ ⇒ ⇒ **余 12 个页面文件 + `src/mocks/` 仍用占位 id**
  ⇒ ⇒ ⇒ **本条保留**（🟡）⇒ ⇒ ⇒ 逐页换法见上面的「建议改法」。

⚠️ **2026-12-12 复核 —— `src/pages` 那 12 个页面文件**已清零**（批 A3-1 · T1-c）**：

- **12 个页面文件全部改走 `useProjectScope()`**（真值来源 = `src/store/projectScope.ts`）
  ⇒ ⇒ ⇒ 拿不到作用域 ⇒ ⇒ **零请求** + 渲染 `<ScopeNotice>`（**不是**发占位 id）；
- **契约缺口先补**：`GET /workspaces` 对非 admin **只列自己的**工作区
  ⇒ ⇒ ⇒ 别人建的项目的工作区**拿不到** ⇒ ⇒ ⇒ 新增契约字段
  **`ProjectOut.workspace_id`（uuid · required）** = 项目自带的 FORMAL 工作区
  ⇒ ⇒ ⇒ **非 admin 的唯一入口** ⇒ ⇒ ⇒ 基线已滚 + 前端类型已重生成；
- **顶栏工作区选择器**（SPEC §3.2 · V2.26）⇒ 候选 = 项目自带 FORMAL ∪ 我自己拥有
  且挂该项目下的工作区 ⇒ ⇒ ⇒ 别人的 PERSONAL/TEMPORARY **故意不给**
  ⇒ ⇒ ⇒ **没有候选 ⇒ 不渲染下拉**；
- **`workspace_id` 不再借 `project_id`**（旧 `workspace_id || projId` 写法废止）
  ⇒ ⇒ ⇒ 缺作用域 ⇒ **硬阻断**（不发请求）；
- **切换即时生效**（不是 mount 时定格）⇒ ⇒ ⇒ 页面在**提交时**读作用域值。
- 计数（口径 = 裸 `PROJECT_ID` 出现次数）⇒ ⇒ ⇒ **73 → 40 处**：

  | 范围 | 裸 `PROJECT_ID` | 说明 |
  |---|---|---|
  | `src/pages/` | **0** | ✅ **清零**（含 `routeWrappers.tsx`）|
  | `src/mocks/` | 36 | 各文件**自己定义**的本地常量（mock 项目的 id）⇒ **不是** `env.ts` 的消费者 ⇒ **不在页面棘轮口径内** |
  | `src/constants/env.ts` | 4 | `PROJECT_ID` 旧名**别名 + 定义** ⇒ `PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名只剩**文档收益** |
  | `src/store/` | 0 | `VITE_PROJECT_ID`（env hint）|

- **棘轮**（`pcs-frontend/tests/pages/projectScopeRatchet.test.tsx`）：
  ① **静态** —— `src/pages/**` 裸 `PROJECT_ID` 出现次数 = **0**；
  ② **动态** —— 「没有作用域 ⇒ **零请求**」+「提交体是真值」+
  「**切换工作区 ⇒ 下一次提交的 `workspace_id` 跟着变**」。
- ⇒ ⇒ ⇒ **本条余 `src/mocks/` + `env.ts` 别名 ⇒ ⇒ 保留**（🟡）
  ⇒ ⇒ ⇒ 前者**不是缺陷**（mock 本地常量）⇒ ⇒ ⇒ 后者只剩改名（文档收益）。

---

## TODO-280: PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **偶发红** ⇒ Redis 抖动 🟡

**证据**（2026-12-11 · **批 S2m** 批末 QA 实测）：
PG 车道**首跑** `1 failed, 55 passed` ⇒ 失败的是
`tests/api/v1/test_ws_notifications.py::test_ws_delivers_notification_published_by_another_worker`
⇒ ⇒ ⇒ **复跑整条 PG 车道 ⇒ 56 passed · EXIT=0** ⇒ ⇒ ⇒ 判定为**偶发**。
⚠️ 本批**零改动**触及 WS / 通知 / Redis 路径 ⇒ ⇒ ⇒ **不是本批引入**。

**根因（既有）**：`TODO-251`（✅ 已闭 2026-12-07）给这条用例的接收端加了**有界等待**
（`_receive_json_with_timeout` · daemon 线程 · `join(timeout=10s)`）⇒ ⇒ ⇒
**修的是「挂死」不是「抖动」** ⇒ ⇒ ⇒ Redis 抖动导致 10s 内没到 ⇒ ⇒ ⇒ **判红**（fail，不是 skip）。

**待办**（**别再扩大成「重试掩盖」**）：
① 先**量**偶发率（连跑 N 轮 PG 车道 ⇒ 统计红次数）⇒ ⇒ ⇒ 若 < 5% ⇒ 归「已知抖动」并登记；
   ⚠️ **2026-12-13 · 批 1 批末已部分完成**：**10 轮** PG 车道 ⇒ **2 轮红**
   （都在收尾改动之前；其中一轮与默认车道**并发** ⇒ CPU 争用 ⇒ 10s 收件窗口更易被挤掉）
   ⇒ ⇒ ⇒ 其后 **6 轮连续全绿**（含**空载**连跑 5 轮）⇒ ⇒ ⇒ 样本仍小
   ⇒ ⇒ ⇒ **不足以判定「< 5%」** ⇒ ⇒ ⇒ 批 2 继续量化（**别提前结案**）；
② 若要收敛 ⇒ **收紧触发条件**（发布前 `flush` + 订阅确认）而不是放宽超时
⇒ ⇒ ⇒ 放宽 10s 超时 = 把「有界」这条已闭的性质又还回去 ⇒ ⇒ ⇒ **不做**；
③ 可选：把「跨 worker 推送」这条端到端证明拆成 **「Redis 层」+「WS 层」**两段
⇒ ⇒ ⇒ 抖动只影响其中一段 ⇒ ⇒ ⇒ 更好定位。

⚠️ **不属本批**（批 S2m 是 TODO-128 收尾半）⇒ ⇒ ⇒ 本批**只登记**。

**本批登记（2026-12-12 · 批 A2）**：**偶发率仍未量** ⇒ ⇒ ⇒ 本批**不夹带**
⇒ ⇒ ⇒ ⇒ 批 A2 的 PG 车道**跑过一次且绿**（57 passed）⇒ ⇒ ⇒ ⇒ ⚠️ **单次绿 ≠ 量了率**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要连跑 N 轮**才谈得上「偶发率」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **成本高**（每轮是分钟级）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **另立一轮**做
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 另：批 A2 的 PG 车道**新增了 1 例**
（`tests/api/v1/test_numbering_concurrency_pg.py`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **基线随之变 56 → 57** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **下一轮量偶发率时要用新基线**。

## TODO-109: `streamApi.listByProject` 的**手写轻量子集**何时统一到契约派生 🟡

**现状**（2026-11-03 实测）：`src/api/stream.ts` 有**两个**列表方法：

| 方法 | 返回 | 谁在用 |
|---|---|---|
| `listByProject` | **手写** `StreamListItem`（5 字段，含**契约里没有**的 `tag_number`） | Vessel / SepEquip / Heat / Cv 四个计算页 |
| `list` | **契约派生** `StreamResponse` + 四项筛选 | 物流列表页（T6） |

⚠️ 计划要求把 `listByProject` 的返回类型也换成契约派生 —— **实测会打破 4 个
消费者**：它们把结果映射成 `{stream_id, tag_number}`，而 `tag_number`
**不在契约里**（物流没有位号）⇒ 4 处 `s.tag_number` 全部编译不过。

⇒ 本批**另开** `list` 走契约派生，`listByProject` 一行不动。

**建议**：四个计算页的 Select 标签改用 `stream_name`（顺带修掉「标签恒为
undefined」的隐性缺陷）⇒ 之后删掉 `StreamListItem` 与 `listByProject`，
统一走 `list`。

**归属**：下一批（与 §7.7.1 其余筛选/列口径一并收口）。

### TODO-244: Excel 导入的**多余列仍静默丢弃**（本批只加了 warning） 🟡

**证据**（2026-12-06 · 批 B 实测）：parser 对**缺必填列**是硬失败（好），
但对**多余列**只是忽略 ⇒ ⇒ ⇒ 用户表格里改名/加列的那部分**无声丢失**。
批 B 只在 warning 里点名（版本缺失那类），**多余列仍未点名**。

**建议**：解析时收集「表中出现但不在白名单的列名」⇒ ⇒ ⇒ 一并进 `warnings`
⇒ ⇒ ⇒ 让用户看见丢了什么；再决定是否升级成硬失败。

## TODO-138: `TwoPhaseResult` **没有 `project_id`** ⇒ 无法登记血缘守卫 🟡

**现状**（2026-11-10 · P9B-4 体验批 T0-D 的注册完整性快照实测）：
`app/services/calc_lineage.py::RECORD_TYPE_REGISTRY` 的 **22 个类型**里，
`TwoPhaseResult`（表 `two_phase_results`，pk `two_phase_id`）**没有 `project_id`**
⇒ 它**能写出 `data_lineage` 行**，但守卫**拿不到项目归属**
⇒ 无法登记进 `LINEAGE_GUARDED_RECORD_TYPES`
⇒ 在「未登记类型 fail-closed」下**永久 404**（该类型的血缘查不到）。

⚠️ 兄弟类型（21 个）都有 `project_id`（含 `TaggedRecordMixin` 的）⇒ 这是**单点缺列**。

**归属**：独立技术债（改 schema = 要迁移 ⇒ 不进 P9B-4）。

**建议改法（2026-11-10 委员会裁决）**：✅ **不补列** ⇒ 明确「**该类型不提供血缘查询**」：
- 守卫注册表里**不登记**它；
- 血缘端点对它 ⇒ **404**（与「未登记类型」**同形**）；
- **SPEC §7.7.2 注明「`TwoPhaseResult` 不支持血缘查询」**；
- 本条**只留触发条件**，不排期。

⚠️ **理由**：补列的成本（迁移 + 回填 + 检查所有写入点）**大于**收益（血缘需求
**未验证**）⇒ fail-closed 是正确的默认；且「**不提供**」比「提供了但永远 404」
更清晰（后者让用户困惑「为什么这个类型查不到」）。

**触发条件**：将来有用户报「查不到两相流的血缘」⇒ 重新评估补列。

⇒ 落地批次：**P9B-4 体验批 T0-D**（fail-closed + SPEC 注明）；补列若需要 ⇒ 独立批。

⚠️ **口径订正**（2026-12-02）：**「补列」那一半已被 2026-11-10 委员会裁决**否决**（「补列的成本（迁移 + 回填 + 检查所有写入点）**大于**收益 ⇒ ⇒ ⇒ **不补列**」）⇒ ⇒ ⇒ **不是**「未排期」⇒ ⇒ ⇒ 本条**只剩触发条件**（将来有用户报「查不到两相流的血缘」⇒ ⇒ ⇒ 才重新评估）⇒ ⇒ ⇒ **仍开着**（按台账惯例：带触发条件的条目**不关**）。

✅ **fail-closed 部分已落地**（2026-11-11 · T0-D）：`TwoPhaseResult` **不登记**
⇒ 血缘端点对它 **404**（与「未登记类型」同形）⇒ SPEC §7.7.2 已注明
「`TwoPhaseResult` 不支持血缘查询」。⇒ **本条只剩「补列」这一半**（未排期）。

### TODO-243: 前端 `/sim/import` 仍是**纯骨架** ⇒ ⇒ ⇒ 模板版本在前端不可见 🟢

**证据**（2026-12-06 · 批 B 实测）：前端 `pcs-frontend/src/pages/sim/` 的导入页
**零网络调用**（不下载模板 · 不上传预览）⇒ ⇒ ⇒ 批 B 新增的「模板信息」sheet
与 `template_version` 在**前端完全不可见** ⇒ ⇒ ⇒ 用户不会知道自己上传的是哪个版本的文件。

**建议**：等前端真正接上模板下载/上传时一起做（⇒ 届时 `template_version`
与 `warnings`（含「未标注模板版本」）需要在前端有呈现位）。

### TODO-278: 其余 **5 类结果记录**的 mock POST **仍无状态** ⇒ 「保存后看到新行」只对冷却塔成立 🟢

**来源**：2026-12-10 · **批 S2l**（TODO-277 的连带遗留）。

**现状**：批 S2l 给**冷却塔结果**引入了可变 store（`src/mocks/store.ts` ⇒ `POST` 追加 ⇒ `GET` 读 store），
⇒ ⇒ ⇒ 但**另外 5 类**结果记录（`psychro` / `flare` / `filtration` / `open-channel` / `cost-est`）
的 mock POST **仍然只回响应体、不落任何东西** ⇒ ⇒ ⇒ 它们的「保存后到列表页看到新行」在 mock 通道上**看不到**。

⚠️ **为什么本批不做**：改动面 ×6（每个结果类型都要有自己的 store + 读面改读 store + `afterEach` reset）⇒ ⇒ ⇒
**收益递减**（mock 演示效果）⇒ ⇒ ⇒ **不顺手做**。

**归属**：独立批（mock store 推广）；优先级低。

---

## TODO-236: 真后端通道**强制开着 mock 登录** ⇒ ⇒ ⇒ 真实 LDAP 登录路径至今**无端到端覆盖** 🟡

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- `pcs-backend/scripts/serve_e2e_backend.sh` ⇒ ⇒ ⇒ **硬编码**
  `export PCS_ENABLE_MOCK_LOGIN=true`（注释写明「真后端通道必须显式开」）
  ⇒ ⇒ ⇒ 而 `app/api/v1/mock_auth.py` 的双闸是「非生产 **且** 显式开」
  ⇒ ⇒ ⇒ ⇒ ⇒ 真后端 e2e 走的是 **`POST /auth/mock-login`**
  ⇒ ⇒ ⇒ ⇒ ⇒ **不是** `POST /auth/login`（LDAP bind）；
- ⇒ ⇒ ⇒ 而 `POST /auth/login` 在**非 mock 模式**下 ⇒ LDAP 未配置 ⇒ **503**
  ⇒ ⇒ ⇒ ⇒ ⇒ 真后端通道**根本跑不通真实登录** ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ 这条路径**至今没有任何端到端用例**；
- ⚠️ 前端 `LoginPage` **只有 mock 登录表单**（无 LDAP 密码输入框）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **真实登录的前端入口也还不存在**（⇒ ⇒ ⇒ 这一条是**功能缺口**，
  不是测试缺口）。

⚠️ **2026-12-11 复核 —— 三处过期**（**任务本身不变**）：

1. **「LDAP 未配置 ⇒ 503」不成立** —— `app/api/v1/auth.py` 里**没有 503**：
   LDAP bind 失败走 `:330` ⇒ **`PcsError(code="INVALID_CREDENTIALS", status=401)`**；
   **503 只在 AD *同步* 那条路**（`app/services/ldap_client.py:146` `LDAP_BIND_FAILED` ·
   `:167` · `:197` `LDAP_SEARCH_FAILED` · `app/api/v1/admin_users.py:130`
   `LDAP_SYNC_NOT_CONFIGURED`）⇒ ⇒ ⇒ 登录与同步**是两条路**，别混。
2. **`auth.py:108` 指的是别的东西** —— 今天该行是 `MeResponse.role`；
   正文里说的「role claim 缺失 ⇒ 静默降级 DESIGNER」（bug-085 已修为 require role）
   在 **refresh** 路径（`auth.py:372` · `:406-411` `INVALID_REFRESH`），
   **不在登录路径** ⇒ ⇒ ⇒ 「登录时角色映射」的真正位置是
   **`app/services/ldap_client.py::resolve_role`（`:204`）**
   ⇒ 调用点 `auth.py:331` `role = resolve_role(user.groups)`。
3. **「宿主 LDAP 未就位」已不成立** —— compose 里**已有可绑定的 openldap**：
   `docker-compose.yml` 的 `openldap` 服务（`osixia/openldap:1.5.0` · `dc=test,dc=local`）
   + 一次性 `openldap-seed` 容器（灌 `infra/ldap/seed.ldif`）
   ⇒ ⇒ ⇒ 且那份 ldif **带组映射**（`DESIGNER_GROUP`→alice · `CHECKER_GROUP`→bob ·
   `APPROVER_GROUP`→carol · `ADMIN_GROUP`→dan）⇒ ⇒ ⇒ ⇒ **「可 bind 的 LDAP」就在仓里**。

⇒ ⇒ ⇒ ⇒ 本条的**阻塞点只剩「没人写那条 e2e」**（不是环境缺失）⇒ ⇒ ⇒
⚠️ **不再属于 ⚪ 类（宿主未就位）** ⇒ ⇒ ⇒ 降级为普通的「测试缺口」。

**建议**：① 先裁决「真实 LDAP 登录的前端入口什么时候做」（若做 ⇒ ⇒ ⇒
本条随之闭合一部分）⇒ ⇒ ⇒ ② 在有 LDAP 的环境里补一条真后端 e2e
（`POST /auth/login` 走 bind ⇒ ⇒ ⇒ 断言「角色从 LDAP 组映射来」
⇒ ⇒ ⇒ ⇒ 这正是 `app/services/ldap_client.py::resolve_role`（`:204`）
**真正该被验的地方** ⇒ ⇒ ⇒ ⇒ mock token **验不到它**）
⇒ ⇒ ⇒ ⇒ 环境直接用 compose 的 `openldap` + `openldap-seed`（`dc=test,dc=local`）。

⚠️ 本条**依赖一个能 bind 的 LDAP** ⇒ ⇒ ⇒ ⇒ 但它**在仓里**（compose 服务）
⇒ ⇒ ⇒ ⇒ ⇒ 属「可立即做」而非 ⚪ 类（宿主未就位）⇒ ⇒ ⇒ 但**该登记**
（不然会一直「以为测过了」）。

### ✅ 已闭（2026-12-13 · 清理计划 §236）—— 真实 LDAP 登录路径**有了端到端覆盖**

**交付**：`pcs-backend/tests/e2e_flows/test_e2e_ldap_login.py`（**11 例** · E2E 车道
· `pytestmark = pytest.mark.e2e`）—— 真 LDAP bind ⇒ ⇒ ⇒ 组→角色映射 ⇒ ⇒ ⇒ 真 JWT 签发
⇒ ⇒ ⇒ 惰性建 `users` 行 ⇒ ⇒ ⇒ 登录审计落库（成功 **与** 失败）⇒ ⇒ ⇒ **一段都不省**
⇒ ⇒ ⇒ **不靠 mock 登录**（mock 通道**验不到**的那几段第一次被覆盖）。

⚠️ **写下这些用例时暴露了 3 个真实缺陷**（此前被 mock 登录掩盖 ⇒ ⇒ ⇒ 那条链
**从来没跑通过**）：

1. **compose 的 `openldap-seed` 从来没灌过种** —— osixia 镜像的 ENTRYPOINT
   (`/container/run/startup.sh`) 会把 compose 的 `command` 参数**当成服务名**解析
   ⇒ ⇒ ⇒ 实测 `sleep: invalid option -- 'x'` ⇒ ⇒ ⇒ **种没灌**（而 `|| true` 把失败吞了）
   ⇒ ⇒ ⇒ 修法：`entrypoint: ["/bin/sh", "-c"]` + 口令只走**环境变量**
   （`$$LDAP_ADMIN_PASSWORD` ⇒ ⇒ ⇒ **不进命令行**）。
2. **`ldap_user_dn_template` 默认值与仓内目录不一致** —— 默认
   `cn={username},CN=Users,dc=test,dc=local` 而 `infra/ldap/seed.ldif` 建的容器是
   **`ou=Users`** ⇒ ⇒ ⇒ bind **永远** `invalidCredentials`
   ⇒ ⇒ ⇒ 修法：默认值 + `.env` / `.env.example` + 文档 + 测试里的 mock DN **四处一起**对齐
   ⇒ ⇒ ⇒ ⚠️ 生产 AD 部署**必须显式配**（AD 的 Users 容器才是 `CN=Users`）。
3. **「组 ⇒ 角色」这条链在这个目录里从来没生效过** —— memberof overlay 的**默认配置**是
   `groupOfUniqueNames` + `uniqueMember`（而 seed 用的是 `groupOfNames` + `member`
   ⇒ ⇒ ⇒ overlay **不管它**）⇒ ⇒ ⇒ `memberOf` 永远空 ⇒ ⇒ ⇒ `resolve_role()` 拿到空组
   ⇒ ⇒ ⇒ **所有人都落到 DESIGNER 兜底**（实测 bob 拿到的就是 DESIGNER）
   ⇒ ⇒ ⇒ 修法：seed 改 `groupOfUniqueNames` + `uniqueMember` + **用户条目排在组之前**
   （overlay 只在**被引用的用户已存在**时才写 `memberOf`）。

**证据**：E2E 车道 `PG_PYTEST_MARK="e2e and ldap" bash scripts/pytest_e2e.sh`
⇒ ⇒ ⇒ **54 passed / 0 skipped**（含新增 11 例）⇒ ⇒ ⇒ 车道闸门③「有 skip ⇒ 判红」
⇒ ⇒ ⇒ **0 skip** ⇒ ⇒ ⇒ 绿灯**携带信息**（LDAP 不可达 ⇒ **直接判红** ⇒ ⇒ ⇒
**不用 skip 表达「环境没就位」** ⇒ ⇒ ⇒ 那正是本仓最恨的假绿形状）。
另：默认车道鉴权子集 ⇒ **94 passed**。

⚠️ **顺带修掉一个我自己引入的红灯**（TODO-141 棘轮）：`tests/api/v1/test_equip_list_status_vocab.py`
用了 `client` fixture ⇒ ⇒ ⇒ 用 `client` 的文件数 **103 > 棘轮上限 102** ⇒ ⇒ ⇒ 守卫两条断言
同时红 ⇒ ⇒ ⇒ 修法 = **迁到 `strict_client`**（**不是**加 `# client-ok:` 理由
⇒ ⇒ ⇒ 那是「放宽口径」不是「收敛」）⇒ ⇒ ⇒ 迁完 **102** ⇒ ⇒ ⇒ 两条断言都绿。

⚠️ **遗留（另登记）**：前端 `LoginPage` **仍只有 mock 登录表单**（无 LDAP 密码输入框）
⇒ ⇒ ⇒ 真实登录的**前端入口**仍缺 ⇒ ⇒ ⇒ 本条闭的是**端到端覆盖**缺口，
**功能缺口**归 `TODO-290`。

## TODO-155: 「真过 Redis + ARQ worker」的那一段没被端到端覆盖（AI 审计 **+ 报表生成**） 🟡

**现状**（2026-11-13 · P10-B 计划的 /plan-eng-review · D6 的副产物；
**2026-11-16 扩到报表** —— hermes 第三视角的 P0-1）：

⚠️ **报表生成也在这条债里**（`E2E-009` / `E2E-015`）：
`POST /api/v1/report/generate` 走 `create_pool(RedisSettings.from_dsn(...))`
（`app/api/v1/report.py:181`）⇒ **Redis 不可达 ⇒ 入队失败 ⇒ 就地把那行标 `FAILED`**
⇒ 「轮询到 `SUCCESS`」**不可达** ⇒ P10-B 因此改用**两段式**
（202 受理 + **直调** `generate_report_task` / `execute_definition_task`）
⇒ ⇒ **「入队 → Redis → worker 消费 → 改状态」那一段仍未被端到端覆盖**
⇒ 与 AI 审计那条**同一个修法**（一起起 Redis + worker 就都覆盖了）。

⚠️ **2026-12-11 复核 —— 行号 + 入队 helper 的现状**：

- **行号**：原文写 `report.py:178` ⇒ ⇒ ⇒ 现在 `create_pool` 那行在 **`:181`**
  （`:178` 是它上面那条 ⚠️ 注释）。
- **入队 helper 现在有** ***三处***（原文只提「`arq_queue.py`」，会以为只有一份）：
  1. `app/services/ai/arq_queue.py::enqueue_ai_audit_log`（`:95`）——
     **AI 审计**那条；⚠️ **失败降级**（记 warning · **绝不抛** · `:98` 注释写明）
     ⇒ ⇒ ⇒ 这正是下面「为什么重要」里说的「静默降级」；
  2. `app/services/report/arq_queue.py::enqueue_definition_execution`（`:59`）——
     **报表「定义执行」**那条；调用点 `app/api/v1/report_builder.py:638`；
  3. ⚠️ **报表「生成」那条（`report.py`）仍自己内联 `create_pool`（`:181`）** ——
     **没有**走 `report/arq_queue.py` ⇒ ⇒ ⇒ 而那份 helper 的头注却写着
     「`app/api/v1/report.py` 与 `report_builder.py` 都要入队」
     ⇒ ⇒ ⇒ ⇒ **两份 helper 的头注与代码不一致**（半迁移状态）。
     ⇒ ⇒ ⇒ ⇒ 这**不影响本条的任务**（本条要的是「真过 Redis + worker 的端到端覆盖」）
     ⇒ ⇒ ⇒ ⇒ 但**做的时候**要知道：报表生成那条**不**经过 `report/arq_queue.py`。

P10-B 的 E2E-017 采用**两段式**：① spy `enqueue_ai_audit_log`（断「请求产生了审计」）
② 直调 `app.workers.ai_audit_tasks` 的写库任务（断「落库这一段是对的」）
⇒ **两段各自被钉住**，但「**真的经过 Redis 队列 + ARQ worker**」那一段
**没被端到端覆盖** ⇒ 断在队列上时（Redis 挂了 / worker 没注册任务 /
job 被 ARQ 当场判死），这两条断言**照样绿**。

**为什么重要**：审计链路断在队列上的后果正是 SPEC 反复强调的那句
——「审计表对 AI 调用失明」⇒ 而中间件入队失败是**静默降级**
（`arq_queue.py` 记 warning 不抛）⇒ 没有端到端用例就没人知道。

**何时做**：**P10-F**（与 TODO-152 同批做最划算 —— 都需要「车道里能起 worker」）
⇒ 补法：在 E2E 车道里真起 Redis + `app/workers/worker.py` ⇒ 走完整链路
⇒ **一次补两条**（AI 审计 + 报表生成）⇒ 别只补 AI 审计那条。

### ✅ 已闭（2026-12-13 · 清理计划 §155）

**交付**：`pcs-backend/tests/e2e_flows/test_e2e_arq_worker.py`（新文件 · E2E 车道）
—— **进程内**起一个**真** ARQ worker（连**真** Redis · `WorkerSettings.functions`
· `cron_jobs=[]` · `handle_signals=False` · `on_shutdown=None` · `retry_jobs=False`）
⇒ ⇒ ⇒ 于是「HTTP 入队 → Redis → worker 消费 → 落库 / 改状态」整条链**真的走一遍**。

⚠️ **worker 的 DB 指向隔离 schema** —— `e2e_client` fixture 已把
`app/db/session.py` 的**模块级单例**换成隔离 schema 的 engine/factory
⇒ ⇒ ⇒ worker 写的行落在隔离 schema（public 一个字节不动 · `public_baseline` 兜着）。

⚠️ **`on_shutdown=None` 是必须的** —— 生产那个钩子会 `dispose_engines_async()`
⇒ ⇒ ⇒ 把车道正在用的 engine 拆掉 ⇒ ⇒ ⇒ 后面所有用例全炸。

⚠️ **Redis 不可达 ⇒ 直接判红（不 skip）** —— 同 `test_e2e_ldap_login.py` 的口径
（车道闸门③本就「有 skip ⇒ 判红」⇒ ⇒ ⇒ 用 skip 表达「环境没就位」
= 车道绿灯**不携带信息**）。

**两条用例**：
1. `test_ai_audit_row_is_written_by_a_real_redis_worker` ——
   `ai_audit_log` 的**唯一写入者**是 worker 任务 ⇒ ⇒ ⇒ 这行存在
   = worker 真的消费了那个 job ⇒ ⇒ ⇒ 「队列断了」当场红
   （而不是「照样绿」）。
2. `test_report_generation_completes_through_a_real_redis_worker` ——
   `POST /report/generate` ⇒ **202** ⇒ 真 Redis ⇒ 真 worker ⇒ **SUCCEEDED**
   ⇒ ⇒ ⇒ 且 Redis 里**有那个 job 的结果**（`arq:result:<task_id>`）
   ⇒ ⇒ ⇒ job **真的跑完**了（不是「被别的东西改了状态」）。

**⚠️ 这条用例第一次跑就撞出一个真实缺陷（已修 · 见 bug-2374）**：
worker 完成后，**端点建的那一行不见了** ⇒ ⇒ ⇒ `GET /report/{id}/status`
**恒 404** ⇒ ⇒ ⇒ 调用方拿 202 里那个 `report_file_id` 轮询 ⇒ ⇒ ⇒ **永久 404**
⇒ ⇒ ⇒ 而契约里明写「`report_file_id` 是**轮询的必需品**」
（`app/schemas/report.py::ReportGenerateResponse`）⇒ ⇒ ⇒ **契约被实现违反**。
⇒ ⇒ ⇒ **根因**：worker 渲染完另起一行登记成品 ⇒ ⇒ ⇒ `_finalize` 的 dup 分支
把端点建的那一行**删掉** ⇒ ⇒ ⇒ **id 变了**。
⇒ ⇒ ⇒ **修法**：id 必须在**渲染之前**定下来（它被签进二维码里）⇒ ⇒ ⇒
`report_service.generate(..., report_file_id=…)` 透传 ⇒ ⇒ ⇒
`_upsert_report_file` 增加「按 id **就地更新**」那一支 ⇒ ⇒ ⇒
worker 传 `row.report_file_id` ⇒ ⇒ ⇒ **同一个 id 活到最后**。

⚠️ **顺带补上一条单测的「空洞绿灯」**（`tests/workers/test_report_tasks.py`）：
`test_task_marks_row_succeeded_with_real_path` 断言的是「最后只剩一行且是 SUCCEEDED」
⇒ ⇒ ⇒ **哪一行**它不管 ⇒ ⇒ ⇒ 「占位行被删、成品行换了 id」照样绿
⇒ ⇒ ⇒ 新增 `test_task_keeps_the_row_id_the_endpoint_handed_out` 断言
**同一个 id**（RED 实测：worker 返回的 id ≠ 端点建的那一行 ⇒ 修完 GREEN）。

**证据**：E2E 车道 **56 passed / 0 skipped**（`bash scripts/pytest_e2e.sh` · exit 0）
· 报表相关单测 **327 passed**（`tests/services/report/` + `tests/workers/`
+ `tests/api/v1/test_report.py` + `tests/api/v1/test_report_project_guard.py`）。

**归属**：清理计划 §155（批 2）。

---

## TODO-098: `deliverable_service.py` / `mocks/handlers.ts` 超 800 行上限 🟢

**What:** **1864 / 1873 行**（2026-12-11 实测；原写「1462 / 1651」（2026-12-06）⇒ **再次漂**
⇒ 更早的「1420 / 1029」也早已不成立）⇒ 每批继续长 ⇒ 提取债务无人排期。
**Pre-existing**（评审 maintainability 登记）。

**Fix 方向:** deliverable_service 按读面/写面/客户批准拆；handlers 按域拆文件
（MSW 注册顺序无关 ⇒ 拆分安全）。

## TODO-100: 下一轮 review **必须**覆盖的未深审部分（复审追问 2） 🟢

**What:** P9B-2R follow-up review 的 Coverage 段如实登记了盲区：以下**本批次的
实质交付物**未被深审 ——

- `pcs-backend/tests/api/v1/test_deliverable_issue.py`（PE-1 修复的测试面）；
- `deliverables` / `record_edits` 两个 API 的改动；
- 该批 diff 里余下的部分（14279 行中的其余部分）。

**Why:** 这不是「本轮的失败」，是**已知盲区** —— 但 `record_edits` 是**本批次
新增的端点**（TODO-066），`test_deliverable_issue.py` 是 PE-1 的测试 ⇒ 两者的
交付物有一部分**没被验证过**。

**归属:** 下一轮 ce-code-review 的 scope（**不是**「如果时间允许」，是 scope
的一部分）。

**触发条件:** 下一次跑 `ce-code-review` 时，在 scope 段显式列出这三项。

**依据:** `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §Coverage
（委员会追问 2，2026-11-02）。

⚠️ **2026-11-02 登记（下一轮 scope 的强制项）**：下一轮 ce-code-review 的
scope **必须包含**以下三项（**不是**「如果时间允许」，是 scope 的一部分）：

1. `pcs-backend/tests/api/v1/test_deliverable_issue.py`（PE-1 修复的测试面）；
2. `deliverables` / `record_edits` 两个 API 的改动；
3. 该批 diff 里余下的部分（14279 行中的其余部分）。

⚠️ **2026-12-11 复核 —— 本条「锚点」已死**：
- **「下一轮 review」这个相对锚点失效** —— 2026-11-02 之后**又跑了 5 轮**
  ce-code-review（`20261109` / `20261111` / `20261112` / `20261117` / `20261123-hermes`）
  ⇒ ⇒ ⇒ **无一轮**把这三项列为 scope 强制项
  （`20261112` / `20261117` 两轮虽把相关文件纳进 diff scope，但 `synthesized-findings.json`
  **零条**指向 `test_deliverable_issue` / `record_edits`）
  ⇒ ⇒ ⇒ 「下一轮会覆盖」这个假设**已被 5 轮证伪**。
- **第 3 项的数字与对象都过期** —— 该轮 `metadata.json` 记
  `changed_lines = 12708`（**不是 14279**）· `head_sha = 77e3293`
  ⇒ ⇒ ⇒ 且那批 diff 已被 12-02 / 12-06 / 12-08 的多提交改写
  ⇒ ⇒ ⇒ ⇒ **照原文做会审错版本** ⇒ ⇒ ⇒ 第 3 项**不能按「该批 diff 的其余部分」执行**。
⇒ ⇒ ⇒ **可执行的部分只剩第 1、2 项**（`test_deliverable_issue.py` ·
`deliverables` / `record_edits` 两个 API）—— 这两项是**文件名级别**的锚点，**不随批次漂移**
⇒ ⇒ ⇒ 可以单独深审。
⇒ ⇒ ⇒ 「未深审部分」需要一个**新锚点**才能进台账 ⇒ ⇒ ⇒ 另登记 **`TODO-282`**。

## TODO-282: `TODO-100` 的「下一轮 review 必须覆盖」锚点**已死** ⇒ 未深审部分需要**新锚点** 🟡

**证据**（2026-12-11 · 批 T1 复核 · 逐字核对 `docs/ce-code-review/` 的历史轮次）：

`TODO-100` 登记于 2026-11-02（依据 `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §Coverage
· 委员会追问 2）⇒ ⇒ ⇒ 它要求的**触发条件**是「下一次跑 `ce-code-review` 时，
在 scope 段显式列出三项」（① `tests/api/v1/test_deliverable_issue.py` ·
② `deliverables` / `record_edits` 两个 API · ③ 该批 diff（14279 行）的其余部分）。

**实测**：2026-11-02 之后**又跑了 5 轮** ce-code-review ——
`20261109` / `20261111` / `20261112` / `20261117` / `20261123-hermes`
⇒ ⇒ ⇒ **无一轮**把这三项列为 scope 强制项
⇒ ⇒ ⇒ `20261112` / `20261117` 两轮虽把相关文件纳进 diff scope，
但两轮的 `synthesized-findings.json` **零条**指向 `test_deliverable_issue` / `record_edits`
⇒ ⇒ ⇒ 「下一轮会覆盖」这个假设**已被 5 轮证伪** ⇒ ⇒ ⇒ 锚点**彻底失效**。

⚠️ **第 3 项的对象与数字都过期**：该轮 `metadata.json` 记
`changed_lines = 12708`（**不是 14279**）· `head_sha = 77e3293`
⇒ ⇒ ⇒ 且那批 diff 已被 12-02 / 12-06 / 12-08 的多提交改写
⇒ ⇒ ⇒ **照原文做会审错版本** ⇒ ⇒ ⇒ 第 3 项**不能按「该批 diff 的其余部分」执行**。

⇒ ⇒ ⇒ **可执行的部分只剩第 1、2 项** —— 这两项是**文件名级别**的锚点
（`tests/api/v1/test_deliverable_issue.py` · `deliverables` / `record_edits` 两个 API）
⇒ ⇒ ⇒ **不随批次漂移** ⇒ ⇒ ⇒ 可以单独深审。

**待办**：
① 给第 1、2 项**落一个不会漂移的锚点** —— 例如「下一批**代码审查类**批次的 scope 必须包含
`test_deliverable_issue.py` + `record_edits` 端点」⇒ ⇒ ⇒ 锚点从「相对轮次」改成「相对批次类型」
⇒ ⇒ ⇒ ⚠️ **2026-12-12（批 A2）已定**：锚点就是上面那句（**相对批次类型** · 不再相对轮次）
⇒ ⇒ ⇒ ⇒ ⚠️ **深审仍未排期**（本批只落锚点 · 不排审查）；
② ⚠️ **别把第 3 项复活**（它是「某批 diff 的其余部分」⇒ 那个 diff 已不存在）
⇒ ⇒ ⇒ ⇒ **该项作废**（不是「待办」· 是「不许做」）；
③ 深审要么**排进下一批审查**，要么**在本条里改成「已并入某批」并给出批号」
⇒ ⇒ ⇒ **不许**再留一个「等下一轮」的相对锚点（**本条就是那个教训**）。

**归属**：并进下一次代码审查批次（`STATUS.md` 的下一批候选之一）。

## TODO-146: AI 可选依赖（langchain / ollama / vllm）本批未加 —— 待网络与独立批次 🟡

**现状**（2026-11-12 · P10-A 批末 · SPEC 偏离登记 **D19**）：

SPEC §3.2.1(8) 要求在 `pyproject.toml` 加 `[project.optional-dependencies] ai`
并让「默认环境不装这三个包」。**本批未加**，实测原因：

- `uv lock` 解析的是**一份版本集** ⇒ 把 `vllm` 加进去会把**默认环境**的
  `numpy` 一并升级（实测触发了 15.8MiB 的 numpy 重装）
  ⇒ 与「optional 组不影响默认环境」的意图**相反**；
- 且重装会在批中动到**全仓 5700+ 测试共用**的 venv ⇒ 风险与收益不成比例。

**已回滚**（`pyproject.toml` / `uv.lock` 复原，`uv lock --check` 通过、
`uv sync --frozen` 干净）。

**替代方案（已生效）**：架构守卫改为**扫源码**（不依赖包是否安装）
⇒ 目标（AI SDK 只能从唯一出口出去）照样达成。

**何时做**：网络可用 + 单独一批；**先验 `numpy` 不被连带升级**。

---

## TODO-223: 镜像扫描目前用 **OSV 替代**（trivy **现已可跑** · 待做一次对账）🟢

**来源**：2026-12-01 · P10-F · F4-T3（工具选型的偏离）

**现状**：F4-T3 计划写的是 `trivy` ⇒ ⇒ ⇒ **实测三条路全断**：

| 路径 | 结果 |
|---|---|
| `docker.io` 拉容器 | ❌ 不可达 |
| GitHub release 的 tarball | ❌ HTTP/2 error 92 · 536 KB 处断流 |
| `ghcr.io/aquasecurity/trivy` | ❌ 层拉不下来（两轮都静默退出 · 镜像不存在）|

⇒ ⇒ ⇒ ⇒ 改用 **OSV.dev**（`api.osv.dev` · 实测 200）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 落 `scripts/scan_image_vulns.py`（扫**镜像里真实装的包**）
⇒ ⇒ ⇒ ⇒ 应用层 HIGH/CRITICAL **处置前 44 条 → 处置后 0 条**。

⚠️ **OSV 版替代不了 trivy 的**：没有**镜像层 diff**（只看最终文件系统）·
没有 **reachability** 分析 · 没有 **SBOM / 签名** · 系统层的档位是**自己算**的
⇒ ⇒ ⇒ ⇒ 所以它给的是**可复跑**的答案 ⇒ ⇒ ⇒ ⇒ 不是 trivy 的等价物。

⚠️ **2026-12-11 复核 —— 「三条路全断」的前提**已翻案**（第 3 条路现在通）**：
- **镜像已在本地** ⇒ ⇒ ⇒ `docker images` 实测有
  **`ghcr.io/aquasecurity/trivy:0.76.2`（264 MB）**
  ⇒ ⇒ ⇒ ⇒ **「`ghcr.io` 层拉不下来 · 镜像不存在」不再成立**
  ⇒ ⇒ ⇒ ⇒ ⇒ **trivy 现在就能跑**（不必等网络）。
- ⚠️ **但漏洞库还是空的** ⇒ ⇒ ⇒ `~/.cache/trivy` **不存在**
  ⇒ ⇒ ⇒ ⇒ ⇒ **首次跑仍要联网拉库**（那一步还可能断）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在真正可做**（不是「工具可达时」才做）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **但仍建议独立批做**（拉库慢 + 别污染本批车道）。
- ⇒ ⇒ ⇒ ⇒ **「现在就能做」** ⇒ ⇒ ⇒ ⇒ ⚠️ **订正（2026-12-12 · 批 A6）**：
  `TODO-221` 的镜像重建**已落地**（`pcs-backend:local` / `pcs-backend:worker` 都已重建）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 对账对象**已就位** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在更该做了**。

**要做的**（**现在就能做** —— 原触发条件「trivy 拿得到时」已满足）：

1. 跑一次 `trivy image --format json pcs-backend:local`
   （⚠️ **首次会拉漏洞库** ⇒ ⇒ ⇒ 建议 `docker run --rm -v ~/.cache/trivy:/root/.cache/trivy …`
   ⇒ ⇒ ⇒ **把库缓存挂出来** ⇒ ⇒ ⇒ 否则每次都重拉）
2. 与 `scripts/scan_image_vulns.py` 的应用层结果**对账**
   ⇒ ⇒ ⇒ 对不上 ⇒ ⇒ ⇒ **以 trivy 为准**并查为什么
3. 若 trivy 能**常态化**跑 ⇒ ⇒ ⇒ 那就把 trivy 设为**主**、OSV 版降为**兜底**
   （trivy 有漏洞库缓存 ⇒ 断网时也能跑 ⇒ 而 OSV 版**必须联网**）。

**归属**：**现在可做**（⚠️ 镜像重建已于 **2026-12-12 · 批 A6** 落地 ⇒ 对账对象已就位）

**本批登记（2026-12-12 · 批 A2）**：**不夹带本批** ⇒ ⇒ ⇒ 理由两条：
① **首次跑要联网拉漏洞库**（`~/.cache/trivy` 不存在 ⇒ 拉库慢且可能断）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别拖慢本批车道**；
② 要 **docker**（`docker run --rm -v ~/.cache/trivy:…`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **与 `TODO-221`（镜像重建）同批最划算**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **留到那一轮**。
⇒ ⇒ ⇒ ⚠️ **订正（2026-12-12 · 批 A6）**：那一轮**已经过去了** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **镜像重建已落地**（`pcs-backend:local` / `pcs-backend:worker`）⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在没有「搭车」的借口了** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 独立批做。

---

## TODO-259: `.wolf/cerebrum.md` **体积 ≈51k token**（目标 ≤24k）⇒ ⇒ ⇒ 欠清退 ≈27k token 🟡

**来源**：2026-12-08 · 批 J 收尾

**现状**：`.wolf/cerebrum.md` 文件头**自订**了体积契约 —— 「**目标 ≤ 24 000 token**」
（`:5-8`）⇒ ⇒ ⇒ **2026-12-11 批 S2m 收尾实测**：**127 298 字符**（CJK 38 403 · 其余 88 895）
⇒ ⇒ ⇒ 按它**自己写的估算口径**（`CJK/1.45 + 其余/3.6`）= **≈51 178 token**
⇒ ⇒ ⇒ **超目标 ≈2.1 倍** ⇒ ⇒ ⇒ 欠清退 ≈27k token。
（⚠️ 2026-12-08 批 J 收尾时记的是 109 999 字符 / ≈44 160 token / 欠 ≈20k
⇒ ⇒ ⇒ **本次上修** ⇒ ⇒ ⇒ 说明**这半年一直在涨** ⇒ ⇒ ⇒ 债在变大，不是缩小。）

**证据**：`.wolf/cerebrum.md:5-8`（目标与口径）· `:28`（规则③：超 8k 就再清一轮 ⇒ **早已触发**）
· `:13-15`（2026-11-16 复核时欠 ≈3k ⇒ 当时的裁决是「**清退债留给下一个专做这件事的会话**」
⇒ ⇒ ⇒ 那个会话**至今没发生**）· 批 J 加了 3 条（≈600 token）⇒ ⇒ ⇒
**漂移先于批 J 存在**（批 J 不是成因，只是又加了 3 条）。

**要做的**：逐条判断「是否仍适用」⇒ ⇒ ⇒ 仍生效的**整段归档**到
`.wolf/cerebrum.archive.md`（**不删** ⇒ git 历史可追）⇒ ⇒ ⇒ 清到 ≤24k。
⚠️ **清退要逐条判断** ⇒ 顺手删可能删掉还生效的知识 ⇒ ⇒ ⇒ **独立的编辑任务**
⇒ ⇒ ⇒ **不在「审计划 / 落一批」的会话里顺手做** ⇒ ⇒ ⇒ 需**专门的清退会话**。

**归属**：**独立会话**（本仓工具债 · 不影响产品功能）

---

## TODO-235: 真后端 Playwright 车道的**种子是手工灌的** ⇒ ⇒ ⇒ 没有「起库→迁移→灌种子→起后端」的单入口 🟠

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- 真后端 Playwright 车道（`npx playwright test --project=real-backend`）
  **首轮 3 passed / 6 failed** ⇒ ⇒ ⇒ 直查 `pcs_pgtest` 发现：
  只有 `scripts/seed_e2e_data.py` 的基础种子（项目 `b563e3e8-…` + 2 条物流
  + **0 个交付物**）⇒ ⇒ ⇒ **缺** `scripts/seed_e2e_flows.py` 的流程级种子
  （FLOW_PROJECT_ID `2488b011-14fc-584b-966e-1e2dfaeb9eb7` **不存在**）；
- ⇒ ⇒ ⇒ 手工灌完 `seed_e2e_flows.py`（幂等）⇒ ⇒ ⇒ 复跑 ⇒ **9 passed / 9**
  ⇒ ⇒ ⇒ ⇒ ⇒ 证实那 6 条失败**只**是种子缺失，**与本批改动无关**；
- ⚠️ **灌种子的 URL 必须派生**（`.env` 指 :5432 的开发库 `pcs` ⇒ 车道库在
  :5433 的 `pcs_pgtest`）⇒ ⇒ ⇒ 本批靠**进程内** `os.environ` + `re.sub` 派生
  ⇒ ⇒ ⇒ ⚠️ **口令不能写命令行**（会被权限分类器拦）；
- ⚠️ **每个重建过 `pcs_pgtest` 的人都要重新发现一遍这件事** ⇒ ⇒ ⇒
  真后端车道第一次跑必然红 ⇒ ⇒ ⇒ **红的原因与环境无关** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 极易被误判成「上一批改坏了」。

**建议**：把「起库 → 迁移 → 灌两套种子 → 起后端 → 跑真后端车道」串成
**一条脚本**（形态参照 `scripts/serve_e2e_backend.sh` —— 它已经收进了
「库名 / 端口 / mock 登录双闸」三件事）⇒ ⇒ ⇒ ⇒ 落在
`pcs-backend/scripts/`（与 `serve_e2e_backend.sh` 同目录 ⇒ ⇒ ⇒ 同一个心智模型）
⇒ ⇒ ⇒ ⇒ 或直接扩 `serve_e2e_backend.sh`（起服前先灌种子）。

⚠️ **2026-12-11 复核 —— 前三段已由 compose 串起，缺的是后两段**：

- ✅ **两个种子都跑** —— `docker-compose.yml:211-218` 的 `seed` 服务
  `command` 是 `sh -c 'seed_e2e_data.py && seed_e2e_flows.py'`
  ⇒ ⇒ ⇒ **流程级种子不再是「缺的那个」**（`&&` ⇒ fail-closed）。
- ✅ **「起库 → 迁移 → 灌种子 → 直查库」已串成一条** ——
  `pcs-backend/scripts/compose_test_stack.sh` 执行这四步并**直查库**验证
  （文件头 §「本脚本执行四步」：① 起 `postgres-pgtest` ② `alembic upgrade head`
  ③ `seed`（**跑两遍**验幂等）④ 直查 `alembic_version` + 种子表行数）。
- ❌ **仍缺** —— **「起后端」+「跑真后端车道」**（`--project=real-backend`）
  **没有**被并进同一条入口 ⇒ ⇒ ⇒ 「每个重建过 `pcs_pgtest` 的人都要重新发现一遍」
  这个坑**仍在**。
- ⚠️ **原有的「必须分两段」结论不变** ⇒ 后端要**占着车道锁**
  （`serve_e2e_backend.sh` 整个生命周期持 `flock`）⇒ ⇒ ⇒ 而 E2E 车道要**同一把锁**
  ⇒ ⇒ ⇒ ⇒ 放一起 ⇒ ⇒ ⇒ 自锁 ⇒ ⇒ ⇒ ⇒ 必得分**两段**。

## TODO-295: `GET /report/{id}/verify` 的 `match` **恒为 false** ⇒ ⇒ ⇒ 现场完整性校验**形同虚设** 🟡

**来源**：清理计划批 2 的**最终评审**（2026-12-14）⇒ ⇒ ⇒ 评审在复核
「重复生成 ⇒ 指针行 ⇒ 端点跟到成品」这条链时**顺带**查出 ⇒ ⇒ ⇒ **先有**（早于本批），
本批**只**把指针行那半修好 ⇒ ⇒ ⇒ 这一半**没动**。

**事实**（`pcs-backend/app/api/v1/report.py`）：

- `_file_intact()`（约 554 行）拿**磁盘文件的 sha256**（`sha256(path.read_bytes())`）
  与 `target.content_hash` 比；
- 而 `content_hash` 存的是 **canonical 内容摘要** ——
  `report_service._content_hash(blocks, style, output_format, ctx)`，
  **不是**渲染出来的字节的 sha256（**刻意**如此：内容摘要要跨渲染器稳定）；
- ⇒ ⇒ ⇒ 两边**永不相等** ⇒ ⇒ ⇒ **`match` 对任何真文件恒为 `false`**。

**后果**：端点 docstring 明写「现场扫码的人手里没有原始文件，唯一**可执行**的校验是
文件完整性」⇒ ⇒ ⇒ 而这条校验**永远报「不一致」** ⇒ ⇒ ⇒ 现场人员看到
`match=false` 无从判断「文件被改过」还是「这个校验坏了」⇒ ⇒ ⇒ **形同虚设**。

**为什么没有测试发现**：单测里**没有**一条断言 `match=true`（真 PG 上也没有）
⇒ ⇒ ⇒ 「绿灯」**证明不了**它能通过。

**修法方向**（**需要口径裁决**，不代裁）：

- ① **另存一列** `file_sha256`（渲染后文件的字节摘要）⇒ `match` 比它
  ⇒ ⇒ 牵**迁移** ⇒ 须 PG 车道 + **两库各跑一次 `alembic check`**；
- ② **改 `content_hash` 的语义**成字节摘要 ⇒ ⇒ ⇒ **契约变更**（哈希端点
  `record_hash_digest` 也会跟着变）⇒ ⇒ ⇒ 与 ADR-0031 的落库约定抵触 ⇒ 须裁决；
- ③ `verify` 端点**明示**「`match` 恒为 false（未接字节摘要）」⇒ ⇒ ⇒ 最省事，
  但**继续形同虚设**。

**归属**：独立批次（① 建议）—— 须裁决 ①/② 后再做。

**证据**：`app/api/v1/report.py::_file_intact` / `app/services/report/report_service.py::_content_hash`。

---

## TODO-294: 批量端点族（`POST /streams/batch-submit` 等）跨项目条目回 **207** ⇒ ⇒ ⇒ 与单对象端点的 **404** 口径**未归一** 🟡

**来源**：`TODO-192` 闭条里登记的「范围外」项（2026-12-12）⇒ ⇒ ⇒ ⚠️ **当时只写了一句，
没开独立条目** ⇒ ⇒ ⇒ 差点丢（2026-12-14 补开）。

**事实**（2026-12-14 复核）：

- 单对象端点（`GET/PATCH/DELETE /streams/{id}` · 状态点 · 属性 · 六个状态转移端点 · 血缘三端点）
  ⇒ 跨项目 = **404**（与「不存在」**逐字同形** ⇒ 枚举不出 UUID）；
- 批量端点（`POST /streams/batch-submit`）⇒ 跨项目条目以**失败项**
  （`reason=SIM_STREAM_NOT_FOUND`）表达 ⇒ 整体状态码 **207**（多状态）
  ⇒ ⇒ ⇒ **失败项本身与「真不存在」逐字同形**（枚举向量守住了），
  但 **「这一批里有一项跨项目」这件事从整体状态码看得出来** ⇒ ⇒ ⇒ **口径未归一**。

**裁决（2026-12-14 · 人裁）**：**改成 404**（与单对象端点同形）。
裁决全文与「错则代价」⇒ `docs/ce-decisions/2026-12-14-open-item-rulings.md` §5。

**归属**：独立小批（⚠️ 改的是**整体状态码** ⇒ 契约要滚基线 ⇒ 前端 `api.d.ts` 同步；
前端现在按**失败项**读 ⇒ 不依赖 207 ⇒ 影响面小）。

**证据**：`app/api/v1/streams.py`（批量提交端点）· `pcs-backend/CLAUDE.md`「物流面项目守卫」。

---

## TODO-296: 前端导入向导**只显示** `committed_count` ⇒ ⇒ ⇒ `skipped_count` / `unreliable_count` **不可见** 🟢

**来源**：清理计划批 2 的**最终评审**（2026-12-14 · MINOR）⇒ ⇒ ⇒ **本批已修**的
是同一页的**错误文案**（`errorText`）⇒ ⇒ ⇒ 这一条**是另一个面**。

**事实**（`pcs-frontend/src/pages/sim/ImportWizardPage.tsx`）：

- `handleConfirm()` 只取 `res.committed_count` 存进 state；
- 契约（`POST /imports/excel/commit`）返回 **3 个计数**：
  `committed_count` / `unreliable_count` / `skipped_count`
  （测试的 mock 里三个都有）；
- ⇒ ⇒ ⇒ 确认步只显示「导入完成：成功落库 N 条」⇒ ⇒ ⇒
  **被跳过的**与**标为不可靠的**那些行**用户看不到**。

**为什么算缺陷**：导入是**批量**操作 ⇒ ⇒ ⇒ 「成功 10 条」旁边没有
「跳过 3 条 / 不可靠 2 条」⇒ ⇒ ⇒ 用户以为全进去了 ⇒ ⇒ ⇒ 下一轮发现数据不对时
**无从追起**（与 TODO-243 同族：信息不可见 ⇒ 用户被蒙在鼓里）。

**修法方向**：确认步的 Alert 里**逐项显示**三个计数（`skipped_count` /
`unreliable_count` 非 0 时**显式**点名，别只显示「无」）⇒ 纯前端、无契约变更。

**归属**：独立小批（纯前端）。

**证据**：`pcs-frontend/src/pages/sim/ImportWizardPage.tsx::handleConfirm`。

✅ **已闭（2026-12-15 · 裁决实施批 B · Task 2 · commit `1a38286`）** ⇒
确认步**三个计数全显示**（`committed_count` / `skipped_count` / `unreliable_count`）⇒
**零值也显示**（不再「无」了事）⇒ 非零的**高亮** ⇒ 纯前端、无契约变更
⇒ 守卫 `tests/pages/sim/ImportWizardPage.counts.test.tsx`。
⚠️ **残留 MINOR**（批 B 评审）：恒显示**成功 Alert**（无论有没有失败）+ 跳过色用 gold
（计划里写的是 grey）+ `color` prop 未验证 ⇒ 已登记进 `TODO-300`（批 B 评审延后清单）。

---

## TODO-298: 裁决实施批 A 的**最终评审 7 条 MINOR** 未修（措辞 / 词表消息质量 / 契约 404 体 / mock 覆盖）🟢

**来源**：裁决实施批 A 的**最终评审**（2026-12-14 · MINOR · M-1 … M-7）⇒ ⇒ ⇒
按执行规程 **MINOR 不进修复轮**（只修 Critical / Important）⇒ ⇒ ⇒ 本条即那批
**延后登记**（⇒ 免得落在 gitignore 的报告里 ⇒ 下一个人看不见）。

**逐条**（编号沿用评审）：

| # | 事实 | 位置 |
|---|---|---|
| M-1 | 同一批改动里 404 有**两种写法**（字面量 `404` vs `status.HTTP_404_NOT_FOUND`）⇒ 纯风格，无行为差 | `app/api/v1/stream_batch.py` · `app/api/v1/equip_list.py` |
| M-2 | 前端形状守卫抛**裸 `Error`**（不带信封）⇒ 页面渲染成 `HTTP_500：批量提交校对失败`（机器码误导，实际可能是 404 信封）| `pcs-frontend/src/api/stream.ts` |
| M-3 | 词表扫描器的 `raise HTTPException` 分支**不处理 f-string** ⇒ `HTTP_422` 的 message 为空串（与 `PcsError` 分支质量不一致）| `app/services/meta_service.py` |
| M-4 | `HTTP_403` 的词表 message 取「同码最长」⇒ 显示的是 `workspaces.py` 的无关文案（纯展示）| `app/services/meta_service.py` |
| M-5 | ~~`TODOS.md` 把扫描器描述成「枚举成员 · 抛码字面量 · 兜底白名单」~~ ⇒ **本批已随 I-3 / I-4 一并更正**（那行描述的正是刚改的扫描器）| — |
| M-6 | mock 的 404 分支**无契约校验覆盖**（OpenAPI 的 404 无 content schema ⇒ 形状无机器校验）；另 mock 的 `total` 与真后端（去重后条数）有**既有**差异 | `pcs-frontend/src/mocks/domains/streams.ts` |
| M-7 | OpenAPI 里两个批量端点的 **404 只登记 `description`**、无 `model`/`content` ⇒ 契约生成的客户端类型拿不到 404 体 | `app/api/v1/stream_batch.py` · `app/api/v1/equip_list.py` |

**修法方向**：M-1 归一写法 · M-2 把信封的 `code`/`message` 带进抛出的错误 · M-3 / M-4 让
「同码多站点」的消息选取有确定规则 · M-6 补一条 404 分支的形状守卫用例 ·
M-7 给 404 登记 `content` schema（⇒ **契约要滚基线**）。

**归属**：独立小批（前端 + 契约）⇒ **可与 `TODO-296`（纯前端小批）合并**。

**证据**：裁决实施批 A 的 SDD 台账 `.superpowers/sdd/2026-12-14-ruling-implementation-batch1/progress.md`
（gitignore ⇒ 本条是**仓内**唯一留痕处）。

✅ **已闭（2026-12-15 · 裁决实施批 B · Task 3 · commit `31b56bb` + 评审修复轮）** ⇒
M-1 404 写法统一 · M-2 前端错误信封（`code`/`message`）带上 · M-3 词表 f-string detail ·
M-4 同码多站点 message **确定性**（最长 → 众数 → 字典序）· M-5（随批 A 更正）·
M-6 mock 的 404 体纳入契约校验（`tests/mocks/batch-submit-404.test.ts`）·
M-7 契约的 404 体有 schema（⇒ 滚基线 + 重生成 `api.d.ts`）。
⚠️ **批 B 自己的最终评审又产出 4 条 MINOR**（`http`/`ui_behavior` 仍依赖扫描顺序 ·
`DELIVERABLE_MATRIX_NOT_FOUND` 不可达 · 契约 404 体与批次结果体**形状不一致** ·
导入结果恒显示成功 Alert）⇒ ⇒ ⇒ 延后登记 ⇒ **`TODO-300`**。

---

---

### TODO-238: ADR-0025 的**传播机制不存在** ⇒ ⇒ ⇒ 「同步中」标记可能长期为真 🟠

**证据**（2026-12-06 · 批 A 实测 · 逐条量过，不是推测）：

- `app/services/cia_engine.py:241::propagate_to_equipment` 是**唯一**把来源状态
  联动到设备行的函数 ⇒ ⇒ 但它第一行就 `if record_type != "PipingResult": return 0`
  ⇒ ⇒ ⇒ **只处理 PIPING**；
- ⇒ ⇒ 而 `EquipmentList.source_module` 的取值域里 **PIPING 不在
  `_MODULE_DISPATCH`**（`app/services/equip_list/source_resolver.py:36-45`
  只有 PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL）
  ⇒ ⇒ ⇒ **同步路径写不出 PIPING 的设备行** ⇒ ⇒ ⇒ 两条路**互不相交**
  ⇒ ⇒ ⇒ 传播函数在生产上**永远返回 0**；
- cron 侧（`app/workers/cia_tasks.py::scan_stale_incremental/full`）只调
  `engine.scan_stale()` ⇒ ⇒ 而 `scan_stale`（`cia_engine.py:125`）
  **只扫 `PipingResult`** 且**从不调** `propagate_to_equipment`
  ⇒ ⇒ ⇒ 定时任务**不触发**设备联动；
- `propagate_to_equipment` 的另一个入口 `mark_stale_then_propagate`（:475）
  只被 `app/api/v1/change_impact.py:323` 调用 ⇒ ⇒ ⇒ 即**手动**确认变更才联动；
- `scan_attempts` 参数默认 0 且**无任何调用方传值** ⇒ ⇒ ⇒ ADR-0025:15 的
  「CIA 扫描失败 3 次 ⇒ `actual_data_status=NEED_RECALC`」分支**永不触发**；
- `equip_list.auto_sync_enabled`（`app/services/system_setting_service.py:38`）
  是系统设置默认值 ⇒ ⇒ **零消费方**（全仓只有定义 + 前端 mock 一条）。

**后果**：批 A 做出来的「同步中」标记**忠实反映事实**（来源已变、设备未跟上）
⇒ ⇒ ⇒ 但由于传播链缺失，**设备行几乎永远是 CHECKED** ⇒ ⇒ ⇒ 标记要么
**不出现**（来源没变）要么**长期为真**（来源变了但没人把设备改成 STALE）
⇒ ⇒ ⇒ **不是「≤5 分钟窗口」**。

**建议**：① 先裁决「联动范围」—— 扩展 `propagate_to_equipment` 到 8 个模块
（把 `_MODULE_DISPATCH` 提成**共享真相源**），还是把设备行当**独立记录**
走 CIA；② 修完再谈「5 分钟窗口」；③ `scan_attempts` 由谁来传
（cron 得**真的**记录扫描次数）。

### TODO-240: ADR-0025 的**发布期**要求（等 CIA 扫描完成 / 声明接受窗口期）未实现 🟡

**证据**：

- `docs/adr/0025-equipment-eventual-consistency-window.md:14`
  「设备一览表（EQUIP_LIST）发布时必须等待 CIA 扫描完成**或显式声明接受窗口期**」；
  `:26`「设备一览表发布的 SPEC-P1 V1.3 §3.2.5 需声明窗口期」；
- ⇒ ⇒ ⇒ 这两条是**发布流程**要求（不是前端标记）⇒ ⇒ ⇒ 批 A（TODO-014）
  **只做前端标记** ⇒ ⇒ ⇒ **不在本批范围**（⇒ ⇒ ⇒ 登记在此，不假装做了）；
- ⇒ ⇒ ⇒ 且与 **TODO-238 耦合**：扫描链路本身**不触发**设备联动
  ⇒ ⇒ ⇒ 「等待扫描完成」现在**没有意义**。

**建议**：等 TODO-238 修完再落地发布期闸门（发布确认里显式列出
「本次发布接受的窗口期」）。

## TODO-206: `project_templates` 的**运营与发布流程**未定（谁建、怎么发布、怎么下架） 🟠

**来源**：2026-11-24 · plan-eng-review · P10-K 评审

**现状**（实测）：

| 事实 | 位置 |
|---|---|
| `ProjectTemplate` 挂 `config_assets`（**资产治理层**，有 DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE 状态机）| `pcs-backend/app/models/config_domain.py:194-224`（`asset_id` FK）|
| `ProjectTemplate.status` 默认 `"ACTIVE"` ⇒ **与治理状态机重复** | 同上 |
| `config_assets.asset_subtype` **没有** `PROJECT_TEMPLATE` 取值 | `config_domain.py:67-69` |
| **全仓没有任何 seed 往 `project_templates` 插行** | 实测 |
| 零 API 端点 · 零**生产**调用方（3 个测试文件在调）| 实测 |

⚠️ **2026-12-11 复核 —— 上表三处已过期**（**「仍未定」那部分不变**）：

- **`status` 默认值已不是 `"ACTIVE"`** ⇒ ⇒ ⇒ 现在是
  `ProjectTemplateStatus.DRAFT.value`（`config_domain.py:236`）
  ⇒ ⇒ ⇒ 且带 **CHECK** `ck_project_templates_status`（`config_domain.py:267` ·
  迁移 `alembic/versions/p10_006_project_wizard_fields.py:113`）
  ⇒ ⇒ ⇒ ⇒ 「与治理状态机重复」这条**在 DRAFT/PUBLISHED/OBSOLETE 这套 3 值词表下**
  **不成立** ⇒ ⇒ ⇒ 重复问题**只剩 `asset_id` 挂不挂 `config_assets` 那一半**。
- **「全仓没有任何 seed 插行」不成立** ⇒ ⇒ ⇒
  `pcs-backend/scripts/seed_project_templates.py` **就是那个写者**
  （`:272` 建行 · `:277` 与 `:289` 写 `PUBLISHED`）
  ⇒ ⇒ ⇒ 与下面「本批只有 seed 写 `PUBLISHED`」**一致** ⇒ ⇒ ⇒ 原表那行**自相矛盾**。
- **「零 API 端点」不成立** ⇒ ⇒ ⇒ 现在有 **2 个**：
  `app/api/v1/project_templates.py:49`（`GET /project-templates` · **只列 `PUBLISHED`**）
  与 `:68`（`POST /project-templates`）
  ⇒ ⇒ ⇒ ⇒ 仍是「**没有发布端点**」（发布仍只由 seed 做）⇒ ⇒ ⇒ **核心缺口不变**。

**✅ 已由 P10-K 定下的部分**（2026-11-25）：
- `ProjectTemplate.status` 词表化 = **`DRAFT` / `PUBLISHED` / `OBSOLETE`**（**3 值，不是 config 资产那套 5 态**）
- **本批模板不挂 `config_assets`**（`asset_id` 留空）⇒ ⇒ 「与治理状态机重复」这条**本批不解决**
- 端点 `GET /project-templates` **只列 `PUBLISHED`**；**本批只有 seed 写 `PUBLISHED`** ⇒ ⇒ **没有发布端点**
- ⚠️ 两库 `project_templates` 都是 **0 行** ⇒ ⇒ ⇒ 「已发布」**没有可参照的现状** ⇒ ⇒ ⇒ 本批 seed 是唯一的写者

**仍未定**：**谁能建模板 / 怎么发布 / 怎么下架 / 模板要不要走 `config_assets` 的审批** ⇒ ⇒ ⇒ 本条**保持开着**

**建议改法**：定一条模板运营流程（建模板的角色 · 发布是否走 `config_assets` 状态机 · `asset_subtype` 要不要加 `PROJECT_TEMPLATE` · 下架语义）⇒ ⇒ ⇒ 并**收敛 `ProjectTemplate.status` 与治理状态机的重复**（只留一个真相源）

**归属**：P10-K 后续批

---

---

## TODO-219: `TemplateService.render` 的 Jinja2 **autoescape=False**（bandit B701 高危）⇒ ⇒ 当前**不可达** ⇒ ⇒ 豁免登记 · 一旦接上端点必须先定策略 🟠

**来源**：2026-12-01 · P10-F · F4-T1（SAST 闸门扫出来的**唯一一条**高危）

**现状**：`app/services/template_service.py:48` 建 `Environment(undefined=StrictUndefined)`
⇒ ⇒ ⇒ bandit 判 `B701`（**HIGH**）⇒ ⇒ ⇒ 上下文值不转义 ⇒ ⇒ ⇒ 模板注入 = XSS。

⚠️ **为什么现在不修**（**可达性**判据 · D14 同款口径）：

- `grep -rn "TemplateService\|\.render(" pcs-backend/app/` ⇒ ⇒ ⇒ **只命中定义处**
  ⇒ ⇒ ⇒ `app/` 下**零调用方**（全仓只有 `tests/services/test_template_service.py` 调它）
  ⇒ ⇒ ⇒ **没有任何 HTTP 端点能触发它** ⇒ ⇒ ⇒ 高危**当前不可达**。
- 打开 `autoescape=True` 是**产品语义变更** ⇒ ⇒ ⇒ 模板产出到底是
  「**纯文本**（报告正文）」还是「**HTML**」至今**没有定义**
  ⇒ ⇒ ⇒ 开了会把 `P&ID` 变成 `P&amp;ID` ⇒ ⇒ ⇒ 连现有断言都过不了
  ⇒ ⇒ ⇒ ⇒ 那是**产品口径**，不是扫描项 ⇒ ⇒ ⇒ F4 不顺手改产品代码 ⇒ ⇒ ⇒ 登记。

**豁免落点**：`scripts/sast_exemptions.json`（唯一真相源）⇒ ⇒ ⇒ 条目挂着**本条**。

**要做的**（触发条件 ⇒ ⇒ 一旦 `render` 被接上端点**立刻**做）：

1. 先裁「模板产出是文本还是 HTML」⇒ ⇒ ⇒ 文本 ⇒ ⇒ ⇒ 显式 `autoescape=False` **并写清理由**
   （bandit 仍会报 ⇒ ⇒ ⇒ 那时改用 `# nosec B701` + 注释说明）
   ⇒ ⇒ ⇒ HTML ⇒ ⇒ ⇒ `autoescape=select_autoescape(...)`。
2. 做完 ⇒ ⇒ ⇒ **删掉豁免**（`scripts/check_sast.py` 的 C2 会逼你删 —— 豁免不许囤积）。

**归属**：下一个把「模板渲染」接上端点的批（**触发即做**，不是「有空再做」）

---

## TODO-141: 全量测试迁移到 `strict_client`（守卫测试的唯一入口） 🟡

**现状**（2026-11-11 · P9B-4 紧急批次的遗留）：默认的 `client` fixture 把项目
守卫 **mock 成永远 True** ⇒ 「端点缺项目守卫」这类缺陷在它上面**一个都测不出来**
⇒ 守卫测试**必须**用 `strict_client`（不 mock 守卫 + 需先 `grant_project`）。

⚠️ **风险**：新写的用例若图省事用 `client` ⇒ 守卫缺陷**静默通过**。

⚠️ **2026-12-11 复核 —— 前提已被批 S2m 推翻**（**口径保留 · 任务缩小**）：

- **「默认 `client` 把守卫 mock 成永远 True」已不成立** —— 批 S2m 路线 D 改了
  `tests/conftest.py`：默认 `client`（`:273`）**真跑守卫**
  ⇒ ⇒ ⇒ 无权时**自动补一条 `UserProject` 授权行**
  （`role=DESIGNER` · `granted_by=None` · **不 commit** · 已有行**含 revoked** 一律不动）
  ⇒ ⇒ ⇒ ⇒ **「守卫缺陷在默认 client 上静默通过」这个前提没了**。
- ⇒ ⇒ ⇒ **但口径不变**：**断言「无权 ⇒ 404」的用例必须用 `strict_client`（`:723`）
  或显式 opt-out（`no_auto_grant` fixture · `:684`）**
  ⇒ ⇒ ⇒ 否则默认 client 会**替你补授权** ⇒ ⇒ ⇒ 断言**测的是自动补的行**，不是守卫。
  （这条路已被 **`TODO-128`** 闭掉 · 批 S2m · 路线 D + 前向棘轮。）
- ⇒ ⇒ ⇒ ⇒ **本条剩下的动作**：「把**带项目维度的**用例迁到 `strict_client`」
  与「加一条**架构守卫**（新写的 `tests/api/v1/**` 里出现 `client` 须显式写明理由）」
  —— 前者是**搬迁**，后者是**自动化** ⇒ ⇒ ⇒ **两者都还没做**。

**建议改法**（下一批）：
- 逐步把**带项目维度的**用例迁到 `strict_client`；
- 或加一条**架构守卫**：新写的 `tests/api/v1/**` 文件里若出现 `client` fixture ⇒
  需显式写明理由（白名单 + 理由）。

⇒ 归属：独立技术债（不进本批）。

**本批登记（2026-12-13 · 批 2 · TODO-141 的一半已落）**：

⚠️ **本条**仍开着**（不能诚实关闭**）——「全量迁移」在本批**没做完**：

| 半边 | 状态 |
|---|---|
| **架构守卫**（自动化） | ✅ **已落** —— `pcs-backend/tests/api/v1/test_client_fixture_usage_guard.py` |
| **搬迁**（把带项目维度的用例迁到 `strict_client`） | 🟡 **部分**（本批迁了 **9** 个文件 ⇒ 剩 **102** 个 = 棘轮基线） |

- **架构守卫**的口径（**不用「白名单」· 用**文件内**理由**）：
  每个 `tests/api/v1/**` 里用 `client` fixture 的文件**必须**带一行
  `# client-ok: <理由>`（理由长度有下限 ⇒ 空话不算）⇒ ⇒ ⇒ **改代码的人
  看得见**自己动了口径 ⇒ ⇒ ⇒ 不需要名单，也不会「名单腐化」。
- **棘轮**：`CLIENT_FILE_BASELINE = 102`（= 本批迁完后的**实际**用量）
  ⇒ ⇒ ⇒ **只许降不许涨** ⇒ ⇒ ⇒ 新文件带理由引入 `client` 也会红
  ⇒ ⇒ ⇒ 「逐步收敛」不会「反弹」。
- **守卫自带自检**（`_自检_扫描器能认出违规样本`）⇒ ⇒ ⇒ 改坏扫描器 ⇒ 自检红
  ⇒ ⇒ ⇒ 免得「守卫悄悄扫不到任何东西 ⇒ 恒绿」。
- **判据用 AST**（不是正则）⇒ ⇒ ⇒ 注释 / docstring 里提到 `client` **不算**
  ⇒ ⇒ ⇒ 守卫**没法被「加行注释绕过」**。
- **本批已迁的 9 个文件**（物流家族 · 项目维度最重的那一族）：
  `test_stream_list_filters` · `test_stream_list_reference_count` ·
  `test_stream_atmosphere_exposure` · `test_stream_composition_sum` ·
  `test_stream_source` · `test_stream_payload_named_models` ·
  `test_streams_properties_endpoints` · `test_streams_update_status_restriction` ·
  `test_streams_delete_reference_blocking`
  ⇒ ⇒ ⇒ 迁移形态：`client` → `strict_client` + 新 fixture `grant_actor_project`
  （**按用户名**授权 ⇒ 复用生产的 `derive_user_id` 单点派生）
  ⇒ ⇒ ⇒ 这些端点的**项目守卫是真的**（迁移前被自动补授权**掩盖**着）。
- ⚠️ **搬迁为什么不能「一把梭」**：每个文件的**主体 × 项目**对应关系是
  **逐个测试**的知识（多主体文件里还有「A 看不见 B」这种断言 ⇒ 乱授权会
  **把断言改掉**）⇒ ⇒ ⇒ ⇒ 本批只迁**形状一致**的（单主体 · 单项目）文件
  ⇒ ⇒ ⇒ 剩下的**逐个文件**处理。

**本批关闭（2026-12-16 · 裁决实施批 E · Task 0）**：

- **搬迁做完了** —— `tests/api/v1/**` 里用 `client` 的文件 **102 → 3**：
  - 剩余 3 个**都带 `# client-ok:` 理由** ⇒ ⇒ ⇒ **不是漏网**：
    `test_client_auto_grant.py`（**本文件就是 `client` 的规格测试**）·
    `test_metrics_endpoint.py` · `test_strict_client_fixture.py`。
  - **棘轮** `CLIENT_FILE_BASELINE = 3`（**只许降不许涨** ⇒ 反弹会红）。
- **每个迁走的用例都显式声明自己的项目授权** ⇒ ⇒ ⇒ 不再依赖 `client` 的
  **自动补授权** ⇒ ⇒ ⇒ 断言测的是**授权矩阵**，不是自动补出来的行。
  - 用**按用户名**授权的：`grant_actor_project`（复用生产 `derive_user_id` 派生）
  - ⚠️ **JWT 里带 `user_id` claim**（不是派生 uuid）的用例 ⇒ 必须用
    **`grant_project(user_id, project_id)`** ⇒ ⇒ ⇒ 否则授权行挂错人 ⇒ 用例恒 404。
- ⚠️ **`client` fixture 本身没删** —— 非项目维度的用例仍用它 ⇒ ⇒ ⇒
  本条收口的范围是「`tests/api/v1/**` 里**断言项目权限**的用例」，
  不是「仓里零 `client`」。
- ⚠️ **口径订正**：本条标题写的「**全量测试**迁移」**名不副实** ——
  收口范围是 **`tests/api/v1/**`**（`tests/services/**` 等**未动**）。
  ⇒ ⇒ ⇒ 本条按「`tests/api/v1/**` 已收口 + 棘轮锁死」关闭；
  其余目录若将来要收，另立条目。

## TODO-314: 模板治理面（建 / 提交 / 审批 / 发布 / 下架）**无前端入口** 🟡

**证据**（2026-12-15 · 批 E 落地）：批 E 新增 5 个端点
（`POST /project-templates` + `/{id}/{submit|approve|publish|obsolete}`）
⇒ ⇒ ⇒ **全部只有 API** ⇒ ⇒ ⇒ 前端**没有任何入口**（`pcs-frontend/src/pages/` 下
无模板治理页）⇒ ⇒ ⇒ 运营人员**只能手工调 API**。

⚠️ **为什么不在本批做** —— 前端治理台 = **一整个页面**（列表 + 5 个动作 + 状态徽标
+ 错误码分流）⇒ ⇒ ⇒ 属于**前端批** ⇒ ⇒ ⇒ 本批只登记。

**归属**：前端批（可与 `TODO-312`「设备一览表发布动作无前端入口」合并做）。

## TODO-317: `AssetResponse` **无 `asset_subtype`** 🟢

**证据**（2026-12-15 · 批 E）：`config_assets.asset_subtype` 列**存在**（批 E 新增了取值
`PROJECT_TEMPLATE`）⇒ ⇒ ⇒ 但 `AssetResponse` schema **没有这个字段** ⇒ ⇒ ⇒
前端拿到资产列表**分不出资产子类** ⇒ ⇒ ⇒ 模板资产与其它资产**长得一样**。

⚠️ **为什么不在本批补** —— 加字段 = **改响应契约**（`openapi-baseline.json` 要滚）
⇒ ⇒ ⇒ 属**前端可见的契约变更** ⇒ ⇒ ⇒ 应当与 `TODO-314`（模板治理前端入口）
**一起做**（前端要按子类分视图 ⇒ 就需要这个字段）。

**归属**：前端批（与 `TODO-314` 合并）。

---

## TODO-319: 批末闸门的「绿」可能是「**跳过换来的**」🟠

**证据**（2026-12-16 · 裁决实施批 E）：默认车道**前 3 轮**的「绿」里，
`tests/api/v1/test_edit_lock_api.py` 的 **8 个用例**一直是 **`pytest.skip`**
⇒ ⇒ ⇒ 理由是它们的 `lock_service` 夹具要 ping **真 Redis**，而当时 Redis **没起**
⇒ ⇒ ⇒ 也就是说：**那 8 条从来没真跑过** ⇒ ⇒ ⇒ 绿灯**不携带信息**。
⇒ ⇒ ⇒ Redis 一起来（`docker compose up`），它们第一次真跑 ⇒ ⇒ ⇒ 集体 404
（`TODO-141` 夹具迁移漏补授权）⇒ ⇒ ⇒ 暴露「绿得可疑」。

⚠️ **为什么这是流程级问题** —— `CLAUDE.md` 的批末闸门要求「**车道逐条列名 +
每条写「跑没跑 + 多少 passed」**」⇒ ⇒ ⇒ 但**「多少 passed」这一项在有 skip 时
仍然看不出「该跑的没跑」** ⇒ ⇒ ⇒ 缺口在于：**没人核对 skip 数**。

⇒ ⇒ ⇒ **三条修法**（**待采纳**）：
① 批末闸门的车道结论里**必须写 skip 数**，且与上批**对比**（skip 变少 = 有用例
从「跳过」变成「跑过」⇒ 那是**加覆盖**，不是退化）；
② **外部服务先起再跑车道**（Redis / PG / LDAP）⇒ ⇒ ⇒ 「服务没起 ⇒ skip」
应当在批末被当作**红灯**而不是绿灯；
③ 车道脚本（`scripts/pytest_pg.sh`）**已经** fail-closed 掉了「全 skip」与
「部分 skip」（P10-B 评审 #16）⇒ ⇒ ⇒ **默认车道缺同款闸** ⇒ ⇒ ⇒ 可比照补。

⚠️ **同时暴露的第二条纪律** —— `client` → `strict_client` 的夹具迁移
**不能只改夹具名** ⇒ ⇒ ⇒ 每个带项目维度的请求都要**逐例**补 `UserProject` 授权
⇒ ⇒ ⇒ 批量改名**必漏**（批 E 漏了 **6** 个文件 ⇒ `bug-2389` / `bug-2391` / `bug-2392`）。

**归属**：流程改进（改 `CLAUDE.md` 的批末闸门清单 + 默认车道的 skip 闸）。

---

## TODO-320: `tests/services/**` 等目录**仍可用** `client` 🟢

**证据**（2026-12-16 · 裁决实施批 E 收口 `TODO-141` 时实测）：`TODO-141` 的
收口范围是 **`tests/api/v1/**`** ⇒ ⇒ ⇒ 那些文件用 `client` 的数量 **102 → 3**
（3 个都带 `# client-ok:` 理由）⇒ ⇒ ⇒ **棘轮锁住那一族**
⇒ ⇒ ⇒ 但 **`tests/services/**` 等目录**没动 ⇒ ⇒ ⇒ 那些文件**仍拿到
「自动补授权」的 `client`** ⇒ ⇒ ⇒ **它们测不出「端点缺项目守卫」**。

⚠️ **为什么不本批一起做** —— `tests/services/**` 大多是**服务层**用例
（不经 HTTP ⇒ ⇒ ⇒ 多数**本来就不需要**项目授权）⇒ ⇒ ⇒ 逐个文件判「要不要迁」
需要**逐例**核对 ⇒ ⇒ ⇒ 是一批独立的工时 ⇒ ⇒ ⇒ 不塞进批 E。

**归属**：技术债（与 `TODO-141` 同族 · 可与 `TODO-141` 的后续批一起做）。

---

## TODO-315: `projects.customer_approval_attachment_required` **无消费者** 🟡

**证据**（2026-12-15 · 批 E）：批 E 的代录闸（裁决 E6）**只接 `proxy_allowed`** ⇒ ⇒ ⇒
`customer_approval_attachment_required` 这一列**至今无任何读取点**。

⚠️ **为什么不接**（裁决 E6 的理由）—— 代录端点的**凭证附件是请求体必填字段**
⇒ ⇒ ⇒ 那个开关在代录路径上**恒真** ⇒ ⇒ ⇒ 接它 = 改请求模型（把它变成可选）
⇒ ⇒ ⇒ **越出本批范围**（且会让「附件必填」这条既有不变量变松）。

⚠️ **两条出路**（**待裁**）：① 删列（它没有语义价值）⇒ ② 接线（附件变可选 ⇒ 需产品定
「不许附凭证时怎么办」）。

**归属**：产品裁决（同 `TODO-206` / `TODO-299` 一类）。

## TODO-321: 模板治理页**没暴露** `DRAFT→作废` / `APPROVED→作废` 两个动作 🟡

**证据**（2026-12-16 · 裁决实施批 F · `TODO-314` 收口时实测）：

- 后端状态机（`ProjectTemplateGovernance`）允许 **5 个转移**：
  `DRAFT→提交` · `PENDING→审批` · `APPROVED→发布` · `PUBLISHED→下架`
  · **以及** `DRAFT→作废` · `APPROVED→作废`（作废 = 放弃而不是发布）；
- 前端 `src/pages/config/ProjectTemplatePage.tsx` 的动作图
  （`NEXT_ACTION`）**只映射 4 条** ⇒ ⇒ ⇒ **`DRAFT→作废` / `APPROVED→作废`
  在治理页上**点不到**** ⇒ ⇒ ⇒ 一个「建错了、不打算要」的 `DRAFT` 模板
  ⇒ ⇒ ⇒ **只能等它被提交后走 `PUBLISHED→下架`**（或直接手工 curl）；
- ⚠️ 这**不是缺陷** —— 是本批的**有意取舍**（页首 docstring 里写明了）
  ⇒ ⇒ ⇒ 但**它是功能缺口** ⇒ ⇒ ⇒ 登记为待补 ⇒ 补的时候**不用改契约**
  （端点已在 ⇒ 只是前端多映射两条）。

**归属**：前端补齐（**零契约变更**）⇒ ⇒ ⇒ 可与下一次配置面改动一起做。

---

## TODO-322: `AssetListPage` 的「编辑」按钮是**死 prop**（`onEdit` 调用方没传） 🟢

**证据**（2026-12-16 · 裁决实施批 F · `TODO-317` / 配置资产接线时实测）：

- `src/pages/config/AssetListPage.tsx` 的 `Props` 里声明了
  `onEdit?` / `onApprove?` / `onVersion?` 三个回调 ⇒ 行操作里有「编辑」按钮
  ⇒ ⇒ ⇒ 点它 ⇒ `onEdit?.(row)` ⇒ **调用方没传 ⇒ 点了什么也不发生**；
- ⚠️ `onApprove` / `onVersion` 是**既有**的死 prop（批 F 之前就在）
  ⇒ ⇒ ⇒ 批 F 把「审批 / 发布 / 下架」**直接接到 API**（`src/api/configAssets.ts`）
  ⇒ ⇒ ⇒ **不再依赖** `onApprove` ⇒ ⇒ ⇒ 但 `onEdit` 这一条**还留着**；
- 处置口径：**要么**把「编辑」接到真实的编辑入口（**当前没有编辑端点**
  ⇒ ⇒ ⇒ 要么**先把按钮藏掉**）⇒ ⇒ ⇒ **不许**留一个「点了没反应」的按钮。

**归属**：前端清理（一行删除 or 接一个真入口）⇒ ⇒ ⇒ 低优先级。
---

## TODO-326: mock 与后端状态机 / 错误码**没有跨语言对表测试** 🟡

**证据**（2026-12-16 · 裁决实施批 F · 评审 MEDIUM #8）：

- 前端 mock 的状态机是**手抄**后端 `ConfigStateMachine.TRANSITIONS` /
  `DOUBLE_SIGNOFF_CATEGORIES` / `record_approval` 的 ⇒ ⇒ ⇒ **没有任何测试**
  把两边**对表** ⇒ ⇒ ⇒ 抄错时**两边都绿**；
- ⚠️ 批 F 评审实测**已经抄错过四处**（401 域码 · 双段签 · 信封字段 ·
  obsolete 来源态）⇒ ⇒ ⇒ 每次都要靠**人工评审**才发现 ⇒ ⇒ ⇒ 不可持续；
- 守卫侧同类：`tests/api/v1/test_client_fixture_usage_guard.py` 早先只测
  `_uses_client_fixture` / `_marker_reason` 两个纯函数 ⇒ ⇒ ⇒ **从不校验扫描根**
  ⇒ ⇒ ⇒ 「扫描根错一级」这种缺陷**CI 抓不到**（本批已补 `test_自检_扫描根是整个tests树`
  ⇒ ⇒ ⇒ 但那是**一次性**的形状断言 ⇒ ⇒ ⇒ 不是**对表**）。

**建议修法**（两条，各自独立）：

1. **后端导出一份 JSON 快照**（状态机 + 双段签类别 + 各端点的错误码表）
   ⇒ ⇒ ⇒ 前端测试**消费**那份快照 ⇒ ⇒ ⇒ 抄错就红；
2. 或者退一步：前端测试**读后端源码**解析出 `TRANSITIONS` 字面量 ⇒ ⇒ ⇒
   不用新增导出（但耦合源码路径）。

⚠️ **为什么本批不修**：要动**后端**（新增导出或解析脚本）+ **前端**测试基线
⇒ ⇒ ⇒ 越出本批范围（批 F = 前端治理批）⇒ ⇒ ⇒ 登记。

**归属**：跨语言契约测试（后端导出 + 前端消费）⇒ ⇒ ⇒ 可与**下一批**前端小批合并。

---

## TODO-323: MSW mock 的**配置资产**没有 `asset_subtype` ⇒ dev 新列恒显「—」 🟢

**证据**（2026-12-16 · 裁决实施批 F · 浏览器回归时实测）：

- `src/mocks/seed/config.ts::seedAssets` 的 5 条资产**没有** `asset_subtype` 字段
  ⇒ ⇒ ⇒ 前端 `AssetListPage` 的「子类」列（`row.asset_subtype ?? '—'`）
  ⇒ ⇒ ⇒ **dev 环境 5 行全显「—」**；
- ⚠️ 后端**真**数据里 `asset_subtype` 有 4 个取值在用：`PROJECT_TEMPLATE`
  （项目模板 · 批 E 的 E2 裁决）· `PIPE_CLASS` · `STREAM_SYMBOL` ·
  `PIPE_CODE_TEMPLATE` ⇒ ⇒ ⇒ 其余类别（公式 / 系数表 / 模板文件）**本就是 null**
  ⇒ ⇒ ⇒ 「—」**不是 bug**，是**契约的正常形状**；
- ⚠️ 但 mock 的 `category` 分配与真实语义**本来就对不上**（mock 把「乙烯装置
  项目模板」放在 `CATEGORY_5` · 把「ASME B31.3 标准数据库」放在 `CATEGORY_1`
  ⇒ ⇒ ⇒ 真实是 `CATEGORY_1` = 项目模板）⇒ ⇒ ⇒ **不能只补 `asset_subtype`**
  ⇒ ⇒ ⇒ 否则等于把矛盾**固化**进 mock；
- ⇒ ⇒ ⇒ 要修就**一起**修：mock 的 `category` 与 `asset_subtype` 两列
  ⇒ ⇒ ⇒ 按真实语义对齐（**仅 dev 种子数据** ⇒ 零契约变更）⇒ ⇒ ⇒
  修完 dev 的「子类」列才有内容。

**归属**：前端 mock 保真（**仅种子数据** ⇒ 零契约变更）⇒ ⇒ ⇒ 低优先级。

---

## TODO-302: ADR-0025「`audit_logs` 记录**每次扫描完成**」⇒ 实现**稳态零审计行** 🟡

**证据**：

- ADR-0025：「`audit_logs.action=CIA_NOTIFIED` … 记录**每次扫描完成**」；
- ⇒ ⇒ ⇒ 实现（`app/services/cia_engine.py::_record_scan_outcome`）**只在**
  「失败」或「有未复位失败时的成功」写行 ⇒ ⇒ ⇒ **稳态（无失败）零审计行**；
- ⇒ ⇒ ⇒ 理由：5 分钟一档 × N 台 ⇒ 每轮每台一行 ⇒ 审计表**暴涨**
  ⇒ ⇒ ⇒ 且「每次扫描完成」在语义上是**噪声**（没有信息量）。

**要做什么**：ADR 修订措辞 ⇒ 「记录**失败**与**失败后的复位**」，别写「每次扫描完成」。

↪️ **已关闭**（2026-12-16 · 裁决实施批 H · commit `967e2303`）
⇒ ⇒ ⇒ 处置 = **ADR-0025 追加「修订记录」小节**（ADR-0002：ADR 记历史 ⇒ **不重写正文**）
⇒ ⇒ ⇒ 新措辞 = 「只记**失败**与**失败后的复位**」⇒ ⇒ ⇒ 并引实现处
`app/services/cia_engine.py::_record_scan_outcome`（`reason=SCAN_FAILED` / `PROPAGATED` /
稳态零审计行）⇒ ⇒ ⇒ **零代码变更**。

## TODO-303: ADR-0025 写的 `remarks="SCAN_FAILED"` ⇒ `audit_logs` **无 `remarks` 列** 🟡

**证据**：

- ADR-0025 原文：`audit_logs.action=CIA_NOTIFIED` + `remarks="SCAN_FAILED"`；
- ⇒ ⇒ ⇒ `audit_logs` 的列是 `audit_id` / `user_id` / `action` / `resource_type` /
  `resource_id` / `ip` / `user_agent` / `request_id` / `detail_json` / `occurred_at`
  ⇒ ⇒ ⇒ **没有 `remarks`**；
- ⇒ ⇒ ⇒ 实现落 `detail_json.reason="SCAN_FAILED"`（另带 `seq` / `scan_attempts`）
  ⇒ ⇒ ⇒ 语义等价。

**要做什么**：ADR 措辞修订 ⇒ `remarks` ⇒ `detail_json.reason`（并说明 `seq` /
`scan_attempts` 两个新增键）。

↪️ **已关闭**（2026-12-16 · 裁决实施批 H · commit `967e2303`）
⇒ ⇒ ⇒ 处置 = **ADR-0025 追加「修订记录」小节** ⇒ ⇒ ⇒ 新措辞 =
`detail_json.reason="SCAN_FAILED"`（另带 `seq` / `scan_attempts`）⇒ ⇒ ⇒
**零代码变更**（`audit_logs` 表**不动** ⇒ ⇒ ⇒ 无迁移）。

## TODO-310: ADR-0025 的 **SPEC 引用漂移**（P1 V1.3 §3.2.5 在仓内不存在）⇒ 需 ADR 措辞修订 🟢

**证据**（裁决实施批 D · 2026-12-15）：

- ADR-0025 `:26` 写「设备一览表发布的 **SPEC-P1 V1.3 §3.2.5** 需声明窗口期」；
- 实测：P1 当前版本 **V1.2** · P1 `:309` = 「**3.2.5 工作区管理**」·
  「设备一览」在 P1 里 **0 命中** ⇒ ⇒ ⇒ ADR 引用的章节**不存在**；
- 实际对应：SPEC **P8 `:157`**（设备一览表 XLSX）+ **P7 `:189`** / **P8 `:165`**
  （交付物签署发布）；
- 逐条核对见 `docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md` §1；
- ⚠️ **另有一处措辞漂移**（评审 H-4 · 2026-12-15）：ADR `:13` 的「**最长 5 分钟
  （cron 兜底周期）**」说的是 **CIA 传播窗口的容忍度**
  ⇒ ⇒ ⇒ 而实施计划 D3 把同一个「≤5 分钟」当成了「**声明窗口期的长度上限**」
  ⇒ ⇒ ⇒ 实现里 `MAX_WINDOW_SECONDS = 300` 的**依据在 ADR 里没有字面出处**
  ⇒ ⇒ ⇒ 改 ADR 时要**一并写明**「声明窗口期上限 300 秒」这条口径。

**归属**：文档批（可与 `TODO-302/303` 一并做 · **改 ADR 措辞**）

↪️ **已关闭**（2026-12-16 · 裁决实施批 H · commit `967e2303`）
⇒ ⇒ ⇒ 处置 = **ADR-0025 追加「修订记录」小节** ⇒ ⇒ ⇒ ① SPEC 引用改指
**P8 `:157`** / **P7 `:189`** / **P8 `:165`** ⇒ ⇒ ⇒ ② 补「声明窗口期上限 **300 秒**」
字面口径 ⇒ ⇒ ⇒ **零代码变更** ⇒ ⇒ ⇒ ⚠️ **`spec/` 原件未动**（照规矩：
SPEC 修订另出 `docs/PCS-NOTE-SPEC-*.md` ⇒ ⇒ ⇒ 本次只改 ADR 措辞）。

## TODO-324: 默认车道**失败路径**不落 skip 明细 ⇒ 失败提示指向**空文件** 🟢

**证据**（2026-12-16 · 裁决实施批 F · 批末闸门实测）：

- `pcs-backend/scripts/pytest_default.sh` 的执行顺序是
  「跑 pytest ⇒ **先判 `rc != 0` 就退出** ⇒ 才把 `SKIPPED` 明细写进
  `.tmp/default_lane_skips.txt`」⇒ ⇒ ⇒ **只有车道全绿时才有明细**；
- ⚠️ **skip 预算超了**那条失败分支里，脚本打印
  「⇒ ⇒ ⇒ skip 明细：`.tmp/default_lane_skips.txt`」⇒ ⇒ ⇒ **那个文件是空的**
  （或是**上一轮**的残留）⇒ ⇒ ⇒ **提示指向了一份不存在的证据**；
- ⚠️ 好在 `pytest -rs` 的 `SKIPPED` 行**在失败时也会被 echo 出来**（脚本在
  `rc != 0` 分支 `echo "$out"`）⇒ ⇒ ⇒ 信息**没丢**，只是**没落盘**；
- ⇒ ⇒ ⇒ **修法**（一行）：把 `grep -E '^SKIPPED' <<<"$out" > "$SKIP_DETAIL"`
  **挪到 `rc` 判定之前** ⇒ ⇒ ⇒ 失败路径也落盘 ⇒ 提示不再指向空文件。

**为何本批不修**：改了脚本 ⇒ ⇒ ⇒ **默认车道的证据作废**（要重跑 21 分钟）
⇒ ⇒ ⇒ 而这条是**失败路径**的**LOW** 瑕疵 ⇒ ⇒ ⇒ 按批末闸门口径
（**MEDIUM/LOW 登记延后**）⇒ ⇒ ⇒ 留到下一次动这个脚本时顺手修。

**归属**：后端脚本（一行挪位 + 守门测试补一例「失败也落盘」）。

↪️ **已关闭**（2026-12-16 · 裁决实施批 H · commit `1deff4e6`）
⇒ ⇒ ⇒ ① `scripts/pytest_default.sh` 的 skip 明细落盘**挪到任何 `rc` 判定之前**
⇒ ⇒ ⇒ ② 明细路径可覆盖（`DEFAULT_LANE_TMP_DIR` · 守门测试用 `tmp_path`）
⇒ ⇒ ⇒ ③ 守门测试 `tests/scripts/test_pytest_default_gate.py::
test_skip_detail_is_persisted_on_failure`（假 `uv` ⇒ 造「收集成功 + 运行失败 + SKIPPED 行」）
⇒ ⇒ ⇒ 默认车道 **+1** 用例（7836 ⇒ **7837**）。

---

## TODO-325: 治理页路由**无前端角色守卫** ⇒ dev 的 mock 对非 SYSTEM_ADMIN 也返数据 🟢

**证据**（2026-12-16 · 裁决实施批 F · 浏览器回归时实测）：

- 裁决 #5 = 「本批**只对 SYSTEM_ADMIN 开放**」⇒ ⇒ ⇒ 实现是**菜单隐藏**
  （实测：mock 用户 alice / DESIGNER 的侧边栏**没有**「模板治理」项）
  ⇒ ⇒ ⇒ **但路由 `/config/project-templates` 没有前端守卫**
  ⇒ ⇒ ⇒ 手敲 URL 仍能进页面；
- ✅ **生产没有数据泄露**：`GET /api/v1/admin/project-templates` 后端
  `require_roles(user, "SYSTEM_ADMIN")` ⇒ ⇒ ⇒ 非管理员得 **403**（不是空列表）；
- ⚠️ **但 dev 的 mock 不认角色**（`isAuthed` 只看有没有 Bearer）⇒ ⇒ ⇒
  在 dev 里 **DESIGNER 也能看到整张治理表** ⇒ ⇒ ⇒ **「替身比被测物更宽容」**
  ⇒ ⇒ ⇒ dev 与生产**表现不一致**（生产是 403 错误页，dev 是完整表格）；
- ⚠️ **这不是批 F 引入的新形态** ⇒ ⇒ ⇒ 仓内既有约定就是
  「**前端隐藏菜单 + 后端鉴权**」（`/admin/users` · `/admin/system-settings`
  · `/audit/logs` **都**没有路由级守卫）⇒ ⇒ ⇒ 本批**沿用**了该约定。

**归属**：前端（要么给治理路由加角色守卫 · 要么让 mock 认角色）⇒ ⇒ ⇒ 低优先级
⇒ ⇒ ⇒ **改动要么动路由（影响既有约定）· 要么动 mock（影响全部 admin 端点）**
⇒ ⇒ ⇒ 都**不是一行**⇒ ⇒ ⇒ 与下一次「admin 面」改动合并做。

↪️ **已关闭**（2026-12-16 · 裁决实施批 H · commit `c0cb00d2` · **人裁「mock 认角色 · 治本」**）
⇒ ⇒ ⇒ ① 新增 `src/mocks/auth.ts`：`mock-login` 签发的 token = **`mock-jwt-token:<用户名>`**
⇒ ⇒ ⇒ ② mock 从 token **认 actor** ⇒ ⇒ ⇒ 治理 5 端点 + `/admin/users` 4 端点
照后端 `require_roles(user,"SYSTEM_ADMIN")` 判 **401 `MISSING_BEARER`** /
**403 `ROLE_FORBIDDEN`** ⇒ ⇒ ⇒ ③ `/auth/me` 不再硬编码 alice ⇒ ⇒ ⇒
**零契约变更**（只改 dev mock 通道）⇒ ⇒ ⇒ ④ 守门测试
`tests/mocks/mockRoleGuard.test.ts`（3 例）+ `projectTemplateTransitions.test.ts` 增 403 例
⇒ ⇒ ⇒ 前端 vitest **+1 file / +4 tests**（157/1355 ⇒ **158/1359**）
⇒ ⇒ ⇒ 浏览器实测：alice 打治理端点 = **403 `ROLE_FORBIDDEN`** · dan = **200** ·
治理动作 `POST …/obsolete` 仍 **200** ⇒ ⇒ ⇒ **「替身不再比被测物宽容」**。

## TODO-284: `data_lineage.source` 的**列注释词表失真**（且该列无 Enum 无 CHECK） 🟡

**证据**（2026-12-11 · 批 A1 实测 · 裁决 10 条时顺带查出来的漂移）：

`pcs-backend/app/models/system.py:50-53` 的 `DataLineage.source` 列：

```python
source: Mapped[str] = mapped_column(
    String(30),
    comment="USER/AI/UPLINK/IMPORT/REPLAY",
)
```

⚠️ **注释里列的 5 个值，与实际写入的值对不上**：

| 值 | 注释里有？ | 实际谁在写？ |
|---|---|---|
| `USER` | ✅ | `app/services/lineage.py:268`（`src_list or ["USER"]` · **装饰器默认**）⇒ ⚠️ 但 `@lineage` 装饰器在 `app/` **零使用** ⇒ ⇒ ⇒ **实际不可达** |
| `AI` | ✅ | `app/services/lineage.py:271`（`lineage_ctx(sources=(...))` 传入）⇒ ⚠️ `lineage_ctx` 在 `app/` **零外部调用** ⇒ ⇒ ⇒ **实际不可达** |
| `CALC` | ❌ | `app/services/calc_lineage.py:275`（**计算血缘的主路径**） |
| `CIA` | ❌ | `app/services/cia_engine.py:190`（CIA 引擎） |
| `UPLINK` | ✅ | **零写入方**（全仓无） |
| `IMPORT` | ✅ | **零写入方**（全仓无） |
| `REPLAY` | ✅ | **零写入方**（全仓无） |

⇒ ⇒ ⇒ **注释里 5 个值有 3 个没人写**（`UPLINK` / `IMPORT` / `REPLAY`）
⇒ ⇒ ⇒ **实际在写的 `CALC` / `CIA` 两个值不在注释里**
⇒ ⇒ ⇒ ⚠️ **2026-12-12（批 A2）复核 —— 再追一层「可达性」**：注释里的 `USER` / `AI`
虽然**有写入方** ⇒ ⇒ ⇒ 但那两个写入方**都在装饰器路径上** ⇒ ⇒ ⇒ 而 `@lineage` 装饰器
与 `lineage_ctx` 在 `app/` **都是零使用** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **真正在写库的只有 `CALC` / `CIA`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **偏离比原判更彻底**：不是「3 个没人写」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而是「**5 个值只有 2 个真在写** · 且那 2 个恰好都不在注释里」
⇒ ⇒ ⇒ 而 `CALC` 恰恰是**最常见**的那条路径（每次计算落库都写它）
⇒ ⇒ ⇒ ⇒ 看注释的人会以为「计算产生的血缘没有 source」。

⚠️ **该列既无 `Enum` 也无 `CHECK`**（`String(30)` 裸串）
⇒ ⇒ ⇒ ⇒ 任何拼错的 `source` 都会**静默入库** ⇒ ⇒ ⇒ 出错时**查不出来**
⇒ ⇒ ⇒ 与 TODO-046「其它表的裸串词表尚未系统排查」是**同一个病**。

⚠️ **为什么本批不直接改**：`comment=` 属于 **SQL 列注释**
⇒ ⇒ ⇒ 改它 = **改 schema** ⇒ ⇒ ⇒ 要写 alembic 迁移
⇒ ⇒ ⇒ ⇒ 与 `TODO-283` 的第 ② 半是**同一类代价** ⇒ ⇒ ⇒ **留迁移批**最省事。

**待办**（① ② 两半）：

① **词表对齐** —— 注释改成**实际在写的值**
⇒ ⇒ ⇒ ⇒ ⚠️ **2026-12-12 复核后**：真正在写的是 **`CALC` / `CIA`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （`USER` / `AI` 是**装饰器路径**的默认值 · 当前不可达）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要么**按现状（`CALC` / `CIA`）改注释，
**要么**先裁词表再改
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 「未来会不会加 `UPLINK` / `IMPORT` / `REPLAY`」
仍没人裁 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **这个裁决要人做**（本批不裁）;
② **加约束**（`Enum` 或 `CHECK`）⇒ ⇒ ⇒ ⇒ 与 ① 同批（同一次迁移里做）。

**归属**：留迁移批（与 `TODO-283` ② / `TODO-206` 同批最省事）。

**本批登记（2026-12-12 · 批 A2）**：**留迁移批**（与 `TODO-283` ② 同批最省事）
⇒ ⇒ ⇒ ⇒ ⚠️ **不在本批改 ORM**（改 `comment=` 会被 alembic 的 `compare/comments.py`
判成漂移 ⇒ ⇒ ⇒ 要迁移 + **两库各跑一次 `alembic check`（独立进程）** + 直查库确认 revision）
⇒ ⇒ ⇒ ⇒ ⇒ **词表裁不裁**（按现状 `CALC` / `CIA` vs 含历史值 `USER` / `AI`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **待人裁** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批只登记**。

✅ **① 已闭**（2026-12-16 · 裁决实施批 H · commit `9d894e44`）
⇒ ⇒ ⇒ ORM `comment=` 改成**实际在写的值**：`CALC`（计算血缘）/ `CIA`（CIA 引擎）
⇒ ⇒ ⇒ 另带 `USER` / `AI`（**装饰器路径默认值** · 当前**无写入方**）⇒ ⇒ ⇒
**删掉三个零写入值**（`UPLINK` / `IMPORT` / `REPLAY`）⇒ ⇒ ⇒ 迁移 `p10_025`
⇒ ⇒ ⇒ 两库 `alembic check` 各 **exit 0**（**独立进程**）⇒ ⇒ ⇒ **直查库**确认注释真值。
⚠️ **② 仍开着**（加 `Enum` / `CHECK` 约束）⇒ ⇒ ⇒ **词表要人裁**
（「未来会不会加 `UPLINK` / `IMPORT` / `REPLAY`」仍无人裁）⇒ ⇒ ⇒ **不由实现代裁**
⇒ ⇒ ⇒ 本批**刻意不加约束**（加了就把词表**焊死** ⇒ ⇒ ⇒ 违背「待人裁」）。

✅ **② 已闭**（2026-12-16 · 裁决实施批 I · T1 · 裁决 R1）⇒ ⇒ ⇒ **词表已裁** =
**`CALC` / `CIA` / `USER` / `AI`**（`UPLINK` / `IMPORT` / `REPLAY` 全仓零写入 ⇒ 排除）
⇒ ⇒ ⇒ ORM `CheckConstraint("source IN ('CALC','CIA','USER','AI')", name="data_lineage_source_chk")`
⇒ ⇒ ⇒ 迁移 `p10_026`（`DROP CONSTRAINT IF EXISTS` + `ADD CONSTRAINT` · dollar-quoted · 幂等）
⇒ ⇒ ⇒ 两库 `alembic check` 各 **exit 0**（**独立进程**）⇒ ⇒ ⇒ **直查库**确认约束名与定义
⇒ ⇒ ⇒ 守门 `tests/alembic/test_p10_026_data_lineage_source_check.py`（`pg` 标记 ⇒ PG 车道真跑）
⇒ ⇒ ⇒ ⚠️ 词表**已焊死** ⇒ ⇒ ⇒ 将来要加值 ⇒ ⇒ ⇒ 先 `DROP CONSTRAINT` 再 `ADD`（两库各跑一次）
⇒ ⇒ ⇒ 本条**两半全闭**（① 批 H 闭 · ② 本批闭）。

## TODO-291: 交付物 issue 面深审的 **7 条 MEDIUM + 2 条 LOW** 遗留 🟡

**来源**：`docs/ce-code-review/2026-12-13-todo100-deep-review/report.md`
（清理计划 §100 的深审）⇒ ⇒ ⇒ `TODO-100` / `TODO-282` 闭合时**同批修掉**
HIGH-2 / HIGH-3 与 MEDIUM #4 / #5 ⇒ ⇒ ⇒ **其余 7 条 MEDIUM + 2 条 LOW 落在本条**。

**MEDIUM（7 条）**

| # | 位置 | 事实 | 修法方向 |
|---|---|---|---|
| 6 | `app/api/v1/record_edits.py:45-49` | 端点**没声明** `responses=WORKFLOW_ERRORS` ⇒ 契约里只声明 200/422（422 = FastAPI 默认 `HTTPValidationError`）⇒ 而它实际会返 401/403/404 ⇒ 消费者按错误形状解析 ⇒ 拿不到 `code` | 加 `responses=WORKFLOW_ERRORS`（`app/api/v1/_errors.py`）· 与 `deliverables.py` 逐字同口径 |
| 7 | `app/api/v1/deliverables.py:131-134` | `deliverable_type` 是**自由字符串** ⇒ 拼错（如 `CALC_BOOK`）⇒ **200 + 空 items** ⇒ 前端渲染成「该项目没有交付物」 | 按 `TODO-095` 的同一口径改成枚举参数（词表 = `DeliverableType`）⇒ 非法值 422 |
| 8 | `app/models/deliverable.py:53-57` / `app/schemas/deliverable.py:33` / 代码 | `deliverable_type` 词表**三处不一致**（模型注释 `CALC_BOOK` · schema 描述 `CALCULATION_BOOK`/`DRAWING` · 代码 `CALCULATION_BOOK`/`CHANGE_NOTICE`）⇒ 前端照描述写 union ⇒ 与后端永远对不上 | 定一份**权威词表**（枚举/常量）⇒ 模型注释 · schema 描述 · 代码三处引用它 · ✅ **已修**（2026-12-14 · 裁决实施批 A · Task 1 · commit `eba7536e`）⇒ 权威词表 = `app/core/enums.py::DeliverableType`（12 值 · **代码为准** · 不含 `DRAWING`）· 模型注释与 schema 描述**改为引用/派生** · 迁移 `p10_021`（只改 DB 列注释）· 守卫 `tests/test_deliverable_type_vocabulary.py`（7 例）· SPEC 修订已登记（`docs/PCS-NOTE-SPEC-deliverable-type-vocab-2026-12-14.md`）· **行为零变化**（仍 `str` · 不加入参校验 ⇒ #7 另议） |
| 9 | `app/services/deliverable/issue.py::_assert_matrix_scope` | 签署矩阵的 `version_purpose` / `doc_type` **从不参与判定**（只被回显）⇒ 「矩阵按版本目的选步骤」是**死词表** | ① 在闸里比对（不匹配 ⇒ 409）**或** ② 明确记录「矩阵按 (project, module) 绑定 ⇒ 目的不分链」并把两列降级为「描述」 · ✅ **已修**（2026-12-15 · 裁决实施批 B · Task 1 + 评审修复轮）⇒ **① `doc_type` 参与判定**（`issue` 闸比对 `matrix.doc_type` vs `deliverable.deliverable_type` ⇒ 不匹配 ⇒ **409 `DELIVERABLE_MATRIX_TYPE_MISMATCH`** · 位置在**幂等探针之后、状态闸之后、版本目的闸之后** ⇒ 既有码永远先赢）⇒ **② `version_purpose` 降级为「描述」**（矩阵词表 `DESIGN`/`PUBLISHED`/`DRAFT` **≠** 交付物的 13 值版本目的词表 ⇒ 拿后者卡前者 = 拦下真实数据 ⇒ 该列**不判定** ⇒ 码 `DELIVERABLE_MATRIX_PURPOSE_INVALID` **已删**）⇒ **③ 写入侧闸**（`doc_type` 是自由文本 ⇒ 改它会让已绑定的交付物**永久签不出去** ⇒ `SignatureMatrixService.update_matrix` 写入时拒 ⇒ **409 `SIGNATURE_MATRIX_DOC_TYPE_IN_USE`**）⇒ 守卫 `tests/api/v1/test_deliverable_matrix_scope_gate.py`（10 例 · 用 `strict_client` ⇒ 真跑项目守卫）⇒ ⚠️ **残留**：矩阵的目的与**具体版本**之间仍无约束（一张矩阵可签多种目的）⇒ 见 `TODO-299` |
| 10 | `app/api/v1/_exception_handlers.py:75-99` / `app/api/v1/config.py:111-121` | 403/422 的信封码（`HTTP_403` / `VALIDATION_ERROR`）**不在** meta 错误码词表（253 条）里 ⇒ 前端按 `/meta/error-codes` 分流时**无分支可走** | `require_roles` 抛 `PcsError(code=域码)` + 把两个码补进 meta 词表  · ✅ **已修**（2026-12-14 · 裁决实施批 A · Task 2 · commit `9ac43b07`）⇒ 域码 = `ROLE_FORBIDDEN`（403）· `VALIDATION_ERROR`（422）⇒ `require_roles` 改抛 `PcsError(code=域码)` ⇒ 两个码补进 meta 词表（**兼容**：旧码过渡期同时保留）⇒ 词表扫描器扩到**三种源码形状**（`raise PcsError(code=…)` · `raise HTTPException(status_code=…)` ⇒ 推 `HTTP_<N>` · `JSONResponse(content=ErrorResponse(code=…))`）⇒ **没有**枚举成员、**没有**兜底白名单 ⇒ 守卫 `tests/services/test_meta_error_code_vocabulary.py` · ⚠️ **2026-12-14 评审后补两条**（I-3 / I-4）：① 状态码的**属性形态**（`status.HTTP_429_TOO_MANY_REQUESTS`）也能扫到（用 `fastapi.status` 真值表解析）；② **显式登记的域码**（`_DECLARED_DOMAIN_CODES` ⇒ 批量层的 `SOURCE_RECORD_NOT_FOUND` 不在 `raise` 里 ⇒ 靠登记进表） |
| 11 | `app/api/v1/record_edits.py:74-83` / `app/services/deliverable/query.py::list_actions` | 两个审计查询**吃不到索引**（`audit_logs` 没有 `(resource_type, resource_id)` 索引；`list_actions` 还用 `func.lower(resource_type)`）⇒ 每次**全表扫**单调增长的审计表 | 加复合索引（迁移 + ORM 同步 ⇒ ⚠️ **两库各跑一次 `alembic check`** · CLAUDE.md 漂移盲区）· `list_actions` 去掉 `lower()` 或改成大小写不敏感的存值 |
| 12 | `app/api/v1/deliverables.py:95-118` 及其 4 个调用点 | `_authorize` 已经把行取出来并返回，调用点却**再取一次** ⇒ 纯冗余（`db.get` 命中 identity map ⇒ 不多发 SQL）⇒ 但读代码的人会以为「鉴权用的行」与「改的行」不是同一行 | 用 `_authorize` 的返回值，别再 `get_or_404` |

**LOW（2 条）**

| # | 位置 | 事实 |
|---|---|---|
| 13 | `app/api/v1/record_edits.py:42::_READ_ROLES` | **不含 CHECKER** ⇒ 9 态机里的「校核人」打不开编辑历史 ⇒ 403 ⇒ 与 `deliverables.py` 当初补 CHECKER 的裁决不一致 ⇒ 补上（编辑历史仍受项目守卫约束） |
| 14 | `app/api/v1/deliverables.py:295, 342, 395` | 三处写端点在 `_authorize` 之后**重复取行** ⇒ 与 #12 同源 ⇒ 一并复用返回值 |

**归属**：独立批次（#6 / #7 / #13 是**契约与角色的纯机械改动** ⇒ 可先做；
#8 / #9 / #10 含**口径裁决** ⇒ 要先问「哪边对」；#11 牵**迁移** ⇒ 走 PG 车道 + 两库 `alembic check`）。

✅ **全闭**（2026-12-16 · 裁决实施批 I · T5 + 前批 A / B）⇒ ⇒ ⇒
#6 `record_edits` 加 `responses=WORKFLOW_ERRORS`（契约补 401/403/404）·
#7 `deliverable_type` 改枚举参数（`DeliverableType`）⇒ 非法值 **422**
（⚠️ 枚举校验在 FastAPI 层 ⇒ 位于**幂等探针之前** ⇒ ⇒ ⇒ 非法值的重复请求从
`DELIVERABLE_ALREADY_ISSUED` 变 422 ⇒ ⇒ ⇒ **合法值**的重复请求**仍**返
`DELIVERABLE_ALREADY_ISSUED` ⇒ ⇒ ⇒ 有测试钉住）·
#8（批 A · `DeliverableType` 权威词表）· #9（批 B · 矩阵闸比 `doc_type`）·
#10（批 A · 域码进 meta 词表）·
#11a 迁移 `p10_027` + ORM `Index("ix_audit_logs_resource_type_resource_id", …)`
（两库 `alembic check` 各 exit 0 · **直查库**确认索引存在）·
#11b `list_actions` 去掉 `func.lower()` ⇒ 改**精确匹配**（写入方**恰 3 处** · 值逐字全小写 ⇒ 不丢行）·
#12 / #14 复用 `_authorize` 的**返回值**（删掉重复 `get_or_404` · 零行为变化）·
#13 `record_edits._READ_ROLES` 加 **CHECKER**（与 `deliverables.py` 当初裁决一致）
⇒ ⇒ ⇒ **7 条 MEDIUM + 2 条 LOW 全闭**。

---

## TODO-297: 存量 `report_files` 行的 `file_sha256` **永远补不上** ⇒ ⇒ ⇒ `verify` 对**存量文件**永久 `match=null` 🟡

**来源**：裁决实施批 A 的**最终评审**（2026-12-14 · IMPORTANT · I-5）⇒ ⇒ ⇒
裁决 §1 写「存量行回填：**可由重新渲染触发**（去重命中时不重渲 ⇒ 存量行可能
永远补不上 ⇒ **显式登记为已知缺口**）」⇒ ⇒ ⇒ **但 `TODO-295` 关闭时没有登记**
⇒ ⇒ ⇒ 本条即那笔**显式登记**。

**事实**（`pcs-backend/app/services/report/report_service.py::store_rendered`）：

- 去重**早退**在**渲染之前**（按 `content_hash` 命中即 `return existing`）
  ⇒ ⇒ ⇒ 同内容**永远不会重新渲染** ⇒ ⇒ ⇒ 存量行（`file_sha256 IS NULL`）
  **没有任何自动回填路径**；
- `_upsert_report_file` 的 `existing` 分支与 `IntegrityError` 竞态分支
  也**不写**该列。

**后果**：这些行的 `GET /report/{id}/verify` **永久**返回 `match=null`
（语义**正确**：不是「不一致」，是「**无法校验**」）⇒ ⇒ ⇒ 但
「现场校验恢复可用」对**存量文件不成立** ⇒ ⇒ ⇒ 现场人员拿到 `null` 时
仍**只能靠人工比对**。

**修法方向**：**一次性回填脚本** —— 按 `file_path` 读盘算 sha256 回填
`file_sha256`（文件已不在 ⇒ 留 `NULL`）⇒ ⇒ ⇒ **不得重写文件**
⇒ ⇒ ⇒ 另可考虑在去重早退分支**只读**磁盘算 sha256 补列（**不重渲**）。

**归属**：独立小批（后端 · 一次性脚本）。

**证据**：`pcs-backend/app/services/report/report_service.py:524-540`（去重早退）·
`pcs-backend/app/api/v1/report.py::_file_intact`（`file_sha256 is None` ⇒ 返回 `None`）。

✅ **已闭**（2026-12-16 · 裁决实施批 I · T8）⇒ ⇒ ⇒ 一次性回填脚本
`pcs-backend/scripts/backfill_report_file_sha256.py`（**默认 dry-run** · `--apply` 才写库 ·
**绝不重写文件** · 文件不在 ⇒ 留 `NULL` · 路径逃逸 ⇒ 当 missing · 幂等）
⇒ ⇒ ⇒ 守门 `pcs-backend/tests/scripts/test_backfill_report_file_sha256.py`（7 例）
⇒ ⇒ ⇒ ⚠️ **dev 库 `report_files` 0 行** ⇒ ⇒ ⇒ 本批**无行可补**（实测）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 「**永远补不上**」这个缺口**已闭**（有存量的环境跑一次 `--apply` 即可）
⇒ ⇒ ⇒ ⚠️ **备选路径未做**（去重早退分支**只读**磁盘补列 · 不重渲）⇒ ⇒ ⇒ 记为**可选后续**（不阻塞本条）。

---

## TODO-305: ADR-0025「+ **告警**」⇒ 实现只落 `logger.warning` ⇒ **通知通道未接** 🟡

**证据**：

- ADR-0025：「`actual_data_status` 置 `NEED_RECALC` + `audit_logs.action=CIA_NOTIFIED`
  + `remarks="SCAN_FAILED"` + **告警**」；
- ⇒ ⇒ ⇒ 实现落了前两项（`remarks` ⇒ `detail_json.reason`，见 `TODO-303`）
  ⇒ ⇒ ⇒ **告警**只落了 `logger.warning`（运维在日志里能看见）
  ⇒ ⇒ ⇒ 仓内有 `app/services/notifications/` ⇒ ⇒ ⇒ **未接**。

**要做什么**：接真正的通知通道（谁收？站内信？邮件？`TODO-225` 是同族的
「告警的静默与升级路径不存在」⇒ ⇒ ⇒ **建议一起裁**）。

⚠️ **本批只出候选**（2026-12-16 · 裁决实施批 I · 裁决 R5）⇒ ⇒ ⇒
ADR `docs/adr/0055-notification-channel-options.md`（Status **候选 · 待裁**）⇒ ⇒ ⇒
候选三通道（**站内信** / 邮件 / 看板或 IM）+ 影响面（收件人定义 · 去重与幂等 ·
**推送须在 commit 之后** · `NotificationKind` 词表须回 ADR-0049 补记 · 失败降级）
⇒ ⇒ ⇒ ⚠️ 通道选型 + 收件人定义 = **产品裁决** ⇒ ⇒ ⇒ **不代裁**
⇒ ⇒ ⇒ 本条**仍开着**（ADR-0025 的告警**仍是日志级**）。

✅ **已闭**（2026-12-17 · 裁决实施批 J · commit `44fee060`）⇒ ⇒ ⇒
**用户裁决：通道 = 站内信**（复用 `InAppChannel`）⇒ ⇒ ⇒ 收件人/粒度/频次/kind
由批 J 代裁（项目内全局角色 `DESIGNER` · 每台设备一条 · **仅首次**进入
`NEED_RECALC` 时提醒 · kind `EQUIPMENT_NEED_RECALC`）⇒ ⇒ ⇒
落地：`app/services/cia_engine.py::_record_scan_outcome` 调 `notify_role`
⇒ ⇒ ⇒ 载荷进收集箱 ⇒ **worker 在 `commit()` 之后**才 `publish`
⇒ ⇒ ⇒ 通知写失败 ⇒ catch + 日志 ⇒ **不炸扫描轮**（savepoint 保护状态与审计行）
⇒ ⇒ ⇒ 没人收件 ⇒ 不抛、不写行 ⇒ ⇒ ⇒
ADR `0055` 转 **accepted** + ADR-0049 补记第 5 个 kind ⇒ ⇒ ⇒
前端 `notifications.ts` 补标签/配色 ⇒ ⇒ ⇒
测试：后端 `tests/services/test_cia_alert_notification.py`（8 条）·
前端 `tests/api/notifications.test.ts`（4 条）⇒ ⇒ ⇒ **零迁移、零契约变更**。

## TODO-316: 存量 `config_assets` **垃圾行**（`pcs` 1276 条）🟢

**证据**（2026-12-15 · 批 E 实测）：`pcs` 库 `config_assets` 有 **1276** 行
⇒ ⇒ ⇒ 多为 `asset-<uuid>` 形态（**无业务语义**的历史行）⇒ ⇒ ⇒ 批次 E 的迁移
`p10_023` **不动它们**（只给 `project_templates` 建的行补资产）。

⚠️ **为什么不在本批清** —— 清理 = **删业务数据** ⇒ ⇒ ⇒ 须先确认这些行**真的没人引用**
⇒ ⇒ ⇒ 不在批 E 范围 ⇒ ⇒ ⇒ 登记。

**归属**：独立数据清理批（需先出「哪些行可删」的判定报告）。

✅ **判定报告已出**（2026-12-16 · 裁决实施批 I · T8 · 裁决 R6）⇒ ⇒ ⇒
脚本 `pcs-backend/scripts/report_config_asset_garbage.py`（**只报告不删** ·
候选判据 = `name like 'asset-%'` AND `created_by IS NULL` AND `category='CATEGORY_1'`
AND `status='DRAFT'` · 逐行统计 **8 张子表**的引用数）
⇒ ⇒ ⇒ dev 库实测：**候选 1276 行** ⇒ ⇒ ⇒ **可删（零引用）0 行**
⇒ ⇒ ⇒ 全部被 `template_files` 引用（各有 1 条）⇒ ⇒ ⇒
⚠️ **删除动作待人裁**（删业务数据不可逆 ⇒ 不由脚本代劳）⇒ ⇒ ⇒ 本条**部分闭** ⇒ ⇒ ⇒ 仍开着。

✅ **已闭**（2026-12-17 · 裁决实施批 J · commit `95347bbf`）⇒ ⇒ ⇒
**原口径是假象**：每行候选只被**同批残留行**引用（`template_files` 行 ·
`file_path` 全在 `/tmp/seq_test/` · `name` ∈ {`tpl1.xlsx`,`tpl2.xlsx`}）
⇒ ⇒ ⇒ **垃圾单元是「一对」**（asset + 它那条模板文件行）⇒ ⇒ ⇒ 引用者**自己
也是残留** ⇒ ⇒ ⇒ 不构成真引用 ⇒ ⇒ ⇒ 原报的「可删 0 行」不成立 ⇒ ⇒ ⇒
**口径修正**：真引用 = 引用总数 − **残留签名**命中数（签名 = 物理文件在临时目录
⇒ 该子行本身也是测试遗留）⇒ ⇒ ⇒ 无签名的表（其余 7 张）一律算真引用（偏保守）
⇒ ⇒ ⇒ 修正后：**可删 1276 行**（`pcs`）/ 34 行（`pcs_test`）⇒ ⇒ ⇒
⚠️ **用户裁决：全留，只修判定口径** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批不删任何数据**
⇒ ⇒ ⇒ 删除动作**取消** ⇒ ⇒ ⇒ 本条闭 ⇒ ⇒ ⇒ 残留行保留（唯一已知遗留：
`template_version_seq` 的全局 `max` 仍被这些行**顶住** ⇒ 新建模板起始序号偏大）
⇒ ⇒ ⇒ 守卫：`tests/scripts/test_report_config_asset_garbage.py`（4 条：成对删判据 ·
真引用判据 · 保守口径 · 候选判据**没被放宽**）⇒ ⇒ ⇒ 脚本**只读**（永不 DELETE）。

## TODO-304: SPEC P7 §4.3 C-08 行的 VESSEL **TypeCode=D/V/T** ⇒ 选哪个？ 🟡

**证据**：

- SPEC P7 §4.3 C-08 行：「自动创建设备记录（**TypeCode=D/V/T**），
  `source_service=two_phase_separator_sizing_service`」；
- ⇒ ⇒ ⇒ 同一行里 **D / V / T** 三个码并列 ⇒ ⇒ ⇒ 没说按什么选；
- ⇒ ⇒ ⇒ 实现（`derive_type_code`）取 **`V`**（容器的组默认码）；
  `source_service` 已按**判别列**（sizing 6 列）派生 ⇒ 那半边已对齐
  （见 `TODO-238` 闭环记录）。

**要做什么**：产品/SPEC 裁决 ⇒ D/V/T 三选一的**判据**（按容器型式？按设计阶段？）
⇒ ⇒ ⇒ 或改 SPEC 成单一码。

## TODO-313: 发布期闸的判据读仍**全量加载**本项目设备行 ⇒ 可下推 SQL 聚合 🟢

**证据**（裁决实施批 D 评审 · 2026-12-15 · Standards H-2 / Spec C4）：

- `app/services/equip_list/publish.py::_locked_equipment_stmt` 一次载入本项目
  **全部**设备行的 **5 列**（`equipment_id` / `source_module` / `source_record_id` /
  `sign_status` / `actual_data_status`）⇒ ⇒ ⇒ **行数随设备数线性**
  ⇒ ⇒ ⇒ 内存占用随之线性（查询**条数**不线性 ⇒ 那部分没问题）；
- 两轴都建议：`NEED_RECALC` 计数与「同步中」计数**下推到 SQL 侧聚合**
  ⇒ ⇒ ⇒ 只**限量**取样本 id（`SAMPLE_LIMIT = 20`）⇒ ⇒ ⇒ 内存与设备数脱钩；
- ⚠️ **本批已修的部分**：只取 5 列（不取整行）+ docstring 改成真实口径
  （「1 + ⌈来源对数/500⌉ 条」· 行数随设备数线性 ⇒ 那是一次扫描，不是 N+1）
  ⇒ ⇒ ⇒ **剩下的是内存口径**，不是查询口径；
- ⚠️ **不能直接加 LIMIT**：闸要**全量**判定（漏行 ⇒ 漏判 ⇒ 假绿）
  ⇒ ⇒ ⇒ 正确改法是**聚合**，不是**截断**。

**归属**：性能批（发布是低频动作 ⇒ 当前**不紧急**）

## TODO-283: spec / SQL 列注释仍用旧名 `record_approval_config` ⇒ 代码键却是 `record_approval` 🟡

**证据**（2026-12-11 · 批 T1 实测 · `TODO-091` 闭合时**遗留**的命名漂移）：

`TODO-091` 已于 2026-12-11 闭合（理由：`ProjectTemplateConfig.record_approval` **已有真实消费方**
⇒ ⇒ ⇒ 「删掉这个无消费方字段」的处方作废）
⇒ ⇒ ⇒ 但它治的**误导**只换了形状 —— **名字**还在漂：

| 位置 | 用的名字 |
|---|---|
| `pcs-backend/app/schemas/project_template.py::ProjectTemplateConfig` | **`record_approval`**（7 段：`record_approval` / `stream_approval` / `numbering` / `customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role`）—— **代码里的真键** |
| `pcs-backend/app/models/config_domain.py:218-223`（`default_config_json` 的 `comment=`） | **7 个旧名**：`record_approval_config` / `stream_approval_config` / `signature_matrices` / `numbering_config` / `customer_approval_config` / `doc_no_config` / `equipment_type_codes_config` |
| `spec/… Web版 P1.md:99,132,177` · `P2.md:421` · `P4.md:102` · `P5.md:92` · `P9.md:37,171,500` | **`record_approval_config`**（旧名） |
| `spec/两层签署与变更管理增补规格说明书.md:48,69,147` · `spec/校审层级可配置化增补规格说明书.md:11,446` | **`record_approval_config`**（旧名） |
| `spec/PCS-DICT-005…字典.md:216` · `spec/…——合并数据字典.md:249` | **`record_approval_config`**（旧名） |
| `docs/adr/0012-configurable-record-approval-depth.md:10,17` | **`record_approval_config`**（旧名） |

⇒ ⇒ ⇒ **spec 全线 + ADR-0012 + 两份数据字典**说的都是 `record_approval_config`
⇒ ⇒ ⇒ 而**代码里的键是 `record_approval`**（且 `project_template_service.py:268` → `_apply_record_approval`
⇒ ⇒ ⇒ `:471` 读 `cfg.record_approval.steps` 派生 RECORD 矩阵 ⇒ ⇒ ⇒ **真在用**）
⇒ ⇒ ⇒ ⇒ **spec 写的那个名字在代码里不存在** ⇒ ⇒ ⇒ 照 spec 写代码的人**会找不到字段**。

⚠️ **为什么 `TODO-091` 闭了却不能就此了事**：`TODO-091` 的处方是「删字段」
⇒ ⇒ ⇒ 处方作废 ⇒ ⇒ ⇒ **名字漂移就没人跟踪了** ⇒ ⇒ ⇒ 本条是那个**孤儿**。

**待办**（⚠️ **两半的代价差一个数量级**）：
① **spec / ADR / 数据字典侧**（`record_approval_config` → `record_approval`）
⇒ ⇒ ⇒ **纯文档改名** ⇒ ⇒ ⇒ 不动 schema ⇒ ⇒ ⇒ **本批不做**（会横跨 10+ 文件且要同步版本号/修订表）
⇒ ⇒ ⇒ 建议并进下一次 SPEC 修订批；
② **SQL 列注释侧**（`config_domain.py:223` 的 `comment=`）⇒ ⇒ ⇒ ⚠️ **改注释 = 改 schema**
⇒ ⇒ ⇒ 要写 alembic 迁移 ⇒ ⇒ ⇒ ⇒ **必须留给迁移批**（且要同步 ORM + `docs/schema_compact_orm.md`
⇒ ⇒ ⇒ ⇒ **别忘**改完 ORM 要重生成那份文档 ⇒ ⇒ ⇒ **默认车道会红**）
⇒ ⇒ ⇒ **不做**。

**归属**：① 并进下一次 SPEC 修订批 · ② 留迁移批（与 `TODO-206` 的 `status` 改动同一批最省事）。

**本批登记（2026-12-12 · 批 A2）**：归属**已定** ⇒ ⇒ ⇒ **本批不动**
⇒ ⇒ ⇒ ① **纯文档改名**（spec 10+ 文件 · ADR-0012 · 两份数据字典 · 要同步版本号 / 修订表）
⇒ ⇒ ⇒ ⇒ ⇒ **并进下一次 SPEC 修订批**；
⇒ ⇒ ⇒ ② `config_domain.py:218-223` 的 `comment=` ⇒ ⇒ ⇒ **留迁移批**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **改注释 = 改 schema** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 要 alembic 迁移
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须走「两库各跑一次 `alembic check`（独立进程）+ 直查库确认 revision」**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别在文档批里顺手改**（默认车道会红）。

✅ **② 已闭**（2026-12-16 · 裁决实施批 H · commit `9d894e44`）
⇒ ⇒ ⇒ ORM `comment=` 改成**真实 7 键**（`record_approval` / `stream_approval` / `numbering` /
`customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role`）
⇒ ⇒ ⇒ 迁移 `p10_025`（`COMMENT ON COLUMN` · dollar-quoted · 天然幂等）
⇒ ⇒ ⇒ 两库 `alembic check` 各 **exit 0**（**独立进程**）⇒ ⇒ ⇒ **直查库**确认注释真值
⇒ ⇒ ⇒ ⚠️ **`alembic check` 不比列注释**（comments 插件关着）⇒ ⇒ ⇒ 只能**直查库**验。
⚠️ **① 半闭**（2026-12-16 · 裁决实施批 I · T2）⇒ ⇒ ⇒ NOTE `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md`
（旧名 → 新名**映射表** + 受影响文件与行号清单 + 生效口径「**代码键 `record_approval` 为准**」）+
ADR-0012 **追加**「修订记录」段（ADR-0002 口径 ⇒ ⇒ ⇒ 不改正文）⇒ ⇒ ⇒
⚠️ **禁改 `spec/` 原件** ⇒ ⇒ ⇒ `spec/` 里的旧名**仍在** ⇒ ⇒ ⇒ **① 仍开着**
（并进下一次 SPEC 修订批）。

## TODO-286: RBAC 审计 / 限流现居 **api 层** ⇒ 将来 worker 侧要用 ⇒ 只能下沉 `services` 🟢

**证据**（2026-12-12 · 批 A3-3 · T3-a 实测）：

`core/errors.py` 里的三个函数（车道判据 · 写 `RBAC_DENIED` 审计行 · per-IP 滑动窗口限流）
**全是 I/O** ⇒ ⇒ ⇒ 按「带行为的留 services · 纯数据下沉 core」那条口径，它们**不属于 `core`**
⇒ ⇒ ⇒ 批 A3-3 把它们搬到 **`app/api/v1/_rbac_audit.py`**（异常处理器注册处一起搬 ⇒ `app/api/v1/_exception_handlers.py`）
⇒ ⇒ ⇒ `core` **零向上依赖** ⇒ ⇒ ⇒ `_ALLOWED_CORE_CROSS_LAYER` allowlist **整个删除**。

⚠️ **新形状的代价**：`api` 是**入口层**（与 `workers` 平级）⇒ ⇒ ⇒
**worker 不能 import api**（层规则：worker → services/schemas/models/db/core）
⇒ ⇒ ⇒ 若将来 **worker 侧**也要写 RBAC 审计 ⇒ ⇒ ⇒ 唯一去处 = **`services`**
（**不是** `core` ⇒ core 是零依赖叶子 ⇒ 不做 I/O）。

**待办**：等到**真有** worker 侧 RBAC 审计需求时，再把 `app/api/v1/_rbac_audit.py`
下沉到 `app/services/rbac_audit.py`（`api → services` **合法** ⇒ 零层图改动）。
⇒ ⇒ ⇒ **本批不预做**（YAGNI：现在下沉 = 把 api 层的东西搬去一个还没有消费者的层）。

**风险**：⭕ **低** —— 现状**自洽**（api 层自用 ⇒ 不违反任何层规则）；
只有「worker 侧也要写」这个**假设需求**落地时才会有动作。

⚠️ **本批不做**（2026-12-16 · 裁决实施批 I）⇒ ⇒ ⇒ 理由：**YAGNI** ⇒ ⇒ ⇒
现在只有 `api` 层消费者 ⇒ ⇒ ⇒ 下沉 = 搬到**还没有消费者**的层 ⇒ ⇒ ⇒
等真有 worker 侧 RBAC 审计需求时再做（`api → services` 合法 ⇒ 零层图改动）
⇒ ⇒ ⇒ 本条**仍开着**。

## TODO-288: `spec/` 里 `source_type` 的**词表值域**与代码的 13 值长期不一致 🟡

**现状**（2026-12-12 实测 · 随 TODO-105/106/107 的关闭而**顺带查出**）：

`spec/` 里有 3 处 `source_type` 的**词表行**列的**值**在代码里**根本不存在** ——
`COMMON_DB`（`PCS-DICT-005:560`）· `CALCULATED` · `ASSUMED` · `EXTERNAL_INPUT`
（`PCS-DICT-009:23` 的颜色/来源标记表）⇒ ⇒ ⇒ 代码侧的真值是 **13 值**
（`StreamSourceType`：3 个人工/导入 + 10 个 `*_CALCULATED`）。

⚠️ 这**不是**拼写问题（**拼写**已在 2026-12-12 的 `p10_017` 批统一 ⇒ 见
`docs/PCS-NOTE-SPEC-source-type-vocab-rename-2026-12-12.md`），
而是**值域**问题 ⇒ ⇒ ⇒ 属「**同一概念多份定义**」的**另一族**。

**本批做法**：**只统一拼写**，**不动值域** ⇒ 理由：改值域 = 改 SPEC 的**语义**
（`COMMON_DB` 是不是真的该有？）⇒ 那是**产品/工艺口径**，**不代裁**。

**归属**：交人（工艺口径裁决）；与 `PCS-DICT-005` / `PCS-DICT-009` 的**版本管理**一并处理。

---

## TODO-300: 裁决实施批 B 的**最终评审 4 条 MINOR** 未修（延后登记）🟢

**来源**：裁决实施批 B 的**最终评审**（2026-12-15 · MINOR · #5 … #8）⇒ ⇒ ⇒
按执行规程 **MINOR 不进修复轮**（只修 Critical / Important）⇒ ⇒ ⇒ 本条即那批
**延后登记**（⇒ 免得落在 gitignore 的报告里 ⇒ 下一个人看不见）。

**逐条**（编号沿用评审）：

| # | 事实 | 位置 |
|---|---|---|
| #5 | 词表的 `http` / `ui_behavior` 仍取「**先扫到的**」⇒ 依赖 `glob` 顺序（**文案**已不受影响 —— 批 B 的 M-4 已把 message 改成确定性选取）| `app/services/meta_service.py` |
| #6 | `DELIVERABLE_MATRIX_NOT_FOUND` **实际不可达**（矩阵列 NOT NULL + FK 约束）⇒ 且 409 语义偏硬 + 没有用例断言它 | `app/services/deliverable/issue.py` |
| #7 | 契约的 404 体（`oneOf`）与守卫的**批次结果体**形状**不一致** ⇒ 需通用 `ErrorResponse` schema（⇒ 归 `TODO-096`）| `app/api/v1/stream_batch.py` · `app/api/v1/equip_list.py` |
| #8 | 导入结果**恒显示成功 Alert**（无论有没有失败条目 · 裁决 §6「下一步做什么」未落地）· 跳过色用 gold 而非计划里的 grey · `color` prop 未验证 | `pcs-frontend/src/pages/sim/ImportWizardPage.tsx` |

**归属**：独立小批（前端 + 契约 + 词表）⇒ ⇒ ⇒ 可与**下一批**前端小批合并。

✅ **本批闭了 #5 / #6 / #8**（2026-12-16 · 裁决实施批 I · T6）⇒ ⇒ ⇒
#5 词表的 `http` / `ui_behavior` 改**确定性选取**（众数优先 · 同频取最小 ⇒ **与扫描顺序无关**
· `ui_behavior` 由选中的 status 派生）·
#6 `DELIVERABLE_MATRIX_NOT_FOUND` 分支**保留**（防御性 · 矩阵列 NOT NULL + FK ⇒ 实际不可达）+
补**一条用例**断言它（monkeypatch `db.get` 返 None ⇒ 断言 `PcsError.code`）·
#8 导入结果 Alert 不再**恒** `success`（三项全 0 失败 ⇒ `error` · 有成功但有不可靠 / 跳过 ⇒ `warning`
· 全成功 ⇒ `success`）+ 跳过 Tag 去掉 `gold`（antd v5 **无 `grey` 预设** ⇒ 用**无色默认**）
⇒ ⇒ ⇒ ⚠️ **#7 仍未做**（404 体 `oneOf` 与守卫的批次结果体形状不一致 ⇒ ⇒ ⇒
归 `TODO-096` 通用 `ErrorResponse` schema）⇒ ⇒ ⇒ 本条**部分闭** ⇒ ⇒ ⇒ 仍开着。

**证据**：裁决实施批 B 的 SDD 台账 `.superpowers/sdd/2026-12-14-ruling-implementation-batch2/progress.md`
（gitignore ⇒ 本条是**仓内**唯一留痕处）。

---

## TODO-318: 裁决实施批 E 评审的 **2 条 LOW 残留** 🟢

**证据**（2026-12-15 · 批 E 终审）：批 E 的评审产出 **4 条 HIGH**（已在本批修完：
H1 状态机本地闸 · H2 BEDD 摊平 · H3 seed 建资产 · H4 迁移派生主键）
+ 若干 MEDIUM/LOW ⇒ ⇒ ⇒ **MEDIUM 两条已在批内修掉**
（M1 回滚前归一化越界状态 + 只删被引用的资产 · M2 `from_string` 兜底路径显式
`autoescape=True` overlay）⇒ ⇒ ⇒ **剩下这 2 条 LOW**：

| # | 问题 | 为什么先不动 |
|---|---|---|
| **L1** | `ProjectTemplateGovernance.transition(..., actor: Any)` —— `actor` 的类型是 `Any` | 真类型在 `app/api/v1/config.py::_Actor` ⇒ ⇒ ⇒ **services 引 api = 层图倒挂** ⇒ ⇒ ⇒ 要么把 `_Actor` 下沉到 `services`，要么定义 `Protocol` ⇒ ⇒ ⇒ **都不是一行** ⇒ ⇒ ⇒ 等 `TODO-286`（RBAC 下沉 services）一起做 |
| **L2** | 治理端点（`create` / 4 个转移）的**类型注解**风格不统一（`Annotated[...]` 与裸形参混用） | 纯风格 ⇒ ⇒ ⇒ **零行为影响** ⇒ ⇒ ⇒ 等下一次动这个文件时顺手统一 |

⚠️ **另记一条「已消解」的**（，免得后人当成 bug 来查）—— 评审提过
「`to_summary()` 在事务**外**被调用 ⇒ 提交后读 ORM 属性」：
实测 `app/db/session.py:152` 的 `expire_on_commit=False` ⇒ ⇒ ⇒ 提交后属性**不失效**
⇒ ⇒ ⇒ `to_summary()` 在 `commit_or_rollback` 块**之后**调用是**安全**的
⇒ ⇒ ⇒ 不是缺陷 ⇒ ⇒ ⇒ **不登记**。

⇒ 归属：技术债（低优先）· L1 与 `TODO-286` 合并做。

⚠️ **本批不做**（2026-12-16 · 裁决实施批 I）⇒ ⇒ ⇒ 理由：**L1**（`actor: Any`）要下沉
`_Actor` ⇒ ⇒ ⇒ = `TODO-286`（RBAC 下沉 services）⇒ ⇒ ⇒ 等那条一起做；
**L2**（`Annotated` 风格统一）纯风格 ⇒ ⇒ ⇒ 零行为影响 ⇒ ⇒ ⇒ 等下次动这个文件时顺手统一
⇒ ⇒ ⇒ 本条**仍开着**（两条都未动）。

---

## TODO-287: 镜像系统层残余（⚠️ **口径已订正 · 2026-12-14**）+ **定期重建节奏未定** ⇒ ⇒ ⇒ 🟠

**来源**：2026-12-12 · 批 A6（`TODO-221` 处置后的残余）

**证据**：`python3 scripts/scan_image_vulns.py --image pcs-backend:local`
与 `--image pcs-backend:worker --system-only` ⇒ ⇒ ⇒ 系统层 HIGH/CRITICAL **29 → 6** ⇒ ⇒ ⇒ 残余：

| 包 | 备注 |
|---|---|
| `gzip` 1.12-1 | 修复**只在 trixie** |
| `libtasn1-6` 6.5.3-1+deb12u1 | 修复**只在 trixie** |
| `libgcrypt20` 1.10.1-3 | 修复**只在 trixie** |
| `openssl` ×3 | 3.0.22-1~deb12u2 已装 ⇒ 余下 3 条属别的 CVE 组合 |

⚠️ **口径订正（2026-12-14 · `TODO-223` 对账后）**：上表是 **OSV 口径**（6 条）
⇒ ⇒ ⇒ **trivy 口径下系统层 HIGH/CRITICAL = 71 条发现 / 25 个 CVE / 15 个包**
（其中 krb5 家族 `libkrb5-3` / `libkrb5support0` / `libk5crypto3` / `libgssapi-krb5-2`
**共 56 条**在 OSV 的 Debian 数据里**一条都没有** ⇒ ⇒ ⇒ **OSV 不是「全量」口径**）
⇒ ⇒ ⇒ 对账全文：`docs/PCS-NOTE-镜像漏洞扫描-口径对账-2026-12-14.md`
⇒ ⇒ ⇒ **本条的「交人」内容不变**（bookworm 内闭不了 ⇒ 换发行版 vs 显式接受），
**但「残余 6 条」这个数字已被订正** ⇒ ⇒ ⇒ 交人时应按 **trivy 口径**看。

**为什么还开着**：

1. bookworm 内**没有**这些修复 ⇒ ⇒ ⇒ 要么把基础镜像换到 **trixie**（⇒ 是一次**发行版升级**
   ⇒ ⇒ ⇒ 需回归）⇒ ⇒ ⇒ 要么**显式接受**这 6 条（登记风险）⇒ ⇒ ⇒ ⇒ **交人**。
2. ⚠️ **「定期重建基础镜像」的节奏仍未定**（`TODO-221` 原文第 2 条）⇒ ⇒ ⇒ 那是**流程**
   （发布节奏）⇒ ⇒ ⇒ **交人**。

⚠️ **不许**把系统层写成「必须 0」的闸 ⇒ ⇒ ⇒ 会逼人做**假的承诺**（`TODO-221` 的口径仍成立）。

**归属**：**交人**（发行版升级 vs 风险接受 · 发布节奏）

---

## TODO-292: 镜像里 **vendored Rust GUI 的 `Cargo.lock`**（9 条漏洞）⇒ OSV 口径看不见 🟡

**来源**：2026-12-14 · 清理计划 §223（trivy ↔ OSV 对账）

**事实**：trivy 在 `pcs-backend:local` 里扫出 **9 条 Rust 漏洞**，全部来自
`app/vendor/CoolProp/wrappers/GUI/src-tauri/Cargo.lock`：

| 严重度 | 包 | 公告 |
|---|---|---|
| **CRITICAL** | `zip` | CVE-2026-115905（修复 9.0.5） |
| **HIGH** | `zip` | CVE-2026-115909（修复 9.0.0） |
| MEDIUM | `zip` / `cookie` / `glib` / `rustls` ×2 | CVE-2026-115906 · GHSA-… |

⚠️ **不是运行面** —— 那是 **vendored 的 CoolProp GUI 包装器**（Rust/Tauri），
**本仓不构建它** ⇒ ⇒ ⇒ 但它的字节**在镜像里** ⇒ ⇒ ⇒ 只影响「镜像里有什么」，
不影响「跑起来会怎样」。

**为什么还开着**：处置方向是**镜像瘦身**（构建时排除该目录）或**显式接受**
⇒ ⇒ ⇒ 属**取舍** ⇒ ⇒ ⇒ 交人。

⚠️ **对账意义**：这 9 条 **OSV 脚本根本看不见**（它只扫 PyPI + Debian）
⇒ ⇒ ⇒ **OSV 不是「全量」口径** ⇒ ⇒ ⇒ 任何「扫描已过」的断言都不能只看 OSV。

---

## TODO-293: 镜像里 **`pip` 自身 6 条 CVE**（MEDIUM 5 + LOW 1）🟢

**来源**：2026-12-14 · 清理计划 §223（trivy ↔ OSV 对账）

**事实**：trivy 的 `python-pkg` 结果只有 **6 条**，全部是 **`pip` 自己**的公告
（CVE-2025-8869 / CVE-2026-13346 / CVE-2026-3219 / CVE-2026-6357 / CVE-2026-8643 /
CVE-2026-1703），修复版本都要求 **pip ≥ 26.x** ⇒ ⇒ ⇒ 而镜像里装的是旧 pip。

⚠️ **应用层 HIGH/CRITICAL = 0** ⇒ ⇒ ⇒ 这一条**不构成风险**，
只是「镜像里有个该升的工具」⇒ ⇒ ⇒ 处置：**构建时装新版 pip**（或在构建层 `pip install -U pip`）。

**归属**：纯机械（镜像构建层）⇒ ⇒ ⇒ 可在任意批落地。

---

---

## TODO-299: 签署矩阵的**目的**与**具体版本**之间仍无约束（一张矩阵可签多种目的）🟡

**来源**：裁决实施批 B · `TODO-291` #9 的**实施残留**（批 B 台账 `Task 1: Ruling`）。

**事实**：

- 矩阵的 `version_purpose` 那一列**只描述、不判定**（批 B 评审 Important ① 的结论：
  **矩阵的目的词表 ≠ 交付物的 13 值版本目的词表** —— 矩阵侧是
  `DESIGN` / `PUBLISHED` / `DRAFT` / `ISSUED_FOR_CHANGE` 的自由词表）；
- ⇒ ⇒ ⇒ 签发闸现在**只比** `matrix.doc_type` vs `deliverable.deliverable_type`；
- ⇒ ⇒ ⇒ **同一张矩阵可以签出不同 `version_purpose` 的交付物**，且签发时不报错。

**为什么记着**：ADR-0007 一类「按目的分流」的口径 ⇒ ⇒ ⇒ 若产品口径是
「一张矩阵只服务一个版本目的」，当前实现**拦不住** ⇒ ⇒ ⇒ 但**也不能**现在拦
（矩阵词表与版本目的词表**不是一套**，硬卡会拦下真实数据 —— 这正是评审 Important ①
踩的坑）⇒ ⇒ ⇒ 需要**产品先定「矩阵的目的」到底指什么**。

**修法方向**：先由人定义「矩阵的目的」的**权威词表**（或明确「矩阵不按目的分流」）
⇒ ⇒ ⇒ 再决定是否加第二道比对（比对时**必须**放在幂等探针与状态闸之后 ⇒ 契约零变化）。

**归属**：**待产品裁决** ⇒ ⇒ ⇒ 不排实施批。

**证据**：`pcs-backend/app/services/deliverable/issue.py::_assert_matrix_scope`
（只比 `doc_type`）· `pcs-backend/tests/api/v1/test_deliverable_matrix_scope_gate.py`
（`test_matrix_version_purpose_is_descriptive_only`）。

## TODO-308: 设备一览表的**交付物签署发布**未做（需产品定签署矩阵与审批角色） 🟡

**证据**（裁决实施批 D · `TODO-240` · 2026-12-15）：

- SPEC **P7 `:189`**「设备一览表（EQUIP_LIST）… **经交付物机制签署发布**」·
  SPEC **P8 `:165`**「正式交付文档生成时创建 `deliverables` 记录，**走交付物签署矩阵发布**」；
- 本批落的是**报表形态**的发布（`POST /api/v1/equipment-list/publish` ⇒ 设备一览表
  XLSX + 审计 `EQUIP_LIST_PUBLISHED`）⇒ ⇒ ⇒ **交付物那条路没做**；
- ⇒ ⇒ ⇒ 交付物签署需要**签署矩阵 + 审批角色** ⇒ ⇒ ⇒ 那是**产品口径**
  ⇒ ⇒ ⇒ **不得由实现代裁** ⇒ ⇒ ⇒ 交人。

**归属**：产品裁决（与 `TODO-206` / `TODO-299` 同类 · **交人**）

↪️ **已关闭**（2026-12-18 · 完全清理批 2 · Task 6 · commits `ec41b232` + `9d365d53`）
⇒ ⇒ ⇒ 裁决 2026-12-17 **A1③** 落地：设备一览表**走交付物签署矩阵发布**
（**两段式**：段 A「请求」⇒ 四道闸 + 解析矩阵 + 交付物 DRAFT→PENDING ⇒
**不产发布件**；段 B「签署链最后一步」⇒ **产出发布件** + 审计
`EQUIP_LIST_PUBLISHED` ⇒ 与 `sign_status = APPROVED` **同一事务**）
⇒ ⇒ ⇒ 矩阵口径（实施参数 P1）= `doc_type=EQUIP_LIST` ·
`version_purpose=ISSUED_FOR_USE` · 两步签 `DESIGNER`（编制）→ `APPROVER`（批准）
⇒ ⇒ ⇒ **没绑 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（裁决明写：
「实施批必须给『无矩阵绑定』的**明确报错**（不是静默放行）」）
⇒ ⇒ ⇒ **绑定从哪来**：**新项目**在 `POST /projects` **同批**建（与
`ensure_default_record_matrix` 同一个事务）· **存量项目**走
`pcs-backend/scripts/seed_equip_list_issuance_matrix.py`（幂等 · 不覆盖人工
配置 · 部署条目 `docs/deploy-prerequisites.md` §⑧）
⇒ ⇒ ⇒ 用例 **6 条**（`tests/services/equip_list/test_publish_via_signature_matrix.py`）
+ 端点闸 **11 条**（`tests/api/v1/test_equip_list_publish.py`）
⇒ ⇒ ⇒ **契约变更**：响应改「交付物 + 签署状态」⇒ 移除 `report_file_id` /
`status` / `published_at`（端点不再产出发布件 ⇒ 留着就是**恒为假字段**）
⇒ ⇒ ⇒ 前端**零调用方** ⇒ ⇒ ⇒ **零迁移**。

## TODO-309: `POST /report/generate` **仍可**生成 `EQUIPMENT_LIST` ⇒ 发布期闸只约束「发布」路径 🟡

**证据**（裁决实施批 D · 2026-12-15）：

- `app/services/report/report_service.py::generate` 接受 `report_type="EQUIPMENT_LIST"`
  ⇒ ⇒ ⇒ 那条路**不经过** `app/services/equip_list/publish.py` 的闸；
- ⇒ ⇒ ⇒ 直接调生成接口仍可拿到**未收敛**的设备一览表（闸只挂在新增的发布端点上）；
- ⇒ ⇒ ⇒ 本批**刻意**只在**新增发布端点**上挂闸（契约零变化 · 既有端点行为不动）
  ⇒ ⇒ ⇒ 收口方式（拦生成 / 生成后打标 / 让生成也走闸）**需产品定**。

**归属**：下批（须与 `TODO-240` 的闸口径**保持一致**）

↪️ **已关闭**（2026-12-18 · 完全清理批 2 · Task 5 · commit `4dd73f5d`）
⇒ ⇒ ⇒ 裁决口径 = **拦生成**：`POST /report/generate` 收 `EQUIPMENT_LIST`
⇒ 409（`assert_report_type_generatable`）⇒ ⇒ ⇒ 闸挂在 **API 端点 + worker**
两处入口 ⇒ ⇒ ⇒ ⚠️ **`report_service.generate` 本身没被拦**（那是
`build_publish_artifact` 的**内层**）⇒ ⇒ ⇒ 产出发布件那条路**不受影响**
（段 B 走 `build_publish_artifact`）⇒ ⇒ ⇒ 用例
`tests/api/v1/test_report_equipment_list_blocked.py` +
`tests/workers/test_report_tasks.py` ⇒ ⇒ ⇒ **零迁移**。

## TODO-311: 发布期闸的**边界口径**未定（设备非 CHECKED / 来源未知 / 空台账 / 窗口年龄） 🟡

**证据**（裁决实施批 D 评审 · 2026-12-15 · Spec 轴 C5/C6/A2）：

闸只有**两级**（计划 D2 裁决）：① `NEED_RECALC` ⇒ 硬阻断 · ② 来源已变而设备
仍 `CHECKED` ⇒ 窗口阻断 ⇒ ⇒ ⇒ 以下四种**口径未定义**：

| # | 情形 | 现状 | 为什么是问题 |
|---|---|---|---|
| 1 | 设备 `sign_status` ∈ {STALE, OBSOLETE, REVERSAL_PENDING …}（**非 CHECKED**）| **放行**（只有 NEED_RECALC 与「同步中」被拦）⇒ 交付出去的一览表里**含未审核的设备** | D2 只裁了两级 ⇒ **超出裁决 ⇒ 须产品定** |
| 2 | 设备行 `source_module` 为空 / 不在 dispatcher 表内 ⇒ **无法证明收敛** | **放行**（`statuses.get(key) is None` ⇒ 不算同步中）| 未知 ≠ 已收敛 ⇒ 至少应标出来 |
| 3 | 项目**没有任何设备行** | 放行 ⇒ 产出**空表 XLSX** 并记一条 `EQUIP_LIST_PUBLISHED` | 空台账发布算不算发布？ |
| 4 | 窗口**已开很久**（如 3 天）| 声明 60 秒即放行 ⇒ 「≤5 分钟」只约束**声明值**，不约束**实际窗口年龄** | ADR 的「≤5 分钟」到底约束哪个量？ |

**归属**：**产品裁决**（与 `TODO-308` 同类 ⇒ **不得由实现代裁**）

↪️ **已关闭**（2026-12-18 · 完全清理批 2 · Task 4 · commit `a569d8e3`）
⇒ ⇒ ⇒ 上面那张表的**四种情形全部硬阻断**（409 ×4）⇒ ⇒ ⇒
① 设备非 `CHECKED` ⇒ `EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED` ·
② 来源未知 ⇒ `EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN` ·
③ 空台账 ⇒ `EQUIP_LIST_PUBLISH_NO_EQUIPMENT` ·
④ 窗口年龄超限 ⇒ `EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`
⇒ ⇒ ⇒ 判据**集中在** `assert_publish_content_allowed`（内容闸 1~4 条
**段 A / 段 B 共用** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」结构上不可能）
⇒ ⇒ ⇒ ⚠️ **段 B（产出时刻）只核内容闸**（不核窗口年龄 —— 段 B 离段 A
已经过去（人要签名）⇒ ⇒ ⇒ 窗口年龄**必然超限** ⇒ ⇒ ⇒ 再核就**永远发不出去**）
⇒ ⇒ ⇒ 该自裁**显式登记**为 `TODO-335`（待裁 · **未代裁**）
⇒ ⇒ ⇒ 另「已批准 ⇒ 再发布 ⇒ 建一张**新**交付物（新编号）」⇒ 登记
`TODO-334`（待裁 · **未代裁**）⇒ ⇒ ⇒ **零迁移**。

## TODO-307: 裁决实施批 C 最终评审的 **6 条 MINOR + 1 条余项** —— **M1/M2/M4/M5/M7 + I6 已闭** ⇒ ⇒ ⇒ 只剩 **M8**（已排批 2） 🟢

**证据**（整支评审 `78724af4..17400393` · 延后登记，条目见台账
`.superpowers/sdd/2026-12-15-ruling-implementation-batch3/progress.md`）：

- **M1** · NOOP（设备已在 STALE/CHANGE_PENDING/CHANGED/OBSOLETE）也写
  `PROPAGATED` ⇒ 会复位未复位的失败 streak（清扫路径只选 `CHECKED` 行 ⇒ 难触发）；
- **M2** · `REVERSAL_PENDING` 不在「设备不在当前态」集合 ⇒ 会被记成扫描失败
  （清扫路径选不到它）；
- **M4** · 覆盖缺口（多模块同位号、来源无 `tag_number`、中途 commit、
  `source_service` 取值、`get_source_sign_statuses` 分块边界）；
- **M5** · `test_full_runs_equipment_linkage` 只断言 mock 被调用（mock 调用次数型）；
- **M7** · `_auto_sync_enabled` 对 JSONB `null` 也回落「启用」（管理员显式置 null
  会被当成启用）；
- **M8** · `propagate_to_equipment` 在生产上仍是死路径（`change_impact.py` 只放行
  `PipingResult`）⇒ 契约不变（计划内）；
- **I6 余项** · cron 仍 `unique=False`（一轮超时会与下一轮重叠 ⇒ 本批用**全局
  advisory lock** 让两轮串行 ⇒ ⇒ ⇒ 但调度层仍可重叠 ⇒ ⇒ ⇒ 改 `unique=True`
  影响面更大 ⇒ 延后）。

✅ **本批闭了 M1 / M2 / M4 / M5 / M7**（2026-12-16 · 裁决实施批 I · T7）⇒ ⇒ ⇒
M1 · NOOP 写 `reason="NOOP"`（**不再**复位未复位的失败 streak · 只有 MARKED 写 `PROPAGATED`）·
M2 · `REVERSAL_PENDING` 归入「设备不在当前态」⇒ 算 NOOP（**不算扫描失败**）·
M4 · 新增 `tests/services/test_equip_linkage_coverage.py`（14 例 · 多模块同位号 / 空位号 /
中途 commit / `source_service` 取值 / 分块边界）·
M5 · `scan_stale_full` 改**返回值** `{"marked": …, "linkage": …}`（调用次数型断言消失）·
M7 · 新增 `get_setting_entry` ⇒ 区分「键不存在」（默认启用）与「**显式 null**」（关闭）
⇒ ⇒ ⇒ ⚠️ **M8 / I6 仍未做**（M8 = 契约不变 · 计划内 · I6 = 改 `unique=True` 影响面更大）
⇒ ⇒ ⇒ 本条**部分闭** ⇒ ⇒ ⇒ 仍开着。

✅ **I6 已闭**（2026-12-17 · 完全清理批 1 · commit `bb46a253`）⇒ ⇒ ⇒ 三个 cron
（`scan-stale-full` / `scan-stale-incremental` / `reclaim-stale-report-tasks`）
的调度项改 **`unique=True`**
⇒ ⇒ ⇒ 同一档位**不会**因上一轮超时而再起一轮（**重叠**才是 I6 的根因
⇒ ⇒ ⇒ 全局 advisory lock 只让两轮**串行**、不让它们**重叠**）⇒ ⇒ ⇒
用例 `tests/workers/test_cron_unique.py`（+61 行）⇒ ⇒ ⇒ **零契约变更**。

⚠️ **M8 仍开着 · 已排进批 2**（2026-12-17 · 完全清理计划）⇒ ⇒ ⇒ 理由：
M8（`change_impact.py` 只放行 `PipingResult`）**必须与 `TODO-306`**
（哈希扫描扩到 8 个来源模块）**同批**⇒ ⇒ ⇒ 否则会出现「8 个模块开始被标 STALE、
但设备联动还按旧口径（来源 CHANGED ⇒ 设备 STALE）」的**行为窗口**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批只闭 I6** ⇒ ⇒ ⇒ 本条**部分闭** ⇒ ⇒ ⇒ 仍开着。

↪️ **已关闭**（2026-12-18 · 完全清理批 2 · Task 10 · commit 见提交信息）
⇒ ⇒ ⇒ **M8 已闭**：`change_impact.py` 的 `confirm-recalc` 白名单从「只有
`PipingResult`」放开到「**8 个来源模块** ∪ `PipingResult`」
⇒ ⇒ ⇒ 白名单 = **真相源派生**（`SOURCE_MODULE_SPECS` ⇒ 不手抄第二张表）
⇒ ⇒ ⇒ 取记录改成按 `record_type` 解析模型（复用 `_load_record` ⇒ 与
`confirm` / `manual-adjust` **同一句 404 文案** ⇒ 存在性不泄露）
⇒ ⇒ ⇒ `PipingResult` 的查询**逐字未变**（PK 列 = `pipe_id`）
⇒ ⇒ ⇒ 补 `RECORD_TYPE_REGISTRY` 的 **`PsvResult`**（8 个来源模块里**唯一**
此前没登记的 ⇒ 缺它 ⇒ `_load_record` 按类名找不到模型 ⇒ PSV 的 STALE 记录
在 `confirm` / `manual-adjust` 上**根本进不去**）⇒ ⇒ ⇒ 注册表 22 → 23 类
⇒ ⇒ ⇒ 用例 `tests/api/v1/test_change_impact_all_modules.py`（**9 条**：
8 个模块参数化各一例 + 「不在 8 个里的类型仍是 noop」）⇒ ⇒ ⇒ **零迁移**
⇒ ⇒ ⇒ ⚠️ **不在本 Task 顺手改**：`confirm_recalc` 调的 `scan_stale()` 仍是
**全局**（无 `project_id`）⇒ 跨项目连带标 STALE ⇒ ⇒ ⇒ 已登记 `TODO-338`
⇒ ⇒ ⇒ **待人核**（不在裁决范围 ⇒ **不代裁**）。
## TODO-150: AI 端点的权限模型待定（现在任何已认证用户都能调，但一律 501） 🟡

**现状**（2026-11-12 · P10-A）：

SPEC §3.2.1(1) 只写了 `Depends(current_user)`，**没说什么角色能调**
⇒ 本批按「任何已认证用户都能调（但一律 501）」实现
（⇒ 审计表能记下「谁在什么时候探过 AI 端点」）。

**何时定**：真开 AI 之前 ⇒ 谁该能用 AI（按项目角色？按全局角色？）须裁决
⇒ 否则一开就是「全公司都能调」。

⚠️ **订正（2026-12-11 · 批 A1 实测）——「一律 501」的表述已过时**：

- 2026-11-13 起加了**出口守卫** ⇒ ⇒ ⇒ AI 开着而 endpoint 不在内网 CIDR 内
  ⇒ ⇒ ⇒ 返 **503 `AI_ENDPOINT_NOT_INTERNAL`**（不是 501）⇒ ⇒ ⇒ 契约里
  **有 503 分支**（`app/api/v1/ai/routes.py` 的 `_AI_501`）。
- 实测确认：5 个端点的依赖只有 `current_actor`（认证）+ `_ai_egress_guard`
  ⇒ ⇒ ⇒ **没有任何角色闸** ⇒ ⇒ ⇒ 契约里**没有 403 分支**。

✅ **口径已定（2026-12-11 · 批 A1）** —— 已写进 **SPEC V1.3.2 §3.2.1(1.1)**：

- **预留期（今天）= 认证即可**（任何已登录用户都能调到 501）⇒ 契约保持「无 403」。
- **真开 AI 前 = 强制落角色闸**（连同 403 补进契约）⇒ ⇒ ⇒ 作为**上线前置**。
- ⚠️ **不写死角色集合** ⇒ ⇒ ⇒ 全局角色表（`ALLOWED_ROLES` · 7 值）、项目角色表
  （`VALID_PROJECT_ROLES` · 6 值）、ADR-0050 的 `can_sign()` 三者尚未收敛
  ⇒ ⇒ ⇒ 拍死会与 ADR-0050 冲突 ⇒ ⇒ ⇒ 留待 ADR-0050 落地时一并裁定。

⇒ ⇒ ⇒ **角色集合本身仍未定** ⇒ ⇒ ⇒ 本条**保持开启**。

---

---

## TODO-330: 词表归一映射 **M1 / M4 / M5 未核字** ⇒ `DESIGN` 一行都不能进库 🟡

**来源**：批 2 · Task 0 人核（映射表 §4）⇒ ⇒ ⇒ M2 / M3 已核（`owner` / 2026-12-18），
余 **M1 / M4 / M5** 三条**未核**。

**事实**：

- 迁移 `p10_029` **只映射已核字**（`PUBLISHED → ISSUED_FOR_USE` · `DRAFT → INFORMATION_ONLY`）
  ⇒ ⇒ ⇒ 归一后若还有不在 13 值词表内的取值 ⇒ ⇒ ⇒ **`RuntimeError`**（响亮失败，不猜映射）；
- ⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）未核 ⇒ ⇒ ⇒ `DESIGN` 一行都不能进库**
  （进了 ⇒ 迁移炸 ⇒ 这是**设计意图**，不是故障）；
- 两库实测**存量没有** `DESIGN`（`signature_matrices` 仅 2 行 ⇒ `DRAFT` ×1 · `PUBLISHED` ×1）
  ⇒ ⇒ ⇒ 迁移上线时**不受影响**。
- ⚠️ **2026-12-18 补一条实证（批 2 批末闸门）**：`DESIGN` **真实存在**于
  **PG 测试栈** `pcs_pgtest`（**旧版种子** `014397a8` 的产物 · 批 2 的种子已改成
  `ISSUED_FOR_DESIGN` / `ISSUED_FOR_USE`）⇒ ⇒ ⇒ 那个栈卡在 `p10_028` ⇒
  ⇒ ⇒ `p10_029` **当场 raise** ⇒ ⇒ ⇒ `p10_030` 永远上不去 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ **M1 不是纯理论风险** ⇒ ⇒ ⇒ ⇒ **处置路径见 `TODO-349`**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **但「补映射」仍只能由人核** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 本次**没有**往 `NORMALIZE_MAP` 里加 `DESIGN`
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **（不许代裁产品口径）**。

**归属**：**待人核**（人名 + 日期）⇒ ⇒ ⇒ 核完 ⇒ ⇒ ⇒ **补进 `NORMALIZE_MAP`** ⇒ ⇒ ⇒
**不许**由实现方替人核。

**证据**：`pcs-backend/alembic/versions/p10_029_normalize_matrix_version_purpose.py`
（`NORMALIZE_MAP`）· NOTE §4 / §7 · `tests/services/test_matrix_version_purpose_vocab.py`
（`test_migration_does_not_map_unverified_design_value` 钉住「不许偷偷映射」）·
`.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md` §5.0（HIGH-4）
↪️ **已关闭**（2026-12-18 · 人核落地 · `owner` / 2026-12-18）
⇒ ⇒ ⇒ **M1 / M4 / M5 三条全部核字** ⇒ ⇒ ⇒ 未核清单**清零**。
⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`**
（`pcs-backend/alembic/versions/p10_029_normalize_matrix_version_purpose.py`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**（原先 `raise RuntimeError`）。
⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」** ⇒ ⇒ ⇒ 那些值**本就在 13 值词表内**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **零条映射** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不许**写成 `（X → X）` 恒等映射
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （守卫里「旧值 ∉ 13 值词表」这条不变量把它挡掉）。
⇒ ⇒ ⇒ 守卫改写（`tests/services/test_matrix_version_purpose_vocab.py`）：
`test_migration_does_not_map_unverified_design_value`
⇒ ⇒ ⇒ ⇒ ⇒ **`test_migration_maps_signed_off_legacy_values`**（M1 / M2 / M3 三条都在）
⇒ ⇒ ⇒ `test_migration_fails_loudly_on_unverified_legacy_purpose`
⇒ ⇒ ⇒ ⇒ ⇒ 例子**从 `DESIGN` 换成真正未知的 `LEGACY_OLD_PURPOSE`**
⇒ ⇒ ⇒ ⇒ ⇒ （`DESIGN` 已核 ⇒ 用它当「未核」的例子 ⇒ **语义反了 ⇒ 会骗人**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **「宁可失败也不猜」这条承诺仍在**。
⇒ ⇒ ⇒ 真库证据（新增）：`pcs-backend/tests/scripts/test_p10_029_normalize_pg.py`
（**2 条** · PG 车道 · 真 PG 上插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一 ⇒ **只改这一行**）
⇒ ⇒ ⇒ ⚠️ 「`DESIGN` 一行都不能进库」这条限制**随 M1 核字解除**。

---

## TODO-349: PG 测试栈的**存量旧值**会卡住 fail-loud 的 `p10_029` ⇒ 需要一条**可脚本化**的清理路径 🟡

**来源**：批 2 批末闸门 · **PG 车道首跑红 2 条**（⇒ 见
`.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md` §5.0 · HIGH-4 / HIGH-5）。

**事实**：

- `pcs_pgtest`（PG 车道的**专属**测试库）**停在 `p10_028`** ⇒ ⇒ ⇒ 里面留着
  **旧版种子**（`014397a8` · P10-B）写的行 ⇒ ⇒ ⇒ 其中 `signature_matrices` /
  `deliverables` 的 `version_purpose = 'DESIGN'` ⇒ ⇒ ⇒
- ⇒ ⇒ ⇒ `p10_029` 归一后**残留旧值检查**命中 ⇒ ⇒ ⇒ **`raise RuntimeError`**
  ⇒ ⇒ ⇒ ⇒ **这是设计意图**（M1 未核 ⇒ 不猜映射）⇒ ⇒ ⇒ ⇒ **不是故障**；
- ⇒ ⇒ ⇒ 迁移卡住 ⇒ ⇒ ⇒ `p10_030`（新表 `project_issuance_matrix_bindings`）**永远上不去**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「清库作用域要满足真 PG 外键」那条用例也一起红（表不存在）。

**本次处置（手工 · 已跑通）** ⇒ 删掉**旧种子**留下的 3 行（**只删过时行 · 不碰产品口径**）：

```sql
DELETE FROM project_signature_matrix_bindings WHERE matrix_id = '<旧 FLOW_MATRIX_ID>';
DELETE FROM deliverables                    WHERE deliverable_id = '<旧 FLOW_DELIVERABLE_ID>';
DELETE FROM signature_matrices              WHERE matrix_id = '<旧 FLOW_MATRIX_ID>';
```

⇒ ⇒ ⇒ 然后**车道自己的** `alembic upgrade head` + `seed` 把它们按**当前**种子重建
（⇒ ⇒ ⇒ `ISSUED_FOR_USE` / `ISSUED_FOR_DESIGN`）⇒ ⇒ ⇒ PG 车道复跑 **64 passed / exit 0**。

⚠️ **为什么不能靠 `seed_e2e_flows.py --reset`**：清库走 **ORM metadata** ⇒ ⇒ ⇒
它要查**新表** `project_issuance_matrix_bindings` ⇒ ⇒ ⇒ 那张表恰恰**还没建**
⇒ ⇒ ⇒ ⇒ **迁移卡住 ⇒ reset 也卡住** ⇒ ⇒ ⇒ ⇒ **死锁** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须先手工清（或重建测试栈）** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⚠️ **为什么不能靠往 `NORMALIZE_MAP` 加 `DESIGN → …`**：`M1` **未核字**
⇒ ⇒ ⇒ **不许代裁产品口径** ⇒ ⇒ ⇒ ⇒ ⇒ 见 `TODO-330`。

**待办**：把上面这套「清测试栈存量旧值」**脚本化**（例如
`scripts/clean_legacy_version_purpose.py` · 只清**不在 13 值词表内**的行）
⇒ ⇒ ⇒ ⇒ **或者**把 PG 测试栈改成**每次车道前重建**（代价：慢）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **两条路都还没选** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**归属**：**待裁**（脚本化 vs 重建）· **不影响产品口径**。

**证据**：`pcs-backend/alembic/versions/p10_029_normalize_matrix_version_purpose.py`
（`upgrade()` 末尾的残留检查）· `pcs-backend/scripts/pytest_pg.sh` ·
`.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md` §5.0

---
↪️ **已关闭**（2026-12-18 · M1 核字 ⇒ **根因在源头解决**）
⇒ ⇒ ⇒ 存量 `DESIGN` 行现在由**迁移自己归一**（`DESIGN → ISSUED_FOR_DESIGN`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不再卡住** `p10_029` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不需要**「可脚本化清理路径」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （也不需要「每次车道前重建测试栈」）
⇒ ⇒ ⇒ 真库证据：`pcs-backend/tests/scripts/test_p10_029_normalize_pg.py`
（**2 条** · PG 车道）：① 真 PG 上插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一为
`ISSUED_FOR_DESIGN` ⇒ 快照比对证明**只改这一行**；
② **真正未知**的旧值（`LEGACY_OLD_PURPOSE`）⇒ 迁移**仍 `raise RuntimeError`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「宁可失败也不猜」**没被放宽**。
⇒ ⇒ ⇒ ⚠️ **残留（不另开条目）**：**真正未知**的旧值（词表外 + 未核）仍会挡住
迁移 ⇒ ⇒ ⇒ 那时的处置仍是**人工**清理 ⇒ ⇒ ⇒ 但**已知**的旧值只有 `DESIGN` 一个
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 它已核 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条的前提已不存在**。
⇒ ⇒ ⇒ `bug-2413` 里记的 3 条手工 `DELETE`（旧种子残留）⇒ ⇒ ⇒ **不再需要**。

---
## TODO-312: 设备一览表的**发布动作在前端无入口**（只有契约生成的类型） 🟡

**证据**（裁决实施批 D 批末自检 · 2026-12-15）：

- 后端新增 `POST /api/v1/equipment-list/publish`（裁决实施批 D · 已落地并过批末闸门）；
- 实测 `pcs-frontend/src/` 全量 grep `equipment-list/publish` ⇒ ⇒ ⇒ **只命中**
  `src/types/api.d.ts`（契约生成的类型）⇒ ⇒ ⇒ `src/api/equipList.ts` **没有**该端点的
  封装 · `src/pages/equip/EquipmentListPage.tsx` **没有**发布按钮
  ⇒ ⇒ ⇒ **端点目前只能手工 curl 用**；
- 闸的 409 会带 `detail`（窗口快照：同步中台数 + 设备 id 样本）
  ⇒ ⇒ ⇒ 前端要渲染「哪几台在窗口里」+ 声明窗口的交互（秒数 / 理由）
  ⇒ ⇒ ⇒ **交互口径需产品定**：按钮放哪 · 谁能看到 · 声明要不要单独留痕。

**归属**：前端批（可与 `TODO-308` 的签署矩阵一起定 ⇒ **不由实现代裁**）

⚠️ **口径订正**（2026-12-16 · 裁决实施批 F）：批 F 的计划把本条标成
「并入本批」⇒ ⇒ ⇒ 但本批实际落地的是**配置资产**（`config_assets`）的
提交 / 审批 / 发布 / 下架接线（属 `TODO-314` 同族）⇒ ⇒ ⇒
**本条（设备一览表的发布动作在前端无入口）仍然没做** ⇒ ⇒ ⇒ **仍开着** ⇒
交互口径（409 的 `detail` 怎么渲染 · 窗口声明的秒数 / 理由怎么收）
**仍待产品裁** ⇒ ⇒ ⇒ 不由实现代裁。

⚠️ **本批仍不做**（2026-12-16 · 裁决实施批 I）⇒ ⇒ ⇒ 理由同上（交互口径**待产品裁**
⇒ ⇒ ⇒ **不代裁**）⇒ ⇒ ⇒ 本条**仍开着**。

## TODO-290: 前端 `LoginPage` **只有 mock 登录表单** ⇒ ⇒ ⇒ 真实 LDAP 登录**无前端入口** 🟡

**来源**：2026-12-13 · 清理计划 §236 收尾时**从 `TODO-236` 正文里拆出**
（`TODO-236` 闭的是**端到端覆盖**缺口；这条是**功能**缺口 ⇒ ⇒ ⇒ 混在一起闭掉
= 把没做的功能混进「已闭」⇒ ⇒ ⇒ 本仓最恨的假绿形状）。

**证据**（2026-12-13 · 实测）：

- 前端 `LoginPage` 的表单**只有 mock 登录**（选角色 + 登录）⇒ ⇒ ⇒
  **没有**用户名/口令输入框 ⇒ ⇒ ⇒ 用户**无法**用 LDAP 账号登录；
- ⇒ ⇒ ⇒ 后端 `POST /api/v1/auth/login`（真 LDAP bind）**有** E2E 覆盖了
  （`tests/e2e_flows/test_e2e_ldap_login.py`）⇒ ⇒ ⇒ 缺的是**前端入口**；
- ⇒ ⇒ ⇒ 真后端通道 `scripts/serve_e2e_backend.sh` 仍**硬编码**
  `PCS_ENABLE_MOCK_LOGIN=true` ⇒ ⇒ ⇒ 前端**只能**走 mock 通道。

**归属**：独立批（前端登录页加 LDAP 表单 + 真后端通道按环境开 mock 开关）。
⚠️ **本条不做**「后端关掉 mock 登录」—— 那要**同时**有人能登进去
⇒ ⇒ ⇒ 否则前端**谁都登不进**。

## TODO-220: 前端 `react-router` v6 → v7 的**破坏性升级**（**4 条 advisory · 含 1 条 high**）⇒ ⇒ F4 不做 ⇒ ⇒ **待人裁** 🟡

**来源**：2026-12-01 · P10-F · F4-T2（`npm audit --production`）

**现状**：⚠️ **2026-12-11 复核 —— 已从 2 条涨到 4 条**（`npm audit --json` 实测 ·
`react-router` 包级 severity = **high** · `react-router-dom` = moderate ·
实测装的版本 = **`6.30.6`** · 受影响区间 `6.0.0 - 7.18.2`）：

| advisory | 严重度 | 内容 | 修复版本 |
|---|---|---|---|
| `GHSA-wrjc-x8rr-h8h6` | moderate | `<Link>` / `useNavigate` 的**反斜杠**绕过 ⇒ open redirect | ≥ 7.18.0 |
| `GHSA-337j-9hxr-rhxg` | moderate | `deserializeErrors()` 的**任意构造器注入**（**SSR hydration** 路径）| ≥ 7.18.0 |
| `GHSA-7m2v-44vx-v55w` | moderate | `redirect()` 路径里的 **tab 字符**绕过 ⇒ open redirect（**CVE-2026-53669 / CVE-2026-40181 的绕过**）| ≥ 7.18.3 |
| **`GHSA-x8j4-g9rr-8j87`** | **high** | **`matchPath` / `matchRoutes` 尾斜杠处理的**多项式时间 ReDoS**** | ≥ 7.18.3 |

- 修复版本要求 **`react-router-dom` ≥ 7.18.3**（⚠️ 原文写「都要求 7.18.7」——
  那是当时两条 advisory 的口径；现在**最高门槛是 7.18.3**）⇒ ⇒ ⇒ `npm audit fix --force`
  ⇒ ⇒ ⇒ **跨大版本**（v6 → v7）⇒ ⇒ ⇒ **破坏性变更**。
- ⚠️ **可达性**（**2026-12-11 逐条重判** —— 原文只判了前两条，且写「两条都不可达」）：
  - **#1（反斜杠 open redirect）**：需要「把用户可控字符串喂给 `to=`」
    ⇒ ⇒ ⇒ 本仓的导航目标**全是代码里的常量路由** ⇒ ⇒ ⇒ **当前不可达**。
  - **#2（SSR hydration 构造器注入）**：本仓前端是**纯 SPA**（`vite` + `createRoot`）
    ⇒ ⇒ ⇒ **不可达**。
  - **#3（tab 字符 open redirect）**：限定 `redirect()` 路径 ⇒ ⇒ ⇒
    实测**全仓 `redirect()` 零调用** ⇒ ⇒ ⇒ **当前不可达**。
  - **#4（ReDoS · high）**：⚠️ **可达性判断与前三条不同** ——
    `src/App.tsx:60` 用 **`createBrowserRouter`** ⇒ ⇒ ⇒ 路由匹配跑在
    **`matchRoutes` / `matchPath`** 上 ⇒ ⇒ ⇒ 而**浏览器地址栏里的路径是用户可控的**
    ⇒ ⇒ ⇒ ⇒ ⇒ **「构造一个长串尾斜杠的 URL ⇒ 多项式时间匹配」在纯 SPA 里也成立**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原「两条都不可达」的豁免理由对这一条不成立**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **不是「不可达」，是「未评估影响面 + 未定是否值得大版本升级」**。

**为什么不自己拍**：v6 → v7 会动**路由实现**（`createBrowserRouter` 的 data API、
`errorElement` 语义变化…）⇒ ⇒ ⇒ 那是一次**独立的重构批**，不是扫描批的顺手活
⇒ ⇒ ⇒ F4 的纪律是「**产出证据与清单，不偷偷加功能**」⇒ ⇒ ⇒ 登记。

**要做的**（人裁）：

- 选项①：**升 v7**（独立批 ⇒ ⇒ ⇒ 跑全量 vitest + 浏览器回归 + 逐条路由核对）
- 选项②：**豁免**（写进 `docs/production-readiness-F4-evidence.md` 的处置表
  ⇒ ⇒ ⇒ ⚠️ **理由必须按 4 条逐条写实**（不能再说「两条都不可达」）
  ⇒ ⇒ ⇒ 前三条写「**当前不可达**」+ 各自的触发条件
  ⇒ ⇒ ⇒ **第 4 条（ReDoS · high）写「可达但未量化」** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 触发条件 = 前端接 SSR / 接用户可控跳转 / **URL 路径可被外部构造**）
  ⇒ ⇒ ⇒ ⚠️ **建议口径**（2026-12-11 复核）：**重写豁免理由、不升级 v7**
  ⇒ ⇒ ⇒ ⇒ 理由 = 升 v7 是破坏性大版本，收益不足以现在动
  ⇒ ⇒ ⇒ ⇒ 但**豁免表里那条 high 不能一笔带过** ⇒ ⇒ ⇒ ⇒ 要么量化影响面
  ⇒ ⇒ ⇒ ⇒（路径长度上限 / 单请求最坏耗时），要么在**网关 / 反代**上做 URL 长度限制。

**归属**：下一批的产品口径裁决（与 TODO-206 同类 · **交人**）

---

## TODO-289: **68 个**同名手写类型**逐个迁为契约派生**（② 23 个可机械改 · ③ 45 个需人工核） 🟡

**证据**（2026-12-13 · 清理计划 §1.5 · D7-A 实测）：

`TODO-064` 已于 2026-12-13 闭合（**判据 + 棘轮**已落地）⇒ ⇒ ⇒ 但它治的是
「**看不清**」⇒ ⇒ ⇒ 债本身（同一契约两份手抄）**还在**⇒ ⇒ ⇒ **本条是那个债本身**。

三档判据（`pcs-frontend/scripts/handwritten-types-inventory.mjs` · 基线
`pcs-frontend/scripts/handwritten-types-baseline.json`）跑出来的**当前分布**：

| 档 | 数量 | 含义 | 动作 |
|---|---|---|---|
| ① `DEAD` | **0** | 零消费方 | 删（当前无） |
| ② `REEXPORT` | **23** | 字段名 / 粗分类 / 必填集与契约**一致** | **机械改成** `export type X = components['schemas']['X']` ⇒ 消费者零改动 |
| ②b `CONTRACT` | **17** | **已经**是契约派生 | 不用动 |
| ③ `MANUAL` | **45** | 字段不在契约里 / 类型不符 / 必填集不同 / 别名比不了 | **人工核清单**（脚本已列出**逐条原因**） |

⇒ ⇒ ⇒ **本条 = ② 23 个 + ③ 45 个 = 68 个**（②b 那 17 个已完成）。

**Why 还不做**：
- ② 的 23 个虽然判据机械 ⇒ ⇒ ⇒ 但**改完仍要 `tsc` 说话**（判据只到
  「字段名 + 粗分类 + 必填集」这一层 ⇒ 不覆盖嵌套结构 / 可空性）⇒ ⇒ ⇒
  要**逐个模块**改 + 跑 vitest ⇒ ⇒ ⇒ 属**独立批次**（一次一个模块：
  先 grep 消费方 → 改 import → `npm run typecheck` + `npm run test`）。
- ③ 的 45 个**大多卡在「必填集不同」**（`required-set-differs`）⇒ ⇒ ⇒
  那不是改名 ⇒ ⇒ ⇒ 是**契约与手写的必填口径本来就不同** ⇒ ⇒ ⇒
  要逐个问「哪边对」⇒ ⇒ ⇒ **可能牵出业务口径问题**（⇒ 交人）。

**归属**：独立批次（② 23 个可先做 · ③ 45 个按模块逐个核）。

**为什么不用 `TODO-064` 继续挂**：`064` 的闭环定义是「**三档机械判据 + 纳入
`api:audit-types` 棘轮**」（D7-A）⇒ ⇒ ⇒ 那已经做完 ⇒ ⇒ ⇒ 继续挂在 `064`
名下 = 「判据做了但没人看清单」⇒ ⇒ ⇒ **拆条**（编号是追溯索引 ⇒ 拆得动）。

- **严重度**：MEDIUM（当前无功能故障；③ 的那些少字段时**静默**）
- **关联**：`TODO-064`（已闭 · 判据与棘轮）· `pcs-frontend/scripts/audit-handwritten-types.mjs`
  （`--ratchet` 退出码 1）· `pcs-frontend/tests/types/handwritten_types_verdict.test.ts`

### TODO-040: PIPE_NET 完整版（reactflow / 布局 / 环路检测 / 序列化）

- **证据**: `package.json` 无 reactflow/dagre/elkjs 依赖；`PipeNetTopologyPage.tsx` 仍手写 SVG。
- **Owner**: 待认领

### TODO-026: P5 模块平铺字段 / data_sheet_json 展开（**✅ 已闭 · 2026-12-19**）

- **What**: `app/models/calc.py` 里 **13 个结果类**带 `input_json`/`output_json` 容器
  ⇒ ⇒ ⇒ **只有 `CoolingTowerResult` 额外有 `data_sheet_json`**（`:1064` · DICT-007 §SUP-012 的 14 子结构）
  ⇒ ⇒ ⇒ **其余 12 个仍是纯容器**。
  ⚠️ 原文写「10 张结果表里 9 张」—— 那是 2026-10 的旧数（已过期）。
- **证据**（**列定义行** · 2026-12-11 复核）: `app/models/calc.py` — Vessel:424 · SepEquip:677 · Heat:703 ·
  Cv:831 · Restriction:943 · Flare:400 · PipeNetwork:139（另 Flash:54 · Pump:184 · TwoPhase:643 ·
  Psychro:1148 · Thermosiphon:1309）。
  **现成模板**: `CoolingTowerResult` 已按 DICT-007 §SUP-012 加了 14 子结构
  （`calc.py:1000-1080` · `data_sheet_json` 在 `:1064`），照它做剩下 12 个。
- **Owner**: 待认领

#### ⚡ 批 4b 进展（2026-12-19 · `TODO-026` **不闭**）

**已做 7 个**（试点 4 + 铺开 3）—— 模板 = **可空 JSONB 列 + 契约字段 + 透传**
（⚠️ **服务端不组装**：客户端送什么就逐字落什么 ⇒ 与 `CoolingTowerResult` 同形）：

| 结果表 | DICT 出处 | 顶层键 | 契约模型 | 迁移 |
|---|---|---|---|---|
| `filtration_results` | 第九部分 §9.1 | 7 | `FiltrationDataSheet` | `p10_031` |
| `cost_est_results` | SUP-014 §2.1 | 7 | `CostEstDataSheet` | `p10_031` |
| `sep_equip_results` | 第八部分 | 6 | `SepEquipDataSheet` | `p10_031` |
| `vessel_results` | 第二部分 §2.2/2.3/2.4/2.5 | 9 / 15 / 8 / 9（**并集**）| `VesselDataSheet` + `VesselDataSheetAny` | `p10_031` |
| `restriction_results` | SUP-013 §2.1 | 7 | `RestrictionDataSheet` | `p10_032` |
| `cv_results` | SUP-004 §2.1 | 19 | `ValveDataSheet` | `p10_032` |
| `pump_results` | SUP-006 §2.1（液力透平）| 18 | `TurbineDataSheet` | `p10_032` |

**还剩 8 个残留**（**不硬造** · 逐条理由落
`docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md` §2）：
`HeatResult`（结构有 · **缺载体端点**）· `FlashResult` / `PipeNetworkResult` /
`FlareSystemResult` / `PsychroResult` / `OpenChannelResult`
（DICT 对应章节 = **已在列的** `input_json`/`output_json`/`cross_section_json` 等
⇒ **重复造列**）· `TwoPhaseResult` / `ThermosiphonCirculationResult`
（DICT-007 **无对应章节** ⇒ 无键清单）。

⚠️ **下一批候选（结构有 + 载体有，但不在原 12 类里）**：
`PsvResult`（DICT-009 第三部分 · 10 键 · `psv_results` 有 `data_sheet_json` 规格）。

⚠️ **叶子级建模延后** —— 本批**只钉顶层键**（FILTRATION §9.1 一张表就有 40+ 叶子）
⇒ ⇒ ⇒ 唯一例外 = CV（SUP-004 §2.2 有**完整叶子类型表** ⇒ 已精确建模）。

#### ✅ 2026-12-19 批 4 收口（关闭）

- **7 个已落地**：FILTRATION · COST_EST · SEP_EQUIP · VESSEL · RESTRICTION · CV · PUMP
  （可空 JSONB 列 + 契约字段 + 客户端逐字透传；迁移 `p10_031` / `p10_032`）。
- **8 个裁决不做**（逐条理由落 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md` §2/§7）：
  - **5 个已有等价列**：FLASH · PIPE_NET · FLARE_SYS · PSYCHRO · OPEN_CHANNEL
  - **2 个无 DICT 章节**：TWO_PHASE · THERMOSIPHON
  - **1 个无透传载体**：HEAT（`import-htri` 只写 39 标量 + 3 JSONB 平铺列 ·
    `weight-estimate` 只更新重量 ⇒ 均不接收 `ache_data_sheet_json` 嵌套结构；
    `GET /heat/{id}` 与报表数据源 `HEAT_RESULTS` 仍可输出换热器数据表，
    但走的是平铺列而非 `data_sheet_json` 客户端透传容器）
- **下一批候选**：`PsvResult`（DICT-009 第三部分 · 10 键 · 有 `data_sheet_json` 规格）。

## TODO-347: 前端 `ProjectTemplatePage` RF-6 是**负载型 flake**（全量并行下 `waitFor` 超时）✅ 已闭（2026-12-19）

**现象**（2026-12-18 · 批 2 Task 12 实测）：

前端 vitest 全量跑 ⇒ `tests/pages/config/ProjectTemplatePage.test.tsx` 的
RF-6（新建模板**校验失败** ⇒ 不发请求）**红**（`waitFor` 等「请填模板名称」超时）
⇒ ⇒ ⇒ **单跑该文件 ⇒ 9/9 PASS** ⇒ ⇒ ⇒ **全量重跑 ⇒ 163/163 全绿 exit 0**
⇒ ⇒ ⇒ ⇒ 判为**负载型 flake**（并行度下 antd 弹窗渲染慢于 `waitFor` 默认超时）。

⚠️ **不是本批引入**：该文件最后一次改在 **batch-g**（`a11b006e`）⇒ ⇒ ⇒ 本批前端只动了
`openapi.snapshot.json` / `src/types/api.d.ts` / 一份 mock seed ⇒ ⇒ ⇒ **与本批无关**。

**为什么本批不修**：最直接的改法是给该用例的 `waitFor` 放宽超时 ⇒ ⇒ ⇒
**那是「把闸放宽」** ⇒ ⇒ ⇒ **不许偷偷放宽** ⇒ ⇒ ⇒ 显式登记。

**待裁**：⇒ 要不要给这几个治理页用例统一加超时参数？
⇒ ⇒ ⇒ 或改成「先 `await` 弹窗渲染完成再点确定」⇒ ⇒ ⇒ **交人 / 下批**。

**关联**：批 1 也记过同族的负载型 flake（`test_observed_p99_under_500ms`）
⇒ ⇒ ⇒ 本仓 vitest **需要一条「全量 + 单跑」双跑的约定** ⇒ ⇒ ⇒ 待裁。

#### 2026-12-19 批 4a 复核（**把它坐实为「负载型」· 并给出反证**）

批 4a 改的是**后端载荷 schema**（前端只重生成 `openapi.snapshot.json` + `api.d.ts`）
⇒ ⇒ ⇒ 前端 vitest 全量跑 **3 连红**（`RF-6` 的 `waitFor` 1000ms 超时）⇒ ⇒ ⇒ 遂做**归因**：

| 实验 | 树的状态 | 结果 |
|---|---|---|
| ① ~ ③ | 批 4a 改动树 | **3 连红**（`RF-6` 用时 2681~2782ms ⇒ 超 `waitFor` 1000ms 预算）|
| ④ | 同一棵树（**一字未改**）| **绿**（`RF-6` 2131ms）|
| ⑤ ~ ⑧ | 回退 `openapi.snapshot.json` / `api.d.ts`（其余不变）| **4 连绿**（`RF-6` 2189~2359ms）|
| ⑨ ~ ⑩ | **再**装回新 snapshot（同一棵树）| **2 连绿**（1400/1400）|

⇒ ⇒ ⇒ **同一棵树 3 红后 2 绿 ⇒ ⇒ ⇒ 判据不可复现 ⇒ ⇒ ⇒ 不是内容因果**
⇒ ⇒ ⇒ 且「回退 snapshot ⇒ 绿」的那 4 次**恰好**都在**机器负载较低**的时段
⇒ ⇒ ⇒ 本机当时有**外部** `bun` 进程常驻 **140% CPU**（`load average` 15+）
⇒ ⇒ ⇒ **坐实：负载型 flake**（与 `TODO-347` 原判一致）。

⚠️ **反证链（为什么能排除「本批引入」）**：
① `src/` **零处**引用 `openapi.snapshot.json`（只有 `tests/` 下的棘轮读它）；
② `api.d.ts` 在 `src/` 里**全部是 `import type`** ⇒ 运行时**根本不加载**；
③ `ProjectTemplatePage` 的 worker 与读 snapshot 的文件**互相隔离**
（vitest 默认 `isolate: true` + `pool: 'forks'`）⇒ ⇒ ⇒ 两条路**没有共享状态**；
④ 全量跑的**总时长新旧一致**（66~69s）⇒ ⇒ ⇒ 不是「变慢」。

⇒ **本批闸门结论**：批 4a 的前端车道**最终跑绿**（165 文件 / 1400 用例 = 批 3 baseline）
⇒ ⇒ ⇒ **不放宽任何超时**（`waitFor` 一行未改）⇒ ⇒ ⇒ 保持 `TODO-347` 开着。

**待裁（不变）**：⇒ 要不要给这几个治理页用例统一加超时参数？
⇒ ⇒ ⇒ 或改成「先 `await` 弹窗渲染完成再点确定」⇒ ⇒ ⇒ **交人 / 下批**。

#### ✅ 2026-12-19 批 4 收口（关闭）

- **修法**（**未放宽任何超时**）：RF-6 在点「确定」前先用 `waitFor` 等
  `.ant-modal-footer .ant-btn-primary` 真正挂载到 DOM（标题出现 ≠ footer 已渲染），
  再 `fireEvent.click` ⇒ 消除高负载下 `querySelector` 拿到 `null` 的竞态。
- **证据**：`ProjectTemplatePage.test.tsx` 单跑 9/9；全量 vitest **166 文件 / 1416 用例**
  两轮均 exit 0（含本轮类型重生成后树）。

## TODO-355: 批 4a 未做的 A6 簇 —— 6 个 calc-chain `result` 载荷**仍是裸 object**（`TODO-039` 的残余）✅ 已闭（2026-12-19）

- **证据**：`pcs-backend/scripts/check_openapi_payload_coverage.py` 实测（2026-12-19 · 批 4a）
  裸字段 **71 → 50** ⇒ ⇒ ⇒ 残余 50 里含 6 个 calc-chain `result`：
  `POST /pump/calc-chain` · `POST /flash/calculate` · `POST /pipe-net/solve`（`edge_flows`）·
  `POST /psv/calculate` · `POST /sep-equipment/calculate` · `POST /vessel/calculate`。
  ⚠️ **`TODO-039` 正文「证据二」明确点了 `POST /pump/calc-chain` 与 `POST /flash/calculate`**
  ⇒ ⇒ ⇒ **`TODO-039` 本批不闭**（本批只闭了 A1 / A2 / A3 / A4 / A5 / A7 六簇）。
- **为什么本批不做**（实测估量，不是拍脑袋）：这 6 个载荷合计 **≈120~200 个手写字段**，
  其中 `pump` / `psv` / `vessel` 的 result **内嵌 dataclass**
  （`PumpSelectionResult` / `NpsHaResult` / `PumpCurveInterp` / `relief_area` / `orifice` 等）
  ⇒ ⇒ ⇒ **每个字段都是一处潜在运行期类型不符**（不符 ⇒ 500）
  ⇒ ⇒ ⇒ 风险/代价比本批其余六簇都差。
- **不阻塞 4c**：`pcs-frontend/scripts/handwritten-types-baseline.json` 的 **45 条 MANUAL**
  实测**分布** = `open-channel 9 / cost-est 7 / psychro 7 / filtration 7 / flare 5 / heat 4 /
  checklist 2 / cool_tower 2 / records 1 / workspace 1`
  ⇒ ⇒ ⇒ **没有一条落在 flash / pipe / pump / psv / sep-equip / vessel**
  ⇒ ⇒ ⇒ **A6 不是 4c 的前置** ⇒ ⇒ ⇒ 可以后置。
- **Owner**: 待认领 ⇒ 建议独立子批（4a-2 或 4e）⇒ 逐端点补 `result` 具名模型 + 契约测试。

#### ✅ 2026-12-19 批 4 收口（关闭）

- 新增 `pcs-backend/app/schemas/calc_results.py`（6 个 `result` 载荷模型）并接入
  `CalcChainResponse.result`（pump / pipe）· `CalculateResponse.result`（flash / psv /
  sep_equip / vessel）⇒ 6 个字段全部具名 ⇒ **裸字段 50 → 38**。
- ⚠️ **路径订正**：原条目把 PIPE 写成 `POST /pipe-net/solve` 的 `edge_flows`，但该字段早已是
  类型化数组；实际裸字段是 `POST /pipe/calc-chain` 的 `result`（本轮已补型）。
- 契约测试：`test_payload_schema_clusters.py` 纳入 A6 六 schema + `test_a6_result_shapes_expose_known_keys`；
  前端生成类型后补齐旧 mock 形状（vessel / sep-equip / psv）。
- OpenAPI 契约产物重生成 + `gate_08_openapi_contract.sh` exit 0；`TODO-039` 仍开（残余 32）。

## TODO-356: 裸字段闸把**类型化 map** 也计成裸字段 ⇒ 50 笔债里约 18 笔是假的（待人裁）✅ 已闭（2026-12-19）

- **证据**：`pcs-backend/scripts/check_openapi_payload_coverage.py` 的 `_is_bare`
  只看「有没有 `properties` / `items`」⇒ ⇒ ⇒ `dict[str, float]`
  （OpenAPI 里 = `additionalProperties: {type: number}`）**也算裸**
  ⇒ ⇒ ⇒ 而这类字段**前端 `openapi-typescript` 已经能生成**（`Record<string, number>`）⇒ **不是债**。
- **实测口径**（2026-12-19 · 批 4a）：原 71 个里 **41 个是真债**（`additionalProperties: true`
  的**无类型** map）⇒ ⇒ ⇒ 71 → 50 之后，**真债约 23**（50 − 约 18 类型化 map − 约 9 其他形态）
  ⇒ ⇒ ⇒ **别把「50」当成「50 笔债」**。
- **为什么不自己改闸**（⇒ **交人裁**）：改 `_is_bare` 的判定口径 = **放松闸**
  ⇒ ⇒ ⇒ 但改的方向是「让闸更准」（少算**已经能生成**的）而不是「少查」
  ⇒ ⇒ ⇒ **属人工裁决**：口径一变，基线数字的含义也变（50 → ~23）
  ⇒ ⇒ ⇒ **需人裁后才动**（本批**没动**闸的口径 ⇒ 只把基线 71 → 50）。
- **Owner**: 待人裁（裁「闸口径是否收紧为『只算无类型 map』」）。

#### ✅ 2026-12-19 批 4 收口（关闭）

- **裁决**：收紧口径为「只算无类型 map」——`additionalProperties` 是**具名 schema / 类型**
  的 map（如 `dict[str, float]`）不再计为裸字段；`additionalProperties: true` / `{}` / 缺失
  仍计为裸。
- 落地：`scripts/check_openapi_payload_coverage.py` 新增 `_has_typed_map`；镜像口径同步到
  `test_payload_schema_clusters.py` / `test_open_channel_payload_schema.py`；
  `test_check_openapi_payload_coverage.py` 覆盖类型化 map 与无类型 map。
- 结果：**50 → 38**（连同 A6 收口）⇒ 最终 **32**，基线 `BASELINE_BARE_FIELDS` 下调至 **32**；
  全量实测 **146/178（82.0%）· 490 schemas · 32 裸**。

## TODO-357: `PipeClass.sch_series_json` 的 ORM 类型注解与实际形状**不一致**（低危）✅ 已闭（2026-12-19）

- **证据**：`pcs-backend/app/models/config_domain.py:302` 声明
  `sch_series_json: Mapped[list] = mapped_column(JSONB)`
  ⇒ 但 `app/schemas/pipe_class.py` 声明 `sch_series_json: dict[str, str]`
  ⇒ 且写入方 `app/services/pipe_class_import_service.py:394` 实际写 `dict(sch_map)`（**dict**）。
- **为什么不是 bug**：JSONB 列运行时**两种形状都存得下** ⇒ ⇒ ⇒ 读写都不炸
  ⇒ ⇒ ⇒ 只是 **ORM 注解撒谎**（说 list，实际 dict）⇒ ⇒ ⇒ 静态类型检查与读者都会被误导。
- **为什么没顺手改**：本批只碰载荷 schema；改 ORM 注解**不改变任何运行时行为**
  ⇒ ⇒ ⇒ 属「与本批请求无关的清理」⇒ ⇒ ⇒ 按「外科手术式改动」原则 ⇒ **登记而不改**。
- **Owner**: 待认领（改一行 ORM 注解 + 一条 ORM↔schema 一致性测试）。

#### ✅ 2026-12-19 批 4 收口（关闭）

- `app/models/config_domain.py`：`PipeClass.sch_series_json: Mapped[dict[str, str]]`。
- 新增 `tests/schemas/test_pipe_class_schema.py::TestSchSeriesAnnotation`（ORM 注解与
  `PipeClassResponse` schema 字段均为 `dict[str, str]`）；相关 fixture 从 list 改 dict
  （`test_sup008_result_fields.py` / `test_pipe_chain.py` / `test_atmosphere_snapshot.py`）。

### TODO-039 + TODO-041: 前端类型来源唯一性 + MSW 契约冻结（✅ 已闭 2026-12-19 · 批 4 收口）

- **原 What（错的）**: 7 个 mock type 文件（pipeClass/flash/pipe/pump/pipeNet/pms/common）改 import 自 `./api`；
  MSW handlers 按 OpenAPI 重写。
- **⚠️ 重定范围结论（2026-10-08 实证）**：**这不是前端任务**，是**后端载荷债的下游**。
  原表述把「改 import」说成机械替换，会让下一个人白跑。

#### 证据一：前后端是同一份数据、两套命名，且**单位不一致**

flash 的 `FlashInput` vs 后端 `CalculateRequest`：

| 前端 | 后端 | 备注 |
|---|---|---|
| `h_kj_kg` | `H_target` | 焓 |
| `p_mpa` | `P_Pa` | **单位都不同**（MPa vs Pa） |
| `s_kj_kg_k` | `S_target` | |
| `t_k` | `T_K` | |
| `calc_type` / `stream_id` | 同名 | 仅这 2 个对得上 |

换 import 会全线崩，且 **`p_mpa` 传成 Pa 值的数字，TS 一样绿** —— 单位错不会被类型系统发现。

#### 证据二：**载荷在后端根本没定义**，这才是真堵点

8 个相关端点现在**全部**有 `response_model`（本次补齐了 pipe-codes 那 2 个），
但载荷字段是**裸类型**：

| 端点 | 响应 schema | 问题字段 |
|---|---|---|
| `POST /pump/calc-chain` | `pump.CalcChainResponse` | `result: object`（无 properties） |
| `POST /flash/calculate` | `flash.CalculateResponse` | `result: object`（无 properties） |
| `POST /pipe-net/solve` | `PipeNetSolveResponse` | `edge_flows: array`（**无 items**）、`check_result: string` |

**全 OpenAPI 量化（2026-12-11 复核）：421 个 schema 中，186 个 object/array 字段里有 71 个是裸类型
（无 `properties` / 无 `items`）—— 结构化载荷在 API 契约里仍大面积没有定义。
⚠️ 原文写「259 个 schema / 141 个 object/array 字段」—— 那是 2026-10 的旧数
⇒ ⇒ ⇒ **契约本身长大了**（259 → 421 · 141 → 186）⇒ ⇒ ⇒ **裸字段数仍是 71**（未增减）
⇒ ⇒ ⇒ ⇒ **债的规模没缩小**，只是分母变大了。**
前端对这些载荷**只能继续手写类型**，而那正是本 TODO 想消灭的东西。

> 这与 §3.4 约束①（载荷模型 0/25 表）是**同一笔债的两个观测面**：
> 一个在 ORM 侧（JSONB 列无嵌套模型），一个在 API 侧（响应字段是裸 object）。
> **做完 §3.4 约束①，这边自然解锁；反过来不成立。**

复现命令：
```bash
cd pcs-backend && uv run python -c "
from app.main import app
S = app.openapi()['components']['schemas']
n = sum(1 for s in S.values() for f, p in (s.get('properties') or {}).items()
        if '\$ref' not in p and p.get('type') in ('object','array')
        and not p.get('properties') and not p.get('items'))
print(n, '个裸载荷字段')"
```

#### 证据三：原 TODO 里「字段名已对齐」的说法是假的

`pipeClass.ts` 注释称「`PipeClassResponse` 字段名 `code`/`material`/`schedule` 已对齐」。
实测 `PipeClassResponse` 是 `class_id` / `class_name` / `material_standard` / `base_material` …，
**`code`、`material`、`schedule` 三个字段一个都不存在**。
且不是简单改名：前端 `size_range_json`（1 个字段）对应后端
`dn_series_json` + `sch_series_json`（2 个字段）—— **结构不同**。

⚠️ **2026-12-11 复核**：上面这段**已被 bug-180 修掉**（`09a2a88` · 2026-10-19）
⇒ ⇒ ⇒ `src/types/pipeClass.ts` 现在**直接 re-export** 契约类型
（`components['schemas']['PipeClassResponse']`）⇒ ⇒ ⇒ 那句谎称「已对齐」的注释**不复存在**
⇒ ⇒ ⇒ 本段保留为**历史取证**（它证明「注释比代码乐观」这个坑在本仓反复出现）。

#### 证据四：目前没有任何东西真的坏

7 个模块前端**全部走 MSW**（`pcs-frontend/src/api/` 里 0 引用 pipe/flash/pump/pipeNet/pms/pipeClass），
36 个 handler 兜着。漂移是**潜在的** —— 等有人接真实 client 那一刻才爆。

⚠️ **2026-12-11 复核 —— 本段两处过期**：
- **「全部走 MSW」已不成立** —— `src/api/pms.ts` 已存在并被 `PmsPage` / `BeddPage` 使用
  （`api.get('/projects/{project_id}/pms')` 等）⇒ ⇒ ⇒ **pms 已接真 client**；
  `PipeClassListRoute` 也用 `useFetch<PipeClass[]>('/api/v1/pipe-classes')`
  ⇒ ⇒ ⇒ **pipeClass 也已接真 client** ⇒ ⇒ ⇒ 余下仍纯 mock 的是 pipe/flash/pump/pipeNet。
- **「36 个 handler」已过期** —— `src/mocks/handlers.ts` 现有 **77** 个 handler；
  `src/mocks/` **全目录**合计 **126** 个。

#### 本次已做（2026-10-08）

- **补齐 pipe-codes 两个响应 schema**：`GenerateResponse{code}`、
  `ValidateResponse{valid, errors, segments}`。这两个是 8 个端点里**唯一**
  完全没有响应 schema 的，补完前端可生成对应类型。
- **加 OpenAPI 响应契约测试**（`tests/test_schema.py`）：锁住「这些端点必须有响应 schema」。
  行为测试抓不到这件事 —— 端点照样返回正确数据、端到端照样绿，只有前端接 client 时才发现没有类型可用。
  ⚠️ 该测试断言的是**有效契约**（OpenAPI 里有没有 schema），不是某一种写法：
  FastAPI 从 `response_model=` 装饰器**或**返回类型注解都能推出，只撤装饰器它仍绿（正确的，契约没破），
  两个都撤才转红。已实测验证两种撤法。

#### 2026-10-08 已加覆盖率闸

`pcs-backend/scripts/check_openapi_payload_coverage.py` —— 把「71」从一次性数字
变成**可回归**的数字：

```
API 载荷结构覆盖: 115/186 (61.8%)，基线要求裸字段 <= 71
当前: 71 个裸 object/array（421 个 schema 全体扫描）
欠账明细（71 个，不阻断；修 §3.4 约束① 时自然下降）:
  DiffResponse: 3  [added, removed, changed]
  PipeClassCreate/Response/Update: 各 3  [allowable_stress_json, dn_series_json, sch_series_json]
  WeightEstimateResponse: 3  [segments, formula_ref, output_json]
  ...
```

⚠️ **2026-12-11 复核**：上块是**旧输出**（`70/141` = 2026-10 的数）⇒ ⇒ ⇒ 现为
`115/186 (61.8%)` · **裸字段仍是 71**（基线未动）⇒ ⇒ ⇒ **覆盖率百分比升了，但欠账条数没少**
⇒ ⇒ ⇒ 因为**分母（186）比旧数（141）大了 45** ⇒ ⇒ ⇒ 别把「61.8%」当成「债缩小了」。

- **退出码**：裸字段 ≤ 71 → 0；> 71 → 1。修好了就把 `BASELINE_BARE_FIELDS` 下调。
- **已端到端验证不是假绿**：往 `GenerateResponse` 塞一个裸 `dict` 字段 → 72 → exit 1；
  撤掉 → exit 0。另有单元测试把基线压到实际值以下验证闸会红。
- **这个闸不需要登记表**（与 §3.4 那个不同）：「载荷有没有定义」是 OpenAPI 自身的
  属性，不是人工映射判断，全部推导、零维护。§3.4 那个需要登记表是因为它比对的两端
  都要人工声明对应关系。
- ⚠️ 已知局限：闸只比总数，**说不出是哪几个新增的**。输出里已如实标注，定位靠
  `git stash` 对比或看 diff。

#### ⚠️ 2026-10-08 用户裁决：这条债已升级为 **P9B 阻塞项**

71 个裸字段不只是 §3.4 的下游 —— 它会**污染 P9 自身**：

P9B 需要的端点 | 响应 schema 现状
---|---
`POST /deliverables/{id}/issue` | P9A 待建
`POST /deliverables/{id}/sign-step` | P9A 待建
`POST /deliverables/{id}/customer-approval/proxy` | P9A 待建
`GET /deliverables/{id}/actions` | P9A 待建
`workflow_progress` 读 API | P9A 待建
`notifications` / `todos` | P9A 待建

**如果 P9A 沿用现有习惯（响应 `object` 裸类型），P9B 的 type 生成会得到一堆
`any` / `unknown`，P9B「前端 type 从 `./api` 生成」这条纪律在 P9 内部第一天
就废掉 —— 不是偿还本 TODO 的债，是把债复制进 P9。**

**已落地的硬约束**（写进 P9 SPEC 三处）：

1. **P9A 验收标准**：交付的每个新端点，响应 schema 不得含裸 object/array。
2. **新增任务 P9A-DLV-010**（与 P9A-DLV-0XX 区分：0XX 是修既有 71 个，
   DLV-010 是**新增的不许欠**）。两者都做，P9A 才不会一边修旧账一边欠新账。
3. **P9B 开工前提**：契约冻结的验收含「裸字段数仍为 71」。**只「冻结」不够
   —— 冻结一份满是 `object` 的契约等于把 unknown 合法化。**

执行闸：`pcs-backend/scripts/check_openapi_payload_coverage.py`（裸字段上涨即
exit 1）。P9A 收口时基线应**仍为 71**，不是下调到 0 —— 71 是既有欠账。

#### 仍然未解决

- **71 个裸载荷字段**（证据二）—— 主体工作，现已可测量、可回归。
- **逐模块字段映射 + 单位归一**（证据一、三）—— 依赖上一条先做，否则前端没得可映射。
- **MSW handlers 按最终契约重写** —— 最后一步，前两条不做就是白做。

#### 2026-12-19 批 4a 进展（后端载荷债 · 历史记录）

**做掉的**（子批 4a · `docs/superpowers/plans/2026-12-19-cleanup-batch4-implementation.md` Task 1）：
裸载荷字段 **71 → 50**（21 个字段补上**具名 Pydantic 模型** ⇒ OpenAPI 里有了 `properties`
⇒ ⇒ ⇒ 前端 `openapi-typescript` 能生成结构）⇒ 六簇：
A1 明渠断面 `cross_section_json` · A2 HEAT `input_json`/`output_json` ·
A3 重量估算 `segments`/`formula_ref` · A4 换热器类别 `per_exchanger_category` ·
A5 烟气组分 `flue_gas_composition` · A7 管子系列 `dn_series_json`。
⇒ 公共基座 `app/schemas/payload_base.py`（`extra="allow"` ⇒ 未知键**保留** +
`exclude_if=none_is_absent` ⇒ None 键**不落盘**）⇒ 落库 dict 与改 schema 之前**逐字同形**
⇒ ⇒ ⇒ `record_hash` / `changed_fields` 的 diff **零变化**。
⇒ 棘轮基线 `BASELINE_BARE_FIELDS` **71 → 50**（`scripts/check_openapi_payload_coverage.py`）。

#### 2026-12-19 批 4 收口进展（**仍开 · 残余 32**）

- **A6 簇已做**（批 4 收口 · `TODO-355` 闭）：6 个 calc-chain `result` 补具名模型
  （`app/schemas/calc_results.py`：PUMP / FLASH / PIPE / PSV / SEP_EQUIP / VESSEL）
  ⇒ 裸字段 **50 → 38**。
  ⚠️ 路径订正：本条「证据二」写的 `POST /pipe-net/solve` 的 `edge_flows` 早已是类型化数组；
  真正的裸字段是 `POST /pipe/calc-chain` 的 `result`。
- **类型化 map 口径已收紧**（`TODO-356` 闭）：`additionalProperties` 为**具名类型**的 map
  不再计为裸字段 ⇒ 裸字段 **38 → 32**（基线 `BASELINE_BARE_FIELDS = 32`）。
- **前端手写类型迁移已完成**（子批 4c · `TODO-289` 闭）：`REEXPORT 0` · `MANUAL 0` ·
  `CONTRACT 85`。
- **残余 32 → 0**（2026-12-19 · 批 4 收口 · `TODO-039` 闭）：
  27 个改 `dict[str, JsonValue]`（`config` content/diff · `deliverable` snapshot/signature ·
  `pipe_codes` format_definition ×3 · `pipe_classes` data/override/override_json/effective ·
  `stream_symbols` override · `psv_standard_profiles` standard_refs ×2 · `imports` preview ·
  `streams` UpdateStreamRequest.payload · `equip_lib` key_dimensions · `pipe_class`
  allowable_stress ×3 · `psv` scenario/sizing_params · `sep_equip` params ·
  `ValidationError.ctx` OpenAPI 后处理）；
  5 个具体类型 map（`util.consumption_json: dict[str,float]` · `audit.orphan_records:
  dict[str,list[str]]` · `stream.composition_json: dict[str,float]` ·
  `pipe_codes.input_segments/segments: dict[str,str]`）。
  `BASELINE_BARE_FIELDS` **32 → 0**；实测 **178/178（100.0%）· 491 schemas · 0 裸**；
  契约三件产物重生成（`gate_08_openapi_contract.sh` exit 0）；逐字段回归测试钉住原 32 字段仍在且已类型化。

## TODO-350: 前端设备台账的「来源」筛选下拉**列错了**（6 项 vs 后端 8 个模块）🟡

**现象**（2026-12-19 · 批 3 Task 4 实施时实测）：

前端设备台账页的「**来源**」筛选下拉**只有 6 项**
⇒ ⇒ ⇒ 而后端认的来源模块是 **8 个**：

| | 项 |
|---|---|
| 前端 `SOURCE_OPTIONS`<br/>（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx:37-45`）| `PUMP` / `VESSEL` / `HEAT` / `PSV` / `CV` / **`MANUAL`** |
| 后端 `SOURCE_MODULE_SPECS`<br/>（`pcs-backend/app/services/equip_list/source_modules.py:80-124`）| `PUMP` / `VESSEL` / `HEAT` / `PSV` / `CV` / **`COOL_TOWER`** / **`PSYCHRO`** / **`OPEN_CHANNEL`** |

⇒ ⇒ ⇒ `MANUAL` **不是**后端的来源模块 ⇒ ⇒ ⇒ **选了它永远筛不出东西**
⇒ ⇒ ⇒ 而 `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` **漏了**
⇒ ⇒ ⇒ ⇒ 设备台账里有这三个来源的设备时 ⇒ ⇒ ⇒ 筛选下拉**根本选不到那个来源**。

**影响面（两条）**：

1. **筛选下拉本身**（用户可见的错选项 + 选不到的来源）。
2. ⇒ ⇒ ⇒ **发布向导的「来源未知」客户端算不出来**
   （前端没有后端那 8 个模块的真值 ⇒ 算不出「`source_module` 不在模块表内」）
   ⇒ ⇒ ⇒ 批 3 的发布向导预览那一栏只能显示「**—（服务端判定）**」
   ⇒ ⇒ ⇒ **真相 = 服务端 409 响应里那份窗口快照**（`unknown_source_count` / `unknown_source_equipment_ids`）。
   ⚠️ 另两个原因也让前端算不出来：`/meta/enums` **不暴露**来源模块 ·
   契约里 `source_module` 是**自由 `str`**（类型层也派生不出来）。

**证据**：

- 前端清单：`pcs-frontend/src/pages/equip/EquipmentListPage.tsx:37-45`
- 后端清单：`pcs-backend/app/services/equip_list/source_modules.py:80-124`
- 后端「来源未知」判据：`pcs-backend/app/services/equip_list/publish_readiness.py::unknown_source_predicate()`
- 登记：`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` §2.3 / §6

**为什么本批不修**：改它要动**筛选语义**（`MANUAL` 是历史脏值还是「人工录入」的合法来源？）
⇒ ⇒ ⇒ + 既有测试 + 可能的历史数据 ⇒ ⇒ ⇒ 批 3 的范围是**发布向导**
⇒ ⇒ ⇒ ⇒ 顺手改会让「前端清单 = 后端真值」只靠一条注释维持 ⇒ ⇒ ⇒ **只登记**。

**连带修法建议**（下批）：

1. 前端来源清单落成 **JSON**（如 `src/constants/equipSourceModules.json`）⇒ ⇒ ⇒
2. 加**跨仓守卫**（照本批 `equipPublishRoles.json` + `tests/architecture/test_equip_publish_roles.py` 的形状 ⇒ **AST** 取后端那份）
   ⇒ ⇒ ⇒ **两边漂移即红** ⇒ ⇒ ⇒
3. 筛选下拉**补齐 3 项、去掉 `MANUAL`** ⇒ ⇒ ⇒
4. ⇒ ⇒ ⇒ 顺带：发布向导的「来源未知」**就能客户端算了** ⇒ ⇒ ⇒ 那时再决定要不要把预览
   的那一栏从「服务端判定」改成数字（⚠️ 改了就要**两端一致**）。

---

## TODO-352: 未知路由 ⇒ **React Router 的默认错误页**（开发者文案 + `console.error`）🟡

**现象**（2026-12-19 · 批 3 浏览器回归实测 · `browse goto /no-such-route-xyz`）：

页面渲染的是 **React Router 自带的默认错误页**：

> `Unexpected Application Error!` / `404 Not Found` / `💿 Hey developer 👋 … You can provide a way better UX … by providing your own ErrorBoundary or errorElement prop on your route.`

⇒ ⇒ ⇒ **中文应用里蹦出英文开发者文案**（面向终端用户）
⇒ ⇒ ⇒ 且控制台打出 `Error handled by React Router default ErrorBoundary: ErrorResponseImpl`（**2 条**）

**根因**：`src/App.tsx` **没有** catch-all 路由（`path: '*'`）⇒ ⇒ ⇒ 也**没有** `errorElement`
⇒ ⇒ ⇒ 路由级 404 落到**路由器默认错误页**
⇒ ⇒ ⇒ ⚠️ 顶层那个 `<ErrorBoundary>`（`src/components/ErrorBoundary.tsx` · antd `Result`「页面渲染异常」）
**抓不到它** —— 它抓的是 **React 渲染期 throw**，而路由 404 是**路由器内部**处理的。

**是不是批 3 引入的**：**不是** ⇒ `git show HEAD~2:pcs-frontend/src/App.tsx` 里
**同样没有** catch-all / `errorElement` ⇒ ⇒ ⇒ **既有缺口**（router v6 时也一样）
⇒ ⇒ ⇒ 批 3 的 router v7 升级**没有引入**（但把它**暴露**在回归清单里了）。

**修法建议**：在 `src/App.tsx` 的 children 里加一条
`{ path: '*', element: <NotFoundPage /> }` ⇒ ⇒ ⇒ 页面用 antd `Result status="404"`
⇒ ⇒ ⇒ **零契约变更**（纯前端页）。

**证据**：批 3 浏览器回归（2026-12-19 · `browse` 快照）
· `pcs-frontend/src/App.tsx`（无 catch-all）· `pcs-frontend/src/components/ErrorBoundary.tsx`。

## TODO-344: CIA 标 `STALE` 的血缘行**没有 `hash` 键** ⇒ 遮蔽 CALC 基线 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18 · **既有缺陷 · 非本批引入**）：
  `cia_engine._scan_one_class` 落的那条血缘 `change_diff={"old":…, "new":…}`
  ⇒ ⇒ ⇒ **没有** `hash` 键 ⇒ ⇒ ⇒ `LineageTracker.latest()` 返回的**最新行**
  就是它 ⇒ ⇒ ⇒ 它**遮蔽**了 CALC 写的基线 ⇒ ⇒ ⇒ 该记录此后
  ① **永远不会再被标 `STALE`**（基线取不到 ⇒ `continue`）；
  ② **永远不会自动恢复**（同上）。
- **Owner**: 待认领
- **要做什么**：核要不要让 CIA 行也带 `hash`（或让 `latest` 找**最近一条带基线
  的**血缘）⇒ ⚠️ 改了会改变「标 STALE」的既有语义 ⇒ 需连带回归。

## TODO-337: CIA 扫描扩到 9 张表后仍是「全表 select + 逐行 `tracker.latest()`」⇒ **N+1 查询**（增量 cron 每 1 分钟跑一遍） 🟢

**证据**（完全清理批 2 · Task 7 实测 · 2026-12-18）：

- `app/services/cia_engine.py::_scan_one_class` 的形状 = 「**全表** `select(cls)`
  where `sign_status in (CHECKED, CHANGED)`」+「**逐行** `tracker.latest()`」⇒ ⇒ ⇒
  **N+1**；
- ⇒ ⇒ ⇒ 批 2 Task 7 把扫描集从 **1 张表**扩到 **9 张表** ⇒ ⇒ ⇒
  `scan_stale_incremental`（`app/workers/cia_tasks.py:21`）**每 1 分钟**跑一遍
  ⇒ ⇒ ⇒ 查询次数 **×9**；
- ⇒ ⇒ ⇒ **未在本批改**：批量取 baseline 会牵动比对语义（哪条血缘算「最新」
  的口径）⇒ ⇒ ⇒ 不该顺手改。

**要做什么**：把「逐行 `latest()`」改成「**按 (record_type, record_id) 批量取最新血缘**」
⇒ ⇒ ⇒ 与 `TODO-306` / `TODO-336` 的基线机制一并设计。
## TODO-337: CIA 扫描扩到 9 张表后仍是「全表 select + 逐行 `tracker.latest()`」⇒ **N+1 查询**（增量 cron 每 1 分钟跑一遍） 🟢

**证据**（完全清理批 2 · Task 7 实测 · 2026-12-18）：

- `app/services/cia_engine.py::_scan_one_class` 的形状 = 「**全表** `select(cls)`
  where `sign_status in (CHECKED, CHANGED)`」+「**逐行** `tracker.latest()`」⇒ ⇒ ⇒
  **N+1**；
- ⇒ ⇒ ⇒ 批 2 Task 7 把扫描集从 **1 张表**扩到 **9 张表** ⇒ ⇒ ⇒
  `scan_stale_incremental`（`app/workers/cia_tasks.py:21`）**每 1 分钟**跑一遍
  ⇒ ⇒ ⇒ 查询次数 **×9**；
- ⇒ ⇒ ⇒ **未在本批改**：批量取 baseline 会牵动比gResult`）⇒ ⇒ ⇒ 批 2 Task 7 把扫描集
  从 1 张扩到 **9 张** ⇒ ⇒ ⇒ **放大了 9 倍**（**不是 Task 7 引入的**）;
- ⚠️ `TODO-128` 曾修过这个端点的**另一个**越权面（「记录不存在 ⇒ 端点 404」
  ⇒ 守卫不再被条件包住）⇒ ⇒ ⇒ **全局扫描这一面**当时**没动**。

**⚠️ 未代裁**：要不要把扫描**收窄到该记录的 `project_id`**
（`scan_stale(project_id=…)` **参数本来就有** ⇒ ⇒ ⇒ 是一行改动）
⇒ ⇒ ⇒ 但那会**改既有行为** ⇒ ⇒ ⇒ 属**契约面** ⇒ ⇒ ⇒ **待人裁**
⇒ ⇒ ⇒ 批 2 **不代裁**（计划 Task 10 里已**显式登记**为待核项）。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-351: `npm audit` 仍剩 **21 条** advisory（vite / vitest / eslint / ws / cross-spawn / tinypool）🟡

**现象**（2026-12-19 · 批 3 Task 2 实测 · `npm audit --json`）：

批 3 只清了 **react-router 簇**（4 条 ⇒ 含 **high** `GHSA-x8j4-g9rr-8j87`）
⇒ ⇒ ⇒ 总 advisory **23 ⇒ 21**（moderate 15 / high 1 / critical 5）
⇒ ⇒ ⇒ 剩下的 21 条**全在构建/测试链**上：

| 链 | 说明 |
|---|---|
| `vite`（5.4）| critical 5 在此链 ⇒ 需**跨大版本**（动构建链）|
| `vitest`（2.1.9）| 同上 ⇒ 牵连 `environment` / `setupFiles` 语义 |
| `eslint`（9/10）| 同上 |
| `ws` / `cross-spawn` / `tinypool` | 上述三条链的**传递依赖** |

⇒ ⇒ ⇒ ⚠️ 计划里写的「其余 19 条」是**估的** ⇒ ⇒ ⇒ **实测 21**（以 `npm audit --json` 为准）。

**为什么本批不做**：三条链都要**跨大版本** ⇒ ⇒ ⇒ 与「发布向导 + router v7」无关
⇒ ⇒ ⇒ **不在批 3 范围**。

**⚠️ 残余风险**：`critical 5` 在 **vite**（构建链）⇒ ⇒ ⇒ **不进生产镜像**
（前端是静态产物）⇒ ⇒ ⇒ 但**开发机**上跑着 ⇒ ⇒ ⇒ 登记为技术债。

**连带修法建议**（单开一批）：vite → vitest → eslint **按序升**
⇒ ⇒ ⇒ 每次升完跑 `npm run typecheck` / `npm run lint` / `npm run test`
⇒ ⇒ ⇒ 判据 = advisory 数**只许减不许涨**（棘轮口径）。

**证据**：`pcs-frontend/package.json`（`vite 5.4` / `vitest 2.1.9` / `eslint`）
· 批 3 Task 2 的 `npm audit --json` 实测输出（见 QA 报告）。

## TODO-301: SPEC P7 §4.3「状态联动 ⇒ 设备进入**相同状态**」与实现的**偏差** 🟡

**证据**（裁决实施批 C · 2026-12-15）：

- SPEC P7 §4.3 状态联动行：「来源记录 STALE/CHANGE_PENDING/CHANGED/关闭 ⇒
  **设备记录自动进入相同状态**」；弃用联动行：「来源 OBSOLETE ⇒ 设备
  `sign_status` 跟随 + `EquipmentStatus=D`」；联动恢复行：「STALE 重算哈希不变
  ⇒ 设备联动恢复 CHECKED」；
- ⇒ ⇒ ⇒ 实现（`app/services/equip_list/linkage.py`）只做**一条**：
  来源 `STALE`/`CHANGED` ⇒ 设备 `CHECKED` ⇒ 标 **`STALE`**；
- ⇒ ⇒ ⇒ **三处偏差**：
  ① 来源 `CHANGED` ⇒ 设备置 `STALE`（**不是** `CHANGED`）；
  ② 来源 `OBSOLETE` ⇒ **不联动**（FSM 里 `OBSOLETE` 是**终态** ⇒ 自动置位
  **不可逆** ⇒ 自动改签审状态等于替用户做决定）；
  ③ **联动不自动恢复**（`STALE → CHECKED` 不走 cron）⇒ 依 ADR-0025「按**正常
  状态机路径**自然回到」⇒ 需人工处置；
- ⇒ ⇒ ⇒ 理由：① 与 ADR-0025 的「标 STALE」一致（**同一语义** ⇒ 避免设备行
  出现来源没有的状态）；② 是**不可逆性**的硬约束；③ 属**产品口径**（自动恢复要
  判「重算哈希不变」，而哈希扫描目前只覆盖 `PipingResult` ⇒ ⇒ ⇒ 见 `TODO-306`）。

**进展（完全清理批 2 · Task 8 · 2026-12-18 · 裁决 A3-①「按 SPEC 改实现」）**：

- ① 来源 `CHANGED` ⇒ 设备置 **`CHANGED`** ⇒ ⇒ ⇒ ✅ **已闭**
  （`app/services/equip_list/linkage.py::SOURCE_TO_DEVICE_STATE` 四条映射）；
- ② 来源 `OBSOLETE` ⇒ 设备 `OBSOLETE` + `equipment_status='D'` ⇒ ⇒ ⇒ ✅ **已闭**
  ⇒ ⇒ ⇒ **人工恢复路径**同时补上（裁决硬依赖：自动置位不可逆 ⇒ 必须能撤）
  ⇒ ⇒ ⇒ `POST /equipment-list/{id}/restore` ⇒ `RESTORE_FROM_OBSOLETE` ⇒ `CHECKED`
  ⇒ ⇒ ⇒ 审计 `EQUIP_LIST_RESTORED`（含 `from`/`to`/`transition`/`equipment_status`）
  ⇒ ⇒ ⇒ 非 `OBSOLETE` ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE`；
- ③ **联动不自动恢复**（`STALE → CHECKED` 不走 cron）⇒ ⇒ ⇒ ⏳ **仍开着**
  ⇒ ⇒ ⇒ 批 2 **Task 9** 做（判据「**重算哈希不变**」⇒ ⇒ ⇒ 依赖 Task 7 的 8 模块
  扫描已就位 ⇒ ⇒ ⇒ 但 4 个模块仍无血缘基线 ⇒ ⇒ ⇒ 见 `TODO-336`）。

**进展（完全清理批 2 · Task 9 · 2026-12-18）**：③ **已落地（部分）** ——

- 判据 = **当前哈希 == 血缘最新行的基线**（`_compute_hash` · **含** `sign_status`
  列）⇒ ⇒ ⇒ 不变 ⇒ ⇒ ⇒ `STALE` ⇒ 自动 `RESOLVE_STALE_NO_CHANGE` ⇒ `CHECKED`
  ⇒ ⇒ ⇒ **不走人工**（`app/services/cia_engine.py::_scan_one_class` 的 `STALE`
  分支 + `_auto_recover`）；
- ⚠️ **「扫不到血缘」不许当恢复理由** ⇒ ⇒ ⇒ `latest is None` / 基线缺 `hash`
  键 ⇒ ⇒ ⇒ **一律不动**（否则刚标 `STALE` 的记录会被立刻拉回来 ⇒ 抖动）；
- 设备**跟着**恢复 ⇒ ⇒ ⇒ 同一张映射表（`LINK_TRANSITIONS` 加一行
  `(STALE, CHECKED) → RESOLVE_STALE_NO_CHANGE`）⇒ ⇒ ⇒ 判据两侧一致；
- ⚠️ **恢复后必须刷新基线** ⇒ ⇒ ⇒ 否则**下一轮扫描**会拿「`STALE` 态的基线」
  比「`CHECKED` 态的当前值」⇒ ⇒ ⇒ 又标回 `STALE` ⇒ ⇒ ⇒ 抖动；
- ⚠️ **只**部分：4 个模块无血缘基线 ⇒ ⇒ ⇒ 自动恢复对它们**永不触发**
  ⇒ ⇒ ⇒ 见 `TODO-336`；且「原地重算」路径今天**不存在** ⇒ ⇒ ⇒ 见 `TODO-342`。

**要做什么**：③ —— 自动恢复（`STALE` + 重算哈希不变 ⇒ 回 `CHECKED`，不经人工）。

**新登记（本次落地带出）**：`TODO-339`（恢复后 `equipment_status` 该是什么态 —— **待人给口径**）·
`TODO-340`（「**没有直连转移**」的联动缺口）· `TODO-341`（`CHANGE_PENDING → CHANGED`
这条 FSM 边是**计划外新增** ⇒ 偏离登记）· `TODO-342`（自动恢复的**可达性**：原地重算路径不存在）·
`TODO-343`（判据口径 = 计划口径 ⇒ **重算改了内容也会恢复** ⇒ 待人核）·
`TODO-344`（CIA 血缘行**无 `hash` 键** ⇒ 遮蔽 CALC 基线 ⇒ 既有缺陷）·
`TODO-345`（来源**人工**恢复 ⇒ 设备**不**跟着回 `CHECKED` ⇒ 设备可能长期停在 `STALE`）。

## TODO-342: 自动恢复的**可达性** —— 「原地重算」路径今天**不存在** 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  判据「当前哈希 == 血缘最新基线」要求**同一条记录**上出现「`STALE` 期间的重算」
  ⇒ ⇒ ⇒ 而各持久化服务（`pump_chain_persist` / `cool_tower_persist_service` /
  `psychro` …）**重算时建的是新行（新 PK）** ⇒ ⇒ ⇒ **原地** `finalize_calc_record`
  ⇒ ⇒ ⇒ 现有 `STALE` 行上**永远没有**新基线 ⇒ ⇒ ⇒ 自动恢复路径在生产上
  **几乎不可达**（只有人工改数据 + 手工写血缘才会命中）。
- **Owner**: 待认领
- **要做什么**：核「重算」是否应当**原地更新**同一行（⇒ 那才是「重算哈希不变」
  的自然语义）⇒ 还是自动恢复需要另配触发点。**属产品/架构口径 ⇒ 不代裁**。

## TODO-343: 自动恢复的**判据口径** —— 计划口径 ⇒ 「重算改了内容也会恢复」 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  裁决字面「**重算哈希不变**」有两种读法：**(A)** 重算**前后**哈希相同 ⇒
  内容没变；**(B)** 当前哈希 == 血缘最新基线 ⇒ 与**最近一次计算同步**。
  实现取 **(B)**（= 实施计划 Task 9 Step 3 的字面：`baseline == current_hash`
  ⇒ 恢复）⇒ ⇒ ⇒ **(B) 下「重算之后内容变了也会恢复」**（新基线就是新内容 ⇒
  记录与新计算同步 ⇒ 回 `CHECKED` 合理）⇒ ⇒ ⇒ 与 (A) **不完全等价**。
- **Owner**: 待认领
- **要做什么**：核 (A) / (B) 取哪个。**不代裁**（实现已按计划 (B) 落地并在
  `TODOS.md` 登记）。

## TODO-345: 来源**人工**恢复 ⇒ 设备**不**跟着回 `CHECKED` ⇒ 设备长期停 `STALE` 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  设备侧的自动恢复判据与来源**同源**（哈希不变）⇒ ⇒ ⇒ 来源**人工**恢复
  （`change_impact` 的 `RESOLVE_STALE_*`）时**不会**触发设备恢复 ⇒ ⇒ ⇒
  设备可能**长期停在 `STALE`**（人工来源处置完 ⇒ 设备侧没跟上）。
  ⚠️ 反过来做（按「来源状态 = `CHECKED`」恢复）会**绕过人工 `STALE` 处置**
  ⇒ ⇒ ⇒ 故未做（见
  `tests/services/equip_list/test_source_state_linkage_same_state.py::test_source_checked_does_not_move_device`）。
- **Owner**: 待认领
- **要做什么**：核「人工恢复 ⇒ 设备跟随」要不要补（⇒ 补哪条转移 / 哪个触发点）。

## TODO-339: 人工恢复已作废设备后，`equipment_status` 该恢复成什么 —— **待人给口径** 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 裁决 A3-①：来源 `OBSOLETE` ⇒ 设备 `sign_status` 跟随 + **`EquipmentStatus=D`**
  （拆除）⇒ ⇒ ⇒ 而恢复端点把 `sign_status` 拉回 `CHECKED`
  ⇒ ⇒ ⇒ **`equipment_status` 仍是 `D`**（= 拆除）⇒ ⇒ ⇒ 设备在台账上
  「签审=已校核」但「生命周期=已拆除」⇒ ⇒ ⇒ 两维**互相打架**；
- ⇒ ⇒ ⇒ 计划明写「不确定 ⇒ **留 `D` 并登记** ⇒ 不猜」⇒ ⇒ ⇒ 本批**照此执行**
  ⇒ ⇒ ⇒ 审计行 `EQUIP_LIST_RESTORED` 的 `detail.equipment_status`
  **记下当时的值**（事后可对账）；
- ⇒ ⇒ ⇒ 候选恢复值：`N`（新建）/ `E`（已有）/ `M`（修改）⇒ ⇒ ⇒ 取决于
  「这台设备**当初**是不是项目新增」⇒ ⇒ ⇒ **行里没有这个信息**
  （`equipment_status` 已被联动覆写成 `D`）⇒ ⇒ ⇒ **不能猜**。

**⚠️ 未代裁**：恢复后该恢复成什么 ⇒ ⇒ ⇒ **待人给口径**（产品 / 架构）
⇒ ⇒ ⇒ 给了之后改恢复端点一行（并补一条用例）。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-340: 联动「**没有直连转移**」⇒ 设备保持不动 ⇒ 组合态表达不出来 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 同状态联动靠 `app/services/state_machine.py::LINK_TRANSITIONS` 这张**显式表**
  ⇒ ⇒ ⇒ 组合**不在表里** ⇒ ⇒ ⇒ 联动判为 **NOOP**（不动 + warning 日志）
  ⇒ ⇒ ⇒ **不算扫描失败**（否则三次 ⇒ 误标 `NEED_RECALC` · 假警报）；
- ⇒ ⇒ ⇒ 当前**已知**的「不在表里」组合：

| 设备态 | 来源态 | 结果 |
|---|---|---|
| `STALE` | `CHANGED` | 不动（9 态机**没有** `STALE → CHANGED` 这条边）|
| `STALE` | `OBSOLETE` | 不动（清扫只选 `CHECKED` / `CHANGE_PENDING` 两种设备态）|
| `CHANGE_PENDING` | `STALE` | 不动（表里只有 `CHECKED → STALE`）|
| `REVERSAL_PENDING` / `DRAFT` / `IN_APPROVAL` | 任意 | 不动（**不在清扫选取集合里**）|

- ⇒ ⇒ ⇒ 后果：来源已作废而设备还停在 `STALE` ⇒ ⇒ ⇒ 台账上「设备还活着」
  ⇒ ⇒ ⇒ 与 ①（已闭）修掉的偏差**同族**。

**要做什么**：定「**设备态 × 来源态**」的**完整矩阵**（要么补边 · 要么明确
「这些组合就该人工处置」）⇒ ⇒ ⇒ **属产品口径** ⇒ ⇒ ⇒ **本批不代裁**。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-341: `CHANGE_PENDING → CHANGED` 这条 FSM 边是**计划外新增** ⇒ 偏离登记 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 实施计划 Task 8 的转移表**只列了** `CHECKED --MARK_CHANGED--> CHANGED`
  ⇒ ⇒ ⇒ 落地时**多加了**一条 `(CHANGE_PENDING, MARK_CHANGED) → CHANGED`
  （`app/services/state_machine.py::ALLOWED_TRANSITIONS`）；
- ⇒ ⇒ ⇒ 理由：清扫**只做一跳** ⇒ ⇒ ⇒ 若来源先 `CHANGE_PENDING`
  （设备随之进 `CHANGE_PENDING`）再进 `CHANGED` ⇒ ⇒ ⇒ 设备会**永远卡在**
  `CHANGE_PENDING`（`LINK_TRANSITIONS` 里 `CHANGE_PENDING → CHANGED` 无路可走）
  ⇒ ⇒ ⇒ ⇒ 补这条边；
- ⇒ ⇒ ⇒ **偏离** = 计划没写这条边 ⇒ ⇒ ⇒ 显式登记（**不偷偷加**）。

**要做什么**：若人裁认为「设备不该被来源拖着进 `CHANGE_PENDING`」
⇒ ⇒ ⇒ 则改为「来源 `CHANGE_PENDING` ⇒ 设备**不动**」（回到 ①② 之外的第三种口径）
⇒ ⇒ ⇒ 连带 `LINK_TRANSITIONS` 与清扫选取集合要改。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-306: 哈希扫描**已扩到 8 个来源模块**（批 2 Task 7）⇒ 但 **4 个模块无血缘基线** ⇒ 仍判不出 STALE 🟡

**证据**（原条目 · 2026-10-06 核销）：

- `app/services/cia_engine.py::_load_record` 只 dispatch `PipingResult`
  ⇒ ⇒ ⇒ `scan_stale`（哈希变化检测）**只扫管道**；
- ⇒ ⇒ ⇒ 设备联动的现实触发源只有 **API 变更生命周期**
  （`INITIATE_CHANGE → APPLY_CHANGE → CHANGED`）。

**进展（完全清理批 2 · Task 7 · 2026-12-18）**：

- `scan_stale` **已扩到 `PipingResult` ∪ 8 个来源模块**
  （`app/services/cia_engine.py::_CIA_SCAN_CLASSES` · 真相源 =
  `SOURCE_MODULE_SPECS`）⇒ ⇒ ⇒ 8 个模块**各有一例**守卫
  （`tests/services/test_cia_scan_stale_all_modules.py`）⇒ ⇒ ⇒
  变异自证：退回只扫 `PipingResult` ⇒ **9 例红**；
- ⚠️ **但只能「部分闭」** —— 基线来自 **`data_lineage` 血缘行** ⇒ ⇒ ⇒
  **没有血缘行的模块永远走 `latest is None ⇒ continue`**：

| 模块 | 血缘行 | 扫描能判 STALE？ |
|---|---|---|
| `PUMP` / `VESSEL` / `PSV` | ✅ | ✅ |
| `HEAT` | ⚠️ 一支有（`heat_persist.py:128`）· 一支 `[]`（`:213`） | ⚠️ 半数 |
| `CV` | ❌（`cv_persist.py` 不调 `finalize_calc_record`） | ❌ |
| `COOL_TOWER` | ❌（`source_stream_ids=[]`） | ❌ |
| `PSYCHRO` | ❌（**无源流是设计如此**） | ❌ |
| `OPEN_CHANNEL` | ❌（五处全 `[]`） | ❌ |

⇒ ⇒ ⇒ **缺口另立 `TODO-336`**（另一种基线机制 ⇒ **新设计 ⇒ 待裁**）。

**要做什么**：见 `TODO-336`（补基线机制）；本条**保留开着**直到 8 个模块
都能判出 STALE。

## TODO-336: 4 个来源模块（`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL`）**没有血缘基线** ⇒ 哈希扫描永远判不出 STALE 🟡

**证据**（完全清理批 2 · Task 7 实测 · 2026-12-18）：

- `scan_stale` 已扩到 8 个来源模块（批 2 Task 7）⇒ ⇒ ⇒ 但基线取自
  **`data_lineage` 血缘行**（`cia_engine.py::_scan_one_class` 的
  `latest is None ⇒ continue`）⇒ ⇒ ⇒ **没写过血缘的模块永远判不出来**；
- ⇒ ⇒ ⇒ 逐模块核过 `finalize_calc_record` 的 `source_stream_ids`：
  `CV`（`cv/cv_persist.py` 只写 `record_hash` · **不调** `finalize_calc_record`）·
  `COOL_TOWER`（`cool_tower_persist_service.py:422` 传 `[]`）·
  `PSYCHRO`（`psychro_persist_service.py:197` 传 `[]` · **且注释明写
  「类计算，无源流」**）· `OPEN_CHANNEL`（五处全 `[]`）⇒ ⇒ ⇒ **零血缘行**；
- ⇒ ⇒ ⇒ `PSYCHRO` / `COOL_TOWER` / `OPEN_CHANNEL` **补血缘这条路走不通**
  （没有源流 id 可挂）⇒ ⇒ ⇒ 要让它们也能判 STALE，得换**另一种基线机制**
  （例如「上次扫描时的 hash」快照列）⇒ ⇒ ⇒ **那是新设计 ⇒ 不在批 2**。

**⚠️ 未代裁**：基线机制换成什么形态（快照列？自建血缘？改成「算完即比对」？）
⇒ ⇒ ⇒ 影响**迁移 + 存储 + 比对语义** ⇒ ⇒ ⇒ **待人裁**。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

> ✅ **2026-12-19 · 批 7 清理已闭**：无血缘模块落 `hash_snapshot` 扫描基线列（迁移 `p10_034` · 5 表）· CIA 扫描回退快照比对 · 8 个来源模块均可判 STALE。
## TODO-334: 「设备一览表**已批准** ⇒ 再发布 ⇒ 建一张**新**交付物（新编号）」⇒ 用户看到**两张单** 🟡

**证据**（完全清理批 2 · Task 6 实测 · 2026-12-18）：

- 设备一览表改成**走交付物签署矩阵发布**（`TODO-308`）⇒ ⇒ ⇒ 交付物走既有
  `issue()` / `sign_step()` 流程 ⇒ ⇒ ⇒ 既有闸 `DELIVERABLE_NOT_REISSUABLE`
  （终态不再签发）**照旧生效**；
- ⇒ ⇒ ⇒ 于是「设备台账变了要再发一份」⇒ **只能新建一张单**
  （`scope_type='CUSTOM'` + `scope_value=doc_no` ⇒ 编号模板
  `{项目号}-EQUIP_LIST-{序号}`）⇒ ⇒ ⇒ 语义**正确**（新的对外文件 = 新编号）；
- ⇒ ⇒ ⇒ **但**：旧的 APPROVED 单**仍在单据列表里** ⇒ ⇒ ⇒ 用户看到**两张单**
  ⇒ ⇒ ⇒ 「哪一张是现行的」靠人眼分辨。

**⚠️ 未代裁**：是否要「**同单出新 rev**」（旧单不出列表、只留历史）
⇒ ⇒ ⇒ 那要改**既有闸** `DELIVERABLE_NOT_REISSUABLE` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 那是**契约变更** ⇒ ⇒ ⇒ **另立 TODO · 不在本批**。

**归属**：产品裁决（**不得由实现代裁**）

## TODO-335: 段 B（产出时刻）**不复核窗口年龄 / 窗口开着** ⇒ 签名期间设备台账变了怎么办 🟡

**证据**（完全清理批 2 · Task 6 实测 · 2026-12-18）：

- 两段式发布（`TODO-308`）⇒ ⇒ ⇒ 段 A「请求」跑**全套**闸
  （内容闸 1~4 + 窗口年龄 + 声明合法性 + 窗口开着）⇒ ⇒ ⇒ 段 B「签署链最后
  一步产出发布件」**只跑内容闸**（零设备 / 待重算 / 非 CHECKED / 来源未知）
  ⇒ ⇒ ⇒ **不跑**窗口年龄 / 窗口开着；
- **理由**（自裁 · 已显式登记）：段 B 离段 A 已经过去（人要签名）⇒ ⇒ ⇒
  窗口年龄**必然超限** ⇒ ⇒ ⇒ 再核 ⇒ ⇒ ⇒ **永远发不出去**；
- ⇒ ⇒ ⇒ **残留缺口**：段 A 声明的接受窗口**在段 B 不再被复核** ⇒ ⇒ ⇒
  若项目在**签名期间**又新增了未签审设备 ⇒ ⇒ ⇒ 段 B 的**内容闸**会拦
  （非 CHECKED ⇒ 409）⇒ ⇒ ⇒ 但「窗口超龄」不再拦 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **是否要在段 B 核「自段 A 起设备台账有没有变」** ⇒ 待裁。

**归属**：产品裁决（**不得由实现代裁**）

## TODO-327: 全局默认签署矩阵的 `doc_type='RECORD'` **不在 `DeliverableType` 词表里** ⇒ **签不出任何交付物** 🟡

**来源**：批 2 · Task 0 人核 M2（`DEFAULT_RECORD_3_LEVEL` 的 `version_purpose` 取值）时的实测。

**事实**：

- 全局内置矩阵 `DEFAULT_RECORD_3_LEVEL` 的 `doc_type='RECORD'`（`app/services/signature_matrix_service.py:873`）；
- `DeliverableType` 枚举（`app/core/enums.py:183-216`）里**没有 `RECORD`**
  （有 `CALCULATION_BOOK` / `CHANGE_NOTICE` / `EQUIP_LIST` / `PUMP_DATASHEET` … **12 个值，无 `RECORD`**）；
- ⇒ ⇒ ⇒ 签发闸第一道 `_assert_matrix_scope`（`issue.py:429`）比 `matrix.doc_type` vs
  `deliverable.deliverable_type` ⇒ ⇒ ⇒ **任何走这张矩阵的签发都会 409 `DELIVERABLE_MATRIX_TYPE_MISMATCH`**
  ⇒ ⇒ ⇒ ⇒ **这张矩阵今天签不出任何东西** ⇒ ⇒ ⇒ ⇒ **它的 `version_purpose` 取值对签发路径零行为差异**；
- **附带观察**（人判第二条触发）：**正式段 6 个版本目的在实现上完全等价** ——
  `ISSUED_FOR_DESIGN` / `_PURCHASE` / `_CONSTRUCTION` / `_USE` / `_BID` / `_CHANGE`
  ⇒ rev 形状同（`next_rev` 落同一条正式分支 · `revision_sequence.py:249-263`）·
  签署要求同（SPEC `:165-178`）· 手动 rev 校验同（`validate_manual_rev` 同一条 `else` 分支）·
  `issue.py` 无专属闸 ⇒ ⇒ ⇒ **唯一差别 = 幂等探针按 purpose 区分**（`issue.py:123`）
  ⇒ ⇒ ⇒ ⇒ **「选哪个正式值」纯属标签**。

**人裁（2026-12-18）**：M2 · Q3「`doc_type` **不需要**对齐」
⇒ ⇒ ⇒ ⇒ **本批只归一 `version_purpose` · `doc_type` 不动** ⇒ ⇒ ⇒ ⇒ **本条登记为缺口**。

**归属**：**待产品裁决**（改 `doc_type` 语义 = 改矩阵「签哪类文件」的契约 ⇒ 影响面超出批 2）。

**证据**：`app/services/signature_matrix_service.py:870-877` · `app/core/enums.py:183-216`
· `app/services/deliverable/issue.py:429` · `app/services/revision_sequence.py:249-263` / `:340-352`

## TODO-332: 批准链矩阵的 `version_purpose` 在新模型下**无业务含义**（不参与判定）⇒ 但 11 值守卫**仍查它** 🟡

**来源**：人裁 2026-12-18 §②（两条链分表）+ §③（11 值守卫）⇒ ⇒ ⇒ 两条规则的交点。

**事实**：

- 批准链矩阵（`module=RECORD` / `doc_type=RECORD`）**不参与签发判定**（签发走签发链解析）
  ⇒ ⇒ ⇒ 它的 `version_purpose` **不决定任何事**；
- ⇒ ⇒ ⇒ 但 11 值守卫（`create_matrix` / `update_matrix`）**照样查它**
  ⇒ ⇒ ⇒ ⇒ **那么它的值该从哪来？**（今天两个工厂分别写 `ISSUED_FOR_USE` / `INFORMATION_ONLY`
  ⇒ ⇒ ⇒ ⇒ **纯属占位**）
- ⇒ ⇒ ⇒ 人若填了个 11 值里的别的值 ⇒ ⇒ ⇒ **系统不报错**（因为它不参与判定）
  ⇒ ⇒ ⇒ ⇒ **静默的假数据**。

**归属**：**待产品裁决**（要不要让批准链矩阵**免检**？或**允许自由文本**？或**废弃这一列**？）
⇒ ⇒ ⇒ **本批维持现状**（守卫统一查 ⇒ 口径简单）⇒ ⇒ ⇒ **缺口登记**。

**证据**：`app/core/enums.py::MATRIX_VERSION_PURPOSES` ·
`app/services/signature_matrix_service.py::create_matrix` / `update_matrix` ·
NOTE §9.1

## TODO-333: 前端签署矩阵页的语义变了（按 **类型 × 目的** 展示 + 新增签发绑定区）⇒ 既有用户的**心智模型**要重学 🟡

**来源**：人裁 2026-12-18 §② 落地（前端 `SignatureMatrixPage.tsx`）。

**事实**：

- 矩阵表单的「版本目的」由**自由文本**改**下拉**（11 值）⇒ ⇒ ⇒ 既有用户不能再随手填
  `PUBLISHED` / `DRAFT`（后端 422）；
- 页面新增「**签发链绑定**」区（按 交付物类型 × 目的 绑定矩阵 + 解绑）
  ⇒ ⇒ ⇒ 与既有的「批准链绑定」（项目 × 模块）**是两个概念**、两套端点、两张表；
- ⇒ ⇒ ⇒ **用户很容易把两者搞混**（页面同屏 ⇒ ⇒ ⇒ **同屏两个「绑定」**）。

**归属**：**MEDIUM · 产品/体验项** ⇒ ⇒ ⇒ 本批**不做**交互重构 ⇒ ⇒ ⇒ 登记。

**证据**：`pcs-frontend/src/pages/deliverables/SignatureMatrixPage.tsx`（`data-testid="issuance-matrix-section"`）·
`pcs-frontend/src/api/signatureMatrices.ts` · NOTE §9

---

## TODO-346: 共享错误码词表里 `PROJECT_ROLE_FORBIDDEN` 的文案被 AI 的角色集**覆盖** ⇒ 矩阵绑定类拒绝也显示 AI 文案 🟡

**现象**（2026-12-18 · 批 2 Task 11 实测）：

`/api/v1/meta/error-codes` 的文案是 **AST 派生**（`app/services/meta_service.py::_scan_error_codes`）
⇒ ⇒ ⇒ **同一个 code 只留一条文案** ⇒ ⇒ ⇒ 选取口径 = 非空 → **最长** → 众数 → 字典序最小
⇒ ⇒ ⇒ AI 模块新加的 403 文案（43 字 · 含 `DESIGNER` / `PROJECT_LEAD`）
**比** `app/api/v1/_guard.py` 的 f-string 文案（29 字）**长** ⇒ ⇒ ⇒ **AI 那条胜出**
⇒ ⇒ ⇒ 矩阵绑定被拒（`require_project_role` 的 403）现在也会显示
「AI 调用需要项目内角色 DESIGNER 或 PROJECT_LEAD」⇒ ⇒ ⇒ **文案张冠李戴**。

**为什么本批不修**：改法有两条 ⇒
① 把 AI 文案**缩短**到 ≤ 29 字 ⇒ ⇒ ⇒ 但那样 `/meta/error-codes` 里
**查不到 AI 的角色集合**（Task 11 的判据之一）⇒ ⇒ ⇒ 判据掉一半；
② 给词表加**按调用点分文案**的能力 ⇒ ⇒ ⇒ 那是**词表机制变更**
⇒ ⇒ ⇒ 超出本批范围 ⇒ ⇒ ⇒ **显式登记**（**不许偷偷放宽**）。

**待裁**：⇒ 词表机制支持「同码多文案」？还是 AI 单独一个码？
⇒ ⇒ ⇒ 两种都要动前端按码分流的分支 ⇒ ⇒ ⇒ **交人**。

**关联**：`TODO-150`（本条是它的副作用）。

---

## TODO-353: 前端「**同步中**」判据是后端判据的**客户端复刻** ⇒ ⇒ 两份真相 🟡

**现象**（2026-12-19 · 批 3 Task 4 实施时登记 · 见 NOTE §2.2 / §6）：

发布向导页的「发布前预览」里有 **4 类计数**，其中 **3 类**客户端**逐字复刻**了后端判据：

| 类别 | 客户端判据 | 后端 |
|---|---|---|
| 同步中 | `sign_status=='CHECKED'` ∧ `actual_data_status!=='NEED_RECALC'` ∧ `source_sign_status ∈ {STALE, CHANGE_PENDING, CHANGED}` | `publish.py::_syncing_stmt` |
| 待重算 | `actual_data_status=='NEED_RECALC'` | `publish.py::_need_recalc_stmt` |
| 未签审 | `sign_status!=='CHECKED'`（**不**排除 `NEED_RECALC` ⇒ 一行可落两类）| `publish_readiness.py::non_checked_predicate()` |

⚠️ **第 4 类「来源未知」客户端算不出来**（前端没有后端那 8 个来源模块的真值 ⇒ 登记 `TODO-350`）
⇒ ⇒ ⇒ 那一栏显示「**—（服务端判定）**」⇒ ⇒ ⇒ 真相 = 服务端 409 的窗口快照。

**风险**：后端**改**判据 ⇒ ⇒ ⇒ 前端**不会**跟着改
⇒ ⇒ ⇒ 而跨仓守卫（`pcs-backend/tests/architecture/test_equip_publish_roles.py`）**只盯角色表**
⇒ ⇒ ⇒ **不盯判据** ⇒ ⇒ ⇒ 两份判据会静默漂移。

**为什么本批不做**：判据**后端化**（服务端直接给计数）要改**契约**
⇒ ⇒ ⇒ 那是**独立一批**（契约变更 ⇒ 基线滚动 ⇒ 前端三闸）。
⇒ ⇒ ⇒ 本批的缓解 = 页面**明写「预览仅供参考」**（NOTE §4② / 手册 §3.10.3）
⇒ ⇒ ⇒ 且 **409 的窗口快照是真相源**。

**连带修法建议**：① 后端给一个**计数端点**（或让预览端点直接给 4 类计数）
⇒ ⇒ ⇒ ② 前端**删掉复刻判据** ⇒ ⇒ ⇒ ③ 守卫从「盯角色表」扩到「盯判据来源」。

**证据**：`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` §2.2 / §6（末条）。

---

## TODO-338: `confirm-recalc` 端点调的是**全局** `scan_stale()`（**无** `project_id`）⇒ 跨项目连带标 STALE 🟡

**证据**（完全清理批 2 · Task 7 落地时核出 · 2026-12-18）：

- `app/api/v1/change_impact.py:333` ⇒ `marked = await engine.scan_stale()` ⇒ ⇒ ⇒
  **没有传 `project_id`** ⇒ ⇒ ⇒ `CIAEngine.scan_stale` 的 `project_id` 参数
  （`cia_engine.py:201`）**存在但这里不用** ⇒ ⇒ ⇒ 扫描**跨项目**；
- ⇒ ⇒ ⇒ 端点先对**记录 X** 做访问权守卫（`check_record_access_or_404`）⇒ ⇒ ⇒
  但守卫只管 X ⇒ ⇒ ⇒ 扫描本身会把**别的项目**的陈旧记录一并标 STALE；
- ⇒ ⇒ ⇒ **既有**行为（此前扫 1 张表 `PipingResult`）⇒ ⇒ ⇒ 批 2 Task 7 把扫描集
  从 1 张扩到 **9 张** ⇒ ⇒ ⇒ **放大了 9 倍**（**不是 Task 7 引入的**）;
- ⚠️ `TODO-128` 曾修过这个端点的**另一个**越权面（「记录不存在 ⇒ 端点 404」
  ⇒ 守卫不再被条件包住）⇒ ⇒ ⇒ **全局扫描这一面**当时**没动**。

**⚠️ 未代裁**：要不要把扫描**收窄到该记录的 `project_id`**
（`scan_stale(project_id=…)` **参数本来就有** ⇒ ⇒ ⇒ 是一行改动）
⇒ ⇒ ⇒ 但那会**改既有行为** ⇒ ⇒ ⇒ 属**契约面** ⇒ ⇒ ⇒ **待人裁**
⇒ ⇒ ⇒ 批 2 **不代裁**（计划 Task 10 里已**显式登记**为待核项）。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

---

## TODO-147: pgvector **扩展与列类型已闭**（2026-12-17）· `document_chunks.embedding_vector` 的**维度仍待裁决**（`P10-OPEN-002`） 🟡

**现状**（2026-11-12 · P10-A · SPEC 偏离登记 **D3 / D6**）：

- SPEC §3.2.1(2) 要求 `CREATE EXTENSION IF NOT EXISTS vector`；
  但 `postgres:18-alpine` **不带** vector 扩展，且仓里
  `document_chunks.embedding_vector` 是 **JSONB**（不是 vector）
  ⇒ 扩展建了**无处可用** ⇒ **本批不建**、compose / CI **不换镜像**。
- SPEC §4.1 的 `document_chunks` 字段（`document_id` / `content` /
  `source`）与仓里既有的 7 字段**完全不同** ⇒ 本批**不动这张表**。

**待裁决**：向量维度（SPEC P10-OPEN-002；OpenAI Embedding 是 1536，本地模型
未必相同）⇒ 裁决后一并做「建扩展 + 改列类型 + 迁移」。

⚠️ **订正（2026-12-11 · 批 A1 实测）—— 本条引的 spec 已过时**：

- **引的 spec 版本错了** —— 原文说「OpenAI Embedding 是 1536」⇒ ⇒ ⇒
  那是 **V1.0 的说法** ⇒ ⇒ ⇒ **权威版是 V1.3.1**（`spec/PCS-SPEC-P10 V1.3.1 …md`
  **明确禁止写死 1536**：V1.1 修订里就写了「pgvector 不写死 1536」）
  ⇒ ⇒ ⇒ ⇒ 现在按 1536 裁决会与权威版**直接冲突**。
- ⚠️ **全仓零 embedding 调用** —— `app/` 下**没有任何一处**真的调 embedding
  ⇒ ⇒ ⇒ 且架构守卫 `pcs-backend/tests/architecture/test_no_direct_ai_sdk.py`
  **禁止** import `openai` / `ollama` / `vllm` / `langchain`
  ⇒ ⇒ ⇒ ⇒ 「维度」这件事今天**零下游影响** ⇒ ⇒ ⇒ 拖到真要用时再裁不迟。
- ⚠️ 维度裁决**仍归 `P10-OPEN-002`** ⇒ ⇒ ⇒ 本条**保持开启**。

⚠️ **裁决（2026-12-11 · 用户）**：**维持现状**（不建扩展、不改列类型）
⇒ ⇒ ⇒ 本条**保持开启** ⇒ ⇒ ⇒ 只做事实订正。

### ✅ **机制已闭**（2026-12-17 · 裁决 A8「只落机制 · 维度后定」· 批 1 Task 6）

⇒ ⇒ ⇒ **维度仍然开着**（归 `P10-OPEN-002` ⇒ ⇒ ⇒ 真要用 embedding 时再裁）
⇒ ⇒ ⇒ **本条 = 部分闭**：**机制闭 · 维度留待**。

**落地清单**：

- **迁移 `p10_028`**（父 `p10_027`）⇒ `document_chunks.embedding_vector` 由
  **JSONB ⇒ `vector`** ⇒ ⚠️ **不加 typmod** ⇒ ⇒ ⇒ **维度不在 DDL 里** ⇒ ⇒ ⇒
  「维度后定」成立 ✓（将来加 typmod = `ALTER … TYPE vector(N)`）
  ⇒ ⇒ ⇒ ⚠️ **不静默丢数据**：走「临时列三步走」（`real[]` 中转 ⇒ PG 的**赋值 cast**
  `double precision[] → vector`）⇒ ⇒ ⇒ JSONB 里的老值也保得住
  ⇒ ⇒ ⇒ ⚠️ **类型名动态带 schema**（`pg_extension.extnamespace`）⇒ ⇒ ⇒
  PG 车道的**隔离 schema**（`search_path` 里没有 `public`）也能跑 ✓
  ⇒ ⇒ ⇒ ⚠️ **迁移自己试一次建扩展**（`CREATE EXTENSION IF NOT EXISTS vector`）
  ⇒ ⇒ ⇒ **PG 扩展是 per-database 的** ⇒ ⇒ ⇒ scratch 库也要有 ⇒ ⇒ ⇒
  宿主机两库（`pcs` 非 superuser · **已装** ⇒ 那条是空操作 ✓）·
  车道实例（`pcs` 是 superuser ⇒ 建得了 ✓）
- **ORM**：`app/models/system.py` 的列 ⇒ `mapped_column(Vector, ...)`
  ⇒ ⇒ ⇒ `Vector` = **自实现** `UserDefinedType`（`app/models/vector_type.py`）
  ⇒ ⇒ ⇒ **不引入 `pgvector` 包** ⇒ ⇒ ⇒ 不动 `uv.lock` ✓
  ⇒ ⇒ ⇒ ⚠️ **绑定形状**：psycopg3 把 `str` 发成 `text`（oid 25）⇒ ⇒ ⇒ 而 pgvector
  **没有** `text → vector` 的 cast ⇒ ⇒ ⇒ `bind_processor` **返回 `list[float]`**
  ⇒ ⇒ ⇒ psycopg 适配成 `float8[]` ⇒ ⇒ ⇒ 由 PG 的赋值 cast 收下 ✓
  ⇒ ⇒ ⇒ 代价：`WHERE embedding_vector = $1` **不可用**（赋值 cast 不在表达式上下文）
  ⇒ ⇒ ⇒ ⇒ **本批不落检索**（机制只到「能存能取」）⇒ ⇒ ⇒ 检索绑定方式**留待将来**
- **镜像**：compose 两处（`postgres` / `postgres-pgtest`）+ CI 一处 ⇒ 全部
  `pgvector/pgvector:pg18@sha256:63e9cea0…`（**同 digest**）⇒ ⇒ ⇒
  ⚠️ compose 侧**首次初始化**自动建扩展（`docker/pgvector-init.sql`）
  ⇒ ⇒ ⇒ **已有卷**要手工补建（命令在部署前置里）
  ⇒ ⇒ ⇒ CI 加一步「建扩展」（CI 的 `pcs` 是 superuser ✓）
- **文档**：`docs/deploy-prerequisites.md`「附 · pgvector 扩展」·
  `docs/RUNBOOK.md` §3.3（**事实反转**：本仓现在**有** pgvector 依赖了）·
  `docs/adr/signatures/dba-pgvector-install-request.md` + `-confirmation.md`（执行确认档）

**证据**（2026-12-17 实测）：

| 检查 | 结果 |
|---|---|
| `alembic check`（`pcs` / `pcs_test` · **各独立进程**） | ✅ exit **0**（两库）|
| 直查 `alembic_version` / `udt_name`（两库） | ✅ `p10_028` / `vector`（临时列残留 0）|
| `downgrade p10_027` → `upgrade head` 环（`pcs`） | ✅ 通过 |
| PG 车道 / E2E 车道 / pcs_test 车道 | ✅ **64 / 56 / 104 passed**（串行）|
| `check_schema_parity.py` · `check_docs_complete.sh` · `check_base_image_pin.py` | ✅ exit **0** |

⚠️ **两个实例的扩展版本不同**（宿主机 apt **0.8.1** / 车道镜像 **1.0.0**）
⇒ ⇒ ⇒ 本仓**用不到版本特性**（列不加 typmod）⇒ ⇒ ⇒ **不阻塞**，登记在案。

---

## TODO-148: 内网 CIDR 清单待 IT 提供（只影响真实启用，不影响机制） 🟢

**现状**（2026-11-12 · P10-A · SPEC P10-OPEN-010）：

本批只做**机制**：`INTERNAL_CIDRS` 可配 · 非法即启动报错 · 启动时校验
（AI 开着时 endpoint 必须解析到内网）。**清单本身不影响本批交付**。

**何时要**：真开 AI 之前 ⇒ IT 给出内网网段 ⇒ 写进部署 env。

⚠️ **订正（2026-12-11 · 批 A1）—— 机制其实已经 100% 落地**（比本条写的更完整）：

- **不只启动时校验** —— 还有**每次 AI 请求时**的出口守卫
  （`app/api/v1/ai/routes.py::_ai_egress_guard`）⇒ ⇒ ⇒ 因为 `ai_enabled` 是
  **运行时**开关（管理员可翻）⇒ ⇒ ⇒ 「启动时校验」在 AI 默认关时是**空转**。
- ⚠️ **两处配置项此前在仓里没有落点** ⇒ ⇒ ⇒ 2026-12-11 已补：
  `pcs-backend/.env.example` 加了 `AI_ENDPOINT` + `INTERNAL_CIDRS`；
  `docs/deploy-prerequisites.md` 加了「附 · AI 内网出口配置」一节。
- ⚠️ 顺手修了 `.env.example` 里 `ADMIN_GROUP:SYSADMIN` ⇒ ⇒ ⇒ **`SYSADMIN`
  不在 `ALLOWED_ROLES`**（历史双写早已收敛成 `SYSTEM_ADMIN`）⇒ ⇒ ⇒ 示例照抄
  ⇒ ⇒ ⇒ 配出来的人**登录就 403 `INVALID_ROLE`** ⇒ ⇒ ⇒ 已改为 `SYSTEM_ADMIN`。

⇒ ⇒ ⇒ 剩下的**只有清单本身**（要 IT 给真实内网网段）⇒ ⇒ ⇒ **本条保持开启**。

---

## TODO-224: **没有周期性备份** ⇒ ⇒ ⇒ RPO 无界（备份只有手动一条命令）⇒ ⇒ ⇒ **交人** 🔴

**来源**：2026-12-01 · P10-F · F5-T2（备份恢复演练）

**现状**：`docs/RUNBOOK.md` §1.4 的备份**只有一条手动命令**：

```bash
uv run python scripts/backup_restore_drill.py --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
```

⇒ ⇒ ⇒ 全仓**没有任何周期性备份机制**（无 cron · 无 systemd timer · 无 compose 里的备份服务）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **RPO 无界**（最坏情况 = 「上次**有人手动**备份」到「现在」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而 SPEC §3.2.7 的验收标准要求 **RPO ≤ 30 min** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不满足**。

✅ **好消息**：**恢复**这一侧是好的 —— F5-T2 实测**跑通**（7 秒 ⇒ 远低于 RTO ≤ 2h）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **缺的只有「多久备一次」** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**（**交人** —— 三件事都是运营决策）：

1. **装什么**：cron（宿主）？ systemd timer？还是 compose 里加一个 `backup` 服务？
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
2. **周期**：≤ 30 min（SPEC 的 RPO 要求）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
3. **保留策略 + 存哪**：留几份？⇒ ⇒ ⇒ 存本机（**同机 = 同一次故障就没了**）？
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **异机 / 对象存储**（真正的「恢复点」）

**归属**：**交人**（运营决策）· 与 F5-T4 的上线检查清单同批处理

⚠️ **订正（2026-12-11 · 批 A1 实测）**：

- **脚本路径写错了** —— 上面那条命令里的 `scripts/backup_restore_drill.py` 是
  **相对 `pcs-backend/` 的路径** ⇒ ⇒ ⇒ **仓根 `scripts/` 下没有这个文件**
  ⇒ ⇒ ⇒ 真路径是 **`pcs-backend/scripts/backup_restore_drill.py`**。
- ⚠️ **worker 镜像里没有 `pg_dump`** ⇒ ⇒ ⇒ **不能**把这条命令塞进
  ARQ worker 的 cron 里 ⇒ ⇒ ⇒ 备份必须**在宿主机或专用备份容器**里跑
  （worker 镜像只装了 Python 运行时 + 业务依赖）。

⚠️ **裁决（2026-12-11 · 用户）**：**暂不考虑周期备份** ⇒ ⇒ ⇒ 本条**保持开启**
⇒ ⇒ ⇒ 只做事实订正，**不落机制**。

---

## TODO-225: 告警的**静默**与**升级**两条路径**不存在** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人** 🟠

**来源**：2026-12-01 · P10-F · F5-T1（告警演练）

**现状**（实测 · 运行中的 `pcs-prometheus-1`）：

| 路径 | 实测结果 |
|---|---|
| **触发** | ✅ **已验** —— 六条规则都有**可执行断言**（`deploy/prometheus/rules.test.yml` · `promtool test rules` ⇒ SUCCESS）· 运行中的栈里 `BackendDown` **真的在 firing** |
| **恢复** | ✅ **已验** —— 断言里 `up` 回 1 ⇒ 告警**消失**（合成输入）|
| **静默** | ❌ **路径不存在** —— `web.enable-admin-api = false` ⇒ ⇒ ⇒ `POST /api/v1/silences` ⇒ ⇒ ⇒ **404** ⇒ ⇒ ⇒ 运维**没法在 Prometheus 上静默告警** |
| **升级** | ❌ **路径不存在** —— **没有 Alertmanager**（人裁 2026-11-24 裁决 ⑤）⇒ ⇒ ⇒ 告警只落在 Prometheus 的 `/alerts` 面板 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人会被通知** |

⚠️ 顺带：**`web.enable-lifecycle = false`** ⇒ ⇒ ⇒ 改规则**不能热重载**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能**重建容器** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **SPEC §3.2.7 的验收标准第 6 条**（「监控告警演练成功，**静默与升级验证**」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **当前不可能达成** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**⚖️ 两条路 + 各自代价**（**交人裁**）：

| 选项 | 做法 | 代价 / 风险 |
|---|---|---|
| **A（推荐）** | **装 Alertmanager** | 它**天生**有 silence + 路由 + 接收器（邮件 / webhook）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 一次解决「静默」+「升级」两条路 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 代价 = 多一个容器 + 接收器配置 |
| B | 只开 `--web.enable-admin-api` | 能静默了 ⇒ ⇒ ⇒ 但 `/api/v1/admin/tsdb/*` **也能删 TSDB** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **安全面变大** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 且**仍没有「升级」**（没人被通知）|
| C | 维持现状 | ⇒ ⇒ ⇒ 「告警只落在面板上」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **人得盯着面板** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ |

**归属**：**交人**（架构 + 运营决策）· 与 TODO-224 同批（都在「上线前必须落地」的清单上）

⚠️ **订正（2026-12-11 · 批 A1）**：

- **「裁决 ④」→「裁决 ⑤」** —— 原文把「无 Alertmanager」记在**人裁 2026-11-24
  裁决 ④**（= 备份演练）⇒ ⇒ ⇒ 那是**错编号** ⇒ ⇒ ⇒ 正确是**裁决 ⑤**
  （= 告警出口 · `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md:88`
  明确 ④=备份演练、⑤=告警出口）⇒ ⇒ ⇒ 全仓 **5 处**（本条 · F5 evidence ·
  SPEC D48 · `deploy/prometheus/prometheus.yml` · `rules.yml`）**已订正**。
- ⚠️ **运行中的 prometheus 现场证据已不可复现** —— 上面那张表是 **2026-12-01**
  在**当时那个运行的栈**（`pcs-prometheus-1`）上的实测 ⇒ ⇒ ⇒ 那套栈**已不存在**
  ⇒ ⇒ ⇒ 「`BackendDown` 真的在 firing」这句话**现在无法复现** ⇒ ⇒ ⇒
  「触发/恢复」两行的**可复现证据**只剩 `promtool test rules`（合成输入）
  ⇒ ⇒ ⇒ 重新演练时**必须重跑一遍**再更新本表。

⚠️ **裁决（2026-12-11 · 用户）**：**暂不落**（不装 Alertmanager）⇒ ⇒ ⇒ 本条
**保持开启** ⇒ ⇒ ⇒ 只做事实订正。

---

## TODO-226: **应急联系人**未明确（涉及真实人员）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人填**，不代填 🟠

**来源**：2026-12-01 · P10-F · F5-T3

**现状**：SPEC §3.2.7 的验收标准第 8 条 = 「**应急联系人明确**」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而「明确到人」= **真实人员信息** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **代填 = 编造** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 本批只交**模板**（`docs/release-checklist.md` 的「应急联系人」段）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**（**人填** ⇒ ⇒ ⇒ 表格已在清单里 ⇒ ⇒ ⇒ 填完即可关）：

① 值班角色（**按角色**即可 ⇒ ⇒ ⇒ 名字可后补）② 升级路径（第二联系人 → 负责人）
③ 各角色的联系方式（电话 / IM）④ 备份与告警的**接收人**
⑤ 「谁有权批准上线」（Go/No-Go 的签字人）

**归属**：**交人**（本批**不代填** · 模板已就位）

⚠️ **订正（2026-12-11 · 批 A1）—— ④ 这一格仍被 TODO-225 阻塞**：
④ 「备份与告警的**接收人**」⇒ ⇒ ⇒ 告警侧**没有外发出口**（无 Alertmanager
⇒ 告警只落在 Prometheus 面板 ⇒ **没人会被通知** ⇒ 「接收人」填了也收不到）
⇒ ⇒ ⇒ ⇒ 且备份侧**周期机制尚未落**（TODO-224 · 裁决「暂不考虑」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **④ 这一格现在填了也是空的** ⇒ ⇒ ⇒ ⇒ 要等 **225 + 224** 落地。
⚠️ ①②③⑤ **不依赖**这两条 ⇒ ⇒ ⇒ 可以**先填**。

---

## TODO-328: 项目级 `version_sequence_allowed_purposes` 会被**矩阵的版本目的闸架空** 🟡

**来源**：批 2 · Task 0 人核 M2 · Q2「**接受**一模块一目的」的**连带代价**。

**事实**：

- 项目级闸已经存在：`projects.version_sequence_allowed_purposes`
  ⇒ 签发时 `issue.py:197` 判「本项目允许的版本目的」（**空 = 不限制** ⇒ 错误码 `VERSION_PURPOSE_NOT_ALLOWED`）；
- 批 2 Task 3 要加的**第二道比对**（矩阵目的 vs 请求目的 ⇒ 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`）
  ⇒ ⇒ ⇒ **比项目级闸更严**（矩阵只给**一个** purpose）；
- ⇒ ⇒ ⇒ 项目想放开某个目的 ⇒ **改项目配置也没用**（矩阵是**全局单例** + `UniqueConstraint(project_id, module)`
  ⇒ **一项目一矩阵** ⇒ 换矩阵须先解绑）；
- ⇒ ⇒ ⇒ 且加了矩阵闸后 ⇒ ⇒ ⇒ 同一交付物的 `deliverable_versions.version_purpose`
  ⇒ ⇒ ⇒ **再也不可能有两个不同值** ⇒ ⇒ ⇒ ⇒ **幂等探针的「purpose」维度就此退化**。

**人裁（2026-12-18）**：M2 · Q2「**接受**一模块一目的」⇒ ⇒ ⇒ ⇒ **连带代价人已确认**
⇒ ⇒ ⇒ ⇒ **本条不是「待人裁」** ⇒ ⇒ ⇒ ⇒ 是「**已接受的代价**」⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **但要留痕**：将来若有人抱怨「项目级配置不生效」⇒ ⇒ ⇒ ⇒ **指向本条**。

**归属**：**已接受**（2026-12-18 · 人裁）⇒ ⇒ ⇒ 登记以便回溯 ⇒ ⇒ ⇒ **不排实施批**。

**证据**：`app/services/deliverable/issue.py:197`（项目级闸）· `app/models/project.py:109`
· `app/services/deliverable/issue.py:429`（矩阵闸 · 批 2 Task 3 新增第二道比对）· `app/services/deliverable/issue.py:123`

---

## TODO-329: `deliverables.matrix_id` 语义**降级**为「默认矩阵」（仍 NOT NULL）⇒ 将来 nullable / 删除 ⇒ **待裁** 🟡

**来源**：人裁 2026-12-18 §②（矩阵粒度 = 交付物类型 × 目的）落地 ⇒ ⇒ ⇒ 签发链不再按
`deliverables.matrix_id` 解析矩阵。

**事实**：

- `deliverables.matrix_id` 是 **NOT NULL**（`app/models/deliverable.py` · bug-145：它是哑雷，
  所以**不许**在本批改成可空 ⇒ 改 schema 会牵动 `create_version_row` 的历史行为）；
- 新模型下签发走 `_resolve_issue_matrix` 三级解析（项目签发绑定 → 交付物自带矩阵（目的相等）
  → 惰性建内置模板）⇒ ⇒ ⇒ **`matrix_id` 不再参与签发判定**；
- ⇒ ⇒ ⇒ 它现在的实际语义 = 「**这个交付物默认用哪张矩阵**」（创建时的默认值）。

**归属**：**待产品裁决**（改 schema = 改契约 ⇒ 超出批 2）⇒ ⇒ ⇒ **不排实施批**。

**证据**：`app/services/deliverable/issue.py::_resolve_issue_matrix` ·
`app/models/deliverable.py`（`Deliverable.matrix_id`）· NOTE `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §9.1

---

## TODO-331: 签发闸「矩阵已绑」被**放宽**为「两张绑定表任一命中即算已绑」⇒ **偏离登记** 🟡

**来源**：批 2 · Task 2b（人裁 §② · 批准链 / 签发链**分表**）⇒ ⇒ ⇒ 签发链的矩阵来源换表。

**事实**：

- 计划原文：`_assert_matrix_bound` 改为「按**解析出的矩阵**判」；
- 实测：既有绿测**钉住** 409 `DELIVERABLE_MATRIX_UNBOUND`（按 `deliverables.matrix_id`
  查 `project_signature_matrix_bindings`）⇒ ⇒ ⇒ 直接改口径 ⇒ ⇒ ⇒ **老码不再被触发**
  ⇒ ⇒ ⇒ 契约会变；
- ⇒ ⇒ ⇒ **保守处置**：闸**放宽**为「`project_signature_matrix_bindings`（批准链）**
  或** `project_issuance_matrix_bindings`（签发链）**任一命中即算已绑」
  ⇒ ⇒ ⇒ **两表皆无 ⇒ 仍 409 老码** ⇒ ⇒ ⇒ 契约零变化。

**归属**：**已实施 · 显式登记**（规矩：「不许偷偷放宽闸」⇒ ⇒ ⇒ 放宽必须留痕 + 交人复核）
⇒ ⇒ ⇒ **人若不认可这个口径 ⇒ 改回按解析出的矩阵判**（⇒ ⇒ ⇒ 老码要另立或改口径）。

**证据**：`pcs-backend/app/services/deliverable/issue.py::_assert_matrix_bound` ·
NOTE §8 #7 · `tests/api/v1/test_issuance_matrix_bindings_api.py`

---

## TODO-348: AI 端点的**可观测契约变了**（已认证 + 无项目上下文：501 → 403）⇒ 需确认闸序 🟡

**现象**（2026-12-18 · 批 2 Task 11）：

AI 五个端点的**对外可见行为**变了 ⇒ ⇒ ⇒

| 请求 | 改前 | 改后 |
|---|---|---|
| 已认证 · **无项目上下文** | **501** `AI_NOT_IMPLEMENTED` | **403** `PROJECT_ROLE_FORBIDDEN` |
| 已认证 · 有上下文 · 角色不足 | 501 | **403** |
| 已认证 · 有上下文 · 角色够 | 501 | 501（**不变**）|
| 未认证 | 401 | 401（**不变**）|
| 出口闸不通过（外网调用）| 503 | 503（**不变**）|

⇒ ⇒ ⇒ 前端**零调用方**（只有生成的类型里有这 5 条路径）⇒ ⇒ ⇒
**实际影响面 = 外部脚本 / 联调方** ⇒ ⇒ ⇒ ⇒ **需登记**。

**待裁**：⇒ 「先 503（出口）后 403（角色）」这个闸序是**人要的吗**？
⇒ ⇒ ⇒ 另一种排法是「先 403 后 503」（内部调用者先看角色 ⇒ 外部调用者看到 503）
⇒ ⇒ ⇒ **两种排法都合规** ⇒ ⇒ ⇒ ⇒ **交人**。

**关联**：`TODO-150`（已闭 · 本条是它的**对外可见面**）。

---

## TODO-354: 真实 LDAP 登录的**前端表单**仍未做（`TODO-290` 的另一半）🟡

**现象**（2026-12-19 · 批 3 Task 1 收口时登记）：

裁决 A6（`docs/ce-decisions/2026-12-17-open-item-rulings.md` §A6）把 `TODO-290`
**收窄成「只加通道开关」** ⇒ ⇒ ⇒ 批 3 落了**通道开关**（`PCS_ENABLE_MOCK_LOGIN` 可覆盖）
⇒ ⇒ ⇒ **表单那一半明写「另议」**（裁决原文：「用户名/口令表单**另议**」）。

⇒ ⇒ ⇒ 前端 `src/pages/LoginPage.tsx` **仍然只有 mock 登录表单**
（选 mock 账号 + 密码框 disabled）⇒ ⇒ ⇒
**真后端通道下前端填不了 LDAP 口令** ⇒ ⇒ ⇒ 那条路**走不通**。

**为什么本批不做**：裁决**刻意**只解通道那一半 ⇒ ⇒ ⇒ 「真上线前」再定交互
⇒ ⇒ ⇒ **不代裁**（登录交互 = 产品口径）。

**连带修法建议**：真后端通道下渲染**用户名 / 口令**表单 ⇒ ⇒ ⇒
打 **`POST /api/v1/auth/login`**（真 LDAP bind · 后端端点**已有** · E2E 也**已覆盖**
`tests/e2e_flows/test_e2e_ldap_login.py`）⇒ ⇒ ⇒ 前端**零契约变更**。

**证据**：`docs/ce-decisions/2026-12-17-open-item-rulings.md` §A6 及其后的「已知缺口」段
· `pcs-frontend/src/pages/LoginPage.tsx`（只有 mock 表单）
· `docs/RUNBOOK.md` §1.1「真后端通道 · mock 登录开关」的「已知缺口」注。

### ✅ DONE —— TODO-358: `/pipe` 既有 `InputNumber addonAfter` 弃用告警（LOW）

- **证据**：`pcs-frontend/src/pages/pipe/PipeComputePage.tsx` 的 `UnitNumberInput` 使用已弃用 `addonAfter`；批 B 浏览器回归控制台报 `[antd: InputNumber] addonAfter is deprecated`。
- **来源**：批 B 回归发现（2026-12-30），非本批引入。
- **影响**：仅控制台告警（warning-as-error），功能正常。
- **修法**：改用 `Space.Compact` 或 `suffix`，待排期。
- **关闭**（2026-12-30）：`PipeComputePage.tsx` `FittingRows` 与 `PumpComputePage.tsx` 的 `addonAfter="个"` 改为 `suffix="个"`，并移除 `NumField` 未使用的 `addonAfter` prop；全仓 `addonAfter` 0 命中。
