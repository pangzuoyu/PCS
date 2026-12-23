"""PMS 管道材料等级 Word 模板解析。

以 `CC07121065B-00-PI-SPC-0002 0 Piping Material Classification.doc` 为模板：
按 document body 顺序识别 `CLASS No.` 区块，解析等级头表（SERVICE / C.A. /
PWHT / BRANCH TABLE / P-T RATING）与三类组件表（管道管件 / 法兰垫片螺栓 / 阀门）。
模板中的索引表不导入；索引由解析出的等级明细实时生成。
"""
from __future__ import annotations

import io
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pydantic import ValidationError

from app.schemas.pms import PmsComponent, PmsPTRating, PmsSpec
from app.services.exceptions import PcsError

MAX_FILE_BYTES = 10 * 1024 * 1024
_ALLOWED_SUFFIXES = {".doc", ".docx"}
_CLASS_RE = re.compile(r"CLASS\s*No\.?\s*:?\s*([A-Za-z0-9-]+?)(?=CLASS|$|\s)", re.I)


@dataclass(frozen=True)
class ParsedPmsDocument:
    """解析结果：每个等级一份完整明细（含组件与 P-T 组合）。"""

    source_file: str
    classes: list[PmsSpec]


def _err(code: str, message: str) -> PcsError:
    return PcsError(code=code, status=422, message=message)


def _clean(value: Any) -> str:
    return " ".join(str(value).split()) if value is not None else ""


def _dedupe_cells(row: Any) -> list[str]:
    """读取一行单元格文本（合并单元格会重复同一文本，去掉相邻重复）。"""
    out: list[str] = []
    prev: object = object()
    for cell in row.cells:
        txt = _clean(cell.text)
        if txt != prev:
            out.append(txt)
            prev = txt
    return out


def _all_cells(row: Any) -> list[str]:
    return [_clean(c.text) for c in row.cells]


def _convert_doc_to_docx(data: bytes, filename: str) -> bytes:
    """用 LibreOffice headless 把 .doc 转成 .docx（临时目录，结束即清）。"""
    suffix = Path(filename).suffix.lower()
    with tempfile.TemporaryDirectory(prefix="pms_import_") as tmp:
        in_path = Path(tmp) / f"input{suffix}"
        in_path.write_bytes(data)
        try:
            subprocess.run(
                [
                    "soffice", "--headless", "--convert-to", "docx",
                    "--outdir", tmp, str(in_path),
                ],
                check=True,
                capture_output=True,
                timeout=300,
            )
        except FileNotFoundError as exc:
            raise _err(
                "PMS_IMPORT_CONVERT_FAILED",
                "当前环境未安装 LibreOffice，无法转换 .doc；请另存为 .docx 后上传",
            ) from exc
        except (subprocess.SubprocessError, OSError) as exc:
            raise _err(
                "PMS_IMPORT_CONVERT_FAILED",
                f".doc 转换失败：{exc}",
            ) from exc
        out_path = Path(tmp) / "input.docx"
        if not out_path.exists():
            raise _err("PMS_IMPORT_CONVERT_FAILED", ".doc 转换后未生成 docx 文件")
        return out_path.read_bytes()


def _iter_body(doc: Document):
    """按正文顺序产出 Paragraph / Table。"""
    for child in doc.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            yield Paragraph(child, doc)
        elif tag == "tbl":
            yield Table(child, doc)


def _header_map(table: Table) -> dict[str, int]:
    """从表头行（中文/英文两行）建立 字段 -> 列号 映射。"""
    aliases: dict[str, tuple[str, ...]] = {
        "item": ("ITEM", "名 称", "名称"),
        "nom_size": ("NOM. SIZE", "NOM.SIZE", "公称直径"),
        "material": ("MATERIAL", "材 料", "材料"),
        "produce": ("PRODUCE", "制 造"),
        "end_type": ("END", "端 部"),
        "type_or_thk": ("THK", "TYPE", "壁 厚", "类 型"),
        "face": ("FACE", "密封面"),
        "grade": ("CLASS", "等 级"),
        "body_trim": ("BODY/TRIM", "BODY / TRIM", "阀体 / 阀芯"),
        "valve_no": ("VAL. NO", "VAL.NO", "阀 号"),
        "standard": ("REF. NO", "REF.NO", "标 准 号", "标准号"),
        "note": ("NOTE", "备 注"),
    }
    mapping: dict[str, int] = {}
    header_rows = 0
    for row in table.rows[:3]:
        cells = _all_cells(row)
        found = False
        for col, raw in enumerate(cells):
            up = raw.upper()
            for field, names in aliases.items():
                if any(name.upper() in up for name in names):
                    found = True
                    mapping.setdefault(field, col)
        if found:
            header_rows += 1
        else:
            break
    mapping["_data_start"] = header_rows  # type: ignore[assignment]
    return mapping


