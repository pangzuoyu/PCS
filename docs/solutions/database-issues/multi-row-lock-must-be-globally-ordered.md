---
module: pcs-backend 的 `ChangeNoticeService.close_on_approved`（关记录）
date: 2026-12-07
problem_type: database_issue
component: backend
severity: high
symptoms:
  - "「记录还在不在 `CHANGED`」这个闸读的是**陈旧行** ⇒ ⇒ ⇒ 并发下另一个事务已把记录作废（`OBSOLETE`）⇒ ⇒ ⇒ 本处仍按旧值判 ⇒ ⇒ ⇒ **无条件写 `CHECKED`** ⇒ ⇒ ⇒ **复活一条已作废的记录**"
  - "读法是 `db.get(model, id)` ⇒ ⇒ ⇒ 命中 identity map 里**已有实例** ⇒ ⇒ ⇒ **返回那份旧副本、从不重查**"
  - "**不是竞态** ⇒ ⇒ ⇒ 是「读到了陈旧副本」⇒ ⇒ ⇒ **行锁消不掉** ⇒ ⇒ ⇒ 必须 `populate_existing=True`"
  - "逐条加锁 N 条记录 ⇒ ⇒ ⇒ 两条变更单绑同一批记录而**顺序不同** ⇒ ⇒ ⇒ 各持一半锁 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**"
root_cause: stale_read_from_identity_map_plus_undetermined_multi_row_lock_order
resolution_type: refactor
framework_version: SQLAlchemy 2.0.52 / PostgreSQL 18.6 / SQLite (test)
related_components:
  - data_model
  - testing_framework
tags:
  - row-lock
  - identity-map
  - stale-read
  - lock-order
  - deadlock
  - false-green
  - todo-253
  - adr-0053
---

# 读业务状态做闸 ⇒ ⇒ ⇒ 必须**持锁重读**；逐条加锁 ⇒ ⇒ ⇒ 必须**全局定序**

## 1. 现象（TODO-253 · bug-2299）

`close_on_approved`（变更单签完 ⇒ 关记录）里有一条闸：「这条记录还在不在
`CHANGED`？在 ⇒ 才关成 `CHECKED`」。读法是 `db.get(model, binding.record_id)`。

⚠️ **`db.get` 的语义**：identity map 里**有**这个实例 ⇒ ⇒ ⇒ **返回那份副本、
从不发 SQL** ⇒ ⇒ ⇒ 一旦本 session 里**预读过**（任何一次读）⇒ ⇒ ⇒
之后**永远**拿到**加锁前**的值。

⇒ ⇒ ⇒ 并发下另一个事务已把记录作废（`OBSOLETE`）⇒ ⇒ ⇒ 本处仍按旧值判
`CHANGED` ⇒ ⇒ ⇒ **无条件写 `CHECKED`** ⇒ ⇒ ⇒ **复活一条已作废的记录**。

⚠️ **这不是竞态** ⇒ ⇒ ⇒ 是**陈旧副本** ⇒ ⇒ ⇒ **行锁消不掉**
⇒ ⇒ ⇒ 必须 `populate_existing=True`（绕过 identity map ⇒ 醒来后**重读**）
⇒ ⇒ ⇒ 即 ADR-0053 的 **D2 铁律 C-1**。

⇒ ⇒ ⇒ **只加锁不重判 = 白锁** ⇒ ⇒ ⇒ **只重读不加锁 = 窗口还在**。

## 2. 修法（两件一起）

### ① 持锁读走**共用核心**

```python
# app/db/locking.py
def build_record_for_update_stmt(model, record_id):
    pk = model.__mapper__.primary_key[0]
    return apply_row_lock(select(model).where(pk == record_id))
```

⚠️ **零 `app.*` import** ⇒ ⇒ ⇒ 不新增分层边（`app/db` 不在 `LAYERS` 里）。
⚠️ **PK 是 mapper 派生的** ⇒ ⇒ ⇒ 22 个记录模型**全部单列 PK** ⇒ ⇒ ⇒
不依赖表名 ⇒ ⇒ ⇒ 新记录模型自动适用。

⇒ ⇒ ⇒ 「按 mapper 派生 PK 锁一行」这个形状**有两处共用**
（记录审批 API · 变更单关记录）⇒ ⇒ ⇒ **收在一处**
⇒ ⇒ ⇒ **分叉本身就是缺陷**（TODO-119 的教训：4 处各写各的 ⇒ 2 处漏铁律
⇒ ⇒ ⇒ 没有任何东西会红）。

### ② ⚠️ **绑定定序**（死锁防线）

逐条加锁 N 行 ⇒ ⇒ ⇒ 两条变更单若绑的是**同一批记录**、而绑定行的顺序**不同**
⇒ ⇒ ⇒ 两边各持一半锁 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**。

⇒ ⇒ ⇒ 锁序必须**全局确定** ⇒ ⇒ ⇒ 按 `(record_type, str(record_id))` 排序
⇒ ⇒ ⇒ **同一批记录永远同序被锁** ⇒ ⇒ ⇒ 不成环。

⚠️ **定序用例要故意让插入序 ≠ 排序序**（本批用 `uuid.UUID(int=10)` 与
`uuid.UUID(int=2)` ⇒ `str()` 序把 `2` 排在 `10` 前）⇒ ⇒ ⇒ 否则用例**恒绿**。

### ③ 锁序补进 ADR-0053

新增的边 = `Deliverable → DeliverableVersion → 记录行` ⇒ ⇒ ⇒ 必须证明**无环**
⇒ ⇒ ⇒ **记录行必须保持「叶子」**（**没有出边**）⇒ ⇒ ⇒ 任何路径都绕不回它
⇒ ⇒ ⇒ 「先锁记录行再锁 D」的写法**不许引入**。

## 3. 守卫（`tests/services/test_close_on_approved_record_lock.py` · 4 例）

| 判据 | 用例 |
|---|---|
| **接线** | spy **消费方模块自己的**绑定名（⚠️ spy `app.db.locking` ⇒ **恒绿** · bug-2131）|
| **陈旧读** | 预读进 identity map + 另一事务 bulk update 改库 ⇒ 必须 **409** 且**记录不许被写成 `CHECKED`** ⇒ ⚠️ **不需要真并发**（成因是 identity map ⇒ 与方言无关 ⇒ **默认车道就能跑**）|
| **定序** | 锁点顺序 == 排序后顺序（故意让插入序 ≠ 排序序）|
| **不过拦** | `CHANGED` ⇒ 照常关成 `CHECKED` |

⇒ ⇒ ⇒ **变异自证**：退回 `db.get` ⇒ **3 例红** · 去 `sorted()` ⇒ 定序例红 ·
去 `populate_existing` ⇒ 陈旧读例红。

## 4. 泛化

1. **「读这行的状态决定要不要写」⇒ ⇒ ⇒ `db.get` 多半是陈旧读**
   ⇒ ⇒ ⇒ 换成 `select + with_for_update + populate_existing`；
2. **闸读的行必须**自己**被锁 + 锁后重判**（ADR-0053 D3）；
3. **一次锁多行 ⇒ ⇒ ⇒ 顺序必须全局确定**（不是「本函数里排一下」）；
4. **新增锁边 ⇒ ⇒ ⇒ 立刻证明「被锁的行是叶子」**（否则成环）；
5. ⚠️ **锁** ≠ **重读** ⇒ ⇒ ⇒ `populate_existing` 是**独立**的一步
   ⇒ ⇒ ⇒ 两者都要**变异自证**。
