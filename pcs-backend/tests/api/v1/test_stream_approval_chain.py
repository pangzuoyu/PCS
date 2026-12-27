"""物流多级校审链：提交 → 校核 → 审核（→ 审定）。

默认三级校审（depth=2，含设计提交）；项目模板可配置 1/2/3。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import StreamSignStatus
from app.core.security import create_access_token
from app.models.project import Project, Stream, Workspace

pytestmark = pytest.mark.asyncio


def _headers(actor: str, role: str) -> dict[str, str]:
    token = create_access_token(subject=actor, role=role)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make(max_depth: int | None = None) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="物流审批链",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            stream_approval_max_depth=max_depth,
        )
        db.add(proj)
        await db.commit()
        await db.refresh(proj)
        return proj

    return _make


@pytest_asyncio.fixture
async def make_stream(db: AsyncSession):
    async def _make(project: Project, **overrides) -> Stream:
        defaults = {
            "project_id": project.project_id,
            "workspace_id": project.workspace_id,
            "stream_name": f"S-{uuid.uuid4().hex[:6]}",
            "case_type": "NORMAL",
            "data_mode": "CHEMICAL",
            "source_type": "MANUAL",
            "approval_depth": 1,
            "sign_status": StreamSignStatus.DRAFT,
            "composition_json": {"WATER": 1.0},
        }
        defaults.update(overrides)
        stream = Stream(**defaults)
        db.add(stream)
        await db.commit()
        await db.refresh(stream)
        return stream

    return _make


async def _setup_applicant_and_chain(grant_actor_project, project):
    for actor in ("chain-designer", "chain-checker", "chain-reviewer", "chain-approver"):
        await grant_actor_project(actor, project.project_id)


async def test_default_three_level_chain_requires_checker_then_reviewer(
    strict_client, make_project, make_stream, grant_actor_project
):
    project = await make_project()  # 未配置 ⇒ 默认三级
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project)

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=_headers("chain-designer", "DESIGNER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 1

    # 校对直接批准 → 自动进入审核环节（仍待审）
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 2

    # 审核批准 → 最终已审核
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "CHECKED"
    assert r.json()["approval_step"] is None


async def test_four_level_chain_checker_reviewer_approver(
    strict_client, make_project, make_stream, grant_actor_project
):
    project = await make_project(max_depth=3)
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project)

    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=_headers("chain-designer", "DESIGNER"),
    )
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 2

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 3

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-approver", "APPROVER"),
    )
    assert r.status_code == 200
    assert r.json()["sign_status"] == "CHECKED"


async def test_two_level_project_finishes_after_checker(
    strict_client, make_project, make_stream, grant_actor_project
):
    project = await make_project(max_depth=1)
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project)

    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=_headers("chain-designer", "DESIGNER"),
    )
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    assert r.status_code == 200
    assert r.json()["sign_status"] == "CHECKED"


async def test_approval_role_must_match_current_step(
    strict_client, make_project, make_stream, grant_actor_project
):
    project = await make_project()
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project)
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=_headers("chain-designer", "DESIGNER"),
    )

    # 第 1 步需 CHECKER，REVIEWER 越级 ⇒ 403
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.status_code == 403, r.text

    # CHECKER 通过后第 2 步需 REVIEWER，CHECKER 越级 ⇒ 403
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    assert r.status_code == 403, r.text


async def test_reject_at_intermediate_step_clears_step(
    strict_client, make_project, make_stream, grant_actor_project
):
    project = await make_project()
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project)
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=_headers("chain-designer", "DESIGNER"),
    )
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/reject",
        json={"reason": "审核退回"},
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.status_code == 200
    assert r.json()["sign_status"] == "CHECK_REJECTED"
    assert r.json()["approval_step"] is None


async def test_pending_obsolete_follows_default_chain_and_final_reviewer_obsoletes(
    strict_client, db, make_project, make_stream, grant_actor_project
):
    project = await make_project()
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project, sign_status=StreamSignStatus.CHECKED)

    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "工艺方案取消"},
        headers=_headers("chain-designer", "DESIGNER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 1

    # 校对通过 → 仍待审（审核环节）
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "IN_APPROVAL"
    assert r.json()["approval_step"] == 2

    # 审核（REVIEWER）最终批准 → OBSOLETE
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "OBSOLETE"
    assert r.json()["approval_step"] is None

    await db.refresh(stream)
    assert stream.sign_status == StreamSignStatus.OBSOLETE
    assert stream.obsoleted_reason == "工艺方案取消"
    assert stream.pending_obsolete_reason is None
    assert stream.pending_obsolete_from_status is None


async def test_pending_obsolete_rejected_at_reviewer_restores_checked(
    strict_client, db, make_project, make_stream, grant_actor_project
):
    project = await make_project()
    await _setup_applicant_and_chain(grant_actor_project, project)
    stream = await make_stream(project, sign_status=StreamSignStatus.CHECKED)

    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "工艺方案取消"},
        headers=_headers("chain-designer", "DESIGNER"),
    )
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=_headers("chain-checker", "CHECKER"),
    )
    r = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/reject",
        json={"reason": "仍需使用"},
        headers=_headers("chain-reviewer", "REVIEWER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "CHECKED"
    assert r.json()["approval_step"] is None

    await db.refresh(stream)
    assert stream.sign_status == StreamSignStatus.CHECKED
    assert stream.pending_obsolete_reason is None
    assert stream.pending_obsolete_from_status is None
    assert stream.obsoleted_at is None
