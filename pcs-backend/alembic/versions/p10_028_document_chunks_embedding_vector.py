"""p10_028：`document_chunks.embedding_vector` 由 **JSONB ⇒ `vector`**（TODO-147）。

## 为什么

裁决 **A8**（`docs/ce-decisions/2026-12-17-open-item-rulings.md`）：
**只落机制 · 维度后定** ⇒ ⇒ ⇒ 列类型必须是 PG 的 `vector`
⇒ ⇒ ⇒ **不加 typmod**（不是 `vector(1536)`）⇒ ⇒ ⇒ **维度不在 DDL 里**
⇒ ⇒ ⇒ 将来定维度时，只要数据本身是那个维度，`ALTER … TYPE vector(N)` 直接加。

## ⚠️ 扩展是**按库**的 ⇒ ⇒ ⇒ 本迁移**要能自己把扩展建出来**

PG 的扩展**per-database** ⇒ ⇒ ⇒ 「DBA 先在两个库建好扩展」这条路
**只覆盖那两个库** ⇒ ⇒ ⇒ 本仓还有：

- **scratch 库**（`tests/models/test_alembic_roundtrip.py` 每次现建一个空库）
  ⇒ ⇒ ⇒ 没有扩展 ⇒ ⇒ ⇒ 迁移必炸（2026-12-17 实测：pcs_test 车道红）
- **将来新建的任何库**

⇒ ⇒ ⇒ 所以本迁移**主动建扩展**：`CREATE EXTENSION IF NOT EXISTS vector`
⇒ ⇒ ⇒ **幂等** ⇒ ⇒ ⇒ 已装时是 NOTICE 空操作
⇒ ⇒ ⇒ ⚠️ **实测：已装时，非 superuser 也能跑这条**（PG 先判「已存在」再判权限）
⇒ ⇒ ⇒ ⇒ 宿主机集群（`pcs` 非 superuser · 扩展已装）⇒ ⇒ ⇒ 不受影响 ✓
⇒ ⇒ ⇒ **未装 + 非 superuser** ⇒ ⇒ ⇒ 报 `must be superuser` ⇒ ⇒ ⇒
本迁移把它翻译成**人话错误**（指去 DBA 清单）⇒ ⇒ ⇒ **不静默跳过** ✓

## ⚠️ **类型名必须带 schema**

PG 车道（`scripts/pytest_pg.sh`）的迁移**跑在隔离 schema 里**
（`tests/alembic/pg_iso.py` ⇒ URL 带 `options=-csearch_path=<schema>`）
⇒ ⇒ ⇒ **`search_path` 里没有 `public`** ⇒ ⇒ ⇒ 不带 schema 的 `vector`
**解析不到** ⇒ ⇒ ⇒ 迁移报 `type "vector" does not exist`（2026-12-17 实测：
PG 车道 19 条用例红）。

⇒ ⇒ ⇒ 本迁移**动态查扩展所在 schema**（`pg_extension.extnamespace`）
⇒ ⇒ ⇒ DDL 里写成 `<schema>.vector` ⇒ ⇒ ⇒ 与 `search_path` 无关 ✓
⇒ ⇒ ⇒ ⚠️ 扩展装在**非 public** 的 schema 时同样成立 ✓ ⇒ ⇒ ⇒
查的是 `pg_extension`（不是硬编码 `public`）。

## ⚠️ **为什么走「临时列」而不是一步 `USING NULL::vector`**

`USING NULL::vector` 会**静默丢数据**。本仓虽然 `document_chunks` 是 0 行
（2026-12-17 实测）且**没有任何代码写这一列**（全仓零写入路径），
但迁移是**要在别人库上跑的** ⇒ ⇒ ⇒ 数据安全不能靠「我们这边恰好是空的」。

⇒ ⇒ ⇒ 三步走（实测每步都成立 · `pcs` 库 2026-12-17）：

1. `ADD COLUMN embedding_vector_tmp real[]`（临时列）
2. `UPDATE … SET embedding_vector_tmp = ARRAY(SELECT jsonb_array_elements_text(embedding_vector)::real)`
   ⇒ ⇒ ⇒ **JSONB 数组 ⇒ `real[]`**（PG 没有 `jsonb → real[]` 的 cast ⇒ 用
   `jsonb_array_elements_text` 逐元素转）
   ⇒ ⇒ ⇒ ⚠️ **子查询不能写在 `ALTER … USING` 里**（PG 限制）⇒ ⇒ ⇒ 必须借临时列
3. `ALTER COLUMN embedding_vector TYPE <schema>.vector USING embedding_vector_tmp`
   ⇒ ⇒ ⇒ `real[] → vector` 是 pgvector 自带的**赋值 cast**（`castcontext='a'`）✓
   ⇒ ⇒ ⇒ `NULL` 行 ⇒ `NULL::<schema>.vector` ✓

⇒ ⇒ ⇒ 迁移完 `DROP COLUMN embedding_vector_tmp`。

⚠️ **反向（downgrade）不需要临时列**：`vector → text → jsonb` 两步都是 PG 的
**I/O 转换**（实测 `v::text::jsonb` ⇒ `[1.5, 2, 3]` ✓）⇒ ⇒ ⇒ 一条 `ALTER` 即可。

## 幂等

- 升级前先查 `pg_type.typname` ⇒ 若已是 `vector` ⇒ **直接返回**（不动表）
- `ADD COLUMN IF NOT EXISTS` / `DROP COLUMN IF EXISTS` ⇒ 中途失败可重跑
- `CREATE EXTENSION IF NOT EXISTS` ⇒ 扩展已装时是空操作 ✓

## Revision

`revision = p10_028`，`down_revision = p10_027`（当前 head）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_028"
down_revision = "p10_027"
branch_labels = None
depends_on = None

_TABLE = "document_chunks"
_COLUMN = "embedding_vector"
_TMP_COLUMN = "embedding_vector_tmp"
#: 与 ORM 侧逐字一致（`app/models/system.py::DocumentChunk.embedding_vector`）。
_COMMENT = "pgvector 向量（维度不锁）"


def _column_udt(conn) -> str:
    """当前列的**类型名**（`jsonb` / `vector` / …）。

    ⚠️ **用 `pg_type.typname` 而不是 `atttypid::regtype::text`** ——
    后者在 `search_path` 里**没有该 schema** 时会打成 `public.vector`
    ⇒ ⇒ ⇒ 幂等判断（`== "vector"`）就永远不成立 ⇒ ⇒ ⇒ 会重复 ALTER。
    ⇒ ⇒ ⇒ `typname` 永远是不带 schema 的裸名 ✓。
    """
    return conn.execute(
        sa.text(
            "SELECT t.typname FROM pg_attribute a "
            "JOIN pg_type t ON t.oid = a.atttypid "
            "WHERE a.attrelid = 'document_chunks'::regclass "
            "AND a.attname = :col AND NOT a.attisdropped"
        ),
        {"col": _COLUMN},
    ).scalar()


def _vector_schema(conn) -> str | None:
    """`vector` 类型所在 schema（扩展的 schema）· 没有则 `None`。

    ⚠️ **不硬编码 `public`** —— 查 `pg_extension.extnamespace` ⇒ 扩展装在哪个
    schema 就用哪个 ⇒ ⇒ ⇒ 与 `search_path` 无关（PG 车道的隔离 schema 场景）。
    """
    return conn.execute(
        sa.text(
            "SELECT n.nspname FROM pg_extension e "
            "JOIN pg_namespace n ON n.oid = e.extnamespace "
            "WHERE e.extname = 'vector'"
        )
    ).scalar()


def _ensure_vector_extension(conn) -> str:
    """确保 `vector` 扩展可用 ⇒ 返回它所在 schema。

    ⚠️ **失败不静默** ⇒ ⇒ ⇒ 翻译成指去 DBA 清单的人话错误。
    """
    try:
        conn.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
    except Exception as exc:  # noqa: BLE001 —— 要把底层原因带给人看
        raise RuntimeError(
            "建不了 pgvector 扩展 ⇒ ⇒ ⇒ 迁移没法把列改成 `vector` "
            "⇒ ⇒ ⇒ 请执行 docs/adr/signatures/dba-pgvector-install-request.md "
            "的 DBA 清单（`CREATE EXTENSION vector` 需 superuser）"
            f" ⇒ ⇒ ⇒ 底层错误：{exc}"
        ) from exc
    schema = _vector_schema(conn)
    if schema is None:
        raise RuntimeError(
            "`CREATE EXTENSION vector` 跑完了但 `pg_extension` 里查不到 "
            "⇒ ⇒ ⇒ 扩展被建到了别处或被回滚 ⇒ ⇒ ⇒ 请人工查一下。"
        )
    return schema


def upgrade() -> None:
    """JSONB ⇒ `vector`（**不加 typmod**）。"""
    conn = op.get_bind()
    udt = _column_udt(conn)
    if udt == "vector":
        # 已经改过了（重跑 / 别的库先改过）⇒ ⇒ ⇒ 不动表。
        return
    if udt != "jsonb":
        raise RuntimeError(
            f"{_TABLE}.{_COLUMN} 的当前类型是 {udt!r}，既不是 jsonb 也不是 vector "
            "⇒ ⇒ ⇒ 本迁移只认这两种 ⇒ ⇒ ⇒ 请人工确认后再改。"
        )

    schema = _ensure_vector_extension(conn)
    vector_type = f"{schema}.vector"

    op.execute(
        sa.text(
            f"ALTER TABLE {_TABLE} ADD COLUMN IF NOT EXISTS {_TMP_COLUMN} real[]"
        )
    )
    op.execute(
        sa.text(
            f"UPDATE {_TABLE} SET {_TMP_COLUMN} = "
            f"ARRAY(SELECT jsonb_array_elements_text({_COLUMN})::real) "
            f"WHERE {_COLUMN} IS NOT NULL"
        )
    )
    op.execute(
        sa.text(
            f"ALTER TABLE {_TABLE} ALTER COLUMN {_COLUMN} "
            f"TYPE {vector_type} USING {_TMP_COLUMN}"
        )
    )
    op.execute(sa.text(f"ALTER TABLE {_TABLE} DROP COLUMN IF EXISTS {_TMP_COLUMN}"))
    op.alter_column(_TABLE, _COLUMN, comment=_COMMENT, existing_comment="pgvector 落库后转 vector")


def downgrade() -> None:
    """`vector` ⇒ JSONB（走 PG 的 I/O 转换：`vector → text → jsonb`）。"""
    conn = op.get_bind()
    udt = _column_udt(conn)
    if udt == "jsonb":
        return
    op.execute(
        sa.text(
            f"ALTER TABLE {_TABLE} ALTER COLUMN {_COLUMN} TYPE jsonb "
            f"USING {_COLUMN}::text::jsonb"
        )
    )
    op.alter_column(_TABLE, _COLUMN, comment="pgvector 落库后转 vector", existing_comment=_COMMENT)
