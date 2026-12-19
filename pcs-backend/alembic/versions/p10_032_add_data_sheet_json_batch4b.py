"""p10_032：批 4b 铺开 —— 3 张结果表加 `data_sheet_json` 列（`TODO-026`）

## 为什么

`p10_031` 已给 4 张表试点了「**可空 JSONB 列 + 契约字段 + 白名单**」这个
模板（客户端透传容器 ⇒ 服务端逐字落库 ⇒ **不组装**）。

⇒ ⇒ ⇒ 本迁移把**同一模板**套到剩下 3 张有 DICT 数据表章节 + 有载体端点的表：

| 表 | DICT 出处 | 顶层键 | 载体端点 |
|---|---|---|---|
| `restriction_results` | SUP-013 §2.1 | 7 | `POST /restriction/calculate` |
| `cv_results` | SUP-004 §2.1 | 19 | `POST /cv/calculate` |
| `pump_results` | SUP-006 §2.1 | 18 | `POST /pump/calc-chain` |

⚠️ **结构名 ≠ 列名**：列名统一 `data_sheet_json`（ALL-003 V3.3 §3.1 的
列↔结构映射表），结构名分别是
`restriction_orifice_datasheet_json` / `valve_data_sheet_json` /
`turbine_data_sheet_json` ⇒ ⇒ ⇒ **一列多结构**是常态 ⇒ 登记在
`docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`。

## ⚠️ 为什么**可空**（存量行 = NULL）

存量行**本来就没有「这张数据表」这个事实** ⇒ ⇒ ⇒ 硬填一个值就是
**编造历史** ⇒ ⇒ ⇒ 列**可空** ⇒ ⇒ ⇒ 语义：`NULL` = 该行**没带**数据表。

## ⚠️ 本迁移**只加列**

- **不改任何既有列**（不改类型 / 不改 nullable / 不改默认值）⇒ ⇒ ⇒ 存量行
  的既有内容**零变化**；
- **不回填**（没有值可回填 —— 新列存量一律 NULL）；
- **不 import app 代码**（app 以后改了 ⇒ ⇒ ⇒ 迁移行为跟着变 ⇒ ⇒ ⇒ 老库重跑
  就变了）⇒ ⇒ ⇒ 凡是需要 app 代码的事都放**脚本**。

## ⚠️ 加列会让存量行的 `record_hash` **过期** ⇒ ⇒ ⇒ 必须回填

`compute_record_hash` 遍历**全部**列（除 PK 与生命周期列）⇒ ⇒ ⇒ 加列
⇒ ⇒ ⇒ 存量行的哈希载荷**变了** ⇒ ⇒ ⇒ 库里存的 `record_hash` 与重算值不符
⇒ ⇒ ⇒ 首次 `STALE_RESOLVED` 会**误报** `hash_changed`
⇒ ⇒ ⇒ 回填做成**独立的幂等脚本**
（`scripts/backfill_data_sheet_json_record_hash.py`）⇒ ⇒ ⇒
每个环境上线前跑一次（见 `docs/deploy-prerequisites.md`）。

⚠️ **3 张表里有 2 张在 CIA 扫描集里**：`VesselResult` / `CvResult` /
`PumpResult` 都在 `app/services/cia_engine.py::_CIA_SCAN_CLASSES`
（`SOURCE_MODULE_SPECS` 的 8 个来源模块 + `PipingResult`）
⇒ ⇒ ⇒ CIA 的比对基准是 `change_diff_json["hash"]`（= `_compute_hash(record)`，
**含全部非 PK 列**）⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 存量行的基准哈希也过期
⇒ ⇒ ⇒ **回填脚本一并刷新基线**（否则首轮 CIA 扫描会把存量行**误标 STALE**）。
（`restriction_results` **不在** CIA 扫描集 ⇒ 只刷 `record_hash`。）

## Revision

`revision = p10_032`，`down_revision = p10_031`（批 4b 试点的尾）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "p10_032"
down_revision = "p10_031"
branch_labels = None
depends_on = None

#: 加列的 3 张表 ⇒ 列注释（与 ORM 的 `comment=` **逐字相同**）。
#:
#: ⚠️ `alembic check` **不比注释** ⇒ ⇒ ⇒ 只能自己写 ⇒ ⇒ ⇒ 靠 ORM↔迁移
#: 人工逐字核对（改 `alembic/versions/*` 后**必须**核 —— bug-137 同族）。
_COMMENTS: dict[str, str] = {
    "restriction_results": (
        "PCS-DICT-007-SUP-013 §2.1 restriction_orifice_datasheet_json（客户端透传）"
    ),
    "cv_results": (
        "PCS-DICT-007-SUP-004 §2.1 valve_data_sheet_json（客户端透传）"
    ),
    "pump_results": (
        "PCS-DICT-007-SUP-006 §2.1 turbine_data_sheet_json（客户端透传）"
    ),
}


def upgrade() -> None:
    """给 3 张表各加一列 `data_sheet_json`（JSONB · 可空）+ 列注释。"""
    # ⚠️ **列类型必须用 `sa.` / `postgresql.`** ⇒ ⇒ ⇒ `op.Column` **不存在**
    # ⇒ ⇒ ⇒ 写 `op.Column(...)` ⇒ ⇒ ⇒ **迁移在真库上直接 AttributeError**
    # ⇒ ⇒ ⇒ 而**单测照绿**（内存 SQLite 从 ORM metadata 建表 ⇒ 不碰迁移）
    # ⇒ ⇒ ⇒ 迁移必须**真跑一次**。
    for table, comment in _COMMENTS.items():
        op.add_column(
            table,
            sa.Column("data_sheet_json", postgresql.JSONB(), nullable=True),
        )
        op.execute(
            f"COMMENT ON COLUMN {table}.data_sheet_json IS $pcs${comment}$pcs$;"
        )


def downgrade() -> None:
    """删 3 列（**已写入的数据表内容会丢** ⇒ ⇒ ⇒ 降级不可逆）。"""
    for table in _COMMENTS:
        op.drop_column(table, "data_sheet_json")
