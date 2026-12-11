---
module: `TODOS.md`（延后工作台账）的**条目锚点**写法
date: 2026-12-11
problem_type: workflow_pattern
component: docs
severity: medium
symptoms:
  - "`TODO-100` 写「**下一轮** ce-code-review 的 scope **必须**包含这三项」⇒ ⇒ ⇒ **此后 5 轮 review 一轮都没包含** ⇒ ⇒ ⇒ 条目一直「开着」，但**永远不会被做**"
  - "台账闸 `check_todo_ledger.py` **exit 0** ⇒ ⇒ ⇒ 锚点失效**不报错**（条目仍合法地开着）"
  - "第 3 项写的是「该批 diff（14279 行）的其余部分」⇒ ⇒ ⇒ 那批 diff **早已被 12-02 / 12-06 / 12-08 的多提交改写** ⇒ ⇒ ⇒ 照原文做会**审错版本**"
root_cause: relative_anchor_has_no_expiry
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - docs
tags:
  - todo-ledger
  - stale-anchor
  - review-scope
  - batch-t1
---

# 台账里的「**相对锚点**」会静默失效 ⇒ ⇒ ⇒ 锚点必须落在**文件名**上

## 现象

`TODO-100`（登记于 2026-11-02）的触发条件写的是：

> **归属**：下一轮 ce-code-review 的 scope（**不是**「如果时间允许」，是 scope 的一部分）。
> **触发条件**：下一次跑 `ce-code-review` 时，在 scope 段显式列出这三项。

实测（2026-12-11 逐字核对 `docs/ce-code-review/` 的历史轮次）：
2026-11-02 之后**又跑了 5 轮** —— `20261109` / `20261111` / `20261112` / `20261117` /
`20261123-hermes` ⇒ ⇒ ⇒ **无一轮**把这三项列为 scope 强制项
⇒ ⇒ ⇒ 其中 `20261112` / `20261117` 两轮虽把相关文件纳进 diff scope，
但两轮的 `synthesized-findings.json` **零条**指向 `test_deliverable_issue` / `record_edits`
⇒ ⇒ ⇒ **「下一轮会覆盖」这个假设已被 5 轮证伪**。

⚠️ 而**台账闸不会红** —— C1–C9 断的是「表 vs 表」的自洽 + 「正文 vs 表」
⇒ ⇒ ⇒ 一条**合法开着**、只是**永远不会被做**的条目 ⇒ ⇒ ⇒ **完全逃过闸门**。

## ⚠️ 根因：相对锚点**没有到期机制**

「下一轮」「下次」「以后某批」这类措辞把责任挂在**一个没有名字的事件**上：

| 锚点形态 | 会不会漂 | 说明 |
|---|---|---|
| **相对轮次**（下一轮 review / 下一批） | ⚠️ **会** | 「下一轮」是**无限延后**的 ⇒ ⇒ ⇒ 每次都合法 ⇒ ⇒ ⇒ **永不触发** |
| **相对文件路径**（`tests/api/v1/test_deliverable_issue.py`） | ✅ **不会** | 文件名**不随批次漂移** ⇒ ⇒ ⇒ 任何时候都能定位 |
| **相对批次类型**（下一批**代码审查类**批次） | 🟡 **半会** | 比轮次稳，但仍依赖「有人记得把它写进 scope」 |

⚠️ 另外一类：**「某批 diff 的其余部分」**（本例第 3 项）
⇒ ⇒ ⇒ 那批 diff 的 `metadata.json` 记 `changed_lines = 12708`（**不是正文写的 14279**）
· `head_sha = 77e3293` ⇒ ⇒ ⇒ 且已被后续多提交改写
⇒ ⇒ ⇒ ⇒ **照原文做会审错版本** ⇒ ⇒ ⇒ **不能按字面执行**。

## ✅ 处置

① **可执行的部分只剩文件名级的第 1、2 项**
（`tests/api/v1/test_deliverable_issue.py` · `deliverables` / `record_edits` 两个 API）
⇒ ⇒ ⇒ 它们**不随批次漂移** ⇒ ⇒ ⇒ 可以单独深审；
② **把锚点从「相对轮次」改成「相对批次类型 / 文件名级」** ⇒ ⇒ ⇒ 本批登记 **`TODO-282`** 承接；
③ ⚠️ **不要把第 3 项复活**（它锚的是「一个已经不存在的 diff 的其余部分」）。

## ⚠️ 一条更一般的判据

> **台账条目里的任何「在 X 的时候做」都是相对锚点 ⇒ ⇒ ⇒ 换成「在 X 文件里做」。**
> ⇒ ⇒ ⇒ 如果连文件名都定不下来 ⇒ ⇒ ⇒ **那说明这条还没想清楚**
> ⇒ ⇒ ⇒ ⇒ 先把它拆成「能落到文件名的一条」。

**解法文档**：本文件 ·
**关联**：`TODO-100` · `TODO-282` · 批 T1
（`docs/superpowers/plans/2026-12-11-todo-cleanup-batch-t1.md`）
