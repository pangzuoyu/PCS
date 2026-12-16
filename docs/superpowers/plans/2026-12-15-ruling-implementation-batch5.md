# 裁决实施批 E —— **配置面批**（`TODO-206` + `customer_approval` 代录闸 + `TODO-219`）

> 前置：裁决实施批 **A/B/C/D 已落地并过批末闸门**（`TODO-240` 已闭 · `p10_022` = head）
> 人裁：2026-12-15 会话内 **4 条产品口径**（见下表 E1–E9）⇒ **不得由实现代裁**

## 目标

1. **`TODO-206`**：模板（`project_templates`）挂进配置治理层 ⇒ **状态单一真相源** +
   **建/发布/下架**端点（此前发布**只有 seed** 能做）。
2. **代录闸**：`customer_approval` 配置**真正约束**代录（今天**写而不读** ⇒ 代录闸完全没接）。
3. **`TODO-219`**：模板渲染转义口径落地 ⇒ **连带删** `sast_exemptions.json` 那条豁免（否则 SAST 闸 C2 红）。

## 关键裁决

| # | 裁决 | 理由 | 若错的代价 |
|---|---|---|---|
| **E1** | **单一真相源 = `ConfigAsset.status`**（`ConfigStatus` 5 态）；`project_templates.status` 降为**镜像列**（PipeClass 同款先例：**双写必须同事务**） | 仓内既有先例 = `pipe_classes.status` ↔ `ConfigAsset.status` 镜像列 + `ConfigStateMachine` 驱动 | 保留两套状态机 ⇒ 分叉 |
| **E2** | 模板资产 = `category='CATEGORY_1'` + `asset_subtype='PROJECT_TEMPLATE'`（spec SUP-001：项目模板 = CATEGORY_1 · 单层审批 ⇒ 不触发 CATEGORY_2 双段签） | spec 口径 | 类别错 ⇒ 审批流错 |
| **E3** | 运营 = **SYSTEM_ADMIN 一人全权** ⇒ 4 个转移端点 `submit/approve/publish/obsolete`，**一次一转移**（不合并 ⇒ 审计留痕完整） | 人裁 | 合并转移 ⇒ 审计断链 |
| **E4** | ⚠️ **E3 与 SPEC SUP-001「CATEGORY_1 单层审批（**工艺负责人**）」不一致** ⇒ **登记 SPEC 修订**（不改 `spec/` 原件） | 人裁优先于 spec ⇒ 但必须留痕 | 不登记 ⇒ 契约漂移 |
| **E5** | **存量回填**：迁移给存量模板各建 1 资产 + 1 `ConfigVersion` v1 + 回填 `asset_id`（`pcs` 库 **2 行** PUBLISHED · `pcs_test` **0 行**） | 迁移里做 ⇒ 两库同态 | 不回填 ⇒ 老模板永远无资产、状态无处可查 |
| **E6** | 代录闸**只接 `proxy_allowed`**（`False` ⇒ **403**）；**NULL = 未配置 ⇒ 允许**（fail-open · 保存量行为）；**`attachment_required` 不接**（代录路径**恒真** —— 凭证附件是请求体必填）⇒ 登记「无消费者」待清 | 人裁 + 恒真事实 | 接 `attachment_required` ⇒ 要改请求模型（附件可空）⇒ 越界 |
| **E7** | 闸落 **service 层**（`record_customer_approval_proxy`）⇒ 端点层零改动 ⇒ **契约零变化**（403 已在 `WORKFLOW_ERRORS`） | 仓规：语义校验全在 service | 落端点 ⇒ 旁路 |
| **E8** | `TODO-219` 口径 = **产出可能是 HTML** ⇒ `select_autoescape(enabled_extensions=("html","htm","xml"))` 按**模板文件扩展名**判 ⇒ `.j2`/`.txt` **不转义**（存量断言 `P&ID Report` 仍过）· `.html` **转义** | 人裁 | 全局转义 ⇒ `P&ID` → `P&amp;ID` ⇒ 存量断言红 |
| **E9** | 豁免**必须删**（`scripts/sast_exemptions.json` 的 B701 条目）⇒ 关 `TODO-219` | 豁免不许囤积（C2） | 留着 ⇒ C2 红 |

## 事实（实测 · 2026-12-15）

