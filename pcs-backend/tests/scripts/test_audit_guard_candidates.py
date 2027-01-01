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

#: **判定表**条数的棘轮下限（**裁决实施批 E 实测 = 121** · 批 A1 是 116）。
#:
#: ⚠️ **只许涨不许跌** —— 跌 ⇒ ⇒ ⇒ 有人把一条判定**删掉**了
#: ⇒ ⇒ ⇒ （哪怕那条端点已修完 ⇒ ⇒ ⇒ 那也该改成 `RESOLVED` **留痕**）
#: ⇒ ⇒ ⇒ ⇒ **不许静默**。
#:
#: ⚠️ **批 E 的 +5 是「新端点」而不是「判定被删」** —— 模板治理面
#: （`POST /project-templates` + `/{id}/{submit|approve|publish|obsolete}`）
#: ⇒ ⇒ ⇒ 全是**全局**模板端点（SYSTEM_ADMIN 一人全权 · E3）⇒ ⇒ ⇒ 判成
#: `NO_GUARD_NEEDED` ⇒ ⇒ ⇒ **有角色闸、无项目归属守卫** ⇒ ⇒ ⇒ 于是是候选
#: ⇒ ⇒ ⇒ 判定表 116 → **121**。
#:
#: ⚠️ **模板/配置资产批的 +4**：`GET /config/assets/{asset_id}`、
#: `POST /config/assets/{asset_id}/reject`、`GET /config/templates`、
#: `POST /config/templates/upload` ⇒ ⇒ 全局配置/模板面 ⇒ 判 `NO_GUARD_NEEDED`
#: ⇒ ⇒ ⇒ 判定表 121 → **125**。
#:
#: ⚠️ **Worley 16.3 补齐批的 +5**：`POST /psv/as1210-as1797/calculate`、
#: `POST /psychro/natural-gas-water-content/calculate`、
#: `POST /psychro/hydrate-inhibition/inverse/calculate`、
#: `POST /pump/sizing-summary`、`POST /vessel/vertical-two-phase-separator/sizing`
#: ⇒ 纯计算不落库 ⇒ 判成 `NO_GUARD_NEEDED` ⇒ 判定表 125 → **130**。
#: ⚠️ 仪表盘工作区切换器批（+1）：`GET /workspaces/accessible`（用户作用域）
#: ⇒ 判成 `NO_GUARD_NEEDED` ⇒ 判定表 131 → **132**。
VERDICT_BASELINE = 138

#: **真缺口**条数的棘轮上限（**批 S2i 实测 = 0** · 批 S2h 是 3 ⇒ 全是 `locks`
#: ⇒ ⇒ ⇒ 批 S2i 修完 ⇒ ⇒ ⇒ **归零** ⇒ ⇒ ⇒ 将来涨 1 条就是**新缺口**）。
#:
#: ⚠️ **只许跌不许涨** —— 涨 ⇒ ⇒ ⇒ 有人发现了新缺口却**没登记**
#: ⇒ ⇒ ⇒ ⇒ 必须登记（台账 + 判定表）。
REAL_GAP_MAX = 0

