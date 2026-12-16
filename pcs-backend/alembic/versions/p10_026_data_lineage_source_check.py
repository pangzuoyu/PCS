"""p10_026：`data_lineage.source` 加 **CHECK 约束**（TODO-284 ② · 裁决 R1）。

## 为什么（TODO-284 ②）

`data_lineage.source` 此前是**裸串**（`String(30)` · 无 Enum 无 CHECK）
⇒ ⇒ ⇒ 任何拼错的 `source`（`CALC` 写成 `CALC_`）都**静默入库**
⇒ ⇒ ⇒ 出错时**查不出来**（与 TODO-046「其它表的裸串词表尚未系统排查」同一个病）。

批 H 已把**列注释**对齐成真实写入值（`TODO-284` ① · 迁移 `p10_025`）⇒ ⇒ ⇒
但注释**只是给人看的** ⇒ ⇒ ⇒ 库侧**仍然不拦** ⇒ ⇒ ⇒ 本迁移把词表**焊进 schema**。

## 词表（裁决 R1 · 2026-12-16）

| 值 | 写入方 | 收不收 |
|---|---|---|
| `CALC` | `app/services/calc_lineage.py`（计算血缘主路径）| ✅ |
| `CIA` | `app/services/cia_engine.py`（CIA 引擎）| ✅ |
| `USER` | `app/services/lineage.py`（`@lineage` 装饰器默认值 · 当前**零外部调用**）| ✅（留着不焊死）|
| `AI` | `app/services/lineage.py`（`lineage_ctx` 默认值 · 当前**零外部调用**）| ✅（同上）|
| `UPLINK` | **零写入方** | ❌ 排除 |
| `IMPORT` | **零写入方**（但**测试 fixture 曾写** ⇒ 见下）| ❌ 排除 |
| `REPLAY` | **零写入方** | ❌ 排除 |
| `TEST` | **零写入方**（但**测试 fixture 曾写** ⇒ 见下）| ❌ 排除 |

⚠️ **测试 fixture 也受约束管**（2026-12-16 · PG 车道实测踩到）：
`tests/services/test_cia_propagation_pg.py` 造数写 `source="TEST"`（3 处）·
`tests/services/test_data_lineage_reverse_query.py` 写 `source="IMPORT"`（1 处）
⇒ ⇒ ⇒ **引擎级车道直接炸**（`CheckViolation`）⇒ ⇒ ⇒ 两处 fixture **改用词表内的
`CALC`** ⇒ ⇒ ⇒ **列注释不用改**（`CALC` 本就是真写入值）。

⚠️ **扩展词表 = 改约束**（`DROP CONSTRAINT` + `ADD CONSTRAINT`）
⇒ ⇒ ⇒ 两库各跑一次 `alembic check`（**独立进程** ⇒ 一库一进程）。

## 为什么用 `op.execute` 而不是 `op.create_check_constraint`

alembic / PG **都没有** `ADD CONSTRAINT IF NOT EXISTS` ⇒ ⇒ ⇒ 幂等只能靠
「先 `DROP CONSTRAINT IF EXISTS` 再 `ADD`」⇒ ⇒ ⇒ 用**裸 SQL**（一条语句两个动作）
⇒ ⇒ ⇒ 顺带避开 `op.drop_constraint`（幂等检查脚本会盯它）。

⚠️ **约束名必须与 ORM 侧同名**（`data_lineage_source_chk`）⇒ ⇒ ⇒ alembic 1.19 的
check-constraint 插件**按名字比对** ⇒ ⇒ ⇒ 不同名 ⇒ `alembic check` 直接报漂移。
⚠️ **表名不带 schema** ⇒ ⇒ ⇒ 走 `search_path` ⇒ ⇒ ⇒ 隔离 schema 的引擎级
用例才改得到**自己那张表**（写死 `public.` ⇒ ⇒ ⇒ 引擎级用例直接炸）。

⚠️ **加约束会校验既有行** ⇒ ⇒ ⇒ 存量里出现表外值 ⇒ 迁移直接失败
⇒ ⇒ ⇒ 实测：`pcs` 库 **0 行**、`pcs_test` 库 **107 行且全为 `CALC`** ⇒ ⇒ ⇒ 两侧都安全。

## 幂等

`DROP CONSTRAINT IF EXISTS` + `ADD CONSTRAINT` ⇒ ⇒ ⇒ 重复执行**结果相同**
⇒ ⇒ ⇒ 幂等（`check_migration_idempotency.py` 只盯 `op.create_index` /
`op.drop_index` / `op.create_table` / `op.drop_table` ⇒ ⇒ ⇒ 本迁移用
`op.execute` ⇒ 不在其检查范围内）。

## Revision

`revision = p10_026`，`down_revision = p10_025`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_026"
down_revision = "p10_025"
branch_labels = None
depends_on = None

#: ⚠️ **与 ORM 侧同名**（`app/models/system.py::DataLineage.__table_args__`）
_CONSTRAINT = "data_lineage_source_chk"
#: ⚠️ **表名不带 schema** ⇒ ⇒ ⇒ 走 `search_path` 解析
#: ⇒ ⇒ ⇒ 部署环境（`public`）与**隔离 schema 测试**（`search_path=<iso>`）
#: ⇒ ⇒ ⇒ 用**同一条**迁移都能命中各自的表。
#: ⚠️ 早先写成 `public.data_lineage` ⇒ ⇒ ⇒ 隔离 schema 里那条**改不到自己的表**
#: ⇒ ⇒ ⇒ 引擎级用例直接炸（PG 车道实测）⇒ ⇒ ⇒ 引擎级用例才是「真跑过」的证据。
_TABLE = "data_lineage"
_ALLOWED = ("CALC", "CIA", "USER", "AI")


def upgrade() -> None:
    """给 `data_lineage.source` 加 CHECK 约束（幂等）。"""
    allowed = ", ".join(f"'{v}'" for v in _ALLOWED)
    op.execute(
        f"""
        ALTER TABLE {_TABLE}
            DROP CONSTRAINT IF EXISTS {_CONSTRAINT};
        ALTER TABLE {_TABLE}
            ADD CONSTRAINT {_CONSTRAINT}
            CHECK (source IN ({allowed}));
        """
    )


def downgrade() -> None:
    """删掉 CHECK 约束（回到「裸串」的老形状）。"""
    op.execute(
        f"ALTER TABLE {_TABLE} DROP CONSTRAINT IF EXISTS {_CONSTRAINT};"
    )
