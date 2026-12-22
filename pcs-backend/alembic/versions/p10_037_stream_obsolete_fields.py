"""p10_037：streams 增补作废元数据列.

## 为什么

物流作废走 `StateMachineService.transition(OBSOLETE)`，该分支会写
`obsoleted_at / obsoleted_by / obsoleted_reason`。Stream 未继承 RecordMixin，
此前没有这三列 ⇒ 赋值为瞬态属性、`refresh` 后丢失。

## Revision

`revision = p10_037`，`down_revision = p10_036`。
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_037"
down_revision = "p10_036"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """加 3 列（全部 nullable）."""
    op.add_column(
        "streams",
        sa.Column(
            "obsoleted_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="作废时间",
        ),
    )
    op.add_column(
        "streams",
        sa.Column(
            "obsoleted_by",
            sa.Uuid(),
            nullable=True,
            comment="作废操作人 ID",
        ),
    )
    op.add_column(
        "streams",
        sa.Column(
            "obsoleted_reason",
            sa.String(length=500),
            nullable=True,
            comment="作废原因",
        ),
    )
    # 存量导入物流回填默认「设计工况」状态点（新导入由 commit 路径创建）
    op.execute(
        """
        INSERT INTO stream_state_points (
            state_point_id, stream_id, state_label, case_type,
            temp, press, atmosphere_pa, phase, vapor_fraction,
            mass_flow, composition_json, record_hash, source_type, created_at
        )
        SELECT
            gen_random_uuid(), s.stream_id, '设计工况', 'NORMAL',
            s.temp, s.press, s.atmosphere_pa, s.phase, s.vapor_fraction,
            s.mass_flow, s.composition_json, '', s.source_type, now()
        FROM streams s
        WHERE s.source IN ('SIM_IMPORT', 'EXCEL')
          AND s.temp IS NOT NULL
          AND s.press IS NOT NULL
          AND s.phase IS NOT NULL
          AND s.phase IN ('VAPOR', 'LIQUID', 'MIXED', 'SOLID')
          AND s.mass_flow IS NOT NULL
          AND s.composition_json IS NOT NULL
          AND NOT EXISTS (
              SELECT 1 FROM stream_state_points sp
              WHERE sp.stream_id = s.stream_id
          )
        ON CONFLICT (stream_id, case_type, state_label) DO NOTHING
        """
    )


def downgrade() -> None:
    """反向：删 3 列（回填的状态点保留，属业务数据）."""
    op.drop_column("streams", "obsoleted_reason")
    op.drop_column("streams", "obsoleted_by")
    op.drop_column("streams", "obsoleted_at")
