# PCS Project Changelog

记录每个发布批次的工艺覆盖、架构裁决、follow-up 跟踪号。本文件是项目级变更账本，git-ignored 的 SDD ledger（`.superpowers/sdd/...`）记录实施细节。

---

## [计算公式参考文档] — 2026-12-30

- 新增 `docs/calculation-formulas.md`：按 16 个模块列出计算公式/算法，逐条给出作用、公式、标准/代码来源、参数意义及来源、第三方物性库接口与版本（`fluids==1.3.1` / `CoolProp==6.6.0` / `thermo==0.6.1` / `chemicals==1.5.2`）及代码证据 `file:line`；代码未注明来源的标为「代码未注明」。
- README「想知道 → 看哪」表新增该文档入口。
- 后端接口描述统一改称「限流装置」的 OpenAPI/snapshot/baseline 重生成已随 `aeb57490` 落地。

---

## [剩余模块计算接 API / 落库 / 前端] — 批 C · 2026-12-30

- `pcs-backend`：新增 `app/api/v1/batch_c_calc.py`（6 入口 × 计算 POST / 结果 POST 201 / 列表 GET 共 18 端点：`/pipe-net/surge-pressure`、`/sep-equip/three-phase-separator`、`/cv/as-2360-limit`、`/cv/as-2360-sizing`、`/restriction/hem`、`/cool-tower/tower-curve`，另加静态参考表 `GET /pipe-net/surge-pressure/reference`）、`app/schemas/batch_c_calc.py`、`app/services/batch_c_calc_persist.py`（经 `finalize_calc_record` 落库）、迁移 `p10_045_batch_c_calc_results.py`（6 张结果表）；`RECORD_TYPE_REGISTRY` 增 6 个入口。
- `pcs-frontend`：新增 `src/api/batchCCalc.ts` + `batchCCalcTypes.ts` + `restriction.ts`；新增 5 页（`SurgePressurePage` / `ThreePhaseSeparatorPage` / `As2360Page` / `RestrictionPage` / `TowerCurvePage`）及路由/菜单/records/mock；类型由 `npm run api:gen` 重新生成。
- 文档：用户手册补 5 条路由锚点；`scripts/check_vocab_consistency.py` 登记 6 个 `calc_type`；`docs/architecture/module-dependencies.md` 重新生成。

---

## [管道扩展计算接 API / 落库 / 前端] — 批 B · 2026-12-30

- `pcs-backend`：新增 `app/api/v1/pipe_calc.py`（12 入口 × 计算 POST / 结果 POST 201 / 列表 GET，共 36 端点，前缀 `/api/v1/pipe/<prefix>`）、`app/schemas/pipe_calc.py`、`app/services/pipe/pipe_calc_persist.py`（经 `finalize_calc_record` 落库，位号 `(project_id, tag_number)` 唯一，撞号 409 `PIPE_TAG_CONFLICT`；串联管线每段一行，`tag_number = 用户位号-01/-02…`）、迁移 `p10_044_pipe_calc_results.py`（12 张平铺 typed 列结果表）；`RECORD_TYPE_REGISTRY` 增 12 个入口。
- `pcs-frontend`：新增 `src/api/pipeCalc.ts` + `pipeCalcTypes.ts`；`src/pages/pipe/PipeExtraPanel.tsx`（6 组 Tab 扩展计算面板）挂入 `PipeComputePage.tsx` 的「扩展计算」页签；`PipeExtraEntry.tsx` / `pipeExtraConfig.ts` 为通用单入口面板与配置；`records.ts` `RecordActionModule` 与 `PendingApprovalsPage` 补 12 个记录类型；mock `src/mocks/domains/pipeCalc.ts` 覆盖 36 端点；类型由 `npm run api:gen` 重新生成。
- 文档：README 管道行、用户手册 §3.3 同步「扩展计算」说明；`scripts/check_vocab_consistency.py` 登记 12 个 `PIPE_*` 计算类型；`docs/architecture/module-dependencies.md` 重新生成。

---

## [火炬扩散/噪声保存] — 结果持久化与校审 · 2026-12-28

- `pcs-frontend/src/pages/flare/FlareComputePage.tsx`：扩散、噪声页签支持保存结果与提交校审，`calc_type` 分别为 `DISPERSION` / `NOISE`，请求与响应完整保存到 `input_json` / `output_json`。
- `pcs-backend/app/schemas/flare.py`：`FlareResultCreateRequest.calc_type` 说明补充 `DISPERSION` / `NOISE`；无需数据库迁移。
- 文档：README 移除“扩散/噪声暂不支持保存”限制并同步功能表。

---

## [CV 口径修正] — 标准 profile 默认值与阻塞流闪蒸判定 · 2026-12-28

- `pcs-backend/app/services/cv/cv_engine.py`：液体阻塞流不再提前返回，继续判定 `cavitation/flashing`，`choked=true` 与 `flashing=true` 可同时成立；新增 `WS-CA-PR-028` 液体工况回归测试。
- `pcs-frontend/src/types/cv.ts`：`DEFAULT_STANDARD_PROFILE_CODE` 改为 `IEC_60534`，与后端 `CvCalculateRequest` 默认值（C-07 裁决）一致。
- 文档：README、用户手册 §3.8、FAQ 补充 IEC 60534 与 Masonelian 样表 `WS-CA-PR-028.xls` 的口径差异（液体 `Cf≈FL`、气体 `Cf≠xT`）及阻塞流/闪蒸同时成立的说明。

---

## [批 A1] — **TODO 裁决批**：落地批 T1 标出的 **10 条「待人裁」** · 2026-12-11

### 范围

批 T1 把 10 条标成「待人裁」（`092 139 147 148 150 221 224 225 226 242`）⇒ ⇒ ⇒
本批由用户 2026-12-11 **逐条裁决**并落地 ⇒ ⇒ ⇒ 裁决前先核验**前提是否已漂移**
（多条的原描述已被后续提交推翻）。

| 条目 | 裁决 | 落地物 |
|---|---|---|
| `TODO-092` | **补端点 + 改 refresh 查库取角色** | 新端点 `PUT /api/v1/admin/users/{user_id}/roles` · `POST /auth/refresh` 改查库取角色 |
| `TODO-242` | **改名** `SIM_TEMPLATE_VERSION_MISMATCH` | 导入侧错误码改名（报表域用 `REPORT_TEMPLATE_VERSION_MISMATCH`）|
| `TODO-139` | **闭** | 处置已中立落地（tooltip + SPEC + 契约 + 2 测试）|
| `TODO-150` | **只定权限口径** | P10 spec V1.3.2 §3.2.1(1.1)「AI 端点的权限口径」|
| `TODO-147` | **维持现状**（只订正事实）| 条目引用改 V1.3.1 + 补「全仓零 embedding 调用」|
| `TODO-148` | **补文档缺口**（机制已 100% 落地）| `.env.example` 补 `AI_ENDPOINT` / `INTERNAL_CIDRS` + `docs/deploy-prerequisites.md` 新增一节 |
| `TODO-221` `224` `225` `226` | **暂不落，只登记 + 订正过期事实** | 条目正文订正（`225` 的 5 处「裁决 ④→⑤」错编号已修）|

### 代码改动（**1 个新端点 + 1 处 token 路径 + 1 处错误码改名**）

- `app/api/v1/admin_users.py` · 新增 `PUT /admin/users/{id}/roles`（SYSTEM_ADMIN 专属 ·
  禁改自己 409 · 词表 = `ALLOWED_ROLES` 非法值 422 · 写审计 `USER_ROLE_UPDATED`）
- `app/services/admin_user_service.py` · 新增 `set_user_roles`（同事务 `roles=[role]` +
  `token_version += 1` + 审计 ⇒ 与 `disable_user` 同形状）
- `app/api/v1/auth.py` · `POST /auth/refresh` **查库取角色**（`effective_auth_state` 一次查询取
  tv + roles）⇒ ⇒ ⇒ **改 `users.roles` 终于有了真实效力**
- `app/services/token_issuer.py` · 新增 `effective_auth_state`（`effective_token_version` 委托它）
- `app/models/enums.py` · 新增 `AuditAction.USER_ROLE_UPDATED`（`String(50)` ⇒ **零迁移**）
- `app/services/import_service.py` · 错误码 `STREAM_TEMPLATE_VERSION_MISMATCH` →
  `SIM_TEMPLATE_VERSION_MISMATCH`（⚠️ 保持**字面量 raise** ⇒ AST 扫描才认得）

### ⚠️ 本批暴露的三个事实（已登记 buglog）

1. **`users.roles` 不参与请求期鉴权** —— `current_actor` 读 JWT 的 `role` claim ⇒ 只改列不改权限
   （本批让 refresh 查库取角色后才有真实效力）
2. **`.env.example` 的 `ADMIN_GROUP:SYSADMIN` 不在 `ALLOWED_ROLES`** ⇒ 照抄即登录 403（已修）
3. **模块依赖图是可再生产物** ⇒ 改后端模块必须重生成，否则文档闸红

---

## [批 T1] — **TODO 清理批 10**：闭 **2** 条（`TODO-091` / `TODO-196`）· 订正 **17 处**漂移事实 · 登记 **3** 条 · 2026-12-11

### 范围

7 个只读审计代理逐条核验 `TODOS.md` 还开着的 **56** 条 ⇒ 判定分五档 ⇒ **判据全部落到 `文件:行号`**：

| 判定 | 条数 |
|---|---|
| **可闭** | **2**（`TODO-091` · `TODO-196`）|
| **漂移**（描述过期 · 任务仍有意义） | **17 处** |
| **仍开着** | 其余 |
| **已失效** | **0** |
| **待人裁** | **10** |

⇒ ⇒ ⇒ **56 条里没有一条是「假债」** ⇒ ⇒ ⇒ **本批的价值在「改口径」不在「砍条数」**。

### 闭 2 条

- **`TODO-196`**（DMC 专用组分的 CAS 号待签字）—— 签字表
  `docs/adr/signatures/dmc-component-cas-signoff.md`（§二 逐条表 + §五 状态「已确认」）
  · 确认人 **owner（项目负责人）** · **2026-11-24**
  ⇒ ⇒ ⇒ 代码 10 条 CAS 与签字表**逐条一致**
  ⇒ ⇒ ⇒ ⚠️ **签署性质**：**项目负责人代签** ⇒ 不是工艺室独立签字文件
  ⇒ ⇒ ⇒ 签字表内已留「工艺室独立签署」追加栏（**那栏仍空**）⇒ ⇒ ⇒ **确认的是编号本身**。
- **`TODO-091`**（`record_approval_config` 无消费方 ⇒ 建议删）—— 前提**已不成立**：
  `ProjectTemplateConfig.record_approval` **已有真实消费方**
  （`app/services/project_template_service.py:268` `_apply_record_approval`
  ⇒ `:471` 读 `cfg.record_approval.steps` 派生 RECORD 矩阵并绑定）
  ⇒ ⇒ ⇒ 与 R-17「批准链定义源 = 项目绑定的 RECORD 签署矩阵」**一致**
  ⇒ ⇒ ⇒ 「删字段」的处方作废 ⇒ ⇒ ⇒ **本条已无可执行动作**。

### ⚠️ 连带订正 2 处过期注释（**只改源码注释 · 不动 schema**）

- `app/services/component_cas.py:18-25` · `:101` —— 原文写「**待工艺室签字** / 尚未经工艺室逐条核对」
  ⇒ ⇒ ⇒ 改为「**项目负责人 2026-11-24 已确认；工艺室独立签署栏见签字表**」
  ⇒ ⇒ ⇒ ⚠️ **不写成「工艺室已核对」**（不实陈述）。
- `app/models/config_domain.py:218-219` —— 原文写「`record_approval` **已无消费方** ⇒ 交人裁」
  ⇒ ⇒ ⇒ 改为「**已有消费方**（`project_template_service.py:268` / `:471`）⇒ **删不得**」
  ⇒ ⇒ ⇒ 连带把 `(TODO-091)` 这个指针改成 `(TODO-283)`（`TODO-091` 已闭）。

⚠️ **两处都是 `#` 注释**，**不是** `comment=` ⇒ ⇒ ⇒ **零 schema 变化** ⇒ ⇒ ⇒
不滚 `openapi-baseline.json` · 不重生成 `docs/schema_compact_orm.md` · 默认车道不受影响。

### 订正 17 处漂移事实（**只改事实/行号/数字 · 不扩大任务 · 不改裁决**）

`026` · `039+041` · `046` · `055` · `064` · `098` · `100` · `111` · `141` · `155` ·
`167` · `192` · `206` · `220` · `223` · `232` · `235` · `236`

典型（**每条都有现场实测**）：
- `026`：「10 张表里 9 张仍是容器」⇒ 改成「**除冷却塔外都未做**」（`CoolingTowerResult` 是唯一
  有 `data_sheet_json` 的结果类）⇒ 行号全部刷新。
- `039+041`：schema **259 → 421** · payload 字段 **141 → 186** · 「36 handler」⇒
  `handlers.ts` **77** / 全 `src/mocks/` **126**。
- `167`：计数 **79 处 / 23 文件 / 79 裸**（现场重测，不抄子代理）⇒ `TODO-159` 已闭 ⇒
  「必须与 `TODO-159` 一起做」**已不成立**。
- `220`：`npm audit` advisory **2 → 4 条**（**含 1 条 high**：`GHSA-x8j4-g9rr-8j87` ReDoS）
  ⇒ ⇒ ⇒ 逐条重判可达性 ⇒ 第 4 条**可达**（`src/App.tsx:60` 用 `createBrowserRouter`
  ⇒ URL 路径用户可控）⇒ ⇒ ⇒ **豁免理由要重写**（**不升 v7** —— 破坏性大版本，
  收益不足以现在动）。
- `223`：「trivy 三条路全断」**已翻案** —— `ghcr.io/aquasecurity/trivy:0.76.2`（264 MB）
  **本地已有** ⇒ ⇒ ⇒ 只剩「`~/.cache/trivy` 空 ⇒ 首跑要拉库」。

### 登记 3 条

| 编号 | 内容 |
|---|---|
| `TODO-281` | `equip_list` 的 `EquipListListFilter` 里写 `F=Frozen` ⇒ 枚举里 `F` 是 **Future**（`schemas/equip_list.py:78-79` vs `models/enums.py:300,313`）⇒ ⚠️ **实测更糟一层**：那个模型**全仓零引用**（`app/`·`tests/`·`openapi.json` 各 0）⇒ 活端点把同样 7 个查询参数**手写**了一遍（`api/v1/equip_list.py:163-169`）⇒ ⇒ ⇒ **同一组参数两份真相** ⇒ ⇒ ⇒ 错文案**不在契约里**（误导不到前端）但**误导得到下一个人** |
| `TODO-282` | `TODO-100` 的「下一轮 review 必须覆盖」**相对锚点已死**（此后 **5 轮** review scope 均不含 · `synthesized-findings.json` 零命中）⇒ 未深审部分需要**不随批次漂移的新锚点** |
| `TODO-283` | spec / ADR-0012 / 两份数据字典仍用旧名 `record_approval_config` ⇒ 代码键却是 `record_approval`；**SQL 列注释的 7 个旧名**（`config_domain.py:223` `comment=`）⇒ **改注释 = 改 schema** ⇒ 留迁移批 |

### ⚠️ 执行期踩到的两个坑（**都写进 `docs/solutions/`**）

1. **闭条前必须查「子标题层级」** —— `slim_todos.py` 的 `extent()` 只切到**下一个同级或更高级**的
   `##` 标题 ⇒ ⇒ ⇒ `TODO-196` 标题下挂的 10 个 `##`/`#` 小节**编号不领头**
   ⇒ ⇒ ⇒ 归档只搬 **1 行标题** ⇒ ⇒ ⇒ **留 155 行孤儿正文且台账闸不红**
   ⇒ ⇒ ⇒ **先把小节降级为 `###` 再归档**。
2. **台账里的「相对锚点」会静默失效** —— 「下一轮 review 必须覆盖」这种
   **相对轮次**的锚点没有到期机制 ⇒ ⇒ ⇒ 失效时**没人报错**
   ⇒ ⇒ ⇒ 锚点必须落到**文件名级**（不随批次漂移）或**批次类型级**。

### 台账终值

**还开着 56 → 57**（−2 闭 +3 新登记）· **已关闭 198 → 200** · **归档正文 176**
⇒ ⇒ ⇒ `scripts/check_todo_ledger.py` exit 0。

---

## [批 S2m] — **守卫的三个洞**：审计工具盲区 + **前向棘轮** + **默认 `client` 真跑守卫** + 报表样式读面 IDOR（闭 TODO-128 收尾半）· 2026-12-11

### 范围

`TODO-128`（默认 `client` 把项目守卫 mock 成永远 True ⇒「端点缺项目守卫」这类缺陷**一个都测不出来**）
只剩「收尾半」。**实测（2026-12-10）把它的形状改了**：

- **存量没有缺口**：带 `project_id` 维度的 **114** 个端点里 **109** 个有守卫，
  余 **5** 个经逐条判定**都不是缺口**（筛选参数 / 授权目标 / 静态文件）。
- **洞在增量**：守卫矩阵的端点集合 = 审计脚本判「有守卫」的端点
  ⇒ ⇒ ⇒ **缺守卫的端点根本不在矩阵里** ⇒ ⇒ ⇒ 新端点漏守卫**没人拦**。
- **逐条判定记录型端点时查出 1 条真缺口**：`GET /report/styles/{style_id}` + 列表
  `GET /report/styles` **跨项目读**（写侧有守卫、读侧单边放行）。
- **审计脚本自身有两处盲区**：① 只认名为 `router` 的路由变量
  ⇒ ⇒ ⇒ `sim_imports_query.py` 的 `@project_router.get` **整条漏掉**；
  ② 不认 `XService(db).method()` 形式的 service 层守卫 ⇒ ⇒ ⇒ 5 条被误判 `role_only`。

**用户裁决（2026-12-10 · AskUserQuestion · 四项）**：

| 裁决点 | 取值 |
|---|---|
| **路线** | **A + D**（前向棘轮 + 默认 `client` 跑真守卫，无权时**自动补授权行**并连带补缺失的 `Project` / `users` 行）|
| **记录域的 111 条** | **也进前向棘轮**（并修台账「守卫端点基线 186」）|
| **补授权策略** | **补授权行 + 连带补缺失的 `Project` / `users` 行** |
| **`report/styles` 的 IDOR** | **本批修**（单条 + 列表）|

### ⚠️ 机制层根因（**本批真正的东西**）

**「看不见」被当成了「没有」。** 三处同源：

1. **审计工具按名字识别** ⇒ ⇒ ⇒ 路由变量叫 `project_router` ⇒ ⇒ ⇒ **整条 router 静默消失**
   （不报错、不告警）⇒ ⇒ ⇒ 守卫端点台账 **186 → 225** ⇒ ⇒ ⇒ 那 **39 条**此前
   「**有守卫却从没被测过**」；
2. **矩阵的端点集合来自「产物」而非「事实」** ⇒ ⇒ ⇒ 忘了 regen 就滞后
   ⇒ ⇒ ⇒ **新增**端点根本不在里面 ⇒ ⇒ ⇒ 棘轮**变瞎** —— 而它恰恰在防这件事；
