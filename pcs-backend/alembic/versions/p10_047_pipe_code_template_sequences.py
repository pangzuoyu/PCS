"""p10_047: add pipe_code_template_sequences counter table.

公司级模板回退生成管道编号时，计数器从 template_id 独立计数，
避免把 template_id 写入 project_pipe_code_sequences.config_id 触发项目配置外键违反。
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_047"
down_revision = "p10_046"


def upgrade() -> None:
    op.create_table(
        "pipe_code_template_sequences",
        sa.Column("template_id", sa.Uuid(), nullable=False),
        sa.Column("scope_key", sa.String(length=50), nullable=False),
        sa.Column("next_value", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(
            ["template_id"],
            ["pipe_code_templates.template_id"],
            name="fk_pipe_code_template_sequences_template_id",
        ),
        sa.PrimaryKeyConstraint(
            "template_id",
            "scope_key",
            name="pk_pipe_code_template_sequences",
        ),
    )


def downgrade() -> None:
    op.drop_table("pipe_code_template_sequences", if_exists=True)
