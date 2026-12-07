"""p10_012：版本序列三处落地（批 I · TODO-255 / 256 / 257）

## 三件事

| # | 变更 | 为什么 |
|---|---|---|
| ① | `projects.version_sequence_special_suffixes`（JSONB）| SUP-004 §3.5「特殊后缀 如 R（Demolition P&IDs）」⇒ 批 I 的 rev 序列器要**挂后缀**（`AR` / `1R` / `1AR`）⇒ ⇒ ⇒ 得有地方存 |
| ② | `deliverables.version_description`（VARCHAR(200)）| SUP-004 §4.1：交付物侧**两张表都要** `version_description` ⇒ ⇒ ⇒ PCS 只在版本侧有（那列叫 `description`，早于 SUP-004）⇒ ⇒ ⇒ 交付物侧补一列 |
| ③ | `deliverables.void_note`（TEXT）| 用户 2026-12-07 裁决 **D-1**：作废**不产生 X 版** ⇒ ⇒ ⇒ 作废信息（原因 / 操作人 / 时间）写在这里 ⇒ ⇒ ⇒ 零版本行、审计可追 |

## ⚠️ ④ **数据订正**（本迁移最要紧的一段）

`projects.version_sequence_allowed_purposes` 存的是**旧词表**
（`DRAFT` / `PUBLISHED` / `CHANGE_NOTICE`）⇒ ⇒ ⇒ 而批 I 让这一列**开始有消费者**
（不在列表里的目的 ⇒ 409）⇒ ⇒ ⇒ **不订正的话，所有历史项目的每一次签发都会被拒**。

⇒ ⇒ ⇒ 凡是**含有 13 值词表之外**元素的列表 ⇒ **整体置 NULL**（= 不限制）
⇒ ⇒ ⇒ **不是**逐元素过滤（那会留下一个「看起来合法、其实语义不对」的残值）。

⚠️ **置 NULL 而不是就地替换**：旧词表**在 13 值里没有对应物**（`DRAFT` 早于
`VersionPurpose` 词表）⇒ ⇒ ⇒ 任何自动映射都是**编造** ⇒ ⇒ ⇒ 宁可「不限制」
（回到批 I 之前的行为）也不要给一个假约束。

## Revision

`revision = p10_012`，`down_revision = p10_011`（批 H 的尾）。
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "p10_012"
down_revision = "p10_011"
branch_labels = None
depends_on = None

#: 13 值 `VersionPurpose`（与 `app/schemas/deliverable_write.py` **逐字相同**）
VERSION_PURPOSES = (
    "INTER_DISCIPLINE_CHECK",
    "INTERNAL_REVIEW",
    "CUSTOMER_REVIEW",
    "RE_CUSTOMER_REVIEW",
    "ISSUED_FOR_DESIGN",
    "ISSUED_FOR_PURCHASE",
    "ISSUED_FOR_CONSTRUCTION",
    "ISSUED_FOR_USE",
    "ISSUED_FOR_BID",
    "ISSUED_FOR_CHANGE",
    "AS_BUILT",
    "INFORMATION_ONLY",
    "VOID",
)


def upgrade() -> None:
    """加三列 + 把旧词表的 `allowed_purposes` 置 NULL。"""
    # ⚠️ **列类型必须用 `sa.`** ⇒ ⇒ ⇒ `op.Column` **不存在**（`op` 只有
    # `add_column` / `drop_column` …）⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒
    # **迁移在真库上直接 AttributeError**（单测是内存 SQLite **从 ORM metadata 建表**
    # ⇒ ⇒ ⇒ **不碰迁移** ⇒ ⇒ ⇒ 迁移写错也会全绿 —— 迁移必须**真跑一次**）。
    op.add_column(
        "projects",
        sa.Column("version_sequence_special_suffixes", JSONB, nullable=True),
    )
    op.add_column(
        "deliverables",
        sa.Column("version_description", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "deliverables",
        sa.Column("void_note", sa.Text, nullable=True),
    )
    # ⚠️ **列注释**（与 ORM `comment=` **逐字相同**）⇒ ⇒ ⇒ 迁移里也写上
    # ⇒ ⇒ ⇒ DB 元数据与 ORM 一致（`alembic check` 不比注释 ⇒ ⇒ ⇒ 只能自己写）。
    op.execute(
        "COMMENT ON COLUMN projects.version_sequence_special_suffixes IS "
        "$pcs$特殊后缀列表（如 ['R']）· 空 = 不带后缀$pcs$;"
    )
    op.execute(
        "COMMENT ON COLUMN deliverables.version_description IS "
        "$pcs$当前版本的版本说明（SUP-004 §4.1 version_description）$pcs$;"
    )
    op.execute(
        "COMMENT ON COLUMN deliverables.void_note IS "
        "$pcs$作废附记（作废不产生版本行 ⇒ 原因写这里）$pcs$;"
    )

    # ⚠️ **旧词表 ⇒ 置 NULL**（否则「开始消费」= 所有历史项目全被拒）
    allowed = ", ".join(f"'{p}'" for p in VERSION_PURPOSES)
    op.execute(
        f"""
        UPDATE projects
           SET version_sequence_allowed_purposes = NULL
         WHERE version_sequence_allowed_purposes IS NOT NULL
           AND EXISTS (
                 SELECT 1
                   FROM jsonb_array_elements_text(version_sequence_allowed_purposes) AS e(value)
                  WHERE e.value NOT IN ({allowed})
               )
        """
    )


def downgrade() -> None:
    """删三列。

    ⚠️ **旧词表的数据回不来**（它已被置 NULL）⇒ ⇒ ⇒ 降级后
    `allowed_purposes` 是「不限制」⇒ ⇒ ⇒ 这是**回滚的固有代价**，
    不在降级路径里编造（编造 = 给一个假约束）。
    """
    op.drop_column("deliverables", "void_note")
    op.drop_column("deliverables", "version_description")
    op.drop_column("projects", "version_sequence_special_suffixes")
