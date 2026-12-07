---
module: pcs-backend 的 `DeliverableService.issue`（签发新版本的前置闸）
date: 2026-12-07
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "已 **APPROVED** 的交付物被 `issue()` **降回 PENDING** ⇒ ⇒ ⇒ 单说「签署中」· 记录早已被关成 `CHECKED` ⇒ ⇒ ⇒ **单与记录对不上**"
  - "换 `version_purpose`（`ISSUED_FOR_CONSTRUCTION` → `AS_BUILT`）就能**绕过幂等闸** ⇒ ⇒ ⇒ 闸的判据是「有没有**同目的**的版本」"
  - "**不是竞态** ⇒ ⇒ ⇒ 批 E 加的 D 锁让「交错」消失了，但**挡不住单请求内的次序错误**"
  - "修的时候很容易顺手把闸放到**幂等探针之前** ⇒ ⇒ ⇒ 既有错误码被抢 ⇒ ⇒ ⇒ **契约被悄悄破坏**"
root_cause: guard_placement_can_steal_an_existing_error_code
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - api_contract
tags:
  - guard
  - error-code
  - contract-preservation
  - idempotency
  - state-machine
  - todo-252
---

# 新加的前置闸 ⇒ ⇒ ⇒ **不许抢**既有错误码 ⇒ ⇒ ⇒ 位置决定契约

## 1. 现象

`issue()`（签发新版本）的形状是「**幂等探针 → 写版本行**」。
幂等探针只问「有没有**同 `version_purpose`** 的版本」⇒ ⇒ ⇒ 换一个**版本目的**
⇒ ⇒ ⇒ 探针**不命中** ⇒ ⇒ ⇒ 而 `create_version_row` **无条件**把
`sign_status` 写成 `PENDING` ⇒ ⇒ ⇒ **已批准的交付物被降回「签署中」**。

⇒ ⇒ ⇒ 而它的绑定记录早已被 `close_on_approved` 关成 `CHECKED`
⇒ ⇒ ⇒ **单说「在签」· 记录说「已生效」** ⇒ ⇒ ⇒ 单与记录对不上。

⚠️ **这不是竞态** ⇒ ⇒ ⇒ 批 E（TODO-249）给 `issue` 加了 **D 行锁**，
让两个并发 `issue` 不再交错 ⇒ ⇒ ⇒ 但**次序错误**（先判后写 · 判据不足）
**行锁消不掉** ⇒ ⇒ ⇒ 只能靠**闸**。

## 2. 修法：闸 + **位置**

```python
# ① 幂等探针（原样保留）⇒ 同目的重复请求仍走老路
if duplicated is not None and deliverable.sign_status != DeliverableSignStatus.DRAFT:
    raise PcsError(code="DELIVERABLE_ALREADY_ISSUED", ..., status=409)

# ② 状态闸（TODO-252）—— **在探针之后**
if deliverable.sign_status in (DeliverableSignStatus.APPROVED,
                                DeliverableSignStatus.OBSOLETE):
    raise PcsError(code="DELIVERABLE_NOT_REISSUABLE", ..., status=409)
```

### ⚠️ **位置就是契约**

| 闸的位置 | 同目的重复请求返回 | 结论 |
|---|---|---|
| **探针之前** | `DELIVERABLE_NOT_REISSUABLE`（**新码**）| ❌ **抢了既有码** ⇒ 既有前端按 `DELIVERABLE_ALREADY_ISSUED` 分支 ⇒ **契约被破坏** |
| **探针之后** | `DELIVERABLE_ALREADY_ISSUED`（**原码**）| ✅ **契约零变化** |

⇒ ⇒ ⇒ **规则**：加前置闸之前先问「**同参数重复请求现在返什么码**」
⇒ ⇒ ⇒ 新闸**不许抢**那个码 ⇒ ⇒ ⇒ 放在探针**之后**。

### ⚠️ **闸只拦终态**

`DRAFT` / `PENDING` **仍放行** ⇒ ⇒ ⇒ 「不同版本目的 = 不同版本 ⇒ rev 递增」是
**既定语义**（`test_second_purpose_gets_rev_two` 钉着）⇒ ⇒ ⇒ 在签署中再签发
**另一个目的**是合法的 ⇒ ⇒ ⇒ 只挡 `APPROVED` / `OBSOLETE`。

⇒ ⇒ ⇒ **闸不许过拦** ⇒ ⇒ ⇒ 必须有**正向对照**用例（`DRAFT` 能签 ·
`PENDING` 能换目的签 · 退回 `DRAFT` 后能再签）。

## 3. 守卫（`tests/services/test_deliverable_reissue_state_gate.py` · 8 例）

| 判据 | 用例 |
|---|---|
| **鉴别力** | 终态 + **换 purpose**（幂等闸**不命中**）⇒ 只有状态闸能拦住 |
| **不留痕** | 拒绝后：无版本行 · `sign_status` 不变 · `current_rev` 仍 `"0"` |
| **闸在探针之后** | 同 purpose 仍返**原码** `DELIVERABLE_ALREADY_ISSUED` |
| **不过拦** | `DRAFT` / `PENDING` / 退回 `DRAFT` 三条正向对照 |

⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ **4 例红** · 闸挪到探针**之前** ⇒ 「原码」例红。

## 4. 泛化

1. **前置闸不是「加一条判断」** ⇒ ⇒ ⇒ 是**契约事件**（多一个码 = 多一份契约）；
2. **先量旧行为**（「同参数重复请求现在返什么码」）⇒ ⇒ ⇒ 再决定闸插在哪；
3. **闸只拦该拦的** ⇒ ⇒ ⇒ 终态拦 · 中间态放行 ⇒ ⇒ ⇒ 配正向对照用例；
4. ⚠️ **闸后可能留下能力缺口**（本例：「已批准后要重发一版」被挡在门外
   ⇒ ⇒ ⇒ 需先**重开绑定记录**⇒ ⇒ ⇒ 机制不存在 ⇒ ⇒ ⇒ 登记 TODO）
   ⇒ ⇒ ⇒ **闸不是万能的**：它把一条「不该发生」的路径关掉时，
   **要顺带确认「该发生的路径」还在**。