def _table_kind(mapping: dict[str, int]) -> str | None:
    if "item" not in mapping:
        return None
    if "body_trim" in mapping or "valve_no" in mapping:
        return "VALVE"
    if "face" in mapping or "grade" in mapping:
        return "FLANGE_GROUP"
    return "PIPING_GROUP"


def _classify_group(item: str, kind: str) -> str:
    compact = item.replace(" ", "").upper()
    if kind == "VALVE":
        return "VALVE"
    if "BOLT" in compact or "螺栓" in item:
        return "BOLT"
    if "GASKET" in compact or "垫片" in item:
        return "GASKET"
    if "FLANGE" in compact or "法兰" in compact or "BLIND" in compact:
        return "FLANGE"
    if "管子" in compact or compact.startswith("PIPE") or "PIPE(" in compact:
        return "PIPE"
    if kind == "FLANGE_GROUP":
        return "FLANGE"
    return "FITTING"

def _parse_metadata(table: Table) -> dict[str, Any]:
    """解析等级头表：SERVICE / C.A. / PWHT / BRANCH TABLE / P-T RATING。"""
    meta: dict[str, Any] = {
        "service": "",
        "corrosion_allowance": "",
        "pwht": "",
        "branch_table": "",
        "pt_rating": [],
    }
    rows = [_all_cells(r) for r in table.rows]

    def next_value(row: list[str], key_idx: int) -> str:
        for v in row[key_idx + 1:]:
            if v and v.upper() not in {"BRANCH TABLE", "P.-T. RATING", "P-T RATING"}:
                return v
        return ""

    for row in rows:
        for i, cell in enumerate(row):
            up = cell.upper()
            if up.startswith("SERVICE"):
                if not meta["service"]:
                    meta["service"] = next_value(row, i)
            elif up.startswith("C.A."):
                if not meta["corrosion_allowance"]:
                    meta["corrosion_allowance"] = next_value(row, i)
            elif up.startswith("PWHT"):
                if not meta["pwht"]:
                    meta["pwht"] = next_value(row, i)
            elif "BRANCH" in up and "TABLE" in up:
                if not meta["branch_table"]:
                    meta["branch_table"] = next_value(row, i)

    temp_row: list[str] | None = None
    press_row: list[str] | None = None
    for row in rows:
        joined = " ".join(row).upper()
        if "TEMP" in joined and any("P.-T" in c.upper() or "P-T" in c.upper() for c in row):
            temp_row = row
        if "PRESS" in joined and any("P.-T" in c.upper() or "P-T" in c.upper() for c in row):
            press_row = row
    if temp_row and press_row:
        temp_label = next(
            (i for i, c in enumerate(temp_row) if "TEMP" in c.upper()), None
        )
        press_label = next(
            (i for i, c in enumerate(press_row) if "PRESS" in c.upper()), None
        )
        if temp_label is not None and press_label is not None:
            start = max(temp_label, press_label) + 1
            width = min(len(temp_row), len(press_row))
            pts: list[PmsPTRating] = []
            for col in range(start, width):
                temp = temp_row[col]
                press = press_row[col]
                if not temp or not press:
                    continue
                pts.append(PmsPTRating(temp=temp, pressure=press))
            meta["pt_rating"] = pts
    return meta


def _parse_component_table(
    table: Table, kind: str,
) -> list[dict[str, str]]:
    mapping = _header_map(table)
    start = int(mapping.get("_data_start", 2))
    out: list[dict[str, str]] = []
    prev_item = ""

    def cell(row: list[str], field: str) -> str:
        idx = mapping.get(field)
        if idx is None or idx >= len(row):
            return ""
        return row[idx]

    for r in table.rows[start:]:
        row = _all_cells(r)
        vals = {
            "item": cell(row, "item"),
            "nom_size": cell(row, "nom_size"),
            "material": cell(row, "material"),
            "produce": cell(row, "produce"),
            "end_type": cell(row, "end_type"),
            "type_or_thk": cell(row, "type_or_thk"),
            "face": cell(row, "face"),
            "grade": cell(row, "grade"),
            "body_trim": cell(row, "body_trim"),
            "valve_no": cell(row, "valve_no"),
            "standard": cell(row, "standard"),
            "note": cell(row, "note"),
        }
        other_values = [v for k, v in vals.items() if k != "item"]
        if not any(other_values):
            # 全空行 / 只有上一行 item 的续行占位：跳过
            continue
        item = vals["item"]
        if not item:
            if not prev_item:
                continue
            item = prev_item
        else:
            prev_item = item
        vals["item"] = item
        vals["group"] = _classify_group(item, kind)
        # 阀门表的 TYPE 放 type_or_thk；法兰表 CLASS -> grade 已由列映射处理
        out.append(vals)
    return out


