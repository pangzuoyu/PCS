"""加锁读的**共用核心** —— `with_for_update()` + `populate_existing=True` **绑在一起**。

## 为什么把它抽出来（TODO-119）

仓里**站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122）：

> **凡是用 `with_for_update()` 的 select，都必须加
> `.execution_options(populate_existing=True)`**
> —— 加锁读的**目的**就是读「锁住的那一行」⇒ 那行**永远赢**。

⚠️ **但这条铁律是「靠人记住」的** ⇒ ⇒ ⇒ 实测（TODO-119 收口时）**4 处**加锁读里
**有 2 处漏了** `populate_existing`：

| 站点 | 锁的行 | 当时有没有 `populate_existing` |
|---|---|---|
| `app/services/stream_service.py` | `Stream` | ✅ 有 |
| `app/api/v1/records_actions.py` | 记录型表的当前行 | ✅ 有 |
| `app/services/deliverable_service.py`（`sign_step`）| `DeliverableVersion` | ❌ **漏** |
| `app/services/numbering_service.py`（`next_value` / `reset`）| `DocNoSequence` | ❌ **漏** |

⇒ ⇒ ⇒ 那两处**今天无害**（没人先读过那两行 ⇒ identity map 里没有旧副本）
⇒ ⇒ ⇒ **但离 C-1 只差一次预读** ⇒ ⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是
「行锁形同虚设 ⇒ 并发两次都成功」（bug-2122）⇒ ⇒ ⇒ **静默、且只在并发下现形**。

⇒ ⇒ ⇒ **分叉本身就是缺陷**：4 处各写各的 ⇒ ⇒ ⇒ 下一个人照抄第 3/4 处
⇒ ⇒ ⇒ ⇒ 铁律就破了 ⇒ ⇒ ⇒ ⇒ 而**没有任何东西会红**
⇒ ⇒ ⇒ ⇒ （今天 2 处漏了 ⇒ 就是这么漏的）。

⇒ ⇒ ⇒ 本模块 = **那条铁律的**唯一实现：

1. **加行锁**（`with_for_update()`）；
2. **绕过 identity map**（`execution_options(populate_existing=True)`）
   ⇒ ⇒ ⇒ 锁住的那行**永远赢**。

⇒ ⇒ ⇒ **两个子句 inseparable** ⇒ ⇒ ⇒ 不提供「只加锁不 populate」的开关
⇒ ⇒ ⇒ ⇒ （那等于把闸门留了个口子）。

## ⚠️ 边界

- **只管「怎么锁」** ⇒ **不管「锁哪一行」** —— 各站点**保留自己的查询形状**
  （单 PK / mapper 派生 PK / 复合 WHERE）⇒ ⇒ ⇒ 差异在**条件**，不在**锁机制**。
- **不做访问检查**（项目守卫 / 归属校验）⇒ ⇒ ⇒ 那些**必须早于**加锁
  （`.wolf/cerebrum.md:435`）⇒ ⇒ ⇒ 核心是**语句级**（进语句 / 出语句）
  ⇒ ⇒ ⇒ ⇒ **不是**「锁一行并返回」那种会把预读藏起来的封装。
- **不含 advisory lock**（`app/services/advisory_lock.py` 的 `pg_advisory_xact_lock`
  ⇒ 不返回行 ⇒ 没有 identity map 问题）⇒ ⇒ ⇒ 那是**另一种机制**。
- **不**提供 `nowait` / `skip_locked` / `of` ⇒ ⇒ ⇒ 不为未来可能的复用预留。

## 用法

```python
from app.db.locking import apply_row_lock

stmt = apply_row_lock(select(Stream).where(Stream.stream_id == stream_id))
row = (await db.execute(stmt)).scalar_one_or_none()
```

⚠️ **断言必须打在**这个**生产 builder**上 —— 方言级断言要打**生产语句**
（`.wolf/cerebrum.md:1016`）⇒ ⇒ ⇒ 若把 select 写在执行函数里
⇒ ⇒ ⇒ 测试只能**照抄**一遍 ⇒ ⇒ ⇒ ⇒ 删掉锁 / 删掉 `populate_existing`，测试照样绿。
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import Select


def apply_row_lock(stmt: Select[Any]) -> Select[Any]:
    """给一条 select **加行锁** + **绕过 identity map**（两个子句绑在一起）。

    ⚠️ **必须打在**生产语句上 ⇒ 方言级断言（PG 编译后 SQL 里含 `FOR UPDATE`）
    与 `populate_existing` 断言**都**要打在这个函数的产物上。
    """
    assert isinstance(stmt, Select), (
        f"apply_row_lock 只接受 select 语句，收到 {type(stmt).__name__}"
    )
    return stmt.with_for_update().execution_options(populate_existing=True)
