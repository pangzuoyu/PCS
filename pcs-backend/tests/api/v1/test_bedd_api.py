"""BEDD 版本 / 导入 / 审批 API 测试。"""
from __future__ import annotations

import io
import uuid

import pytest
from openpyxl import Workbook

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


def _tok(user_id: uuid.UUID, role: str = "DESIGNER") -> dict[str, str]:
    token = create_access_token(
        subject=str(user_id), role=role, extra={"user_id": str(user_id)}
    )
    return {"Authorization": f"Bearer {token}"}


async def _mk_project(db_session, owner_id: uuid.UUID):
    from app.models.project import Project, Workspace

    ws = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        owner_id=owner_id,
        name="bedd-api-test",
        status="ACTIVE",
    )
    db_session.add(ws)
    await db_session.flush()
    pid = uuid.uuid4()
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="bedd-api-test",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws.workspace_id,
        )
    )
    await db_session.commit()
    return pid


async def _bind_matrix(db_session, pid: uuid.UUID, roles: list[str] | None = None):
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="RECORD",
        version_purpose="ISSUED_FOR_USE",
        steps=[
            {"step_order": idx, "sign_role": role}
            for idx, role in enumerate(roles or ["CHECKER"], start=1)
        ],
        status="ACTIVE",
    )
    await SignatureMatrixService.bind_to_project(
        db_session, project_id=pid, module="RECORD", matrix_id=matrix.matrix_id
    )
    await db_session.commit()


def _xlsx_file(rows: list[list[object]], filename: str = "bedd.xlsx") -> dict:
    wb = Workbook()
    ws = wb.active
    ws.title = "附件二-BEDD"
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return {
        "file": (
            filename,
            buf.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    }


async def test_preview_does_not_write_and_confirm_creates_pending(
    strict_client, db_session, grant_project
):
    from app.models.project import Project

    me = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    await grant_project(me, pid)
    await _bind_matrix(db_session, pid)
    project = await db_session.get(Project, pid)
    project.bedd_json = {"meteorology": {"temperature": 20, "altitude": 10}}
    await db_session.commit()

    files = _xlsx_file(
        [
            ["1.1 气象条件", None],
            ["年平均气温", 25, "℃"],
        ]
    )
    preview = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/import/preview",
        files=files,
        headers=_tok(me),
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["format"] == "xlsx"
    assert body["proposed_document"]["meteorology"]["temperature"] == 25
    assert body["proposed_document"]["meteorology"]["altitude"] == 10
    assert [(c["field"], c["change_type"]) for c in body["diff"]] == [
        ("temperature", "changed")
    ]
    assert body["diff"][0]["old_value"] == 20
    assert body["diff"][0]["new_value"] == 25

    await db_session.refresh(project)
    assert project.bedd_json == {"meteorology": {"temperature": 20, "altitude": 10}}
    listed = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd/revisions", headers=_tok(me)
    )
    assert listed.json()["total"] == 0

    created = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/revisions",
        json={
            "document": body["proposed_document"],
            "source_filename": "bedd.xlsx",
            "source_format": "xlsx",
            "source_extract": body["source_extract"],
            "warnings": body["warnings"],
        },
        headers=_tok(me),
    )
    assert created.status_code == 201, created.text
    rev = created.json()
    assert rev["sign_status"] == "IN_APPROVAL"
    assert rev["source_type"] == "IMPORT"
    assert rev["document"]["meteorology"]["altitude"] == 10
    assert [c["field"] for c in rev["diff"]] == ["temperature"]
    await db_session.refresh(project)
    assert project.bedd_json == {"meteorology": {"temperature": 20, "altitude": 10}}

    dup = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/revisions",
        json={
            "document": {"meteorology": {"temperature": 30}},
            "source_filename": "bedd.xlsx",
            "source_format": "xlsx",
        },
        headers=_tok(me),
    )
    assert dup.status_code == 409, dup.text
    assert dup.json()["code"] == "BEDD_PENDING_REVISION"


async def test_manual_put_without_changes_is_409(
    strict_client, db_session, grant_project
):
    from app.models.project import Project

    me = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    await grant_project(me, pid)
    await _bind_matrix(db_session, pid)
    project = await db_session.get(Project, pid)
    project.bedd_json = {"meteorology": {"temperature": 20}}
    await db_session.commit()

    r = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(me),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "BEDD_NO_CHANGES"


async def test_unbound_matrix_is_422_and_writes_nothing(
    strict_client, db_session, grant_project
):
    me = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    await grant_project(me, pid)

    r = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(me),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "RECORD_APPROVAL_MATRIX_NOT_BOUND"
    listed = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd/revisions", headers=_tok(me)
    )
    assert listed.json()["total"] == 0


