"""BEDD/BOD 多格式导入解析测试（xlsx / docx / pdf 文本层 / OCR 回退）。"""
from __future__ import annotations

import io

import pytest
from docx import Document as DocxDocument
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.services import bedd_import
from app.services.bedd_import import parse_bedd_file
from app.services.exceptions import PcsError

pytestmark = pytest.mark.asyncio


def _xlsx_bytes(rows: list[list[object]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "附件二-BEDD"
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = DocxDocument()
    for text in paragraphs:
        doc.add_paragraph(text)
    if table_rows:
        table = doc.add_table(rows=0, cols=len(table_rows[0]))
        for row in table_rows:
            cells = table.add_row().cells
            for cell, value in zip(cells, row, strict=True):
                cell.text = value
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


class TestParseXlsx:
    async def test_meteorology_and_unit_conversion(self):
        data = _xlsx_bytes(
            [
                ["1.1 气象条件", None, None],
                ["年平均气温", 25.5, "℃"],
                ["极端最高气温", 100, "℉"],
                ["年平均气压", 101.3, "kPa"],
                ["年主导风向", "NE", None],
            ]
        )
        result = parse_bedd_file(data, "sample.xlsx")
        assert result.format == "xlsx"
        met = result.proposed_document["meteorology"]
        assert met["temperature"] == 25.5
        assert met["temperature_max"] == pytest.approx(37.777778, abs=1e-4)
        assert met["pressure"] == 101.3
        assert met["wind_direction"] == "NE"

    async def test_unsupported_unit_warns_without_writing(self):
        data = _xlsx_bytes(
            [
                ["1.1 气象条件", None],
                ["极端最高气温", 40, "furlong"],
                ["年平均气温", 20, "℃"],
            ]
        )
        result = parse_bedd_file(data, "units.xlsx")
        assert result.proposed_document["meteorology"]["temperature"] == 20
        assert "temperature_max" not in result.proposed_document["meteorology"]
        assert any("单位不支持" in w["message"] for w in result.warnings)

    async def test_missing_sheet_is_422(self):
        wb = Workbook()
        wb.active.title = "other"
        wb.active.append(["nothing"])
        buf = io.BytesIO()
        wb.save(buf)
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(buf.getvalue(), "bad.xlsx")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"


class TestParseDocx:
    async def test_table_fields_and_section_text(self):
        data = _docx_bytes(
            paragraphs=["Design Basis", "2.1 Site Conditions"],
            table_rows=[
                ["年平均气温", "18.5", "℃"],
                ["场地地下水深度", "3.5", "m"],
            ],
        )
        result = parse_bedd_file(data, "bod.docx")
        assert result.format == "docx"
        doc = result.proposed_document
        assert doc["meteorology"]["temperature"] == 18.5
        assert doc["hydrology_geology"]["groundwater_depth"] == 3.5

    async def test_unknown_file_has_no_fields_422(self):
        data = _docx_bytes(["Lorem ipsum dolor sit amet"])
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(data, "empty.docx")
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"


class TestParsePdf:
    async def test_text_layer_pdf(self):
        data = _pdf_bytes(
            [
                "1.1 Meteorology",
                "Annual average temperature: 15.2 C",
                "Extreme high temperature: 38.4 C",
                "Basic wind pressure: 0.45 kPa",
            ]
        )
        result = parse_bedd_file(data, "bedd.pdf")
        assert result.format == "pdf"
        met = result.proposed_document["meteorology"]
        assert met["temperature"] == 15.2
        assert met["temperature_max"] == 38.4
        assert met["wind_pressure"] == 0.45

    async def test_scanned_pdf_uses_ocr_fallback(self, monkeypatch):
        # 没有文本层（只有空页）→ 走 _ocr_pdf
        data = _pdf_bytes([])
        monkeypatch.setattr(
            bedd_import,
            "_ocr_pdf",
            lambda _data: ["1.1 Meteorology", "Annual average temperature: 21.5 C"],
        )
        result = parse_bedd_file(data, "scan.pdf")
        assert result.proposed_document["meteorology"]["temperature"] == 21.5

    async def test_ocr_unavailable_is_422(self, monkeypatch):
        data = _pdf_bytes([])

        def fail(_data):
            raise bedd_import._ocr_error("OCR 不可用")

        monkeypatch.setattr(bedd_import, "_ocr_pdf", fail)
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(data, "scan.pdf")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_OCR_UNAVAILABLE"


class TestValidation:
    async def test_unsupported_suffix_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"abc", "notes.txt")
        assert exc.value.code == "BEDD_IMPORT_UNSUPPORTED_FORMAT"

    async def test_empty_file_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"", "empty.xlsx")
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"

    async def test_corrupt_file_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"not a real xlsx", "broken.xlsx")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"
