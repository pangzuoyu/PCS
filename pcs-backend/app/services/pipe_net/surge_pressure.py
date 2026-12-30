"""PIPE_NET 浪涌压力计算（SPEC §3.2.3 V1.8）。

公式：
  纯流体声速：a_f = √(K/ρ)（水 ≈ 1483 m/s，气 ≈ 400 m/s）
  管道波速（含管壁弹性修正，Wylie & Streeter 1993）：
    a = a_f / √(1 + (K·D)/(E·e)·C₁)
    E：管材弹性模量（API 5L X42~X80 / ASTM A106 / A335；pipe_e_modulus 表）
    e：壁厚
    C₁：管锚固系数（1 - ν²；ν=0.3 → C₁=0.91；两端锚固）
  瞬时关阀（Joukowsky 1898）：ΔP = ρ·a·ΔV
  缓慢关阀（MOC/特征线法）：t_c ≥ 2L/a 时无水锤
  段塞捕集（按 C-15 Beggs-Brill 持液率 → 段塞体积 V_s = L·A·(1-H_L(θ))

P6-6B T3：E 模量从 ``pipe_e_modulus`` 表读取（5 min TTL 缓存）；
DB 不可达时 fallback 到内联 5 等级 X42/X52/X65/X70/X80 圆整值
（30e6 psi = 206.84 GPa）。

Q-7：段塞捕集器尺寸走 C-15 Beggs-Brill 接口（Task A4）。

批 7（014 对账补齐，Worley WS-CA-PR-014）：
  - 管锚固常数 B 按 XLS AF18（薄壁判据 t < d/25）+ AF26 三分支计算：
      薄壁：option1 = 1 - μ/2；option2 = 1 - μ²；option3 = 1
      厚壁：option1 = 2t(1+μ)/d + d(1-μ/2)/(d+t)；
            option2 = 2t(1+μ)/d + d(1-μ²)/(d+t)；
            option3 = 2t(1+μ)/d + d/(d+t)
    默认 config_option=2、μ=0.3、薄壁 → B=0.91（与原硬编码 C₁ 一致）。
  - 慢关阀：XLS A36 ts < tc → "None"，否则警告
    "Spreadsheet will overestimate Surge Pressure for Valve closure time (ts) > Pipe Period (tc)"；
    输出 is_slow_closing 标志 + warning 字段；不改 ΔP 公式（仍为 Joukowsky ρ·a·v）。
  - Table 1（流体 κ/ρ/c）与 Table 2（管材 E/μ）落
    ``data/surge_reference_tables.json``，提供可选参考查表
    （``load_surge_reference_tables`` / ``lookup_surge_liquid_reference`` /
    ``lookup_surge_material_reference``）；``pipe_material`` 仍只接受
    ``pipe_e_modulus`` 表等级，两张表不混。

覆盖范围（Worley 16.3 WS-CA-PR-014 对照）：
- 已覆盖：波速（含管壁弹性修正）、Joukowsky ΔP、管锚固常数 B 的薄壁
  t<d/25 判据与 config option 1/2/3、慢关阀标志（ts > tc 给警告）、
  Table 1/2 可选参考查表（批 7 新增）。
- 未覆盖：`pipe_material` 仍只接受 `pipe_e_modulus` 表等级（API 5L 等），
  不使用 Table 2 材质做 E 输入；段塞捕集走 C-15 接口。
- 算法族差异：ΔP 公式保持 Joukowsky ρ·a·v（不因慢关阀分支改写）；
  默认 config_option=2、μ=0.3 → B=0.91 与原硬编码一致。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from app.services._compound_config_cache import get_pipe_E_modulus_table
from app.services.exceptions import PcsError

# 管材弹性模量（DB 内联 5 等级 fallback：API 5L X42~X80 圆整 30e6 psi
# = 30_000_000 × 6894.76 ≈ 206.84 GPa；DB 不可达时使用）
_PIPE_E_MODULUS_FALLBACK_PA: Final[dict[str, float]] = {
    "X42": 30_000_000 * 6894.76,
    "X52": 30_000_000 * 6894.76,
    "X65": 30_000_000 * 6894.76,
    "X70": 30_000_000 * 6894.76,
    "X80": 30_000_000 * 6894.76,
}


def _load_pipe_E_modulus_table() -> dict[str, float]:
    """5 min TTL 缓存加载管材 E 模量（pipe_e_modulus 表）；DB 不可达时 fallback 到内联 5 等级。

    仿 ``_resolve_hammerschmidt_K`` 模式（_compound_config_cache.py:62）。
    """
    db_table = get_pipe_E_modulus_table()
    return db_table if db_table else _PIPE_E_MODULUS_FALLBACK_PA


# 薄壁判据：t < d/25（XLS AF18）
_THIN_WALL_D_OVER_T: Final[float] = 25.0
# 泊松比默认值（钢材；XLS L25=0.3）
_DEFAULT_POISSON_RATIO: Final[float] = 0.3
# 慢关阀警告文案（XLS A36 原文）
_SLOW_CLOSING_WARNING: Final[str] = (
    "Spreadsheet will overestimate Surge Pressure for Valve closure time "
    "(ts) > Pipe Period (tc)"
)
# Imperial 换算常数
_PA_PER_PSI: Final[float] = 6894.76
_M_PER_FT: Final[float] = 0.3048

# 参考查表（可选；XLS Table 1 / Table 2）
_SURGE_REFERENCE_TABLES_PATH: Final[Path] = (
    Path(__file__).resolve().parents[3] / "data" / "surge_reference_tables.json"
)
_SURGE_REFERENCE_TABLES: Final[dict] = json.loads(
    _SURGE_REFERENCE_TABLES_PATH.read_text(encoding="utf-8")
)


def load_surge_reference_tables() -> dict:
    """返回 XLS Table 1（流体）/ Table 2（管材）参考表（只读约定）。"""
    return _SURGE_REFERENCE_TABLES


def lookup_surge_liquid_reference(name: str) -> dict | None:
    """按名称查 Table 1 流体行（大小写不敏感）；未命中返回 None。"""
    key = name.strip().lower()
    for row in _SURGE_REFERENCE_TABLES["table_1_liquids"]:
        if row["liquid"].strip().lower() == key:
            return row
    return None


def lookup_surge_material_reference(name: str) -> dict | None:
    """按名称查 Table 2 管材行（大小写不敏感）；未命中返回 None。"""
    key = name.strip().lower()
    for row in _SURGE_REFERENCE_TABLES["table_2_materials"]:
        if row["material"].strip().lower() == key:
            return row
    return None


class SurgePressureInputError(PcsError):
    """PIPE_NET 浪涌压力输入不合法（422）。"""

    code = "SURGE_PRESSURE_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class SurgePressureInput:
    """PIPE_NET 浪涌压力输入。

    SI base；imperial_units=True 时输出 imperial 双单位。
    """

    fluid_density_kg_m3: float
    fluid_bulk_modulus_pa: float
    pipe_diameter_m: float
    flow_velocity_m_s: float
    valve_close_time_s: float
    pipe_length_m: float = 1000.0
    wall_thickness_m: float = 0.0
    pipe_material: str = "X65"  # API 5L line pipe（默认；Reference XLS L24 对账）
    imperial_units: bool = False
    config_option: Literal[1, 2, 3] = 2  # XLS AF25：1=仅上游锚固 / 2=全程锚固 / 3=膨胀节
    poisson_ratio: float = _DEFAULT_POISSON_RATIO  # XLS L25（μ）


@dataclass(frozen=True)
class SurgePressureResult:
    """PIPE_NET 浪涌压力结果。"""

    wave_speed_m_s: float
    surge_pressure_pa: float
    critical_close_time_s: float
    is_joukowsky_applicable: bool
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]
    anchor_coefficient_b: float | None = None
    is_thin_walled: bool | None = None
    is_slow_closing: bool = False
    warning: str | None = None


def _validate_input(inp: SurgePressureInput) -> None:
    """校验输入物理量合法性（F2/F5：拒绝非正/负值）。"""
    if inp.fluid_density_kg_m3 <= 0:
        raise SurgePressureInputError(f"ρ={inp.fluid_density_kg_m3} 必须 > 0")
    if inp.fluid_bulk_modulus_pa <= 0:
        raise SurgePressureInputError(f"K={inp.fluid_bulk_modulus_pa} 必须 > 0")
    if inp.pipe_diameter_m <= 0:
        raise SurgePressureInputError(f"D={inp.pipe_diameter_m} 必须 > 0")
    if inp.flow_velocity_m_s <= 0:
        raise SurgePressureInputError(f"V={inp.flow_velocity_m_s} 必须 > 0")
    if inp.valve_close_time_s < 0:
        raise SurgePressureInputError(f"t_c={inp.valve_close_time_s} 不能为负")
    if inp.wall_thickness_m < 0:
        raise SurgePressureInputError(f"e={inp.wall_thickness_m} 不能为负")
    if inp.pipe_length_m <= 0:
        raise SurgePressureInputError(f"L={inp.pipe_length_m} 必须 > 0")
    if inp.config_option not in (1, 2, 3):
        raise SurgePressureInputError(
            f"config_option={inp.config_option!r} 必须是 1/2/3 之一"
        )
    if not (0.0 < inp.poisson_ratio <= 0.5):
        raise SurgePressureInputError(f"poisson_ratio={inp.poisson_ratio} 必须在 (0, 0.5] 内")
    valid_grades = _load_pipe_E_modulus_table()
    if inp.pipe_material not in valid_grades:
        raise SurgePressureInputError(
            f"管材等级 {inp.pipe_material} 必须是 {sorted(valid_grades.keys())} 之一"
        )


def _anchor_coefficient_b(inp: SurgePressureInput, *, is_thin_walled: bool) -> float:
    """XLS AF26 Constant (B/C₁)：薄壁/厚壁 × config 1/2/3。"""
    mu = inp.poisson_ratio
    option = inp.config_option
    if is_thin_walled:
        if option == 1:
            return 1.0 - mu / 2.0
        if option == 2:
            return 1.0 - mu ** 2
        return 1.0
    d = inp.pipe_diameter_m
    e = inp.wall_thickness_m
    axial_term = 2.0 * e * (1.0 + mu) / d
    if option == 1:
        return axial_term + d * (1.0 - mu / 2.0) / (d + e)
    if option == 2:
        return axial_term + d * (1.0 - mu ** 2) / (d + e)
    return axial_term + d / (d + e)


def _wave_speed_with_wall_correction(
    inp: SurgePressureInput,
) -> tuple[float, float, float | None, bool | None]:
    """返回 (a, a_fluid, B, is_thin_walled)：a 含管壁修正；a_fluid 纯流体声速。

    Wylie & Streeter 1993：a = a_f / √(1 + (K·D)/(E·e)·B)
    B 按 XLS AF18/AF26 计算；e=0 时 → 纯流体声速（向后兼容，F3），
    B 与 is_thin_walled 返回 None。
    E 模量从 ``pipe_e_modulus`` 表读取（5 min TTL 缓存）；
    DB 不可达时 fallback 到内联 5 等级 X42~X80 圆整值。
    """
    a_fluid = math.sqrt(inp.fluid_bulk_modulus_pa / inp.fluid_density_kg_m3)
    if inp.wall_thickness_m <= 0.0:
        return a_fluid, a_fluid, None, None
    is_thin_walled = inp.wall_thickness_m < inp.pipe_diameter_m / _THIN_WALL_D_OVER_T
    b = _anchor_coefficient_b(inp, is_thin_walled=is_thin_walled)
    e_table = _load_pipe_E_modulus_table()
    e_modulus = e_table[inp.pipe_material]
    correction = (
        inp.fluid_bulk_modulus_pa * inp.pipe_diameter_m
        / (e_modulus * inp.wall_thickness_m)
        * b
    )
    a = a_fluid / math.sqrt(1.0 + correction)
    return a, a_fluid, b, is_thin_walled


def calc_water_hammer_surge(inp: SurgePressureInput) -> SurgePressureResult:
    """计算 PIPE_NET 浪涌压力（Joukowsky + MOC 临界关阀）。"""
    _validate_input(inp)
    a, _a_fluid, b, is_thin_walled = _wave_speed_with_wall_correction(inp)
    # Joukowsky 1898：ΔP = ρ·a·ΔV
    delta_p = inp.fluid_density_kg_m3 * a * inp.flow_velocity_m_s
    # 临界关阀时间（MOC 边界）：t_c_critical = 2L/a
    t_c_critical = 2.0 * inp.pipe_length_m / a
    is_joukowsky = inp.valve_close_time_s < t_c_critical
    # XLS A36：ts < tc → "None"，否则警告（严格 ts < tc 才为 None）
    is_slow_closing = not is_joukowsky
    warning = _SLOW_CLOSING_WARNING if is_slow_closing else None

    imperial: dict[str, float] | None = None
    if inp.imperial_units:
        imperial = {
            "wave_speed_ft_s": a / _M_PER_FT,
            "surge_pressure_psi": delta_p / _PA_PER_PSI,
            "critical_close_time_s": t_c_critical,
        }

    return SurgePressureResult(
        wave_speed_m_s=a,
        surge_pressure_pa=delta_p,
        critical_close_time_s=t_c_critical,
        is_joukowsky_applicable=is_joukowsky,
        imperial_conversion=imperial,
        formula_ref={
            "wave_speed": (
                "a = √(K/ρ) [纯流体声速，含管壁修正时"
                " a = a_f/√(1+(K·D)/(E·e)·B)，B 按 XLS AF18/AF26，"
                "Wylie & Streeter 1993]"
            ),
            "joukowsky": "ΔP = ρ·a·ΔV [Joukowsky 1898 瞬时关阀]",
            "critical_close_time": "t_c_critical = 2L/a [MOC 缓慢关阀边界]",
        },
        anchor_coefficient_b=b,
        is_thin_walled=is_thin_walled,
        is_slow_closing=is_slow_closing,
        warning=warning,
    )


__all__ = [
    "SurgePressureInput",
    "SurgePressureResult",
    "SurgePressureInputError",
    "calc_water_hammer_surge",
    "load_surge_reference_tables",
    "lookup_surge_liquid_reference",
    "lookup_surge_material_reference",
]
