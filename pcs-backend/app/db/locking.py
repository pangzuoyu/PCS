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
  ⚠️ **例外**：`build_record_for_update_stmt` —— 「按 mapper 派生 PK 锁一行」这个
  **形状有两处共用**（记录审批 API · 变更单关记录）⇒ ⇒ ⇒ **收在这里**，
  否则两处各写各的 ⇒ ⇒ ⇒ **分叉本身就是缺陷**（TODO-119 的教训）。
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

from sqlalchemy import Select, select


def apply_row_lock(stmt: Select[Any]) -> Select[Any]:
    """给一条 select **加行锁** + **绕过 identity map**（两个子句绑在一起）。

    ⚠️ **必须打在**生产语句上 ⇒ 方言级断言（PG 编译后 SQL 里含 `FOR UPDATE`）
    与 `populate_existing` 断言**都**要打在这个函数的产物上。
    """
    assert isinstance(stmt, Select), (
        f"apply_row_lock 只接受 select 语句，收到 {type(stmt).__name__}"
    )
    return stmt.with_for_update().execution_options(populate_existing=True)


def build_record_for_update_stmt(model: Any, record_id: Any) -> Select[Any]:
    """**按 mapper 派生的 PK** 锁一行记录型表 —— 加锁 + 绕过 identity map。

    ## 为什么这个形状收在**核心**里（TODO-253）

    「按 mapper 派生 PK 锁一行」这个形状**有两处共用**：

    | 站点 | 用途 |
    |---|---|
    | `app/api/v1/records_actions.py::load_record` | 记录送审 / 批注 ⇒ 锁住记录行 |
    | `app/services/change_notice_service.py::close_on_approved` | 变更单签完 ⇒ 关记录 |

    ⇒ ⇒ ⇒ 两处各写各的 ⇒ ⇒ ⇒ **分叉本身就是缺陷**（bug-2277 / bug-2276：
    4 处各写各的 ⇒ 2 处漏了 `populate_existing` ⇒ **没有任何东西会红**）
    ⇒ ⇒ ⇒ ⇒ 这里收**一份** ⇒ 漏了铁律**不可能**。

    ⚠️ **PK 是 mapper 派生的**（不是写死 `record_id` 列名）⇒ ⇒ ⇒
    22 个记录模型**全部单列 PK**（TODO-232 已核）⇒ ⇒ ⇒ 取 `primary_key[0]` 即可
    ⇒ ⇒ ⇒ 且**不依赖具体表名** ⇒ 新记录模型自动适用。

    ⚠️ **复合主键 ⇒ 立刻报错**（TODO-232）—— 此前是 `primary_key[0]`
    **静默取第 0 列** ⇒ ⇒ ⇒ 复合主键的表会拿 `UUID == 元组` 去比
    ⇒ ⇒ ⇒ 要么**锁不到行**（`FOR UPDATE` 退化成全表锁）· 要么**类型错**
    ⇒ ⇒ ⇒ 两种都**不报错** ⇒ ⇒ ⇒ 「锁没生效」没有任何痕迹
    ⇒ ⇒ ⇒ 现在**响亮失败**（带模型名）⇒ ⇒ ⇒ 引入复合主键的表时
    一眼看见 ⇒ 而不是「上线后偶发锁不住」。

    ⚠️ **仍是语句级**（进语句 / 出语句）⇒ ⇒ ⇒ 访问检查（项目守卫 / 归属校验）
    **必须早于**它 ⇒ ⇒ ⇒ 核心不代劳。
    """
    pks = model.__mapper__.primary_key
    if len(pks) != 1:
        raise ValueError(
            f"{getattr(model, '__name__', model)} 的主键是 {len(pks)} 列"
            "（复合主键）⇒ ⇒ ⇒ 行锁构造只支持**单列**主键 ⇒ ⇒ ⇒ "
            "复合主键的记录型表不能走这条路（否则会静默锁不到行）"
        )
    pk = pks[0]
    return apply_row_lock(select(model).where(pk == record_id))
