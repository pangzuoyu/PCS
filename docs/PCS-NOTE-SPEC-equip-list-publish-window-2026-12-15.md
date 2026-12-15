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

响应：`{ report_file_id, status, published_at, window, accepted_window }`
⇒ `report_file_id` = **发布件**（设备一览表 XLSX，`report_files` 行 + 落盘文件）。

### 2.2 闸的两级判据（与前端「同步中」**同一份事实**）

| 事实 | 处置 | 错误码 |
|---|---|---|
| `actual_data_status == NEED_RECALC`（CIA 连续扫描失败 3 次）| **硬阻断**（声明窗口也救不了）| 409 `EQUIP_LIST_PUBLISH_RECALC_REQUIRED` |
| 来源 ∈ {STALE, CHANGE_PENDING, CHANGED} 且设备仍 `CHECKED` | **窗口阻断** | 409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN` |
| 声明的窗口 > **300 秒**（ADR-0025 的「≤ 5 分钟」）| 拒绝 | 422 `EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG` |
| 声明缺理由 / 窗口非正 | 拒绝 | 422 `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID` |

⚠️ **判据与前端一致**（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx` 的
`syncTag`）⇒ ⇒ ⇒ 前端显示「同步中」的台账，闸也会拦住 ⇒ ⇒ ⇒ 不会出现
「界面说不能发布、闸放行」。

⚠️ **语义校验统一在 service 层** ⇒ ⇒ ⇒ 同一条件**只对应一个错误码**
（不与框架的 422 `VALIDATION_ERROR` 抢同一个条件）。

### 2.3 审计

新增 `AuditAction.EQUIP_LIST_PUBLISHED`（**零 Schema 变更** · `audit_logs.action`
是 `String(50)`）⇒ ⇒ ⇒ 「哪些设备一览表被发布过」可查（≠ `REPORT_GENERATED`
——那份是「生成了一张报表」）。

---

## 3. 未做（登记为 TODO）

| 编号 | 事项 |
|---|---|
| `TODO-308` | **交付物签署发布**（P7 `:189` / P8 `:165`）未做 ⇒ 需产品定签署矩阵与审批角色 |
| `TODO-309` | `POST /report/generate` **仍可**生成 `EQUIPMENT_LIST` ⇒ 闸只约束「发布」路径（内部生成路径仍可绕过）|
| `TODO-310` | ADR-0025 的 SPEC 引用漂移（本文件 §1）⇒ 需 ADR 措辞修订（可与 `TODO-302/303` 一并做）|

---

## 4. 契约

- OpenAPI 新增一条路径（`/api/v1/equipment-list/publish`）⇒ ⇒ ⇒
  `pcs-backend/docs/openapi.json` · `pcs-frontend/openapi.snapshot.json` ·
  `pcs-frontend/src/types/api.d.ts` 同步重生成。
- **裸载荷棘轮不变**（本次请求/响应体全是具名模型 ⇒ 裸字段数 71 = 基线 71）。
