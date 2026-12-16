"""Records API 端到端（Sprint 2）。

P7-7+ BLOCKER-3 集成后:
- create_piping / transition_piping / obsolete_piping 改用 Depends(current_actor)
  (修 IDOR — query user_id/actor_role 客户端可任意伪造)
- 测试用 _auth_headers(user_id, role) helper 生成带 user_id + role 声明的 JWT

⚠️ **P10-F · F3（TODO-179 / 180 / 182）**：本文件此前：
① **读端点不带任何 token**（把「匿名可读」钉成了正常行为）⇒ ⇒ 现在**要登录**；
② 建的 FORMAL 工作区**没有项目** ⇒ ⇒ 而 `POST /records/piping` 现在要求
   「payload 的 `project_id` == 工作区的 `project_id`」⇒ ⇒ ⇒ 工作区**必须**
   属于一个项目（**人裁决 2026-11-18 · TODO-169**：FORMAL 必然有项目）。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


def _auth_headers(user_id: str, role: str = "DESIGNER") -> dict[str, str]:
    """构造带 user_id + role 声明的 Authorization header (BLOCKER-3 P7-7+)."""
    token = create_access_token(
        subject="test-records",
        role=role,
        extra={"user_id": str(user_id)},
    )
    return {"Authorization": f"Bearer {token}"}


async def _make_formal_ws(strict_client, db_session, user_id: str, project_id: str) -> str:
    """建一个**属于该项目**的 FORMAL 工作区（**生产形状**）。

    ⚠️ **2026-11-18 · P10-F 评审的 P0 修**：工作区与项目的绑定真相源 =
    **反查 `projects.workspace_id`** ⇒ ⇒ 只填 `workspaces.project_id`
    那一列**不算数** ⇒ ⇒ 必须**真有 Project 行**挂在这个工作区上。

    ⇒ ⇒ 顺序：**工作区先建**（`project_id` 留空）→ **Project 行后建**
    （`workspace_id` 指向它）⇒ ⇒ 与 `POST /projects` 的顺序一致
    ⇒ ⇒ 也不会撞 FK（`workspaces.project_id` → `projects.project_id`）。
    """
    r = await strict_client.post(
        "/api/v1/workspaces",
        params={"owner_id": user_id},
        json={"workspace_type": "FORMAL", "name": "formal"},
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 201, r.text
    ws_id = r.json()["workspace_id"]

    from app.models.project import Project

    pid = uuid.UUID(project_id)
    db_session.add(Project(
        project_id=pid,
        project_no=f"T-{pid.hex[:12]}",
        project_name="records-test",
        owner_company="PCS",
        location="test",
        project_type="test",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=uuid.UUID(ws_id),
    ))
    await db_session.commit()
    return ws_id


async def _make_personal_ws(strict_client, user_id: str) -> str:
    """建一个 **PERSONAL** 工作区（无项目 ⇒ ⇒ owner 口径）。"""
    r = await strict_client.post(
        "/api/v1/workspaces",
        params={"owner_id": user_id},
        json={"workspace_type": "PERSONAL", "name": "personal"},
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 201, r.text
    return r.json()["workspace_id"]


async def _create_piping(strict_client, ws_id: str, user_id: str, project_id: str,
                         line_no: str = "P-100"):
    r = await strict_client.post(
        f"/api/v1/records/piping?workspace_id={ws_id}",
        json={
            "project_id": project_id,
            "line_no": line_no,
            "norm_oper_press": 1.0,
            "max_oper_press": 1.5,
            "norm_oper_temp": 40.0,
            "max_oper_temp": 80.0,
            "design_press": 2.0,
            "design_temp": 100.0,
            "piping_category": "GC2",
            "pressure_test_medium": "WATER",
            "pressure_test_press": 3.0,
            "check_class": "II",
        },
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200, r.text
    return r.json()["pipe_id"]


async def test_create_piping_in_formal(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    assert pipe_id


async def test_create_piping_in_personal_403(strict_client, user_id):
    ws_id = await _make_personal_ws(strict_client, user_id)
    r = await strict_client.post(
        f"/api/v1/records/piping?workspace_id={ws_id}",
        json={
            "project_id": "00000000-0000-0000-0000-000000000001",
            "line_no": "P-100",
        },
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 403


async def test_transition_draft_to_in_approval(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    r = await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "SUBMIT_FOR_CHECK"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "IN_APPROVAL"


async def test_transition_in_approval_to_checked(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "SUBMIT_FOR_CHECK"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    r = await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "PASS_CHECK"},
        headers=_auth_headers(user_id, "CHECKER"),
    )
    assert r.status_code == 200
    assert r.json()["sign_status"] == "CHECKED"


async def test_transition_role_forbidden(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "SUBMIT_FOR_CHECK"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    r = await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "PASS_CHECK"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    assert r.status_code == 409


async def test_invalid_transition_409(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    r = await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "APPLY_CHANGE"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    assert r.status_code == 409


async def test_obsolete_piping(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    r = await strict_client.request(
        "DELETE",
        f"/api/v1/records/piping/{pipe_id}?workspace_id={ws_id}&reason=test",
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_status"] == "OBSOLETE"


async def test_list_piping(strict_client, user_id, project_id, db_session):
    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    await _create_piping(strict_client, ws_id, user_id, str(project_id), "P-100")
    await _create_piping(strict_client, ws_id, user_id, str(project_id), "P-101")
    r = await strict_client.get(
        f"/api/v1/records/piping?workspace_id={ws_id}",
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200
    assert len(r.json()) == 2


async def test_snapshot_created_for_apply_change(strict_client, user_id, project_id, db_session):
    """apply_change 触发快照创建。"""

    ws_id = await _make_formal_ws(strict_client, db_session, user_id, str(project_id))
    pipe_id = await _create_piping(strict_client, ws_id, user_id, str(project_id))
    # 推进到 CHECKED
    await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "SUBMIT_FOR_CHECK"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "PASS_CHECK"},
        headers=_auth_headers(user_id, "CHECKER"),
    )
    # CHECKED → CHANGE_PENDING（主动变更路径，触发快照）
    await strict_client.post(
        f"/api/v1/records/piping/{pipe_id}/transition?workspace_id={ws_id}",
        json={"transition": "INITIATE_CHANGE"},
        headers=_auth_headers(user_id, "DESIGNER"),
    )
    r = await strict_client.get(
        f"/api/v1/records/piping/{pipe_id}/snapshots?workspace_id={ws_id}",
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200
    snaps = r.json()
    assert len(snaps) >= 1
    statuses = {s["snapshot_status"] for s in snaps}
    assert "ACTIVE" in statuses
