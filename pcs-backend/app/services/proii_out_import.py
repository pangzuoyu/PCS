"""PRO/II ``.out`` 单文件导入解析（无 ``.inp`` 时的尽力解析）。

用户裁决（2026-12-21）：「仅 .out 也支持」；缺组成/组成不可解析 ⇒ 告警，
组成置空照常预览，不阻断。

职责：
- 调 ``parse_proii_out_sections`` 取段；
- 流字段 → ``ParsedStream``（含已映射的扩展物性，SI）；
- 组成校验（非负、百分数和 90–110、别名/CAS 可解析）→ ``{CAS: mol_frac}``；
  含虚拟/未识别组分 ⇒ 保留 ``pseudo_components_json`` 并告警；
- 汇总 warnings / unreliable / convergence / column summary。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.component_cas import mw_by_cas
from app.services.component_name_resolver import (
    composition_key_for,
    is_pseudo_component_name,
    resolve_component_name,
)
from app.services.composition_normalizer import (
    CompositionMassToMoleError,
    normalize_composition_mass_to_mole,
)
from app.services.proii_parser import ConvergenceStatus, parse_proii_out_sections
from app.services.property_completion import ParsedStream

_C_TO_K = 273.15
_PA_PER_KGCM2 = 98066.5
_KCAL_KG_TO_KJ_KG = 4.184
_KCAL_HR_M_C_TO_W_M_K = 1.163
_SUM_MIN = 90.0
_SUM_MAX = 110.0


@dataclass
class ProiiOutImportResult:
    banner_version: str
    convergence_status: ConvergenceStatus
    streams: list[ParsedStream] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    unreliable_streams: list[str] = field(default_factory=list)
    column_summary: dict[str, Any] | None = None


def _float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _fraction(value: object) -> float | None:
    v = _float(value)
    if v is None:
        return None
    if 0.0 <= v <= 1.0:
        return v
    if 1.0 < v <= 100.0:
        return v / 100.0
    return None


def _build_entries(raw: dict[str, Any], basis: str) -> tuple[list[dict[str, Any]], bool]:
    """原始百分比 dict → 组分条目 + 是否结构性非法（负值）。"""
    entries: list[dict[str, Any]] = []
    total = 0.0
    for name, raw_val in raw.items():
        val = _float(raw_val)
        if val is None:
            continue
        if val < 0:
            return [], True
        if val == 0:
            continue
        total += val
        canonical, cas = resolve_component_name(str(name))
        if cas is not None:
            kind = "KNOWN"
        elif is_pseudo_component_name(str(name)):
            kind = "PSEUDO"
        else:
            kind = "UNRESOLVED"
        entries.append(
            {
                "name": str(name).strip(),
                "canonical_name": canonical,
                "cas": cas,
                "kind": kind,
                "composition_key": composition_key_for(kind, cas, str(name)),
                "percent": val,
                "mole_percent": val if basis == "MOL" else None,
                "weight_percent": val if basis == "W" else None,
            }
        )
    if not entries or not (_SUM_MIN <= total <= _SUM_MAX):
        return [], True
    return entries, False


def _normalize_percent_map(values: list[tuple[str, float]]) -> dict[str, float]:
    total = sum(v for _, v in values)
    return {k: v / total for k, v in values}


def _resolve_composition(
    mol_raw: dict[str, Any], wt_raw: dict[str, Any]
) -> tuple[
    dict[str, float] | None,
    list[dict[str, Any]] | None,
    bool,
    list[str],
]:
    """返回 (mole_fraction, pseudo_entries, had_invalid_data, unresolved_names)。"""
    had_invalid = False
    for basis, raw in (("MOL", mol_raw), ("W", wt_raw)):
        if not raw:
            continue
        entries, bad_structure = _build_entries(raw, basis)
        if bad_structure:
            had_invalid = True
            continue
        unresolved = [e for e in entries if e["kind"] != "KNOWN"]
        if unresolved:
            sum_p = sum(e["percent"] for e in entries)
            pseudo = [
                {
                    "name": e["name"],
                    "canonical_name": e["canonical_name"],
                    "cas": e["cas"],
                    "kind": e["kind"],
                    "composition_key": e["composition_key"],
                    "mole_percent": e["mole_percent"],
                    "weight_percent": e["weight_percent"],
                    "mole_fraction": (
                        e["percent"] / sum_p if basis == "MOL" and sum_p > 0 else None
                    ),
                    "weight_fraction": (
                        e["percent"] / sum_p if basis == "W" and sum_p > 0 else None
                    ),
                }
                for e in entries
            ]
            unresolved_names = [e["name"] for e in unresolved]
            if basis == "MOL":
                # 摩尔百分比可直接归一：虚拟/未识别组分用合成键进入 composition_json
                return (
                    _normalize_percent_map(
                        [(e["composition_key"], e["percent"]) for e in entries]
                    ),
                    pseudo,
                    had_invalid,
                    unresolved_names,
                )
            # 重量百分比且含虚拟/未识别组分：无法无 MW 换算，composition 置空
            return None, pseudo, had_invalid, unresolved_names
        if basis == "MOL":
            return (
                _normalize_percent_map(
                    [(e["cas"], e["percent"]) for e in entries]
                ),
                None,
                had_invalid,
                [],
            )
        # WT% → mole fraction
        mass = {e["cas"]: e["percent"] / 100.0 for e in entries}
        mw = {cas: mw_by_cas(cas) for cas in mass}
        if any(v is None for v in mw.values()):
            had_invalid = True
            continue
        try:
            mole = normalize_composition_mass_to_mole(
                mass, {cas: float(v) for cas, v in mw.items() if v is not None}
            )
            return mole, None, had_invalid, []
        except CompositionMassToMoleError:
            had_invalid = True
    return None, None, had_invalid, []


def _map_properties(stream: dict[str, Any], phase: str | None) -> dict[str, Any]:
    props: dict[str, Any] = {}
    is_vapor = (phase or "").upper() == "VAPOR"
    enthalpy = _float(stream.get("enthalpy_kcal_kg"))
    if enthalpy is not None:
        props["enthalpy"] = enthalpy * _KCAL_KG_TO_KJ_KG
    # 总焓流率 M*KCAL/HR → MW / kW（1 M*kcal/hr = 1.16222 kW）
    energy_mkcalph = _float(stream.get("enthalpy_mkcalph"))
    if energy_mkcalph is not None:
        energy_mw = energy_mkcalph * 1.16222222 / 1000.0
        props["energy_flow_mw"] = energy_mw
        props["enthalpy_flow_kw"] = energy_mw * 1000.0
    cp = _float(stream.get("cp"))
    if cp is not None:
        field_name = "vapor_cp" if is_vapor else "liquid_specific_heat"
        props[field_name] = cp * _KCAL_KG_TO_KJ_KG
    density = _float(stream.get("density_kgm3"))
    if density is None:
        density = _float(stream.get("density_kg_k*m3"))
    if density is not None:
        props["vapor_density" if is_vapor else "liquid_density"] = density
        molecular_weight = _float(stream.get("molecular_weight"))
        if molecular_weight is not None and molecular_weight > 0:
            props["molar_density"] = density / molecular_weight
    std_density = _float(stream.get("std_liq_density_kgm3"))
    if std_density is not None:
        props["liquid_std_density"] = std_density
    std_rate = _float(stream.get("std_liq_rate_m3ph"))
    if std_rate is not None:
        props["volumetric_flow"] = std_rate
    specific_gravity = _float(stream.get("specific_gravity"))
    if specific_gravity is not None:
        props["specific_gravity"] = specific_gravity
    api = _float(stream.get("api_gravity"))
    if api is not None:
        props["api_gravity"] = api
    watson = _float(stream.get("watson"))
    if watson is not None:
        props["watson_k"] = watson
    surface_tension = _float(stream.get("surface_tension_dyne_cm"))
    if surface_tension is not None:
        props["liquid_surface_tension"] = surface_tension * 0.001
    thermal = _float(stream.get("thermal_cond_kcal_hr-m-c"))
    if thermal is not None:
        field_name = "vapor_thermal_cond" if is_vapor else "liquid_thermal_conductivity"
        props[field_name] = thermal * _KCAL_HR_M_C_TO_W_M_K
    viscosity = _float(stream.get("viscosity_cp"))
    if viscosity is not None:
        field_name = "vapor_viscosity" if is_vapor else "liquid_viscosity_dynamic"
        props[field_name] = viscosity * 0.001
    return props


def parse_proii_out_for_import(out_path: Path | str) -> ProiiOutImportResult:
    """解析 ``.out`` 单文件 → 导入用结果。"""
    sections = parse_proii_out_sections(out_path)
    warnings: list[str] = list(sections.get("warnings") or [])
    convergence = sections.get("convergence_status")
    if not isinstance(convergence, ConvergenceStatus):
        convergence = ConvergenceStatus.UNKNOWN
    banner = str(sections.get("banner") or "unknown").strip() or "unknown"
    unreliable = [str(x) for x in (sections.get("unreliable") or [])]

    streams_out: list[ParsedStream] = []
    missing_comp: list[str] = []
    invalid_comp: list[str] = []
    pseudo_tags: list[str] = []
    blocked_pseudo_tags: list[str] = []
    included_unresolved_names: list[str] = []
    blocked_unresolved_names: list[str] = []
    skipped_rows = 0
    zero_flow_set = {str(x) for x in (sections.get("zero_flow") or [])}

    for raw_stream in sections.get("streams") or []:
        if not isinstance(raw_stream, dict):
            continue
        tag = str(
            raw_stream.get("stream_id") or raw_stream.get("name") or ""
        ).strip()
        if not tag:
            continue
        raw_phase = raw_stream.get("phase")
        phase = str(raw_phase).strip().upper() if raw_phase else None
        is_mixed = phase in {"M", "MIXED"}
        if is_mixed:
            phase = None

        mass_flow = _float(raw_stream.get("total_rate_kgph"))
        molar_flow = _float(raw_stream.get("total_rate_kgmolph"))
        is_zero_flow = tag in zero_flow_set
        # 仅 .out 时 STREAM SUMMARY 里混有 FRACTION / RATES / 虚线等非物流行；
        # 两侧流量都缺失且非 zero_flow 标记 ⇒ 跳过（补录无意义，避免 SIM-V05 噪声）。
        if (
            (mass_flow is None or mass_flow <= 0)
            and (molar_flow is None or molar_flow <= 0)
            and not is_zero_flow
        ):
            skipped_rows += 1
            continue
        composition, pseudo, had_invalid, unresolved = _resolve_composition(
            raw_stream.get("mol_percent") or {},
            raw_stream.get("weight_percent") or {},
        )
        if pseudo:
            pseudo_tags.append(tag)
            if composition is not None:
                included_unresolved_names.extend(unresolved)
            else:
                blocked_pseudo_tags.append(tag)
                blocked_unresolved_names.extend(unresolved)
        elif composition is None:
            missing_comp.append(tag)
            if had_invalid:
                invalid_comp.append(tag)

        temp_c = _float(raw_stream.get("temperature_c"))
        press = _float(raw_stream.get("pressure_kgcm2"))
        vapor_frac = _fraction(raw_stream.get("mole_frac_vapor"))
        if vapor_frac is None:
            vapor_frac = _fraction(raw_stream.get("weight_frac_vapor"))
        streams_out.append(
            ParsedStream(
                tag=tag,
                cas=None,
                temperature_k=temp_c + _C_TO_K if temp_c is not None else None,
                pressure_pa=press * _PA_PER_KGCM2 if press is not None else None,
                phase=phase,
                vapor_fraction=vapor_frac,
                mass_flow_kg_h=mass_flow,
                molar_flow_kmol_h=molar_flow,
                molecular_weight=_float(raw_stream.get("molecular_weight")),
                composition=composition,
                properties=_map_properties(raw_stream, phase),
                pseudo_components=pseudo,
                is_mixed_phase=is_mixed,
                zero_flow=is_zero_flow,
            )
        )

    if skipped_rows:
        warnings.append(
            f"已跳过 {skipped_rows} 行无有效流量数据的 .out 汇总行（非物流或未求解行）"
        )
    if invalid_comp:
        preview = "、".join(invalid_comp[:8])
        suffix = " 等" if len(invalid_comp) > 8 else ""
        warnings.append(
            f"{len(invalid_comp)} 条物流 .out 组成数据不合法（负值/和不在 90–110%/"
            f"无法换算）已忽略: {preview}{suffix}"
        )
    if pseudo_tags:
        included_total = len(pseudo_tags) - len(blocked_pseudo_tags)
        if included_total:
            unique = list(dict.fromkeys(included_unresolved_names))
            preview = "、".join(unique[:8])
            suffix = " 等" if len(unique) > 8 else ""
            warnings.append(
                f"{included_total} 条物流含虚拟/未识别组分（{preview}{suffix}）"
                " ⇒ 已按合成键纳入 composition_json（PSEUDO:/UNRESOLVED:），"
                "组分元数据保存在 pseudo_components_json"
            )
        if blocked_pseudo_tags:
            unique_blocked = list(dict.fromkeys(blocked_unresolved_names))
            preview = "、".join(unique_blocked[:8])
            suffix = " 等" if len(unique_blocked) > 8 else ""
            warnings.append(
                f"{len(blocked_pseudo_tags)} 条物流仅提供重量百分比且含虚拟/未识别组分"
                f"（{preview}{suffix}） ⇒ 无法换算为摩尔分率，composition_json 为空，"
                "全部组分已保存到 pseudo_components_json"
            )
    if missing_comp:
        # 扣除已因 invalid 单独告警的流
        clean_missing = [t for t in missing_comp if t not in set(invalid_comp)]
        if clean_missing:
            preview = "、".join(clean_missing[:8])
            suffix = " 等" if len(clean_missing) > 8 else ""
            warnings.append(
                f"{len(clean_missing)} 条物流缺少有效组成（{preview}{suffix}）"
                " ⇒ composition_json 为空，可手工补录"
            )

    column_summary = sections.get("column_summary")
    if isinstance(column_summary, dict) and not column_summary.get("tower_uid"):
        column_summary = None

    return ProiiOutImportResult(
        banner_version=banner,
        convergence_status=convergence,
        streams=streams_out,
        warnings=warnings,
        unreliable_streams=unreliable,
        column_summary=column_summary,
    )


__all__ = ["ProiiOutImportResult", "parse_proii_out_for_import"]
