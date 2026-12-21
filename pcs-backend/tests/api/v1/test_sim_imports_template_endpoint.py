"""P3.x SIM-25：GET /imports/excel/template 模板下载端点测试。

端点契约：
- 路径：GET /api/v1/projects/{project_id}/imports/excel/template
- 响应：application/vnd.openpyxformats-officedocument.spreadsheetml.sheet
- 文件名：pcs_stream_import_template.xlsx
- 1 个 sheet（v2 单 Sheet 转置格式，参考 sample/stream test.xlsx）：
  streams：A 列性质名、B 列单位、C 列起每列一条物流；
  含全部性质行 + COMPONENT MOL% / WT % 两组组成块 + 底部版本元数据。
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN / VIEWER（只读模板）
"""
from __future__ import annotations

import uuid
from io import BytesIO

import pytest
import pytest_asyncio
from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Workspace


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


@pytest.fixture
def viewer_headers() -> dict[str, str]:
    token = create_access_token(subject="test-viewer", role="VIEWER")
    return {"Authorization": f"Bearer {token}"}


def _parse_template(content: bytes) -> dict[str, list[list]]:
    """打开下载的 .xlsx，把每个 sheet 的所有行收成 list[list]。"""
    wb = load_workbook(filename=BytesIO(content), data_only=True, read_only=True)
    sheets: dict[str, list[list]] = {}
    for name in wb.sheetnames:
        ws = wb[name]
        rows: list[list] = []
        for row in ws.iter_rows(values_only=True):
            rows.append(list(row))
        sheets[name] = rows
    wb.close()
    return sheets


# ---------------------------------------------------------------------------
# 端点契约
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_excel_template_200_designer(
    grant_actor_project, strict_client, make_project, designer_headers
):
    proj = await make_project()







    await grant_actor_project("test-designer", proj.project_id)

    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
        headers=designer_headers,
    )
    assert r.status_code == 200, r.text
    ct = r.headers["content-type"]
    assert "spreadsheetml" in ct
    cd = r.headers.get("content-disposition", "")
    assert "attachment" in cd
    assert "pcs_stream_import_template.xlsx" in cd


@pytest.mark.asyncio
async def test_get_excel_template_viewer_can_read(
    grant_actor_project, strict_client, make_project, viewer_headers
):
    """模板只读，VIEWER 也应能下。"""
    proj = await make_project()







    await grant_actor_project("test-viewer", proj.project_id)

    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
        headers=viewer_headers,
    )
    assert r.status_code == 200, r.text


@pytest.mark.asyncio
async def test_get_excel_template_missing_bearer_401(strict_client, make_project):
    proj = await make_project()
    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
    )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_get_excel_template_unknown_project_404(strict_client, designer_headers):
    r = await strict_client.get(
        f"/api/v1/projects/{uuid.uuid4()}/imports/excel/template",
        headers=designer_headers,
    )
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# 内容契约
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_excel_template_has_single_transposed_sheet(
    grant_actor_project, strict_client, make_project, designer_headers
):
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)

    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
        headers=designer_headers,
    )
    assert r.status_code == 200
    sheets = _parse_template(r.content)
    assert list(sheets) == ["streams"]
    assert sheets["streams"][0][0] == "Stream Name"
    assert sheets["streams"][0][2] == "Stream-001"


@pytest.mark.asyncio
async def test_get_excel_template_property_and_composition_rows(
    grant_actor_project, strict_client, make_project, designer_headers
):
    """单 Sheet 至少覆盖全部物流性质行与两组组成块。"""
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)

    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
        headers=designer_headers,
    )
    sheets = _parse_template(r.content)
    rows = sheets["streams"]
    labels = {str(row[0]).strip() for row in rows if row and row[0] is not None}
    for needle in [
        "Phase", "Temperature", "Pressure（g）", "Pressure", "Total Molar Flow",
        "Total Mass Flow", "SPECIFIC HEAT", "LIQUID DENSITY", "VAP. DENSITY @ 0°C",
        "COMPONENT   MOL%", "COMPONENT   WT %", "Total", "template_version",
    ]:
        assert needle in labels, f"缺关键行 {needle}"


@pytest.mark.asyncio
async def test_get_excel_template_component_block_has_known_and_pseudo(
    grant_actor_project, strict_client, make_project, designer_headers
):
    """组成块包含非石油已知组分（Water/H2S 等）与石油虚拟组分（NBP 段/C5+）。"""
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)

    r = await strict_client.get(
        f"/api/v1/projects/{proj.project_id}/imports/excel/template",
        headers=designer_headers,
    )
    sheets = _parse_template(r.content)
    flat = " ".join(
        str(c) for row in sheets["streams"] for c in row if c is not None
    )
    assert "Water MOL%" in flat
    assert "Methane MOL%" in flat
    assert "C5+ MOL%" in flat
    assert "NBP 100° - 200°C MOL%" in flat
    assert "template_version" in flat
