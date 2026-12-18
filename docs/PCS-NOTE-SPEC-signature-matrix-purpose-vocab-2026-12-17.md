# SPEC 修订说明 · 签署矩阵 `version_purpose` 归一到 13 值版本目的词表

> **状态**：🟡 **待人核**（**本批唯一硬阻塞** · 核完才允许上线迁移）
> **日期**：2026-12-17（实测数据 2026-12-18）
> **依据**：`docs/ce-decisions/2026-12-17-open-item-rulings.md`（裁决 **A2** + 实施参数 **P3** · 人裁于 2026-12-17）
> **计划**：`docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`（Task 0）
> **不改 `spec/` 原件** ⇒ 本文件即 SPEC 修订载体。

---

## 1 · 为什么要归一（**问题**）

`signature_matrices.version_purpose` 今天是**自由字符串**（`String(40)` · **无 CHECK 约束**）⇒
⇒ ⇒ 矩阵侧与交付物侧是**两套不相干的词表**：

| 侧 | 今天的词表 | 权威源 |
|---|---|---|
| **矩阵侧**（`signature_matrices`）| `DESIGN` / `PUBLISHED` / `DRAFT` | **无**（历史遗留）|
| **交付物侧**（`deliverables` / `deliverable_versions`）| **13 值**（`ISSUED_FOR_*` 等）| `app/services/revision_sequence.py` + `app/schemas/deliverable_write.py` |

⇒ ⇒ ⇒ 而今天的闸**只比 `doc_type`**（`app/services/deliverable/issue.py::_assert_matrix_scope`）
⇒ ⇒ ⇒ `version_purpose` **只描述、不判定** ⇒ ⇒ ⇒ **两列留着骗人**。

**裁决 A2**：`version_purpose` 要么**约束**，要么**降级为描述字段** ⇒ ⇒ ⇒ 裁决选**约束**
⇒ ⇒ ⇒ 签发闸加**第二道比对**：`matrix.version_purpose == deliverable.version_purpose`。
⇒ ⇒ ⇒ **加比对 ⇒ 存量矩阵的旧值会被全部拦死** ⇒ ⇒ ⇒ **必须先归一**（P3）。

## 2 · 13 值词表（**权威源** · 不改）

`app/services/revision_sequence.py:76-107`：

| 段 | 值 |
|---|---|
| **ALPHA（4）** | `INTER_DISCIPLINE_CHECK` · `INTERNAL_REVIEW` · `CUSTOMER_REVIEW` · `RE_CUSTOMER_REVIEW` |
| **FORMAL（6）** | `ISSUED_FOR_DESIGN` · `ISSUED_FOR_PURCHASE` · `ISSUED_FOR_CONSTRUCTION` · `ISSUED_FOR_USE` · `ISSUED_FOR_BID` · `ISSUED_FOR_CHANGE` |
| **特殊（3）** | `AS_BUILT`（走普通数字 rev）· `INFORMATION_ONLY`（rev 加 `-INFO`）· `VOID`（**不产版** ⇒ 走作废路径）|

⚠️ `ISSUED_FOR_CHANGE` **本就在 13 值里**（变更单用途）⇒ ⇒ ⇒ **不改**。

## 3 · 存量现状（**2026-12-18 实测** · 两库各一进程 · **只读**）

| 库 | `signature_matrices` 行数 | 取值分布 | `deliverables` | `deliverable_versions` | `project_signature_matrix_bindings` |
|---|---|---|---|---|---|
| `pcs`（开发）| **2** | `DRAFT` ×1 · `PUBLISHED` ×1 | **0** | **0** | **0** |
| `pcs_test` | **2** | `DRAFT` ×1 · `PUBLISHED` ×1 | **0** | **0** | **0** |

两库的 2 行**完全相同**（同 `matrix_id` ⇒ 确定性种子）：

| `matrix_name` | `module` | `doc_type` | `status` | `version_purpose` | 来源工厂 |
|---|---|---|---|---|---|
| `TPL_SIGNATURE_MATRIX` | `RECORD` | `RECORD` | `ACTIVE` | **`DRAFT`** | `app/services/project_template_service.py:534` |
| `DEFAULT_RECORD_3_LEVEL` | `RECORD` | `RECORD` | `ACTIVE` | **`PUBLISHED`** | `app/services/signature_matrix_service.py:874` |

