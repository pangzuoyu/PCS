"""TODO-247（批 J）：`.inp` **压力单位**从 `DIMENSION … STDPRES=` 推导。

## 为什么这条要单独立一组用例

`.inp` 的 `PRESSURE=40` **不带任何单位标记** ⇒ ⇒ ⇒ 解析器此前**一律当 kPa**
（×1000）⇒ ⇒ ⇒ 而真实 PRO/II 文件（`DIMENSION METRIC, STDTEMP=0,
STDPRES=1.03323`）用的是 **kg/cm²** ⇒ ⇒ ⇒ 落库的 `pressure_pa` **大了约 98 倍**
（40 kg/cm² ≈ 3.92 MPa ≠ 40 kPa）⇒ ⇒ ⇒ **且没有任何规则抓得到**（PR-V10 判的是
**换算后**的 Pa）。

⇒ ⇒ ⇒ 所以「单位怎么定」必须是**可断言**的行为，不是隐含约定。

## 口径（批 J 自定 · SPEC 没写死）

- `STDPRES` = 该单位下的**标准压力** ⇒ ⇒ ⇒ **数值唯一确定单位**
  （kg/cm²=1.03323 · bar=1.01325 · kPa=101.325 · psia=14.6959 · mmHg=760）；
- **缺 STDPRES ⇒ 回落 kPa + 警告**（⇒ ⇒ ⇒ 保持迁移前行为 ⇒ 存量样本不受影响，
  且用户看得见「单位未经确认」）；
- **认不出的 STDPRES ⇒ 同样回落 kPa + 警告**（⇒ ⇒ ⇒ **不猜**）。
"""
from __future__ import annotations

from pathlib import Path

from app.services.proii_parser import (
    _parse_streams,
    _resolve_inp_pressure_unit,
    parse_proii_files,
)

#: `kg/cm²` → Pa（1 atm = 1.03323 kg/cm² = 101325 Pa）
_KGCM2_TO_PA = 98066.5


# ---------------------------------------------------------------------------
# 单位识别
# ---------------------------------------------------------------------------


def test_stdpres_kgcm2_is_recognised():
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323"
    )
    assert unit == "KG/CM2"
    assert factor == _KGCM2_TO_PA
    assert warning is None


def test_stdpres_kpa_is_recognised():
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDTEMP=0, STDPRES=101.325"
    )
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is None


def test_stdpres_bar_is_recognised():
    factor, unit, _ = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDTEMP=0, STDPRES=1.01325"
    )
    assert unit == "BAR"
    assert factor == 100000.0


def test_stdpres_psia_is_recognised():
    factor, unit, _ = _resolve_inp_pressure_unit(
        "   DIMENSION ENGLISH, STDTEMP=32, STDPRES=14.6959"
    )
    assert unit == "PSIA"
    assert factor == 6894.757


def test_stdpres_mmhg_is_recognised():
    factor, unit, _ = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDTEMP=0, STDPRES=760"
    )
    assert unit == "MMHG"
    assert factor == 133.322


def test_rounded_stdpres_value_still_matches():
    """⚠️ 真实文件常写 `14.7`（四舍五入）⇒ ⇒ ⇒ 容差内仍要认出来。"""
    _, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION ENGLISH, STDTEMP=32, STDPRES=14.7"
    )
    assert unit == "PSIA"
    assert warning is None


def test_missing_stdpres_falls_back_to_kpa_with_warning():
    """⚠️ **缺 STDPRES ⇒ 回落 kPa + 警告**（不猜）。"""
    factor, unit, warning = _resolve_inp_pressure_unit("   DIMENSION METRIC")
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is not None
    assert "STDPRES" in warning


def test_missing_dimension_line_falls_back_to_kpa_with_warning():
    factor, unit, warning = _resolve_inp_pressure_unit("   TITLE PROJECT=X")
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is not None


def test_unknown_stdpres_falls_back_to_kpa_with_warning():
    """⚠️ 认不出的 STDPRES ⇒ 回落 kPa + 警告（**不猜** ⇒ 不静默错 98 倍）。"""
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDPRES=7.77"
    )
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is not None
    assert "7.77" in warning


# ---------------------------------------------------------------------------
# 批 K（K-5）：`.out` 兜底 —— `.inp` 缺 STDPRES 时查 `.out`
# ---------------------------------------------------------------------------


def test_out_text_is_used_when_inp_has_no_stdpres():
    """⚠️ **兜底**：`.inp` 没有 `STDPRES=` ⇒ ⇒ ⇒ 查 `.out`（它回显 DIMENSION 行）。

    ⚠️ 实测 `sample/dmc.out:71` ⇒ `DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323`
    ⇒ ⇒ ⇒ `.inp` 漏写声明时**不必**回落 kPa（否则压力错约 98 倍）。
    """
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC",
        "  DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323\n",
    )
    assert unit == "KG/CM2"
    assert factor == _KGCM2_TO_PA
    assert warning is None


