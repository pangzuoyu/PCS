"""P6-5+C-13 PIPE_NET 浪涌压力（水锤 + 段塞）单元测试。

覆盖：
1. 瞬时关阀 Joukowsky ΔP = ρ·a·ΔV（a = √(K/ρ)，Step 1 RED→GREEN）
2. 缓慢关阀 t_c ≥ 2L/a → is_joukowsky_applicable=False（Step 5）
3. imperial_units=True → surge_pressure_psi 对账（Step 5）
4. 边界：管径 ≤ 0 → SurgePressureInputError
5. 边界：流速 ≤ 0 → SurgePressureInputError
6. 边界：负值 ρ/K/t_c/wall_thickness → SurgePressureInputError
7. 含管壁修正：壁厚 > 0 → a < a_fluid（Wylie & Streeter 1993）

公式溯源：
- 纯流体声速 a_f = √(K/ρ)
- 管壁修正 a = a_f / √(1 + (K·D)/(E·e)·C₁)（Wylie & Streeter 1993）
- Joukowsky 1898：瞬时关阀 ΔP = ρ·a·ΔV
- 临界关阀 t_c_critical = 2L/a
"""
from __future__ import annotations

import json
import math
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from app.services.pipe_net.surge_pressure import (
    SurgePressureInput,
    SurgePressureInputError,
    calc_water_hammer_surge,
    load_surge_reference_tables,
    lookup_surge_liquid_reference,
    lookup_surge_material_reference,
)

# ---------------------------------------------------------------------------
# Golden fixture（参考数据）
# ---------------------------------------------------------------------------

_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "golden_surge_water_hammer.json"
GOLDEN = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1) Joukowsky 瞬时关阀（Step 1 RED→GREEN）
# ---------------------------------------------------------------------------


def test_water_hammer_joukowsky_sudden_valve_closure():
    """瞬时关阀水锤 ΔP = ρ·a·ΔV（a = √(K/ρ)）。

    水 ρ=999, K=2.2e9 Pa → a = √(2.2e9/999) ≈ 1483 m/s
    ΔV = 2.0 m/s → ΔP = 999·1483·2.0 ≈ 2.96e6 Pa ≈ 2.96 MPa
    """
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        imperial_units=False,
    )
    result = calc_water_hammer_surge(inp)
    expected_a = math.sqrt(2.2e9 / 999.0)
    expected_dp = 999.0 * expected_a * 2.0
    assert math.isclose(result.wave_speed_m_s, expected_a, rel_tol=1e-3)
    assert math.isclose(result.surge_pressure_pa, expected_dp, rel_tol=1e-3)


# ---------------------------------------------------------------------------
# 2) 缓慢关阀 MOC 边界（Step 5：t_c > 2L/a）
# ---------------------------------------------------------------------------


def test_water_hammer_slow_closure_no_joukowsky():
    """t_c > 2L/a 时缓慢关阀不触发完整水锤。

    a ≈ 1483 m/s，L=1000m → t_c_critical ≈ 1.348s；t_c=10s > 临界。
    """
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=10.0,
        pipe_length_m=1000.0,
    )
    result = calc_water_hammer_surge(inp)
    assert result.is_joukowsky_applicable is False
    expected_t_c = 2.0 * 1000.0 / math.sqrt(2.2e9 / 999.0)
    assert math.isclose(result.critical_close_time_s, expected_t_c, rel_tol=1e-3)


# ---------------------------------------------------------------------------
# 3) Imperial 双单位对账（Step 5：F1）
# ---------------------------------------------------------------------------


def test_water_hammer_imperial_units():
    """imperial_units=True 时 ΔP 应正确转换为 psi（6894.76 Pa/psi）。"""
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        imperial_units=True,
    )
    result = calc_water_hammer_surge(inp)
    assert result.imperial_conversion is not None
    expected_psi = result.surge_pressure_pa / 6894.76
    assert math.isclose(
        result.imperial_conversion["surge_pressure_psi"], expected_psi, rel_tol=1e-6
    )
    expected_ft_s = result.wave_speed_m_s / 0.3048
    assert math.isclose(
        result.imperial_conversion["wave_speed_ft_s"], expected_ft_s, rel_tol=1e-6
    )


