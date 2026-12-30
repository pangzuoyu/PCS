"""管道选型服务（面向 PIPE 计算页 ① 按流速选管径 / ② 按允许压降选管径）。

前端只负责收集原始流量/物性/管道等级并要求选型；流量推导、标准 DN 允许集、
管道等级壁厚 → 内径解析、流速/雷诺数/Colebrook 100m 压降与推荐 DN 均由本模块
完成，前端不暴露任何选型公式。

与 ``sizing_service.py`` 的关系：
- ``sizing_service`` 是 P4-2-1 的固定 DN 系列 golden 算法（保留其单测契约）；
- 本模块按管道等级 ``dn_series_json`` / ``sch_series_json`` 解析实际内径后选型，
  与 PIPE 页面「等级表 → 外径 − 2×壁厚」口径一致；摩擦系数复用
  ``sizing_service._colebrook_f``。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, NamedTuple

from app.services.pipe.sizing_service import (
    PipeSizingConvergenceError,
    PipeSizingInputError,
    _colebrook_f,
)

# ---------------------------------------------------------------------------
# 标准管外径 / 壁厚表（ASME B36.10M / B36.19，与前端 pipeSizes.ts 口径一致）
# ---------------------------------------------------------------------------

PIPE_OD_MM: Final[dict[int, float]] = {
    15: 21.3, 20: 26.7, 25: 33.4, 32: 42.2, 40: 48.3, 50: 60.3, 65: 73,
    80: 88.9, 100: 114.3, 125: 141.3, 150: 168.3, 200: 219.1, 250: 273,
    300: 323.8, 350: 355.6, 400: 406.4, 450: 457, 500: 508, 550: 559,
    600: 610, 650: 660, 700: 711, 750: 762, 800: 813, 850: 864, 900: 914,
    950: 965, 1000: 1016, 1050: 1067, 1100: 1118, 1150: 1168, 1200: 1219,
}

STANDARD_DN_LIST: Final[tuple[int, ...]] = tuple(sorted(PIPE_OD_MM))

PIPE_WALL_BY_SCHEDULE: Final[dict[str, dict[int, float]]] = {
    "SCH5": {
        15: 1.65, 20: 1.65, 25: 1.65, 32: 1.65, 40: 1.65, 50: 1.65,
        65: 2.11, 80: 2.11, 100: 2.11, 125: 2.77, 150: 2.77, 200: 2.77,
        250: 3.4, 300: 3.96, 350: 3.96, 400: 4.19, 450: 4.19, 500: 4.78,
        550: 4.78, 600: 5.54, 750: 6.35,
    },
    "SCH10": {
        15: 2.11, 20: 2.11, 25: 2.77, 32: 2.77, 40: 2.77, 50: 2.77,
        65: 3.05, 80: 3.05, 100: 3.05, 125: 3.4, 150: 3.4, 200: 3.76,
        250: 4.19, 300: 4.57, 350: 6.35, 400: 6.35, 450: 6.35, 500: 6.35,
        550: 6.35, 600: 6.35, 650: 7.92, 700: 7.92, 750: 7.92, 800: 7.92,
        850: 7.92, 900: 7.92,
    },
    "SCH20": {
        200: 6.35, 250: 6.35, 300: 6.35, 350: 7.92, 400: 7.92, 450: 7.92,
        500: 9.53, 550: 9.53, 600: 9.53, 650: 12.7, 700: 12.7, 750: 12.7,
        800: 12.7, 850: 12.7, 900: 12.7,
    },
    "SCH30": {
        15: 2.41, 20: 2.41, 25: 2.9, 32: 2.97, 40: 3.18, 50: 3.18,
        65: 4.78, 80: 4.78, 100: 4.78, 200: 7.04, 250: 7.8, 300: 8.38,
        350: 9.53, 400: 9.53, 450: 11.13, 500: 12.7, 550: 12.7, 600: 14.27,
        700: 15.88, 750: 15.88, 800: 15.88, 850: 15.88, 900: 15.88,
    },
    "SCH40": {
        15: 2.77, 20: 2.87, 25: 3.38, 32: 3.56, 40: 3.68, 50: 3.91,
        65: 5.16, 80: 5.49, 100: 6.02, 125: 6.55, 150: 7.11, 200: 8.18,
        250: 9.27, 300: 10.31, 350: 11.13, 400: 12.7, 450: 14.27, 500: 15.09,
        600: 17.48, 800: 17.48, 850: 17.48, 900: 19.05,
    },
    "SCH60": {
        200: 10.31, 250: 12.7, 300: 14.27, 350: 15.09, 400: 16.66,
        450: 19.05, 500: 20.62, 550: 22.23, 600: 24.61,
    },
    "SCH80": {
        15: 3.73, 20: 3.91, 25: 4.55, 32: 4.85, 40: 5.08, 50: 5.54,
        65: 7.01, 80: 7.62, 100: 8.56, 125: 9.53, 150: 10.97, 200: 12.7,
        250: 15.09, 300: 17.48, 350: 19.05, 400: 21.44, 450: 23.83, 500: 26.19,
        550: 28.58, 600: 30.96,
    },
    "SCH100": {
        200: 15.09, 250: 18.26, 300: 21.44, 350: 23.83, 400: 26.19,
        450: 29.36, 500: 32.54, 550: 34.93, 600: 38.89,
    },
    "SCH120": {
        100: 11.13, 125: 12.7, 150: 14.27, 200: 18.26, 250: 21.44,
        300: 25.4, 350: 27.79, 400: 30.96, 450: 34.93, 500: 38.1, 550: 41.28,
        600: 46.02,
    },
    "SCH140": {
        200: 20.62, 250: 25.4, 300: 28.58, 350: 31.75, 400: 36.53,
        450: 39.67, 500: 44.45, 550: 47.63, 600: 52.37,
    },
    "SCH160": {
        15: 4.78, 20: 5.56, 25: 6.35, 32: 6.35, 40: 7.14, 50: 8.74,
        65: 9.53, 80: 11.13, 100: 13.49, 125: 15.88, 150: 18.26, 200: 23.01,
        250: 28.58, 300: 33.32, 350: 35.71, 400: 40.49, 450: 45.24, 500: 50.01,
        550: 53.98, 600: 59.54,
    },
    "STD": {
        15: 2.77, 20: 2.87, 25: 3.38, 32: 3.56, 40: 3.68, 50: 3.91,
        65: 5.16, 80: 5.49, 100: 6.02, 125: 6.55, 150: 7.11, 200: 8.18,
        250: 9.27, 300: 9.53, 350: 9.53, 400: 9.53, 450: 9.53, 500: 9.53,
        550: 9.53, 600: 9.53, 650: 9.53, 700: 9.53, 750: 9.53, 800: 9.53,
        850: 9.53, 900: 9.53, 950: 9.53, 1000: 9.53, 1050: 9.53, 1100: 9.53,
        1150: 9.53, 1200: 9.53,
    },
    "XS": {
        15: 3.73, 20: 3.91, 25: 4.55, 32: 4.85, 40: 5.08, 50: 5.54,
        65: 7.01, 80: 7.62, 100: 8.56, 125: 9.53, 150: 10.97, 200: 12.7,
        250: 12.7, 300: 12.7, 350: 12.7, 400: 12.7, 450: 12.7, 500: 12.7,
        550: 12.7, 600: 12.7, 650: 12.7, 700: 12.7, 750: 12.7, 800: 12.7,
        850: 12.7, 900: 12.7, 950: 12.7, 1000: 12.7, 1050: 12.7, 1100: 12.7,
        1150: 12.7, 1200: 12.7,
    },
    "XXS": {
        15: 7.47, 20: 7.82, 25: 9.09, 32: 9.7, 40: 10.15, 50: 11.07,
        65: 14.02, 80: 15.24, 100: 17.12, 125: 19.05, 150: 21.95, 200: 22.23,
        250: 25.4, 300: 25.4,
    },
}


# ---------------------------------------------------------------------------
# 数据类
# ---------------------------------------------------------------------------


class PipeSizeResolution(NamedTuple):
    dn: int
    od_mm: float | None
    wall_thickness_mm: float | None
    inner_diameter_mm: float | None
    schedule_label: str | None
    wall_source: str


class PipeFlowConditions(NamedTuple):
    volume_flow_m3s: float
    density_kg_m3: float
    viscosity_pa_s: float
    roughness_mm: float


@dataclass(frozen=True)
class PipeSizingCandidate:
    dn: int
    inner_diameter_mm: float
    wall_thickness_mm: float | None
    schedule_label: str | None
    velocity_m_s: float
    dp_per_100m_kpa: float
    reynolds: float
    friction_factor: float


@dataclass(frozen=True)
class PipeSizingOutcome:
    method: str
    required_diameter_mm: float | None
    target_velocity_m_s: float | None
    allowable_dp_per_100m_kpa: float | None
    recommended_dn: int
    candidate: PipeSizingCandidate


# ---------------------------------------------------------------------------
# 管径 / 壁厚解析
# ---------------------------------------------------------------------------


def _round2(value: float) -> float:
    return round(value * 100) / 100


def _normalize_schedule(raw: str) -> str | None:
    s = raw.strip().upper().replace(" ", "")
    if s in {"STD", "XS", "XXS"}:
        return s
    if s == "SCH":
        return None
    if not s.startswith("SCH"):
        return None
    rest = s[3:]
    if rest.startswith("."):
        rest = rest[1:]
    if rest.endswith("S"):
        rest = rest[:-1]
    if not rest.isdigit():
        return None
    return f"SCH{rest}"


def _parse_explicit_thickness_mm(raw: str) -> float | None:
    text = raw.strip()
    if text.upper().endswith("MM"):
        text = text[:-2].strip()
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def resolve_pipe_size(dn: int, schedule: str | None = None) -> PipeSizeResolution:
    """按 DN + 等级壁厚系列解析外径/壁厚/内径（与前端 pipeSizes.ts 同口径）。"""
    od_mm = PIPE_OD_MM.get(dn)
    raw = (schedule or "").strip()
    if raw:
        explicit = _parse_explicit_thickness_mm(raw)
        if explicit is not None:
            usable = od_mm is not None and explicit < od_mm / 2
            return PipeSizeResolution(
                dn=dn,
                od_mm=od_mm,
                wall_thickness_mm=explicit if usable else None,
                inner_diameter_mm=(
                    _round2(od_mm - 2 * explicit) if usable and od_mm is not None else None
                ),
                schedule_label=raw,
                wall_source="explicit_mm",
            )
    normalized = _normalize_schedule(raw) if raw else None
    table_wall = None
    if normalized:
        table_wall = PIPE_WALL_BY_SCHEDULE.get(normalized, {}).get(dn)
    if table_wall is None:
        table_wall = PIPE_WALL_BY_SCHEDULE["STD"].get(dn)
    used_standard = normalized is None or PIPE_WALL_BY_SCHEDULE.get(normalized, {}).get(dn) is None
    return PipeSizeResolution(
        dn=dn,
        od_mm=od_mm,
        wall_thickness_mm=table_wall,
        inner_diameter_mm=(
            _round2(od_mm - 2 * table_wall)
            if od_mm is not None and table_wall is not None and table_wall < od_mm / 2
            else None
        ),
        schedule_label="STD" if used_standard else normalized,
        wall_source="standard" if used_standard else "pipe_class",
    )


# ---------------------------------------------------------------------------
# NPS 管表（ASME B36.10，WS-CA-PR-005 管表区 L25:Z57）
# ---------------------------------------------------------------------------

_NPS_TABLE_PATH: Final[Path] = (
    Path(__file__).resolve().parents[3] / "data" / "pipe_dimensions_nps.json"
)
_NPS_TABLE_CACHE: list[dict[str, Any]] | None = None


class NpsPipeResolution(NamedTuple):
    table_index: int
    nominal_size_in: str
    od_mm: float
    wall_thickness_mm: float
    inner_diameter_mm: float
    schedule_label: str
    wall_source: str


def _load_nps_table() -> list[dict[str, Any]]:
    global _NPS_TABLE_CACHE
    if _NPS_TABLE_CACHE is None:
        raw = json.loads(_NPS_TABLE_PATH.read_text(encoding="utf-8"))
        _NPS_TABLE_CACHE = list(raw["rows"])
    return _NPS_TABLE_CACHE


def _normalize_nps(raw: str | int | float) -> str:
    return str(raw).strip().strip("\"'").replace(" ", "")


def resolve_nps_pipe(
    nominal_size_in: str | int | float,
    schedule: str,
) -> NpsPipeResolution:
    """按 NPS 名义尺寸 + schedule 解析 OD/壁厚/内径（英制管表）。

    优先复用公制表 ``PIPE_OD_MM`` / ``resolve_pipe_size``（当 OD 匹配且壁厚一致），
    其余英制组合回退到 ``data/pipe_dimensions_nps.json``。
    """
    target = _normalize_nps(nominal_size_in)
    row = next(
        (r for r in _load_nps_table() if _normalize_nps(r["nominal_size_in"]) == target),
        None,
    )
    if row is None:
        raise ValueError(f"未知 NPS 名义尺寸: {nominal_size_in!r}")
    normalized = _normalize_schedule(schedule)
    walls: dict[str, float] = row["walls_mm"]
    nps_wall = walls.get(normalized) if normalized else walls.get("STD")
    if nps_wall is None:
        raise ValueError(
            f"NPS {nominal_size_in!r} 无 {schedule!r} 壁厚（可用: {sorted(walls)}）"
        )
    od_mm = float(row["od_mm"])
    label = normalized or "STD"
    matching_dns = [
        dn for dn, od in PIPE_OD_MM.items() if abs(od - od_mm) < 1e-6
    ]
    if matching_dns:
        res = resolve_pipe_size(matching_dns[0], label)
        if (
            res.wall_source == "pipe_class"
            and res.wall_thickness_mm is not None
            and abs(res.wall_thickness_mm - nps_wall) < 1e-6
            and res.inner_diameter_mm is not None
        ):
            return NpsPipeResolution(
                table_index=int(row["table_index"]),
                nominal_size_in=target,
                od_mm=res.od_mm or od_mm,
                wall_thickness_mm=res.wall_thickness_mm,
                inner_diameter_mm=res.inner_diameter_mm,
                schedule_label=label,
                wall_source="pipe_selection_service",
            )
    return NpsPipeResolution(
        table_index=int(row["table_index"]),
        nominal_size_in=target,
        od_mm=od_mm,
        wall_thickness_mm=nps_wall,
        inner_diameter_mm=_round2(od_mm - 2 * nps_wall),
        schedule_label=label,
        wall_source="nps_table",
    )


def allowed_dns_for_pipe_class(
    dn_series_json: dict[str, Any] | None,
    sch_series_json: dict[str, Any] | None,
) -> list[int]:
    """取管道等级允许 DN：优先 dn_series 范围，其次稀疏 sch 键，最后标准系列。"""
    dn_series = dn_series_json or {}
    min_dn = dn_series.get("min")
    max_dn = dn_series.get("max")
    if min_dn is not None or max_dn is not None:
        filtered = [
            dn
            for dn in STANDARD_DN_LIST
            if (min_dn is None or dn >= min_dn) and (max_dn is None or dn <= max_dn)
        ]
        if filtered:
            return filtered
    from_sch = sorted(
        {
            int(key)
            for key in (sch_series_json or {})
            if str(key).strip().isdigit() and int(key) > 0
        }
    )
    return from_sch or list(STANDARD_DN_LIST)


# ---------------------------------------------------------------------------
# 流量推导 + 候选评估
# ---------------------------------------------------------------------------


def derive_flow_conditions(inputs: dict[str, Any]) -> PipeFlowConditions:
    roughness_raw = inputs.get("roughness_mm")
    roughness_mm = max(0.0, float(roughness_raw) if roughness_raw is not None else 0.046)
    flow_mode = str(inputs.get("flow_mode") or "SINGLE")
    if flow_mode == "TWO_PHASE":
        gas_kg_s = float(inputs.get("gas_mass_flow_kg_h") or 0.0) / 3600.0
        liquid_kg_s = float(inputs.get("liquid_mass_flow_kg_h") or 0.0) / 3600.0
        gas_rho_raw = inputs.get("gas_density_kg_m3")
        gas_rho = float(gas_rho_raw) if gas_rho_raw is not None else 10.0
        liquid_rho_raw = inputs.get("liquid_density_kg_m3")
        liquid_rho = float(liquid_rho_raw) if liquid_rho_raw is not None else 1000.0
        gas_vol = gas_kg_s / gas_rho if gas_rho > 0 else 0.0
        liquid_vol = liquid_kg_s / liquid_rho if liquid_rho > 0 else 0.0
        volume_flow = gas_vol + liquid_vol
        total_kg_s = gas_kg_s + liquid_kg_s
        homogeneous = inputs.get("homogeneous_density_kg_m3")
        if homogeneous is not None and float(homogeneous) > 0:
            density = float(homogeneous)
        elif volume_flow > 0:
            density = total_kg_s / volume_flow
        else:
            density = liquid_rho
        lv_raw = inputs.get("liquid_viscosity_cp")
        liquid_visc = float(lv_raw) if lv_raw is not None else 1.0
        viscosity_pa_s = max(1e-9, liquid_visc * 1e-3)
        return PipeFlowConditions(volume_flow, density, viscosity_pa_s, roughness_mm)

    explicit_max = inputs.get("max_mass_flow_kg_h")
    if explicit_max is not None and float(explicit_max) > 0:
        max_mass_kg_h = float(explicit_max)
    else:
        max_mass_kg_h = float(inputs.get("normal_mass_flow_kg_h") or 0.0) * float(
            inputs.get("max_flow_factor") if inputs.get("max_flow_factor") is not None else 1.1
        )
    density_raw = inputs.get("density_kg_m3")
    density = float(density_raw) if density_raw is not None else 1000.0
    viscosity_cp = inputs.get("viscosity_cp")
    if viscosity_cp is None:
        viscosity_cst = inputs.get("viscosity_cst")
        viscosity_cp = (
            float(viscosity_cst if viscosity_cst is not None else 1.0) * density / 1000.0
        )
    volume_flow = max_mass_kg_h / 3600.0 / density if density > 0 else 0.0
    viscosity_pa_s = max(1e-9, float(viscosity_cp) * 1e-3)
    return PipeFlowConditions(volume_flow, density, viscosity_pa_s, roughness_mm)


def evaluate_candidate(
    dn: int,
    inner_diameter_mm: float,
    flow: PipeFlowConditions,
    *,
    wall_thickness_mm: float | None = None,
    schedule_label: str | None = None,
) -> PipeSizingCandidate:
    d_m = inner_diameter_mm / 1000.0
    area = math.pi * d_m * d_m / 4.0
    velocity = flow.volume_flow_m3s / area if area > 0 else 0.0
    reynolds = (
        flow.density_kg_m3 * velocity * d_m / flow.viscosity_pa_s
        if flow.viscosity_pa_s > 0
        else 0.0
    )
    eps_m = flow.roughness_mm / 1000.0
    friction = _colebrook_f(d_m, velocity, flow.density_kg_m3, flow.viscosity_pa_s, eps_m)
    dp_pa_per_100m = (
        friction * (100.0 / max(1e-9, d_m)) * (flow.density_kg_m3 * velocity * velocity / 2.0)
    )
    return PipeSizingCandidate(
        dn=dn,
        inner_diameter_mm=inner_diameter_mm,
        wall_thickness_mm=wall_thickness_mm,
        schedule_label=schedule_label,
        velocity_m_s=velocity,
        dp_per_100m_kpa=dp_pa_per_100m / 1000.0,
        reynolds=reynolds,
        friction_factor=friction,
    )


def _validate_flow(flow: PipeFlowConditions) -> None:
    if not (flow.volume_flow_m3s > 0):
        raise PipeSizingInputError(
            "体积流量必须大于 0（请检查流量与密度输入）",
            details={"volume_flow_m3s": flow.volume_flow_m3s},
        )
    if not (flow.density_kg_m3 > 0):
        raise PipeSizingInputError(
            "密度必须大于 0", details={"density_kg_m3": flow.density_kg_m3}
        )
    if not (flow.viscosity_pa_s > 0):
        raise PipeSizingInputError(
            "粘度必须大于 0", details={"viscosity_pa_s": flow.viscosity_pa_s}
        )


def size_by_velocity(
    flow: PipeFlowConditions,
    target_velocity_m_s: float,
    allowed_dns: list[int],
    schedule_for_dn: dict[int, str | None] | None = None,
) -> PipeSizingOutcome:
    _validate_flow(flow)
    if not (target_velocity_m_s > 0):
        raise PipeSizingInputError(
            "目标流速必须大于 0", details={"target_velocity_m_s": target_velocity_m_s}
        )
    if not allowed_dns:
        raise PipeSizingInputError("当前管道等级没有可用标准 DN")
    required_mm = math.sqrt(4.0 * flow.volume_flow_m3s / (math.pi * target_velocity_m_s)) * 1000.0
    schedules = schedule_for_dn or {}
    chosen: PipeSizingCandidate | None = None
    for dn in sorted(allowed_dns):
        size = resolve_pipe_size(dn, schedules.get(dn))
        if size.inner_diameter_mm is None or size.inner_diameter_mm <= 0:
            continue
        candidate = evaluate_candidate(
            dn,
            size.inner_diameter_mm,
            flow,
            wall_thickness_mm=size.wall_thickness_mm,
            schedule_label=size.schedule_label,
        )
        chosen = candidate
        if size.inner_diameter_mm >= required_mm:
            break
    if chosen is None:
        raise PipeSizingConvergenceError(
            "当前管道等级无法推导有效内径，请检查等级表壁厚配置"
        )
    return PipeSizingOutcome(
        method="velocity",
        required_diameter_mm=required_mm,
        target_velocity_m_s=target_velocity_m_s,
        allowable_dp_per_100m_kpa=None,
        recommended_dn=chosen.dn,
        candidate=chosen,
    )


def size_by_dp(
    flow: PipeFlowConditions,
    allowable_dp_per_100m_kpa: float,
    allowed_dns: list[int],
    schedule_for_dn: dict[int, str | None] | None = None,
) -> PipeSizingOutcome:
    _validate_flow(flow)
    if not (allowable_dp_per_100m_kpa > 0):
        raise PipeSizingInputError(
            "允许压降必须大于 0",
            details={"allowable_dp_per_100m_kpa": allowable_dp_per_100m_kpa},
        )
    if not allowed_dns:
        raise PipeSizingInputError("当前管道等级没有可用标准 DN")
    schedules = schedule_for_dn or {}
    candidates: list[PipeSizingCandidate] = []
    for dn in sorted(allowed_dns):
        size = resolve_pipe_size(dn, schedules.get(dn))
        if size.inner_diameter_mm is None or size.inner_diameter_mm <= 0:
            continue
        candidates.append(
            evaluate_candidate(
                dn,
                size.inner_diameter_mm,
                flow,
                wall_thickness_mm=size.wall_thickness_mm,
                schedule_label=size.schedule_label,
            )
        )
    if not candidates:
        raise PipeSizingConvergenceError(
            "当前管道等级无法推导有效内径，请检查等级表壁厚配置"
        )
    match = next(
        (c for c in candidates if c.dp_per_100m_kpa <= allowable_dp_per_100m_kpa),
        None,
    )
    if match is None:
        largest = candidates[-1]
        raise PipeSizingConvergenceError(
            f"当前等级最大标准 DN{largest.dn} 的 100m 压降约 "
            f"{largest.dp_per_100m_kpa:.1f} kPa，仍大于允许压降 "
            f"{allowable_dp_per_100m_kpa} kPa/100m",
            details={
                "max_dn": largest.dn,
                "max_dp_per_100m_kpa": largest.dp_per_100m_kpa,
                "allowable_dp_per_100m_kpa": allowable_dp_per_100m_kpa,
            },
        )
    return PipeSizingOutcome(
        method="dp",
        required_diameter_mm=None,
        target_velocity_m_s=None,
        allowable_dp_per_100m_kpa=allowable_dp_per_100m_kpa,
        recommended_dn=match.dn,
        candidate=match,
    )


def schedule_map_from_json(sch_series_json: dict[str, Any] | None) -> dict[int, str | None]:
    result: dict[int, str | None] = {}
    for key, value in (sch_series_json or {}).items():
        try:
            dn = int(key)
        except (TypeError, ValueError):
            continue
        if dn > 0:
            result[dn] = str(value) if value is not None else None
    return result


def size_pipe(
    inputs: dict[str, Any], methods: str, pipe_class: Any | None = None
) -> PipeSizingOutcome:
    """统一入口：根据 method（velocity / dp）与原始输入 + 管道等级执行选型。"""
    if methods not in {"velocity", "dp"}:
        raise PipeSizingInputError(
            f"不支持的选型方法 {methods!r}", details={"method": methods}
        )
    flow = derive_flow_conditions(inputs)
    allowed = allowed_dns_for_pipe_class(
        getattr(pipe_class, "dn_series_json", None) if pipe_class else None,
        getattr(pipe_class, "sch_series_json", None) if pipe_class else None,
    )
    schedules = schedule_map_from_json(
        getattr(pipe_class, "sch_series_json", None) if pipe_class else None
    )
    if methods == "velocity":
        target = inputs.get("target_velocity_m_s")
        return size_by_velocity(flow, float(target or 0.0), allowed, schedules)
    allowable = inputs.get("allowable_dp_per_100m_kpa")
    return size_by_dp(flow, float(allowable or 0.0), allowed, schedules)


__all__ = [
    "PIPE_OD_MM",
    "PIPE_WALL_BY_SCHEDULE",
    "STANDARD_DN_LIST",
    "PipeFlowConditions",
    "NpsPipeResolution",
    "PipeSizeResolution",
    "PipeSizingCandidate",
    "PipeSizingOutcome",
    "allowed_dns_for_pipe_class",
    "derive_flow_conditions",
    "evaluate_candidate",
    "resolve_nps_pipe",
    "resolve_pipe_size",
    "schedule_map_from_json",
    "size_by_dp",
    "size_by_velocity",
    "size_pipe",
]
