"""石油物流虚拟组分物性解析（PetroleumService 的物流/下游接入层）。

职责：
1. 把用户录入/切割得到的虚拟组分（沸点或沸程 + 相对密度）批量送入
   ``PetroleumService.estimate``，补齐 MW/Tc/Pc/ω/20°C 运动粘度；
2. 按摩尔分率（缺省等权）折算物流混合物的标量物性；
3. 写回 ``Stream.pseudo_components_json`` 与标量物性列；
4. 下游计算入口 / 物流响应在缺少物性时自动调用本模块（无需用户手算再录入）。
"""
from __future__ import annotations

from typing import Any

from app.services.exceptions import PcsError
from app.services.petroleum_service import PetroleumService

_DEFAULT_SG = 0.85
_WATER_DENSITY_20C = 999.0


def _component_name(raw: dict[str, Any], index: int) -> str:
    name = raw.get("name") or raw.get("canonical_name")
    if name:
        return str(name)
    start, end = raw.get("tb_start_c"), raw.get("tb_end_c")
    if start is not None and end is not None:
        return f"PSEUDO-{float(start):g}-{float(end):g}C"
    return f"PSEUDO-{index + 1}"


def _component_tb(raw: dict[str, Any], *, strict: bool) -> float | None:
    """取虚拟组分代表性沸点：tb_c / tb_mid_c / 沸程中点。"""
    for key in ("tb_c", "tb_mid_c"):
        value = raw.get(key)
        if value is not None:
            return float(value)
    start, end = raw.get("tb_start_c"), raw.get("tb_end_c")
    if start is not None and end is not None:
        return (float(start) + float(end)) / 2.0
    if start is not None:
        return float(start)
    if end is not None:
        return float(end)
    if strict:
        raise PcsError(
            "虚拟组分缺少沸点（请填写沸点或沸程）",
            code="PETRO_INVALID_TB",
            status=422,
        )
    return None


def enrich_pseudo_component(raw: dict[str, Any], index: int) -> dict[str, Any]:
    """单个虚拟组分估算（严格模式：缺沸点报 422）。"""
    tb_c = _component_tb(raw, strict=True)
    assert tb_c is not None  # strict 保证
    sg = float(raw.get("sg") if raw.get("sg") is not None else _DEFAULT_SG)
    est = PetroleumService.estimate(tb_c, sg)
    start = raw.get("tb_start_c")
    end = raw.get("tb_end_c")
    name = _component_name(raw, index)
    out = dict(raw)
    out.update(
        {
            "index": index,
            "name": name,
            "tb_c": tb_c,
            "tb_mid_c": tb_c,
            "tb_start_c": float(start) if start is not None else tb_c,
            "tb_end_c": float(end) if end is not None else tb_c,
            "sg": sg,
            **est,
            "properties_source": "PETROLEUM_SERVICE",
        }
    )
    out.setdefault("composition_key", raw.get("composition_key") or f"PSEUDO:{name}")
    return out


