# PCS-NOTE — 设备表**发布向导页**（前端）的 SPEC 修订登记（2026-12-19 · 裁决 B3-1 / B3-2）

> **日期**: 2026-12-19
> **触发**: `TODOS.md` **TODO-312**（发布端点有了 · 前端**没有入口** ⇒ 只能手敲 URL 调）
> · 批 3 人裁 **B3-1**（发布入口认**项目角色**）/ **B3-2**（窗口声明留痕落**审计行**）· 2026-12-19
> · 实施计划 `docs/superpowers/plans/2026-12-19-cleanup-batch3-implementation.md` Task 4
> **代码载体**: `pcs-frontend/src/pages/equip/EquipListPublishPage.tsx` ·
> `pcs-frontend/src/constants/equipPublishRoles.json`（+ `equipPublish.ts`）
> **影响范围**: 前端**新增一个页面**（`/equipment-list/publish`）+ 两个**按角色隐藏**的入口
> · **零 schema 变化** · 契约**新增**只读预览端点（2026-12-20 · 批 9 · TODO-353）
> **状态**: ✅ SPEC 修订**登记**完成（`docs/PCS-UI-SPEC.md`（V1.0 冻结）**未改** ⇒ 改法见 §4
> ⇒ ⇒ ⇒ 留待 SPEC 修订批机械应用）

按项目规则「前端所有 UI 以 `docs/PCS-UI-SPEC.md`（V1.0 冻结）为唯一编码依据」——
本文即该登记。**不修改 UI-SPEC 原件。**

---

## 0. 一句话

UI-SPEC V1.0 里**没有**「设备表发布」这一页 ⇒ ⇒ ⇒ 新增一个
⇒ ⇒ ⇒ 批 9 起「发布前预览」由**后端只读预览端点**返回四类精确计数（与发布闸同判据 · 不加行锁）
⇒ ⇒ ⇒ 前端**不再复刻判据**；预览为咨询性展示，**提交时以服务端 409 的 `detail` 为最终真相**。

## 1. SPEC 原件说（**待改处 · 精确到行**）

⚠️ `docs/PCS-UI-SPEC.md`（V1.0 冻结）里**没有**「设备表发布」这一页
⇒ ⇒ ⇒ 下面是**缺失**（不是「写错了」⇒ ⇒ ⇒ 没有可引用的行号 ⇒ ⇒ ⇒ 以**章节位**定位）：

| # | 缺失处（章节位） | 现在是 | 应补 |
|---|---|---|---|
| ① | **页面清单 / 路由表** | 无 `/equipment-list/publish` | 补一行：路由 `/equipment-list/publish` · 标题「设备表发布」· **入口按角色隐藏**（§5.1 口径）|
| ② | **设备台账**那节 | 只讲「设备清单」 | 补「发布向导」小节：**两条路**（等扫描完成 / 显式声明接受窗口期）· 4 类 409 · 预览**仅供参考** |

⚠️ **窗口闸本身的语义**（ADR-0025 · `EQUIP_LIST_PUBLISH_*` 九个码 · 审计动作）
已登记在 `docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md`
⇒ ⇒ ⇒ 本 NOTE **不重复**那部分 ⇒ ⇒ ⇒ **只**登记**前端页**与其口径。

## 2. 代码真值

### 2.1 角色口径（**前后端共用一份** · B3-1）

后端发布端点（`pcs-backend/app/api/v1/equip_list.py::publish_equipment_list`）的闸：

| 侧 | 角色集合 | 代码载体 |
|---|---|---|
| 全局 | `DESIGNER` / `PROCESS_CONTROLLER` / `SYSTEM_ADMIN` | `require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")`（**必须保持字面量调用** —— `/meta/permissions` 靠 **AST 扫描**它出矩阵行）|
| 项目内 | `DESIGNER` / `PROJECT_LEAD` | `_PUBLISH_PROJECT_ROLES` |

⇒ ⇒ ⇒ 前端**逐字镜像** ⇒ ⇒ ⇒ 落成 `pcs-frontend/src/constants/equipPublishRoles.json`
⇒ ⇒ ⇒ 跨仓守卫 `pcs-backend/tests/architecture/test_equip_publish_roles.py`
（**AST** 取后端那组字面量 ⇒ 逐条比对 ⇒ **两边漂移即红**）。

⚠️ **触发事实**：全局角色表（`users.roles` · 7 值）里**没有** `PROJECT_LEAD`
⇒ ⇒ ⇒ 它只在项目侧（`user_projects.role_in_project` · 6 值）
⇒ ⇒ ⇒ 只看全局闸 ⇒ **纯项目负责人必然 403** ⇒ ⇒ ⇒ 这就是 B3-1。

### 2.2 预览的四类计数 —— 由后端只读端点直接返回（批 9 · TODO-353）

`GET /api/v1/equipment-list/publish/preview?project_id=...`（`preview_equipment_list_publish`）
返回契约 `PublishWindowSnapshot`（与发布 409 的 `detail` 同一结构）：

| 类别 | 判据来源（仅后端） |
|---|---|
| 同步中 | `publish.py::_syncing_stmt` |
| 待重算 | `publish.py::_need_recalc_stmt` |
| 未签审 | `publish_readiness.py::non_checked_predicate()`（**不**排除 `NEED_RECALC`） |
| 来源未知 | `publish_readiness.py::unknown_source_predicate()` |

- 权限与发布端点一致（全局角色回落项目角色再项目守卫 404）；
- 调 `assess_publish_window(db, project_id, lock=False)` ⇒ 与发布闸**同判据**、**不加行锁**、不写库；
- ⚠️ 「未签审」**不**排除「待重算」⇒ 一行可同时落进两类；
- 前端页面直接渲染快照字段 ⇒ **不再复刻任何判据**。

