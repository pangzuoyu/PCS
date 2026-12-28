"""介质代码 / 管道编号规格导入服务测试。"""
from __future__ import annotations

import io
import uuid

import pytest
import pytest_asyncio
from openpyxl import Workbook, load_workbook

from app.models.pipe_code_template import ProjectPipeCodeConfig
from app.models.project import Project, Workspace
from app.models.stream_symbol import ProjectStreamSymbol
from app.services.exceptions import PcsError
from app.services.pipe_import import (
    build_line_numbering_template,
    build_medium_code_template,
    import_medium_codes,
    import_pipe_code_config,
    parse_medium_codes,
    parse_pipe_format,
    preview_medium_codes,
)

pytestmark = pytest.mark.asyncio


def _workbook_bytes(sheets: list[tuple[str, list[list[object]]]]) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets:
        ws = wb.create_sheet(title=name)
        for row in rows:
            ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest_asyncio.fixture
async def make_project(db):
    async def _make():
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


class TestParseMediumCodes:
    async def test_parses_process_and_utility_sheets_trimming_and_dedup(self):
        data = _workbook_bytes(
            [
                (
                    "Sheet1",
                    [
                        ["PROCESS MEDIUM CODE"],
                        ["ITEM", "Code", "Medium", "REMARK"],
                        [1, " ab ", "  Process Air  ", None],
                        [2, "AB", "Duplicate", None],
                        [3, "CD-1", "Condensate", None],
                    ],
                ),
                (
                    "Sheet2",
                    [
                        ["UTILITY MEDIUM CODE"],
                        ["ITEM", "Medium", "CODE", "REMARK"],
                        [1, "Cooling Water", "CW", None],
                    ],
                ),
            ]
        )
        parsed = parse_medium_codes(data, "MEDIUM CODE REGULATION.xlsx")
        by_code = {row.code: row for row in parsed.rows}
        assert by_code["AB"].name == "Process Air"
        assert by_code["AB"].category == "PROCESS"
        assert by_code["CD-1"].category == "PROCESS"
        assert by_code["CW"].name == "Cooling Water"
        assert by_code["CW"].category == "UTILITY"
        assert len(parsed.rows) == 3
        assert any("AB" in w and "重复" in w for w in parsed.warnings)

    async def test_bad_suffix_and_empty_are_422(self):
        with pytest.raises(PcsError) as exc:
            parse_medium_codes(b"abc", "codes.csv")
        assert exc.value.status == 422
        assert exc.value.code == "MEDIUM_CODE_IMPORT_FORMAT"

        with pytest.raises(PcsError) as exc:
            parse_medium_codes(b"", "codes.xlsx")
        assert exc.value.code == "MEDIUM_CODE_IMPORT_EMPTY"

    async def test_template_roundtrip(self):
        data = build_medium_code_template()
        wb = load_workbook(io.BytesIO(data), read_only=True)
        assert wb.sheetnames == ["PROCESS", "UTILITY", "说明"]
        wb.close()
        # 标准模板写入示例行后可被解析回
        filled = _workbook_bytes(
            [
                ("PROCESS", [["Code", "Medium", "Remark"], ["PP", "工艺水", None]]),
                ("UTILITY", [["Code", "Medium", "Remark"], ["CW", "循环水", None]]),
            ]
        )
        parsed = parse_medium_codes(filled, "medium-code-template.xlsx")
        assert [(r.code, r.name, r.category) for r in parsed.rows] == [
            ("PP", "工艺水", "PROCESS"),
            ("CW", "循环水", "UTILITY"),
        ]


class TestImportMediumCodes:
    async def test_create_then_update_then_skip(self, db, actor, make_project):
        proj = await make_project()
        data = _workbook_bytes(
            [
                (
                    "PROCESS",
                    [
                        ["Code", "Medium", "Remark"],
                        ["PP", "工艺水", None],
                        ["CW", "循环水", None],
                    ],
                )
            ]
        )
        first = await import_medium_codes(
            db, project_id=proj.project_id, data=data,
            filename="codes.xlsx", actor=actor,
        )
        assert (first["created"], first["updated"], first["skipped"]) == (2, 0, 0)

        again = await import_medium_codes(
            db, project_id=proj.project_id, data=data,
            filename="codes.xlsx", actor=actor,
        )
        assert (again["created"], again["updated"], again["skipped"]) == (0, 0, 2)

        changed = _workbook_bytes(
            [("PROCESS", [["Code", "Medium", "Remark"], ["PP", "工艺水改", None]])]
        )
        third = await import_medium_codes(
            db, project_id=proj.project_id, data=changed,
            filename="codes.xlsx", actor=actor,
        )
        assert (third["created"], third["updated"], third["skipped"]) == (0, 1, 0)
        row = (
            await db.execute(
                ProjectStreamSymbol.__table__.select().where(
                    ProjectStreamSymbol.project_id == proj.project_id,
                    ProjectStreamSymbol.symbol == "PP",
                )
            )
        ).one()
        assert row.name == "工艺水改"

    async def test_preview_does_not_persist_and_protects_non_draft(
        self, db, actor, make_project,
    ):
        proj = await make_project()
        data = _workbook_bytes(
            [("PROCESS", [["Code", "Medium", "Remark"], ["PP", "工艺水", None]])]
        )
        preview = await preview_medium_codes(
            db, project_id=proj.project_id, data=data, filename="codes.xlsx",
        )
        assert (preview["created"], preview["updated"], preview["skipped"]) == (1, 0, 0)
        rows = (
            await db.execute(
                ProjectStreamSymbol.__table__.select().where(
                    ProjectStreamSymbol.project_id == proj.project_id,
                )
            )
        ).all()
        assert rows == []

        first = await import_medium_codes(
            db, project_id=proj.project_id, data=data,
            filename="codes.xlsx", actor=actor,
        )
        assert first["created"] == 1
        row = (
            await db.execute(
                ProjectStreamSymbol.__table__.select().where(
                    ProjectStreamSymbol.project_id == proj.project_id,
                    ProjectStreamSymbol.symbol == "PP",
                )
            )
        ).one()
        assert row.status == "DRAFT"
        await db.execute(
            ProjectStreamSymbol.__table__.update()
            .where(ProjectStreamSymbol.project_id == proj.project_id)
            .values(status="PENDING")
        )
        await db.commit()

        changed = _workbook_bytes(
            [("PROCESS", [["Code", "Medium", "Remark"], ["PP", "工艺水改", None]])]
        )
        blocked = await import_medium_codes(
            db, project_id=proj.project_id, data=changed,
            filename="codes.xlsx", actor=actor,
        )
        assert blocked["updated"] == 0 and blocked["skipped"] == 1
        assert "仅草稿可更新" in blocked["items"][0]["reason"]