# ---------------------------------------------------------------------------
# 4) 边界：管径 ≤ 0 → 拒绝（F2）
# ---------------------------------------------------------------------------


def test_surge_pressure_diameter_zero_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.0,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_diameter_negative_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=-0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


# ---------------------------------------------------------------------------
# 5) 边界：流速 ≤ 0 → 拒绝（F2）
# ---------------------------------------------------------------------------


def test_surge_pressure_velocity_zero_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=0.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_velocity_negative_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=-1.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


# ---------------------------------------------------------------------------
# 6) 边界：负值 ρ/K/t_c/wall_thickness → 拒绝（F5）
# ---------------------------------------------------------------------------


def test_surge_pressure_negative_density_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=-1.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_negative_bulk_modulus_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=-1.0,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_negative_close_time_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=-1.0,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_negative_wall_thickness_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=-0.005,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_pressure_unknown_material_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=0.005,
        pipe_material="UNKNOWN_MATERIAL",
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


# ---------------------------------------------------------------------------
# 7) 管壁修正：壁厚 > 0 → a < a_fluid（Wylie & Streeter 1993；H-4 v2 fix）
# ---------------------------------------------------------------------------


def test_wave_speed_wall_correction_reduces_velocity():
    """薄壁（e < D/25）+ API 5L X65 → a < 纯流体声速（管壁弹性修正生效）。

    P6-6B T3 起 pipe_material 走 pipe_e_modulus CONFIG 表（API 5L X65=30e6 psi
    = 206.8428 GPa 工程圆整值）。批 7 起 B 按 XLS AF18/AF26：D=0.1, e=0.002
    < D/25=0.004 → 薄壁；config 2 → B = 1-μ² = 0.91。
    """
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=0.002,
        pipe_material="X65",
    )
    result = calc_water_hammer_surge(inp)
    a_fluid = math.sqrt(2.2e9 / 999.0)
    # 修正项（用 X65=30e6 psi=206.8428e9 工程圆整值）
    E = 30_000_000 * 6894.76
    c1 = 0.91
    correction = (2.2e9 * 0.1) / (E * 0.002) * c1
    expected_a = a_fluid / math.sqrt(1.0 + correction)
    assert math.isclose(result.wave_speed_m_s, expected_a, rel_tol=1e-3)
    assert result.is_thin_walled is True
    assert result.anchor_coefficient_b == pytest.approx(c1, rel=1e-12)
    # 修正后声速严格小于纯流体声速
    assert result.wave_speed_m_s < a_fluid


def test_wave_speed_thick_wall_uses_xls_af26_formula():
    """批 7：厚壁（e >= D/25）走 XLS AF26 厚壁分支 B=2t(1+μ)/d + d(1-μ²)/(d+t)。"""
    d, e, mu = 0.1, 0.006, 0.3
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=d,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=e,
        pipe_material="X65",
        config_option=2,
        poisson_ratio=mu,
    )
    result = calc_water_hammer_surge(inp)
    expected_b = 2.0 * e * (1.0 + mu) / d + d * (1.0 - mu**2) / (d + e)
    assert result.is_thin_walled is False
    assert result.anchor_coefficient_b == pytest.approx(expected_b, rel=1e-12)
    E = 30_000_000 * 6894.76
    a_fluid = math.sqrt(2.2e9 / 999.0)
    expected_a = a_fluid / math.sqrt(1.0 + (2.2e9 * d) / (E * e) * expected_b)
    assert result.wave_speed_m_s == pytest.approx(expected_a, rel=1e-9)


@pytest.mark.parametrize(
    ("config_option", "expected_b"),
    [(1, 0.85), (2, 0.91), (3, 1.0)],
)
def test_config_option_thin_wall_coefficients(config_option: int, expected_b: float):
    """批 7：薄壁 config 1/2/3 → B = 1-μ/2 / 1-μ² / 1（XLS AF26）。"""
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=0.002,
        pipe_material="X65",
        config_option=config_option,  # type: ignore[arg-type]
    )
    result = calc_water_hammer_surge(inp)
    assert result.anchor_coefficient_b == pytest.approx(expected_b, rel=1e-12)


