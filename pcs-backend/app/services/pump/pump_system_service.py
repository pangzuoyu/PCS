"""泵排出口系统计算：管径选型、压降汇总、调节阀压降与净扬程。

约束（与样本 `pump cal.xlsx` 及工程惯例对齐）：
- 排出口管径 DN 由设计流量按目标流速选型（复用 PIPE 管径选型服务）。
- 排出口调节阀压降不是输入值：给定出口侧其他动态压降后，按调节阀
  占出口系统动态压降比例（默认 1/3，阀权度 S ≈ 0.33）反算
  `dp_v = S / (1 - S) * dp_other`（S=1/3 时即 0.5 × 其他动态压降）。
  参见 control valve authority 常规 0.3~0.5；不存在「调节阀占 70%」的
  通用工程规则（70% 通常指其余管件/设备/静扬程占比）。
- 净扬程 = 排出口所需压力与吸入口压力之差折算的液柱高度（压差扬程），
  再由设计裕量得到泵设计扬程。
"""
from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field

from app.services.exceptions import PcsError
from app.services.pipe.pipe_selection_service import size_pipe
from app.services.pipe.pressure_drop_service import (
    Fitting,
    PipeSegment,
    calc_pressure_drop,
)

_G_ACCEL = 9.80665
_ATM_MPA = 0.101325
# 调节阀占出口系统总动态压降的默认比例（阀权度 S 约 1/3）
CONTROL_VALVE_PRESSURE_SHARE = 1.0 / 3.0
_DEFAULT_TARGET_VELOCITY_M_S = 3.0


class PumpSystemInputError(PcsError):
    """泵系统计算输入错误（业务非法，422）。"""

    code = "PUMP_SYSTEM_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class PumpSystemInput:
    """泵排出口系统输入（只含原始条件，不含待计算值）。"""

    flow_m3_s: float
    density_kg_m3: float
    viscosity_pa_s: float
    suction_vessel_pressure_mpa: float
    discharge_vessel_pressure_mpa: float
    suction_liquid_level_m: float
    discharge_liquid_level_m: float
    pump_centre_elevation_m: float
    suction_pipe_dn_mm: float
    suction_pipe_length_m: float
    suction_fittings: list[Fitting] = field(default_factory=list)
    suction_roughness_mm: float = 0.046
    suction_equipment_dp_kpa: float = 0.0
    suction_strainer_dp_kpa: float = 0.0
    discharge_pipe_length_m: float = 0.0
    discharge_fittings: list[Fitting] = field(default_factory=list)
    discharge_roughness_mm: float = 0.046
    discharge_equipment_dp_kpa: float = 0.0
    discharge_flow_element_dp_kpa: float = 0.0
    discharge_equipment_items_dp_kpa: dict[str, float] = field(default_factory=dict)
    design_margin_head_pct: float = 0.0
    target_velocity_m_s: float = _DEFAULT_TARGET_VELOCITY_M_S


@dataclass(frozen=True)
class PumpSystemResult:
    """泵系统计算结果（管径为计算输出，调节阀压降为派生值）。"""

    discharge_dn: int
    discharge_inner_diameter_mm: float
    discharge_required_diameter_mm: float
    discharge_velocity_m_s: float
    target_velocity_m_s: float
    suction_static_head_m: float
    discharge_static_head_m: float
    suction_line_dp_kpa: float
    suction_pressure_kpa: float
    discharge_line_dp_kpa: float
    discharge_equipment_dp_kpa: float
    discharge_flow_element_dp_kpa: float
    discharge_non_valve_dp_kpa: float
    control_valve_pressure_share: float
    control_valve_dp_kpa: float
    control_valve_kv: float
    discharge_pressure_kpa: float
    differential_pressure_kpa: float
    net_head_m: float
    design_margin_head_pct: float
    design_head_m: float


def _non_negative(value: float, name: str) -> float:
    if not math.isfinite(value) or value < 0:
        raise PumpSystemInputError(f"{name} 必须为非负有限数值（got {value}）")
    return value


def _validate(inp: PumpSystemInput) -> None:
    if inp.flow_m3_s <= 0:
        raise PumpSystemInputError(f"flow_m3_s 必须 > 0（got {inp.flow_m3_s}）")
    if inp.density_kg_m3 <= 0:
        raise PumpSystemInputError(
            f"density_kg_m3 必须 > 0（got {inp.density_kg_m3}）"
        )
    if inp.viscosity_pa_s <= 0:
        raise PumpSystemInputError(
            f"viscosity_pa_s 必须 > 0（got {inp.viscosity_pa_s}）"
        )
    if inp.suction_pipe_dn_mm <= 0:
        raise PumpSystemInputError(
            f"suction_pipe_dn_mm 必须 > 0（got {inp.suction_pipe_dn_mm}）"
        )
    if not (inp.target_velocity_m_s > 0):
        raise PumpSystemInputError(
            f"target_velocity_m_s 必须 > 0（got {inp.target_velocity_m_s}）"
        )


def _line_dp_kpa(
    *,
    flow_m3_s: float,
    density_kg_m3: float,
    viscosity_pa_s: float,
    diameter_m: float,
    roughness_mm: float,
    length_m: float,
    fittings: list[Fitting],
    p1_pa: float,
) -> float:
    seg = PipeSegment(
        L_m=max(0.0, length_m),
        D_m=diameter_m,
        roughness_m=max(0.0, roughness_mm) / 1000.0,
        fluid_density=density_kg_m3,
        fluid_viscosity=viscosity_pa_s,
        flow_rate_m3s=flow_m3_s,
        fittings=fittings,
    )
    result = calc_pressure_drop(seg, P1_pa=max(p1_pa, 101_325.0), fluid_phase="LIQUID")
    return result.dp_total_pa / 1000.0


