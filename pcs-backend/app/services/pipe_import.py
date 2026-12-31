"""介质代码（XLS/XLSX）与管道编号规格（DOC/DOCX/XLSX）导入。

解析逻辑保持宽松：既接受 PPG 原始样表（标题行 + ITEM/Code/Medium/REMARK，
且 Sheet2 表头列名与实际内容互换），也接受标准模板。
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stream_symbol import ProjectStreamSymbol
from app.services.exceptions import PcsError
from app.services.pipe_code_validator import PipeCodeValidator, Severity
from app.services.stream_symbol_service import StreamSymbolService

MAX_IMPORT_BYTES = 10 * 1024 * 1024

_MEDIUM_SUFFIXES = {".xls", ".xlsx"}
_SPEC_SUFFIXES = {".doc", ".docx", ".xlsx", ".xls", ".txt"}
_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9./()_-]{0,9}$")


def _err(code: str, message: str, status: int = 422) -> PcsError:
    return PcsError(code=code, status=status, message=message)


def _text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _normalize_header(value: Any) -> str:
    return _text(value).lower().replace(" ", "")


def _code_key(value: Any) -> str:
    return re.sub(r"\s+", "", _text(value)).upper()


@dataclass(frozen=True)
class MediumCodeRow:
    code: str
    name: str
    category: str
    row_ref: str


@dataclass(frozen=True)
class ParsedMediumCodes:
    rows: list[MediumCodeRow]
    warnings: list[str] = field(default_factory=list)


def _read_xls_rows(data: bytes) -> list[tuple[str, list[list[Any]]]]:
    import xlrd

    book = xlrd.open_workbook(file_contents=data)
    return [
        (sheet.name, [sheet.row_values(r) for r in range(sheet.nrows)])
        for sheet in book.sheets()
    ]


def _read_xlsx_rows(data: bytes) -> list[tuple[str, list[list[Any]]]]:
    book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        return [
            (sheet.title, [list(row) for row in sheet.iter_rows(values_only=True)])
            for sheet in book.worksheets
        ]
    finally:
        book.close()


def _read_workbook_rows(data: bytes, suffix: str) -> list[tuple[str, list[list[Any]]]]:
    if suffix == ".xls":
        return _read_xls_rows(data)
    return _read_xlsx_rows(data)


def _looks_like_code(value: Any) -> bool:
    text = _code_key(value)
    return bool(text and _CODE_RE.fullmatch(text))


def _category_for_sheet(
    sheet_name: str, pre_header_text: str, sheet_index: int,
) -> str:
    probe = f"{sheet_name} {pre_header_text}".upper()
    if "UTILITY" in probe or "公用" in probe:
        return "UTILITY"
    if "PROCESS" in probe or "工艺" in probe:
        return "PROCESS"
    return "PROCESS" if sheet_index == 0 else "UTILITY"


def parse_medium_codes(data: bytes, filename: str) -> ParsedMediumCodes:
    suffix = Path(filename).suffix.lower()
    if suffix not in _MEDIUM_SUFFIXES:
        raise _err("MEDIUM_CODE_IMPORT_FORMAT", "仅支持 .xls / .xlsx 介质代码表")
    if not data:
        raise _err("MEDIUM_CODE_IMPORT_EMPTY", "文件为空")
    if len(data) > MAX_IMPORT_BYTES:
        raise _err("MEDIUM_CODE_IMPORT_TOO_LARGE", "文件超过 10 MB 限制")
    try:
        sheets = _read_workbook_rows(data, suffix)
    except Exception as exc:  # noqa: BLE001 - 第三方解析异常统一转 422
        raise _err("MEDIUM_CODE_IMPORT_PARSE_FAILED", f"无法读取表格：{exc}") from exc

    parsed: list[MediumCodeRow] = []
    warnings: list[str] = []
    seen_codes: dict[str, str] = {}
    for sheet_index, (sheet_name, rows) in enumerate(sheets):
        if _normalize_header(sheet_name) in {"说明", "instructions", "readme"}:
            continue
        header_idx = -1
        code_col = -1
        name_col = -1
        for idx, row in enumerate(rows[:10]):
            headers = [_normalize_header(c) for c in row]
            code_candidates = [
                i for i, h in enumerate(headers)
                if h in {"code", "代码", "符号", "编号"}
            ]
            name_candidates = [
                i for i, h in enumerate(headers)
                if h in {"medium", "name", "description", "名称", "描述", "介质"}
            ]
            if not code_candidates or not name_candidates:
                continue
            header_idx = idx
            code_col = code_candidates[0]
            name_col = next(
                (i for i in name_candidates if i != code_col), name_candidates[0],
            )
            # 样本 Sheet2 表头 Medium/CODE 实际内容列相反：按内容特征纠正列序
            sample = rows[idx + 1: idx + 16]
            code_hits = sum(1 for r in sample if _looks_like_code(r[code_col] if code_col < len(r) else None))
            name_hits = sum(1 for r in sample if _looks_like_code(r[name_col] if name_col < len(r) else None))
            if name_hits > code_hits and code_col != name_col:
                code_col, name_col = name_col, code_col
            break
        if header_idx < 0:
            continue
        title_text = " ".join(
            _text(cell) for row in rows[:header_idx] for cell in row
        )
        category = _category_for_sheet(sheet_name, title_text, sheet_index)
        for row_offset, row in enumerate(rows[header_idx + 1:], start=header_idx + 2):
            raw_code = row[code_col] if code_col < len(row) else None
            raw_name = row[name_col] if name_col < len(row) else None
            code = _code_key(raw_code)
            name = _text(raw_name)
            if not code and not name:
                continue
            if _normalize_header(raw_code) == "code" or _normalize_header(raw_name) in {
                "medium", "name", "描述",
            }:
                continue
            if not code or not name:
                warnings.append(f"{sheet_name} 第 {row_offset} 行缺少代码或描述，已跳过")
                continue
            if len(code) > 10:
                warnings.append(
                    f"{sheet_name} 第 {row_offset} 行代码 {code} 超过 10 个字符，已跳过"
                )
                continue
            if not _CODE_RE.fullmatch(code):
                warnings.append(
                    f"{sheet_name} 第 {row_offset} 行代码 {code} 含不支持的字符，已跳过"
                )
                continue
            if code in seen_codes:
                warnings.append(
                    f"{sheet_name} 第 {row_offset} 行代码 {code} 重复"
                    f"（首次出现于 {seen_codes[code]}），已跳过"
                )
                continue
            seen_codes[code] = f"{sheet_name} 第 {row_offset} 行"
            parsed.append(
                MediumCodeRow(
                    code=code,
                    name=name,
                    category=category,
                    row_ref=f"{sheet_name}!{row_offset}",
                )
            )
    if not parsed:
        raise _err(
            "MEDIUM_CODE_IMPORT_EMPTY",
            "未识别到介质代码行，请确认表头包含 Code/Medium（或使用标准模板）",
        )
    return ParsedMediumCodes(rows=parsed, warnings=warnings)


async def _plan_medium_codes(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    parsed: ParsedMediumCodes,
) -> tuple[dict[str, ProjectStreamSymbol], list[dict[str, Any]], int, int, int]:
    """对比项目现有符号，生成介质代码导入计划（不落库）。"""
    existing_rows = list(
        (
            await db.execute(
                select(ProjectStreamSymbol).where(
                    ProjectStreamSymbol.project_id == project_id
                )
            )
        ).scalars()
    )
    existing = {row.symbol: row for row in existing_rows}
    created = updated = skipped = 0
    items: list[dict[str, Any]] = []
    for item in parsed.rows:
        current = existing.get(item.code)
        if current is not None:
            if current.name == item.name and (current.category or "") == item.category:
                skipped += 1
                items.append({
                    "code": item.code, "name": item.name,
                    "category": item.category, "action": "SKIPPED",
                    "reason": "已存在且内容相同",
                })
            elif current.status != "DRAFT":
                skipped += 1
                items.append({
                    "code": item.code, "name": item.name,
                    "category": item.category, "action": "SKIPPED",
                    "reason": f"当前状态为 {current.status}，仅草稿可更新",
                })
            else:
                updated += 1
                items.append({
                    "code": item.code, "name": item.name,
                    "category": item.category, "action": "UPDATED",
                    "reason": None,
                })
            continue
        created += 1
        items.append({
            "code": item.code, "name": item.name,
            "category": item.category, "action": "CREATED", "reason": None,
        })
    return existing, items, created, updated, skipped


def _medium_import_result(
    *,
    filename: str,
    created: int,
    updated: int,
    skipped: int,
    items: list[dict[str, Any]],
    warnings: list[str],
) -> dict[str, Any]:
    return {
        "source_filename": filename,
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "items": items,
        "warnings": warnings,
    }


async def preview_medium_codes(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    data: bytes,
    filename: str,
) -> dict[str, Any]:
    """解析并对比介质代码表，只返回预览，不写入数据库。"""
    parsed = parse_medium_codes(data, filename)
    _, items, created, updated, skipped = await _plan_medium_codes(
        db, project_id=project_id, parsed=parsed,
    )
    return _medium_import_result(
        filename=filename,
        created=created,
        updated=updated,
        skipped=skipped,
        items=items,
        warnings=parsed.warnings,
    )


async def import_medium_codes(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    data: bytes,
    filename: str,
    actor: Any,
) -> dict[str, Any]:
    """解析介质代码表并保存为项目草稿（不直接提交校审）。"""
    parsed = parse_medium_codes(data, filename)
    existing, items, created, updated, skipped = await _plan_medium_codes(
        db, project_id=project_id, parsed=parsed,
    )
    action_by_code = {item["code"]: item["action"] for item in items}
    for item in parsed.rows:
        current = existing.get(item.code)
        if current is not None:
            if action_by_code.get(item.code) == "UPDATED":
                current.name = item.name
                current.category = item.category
            continue
        if action_by_code.get(item.code) != "CREATED":
            continue
        row = ProjectStreamSymbol(
            project_id=project_id,
            source_symbol_id=None,
            symbol=item.code,
            name=item.name,
            category=item.category,
            snapshot_json=None,
            override_json={},
            status="DRAFT",
            is_active=True,
            created_by=getattr(actor, "user_id", None),
        )
        db.add(row)
        existing[item.code] = row
    await db.commit()
    return _medium_import_result(
        filename=filename,
        created=created,
        updated=updated,
        skipped=skipped,
        items=items,
        warnings=parsed.warnings,
    )


# ---------- 管道编号规格 ----------

_LINE_NUMBERING_SEGMENTS: list[dict[str, Any]] = [
    {
        "key": "pipe_size", "type": "free_text", "position": 1, "length": 2,
        "regex": r"[0-9]{1,2}",
    },
    {
        "key": "medium", "type": "stream_symbol", "position": 2, "length": 5,
    },
    {
        "key": "material", "type": "free_text", "position": 3, "length": 3,
    },
    {
        "key": "unit_class", "type": "enum", "position": 4, "length": 1,
        "values": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
        "required": True,
    },
    {
        "key": "unit_serial", "type": "free_text", "position": 5, "length": 2,
        "regex": r"[0-9]{1,2}",
    },
    {
        "key": "pipe_serial", "type": "auto_increment", "position": 6,
        "length": 3,
    },
    {
        "key": "tracing", "type": "enum", "position": 7, "length": 1,
        "values": ["H", "P", "E", "C", "S", "W"], "required": True,
    },
]


@dataclass(frozen=True)
class ParsedPipeFormat:
    format_definition: dict[str, Any]
    warnings: list[str] = field(default_factory=list)


def _extract_doc_text(data: bytes, suffix: str) -> str:
    if suffix == ".txt":
        for encoding in ("utf-8", "gb18030", "latin1"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        return data.decode("utf-8", errors="ignore")
    if suffix == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    if suffix == ".doc":
        antiword = shutil.which("antiword")
        if antiword:
            proc = subprocess.run(
                [antiword, "-"],
                input=data,
                capture_output=True,
                timeout=60,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.decode("utf-8", errors="ignore")
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            raise _err(
                "PIPE_CODE_IMPORT_CONVERTER",
                "读取 .doc 需要本机安装 antiword 或 LibreOffice，请改存 .docx 或使用标准模板",
            )
        with tempfile.TemporaryDirectory(prefix="pipe_spec_") as tmp:
            in_path = Path(tmp) / "input.doc"
            in_path.write_bytes(data)
            try:
                subprocess.run(
                    [
                        soffice, "--headless", "--convert-to", "docx",
                        "--outdir", tmp, str(in_path),
                    ],
                    check=True, capture_output=True, timeout=300,
                )
            except (subprocess.SubprocessError, OSError) as exc:
                raise _err("PIPE_CODE_IMPORT_PARSE_FAILED", f"无法转换 .doc：{exc}") from exc
            out = Path(tmp) / "input.docx"
            if not out.exists():
                raise _err("PIPE_CODE_IMPORT_PARSE_FAILED", "无法转换 .doc 为 .docx")
            return _extract_doc_text(out.read_bytes(), ".docx")
    return ""


def _split_values(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(v).strip() for v in raw if str(v).strip()]
    text = _text(raw)
    if not text:
        return []
    return [v.strip() for v in re.split(r"[,;|/、\n]+", text) if v.strip()]


_VALID_TYPES = {
    "stream_symbol", "auto_increment", "enum", "free_text", "constant", "delimiter",
}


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
        if seg_type not in _VALID_TYPES:
            raise _err(
                "PIPE_CODE_IMPORT_INVALID",
                f"第 {offset} 段类型 {seg_type!r} 不受支持",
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
        }
        if seg_type == "enum":
            seg["values"] = _split_values(cell("values"))
            seg["required"] = True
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
    separator = "-"
    # 若模板带有独立 delimiter 段，避免与全局分隔符重复
    if any(s["type"] == "delimiter" for s in segments):
        separator = ""
    return {"separator": separator, "segments": segments}


def _parse_doc_spec(text: str) -> ParsedPipeFormat:
    lowered = text.lower()
    if not (
        "piping numbering" in lowered
        or ("pipe size" in lowered and "medium" in lowered and "pipe serial" in lowered)
    ):
        raise _err(
            "PIPE_CODE_IMPORT_PARSE_FAILED",
            "未识别到管道编号规格（需包含 Piping Numbering / Pipe size / medium 等章节）",
        )
    segment_defs = [dict(seg) for seg in _LINE_NUMBERING_SEGMENTS]
    warnings: list[str] = []
    example = re.search(
        r"\d{1,2}\s*[”\"'-]+\s*[A-Za-z/]{1,5}\s*[-–—].*\d{3}.*[A-Za-z]",
        text,
    )
    if example:
        warnings.append(f"已识别示例编号：{_text(example.group(0))}")
    warnings.append("已按参考规格生成 7 段管道编号格式，可在设计器中继续调整")
    return ParsedPipeFormat(
        format_definition={"separator": "-", "segments": segment_defs},
        warnings=warnings,
    )


def parse_pipe_format(
    data: bytes,
    filename: str,
    *,
    symbol_key: str | None,
) -> ParsedPipeFormat:
    suffix = Path(filename).suffix.lower()
    if suffix not in _SPEC_SUFFIXES:
        raise _err(
            "PIPE_CODE_IMPORT_FORMAT",
            "仅支持 .doc / .docx / .xlsx / .xls / .txt 管道编号规格文件",
        )
    if not data:
        raise _err("PIPE_CODE_IMPORT_EMPTY", "文件为空")
    if len(data) > MAX_IMPORT_BYTES:
        raise _err("PIPE_CODE_IMPORT_TOO_LARGE", "文件超过 10 MB 限制")
    warnings: list[str] = []
    if suffix in {".xlsx", ".xls"}:
        try:
            sheets = _read_workbook_rows(data, suffix)
        except Exception as exc:  # noqa: BLE001
            raise _err("PIPE_CODE_IMPORT_PARSE_FAILED", f"无法读取表格：{exc}") from exc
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
            raise _err("PIPE_CODE_IMPORT_PARSE_FAILED", "未能从文件中提取文本")
        parsed = _parse_doc_spec(text)
        fmt = parsed.format_definition
        warnings.extend(parsed.warnings)

    # stream_symbol 段 key 必须是项目有效符号 key；生成器仍以输入的
    # input_segments["stream_symbol"] 取值，所以这里只对齐校验键。
    # 项目还没有有效介质代码时保留解析出的占位 key（如 medium），不阻断导入。
    for seg in fmt["segments"]:
        if seg.get("type") == "stream_symbol":
            if symbol_key and seg.get("key") != symbol_key:
                seg["key"] = symbol_key
            seg["length"] = max(int(seg.get("length") or 1), 4)
    return ParsedPipeFormat(format_definition=fmt, warnings=warnings)


async def _project_symbol_key(db: AsyncSession, project_id: uuid.UUID) -> str | None:
    symbols = await StreamSymbolService.list_project(
        db, project_id=project_id, include_company=True,
    )
    active = [s["symbol"] for s in symbols if s.get("is_active", True)]
    return active[0] if active else None


async def import_pipe_code_config(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    data: bytes,
    filename: str,
    config_name: str | None,
    actor: Any,
) -> dict[str, Any]:
    from app.services.pipe_code_template_service import PipeCodeTemplateService

    symbol_key = await _project_symbol_key(db, project_id)
    parsed = parse_pipe_format(data, filename, symbol_key=symbol_key)
    name = (config_name or "").strip() or "LINE_NUMBERING"
    symbol_keys = await _active_symbol_keys(db, project_id)
    issues = PipeCodeValidator.validate_format_definition(
        parsed.format_definition,
        project_symbol_keys=symbol_keys or None,
    )
    errors = [i.message for i in issues if i.severity == Severity.ERROR]
    if errors:
        raise _err("PIPE_CODE_IMPORT_INVALID", "；".join(errors))
    warnings = list(parsed.warnings)
    if not symbol_keys:
        warnings.append(
            "项目内尚无有效介质代码，stream_symbol 段保留占位 key；"
            "导入介质代码后请在设计器中将该段 key 对齐介质符号"
        )
    warnings.extend(i.message for i in issues if i.severity == Severity.WARN)
    cfg = await PipeCodeTemplateService.create_project_config(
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
        "warnings": warnings,
    }


async def _active_symbol_keys(db: AsyncSession, project_id: uuid.UUID) -> set[str]:
    items = await StreamSymbolService.list_project(
        db, project_id=project_id, include_company=True,
    )
    return {it["symbol"] for it in items if it.get("is_active", True)}


async def _company_symbol_keys(db: AsyncSession) -> set[str]:
    items = await StreamSymbolService.list_company(db)
    return {it.symbol for it in items if it.is_active}


async def import_pipe_code_template(
    db: AsyncSession,
    *,
    data: bytes,
    filename: str,
    template_name: str | None,
    actor: Any,
) -> dict[str, Any]:
    """解析管道编号规格，创建公司级 DRAFT 模板。"""
    from app.services.pipe_code_template_service import PipeCodeTemplateService

    symbol_keys = await _company_symbol_keys(db)
    symbol_key = sorted(symbol_keys)[0] if symbol_keys else None
    parsed = parse_pipe_format(data, filename, symbol_key=symbol_key)
    issues = PipeCodeValidator.validate_format_definition(
        parsed.format_definition,
        project_symbol_keys=symbol_keys or None,
    )
    errors = [i.message for i in issues if i.severity == Severity.ERROR]
    if errors:
        raise _err("PIPE_CODE_TEMPLATE_IMPORT_INVALID", "；".join(errors))
    warnings = list(parsed.warnings)
    if not symbol_keys:
        warnings.append(
            "公司内尚无有效介质代码，stream_symbol 段保留占位 key；"
            "导入介质代码后请在设计器中将该段 key 对齐介质符号"
        )
    warnings.extend(i.message for i in issues if i.severity == Severity.WARN)
    name = (template_name or "").strip() or "LINE_NUMBERING"
    tpl = await PipeCodeTemplateService.create_company(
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
        "warnings": warnings,
    }


# ---------- 标准模板 ----------


def build_medium_code_template() -> bytes:
    wb = Workbook()
    process = wb.active
    process.title = "PROCESS"
    process.append(["Code", "Medium", "Remark"])
    utility = wb.create_sheet("UTILITY")
    utility.append(["Code", "Medium", "Remark"])
    notes = wb.create_sheet("说明")
    notes.append(["字段", "说明"])
    notes.append(["Code", "介质代码（1~10 个字符，支持大写字母、数字及 . / ( ) _ -），项目内唯一"])
    notes.append(["Medium", "介质名称/描述"])
    notes.append(["Remark", "备注（可选）"])
    notes.append(["工作表", "PROCESS = 工艺介质；UTILITY = 公用工程及其他"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_line_numbering_template() -> bytes:
    wb = Workbook()
    sheet = wb.active
    sheet.title = "LINE_NUMBERING"
    sheet.append([
        "Position", "Key", "Type", "Length", "Values", "Value",
        "Separator", "Regex", "Description", "Example",
    ])
    descriptions = {
        "pipe_size": ("管道尺寸（1~2 位数字）", "2"),
        "medium": ("介质代码（流股符号）", "PP"),
        "material": ("管道材料等级", "PL2"),
        "unit_class": ("单元分类（0~9）", "1"),
        "unit_serial": ("单元序号", "1"),
        "pipe_serial": ("管道序号（3 位自增）", "102"),
        "tracing": ("保温/防护/伴热代码（H/P/E/C/S/W）", "H"),
    }
    for seg in _LINE_NUMBERING_SEGMENTS:
        desc, example = descriptions[seg["key"]]
        sheet.append([
            seg["position"], seg["key"], seg["type"], seg.get("length", 1),
            ",".join(seg.get("values", [])), seg.get("value", ""),
            "", seg.get("regex", ""), desc, example,
        ])
    notes = wb.create_sheet("说明")
    notes.append(["字段", "说明"])
    notes.append(["Key", "段 key，段内唯一；stream_symbol 段可使用 medium，导入时会自动对齐项目介质符号"])
    notes.append(["Type", "stream_symbol / auto_increment / enum / free_text / constant / delimiter"])
    notes.append(["Length", "段长度（正整数）"])
    notes.append(["Values", "枚举值，逗号分隔"])
    notes.append(["separator", "模板统一使用 - 作为段间分隔符；如用 delimiter 段则自动关闭默认分隔符"])
    notes.append(["导入", "本模板可直接导入；也可导入 PPG 原始 .doc 规格文件"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
