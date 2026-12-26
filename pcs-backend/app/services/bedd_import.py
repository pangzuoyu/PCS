"""BEDD / Basis of Design 多格式导入解析。

支持 `.xlsx` / `.docx` / `.pdf`（文本层；扫描件回退本机 PaddleOCR）。
解析只产出「建议文档 + 变化提取 + 告警 + 原文」，不写数据库。
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.schemas.bedd import BeddDocument
from app.services.bedd_import_rules import (
    IGNORED_NUMERIC_PATTERNS,
    NUMERIC_RULES,
    SECTION_RULES,
    SPECIAL_RULES,
    TEXT_RULES,
    extract_text_rest,
    field_kind,
    normalize_label,
    normalize_text,
    parse_numeric_rest,
    validate_rule_targets,
)
from app.services.exceptions import PcsError

MAX_IMPORT_BYTES = 20 * 1024 * 1024
MAX_TEXT_FIELD_CHARS = 20_000
MAX_SOURCE_LINES = 8000
MAX_UNMAPPED_LINES = 1000
MAX_OCR_PAGES = 30
_SUPPORTED_FORMATS = {".xlsx": "xlsx", ".docx": "docx", ".pdf": "pdf"}
_HEADING_PREFIX_RE = re.compile(r"^\d+(?:\.\d+)*[\s、.]+[\u4e00-\u9fffA-Za-z]")
_INTERFACE_HEADING_RE = re.compile(
    r"界区条件|battery\s+limit|interface\s+(?:condition|point)", re.I
)
_DESIGN_LIFE_HEADING_RE = re.compile(r"^(?:设计寿命|design\s+life)$", re.I)
_DESIGN_LIFE_LINE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?|a\b|年)", re.I)
_DRY_BULB_HUMIDITY_RE = re.compile(
    r"dry[\s-]*bulb(?:\s+temperature)?[^0-9+-]*([-+]?\d+(?:\.\d+)?)\s*(?:°\s*|[oO]\s*)?C[^0-9]*([-+]?\d+(?:\.\d+)?)\s*%([^)]*)",
    re.I,
)
_DRY_BULB_HUMIDITY_CN_RE = re.compile(
    r"干球温度[^0-9+-]*([-+]?\d+(?:\.\d+)?)\s*(?:°\s*|[oO]\s*)?(?:C|℃)[^0-9]*([-+]?\d+(?:\.\d+)?)\s*%([^）)]*)"
)
_PREVAILING_WIND_RE = re.compile(
    r"annual\s+prevailing\s+wind\s+direction\s+and\s+frequency\s*[:：]\s*"
    r"([A-Za-z][A-Za-z\-/]*)\s*[;；,，]\s*(\d+(?:\.\d+)?)\s*%",
    re.I,
)
# 纯数值小节标题：清空父级文本目标，避免整段气象/地震文本污染上一个章节字段
_SECTION_RESET_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\s*)?"
    r"(?:temperature|humidity|barometric\s+pressure|evaporation|snowfall|"
    r"thunderstorm|fog|sunshine(?:\s+duration)?|frost|seismic|地震)$",
    re.I,
)
_UNMATCHED_ONLY_FIELDS = {
    ("meteorology", "rainfall_formula"),
    ("meteorology", "wind_notes"),
}
_UTILITY_CATEGORY: dict[str, str] = {
    "steam": "STEAM",
    "condensate": "CONDENSATE",
    "water": "WATER",
    "raw_water": "WATER",
    "process_water": "WATER",
    "cooling_water": "WATER",
    "potable_water": "WATER",
    "fire_water": "WATER",
    "demineralized_water": "WATER",
    "deaerated_water": "WATER",
    "air": "AIR",
    "instrument_air": "AIR",
    "nitrogen": "NITROGEN",
    "fuel_gas": "FUEL_GAS",
    "natural_gas": "NATURAL_GAS",
    "fuel_oil": "FUEL_OIL",
    "hydrogen": "HYDROGEN",
    "caustic": "CAUSTIC",
    "mdea": "MDEA",
    "heat_transfer_oil": "HOT_OIL",
    "chemicals": "OTHER",
    "process_fluids": "OTHER",
}
_VAPOR_UTILITY_CATEGORIES = {
    "STEAM", "AIR", "NITROGEN", "FUEL_GAS", "NATURAL_GAS", "HYDROGEN",
}
_QUALITY_KEYWORD_RE = re.compile(
    r"quality|品质|水质|指标|\bpH\b|conductivity|电导|\bSiO2\b|\bNH3\b|"
    r"silica|\biron\b|\bcopper\b|\bsodium\b|\bpotassium\b|\bammonia\b|"
    r"turbidity|\bTDS\b|\bTOC\b|\bCOD\w*\b|\bBOD\b|\bNTU\b|"
    r"hardness|astm|\bppm\b|\bppb\b|mg/l\b|µs|\buS\b|\bmg/L\b|"
    r"氯化物|氯离子|硅|铁|铜|钠|钾|铵|氨氮|硬度|浊度|悬浮物|固含量",
    re.I,
)


@dataclass
class BeddImportResult:
    proposed_document: dict[str, Any]
    warnings: list[dict[str, str]]
    source_extract: dict[str, Any]
    format: str


@dataclass
class _ExtractionState:
    filename: str
    fmt: str
    document: dict[str, dict[str, Any]] = field(default_factory=dict)
    warnings: list[dict[str, str]] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)
    current_target: tuple[str, str] | None = None
    current_section: str = ""
    interface_mode: bool = False
    design_life_mode: bool = False
    design_life_values: list[float] = field(default_factory=list)
    _warn_keys: set[tuple[str, str]] = field(default_factory=set)
    _text_sizes: dict[tuple[str, str], int] = field(default_factory=dict)
    _utility_heading: str = ""
    _utility_target: tuple[str, str] | None = None
    _utility_lines: list[str] = field(default_factory=list)

    # ---- bookkeeping ------------------------------------------------------
    def warn(self, label: str, message: str) -> None:
        key = (label, message)
        if key in self._warn_keys:
            return
        self._warn_keys.add(key)
        if len(self.warnings) < 200:
            self.warnings.append({"label": label[:200], "message": message})

    def record_line(self, line: str) -> None:
        if len(self.lines) < MAX_SOURCE_LINES:
            self.lines.append(line[:2000])

    def _set(self, group: str, field_name: str, value: Any) -> None:
        self.document.setdefault(group, {})[field_name] = value

    def set_numeric(self, group: str, field_name: str, value: float) -> None:
        if field_kind(group, field_name) != "number":
            # 规则表与 schema 漂移时不要静默写错类型
            self.warn(field_name, "字段类型不是数字，已跳过")
            return
        self._set(group, field_name, value)

    def set_text(self, group: str, field_name: str, value: str) -> None:
        value = normalize_text(value)
        if not value:
            return
        if field_kind(group, field_name) != "text":
            self.warn(field_name, "字段类型不是文本，已跳过")
            return
        self._set(group, field_name, value[:MAX_TEXT_FIELD_CHARS])

    def append_text(self, group: str, field_name: str, line: str) -> None:
        line = normalize_text(line)
        if not line:
            return
        if field_kind(group, field_name) != "text":
            return
        current = self.document.get(group, {}).get(field_name) or ""
        if current == line or current.endswith("\n" + line):
            return
        size = self._text_sizes.get((group, field_name), len(current))
        if size + len(line) + 1 > MAX_TEXT_FIELD_CHARS:
            self.warn(field_name, "文本过长，超出部分已截断")
            return
        new_value = f"{current}\n{line}" if current else line
        self._set(group, field_name, new_value)
        self._text_sizes[(group, field_name)] = len(new_value)

    # ---- structured utility sections -------------------------------------
    def _finalize_utility_section(self) -> None:
        if self._utility_target is None:
            self._utility_heading = ""
            self._utility_lines = []
            return
        group, field_name = self._utility_target
        heading = self._utility_heading
        lines = [line for line in self._utility_lines if line]
        self._utility_target = None
        self._utility_heading = ""
        self._utility_lines = []
        if group != "utilities" or not lines:
            return
        if field_name == "electrical":
            current = list(self.document.get("utilities", {}).get("electrical_specs") or [])
            existing = {s.get("key") for s in current}
            specs = _parse_electrical_specs(heading, lines, existing)
            if specs:
                for spec in specs:
                    if spec["key"] in existing:
                        continue
                    current.append(spec)
                self._set("utilities", "electrical_specs", current)
            return
        category = _UTILITY_CATEGORY.get(field_name)
        if category is None:
            return
        current = list(self.document.get("utilities", {}).get("utility_streams") or [])
        existing = {s.get("key") for s in current}
        base_key = field_name if field_name != "heat_transfer_oil" else "hot_oil"
        condition_rows = _parse_condition_rows(lines)

        def next_key() -> str:
            index = 1
            candidate = base_key
            while candidate in existing:
                index += 1
                candidate = f"{base_key}_{index}"
            existing.add(candidate)
            return candidate

        if len(condition_rows) > 1:
            for row in condition_rows:
                spec = _parse_utility_stream(
                    heading, field_name, category, next_key(), lines, row=row
                )
                current.append(spec)
        else:
            spec = _parse_utility_stream(
                heading,
                field_name,
                category,
                next_key(),
                lines,
                row=condition_rows[0] if condition_rows else None,
            )
            current.append(spec)
        self._set("utilities", "utility_streams", current)

    # ---- section state ----------------------------------------------------
    def _finalize_design_life(self) -> None:
        if not self.design_life_mode:
            return
        self.design_life_mode = False
        if self.design_life_values:
            value = max(self.design_life_values)
            self.set_numeric("design_criteria", "design_life", value)
            self.warn("design_life", f"设计寿命按章节内最大值取 {value:g} 年")
        self.design_life_values = []

    def start_heading(
        self, text: str, *, level: int = 1, clear_if_unmapped: bool = False
    ) -> bool:
        """更新当前章节。返回该 heading 是否识别为 BEDD 章节。"""
        heading = normalize_text(text)
        if not heading:
            return False
        self.record_line(heading)
        if heading not in self.sections:
            self.sections.append(heading[:200])
        self._finalize_utility_section()
        self._finalize_design_life()
        self.current_section = heading
        label = normalize_label(heading)

        if _DESIGN_LIFE_HEADING_RE.match(label):
            self.current_target = None
            self.interface_mode = False
            self.design_life_mode = True
            return True
        if _INTERFACE_HEADING_RE.search(label):
            self.current_target = None
            self.interface_mode = True
            return True

        # 专业设计准则（Discipline Design Criteria）的二级子标题不切换字段
        if (
            self.current_target == ("design_criteria", "discipline_criteria")
            and level >= 2
        ):
            self.append_text("design_criteria", "discipline_criteria", heading)
            return True

        if _SECTION_RESET_RE.match(label):
            self.current_target = None
            self.interface_mode = False
            return True

        for pattern, group, field_name in SECTION_RULES:
            if re.search(pattern, label, re.I):
                self.current_target = (group, field_name)
                self.interface_mode = False
                if group == "utilities" and field_name != "general_notes":
                    self._utility_heading = heading
                    self._utility_target = (group, field_name)
                    self._utility_lines = []
                elif group == "hydrology_geology" and field_name == "tidal":
                    datum = re.search(
                        r"\(([^)]*(?:elevation|datum|高程|基准)[^)]*)\)",
                        heading,
                        re.I,
                    )
                    if datum:
                        self.set_text("hydrology_geology", "tidal_datum", datum.group(1))
                return True

        if clear_if_unmapped or level <= 1:
            self.current_target = None
            self.interface_mode = False
            return False
        # 二级未知子标题：保留父章节目标，并把子标题收进文本
        if self.current_target:
            group, field_name = self.current_target
            self.append_text(group, field_name, heading)
        return False

    # ---- line processing --------------------------------------------------
    def _route_interface(self, line: str) -> None:
        if re.search(r"出口|出界区|界区外|至|去往|outlet|\bto\b|\bout\b", line, re.I):
            self.append_text("interface_conditions", "outlet", line)
        elif re.search(r"入口|进界区|来自|界区内|自|\binlet\b|\bfrom\b|\bin\b", line, re.I):
            self.append_text("interface_conditions", "inlet", line)
        else:
            self.append_text("interface_conditions", "inlet", line)

    def process_line(self, raw_line: str) -> None:
        line = normalize_text(raw_line)
        if not line:
            return
        self.record_line(line)

        if self.design_life_mode:
            self.append_text("design_criteria", "design_life_detail", line)
            for match in _DESIGN_LIFE_LINE_RE.finditer(line):
                try:
                    self.design_life_values.append(float(match.group(1)))
                except ValueError:
                    pass

        if self._utility_target is not None:
            self._utility_lines.append(line)

        matched_rule = False
        # 干球温度设计湿度成对出现（如 "Humidity of dry bulb temperature 28.6°C 80.5% (July)"）
        dry_match = _DRY_BULB_HUMIDITY_RE.search(line) or _DRY_BULB_HUMIDITY_CN_RE.search(line)
        if dry_match:
            matched_rule = True
            temp_value = float(dry_match.group(1))
            humidity_value = float(dry_match.group(2))
            month_hint = (dry_match.group(3) or "").lower()
            is_winter = bool(
                re.search(r"jan|feb|dec|winter|冬季|12月|1月|2月", month_hint)
            )
            suffix = "winter" if is_winter else "summer"
            self.set_numeric(
                "meteorology",
                f"dry_bulb_temp_{suffix}",
                round(temp_value, 6) if self.filename else temp_value,
            )
            self.set_numeric("meteorology", f"humidity_design_{suffix}", humidity_value)

        snow_depth_note = re.search(
            r"maximum\s+snowfall\s+depth\s*\(([^)]*)\)", line, re.I
        )
        if snow_depth_note:
            self.set_text(
                "meteorology", "snow_depth_note", snow_depth_note.group(1)
            )

        prevailing = _PREVAILING_WIND_RE.search(line)
        if prevailing:
            matched_rule = True
            self.set_text("meteorology", "wind_direction", prevailing.group(1))
            self.set_numeric(
                "meteorology", "wind_frequency", float(prevailing.group(2))
            )

        # 段落式特殊规则（如 "seismic fortification ... 7 degree"）
        for pattern, group, field_name, kind, unit in SPECIAL_RULES:
            match = re.search(pattern, line, re.I)
            if not match:
                continue
            matched_rule = True
            raw_value = normalize_text(
                match.group(1) if match.groups() else match.group(0)
            )
            if kind == "number":
                try:
                    num = float(raw_value)
                except ValueError:
                    continue
                from app.services.bedd_import_rules import convert_value
                converted, warning = convert_value(group, field_name, num, unit)
                if warning:
                    self.warn(field_name, warning)
                if converted is not None:
                    self.set_numeric(group, field_name, converted)
            else:
                if field_name == "group":
                    group_map = {
                        "first": "第一组",
                        "second": "第二组",
                        "third": "第三组",
                    }
                    raw_value = group_map.get(raw_value.lower(), raw_value)
                elif field_name == "intensity":
                    raw_value = f"{raw_value} 度"
                self.set_text(group, field_name, raw_value)

        ignored = any(re.search(pattern, line, re.I) for pattern in IGNORED_NUMERIC_PATTERNS)
        if not matched_rule and not ignored:
            for pattern, group, field_name in NUMERIC_RULES:
                match = re.search(pattern, line, re.I)
                if not match:
                    continue
                matched_rule = True
                rest = line[match.end():]
                label = normalize_text(match.group(0))
                value, warning = parse_numeric_rest(group, field_name, rest)
                if warning:
                    self.warn(label, warning)
                if value is not None:
                    self.set_numeric(group, field_name, value)
                break

        if not matched_rule:
            for pattern, group, field_name in TEXT_RULES:
                match = re.search(pattern, line, re.I)
                if not match:
                    continue
                matched_rule = True
                value = extract_text_rest(line[match.end():])
                if value:
                    self.set_text(group, field_name, value)
                break

        if self.interface_mode:
            self._route_interface(line)
        elif self.current_target:
            group, field_name = self.current_target
            if not (matched_rule and (group, field_name) in _UNMATCHED_ONLY_FIELDS):
                self.append_text(group, field_name, line)
        elif not matched_rule:
            if len(self.unmapped) < MAX_UNMAPPED_LINES:
                self.unmapped.append(line[:1000])

    def result(self) -> BeddImportResult:
        self._finalize_utility_section()
        self._finalize_design_life()
        try:
            model = BeddDocument.model_validate(self.document)
        except ValidationError as exc:
            raise PcsError(
                code="BEDD_IMPORT_PARSE_FAILED",
                status=422,
                message="解析结果不符合 BEDD 文档结构",
                details={"errors": exc.errors()[:10]},
            ) from exc
        proposed = model.model_dump(exclude_none=True)
        source_extract = {
            "filename": self.filename,
            "format": self.fmt,
            "sections": self.sections,
            "lines": self.lines,
            "unmapped": self.unmapped,
            "mapped_fields": [
                f"{group}.{field_name}"
                for group, values in self.document.items()
                for field_name in values
            ],
        }
        return BeddImportResult(
            proposed_document=proposed,
            warnings=self.warnings,
            source_extract=source_extract,
            format=self.fmt,
        )


# ---------------------------------------------------------------------------
# Structured utility / electrical section parsing
# ---------------------------------------------------------------------------


def _clean_heading_name(heading: str) -> str:
    text = normalize_text(heading)
    text = re.sub(
        r"^\d+(?:\.\d+)*\.?\s+(?!(?:barg|bar|mpag|mpa|kpag|kpa|psig|°c|℃)\b)",
        "",
        text,
        flags=re.I,
    )
    text = re.sub(r"\s*\(?note\s*\d+\)?.*$", "", text, flags=re.I).strip(" :：-(")
    return text[:120] or "公用工程"


def _press_to_mpag(value: float, unit: str) -> float:
    u = unit.lower().replace(" ", "")
    if u in {"barg", "bar"}:
        return round(value / 10.0, 6)
    if u in {"mpag", "mpa"}:
        return round(value, 6)
    if u in {"kpag", "kpa"}:
        return round(value / 1000.0, 6)
    if u in {"psig", "psi"}:
        return round(value * 0.00689476, 6)
    return round(value / 10.0, 6)


def _extract_press_mpag(text: str) -> float | None:
    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:\|\s*)?(barg|bar|MPaG|MPa|kPaG|kPa|psig|psi)\b",
        text,
        re.I,
    )
    if not match:
        return None
    return _press_to_mpag(float(match.group(1)), match.group(2))


def _first_number(cell: str) -> float | None:
    cleaned = re.sub(r"\([^)]*\)|（[^）]*）", " ", cell)
    match = re.search(r"(\d+(?:\.\d+)?)", cleaned.replace(",", ""))
    return float(match.group(1)) if match else None


def _cell_press_mpag(cell: str, default_unit: str) -> float | None:
    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(barg|bar|MPaG|MPa|kPaG|kPa|psig|psi)\b",
        cell,
        re.I,
    )
    if match:
        return _press_to_mpag(float(match.group(1)), match.group(2))
    value = _first_number(cell)
    return _press_to_mpag(value, default_unit) if value is not None else None


def _parse_condition_rows(lines: list[str]) -> list[dict[str, Any]]:
    """解析公用工程条件表的每一行（按等级/用水点拆分）。"""
    all_rows: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        low = line.lower()
        if not (
            ("p norm" in low and "t norm" in low)
            or ("正常压力" in line and "正常温度" in line)
        ):
            continue
        header_cells = [c.strip().lower() for c in line.split("|")]

        def col(*names: str, _cells: list[str] = header_cells) -> int | None:
            for i, cell in enumerate(_cells):
                if any(name in cell for name in names):
                    return i
            return None

        p_col = col("p norm", "p normal", "正常压力", "操作压力")
        t_col = col("t norm", "t normal", "正常温度", "操作温度")
        pd_col = col("p design", "设计压力")
        td_col = col("t design", "设计温度")
        if p_col is None or t_col is None:
            continue
        p_unit = "barg"
        max_col = max(i for i in (p_col, t_col, pd_col, td_col) if i is not None)
        min_cells = max(max_col + 1, len(header_cells))
        j = idx + 1
        while j < len(lines):
            row = lines[j]
            j += 1
            cells = [c.strip() for c in row.split("|")]
            if not cells:
                continue
            joined = row.lower()
            first_cell = cells[0].lower()
            if "p norm" in joined and "t norm" in joined:
                break
            if first_cell == "service" and (
                "barg" in joined or "mpag" in joined or "kpa" in joined
                or "°c" in joined or "℃" in joined
            ):
                for cell in cells:
                    cell_low = cell.lower()
                    if any(u in cell_low for u in ("barg", "mpag", "kpag", "kpa", "mpa", "bar")):
                        units = ("barg", "mpag", "kpag", "kpa", "mpa", "bar")
                        p_unit = next((u for u in units if u in cell_low), p_unit)
                continue
            if first_cell == "service" or first_cell.startswith(("note", "备注", "说明")):
                break
            if len(cells) < min_cells - 2:
                break
            delta = max(0, min_cells - len(cells))
            if delta:
                # 合并单元格（如 "On Hold" 横跨 P Norm/T Norm）：右侧列整体左移
                merged_op = cells[p_col] if p_col < len(cells) else ""
                p_val = _cell_press_mpag(merged_op, p_unit)
                t_val = None
                pd_idx = pd_col - delta if pd_col is not None else None
                td_idx = td_col - delta if td_col is not None else None
                pd_val = (
                    _cell_press_mpag(cells[pd_idx], p_unit)
                    if pd_idx is not None and 0 <= pd_idx < len(cells)
                    else None
                )
                td_val = (
                    _first_number(cells[td_idx])
                    if td_idx is not None and 0 <= td_idx < len(cells)
                    else None
                )
            else:
                p_val = _cell_press_mpag(cells[p_col], p_unit)
                t_val = _first_number(cells[t_col])
                pd_val = (
                    _cell_press_mpag(cells[pd_col], p_unit)
                    if pd_col is not None and pd_col < len(cells)
                    else None
                )
                td_val = (
                    _first_number(cells[td_col])
                    if td_col is not None and td_col < len(cells)
                    else None
                )
            if p_val is None and t_val is None and pd_val is None and td_val is None:
                break
            service = cells[0].strip(" -")
            row_data: dict[str, Any] = {"service": service}
            if p_val is not None:
                row_data["press"] = p_val
            if t_val is not None:
                row_data["temp"] = round(t_val, 6)
            if pd_val is not None:
                row_data["press_design"] = pd_val
            if td_val is not None:
                row_data["temp_design"] = round(td_val, 6)
            all_rows.append(row_data)
    return all_rows


def _extract_temp_c(text: str) -> float | None:
    match = re.search(
        r"([-+]?\d+(?:\.\d+)?)\s*(?:\|\s*)?(?:°\s*C|[oO]\s*C|℃|degC)\b",
        text,
        re.I,
    )
    if not match:
        match = re.search(r"([-+]?\d+(?:\.\d+)?)\s*(?:°\s*C|[oO]\s*C|℃)", text)
    return round(float(match.group(1)), 6) if match else None


def _extract_flow_mass_kg_h(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\|\s*)?(t/h|kg/h|tph|kg/hr)\b", text, re.I)
    if not match:
        return None
    value = float(match.group(1))
    return round(value * 1000.0 if match.group(2).lower() in {"t/h", "tph"} else value, 6)


def _extract_std_flow(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\|\s*)?(Nm3/h|Nm³/h|Nm3/hr|NCMH)\b", text, re.I)
    return round(float(match.group(1)), 6) if match else None


def _extract_vol_flow(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\|\s*)?(m3/h|m³/h|m3/hr)\b", text, re.I)
    return round(float(match.group(1)), 6) if match else None


def _extract_labelled_value(text: str, labels: str) -> float | None:
    match = re.search(rf"(?:{labels})[^0-9+-]*(\d+(?:\.\d+)?)", text, re.I)
    return round(float(match.group(1)), 6) if match else None


def _parse_utility_stream(
    heading: str,
    field_name: str,
    category: str,
    key: str,
    lines: list[str],
    row: dict[str, Any] | None = None,
) -> dict[str, Any]:
    joined = "\n".join(lines)
    phase = "VAPOR" if category in _VAPOR_UTILITY_CATEGORIES else "LIQUID"
    design_lines = [ln for ln in lines if re.search(r"design|设计|rating|额定", ln, re.I)]
    op_lines = [ln for ln in lines if ln not in design_lines] or lines
    design_text = " ".join(design_lines)
    op_text = " ".join(op_lines)
    has_row = row is not None
    row = row or {}
    press = row.get("press")
    temp = row.get("temp")
    if not has_row:
        if press is None:
            press = _extract_press_mpag(op_text)
        if temp is None:
            temp = _extract_temp_c(op_text)
        if press is None and design_lines:
            press = _extract_press_mpag(joined)
        if temp is None and design_lines:
            temp = _extract_temp_c(joined)
    press_design = row.get("press_design")
    temp_design = row.get("temp_design")
    if press_design is None and design_text:
        press_design = _extract_press_mpag(design_text)
    if temp_design is None and design_text:
        temp_design = _extract_temp_c(design_text)
    extra_specs: dict[str, float] = {}
    for label, extra_key, conv in (
        (
            r"P\s*min\s*[=:]?\s*(\d+(?:\.\d+)?)\s*(barg|bar|MPaG|MPa|kPaG|kPa)",
            "press_min_mpag",
            True,
        ),
        (
            r"P\s*max\s*[=:]?\s*(\d+(?:\.\d+)?)\s*(barg|bar|MPaG|MPa|kPaG|kPa)",
            "press_max_mpag",
            True,
        ),
        (r"T\s*min\s*[=:]?\s*(-?\d+(?:\.\d+)?)", "temp_min_c", False),
        (r"T\s*max\s*[=:]?\s*(-?\d+(?:\.\d+)?)", "temp_max_c", False),
    ):
        m = re.search(label, joined, re.I)
        if m:
            extra_specs[extra_key] = (
                _press_to_mpag(float(m.group(1)), m.group(2))
                if conv
                else round(float(m.group(1)), 6)
            )
    quality_lines = [
        ln for ln in lines
        if _QUALITY_KEYWORD_RE.search(ln)
        and not re.search(r"motor|电机|voltage|电压|照明", ln, re.I)
    ]
    quality_text = "\n".join(quality_lines)[:2000] or None
    notes_lines = [
        ln for ln in lines
        if ln not in quality_lines
        and not re.search(r"motor|电机|voltage|voltage|照明", ln, re.I)
    ]
    spec: dict[str, Any] = {
        "key": key,
        "stream_name": f"BEDD-UTL-{key}"[:100],
        "name": _clean_heading_name(row.get("service") or heading),
        "category": category,
        "phase": phase,
        "temp": temp,
        "press": press,
        "temp_design": temp_design,
        "press_design": press_design,
        "mass_flow": _extract_flow_mass_kg_h(joined),
        "standard_flow": _extract_std_flow(joined),
        "volumetric_flow": _extract_vol_flow(joined),
        "molecular_weight": _extract_labelled_value(joined, r"molecular\s+weight|分子量|MW"),
        "density": _extract_labelled_value(joined, r"density|密度"),
        "quality": quality_text,
        "notes": "\n".join(notes_lines)[:2000] or None,
        "extra_specs": extra_specs or None,
    }
    return {k: v for k, v in spec.items() if v is not None}


def _parse_power_bounds(text: str) -> tuple[float | None, float | None]:
    match = re.search(
        r"(?:(>|≥|>=|≤|<|above|over|below|under|以上|以下|超过|小于|大于)\s*)?"
        r"(\d+(?:\.\d+)?)\s*kW(?:\s*(above|over|below|under|以上|以下))?",
        text,
        re.I,
    )
    if not match:
        return None, None
    value = float(match.group(2))
    op = (match.group(1) or match.group(3) or "").lower()
    if op in {">", "≥", ">=", "above", "over", "以上", "超过", "大于"}:
        return value, None
    if op in {"<", "≤", "below", "under", "以下", "小于"}:
        return None, value
    return value, value


def _parse_electrical_specs(
    heading: str, lines: list[str], existing_keys: set[str] | None = None
) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    existing_keys = existing_keys or set()
    offset = 0
    volt_pattern = re.compile(
        r"(\d[\d,]*(?:\.\d+)?)\s*(?:/\s*(\d[\d,]*(?:\.\d+)?))?\s*(kV|V)(?:AC|DC)?",
        re.I,
    )
    has_table_rows = any("|" in line for line in lines)
    for line in lines:
        if has_table_rows and "|" not in line:
            continue
        cells = [part.strip() for part in line.split("|", 1)]
        value_text = cells[1] if len(cells) == 2 else line
        # 标签单元格（如 "10kV switchgear closing /tripping"）里的电压不是供电电压；
        # 优先从值单元格取电压，取不到再回退整行。
        volt_match = volt_pattern.search(value_text) or volt_pattern.search(line)
        if not volt_match:
            continue
        primary = float(volt_match.group(1).replace(",", ""))
        secondary = float(volt_match.group(2).replace(",", "")) if volt_match.group(2) else None
        unit = volt_match.group(3).lower()
        if unit == "kv":
            primary *= 1000.0
            if secondary is not None:
                secondary *= 1000.0
        if len(cells) == 2:
            prefix = cells[0]
        else:
            prefix = line[: volt_match.start()].strip(" |,;；，")
        name = (
            re.sub(r"^(?:\d+[.、]\s*|\d+\s+)", "", prefix).strip(" |,;；，")
            or _clean_heading_name(heading)
        )
        lower = line.lower()
        load_type = "OTHER"
        for pattern, label in (
            (r"motor|电机", "MOTOR"),
            (r"lighting|照明", "LIGHTING"),
            (r"instrument|仪表|analyzer|分析", "INSTRUMENT"),
            (r"ups|eps", "UPS"),
            (r"control|控制|contactor|接触器", "CONTROL"),
            (r"switchgear|开关柜", "SWITCHGEAR"),
            (r"welding|焊接|outlet|插座|convenience", "OUTLET"),
        ):
            if re.search(pattern, lower):
                load_type = label
                break
        phases = 3 if re.search(r"3\s*ph|3\s*phase|three[\s-]*phase|三相", lower) else (
            1 if re.search(r"1\s*ph|single[\s-]*phase|单相", lower) else None
        )
        wires_match = re.search(r"(\d)\s*(?:wire|wires|线)", lower)
        freq_match = re.search(r"(\d+(?:\.\d+)?)\s*hz", lower)
        min_kw, max_kw = _parse_power_bounds(line)
        earthing = None
        earth_match = re.search(
            r"(?<![A-Za-z])(TN[\s-]*[SC]|IT|TT|non[\s-]*earth(?:ed)?|unearthed|不接地|接地)(?![A-Za-z])",
            line,
            re.I,
        )
        if earth_match:
            earthing = earth_match.group(1)
        index = len(specs) + 1 + offset
        base_key = f"elec_{index}"
        while base_key in existing_keys or any(sp["key"] == base_key for sp in specs):
            index += 1
            base_key = f"elec_{index}"
        spec: dict[str, Any] = {
            "key": base_key,
            "name": name[:120] or _clean_heading_name(heading),
            "load_type": load_type,
            "min_power_kw": min_kw,
            "max_power_kw": max_kw,
            "voltage_v": round(primary, 6),
            "secondary_voltage_v": round(secondary, 6) if secondary is not None else None,
            "phases": phases,
            "wires": int(wires_match.group(1)) if wires_match else None,
            "frequency_hz": round(float(freq_match.group(1)), 6) if freq_match else None,
            "earthing": earthing,
            "notes": line[:2000],
        }
        specs.append({k: v for k, v in spec.items() if v is not None})
    if not specs and lines:
        key = "electrical_system"
        if key in existing_keys:
            index = len(existing_keys) + 1
            while f"electrical_system_{index}" in existing_keys:
                index += 1
            key = f"electrical_system_{index}"
        specs.append(
            {
                "key": key,
                "name": _clean_heading_name(heading),
                "load_type": "OTHER",
                "notes": "\n".join(lines)[:2000],
            }
        )
    return specs


# ---------------------------------------------------------------------------
# Cell/table helpers
# ---------------------------------------------------------------------------


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bool):
        return ""
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return format(value, ".15g")
    return normalize_text(value)


def _compact_cells(cells: list[str]) -> list[str]:
    out: list[str] = []
    for cell in cells:
        text = normalize_text(cell)
        if not text:
            continue
        if out and out[-1] == text:
            continue
        out.append(text)
    return out


def _looks_like_heading(text: str) -> bool:
    line = normalize_text(text)
    if not line or len(line) > 160:
        return False
    return bool(_HEADING_PREFIX_RE.match(line))


# ---------------------------------------------------------------------------
# XLSX
# ---------------------------------------------------------------------------


def _select_bedd_sheet(wb: Any) -> Any:
    for name in wb.sheetnames:
        if "附件二-BEDD" in name or name.strip().upper().endswith("BEDD"):
            return wb[name]
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 30), values_only=True):
            joined = " ".join(_cell_text(v) for v in row if v is not None)
            if "现场条件" in joined or "公用工程条件" in joined or "BEDD" in joined:
                return ws
    return None


def _extract_xlsx(data: bytes, state: _ExtractionState) -> None:
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover - env dependency
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="服务器缺少 xlsx 解析依赖 openpyxl",
        ) from exc
    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    except Exception as exc:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="无法读取 xlsx 文件，请确认文件未损坏",
        ) from exc
    ws = _select_bedd_sheet(wb)
    if ws is None:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="未在 xlsx 中找到 BEDD 工作表（附件二-BEDD / 现场条件 / 公用工程条件）",
        )
    grid = [list(row) for row in ws.iter_rows(values_only=True)]
    for merged in ws.merged_cells.ranges:
        value = ws.cell(row=merged.min_row, column=merged.min_col).value
        for r in range(merged.min_row, min(merged.max_row, len(grid)) + 1):
            for c in range(merged.min_col, min(merged.max_col, ws.max_column) + 1):
                if r - 1 < len(grid) and c - 1 < len(grid[r - 1]):
                    grid[r - 1][c - 1] = value

    processed_rows = 0
    for row in grid:
        cells = _compact_cells([_cell_text(v) for v in row])
        if not cells:
            continue
        # 去掉工作表最右列的序号（BEDD 模板固定列）
        last_is_index = bool(re.fullmatch(r"\d{1,4}", cells[-1]))
        bilingual_label = bool(
            len(cells) == 2
            and re.search(r"[\u4e00-\u9fff]", cells[0])
            and re.search(r"[A-Za-z]", cells[0])
        )
        if (
            last_is_index
            and (len(cells) >= 3 or bilingual_label)
            and any(not re.fullmatch(r"\d{1,4}", c) for c in cells[:-1])
        ):
            cells = cells[:-1]
        if not cells:
            continue
        first = cells[0]
        if _looks_like_heading(first):
            token = first.split()[0]
            depth = token.count(".") + 1
            state.start_heading(first, level=1, clear_if_unmapped=(depth <= 2))
            if len(cells) > 1:
                state.process_line(" | ".join(cells[1:]))
            processed_rows += 1
            continue
        state.process_line(" | ".join(cells))
        processed_rows += 1
    if processed_rows == 0:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="xlsx 表格中没有可解析的内容",
        )


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------


def _docx_table_lines(table: Any) -> list[str]:
    lines: list[str] = []
    for row in table.rows:
        cells = _compact_cells([cell.text for cell in row.cells])
        if cells:
            lines.append(" | ".join(cells))
    return lines


def _extract_docx(data: bytes, state: _ExtractionState) -> None:
    try:
        from docx import Document
        from docx.oxml.ns import qn
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:  # pragma: no cover - env dependency
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="服务器缺少 docx 解析依赖 python-docx",
        ) from exc
    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="无法读取 docx 文件，请确认文件未损坏",
        ) from exc

    processed = 0
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            paragraph = Paragraph(child, doc)
            text = normalize_text(paragraph.text)
            if not text:
                continue
            style_name = paragraph.style.name if paragraph.style is not None else ""
            if style_name.startswith("Heading"):
                match = re.search(r"(\d+)\s*$", style_name)
                level = int(match.group(1)) if match else 1
                state.start_heading(text, level=level, clear_if_unmapped=(level <= 1))
                processed += 1
            elif style_name.lower().startswith("toc") or style_name == "Title":
                continue
            else:
                state.process_line(text)
                processed += 1
        elif child.tag == qn("w:tbl"):
            table = Table(child, doc)
            for line in _docx_table_lines(table):
                state.process_line(line)
                processed += 1
    if processed == 0:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="docx 文件中没有可解析的正文或表格",
        )


# ---------------------------------------------------------------------------
# PDF / OCR
# ---------------------------------------------------------------------------


def _process_pdf_lines(lines: list[str], state: _ExtractionState) -> None:
    for raw in lines:
        line = normalize_text(raw)
        if not line:
            continue
        if _looks_like_heading(line):
            state.start_heading(line, level=1, clear_if_unmapped=True)
            continue
        state.process_line(line)


def _pdf_text_layer(data: bytes) -> list[str]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - env dependency
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="服务器缺少 pdf 解析依赖 pypdf",
        ) from exc
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="无法读取 pdf 文件，请确认文件未损坏",
        ) from exc
    lines: list[str] = []
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        lines.extend(text.splitlines())
    return lines


def _resolve_ocr_python() -> str | None:
    """选一个已安装 paddleocr 的解释器（env 优先 · 再按 PATH 顺序探测）。"""
    configured = os.environ.get("BEDD_OCR_PYTHON")
    if configured:
        if shutil.which(configured) is not None or Path(configured).exists():
            return configured
        return None
    candidates: list[str] = []
    seen: set[str] = set()
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry:
            continue
        candidate = Path(entry) / "python3"
        resolved = str(candidate)
        if candidate.is_file() and resolved not in seen:
            seen.add(resolved)
            candidates.append(resolved)
    for candidate in candidates:
        try:
            probe = subprocess.run(
                [candidate, "-c", "import paddleocr"],
                capture_output=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0:
            return candidate
    return candidates[0] if candidates else None


def _ocr_pdf(data: bytes) -> list[str]:
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        raise _ocr_error("本机未安装 poppler（pdftoppm），无法识别扫描版 PDF")
    script = Path(__file__).resolve().parents[2] / "scripts" / "bedd_ocr.py"
    if not script.is_file():
        raise _ocr_error("缺少 OCR 辅助脚本 scripts/bedd_ocr.py")
    ocr_python = _resolve_ocr_python()
    if ocr_python is None:
        raise _ocr_error("找不到已安装 paddleocr 的 Python 解释器（可设置 BEDD_OCR_PYTHON）")

    with tempfile.TemporaryDirectory(prefix="bedd-ocr-") as tmpdir:
        tmp = Path(tmpdir)
        pdf_path = tmp / "source.pdf"
        pdf_path.write_bytes(data)
        image_prefix = tmp / "page"
        try:
            convert = subprocess.run(
                [pdftoppm, "-png", "-r", "150", str(pdf_path), str(image_prefix)],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise _ocr_error("扫描版 PDF 渲染超时") from exc
        if convert.returncode != 0:
            raise _ocr_error("扫描版 PDF 渲染失败")
        images = sorted(tmp.glob("page-*.png"))
        if not images:
            raise _ocr_error("扫描版 PDF 没有可渲染的页面")
        if len(images) > MAX_OCR_PAGES:
            raise _ocr_error(f"扫描版 PDF 页数超过 {MAX_OCR_PAGES} 页上限")
        image_dir = tmp / "images"
        image_dir.mkdir()
        for image in images:
            image.rename(image_dir / image.name)
        try:
            ocr_timeout = max(60, int(os.environ.get("BEDD_OCR_TIMEOUT", "1800")))
        except ValueError:
            ocr_timeout = 1800
        try:
            ocr = subprocess.run(
                [ocr_python, str(script), str(image_dir)],
                capture_output=True,
                text=True,
                timeout=ocr_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise _ocr_error("本机 OCR 识别超时") from exc
        if ocr.returncode != 0:
            detail = normalize_text(ocr.stderr)[-300:]
            raise _ocr_error("本机 OCR 识别失败" + (f"：{detail}" if detail else ""))
        try:
            payload = json.loads(ocr.stdout)
        except json.JSONDecodeError as exc:
            raise PcsError(
                code="BEDD_IMPORT_PARSE_FAILED",
                status=422,
                message="OCR 返回结果不是有效 JSON",
            ) from exc
        lines: list[str] = []
        for page in payload.get("pages") or []:
            lines.extend(page.get("lines") or [])
        if not lines:
            raise _ocr_error("OCR 未识别到任何文字")
        return lines


def _ocr_error(message: str) -> PcsError:
    return PcsError(
        code="BEDD_IMPORT_OCR_UNAVAILABLE",
        status=422,
        message=message,
    )


def _extract_pdf(data: bytes, state: _ExtractionState) -> None:
    lines = _pdf_text_layer(data)
    text_chars = sum(len(line.strip()) for line in lines)
    if text_chars < 80:
        lines = _ocr_pdf(data)
    _process_pdf_lines(lines, state)
    if not state.lines:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="PDF 中没有提取到可解析的文字",
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def parse_bedd_file(data: bytes, filename: str) -> BeddImportResult:
    """解析上传的 BEDD/BOD 文件（xlsx/docx/pdf），不落库。"""
    validate_rule_targets()
    safe_name = Path(filename or "").name
    suffix = Path(safe_name).suffix.lower()
    fmt = _SUPPORTED_FORMATS.get(suffix)
    if fmt is None:
        raise PcsError(
            code="BEDD_IMPORT_UNSUPPORTED_FORMAT",
            status=422,
            message="仅支持 .pdf、.docx、.xlsx 格式",
        )
    if not data:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="文件为空",
        )
    if len(data) > MAX_IMPORT_BYTES:
        raise PcsError(
            code="BEDD_IMPORT_FILE_TOO_LARGE",
            status=422,
            message="文件超过 20 MB 上限",
        )
    state = _ExtractionState(filename=safe_name, fmt=fmt)
    if fmt == "xlsx":
        _extract_xlsx(data, state)
    elif fmt == "docx":
        _extract_docx(data, state)
    else:
        _extract_pdf(data, state)
    result = state.result()
    if not result.proposed_document:
        raise PcsError(
            code="BEDD_IMPORT_PARSE_FAILED",
            status=422,
            message="未能从文件中识别出 BEDD 字段，请确认文件内容",
        )
    return result
