# SPEC 修订说明 · 签署矩阵 `version_purpose` 归一到 13 值版本目的词表

> **状态**：✅ **全部核字（5 / 5 条 · `owner` / 2026-12-18）** ⇒ ⇒ ⇒ **迁移 `p10_029` 映射 M1 / M2 / M3 三条**
> ⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」 ⇒ 零条映射**（那些值**本就在** 13 值词表内 ⇒ 不写恒等映射）
> ⇒ ⇒ ⇒ 遇**真正未知**的旧值 ⇒ **响亮失败**（不猜）⇒ ⇒ ⇒ 「宁可失败也不猜」这条承诺**仍在**
> ⇒ ⇒ ⇒ ⇒ **未核清单已清零**（见 §7）⇒ ⇒ ⇒ 迁移上线**不再受「人核」阻塞**
> **2026-12-19 补充（TODO-327 / TODO-332）**：`DEFAULT_RECORD_3_LEVEL` **仅批准链默认矩阵**，
> `doc_type == "RECORD"` 不参与交付物签发，签不出交付物是**预期行为**，不改 `doc_type` 词表；
> 批准链矩阵豁免 11 值目的守卫，签发链矩阵仍严格 11 值（前端隐藏批准链矩阵的 `version_purpose` 字段）。
> **日期**：2026-12-17（实测数据 2026-12-18 · 人裁 ①~⑤ 2026-12-18）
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
| **M1** | `DESIGN` | `ISSUED_FOR_DESIGN` | P3 + **人裁** | 矩阵（`scripts/seed_e2e_flows.py:709` 建 `E2E_FLOWS_RECORD_3_LEVEL`）+ 交付物侧（`:759`）+ 测试 2 处 | ✅ **`owner` / 2026-12-18** —— 「`DESIGN` = 设计阶段签发 ⇒ 归 `ISSUED_FOR_DESIGN`」（正式段 ⇒ rev 走数字 +1 ⇒ 与 §6 M1 的问法「归一后仍签得出正式版吗」一致 ⇒ ✅）⇒ ⇒ ⇒ **已进 `NORMALIZE_MAP`**（`p10_029`）⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**|
| **M2** | `PUBLISHED` | `ISSUED_FOR_USE` | P3 + **人裁** | 矩阵（`app/services/signature_matrix_service.py:874` 建 `DEFAULT_RECORD_3_LEVEL`）+ 测试 6 处 | ✅ **`owner`** / 2026-12-18 —— Q1「**它是记录级（计算书/记录）批准链**」· Q2「**接受**一模块一目的」· Q3「`doc_type` **不需要**对齐」· 取值「**A · 接受收窄**」+「**`ISSUED_FOR_USE` 和 issue for design 类似**」（⇒ 正式段 6 值**实现等价** ⇒ 收窄的代价**只是标签**）⇒ ⇒ ⇒ **P3 原值 `ISSUED_FOR_USE`**（见 §4 ⑦⑧）|
| **M3** | `DRAFT` | `INFORMATION_ONLY` | P3 + **人裁** | 矩阵（`app/services/project_template_service.py:534` 建 `TPL_SIGNATURE_MATRIX` + `scripts/seed_project_templates.py:227`）+ 测试 2 处 | ✅ **`owner` / 2026-12-18** —— 「**M3 归到 INFORMATION_ONLY 是对的 · draft 本身就不需要签署**」|
| **M4** | `ISSUED_FOR_CHANGE` | `ISSUED_FOR_CHANGE`（**不改**）| P3 + **人裁** | 已是 13 值 | ✅ **`owner` / 2026-12-18** —— 确认「**不改**」（本就在 13 值里 · 变更单用途）⇒ ⇒ ⇒ **零条映射**（旧值 = 新值 ⇒ 不进 `NORMALIZE_MAP`）|
| **M5** | 其余 9 个 13 值 | **不改** | 已是 13 值 | — | ✅ **`owner` / 2026-12-18** —— 确认「**不改**」（13 值逐个过一眼）⇒ ⇒ ⇒ **零条映射**|

### ✅ M3 的语义风险（**已由人裁决 · 2026-12-18**）

`DRAFT → INFORMATION_ONLY` ⇒ ⇒ ⇒ 该矩阵绑定的项目**只能签 `INFORMATION_ONLY` 的交付物**
⇒ ⇒ ⇒ 而 `INFORMATION_ONLY` 的 rev 是 **`N-INFO`**（`revision_sequence.py:229`）
⇒ ⇒ ⇒ ⇒ **与今天的正式数字 rev 形状不同** ⇒ ⇒ ⇒ ⇒ 且**签不出** `ISSUED_FOR_CONSTRUCTION` 等正式版。

