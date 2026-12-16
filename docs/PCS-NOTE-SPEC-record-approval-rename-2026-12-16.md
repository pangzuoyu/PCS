# SPEC 修订：项目模板配置键改名（`record_approval_config` → `record_approval`）

- **日期**：2026-12-16
- **来源**：`TODOS.md` `TODO-283①` · 裁决实施批 I（`docs/superpowers/plans/2026-12-16-ruling-implementation-batch9.md` · 裁决 **R2**）
- **性质**：**纯改名**（键名口径对齐）⇒ ⇒ ⇒ **业务语义零变化**
- **状态**：✅ **已正式修订**（`spec/` 原件已改 · 逐文件版本 bump · 逐文件版本历史行已加）

---

## 1. 为什么

`project_templates.default_config_json` 的 7 段配置键，**代码里一直叫**：

```python
# app/schemas/project_template.py::ProjectTemplateConfig
record_approval / stream_approval / numbering / customer_approval
/ signature_matrix / version_sequence / reversal_role
```

⇒ ⇒ ⇒ 而 **SPEC / 数据字典 / ADR 里叫的是旧名**（`record_approval_config` / `stream_approval_config` /
`numbering_config` / `customer_approval_config` / `signature_matrices`）
⇒ ⇒ ⇒ **看文档的人按旧名去代码里搜 ⇒ 搜不到** ⇒ ⇒ ⇒ 「这配置到底叫什么」要靠猜。

`TODO-091` 闭合时（项目模板配置落地）只改了代码侧，文档侧欠账 ⇒ ⇒ ⇒ 本次补齐。

## 2. 改名映射（配置键）

| 旧名（文档） | 新名（代码真键） | 备注 |
|---|---|---|
| `record_approval_config` | **`record_approval`** | 本次主目标 |
| `stream_approval_config` | **`stream_approval`** | 兄弟旧名 |
| `numbering_config` | **`numbering`** | 兄弟旧名 |
| `numbering_template`（**配置键语境**） | **`numbering`** | ⚠️ 同名**表** `numbering_templates` 不改 |
| `customer_approval_config` | **`customer_approval`** | 兄弟旧名 |
| `signature_matrices`（**配置键语境**） | **`signature_matrix`** | ⚠️ 同名**表** `signature_matrices` 不改 |
| `doc_no_config` | — | ❌ **无真实对应** ⇒ 从清单里**去掉** |
| `equipment_type_codes_config` | — | ❌ **无真实对应** ⇒ 从清单里**去掉** |

⚠️ **表名 / 外键一字未改**：`signature_matrices`（表）· `numbering_templates`（表）·
`numbering_template_id`（FK）⇒ ⇒ ⇒ 只改「`default_config_json` 里的配置键」语境。

## 3. 受影响文件（11 个 `spec/` 原件 · 逐个 bump + 加版本历史行）

| 文件 | 旧版本 → 新版本 | 改动处 |
|---|---|---|
| `工艺专用综合计算软件需求规格说明书 Web版 P1.md` | V1.2 → **V1.3** | 状态机分两层 / 记录批准 API / 批准流 |
| `… Web版 P2.md` | V1.4 → **V1.5** | 配置段 4 项（记录批准深度 / 物流校对深度 / 编号模板引用 / 客户代录） |
| `… Web版 P3.md` | V1.6 → **V1.7** | 物流校对门禁（`stream_approval`） |
| `… Web版 P4.md` | V1.5 → **V1.6** | 记录生命周期 |
| `… Web版 P5.md` | V1.3 → **V1.4** | 记录生命周期 |
| `… Web版 P9.md` | V1.3 → **V1.4** | 签署流程 / actions 说明 / 权限矩阵 |
| `校审层级可配置化增补规格说明书.md`（SUP-005） | V1.2 → **V1.3** | §1.0 作用域说明 |
| `两层签署与变更管理增补规格说明书.md`（SUP-007） | V1.0 → **V1.1** | 两层模型表 / §3.2 标题 / P2 改动表 |
| `PCS-DICT-005：Streams组成与物性子结构字典.md` | V1.0 → **V1.2** | §4 `default_config_json` JSON 示例（6 键 ⇒ 5 键） |
| `工艺专用综合计算软件——合并数据字典.md` | V3.0 → **V3.1** | 表10 `default_config_json` 说明（⇒ **真实 7 键**） |
| `工艺专用综合计算软件需求规格说明书 Web版开发计划.md` | V1.3 → **V1.4** | 批准深度引擎 |

**外加**：`docs/adr/0012-configurable-record-approval-depth.md` **追加**「修订记录」段（决定本身未变 · 状态仍 `accepted`）。

## 4. 生效口径（哪个名字是真的）

> **代码键为准** ⇒ `app/schemas/project_template.py::ProjectTemplateConfig` 的 7 个字段名
> （真实消费方 = `app/services/project_template_service.py`）。
> SPEC 里出现旧名 = **历史遗留**，本次已改完；此后新增文档**一律用新名**。

## 5. 影响面

- **数据库**：`default_config_json` 是 **JSONB** ⇒ ⇒ ⇒ **零 DDL / 零迁移** ⇒ ⇒ ⇒
  列注释（批 H 已对齐真实 7 键 · `p10_025`）**无需再改**。
- **API 契约**：`ProjectTemplateConfig` 的字段名**未变** ⇒ ⇒ ⇒ **零契约变化**
  ⇒ ⇒ ⇒ `check_openapi_payload_coverage.py` 基线不动。
- **前端**：前端按后端契约消费 ⇒ ⇒ ⇒ **零改动**。

## 6. 未做的事（登记）

- `default_config_json` 的 JSON 示例（DICT-005 §4）**只列了 5 键**（改名后的
  `record_approval` / `stream_approval` / `signature_matrix` / `numbering` / `customer_approval`），
  **没有编造** `version_sequence` / `reversal_role` 的示例结构（字段形状未知）⇒ ⇒ ⇒
  两键在**合并数据字典表10 说明**里已列全（真实 7 键）。
- 跨文档的**版本引用**（如「P3 V1.6」「SPEC-P1」）**未同步** ⇒ ⇒ ⇒ 本次是纯改名，
  内容语义未变 ⇒ ⇒ ⇒ 版本引用指的是**内容版本**，不因改名而失效。
