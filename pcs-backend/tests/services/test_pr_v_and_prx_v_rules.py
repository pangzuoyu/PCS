"""TODO-035：PR-V01~V14 + PRX-V01~V08 共 22 条 PRO/II 校验规则。

⚠️ **本文件在 2026-12-06（批 C）被整体重写**：旧版 10 条用例里 8 条是
`if not hasattr(resolver, "resolve_proii_import"): return` 的**自跳**
⇒ 等于没测；本版全部是**真断言**：
- 每条规则各 **一正一负**（`_TRIGGER_CASES` 命中 + 干净输入不命中）
- **棘轮**：22 个 rule_id 全在 `PROII_RULES` 且**各被至少一条用例命中**
- **真实样本冒烟**：`sample/dmc.inp` / `sample/dmc.out`（PR-V06 除外 —— 该样本零 PETRO）
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from app.services.conflict_resolver import ConflictResolver
from app.services.proii_parser import (
    ConvergenceStatus,
    ProiiComposition,
    ProiiParseResult,
    _ParsedStreamLite,
)
from app.services.proii_rules import PROII_RULES

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "sample"
SAMPLE_INP = SAMPLE_DIR / "dmc.inp"
SAMPLE_OUT = SAMPLE_DIR / "dmc.out"

ALL_RULE_IDS = {rule.rule_id for rule in PROII_RULES}


# ---------------------------------------------------------------------------
# 合成输入
# ---------------------------------------------------------------------------

_CLEAN_INP = """\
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

_CLEAN_OUT = """\
                     RUN STATISTICS                    02/18/99
                     STREAM SUMMARY                    02/18/99
 UNIT 1, 'S1'
    RATE, KG-MOL/HR
     4.546
    TEMPERATURE, C
     40.000
    PRESSURE, KG/CM2
      4.000
    K*KG/HR
    100.000
 UNIT 1, 'S2'
    RATE, KG-MOL/HR
     4.546
    TEMPERATURE, C
     40.000
    PRESSURE, KG/CM2
      4.000
    K*KG/HR
    100.000
"""

_CLEAN_OUT_SECTIONS: dict = {
    "component_data": [
        {"name": "H2O"},
        {"name": "CO2"},
    ],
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
    "mass_balance": [
        {"unit_uid": "R1", "feed_kg_h": 100.0, "change_kg_h": 0.0, "product_kg_h": 100.0},
    ],
    "zero_flow": [],
}


def _stream(tag: str, **kw) -> _ParsedStreamLite:
    base = dict(
        tag=tag,
        temperature_k=313.15,
        pressure_pa=400_000.0,
        phase="VAPOR",
        mass_flow_kg_h=100.0,
        zero_flow=False,
        unreliable=False,
    )
    base.update(kw)
    return _ParsedStreamLite(**base)


def _parsed(**kw) -> ProiiParseResult:
    base = dict(
        banner_version="8.5",
        convergence_status=ConvergenceStatus.CONVERGED,
        components=["H2O", "CO2"],
        streams={"S1": _stream("S1")},
        unit_ops={},
        reactions=[],
        zero_flow_streams=[],
        unreliable_streams=[],
        warnings=[],
        compositions={},
    )
    base.update(kw)
    return ProiiParseResult(**base)


def _run(
    *,
    inp_text: str | None = None,
    out_text: str | None = None,
    out_sections: dict | None = None,
    parsed: ProiiParseResult | None = None,
) -> list[str]:
    """跑 22 条规则 ⇒ 返回命中的 rule_id 列表。"""
    report = ConflictResolver().resolve_proii_import(
        parsed if parsed is not None else _parsed(),
        inp_text=inp_text if inp_text is not None else _CLEAN_INP,
        out_text=out_text if out_text is not None else _CLEAN_OUT,
        out_sections=out_sections if out_sections is not None else _CLEAN_OUT_SECTIONS,
    )
    return [c.code for c in report.blocks + report.warnings + report.infos]


# ---------------------------------------------------------------------------
# 每条规则的「命中」场景
# ---------------------------------------------------------------------------


def _case_pr_v01() -> list[str]:
    return _run(inp_text="GARBAGE FIRST LINE\n" + _CLEAN_INP)