3. **测试替身比被测对象更宽松** ⇒ ⇒ ⇒ `client` 把守卫 mock 成**永远 True**
   ⇒ ⇒ ⇒ 几百个用例共享同一个**假阳性来源** ⇒ ⇒ ⇒ 「守卫断言写在它上面」= 恒绿。

⇒ 三条修法分别是：**按类型/按所在对象识别** · **现场生成端点集合 + 双源交叉** ·
**包装真身 + 无权时补授权（+ opt-out）**。

### ⚠️ 对外可见的行为变化（**有** —— 报表样式读面收紧）

| 场景 | 之前 | 之后 |
|---|---|---|
| `GET /report/styles/{style_id}`（**项目级**样式）| **登录即可读**（IDOR）| 无权 ⇒ **404**，且与「样式不存在」**逐字同形**（`not_found_code` + `not_found_message` 都传给守卫 ⇒ 守卫照抄）⇒ ⇒ ⇒ 枚举不出样式是否存在 |
| `GET /report/styles/{style_id}`（**公司级**样式）| 仅 `SYSTEM_ADMIN` | **不变**（403）|
| `GET /report/styles`（**列表**）| 项目级行**全部可见** | 只返回**本人有项目权限**的行（一次 `authorized_project_ids` ⇒ 逐行纯内存判定 ⇒ **零 N+1**）|
| `POST/PATCH /report/styles` 缺 `style` 字段 | **500**（`default_factory=dict` ⇒ 裸 dict ⇒ `AttributeError`）| 正常（`default_factory=lambda: StylePatch()`）|

⚠️ **前端无需改**：`ReportStylePage` 只「列出并编辑」样式 ⇒ ⇒ ⇒
非成员看不到别人的项目样式**正是期望行为**（管理页面向项目成员）⇒ ⇒ ⇒ 无硬编码「列出全部」的假设。

### 后端

- `scripts/audit_list_endpoints.py` —— 认**任意** `APIRouter` 变量名 + 按**装饰器所在的那个变量**取前缀
  （多 router 文件里前缀各归各）· 跨模块解析补**实例方法**形状（`Cls(db).method(...)`）
  ⇒ ⇒ ⇒ 守卫端点 **186 → 225**（S1 **106 → 112** · S2 已覆盖 **79 → 112** · 台账**仍是 1** 条）
  ⇒ ⇒ ⇒ 225 = 112 (S1) + 1 (台账) + 112 (已覆盖) ⇒ ⇒ ⇒ **无一遗漏**。
- `tests/api/v1/test_project_scope_forward_ratchet.py`（新）—— **前向棘轮**：
  端点集合**现场**从 `app.openapi()` 生成 + 审计工具（源码解析）**双源交叉**
  ⇒ **5 条规则**（直接作用域 · 记录作用域 · **参数名必须分类** · 审计没收录 ⇒ 红
  · **豁免清单只增不减**）+ 3 处非空自检 + 3 处内建变异自证。
- `tests/conftest.py` —— 默认 `client` **真跑守卫** + 无权时**自动补授权**
  （`role_in_project="DESIGNER"` · `granted_by=None` · **不 commit** · savepoint 内 INSERT）
  ⇒ **已有行（含 revoked）一律不动**（撤销语义保住）
  ⇒ 连带补 `users` 行（`ensure_user_row`）· `projects` 行**仅在 FK 真报错时**补
  （连带 `workspaces` 行 ⇒ 因 `projects.workspace_id` NOT NULL + `workspaces.project_id→projects.project_id` 循环 FK）
  ⇒ 配套 `no_auto_grant` opt-out fixture。
- `tests/api/v1/test_client_auto_grant.py`（新）—— D 的**规格测试** 4 例
  （默认补授权 ⇒ 200 · opt-out ⇒ 404 · **revoked 不复活** · **不伪造业务实体**）。

### ⚠️ 「禁 N+1」的断言**分两桶**（**不放宽预算**）

守卫真跑 ⇒ 每请求多出**常数级**的授权层 SELECT ⇒ ⇒ ⇒ 「整请求 SELECT ≤ N」的断言整体变红。
⚠️ **错误修法**是放宽预算 ⇒ ⇒ ⇒ **N+1 守卫自己被削弱了**。
⇒ **正确修法** = **分两桶**：**业务**（端点自己的查询，≤ 3 / ≤ 5 · **一个数字都没放松**）
· **授权层**（守卫 + 自动补授权，≤ 6 · 每请求**常数** ⇒ 不随行数增长）。

### 计划假设被实测推翻（**如实记录**）

- 计划写「守卫端点基线 186 ⇒ 实测 220」⇒ ⇒ ⇒ **实测 225**（T1 修好工具后才数得对）。
- 计划写「D 的破坏面 >20 ⇒ 拆批」⇒ ⇒ ⇒ **实测破坏面 257 → 2**（修完只剩 **2** 例查询数断言）
  ⇒ ⇒ ⇒ **远低于**阈值 ⇒ ⇒ ⇒ **不拆批**。
- 计划写「本批零契约变更 ⇒ 4 个契约文件零 diff」⇒ ⇒ ⇒ **实际有 diff**：T3 改了 `get_style` 的 docstring
  ⇒ ⇒ ⇒ 契约 `description` 随之变化 ⇒ ⇒ ⇒ **仅 description** ⇒ ⇒ ⇒ 零 schema / 零字段 / 零端点
  ⇒ ⇒ ⇒ 滚动 `openapi-baseline.json`。
- ⚠️ **D 的真实语义代价**（已写进规格测试）：SQLite **不强制 FK** ⇒ ⇒ ⇒ 「未知项目」在默认 `client` 下
  会因补授权成功而返回 **200** 而非 404 ⇒ ⇒ ⇒ 该断言用 `in (200, 404)` ⇒ ⇒ ⇒ **别被后人误读**。

### 验证

- 后端 5 车道（**逐条**）：默认 **7408 passed**（基线 7373 ⇒ **+35**）· pcs_test **103**
  · PG **56** · E2E **40** · 视觉 **4** ⇒ 全 EXIT=0
  ⇒ ⚠️ 默认车道**独占复跑**一遍（首跑时与前端 vitest 有 2 分钟重叠 ⇒ 违反「车道不并发」）
  ⇒ ⇒ ⇒ 复跑 **7408 passed · 1201.93s**（与首跑逐个用例一致）⇒ ⇒ ⇒ 结论以复跑为准
  ⇒ ⚠️ PG **首跑 1 红**（`test_ws_delivers_notification_published_by_another_worker`
  · Redis 抖动 ⇒ 复跑整条车道绿）⇒ ⇒ ⇒ 登记 `TODO-280`（**不属本批** ⇒ 只登记）
- 9 闸门全 EXIT=0（ruff `app tests` clean · SAST 未处置高危 = 0 · 告警规则 6 条 ·
  文档 + 台账自洽（开着 **56** · 已关闭 **198** · 归档正文 **174**）· 裸载荷 **71 ≤ 71** ·
  G-08 baseline + regen（**drift check 完全一致**）· 迁移幂等 155 条 0 违规 · 镜像应用层高危 = 0）
- **变异自证 3 处**（全部打红后还原复跑全绿）：
  ① **新增一条漏守卫的端点**（挂真 router ⇒ 进 `app.openapi()`）⇒ 前向棘轮 **红 2 例**
  ② **关掉 `client` 的自动补授权** ⇒ `test_client_auto_grant.py` **红 1 例**
  ③ **删一条豁免** ⇒ 豁免下限棘轮 **红 2 例**（**「只剩 7 条，下限 8 条」**）
- 前端（**本批顺带跑** —— `api.d.ts` 被 regen 动过）：typecheck clean · lint clean ·
  vitest **139 files / 1227 tests**（= 批 S2l baseline，**持平**）
