---
module: pcs-backend 审计工具（`scripts/audit_list_endpoints.py`）· 守卫端点面
date: 2026-12-09
problem_type: security_issue
component: authorization / audit
severity: critical
tags: [authorization, guard-coverage, conditional-guard, fail-open, audit-tool, strict_client, TODO-128, TODO-129, batch-s1]
symptoms:
  - "`GET /api/v1/util/results` 不传 `project_id` 时返回**全表** ⇒ ⇒ ⇒ 跨项目读"
  - "`GET /api/v1/util/summary` / `/energy-consumption` / `/water-balance` 的「最新一条」取的是**全局**最新 ⇒ ⇒ ⇒ 有权用户反而 404"
  - "`POST /api/v1/change-impact/{type}/{id}/confirm-recalc` 记录不存在时**守卫整段不跑** ⇒ ⇒ ⇒ 端点照样 200 ⇒ ⇒ ⇒ 随后跑**全局** CIA 扫描 ⇒ ⇒ ⇒ 越权用户能触发别人项目的 STALE 标记"
  - "`POST /api/v1/util/aggregate` **恒 500**（`source_aggregator` 读的 ORM 列名不存在）"
  - "审计工具报「守卫端点 129」，台账也写 129 ⇒ ⇒ ⇒ 实测 **185** ⇒ ⇒ ⇒ 工具自己漏了 **59** 个"
root_cause: conditional_guard_is_fail_open_and_the_audit_tool_only_sees_names
resolution_type: test_and_source_fix
related_components: [pcs-backend/app/api/v1/util.py, pcs-backend/app/api/v1/change_impact.py, pcs-backend/scripts/audit_list_endpoints.py, pcs-backend/tests/api/v1/test_guard_matrix_strict.py]
---

# 条件守卫是 fail-open —— 而审计工具只看得见「名字」

> 批次：2026-12-09 · 批 S1（TODO-128 的一半 · TODO-129 的工具盲区）
> 计划：`/home/pangzy/.claude/plans/todo-119-tingly-flute.md`

---

## 一 · 根因：守卫的**位置**决定它是 fail-closed 还是 fail-open

绝大多数项目的授权闸写成这样：

```python
if project_id is not None:
    await check_project_access_or_404(db, user_id=..., project_id=project_id, ...)
```

⇒ ⇒ ⇒ **守卫名在** ⇒ ⇒ ⇒ 任何「按名字找守卫」的静态工具都判它 `authz`
⇒ ⇒ ⇒ **但守卫只在调用方传了 `project_id` 时才跑**
⇒ ⇒ ⇒ **不传 ⇒ 守卫不跑 ⇒ 请求继续往下走** ⇒ ⇒ ⇒ **fail-open**。

⇒ ⇒ ⇒ 这是**形状缺陷**，不是「忘了写守卫」⇒ ⇒ ⇒ 端点看起来是好的。
⇒ ⇒ ⇒ `GET /util/results` 就是这个形状 ⇒ ⇒ ⇒ service 层的过滤也是
「传了才按项目过滤」⇒ ⇒ ⇒ 不传 = **全表返回** ⇒ ⇒ ⇒ **跨项目读**。

⚠️ **同族的第二个形状**（`confirm_recalc`）：

```python
if pre_record is not None:      # ← 记录不存在 ⇒ 守卫整段跳过
    await check_record_access_or_404(...)
```

⇒ ⇒ ⇒ 守卫「记���不存在」和「无权」**区别对待**
⇒ ⇒ ⇒ 而端点在守卫之后跑的是**全局** `engine.scan_stale()`
⇒ ⇒ ⇒ 越权用户用一个随机 UUID 就能触发**别人项目**的 STALE 标记。

⇒ ⇒ ⇒ **判据**：守卫调用**必须无条件执行**（守卫内部自己去判「记录在不在」）。
⇒ ⇒ ⇒ 端点自己抛的 404 与守卫的 404 必须**逐字同形**（TODO-187b），
否则越权者能靠文案**枚举出记录是否存在**。

## 二 · 审计工具的三条盲区（工具自己漏了 59 / 185）

| # | 盲区 | 修法 |
|---|---|---|
| 1 | `AUTHZ_GUARDS` **不认** `check_record_access_or_404`（内部直接委托 `check_project_access_or_404`）| 登记进白名单 ⇒ `records_actions` 的 13 个写端点从 `role_only` 变 `authz` |
| 2 | **不认经本地 helper 的间接守卫**（`_local_calls()` 只记录名字 ⇒ **从不解析它的体**）| `_resolve_local_guards`（**递归**）⇒ `records_actions` 13 + `supplier` 6 |
| 3 | **条件守卫**与无条件守卫**混在一起** | 拆出 `conditional_guards` 字段（`state` 仍是 `authz`）⇒ ⇒ ⇒ **「守卫名在」不再等于「守卫一定触发」**|

