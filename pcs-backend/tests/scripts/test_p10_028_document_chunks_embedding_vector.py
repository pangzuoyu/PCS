"""`p10_028`（document_chunks.embedding_vector JSONB ⇒ vector）迁移守卫测试。"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "alembic" / "versions" / "p10_028_document_chunks_embedding_vector.py"


def _load():
    spec = importlib.util.spec_from_file_location("p10_028_migration", MIGRATION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _revision_values() -> dict[str, object]:
    tree = ast.parse(MIGRATION.read_text(encoding="utf-8"))
    out: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {
                "revision",
                "down_revision",
            }:
                out[target.id] = ast.literal_eval(node.value)
    return out


def test_revision_chain() -> None:
    assert _revision_values() == {
        "revision": "p10_028",
        "down_revision": "p10_027",
    }


class _Result:
    def __init__(self, value=None):
        self._value = value

    def scalar(self):
        return self._value


class _Conn:
    def __init__(self, scalar_values, create_extension_error=None):
        self._values = list(scalar_values)
        self._create_error = create_extension_error
        self.statements: list[str] = []

    def execute(self, stmt, params=None):
        sql = str(stmt)
        self.statements.append(sql)
        if "CREATE EXTENSION" in sql:
            if self._create_error is not None:
                raise self._create_error
            return _Result(None)
        if self._values:
            return _Result(self._values.pop(0))
        return _Result(None)


class _Op:
    def __init__(self, conn):
        self._conn = conn
        self.executed: list[str] = []
        self.altered: list[tuple] = []

    def get_bind(self):
        return self._conn

    def execute(self, stmt):
        self.executed.append(str(stmt))

    def alter_column(self, *args, **kwargs):
        self.altered.append((args, kwargs))


def test_upgrade_is_idempotent_when_column_is_already_vector(monkeypatch) -> None:
    module = _load()
    conn = _Conn(["vector"])
    op = _Op(conn)
    monkeypatch.setattr(module, "op", op)
    module.upgrade()
    assert op.executed == []
    assert op.altered == []


def test_upgrade_converts_with_temp_column_and_no_silent_data_drop(monkeypatch) -> None:
    module = _load()
    conn = _Conn(["jsonb", "public"])
    op = _Op(conn)
    monkeypatch.setattr(module, "op", op)
    module.upgrade()

    joined = "\n".join(op.executed)
    assert "ADD COLUMN IF NOT EXISTS embedding_vector_tmp real[]" in joined
    assert "jsonb_array_elements_text(embedding_vector)::real" in joined
    assert "TYPE public.vector USING embedding_vector_tmp" in joined
    assert "DROP COLUMN IF EXISTS embedding_vector_tmp" in joined
    assert "USING NULL::vector" not in joined
    assert len(op.altered) == 1


def test_upgrade_reports_dba_checklist_when_extension_cannot_be_created(
    monkeypatch,
) -> None:
    module = _load()
    conn = _Conn(["jsonb"], create_extension_error=RuntimeError("must be superuser"))
    op = _Op(conn)
    monkeypatch.setattr(module, "op", op)
    with pytest.raises(RuntimeError) as exc:
        module.upgrade()
    assert "dba-pgvector-install-request.md" in str(exc.value)
    assert "must be superuser" in str(exc.value)


def test_downgrade_noop_on_jsonb_and_converts_vector_to_jsonb(monkeypatch) -> None:
    module = _load()
    conn_noop = _Conn(["jsonb"])
    op_noop = _Op(conn_noop)
    monkeypatch.setattr(module, "op", op_noop)
    module.downgrade()
    assert op_noop.executed == []
    assert op_noop.altered == []

    conn = _Conn(["vector"])
    op = _Op(conn)
    monkeypatch.setattr(module, "op", op)
    module.downgrade()
    assert len(op.executed) == 1
    assert "TYPE jsonb USING embedding_vector::text::jsonb" in op.executed[0]
    assert len(op.altered) == 1
