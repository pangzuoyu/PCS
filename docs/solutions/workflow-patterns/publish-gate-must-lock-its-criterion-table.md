---
module: pcs-backend 的发布期闸（`app/services/equip_list/publish.py`）
date: 2026-12-15
problem_type: workflow_pattern
component: service
severity: high
symptoms:
  - "「发布前检查一遍数据状态」读的是判据表 ⇒ ⇒ ⇒ 判完之后还要**取数 + 渲染 + 落盘** ⇒ ⇒ ⇒ 那段时间里判据行会被别人改掉 ⇒ ⇒ ⇒ 交付出去的那份**不是被判过的那份**"
  - "审计里写着「窗口干净」⇒ ⇒ ⇒ 而交付件其实是**窗口开着**时取的数 ⇒ ⇒ ⇒ **没有任何东西会红**（评审 H-1 · 2026-12-15）"
  - "闸的判据与**交付内容**来自两张不同的读路径 ⇒ ⇒ ⇒ 「判的是 A、交的是 B」"
  - "同一个错误条件在**两个地方**各判一次 ⇒ ⇒ ⇒ 框架的 422 与业务码各判一半 ⇒ ⇒ ⇒ 前端按码分流时分不开"
root_cause: gate_reads_criterion_without_locking_it
resolution_type: test_and_source_fix
framework_version: SQLAlchemy 2.0.52 / PostgreSQL 18.6 / SQLite (test) / FastAPI
related_components:
  - data_model
  - testing_framework
  - api_contract
tags:
  - publish-gate
  - row-lock
  - for-update
  - populate-existing
  - lock-order
  - toctou
  - error-code-uniqueness
  - 最终一致性
---

# 发布/签署类闸 ⇒ ⇒ ⇒ 判据所在的表**必须自己被锁**

## 1. 现象

ADR-0025 要求：

> 「设备一览表（EQUIP_LIST）发布时**必须等待 CIA 扫描完成**或
> **显式声明接受窗口期**」

第一版实现（裁决实施批 D · 2026-12-15）是这么读判据的：

```python
rows = (await db.execute(
    select(EquipmentList).where(EquipmentList.project_id == project_id)
)).scalars().all()
# ⇒ 判据读完了
# …随后：取数 → 渲染 XLSX → 落盘 → 写审计 → commit
```

评审指出（**HIGH**）：**判完到提交之间，判据行本身会变** ——
CIA 联动在这段时间里把设备行改成 STALE ⇒ ⇒ ⇒ 于是：

- 交付出去的那份一览表**不是被判过的那份**（内容取自设备表的另一条读路径）；
- 而审计 detail 仍写着「窗口干净」⇒ ⇒ ⇒ **事后查不出来**。

⚠️ **这类缺陷单测抓不到**：闸与渲染之间**没有并发**时，两条路径读到的
就是同一份数据 ⇒ 用例照样绿。

## 2. 根因

**闸 = 「读判据」+「干活」**，而只有前半段被当成了判据；
后半段（取数 / 渲染 / 落盘）**同样依赖判据成立** ⇒ ⇒ ⇒
⇒ 判据必须在**整个动作期间**成立 ⇒ ⇒ ⇒ 判据所在的表**必须自己被锁**。

仓里早有这条铁律（`.wolf/cerebrum.md` · B 区 · bug-2291）：

> **闸要读「锁定后」的行 ⇒ 判据所在的表必须自己被锁**

⇒ 本次是**新写的闸没遵守** ⇒ ⇒ ⇒ 属「规则已知、实现漏掉」。

## 3. 处置

### 3.1 判据读改成**加锁读**（走仓内共用核心）

```python
from app.db.locking import apply_row_lock

stmt = (
    select(
        EquipmentList.equipment_id,
        EquipmentList.source_module,
        EquipmentList.source_record_id,
        EquipmentList.sign_status,
        EquipmentList.actual_data_status,
    )
    .where(EquipmentList.project_id == project_id)
    .order_by(EquipmentList.equipment_id)   # ← 锁序
)
rows = (await db.execute(apply_row_lock(stmt))).all()
```

