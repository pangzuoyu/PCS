"""API 2000 7th Ed 储罐通风（emergency/fire/vacuum）工况（SPEC §3.5.1 V1.4）。

4 工况：
  - NORMAL（已有 breathing_valve_service 提供；本任务占位 Q=0）
  - EMERGENCY（API 2000 §3.5：进料失效+火灾耦合，Q = 1.5 × FIRE）
  - FIRE（API 2000 §3.4：wetted area 法，Q(W) = 43192·F·A^0.82 SI）
  - VACUUM（API 2000 §3.6：抽出失效，Q(m³/h) = 1013·A）

调用 C-12 公共服务（D7 接口冻结，ADR-0041 v7）：
  - calc_wetted_area 算 wetted_area_m2（火灾工况必用；调用方传 vessel_geometry 时）

公式溯源（API 2000 7th Ed §3.4 火灾工况 SI 严格换算）：
  imperial 原式 Q(Btu/hr) = 21000·F·A_ft²^0.82
  A_ft² = A_m² × 10.7639
  Q_Btu_hr = 21000 × F × (10.7639·A_m²)^0.82
  Q_W = Q_Btu_hr × 0.293071 = 43192·F·A_m²^0.82
  验算：21000 × 0.293071 × 7.0178 ≈ 43187.6 ≈ 43192 ✓

覆盖范围（Worley 16.3 WS-CA-PR-024 对照）：
- 已覆盖：FIRE 火灾工况 Q_W 与空气当量 `air_equivalent_nm3_h`
  （881.55 换算，对齐 XLS F24）；旧 `required_relief_rate_m3_h` 保留为
  legacy 非空气当量。NORMAL/THERMAL 呼吸与润湿面积由
  `api2000_normal_venting_service` 补齐（批 2）。
- 未覆盖：EMERGENCY / VACUUM 无 Worley XLS 基准（保持现状并登记）。
- 组合入口 `calc_api2000_emergency_with_wetted_area` 把 024 润湿面积接进本服务。
- 算法族差异：EMERGENCY 为 1.5×FIRE、VACUUM=1013·A 的 API 2000 7th 口径。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Final, Literal

from app.services.exceptions import PcsError
from app.services.psv.api2000_normal_venting_service import (
    Api2000WettedAreaInput,
    Api2000WettedAreaResult,
    calc_api2000_wetted_area,
)
from app.services.vessel.vessel_service import (
    WettedAreaInput,
    calc_wetted_area,
)

# N-1 v4 BLOCKER：43192（v3 误算 43838；非 709200 imperial 原式）
_API2000_FIRE_COEFF_W: Final[float] = 43192.0
# API 2000 7th §3.6 真空工况：Q(m³/h) = 1013·A
_API2000_VACUUM_COEFF: Final[float] = 1013.0
# EMERGENCY 系数（进料失效 + 火灾耦合）
_API2000_EMERGENCY_MULTIPLIER: Final[float] = 1.5
# 环境因子默认（储罐无保温）
_FIRE_ENV_FACTOR_DEFAULT: Final[float] = 1.0
# W → m³/h 经验换算（legacy：仅为旧字段 required_relief_rate_m3_h 保留，非空气当量）
_W_TO_M3H: Final[float] = 0.86
# Worley REF-PR-024 F24 空气当量换算系数：
# air_equivalent_nm3_h = 881.55·Q_W·F/(1000·L)·sqrt((T+273.15)/MW)
_AIR_EQUIVALENT_COEFF: Final[float] = 881.55
# imperial 双单位换算系数
_BTU_HR_PER_W: Final[float] = 3.41214
_GALLON_US_PER_M3: Final[float] = 264.172
_FT2_PER_M2: Final[float] = 10.7639

Scenario = Literal["NORMAL", "EMERGENCY", "FIRE", "VACUUM"]


class Api2000InputError(PcsError):
    """API 2000 通风量输入校验失败（422）。"""

    code = "API2000_RELIEF_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class Api2000ReliefInput:
    """API 2000 通风量计算输入（frozen dataclass）。

    物理量 SI 单位：体积 m³、面积 m²、压力 kPa、热输入 W。
    """

    tank_volume_m3: float
    wetted_area_m2: float
    design_pressure_kpa: float
    vacuum_pressure_kpa: float
    fire_heat_input_w: float | None
    vessel_geometry: WettedAreaInput | None = None
    environment_factor: float = _FIRE_ENV_FACTOR_DEFAULT
    scenario: Scenario = "FIRE"
    imperial_units: bool = False
    # 空气当量（Nm³/h air）所需物性；三项齐全且 FIRE/EMERGENCY 时计算
    latent_heat_kj_kg: float | None = None
    relieving_temp_c: float | None = None
    molecular_weight_g_mol: float | None = None


@dataclass(frozen=True)
class Api2000ReliefResult:
    """API 2000 通风量计算结果（frozen dataclass）。

    字段：
      - required_relief_rate_w: 火灾/紧急工况热输入率 W
      - required_relief_rate_m3_h: legacy 字段（旧口径：FIRE/EMERGENCY 为 Q_W×0.86，
        VACUUM 为 1013·A；FIRE/EMERGENCY 值非空气当量，勿用于空气当量选型）
      - air_equivalent_nm3_h: Worley F24 口径空气当量 Nm³/h，物性缺失时 None
      - scenario_used: 实际使用工况
      - formula_used: 本工况公式描述
      - imperial_conversion: imperial 双单位输出（imperial_units=True 时填充）
      - formula_ref: 公式溯源（fire/vacuum/emergency/wetted_area_source 4 项）
    """

    required_relief_rate_w: float
    required_relief_rate_m3_h: float
    scenario_used: Scenario
    formula_used: str
    imperial_conversion: dict[str, float] | None
    formula_ref: dict[str, str]
    air_equivalent_nm3_h: float | None = None


@dataclass(frozen=True)
class Api2000EmergencyWithAreaResult:
    """024 润湿面积 → API 2000 紧急工况的组合结果。"""

    wetted_area: Api2000WettedAreaResult
    relief: Api2000ReliefResult


def calc_api2000_emergency_with_wetted_area(
    area_input: Api2000WettedAreaInput,
    relief_input: Api2000ReliefInput,
) -> Api2000EmergencyWithAreaResult:
    """先用 024 润湿面积公式算面积，再喂给紧急工况计算。

    ``relief_input.vessel_geometry`` 与 024 润湿面积互斥（C-12 几何 / 024 口径
    不猜谁优先）：非 None 抛 ``Api2000InputError``。
    """
    if relief_input.vessel_geometry is not None:
        raise Api2000InputError(
            "vessel_geometry 与 024 润湿面积互斥，不能同时提供"
        )
    area = calc_api2000_wetted_area(area_input)
    relief = calc_api2000_relief_capacity(
        replace(relief_input, wetted_area_m2=area.wetted_area_m2)
    )
    return Api2000EmergencyWithAreaResult(wetted_area=area, relief=relief)


def _validate_input(inp: Api2000ReliefInput) -> None:
    """F2 边界 + environment_factor ∈ [0, 1] 校验。"""
    if inp.tank_volume_m3 <= 0:
        raise Api2000InputError(f"V={inp.tank_volume_m3} 必须 > 0")
    if inp.wetted_area_m2 < 0:
        raise Api2000InputError(f"A_wetted={inp.wetted_area_m2} 不能为负")
    if inp.design_pressure_kpa < 0 or inp.vacuum_pressure_kpa < 0:
        raise Api2000InputError("压力不能为负")
    if not (0.0 <= inp.environment_factor <= 1.0):
        raise Api2000InputError(f"F={inp.environment_factor} 越界 [0, 1]")
    if inp.latent_heat_kj_kg is not None and inp.latent_heat_kj_kg <= 0:
        raise Api2000InputError(f"L={inp.latent_heat_kj_kg} 必须 > 0")
    if inp.relieving_temp_c is not None and inp.relieving_temp_c <= -273.15:
        raise Api2000InputError(f"T={inp.relieving_temp_c} °C 必须 > -273.15")
    if inp.molecular_weight_g_mol is not None and inp.molecular_weight_g_mol <= 0:
        raise Api2000InputError(f"MW={inp.molecular_weight_g_mol} 必须 > 0")


def calc_api2000_relief_capacity(inp: Api2000ReliefInput) -> Api2000ReliefResult:
    """API 2000 7th Ed 通风量计算（SPEC §3.5.1 V1.4）。

    计算项：
      - NORMAL：Q=0（委派 breathing_valve_service）
      - FIRE：Q(W) = 43192·F·A_wetted^0.82 SI
      - VACUUM：Q(m³/h) = 1013·A_wetted
      - EMERGENCY：Q = 1.5 × FIRE（同 SI 单位）

    vessel_geometry 非 None 时调 C-12 calc_wetted_area（D7 接口冻结）覆盖 inp.wetted_area_m2。

    Args:
        inp: Api2000ReliefInput（frozen）

    Returns:
        Api2000ReliefResult（frozen）

    Raises:
        Api2000InputError: 输入校验失败（F2 V/A 极值、F 环境因子越界）
    """
    _validate_input(inp)

    a_wetted_used = inp.wetted_area_m2
    if inp.vessel_geometry is not None:
        wa_result = calc_wetted_area(inp.vessel_geometry)
        a_wetted_used = wa_result.wetted_area_m2

    if inp.scenario == "FIRE":
        q_w = _API2000_FIRE_COEFF_W * inp.environment_factor * a_wetted_used ** 0.82
        q_m3_h = q_w * _W_TO_M3H
        formula = "Q(W) = 43192·F·A^0.82 [API 2000 7th §3.4 SI]"
    elif inp.scenario == "VACUUM":
        q_m3_h = _API2000_VACUUM_COEFF * a_wetted_used
        q_w = q_m3_h / _W_TO_M3H
        formula = "Q(m³/h) = 1013·A [API 2000 7th §3.6]"
    elif inp.scenario == "EMERGENCY":
        q_fire = _API2000_FIRE_COEFF_W * inp.environment_factor * a_wetted_used ** 0.82
        q_w = q_fire * _API2000_EMERGENCY_MULTIPLIER
        q_m3_h = q_w * _W_TO_M3H
        formula = "Q = 1.5 × FIRE [API 2000 §3.5 emergency]"
    else:  # NORMAL 委派 breathing_valve_service
        q_w = 0.0
        q_m3_h = 0.0
        formula = "NORMAL 走 breathing_valve_service（已有）"

    air_equivalent: float | None = None
    if (
        inp.scenario in ("FIRE", "EMERGENCY")
        and inp.latent_heat_kj_kg is not None
        and inp.relieving_temp_c is not None
        and inp.molecular_weight_g_mol is not None
    ):
        air_equivalent = (
            _AIR_EQUIVALENT_COEFF
            * q_w
            * inp.environment_factor
            / (1000.0 * inp.latent_heat_kj_kg)
            * math.sqrt(
                (inp.relieving_temp_c + 273.15) / inp.molecular_weight_g_mol
            )
        )

    imperial = None
    if inp.imperial_units:
        imperial = {
            "required_relief_rate_btu_hr": q_w * _BTU_HR_PER_W,
            "tank_volume_gallons_us": inp.tank_volume_m3 * _GALLON_US_PER_M3,
            "wetted_area_ft2": inp.wetted_area_m2 * _FT2_PER_M2,
        }

    return Api2000ReliefResult(
        required_relief_rate_w=q_w,
        required_relief_rate_m3_h=q_m3_h,
        scenario_used=inp.scenario,
        formula_used=formula,
        imperial_conversion=imperial,
        air_equivalent_nm3_h=air_equivalent,
        formula_ref={
            "fire_formula": "Q(W) = 43192·F·A^0.82 [API 2000 7th §3.4 SI]",
            "vacuum_formula": "Q(m³/h) = 1013·A [API 2000 7th §3.6]",
            "emergency_formula": "Q = 1.5 × FIRE [API 2000 §3.5]",
            "wetted_area_source": (
                "调用 C-12 calc_wetted_area (D7 接口冻结) "
                "if vessel_geometry else inp.wetted_area_m2"
            ),
            "air_equivalent_formula": (
                "Q_air(Nm³/h) = 881.55·Q_W·F/(1000·L[kJ/kg])"
                "·sqrt((T[°C]+273.15)/MW[g/mol]) [Worley REF-PR-024 F24]"
            ),
        },
    )


__all__ = [
    "Api2000ReliefInput",
    "Api2000ReliefResult",
    "Api2000EmergencyWithAreaResult",
    "Api2000InputError",
    "calc_api2000_relief_capacity",
    "calc_api2000_emergency_with_wetted_area",
    "Scenario",
]