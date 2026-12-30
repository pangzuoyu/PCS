"""WS-CA-PR-015 泵选型汇总（设计流量 → 吸/排压力与压头 → NPSH → 功率 → 选型）。

与既有服务的关系：
- `pump_system_service.calc_pump_system` 需要管径/管长/管件并按阀权度反算
  控制阀压降；015 表直接给出各分项压降（含控制阀 allowance）且无管段几何，
  口径不兼容，故不复用，单独做纯汇总计算。
- `npsha_service.calc_npsha` 需要 `PipeChainInput` 做摩擦计算；015 表直接给出
  吸入管线/设备压降，故按同一 NPSHa 定义汇总。
- 复用 `pump_service.select_pump` 的比转速、类型分类与效率估算入口。

015 表 SI 公式使用 g = 9.81 m/s²（本模块按 XLS 取 9.81 以逐格对账；既有
PCS 服务使用 9.80665，属已登记口径差异）。
"""
from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from typing import Literal

from app.services.exceptions import PcsError
from app.services.pump.pump_service import PumpInput, select_pump

_G_ACCEL = 9.81
_LIQUID_HEAD_DIVISOR = 1000.0  # kPa → Pa

NpshCheck = Literal["PASS", "FAIL"]

_DUMMY_ID = uuid.UUID(int=0)


class PumpSizingInputError(PcsError):
    """泵选型汇总输入错误（业务非法，422）。"""

    code = "PUMP_SIZING_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class PumpSizingInput:
    """泵选型汇总输入（SI 单位；压力均为 kPa 绝压）。

    `flow_m3_h` 与 `mass_flow_kg_h` 二选一（同时给出或都不给 → 422）。
    """

    fluid_density_kg_m3: float
    fluid_viscosity_cp: float
    vapor_pressure_kpa: float
    suction_vessel_pressure_kpa: float
    discharge_vessel_pressure_kpa: float
    flow_m3_h: float | None = None
    mass_flow_kg_h: float | None = None
    design_flow_margin_pct: float = 0.0
    fluid_temperature_c: float | None = None
    suction_liquid_level_m: float = 0.0
    discharge_liquid_level_m: float = 0.0
    pump_centre_elevation_m: float = 0.0
    suction_equipment_dp_kpa: float = 0.0
    suction_line_dp_kpa: float = 0.0
    npsh_design_margin_m: float = 0.0
    npsh_required_m: float | None = None
    discharge_density_kg_m3: float | None = None
    discharge_equipment_dp_kpa: float = 0.0
    discharge_flow_element_dp_kpa: float = 0.0
    discharge_line_dp_kpa: float = 0.0
    discharge_control_valve_allowance_kpa: float = 0.0
    discharge_design_margin_kpa: float = 0.0
    pump_speed_rpm: float = 1500.0
    pump_efficiency: float | None = None
    number_of_stages: int = 1
    impeller_diameter_mm: float | None = None


@dataclass(frozen=True)
class PumpSizingResult:
    """泵选型汇总结果（015 表全部计算列）。"""

    normal_flow_m3_h: float
    design_flow_m3_h: float
    design_flow_m3_s: float
    suction_static_head_kpa: float
    suction_pressure_kpa: float
    suction_head_m: float
    npsh_available_kpa: float
    npsh_available_m: float
    npsh_design_margin_kpa: float
    npsh_available_design_kpa: float
    npsh_available_design_m: float
    npsh_required_m: float | None
    npsh_margin_to_required_m: float | None
    npsh_check_result: NpshCheck
    discharge_static_head_kpa: float
    discharge_pressure_kpa: float
    discharge_head_m: float
    differential_pressure_kpa: float
    differential_pressure_bar: float
    differential_head_m: float
    hydraulic_power_kw: float
    pump_efficiency: float
    estimated_power_kw: float
    number_of_stages: int
    specific_speed_si: float
    specific_speed_class: str
    pump_type: str
    api610_type: str
    impeller_diameter_mm: float | None
    formula_ref: dict[str, str]


def _require_finite(value: float, name: str) -> float:
    if not math.isfinite(value):
        raise PumpSizingInputError(f"{name} 必须为有限数值（got {value}）")
    return value


def _require_non_negative(value: float, name: str) -> float:
    _require_finite(value, name)
    if value < 0:
        raise PumpSizingInputError(f"{name} 必须 >= 0（got {value}）")
    return value


def _require_positive(value: float, name: str) -> float:
    _require_finite(value, name)
    if value <= 0:
        raise PumpSizingInputError(f"{name} 必须 > 0（got {value}）")
    return value


