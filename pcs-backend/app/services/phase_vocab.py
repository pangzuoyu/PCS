"""相态词表（**单一真源** · 批 L · TODO-263 · 裁决 L-D2「额外允许中文」）。

## 为什么要有这个模块

批 K 修掉了「Excel **合法**文件被 SIM-V04 判非法」（bug-2307）⇒ 把相态归一
**提到了解析层** ⇒ ⇒ ⇒ 但**词表本身**写在**两个地方**：

| 层 | 位置 | 归一后的行为 |
|---|---|---|
| 解析层 | `app/services/excel_parser.py::_EXCEL_PHASE_LETTERS` | 认不出 ⇒ **原样保留** |
| 落库层 | `app/services/import_service.py::_phase_norm` | 认不出 ⇒ `None` + `raw_phase` |

⇒ ⇒ ⇒ **两处漂移过一次**（解析层归一、落库层不归一 ⇒ 「预览显示 `LIQUID`」
而「报告说 `L` 非法」⇒ **光看预览看不出矛盾**）。

⇒ 本模块是**唯一**的词表 ⇒ ⇒ ⇒ 两层都从这里取 ⇒ ⇒ ⇒ 改一次两边同时生效。

## 词表内容（批 L · 裁决 L-D2「额外允许中文」）

| 写法 | 归一后 |
|---|---|
| `L` / `LIQUID` / **`液相`** | `LIQUID` |
| `V` / `VAPOR` / **`气相`** | `VAPOR` |
| `S` / `SOLID` / **`固相`** | `SOLID` |

⚠️ **`M` / `MIXED` 故意不在词表内** ⇒ 归一结果 `None`
⇒ 理由：Excel **没有两相组成列** ⇒ ⇒ ⇒ 混相**无法用 Excel 表达**
⇒ ⇒ ⇒ 显式报错（用户看得见），**不静默丢**。

## 「认不出怎么办」是**两层各自**的策略（不是本模块的事）

本模块只回答「**这个词在不在词表内**、归一成什么」⇒ ⇒ ⇒

- **解析层**（Excel）：不在词表 ⇒ **原样保留** ⇒ ⇒ ⇒ 落库层还能把它记成
  `raw_phase`（用户看得见「你的相态没认出来」）；
- **落库层**（PRO/II + Excel 共用）：不在词表 ⇒ `None` + `raw_phase` + 警告。

⚠️ 中文写法**必须**在**解析层**就归一 ⇒ ⇒ ⇒ 否则 `raw_phase` 里会出现
「气相」这种**其实合法**的值 ⇒ ⇒ ⇒ 用户看到「没认出来」却根本没错。
"""

from __future__ import annotations

from app.models.enums import StreamPhase

#: 相态词表：归一前的写法 ⇒ `StreamPhase` 的**词**。
#:
#: ⚠️ key 必须是**归一后**的形式（`strip()` + `upper()`）⇒ ⇒ ⇒
#: 中文不受 `upper()` 影响 ⇒ 原样作 key。
#: ⚠️ value **必须**是 `StreamPhase` 的 `.value`（不是枚举成员本身）⇒
#: ⇒ ⇒ 有测试锁住这条（见 `tests/services/test_phase_vocab.py`）。
PHASE_VOCABULARY: dict[str, str] = {
    # 字母（Excel 模板规定的写法）
    "L": StreamPhase.LIQUID.value,
    "V": StreamPhase.VAPOR.value,
    "S": StreamPhase.SOLID.value,
    # 英文枚举词（PRO/II / 手填）
    "LIQUID": StreamPhase.LIQUID.value,
    "VAPOR": StreamPhase.VAPOR.value,
    "SOLID": StreamPhase.SOLID.value,
    # 中文（批 L · 裁决 L-D2）
    "液相": StreamPhase.LIQUID.value,
    "气相": StreamPhase.VAPOR.value,
    "固相": StreamPhase.SOLID.value,
}

#: 词表里**故意没有**的写法（显式记录 ⇒ 免得后人「顺手补上」）。
#:
#: ⚠️ `M` / `MIXED` ⇒ Excel **没有两相组成列** ⇒ 混相无法用 Excel 表达
#: ⇒ ⇒ ⇒ 归一 ⇒ `None`（落库层显式报错，不静默丢）。
OUT_OF_VOCABULARY_KNOWN: frozenset[str] = frozenset({"M", "MIXED"})


def normalize_phase(raw: str | None) -> str | None:
    """相态写法 ⇒ `StreamPhase` 的词；**不在词表内 ⇒ `None`**。

    Args:
        raw: 原始写法（`None` / 空 ⇒ `None`）。

    Returns:
        `StreamPhase` 的词（`"LIQUID"` / `"VAPOR"` / `"SOLID"`）或 `None`。
    """
    if not raw:
        return None
    return PHASE_VOCABULARY.get(raw.strip().upper())


__all__ = [
    "OUT_OF_VOCABULARY_KNOWN",
    "PHASE_VOCABULARY",
    "normalize_phase",
]