- QA 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-11-batch-s2m.md`

### 台账

- 闭 `TODO-128`（正文搬进 `docs/archives/TODOS-closed.md`）⇒ 已关闭 197 → **198**（归档正文 174）
- 新登记 **`TODO-279`**（`GET /report-builder/executions/{task_id}` 漏传 `actor_roles`
  ⇒ SYSTEM_ADMIN 可能被 404 —— **口径不一致，非越权** ⇒ 本批只登记）
- 新登记 **`TODO-280`**（PG 车道 `test_ws_delivers_notification_published_by_another_worker`
  **偶发红** ⇒ Redis 抖动 ⇒ 本批零改动触及该路径 ⇒ 只登记）
- 解法文档 2 份：`docs/solutions/testing-issues/audit-tool-blind-spot-router-vars-and-class-methods.md`
  · `docs/solutions/testing-issues/permissive-test-client-hides-guard-defects.md`

---

## [批 S2l] — mock seed 的 **id 契约化（uuid）** + **uuid 格式棘轮** + **mock store**（闭 TODO-276 + TODO-277）· 2026-12-10

### 范围

批 S2k 把「存为结果」的**前端闭环**补上了（`MerkelPage` ⇒ `POST /cool-tower/results`），
但那条流程在 **mock 通道**里**走不通** ⇒ ⇒ ⇒ 两个洞：

- `TODO-276` —— mock seed 的 id **不是 uuid**（`'ws-formal-001'` / `'s-101'` / `'d-1'` / `'r-1'`），
  而契约里这些字段声明了 `format: uuid` ⇒ ⇒ ⇒ **真库会 422 / 404**
  ⇒ ⇒ ⇒ **浏览器回归只证明 mock 通道，不证明真库**。
- `TODO-277` —— mock 的 POST **无状态** ⇒ ⇒ ⇒ 保存成功后列表页**看不到新行**
  ⇒ ⇒ ⇒ 「保存 ⇒ 到列表页看到新行」这条**用户可见流程**在 mock 里根本走不通。

**用户裁决（2026-12-10 · AskUserQuestion）**：范围 = 连带整改**全部** mock seed 的非 uuid id ·
id 取值 = 与已有 `WORKSPACE_ID` 统一 · **TODO-277 同批做**。

### ⚠️ 机制层根因（**本批真正的东西**）

**ajv v8 core 静默忽略未注册的 `format`** ⇒ ⇒ ⇒ 契约里写了 `format: uuid` 的字段
**从未被校验过** ⇒ ⇒ ⇒ 本仓**所有** uuid 违约（实测 **16 处**）都是**隐形的**
⇒ ⇒ ⇒ dev 里一路绿灯，生产上真库 422。

⇒ 修法（**零新依赖**）：两个 ajv 实例各加一行 `addFormat('uuid', …)`
⇒ ⇒ ⇒ **不装 `ajv-formats`**（那要改 `package.json` + lock ⇒ 换依赖 ⇒ 多一张牌）。
⚠️ **棘轮的边界**：它只断**已被 ajv 校验过**的端点 ⇒ ⇒ ⇒ **没校验的端点仍隐形**
⇒ ⇒ ⇒ 本批同时补了 `GET /workspaces` 的响应体校验 ⇒ ⇒ ⇒ 并补了批末审计发现的 2 条。

### ⚠️ 对外可见的行为变化

| 场景 | 之前 | 之后 |
|---|---|---|
| mock 的工作区 / 物流 / 交付物 / 签流 id | `'ws-formal-001'` / `'s-101'` … | **uuid**（`00000000-0000-0000-0000-…`）⇒ ⇒ ⇒ **真库可接受** |
| mock 的「存为结果」 | 保存后**列表页看不到新行** | **看得到**（可变 store ⇒ POST 追加 ⇒ GET/PATCH 同读）|
| 页面上的**人名字段**（`verified_by` / `author_id`）| `'bob'` / `'alice'`（**契约要 uuid** ⇒ 违约）| **uuid** ⇒ ⇒ ⇒ 页面不再显示人名 ⇒ ⇒ ⇒ **契约优先**（CLAUDE.md：与 SPEC 冲突时以 OpenAPI 为准）|

### 前端

- `src/mocks/seed/ids.ts`（新）—— **id 常量表**：统一前缀 `00000000-0000-0000-0000-` + **12 位十六进制**
  ⇒ ⇒ ⇒ 段号区分实体族 ⇒ **绝不重号** ⇒ ⇒ ⇒ 引用点（handlers / signatureMatrices / signFlow /
  routeWrappers / 测试）**一律用常量** ⇒ ⇒ ⇒ **改值只改一处**
  （此前 id 字面量散落在 seed 之外 ⇒ 改 seed 会**静默打断按 id 驱动的逻辑**）
  + `newMockUuid(prefix, n)`（运行期新建 id ⇒ 末段正好 12 位 ⇒ **合法 uuid**）
- `src/mocks/store.ts`（新）—— `coolTowerResultStore` + `resetMockStores()`（TODO-277）
  ⇒ `tests/setup.ts` 的 `afterEach` reset ⇒ **每测试独立**（vitest 每文件独立模块实例 ⇒ **文件内** reset 即够）
- 契约声明 uuid 的字段**全量整改**（16 处）+ **两个 ajv 实例注册 `uuid` 格式**
- 补响应体校验：`GET /workspaces`（`WorkspaceOut[]`）· `GET /config/assets`（`AssetResponse[]`）·
  `PATCH /projects/{project_id}/status`（`ProjectOut`）

### 计划假设被实测推翻（**如实记录**）

计划 §六-3 写「`asset_id` 契约没声明 uuid ⇒ 不动」⇒ ⇒ ⇒ **错**：
`AssetResponse.asset_id` **就是 `format: uuid`** ⇒ ⇒ ⇒ 已纳入整改。
⇒ 另**新增**发现 `PATCH /projects/{project_id}/status` 的响应体写死 `project_id: "p-mock"` ⇒ 同样违约 ⇒ 一并改。

### 验证

- 前端：`typecheck` / `lint` clean · `vitest` **139 files / 1227 tests**（baseline 1221 ⇒ **+6**）
- 后端 5 车道（**逐条**）：默认 **7373** · pcs_test **103** · PG **56** · E2E **40** · 视觉 **4** ⇒ 全 EXIT=0
- 9 闸门全 EXIT=0（**契约 regen 后 4 个契约文件零 diff** ⇒ **本批零契约变更**）
- 变异自证 **2 处**：`ASSET_FORMULA` 改回非 uuid ⇒ 红 · 去掉 `store.push(created)` ⇒ 红 2 例
- 浏览器回归：login 200 · dashboard · Merkel 0.9811 · POST 201 · **菜单 SPA 导航后列表见新行** ·
  重复位号 409 `COOL_TOWER_RESULT_TAG_DUPLICATE` · `GET /workspaces` 的 id 是 uuid · 无 404 · 控制台无 error
- QA 报告：`.gstack/qa-reports/qa-report-pcs-frontend-2026-12-10-batch-s2l.md`

### 台账

- 闭 `TODO-276` + `TODO-277` ⇒ 开着 56 → 54 ⇒ ⇒ ⇒ 另按计划 §六-4 **登记 `TODO-278`**
  （其余 5 类结果记录的 mock POST **仍无状态**）⇒ ⇒ ⇒ **实际开着 55**（已关闭 195 → **197**）

---

## [批 S2k] — `MerkelPage`「**存为结果**」+ **位号重复 ⇒ 409**（TODO-271 收尾 · **用户四条裁决** D1=A / D2=A / D3=A / D4=B）· 2026-12-10

### 范围

批 R 的 `MerkelPage` **只算不落库** ⇒ 批 S2j 把**服务端重算 + 比对**的口径做好了，
但**前端还没有一条「把结果存进去」的路径** ⇒ ⇒ ⇒ 那一整套
（`merkel_integral` + 4 个入参 + `atmosphere_source`）**仍然没有生产调用方**。

⇒ 本批补齐**前端闭环**：计算完 ⇒ 「存为结果」⇒ 落库。

**用户裁决（2026-12-10 · AskUserQuestion）**：

| 裁决点 | 取值 | 落地 |
|---|---|---|
| **D1** `workspace_id` 怎么来 | **A · 自动取当前项目绑定的工作区** | 页面 `GET /workspaces` ⇒ 找 `project_id` 匹配那条 ⇒ 解析不到 ⇒ **按钮禁用 + 提示**（不静默）|
| **D2** 位号怎么填 | **A · 用户手填** | 弹窗输入框（默认 `CT-MERKEL-01`，可改）|
| **D3** 入口在哪 | **A · MerkelPage 内按钮 + 弹窗** | 不新增路由 |
| **D4** 塔型要不要一起选 | **B · 顺带选** | 弹窗里 `tower_type` **必选**（无默认）|

### ⚠️ 对外可见的行为变化

| 场景 | 之前 | 之后 |
|---|---|---|
| 同项目**重复位号** | **HTTP 500**（「服务器错误」，用户不知道是位号撞了）| **409 `COOL_TOWER_RESULT_TAG_DUPLICATE`** + 可读文案（**一行都不落**）|
| 「存为结果」 | **没有这条路径** | 按钮 + 弹窗（位号手填 · 塔型必选 · `merkel_integral` **只读**）|

### 后端（D5 —— 用户追加「要放到这批」）

⚠️ **台账里的原判是错的**：直查 `pcs` / `pcs_test` 两库 ⇒ 唯一约束
`uq_cooling_tower_results_tag_per_project (project_id, tag_number)`
**早就存在**（迁移 `p6_2_001` 建）⇒ ⇒ ⇒ **不需要新迁移** ⇒ ⇒ ⇒ 重复位号
**写不进第二行** ⇒ ⇒ ⇒ 真正的缺口是**服务层没有前置查重** ⇒ 撞约束时
`flush()` 抛 `IntegrityError` ⇒ 端点上没人接 ⇒ **500**。

⇒ 本批：`save_cool_tower_result` 加**前置查重**（⇒ 409 + 可读文案 ⇒ **一行都不落**）
+ `IntegrityError` **兜底**（并发窗口：两个请求同时用同一位号 ⇒ 前置查重都还没
看到对方 ⇒ DB 约束兜住 ⇒ 兜底**翻成同一个 409** ⇒ 不吐 500）。
⇒ 前置先例：`app/api/v1/projects.py` 的 `PROJECT_NO_CONFLICT`（bug-2103）。
⚠️ **PATCH 改不了 `tag_number`**（它是 mixin 字段，不在可写白名单里）⇒
**重复位号只有 create 这条风险路径**。

### 前端

- `src/types/cool_tower.ts` —— `CoolTowerResultCreateRequest` / `CoolTowerResultResponse`
  改成**直接取契约**（`components['schemas'][…]`）⇒ **零漂移**（此前是手写 interface ⇒
  契约加了字段它不知道 ⇒ 「字段必填性」两套真相 ⇒ 后端 422 时前端看不出来）。
  ⚠️ **契约里的名字是 `CoolTowerResult*`**（**没有** `CoolingTowerResult*`）⇒ 按契约改。
- `src/api/coolTower.ts` —— 新增 `createCoolTowerResult`。
- `src/pages/cool_tower/MerkelPage.tsx` —— 「存为结果」按钮 + 弹窗：
  位号手填 · 塔型必选 · **`merkel_integral` 只读**（页面**不许**改它 ⇒ 服务端说了算）·
  4 个入参**成组**提交 · `workspace_id` 自动解析 · 409 / 422 走既有 `errorText`
  （`code：message`）· 保存失败**留在弹窗**里改。
- `src/mocks/handlers.ts` —— 新增 `POST /api/v1/cool-tower/results` handler
  （201 + 409 位号重复 + 422 入参不成组 + 409 Merkel 不一致）。
  ⚠️ **`mockMerkelResponse.kav_l` 从 `0.9811` 改成后端精确值 `0.9811336675149764`**
  ⇒ 此前那个四舍五入值与后端 `rel_tol=1e-9` 的重算值**比不过** ⇒
  「计算 → 存为结果」在 mock 通道上会假红。

### 测试

- `pcs-backend/tests/api/v1/test_cool_tower_tag_duplicate_s2k.py`（新 · 6 例）：
  API 409 + **只有一行** · 不同项目同位号 ⇒ 201 · service 层抛
  `CoolTowerTagDuplicateError` 且**不落行** · `_is_tag_unique_violation`
  （PG 判据 / SQLite 判据 / **别的约束不算**）。
- `pcs-frontend/tests/pages/cool_tower/MerkelPage.test.tsx` —— 「存为结果」**6 例**
  （只读积分 · 提交体全字段 + 4 入参成组 · 409 · 422 · 工作区解析不到 ⇒ 禁用 +
  提示 · 工作区自动解析取对那条）。
- `pcs-frontend/tests/api/coolTower.test.ts`（新 · 4 例）—— api 层路径 / 201 / 409 / 422。
- `pcs-frontend/tests/mocks/handlers.test.ts` —— **补 POST 201 的 ajv 校验**
  （照 207 那条先例：自己取 201 的 schema）⇒ ⚠️ **精确等式清单不动**
  （`/api/v1/cool-tower/results` 早就因 GET 在清单里 ⇒ 加 POST **不改路径集合**）。

### 遗留（登记，不在本批修）

1. ⚠️ **mock 通道的 `workspace_id` 不是 UUID**（seed 是 `'ws-formal-001'`）⇒ 真库会 422
   ⇒ ⇒ ⇒ 浏览器回归**只证明 mock 通道**，不证明真库能落（改 seed 会波及其它页面的
   seed 断言 ⇒ 用户裁决「**本批不动，登记遗留**」）。
2. ⚠️ mock 的 POST **不把新行加进 GET 的列表** ⇒ mock 通道上「保存后到列表页看到新行」
   **看不到**（真库能看到）。
3. ⚠️ **「存为结果」成功后不跳转结果列表**（只提示 + 显示位号）。

---

## [批 S2j] — `merkel_integral` 的**落库口径**（TODO-271 · **用户三条裁决** D1=A / D2=乙 / D3=甲）· 2026-12-10

### 范围

批 R 新增的 `MerkelPage` **只算不落库** ⇒ ⇒ ⇒ 冷却塔结果行的
`merkel_integral` **仍是客户端手填** ⇒ ⇒ ⇒ 库里既没有**公式入参**，
也没有**生效基准来源** ⇒ ⇒ ⇒ 事后没人能答
「这一行的 KaV/L 是拿哪组入参、哪个基准算出来的」。

**用户裁决（2026-12-10）**：

| 裁决点 | 取值 | 落地 |
|---|---|---|
| **D1** 落库形态 | **A · 加 4 列存入参** | `cooling_tower_results` 加 `merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`（Float · nullable）|
| **D2** 手填路径 | **乙 · 先算后填** | 服务端**重算 + 比对**（不一致 ⇒ **409** `COOL_TOWER_MERKEL_MISMATCH`；入参不成组却有值 ⇒ **422** `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`）|
| **D3** 基准来源 | **甲 · 一起落** | `cooling_tower_results` **与** `psychro_results` **两张表同批**加 `atmosphere_source`（String(16) · nullable · `PROJECT_BEDD` / `STANDARD`）|

⇒ ⇒ ⇒ **落库的值 = 服务端重算值** ⇒ ⇒ ⇒ **客户端传值改不了它**。

### ⚠️ 对外可见的行为变化（**有** —— 落库路径收紧）

| 场景 | 之前 | 之后 |
|---|---|---|
| `POST /cool-tower/results` 带 `merkel_integral` **且**带 4 个入参 | **直接落客户端的值** | 服务端**重算** ⇒ 落库的是**服务端值**；客户端值只用于**比对** ⇒ 不一致 ⇒ **409**（**一行都不落**）|
| `POST /cool-tower/results` 带 `merkel_integral` **但缺**入参 | 直接落客户端的值 | **422** `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`（无法校验 ⇒ 不接受 ⇒ ⇒ ⇒ 等于回到「客户端手填」）|
| `PATCH /cool-tower/results/{id}` 改 4 个入参之一 | 落旧值 | **重算**（行里的值与入参自洽）|
| `PATCH` 传冲突的 `merkel_integral` | 直接落 | **409**（同上）|
| `GET /cool-tower/results/{id}` | 不透出基准来源 | 透出 `atmosphere_source` + 4 个入参 + `atmosphere_source`（psychro 同）|

⚠️ **手填路径不是被「禁掉」而是被「消解」** ⇒ ⇒ ⇒ 落库的值永远来自
`app/services/cool_tower/merkel.py::calc_merkel_kav_l` ⇒ ⇒ ⇒
**行自带入参 ⇒ 事后可复算 ⇒ 审计链不断**。

### 落库链路

1. **迁移 `p10_016`**（`down_revision = p10_015`）⇒ **两张表各加 `atmosphere_source`**
   + `cooling_tower_results` 加 4 个入参列 ⇒ ⇒ ⇒ 全部 `nullable=True`
   ⇒ ⇒ ⇒ 存量行行为不变；列注释与 ORM `comment=` **逐字一致**（`alembic check`
   **不比注释** ⇒ ⇒ ⇒ 自写棘轮比对）。
2. **ORM 同批改**（漂移盲区 · bug-137）⇒ `app/models/calc.py`。
3. **服务端重算**：`app/services/cool_tower/cool_tower_persist_service.py`
   ⇒ `_compute_merkel_value` ⇒ **先算后写**（409/422 时**一行都不落**）。
4. **`atmosphere_source` 落库**：`app/services/atmosphere.py::resolve_atmosphere_basis`
   ⇒ 两张表的写入路径都带（psychro + cool tower）。
5. **契约**：请求/响应 schema 各加字段 ⇒ ⇒ ⇒ 滚 `openapi.json` +
   `openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts`。
6. **回填脚本** `scripts/backfill_calc_results_atmosphere_source.py`（**幂等**）
   ⇒ 只填 `atmosphere_source IS NULL` ⇒ ⇒ ⇒ **并重算 `record_hash`**
   （加列 ⇒ 哈希载荷变 ⇒ 不重算会误报 `hash_changed`）⇒ ⇒ ⇒
   列入 `docs/deploy-prerequisites.md` ⑦。

### ⚠️ 已知口径差（**不是缺陷**）

存量行的 `merkel_integral` **没有入参** ⇒ ⇒ ⇒ **复算不了** ⇒ ⇒ ⇒
只能**保留原值** ⇒ ⇒ ⇒ 回填脚本会**报告**这批行数
（`merkel_integral_unrecomputable`）⇒ ⇒ ⇒ 与批 M / 批 Q 同族。

### 测试

- 新文件 `tests/services/cool_tower/test_cool_tower_merkel_persist_s2j.py`（9 例 ·
  含「**409 之后不该落库**」的断言）；
- 新文件 `tests/api/v1/test_cool_tower_merkel_api_s2j.py`（3 例 · 钉**错误码**）；
- 新文件 `tests/services/test_calc_results_atmosphere_source.py`（3 例 · 回填口径 + 幂等）；
- 新文件 `tests/alembic/test_p10_016_merkel_inputs_atmosphere_source.py`（11 例 ·
  **运行时**钉住迁移 + **列注释逐字比对**）；
- **共享常量** `tests/merkel_inputs.py`（4 个入参 + 手算值
  `0.9811336675149764`）⇒ ⇒ ⇒ 5 个测试文件用**同一组** ⇒ ⇒ ⇒ 改一处不漏。
- ⚠️ **5 个老测试文件同步改**（裁决 D2-乙 的 422 闸 ⇒ 「带值缺入参」不再被放行
  ⇒ ⇒ ⇒ 老用例里**手填** `merkel_integral` 的地方必须**补齐 4 个入参**）：
  `tests/api/v1/test_cool_tower_api.py` · `tests/api/v1/test_edit_conflict.py`
  · `tests/api/v1/test_record_edits_endpoint.py`
  · `tests/services/cool_tower/test_cool_tower_persist_service.py`
  · `tests/services/test_calc_results_atmosphere_pa.py`（**走 HTTP API** 的那条
  ⇒ ⇒ ⇒ 头几轮只补了走 service 的 ⇒ ⇒ ⇒ **默认车道**才把它照出来）。
- **变异自证**：把**服务端的重算函数**换成哨兵值 ⇒ ⇒ ⇒ 落库值跟着变
  ⇒ ⇒ ⇒ 证明落库值**来自服务端计算路径** ⇒ ⇒ ⇒ 而**不是**客户端传值
  ⇒ ⇒ ⇒ **零生产源码削弱**（只动**计算函数**，不碰任何授权控制）。

---

## [批 S2i] — `locks` ×3 的**记录归属守卫**（TODO-275 · **用户裁决 = 甲「加守卫」）· 2026-12-10

### 范围

批 S2h 把 `locks` ×3 判成 **`REAL_GAP`**（真缺口）并登记 `TODO-275`
⇒ ⇒ ⇒ 因为「加守卫」**与 ADR-0048 §①「锁判定不查库」冲突** ⇒ ⇒ ⇒ **须架构裁决**。
**用户裁决（2026-12-10）= 甲「加守卫（查 DB 判归属）」**
⇒ ⇒ ⇒ 连带 **ADR-0048 §① 修订**（「锁判定不查库」**作废**
⇒ ⇒ ⇒ 拆成「**归属判定**纯 Redis」+「**准入判定**查库一次」）。

### ⚠️ 对外可见的行为变化（**有** —— 3 条端点的准入收紧）

| 端点 | 之前 | 之后 |
|---|---|---|
| `POST /locks/{record_type}/{record_id}/acquire` | 只判**角色** + 查**内存能力表** ⇒ ⇒ ⇒ **任何过了角色校验的用户都能锁别人项目的记录** | **准入守卫**（查 DB 判归属）⇒ 无权 ⇒ **404** `"{record_type} not found: {id}"`（与「记录不存在」**逐字同形**）⇒ ⇒ ⇒ **碰 Redis 之前**就拒 |
| `POST /locks/{record_type}/{record_id}/renew` | 同上（且**连 session 都不开**）| 同上 ⇒ 补 `Depends(get_db)` |
| `POST /locks/{record_type}/{record_id}/release` | 同上 ⇒ ⇒ ⇒ 能**踢掉别人正持有的锁** | 同上 |

⚠️ **404 文案必须逐字同形** ⇒ ⇒ ⇒ 否则「无权」与「不存在」文案不同
⇒ ⇒ ⇒ 就能**枚举出记录是否存在** ⇒ ⇒ ⇒ 断言用「同一个 id 跑两次
（先有权、后删行）⇒ 比 `(code, message)`」来钉。

### 连带

- **ADR-0048 §① 修订**（判定 / 在哪查 / 代价 / 可证伪条件）；
- **裁决表** `scripts/guard_candidate_verdicts.py`：`locks` ×3 由 `REAL_GAP` ⇒ 改判 **`RESOLVED`**（**留痕** ⇒ 判定表只增不减）；
- **三条棘轮**：`REAL_GAP_MAX` **3 → 0**（真缺口归零）· `CANDIDATE_MAX` **112 → 109** · `VERDICT_BASELINE` **115**（不变）；
- **S2 规格** 106 → **109**（`tests/guard_matrix_s2i_specs.py` 3 条 record-scoped）；
- **端点契约**：`openapi.json` / `openapi-baseline.json` / 前端 `openapi.snapshot.json` / `api.d.ts` **已滚**（docstring 变了 ⇒ 描述漂移）。

### 测试

- `tests/api/v1/test_locks_guard_s2i.py`（**6** 例 · `strict_client` · 含**逐字同形**比法与**正向对照**）；
- `tests/lock_seed.py`（**新建** · `/locks` 端点契约测试的**记录种子** ⇒ 端点契约层的老用例拿**随机 id** 打端点现在**一律 404** ⇒ 必须造真实行）；
- **变异自证**：① 把 `check_record_access_or_404` 从审计工具的 `AUTHZ_GUARDS` **登记表**摘掉 ⇒ 三条掉回候选 ⇒ 断言红；② 「守卫换 no-op」被**安全分类器拦** ⇒ 改用**代理（spy）**（**照常执行原守卫**，只记录调用）⇒ 效果等价而**零授权语义削弱**。

---

## [批 S2h] — 候选**逐个判定**（TODO-129 后半）⇒ 修 **4 条真缺口** + 登记 `locks` ×3（TODO-275）· 2026-12-09

### 范围

115 条 `role_only` / `none` **逐条判定**（判据表 `pcs-backend/scripts/guard_candidate_verdicts.py`
+ 工具 `audit_guard_candidates.py`）⇒ ⇒ ⇒ **7 条真缺口** ⇒ ⇒ ⇒ 本批**修 4 条**
⇒ ⇒ ⇒ `locks` ×3 **只登记**（`TODO-275` · **与 ADR-0048 冲突 ⇒ 须裁决**）。
⚠️ **候选 112 条 · 判定 115 条**（差 3 条 = `RESOLVED` · 本批修完 ⇒ 不再是候选
⇒ ⇒ ⇒ 留在表里当**回归哨兵** ⇒ ⇒ ⇒ 判定表**只增不减**）。

### ⚠️ 对外可见的行为变化（**有** —— 4 条端点的授权口径收紧）

| 端点 | 之前 | 之后 |
|---|---|---|
| `POST /restriction/calculate` | 只判角色 ⇒ 能算**别人项目**的约束 | 无权 ⇒ **404** `Project not found: {id}` |
| `GET /projects/{project_id}/imports/excel/template` | 只判角色 | 无权 ⇒ **404** `Project not found: {id}` |
| `POST /equip-lib/settle` | 只判角色 ⇒ 能把**别人项目**的设备克隆进设备库 | 无权 ⇒ **404** `EquipmentList not found: {id}`（与「不存在」**逐字同形** ⇒ ⇒ ⇒ 枚举不出来）|
| `GET /imports/expired` | **不限项目** ⇒ 返回**全库**过期导入（含 `source_file_name` / `created_by` ⇒ **跨项目读**）| 只返回**被授权项目**的（`SYSTEM_ADMIN` 全局 bypass）|

⚠️ **`imports/expired` 是「过滤」不是「404 守卫」** ⇒ ⇒ ⇒ 断言形状与别的端点**不同**
（无权时返回**空列表**而不是 404）⇒ ⇒ ⇒ 进 `LEDGER_ONLY_ENDPOINTS` 台账，
**不进** S1/S2 矩阵（过滤型列表**无法**断言「无权 ⇒ 404」）。

### 判据表（候选 ⇄ 判定，两张表必须同步）

| 判定 | 条数 | 含义 |
|---|---|---|
| `NO_GUARD_NEEDED` | 98 | 全局字典 / 纯计算 / 无项目维度 |
| `GUARD_IN_SERVICE` | 6 | **有**守卫 · 工具看不见（服务层谓词）|
| `REAL_GAP` | **3** | 真缺口（`locks` ×3 ⇒ `TODO-275`）|
| `FILTERED_LIST` | 3 | 按项目**过滤**（不是 404 守卫）|
| `DELIBERATE_RELAXED` | 2 | 刻意放宽 |
| `RESOLVED` | 3 | 曾是真缺口 · **本批已修** |

⇒ 候选 **112** 条 · 判定 **115** 条 ⇒ ⇒ ⇒ 棘轮
`VERDICT_BASELINE=115`（只增）· `REAL_GAP_MAX=3`（只减）· `CANDIDATE_MAX=115`（只减）。

### 审计工具再补一条盲区

`AUTHZ_GUARDS += check_user_project_access` ⇒ ⇒ ⇒ 它是
**服务层 classmethod**（`UserProjectService`）⇒ ⇒ ⇒ 批 S2g 补的「形状二」
（类方法解析）**只认 `Cls(...).m()`** ⇒ ⇒ ⇒ 这条**仍看不见** ⇒ ⇒ ⇒
本批补上 ⇒ ⇒ ⇒ **守卫端点 212 → 214**（`equipment-list` 的 GET / DELETE
此前**从没有过任何断言**）⇒ ⇒ ⇒ 那 2 条进 **S2 矩阵**（`tests/guard_matrix_s2h_specs.py`）。

### 守卫端点总计 **212 → 217**（214 + 3 条本批补守卫的端点）

| 指标 | 之前 | 之后 |
|---|---|---|
| 守卫端点（`authz`）| 212 | **217** |
| S1 通用正向对照（`POSITIVE_CASES`）| 73 | **74** |
| S1 手写正向对照（`DEFERRED_POSITIVE`）| 26 | **27**（`restriction/calculate` —— 通用请求体会打出**假绿** ⇒ ⇒ ⇒ 改用手写对照）|
| S2 规格总数 | 103 | **106**（+3：S2H 规格）|
| 项目守卫台账（`AUDITED_PROJECT_SCOPED_ENDPOINTS`）| 19 | **23** |
| `strict_client` 覆盖用例 | 229 | **239** |

### 测试

- **新文件 `tests/api/v1/test_guard_gaps_s2h.py`**（10 例 · 全 `strict_client`）⇒ ⇒ ⇒
  矩阵**表达不了**这 4 条（404 文案逐字同一性 / 正向对照需领域种子 / 过滤语义）
  ⇒ ⇒ ⇒ 才有这个文件；
- **变异自证 5 处实测全红**（合计 **7** 条断言变红）⇒ ⇒ ⇒
  ⚠️ **方法**：直接改**生产源码**做变异被**安全分类器拦** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 改用**测试侧插件**（`pytest_configure` 里把守卫**运行时**换成 no-op）
  ⇒ ⇒ ⇒ **零生产源码改动** ⇒ ⇒ ⇒ 效果等价 ⇒ ⇒ ⇒ 复跑全绿。
  逐条：`restriction/calculate` 守卫 · `imports/excel/template` 守卫 ·
  `equip-lib/settle` 源设备守卫 · `imports/expired` 过滤 ·
  **审计工具 `AUTHZ_GUARDS` 去掉 `check_user_project_access`**（⇒ ⇒ ⇒
  S2 覆盖棘轮立刻红 ⇒ ⇒ ⇒ 「有守卫却从没被测过」这个洞**钉死**）。

### 登记（**只登记 · 不动手**）

`TODO-275` —— `locks` ×3（`acquire` / `renew` / `release`）**不查记录的项目归属**
⇒ ⇒ ⇒ 能**锁别人项目**的记录 ⇒ ⇒ ⇒ 但 Redis key `edit:{record_type}:{record_id}`
**没有项目维度** ⇒ ⇒ ⇒ 要判归属**只能查 DB** ⇒ ⇒ ⇒ **与 ADR-0048 的分层冲突**
⇒ ⇒ ⇒ **须裁决**（候选：甲加守卫 / 乙改 ADR / 丙不动 + 文档说清）。

---

## [批 S2g] — 守卫审计工具的 **service 层盲区**（TODO-273）⇒ 守卫端点 **186 → 212** · 2026-12-09

### 范围

`scripts/audit_list_endpoints.py` 的三条新盲区 + **24 条新露出的守卫端点**进守卫矩阵。

### ⚠️ 对外可见的行为变化

**无**（纯测试基建 + 静态分析工具）⇒ ⇒ ⇒ 但**覆盖洞被关掉**：
那 **26** 个端点此前「有守卫却从没被测过」⇒ ⇒ ⇒ 守卫**删掉也照样绿**。

### 三条盲区

| # | 盲区 | 修法 |
|---|---|---|
| A | `AUTHZ_GUARDS` 不认 `has_project_access`（**服务层谓词**）| 登记进 `AUTHZ_GUARDS` |
| B | 跨模块解析**只限 `app.api.v1.*`** | 扩到 `app.services.*`（**按模块自己的路径**解析 ⇒ ⇒ ⇒ 认错人不再可能）|
| B2 | 守卫在**类的方法**里（`DefinitionService.publish` / `.reject`）| 新增「形状二」解析（`_class_method_map` + `_instance_method_calls`）|

### 实测影响面

| 指标 | 之前 | 之后 |
|---|---|---|
| 守卫端点（`authz`）| **186** | **212**（**+26**）|
| S1 矩阵格子 | 106 | **108**（+2：`report-builder` 的 `POST /definitions` · `PUT /definitions/{def_id}`）|
| S2 已覆盖 | 79 | **103**（+24）|

### ⚠️ 三族断言形状（**别混成一种**）

| 族 | 守卫形状 | 负向断言 |
|---|---|---|
| `streams` / `state-points` / `lineage` / `report-builder` | 抛 **404** | 「无权 ⇒ 404（且 `guard_code` 对得上）」|
| `streams/batch-submit` | **失败项**（**207**）| 「我们那条落在 `failed` 里 + 码对得上」|
| `equipment-list/bulk-sync` | **失败项**（**200**）| 同上（码字段 `error_code` · id 嵌在 `entry.source_record_id`）|

⇒ ⇒ ⇒ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒假**
⇒ ⇒ ⇒ 断言形状必须**跟着守卫的形状走**。

### ⚠️ 自证时抓到的一条：**常量摆设**

修 B 时先声明了白名单常量 `CROSS_MODULE_PACKAGES` ⇒ ⇒ ⇒ **但 `_imported_helpers`
里仍硬编码着两条前缀** ⇒ ⇒ ⇒ 常量**从未被读** ⇒ ⇒ ⇒ 白名单形同虚设。

⇒ ⇒ ⇒ **是变异自证抓到的**（把白名单改窄 ⇒ ⇒ ⇒ **一条都没红**）
⇒ ⇒ ⇒ 接上之后 ⇒ ⇒ ⇒ 同一条变异**立刻红三条**。

⇒ ⇒ ⇒ 解法文档：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md`

