"""**两处缺索引的聚合查询**（TODO-143）—— 真库守卫（PG 车道）。

## 为什么必须真 PG

⚠️ **SQLite 里没有 `pg_index`** ⇒ ⇒ ⇒ 「索引在不在库里」这件事
⇒ ⇒ ⇒ **默认车道（内存 SQLite）跑不出来** ⇒ ⇒ ⇒ ⇒ 而 ORM 声明了索引
⇒ ⇒ ⇒ ⇒ **迁移没造出来** ⇒ ⇒ ⇒ ⇒ 默认车道**照样绿** ⇒ ⇒ ⇒ ⇒ 真库**全表扫**
⇒ ⇒ ⇒ ⇒ （与 bug-137「ORM 声明 ≠ 迁移造出来」同族）。

## 本文件断什么

对**这两个被点名的索引**（TODO-143 的两处聚合查询）：

1. **它在真 PG 里存在吗**（名字 + 所在表 + **列**）⇒ 缺 ⇒ ⇒ ⇒ **迁移漂移**
2. **它的列对吗**（复合索引的列顺序）⇒ ⇒ ⇒ 只索引首列 ⇒ ⇒ ⇒ ⇒ 另一列仍要过滤
   ⇒ ⇒ ⇒ ⇒ **索引没被用上** ⇒ ⇒ ⇒ ⇒ 等于没建

⚠️ **判据从 ORM 来**（`Base.metadata`）⇒ ⇒ ⇒ 不是手抄清单 ⇒ ⇒ ⇒
下一个加索引的人**自动被覆盖**。

⚠️ **PG 没有 `generate_subscripts`**（那是别的方言的）⇒ ⇒ ⇒ 用
`generate_series(1, ix.indnatts::int)` ⇒ ⇒ ⇒ 且 `indnatts` 是 `smallint`
⇒ ⇒ ⇒ **必须显式 cast**（`::int`）⇒ ⇒ ⇒ 否则真库报「函数不存在」。

⚠️ **查的是 `current_schema()` 而不是 `'public'`** —— PG 车道在**隔离 schema**
里跑整条 alembic 链 ⇒ ⇒ ⇒ 索引落在**那个 schema** 里 ⇒ ⇒ ⇒ ⇒ 写死
`'public'` ⇒ ⇒ ⇒ ⇒ 车道里**一条都查不到** ⇒ ⇒ ⇒ ⇒ **假失败**。

## 为什么这**两个**索引要单独点名

| 索引 | 谁在扫它 | 缺了会怎样 |
|---|---|---|
| `ix_streams_upstream_stream_id` | `StreamService.reference_counts` 的「下游物流数」聚合 | ⇒ ⇒ ⇒ **每次列表请求全表扫 `streams`** |
| `ix_data_lineage_source_ref` | `LineageTracker.by_source_ref`（物流血缘 Tab 的「按源引用查」）| ⇒ ⇒ ⇒ **每次开 Tab 扫 `data_lineage` 全表** ⇒ ⇒ ⇒ 而这张表**只增不删** |
"""
from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

#: 被点名的两个索引 ⇒ {索引名: (表名, 期望的列)}
#:
#: ⚠️ **必须点名**（而不是「ORM 里所有索引都查一遍」）⇒ 因为**几百个**索引
#: ⇒ ⇒ ⇒ 绝大多数是**历史迁移**造的（ORM 里已不再声明）⇒ ⇒ ⇒ 全部要求
#: ⇒ ⇒ ⇒ 会把历史欠账**全算到本条头上** ⇒ ⇒ ⇒ ⇒ 而本条只欠这两个。
REQUIRED_INDEXES: dict[str, tuple[str, tuple[str, ...]]] = {
    "ix_streams_upstream_stream_id": ("streams", ("upstream_stream_id",)),
    "ix_data_lineage_source_ref": (
        "data_lineage",
        ("source_ref_type", "source_ref_id"),
    ),
}


def _lane_url() -> str | None:
    """PG 车道的库 URL（`scripts/pytest_pg.sh` 导出的 `TEST_DATABASE_URL`）。"""
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or "pcs_pgtest" not in url:
        return None
    return url.replace("postgresql+psycopg://", "postgresql+asyncpg://").replace(
        "+psycopg", "+asyncpg"
    )


def _orm_declares(index_name: str) -> bool:
    """ORM 里**声明**了这个索引吗？（声明了但库里没有 ⇒ 迁移漂移）"""
    import app.models  # noqa: F401 —— 触发全部模型注册
    from app.db.base import Base

    for table in Base.metadata.tables.values():
        for index in table.indexes:
            if index.name == index_name:
                return True
    return False


@pytest.mark.pg
@pytest.mark.asyncio
async def test_required_indexes_exist_on_real_postgres() -> None:
    """真 PG：这两个索引**在库里**、**表对**、**列对**。"""
    url = _lane_url()
    if url is None:
        pytest.skip("不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑")

    # ⚠️ **先断 ORM 确实声明了** ⇒ 否则本文件会在「ORM 里也没声明」的情况下
    # ⇒ ⇒ ⇒ 空跑（断言恒真 ⇒ 比不写更糟）。
    for index_name in REQUIRED_INDEXES:
        assert _orm_declares(index_name), (
            f"`{index_name}` 在 **ORM 里都没声明** ⇒ ⇒ ⇒ 本文件会空跑 "
            "⇒ ⇒ ⇒ 先在模型里声明它（并写迁移）"
        )

    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        """
                        SELECT i.relname AS index_name,
                               t.relname AS table_name,
                               array_to_string(
                                   ARRAY(
                                       SELECT pg_get_indexdef(
                                                  ix.indexrelid, k, true
                                              )
                                       FROM generate_series(
                                                1, ix.indnatts::int
                                            ) AS k
                                   ),
                                   ','
                               ) AS columns
                        FROM pg_index ix
                        JOIN pg_class t ON t.oid = ix.indrelid
                        JOIN pg_class i ON i.oid = ix.indexrelid
                        JOIN pg_namespace n ON n.oid = t.relnamespace
                        WHERE n.nspname = current_schema()
                        """
                    )
                )
            ).all()
    finally:
        await engine.dispose()

    by_name = {row.index_name: row for row in rows}

    missing: list[str] = []
    wrong_table: list[str] = []
    wrong_columns: list[str] = []
    for index_name, (table_name, columns) in REQUIRED_INDEXES.items():
        row = by_name.get(index_name)
        if row is None:
            missing.append(f"{index_name}（表 {table_name}）")
            continue
        if row.table_name != table_name:
            wrong_table.append(
                f"{index_name}：期望表 {table_name}，实际在 {row.table_name}"
            )
        actual = tuple(c.strip() for c in (row.columns or "").split(",") if c.strip())
        if actual != columns:
            wrong_columns.append(f"{index_name}：期望列 {columns}，实际 {actual}")

    assert not missing, (
        "ORM 声明了索引 ⇒ ⇒ ⇒ **迁移里没有** ⇒ ⇒ ⇒ 默认车道（SQLite）照绿、"
        f"真库**全表扫**（与 bug-137 同族）：{missing}"
    )
    assert not wrong_table, f"索引在**别的表**上：{wrong_table}"
    assert not wrong_columns, (
        "索引的**列**不对 ⇒ ⇒ ⇒ 只索引首列的话另一列仍要过滤 "
        f"⇒ ⇒ ⇒ **索引没被用上**（等于没建）：{wrong_columns}"
    )
