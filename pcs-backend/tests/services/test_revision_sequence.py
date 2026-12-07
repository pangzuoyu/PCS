"""`app/services/revision_sequence.py` 的**纯函数**测试（批 I · TODO-255）。

## 为什么单独测纯函数

rev 的**算法**住在 `app/services/revision_sequence.py`（零 `app.*` import ⇒
不触分层棘轮）⇒ ⇒ ⇒ 这里可以**穷举**所有段位组合，
而 service 层的测试只能覆盖「几条真实路径」。

## 这组测试钉住的失败模式

| # | 失败模式 | 期望 |
|---|---|---|
| RF-A | 退回「`max+1`」⇒ 开发段与 `1A` **发不出来** | 开发段走**字母**、正式版后走 `数字+字母` |
| RF-B | 高水位被 `1A`/`1R` **吃掉** ⇒ 正式版跳号 | 高水位按 **base** 算 ⇒ `1A` 后正式版 **2** |
| RF-C | 信息参考版**消费**了正式版号 | `-INFO` **不消费**正式版号 |
| RF-D | 作废（VOID）也长出版本行 | VOID ⇒ 抛 `RevisionSequenceError` |
| RF-E | 项目级特殊后缀（`R`）丢失或挂错位置 | 后缀挂在 stage_code **之后**（`1R` / `AR`） |
"""
from __future__ import annotations

import pytest

from app.services.revision_sequence import (
    ALPHA_PURPOSES,
    FORMAL_PURPOSES,
    INFO_MARKER,
    InvalidRevCodeError,
    RevisionSequenceError,
    RevNotInSequenceError,
    is_alpha_purpose,
    next_rev,
    parse_rev,
    validate_manual_rev,
)

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# parse_rev
# ---------------------------------------------------------------------------


def test_parse_numeric_rev():
    code = parse_rev("1")
    assert code.stage == "NUM"
    assert code.numeric == 1
    assert code.alpha is None
    assert code.special is None
    assert code.info is False


def test_parse_alpha_rev():
    code = parse_rev("A")
    assert code.stage == "ALPHA"
    assert code.numeric is None
    assert code.alpha == "A"


def test_parse_num_alpha_rev():
    """`1A` = 正式版 + Alpha 后缀（开发段跟在正式版之后时用）。"""
    code = parse_rev("1A")
    assert code.stage == "NUM_ALPHA"
    assert code.numeric == 1
    assert code.alpha == "A"


def test_parse_special_suffix_only_when_configured():
    """⚠️ `R` 只有**项目配了**才是后缀 ⇒ 没配时它就是一个「数字 + 尾字母」。"""
    assert parse_rev("1R").stage == "NUM_ALPHA"

    code = parse_rev("1R", special_suffixes=("R",))
    assert code.stage == "NUM"
    assert code.numeric == 1
    assert code.special == "R"


def test_parse_info_marker():
    code = parse_rev(f"1{INFO_MARKER}")
    assert code.stage == "NUM"
    assert code.numeric == 1
    assert code.info is True


def test_parse_never_raises_on_garbage():
    """⚠️ 历史数据可能是任何形状 ⇒ 解析失败**不抛**（`UNKNOWN`）。"""
    for junk in ("", "??", "1-2", "a", "1AB", "0A1"):
        code = parse_rev(junk)
        assert code.stage in {"UNKNOWN", "NUM", "ALPHA", "NUM_ALPHA"}


# ---------------------------------------------------------------------------
# 目的分类
# ---------------------------------------------------------------------------


def test_alpha_purposes_are_the_four_development_ones():
    assert ALPHA_PURPOSES == {
        "INTER_DISCIPLINE_CHECK",
        "INTERNAL_REVIEW",
        "CUSTOMER_REVIEW",
        "RE_CUSTOMER_REVIEW",
    }
    for p in ALPHA_PURPOSES:
        assert is_alpha_purpose(p)


def test_formal_purposes_do_not_overlap_alpha():
    assert FORMAL_PURPOSES.isdisjoint(ALPHA_PURPOSES)
    for p in FORMAL_PURPOSES:
        assert not is_alpha_purpose(p)


# ---------------------------------------------------------------------------
# next_rev —— 正式段
# ---------------------------------------------------------------------------


