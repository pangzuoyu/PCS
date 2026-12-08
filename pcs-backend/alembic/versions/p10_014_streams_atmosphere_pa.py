"""p10_014：批 M —— 基准大气压**快照列**（TODO-264）

## 为什么

批 L 落地了「基准大气压取项目 BEDD 气压」（`app/services/atmosphere.py`），
但**基准存在 `projects.bedd_json` 里 ⇒ 事后可改** ⇒ ⇒ ⇒
**历史存量 `streams.press`（MPaG 表压）的含义静默漂移**
（同一个数在改之前 / 之后代表不同的绝对压力）。

⇒ 本迁移给两行类型各加一列 **`atmosphere_pa`（Float · 可空）** ——
**该行 `press` 的基准大气压** ⇒ ⇒ ⇒ **写入时钉死**（快照）
⇒ ⇒ ⇒ 事后改 BEDD 气压**不再改动任何已落库行的含义**。

## ⚠️ 为什么**可空**（而不是 NOT NULL + 默认值）

存量行**本来就没有「当次用的基准」这个事实** ⇒ ⇒ ⇒ 硬填一个值
（标准大气压 / 项目当前基准）就是**编造历史** ⇒ ⇒ ⇒
所以列**可空** ⇒ ⇒ ⇒ **语义在应用层**：

- `NULL` = 该行**未钉死**（存量行 / 绕过服务的裸写）⇒ 读时回落
  「项目当前基准」（= 迁移前的行为 ⇒ **零行为变化**）；
- 非 `NULL` = 该行**自带基准** ⇒ 读时用**它自己**的基准。

## ⚠️ 存量行的回填**不在本迁移里**

回填 = 「把**迁移时刻**的项目当前基准写进存量行」⇒ ⇒ ⇒
它需要**逐项目**解析 `bedd_json` ⇒ ⇒ ⇒ **迁移里不能 import app 代码**
（app 以后改了 ⇒ 迁移行为跟着变 ⇒ 老库重跑就变了）
⇒ ⇒ ⇒ 回填做成**独立的幂等脚本**（`scripts/backfill_atmosphere_pa.py`，
用 `app/services/atmosphere.py` 的**唯一真源**）⇒ ⇒ ⇒
列在每个环境上线前跑一次（见 `docs/deploy-prerequisites.md`）。

## Revision

`revision = p10_014`，`down_revision = p10_013`（批 L 的尾）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_014"
down_revision = "p10_013"
branch_labels = None
depends_on = None

#: 加列的两张表（物流 + 状态点 —— 两者的 `press` 同为 MPaG 表压）。
_TABLES: tuple[str, ...] = ("streams", "stream_state_points")

#: 列注释（与 ORM 的 `comment=` **逐字相同** ⇒ ⇒ ⇒ DB 元数据不漂；
#: ⚠️ `alembic check` **不比注释** ⇒ ⇒ ⇒ 只能自己写 ⇒ ⇒ ⇒ 靠棘轮比对）。
_COMMENT = "该行 press(MPaG) 的基准大气压 Pa（写入时钉死）"


def upgrade() -> None:
    """给两张表加 `atmosphere_pa`（Float · 可空）+ 列注释。"""
    # ⚠️ **列类型必须用 `sa.`** ⇒ ⇒ ⇒ `op.Column` **不存在**
    # ⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒ **迁移在真库上直接 AttributeError**
    # ⇒ ⇒ ⇒ 而**单测照绿**（内存 SQLite 从 ORM metadata 建表 ⇒ 不碰迁移）
    # ⇒ ⇒ ⇒ 迁移必须**真跑一次**（`tests/alembic/test_p10_014_*.py` 有运行时棘轮）。
    for table in _TABLES:
        op.add_column(
            table,
            sa.Column("atmosphere_pa", sa.Float(), nullable=True),
        )
        op.execute(
            f"COMMENT ON COLUMN {table}.atmosphere_pa IS $pcs${_COMMENT}$pcs$;"
        )


def downgrade() -> None:
    """删两列（**快照值会丢** ⇒ ⇒ ⇒ 降级后历史行退回「项目当前基准」）。"""
    for table in _TABLES:
        op.drop_column(table, "atmosphere_pa")
