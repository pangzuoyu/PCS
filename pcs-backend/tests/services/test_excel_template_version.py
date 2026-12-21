"""TODO-034：Excel 模板版本管理（parser + 模板 + service 三层）。

## 本文件钉的规则

1. **模板能导进去**（回归真实缺陷）：`generate_excel_template()` 产物的表头
   **必须**覆盖 parser 的必填列 ⇒ ⇒ ⇒ 否则「下载 → 上传」必 422。
   ⚠️ 缺陷实测：模板发的是 `Temperature (°C)` / `Component Name (alias ok)`
   ⇒ parser 要 `Temp (°C)` / `Component Name` ⇒ ⇒ ⇒ **模板导不进去**。
2. **存量文件继续可导**（附录 A 口径的列名**也认**）⇒ ⇒ ⇒ 兼容存量用户文件。
3. **版本从文件里读**（「模板信息」sheet）⇒ ⇒ ⇒ 请求体改不了版本。
4. **版本不匹配 ⇒ 422 + 明确错误码**；**无版本 ⇒ 警告但接受**（存量文件没版本 sheet）。
5. **版本落库**（`sim_imports.template_version`）⇒ ⇒ ⇒ 可审计。
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
import pytest_asyncio
from openpyxl import Workbook, load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Workspace
from app.services.excel_parser import (
    COMPONENT_COL_MASS,
    COMPONENT_COL_MOLE,
    COMPONENT_COL_NAME,
    COMPONENT_COL_STREAM,
    REQUIRED_STREAM_COLS,
    parse_excel_file,
)
from app.services.exceptions import PcsError
from app.services.import_service import (
    STREAM_TEMPLATE_VERSION,
    ImportService,
    generate_excel_template,
)

# spec §2.2（parser 实现的口径）
_SHEET1_ROWS = [
    list(REQUIRED_STREAM_COLS),
    ["S-101", 80.0, 200.0, "L", 1000.0, 50.0, "test"],
]
_SHEET2_ROWS = [
    [COMPONENT_COL_STREAM, COMPONENT_COL_NAME, COMPONENT_COL_MOLE, COMPONENT_COL_MASS],
    ["S-101", "H2O", 1.0, ""],
]


def _build_xlsx(
    path: Path,
    *,
    sheet1: list[list] | None = None,
    sheet2: list[list] | None = None,
    version: str | None = None,
    version_sheet: bool = False,
) -> None:
    """构造 xlsx。

    ⚠️ `version` **只在** `version_sheet=True` 时写进「模板信息」sheet
    ⇒ ⇒ ⇒ 「有版本」与「没有版本 sheet」是**两种不同的文件形态**（要分别测）。
    """
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "物流列表"
    for row in sheet1 or []:
        ws1.append(row)
    ws2 = wb.create_sheet("组分组成")
    for row in sheet2 or []:
        ws2.append(row)
    if version_sheet:
        ws3 = wb.create_sheet("模板信息")
        ws3.append(["template_version", version if version is not None else ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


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


# ---------------------------------------------------------------------------
# ① 模板 ↔ parser 契约（**这条是真实缺陷的回归**）
# ---------------------------------------------------------------------------


def test_generated_template_single_sheet_covers_all_properties(tmp_path):
    """v2 单 Sheet 转置模板：A 列性质名 + B 列单位 + C 列起物流，覆盖全部性质与组成块。"""
    p = tmp_path / "tpl.xlsx"
    p.write_bytes(generate_excel_template())
    wb = load_workbook(p, read_only=True, data_only=True)
    try:
        assert wb.sheetnames == ["streams"]
        rows = [list(r) for r in wb["streams"].iter_rows(values_only=True)]
    finally:
        wb.close()
    assert rows[0][0] == "Stream Name"
    assert rows[0][2] == "Stream-001"
    labels = {_norm(r[0]) for r in rows if r and r[0] is not None}
    for required in (
        "Phase", "Temperature", "Pressure", "Pressure（g）", "Total Molar Flow",
        "Total Mass Flow", "Vapor Frac", "Average MW", "Description",
        "COMPONENT   MOL%", "COMPONENT   WT %", "Total",
    ):
        assert required in labels, f"模板缺 {required}"
    # 虚拟组分与已知组分都提供行
    assert "Water MOL%" in labels and "Water WT %" in labels
    assert "NBP 100° - 200°C MOL%" in labels
    assert "C5+ WT %" in labels


def _norm(h: object) -> str:
    return str(h or "").strip()


def test_generated_template_round_trips_through_parser(tmp_path):
    """**往返**：模板 → C 列填数据 → parser ⇒ ⇒ ⇒ 能解析出物流 + 性质 + 组分。"""
    p = tmp_path / "roundtrip.xlsx"
    p.write_bytes(generate_excel_template())
    wb = load_workbook(p)
    ws = wb["streams"]
    labels = {_norm(ws.cell(row=r, column=1).value): r for r in range(1, ws.max_row + 1)}
    ws.cell(row=labels["Phase"], column=3, value="LIQUID")
    ws.cell(row=labels["Total Molar Flow"], column=3, value=50.0)
    ws.cell(row=labels["Total Mass Flow"], column=3, value=1000.0)
    ws.cell(row=labels["Pressure"], column=3, value=200.0)
    ws.cell(row=labels["Temperature"], column=3, value=80.0)
    ws.cell(row=labels["Description"], column=3, value="test")
    ws.cell(row=labels["Water MOL%"], column=3, value=100.0)
    ws.cell(row=labels["Total"], column=3, value=100.0)
    wb.save(p)

    r = parse_excel_file(p)
    assert len(r.streams) == 1
    s = r.streams[0]
    assert s.tag == "Stream-001"
    assert s.phase == "LIQUID"
    assert s.description == "test"
    assert s.temperature_k == pytest.approx(353.15)
    assert s.pressure_pa == pytest.approx(200.0 * 1e5)
    assert s.mass_flow_kg_h == pytest.approx(1000.0)
    assert s.molar_flow_kmol_h == pytest.approx(50.0)
    assert s.composition == {"7732-18-5": pytest.approx(1.0)}


def test_generated_template_carries_version_metadata(tmp_path):
    """v2 单 Sheet 在底部元数据行写 template_version = 当前常量。"""
    p = tmp_path / "tpl2.xlsx"
    p.write_bytes(generate_excel_template())
    wb = load_workbook(p, read_only=True, data_only=True)
    try:
        rows = list(wb["streams"].iter_rows(values_only=True))
    finally:
        wb.close()
    version_rows = [r for r in rows if r and _norm(r[0]) == "template_version"]
    assert len(version_rows) == 1
    assert str(version_rows[0][1]) == STREAM_TEMPLATE_VERSION
    assert STREAM_TEMPLATE_VERSION == "2"


# ---------------------------------------------------------------------------
# ② 版本读取（parser）
# ---------------------------------------------------------------------------


def test_parser_reads_template_version(tmp_path):
    p = tmp_path / "v1.xlsx"
    _build_xlsx(
        p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS,
        version=STREAM_TEMPLATE_VERSION, version_sheet=True,
    )
    r = parse_excel_file(p)
    assert r.template_version == STREAM_TEMPLATE_VERSION


def test_parser_version_none_when_no_version_sheet(tmp_path):
    p = tmp_path / "nov.xlsx"
    _build_xlsx(p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS)
    r = parse_excel_file(p)
    assert r.template_version is None


def test_parser_version_none_when_version_cell_empty(tmp_path):
    """版本 sheet 在但值是空 ⇒ **仍然算「没标版本」**（不猜）。"""
    p = tmp_path / "emptyv.xlsx"
    _build_xlsx(p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS, version="", version_sheet=True)
    r = parse_excel_file(p)
    assert r.template_version is None


# ---------------------------------------------------------------------------
# ③ 别名兼容（附录 A 口径的存量文件继续可导）
# ---------------------------------------------------------------------------


def test_parser_accepts_appendix_a_column_names(tmp_path):
    """存量文件（`Temperature (°C)` / `Component Name (alias ok)`）⇒ **照样能导**。"""
    p = tmp_path / "legacy.xlsx"
    _build_xlsx(
        p,
        sheet1=[
            ["Stream Name", "Stream No", "Temperature (°C)", "Pressure (kPa)", "Phase",
             "Total Mass Flow (kg/h)", "Total Molar Flow (kmol/h)", "Description"],
            ["S-101", "P-1", 80.0, 200.0, "L", 1000.0, 50.0, "test"],
        ],
        sheet2=[
            ["Stream Name", "Component Name (alias ok)", "Mole Fraction", "Mass Flow (kg/h)"],
            ["S-101", "H2O", 1.0, ""],
        ],
    )
    r = parse_excel_file(p)
    assert len(r.streams) == 1
    assert r.streams[0].tag == "S-101"
    assert r.streams[0].temperature_k == pytest.approx(353.15)
    assert r.streams[0].composition == {"WATER": 1.0}


# ---------------------------------------------------------------------------
# ④ service 层：版本校验 + 落库
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_preview_stateful_rejects_version_mismatch(db, make_project, tmp_path):
    """版本 ≠ 常量 ⇒ **抛 PcsError(422)**，错误码 = `SIM_TEMPLATE_VERSION_MISMATCH`。"""
    proj = await make_project()
    p = tmp_path / "bad.xlsx"
    _build_xlsx(
        p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS,
        version="999", version_sheet=True,
    )
    with pytest.raises(PcsError) as exc:
        await ImportService.preview_excel_stateful(
            db,
            project_id=proj.project_id,
            workspace_id=proj.workspace_id,
            path=p,
            source_file_name="bad.xlsx",
            actor=uuid.uuid4(),
        )
    assert exc.value.code == "SIM_TEMPLATE_VERSION_MISMATCH"
    assert exc.value.status == 422


@pytest.mark.asyncio
async def test_preview_stateful_accepts_missing_version_with_warning(
    db, make_project, tmp_path
):
    """无版本 ⇒ **不抛**，warnings 里点名「未标注模板版本」。"""
    proj = await make_project()
    p = tmp_path / "nov.xlsx"
    _build_xlsx(p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS)
    result = await ImportService.preview_excel_stateful(
        db,
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        path=p,
        source_file_name="nov.xlsx",
        actor=uuid.uuid4(),
    )
    warnings = result["preview"]["warnings"]
    assert any("未标注模板版本" in w for w in warnings), warnings


@pytest.mark.asyncio
async def test_preview_stateful_persists_template_version(db, make_project, tmp_path):
    """版本**落库**（可审计）。"""
    proj = await make_project()
    p = tmp_path / "v1.xlsx"
    _build_xlsx(
        p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS,
        version=STREAM_TEMPLATE_VERSION, version_sheet=True,
    )
    result = await ImportService.preview_excel_stateful(
        db,
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        path=p,
        source_file_name="v1.xlsx",
        actor=uuid.uuid4(),
    )
    await db.commit()
    from app.models.sim_import import SimImport

    row = await db.get(SimImport, result["import_id"])
    assert row is not None
    assert row.template_version == STREAM_TEMPLATE_VERSION


@pytest.mark.asyncio
async def test_preview_stateful_persists_none_for_unversioned(db, make_project, tmp_path):
    """无版本文件 ⇒ 落库 **None**（不是「假装是 1」）。"""
    proj = await make_project()
    p = tmp_path / "nov2.xlsx"
    _build_xlsx(p, sheet1=_SHEET1_ROWS, sheet2=_SHEET2_ROWS)
    result = await ImportService.preview_excel_stateful(
        db,
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        path=p,
        source_file_name="nov2.xlsx",
        actor=uuid.uuid4(),
    )
    await db.commit()
    from app.models.sim_import import SimImport

    row = await db.get(SimImport, result["import_id"])
    assert row is not None
    assert row.template_version is None


def test_error_code_registered_in_meta_registry():
    """改名后的码必须**已登记**在 meta 清单里（且旧码已消失）。

    ⚠️ `meta_service._scan_error_codes` 是 **AST 扫描**（只认字面量
    `raise PcsError(code="…")`）⇒ 用别名/工厂函数会**静默漏注册** ⇒
    前端拿不到 `ui_behavior` ⇒ 只能显示「服务器错误」。
    """
    from app.services.meta_service import get_error_codes

    codes = {c["code"]: c for c in get_error_codes()}
    assert "SIM_TEMPLATE_VERSION_MISMATCH" in codes, sorted(codes)
    assert "STREAM_TEMPLATE_VERSION_MISMATCH" not in codes, (
        "旧码仍在清单里 ⇒ 改名前后两个码并存"
    )
    item = codes["SIM_TEMPLATE_VERSION_MISMATCH"]
    assert item["http"] == 422
    assert item["ui_behavior"] == "inline_field_error"
