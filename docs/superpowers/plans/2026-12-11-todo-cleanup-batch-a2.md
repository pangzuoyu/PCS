# 批 A2 —— 清理批 12：八处「做」+ 四条订正 + 三条登记

## Context

批 T1 审计后还开着 **56** 条，批 A1 落地了 10 条「待人裁」⇒ ⇒ ⇒ 本批挑
**处置已明确 · 前提已实测复核**的 **12** 条（比上一稿多 6 条）：

| 条目 | 处置 | 本批实测（**前提已复核**）|
|---|---|---|
| `279` | **做**（一行 + 1 测试）| `report_builder.py` 共 **13** 个 `DefinitionService` 调用点 ⇒ **12 处传** `actor_roles=list(actor.roles)` · **只有 `:493` 漏** ⇒ `visible_clause(user_id, None)`（`definition_service.py:269,320`）⇒ SYSTEM_ADMIN 的全局 bypass 不生效 ⇒ 管理员轮询 ⇒ **404** |
| `281` | **做**（删死模型）| `EquipListListFilter` 全仓**仅 3 处命中**：定义处 `app/schemas/equip_list.py:68` · `TODOS.md` · `.wolf/anatomy-index.json`（自动产物）⇒ `app/api/v1/equip_list.py:30` 的 import 列表**不含它** ⇒ 两个 openapi **0 命中** ⇒ **契约零变化** |
| `239` | **做**（前端 + mock + 跨仓守卫）| 前端 `EquipmentListPage.tsx:43-50` 的 `STATUS_OPTIONS` = **A/B/C/D**；后端 `EquipmentStatus` = **N/E/D/M/F**（`app/models/enums.py:293-300`）⇒ **两边零交集** ⇒ 筛选**永不命中**且**不报错**；mock seed 用 `'A'/'B'`（`src/mocks/seed/equipment.ts:30,54,78`）⇒ **假绿** |
| `231` | **做**（并发 500）| `numbering_service.py::next_value` 先 `SELECT…FOR UPDATE` ⇒ **行不存在 ⇒ 锁不到** ⇒ 两个并发首调**都** `add()` ⇒ 撞 `uq_doc_no_sequences_proj_template_scope` ⇒ `IntegrityError` **没被捕获** ⇒ **500** |
| `232` | **做**（断言）| `pk = model.__mapper__.primary_key[0]` 现在在 **`app/db/locking.py::build_record_for_update_stmt`**（`:84`）⇒ `records_actions.py::_locked_select`（`:143`）已改为**委托** ⇒ 断言加在**共用核心**一处 ⇒ 两处调用点都受益；注册表 **22** 个模型**全部**单列主键 ⇒ **潜伏**非现行 |
| `234` | **做**（分层守卫）| `test_imports.py:19` `LAYERS` = 4 层 ⇒ **`app/db` 不受管**；⚠️ **原建议的前提是错的**（见 T6）|
| `167` | **做**（前端 3 处）| `routeWrappers.tsx` 里**还剩 3 处** `PROJECT_ID`：`:246` `StreamManualWizardRoute` · `:251` `StreamListRoute` · `:467` `PsvStandardProfileRoute` ⇒ ⚠️ mock 通道**看不出来**（占位 id == mock seed 项目 id）⇒ **假绿** |
| `241` | **做**（纯文档）| spec **§2.2**（`:117`）写 `Temp (°C)`，**附录 A**（`:659`）写 `Temperature (°C)` ⇒ **自相矛盾**；parser 认**两种**（`excel_parser.py:137`）⇒ 运行时**不炸**，但 spec 仍骗下一个改 parser 的人 |
| `282` `283` `284` | **订正** | 见 T9 |
| `280` | **订正**（登记）| PG 偶发 ⇒ 本批**不量**偶发率（要连跑 N 轮）⇒ 留登记 |
| `055` `144` `223` | **登记**（本批不做）| `055` 改注册表键会**破 URL 形状 + 断 `finalize_calc_record` 调用方**；`144` 要改 WS 握手协议（前端联动）；`223` 首次跑要**联网拉漏洞库**（慢 + 会污染本批车道）⇒ ⇒ ⇒ **全部留登记** |

