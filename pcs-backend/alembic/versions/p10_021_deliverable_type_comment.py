"""p10_021：`deliverables.deliverable_type` 的**列注释**改成「指向唯一词表」（TODO-291 #8）。

## 为什么（TODO-291 #8 · 裁决「以代码为准」）

`deliverables.deliverable_type` 的列注释（全量 schema 迁移 `dd47298c9c38` 写的）
是**一份抄出来的清单**：

```
DeliverableType：PIPE_LIST/EQUIP_LIST/CALC_BOOK/PUMP_DATASHEET/PSV_DATASHEET/
HEAT_DATASHEET/VESSEL_DATASHEET/UTIL_SUMMARY/CHANGE_NOTICE/CUSTOM_REPORT
```

⇒ 里面有 **`CALC_BOOK`** —— 代码里**从来没有**这个值（代码用 `CALCULATION_BOOK`）
⇒ ⇒ ⇒ **笔误**；而 `EQUIP_DATASHEET` / `PURCHASE_LIST`（**代码与 P0 spec 都有的**）
又**漏了** ⇒ ⇒ ⇒ 清单**两头都不准**。

⇒ 处置：清单**不再抄第二遍** ⇒ ⇒ ⇒ 列注释改成**指向唯一词表**
（`app/core/enums.py::DeliverableType`）⇒ ⇒ ⇒ 清单只有一份 ⇒ ⇒ ⇒ 改词表时
**注释自动跟着走** ⇒ ⇒ ⇒ 「注释说的」与「代码允许的」不再可能分叉。

⚠️ **`alembic check` 不比列注释**（`alembic/env.py::_disable_comment_comparison`
· 2026-10-07 用户裁决 ⇒ 摘掉了 `alembic.autogenerate.comments` 插件）
⇒ ⇒ ⇒ 只改 ORM 注释 ⇒ **DB 里仍在骗人** ⇒ ⇒ ⇒ 必须有一条迁移把 DB 侧改过来。

⚠️ **不动** `dd47298c9c38`（历史迁移不可改写 ⇒ ⇒ ⇒ 否则已应用的库与新建的库
会得到**不同的注释**）⇒ ⇒ ⇒ 只能**新增**一条迁移把注释改过来。

## 为什么用 `COMMENT ON COLUMN` 而不是 `op.alter_column`

`op.alter_column(..., existing_type=…)` 会顺带把**类型**重新声明一遍
⇒ ⇒ ⇒ 即便类型没变，PG 也要重写一遍列元数据 ⇒ ⇒ ⇒ 而本迁移**只改注释**
⇒ ⇒ ⇒ 用**纯元数据**语句（`COMMENT ON COLUMN … IS …`）⇒ ⇒ ⇒ 最小副作用。

## 幂等

重复执行 ⇒ 只是把注释**设成同一个值** ⇒ ⇒ ⇒ 天然幂等
（`check_migration_idempotency.py` 只查 create/drop index 与 create/drop table
⇒ ⇒ ⇒ `alter` / `execute` 不在其检查范围内 ⇒ 本迁移**不产生违规**）。

## Revision

`revision = p10_021`，`down_revision = p10_020`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_021"
down_revision = "p10_020"
branch_labels = None
depends_on = None

_TABLE = "deliverables"
_COLUMN = "deliverable_type"
#: 新注释（与 ORM `app/models/deliverable.py` 的列注释**逐字相同**）
#:
#: ⚠️ **不列清单** ⇒ ⇒ ⇒ 清单的唯一出处 = `app/core/enums.py::DeliverableType`。
_NEW_COMMENT = "交付物类型；取值词表见 app.core.enums.DeliverableType（唯一真相源）"
#: 降级时还原的旧注释（= 历史迁移 `dd47298c9c38` 写下的那个**抄出来的清单**）
_OLD_COMMENT = (
    "DeliverableType：PIPE_LIST/EQUIP_LIST/CALC_BOOK/PUMP_DATASHEET/PSV_DATASHEET/"
    "HEAT_DATASHEET/VESSEL_DATASHEET/UTIL_SUMMARY/CHANGE_NOTICE/CUSTOM_REPORT"
)


def _set_comment(comment: str) -> None:
    op.execute(
        f"COMMENT ON COLUMN {_TABLE}.{_COLUMN} IS $pcs${comment}$pcs$;",
    )


def upgrade() -> None:
    """把列注释改成「指向唯一词表」。"""
    _set_comment(_NEW_COMMENT)


def downgrade() -> None:
    """还原成旧注释（历史迁移抄出来的清单）。

    ⚠️ 旧注释**在说谎**（含笔误 `CALC_BOOK` · 漏 `EQUIP_DATASHEET`/`PURCHASE_LIST`）
    ⇒ ⇒ ⇒ 降级后 DB 元数据回到「骗人」状态 ⇒ ⇒ ⇒ 这是**回滚的固有代价**，
    不在降级路径里修。
    """
    _set_comment(_OLD_COMMENT)