class TestParsePipeFormat:
    async def test_doc_spec_text_parses_seven_segments_and_aligns_symbol(self):
        text = (
            "PIPING NUMBERING SPECIFICATION\n"
            "Pipe size - 2 digits\n"
            "Medium - 5 characters\n"
            "Material - 3 characters\n"
            "Unit class - 0-9\n"
            "Unit serial - 2 digits\n"
            "Pipe serial - 3 digits auto increment\n"
            "Tracing - H/P/E/C/S/W\n"
            "Example: 2-PP-PL2-1-1-102-H\n"
        ).encode()
        parsed = parse_pipe_format(text, "spec.txt", symbol_key="PP")
        fmt = parsed.format_definition
        assert fmt["separator"] == "-"
        assert len(fmt["segments"]) == 7
        assert [s["key"] for s in fmt["segments"]] == [
            "pipe_size", "PP", "material", "unit_class",
            "unit_serial", "pipe_serial", "tracing",
        ]
        assert next(s for s in fmt["segments"] if s["key"] == "PP")["type"] == "stream_symbol"
        assert any("示例编号" in w for w in parsed.warnings)

    async def test_structured_template_roundtrip(self):
        data = build_line_numbering_template()
        parsed = parse_pipe_format(data, "line-numbering-template.xlsx", symbol_key="AB")
        fmt = parsed.format_definition
        types = [s["type"] for s in fmt["segments"]]
        assert types == [
            "free_text", "stream_symbol", "free_text", "enum",
            "free_text", "auto_increment", "enum",
        ]
        medium = next(s for s in fmt["segments"] if s["type"] == "stream_symbol")
        assert medium["key"] == "AB"
        assert medium["length"] >= 4
        assert next(s for s in fmt["segments"] if s["key"] == "tracing")["values"] == [
            "H", "P", "E", "C", "S", "W",
        ]

    async def test_unsupported_text_is_422(self):
        with pytest.raises(PcsError) as exc:
            parse_pipe_format(b"hello world", "notes.txt", symbol_key="P")
        assert exc.value.code == "PIPE_CODE_IMPORT_PARSE_FAILED"
        assert exc.value.status == 422


class TestImportPipeCodeConfig:
    async def test_no_symbol_still_creates_draft_with_placeholder_key(
        self, db, actor, make_project,
    ):
        proj = await make_project()
        data = build_line_numbering_template()
        result = await import_pipe_code_config(
            db, project_id=proj.project_id, data=data,
            filename="spec.xlsx", config_name="LINE", actor=actor,
        )
        assert result["status"] == "DRAFT"
        assert any("尚无有效介质代码" in w for w in result["warnings"])
        cfg = await db.get(ProjectPipeCodeConfig, result["config_id"])
        medium = next(
            s for s in cfg.format_definition_json["segments"]
            if s["type"] == "stream_symbol"
        )
        assert medium["key"] == "medium"

    async def test_creates_draft_config_and_rejects_duplicate_name(
        self, db, actor, make_project,
    ):
        proj = await make_project()
        db.add(
            ProjectStreamSymbol(
                project_id=proj.project_id,
                source_symbol_id=None,
                symbol="PP",
                name="工艺水",
                category="PROCESS",
                snapshot_json=None,
                override_json={},
                status="DRAFT",
                is_active=True,
            )
        )
        await db.commit()
        data = build_line_numbering_template()
        result = await import_pipe_code_config(
            db, project_id=proj.project_id, data=data,
            filename="spec.xlsx", config_name="LINE", actor=actor,
        )
        assert result["config_name"] == "LINE"
        assert result["status"] == "DRAFT"
        assert result["segment_count"] == 7

        with pytest.raises(PcsError) as exc:
            await import_pipe_code_config(
                db, project_id=proj.project_id, data=data,
                filename="spec.xlsx", config_name="LINE", actor=actor,
            )
        assert exc.value.code == "PROJECT_PIPE_CODE_CONFIG_DUP"
        assert exc.value.status == 409