⚠️ **本批零迁移 · 零契约变化** ⇒ ⇒ ⇒ **不滚 `openapi-baseline.json`**。
⚠️ **本批分两段**：**段一**低风险（可随时切批）· **段二**中风险（守卫/并发/前端作用域）
⇒ ⇒ ⇒ 若段二拖长 ⇒ ⇒ ⇒ **整体顺延为批 A3**（本批的段一已独立成立）。

---

## 段一 · 低风险

## T1 · `TODO-279` 补 `actor_roles`（**一行** + 1 条测试）

- `app/api/v1/report_builder.py:493` ⇒ 补 `actor_roles=list(actor.roles)`
  （**与其余 12 处逐字同形** · `_Actor.roles` = `[self.role]`（`config.py:503-505`））
- ⚠️ **不是越权**（反而更严）⇒ ⇒ ⇒ 是**口径不一致**：同一个 admin
  `POST .../publish` 能做 · `GET .../definitions/{id}` 能做（都传了 `actor_roles`）
  ⇒ ⇒ ⇒ 只有这个**轮询**端点拿不到 ⇒ ⇒ ⇒ 「能 publish 却 GET 不到」。
- ⚠️ **不写进契约**：`response_model` / 状态码集合**不变**（404 仍是「真不存在」）
  ⇒ ⇒ ⇒ `openapi.json` **零变化**。
- **测试**（先 RED 后 GREEN · 落在 `tests/api/v1/test_report_builder.py`）：
  复用既有 `_make` / `_auth` / `_make_project` 助手 ⇒ 由 **author-1** 建定义并发布
  ⇒ ⇒ ⇒ **SYSTEM_ADMIN** 轮询 ⇒ 断言 **200**（现在红 404）。
  ⚠️ 断言要钉**「不是 404」**（不钉具体状态值）⇒ 端点刻意把「已入队未开始」
  与「正在渲染」合成一个状态（既有测试同款理由）。

## T2 · `TODO-281` 删死模型（**一处删除**）

- 删 `app/schemas/equip_list.py:68` 的 `EquipListListFilter`（**整个类**）
- ⚠️ **删前再 grep 一次**（`app/` `tests/` `docs/` `scripts/` + 两个 openapi）
  —— 删一个**全仓零引用**的类，代价是零；**引用没找干净**的代价是 ImportError。
- ⚠️ **别顺手改活端点**：`equip_list.py:163-169` 那 7 个手写 `Query`
  **不动**（改了契约就变 ⇒ 要滚基线 + 前端类型重生成 ⇒ 不划算）。
- ⚠️ **别改枚举**：`EquipmentStatus.F = "F"` 的**码值是对的**（`enums.py:313`）
  ⇒ ⇒ ⇒ 本批只删**没人读的错文案**（`F=Frozen` 随类一起消失）。
  ⇒ ⇒ ⇒ **活端点的 `equipment_status` 仍然没有 description** ⇒ 契约里那句
  错文案**本来就不在** ⇒ ⇒ ⇒ 前端不受影响。

## T3 · `TODO-239` 前端设备状态词表 + **跨仓漂移守卫**（新）

**根因**：词表**有两份真相**（前端写死 A/B/C/D · 后端 N/E/D/M/F）⇒ 而
`equipment_status` 在契约里是**裸 `string`** ⇒ ⇒ ⇒ 无法类型级派生。

