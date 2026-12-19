"""p10_033：`equipment_list` 加 `equipment_status_before_obsolete` 列（`TODO-339`）.

## 为什么

来源 `OBSOLETE` ⇒ 设备联动 `equipment_status='D'`（拆除）；人工恢复端点
（`RESTORE_FROM_OBSOLETE`）需要回填**作废前**的生命周期取值（`N`/`E`/`M`/`F`），
不能长期停在 `D`。

## 口径

- 列可空：存量已作废行没有原值 ⇒ `NULL` ⇒ 恢复端点保持现状（留 `D`）；
- 只加列，不改既有列、不回填；
- 不 import app 代码。

## Revision

`revision = p10_033`，`down_revision = p10_032`。
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "p10_033"
down_revision = "p10_032"
branch_labels = None
depends_on = None

_COMMENT = (
    "来源作废联动把 equipment_status 覆写为 D 前保存的原值；"
    "人工恢复端点回填（TODO-339）"
)


def upgrade() -> None:
    """给 equipment_list 加原值列（可空 String(1)）+ 列注释."""
    op.add_column(
        "equipment_list",
        sa.Column("equipment_status_before_obsolete", sa.String(1), nullable=True),
    )
    op.execute(
        "COMMENT ON COLUMN equipment_list.equipment_status_before_obsolete "
        f"IS $pcs${_COMMENT}$pcs$;"
    )


def downgrade() -> None:
    """删列（原值信息丢失 ⇒ 降级不可逆）."""
    op.drop_column("equipment_list", "equipment_status_before_obsolete")