def _case_pr_v02() -> list[str]:
    text = "\n".join(
        line for line in _CLEAN_INP.splitlines() if "COMPONENT DATA" not in line
    )
    return _run(inp_text=text)


def _case_pr_v03() -> list[str]:
    text = _CLEAN_INP.replace(
        "    PROPERTY STREAM=S1, TEMPERATURE=40, PRESSURE=4, PHASE=VAP, "
        "RATE(w)=100, COMPOSITION(M)=1,100",
        "    $ 只有注释，没有任何流定义",
    )
    return _run(inp_text=text)


def _case_pr_v04() -> list[str]:
    text = "\n".join(
        line for line in _CLEAN_INP.splitlines() if "UNIT OPERATIONS" not in line
    )
    return _run(inp_text=text)


def _case_pr_v05() -> list[str]:
    text = _CLEAN_INP.replace("COMPOSITION(M)=1,100", "COMPOSITION(M)=1,100/3,0")
    return _run(inp_text=text)


def _case_pr_v06() -> list[str]:
    text = _CLEAN_INP.replace(
        "H2O    PETRO C   VAP   NBP=212.0  API=45.0  MW=18.015  1.0",
        "H2O    PETRO C   VAP   NBP=212.0  API=45.0  1.0",
    )
    return _run(inp_text=text)


def _case_pr_v07() -> list[str]:
    parsed = _parsed(
        compositions={"S1": ProiiComposition(basis="M", fractions={"H2O": 98.0})}
    )
    return _run(parsed=parsed)


def _case_pr_v08() -> list[str]:
    text = _CLEAN_INP.replace(
        "COMPOSITION(M)=1,100", "COMPOSITION(M)=1,99.5 NORMALIZE"
    )
    parsed = _parsed(
        compositions={"S1": ProiiComposition(basis="M", fractions={"H2O": 99.5})}
    )
    return _run(inp_text=text, parsed=parsed)


def _case_pr_v09() -> list[str]:
    return _run(inp_text=_CLEAN_INP + "  TRAILING CONTINUATION &\n")


def _case_pr_v10() -> list[str]:
    parsed = _parsed(streams={"S1": _stream("S1", temperature_k=5000.0)})
    return _run(parsed=parsed)


def _case_pr_v11() -> list[str]:
    return _run(out_text="NOT A PRO/II OUTPUT\n")


def _case_pr_v12() -> list[str]:
    text = _CLEAN_INP.replace(
        "  END",
        "  RXDATA\n    RXSET ID=DUP\n    RXSET ID=DUP\n  END",
    )
    return _run(inp_text=text)


def _case_pr_v13() -> list[str]:
    text = _CLEAN_INP.replace(
        "    MIXER UID=M1\n      FEED S1\n      PRODUCT V=S2",
        "    STCA UID=C1\n      FEED S1\n      PRODUCT V=S2\n"
        "      FOVH 1,1/2,14,0.99",
    )
    return _run(inp_text=text)


def _case_pr_v14() -> list[str]:
    text = _CLEAN_INP.replace("      PRODUCT V=S2\n", "")
    return _run(inp_text=text)


def _case_prx_v01() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["component_data"] = [{"name": "H2O"}]
    return _run(out_sections=sections)


def _case_prx_v02() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["stream_summary"] = dict(_CLEAN_OUT_SECTIONS["stream_summary"])
    sections["stream_summary"]["S1"] = {
        "temperature_c": 40.0,
        "pressure_kgcm2": 4.0,
        "rate_kgmolph": 4.546,
        "rate_kgph": 200.0,
    }
    return _run(out_sections=sections)


def _case_prx_v03() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["unit_summary_index"] = {"M2": "MIXER"}
    return _run(out_sections=sections)


def _case_prx_v04() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["mass_balance"] = [
        {"unit_uid": "R1", "feed_kg_h": 100.0, "change_kg_h": 0.0, "product_kg_h": 90.0}
    ]
    return _run(out_sections=sections)


def _case_prx_v05() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["stream_summary"] = dict(_CLEAN_OUT_SECTIONS["stream_summary"])
    sections["stream_summary"]["S1"] = {
        "temperature_c": None,
        "pressure_kgcm2": 4.0,
        "rate_kgmolph": 4.546,
        "rate_kgph": 100.0,
    }
    return _run(out_sections=sections)


