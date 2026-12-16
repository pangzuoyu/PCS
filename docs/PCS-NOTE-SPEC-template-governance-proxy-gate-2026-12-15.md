# PCS-NOTE — 模板治理面（运营角色 / 状态词表）与**客户批准代录闸**的 SPEC 修订登记（2026-12-15 · 裁决实施批 E）

> **日期**: 2026-12-15
> **触发**: `TODOS.md` **TODO-206**（模板挂进配置治理层 · 状态单一真相源）
> · **TODO-219**（Jinja2 `select_autoescape` ⇒ 连带删 `sast_exemptions.json` 的 B701 豁免）
> · `customer_approval` 代录闸（`projects.customer_approval_proxy_allowed` **写而不读**）
> · 实施计划 `docs/superpowers/plans/2026-12-15-ruling-implementation-batch5.md`
> **人裁**: 2026-12-15 会话内 **4 条产品口径**（E1–E9）⇒ ⇒ ⇒ **不得由实现代裁**
> **代码载体**: `pcs-backend/app/services/project_template_service.py`（`ProjectTemplateGovernance`）·
> `pcs-backend/app/api/v1/project_templates.py` · `pcs-backend/app/services/deliverable/proxy.py` ·
> `pcs-backend/app/services/template_service.py` ·
> `pcs-backend/alembic/versions/p10_023_project_template_config_asset.py`
> **影响范围**: 模板的读面（列表）/ 写面（建 + 4 个转移端点）· 交付物代录端点 · 模板渲染
> **状态**: 已落代码并测试

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

项目模板此前**只能靠 seed 建**（`scripts/seed_project_templates.py` 直接写 PUBLISHED）
⇒ ⇒ ⇒ 没有建 / 提交 / 审批 / 发布 / 下架的运营流程 ⇒ ⇒ ⇒ 模板的**状态**是一套
**自己的 3 值词表** ⇒ ⇒ ⇒ 与公司级配置资产的 **5 态**分叉 ⇒ ⇒ ⇒ 两套状态机。

⇒ 本批把模板挂进配置治理层（**单一真相源 = `config_assets.status`**），
运营角色收敛为 **SYSTEM_ADMIN 一人全权**（SPEC 原表写的是「工艺负责人 → 审核角色 → 审定角色」），
并把**「客户批准代录」的项目级开关**真正接上（此前该列**写而不读**）。

---

## 1. 改了什么

### 1.1 模板的运营角色（⚠️ **与 SPEC 冲突 ⇒ 本条即修订**）

SPEC《需求规格说明书 Web版 P2》§3.2.1「审批流程」表：

| 资产类别 | 提交人 | 审核 | 审定 |
|---|---|---|---|
| CATEGORY_1（**项目模板**） | 工艺负责人 | 审核角色 | 审定角色 |

**修订 ⇒ 落地口径 = SYSTEM_ADMIN 一人全权 · 一次一转移**：

| 端点 | 允许角色 | 转移 |
|---|---|---|
| `POST /api/v1/project-templates` | SYSTEM_ADMIN | 建 ⇒ **DRAFT**（+ 资产 + v1 版本） |
| `POST /api/v1/project-templates/{id}/submit` | SYSTEM_ADMIN | DRAFT → PENDING |
| `POST /api/v1/project-templates/{id}/approve` | SYSTEM_ADMIN | PENDING → APPROVED |
| `POST /api/v1/project-templates/{id}/publish` | SYSTEM_ADMIN | APPROVED → PUBLISHED |
| `POST /api/v1/project-templates/{id}/obsolete` | SYSTEM_ADMIN | → OBSOLETE |

⚠️ **为什么一次只做一次转移** —— 合并转移（submit+approve+publish 一个端点）
⇒ ⇒ ⇒ 审计**断链**（只留一条 ⇒ 看不见中间态）⇒ ⇒ ⇒ 本批**一次一转移**。

⚠️ **CATEGORY_1 仍是单层审批** —— 不触发 `CATEGORY_2` 的双段签
⇒ ⇒ ⇒ `approve` 一次即 APPROVED。

### 1.2 模板的状态词表（3 值 → 5 态 · **单一真相源**）

| | 改前 | 改后 |
|---|---|---|
| `project_templates.status` | 自有 3 值（DRAFT / PUBLISHED / OBSOLETE）+ CHECK `ck_project_templates_status` | **5 态**（DRAFT / PENDING / APPROVED / PUBLISHED / OBSOLETE）+ 同名 CHECK |
| 真相源 | **模板自己** | **`config_assets.status`** ⇒ ⇒ ⇒ `project_templates.status` 降为**镜像列** |
| 迁移 | — | `p10_023`：放宽 CHECK + 给存量模板各建 1 资产 + 1 `config_versions` v1 + 回填 `asset_id` |

⚠️ **镜像列必须同事务双写** —— 与仓内既有先例（`pipe_classes.status` ↔ `ConfigAsset.status`）同款。

⚠️ **旧 3 值全在 5 态里** ⇒ ⇒ ⇒ **无需改任何存量数据**。

