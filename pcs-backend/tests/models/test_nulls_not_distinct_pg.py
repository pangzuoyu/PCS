"""`postgresql_nulls_not_distinct` 的**真库**守卫（PG 车道 · TODO-207）。

## 为什么必须真 PG

⚠️ **SQLite 没有这个语法** ⇒ ⇒ ⇒ SQLAlchemy 在 SQLite 上**降级成普通 UNIQUE**
⇒ ⇒ ⇒ 「NULL 互不相等」的语义**只存在于 PG** ⇒ ⇒ ⇒ ⇒ **默认车道（内存 SQLite）
跑不出这个行为** ⇒ ⇒ ⇒ ⇒ 单测里的「唯一约束测试」**证明不了任何事**。

⇒ ⇒ ⇒ 而且 **ORM 声明 ≠ 迁移造出来** ⇒ ⇒ ⇒ 同仓已有前科：
`config_energy_conversion_factors` 的 4 个列**从未迁移**（bug-137）
⇒ ⇒ ⇒ ⇒ 那类漂移**默认车道照绿** ⇒ ⇒ ⇒ ⇒ 真库 500。

## 本文件断什么（**从 ORM 自动枚举** ⇒ 新增约束自动被覆盖）

对**每一个**在 ORM 里声明了 `postgresql_nulls_not_distinct=True` 的约束 / 索引：

1. **它在真 PG 里存在吗**（名字 + 所在表）⇒ 缺 ⇒ ⇒ ⇒ **迁移漂移**（bug-137 同款）
2. **它在真 PG 里带 `indnullsnotdistinct` 标志吗**（PG 15+）⇒ 不带 ⇒ ⇒ ⇒
   ⇒ **退化成普通 UNIQUE** ⇒ ⇒ ⇒ 「NULL 互不相等」⇒ ⇒ ⇒ 两条同名公司级行能插进去

⚠️ **枚举从 ORM 来 ⇒ 不是手抄清单** ⇒ ⇒ ⇒ 下一个加约束的人**自动被覆盖**
⇒ ⇒ ⇒ （手抄清单必然会漂 —— 那正是本条要消灭的东西）。
"""
from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


#: PG 车道用的 `AsyncSession` 引擎（**不需要** schema —— 只查系统目录）
def _lane_url() -> str | None:
    """PG 车道的库 URL（`scripts/pytest_pg.sh` 导出的 `TEST_DATABASE_URL`）。"""
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or "pcs_pgtest" not in url:
        return None
    return url.replace("postgresql+psycopg://", "postgresql+asyncpg://").replace(
        "+psycopg", "+asyncpg"
    )


def _expected() -> dict[str, str]:
    """从 ORM 枚举出所有带 `nulls_not_distinct` 的约束 / 索引 ⇒ {名字: 表名}。"""
    import app.models  # noqa: F401 - 触发全部模型注册
    from app.db.base import Base

    out: dict[str, str] = {}
    for table_name, table in Base.metadata.tables.items():
        for obj in list(table.constraints) + list(table.indexes):
            # ⚠️ SQLAlchemy 把 `postgresql_nulls_not_distinct=True` 存成
            # **扁平**的 dialect kwarg（**不是** `kwargs["postgresql"][...]`）
            # ⇒ ⇒ ⇒ 写成嵌套的会**永远匹配不到** ⇒ ⇒ ⇒ 枚举出 0 条
            # ⇒ ⇒ ⇒ （2026-12-01 实测踩过：第一次跑就断言「枚举口径坏了」）
            kwargs = getattr(obj, "dialect_kwargs", {}) or {}
            if kwargs.get("postgresql_nulls_not_distinct"):
                out[obj.name] = table_name
    return out


@pytest.mark.pg
@pytest.mark.asyncio
async def test_every_nulls_not_distinct_constraint_exists_on_real_postgres() -> None:
    """真 PG：ORM 里声明的每个 NULLS NOT DISTINCT 约束都**在库里**且**带标志**。"""
    url = _lane_url()
    if url is None:
        pytest.skip("不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑")

    expected = _expected()
    assert expected, "ORM 里一个 NULLS NOT DISTINCT 约束都没有 ⇒ ⇒ ⇒ 枚举口径坏了"

    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        """
                        SELECT t.relname AS table_name,
                               i.relname AS index_name,
                               ix.indnullsnotdistinct AS nulls_not_distinct
                        FROM pg_index ix
                        JOIN pg_class t ON t.oid = ix.indrelid
                        JOIN pg_class i ON i.oid = ix.indexrelid
                        WHERE ix.indisunique
                        """
                    )
                )
            ).all()
    finally:
        await engine.dispose()

    by_name = {row.index_name: row for row in rows}

    missing: list[str] = []
    not_flagged: list[str] = []
    for name, table_name in expected.items():
        row = by_name.get(name)
        if row is None:
            missing.append(f"{name}（表 {table_name}）")
            continue
        if not row.nulls_not_distinct:
            not_flagged.append(f"{name}（表 {table_name}）")

    assert not missing, (
        "ORM 声明了 NULLS NOT DISTINCT ⇒ ⇒ ⇒ **迁移里没有** ⇒ ⇒ ⇒ "
        f"默认车道（SQLite）照绿、真库不生效（bug-137 同款）：{missing}"
    )
    assert not not_flagged, (
        "约束**在库里**但**没有** `indnullsnotdistinct` 标志 ⇒ ⇒ ⇒ "
        f"退化成普通 UNIQUE ⇒ ⇒ ⇒ 「NULL 互不相等」⇒ ⇒ ⇒ 同名公司级行能插进去：{not_flagged}"
    )
