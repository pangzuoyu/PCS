"""`p10_034` 的列注释与 5 张 ORM 表的 `hash_snapshot` 注释**逐字一致**（#21）。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.models.calc import (
    CoolingTowerResult,
    CvResult,
    HeatResult,
    OpenChannelResult,
    PsychroResult,
)

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_MIGRATION_PATH = _BACKEND_DIR / "alembic" / "versions" / "p10_034_hash_snapshot.py"


def _migration_module():
    spec = importlib.util.spec_from_file_location("p10_034_hash_snapshot", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_MODELS = {
    "cv_results": CvResult,
    "cooling_tower_results": CoolingTowerResult,
    "psychro_results": PsychroResult,
    "open_channel_results": OpenChannelResult,
    "heat_results": HeatResult,
}


@pytest.mark.parametrize("table", sorted(_MODELS))
def test_orm_comment_matches_p10_034_migration_comment(table: str) -> None:
    mod = _migration_module()
    orm_comment = _MODELS[table].__table__.c.hash_snapshot.comment
    assert orm_comment == mod._COMMENT, (
        f"{table}.hash_snapshot ORM={orm_comment!r} ≠ 迁移={mod._COMMENT!r}"
    )
