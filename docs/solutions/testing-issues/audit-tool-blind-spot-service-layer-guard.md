---
module: pcs-backend 审计工具（scripts/audit_list_endpoints.py）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "守卫端点数 **186**（实测）⇒ 但物流面（`/streams/**` 20 个端点）**全部**有项目守卫，却只被判出 **2** 个 ⇒ ⇒ ⇒ 「有守卫却从没被测过」"
  - "守卫在 **service 层**（`app/services/stream_batch_service.py` · `app/services/user_project_service.py`）⇒ ⇒ ⇒ 而工具的跨模块解析**只限 `app.api.v1.*`** ⇒ ⇒ ⇒ 看不见"
  - "守卫写在**类的方法**里（`DefinitionService.publish` / `.reject`）⇒ ⇒ ⇒ 而工具只有「模块级函数表」⇒ ⇒ ⇒ 方法体**不在表里** ⇒ ⇒ ⇒ 看不见"
  - "`has_project_access` 是**服务层的项目归属谓词**（回 bool）⇒ ⇒ ⇒ 它**不在 `AUTHZ_GUARDS`** ⇒ ⇒ ⇒ 连**同模块**的调用都认不出"
  - "⚠️ **常量摆设**：`CROSS_MODULE_PACKAGES` 声明了白名单 ⇒ ⇒ ⇒ 而 `_imported_helpers` 里**硬编码**了两条前缀 ⇒ ⇒ ⇒ 改白名单**毫无效果** ⇒ ⇒ ⇒ 变异自证**测不出来**"
root_cause: static_guard_discovery_only_resolves_api_layer_module_functions
resolution_type: tooling_fix
related_components:
  - pcs-backend/scripts/audit_list_endpoints.py
  - pcs-backend/tests/scripts/test_audit_list_endpoints.py
  - pcs-backend/tests/guard_matrix_s2g_specs.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
  - pcs-backend/tests/api/v1/test_guard_matrix_strict.py
tags:
  - false-negative
  - coverage-hole
  - service-layer
  - static-analysis
  - TODO-273
  - batch-s2g
---

# 审计工具的**第五/六/七条盲区**：守卫在 **service 层** · 在**类方法**里 · 是**谓词** ⇒ ⇒ ⇒ 端点掉出台账

> 批次：2026-12-09 · 批 S2g
> 归属：**TODO-273**（批 S2b 修的是 **api 层**跨模块 ⇒ ⇒ ⇒ service 层盲区仍在）
> 前作：`docs/solutions/testing-issues/audit-tool-blind-spot-cross-module-guard.md`（批 S2 · api 层跨模块）

---

## 一 · 现象

批 S2 修完 **api 层**跨模块盲区后，把工具的输出跟守卫矩阵对账 ⇒ ⇒ ⇒ 发现：

| 端点 | 守卫实际在哪 | 工具判成 |
|---|---|---|
| `POST /streams/batch-submit` | `app/services/stream_batch_service.py` → `has_project_access` | `role_only` |
| `POST /report-builder/definitions/{def_id}/publish` | `app/services/report/definition_service.py::DefinitionService.publish` | `role_only` |
| `POST /report-builder/definitions/{def_id}/reject` | 同上（`.reject`）| `role_only` |
| `GET/PATCH/DELETE /streams/{stream_id}` 等 **18** 个 | `app/api/v1/streams.py` 的本地 helper → `has_project_access` | `role_only` |

⚠️ 最后一行**更刺眼**：守卫**就在同模块**（`streams.py` 自己）⇒ ⇒ ⇒
它不是「跨模块看不见」⇒ ⇒ ⇒ **是「`has_project_access` 这个名字压根没被登记」**。

⇒ ⇒ ⇒ 这 **26** 个端点**有守卫** ⇒ ⇒ ⇒ 但**不在任何台账里**
⇒ ⇒ ⇒ 「有守卫却从没被测过」⇒ ⇒ ⇒ 守卫**删掉也照样绿**。

## 二 · 根因（三条，各自独立）

| # | 根因 | 形状 |
|---|---|---|
| A | `AUTHZ_GUARDS` **不含 `has_project_access`** | 它是**谓词**（回 bool）不是抛错器 ⇒ ⇒ ⇒ 抛 404 是**调用方**的活 ⇒ ⇒ ⇒ 但「这个端点判了项目归属」**成立** |
| B | 跨模块解析**只认 `app.api.v1.*`** | 服务层（`app.services.*`）整片看不见 |
| B2 | 工具只有「**模块级函数表**」 | `DefinitionService.publish` 是**类方法** ⇒ ⇒ ⇒ 不在表里 |

⇒ ⇒ ⇒ B 与 B2 **不是同一条**：B 是「哪个目录」，B2 是「函数还是方法」。

## 三 · 修法（以及**为什么老理由不再成立**）

### 3.1 白名单从「按包前缀」改成「**按模块自己的路径**」

批 S2 的老理由是：「只认 `app.api.v1.*` ⇒ 免得跟 api 目录里**碰巧同名**的函数配对」。