def test_inp_stdpres_wins_over_out_text():
    """⚠️ **优先级**：`.inp` 有声明 ⇒ ⇒ ⇒ `.out` **不覆盖**（`.inp` 才是源文件）。"""
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDTEMP=0, STDPRES=101.325",
        "  DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323\n",
    )
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is None


def test_neither_inp_nor_out_has_stdpres_warns_about_both():
    """⚠️ 两边都没有 ⇒ ⇒ ⇒ 回落 kPa + 警告（警告里**点出两边都查过**）。"""
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC",
        "RUN STATISTICS\n",
    )
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is not None
    assert "`.inp`" in warning and "`.out`" in warning


def test_out_text_does_not_rescue_an_unrecognisable_stdpres():
    """⚠️ **反例**：`.inp` 的 STDPRES 认不出 ⇒ ⇒ ⇒ 不拿 `.out` 顶替
    （`.out` 回显的是**同一个**声明 ⇒ 认不出还是认不出 ⇒ 不猜）。"""
    factor, unit, warning = _resolve_inp_pressure_unit(
        "   DIMENSION METRIC, STDPRES=7.77",
        "  DIMENSION METRIC, STDPRES=7.77\n",
    )
    assert unit == "KPA"
    assert factor == 1000.0
    assert warning is not None
    assert "7.77" in warning


# ---------------------------------------------------------------------------
# 换算真的落到 stream 上
# ---------------------------------------------------------------------------

_STREAM_INP = """\
  TITLE PROJECT=UNITTEST
  DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323
  TOLER C 1E-4
  STREAM DATA
  PROPERTY STREAM=S3, TEMPERATURE=25.00, PRESSURE=40.000, PHASE=L, RATE(W)=1000
  END
"""


def test_parse_streams_applies_the_factor():
    streams = _parse_streams(_STREAM_INP, pressure_factor=_KGCM2_TO_PA)
    assert streams["S3"].pressure_pa == 40.0 * _KGCM2_TO_PA


def test_parse_streams_defaults_to_kpa():
    """⚠️ 不给因子 ⇒ kPa（迁移前行为）⇒ ⇒ ⇒ 存量样本不受影响。"""
    streams = _parse_streams(_STREAM_INP)
    assert streams["S3"].pressure_pa == 40.0 * 1000.0


# ---------------------------------------------------------------------------
# 端到端：`parse_proii_files` 把单位串起来
# ---------------------------------------------------------------------------

_OUT_TEXT = """\
RUN STATISTICS

STREAM SUMMARY
"""


def test_parse_proii_files_end_to_end(tmp_path: Path):
    """⚠️ **端到端**：`.inp` 写 STDPRES=1.03323 ⇒ ⇒ ⇒ 落库压力按 kg/cm²。

    ⇒ ⇒ ⇒ 且 `ProiiParseResult.pressure_unit` 告诉调用方「这次按什么单位解析的」。
    """
    inp = tmp_path / "u.inp"
    out = tmp_path / "u.out"
    inp.write_text(_STREAM_INP, encoding="utf-8")
    out.write_text(_OUT_TEXT, encoding="utf-8")

    result = parse_proii_files(inp, out)

    assert result.pressure_unit == "KG/CM2"
    assert result.pressure_factor == _KGCM2_TO_PA
    assert result.streams["S3"].pressure_pa == 40.0 * _KGCM2_TO_PA
    # ⚠️ 认出来了 ⇒ **不许**有警告
    assert not [w for w in result.warnings if "STDPRES" in w]


def test_parse_proii_files_warns_when_unit_unknown(tmp_path: Path):
    """⚠️ 缺 STDPRES ⇒ 压力按 kPa **且** warnings 里看得见。"""
    inp = tmp_path / "u2.inp"
    out = tmp_path / "u2.out"
    inp.write_text(
        _STREAM_INP.replace(", STDTEMP=0, STDPRES=1.03323", ""),
        encoding="utf-8",
    )
    out.write_text(_OUT_TEXT, encoding="utf-8")

    result = parse_proii_files(inp, out)

    assert result.pressure_unit == "KPA"
    assert result.streams["S3"].pressure_pa == 40.0 * 1000.0
    assert any("STDPRES" in w for w in result.warnings)


def test_parse_proii_files_falls_back_to_out_dimension(tmp_path: Path):
    """⚠️ **端到端（批 K · K-5）**：`.inp` 缺 STDPRES ⇒ `.out` 回显 DIMENSION
    ⇒ ⇒ ⇒ 单位照样认得出（kg/cm²）⇒ ⇒ ⇒ 压力**不**回落 kPa。"""
    inp = tmp_path / "u3.inp"
    out = tmp_path / "u3.out"
    inp.write_text(
        _STREAM_INP.replace(", STDTEMP=0, STDPRES=1.03323", ""),
        encoding="utf-8",
    )
    out.write_text(
        "  DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323\n" + _OUT_TEXT,
        encoding="utf-8",
    )

    result = parse_proii_files(inp, out)

    assert result.pressure_unit == "KG/CM2"
    assert result.streams["S3"].pressure_pa == 40.0 * _KGCM2_TO_PA
    assert not [w for w in result.warnings if "STDPRES" in w]