- **新增** `pcs-frontend/src/constants/equipmentStatus.json`：
  `{"N":"新建","E":"已有","D":"删除","M":"修改","F":"预留"}`
  - ⚠️ 码值与标签**逐字取自** `app/models/enums.py:293-300` 的 docstring
  - ⚠️ **为什么放 JSON**：`tsconfig.json` 有 `resolveJsonModule: true` ⇒ 前端可
    直接 import；且后端守卫能 `json.loads` **逐条比对**（**照
    `tests/architecture/test_frontend_state_machine_seed.py` 的形状**：
    前端包不在 ⇒ `skipif`；**文件不在 ⇒ 失败**（不许整模块静默跳过））
- `EquipmentListPage.tsx`：删掉写死的 `STATUS_OPTIONS` ⇒ 改成从 JSON 派生
  （`Object.entries` ⇒ 选项数组 · 前置「全部状态」空值项）；
  表格列（`:208`）的 `<Tag>` 改成渲染**中文标签**（未知码回退显示原码）
  ⇒ ⚠️ 不改这一列的话，用户看到的还是 `N`/`E` 这种**看不懂的短码**。
- `src/mocks/seed/equipment.ts`：三行 `'A'/'B'/'A'` ⇒ `'N'/'E'/'M'`
  ⇒ ⇒ ⇒ **假绿必须一起拆**：mock 模式下筛选「看起来能用」正是因为 seed 与
  选项表**同源错**⇒ ⇒ ⇒ 只改选项表 ⇒ mock 会变成**筛不到** ⇒ 那才是真 bug。
- **后端守卫**（新）`tests/architecture/test_equipment_status_vocabulary.py`：
  断言 JSON 键集合 **==** `{e.value for e in EquipmentStatus}`（后端枚举 = 真相源）
  + 断言标签非空。
- **前端用例**（`tests/pages/equip/EquipmentListPage.test.tsx`）：断言筛选下拉
  的选项 = 5 个中文标签 + 「全部状态」。
- ⚠️ **契约零变化**（`equipment_status` 仍是裸 `string`）⇒ **不滚基线**。
- ⚠️ **不做**「后端加词表校验（422）」⇒ 那要改契约 ⇒ 留 `239②` 登记（同族 `046`）。
- ⚠️ mock seed 改了 ⇒ **视觉车道**的设备台账截图文字会变 ⇒ 批末跑视觉车道确认。

## T4 · `TODO-231` `next_value` 并发首调 ⇒ **500**（新）

- `app/services/numbering_service.py::next_value`：`add + flush` 包进
  `async with self.session.begin_nested():` ⇒ `except IntegrityError:` ⇒
  **重读该行**（复用 `build_sequence_for_update_stmt`）⇒ 读不到就 `raise`
  - ⚠️ **形状照抄**同文件 `get_or_create_change_notice_template`（`:117-132`）
    ⇒ ⇒ ⇒ 不发明新机制（`IntegrityError` 早已 import · 只是没用在序列这条路径）
  - ⚠️ **为什么能救**：PG 的唯一约束冲突是在**并发方提交之后**才报的
    ⇒ ⇒ ⇒ 重读**看得见**赢家那行 ⇒ ⇒ ⇒ 再 `FOR UPDATE` 锁它 ⇒ `current_value += 1`
    ⇒ ⇒ ⇒ **不丢号**。
  - ⚠️ SQLite 上 `FOR UPDATE` 被方言省略 ⇒ 并发语义**只能靠 PG 车道证**。
- **测试（两个 · 都先 RED）**：
  1. **默认车道**（`tests/services/test_numbering_service.py`）：**确定性**复现 ——
     另一个 session 先插好那行并提交 ⇒ 再把**首次** `build_sequence_for_update_stmt`
     换成「查不到」的那条（monkeypatch · 第二次调用换回真的）⇒ ⇒ ⇒ 触发唯一约束
     ⇒ ⇒ ⇒ 断言 `next_value` 返回 **2**（赢家那行的 1 + 1）而**不是**抛
     `IntegrityError`。
  2. **PG 车道**（**新** `tests/api/v1/test_numbering_concurrency_pg.py` ·
     `@pytest.mark.pg`）：照 `tests/api/v1/test_deliverable_sign_concurrency_pg.py`
     的**隔离 schema**模板（`options=-csearch_path=<schema>` · URL **只**从
     `DATABASE_URL` 环境变量取 · **口令不落命令行**）⇒ 两个连接同时首调同一
     scope ⇒ ⇒ ⇒ 断言两个值都是 **1**（不重复）且**无 500**。
