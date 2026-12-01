"""Sprint 2：状态机快照字段.

- record_change_snapshots.snapshot_status：ADR-0024 V3.3 引入
  ACTIVE/CONSUMED/ABANDONED；nullable=True 不破坏 P0 老快照。
- equipment_type_codes.project_id 已在 P0 baseline（dd47298c9c38）实现，
  作为复合 PK 的一部分；本迁移不再添加。
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "p1_sprint2_state_machine"
down_revision: str | None = "p1sprint1_checklist_schema_upgrade"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """record_change_snapshots 补 snapshot_status 字段（P1 Sprint2 / ADR-0024 V3.3）.

    步骤：
    - snapshot_status varchar(20) NULL：ACTIVE/CONSUMED/ABANDONED 三态
    - 索引：ix_record_change_snapshots_snapshot_status

    不做：equipment_type_codes.project_id 已在 P0 baseline 实现（复合 PK 一部分），
    本迁移不重复添加。

    业务：state machine 快照引入生命周期三态 — ACTIVE 当前生效 /
    CONSUMED 已应用下游 / ABANDONED 撤销放弃；nullable 不破坏 P0 老快照。
    """
    op.add_column(
        "record_change_snapshots",
        sa.Column(
            "snapshot_status",
            sa.String(length=20),
            nullable=True,
            comment="ADR-0024：ACTIVE/CONSUMED/ABANDONED",
        ),
    )
    op.create_index(
        "ix_record_change_snapshots_snapshot_status",
        "record_change_snapshots",
        ["snapshot_status"], if_not_exists=True,
    )


def downgrade() -> None:
    """record_change_snapshots 删 snapshot_status 字段 + 索引（P1 Sprint2 逆向）.

    步骤：
    - DROP INDEX ix_record_change_snapshots_snapshot_status
    - DROP COLUMN snapshot_status

    业务：与 upgrade 互逆；snapshot_status 3 态字段（DRAFT/PENDING/APPROVED，
    ADR-0024）+ 索引清理。
    """
    op.drop_index(
        "ix_record_change_snapshots_snapshot_status",
        table_name="record_change_snapshots", if_exists=True,
    )
    op.drop_column("record_change_snapshots", "snapshot_status")