def test_first_formal_rev_is_1():
    """⚠️ PCS 的 `'0'` 是**草稿位**（不是版本号）⇒ 首个正式版是 `1`。"""
    assert next_rev("0", [], version_purpose="ISSUED_FOR_CONSTRUCTION") == "1"


def test_formal_rev_increments_by_one():
    assert (
        next_rev("1", ["1"], version_purpose="ISSUED_FOR_CONSTRUCTION") == "2"
    )


def test_formal_rev_uses_history_not_just_current_rev():
    """⚠️ **只看 `current_rev` 会算错**（`current_rev='1'` 但历史到 3 时会发 2）。"""
    assert (
        next_rev(
            "1",
            ["1", "2", "3"],
            version_purpose="ISSUED_FOR_CONSTRUCTION",
        )
        == "4"
    )


def test_num_alpha_does_not_eat_the_formal_number():
    """⚠️ RF-B：`1A` 的 base 是 **1** ⇒ 正式版下一个是 **2**（不是 3）。"""
    assert next_rev("1A", ["1", "1A"], version_purpose="ISSUED_FOR_USE") == "2"


def test_as_built_is_a_numeric_rev():
    """⚠️ REF-STD-038：as-built = 「**数字** +1」（不是字符串码）。"""
    assert next_rev("1", ["1"], version_purpose="AS_BUILT") == "2"


# ---------------------------------------------------------------------------
# next_rev —— 开发段（Alpha）
# ---------------------------------------------------------------------------


def test_first_alpha_rev_is_a():
    assert next_rev("0", [], version_purpose="INTERNAL_REVIEW") == "A"


def test_alpha_rev_increments_by_letter():
    assert next_rev("A", ["A"], version_purpose="INTERNAL_REVIEW") == "B"
    assert next_rev("B", ["A", "B"], version_purpose="INTERNAL_REVIEW") == "C"


def test_alpha_after_numeric_gets_numeric_prefix():
    """⚠️ 正式版之后的内部检查 ⇒ `1A`（SUP-004 §3.2「0 → 0A」的形状）。"""
    assert (
        next_rev("1", ["1"], version_purpose="INTER_DISCIPLINE_CHECK") == "1A"
    )


def test_alpha_after_num_alpha_keeps_the_prefix():
    assert next_rev("1A", ["1", "1A"], version_purpose="INTERNAL_REVIEW") == "1B"


def test_alpha_rev_does_not_consume_formal_numbers():
    """⚠️ 发过 A/B 之后，正式版仍从 **1** 起（开发段不占正式版号）。"""
    assert next_rev("B", ["A", "B"], version_purpose="ISSUED_FOR_USE") == "1"


# ---------------------------------------------------------------------------
# next_rev —— 信息参考 / 作废 / 后缀
# ---------------------------------------------------------------------------


def test_information_only_marks_the_current_rev():
    """⚠️ `-INFO` 标记挂在**当前 rev** 后面（PCS 用 `rev == current_rev` 定位当前版本）。"""
    assert next_rev("1", ["1"], version_purpose="INFORMATION_ONLY") == "1-INFO"


def test_information_only_is_idempotent_on_the_marker():
    """已经在 `-INFO` 上再发一次信息参考版 ⇒ 不叠两个标记。"""
    assert (
        next_rev("1-INFO", ["1", "1-INFO"], version_purpose="INFORMATION_ONLY")
        == "1-INFO"
    )


def test_information_only_does_not_consume_the_formal_number():
    """⚠️ RF-C：信息参考版之后，正式版仍是 **2**。"""
    assert next_rev("1-INFO", ["1", "1-INFO"], version_purpose="ISSUED_FOR_USE") == "2"


def test_void_purpose_raises():
    """⚠️ RF-D：作废**不产生版本行**（用户 2026-12-07 裁决 D-1）。"""
    with pytest.raises(RevisionSequenceError):
        next_rev("1", ["1"], version_purpose="VOID")


def test_special_suffix_is_appended_to_the_stage_code():
    """⚠️ RF-E：后缀挂在 stage_code **之后**。"""
    assert (
        next_rev(
            "0",
            [],
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            special_suffixes=("R",),
        )
        == "1R"
    )
    assert (
        next_rev(
            "0",
            [],
            version_purpose="INTERNAL_REVIEW",
            special_suffixes=("R",),
        )
        == "AR"
    )


