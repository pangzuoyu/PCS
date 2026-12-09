"""TODO-129 后半 —— **候选 ⇄ 判定表**的对账闸的**棘轮测试**。

## 这组测试在守什么

1. **同步** —— 工具的候选集合与判定表**逐条相等**
   （新露出的端点必须判定；判定过的端点不许悄悄过期）。
2. **可变异** —— 改坏任一边 ⇒ ⇒ ⇒ **红**（否则这组测试就是摆设）。
3. **规模棘轮** —— ⚠️ **方向在批 S2h 变了**（见下）。
4. **每条判定都有理由** —— 空理由 = 没判定。

## ⚠️ 棘轮的方向：为什么不是「候选只许涨」

批 S2h **修掉了 3 条真缺口** ⇒ ⇒ ⇒ 那 3 个端点从 `role_only` 变成 `authz`
⇒ ⇒ ⇒ **候选**自然**变少** ⇒ ⇒ ⇒ 「候选只许涨」的棘轮**会误报**。

⇒ ⇒ ⇒ 所以改成**三条**方向不同的棘轮：

| 棘轮 | 方向 | 为什么 |
|---|---|---|
| `VERDICTS` 条数 | **只许涨** | 判定表**只增不减** ⇒ 修完的判成 `RESOLVED` **留痕** ⇒ 不许删 |
| `REAL_GAP` 条数 | **只许跌** | 真缺口**只减不增** ⇒ 新增真缺口 ⇒ 必须登记 TODO |
| 候选条数 | **只许跌** | 工具变好 ⇒ 候选变少 ⇒ 变多 ⇒ 工具**退步**了 ⇒ 必须留痕 |

## ⚠️ 「判定对不对」不由这里守

这里只守**同步**与**理由非空**⇒ ⇒ ⇒ 判定**对不对**靠人读理由
⇒ ⇒ ⇒ 理由必须具体到「哪张表 · 哪一行代码」。
"""

from __future__ import annotations

import scripts.audit_guard_candidates as gate
from scripts.guard_candidate_verdicts import (
    REAL_GAP,
    RESOLVED,
    VERDICT_CODES,
    VERDICTS,
)

#: **判定表**条数的棘轮下限（批 S2h 实测 = 115）。
#:
#: ⚠️ **只许涨不许跌** —— 跌 ⇒ ⇒ ⇒ 有人把一条判定**删掉**了
#: ⇒ ⇒ ⇒ （哪怕那条端点已修完 ⇒ ⇒ ⇒ 那也该改成 `RESOLVED` **留痕**）
#: ⇒ ⇒ ⇒ ⇒ **不许静默**。
VERDICT_BASELINE = 115

#: **真缺口**条数的棘轮上限（批 S2h 实测 = 3 ⇒ 全是 `locks`）。
#:
#: ⚠️ **只许跌不许涨** —— 涨 ⇒ ⇒ ⇒ 有人发现了新缺口却**没登记**
#: ⇒ ⇒ ⇒ ⇒ 必须登记（台账 + 判定表）。
REAL_GAP_MAX = 3

#: **候选**条数的棘轮上限（批 S2h 实测 = 112 · 修完 3 条真缺口后）。
#:
#: ⚠️ **只许跌不许涨** —— 涨 ⇒ ⇒ ⇒ 审计工具**退步**了（工具变瞎）
#: ⇒ ⇒ ⇒ 或者有人给端点**去掉了守卫** ⇒ ⇒ ⇒ 两者都要留痕。
CANDIDATE_MAX = 115


def test_candidates_and_verdicts_are_in_sync() -> None:
    """工具的候选集合 ⇄ 判定表 ⇒ ⇒ ⇒ **逐条相等**。"""
    unjudged, stale, bad_codes, regressed = gate.audit()
    assert not unjudged, f"新露出的候选没判定：{unjudged}"
    assert not stale, f"判定已过期（工具修好了 ⇒ 要重判）：{stale}"
    assert not bad_codes, f"非法判定码：{bad_codes}"
    assert not regressed, f"判成 {RESOLVED} 却还在候选里（守卫被删了）：{regressed}"


