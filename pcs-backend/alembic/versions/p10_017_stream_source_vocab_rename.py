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

## ⚠️ 本迁移还承担**第二件事**（2026-12-12 追加 · 清理计划 §1.3）

`RECORD_TYPE_REGISTRY` 的 **5 个键不是类名**（`cv_result` / `restriction_result` /
`flare_system_result` / `cooling_tower_result` / `psychro_result`）
⇒ ⇒ ⇒ 而**写库那一侧**写的是 `record.__class__.__name__`（**类名**）
⇒ ⇒ ⇒ 这 5 个类型的血缘行**永远查不到**（`lineage_registry.py` 只能绕开派生）。

⇒ ⇒ ⇒ 本迁移追加 **步骤 ⑤⑥**：把**存注册表键的列**里的旧键回填成类名。

⚠️ **只动「存注册表键」的列** —— 这是本步骤最容易出错的地方：

| 列 | 存什么 | 回填？ |
|---|---|---|
| `audit_logs.resource_type` | **注册表键** | ✅ 回填 |
| `record_comments.record_type` | **注册表键**（客户端传的） | ✅ 回填 |
| `data_lineage.record_type` | **类名**（`cls.__name__`） | ⚠️ 只回填 3 个 cia 旧键（见下） |
| `record_change_snapshots.record_type` | **类名** | ❌ 不动 |
| `deliverable_record_bindings.record_type` | **类名** | ❌ 不动 |
| `change_notice_details.source_record_type` | **类名** | ❌ 不动 |

⇒ ⇒ ⇒ 动错列 = 把血缘链打断（**静默**）。

⚠️ `data_lineage` 那一步只回填 **cia 侧的 3 个旧键**
（`config_asset` / `config_version` / `equipment_list` ⇒ `ConfigAsset` /
`ConfigVersion` / `EquipmentList`）⇒ ⇒ ⇒ **实测（2026-12-12 · 两库各查）
这 3 个值在 `data_lineage` 里一行都没有** ⇒ ⇒ ⇒ 当前两个库上是 **0 行**
⇒ ⇒ ⇒ 保留它是为了「别的环境确实写过这些行」的情形
⇒ ⇒ ⇒ 而**改成类名**恰好把那类行**救活**（改之前它们在血缘查询里**查不到**）。

## ⚠️ `ck_streams_source_valid` **不动**

它的 4 个值（`MANUAL`/`SIM_IMPORT`/`EXCEL`/`LAB`）**没变** ⇒ 重建它只是
白拿一次全表锁 + 全表校验 ⇒ 不动。
（它的取值与 `StreamSource` 枚举的等价性由
`tests/alembic/test_p8_011_streams_vocab.py::TestHeadChainVocabulary` 盯着。）

## ⚠️ 「约束已存在」的判据必须**限定 schema**（2026-12-13 引擎级验证时才发现）

本迁移判断「这条 CHECK 在不在」时写的是：

```sql
SELECT 1 FROM pg_constraint WHERE conname = 'ck_streams_source_type'
```

⇒ ⇒ ⇒ **`pg_constraint` 是每库的，不是每 schema 的**
⇒ ⇒ ⇒ 库里**别的 schema**（例如某次演练留下的 `mig_drill`）有同名列
⇒ ⇒ ⇒ 本 schema 的这条 CHECK **被静默跳过** ⇒ ⇒ ⇒ **约束根本没建出来**
⇒ ⇒ ⇒ 而那正是本迁移要装的**安全网**。

⇒ ⇒ ⇒ 判据改成 `AND conrelid = to_regclass('streams')`
（`to_regclass` 按 `search_path` 解析 ⇒ 与 `ALTER TABLE streams` **解析到同一张表**
⇒ ⇒ ⇒ 判据与被改的对象**恒等**）。

⚠️ 与 `p9_011_schema_aware_constraints`（TODO-088）**同一个根因**、同一个修法
⇒ ⇒ ⇒ 守卫：`tests/alembic/test_p10_017_stream_source_vocab_rename.py`。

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