def test_special_suffix_does_not_break_the_numeric_high_water():
    """`1R` 的 base 是 1 ⇒ 下一个正式版是 2（不是 3）。"""
    assert (
        next_rev(
            "1R",
            ["1R"],
            version_purpose="ISSUED_FOR_USE",
            special_suffixes=("R",),
        )
        == "2R"
    )


# ---------------------------------------------------------------------------
# validate_manual_rev（批 J · TODO-255 续 · SUP-004 §3.2「手动指定」+ §5.1）
# ---------------------------------------------------------------------------


def test_manual_rev_accepts_the_next_numeric_rev():
    """⚠️ **基本形状**：手动指定「下一个」⇒ 放行（⇒ ⇒ ⇒ 允许跳号）。"""
    assert (
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="2",
        )
        == "2"
    )


def test_manual_rev_allows_skipping_numbers():
    """⚠️ **允许跳号**（自定口径 2）⇒ ⇒ ⇒ 手动指定 `5` 可以。"""
    assert (
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="5",
        )
        == "5"
    )


def test_manual_rev_rejects_an_already_used_code():
    """⚠️ **不允许重复** ⇒ ⇒ ⇒ 409 `VERSION_CODE_NOT_IN_SEQUENCE`。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "2",
            ["1", "2"],
            version_purpose="ISSUED_FOR_USE",
            requested="2",
        )


def test_manual_rev_rejects_going_backwards():
    """⚠️ **不允许回退**（自定口径 2）⇒ ⇒ ⇒ 当前 `2` 时不许指定 `1`。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "2",
            ["1", "2"],
            version_purpose="ISSUED_FOR_USE",
            requested="1",
        )


def test_manual_rev_rejects_empty_string():
    """⚠️ 空 ⇒ ⇒ ⇒ 409 `VERSION_CODE_INVALID`（语法层）。"""
    with pytest.raises(InvalidRevCodeError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="   ",
        )


def test_manual_rev_rejects_garbage_shape():
    """⚠️ 不合法形状 ⇒ ⇒ ⇒ 409 `VERSION_CODE_INVALID`（**不是**「不在序列」）。"""
    with pytest.raises(InvalidRevCodeError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="rev-7",
        )


def test_manual_rev_rejects_multi_letter_alpha_code():
    """⚠️ 字母段**只能单字母**（`AB` 非法）⇒ ⇒ ⇒ 语法错。"""
    with pytest.raises(InvalidRevCodeError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INTERNAL_REVIEW",
            requested="AB",
        )


def test_manual_rev_rejects_numeric_code_for_development_purpose():
    """⚠️ **段必须与目的匹配**（自定口径 1）⇒ 开发类目的不许填纯数字。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INTERNAL_REVIEW",
            requested="2",
        )


def test_manual_rev_rejects_alpha_code_for_formal_purpose():
    """⚠️ 反向：正式类目的不许填字母。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="C",
        )


def test_manual_rev_accepts_alpha_code_for_development_purpose():
    """⚠️ 开发类目的 + 字母段 ⇒ 放行（可手动指定 `C` 跳过 `B`）。"""
    assert (
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INTERNAL_REVIEW",
            requested="C",
        )
        == "C"
    )


def test_information_only_requires_the_info_marker():
    """⚠️ 信息参考目的 ⇒ 版本代码**必须带 `-INFO`**。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INFORMATION_ONLY",
            requested="2",
        )


def test_information_only_must_not_change_the_base_rev():
    """⚠️ 信息参考「不改变版本号」⇒ base 必须等于当前版本。"""
    assert (
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INFORMATION_ONLY",
            requested="1-INFO",
        )
        == "1-INFO"
    )
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="INFORMATION_ONLY",
            requested="2-INFO",
        )


def test_manual_rev_rejects_special_suffix_when_project_has_none():
    """⚠️ 项目**没配**特殊后缀 ⇒ 带后缀的写法不被接受
    （`1R` 会被解析成「数字 + 尾字母」⇒ 与正式类的「纯数字」判据冲突 ⇒ 拒）。"""
    with pytest.raises(RevNotInSequenceError):
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="1R",
        )


def test_manual_rev_accepts_configured_special_suffix():
    """⚠️ 项目配了 `R` ⇒ `1R` 放行。"""
    assert (
        validate_manual_rev(
            "1",
            ["1"],
            version_purpose="ISSUED_FOR_USE",
            requested="2R",
            special_suffixes=("R",),
        )
        == "2R"
    )
