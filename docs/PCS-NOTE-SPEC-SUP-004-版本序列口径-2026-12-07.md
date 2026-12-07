# PCS-NOTE — SUP-004 §3.1/§3.2/§3.5 版本序列的 **PCS 口径**（批 I · 2026-12-07 · **批 J 修订 2026-12-08**）

> **日期**: 2026-12-07（批次 I）· **修订 2026-12-08（批次 J · §5）**
> **触发**: TODO-255 / TODO-256 / TODO-257（批 H 的三方对照表 `docs/revision-sequence-gap-analysis.md`
> 的 **三个裁决点**）· 批 J 追加 **TODO-245 / 246 / 247 / 258**
> **用户裁决**: 2026-12-07（D-1 / D-2 / D-3）· **2026-12-08（D-4 / D-5 / D-6）**
> **影响范围**: `spec/版本与版次管理增补规格说明书.md`（SUP-004 V1.1）§2.1 · §2.2 · §3.1 · §3.2 · §3.3.10.8 · §3.5 · §4.1 · §5.1
> **状态**: 已落代码并测试（批 I + 批 J）· **不修改 `spec/` 下的工艺室原件**（同 `PCS-NOTE-SPEC-7.8` 的处置）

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
- **PCS 侧（批 I 当时）**：版本侧那列叫 **`description`**（`deliverable_versions.description`
  · Text · **早于 SUP-004**）⇒ ⇒ ⇒ **只加不改名**：
  - `deliverables.version_description`（String(200)）⇒ **批 I 新增**（§4.1 的缺的那张表）
  - `deliverable_versions.description` ⇒ **保留原名**（内容即版本说明）
- ⇒ **命名差异登记**（不改名 ⇒ 两处名字不一致是**已知**状态）。

⚠️⚠️ **批 J（2026-12-08 · 用户裁决 D-6）把这一条推翻了** ⇒ ⇒ ⇒
**两处现在同名** ⇒ ⇒ ⇒ 见 **§5.3**（`RENAME COLUMN` · 保数据保类型）。
⇒ ⇒ ⇒ 下面这段「只加不改名」是**批 I 的历史口径**，**已被 D-6 取代**。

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

---

## 5. 批 J 的修订（2026-12-08 · 用户裁决 **D-4 / D-5 / D-6**）

### 5.1 D-4：TODO-258「已批准的交付物要**重发一版**」⇒ **不做**

- **裁决**：**不做** ⇒ ⇒ ⇒ 登记为**已知限制**（不动状态机 · 不动审计链）；
- **口径**：已批准 / 已作废的交付物**不能**再签发（409 `DELIVERABLE_NOT_REISSUABLE`）
  ⇒ ⇒ ⇒ 现行替代路径 = **作废后另开一单**（作废**不产生**版本行 ⇒ 另起变更单）；
- **残余**：⚠️ 与归档里的 **TODO-069**（「一条记录只有一张变更单」）**直接冲突**
  ⇒ ⇒ ⇒ 将来若产品改口径要支持重发 ⇒ ⇒ ⇒ **必须先写计划 + 用户批准**（要动旧裁决）。

### 5.2 D-5：PRO/II 的 **commit 遇 BLOCK ⇒ 拒**

- **裁决**：22 条规则（PR-V01~V14 + PRX-V01~V08）的 **BLOCK 语义在 commit 生效**
  ⇒ ⇒ ⇒ 新错误码 `SIM_PROII_IMPORT_BLOCKED`（422）；
- ⚠️ **commit 不能重跑规则**（`.inp` / `.out` 上传的临时文件 preview 后**已删**）
  ⇒ ⇒ ⇒ 只能吃 **preview 时算好并存进 `sim_imports.conflict_report_json` 的那份报告**；
- ⚠️ **闸序 = 契约**：404 → 409（`SIM_IMPORT_INVALID_STATE`）→ 410 → **422 本闸**
  ⇒ ⇒ ⇒ 既有错误码**永远先赢**；
