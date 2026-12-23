"""PMS Word 模板解析测试（python-docx 生成迷你模板）。"""
from __future__ import annotations

import io

import pytest
from docx import Document

from app.services import pms_doc_parser
from app.services.exceptions import PcsError
from app.services.pms_doc_parser import parse_pms_document
from tests.pms_doc_fixtures import build_pms_docx


def test_parse_complete_template():
    data = build_pms_docx()
    doc = parse_pms_document(data, "pms.docx")
    assert doc.source_file == "pms.docx"
    assert [c.class_no for c in doc.classes] == ["U6", "U7"]
    u6 = doc.classes[0]
    assert u6.service == "Steam, Condensate"
    assert u6.corrosion_allowance == "1.6"
    assert u6.pwht == "No"
    assert u6.branch_table == "1"
    assert [(p.temp, p.pressure) for p in u6.pt_rating] == [
        ("-29/38", "1.96"),
        ("50", "1.92"),
        ("100", "1.77"),
        ("150", "1.58"),
        ("200", "1.38"),
        ("250", "1.21"),
    ]
    assert [(c.group, c.item) for c in u6.components] == [
        ("PIPE", "管 子 PIPE"),
        ("FITTING", "90°弯头 90 ELBOW"),
        ("FITTING", "90°弯头 90 ELBOW"),
        ("FLANGE", "法 兰 FLANGE"),
        ("GASKET", "垫 片 GASKET"),
        ("BOLT", "螺栓/螺母 S.BOLT /NUT x 2"),
        ("VALVE", "球 阀 BALL"),
        ("VALVE", "闸 阀 GATE"),
    ]
    # 续行继承上一行 item（NOM. SIZE 2 – 6 / A234 WPB）
    fitting = u6.components[2]
    assert fitting.nom_size == "2 – 6"
    assert fitting.material == "A234 WPB"
    # 只有 item 的续行占位被跳过，不产生空组件
    assert all(c.material or c.nom_size or c.standard for c in u6.components)
    assert u6.notes == ["NOTE:", "1. 焊后接头应补涂锌粉漆"]


def test_doc_suffix_uses_libreoffice_conversion(monkeypatch):
    data = build_pms_docx()
    calls: list[str] = []

    def fake_convert(raw: bytes, filename: str) -> bytes:
        calls.append(filename)
        return data

    monkeypatch.setattr(pms_doc_parser, "_convert_doc_to_docx", fake_convert)
    parsed = parse_pms_document(b"fake-doc-bytes", "classification.doc")
    assert calls == ["classification.doc"]
    assert [c.class_no for c in parsed.classes] == ["U6", "U7"]


def test_doc_suffix_convert_error_is_422(monkeypatch):
    def fail(raw: bytes, filename: str) -> bytes:
        raise PcsError(code="PMS_IMPORT_CONVERT_FAILED", status=422, message="no soffice")

    monkeypatch.setattr(pms_doc_parser, "_convert_doc_to_docx", fail)
    with pytest.raises(PcsError) as exc:
        parse_pms_document(b"fake", "a.doc")
    assert exc.value.status == 422
    assert exc.value.code == "PMS_IMPORT_CONVERT_FAILED"


def test_unsupported_suffix_is_422():
    with pytest.raises(PcsError) as exc:
        parse_pms_document(b"x", "pms.pdf")
    assert exc.value.status == 422
    assert exc.value.code == "PMS_IMPORT_UNSUPPORTED_FILE"


def test_too_large_is_422():
    with pytest.raises(PcsError) as exc:
        parse_pms_document(b"x" * (pms_doc_parser.MAX_FILE_BYTES + 1), "pms.docx")
    assert exc.value.code == "PMS_IMPORT_FILE_TOO_LARGE"


def test_missing_class_is_422():
    doc = Document()
    doc.add_paragraph("no classes here")
    buf = io.BytesIO()
    doc.save(buf)
    with pytest.raises(PcsError) as exc:
        parse_pms_document(buf.getvalue(), "empty.docx")
    assert exc.value.status == 422
    assert exc.value.code == "PMS_IMPORT_TEMPLATE_INVALID"


def test_duplicate_class_is_422():
    data = build_pms_docx(class_codes=("U6", "U6"))
    with pytest.raises(PcsError) as exc:
        parse_pms_document(data, "dup.docx")
    assert exc.value.code == "PMS_IMPORT_TEMPLATE_INVALID"
    assert "U6" in exc.value.message


def test_class_without_components_is_422():
    doc = Document()
    doc.add_paragraph("CLASS No.: U9")
    doc.add_paragraph("SERVICE")
    buf = io.BytesIO()
    doc.save(buf)
    with pytest.raises(PcsError) as exc:
        parse_pms_document(buf.getvalue(), "no_components.docx")
    assert exc.value.code == "PMS_IMPORT_TEMPLATE_INVALID"
    assert "U9" in exc.value.message
