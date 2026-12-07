"""p10_011：`deliverables.current_rev` 的**列注释**改成实际词表（TODO-255①）。

## 为什么（TODO-255 · 批 G 登记 · 批 H 收口）

`deliverables.current_rev` 的列注释（全量 schema 迁移 `dd47298c9c38` 写的）与
API 字段描述都写着 **「A/B/0/1/AS-BUILT/X」** ⇒ ⇒ ⇒ 那是 **SUP-004 §3.1 的
*目标*词表**（Alpha / 复合 / AS-BUILT / X）⇒ ⇒ ⇒ 而**实际实现**只产出：

| 实际取值 | 含义 | 产出者 |
|---|---|---|
| `'0'` | 草稿位（尚无版本行） | 建交付物时写死 |
| `'1'` / `'2'` / … | **数字 rev** | `DeliverableService._next_rev`（**唯一**产出者）|

⇒ ⇒ ⇒ 注释（= 人读的那份说明）在**骗人** ⇒ ⇒ ⇒ 本迁移把**三份副本**
（DB 列注释 · ORM 列注释 · API 字段描述）**统一成实际词表**。

⚠️ **不动** `dd47298c9c38`（历史迁移不可改写 ⇒ ⇒ ⇒ 否则已应用的库与新建的库
会得到**不同的注释**）⇒ ⇒ ⇒ 只能**新增**一条迁移把注释改过来。

## 为什么用 `COMMENT ON COLUMN` 而不是 `op.alter_column`

`op.alter_column(..., existing_type=…)` 会顺带把**类型**重新声明一遍
⇒ ⇒ ⇒ 即便类型没变，PG 也要重写一遍列元数据 ⇒ ⇒ ⇒ 而本迁移**只改注释**
⇒ ⇒ ⇒ 用**纯元数据**语句（`COMMENT ON COLUMN … IS …`）⇒ ⇒ ⇒ 最小副作用。

⚠️ 注释文本里含单引号（`'0'` / `'1'`）⇒ ⇒ ⇒ 用 **dollar quoting**（`$pcs$…$pcs$`）
包住 ⇒ ⇒ ⇒ 不必转义。

## 幂等

重复执行 ⇒ 只是把注释**设成同一个值** ⇒ ⇒ ⇒ 天然幂等
（`check_migration_idempotency.py` 只查 create/drop index 与 create/drop table
⇒ ⇒ ⇒ `alter` / `execute` 不在其检查范围内 ⇒ 本迁移**不产生违规**）。

## Revision

`revision = p10_011`，`down_revision = p10_010`（当前 head）。
"""
from __future__ import annotations

from alembic import op

revision = "p10_011"
down_revision = "p10_010"
branch_labels = None
depends_on = None

_TABLE = "deliverables"
_COLUMN = "current_rev"
#: 实际词表（与 ORM `app/models/deliverable.py` 的列注释**逐字相同**）
_NEW_COMMENT = (
    "实际词表：'0'（草稿位）或 '1'/'2'/…（数字 rev）；字母/复合 rev 尚未实现"
)
#: 降级时还原的旧注释（= 历史迁移 `dd47298c9c38` 写的那个**骗人**的词表）
_OLD_COMMENT = "A/B/0/1/AS-BUILT/X"


def _set_comment(comment: str) -> None:
    op.execute(
        f"COMMENT ON COLUMN {_TABLE}.{_COLUMN} IS $pcs${comment}$pcs$;",
    )


def upgrade() -> None:
    """把列注释改成**实际词表**。"""
    _set_comment(_NEW_COMMENT)


def downgrade() -> None:
    """还原成旧注释（历史迁移写的那个）。

    ⚠️ 旧注释**在说谎**（列出了尚未实现的字母/复合 rev）⇒ ⇒ ⇒ 降级后
    DB 元数据回到「骗人」状态 ⇒ ⇒ ⇒ 这是**回滚的固有代价**，不在降级路径里修。
    """
    _set_comment(_OLD_COMMENT)
