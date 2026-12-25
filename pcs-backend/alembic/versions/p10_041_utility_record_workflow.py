"""p10_041: add RecordMixin columns to utility_heat_exchange / utility_energy_summary."""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "p10_041"
down_revision = "p10_040"
branch_labels = None
depends_on = None

JSONB = postgresql.JSONB(astext_type=sa.Text())

_recordsignstatus_enum = postgresql.ENUM(
    "DRAFT", "IN_APPROVAL", "CHECKED", "CHECK_REJECTED", "STALE",
    "CHANGE_PENDING", "CHANGED", "REVERSAL_PENDING", "OBSOLETE",
    name="recordsignstatus",
    create_type=False,
)

_TABLES = ("utility_heat_exchange", "utility_energy_summary")


def upgrade() -> None:
    """Add workflow + audit columns to utility tables."""
    for table in _TABLES:
        op.add_column(table, sa.Column("tag_number", sa.String(length=50), nullable=True,
                      comment="位号/管道号，终身唯一；piping_results 用 line_no 此处留空"))
        op.add_column(table, sa.Column(
            "sign_status", _recordsignstatus_enum, nullable=False,
            server_default=sa.text("'DRAFT'::recordsignstatus"),
            comment="记录门禁 9 态（SUP-007 §3.1）",
        ))
        op.add_column(table, sa.Column(
            "record_hash", sa.String(length=64), nullable=False,
            server_default=sa.text("''"),
            comment="SHA-256，数值规范化舍入 6 位有效数字，仅设计参数参与；未计算时空串",
        ))
        op.add_column(table, sa.Column("approval_step", sa.Integer(), nullable=True,
                      comment="IN_APPROVAL 当前步骤(1-based)"))
        op.add_column(table, sa.Column(
            "approval_depth", sa.Integer(), nullable=False,
            server_default=sa.text("1"),
            comment="该记录类型批准深度快照(1-4)，默认最低 1",
        ))
        op.add_column(table, sa.Column("approval_role", sa.String(length=30), nullable=True,
                      comment="当前待批角色 ApprovalRole"))
        op.add_column(table, sa.Column("approval_chain_snapshot", JSONB, nullable=True,
                      comment="提交送审时冻结的批准链"))
        op.add_column(table, sa.Column(
            "locked_by_deliverable", sa.Boolean(), nullable=False,
            server_default=sa.text("false"),
            comment="已被 APPROVED 的交付物绑定（=已对外生效）；变更单批准时写 True",
        ))
        op.add_column(table, sa.Column("change_pending_since", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("change_resolved_by", sa.String(length=64), nullable=True))
        op.add_column(table, sa.Column("change_resolved_at", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("change_abandoned_at", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("change_abandoned_reason", sa.String(length=500),
                      nullable=True))
        op.add_column(table, sa.Column("obsoleted_reason", sa.String(length=200), nullable=True))
        op.add_column(table, sa.Column("obsoleted_by", sa.Uuid(), nullable=True))
        op.add_column(table, sa.Column("obsoleted_at", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("obsoleted_via_deliverable_id", sa.Uuid(),
                      nullable=True,
                      comment="已绑定记录经 RECORD_CANCELLATION 变更单弃用"))
        op.add_column(table, sa.Column("reversal_requested_at", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("reversal_requested_by", sa.Uuid(), nullable=True))
        op.add_column(table, sa.Column("reversal_reason", sa.String(length=500), nullable=True))
        op.add_column(table, sa.Column("reversal_approved_by", sa.Uuid(), nullable=True))
        op.add_column(table, sa.Column("reversal_approved_at", sa.DateTime(timezone=True),
                      nullable=True))
        op.add_column(table, sa.Column("stale_resolution_path", sa.String(length=30),
                      nullable=True,
                      comment="STALE 后走的重算路径（CIA 审计）"))
        op.add_column(table, sa.Column("hash_changed", sa.Boolean(), nullable=True,
                      server_default=sa.text("false"),
                      comment="record_hash 相对上版是否实质变化"))
        op.add_column(table, sa.Column("changed_fields", JSONB, nullable=True,
                      comment="实质变化字段清单（6 位规范化后仍发散的字段）"))
        op.add_column(table, sa.Column("created_by", sa.Uuid(), nullable=True))
        op.create_index(f"ix_{table}_sign_status", table, ["sign_status"],
                        if_not_exists=True)


def downgrade() -> None:
    """Drop workflow + audit columns from utility tables."""
    for table in reversed(_TABLES):
        op.drop_index(f"ix_{table}_sign_status", table_name=table, if_exists=True)
        for col in (
            "created_by", "changed_fields", "hash_changed", "stale_resolution_path",
            "reversal_approved_at", "reversal_approved_by", "reversal_reason",
            "reversal_requested_by", "reversal_requested_at",
            "obsoleted_via_deliverable_id", "obsoleted_at", "obsoleted_by",
            "obsoleted_reason", "change_abandoned_reason", "change_abandoned_at",
            "change_resolved_at", "change_resolved_by", "change_pending_since",
            "locked_by_deliverable", "approval_chain_snapshot", "approval_role",
            "approval_depth", "approval_step", "record_hash", "sign_status",
            "tag_number",
        ):
            op.drop_column(table, col)