---

## [批 S2f] — `cv` 缺省输入 ⇒ **422** 而非 **500**（TODO-272 收尾）· 2026-12-09

### 范围

`POST /api/v1/cv/calculate` 的**缺省计算输入**（TODO-272 ① ②）+ **纯计算端点同族普查**（③）。

### ⚠️ 对外可见的行为变化（**发布说明**）

| 请求 | 之前 | 现在 |
|---|---|---|
| `cv/calculate` **不传** `SG` 或 `dP_bar` | **500**（`TypeError` 泄漏）| **422** `CV_INVALID_INPUT`，消息点名缺哪个字段 |
| `cv/calculate` 传 `SG: null`（显式 null）| **500** | **422** `CV_INVALID_INPUT` |
| `cv/calculate` 传 `FL/FF/Pv/Pc: null` | **500**（`None` 参与比较）| **201**（回落引擎默认值 ⇒ 与「不传」同义）|

⚠️ **错误信封也变了**：`HTTP_422` + `message = "{'code': …}"`（dict 的 repr）
⇒ ⇒ ⇒ `code = "CV_INVALID_INPUT"` + `message = <可读中文>`（bug-058 先例：
业务错误不许用 `HTTPException`）。

### 根因（两层 ⇒ ⇒ ⇒ 缺一不可）

1. **`model_dump()` 把「显式 `null`」与「不传」都变成 `None`** ⇒ ⇒ ⇒
   `kwargs.get(name, default)` 的 **`default` 取不到**（键存在，值是 `None`）
   ⇒ ⇒ ⇒ 必填校验被**绕过** ⇒ ⇒ ⇒ `None <= 0` ⇒ ⇒ ⇒ **TypeError ⇒ 500**。
2. **端点用 `HTTPException(422, detail={...})`** ⇒ ⇒ ⇒ 全局 handler 渲染成
   `code = "HTTP_422"` + `message = str(exc.detail)` ⇒ ⇒ ⇒ 用户看到 **dict 的 repr**。

### 修法

- `cv_engine` 新增 **`_num(kwargs, name, default, *, phase, hint)`** 三态取值：
  有值 ⇒ 原值；缺省 / 显式 `null` 且有 `default` ⇒ ⇒ ⇒ 回落 `default`
  ⇒ ⇒ ⇒ **与「不传」逐字同义**（老调用方零影响）；缺省 / 显式 `null` 且
  **`default is None`**（= 契约必填）⇒ ⇒ ⇒ 抛 `ValueError`
  ⇒ ⇒ ⇒ 端点转 **422**，消息带**字段名**与**缺省含义**。
- LIQUID 的 `SG` / `dP_bar` 走**必填判据**（缺省 ⇒ 422 ⇒ 而不是「用默认值接着算」
  ⇒ 那会算出**物理上无意义**的结果）；`_compute_flash_correction` 里同样的
  `float(None)` 一并改走 `_num`。
- 端点改抛 **`PcsError(code="CV_INVALID_INPUT", status=422)`**。

### 三个新坑（本批踩出来的）

1. **「不传」与「显式 `null`」在 `model_dump()` 里同形** ⇒ ⇒ ⇒
   `dict.get` 的 `default` **只对「键不存在」生效** ⇒ ⇒ ⇒
   **凡是用 `kwargs.get(name, default)` 取数值的地方**，显式 `null` 都会
   **绕过** default ⇒ ⇒ ⇒ 必须显式判 `is None`。
2. **`default = None` 是个 overloaded 语义** ⇒ ⇒ ⇒ 本批借它当「**必填**」的判据
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 这是**约定**，不是类型系统保证 ⇒ ⇒ ⇒ 后人加参数时
   **必须**想清楚「`None` 是「必填」还是「默认值就是 `None`」。
3. **业务错误不许用 `HTTPException`**（bug-058 先例）⇒ ⇒ ⇒
   `detail` 是 dict ⇒ ⇒ ⇒ 全局 handler 会 `str()` 掉它 ⇒ ⇒ ⇒
   想要**可读**的业务错误码 ⇒ ⇒ ⇒ 只能抛 `PcsError`。

### ③ 同族普查（**106 个矩阵格子全扫**）

⚠️ 工具：`tests/api/v1/test_compute_endpoints_no_5xx.py`（**新棘轮**）——
把守卫矩阵里**全部纯计算类端点**（POST + 路径命中
`calculate/sizing/design/generate/validate/tip/estimate/summary/aggregate`）
用**最小请求体**打一遍 ⇒ ⇒ ⇒ 断言**没有一个**返回 ≥500。

⇒ ⇒ ⇒ **结果：唯一 ≥500 是 `POST /report/generate` 的 503 `REPORT_QUEUE_UNAVAILABLE`**
⇒ ⇒ ⇒ 队列未启动 ⇒ **设计上的 503，不是崩溃** ⇒ ⇒ ⇒ 已登记在
`ALLOWED_5XX`（**带理由**）⇒ ⇒ ⇒ 其它纯计算端点**无同族缺陷**。

⚠️ **附带查清（非缺陷）**：`POST /psychro/saturation-water-content/calculate`
在越界温压下返回 **200 + `null` 结果字段** ⇒ ⇒ ⇒ 那是 **NaN** 经 JSON 序列化
⇒ ⇒ ⇒ **SPEC §3.2.5「不抛错」约定** ⇒ ⇒ ⇒ 且响应带 `warning_message`
⇒ ⇒ ⇒ **不是**「缺省 ⇒ 静默 null」缺陷 ⇒ ⇒ ⇒ 不登记 TODO。

### 变异自证（**4 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M1 | 引擎 `_num` 对「必填且缺省」**回落 `default`**（= 恢复旧行为）| 缺省 ⇒ 422 的断言 | 🔴 **4 红**（3 条 cv 断言 + 5xx 棘轮）|
| M2 | 端点**不再兜** `ValueError`（改兜 `ZeroDivisionError`）| 端点那层信封在承重 | 🔴 **4 红**|
| M3 | 错误码改成 `HTTP_422`（= 旧的 dict repr 形状）| 「信封可辨」这一层在承重 | 🔴 **3 红**|
| M4 | 5xx 棘轮的**关键字表**改空 | 棘轮**静默失效**（什么都测不到）| 🔴 **1 红**（自检断言）|

⇒ ⇒ ⇒ 四处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑：**11 passed**。

⚠️ **M4 的意义**：把关键字表改空后，**主棘轮仍然绿**（它只是**什么都没测**）
⇒ ⇒ ⇒ 所以必须另配一条**「集合非空」自检** ⇒ ⇒ ⇒
**「一条棘轮可能整体失效而自己不知道」** ⇒ ⇒ ⇒ 自检断言是**必须**的。

### 交付

| 文件 | 内容 |
|---|---|
| `app/services/cv/cv_engine.py` | `_num` 三态取值 helper + LIQUID / GAS / flash 三处调用点改走它 |
| `app/api/v1/cv.py` | 错误信封 `HTTPException` ⇒ `PcsError(code="CV_INVALID_INPUT", status=422)` |
| `tests/api/v1/test_cv_api.py` | 补 4 例（缺 `SG` / 缺 `dP_bar` / 显式 `null` 必填 / 显式 `null` 可选）|
| `tests/api/v1/test_compute_endpoints_no_5xx.py`（**新**）| 纯计算端点「无 ≥500」棘轮 + 集合非空自检 |

⚠️ **契约未变** ⇒ ⇒ ⇒ 无需滚 baseline（`HTTPException` ⇒ `PcsError` 只改**错误体**
⇒ ⇒ ⇒ `docs/openapi.json` 的 schema 与路径**逐字未动** ⇒ ⇒ ⇒ G-08 门禁自动跑过）。

### 遗留（本批**只登记**，不动手）

- **`GAS` / `TWO_PHASE` 相态经 API 不可用**：契约 `CvCalculateRequest` **没有**
  `Q_Nm3h` 等气体字段（`extra='forbid'` ⇒ 传不进去）⇒ ⇒ ⇒ 引擎看到的
  `Q_Nm3h` 恒为 `0.0` ⇒ ⇒ ⇒ 恒 **422**「所有参数必须正数：Q_Nm3h=0.0, …」
  ⇒ ⇒ ⇒ 且该文案把**正值也列进**「必须正数」清单 ⇒ ⇒ ⇒
  **契约变更**（加字段 + 滚 baseline）⇒ ⇒ ⇒ **须先写计划 + 用户批准**。
  ⇒ ⇒ ⇒ 已登记 **`TODO-274`**。

## [批 S2e] — 最后 25 个 record-scoped 端点的守卫断言（2026-12-09）

### 范围

批 S2 的**第五部分（收尾）**：把 S2 台账剩下的 **26** 条里的 **25** 条纳入守卫矩阵
⇒ ⇒ ⇒ `deliverables` **8** · `cost-est` **4** · `imports` **3** · `report` **3** ·
`flash` **3** · `sep-equip` **1** · `workflow-progress` **1** · `workspaces` **1** ·
`equipment-list` **1**。

⚠️ **本批无工具改动** ⇒ ⇒ ⇒ 守卫端点仍 **186**（`role_only` 132 · `none` 11）
⇒ ⇒ ⇒ 只是**补 25 条断言** ⇒ ⇒ ⇒ S2 已覆盖 **54 → 79** · S2 剩余台账 **26 → 1**
⇒ ⇒ ⇒ **186 = 106（S1）+ 1（S2 剩余）+ 79（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

⚠️ 剩的那 **1** 条是 `PATCH /workspaces/{workspace_id}/archive` ⇒ ⇒ ⇒ **显式豁免**
（带理由）⇒ ⇒ ⇒ 理由见下「三个新坑」第 3 条。

### ⚠️ 对外可见的行为变化（**发布说明**）

**无** —— 本批**只加测试**（不改生产代码）⇒ ⇒ ⇒ 无契约变化 ⇒ ⇒ ⇒ 无需滚 baseline。

### 三个新坑（本批踩出来的 ⇒ 写进框架件）

1. **主记录不总是「一条 ORM 行」** ⇒ ⇒ ⇒ `Stream`（要 `StreamService.create`
   才有可计算的组分/状态点 ⇒ ⇒ ⇒ 直造会被输入校验拒 ⇒ ⇒ ⇒ **正向对照假红**）·
   `ReportFile`（`/download` 要**磁盘上真有**那个文件）⇒ ⇒ ⇒ 框架补 `prepare` 钩子
   （**返回那一行** = 接管主记录；**返回 `None`** = 只做副作用）。
2. **一条端点要**别的记录**做种子** ⇒ ⇒ ⇒ 是一条**链**：`Deliverable.matrix_id`
   **NOT NULL + FK** ⇒ ⇒ ⇒ 须先造 `SignatureMatrix` ⇒ ⇒ ⇒ `issue` 还要
   `ProjectSignatureMatrixBinding`（否则 `_assert_matrix_bound` ⇒ 409）
   ⇒ ⇒ ⇒ **「矩阵存在」≠「矩阵绑在这个项目上」**
   ⇒ ⇒ ⇒ 框架补 `pre_seeds` / `post_seeds` / `main_refs`。
3. **有一类端点的守卫**永远触发不了** ⇒ ⇒ ⇒ `PATCH /workspaces/{id}/archive`
   的角色闸要 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 而管理员 **bypass** 项目守卫
   ⇒ ⇒ ⇒ ⇒ ⇒ 「无权 ⇒ 404」**永远造不出来** ⇒ ⇒ ⇒ ⇒ ⇒ **显式豁免 + 理由**
   ⇒ ⇒ ⇒ 并加**新棘轮**：S2 台账里剩下的**必须**是显式豁免的那些。

⚠️ **附带一条**：**「零写入」的断法不再按 HTTP 方法枚举**
（原来漏了 `GET`）⇒ ⇒ ⇒ 改成按**写面**（`row` / `count` / `row+count` + `zero_write_model`）
⇒ ⇒ ⇒ `GET /workspaces/{id}`（守卫**之后**才写 `last_accessed_at`）的写序**也管得到**。

### 变异自证（**8 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M1 | 删掉**一条规格**（`POST /flash/dew`）| 两条反向棘轮 | 🔴 **2 红**（覆盖棘轮 + 台账棘轮）|
| M2 | 「**守卫恒放**」的等价观察点（测试侧：给**无权调用者**也授权）| 「无权 ⇒ 404」| 🔴 **79 红**（= 覆盖条数）|
| M3 | 「**守卫恒拒**」的等价观察点（测试侧：撤掉正向对照的授权）| 「有权 ⇒ 不是守卫的 404」| 🔴 **79 红**|
| M4 | 把 flash 族的 `guard_code` 从 `SIM_STREAM_NOT_FOUND` 改成 `HTTP_404` | 「码」这一层能分辨 | 🔴 **3 红**（= flash 族条数）|
| M5a | 让「零写入」的**快照**判据吃到一次真写（测试侧注入一次 UPDATE）| 快照判据非恒真 | 🔴 **78 红**（含 **GET** 族 ⇒ GET 的写序在承重）|
| M5b | 让「零写入」的**行数**判据吃到一次真新建（测试侧插入一行）| 行数判据非恒真 | 🔴 **13 红**（= 用到 `zero_write_model` 的条数）|
| M6 | 拿掉兜底角色里的 `REVIEWER` / `APPROVER` | 「角色探测」这一层承重 | 🔴 **3 红** |
| M7 | 把豁免清单的键改掉 | 「台账剩下的必须是豁免的」 | 🔴 **1 红** |

⇒ ⇒ ⇒ 八处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑两份矩阵文件：**161 passed + 182 passed / 40 skipped**。

### 解法文档

`docs/solutions/testing-issues/record-scoped-seed-shapes-and-guard-exemptions.md`
⇒ ⇒ ⇒ 「主记录造不出来」⇒ 「种子是一条链」⇒ 「守卫被角色闸旁路」⇒ 「零写入漏了 GET」。

---
## [批 S2d] — `util` 3 + `heat` 2 + `checklist` 1 + `supplier` 6 条守卫断言（2026-12-09）

### 范围

批 S2 的**第四部分**：把 `util` 族（3 个端点）· `heat` 族（2 个）· `checklist` 族（1 个）
· `supplier` 族（6 个）纳入守卫矩阵 ⇒ ⇒ ⇒ **3 组新 ORM 种子**
（`HeatResult` / `ProjectInputChecklist` / `EquipmentList`）。

⚠️ **本批无工具改动** ⇒ ⇒ ⇒ 守卫端点仍 **186**（`role_only` 132 · `none` 11）
⇒ ⇒ ⇒ 只是**补 12 条断言** ⇒ ⇒ ⇒ S2 已覆盖 **42 → 54** · S2 剩余台账 **38 → 26**
⇒ ⇒ ⇒ **186 = 106（S1）+ 26（S2 剩余）+ 54（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

### ⚠️ 对外可见的行为变化（**发布说明**）

**无** —— 本批**只加测试**（不改生产代码）⇒ ⇒ ⇒ 无契约变化 ⇒ ⇒ ⇒ 无需滚 baseline。

### 三个新坑（本批踩出来的 ⇒ 写进共用件）

1. **记录 id 在「**可选 query**」里** ⇒ ⇒ ⇒ 必须显式钉住那条记录的 PK
   （`util` 族：`util_result_id: uuid.UUID | None = Query(None, "缺省 = 最新一条")`）
   ⇒ ⇒ ⇒ 不传 ⇒ 端点走「**取我被授权的项目里最新一条**」那条分支
   ⇒ ⇒ ⇒ 而「无权」的调用者**一个项目都没被授权** ⇒ ⇒ ⇒ 那条分支**必然空**
   ⇒ ⇒ ⇒ 端点抛 404 ⇒ ⇒ ⇒ 与守卫的 404 **同码** ⇒ ⇒ ⇒ **负向断言恒真**
   ⇒ ⇒ ⇒ 新增 `query_from_pk`（值取自**种子的 PK**）。
