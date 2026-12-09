---
module: pcs-backend 守卫矩阵（批 S2c 的 records/piping + change-impact 那部分）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: medium
symptoms:
  - "「零写入」断言（被拒后**种子行的全部列快照不变**）对**新建**型端点 ⇒ ⇒ ⇒ **恒真** ⇒ ⇒ ⇒ 假绿"
  - "守卫的判据在「**工作区**」上而不是记录上 ⇒ ⇒ ⇒ `workspace_id` 是**必填 query 参数** ⇒ ⇒ ⇒ 请求不带它就**到不了**守卫路径"
  - "守卫 404 的业务码与端点自己抛的 404 **逐字同形**（都是 `HTTP_404`，文案还被**故意**做成同形以防枚举）⇒ ⇒ ⇒ 码这一层分不出"
  - "整条断言**有牙** ≠ **每一层都在承重** ⇒ ⇒ ⇒ 「码」层 / 「query 参数」层 / 「零写入判据」层可以各自**恒真**而整条断言照样红"
root_cause: assertion_layer_is_vacuous_for_the_case_it_cannot_observe
resolution_type: test_only
related_components:
  - pcs-backend/tests/guard_matrix_common.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
  - pcs-backend/app/api/v1/records.py
  - pcs-backend/app/api/v1/change_impact.py
tags:
  - testing-issue
  - false-green
  - guard-matrix
  - zero-write
  - workspace-guard
  - mutation-proof
  - todo-128
  - batch-s2c
---

# 「零写入」快照法对**新建**型端点恒真 · 守卫可能在**工作区**上

> 批次：2026-12-09 · 批 S2c（TODO-128 的 record-scoped 第三部分）
> 计划：`/home/pangzy/.claude/plans/todo-119-tingly-flute.md`

---

## 一 · 「零写入」的快照法对**新建**型端点**恒真**

批 S2 立的「零写入」断言是：被拒的请求**不许**改动**种子行** ⇒ ⇒ ⇒ 断法 =
「行的**全部列快照**前后一致」⇒ ⇒ ⇒ 抓「**先写后鉴权**」（bug-2039 那种）。

⚠️ **但这只对「改现有行」的端点成立**。**新建**型端点（`POST /records/piping`）
被拒时**不会**改种子行 ⇒ ⇒ ⇒ 快照**前后一样** ⇒ ⇒ ⇒ 断言**恒绿**
⇒ ⇒ ⇒ 也就是说：**哪怕守卫完全没生效、请求其实写进去了，这条断言也不红**。

⇒ ⇒ ⇒ 修法：**新建型端点改断**该表的**行数**：

```python
before_count = await _row_count(db, spec.model)   # 建表行数
resp = await _send_with_role_probe(strict_client, spec, pk, seeded)
assert resp.status_code == 404
after_count = await _row_count(db, spec.model)
assert after_count == before_count, "被拒却**新建了行** ⇒ ⇒ ⇒ 守卫在**写之后**"
```

⚠️ **证它非恒真的变异**：给调用者授权（让它**真的写进去**）+ 跳过 404 断言
⇒ ⇒ ⇒ 行数必须涨（本批实测 **1 → 2**）⇒ ⇒ ⇒ 否则「行数」这一层也是恒真的。

---

## 二 · 守卫的判据可能在「**工作区**」上

`records/piping` 族的守卫**不是**「记录属于哪个项目」
⇒ ⇒ ⇒ 而是 `require_workspace_access_or_404(session, workspace=ws, …)`
⇒ ⇒ ⇒ 项目 = **反查 `projects.workspace_id`** 得到的那个
⇒ ⇒ ⇒ 授权**对工作区**，记录只是被工作区**圈定**。

⇒ ⇒ ⇒ 守卫 404 的码 = `WORKSPACE_NOT_FOUND`（**与**「记录不存在」的 `HTTP_404` **不同**）
⇒ ⇒ ⇒ 码这一层**能分辨** ⇒ ⇒ ⇒ 断言可以断到码。

⚠️ **但 `workspace_id` 是必填的 query 参数**（`?workspace_id=…`）
⇒ ⇒ ⇒ 请求**不带**它 ⇒ ⇒ ⇒ 请求**根本到不了**守卫路径（框架层就拒了）
⇒ ⇒ ⇒ 矩阵的 URL 构造器必须支持「**query 参数取自种子**」：

```python
def build_url(spec, pk, seeded):
    ...
    query = dict(spec.query)
    for name in spec.query_from_seed:
        query[name] = str(seeded[name])       # ← 缺种子值 ⇒ 直接 KeyError（别静默跳过）
    ...
```

⚠️ **证它在承重的变异**：去掉 `query_from_seed` ⇒ ⇒ ⇒ 负向断言**全红**（本批 6 条）
⇒ ⇒ ⇒ 证明 query 参数**真在守卫路径上**（不是摆设）。

---

## 三 · 守卫码与业务码**逐字同形**时 ⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**

`change-impact` 族：守卫 `check_record_access_or_404(…, not_found_message=…)`
与端点自己抛的 `HTTPException(404, "X not found")` ⇒ ⇒ ⇒ **同一个码 `HTTP_404`**
⇒ ⇒ ⇒ 而文案还被**故意**做成逐字同形（TODO-187b，**防枚举 UUID**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **码与文案都分不出** ⇒ ⇒ ⇒ ⇒ 只剩「**记录真的存在**」这一条
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **与「守卫 404 的业务码能分辨」那条互补**：
**码能分辨就用码**（`records/piping`）· **分不出就靠种子**（`change-impact`）
⇒ ⇒ ⇒ 两族各写各的断言 ⇒ ⇒ ⇒ **别把一族的口径套到另一族上**。

---

## 四 · 「整条断言有牙」≠「**每一层都在承重**」

前几批的变异只证「整条断言会红」⇒ ⇒ ⇒ **证不出**某一层是不是**恒真**
（恒真的层照样让整条断言红）⇒ ⇒ ⇒ 本批补了**逐层**的变异：

| 层 | 变异 | 实测 |
|---|---|---|
| 「码」这一层 | 把 piping 族的 `guard_code` 改成 `HTTP_404` | 负向 **6 红** ⇒ ⇒ ⇒ 码这一层**在承重** |
| 「query 参数」这一层 | 去掉 `query_from_seed` | 负向 **6 红** ⇒ ⇒ ⇒ query **在承重** |
| 「零写入（行数）」这一层 | 让新建端点**真的写进去** | **1 红**（行数 1 → 2）⇒ ⇒ ⇒ 非恒真 |

⇒ ⇒ ⇒ **教训**：矩阵类断言**分层**写 ⇒ ⇒ ⇒ 变异也要**分层**打
⇒ ⇒ ⇒ 否则「三层里只有一层承重」也会被当成「三层都在承重」。

---

## 五 · 顺带记两条

- **`urllib.parse.urlencode`**：query 参数里带**中文 / 特殊字符**时手拼 `?a=b&c=d` 会踩坑
  ⇒ ⇒ ⇒ 用 `urlencode`（本批 `workspace_id` 是 UUID ⇒ 暂无影响 ⇒ 但别学手拼）。
- **ruff `F402`**：`from dataclasses import field` 之后**又**写 `for field, … in …`
  ⇒ ⇒ ⇒ ruff 报「遮蔽导入」⇒ ⇒ ⇒ 循环变量改名（`body_field`）。
  ⚠️ ruff 的闸门范围是 `uv run ruff check app tests` ⇒ ⇒ ⇒ `tests/` **在**范围内
  ⇒ ⇒ ⇒ 共享件里的循环变量名会**被闸门拦**。
