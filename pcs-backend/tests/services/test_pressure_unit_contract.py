"""批 K（K-1 · 用户裁决 K-D3）：压力单位契约 —— 落库 / 读入口一律 **MPaG 表压**。

## 契约（三条不变量）

1. **落库**：`streams.press` / `stream_state_points.press` = **MPaG 表压**
   （spec `PCS-DICT-007-SUP-011` §4.4 · `pressure_mpag → press`）；
2. **请求体**：API body 的 `press` 同为 **MPaG 表压**（手动录入 / 状态点）；
3. **内部 SI**：`ParsedStream.pressure_pa` = **绝对压力 Pa** ⇒ ⇒ ⇒
   既有冲突规则（SIM-V03 ≤100 MPa · SIM-E02 ≤0）**语义不变**。

⇒ ⇒ ⇒ 换算只发生在**两个边界**：

- **落库**（绝对 Pa → 表压 MPaG）—— 导入预览条目 / 管道出口流；
- **读取**（表压 MPaG → 绝对 Pa）—— 手动录入 / 状态点 / 管道入口。

## 为什么要有这组用例

⚠️ 改口径前**五处**代码各写各的（有的当 kPa · 有的当 Pa · 有的除 1e6）
⇒ ⇒ ⇒ 同一个物理压力在不同路径上差 10³ ~ 10⁶ 倍
⇒ ⇒ ⇒ 而**没有任何一条规则抓得到**（规则判的是**换算后**的值）
⇒ ⇒ ⇒ 所以「单位契约」必须是**可断言**的行为，而不是隐含约定。
"""
from __future__ import annotations

import math

import pytest

from app.services.excel_parser import (
    PRESSURE_COL_ABS,
    PRESSURE_COL_GAUGE,
    REQUIRED_STREAM_COLS,
    _parse_stream_meta,
)
from app.services.import_service import _excel_preview_entry, _proii_preview_entry
from app.services.pressure_unit import (
    PA_PER_MPA,
    STANDARD_ATMOSPHERE_PA,
    kpa_gauge_to_pa_abs,
    mpag_gauge_to_pa_abs,
    pa_abs_to_mpag_gauge,
)
from app.services.property_completion import ParsedStream
from app.services.stream_service import _to_parsed_state_point, _to_parsed_stream

# ---------------------------------------------------------------------------
# 换算函数本身
# ---------------------------------------------------------------------------


def test_standard_atmosphere_is_101325_pa():
    """⚠️ 标准大气压 = 101325 Pa（常量钉死 ⇒ 换算口径不会悄悄漂）。"""
    assert STANDARD_ATMOSPHERE_PA == 101325.0


def test_absolute_pressure_at_atmosphere_is_zero_gauge():
    """⚠️ 绝对压力 = 标准大气压 ⇒ ⇒ ⇒ 表压 **0**（不是 0.101325 MPa）。"""
    assert pa_abs_to_mpag_gauge(STANDARD_ATMOSPHERE_PA) == 0.0


def test_one_mpa_gauge_means_one_mpa_above_atmosphere():
    assert math.isclose(
        pa_abs_to_mpag_gauge(STANDARD_ATMOSPHERE_PA + PA_PER_MPA), 1.0
    )


def test_gauge_to_absolute_roundtrip():
    """⚠️ 往返可逆 ⇒ ⇒ ⇒ 两处边界不会互相漂移。"""
    for gauge in (0.0, 0.1, 2.5, 16.0):
        assert math.isclose(
            pa_abs_to_mpag_gauge(mpag_gauge_to_pa_abs(gauge)), gauge, rel_tol=1e-12
        )


def test_kpa_gauge_column_adds_atmosphere():
    """⚠️ `Pressure (kPaG)` = **表压** kPa ⇒ ⇒ ⇒ 换算后是**绝对** Pa。"""
    assert math.isclose(kpa_gauge_to_pa_abs(100.0), 100_000.0 + STANDARD_ATMOSPHERE_PA)


def test_sub_atmospheric_absolute_pressure_gives_negative_gauge():
    """⚠️ 绝对压力低于大气压 ⇒ ⇒ ⇒ 表压为**负**（不是 0 · 也不是假 0）。"""
    assert pa_abs_to_mpag_gauge(50_000.0) < 0.0


# ---------------------------------------------------------------------------
# 落库边界：绝对 Pa → 表压 MPaG
# ---------------------------------------------------------------------------


def _parsed_stream(pressure_pa: float) -> ParsedStream:
    return ParsedStream(
        tag="S-1",
        cas=None,
        temperature_k=298.15,
        pressure_pa=pressure_pa,
        phase="LIQUID",
        mass_flow_kg_h=1000.0,
        zero_flow=False,
        composition=None,
    )


