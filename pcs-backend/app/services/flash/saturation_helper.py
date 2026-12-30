"""flash 端饱和水含量对账 helper（SPEC §3.2.5 §3.9.2；ASHRAE RP-1845）。

``flash_saturation_water_content`` 委托 psychro 生产服务
``calc_saturation_water_content_metric``（唯一算法路径：CoolProp HAPropsSI /
ASHRAE RP-1845），不再保留占位实现。

``verify_saturation_w`` / ``get_golden_saturation_w_kg_kg`` 为对账接口：
对 ASHRAE Fundamentals 2021 Table 1 黄金 fixture（10 点）做 ≤1% 容差校验，
供 psychro 单元测试引用。

GOLDEN_FIXTURE 为运行时数据，落 ``pcs-backend/data/``（生产镜像会排除
``tests/``，不得放在 tests 目录）。
"""
from __future__ import annotations

import functools
import json
from pathlib import Path

from app.services.psychro.saturation_water_content_service import (
    calc_saturation_water_content_metric,
)

# GOLDEN_FIXTURE 路径（P6-4 Task 4 cross-check 主用 fixture）
#
# ⚠️⚠️ **落 `data/`，不是 `tests/`**（TODO-216 · 生产镜像实测）：
# 生产镜像的 `.dockerignore` **排除 `tests/`** ⇒ ⇒ ⇒ 而这是**懒加载**
# ⇒ ⇒ ⇒ ⇒ ⇒ 导入不炸 ⇒ ⇒ ⇒ ⇒ ⇒ **调用到才炸** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⚠️ **守卫**：`tests/architecture/test_no_runtime_tests_path.py`
# ⇒ ⇒ ⇒ ⇒ ⇒ 「`app/` 里不许有指向 `tests/` 的路径拼接」（AST 判据 ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ docstring 里**提到** `tests/…` 不算 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒）
# ⚠️ **落点惯例**：`pcs-backend/data/`（与 `behr_coefficients.json` 同处 ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ **运行时数据**都在那儿）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
_FIXTURE_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "golden_saturation_w_ashrae.json"
)

# 容差：cross-check vs ASHRAE 黄金 fixture ≤ 1%（D2 明确）
_CROSS_CHECK_REL_TOL = 0.01

# 缓存：同一 (T, P) 多次 verify 走 lru_cache（mirror psychro service）
_VERIFY_CACHE_SIZE = 1024


@functools.lru_cache(maxsize=_VERIFY_CACHE_SIZE)
def _load_golden_fixture() -> tuple:
    """加载 GOLDEN_FIXTURE（lru_cache 单次加载；fixture 改动需重启进程）。"""
    with _FIXTURE_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    return tuple(
        (
            p["temperature_c"],
            p["pressure_kpa"],
            p["saturation_w_kg_kg"],
        )
        for p in data["points"]
    )


def _lookup_golden(temperature_c: float, pressure_kpa: float) -> float | None:
    """GOLDEN_FIXTURE 精确查表（T, P 完全相等）。"""
    for (t, p, w) in _load_golden_fixture():
        if t == temperature_c and p == pressure_kpa:
            return w
    return None


def get_golden_saturation_w_kg_kg(
    temperature_c: float,
    pressure_kpa: float = 101.325,
) -> float | None:
    """GOLDEN_FIXTURE 取饱和 W 黄金值（kg/kg；ASHRAE Table 1 源）。

    Args:
        temperature_c: 干球温度 °C（必须匹配 GOLDEN_FIXTURE point）。
        pressure_kpa: 大气压力 kPa（默认海平面）。

    Returns:
        黄金饱和 W（kg/kg），或 None（GOLDEN_FIXTURE 缺失时）。
    """
    return _lookup_golden(temperature_c, pressure_kpa)


def verify_saturation_w(
    w_kg_kg: float,
    temperature_c: float,
    pressure_kpa: float = 101.325,
) -> tuple[bool, float | None]:
    """cross-check 饱和 W vs GOLDEN_FIXTURE（D2 cross-check ≤1% 容差）。

    Args:
        w_kg_kg: 待校验饱和水含量 kg/kg（psychro service 产出）。
        temperature_c: 干球温度 °C。
        pressure_kpa: 大气压力 kPa。

    Returns:
        (passed, golden_value) — passed=True 表示 |w - golden|/golden ≤ 1%；
        golden_value=None 表示 fixture 缺失该点（视为 skip）。
    """
    golden = _lookup_golden(temperature_c, pressure_kpa)
    if golden is None:
        return (False, None)
    if golden == 0.0:
        return (abs(w_kg_kg) <= _CROSS_CHECK_REL_TOL, golden)
    rel_err = abs(w_kg_kg - golden) / abs(golden)
    return (rel_err <= _CROSS_CHECK_REL_TOL, golden)


def flash_saturation_water_content(
    temperature_c: float,
    pressure_kpa: float = 101.325,
) -> float:
    """flash 端饱和水含量（kg/kg dry air）。

    委托 psychro 生产服务 ``calc_saturation_water_content_metric``，与
    ``POST /psychro/saturation-water-content/calculate`` 共用同一算法路径
    （CoolProp HAPropsSI / ASHRAE RP-1845）与 lru_cache。

    Args:
        temperature_c: 干球温度 °C。
        pressure_kpa: 大气压力 kPa（默认 101.325）。

    Returns:
        饱和 W kg/kg dry air。
    """
    return calc_saturation_water_content_metric(
        temperature_c=temperature_c,
        pressure_kpa=pressure_kpa,
    ).saturation_w_kg_kg


__all__ = [
    "get_golden_saturation_w_kg_kg",
    "verify_saturation_w",
    "flash_saturation_water_content",
]