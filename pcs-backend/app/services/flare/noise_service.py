"""C-23 FLARE 噪声（API 521 §6.4 + ISO 9613-2 + A 加权声压级）。

按 SPEC §3.10.3 V1.5：
- API 521 §6.4 火焰声功率 L_w ≈ 145 dB(A)（参考 10 MW 火焰）
- ISO 9613-2 衰减 L_p(r) = L_w - 20·log10(r) - A_atm·r/1000 + D
- A 加权声压级 dB(A)
- Leq,24h 等效连续声级

M-1 v2 BLOCKER: 无 imperial_units 字段（FLARE 物理量仅 SI）
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from app.services._compound_config_cache import get_iso9613_abs_default_db_per_km
from app.services.exceptions import PcsError

_API_521_REFERENCE_LW_DBA: Final[float] = 145.0
_REFERENCE_FLAME_POWER_KW: Final[float] = 10.0

_DEFAULT_ATM_ABS_DB_PER_KM: Final[float] = 1.5

_24H_IN_MINUTES: Final[float] = 1440.0


def _resolve_default_atm_abs_db_per_km() -> float:
    """5 min TTL 缓存加载 ISO 9613-2 默认大气吸收系数；DB 不可达时 fallback 到内联常量。"""
    db_value = get_iso9613_abs_default_db_per_km()
    return db_value if db_value is not None else _DEFAULT_ATM_ABS_DB_PER_KM


class FlareNoiseInputError(PcsError):
    code = "FLARE_NOISE_INPUT_ERROR"
    status = 422


@dataclass(frozen=True)
class FlareNoiseInput:
    flame_power_kw: float
    receiver_distance_m: float
    frequency_hz: float = 500.0
    # C5: None → 5 min TTL cache 解析（fallback 到内联 _DEFAULT_ATM_ABS_DB_PER_KM）
    atmospheric_absorption_db_per_km: float | None = None
    directivity_factor_db: float = 3.0
    event_duration_min: float = 1.0
    n_events_per_24h: int = 1


@dataclass(frozen=True)
class FlareNoiseResult:
    sound_pressure_level_dbA: float
    leq_24h_dbA: float
    flame_power_kw_used: float
    directivity_factor_db_used: float
    formula_ref: dict[str, str]


def _validate_input(inp: FlareNoiseInput) -> None:
    if inp.flame_power_kw <= 0:
        raise FlareNoiseInputError(f"Q_flame={inp.flame_power_kw} 必须 > 0")
    if inp.receiver_distance_m <= 0:
        raise FlareNoiseInputError(f"r={inp.receiver_distance_m} 必须 > 0")
    if inp.frequency_hz <= 0:
        raise FlareNoiseInputError(f"f={inp.frequency_hz} 必须 > 0")
    if (
        inp.atmospheric_absorption_db_per_km is not None
        and inp.atmospheric_absorption_db_per_km < 0
    ):
        raise FlareNoiseInputError("大气吸收系数必须 ≥ 0")
    if inp.event_duration_min <= 0:
        raise FlareNoiseInputError("事件持续时间必须 > 0")
    if inp.n_events_per_24h < 1:
        raise FlareNoiseInputError("事件频次必须 ≥ 1")


def _flame_power_to_lw(flame_power_kw: float) -> float:
    return _API_521_REFERENCE_LW_DBA + 10.0 * math.log10(
        flame_power_kw / _REFERENCE_FLAME_POWER_KW
    )


def calc_flare_noise(inp: FlareNoiseInput) -> FlareNoiseResult:
    """API 521 §6.4 + ISO 9613-2 A 加权声压级 + Leq,24h。

    Args:
        inp: FlareNoiseInput（含 Q_flame_kw / r_m / f_hz / A_atm / D /
            T_event_min / N_per_24h）。

    Returns:
        FlareNoiseResult（含 sound_pressure_level_dbA / leq_24h_dbA /
        flame_power_kw_used / directivity_factor_db_used / formula_ref）。

    Raises:
        FlareNoiseInputError: 输入字段越界或非正（422）。
    """
    _validate_input(inp)

    # C5: 5 min TTL cache 解析大气吸收系数；None → cache fallback (1.5 dB/km)
    if inp.atmospheric_absorption_db_per_km is None:
        A_db_per_km = _resolve_default_atm_abs_db_per_km()
    else:
        A_db_per_km = inp.atmospheric_absorption_db_per_km

    L_w = _flame_power_to_lw(inp.flame_power_kw)
    L_p = (
        L_w
        - 20.0 * math.log10(inp.receiver_distance_m)
        - A_db_per_km * inp.receiver_distance_m / 1000.0
        + inp.directivity_factor_db
    )

    leq = L_p + 10.0 * math.log10(
        inp.event_duration_min * inp.n_events_per_24h / _24H_IN_MINUTES
    )

    return FlareNoiseResult(
        sound_pressure_level_dbA=L_p,
        leq_24h_dbA=leq,
        flame_power_kw_used=inp.flame_power_kw,
        directivity_factor_db_used=inp.directivity_factor_db,
        formula_ref={
            "source_power": "API 521 §6.4 (10 MW ref 145 dB(A))",
            "attenuation": "ISO 9613-2 L_p(r) = L_w - 20·log10(r) - A·r/1000 + D",
            "leq": "ISO 1996 Leq,24h = L_p + 10·log10(T_event·N / T_ref)",
        },
    )


__all__ = [
    "FlareNoiseInput",
    "FlareNoiseInputError",
    "FlareNoiseResult",
    "calc_flare_noise",
]

# ─────────────────── WS-CA-PR-033 / WS-CA-PR-027 精确声谱 ───────────────────

_NOISE_BANDS = (31.5, 63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0)
_A_WEIGHTS = (-39.0, -26.0, -16.0, -9.0, -3.0, 0.0, 1.0, 1.0, -1.0, -6.6)


@dataclass(frozen=True)
class ExactFlareNoiseInput:
    flare_height_ft: float
    receiver_distance_ft: float
    flare_gas_flow_mmscfd: float | None = None
    lhv_btu_scf: float | None = None
    flare_gas_mass_lbm_h: float | None = None
    lhv_btu_lbm: float | None = None
    thermoacoustic_efficiency: float = 1e-6
    low_freq_falloff_db_oct: float = 8.5
    high_freq_falloff_db_oct: float = 2.8


@dataclass(frozen=True)
class ExactFlareNoiseResult:
    calorific_value_btu_h: float
    heat_release_kw: float
    sound_power_total_db: float
    sound_power_500hz_db: float
    band_pwl_db: tuple[float, ...]
    band_spl_db: tuple[float, ...]
    band_spla_db: tuple[float, ...]
    sound_pressure_level_dbA: float
    distance_ft: float
    formula_ref: str = "WS-CA-PR-033 (Flare Noise Prediction)"


def calc_exact_flare_noise(inp: ExactFlareNoiseInput) -> ExactFlareNoiseResult:
    if inp.flare_height_ft < 0 or inp.receiver_distance_ft < 0:
        raise FlareNoiseInputError("火炬高度与距离不得为负")
    if inp.flare_height_ft == 0 and inp.receiver_distance_ft == 0:
        raise FlareNoiseInputError("距离声源距离不得为 0")
    if inp.thermoacoustic_efficiency <= 0:
        raise FlareNoiseInputError("thermoacoustic_efficiency 必须 > 0")
    if inp.flare_gas_flow_mmscfd is not None and inp.lhv_btu_scf is not None:
        q_btu_h = inp.flare_gas_flow_mmscfd * 1e6 * inp.lhv_btu_scf
    elif inp.flare_gas_mass_lbm_h is not None and inp.lhv_btu_lbm is not None:
        q_btu_h = inp.flare_gas_mass_lbm_h * inp.lhv_btu_lbm
    else:
        raise FlareNoiseInputError("需提供 (mmscfd, lhv_btu_scf) 或 (lbm/h, lhv_btu_lbm)")
    if q_btu_h <= 0:
        raise FlareNoiseInputError("热负荷必须 > 0")
    q_kw = q_btu_h / 3412.0
    acoustic_w = 1000.0 * q_kw * inp.thermoacoustic_efficiency
    pwl_total = 10.0 * math.log10(acoustic_w / 1e-12)
    # 样表按倍频程阶数计（31.5 Hz 位于 500 Hz 以下第 4 个倍频程，63 Hz 第 3 个），
    # 不用 log2(500/31.5)=3.9885 的精确频率比。
    offsets = []
    for band in _NOISE_BANDS:
        if band < 500.0:
            octaves = round(math.log2(500.0 / 31.5)) - round(math.log2(band / 31.5))
            offsets.append(-octaves * inp.low_freq_falloff_db_oct)
        elif band > 500.0:
            offsets.append(-math.log2(band / 500.0) * inp.high_freq_falloff_db_oct)
        else:
            offsets.append(0.0)
    sum_factor = sum(10.0 ** (o / 10.0) for o in offsets)
    pwl500 = pwl_total - 10.0 * math.log10(sum_factor)
    band_pwl = tuple(pwl500 + o for o in offsets)
    r_ft = math.hypot(inp.flare_height_ft, inp.receiver_distance_ft)
    attenuation = 20.0 * math.log10(r_ft) + 0.5
    band_spl = tuple(p - attenuation for p in band_pwl)
    band_spla = tuple(spl + w for spl, w in zip(band_spl, _A_WEIGHTS, strict=True))
    spla = 10.0 * math.log10(sum(10.0 ** (v / 10.0) for v in band_spla))
    return ExactFlareNoiseResult(
        calorific_value_btu_h=q_btu_h,
        heat_release_kw=q_kw,
        sound_power_total_db=pwl_total,
        sound_power_500hz_db=pwl500,
        band_pwl_db=band_pwl,
        band_spl_db=band_spl,
        band_spla_db=band_spla,
        sound_pressure_level_dbA=spla,
        distance_ft=r_ft,
    )


__all__ += [
    "ExactFlareNoiseInput",
    "ExactFlareNoiseResult",
    "calc_exact_flare_noise",
]