def test_proii_preview_entry_stores_mpag_gauge():
    """⚠️ **PRO/II 导入**：预览条目的 `press` = **表压 MPaG**。

    ⚠️ 此前是 `_pa_to_kpa`（写 kPa）⇒ ⇒ ⇒ 与权威口径差 **1000 倍**。
    """
    entry = _proii_preview_entry(
        _parsed_stream(STANDARD_ATMOSPHERE_PA + 2.0 * PA_PER_MPA),
        banner_version="8.5",
        unreliable_set=set(),
        mixed_set=set(),
        warnings=[],
    )
    assert math.isclose(entry["press"], 2.0, rel_tol=1e-9)


def test_excel_preview_entry_stores_mpag_gauge():
    """⚠️ **Excel 导入**：与 PRO/II **同一口径**（表压 MPaG）。"""
    entry = _excel_preview_entry(
        _parsed_stream(STANDARD_ATMOSPHERE_PA + 0.5 * PA_PER_MPA)
    )
    assert math.isclose(entry["press"], 0.5, rel_tol=1e-9)


def test_preview_entry_of_absolute_atmosphere_is_zero_gauge():
    """⚠️ 绝对压力恰为大气压 ⇒ ⇒ ⇒ 表压 0（不是 0.101325）。"""
    entry = _excel_preview_entry(_parsed_stream(STANDARD_ATMOSPHERE_PA))
    assert entry["press"] == 0.0


# ---------------------------------------------------------------------------
# 读取边界：表压 MPaG → 绝对 Pa
# ---------------------------------------------------------------------------


def test_manual_stream_payload_press_is_mpag_gauge():
    """⚠️ **手动录入**：请求体 `press` = 表压 MPaG ⇒ ⇒ ⇒ 内部绝对 Pa。"""
    parsed = _to_parsed_stream({"press": 2.0, "temp": 25.0}, "S-1")
    assert math.isclose(
        parsed.pressure_pa, 2.0 * PA_PER_MPA + STANDARD_ATMOSPHERE_PA
    )


def test_manual_state_point_payload_press_is_mpag_gauge():
    """⚠️ **状态点**：与主流同口径。"""
    parsed = _to_parsed_state_point(
        {"press": 0.8, "temp": 25.0}, stream_name="S-1"
    )
    assert math.isclose(
        parsed.pressure_pa, 0.8 * PA_PER_MPA + STANDARD_ATMOSPHERE_PA
    )


def test_manual_payload_without_press_stays_none():
    parsed = _to_parsed_stream({"temp": 25.0}, "S-1")
    assert parsed.pressure_pa is None


# ---------------------------------------------------------------------------
# Excel 两个压力列（绝对 / 表压）
# ---------------------------------------------------------------------------


def test_excel_absolute_column_is_kept_absolute():
    """⚠️ `Pressure (kPa)` = **绝对压力** ⇒ ⇒ ⇒ 不加大气压。"""
    stream = _parse_stream_meta(
        {"Stream Name": "S-1", "Temp (°C)": 25, PRESSURE_COL_ABS: 200.0}
    )
    assert math.isclose(stream.pressure_pa, 200_000.0)


def test_excel_gauge_column_adds_atmosphere():
    """⚠️ `Pressure (kPaG)` = **表压** ⇒ ⇒ ⇒ 内部绝对 Pa 要加大气压。"""
    stream = _parse_stream_meta(
        {"Stream Name": "S-1", "Temp (°C)": 25, PRESSURE_COL_GAUGE: 200.0}
    )
    assert math.isclose(stream.pressure_pa, 200_000.0 + STANDARD_ATMOSPHERE_PA)


def test_excel_gauge_column_wins_over_absolute_column():
    """⚠️ 两个列都有 ⇒ ⇒ ⇒ **表压列优先**（列名自带口径 ⇒ 不猜）。"""
    stream = _parse_stream_meta(
        {
            "Stream Name": "S-1",
            "Temp (°C)": 25,
            PRESSURE_COL_ABS: 200.0,
            PRESSURE_COL_GAUGE: 300.0,
        }
    )
    assert math.isclose(stream.pressure_pa, 300_000.0 + STANDARD_ATMOSPHERE_PA)


def _build_xlsx(path, *, sheet1: list[list], sheet2: list[list]) -> None:
    """临时构造 xlsx（只给**表压**列 ⇒ 验必填列豁免）。"""
    from openpyxl import Workbook

    wb = Workbook()
    ws1 = wb.active
    ws1.title = "物流列表"
    for row in sheet1:
        ws1.append(row)
    ws2 = wb.create_sheet("组分组成")
    for row in sheet2:
        ws2.append(row)
    wb.save(path)


