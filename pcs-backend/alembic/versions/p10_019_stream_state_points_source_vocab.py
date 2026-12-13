"""`stream_state_points.source_type` 的词表收口（回填 + 装 CHECK）。

## 为什么现在才补（清理计划 §1.7 覆盖图 · GAP「旧拼写残留 ⇒ 列表不 500」）

`stream_state_points.source_type` 用的是**同一份** `StreamSourceType` 词表
（`app/schemas/stream.py::StreamStatePointBase.source_type` **必填**
⇒ Pydantic 按枚举校验 ⇒ **响应模型也按枚举校验**）⇒ ⇒ ⇒

但 `p10_017`（词表改名那条迁移）**只动了** `streams` +
`audit_logs.resource_type` + `record_comments.record_type` +
`data_lineage.record_type` ⇒ ⇒ ⇒ **这一列既没回填，也没有 CHECK**
⇒ ⇒ ⇒ 存量旧拼写（`MANUAL_ENTRY` / `LAB_REPORT`）**写得进去**
⇒ ⇒ ⇒ 读的时候枚举校验失败 ⇒ ⇒ ⇒ **500**（不是 422）⇒ ⇒ ⇒
正是覆盖图里那条 GAP 的**真实形状**。

⇒ 本迁移补上：**回填旧拼写** + **按枚举装 CHECK**。

## ⚠️ 为什么**不**改 `p10_017`（就地补一条新迁移）

`p10_017` 已在两个开发库上**应用过** ⇒ ⇒ ⇒ 改它 ⇒ 已部署的库**重放**时
行为变化 ⇒ ⇒ ⇒ 与 `p10_018` 同理 ⇒ ⇒ ⇒ **新开一条修订**（`p10_019`）。

## ⚠️ 「约束已存在」的判据必须**限定 schema**（2026-12-13 同根）

`pg_constraint` 是**每库**不是**每 schema** ⇒ 只按 `conname` 查 ⇒ 别的 schema
有同名列 ⇒ ⇒ ⇒ 本 schema 的 CHECK **被静默跳过** ⇒ ⇒ ⇒ 安全网根本没装。
⇒ ⇒ ⇒ 判据加 `AND conrelid = to_regclass('stream_state_points')`
（与 `ALTER TABLE` 解析到同一张表 ⇒ 判据与被改对象**恒等**）。

## ⚠️ 顺序：先回填，再装约束

PG 建 CHECK 时会**校验存量行** ⇒ ⇒ ⇒ 先装约束 ⇒ 存量旧拼写 ⇒ `ADD CONSTRAINT`
直接失败 ⇒ ⇒ ⇒ **必须先回填**。
（这里**不需要**先 DROP —— 这一列**从来没有** CHECK；但仍写 `DROP ... IF EXISTS`
⇒ ⇒ ⇒ **幂等**（万一某环境已经手工装过同名的 ⇒ 重建成枚举值域 ⇒ 一致）。）

## ⚠️ 回填里的旧值字面量是**历史取值**，不是词表定义

`'MANUAL_ENTRY'` / `'LAB_REPORT'` 是**要替换掉的老值** ⇒ 不是「词表的第二份
定义」⇒ ⇒ ⇒ 守卫只查**重建 CHECK 那一步**不许硬编码取值
（`tests/alembic/test_p10_017_stream_source_vocab_rename.py`）。

## ⚠️ 改 schema ⇒ 部署前置

`alembic check` 在**两库**（`pcs` / `pcs_test`）**各跑一次**（**独立进程** ——
pydantic settings 是缓存实例 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**），
且**直查库**确认 `alembic_version` 真的变了（CLAUDE.md「漂移盲区」）。

## Revision

`revision = p10_019`，`down_revision = p10_018`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_019"
down_revision = "p10_018"
branch_labels = None
depends_on = None

_TABLE = "stream_state_points"
_CONSTRAINT = "ck_stream_state_points_source_type"

#: 旧拼写 → 新拼写（**历史取值** ⇒ 见模块 docstring 的警告）。
_RENAME = (("MANUAL_ENTRY", "MANUAL"), ("LAB_REPORT", "LAB"))


def _enum_values() -> tuple[str, ...]:
    """从枚举取取值集合 —— 迁移**不许**硬编码一份（bug-187~191 的根）。"""
    from app.core.enums import StreamSourceType

    return tuple(sorted(t.value for t in StreamSourceType))


def _in_list(values: tuple[str, ...]) -> str:
    return ",".join(f"'{v}'" for v in values)


def upgrade() -> None:
    """回填旧拼写 → 按**枚举取值**装 CHECK（顺序不可换）。"""
    # ① 回填（幂等：只命中旧值 ⇒ 跑第二遍是 0 行）
    for old, new in _RENAME:
        op.execute(
            f"UPDATE {_TABLE} SET source_type = '{new}' WHERE source_type = '{old}'"
        )

    # ② 按**枚举取值**装 CHECK（幂等：已存在就跳过）
    #    ⚠️ `DROP ... IF EXISTS` 先跑一遍 ⇒ ⇒ ⇒ 幂等（同名但值域不同的也能纠正）
    op.execute(
        f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS {_CONSTRAINT}"
    )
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
                    CHECK (source_type IN ({values}));
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    """反向：删 CHECK → 把新拼写改回旧拼写。

    ⚠️ 这一步**无损**：改名前 `MANUAL` / `LAB` **不是**合法值 ⇒ 升级后出现的
    `MANUAL` / `LAB` 行**必然**来自旧拼写 ⇒ 反向映射是一一对应的。
    """
    op.execute(f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS {_CONSTRAINT}")

    for old, new in _RENAME:
        op.execute(
            f"UPDATE {_TABLE} SET source_type = '{old}' WHERE source_type = '{new}'"
        )
