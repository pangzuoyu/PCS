"""TODO-246（批 J）：冲突契约三处债的收口。

| 债 | 处置 |
|---|---|
| `block_on_error` 三个入口全是 no-op（收了不用）| **删掉参数**（TODO-246 ①）|
| `Conflict.unit_id` 从不填充 ⇒ 客户端恒拿到 `null` | **填**（PRX 侧：归属唯一才填）|
| `_StreamLike` Protocol 死代码（零引用）| **删** |

## 为什么「删参数」而不是「让它真的抛」

⚠️ **本仓只有两个拦截点**（流级 `StreamService.create` · PRO/II 级 commit）⇒
⇒ ⇒ 若让 resolver 自己也抛 ⇒ ⇒ ⇒ **第三个拦截点**出现 ⇒ ⇒ ⇒ 那才是**新债**
（⇒ 谁拦 · 抛什么码 · 谁负责转换 ⇒ 三处各自为政）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 所以口径是「**resolver 只出报告，拦截由调用点显式做**」。
"""
from __future__ import annotations

import inspect
from pathlib import Path

from app.services.conflict_resolver import ConflictResolver
from app.services.conflict_types import Conflict, ConflictReport
from app.services.proii_parser import ConvergenceStatus, ProiiParseResult

RESOLVER_SRC = (
    Path(__file__).resolve().parents[2] / "app" / "services" / "conflict_resolver.py"
)


# ---------------------------------------------------------------------------
# 合成输入
# ---------------------------------------------------------------------------

_INP = """\
  TITLE PROJECT=TEST
  DIMENSION METRIC
  TOLER C 1E-4
  COMPONENT DATA
    LIBID 1,H2O/2,CO2
    H2O    PETRO C   VAP   NBP=212.0  API=45.0  MW=18.015  1.0
    CO2    PETRO C   VAP   NBP=-78.5  API=16.7  MW=44.010  1.0
  STREAM DATA
    PROPERTY STREAM=S1, TEMPERATURE=40, PRESSURE=4, PHASE=VAP, RATE(w)=100, COMPOSITION(M)=1,100
  UNIT OPERATIONS
    MIXER UID=M1
      FEED S1
      PRODUCT V=S2
  END
"""


def _parsed(**kw) -> ProiiParseResult:
    base = dict(
        banner_version="8.5",
        convergence_status=ConvergenceStatus.CONVERGED,
        components=["H2O", "CO2"],
        streams={},
        unit_ops={},
        reactions=[],
        zero_flow_streams=[],
        unreliable_streams=[],
        warnings=[],
        compositions={},
    )
    base.update(kw)
    return ProiiParseResult(**base)


def _out_sections(**kw) -> dict:
    base = {
        "component_data": [{"name": "H2O"}, {"name": "CO2"}],
        "unit_summary_index": {"M1": "MIXER"},
        "stream_summary": {
            "S1": {
                "temperature_c": 40.0,
                "pressure_kgcm2": 4.0,
                "rate_kgmolph": 4.546,
                "rate_kgph": 100.0,
            },
            "S2": {
                "temperature_c": 40.0,
                "pressure_kgcm2": 4.0,
                "rate_kgmolph": 4.546,
                "rate_kgph": 100.0,
            },
        },
        "mass_balance": [],
        "zero_flow": [],
    }
    base.update(kw)
    return base


def _report(**kw) -> ConflictReport:
    return ConflictReport()


def _run(
    *,
    inp_text: str | None = None,
    out_sections: dict | None = None,
    out_text: str | None = "RUN STATISTICS",
) -> ConflictReport:
    return ConflictResolver().resolve_proii_import(
        _parsed(),
        inp_text=inp_text if inp_text is not None else _INP,
        out_text=out_text,
        out_sections=out_sections if out_sections is not None else _out_sections(),
    )


def _by_code(report: ConflictReport, code: str) -> list[Conflict]:
    return [c for c in report.blocks + report.warnings + report.infos if c.code == code]


# ---------------------------------------------------------------------------
# 债 ①：`block_on_error` 已删（棘轮）
# ---------------------------------------------------------------------------


def test_resolve_batch_has_no_block_on_error_parameter():
    """⚠️ **棘轮**：参数不许回来 ⇒ ⇒ ⇒ 否则又是一个「收了不用」的哑开关。"""
    assert "block_on_error" not in inspect.signature(
        ConflictResolver.resolve_batch
    ).parameters


def test_resolve_state_points_has_no_block_on_error_parameter():
    assert "block_on_error" not in inspect.signature(
        ConflictResolver.resolve_state_points
    ).parameters


def test_resolve_proii_import_has_no_block_on_error_parameter():
    assert "block_on_error" not in inspect.signature(
        ConflictResolver.resolve_proii_import
    ).parameters


def test_stream_like_protocol_is_gone():
    """⚠️ **债 ③**：`_StreamLike` 是死代码 ⇒ ⇒ ⇒ 删掉 ⇒ ⇒ ⇒ 不许复活。"""
    src = RESOLVER_SRC.read_text(encoding="utf-8")
    assert "_StreamLike" not in src


# ---------------------------------------------------------------------------
# 债 ②：`unit_id` 要填（PRX 侧）
# ---------------------------------------------------------------------------


