"""批 K（K-3 的连带缺陷）：Excel `Phase` 列的**相态归一**。

## 缺陷（实测）

Excel 模板的 `Phase` 列写的是**字母**（`L`/`V`/`S`）⇒ 而冲突规则 SIM-V04
判的是 `StreamPhase` **词**（`LIQUID`/`VAPOR`/`SOLID`）⇒ ⇒ ⇒
**合法文件被判「相态非法」** ⇒ ⇒ ⇒ 而 K-2 新闸门（`SIM_IMPORT_BLOCKED`）
会把**整单合法文件**拒掉。

⇒ 归一放在**解析层**（`excel_parser`），与 PRO/II（`proii_parser`）同一层。

## 三条不变量

1. **字母 ⇒ 词**：`L`/`V`/`S` → `LIQUID`/`VAPOR`/`SOLID`（词面取自枚举）；
2. **词仍是词**：`LIQUID`（样例文件用的写法）照旧；
3. **认不出就报错，不静默丢** ⇒ 词表外 ⇒ SIM-V04 BLOCK（而不是悄悄置 None）。
"""
from __future__ import annotations

import pytest

from app.models.enums import StreamPhase
from app.services.excel_parser import (
    _parse_stream_meta,
    parse_excel_file,
)
from app.services.import_service import ImportService
from app.services.phase_vocab import PHASE_VOCABULARY

_HEADER = [
    "Stream Name",
    "Temp (°C)",
    "Pressure (kPa)",
    "Phase",
    "Total Mass Flow (kg/h)",
    "Total Molar Flow (kmol/h)",
    "Description",
]
_SHEET2 = [
    ["Stream Name", "Component Name", "Mole Fraction", "Mass Flow (kg/h)"],
    ["S-101", "WATER", 1.0, ""],
]


def _build_xlsx(path, *, phase: str) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws1 = wb.active
    ws1.title = "物流列表"
    ws1.append(_HEADER)
    ws1.append(["S-101", 80.0, 200.0, phase, 1000.0, 50.0, "test"])
    ws2 = wb.create_sheet("组分组成")
    for row in _SHEET2:
        ws2.append(row)
    wb.save(path)


def _blocks(preview: dict) -> list[dict]:
    return (preview.get("conflict_report") or {}).get("blocks") or []


# ---------------------------------------------------------------------------
# ① 字母 ⇒ 词
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("letter", "expected"),
    [
        ("L", StreamPhase.LIQUID.value),
        ("V", StreamPhase.VAPOR.value),
        ("S", StreamPhase.SOLID.value),
    ],
)
def test_excel_phase_letter_is_normalized_to_enum_word(letter, expected):
    """⚠️ Excel 的字母相态 ⇒ ⇒ ⇒ 解析层就归一成 `StreamPhase` 词。"""
    stream = _parse_stream_meta(
        {"Stream Name": "S-1", "Temp (°C)": 25, "Phase": letter}
    )
    assert stream.phase == expected


def test_excel_phase_letter_is_case_insensitive():
    """⚠️ 小写字母同样归一（用户手打 `l` 不该被判非法）。"""
    stream = _parse_stream_meta(
        {"Stream Name": "S-1", "Temp (°C)": 25, "Phase": "l"}
    )
    assert stream.phase == StreamPhase.LIQUID.value


def test_excel_phase_word_stays_the_same():
    """⚠️ **全词写法照样认**（样例文件 `streams_sample.xlsx` 用的是 `LIQUID`）。"""
    stream = _parse_stream_meta(
        {"Stream Name": "S-1", "Temp (°C)": 25, "Phase": "LIQUID"}
    )
    assert stream.phase == StreamPhase.LIQUID.value


