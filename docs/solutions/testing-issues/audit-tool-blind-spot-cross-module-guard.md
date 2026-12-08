---
module: pcs-backend 审计工具（scripts/audit_list_endpoints.py）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "守卫端点数 **185**（实测）⇒ 但 `GET /records/{module}/{record_id}/edits` **明明有**项目守卫，却不在任何守卫台账里 ⇒ ⇒ ⇒ **有守卫却从没被测过**"
  - "审计工具把它判成 `role_only`（只认 `require_roles`）⇒ ⇒ ⇒ 反向棘轮（每个有守卫的端点必须登记）**也救不了它** ⇒ ⇒ ⇒ 因为它压根没被认成 `authz`"
  - "守卫在**别的模块**的 helper 里（`from app.api.v1.records_actions import load_record`）⇒ ⇒ ⇒ 而工具**只解析同模块的本地函数** ⇒ ⇒ ⇒ 看不见"
  - "第一版修法（把「所有调用过的名字」都拿去和所有 api 模块配对）⇒ ⇒ ⇒ **同名误配** ⇒ ⇒ ⇒ 会把守卫**凭空安到**不相干的端点上"
root_cause: static_guard_discovery_only_resolves_same_module_helpers
resolution_type: tooling_fix
related_components:
  - pcs-backend/scripts/audit_list_endpoints.py
  - pcs-backend/tests/scripts/test_audit_list_endpoints.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
tags:
  - false-negative
  - coverage-hole
  - cross-module
  - static-analysis
  - TODO-273
  - batch-s2
---

# 审计工具的**第四条盲区**：守卫**跨模块** ⇒ ⇒ ⇒ 端点掉出台账 ⇒ ⇒ ⇒ 从没被测过

> 批次：2026-12-09 · 批 S2（第二部分）
> 计划：`/home/pangzy/.claude/plans/todo-119-tingly-flute.md`

---

## 一 · 现象

批 S2 扫 record-scoped 端点时，发现 `GET /records/{module}/{record_id}/edits`
**不在任何守卫台账里**。手工读代码确认：它 `from app.api.v1.records_actions import load_record`
⇒ 而 `load_record` 内部调 `check_record_access_or_404` ⇒ ⇒ ⇒ **它是有项目守卫的**。

⇒ ⇒ ⇒ 但审计工具把它判成 `role_only`
⇒ ⇒ ⇒ 于是它**不在**「有守卫」的清单里
⇒ ⇒ ⇒ 于是**任何**守卫棘轮都管不到它
⇒ ⇒ ⇒ **等于这个端点从没被测过**（守卫在不在，两种结果都一样）。

## 二 · 根因

审计工具的间接守卫解析（批 S1 加的）**只看同模块的本地函数**：

```python
local_names = _local_calls(node, locals_)   # ← 同模块的 helper
for lname in local_names:
    for g in _resolve_local_guards(lname, funcs, aliases):
        ...
```

`record_edits.py` 的 `load_record` 是 **import 进来的** ⇒ 不在 `locals_` 里 ⇒ 看不见。

⇒ ⇒ ⇒ 前三条盲区（`AUTHZ_GUARDS` 不认 `check_record_access_or_404` /
不认经本地 helper 的间接守卫 / 不认条件守卫）都修完了
⇒ ⇒ ⇒ **盲区是按「一个一个撞」发现的**，不是「一次想全」。

## 三 · 修法（两条约束同时满足）

1. **顺着 import 解析**：`from app.api.v1.X import f` ⇒ 记录 `f → X`
   ⇒ 到 `X` 的模块 AST 里解析 `f` 的体 ⇒ ⇒ ⇒ 守卫才算数。
2. **不许凭空造守卫 / 不许认错人**：
   - 只认 **`app.api.v1.*`** 的 import（别处 import 来的同名函数**不配对**）；
   - 只解析**确实被调用过**的名字（`ast.Call` 的末段名）；
   - 解析到的守卫必须**真的在**那个 helper 的体里。

⇒ 工具新增输出字段 `cross_module_guards` ⇒ ⇒ ⇒ 审计者能看出「这个守卫来自别的模块」。

**实测效果**：守卫端点 **185 → 186**，翻转的**只有 1 个**（`/edits`）⇒ ⇒ ⇒
说明约束 2 生效（否则会翻一大片）。

## 四 · 为什么「新增用例」之外还要**加一条棘轮**

守卫矩阵的 `test_every_s2_covered_endpoint_really_has_a_guard` 已经在做
「清单里的端点必须**真的**被工具判成 `authz`」的自证
⇒ ⇒ ⇒ 这次 `/edits` 能进清单，正是因为工具先修对了
⇒ ⇒ ⇒ **工具错了，矩阵会红**（实测：把跨模块解析关掉 ⇒ 该用例立刻红）。

⇒ ⇒ ⇒ 结论：**静态工具的盲区不会自己消失，只会「安静地少守一个端点」**
⇒ ⇒ ⇒ 每修一条盲区，都要问「有没有反向用例钉住它」。

## 五 · 可复用的教训

- 静态守卫发现工具，**必须顺着真实 import 图走**，否则「有守卫」= 「同模块有守卫」。
- 修盲区时**先量影响面**（185 → 186，只翻 1 个）⇒ ⇒ ⇒ 才能确认没引入误配。
- 工具自身的回归用例要**两路**：
  - **合成夹具**（可控地造出跨模块形状 ⇒ 断「认得出来」）+
  - **真模块回归**（`record_edits` 必须全 `authz` ⇒ 断「现实里那一个没漏」）。
- 合成夹具之外还要有**反向夹具**：helper 里**没有**守卫 ⇒ 必须仍是 `none` ⇒
  否则「解析失败 ⇒ 判 `none`」与「解析正确 ⇒ 判 `authz`」在测试里**长得一样**。