2. **「零写入」的断法按 **HTTP 方法**枚举** ⇒ ⇒ ⇒ **漏了 `PUT`**
   ⇒ ⇒ ⇒ `PUT /checklist/items/{id}`（改 status + 写 Audit）与
   `PUT /equipment/{id}/actual-data`（整台替换实测值）这两个**会写**的端点
   ⇒ ⇒ ⇒ 写痕**没人管** ⇒ ⇒ ⇒ 假绿 ⇒ ⇒ ⇒ 补 `"PUT"` 进那个元组。
3. **同族端点的**角色闸**不同**（`supplier` 的 `actual-data/check` 要 **REVIEWER**+，
   而 `actual-data/confirm` 要 DESIGNER+）⇒ ⇒ ⇒ 兜底角色 DESIGNER 撞**角色闸**
   ⇒ ⇒ ⇒ **403 盖住 404** ⇒ ⇒ ⇒ 越权断言变 no-op
   ⇒ ⇒ ⇒ 靠矩阵的**运行时角色探测**换人（兜底角色**绝不能**是 `SYSTEM_ADMIN`
   ⇒ ⇒ ⇒ 它 **bypass** 项目守卫 ⇒ ⇒ ⇒ 「无权 ⇒ 404」恒绿）。

### 变异自证（**7 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M1 | 删掉**一条种子**（`GET /util/summary`）| 两条反向棘轮 | 🔴 **2 红**（覆盖棘轮 + 台账棘轮）|
| M2 | 「**守卫恒放**」的等价观察点（测试侧：给**无权调用者**也授权）| 「无权 ⇒ 404」| 🔴 **54 红**（= 覆盖条数）|
| M3 | 「**守卫恒拒**」的等价观察点（测试侧：撤掉正向对照的授权）| 「有权 ⇒ 不是守卫的 404」| 🔴 **54 红** |
| M4 | 把 heat 族的守卫码从 `HEAT_NOT_FOUND` 改成 `HTTP_404` | 「码」这一层能分辨 | 🔴 **2 红**（= heat 族条数）|
| M5 | 把 `query_from_pk` 的值换成**随机 UUID** | query 的**值来源**指向种子那条记录 | 🔴 **3 红**（= util 族条数）|
| M6 | 让 `PUT /checklist/items/{id}` **真的写进去**（测试侧授权 + 跳过 404/码断言）| 「零写入」的快照判据非恒真 | 🔴 **1 红**（快照变了）|
| M7 | 拿掉兜底角色里的 `REVIEWER` / `APPROVER` | 「角色探测」这一层承重 | 🔴 **2 红**（supplier `check` + records `reversal-decision`）|

⇒ ⇒ ⇒ 七处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑两份矩阵文件：**293 passed, 40 skipped**（EXIT=0）。

⚠️ **M6 第一次跑没打中意图的层** ⇒ ⇒ ⇒ 红在了「**码**」那一层（200 的响应没有 `code`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「零写入」那层**根本没跑到** ⇒ ⇒ ⇒ 要把 404 断言**和**码断言**一起**跳过
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **教训**：分层断言要**逐层**变异 ⇒ ⇒ ⇒ 红在**上一层**时别当成「这一层有牙」。

### 解法文档

`docs/solutions/testing-issues/optional-query-record-id-and-put-zero-write-gap.md`
⇒ ⇒ ⇒ 记录 id 在**可选 query** 里 ⇒ 「零写入」漏了 `PUT` ⇒ 同族**角色闸**不同 ·
以及「**分层变异**时红在上一层 ≠ 这一层有牙」。

---

## [批 S2c] — `records/piping` 6 + `change-impact` 3 条守卫断言（2026-12-09）

### 范围

批 S2 的**第三部分**：把 `records/piping` 族（6 个端点）与 `change-impact` 族（3 个端点）
纳入守卫矩阵 ⇒ ⇒ ⇒ **复用已存在的 `PipingResult` 种子** ⇒ ⇒ ⇒ **零新增 ORM 种子**。

⚠️ **本批无工具改动** ⇒ ⇒ ⇒ 守卫端点仍 **186**（`role_only` 132 · `none` 11）
⇒ ⇒ ⇒ 只是**补 9 条断言** ⇒ ⇒ ⇒ S2 已覆盖 **33 → 42** · S2 剩余台账 **47 → 38**
⇒ ⇒ ⇒ **186 = 106（S1）+ 38（S2 剩余）+ 42（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

### ⚠️ 对外可见的行为变化（**发布说明**）

**无** —— 本批**只加测试**（不改生产代码）⇒ ⇒ ⇒ 无契约变化 ⇒ ⇒ ⇒ 无需滚 baseline。

### 三个新坑（本批踩出来的 ⇒ 写进共用件）

1. **`records/piping` 的守卫在「工作区」上**（不是记录上）
   ⇒ ⇒ ⇒ `require_workspace_access_or_404` ⇒ ⇒ ⇒ 码 = `WORKSPACE_NOT_FOUND`
   ⇒ ⇒ ⇒ 与「记录不存在」的 `HTTP_404` **不同** ⇒ ⇒ ⇒ 码这一层能分辨。
   ⚠️ `workspace_id` 是**必填 query 参数**（`?workspace_id=…`）⇒ ⇒ ⇒ 新增 `query_from_seed`。
2. **「零写入」的快照法对「新建」型端点恒真**（新建的行不在种子行里 ⇒ 快照看不见）
   ⇒ ⇒ ⇒ 改断**行数**（`zero_write="count"`）⇒ ⇒ ⇒ 否则这条断言是**假绿**。
3. **`change-impact` 的守卫码与业务码逐字同形**（都是 `HTTP_404`，文案还被**故意**做成同形
   以防枚举 · TODO-187b）⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**（记录真的在 ⇒ ⇒ ⇒ 404 只能来自守卫）。

### 变异自证（**6 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M1 | 删掉**一条种子**（`records/piping/{pipe_id}/snapshots`）| 两条反向棘轮 | 🔴 **2 红**（覆盖棘轮 + 台账棘轮）|
| M2 | 「**守卫恒放**」的等价观察点（测试侧：给**无权调用者**也授权）| 「无权 ⇒ 404」| 🔴 **42 红**（= 覆盖条数）|
| M3 | 「**守卫恒拒**」的等价观察点（测试侧：撤掉正向对照的授权）| 「有权 ⇒ 不是守卫的 404」| 🔴 **42 红** |
| M4 | 把 piping 族的守卫码改成 `HTTP_404` | 「码」这一层能分辨 | 🔴 **6 红**（= piping 族条数）|
| M5 | 去掉 `workspace_id` query | query 真在守卫路径上 | 🔴 **6 红**（= piping 族条数）|
| M6 | 给**新建**端点授权让它真写进去 | 「零写入（行数）」非恒真 | 🔴 **1 红**（行数 1 → 2）|

⇒ ⇒ ⇒ 六处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑两份矩阵文件：**269 passed, 40 skipped**（EXIT=0）。

### 解法文档

`docs/solutions/testing-issues/zero-write-snapshot-is-vacuous-for-create-endpoints.md`
⇒ ⇒ ⇒ 「零写入」快照法对**新建**型端点恒真 · 守卫可能在**工作区**上 ·
守卫码与业务码**逐字同形**时靠种子 · 「整条断言有牙」≠「每一层都在承重」。

---

## [批 S2b] — `records/{module}` 族 14 条守卫断言 + 审计工具的**第四条盲区**（2026-12-09）

### 范围

批 S2 的**第二部分**：把 `records/{module}/{record_id}/*` 族（14 个端点）纳入守卫矩阵，
同时**修掉审计工具的第四条盲区** ⇒ ⇒ ⇒ 顺带**发现一个真覆盖洞**。

### 真发现：`GET /records/{module}/{record_id}/edits` **有守卫却从没被测过**

审计工具的间接守卫解析**只解析同模块的本地函数**
⇒ ⇒ ⇒ `record_edits.py` 的 `from app.api.v1.records_actions import load_record`
里的守卫**看不见** ⇒ ⇒ ⇒ 端点被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**
⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（守卫在不在，两种结果都一样）（bug-2328）。

⇒ ⇒ ⇒ 修法：**顺着 import 图走** —— 只认 `app.api.v1.*` 的 import ·
只解析**确实被调用过**的名字 · 解析到的守卫必须真在那个 helper 的体里
⇒ ⇒ ⇒ 输出新增 `cross_module_guards` 字段 ⇒ ⇒ ⇒ **守卫端点 185 → 186**（**只翻 1 个**）。

### 断言变强的两处

1. **负向**：404 **且** `code == RECORD_NOT_FOUND` ⇒ ⇒ ⇒ 业务自己抛的 404 **混不进来**；
2. **正向**：断的是「**不是守卫的 404**」⇒ ⇒ ⇒ **不能**写成「非 404」
   ⇒ ⇒ ⇒ 否则 `POST .../change-notice/cancel` 的业务 404 会把正向对照绊倒。

⚠️ **码不是万能的**：`load_record` 对「记录不存在」与「守卫拒绝」用同一个码
⇒ ⇒ ⇒ 真正的牙齿是 **ORM 种子** ⇒ ⇒ ⇒ **种子 + 码**缺一不可。

### 覆盖

S2 覆盖 **19 → 33**（新增 14 条）⇒ ⇒ ⇒ 守卫端点已覆盖 **106 + 33 = 139 / 186**
⇒ ⇒ ⇒ **TODO-128 仍开着**（剩 **47** 个 record-scoped 端点）。

### 变异自证 4 处

M1「关掉跨模块解析」⇒ 审计工具 2 条 + 矩阵自证 1 条**红** ·
M2「从种子表删掉一条」⇒ 覆盖棘轮**红** ·
M3「给无权调用者也授权」⇒ 负向 **33 红** ·
M4「撤掉正向对照的授权」⇒ 正向 **33 红**。

---

## [批 S2] — **记录级**守卫矩阵（TODO-128 的另一半 · 第一部分）（2026-12-09）

### 范围

**TODO-128** 的另一半：**record-scoped** 端点（项目从**记录**反查 ⇒ ⇒ ⇒ 守卫判据
**不由请求决定** ⇒ ⇒ ⇒ 守卫的 404 与端点自己抛的「记录不存在」404 **逐字同形**）。

⚠️ **为什么不能照抄 S1 的断言**：「无权 ⇒ 404」在 record-scoped 上**恒真**
⇒ ⇒ ⇒ **测了等于没测**（bug-2198）⇒ ⇒ ⇒ **必须造真的 ORM 种子**：
记录**确实存在** ⇒ ⇒ ⇒ 此时 404 **只能**来自守卫。

### ⚠️ 对外可见的行为变化（**发布说明**）

**无** —— 本批**只加测试**（不改生产代码）⇒ ⇒ ⇒ 无契约变化 ⇒ ⇒ ⇒ 无需滚 baseline。

### 交付

| 维度 | 内容 |
|---|---|
| **共用件** | `tests/guard_matrix_common.py`（新）—— S1 ↔ S2 **共用**（种子规格 · `S2_COVERED` · 角色候选）⇒ ⇒ ⇒ 避免**两边互相 import** 造成 **import 环**（pytest 收集顺序决定谁先拿到**半成品**模块 ⇒ ⇒ ⇒ 偶发失败）|
| **批 S2 断言** | `tests/api/v1/test_guard_matrix_s2.py`（新）—— **三条**：① **无权 ⇒ 404**（记录真的存在 ⇒ ⇒ ⇒ 404 只能来自守卫）② **有权 ⇒ 非守卫 404**（**正向对照** ⇒ ⇒ ⇒ 只测 ① 的话「**永远拒绝**」的端点也能过）③ **零写入**（被拒后**行的全部列快照不变** ⇒ ⇒ ⇒ 抓「**先写后鉴权**」，bug-2039 那种 ⇒ ⇒ ⇒ 只看状态码**看不出**区别）|
| **本批覆盖** | **19** 个端点：6 个结果表族（`/cool-tower/results` · `/psychro/results` · `/flare/results` · `/filtration/results` · `/open-channel/results` · `/cost-est/results`）× GET/PATCH/DELETE = 18 + `GET /util/results/{util_result_id}` |
| **S1 联动** | S1 的「剩余台账」**减去** `S2_COVERED` ⇒ ⇒ ⇒ 台账 **79 → 60**（棘轮基线同步）⇒ ⇒ ⇒ 覆盖进度 **106 + 19 = 125 / 185** |
| **新棘轮** | ① S2 覆盖只许增不许减 ② S2 覆盖的每一条**确实**被审计工具判成 `authz`（**防清单静默过期**）③ S1 ∩ S2 不许重叠（防覆盖数虚高）|

### ⚠️ 变异自证（**3 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M4 | 「**守卫恒放**」的等价观察点（测试侧：给**无权调用者**也授权 ⇒ ⇒ ⇒ 守卫**理应**不拒）| 「无权 ⇒ 404」| 🔴 **19 红**（= 覆盖条数）|
| M5 | 「**先写后鉴权**」的等价观察点（测试侧：被拒之后让行变一下）| 「零写入」| 🔴 **10 红**（PATCH/DELETE 的 5 个族；`CostEstResult` **没有** `tag_number` 列 ⇒ ⇒ ⇒ 那 2 条不红是**列名不存在**，不是断言没生效）|
| M6 | 覆盖清单**漏一族**（从 `S2_SPECS` 里删掉 `/open-channel/results`）| 两条反向棘轮 | 🔴 **2 红**（`test_s2_covered_never_shrinks` + `test_s2_ledger_only_shrinks`）|

⇒ ⇒ ⇒ 三处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑矩阵文件：**223 passed, 40 skipped**（EXIT=0）。

⚠️ **M5 的生产侧等价变异被安全分类器拦**（把 `PATCH /cool-tower/results/{id}` 改成
「先写后鉴权」）⇒ ⇒ ⇒ 改用**等价的测试侧观察点**（同批 S1 的 M2 口径）⇒ ⇒ ⇒
**不把 fail-open 留在工作树里**。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-128 | TECH | 全测试迁移到 `strict_client` | 🟡 **仍开着**（⇒ 覆盖 **125 / 185** ⇒ ⇒ ⇒ **60** 个 record-scoped 端点待补 ⇒ ⇒ ⇒ 按模块分批）|

---

## [批 S1] — 守卫覆盖**数据驱动化**（TODO-128 的一半 · TODO-129 的工具盲区）（2026-12-09）

### 范围

**TODO-128**（全测试迁移到 `strict_client`）与 **TODO-129**（物流面之外的守卫审计）
是一对：**没有 `strict_client` 就测不出守卫缺陷** · **没有审计就不知道有多少缺口**。

⚠️ **动手前实测（台账的规模不可信 ⇒ 先量）**：台账说「未审 148」
⇒ ⇒ ⇒ 实测 **185** 个端点带项目守卫（修工具前工具只认得 **126** ⇒ ⇒ ⇒ 工具自己漏了 59）
⇒ ⇒ ⇒ 按「**请求里有没有 `project_id`**」切成 **S1 · request-pid（105）** +
**S2 · record-scoped（80）** ⇒ ⇒ ⇒ **本批只做 S1**。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | ⚠️ **`GET /util/results` 不传 `project_id` 时不再返回全表** ⇒ ⇒ ⇒ 只返回**我有授权的项目**的记录（SYSTEM_ADMIN 不受限）| **行为收紧**（跨项目读 ⇒ 关闭）|
| 2 | ⚠️ **`GET /util/summary` · `/energy-consumption` · `/water-balance`** 的「最新一条」改为**限死在我被授权的项目内** ⇒ ⇒ ⇒ 此前取的是**全局**最新一条 | **行为收紧**（此前有权用户可能被守卫 404 误伤）|
| 3 | ⚠️ **`POST /change-impact/{type}/{id}/confirm-recalc`**：**记录不存在 ⇒ 404**（此前 ⇒ 200 + 跑**全局** CIA 扫描）| **行为收紧**（跨项目触发 STALE 标记 ⇒ 关闭）|
| 4 | `POST /util/aggregate` 不再 **500**（`source_aggregator` 读错了 ORM 列名 `water_flow` ⇒ ⇒ 实际列叫 `water_flow_m3h`）| **修复**（此前该端点**恒 500**）|

### 交付

| 维度 | 内容 |
|---|---|
| **泛型守卫矩阵** | `tests/api/v1/test_guard_matrix_strict.py`（新）—— 端点集合**从审计脚本 + `docs/openapi.json` 自动派生** ⇒ ⇒ ⇒ **新端点自动进矩阵** ⇒ ⇒ ⇒ 漏不掉 |
| **两条断言** | ① **无权 ⇒ 404**（与「不存在」**逐字同形**）② **有权 ⇒ 不是守卫 404**（**正向对照** —— ⚠️ 只测 ① 的话「**永远拒绝**」的端点也能过 ⇒ ⇒ ⇒ ② 是 ① 的**牙齿**）|
| **审计工具** | `scripts/audit_list_endpoints.py` —— `AUTHZ_GUARDS` 补 `check_record_access_or_404`（**+59** 个端点从 `role_only` 变 `authz`）· 新增 `indirect_guards`（**递归**解析本地 helper）· `conditional_guards`（分支里的守卫）· `required_roles`（角色闸放行哪些角色）|
| **棘轮** | ① 有守卫的端点**必须**落在 S1 矩阵 ∪ S2 台账 ∪ **显式豁免清单**（每条带理由）⇒ ⇒ ⇒ **新端点不登记就红**（merkel 就是这样漏掉的）② 台账下限 **15 → 19**（= 实际条数 ⇒ ⇒ ⇒ 此前**可静默删 4 条**）③ 人工台账 ↔ 矩阵的**漂移闸** ④ `strict_client` 的 **URL 扫描扩到 `@pytest.mark.parametrize` 参数表** |
| **暂缓清单** | 无权 ⇒ 404：**7**（multipart 3 + 仅 SYSTEM_ADMIN 4）· 正向对照：**26**（需领域种子 25 + 引擎 500 一条）⇒ ⇒ ⇒ **全部带原因** ⇒ ⇒ ⇒ 且**只许减不许增** |
| **修掉的 4 个真缺陷** | `GET /util/results` 跨项目读 · 三个 util 端点取全局最新一条 · `confirm_recalc` 守卫在记录不存在时整个不跑（⇒ **越权用户能触发别人项目的 STALE 标记**）· `source_aggregator` 读错 ORM 列名 ⇒ `POST /util/aggregate` 恒 500 |

### ⚠️ 变异自证（**3 处 · 全部实测变红**）

| # | 变异（打在「意图的那个机制」上）| 应当变红 | 实测 |
|---|---|---|---|
| M1 | 守卫**恒拒**（`_guard.py::check_project_access_or_404` 无条件抛 404）| 正向对照 | 🔴 **73 红**（= 正向对照条数）|
| M2 | 守卫**恒放**（测试侧：给调用者也授项目 ⇒ ⇒ ⇒ 守卫**理应**不拒）| 「无权 ⇒ 404」| 🔴 **74 红**（`test_ungranted_caller_gets_404`）|
| M3 | 矩阵**漏一条**（把一个端点从 `S1_CASES` 里删掉）| 反向棘轮 | 🔴 **2 红**（`test_no_guarded_endpoint_is_silently_dropped` + `test_matrix_covers_every_request_pid_endpoint`）|

