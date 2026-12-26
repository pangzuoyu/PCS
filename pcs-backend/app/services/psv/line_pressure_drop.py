"""PSV 进出口管线压降校核（复用管道计算服务）。

尺寸不再要求人工输入：由 API 526 选中孔口映射出入口/出口法兰尺寸后，
本模块调用 ``app.services.pipe.pressure_drop_service.calc_pressure_drop``
分别计算入口管线与出口管线的压降，并按 API 520 校核：

- 入口管线压降 ≤ 设定压力的 3%；
- 出口管线压降（累积背压）：
  - 弹簧式 SPRING_LOADED ≤ 设定压力的 10%；
  - 平衡波纹管式 BALANCED_BELLOWS ≤ 设定压力的 50%；
- 两相流单相压降服务短路时返回 WARNING（由两相管道模块接管）。

任何压降计算失败只写入 warnings / check_result，不阻断 PSV 主计算。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Final

from app.services.exceptions import PcsError
from app.services.pipe.pressure_drop_service import (
    Fitting,
    PipeSegment,
    calc_pressure_drop,
)
from app.services.psv.orifice_flange import size_to_meter

_ATM_PA: Final[float] = 101_325.0
_R_UNIVERSAL: Final[float] = 8.314  # J/(mol·K)
_DEFAULT_ROUGHNESS_M: Final[float] = 4.6e-5  # 碳钢商业管
_INLET_DP_LIMIT_PCT: Final[float] = 3.0
_OUTLET_DP_LIMIT_BY_VALVE: Final[dict[str, float]] = {
    "SPRING_LOADED": 10.0,
    "BALANCED_BELLOWS": 50.0,
}


@dataclass(frozen=True)
class PsvLinePressureDropParams:
    """管线压降校核的可选管路参数（均有工程默认值）。"""

    inlet_length_m: float = 5.0
    outlet_length_m: float = 10.0
    inlet_fittings_k: float = 0.5
    outlet_fittings_k: float = 1.5
    roughness_m: float = _DEFAULT_ROUGHNESS_M


def _pressure_drop_phase(medium: str) -> str:
    if medium == "LIQUID":
        return "LIQUID"
    if medium == "TWO_PHASE":
        return "TWO_PHASE"
    return "GAS"


def _ideal_gas_density(
    pressure_pa: float,
    temp_c: float | None,
    molecular_weight_g_mol: float | None,
    z: float | None,
) -> float:
    """理想气体密度 kg/m³；缺关键物性时返回 0 由调用方兜底。"""
    if not molecular_weight_g_mol or molecular_weight_g_mol <= 0:
        return 0.0
    t_k = (temp_c + 273.15) if temp_c is not None else 300.0
    if t_k <= 0 or pressure_pa <= 0:
        return 0.0
    z_val = z if (z is not None and z > 0) else 1.0
    return pressure_pa * (molecular_weight_g_mol / 1000.0) / (
        z_val * _R_UNIVERSAL * t_k
    )


def _fluid_properties(
    medium: str,
    *,
    pressure_pa: float,
    stream_props: dict[str, Any],
) -> tuple[float, float]:
    """返回 (密度 kg/m³, 动力粘度 Pa·s)，缺失物性按介质取工程默认值。"""
    temp_c = stream_props.get("temp")
    mw = stream_props.get("molecular_weight") or stream_props.get("vapor_mw")
    if medium == "LIQUID":
        density = stream_props.get("liquid_density") or 1000.0
        viscosity = stream_props.get("liquid_viscosity_dynamic") or 1.0e-3
        return float(density), float(viscosity)
    if medium == "TWO_PHASE":
        density = stream_props.get("liquid_density") or 500.0
        viscosity = stream_props.get("liquid_viscosity_dynamic") or 1.0e-4
        return float(density), float(viscosity)
    density = stream_props.get("vapor_density")
    if not density or density <= 0:
        density = _ideal_gas_density(
            pressure_pa, temp_c, mw, stream_props.get("vapor_z")
        )
    if not density or density <= 0:
        density = 10.0
    viscosity = stream_props.get("vapor_viscosity") or 1.0e-5
    return float(density), float(viscosity)


def _calc_one_line(
    *,
    side: str,
    size: str,
    length_m: float,
    fittings_k: float,
    roughness_m: float,
    fluid_phase: str,
    density: float,
    viscosity: float,
    flow_rate_m3s: float,
    p1_pa: float,
    set_pressure_pa: float,
    limit_pct: float,
    warnings: list[str],
) -> dict[str, Any]:
    base: dict[str, Any] = {
        "side": side,
        "size": size,
        "diameter_m": size_to_meter(size),
        "length_m": length_m,
        "fittings_k": fittings_k,
        "flow_rate_m3s": flow_rate_m3s,
        "fluid_density_kg_m3": density,
        "fluid_viscosity_pa_s": viscosity,
        "limit_pct": limit_pct,
    }
    if length_m <= 0 or fittings_k < 0 or roughness_m <= 0:
        warnings.append(f"{side} 管线参数非法（长度/K/粗糙度），已跳过压降计算")
        return {**base, "check_result": "SKIPPED", "warnings": ["参数非法"]}

    fittings = (
        [Fitting(type="elbow_90", K=fittings_k)] if fittings_k > 0 else []
    )
    seg = PipeSegment(
        L_m=length_m,
        D_m=size_to_meter(size),
        roughness_m=roughness_m,
        fluid_density=density,
        fluid_viscosity=viscosity,
        flow_rate_m3s=flow_rate_m3s,
        fittings=fittings,
    )
    try:
        res = calc_pressure_drop(seg, P1_pa=p1_pa, fluid_phase=fluid_phase)
    except (PcsError, ValueError, ZeroDivisionError) as exc:
        msg = f"{side} 管线压降计算失败：{exc}"
        warnings.append(msg)
        return {**base, "check_result": "SKIPPED", "warnings": [msg]}

    dp_pct_of_set = (
        res.dp_total_pa / set_pressure_pa * 100.0 if set_pressure_pa > 0 else 0.0
    )
    local_warnings: list[str] = []
    if fluid_phase == "TWO_PHASE":
        msg = f"{side} 管线为两相流，单相压降服务未计算，需管道两相模块校核"
        warnings.append(msg)
        local_warnings.append(msg)
        check = "WARNING"
    elif dp_pct_of_set > limit_pct:
        msg = (
            f"{side} 管线压降 {res.dp_total_pa / 1000.0:.2f} kPa "
            f"（设定压力的 {dp_pct_of_set:.2f}%）超过限值 {limit_pct:.1f}%"
        )
        warnings.append(msg)
        local_warnings.append(msg)
        check = "FAIL"
    else:
        check = "PASS"

    return {
        **base,
        "dp_friction_pa": res.dp_friction_pa,
        "dp_fittings_pa": res.dp_fittings_pa,
        "dp_total_pa": res.dp_total_pa,
        "dp_total_kpa": res.dp_total_pa / 1000.0,
        "dp_pct_of_set": dp_pct_of_set,
        "friction_factor": res.friction_factor,
        "reynolds": res.reynolds,
        "flow_regime": res.flow_regime,
        "confidence": res.confidence,
        "need_two_phase": res.need_two_phase,
        "check_result": check,
        "warnings": local_warnings,
    }


def _overall_check(inlet: dict[str, Any], outlet: dict[str, Any]) -> str:
    statuses = {inlet.get("check_result"), outlet.get("check_result")}
    if "FAIL" in statuses:
        return "FAIL"
    if "SKIPPED" in statuses or "WARNING" in statuses:
        return "WARNING"
    return "PASS"


def calc_psv_line_pressure_drop(
    *,
    inlet_size: str,
    outlet_size: str,
    medium: str,
    relief_mass_flow_kgs: float,
    relief_volume_flow_m3s: float,
    set_pressure_pa: float,
    overpressure_pct: float,
    back_pressure_pct: float,
    superimposed_pressure_pa: float,
    valve_type: str,
    stream_props: dict[str, Any],
    line_params: PsvLinePressureDropParams | None = None,
) -> dict[str, Any]:
    """计算 PSV 入口/出口管线压降并返回可序列化结果 dict。"""
    params = line_params or PsvLinePressureDropParams()
    fluid_phase = _pressure_drop_phase(medium)
    warnings: list[str] = []

    # 入口上游压力：设定压力 × (1 + 超压) 表压 + 大气压
    inlet_p1_pa = _ATM_PA + set_pressure_pa * (1.0 + overpressure_pct)
    # 出口下游背压：叠加背压 + 大气压（累积背压由本次压降校核得出）
    outlet_p1_pa = (
        _ATM_PA
        + superimposed_pressure_pa
        + set_pressure_pa * (max(back_pressure_pct, 0.0) / 100.0)
    )
    inlet_density, inlet_viscosity = _fluid_properties(
        medium, pressure_pa=inlet_p1_pa, stream_props=stream_props
    )
    outlet_density, outlet_viscosity = _fluid_properties(
        medium, pressure_pa=inlet_p1_pa, stream_props=stream_props
    )

    flow_rate = relief_volume_flow_m3s
    if (not flow_rate or flow_rate <= 0) and relief_mass_flow_kgs > 0:
        flow_rate = relief_mass_flow_kgs / max(inlet_density, 1.0)
    flow_rate = max(float(flow_rate or 0.0), 0.0)

    inlet_limit = _INLET_DP_LIMIT_PCT
    outlet_limit = _OUTLET_DP_LIMIT_BY_VALVE.get(valve_type, 10.0)

    inlet = _calc_one_line(
        side="inlet",
        size=inlet_size,
        length_m=params.inlet_length_m,
        fittings_k=params.inlet_fittings_k,
        roughness_m=params.roughness_m,
        fluid_phase=fluid_phase,
        density=inlet_density,
        viscosity=inlet_viscosity,
        flow_rate_m3s=flow_rate,
        p1_pa=inlet_p1_pa,
        set_pressure_pa=set_pressure_pa,
        limit_pct=inlet_limit,
        warnings=warnings,
    )
    outlet = _calc_one_line(
        side="outlet",
        size=outlet_size,
        length_m=params.outlet_length_m,
        fittings_k=params.outlet_fittings_k,
        roughness_m=params.roughness_m,
        fluid_phase=fluid_phase,
        density=outlet_density,
        viscosity=outlet_viscosity,
        flow_rate_m3s=flow_rate,
        p1_pa=outlet_p1_pa,
        set_pressure_pa=set_pressure_pa,
        limit_pct=outlet_limit,
        warnings=warnings,
    )

    # 出口累积背压 = 出口管线压降 / 设定压力
    outlet_built_up_pct = (
        outlet.get("dp_pct_of_set", 0.0)
        if outlet.get("dp_total_pa") is not None
        else None
    )
    if outlet_built_up_pct is not None:
        outlet["built_up_backpressure_pct"] = outlet_built_up_pct

    return {
        "source": "PIPE_PRESSURE_DROP_SERVICE",
        "standard": "API_520",
        "fluid_phase": fluid_phase,
        "inlet": inlet,
        "outlet": outlet,
        "params": asdict(params),
        "warnings": warnings,
        "check_result": _overall_check(inlet, outlet),
    }


__all__ = [
    "PsvLinePressureDropParams",
    "calc_psv_line_pressure_drop",
]
