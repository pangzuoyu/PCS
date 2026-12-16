"""代录**闸**（`customer_approval.proxy_allowed`）的测试（裁决实施批 E · E6/E7）。

## 背景

`projects.customer_approval_proxy_allowed` 这一列此前**写而不读**
⇒ ⇒ ⇒ 「客户批准代录」**没有任何开关** ⇒ ⇒ ⇒ 项目说「不许代录」也没用。

⇒ 本批把闸接上（E6/E7）：

- `False` ⇒ ⇒ ⇒ **403 `PROXY_NOT_ALLOWED`**；
- `NULL`（未配置）⇒ ⇒ ⇒ **放行**（fail-open ⇒ ⇒ ⇒ 存量项目行为不变）；
- 闸落 **service 层** ⇒ ⇒ ⇒ **端点零改动** ⇒ ⇒ ⇒ 契约零变化。
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.project import Project, Workspace
from app.services import ldap_client

pytestmark = pytest.mark.asyncio


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


@pytest.fixture
def ldap_ok(monkeypatch):
    def _fake(username: str, password: str) -> ldap_client.LdapUser:
        return ldap_client.LdapUser(
            username=username, dn=f"CN={username}", groups=("CN=PCS",)
        )

    monkeypatch.setattr(ldap_client, "authenticate", _fake)


@pytest.fixture
def storage(tmp_path, monkeypatch):
    """把凭证存储根指到 tmp_path（代录端点按相对路径读盘）。"""
    from app.services.report import paths as report_paths

    monkeypatch.setattr(report_paths, "storage_root", lambda: tmp_path)
    (tmp_path / "approval.pdf").write_bytes(b"customer-signed")
    return tmp_path


async def _project(db: AsyncSession, *, proxy_allowed: bool | None) -> Project:
    """建一个项目（`proxy_allowed` = 闸的开关）。"""
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="代录闸测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
        customer_approval_proxy_allowed=proxy_allowed,
    )
    db.add(proj)
    await db.flush()
    return proj


async def _deliverable(db: AsyncSession, project_id: uuid.UUID):
    """一条 PENDING 的交付物 + 它的一个版本（代录的对象）。"""
    matrix = SignatureMatrix(
        matrix_name="矩阵",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=[{"step_order": 1, "sign_role": "DESIGNER"}],
        status="ACTIVE",
    )
    db.add(matrix)
    await db.flush()
    db.add(
        ProjectSignatureMatrixBinding(
            project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
        )
    )
    d = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-GATE-001",
        doc_no_mode="MANUAL",
        title="代录闸计算书",
        current_rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status="PENDING",
    )
    db.add(d)
    await db.flush()
    v = DeliverableVersion(
        deliverable_id=d.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description="签发版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"steps": []},
        created_by=uuid.uuid4(),
    )
    db.add(v)
    await db.flush()
    return d, v


def _proxy_body(version_id: uuid.UUID) -> dict:
    return {
        "version_id": str(version_id),
        "file_path": "approval.pdf",
        "file_name": "approval.pdf",
        "file_type": "PDF",
        "approver_name": "张工",
        "approval_date": date(2026, 12, 15).isoformat(),
        "approval_method": "SIGNED_DOC",
        # ⚠️ 二次认证必须验「**就是操作者本人**」⇒ ⇒ ⇒ token 的 `sub` 是
        # ⇒ ⇒ ⇒ `test-user` ⇒ ⇒ ⇒ 二次认证也得是它
        "secondary_username": "test-user",
        "secondary_password": "correct-password",
    }


async def test_proxy_allowed_false_is_403(
    strict_client, grant_actor_project, auth, db_session, ldap_ok, storage
):
    """⚠️ **`proxy_allowed=False` ⇒ 403 `PROXY_NOT_ALLOWED`**。"""
    proj = await _project(db_session, proxy_allowed=False)
    await grant_actor_project("test-user", proj.project_id)
    d, v = await _deliverable(db_session, proj.project_id)

    r = await strict_client.post(
        f"/api/v1/deliverables/{d.deliverable_id}/customer-approval/proxy",
        headers=auth,
        json=_proxy_body(v.version_id),
    )
    assert r.status_code == 403, r.text
    assert r.json().get("code") == "PROXY_NOT_ALLOWED"


async def test_proxy_allowed_null_still_allows(
    strict_client, grant_actor_project, auth, db_session, ldap_ok, storage
):
    """⚠️ **NULL（未配置）⇒ 放行** ⇒ ⇒ ⇒ 存量项目**行为不变**。"""
    proj = await _project(db_session, proxy_allowed=None)
    await grant_actor_project("test-user", proj.project_id)
    d, v = await _deliverable(db_session, proj.project_id)

    r = await strict_client.post(
        f"/api/v1/deliverables/{d.deliverable_id}/customer-approval/proxy",
        headers=auth,
        json=_proxy_body(v.version_id),
    )
    assert r.status_code == 200, r.text


async def test_proxy_allowed_true_allows(
    strict_client, grant_actor_project, auth, db_session, ldap_ok, storage
):
    """⚠️ **`proxy_allowed=True` ⇒ 放行**（闸只挡 `False`）。"""
    proj = await _project(db_session, proxy_allowed=True)
    await grant_actor_project("test-user", proj.project_id)
    d, v = await _deliverable(db_session, proj.project_id)

    r = await strict_client.post(
        f"/api/v1/deliverables/{d.deliverable_id}/customer-approval/proxy",
        headers=auth,
        json=_proxy_body(v.version_id),
    )
    assert r.status_code == 200, r.text