### 2.3 「来源未知」—— 服务端判定，页面显示真实数字

后端判据（`publish_readiness.py::unknown_source_predicate()`）：
`source_module IS NULL` **或** `source_module NOT IN (8 个来源模块)`；
8 个模块来自 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`
= **PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL**。

由于前端没有这 8 个来源模块的真值，批 3 时该栏只能显示「服务端判定」；
批 9 起后端预览直接返回 `unknown_source_count`，页面显示**真实数字**。

### 2.4 409 的 `detail` = **窗口快照**（提交时的最终真相）

`EQUIP_LIST_PUBLISH_*` 九个码的 `detail` 都是契约 `PublishWindowSnapshot`：
4 类计数（`syncing_count` / `need_recalc_count` / `not_checked_count` / `unknown_source_count`）
+ 每类 **≤20 个 id 样本** + `total_equipment_count` + `window_age_seconds` + `oldest_change_at`
⇒ ⇒ ⇒ 页面照它渲染；预览端点与发布闸同判据 ⇒ 正常情况下计数一致，
提交时仍以 409 的 `detail` 为最终真相。

### 2.5 预览计数是精确值（不再有分页下界）

预览不走 `GET /equipment-list` 的分页列表（`limit` 上限 500），而是后端直接计数
⇒ ⇒ ⇒ 项目设备超过 500 行时计数仍完整；页面不再显示「只覆盖前 N / 共 M 行」的下界提示。

## 3. 差异原因（**为什么前端来源筛选清单维持现状**）

- 前端来源清单**确实**列错了（6 项 vs 后端 8 项）⇒ ⇒ ⇒ 但那是 **TODO-157 那一页**的
  **筛选下拉**问题 ⇒ ⇒ ⇒ 改它要动**筛选语义 + 既有测试 + 可能的历史数据**
  ⇒ ⇒ ⇒ 仍由既有 TODO-350 跟踪，不改。
- 预览「来源未知」已由后端端点解决 ⇒ ⇒ ⇒ 不再依赖前端清单是否列对。

## 4. 生效范围 + **待改处的确切改法**（SPEC 修订批机械应用）

⚠️ **本批不改 UI-SPEC 原件** ⇒ ⇒ ⇒ 以下是**改法**：

| # | 改成 |
|---|---|
| ① | 页面清单补一行：**设备表发布** · `/equipment-list/publish` · 入口（菜单 + 设备台账页按钮）**按角色隐藏** · 角色集合 = 全局 {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN} ∪ 项目 {DESIGNER, PROJECT_LEAD} |
| ② | 设备台账节补「发布向导」小节，措辞建议：**「发布前预览由服务端只读端点返回四类精确计数（与发布闸同判据）；预览仅供参考，提交时以服务端 409 响应里的窗口快照为最终真相」**；两条路：**不声明**（窗口开着 ⇒ 409 ⇒ 页面列出 4 类计数与 id 样本）/ **声明**（≤300 秒 + 理由必填 ⇒ 放行）⇒ ⚠️ **待重算 / 未签审 / 来源未知是硬阻断，声明也救不了** |

⇒ ⇒ ⇒ 届时 `docs/PCS-UI-SPEC.md` 走**版本 bump**（版本历史行加一条，注明本 NOTE）。

## 5. 不许动的东西（**边界**）

- **后端发布闸零改动**（B3-1 只在批 3 的**后端**提交里改过一次 ⇒ 本批**不动**）
  ⇒ ⇒ ⇒ 本 NOTE 描述的是**前端**。
- **窗口声明的留痕 = 审计行**（B3-2）⇒ ⇒ ⇒ `EQUIP_LIST_PUBLISH_REQUESTED` 的
  `detail` 已带 `window` 快照 + `accepted_window` ⇒ ⇒ ⇒ **零 schema 变更**
  ⇒ ⇒ ⇒ 前端**不落本地副本**（声明只随请求走 ⇒ 服务端落审计）。
- ⚠️ **全局分支必须保持字面量调用**（`/meta/permissions` 的 AST 扫描靠它）
  ⇒ ⇒ ⇒ 前端那侧靠**跨仓守卫**（§2.1）⇒ ⇒ ⇒ **两边都别动成变量**。
- 批 9 **新增契约**：`GET /api/v1/equipment-list/publish/preview`（响应 `PublishWindowSnapshot`）
  ⇒ ⇒ ⇒ 已同步 `openapi.json` / baseline / 前端 `openapi.snapshot.json` / `api.d.ts` 并重跑三闸。
- 批 9 **不许**让前端复刻判据 ⇒ ⇒ ⇒ 跨仓守卫已扩到：角色表、预览端点复用 `assess_publish_window(lock=False)`、
  前端页面不得出现判据 token 且必须调用 `equipListApi.preview`。

## 6. 残留（登记 ⇒ 不在本批闭）

- ⚠️ **前端设备台账的「来源」筛选下拉列错了**（6 项 vs 后端 8 项 · §2.3①）
  ⇒ ⇒ ⇒ 登记为**新条目**（**不进本批**）⇒ ⇒ ⇒ 连带修法：前端清单落成 JSON +
  跨仓守卫 + 筛选下拉补齐 `COOL_TOWER/PSYCHRO/OPEN_CHANNEL`、去掉 `MANUAL`。
- **UI-SPEC 的两处补写**（§4①②）⇒ ⇒ ⇒ 属 **SPEC 修订批**（V1.0 冻结 ⇒ 需版本 bump）。
- ~~前端「同步中」判据的后端化~~ ⇒ **已闭（2026-12-20 · 批 9 · TODO-353）**：
  后端新增只读预览端点，前端删除复刻判据，跨仓守卫扩到判据来源。
