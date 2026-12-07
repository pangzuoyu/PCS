# 批 I —— 版本序列落地（TODO-255 / 256 / 257）

- 日期：2026-12-07 · 批次 I · **不 push**（等授权）
- 起点：批 H 的对照表 `docs/revision-sequence-gap-analysis.md` + 用户 2026-12-07 裁决
- 验收：TODO-255 / 256 / **三条全闭**；对照表 §五 的批次方案**统一**（现在两份文档各有一套 B-1~B-5）

---

## 零、用户裁决（2026-12-07）

| 点 | 裁决 |
|---|---|
| **D-1** X 版 | **不产** X 版 ⇒ 作废只写作废附记 |
| **D-2** Rev 0 trim | **不 trim**（SUP-004 §3.2 默认 false ⇒ PCS 现状合规）|
| **D-3** 正式 rev 起点 | **接受从 `'1'` 起**（`'0'` = 草稿位）⇒ 差异**登记 SPEC 修订**，不改代码 |
| 本批范围 | ① 字母版产出者 ② 清死配置 ③ INFORMATION_ONLY / AS_BUILT 产出者 ④ version_description + customer_approval_date 校验 |

---

## 一、**先量后动**（实测 · 2026-12-07）

| 预设 | 实测 |
|---|---|
| 「字母版要新增一个序列器」 | ✅ 是 ⇒ 但 `_next_rev` **只有一个调用方**（`create_version_row`）⇒ ⇒ ⇒ 改动面比想象中小 |
| rev 产出只看「当前 rev」不够 | ❌ 不够 ⇒ **数字计数器要扫全部版本行**（`1A` 的 base 是 1 ⇒ 正式版下一个是 2）⇒ ⇒ ⇒ `next_rev` 需要 **当前 rev + 全部历史 rev** 两个入参 |
| 「死配置零消费方」 | ⚠️ 半对：`project_template_service` **会写**（`apply` 路径）⇒ 但**没有任何读者** ⇒ 「写而不读」= 死配置 |
| `_allowed_purposes` 的旧词表 | `["DRAFT","PUBLISHED","CHANGE_NOTICE"]` ⇒ **不在 13 值词表里** ⇒ ⚠️ **一旦开始消费，历史项目的模板值会把所有签发全拒** ⇒ ⇒ ⇒ 必须先迁移清掉 |
| `INFORMATION_ONLY` / `AS_BUILT` 选不到 | ❌ **选得到**（`VersionPurpose` 13 值 `Literal` 已含）⇒ 缺的是**产出**（rev）与**签署要求** |
| `customer_approval_date` 必填校验可落地 | 🚩 **有条件** ⇒ PCS 内置矩阵只有 `CHECKER/REVIEWER/APPROVER` **三步、无客户步骤** ⇒ ⇒ ⇒ 「正式版必须有客户批准」今天**判据不存在** ⇒ ⇒ ⇒ 只能以「矩阵含 `sign_role == 'CUSTOMER'` 的必需步骤」为判据（`sign_role` 是自由 `str` ⇒ 可配 ⇒ 判据可达）|
| `deliverable_versions.customer_approval_date` | **死列**（全仓**零写入**）⇒ 代录路径只写 `deliverables` 那份 |
| `deliverables.version_description` | **不存在**（`deliverable_versions.description` 是另一回事）⇒ SUP-004 §4.1 要求两张表都有 |
| 前端有 `version_sequence` 用法 | **零**（`pcs-frontend/src` 与 `tests` 都搜不到）⇒ 前端只受生成类型影响 |

---

## 二、rev 语法（**PCS 口径** · SUP-004 §3.1 + D-3 裁定的结果）

```
rev := stage_code [info_marker]
stage_code := ALPHA | NUM | NUM ALPHA
ALPHA      := A, B, C, D, …            （开发段；§3.2 的递增表**自己点名 D** ⇒ 续字母）
NUM        := 1, 2, 3, …              （正式段；`'0'` 是**草稿位**，不是版本行）
NUM ALPHA  := 1A, 2A, 1B, …           （正式版 + 后缀检查）
特殊后缀    := R（项目级配置 ⇒ AR / 1R / 1AR）
info_marker := -INFO                   （信息参考版，见下）
```

⚠️ **三个 PCS 专有决定**（都要登记 SPEC 修订）：
1. `NUM` 从 **1** 起（D-3）⇒ 标准的 `Rev 0`（IFC 保留位）在 PCS 里**不存在**；
2. `AS_BUILT` 走**普通数字 rev**（REF-STD-038 明写 as-built = "One numerical rev higher than last"）
   ⇒ **不用** SUP-004 §3.1 的 `AS-BUILT` 字符串码（T-11 的不一致）;
