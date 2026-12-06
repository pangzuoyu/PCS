"""p10_009：`sim_imports.template_version`（TODO-034 · Excel 模板版本管理）。

## 为什么

TODO-034：**旧模板导入会静默缺列 / 多列丢数据** ⇒ ⇒ ⇒ 导入时要能判断
「这个文件是**哪一版**模板」⇒ ⇒ ⇒ 版本号必须**落库**（可审计）
⇒ ⇒ ⇒ 「这条导入当时用的是哪版模板」⇒ 事后能查。

⚠️ **为什么不放请求体**：版本必须**来自文件本身** ⇒ ⇒ ⇒ 否则用户可以
声称一个与文件无关的版本 ⇒ ⇒ ⇒ 校验就失去意义。
⇒ 文件里的「模板信息」sheet（A1=`template_version`，B1=版本号）⇒ parser 读出 ⇒ 落库。

## 列形状

| 列 | 类型 | 可空 | 说明 |
|---|---|---|---|
| `template_version` | `VARCHAR(50)` | ✅ | **None = 存量文件没标版本**（不猜、不默认成 1）|

⚠️ **PRO/II 导入恒为 None**（PRO/II 没有 Excel 模板文件）⇒ ⇒ ⇒ 列必须**可空**。

## Revision

`revision = p10_009`，`down_revision = p10_008`（当前 head）。
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "p10_009"
down_revision = "p10_008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """加一列（**可空** ⇒ ⇒ ⇒ 存量行不用回填 ⇒ ⇒ ⇒ 零数据改动）。"""
    op.add_column(
        "sim_imports",
        sa.Column("template_version", sa.String(length=50), nullable=True),
    )


def downgrade() -> None:
    """反向：删列。"""
    op.drop_column("sim_imports", "template_version")
