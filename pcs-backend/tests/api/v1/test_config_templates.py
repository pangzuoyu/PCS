"""模板文件端点测试（GET /config/templates · POST /config/templates/upload）。"""

from __future__ import annotations

import io
import zipfile

import app.api.v1.config as config_api


def _dotx_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "word/document.xml",
            f"<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>",
        )
    return buf.getvalue()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_upload_parses_placeholders_and_lists(
    strict_client, sample_user_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(config_api, "_templates_storage_root", lambda: tmp_path)
    content = _dotx_bytes("项目 {{project_no}} 报告 {{doc_no}} 重复 {{project_no}}")
    r = await strict_client.post(
        "/api/v1/config/templates/upload",
        files={"file": ("报告模板.dotx", content, "application/octet-stream")},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201
    item = r.json()
    assert item["name"] == "报告模板.dotx"
    assert item["ext"] == "dotx"
    assert item["size_bytes"] == len(content)
    assert item["placeholders"] == ["{{project_no}}", "{{doc_no}}"]
    assert "project_no" in item["known_fields"]
    assert [v["version"] for v in item["versions"]] == ["v1"]

    listed = await strict_client.get(
        "/api/v1/config/templates", headers=_auth(sample_user_token)
    )
    assert listed.status_code == 200
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["template_id"] == item["template_id"]


async def test_second_upload_same_name_appends_version(
    strict_client, sample_user_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(config_api, "_templates_storage_root", lambda: tmp_path)
    first = await strict_client.post(
        "/api/v1/config/templates/upload",
        files={"file": ("模板.xltx", b"{{project_name}}", "application/octet-stream")},
        headers=_auth(sample_user_token),
    )
    assert first.status_code == 201
    first_id = first.json()["template_id"]

    second = await strict_client.post(
        "/api/v1/config/templates/upload",
        files={
            "file": (
                "模板.xltx",
                b"{{project_name}} {{rev}}",
                "application/octet-stream",
            )
        },
        headers=_auth(sample_user_token),
    )
    assert second.status_code == 201
    item = second.json()
    assert item["template_id"] == first_id
    assert item["ext"] == "xltx"
    assert item["placeholders"] == ["{{project_name}}", "{{rev}}"]
    assert [v["version"] for v in item["versions"]] == ["v2", "v1"]
    assert len(item["versions"]) == 2


async def test_upload_rejects_unsupported_extension(
    strict_client, sample_user_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(config_api, "_templates_storage_root", lambda: tmp_path)
    r = await strict_client.post(
        "/api/v1/config/templates/upload",
        files={"file": ("bad.txt", b"hello", "text/plain")},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "TEMPLATE_INVALID_EXTENSION"