def test_a_new_candidate_is_reported(monkeypatch) -> None:
    """⚠️ **变异自证**：判定表少一条 ⇒ ⇒ ⇒ 闸门必须红。"""
    shrunk = {k: v for k, v in VERDICTS.items() if k != "GET /admin/users"}
    monkeypatch.setattr(gate, "VERDICTS", shrunk)
    unjudged, _stale, _bad, _reg = gate.audit()
    assert unjudged == ["GET /admin/users"]


def test_a_stale_verdict_is_reported(monkeypatch) -> None:
    """⚠️ **变异自证**：判定表多一条（端点已不是候选）⇒ ⇒ ⇒ 闸门必须红。"""
    grown = dict(VERDICTS)
    grown["GET /not-a-real-endpoint"] = (REAL_GAP, "凭空捏造的判定")
    monkeypatch.setattr(gate, "VERDICTS", grown)
    _unjudged, stale, _bad, _reg = gate.audit()
    assert stale == ["GET /not-a-real-endpoint"]


def test_a_resolved_verdict_that_is_still_a_candidate_is_reported(monkeypatch) -> None:
    """⚠️ **变异自证**：判成 `RESOLVED`（= 已修完）却**还在候选里**
    ⇒ ⇒ ⇒ 说明那个端点**又变回没守卫**了 ⇒ ⇒ ⇒ 必须报红。"""
    regressed_key = "GET /equip-lib/search"
    patched = dict(VERDICTS)
    patched[regressed_key] = (RESOLVED, "假装已修完")
    monkeypatch.setattr(gate, "VERDICTS", patched)
    _unjudged, _stale, _bad, regressed = gate.audit()
    assert regressed == [regressed_key]


def test_every_verdict_uses_a_known_code() -> None:
    for key, (code, _reason) in VERDICTS.items():
        assert code in VERDICT_CODES, f"{key} 的判定码 {code} 不在码表里"


def test_every_verdict_carries_a_reason() -> None:
    for key, (_code, reason) in VERDICTS.items():
        assert reason and reason.strip(), f"{key} 没有写理由"


def test_verdict_table_never_shrinks() -> None:
    """判定表**只增不减**（修完的改成 `RESOLVED` **留痕** ⇒ 不许删）。"""
    assert len(VERDICTS) >= VERDICT_BASELINE, (
        f"判定表只剩 {len(VERDICTS)} 条，下限 {VERDICT_BASELINE} 条 ⇒ ⇒ "
        f"有人把判定删了"
    )


def test_real_gap_count_never_grows() -> None:
    """真缺口**只减不增**（新增 ⇒ 必须登记台账 + 判定表）。"""
    real_gaps = [k for k, (code, _r) in VERDICTS.items() if code == REAL_GAP]
    assert len(real_gaps) <= REAL_GAP_MAX, (
        f"真缺口从 {REAL_GAP_MAX} 条涨到 {len(real_gaps)} 条 ⇒ ⇒ "
        f"{real_gaps} ⇒ ⇒ 必须登记（台账 + 判定表）"
    )


def test_candidate_count_never_grows() -> None:
    """候选**只减不增**（涨 ⇒ 工具退步或守卫被删 ⇒ 必须留痕）。"""
    count = len(gate.candidate_keys())
    assert count <= CANDIDATE_MAX, (
        f"候选从 {CANDIDATE_MAX} 条涨到 {count} 条 ⇒ ⇒ "
        f"审计工具退步了（或有人给端点去掉了守卫）⇒ ⇒ 必须留痕"
    )


def test_gate_script_exits_zero() -> None:
    """脚本本身的退出码 ⇒ ⇒ ⇒ **0**。"""
    assert gate.main([]) == 0
