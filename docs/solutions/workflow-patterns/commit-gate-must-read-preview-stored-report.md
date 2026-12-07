---
module: pcs-backend 的 `ImportService.commit_proii_stateful`（PRO/II 导入的入库闸）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "22 条 PRO/II 规则（PR-V01~V14 + PRX-V01~V08）在**预览响应**里看得见 BLOCK ⇒ ⇒ ⇒ 用户**无视预览直接 commit** ⇒ ⇒ ⇒ 规则的 BLOCK 语义形同虚设"
  - "想在 commit 阶段**重跑**规则 ⇒ ⇒ ⇒ 才发现 `.inp` / `.out` 是**上传的临时文件** ⇒ ⇒ ⇒ preview 之后**已删** ⇒ ⇒ ⇒ 拿不到原文"
  - "commit 与 preview **两道闸**很容易抢码 ⇒ ⇒ ⇒ 既有错误码（`SIM_IMPORT_INVALID_STATE`）被顶掉 ⇒ ⇒ ⇒ 契约被悄悄破坏"
root_cause: enforcement_stage_cannot_recompute_from_deleted_inputs
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - api_contract
tags:
  - guard
  - error-code
  - import
  - two-phase
---

# commit 阶段的闸 ⇒ ⇒ ⇒ 只能吃 **preview 时存下的那份报告**

## 现象

PRO/II 导入是**两阶段**的：

1. **preview** —— 上传 `.inp` + `.out` ⇒ 解析 ⇒ 跑 22 条规则 ⇒ 报告存进
   `sim_imports.conflict_report_json`；
2. **commit** —— 用户确认后落库。

批 C 只把规则接到了 **preview** ⇒ ⇒ ⇒ BLOCK 级冲突**看得见**但**拦不住**
⇒ ⇒ ⇒ 「规则说 BLOCK」与「系统照样入库」**长期并存** ⇒ ⇒ ⇒ 规则的严重度语义**空转**。

## ⚠️ 第一个坑：commit **不能**重跑规则

直觉是「commit 时再跑一遍规则」⇒ ⇒ ⇒ **做不到**：

- `.inp` / `.out` 是**上传的临时文件** ⇒ ⇒ ⇒ preview 结束后**已删**；
- ⇒ ⇒ ⇒ commit 阶段**拿不到原文** ⇒ ⇒ ⇒ 唯一可用的证据是
  **`sim_imports.conflict_report_json`**（preview 时算好的那一份）。

⇒ ⇒ ⇒ **闸读那份 JSON**，不是重跑规则。

⚠️ 由此推出两条必须写进实现的规则：

- **没有报告 ⇒ 不拦**（`conflict_report_json IS NULL`）⇒ ⇒ ⇒ 「没有证据」≠「有罪」
  ⇒ ⇒ ⇒ 否则老导入（解析失败退化的）**全部卡死**；
- **报告在入库后要能被追溯** ⇒ ⇒ ⇒ 它存在 `sim_imports` 行上（不是内存态）。

## ⚠️ 第二个坑：闸序 = 契约

commit 阶段的闸**不止一道**（404 不存在 / 409 状态不对 / 410 过期 / 422 本闸）
⇒ ⇒ ⇒ **既有错误码永远先赢** ⇒ ⇒ ⇒ 本闸**放在最后**：

```
404 不存在 → 409 SIM_IMPORT_INVALID_STATE → 410 SIM_IMPORT_EXPIRED → 422 本闸 → 落库
```

⇒ ⇒ ⇒ 与 `docs/solutions/workflow-patterns/new-guard-must-not-steal-existing-error-code.md`
同一条纪律（**新闸不许抢既有码**）—— 只不过这次抢码风险在**同一批闸之间**。

## 落地形状

```python
# ⚠️ **commit 拒 BLOCK**（用户裁决 D-5 · TODO-245 · 批 J）
blocks = (sim_import.conflict_report_json or {}).get("blocks") or []
if blocks:
    first = blocks[0] if isinstance(blocks[0], dict) else {}
    raise PcsError(
        code="SIM_PROII_IMPORT_BLOCKED",
        message=(...),
        status=422,
    )
```

⚠️ **错误码必须字面量** `raise PcsError(code="SIM_PROII_IMPORT_BLOCKED", ...)`
⇒ ⇒ ⇒ `meta_service._scan_error_codes()` 是 **AST 扫描** ⇒ ⇒ ⇒
用别名 / 工厂函数 / 变量拼码 ⇒ ⇒ ⇒ **静默漏注册** ⇒ ⇒ ⇒ 客户端查不到这个码。

## 通用形状（**换任何两阶段流程都适用**）

| 阶段 | 产物存在哪 | 闸读什么 |
|---|---|---|
| 第一阶段（重、可能失败、产物临时）| **落库**（`sim_imports.conflict_report_json`）| — |
| 第二阶段（轻、真正生效）| — | **第一阶段存下的那份**（不是重算）|

⇒ ⇒ ⇒ **凡是「预览 → 确认」两段式流程**，第二段的闸都只能吃第一段**存下**的证据
⇒ ⇒ ⇒ 因为第一段的输入**通常已经没了**。

## 自证

`tests/services/test_proii_commit_blocked.py`（5 例）：

- 拒 + **状态不变**（`committed_at is None`）⇒ ⇒ ⇒ 重试也进不去 ⇒ 证明真拦；
- **正向对照**（无 BLOCK ⇒ 照常落库）⇒ ⇒ ⇒ 闸不许过拦；
- **没有报告 ⇒ 不拦**（老导入不被卡死）；
- **闸序**（已 COMMITTED ⇒ 返 **409 原码**，不是 422）⇒ ⇒ ⇒ 既有码先赢。

## 残余

- 本闸**只覆盖 PRO/II**（Excel 路径不拦）⇒ ⇒ ⇒ 用户裁的是 PRO/II ⇒ 不外推；
- 报告本身是 **preview 时**算的 ⇒ ⇒ ⇒ 若规则**变了**（新增规则）⇒ ⇒ ⇒
  老报告不含新规则的结论 ⇒ ⇒ ⇒ commit 闸**看不到** ⇒ 登记为已知边界。
