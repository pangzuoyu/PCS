"""PMS 管道材料等级索引 —— 由等级明细实时推导，不落库。

索引只在响应时计算：编辑/新建/删除某个等级后，下一次列表读数自然反映变化。
"""
from __future__ import annotations

import re
from typing import Any

from app.schemas.pms import PmsIndexRow, PmsPTRating, PmsSpec

_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _distinct(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        v = v.strip()
        if v and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _split_fluids(service: str) -> list[str]:
    """SERVICE 行里的多个流体是「或」关系（如 Steam, Condensate）⇒ 拆成列表。"""
    if not service:
        return []
    return _distinct([part for part in re.split(r"[,，;；、\n]+", service)])


def _temp_max(temp: str) -> float | None:
    nums = [float(x) for x in _NUM_RE.findall(temp)]
    return max(nums) if nums else None


def _design_from_pt(pt_rating: list[PmsPTRating]) -> tuple[str, str]:
    """取最高适用温度点及对应压力（保留原文格式）。"""
    best: tuple[float, str, str] | None = None
    for row in pt_rating:
        temp = _text(row.temp)
        pressure = _text(row.pressure)
        if not temp or not pressure:
            continue
        tmax = _temp_max(temp)
        if tmax is None:
            continue
        if best is None or tmax > best[0]:
            best = (tmax, temp, pressure)
    if best is None:
        return "", ""
    return best[2], best[1]


def build_pms_index(item: Any) -> PmsIndexRow:
    """由 `PmsItem.spec_json`（及 4 个基础字段）生成索引行。"""
    raw = getattr(item, "spec_json", None) or {}
    try:
        spec = PmsSpec.model_validate(raw)
    except Exception:  # noqa: BLE001 — 老行/异常 JSON 退回空明细，不阻断列表
        spec = PmsSpec()

    def group(name: str):
        return [c for c in spec.components if c.group == name]

    service = spec.service or item.description
    design_pressure, design_temperature = _design_from_pt(spec.pt_rating)

    flange_parts: list[str] = []
    for c in group("FLANGE"):
        vals = [_text(c.grade), _text(c.type_or_thk), _text(c.face)]
        part = " ".join(v for v in vals if v)
        if part:
            flange_parts.append(part)
    flange_rating = " / ".join(_distinct(flange_parts))

    pipe_materials = _distinct([_text(c.material) for c in group("PIPE")])
    basic_material = " / ".join(pipe_materials) or item.pms_class
    nps = " / ".join(_distinct([_text(c.nom_size) for c in group("PIPE")]))

    return PmsIndexRow(
        piping_class=item.pms_no,
        service=service,
        fluid=_split_fluids(spec.service),
        design_pressure=design_pressure,
        design_temperature=design_temperature,
        flange_rating=flange_rating,
        corrosion_allowance=spec.corrosion_allowance,
        basic_material=basic_material,
        nps=nps,
    )
