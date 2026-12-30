"""天然气饱和水含量 service（对齐 WS-CA-PR-019）。

XLS WS-CA-PR-019 Calculation sheet 的 F29 主公式：

- 若 ``P_psia > 1100`` 或 ``T_F > 180`` ⇒ 烃类基质用 Behr 指数式；
- 否则 ⇒ 烃类基质用 Kazim 1996 多项式；
- CO2 与 H2S 各自用 XLS VBA 的 ``GPSA_20_8`` / ``GPSA_20_9`` 拟合式，
  按摩尔百分比加权：
  ``W = ((100-CO2-H2S)*W_hc + CO2*GPSA_20_8 + H2S*GPSA_20_9) / 100``
  ⇒ 单位 ``lb/MMscf wet gas``；
- ``mg/Sm³ wet gas = W * 35.315 / 2.205``（保持 XLS 原常数）。

输入采用 SI：温度 °C、压力 kPa、CO2/H2S mol%。内部按 XLS 换算：
``T_F = (9/5)*T_C + 32``、``P_psia = (P_kPa/100) * 14.50377``。

⚠️ 已知 XLS 缺陷（不修改样本 xls）：VBA 注释标 ``GPSA_20_8`` 为 Fig 20-8
H2S、``GPSA_20_9`` 为 Fig 20-9 CO2，但主公式实际交叉接线为
``CO2*GPSA_20_8 + H2S*GPSA_20_9``。本 service 按「对齐 XLS」复现原公式，
并在 ``formula_ref`` 与测试 fixture 登记该缺陷。

⚠️ 与 ``saturation_water_content_service``（湿空气 CoolProp HAPropsSI，dry air
基准）是不同工作流体/算法族/基准，两者不混用。与 ``_glycol_dehydration/behr.py``
的 grid Behr（查表 + Wichert-Aziz 酸气校正）亦为不同实现，不替换。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services.exceptions import PcsError

_PSI_PER_BAR: Final = 14.50377
_LB_MMSCF_TO_MG_SM3: Final = 35.315 / 2.205

_T_MIN_F: Final = 60.0
_T_MAX_F: Final = 300.0
_P_MIN_PSIA: Final = 300.0
_P_MAX_PSIA: Final = 2000.0
_ACID_MAX_MOL_PCT: Final = 40.0
_BEHR_P_THRESHOLD_PSIA: Final = 1100.0
_BEHR_T_THRESHOLD_F: Final = 180.0

_FORMULA_REF: Final[dict[str, str]] = {
    "workbook": "WS-CA-PR-019",
    "hydrocarbon_correlation": "Behr (P>1100 psia or T>180 F) / Kazim 1996 (otherwise)",
    "co2_component": "XLS GPSA_20_8 (cross-wired; see known_defect)",
    "h2s_component": "XLS GPSA_20_9 (cross-wired; see known_defect)",
    "unit_conversion": "mg/Sm3 = lb/MMscf * 35.315 / 2.205",
    "known_defect": (
        "cross-wired: XLS calls CO2*GPSA_20_8 + H2S*GPSA_20_9 while VBA "
        "comments label GPSA_20_8 as Fig 20-8 H2S and GPSA_20_9 as Fig 20-9 CO2"
    ),
}


class NaturalGasWaterContentInputError(PcsError):
    """天然气饱和水含量输入不合法（422）。"""

    code = "NATURAL_GAS_WATER_CONTENT_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class NaturalGasWaterContentInput:
    """输入（SI）；内部转 XLS 使用的 °F / psia。"""

    temperature_c: float
    pressure_kpa: float
    co2_mol_pct: float = 0.0
    h2s_mol_pct: float = 0.0

    def __post_init__(self) -> None:
        if self.temperature_c < -273.15:
            raise NaturalGasWaterContentInputError(
                f"temperature_c={self.temperature_c} 低于绝对零度"
            )
        if self.pressure_kpa <= 0.0:
            raise NaturalGasWaterContentInputError(
                f"pressure_kpa={self.pressure_kpa} 必须 > 0"
            )
        for name, value in (
            ("co2_mol_pct", self.co2_mol_pct),
            ("h2s_mol_pct", self.h2s_mol_pct),
        ):
            if not 0.0 <= value <= 100.0:
                raise NaturalGasWaterContentInputError(
                    f"{name}={value} 必须在 0..100 mol% 之间"
                )
        if self.co2_mol_pct + self.h2s_mol_pct > 100.0:
            raise NaturalGasWaterContentInputError(
                f"co2_mol_pct + h2s_mol_pct = "
                f"{self.co2_mol_pct + self.h2s_mol_pct} 超过 100"
            )


@dataclass(frozen=True)
class NaturalGasWaterContentResult:
    """结果（lb/MMscf wet gas 与 mg/Sm³ wet gas）。"""

    water_content_lb_per_mmscf_wet_gas: float
    water_content_mg_per_sm3_wet_gas: float
    hydrocarbon_water_content_lb_per_mmscf: float
    co2_water_content_lb_per_mmscf: float
    h2s_water_content_lb_per_mmscf: float
    temperature_f: float
    pressure_psia: float
    correlation: str
    temperature_in_range: bool
    pressure_in_range: bool
    acid_gas_in_range: bool
    warnings: tuple[str, ...]
    formula_ref: dict[str, str]


def _behr_water_content_lb_per_mmscf(
    temperature_f: float, pressure_psia: float
) -> float:
    tk = temperature_f + 460.0
    inv_tk = 1.0 / tk
    ln_p = math.log(pressure_psia)
    ln_ptk = math.log(pressure_psia / tk)
    exponent = (
        -17.48151
        + (-4528899.1 * inv_tk**2)
        + (753855200.0 * inv_tk**3)
        + (14.96074 * ln_p)
        + (-2.187018 * ln_p**2)
        + (0.0990396 * ln_p**3)
        + (0.390777 * ln_ptk**2)
        + (-0.101408 * ln_ptk**3)
    )
    return math.exp(exponent)


def _kazim_water_content_lb_per_mmscf(
    temperature_f: float, pressure_psia: float
) -> float:
    if temperature_f < 100.0:
        a = (4.34322, 1.35912, -6.82391, 3.95407)
        b = (1.03776, -0.02865, 0.04198, -0.01945)
    elif temperature_f <= 180.0:
        a = (10.38175, -3.41588, -7.93877, 5.8495)
        b = (1.02674, -0.01235, 0.02313, -0.01155)
    else:
        # XLS VBA 对 T>180 返回全零系数；主公式不会调用该分支。
        return 0.0
    x = (pressure_psia - 350.0) / 600.0
    aa = a[0] + a[1] * x + a[2] * x**2 + a[3] * x**3
    bb = b[0] + b[1] * x + b[2] * x**2 + b[3] * x**3
    return aa * bb**temperature_f


def _gpsa_20_8(temperature_f: float, pressure_psia: float) -> float:
    x = math.log(pressure_psia)
    a = 0.00000128071 * x - 0.0000396623
    b = -0.00128209 * x + 0.0395002
    c = -0.271936 * x + 3.6719
    return math.exp(a * temperature_f**2 + b * temperature_f + c)


def _gpsa_20_9(temperature_f: float, pressure_psia: float) -> float:
    x = math.log(pressure_psia)
    a = 0.00000116889 * x - 0.0000381435
    b = -0.00107905 * x + 0.0378967
    c = (
        -0.0523487 * x**3
        + 1.10222 * x**2
        - 7.92621 * x
        + 20.9942
    )
    return math.exp(a * temperature_f**2 + b * temperature_f + c)


def calc_natural_gas_water_content(
    spec: NaturalGasWaterContentInput,
) -> NaturalGasWaterContentResult:
    """按 WS-CA-PR-019 F29/F30 计算天然气饱和水含量。"""
    t_f = (9.0 / 5.0) * spec.temperature_c + 32.0
    p_psia = (spec.pressure_kpa / 100.0) * _PSI_PER_BAR

    if p_psia > _BEHR_P_THRESHOLD_PSIA or t_f > _BEHR_T_THRESHOLD_F:
        use_behr = True
        hc_water = _behr_water_content_lb_per_mmscf(t_f, p_psia)
        correlation = "BEHR"
    else:
        use_behr = False
        hc_water = _kazim_water_content_lb_per_mmscf(t_f, p_psia)
        correlation = "KAZIM"

    co2_water = _gpsa_20_8(t_f, p_psia)
    h2s_water = _gpsa_20_9(t_f, p_psia)
    hydrocarbon_pct = 100.0 - spec.co2_mol_pct - spec.h2s_mol_pct
    water_lb = (
        hydrocarbon_pct * hc_water
        + spec.co2_mol_pct * co2_water
        + spec.h2s_mol_pct * h2s_water
    ) / 100.0
    water_mg = water_lb * _LB_MMSCF_TO_MG_SM3

    temperature_in_range = _T_MIN_F <= t_f <= _T_MAX_F
    pressure_in_range = _P_MIN_PSIA <= p_psia <= _P_MAX_PSIA
    acid_pct = spec.co2_mol_pct + spec.h2s_mol_pct
    acid_gas_in_range = acid_pct <= _ACID_MAX_MOL_PCT

    warnings: list[str] = []
    if not temperature_in_range:
        warnings.append(
            f"temperature {t_f:.2f} F outside XLS range 60-300 F"
        )
    if not pressure_in_range:
        warnings.append(
            f"pressure {p_psia:.2f} psia outside XLS range 300-2000 psia"
        )
    if not acid_gas_in_range:
        warnings.append(
            f"CO2+H2S {acid_pct:.2f} mol% exceeds XLS limit 40 mol%"
        )

    formula_ref = dict(_FORMULA_REF)
    formula_ref["hydrocarbon_correlation"] = (
        "Behr" if use_behr else "Kazim 1996"
    )

    return NaturalGasWaterContentResult(
        water_content_lb_per_mmscf_wet_gas=water_lb,
        water_content_mg_per_sm3_wet_gas=water_mg,
        hydrocarbon_water_content_lb_per_mmscf=hc_water,
        co2_water_content_lb_per_mmscf=co2_water,
        h2s_water_content_lb_per_mmscf=h2s_water,
        temperature_f=t_f,
        pressure_psia=p_psia,
        correlation=correlation,
        temperature_in_range=temperature_in_range,
        pressure_in_range=pressure_in_range,
        acid_gas_in_range=acid_gas_in_range,
        warnings=tuple(warnings),
        formula_ref=formula_ref,
    )