def _validate(inp: PumpSizingInput) -> None:
    _require_positive(inp.fluid_density_kg_m3, "fluid_density_kg_m3")
    _require_positive(inp.fluid_viscosity_cp, "fluid_viscosity_cp")
    _require_non_negative(inp.vapor_pressure_kpa, "vapor_pressure_kpa")
    _require_finite(
        inp.suction_vessel_pressure_kpa, "suction_vessel_pressure_kpa"
    )
    _require_finite(
        inp.discharge_vessel_pressure_kpa, "discharge_vessel_pressure_kpa"
    )
    if (inp.flow_m3_h is None) == (inp.mass_flow_kg_h is None):
        raise PumpSizingInputError(
            "flow_m3_h 与 mass_flow_kg_h 必须且只能提供一个"
        )
    if inp.flow_m3_h is not None:
        _require_positive(inp.flow_m3_h, "flow_m3_h")
    if inp.mass_flow_kg_h is not None:
        _require_positive(inp.mass_flow_kg_h, "mass_flow_kg_h")
    _require_non_negative(inp.design_flow_margin_pct, "design_flow_margin_pct")
    _require_finite(inp.suction_liquid_level_m, "suction_liquid_level_m")
    _require_finite(inp.discharge_liquid_level_m, "discharge_liquid_level_m")
    _require_finite(inp.pump_centre_elevation_m, "pump_centre_elevation_m")
    for field_name in (
        "suction_equipment_dp_kpa",
        "suction_line_dp_kpa",
        "npsh_design_margin_m",
        "discharge_equipment_dp_kpa",
        "discharge_flow_element_dp_kpa",
        "discharge_line_dp_kpa",
        "discharge_control_valve_allowance_kpa",
        "discharge_design_margin_kpa",
    ):
        _require_non_negative(getattr(inp, field_name), field_name)
    if inp.discharge_density_kg_m3 is not None:
        _require_positive(inp.discharge_density_kg_m3, "discharge_density_kg_m3")
    _require_positive(inp.pump_speed_rpm, "pump_speed_rpm")
    if inp.npsh_required_m is not None:
        _require_positive(inp.npsh_required_m, "npsh_required_m")
    if inp.pump_efficiency is not None:
        _require_finite(inp.pump_efficiency, "pump_efficiency")
        if not (0.0 < inp.pump_efficiency <= 1.0):
            raise PumpSizingInputError(
                f"pump_efficiency 必须在 (0, 1]（got {inp.pump_efficiency}）"
            )
    if inp.number_of_stages < 1:
        raise PumpSizingInputError(
            f"number_of_stages 必须 >= 1（got {inp.number_of_stages}）"
        )
    if inp.impeller_diameter_mm is not None:
        _require_positive(inp.impeller_diameter_mm, "impeller_diameter_mm")