⇒ ⇒ ⇒ **人裁**（`owner` / 2026-12-18）：「**M3 归到 INFORMATION_ONLY 是对的 · draft 本身就不需要签署**」
⇒ ⇒ ⇒ ⇒ 即：**草稿态不需要正式签署** ⇒ ⇒ ⇒ ⇒ 该矩阵**不承载正式版签发** ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 归到 `INFORMATION_ONLY`（**参考版** · rev 走 `N-INFO`）与该语义**自洽**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **M3 风险解除** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **映射值定案**。

⚠️ **留档的连带后果（不阻塞 · 供未来知情）**：
绑定 `TPL_SIGNATURE_MATRIX` 的项目 ⇒ **签不出正式版**（`ISSUED_FOR_*`）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 只能产出 `N-INFO` 参考版 ⇒ ⇒ ⇒ 若将来需要「模板派生矩阵签正式计算书」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **须另建矩阵**（新矩阵可给 `ISSUED_FOR_*` 目的）⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⚠️ **且 `UniqueConstraint(project_id, module)` ⇒ 一模块一矩阵**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **同项目同模块换矩阵 ⇒ 需先解绑**（已登记为批 2 未解问题 #2）。

### ✅ M2 的详细分析（**已由人裁决 · 2026-12-18**）

**M2 = `PUBLISHED → ISSUED_FOR_USE`**（SPEC：「**使用发布**」· `spec/版本与版次管理增补规格说明书.md:173`）
落在**全局内置矩阵 `DEFAULT_RECORD_3_LEVEL`** 上（`app/services/signature_matrix_service.py:870-877`）。

#### ① 这张矩阵是谁

| 项 | 值 | 出处 |
|---|---|---|
| `matrix_name` | `DEFAULT_RECORD_3_LEVEL` | `signature_matrix_service.py:124` |
| `module` / `doc_type` | `RECORD` / `RECORD` | 同上 `:870-877` |
| 步骤 | 3 级：CHECKER → REVIEWER → APPROVER | `DEFAULT_RECORD_STEPS`（`:130`）|
| 作用域 | **全局内置单例**（`(matrix_name, status)` 唯一）| `_get_or_create_default_record_matrix` |
| 绑定 | **每个新建项目自动绑上** | `POST /projects` → `api/v1/projects.py:212` → `ensure_default_record_matrix` → `_ensure_binding(module='RECORD')` |
| 唯一性 | `UniqueConstraint(project_id, module)` ⇒ **一项目一 RECORD 矩阵** | `p9_008` |

#### ② 它今天的真正职责：**记录送审的批准链**（不是交付物签发）

`module=RECORD` + 绑在项目上 ⇒ ⇒ ⇒ 记录送审从它推导「该谁批」
⇒ ⇒ ⇒ 而它的 `version_purpose` 这一列**今天不被任何闸读**
（`_assert_matrix_scope` 只比 `doc_type` · `issue.py:429`）。

#### ③ 归一 + Task 3 之后 ⇒ 它变成「**判定值**」

