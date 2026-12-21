"""p10_036：streams 增补能流 / 焓流率 / 摩尔密度列.

## 为什么

物流导入（Excel 单工作表转置模板、PRO/II `.out`）需要承接：
- `energy_flow_mw`（MW，Excel ENERGY / PRO/II ENTHALPY）
- `enthalpy_flow_kw`（kW，Excel Enthalpy(kW)）
- `molar_density`（kmol/m³，Excel Molar Density）

## Revision

`revision = p10_036`，`down_revision = p10_035`。
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_036"
down_revision = "p10_035"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """加 3 列（全部 nullable）."""
    op.add_column(
        "streams",
        sa.Column(
            "energy_flow_mw",
            sa.Float(),
            nullable=True,
            comment="物流能流（总焓流率）MW",
        ),
    )
    op.add_column(
        "streams",
        sa.Column(
            "enthalpy_flow_kw",
            sa.Float(),
            nullable=True,
            comment="物流焓流率 kW",
        ),
    )
    op.add_column(
        "streams",
        sa.Column(
            "molar_density",
            sa.Float(),
            nullable=True,
            comment="摩尔密度 kmol/m³",
        ),
    )


def downgrade() -> None:
    """反向：删 3 列."""
    op.drop_column("streams", "molar_density")
    op.drop_column("streams", "enthalpy_flow_kw")
    op.drop_column("streams", "energy_flow_mw")