def calc_pump_sizing(inp: PumpSizingInput) -> PumpSizingResult:
    """计算 015 泵选型汇总。"""
    _validate(inp)

    rho = inp.fluid_density_kg_m3
    normal_flow_m3_h = (
        inp.flow_m3_h
        if inp.flow_m3_h is not None
        else inp.mass_flow_kg_h / rho  # type: ignore[operator]
    )
    design_flow_m3_h = normal_flow_m3_h * (
        1.0 + inp.design_flow_margin_pct / 100.0
    )
    design_flow_m3_s = design_flow_m3_h / 3600.0

    # 吸入侧：容器压力 + 液面高于泵中心的静压 - 设备/管线压降
    suction_static_kpa = (
        (inp.suction_liquid_level_m - inp.pump_centre_elevation_m)
        * _G_ACCEL
        * rho
        / _LIQUID_HEAD_DIVISOR
    )
    suction_pressure_kpa = (
        inp.suction_vessel_pressure_kpa
        + suction_static_kpa
        - inp.suction_equipment_dp_kpa
        - inp.suction_line_dp_kpa
    )
    suction_head_m = (
        suction_pressure_kpa * _LIQUID_HEAD_DIVISOR / (_G_ACCEL * rho)
    )

    npsh_available_kpa = suction_pressure_kpa - inp.vapor_pressure_kpa
    npsh_available_m = (
        npsh_available_kpa * _LIQUID_HEAD_DIVISOR / (_G_ACCEL * rho)
    )
    npsh_margin_kpa = inp.npsh_design_margin_m * _G_ACCEL * rho / _LIQUID_HEAD_DIVISOR
    npsh_available_design_kpa = npsh_available_kpa - npsh_margin_kpa
    npsh_available_design_m = (
        npsh_available_design_kpa * _LIQUID_HEAD_DIVISOR / (_G_ACCEL * rho)
    )
    npsh_margin_to_required_m = (
        npsh_available_design_m - inp.npsh_required_m
        if inp.npsh_required_m is not None
        else None
    )
    npsh_check_result: NpshCheck = (
        "PASS"
        if npsh_available_design_m > 0.0
        and (
            npsh_margin_to_required_m is None
            or npsh_margin_to_required_m >= 0.0
        )
        else "FAIL"
    )

    # 排出侧：容器压力 + 静压 + 设备/流量元件/管线/控制阀 allowance/设计裕量
    discharge_density = (
        inp.discharge_density_kg_m3
        if inp.discharge_density_kg_m3 is not None
        else rho
    )
    discharge_static_kpa = (
        (inp.discharge_liquid_level_m - inp.pump_centre_elevation_m)
        * _G_ACCEL
        * discharge_density
        / _LIQUID_HEAD_DIVISOR
    )
    discharge_pressure_kpa = (
        inp.discharge_vessel_pressure_kpa
        + discharge_static_kpa
        + inp.discharge_equipment_dp_kpa
        + inp.discharge_flow_element_dp_kpa
        + inp.discharge_line_dp_kpa
        + inp.discharge_control_valve_allowance_kpa
        + inp.discharge_design_margin_kpa
    )
    discharge_head_m = (
        discharge_pressure_kpa * _LIQUID_HEAD_DIVISOR / (_G_ACCEL * rho)
    )

    differential_pressure_kpa = discharge_pressure_kpa - suction_pressure_kpa
    differential_pressure_bar = differential_pressure_kpa / 100.0
    differential_head_m = discharge_head_m - suction_head_m
    if differential_head_m <= 0.0:
        raise PumpSizingInputError(
            f"泵扬程必须 > 0（discharge-head - suction-head = {differential_head_m} m）"
        )

    hydraulic_power_kw = (
        design_flow_m3_h * differential_pressure_kpa / 3600.0
    )

    selection = select_pump(
        PumpInput(
            project_id=_DUMMY_ID,
            workspace_id=_DUMMY_ID,
            source_stream_id=_DUMMY_ID,
            tag_number="PUMP-SIZING",
            flow_m3_s=design_flow_m3_s,
            head_m=differential_head_m,
            fluid_density_kg_m3=rho,
            fluid_viscosity_pa_s=inp.fluid_viscosity_cp * 1e-3,
            npsh_required_m=inp.npsh_required_m,
            efficiency_target=inp.pump_efficiency,
            speed_rpm=inp.pump_speed_rpm,
        )
    )
    efficiency = (
        inp.pump_efficiency
        if inp.pump_efficiency is not None
        else selection.estimated_efficiency
    )
    estimated_power_kw = hydraulic_power_kw / efficiency

    formula_ref = {
        "normal_flow": "Q = mass_flow / density (015 Case1 D21)",
        "design_flow": "Q_design = Q * (1 + margin_pct/100) (015 D23/D24)",
        "suction_discharge": (
            "P = P_vessel + (level - pump_centre) * g * rho / 1000 "
            "- sum(dp); H = P*1000/(g*rho); g=9.81 (015 SI)"
        ),
        "npsh": (
            "NPSHa = (P_suction - P_vapour)*1000/(g*rho) - margin_m "
            "(015 D35/D36)"
        ),
        "hydraulic_power": "P_h = Q_design(m3/h) * dP(kPa) / 3600 (015 D46/D53)",
        "estimated_power": "P = P_h / eta (015 D48/D55)",
        "specific_speed": "n_s = n*sqrt(Q_m3_s)/H^0.75 (select_pump)",
        "xls_literal_cells": (
            "015 D47/D50/D51/D52/D53 为无公式字面值；本服务效率/级数/叶轮直径"
            "由输入提供，比转速按标准 SI 公式计算（SI 表 D51 与标准值差 0.155%）"
        ),
    }

    return PumpSizingResult(
        normal_flow_m3_h=normal_flow_m3_h,
        design_flow_m3_h=design_flow_m3_h,
        design_flow_m3_s=design_flow_m3_s,
        suction_static_head_kpa=suction_static_kpa,
        suction_pressure_kpa=suction_pressure_kpa,
        suction_head_m=suction_head_m,
        npsh_available_kpa=npsh_available_kpa,
        npsh_available_m=npsh_available_m,
        npsh_design_margin_kpa=npsh_margin_kpa,
        npsh_available_design_kpa=npsh_available_design_kpa,
        npsh_available_design_m=npsh_available_design_m,
        npsh_required_m=inp.npsh_required_m,
        npsh_margin_to_required_m=npsh_margin_to_required_m,
        npsh_check_result=npsh_check_result,
        discharge_static_head_kpa=discharge_static_kpa,
        discharge_pressure_kpa=discharge_pressure_kpa,
        discharge_head_m=discharge_head_m,
        differential_pressure_kpa=differential_pressure_kpa,
        differential_pressure_bar=differential_pressure_bar,
        differential_head_m=differential_head_m,
        hydraulic_power_kw=hydraulic_power_kw,
        pump_efficiency=efficiency,
        estimated_power_kw=estimated_power_kw,
        number_of_stages=inp.number_of_stages,
        specific_speed_si=selection.specific_speed_ns,
        specific_speed_class=selection.specific_speed_class,
        pump_type=selection.pump_type,
        api610_type=selection.api610_type,
        impeller_diameter_mm=inp.impeller_diameter_mm,
        formula_ref=formula_ref,
    )


__all__ = [
    "PumpSizingInput",
    "PumpSizingInputError",
    "PumpSizingResult",
    "calc_pump_sizing",
]
