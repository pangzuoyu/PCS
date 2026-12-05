"""`NumberingService` 的**行锁守卫**（TODO-119 · 站点 4）。

## 断什么

文档编号是**读-改-写**（读出 `current_value` ⇒ `+1` ⇒ 写回）
⇒ ⇒ ⇒ **必须**加行锁（`SELECT ... FOR UPDATE`）⇒ ⇒ ⇒ 否则并发取号会**跳号/重号**。

⚠️ **TODO-119 收口时实测**：`next_value` / `reset` 的加锁 select **没有**
`populate_existing=True` ⇒ ⇒ ⇒ 违反站着的铁律
（`.wolf/cerebrum.md:478` · C-1 / bug-2122）⇒ ⇒ ⇒ 今天无害
（没人预读过那一行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读**。

⇒ ⇒ ⇒ 现在它们走共用核心 `app/db/locking.py::apply_row_lock`
⇒ ⇒ ⇒ 两个子句**绑死** ⇒ ⇒ ⇒ 漏不掉。

## 三条断言（缺一条 ⇒ 「删掉锁/删掉 populate_existing」仍可能全绿）

1. **方言级**：PG 方言编译**生产 builder** ⇒ SQL 含 `FOR UPDATE`；
2. **`populate_existing`**：**单独**断言（删掉它测试仍然绿）；
3. **接线 + 行为**：接线 = `next_value` / `reset` **真的**调那个 builder
   （⚠️ spy 错层级 = 假闸门 · bug-2131）；行为 = 「同 session 预读 + 另一事务
   改库 ⇒ 加锁读必须看到**新值**」⇒ ⇒ ⇒ **不需要真并发**（成因是
   identity map，与方言无关）⇒ ⇒ ⇒ **默认车道就能跑**。

⚠️ 本站点是**复合 WHERE**（`(project_id, template_id, scope_key)`）
⇒ ⇒ ⇒ 仓里唯一一处不是单 PK 的加锁读 ⇒ ⇒ ⇒ 「各站点保留自己的查询形状」的实证。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import update
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config_domain import DocNoSequence
from app.services import numbering_service
from app.services.numbering_service import NumberingService

pytestmark = pytest.mark.asyncio


async def _sequence(db: AsyncSession, *, current_value: int = 5) -> DocNoSequence:
    seq = DocNoSequence(
        project_id=uuid.uuid4(),
        template_id=uuid.uuid4(),
        scope_key="scope_A",
        current_value=current_value,
    )
    db.add(seq)
    await db.flush()
    return seq


# ---------------------------------------------------------------------------
# ① 方言级 + ② populate_existing（打**生产 builder**）
# ---------------------------------------------------------------------------


async def test_lock_stmt_emits_for_update_on_postgres_dialect() -> None:
    """方言级：PG 方言下真的带 `FOR UPDATE`（钉**机制**）。"""
    stmt = numbering_service.build_sequence_for_update_stmt(
        uuid.uuid4(), uuid.uuid4(), "scope_A"
    )
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql, sql


async def test_lock_stmt_sets_populate_existing() -> None:
    """⚠️ **单独**断言 `populate_existing` —— 它是 C-1 的修复点。

    删掉它 ⇒ SQLite 上行为看着正常（方言省略 `FOR UPDATE`）⇒ 测试仍然绿
    ⇒ ⇒ ⇒ 必须单独钉。
    """
    stmt = numbering_service.build_sequence_for_update_stmt(
        uuid.uuid4(), uuid.uuid4(), "scope_A"
    )
    assert stmt.get_execution_options().get("populate_existing") is True


async def test_lock_stmt_keeps_the_composite_predicate() -> None:
    """⚠️ 复合 WHERE 的**三个条件**都必须在（少一个 = 锁错行 / 锁全表）。"""
    stmt = numbering_service.build_sequence_for_update_stmt(
        uuid.uuid4(), uuid.uuid4(), "scope_A"
    )
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert sql.count("WHERE") == 1, sql
    assert sql.count("AND") == 2, sql
    assert "FOR UPDATE" in sql, sql


# ---------------------------------------------------------------------------
# ③ 接线断言（spy **消费方模块自己的**绑定名）
# ---------------------------------------------------------------------------


async def test_next_value_uses_the_locking_builder(db_session, monkeypatch) -> None:
    """接线断言：`next_value` **真的**走那个 builder。

    ⚠️ spy 的是**消费方模块自己的**绑定名
    （`numbering_service.build_sequence_for_update_stmt`）
    ⇒ ⇒ ⇒ **不是** `app.db.locking.apply_row_lock`
    ⇒ ⇒ ⇒ 后者无效（各模块是 `from … import` ⇒ 源模块被换掉也不影响
    已绑定的名字 ⇒ ⇒ ⇒ spy 源模块 = **恒绿** ⇒ ⇒ ⇒ 假闸门 · bug-2131）。
    """
    seq = await _sequence(db_session)
    await db_session.commit()

    seen: list[tuple] = []
    original = numbering_service.build_sequence_for_update_stmt

    def spy(project_id, template_id, scope_key):
        seen.append((project_id, template_id, scope_key))
        return original(project_id, template_id, scope_key)

    monkeypatch.setattr(
        numbering_service, "build_sequence_for_update_stmt", spy, raising=True
    )

    value = await NumberingService(db_session).next_value(
        seq.project_id, seq.template_id, "scope_A"
    )

    assert value == 6, value
    assert seen == [(seq.project_id, seq.template_id, "scope_A")], (
        f"next_value 没走加锁 builder（实际 {seen}）⇒ ⇒ ⇒ 行锁那条路径失效了"
    )


async def test_reset_uses_the_locking_builder(db_session, monkeypatch) -> None:
    """接线断言：`reset` **真的**走那个 builder（它与 `next_value` 是两条路径）。"""
    seq = await _sequence(db_session)
    await db_session.commit()

    seen: list[tuple] = []
    original = numbering_service.build_sequence_for_update_stmt

    def spy(project_id, template_id, scope_key):
        seen.append((project_id, template_id, scope_key))
        return original(project_id, template_id, scope_key)

    monkeypatch.setattr(
        numbering_service, "build_sequence_for_update_stmt", spy, raising=True
    )

    await NumberingService(db_session).reset(
        seq.project_id,
        seq.template_id,
        "scope_A",
        new_value=0,
        actor=uuid.uuid4(),
    )

    assert seen == [(seq.project_id, seq.template_id, "scope_A")], (
        f"reset 没走加锁 builder（实际 {seen}）⇒ ⇒ ⇒ 行锁那条路径失效了"
    )


# ---------------------------------------------------------------------------
# ③ 行为守卫（**默认车道**就能跑 —— 成因是 identity map，与方言无关）
# ---------------------------------------------------------------------------


async def test_locked_read_is_not_shadowed_by_stale_identity_map(db_session) -> None:
    """⚠️ 加锁读必须返回**锁定后**的行 —— 不能被 session 里**旧的**副本遮蔽。

    **回归背景**（TODO-119）：`next_value` 是**读-改-写**
    （读 `current_value` ⇒ `+1` ⇒ 写回）⇒ ⇒ ⇒ 若加锁读返回 identity map 里
    的**旧值** ⇒ ⇒ ⇒ ⇒ 增量**丢一次** ⇒ ⇒ ⇒ ⇒ 并发取号会**重号**
    （两个并发调用都从 5 算到 6）⇒ ⇒ ⇒ ⇒ 而 UNIQUE 约束**兜不住**
    （`current_value` 本身不唯一）⇒ ⇒ ⇒ ⇒ ⇒ **静默的数据损坏**。

    ⚠️ 本用例**不需要真并发**：用「同 session 预读 + 另一个事务改库」复现
    **同一形态**的陈旧读（SQLite 无 FOR UPDATE，但陈旧读的成因是 identity map，
    与方言无关）。
    """
    seq = await _sequence(db_session, current_value=5)
    await db_session.commit()

    # ① 预读 ⇒ 序列行进 identity map（current_value = 5）
    pre = await db_session.get(DocNoSequence, seq.sequence_id)
    assert pre is not None and pre.current_value == 5

    # ② 另一个事务把它推到 9（**不**同步 identity map ⇒ ORM 手里仍是 5）
    await db_session.execute(
        update(DocNoSequence)
        .where(
            DocNoSequence.project_id == seq.project_id,
            DocNoSequence.template_id == seq.template_id,
            DocNoSequence.scope_key == "scope_A",
        )
        .values(current_value=9)
        .execution_options(synchronize_session=False)
    )
    await db_session.commit()

    # ②' 证明 ORM 手里那份**确实**是旧的（identity map 没被同步）
    assert pre.current_value == 5, (
        "identity map 里的副本被同步了 ⇒ ⇒ ⇒ 本用例测不到陈旧读"
    )

    # ③ 取号必须基于**新值** ⇒ ⇒ ⇒ 拿到 10（不是 6）
    value = await NumberingService(db_session).next_value(
        seq.project_id, seq.template_id, "scope_A"
    )
    assert value == 10, (
        f"取号拿到的是**过期**值 ⇒ 算出了 {value}（应为 10）"
        f" ⇒ ⇒ ⇒ 增量丢了一次 ⇒ ⇒ ⇒ 并发取号会重号"
    )
