"""P3.x SIM-27: 9 类 sim imports 查询端点 测试。

spec §5.5：sim_imports 9 维度查询覆盖（通过 query params + 5 GET 端点）。
9 维度：project_id / status / import_type / source_file_name / banner_version /
       created_by / date_from+date_to / has_warnings / convergence_status

5 GET 端点：
- GET /projects/{project_id}/imports（paginated list + 8 query param 过滤）
- GET /imports/{import_id}（单条 fetch）
- GET /imports/{import_id}/warnings（关联 warnings）
- GET /imports/{import_id}/preview-streams（status==PREVIEW 才可读）
- GET /imports/expired（批量列已过期）
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.sim_import import (
    SimImport,
    SimImportStatus,
    SimImportType,
    SimImportWarning,
    SimImportWarningSeverity,
)

# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject="sim27-test", role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    from app.models.project import Project, Workspace

    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="SIM27 测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        await db.refresh(proj)
        return proj

    return _make


def _mk(
    db,
    project_id,
    workspace_id,
    *,
    status=SimImportStatus.PREVIEW,
    type_=SimImportType.PROII,
    source="sample.inp",
    convergence=None,
    preview_streams=None,
    expires_at=None,
    warnings=None,
):
    return SimImport(
        project_id=project_id,
        workspace_id=workspace_id,
        import_type=type_,
        status=status,
        source_file_name=source,
        convergence_status=convergence,
        banner_version="8.5",
        preview_streams_json=preview_streams or {},
        warnings_json=warnings or [],
        created_by=uuid.uuid4(),
        expires_at=expires_at or (datetime.now(UTC) + timedelta(hours=24)),
    )


# ---------------------------------------------------------------------------
# 1) GET /projects/{project_id}/imports
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_imports_paginated(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """默认 list：返回当前 project 全部 imports。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    for _ in range(3):
        db.add(_mk(db, proj.project_id, proj.workspace_id))
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3


@pytest.mark.asyncio
async def test_list_imports_filter_by_status(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """status=COMMITTED 仅返回已提交的。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    db.add(_mk(db, proj.project_id, proj.workspace_id, status=SimImportStatus.PREVIEW))
    db.add(_mk(db, proj.project_id, proj.workspace_id, status=SimImportStatus.COMMITTED))
    db.add(_mk(db, proj.project_id, proj.workspace_id, status=SimImportStatus.EXPIRED))
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        params={"status": "COMMITTED"},
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "COMMITTED"


@pytest.mark.asyncio
async def test_list_imports_filter_by_import_type(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """import_type=EXCEL 仅返回 Excel 来源。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    db.add(_mk(db, proj.project_id, proj.workspace_id, type_=SimImportType.PROII))
    db.add(_mk(db, proj.project_id, proj.workspace_id, type_=SimImportType.EXCEL))
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        params={"import_type": "EXCEL"},
        headers=designer_headers,
    )
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["import_type"] == "EXCEL"


@pytest.mark.asyncio
async def test_list_imports_filter_by_convergence(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """convergence_status 精确匹配。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    db.add(_mk(db, proj.project_id, proj.workspace_id, convergence="CONVERGED"))
    db.add(_mk(db, proj.project_id, proj.workspace_id, convergence="NOT_CONVERGED"))
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        params={"convergence_status": "CONVERGED"},
        headers=designer_headers,
    )
    body = resp.json()
    assert body["total"] == 1


@pytest.mark.asyncio
async def test_list_imports_filter_combined(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """多条件组合：status + import_type + convergence。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    # 匹配：PROII + COMMITTED + CONVERGED
    db.add(
        _mk(
            db,
            proj.project_id,
            proj.workspace_id,
            type_=SimImportType.PROII,
            status=SimImportStatus.COMMITTED,
            convergence="CONVERGED",
        )
    )
    # 不匹配
    db.add(
        _mk(
            db,
            proj.project_id,
            proj.workspace_id,
            type_=SimImportType.EXCEL,
            status=SimImportStatus.COMMITTED,
            convergence="CONVERGED",
        )
    )
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        params={
            "status": "COMMITTED",
            "import_type": "PROII",
            "convergence_status": "CONVERGED",
        },
        headers=designer_headers,
    )
    body = resp.json()
    assert body["total"] == 1