def test_slow_closing_flag_and_warning():
    """批 7：XLS A36 ts >= tc → is_slow_closing True + 警告；ts < tc 无警告。"""
    fast = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        pipe_length_m=100.0,
    )
    fast_result = calc_water_hammer_surge(fast)
    assert fast_result.is_slow_closing is False
    assert fast_result.warning is None

    slow = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=10.0,
        pipe_length_m=1000.0,
    )
    slow_result = calc_water_hammer_surge(slow)
    assert slow_result.is_slow_closing is True
    assert slow_result.is_joukowsky_applicable is False
    assert slow_result.warning == (
        "Spreadsheet will overestimate Surge Pressure for Valve closure time "
        "(ts) > Pipe Period (tc)"
    )


def test_invalid_config_option_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        config_option=4,  # type: ignore[arg-type]
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_invalid_poisson_ratio_raises():
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        poisson_ratio=0.6,
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_surge_reference_tables_lookup():
    """批 7：Table 1/2 可选参考查表（data/surge_reference_tables.json）。"""
    tables = load_surge_reference_tables()
    assert len(tables["table_1_liquids"]) == 6
    assert len(tables["table_2_materials"]) == 8

    water = lookup_surge_liquid_reference("water")
    assert water is not None
    assert water["bulk_modulus_mn_m2"] == [2193.0, 2193.0]
    assert water["density_kg_m3"] == [998.0, 998.0]
    assert water["sonic_velocity_m_s"] == [1482.0, 1482.0]
    assert lookup_surge_liquid_reference("Mercury") is None

    steel = lookup_surge_material_reference("Steel")
    assert steel is not None
    assert steel["youngs_modulus_gn_m2"] == [200.0, 210.0]
    assert lookup_surge_material_reference("Unobtainium") is None


def test_reference_table_material_does_not_bypass_pipe_material_contract():
    """Table 2 的 'Steel' 不能作为 pipe_material 入参（仍须 pipe_e_modulus 等级）。"""
    assert lookup_surge_material_reference("Steel") is not None
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=0.002,
        pipe_material="Steel",
    )
    with pytest.raises(SurgePressureInputError):
        calc_water_hammer_surge(inp)


def test_wave_speed_zero_wall_thickness_pure_fluid():
    """wall_thickness_m=0 → a == a_fluid（向后兼容，F3）。"""
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
        wall_thickness_m=0.0,
    )
    result = calc_water_hammer_surge(inp)
    a_fluid = math.sqrt(2.2e9 / 999.0)
    assert math.isclose(result.wave_speed_m_s, a_fluid, rel_tol=1e-9)


# ---------------------------------------------------------------------------
# 8) 不可变结果（frozen dataclass，与 A1/A2 模式一致）
# ---------------------------------------------------------------------------


def test_surge_pressure_result_is_frozen():
    """SurgePressureResult 必须 frozen（frozen=True）；不允许修改。"""
    inp = SurgePressureInput(
        fluid_density_kg_m3=999.0,
        fluid_bulk_modulus_pa=2.2e9,
        pipe_diameter_m=0.1,
        flow_velocity_m_s=2.0,
        valve_close_time_s=0.0,
    )
    result = calc_water_hammer_surge(inp)
    with pytest.raises(FrozenInstanceError):
        result.wave_speed_m_s = 0.0  # type: ignore[misc]


# ---------------------------------------------------------------------------
# 8) Golden fixture 一致性（参考）
# ---------------------------------------------------------------------------


def test_golden_joukowsky_reference_matches():
    """Golden fixture 中 Joukowsky 参考值应等于实现输出。"""
    ref = GOLDEN["joukowsky_water_quick_closure"]
    inp = SurgePressureInput(
        fluid_density_kg_m3=ref["fluid_density_kg_m3"],
        fluid_bulk_modulus_pa=ref["fluid_bulk_modulus_pa"],
        pipe_diameter_m=ref["pipe_diameter_m"],
        flow_velocity_m_s=ref["flow_velocity_m_s"],
        valve_close_time_s=ref["valve_close_time_s"],
        imperial_units=False,
    )
    result = calc_water_hammer_surge(inp)
    assert math.isclose(
        result.surge_pressure_pa, ref["expected_surge_pressure_pa"], rel_tol=1e-3
    )
    assert math.isclose(result.wave_speed_m_s, ref["expected_wave_speed_m_s"], rel_tol=1e-3)
