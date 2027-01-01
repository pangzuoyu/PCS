"""设备编号模板解析与校验测试。"""
from __future__ import annotations

from pathlib import Path

from app.services.equipment_code_import import (
    build_equipment_numbering_template,
    parse_equipment_format,
)
from app.services.equipment_code_validator import EquipmentCodeValidator, Severity

SAMPLE = (
    Path(__file__).resolve().parents[3]
    / "sample"
    / "EUIPMENT  LINE NUMBERING SPECIFICATION2（CONFIRMED BY CLIENT）.doc"
)


def test_parse_sample_doc() -> None:
    assert SAMPLE.exists()
    parsed = parse_equipment_format(SAMPLE.read_bytes(), SAMPLE.name)
    segs = parsed.format_definition["segments"]
    assert parsed.format_definition["separator"] == ""
    assert [s["key"] for s in segs] == [
        "equipment_class", "unit_class", "unit_serial",
        "serial_no", "same_equipment_no",
    ]
    assert segs[0]["values"] == [
        "R", "V", "T", "A", "P", "C", "E", "F", "S", "M", "X",
    ]
    assert segs[4]["required"] is False
    assert any("T1001A" in w for w in parsed.warnings)


def test_parse_standard_xlsx_roundtrip() -> None:
    data = build_equipment_numbering_template()
    parsed = parse_equipment_format(data, "equipment-numbering-template.xlsx")
    segs = parsed.format_definition["segments"]
    assert len(segs) == 5
    assert segs[0]["type"] == "enum"
    assert segs[4]["required"] is False


def test_validate_code_accepts_and_rejects() -> None:
    fmt = parse_equipment_format(
        SAMPLE.read_bytes(), SAMPLE.name,
    ).format_definition
    ok = EquipmentCodeValidator.validate_code(fmt, "T1001A")
    assert ok.valid is True
    assert ok.segments == {
        "equipment_class": "T",
        "unit_class": "1",
        "unit_serial": "0",
        "serial_no": "01",
        "same_equipment_no": "A",
    }
    # 末段可省略
    assert EquipmentCodeValidator.validate_code(fmt, "T1001").valid is True
    # 分类字母非法
    bad = EquipmentCodeValidator.validate_code(fmt, "Z1001A")
    assert bad.valid is False and any("equipment_class" in e for e in bad.errors)
    # 序号格式非法（00 / 100 / 长度）
    assert EquipmentCodeValidator.validate_code(fmt, "T1000A").valid is False
    assert EquipmentCodeValidator.validate_code(fmt, "T1001AB").valid is False
    assert EquipmentCodeValidator.validate_code(fmt, "T100").valid is False


def test_format_validation_rules() -> None:
    issues = EquipmentCodeValidator.validate_format_definition({
        "separator": "",
        "segments": [
            {"key": "a", "type": "enum", "length": 1, "values": []},
            {"key": "a", "type": "auto_increment", "length": 1},
            {"key": "c", "type": "free_text", "length": 1, "regex": "("},
        ],
    })
    rules = {i.rule_id for i in issues if i.severity == Severity.ERROR}
    assert {"EQP-V02", "EQP-V03", "EQP-V05", "EQP-V06"} <= rules
    opt_then_req = EquipmentCodeValidator.validate_format_definition({
        "separator": "",
        "segments": [
            {"key": "a", "type": "free_text", "length": 1, "required": False},
            {"key": "b", "type": "free_text", "length": 1},
        ],
    })
    assert any(i.rule_id == "EQP-V07" for i in opt_then_req)
