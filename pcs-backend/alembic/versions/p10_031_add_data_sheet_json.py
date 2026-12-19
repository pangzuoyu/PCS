"""p10_031：批 4b —— 4 张结果表加 `data_sheet_json` 列（TODO-026 · B4-3 试点）

## 为什么

`PCS-DICT-007` 给 9 个模块定义了**数据表子结构**（设备数据表的 JSON 形态），
但**服务端从不解释它** —— 全仓唯一的 `data_sheet_json`（`cooling_tower_results`
那一列）是**客户端透传**：客户端送什么，服务端逐字落什么。

⇒ ⇒ ⇒ 试点这 4 张表的**形状** = **可空 JSONB 列 + 契约字段 + 白名单**
⇒ ⇒ ⇒ **不做「服务端按 DICT 组装」**（那是另一个功能：会造值）。

试点 4 类（B4-3 人裁：先做 4~6 类试点验证模板，再铺开）：

| 表 | DICT 出处 | 顶层键 |
|---|---|---|
| `filtration_results` | §9.1 | 7 |
| `cost_est_results` | SUP-014 §2.1 | 7 |
| `sep_equip_results` | 第八部分 | 6 |
| `vessel_results` | 第二部分 §2.2 | 9 |

⚠️ **`vessel_results` 只覆盖卧式/立式容器**（DICT §2.2）⇒ 板式塔 §2.3 /
填料塔 / 球罐 / 反应器的顶层键集**不同** ⇒ ⇒ ⇒ 铺开批另立模型。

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

⚠️ **`vessel_results` 还有第二处影响**：`VesselResult` 在 CIA 扫描集里
（`app/services/cia_engine.py::_CIA_SCAN_CLASSES`）⇒ ⇒ ⇒ CIA 的比对基准
是 `change_diff_json["hash"]`（= `_compute_hash(record)`，**含全部非 PK 列**）
⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 存量行的基准哈希也过期 ⇒ ⇒ ⇒ **回填脚本一并刷新基线**
（否则首轮 CIA 扫描会把存量行**误标 STALE**）。

## Revision

`revision = p10_031`，`down_revision = p10_030`（批 4a 的尾）。
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "p10_031"
down_revision = "p10_030"
branch_labels = None
depends_on = None

#: 加列的 4 张表 ⇒ 列注释（与 ORM 的 `comment=` **逐字相同**）。
#:
#: ⚠️ `alembic check` **不比注释** ⇒ ⇒ ⇒ 只能自己写 ⇒ ⇒ ⇒ 靠 ORM↔迁移
#: 人工逐字核对（改 `alembic/versions/*` 后**必须**核 —— bug-137 同族）。
_COMMENTS: dict[str, str] = {
    "filtration_results": (
        "PCS-DICT-007 第九部分 §9.1 filtration_data_sheet_json（客户端透传）"
    ),
    "cost_est_results": (
        "PCS-DICT-007-SUP-014 §2.1 cost_estimate_json（客户端透传）"
    ),
    "sep_equip_results": (
        "PCS-DICT-007 第八部分 sep_equip_data_sheet_json（客户端透传）"
    ),
    "vessel_results": (
        "PCS-DICT-007 第二部分 §2.2 vessel_data_sheet_json（客户端透传）"
    ),
}


def upgrade() -> None:
    """给 4 张表各加一列 `data_sheet_json`（JSONB · 可空）+ 列注释。"""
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
    """删 4 列（**已写入的数据表内容会丢** ⇒ ⇒ ⇒ 降级不可逆）。"""
    for table in _COMMENTS:
        op.drop_column(table, "data_sheet_json")
