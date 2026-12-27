"""火炬计算输入自动取值（BEDD / 物流 / 热值 / 安全数据）。

返回每个字段的建议值、来源路径与单位，前端展示来源并允许手工覆盖。
本服务不做任何计算结论，仅把项目已有数据映射到火炬计算输入。
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Stream
from app.services.common_service import CommonService
from app.services.exceptions import PcsError


class FlareAutoFillError(PcsError):
    code = "FLARE_AUTOFILL_ERROR"
    status = 422


def _num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f > -1e300 else None


def _composition_list(comp: Any) -> list[dict[str, Any]]:
    """把 composition_json 规范成 [{cas, mol_frac}]。"""
    out: list[dict[str, Any]] = []
    if isinstance(comp, dict):
        # 常见形态 1：{CAS: frac}；形态 2：{"components": [...]}
        if isinstance(comp.get("components"), list):
            return _composition_list(comp["components"])
        for cas, frac in comp.items():
            f = _num(frac)
            if isinstance(cas, str) and f is not None and f > 0:
                out.append({"cas": cas.strip(), "mol_frac": f})
    elif isinstance(comp, list):
        for item in comp:
            if not isinstance(item, dict):
                continue
            cas = str(item.get("cas") or "").strip()
            f = _num(item.get("mol_frac") or item.get("fraction"))
            if cas and f is not None and f > 0:
                out.append({"cas": cas, "mol_frac": f})
    return out


def _field(value: Any, source: str, path: str, label: str,
           unit: str | None = None) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, float) and value != value:  # NaN
        return None
    return {
        "value": value, "source": source, "source_path": path,
        "label": label, "unit": unit, "overridable": True,
    }


async def build_flare_auto_fill(
    db: AsyncSession,
    project_id: uuid.UUID,
    stream_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    project = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if project is None:
        raise FlareAutoFillError("项目不存在", code="FLARE_PROJECT_NOT_FOUND", status=404)

    bedd = project.bedd_json or {}
    fields: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []

    def put(key: str, value: Any, source: str, path: str,
            label: str, unit: str | None = None, overwrite: bool = False) -> None:
        if key in fields and not overwrite:
            return
        rec = _field(value, source, path, label, unit)
        if rec is not None:
            rec["key"] = key
            fields[key] = rec

    def bedd_val(group: str, key: str) -> Any:
        grp = bedd.get(group)
        if isinstance(grp, dict):
            return grp.get(key)
        return None

    # ---- BEDD 气象 / 火炬设计参数 ----
    put("air_temp_c", _num(bedd_val("meteorology", "temperature")),
        "BEDD", "meteorology.temperature", "环境空气温度", "°C")
    put("wind_speed_m_s", _num(bedd_val("meteorology", "wind")),
        "BEDD", "meteorology.wind", "设计风速", "m/s")
    put("wind_speed_kmh", _num(bedd_val("meteorology", "wind")) and
        _num(bedd_val("meteorology", "wind")) * 3.6,
        "BEDD", "meteorology.wind", "设计风速", "km/h")
    atm_p_kpa = _num(bedd_val("meteorology", "pressure"))
    put("atmospheric_pressure_kpa", atm_p_kpa,
        "BEDD", "meteorology.pressure", "环境气压", "kPa(abs)")
    solar_w = _num(bedd_val("meteorology", "solar_radiation"))
    put("solar_radiation_kw_m2", solar_w / 1000.0 if solar_w is not None else None,
        "BEDD", "meteorology.solar_radiation", "太阳辐射", "kW/m²")

    flare = bedd.get("flare") or {}
    if not isinstance(flare, dict):
        flare = {}

    def fval(key: str) -> float | None:
        return _num(flare.get(key))

    put("tip_pressure_kpa_abs",
        fval("tip_pressure") if fval("tip_pressure") is not None else fval("back_pressure"),
        "BEDD", "flare.tip_pressure" if fval("tip_pressure") is not None else "flare.back_pressure",
        "火炬头压力", "kPa(abs)")
    put("pressure_kpa_abs",
        fval("back_pressure") if fval("back_pressure") is not None else fval("tip_pressure"),
        "BEDD",
        "flare.back_pressure" if fval("back_pressure") is not None else "flare.tip_pressure",
        "总管入口压力", "kPa(abs)")
    put("allowable_radiation_kw_m2", fval("radiation"),
        "BEDD", "flare.radiation", "允许辐射", "kW/m²")
    put("allowable_radiation_property_line_kw_m2", fval("allowable_radiation_property_line"),
        "BEDD", "flare.allowable_radiation_property_line", "厂界允许辐射", "kW/m²")
    put("allowable_radiation_personnel_kw_m2", fval("allowable_radiation_personnel"),
        "BEDD", "flare.allowable_radiation_personnel", "人员允许辐射", "kW/m²")
    put("allowable_radiation_emergency_kw_m2", fval("allowable_radiation_emergency"),
        "BEDD", "flare.allowable_radiation_emergency", "紧急允许辐射", "kW/m²")
    put("hvn_mj_sm3", fval("net_heating_value"),
        "BEDD", "flare.net_heating_value", "净热值 HVn", "MJ/Sm³")
    put("lel_vol_pct", fval("lel"),
        "BEDD", "flare.lel", "爆炸下限 LEL", "%v/v")
    put("specific_heat_ratio", fval("specific_heat_ratio"),
        "BEDD", "flare.specific_heat_ratio", "比热比 k")
    put("fraction_radiated", fval("fraction_radiated"),
        "BEDD", "flare.fraction_radiated", "辐射分率 F")
    put("transmissivity", fval("transmissivity"),
        "BEDD", "flare.transmissivity", "大气透射率 τ")
    put("mach", fval("tip_mach"), "BEDD", "flare.tip_mach", "火炬头马赫数")
    put("flare_height_m", fval("flare_height"), "BEDD", "flare.flare_height", "火炬高度", "m")
    put("flare_tip_diameter_m", fval("flare_tip_diameter"),
        "BEDD", "flare.flare_tip_diameter", "火炬头直径", "m")
    put("flow_sm3_h", fval("flare_flow"), "BEDD", "flare.flare_flow", "最大泄放气量", "Sm³/h")
    if fval("flare_flow") is not None:
        put("std_gas_flow_sm3_d", fval("flare_flow") * 24.0,
            "BEDD", "flare.flare_flow", "最大泄放气量", "Sm³/d")
    put("mw_kg_kmol", fval("flare_mw"), "BEDD", "flare.flare_mw", "分子量", "kg/kmol")
    put("flowing_temp_c", fval("flare_temp"), "BEDD", "flare.flare_temp", "流动温度", "°C")
    put("pipe_inner_diameter_mm", fval("header_inner_diameter"),
        "BEDD", "flare.header_inner_diameter", "总管内径", "mm")
    put("pipe_roughness_mm", fval("pipe_roughness"),
        "BEDD", "flare.pipe_roughness", "管道粗糙度", "mm")
    put("pipe_length_m", fval("header_length"), "BEDD", "flare.header_length", "总管长度", "m")
    put("vessel_diameter_m", fval("vessel_diameter"),
        "BEDD", "flare.vessel_diameter", "KOD 直径", "m")
    put("vessel_length_m", fval("vessel_length"),
        "BEDD", "flare.vessel_length", "KOD 长度", "m")
    put("droplet_diameter_micron", fval("droplet_diameter"),
        "BEDD", "flare.droplet_diameter", "液滴直径", "micron")
    put("liquid_holdup_min", fval("liquid_holdup"),
        "BEDD", "flare.liquid_holdup", "液体停留时间", "min")
    put("slops_volume_m3", fval("slops_volume"),
        "BEDD", "flare.slops_volume", "污油体积", "m³")
    put("drag_coefficient", fval("drag_coefficient"),
        "BEDD", "flare.drag_coefficient", "液滴拖曳系数")

    # ---- 物流（可选）----
    stream_summary: dict[str, Any] | None = None
    if stream_id is not None:
        stream = (
            await db.execute(
                select(Stream).where(
                    Stream.stream_id == stream_id,
                    Stream.project_id == project_id,
                )
            )
        ).scalar_one_or_none()
        if stream is None:
            raise FlareAutoFillError(
                "物流不存在或不属于该项目",
                code="FLARE_STREAM_NOT_FOUND", status=404,
            )
        stream_summary = {
            "stream_id": str(stream.stream_id),
            "stream_name": stream.stream_name,
            "phase": stream.phase,
        }
        # 选定物流比 BEDD 默认值更具体 ⇒ 覆盖同名 BEDD 字段
        put("flowing_temp_c", _num(stream.temp),
            "STREAM", "temp", "流动温度", "°C", overwrite=True)
        head = _num(stream.mass_flow)
        put("mass_flow_kg_h", head, "STREAM", "mass_flow", "质量流量", "kg/h", overwrite=True)
        put("vapor_mass_flow_kgh", _num(stream.vapor_mass_rate),
            "STREAM", "vapor_mass_rate", "气相质量流量", "kg/h", overwrite=True)
        put("liquid_mass_flow_kgh", _num(stream.liquid_mass_rate),
            "STREAM", "liquid_mass_rate", "液相质量流量", "kg/h", overwrite=True)
        put("vapor_density_kg_m3", _num(stream.vapor_density),
            "STREAM", "vapor_density", "气相密度", "kg/m³", overwrite=True)
        put("liquid_density_kg_m3", _num(stream.liquid_density),
            "STREAM", "liquid_density", "液相密度", "kg/m³", overwrite=True)
        visc = _num(stream.vapor_viscosity)
        put("vapor_viscosity_cp", visc * 1000.0 if visc is not None else None,
            "STREAM", "vapor_viscosity", "气相粘度", "cP", overwrite=True)
        mw_s = _num(stream.vapor_mw) or _num(stream.molecular_weight)
        put("mw_kg_kmol", mw_s, "STREAM",
            "vapor_mw" if _num(stream.vapor_mw) is not None else "molecular_weight",
            "分子量", "kg/kmol", overwrite=True)
        flow_nm3h = _num(stream.vapor_normal_m3hr) or _num(stream.std_gas_flow)
        put("flow_sm3_h", flow_nm3h, "STREAM",
            "vapor_normal_m3hr" if _num(stream.vapor_normal_m3hr) is not None else "std_gas_flow",
            "标况气量", "Sm³/h", overwrite=True)
        if flow_nm3h is not None:
            put("std_gas_flow_sm3_d", flow_nm3h * 24.0,
                "STREAM", "vapor_normal_m3hr", "标况气量", "Sm³/d", overwrite=True)
        press = _num(stream.press)
        if press is not None:
            base_kpa = _num(stream.atmosphere_pa) / 1000.0 if _num(stream.atmosphere_pa) else (
                atm_p_kpa if atm_p_kpa is not None else 101.325
            )
            put("pressure_kpa_abs", press * 1000.0 + base_kpa,
                "STREAM", "press", "压力（绝压）", "kPa(abs)", overwrite=True)
            put("tip_pressure_kpa_abs", press * 1000.0 + base_kpa,
                "STREAM", "press", "压力（绝压）", "kPa(abs)", overwrite=True)
        comp = _composition_list(
            stream.vapor_composition_json or stream.composition_json
        )
        if comp:
            try:
                hv = CommonService.calculate_gas_heating_value(comp)
                put("hvn_mj_sm3", hv.lhv_mj_per_sm3,
                    "HEATING_VALUE", "stream.composition_json.lhv_mj_per_sm3",
                    "净热值 HVn", "MJ/Sm³", overwrite=True)
                put("lhv_btu_scf", hv.lhv_btu_per_scf,
                    "HEATING_VALUE", "stream.composition_json.lhv_btu_per_scf",
                    "净热值 LHV", "Btu/scf", overwrite=True)
                put("mw_kg_kmol", hv.feed_mw_kg_per_kmol,
                    "HEATING_VALUE", "stream.composition_json.feed_mw",
                    "分子量", "kg/kmol", overwrite=True)
            except PcsError as exc:
                detail = exc.message if hasattr(exc, "message") else exc
                warnings.append(f"热值自动计算失败：{detail}")
            # 混合 LEL（Le Chatelier）
            denom = 0.0
            total = sum(c["mol_frac"] for c in comp)
            covered = 0.0
            for c in comp:
                try:
                    sd = CommonService.safety_data(c["cas"])
                    lel = _num(sd.get("lel_vol_pct"))
                except PcsError:
                    lel = None
                if lel and lel > 0:
                    frac = c["mol_frac"] / total
                    denom += frac / lel
                    covered += frac
                else:
                    warnings.append(f"CAS {c['cas']} 无 LEL 数据，已从混合 LEL 计算中剔除")
            if denom > 0 and covered > 0:
                # 按已覆盖组分重新归一后取 Le Chatelier 混合 LEL
                mixed = 1.0 / (denom / covered)
                put("lel_vol_pct", mixed, "SAFETY_DB",
                    "stream.composition_json + CommonService.safety_data",
                    "爆炸下限 LEL（混合）", "%v/v", overwrite=True)
        else:
            warnings.append("所选物流无组成数据，无法自动计算热值与混合 LEL")

    if "flowing_temp_c" not in fields:
        warnings.append("未取得泄放气温度（可补录或选择物流）")
    if "mw_kg_kmol" not in fields:
        warnings.append("未取得气体分子量（可补录或选择物流）")
    if "flow_sm3_h" not in fields:
        warnings.append("未取得标况气量（可补录 BEDD flare.flare_flow 或选择物流）")

    return {
        "fields": fields,
        "stream": stream_summary,
        "warnings": warnings,
        "project_id": project_id,
    }


__all__ = ["FlareAutoFillError", "build_flare_auto_fill"]
