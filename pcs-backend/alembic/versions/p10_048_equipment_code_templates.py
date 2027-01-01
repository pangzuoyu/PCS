"""p10_048: add equipment numbering template tables.

公司级 equipment_code_templates + 项目级 project_equipment_code_configs。
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_048"
down_revision = "p10_047"


def upgrade() -> None:
    op.create_table(
        "equipment_code_templates",
        sa.Column("template_id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("asset_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("template_name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("format_definition_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
        sa.Column("version", sa.String(50), nullable=False, server_default="1"),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True),
            nullable=False, server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(timezone=True),
            nullable=True, server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "template_name", name="uq_equipment_code_templates_template_name",
        ),
    )
    op.create_foreign_key(
        "fk_equipment_code_templates_asset_id_config_assets",
        "equipment_code_templates", "config_assets",
        ["asset_id"], ["asset_id"],
    )
    op.create_index(
        "ix_equipment_code_templates_status",
        "equipment_code_templates",
        ["status"],
        if_not_exists=True,
    )

    op.create_table(
        "project_equipment_code_configs",
        sa.Column("config_id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("source_template_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("config_name", sa.String(100), nullable=False),
        sa.Column("format_definition_json", sa.JSON(), nullable=False),
        sa.Column("snapshot_json", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True),
            nullable=False, server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(timezone=True),
            nullable=True, server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "project_id", "config_name",
            name="uq_project_equipment_code_config",
        ),
    )
    op.create_foreign_key(
        "fk_project_equipment_code_configs_project_id_projects",
        "project_equipment_code_configs", "projects",
        ["project_id"], ["project_id"],
    )
    op.create_foreign_key(
        "fk_project_equipment_code_configs_source_template_id",
        "project_equipment_code_configs", "equipment_code_templates",
        ["source_template_id"], ["template_id"],
    )
    op.create_index(
        "ix_project_equipment_code_configs_project_id",
        "project_equipment_code_configs",
        ["project_id"],
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_project_equipment_code_configs_project_id",
        table_name="project_equipment_code_configs",
        if_exists=True,
    )
    op.drop_table("project_equipment_code_configs", if_exists=True)
    op.drop_index(
        "ix_equipment_code_templates_status",
        table_name="equipment_code_templates",
        if_exists=True,
    )
    op.drop_table("equipment_code_templates", if_exists=True)
