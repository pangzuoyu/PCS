# PCS-NOTE — 设备表**发布向导页**（前端）的 SPEC 修订登记（2026-12-19 · 裁决 B3-1 / B3-2）

> **日期**: 2026-12-19
> **触发**: `TODOS.md` **TODO-312**（发布端点有了 · 前端**没有入口** ⇒ 只能手敲 URL 调）
> · 批 3 人裁 **B3-1**（发布入口认**项目角色**）/ **B3-2**（窗口声明留痕落**审计行**）· 2026-12-19
> · 实施计划 `docs/superpowers/plans/2026-12-19-cleanup-batch3-implementation.md` Task 4
> **代码载体**: `pcs-frontend/src/pages/equip/EquipListPublishPage.tsx` ·
> `pcs-frontend/src/constants/equipPublishRoles.json`（+ `equipPublish.ts`）
> **影响范围**: 前端**新增一个页面**（`/equipment-list/publish`）+ 两个**按角色隐藏**的入口
> · **零后端行为变化** · **零 schema 变化** · **零契约变化**
> **状态**: ✅ SPEC 修订**登记**完成（`docs/PCS-UI-SPEC.md`（V1.0 冻结）**未改** ⇒ 改法见 §4
> ⇒ ⇒ ⇒ 留待 SPEC 修订批机械应用）

按项目规则「前端所有 UI 以 `docs/PCS-UI-SPEC.md`（V1.0 冻结）为唯一编码依据」——
本文即该登记。**不修改 UI-SPEC 原件。**

---

## 0. 一句话

UI-SPEC V1.0 里**没有**「设备表发布」这一页 ⇒ ⇒ ⇒ 本批**新增**一个
⇒ ⇒ ⇒ 但**前端算不出「来源未知」**（前端没有后端那 8 个来源模块的真值）
⇒ ⇒ ⇒ 页面上的「发布前预览」**只能是咨询性的** ⇒ ⇒ ⇒ **真相源 = 服务端 409 的 `detail`**
⇒ ⇒ ⇒ 这条口径必须写进 SPEC（否则下一个人会拿预览当判据 ⇒ 拿一份**下界**当真相）。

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

### 2.2 预览的三类 —— 与后端**逐字一致**

| 类别 | 客户端判据 | 后端对应 |
|---|---|---|
| 同步中 | `sign_status == 'CHECKED'` ∧ `actual_data_status != 'NEED_RECALC'` ∧ `source_sign_status ∈ {STALE, CHANGE_PENDING, CHANGED}` | `publish.py::_syncing_stmt` |
| 待重算 | `actual_data_status == 'NEED_RECALC'` | `publish.py::_need_recalc_stmt` |
| 未签审 | `sign_status != 'CHECKED'`（**不**排除 `NEED_RECALC`）| `publish_readiness.py::non_checked_predicate()` |

⚠️ 「未签审」**不**排除「待重算」⇒ ⇒ ⇒ 一行可同时落进两类 ⇒ ⇒ ⇒ 客户端也**不**排除
⇒ ⇒ ⇒ 两边计数**对得上**。

### 2.3 「来源未知」—— 客户端**算不出来**（三重原因）

