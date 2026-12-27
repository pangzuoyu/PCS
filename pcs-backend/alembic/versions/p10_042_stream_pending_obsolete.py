"""p10_042：streams 增补待审作废字段.

非 DRAFT 物流作废改为先提交校审：记录作废原因与提交前状态，
审批通过后转 OBSOLETE，驳回时恢复原状态。

`revision = p10_042`，`down_revision = p10_041`。
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_042"
down_revision = "p10_041"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add pending obsolete columns."""
    op.add_column(
        "streams",
        sa.Column(
            "pending_obsolete_reason",
            sa.String(length=500),
            nullable=True,
            comment="待审作废原因",
        ),
    )
    op.add_column(
        "streams",
        sa.Column(
            "pending_obsolete_from_status",
            sa.String(length=32),
            nullable=True,
            comment="提交作废校审前的 sign_status，驳回时恢复",
        ),
    )


def downgrade() -> None:
    """Drop pending obsolete columns."""
    op.drop_column("streams", "pending_obsolete_from_status")
    op.drop_column("streams", "pending_obsolete_reason")