- ⚠️ **没有报告 ⇒ 不拦**（「没有证据」≠「有罪」⇒ 否则老导入全卡死）。

### 5.3 D-6：`deliverable_versions.description` ⇒ **`version_description`**

- **裁决**：**改名**（**DB 列 + API 字段一起改**）⇒ ⇒ ⇒ 两张表现在同名（§4.1 的形状成立）；
- **迁移**：`p10_013` 用 **`RENAME COLUMN`**（不是「加列 + 拷 + 删」）⇒ ⇒ ⇒ **保数据 · 保类型**
  ⇒ ⇒ ⇒ 降级是**同一个 RENAME 回去** ⇒ ⇒ ⇒ 数据**不丢**；
- **契约**：请求体 `DeliverableIssueRequest.version_description` ·
  响应体 `DeliverableVersionResponse.version_description` ·
  快照 `DeliverableSnapshotResponse.version_description`；
- ⚠️ **旧名不再被接受**（发 `description` ⇒ **静默丢弃** ⇒ 版本说明凭空消失 ⇒ 无报错）
  ⇒ ⇒ ⇒ 前端与 mocks **同批改名** ⇒ ⇒ ⇒ `tsc` 强制（生成类型必填）。

### 5.4 §3.5 剩余三项配置（**本批落地**）

| 项 | 落点 | 消费者 |
|---|---|---|
| `sequence_name` | `projects.version_sequence_name`（默认 `STANDARD`）| **回显端点** `GET /projects/{id}/version-sequence`（**纯标识** ⇒ 不参与 rev 算法）|
| `enable_as_built` | `projects.version_sequence_enable_as_built`（默认 **True**）| 签发闸 409 `VERSION_AS_BUILT_DISABLED` |
| `enable_information_only` | `projects.version_sequence_enable_information_only`（默认 **True**）| 签发闸 409 `VERSION_INFORMATION_ONLY_DISABLED` |

⚠️ **三态 → 二态**：DB 列可空 ⇒ `None` 一律当**默认值**
⇒ ⇒ ⇒ 存量行（迁移后为 NULL）行为**与迁移前完全一致**。

### 5.5 ⚠️ **本批自定的口径**（SPEC 只写「必须在有效序列内」⇒ 判据是 PCS 自己裁的）

| # | 判据 | 违反 ⇒ |
|---|---|---|
| 1 | **段必须与版本目的匹配**（开发类目的 ⇒ 字母段 · 正式/竣工类 ⇒ 纯数字 · 信息参考 ⇒ 必须带 `-INFO` 且 base = 当前版本）| 409 `VERSION_CODE_NOT_IN_SEQUENCE` |
| 2 | **允许跳号 · 不允许重复或回退** | 409 `VERSION_CODE_NOT_IN_SEQUENCE` |
| 3 | 特殊后缀必须与项目配置一致 | 409 `VERSION_CODE_NOT_IN_SEQUENCE` |
| — | **语法**非法（空 / 形状不对 / 多字母）| 409 `VERSION_CODE_INVALID` |

⚠️ **这三条是 PCS 自定的**（SUP-004 §5.1 只写「必须在有效序列内」）⇒ ⇒ ⇒
若产品预期不同 ⇒ ⇒ ⇒ **改口径要改测试**（`tests/services/test_revision_sequence.py`
的 `validate_manual_rev` 段）。

### 5.6 与本仓**既有口径**的冲突（⚠️ 登记）

- **拦截点只有两处**：流级 `StreamService.create`（`SIM_STREAM_BLOCKED`）·
  PRO/II 级 `ImportService.commit_proii_stateful`（`SIM_PROII_IMPORT_BLOCKED`）
  ⇒ ⇒ ⇒ **`ConflictResolver` 只出报告 · 不拦截**（`block_on_error` 参数**已删** ⇒ 批 J）
  ⇒ ⇒ ⇒ 想加第三个拦截点 ⇒ ⇒ ⇒ 那是**新债**（谁拦 · 抛什么码 · 谁转换 三处各自为政）；
