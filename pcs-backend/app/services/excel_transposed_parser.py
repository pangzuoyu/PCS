"""SIM Excel 单工作表转置格式解析器（样品 ``stream test.xlsx`` 口径）。

布局（参照 ``sample/stream test.xlsx``）：

- 单个工作表（样例名 ``streams``，大小写不敏感）
- 第 1 行：A = ``Stream Name``，B = 单位列标题（可空），C 列起每列一条物流
- 前几行含：名称 / 来源 / ``Phase`` 行（相态值 LIQUID/VAPOR/MIXED/…）
- 性质行：A 列性质名、B 列单位、C 列起每列一条物流的数值
- 组成块：``COMPONENT MOL%`` 与 ``COMPONENT WT %``（百分数），``Total`` 结束
- 底部或任意位置可有 ``template_version`` 等元信息行（A=key，B=value）

映射原则（用户裁决「映射已有字段，其余告警」）：
- 能映射到 ``StreamBase`` 已有字段的性质按单位换算为 SI 后写入
  ``ParsedStream.properties``；
- 未映射且填了非零值的性质行 → 聚合告警；
- 真实组分（别名/CAS 可解析）→ ``composition_json = {CAS: 摩尔分率}``；
- 含石油虚拟组分（NBP 馏程、C5+ 等）或未识别组分 → 摩尔百分比按合成键
  ``PSEUDO:<name>`` / ``UNRESOLVED:<name>`` 纳入 ``composition_json``，
  全部组分元数据保留到 ``pseudo_components_json`` 并告警；仅重量百分比
  且含此类组分时无法无 MW 换算 ⇒ ``composition_json`` 置空并告警；
- ``MIXED`` 相：置 ``phase=None`` + ``is_mixed_phase=True``（与 PRO/II 一致，
  避免缺两相组成触发 SIM-V01 BLOCK）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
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
from app.services.phase_vocab import normalize_phase
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA
from app.services.property_completion import ParsedStream

_C_TO_K = 273.15
_PA_PER_PSI = 6894.757293168
_KGCM2_TO_PA = 98066.5


@dataclass(frozen=True)
class PropertyRow:
    label: str
    unit: str
    target: str | None  # None = 未映射（有非零值则告警）


#: 与样品一致的性质行顺序；也是下发模板的行定义（单一真相源）。
PROPERTY_ROWS: tuple[PropertyRow, ...] = (
    PropertyRow("Total Molar Flow", "kmol/hr", "molar_flow"),
    PropertyRow("Total Mass Flow", "kg/hr", "mass_flow"),
    PropertyRow("Total Volume Flow", "m³/hr", "actual_vol_flow"),
    PropertyRow("Pressure（g）", "MPa(g)", "pressure_gauge"),
    PropertyRow("Temperature", "C", "temperature"),
    PropertyRow("Pressure", "bar", "pressure_abs"),
    PropertyRow("Vapor Frac", "", "vapor_fraction"),
    PropertyRow("Liquid Frac", "", "liquid_fraction"),
    PropertyRow("Solid Frac", "", None),
    PropertyRow("Enthalpy    kJ/kmol", "", None),
    PropertyRow("Enthalpy", "kJ/kg", "enthalpy"),
    PropertyRow("ENERGY", "MW", "energy_flow_mw"),
    PropertyRow("Enthalpy(kW)", "kW", "enthalpy_flow_kw"),
    PropertyRow("Entropy     kJ/kmol-K", "", None),
    PropertyRow("SPECIFIC HEAT", "kJ/(kg-°C)", "specific_heat"),
    PropertyRow("Molar Density", "kmol/m³", "molar_density"),
    PropertyRow("Mass Density", "kg/m³", "phase_density"),
    PropertyRow("CRITICAL TEMP.", "°C", "critical_temp"),
    PropertyRow("CRITICAL PRESS.", "MPa(g)", "critical_press"),
    PropertyRow("Average MW", "", "molecular_weight"),
    PropertyRow("LIQ. FLOW @ P&T", "m³/h", "liquid_actual_m3hr"),
    PropertyRow("LIQ. FLOW @ 15.6°C", "m³/h", "volumetric_flow"),
    PropertyRow("LIQUID DENSITY", "kg/m³", "liquid_density"),
    PropertyRow("LIQ. DENISTY @ 15.6°C", "kg/m³", "liquid_std_density"),
    PropertyRow("Liquid Mass Rate", "KG/HR", "liquid_mass_rate"),
    PropertyRow("API LIQUID GRAVITY", "", "api_gravity"),
    PropertyRow("LIQ. VISC @ P&T", "cP", "liquid_viscosity_dynamic"),
    PropertyRow("SURFACE TENSION", "dyne/cm", "liquid_surface_tension"),
    PropertyRow("LIQ. THERM. COND.", "W/(m.K)", "liquid_thermal_conductivity"),
    PropertyRow("VAPOR PRESSURE", "MPa(a)", "tvp"),
    PropertyRow("VAP. FLOW @ 0°C", "Nm³/hr", "vapor_normal_m3hr"),
    PropertyRow("VAP. DENSITY @ 0°C", "kg/m³", "vapor_density"),
    PropertyRow("VAP. VISC @ P&T", "cP", "vapor_viscosity"),
    PropertyRow("VAP. THERM COND", "W/(m.K)", "vapor_thermal_cond"),
    PropertyRow("VAPOR MW", "g/mol", "vapor_mw"),
    PropertyRow("Description", "", "description"),
)

_PHASE_TOKENS = frozenset(
    {"LIQUID", "VAPOR", "MIXED", "SOLID", "L", "V", "M", "S", "液相", "气相", "固相"}
)


def norm_label(value: object) -> str:
    """性质行标签归一：全角括号→半角、压缩空白、小写。"""
    s = str(value or "").replace("\ufeff", "")
    s = s.replace("（", "(").replace("）", ")")
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


_LABEL_ALIASES: dict[str, str] = {
    "pressure (g)": norm_label("Pressure（g）"),
    "liq. density @ 15.6°c": norm_label("LIQ. DENISTY @ 15.6°C"),
    "liq. denisty @ 15.6°c": norm_label("LIQ. DENISTY @ 15.6°C"),
    "liquid mass rate": norm_label("Liquid Mass Rate"),
}
_ROWS_BY_KEY: dict[str, PropertyRow] = {
    norm_label(r.label): r for r in PROPERTY_ROWS
}


def _canonical_label_key(label: object) -> str:
    key = norm_label(label)
    return _LABEL_ALIASES.get(key, key)


@dataclass
class TransposedParseOutcome:
    streams: list[ParsedStream] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def is_transposed_rows(rows: list[tuple[Any, ...]]) -> bool:
    """判断工作表行是否为本解析器支持的转置单表格式。"""
    if not rows:
        return False
    first = rows[0]
    if norm_label(first[0] if len(first) > 0 else None) != "stream name":
        return False
    second = norm_label(first[1] if len(first) > 1 else None)
    if second in {
        "stream no",
        "temp (°c)",
        "temperature (°c)",
        "pressure (kpa)",
        "pressure (kpag)",
        "phase",
    }:
        return False
    if len(first) <= 2 or all(v in (None, "") for v in first[2:]):
        return False
    labels = {
        _canonical_label_key(r[0])
        for r in rows[:100]
        if r and r[0] not in (None, "")
    }
    markers = {
        norm_label("Temperature"),
        norm_label("Pressure"),
        "pressure(g)",
        norm_label("Phase"),
        norm_label("Total Molar Flow"),
        norm_label("Total Mass Flow"),
    }
    return bool(labels & markers)


def _to_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _pressure_factor(unit: str) -> tuple[float, bool] | None:
    """单位 → (Pa 因子, 是否表压)；无法识别返回 None。"""
    u = str(unit or "").strip().lower().replace(" ", "")
    if not u:
        return None
    gauge = any(
        marker in u
        for marker in ("(g)", "(kg)", "gauge", "kpag", "mpag", "barg", "psig")
    )
    if "kgf/cm" in u or "kg/cm" in u:
        factor = _KGCM2_TO_PA
    elif u.startswith("mpa"):
        factor = 1.0e6
    elif u.startswith("kpa"):
        factor = 1.0e3
    elif u.startswith("bar"):
        factor = 1.0e5
    elif u.startswith("psi"):
        factor = _PA_PER_PSI
    elif u.startswith("atm"):
        factor = 101325.0
    elif u.startswith("pa"):
        factor = 1.0
    else:
        return None
    return factor, gauge


def _to_pa(value: float, unit: str, atmosphere_pa: float) -> float | None:
    parsed = _pressure_factor(unit)
    if parsed is None:
        return None
    factor, gauge = parsed
    pa = value * factor
    return pa + atmosphere_pa if gauge else pa


def _to_kelvin(value: float, unit: str) -> float | None:
    u = str(unit or "").strip().lower()
    if not u or u in {"c", "°c", "degc", "deg_c"}:
        return value + _C_TO_K
    if u in {"k", "kelvin"}:
        return value
    if u in {"f", "°f", "degf"}:
        return (value - 32.0) * 5.0 / 9.0 + _C_TO_K
    return None


def _fraction(value: float) -> float | None:
    if 0.0 <= value <= 1.0:
        return value
    if 1.0 < value <= 100.0:
        return value / 100.0
    return None


def _convert_scalar(
    target: str,
    value: float,
    unit: str,
    *,
    atmosphere_pa: float,
    phase: str | None,
) -> tuple[str, float] | None:
    """非压力/温度类标量 → (目标字段, 换算值)。"""
    u = str(unit or "").strip().lower().replace(" ", "")
    is_vapor = (phase or "").upper() == "VAPOR"
    if target in {"molar_flow", "mass_flow", "actual_vol_flow", "liquid_actual_m3hr",
                  "volumetric_flow", "liquid_mass_rate", "vapor_normal_m3hr",
                  "api_gravity", "molecular_weight", "vapor_mw", "description"}:
        if target == "description":
            return None
        return target, value
    if target in {"vapor_fraction", "liquid_fraction"}:
        frac = _fraction(value)
        return (target, frac) if frac is not None else None
    if target == "enthalpy":
        if "kcal" in u:
            return "enthalpy", value * 4.1868
        if u in {"kj/kg", "kj/kg-k", "kj/kg.k", "kj/(kg.k)", "kj/(kg-°c)"}:
            return "enthalpy", value
        return "enthalpy", value
    if target == "energy_flow_mw":
        if u in {"kw"}:
            return target, value / 1000.0
        if u in {"w"}:
            return target, value / 1.0e6
        return target, value  # MW
    if target == "enthalpy_flow_kw":
        if u in {"mw"}:
            return target, value * 1000.0
        if u in {"w"}:
            return target, value / 1000.0
        if "m*kcal" in u or "mkcal" in u:
            return target, value * 1.16222222
        if "kcal" in u:
            return target, value * 0.001163
        return target, value  # kW
    if target == "molar_density":
        if "lbmol/ft" in u:
            return target, value * 16.018463
        return target, value  # kmol/m³（mol/L 等价）
    if target == "specific_heat":
        factor = 4.1868 if "kcal" in u else (4.1868 if "btu" in u else 1.0)
        field = "vapor_cp" if is_vapor else "liquid_specific_heat"
        return field, value * factor
    if target in {"phase_density", "vapor_density", "liquid_density", "liquid_std_density"}:
        factor = 1.0
        if "g/cc" in u or "g/cm" in u or "kg/l" in u:
            factor = 1000.0
        if "lb/ft" in u:
            factor = 16.018463
        if target == "phase_density":
            field = "vapor_density" if is_vapor else "liquid_density"
        elif target == "vapor_density":
            field = "vapor_density"
        elif target == "liquid_std_density":
            field = "liquid_std_density"
        else:
            field = "liquid_density"
        return field, value * factor
    if target in {"liquid_viscosity_dynamic", "vapor_viscosity"}:
        factor = 0.001 if u in {"cp", "mpa.s", "mpa·s"} else 1.0
        return target, value * factor
    if target == "liquid_surface_tension":
        factor = 0.001 if "dyne" in u else 1.0
        return target, value * factor
    if target in {"liquid_thermal_conductivity", "vapor_thermal_cond"}:
        factor = 1.163 if "kcal" in u else 1.0
        return target, value * factor
    if target == "tvp":
        pa = _to_pa(value, unit or "MPa(a)", atmosphere_pa)
        return ("tvp", pa / _PA_PER_PSI) if pa is not None else None
    if target == "watson_k":
        return "watson_k", value
    if target == "specific_gravity":
        return "specific_gravity", value
    if target == "critical_press":
        pa = _to_pa(value, unit or "MPa(g)", atmosphere_pa)
        return ("critical_press", pa) if pa is not None else None
    return None


def _extract_phase_values(
    rows: list[tuple[Any, ...]], tags: list[str]
) -> list[str | None]:
    n = len(tags)
    # 显式 Phase 标签行优先
    for row in rows[:12]:
        if row and norm_label(row[0]) in {"phase", "相态"}:
            return [
                str(row[2 + j]).strip() if 2 + j < len(row) and row[2 + j] not in (None, "")
                else None
                for j in range(n)
            ]
    # 否则寻找第一个「非空值均为相态词」的前置行（样品第 4 行 A 列为空）
    for row in rows[1:12]:
        vals = [
            str(row[2 + j]).strip() if 2 + j < len(row) and row[2 + j] not in (None, "")
            else None
            for j in range(n)
        ]
        nonempty = [v for v in vals if v]
        if nonempty and all(v.upper() in _PHASE_TOKENS or v in _PHASE_TOKENS for v in nonempty):
            return vals
    return [None] * n


def _compose_component_entries(
    mol_map: dict[str, float], wt_map: dict[str, float]
) -> list[dict[str, Any]]:
    names: list[str] = []
    for name in list(mol_map) + list(wt_map):
        if name not in names:
            names.append(name)
    sum_mol = sum(v for v in mol_map.values() if v and v > 0)
    sum_wt = sum(v for v in wt_map.values() if v and v > 0)
    entries: list[dict[str, Any]] = []
    for name in names:
        mval = mol_map.get(name)
        wval = wt_map.get(name)
        if (mval is None or mval <= 0) and (wval is None or wval <= 0):
            continue
        canonical, cas = resolve_component_name(name)
        if cas is not None:
            kind = "KNOWN"
        elif is_pseudo_component_name(name):
            kind = "PSEUDO"
        else:
            kind = "UNRESOLVED"
        entries.append(
            {
                "name": name.strip(),
                "canonical_name": canonical,
                "cas": cas,
                "kind": kind,
                "composition_key": composition_key_for(kind, cas, name),
                "mole_percent": mval if mval is not None else None,
                "weight_percent": wval if wval is not None else None,
                "mole_fraction": (
                    mval / sum_mol if mval is not None and sum_mol > 0 else None
                ),
                "weight_fraction": (
                    wval / sum_wt if wval is not None and sum_wt > 0 else None
                ),
            }
        )
    return entries


def _composition_from_entries(
    entries: list[dict[str, Any]],
) -> tuple[dict[str, float] | None, list[dict[str, Any]] | None, list[str]]:
    """返回 (composition CAS 分率, pseudo_components, unresolved 名称)。"""
    if not entries:
        return None, None, []
    unresolved = [e for e in entries if e["kind"] != "KNOWN"]
    if unresolved:
        unresolved_names = [e["name"] for e in unresolved]
        mol_pairs = [
            (e["composition_key"], e["mole_percent"])
            for e in entries
            if e.get("mole_percent") is not None and e["mole_percent"] > 0
        ]
        if mol_pairs:
            total = sum(v for _, v in mol_pairs)
            if total > 0:
                return (
                    {key: v / total for key, v in mol_pairs},
                    entries,
                    unresolved_names,
                )
        # 仅重量百分比且含虚拟/未识别组分：缺 MW 无法换算 ⇒ composition 置空
        return None, entries, unresolved_names

    mol_pairs = [
        (e["cas"], e["mole_percent"])
        for e in entries
        if e.get("mole_percent") is not None and e["mole_percent"] > 0
    ]
    if mol_pairs:
        total = sum(v for _, v in mol_pairs)
        if total > 0:
            return {cas: v / total for cas, v in mol_pairs}, None, []

    wt_pairs = [
        (e["cas"], e["weight_percent"])
        for e in entries
        if e.get("weight_percent") is not None and e["weight_percent"] > 0
    ]
    if not wt_pairs:
        return None, None, []
    mass = {cas: v / 100.0 for cas, v in wt_pairs}
    mw = {cas: mw_by_cas(cas) for cas in mass}
    if any(v is None for v in mw.values()):
        return None, entries, [e["name"] for e in entries]
    try:
        mole = normalize_composition_mass_to_mole(
            mass, {cas: float(v) for cas, v in mw.items() if v is not None}
        )
    except CompositionMassToMoleError:
        return None, entries, [e["name"] for e in entries]
    return mole, None, []


def parse_transposed_rows(
    rows: list[tuple[Any, ...]],
    *,
    atmosphere_pa: float = STANDARD_ATMOSPHERE_PA,
    template_version: str | None = None,
) -> TransposedParseOutcome:
    """解析转置单表行。"""
    outcome = TransposedParseOutcome()
    if not rows:
        return outcome
    first = rows[0]
    tags: list[str] = []
    for idx in range(2, len(first)):
        val = first[idx] if idx < len(first) else None
        if val in (None, ""):
            tags.append("")
            continue
        tags.append(str(val).strip())
    # 去掉空白列标签：保留列索引与 tags 同长，空标签的列直接忽略
    n = len(tags)
    if not any(tags):
        outcome.errors.append("转置表表头无物流列（C 列起应每列一条物流）")
        return outcome
    seen: set[str] = set()
    for tag in tags:
        if not tag:
            continue
        if tag in seen:
            outcome.errors.append(f"物流名重复: '{tag}'（后者忽略）")
        seen.add(tag)

    phase_raw = _extract_phase_values(rows, tags)
    attrs: list[dict[str, Any]] = [{} for _ in range(n)]
    prop_phase: list[dict[str, Any]] = [{} for _ in range(n)]
    comp_mol: list[dict[str, float]] = [{} for _ in range(n)]
    comp_wt: list[dict[str, float]] = [{} for _ in range(n)]
    descriptions: list[str | None] = [None] * n
    unsupported_labels: list[str] = []
    unknown_labels: list[str] = []
    comp_mode: str | None = None

    def _add_unique(bucket: list[str], label: str) -> None:
        if label not in bucket:
            bucket.append(label)

    for row in rows[1:]:
        raw_label = row[0] if len(row) > 0 else None
        label_key = _canonical_label_key(raw_label)
        raw_label_norm = norm_label(raw_label)
        if raw_label_norm in {"template_version", "pressure_unit", "phase_vocabulary",
                              "phase_vocabulary_note"}:
            comp_mode = None
            continue
        if raw_label_norm == "total":
            comp_mode = None
            continue
        if "component" in raw_label_norm and "%" in raw_label_norm:
            comp_mode = "MOL" if "mol" in raw_label_norm else "WT"
            continue

        if comp_mode is not None:
            if not raw_label_norm:
                continue
            name = str(raw_label or "").strip()
            name = re.sub(r"\s*MOL%\s*$", "", name, flags=re.IGNORECASE)
            name = re.sub(r"\s*WT\s*%\s*$", "", name, flags=re.IGNORECASE)
            name = re.sub(r"\s*WT%\s*$", "", name, flags=re.IGNORECASE)
            name = name.strip()
            if not name:
                continue
            for j in range(n):
                if not tags[j]:
                    continue
                val = _to_float(row[2 + j] if 2 + j < len(row) else None)
                if val is None or val == 0:
                    continue
                if val < 0:
                    outcome.warnings.append(
                        f"组分 '{name}' 在物流 '{tags[j]}' 的百分比为负（{val}），已忽略"
                    )
                    continue
                if comp_mode == "MOL":
                    comp_mol[j][name] = val
                else:
                    comp_wt[j][name] = val
            continue

        if raw_label_norm == "description":
            for j in range(n):
                val = row[2 + j] if 2 + j < len(row) else None
                if val not in (None, ""):
                    descriptions[j] = str(val).strip()
            continue

        spec = _ROWS_BY_KEY.get(label_key)
        unit_cell = row[1] if len(row) > 1 else None
        unit = str(unit_cell).strip() if unit_cell not in (None, "") else (
            spec.unit if spec is not None else ""
        )
        if spec is None:
            if raw_label_norm and any(
                _to_float(row[2 + j] if 2 + j < len(row) else None) not in (None, 0.0)
                for j in range(n)
            ):
                _add_unique(unknown_labels, str(raw_label or "").strip())
            continue
        target = spec.target
        for j in range(n):
            if not tags[j]:
                continue
            num = _to_float(row[2 + j] if 2 + j < len(row) else None)
            if num is None:
                continue
            if target is None:
                if num != 0:
                    _add_unique(unsupported_labels, spec.label.strip())
                continue
            if target == "temperature":
                k = _to_kelvin(num, unit)
                if k is not None:
                    attrs[j]["temperature_k"] = k
                else:
                    outcome.warnings.append(
                        f"物流 '{tags[j]}' 温度单位无法识别: {unit!r}"
                    )
            elif target in {"pressure_gauge", "pressure_abs"}:
                if target == "pressure_abs" and "pressure_pa" in attrs[j]:
                    continue
                pa = _to_pa(num, unit, atmosphere_pa)
                if pa is not None:
                    attrs[j]["pressure_pa"] = pa
                else:
                    outcome.warnings.append(
                        f"物流 '{tags[j]}' 压力单位无法识别: {unit!r}"
                    )
            elif target == "critical_temp":
                k = _to_kelvin(num, unit)
                if k is not None:
                    prop_phase[j]["critical_temp"] = k
            elif target == "molecular_weight":
                attrs[j]["molecular_weight"] = num
            else:
                is_vapor = (phase_raw[j] or "").upper() == "VAPOR"
                converted = _convert_scalar(
                    target,
                    num,
                    unit,
                    atmosphere_pa=atmosphere_pa,
                    phase="VAPOR" if is_vapor else phase_raw[j],
                )
                if converted is None:
                    continue
                field_name, value = converted
                if field_name in {"vapor_fraction", "liquid_fraction"}:
                    if field_name == "vapor_fraction":
                        attrs[j]["vapor_fraction"] = value
                    else:
                        prop_phase[j]["liquid_fraction"] = value
                elif field_name in {"molar_flow", "mass_flow"}:
                    attrs[j][
                        "molar_flow_kmol_h" if field_name == "molar_flow" else "mass_flow_kg_h"
                    ] = value
                else:
                    prop_phase[j][field_name] = value

    unresolved_names: list[str] = []
    blocked_unresolved_names: list[str] = []
    included_pseudo_tags: list[str] = []
    blocked_pseudo_tags: list[str] = []
    streams: list[ParsedStream] = []
    for j, tag in enumerate(tags):
        if not tag or tag in {s.tag for s in streams}:
            continue
        entries = _compose_component_entries(comp_mol[j], comp_wt[j])
        composition, pseudo_components, unresolved = _composition_from_entries(entries)
        if pseudo_components:
            if composition is not None:
                included_pseudo_tags.append(tag)
                unresolved_names.extend(unresolved)
            else:
                blocked_pseudo_tags.append(tag)
                blocked_unresolved_names.extend(unresolved)
        raw_phase = phase_raw[j]
        is_mixed = bool(raw_phase and raw_phase.strip().upper() in {"M", "MIXED"})
        if is_mixed:
            phase: str | None = None
        elif raw_phase:
            phase = normalize_phase(raw_phase) or raw_phase.strip().upper()
        else:
            phase = None
        props = prop_phase[j]
        # 丢弃完全空白的模板列（只有列名、无任何数据）
        if (
            not attrs[j]
            and not props
            and not composition
            and not pseudo_components
            and descriptions[j] is None
            and phase is None
            and not is_mixed
        ):
            continue
        streams.append(
            ParsedStream(
                tag=tag,
                temperature_k=attrs[j].get("temperature_k"),
                pressure_pa=attrs[j].get("pressure_pa"),
                phase=phase,
                vapor_fraction=attrs[j].get("vapor_fraction"),
                mass_flow_kg_h=attrs[j].get("mass_flow_kg_h"),
                molar_flow_kmol_h=attrs[j].get("molar_flow_kmol_h"),
                molecular_weight=attrs[j].get("molecular_weight"),
                composition=composition,
                description=descriptions[j],
                properties=props,
                pseudo_components=pseudo_components,
                is_mixed_phase=is_mixed,
            )
        )

    if included_pseudo_tags:
        unique_names = list(dict.fromkeys(unresolved_names))
        preview = "、".join(unique_names[:8])
        suffix = " 等" if len(unique_names) > 8 else ""
        outcome.warnings.append(
            f"{len(included_pseudo_tags)} 条物流含虚拟/未识别组分（{preview}{suffix}）"
            " ⇒ 已按合成键纳入 composition_json（PSEUDO:/UNRESOLVED:），"
            "组分元数据保存在 pseudo_components_json"
        )
    if blocked_pseudo_tags:
        unique_blocked = list(dict.fromkeys(blocked_unresolved_names))
        preview = "、".join(unique_blocked[:8])
        suffix = " 等" if len(unique_blocked) > 8 else ""
        outcome.warnings.append(
            f"{len(blocked_pseudo_tags)} 条物流仅提供重量百分比且含虚拟/未识别组分"
            f"（{preview}{suffix}） ⇒ 无法换算为摩尔分率，composition_json 为空，"
            "全部组分已保存到 pseudo_components_json"
        )
    if unsupported_labels:
        outcome.warnings.append(
            "以下性质列未映射到已有字段（已忽略）: " + ", ".join(unsupported_labels)
        )
    if unknown_labels:
        outcome.warnings.append(
            "以下行含数值但非已知性质/切片（已忽略）: " + ", ".join(unknown_labels)
        )
    if not streams:
        outcome.warnings.append("未发现有效物流数据（仅有表头或空列）")
    outcome.streams = streams
    return outcome


__all__ = [
    "PROPERTY_ROWS",
    "PropertyRow",
    "TransposedParseOutcome",
    "is_transposed_rows",
    "norm_label",
    "parse_transposed_rows",
]