⇒ ⇒ ⇒ **这个理由在批 S2g 失效了** ⇒ ⇒ ⇒ 因为现在的解析方式是
⇒ ⇒ ⇒ 「import 里的**模块路径** ⇒ ⇒ ⇒ 回到**它自己的文件**去解析」
⇒ ⇒ ⇒ `app.services.report.definition_service` ⇒ ⇒ ⇒ **只可能**落到
⇒ ⇒ ⇒ `app/services/report/definition_service.py` ⇒ ⇒ ⇒ **认错人不再可能**
⇒ ⇒ ⇒ ⇒ 所以服务层可以安全纳入。

### 3.2 类方法（形状二）

守卫常常写在**类的方法**里 ⇒ ⇒ ⇒ 工具补 `_class_method_map` +
`_instance_method_calls` ⇒ ⇒ ⇒ 只认两种接收者形状：

1. `Cls(...).method()`（直接在实例化上调）；
2. `var.method()`（`var` 是**局部变量**且**被赋成了** `Cls(...)`）。

⇒ ⇒ ⇒ 别的接收者（`db` · `session` …）一律不认 ⇒ ⇒ ⇒ 免得把 `db.get(...)`
误认成 `DefinitionService.get`。

### 3.3 ⚠️ **常量摆设**——本批**最值钱**的一条

修 B 时我先声明了白名单常量 `CROSS_MODULE_PACKAGES = ("app.api.v1.", "app.services.")`
⇒ ⇒ ⇒ **但 `_imported_helpers` 里仍然硬编码着两条 `startswith`**
⇒ ⇒ ⇒ 常量**从未被读** ⇒ ⇒ ⇒ 白名单形同虚设。

⚠️ **是变异自证抓到的**：把白名单改窄 ⇒ ⇒ ⇒ **一条测试都没红**
⇒ ⇒ ⇒ 「白名单」这条改动**根本没有效果** ⇒ ⇒ ⇒ 把它接上之后，
⇒ ⇒ ⇒ 同一条变异**立刻红三条**。

⇒ ⇒ ⇒ **教训**：新加的「配置项」必须有一条**只依赖它**的用例
⇒ ⇒ ⇒ 否则「改了没反应」和「改了有反应」在 CI 里**长得一样**。

## 四 · 影响面（实测）

| 指标 | 批 S2g 之前 | 批 S2g 之后 |
|---|---|---|
| 守卫端点（`authz`） | **186** | **212**（**+26**）|
| S1 矩阵格子 | 106 | **108**（+2）|
| S2 已覆盖 | 79 | **103**（+24）|
| S2 台账剩余 | 1 | **1**（不变）|

⚠️ **26 条**里：**2 条**进 S1（`report-builder` 的 `POST /definitions` ·
`PUT /definitions/{def_id}` —— 它们**请求体里带 `project_id`** ⇒ ⇒ ⇒
S1 的通用机制**免费**覆盖）⇒ ⇒ ⇒ 其余 **24** 条进 S2（批 S2g 的新规格表）。

## 五 · 三族断言形状（**别混成一种**）

| 族 | 守卫的形状 | 负向断言 |
|---|---|---|
| `streams` / `state-points` / `lineage` / `report-builder` | 抛 **404** | 「无权 ⇒ 404（且 `guard_code` 对得上）」|
| `streams/batch-submit` | **失败项**（整体 **404** · 2026-12-14 修订）| 「我们那条落在 `failed` 里 + 码对得上」|
| `equipment-list/bulk-sync` | **失败项**（整体 **404** · 2026-12-14 修订）| 同上（码字段是 `error_code`，id 嵌在 `entry.source_record_id`）|

⚠️ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒不成立**
⇒ ⇒ ⇒ 必须另开一档断言（`mode="batch"`）。

⚠️⚠️ **2026-12-14 修订**（TODO-294 · 裁决实施批 A）—— 批量端点族此前回
**207 / 200**（整体 2xx）⇒ ⇒ ⇒ 「无权」与「不存在」之间留着枚举缝
⇒ ⇒ ⇒ 改为：批次里有「不存在 / 跨项目」条目 ⇒ **整体 404**（**体不变**）
⇒ ⇒ ⇒ 与单对象端点同一条规则 ⇒ ⇒ ⇒ 失败项**逐字同形**（跨项目与「真不存在」
**同码 + 同文案**）⇒ ⇒ ⇒ 且失败清单**按请求顺序** ⇒ ⇒ ⇒ 顺序不携带信息。
⇒ 登记：`docs/PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md`。

## 六 · 可复用的教训

- **静态守卫发现工具必须顺着真实 import 图走**，而且**目录与「函数 vs 方法」是两个独立维度**。
- **谓词型守卫**（回 bool）**也是守卫** —— 抛 404 是调用方的活，
  但「这个端点判了归属」这件事**成立** ⇒ ⇒ ⇒ 不登记它 ⇒ ⇒ ⇒ 就是假阴性。
- **判据升级后，老的保守理由要重新审视**（批 S2 的「免得认错人」在
  「按路径解析」下**不再成立** ⇒ ⇒ ⇒ 不重新审视就会一直够不着服务层）。
- **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」这条**通用断言对它恒假**
  ⇒ ⇒ ⇒ 断言形状必须**跟着守卫的形状走**。
- ⚠️ **「新增了配置项」必须有「只依赖它」的用例** ⇒ ⇒ ⇒ 否则变异自证**测不出**它没接上。
