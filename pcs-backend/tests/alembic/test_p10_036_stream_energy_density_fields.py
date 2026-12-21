"""p10_036：streams 能流 / 焓流率 / 摩尔密度列。"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "alembic" / "versions" / "p10_036_stream_energy_density_fields.py"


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
    assert values["revision"] == "p10_036"
    assert values["down_revision"] == "p10_035"


def test_columns_match_orm() -> None:
    from app.models.project import Stream

    columns = {"energy_flow_mw", "enthalpy_flow_kw", "molar_density"}
    assert columns <= set(Stream.__table__.columns.keys())
    text = MIGRATION.read_text(encoding="utf-8")
    for col in columns:
        assert f'"{col}"' in text