def enrich_pseudo_components(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """批量估算虚拟组分（任一失败即抛 PcsError）。"""
    if not rows:
        raise PcsError("至少需要一个虚拟组分", code="PETRO_BAD_RANGE", status=422)
    return [enrich_pseudo_component(row, i) for i, row in enumerate(rows)]


def cut_pseudo_components(
    t_start_c: float,
    t_end_c: float,
    *,
    cut_width_c: float = 25.0,
    sg: float = _DEFAULT_SG,
) -> list[dict[str, Any]]:
    """沸程切割并生成可直接落库/估算的虚拟组分列表。"""
    cuts = PetroleumService.cut_pseudo_components(
        t_start_c, t_end_c, cut_width_c=cut_width_c, sg=sg
    )
    out = []
    for cut in cuts:
        name = f"PSEUDO-{cut['tb_start_c']:g}-{cut['tb_end_c']:g}C"
        out.append(
            {
                **cut,
                "name": name,
                "tb_c": cut["tb_mid_c"],
                "composition_key": f"PSEUDO:{name}",
                "properties_source": "PETROLEUM_SERVICE",
            }
        )
    return out


def _weights(components: list[dict[str, Any]]) -> list[float]:
    mole = [c.get("mole_fraction") for c in components]
    if any(v is not None and float(v) > 0 for v in mole):
        raw = [float(v or 0.0) for v in mole]
    else:
        weight = [c.get("weight_fraction") for c in components]
        if any(v is not None and float(v) > 0 for v in weight):
            raw = [float(v or 0.0) for v in weight]
        else:
            raw = [1.0 for _ in components]
    total = sum(raw)
    if total <= 0:
        return [1.0 / len(components)] * len(components)
    return [w / total for w in raw]


def mixture_properties(components: list[dict[str, Any]]) -> dict[str, float]:
    """虚拟组分混合物物性（摩尔分率加权，缺省等权）。"""
    weights = _weights(components)
    mw = sum(w * float(c["mw"]) for w, c in zip(weights, components, strict=True))
    tc_k = sum(w * float(c["tc_k"]) for w, c in zip(weights, components, strict=True))
    pc_mpa = sum(w * float(c["pc_mpa"]) for w, c in zip(weights, components, strict=True))
    omega = sum(w * float(c["omega"]) for w, c in zip(weights, components, strict=True))
    nu_cst = sum(
        w * float(c["nu_20c_cst"]) for w, c in zip(weights, components, strict=True)
    )
    sg = sum(w * float(c["sg"]) for w, c in zip(weights, components, strict=True))
    density = sg * _WATER_DENSITY_20C
    nu_m2_s = nu_cst * 1e-6
    return {
        "molecular_weight": mw,
        "critical_temp_k": tc_k,
        "critical_press_pa": pc_mpa * 1e6,
        "omega": omega,
        "nu_20c_cst": nu_cst,
        "specific_gravity": sg,
        "liquid_density": density,
        "liquid_viscosity_kinematic": nu_m2_s,
        "liquid_viscosity_dynamic": nu_m2_s * density,
    }


def _stream_scalar_fields(mixture: dict[str, float]) -> dict[str, float]:
    return {
        "molecular_weight": mixture["molecular_weight"],
        "critical_temp": mixture["critical_temp_k"],
        "critical_press": mixture["critical_press_pa"],
        "specific_gravity": mixture["specific_gravity"],
        "liquid_density": mixture["liquid_density"],
        "liquid_viscosity_kinematic": mixture["liquid_viscosity_kinematic"],
        "liquid_viscosity_dynamic": mixture["liquid_viscosity_dynamic"],
    }


def apply_to_stream(
    stream: Any,
    components: list[dict[str, Any]],
    *,
    overwrite: bool = True,
) -> dict[str, float]:
    """把虚拟组分估算结果写回 Stream（默认覆盖标量；非覆盖只补空值）。"""
    mixture = mixture_properties(components)
    stream.pseudo_components_json = components
    fields = _stream_scalar_fields(mixture)
    for key, value in fields.items():
        if overwrite or getattr(stream, key, None) is None:
            setattr(stream, key, value)
    estimation = dict(stream.property_estimation_json or {})
    estimation.update(
        {
            "petroleum": {
                "source": "PetroleumService",
                "method": "RD80 + Kesler-Lee + Twu-1985",
                "pseudo_components_count": len(components),
                "mixture": mixture,
            }
        }
    )
    stream.property_estimation_json = estimation
    return mixture


def resolve_stored_components(
    pseudo_components: list[dict[str, Any]] | None,
) -> list[dict[str, Any]] | None:
    """解析已存储虚拟组分（带沸点的行）；全部不可解析时返回 None。"""
    if not pseudo_components:
        return None
    enriched: list[dict[str, Any]] = []
    for row in pseudo_components:
        if not isinstance(row, dict):
            continue
        if _component_tb(row, strict=False) is None:
            continue
        try:
            enriched.append(enrich_pseudo_component(row, len(enriched)))
        except PcsError:
            continue
    return enriched or None


def resolve_stream_properties(stream: Any) -> dict[str, Any] | None:
    """非落库解析：返回 ``{components, mixture}``；无可解析组分时 None。"""
    if getattr(stream, "data_mode", None) != "PETROLEUM":
        return None
    components = resolve_stored_components(stream.pseudo_components_json)
    if not components:
        return None
    return {"components": components, "mixture": mixture_properties(components)}


def resolve_and_apply_for_calc(stream: Any) -> dict[str, Any] | None:
    """下游计算自动补齐：解析虚拟组分并只补缺失标量物性（不覆盖用户值）。"""
    resolved = resolve_stream_properties(stream)
    if not resolved:
        return None
    apply_to_stream(stream, resolved["components"], overwrite=False)
    return resolved


def stream_property_fallback(stream: Any) -> dict[str, float]:
    """物流响应自动补全：返回虚拟组分折算的标量物性（不落库）。"""
    resolved = resolve_stream_properties(stream)
    if not resolved:
        return {}
    return _stream_scalar_fields(resolved["mixture"])
