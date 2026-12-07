---
module: pcs-backend 的加锁读（`app/db/locking.py`）
date: 2026-12-06
problem_type: database_issue
component: database
severity: high
symptoms:
  - "「加锁读」在 4 处各写各的 ⇒ ⇒ ⇒ 其中 **2 处漏了** `populate_existing=True` ⇒ ⇒ ⇒ **没有任何东西会红**"
  - "漏掉的那两处**今天无害**（没人预读过那两行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读**"
  - "「删掉 `populate_existing`」在测试套件里**完全不可见** ⇒ ⇒ ⇒ SQLite 把 `FOR UPDATE` 编译掉 ⇒ ⇒ ⇒ 行为看着正常"
  - "同类形状的**真后果**已经发生过：bug-2122（并发两次提交都成功 · 行锁形同虚设）· bug-2265（后签者把先签者的签名条目抹掉）"
root_cause: hand_rolled_lock_statements_diverge
resolution_type: refactor
framework_version: SQLAlchemy 2.0.52 / PostgreSQL 18.6 / SQLite (test)
related_components:
  - data_model
  - testing_framework
tags:
  - row-lock
  - for-update
  - populate-existing
  - identity-map
  - stale-read
  - false-green
  - 棘轮
---

# 行锁必须**连同** `populate_existing` 一起写 ⇒ ⇒ ⇒ 靠**结构**保证，不靠人记住

## 1. 现象

仓里**站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122）：

> **凡是用 `with_for_update()` 的 select，都必须加
> `.execution_options(populate_existing=True)`**
> —— 加锁读的**目的**就是读「锁住的那一行」⇒ 那行**永远赢**。

⇒ ⇒ ⇒ **这条铁律过去全靠人记住** ⇒ ⇒ ⇒ 实测（TODO-119 收口）**4 处**加锁读里
**有 2 处漏了**：

| 站点 | 锁的行 | 当时有没有 `populate_existing` |
|---|---|---|
| `app/services/stream_service.py::build_stream_for_update_stmt` | `Stream`（单 PK） | ✅ |
| `app/api/v1/records_actions.py::_locked_select` | 记录型表的当前行 | ✅ |
| `app/services/deliverable_service.py::sign_step` | `DeliverableVersion` | ❌ |
| `app/services/numbering_service.py::next_value` / `reset` | `DocNoSequence` | ❌ |

⇒ ⇒ ⇒ **漏的那两处今天无害** ⇒ ⇒ ⇒ **但离 C-1 只差一次预读**
⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是「行锁形同虚设 ⇒ 并发两次都成功」。

## 2. 为什么「删掉它」在测试里**完全不可见**

**两个原因叠在一起**：

1. **SQLite 把 `FOR UPDATE` 编译掉** ⇒ ⇒ ⇒ 单测里**压根没有锁**
   ⇒ ⇒ ⇒ 删掉锁 / 删掉 `populate_existing`，**行为看着正常**；
2. **`populate_existing` 的作用点在 identity map** ⇒ ⇒ ⇒ 它**与方言无关**
   ⇒ ⇒ ⇒ ⇒ 所以它**能**在默认车道测 —— 但**必须**有人想到去测。

⇒ ⇒ ⇒ ⇒ 「删掉 `populate_existing`」这个变异，在只有「方言级 SQL 断言」的套件里
**零红** ⇒ ⇒ ⇒ ⇒ 那条铁律实际上**没有任何保护**。

⇒ ⇒ ⇒ ⇒ **这不是「有人写错了」，是「写对了也没有护栏」**。

## 3. 修法（三件一起，缺一件都不成立）

### ① 共用核心：两个子句**绑死**

```python
# app/db/locking.py
def apply_row_lock(stmt: Select[Any]) -> Select[Any]:
    assert isinstance(stmt, Select), ...
    return stmt.with_for_update().execution_options(populate_existing=True)
```

⚠️ **不提供**「只加锁不 populate」的开关 ⇒ ⇒ ⇒ 那等于把闸门留了个口子。
⚠️ **零 `app.*` import** ⇒ ⇒ ⇒ 不新增任何分层边（`app/db` 不在
`test_imports.py` 的 `LAYERS` 里 ⇒ ⇒ ⇒ 但它也不该成为「可以随便 import 一切」
的理由）。

### ② 各站点**保留自己的查询形状**

⚠️ **只统一「锁」那一层**（用户 2026-12-06 裁决）⇒ ⇒ ⇒ 核心是**语句级**
（进语句 / 出语句）⇒ ⇒ ⇒ **不是**「锁一行并返回」那种会把预读藏起来的封装
⇒ ⇒ ⇒ 访问检查（项目守卫 / 归属校验）仍然**早于**加锁
（`.wolf/cerebrum.md:435`）。

⇒ ⇒ ⇒ 「单 PK / mapper 派生 PK / 复合 WHERE」的差异在**条件**，不在**锁机制**
⇒ ⇒ ⇒ ⇒ 抽到核心里的是**机制**，条件留给站点。

### ③ ⚠️ **棘轮**（最关键的一条）

`tests/architecture/test_no_hand_rolled_for_update.py` ⇒ ⇒ ⇒ AST 扫 `app/`：

