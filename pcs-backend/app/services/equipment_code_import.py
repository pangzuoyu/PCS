"""设备编号模板导入（.doc/.docx/.xlsx/.xls/.txt）与标准模板下载。

解析逻辑与管道编号导入同构：既接受 PPG 原始设备编号规格文档，
也接受标准模板 xlsx（结构化分段表）。
"""
from __future__ import annotations

import io
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.equipment_code_validator import EquipmentCodeValidator, Severity
from app.services.pipe_import import (
    MAX_IMPORT_BYTES,
    _SPEC_SUFFIXES,
    _err,
    _extract_doc_text,
    _normalize_header,
    _read_workbook_rows,
    _split_values,
    _text,
)

_EQUIPMENT_CLASS_VALUES = [
    "R", "V", "T", "A", "P", "C", "E", "F", "S", "M", "X",
]

_EQUIPMENT_NUMBERING_SEGMENTS: list[dict[str, Any]] = [
    {
        "key": "equipment_class",
        "type": "enum",
        "position": 1,
        "length": 1,
        "values": list(_EQUIPMENT_CLASS_VALUES),
        "required": True,
    },
    {
        "key": "unit_class",
        "type": "enum",
        "position": 2,
        "length": 1,
        "values": [str(n) for n in range(10)],
        "required": True,
    },
    {
        "key": "unit_serial",
        "type": "free_text",
        "position": 3,
        "length": 1,
        "regex": "[0-9]",
        "required": True,
    },
    {
        "key": "serial_no",
        "type": "free_text",
        "position": 4,
        "length": 2,
        "regex": "(?:0[1-9]|[1-9][0-9])",
        "required": True,
    },
    {
        "key": "same_equipment_no",
        "type": "enum",
        "position": 5,
        "length": 1,
        "values": [chr(c) for c in range(ord("A"), ord("Z") + 1)],
        "required": False,
    },
]


@dataclass(frozen=True)
class ParsedEquipmentFormat:
    format_definition: dict[str, Any]
    warnings: list[str] = field(default_factory=list)


_EQUIPMENT_VALID_TYPES = {"enum", "free_text", "constant", "delimiter"}


def _parse_required(raw: Any) -> bool:
    text = _text(raw).lower()
    if not text:
        return True
    return text not in {"false", "0", "no", "n", "否", "非必填", "可选"}


def _parse_structured_spec(rows: list[list[Any]]) -> dict[str, Any] | None:
    header_idx = -1
    mapping: dict[str, int] = {}
    for idx, row in enumerate(rows[:10]):
        headers = [_normalize_header(c) for c in row]
        if "type" not in headers or "key" not in headers:
            continue
        header_idx = idx
        for col, h in enumerate(headers):
            if h in {"position", "序号", "位置"}:
                mapping.setdefault("position", col)
            elif h in {"key", "段键", "字段"}:
                mapping["key"] = col
            elif h in {"type", "类型"}:
                mapping["type"] = col
            elif h in {"length", "长度"}:
                mapping["length"] = col
            elif h in {"values", "枚举值"}:
                mapping["values"] = col
            elif h in {"value", "常量值"}:
                mapping["value"] = col
            elif h in {"separator", "分隔符"}:
                mapping["separator"] = col
            elif h in {"regex", "正则"}:
                mapping["regex"] = col
            elif h in {"required", "必填"}:
                mapping["required"] = col
        break
    if header_idx < 0:
        return None
    segments: list[dict[str, Any]] = []
    for offset, row in enumerate(rows[header_idx + 1:], start=1):
        if not any(_text(c) for c in row):
            continue

        def cell(name: str) -> Any:
            col = mapping.get(name)
            return row[col] if col is not None and col < len(row) else None

        key = _text(cell("key"))
        seg_type = _text(cell("type")).lower()
        if not key or not seg_type:
            continue
        if seg_type not in _EQUIPMENT_VALID_TYPES:
            raise _err(
                "EQUIPMENT_CODE_IMPORT_INVALID",
                f"第 {offset} 段类型 {seg_type!r} 不受支持"
                "（支持 enum / free_text / constant / delimiter）",
            )
        length_raw = cell("length")
        try:
            length = int(float(length_raw)) if _text(length_raw) else 1
        except (TypeError, ValueError):
            length = 1
        seg: dict[str, Any] = {
            "key": key,
            "type": seg_type,
            "position": len(segments) + 1,
            "length": max(1, length),
            "required": _parse_required(cell("required")),
        }
        if seg_type == "enum":
            seg["values"] = _split_values(cell("values"))
        elif seg_type == "constant":
            seg["value"] = _text(cell("value"))
        elif seg_type == "delimiter":
            seg["separator"] = _text(cell("separator"))
        elif seg_type == "free_text":
            regex = _text(cell("regex"))
            if regex:
                seg["regex"] = regex
        segments.append(seg)
    if not segments:
        return None
    separator = ""
    if any(s["type"] == "delimiter" for s in segments):
        separator = ""
    return {"separator": separator, "segments": segments}