三个要点，缺一不可：

| 要点 | 为什么 |
|---|---|
| `apply_row_lock`（= `with_for_update` + `populate_existing`）| 锁住的那行**永远赢**（identity map 里的旧副本不算数）⇒ 仓内**唯一**能写 `with_for_update` 的地方 |
| `order_by(主键)` | 并发发布时**按主键序**加锁 ⇒ 两个发布请求不会互相等死（仓规：多行锁必须全局有序）|
| **只取用得到的列** | 锁的是**判据行** ⇒ 内存占用只跟列数走，不跟整行宽度走 |

⚠️ **锁持有到提交** ⇒ 渲染 XLSX 期间同项目的联动要等 ⇒
⇒ ⇒ **发布必须是低频动作**（知情取舍，写进 SPEC-NOTE）。

### 3.2 判据与交付内容必须来自**同一批行**

设备一览表的正文取自 `equipment_list` 表 ⇒ ⇒ ⇒ **锁住那些行** ⇒ ⇒ ⇒
交付件 ≡ 闸判的那份 ⇒ ⇒ ⇒ 不必再「取数后复核一次」（那会留下孤儿文件）。

⚠️ 反例：若交付件正文取自**来源表**（如泵结果表），那么锁设备表**不够** ⇒
⇒ ⇒ 需要「取数后复核」或「连来源表一起锁」⇒ ⇒ ⇒ **先看交付内容来自哪张表**。

### 3.3 一个条件 ⇒ 一个错误码

「声明本身不合法」有两个成因（窗口非正 / 没写理由）⇒ 第一版给了**同一个码
两条文案** ⇒ `/meta/error-codes` 只留一条 ⇒ 前端按码分流分不开。

⇒ ⇒ ⇒ 处置：**合并成一个码 + 一条文案**（「一类语义一个码」），
且请求体里 `reason` **缺省即空串** ⇒ ⇒ ⇒ 「没写理由」**不会**落到框架的
`VALIDATION_ERROR` ⇒ ⇒ ⇒ 同一条件**只有一个**错误码。

⇒ ⇒ ⇒ 且**同一错误码的响应形状一致**（一律带 `detail`）⇒ 前端不必猜
`detail` 存不存在。

## 4. 断言要打在**生产 builder** 上

SQLite 把 `FOR UPDATE` **编译掉** ⇒ ⇒ ⇒ 单测里锁「不存在」⇒
⇒ ⇒ 断言必须**方言级**地打在**生产语句**上：

```python
stmt = _locked_equipment_stmt(project_id)          # ← 生产 builder
sql = str(stmt.compile(dialect=postgresql.dialect()))
assert "FOR UPDATE" in sql
assert stmt._execution_options.get("populate_existing") is True
```

⚠️ 若把 select **照抄**进测试 ⇒ ⇒ ⇒ 删掉锁 / 删掉 `populate_existing`
测试照样绿 ⇒ ⇒ ⇒ 断言必须引用生产 builder 本身。

## 5. 可复用的形状

```
守卫（404 同形） → 闸（加锁读判据） → 干活（取数 + 渲染 + 落盘） → 审计 → 提交
                    ↑ 全程持有判据行的行锁
```

⇒ 适用于：**发布 / 签署 / 导出 / 结算**等「判一次据、出一份交付件」的动作。

⚠️ 配套的两条口径（别顺手代裁）：

1. **判据之外的边界**（设备 `sign_status` 非 CHECKED / 来源未知 / 空台账 /
   窗口年龄）属**产品口径** ⇒ ⇒ ⇒ 登记 TODO，**不由实现代裁**；
2. **同一条件 ⇒ 一个错误码** ⇒ ⇒ ⇒ 语义校验统一在 service 层，
   schema 只做类型校验。
