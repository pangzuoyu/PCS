"""批 L · TODO-263：**相态词表单一真源**（用户裁决 L-D2「额外允许中文」）。

## 背景

批 K 把相态归一提到了**解析层**（修 bug-2307）⇒ 但**词表本身**写在**两个地方**
（`excel_parser._EXCEL_PHASE_LETTERS` · `import_service._phase_norm` 各一份）
⇒ ⇒ ⇒ 两处**已经漂移过一次**（解析层认了、落库层没认 ⇒ 预览显示 `LIQUID`
而报告说非法 ⇒ **光看预览看不出矛盾**）。

⇒ 本批把词表收到 `app/services/phase_vocab.py`（**唯一**）⇒ 两层都从这里取。

## 本文件锁住的性质

1. **词表的值**全部是 `StreamPhase` 的**词**（不是随便的字符串）；
2. **中文写法**（气相/液相/固相 · 裁决 L-D2）在**两层**都归一
   —— ⚠️ 必须**解析层**就归一 ⇒ 否则 `raw_phase` 里会出现「其实合法」的值
   ⇒ ⇒ ⇒ 用户看到「没认出来」却根本没错；
3. **词表外**（`SUPERHEATED` / `VAPOUR` / 空）⇒ 两层都**不认**
   ⇒ 解析层**原样保留**、落库层 `None`（**两层策略不同，是有意的**）；
4. **`M` / `MIXED`** ⇒ 词表**故意没有** ⇒ 归一 `None`
   （Excel 没有两相组成列 ⇒ 混相无法用 Excel 表达 ⇒ 显式报错，不静默丢）；
5. **静态棘轮**：`excel_parser` **不再**自己持有一份词表；
   `import_service._phase_norm` **委托**给 `phase_vocab` ⇒ 两处不再漂移。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from app.models.enums import StreamPhase
from app.services import excel_parser, import_service
from app.services.phase_vocab import (
    OUT_OF_VOCABULARY_KNOWN,
    PHASE_VOCABULARY,
    normalize_phase,
)

_REPO_APP = Path(__file__).resolve().parents[2] / "app"


# ---------------------------------------------------------------------------
# ① 词表本身
# ---------------------------------------------------------------------------


def test_every_vocabulary_value_is_a_stream_phase_word() -> None:
    """⚠️ 词表的 value **必须**是 `StreamPhase` 的 `.value`（不是枚举成员本身）。

    ⇒ 否则「词表里的东西」与「枚举认的东西」是两个集合 ⇒ SIM-V04 会误判。
    """
    valid = {p.value for p in StreamPhase}
    bad = {k: v for k, v in PHASE_VOCABULARY.items() if v not in valid}
    assert not bad, f"词表里的值不在 StreamPhase 内：{bad}"


def test_vocabulary_keys_are_normalized_forms() -> None:
    """⚠️ key 必须是**归一后**的形式（`strip()` + `upper()`）。

    ⇒ ⇒ ⇒ 中文 key 不受影响（`upper()` 对中文是恒等）。
    """
    bad = [k for k in PHASE_VOCABULARY if k != k.strip().upper()]
    assert not bad, f"词表 key 不是归一后形式：{bad}"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("L", "LIQUID"),
        ("V", "VAPOR"),
        ("S", "SOLID"),
        ("LIQUID", "LIQUID"),
        ("VAPOR", "VAPOR"),
        ("SOLID", "SOLID"),
        # ⚠️ 大小写 / 空白容忍
        ("liquid", "LIQUID"),
        ("  vapor  ", "VAPOR"),
        # ⚠️ 批 L · 裁决 L-D2：中文
        ("液相", "LIQUID"),
        ("气相", "VAPOR"),
        ("固相", "SOLID"),
    ],
)
def test_normalize_phase_known(raw: str, expected: str) -> None:
    """⚠️ 词表内（含**中文**）⇒ 归一到 `StreamPhase` 的词。"""
    assert normalize_phase(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "   ",
        "M",
        "MIXED",
        "mixed",
        "SUPERHEATED",
        "VAPOUR",  # ⚠️ 英式拼写**不在**词表内（用户没要求 ⇒ 不猜）
        "液",
        "液态",
        "气液",
    ],
)
def test_normalize_phase_unknown_returns_none(raw: str | None) -> None:
    """⚠️ 词表外 ⇒ `None`（**不猜、不放行**）。

    ⚠️ `M`/`MIXED` **故意**不在词表内 ⇒ ⇒ ⇒ 显式 `None`
    （Excel 没有两相组成列 ⇒ 混相无法用 Excel 表达）。
    """
    assert normalize_phase(raw) is None


def test_out_of_vocabulary_known_is_m_mixed() -> None:
    """⚠️ 「已知但故意不映射」的集合**只有** `M`/`MIXED`。

    ⇒ ⇒ ⇒ 这是**显式记录**（免得后人「顺手补上」⇒ 悄悄改变 Excel 语义）。
    """
    assert OUT_OF_VOCABULARY_KNOWN == frozenset({"M", "MIXED"})
    for raw in OUT_OF_VOCABULARY_KNOWN:
        assert normalize_phase(raw) is None


# ---------------------------------------------------------------------------
# ② 解析层（Excel）—— 中文必须在**这里**就归一
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("L", "LIQUID"),
        ("V", "VAPOR"),
        ("S", "SOLID"),
        ("气相", "VAPOR"),
        ("液相", "LIQUID"),
        ("固相", "SOLID"),
    ],
)
def test_parse_layer_normalizes_known_and_chinese(raw: str, expected: str) -> None:
    """⚠️ **解析层**（Excel）⇒ 词表内（含中文）⇒ 归一。

    ⇒ ⇒ ⇒ 中文不会落到 `raw_phase` 里（用户不会看到假的「没认出来」）。
    """
    row = {
        "Stream Name": "S-1",
        "Temp (°C)": 25.0,
        "Pressure (kPa)": 100.0,
        "Phase": raw,
    }
    parsed = excel_parser._parse_stream_meta(row)
    assert parsed.phase == expected


def test_parse_layer_keeps_unknown_verbatim() -> None:
    """⚠️ 解析层遇到词表外 ⇒ **原样保留**（大写）。

    ⇒ ⇒ ⇒ 落库层还能把它记成 `raw_phase`（用户看得见「你的相态没认出来」）。
    """
    row = {
        "Stream Name": "S-1",
        "Temp (°C)": 25.0,
        "Pressure (kPa)": 100.0,
        "Phase": "superheated",
    }
    parsed = excel_parser._parse_stream_meta(row)
    assert parsed.phase == "SUPERHEATED"


# ---------------------------------------------------------------------------
# ③ 落库层（PRO/II + Excel 共用）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("L", "LIQUID"),
        ("V", "VAPOR"),
        ("S", "SOLID"),
        ("气相", "VAPOR"),
        ("液相", "LIQUID"),
        ("固相", "SOLID"),
    ],
)
def test_persist_layer_normalizes_known_and_chinese(raw: str, expected: str) -> None:
    """⚠️ **落库层** ⇒ 词表内（含中文）⇒ 归一。

    ⇒ ⇒ ⇒ 中文在**落库层**也认（Excel 预览认了、真正入库也认 ⇒ 两层一致）。
    """
    assert import_service._phase_norm(raw) == expected


@pytest.mark.parametrize("raw", ["SUPERHEATED", "VAPOUR", "M", "MIXED", "", None])
def test_persist_layer_rejects_unknown(raw: str | None) -> None:
    """⚠️ 落库层遇到词表外 ⇒ `None`（**不落库**）⇒ 用户看到「相态没填」。"""
    assert import_service._phase_norm(raw) is None


def test_persist_layer_keeps_chinese_out_of_raw_phase() -> None:
    """⚠️ 中文**合法** ⇒ ⇒ ⇒ **不能**进 `raw_phase`（那是「没认出来」的信号）。

    ⇒ ⇒ ⇒ 否则用户会看到「相态没认出来」+ 原始值「气相」⇒ 误导。
    """
    phase, raw = import_service._phase_and_raw("气相")
    assert phase == "VAPOR"
    assert raw is None


def test_persist_layer_records_unknown_in_raw_phase() -> None:
    """⚠️ 词表外 ⇒ `phase=None` + `raw_phase=原值` ⇒ 用户看得见。"""
    phase, raw = import_service._phase_and_raw("SUPERHEATED")
    assert phase is None
    assert raw == "SUPERHEATED"


# ---------------------------------------------------------------------------
# ④ 静态棘轮：**只有一份**词表
# ---------------------------------------------------------------------------


def _module_ast(rel: str) -> ast.Module:
    path = _REPO_APP / rel
    return ast.parse(path.read_text(encoding="utf-8"))


def test_excel_parser_holds_no_phase_map_of_its_own() -> None:
    """⚠️ `excel_parser` **不得**再持有自己的相态映射表。

    ⇒ ⇒ ⇒ 这正是批 K 漂移的根因（两份表，各改各的）。
    """
    tree = _module_ast("services/excel_parser.py")
    offenders = [
        node.targets[0].id
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and "PHASE" in node.targets[0].id
        and isinstance(node.value, ast.Dict)
    ]
    assert not offenders, f"excel_parser 又自己持了一份相态表：{offenders}"


def test_excel_parser_imports_the_single_source() -> None:
    """⚠️ `excel_parser` ⇒ **从** `phase_vocab` **导入**归一函数。"""
    tree = _module_ast("services/excel_parser.py")
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").endswith("phase_vocab")
        for alias in node.names
    }
    assert "normalize_phase" in imported


def test_persist_layer_delegates_to_phase_vocab() -> None:
    """⚠️ `import_service._phase_norm` ⇒ **委托**给 `phase_vocab.normalize_phase`。

    ⇒ ⇒ ⇒ 词表改动**一处**生效 ⇒ ⇒ ⇒ 不再漂移。
    """
    tree = _module_ast("services/import_service.py")
    fn = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_phase_norm"
    )
    called = {
        node.func.id
        for node in ast.walk(fn)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "normalize_phase" in called, "落库层没有委托给 phase_vocab"
