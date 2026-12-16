"""p10_027：`audit_logs` 加 **(resource_type, resource_id) 复合索引**（TODO-291 #11a）。

## 为什么

审计查询恒按「**资源类型 + 资源 id**」过滤：

```python
AuditLog.resource_type == "deliverable"
AND AuditLog.resource_id == str(deliverable_id)
```

（`app/services/deliverable/proxy.py::list_actions` · 交付物动作时间线）

⇒ ⇒ ⇒ 此前该查询写的是 `func.lower(AuditLog.resource_type) == …`
⇒ ⇒ ⇒ **表达式索引用不上**（PG 只对裸列建索引）
⇒ ⇒ ⇒ 每次拉动作时间线都是**全表扫**。

⇒ ⇒ ⇒ 本迁移加 `(resource_type, resource_id)` 复合索引
⇒ ⇒ ⇒ 并把查询改成**精确匹配**（同批 #11b）⇒ ⇒ ⇒ 索引真正生效。

## ⚠️ 精确匹配**不丢行**

写入 `resource_type='deliverable'` / `'deliverable_version'` 的地方**恰 3 处**
（`app/services/deliverable/issue.py` · `sign.py` · `proxy.py`）
⇒ ⇒ ⇒ 值**逐字全小写** ⇒ ⇒ ⇒ 去掉 `lower()` 不改变命中集合。

## 幂等

`op.create_index(..., if_not_exists=True)` + `op.drop_index(..., if_exists=True)`
⇒ ⇒ ⇒ `scripts/check_migration_idempotency.py` 认这两个 guard。

⚠️ **索引名必须与 ORM 侧同名**（`ix_audit_logs_resource_type_resource_id`）
⇒ ⇒ ⇒ 否则 `alembic check` 报漂移。

## Revision

`revision = p10_027`，`down_revision = p10_026`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_027"
down_revision = "p10_026"
branch_labels = None
depends_on = None

#: ⚠️ **与 ORM 侧同名**（`app/models/system.py::AuditLog.__table_args__`）。
_INDEX = "ix_audit_logs_resource_type_resource_id"
_TABLE = "audit_logs"


def upgrade() -> None:
    """建 `(resource_type, resource_id)` 复合索引（幂等）。"""
    op.create_index(
        _INDEX, _TABLE, ["resource_type", "resource_id"], if_not_exists=True
    )


def downgrade() -> None:
    """删掉该索引。"""
    op.drop_index(_INDEX, table_name=_TABLE, if_exists=True)
