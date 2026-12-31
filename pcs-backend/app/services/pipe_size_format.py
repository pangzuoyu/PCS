"""管径展示格式 —— 按项目单位制输出 DN（公制）或 NPS 英制。

管道编号中的管径段不是自由文本，必须由选定/计算得到的 DN 派生：
- 项目 `unit_system == "US"`：输出 ASME B36.10 的 NPS 英制尺寸，如 `4"`、`1 1/2"`；
- 其余（`SI` / 未设置）：输出 `DN100` 形式。

该模块是后端唯一口径，前端 `src/utils/pipeCode.ts` 保持同一映射表。
"""
from __future__ import annotations

# ASME B36.10 标准 DN ↔ NPS（1/8" ~ 48"）
DN_TO_NPS: dict[int, str] = {
    6: "1/8",
    8: "1/4",
    10: "3/8",
    15: "1/2",
    20: "3/4",
    25: "1",
    32: "1 1/4",
    40: "1 1/2",
    50: "2",
    65: "2 1/2",
    80: "3",
    90: "3 1/2",
    100: "4",
    125: "5",
    150: "6",
    200: "8",
    250: "10",
    300: "12",
    350: "14",
    400: "16",
    450: "18",
    500: "20",
    550: "22",
    600: "24",
    650: "26",
    700: "28",
    750: "30",
    800: "32",
    850: "34",
    900: "36",
    950: "38",
    1000: "40",
    1050: "42",
    1100: "44",
    1150: "46",
    1200: "48",
}


def _nearest_dn(dn_mm: float) -> int:
    """把任意正数 DN 归到最近的标准 DN（用于英制 NPS 查表）。"""
    return min(DN_TO_NPS, key=lambda k: (abs(k - dn_mm), k))


def format_pipe_size(dn_mm: int | float, unit_system: str | None) -> str:
    """按项目单位制格式化管径：SI → `DN{int}`，US → NPS 英制（如 `4"`）。"""
    dn = float(dn_mm)
    if dn <= 0:
        dn = 50.0
    if (unit_system or "SI").upper() == "US":
        nps = DN_TO_NPS.get(int(round(dn)))
        if nps is None:
            nps = DN_TO_NPS[_nearest_dn(dn)]
        return f'{nps}"'
    return f"DN{int(round(dn))}"


__all__ = ["DN_TO_NPS", "format_pipe_size"]
