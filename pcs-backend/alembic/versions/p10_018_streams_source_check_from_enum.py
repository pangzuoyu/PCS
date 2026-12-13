"""按 `StreamSource` 枚举重建 `streams.source` 的 CHECK（`ck_streams_source_valid`）。

## 为什么现在才补（清理计划 §1.5 · D5-A）

`ck_streams_source_valid`（录入通道 4 值）由 **`p9_015` 硬编码**：

```python
op.create_check_constraint(
    "ck_streams_source_valid", "streams",
    "source IN ('MANUAL','SIM_IMPORT','EXCEL','LAB')",
)
```

⇒ 那 4 个字面量是**第二份定义**（`app/core/enums.py::StreamSource` 才是真源）
⇒ ⇒ ⇒ 正是 bug-187~191 这一族的根（同一概念两份定义 · 漂移只是时间问题）。

后果具体到部署：**给 `StreamSource` 加第 5 个值** ⇒

- **新库**跑完 `alembic upgrade head` ⇒ CHECK 仍是旧的 4 值
  ⇒ ⇒ ⇒ 那个新值**写不进去**；
- 而 `alembic check` **看不见**（PG 反射不出 CHECK 的字面量 ⇒ alembic 判
  「无法比较 ⇒ 假定相同」）⇒ ⇒ ⇒ **没有任何自动化会红**。

## 修法

在 head 链上**重建**这条 CHECK，**取值从枚举来** ⇒ 新库跑完迁移即与枚举一致
⇒ ⇒ ⇒ 以后加枚举值只需「加枚举 + 重建 CHECK」⇒ 不会再漏。

⚠️ **历史档 `p9_015` 一个字都不改** —— 改历史迁移 = 已部署的库重放时行为变化
⇒ ⇒ ⇒ 守卫（`tests/alembic/test_p8_011_streams_vocab.py`）分工如下：

- 「`p9_015` 的字面量 == 枚举」⇒ **历史档不许漂**；
- 「head 链上最后动这条 CHECK 的迁移**不许硬编码取值**」⇒ **新链不许再漂**。

## ⚠️ 「约束已存在」的判据必须**限定 schema**（2026-12-13）

与 `p10_017` 同一个根因：`pg_constraint` 是**每库**不是**每 schema**
⇒ ⇒ ⇒ 别的 schema 有同名列 ⇒ 本 schema 的 CHECK 被**静默跳过**
⇒ ⇒ ⇒ 判据加上 `AND conrelid = to_regclass('streams')`
（与 `ALTER TABLE streams` 解析到同一张表 ⇒ 判据与被改对象恒等）。

## ⚠️ 改 schema ⇒ 部署前置

`alembic check` 在**两库**（`pcs` / `pcs_test`）**各跑一次**（**独立进程** ——
pydantic settings 是缓存实例 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**），
且**直查库**确认 `alembic_version` 真的变了（CLAUDE.md「漂移盲区」）。

`downgrade()` 里那 4 个字面量是**历史取值**（枚举可能已经变了 ⇒ 取不到旧值）
⇒ ⇒ ⇒ 那不是「第二份定义」⇒ 守卫只查 `upgrade()`。
"""

from __future__ import annotations

from alembic import op

revision = "p10_018"
down_revision = "p10_017"
branch_labels = None
depends_on = None

_TABLE = "streams"
_CONSTRAINT = "ck_streams_source_valid"


def _enum_values() -> tuple[str, ...]:
    """从 ORM 枚举取取值集合 —— 迁移**不许**硬编码一份。

    硬编码会与 `app/core/enums.py` 形成**第二份定义**（bug-187~191 的根）。
    """
    from app.core.enums import StreamSource

    return tuple(sorted(s.value for s in StreamSource))


def _in_list(values: tuple[str, ...]) -> str:
    return ",".join(f"'{v}'" for v in values)


def upgrade() -> None:
    """删约束 → 按**枚举取值**重建（顺序不可换：ADD CONSTRAINT 会校验存量行）。"""
    op.execute(f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS {_CONSTRAINT}")
    values = _in_list(_enum_values())
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = '{_CONSTRAINT}'
                  AND conrelid = to_regclass('{_TABLE}')
            ) THEN
                ALTER TABLE {_TABLE}
                    ADD CONSTRAINT {_CONSTRAINT}
                    CHECK (source IN ({values}));
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    """回到 `p9_015` 的历史字面量（枚举可能已变 ⇒ 这里**必须**硬编码）。"""
    op.execute(f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS {_CONSTRAINT}")
    op.execute(
        f"ALTER TABLE {_TABLE} ADD CONSTRAINT {_CONSTRAINT} "
        "CHECK (source IN ('MANUAL','SIM_IMPORT','EXCEL','LAB'));"
    )