- **`conflict_resolver` 的 `unit_id`**：批 J 填进 **4 条单元级 PRX 规则**
  （PRX-V02/V03/V05/V06）⇒ ⇒ ⇒ **归属唯一才填**（多产出者 ⇒ `None` ⇒ **不猜**）。

---

## 6. 批 K 的补充（2026-12-08 · 用户裁决 **K-D1 / K-D2 / K-D3**）

### 6.1 K-D1：`sequence_name` ⇒ **前端展示**（不是删列）

- ⚠️ **为什么不能停在「API 有回显」**：批 I 清过一次「**写而不读**」的死配置
  ⇒ ⇒ ⇒ 批 J 加 `sequence_name` 时**自己写了这句话** ⇒ ⇒ ⇒ 只给回显端点
  ⇒ ⇒ ⇒ 前端**看不到** ⇒ ⇒ ⇒ 等于又造了一个只写不读的死配置；
- **本批落地**：`GET /projects/{id}/version-sequence` 的**前端读点**
  ⇒ ⇒ ⇒ 交付物签署进度页页头的 **Tag「版本序列：{sequence_name}」**
  （`pcs-frontend/src/pages/deliverables/DeliverableProgressPage.tsx`
  ⇒ `data-testid="deliverable-version-sequence"`）；
- ⚠️ **拿不到 ⇒ 不显示**（404 与「不存在」同形 ⇒ 前端**猜不出来** ⇒ 不猜
  ⇒ ⇒ ⇒ 不显示「—」骗人）；
- ⚠️ `sequence_name` 是**纯标识**（**不参与 rev 算法**）⇒ ⇒ ⇒ 改它
  **不会**改任何历史版本号。

### 6.2 K-D2：D-5「commit 拒 BLOCK」⇒ **外推到 Excel 路径**

- ⚠️ **理由**：Excel 的 preview **同样算冲突报告**（存进
  `sim_imports.conflict_report_json`）⇒ ⇒ ⇒ 但 commit **完全不看**
  ⇒ ⇒ ⇒ Excel 侧的 BLOCK 同样**形同虚设**；
- **落地**：`ImportService.commit_excel_stateful` 加同形闸 ⇒ ⇒ ⇒
  **新错误码 `SIM_IMPORT_BLOCKED`**（422）
  ⇒ ⇒ ⇒ PRO/II 侧是 `SIM_PROII_IMPORT_BLOCKED`（**两个域 ⇒ 两个码**
  ⇒ ⇒ ⇒ 免得前端按码分流时分不清）；
- ⚠️ **闸序不变**（404 → 409 → 410 → **422 本闸**）⇒ ⇒ ⇒ 既有码**永远先赢**；
- ⚠️ **没有报告 ⇒ 不拦**（同 PRO/II ⇒ 「没有证据」≠「有罪」）。

### 6.3 K-D3：压力**落库用 MPaG 表压**

- ⚠️ **裁决原文**：「落库使用 MpaG，转换时需要根据元数据单位进行转换，
  如果元数据是绝对压力，那么需要进行转换到表压」；
- **三条不变量**（`pcs-backend/app/services/pressure_unit.py` 是**唯一口径**）：
  1. **落库** `streams.press` / `stream_state_points.press` = **MPaG 表压**
     （spec `PCS-DICT-007-SUP-011` §4.4）；⚠️ ⚠️ **字段标签本来就是 MPaG**
     ⇒ ⇒ ⇒ 此前五处代码各写各的（有的当 kPa · 有的当 Pa）
     ⇒ ⇒ ⇒ 同一个物理压力在不同路径上差 **10³ ~ 10⁶ 倍**；
  2. **请求体** `press` 同为 **MPaG 表压**（手动录入 / 状态点）；
  3. **内部 SI** `ParsedStream.pressure_pa` = **绝对压力 Pa**
     ⇒ ⇒ ⇒ 既有冲突规则（SIM-V03 ≤100 MPa · SIM-E02 ≤0）**语义不变**
     ⇒ ⇒ ⇒ **不需要放宽任何规则**；
