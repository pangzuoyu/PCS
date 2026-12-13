"""基准大气压快照列**暴露到 API**（批 N · TODO-265）。

## 为什么有本文件

批 M（TODO-264）给 `streams` / `stream_state_points` 加了**快照列
`atmosphere_pa`**（该行 `press`（MPaG）的基准大气压 Pa，写入时钉死）
⇒ ⇒ ⇒ 但它**只在 DB 里** ⇒ ⇒ ⇒ 用户/前端**看不到每行用的是哪个基准**
⇒ ⇒ ⇒ 本批把它挂到**响应契约**上。

## 本文件钉三件事

1. **物流响应里有 `atmosphere_pa`**（有值时是那个值）；
2. **存量 `NULL` 行也返回 200**（不是 500）⇒ ⇒ ⇒ ⇒ 契约里它**必须可空**
   —— 做成必填 ⇒ ⇒ `ResponseValidationError` ⇒ ⇒ 整个端点 500；
3. **状态点响应里也有 `atmosphere_pa`**（继承父物流的基准）。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Stream, StreamStatePoint, Workspace

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="基准暴露测试",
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


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject="test-designer", role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


async def _make_stream(
    db: AsyncSession, project: Project, *, atmosphere_pa: float | None
) -> Stream:
    stream = Stream(
        stream_name=f"S-{uuid.uuid4().hex[:6]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        phase="LIQUID",
        temp=25.0,
        press=0.5,
        mass_flow=1000.0,
        sign_status="DRAFT",
        approval_depth=1,
        record_hash="0" * 16,
        atmosphere_pa=atmosphere_pa,
    )
    db.add(stream)
    await db.commit()
    return stream


# ---------------------------------------------------------------------------
# ① 物流响应带 `atmosphere_pa`（有值）
# ---------------------------------------------------------------------------


async def test_stream_response_exposes_atmosphere_pa(
    strict_client, db: AsyncSession, make_project, designer_headers, grant_actor_project
):
    """⚠️ **每行的基准要能看见** —— 这是 TODO-265 的全部意义。"""
    project = await make_project()
    await grant_actor_project("test-designer", project.project_id)
    stream = await _make_stream(db, project, atmosphere_pa=90000.0)

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}", headers=designer_headers
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert "atmosphere_pa" in body, "物流响应少了 atmosphere_pa（用户看不到每行基准）"
    assert body["atmosphere_pa"] == pytest.approx(90000.0)


# ---------------------------------------------------------------------------
# ② 存量 `NULL` 行 ⇒ **200 + null**（不许 500）
# ---------------------------------------------------------------------------


async def test_stream_response_with_null_atmosphere_is_200(
    strict_client, db: AsyncSession, make_project, designer_headers, grant_actor_project
):
    """⚠️ **可空是硬要求** —— 存量行（回填脚本没跑 / 裸写）`NULL` ⇒
    契约若把它设成必填 ⇒ ⇒ `ResponseValidationError` ⇒ ⇒ 端点 500。"""
    project = await make_project()
    await grant_actor_project("test-designer", project.project_id)
    stream = await _make_stream(db, project, atmosphere_pa=None)

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}", headers=designer_headers
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["atmosphere_pa"] is None


async def test_stream_list_with_null_atmosphere_is_200(
    strict_client, db: AsyncSession, make_project, designer_headers, grant_actor_project
):
    """⚠️ **列表端点**同样不许 500（一个 NULL 行就能打挂整个列表页）。"""
    project = await make_project()
    await grant_actor_project("test-designer", project.project_id)
    await _make_stream(db, project, atmosphere_pa=None)

    r = await strict_client.get(
        f"/api/v1/projects/{project.project_id}/streams", headers=designer_headers
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body) >= 1
    assert body[0]["atmosphere_pa"] is None


# ---------------------------------------------------------------------------
# ③ 状态点响应带 `atmosphere_pa`
# ---------------------------------------------------------------------------


async def test_state_point_response_exposes_atmosphere_pa(
    strict_client, db: AsyncSession, make_project, designer_headers, grant_actor_project
):
    """⚠️ **状态点继承父物流的基准** ⇒ ⇒ ⇒ 也要能看见。"""
    project = await make_project()
    await grant_actor_project("test-designer", project.project_id)
    stream = await _make_stream(db, project, atmosphere_pa=90000.0)
    sp = StreamStatePoint(
        stream_id=stream.stream_id,
        state_label="设计工况",
        case_type="NORMAL",
        temp=25.0,
        press=0.5,
        phase="LIQUID",
        mass_flow=1000.0,
        composition_json={},
        source_type="MANUAL",
        record_hash="0" * 16,
        atmosphere_pa=90000.0,
    )
    db.add(sp)
    await db.commit()

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}/state-points", headers=designer_headers
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body) == 1
    assert "atmosphere_pa" in body[0]
    assert body[0]["atmosphere_pa"] == pytest.approx(90000.0)


# ---------------------------------------------------------------------------
# ④ 契约棘轮：**可选 · 可空**（不是必填）
# ---------------------------------------------------------------------------


async def test_openapi_atmosphere_pa_is_optional_and_nullable() -> None:
    """⚠️ 契约里 `atmosphere_pa` **不得**出现在 `required` 里
    ⇒ ⇒ ⇒ 否则存量 `NULL` 行 ⇒ 响应校验 500。

    （变异自证：把 schema 里的字段改成必填 ⇒ ⇒ ⇒ 本用例必须红。）
    """
    from app.main import app

    schemas = app.openapi()["components"]["schemas"]
    for name in ("StreamResponse", "StreamStatePointResponse"):
        schema = schemas[name]
        assert "atmosphere_pa" in schema["properties"], f"{name} 契约里少了 atmosphere_pa"
        assert "atmosphere_pa" not in schema.get("required", []), (
            f"{name}.atmosphere_pa 被设成必填 ⇒ ⇒ 存量 NULL 行 ⇒ 响应校验 500"
        )
