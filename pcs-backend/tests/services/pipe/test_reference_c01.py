"""WS-CA-PR-001 单相管线（SI 口径）参考对账测试。

数据源：sample/Process caculation from Worley/16.3 Standard Calculation/WS-CA-PR-001.xls
（只读；提取的 xlsx 缓存值见 fixture 注释）。fixture：
tests/services/pipe/fixtures/reference_c01_line_sizing.json。

覆盖：
1. XLS Final 5 条线逐条守卫：Line 1 全字段对账（rel=1e-6）；Lines 2–5 为空模板，
   仅守卫观测证据，不做数值断言。
2. 三张参考表（NPS 管表 / 管材粗糙度 / 管件当量长度）锚点与 005 口径兼容。
3. synthetic_cases：静压头、EQ_LENGTH / K 双模式、速度与 DARCY 警告、Liquid 不校核。
4. calc_linked_lines 多支路联动 / 非联动 / 第 0 条忽略 linked。
5. 输入校验错误矩阵与 root_cause_notes / out_of_scope 台账守卫。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.pipe import (
    Fitting,
    LineSizingInput,
    PressureDropInputError,
    calc_line_sizing,
    calc_linked_lines,
    lookup_dn_dimensions,
    lookup_equivalent_length,
    lookup_nps_dimensions,
    lookup_pipe_roughness,
)
from app.services.pipe.pipe_selection_service import resolve_nps_pipe

_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "reference_c01_line_sizing.json"
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
_REL = REFERENCE["tolerance_policy"]["default_rel"]


def _make_fittings(raw: list[dict]) -> tuple[Fitting, ...]:
    return tuple(Fitting(**item) for item in raw)


def _input_from_dict(raw: dict) -> LineSizingInput:
    data = dict(raw)
    if "fittings" in data:
        data["fittings"] = _make_fittings(data["fittings"])
    if "pressure_drop_items_kpa" in data:
        data["pressure_drop_items_kpa"] = tuple(data["pressure_drop_items_kpa"])
    return LineSizingInput(**data)


def _assert_expected(result, expected: dict, rel: float = _REL) -> None:
    for key, exp in expected.items():
        actual = getattr(result, key)
        if isinstance(actual, tuple):
            actual = list(actual)
        if isinstance(exp, (int, float)) and not isinstance(exp, bool):
            assert actual == pytest.approx(exp, rel=rel), key
        else:
            assert actual == exp, key


# ---------------------------------------------------------------------------
# 1) 5 条线逐条守卫
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("line_id", [line["id"] for line in REFERENCE["lines"]])
def test_reference_c01_line_reconciliation(line_id: str) -> None:
    line = next(item for item in REFERENCE["lines"] if item["id"] == line_id)
    if line["status"] == "reconciled":
        result = calc_line_sizing(_input_from_dict(line["service_inputs"]))
        _assert_expected(result, line["expected"])
        assert result.warnings == ()
        assert line["xls_inputs"]["C68"] is None
        assert line["xls_inputs"]["C70"] is None
        return

    # Lines 2–5：空模板守卫
    assert line["status"] == "empty_template_in_xls"
    obs = line["xls_observations"]
    assert obs["inputs_filled"] is False
    assert "service_inputs" not in line
    assert "Commercial Steel" in obs["default_text"].values()
    assert "Std" in obs["default_text"].values()


def test_reference_c01_line1_anchor_summary() -> None:
    """计划锚点单列断言，避免只靠全字段表掩盖关键数字。"""
    line = REFERENCE["lines"][0]
    result = calc_line_sizing(_input_from_dict(line["service_inputs"]))
    assert result.inner_diameter_mm == pytest.approx(52.5018, rel=_REL)
    assert result.reynolds == pytest.approx(336.82431, rel=1e-7)
    assert result.friction_factor == pytest.approx(0.19001004, rel=1e-7)
    assert result.pressure_drop_kpa_per_100m == pytest.approx(
        0.0037534812, rel=1e-7
    )
    assert result.design_pressure_drop_kpa_per_100m == pytest.approx(
        0.0045041774, rel=1e-7
    )
    assert result.inlet_velocity_m_s == pytest.approx(0.16162697, rel=1e-7)


# ---------------------------------------------------------------------------
# 2) 参考表锚点 + 005 兼容
# ---------------------------------------------------------------------------


def test_reference_c01_nps_table_anchor() -> None:
    anchor = REFERENCE["table_anchors"]["nps_2in_std"]
    dims = lookup_nps_dimensions(anchor["nominal_size_in"], anchor["schedule"])
    assert dims.dn_mm == pytest.approx(anchor["dn_mm"], rel=_REL)
    assert dims.outer_diameter_mm == pytest.approx(anchor["outer_diameter_mm"], rel=_REL)
    assert dims.wall_thickness_mm == pytest.approx(
        anchor["wall_thickness_mm"], rel=_REL
    )
    assert dims.inner_diameter_mm == pytest.approx(
        anchor["inner_diameter_mm"], rel=_REL
    )


def test_reference_c01_dn_table_anchor() -> None:
    anchor = REFERENCE["table_anchors"]["dn_50_xs"]
    dims = lookup_dn_dimensions(anchor["nominal_size_mm"], anchor["schedule"])
    assert dims.outer_diameter_mm == pytest.approx(anchor["outer_diameter_mm"], rel=_REL)
    assert dims.wall_thickness_mm == pytest.approx(
        anchor["wall_thickness_mm"], rel=_REL
    )
    assert dims.inner_diameter_mm == pytest.approx(
        anchor["inner_diameter_mm"], rel=_REL
    )


@pytest.mark.parametrize(
    "material", sorted(REFERENCE["table_anchors"]["roughness_m"].keys())
)
def test_reference_c01_roughness_anchor(material: str) -> None:
    expected = REFERENCE["table_anchors"]["roughness_m"][material]
    assert lookup_pipe_roughness(material) == pytest.approx(expected, rel=_REL)


@pytest.mark.parametrize(
    "key,expected",
    sorted(REFERENCE["table_anchors"]["equivalent_length_dn50_m"].items()),
)
def test_reference_c01_equivalent_length_dn50_anchor(key: str, expected: float) -> None:
    assert lookup_equivalent_length(50.0, key) == pytest.approx(expected, rel=_REL)


def test_reference_c01_k_based_values_through_service() -> None:
    """K 值型当量长度（entrance 0.78 / flush 0.5 / exit 1.0）走 K·D/f。"""
    line = REFERENCE["lines"][0]
    base = dict(line["service_inputs"])
    result = calc_line_sizing(
        LineSizingInput(
            **{
                **base,
                "fittings": (
                    Fitting(type="entrance"),
                    Fitting(type="exit"),
                ),
                "fittings_method": "EQ_LENGTH",
            }
        )
    )
    d_m = result.inner_diameter_mm / 1000.0
    expected = (0.5 + 1.0) * d_m / result.friction_factor
    assert result.fittings_equivalent_length_m == pytest.approx(expected, rel=_REL)


def test_reference_c01_22in_table_divergence_preserved() -> None:
    """新表 xls_001 精确 ID 501.65；005 选径链路仍保持旧表 501.84（兼容守卫）。"""
    anchors = REFERENCE["table_anchors"]
    dims = lookup_nps_dimensions("22", "SCH80")
    assert dims.inner_diameter_mm == pytest.approx(
        anchors["xls_001_22in_sch80_inner_diameter_mm"], rel=_REL
    )
    legacy = resolve_nps_pipe("22", "SCH80")
    assert legacy.inner_diameter_mm == pytest.approx(
        anchors["pipe_selection_22in_sch80_inner_diameter_mm"], rel=_REL
    )


# ---------------------------------------------------------------------------
# 3) synthetic cases
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "case_id", [case["id"] for case in REFERENCE["synthetic_cases"]]
)
def test_reference_c01_synthetic_cases(case_id: str) -> None:
    case = next(item for item in REFERENCE["synthetic_cases"] if item["id"] == case_id)
    result = calc_line_sizing(_input_from_dict(case["service_inputs"]))
    _assert_expected(result, case["expected"])


# ---------------------------------------------------------------------------
# 4) 多支路联动
# ---------------------------------------------------------------------------


def test_reference_c01_linked_lines_chain() -> None:
    chain = REFERENCE["linked_chain"]
    base = chain["base_inputs"]
    inputs = [
        _input_from_dict({**base, **item}) for item in chain["inputs"]
    ]
    results = calc_linked_lines(inputs)
    assert len(results) == 2
    for result, expected in zip(results, chain["expected"]):
        _assert_expected(result, expected)
    # 联动语义显式断言
    assert results[1].inlet_pressure_kpa == pytest.approx(
        results[0].outlet_pressure_kpa, rel=_REL
    )
    assert results[1].cumulative_design_total_drop_kpa == pytest.approx(
        results[0].design_total_drop_kpa + results[1].design_total_drop_kpa,
        rel=_REL,
    )
    assert results[1].density_kg_m3 < results[0].density_kg_m3


def test_reference_c01_linked_lines_first_line_ignores_flag() -> None:
    chain = REFERENCE["linked_chain"]
    base = chain["base_inputs"]
    lone = calc_linked_lines(
        [_input_from_dict({**base, "straight_length_m": 20000.0, "linked_to_previous": True})]
    )
    single = calc_line_sizing(
        _input_from_dict({**base, "straight_length_m": 20000.0})
    )
    assert lone == (single,)


def test_reference_c01_linked_lines_unlinked_resets_inlet_and_cumulative() -> None:
    chain = REFERENCE["linked_chain"]
    base = chain["base_inputs"]
    inputs = [
        _input_from_dict({**base, "straight_length_m": 20000.0}),
        _input_from_dict(
            {
                **base,
                "inlet_pressure_kpa": 50.0,
                "straight_length_m": 100.0,
                "linked_to_previous": False,
            }
        ),
    ]
    results = calc_linked_lines(inputs)
    second = results[1]
    assert second.inlet_pressure_kpa == pytest.approx(50.0, rel=_REL)
    assert second.cumulative_design_total_drop_kpa == pytest.approx(
        second.design_total_drop_kpa, rel=_REL
    )
    assert second.density_kg_m3 < results[0].density_kg_m3  # 50 vs 101.325 kPa


def test_reference_c01_linked_lines_empty() -> None:
    assert calc_linked_lines([]) == ()


# ---------------------------------------------------------------------------
# 5) 错误矩阵
# ---------------------------------------------------------------------------


def _base_line_dict() -> dict:
    return dict(REFERENCE["lines"][0]["service_inputs"])


def _assert_input_error(raw: dict) -> None:
    with pytest.raises(PressureDropInputError):
        calc_line_sizing(_input_from_dict(raw))


def test_reference_c01_error_matrix() -> None:
    base = _base_line_dict()

    _assert_input_error({**base, "nominal_size_mm": None})  # 无任何内径来源
    _assert_input_error({**base, "schedule": "SCH999"})
    _assert_input_error({**base, "nominal_size_mm": 999.0})
    _assert_input_error({**base, "nominal_size_in": "99"})
    _assert_input_error({**base, "pipe_material": "unobtainium"})
    _assert_input_error({**base, "mass_flow_kg_h": None})  # 无流量
    _assert_input_error({**base, "volumetric_flow_m3_h": 1.0})  # 两个流量都给
    _assert_input_error({**base, "pipe_material": None})  # 无粗糙度来源
    _assert_input_error({**base, "fluid_phase": "PLASMA"})
    _assert_input_error({**base, "viscosity_cp": 0.0})
    _assert_input_error({**base, "inlet_pressure_kpa": 0.0})
    _assert_input_error({**base, "straight_length_m": -1.0})
    _assert_input_error({**base, "design_margin_pct": -1.0})
    _assert_input_error({**base, "fittings_method": "BOGUS"})
    _assert_input_error(
        {**base, "straight_length_m": 1.0e9}  # 出口压力 ≤ 0
    )
    _assert_input_error(
        {
            **base,
            "fluid_phase": "LIQUID",
            "density_kg_m3": None,
        }
    )
    _assert_input_error(
        {
            **base,
            "fittings": [{"type": "reducer", "quantity": 1}],
            "fittings_method": "EQ_LENGTH",
        }
    )
    _assert_input_error(
        {
            **base,
            "fittings": [
                {"type": "elbow_90", "eq_length_key": "no_such_key", "quantity": 1}
            ],
            "fittings_method": "EQ_LENGTH",
        }
    )
    _assert_input_error(
        {
            **base,
            "inner_diameter_mm": 52.5018,
            "nominal_size_mm": None,
            "fittings": [{"type": "elbow_90", "quantity": 1}],
            "fittings_method": "EQ_LENGTH",
        }
    )


# ---------------------------------------------------------------------------
# 6) 台账守卫
# ---------------------------------------------------------------------------


def test_reference_c01_root_cause_notes_registered() -> None:
    assert [n["id"] for n in REFERENCE["root_cause_notes"]] == [
        "empty_template_lines",
        "xls_outlet_section_value_error",
        "xls_gradient_rounded_constants",
        "xls_laminar_threshold_2100",
        "xls_nps_table_anomalies",
        "xls_roughness_display_inconsistent",
        "design_margin_scope",
        "noise_limit_is_velocity",
    ]


def test_reference_c01_out_of_scope_registered() -> None:
    assert {o["id"] for o in REFERENCE["out_of_scope"]} == {
        "reducer_enlarger_eq_length",
        "pipe_specs_pipe_class_override",
        "imperial_units",
        "five_line_numeric_reconciliation",
        "pressure_drop_item_semantics",
        "xls_e94_sonic_warning",
    }