#: **候选**条数的棘轮上限（**裁决实施批 E 实测 = 111** · 批 A1 是 106
#: ⇒ ⇒ ⇒ 批 S2m 修好「类方法里的守卫」盲区 + 收紧 `report/styles` 读面
#: ⇒ ⇒ ⇒ `styles` 族 **4** 条从候选里出去 ⇒ ⇒ ⇒ **-4**）。
#:
#: ⚠️ **只许跌不许涨** —— 涨 ⇒ ⇒ ⇒ 审计工具**退步**了（工具变瞎）
#: ⇒ ⇒ ⇒ 或者有人给端点**去掉了守卫** ⇒ ⇒ ⇒ 两者都要留痕。
#:
#: ⚠️ **批 A1 的 +1 是「新端点」而不是「守卫被删」** —— 新增
#: `PUT /admin/users/{user_id}/roles`（全局账号面 ⇒ 判成
#: `NO_GUARD_NEEDED` · 见 `scripts/guard_candidate_verdicts.py`）
#: ⇒ ⇒ ⇒ 它**有**角色闸、只是**没有项目归属守卫** ⇒ ⇒ ⇒ 于是它是候选
#: ⇒ ⇒ ⇒ 候选 105 → **106** ⇒ ⇒ ⇒ **留痕**（不是工具退步）。
#:
#: ⚠️ **批 E 的 +5 同样是「新端点」** —— 模板治理面 5 个端点
#: （`POST /project-templates` + 4 个转移端点）⇒ ⇒ ⇒ **全局**模板
#: ⇒ ⇒ ⇒ 判成 `NO_GUARD_NEEDED`（同 `GET /project-templates`）
#: ⇒ ⇒ ⇒ 候选 106 → **111** ⇒ ⇒ ⇒ **留痕**（不是工具退步）。
#:
#: ⚠️ **批 F 的 +1 还是「新端点」** —— 治理列表
#: `GET /admin/project-templates`（裁决实施批 F · Task 0）⇒ ⇒ ⇒ **全局**模板
#: ⇒ ⇒ ⇒ 判成 `NO_GUARD_NEEDED`（同 `GET /project-templates`）
#: ⇒ ⇒ ⇒ 候选 111 → **112** ⇒ ⇒ ⇒ **留痕**（不是工具退步）。
#:
#: ⚠️ **模板/配置资产批的 +2**：候选 112 → **114**（全局配置资产详情/驳回 +
#: 全局模板列表/上传 · 均为 `NO_GUARD_NEEDED`，不是守卫被删）。
#:
#: ⚠️ **Worley 16.3 补齐批的 +5**：5 个纯计算新端点（见 VERDICT_BASELINE 注释）
#: ⇒ 候选 114 → **119**（均为 `NO_GUARD_NEEDED`，不是守卫被删）。
#: ⚠️ 仪表盘工作区切换器批的 +1：`GET /workspaces/accessible`（新端点 · 用户作用域）
#: ⇒ 候选 119 → **120**（不是守卫被删）。
#: ⚠️ **设备编号模板批的 +11**：设备编号模板/项目配置 11 个新端点
#: （公司级模板 + 项目级配置 · 均为全局/项目模板治理面 ⇒ `NO_GUARD_NEEDED`）
#: ⇒ 候选 126 → **137**（不是守卫被删）。
CANDIDATE_MAX = 137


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


def test_locks_endpoints_are_authz_only_because_the_guard_is_registered(
    monkeypatch,
) -> None:
    """⚠️ **变异自证（批 S2i · TODO-275）**：`locks` ×3 之所以被工具认成
    `authz` ⇒ ⇒ ⇒ **靠的是「`check_record_access_or_404` 登记在
    `AUTHZ_GUARDS` 里」** ⇒ ⇒ ⇒ 把它摘掉 ⇒ ⇒ ⇒ 三条立刻掉回候选
    ⇒ ⇒ ⇒ 「有守卫却从没被测过」这个洞**又开了**。

    ⚠️ **测试侧观察点**：这里变异的是**审计工具的登记表**（不是生产代码）
    ⇒ ⇒ ⇒ **不削弱任何授权控制** ⇒ ⇒ ⇒ 效果等价。
    """
    from scripts.audit_list_endpoints import enumerate_endpoints

    locks_paths = {
        ("POST", "/locks/{record_type}/{record_id}/acquire"),
        ("POST", "/locks/{record_type}/{record_id}/renew"),
        ("POST", "/locks/{record_type}/{record_id}/release"),
    }
    authz = {
        (r["method"], r["path"])
        for r in enumerate_endpoints()
        if r["state"] == "authz"
    }
    assert locks_paths <= authz, (
        f"locks 三条不在「有项目守卫」的清单里 ⇒ ⇒ "
        f"⇒ 守卫没接上（或工具认不出）：{sorted(locks_paths - authz)}"
    )

    # ⚠️ **变异**：把这条守卫从登记表里去掉。
    import scripts.audit_list_endpoints as tool

    monkeypatch.setattr(
        tool,
        "AUTHZ_GUARDS",
        frozenset(g for g in tool.AUTHZ_GUARDS if g != "check_record_access_or_404"),
    )
    authz_after = {
        (r["method"], r["path"])
        for r in enumerate_endpoints()
        if r["state"] == "authz"
    }
    assert not (locks_paths & authz_after), (
        "摘掉登记后 locks 仍然被认成 authz ⇒ ⇒ ⇒ "
        "⇒ 这条守卫**根本不是**它们被认成 authz 的原因 ⇒ ⇒ ⇒ 断言失真"
    )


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
