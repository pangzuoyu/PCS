"""p10_038：给 `pms_items` 加 `spec_json` 列（PMS 完整导入组件明细）.

## 为什么

PMS 导入需要保留每个管道等级的组件明细与 P-T 组合；索引由明细实时生成，
不落库。存量手工条目用空对象表示无明细。

## Revision

`revision = p10_038`，`down_revision = p10_037`。
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "p10_038"
down_revision = "p10_037"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add `pms_items.spec_json` column."""
    op.add_column(
        "pms_items",
        sa.Column(
            "spec_json",
            JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
            comment="等级明细（组件/PT 等；索引由明细实时生成）",
        ),
    )


def downgrade() -> None:
    """Drop `pms_items.spec_json` column."""
    op.drop_column("pms_items", "spec_json")
