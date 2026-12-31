"""介质代码 / 管道编号导入与标准模板下载 API 测试。"""
from __future__ import annotations

import io
import uuid

import pytest
import pytest_asyncio
from openpyxl import Workbook

from app.core.security import create_access_token
from app.models.project import Project, Workspace
from app.services.pipe_import import build_line_numbering_template


def _auth(tok: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {tok}"}


def _medium_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "PROCESS"
    ws.append(["Code", "Medium", "Remark"])
    ws.append(["PP", "工艺水", None])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture
def designer_token() -> str:
    return create_access_token(subject="test-d", role="DESIGNER")


@pytest.fixture
def pc_token() -> str:
    return create_access_token(subject="test-pc", role="PROCESS_CONTROLLER")


@pytest_asyncio.fixture
async def sample_project(db):
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="测试项目",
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


async def test_admin_downloads_templates_and_designer_forbidden(
    grant_actor_project, strict_client, pc_token, designer_token, sample_project,
):
    pid = sample_project.project_id
    await grant_actor_project("test-pc", pid)
    await grant_actor_project("test-d", pid)
    for path in (
        f"/api/v1/projects/{pid}/stream-symbols/import-template",
        f"/api/v1/projects/{pid}/pipe-code-configs/import-template",
    ):
        r = await strict_client.get(path, headers=_auth(designer_token))
        assert r.status_code == 403, r.text
        r = await strict_client.get(path, headers=_auth(pc_token))
        assert r.status_code == 200, r.text
        assert r.content[:2] == b"PK"
        assert "spreadsheetml" in r.headers["content-type"]
        assert "attachment" in r.headers["content-disposition"]


async def test_admin_imports_medium_codes_and_designer_forbidden(
    grant_actor_project, strict_client, pc_token, designer_token, sample_project,
):
    pid = sample_project.project_id
    await grant_actor_project("test-pc", pid)
    await grant_actor_project("test-d", pid)
    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(designer_token),
    )
    assert r.status_code == 403, r.text

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 1
    assert body["items"][0]["code"] == "PP"

    r = await strict_client.get(
        f"/api/v1/projects/{pid}/stream-symbols", headers=_auth(designer_token),
    )
    assert any(x["symbol"] == "PP" for x in r.json())


async def test_preview_medium_codes_does_not_write_then_save_draft(
    grant_actor_project, strict_client, pc_token, designer_token, sample_project,
):
    pid = sample_project.project_id
    await grant_actor_project("test-pc", pid)
    await grant_actor_project("test-d", pid)

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import/preview",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(designer_token),
    )
    assert r.status_code == 403, r.text

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import/preview",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["created"] == 1

    r = await strict_client.get(
        f"/api/v1/projects/{pid}/stream-symbols", headers=_auth(pc_token),
    )
    assert not any(x["symbol"] == "PP" for x in r.json())

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    r = await strict_client.get(
        f"/api/v1/projects/{pid}/stream-symbols", headers=_auth(pc_token),
    )
    row = next(x for x in r.json() if x["symbol"] == "PP")
    assert row["status"] == "DRAFT"


async def test_pipe_import_without_symbols_then_aligns_after_symbol_import(
    grant_actor_project, strict_client, pc_token, designer_token, sample_project,
):
    pid = sample_project.project_id
    await grant_actor_project("test-pc", pid)
    await grant_actor_project("test-d", pid)
    template = build_line_numbering_template()

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/pipe-code-configs/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"config_name": "LINE"},
        headers=_auth(designer_token),
    )
    assert r.status_code == 403, r.text

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/pipe-code-configs/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"config_name": "LINE"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["config_name"] == "LINE"
    assert body["status"] == "DRAFT"
    assert body["segment_count"] == 7
    assert any("尚无有效介质代码" in w for w in body["warnings"])

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import",
        files={"file": ("codes.xlsx", _medium_xlsx(), "application/octet-stream")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/pipe-code-configs/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"config_name": "LINE2"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["config_name"] == "LINE2"
    assert body["segment_count"] == 7

    r = await strict_client.post(
        f"/api/v1/projects/{pid}/pipe-code-configs/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"config_name": "LINE2"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PROJECT_PIPE_CODE_CONFIG_DUP"


async def test_import_rejects_unsupported_file_and_ungranted_project(
    grant_actor_project, strict_client, pc_token, sample_project,
):
    pid = sample_project.project_id
    await grant_actor_project("test-pc", pid)
    r = await strict_client.post(
        f"/api/v1/projects/{pid}/stream-symbols/import",
        files={"file": ("codes.csv", b"a,b", "text/csv")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 422, r.text

    other = uuid.uuid4()
    r = await strict_client.get(
        f"/api/v1/projects/{other}/stream-symbols/import-template",
        headers=_auth(pc_token),
    )
    assert r.status_code == 404, r.text


async def test_import_company_pipe_code_template(
    strict_client, pc_token, designer_token,
):
    template = build_line_numbering_template()

    r = await strict_client.post(
        "/api/v1/pipe-code-templates/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"template_name": "COMPANY_LINE"},
        headers=_auth(designer_token),
    )
    assert r.status_code == 403, r.text

    r = await strict_client.post(
        "/api/v1/pipe-code-templates/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"template_name": "COMPANY_LINE"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["template_name"] == "COMPANY_LINE"
    assert body["status"] == "DRAFT"
    assert body["segment_count"] == 7

    r = await strict_client.get(
        "/api/v1/pipe-code-templates", headers=_auth(pc_token),
    )
    assert r.status_code == 200
    assert any(
        x["template_name"] == "COMPANY_LINE" and x["status"] == "DRAFT"
        for x in r.json()
    )

    r = await strict_client.post(
        "/api/v1/pipe-code-templates/import",
        files={"file": ("spec.xlsx", template, "application/octet-stream")},
        data={"template_name": "COMPANY_LINE"},
        headers=_auth(pc_token),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PIPE_CODE_TEMPLATE_DUP"


async def test_import_company_pipe_code_template_rejects_bad_file(
    strict_client, pc_token,
):
    r = await strict_client.post(
        "/api/v1/pipe-code-templates/import",
        files={"file": ("spec.pdf", b"%PDF", "application/pdf")},
        headers=_auth(pc_token),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "PIPE_CODE_IMPORT_FORMAT"


async def test_download_company_import_template(strict_client, pc_token, designer_token):
    r = await strict_client.get(
        "/api/v1/pipe-code-templates/import-template",
        headers=_auth(designer_token),
    )
    assert r.status_code == 403, r.text

    r = await strict_client.get(
        "/api/v1/pipe-code-templates/import-template",
        headers=_auth(pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.content[:2] == b"PK"
    assert "line-numbering-template.xlsx" in r.headers["content-disposition"]
