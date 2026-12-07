"""p10_013：批 J —— 版本序列配置三项 + `version_description` 改名（TODO-255/246/247 批）

## 四件事

| # | 变更 | 为什么 |
|---|---|---|
| ① | `projects.version_sequence_name`（VARCHAR(50)）| SUP-004 §3.5「序列名称」⇒ **纯标识**（默认 `STANDARD`）⇒ 消费者 = `GET /projects/{id}/version-sequence` 回显端点（批 I 的教训：**写而不读 = 死配置**）|
| ② | `projects.version_sequence_enable_as_built`（BOOLEAN）| SUP-004 §3.5「是否启用As-built」⇒ 消费者 = 签发闸 409 `VERSION_AS_BUILT_DISABLED` |
| ③ | `projects.version_sequence_enable_information_only`（BOOLEAN）| SUP-004 §3.5「是否启用Information Only」⇒ 消费者 = 签发闸 409 `VERSION_INFORMATION_ONLY_DISABLED` |
| ④ | `deliverable_versions.description` ⇒ **`version_description`**（**RENAME**，不改类型）| SUP-004 §4.3（版本表字段名 `version_description`）+ 用户裁决 **D-6**（2026-12-08）⇒ ⇒ ⇒ 与交付物侧 `deliverables.version_description`（批 I 加的）同名 |

## ⚠️ 为什么 ①②③ **可空**（而不是 NOT NULL + server_default）

⇒ ⇒ ⇒ **可空 + `None` = 默认值** ⇒ ⇒ ⇒ 存量行**行为与迁移前完全一致**
（迁移只加列 ⇒ 没有「默认 false」的存量数据 ⇒ 若给 NOT NULL DEFAULT false
⇒ ⇒ ⇒ **竣工版与信息参考版会被静默关掉** ⇒ ⇒ ⇒ 那是**回归**）。

⇒ ⇒ ⇒ 读点（`ProjectSequenceConfig.from_project`）把 `None` 翻译成
「默认值」（`True` / `"STANDARD"`）⇒ ⇒ ⇒ **语义在应用层，不在数据层**。

## ⚠️ 为什么 ④ 是 `RENAME COLUMN` 而不是「加列 + 拷数据 + 删列」

`RENAME COLUMN` **保数据、保类型、保索引/约束** ⇒ ⇒ ⇒ 一条语句、零拷贝
⇒ ⇒ ⇒ 而「加列 + 拷 + 删」要动两次数据 ⇒ ⇒ ⇒ 且中途失败会留半截状态。

⚠️ **降级是同一个 `RENAME` 回去** ⇒ ⇒ ⇒ 数据**不丢**（不像 `p10_012`
那个把旧词表置 NULL 的数据订正**不可逆**）。

## Revision

`revision = p10_013`，`down_revision = p10_012`（批 I 的尾）。
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_013"
down_revision = "p10_012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """加三列（可空）+ 把版本表的 `description` 改名。"""
    # ⚠️ **列类型必须用 `sa.`** ⇒ ⇒ ⇒ `op.Column` **不存在**
    # ⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒ **迁移在真库上直接 AttributeError**
    # ⇒ ⇒ ⇒ 而**单测照绿**（内存 SQLite 从 ORM metadata 建表 ⇒ 不碰迁移）
    # ⇒ ⇒ ⇒ 迁移必须**真跑一次**（`tests/alembic/test_p10_013_*.py` 有运行时棘轮）。
    op.add_column(
        "projects",
        sa.Column("version_sequence_name", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "projects",
        sa.Column("version_sequence_enable_as_built", sa.Boolean, nullable=True),
    )
    op.add_column(
        "projects",
        sa.Column(
            "version_sequence_enable_information_only", sa.Boolean, nullable=True
        ),
    )
    # ⚠️ **列注释**（与 ORM `comment=` **逐字相同**）⇒ ⇒ ⇒ `alembic check`
    # ⇒ ⇒ ⇒ **不比注释** ⇒ ⇒ ⇒ 只能自己写 ⇒ ⇒ ⇒ DB 元数据不漂。
    op.execute(
        "COMMENT ON COLUMN projects.version_sequence_name IS "
        "$pcs$版本序列名称（SUP-004 §3.5 · 默认 STANDARD）$pcs$;"
    )
    op.execute(
        "COMMENT ON COLUMN projects.version_sequence_enable_as_built IS "
        "$pcs$是否启用竣工版（SUP-004 §3.5 · 默认 true）$pcs$;"
    )
    op.execute(
        "COMMENT ON COLUMN projects.version_sequence_enable_information_only IS "
        "$pcs$是否启用信息参考版（SUP-004 §3.5 · 默认 true）$pcs$;"
    )

    # ⚠️ **改名**（用户裁决 D-6）⇒ 保数据、保类型。
    op.execute(
        "ALTER TABLE deliverable_versions "
        "RENAME COLUMN description TO version_description"
    )


def downgrade() -> None:
    """把版本表列名改回去 + 删三列（**数据不丢**）。"""
    op.execute(
        "ALTER TABLE deliverable_versions "
        "RENAME COLUMN version_description TO description"
    )
    op.drop_column("projects", "version_sequence_enable_information_only")
    op.drop_column("projects", "version_sequence_enable_as_built")
    op.drop_column("projects", "version_sequence_name")
