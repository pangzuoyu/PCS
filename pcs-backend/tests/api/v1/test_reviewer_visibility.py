"""校对/审核视角可见性测试。

覆盖：
- GET /records/pending-approvals 的角色过滤、项目守卫、分页与管理員视角
- 五个结果模块：仅校对/审核角色只能看到 IN_APPROVAL 记录，非待审核详情 404
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.core.security import create_access_token
from app.models.calc import (
    CoolingTowerResult,
    FiltrationResult,
    FlareSystemResult,
    OpenChannelResult,
    PipingResult,
    PsychroResult,
)
from tests.merkel_inputs import MERKEL_INPUTS, MERKEL_KAV_L

pytestmark = pytest.mark.asyncio


def _auth(subject: str, role: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {create_access_token(subject=subject, role=role)}"
    }


async def _make_pipe(
    strict_client,
    auth: dict[str, str],
    db_session: AsyncSession,
    project_id,
    workspace,
    line_no: str,
    approval_role: str | None,
) -> PipingResult:
    resp = await strict_client.post(
        "/api/v1/records/piping",
        headers=auth,
        params={"workspace_id": str(workspace.workspace_id)},
        json={"project_id": str(project_id), "line_no": line_no},
    )
    assert resp.status_code == 200, resp.text
    rec = await db_session.get(PipingResult, uuid.UUID(resp.json()["pipe_id"]))
    assert rec is not None
    rec.sign_status = RecordSignStatus9.IN_APPROVAL
    rec.approval_role = approval_role
    await db_session.commit()
    return rec


async def test_pending_approvals_role_filter_guard_and_pagination(
    strict_client, grant_actor_project, db_session, project_id, workspace
) -> None:
    for subject in (
        "test-user",
        "checker-user",
        "reviewer-user",
        "approver-user",
        "admin-user",
    ):
        await grant_actor_project(subject, project_id)

    designer = _auth("test-user", "DESIGNER")
    checker = _auth("checker-user", "CHECKER")
    reviewer = _auth("reviewer-user", "REVIEWER")
    approver = _auth("approver-user", "APPROVER")
    admin = _auth("admin-user", "SYSTEM_ADMIN")

    checker_rec = await _make_pipe(
        strict_client, designer, db_session, project_id, workspace, "P-001", "CHECKER"
    )
    reviewer_rec = await _make_pipe(
        strict_client, designer, db_session, project_id, workspace, "P-002", "REVIEWER"
    )
    legacy_rec = await _make_pipe(
        strict_client, designer, db_session, project_id, workspace, "P-003", None
    )

    base = f"/api/v1/records/pending-approvals?project_id={project_id}"

    # 设计角色不能访问审批队列
    r = await strict_client.get(base, headers=designer)
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "ROLE_FORBIDDEN"

    # CHECKER 看到 approval_role=CHECKER 与历史空角色记录
    r = await strict_client.get(base, headers=checker)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 2
    assert {item["record_id"] for item in body["items"]} == {
        str(checker_rec.pipe_id),
        str(legacy_rec.pipe_id),
    }

    # REVIEWER 只看到自己的与历史空角色记录
    r = await strict_client.get(base, headers=reviewer)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 2
    assert {item["record_id"] for item in body["items"]} == {
        str(reviewer_rec.pipe_id),
        str(legacy_rec.pipe_id),
    }

    # APPROVER 仅看到历史空角色记录
    r = await strict_client.get(base, headers=approver)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["record_id"] == str(legacy_rec.pipe_id)

    # SYSTEM_ADMIN 不受 approval_role 限制，且无需项目授权行
    r = await strict_client.get(base, headers=admin)
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 3

    # 分页
    r = await strict_client.get(f"{base}&limit=1&offset=1", headers=admin)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 3
    assert len(body["items"]) == 1

    # 未授权项目成员 → 404
    r = await strict_client.get(base, headers=_auth("ungranted-user", "CHECKER"))
    assert r.status_code == 404, r.text


def _result_body(module: str, project_id: uuid.UUID, workspace_id: uuid.UUID, tag: str) -> dict:
    if module == "cool-tower":
        return {
            "project_id": str(project_id),
            "workspace_id": str(workspace_id),
            "tag_number": tag,
            "standard_profile_code": "CTI_ATC_105",
            "calc_type": "MERKEL",
            "sign_status": "DRAFT",
            "duty_kw": 1500.0,
            "water_flow_m3h": 360.0,
            "makeup_water_m3h": 7.2,
            "fan_power_kw": 3.1746,
            "merkel_integral": MERKEL_KAV_L,
            **MERKEL_INPUTS,
        }
    if module == "filtration":
        return {
            "project_id": str(project_id),
            "workspace_id": str(workspace_id),
            "tag_number": tag,
            "filter_type": "RUTH_CONST_PRESSURE",
            "media_type": "SAND",
            "area": 1.0,
            "cycle_time": 1.0,
            "pressure_drop": 1e5,
        }
    if module == "flare":
        return {
            "project_id": str(project_id),
            "workspace_id": str(workspace_id),
            "tag_number": tag,
            "standard_profile_code": "API_521",
            "calc_type": "FLARE_TIP",
            "sign_status": "DRAFT",
            "header_diameter_mm": 250.0,
            "header_mach": 0.5,
            "flare_tip_diameter_mm": 250.0,
            "stack_height_m": 30.0,
            "radiation_at_grade_kw_m2": 4.5,
            "radiation_limit_kw_m2": 4.73,
            "pass": True,
        }
    if module == "open-channel":
        return {
            "project_id": str(project_id),
            "workspace_id": str(workspace_id),
            "tag_number": tag,
            "channel_type": "RECT",
            "cross_section_json": {"bottom_width": 2.0},
            "flow_rate": 1.0,
            "depth": 1.0,
            "velocity": 1.0,
            "slope": 0.001,
            "manning_n": 0.013,
        }
    if module == "psychro":
        return {
            "project_id": str(project_id),
            "workspace_id": str(workspace_id),
            "tag_number": tag,
            "standard_profile_code": "ASHRAE_FUND_2021",
            "calc_type": "HUMIDITY_RATIO",
            "sign_status": "DRAFT",
            "humidity_ratio_kg_kg": 0.00993,
            "dew_point_c": 13.87,
            "wet_bulb_c": 17.88,
            "enthalpy_kj_kg": 50.423,
            "specific_volume_m3_kg": 0.858,
        }
    raise AssertionError(module)


_RESULT_CASES = [
    ("cool-tower", "/api/v1/cool-tower/results", CoolingTowerResult, "id"),
    ("filtration", "/api/v1/filtration/results", FiltrationResult, "result_id"),
    ("flare", "/api/v1/flare/results", FlareSystemResult, "id"),
    ("open-channel", "/api/v1/open-channel/results", OpenChannelResult, "result_id"),
    ("psychro", "/api/v1/psychro/results", PsychroResult, "id"),
]


@pytest.mark.parametrize(
    ("module", "base_url", "model", "id_key"),
    _RESULT_CASES,
    ids=[case[0] for case in _RESULT_CASES],
)
async def test_reviewer_only_sees_in_approval_results(
    module,
    base_url,
    model,
    id_key,
    strict_client,
    grant_actor_project,
    db_session,
    project_id,
    workspace,
) -> None:
    await grant_actor_project("test-user", project_id)
    reviewer_subject = f"reviewer-{module}"
    await grant_actor_project(reviewer_subject, project_id)
    designer = _auth("test-user", "DESIGNER")
    reviewer = _auth(reviewer_subject, "CHECKER")

    draft_id = None
    pending_id = None
    for tag, status in (("DRAFT-1", "DRAFT"), ("PENDING-1", "IN_APPROVAL")):
        resp = await strict_client.post(
            base_url,
            json=_result_body(module, project_id, workspace.workspace_id, tag),
            headers=designer,
        )
        assert resp.status_code == 201, resp.text
        rid = uuid.UUID(resp.json()[id_key])
        if status == "DRAFT":
            draft_id = rid
        else:
            pending_id = rid
            rec = await db_session.get(model, rid)
            assert rec is not None
            rec.sign_status = RecordSignStatus9.IN_APPROVAL
            await db_session.commit()
    assert draft_id is not None and pending_id is not None

    # 作者列表仍按原有口径只展示 DRAFT/CHECKED，但可打开待审详情
    r = await strict_client.get(
        f"{base_url}?project_id={project_id}", headers=designer
    )
    assert r.status_code == 200, r.text
    ids = {item[id_key] for item in r.json()["items"]}
    assert str(draft_id) in ids
    r = await strict_client.get(f"{base_url}/{pending_id}", headers=designer)
    assert r.status_code == 200, r.text

    # 校对/审核只看到待审核项
    r = await strict_client.get(
        f"{base_url}?project_id={project_id}", headers=reviewer
    )
    assert r.status_code == 200, r.text
    ids = {item[id_key] for item in r.json()["items"]}
    assert ids == {str(pending_id)}

    # 详情：待审核可见，草稿对校对/审核表现为 404
    r = await strict_client.get(f"{base_url}/{pending_id}", headers=reviewer)
    assert r.status_code == 200, r.text
    r = await strict_client.get(f"{base_url}/{draft_id}", headers=reviewer)
    assert r.status_code == 404, r.text
