"""p10_016：批 S2j —— TODO-271：`merkel_integral` 的**落库口径**（用户裁决 D1-A / D2-乙 / D3-甲）

## 为什么

`cooling_tower_results.merkel_integral` 这一列**一直是客户端手填**
⇒ ⇒ ⇒ 与批 Q「落库行**服务端钉死**基准（`atmosphere_pa`）」的口径**不一致**
⇒ ⇒ ⇒ 而且**无法审计**：库里既没有 `merkel_integral` 的**入参**
（`t1_c` / `t2_c` / `ia_kj_kg` / `l_g_ratio`），也没有**基准来源**
（`PROJECT_BEDD` vs `STANDARD`）⇒ ⇒ ⇒ 事后没人能答
「这一行的 KaV/L 是拿哪个基准、哪组入参算出来的」。

⇒ **用户裁决（2026-12-10）**：

| 裁决点 | 选定 | 本迁移对应 |
|---|---|---|
| **D1** 落库形态 | **A · 加 4 列存入参** | `cooling_tower_results` 加 4 列 |
| **D2** 手填路径 | **乙 · 先算后填** | 入参落库 ⇒ 服务端**重算 + 校验**（不一致 ⇒ 409）|
| **D3** 基准来源 | **甲 · 一起落** | 两张表各加 `atmosphere_source` |

## ⚠️ 为什么列**可空**

存量行**本来就没有「入参」这个事实** ⇒ ⇒ ⇒ 硬填一个值就是**编造历史**
⇒ ⇒ ⇒ 列**可空** ⇒ ⇒ ⇒ 语义在应用层：

- `NULL` = 该行**没有入参**（存量行 / 绕过服务的裸写）⇒ 读时回落；
- 非 `NULL` = 该行**自带入参** ⇒ 服务端可重算 ⇒ 可校验。

## ⚠️ 为什么 `merkel_integral` **不在本迁移里改**

本迁移**只加列** ⇒ ⇒ ⇒ `merkel_integral` 的**语义**（服务端重算 + 校验）
由**应用层**（`save_cool_tower_result` / `update_cool_tower_result`）落地
⇒ ⇒ ⇒ 迁移**不 import app 代码**（老库重跑行为不变）。

## ⚠️ 存量行的 `record_hash` 会过期

`compute_record_hash` 遍历**全部**列（除 PK 与生命周期列）⇒ ⇒ ⇒
**加列** ⇒ ⇒ ⇒ 存量行的哈希载荷变了 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED
会**误报** `hash_changed` ⇒ ⇒ ⇒ 回填脚本里**必须**一并
`backfill_record_hash`（脚本 `scripts/backfill_calc_results_atmosphere_source.py`）。

## ⚠️ 存量行的 `merkel_integral` **填不了**

存量行**没有入参** ⇒ ⇒ ⇒ 无法重算 ⇒ ⇒ ⇒ 只能留原值（手填值）
⇒ ⇒ ⇒ 回填脚本要**说清「填不了」的比例** ⇒ ⇒ ⇒ 这是**已知的口径差**
（与批 M / 批 Q 的「基准口径差」同族）。

## Revision

`revision = p10_016`，`down_revision = p10_015`（批 Q 的尾）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_016"
down_revision = "p10_015"
branch_labels = None
depends_on = None

#: **Merkel 的 4 个入参**（落库 ⇒ 服务端可重算 ⇒ 可校验客户端传值）。
#: ⚠️ **列注释必须与 ORM 的 `comment=` 逐字相同** ⇒ ⇒ ⇒ `alembic check`
#: **不比注释** ⇒ ⇒ ⇒ 只能自己写棘轮比对（见
#: `tests/alembic/test_p10_016_merkel_inputs_atmosphere_source.py`）。
_MERKEL_COLUMNS: tuple[tuple[str, str], ...] = (
    ("merkel_t1_c", "Merkel 入参 t1_c（进水温度 ℃）"),
    ("merkel_t2_c", "Merkel 入参 t2_c（出水温度 ℃）"),
    ("merkel_ia_kj_kg", "Merkel 入参 ia_kj_kg（空气焓 kJ/kg 干空气）"),
    ("merkel_l_g_ratio", "Merkel 入参 l_g_ratio（水气比 L/G，无量纲）"),
)

#: 基准来源列（**两张表同批** ⇒ 口径一致 ⇒ 用户裁决 D3-甲）。
_ATMOSPHERE_SOURCE_COMMENT = "该行结果的基准大气压来源（PROJECT_BEDD / STANDARD）"


def upgrade() -> None:
    """加 4 个 Merkel 入参列 + 两张表的 `atmosphere_source` 列。"""
    # ⚠️ **列类型必须用 `sa.`** ⇒ ⇒ ⇒ `op.Column` **不存在**
    # ⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒ **迁移在真库上直接 AttributeError**
    # ⇒ ⇒ ⇒ 而**单测照绿**（内存 SQLite 从 ORM metadata 建表 ⇒ 不碰迁移）
    # ⇒ ⇒ ⇒ 迁移必须**真跑一次**（`tests/alembic/test_p10_016_*.py` 有运行时棘轮）。
    for name, comment in _MERKEL_COLUMNS:
        op.add_column(
            "cooling_tower_results",
            sa.Column(name, sa.Float(), nullable=True),
        )
        op.execute(
            f"COMMENT ON COLUMN cooling_tower_results.{name} "
            f"IS $pcs${comment}$pcs$;"
        )

    for table in ("psychro_results", "cooling_tower_results"):
        op.add_column(
            table,
            sa.Column("atmosphere_source", sa.String(16), nullable=True),
        )
        op.execute(
            f"COMMENT ON COLUMN {table}.atmosphere_source "
            f"IS $pcs${_ATMOSPHERE_SOURCE_COMMENT}$pcs$;"
        )


def downgrade() -> None:
    """删列（⚠️ **入参会丢** ⇒ ⇒ ⇒ 降级后存量行**无法重算** `merkel_integral`）。"""
    for table in ("psychro_results", "cooling_tower_results"):
        op.drop_column(table, "atmosphere_source")
    for name, _comment in _MERKEL_COLUMNS:
        op.drop_column("cooling_tower_results", name)