- `project_templates.status` = 3 值 + CHECK `ck_project_templates_status`（`p10_006` 建）·
  枚举 `ProjectTemplateStatus`（**8 处引用**：model 1 · service 2 · seed 2 · tests 2 · enums 1）
- `ConfigAsset` 5 态机 + **端点齐全**（`submit/approve/publish/obsolete` · `app/api/v1/config.py`）
- `asset_subtype` **无 CHECK** ⇒ 加 `PROJECT_TEMPLATE` **不需迁移**（只加索引已有）
- 模板**只有 GET 列表 + apply** 两个端点 ⇒ **没有建模板端点** ⇒ 模板只能 seed 出来
- `projects.customer_approval_proxy_allowed` / `_attachment_required` 两列**写而不读**（全仓只有模板 apply 处写）
- `TemplateService.render` **无任何端点可达**（`app/` 零调用方）⇒ ⚠️ 本批**不给它接端点**
- 存量：`pcs` 1276 资产（全 CATEGORY_1，多为 `asset-<uuid>` 垃圾行 · **不在本批范围**）· 2 模板 PUBLISHED ·
  `pcs_test` 34 资产 / 0 模板 · 两库 `p10_022`

## 任务

### Task 0 · `TODO-141`：`strict_client` 全量迁移（棘轮 102 → 0）

> 上轮（批 2 · Task 8）已迁 **9** 个（物流家族）⇒ 剩 **102** 个文件仍用 `client`。
> ⚠️ `client` 会**自动补授权** ⇒ ⇒ ⇒ 「端点缺项目守卫」的缺陷在它上面**测不出来**（恒绿）。

- **改法**（照那 9 个文件的先例）：① 文件内 `client` fixture 形参 → `strict_client`
  （**含 helper 函数的形参**）⇒ ② 删 `# client-ok:` 标记 ⇒ ③ **项目作用域**端点
  ⇒ 显式 `grant_actor_project(<token 的 sub>, <project_id>)`（默认角色 `DESIGNER`
  = 与 auto-grant **同角色** ⇒ 角色类断言行为不变）
- ⚠️ **多主体文件不迁**（上轮裁决：一把梭授权会把「A 看不见 B」的断言改掉）⇒ 逐文件判断
- ⚠️ **不许改断言 / 不许改端点 / 不许改守卫** ⇒ 只许「改名 + 补授权」⇒ 红了先怀疑自己
- **保留 `client` 的**：自动补授权语义**本身**的用例（`test_client_fixture_usage_guard.py` ·
  `test_client_auto_grant.py` · `test_strict_client_fixture.py`）⇒ 保留 `# client-ok:` 理由
- 棘轮 `CLIENT_FILE_BASELINE`：**每迁一个降 1** ⇒ 终值 = 剩余用 `client` 的文件数

### Task 1 · 迁移 + ORM（`p10_023`）

- **Create** `pcs-backend/alembic/versions/p10_023_project_template_config_asset.py`
  - `up`：① 删 CHECK `ck_project_templates_status` ⇒ 加 5 值 CHECK
    （`DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE` ⇒ **旧 3 值全在 5 态里 ⇒ 无需改数据**）
    ② **回填**：`project_templates.asset_id IS NULL` 的行 ⇒ 插 `config_assets`
    （`CATEGORY_1` / `PROJECT_TEMPLATE` / `name` / `current_version=version` / `status=模板 status` /
    `content_json=default_config_json`）+ 插 `config_versions`（`v1` · 内容镜像 · 同 status）+ 回填 `asset_id`
  - `down`：删 `asset_subtype='PROJECT_TEMPLATE'` 的资产 ⇒ 恢复 3 值 CHECK
- **Modify** `app/models/config_domain.py`：`ProjectTemplate.status` 注释改「**ConfigAsset.status 镜像列**（同事务双写）」
- **Modify** `app/core/enums.py`：**删** `ProjectTemplateStatus`（⇒ 单一真相源）· 8 处引用改 `ConfigStatus`
- **Modify** `app/services/project_template_service.py`（:150 · :227）+ `scripts/seed_project_templates.py`（:277/:289）
  + `tests/api/v1/test_project_template_defaults_api.py` + `tests/api/v1/test_project_wizard_api.py`
- **重生成** `pcs-backend/docs/schema_compact_orm.md`（不改 ⇒ 默认车道红）
- 验证：两库 `alembic upgrade head` ⇒ **各跑一次** `alembic check`（**独立进程** · 退出码 **255** 不是 1）
  ⇒ **直查库**确认 revision + 回填行数（`pcs` 2 行 · `pcs_test` 0 行）

