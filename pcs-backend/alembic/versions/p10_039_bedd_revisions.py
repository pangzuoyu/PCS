"""p10_039: create bedd_revisions table (BEDD import/manual revision approval)."""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_039"
down_revision = "p10_038"
branch_labels = None
depends_on = None

JSONB = postgresql.JSONB(astext_type=sa.Text())

_recordsignstatus_enum = postgresql.ENUM(
    "DRAFT", "IN_APPROVAL", "CHECKED", "CHECK_REJECTED", "STALE",
    "CHANGE_PENDING", "CHANGED", "REVERSAL_PENDING", "OBSOLETE",
    name="recordsignstatus",
    create_type=False,
)


def upgrade() -> None:
    """Create bedd_revisions table and indexes."""
    op.create_table(
        "bedd_revisions",
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False,
                  comment="项目内递增版本号"),
        sa.Column("document_json", JSONB, nullable=False,
                  comment="BEDD 文档快照"),
        sa.Column("base_version_no", sa.Integer(), nullable=True,
                  comment="创建时的生效版本号；空=兼容旧 bedd_json"),
        sa.Column("change_summary_json", JSONB, nullable=False,
                  comment="与基线相比的变化项"),
        sa.Column("source_type", sa.String(length=20), nullable=False,
                  comment="MANUAL / IMPORT"),
        sa.Column("source_filename", sa.String(length=255), nullable=True),
        sa.Column("source_format", sa.String(length=10), nullable=True),
        sa.Column("source_extract_json", JSONB, nullable=True,
                  comment="未映射原文与解析告警"),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True,
                  comment="批准并发布到 projects.bedd_json 的时间"),
        # === RecordMixin ===
        sa.Column("tag_number", sa.String(length=50), nullable=True),
        sa.Column(
            "sign_status", _recordsignstatus_enum, nullable=False,
            server_default=sa.text("'DRAFT'::recordsignstatus"),
            comment="记录门禁 9 态（SUP-007 §3.1）",
        ),
        sa.Column("record_hash", sa.String(length=64), nullable=False),
        sa.Column("approval_step", sa.Integer(), nullable=True),
        sa.Column("approval_depth", sa.Integer(), nullable=False),
        sa.Column("approval_role", sa.String(length=30), nullable=True),
        sa.Column("approval_chain_snapshot", JSONB, nullable=True),
        sa.Column("locked_by_deliverable", sa.Boolean(), nullable=False),
        sa.Column("change_pending_since", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_resolved_by", sa.String(length=64), nullable=True),
        sa.Column("change_resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_abandoned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("change_abandoned_reason", sa.String(length=500), nullable=True),
        sa.Column("obsoleted_reason", sa.String(length=200), nullable=True),
        sa.Column("obsoleted_by", sa.Uuid(), nullable=True),
        sa.Column("obsoleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("obsoleted_via_deliverable_id", sa.Uuid(), nullable=True),
        sa.Column("reversal_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reversal_requested_by", sa.Uuid(), nullable=True),
        sa.Column("reversal_reason", sa.String(length=500), nullable=True),
        sa.Column("reversal_approved_by", sa.Uuid(), nullable=True),
        sa.Column("reversal_approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stale_resolution_path", sa.String(length=30), nullable=True),
        sa.Column("hash_changed", sa.Boolean(), nullable=True,
                  server_default=sa.text("FALSE")),
        sa.Column("changed_fields", JSONB, nullable=True),
        # === declared_attr FK 列 ===
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        # === TimestampMixin ===
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"],
            name="fk_bedd_revisions_project_id_projects",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.workspace_id"],
            name="fk_bedd_revisions_workspace_id_workspaces",
        ),
        sa.PrimaryKeyConstraint("revision_id", name="pk_bedd_revisions"),
        sa.UniqueConstraint(
            "project_id", "version_no", name="uq_bedd_revisions_project_version"
        ),
    )
    op.create_index("ix_bedd_revisions_project_id", "bedd_revisions", ["project_id"],
                    if_not_exists=True)
    op.create_index("ix_bedd_revisions_workspace_id", "bedd_revisions", ["workspace_id"],
                    if_not_exists=True)
    op.create_index("ix_bedd_revisions_sign_status", "bedd_revisions", ["sign_status"],
                    if_not_exists=True)
    op.create_index("ix_bedd_revisions_created_at", "bedd_revisions", ["created_at"],
                    if_not_exists=True)


def downgrade() -> None:
    """Drop bedd_revisions table and indexes."""
    op.drop_index("ix_bedd_revisions_created_at", table_name="bedd_revisions", if_exists=True)
    op.drop_index("ix_bedd_revisions_sign_status", table_name="bedd_revisions", if_exists=True)
    op.drop_index("ix_bedd_revisions_workspace_id", table_name="bedd_revisions", if_exists=True)
    op.drop_index("ix_bedd_revisions_project_id", table_name="bedd_revisions", if_exists=True)
    op.drop_table("bedd_revisions", if_exists=True)