### ✅ 关键事实（**降低核的难度** · 但**不改结论**）

1. **存量爆炸半径 = 0** —— 签发闸 `_assert_matrix_bound`（`issue.py:438`）要求
   `project_signature_matrix_bindings` 有对应行 ⇒ ⇒ ⇒ **绑定数 = 0** ⇒ ⇒ ⇒
   **今天这两个矩阵谁都签不了** ⇒ ⇒ ⇒ 归一**不会打断任何在跑的流程**。
2. **两库都没有 `deliverables` / `deliverable_versions` 行** ⇒ ⇒ ⇒ 交付物侧**无存量**。
3. ⇒ ⇒ ⇒ 但**矩阵目的从「描述」变「判定」**（裁决 A2）⇒ ⇒ ⇒ **归一后的取值决定了未来绑定能签什么**
   ⇒ ⇒ ⇒ ⇒ **映射选错 ⇒ 未来签发被 409 拦死** ⇒ ⇒ ⇒ ⇒ **该核还是要核**。

## 4 · 完整映射表（**逐条人核**）

P3 已给 4 条映射。**下面每一行都需要「核字」（人名 + 日期）** ⇒ ⇒ ⇒ **没核字的行不许进迁移**。

| # | 旧值 | → 新值 | 依据 | 影响面 | **核字** |
|---|---|---|---|---|---|
| **M1** | `DESIGN` | `ISSUED_FOR_DESIGN` | P3 | 矩阵（`scripts/seed_e2e_flows.py:709` 建 `E2E_FLOWS_RECORD_3_LEVEL`）+ 交付物侧（`:759`）+ 测试 2 处 | ⬜ 待核 |
| **M2** | `PUBLISHED` | `ISSUED_FOR_USE` | P3 | 矩阵（`app/services/signature_matrix_service.py:874` 建 `DEFAULT_RECORD_3_LEVEL`）+ 测试 6 处 | ⬜ 待核 |
| **M3** | `DRAFT` | `INFORMATION_ONLY` | P3 | 矩阵（`app/services/project_template_service.py:534` 建 `TPL_SIGNATURE_MATRIX` + `scripts/seed_project_templates.py:227`）+ 测试 2 处 | ⬜ 待核 |
| **M4** | `ISSUED_FOR_CHANGE` | `ISSUED_FOR_CHANGE`（**不改**）| P3 | 已是 13 值 | ⬜ 待核（确认「不改」）|
| **M5** | 其余 9 个 13 值 | **不改** | 已是 13 值 | — | ⬜ 待核（确认「不改」）|

### ⚠️ M3 的语义风险（**必须单独裁决**）

`DRAFT → INFORMATION_ONLY` ⇒ ⇒ ⇒ 该矩阵绑定的项目**只能签 `INFORMATION_ONLY` 的交付物**
⇒ ⇒ ⇒ 而 `INFORMATION_ONLY` 的 rev 是 **`N-INFO`**（`revision_sequence.py:229`）
⇒ ⇒ ⇒ ⇒ **与今天的正式数字 rev 形状不同** ⇒ ⇒ ⇒ ⇒ 且**签不出** `ISSUED_FOR_CONSTRUCTION` 等正式版。

⇒ ⇒ ⇒ **人核时要回答**：**`TPL_SIGNATURE_MATRIX`（模板派生的记录级签署矩阵）到底该绑哪个版本目的？**
⇒ ⇒ ⇒ ⚠️ 它 `module=RECORD` / `doc_type=RECORD`（**计算书**）⇒ ⇒ ⇒ 而 P1 给的
`ISSUED_FOR_USE` 是给**新**的 `module=EQUIP` / `doc_type=EQUIP_LIST` 矩阵的 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **旧矩阵的用途与新矩阵的用途不是一回事** ⇒ ⇒ ⇒ ⇒ **不许直接照抄 P3**。

### ⚠️ M2 的语义风险

