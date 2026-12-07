# 版本序列三方对照 —— REF-STD-0038 ↔ SUP-004 ↔ PCS 实现

- 日期：2026-12-07 · 批次 H（TODO-257 的产出物）
- 目的：**把「要不要做」的裁决压缩成「做不做 / 什么时候做」** ⇒ 三方逐条对照 ⇒ 差距量化
- 性质：**分析文档**（不是决策）⇒ 不进 `docs/adr/`；裁决仍走 `TODOS.md`
- 三方来源：
  - **REF-STD-0038**《Revision Sequence Standard》（Reference Organization · 外部标准 · 原文已抽）
  - **SUP-004**`spec/版本与版次管理增补规格说明书.md`（V1.1 · 2026-08-28 · **PCS 自己的规格**）
  - **PCS 实现**（`pcs-backend/app/` 现状 · 2026-12-07 批 H 实测）

---

## 零、**先说结论**（为什么这份表值 30 分钟）

批 G 把 TODO-255/256/257 登记成「**产品裁决 · 无规格可依**」⇒ **那是错的**：

- SUP-004 V1.1 **早就写死了** Alpha/数字/复合/AS-BUILT/VOID/Info 的**全部**规则
  ⇒ ⇒ ⇒ 这三条不是「等产品拍板」，是「**规格已定 · 实现债**」；
- `version_purpose` 的 **13 值词表已实现**（`app/schemas/deliverable_write.py::VersionPurpose`）
  ⇒ ⇒ ⇒ 缺的不是词表，是**产出者**（谁来发 A 版？谁来发 X 版？）；
- 项目级版本序列配置是**半残桩**（`projects.version_sequence_skip_alpha_versions` +
  `_allowed_purposes`，且用的是**旧词表** DRAFT/PUBLISHED/CHANGE_NOTICE）
  ⇒ ⇒ ⇒ SUP-004 §3.5 的 8 个配置项**一个都没有**；
- 交付物**只有一条创建路径**（`ChangeNoticeService.create_change_notice`）
  ⇒ ⇒ ⇒ 「Alpha 版产出者」这件事的**影响面比想象中小**。

⇒ ⇒ ⇒ **真正的裁决点只剩三个**（见 §四）：`X` 版要不要 · Rev 0 要不要 trim 历史 ·
项目级序列配置要不要做。**其余全是工程债。**

---

## 一、REF-STD-0038 全文条款清单（原文抽出来的）

### 1.1 完整序列 + 签署要求（原文表）

| Rev | Description | Signatures Required (Prior to Issue) |
|---|---|---|
| **A** | Issued for Inter-Discipline Check | Originator, Checker |
| A | Issued for Internal Review（仅在需经文控正式发布时）| Originator |
| **B, C** | Issued for Customer Review | Originator, Checker, Approver |
| **C, D etc** | Re-issued for Customer Review（where required）/ Issued for Quotation | Originator, Checker, Approver |
| **0** | Issued for Design / Purchase / Construction / Use | Originator, Checker, Approver, **Customer** |
| **0A, 1A etc** | Re-issued for Inter-Discipline Check | Originator, Checker |
| **1, 2 etc** | Re-issued for Design / Bid / Purchase / Construction / Use | Originator, Checker, Approver, **Customer** |
| **One numerical rev higher than last** | As-built | Originator, Checker, Approver, **Customer** |
| **Any** | Issued for Information | Originator, Checker, Approver |
| **X** | Issued for Void / Cancellation | Originator, Approver |

### 1.2 散在正文里的规则（**比表格更容易漏**）

| # | 规则（原文）| 影响 |
|---|---|---|
| R1 | 「Alpha revisions are typically used for drawing/document development and numerical revisions for finalized versions」| 序列的**两段性** |
| R2 | 「If neither Inter-Discipline nor formal issue for internal discipline review required, **rev A becomes 'Issued for Customer Review'**」| **A 的语义随项目变** ⇒ 不是一个固定目的 |
| R3 | 「**At Rev 0**, typically preceding issues (revisions A, B, C) are **deleted from the revision history**」| 数字版发布 ⇒ 历史被 trim ⇒ **字母版可重复** |
| R4 | 「For a drawing or document that will be both Issued for Design and Issued for Construction, "**Rev 0 shall be reserved for the IFC version**」| 0 的**保留位**规则 |
| R5 | 「For the special case of **Demolition P&IDs**, the suffix "**R**" is added … e.g. **AR, BR, 0R, 1R**」| 复合 rev 的 `R` 后缀 |
| R6 | 「Guidance on the requirement for customer sign-off … **shall be agreed with the customer**」| Customer 签署是**逐项目议定**的 |
| R7 | 「For exceptional circumstances where approval is granted for the originator to **self-check** … (**REF-STD-0035**), the originator signs as **both originator and reviewer**」| 自检例外（PCS 有 `can_self_check` ⇒ **已覆盖**）|

