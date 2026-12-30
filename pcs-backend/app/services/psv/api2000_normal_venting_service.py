"""API 2000 储罐正常呼吸 / 热呼吸 + 润湿面积（Worley WS-CA-PR-024 对账补齐）。

来源：Worley ``WS-CA-PR-024`` ``Calculation Sheet`` / ``Table`` sheet
（API 2000 5th Ed, Table 2B），公式文本见
``docs/reports/worley-standard-calculation-comparison-2026-12-28.md`` §7.2。

覆盖：
  - 正常呼吸：液体流出 → 吸入 0.94×最大流出；液体流入 → 呼出 1.01×最大流入
    （闪点 >37.8°C 或沸点 >148.9°C）或 2.02×最大流入（闪点 <37.8°C）。
  - 热呼吸：XLS F34（容量 ≤200 m³ 用阶梯值 1.69/3.37/16.9/33.7，>200 用四次
    最佳拟合）；Table 2B 27 档表值（B 列吸入、D 列闪点 >37.8°C 呼出、E 列闪点
    <37.8°C 呼出）；Table C 列四次最佳拟合多项式（全范围）。
  - Total Normal Venting：max(选中热吸入 + 正常吸入, 选中热呼出 + 正常呼出)。
  - 润湿面积块：卧式（75% 总表面积 vs 9140 m 高度内表面积取大）、立式（9140 m
    高度内表面积 + 底面暴露比例）、球形（55% 总表面积 vs 9140 m 高度内取大）；
    四种封头端头润湿面积（flat / semi-ellipsoidal / torispherical / hemispherical）。

未覆盖（out_of_scope）：
  - EMERGENCY / VACUUM 工况（无 Worley 基准，保持 api2000_emergency_service 现状）。

接入：本服务已接 API / 前端（批 A：`/psv/api2000-normal-venting`、
`/psv/api2000-wetted-area`）；`breathing_valve_service.calc_breathing_valve_from_normal_venting`
消费 normal/thermal，`api2000_emergency_service.calc_api2000_emergency_with_wetted_area`
消费润湿面积。

表值取档/插值规则：Table 2B 数据按容量线性插值；超出表范围（>30000 m³）钳位到
末档，热吸入最佳拟合仍按四次式连续计算。XLS 允许用户手工选择热呼吸值，本服务
用 ``*_selected_m3_h`` 可选输入承接，未提供时默认取 Table 2B 表值。

算法族 / 口径差异（Worley 16.3 WS-CA-PR-024）：热呼吸 >200 m³ 用 XLS F34
四次最佳拟合，≤200 用阶梯值；Table 2B 表值与最佳拟合并存，默认表值可覆盖；
与 emergency 服务保持独立，只通过上述组合入口对接。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from app.services.exceptions import PcsError

_TABLE_2B_PATH: Final[Path] = (
    Path(__file__).resolve().parents[3] / "data" / "api2000_table_2b.json"
)
_TABLE_2B: Final[dict] = json.loads(_TABLE_2B_PATH.read_text(encoding="utf-8"))
_TABLE_ROWS: Final[list[dict]] = _TABLE_2B["rows"]
_BEST_FIT_COEFFS: Final[tuple[float, ...]] = tuple(
    _TABLE_2B["_best_fit_polynomial_descending"]["coefficients"]
)

_NORMAL_INBREATHING_FACTOR: Final[float] = 0.94
_NORMAL_OUTBREATHING_ABOVE_FACTOR: Final[float] = 1.01
_NORMAL_OUTBREATHING_BELOW_FACTOR: Final[float] = 2.02
# XLS F34 阶梯表（容量 ≤ 阈值 → 值；>200 走四次最佳拟合）
_THERMAL_INBREATHING_STEPS: Final[tuple[tuple[float, float], ...]] = (
    (10.0, 1.69),
    (20.0, 3.37),
    (100.0, 16.9),
    (200.0, 33.7),
)
_FIRE_HEIGHT_MM: Final[float] = 9140.0

TankType = Literal["HORIZONTAL", "VERTICAL", "SPHERE"]
HeadType = Literal["FLAT", "SEMI_ELLIPSOIDAL", "TORISPHERICAL", "HEMISPHERICAL"]
VentingBasis = Literal["inbreathing", "outbreathing"]

_HEAD_FACTORS: Final[dict[str, float]] = {
    "SEMI_ELLIPSOIDAL": 1.09,
    "TORISPHERICAL": 0.842,
    "HEMISPHERICAL": 1.571,
}


class Api2000NormalVentingInputError(PcsError):
    """API 2000 正常/热呼吸或润湿面积输入校验失败（422）。"""

    code = "API2000_NORMAL_VENTING_INPUT_ERROR"
    status = 422


# ---------------------------------------------------------------------------
# Table 2B 最佳拟合 / 查表
# ---------------------------------------------------------------------------


def _poly_best_fit(capacity_m3: float) -> float:
    """Table C 列四次最佳拟合（降幂系数，Horner）。"""
    value = 0.0
    for coeff in _BEST_FIT_COEFFS:
        value = value * capacity_m3 + coeff
    return value


def _lookup_table(capacity_m3: float, key: str) -> float:
    """Table 2B 按容量线性插值（越界钳位到首/末档）。"""
    first = _TABLE_ROWS[0]
    last = _TABLE_ROWS[-1]
    if capacity_m3 <= first["capacity_m3"]:
        return float(first[key])
    if capacity_m3 >= last["capacity_m3"]:
        return float(last[key])
    for left, right in zip(_TABLE_ROWS, _TABLE_ROWS[1:]):
        cap_l = left["capacity_m3"]
        cap_r = right["capacity_m3"]
        if cap_l <= capacity_m3 <= cap_r:
            ratio = (capacity_m3 - cap_l) / (cap_r - cap_l)
            return float(left[key]) + ratio * (float(right[key]) - float(left[key]))
    return float(last[key])


def _thermal_inbreathing_f34(capacity_m3: float) -> float:
    """XLS F34：容量 ≤200 m³ 用阶梯表值，>200 用四次最佳拟合。"""
    for threshold, value in _THERMAL_INBREATHING_STEPS:
        if capacity_m3 <= threshold:
            return value
    return _poly_best_fit(capacity_m3)


# ---------------------------------------------------------------------------
# 正常 / 热呼吸
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Api2000NormalVentingInput:
    """正常 / 热呼吸输入（frozen dataclass）。

    flash_point_above_37p8_c: True = 闪点 >37.8°C 或沸点 >148.9°C（XLS FPBP=1）；
    False = 闪点 <37.8°C（XLS FPBP=2）。
    """

    tank_capacity_m3: float
    max_liquid_outflow_m3_h: float
    max_liquid_inflow_m3_h: float
    flash_point_above_37p8_c: bool = True
    thermal_inbreathing_selected_m3_h: float | None = None
    thermal_outbreathing_selected_m3_h: float | None = None


@dataclass(frozen=True)
class Api2000NormalVentingResult:
    """正常 / 热呼吸结果（frozen dataclass），单位 Nm³/h of air。"""

    normal_inbreathing_m3_h: float
    normal_outbreathing_m3_h: float
    thermal_inbreathing_m3_h: float
    thermal_inbreathing_table_m3_h: float
    thermal_inbreathing_best_fit_m3_h: float
    thermal_inbreathing_selected_m3_h: float
    thermal_outbreathing_m3_h: float | None
    thermal_outbreathing_table_m3_h: float
    thermal_outbreathing_selected_m3_h: float
    total_normal_inbreathing_m3_h: float
    total_normal_outbreathing_m3_h: float
    total_normal_venting_m3_h: float
    total_normal_venting_basis: VentingBasis
    formula_ref: dict[str, str]


def _validate_normal_venting_input(inp: Api2000NormalVentingInput) -> None:
    if inp.tank_capacity_m3 < 0:
        raise Api2000NormalVentingInputError(
            f"tank_capacity_m3={inp.tank_capacity_m3} 不能为负"
        )
    if inp.max_liquid_outflow_m3_h < 0 or inp.max_liquid_inflow_m3_h < 0:
        raise Api2000NormalVentingInputError("最大流出/流入不能为负")
    if (
        inp.thermal_inbreathing_selected_m3_h is not None
        and inp.thermal_inbreathing_selected_m3_h < 0
    ):
        raise Api2000NormalVentingInputError("thermal_inbreathing_selected 不能为负")
    if (
        inp.thermal_outbreathing_selected_m3_h is not None
        and inp.thermal_outbreathing_selected_m3_h < 0
    ):
        raise Api2000NormalVentingInputError("thermal_outbreathing_selected 不能为负")


def calc_api2000_normal_venting(
    inp: Api2000NormalVentingInput,
) -> Api2000NormalVentingResult:
    """正常呼吸 + 热呼吸 + Total Normal Venting（WS-CA-PR-024 口径）。"""
    _validate_normal_venting_input(inp)

    normal_in = _NORMAL_INBREATHING_FACTOR * inp.max_liquid_outflow_m3_h
    out_factor = (
        _NORMAL_OUTBREATHING_ABOVE_FACTOR
        if inp.flash_point_above_37p8_c
        else _NORMAL_OUTBREATHING_BELOW_FACTOR
    )
    normal_out = out_factor * inp.max_liquid_inflow_m3_h

    thermal_in_f34 = _thermal_inbreathing_f34(inp.tank_capacity_m3)
    thermal_in_table = _lookup_table(inp.tank_capacity_m3, "inbreathing_table_nm3_h")
    thermal_in_best_fit = _poly_best_fit(inp.tank_capacity_m3)

    # XLS F36：闪点 <37.8°C 时热呼出直接等于 F34；否则需查表/图
    thermal_out_f36: float | None = (
        None if inp.flash_point_above_37p8_c else thermal_in_f34
    )
    out_key = (
        "outbreathing_fp_gt_37p8_table_nm3_h"
        if inp.flash_point_above_37p8_c
        else "outbreathing_fp_lt_37p8_table_nm3_h"
    )
    thermal_out_table = _lookup_table(inp.tank_capacity_m3, out_key)

    thermal_in_selected = (
        inp.thermal_inbreathing_selected_m3_h
        if inp.thermal_inbreathing_selected_m3_h is not None
        else thermal_in_table
    )
    thermal_out_selected = (
        inp.thermal_outbreathing_selected_m3_h
        if inp.thermal_outbreathing_selected_m3_h is not None
        else thermal_out_table
    )

    total_in = thermal_in_selected + normal_in
    total_out = thermal_out_selected + normal_out
    if total_in > total_out:
        total_venting = total_in
        basis: VentingBasis = "inbreathing"
    else:
        total_venting = total_out
        basis = "outbreathing"

    return Api2000NormalVentingResult(
        normal_inbreathing_m3_h=normal_in,
        normal_outbreathing_m3_h=normal_out,
        thermal_inbreathing_m3_h=thermal_in_f34,
        thermal_inbreathing_table_m3_h=thermal_in_table,
        thermal_inbreathing_best_fit_m3_h=thermal_in_best_fit,
        thermal_inbreathing_selected_m3_h=thermal_in_selected,
        thermal_outbreathing_m3_h=thermal_out_f36,
        thermal_outbreathing_table_m3_h=thermal_out_table,
        thermal_outbreathing_selected_m3_h=thermal_out_selected,
        total_normal_inbreathing_m3_h=total_in,
        total_normal_outbreathing_m3_h=total_out,
        total_normal_venting_m3_h=total_venting,
        total_normal_venting_basis=basis,
        formula_ref={
            "normal_inbreathing": "F29 = 0.94 × F28（最大流出）",
            "normal_outbreathing": (
                "F32 = IF(FPBP=1, 1.01, 2.02) × F30（最大流入）"
            ),
            "thermal_inbreathing": (
                "F34: ≤10→1.69, ≤20→3.37, ≤100→16.9, ≤200→33.7, >200→"
                "四次最佳拟合（API 2000 Table 2B）"
            ),
            "thermal_outbreathing": (
                "F36: 闪点<37.8°C 时=F34；否则查 Table 2B D 列（闪点>37.8°C）"
            ),
            "total_normal_venting": (
                "F38 = MAX(F35+F29, F37+F32)（吸入/呼出取大）"
            ),
            "table_2b_source": "data/api2000_table_2b.json（27 档）",
        },
    )


# ---------------------------------------------------------------------------
# 润湿面积（XLS Calculation Sheet P8:T28 / V13:AF18）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Api2000WettedAreaInput:
    """润湿面积输入（mm；储罐几何）。"""

    tank_type: TankType
    diameter_mm: float
    shell_length_mm: float
    elevation_mm: float = 0.0
    head_type: HeadType = "FLAT"
    base_exposed_pct: float = 0.0


@dataclass(frozen=True)
class Api2000WettedAreaResult:
    """润湿面积结果（m²）。仅对应类型的中间量非 None。"""

    wetted_area_m2: float
    shell_wetted_area_m2: float | None
    head_wetted_area_m2: float | None
    wetted_to_9140_m2: float | None
    total_75pct_m2: float | None
    sphere_55pct_m2: float | None
    method: str
    formula_ref: dict[str, str]


def _validate_wetted_area_input(inp: Api2000WettedAreaInput) -> None:
    if inp.diameter_mm <= 0:
        raise Api2000NormalVentingInputError(
            f"diameter_mm={inp.diameter_mm} 必须 > 0"
        )
    if inp.elevation_mm < 0:
        raise Api2000NormalVentingInputError("elevation_mm 不能为负")
    if inp.tank_type != "SPHERE" and inp.shell_length_mm <= 0:
        raise Api2000NormalVentingInputError(
            f"shell_length_mm={inp.shell_length_mm} 必须 > 0"
        )
    if not (0.0 <= inp.base_exposed_pct <= 100.0):
        raise Api2000NormalVentingInputError("base_exposed_pct 越界 [0, 100]")


def _clamp_unit(value: float) -> float:
    return max(-1.0, min(1.0, value))


def _head_partial_area(
    factor: float, diam_mm: float, h_below_mm: float
) -> float:
    """S25–S28 共用的部分浸润封头面积（h_below = 9140 - elevation）。"""
    x = _clamp_unit(2.0 * (h_below_mm - diam_mm / 2.0) / diam_mm)
    angle = math.acos(x)
    segment = (math.pi / 4.0) - (1.0 / 8.0) * (2.0 * angle - math.sin(2.0 * angle))
    return segment * (diam_mm / 1000.0) ** 2 * 2.0 * factor * 4.0 / math.pi


def _head_wetted_area_s25_s28(
    head_type: HeadType, diam_mm: float, elevation_mm: float
) -> float:
    """水平罐端头润湿面积 S25–S28（两个封头合计）。"""
    if elevation_mm >= _FIRE_HEIGHT_MM:
        return 0.0
    diam_m = diam_mm / 1000.0
    h_below = _FIRE_HEIGHT_MM - elevation_mm
    if diam_mm + elevation_mm <= _FIRE_HEIGHT_MM:
        if head_type == "FLAT":
            return 2.0 * math.pi * diam_m**2 / 4.0
        return 2.0 * _HEAD_FACTORS[head_type] * diam_m**2
    if head_type == "FLAT":
        half_radius_m = diam_mm / 2000.0
        h_m = h_below / 1000.0
        angle = math.acos(_clamp_unit((diam_mm / 2.0 - h_below) / (diam_mm / 2.0)))
        sqrt_term = math.sqrt(max(0.0, 2.0 * half_radius_m * h_m - h_m**2))
        return 2.0 * (
            half_radius_m**2 * angle - (half_radius_m - h_m) * sqrt_term
        )
    return _head_partial_area(_HEAD_FACTORS[head_type], diam_mm, h_below)


def _horizontal_head_full_area(head_type: HeadType, diam_mm: float) -> float:
    """R20 中单个封头的全表面积（m²）。"""
    diam_m = diam_mm / 1000.0
    if head_type == "FLAT":
        return math.pi * diam_m**2 / 4.0
    if head_type == "HEMISPHERICAL":
        return math.pi / 2.0 * diam_m**2
    return _HEAD_FACTORS[head_type] * diam_m**2


def calc_api2000_wetted_area(
    inp: Api2000WettedAreaInput,
) -> Api2000WettedAreaResult:
    """API 2000 / WS-CA-PR-024 润湿面积（F18 口径）。"""
    _validate_wetted_area_input(inp)
    diam = inp.diameter_mm
    tan = inp.shell_length_mm
    h = inp.elevation_mm
    diam_m = diam / 1000.0

    if inp.tank_type == "HORIZONTAL":
        shell = 0.0
        if h < _FIRE_HEIGHT_MM:
            if h + diam <= _FIRE_HEIGHT_MM:
                shell = math.pi * diam * tan / 1_000_000.0
            else:
                angle = math.acos(
                    _clamp_unit((diam - 2.0 * (_FIRE_HEIGHT_MM - h)) / diam)
                )
                shell = tan * diam / 1_000_000.0 * angle
        head = _head_wetted_area_s25_s28(inp.head_type, diam, h)
        to_9140 = head + shell
        head_full = _horizontal_head_full_area(inp.head_type, diam)
        total_75 = 0.75 * (math.pi * diam * tan / 1_000_000.0 + 2.0 * head_full)
        if total_75 > to_9140:
            wetted, method = total_75, "75% of total surface area"
        else:
            wetted, method = to_9140, "surface area to 9140 mm above grade"
        return Api2000WettedAreaResult(
            wetted_area_m2=wetted,
            shell_wetted_area_m2=shell,
            head_wetted_area_m2=head,
            wetted_to_9140_m2=to_9140,
            total_75pct_m2=total_75,
            sphere_55pct_m2=None,
            method=method,
            formula_ref={
                "shell": "R16 = tan·diam/1e6·ACOS((diam-2·(9140-H))/diam) [H<9140]",
                "head": "R15 = S25/S26/S27/S28 按封头类型",
                "wetted": "F18 = horiz = T22 = MAX(R20, R19)",
            },
        )

    if inp.tank_type == "VERTICAL":
        base_area = (
            math.pi * diam_m**2 / 4.0 * inp.base_exposed_pct / 100.0
        )
        if h == 0:
            if tan >= _FIRE_HEIGHT_MM:
                wetted = math.pi * diam * _FIRE_HEIGHT_MM / 1_000_000.0
            else:
                wetted = math.pi * diam * tan / 1_000_000.0
        elif tan + h >= _FIRE_HEIGHT_MM:
            wetted = (
                math.pi * diam * (_FIRE_HEIGHT_MM - h) / 1_000_000.0
                + base_area
            )
        else:
            wetted = math.pi * diam * tan / 1_000_000.0 + base_area
        return Api2000WettedAreaResult(
            wetted_area_m2=wetted,
            shell_wetted_area_m2=None,
            head_wetted_area_m2=None,
            wetted_to_9140_m2=wetted,
            total_75pct_m2=None,
            sphere_55pct_m2=None,
            method="vertical shell + base to 9140 mm above grade",
            formula_ref={"wetted": "F18 = vert = Y15"},
        )

    # SPHERE
    if h >= _FIRE_HEIGHT_MM:
        ac15 = 0.0
    elif h + diam <= _FIRE_HEIGHT_MM:
        ac15 = math.pi * diam_m**2
    else:
        ac15 = math.pi * diam / 1000.0 * (_FIRE_HEIGHT_MM - h) / 1000.0
    ac16 = 0.55 * math.pi * diam_m**2
    wetted = max(ac16, ac15)
    return Api2000WettedAreaResult(
        wetted_area_m2=wetted,
        shell_wetted_area_m2=None,
        head_wetted_area_m2=None,
        wetted_to_9140_m2=ac15,
        total_75pct_m2=None,
        sphere_55pct_m2=ac16,
        method=(
            "55% of total surface area"
            if ac16 >= ac15
            else "surface area to 9140 mm above grade"
        ),
        formula_ref={
            "to_9140": "AC15 = IF(H+diam<=9140, π·(diam/1000)², π·diam/1000·(9140-H)/1000)",
            "sphere_55pct": "AC16 = 0.55·π·(diam/1000)²",
            "wetted": "F18 = sphere = AE18 = MAX(AC16, AC15)",
        },
    )


__all__ = [
    "Api2000NormalVentingInput",
    "Api2000NormalVentingResult",
    "Api2000NormalVentingInputError",
    "Api2000WettedAreaInput",
    "Api2000WettedAreaResult",
    "HeadType",
    "TankType",
    "VentingBasis",
    "calc_api2000_normal_venting",
    "calc_api2000_wetted_area",
]