def test_phase_letter_map_only_uses_enum_words():
    """⚠️ **元棘轮**：映射表里的词面必须**取自 `StreamPhase` 枚举**
    ⇒ ⇒ ⇒ 不许手写字面量 ⇒ ⇒ ⇒ 枚举改名/加值 ⇒ 这里立刻被抓住。

    ⚠️ **批 L（TODO-263）**：映射表搬到了 `app/services/phase_vocab.py`
    ⇒ ⇒ ⇒ 词表**不止**字母了（还有全词 + 中文）⇒ ⇒ ⇒ 断言从「key 集合」
    改成「**每个 key 都映射到枚举词**」⇒ ⇒ ⇒ 覆盖面**更大**。
    """
    vocab = {p.value for p in StreamPhase}
    assert set(PHASE_VOCABULARY.values()) <= vocab
    # 字母三态**必须**还在（Excel 模板规定的写法）
    assert {"L", "V", "S"} <= set(PHASE_VOCABULARY)


# ---------------------------------------------------------------------------
# ② 合法文件**不许**被判 BLOCK（K-2 闸门的回归）
# ---------------------------------------------------------------------------


def test_legal_excel_letter_has_no_block(tmp_path):
    """⚠️ **核心行为**：`Phase = L` 的合法文件 ⇒ ⇒ ⇒ 预览**零 BLOCK**
    ⇒ ⇒ ⇒ 否则 K-2 闸门会把**合法文件整单拒掉**。"""
    path = tmp_path / "legal_letter.xlsx"
    _build_xlsx(path, phase="L")

    preview = ImportService.preview_excel(path)

    assert _blocks(preview) == []
    assert preview["preview_streams"][0]["phase"] == StreamPhase.LIQUID.value


def test_legal_excel_word_has_no_block(tmp_path):
    """⚠️ 全词写法同样零 BLOCK（两条写法都得能导进去）。"""
    path = tmp_path / "legal_word.xlsx"
    _build_xlsx(path, phase="LIQUID")

    preview = ImportService.preview_excel(path)

    assert _blocks(preview) == []


def test_sample_fixture_workbook_has_no_block():
    """⚠️ **样例文件**（`streams_sample.xlsx`，Phase 写的是 `LIQUID`）⇒ 零 BLOCK。"""
    from pathlib import Path

    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "excel" / "streams_sample.xlsx"
    assert fixture.exists(), f"样例文件缺失：{fixture}"

    preview = ImportService.preview_excel(fixture)

    assert _blocks(preview) == []


# ---------------------------------------------------------------------------
# ③ 认不出 ⇒ **报错**，不静默丢
# ---------------------------------------------------------------------------


def test_out_of_vocabulary_phase_is_reported_as_block(tmp_path):
    """⚠️ 词表外（如 `SUPERHEATED`）⇒ ⇒ ⇒ **SIM-V04 BLOCK**
    ⇒ ⇒ ⇒ 用户拿到明确报错，而不是「相态被悄悄置空」。"""
    path = tmp_path / "bad_phase.xlsx"
    _build_xlsx(path, phase="SUPERHEATED")

    preview = ImportService.preview_excel(path)

    codes = [b.get("code") for b in _blocks(preview)]
    assert "SIM-V04" in codes


def test_mixed_phase_letter_is_not_silently_dropped(tmp_path):
    """⚠️ `M`（混相）**不映射** —— Excel 没有两相组成列 ⇒ ⇒ ⇒ 混相物流
    无法用 Excel 表达 ⇒ ⇒ ⇒ 交 resolver 判（BLOCK）⇒ 用户拿到明确报错。

    ⚠️ 关键不是「报错」而是**不许静默丢**（静默丢 ⇒ 用户以为导进去了）。"""
    path = tmp_path / "mixed.xlsx"
    _build_xlsx(path, phase="M")

    preview = ImportService.preview_excel(path)

    assert _blocks(preview), "混相在 Excel 里必须被显式拒绝，不许静默丢"


def test_parser_keeps_unknown_phase_untouched(tmp_path):
    """⚠️ 词表外**原样保留**（不预判成 None）⇒ ⇒ ⇒ 判定权归 resolver。"""
    path = tmp_path / "bad_phase.xlsx"
    _build_xlsx(path, phase="SUPERHEATED")

    result = parse_excel_file(path)

    assert result.streams[0].phase == "SUPERHEATED"