⚠️ **`asset_subtype='PROJECT_TEMPLATE'` 无 CHECK** ⇒ ⇒ ⇒ 加取值**不需要迁移**。

### 1.3 客户批准代录闸（`customer_approval.proxy_allowed`）

`projects.customer_approval_proxy_allowed` 此前**只有写、没有读** ⇒ ⇒ ⇒
「项目说客户批准不许代录」**没有任何效果**。

| 项目配置 | 代录结果 |
|---|---|
| `FALSE` | **403 `PROXY_NOT_ALLOWED`** |
| `NULL`（未配置） | **放行**（fail-open ⇒ ⇒ ⇒ 存量项目**行为不变**） |
| `TRUE` | 放行 |

⚠️ **闸落 service 层**（`record_customer_approval_proxy`）⇒ ⇒ ⇒ **端点零改动**
⇒ ⇒ ⇒ **契约零变化**（403 已在既有 `WORKFLOW_ERRORS` 映射里）。

⚠️ **闸只接 `proxy_allowed`** —— `customer_approval_attachment_required`
**本批不接**：代录路径上凭证附件**恒为必填**（请求体必填字段）⇒ ⇒ ⇒ 那个开关
**恒真** ⇒ ⇒ ⇒ 接它等于「改了请求模型、越出本批范围」⇒ ⇒ ⇒ 登记「无消费者」待清。

⚠️ **位置 = 版本校验之后 · 设计人检查之前** ⇒ ⇒ ⇒ 最便宜的一步先做
⇒ ⇒ ⇒ 不浪费二次认证（LDAP）往返。

### 1.4 `TODO-219`：模板渲染的转义口径

`TemplateService.render` 的 Jinja2 `Environment` 此前 **autoescape 恒关**
⇒ ⇒ ⇒ 模板里的上下文值**不转义** ⇒ ⇒ ⇒ 而该服务的可达性当时为零
⇒ ⇒ ⇒ 仓里挂了**一条 SAST 豁免**（B701 · `scripts/sast_exemptions.json`）。

**修订 ⇒ 按「模板文件扩展名」判**：

| 模板文件 | autoescape | 理由 |
|---|---|---|
| `.html` / `.htm` / `.xml` | **开** | 产出**就是** HTML/XML |
| `.j2` / `.txt` | **关** | Jinja **源文件** ⇒ ⇒ ⇒ 存量断言（`P&ID Report`）**仍过** |

⇒ ⇒ ⇒ **豁免已删**（`scripts/sast_exemptions.json` 现为 0 条）⇒ ⇒ ⇒ SAST 闸绿。

### 1.5 评审修复（4 条 HIGH · 批内必修）

| 编号 | 问题 | 处置 |
|---|---|---|
| **H1** | `ConfigStateMachine.record_approval` **自己不看当前状态** ⇒ ⇒ ⇒ DRAFT 直接 approve 会**跳级**成 APPROVED | 在 `ProjectTemplateGovernance.transition` 内加一道**本地闸**（读 `TRANSITIONS` 表，不改状态机）⇒ DRAFT→approve ⇒ 409 `TEMPLATE_BAD_TRANSITION` |
| **H2** | `_flatten_bedd_defaults` 收到的是 **pydantic 模型**而不是 dict ⇒ ⇒ ⇒ `isinstance(document, dict)` 恒假 ⇒ ⇒ ⇒ **BEDD 默认值整段丢失**（静默） | 接受 `model_dump()` 后再摊平；形状仍是 `{"分组.字段": 值}` |
| **H3** | seed 脚本**直接写** `ProjectTemplate(...)` ⇒ ⇒ ⇒ **不建配置资产** ⇒ ⇒ ⇒ `asset_id IS NULL` ⇒ ⇒ ⇒ 治理端点一律 409 `TEMPLATE_NO_ASSET` ⇒ ⇒ ⇒ 模板**永远不可运营** | seed 改走治理层路径（`create_with_config_asset` / `ensure_config_asset`）⇒ 资产 + 版本 + `asset_id` 同事务落库 ⇒ 三处状态一致 |
| **H4** | 迁移回填若用「(name, current_version) 文本匹配」⇒ ⇒ ⇒ **同名同版本的两个模板会共用一个资产** | 资产 / 版本主键改用 `md5('pcs:tpl-asset:' \|\| template_id::text)::uuid` **派生** ⇒ 模板 ↔ 资产**严格 1:1** |

⚠️ **H4 的副产物** —— 建模板时**同名 ⇒ 409 `TEMPLATE_NAME_DUPLICATE`**（建之前查重）
⇒ ⇒ ⇒ 运营侧「同名不同 id」的模板（列表里分不清）被堵在源头。

---

## 2. 为什么

- **两套状态机 = 迟早分叉**：模板的 3 值词表与配置资产的 5 态并存 ⇒ ⇒ ⇒
  谁能发布模板、谁能下架模板**全未定** ⇒ ⇒ ⇒ 模板**永远只能靠 seed 造**。