- 规则 1：任何 `ast.Attribute(attr="with_for_update")`（**即使未调用**）
  只许出现在 `app/db/locking.py`；
- 规则 2：`text(...)` / `exec_driver_sql(...)` 的**字符串常量**含 `FOR UPDATE`
  ⇒ ⇒ ⇒ 违规（裸 SQL 绕过规则 1 ⇒ ⇒ ⇒ 而它**同样**要 `populate_existing`
  ⇒ ⇒ ⇒ SQLAlchemy 的 `text()` 没有 `with_for_update()` 可用）；
- ⚠️ **不扫全部字符串常量** ⇒ ⇒ ⇒ 仓里现有 **24 处** docstring 提到
  `SELECT ... FOR UPDATE`（**讲解**用的）⇒ ⇒ ⇒ 全扫 = 误伤满仓。

⇒ ⇒ ⇒ **铁律由「结构」保证，不靠人记住** ⇒ ⇒ ⇒ 下一个加锁读的人**只能**
走核心 ⇒ ⇒ ⇒ ⇒ 不可能漏掉 `populate_existing`。

## 4. 守卫（24 例 · **三类缺一不可**）

1. **机制**（方言级）：用 **PG 方言**编译**生产 builder** ⇒ SQL 含 `FOR UPDATE`
   ⇒ ⇒ ⇒ ⚠️ 必须打**生产语句**（`.wolf/cerebrum.md:1016`）⇒ ⇒ ⇒
   内联在执行函数里的 select 只能让测试**照抄**一份 ⇒ ⇒ ⇒ 删掉锁照样绿；
2. **`populate_existing`**：**单独**断言（⇒ 删掉它必然红）；
3. **接线 + 行为**：
   - 接线 = spy **消费方模块自己的**绑定名
     （⚠️ **不**许 spy `app.db.locking.apply_row_lock` —— 各模块是
     `from … import` ⇒ ⇒ ⇒ spy 源模块是 no-op ⇒ ⇒ ⇒ **恒绿** ⇒ 假闸门 · bug-2131）；
   - 行为 = 「同 session 预读 + 另一个事务改库 ⇒ 加锁读必须看到**新值**」
     ⇒ ⇒ ⇒ **不需要真并发**（成因是 identity map，与方言无关）
     ⇒ ⇒ ⇒ ⇒ **默认车道就能跑**。

## 5. 变异验证（6 处 · 实测全红）

| 变异 | 红了几个 |
|---|---|
| 核心里去掉 `populate_existing` | **8**（含两条**行为**守卫）|
| 核心里去掉 `with_for_update` | **8** |
| 站点 3（`sign_step`）绕过核心 | **3** |
| 站点 4（`numbering`）绕过核心 | **4** |
| 在 `app/` 手写一条 `with_for_update()` | **1**（棘轮）|
| 站点 2 去掉 `populate_existing` | **2** |

## 6. 泛化（下次遇到同类「必须成对出现」的写法）

1. **先量**：这类铁律的**实际违规率**是多少 ⇒ ⇒ ⇒（本例：**4 处里 2 处**）
   ⇒ ⇒ ⇒ 「写对了」不等于「有护栏」；
2. **把「必须成对」绑成**一个**不可拆的接口** ⇒ ⇒ ⇒ 而不是写成两条注释；
3. **加棘轮**：让「绕过」在**编译/静态检查期**就红 ⇒ ⇒ ⇒ 而不是靠 code review；
4. **行为守卫要能跑在便宜的车道上** ⇒ ⇒ ⇒ 找一条**不依赖真并发**的复现路径
   （本例：identity map ⇒ SQLite 就能测）。

## 7. 补充（2026-12-07 · 批 H · TODO-253）

本文写的是「**加锁读**忘了 `populate_existing`」。批 H 撞上的是**同一个坑的另一半**：

> **`db.get(model, pk)` 也会返回陈旧副本** ⇒ ⇒ ⇒ identity map 里**有**实例
> ⇒ ⇒ ⇒ **返回那份副本、从不发 SQL** ⇒ ⇒ ⇒ 「读这行的状态决定要不要写」
> ⇒ ⇒ ⇒ 读的是**加锁前**的值 ⇒ ⇒ ⇒ 并发下**复活一条已作废的记录**。

⇒ ⇒ ⇒ **判法**：`db.get` + 「读这行的状态决定要不要写」⇒ ⇒ ⇒ **多半是陈旧读**
⇒ ⇒ ⇒ 换成 `select + with_for_update + populate_existing`。

⚠️ **只加锁不重判 = 白锁** ⇒ ⇒ ⇒ `populate_existing` 是**独立**的一步
⇒ ⇒ ⇒ 两者都要**变异自证**。

⇒ ⇒ ⇒ **批 H 的第二个新增点**：**逐条加锁多行 ⇒ ⇒ ⇒ 必须全局定序**
⇒ ⇒ ⇒ 否则两条变更单绑同一批记录而顺序不同 ⇒ ⇒ ⇒ **死锁**
⇒ ⇒ ⇒ 详见 `multi-row-lock-must-be-globally-ordered.md`
（并含「新增的锁边必须证明被锁的行是**叶子**」这条 ADR-0053 的义务）。