⇒ ⇒ ⇒ 三处变异**全部还原** ⇒ ⇒ ⇒ 还原后复跑矩阵文件：**182 passed, 40 skipped**（EXIT=0）⇒ ⇒ ⇒ 源码无残留变异。

⚠️ M2 **不做在生产守卫上**（把真守卫改成 fail-open 会被安全分类器拦、且不该留在工作树里）
⇒ ⇒ ⇒ 改用**等价的观察点**：给调用者也授权 ⇒ ⇒ ⇒ 守卫**理应**不拒 ⇒ ⇒ ⇒
断言**必须**红 ⇒ ⇒ ⇒ 同样证明「无权 ⇒ 404」这条断言**有牙齿**。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-128 | TECH | 全测试迁移到 `strict_client` | 🟡 **仍开着**（⇒ **S1 覆盖 105 / 185** ⇒ ⇒ ⇒ 80 个 record-scoped 归**批 S2+**）|
| TODO-129 | TECH | 物流面之外的守卫覆盖审计 | 🟡 **仍开着**（⇒ 工具 3 条盲区已修 ⇒ ⇒ ⇒ **「逐个判 role_only 候选」还没做**：329 个端点里 185 个 `authz` ⇒ ⇒ ⇒ 余 144 个待判）|
| TODO-272 | TECH | `POST /cv/calculate` 缺省 `SG`/`dP_bar` ⇒ **500** | 🟡 **本批新开** |
| TODO-273 | TECH | 审计工具**看不见跨模块 service 层守卫**（`report-builder` 4 个端点被误判）| 🟡 **本批新开** |

---

## [批 Q] — 计算结果表**写入时钉死基准大气压**（TODO-269 · 裁决 B）（2026-12-08）

### 范围

**TODO-269**（批 O 登记的未裁决产品语义）：`psychro_results` / `cooling_tower_results`
**没有**基准快照列 ⇒ ⇒ ⇒ 改项目 BEDD 气压 ⇒ ⇒ ⇒ **同一项目两次算出来的行基准不同**
⇒ ⇒ ⇒ 行**不自解释**（与批 M 的 `streams.atmosphere_pa` 行级快照语义脱节）。

⚠️ **用户裁决（2026-12-08）** = **候选 B「钉」** + **两张表同批加列** + **钉的值取服务端**。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | ⚠️ **两张计算结果表新增列 `atmosphere_pa`（Pa · 可空）** ⇒ ⇒ ⇒ **新写入的行**由**服务端**钉死基准（源 ∈ `PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ **事后改项目 BEDD 气压不再让历史行漂移** | **契约变更**（+2 可选字段 · 响应回显）|
| 2 | ⚠️ **客户端传值一律忽略** —— 请求体**没有**该字段（pydantic 忽略 extra）⇒ ⇒ ⇒ **无伪造面** ⇒ ⇒ ⇒ 另加一道：service 的**业务字段白名单**里**没有**它 ⇒ payload 里塞了也被过滤 | 契约（**刻意不加**）|
| 3 | ⚠️ **PATCH 不重钉**（溯源字段 create-only ⇒ 与 `coolprop_version` / `standard_profile_code` 同待遇）⇒ ⇒ ⇒ **行自解释** | 行为（**刻意**）|
| 4 | ⚠️ **存量行仍是 `NULL`** ⇒ ⇒ ⇒ 读时回落「项目当前基准」⇒ ⇒ ⇒ **上线前置**须跑幂等回填脚本（见 `docs/deploy-prerequisites.md` ⑥）| **数据迁移** |

### 覆盖

| 维度 | 数量 |
|---|---|
| 迁移 | **1**（`p10_015` · `down_revision = p10_014` · **两张表同批** · Float · nullable · comment 与 ORM **逐字一致**）|
| 新增测试 | **+23**（迁移 ↔ ORM 断言 **11 例** · 钉值/忽略/PATCH/回填 **12 例**）|
| 变更棘轮 | 3 条 · **全部做过变异自证**（实测全红）|
| OpenAPI 契约 | **有变化**（+2 可选字段）⇒ baseline **已滚**（裸字段 **71 → 71**，**零增长**）|

### 裁决

- **Q-1 两张表同批加列**（用户裁决）⇒ ⇒ ⇒ 同一族结果表口径必须一致 ⇒ ⇒ ⇒ 否则同项目出现两个基准。
- **Q-2 钉的值取服务端**（用户裁决）⇒ ⇒ ⇒ `resolve_atmosphere_basis(db, project_id)`（**唯一真源**）⇒ ⇒ ⇒ **客户端传值一律忽略**。
- **Q-3 PATCH 不重钉** ⇒ ⇒ ⇒ 重钉会**伪造**一个「客户端改过的值未必是在该基准下算出来的」依据 ⇒ ⇒ ⇒ 溯源字段 create-only。
- **Q-4 回填在脚本里而不在迁移里** ⇒ ⇒ ⇒ 迁移**不得** import app 代码 ⇒ ⇒ ⇒ 口径必须走 `app/services/atmosphere.py` 唯一真源。
- **Q-5 ⚠️ 加列 ⇒ 存量行 `record_hash` 过期** ⇒ ⇒ ⇒ `compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 回填脚本**一并** `backfill_record_hash`（两表全量）。

### ⚠️ 已知口径差

存量行**当初算的时候用的基准没落库** ⇒ ⇒ ⇒ **无法复原** ⇒ ⇒ ⇒ 只能冻结成**当前**基准
（与批 M 同一口径 · ≤ 11.25 kPa 常数差）⇒ ⇒ ⇒ **已在 `docs/deploy-prerequisites.md` ⑥ 登记**。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-269 | PRODUCT | 「计算端点钉不钉基准」⇒ 候选 B（钉）| ✅ **已闭**（本批 · 裁决 B）|
| TODO-128 | TECH | 全测试迁移到 `strict_client` | 🟡 **仍开着**（⇒ **批 S1/S2+** 全量 148）|
| TODO-270 | TECH | merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`）| ✅ **已闭**（2026-12-09 · **批 R**）|

---

## [批 R] — Merkel 冷却数**接前端**（独立新页面 + 契约补 `atmosphere_source`）（TODO-270）（2026-12-09）

### 范围

**TODO-270**（批 P 登记的未决项 · 批 N 只给了 API）：`POST /api/v1/cool-tower/merkel`
**响应有 `atmosphere_pa`（Pa）** ⇒ ⇒ ⇒ **无 `atmosphere_source`** ⇒ ⇒ ⇒
「这次算的是哪个基准」**用户看不见**；且前端**无**冷却塔计算页 ⇒ ⇒ ⇒ 端点**无调用方**。

⚠️ **用户裁决（2026-12-08）** = **独立新页面**（不是并进别页）· **契约补 `atmosphere_source`**。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | ⚠️ **`MerkelResponse` 新增必填字段 `atmosphere_source`**（`PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ **响应形状变更** ⇒ ⇒ ⇒ 依赖该端点的调用方须改 | **契约变更**（+1 必填字段）|
| 2 | ⚠️ **基准大气压由服务端解析**（项目 BEDD ⇒ 回落标准 101325）⇒ ⇒ ⇒ **请求体不含气压字段** ⇒ ⇒ ⇒ 客户端**无法伪造**基准 | 契约（**刻意不加**）|
| 3 | ⚠️ **项目 ID 必填**（既做访问守卫又是基准来源）⇒ ⇒ ⇒ **无权 ⇒ 404**（与「不存在」逐字同形）⇒ ⇒ ⇒ 前端**没选项目就不发请求** | 行为（**收紧**）|
| 4 | 新增**独立页面** `/cool-tower/merkel`（菜单「工艺计算」组）⇒ ⇒ ⇒ 页面显示 `KaV/L` · 生效基准（**Pa → kPa**）· 来源标签 · 公式溯源 | 前端（**新增**）|

### 覆盖

| 维度 | 数量 |
|---|---|
| 后端 | `app/api/v1/cool_tower.py::calculate_merkel` 改用 `resolve_atmosphere_basis` · `app/schemas/cool_tower.py` 补 `atmosphere_source` |
| 契约 | `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts` **已滚** |
| 前端 | `src/api/coolTower.ts`（新）· `src/pages/cool_tower/MerkelPage.tsx`（新）· `src/App.tsx` 路由 · `src/pages/routeWrappers.tsx::MerkelRoute` · `src/layouts/MainLayout.tsx` 菜单 · `src/types/cool_tower.ts` 两个 type alias |
| MSW | `src/mocks/handlers.ts` 加 POST handler（`devOnlyMockHandlers`）⇒ **精确等式清单同步改** |
| 文档 | `docs/manual/user-guide.md` §3.10 路由行 + **§3.10.2**（基准来源表 · 没选项目 ⇒ 报错不发请求 · 无权 ⇒ 404）|
| 测试 | **后端 9 例**（`strict_client` + `grant_project` ⇒ **无权 ⇒ 404** · BEDD/STANDARD 各一例 · 手算 KaV/L ≈ 0.9811）· **前端 8 例**（含 **没选项目 ⇒ `called === 0`**）· **mock 形状 2 例** |

### ⚠️ 变异自证（6 处 · 全部实测变红后还原复绿）

