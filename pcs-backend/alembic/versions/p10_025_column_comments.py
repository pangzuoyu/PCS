"""p10_025：两处**列注释**对齐真实词表（`TODO-283` ② + `TODO-284` ①）。

## 为什么

**① `project_templates.default_config_json`**（`TODO-283` ②）

旧注释列的 7 个名字**全是旧名**：

```
record_approval_config / stream_approval_config / signature_matrices /
numbering_config / customer_approval_config / doc_no_config / equipment_type_codes_config
```

⇒ 代码里**一个都不存在** —— 真键（`app/schemas/project_template.py::ProjectTemplateConfig`）是
`record_approval` / `stream_approval` / `numbering` / `customer_approval` /
`signature_matrix` / `version_sequence` / `reversal_role`
⇒ ⇒ ⇒ 照旧名写代码的人**会找不到字段** ⇒ ⇒ ⇒ 注释改成**真实键名**。

⚠️ **spec / ADR-0012 / 两份数据字典侧仍是旧名**（10+ 文件）⇒ ⇒ ⇒ 那是
**纯文档改名**，归**下次 SPEC 修订批**（`TODO-283` ①）⇒ ⇒ ⇒ 本迁移**只管列注释**。

**② `data_lineage.source`**（`TODO-284` ①）

旧注释 `USER/AI/UPLINK/IMPORT/REPLAY` ⇒ 其中 `UPLINK` / `IMPORT` / `REPLAY`
**全仓零写入方** ⇒ ⇒ ⇒ 而**真正在写**的 `CALC`（`app/services/calc_lineage.py`）/
`CIA`（`app/services/cia_engine.py`）**一个都不在注释里**
⇒ ⇒ ⇒ `CALC` 恰恰是最常见那条路径 ⇒ ⇒ ⇒ 看旧注释的人会以为
「计算产生的血缘没有 source」。

`USER` / `AI` 是**装饰器路径**的默认值（`@lineage` / `lineage_ctx` 在 `app/` 里
零外部调用 ⇒ 当前**不可达**）⇒ ⇒ ⇒ 保留在注释里但**标明「当前无写入方」**
⇒ ⇒ ⇒ 词表**最终怎么裁**仍**待人裁**（`TODO-284` ② · 加 Enum / CHECK 约束），
本迁移**不裁词表**、**不加约束**。

## ⚠️ 为什么必须写迁移（而不是只改 ORM）

`alembic check` **不比列注释**（`alembic/env.py::_disable_comment_comparison`
· 2026-10-07 用户裁决 ⇒ 摘掉了 `alembic.autogenerate.comments` 插件）
⇒ ⇒ ⇒ 只改 ORM ⇒ **DB 里仍在骗人** ⇒ ⇒ ⇒ 必须有一条迁移把 DB 侧改过来
⇒ ⇒ ⇒ 且**验证只能靠直查库**（`col_description(oid, attnum)`）。

## 为什么用 `COMMENT ON COLUMN` 而不是 `op.alter_column`

`op.alter_column(..., existing_type=…)` 会把**类型**重新声明一遍 ⇒ PG 要重写列元数据
⇒ ⇒ ⇒ 本迁移**只改注释** ⇒ ⇒ ⇒ 用**纯元数据**语句（`COMMENT ON COLUMN …`）
⇒ ⇒ ⇒ 最小副作用（与 `p10_021` 同一手法）。

## 幂等

重复执行 ⇒ 只是把注释**设成同一个值** ⇒ ⇒ ⇒ 天然幂等
（`check_migration_idempotency.py` 只查 create/drop index 与 create/drop table
⇒ ⇒ ⇒ `execute` 不在其检查范围内 ⇒ 本迁移**不产生违规**）。

## Revision

`revision = p10_025`，`down_revision = p10_024`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_025"
down_revision = "p10_024"
branch_labels = None
depends_on = None

#: (表, 列, 新注释, 旧注释)
#:
#: ⚠️ **新旧注释与 ORM 的 `comment=` 逐字相同** ⇒ ⇒ ⇒ 直查库即可比对。
_COMMENTS: tuple[tuple[str, str, str, str], ...] = (
    (
        "project_templates",
        "default_config_json",
        (
            "含 7 段：record_approval / stream_approval / numbering / "
            "customer_approval / signature_matrix / version_sequence / reversal_role"
        ),
        (
            "含 record_approval_config / stream_approval_config / signature_matrices / "
            "numbering_config / customer_approval_config / doc_no_config / "
            "equipment_type_codes_config"
        ),
    ),
    (
        "data_lineage",
        "source",
        (
            "血缘来源；实际写入值 CALC（计算血缘）/ CIA（CIA 引擎）；"
            "USER/AI 为装饰器路径默认值（当前无写入方）"
        ),
        "USER/AI/UPLINK/IMPORT/REPLAY",
    ),
)


def _set_comment(table: str, column: str, comment: str) -> None:
    op.execute(
        f"COMMENT ON COLUMN {table}.{column} IS $pcs${comment}$pcs$;",
    )


def upgrade() -> None:
    """把两处列注释改成**真实**词表。"""
    for table, column, new_comment, _old in _COMMENTS:
        _set_comment(table, column, new_comment)


def downgrade() -> None:
    """还原成旧注释。

    ⚠️ 旧注释**在说谎**（列的 key 在代码里不存在 / 列的 source 值零写入方）
    ⇒ ⇒ ⇒ 降级后 DB 元数据回到「骗人」状态 ⇒ ⇒ ⇒ 这是**回滚的固有代价**，
    不在降级路径里修。
    """
    for table, column, _new, old_comment in _COMMENTS:
        _set_comment(table, column, old_comment)
