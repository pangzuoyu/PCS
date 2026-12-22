"""CHECKER/APPROVER 校审可见性与审批动作。

回归：
- APPROVER 登录能看到待审批（IN_APPROVAL）物流；
- CHECKER 只能看到待校审（IN_APPROVAL）物流，DRAFT 等状态不可见（列表不返回、
  详情/子资源按「不存在」404）；
- CHECKER / APPROVER 可批准或拒绝待校审物流；
- 其它写端点保持原 ACL（CHECKER 仍是 403）。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Stream, StreamStatePoint, Workspace

pytestmark = pytest.mark.asyncio


@pytest.fixture
def checker_headers() -> dict[str, str]:
    token = create_access_token(subject="checker-reader", role="CHECKER")
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="CHECKER 只读测试",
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


@pytest_asyncio.fixture
async def make_stream(db: AsyncSession):
    async def _make(project: Project, sign_status: str = "IN_APPROVAL") -> Stream:
        stream = Stream(
            project_id=project.project_id,
            workspace_id=project.workspace_id,
            stream_name=f"S-{uuid.uuid4().hex[:6]}",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            sign_status=sign_status,
            approval_depth=1,
        )
        db.add(stream)
        await db.commit()
        await db.refresh(stream)
        return stream

    return _make


@pytest_asyncio.fixture
async def make_state_point(db: AsyncSession):
    async def _make(stream: Stream) -> StreamStatePoint:
        sp = StreamStatePoint(
            stream_id=stream.stream_id,
            state_label="SP-1",
            case_type="NORMAL",
            temp=80.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"7732-18-5": 1.0},
            source_type="MANUAL",
        )
        db.add(sp)
        await db.commit()
        await db.refresh(sp)
        return sp

    return _make


async def test_checker_can_read_stream_and_detail_subresources(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    make_state_point,
    checker_headers,
):
    project = await make_project()
    await grant_actor_project("checker-reader", project.project_id)
    stream = await make_stream(project)
    sp = await make_state_point(stream)

    r = await strict_client.get(
        f"/api/v1/projects/{project.project_id}/streams", headers=checker_headers
    )
    assert r.status_code == 200, r.text
    assert [item["stream_id"] for item in r.json()] == [str(stream.stream_id)]

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}", headers=checker_headers
    )
    assert r.status_code == 200, r.text
    assert r.json()["stream_id"] == str(stream.stream_id)

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}/properties", headers=checker_headers
    )
    assert r.status_code == 200, r.text

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}/state-points", headers=checker_headers
    )
    assert r.status_code == 200, r.text
    assert [item["state_point_id"] for item in r.json()] == [str(sp.state_point_id)]

    r = await strict_client.get(
        f"/api/v1/state-points/{sp.state_point_id}", headers=checker_headers
    )
    assert r.status_code == 200, r.text

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}/review-log", headers=checker_headers
    )
    assert r.status_code == 200, r.text

    r = await strict_client.get(
        f"/api/v1/lineage/streams/{stream.stream_id}/graph", headers=checker_headers
    )
    assert r.status_code == 200, r.text
    assert r.json()["root"]["record_type"] == "streams"


async def test_checker_still_cannot_write_stream(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    checker_headers,
):
    project = await make_project()
    await grant_actor_project("checker-reader", project.project_id)
    stream = await make_stream(project)

    r = await strict_client.patch(
        f"/api/v1/streams/{stream.stream_id}",
        json={"payload": {"description": "改一下"}},
        headers=checker_headers,
    )
    assert r.status_code == 403, r.text

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit", headers=checker_headers
    )
    assert r.status_code == 403, r.text


async def test_checker_stream_read_still_project_guarded(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    checker_headers,
):
    granted = await make_project()
    await grant_actor_project("checker-reader", granted.project_id)
    other = await make_project()
    stream = await make_stream(other)

    r = await strict_client.get(
        f"/api/v1/projects/{other.project_id}/streams", headers=checker_headers
    )
    assert r.status_code == 404, r.text

    r = await strict_client.get(
        f"/api/v1/streams/{stream.stream_id}", headers=checker_headers
    )
    assert r.status_code == 404, r.text

    r = await strict_client.get(
        f"/api/v1/lineage/streams/{stream.stream_id}/graph", headers=checker_headers
    )
    assert r.status_code == 404, r.text


@pytest.fixture
def approver_headers() -> dict[str, str]:
    token = create_access_token(subject="approver-reader", role="APPROVER")
    return {"Authorization": f"Bearer {token}"}


async def test_checker_cannot_see_draft_stream(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    make_state_point,
    checker_headers,
):
    project = await make_project()
    await grant_actor_project("checker-reader", project.project_id)
    draft = await make_stream(project, sign_status="DRAFT")
    sp = await make_state_point(draft)

    r = await strict_client.get(
        f"/api/v1/projects/{project.project_id}/streams", headers=checker_headers
    )
    assert r.status_code == 200, r.text
    assert r.json() == []

    r = await strict_client.get(
        f"/api/v1/streams/{draft.stream_id}", headers=checker_headers
    )
    assert r.status_code == 404, r.text

    for path in (
        f"/api/v1/streams/{draft.stream_id}/properties",
        f"/api/v1/streams/{draft.stream_id}/state-points",
        f"/api/v1/state-points/{sp.state_point_id}",
        f"/api/v1/streams/{draft.stream_id}/review-log",
    ):
        r = await strict_client.get(path, headers=checker_headers)
        assert r.status_code == 404, (path, r.text)


async def test_approver_can_see_and_approve_submitted_stream(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    approver_headers,
):
    project = await make_project()
    await grant_actor_project("approver-reader", project.project_id)
    stream = await make_stream(project, sign_status="IN_APPROVAL")

    r = await strict_client.get(
        f"/api/v1/projects/{project.project_id}/streams", headers=approver_headers
    )
    assert r.status_code == 200, r.text
    assert [item["stream_id"] for item in r.json()] == [str(stream.stream_id)]

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve", headers=approver_headers
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "CHECKED"


async def test_checker_can_reject_submitted_stream(
    grant_actor_project,
    strict_client,
    make_project,
    make_stream,
    checker_headers,
):
    project = await make_project()
    await grant_actor_project("checker-reader", project.project_id)
    stream = await make_stream(project, sign_status="IN_APPROVAL")

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/reject",
        json={"reason": "数据不完整"},
        headers=checker_headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "CHECK_REJECTED"
