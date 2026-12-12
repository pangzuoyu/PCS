"""`streams.source_type` 词表改名（`MANUAL_ENTRY`→`MANUAL` · `LAB_REPORT`→`LAB`）。

## 为什么改名（计划 §1.1 · 台账 `105`/`106`/`107` · 2026-12-12）

`streams.source`（**录入通道** 4 值）与 `streams.source_type`（**产出方式**
13 值）**语义正交** ⇒ **不合并**（合并 = 破坏既有契约）。

但两列有 **3 处重叠概念**，其中 2 处**拼写不同**：

| 概念 | `source`（通道） | `source_type`（产出方式，改前） | 改后 |
|---|---|---|---|
| 模拟导入 | `SIM_IMPORT` | `SIM_IMPORT` | `SIM_IMPORT` |
| 手工录入 | `MANUAL` | `MANUAL_ENTRY` | **`MANUAL`** |
| 化验报告 | `LAB` | `LAB_REPORT` | **`LAB`** |

⇒ 「**同一概念两份拼写**」消失（漂移的温床），**两列仍然正交**。

## ⚠️ 为什么**没有**兼容期（旧拼写不保留别名）

台账裁决：**直接改名，不兼容** ⇒ 数据由本迁移回填 ⇒ **前后端必须同批上线**
（前端若还用旧键 ⇒ 契约层直接报错，不会静默写坏数据）。

## ⚠️ **顺序不可换**：先删约束，再回填，最后建新约束

PG 的 CHECK 是**即时校验**的 ⇒ 三步的顺序被两侧夹死：

- 若**先 UPDATE 后换约束** ⇒ 旧约束（值域里只有 `MANUAL_ENTRY`/`LAB_REPORT`）
  **当场拒写**新值 `MANUAL` ⇒ `IntegrityError: violates check constraint`
  （2026-12-12 实测：开发库 `pcs` 上 `alembic upgrade head` 就是这么炸的）；
- 若**先建新约束再 UPDATE** ⇒ PG 建约束时会**校验存量行** ⇒ 存量旧值
  违反新约束 ⇒ `ADD CONSTRAINT` 失败。

⇒ 唯一可行顺序：**DROP → UPDATE → ADD**（alembic 在一个事务里 ⇒ 原子）：

1. `DROP CONSTRAINT ck_streams_source_type`（**期间不受约束**）；
2. `UPDATE` 回填 `MANUAL_ENTRY` → `MANUAL`、`LAB_REPORT` → `LAB`；
3. `ADD CONSTRAINT ck_streams_source_type`（按**枚举取值**重建 ⇒ 校验存量行）。

## ⚠️ 回填里的旧值字面量是**历史取值**，不是词表定义

`'MANUAL_ENTRY'` / `'LAB_REPORT'` 出现在这里，是因为它们是**要替换掉的老值**
⇒ **不是**「词表的第二份定义」⇒ 守卫必须能区分二者：
`tests/alembic/test_p10_017_stream_source_vocab_rename.py` 只要求
**重建 CHECK 的那一步**不许硬编码取值。

## ⚠️ `ck_streams_source_valid` **不动**

它的 4 个值（`MANUAL`/`SIM_IMPORT`/`EXCEL`/`LAB`）**没变** ⇒ 重建它只是
白拿一次全表锁 + 全表校验 ⇒ 不动。
（它的取值与 `StreamSource` 枚举的等价性由
`tests/alembic/test_p8_011_streams_vocab.py::TestHeadChainVocabulary` 盯着。）

## Revision

`revision = p10_017`，`down_revision = p10_016`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_017"
down_revision = "p10_016"
branch_labels = None
depends_on = None

_TABLE = "streams"

#: 旧拼写 → 新拼写（**历史取值** ⇒ 见模块 docstring 的警告）。
_RENAME = (("MANUAL_ENTRY", "MANUAL"), ("LAB_REPORT", "LAB"))

#: `downgrade()` 用的**旧词表**（13 值）—— 枚举已经改回去了 ⇒ 取不到旧值
#: ⇒ 这里**必须**硬编码（历史事实，不是「第二份定义」）。
_OLD_SOURCE_TYPE_VALUES = (
    "DEVICE_CALCULATED",
    "FLASH_CALCULATED",
    "HEAT_CALCULATED",
    "LAB_REPORT",
    "MANUAL_ENTRY",
    "PIPE_CALCULATED",
    "PIPE_NET_CALCULATED",
    "PSV_CALCULATED",
    "PUMP_CALCULATED",
    "RESTRICTION_CALCULATED",
    "SEP_EQUIP_CALCULATED",
    "SIM_IMPORT",
    "VESSEL_CALCULATED",
)


def _enum_values() -> tuple[str, ...]:
    """从枚举取取值集合 —— 迁移**不许**硬编码一份（bug-187~191 的根）。"""
    from app.core.enums import StreamSourceType

    return tuple(sorted(t.value for t in StreamSourceType))


def _in_list(values: tuple[str, ...]) -> str:
    return ",".join(f"'{v}'" for v in values)


def upgrade() -> None:
    """删约束 → 回填旧拼写 → 按枚举取值重建约束（**顺序不可换**）。"""
    # ① 先删约束 —— 回填期间**不受约束**（旧值域里没有新拼写）
    op.execute(f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS ck_streams_source_type")

    # ② 回填
    for old, new in _RENAME:
        op.execute(
            f"UPDATE {_TABLE} SET source_type = '{new}' WHERE source_type = '{old}'"
        )

    # ③ 按**枚举取值**重建（幂等：已存在就跳过）
    values = _in_list(_enum_values())
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_streams_source_type'
            ) THEN
                ALTER TABLE {_TABLE}
                    ADD CONSTRAINT ck_streams_source_type
                    CHECK (source_type IS NULL OR source_type IN ({values}));
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    """反向：删约束 → 把新拼写改回旧拼写 → 用**旧词表**重建约束。

    ⚠️ 这一步**无损**：改名前 `MANUAL` / `LAB` **不是**合法值 ⇒ 升级后
    出现的 `MANUAL` / `LAB` 行**必然**来自旧拼写 ⇒ 反向映射是一一对应的。
    """
    op.execute(f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS ck_streams_source_type")

    for old, new in _RENAME:
        op.execute(
            f"UPDATE {_TABLE} SET source_type = '{old}' WHERE source_type = '{new}'"
        )

    values = _in_list(_OLD_SOURCE_TYPE_VALUES)
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'ck_streams_source_type'
            ) THEN
                ALTER TABLE {_TABLE}
                    ADD CONSTRAINT ck_streams_source_type
                    CHECK (source_type IS NULL OR source_type IN ({values}));
            END IF;
        END $$;
        """
    )