3. `INFORMATION_ONLY` 用 `-INFO` 标记 ⇒ 因为**每行版本必须有唯一 rev**
   （`current_version_ids` 靠 `rev == current_rev` 定位当前版本 ⇒ 重复 rev 会 500）
   ⇒ 而 SUP-004 说信息参考「**不改变版本号**」⇒ 两者不能同时满足 ⇒ 取「唯一 + 可辨」。

---

## 三、**目的 → 下一 rev**（SUP-004 §3.2 递增表 · 逐条落成）

| 当前 rev | 目的类 | 下一 rev | 依据 |
|---|---|---|---|
| `'0'`（无版本） | 开发类 | `A` | §3.1 `DEVELOPMENT` |
| `'0'`（无版本） | 正式类 / AS_BUILT | `1` | §3.1 `FORMAL`（PCS 从 1 起）|
| `A` | 开发类 | `B` | §3.2「A → B」|
| `B` | 开发类 | `C` | §3.2「B → C」|
| `C` | 开发类 | `D` | §3.2「C → D 或 0」⇒ **D 可续** |
| `C` | 正式类 | `1` | §3.2「C → 升为正式」|
| `1`（正式） | 开发类 | `1A` | §3.2「0 → 0A 数字版本 + Alpha 后缀」|
| `1A` | 开发类 | `1B` | §3.2「0A → 0B 后缀 Alpha 递增」|
| `1B` | 正式类 | `2` | §3.2「0B → 1 数字递增，清除 Alpha 后缀」|
| 任意 | AS_BUILT | 数字 + 1 | REF-STD-038 as-built 行 |
| 任意 | INFORMATION_ONLY | `<当前 base>-INFO` | §3.2「不改变版本号」+ PCS 唯一性折中 |
| 任意 | **VOID** | **禁止**（409）| **D-1：作废不产版** |

⚠️ **数字计数器**：`NUM` 取「全部版本行里**纯数字** rev 的最大值 + 1」
⇒ `1A` 的 base 是 1 ⇒ 正式版下一个是 **2**（不是 1A+1）
⇒ ⚠️ 唯一索引 `uq_deliverable_versions_numeric_rev` **只约束纯数字** ⇒
   `1A` / `1-INFO` / `AR` 都不受约束（标准允许字母版重复）。

---

## 四、落地清单（**五个子批 · 逐个提交**）

### I-1 rev 序列器（核心 · TODO-255 主体）

- 新模块 `app/services/revision_sequence.py`（**纯函数 · 零 `app.*` import** ⇒ 不触分层棘轮）：
  - `parse_rev(rev) -> RevCode`（stage / numeric / alpha / special / info）
  - `next_rev(current_rev, existing_revs, *, version_purpose, special_suffixes) -> str`
  - 目的分类：`ALPHA_PURPOSES` / `FORMAL_PURPOSES` / `AS_BUILT` / `INFORMATION_ONLY` / `VOID`
- `DeliverableService._next_rev` 改签名（加 `version_purpose` + `special_suffixes`）
  ⇒ **唯一调用方** `create_version_row` ⇒ 加参 ⇒ **契约零变化**（内部方法）
- `create_version_row` 读项目级配置（`projects.version_sequence_*`）⇒ 传后缀
- ⚠️ **VOID 走 `issue` ⇒ 409**（新错误码 `DELIVERABLE_VOID_NOT_ISSUABLE`）

### I-2 项目级序列配置落地 + 死配置清理（TODO-255③）

- `projects.version_sequence_allowed_purposes`：**旧词表 → 13 值**（schema 改）
  ⇒ **消费**：签发目的不在列表 ⇒ 409 `VERSION_PURPOSE_NOT_ALLOWED`
  ⇒ ⚠️ **迁移必须先把旧值置 NULL**（否则历史项目全被拒）
- `projects.version_sequence_skip_alpha_versions`：**消费** ⇒ True ⇒ 开发类目的 409
- **新列** `projects.version_sequence_special_suffixes`（JSONB 列表）⇒ **消费** ⇒ `R` 后缀
- 模板 schema `VersionSequenceConfig`：`allowed_purposes` 换 13 值 `Literal`
  + 新增 `special_suffixes`（默认 `[]`）⇒ **契约变化** ⇒ 滚 baseline + 前端类型重生成
- ⚠️ **默认值改成「不限制」**（空列表 = 不限）⇒ 否则新模板会把签发全拒

### I-3 作废附记（D-1 落地 · TODO-256）

- `deliverables.void_note`（Text · 可空）——作废时写入（原因 / 操作人 / 时间）
- `cancel_change_notice` 写 `void_note` + 审计（审计**已有** ⇒ 附记是**给人看的**那一份）
- `issue` 拒 `VOID` 目的（与 I-1 同一处闸）