`PUBLISHED → ISSUED_FOR_USE` ⇒ ⇒ ⇒ 该矩阵绑定的项目**只能签 `ISSUED_FOR_USE`**
⇒ ⇒ ⇒ ⇒ **签不出** ALPHA 段的（`INTERNAL_REVIEW` 等）⇒ ⇒ ⇒ ⇒ 也签不出 `AS_BUILT`。
⇒ ⇒ ⇒ 人核时要回答：**记录级计算书的「已发布」矩阵，要不要覆盖多个版本目的？**
⇒ ⇒ ⇒ ⇒ ⚠️ 若要 ⇒ ⇒ ⇒ ⇒ 需要**多矩阵 + 一模块多目的**（与现行
`UniqueConstraint(project_id, module)` 冲突 ⇒ ⇒ ⇒ ⇒ **待裁** ⇒ ⇒ ⇒ ⇒ 已登记为批 2 未解问题 #2）。

## 5 · 旧值出现的**全部**位置（**代码工厂 + 测试** · 2026-12-18 全仓扫）

> 扫法：`app/` + `scripts/` + `tests/` 全文找 `version_purpose = "DRAFT|PUBLISHED|DESIGN"`。
> ⇒ ⇒ ⇒ **共 5 处生产/脚本 + 10 处测试**（计划原先只列了 4 处 ⇒ ⇒ ⇒ **本表为准**）。

### 5.1 生产 / 脚本（**会写库**）

| # | 位置 | 侧 | 现值 | 建议新值 |
|---|---|---|---|---|
| ① | `app/services/project_template_service.py:534` | **矩阵** | `DRAFT` | `INFORMATION_ONLY`（**待 M3 裁决**）|
| ② | `app/services/signature_matrix_service.py:874` | **矩阵** | `PUBLISHED` | `ISSUED_FOR_USE`（**待 M2 裁决**）|
| ③ | `scripts/seed_project_templates.py:227` | **矩阵** | `DRAFT` | 同 ① ⚠️ **计划原先漏了此处** |
| ④ | `scripts/seed_e2e_flows.py:709` | **矩阵**（`E2E_FLOWS_RECORD_3_LEVEL`）| `DESIGN` | `ISSUED_FOR_DESIGN` |
| ⑤ | `scripts/seed_e2e_flows.py:759` | **交付物**（`deliverables`）| `DESIGN` | `ISSUED_FOR_DESIGN` |

### 5.2 测试（**矩阵侧** · Task 3 的闸会比它们 ⇒ 大概率要改**用例口径**）

| # | 位置 | 现值 | 备注 |
|---|---|---|---|
| ⑥ | `tests/api/v1/test_deliverable_matrix_scope_gate.py:149` | `DESIGN` | 计划已知（断言「只描述不判定」⇒ **本批改的就是这条契约** ⇒ 用例名一起改）|
| ⑦ | `tests/api/v1/test_deliverable_matrix_scope_gate.py:161` | `PUBLISHED` | 计划已知（同上）|
| ⑧ | `tests/services/test_signature_matrix_service.py:518` | `PUBLISHED` | **计划未列**（竞态用例里的「对手先插」矩阵）|
| ⑨ | `tests/api/v1/test_project_creation.py:375` | `PUBLISHED` | **计划未列** |
| ⑩ | `tests/api/v1/test_project_wizard_api.py:306` | `DRAFT` | **计划未列** |
| ⑪ | `tests/api/v1/test_record_approval_chain.py:90` | `PUBLISHED` | **计划未列** |
| ⑫ | `tests/api/v1/test_record_approval_chain.py:162` | `PUBLISHED` | **计划未列** |
| ⑬ | `tests/api/v1/test_record_approval_chain.py:674` | `PUBLISHED` | **计划未列** |
| ⑭ | `tests/api/v1/test_record_approval_chain.py:715` | `PUBLISHED` | **计划未列** |
| ⑮ | `tests/api/v1/test_records_actions_statemachine.py:79` | `PUBLISHED` | **计划未列** |

### 5.3 测试（**交付物侧** · 不在矩阵词表范围 · 但 Task 3 的**比对**会把它们撞上）

| # | 位置 | 现值 | 备注 |
|---|---|---|---|
| ⑯ | `scripts/seed_e2e_flows.py:759` | `DESIGN` | 同 5.1 ⑤（**矩阵 ↔ 交付物比对** ⇒ 两边都要归一）|
| ⑰ | `tests/api/v1/test_deliverable_sign_step.py:729` | `DRAFT` | `Deliverable.version_purpose` |
| ⑱ | `tests/services/test_deliverable_create_version_row.py:69` | `DRAFT` | `Deliverable.version_purpose` |
| ⑲ | `tests/services/test_deliverable_create_version_row.py:118` | `DRAFT` | `Deliverable.version_purpose` |