def _case_prx_v06() -> list[str]:
    parsed = _parsed(zero_flow_streams=["S1"])
    return _run(parsed=parsed)


def _case_prx_v07() -> list[str]:
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["unit_summary_index"] = {"M1": "REACTOR"}
    return _run(out_sections=sections)


def _case_prx_v08() -> list[str]:
    text = _CLEAN_INP.replace(
        "    MIXER UID=M1\n      FEED S1\n      PRODUCT V=S2",
        "    REACTOR UID=R1\n      FEED S1\n      PRODUCT V=S2",
    )
    sections = dict(_CLEAN_OUT_SECTIONS)
    sections["mass_balance"] = [
        {"unit_uid": "R1", "feed_kg_h": 500.0, "change_kg_h": 0.0, "product_kg_h": 500.0}
    ]
    return _run(inp_text=text, out_sections=sections)


_TRIGGER_CASES: dict[str, Callable[[], list[str]]] = {
    "PR-V01": _case_pr_v01,
    "PR-V02": _case_pr_v02,
    "PR-V03": _case_pr_v03,
    "PR-V04": _case_pr_v04,
    "PR-V05": _case_pr_v05,
    "PR-V06": _case_pr_v06,
    "PR-V07": _case_pr_v07,
    "PR-V08": _case_pr_v08,
    "PR-V09": _case_pr_v09,
    "PR-V10": _case_pr_v10,
    "PR-V11": _case_pr_v11,
    "PR-V12": _case_pr_v12,
    "PR-V13": _case_pr_v13,
    "PR-V14": _case_pr_v14,
    "PRX-V01": _case_prx_v01,
    "PRX-V02": _case_prx_v02,
    "PRX-V03": _case_prx_v03,
    "PRX-V04": _case_prx_v04,
    "PRX-V05": _case_prx_v05,
    "PRX-V06": _case_prx_v06,
    "PRX-V07": _case_prx_v07,
    "PRX-V08": _case_prx_v08,
}


# ---------------------------------------------------------------------------
# 正例：每条规则都能被命中
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("rule_id", sorted(_TRIGGER_CASES))
def test_rule_triggers_on_violating_input(rule_id: str) -> None:
    fired = _TRIGGER_CASES[rule_id]()
    assert rule_id in fired, f"{rule_id} 未被命中，实际命中：{sorted(set(fired))}"


# ---------------------------------------------------------------------------
# 负例：干净输入下每条规则都不命中
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("rule_id", sorted(_TRIGGER_CASES))
def test_rule_silent_on_clean_input(rule_id: str) -> None:
    fired = _run()
    assert rule_id not in fired, f"干净输入下 {rule_id} 误报：{fired}"


def test_clean_input_triggers_nothing() -> None:
    assert _run() == []


# ---------------------------------------------------------------------------
# 棘轮：22 条全在册 + 全被命中
# ---------------------------------------------------------------------------


def test_ratchet_all_rules_registered_and_exercised() -> None:
    """22 个 rule_id 全在 `PROII_RULES`，且**各被至少一条用例命中**。"""
    assert len(PROII_RULES) == 22
    assert ALL_RULE_IDS == set(_TRIGGER_CASES)
    exercised: set[str] = set()
    for case in _TRIGGER_CASES.values():
        exercised.update(case())
    assert exercised == ALL_RULE_IDS, f"未被任何用例命中：{sorted(ALL_RULE_IDS - exercised)}"


def test_resolve_proii_import_method_exists() -> None:
    """SIM-29 对外契约：resolver 必须提供 resolve_proii_import 入口。"""
    assert hasattr(ConflictResolver(), "resolve_proii_import")


# ---------------------------------------------------------------------------
# 真实样本冒烟（sample/dmc.inp + sample/dmc.out）
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not (SAMPLE_INP.exists() and SAMPLE_OUT.exists()),
    reason="sample/ 目录没有真实 PRO/II 样本（不入 git）",
)
def test_real_sample_has_no_blocking_conflict() -> None:
    """真实工程文件不得被判 BLOCK（否则预览全是阻塞 ⇒ 用户没法用）。"""
    from app.services.proii_parser import parse_proii_files, parse_proii_out_sections

    parsed = parse_proii_files(SAMPLE_INP, SAMPLE_OUT)
    report = ConflictResolver().resolve_proii_import(
        parsed,
        inp_text=SAMPLE_INP.read_text(encoding="utf-8", errors="replace"),
        out_text=SAMPLE_OUT.read_text(encoding="utf-8", errors="replace"),
        out_sections=parse_proii_out_sections(SAMPLE_OUT),
    )
    assert report.blocks == [], f"真实样本被判 BLOCK：{[c.message for c in report.blocks]}"


