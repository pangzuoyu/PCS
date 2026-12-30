"""2026-12-28 Worley 013 逐格对账测试：WS-CA-PR-013 容器部分容积 / 润湿面积。

数据源：sample/Process caculation from Worley/16.3 Standard Calculation/
WS-CA-PR-013.xls（gitignored 只读）；fixture 中的值为 xlrd 缓存值全精度转录。

覆盖：
- 立式 Vert-Vol&Area：D=1.8 m, T/T=4.5 m, 2:1 椭圆封头, H=0.45/0.9/1.35 m
  → partial_volume_m3 / total_volume_m3 / wetted_area_m2 / total_wetted_area_m2
- 卧式 Horiz-Vol&Area-SI：D=1.8 m, T/T=4.5 m, 2:1 椭圆封头, H=0.9 m（半满）
  → total_volume_m3 / partial_volume_m3 / wetted_area_m2 / total_wetted_area_m2
- 字段分解恒等式（head + cylinder = partial / wetted）
- 卧式封头润湿面积回归（2026-12-28 修正数值积分错误：旧值 12.7279 m² 低估）
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from app.services.vessel.vessel_service import (
    PartialVolumeInput,
    WettedAreaInput,
    calc_partial_volume,
    calc_wetted_area,
)

_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "reference_c13_vessel_geometry.json"
)
REFERENCE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))

_CASES = REFERENCE["cases"]


def _case_ids() -> list[str]:
    return [c["id"] for c in _CASES]


@pytest.mark.parametrize("case", _CASES, ids=_case_ids())
def test_reference_c13_volume_and_wetted_area(case: dict) -> None:
    """逐工况对账：容积/润湿面积与 XLS 缓存值在 per-field 容差内一致。"""
    si = case["service_inputs"]
    exp = case["xls_outputs"]
    tol = case["tolerance"]

    pv = calc_partial_volume(
        PartialVolumeInput(
            D_m=si["D_m"],
            L_m=si["L_m"],
            head_type=si["head_type"],
            H_m=si["H_m"],
            vessel_shape=si["vessel_shape"],
        )
    )
    wa = calc_wetted_area(
        WettedAreaInput(
            D_m=si["D_m"],
            L_m=si["L_m"],
            head_type=si["head_type"],
            H_m=si["H_m"],
            vessel_shape=si["vessel_shape"],
        )
    )

    assert pv.vessel_shape_used == si["vessel_shape"]
    assert wa.vessel_shape_used == si["vessel_shape"]

    assert math.isclose(
        pv.partial_volume_m3,
        exp["partial_volume_m3"],
        rel_tol=tol["partial_volume_m3"]["rel"],
    ), f"{case['id']} partial_volume_m3={pv.partial_volume_m3!r}"
    assert math.isclose(
        pv.total_volume_m3,
        exp["total_volume_m3"],
        rel_tol=tol["total_volume_m3"]["rel"],
    ), f"{case['id']} total_volume_m3={pv.total_volume_m3!r}"
    assert math.isclose(
        wa.wetted_area_m2,
        exp["wetted_area_m2"],
        rel_tol=tol["wetted_area_m2"]["rel"],
    ), f"{case['id']} wetted_area_m2={wa.wetted_area_m2!r}"
    assert math.isclose(
        wa.total_wetted_area_m2,
        exp["total_wetted_area_m2"],
        rel_tol=tol["total_wetted_area_m2"]["rel"],
    ), f"{case['id']} total_wetted_area_m2={wa.total_wetted_area_m2!r}"

    # 字段分解恒等式
    assert math.isclose(
        pv.partial_volume_m3,
        pv.head_volume_m3 + pv.cylinder_volume_m3,
        rel_tol=1e-12,
    )
    assert math.isclose(
        wa.wetted_area_m2,
        wa.head_area_m2 + wa.cylinder_area_m2,
        rel_tol=1e-12,
    )


def test_reference_c13_horizontal_half_fill_wetted_area_regression() -> None:
    """卧式半满：wetted = total/2（对称性）且封头润湿面积不可被数值积分吞掉。

    2026-12-28 前 _head_partial_wetted_area_horizontal 把 arc_len×dz 再交给
    trapz，实际积分 ∫arc_len·dz²，封头润湿面积仅 0.0045 m²，总值 12.7279 m²
    （比 XLS/几何真值 16.2356 低 21.6%）。修正后 total/2 关系成立。
    """
    inp = WettedAreaInput(
        D_m=1.8,
        L_m=4.5,
        head_type="2:1_ELLIPTICAL",
        H_m=0.9,
        vessel_shape="HORIZONTAL",
    )
    wa = calc_wetted_area(inp)
    assert math.isclose(
        wa.wetted_area_m2, wa.total_wetted_area_m2 / 2.0, rel_tol=2e-5
    )
    # 单头完整面积 ~3.5121 m²；半满两端封头润湿面积应 ~一个完整封头面积
    assert 3.5 < wa.head_area_m2 < 3.52
    assert wa.cylinder_area_m2 == pytest.approx(
        math.pi * 1.8 * 4.5 / 2.0, rel=1e-12
    )


def test_reference_c13_root_cause_notes_registered() -> None:
    """登记项守卫：已知口径差（1.084 系数 / 半满对称性 / 数值积分）不得漂移。"""
    note_ids = {n["id"] for n in REFERENCE["root_cause_notes"]}
    assert note_ids == {
        "xls_head_area_coefficient_1p084",
        "horizontal_wetted_half_fill_symmetry",
        "horizontal_partial_volume_numeric",
    }
    assert len(REFERENCE["out_of_scope"]) == 3
