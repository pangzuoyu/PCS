"""p10_015：批 Q —— 计算结果表的**基准大气压快照列**（TODO-269）

## 为什么

批 M 给 `streams` / `stream_state_points` 加了快照列 `atmosphere_pa`
（迁移 `p10_014`）⇒ ⇒ ⇒ **写入时钉死基准** ⇒ ⇒ ⇒ 事后改项目 BEDD 气压
**不再让历史行含义静默漂移**。

但 `psychro_results` / `cooling_tower_results`（**P6-2 Task 18 的结果表**）
**没有**这一列 ⇒ ⇒ ⇒ 同一项目在改 BEDD 气压前后算出来的两行
**基准不同** ⇒ ⇒ ⇒ 行**不自解释**（看不出这行是用哪个基准算的）。

⇒ 本迁移给两张表各加一列 **`atmosphere_pa`（Float · 可空）** ——
**该行结果的基准大气压** ⇒ ⇒ ⇒ 写入路径**服务端钉死**。

## ⚠️ 为什么**两张表同批**（用户裁决）

`psychro_results` 与 `cooling_tower_results` 是**同一族**结果表
（同为 CONFIG 类计算、同为 `finalize_calc_record` 收口）⇒ ⇒ ⇒
只加一张 ⇒ ⇒ ⇒ **口径分裂**（同一个项目、同一批计算、两张表两个基准）
⇒ ⇒ ⇒ **不可接受** ⇒ ⇒ ⇒ 同批加。

## ⚠️ 为什么**可空**

存量行**本来就没有「当次用的基准」这个事实** ⇒ ⇒ ⇒ 硬填一个值就是
**编造历史** ⇒ ⇒ ⇒ 列**可空** ⇒ ⇒ ⇒ 语义在应用层：

- `NULL` = 该行**未钉死**（存量行 / 绕过服务的裸写）⇒ 读时回落
  「项目当前基准」（= 迁移前的行为 ⇒ **零行为变化**）；
- 非 `NULL` = 该行**自带基准** ⇒ 读时用**它自己**的基准。

## ⚠️ 存量行的回填**不在本迁移里**

回填 = 「把**迁移时刻**的项目当前基准写进存量行」+「重算 record_hash」
⇒ ⇒ ⇒ 它需要**逐项目**解析 `bedd_json` ⇒ ⇒ ⇒ **迁移里不能 import app 代码**
⇒ ⇒ ⇒ 回填做成**独立的幂等脚本**
（`scripts/backfill_calc_results_atmosphere_pa.py`）⇒ ⇒ ⇒
列在每个环境上线前跑一次（见 `docs/deploy-prerequisites.md`）。

⚠️ **本迁移还会让存量行的 `record_hash` 过期** ⇒ ⇒ ⇒ 因为
`compute_record_hash` 遍历**全部**列（除 PK 与生命周期列）
⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 哈希载荷变了 ⇒ ⇒ ⇒ 回填脚本里**必须**一并
`backfill_record_hash`（否则首次 STALE_RESOLVED 会误报 `hash_changed`）。

## Revision

`revision = p10_015`，`down_revision = p10_014`（批 M 的尾）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_015"
down_revision = "p10_014"
branch_labels = None
depends_on = None

#: 加列的两张表（PSYCHRO / COOL_TOWER 计算结果表 —— 同一族）。
_TABLES: tuple[str, ...] = ("psychro_results", "cooling_tower_results")

#: 列注释（与 ORM 的 `comment=` **逐字相同** ⇒ ⇒ ⇒ DB 元数据不漂；
#: ⚠️ `alembic check` **不比注释** ⇒ ⇒ ⇒ 只能自己写 ⇒ ⇒ ⇒ 靠棘轮比对）。
_COMMENT = "该行结果的基准大气压 Pa（写入时钉死）"


def upgrade() -> None:
    """给两张表加 `atmosphere_pa`（Float · 可空）+ 列注释。"""
    # ⚠️ **列类型必须用 `sa.`** ⇒ ⇒ ⇒ `op.Column` **不存在**
    # ⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒ **迁移在真库上直接 AttributeError**
    # ⇒ ⇒ ⇒ 而**单测照绿**（内存 SQLite 从 ORM metadata 建表 ⇒ 不碰迁移）
    # ⇒ ⇒ ⇒ 迁移必须**真跑一次**（`tests/alembic/test_p10_015_*.py` 有运行时棘轮）。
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
