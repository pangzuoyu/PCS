---
module: pcs-backend 审计工具（scripts/audit_list_endpoints.py）
date: 2026-12-11
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "路由变量**不叫 `router`** ⇒ ⇒ ⇒ `sim_imports_query.py` 的 `@project_router.get` **整条端点**被工具漏掉 ⇒ ⇒ ⇒ 它有项目守卫却**从没被测过**"
  - "守卫写在**类的实例方法**里（`DefinitionService(db).get(...)`）⇒ ⇒ ⇒ 工具的跨模块解析只认**模块级函数** ⇒ ⇒ ⇒ 5 条端点被误判 `role_only` ⇒ ⇒ ⇒ 「有守卫却从没被测过」"
  - "端点集合若取自**导出的** `docs/openapi.json` ⇒ ⇒ ⇒ 忘了 regen 就**滞后** ⇒ ⇒ ⇒ **新增**端点根本不在里面 ⇒ ⇒ ⇒ 前向棘轮**变瞎**（而它恰恰在防这件事）"
root_cause: static_endpoint_discovery_assumes_one_router_variable_name_and_module_level_helpers
resolution_type: tooling_fix
related_components:
  - pcs-backend/scripts/audit_list_endpoints.py
  - pcs-backend/tests/scripts/test_audit_list_endpoints.py
  - pcs-backend/tests/api/v1/test_project_scope_forward_ratchet.py
  - pcs-backend/tests/api/v1/test_guard_matrix_strict.py
tags:
  - false-negative
  - coverage-hole
  - static-analysis
  - forward-ratchet
  - TODO-128
  - batch-s2m
---

# 审计工具的**第八/九条盲区**：路由变量**不叫 `router`** · 守卫在**类方法**里 ⇒ ⇒ ⇒ 端点掉出台账

