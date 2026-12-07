"""批 K（K-3 · 用户裁决 K-D2）：Excel 导入路径的 **commit 拒 BLOCK**（用户裁决 K-D2）。

## 为什么 D-5 的裁决要**外推**

⚠️ 用户裁决 D-5（批 J）只在 **PRO/II** 路径上裁了「commit 遇 BLOCK ⇒ 拒」
⇒ ⇒ ⇒ 而 Excel 路径的 preview **同样算冲突报告**（`conflict_report_json`
里就存着）⇒ ⇒ ⇒ 但 commit **完全不看** ⇒ ⇒ ⇒ 整单照导
⇒ ⇒ ⇒ ⇒ **Excel 侧的 BLOCK 形同虚设**（与 PRO/II 修之前一模一样）。

⇒ ⇒ ⇒ 用户裁决 **K-D2**：D-5 **外推**到 Excel 路径。

## 闸位（守门契约）

`404 不存在` → `409 状态不对` → `410 过期` → **本闸（422）** → 落库
⇒ ⇒ ⇒ **既有错误码优先** ⇒ ⇒ ⇒ 新闸**不抢**既有码。

## 为什么**不能重跑规则**

源文件在 preview 之后**已删** ⇒ ⇒ ⇒ commit 阶段拿不到原文
⇒ ⇒ ⇒ 只能吃 preview 时算好并存进 `sim_imports.conflict_report_json`
的那份报告 ⇒ ⇒ ⇒ 本闸读那份 JSON（与 PRO/II 闸同一条规则）。
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.project import Project, Workspace
from app.models.sim_import import SimImport, SimImportStatus, SimImportType
from app.services.import_service import ImportService


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        return proj

    return _make


async def _make_import(
    db: AsyncSession, proj: Project, *, conflict_report: dict | None
) -> SimImport:
    """造一条 PREVIEW 状态的 `sim_imports` 行（**不跑规则** ⇒ 报告是给定的）。"""
    now = datetime.now(UTC)
    row = SimImport(
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        import_type=SimImportType.EXCEL,
        status=SimImportStatus.PREVIEW,
        source_file_name="streams.xlsx",
        preview_streams_json=[],
        preview_towers_json=[],
        conflict_report_json=conflict_report,
        warnings_json=[],
        created_by=uuid.uuid4(),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(row)
    await db.flush()
    return row


def _report_with_blocks() -> dict:
    return {
        "blocks": [
            {
                "level": "BLOCK",
                "code": "SIM-V03",
                "message": "压力超出量程",
                "stream_name": "S-1",
                "unit_id": None,
                "field": "press",
            }
        ],
        "warnings": [],
        "infos": [],
        "stats": {"BLOCK": 1, "WARN": 0, "INFO": 0, "TOTAL": 1},
    }


def _report_without_blocks() -> dict:
    return {
        "blocks": [],
        "warnings": [],
        "infos": [],
        "stats": {"BLOCK": 0, "WARN": 0, "INFO": 0, "TOTAL": 0},
    }


@pytest.mark.asyncio
async def test_commit_rejects_when_preview_report_has_blocks(db, make_project):
    """⚠️ **核心行为**：preview 报告里有 BLOCK ⇒ ⇒ ⇒ commit 拒（422）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=_report_with_blocks())

    with pytest.raises(PcsError) as exc:
        await ImportService.commit_excel_stateful(
            db, import_id=row.import_id, actor=uuid.uuid4()
        )

    assert exc.value.code == "SIM_IMPORT_BLOCKED"
    assert exc.value.status == 422


@pytest.mark.asyncio
async def test_commit_rejects_and_does_not_mark_committed(db, make_project):
    """⚠️ 被拒 ⇒ ⇒ ⇒ **不许**把状态改成 COMMITTED（否则重试也进不去）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=_report_with_blocks())

    with pytest.raises(PcsError):
        await ImportService.commit_excel_stateful(
            db, import_id=row.import_id, actor=uuid.uuid4()
        )

    await db.refresh(row)
    assert row.status == SimImportStatus.PREVIEW
    assert row.committed_at is None


@pytest.mark.asyncio
async def test_commit_succeeds_when_no_blocks(db, make_project):
    """⚠️ **正向对照**：没有 BLOCK ⇒ ⇒ ⇒ 照常落库（闸不许过拦）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=_report_without_blocks())

    result = await ImportService.commit_excel_stateful(
        db, import_id=row.import_id, actor=uuid.uuid4()
    )

    assert result["import_id"] == row.import_id
    await db.refresh(row)
    assert row.status == SimImportStatus.COMMITTED


@pytest.mark.asyncio
async def test_commit_allows_when_report_is_absent(db, make_project):
    """⚠️ **没有报告**（老数据 / 解析失败退化）⇒ ⇒ ⇒ **不拦**
    （⇒ 「没有证据」不等于「有罪」⇒ 否则老导入全卡死）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=None)

    result = await ImportService.commit_excel_stateful(
        db, import_id=row.import_id, actor=uuid.uuid4()
    )

    assert result["import_id"] == row.import_id


@pytest.mark.asyncio
async def test_state_gate_still_wins_over_the_block_gate(db, make_project):
    """⚠️ **闸序**：已 COMMITTED 的导入再 commit ⇒ ⇒ ⇒ **409**（不是 422）
    ⇒ ⇒ ⇒ 既有错误码**优先**（本闸不许抢码）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=_report_with_blocks())
    row.status = SimImportStatus.COMMITTED
    await db.flush()

    with pytest.raises(PcsError) as exc:
        await ImportService.commit_excel_stateful(
            db, import_id=row.import_id, actor=uuid.uuid4()
        )

    assert exc.value.code == "SIM_IMPORT_INVALID_STATE"
    assert exc.value.status == 409


@pytest.mark.asyncio
async def test_expiry_gate_still_wins_over_the_block_gate(db, make_project):
    """⚠️ **闸序**：已过期的导入 ⇒ ⇒ ⇒ **410**（不是 422）。"""
    proj = await make_project()
    row = await _make_import(db, proj, conflict_report=_report_with_blocks())
    row.expires_at = datetime.now(UTC) - timedelta(hours=1)
    await db.flush()

    with pytest.raises(PcsError) as exc:
        await ImportService.commit_excel_stateful(
            db, import_id=row.import_id, actor=uuid.uuid4()
        )

    assert exc.value.code == "SIM_IMPORT_EXPIRED"
    assert exc.value.status == 410
