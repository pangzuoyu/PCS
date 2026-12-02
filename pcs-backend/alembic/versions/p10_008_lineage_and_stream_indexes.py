"""p10_008：两处**缺索引**的聚合查询（TODO-143）。

## 为什么

P9B-4 体验批 T2 的整批评审 Minor #1 / #2（2026-11-11 登记）：

| # | 列 | 谁在扫它 | 缺了会怎样 |
|---|---|---|---|
| 1 | `streams.upstream_stream_id` | `StreamService.reference_counts` 的「下游物流数」聚合 | ⇒ ⇒ ⇒ **每次列表请求全表扫 `streams`** |
| 2 | `data_lineage.source_ref_type` + `source_ref_id` | 物流血缘 Tab 的「按源引用查」（`LineageTracker.by_source_ref`）| ⇒ ⇒ ⇒ **每次开 Tab 扫 `data_lineage` 全表** ⇒ ⇒ ⇒ 而这张表**只增不删** ⇒ ⇒ ⇒ ⇒ 越用越慢 |

⇒ ⇒ ⇒ 两条都**只加索引** ⇒ ⇒ ⇒ **零数据改动** ⇒ ⇒ ⇒ 存量行不需要回填。

## 索引形状

| 索引 | 表 | 列 | 为什么是**复合**的 |
|---|---|---|---|
| `ix_streams_upstream_stream_id` | `streams` | `upstream_stream_id` | 单列（聚合是 `WHERE upstream_stream_id = ?` 的分组计数）|
| `ix_data_lineage_source_ref` | `data_lineage` | `source_ref_type`, `source_ref_id` | 查询**两个列一起**给（`source_ref_type = ? AND source_ref_id = ?`）⇒ ⇒ ⇒ 只索引其中一列 ⇒ ⇒ ⇒ 另一列仍要过滤 ⇒ ⇒ ⇒ ⇒ 索引没被用上 |

⚠️ 命名遵循仓里的 `NAMING_CONVENTION`（`ix_%(column_0_label)s`）
⇒ ⇒ ⇒ `index=True` 的单列索引自动叫 `ix_streams_upstream_stream_id`
⇒ ⇒ ⇒ 复合索引**必须显式命名**（否则会用首列生成名字 ⇒ 与人读的语义不符）。

## Revision

`revision = p10_008`，`down_revision = p10_007`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_008"
down_revision = "p10_007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """加两个索引（**只加索引** ⇒ ⇒ ⇒ 零数据改动 ⇒ ⇒ ⇒ 存量行不用回填）。"""
    op.create_index(
        "ix_streams_upstream_stream_id",
        "streams",
        ["upstream_stream_id"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "ix_data_lineage_source_ref",
        "data_lineage",
        ["source_ref_type", "source_ref_id"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    """反向：删两个索引（**顺序与 upgrade 一致**）。"""
    op.drop_index("ix_data_lineage_source_ref", table_name="data_lineage", if_exists=True)
    op.drop_index("ix_streams_upstream_stream_id", table_name="streams", if_exists=True)