> 批次：2026-12-11 · 批 S2m（T1）
> 归属：**TODO-128**（收尾半）
> 前作：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md`（批 S2g · service 层盲区）

---

## 一 · 现象

批 S2g 修完 service 层盲区后，把工具的输出跟守卫矩阵对账 ⇒ ⇒ ⇒ 发现两处**新的**假阴性：

1. **`GET /projects/{project_id}/imports`** 这条端点**工具压根没收录**
   ⇒ ⇒ ⇒ 它的装饰器是 `@project_router.get(...)`（**变量名不叫 `router`**）
   ⇒ ⇒ ⇒ 工具的 `_decorator_route` 只认 `target.value.id == "router"`
   ⇒ ⇒ ⇒ 而 `_router_prefix` 只取**第一个** `APIRouter` 的前缀 ⇒ ⇒ ⇒ 整条漏掉；
2. **5 条端点**被误判 `role_only`（实际是 `authz`）
   ⇒ ⇒ ⇒ 它们的守卫是 `DefinitionService(db).get(...)` 这种**实例方法调用**
   ⇒ ⇒ ⇒ 工具的跨模块解析只认**模块级函数** ⇒ ⇒ ⇒ 看不见。

⇒ ⇒ ⇒ **守卫端点 186 → 225**（S1 **106 → 112** · S2 已覆盖 **79 → 112**）
⇒ ⇒ ⇒ 那 39 条此前「**有守卫却从没被测过**」。

---

## 二 · 根因（两条，都是**「按名字/按形状」**的假设）

### 盲区 ⑧ · 路由变量名假设

```python
# ❌ 旧：只认这一个名字
if target.value.id == "router":
```

⇒ ⇒ ⇒ **名字是约定，不是保证** ⇒ ⇒ ⇒ 一旦有人写 `project_router` / `report_router`
⇒ ⇒ ⇒ 那**整个 router** 的端点**静默消失**（不报错、不告警）。

**修法** ⇒ ⇒ ⇒ 认**任意** `APIRouter` 变量名 ⇒ ⇒ ⇒ 且按**装饰器所在的那个变量**
取前缀 ⇒ ⇒ ⇒ （同一文件里多个 router 时，前缀**各归各**）。

### 盲区 ⑨ · 守卫形状假设

工具的跨模块解析此前只认「`from X import f` ⇒ 调用 `f(...)`」这种**模块级函数**形状
⇒ ⇒ ⇒ `Cls(db).method(...)` 这种**实例方法**形状**不在表里** ⇒ ⇒ ⇒ 看不见。

⇒ ⇒ ⇒ **危险在于**：看不见 ⇒ ⇒ ⇒ 不进台账 ⇒ ⇒ ⇒ **守卫删掉也照样绿**
⇒ ⇒ ⇒ 「有守卫」和「守卫被测过」被混为一谈。

---

## 三 · 第三条（不是盲区 · 是**取数口径**）：端点集合必须**现场**生成

前向棘轮（新增 `tests/api/v1/test_project_scope_forward_ratchet.py`）要枚举
「**全部**端点」⇒ ⇒ ⇒ 若从**导出的** `docs/openapi.json` 取
⇒ ⇒ ⇒ 忘了 regen 就**滞后** ⇒ ⇒ ⇒ **新增**端点根本不在里面
⇒ ⇒ ⇒ 棘轮**变瞎** —— 而它恰恰在防「新增端点漏守卫」。

⇒ ⇒ ⇒ **现场**从 FastAPI app 生成（`app.openapi()`）⇒ ⇒ ⇒ 永远新鲜
⇒ ⇒ ⇒ 守卫形态仍来自审计工具（源码解析）⇒ ⇒ ⇒ **两个源交叉**
⇒ ⇒ ⇒ 一个源瞎了 ⇒ ⇒ ⇒ 另一个能看出来（规则 4：「契约里有 · 工具没收录 ⇒ 红」）。

---

## 四 · 修法与验证

| 动作 | 位置 |
|---|---|
| 认**任意** `APIRouter` 变量名 + 按变量取前缀 | `scripts/audit_list_endpoints.py` |
| 跨模块解析支持**类方法**调用形状 | `scripts/audit_list_endpoints.py` |
| 前向棘轮（4 条规则 + 2 处变异自证 + 3 处非空自检） | `tests/api/v1/test_project_scope_forward_ratchet.py` |

**验证** ⇒ ⇒ ⇒ 守卫端点 **186 → 225** ⇒ ⇒ ⇒ S1 **106 → 112** · S2 已覆盖 **79 → 112**
⇒ ⇒ ⇒ 矩阵 `test_matrix_covers_every_request_pid_endpoint` 仍绿
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **无一遗漏**。

**变异自证**（3 处，**零生产源码改动**）：

- 摘掉审计工具登记表里的 `check_record_access_or_404` ⇒ 规则 2 **报出来**；
- 摘掉 `SCOPE_FILTERS` 里的 `authorized_project_ids` ⇒ 规则 1 **报出来**；
- 删掉**一条豁免** ⇒ 下限棘轮 **报出来** + 规则 4 **报出来**。

---

## 五 · 教训（可迁移）

1. **「按名字识别」是静态分析的**头号假阴性来源** ⇒ ⇒ ⇒ 名字是约定 ⇒ ⇒ ⇒
   改成**按类型 / 按所在对象**识别（`isinstance(node, ast.Call)` + 变量名来自 AST）。
2. **看不见 ≠ 没有** ⇒ ⇒ ⇒ 「工具没收录」必须**本身是个错误**
   ⇒ ⇒ ⇒ 规则 4（「契约里有 · 工具没收录 ⇒ 红」）是**必备**的，不是锦上添花。
3. **枚举的输入源要「现场」而非「产物」** ⇒ ⇒ ⇒ 产物会滞后 ⇒ ⇒ ⇒ 滞后期间新端点**无人看管**。
4. **台账的「覆盖」要能自证** ⇒ ⇒ ⇒ 计数对账（`audited == covered | s2`）+
   **变异自证**（改坏工具 ⇒ 必须红）⇒ ⇒ ⇒ 否则「覆盖 100%」只是一句口号。