- ⚠️ **PG 与 E2E 车道不许并发** ⇒ 批末跑车道时串行。

## T5 · `TODO-232` 单列主键断言（**一处收口** · 新）

- `app/db/locking.py::build_record_for_update_stmt`：`pk = model.__mapper__.primary_key[0]`
  ⇒ 改成**先查列数** ⇒ 复合主键 ⇒ **立刻报错**（不再静默锁不到行 / 锁全表）。
- **测试**（`tests/db/test_locking.py` 加两条）：
  1. **注册表断言**：遍历 `RECORD_TYPE_REGISTRY` 的 22 个模型 ⇒ 断言
     `len(model.__mapper__.primary_key) == 1` ⇒ ⇒ ⇒ 将来引入复合主键的记录型表
     时这条**会红**（登记 22 ⇒ 改 22 ⇒ 都会红 ⇒ 可控）。
  2. **变异自证**：造一个**两列主键**的假模型 ⇒ 断言 `build_record_for_update_stmt`
     **抛错**（钉住「不是静默锁错」）。

## T8 · `TODO-241` spec 附录 A 列名（**纯文档** · 新）

- `spec/PCS-SPEC-P3-SIM SIM 模块 输入.md`：
  - 附录 A（`:659`）`Temperature (°C)` ⇒ **`Temp (°C)`**（以 §2.2 `:117` 为准 ·
    与 parser 一致）
  - 附录 A 的 Sheet 2 补一行：`Component Name` —— 模板生成器实际发的表头是
    **`Component Name (alias ok)`**（`excel_parser.py:79` 注释）⇒ ⇒ ⇒ 写清
    「模板表头带 `(alias ok)` 后缀 · 解析器接受两种写法」
  - ⚠️ parser 已用别名表让三种写法都能导（`excel_parser.py:137`）⇒
    **零代码改动** · 零契约变化
  - 版本 V1.3 ⇒ **V1.3.1**（增量）· 状态行加增量说明 · 文末加
    「V1.3 → V1.3.1 增量 Diff」段（照 `:876` 的形状）
- `docs/PCS-UI-SPEC.md` §12.4 修订记录加一行。

---

## 段二 · 中风险（拖长 ⇒ 顺延为批 A3）

## T6 · `TODO-234` `app/db` 进 `LAYERS`（**三处联动** · 新）

⚠️ **原条目的前提是错的** —— 它写「`db → core` 合法 · `core → db` 禁止」，
但实测：

| 事实 | 位置 |
|---|---|
| `db → core` | `app/db/session.py:20`（`app.core.config`）· `:58`（`app.core.metrics`）|
| `core → db` | `app/core/errors.py:86,115`（**函数内懒导入** `app.db.session` ⇒ 避免循环依赖）|

⇒ ⇒ ⇒ **core ↔ db 是真循环**（不是单向）⇒ ⇒ ⇒ `core → db` **不能禁**
⇒ ⇒ ⇒ 只能像 `core → services` 那样进 **allowlist 并写清理由**。

- `tests/architecture/test_imports.py`：
  1. `LAYERS` 加 `"db"`
  2. `test_api_only_imports_downstream_layers` 的允许集加 `"db"`
     （api → `app.db.session` 是**既有事实** · 20+ 文件）
  3. `_ALLOWED_CORE_CROSS_LAYER` 加 `"db"` ⇒ ⚠️ **必须写清理由**（懒导入破循环）
  4. **新增规则** `test_db_does_not_import_upper_layers`：db ⊄ import(api, services, models)
     ⇒ 今天**满足**（`app/db` 4 个文件 · 只 import `app.core` 两处）
  5. `_DOC_REFERENCE`（`layers` / `rules`）同步