def _parse_doc_spec(text: str) -> ParsedEquipmentFormat:
    lowered = text.lower()
    if not (
        "equipment numbering" in lowered
        or (
            "equipment classification" in lowered
            and "unit classification" in lowered
        )
        or ("设备编号" in text and "设备分类" in text)
    ):
        raise _err(
            "EQUIPMENT_CODE_IMPORT_PARSE_FAILED",
            "未识别到设备编号规格（需包含 Equipment Numbering Specification / "
            "Equipment classification 等章节）",
        )
    segment_defs = [dict(seg) for seg in _EQUIPMENT_NUMBERING_SEGMENTS]
    warnings: list[str] = []
    example = re.search(
        r"\b([RVTAPCEFSMX])\s+(\d)\s+(\d)\s+(\d{2})\s+([A-Z])\b",
        text,
    )
    if example:
        code = "".join(example.groups())
        warnings.append(f"已识别示例编号：{code}")
    warnings.append(
        "已按参考规格生成 5 段设备编号格式"
        "（设备分类-单元分类-单元序号-设备序号-同设备编号，末段可省略）"
    )
    return ParsedEquipmentFormat(
        format_definition={"separator": "", "segments": segment_defs},
        warnings=warnings,
    )


def parse_equipment_format(data: bytes, filename: str) -> ParsedEquipmentFormat:
    suffix = Path(filename).suffix.lower()
    if suffix not in _SPEC_SUFFIXES:
        raise _err(
            "EQUIPMENT_CODE_IMPORT_FORMAT",
            "仅支持 .doc / .docx / .xlsx / .xls / .txt 设备编号规格文件",
        )
    if not data:
        raise _err("EQUIPMENT_CODE_IMPORT_EMPTY", "文件为空")
    if len(data) > MAX_IMPORT_BYTES:
        raise _err("EQUIPMENT_CODE_IMPORT_TOO_LARGE", "文件超过 10 MB 限制")
    warnings: list[str] = []
    if suffix in {".xlsx", ".xls"}:
        try:
            sheets = _read_workbook_rows(data, suffix)
        except Exception as exc:  # noqa: BLE001
            raise _err(
                "EQUIPMENT_CODE_IMPORT_PARSE_FAILED", f"无法读取表格：{exc}",
            ) from exc
        structured: dict[str, Any] | None = None
        for sheet_name, rows in sheets:
            if _normalize_header(sheet_name) in {"说明", "instructions", "readme"}:
                continue
            structured = _parse_structured_spec(rows)
            if structured:
                break
        if structured:
            fmt = structured
        else:
            text = "\n".join(
                " ".join(_text(c) for c in row)
                for _, rows in sheets for row in rows
            )
            parsed = _parse_doc_spec(text)
            fmt = parsed.format_definition
            warnings.extend(parsed.warnings)
    else:
        text = _extract_doc_text(data, suffix)
        if not text.strip():
            raise _err(
                "EQUIPMENT_CODE_IMPORT_PARSE_FAILED", "未能从文件中提取文本",
            )
        parsed = _parse_doc_spec(text)
        fmt = parsed.format_definition
        warnings.extend(parsed.warnings)

    issues = EquipmentCodeValidator.validate_format_definition(fmt)
    errors = [i.message for i in issues if i.severity == Severity.ERROR]
    if errors:
        raise _err("EQUIPMENT_CODE_IMPORT_INVALID", "；".join(errors))
    warnings.extend(i.message for i in issues if i.severity == Severity.WARN)
    return ParsedEquipmentFormat(format_definition=fmt, warnings=warnings)