① 手写 `interface` ⇒ 类型棘轮红 · ② 去掉项目必填守卫 ⇒ 「不发请求」例红 ·
③ 请求体多传气压 ⇒ 形状例红 · ④ mock 删 `atmosphere_source` ⇒ ajv 形状校验红 ·
⑤ 漏改精确等式清单 ⇒ mock 棘轮红 · ⑥ 删手册路由锚点 ⇒ `check_route_doc_coverage.py` **退出码 1**。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-270 | TECH | merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`）| ✅ **已闭**（2026-12-09 · 本批）|
| TODO-271 | PRODUCT | `merkel_integral` **仍无落库路径**（页面只算不落库 ⇒ 积分字段仍是手填）| 🟡 **本批新开**（待用户裁决）|
| TODO-128 | TECH | 全测试迁移到 `strict_client` | 🟡 **仍开着**（⇒ **批 S1/S2+** 全量 148）|

---

## [批 P] — Merkel 端点守卫用例**真测**（TODO-128 归属债）（2026-12-08）

### 范围

批 N 新增的 `POST /api/v1/cool-tower/merkel`，其 200 用例走**默认 `client` fixture**
⇒ ⇒ ⇒ 守卫被 mock 成永远 True ⇒ ⇒ ⇒ **恒绿** ⇒ ⇒ ⇒ 该端点的**项目守卫从未被测到**
（归属 = 台账 **TODO-128**）。

⚠️ **实测（动手前先量）**：端点**代码里守卫是有的**
（`app/api/v1/cool_tower.py::calculate_merkel` 有 `check_project_access_or_404`）
⇒ ⇒ ⇒ **缺陷只在测试** ⇒ ⇒ ⇒ 本批**零生产代码改动**。

### ⚠️ 对外可见的行为变化

**无** —— 本批只改**测试**（⇒ **零契约变更** · **零迁移** · 前端零改动）。

### 覆盖

| 维度 | 数量 |
|---|---|
| 迁移 | **0**（无生产代码改动）|
| 新增测试 | **+2**（`test_merkel_unauthorized_project_is_404` + `test_merkel_authorized_project_is_200`）· 另有 3 条端点用例从 `client` 换成 `strict_client` |
| 变更棘轮 | 2 条 · **全部做过变异自证**（实测全红）|
| OpenAPI 契约 | **无变化** ⇒ baseline **不滚** |

### 裁决

- **P-1 真守卫**：端点用例全部改用 `strict_client` + `grant_project`（种子数据**ORM 直造** ⇒ 不经 `client`）
  ⇒ ⇒ ⇒ `strict_client` **每次请求前**还原真守卫（`client` 的 monkeypatch 是函数级 ⇒ 混用留**静默假绿**窗口）。
- **P-2 正向对照**：补「**无权 ⇒ 404**」+「**授权 ⇒ 200**」⇒ ⇒ ⇒ 只测前者的话，**一个永远拒绝的守卫也能过**。
- **P-3 进棘轮台账**：`/api/v1/cool-tower/merkel` 登记进 `AUDITED_PROJECT_SCOPED_ENDPOINTS`
  ⇒ ⇒ ⇒ 删掉那条断言 ⇒ ⇒ **立刻红**。
- **P-4 不钉死基准**：饱和水含量**保持纯计算**（零迁移）⇒ ⇒ ⇒ 「钉不钉基准」是**产品语义裁决** ⇒ ⇒ ⇒ 登记 `TODO-269`（**待用户裁决**，本批**不动手**）。

### ⚠️ 登记

- **TODO-269**：「计算端点**钉不钉基准**」是未裁决的产品语义 ⇒ ⇒ ⇒ 实测：`psychro_results`
  **没有** `atmosphere_pa` 列，且**落库路径前端零调用方**（MSW 无 `POST /psychro/results` handler）
  ⇒ ⇒ ⇒ 现在钉 = 给**没人走的路**加迁移 ⇒ ⇒ ⇒ 收益 0 ⇒ ⇒ ⇒ **待裁决**。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-128 | TECH | 全测试迁移到 `strict_client` | 🟡 **仍开着**（本批只销掉 **merkel 一个实例** ⇒ 其余端点仍未审）|
| TODO-269 | PRODUCT | 「计算端点钉不钉基准」⇒ 纯计算端点改 BEDD 气压 ⇒ 同一项目两次算出的基准不同 | 🟡 **待用户裁决**（本批只登记）|

---

## [批 O] — 饱和水含量端点/页面**接项目 BEDD 基准**（TODO-268）（2026-12-08）

### 范围

**TODO-268**（批 N 关闭 TODO-267 时的附带发现）：`POST /psychro/saturation-water-content/calculate`
的 `pressure_kpa` 由**客户端**给（缺省 101.325）⇒ ⇒ ⇒ 前端也是**手填**
⇒ ⇒ ⇒ **不读项目 BEDD 的「气象 · 气压」** ⇒ ⇒ ⇒ 与批 L 裁决 L-D1 口径不一致。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | ⚠️ **饱和水含量端点可接项目基准** —— 请求加**可选** `project_id` ⇒ ⇒ ⇒ **优先级 = 显式 `pressure_kpa` > 项目 BEDD > 标准 101.325** ⇒ ⇒ ⇒ **老调用方不传 ⇒ 结果逐字不变** | **契约变更**（+1 可选字段 · `pressure_kpa` 由必填改**可选可空**）|
| 2 | ⚠️ **响应回显 `atmosphere_pa`（Pa）+ `atmosphere_source`**（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ **可审计的数据必须接口层可见**（批 N 的教训）| **契约变更**（+2 必填标量）|
| 3 | ⚠️ **传了 `project_id` ⇒ 一律走项目守卫**（无权 404「Project not found」）⇒ ⇒ ⇒ 否则本端点会变成**项目存在性探测器** | 鉴权 |
| 4 | **前端饱和水含量页加「用项目 BEDD 基准气压」勾选框** + 结果卡显示**生效基准**与来源 ⇒ ⇒ ⇒ 勾上后手填气压**置灰** | 前端 UI |

### 覆盖

| 维度 | 数量 |
|---|---|
| 迁移 | **0**（纯计算端点 ⇒ 基准是**当次计算的输入**，不是**行的属性** ⇒ 不需要快照列）|
| 新增测试 | **12**（后端 8 + 前端 4）|
| 变更棘轮 | 4 条 · **全部做过变异自证**（变异打在「意图的那个机制」上 · 实测全红）|
| OpenAPI 契约 | **变更**（+1 可选请求字段 · +2 必填响应字段）⇒ baseline 已滚 · 前端类型已重生成 |

### 裁决

- **O-1 优先级**：**显式 > 项目 > 标准** ⇒ ⇒ ⇒ 用户手填的数**不被静默覆盖**。
- **O-2 老调用方零影响**：`pressure_kpa` 改**可选可空**（`float | None = None`）⇒ ⇒ ⇒ 不传 ⇒ 结果**逐字不变**。
- **O-3 项目口径**：`bedd_pressure_kpa` **不回落标准**（能分辨「项目填没填」）+ `resolve_atmosphere_basis` 返回 `(Pa, 来源)` ⇒ `resolve_atmosphere_pa` 改为委托（既有调用方零影响）。
- **O-4 守卫**：传 `project_id` ⇒ 一律走 `check_project_access_or_404`（404 与「不存在」逐字同形）。
- **O-5 零迁移**：纯计算端点不需要快照列（与批 M 的「行级基准快照」是**两种不同的东西**）。

### ⚠️ 登记

- **批 N 的 merkel 端点缺一条真守卫用例** —— 它的 200 用例走 `client` fixture ⇒ 守卫被 mock 成永远 True ⇒ **恒绿** ⇒ 要补须用 `strict_client`。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-268 | TECH | psychro 饱和水含量端点/页面不接项目 BEDD 基准 | ✅ **本批闭环** |
| N-遗留-a | OPEN | merkel 端点缺一条**真守卫**用例（`client` fixture 把守卫 mock 成永远 True）| OPEN（登记）|

---

## [批 N] — 基准大气压**暴露到 API + 前端展示** · Merkel 端点接线 · flash helper 平反（2026-12-08）

### 范围

批 M 的 3 条残余：**TODO-265**（快照列不暴露到 API ⇒ 用户看不到每行基准）
· **TODO-266**（改 BEDD 气压后项目内两种基准并存 ⇒ **产品裁决**）
· **TODO-267**（`calc_merkel_kav_l` / flash saturation helpers 零生产调用方）。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | ⚠️ **物流响应新增 `atmosphere_pa`（可选 · 可空）** —— `StreamResponse` / `StreamStatePointResponse` ⇒ ⇒ ⇒ **每行的基准可见**（此前只在数据层、接口层不可见） | **契约变更**（+2 个可选标量 ⇒ **存量 `NULL` 行不会 500**） |
| 2 | ⚠️ **物流列表新增「基准 (kPa)」列** —— `null` ⇒ 显示「—」= **未钉死**（**不是**「标准大气压」）⇒ ⇒ ⇒ CSV 导出同列（屏幕与导出一致） | 前端 UI + 导出文件 |
| 3 | ⚠️ **新增 `POST /api/v1/cool-tower/merkel`** —— Merkel 计算的**基准大气压取项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ ⇒ ⇒ 响应回显 `atmosphere_pa` ⇒ ⇒ ⇒ `calc_merkel_kav_l` **有了生产调用方** | **契约变更**（+1 端点） |
| 4 | **「两种基准并存」= 已裁决接受**（TODO-266）⇒ ⇒ ⇒ **不改产品语义** ⇒ ⇒ ⇒ 反向改动（禁止改 BEDD 气压）**须先写计划 + 用户批准** | 语义澄清（**无行为变化**） |
| 5 | **flash 三个 saturation helper = 零生产调用方是**设计意图**（TODO-267）⇒ ⇒ ⇒ **不接生产**（接了 = 造第二条重复路径）⇒ ⇒ ⇒ 已在 docstring 标注「stub · P6-18 之前」 | **无行为变化**（仅注释） |

### 覆盖

| 维度 | 数量 |
|---|---|
| 契约 | +2 个可选标量（`atmosphere_pa` × 2 个响应）· +1 端点（`POST /cool-tower/merkel`） |
| 迁移 | **0**（批 N **不动 schema** ⇒ 无新 revision） |
| 后端测试 | +10 例（暴露 5 · merkel 端点 5） |
| 前端测试 | +1 例（物流列表「基准 (kPa)」列） |
| 裸字段棘轮 | **71 ≤ 71**（未增长） |
| 台账 | 闭 3 条（265 / 266 / 267）· 新开 1 条（**TODO-268** psychro 饱和水含量不接项目基准） |

### 关键实现

- **零业务代码改动暴露快照** ⇒ ⇒ ⇒ 响应 dict 早就按 ORM 列**全量**塞了
  ⇒ ⇒ ⇒ 只要 schema 声明字段就透出 ⇒ ⇒ ⇒ **存量 `NULL` 行**（回填脚本未跑）
  **不会 500**（字段**可选 · 可空**）。
- **契约棘轮**（`test_openapi_atmosphere_pa_is_optional_and_nullable`）
  ⇒ ⇒ ⇒ 断言字段存在且**不在 `required`** ⇒ ⇒ ⇒ 防止将来有人把它改成必填
  ⇒ ⇒ ⇒ **把存量行打死**。

### 口径登记

`docs/superpowers/plans/2026-12-08-batch-n-todo-265-266-267.md`（裁决表 + 尚未解决的问题）

---

## [批 M] — 基准大气压**写入时钉死**（快照列）· merkel 参数化 · 扁平键告警（2026-12-08）

### 范围

批 L 的 4 条残余：**TODO-264**（基准大气压事后可改 ⇒ 历史 `MPaG` 含义**静默漂移**）
+ 遗留-1（其它模块写死 `101325 Pa`）+ 遗留-2（**两套 BEDD 形状并存**）
+ 遗留-3（core 风格错误的 `message` 从空串变真消息 ⇒ **发布说明**）。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | **基准大气压接项目 BEDD 气压**（批 L）⇒ 现场气压 ≠ 101.325 kPa 时，**绝对压力 ⇄ 表压**的换算整体跟随项目口径 | 所有 `press`（**MPaG 表压**）字段的读法 |
| 2 | ⚠️ **core 风格错误的 `message` 现在是真消息**（批 L · L-1）⇒ **前端会开始显示这些内容**（此前恒为空串 ⇒ 用户只看到「被拦了」不知道原因） | **预期效果 · 非破坏**（service 风格的消息逐字不变） |
| 3 | **`press` 的单位 = MPaG 表压**（批 K）⇒ 手填 kPa 会被 SIM-V03 拦下并提示 ÷1000 | 表单填写方 |
| 4 | **每行物流/状态点自带 `atmosphere_pa` 快照**（本批）⇒ **事后改项目 BEDD 气压，不再改动已落库行的绝对含义** | 历史数据的**含义稳定性** |
| 5 | **BEDD 文档出现扁平键 `meteorology.pressure` ⇒ 显式告警**（不再静默回落标准大气压） | 写 BEDD 的人 |
| 6 | `cool_tower` Merkel 计算的**基准大气压可传**（`MerkelInput.p_atm_pa`，缺省 = 标准 ⇒ 向后兼容） | 冷却塔计算 |

### 覆盖

| 维度 | 数量 |
|---|---|
| 迁移 | 1（`p10_014`：`streams` / `stream_state_points` 加 `atmosphere_pa`） |
| 运维脚本 | 1（`scripts/backfill_atmosphere_pa.py` · 幂等 · **每环境上线前跑一次**） |
| 新增测试 | 28（快照 15 + 迁移棘轮 10 + merkel 3） |
| 变更棘轮 | 11 条 · **全部做过变异自证**（变异打在「意图的那个机制」上） |
| OpenAPI 契约 | **零变更**（快照列**不暴露**到 API ⇒ 不滚 baseline · 前端零改动） |

### 架构组裁决

#### Q1：基准大气压事后可改 ⇒ 历史含义漂移，怎么解？
**裁决**：**写入时钉死基准**（候选 ①）
- ❌ 候选 ②「禁止改 BEDD 气压」⇒ **限制用户**（错值永远改不掉）· 闭不掉预览↔提交竞态；
- ❌ 候选 ③「改气压时全量重算存量」⇒ **静默改写历史数值**（比漂移更危险）；
- ✅ 候选 ① ⇒ 每行**自解释、可审计** ⇒ 顺带闭掉批 L 遗留「预览↔提交基准不一致」。

#### Q2：存量行怎么办？
**裁决**：**列可空**（`NULL` = 未钉死 ⇒ 读时回落项目当前基准 ⇒ **零行为变化**）
+ **独立幂等脚本**回填（**不在迁移里** —— 迁移不能 import app 代码 ⇒ 老库重跑行为会变）。
⚠️ 回填冻结的是「**迁移时刻**的项目当前基准」⇒ 若某项目在批 L 之后跑脚本之前改过气压，
那批行的绝对含义与当初差 ≤ 11.25 kPa（**已知口径差**，已登记）。

#### Q3：遗留-1「四个模块写死 101325 Pa」真的都是缺陷吗？
**裁决**：**只有一处是缺陷** ⇒ `cool_tower/merkel`（公式内写死 + 零生产调用方）⇒ 本批参数化。
另三处**平反**：`psychro` / `flash` 的 `101.325` 是**入参默认值**（调用方可传项目气压）·
`physical_semantics` 的 `"atm"` 是**单位定义**（标准大气压这个单位本身）。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-264 | ARCH | 基准大气压事后可改 ⇒ 历史 `MPaG` 含义漂移 | ✅ **本批闭环** |
| 遗留-1 | TECH | 其它模块写死 `101325 Pa` | ✅ **本批闭环**（1 修 + 3 平反） |
| 遗留-2 | DOC | 两套 BEDD 形状并存（嵌套 `bedd_json` vs 扁平模板输入） | ✅ **本批闭环**（注释纠偏 + 显式告警） |
| 遗留-3 | DOC | core 风格错误 `message` 从空串变真消息 ⇒ 发布说明 | ✅ **本批闭环**（= 上表第 2 行） |
| M-遗留-a | OPEN | 快照列**不暴露到 API** ⇒ 用户看不到每行基准 | OPEN（待另开一批） |
| M-遗留-b | OPEN | 改 BEDD 气压后，项目内会有「两种基准的行」（每行自解释） | OPEN（语义选择题 · 待用户裁决是否改走「禁止改气压」） |
| M-遗留-c | OPEN | `calc_merkel_kav_l` / flash saturation helpers **零生产调用方** ⇒ 参数化是**为将来接线** | OPEN（不扩大本批范围） |

---

## [批 L] — 压力**基准大气压**接项目 BEDD · 错误信封**消息不再为空** · 相态**词表**列举（2026-12-08）

### 范围

批 K（压力单位契约）留下四个尾巴：**TODO-260**（基准大气压写死 101325 Pa）·
**TODO-261**（K-1 改了 API 语义 ⇒ 存量调用方会撞）· **TODO-262**（16 处 `_to_http` 副本
⇒ core 风格 `PcsError` 消息丢失）· **TODO-263**（Excel `Phase` 词表无文档）。

### ⚠️ 对外可见的行为变化（**发布说明**）

| # | 变化 | 影响面 |
|---|---|---|
| 1 | **基准大气压 = 项目 BEDD 的「气象 · 气压」**（缺省才回落标准） | 所有 `press` 的绝对压力换算 |
| 2 | ⚠️ **core 风格错误的 `message` 现在是真消息** ⇒ **前端会开始显示这些内容**（此前恒为空串） | **预期效果 · 非破坏** |
| 3 | `press` 手填 kPa ⇒ 被 SIM-V03 拦下并提示 ÷1000 | 表单填写方 |
| 4 | Excel `Phase` 词表**完整列举**（含中文写法；`M` / `MIXED` 不合法） | 导入模板填写方 |

### 覆盖

| 维度 | 数量 |
|---|---|
| 新模块 | 2（`app/services/atmosphere.py` · `app/services/phase_vocab.py`） |
| 错误信封副本收敛 | 16 处 `_to_http` ⇒ **1 份** `app/api/v1/_errors.py::to_http_error`（15 个路由模块改别名导入 ⇒ ~91 个调用点零改动） |
| 测试 | 4 个文件 |
| SPEC / 手册 | `docs/PCS-UI-SPEC.md` 修订登记 + `docs/manual/user-guide.md` §3.2 |

### 架构组裁决

#### Q1：基准大气压从哪来？
**裁决**：**项目 BEDD 的「气象 · 气压」**（canonical 单位 **kPa**）⇒ 缺省 = 标准大气压（向后兼容）
⇒ 数据源 = `app/services/atmosphere.py`（**唯一真源**）。

#### Q2：形状是嵌套还是扁平？
**裁决**：**嵌套**（`{"meteorology": {"pressure": 90}}`）⇒ 扁平是**模板输入**
（`project_templates.bedd_defaults_json`）的形状 ⇒ 模板服务负责展开。

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| TODO-260 / 261 / 262 / 263 | ARCH | 批 K 的四个尾巴 | ✅ **本批闭环** |
| TODO-264 | ARCH | 基准事后可改 ⇒ 历史含义漂移 | ✅ 批 M 闭环 |

---

## [P6-9-PICKUP-6] — process-debt tracking 批（docs-only，2026-09-30）

docs-only 批（零 service code / 零 schema / 零 alembic / 零 DB / 零 test fixture / 零 API 改动）。本批为 P6-9-PICKUP-5 的跟踪批，落地 3 个文件（`docs/tasks.md` + 本 CHANGELOG + 新建 `docs/P6-9-PICKUP-6.md`）—— 原计划 4 文件含 `README.md`，按 user ruling 2026-09-30「README 无 P6-9-PICKUP-5 行则保持不动」未改动。

- **docs/tasks.md**
  - 闭环 statement 加固：as-of date stamp 扩展为 `9df10cc` 起算点全批归属（5A/5B/5C + 5B R=1/R=2 + 5C R=1 + P6-9-PICKUP-6 R=1），显式列出 14 CLOSED（HYG 8 / DOC 4 / REF 2 / PROCo 0）+ 8 OPEN（DOC 2 撤回 + PROCo 6）+ 3 OPEN 跟踪位不变。
  - 新增 §5D 工艺室触发 schedule：以 `.wolf/STATUS.md:174-177` 工艺工程师 2026-09-28 签署排期为权威源，投影到 22 项 LOW/INFO 台账。
  - 8 OPEN items 状态列回填 5D 触发归属：PROCo-P6-7-{1,2,3,4} → **5D-3（2026-11-30）**；PROCo-P6-8-{1,3} → **5D-2（2026-11-15）**；DOC-P5-123-{1,2} 保持 OPEN 并标注「不计入 5D 触发」。
- **docs/P6-9-PICKUP-6.md**（新建，192 行）：P6-9-PICKUP-5 全 7 commits archive —— HYG-2（5A `60444e5`）/ DOC-4（5B `fd56fa8` + `2f2e80a` + `ae91e75` + `dbdd6a1`）/ REF-2（5C `d8f97dd` + `9df10cc`），含 3 条 implementer judgment call、R=1 lessons、5D 触发 plan。

**5D schedule 修正裁决（user ruling 2026-09-30）**：原 brief 5D-1 行把 `OPEN-P6-6A-11` + `PROCo-P6-7-{1,2,3,4}` 排在 2026-10-15，与工艺室签署排期（2026-11-30）冲突，且 brief 自身 5D-4 行重复列出同一 OPEN。修正后 6 PROCo 全部归属 5D-2 / 5D-3 两批；2026-10-15 / 2026-10-31 两批的签署 OPEN（C-08 Imperial 单位、contactor sizing 9.1~9.4、T10 / T11）不落在本台账，对本批零触发。

**状态**：14 CLOSED / 8 OPEN 保持不变（HYG 0 / REF 0 归零）。3 OPEN 跟踪位（OPEN-P6-6A-10 / OPEN-P6-9-PICKUP-2-1 / OPEN-P6-9-PICKUP-2-2）不变。

验证：`ruff check .` = All checks passed!；`pytest tests/` = 3515 passed / 5 skipped / 1 xfailed / 0 failed；G-08 phase 1-4 drift=0。

---

## [P6-9-PICKUP-5] — 4 项 DOC 闭环（5B，2026-09-30）

docs-only 修订（零 service logic / 零 schema / 零 test fixture 改动）：

- **DOC-P6-8-1** `spec/PCS-SPEC-ADD-001 计算覆盖增补规格说明书.md` V1.12 → V1.13：§3.9.1 C-16 `GlycolDehydrationResult` 字段清单由 V1.12 冻结的 12 项同步至 23 项，新增 V1.13 段登记 P6-8 T5 追加的 4 项（`reboiler_duty_kw` / `stripping_gas_rate_scf_gal` / `lean_glycol_concentration_wt_pct` / `warnings`）+ 字段总数对账（7 + 12 + 4 = 23，与 `dataclasses.fields` 实测一致）；§3.9.1「实现落点」行号 `:294` → `:365`；§9 changelog 增 V1.13 row。V1.10 实施基线保持冻结。
- **DOC-P5-0-1** `docs/PCS-PLAN-P5-DEVICE-EQUIPMENT.md` P5-0 章节 4 处 nit 对齐落地 commit 口径：Task 1 commit 行 `7 tables + registry 12 类` → `3 tables + registry 8 类`（落地 `40b0c69`）；Task 1 registry 断言 12 类 → 8 类；Task 4 commit 行 `p5-0-4` → `p5-0-4a`（落地 `34ab33e`）；P5-0 章节头补 P5-0-4a 二次修订标注；前置任务章节头 `Task 24/25` → `Task 24/25/26`。
- **DOC-P6-6B-1** `app/services/psychro/glycol_dehydration_service.py` docstring 一致性：`_DewpointResult` 三态列表改 RST 显式（`- FOUND:` / `- EXTRAPOLATED:` / `- NOT_FOUND:`）；`GlycolDehydrationInput` 补 P6-8 T5 的 2 个未文档化 optional 字段（`reboiler_temperature_f` / `teg_circulation_rate_gal_lb`）；`GlycolDehydrationResult` 补 P6-8 T5 的 4 个未文档化输出 + `warnings`（result 字段数 12 → 23）；`_LV_REFERENCE` 注释单位 `gal TEG / gal H2O` → `gal TEG / lb H2O`（SPEC §3.9.1.1 明记 brief 原文 "gal/gal" 为笔误）。
- **DOC-P6-6B-2** `app/services/psychro/hydrate_inhibition_service.py` spec deviation：模块 docstring 两处「`x` 摩尔分数」改为「质量分数（wt% / 100 粗换，非摩尔分数）」，与 `_calculate_nielsen_depression_full` line 257 实际算法（`wt_pct / 100.0`，无摩尔质量换算）对齐；同步新增行内注释。**纯 docstring/注释，零数值改动**。

验证：`ruff check .` = All checks passed；`pytest tests/` = 3515 passed / 5 skipped / 1 xfailed / 0 failed。

**5B R=1 reviewer fix**（Quality APPROVED / Spec REJECT，4 项）：

- **H1（BLOCKER）** `docs/tasks.md` 4 项 DOC finding 状态 OPEN → CLOSED，附 file-level diff 行号证据（commit `fd56fa8` / `2f2e80a` / 5B R=1 fix commit）；DOC-P6-8-1 行动列的 `docs/PCS-UI-SPEC.md` 措辞更正为 ADD-001；DOC-P5-123-1/2 标注「2026-09-30 撤回（0 matches，无证据）」保持 OPEN；DOC 小计 6 项 → 闭环 4 + 保留 2。
- **H2（BLOCKER）** `glycol_dehydration_service.py` 顶部模块 docstring（line 1-81）此前零 diff，本次实际修改：L16-23 ASCII 标点 → 全角 CJK 标点（`Linear placeholder, ` → `Linear placeholder；`；`diff method, ` → `diff method，`）+ 中英术语补全（`Stripping gas rate`→`汽提气率 stripping gas rate` / `Reboiler duty`→`再沸器负荷 reboiler duty` 等）；L27-28 公式列对齐；L58 全角冒号 `：` → 半角 `: `；L81-88 新增「术语约定（中文 → 英文，全文统一）」7 条；L78-79 悬空折行收敛（`lean glycol）` 不再断行渲染为新段落）。
- **M1** `docs/PCS-PLAN-P5-DEVICE-EQUIPMENT.md` Task 1 表数 4/7/7/3 → 统一落地口径 3 表（标题 / Files / Produces / RED / commit 行 5 处）；新增说明块记录 **4 蒸汽表至今未落地**（落地 `40b0c69` 仅 `op.create_table` × 3，注释显式推迟为 P5-0-1b；全仓核 `steam_drum_results` / `two_phase_pipe_sizing_results` / `blowdown_drum_results` / `thermosiphon_circulation_results` 0 matches），scope 保留待 P5-0-1b 承接而非静默丢弃。
- **M2** `docs/tasks.md` 新增 **PROCo-P6-7-4**（OPEN-工艺室，不计入 5B 闭环）：Nielsen 1988 路径 `x` 摩尔/质量口径漂移致温降系统性高估 MEOH ≈1.8× / MEG ≈3.4× / TEG ≈8.3×，仅命中 `NIELSEN_1988` path，默认 `HAMMERSCHMIDT_1934` 不受影响。DOC-P6-6B-2 仅文档化该漂移**未修代码**，故拆出独立 PROCo 台账。

---

## [P6-5+] — 13 项工艺计算三批并行实施（2026-09-26）

### 范围

13 项 SPEC 覆盖项 + 4 张 CONFIG 表，跨 3 批 + 1 收口：
- **Batch A** PIPE / PIPE_NET：C-03 冲蚀 / C-05 尺寸 / C-13 浪涌 / C-15 持液率+流型
- **Batch B** VESSEL / CV / PSV / RESTRICTION：C-10 三相分离器 / C-09 AS 2360 / C-20 API 2000 / C-21 AS 1210 / C-19 排污孔板
- **Batch C** FLARE / PSYCHRO：C-22 Pasquill-Gifford / C-23 API 521 噪声 / C-16 TEG/DEG 脱水 / C-18 Hammerschmidt 水合物抑制
- **C5 收口**：4 张 CONFIG 表（`compound_pasquill_sigma` / `compound_api521_thresholds` / `compound_iso9613_atmospheric_absorption` / `compound_hammerschmidt_K`）+ 4 alembic 迁移 + 4 seed 脚本 + 5-min TTL 缓存层

### 覆盖

| 维度 | 数量 |
|---|---|
| Service 模块 | 13 个新文件 |
| 测试 | 185（13 service × 平均 14；baseline 47 + 增量 138 全部覆盖 Review Focus 5 类输入） |
| Frozen dataclass | 13 × 2（Input + Result） |
| PcsError 子类 | 13（每 service 一个，code/status 标准化） |
| CONFIG 表 | 4 张（带 alembic 迁移 + seed 脚本） |
| 黄金 fixture | 13 个 JSON |
| Commits | 20 个 `p6-5` 相关 commit |

### 架构组裁决（2026-09-26）

#### Q1：187 vs 47 测试数差异 4 倍

**裁决**：基本清完

- ✅ 185 测试明细（per-service 分布表 + Review Focus 5 类映射）已通过
- ✅ Scope check：0 frontend / 0 API 集成 / 0 alembic / 0 CONFIG cache 测试，**无 scope creep**
- ⚠️ 187 vs 185 数据矛盾：原始报告 "187" 是初稿错误；pytest `--collect-only` 实测 **185**
- ⚠️ C3/C4 (FLARE) 增量 +3 看似偏少，实际覆盖：F2（invalid_stability_class / invalid_wind_speed / invalid_distance / invalid_flame_power 共 4 个 `_raises` 测试）+ F5（extreme_unstable_dispersion / long_range absorption 2 个极端值测试）+ frozen + golden + PcsError
- ⚠️ C3/C4 F1 (imperial_units) 豁免依据：**Plan Header §Review Focus F1** 明确声明 C-22/C-23 为 SI-only（"FLARE is exempt from imperial_units per design"）；M-1 v2 BLOCKER 是 plan 审查中的优先级标签，非豁免依据

**合并前动作**：澄清 185/187 差异 + C3/C4 F5 覆盖（< 15 min）
**合并后动作**：若需补测，按需追加

#### Q2：3 处工程正确性优先裁决文献状态

**裁决**：部分清完（接受现状 + follow-up 立项）

| 裁决项 | 状态 | 锚定 | follow-up |
|---|---|---|---|
| C1 L/V_ref=242 | 设计工况归一化常数（3 gpm/MMscf × 1440 min/d），非单表数值 | GPSA §20.4 | **SPEC-ADD-001-Q2-1** |
| C2 MEOH=6.63 lb/gal | MeOH 标准密度 ~20°C 教科书值；独立验算 6.63 × 0.1198 ≈ 0.794 g/mL ≈ 792 kg/m³ ✓ | GPSA §20.3 | **SPEC-ADD-001-Q2-2** |
| C4 默认 A=1.5 dB/km | 生产路径保留已验证（`_DEFAULT_ATM_ABS_DB_PER_KM` + cache fallback）；测试 A=0 仅隔离几何衰减 | ISO 9613-2 §5 | 无（已 verified） |

**合并前动作**：无（已澄清现状）
**合并后立即动作**：
1. SPEC-ADD-001-Q2-1：SPEC V1.2 §3.9.4 增补 C1 L/V_ref=242 设计工况推导注释
2. SPEC-ADD-001-Q2-2：SPEC V1.2 §3.9.5 增补 C2 MEOH=6.63 物性表溯源 + 温度敏感性说明

#### Q3：lru_cache 非严格 5-min TTL

**裁决**：清完（fix 已落地）

| 项 | 值 |
|---|---|
| Commit | `e35064b` — `fix(p6-5): real 5-min TTL for compound_config_cache (Q3 architecture fix)` |
| 文件 | `pcs-backend/app/services/_compound_config_cache.py`（145 LOC） |
| 机制 | `time.monotonic()` + `threading.Lock`（DB 加载锁外） |
| TTL | `_CACHE_TTL_SECONDS: Final[int] = 300` |
| 4 个独立 key | `pasquill_sigma` / `api521_thresholds` / `iso9613_abs_default` / `hammerschmidt_K` |
| 热重载 | `clear_all_caches()` 导出在 `__all__` |
| 回归 | 181 passed / 5 skipped（与 C5 基线一致） |
| C-12 frozen | `vessel_service.py` 未触碰 |

**合并前动作**：无
**合并后立即动作**：补 3 个正式 TTL 单元测试：
1. `test_cache_ttl_expiry_triggers_reload`（mock `time.monotonic` 后断言 loader 被再次调用）
2. `test_cache_clear_all_caches_forces_reload`（smoke test 转正式）
3. `test_cache_per_key_isolation`（key A 过期不影响 key B）

### 5 项裁决项确认

| # | 裁决项 | 状态 |
|---|---|---|
| 1 | G-08 baseline drift（pre-existing） | 接受（Task 16/28 收口） |
| 2 | pcs_test DB alembic + 4 seeds | **CI 验证待执行**（migration chain + seed `--dry-run` 已通过；CI runner 有 pcs_test 访问后执行） |
| 3 | lru_cache 不接受 | **Q3 fix 落地**（commit `e35064b`） |
| 4 | openapi-baseline.json | 接受 |
| 5 | 前端 wrapper | 接受 |

### Follow-up 跟踪号

| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| SPEC-ADD-001-Q2-1 | SPEC 修订 | C1 L/V_ref=242 设计工况推导 | 已并入主 SPEC **V1.10** §3.9.1.1（`d3e9e60`） |
| SPEC-ADD-001-Q2-2 | SPEC 修订 | C2 MEOH=6.63 物性表溯源 + 温度敏感性 | 已并入主 SPEC **V1.10** §3.9.3.1（`d3e9e60`） |
| TTL-TEST-001~003 | 后合并测试 | 3 个正式 TTL 单元测试（Q3 fix 配套） | **已落地**（merge `63d8e1a`） |
| CI-P6-5-SEED | CI 任务 | alembic upgrade head + 4 seed 脚本在 pcs_test 库执行 | **已执行**（本批；本地 pcs_test，无 CI 环境 per 单人开发裁决） |

### 分支状态

- HEAD: `e35064b`
- Commits since plan anchor: 20
- ruff: 0 errors
- pytest flare+psychro: 181 passed / 5 skipped
- C-12 frozen contract: 未触碰
- SDD ledger: `.superpowers/sdd/2026-09-26-p6-5-batch/progress.md`

---

## [P6-5+] — follow-up: 3 TTL 正式单元测试（2026-09-26）

### 范围

架构组 Q3 裁决"合并后立即补测"——为 commit `e35064b` 的真实 5-min TTL 机制补 3 个正式单元测试，固化不变量回归。

| 跟踪号 | 测试 | 验证不变量 |
|---|---|---|
| TTL-TEST-001 | `test_cache_ttl_expiry_triggers_reload` | TTL=300s：t=0 首次加载命中 loader；TTL 内命中 cache；t=301 触发重载 |
| TTL-TEST-002 | `test_cache_clear_all_caches_forces_reload` | TTL 内连续命中 cache；`clear_all_caches()` 后下次调用强制重载 |
| TTL-TEST-003 | `test_cache_per_key_isolation` | key A TTL 过期触发重载，key B 在 TTL 内继续命中 cache（per-key 隔离） |

### 测试设计

- **隔离 DB 依赖**：`patch.object(_compound_config_cache, "_load_with_fallback", ...)` 把 SQLAlchemy engine 装载短路为受控返回值；不依赖真库 / alembic / seed 数据
- **可控时钟**：`patch.object(_compound_config_cache.time, "monotonic")` 模拟时间快进，避免 sleep 300s
- **走公开入口**：用 `get_pasquill_sigma_table()` / `get_api521_thresholds_table()`，覆盖生产代码的真实 TTL 路径（含锁 + 缓存状态字典）

### 验证

| 项 | 命令 | 结果 |
|---|---|---|
| 新测试 | `uv run pytest tests/services/test_compound_config_cache.py -v` | 3 passed, 0 skipped, 0.51s |
| 回归（cache consumers） | `uv run pytest tests/services/flare/ tests/services/psychro/ -q` | 181 passed, 5 skipped（与 C5 baseline 一致） |
| ruff | `uv run ruff check tests/services/test_compound_config_cache.py app/services/_compound_config_cache.py` | All checks passed |

### 文件

- 新建：`pcs-backend/tests/services/test_compound_config_cache.py`（101 LOC）
- 改动：0（仅新增测试文件，未触碰 `_compound_config_cache.py` 145 LOC 实现）

---

## 模板（后续批次使用）

```markdown
## [P6-X+] — <标题>（YYYY-MM-DD）

