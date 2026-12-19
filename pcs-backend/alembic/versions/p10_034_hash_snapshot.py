"""p10_034：无血缘来源模块加 `hash_snapshot` 扫描基线列（`TODO-336`）.

## 为什么

`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` 没有 `data_lineage` 基线，
`HEAT` 的无源流路径（HTRI 无源流 / 重量估算）同样没有 ⇒ CIA 哈希扫描
判不出 STALE（`TODO-306` / `TODO-336`，裁决：加 hash 快照列）。

## 口径

- 列可空：存量行无基线 ⇒ `NULL` ⇒ 扫描首扫播种当前内容哈希（不判 STALE）；
- 存 `compute_content_hash`（排除 sign_status/时间戳/工作流列）⇒ 状态流转
  不会造成假 STALE；
- 列本身排除在 `record_hash` / `content_hash` / `_compute_hash` 之外 ⇒
  加列不使既有哈希漂移；
- 只加列，不回填；不 import app 代码。

## Revision

`revision = p10_034`，`down_revision = p10_033`。
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_034"
down_revision = "p10_033"
branch_labels = None
depends_on = None

_TABLES = (
    "cv_results",
    "cooling_tower_results",
    "psychro_results",
    "open_channel_results",
    "heat_results",
)

_COMMENT = (
    "CIA 扫描基线快照（内容哈希 compute_content_hash；无血缘模块用，TODO-336）"
)


def upgrade() -> None:
    """5 张结果表加可空 String(64) 快照列 + 列注释."""
    for table in _TABLES:
        op.add_column(
            table,
            sa.Column("hash_snapshot", sa.String(64), nullable=True),
        )
        op.execute(
            f"COMMENT ON COLUMN {table}.hash_snapshot IS $pcs${_COMMENT}$pcs$;"
        )


def downgrade() -> None:
    """删列（随访快照信息丢失 ⇒ 降级不可逆）."""
    for table in _TABLES:
        op.drop_column(table, "hash_snapshot")