- **「写而不读」的列比没有列更坏**：`customer_approval_proxy_allowed` 让人以为
  「关掉就生效」⇒ ⇒ ⇒ 实际**关不掉** ⇒ ⇒ ⇒ 风险敞口被**掩盖**。
- **豁免不许囤积**：B701 那条豁免的理由（"不可达"）在 autoescape 打开后**失效**
  ⇒ ⇒ ⇒ 必须删（C2）⇒ ⇒ ⇒ 且「产出可能是 HTML」这件事已由本批的扩展名口径**定死**。

---

## 3. 契约（新增 / 变更）

| 端点 | 状态码 | 响应模型 | 备注 |
|---|---|---|---|
| `POST /api/v1/project-templates` | **201** | `ProjectTemplateSummary` | 建 ⇒ DRAFT |
| `POST /api/v1/project-templates/{id}/submit` | 200 | `ProjectTemplateSummary` | |
| `POST /api/v1/project-templates/{id}/approve` | 200 | `ProjectTemplateSummary` | |
| `POST /api/v1/project-templates/{id}/publish` | 200 | `ProjectTemplateSummary` | |
| `POST /api/v1/project-templates/{id}/obsolete` | 200 | `ProjectTemplateSummary` | |
| `POST /api/v1/deliverables/{id}/customer-approval/proxy` | **403**（新增分支） | 既有错误信封 | `PROXY_NOT_ALLOWED` |

⚠️ **响应一律命名模型** —— `scripts/check_openapi_payload_coverage.py` 的裸字段
棘轮**恰好顶满**（71）⇒ ⇒ ⇒ 任何新增的**裸 object** 端点**立刻爆**
⇒ ⇒ ⇒ 故复用 `ProjectTemplateSummary`；请求体的 `default_config` / `checklist` /
`bedd_defaults` 也**全部用命名模型**（`ProjectTemplateConfig` /
`ProjectTemplateChecklistConfig` / `BeddDocument`）⇒ ⇒ ⇒ **裸字段数不变**（仍 71）。

⚠️ **清单条目的 schema 带 `ProjectTemplate` 前缀** —— 仓里**已有一个同名领域**
（`ChecklistItemCreate` / `ChecklistItemOut` / `ChecklistItemPut` ⇒ **清单模块**的行）
⇒ ⇒ ⇒ 若本批的条目 schema 也叫 `ChecklistItem` ⇒ ⇒ ⇒ 生成契约里多一个**同名 schema**
⇒ ⇒ ⇒ 前端 `src/types/checklist.ts` 里**手写的** `ChecklistItem` 与它同名
⇒ ⇒ ⇒ 前端「同名手写类型**棘轮**」（`tests/types/no_handwritten_result_types.test.ts`）
当场红 ⇒ ⇒ ⇒ ⇒ 两者是**不同领域** ⇒ ⇒ ⇒ 故必须带前缀。

### 错误码

| 码 | 状态 | 何时 |
|---|---|---|
| `PROXY_NOT_ALLOWED` | 403 | 项目 `customer_approval_proxy_allowed = FALSE` |
| `TEMPLATE_BAD_TRANSITION` | 409 | 非法状态转移（如 DRAFT 直接 publish） |
| `TEMPLATE_NO_ASSET` | 409 | 模板没有配置资产（迁移前建的存量模板） |
| `TEMPLATE_NOT_FOUND` | 404 | 模板不存在 |
| `TEMPLATE_NAME_DUPLICATE` | 409 | **同名模板**已存在（建模板时查重） |
| `TEMPLATE_CONFIG_INVALID` | 422 | 模板配置不合法（既有） |
| `ROLE_FORBIDDEN` | 403 | 角色不是 SYSTEM_ADMIN（既有域码） |

---

## 4. **不改**什么

- **不改 `spec/` 原件** —— 本文即登记。
- **不改代录端点的请求模型** —— 凭证附件**恒必填** ⇒ ⇒ ⇒ `attachment_required` 无消费者。
- **不改前端** —— 新端点走通用错误信封；浏览器回归时确认错误提示可见。
- **不接 `TemplateService.render` 的端点** —— 它仍**无可达端点**（本批不给它接）。
- **不清理存量 `config_assets` 垃圾行**（`pcs` 库 1276 条多为 `asset-<uuid>`）⇒ 登记待清。

---

## 5. 留痕与后续

| 登记项 | 说明 |
|---|---|
| `attachment_required` 无消费者 | 代录路径恒真 ⇒ 待清 |
| 模板运营**无前端入口** | 新端点只有 API ⇒ 前端治理台待做 |
| 存量 `config_assets` 垃圾行 | `pcs` 1276 条（多为 `asset-<uuid>`）⇒ 不在本批范围 |
| `AssetResponse` 无 `asset_subtype` | 前端分不出资产子类 ⇒ 待补 |
| **模板的「谁来运营」** | 本次收敛到 SYSTEM_ADMIN ⇒ 若将来要「工艺负责人 + 管理员」双段签 ⇒ 需**再裁一次**并更新本文 |
