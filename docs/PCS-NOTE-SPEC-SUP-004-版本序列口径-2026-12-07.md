# PCS-NOTE — SUP-004 §3.1/§3.2/§3.5 版本序列的 **PCS 口径**（批 I · 2026-12-07）

> **日期**: 2026-12-07（批次 I）
> **触发**: TODO-255 / TODO-256 / TODO-257（批 H 的三方对照表 `docs/revision-sequence-gap-analysis.md`
> 的 **三个裁决点**）
> **用户裁决**: 2026-12-07（D-1 / D-2 / D-3）
> **影响范围**: `spec/版本与版次管理增补规格说明书.md`（SUP-004 V1.1）§2.1 · §2.2 · §3.1 · §3.2 · §3.3.10.8 · §3.5 · §4.1
> **状态**: 已落代码并测试（批 I）· **不修改 `spec/` 下的工艺室原件**（同 `PCS-NOTE-SPEC-7.8` 的处置）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。

---

## 0. 一句话

SUP-004 §3.1/§3.2 的**词表与阶段模型 PCS 全部采纳**，但有 **7 处口径**在 PCS 里
**不同**（3 处是用户裁决的**产品决定**，4 处是 PCS **已上线语义**的必然结果）。
本文逐条写清「SPEC 怎么写 · PCS 怎么做 · 为什么」。

---

## 1. 裁决点（**用户 2026-12-07 定**）

| 点 | 裁决 | 落地 |
|---|---|---|
| **D-1** | PCS 的「作废」**不产生一版 X** | `issue` 拒 `VOID` 目的 ⇒ 409 `DELIVERABLE_VOID_NOT_ISSUABLE`；作废改写成 `deliverables.void_note`（**作废附记**）|
| **D-2** | Rev 0 的 Alpha 历史**不 trim** | 与 SUP-004 §3.2「可选 · **默认 false**」一致 ⇒ **PCS 现状合规** ⇒ 不改代码 |
| **D-3** | 正式 rev **从 `'1'` 起**（`'0'` 是**草稿位**）| 差异**只登记**（本文 §2.1）⇒ 不改代码 |

⚠️ **D-2 的性质**：它**不是**一个裁决 ⇒ 而是「**照规格确认**」（SUP-004 §3.2 自己
写「可选 · 默认 false」）⇒ ⇒ ⇒ PCS 的「审计保留全部版本行」**不违规**。

---

## 2. 七处口径差异（**逐条**）

### 2.1 正式 rev 从 `'1'` 起（`'0'` 是**草稿位**）—— D-3

- **SPEC 侧**：§2.1/§3.1 的 `FORMAL` 段 `codes: ["0","1","2","3"]` ⇒ Rev 0 存在
  （§2.1 表里 Rev 0 = 首次正式发布 · 签署要求含 Customer）；
- **PCS 侧**：`deliverables.current_rev` 的**已上线语义**是 `'0'` = **「还没发过版」**
  （草稿位）⇒ ⇒ ⇒ 第一个正式版是 `'1'` ⇒ **正式 Rev 0 在 PCS 里不存在**；
- **不改代码的理由**：把 `'0'` 改成「正式版占位」会牵动**整个读面**
  （「当前有没有版本」的判据在多处）⇒ ⇒ ⇒ 差异登记。

⇒ **PCS 的 `'0'` ≠ 标准的 Rev 0**（前者是草稿位，后者是 IFC 保留的正式版）。

### 2.2 `AS_BUILT` 走**普通数字 rev**（不用 `AS-BUILT` 字符串码）

- **SUP-004 侧**：§3.1 `AS_BUILT` 段 `codes: ["AS-BUILT"]`；
- **外部标准侧**（EPP-0038-COR-EN《Revision Sequence Standard》· 批 H 已抽全文进仓）：
  as-built 行的 rev 是「**One numerical rev higher than last**」⇒ ⇒ ⇒ **数字**；
- **PCS 侧**：**数字**（`2` 接在 `1` 后面）⇒ ⇒ ⇒ 与外部标准一致、
  与 SUP-004 §3.1 的**字符串码**不一致 ⇒ ⇒ ⇒ **以标准为准**（T-11 的处置）。

⚠️ 理由：字符串码 `AS-BUILT` 会让「当前版本」的定位（`rev == current_rev`）
与数字高水位**脱钩**⇒ ⇒ ⇒ 下一版数字号要跨过它算 ⇒ ⇒ ⇒ 反而更复杂。

### 2.3 `INFORMATION_ONLY` 用 **`-INFO` 标记**（rev 号不变 + 可辨）

- **SUP-004 侧**：§3.2「信息参考**不改变版本号**」；
- **PCS 侧**：`current_version_ids` 靠 **`rev == current_rev`** 定位当前版本
  ⇒ ⇒ ⇒ **两行同 rev 会让当前版本定位出 500**（实测过的形状）⇒ ⇒ ⇒
  取「**唯一 + 可辨**」⇒ rev = `<当前 base>-INFO`；
- **不变的是「正式版号不被消费」**（`1-INFO` 之后正式版仍是 `2`）⇒ ⇒ ⇒
  SUP-004 §3.2 的**意图**（不占号）**保住了**，只是**实现上多了一个标记**。

⇒ **PCS 的信息参考版**：rev 串**唯一**、**不占**正式版号、**可辨**。

### 2.4 开发段首版是 `A`（**不是** `0A`）

SUP-004 §3.2 的递增表写「`0` → `0A`」⇒ ⇒ ⇒ 那条形状在 PCS 里**不可达**
（PCS 没有 Rev 0）⇒ ⇒ ⇒ 开发段首版 = `A` ⇒ 正式版之后的内部检查 = `1A`
（形状与 §3.2 的「数字 + Alpha 后缀」一致）。

