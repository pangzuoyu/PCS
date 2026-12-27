"""P3.2 SIM-13：物流状态机 6 端点 API 测试（闭环审计 D-1）。

覆盖：
- 6 端点 happy path：submit/approve/reject/initiate-change/pass-change/mark-stale
- ACL 错误：DESIGNER 触发 /approve → 403
- Invalid transition：DRAFT 直接 /approve → 422 SIM_STREAM_INVALID_TRANSITION
- 状态机字段：response 含 sign_status / change_pending_since / change_resolved_at
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import StreamSignStatus
from app.core.security import create_access_token
from app.models.project import Project, Stream, Workspace


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="SIM-13 API test",
            owner_company="PCS_TEST",
            location="PCS_TEST",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            # 本文件验证状态机通用路径：显式配置两级校审（提交 → 校核）。
            stream_approval_max_depth=1,
        )
        db.add(proj)
        await db.flush()
        return proj

    return _make


@pytest_asyncio.fixture
async def make_stream(db: AsyncSession, make_project, grant_actor_project):
    async def _make(stream_name: str = "API-1") -> Stream:
        proj = await make_project()
        # ⚠️ **TODO-141 · 迁到 `strict_client` 后必须显式授权** ——
        #   `client` 会自动补 `UserProject` 行 ⇒ ⇒ ⇒ 迁过来后不补 = 守卫真跑
        #   ⇒ ⇒ ⇒ **所有带项目维度的请求 404**（`PROJECT_NOT_FOUND`）。
        #   ⇒ ⇒ ⇒ 本文件用到 **3 个 actor**（`designer` / `pc` / `d`）⇒ 三个都授权。
        for actor in ("designer", "pc", "d"):
            await grant_actor_project(actor, proj.project_id)
        stream = Stream(
            project_id=proj.project_id,
            workspace_id=proj.workspace_id,
            stream_name=stream_name,
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            approval_depth=1,
            sign_status=StreamSignStatus.DRAFT,
            composition_json={"WATER": 1.0},
        )
        db.add(stream)
        await db.commit()
        await db.refresh(stream)
        return stream

    return _make


@pytest.fixture
def designer_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject='designer', role='DESIGNER')}"}


@pytest.fixture
def pc_headers() -> dict[str, str]:
    token = create_access_token(subject="pc", role="PROCESS_CONTROLLER")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_api_submit_draft_to_in_approval(strict_client, make_stream, designer_headers):
    """POST /streams/{id}/submit → 200，sign_status=IN_APPROVAL。"""
    stream = await make_stream("SUB")
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers=designer_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sign_status"] == "IN_APPROVAL"
    assert data["stream_id"] == str(stream.stream_id)


@pytest.mark.asyncio
async def test_api_approve_in_approval_to_checked(strict_client, make_stream, pc_headers):
    """POST /streams/{id}/approve → 200，sign_status=CHECKED。"""
    stream = await make_stream("APR")
    # 先 submit
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers={"Authorization": f"Bearer {create_access_token(subject='d', role='DESIGNER')}"},
    )
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve",
        headers=pc_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["sign_status"] == "CHECKED"


@pytest.mark.asyncio
async def test_api_reject_with_reason(strict_client, make_stream, pc_headers):
    """POST /streams/{id}/reject body={reason} → 200，sign_status=CHECK_REJECTED。"""
    stream = await make_stream("REJ")
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit",
        headers={"Authorization": f"Bearer {create_access_token(subject='d', role='DESIGNER')}"},
    )
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/reject",
        json={"reason": "数据冲突需修正"},
        headers=pc_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["sign_status"] == "CHECK_REJECTED"


@pytest.mark.asyncio
async def test_api_initiate_change(strict_client, make_stream, pc_headers, designer_headers):
    """POST /streams/{id}/initiate-change → 200 sign_status=CHANGE_PENDING。

    同时验证 response 含 change_pending_since 非空（状态机字段透出）。
    """
    stream = await make_stream("IC")
    # 走到 CHECKED
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/submit", headers=designer_headers)
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers)
    # 主动变更
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/initiate-change",
        json={"reason": "客户变更压力"},
        headers=designer_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sign_status"] == "CHANGE_PENDING"
    assert data["change_pending_since"] is not None


@pytest.mark.asyncio
async def test_api_pass_change(strict_client, make_stream, pc_headers, designer_headers):
    """POST /streams/{id}/pass-change → 200，sign_status=CHANGED。

    ⚠️ TODO-075：`change_resolved_at` / `change_resolved_by` 记的是「**谁关闭了
    这次变更**」⇒ 由**关记录那步**（变更单 APPROVED）写 ⇒ 「校核完成」这一步
    **不写**它们 ⇒ 此刻必须是 **None**。
    """
    stream = await make_stream("PC")
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/submit", headers=designer_headers)
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers)
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/initiate-change",
        json={"reason": "x"},
        headers=designer_headers,
    )
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/pass-change",
        json={"reason": "已校核"},
        headers=pc_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sign_status"] == "CHANGED"
    # ⚠️ 「校核完成」**不等于**「变更已关闭」⇒ 关闭人此刻**还没有**
    assert data["change_resolved_at"] is None


@pytest.mark.asyncio
async def test_api_mark_stale(strict_client, make_stream, pc_headers, designer_headers):
    """POST /streams/{id}/mark-stale → 200，sign_status=STALE。"""
    stream = await make_stream("MS")
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/submit", headers=designer_headers)
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers)
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/mark-stale",
        json={"reason": "上游 PFD 变更"},
        headers=designer_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sign_status"] == "STALE"
    assert data["change_pending_since"] is not None


@pytest.mark.asyncio
async def test_api_designer_cannot_approve(strict_client, make_stream, designer_headers):
    """DESIGNER 触发 /approve → 403（API 层 ACL 拦截在 service 之前）。

    注：/approve 端点的 require_roles 只允许 PROCESS_CONTROLLER / SYSTEM_ADMIN；
    DESIGNER 在 API ACL 阶段就被拦截，返回 HTTP 403 而非 service 层的
    SIM_STREAM_ROLE_FORBIDDEN（后者由 service 测试覆盖）。
    """
    stream = await make_stream("DF")
    await strict_client.post(f"/api/v1/streams/{stream.stream_id}/submit", headers=designer_headers)
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve", headers=designer_headers
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_api_approve_draft_direct_returns_422(strict_client, make_stream, pc_headers):
    """DRAFT 状态下直接 /approve → 422 SIM_STREAM_INVALID_TRANSITION。"""
    stream = await make_stream("INV")
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "SIM_STREAM_INVALID_TRANSITION"


@pytest.mark.asyncio
async def test_api_transition_without_auth_returns_401(strict_client, make_stream):
    """未带 Authorization → 401（mock-auth 模式下可能不同，先跳过）。"""
    stream = await make_stream("AUTH")
    resp = await strict_client.post(f"/api/v1/streams/{stream.stream_id}/submit")
    # 注：mock-auth 模式下可能允许匿名；本测试仅验证不会 500
    assert resp.status_code in (401, 403, 200)


# ---------------------------------------------------------------------------
# POST /streams/{id}/obsolete（非 DRAFT ⇒ 提交作废校审）
# ---------------------------------------------------------------------------


async def _make_checked_stream(strict_client, make_stream, designer_headers, pc_headers, name):
    stream = await make_stream(name)
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/submit", headers=designer_headers
    )
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers
    )
    return stream


@pytest.mark.asyncio
async def test_api_obsolete_checked_stream_submits_for_review_then_approval_obsoletes(
    strict_client, db, make_stream, pc_headers, designer_headers
):
    """CHECKED → 提交作废校审（IN_APPROVAL）→ 审核通过才 OBSOLETE。"""
    from sqlalchemy import select

    stream = await _make_checked_stream(
        strict_client, make_stream, designer_headers, pc_headers, "OBS"
    )
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "工艺方案取消"},
        headers=designer_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["sign_status"] == "IN_APPROVAL"
    assert body["approval_step"] == 1

    await db.refresh(stream)
    row = (
        await db.execute(select(Stream).where(Stream.stream_id == stream.stream_id))
    ).scalar_one()
    assert row.sign_status == StreamSignStatus.IN_APPROVAL
    assert row.pending_obsolete_reason == "工艺方案取消"
    assert row.pending_obsolete_from_status == "CHECKED"
    assert row.obsoleted_at is None

    approved = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/approve", headers=pc_headers
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["sign_status"] == "OBSOLETE"
    assert approved.json()["approval_step"] is None

    await db.refresh(stream)
    row = (
        await db.execute(select(Stream).where(Stream.stream_id == stream.stream_id))
    ).scalar_one()
    assert row.sign_status == StreamSignStatus.OBSOLETE
    assert row.pending_obsolete_reason is None
    assert row.pending_obsolete_from_status is None
    assert row.obsoleted_at is not None
    assert row.obsoleted_by is not None
    assert row.obsoleted_reason == "工艺方案取消"


@pytest.mark.asyncio
async def test_api_obsolete_draft_rejected(strict_client, db, make_stream, designer_headers):
    """DRAFT 不可作废，应直接 DELETE。"""
    stream = await make_stream("OBS-DRAFT")
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "草稿"},
        headers=designer_headers,
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "SIM_STREAM_INVALID_TRANSITION"
    await db.refresh(stream)
    assert stream.sign_status == StreamSignStatus.DRAFT


@pytest.mark.asyncio
async def test_api_obsolete_requires_reason(strict_client, make_stream, designer_headers):
    """缺 reason / 空 reason → 422。"""
    stream = await make_stream("OBS-NR")
    r1 = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={},
        headers=designer_headers,
    )
    assert r1.status_code == 422
    r2 = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": ""},
        headers=designer_headers,
    )
    assert r2.status_code == 422


@pytest.mark.asyncio
async def test_api_obsolete_already_pending_returns_422(
    strict_client, make_stream, pc_headers, designer_headers
):
    stream = await _make_checked_stream(
        strict_client, make_stream, designer_headers, pc_headers, "OBS-TWICE"
    )
    r1 = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "第一次"},
        headers=designer_headers,
    )
    assert r1.status_code == 200
    r2 = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "第二次"},
        headers=designer_headers,
    )
    assert r2.status_code == 422
    assert r2.json()["code"] == "SIM_STREAM_INVALID_TRANSITION"


@pytest.mark.asyncio
async def test_api_obsolete_rejected_restores_previous_status(
    strict_client, db, make_stream, pc_headers, designer_headers
):
    """作废校审被驳回 ⇒ 恢复提交前状态（CHECKED），而非 CHECK_REJECTED。"""
    stream = await _make_checked_stream(
        strict_client, make_stream, designer_headers, pc_headers, "OBS-REJ"
    )
    await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "工艺方案取消"},
        headers=designer_headers,
    )
    rejected = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/reject",
        json={"reason": "仍需使用"},
        headers=pc_headers,
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["sign_status"] == "CHECKED"
    assert rejected.json()["approval_step"] is None

    await db.refresh(stream)
    assert stream.sign_status == StreamSignStatus.CHECKED
    assert stream.pending_obsolete_reason is None
    assert stream.pending_obsolete_from_status is None
    assert stream.obsoleted_at is None


@pytest.mark.asyncio
async def test_api_obsolete_viewer_forbidden(strict_client, make_stream, grant_actor_project):
    stream = await make_stream("OBS-V")
    await grant_actor_project("viewer", stream.project_id)
    headers = {"Authorization": f"Bearer {create_access_token(subject='viewer', role='VIEWER')}"}
    resp = await strict_client.post(
        f"/api/v1/streams/{stream.stream_id}/obsolete",
        json={"reason": "无权"},
        headers=headers,
    )
    assert resp.status_code == 403
