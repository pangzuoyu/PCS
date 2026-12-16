# 裁决实施批 G —— 未解决问题 1~5 收口（2026-12-16）

> 批 F 评审/收尾留下的 7 条未决里，用户裁定**清理 1~5**（6 治理页可见范围 / 7 批 G 计划不在本次范围）。
> 五条 = `TODO-326` `TODO-323` `TODO-322` `TODO-321` `TODO-315`。

**Goal**：让前端 mock / 治理页 / 模板配置**不再与后端各说各话**，并把五处「已知缺陷」收掉。

**Architecture**：后端导出**唯一真相快照**（JSON）⇒ 前端**导入**它（不再手抄）⇒ 后端一条 pytest 逐条比对 ⇒ 漂移即红。

**Tech Stack**：FastAPI + SQLAlchemy async + Alembic（PG18）· Vite + React + antd v5 + vitest/msw。

**Spec**：`docs/PCS-UI-SPEC.md`（V1.0 冻结）· `spec/PCS-REQ-2026-002-SPEC-P9…md`（P9A-DLV-008 代录）· `spec/PCS-DICT-005…md`（`require_attachment` 样本）。

---

## Global Constraints

- 不改 `spec/` 原件 ⇒ 契约变更只登记 `docs/PCS-NOTE-SPEC-*.md`。
- 本批**零契约变更**：不改 OpenAPI、不滚 baseline、不重生成 `api.d.ts`、**不新增迁移列**（仅一条**数据修复**迁移）。
- 一库一个进程跑 alembic（`settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 永不用 `Config.set_main_option` · 口令不上命令行。
- PG 车道与 E2E 车道**互斥** ⇒ 串行。跑测途中**不改源**（证据作废）。
- 前端：`npm run typecheck` / `npm run lint`（`--max-warnings 0`，别用裸 eslint）/ `npm run test`。
- 提交格式 `<type>: <描述>`，末尾 `Co-Authored-By: Claude Code <noreply@anthropic.com>`。**不 push**。

---

## Task 0（`TODO-326`）跨语言契约快照

**Files**
- Create: `pcs-backend/app/services/config_contract.py` —— 快照生成 + 错误码表
- Create: `pcs-frontend/src/constants/configStateMachine.json` —— **后端生成**的前端快照
- Create: `pcs-frontend/src/constants/configStateMachine.ts` —— 前端唯一的动作/目标/双段签/错误码出口
- Create: `pcs-backend/tests/architecture/test_frontend_config_contract.py` —— 后端守卫
- Create: `pcs-frontend/tests/constants/configStateMachine.test.ts` —— 前端行为对表
- Modify: `pcs-backend/app/services/config_state_machine.py`（`_NEXT_STATUS` → 公开 `NEXT_STATUS`）

**Interfaces**
- 后端：`config_contract.config_state_machine_contract() -> dict`，形状
  `{"transitions": {状态: [动作…]}, "targets": {动作: 目标状态}, "double_signoff_categories": [类别…], "error_codes": {槽位: 码}, "category_subtypes": {类别: [子类…]}}`
  - `transitions` ← `ConfigStateMachine.TRANSITIONS`（枚举值大写）
  - `targets` ← `ConfigStateMachine.NEXT_STATUS`（`SUBMIT→PENDING` `APPROVE→APPROVED` `REJECT→DRAFT` `PUBLISH→PUBLISHED` `OBSOLETE→OBSOLETE`）
  - `double_signoff_categories` ← `ConfigStateMachine.DOUBLE_SIGNOFF_CATEGORIES`
  - `category_subtypes` ← **AST 派生**（扫 `ConfigAsset(...)` 构造的 `category=` / `asset_subtype=` 字面量）· Task 2 用
  - `error_codes` 槽位（**手写映射，值必须存在于后端错误码词表**）：
    `unauthorized=MISSING_BEARER` `forbidden=ROLE_FORBIDDEN` `not_found=HTTP_404` `bad_transition=HTTP_409`
    `template_not_found=TEMPLATE_NOT_FOUND` `template_bad_transition=TEMPLATE_BAD_TRANSITION`
    `template_no_asset=TEMPLATE_NO_ASSET` `validation_error=VALIDATION_ERROR`
- 前端：`src/constants/configStateMachine.ts` 导出
  `CONFIG_TRANSITIONS` / `CONFIG_ACTION_TARGET` / `CONFIG_DOUBLE_SIGNOFF_CATEGORIES`（`Set`）/ `CONFIG_ERROR_CODES` /
  `CONFIG_CATEGORY_SUBTYPES` / `isCategorySubtypeValid(category, subtype)` /
  `CONFIG_UI_ACTIONS`（`['submit','approve','publish','obsolete']`）/ `allowedActions(status): string[]`（= 快照转移 ∩ UI 动作，小写）

**Steps**
1. 写后端守卫测试（先红）：`tests/architecture/test_frontend_config_contract.py`
   - 两层 skipif（同 `test_frontend_state_machine_seed.py`：**包不在 ⇒ 跳过；包在但文件不在 ⇒ 失败**）
   - `test_snapshot_matches_backend`：JSON == `config_state_machine_contract()`
   - `test_snapshot_error_codes_exist_in_backend_vocabulary`：每个码 ∈ `{c["code"] for c in get_error_codes()}`
   - `test_snapshot_contains_the_transitions_the_handwritten_table_missed`：`DRAFT` 含 `OBSOLETE`、`APPROVED` 含 `OBSOLETE`（回归钉）
2. 跑 ⇒ 红（无模块/无文件）。
3. 实现 `config_contract.py` + `config_state_machine.py` 的 `NEXT_STATUS` 公开化；生成 JSON：
   `uv run python -c "import json;from pathlib import Path;from app.services.config_contract import config_state_machine_contract as c;Path('../pcs-frontend/src/constants/configStateMachine.json').write_text(json.dumps(c(),ensure_ascii=False,indent=2)+'\n')"`
4. 实现 `src/constants/configStateMachine.ts`；改 `src/mocks/configAssets.ts` 与 `src/mocks/projectTemplates.ts` **改为消费快照**（`TARGET` / 双段签 / 错误码不再手抄）。
5. 前端测试 `tests/constants/configStateMachine.test.ts`：
   - 快照转移表逐态钉死（DRAFT→`[OBSOLETE,SUBMIT]` PENDING→`[APPROVE,REJECT]` APPROVED→`[OBSOLETE,PUBLISH]` PUBLISHED→`[OBSOLETE]` OBSOLETE→`[]`）
   - `allowedActions('DRAFT')` 含 `submit`+`obsolete`
   - mock 行为对表：对每个 `(状态, 动作)` 组合，mock 端点返回目标态或 409
   - mock 吐出的错误码 ⊆ `CONFIG_ERROR_CODES` 的值集合
6. 跑后端守卫 + 前端 vitest ⇒ 绿。

---

## Task 1（`TODO-321`）治理页暴露 `DRAFT→作废` / `APPROVED→作废`

**Files**
- Modify: `pcs-frontend/src/pages/config/ProjectTemplatePage.tsx`（`ACTION_FOR_STATUS` ⇒ `allowedActions(status)`）
- Modify: `pcs-frontend/src/pages/config/AssetListPage.tsx`（同上 · 两页共用一张表 ⇒ E1）
- Modify: `pcs-frontend/tests/pages/config/ProjectTemplatePage.test.tsx`（RF-3 期望改：DRAFT 两个可点）
- Modify: `pcs-frontend/tests/pages/config/AssetListPage.flow.test.tsx`（FF-2 同改）

**Interfaces**：`allowedActions(status): string[]`（Task 0 产出）。

**Steps**
1. 改测试（先红）：RF-3 期望 DRAFT 行 `submit`+`obsolete` 可点、`approve`/`publish` 禁用；APPROVED 行 `publish`+`obsolete` 可点；OBSOLETE 全禁用。
2. 跑 ⇒ 红。
3. 两页改用 `allowedActions(status)`；`obsolete` 的按钮文案按状态分：`DRAFT/APPROVED` ⇒ 「作废」，`PUBLISHED` ⇒ 「下架」。
4. 跑前端 vitest ⇒ 绿。

---

## Task 2（`TODO-323`）mock 种子 `category` / `asset_subtype` 对齐真实语义

**Files**
- Modify: `pcs-frontend/src/mocks/seed/config.ts`
- Create: `pcs-frontend/tests/mocks/configSeedSemantics.test.ts`

**Interfaces**：`ConfigAsset.asset_subtype`（契约 `string | null`）·
`CONFIG_CATEGORY_SUBTYPES`（**AST 派生**的后端真身：类别 ⇒ 该类别真用到的子类）· `isCategorySubtypeValid(category, subtype)`。

**Steps**
1. 写测试（先红）：种子 5 行的 `category` 必须是 `CATEGORY_1..6`；`CATEGORY_1` 行 `asset_subtype='PROJECT_TEMPLATE'`；`CATEGORY_5` 行 `asset_subtype='PIPE_CLASS'`；公式/系数表/模板文件三行 `asset_subtype=null`。
2. 跑 ⇒ 红（`乙烯装置项目模板` 现为 `CATEGORY_5`；`ASME B31.3 标准数据库` 现为 `CATEGORY_1`）。
3. 改种子：
   - `乙烯装置项目模板` ⇒ `CATEGORY_1` + `asset_subtype='PROJECT_TEMPLATE'`
   - `ASME B31.3 标准数据库` ⇒ 改名 `ASME B31.3 管道等级库` + `CATEGORY_5` + `asset_subtype='PIPE_CLASS'`（「标准数据库」在 `CATEGORY_1..6` 里**没有**对应项 ⇒ 不给它造语义）
   - **补一条** `CATEGORY_5` + `PIPE_CODE_TEMPLATE` + `APPROVED`（「管号模板」）⇒ ⇒ ⇒ 5 态在 mock 通道里**验得到**
4. 跑 ⇒ 绿。

> ⚠️ **偏离原计划（实施时加固）**：原计划的判据是**手抄**的期望表 ⇒ ⇒ ⇒ 换成了
> **后端 AST 派生**的 `CONFIG_CATEGORY_SUBTYPES`（扫 `ConfigAsset(...)` 构造里的
> `category=` / `asset_subtype=` **字面量**）⇒ ⇒ ⇒ 后端改构造 ⇒ ⇒ ⇒ 快照过期
> ⇒ ⇒ ⇒ 前端测试红 ⇒ ⇒ ⇒ **不再手抄**。

---

## Task 3（`TODO-322`）`AssetListPage` 的「编辑」死 prop

**Files**
- Modify: `pcs-frontend/src/pages/config/AssetListPage.tsx`（删「编辑」按钮 + `onEdit` prop + 注释）
- Modify: `pcs-frontend/tests/pages/config/AssetListPage.test.tsx`

**Interfaces**：无（**删除** prop ⇒ 调用方不用改：全仓无调用方传 `onEdit`）。

**Steps**
1. 改测试（先红）：断言页面**没有** `asset-action-edit` 按钮。
2. 跑 ⇒ 红。
3. 删按钮 + 删 `onEdit` prop + 同步文件头注释（操作列 = 查看 / 流转四按钮 / 版本）。
4. 跑 ⇒ 绿。

---

## Task 4（`TODO-315`）`attachment_required=false` 显式被拒（产品裁决 2026-12-16）

**裁决**：`attachment_required` **恒为 True**；配置成 `false` ⇒ **422 `TEMPLATE_CONFIG_INVALID`**（「附件可选尚未实现」）。
**零迁移（列保留）/ 零契约变更 / 现有 true 路径行为不变。**

**Files**
- Modify: `pcs-backend/app/services/project_template_service.py`（`validate_config` 里**拒** `false` ⇒ 域码 `TEMPLATE_CONFIG_INVALID`）
- Modify: `pcs-backend/scripts/seed_project_templates.py`（`TPL_B_CONFIG` 的 `attachment_required` ⇒ `True`）
- Create: `pcs-backend/alembic/versions/p10_024_template_attachment_required_true.py`（**数据修复**：存量 `false` ⇒ `true`）
- Create: `pcs-backend/tests/services/test_project_template_attachment_required.py`

> ⚠️ **偏离原计划（实施时裁决）**：原计划写「在 `CustomerApprovalConfig` 上加 pydantic
> `field_validator`」⇒ ⇒ ⇒ **改成在 service 层拒** ⇒ ⇒ ⇒ 因为 pydantic 的
> `ValidationError` 会被框架翻成 `VALIDATION_ERROR` ⇒ ⇒ ⇒ **域码丢失**
> ⇒ ⇒ ⇒ 前端分不出「配置非法」与「字段缺失」⇒ ⇒ ⇒ **service 层手抛域码**
> ⇒ ⇒ ⇒ `validate_config` 是**三个入口**（`load` / `apply` / `create-update`）的
> **唯一收口** ⇒ ⇒ ⇒ 一处拒 ⇒ ⇒ ⇒ 处处拒（测试 AT-4 静态钉住这一点）。

**Steps**
1. 写测试（先红）：`default_config_json={"customer_approval":{"proxy_allowed":True,"attachment_required":False}}` ⇒
   `validate_config` 抛 `PcsError(code='TEMPLATE_CONFIG_INVALID', status=422)`，消息含「附件」。
2. 实现 service 层拒绝（`validate_config` 里判 `cfg.customer_approval.attachment_required`）。
3. 改 seed（`TPL_B_CONFIG`）+ 写迁移 `p10_024`（`down_revision='p10_023'`）—— **三处**：
   `project_templates.default_config_json` · `config_assets.content_json`（模板镜像）·
   `projects.customer_approval_attachment_required`（从非法模板抄来的 `false`；**`NULL` 不动**）。
4. 两库各跑一次 `alembic upgrade head` + `alembic check`（**独立进程**）+ 直查库确认 revision 与 `alembic_version`。
5. 跑 ⇒ 绿。

---

## 批末闸门（每批必做）

车道**逐条列名 + 写出 passed/skip 数**：`scripts/pytest_default.sh` · `scripts/pytest_pg.sh` · `scripts/pytest_e2e.sh` · `uv run pytest -m visual` · `pcs_test` 库车道
仓内闸门 **12 条**（见 `CLAUDE.md` 的 GATE-LIST）· 两库 `alembic check` 各 exit 0 · 前端 typecheck/lint/vitest + 浏览器回归（登录 200 · 各路由可达 · 控制台无 error · 无 404/5xx）
报告 ⇒ `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch7.md`；关键结论同步 `TODOS.md`（还开/已闭数）· `.wolf/STATUS.md` 刷新。

---

## 尚未解决的问题

1. **治理页可见范围**（只对 SYSTEM_ADMIN 开放 ⇒「运营」看不到）—— 本批**不做**（需产品定 ACL 口径）。
2. **「附件可选」真接线**（`proxy` 凭证字段可省）—— 本批按裁决**只拒不做**；若产品要放开 ⇒ 改 proxy 请求模型 + 定「无凭证时记什么」。
3. **`projects.customer_approval_attachment_required` 列仍无读取方**（本批裁决保留列，只保证它恒为 True）—— 将来若确认「附件恒必填」，删列需另开迁移 + SPEC 修订说明。
4. **配置资产的 `approve` 后端不查 TRANSITIONS**（`record_approval`）⇒ 前端只给 PENDING 一个入口（比后端严）—— 有意为之（少给入口），未登记为 TODO。
5. **`PENDING→REJECT` 后端允许但无端点**（`/config/assets/{id}/reject` 不存在）⇒ 前端不暴露 —— 未登记为 TODO。
6. 批 G 之外的候选项（`TODO-220` / `TODO-287` / `TODO-026` / `TODO-040` / `TODO-292` / `TODO-293` / `TODO-297` / `TODO-224`）—— **都还没写计划**。
