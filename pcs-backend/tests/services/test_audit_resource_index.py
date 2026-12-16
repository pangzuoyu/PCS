"""`audit_logs` 的 **(resource_type, resource_id) 复合索引**（TODO-291 #11a/#11b）。

## 为什么单测能抓到

索引在**迁移**里 ⇒ 单测（内存 SQLite · `metadata.create_all`）**不跑迁移**
⇒ ⇒ ⇒ 「迁移写没写 / 索引建没建」单测一律绿
⇒ ⇒ ⇒ 这是本仓反复踩的**漂移盲区**（CLAUDE.md 有专节）。

⇒ 本文件钉三层：
1. **ORM 侧**：`AuditLog.__table_args__` 里有同名索引（⇒ `alembic check` 才认）；
2. **迁移侧**：文件存在 · 链在 `p10_026` 之后 · **幂等**（两个 guard 都在）；
3. **查询侧**：`proxy.py::list_actions` **不再**用 `func.lower(resource_type)`
   ⇒ ⇒ ⇒ 表达式索引/普通索引才**真的用得上**。
"""

from __future__ import annotations

import ast
import pathlib

BACKEND = pathlib.Path(__file__).resolve().parents[2]
_MIGRATION = BACKEND / "alembic" / "versions" / "p10_027_audit_logs_resource_index.py"
_MODEL = BACKEND / "app" / "models" / "system.py"
_PROXY = BACKEND / "app" / "services" / "deliverable" / "proxy.py"

_INDEX = "ix_audit_logs_resource_type_resource_id"
_COLUMNS = ("resource_type", "resource_id")


def _upgrade_src() -> str:
    tree = ast.parse(_MIGRATION.read_text(encoding="utf-8"))
    fn = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
    )
    return ast.get_source_segment(_MIGRATION.read_text(encoding="utf-8"), fn) or ""


class TestOrmSide:
    def test_orm声明了同名索引(self) -> None:
        src = _MODEL.read_text(encoding="utf-8")
        assert _INDEX in src, "ORM 侧没有这个索引名 ⇒ alembic check 报漂移"

    def test_索引列是resource_type加resource_id(self) -> None:
        src = _MODEL.read_text(encoding="utf-8")
        i = src.index(_INDEX)
        window = src[i : i + 400]
        for col in _COLUMNS:
            assert f'"{col}"' in window, (col, window[:200])

    def test_索引名只出现一次(self) -> None:
        """⚠️ 名字出现两次 ⇒ 有一处在**别的表**上 ⇒ 建错表。"""
        src = _MODEL.read_text(encoding="utf-8")
        assert src.count(_INDEX) == 1, src.count(_INDEX)


class TestMigrationShape:
    def test_迁移文件存在(self) -> None:
        assert _MIGRATION.is_file()

    def test_链在p10_026之后(self) -> None:
        text = _MIGRATION.read_text(encoding="utf-8")
        assert 'revision = "p10_027"' in text
        assert 'down_revision = "p10_026"' in text

    def test_建索引带幂等guard(self) -> None:
        """`check_migration_idempotency.py` 要求 `op.create_index` 带
        `if_not_exists=True` ⇒ ⇒ ⇒ 缺了闸门直接红。"""
        src = _upgrade_src()
        assert "op.create_index" in src
        assert "if_not_exists=True" in src

    def test_删索引带幂等guard(self) -> None:
        text = _MIGRATION.read_text(encoding="utf-8")
        assert "op.drop_index" in text
        assert "if_exists=True" in text

    def test_索引名与orm侧逐字相同(self) -> None:
        assert _INDEX in _MIGRATION.read_text(encoding="utf-8")
        assert _INDEX in _MODEL.read_text(encoding="utf-8")


class TestQuerySide:
    def test_不再用func_lower查resource_type(self) -> None:
        """⚠️ `func.lower(resource_type)` ⇒ ⇒ ⇒ 索引**用不上** ⇒ ⇒ ⇒ 必须去掉。"""
        src = _PROXY.read_text(encoding="utf-8")
        assert "func.lower(AuditLog.resource_type)" not in src
        assert 'AuditLog.resource_type == "deliverable"' in src
        assert 'AuditLog.resource_type == "deliverable_version"' in src
