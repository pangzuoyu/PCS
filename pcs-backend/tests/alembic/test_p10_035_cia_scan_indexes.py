"""p10_035：CIA 扫描 / 最新基线查询索引（批 R3 · #15/#16）。"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "alembic" / "versions" / "p10_035_cia_scan_indexes.py"


def _module_values() -> dict[str, object]:
    tree = ast.parse(MIGRATION.read_text(encoding="utf-8"))
    values: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {
                "revision",
                "down_revision",
                "branch_labels",
                "depends_on",
            }:
                values[target.id] = ast.literal_eval(node.value)
    return values


def test_revision_chain() -> None:
    values = _module_values()
    assert values["revision"] == "p10_035"
    assert values["down_revision"] == "p10_034"


def test_index_matches_orm() -> None:
    from app.models.system import DataLineage

    names = {idx.name for idx in DataLineage.__table__.indexes}
    assert "ix_data_lineage_record_latest" in names
    text = MIGRATION.read_text(encoding="utf-8")
    assert "ix_data_lineage_record_latest" in text
    assert '"occurred_at"' in text and '"lineage_id"' in text