- `scripts/gen_module_dependencies.py`：`GUARDED_LAYERS` 加 `"db"` ·
  `rules` 加 `"db": "core"` · `banned` 加 `"db": "api / services / models"` ·
  ⚠️ **core 那行的「禁止依赖」要注明遗留**（core 实际懒导入 `services` + `db`）
- **重生成** `docs/architecture/module-dependencies.md`
  （`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红
  （`check_docs_complete.sh` 里有 `--check`）
- ⚠️ **别一次性加多层** ⇒ 本批**只加 `db`**（schemas / workers 仍不受管 ⇒ 登记）
- **变异自证**：给 `app/db/session.py` 临时加 `from app.services.xxx import y`
  ⇒ 新规则必须红。

## T7 · `TODO-167` `routeWrappers` 剩 **3 处**占位 id（新）

- 3 个路由改照 `PipeLineListRoute`（`routeWrappers.tsx:337-374`）的形状：
  `useProjectScope()` ⇒ `scopeError` ⇒ Alert（带 `data-testid`）⇒
  `!projectId` ⇒ 「正在解析项目作用域」⇒ ⇒ ⇒ 才渲染页面并传**真** id
  （`:246` `StreamManualWizardRoute` · `:251` `StreamListRoute` ·
  `:467` `PsvStandardProfileRoute`）
- 3 个页面：**删掉 `projectId = PROJECT_ID` 兜底**
  （`StreamListPage.tsx:55` · `StreamManualWizardPage.tsx:97`）⇒ 改成**必填**
  `projectId: string`；`PsvStandardProfilePage`（`:71`）本来就必填 ✅
  - ⚠️ 兜底删了 ⇒ 页面**再也不会自己猜项目** ⇒ ⇒ ⇒ **路由必须给真 id**
    ⇒ ⇒ ⇒ 两处**必须同批改**（只改一处 ⇒ 页面拿不到 id ⇒ 白屏）
- `routeWrappers.tsx:28` 的 `PROJECT_ID` import ⇒ 没人用了就删
  （`noUnusedLocals` 会红 ⇒ 顺手改）
- **测试**（`tests/pages/routeWrappers.projectScope.test.tsx` 加一组）：
  - 三个路由在**解析出真项目**（`proj-real`）⇒ 断言发出的请求 URL **不含**
    `PLACEHOLDER_PROJECT_ID`（照现有 `:122` 那条）
  - 三个路由在**没有作用域**（`grants=[]` `workspaces=[]`）⇒ 断言显示 Alert
    且**零请求**
  - `tests/pages/sim/streamManualWizard.test.tsx:107` 传的是 `PROJECT_ID`
    ⇒ 改成**显式 uuid**（页面改必填后 `PROJECT_ID` 不该再进测试）
- ⚠️ **mock 通道应当不受影响**：mock 的 seed 项目 id 就是
  `00000000-0000-0000-0000-000000000001` == `PLACEHOLDER_PROJECT_ID` 的值
  ⇒ ⇒ ⇒ 解析结果**字面相同** ⇒ ⇒ ⇒ 若 mock 用例**变了** ⇒ 说明 scope 解析
  **没走到 mock handler** ⇒ 查，别改期望值。

---

## T9 · 台账（4 条订正 · 3 条登记 · **零代码**）

- **`282`**：把「下一轮 review 必须覆盖」从**相对轮次**改成**相对批次类型**
  （例：「下一批**代码审查类**批次的 scope 必须包含 `test_deliverable_issue.py`
  + `record_edits` 两个端点」）⇒ ⇒ ⇒ ⚠️ **第 3 项（那批 diff 的其余部分）
  不许复活**（那个 diff 已不存在 · `metadata.json` 记的是 12708 行不是 14279）。
- **`283`**：登记归属 —— ① spec / ADR / 数据字典侧（10+ 文件 · 要同步版本号）
  ⇒ **并进下一次 SPEC 修订批**；② `config_domain.py:218-223` 的 `comment=`
  ⇒ **留迁移批**（改注释 = 改 schema ⇒ 要 alembic 迁移 + 重生成
  `docs/schema_compact_orm.md`）。
- **`284`**：登记归属 —— **留迁移批**（同 ② 的理由：改 ORM `comment=` 会被
  alembic 的 `compare/comments.py` 判成漂移）⇒ ⇒ ⇒ **不在本批改 ORM**。
  ⇒ ⇒ ⇒ 顺手把**实测词表**写进条目（`CALC/CIA/USER` + `AI` 仅装饰器路径
  可达而装饰器零使用 ⇒ 实际在写的是 **`CALC` / `CIA`**）。
- **`280`**：登记「量偶发率」另立（连跑 N 轮 PG 车道 ⇒ 成本高 ⇒ 不夹带）。
- **`055`**：登记归属「独立一轮」+ **前提**（改注册表键 ⇒ ① `finalize_calc_record`
  全部调用方要改 ② **URL 形状变** ⇒ 契约变更 ⇒ 滚基线）⇒ ⇒ ⇒ 本批不动。
- **`144`**：登记「需产品 / 协议裁决」（WS 握手拒绝原因要改**握手协议**
  ⇒ 前端 WS 客户端联动 ⇒ 不是纯后端一行）。
- **`223`**：登记「首次跑要**联网拉漏洞库** + docker」⇒ ⇒ ⇒ **不夹带本批**
  ⇒ ⇒ ⇒ 与 `221`（镜像重建）同批最划算。

---

## 验证

```
① scripts/check_todo_ledger.py              exit 0
② bash scripts/check_docs_complete.sh       exit 0
③ pcs-backend/scripts/check_sast.py         exit 0
④ 车道（逐条列名 · PG 与 E2E 串行不并发 · 跑车道期间不改源码）
   默认 uv run pytest ≥ 7421（批 A1 基线）· PG scripts/pytest_pg.sh
   · E2E scripts/pytest_e2e.sh · 视觉 -m visual
