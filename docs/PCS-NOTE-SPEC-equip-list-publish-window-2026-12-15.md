# PCS-NOTE — 设备一览表**发布期闸**（ADR-0025）的 SPEC 修订登记（2026-12-15 · 裁决实施批 D）

> **日期**: 2026-12-15
> **触发**: `TODOS.md` **TODO-240**（ADR-0025 的发布期要求未实现）
> · 人裁 `docs/ce-decisions/2026-12-13-c4-decision-sheet.md` §裁决记录 第 14 行
> （**C** = 新增发布端点并挂闸 · 实施顺序 **238 → 240**）
> · 实施计划 `docs/superpowers/plans/2026-12-15-ruling-implementation-batch4.md`
> **代码载体**: `pcs-backend/app/services/equip_list/publish.py` ·
> `pcs-backend/app/api/v1/equip_list.py` · `pcs-backend/app/schemas/equip_list.py` ·
> `pcs-backend/app/core/enums.py`
> **影响范围**: 新增端点 `POST /api/v1/equipment-list/publish` · 审计动作 `EQUIP_LIST_PUBLISHED`
> **状态**: 已落代码并测试

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

ADR-0025 要求「设备一览表发布时**必须等待 CIA 扫描完成**或**显式声明接受窗口期**」
⇒ ⇒ ⇒ 仓里此前**没有任何设备一览表的发布动作** ⇒ ⇒ ⇒ 本批新增
**发布端点** `POST /api/v1/equipment-list/publish` + **发布期闸**（服务层）。

---

## 1. ⚠️ ADR-0025 引用的 SPEC 章节**已漂移**（人裁要求核对 ⇒ 核对结果）

ADR-0025 写「设备一览表发布的 **SPEC-P1 V1.3 §3.2.5** 需声明窗口期」⇒ 实测：

| ADR 声称 | 仓内实际 |
|---|---|
| SPEC-P1 **V1.3** | `spec/工艺专用综合计算软件需求规格说明书 Web版 P1.md` 当前版本 **V1.2** |
| SPEC-P1 **§3.2.5** | 该文件 `:309` = 「**3.2.5 工作区管理**」（与发布无关）|
| 「设备一览」在 P1 中 | **0 命中**（P1 是需求说明书，不含设备一览表章节）|

⇒ ⇒ ⇒ **ADR 引用的章节不存在** ⇒ ⇒ ⇒ 实际对应的是：

| 实际出处 | 内容 |
|---|---|
| SPEC **P7 `:189`** | 「设备一览表（EQUIP_LIST）… **经交付物机制签署发布**」|
| SPEC **P8 `:157`** | 「设备一览表 **XLSX** EquipmentList」（报表形态）|
| SPEC **P8 `:165`** | 正式交付文档「生成时创建 `deliverables` 记录，**走交付物签署矩阵发布**并快照绑定 `record_hash`」|

⇒ ⇒ ⇒ 本批按 **P8 `:157`（报表形态）+ ADR-0025（发布期条款）** 落地，
「交付物签署发布」（P7 `:189` / P8 `:165`）**未做** ⇒ ⇒ ⇒ 登记 `TODO-308`
（需产品定签署矩阵与审批角色 ⇒ **不得由实现代裁**）。

---

## 2. 改了什么

### 2.1 新增端点

`POST /api/v1/equipment-list/publish`

请求体：

```json
{
  "project_id": "…",
  "accept_window": { "window_seconds": 120, "reason": "业主同意带窗口发布" }
}
```

- `accept_window` **缺省** ⇒ 必须等 CIA 扫描完成（窗口开着 ⇒ 409）；
- `accept_window` **给了** ⇒ 显式声明接受窗口（≤ 300 秒 + 必填理由）。

响应：`{ deliverable_id, deliverable_version_id, doc_no, rev, sign_state, window, accepted_window }`
⇒ 发布改走交付物签署矩阵（两段式）：本请求只签发交付物版本（`sign_state=PENDING`），
**发布件**在签署链最后一步才产出（`artifact_publishers.py`）。