def test_prx_v03_missing_unit_carries_unit_id():
    """⚠️ `.out` UNIT SUMMARY 缺单元 M1 ⇒ ⇒ ⇒ `unit_id` = M1（逐单元一条）。

    ⚠️ `.out` **整个 UNIT SUMMARY 段都没有** ⇒ ⇒ ⇒ 规则**整段跳过**
    （⇒ ⇒ ⇒ 否则没交 `.out` 的纯 `.inp` 导入会被误报一串「缺单元」）。
    ⇒ ⇒ ⇒ 所以这里让 `.out` **有别的单元**（X9）⇒ ⇒ ⇒ 「缺 M1」才判得出来。
    """
    report = _run(out_sections=_out_sections(unit_summary_index={"X9": "PUMP"}))
    conflicts = _by_code(report, "PRX-V03")
    assert conflicts, "PRX-V03 应命中"
    assert "M1" in [c.unit_id for c in conflicts]
    assert "X9" in [c.unit_id for c in conflicts]


def test_prx_v03_reports_gap_when_out_has_no_unit_summary():
    """⚠️ **批 K（K-4）**：`.out` **在**但一条单元汇总都解析不出
    ⇒ ⇒ ⇒ **不再静默跳过** ⇒ ⇒ ⇒ 报一条 WARN（缺口可见）。

    ⚠️ 但**不**报「缺 M1 / 多出 X9」那类**逐单元**冲突（没有可比对象）。
    """
    report = _run(out_sections=_out_sections(unit_summary_index={}))
    conflicts = _by_code(report, "PRX-V03")
    assert len(conflicts) == 1, "只报一条「无法核对」的缺口"
    assert conflicts[0].level.value == "WARN"
    assert "无法核对" in conflicts[0].message
    # 没有可比对象 ⇒ 不许逐单元冲突（unit_id 全空）
    assert all(c.unit_id is None for c in conflicts)


def test_prx_v03_skipped_when_no_out_file_at_all():
    """⚠️ **反例**：**根本没交 `.out`** ⇒ ⇒ ⇒ 一条都不报（不是缺口，是没材料）。"""
    report = _run(
        out_sections=_out_sections(unit_summary_index={}),
        out_text=None,
    )
    assert _by_code(report, "PRX-V03") == []


def test_prx_v03_extra_unit_carries_unit_id():
    report = _run(
        out_sections=_out_sections(unit_summary_index={"M1": "MIXER", "X9": "PUMP"})
    )
    conflicts = _by_code(report, "PRX-V03")
    assert [c.unit_id for c in conflicts] == ["X9"]


def test_prx_v05_missing_property_carries_unit_id():
    """⚠️ `.out` 物流 S2 缺温度 ⇒ ⇒ ⇒ `unit_id` = 产出它的单元 M1。"""
    sections = _out_sections()
    sections["stream_summary"]["S2"] = {
        "pressure_kgcm2": 4.0,
        "rate_kgph": 100.0,
    }
    report = _run(out_sections=sections)
    conflicts = _by_code(report, "PRX-V05")
    assert conflicts, "PRX-V05 应命中"
    assert conflicts[0].unit_id == "M1"


def test_prx_v06_zero_flow_carries_unit_id():
    report = _run(out_sections=_out_sections(zero_flow=["S2"]))
    conflicts = _by_code(report, "PRX-V06")
    assert conflicts, "PRX-V06 应命中"
    assert conflicts[0].unit_id == "M1"


def test_prx_v02_feed_rate_mismatch_carries_unit_id():
    """⚠️ 进料 S1 的速率对不上 ⇒ ⇒ ⇒ `unit_id` = 消费它的单元 M1。"""
    sections = _out_sections()
    sections["stream_summary"]["S1"]["rate_kgph"] = 200.0
    report = _run(out_sections=sections)
    conflicts = _by_code(report, "PRX-V02")
    assert conflicts, "PRX-V02 应命中"
    assert conflicts[0].unit_id == "M1"


def test_prx_v01_component_diff_has_no_unit_id():
    """⚠️ **反例**：组分不一致**不是**单元级冲突 ⇒ ⇒ ⇒ `unit_id` 只能是 `None`
    （⇒ ⇒ ⇒ 别为了「填满」而乱填）。"""
    report = _run(out_sections=_out_sections(component_data=[{"name": "H2O"}]))
    conflicts = _by_code(report, "PRX-V01")
    assert conflicts, "PRX-V01 应命中"
    assert conflicts[0].unit_id is None


def test_ambiguous_producer_leaves_unit_id_empty():
    """⚠️ **多单元产出同一物流 ⇒ 不填**（不猜 ⇒ 猜错比空更坏）。"""
    inp = _INP.replace(
        "      PRODUCT V=S2",
        "      PRODUCT V=S2\n    MIXER UID=M2\n      FEED S2\n      PRODUCT V=S2",
    )
    sections = _out_sections()
    sections["stream_summary"]["S2"] = {"pressure_kgcm2": 4.0, "rate_kgph": 100.0}
    report = _run(inp_text=inp, out_sections=sections)
    conflicts = _by_code(report, "PRX-V05")
    assert conflicts, "PRX-V05 应命中"
    assert conflicts[0].unit_id is None