⑤ 前端 npm run typecheck / lint（脚本口径 --max-warnings 0）/ test ≥ 139 文件 1227 测试
⑥ 契约：check-api-drift.sh + check_openapi_payload_coverage.py
   ⇒ ⇒ ⇒ **本批契约零变化 ⇒ 不滚 openapi-baseline.json**
⑦ 新增用例（先 RED → GREEN）：
   - SYSTEM_ADMIN 轮询**他人**的定义 ⇒ 200（不是 404）        [T1]
   - 删死模型后：import 仍通 + 活端点 GET /equipment-list 的 7 个参数不变  [T2]
   - 设备状态选项 = 5 个中文标签 + 全部状态；JSON 键集合 == 后端枚举值集合  [T3]
   - next_value 撞唯一约束 ⇒ 返回 2 而不是抛 IntegrityError；PG 双连接 ⇒ 两个 1  [T4]
   - 注册表 22 个模型全单列主键；两列主键 ⇒ build_record_for_update_stmt 抛错  [T5]
   - app/db → services 的 import ⇒ 分层守卫红；core → db 进 allowlist 后不红  [T6]
   - 三个路由：真项目 ⇒ 请求不含占位 id；无作用域 ⇒ Alert + 零请求              [T7]
   - spec 附录 A 列名 == §2.2（Temp (°C)）                                  [T8]
⑧ 变异自证（/tmp 副本）：
   - 把 :493 的 actor_roles 去掉 ⇒ ⑦ 第一条必须红
   - 把 EquipListListFilter 加回来 ⇒ 契约 diff 必须为空（证明删它零影响）
   - 把 next_value 的 try/except 去掉 ⇒ ⑦ 的 IntegrityError 用例必须红
   - 把 LAYERS 里的 "db" 去掉 ⇒ 分层守卫对该文件的断言必须失效（证明它真的在管）
