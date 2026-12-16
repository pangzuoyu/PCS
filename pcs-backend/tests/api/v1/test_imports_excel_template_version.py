"""TODO-034：Excel 模板版本的**端点层**契约（API 层）。

## 本文件钉的规则

1. 版本不匹配 ⇒ **422** + 响应体 `code == "SIM_TEMPLATE_VERSION_MISMATCH"`
   ⇒ ⇒ ⇒ **不是 500**（⚠️ 端点原来只 catch `ValueError` / `FileNotFoundError`
   ⇒ ⇒ ⇒ service 抛的 `PcsError` 会**漏成 500** ⇒ ⇒ ⇒ 客户端看不到错误码）。
2. 无版本 ⇒ **200** + warnings 里点名。
3. 有版本 ⇒ **200**。
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
import pytest_asyncio
from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Workspace
from app.services.import_service import STREAM_TEMPLATE_VERSION


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make() -> Project:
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

    return _make


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject="test-designer", role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


def _build_xlsx(path: Path, *, version: str | None = None) -> None:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "物流列表"
    ws1.append(
        [
            "Stream Name", "Temp (°C)", "Pressure (kPa)", "Phase",
            "Total Mass Flow (kg/h)", "Total Molar Flow (kmol/h)", "Description",
        ]
    )
    ws1.append(["S-101", 80.0, 200.0, "L", 1000.0, 50.0, "test"])
    ws2 = wb.create_sheet("组分组成")
    ws2.append(["Stream Name", "Component Name", "Mole Fraction", "Mass Flow (kg/h)"])
    ws2.append(["S-101", "H2O", 1.0, ""])
    if version is not None:
        ws3 = wb.create_sheet("模板信息")
        ws3.append(["template_version", version])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


async def _post(strict_client, project_id: uuid.UUID, headers, path: Path):
    with path.open("rb") as f:
        return await strict_client.post(
            f"/api/v1/projects/{project_id}/imports/excel/preview",
            files={
                "file_xlsx": (
                    "s.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=headers,
        )


@pytest.mark.asyncio
async def test_excel_preview_version_mismatch_422(
    grant_actor_project, strict_client, make_project, designer_headers, tmp_path
):
    proj = await make_project()







    await grant_actor_project("test-designer", proj.project_id)

    p = tmp_path / "bad.xlsx"
    _build_xlsx(p, version="999")
    r = await _post(strict_client, proj.project_id, designer_headers, p)
    assert r.status_code == 422, r.text
    body = r.json()
    assert body["code"] == "SIM_TEMPLATE_VERSION_MISMATCH"


@pytest.mark.asyncio
async def test_excel_preview_matching_version_200(
    grant_actor_project, strict_client, make_project, designer_headers, tmp_path
):
    proj = await make_project()







    await grant_actor_project("test-designer", proj.project_id)

    p = tmp_path / "good.xlsx"
    _build_xlsx(p, version=STREAM_TEMPLATE_VERSION)
    r = await _post(strict_client, proj.project_id, designer_headers, p)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["preview"]["template_version"] == STREAM_TEMPLATE_VERSION
    assert len(body["preview"]["preview_streams"]) == 1


@pytest.mark.asyncio
async def test_excel_preview_no_version_200_with_warning(
    grant_actor_project, strict_client, make_project, designer_headers, tmp_path
):
    proj = await make_project()







    await grant_actor_project("test-designer", proj.project_id)

    p = tmp_path / "nov.xlsx"
    _build_xlsx(p)
    r = await _post(strict_client, proj.project_id, designer_headers, p)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["preview"]["template_version"] is None
    assert any("未标注模板版本" in w for w in body["preview"]["warnings"])