- ⚠️ **转换只在两个边界**：落库（Pa abs → MPaG）· 读取（MPAG → Pa abs）；
- ⚠️ **标准大气压 = 101325 Pa（硬编码常量）** ⇒ ⇒ ⇒ 站点的
  `meteorology.pressure` 配置**不读** ⇒ ⇒ ⇒ 已知限制（登记在 QA 报告）；
- ⚠️ **存量数据不需要迁移**：实测开发库 `pcs` 的 `streams` 表 **`press` 非空行 = 0**
  ⇒ ⇒ ⇒ 改的是**代码**不是**数据** ⇒ ⇒ ⇒ 不存在「存量值是错的」这个问题
  （⚠️ `pcs_test` 有 214 行 ⇒ 但那是**测试库**，且它们本来就是按新口径造的）。
- ⚠️ **改口径的实测代价 = 84 例红**（不是代码错，是**夹具**写着 kPa 时代的值）：
  本仓 **56 处**夹具的 `press` 是 `200` / `200_000`（本意 kPa / Pa）
  ⇒ ⇒ ⇒ 新口径下 = 200 MPa / 200000 MPa ⇒ ⇒ ⇒ 要么被 **SIM-V03 BLOCK**
  ⇒ ⇒ ⇒ 要么落库成天文数字 ⇒ ⇒ ⇒ 处置 = **夹具值换算成 MPaG**（`200` ⇒ `0.2`）
  **并逐处留注释** ⇒ ⇒ ⇒ **不是**改断言、**不是**放宽规则
  ⇒ ⇒ ⇒ 并加**夹具元棘轮**（扫 `tests/**/*.py`：`press` > 100 必须显式标注越界意图）
  ⇒ ⇒ ⇒ **下一次有人写 kPa 残留，当场被抓住**（而不是等 84 例红）。

### 6.4 §5.5 那三条自定判据的**落点**（K-6 · 文档化核对）

| 判据 | 实现 | 棘轮（改口径 ⇒ 这些会红）|
|---|---|---|
| 段 ↔ 目的匹配 | `app/services/revision_sequence.py::validate_manual_rev` | `tests/services/test_revision_sequence.py::test_manual_rev_rejects_numeric_code_for_development_purpose` · `…_rejects_alpha_code_for_formal_purpose` · `test_information_only_requires_the_info_marker` · `test_information_only_must_not_change_the_base_rev` |
| 允许跳号 · 不许重复/回退 | 同上（`floor = high + 1` ⇒ 「不早于高水位」）| `…_allows_skipping_numbers` · `…_rejects_an_already_used_code` · `…_rejects_going_backwards` |
| 特殊后缀须与项目配置一致 | 同上（`parse_rev(..., special_suffixes=...)`）| `…_rejects_special_suffix_when_project_has_none` · `…_accepts_configured_special_suffix` |
| 语法非法 | 同上（`InvalidRevCodeError` ⇒ 409 `VERSION_CODE_INVALID`）| `…_rejects_empty_string` · `…_rejects_garbage_shape` · `…_rejects_multi_letter_alpha_code` |

⚠️ **这三条是 PCS 自定的**（SUP-004 §5.1 只写「必须在有效序列内」）
⇒ ⇒ ⇒ 若产品预期不同 ⇒ ⇒ ⇒ **改口径要改上面那张表列的棘轮**
⇒ ⇒ ⇒ **不许只改实现**（那样棘轮不会红 ⇒ ⇒ ⇒ 下次有人改回来也没人知道）。