async def test_unauthorized_and_cross_project_404(
    strict_client, db_session, grant_project
):
    me = uuid.uuid4()
    other = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    other_pid = await _mk_project(db_session, other)
    await grant_project(me, pid)
    await _bind_matrix(db_session, pid)
    await _bind_matrix(db_session, other_pid)
    await grant_project(other, other_pid)

    # 无授权项目
    r = await strict_client.get(f"/api/v1/projects/{other_pid}/bedd", headers=_tok(me))
    assert r.status_code == 404, r.text

    # 别的项目的版本 ⇒ 404
    created = await strict_client.put(
        f"/api/v1/projects/{other_pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(other),
    )
    assert created.status_code == 202, created.text
    revision_id = created.json()["revision_id"]
    r2 = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd/revisions/{revision_id}",
        headers=_tok(me),
    )
    assert r2.status_code == 404, r2.text
    assert r2.json()["code"] == "BEDD_REVISION_NOT_FOUND"

    # 无权 ⇒ 404；审核角色不可写 ⇒ 403
    await grant_project(me, pid)
    r3 = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(other, role="DESIGNER"),
    )
    assert r3.status_code == 404, r3.text
    r4 = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(me, role="REVIEWER"),
    )
    assert r4.status_code == 403, r4.text


async def test_reject_keeps_active_and_allows_resubmit_or_new_version(
    strict_client, db_session, grant_project
):
    from app.models.project import Project

    me = uuid.uuid4()
    checker = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    for uid in (me, checker):
        await grant_project(uid, pid)
    await _bind_matrix(db_session, pid)
    project = await db_session.get(Project, pid)
    project.bedd_json = {"meteorology": {"temperature": 20}}
    await db_session.commit()

    created = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 30}},
        headers=_tok(me),
    )
    assert created.status_code == 202, created.text
    revision_id = created.json()["revision_id"]

    step_url = f"/api/v1/records/BeddRevision/{revision_id}/approval-step"
    rejected = await strict_client.post(
        step_url,
        json={"decision": "REJECT", "reason": "数据有误"},
        headers=_tok(checker, role="CHECKER"),
    )
    assert rejected.status_code == 200, rejected.text
    await db_session.refresh(project)
    assert project.bedd_json == {"meteorology": {"temperature": 20}}

    detail = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd/revisions/{revision_id}", headers=_tok(me)
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["sign_status"] == "CHECK_REJECTED"
    get_bedd = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd", headers=_tok(me)
    )
    assert get_bedd.json()["document"]["meteorology"]["temperature"] == 20
    assert get_bedd.json()["pending_revision"]["sign_status"] == "CHECK_REJECTED"

    # 被退回后可重新提交（通用端点）
    resubmit = await strict_client.post(
        f"/api/v1/records/BeddRevision/{revision_id}/submit-approval",
        json={"reason": "已修正"},
        headers=_tok(me),
    )
    assert resubmit.status_code == 200, resubmit.text
    assert resubmit.json()["to_status"] == "IN_APPROVAL"


async def test_old_rejected_revision_is_not_pending_after_new_version_approved(
    strict_client, db_session, grant_project
):
    from app.models.project import Project

    me = uuid.uuid4()
    checker = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    for uid in (me, checker):
        await grant_project(uid, pid)
    await _bind_matrix(db_session, pid)
    project = await db_session.get(Project, pid)
    project.bedd_json = {"meteorology": {"temperature": 20}}
    await db_session.commit()

    first = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 30}},
        headers=_tok(me),
    )
    assert first.status_code == 202, first.text
    first_id = first.json()["revision_id"]
    rejected = await strict_client.post(
        f"/api/v1/records/BeddRevision/{first_id}/approval-step",
        json={"decision": "REJECT", "reason": "数据有误"},
        headers=_tok(checker, role="CHECKER"),
    )
    assert rejected.status_code == 200, rejected.text

    second = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 40}},
        headers=_tok(me),
    )
    assert second.status_code == 202, second.text
    second_id = second.json()["revision_id"]
    assert second.json()["version_no"] == 2
    approved = await strict_client.post(
        f"/api/v1/records/BeddRevision/{second_id}/approval-step",
        json={"decision": "PASS", "reason": "通过"},
        headers=_tok(checker, role="CHECKER"),
    )
    assert approved.status_code == 200, approved.text

    active = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd", headers=_tok(me)
    )
    assert active.status_code == 200, active.text
    assert active.json()["document"]["meteorology"]["temperature"] == 40
    assert active.json()["active_version_no"] == 2
    assert active.json()["pending_revision"] is None

    old = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd/revisions/{first_id}", headers=_tok(me)
    )
    assert old.json()["sign_status"] == "CHECK_REJECTED"


