"""p10_035：CIA 扫描 / 最新基线查询索引（批 R3 · #15/#16）.

## 为什么

- `LineageTracker.latest_baseline_many` 按 `record_type + record_id IN (...)`
  取最新带 hash 的血缘行（`row_number()` 窗口）⇒ 无复合索引会扫大量行；
- 增量扫描按 `data_lineage(record_type, record_id, occurred_at >= since)`
  做 `EXISTS` 过滤 ⇒ 同样需要复合索引。

## 索引形状

`ix_data_lineage_record_latest` on
`(record_type, record_id, occurred_at, lineage_id)`：前缀覆盖过滤与分窗排序。

## Revision

`revision = p10_035`，`down_revision = p10_034`。
"""

from __future__ import annotations

from alembic import op

revision = "p10_035"
down_revision = "p10_034"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_data_lineage_record_latest",
        "data_lineage",
        ["record_type", "record_id", "occurred_at", "lineage_id"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_data_lineage_record_latest",
        table_name="data_lineage",
        if_exists=True,
    )