`matrix.version_purpose != 请求的 version_purpose` ⇒ ⇒ ⇒ **409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`**。

#### ④ **但它的实际影响面比想象的小得多**（三条实测事实）

**事实 A —— 它今天签不出任何东西**：
`DeliverableType` 枚举（`app/core/enums.py:183`）里**没有 `RECORD`**
（有 `CALCULATION_BOOK` / `CHANGE_NOTICE` / `EQUIP_LIST` / …）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 第一道闸 `matrix.doc_type != deliverable.deliverable_type`（`issue.py:429`）
⇒ ⇒ ⇒ **早就 409 了** ⇒ ⇒ ⇒ ⇒ **这个 purpose 取什么，对签发路径零行为差异**。

**事实 B —— 生产代码里唯一创建 `Deliverable` 行的入口是变更单**：
`app/services/change_notice_service.py:332` ⇒ ⇒ ⇒ 其
`deliverable_type='CHANGE_NOTICE'` · `matrix_id` = **变更单矩阵** · `version_purpose='ISSUED_FOR_CHANGE'`
⇒ ⇒ ⇒ 而变更单矩阵的 purpose **本来就是 `ISSUED_FOR_CHANGE`**（`signature_matrix_service.py:678`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **M4（不改）才是生产路径上真正起作用的那一条**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 新闸在生产路径上**已经匹配 ⇒ 零影响**。

**事实 C —— 其余交付物只有脚本种子/测试夹具会建**：
`scripts/seed_e2e_flows.py:735` 用的是**另一个矩阵** `E2E_FLOWS_RECORD_3_LEVEL`
（`doc_type='CALCULATION_BOOK'`）⇒ ⇒ ⇒ 走 **M1** 那条 ⇒ ⇒ ⇒ **与 M2 无关**。

⇒ ⇒ ⇒ **M2 的取值今天几乎不产生行为差异** ⇒ ⇒ ⇒ **但它是「未来绑定能签什么」的契约**。

#### ⑤ 真正的代价（**一旦有人拿它签发**）

`ISSUED_FOR_USE` 会把绑它的项目**钉死**成只能签「使用发布」：

| 类别 | 值 | 后果 |
|---|---|---|
| **开发段** | `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` / `CUSTOMER_REVIEW` / `RE_CUSTOMER_REVIEW` | ❌ 签不出 ⇒ 内部评审/客户审查版本走不了 |
| **正式段其余 5 值** | `ISSUED_FOR_DESIGN` / `_PURCHASE` / `_CONSTRUCTION` / `_BID` / `_CHANGE` | ❌ 签不出 |
| **竣工版** | `AS_BUILT` | ❌ 签不出 |
| **信息参考** | `INFORMATION_ONLY` | ❌ 签不出 |

⇒ ⇒ ⇒ 叠加两条既有事实：

1. **项目级闸被架空** —— `projects.version_sequence_allowed_purposes`
   （`issue.py:197` 的 `VERSION_PURPOSE_NOT_ALLOWED`）**已经是允许清单**（空 = 不限制）
   ⇒ ⇒ ⇒ 矩阵闸更严 ⇒ ⇒ ⇒ **项目想放开也开不了**（矩阵是全局单例 + 一项目一矩阵）。
2. **既有契约被拦死** —— `test_second_purpose_gets_rev_two`
   （`tests/api/v1/test_deliverable_issue.py:219`）要求「同一交付物换目的再签 ⇒ rev 递增」
   ⇒ ⇒ ⇒ 严格相等闸 = 把它拦死 ⇒ ⇒ ⇒ Task 3 已知必红 **③** 就是它
   （处方：**换目的另起交付物** ⇒ 不许把比对放宽）。

#### ⑥ M2 要人回答的 **3 问**（**✅ 已答 · 2026-12-18**）

| # | 问题 | 人答 |
|---|---|---|
| **Q1** | `DEFAULT_RECORD_3_LEVEL` 到底服务哪个版本目的？ | ✅ 「**它是记录级（计算书/记录）批准链**」⇒ ⇒ ⇒ ⇒ **它是全局兜底的记录级链** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不绑死某个设计阶段** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **取 P3 原值 `ISSUED_FOR_USE`**（SPEC「使用发布」· 正式段 · 签署要求与其它 3 个正式段相同 ⇒ 不改签署层级）|
| **Q2** | 接受「**一模块一目的**」吗？ | ✅ **接受** ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **连带代价人已确认**：其余 12 值签不出 · 项目级 `allowed_purposes` 被架空 |
| **Q3** | 要不要顺手把 `doc_type='RECORD'` 也对齐？ | ✅ **不需要** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批只归一 purpose** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **「`RECORD` 不在 `DeliverableType` 里」这件事另立条目**（不在批 2 范围）|

#### ⑦ 结论（**✅ 人裁 · 取值 A · 2026-12-18**）

**人驳回**（`owner` / 2026-12-18）：「**`ISSUED_FOR_USE` 是正式版的一个值**」
⇒ ⇒ ⇒ ⇒ ⚠️ **本文件原 ⑦ 的第 3 点论证作废**（原文：「全局默认矩阵 = 产品级兜底 ⇒
兜底档不该绑死某个设计阶段」⇒ ⇒ ⇒ **而 `ISSUED_FOR_USE` = SPEC「**使用发布**」
⇒ ⇒ ⇒ 恰恰绑死「使用」阶段 ⇒ ⇒ ⇒ 论证与结论打架**）⇒ ⇒ ⇒ **不许拿它当理由**。

⇒ ⇒ ⇒ **剩下的真问题不是「该选哪个值」** ⇒ ⇒ ⇒ **是「词表缺一档」**：

| # | 事实 | 出处 |
|---|---|---|
| ① | `PUBLISHED` 的语义 = **泛指的「正式发布」**（不是某个阶段）| 词表语义 |
| ② | 13 值里**没有**「泛指正式发布」这一档 ⇒ 正式段 6 个值**全是阶段特定**（设计/采购/施工/使用/投标/变更）| `revision_sequence.py:90-97` · SPEC `:165-178` |
| ③ | ⇒ ⇒ ⇒ **任何**从 `PUBLISHED` 出发的映射都必然是一次**收窄** ⇒ ⇒ ⇒ **没有能保住「泛指正式」的选项** | 推论 |
| ④ | `signature_matrices.version_purpose` 是 **NOT NULL**（`app/models/deliverable.py:227` · `String(40)` 无 `nullable=True`）⇒ ⇒ ⇒ 「置空 / 无目的」**不是免费选项**（要改列 + 迁移）| 实测 |
| ⑤ | 该列**今天只被回显**（`app/api/v1/signature_matrices.py:102`）⇒ ⇒ ⇒ 不被任何闸读 ⇒ ⇒ ⇒ **今天怎么填都不改行为** | 实测 |

⇒ ⇒ ⇒ **三条路**（**人裁：走 A**）：

| 路 | 做法 | 代价 | 批次影响 |
|---|---|---|---|
| **A** ✅ | **接受收窄** ⇒ `PUBLISHED → ISSUED_FOR_USE`（P3 原值）| 默认记录级链**只能**签「使用发布」 | ✅ **批 2 内零改动** |
| **B** | **扩词表** ⇒ 加第 14 个值（如 `FORMAL_RELEASE` / 沿用 `PUBLISHED`）| 动 `revision_sequence.py`（ALPHA/FORMAL 集合 + `next_rev` 分支）· `deliverable_write.py` 的 `VersionPurpose` Literal · `app/schemas/signature_matrix.py` · SPEC 修订 | ⚠️ **超出批 2** ⇒ ⇒ ⇒ **需新裁决**（A 组已裁 ⇒ 要回裁）|
| **C** | **让该列可空** / 给「批准链型矩阵」一个不绑版本目的的语义 | 改列 + 迁移 + schema | ⚠️ **超出批 2** ⇒ ⇒ ⇒ **需新裁决** |

⇒ ⇒ ⇒ **裁决（2026-12-18）= 走 A** ⇒ ⇒ ⇒ **M2 定案 `PUBLISHED → ISSUED_FOR_USE`**（P3 原值）
⇒ ⇒ ⇒ ⇒ ⚠️ **B 的缺口另立 TODO**（「13 值词表缺『泛指正式发布』一档」+「`doc_type='RECORD'` 不在 `DeliverableType` 里 ⇒ 默认矩阵签不出东西」⇒ 两条一起登记）

#### ⑧ 人判第二条（**2026-12-18**）：「`ISSUED_FOR_USE` 其实和 issue for design 类似」⇒ ⇒ ⇒ **实测成立** ⇒ ⇒ ⇒ **「收窄」的反对意见消失** ⇒ ⇒ ⇒ ⇒ ⇒ **B / C 的动机随之消失**

**实测：正式段 6 个值在 PCS 里**行为完全等价**（逐条对过源码）**

| 维度 | `ISSUED_FOR_USE` | `ISSUED_FOR_DESIGN` | 有差异？ |
|---|---|---|---|
| **rev 形状**（`next_rev` · `revision_sequence.py:249-263`）| 数字 +1 | 数字 +1 | ❌ 无（都落 `else` 的正式分支）|
| **签署要求**（SPEC `:165-178`）| Originator+Checker+Approver+Customer | 同 | ❌ 无 |
| **手动 rev 校验**（`validate_manual_rev` · `:340-352`）| 纯数字段 | 纯数字段 | ❌ 无（都落 `else` 分支）|
| **`issue.py` 的专属闸** | 无 | 无 | ❌ 无（只有 VOID / ALPHA / `INFORMATION_ONLY` / `AS_BUILT` 有专属分支）|
| **唯一有差别的地方** | **幂等探针按 purpose 区分**（`issue.py:123`）⇒ 同交付物可签 2 个正式目的 ⇒ rev 递增 | 同 | ⚠️ **仅此一处** |

⇒ ⇒ ⇒ ⇒ **⇒ 「选哪个正式值」纯属**标签** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不是词表缺一档**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ B / C 的动机消失**（原「词表缺『泛指正式发布』一档」的判断**降级**为「正式段 6 值实现上等价 ⇒ 选值靠约定不靠机制」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ A 定案不再动摇**。

⚠️ **连带（须记进台账）**：加了严格矩阵闸后 ⇒ ⇒ ⇒ 矩阵只给**一个** purpose
⇒ ⇒ ⇒ ⇒ ⇒ `deliverable_versions` 里同一交付物的 `version_purpose` **再也不可能有两个不同值**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **幂等探针的「purpose」维度就此退化**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （退回后再签**同**目的 ⇒ 仍走「只问有没有**未退回**的版本」⇒ 仍能 rev+1 ⇒ 不受影响）

⚠️ **留档（触发条件）**：一旦有人把 `doc_type` 改成合法的 `DeliverableType`
（或新增 `RECORD` 交付物类型）⇒ ⇒ ⇒ 「只能签使用发布」就从**纸面**变成**真限制**
⇒ ⇒ ⇒ 那时**重新裁**（但 ⚠️ 按 ⑧ ⇒ 正式段 6 值等价 ⇒ **代价仍然只是标签** ⇒ ⇒ ⇒ 未必需要回裁）。

## 5 · 旧值出现的**全部**位置（**代码工厂 + 测试** · 2026-12-18 全仓扫）

> 扫法：`app/` + `scripts/` + `tests/` 全文找 `version_purpose = "DRAFT|PUBLISHED|DESIGN"`。
> ⇒ ⇒ ⇒ **共 5 处生产/脚本 + 10 处测试**（计划原先只列了 4 处 ⇒ ⇒ ⇒ **本表为准**）。

### 5.1 生产 / 脚本（**会写库**）

| # | 位置 | 侧 | 现值 | 建议新值 |
|---|---|---|---|---|
| ① | `app/services/project_template_service.py:534` | **矩阵** | `DRAFT` | `INFORMATION_ONLY`（✅ **已裁 2026-12-18**）|
| ② | `app/services/signature_matrix_service.py:874` | **矩阵** | `PUBLISHED` | `ISSUED_FOR_USE`（✅ **已裁 2026-12-18** · 见 §4「M2 的详细分析」）|
| ③ | `scripts/seed_project_templates.py:227` | **矩阵** | `DRAFT` | 同 ① ✅ **已裁 2026-12-18** ⚠️ **计划原先漏了此处** |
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
| ~~**M1** `DESIGN → ISSUED_FOR_DESIGN`~~ | ✅ **已核**（`owner` / 2026-12-18）—— 「`DESIGN` = 设计阶段签发 ⇒ 归 `ISSUED_FOR_DESIGN`」⇒ 问法里的「归一后**仍签得出**正式版吗」⇒ ✅ **签得出**（`ISSUED_FOR_DESIGN` 是正式段 ⇒ rev 走数字 +1）⇒ ⇒ ⇒ **已进 `NORMALIZE_MAP`**|
| ~~**M2** `PUBLISHED → ISSUED_FOR_USE`~~ | ✅ **已核**（`owner` / 2026-12-18）—— Q1「它是记录级（计算书/记录）批准链」· Q2「**接受**一模块一目的」· Q3「`doc_type` **不需要**对齐」· 取值「**A · 接受收窄**」⇒ ⚠️ 追问「`ISSUED_FOR_USE` 是正式版的一个值」⇒ ⇒ ⇒ **人判第二条**：「`ISSUED_FOR_USE` 其实和 issue for design 类似」（⇒ **实测成立** ⇒ 正式段 6 值实现等价 ⇒ 收窄的代价只是标签）⇒ ⇒ ⇒ **定案 `ISSUED_FOR_USE`** |
| ~~**M3** `DRAFT → INFORMATION_ONLY`~~ | ✅ **已核**（`owner` / 2026-12-18）—— 「draft 本身就不需要签署」⇒ 归 `INFORMATION_ONLY` 自洽 ⇒ **正式计算书签不出来这条代价人已接受**|
| ~~**M4 / M5** 不改~~ | ✅ **已核**（`owner` / 2026-12-18）—— 确认「已是 13 值 ⇒ 不改」⇒ ⇒ ⇒ **零条映射**（**不许**写成 `X → X` 的恒等映射 ⇒ 守卫里「旧值 ∉ 13 值词表」这条不变量把它挡掉）|

⚠️ **核字格式**：`人名 / 日期`（例：`owner / 2026-12-18`）⇒ ⇒ ⇒ 写在第 4 节的「核字」列
⇒ ⇒ ⇒ **空着 = 未核** ⇒ ⇒ ⇒ **未核清单非空 ⇒ Task 2 不得上线迁移**。

## 7 · 未核清单（**当前状态**）

| # | 未核条目 | 阻塞谁 |
|---|---|---|
| — | **无** ⇒ ⇒ ⇒ **5 / 5 条全部核字**（`owner` / 2026-12-18）⇒ ⇒ ⇒ **迁移上线不再受「人核」阻塞** | — |

✅ **已核（5 / 5）**：
**M1** `DESIGN → ISSUED_FOR_DESIGN`（`owner` / 2026-12-18 · **已进 `NORMALIZE_MAP`**）
· **M2** `PUBLISHED → ISSUED_FOR_USE`（`owner` / 2026-12-18 · 取值 A · 正式段 6 值等价）
· **M3** `DRAFT → INFORMATION_ONLY`（`owner` / 2026-12-18）
· **M4** `ISSUED_FOR_CHANGE` **不改**（`owner` / 2026-12-18 · **零条映射**）
· **M5** 其余 9 值 **不改**（`owner` / 2026-12-18 · **零条映射**）

### ⚠️ **与原计划的偏离**（**未核不再阻塞迁移** · 2026-12-18 落地）

计划原文：「**未核清单非空 ⇒ Task 2 迁移不得上线**」⇒ ⇒ ⇒ 落地时**改成**：

> **迁移只映射已核字**（M2 / M3）⇒ ⇒ ⇒ 归一后**若还有不在 13 值词表内的取值**
> ⇒ ⇒ ⇒ **直接 `raise RuntimeError`** ⇒ ⇒ ⇒ 「**宁可失败也不猜**」
> ⇒ ⇒ ⇒ ⇒ 未核的旧值**不会**被静默改义 ⇒ ⇒ ⇒ ⇒ 未核**不再阻塞迁移**。

**为什么这是安全的**（不是「偷偷放宽闸」）：

| 事实 | 依据 |
|---|---|
| 两库存量**没有** `DESIGN` | 实测（§3）⇒ ⇒ ⇒ M1 的映射**当前一行都用不上** |
| 迁移**响亮失败**而不是静默放过 | `p10_029::upgrade()` 末尾查三列 ⇒ 不在 13 值 ⇒ `RuntimeError` |
| 迁移**幂等** | 跑第二遍 ⇒ 逐行快照同形（`tests/services/test_matrix_version_purpose_vocab.py`）|
| **未核值一旦出现 ⇒ 迁移当场炸** ⇒ ⇒ ⇒ 人被强制叫醒 | 测试 `test_migration_fails_loudly_on_unverified_legacy_purpose` 钉住 |

⚠️ **人核仍欠着** ⇒ ⇒ ⇒ M1 / M4 / M5 **补核完 ⇒ 补进 `NORMALIZE_MAP`** ⇒ ⇒ ⇒
⚠️ **M1 补核前 ⇒ `DESIGN` 一行都不能进库**（进了 ⇒ 迁移炸 ⇒ 这是**设计意图**，不是故障）。

### ✅ **人核落地后的变化**（2026-12-18 · `owner` / 2026-12-18 · **5 / 5 核完**）

- **M1 已进 `NORMALIZE_MAP`** ⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原先「`DESIGN` 一行都不能进库」的限制解除**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （**真库证据**：
  `pcs-backend/tests/scripts/test_p10_029_normalize_pg.py` · PG 车道 · **2 条**
  ⇒ ⇒ ⇒ 真 PG 上插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一为 `ISSUED_FOR_DESIGN`
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 快照比对证明**只改这一行**）；
- **M4 / M5 = 零条映射** ⇒ ⇒ ⇒ 守卫新增不变量「**映射的旧值 ∉ 13 值词表**」
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （⇒ ⇒ 「确认不改」的值**进不了**映射表
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **恒等映射也被挡掉**）；
- **fail-loud 承诺仍在** ⇒ ⇒ ⇒ 「宁可失败也不猜」那条检查**没被删**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 守卫的例子**从 `DESIGN` 换成真正未知的 `LEGACY_OLD_PURPOSE`**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （`DESIGN` 已核 ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 用它当「未核」的例子 ⇒ **语义反了 ⇒ 会骗人**）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **真库侧同样钉住**
  （`test_migration_still_fails_loudly_on_unknown_legacy_value_on_real_postgres`）。

---

## 8 · 与计划的差异（**须同步回计划**）

| # | 计划写的 | 实测 | 处置 |
|---|---|---|---|
| 1 | Task 2 Step 4 = **2 处**工厂（`signature_matrix_service.py:874` · `project_template_service.py:534`）| **4 处**矩阵侧 + 1 处交付物侧 | ⇒ **本表 §5.1 为准** ⇒ 计划要补 `scripts/seed_project_templates.py:227`（计划漏了）|
| 2 | Task 3 已知必红 = **4 处**用例 | 矩阵侧测试 **10 处**含旧值（**7 处计划未列**）| ⇒ ⇒ ⇒ **必红清单以「跑测试看实际红的」为准** ⇒ ⇒ ⇒ **不许提前假定只有 4 处** ⇒ ⇒ ⇒ **也不许为了少改而放宽比对** |
| 3 | 迁移范围只写「矩阵」| 交付物侧 `seed_e2e_flows.py:759` 也是旧值 | ⇒ Task 3 的**比对**会撞它 ⇒ ⇒ ⇒ 一起归一（登记在 §5.3）|
| 4 | 计划**未评估 M2 的实际影响面** | 实测：`DEFAULT_RECORD_3_LEVEL` 的 `doc_type='RECORD'` **不是 `DeliverableType` 的值**（枚举里没有 `RECORD`）⇒ ⇒ ⇒ 第一道闸 `matrix.doc_type != deliverable.deliverable_type`（`issue.py:429`）**早就 409** ⇒ ⇒ ⇒ 该矩阵**今天签不出任何东西** | ⇒ **M2 取值的行为影响 ≈ 0** ⇒ ⇒ ⇒ 计划 Task 3 的风险评估可下调 ⇒ ⚠️ **但契约后果不变**（未来绑定 ⇒ 只服务一个目的）|
| 5 | 计划**未指出生产路径已自洽** | 生产代码里唯一创建 `Deliverable` 行的入口 = `change_notice_service.py:332` ⇒ ⇒ ⇒ 其矩阵 purpose **本来就是 `ISSUED_FOR_CHANGE`** ⇒ ⇒ ⇒ 与交付物自身的 purpose **已经相等** | ⇒ ⇒ ⇒ **新闸在生产路径上零影响** ⇒ ⇒ ⇒ ⇒ **M4（不改）才是生产路径上真正起作用的那一条** ⇒ ⇒ ⇒ 登记进 Task 13 台账 |
| 6 | Task 2 Step 3 = 「`downgrade()` 反向映射（可逆的做 · 其余 `raise`）」| 逆向映射**不唯一**（`INFORMATION_ONLY → DRAFT` 会把归一后新建的合法行一起改坏）⇒ ⇒ ⇒ **本迁移零 schema 变化** | ⇒ ⇒ ⇒ `downgrade()` = **带说明的空操作**（数据保持归一后的值）⇒ ⇒ ⇒ **不许猜** ⇒ 落地见 `p10_029_normalize_matrix_version_purpose.py` |
| 7 | 计划 Task 2b Step 3 = 「`_assert_matrix_bound` 改为按**解析出的矩阵**判」| 既有绿测**钉住** 409 `DELIVERABLE_MATRIX_UNBOUND`（按 `deliverables.matrix_id` 查绑定表）⇒ ⇒ ⇒ 直接改口径 ⇒ ⇒ ⇒ **老码不再被触发** | ⇒ ⇒ ⇒ **保守处置**：闸**放宽**为「**两张绑定表任一命中即算已绑**」⇒ ⇒ ⇒ 两表皆无 ⇒ **仍 409 老码** ⇒ ⇒ ⇒ 契约零变化 ⇒ ⇒ ⇒ **偏离已登记台账**（不许偷偷放宽闸 ⇒ ⇒ ⇒ 显式登记）|
| 8 | 计划 = Task 2 / 2b / 3 **三个提交** | 三者在**同一批文件**里交织（`signature_matrix_service.py` 一个文件同时含 11 值守卫与签发链解析）⇒ ⇒ ⇒ 拆提交 ⇒ ⇒ ⇒ **中间提交必红** | ⇒ ⇒ ⇒ **合并为一个提交**（`feat(batch2): 签署矩阵语义定案…`）⇒ ⇒ ⇒ 差异已在本节登记 |
| 9 | 计划 = 「**未核清单非空 ⇒ Task 2 迁移不得上线**」⇒ ⇒ ⇒ 且「`NORMALIZE_MAP` 只含 M2 / M3」 | 落地时**先**让迁移上线（只映射已核字 + 响亮失败）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **人核后来才补上**（2026-12-18 · `owner` / 2026-12-18 · **5 / 5 核完**）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **M1 已进 `NORMALIZE_MAP`** | ⇒ ⇒ ⇒ 迁移映射 **M1 / M2 / M3 三条** ⇒ ⇒ ⇒ **M4 / M5 = 零条映射**（「确认不改」⇒ 旧值本就在 13 值词表内）⇒ ⇒ ⇒ 守卫改写（`test_migration_maps_signed_off_legacy_values`）⇒ ⇒ ⇒ fail-loud 的例子**换成真正未知的旧值** ⇒ ⇒ ⇒ **真库证据**（PG 车道 · **2 条**）⇒ ⇒ ⇒ 台账 `TODO-330` / `TODO-349` **两条闭** |

---

## 9 · 人裁 ①~⑤（**2026-12-18**）与落地形态

> **本节 = 人裁的 SPEC 载体**（计划要求「5 条人裁全部写进 NOTE + 计划 + 台账」）。

| # | 人裁 | 落地形态 | 落点 |
|---|---|---|---|
| ① | 矩阵侧 `version_purpose` 与版本侧**同一份定义**（不是独立词表、不是「只描述」列）| `app/core/enums.py::VERSION_PURPOSE_VALUES`（13 值 · **一字不动**）+ `MATRIX_VERSION_PURPOSES`（**11 值** = 13 − 内部审查 2 值）⇒ ⇒ ⇒ 矩阵侧是**同一份定义**的**子集** | `app/core/enums.py` · `app/services/signature_matrix_service.py` |
| ② | **矩阵粒度 = 交付物类型 × 目的**（计算书·IFD 一张 · 计算书·IFC 一张）| **新表** `project_issuance_matrix_bindings`（UNIQUE(project_id, doc_type, version_purpose)）⇒ ⇒ ⇒ **批准链旧表不动** | 迁移 `p10_030` · `app/models/deliverable.py` |
| ③ | 内部审查 2 值**不属于签署** ⇒ 版本侧 **13 值不动** · 矩阵侧允许集 = **11 值**（服务层守卫 · 零 schema 变更）| `create_matrix` / `update_matrix` / 内置模板三处 ⇒ 422 `SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED` | `app/services/signature_matrix_service.py` |
| ④ | **逐值相等闸成立**（矩阵目的 ≠ 请求目的 ⇒ 409）| `DELIVERABLE_MATRIX_PURPOSE_MISMATCH` ⇒ ⇒ ⇒ 闸位在幂等探针 / 状态闸 / 版本目的闸**之后** ⇒ ⇒ ⇒ **既有码先赢 ⇒ 契约零变化** | `app/services/deliverable/issue.py` |
| ⑤ | **批 2 全吃**（矩阵粒度改造 + 闸一起在本批）| 迁移链 `p10_028 → p10_029 → p10_030`（单一 head）| `alembic/versions/` |

### 9.1 · 两条链 × 两种矩阵 × 两张绑定表（**模型块**）

```
批准链（记录送审）                          签发链（交付物签发）
────────────────────────────────          ────────────────────────────────
矩阵粒度：项目 × 模块                        矩阵粒度：(交付物类型 × 目的)   ← 人裁 ②
绑定表：project_signature_matrix_bindings    绑定表：project_issuance_matrix_bindings（新增）
        （**一个字都没动**）                        UNIQUE(project_id, doc_type, version_purpose)