def calc_pump_system(
    inp: PumpSystemInput,
    *,
    project_id: uuid.UUID | None = None,
) -> PumpSystemResult:
    """计算排出口管径、系统压降、调节阀压降、净扬程与设计扬程。"""
    del project_id  # 保留调用签名一致性；本计算为纯函数
    _validate(inp)

    sizing = size_pipe(
        {
            "flow_mode": "SINGLE",
            "max_mass_flow_kg_h": inp.flow_m3_s * inp.density_kg_m3 * 3600.0,
            "density_kg_m3": inp.density_kg_m3,
            "viscosity_cp": inp.viscosity_pa_s * 1000.0,
            "roughness_mm": inp.discharge_roughness_mm,
            "target_velocity_m_s": inp.target_velocity_m_s,
        },
        "velocity",
    )
    candidate = sizing.candidate
    discharge_d_m = candidate.inner_diameter_mm / 1000.0

    suction_line_dp = _line_dp_kpa(
        flow_m3_s=inp.flow_m3_s,
        density_kg_m3=inp.density_kg_m3,
        viscosity_pa_s=inp.viscosity_pa_s,
        diameter_m=inp.suction_pipe_dn_mm / 1000.0,
        roughness_mm=inp.suction_roughness_mm,
        length_m=inp.suction_pipe_length_m,
        fittings=inp.suction_fittings,
        p1_pa=(inp.suction_vessel_pressure_mpa + _ATM_MPA) * 1e6,
    )
    discharge_line_dp = _line_dp_kpa(
        flow_m3_s=inp.flow_m3_s,
        density_kg_m3=inp.density_kg_m3,
        viscosity_pa_s=inp.viscosity_pa_s,
        diameter_m=discharge_d_m,
        roughness_mm=inp.discharge_roughness_mm,
        length_m=inp.discharge_pipe_length_m,
        fittings=inp.discharge_fittings,
        p1_pa=(inp.discharge_vessel_pressure_mpa + _ATM_MPA) * 1e6,
    )

    suction_static = inp.suction_liquid_level_m - inp.pump_centre_elevation_m
    discharge_static = inp.discharge_liquid_level_m - inp.pump_centre_elevation_m

    suction_equipment = _non_negative(
        inp.suction_equipment_dp_kpa, "suction_equipment_dp_kpa"
    )
    suction_strainer = _non_negative(
        inp.suction_strainer_dp_kpa, "suction_strainer_dp_kpa"
    )
    suction_pressure = (
        inp.suction_vessel_pressure_mpa * 1000.0
        + inp.density_kg_m3 * _G_ACCEL * suction_static / 1000.0
        - suction_line_dp
        - suction_equipment
        - suction_strainer
    )

    # 调节阀压降不可输入：历史 control_valve 分项被忽略，避免重复计量。
    items = {
        k: _non_negative(float(v), f"discharge_equipment_items_dp_kpa.{k}")
        for k, v in inp.discharge_equipment_items_dp_kpa.items()
        if k != "control_valve"
    }
    discharge_equipment = _non_negative(
        inp.discharge_equipment_dp_kpa, "discharge_equipment_dp_kpa"
    ) + sum(items.values())
    flow_element = _non_negative(
        inp.discharge_flow_element_dp_kpa, "discharge_flow_element_dp_kpa"
    )
    non_valve_dp = discharge_line_dp + discharge_equipment + flow_element
    share = CONTROL_VALVE_PRESSURE_SHARE
    control_valve_dp = non_valve_dp * share / (1.0 - share)

    discharge_pressure = (
        inp.discharge_vessel_pressure_mpa * 1000.0
        + inp.density_kg_m3 * _G_ACCEL * discharge_static / 1000.0
        + non_valve_dp
        + control_valve_dp
    )
    differential_pressure = discharge_pressure - suction_pressure
    net_head = (
        differential_pressure
        * 1000.0
        / (inp.density_kg_m3 * _G_ACCEL)
    )
    margin_pct = inp.design_margin_head_pct
    design_head = net_head * (1.0 + margin_pct / 100.0)
    flow_m3_h = inp.flow_m3_s * 3600.0
    valve_kv = (
        flow_m3_h / math.sqrt(control_valve_dp)
        if control_valve_dp > 0
        else 0.0
    )

    return PumpSystemResult(
        discharge_dn=candidate.dn,
        discharge_inner_diameter_mm=candidate.inner_diameter_mm,
        discharge_required_diameter_mm=sizing.required_diameter_mm or 0.0,
        discharge_velocity_m_s=candidate.velocity_m_s,
        target_velocity_m_s=inp.target_velocity_m_s,
        suction_static_head_m=suction_static,
        discharge_static_head_m=discharge_static,
        suction_line_dp_kpa=suction_line_dp,
        suction_pressure_kpa=suction_pressure,
        discharge_line_dp_kpa=discharge_line_dp,
        discharge_equipment_dp_kpa=discharge_equipment,
        discharge_flow_element_dp_kpa=flow_element,
        discharge_non_valve_dp_kpa=non_valve_dp,
        control_valve_pressure_share=share,
        control_valve_dp_kpa=control_valve_dp,
        control_valve_kv=valve_kv,
        discharge_pressure_kpa=discharge_pressure,
        differential_pressure_kpa=differential_pressure,
        net_head_m=net_head,
        design_margin_head_pct=margin_pct,
        design_head_m=design_head,
    )


__all__ = [
    "CONTROL_VALVE_PRESSURE_SHARE",
    "PumpSystemInput",
    "PumpSystemInputError",
    "PumpSystemResult",
    "calc_pump_system",
]
