"""版本序列计算（**纯函数** · 零 `app.*` import）。

本模块回答一个问题：**给定「当前 rev」+「全部历史 rev」+「本次版本目的」，下一个 rev 是什么？**

规格来源：SUP-004 `spec/版本与版次管理增补规格说明书.md` §3.1（版本代码定义）·
§3.2（版本生成规则）· §3.3.10.8（版本目的），外部标准 REF-STD-0038
《Revision Sequence Standard》（Alpha → 数字 → As-built 的两段性）。

## 为什么是纯函数

① **可测**：不需要 DB、不需要 session ⇒ 单测直接喂字符串 ⇒ 快；
② **无分层边**：不 import 任何 `app.*` ⇒ 不触 `tests/architecture/test_imports.py`
   的分层棘轮；
③ **唯一产出者**：rev 的**算法**只在这里，service 层只负责取数与写库
   ⇒ ⇒ ⇒ 将来新增第二条创建路径（今天只有 `ChangeNoticeService.create_change_notice`
   一条）时**必须复用本模块** ⇒ ⇒ ⇒ 别把序列器抄进某一条路径里。

## rev 语法（PCS 口径）

```
rev        := stage_code [info_marker]
stage_code := ALPHA | NUM | NUM ALPHA
ALPHA      := A, B, C, D, …            开发段（字母）
NUM        := 1, 2, 3, …              正式段（纯数字）
NUM ALPHA  := 1A, 2A, 1B, …           正式版 + Alpha 后缀（后缀检查）
info_marker := -INFO                   信息参考版（不消费正式版号）
特殊后缀     := R（项目级配置）⇒ AR / 1R / 1AR
```

⚠️ **`'0'` 不是 rev，是「草稿位」**（PCS 的 `current_rev='0'` 表示**还没发过版**）
⇒ ⇒ ⇒ 开发段的首版是 `A`（**不是** `0A`）⇒ ⇒ ⇒ SUP-004 §3.2 的「0 → 0A」
这条形状在 PCS 里**不可达**（PCS 没有 Rev 0 · 正式版从 1 起 · 裁决 D-3）。

⚠️ **三个 PCS 专有决定**（与外部标准/SUP-004 的差异 · 已登记 SPEC 修订）：

1. **正式版从 `'1'` 起** ⇒ 标准的 `Rev 0`（IFC 保留位）在 PCS 里**不存在**
   ⇒ 因为 PCS 用 `current_rev = '0'` 表示「还没发过版」（**草稿位**）——
   已上线语义 ⇒ 不改（用户 2026-12-07 裁决 D-3）；
2. **`AS_BUILT` 走普通数字 rev** ⇒ REF-STD-038 的 as-built 行明写 rev 是
   "One numerical rev higher than last"（**数字**）⇒ ⇒ ⇒ 不用 SUP-004 §3.1 的
   `AS-BUILT` 字符串码（两者不一致 · 登记 SPEC 修订）；
3. **`INFORMATION_ONLY` 用 `-INFO` 标记** ⇒ SUP-004 §3.2 说信息参考
   「**不改变版本号**」⇒ 但 PCS 的「当前版本」靠 `rev == current_rev` 定位
   ⇒ ⇒ ⇒ **两行同 rev 会让当前版本定位出 500** ⇒ ⇒ ⇒ 取「唯一 + 可辨」。

## 字母段为什么能续到 D

SUP-004 §3.1 的 `codes` 列了 `["A","B","C"]`，但**同文件** §3.2 的递增表写着
「C → **D** 或 0」⇒ ⇒ ⇒ `D` 是规格自己点名的续位 ⇒ ⇒ ⇒ 字母段按
`A…Z` 顺序递增（`codes` 视为**初始**三个）。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

__all__ = [
    "ALPHA_PURPOSES",
    "FORMAL_PURPOSES",
    "INFO_MARKER",
    "InvalidRevCodeError",
    "RevCode",
    "RevNotInSequenceError",
    "RevisionSequenceError",
    "is_alpha_purpose",
    "next_rev",
    "parse_rev",
    "validate_manual_rev",
]


#: 开发段（Alpha）版本目的 —— 对应 SUP-004 §3.3.10.8 的
#: `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` / `CUSTOMER_REVIEW` /
#: `RE_CUSTOMER_REVIEW`（适用版本类型 A/B/C、0A/1A）。
ALPHA_PURPOSES = frozenset(
    {
        "INTER_DISCIPLINE_CHECK",
        "INTERNAL_REVIEW",
        "CUSTOMER_REVIEW",
        "RE_CUSTOMER_REVIEW",
    }
)

#: 正式段版本目的 —— SUP-004 §3.3.10.8 的 `ISSUED_FOR_*`。
#:
#: ⚠️ **`ISSUED_FOR_CHANGE` 不在那张表里**（变更单用途）⇒ ⇒ ⇒ 本模块把它
#: 归到**正式段**（变更单 = 一次正式发布）⇒ 与 `ChangeNoticeService` 的用法一致。
FORMAL_PURPOSES = frozenset(
    {
        "ISSUED_FOR_DESIGN",
        "ISSUED_FOR_PURCHASE",
        "ISSUED_FOR_CONSTRUCTION",
        "ISSUED_FOR_USE",
        "ISSUED_FOR_BID",
        "ISSUED_FOR_CHANGE",
    }
)

#: 竣工版目的（走**普通数字 rev** · 见模块 docstring 的第 2 条）。
AS_BUILT_PURPOSE = "AS_BUILT"

#: 信息参考目的（rev 加 `-INFO` 标记 · 见模块 docstring 的第 3 条）。
INFORMATION_ONLY_PURPOSE = "INFORMATION_ONLY"

#: 作废目的（**不产生版本行** · 用户 2026-12-07 裁决 D-1）。
VOID_PURPOSE = "VOID"

#: 信息参考版的 rev 标记。
INFO_MARKER = "-INFO"

#: 开发段字母表（`A` 起顺序递增；`Z` 之后溢出 ⇒ 报错）。
ALPHA_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class RevisionSequenceError(ValueError):
    """rev 序列算不出来（目的非法 / 字母段溢出 / rev 串无法解析）。"""


class InvalidRevCodeError(RevisionSequenceError):
    """手动指定的版本代码**语法非法**（⇒ 409 `VERSION_CODE_INVALID`）。"""


class RevNotInSequenceError(RevisionSequenceError):
    """手动指定的版本代码**不在有效序列内**（⇒ 409 `VERSION_CODE_NOT_IN_SEQUENCE`）。"""


@dataclass(frozen=True)
class RevCode:
    """一个 rev 串的解析结果。"""

    raw: str
    #: `"ALPHA"`（纯字母）· `"NUM"`（纯数字）· `"NUM_ALPHA"`（数字 + 字母）
    stage: str
    #: 数字段的数值（`NUM` / `NUM_ALPHA` 有；`ALPHA` 无）
    numeric: int | None
    #: 字母段（`ALPHA` = 整串；`NUM_ALPHA` = 尾字母）
    alpha: str | None
    #: 特殊后缀（如 `"R"`）
    special: str | None
    #: 是否信息参考版
    info: bool


def parse_rev(rev: str, *, special_suffixes: Sequence[str] = ()) -> RevCode:
    """把 rev 串解析成结构。

    ⚠️ **解析失败不抛**（历史数据可能是任何形状）⇒ 用 `stage="UNKNOWN"` 返回
    ⇒ 调用方（`next_rev`）把它当「不认识 ⇒ 当作没有版本」处理。
    """
    raw = rev or ""
    info = raw.endswith(INFO_MARKER)
    body = raw[: -len(INFO_MARKER)] if info else raw

    special: str | None = None
    for suffix in sorted((s for s in special_suffixes if s), key=len, reverse=True):
        if suffix and body.endswith(suffix) and len(body) > len(suffix):
            special = suffix
            body = body[: -len(suffix)]
            break

    if body.isdigit():
        return RevCode(raw, "NUM", int(body), None, special, info)
    if body and body.isalpha() and body.isupper():
        return RevCode(raw, "ALPHA", None, body, special, info)
    # 数字 + 尾字母（`1A`）：只允许**一个**尾字母（`1AB` 不是合法形状）
    if body and body[:-1].isdigit() and body[-1].isalpha() and body[-1].isupper():
        return RevCode(raw, "NUM_ALPHA", int(body[:-1]), body[-1], special, info)
    return RevCode(raw, "UNKNOWN", None, None, special, info)


def is_alpha_purpose(version_purpose: str) -> bool:
    """该版本目的属于**开发段**（Alpha）。"""
    return version_purpose in ALPHA_PURPOSES


def _next_alpha_letter(letter: str) -> str:
    """字母段的下一个字母（`A` → `B`）；溢出 ⇒ 报错。"""
    idx = ALPHA_LETTERS.index(letter)
    if idx + 1 >= len(ALPHA_LETTERS):
        raise RevisionSequenceError(
            f"开发段字母版已用尽（当前 {letter}）⇒ 无法再递增"
        )
    return ALPHA_LETTERS[idx + 1]


def _numeric_high_water(existing_revs: Iterable[str], *, special_suffixes: Sequence[str]) -> int:
    """全部历史版本里的**数字高水位**（0 ⇒ 还没有正式版）。

    ⚠️ **按 base 算**（`1A` / `1R` / `1-INFO` 的 base 都是 1）⇒ ⇒ ⇒
    正式版的下一个号不会被后缀版吃掉。
    ⚠️ **信息参考版不消费正式版号** ⇒ 排除 `info=True` 的行。
    """
    high = 0
    for rev in existing_revs:
        code = parse_rev(rev, special_suffixes=special_suffixes)
        if code.info or code.numeric is None:
            continue
        high = max(high, code.numeric)
    return high


def next_rev(
    current_rev: str,
    existing_revs: Sequence[str],
    *,
    version_purpose: str,
    special_suffixes: Sequence[str] = (),
) -> str:
    """算下一个 rev。

    Args:
        current_rev: 交付物当前的 rev（`'0'` = **草稿位** = 还没发过版）。
        existing_revs: 该交付物**全部**历史版本行的 rev（算数字高水位用）。
        version_purpose: 本次签发的版本目的（13 值词表之一）。
        special_suffixes: 项目级特殊后缀（如 `["R"]`）。

    Raises:
        RevisionSequenceError: 目的为 `VOID`（D-1：作废不产版）或字母段溢出。
    """
    if version_purpose == VOID_PURPOSE:
        raise RevisionSequenceError(
            "作废（VOID）不产生版本行 ⇒ 走作废路径（cancel）而不是签发（issue）"
        )

    current = parse_rev(current_rev, special_suffixes=special_suffixes)

    # ---- 信息参考版：rev 号不变，只加标记 --------------------------------
    if version_purpose == INFORMATION_ONLY_PURPOSE:
        base = current_rev or "0"
        if base.endswith(INFO_MARKER):
            base = base[: -len(INFO_MARKER)]
        return f"{base}{INFO_MARKER}"

    # ---- 开发段（Alpha）---------------------------------------------------
    if is_alpha_purpose(version_purpose):
        if current.stage == "ALPHA":
            stage_code = _next_alpha_letter(current.alpha or "A")
        elif current.stage == "NUM_ALPHA":
            stage_code = f"{current.numeric}{_next_alpha_letter(current.alpha or 'A')}"
        elif current.stage == "NUM" and current.numeric > 0:
            # 正式版之后的内部检查 ⇒ 数字 + Alpha 后缀（§3.2「0 → 0A」的形状）
            stage_code = f"{current.numeric}A"
        else:
            # ⚠️ **`current_rev == '0'` 是 PCS 的「草稿位」**（还没发过版）
            # ⇒ ⇒ ⇒ 开发段的**首版**是 `A`（**不是** `0A`）
            # ⇒ ⇒ ⇒ `0A` 是 SUP-004 §3.2 的「Rev 0 之后」形状，而 PCS
            # ⇒ ⇒ ⇒ **没有** Rev 0（正式版从 1 起 · 用户 2026-12-07 裁决 D-3）
            # ⇒ ⇒ ⇒ 所以「0A」这条形状在 PCS 里**不可达**。
            stage_code = "A"
        return _with_special(stage_code, special_suffixes)

    # ---- 正式段 / 竣工版 ---------------------------------------------------
    # ⚠️ AS_BUILT 与正式段同规则（REF-STD-038：as-built = 数字 +1）
    # ⚠️ 未知目的也走这里（与旧行为一致：数字 +1）
    stage_code = str(_numeric_high_water(existing_revs, special_suffixes=special_suffixes) + 1)
    return _with_special(stage_code, special_suffixes)


def _with_special(stage_code: str, special_suffixes: Sequence[str]) -> str:
    """给 stage_code 挂上项目级特殊后缀（多个时取**第一个**）。"""
    for suffix in special_suffixes:
        if suffix:
            return f"{stage_code}{suffix}"
    return stage_code


# ---------------------------------------------------------------------------
# 版本代码校验器（SUP-004 §3.2「手动指定」+ §5.1「版本代码校验器」）
# ---------------------------------------------------------------------------
#
# ⚠️ **口径是本批自定的**（SPEC 只写「必须在有效序列内」⇒ 没给判据）⇒
# ⇒ ⇒ ⇒ 我裁三条（其余一切据此实现）：
#
# 1. **段必须与版本目的匹配** —— 开发类目的 ⇒ 字母段（`A`/`B`/`1A`）；
#    正式类 / 竣工类目的 ⇒ **纯数字段**；信息参考目的 ⇒ 必须带 `-INFO`
#    且 base **等于当前版本**（SPEC §3.2：信息参考「不改变版本号」）；
# 2. **允许跳号，不允许重复或回退** —— 数字段 ≥ 下一个可用号；
#    字母段 ≥ 自动序列的下一个字母（⇒ 可手动指定 `C` 跳过 `B`）；
# 3. **特殊后缀必须与项目配置一致** —— 项目配了 `["R"]` ⇒ 手动代码要带 `R`
#    （解析时后缀已被剥离 ⇒ 段判据自动兜住这条）⇒ 没配 ⇒ 带后缀的写法
#    会被当成 `1X`（数字+尾字母）⇒ 与正式类目的「纯数字段」判据冲突 ⇒ 被拒。


def validate_manual_rev(
    current_rev: str,
    existing_revs: Sequence[str],
    *,
    version_purpose: str,
    requested: str,
    special_suffixes: Sequence[str] = (),
) -> str:
    """校验**手动指定**的版本代码，返回校验后的值（去掉首尾空白）。

    Args:
        current_rev: 交付物当前的 rev（`'0'` = 草稿位 = 还没发过版）。
        existing_revs: 该交付物**全部**历史版本行的 rev。
        version_purpose: 本次签发的版本目的（13 值词表之一）。
        requested: 用户手动指定的版本代码。
        special_suffixes: 项目级特殊后缀（如 `["R"]`）。

    Raises:
        InvalidRevCodeError: 语法非法（空 / 不是合法形状 / 字母段不是单字母）。
        RevNotInSequenceError: 不在有效序列内（已用 / 段与目的不符 / 回退）。

    ⚠️ **本函数是纯函数**（不碰 DB）⇒ ⇒ ⇒ 与 `next_rev` 同层 ⇒ ⇒ ⇒
    service 层只负责取数 + 把异常翻译成错误码。
    """
    raw = (requested or "").strip()
    if not raw:
        raise InvalidRevCodeError("版本代码不能为空")

    code = parse_rev(raw, special_suffixes=special_suffixes)
    if code.stage == "UNKNOWN":
        raise InvalidRevCodeError(
            f"版本代码 {raw!r} 不是合法的版本代码形状"
            "（合法形状：1 / 2 / A / B / 1A / 1-INFO）"
        )

    used = set(existing_revs) | {current_rev or ""}
    if raw in used:
        raise RevNotInSequenceError(f"版本代码 {raw} 已被使用")

    cur = current_rev or ""
    cur_base = cur[: -len(INFO_MARKER)] if cur.endswith(INFO_MARKER) else cur

    # ---- 段 ↔ 目的 ------------------------------------------------------
    if version_purpose == INFORMATION_ONLY_PURPOSE:
        if not code.info:
            raise RevNotInSequenceError(
                f"信息参考版的版本代码必须带 {INFO_MARKER} 标记"
            )
        if raw[: -len(INFO_MARKER)] != cur_base:
            raise RevNotInSequenceError(
                f"信息参考版不改变版本号 ⇒ 版本代码必须是 {cur_base}{INFO_MARKER}"
            )
        return raw

    if is_alpha_purpose(version_purpose):
        if code.stage not in ("ALPHA", "NUM_ALPHA"):
            raise RevNotInSequenceError(
                "开发类版本目的（A/B/C 字母版）必须使用字母版版本代码"
            )
        if code.stage == "ALPHA" and len(code.alpha or "") != 1:
            raise InvalidRevCodeError(
                f"字母版版本代码只能是单个字母（收到 {raw!r}）"
            )
    elif code.stage != "NUM":
        raise RevNotInSequenceError(
            "正式类 / 竣工类版本目的必须使用纯数字版本代码"
        )

    # ---- 不早于自动序列的下一个 ------------------------------------------
    high = _numeric_high_water(existing_revs, special_suffixes=special_suffixes)
    auto = next_rev(
        cur,
        existing_revs,
        version_purpose=version_purpose,
        special_suffixes=special_suffixes,
    )
    auto_code = parse_rev(auto, special_suffixes=special_suffixes)

    if code.stage == "NUM":
        # ⚠️ **带特殊后缀的**（如 `1R`）的 base = 当前正式号 ⇒ 允许等于高水位
        # ⇒ ⇒ ⇒ 无后缀的纯数字必须**严格大于**高水位（否则会撞已有正式版）
        floor = high if code.special else high + 1
        if (code.numeric or 0) < floor:
            raise RevNotInSequenceError(
                f"版本代码 {raw} 早于下一个可用版本号 {floor}"
            )
        return raw

    if code.stage == "ALPHA":
        if (code.alpha or "") not in ALPHA_LETTERS:
            raise InvalidRevCodeError(
                f"字母版版本代码 {raw!r} 不是有效的开发段字母"
            )
        auto_alpha = auto_code.alpha if auto_code.alpha else "A"
        if auto_alpha not in ALPHA_LETTERS:
            auto_alpha = "A"
        if ALPHA_LETTERS.index(code.alpha or "A") < ALPHA_LETTERS.index(auto_alpha):
            raise RevNotInSequenceError(
                f"版本代码 {raw} 早于下一个可用开发段版本 {auto}"
            )
        return raw

    # NUM_ALPHA（`1A` / `2B` …）
    if (code.alpha or "") not in ALPHA_LETTERS:
        raise InvalidRevCodeError(
            f"版本代码 {raw!r} 的字母后缀不是有效的开发段字母"
        )
    if (code.numeric or 0) < high:
        raise RevNotInSequenceError(
            f"版本代码 {raw} 的数字段早于最后一个正式版本号 {high}"
        )
    auto_alpha = auto_code.alpha if auto_code.alpha else "A"
    if auto_alpha not in ALPHA_LETTERS:
        auto_alpha = "A"
    if ALPHA_LETTERS.index(code.alpha or "A") < ALPHA_LETTERS.index(auto_alpha):
        raise RevNotInSequenceError(
            f"版本代码 {raw} 的字母后缀早于下一个可用开发段版本 {auto}"
        )
    return raw