### I-4 version_description + customer_approval_date（SUP-004 §4.1）

- `deliverables.version_description`（String(200) · 可空）⇒ 签发时写入当前版本说明
  ⇒ 进 `DeliverableResponse`（可选字段）⇒ 契约变化 ⇒ 滚 baseline
- `deliverable_versions.customer_approval_date`（**今天的死列**）⇒ 代录路径**一并写**
- 「正式版必填」校验：矩阵含 `sign_role == 'CUSTOMER'` 的必需步骤时
  ⇒ 批准前必须有 `customer_approval_date` ⇒ 否则 409 `CUSTOMER_APPROVAL_DATE_REQUIRED`
  ⇒ 客户步骤签署时**自动记日期**

### I-5 文档 + 台账

- 对照表 §五 的批次方案**统一**（现在两份文档两套 B-1~B-5 ⇒ 以本批为准重写）
- **SPEC 修订登记**（D-1 / D-3 / `AS-BUILT` 码 / `-INFO` 标记 / `R` 后缀口径）
- 闭 **TODO-255 / 256 / 257** ⇒ 正文逐字进归档

---

## 五、验证（车道逐条列名 · 跑没跑 + 多少 passed）

默认 · `pcs_test` · PG · E2E · 视觉 · 前端 typecheck/lint/test ·
ruff · SAST · payload coverage · gate_08 --check-baseline · 迁移幂等 ·
文档闸 + 台账闸 · 模块依赖 · 告警规则 · 镜像扫描 · 四库 `alembic check`（各独立进程 + 直查库）

⚠️ **变异自证**（每条棘轮都要看它红）：
删 rev 分类 ⇒ 字母版用例红 · 退回 `max(numeric)+1` ⇒ 序列用例红 ·
去掉 allowed_purposes 消费 ⇒ 闸例红 · 去掉 skip_alpha 消费 ⇒ 闸例红 ·
去掉 VOID 闸 ⇒ 用例红 · 去掉 `-INFO` ⇒ 唯一性用例红

---

## 六、尚未解决的问题

1. **签署要求按版本类型自动适配**（SUP-004 §3.3.10.9(2) · T-08）——
   PCS 的签署步骤来自**交付物绑定的矩阵**（`deliverable.matrix_id`），
   而**矩阵不按 `version_purpose` 选** ⇒ ⇒ ⇒ 开发类（Alpha）版本今天会走
   **变更单的三步矩阵**（含 `APPROVER` 审定）⇒ ⇒ ⇒ 与标准的「Alpha 不要求客户/审定」不符。
   ⇒ 本批**只登记**（矩阵选择 = 大改 ⇒ 须先写计划）。
2. **SUP-004 §3.5 的其余 5 项配置**没做：`sequence_name` / `alpha_start` /
   `numeric_start` / `rev0_clear_alpha`（D-2 已裁不做）/ `enable_as_built` /
   `enable_information_only` ⇒ ⇒ ⇒ **alpha_start / numeric_start 与 D-3 相冲**
   （D-3 已裁「从 1 起」）⇒ ⇒ ⇒ 不做成配置项。
3. **版本代码手动指定**（SPEC §3.2「允许用户手动指定版本代码」）—— 本批**不做**
   ⇒ 手动指定要过「在有效序列内」的校验器 ⇒ 随 I-1 的序列器一起做更省。
4. **`deliverable_versions.description` vs `deliverables.version_description` 两处**
   ⇒ SUP-004 §4.1 叫 `version_description`；PCS 版本侧那列叫 `description`（早于 SUP-004）
   ⇒ ⇒ ⇒ **改名 = 破坏性迁移** ⇒ 本批**只加不改名** ⇒ 差异登记。
5. **`-INFO` 标记进 rev 串** ⇒ 报告 / 前端 rev box 的**展示宽度**要跟着调
   （`rev` 列 `String(20)`，够用）⇒ 但**前端**版本时间线的展示规则本批**没改**。
6. **`AS_BUILT` 走数字 rev** ⇒ 与 SUP-004 §3.1 的 `AS-BUILT` 字符串码不一致
   ⇒ ⇒ ⇒ **登记 SPEC 修订**（T-11 的处置）。
7. **字母 rev 允许重复**（用户 2026-12-07 裁决）—— 但本批的序列器**不会**主动复用字母
   ⇒ ⇒ ⇒ 「允许重复」只是**不做唯一约束**（已是现状）⇒ 复用是**人工**行为。
8. **R 后缀 ⇒ 数字 rev 不再是纯数字** ⇒ `uq_deliverable_versions_numeric_rev`
   对 R 项目**不再生效** ⇒ ⇒ ⇒ 数值唯一性在 R 项目里**靠应用层**（本批实现了）⇒ 登记。