@pytest.mark.asyncio
async def test_list_imports_pagination(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """分页：limit + offset。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    for _ in range(5):
        db.add(_mk(db, proj.project_id, proj.workspace_id))
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports",
        params={"limit": 2, "offset": 0},
        headers=designer_headers,
    )
    body = resp.json()
    assert body["total"] == 5
    assert len(body["items"]) == 2


# ---------------------------------------------------------------------------
# 2) GET /imports/{import_id}
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_import_by_id(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """单条 fetch。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    imp = _mk(db, proj.project_id, proj.workspace_id, source="test.inp")
    db.add(imp)
    await db.commit()
    await db.refresh(imp)

    resp = await strict_client.get(
        f"/api/v1/imports/{imp.import_id}",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["import_id"] == str(imp.import_id)
    assert body["source_file_name"] == "test.inp"


@pytest.mark.asyncio
async def test_get_import_by_id_not_found(strict_client, designer_headers):
    """不存在 → 404。"""
    resp = await strict_client.get(
        f"/api/v1/imports/{uuid.uuid4()}",
        headers=designer_headers,
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# 3) GET /imports/{import_id}/preview-streams
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_preview_streams_blocked_when_committed(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """preview-streams 仅 PREVIEW 状态可读；COMMITTED → 410。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    imp = _mk(
        db,
        proj.project_id,
        proj.workspace_id,
        status=SimImportStatus.COMMITTED,
        preview_streams={"streams": [{"id": "S1"}]},
    )
    db.add(imp)
    await db.commit()
    await db.refresh(imp)

    resp = await strict_client.get(
        f"/api/v1/imports/{imp.import_id}/preview-streams",
        headers=designer_headers,
    )
    assert resp.status_code == 410


@pytest.mark.asyncio
async def test_get_preview_streams_ok_when_preview(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """PREVIEW 状态可读。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    imp = _mk(
        db,
        proj.project_id,
        proj.workspace_id,
        status=SimImportStatus.PREVIEW,
        preview_streams={"streams": [{"id": "S1"}]},
    )
    db.add(imp)
    await db.commit()
    await db.refresh(imp)

    resp = await strict_client.get(
        f"/api/v1/imports/{imp.import_id}/preview-streams",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["streams"][0]["id"] == "S1"


@pytest.mark.asyncio
async def test_get_preview_streams_ok_when_preview_stored_as_a_list(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """⚠️ **PRO/II 导入把 preview 存成 `list`**（SIM/Excel 导入存 dict）
    ⇒ 端点声明 `-> dict` ⇒ 直接返回 list ⇒ FastAPI 校验失败 ⇒ **500**
    ⇒ ⇒ 读侧**归一**（不迁数据、不改契约）⇒ 返回 `{"streams": [...]}`。

    ⚠️ 这个端点在**快车道**里是绿的 —— 既有测试只喂 dict 形状
    ⇒ ⇒ 这条把「list 形状」也钉住（P10-B 的 E2E-002 撞出来的）。
    """
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    imp = _mk(
        db,
        proj.project_id,
        proj.workspace_id,
        status=SimImportStatus.PREVIEW,
        preview_streams=[{"stream_name": "FEED", "mass_flow": 100000.0}],
    )
    db.add(imp)
    await db.commit()
    await db.refresh(imp)

    resp = await strict_client.get(
        f"/api/v1/imports/{imp.import_id}/preview-streams",
        headers=designer_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["streams"][0]["stream_name"] == "FEED"


# ---------------------------------------------------------------------------
# 4) GET /imports/{import_id}/warnings
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_warnings_for_import(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """列出指定 import 的所有 warnings（按 severity 排序）。"""
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    imp = _mk(db, proj.project_id, proj.workspace_id)
    db.add(imp)
    await db.flush()
    db.add(
        SimImportWarning(
            import_id=imp.import_id,
            severity=SimImportWarningSeverity.WARN,
            message="WARN msg",
        )
    )
    db.add(
        SimImportWarning(
            import_id=imp.import_id,
            severity=SimImportWarningSeverity.INFO,
            message="INFO msg",
        )
    )
    await db.commit()

    resp = await strict_client.get(
        f"/api/v1/imports/{imp.import_id}/warnings",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2


# ---------------------------------------------------------------------------
# 5) GET /imports/expired
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_expired(strict_client, designer_headers, db, make_project, grant_project):
    """列 expires_at < now 的 imports（**只限我被授权的项目**）。

    ⚠️ **批 S2h**（TODO-129 后半）：端点现在按 `user_projects` 过滤
    ⇒ ⇒ ⇒ 本测试**必须**给 designer 用户**造一条授权行**
    ⇒ ⇒ ⇒ 否则响应为空（= 跨项目读被堵住 ⇒ 是**正确**行为）。
    """
    proj = await make_project()
    await grant_project(
        uuid.uuid5(uuid.NAMESPACE_DNS, "sim27-test"), proj.project_id,
    )
    db.add(
        _mk(
            db,
            proj.project_id,
            proj.workspace_id,
            expires_at=datetime.now(UTC) - timedelta(hours=24),
        )
    )
    db.add(
        _mk(
            db,
            proj.project_id,
            proj.workspace_id,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
    )
    await db.commit()

    resp = await strict_client.get(
        "/api/v1/imports/expired",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1

# ---------------------------------------------------------------------------
# 3b) preview-streams 的**契约形状**（P10-F · 评审 #13）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_preview_streams_response_model_declares_the_streams_key():
    """契约里必须能读到 `streams` 键 ⇒ 客户端不必靠试。

    ⚠️ 此前该端点是 `-> dict` 且**没有** `response_model`
    ⇒ OpenAPI 的 200 形状是 `{"type": "object"}`
    ⇒ 前端生成的类型是 `object` ⇒ **只能靠试**。
    ⇒ ⇒ 与同文件另外 4 个兄弟端点（都显式写了 `response_model=`）口径不一致。
    """
    from app.main import app

    op = app.openapi()["paths"]["/api/v1/imports/{import_id}/preview-streams"]["get"]
    schema = op["responses"]["200"]["content"]["application/json"]["schema"]
    ref = schema.get("$ref", "")
    assert ref.endswith("SimImportPreviewStreamsResponse"), schema


@pytest.mark.asyncio
async def test_preview_streams_reads_both_historical_shapes(
    grant_actor_project, strict_client, designer_headers, db, make_project
):
    """老数据是 `list`、归一化后是 `dict` ⇒ **两种都要能读**。

    ⚠️ 为什么这条必须有：加了 `response_model` 之后，读侧若把
    `isinstance(payload, list)` 分支删掉 ⇒ 老数据（list）会**直接 500**
    ⇒ ⇒ 「修了契约、炸了老数据」这类回归没有钉子。

    ⚠️ 形状事实（2026-11-17 核）：`app/services/import_service.py:496` 与 `:612`
    **两个写入点都存 list** ⇒ 注释里「SIM/Excel 导入存 dict」那句与事实相反。
    """
    proj = await make_project()







    await grant_actor_project("sim27-test", proj.project_id)

    old_row = _mk(
        db,
        proj.project_id,
        proj.workspace_id,
        status=SimImportStatus.PREVIEW,
        preview_streams=[{"stream_name": "FEED", "mass_flow": 100000.0}],
    )
    new_row = _mk(
        db,
        proj.project_id,
        proj.workspace_id,
        status=SimImportStatus.PREVIEW,
        preview_streams={"streams": [{"stream_name": "FEED2", "mass_flow": 1.0}]},
    )
    db.add(old_row)
    db.add(new_row)
    await db.commit()

    for row, expected in ((old_row, "FEED"), (new_row, "FEED2")):
        resp = await strict_client.get(
            f"/api/v1/imports/{row.import_id}/preview-streams",
            headers=designer_headers,
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["streams"][0]["stream_name"] == expected