### 2.5 特殊后缀 `R` 是**项目级配置**（§3.5 的 `special_suffixes`）

- **SPEC 侧**：§3.5 的项目级配置含 `special_suffixes`（示例 `["R"]`）；
- **PCS 侧**：`projects.version_sequence_special_suffixes`（JSONB 列表）
  ⇒ ⇒ ⇒ **零值 = 不带后缀**（不是「带一个空后缀」）⇒ ⇒ ⇒ rev 形如 `AR` / `1R` / `1AR`；
- ⚠️ **R 项目 ⇒ rev 不再是纯数字** ⇒ ⇒ ⇒ 批 G 的部分唯一索引
  （`uq_deliverable_versions_numeric_rev` · 只约束 `rev ~ '^[0-9]+$'`）
  ⇒ ⇒ ⇒ **对 R 项目不生效** ⇒ ⇒ ⇒ 数值唯一性在 R 项目里**靠应用层**
  （批 I 的序列器按**数字高水位**算 ⇒ 满足）。

### 2.6 `version_description`：**两张表**都有（§4.1）

- **SPEC 侧**：§4.1「业务表 + 版本历史表」**都要** `version_description`；
- **PCS 侧**：版本侧那列叫 **`description`**（`deliverable_versions.description` · Text
  · **早于 SUP-004**）⇒ ⇒ ⇒ **改名 = 破坏性迁移** ⇒ ⇒ ⇒ **只加不改名**：
  - `deliverables.version_description`（String(200)）⇒ **本批新增**（§4.1 的缺的那张表）
  - `deliverable_versions.description` ⇒ **保留原名**（内容即版本说明）
- ⇒ **命名差异登记**（不改名 ⇒ 两处名字不一致是**已知**状态）。

### 2.7 「正式版必填 `customer_approval_date`」的**判据**（§4.1）

- **SPEC 侧**：§4.1「正式版必填客户批准日期」；
- **PCS 侧**：PCS 内置签署矩阵**没有** CUSTOMER 步骤（`sign_role` 词表只有
  `CHECKER/REVIEWER/APPROVER`）⇒ ⇒ ⇒ 若按「**版本目的**」判
  ⇒ ⇒ ⇒ **每一次**正式批准都会被拒 ⇒ ⇒ ⇒ **契约爆炸**；
- ⇒ ⇒ ⇒ **判据 =「矩阵含 `sign_role == 'CUSTOMER'` 的**必需**步骤」**
  ⇒ ⇒ ⇒ 判据**可达**（`sign_role` 是自由字符串 ⇒ 可配）
  ⇒ ⇒ ⇒ 内置矩阵（无 CUSTOMER）**不受影响**；
- ⇒ ⇒ ⇒ 落点：签 CUSTOMER 步骤时**自动记**日期（版本 + 交付物两侧）
  ⇒ ⇒ ⇒ 批准（进 `APPROVED`）前若仍无日期 ⇒ 409 `CUSTOMER_APPROVAL_DATE_REQUIRED`；
- ⇒ ⇒ ⇒ 与 ADR-0007 一致：客户**在系统外**批准 ⇒ 系统内由授权人**代录**
  ⇒ ⇒ ⇒ 代录路径**一并写**版本侧那列（此前它是**死列**）。

---

## 3. 词表与闸（**本批落地的可执行部分**）

| 项 | 值 | 落点 |
|---|---|---|
| 开发段目的（4 值）| `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` / `CUSTOMER_REVIEW` / `RE_CUSTOMER_REVIEW` | `app/services/revision_sequence.py::ALPHA_PURPOSES` |
| 正式段目的（6 值）| `ISSUED_FOR_DESIGN/PURCHASE/CONSTRUCTION/USE/BID/CHANGE` | `FORMAL_PURPOSES` |
| 竣工 / 信息参考 / 作废 | `AS_BUILT` / `INFORMATION_ONLY` / `VOID` | 同上 |
| 项目允许目的清单（§3.5）| `projects.version_sequence_allowed_purposes`（**13 值词表**）⇒ 空 = 不限制 | 签发闸 409 `VERSION_PURPOSE_NOT_ALLOWED` |
| 跳过开发段（§3.5）| `projects.version_sequence_skip_alpha_versions` ⇒ True ⇒ 开发类目的签发被拒 | 签发闸 409 `VERSION_ALPHA_DISABLED` |
| 特殊后缀（§3.5）| `projects.version_sequence_special_suffixes`（JSONB）| rev 产出 |

⚠️ **闸的位置 = 契约**（`docs/solutions/workflow-patterns/new-guard-must-not-steal-existing-error-code.md`）：
三个新闸都在**幂等探针之后、状态闸之后** ⇒ ⇒ ⇒ 既有错误码
（`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE`）**永远先赢**
⇒ ⇒ ⇒ 既有前端分支**零影响**。

⚠️ **旧词表必须先迁移清掉**：`version_sequence_allowed_purposes` 此前存的是
`["DRAFT","PUBLISHED","CHANGE_NOTICE"]`（**不在 13 值里**）⇒ ⇒ ⇒ 迁移 `p10_012`
把这批值置 NULL（**不删行**）⇒ ⇒ ⇒ 否则历史项目**会把所有签发全拒**。

---

## 4. 关联

- 计划：`docs/superpowers/plans/2026-12-07-batch-i-version-sequence.md`
- 对照表：`docs/revision-sequence-gap-analysis.md`（§四 的三个裁决点 ⇒ **已裁**）
- 迁移：`pcs-backend/alembic/versions/p10_012_version_sequence_config_and_description.py`
- 序列器：`pcs-backend/app/services/revision_sequence.py`
- 台账：TODO-255 / 256 / 257（**已闭** · 2026-12-08）
