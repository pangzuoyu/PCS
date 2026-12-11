---
module: pcs-backend 审计候选判定表（`scripts/guard_candidate_verdicts.py`）+ 棘轮测试（`tests/scripts/test_audit_guard_candidates.py`）
date: 2026-12-11
problem_type: workflow_pattern
component: audit_tool
severity: medium
symptoms:
  - "批末**默认车道**红 **4 条**，且**全在同一个文件**：`tests/scripts/test_audit_guard_candidates.py` ⇒ ⇒ ⇒ 报错是「候选 ⇄ 判定表 不同步」，**不是**「你的新端点缺了什么」"
  - "`AssertionError: 新露出的候选没判定：['PUT /admin/users/{user_id}/roles']` ⇒ ⇒ ⇒ **新端点**没进判定表"
  - "`AssertionError: 候选从 105 条涨到 106 条 ⇒ ⇒ 审计工具退步了` ⇒ ⇒ ⇒ **棘轮**把「新增端点」误报成「工具退步」"
  - "同一批里 `test_a_new_candidate_is_reported`（**变异自证**）也红 ⇒ ⇒ ⇒ 但它的失败信息是**误导性**的（它其实是对的：新端点没判定 ⇒ 变异断言多出一条）"
root_cause: new_endpoint_without_verdict_and_ratchet_bumps
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - audit_tool
  - tests
tags:
  - audit-tool
  - guard-candidates
  - ratchet
  - new-endpoint
  - batch-a1
---

# 新增端点 ⇒ ⇒ ⇒ 审计候选**判定表** + **两条棘轮基线** 三处必须同步

## 现象

批 A1 新增 `PUT /api/v1/admin/users/{user_id}/roles` ⇒ ⇒ ⇒ 批末默认车道
**红 4 条**（全在 `tests/scripts/test_audit_guard_candidates.py`）：

```
FAILED test_candidates_and_verdicts_are_in_sync
    AssertionError: 新露出的候选没判定：['PUT /admin/users/{user_id}/roles']
FAILED test_a_new_candidate_is_reported
FAILED test_candidate_count_never_grows
    AssertionError: 候选从 105 条涨到 106 条 ⇒ ⇒ 审计工具退步了
FAILED test_gate_script_exits_zero
```

## 根因：这不是一个坑，是**三处联动**

`scripts/audit_list_endpoints.py` 把每个端点分成四态（`authz` / `role_only` /
`type_only` / `none`）⇒ ⇒ ⇒ 后两态 = **候选**（工具认为「这里没有**项目归属**守卫」）
⇒ ⇒ ⇒ **候选表与判定表必须逐条相等** ⇒ ⇒ ⇒ 而判定表 `scripts/guard_candidate_verdicts.py`
是**手工维护**的 ⇒ ⇒ ⇒ **新增端点 ⇒ 判定表必少一条**。

⚠️ **新端点几乎必然是候选** —— 判成 `NO_GUARD_NEEDED` 的前提是「端点**不涉及项目数据**」
⇒ ⇒ ⇒ 候选**仍在候选集合里**（判定表解释它为什么不是缺口）⇒ ⇒ ⇒ **候选条数 +1**
⇒ ⇒ ⇒ 撞上「候选条数**只许跌不许涨**」的棘轮。

⇒ ⇒ ⇒ 所以**新增一个端点**要同步**三处**：

| # | 位置 | 改什么 | 忘了会怎样 |
|---|---|---|---|
| 1 | `scripts/guard_candidate_verdicts.py` | 加**一条**判定（端点路径 ⇒ 判定码 + **具体理由**）| 「新露出的候选没判定」⇒ 闸红 |
| 2 | `tests/scripts/test_audit_guard_candidates.py::CANDIDATE_MAX` | **+1**（并写清「这是新端点，不是守卫被删」）| 「候选从 N 涨到 N+1 ⇒ 工具退步」⇒ 闸红 |
| 3 | 同文件 `::VERDICT_BASELINE` | **+1**（判定表只许涨不许跌 ⇒ 顺手收紧下限）| 不红（`>=` 比较）⇒ 但**基线失真** ⇒ 下次真删一条时**少报一条** |

## 为什么这条值得单独记

⚠️ **报错信息完全不指向「你新增的那个文件」** —— 报的是「候选 ⇄ 判定表 不同步」
⇒ ⇒ ⇒ 第一反应会去查审计工具 ⇒ ⇒ ⇒ 而不是查「我刚加的那个端点」。

⚠️ **`test_a_new_candidate_is_reported` 是变异自证**（它故意删掉一条判定来证明闸门会红）
⇒ ⇒ ⇒ 它红**不代表闸门坏了**，而是**它顺带把新端点也暴露了**
⇒ ⇒ ⇒ 它的断言 `unjudged == ["GET /admin/users"]` 在新端点没判定时会变成
**两个元素** ⇒ ⇒ ⇒ 看起来像「变异自证失灵」⇒ ⇒ ⇒ 其实是**真缺陷**。

⚠️ **候选基线是「只许跌」的棘轮** ⇒ ⇒ ⇒ 新增端点天然让它涨 ⇒ ⇒ ⇒
「留痕」的正确姿势是**在基线旁写清这次 +1 的原因**（新增端点 · 不是守卫被删）
⇒ ⇒ ⇒ 而**不是**把棘轮改成「只许涨」（那会放走真正的「守卫被删」）。

## 做法

① 新增端点 ⇒ **先**在 `scripts/guard_candidate_verdicts.py` 找同族端点
   （同一张表 · 同一类守卫）⇒ ⇒ ⇒ 照它的**判定码 + 理由写法**加一条。
② 跑 `cd pcs-backend && uv run python scripts/audit_guard_candidates.py`
   ⇒ ⇒ ⇒ 看「候选 N 条 · 判定 M 条」两个数 ⇒ ⇒ ⇒ **M 应 = N + 已 RESOLVED 的留痕数**。
③ 改两条棘轮基线 ⇒ ⇒ ⇒ `VERDICT_BASELINE`（判定表条数）·
   `CANDIDATE_MAX`（候选条数）⇒ ⇒ ⇒ **各自 +1** ⇒ ⇒ ⇒ 并在注释里写清**为什么**。
④ `uv run pytest tests/scripts/test_audit_guard_candidates.py -q` ⇒ ⇒ ⇒ **全绿**才算完。

⚠️ **理由必须具体到「哪张表 · 哪一行代码」** —— 判定表有一条守卫
`test_every_verdict_carries_a_reason`（空理由 = 没判定）⇒ ⇒ ⇒
且「判定**对不对**」不归机器管 ⇒ ⇒ ⇒ 靠人读理由 ⇒ ⇒ ⇒ 理由要能被第二个人复核。

## 关联

- `docs/solutions/workflow-patterns/new-module-must-regenerate-the-generated-docs.md`
  ⇒ 同族：**新增/移动后端模块 ⇒ 可再生产物必须重生成**（那次红在文档闸）
- `docs/solutions/workflow-patterns/zero-caller-helper-may-be-a-frozen-stub.md`
  ⇒ 同族：「看起来没人用」的东西**要么删要么说清**