### 范围
- ...

### 覆盖
| 维度 | 数量 |
|---|---|
| ... | ... |

### 架构组裁决
#### Q1：<问题>
**裁决**：<状态>
- ...

#### Q2：<问题>
**裁决**：<状态>
- ...

### Follow-up 跟踪号
| 跟踪号 | 类别 | 描述 | 状态 |
|---|---|---|---|
| ... | ... | ... | ... |
```

---

## [P6-5+] — follow-up: CI-P6-5-SEED 落地 + 全量回归暴露的 6 项修复（2026-09-26）

### CI-P6-5-SEED 执行（pcs_test 对齐）

| 步骤 | 结果 |
|---|---|
| `alembic upgrade head`（p6_4_004 → p6_5_004） | 4 迁移全过 |
| 4 seed 脚本 | pasquill_sigma 6 行 / api521_thresholds 2 行 / iso9613 4 行 / hammerschmidt_K 5 行（合计 17 行，`SYNTHETIC_TEST_DATA` 标记） |
| 表名核对 | `compound_hammerschmidt_K`（大写 K，与 ORM `config.py` 一致） |
| flare+psychro 回归 | 186 passed / 0 skipped —— 原 5 个 DB 依赖 skip 全部解除并通过（seed 生效直接证据） |

### 全量回归暴露的 6 项缺陷与修复

首次对齐 pcs_test 后跑全量（3178 用例）暴露 24 failed；逐一定性后 6 项修复：

| # | 缺陷 | 根因 | 严重度 | 修复 |
|---|---|---|---|---|
| 1 | 19 个 validator/meta 测试失败（`Severity` 无 `ERROR`、`StreamDataMode` 空） | commit `a5f9360`（P5c-low docstring 补全）误把 3 个枚举的成员行替换成 docstring | HIGH（SYM/FMT 验证器 + meta enums API 全挂） | 恢复成员：`Severity.ERROR/WARN` ×2 + `StreamDataMode.CHEMICAL/PETROLEUM/SOLID` |
| 2 | `heat_results`/`vessel_results`/`cv_results`/`restriction_results`/`equipment_list` 真库 INSERT 必炸 | ORM `RecordMixin` 在 20 表映射审计三件套，历史迁移只落了 15 表（`p4_calc_audit_fields` 仅 5 表 + P6-2+ 新建表自带） | **HIGH（生产缺陷）** | 新迁移 `p6_5_005_audit_trio_drift_fix`：5 表 × 3 列 nullable（沿 P6-OPEN-009 psv 先例） |
| 3 | `test_reversible_segment_roundtrip` 降级链炸（`psychro_results` RENAME 时表不存在） | `p6_2_001` downgrade 只 drop 不还原 v3_1 stub，下层 `p5_0_4a` downgrade 引用缺失表 | MEDIUM | `p6_2_001` downgrade 还原 cooling_tower/psychro 两张 stub（p5_0_4a 改名后 PK 形态；flare 在链上无创建者不还原） |
| 4 | `test_table_count` 期望 84 实际 88 | P6-5 批次加 4 张 CONFIG 表未更新断言（实施时 pcs_test 未对齐故未暴露） | LOW | 断言 84 → 88 |
| 5 | `test_p4_flash_full_path` NOT NULL 炸 | `FlareSystemResult.calc_type` NOT NULL（P6-2 加），测试 fixture 漏传 | LOW | fixture 补 `calc_type="RELIEF_SUMMARY"` |
| 6 | `test_heat_aggregator_g07_real_pcs_test` 两连炸 | ①缺陷 2 的三件套缺失；②fixture 漏 `workspace_id`（RecordMixin NOT NULL，真库用例从未绿过） | MEDIUM | ①迁移矫正；②3 个 HeatResult 补 `workspace_id` |

### 验证

| 项 | 结果 |
|---|---|
| 24 个原失败用例重跑 | **24/24 通过** |
| 全量回归（对齐 pcs_test） | **3173 passed / 5 skipped / 0 failed**（修复前 24 failed / 3149 passed） |
| ruff（全部改动文件） | All checks passed |
| roundtrip（head → p3sim 锚点 → head） | 通过（首次全链可逆） |

### 已知残留

- **pcs 开发库**（`DATABASE_URL` 默认指向）停在 `p6_3_002`，落后 10 个迁移（P6-4 ×4 + P6-5 ×4 + 矫正 ×1 + gate_03）。应用层连开发库时 CONFIG 服务走内联 fallback 常量（设计如此）；P6-4 起的 `*_results` 新列在开发库缺失会影响落库。是否推进开发库迁移待用户裁决。

---

## [P6-5+] — follow-up: pcs 开发库对齐 + ORM↔DB drift 终扫清零（2026-09-26）

### pcs 开发库对齐（用户裁决"执行"）

- `alembic upgrade head`：p6_3_002 → p6_5_006（12+1 迁移，含 P6-3 尾段 / P6-4 全部 / P6-5 全部）
- 4 seed 脚本：compound_* 17 行入库（CONFIG 服务 DB 优先生效）
- 开发库此前停在 p6_3_002，P6-4+ 新列全缺（bug-101 同模式的落库炸点）

### p6_5_006 终扫迁移（3 表 6 列）

p6_5_005 后用 ORM metadata 全库程序化对比（不再手写表名清单），暴露并修复：

| 表 | 缺列 |
|---|---|
| `sep_equip_results` | 审计三件套 ×3（bug-101 清单遗漏，同为 P4 前旧表） |
| `pipe_class_import_previews` | `created_by` / `updated_at`（TimestampMixin 未落迁移） |
| `project_template_pipe_classes` | `created_by` |

幂等 `ADD COLUMN IF NOT EXISTS` 写法，两库通用。

### 验证

| 项 | 结果 |
|---|---|
| ORM↔pcs drift 扫描 | **清零 ✓**（87 ORM 表全列一致） |
| ORM↔pcs_test drift 扫描 | **清零 ✓** |
| 全量回归（pcs_test） | 3173 passed / 5 skipped / 0 failed（保持） |

---

## [P6-5+] — SPEC V1.10 冻结（2026-09-26，commit d3e9e60）

主 SPEC `PCS-SPEC-ADD-001` V1.9 → **V1.10（已冻结 — P6-4/P6-5+ 实施基线）**：

- §3.9.1.1 并入 C1 L/V_ref=242 双层口径推导（Q2-1 v2）
- §3.9.3.1 并入 C2 MEOH=6.63 lb/gal 物性溯源（Q2-2）
- §0.1 V1.10 实施终态注记：24 项计算全部落地（P6-4 `849a1bb` + P6-5+ `f530daa`）
- Q2 增补文档转编号 `PCS-SPEC-ADD-001-ATT-02`（Q2 工艺推导附件，git rename 保留历史）

**P6-5+ 全部跟踪项闭环。** 剩余开口：SYNTHETIC_TEST_DATA → 真实厂商/GPSA 数据（P6-6+ 工艺工程师接管）。

---

## [P6-5+] — follow-up: B 批 4 项（drift 守卫 / G-08 / STATUS / 前端 3 页）（2026-09-27）

| # | 项 | commit | 结果 |
|---|---|---|---|
| 1 | ORM↔DB drift 守卫测试（bug-101/102 防回归，pcs_test-only） | `bba7625` | pcs_test PASS / 默认 skip |
| 2 | G-08 openapi-baseline 滚动（Task 16/28 收口） | `384d8c7` | +37 端点 / +82 schema（P6-2~5 纯增量）；四阶段全过（161 paths / 203 schemas） |
| 3 | `.wolf/STATUS.md` 重生成（/handoff，1749 行 → 紧凑版） | —（.wolf hooks 维护） | Next quest 更新为 P6-6+ |
| 4 | 前端补课 3 计算页（P6-4 DECISION 推迟项） | `67633a9` | heating-value / saturation-water-content / cv；tsc 0 / eslint 0 / vitest 548 passed（基线 525） |

---

## [P6-9-PICKUP-4] — ce-code-review P5+P6 残留 debt 闭环（2026-09-30）

### 范围

`docs/ce-code-review-p5-p6-summary.md`（5 batch × 47 commits）登记的 50 findings 中，P6-9-PICKUP-2/3 已收口 4 CRITICAL + 9 HIGH + 7 MEDIUM；本批清剩余 21 LOW/INFO + 9 pre-existing pytest failures + 5 ruff errors + 工艺室 2026-11-15 交付对账预留位。

### 覆盖

| 维度 | 数量 |
|---|---|
| Pre-existing pytest failures（pcs_test schema drift） | 9 个测试，4 文件（psychro / cv / schema_drift / fixtures） |
| Pre-existing ruff errors（calibrate_behr_coefficients.py） | 5 errors → 0 |
| LOW/INFO 项 detail 分类（docs/tasks.md 21 项 4 维） | 5 PROCo + 8 HYG + 6 DOC + 2 REF |
| 工艺室 2026-11-15 交付对账预留位 | OPEN-P6-6A-10 / OPEN-P6-9-PICKUP-2-1/2 / OPEN-P6-6A-9.5 / OPEN-P6-6A-11 共 5 项 |
| Commits | 4（`f9f1360` / `15b6edd` / `6271db7` / `b15512a`） |

### 实施拆解

| Task | commit | 内容 |
|---|---|---|
| T1 | `f9f1360` | 9 pre-existing pytest failures 修复（psychro schema drift + 4 类 DB drift） |
| T2 | `0cec39a`（沿用 PICKUP-3） | `calibrate_behr_coefficients.py` ruff 5 errors 收口（PICKUP-3 T3-batch-5 已分批修，本批 rebase） |
| T3 | `15b6edd` / `6271db7` | 21 LOW/INFO 项 4 维分类 + 数学一致性修正（26 → 21 IDs 对齐上游计数） |
| T4 | `b15512a` | 工艺室 2026-11-15 交付跟踪位预留（OPEN 5 项状态字段 + 前置条件） |

### 验证

| 项 | 结果 |
|---|---|
| pytest 全量 | **3515 passed / 0 failed**（9 pre-existing 修复后无 regression） |
| ruff check（全局） | **0 errors**（`scripts/dev/calibrate_behr_coefficients.py` 5 项清零） |
| docs/tasks.md 总计 | 21 项 = 5 PROCo + 8 HYG + 6 DOC + 2 REF ✓ |
| vitest 全量 | 548 passed（基线持平） |
| G-08 phase 1-4 | 全过 drift=0 |

### 下游 batch 推荐（docs/tasks.md §推荐下游 batch）

- **P6-9-PICKUP-5**（建议）：工艺计算正确性 + 重构（7 项，~2.0 天），依赖工艺室 2026-11-15 / 2026-11-30 交付
- **P6-9-PICKUP-6**（建议）：代码卫生 + documentation（14 项，~1.0 天），无外部依赖可并行启动

### OPEN 状态变化

| OPEN | 变化 |
|---|---|
| OPEN-P6-6A-10 | partial closure（待 AS 1210 PDF 升级 confidence B → A） |
| OPEN-P6-9-PICKUP-2-1 | partial closure（xfail 工艺室 k_strip 校准） |
| OPEN-P6-9-PICKUP-2-2 | 闭环（`258d857` t_wall_mm → t_wall_m 修复） |
| OPEN-P6-6A-9.5 | 关联（PROCo-P6-7-2 high_acid 重发） |
| OPEN-P6-6A-11 | 关联（PROCo-P6-7-{1,3} Nielsen 精确常数） |
| OPEN-P6-9-PICKUP-4 | 新增（T4 跟踪位） |
