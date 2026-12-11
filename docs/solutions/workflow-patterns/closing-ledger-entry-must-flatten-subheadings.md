---
module: `scripts/slim_todos.py`（TODO 台账的归档脚本）· `TODOS.md`
date: 2026-12-11
problem_type: workflow_pattern
component: docs
severity: high
symptoms:
  - "闭掉 `TODO-196` 后，`TODOS.md` 里仍留下 **155 行**正文（核完记录 + 8 条裁决小节）⇒ ⇒ ⇒ **正文里还有内容，但台账说这条已闭**"
  - "`scripts/check_todo_ledger.py` **exit 0** ⇒ ⇒ ⇒ 闸门**不红** ⇒ ⇒ ⇒ 孤儿正文**静默长期化**"
  - "归档文件 `docs/archives/TODOS-closed.md` 里**找不到**那 151 行 ⇒ ⇒ ⇒ 「已闭 ⇒ 正文搬进归档」这条**不变量破了**"
root_cause: extent_stops_at_same_or_higher_level_heading_only
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - docs
  - tooling
tags:
  - todo-ledger
  - slim-todos
  - orphan-section
  - batch-t1
---

# 闭台账条目前 ⇒ ⇒ ⇒ 必须先把它的**子标题压平**

## 现象

批 T1 闭 `TODO-196`（DMC 专用组分的 CAS 号待签字）。
按台账的常规做法：往 `TODOS.md` 的「已关闭」索引表加一行 ⇒ 跑 `scripts/slim_todos.py --write`
⇒ ⇒ ⇒ **预期**那条的正文整段搬进 `docs/archives/TODOS-closed.md`。

实测：**只搬走了 1 行标题** ⇒ ⇒ ⇒ `TODOS.md` 里**留下 155 行孤儿正文**
⇒ ⇒ ⇒ 而 `scripts/check_todo_ledger.py` **exit 0** ⇒ ⇒ ⇒ **闸门没拦住**。

## ⚠️ 根因：`extent()` 只认**同级或更高级**的标题

`scripts/slim_todos.py` 收集条目正文时，**下一条边界 = 下一个 `##` 或更高级的标题**
⇒ ⇒ ⇒ `###` 级的小节**算本条正文**（这是对的）⇒ ⇒ ⇒
但 **`##` / `#` 级的小节 = 边界** ⇒ ⇒ ⇒ **它们把本条正文拦腰截断**。

而 `TODO-196` 的正文里恰好挂着 **10 个 `##` / `#` 级小节**
（核完记录 + 2026-11-24 逐条裁决 8 条）⇒ ⇒ ⇒ 于是：

```
## TODO-196: …            ← 标题
### ✅ 2026-11-23 · …       ← 属于本条
## 核完记录                 ← ★ 边界！本条正文到此为止
（下面 150 行全在「兄弟块」里）
```

⇒ ⇒ ⇒ 那 150 行**编号不领头** ⇒ ⇒ ⇒ 台账的 C5 / C6（断的是「正文里真开着的条目」）
**看不见它们** ⇒ ⇒ ⇒ 它们既不算「开着的」，也不在归档里 ⇒ ⇒ ⇒ **两头不靠**。

## ✅ 处置：**先压平子标题，再归档**

**顺序不能反**（反了就只能手工补 155 行 ⇒ ⇒ ⇒ 且闸门仍然绿）：

1. 先把该条正文里的 `##` / `#` 级小节**逐个降级为 `###`**（本例：`1321–1470` 区间的 **10 个**）；
2. 再跑 `slim_todos.py --write` ⇒ ⇒ ⇒ **整段 151 行**被搬走；
3. 再跑 `check_todo_ledger.py` ⇒ ⇒ ⇒ exit 0。

⚠️ **降级后必须验 C8**（归档正文里的编号 ⇒ 全在 closed 表里）：
本例归档正文的 `ARCH_ID_RE` **只命中 `TODO-196` 本身** ⇒ ⇒ ⇒ **安全**
⇒ ⇒ ⇒ 若命中了别的编号 ⇒ ⇒ ⇒ 说明小节里混进了**兄弟条目的正文** ⇒ ⇒ ⇒ 那些内容**不能搬**。

## ⚠️ 一条更一般的判据

> **台账正文里挂在某条下面的内容，只有 `###` 级小节才「跟着那条走」。**
> ⇒ ⇒ ⇒ 任何 `##` / `#` 级小节都会把内容**切成孤儿**。
> ⇒ ⇒ ⇒ 想让内容**跟着某条走**，就把它写成 `###`；
> ⇒ ⇒ ⇒ 想让它**独立成块**，就给它一个**自己的编号**（那它就是另一条 ⇒ ⇒ ⇒ 必须进 open 表）。

⚠️ **为什么闸门没红**：`check_todo_ledger.py` 的 9 条规则（C1–C9）里
**没有一条**能发现「有内容但既不在 open 表、也不在归档里」
⇒ ⇒ ⇒ 这类漂移**只能靠「闭条时人工看一眼归档长度」发现**
⇒ ⇒ ⇒ 所以**闭条后要核对归档正文行数**（本例：091 = 35 行 · 196 = 151 行）。

**解法文档**：本文件 ·
**关联**：批 T1（`docs/superpowers/plans/2026-12-11-todo-cleanup-batch-t1.md`）