### 1.3 图纸 revision box（列结构）

`Rev | Description | Orig | Review | Reference-Organization Approval + Date | Customer Approval + Date`
⇒ ⇒ ⇒ **四个签署列**（Orig / Review / WP Approval / Customer）⇒ ⇒ ⇒ 与 PCS 的
「4 级签署」结构一致，但**列名语义**要一一映射（见 §三 T-07）。

---

## 二、SUP-004（PCS 自己的规格）已经写死了什么

| SUP-004 条款 | 内容 | 状态 |
|---|---|---|
| §3.1 `stages` | DEVELOPMENT(A,B,C) / FORMAL(0,1,2,3) / **FORMAL_WITH_ALPHA_SUFFIX(0A,1A,2A)** / AS_BUILT(AS-BUILT) | 规格已有 |
| §3.1 `special_suffixes` | `["R"]` | 规格已有 |
| §3.1 `allow_void` / `allow_information_only` | **true** | 规格已有 |
| §3.1 版本代码示例表 | A/B/C/0/1/0A/0R/AS-BUILT/**X** | 规格已有 |
| §3.2 版本生成规则 | 保留 Alpha 历史（默认**是**）/ 清理 Alpha 历史（Rev 0 删除 A/B/C，**可选**，默认否）| 规格已有 |
| §3.3.10.8 版本目的 | **13 值**，含 `INTER_DISCIPLINE_CHECK` / `AS_BUILT` / `INFORMATION_ONLY` / `VOID` | 规格已有 |
| §3.3.10.9(1) 角色映射 | DESIGNER=Originator / CHECKER=Checker / REVIEWER=Approver / APPROVER=Customer Approval | 规格已有 |
| §3.3.10.9(2)(3) 按版本类型的签署流程 | Alpha→REVIEW_PASSED / 正式→APPROVED / Alpha 后缀→CHECK_PASSED / As-built→APPROVED / Void→APPROVED（标 VOID）| 规格已有 |
| §3.5 项目级版本序列配置 | 序列名称 / Alpha 起始 / 数字起始 / 是否跳过 Alpha（**默认 false**）| 规格已有 |
| §4.1 新增字段 | `version_purpose` / **`version_description`** / `customer_approval_date` | 规格已有 |

⚠️ **PCS 的 SPEC 与 SUP-004 冲突时以 SPEC 为准**（仓规）⇒ ⇒ ⇒ 下面凡是有冲突的
差距，都标了「**需 SPEC 修订登记**」。

---

## 三、三方逐条对照（**差距在这张表里**）

| # | REF-STD-0038 条款 | SUP-004 条款 | PCS 实现现状（2026-12-07 实测）| 差距 | 建议 |
|---|---|---|---|---|---|
| **T-01** | Rev 序列：Alpha(A,B,C) → 数字(0,1,2) | §3.1 stages 同 | ✅ **批 I 已补**：`app/services/revision_sequence.py`（**纯函数**）+ `_next_rev` 委托 ⇒ 产 `A`/`B`/`C`… 与 `1A` | ✅ **已闭**（批 I）| — |
| **T-02** | R2：A 的语义**随项目变**（IDC 或 Customer Review）| §3.3.10.8 把 A 映射到 **两个**目的（`INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW`）| `version_purpose` 是**单一枚举值** | ⚠️ 一个 rev 只能记**一个**目的 ⇒ **A 版的真实语义无处安放** | **待裁决**（真裁决点 ①）：要么接受「PCS 只记发起时的那个目的」，要么加「A 的语义是项目级配置」 |
| **T-03** | R3：Rev 0 ⇒ A/B/C **删出历史** | §3.2「清理 Alpha 历史」**可选，默认否** | PCS **保留全部版本行**（审计友好）| **不一致**（且 SUP-004 明确「默认否」⇒ **PCS 现状 = SUP-004 默认** ⇒ **不违规**）| **默认不做**（保持审计友好）—— 真裁决点 ②：若做，须同时定「历史被 trim 后审计怎么办」 |
| **T-04** | R3 的**推论**：字母 rev **可重复** | §3.1 无「字母唯一」约束 | 批 G 的 `uq_deliverable_versions_numeric_rev` **只约束纯数字** ⇒ 字母可重复 | ✅ **已对齐**（批 G 完成）| — |
| **T-05** | R4：Rev 0 **保留给 IFC** | 未写 | `_next_rev` 从 1 起 ⇒ 0 是**草稿位**（不是版本）| ⚠️ 语义冲突：**PCS 的 `'0'` 不是「Issued for Design」** | **待裁决**（真裁决点 ③ 的一部分）：PCS 的草稿位 `'0'` 与标准的正式版 `0` **同形不同义** ⇒ 一旦发出第一个正式版，rev 从 `1` 起 ⇒ **正式版 `0` 永远不存在** ⇒ 需决定是「PCS 的正式版从 1 起（与标准差一位）」还是「PCS 让出 0 给草稿位之后另起计数」 |
| **T-06** | R5：`R` 后缀（AR/BR/0R/1R）| §3.1 `special_suffixes: ["R"]` | ✅ **批 I 已补**：`projects.version_sequence_special_suffixes`（JSONB）⇒ 产出 `AR` / `1R` / `1AR` | ✅ **已闭**（批 I）| — |
| **T-07** | 图纸 revision box：Orig/Review/WP Approval/Customer 四列 | §3.3.10.9(1) 角色映射 1:1 | PCS 签署矩阵 `sign_role` = DESIGNER/CHECKER/REVIEWER/APPROVER（4 值）| ✅ **结构一致**；但 PCS 侧是**矩阵驱动**（不是 rev 驱动）| 保持（PCS 的矩阵更灵活）—— ⚠️ 但见 T-08 |
| **T-08** | 签署要求**由 rev 决定** | §3.3.10.9(2) 同（rev → 签署要求）| PCS：`signature_matrices`（按 `version_purpose` 选矩阵）⇒ **近似等价**（目的 ≈ rev 类）| ⚠️ **不是一一对应**：PCS 的 `version_purpose` 是 13 值，REF-STD-038 的 rev 类是 8 类 ⇒ 中间缺映射表 | **登记为差距**（不阻塞）：建一张「purpose → rev 类 → 签署要求」的映射表，作为**校验**（签发时若矩阵步骤与映射不符 ⇒ 409） |
| **T-09** | X = Issued for Void / Cancellation（Originator + Approver）| §3.3.10.8 `VOID` 目的；§3.1 `allow_void: true` | `cancel_change_notice` 只把 `sign_status` 置 `OBSOLETE` + 撤绑定 ⇒ **不建版本行** | ⚠️ **标准的 X 是「一份发出去的文件」，PCS 的 OBSOLETE 是「数据库状态」** | **待裁决**（真裁决点 ①）：PCS 的「作废」要不要产生**一版 X**（= 留痕的文件）|
| **T-10** | Any = Issued for Information（Orig+Checker+Approver）| §3.3.10.8 `INFORMATION_ONLY` | ✅ **批 I 已补**：`-INFO` 标记（rev 不变 + 可辨 + **不消费正式版号**）| ✅ **已闭**（批 I）| — |
| **T-11** | As-built = 「One numerical rev higher than last」| §3.1 AS_BUILT stage | 词表有 `AS_BUILT` ⇒ 但 rev 只会是数字 ⇒ **AS-BUILT 这个字符串永远不会被产出** | ⚠️ 标准说 as-built 是**数字 rev**（不是字符串 `AS-BUILT`）⇒ ⇒ ⇒ SUP-004 §3.1 的 `codes: ["AS-BUILT"]` 与 REF-STD-038 **不一致** | **需 SPEC 修订登记**（SUP-004 侧要改）+ PCS 侧：AS_BUILT 走**普通数字 rev**即可（无需特殊码）|
| **T-12** | R7 自检例外（Orig 同时签 Orig+Reviewer）| §3.3.10.9 无；PCS 矩阵有 `can_self_check` | `can_self_check`（默认 True）⇒ ✅ **已覆盖** | — | — |
| **T-13** | R6 Customer 签署「逐项目议定」| §3.5 项目级配置**没有**这一项 | 签署矩阵按项目绑定（`project_signature_matrix_bindings`）⇒ ⇒ ⇒ **事实上就是逐项目议定** | ✅ **已覆盖**（机制不同，效果等价）| — |
| **T-14** | 项目级序列配置（序列名/Alpha 起始/数字起始/跳过 Alpha）| §3.5 明确 4 项 | ✅ **批 I 已补**：三列**全部有消费方**（允许目的清单 ⇒ 409 `VERSION_PURPOSE_NOT_ALLOWED` · 跳过开发段 ⇒ 409 `VERSION_ALPHA_DISABLED` · 特殊后缀 ⇒ rev）⇒ 词表**已换 13 值** | ✅ **已闭**（批 I）—— ⚠️ §3.5 其余 5 项（`sequence_name`/`alpha_start`/`numeric_start`/`rev0_clear_alpha`/`enable_*`）**未做** ⇒ 见 §七 |
| **T-15** | — | §4.1 `version_description` 必填 | ✅ **批 I 已补**：`deliverables.version_description`（String(200)）⇒ **两张表**都有了 | ✅ **已闭**（批 I）—— ⚠️ 版本侧那列**仍叫 `description`**（改名 = 破坏性迁移）⇒ 命名差异**已登记 SPEC 修订** |
| **T-16** | — | §4.1 `customer_approval_date`（正式版必填）| ✅ **批 I 已补**：判据 =「矩阵含**必需** CUSTOMER 步骤」⇒ 批准前无日期 ⇒ 409 `CUSTOMER_APPROVAL_DATE_REQUIRED`；签 CUSTOMER 步骤**自动记**（版本 + 交付物两侧）⇒ 代录路径也写版本侧那列（此前是**死列**）| ✅ **已闭**（批 I）|
| **T-17** | Rev 0 保留给 IFC（R4）| — | — | 与 T-05 同源 | 同 T-05 |

---

## 四、**真正的裁决点**（三个，其余全是工程债）

### ① 「PCS 的『作废』要不要产生一版 X」

- **标准侧**：X = 一份**发出去的文件**（Originator + Approver 签）⇒ 「作废件要留痕」。
- **PCS 侧**：`cancel_change_notice` ⇒ `sign_status = OBSOLETE` + 撤绑定 ⇒ 作废**没有文件**。
- **选项**：
  - **A（推荐）**：**不产生 X 版**，但把作废信息（原因 / 操作人 / 时间）**写进版本历史的最后一行**（=「作废附记」）⇒ 零 schema 变化、审计可追。
  - **B**：产生 X 版（新增 `rev='X'` 的版本行 + `version_purpose=VOID` + 走 Originator+Approver 矩阵）⇒ ⚠️ 但**批 G 的数字 rev 唯一索引不拦 X**（X 非纯数字 ⇒ 可重复 ⇒ X 版可多次？⇒ 语义要想清楚）⇒ 且**作废不是一次「签发」**（它是一次撤销）⇒ 与签署流模型不合。
- **建议**：**A**。理由：PCS 的作废是**撤销**语义（撤销不产生新文件），而标准是**发布**语义；强行合并会让「撤销」看起来像「发了一版」⇒ 反而更容易对不上账。

### ② 「Rev 0 要不要 trim A/B/C 历史」

- **标准侧**：R3 明说 Rev 0 删除前序 A/B/C。
- **SUP-004 侧**：「清理 Alpha 历史」是**可选**、**默认否** ⇒ **PCS 现状不违规**。
- **建议**：**不做**（保持审计友好 + 与 SUP-004 默认一致）。若将来客户明确要 ⇒ 只能做**呈现层 trim**（前端/报告里隐藏），**不删库**（否则审计断链）⇒ ⚠️ 这条要写进 SPEC。

### ③ 「PCS 的正式版 rev 从 1 起（`'0'` 是草稿位）还是从 0 起」

- **标准侧**：R4 明说 **Rev 0 保留给 IFC** ⇒ 正式版序列是 0,1,2…
- **PCS 现状**：`'0'` 是**草稿位**（不是版本行）⇒ 第一个正式版是 `'1'` ⇒ **正式版 0 永远不存在**。
- **选项**：
  - **A（推荐）**：接受差异 ⇒ 但**必须把口径写清**（PCS 的 `rev='0'` = 草稿位，与标准的 `Rev 0` 不是一回事）⇒ 本批已做（列注释 + 契约描述 + `_next_rev` docstring 三处订正）。
  - **B**：改 PCS 让正式版从 `'0'` 起 ⇒ ⚠️ 要动 `_next_rev` + 现有数据 + 批 G 的唯一索引语义 ⇒ **改动大**，且要裁决「草稿位用什么表示」（当前 `current_rev='0'` 会被正式版占用 ⇒ 「尚无版本行」这个判据要换）。
- **建议**：**A**（差异记入 SPEC 修订）。理由：PCS 用 `current_rev='0'` 表示「还没发过版」是**已上线**的语义 ⇒ 改它牵动整个读面。

---

## 五、**批次拆分**（**已统一** —— 批 I 落地版）

⚠️ **本表曾是两套**：批 H 在这里写「B-1~B-5」，而 TODO-257 的正文另写了一套
「B-1~B-5」⇒ ⇒ ⇒ **两份文档两套编号** ⇒ ⇒ ⇒ **以批 I 为准**（下表）。

| 批 | 内容 | 状态 | 落地 |
|---|---|---|---|
| **I-1** | **rev 序列器**（Alpha 段 + 数字段 + `NUM_ALPHA` + 特殊后缀 + `-INFO` 标记 + VOID 禁止）| ✅ **批 I 已做** | `app/services/revision_sequence.py`（**纯函数** · 零 `app.*` import ⇒ 不触分层棘轮）|
| **I-2** | **项目级版本序列配置**落地（三列**全部有消费方**）+ `_allowed_purposes` 换 13 值词表 + **旧词表迁移清零** | ✅ **批 I 已做** | `projects.version_sequence_{allowed_purposes,skip_alpha_versions,special_suffixes}` + 迁移 `p10_012`（旧词表置 NULL）|
| **I-3** | **作废附记**（D-1 落地）| ✅ **批 I 已做** | `deliverables.void_note`（Text）+ `issue` 拒 `VOID`（409 `DELIVERABLE_VOID_NOT_ISSUABLE`）|
| **I-4** | **`version_description` 列** + **`customer_approval_date` 的「正式版必填」校验** | ✅ **批 I 已做** | `deliverables.version_description`（String(200)）+ 矩阵含**必需** CUSTOMER 步骤 ⇒ 批准前无日期 ⇒ 409 `CUSTOMER_APPROVAL_DATE_REQUIRED` |
| **I-5** | **文档 + 台账**（批次方案统一 · SPEC 修订登记 · 闭 TODO-255/256/257）| ✅ **批 I 已做** | 本表 + `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` |
| **B-5** | purpose → rev 类 → 签署要求的**映射表** + 签发时校验（T-08）| 🟡 **未做**（**另批** ⇒ 须先写计划）| 矩阵选择 = 大改 ⇒ ⇒ ⇒ 批 I **只登记**（见 §七·1）|

⚠️ **批 I 的边界**（**别在工程批里顺手做**）：
- **T-08 / B-5**（签署要求按版本类型自动适配）⇒ **未做**（矩阵选择要大改）；
- **§3.5 其余 5 项配置**（`sequence_name` / `alpha_start` / `numeric_start` /
  `rev0_clear_alpha` / `enable_as_built` / `enable_information_only`）⇒ **未做**
  ⇒ 且 `alpha_start` / `numeric_start` 与 **D-3 相冲** ⇒ ⇒ ⇒ **不做成配置项**；
- **版本代码手动指定**（SUP-004 §3.2「允许用户手动指定版本代码」）⇒ **未做**。

---

## 六、**已经做掉的**

### 6.1 批 H

| 项 | 落地 |
|---|---|
| **T-05 的口径订正** | `current_rev` 的**三份副本**（ORM 列注释 · API 字段描述 · `_next_rev` docstring）统一成**实际词表**（`'0'` 草稿位 + `'1'/'2'/…`）⇒ 迁移 `p10_011` 让 **DB 也一致** ⇒ 契约 baseline 已滚 |
| **T-04 的确认** | 批 G 的部分唯一索引（只约束纯数字）⇒ **字母可重复**已对齐标准 R3 的推论 |
| **TODO-252** | `issue` 拒绝从 APPROVED / OBSOLETE 签发（闸在幂等探针**之后** ⇒ 既有契约零变化）|
| **TODO-253** | `close_on_approved` 的记录行改**持锁读**（`with_for_update` + `populate_existing`）+ 绑定**定序**（防死锁）⇒ ADR-0053 的限制条款销号 |

### 6.2 批 I（2026-12-08）

| 项 | 落地 |
|---|---|
| **T-01 / T-06 / T-10**（rev 产出者）| `app/services/revision_sequence.py`（纯函数）+ `_next_rev` 委托 ⇒ 产 `A`/`B`/`C`… · `1A` · `1-INFO` · `1R` |
| **T-14**（项目级配置）| 三列**全部有消费方**（三个 409 闸）+ 词表换 13 值 + 迁移 `p10_012` 把**旧词表置 NULL**（不删行）|
| **T-15 / T-16**（§4.1 两项）| `deliverables.version_description`（200）+ CUSTOMER 判据 + 自动记日期 + 代录路径写版本侧死列 |
| **D-1**（X 版）| **不产** X ⇒ `issue` 拒 `VOID`（409）+ `deliverables.void_note` 作废附记 |
| **D-2 / D-3** | 分别是「照规格确认（不 trim）」与「差异登记（不改代码）」⇒ **SPEC 修订登记**：见 `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` |

---

## 七、**尚未解决**

⚠️ **三个裁决点已裁完**（2026-12-07 用户裁决）⇒ ⇒ ⇒ 本节**只剩工程债**。

1. **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的**映射表** + 签发时校验）——
   **未做**（批 I 只登记）⇒ ⇒ ⇒ PCS 的签署步骤来自**交付物绑定的矩阵**
   （`deliverable.matrix_id`）⇒ ⇒ ⇒ 开发类（Alpha）版本今天会走**变更单的三步矩阵**
   （含 `APPROVER` 审定）⇒ ⇒ ⇒ 与标准的「Alpha 不要求客户/审定」不符
   ⇒ ⇒ ⇒ **须先写计划 + 用户批准**。
2. **T-02**（A 的语义**随项目变**：IDC 还是 Customer Review）—— **未裁决**
   ⇒ PCS 的 `version_purpose` 是**单一枚举值** ⇒ ⇒ ⇒ 「A 版的真实语义」无处安放
   ⇒ ⇒ ⇒ 要么接受「PCS 只记发起时的那个目的」，要么加「A 的语义是项目级配置」。
3. **§3.5 其余配置项**（`sequence_name` / `alpha_start` / `numeric_start` /
   `rev0_clear_alpha` / `enable_as_built` / `enable_information_only`）—— **未做**
   ⇒ ⚠️ `alpha_start` / `numeric_start` 与 **D-3 相冲** ⇒ ⇒ ⇒ **不做成配置项**。
4. **版本代码手动指定**（SUP-004 §3.2「允许用户手动指定版本代码」）—— **未做**
   ⇒ 手动指定要过「在有效序列内」的校验器 ⇒ 随序列器一起做更省。
5. **`deliverable_versions.description` vs `deliverables.version_description` 命名差异**
   ⇒ 版本侧那列**早于 SUP-004** ⇒ ⇒ ⇒ 改名 = **破坏性迁移** ⇒ ⇒ ⇒ **只加不改名**
   ⇒ ⇒ ⇒ 差异**已登记**（SPEC 修订 §2.6）。
6. **`-INFO` 标记 ⇒ 前端展示规则**（报告 / 前端 rev box）—— 本批**没改前端**
   ⇒ rev 列 `String(20)` **够用** ⇒ ⇒ ⇒ **只登记**。
7. **R 项目 ⇒ 数字 rev 不再是纯数字** ⇒ 批 G 的部分唯一索引**对它不生效**
   ⇒ ⇒ ⇒ 数值唯一性在 R 项目里**靠应用层**（批 I 的序列器按数字高水位算 ⇒ 满足）
   ⇒ ⇒ ⇒ **只登记**。