async def test_approval_publishes_utility_streams_and_electrical_specs(
    strict_client, db_session, grant_project
):
    from sqlalchemy import select

    from app.core.enums import StreamSignStatus
    from app.models.project import Stream

    me = uuid.uuid4()
    checker = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    for uid in (me, checker):
        await grant_project(uid, pid)
    await _bind_matrix(db_session, pid)
    created = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={
            "utilities": {
                "utility_streams": [
                    {
                        "key": "steam",
                        "stream_name": "BEDD-UTL-STEAM",
                        "name": "LP Steam",
                        "category": "STEAM",
                        "phase": "VAPOR",
                        "temp": 250,
                        "press": 0.5,
                        "mass_flow": 1000,
                    }
                ],
                "electrical_specs": [
                    {
                        "key": "elec_1",
                        "name": "低压电机 380V",
                        "load_type": "MOTOR",
                        "voltage_v": 380,
                        "phases": 3,
                        "wires": 3,
                        "frequency_hz": 50,
                    }
                ],
            }
        },
        headers=_tok(me),
    )
    assert created.status_code == 202, created.text
    revision_id = created.json()["revision_id"]
    approved = await strict_client.post(
        f"/api/v1/records/BeddRevision/{revision_id}/approval-step",
        json={"decision": "PASS", "reason": "通过"},
        headers=_tok(checker, role="CHECKER"),
    )
    assert approved.status_code == 200, approved.text

    stream = (
        await db_session.execute(
            select(Stream).where(
                Stream.project_id == pid, Stream.stream_name == "BEDD-UTL-STEAM"
            )
        )
    ).scalar_one_or_none()
    assert stream is not None
    assert stream.sign_status == StreamSignStatus.CHECKED
    assert stream.source_file == f"BEDD:{revision_id}"
    active = await strict_client.get(
        f"/api/v1/projects/{pid}/bedd", headers=_tok(me)
    )
    specs = active.json()["document"]["utilities"]["electrical_specs"]
    assert specs[0]["key"] == "elec_1"
    assert specs[0]["voltage_v"] == 380


async def test_import_validation_errors(strict_client, db_session, grant_project):
    me = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    await grant_project(me, pid)

    bad_format = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/revisions",
        json={
            "document": {"meteorology": {"temperature": 20}},
            "source_filename": "a.txt",
            "source_format": "txt",
        },
        headers=_tok(me),
    )
    assert bad_format.status_code == 422, bad_format.text

    bad_preview = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/import/preview",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=_tok(me),
    )
    assert bad_preview.status_code == 422, bad_preview.text
    assert bad_preview.json()["code"] == "BEDD_IMPORT_UNSUPPORTED_FORMAT"

    oversized = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/import/preview",
        files={
            "file": (
                "big.xlsx",
                b"x" * (20 * 1024 * 1024 + 1),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers=_tok(me),
    )
    assert oversized.status_code == 422, oversized.text
    assert oversized.json()["code"] == "BEDD_IMPORT_FILE_TOO_LARGE"

    no_fields = await strict_client.post(
        f"/api/v1/projects/{pid}/bedd/import/preview",
        files=_xlsx_file([["x"]], filename="empty.xlsx"),
        headers=_tok(me),
    )
    assert no_fields.status_code == 422, no_fields.text
    assert no_fields.json()["code"] == "BEDD_IMPORT_PARSE_FAILED"


async def test_reviewer_roles_can_read_pending_bedd_but_cannot_write(
    strict_client, db_session, grant_project
):
    me = uuid.uuid4()
    pid = await _mk_project(db_session, me)
    await grant_project(me, pid)
    reviewers = [
        ("CHECKER", uuid.uuid4()),
        ("REVIEWER", uuid.uuid4()),
        ("APPROVER", uuid.uuid4()),
    ]
    for _role, uid in reviewers:
        await grant_project(uid, pid)
    await _bind_matrix(db_session, pid)

    created = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 20}},
        headers=_tok(me),
    )
    assert created.status_code == 202, created.text
    revision_id = created.json()["revision_id"]

    for role, uid in reviewers:
        headers = _tok(uid, role=role)
        r = await strict_client.get(f"/api/v1/projects/{pid}/bedd", headers=headers)
        assert r.status_code == 200, (role, r.text)
        assert r.json()["pending_revision"]["revision_id"] == revision_id

        listed = await strict_client.get(
            f"/api/v1/projects/{pid}/bedd/revisions", headers=headers
        )
        assert listed.status_code == 200, (role, listed.text)
        assert listed.json()["total"] == 1

        detail = await strict_client.get(
            f"/api/v1/projects/{pid}/bedd/revisions/{revision_id}", headers=headers
        )
        assert detail.status_code == 200, (role, detail.text)

    # 写权限仍只属于作者角色（避免连续 403 触发 RBAC 限流，只验证一次 PUT）
    checker_uid = reviewers[0][1]
    w = await strict_client.put(
        f"/api/v1/projects/{pid}/bedd",
        json={"meteorology": {"temperature": 21}},
        headers=_tok(checker_uid, role="CHECKER"),
    )
    assert w.status_code == 403, w.text

    pending = await strict_client.get(
        f"/api/v1/records/pending-approvals?project_id={pid}",
        headers=_tok(checker_uid, role="CHECKER"),
    )
    assert pending.status_code == 200, pending.text
    body = pending.json()
    assert body["total"] == 1
    assert body["items"][0]["record_type"] == "BeddRevision"
    assert body["items"][0]["record_id"] == revision_id
    assert body["items"][0]["approval_role"] == "CHECKER"