⇒ ⇒ ⇒ 守卫端点 **126 → 185** ⇒ ⇒ ⇒ **台账上的「129」不可信**
⇒ ⇒ ⇒ 动手前必须**实测规模**（本仓的教训：台账规模系统性偏小）。

⚠️ **仍然存在的盲区**（已登记 **TODO-273**）：**跨模块 service 层**的守卫看不见
⇒ ⇒ ⇒ `report-builder` 的 4 个端点被误判 `role_only`
⇒ ⇒ ⇒ 本批用**显式差集清单**（每条带理由）把它们记下来 ⇒ ⇒ ⇒ 而不是让它们静默掉出覆盖范围。

## 三 · 守卫矩阵：**数据驱动** + **两条断言缺一不可**

`tests/api/v1/test_guard_matrix_strict.py`：

- 端点集合**从 `docs/openapi.json` + 审计脚本派生** ⇒ ⇒ ⇒ **新端点自动进矩阵**
  ⇒ ⇒ ⇒ **漏不掉**（此前只有一张人工台账 ⇒ merkel 就是这样漏掉的）。
- 两条断言：
  1. **无权 ⇒ 404**（与「不存在」**逐字同形**）
  2. **有权 ⇒ 不是守卫的 404**（**正向对照**）
  ⇒ ⇒ ⇒ ⚠️ **只测第 1 条的话，「永远拒绝」的端点也能过**
  ⇒ ⇒ ⇒ 第 2 条是第 1 条的**牙齿**（变异自证 M1：守卫改「永远拒绝」⇒ **73 红**）。

⚠️ **S1 / S2 的边界必须按「守卫判据由什么决定」切**：

- **S1 · request-pid**（请求里带 `project_id`）⇒ 守卫判据**完全由请求决定**
  ⇒ ⇒ ⇒ 造个「别人的项目」就能断 ⇒ ⇒ ⇒ **可测**。
- **S2 · record-scoped**（项目从**记录**反查）⇒ 守卫的 404 与「记录不存在」的 404
  **逐字同形** ⇒ ⇒ ⇒ 只看状态码**分不出** ⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒真**
  ⇒ ⇒ ⇒ **测了等于没测** ⇒ ⇒ ⇒ 只能靠**ORM 种子**分 ⇒ ⇒ ⇒ 归后续批次。

⚠️ **三个实测踩到的坑**（都写进文件头当纪律）：

1. **`client` fixture 把守卫 mock 成永远 True** ⇒ ⇒ 越权断言**恒绿**
   ⇒ ⇒ ⇒ 必须用 **`strict_client`**。
2. **角色闸在项目守卫之前** ⇒ ⇒ 用 `DESIGNER` 打只放行 `APPROVER` 的端点
   ⇒ ⇒ ⇒ **403 盖住 404** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 矩阵改为**运行时探测**角色
   （静态 `require_roles(...)` 抽取**不够用** —— 仓里有
   `require_roles(actor, *_roles_for(StateTransition.X))` 这种**间接**写法）。
3. **`SYSTEM_ADMIN` 会 bypass 项目守卫** ⇒ ⇒ ⇒ 兜底角色**绝不能**是它
   ⇒ ⇒ ⇒ （实测：兜底用 SYSTEM_ADMIN ⇒ 端点返回 200 ⇒ 看起来像「守卫没生效」
   ⇒ ⇒ ⇒ 其实**测试自己把守卫关掉了**）。

## 四 · 通用规则

⇒ ⇒ ⇒ **凡是「守卫调用在条件分支里」的端点 ⇒ ⇒ ⇒ 守卫是 fail-open**
⇒ ⇒ ⇒ **判据**：守卫必须**无条件**执行 ⇒ ⇒ ⇒ 「记录不存在」由守卫自己判。
⇒ ⇒ ⇒ **静态审计工具只看守卫名 ⇒ ⇒ ⇒ 必然漏掉「条件守卫」**
⇒ ⇒ ⇒ ⇒ ⇒ 必须同时报**无条件守卫**与**条件守卫**两个集合。
⇒ ⇒ ⇒ **人工台账的规模不可信** ⇒ ⇒ ⇒ 动手前先实测 ⇒ ⇒ ⇒ 然后把实测值写成**棘轮下限**
（此处 15 → 19 ⇒ ⇒ ⇒ 此前**可静默删 4 条**）。
⇒ ⇒ ⇒ **反向棘轮**（有守卫的端点必须落在矩阵 ∪ 台账 ∪ **显式豁免清单**）
⇒ ⇒ ⇒ 每条豁免**必须带理由** ⇒ ⇒ ⇒ 新端点不登记就红。

⇒ ⇒ ⇒ 解法：矩阵见 `pcs-backend/tests/api/v1/test_guard_matrix_strict.py`；
工具见 `pcs-backend/scripts/audit_list_endpoints.py`。
