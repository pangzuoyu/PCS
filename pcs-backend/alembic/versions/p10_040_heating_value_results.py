"""p10_040: create heating_value_results table (COMMON gas heating value save/approval)."""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_040"
down_revision = "p10_039"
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
    """Create heating_value_results table and indexes."""
    op.create_table(
        "heating_value_results",
        sa.Column("heating_value_id", sa.Uuid(), nullable=False),
        sa.Column("hash_snapshot", sa.String(length=64), nullable=True),
        sa.Column("standard_profile_code", sa.String(length=16), nullable=False,
                  comment="标准档（默认 GPSA_FIG_23_2）"),
        sa.Column("calc_type", sa.String(length=32), nullable=False,
                  comment="计算类型（GAS_HEATING_VALUE）"),
        sa.Column("excess_air_pct", sa.Float(), nullable=True,
                  comment="过量空气百分比"),
        sa.Column("feed_mw_kg_per_kmol", sa.Float(), nullable=True,
                  comment="进料平均分子量 kg/kmol"),
        sa.Column("hhv_mj_per_sm3", sa.Float(), nullable=True,
                  comment="高位热值 MJ/sm³"),
        sa.Column("hhv_btu_per_scf", sa.Float(), nullable=True,
                  comment="高位热值 BTU/SCF"),
        sa.Column("lhv_mj_per_sm3", sa.Float(), nullable=True,
                  comment="低位热值 MJ/sm³"),
        sa.Column("lhv_btu_per_scf", sa.Float(), nullable=True,
                  comment="低位热值 BTU/SCF"),
        sa.Column("stoichiometric_air_sm3_per_sm3", sa.Float(), nullable=True,
                  comment="化学计量空气 sm³ 空气/sm³ 燃料"),
        sa.Column("flue_gas_sm3_per_sm3", sa.Float(), nullable=True,
                  comment="完全燃烧烟气 sm³ 烟气/sm³ 燃料"),
        sa.Column("flue_gas_mw_kg_per_kmol", sa.Float(), nullable=True,
                  comment="烟气平均分子量 kg/kmol"),
        sa.Column("flue_gas_composition", JSONB, nullable=True,
                  comment="烟气体积分数"),
        sa.Column("formula_ref", JSONB, nullable=True,
                  comment="CAS → 数据来源标记"),
        sa.Column("input_json", JSONB, nullable=True,
                  comment="入参（compositions/excess_air_pct）"),
        sa.Column("output_json", JSONB, nullable=True,
                  comment="出参（计算结果完整快照）"),
        # === TaggedRecordMixin ===
        sa.Column("tag_number", sa.String(length=50), nullable=False),
        # === RecordMixin ===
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
            name="fk_heating_value_results_project_id_projects",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.workspace_id"],
            name="fk_heating_value_results_workspace_id_workspaces",
        ),
        sa.PrimaryKeyConstraint("heating_value_id", name="pk_heating_value_results"),
        sa.UniqueConstraint(
            "project_id", "tag_number",
            name="uq_heating_value_results_tag_per_project",
        ),
    )
    op.create_index("ix_heating_value_results_project_id", "heating_value_results",
                    ["project_id"], if_not_exists=True)
    op.create_index("ix_heating_value_results_workspace_id", "heating_value_results",
                    ["workspace_id"], if_not_exists=True)
    op.create_index("ix_heating_value_results_sign_status", "heating_value_results",
                    ["sign_status"], if_not_exists=True)
    op.create_index("ix_heating_value_results_created_at", "heating_value_results",
                    ["created_at"], if_not_exists=True)


def downgrade() -> None:
    """Drop heating_value_results table and indexes."""
    op.drop_index("ix_heating_value_results_created_at",
                  table_name="heating_value_results", if_exists=True)
    op.drop_index("ix_heating_value_results_sign_status",
                  table_name="heating_value_results", if_exists=True)
    op.drop_index("ix_heating_value_results_workspace_id",
                  table_name="heating_value_results", if_exists=True)
    op.drop_index("ix_heating_value_results_project_id",
                  table_name="heating_value_results", if_exists=True)
    op.drop_table("heating_value_results", if_exists=True)