```

---

## 执行结果 · **段一**（2026-12-12）

**段一已落地并闭 5 条**（`TODO-279` / `TODO-281` / `TODO-231` / `TODO-232` / `TODO-241`）
⇒ ⇒ ⇒ **段二**（T6 分层守卫 / T7 前端作用域 / T9 订正登记）**未做** ⇒ ⇒ ⇒ 顺延。

| 项 | 结果 |
|---|---|
| 默认车道 | **7433 passed**（基线 7421 ⇒ **+12**）· 363 skipped · 8 deselected · 1 xfailed · 1210.81s · **EXIT=0** |
| PG | **57 passed**（基线 56 ⇒ 新并发用例**真跑了**）· **EXIT=0**（首遍 1 例偶发红 = `TODO-280` 的 Redis 抖动 ⇒ 隔离重跑 3/3 绿 + 整条重跑全绿）|
| E2E | **40 passed** · **EXIT=0** |
| 视觉 | **4 passed** · **EXIT=0** |
| 台账 / 文档 / SAST / 契约漂移 / 载荷覆盖 / 迁移幂等 / 告警规则 | 全过 · RC 0（7 道）|
| 前端 typecheck / lint / vitest | clean · clean · **139 文件 1230 测试**（+3）|
| 浏览器回归 | login 200 · dashboard 渲染 · `/equipment-list` 200 · 状态下拉 = 5 个**中文标签** + 全部状态 · 控制台无 error · 无 404 |
| 变异自证 | **4/4 打红**（运行时插件 · 仓库零改动）|
| 契约 | **零变化** ⇒ 不滚 `openapi-baseline.json`（实测 drift 闸门绿）|
| 迁移 | **零迁移** |

⚠️ **批末新登记 1 条**：`TODO-285` —— `CLAUDE.md` 的 SAST / 镜像漏洞扫描闸门**路径写错**
（实际在**仓根** `scripts/`）⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ ⇒ ⇒ **假绿**。

⚠️ **变异自证的方式改了**：不再「临时改弱生产守卫」，改用**运行时插件**
（`PYTHONPATH=… MUTATION=Mx uv run pytest -p mutplugin` ⇒ 进程内换机制 ⇒ **仓库零改动**）
⇒ ⇒ ⇒ 顺带记进 `bug-2356`（旧的「读改写还原」脚本中途崩 ⇒ **还原没跑到** ⇒ 活仓库留变异）。

---

## 执行结果 · **段二**（2026-12-12）

**T6**（分层守卫加 `db` 层）+ **T7**（前端三路由走真项目作用域）已落地
⇒ ⇒ ⇒ **T9**（台账 4 订正 + 3 登记）**段一已闭** ⇒ ⇒ ⇒ 段二只**复核**未动。

| 项 | 结果 |
|---|---|
| 默认车道 | **7434 passed**（段一 7433 ⇒ **+1** = 新增的 `test_db_does_not_import_upper_layers`）· 363 skipped · 1123.62s · **EXIT=0** |
| PG | **57 passed** · **EXIT=0** |
| E2E | **40 passed** · **EXIT=0** |
| 视觉 | **4 passed** · **EXIT=0** |
| 闸门 7 道 | 全过 · RC 0（台账 / 文档 / SAST / 迁移幂等 / 载荷覆盖 / G-08 契约 / 告警规则）|
| 前端 typecheck / lint / vitest | clean · clean · **139 文件 1236 测试**（段一 1230 ⇒ **+6**）|
| 浏览器回归 | login 200 · dashboard 渲染 · `/sim/streams` `/sim/streams/new` `/psv/standard-profile` 三路由 200 且**渲染出真数据** · 控制台仅 React Router future-flag 提示 ⇒ **无 antd / React / TS error** · **无 404** |
| 变异自证 | **2/2 打红**（T6 用**运行时 pytest 插件** · T7 用**运行时 vitest 插件** ⇒ 仓库零改动）|
| 契约 | **零变化**（G-08 重生成后 `git status` 无差异）⇒ 不滚 `openapi-baseline.json` |
| 迁移 | **零迁移** |

⚠️ **T6 的计划前提是错的**：原建议「`core → db` 禁止」⇒ ⇒ ⇒ 实测
`core/errors.py` **函数体内**懒导入 `app.db.session` ⇒ ⇒ ⇒ **`core ↔ db` 是真双向依赖**
⇒ ⇒ ⇒ 处置改成**显式 allowlist + 写明原因**（与既有 `core → services` 同一口径）
⇒ ⇒ ⇒ 见 `docs/solutions/testing-issues/layer-guard-must-allowlist-real-cycles.md`。

⚠️ **T7 的 mock 巧合**：mock 的 seed 项目 id 就是 `00000000-…-0001`
== `PLACEHOLDER_PROJECT_ID` ⇒ ⇒ ⇒ 浏览器回归里「请求 URL 含占位 id」是**预期的**
⇒ ⇒ ⇒ 证据看的是**请求路径由 `useProjectScope()` 解析而来**（`/user-projects/me`
+ `/workspaces` 都 200 ⇒ ⇒ ⇒ 然后才请求 `/projects/{解析结果}/streams`）。

⚠️ **T7 的 props 必须同批改**：只改路由不改页面 props ⇒ ⇒ ⇒ 页面里仍留着
`projectId = PROJECT_ID` 兜底 ⇒ ⇒ ⇒ **静默回退** ⇒ ⇒ ⇒ 两个页面的 props
同批从**可选 + 默认值**改成**必填**。

---

## 尚未解决

1. **`150` 的角色集合仍未定** —— 批 A1 只定口径不写死（ADR-0050 `can_sign()` 仍是 proposed）
2. **`147` 维度 P10-OPEN-002 仍未裁** —— 条目保留
3. **`148` 仍待 IT 给内网网段** —— 条目保留
4. **`221` `224` `225` `226` 四条仍未落** —— 只订正事实；`release-checklist.md:15` 仍判 ❌
5. **前端角色分配 UI 未做** —— `UserAdminPage.tsx` 的 roles 列仍只展示
6. **`DATA_ADMIN` 不在 `ALLOWED_ROLES`** —— 与 `ApprovalRole` 的词表漂移未解决（ADR-0050 P4）
7. **`284` / `283②` 仍待迁移批** —— 改列注释 = 改 schema ⇒ 必须走「两库各跑一次
   `alembic check`（独立进程）+ 直查库确认 revision」的流程
8. **`280` 的偶发率仍未量** —— 需连跑 N 轮 PG 车道
9. **`282` 的深审仍未排期** —— 本批只落锚点，不排审查
10. **`239②`（后端词表校验 422）未做** —— 要改契约 ⇒ 与 `046` 同族 ⇒ 留登记
11. **`167` 的其余占位 id 未动** —— 段二只清 `routeWrappers` 的 3 处 ⇒
    裸 `PROJECT_ID` **79 → 73 处**（含 2 处注释提及 ⇒ **代码引用 71 处**）⇒
    `src/pages` 12 文件 · `src/mocks` 8 文件 ⇒ ⇒ ⇒ 留登记（条目保留）
12. **`234` 只加了 `db` 一层** —— `schemas` / `workers` 仍不受管 ⇒ 留登记（条目保留）
13. **`055` `144` `223` 只登记未做** —— 理由见 T9
14. **批 S2l / S2m / T1 / A1 / A2 仍未 push**（`origin/main` = `ea0e8e34`）⇒ 需另行授权
15. **`core → db` 的 allowlist 是「例外」不是「许可」** —— `core/errors.py` 的两条
    懒导入若日后改成**模块级** import ⇒ ⇒ ⇒ import 期就死循环 ⇒ ⇒ ⇒
    需要在改那两行时**连带**处理（本批只 allowlist，未改造手法本身）
