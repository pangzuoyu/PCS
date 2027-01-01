"""设备编号模板 API 集成测试。"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
import pytest_asyncio

from app.core.security import create_access_token
from app.models.project import Project, Workspace

SAMPLE = (
    Path(__file__).resolve().parents[4]
    / "sample"
    / "EUIPMENT  LINE NUMBERING SPECIFICATION2（CONFIRMED BY CLIENT）.doc"
)

_FORMAT = {
    "separator": "",
    "segments": [
        {"key": "equipment_class", "type": "enum", "position": 1, "length": 1,
         "values": ["T", "E", "P"], "required": True},
        {"key": "unit_class", "type": "enum", "position": 2, "length": 1,
         "values": ["0", "1"], "required": True},
        {"key": "unit_serial", "type": "free_text", "position": 3, "length": 1,
         "regex": "[0-9]", "required": True},
        {"key": "serial_no", "type": "free_text", "position": 4, "length": 2,
         "regex": "(?:0[1-9]|[1-9][0-9])", "required": True},
        {"key": "same_equipment_no", "type": "enum", "position": 5, "length": 1,
         "values": ["A", "B"], "required": False},
    ],
}


def _auth(tok: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture
def pc_token() -> str:
    return create_access_token(subject="test-pc", role="PROCESS_CONTROLLER")


@pytest.fixture
def reviewer_token() -> str:
    return create_access_token(subject="test-r", role="REVIEWER")


@pytest.fixture
def approver_token() -> str:
    return create_access_token(subject="test-a", role="APPROVER")


@pytest.fixture
def designer_token() -> str:
    return create_access_token(subject="test-d", role="DESIGNER")


@pytest_asyncio.fixture
async def sample_project(db):
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="设备编号测试",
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


async def _publish_template(
    strict_client, pc_token, reviewer_token, approver_token,
    name: str = "EQ-T1",
) -> str:
    r = await strict_client.post(
        "/api/v1/equipment-code-templates",
        json={"template_name": name, "format_definition_json": _FORMAT},
        headers=_auth(pc_token),
    )
    assert r.status_code == 201, r.text
    tid = r.json()["template_id"]
    for action, token in (
        ("submit", pc_token),
        ("approve", reviewer_token),
        ("publish", approver_token),
    ):
        rr = await strict_client.post(
            f"/api/v1/equipment-code-templates/{tid}/{action}",
            headers=_auth(token),
        )
        assert rr.status_code == 200, rr.text
    return tid


async def test_import_company_doc_template(strict_client, pc_token):
    assert SAMPLE.exists()
    r = await strict_client.post(
        "/api/v1/equipment-code-templates/import",
        files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "application/msword")},
        data={"template_name": "EQ-DOC"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["template_name"] == "EQ-DOC"
    assert body["segment_count"] == 5
    assert body["status"] == "DRAFT"


async def test_download_standard_template(strict_client, pc_token):
    r = await strict_client.get(
        "/api/v1/equipment-code-templates/import-template",
        headers=_auth(pc_token),
    )
    assert r.status_code == 200
    assert r.content[:2] == b"PK"


async def test_template_flow_and_designer_forbidden(strict_client, pc_token, designer_token):
    r = await strict_client.post(
        "/api/v1/equipment-code-templates",
        json={"template_name": "EQ-X", "format_definition_json": _FORMAT},
        headers=_auth(designer_token),
    )
    assert r.status_code == 403
    tid = await _publish_template(
        strict_client, pc_token,
        create_access_token(subject="test-r", role="REVIEWER"),
        create_access_token(subject="test-a", role="APPROVER"),
        name="EQ-FLOW",
    )
    r = await strict_client.get(
        "/api/v1/equipment-code-templates",
        headers=_auth(designer_token),
    )
    assert r.status_code == 200
    assert any(x["template_id"] == tid and x["status"] == "PUBLISHED"
               for x in r.json())


async def test_project_import_publish_and_validate(
    grant_actor_project, strict_client, pc_token, reviewer_token, sample_project,
):
    await grant_actor_project("test-pc", sample_project.project_id)
    await grant_actor_project("test-r", sample_project.project_id)
    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}"
        "/equipment-code-configs/import",
        files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "application/msword")},
        data={"config_name": "PROJ-EQ"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    cid = r.json()["config_id"]
    for action, token in (
        ("submit", pc_token),
        ("approve", reviewer_token),
        ("publish", pc_token),
    ):
        rr = await strict_client.post(
            f"/api/v1/projects/{sample_project.project_id}"
            f"/equipment-code-configs/{cid}/{action}",
            headers=_auth(token),
        )
        assert rr.status_code == 200, (action, rr.text)

    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "T1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["valid"] is True
    assert r.json()["segments"]["serial_no"] == "01"

    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "Z1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200
    assert r.json()["valid"] is False


async def test_validate_without_config_409(
    grant_actor_project, strict_client, pc_token, sample_project,
):
    await grant_actor_project("test-pc", sample_project.project_id)
    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "T1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 409

async def test_validate_effective_format_company_fallback_and_project_override(
    grant_actor_project, strict_client, pc_token, reviewer_token, approver_token,
    sample_project,
):
    """无项目级配置时回退公司级已发布模板；项目级发布后优先覆盖。"""
    await grant_actor_project("test-pc", sample_project.project_id)
    await grant_actor_project("test-r", sample_project.project_id)
    await _publish_template(
        strict_client, pc_token, reviewer_token, approver_token,
        name="EQ-COMPANY-FALLBACK",
    )

    # 项目无 PUBLISHED 配置 ⇒ 回退公司级模板（_FORMAT 允许 equipment_class=E）。
    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "E1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["valid"] is True

    # 项目级草稿不生效，仍走公司级模板。
    proj_fmt = {
        **_FORMAT,
        "segments": [{**_FORMAT["segments"][0], "values": ["T"]}, *_FORMAT["segments"][1:]],
    }
    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}/equipment-code-configs",
        json={"config_name": "PROJ-OVERRIDE", "format_definition_json": proj_fmt},
        headers=_auth(pc_token),
    )
    assert r.status_code == 201, r.text
    cid = r.json()["config_id"]
    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "E1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["valid"] is True

    # 项目级发布后优先于公司级：E 不再允许，T 仍有效。
    for action, token in (
        ("submit", pc_token),
        ("approve", reviewer_token),
        ("publish", pc_token),
    ):
        rr = await strict_client.post(
            f"/api/v1/projects/{sample_project.project_id}"
            f"/equipment-code-configs/{cid}/{action}",
            headers=_auth(token),
        )
        assert rr.status_code == 200, (action, rr.text)
    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "E1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["valid"] is False
    r = await strict_client.post(
        "/api/v1/equipment-codes/validate",
        json={"project_id": str(sample_project.project_id), "code": "T1001A"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["valid"] is True
