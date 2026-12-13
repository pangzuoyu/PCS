"""Excel 导入的**多余列**必须**显式点名**（TODO-244）。

## 为什么要有这条

解析器对**缺必填列**是硬失败（好）⇒ ⇒ ⇒ 但对**多余列**只是**静默忽略**
⇒ ⇒ ⇒ 用户表格里改名 / 加列的那部分**无声丢失**
⇒ ⇒ ⇒ 用户以为那列导入进去了 ⇒ ⇒ ⇒ 实际上数据被扔了。

⇒ ⇒ ⇒ 这里要求：表里出现但**不在白名单**的列名 ⇒ ⇒ ⇒ **进 `warnings`**
⇒ ⇒ ⇒ **点名**是哪几列 ⇒ ⇒ ⇒ 让用户看见丢了什么。

⚠️ **不是**硬失败（TODO-244 原文：「再决定是否升级成硬失败」）
⇒ ⇒ ⇒ 本条只钉「**看得见**」⇒ ⇒ ⇒ 升级与否是**另一次裁决**。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook

from app.services.excel_parser import parse_excel_file

#: Sheet 1 的最小合法表头（§2.2）
_S1_HEADERS = [
    "Stream Name",
    "Temp (°C)",
    "Pressure (kPa)",
    "Phase",
    "Total Mass Flow (kg/h)",
    "Total Molar Flow (kmol/h)",
    "Description",
]
_S1_ROW = ["FEED", 25.0, 101.325, "L", 1000.0, 45.5, "进料"]

#: Sheet 2 的最小合法表头
_S2_HEADERS = ["Stream Name", "Component Name", "Mole Fraction", "Mass Flow (kg/h)"]
_S2_ROW = ["FEED", "WATER", 0.6, ""]


def _build(
    tmp_path: Path,
    *,
    s1_headers: list[str],
    s2_headers: list[str],
    s1_row: list | None = None,
    s2_row: list | None = None,
) -> Path:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "物流列表"
    ws1.append(s1_headers)
    ws1.append(s1_row if s1_row is not None else _S1_ROW)
    ws2 = wb.create_sheet("组分组成")
    ws2.append(s2_headers)
    ws2.append(s2_row if s2_row is not None else _S2_ROW)
    path = tmp_path / "extra_cols.xlsx"
    wb.save(path)
    return path


def _extra_warnings(warnings: list[str]) -> list[str]:
    return [w for w in warnings if "未识别的列" in w]


def test_sheet1_extra_column_is_named(tmp_path: Path) -> None:
    """Sheet 1 多余列 ⇒ warning **点名**它。"""
    path = _build(
        tmp_path,
        s1_headers=_S1_HEADERS + ["操作员备注"],
        s2_headers=_S2_HEADERS,
    )
    r = parse_excel_file(path)
    hits = _extra_warnings(r.warnings)
    assert hits, f"多余列没被点名：warnings={r.warnings}"
    assert any("操作员备注" in w for w in hits), hits


def test_sheet2_extra_column_is_named(tmp_path: Path) -> None:
    """Sheet 2 多余列 ⇒ warning **点名**它。"""
    path = _build(
        tmp_path,
        s1_headers=_S1_HEADERS,
        s2_headers=_S2_HEADERS + ["备注"],
    )
    r = parse_excel_file(path)
    hits = _extra_warnings(r.warnings)
    assert hits, f"多余列没被点名：warnings={r.warnings}"
    assert any("备注" in w for w in hits), hits


def test_extra_column_does_not_break_parsing(tmp_path: Path) -> None:
    """多余列**不许**把解析搞坏（只是**看得见**了，不是被拒）。"""
    path = _build(
        tmp_path,
        s1_headers=_S1_HEADERS + ["操作员备注"],
        s2_headers=_S2_HEADERS + ["备注"],
    )
    r = parse_excel_file(path)
    assert len(r.streams) == 1
    assert r.streams[0].tag == "FEED"
    assert r.errors == []


def test_no_extra_column_means_no_extra_warning(tmp_path: Path) -> None:
    """没有多余列 ⇒ **不产生**那条 warning（否则是噪声）。"""
    path = _build(tmp_path, s1_headers=_S1_HEADERS, s2_headers=_S2_HEADERS)
    r = parse_excel_file(path)
    assert _extra_warnings(r.warnings) == []


def test_optional_pressure_column_is_not_flagged(tmp_path: Path) -> None:
    """`Pressure (kPaG)`（**可选**列）**不许**被当成多余列。"""
    headers = [h for h in _S1_HEADERS if h != "Pressure (kPa)"] + ["Pressure (kPaG)"]
    path = _build(
        tmp_path,
        s1_headers=headers,
        s2_headers=_S2_HEADERS,
        s1_row=["FEED", 25.0, "L", 1000.0, 45.5, "进料", 101.325],
    )
    r = parse_excel_file(path)
    assert _extra_warnings(r.warnings) == [], r.warnings


def test_alias_column_is_not_flagged(tmp_path: Path) -> None:
    """别名列（`Temperature (°C)`）归一后**不算**多余列。"""
    headers = ["Temperature (°C)" if h == "Temp (°C)" else h for h in _S1_HEADERS]
    path = _build(tmp_path, s1_headers=headers, s2_headers=_S2_HEADERS)
    r = parse_excel_file(path)
    assert _extra_warnings(r.warnings) == [], r.warnings


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(pytest.main([__file__, "-v"]))