⚠️ 旧字段 `report_file_id` / `status` / `published_at` 保留为**可选弃用别名**（保留一个版本）：
`report_file_id=null`（请求受理时尚无发布件）、`status=sign_state`、
`published_at`=本次签发版本的创建时刻（ISO 8601 · UTC）。

### 2.2 闸的两级判据（与前端「同步中」**同一份事实**）

| 事实 | 处置 | 错误码 |
|---|---|---|
| `actual_data_status == NEED_RECALC`（CIA 连续扫描失败 3 次）| **硬阻断**（声明窗口也救不了）| 409 `EQUIP_LIST_PUBLISH_RECALC_REQUIRED` |
| 来源 ∈ {STALE, CHANGE_PENDING, CHANGED} 且设备仍 `CHECKED` | **窗口阻断** | 409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN` |
| 声明的窗口 > **300 秒**（**实施计划 D3 人裁口径** ⇒ ADR-0025 的「≤ 5 分钟」说的是**传播容忍度** ⇒ 措辞待修订 · `TODO-310`）| 拒绝 | 422 `EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG` |
| 声明**本身不合法**（窗口非正 / 没写理由）| 拒绝 | 422 `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID` |

⚠️ **判据与前端一致**（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx` 的
`syncTag`）⇒ ⇒ ⇒ 前端显示「同步中」的台账，闸也会拦住 ⇒ ⇒ ⇒ 不会出现
「界面说不能发布、闸放行」。

⚠️ **语义校验统一在 service 层** ⇒ ⇒ ⇒ 同一**类语义**只对应一个错误码
（不与框架的 422 `VALIDATION_ERROR` 抢同一个条件）⇒ ⇒ ⇒ 且**同一个错误码的
响应形状一致**（一律带 `detail` 窗口快照）。

### 2.3 审计

新增 `AuditAction.EQUIP_LIST_PUBLISHED`（**零 Schema 变更** · `audit_logs.action`
是 `String(50)`）⇒ ⇒ ⇒ 「哪些设备一览表被发布过」可查（≠ `REPORT_GENERATED`
——那份是「生成了一张报表」）。

---

## 2.4 评审修复轮（2026-12-15 · 整支评审 Standards + Spec 两轴）

⇒ 评审结论：**CRITICAL 0 · HIGH 1 · MEDIUM 8 · LOW 若干** ⇒ ⇒ ⇒
**HIGH + MEDIUM 在本批内修完**（每条先红后绿）⇒ LOW / 判断题登记进台账。