解析：resolve_project_matrix(project, mod)   解析：resolve_issuance_matrix(project, kind, purpose)
```

**签发链三级解析**（`DeliverableService._resolve_issue_matrix`）：

| 级 | 来源 | 命中条件 |
|---|---|---|
| ① | 项目**签发绑定**（新表）| 命中 ⇒ 用它（**非 ACTIVE ⇒ 409** `SIGNATURE_MATRIX_NOT_ACTIVE`）|
| ② | 交付物**自带矩阵** | **且** 它的 `version_purpose` **恰好等于**本次请求目的 |
| ③ | **内置默认模板**（惰性建 + 建本表绑定行）| 固定名 ⇒ 全局只有一份 |

⇒ ⇒ ⇒ 三级都落在**目的恰好相等**的矩阵上 ⇒ ⇒ ⇒ 逐值相等闸（人裁 ④）
⇒ ⇒ ⇒ **拦不下存量数据** ⇒ ⇒ ⇒ 迁移**不需要**先补数据。

⚠️ **内部审查 2 值旁路**（人裁 ③）：签发 `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW`
⇒ ⇒ ⇒ **不做**（类型 × 目的）解析 ⇒ ⇒ ⇒ 沿用交付物默认矩阵 ⇒ ⇒ ⇒ **历史行为零变化**。

⚠️ **`deliverables.matrix_id` 语义降级**（**NOT NULL 不改** · 不改 schema）
⇒ ⇒ ⇒ 由「签发用的矩阵」降级为「**默认矩阵**」⇒ ⇒ ⇒ **不再参与签发判定**
⇒ ⇒ ⇒ 模型注释已同步 · 台账已登记（将来是否 nullable / 删除 ⇒ **待裁**）。