后端判据（`publish_readiness.py::unknown_source_predicate()`）：
`source_module IS NULL` **或** `source_module NOT IN (8 个来源模块)`；
8 个模块来自 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`
= **PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL**。

⚠️ 前端算不出来的**三个**原因：

1. 前端**没有**这 8 个模块的真值 —— `src/pages/equip/EquipmentListPage.tsx::SOURCE_OPTIONS`
   只有 **6 项**（`PUMP/VESSEL/HEAT/PSV/CV/**MANUAL**`）⇒ ⇒ ⇒ `MANUAL` **不是**后端模块，
   `COOL_TOWER/PSYCHRO/OPEN_CHANNEL` **漏了**；
2. `/meta/enums` **不暴露**来源模块（20 个枚举里没有它）；
3. 契约里 `source_module` 是**自由 `str`** ⇒ ⇒ ⇒ **类型层**也派生不出来。

⇒ ⇒ ⇒ 页面上的「来源未知」一栏**显示「服务端判定」而不是数字**
⇒ ⇒ ⇒ **不编**（编一个假 0 比不显示更坏）。

### 2.4 409 的 `detail` = **窗口快照**（真相源）

`EQUIP_LIST_PUBLISH_*` 九个码的 `detail` 都是契约 `PublishWindowSnapshot`：
4 类计数（`syncing_count` / `need_recalc_count` / `not_checked_count` / `unknown_source_count`）
+ 每类 **≤20 个 id 样本** + `total_equipment_count` + `window_age_seconds` + `oldest_change_at`
⇒ ⇒ ⇒ 页面照它渲染 ⇒ ⇒ ⇒ **这是唯一的「来源未知」真相**。

### 2.5 预览是**下界**（分页上限）

`GET /equipment-list` 的 `limit` 上限 **500** ⇒ ⇒ ⇒ 项目设备超过 500 行时
客户端预览**拿不全** ⇒ ⇒ ⇒ 页面必须显示「只覆盖前 N / 共 M 行 ⇒ 计数是下界」
⇒ ⇒ ⇒ 本批**已实现**（`equip-list-publish-preview` 那张卡下方）。

## 3. 差异原因（**为什么不能顺手把前端来源清单改对**）

- 前端来源清单**确实**列错了（6 项 vs 后端 8 项）⇒ ⇒ ⇒ 但那是 **TODO-157 那一页**的
  **筛选下拉**问题 ⇒ ⇒ ⇒ 改它要动**筛选语义 + 既有测试 + 可能的历史数据**
  ⇒ ⇒ ⇒ **不在本批范围** ⇒ ⇒ ⇒ 本批**只登记**（§6）⇒ ⇒ ⇒ **不改**。
- ⚠️ 若本批顺手把前端清单改成 8 项 ⇒ ⇒ ⇒ 「来源未知」就能客户端算了
  ⇒ ⇒ ⇒ **但那会让「前端清单 = 后端真值」这件事只靠一条注释维持**
  ⇒ ⇒ ⇒ 仍需跨仓守卫 ⇒ ⇒ ⇒ 与其半改，不如**先登记、后单独批**（连带把筛选下拉一起修对）。

## 4. 生效范围 + **待改处的确切改法**（SPEC 修订批机械应用）

⚠️ **本批不改 UI-SPEC 原件** ⇒ ⇒ ⇒ 以下是**改法**：

| # | 改成 |
|---|---|
| ① | 页面清单补一行：**设备表发布** · `/equipment-list/publish` · 入口（菜单 + 设备台账页按钮）**按角色隐藏** · 角色集合 = 全局 {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN} ∪ 项目 {DESIGNER, PROJECT_LEAD} |
| ② | 设备台账节补「发布向导」小节，措辞建议：**「发布前预览仅供参考（客户端聚合，计数为下界；『来源未知』由服务端判定）⇒ 真相源 = 服务端 409 响应里的窗口快照」**；两条路：**不声明**（窗口开着 ⇒ 409 ⇒ 页面列出 4 类计数与 id 样本）/ **声明**（≤300 秒 + 理由必填 ⇒ 放行）⇒ ⚠️ **待重算 / 未签审 / 来源未知是硬阻断，声明也救不了** |

⇒ ⇒ ⇒ 届时 `docs/PCS-UI-SPEC.md` 走**版本 bump**（版本历史行加一条，注明本 NOTE）。

## 5. 不许动的东西（**边界**）

- **后端发布闸零改动**（B3-1 只在批 3 的**后端**提交里改过一次 ⇒ 本批**不动**）
  ⇒ ⇒ ⇒ 本 NOTE 描述的是**前端**。
- **窗口声明的留痕 = 审计行**（B3-2）⇒ ⇒ ⇒ `EQUIP_LIST_PUBLISH_REQUESTED` 的
  `detail` 已带 `window` 快照 + `accepted_window` ⇒ ⇒ ⇒ **零 schema 变更**
  ⇒ ⇒ ⇒ 前端**不落本地副本**（声明只随请求走 ⇒ 服务端落审计）。
- ⚠️ **全局分支必须保持字面量调用**（`/meta/permissions` 的 AST 扫描靠它）
  ⇒ ⇒ ⇒ 前端那侧靠**跨仓守卫**（§2.1）⇒ ⇒ ⇒ **两边都别动成变量**。
- **零契约变化**（`equipment-list/publish` 的请求/响应**早已**在契约里）⇒ ⇒ ⇒
  本批**不需要**重跑 `api:gen` / `api:check`（除非别处改了契约）。

## 6. 残留（登记 ⇒ 不在本批闭）

- ⚠️ **前端设备台账的「来源」筛选下拉列错了**（6 项 vs 后端 8 项 · §2.3①）
  ⇒ ⇒ ⇒ 登记为**新条目**（**不进本批**）⇒ ⇒ ⇒ 连带修法：前端清单落成 JSON +
  跨仓守卫 + 筛选下拉补齐 `COOL_TOWER/PSYCHRO/OPEN_CHANNEL`、去掉 `MANUAL`。
- **UI-SPEC 的两处补写**（§4①②）⇒ ⇒ ⇒ 属 **SPEC 修订批**（V1.0 冻结 ⇒ 需版本 bump）。
- **前端「同步中」判据的后端化**（本批是**客户端复刻**后端口径 ⇒ 两份判据）
  ⇒ ⇒ ⇒ 若后端改判据 ⇒ 前端**必须跟着改**（守卫现在**只**盯角色表，不盯判据）
  ⇒ ⇒ ⇒ 登记（属 MEDIUM）。
