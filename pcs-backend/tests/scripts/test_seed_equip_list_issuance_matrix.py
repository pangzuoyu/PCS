"""`scripts/seed_equip_list_issuance_matrix.py` 映射 / 幂等 / 参数守卫测试。"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import sys
import uuid
from pathlib import Path

from sqlalchemy import select

from app.models.deliverable import ProjectIssuanceMatrixBinding
from app.models.project import Project, Workspace

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _BACKEND_ROOT / "scripts" / "seed_equip_list_issuance_matrix.py"


def _load_module():
    if str(_BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(_BACKEND_ROOT))
    spec = importlib.util.spec_from_file_location("seed_equip_list_issuance_matrix", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def _mk_project(db_session) -> uuid.UUID:
    ws_id = uuid.uuid4()
    pid = uuid.uuid4()
    db_session.add(
        Workspace(
            workspace_id=ws_id,
            workspace_type="FORMAL",
            owner_id=uuid.uuid4(),
            name="seed-issuance-test",
            status="ACTIVE",
        )
    )
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="seed-issuance-test",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws_id,
        )
    )
    await db_session.commit()
    return pid


async def test_seed_project_binds_equip_list_issued_for_use_idempotently(db_session):
    seed = _load_module()
    pid = await _mk_project(db_session)

    created_first, matrix_name = await seed.seed_project(db_session, project_id=pid)
    await db_session.commit()
    assert created_first is True

    rows = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == pid
            )
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].doc_type == "EQUIP_LIST"
    assert rows[0].version_purpose == "ISSUED_FOR_USE"
    assert rows[0].matrix_id is not None

    created_second, matrix_name_second = await seed.seed_project(
        db_session, project_id=pid
    )
    assert created_second is False
    assert matrix_name_second == matrix_name
    rows_after = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == pid
            )
        )
    ).scalars().all()
    assert len(rows_after) == 1


def test_run_rejects_invalid_uuid_and_missing_target():
    seed = _load_module()
    bad_uuid = argparse.Namespace(project="not-a-uuid", all=False, dry_run=False)
    assert asyncio.run(seed._run(bad_uuid)) == 2
    missing = argparse.Namespace(project=None, all=False, dry_run=False)
    assert asyncio.run(seed._run(missing)) == 2