# ---------------------------------------------------------------------------
# 接线：`preview_proii` 真的把 22 条规则的结果并进 `conflict_report`
# ---------------------------------------------------------------------------

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "proii"


def test_preview_proii_wires_proii_rules_into_conflict_report() -> None:
    """接线断言：预览返回的 `conflict_report` 里**真的有** PR-V / PRX-V 码。

    ⚠️ 断言的是**码的存在**（不锁具体条数）⇒ ⇒ ⇒ 规则增删不会让这条用例变红。
    """
    from app.services.import_service import ImportService

    d = FIXTURES / "sample1_34comp"
    preview = ImportService.preview_proii(d / "sample1_34comp.inp", d / "sample1_34comp.out")
    report = preview["conflict_report"]
    codes = {
        c["code"] for c in report["blocks"] + report["warnings"] + report["infos"]
    }
    assert any(code.startswith(("PR-V", "PRX-V")) for code in codes), (
        f"预览里没有 PRO/II 规则的冲突 ⇒ 接线没生效：{sorted(codes)}"
    )


def test_preview_proii_rejects_non_proii_out(tmp_path: Path) -> None:
    """`.out` 不是 PRO/II 输出 ⇒ **ValueError**（parser 层就拒了，不进规则层）。"""
    from app.services.import_service import ImportService

    d = FIXTURES / "sample1_34comp"
    bad_out = tmp_path / "not_proii.out"
    bad_out.write_text("NOT A PRO/II OUTPUT\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ImportService.preview_proii(d / "sample1_34comp.inp", bad_out)


def test_resolve_proii_conflicts_degrades_when_out_sections_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`.out` 的 section 解析炸了 ⇒ **退化成空报告**，不把预览打挂。"""
    import app.services.import_service as import_service

    def _boom(_path):
        raise ValueError("boom")

    monkeypatch.setattr(import_service, "parse_proii_out_sections", _boom)
    d = FIXTURES / "sample1_34comp"
    report = import_service.ImportService._resolve_proii_conflicts(
        d / "sample1_34comp.inp", d / "sample1_34comp.out", None
    )
    assert report == {"blocks": [], "warnings": [], "infos": [], "stats": {}}


def test_merge_reports_stats_are_recomputed_not_overwritten() -> None:
    """合并两份报告 ⇒ **stats 必须按合并后的桶重算**。

    ⚠️ 旧实现用 `stats.update()` ⇒ ⇒ ⇒ 两份报告的 stats 键**同名**
    ⇒ ⇒ ⇒ 后一份会把前一份**覆盖** ⇒ ⇒ ⇒ 「SIM 侧 2 条 BLOCK + PRO/II 侧 0 条」
    会被说成「0 条 BLOCK」⇒ ⇒ ⇒ 合并后的统计**说谎** ⇒ ⇒ ⇒ 这里钉死。
    """
    from app.services.import_service import _merge_reports

    first = {
        "blocks": [{"code": "SIM-V01"}, {"code": "SIM-V02"}],
        "warnings": [{"code": "SIM-V03"}],
        "infos": [],
        "stats": {"BLOCK": 2, "WARN": 1, "INFO": 0, "TOTAL": 3},
    }
    second = {
        "blocks": [{"code": "PR-V02"}],
        "warnings": [],
        "infos": [{"code": "PR-V08"}],
        "stats": {"BLOCK": 1, "WARN": 0, "INFO": 1, "TOTAL": 2},
    }
    merged = _merge_reports(first, second)
    assert merged["stats"] == {"BLOCK": 3, "WARN": 1, "INFO": 1, "TOTAL": 5}
    assert len(merged["blocks"]) == 3
    assert len(merged["warnings"]) == 1
    assert len(merged["infos"]) == 1