### Task 2 · 模板治理 service + 端点

- `app/services/project_template_service.py`
  - `create_with_config_asset(db, *, name, industry, default_config_json, version, checklist_json,
    unit_system, bedd_defaults_json, actor) -> ProjectTemplate`
    （建 `ProjectTemplate`（**DRAFT**）+ `ConfigAsset`（**DRAFT**）+ `ConfigVersion` v1 + 审计 `CONFIG_ASSET_CREATED`）
  - `transition(db, *, template_id, action: ConfigTransition, actor) -> ProjectTemplate`
    （`ConfigStateMachine.transition` ⇒ **同事务镜像** `template.status = asset.status`；
    非法转移 ⇒ 409 `TEMPLATE_BAD_TRANSITION`；模板无资产 ⇒ 409 `TEMPLATE_NO_ASSET`）
- `app/api/v1/project_templates.py`
  - `POST /project-templates`（SYSTEM_ADMIN · 建 ⇒ DRAFT）
  - `POST /project-templates/{template_id}/{submit|approve|publish|obsolete}`（SYSTEM_ADMIN）
  - ⚠️ **响应必须命名模型**（裸字段棘轮已顶满 71）⇒ **复用 `ProjectTemplateSummary`**（含 `template_id`/`status`）⇒ 契约零新增裸字段
- 测试：`tests/api/v1/` 新文件 ⇒ **必须 `strict_client`**（`client` 把项目守卫 mock 成永远 True；`strict_client` 需显式 `grant_actor_project`）

### Task 3 · 代录闸（`customer_approval`）

- `app/services/deliverable/proxy.py::record_customer_approval_proxy`：
  读 `Project.customer_approval_proxy_allowed` ⇒ **`False`** ⇒ `PcsError` **403** `PROXY_NOT_ALLOWED`
  ⇒ 位置：**版本校验之后 · 设计人检查之前**（最便宜 ⇒ 不浪费二次认证往返）
  ⇒ `None`（未配置）⇒ **放行**
- `app/api/v1/deliverables.py`：**不改**（403 已在 `WORKFLOW_ERRORS` ⇒ 契约零变化）
- 测试：`proxy_allowed=False` ⇒ 403 · `NULL` ⇒ 仍可代录（存量用例不变 ⇒ 回归即证据）
- 前端：**不改**（走通用错误信封）⇒ 浏览器回归时**确认错误提示可见**

### Task 4 · `TODO-219` + 留痕收口

- `app/services/template_service.py`：`autoescape` 按**模板文件扩展名**判
  （`select_autoescape(enabled_extensions=("html","htm","xml"))`）⇒ `.html` 转义 · `.j2`/`.txt` 不转义
  ⇒ ⚠️ **bandit 不再报 B701** ⇒ `scripts/sast_exemptions.json` **删该条目** ⇒ `scripts/check_sast.py` C1/C2 绿
- `TODOS.md`：闭 `TODO-206` · `TODO-219` ⇒ 登记新开条目
  （① `attachment_required` 无消费者 ② 模板运营**无前端入口** ③ 存量 `config_assets` 垃圾行 ④ `AssetResponse` 无 `asset_subtype`）
- `docs/PCS-NOTE-SPEC-*.md`：**登记 SPEC 修订**（E4 审核角色 · 状态词表 · 代录闸）⇒ **不改 `spec/` 原件**
- `docs/architecture/module-dependencies.md` 重生成（若新增模块）

## 全局约束

- **TDD**：每个任务先写测试 ⇒ 看它红 ⇒ 再写实现
- 不改生产守卫求绿 · 不碰 `spec/` 原件 · **不 push** · 不用 `git checkout --detach`
- 改 ORM 列 ⇒ **重生成** `docs/schema_compact_orm.md`；改契约 ⇒ 滚 `openapi-baseline.json`
- **批末闸门**：五条车道**逐条列名 + 跑没跑 + 多少 passed**（PG 与 E2E **串行**）· 仓内 12 条闸门 · 两库 `alembic check` 各一次（独立进程 + 直查库）· 前端 typecheck/lint/vitest + 浏览器回归
- 报告落 `.gstack/qa-reports/`（gitignored）⇒ **关键结论同步进 `TODOS.md`**
