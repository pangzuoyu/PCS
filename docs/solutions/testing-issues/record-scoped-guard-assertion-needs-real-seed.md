---
module: pcs-backend 守卫矩阵（批 S2 的 record-scoped 那一半）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "record-scoped 端点（项目从**记录**反查）的「无权 ⇒ 404」断言 ⇒ ⇒ ⇒ **恒真** ⇒ ⇒ ⇒ 测了等于没测"
  - "守卫抛的 404 与端点自己抛的「记录不存在」404 **逐字同形** ⇒ ⇒ ⇒ 只看状态码**分不出**「被守卫拒绝」与「记录不存在」"
  - "两份测试文件（S1 矩阵 ↔ S2 矩阵）互相 import ⇒ ⇒ ⇒ **import 环** ⇒ ⇒ ⇒ pytest 收集顺序决定谁先拿到**半成品**模块 ⇒ ⇒ ⇒ **偶发失败**"
  - "「零写入」断言被**时区**误报（SQLite 存 naive UTC，内存里是 tz-aware）"
  - "棘轮基线 `≤ 80` 被上一批报告当成**实测值**写进了规模表 ⇒ ⇒ ⇒ 实际是 **79**（另一侧 **106** 而不是 105）"
root_cause: assertion_cannot_distinguish_guard_denial_from_missing_record
resolution_type: test_only
related_components:
  - pcs-backend/tests/guard_matrix_common.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
  - pcs-backend/tests/api/v1/test_guard_matrix_strict.py
tags:
  - false-green
  - record-scoped
  - orm-seed
  - zero-write
  - import-cycle
  - TODO-128
  - batch-s2
---

# 记录级守卫的「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ 必须造 ORM 种子 + 加**零写入**

> 批次：2026-12-09 · 批 S2（TODO-128 的另一半 · 第一部分）
> 计划：`/home/pangzy/.claude/plans/todo-119-tingly-flute.md`

---

## 一 · 根因：**逐字同形**让状态码失去分辨力

授权闸的设计要求「无权」与「不存在」抛**同一句话**（防枚举 UUID）：

```python
# app/api/v1/records_actions.py::load_record
if record is None:
    raise PcsError(code="RECORD_NOT_FOUND", message=f"{module} 记录 {record_id} 不存在", status=404)
await check_record_access_or_404(
    db, user_id=actor.user_id, record=record, actor_roles=actor.roles,
    not_found_code="RECORD_NOT_FOUND",                 # ← **同一个 code**
    not_found_message=f"{module} 记录 {record_id} 不存在",  # ← **同一句话**
)
```

⇒ ⇒ ⇒ 对 **request-pid** 端点（项目号在请求里）没问题：请求带的项目号与记录无关
⇒ ⇒ ⇒ 404 只能来自守卫。

⇒ ⇒ ⇒ 对 **record-scoped** 端点（项目从**记录**反查）就是**恒真**：
「记录不存在」也返回 404 ⇒ ⇒ ⇒ **断言分不出两种 404** ⇒ ⇒ ⇒ 断言**证明不了任何事**
（bug-2198）。

---

## 二 · 修法：让**记录真的存在**

⇒ ⇒ ⇒ 种子必须是**真的一行**（ORM 直造）⇒ ⇒ ⇒ 无权 ⇒ 404
⇒ ⇒ ⇒ 此时 404 **只能**来自守卫（记录明明在库里）⇒ ⇒ ⇒ 断言**才有牙**。

```python
project_id = uuid.uuid4()
workspace_id = uuid.uuid4()
await seed_project_workspace(db, project_id, workspace_id, owner=uuid.uuid4())
record = spec.model(**spec.fields, project_id=project_id, workspace_id=workspace_id)
db.add(record)
await db.flush()
```

⚠️ **项目与工作区都是新建的** ⇒ ⇒ ⇒ 调用者对它**没有**任何授权
⇒ ⇒ ⇒ 「无权 ⇒ 404」的 404 **只能**来自守卫。

---

## 三 · 再加一条：**零写入**

被拒的请求**不许留下任何写痕迹** ⇒ ⇒ ⇒ 否则「**先写后鉴权**」的缺陷
（bug-2039：软删前不鉴权）**抓不到** ⇒ ⇒ ⇒ 只看状态码**看不出**区别：

```python
before = _snapshot(record)          # 行的全部列
resp = await _send_with_role_probe(strict_client, spec, pk)
assert resp.status_code == 404
if spec.method in ("PATCH", "DELETE", "POST"):
    await db_session.refresh(record)
    assert _snapshot(record) == before, "被拒却改了记录 ⇒ ⇒ ⇒ 守卫在**写之后**"
```

⚠️ 快照取**行的全部列**，用 `record.__mapper__.columns.keys()`（**属性名**）
⇒ ⇒ ⇒ 不是 `__table__.columns`（**列名**）—— 有的列名是 Python 关键字
⇒ ⇒ ⇒ 属性名带下划线（`pass` ⇒ `pass_`）⇒ ⇒ ⇒ 用列名会 `AttributeError`。

⚠️ **快照前必须 `await db_session.refresh(record)`**：SQLite 存的是 **naive UTC**
⇒ ⇒ ⇒ 内存里刚插进去的 tz-aware 值与读回来的值**不等**
⇒ ⇒ ⇒ 不 refresh ⇒ ⇒ ⇒ 「零写入」被**时区**误报（假红）。

⚠️ 有些表**没有** `tag_number` 这类列（`CostEstResult`）⇒ ⇒ ⇒ 变异自证时
「模拟写入」的那几条**不会红**（属性名不存在 ⇒ 根本没写进库）⇒ ⇒ ⇒
**别把「没红」当成「断言没生效」**。

---

## 四 · 两份矩阵文件 ⇒ ⇒ ⇒ **别互相 import**

S1 的矩阵要引用「S2 **已覆盖**的端点」，S2 的矩阵要引用「S1 算出的**剩余**端点」
⇒ ⇒ ⇒ 两边都 import 对方 ⇒ ⇒ ⇒ **import 环** ⇒ ⇒ ⇒ pytest 的收集顺序决定谁先拿到
**半成品**模块 ⇒ ⇒ ⇒ **偶发失败**（且难查）。

⇒ ⇒ ⇒ **共用的数据**放**第三个模块**（本仓：`tests/guard_matrix_common.py`）
⇒ ⇒ ⇒ 两边都只 import 这**一个方向**。

⚠️ `tests/api/` 与 `tests/api/v1/` **没有** `__init__.py`
⇒ ⇒ ⇒ **不能** import `tests.api.v1.*` ⇒ ⇒ ⇒ 共用件只能放 `tests/` 根下。

---

## 五 · 顺带记两条

- **「棘轮上限」≠「实测值」**：上一批报告写「S1 105 + S2 80 = 185」⇒ ⇒ ⇒ 实际是
  **106 + 79 = 185** ⇒ ⇒ ⇒ 那两个数是**棘轮基线的上限**（`≤ 80`）被当成了实测值
  ⇒ ⇒ ⇒ 引用规模时**重新量**（本仓反复出现：台账 129 → 实测 185 · 台账 9 例 → 7 个函数）。
- **生产侧的等价变异会被安全分类器拦**（把端点改成「先写后鉴权」）⇒ ⇒ ⇒ 改用
  **等价的测试侧观察点**（被拒之后让行变一下）⇒ ⇒ ⇒ 同样证明断言**有牙齿**
  ⇒ ⇒ ⇒ 且**不把 fail-open 留在工作树里**。
