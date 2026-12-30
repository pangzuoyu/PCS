"""p10_046: create aace_class4_estimates table.

AACE Class 4 全投资估算 + 风险概率分析（项目级）落库表。
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_046"
down_revision = "p10_045"


def upgrade() -> None:
    op.create_table(
        "aace_class4_estimates",
        sa.Column("estimate_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("exchange_rate", sa.Float(), nullable=False),
        sa.Column("base_total", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("p50_total", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("p85_total", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("record_hash", sa.String(length=64), nullable=False),
        sa.Column("input_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("result_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"],
            name="fk_aace_class4_estimates_project_id",
        ),
        sa.PrimaryKeyConstraint("estimate_id"),
    )
    op.create_index(
        "ix_aace_class4_estimates_project_id",
        "aace_class4_estimates",
        ["project_id"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("ix_aace_class4_estimates_project_id", table_name="aace_class4_estimates", if_exists=True)
    op.drop_table("aace_class4_estimates", if_exists=True)