| # | 评审条目 | 处置 |
|---|---|---|
| **H-1 / C3**（HIGH）| 闸读判据**不加锁** ⇒ 判闸与渲染落盘之间 CIA 联动会把设备行改掉 ⇒ 交付出去的那份**不是被判过的那份** | ✅ 判据所在的表**自己加锁**：`apply_row_lock`（`with_for_update` + `populate_existing`）+ `order_by(equipment_id)`（并发发布不互锁）⇒ 锁**持有到提交** ⇒ 发布件 ≡ 闸判的那份 |
| **H-2 / C4**（MEDIUM）| 一次载入**全部**设备 ORM 行 + docstring「≤ 8 条查询」**不成立**（那个数字是**模块数**不是查询数）| ✅ 只取 **5 列**；docstring 改成「1 + ⌈来源对数/500⌉ 条」并写明「**行数**随设备数线性，那是一次扫描，不是 N+1」 |
| **H-3 / A1**（MEDIUM）| 「窗口非正」与「没写理由」**共用一个错误码**；请求体**缺 `reason`** 时落到框架的 `VALIDATION_ERROR` ⇒ 同一条件两个码 | ✅ 两个成因**合并成一个业务码**（一类语义一个码）+ `reason` **缺省即空串** ⇒ 「没写理由」统一走业务码；schema docstring 同步改口径 |
| **A3**（LOW）| 同一错误码**两种响应形状**（一个带 `detail` 一个不带）| ✅ 三个分支**一律带 `detail`** |
| **C1**（MEDIUM）| 发布件 ctx **三项全空** ⇒ 交付出去的 XLSX **页眉页脚全空** ⇒ 不可溯源 | ✅ `ctx` 从 `projects` 行取（`project_no` / `doc_no=EQ-{project_no}`）⇒ `rev` **留空**（版本号属交付物签署那条路 · `TODO-308` ⇒ 编一个版本号是**假信息**）|
| **C2**（MEDIUM）| `published_at` 取的是**文件创建时刻** ⇒ 同内容二次发布（同内容去重复用同一文件）⇒ 返回的是**首次**发布的时间 | ✅ `published_at` = **本次发布**时刻（UTC · ISO 8601）|
| **H-5**（LOW）| 契约里两个 id 字段**缺 description** | ✅ 补 description（含「**最多 20 个** ⇒ 超出只给计数」）|
| **H-6**（LOW）| `published_at` 用空串兜底 | ✅ 随 C-2 一起消掉（不再有空串）|
| **B-1 / B-3**（判断题）| 窗口快照**三份表达**（`as_dict` / schema / 审计 detail）+ 端点函数 ≈80 行 | ✅ 加 `to_window_snapshot()`（单一序列化出口）+ 生成发布件下沉到 service（`build_publish_artifact`）|
| **B-5**（判断题）| 端点里的**函数内 import** | ✅ 移到 service 模块顶部（`publish.py`）|
| **C5 / C6 / A2**（LOW）| 闸的**边界口径**（来源未知 / 空台账 / 窗口年龄）| ⏸ 登记 `TODO-311`（**产品裁决** ⇒ 不由实现代裁）|

⚠️ **锁的代价**（知情接受）：发布事务持有本项目设备行的行锁直到提交 ⇒
渲染 XLSX 期间**同项目的 CIA 联动要等** ⇒ ⇒ ⇒ 发布是**低频动作** ⇒ 可接受。

---

## 3. 未做（登记为 TODO）

| 编号 | 事项 |
|---|---|
| `TODO-308` | **交付物签署发布**（P7 `:189` / P8 `:165`）未做 ⇒ 需产品定签署矩阵与审批角色 |
| `TODO-309` | `POST /report/generate` **仍可**生成 `EQUIPMENT_LIST` ⇒ 闸只约束「发布」路径（内部生成路径仍可绕过）|
| `TODO-310` | ADR-0025 的 SPEC 引用漂移（本文件 §1）+「≤5 分钟」的**措辞**歧义（传播容忍度 vs 声明上限）⇒ 需 ADR 措辞修订（可与 `TODO-302/303` 一并做）|
| `TODO-311` | 发布期闸的**边界口径**未定（设备 `sign_status` 非 CHECKED / 来源未知 / 空台账 / 窗口年龄）⇒ **产品裁决** |
| `TODO-312` | **前端没有发布入口**（`src/api/equipList.ts` 未封装该端点 · 页面无按钮）⇒ 端点目前只能手工调 |
| `TODO-313` | 发布期闸的判据读仍**全量加载**设备行（内存随设备数线性）⇒ 可下推 SQL 聚合（**不能加 LIMIT** ⇒ 漏行 ⇒ 假绿）|

---

## 4. 契约

- OpenAPI 新增一条路径（`/api/v1/equipment-list/publish`）⇒ ⇒ ⇒
  `pcs-backend/docs/openapi.json` · `pcs-frontend/openapi.snapshot.json` ·
  `pcs-frontend/src/types/api.d.ts` 同步重生成。
- **裸载荷棘轮不变**（本次请求/响应体全是具名模型 ⇒ 裸字段数 71 = 基线 71）。
