"""P10 · 批 2 Task 2：`version_purpose` **归一到 13 值版本目的词表**（**数据迁移**）。

## 为什么要有这道迁移（裁决 A2 · 2026-12-17）

`signature_matrices.version_purpose` 今天是**自由字符串**（`String(40)` · **无 CHECK
约束**）⇒ ⇒ ⇒ 矩阵侧与交付物侧是**两套不相干的词表**：

| 侧 | 今天的词表 | 权威源 |
|---|---|---|
| **矩阵侧**（`signature_matrices`）| `DESIGN` / `PUBLISHED` / `DRAFT` | **无**（历史遗留）|
| **交付物侧**（`deliverables` / `deliverable_versions`）| **13 值** | `app/core/enums.py::VERSION_PURPOSE_VALUES` |

⇒ ⇒ ⇒ 而 2026-12-18 人裁后 `version_purpose` 从「只描述」变成「**判定**」
⇒ ⇒ ⇒ **旧值必须归一** ⇒ ⇒ ⇒ 否则那道闸会把旧行**全部拦死**。

## 归一映射（**只含已核字的三条**）

| # | 旧值 | → 新值 | 核字 |
|---|---|---|---|
| **M1** | `DESIGN` | `ISSUED_FOR_DESIGN` | ✅ `pangzy` / 2026-12-18（`ISSUED_FOR_DESIGN` 是正式段 ⇒ rev 走数字 +1）|
| **M2** | `PUBLISHED` | `ISSUED_FOR_USE` | ✅ `pangzy` / 2026-12-18（取值 A · 正式段 6 值实现等价）|
| **M3** | `DRAFT` | `INFORMATION_ONLY` | ✅ `pangzy` / 2026-12-18（「draft 本身就不需要签署」）|

⚠️ **M4（`ISSUED_FOR_CHANGE` 不改）/ M5（其余 9 个 13 值不改）** **已核字**
（`pangzy` / 2026-12-18）⇒ ⇒ ⇒ 它们**本来就落在 13 值词表内** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **不进映射表**（映射表只装「旧值 → 新值」）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 「确认不改」= **零条映射**（不是「漏了」）。

⚠️ 但**不许静默放过** ⇒ ⇒ ⇒ `upgrade()` 末尾**查一遍**：三列里若还有
**不在 13 值词表内**的取值 ⇒ ⇒ ⇒ **直接 raise**（把待核行顶到脸上）
⇒ ⇒ ⇒ 「宁可失败也不猜」⇒ ⇒ ⇒ **M1 已核之后，这条检查命中的就是
「真正未知的旧值」**（如 `REVIEW` / `APPROVED` / `LEGACY_*`）。

## 为什么**只**改数据（**零漂移面**）

本迁移**不动 schema**（不删列 / 不加列 / 不改约束）⇒ ⇒ ⇒ ORM **一个字都不用改**
⇒ ⇒ ⇒ `alembic check` 的漂移面 = 0 ⇒ ⇒ ⇒ 漂移盲区（CLAUDE.md）在这里不成立。

## 幂等

跑第二遍 ⇒ 每条 `UPDATE` 影响 **0 行**（旧值已不存在）⇒ ⇒ ⇒ 幂等。

## `downgrade()` = **不做逆向映射**（**故意的**）

⚠️ 逆向映射**不唯一**：`INFORMATION_ONLY → DRAFT` 会把**归一后新建的**合法行
一起改坏（`ISSUED_FOR_USE → PUBLISHED` 同理）⇒ ⇒ ⇒ **不许猜**
⇒ ⇒ ⇒ 且本迁移**没有 schema 变化** ⇒ ⇒ ⇒ 降级**无需回滚数据**
⇒ ⇒ ⇒ ⇒ `downgrade()` 是**带说明的空操作**（数据保持归一后的值）。

## Revision

`revision = p10_029`，`down_revision = p10_028`。
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "p10_029"
down_revision = "p10_028"
branch_labels = None
depends_on = None

#: **13 值版本目的词表**（真相源 = `app/core/enums.py::VERSION_PURPOSE_VALUES`
#: · 与 `app/services/revision_sequence.py` 的 ALPHA/FORMAL 集合一致）。
VERSION_PURPOSE_VALUES: tuple[str, ...] = (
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

#: **已核字**的映射（旧 → 新）⇒ ⇒ ⇒ **M1 / M2 / M3 三条**
#: （⚠️ **M4 / M5 = 「确认不改」** ⇒ ⇒ ⇒ 旧值本就在 13 值词表内 ⇒ ⇒ ⇒
#:   ⇒ **零条映射** —— 不许把「不改」写成 `("X", "X")` 的恒等映射）。
NORMALIZE_MAP: tuple[tuple[str, str], ...] = (
    ("DESIGN", "ISSUED_FOR_DESIGN"),  # M1 ✅ pangzy / 2026-12-18
    ("PUBLISHED", "ISSUED_FOR_USE"),  # M2 ✅ pangzy / 2026-12-18
    ("DRAFT", "INFORMATION_ONLY"),  # M3 ✅ pangzy / 2026-12-18
)

#: 三列都归一（矩阵侧 + 交付物侧 ⇒ **两侧口径一致** ⇒ 比对闸才有意义）。
_TARGET_COLUMNS: tuple[tuple[str, str], ...] = (
    ("signature_matrices", "version_purpose"),
    ("deliverables", "version_purpose"),
    ("deliverable_versions", "version_purpose"),
)


def upgrade() -> None:
    """按已核映射逐条 `UPDATE` ⇒ 然后**响亮失败**地检查残留旧值。"""
    conn = op.get_bind()

    for old, new in NORMALIZE_MAP:
        for table, column in _TARGET_COLUMNS:
            conn.execute(
                sa.text(
                    f"UPDATE {table} SET {column} = :new WHERE {column} = :old"
                ).bindparams(new=new, old=old)
            )

    # ⚠️ **不许静默**：还有不在 13 值词表里的取值 ⇒ 说明存在**未核的旧值**
    #    （M1 / M2 / M3 已核 ⇒ 命中即**真正未知**的旧值）⇒ ⇒ ⇒ **响亮失败**（不猜映射）。
    leftovers: list[str] = []
    for table, column in _TARGET_COLUMNS:
        rows = conn.execute(
            sa.text(f"SELECT DISTINCT {column} FROM {table} WHERE {column} IS NOT NULL")
        ).scalars().all()
        for value in rows:
            if value not in VERSION_PURPOSE_VALUES:
                leftovers.append(f"{table}.{column}={value}")

    if leftovers:
        raise RuntimeError(
            "version_purpose 归一后仍有不在 13 值词表内的取值："
            + ", ".join(sorted(leftovers))
            + " —— 这些是**未核**的旧值（见 docs/PCS-NOTE-SPEC-"
            "signature-matrix-purpose-vocab-2026-12-17.md §4 的待核表）⇒ "
            "**先人核 + 补映射**，不许猜。"
        )


def downgrade() -> None:
    """**不做**逆向映射（**故意的**）—— 见模块 docstring。

    ⚠️ 逆向映射**不唯一**（`INFORMATION_ONLY → DRAFT` 会改坏归一后新建的合法行）
    ⇒ ⇒ ⇒ **宁可什么都不做**，也不把数据改坏
    ⇒ ⇒ ⇒ 且本迁移**零 schema 变化** ⇒ ⇒ ⇒ 降级**无需回滚数据**。
    """