async def import_equipment_code_template(
    db: AsyncSession,
    *,
    data: bytes,
    filename: str,
    template_name: str | None,
    actor: Any,
) -> dict[str, Any]:
    from app.services.equipment_code_template_service import (
        EquipmentCodeTemplateService,
    )

    parsed = parse_equipment_format(data, filename)
    name = (template_name or "").strip() or "EQUIPMENT_NUMBERING"
    tpl = await EquipmentCodeTemplateService.create_company(
        db,
        data={
            "template_name": name,
            "format_definition_json": parsed.format_definition,
            "version": "1",
        },
        actor=actor,
    )
    return {
        "source_filename": filename,
        "template_id": tpl.template_id,
        "template_name": tpl.template_name,
        "status": tpl.status,
        "segment_count": len(parsed.format_definition["segments"]),
        "warnings": parsed.warnings,
    }


async def import_equipment_code_config(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    data: bytes,
    filename: str,
    config_name: str | None,
    actor: Any,
) -> dict[str, Any]:
    from app.services.equipment_code_template_service import (
        EquipmentCodeTemplateService,
    )

    parsed = parse_equipment_format(data, filename)
    name = (config_name or "").strip() or "EQUIPMENT_NUMBERING"
    cfg = await EquipmentCodeTemplateService.create_project_config(
        db,
        project_id=project_id,
        config_name=name,
        format_definition_json=parsed.format_definition,
        actor=actor,
    )
    return {
        "source_filename": filename,
        "config_id": cfg.config_id,
        "config_name": cfg.config_name,
        "status": cfg.status,
        "segment_count": len(parsed.format_definition["segments"]),
        "warnings": parsed.warnings,
    }


def build_equipment_numbering_template() -> bytes:
    wb = Workbook()
    sheet = wb.active
    sheet.title = "EQUIPMENT_NUMBERING"
    sheet.append([
        "Position", "Key", "Type", "Length", "Values", "Value",
        "Separator", "Regex", "Required", "Description", "Example",
    ])
    descriptions = {
        "equipment_class": (
            "设备分类（R/V/T/A/P/C/E/F/S/M/X）", "T",
        ),
        "unit_class": ("单元分类（0~9）", "1"),
        "unit_serial": ("单元序号（1 位数字）", "0"),
        "serial_no": ("设备序号（01~99）", "01"),
        "same_equipment_no": ("同设备序号（A~Z，可省略）", "A"),
    }
    for seg in _EQUIPMENT_NUMBERING_SEGMENTS:
        desc, example = descriptions[seg["key"]]
        sheet.append([
            seg["position"], seg["key"], seg["type"], seg.get("length", 1),
            ",".join(seg.get("values", [])), seg.get("value", ""),
            "", seg.get("regex", ""),
            "是" if seg.get("required", True) else "否",
            desc, example,
        ])
    notes = wb.create_sheet("说明")
    notes.append(["字段", "说明"])
    notes.append(["Key", "段 key，段内唯一"])
    notes.append(["Type", "enum / free_text / constant / delimiter"])
    notes.append(["Length", "段长度（正整数）"])
    notes.append(["Values", "枚举值，逗号分隔（enum 必填）"])
    notes.append(["Regex", "自由文本段正则（fullmatch 校验，可选）"])
    notes.append(["Required", "是否必填；可选段只能位于末尾"])
    notes.append([
        "导入",
        "本模板可直接导入；也可导入 PPG 原始 .doc 设备编号规格文件，"
        "示例编号 T1001A",
    ])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


__all__ = [
    "ParsedEquipmentFormat",
    "build_equipment_numbering_template",
    "import_equipment_code_config",
    "import_equipment_code_template",
    "parse_equipment_format",
]
