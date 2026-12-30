"""批 4：C-06 气体热值 vs Worley 16.3 WS-CA-PR-006 全 64 化合物对账测试。

数据源：sample/Process caculation from Worley/16.3 Standard Calculation/WS-CA-PR-006.xls
（只读）；fixture：tests/services/common/fixtures/reference_c06_heating_value.json。

对账范围（批 4 收敛后）：

1. **全 64 化合物 aggregate 快照回归**：service 返回与 fixture 快照逐字段一致
   （含全烟气与燃烧产物两个口径）。
2. **XLS F96~F125 直接对账**：经换算因子（15°C vs 60°F；理论空气 O2 分数已统一 0.20946）后
   rel=1e-3；锚点 F96/F100/F101/F104/F105/F108/F112/F117~F123/F125。
3. **逐化合物表对账**：64 行 MW/HHV/LHV/原子数/来源逐条核对，2dp 反算
   rel=2e-3（水 2.47 MJ/kg 舍入主导）。
4. **覆盖守卫**：64 行 XLS 映射全部命中，缺失清单 = 0；root_cause_notes /
   out_of_scope 登记不漂移。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from app.services.common_service import _COMPOUND_ATOMS, CommonService

_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "reference_c06_heating_value.json"
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))

_CASE = REFERENCE["cases"][0]
_COMPOUND_ROWS = _CASE["xls_inputs"]["compositions_full_64"][
    "compound_heating_values_from_xls"
]
_UF = REFERENCE["unit_conversion_factors"]


def _run_case() -> object:
    return CommonService.calculate_gas_heating_value(
        compositions=_CASE["service_input"]["compositions"],
        excess_air_pct=_CASE["service_input"]["excess_air_pct"],
    )


# ---------------------------------------------------------------------------
# 1) 全 64 化合物 aggregate 快照回归
# ---------------------------------------------------------------------------


def test_reference_c06_case_reconciliation() -> None:
    case = _CASE
    rel = case["tolerance"]["rel"]
    result = _run_case()
    expected = case["expected_service_full_64"]

    scalar_keys = [
        "feed_mw_kg_per_kmol",
        "hhv_mj_per_sm3",
        "hhv_btu_per_scf",
        "lhv_mj_per_sm3",
        "lhv_btu_per_scf",
        "stoichiometric_air_sm3_per_sm3",
        "flue_gas_sm3_per_sm3",
        "flue_gas_mw_kg_per_kmol",
        "combustion_products_sm3_per_sm3",
        "combustion_products_mw_kg_per_kmol",
    ]
    for key in scalar_keys:
        actual = getattr(result, key)
        exp = expected[key]
        assert actual == pytest.approx(exp, rel=rel), (
            f"{case['id']}.{key}: PCS={actual!r} vs snapshot={exp!r}"
        )

    for key, exp in expected["flue_gas_composition"].items():
        assert result.flue_gas_composition[key] == pytest.approx(exp, rel=rel), (
            f"flue_gas_composition[{key!r}]: PCS={result.flue_gas_composition[key]!r}"
        )
    assert set(result.flue_gas_composition) == {"CO2", "H2O", "SO2", "N2", "O2"}

    for key, exp in expected["combustion_products_composition"].items():
        assert result.combustion_products_composition[key] == pytest.approx(
            exp, rel=rel
        ), f"combustion_products_composition[{key!r}]"

    # 5 键全烟气组成不含惰性直通产物（Cl2/He/HCl，本例合计 ≈0.00135）
    assert sum(result.flue_gas_composition.values()) == pytest.approx(
        1.0, abs=2e-3
    )
    # 产物组成 8 键均 6dp 舍入，合计容差 1e-2
    assert sum(result.combustion_products_composition.values()) == pytest.approx(
        1.0, rel=1e-2
    )


def test_reference_c06_hhv_lhv_structural() -> None:
    sa = REFERENCE["structural_asserts"]
    result = _run_case()
    assert sa["hhv_mj_per_sm3_gt"] < result.hhv_mj_per_sm3 < sa["hhv_mj_per_sm3_lt"]
    assert sa["lhv_mj_per_sm3_gt"] < result.lhv_mj_per_sm3 < sa["lhv_mj_per_sm3_lt"]
    assert result.hhv_mj_per_sm3 > result.lhv_mj_per_sm3
    assert result.stoichiometric_air_sm3_per_sm3 > sa["stoich_air_min"]
    assert all(math.isfinite(v) for v in result.combustion_products_composition.values())


# ---------------------------------------------------------------------------
# 2) XLS F96~F125 直接对账（换算后 rel=1e-3）
# ---------------------------------------------------------------------------


def test_reference_c06_xls_aggregate_reconciliation() -> None:
    case = _CASE
    rel = case["tolerance"]["rel"]
    result = _run_case()
    xls = case["xls_inputs"]["expected_aggregate_xls_full_64"]
    vm_ratio = _UF["sm3_per_kmol_over_vm15"]
    air_ratio = _UF["air_o2_ratio_pcs_to_xls"]

    assert result.feed_mw_kg_per_kmol == pytest.approx(
        xls["feed_mw_kg_per_kmol"], rel=rel
    ), "F96 feed MW"

    # 15°C (XLS) ↔ 60°F (PCS) 标准体积换算
    assert result.hhv_mj_per_sm3 * vm_ratio == pytest.approx(
        xls["hhv_mj_per_sm3"], rel=rel
    ), "F100 GHV MJ/Sm³"
    assert result.hhv_btu_per_scf * vm_ratio == pytest.approx(
        xls["hhv_btu_per_scf"], rel=rel
    ), "F101 GHV Btu/scf"
    assert result.lhv_mj_per_sm3 * vm_ratio == pytest.approx(
        xls["lhv_mj_per_sm3"], rel=rel
    ), "F104 NHV MJ/Sm³"
    assert result.lhv_btu_per_scf * vm_ratio == pytest.approx(
        xls["lhv_btu_per_scf"], rel=rel
    ), "F105 NHV Btu/scf"

    # 理论空气 O2 分数已统一 0.20946（air_ratio=1.0）
    assert result.stoichiometric_air_sm3_per_sm3 * air_ratio == pytest.approx(
        xls["stoichiometric_air_sm3_per_sm3"], rel=rel
    ), "F108 stoichiometric air"

    # F112 / F117~F123 / F125 为燃烧产物口径（不含空气 N2 与过量 O2）
    assert result.combustion_products_sm3_per_sm3 == pytest.approx(
        xls["flue_gas_sm3_per_sm3"], rel=rel
    ), "F112 flue gas generation (products)"
    for key, exp in xls["flue_gas_composition_xls"].items():
        assert result.combustion_products_composition[key] == pytest.approx(
            exp, rel=rel
        ), f"F117~F123 products composition[{key!r}]"
    assert result.combustion_products_composition["Ar"] == 0.0
    assert result.combustion_products_mw_kg_per_kmol == pytest.approx(
        xls["flue_gas_mw_kg_per_kmol_xls"], rel=rel
    ), "F125 products MW"

    # 全烟气口径自洽：全烟气 = 燃烧产物 + 空气 N2（化学计量，无过量 O2）
    expected_flue_total = (
        result.combustion_products_sm3_per_sm3
        + result.stoichiometric_air_sm3_per_sm3 * 0.79
    )
    assert result.flue_gas_sm3_per_sm3 == pytest.approx(expected_flue_total, rel=rel)

    expected_full_mw = (
        result.combustion_products_mw_kg_per_kmol
        * result.combustion_products_sm3_per_sm3
        + 28.0134 * result.stoichiometric_air_sm3_per_sm3 * 0.79
    ) / result.flue_gas_sm3_per_sm3
    assert result.flue_gas_mw_kg_per_kmol == pytest.approx(expected_full_mw, rel=rel)
    # 全烟气被空气 N2（28.01）拉低，应低于燃烧产物 MW
    assert result.flue_gas_mw_kg_per_kmol < result.combustion_products_mw_kg_per_kmol


# ---------------------------------------------------------------------------
# 3) 逐化合物表对账（64 行）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "row",
    _COMPOUND_ROWS,
    ids=[f"r{r['r']}-{r['cas']}" for r in _COMPOUND_ROWS],
)
def test_reference_c06_per_compound_table(row: dict) -> None:
    cas = row["cas"]
    data = CommonService._load_compound_data()
    assert cas in data, f"CAS {cas} 未进入 service 表"
    cd = data[cas]
    assert cd["mw_g_mol"] == pytest.approx(row["mw"], rel=1e-9)
    assert cd["hhv_mj_kg"] == pytest.approx(row["hhv_mj_kg"], abs=1e-9)
    assert cd["lhv_mj_kg"] == pytest.approx(row["lhv_mj_kg"], abs=1e-9)
    assert cd["source"] == "WORLEY_WS_CA_PR_006"
    assert tuple(_COMPOUND_ATOMS[cas]) == tuple(row["atoms_c_h_n_s_o"])

    vm15 = _UF["vm15_m3_per_kmol"]
    if row["xls_j_mj_per_sm3"] > 0:
        derived_j = cd["hhv_mj_kg"] * row["mw"] / vm15
        assert derived_j == pytest.approx(row["xls_j_mj_per_sm3"], rel=2e-3), (
            f"r{row['r']} {cas} HHV 反算"
        )
    else:
        assert cd["hhv_mj_kg"] == 0.0
    if row["xls_h_mj_per_sm3"] > 0:
        derived_h = cd["lhv_mj_kg"] * row["mw"] / vm15
        assert derived_h == pytest.approx(row["xls_h_mj_per_sm3"], rel=2e-3), (
            f"r{row['r']} {cas} LHV 反算"
        )
    else:
        assert cd["lhv_mj_kg"] == 0.0


# ---------------------------------------------------------------------------
# 4) formula_ref 与覆盖/台账守卫
# ---------------------------------------------------------------------------


def test_reference_c06_formula_ref_subset_coverage() -> None:
    result = _run_case()
    expected_cas = {r["cas"] for r in _CASE["service_input"]["compositions"]}
    assert set(result.formula_ref) == expected_cas
    assert set(result.formula_ref.values()) == {"WORLEY_WS_CA_PR_006"}


def test_reference_c06_coverage_and_missing_ledger() -> None:
    xls_row_map = _CASE["xls_inputs"]["compositions_full_64"]["row_index_map"]
    xls_cas = {r["cas"] for r in xls_row_map}
    service_cas = {r["cas"] for r in _CASE["service_input"]["compositions"]}

    assert len(xls_row_map) == 64
    assert [r["r"] for r in xls_row_map] == list(range(20, 84))
    assert len(REFERENCE["missing_compounds"]["list"]) == 0
    assert service_cas == xls_cas

    rc_ids = {n["id"] for n in REFERENCE["root_cause_notes"]}
    assert rc_ids == {
        "worley_ws_ca_pr_006_table_adopted",
        "xls_constants_and_standard_conditions",
    }
    oos_ids = {n["id"] for n in REFERENCE["out_of_scope"]}
    assert oos_ids == {"excess_air_computation"}


def test_reference_c06_fixture_structure_valid() -> None:
    assert len(REFERENCE["cases"]) == 1
    case = REFERENCE["cases"][0]
    required_keys = {
        "id",
        "xls_inputs",
        "service_input",
        "expected_service_full_64",
        "tolerance",
    }
    assert required_keys <= case.keys()

    xls_keys = {
        "feed_mw_kg_per_kmol",
        "hhv_mj_per_sm3",
        "hhv_btu_per_scf",
        "lhv_mj_per_sm3",
        "lhv_btu_per_scf",
        "stoichiometric_air_sm3_per_sm3",
        "flue_gas_sm3_per_sm3",
        "flue_gas_mw_kg_per_kmol_xls",
        "flue_gas_composition_xls",
    }
    actual_xls_keys = case["xls_inputs"]["expected_aggregate_xls_full_64"].keys()
    assert xls_keys <= actual_xls_keys

    compound_rows = case["xls_inputs"]["compositions_full_64"][
        "compound_heating_values_from_xls"
    ]
    assert len(compound_rows) == 64
    assert [r["r"] for r in compound_rows] == list(range(20, 84))