_SHEET1_HEADER_GAUGE = [
    "Stream Name",
    "Temp (°C)",
    PRESSURE_COL_GAUGE,
    "Phase",
    "Total Mass Flow (kg/h)",
    "Total Molar Flow (kmol/h)",
    "Description",
]
_SHEET1_ROW_GAUGE = ["S-1", 25, 200.0, "L", 1000.0, 10.0, ""]
_SHEET2 = [
    ["Stream Name", "Component Name", "Mole Fraction", "Mass Flow (kg/h)"],
    ["S-1", "WATER", 1.0, ""],
]


def test_excel_gauge_column_satisfies_the_required_column_check(tmp_path):
    """⚠️ **只给表压列** ⇒ ⇒ ⇒ 不许报「缺必填列 Pressure (kPa)」。

    ⚠️ 必填列清单里写的是**绝对**列（`Pressure (kPa)`）⇒ ⇒ ⇒ 豁免逻辑
    必须真的生效（否则用户只填表压列的文件**根本导不进来**）。
    """
    from app.services.excel_parser import parse_excel_file

    assert PRESSURE_COL_ABS in REQUIRED_STREAM_COLS

    path = tmp_path / "gauge_only.xlsx"
    _build_xlsx(
        path,
        sheet1=[_SHEET1_HEADER_GAUGE, _SHEET1_ROW_GAUGE],
        sheet2=_SHEET2,
    )
    result = parse_excel_file(path)
    stream = next(s for s in result.streams if s.tag == "S-1")
    assert math.isclose(stream.pressure_pa, 200_000.0 + STANDARD_ATMOSPHERE_PA)


def test_excel_without_any_pressure_column_still_rejected(tmp_path):
    """⚠️ **反例**：两个压力列都没有 ⇒ ⇒ ⇒ 仍然报「缺必填列」。"""
    from app.services.excel_parser import parse_excel_file

    header = [c for c in _SHEET1_HEADER_GAUGE if c != PRESSURE_COL_GAUGE]
    row = [c for c in _SHEET1_ROW_GAUGE if c != 200.0]
    path = tmp_path / "no_pressure.xlsx"
    _build_xlsx(path, sheet1=[header, row], sheet2=_SHEET2)

    with pytest.raises(ValueError, match="missing required column"):
        parse_excel_file(path)


@pytest.mark.parametrize("column", [PRESSURE_COL_ABS, PRESSURE_COL_GAUGE])
def test_excel_both_pressure_columns_are_registered_in_alias_registry(column):
    """⚠️ 两个列名都要进 `alias_registry`（前端/报表侧的字段映射）。"""
    from app.services.alias_registry import _EXCEL_COLUMN_ENTRIES

    assert _EXCEL_COLUMN_ENTRIES[column] == "press"


# ---------------------------------------------------------------------------
# 夹具棘轮（**这一条挡住本批 56 处 kPa 残留**）
# ---------------------------------------------------------------------------


def test_no_test_fixture_carries_a_kpa_scale_pressure():
    """⚠️ **夹具棘轮**：测试里手写的压力必须是 **合法 MPaG**（≤ 100）。

    ⚠️ 改口径那批实测：**56 处夹具**写的是 kPa 时代的值（`200` / `200_000`）
    ⇒ ⇒ ⇒ 新口径下 = 200 MPa / 200000 MPa ⇒ ⇒ ⇒ 要么被 SIM-V03 BLOCK
    （84 例红）⇒ ⇒ ⇒ 要么落库成天文数字。

    ⇒ ⇒ ⇒ 故：**超过 100 的夹具必须显式标注越界意图**（否则视为 kPa 残留）。
    """
    import re
    from pathlib import Path

    tests_root = Path(__file__).resolve().parents[1]
    pattern = re.compile(
        r"(?<![A-Za-z_])press[\"\x27]?\s*[=:]\s*"
        r"([0-9_]+(?:\.[0-9]+)?(?:[eE][+-]?\d+)?)"
    )
    offenders: list[str] = []
    for path in sorted(tests_root.rglob("*.py")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for raw in pattern.findall(line):
                try:
                    value = float(raw.replace("_", ""))
                except ValueError:  # pragma: no cover - 防御
                    continue
                if value <= 100:
                    continue
                # 越界意图必须**写在同一行**（否则会被藏到别处）
                if "SIM-V03" in line or "越界" in line:
                    continue
                offenders.append(
                    f"{path.relative_to(tests_root)}:{lineno} → {raw}（{line.strip()}）"
                )

    assert not offenders, (
        "⚠️ 测试夹具里的压力超过 100 MPaG 上限 ⇒ ⇒ ⇒ 疑似 kPa 时代的残留：\n"
        + "\n".join(offenders)
    )
