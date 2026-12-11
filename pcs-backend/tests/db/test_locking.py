"""加锁读**共用核心**的守卫（TODO-119）。

## 断什么

仓里**站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122）：

> **凡是用 `with_for_update()` 的 select，都必须加
> `.execution_options(populate_existing=True)`**
> —— 加锁读的**目的**就是读「锁住的那一行」⇒ 那行**永远赢**。

⚠️ 这条铁律**过去是靠人记住的** ⇒ ⇒ ⇒ 实测 4 处加锁读里**有 2 处漏了**
⇒ ⇒ ⇒ ⇒ **没有任何东西会红** ⇒ ⇒ ⇒ ⇒ 本核心把两个子句**绑死**
⇒ ⇒ ⇒ ⇒ 且 `app/` 里**唯一**能写 `with_for_update()` 的地方就是它
（棘轮见 `tests/architecture/test_no_hand_rolled_for_update.py`）。

## 三条断言缺一不可

1. **方言级**：`with_for_update()` 在 SQLite 上被**方言省略**（单测里等于
   压根没有锁）⇒ 只能靠「用 PG 方言编译这条语句、断言 SQL 里含
   `FOR UPDATE`」来钉住机制；
2. **`populate_existing`**：它是 **C-1 的修复点** ⇒ 删掉它测试仍然绿
   （SQLite 编译掉 FOR UPDATE，行为看着正常）⇒ 必须**单独**断言；
3. **不改调用方的查询**：核心只**加**子句 ⇒ ⇒ ⇒ 不能把 `where` 吃掉
   ⇒ ⇒ ⇒ （吃掉 = 锁错行 / 锁全表）。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.db.locking import apply_row_lock
from app.models.project import Stream


def _pg_sql(stmt) -> str:
    return str(stmt.compile(dialect=postgresql.dialect()))


def test_lock_emits_for_update_on_postgres_dialect() -> None:
    """方言级：PG 方言下真的带 `FOR UPDATE`（钉**机制**）。"""
    stmt = apply_row_lock(select(Stream).where(Stream.stream_id == uuid.uuid4()))
    sql = _pg_sql(stmt)
    assert "FOR UPDATE" in sql, sql


def test_lock_sets_populate_existing() -> None:
    """⚠️ **单独**断言 `populate_existing` —— 它是 C-1 的修复点。

    删掉它 ⇒ SQLite 上行为看着正常（方言省略 `FOR UPDATE`）⇒ 测试仍然绿
    ⇒ ⇒ ⇒ 必须单独钉。
    """
    stmt = apply_row_lock(select(Stream).where(Stream.stream_id == uuid.uuid4()))
    assert stmt.get_execution_options().get("populate_existing") is True


def test_lock_applies_both_clauses_together() -> None:
    """⚠️ **两个子句一起断言** —— 缺一个即红。

    核心的价值就在「绑死」⇒ ⇒ ⇒ 只断一个 = 断了一半。
    """
    stmt = apply_row_lock(select(Stream).where(Stream.stream_id == uuid.uuid4()))
    sql = _pg_sql(stmt)
    options = stmt.get_execution_options()
    assert "FOR UPDATE" in sql, sql
    assert options.get("populate_existing") is True, options


def test_lock_preserves_the_callers_predicate() -> None:
    """⚠️ 核心**只加**子句 ⇒ ⇒ ⇒ 不能把调用方的 `where` 吃掉。

    吃掉 = 锁全表（`FOR UPDATE` 不带 `WHERE`）⇒ ⇒ ⇒ 那不是「锁这一行」
    ⇒ ⇒ ⇒ 是「锁住整张表」⇒ ⇒ ⇒ 生产上直接堵死。
    """
    sid = uuid.uuid4()
    stmt = apply_row_lock(select(Stream).where(Stream.stream_id == sid))
    sql = _pg_sql(stmt)
    assert "WHERE" in sql, sql
    assert "FOR UPDATE" in sql, sql
    # ⇒ ⇒ ⇒ `FOR UPDATE` 必须在 `WHERE` **之后**（反了就成锁全表了）
    assert sql.index("WHERE") < sql.index("FOR UPDATE"), sql


def test_lock_does_not_mutate_the_input_statement() -> None:
    """⚠️ **不改**调用方传进来的语句（SQLAlchemy 的语句是可复用对象）。

    若核心就地改了入参 ⇒ ⇒ ⇒ 调用方手里那条语句**也**带上锁了
    ⇒ ⇒ ⇒ ⇒ 「哪些语句加了锁」就说不清了 ⇒ ⇒ ⇒ ⇒ 而守卫会读到**被污染**的
    语句 ⇒ ⇒ ⇒ ⇒ 断言变成自证。
    """
    original = select(Stream).where(Stream.stream_id == uuid.uuid4())
    apply_row_lock(original)
    assert "FOR UPDATE" not in _pg_sql(original), "核心污染了调用方的语句"
    assert original.get_execution_options().get("populate_existing") is None


def test_lock_rejects_non_select_statements() -> None:
    """⚠️ 误用闸：传进来的不是 select ⇒ ⇒ ⇒ **立刻炸**，不静默通过。

    （例：有人想锁一张表 ⇒ 传了 `Table`；或传了 `delete()` 的语句 ⇒
    `delete` 也会被编译出 `FOR UPDATE` 吗？不会 ⇒ ⇒ ⇒ 静默 = 锁没加上
    ⇒ ⇒ ⇒ ⇒ 而调用方以为加上了。）
    """
    with pytest.raises(AssertionError):
        apply_row_lock("SELECT 1")  # type: ignore[arg-type]


def test_lock_is_idempotent() -> None:
    """⚠️ 调两次 ⇒ ⇒ ⇒ 仍然**两个子句都在**（不互相覆盖）。"""
    stmt = apply_row_lock(apply_row_lock(select(Stream)))
    sql = _pg_sql(stmt)
    assert "FOR UPDATE" in sql, sql
    assert stmt.get_execution_options().get("populate_existing") is True


# --- TODO-232：记录型表假定**单列**主键 -----------------------------------------


def test_every_recorded_model_has_a_single_column_primary_key() -> None:
    """⚠️ **记录型表必须单列主键** —— 这是 `build_record_for_update_stmt`
    的前提（它按 `primary_key[0]` 派生 WHERE）。

    ⇒ ⇒ ⇒ 引入**复合主键**的记录型表时，这条**会红** ⇒ ⇒ ⇒
    「锁不到行」这件事从**上线后偶发**变成**引入时就可见**。

    ⚠️ **逐个模型断言**（不是断言「总数 = N」）⇒ ⇒ ⇒ 注册表扩容时
    这条**不会**因为计数变化而误报 ⇒ ⇒ ⇒ 只有真的出现复合主键才红。
    """
    from app.services.calc_lineage import RECORD_TYPE_REGISTRY

    composite = [
        name for name, model in RECORD_TYPE_REGISTRY.items()
        if len(model.__mapper__.primary_key) != 1
    ]
    assert not composite, (
        f"这些记录模型的主键不是单列：{composite} ⇒ ⇒ ⇒ "
        f"build_record_for_update_stmt 会静默锁不到行 ⇒ ⇒ ⇒ 改用 "
        f"`inspect(model).identity` 反推全部 PK 列"
    )


def test_composite_primary_key_is_rejected_loudly() -> None:
    """⚠️ **变异自证**：复合主键 ⇒ ⇒ ⇒ **立刻报错**（不是静默锁错行）。

    此前是 `primary_key[0]` **静默取第 0 列** ⇒ ⇒ ⇒ `UUID == 元组` 比不出
    ⇒ ⇒ ⇒ 要么锁不到行、要么类型错 ⇒ ⇒ ⇒ **两种都不报错** ⇒ ⇒ ⇒
    「锁没生效」没有任何痕迹 ⇒ ⇒ ⇒ 现在必须响亮失败。
    """
    from sqlalchemy import Column, Integer
    from sqlalchemy.orm import declarative_base

    from app.db.locking import build_record_for_update_stmt

    # ⚠️ **单独的 declarative base** ⇒ 不进生产的 `SA_Base.metadata`
    # ⇒ ⇒ ⇒ 不会给单测的建表流程塞一张多出来的表。
    probe_base = declarative_base()

    class _CompositeProbe(probe_base):  # type: ignore[misc, valid-type]
        __tablename__ = "composite_pk_probe"
        a = Column(Integer, primary_key=True)
        b = Column(Integer, primary_key=True)

    with pytest.raises(ValueError) as ei:
        build_record_for_update_stmt(_CompositeProbe, (1, 2))
    assert "复合主键" in str(ei.value), ei.value
    assert "_CompositeProbe" in str(ei.value), (
        f"报错必须带模型名（否则不知道是哪张表）：{ei.value}")