### 5.4 **不在本批范围**（**不许顺手改**）

| # | 位置 | 现值 | 为什么不动 |
|---|---|---|---|
| ⑳ | `tests/services/report/test_qr_signature.py:64/:85/:103/:120` | `DESIGN` | `build_qr_payload` 的**自由文本**参数（报告二维码载荷）⇒ ⇒ ⇒ **不是版本目的** ⇒ ⇒ ⇒ 改它是**越界** |

## 6 · 人核指引（**每条要回答什么**）

| 条目 | 要回答的问题 |
|---|---|
| **M1** `DESIGN → ISSUED_FOR_DESIGN` | `E2E_FLOWS_RECORD_3_LEVEL` 是 E2E 专用矩阵 ⇒ 归一后**仍签得出**正式版吗？（`ISSUED_FOR_DESIGN` 是正式段 ⇒ rev 走数字 +1 ⇒ ✅）|
| **M2** `PUBLISHED → ISSUED_FOR_USE` | 记录级计算书矩阵**是否只允许**签 `ISSUED_FOR_USE`？⇒ 若是 ⇒ **ALPHA 段签不了** ⇒ 人要不要接受？|
| **M3** `DRAFT → INFORMATION_ONLY` | 模板派生矩阵归到 `INFORMATION_ONLY` ⇒ rev 变 `N-INFO` ⇒ **正式计算书签不出来** ⇒ 人要不要接受？⇒ 若不接受 ⇒ **换值**（`INFORMATION_ONLY` 不是唯一选择）|
| **M4 / M5** 不改 | 确认「已是 13 值 ⇒ 不改」⇒ 13 个值逐个过一眼即可 |

⚠️ **核字格式**：`人名 / 日期`（例：`pangzy / 2026-12-18`）⇒ ⇒ ⇒ 写在第 4 节的「核字」列
⇒ ⇒ ⇒ **空着 = 未核** ⇒ ⇒ ⇒ **未核清单非空 ⇒ Task 2 不得上线迁移**。

## 7 · 未核清单（**当前状态**）

| # | 未核条目 | 阻塞谁 |
|---|---|---|
| 1 | **M1** `DESIGN → ISSUED_FOR_DESIGN` | Task 2 迁移 · Task 3 闸 |
| 2 | **M2** `PUBLISHED → ISSUED_FOR_USE` | 同上 |
| 3 | **M3** `DRAFT → INFORMATION_ONLY` | 同上（**风险最高** ⇒ 见 §4 的 M3 语义风险）|
| 4 | **M4** `ISSUED_FOR_CHANGE` 不改 | 同上 |
| 5 | **M5** 其余 9 值不改 | 同上 |

⇒ ⇒ ⇒ **5 条全未核** ⇒ ⇒ ⇒ ⇒ **Task 2（迁移 `p10_029`）不得上线** ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **Task 3 的比对闸会把未核的行全部拦死** ⇒ ⇒ ⇒ ⇒ ⇒ **先核，再动迁移**。

---

## 8 · 与计划的差异（**须同步回计划**）

| # | 计划写的 | 实测 | 处置 |
|---|---|---|---|
| 1 | Task 2 Step 4 = **2 处**工厂（`signature_matrix_service.py:874` · `project_template_service.py:534`）| **4 处**矩阵侧 + 1 处交付物侧 | ⇒ **本表 §5.1 为准** ⇒ 计划要补 `scripts/seed_project_templates.py:227`（计划漏了）|
| 2 | Task 3 已知必红 = **4 处**用例 | 矩阵侧测试 **10 处**含旧值（**7 处计划未列**）| ⇒ ⇒ ⇒ **必红清单以「跑测试看实际红的」为准** ⇒ ⇒ ⇒ **不许提前假定只有 4 处** ⇒ ⇒ ⇒ **也不许为了少改而放宽比对** |
| 3 | 迁移范围只写「矩阵」| 交付物侧 `seed_e2e_flows.py:759` 也是旧值 | ⇒ Task 3 的**比对**会撞它 ⇒ ⇒ ⇒ 一起归一（登记在 §5.3）|