def _parse_document(doc: Document, source_file: str) -> ParsedPmsDocument:
    classes: list[PmsSpec] = []
    current_no: str | None = None
    current_meta: dict[str, Any] = {}
    current_components: list[dict[str, str]] = []
    current_notes: list[str] = []
    seen_tables = 0
    seen_notes = False
    notes_stopped = False

    def flush() -> None:
        nonlocal current_no, current_meta, current_components, current_notes
        nonlocal seen_tables, seen_notes, notes_stopped
        if current_no is None:
            return
        if not current_components:
            raise _err(
                "PMS_IMPORT_TEMPLATE_INVALID",
                f"等级 {current_no} 未解析到组件明细",
            )
        try:
            spec = PmsSpec(
                source_file=source_file,
                class_no=current_no,
                service=str(current_meta.get("service", "")),
                corrosion_allowance=str(current_meta.get("corrosion_allowance", "")),
                pwht=str(current_meta.get("pwht", "")),
                branch_table=str(current_meta.get("branch_table", "")),
                pt_rating=current_meta.get("pt_rating", []),
                components=[PmsComponent.model_validate(c) for c in current_components],
                notes=current_notes,
            )
        except ValidationError as exc:
            raise _err(
                "PMS_IMPORT_TEMPLATE_INVALID",
                f"等级 {current_no} 字段不合法：{exc.errors()[0].get('msg')}",
            ) from exc
        classes.append(spec)
        current_no = None
        current_meta = {}
        current_components = []
        current_notes = []
        seen_tables = 0
        seen_notes = False
        notes_stopped = False

    class_keys: set[str] = set()
    for block in _iter_body(doc):
        if isinstance(block, Paragraph):
            text = _clean(block.text)
            m = _CLASS_RE.search(text)
            if m:
                code = m.group(1).strip().upper()
                flush()
                if not code:
                    continue
                if len(code) > 40:
                    raise _err("PMS_IMPORT_TEMPLATE_INVALID", f"等级号过长：{code}")
                if code in class_keys:
                    raise _err("PMS_IMPORT_TEMPLATE_INVALID", f"等级号重复：{code}")
                class_keys.add(code)
                current_no = code
                current_meta = {}
                current_components = []
                current_notes = []
                seen_tables = 0
                seen_notes = False
                notes_stopped = False
                continue
            if current_no is not None and text and seen_tables:
                # 组件表之后的段落（NOTE 及说明）全部保留，直到下一等级或支管表
                if text.upper().startswith("BRANCH CONNECTION TABLE"):
                    notes_stopped = True
                    continue
                if not notes_stopped and not text.upper().startswith("CLASS"):
                    current_notes.append(text)
                    seen_notes = True
            continue

        # table
        if current_no is None:
            continue
        cells0 = _all_cells(block.rows[0]) if block.rows else []
        joined0 = " ".join(cells0).upper()
        if "SERVICE" in joined0 and ("BRANCH" in joined0 or "P.-T" in joined0):
            current_meta = _parse_metadata(block)
            seen_tables += 1
            continue
        if "PIPING CLASS" in joined0 and "FLUID" in joined0:
            continue  # 模板索引表不导入
        kind = _table_kind(_header_map(block))
        if kind is None:
            continue
        rows = _parse_component_table(block, kind)
        if rows:
            current_components.extend(rows)
            seen_tables += 1
            seen_notes = False
    flush()

    if not classes:
        raise _err(
            "PMS_IMPORT_TEMPLATE_INVALID",
            "未找到任何 `CLASS No.` 管道材料等级区块",
        )
    return ParsedPmsDocument(source_file=source_file, classes=classes)


def parse_pms_document(data: bytes, filename: str) -> ParsedPmsDocument:
    """解析上传的 PMS `.doc` / `.docx` 模板。"""
    if len(data) > MAX_FILE_BYTES:
        raise _err("PMS_IMPORT_FILE_TOO_LARGE", "文件超过 10 MB 上限")
    suffix = Path(filename).suffix.lower()
    if suffix not in _ALLOWED_SUFFIXES:
        raise _err(
            "PMS_IMPORT_UNSUPPORTED_FILE",
            "仅支持 .doc / .docx 管道材料规格文档",
        )
    if not data:
        raise _err("PMS_IMPORT_TEMPLATE_INVALID", "上传文件为空")
    if suffix == ".doc":
        doc_bytes = _convert_doc_to_docx(data, filename)
    else:
        doc_bytes = data
    try:
        doc = Document(io.BytesIO(doc_bytes))
    except Exception as exc:  # noqa: BLE001 — python-docx 解析损坏文件抛多种异常
        raise _err("PMS_IMPORT_TEMPLATE_INVALID", f"无法解析 Word 文档：{exc}") from exc
    return _parse_document(doc, Path(filename).name)
