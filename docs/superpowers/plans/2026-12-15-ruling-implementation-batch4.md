# 裁决实施批 D —— `TODO-240`（设备一览表**发布端点 + 发布期闸**）

> 权威：`docs/adr/0025-equipment-eventual-consistency-window.md`（accepted）
> · 人裁 `docs/ce-decisions/2026-12-13-c4-decision-sheet.md` §裁决记录 第 14 行
> （**C** = 新增发布端点并挂闸 · 顺序 **238 → 240** ⇒ 238 已闭 ⇒ 依赖满足）
> · SPEC P7 §189（交付物类型 · 签署发布）· SPEC P8 §157/165（设备一览表 XLSX）
> 前置：`TODO-238`（裁决实施批 C · 传播机制）**已闭** ⇒ 窗口信号可测。

## 目标（ADR-0025 的两条发布期条款）

> 「设备一览表（EQUIP_LIST）发布时（P1.2 交付物）**必须等待 CIA 扫描完成**
> 或**显式声明接受窗口期**」

⇒ 本批交付：**① 一个发布端点**（此前仓里**没有**任何设备一览表发布动作）
**② 一个发布期闸**（数据仍在传播 ⇒ 拒；显式声明接受窗口 ⇒ 放行并留痕）。

## 关键裁决（实现期若与此冲突 ⇒ 以此为准并记台账）

| # | 裁决 | 理由 | 若错的代价 |
|---|---|---|---|
| D1 | **发布件 = 设备一览表 XLSX 报表**（`report_service.generate(report_type="EQUIPMENT_LIST")`）+ 审计 `EQUIP_LIST_PUBLISHED` | 交付物签署发布需要**签署矩阵 + 审批角色**（产品裁决 ⇒ 不得编造）；报表生成链路**已实现且已被测试覆盖** | 若产品本意是「交付物签署发布」⇒ 本批只交付了闸 ⇒ 登记 TODO |
| D2 | **闸的两级**：① `actual_data_status == NEED_RECALC` ⇒ **硬阻断**（数据本身待重算 ⇒ 不是窗口）② 「同步中」中间态（来源 ∈ {STALE,CHANGE_PENDING,CHANGED} 且设备仍 CHECKED）⇒ **窗口阻断** | NEED_RECALC = CIA 连续失败 3 次 ⇒ 扫描**不会**自行完成 ⇒ 「等扫描完成」无解 | 若 NEED_RECALC 也允许声明窗口 ⇒ 陈旧数据可发布 ⇒ ADR 失效 |
| D3 | 窗口期长度上限 **300 秒**（ADR-0025 的 ≤5 分钟）· 批准人 = **请求者**（有角色 + 有项目访问权） | ADR 的 ≤5 分钟是承诺 ⇒ 接受更长窗口即与 ADR 冲突 | 若窗口需更长 ⇒ 只能改 ADR |
| D4 | 端点挂在 `app/api/v1/equip_list.py` ⇒ `POST /api/v1/equipment-list/publish` · 角色 `DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN`（与写路径一致） · 项目守卫 **404 同形** | 与既有端点同族同口径 | — |
| D5 | 闸是**新端点的第一道业务闸** ⇒ **不动任何既有端点的错误码** ⇒ 契约零变化 | 仓规：放在幂等探针/状态闸之后 ⇒ 本批二者皆无 | — |
| D6 | `POST /report/generate` **仍可**生成 `EQUIPMENT_LIST` ⇒ 闸只约束「发布」路径 | 生成 ≠ 发布；改既有端点契约 ⇒ 越界 | 存在绕过路径 ⇒ 登记 TODO |

## 任务

### Task 1 · 发布期闸服务 `app/services/equip_list/publish.py`

产出：`assess_publish_window(db, project_id) -> PublishWindow` ·
`assert_publish_allowed(db, project_id, acceptance) -> PublishWindow` ·
`WindowAcceptance(window_seconds, reason)`。

- 窗口信号**复用** `get_source_sign_statuses`（≤8 条查询 · 分块）⇒ 与前端「同步中」判据**同一份事实**。
- 错误码：`EQUIP_LIST_PUBLISH_WINDOW_OPEN`(409) · `EQUIP_LIST_PUBLISH_RECALC_REQUIRED`(409) ·
  `EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG`(422) · `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID`(422)。
- 步骤：RED（写测试并看它红）→ GREEN → 全量绿。

### Task 2 · 发布端点 `POST /api/v1/equipment-list/publish`

- 守卫 → 闸（D2）→ 生成发布件（XLSX）→ 审计 → 提交。
- 响应：发布件 id + 窗口快照 + 是否声明了窗口。
- 测试用 `strict_client`（新文件不许用 `client`）。

### Task 3 · 留痕收口

- `docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md`：
  **ADR-0025 引用的 `SPEC-P1 V1.3 §3.2.5` 已漂移**（P1 现为 V1.2 · 其 §3.2.5 = 工作区管理 ·
  「设备一览」在 P1 中 0 命中 ⇒ 实际对应 SPEC P7 §189 / P8 §157/165）⇒ 登记 SPEC 修订（**不改 `spec/` 原件**）。
- `TODOS.md`：关 `TODO-240`；登记新开条目（交付物签署发布 / 生成路径绕过 / ADR 引用漂移）。
- `docs/architecture/module-dependencies.md` 重生成（新增模块）· 契约基线按闸门结论处理。

## 全局约束

- **TDD**：每个任务先写测试 ⇒ 看它红 ⇒ 再写实现。
- 不改生产守卫求绿 · 不碰 `spec/` 原件 · 不 push。
- 批末闸门：五条车道**逐条列名 + 跑没跑 + 多少 passed** · 两库 `alembic check` 各一次（独立进程）。