#: `RECORD_TYPE_REGISTRY` 的 **5 个蛇形键 → 类名**（TODO-055 · 2026-12-12）。
#:
#: ⚠️ **历史取值**（见模块 docstring 的警告）—— 不是「词表的第二份定义」。
#: ⚠️ 键 = `RECORD_TYPE_REGISTRY` 的键；值 = 对应 ORM 类的**类名**
#: ⇒ ⇒ ⇒ 改完之后「键」与「写库那一侧的值」**逐字同形**。
_REGISTRY_KEY_RENAME = (
    ("cv_result", "CvResult"),
    ("restriction_result", "RestrictionResult"),
    ("flare_system_result", "FlareSystemResult"),
    ("cooling_tower_result", "CoolingTowerResult"),
    ("psychro_result", "PsychroResult"),
)

#: `cia_engine.REGISTRY` 的 **3 个旧键 → 类名**（TODO-062 · 2026-12-12）。
_CIA_REGISTRY_RENAME = (
    ("config_asset", "ConfigAsset"),
    ("config_version", "ConfigVersion"),
    ("equipment_list", "EquipmentList"),
)

#: **存「注册表键」的列** —— 回填只动这几列（见模块 docstring 的那张表）。
#:
#: ⚠️ **存类名的列一律不在这里** ⇒ ⇒ ⇒ 动错列 = 把血缘链打断（静默）。
_REGISTRY_KEY_COLUMNS = (
    ("audit_logs", "resource_type"),
    ("record_comments", "record_type"),
)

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
                SELECT 1 FROM pg_constraint
                WHERE conname = 'ck_streams_source_type'
                  AND conrelid = to_regclass('{_TABLE}')
            ) THEN
                ALTER TABLE {_TABLE}
                    ADD CONSTRAINT ck_streams_source_type
                    CHECK (source_type IS NULL OR source_type IN ({values}));
            END IF;
        END $$;
        """
    )

    # ④~⑥ —— 第二件事：**注册表键 → 类名**（TODO-055 / TODO-062）
    #
    # ⚠️ **幂等**：UPDATE 只命中旧值 ⇒ 跑第二遍是 0 行 ⇒ ⇒ ⇒ 可反复跑。
    # ⚠️ **只动「存注册表键」的列**（见模块 docstring 的那张表）⇒ ⇒ ⇒
    #    存类名的列（血缘 / 快照 / 交付绑定 / 变更通知）**一律不动**。

    # ⑤ 回填**存注册表键**的两张表
    for table, column in _REGISTRY_KEY_COLUMNS:
        for old, new in _REGISTRY_KEY_RENAME:
            op.execute(
                f"UPDATE {table} SET {column} = '{new}' WHERE {column} = '{old}'"
            )

    # ⑥ 回填 `data_lineage` 里的 **cia 侧旧键**
    #    （实测两库皆 0 行 ⇒ 这是**兜底**；改成类名恰好救活那类行）
    for old, new in _CIA_REGISTRY_RENAME:
        op.execute(
            f"UPDATE data_lineage SET record_type = '{new}' "
            f"WHERE record_type = '{old}'"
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
                SELECT 1 FROM pg_constraint
                WHERE conname = 'ck_streams_source_type'
                  AND conrelid = to_regclass('{_TABLE}')
            ) THEN
                ALTER TABLE {_TABLE}
                    ADD CONSTRAINT ck_streams_source_type
                    CHECK (source_type IS NULL OR source_type IN ({values}));
            END IF;
        END $$;
        """
    )

    # 反向：类名 → 旧蛇形键（**只在存注册表键的列**上反向）
    #
    # ⚠️ `data_lineage` 的 3 个 cia 键**也**反向（它们本来就在那儿）⇒ ⇒ ⇒
    #    改成蛇形后，CIA 的路由又回到「查不到」的老状态 ⇒ ⇒ ⇒ 但那是
    #    **降级**语义（回退到旧版本）⇒ ⇒ ⇒ 与旧代码一致 ⇒ 正确。
    for table, column in _REGISTRY_KEY_COLUMNS:
        for old, new in _REGISTRY_KEY_RENAME:
            op.execute(
                f"UPDATE {table} SET {column} = '{old}' WHERE {column} = '{new}'"
            )
    for old, new in _CIA_REGISTRY_RENAME:
        op.execute(
            f"UPDATE data_lineage SET record_type = '{old}' "
            f"WHERE record_type = '{new}'"
        )
