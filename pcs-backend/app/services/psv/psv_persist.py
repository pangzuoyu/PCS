"""P5-3-6 PSV 计算落库 + outlet 流（service 层）。

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md §395-417 + SUP-P5-PSV-001 + ADR-0028 V1.1：

设计要点：
1. check_calc_inputs 三步守卫（非 DRAFT/CHECKED → 403 / 不可靠 → 422 / 不存在 → 404）
2. 读取源流（提供 project_id / workspace_id）+ 项目默认 standard profile
3. 按 relief_scenario dispatcher 调对应 service（fire_case / other_cases）
4. 构造 ReliefCase + 调 calc_relief_aggregate（取 max W_mass）
5. 调 calc_relief_area 算 area_required_m2
6. 调 select_orifice_api526 选 orifice_designation + actual_area
7. 构造 PsvResult ORM（12 标量 + 5 JSONB）+ 落库
8. finalize_calc_record（record_hash + lineage）
9. create_outlet_stream(source_type='PSV_CALCULATED')
10. commit + 返回 psv_id + record_hash + outlet_stream_id

PsvResult 不带 input_json/output_json 列（详 calc.py L162-227）；
详细 input/output 走 standard_refs_json + formula_ref_json，OUT 返回完整
dict 由 service 层组装（不入 DB）。

P5-3-6 V1 简化：单工况（4 选 1）。多工况叠加已由 P5-3-3 aggregate 服务就绪，
扩展点：relief_scenario 改 list + ReliefCase 多次。

不做：
- 不并发锁（与 vessel_persist 一致）
- 不写 psv_results 之外的派生表
- 不显式处理 CUSTOM profile（待 P5-3-7 扩展；当前走项目默认）
"""
from __future__ import annotations

import dataclasses
import uuid
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calc import PsvResult
from app.models.project import Stream
from app.models.psv_standards import ProjectCalculationStandardProfile
from app.services.calc_entry import check_calc_inputs
from app.services.calc_lineage import finalize_calc_record
from app.services.exceptions import PcsError
from app.services.outlet_stream import create_outlet_stream
from app.services.psv.fire_case_service import (
    FireCaseInput,
    calc_fire_case,
)
from app.services.psv.hg20570_cases_service import (
    ClosedValveInput,
    CvFailureInput,
    ExcessiveHeatInput,
    MaxVaporFlowInput,
    PowerFailureInput,
    ReactionRunawayInput,
    TubeRuptureInput,
    calc_closed_valve_case,
    calc_cooling_failure_case,
    calc_cv_failure_case,
    calc_excessive_heat_input_case,
    calc_non_condensable_case,
    calc_power_failure_case,
    calc_reaction_runaway_case,
    calc_tube_rupture_case,
    calc_volatile_ingress_case,
)
from app.services.psv.line_pressure_drop import (
    PsvLinePressureDropParams,
    calc_psv_line_pressure_drop,
)
from app.services.psv.orifice_flange import get_flange_sizes_for_orifice
from app.services.psv.orifice_service import (
    OrificeInput,
    select_orifice_api526,
)
from app.services.psv.other_cases_service import (
    ThermalExpansionInput,
    calc_thermal_expansion_case,
)
from app.services.psv.relief_aggregator_service import (
    ReliefAggregateInput,
    ReliefCase,
    Scenario,
    calc_relief_aggregate,
)
from app.services.psv.relief_area_service import (
    ReliefAreaInput,
    calc_relief_area,
    calc_relieving_pressure_pa,
)

# P5-3-6 formula_version：固定锚点（CIA 引擎版本对齐时一并 bump）
_FORMULA_VERSION = "PSv1.1-p5-3-6"

# 默认 PSV 几何（V1 锁定；P5-3-7 端点可覆盖）
_DEFAULT_INLET_SIZE: Final[str] = "4 inch"
_DEFAULT_OUTLET_SIZE: Final[str] = "6 inch"
_DEFAULT_BLOWDOWN_FRACTION: Final[float] = 0.05

# 介质默认 blowdown（V1.14 §3.5 BLOWDOWN_DEFAULT_BY_MEDIUM 联动；与 valve_selection_types 同源）
_BLOWDOWN_DEFAULT_BY_MEDIUM: Final[dict[str, float]] = {
    "GAS": 0.05,
    "VAPOR": 0.05,
    "LIQUID": 0.10,
    "TWO_PHASE": 0.10,
}


def _get_default_blowdown(medium: str) -> float:
    """介质默认 blowdown（§3.5）。"""
    return _BLOWDOWN_DEFAULT_BY_MEDIUM.get(medium, _DEFAULT_BLOWDOWN_FRACTION)

# 默认 standard profile（项目级缺省走 API/7th）
_DEFAULT_STANDARD_CODE: Final[str] = "API"
_DEFAULT_STANDARD_VERSION: Final[str] = "7th"


# ---------- Helpers ----------


def _generate_tag_number(project_id: uuid.UUID) -> str:
    """生成项目内唯一 PsvResult tag_number。

    格式：``PSV-{short_uuid}``（短码 8 位 hex；项目内由 DB unique 约束兜底）。
    """
    return f"PSV-{uuid.uuid4().hex[:8].upper()}"


def _dataclass_to_dict(dc: Any) -> dict:
    """frozen dataclass → dict（用于 result dict 序列化）。"""
    return dataclasses.asdict(dc)


def _formula_ref_to_dict(ref: object) -> dict:
    """formula_ref 系列 → dict。"""
    if hasattr(ref, "__dataclass_fields__"):
        return dataclasses.asdict(ref)  # type: ignore[arg-type]
    if isinstance(ref, dict):
        return dict(ref)
    return {"raw": str(ref)}


def _default_standard_refs() -> dict:
    """无项目默认 profile 时走全局默认 API/7th 标准引用集合。"""
    return {
        "fire_case": {
            "standard": "API_521",
            "version": "7th",
            "clause": "§4.4.13.2.4.2 Eq.7/8 & Table 5",
        },
        "relief_area": {
            "standard": "API_520",
            "version": "9th",
            "clause": "§5.6.3",
        },
        "orifice": {
            "standard": "API_526",
            "version": "7th",
            "clause": "Table 1 / Table 2",
        },
    }


# ---------- Project standard profile 读取 ----------


async def _resolve_standard_profile(
    db: AsyncSession,
    project_id: uuid.UUID,
    requested_code: str | None,
    requested_version: str | None,
) -> tuple[str, str, dict]:
    """解析项目默认标准配置（project_calculation_standard_profiles）。

    查项目 PSV discipline 当前默认 profile（is_default=TRUE + migrated_default=FALSE
    + effective_to IS NULL）；如未配置走全局默认 API/7th。

    Returns:
        (profile_code, version, standard_refs_dict)
    """
    stmt = (
        select(ProjectCalculationStandardProfile)
        .where(
            ProjectCalculationStandardProfile.project_id == project_id,
            ProjectCalculationStandardProfile.discipline == "PSV",
            ProjectCalculationStandardProfile.is_default.is_(True),
            ProjectCalculationStandardProfile.migrated_default.is_(False),
            ProjectCalculationStandardProfile.effective_to.is_(None),
        )
        .limit(1)
    )
    profile = (await db.execute(stmt)).scalar_one_or_none()

    if profile is not None:
        code = requested_code or profile.profile_code
        version = requested_version or _infer_default_version(profile)
        refs = dict(profile.standard_refs_json or {})
        return code, version, refs

    code = requested_code or _DEFAULT_STANDARD_CODE
    version = requested_version or _DEFAULT_STANDARD_VERSION
    refs = _default_standard_refs()
    return code, version, refs


def _infer_default_version(profile: ProjectCalculationStandardProfile) -> str:
    """从 profile.standard_refs_json 推断默认版本。"""
    refs = profile.standard_refs_json or {}
    fire_case = refs.get("fire_case", {})
    version = fire_case.get("version")
    if isinstance(version, str):
        return version
    return _DEFAULT_STANDARD_VERSION


# ---------- Scenario dispatcher ----------


def _unsupported_scenario(scenario: str, standard: str, reason: str) -> PcsError:
    return PcsError(
        f"relief_scenario={scenario} 在 standard={standard} 下不受支持：{reason}",
        code="PSV_PROFILE_INSUFFICIENT",
        status=422,
        details={"insufficient_case": scenario.lower(), "standard": standard},
    )


def _scenario_input(cls: type, scenario_params: dict, defaults: dict[str, Any]) -> Any:
    """按 dataclass 字段过滤输入，并用源流属性补全未填写的工程默认值。"""
    valid = {f.name for f in dataclasses.fields(cls)}
    merged = {k: v for k, v in scenario_params.items() if k in valid}
    for key, value in defaults.items():
        if key in valid and merged.get(key) is None and value is not None:
            merged[key] = value
    return cls(**merged)


def _stream_scenario_defaults(stream: Any, sizing_params: dict[str, Any]) -> dict[str, Any]:
    """从已选源流提取工况公式可直接复用的物性（避免前端重复输入）。"""
    if stream is None:
        return {}
    phase = str(sizing_params.get("phase") or "GAS").upper()
    out: dict[str, Any] = {}
    liquid_density = getattr(stream, "liquid_density", None)
    vapor_density = getattr(stream, "vapor_density", None)
    if phase == "LIQUID":
        rho = liquid_density or sizing_params.get("rho_L_kg_m3")
        if rho:
            out["rho_kg_m3"] = float(rho)
            out["rho_l_kg_m3"] = float(rho)
    else:
        if vapor_density:
            out["rho_kg_m3"] = float(vapor_density)
            out["gas_density_kg_m3"] = float(vapor_density)
    temp_c = getattr(stream, "temp", None)
    if temp_c is not None:
        out["relieving_temp_k"] = float(temp_c) + 273.15
    mw = getattr(stream, "vapor_mw", None) or getattr(stream, "molecular_weight", None)
    if mw is not None and float(mw) > 0:
        # Stream 的分子量为 g/mol，可压缩孔口公式使用 kg/mol
        out["molecular_weight_kg_per_mol"] = float(mw) / 1000.0
    z = getattr(stream, "vapor_z", None)
    if z is not None and float(z) > 0:
        out["z_factor"] = float(z)
    return out


def _other_case_standard(
    scenario: str, profile: str, standard: str
) -> str:
    if profile == "API":
        return "API"
    if profile in ("GB", "HG"):
        return "HG"
    raise _unsupported_scenario(scenario, standard, "无对应标准工况公式")


def _make_case(scenario: Scenario, result: Any) -> ReliefCase:
    return ReliefCase(
        scenario=scenario,
        relief_mass_flow_kgs=result.relief_mass_flow_kgs,
        relief_volume_flow_m3s=result.relief_volume_flow_m3s,
        formula_ref=_formula_ref_to_dict(result.formula_ref),
        warnings=tuple(getattr(result, "warnings", ())),
    )


def _dispatch_scenario_calc(
    scenario: Scenario,
    scenario_params: dict,
    standard: str,
    version: str,
    sizing_params: dict[str, Any] | None = None,
    stream: Any = None,
) -> ReliefCase:
    """按 scenario 分发调对应 calc 函数，构造 ReliefCase。

    仅允许有标准公式与公式溯源的工况；不再接受通用工况手填 W 旁路。
    """
    profile = standard.upper()
    sizing_params = sizing_params or {}
    defaults = _stream_scenario_defaults(stream, sizing_params)
    if scenario == "FIRE":
        fire_standard = profile if profile in ("API", "GB", "HG") else None
        if fire_standard is None:
            raise _unsupported_scenario(scenario, standard, "无火灾工况标准公式")
        inp = FireCaseInput(**scenario_params)
        result = calc_fire_case(
            inp,
            standard=fire_standard,  # type: ignore[arg-type]
            version=version,
        )
        return _make_case("FIRE", result)
    if scenario == "THERMAL_EXPANSION":
        expansion_standard = _other_case_standard(scenario, profile, standard)
        inp = _scenario_input(ThermalExpansionInput, scenario_params, defaults)
        result = calc_thermal_expansion_case(
            inp,
            standard=expansion_standard,  # type: ignore[arg-type]
            version=version,
        )
        return _make_case("THERMAL_EXPANSION", result)

    if scenario == "CLOSED_VALVE":
        expansion_standard = _other_case_standard(scenario, profile, standard)
        inp = _scenario_input(ClosedValveInput, scenario_params, defaults)
        return _make_case(
            scenario,
            calc_closed_valve_case(
                inp, standard=expansion_standard, version=version,  # type: ignore[arg-type]
            ),
        )
    if scenario == "COOLING_FAILURE":
        inp = _scenario_input(MaxVaporFlowInput, scenario_params, defaults)
        return _make_case(scenario, calc_cooling_failure_case(inp))
    if scenario == "POWER_FAILURE":
        inp = _scenario_input(PowerFailureInput, scenario_params, defaults)
        return _make_case(scenario, calc_power_failure_case(inp))
    if scenario == "NON_CONDENSABLE":
        inp = _scenario_input(MaxVaporFlowInput, scenario_params, defaults)
        return _make_case(scenario, calc_non_condensable_case(inp))
    if scenario == "CV_FAILURE":
        inp = _scenario_input(CvFailureInput, scenario_params, defaults)
        return _make_case(scenario, calc_cv_failure_case(inp))
    if scenario == "EXCESSIVE_HEAT_INPUT":
        expansion_standard = _other_case_standard(scenario, profile, standard)
        inp = _scenario_input(ExcessiveHeatInput, scenario_params, defaults)
        return _make_case(
            scenario,
            calc_excessive_heat_input_case(
                inp, standard=expansion_standard, version=version,  # type: ignore[arg-type]
            ),
        )
    if scenario == "TUBE_RUPTURE":
        inp = _scenario_input(TubeRuptureInput, scenario_params, defaults)
        return _make_case(scenario, calc_tube_rupture_case(inp))
    if scenario == "VOLATILE_INGRESS":
        return _make_case(scenario, calc_volatile_ingress_case())
    if scenario == "REACTION_RUNAWAY":
        inp = _scenario_input(ReactionRunawayInput, scenario_params, defaults)
        return _make_case(scenario, calc_reaction_runaway_case(inp))
    raise _unsupported_scenario(
        scenario,
        standard,
        "该工况无标准公式或规则定义",
    )


# ---------- Core entry ----------


async def compute_psv_calculate(
    db: AsyncSession,
    *,
    source_stream_id: uuid.UUID,
    relief_scenario: Scenario,
    scenario_params: dict[str, Any],
    sizing_params: dict[str, Any],
    standard_code: str | None = None,
    standard_version: str | None = None,
    blowdown_fraction: float | None = None,
    inlet_size: str | None = None,
    outlet_size: str | None = None,
    line_params: dict[str, Any] | None = None,
    valve_type: str = "SPRING_LOADED",
    body_material: str = "SS316",
    bellows_material: str | None = None,
    flange_class: str = "300#",
    back_pressure_type: str = "BUILT_UP",
    back_pressure_pct: float = 0.0,
    superimposed_pressure_pa: float = 0.0,
    set_pressure_pa: float = 200_000.0,
    overpressure_pct: float = 0.10,
    orifice_override: str | None = None,
    valve_brand: str | None = None,
    rupture_disc_position: str = "NONE",
    pilot_temperature_c: float | None = None,
    pilot_temp_class: str = "GENERAL",
    fire_protection: bool = False,
    medium: str | None = None,
    service_note: str | None = None,
    fluid_temperature_c: float | None = None,
    molecular_weight: float | None = None,
    calculated_area_m2: float | None = None,
    # ===== HG/T 20570.2 3.1–3.8 选型属性 =====
    lift_type: str | None = None,
    has_lever: bool | None = None,
    has_radiator: bool | None = None,
    bonnet_type: str | None = None,
    leak_to_atmosphere_allowed: bool | None = None,
    media_hazardous: bool = False,
    important_service: bool = False,
    backup_valve_installed: bool | None = None,
) -> dict[str, Any]:
    """PSV 计算（只算不落库）：scenario → aggregate → area → orifice → validate。"""
    # 1. 三步守卫
    await check_calc_inputs(db, [source_stream_id])

    # 2. 读源流
    stream = await db.get(Stream, source_stream_id)
    if stream is None:
        raise PcsError(
            f"Stream {source_stream_id} 不存在",
            code="SIM_STREAM_NOT_FOUND",
            status=404,
        )

    # 2.5 未显式传 medium 时由泄放相态（sizing_params.phase）派生，避免重复输入
    if not medium:
        phase_raw = str(sizing_params.get("phase") or "GAS").upper()
        medium = {
            "GAS": "GAS",
            "VAPOR": "VAPOR",
            "LIQUID": "LIQUID",
            "TWO_PHASE": "TWO_PHASE",
        }.get(phase_raw, "GAS")

    # 3. 解析 standard profile
    profile_code, version, standard_refs = await _resolve_standard_profile(
        db, stream.project_id, standard_code, standard_version,
    )

    # 4. 调对应工况计算
    relief_case = _dispatch_scenario_calc(
        relief_scenario, scenario_params, profile_code, version,
        sizing_params=sizing_params,
        stream=stream,
    )

    # 5. 构造 ReliefAggregateInput（单工况 V1 简化）
    aggregate = calc_relief_aggregate(ReliefAggregateInput(cases=(relief_case,)))

    # 6. 调泄放面积计算：泄放量必须取聚合后的工况计算值，不接受前端手填 W
    relief_pressure_pa = calc_relieving_pressure_pa(
        set_pressure_pa=set_pressure_pa,
        overpressure_pct=overpressure_pct,
    )
    valid_area_fields = {f.name for f in dataclasses.fields(ReliefAreaInput)}
    area_params: dict[str, Any] = {
        k: v for k, v in sizing_params.items() if k in valid_area_fields
    }
    phase = str(area_params.get("phase") or "GAS").upper()
    area_params["phase"] = "GAS" if phase == "VAPOR" else phase
    area_params["relief_mass_flow_kgs"] = aggregate.max_relief_mass_flow_kgs
    area_params["P_set_pa"] = set_pressure_pa
    area_params["P_back_pa"] = sizing_params.get("P_back_pa", 101_325.0)
    area_params["P_relief_pa"] = relief_pressure_pa
    area_params["overpressure_pct"] = overpressure_pct
    area_input = ReliefAreaInput(**area_params)
    area_standard = "API" if profile_code.upper() == "API" else "HG"
    area_result = calc_relief_area(
        area_input, standard=area_standard,  # type: ignore[arg-type]
    )

    # 7. 调孔口选型
    orifice_result = select_orifice_api526(
        OrificeInput(area_required_m2=area_result.area_required_m2),
    )

    # 7.2 进出口尺寸自动确定：API 526 孔口 → 标准法兰尺寸
    #     仅当请求未显式指定时自动推导（显式指定保留兼容并走 G12 校验）
    sizing_orifice = orifice_override or orifice_result.selected_size
    auto_inlet, auto_outlet = get_flange_sizes_for_orifice(
        sizing_orifice, flange_class,  # type: ignore[arg-type]
    )
    inlet_size_auto = inlet_size is None
    outlet_size_auto = outlet_size is None
    if inlet_size is None:
        inlet_size = auto_inlet
    if outlet_size is None:
        outlet_size = auto_outlet

    # 7.5 P5-OPEN-10 选型校验（G7-G25 全拦截/警告；可能 raise）
    from app.services.psv.valve_validation import validate_valve_params

    if calculated_area_m2 is None:
        calculated_area_m2 = area_result.area_required_m2

    validated = validate_valve_params(
        {
            "valve_type": valve_type,
            "body_material": body_material,
            "bellows_material": bellows_material,
            "medium": medium,
            "flange_class": flange_class,
            "back_pressure_type": back_pressure_type,
            "back_pressure_pct": back_pressure_pct,
            "superimposed_pressure_pa": superimposed_pressure_pa,
            "set_pressure_pa": set_pressure_pa,
            "overpressure_pct": overpressure_pct,
            "blowdown_fraction": blowdown_fraction,
            "orifice_override": orifice_override,
            "inlet_size": inlet_size,
            "outlet_size": outlet_size,
            "rupture_disc_position": rupture_disc_position,
            "valve_brand": valve_brand,
            "service_note": service_note,
            "fluid_temperature_c": fluid_temperature_c,
            "molecular_weight": molecular_weight,
            "calculated_area_m2": calculated_area_m2,
            "relief_scenario": relief_scenario,
            "lift_type": lift_type,
            "has_lever": has_lever,
            "has_radiator": has_radiator,
            "bonnet_type": bonnet_type,
            "leak_to_atmosphere_allowed": leak_to_atmosphere_allowed,
            "media_hazardous": media_hazardous,
            "important_service": important_service,
            "backup_valve_installed": backup_valve_installed,
        }
    )

    formula_ref_json: dict = {
        "fire_case_or_other": relief_case.formula_ref,
        "relief_area": _formula_ref_to_dict(area_result.formula_ref),
        "orifice": _formula_ref_to_dict(orifice_result.formula_ref),
        "dominant_scenario": aggregate.dominant_scenario,
    }

    blowdown_db = (
        blowdown_fraction
        if blowdown_fraction is not None
        else _get_default_blowdown(medium)
    )

    # 7.6 进出口管线压降校核（复用管道计算服务；失败只告警不阻断）
    line_param_keys = {
        "inlet_length_m", "outlet_length_m", "inlet_fittings_k",
        "outlet_fittings_k", "roughness_m",
    }
    line_param_kwargs = {
        k: float(v)
        for k, v in (line_params or {}).items()
        if k in line_param_keys and v is not None
    }
    line_drop = calc_psv_line_pressure_drop(
        inlet_size=inlet_size,
        outlet_size=outlet_size,
        medium=medium,
        relief_mass_flow_kgs=relief_case.relief_mass_flow_kgs,
        relief_volume_flow_m3s=relief_case.relief_volume_flow_m3s,
        set_pressure_pa=set_pressure_pa,
        overpressure_pct=overpressure_pct,
        back_pressure_pct=back_pressure_pct,
        superimposed_pressure_pa=superimposed_pressure_pa,
        valve_type=valve_type,
        stream_props={
            "temp": stream.temp,
            "molecular_weight": stream.molecular_weight,
            "vapor_mw": stream.vapor_mw,
            "vapor_density": stream.vapor_density,
            "vapor_viscosity": stream.vapor_viscosity,
            "vapor_z": stream.vapor_z,
            "liquid_density": stream.liquid_density,
            "liquid_viscosity_dynamic": stream.liquid_viscosity_dynamic,
        },
        line_params=PsvLinePressureDropParams(**line_param_kwargs),
    )
    all_warnings = [
        *relief_case.warnings,
        *validated.warnings,
        *line_drop["warnings"],
    ]

    out_result: dict[str, Any] = {
        "relief_scenario": relief_scenario,
        "relief_case": {
            "scenario": relief_case.scenario,
            "relief_mass_flow_kgs": relief_case.relief_mass_flow_kgs,
            "relief_volume_flow_m3s": relief_case.relief_volume_flow_m3s,
            "formula_ref": relief_case.formula_ref,
        },
        "aggregate": {
            "max_relief_mass_flow_kgs": aggregate.max_relief_mass_flow_kgs,
            "max_relief_volume_flow_m3s": aggregate.max_relief_volume_flow_m3s,
            "dominant_scenario": aggregate.dominant_scenario,
            "case_count": aggregate.case_count,
        },
        "relief_area": _dataclass_to_dict(area_result),
        "orifice": _dataclass_to_dict(orifice_result),
        "set_pressure_pa": set_pressure_pa,
        "relief_pressure_pa": relief_pressure_pa,
        "blowdown_fraction": blowdown_db,
        "inlet_size": inlet_size,
        "outlet_size": outlet_size,
        "inlet_size_source": "AUTO_API526" if inlet_size_auto else "MANUAL",
        "outlet_size_source": "AUTO_API526" if outlet_size_auto else "MANUAL",
        "line_pressure_drop": line_drop,
        "standard_profile_code": profile_code,
        "standard_version": version,
        "standard_refs_json": standard_refs,
        "formula_ref_json": formula_ref_json,
        "valve_type": valve_type,
        "body_material": body_material,
        "bellows_material": bellows_material,
        "flange_class": flange_class,
        "back_pressure_type": back_pressure_type,
        "back_pressure_pct": back_pressure_pct,
        "overpressure_pct": overpressure_pct,
        "kb_factor": validated.kb_factor,
        "kb_source": validated.kb_source,
        "valve_brand": valve_brand,
        "cdtp_applied": validated.cdtp_applied,
        "cdtp_set_pressure_pa": validated.cdtp_set_pressure_pa,
        "rupture_disc_position": rupture_disc_position,
        "rupture_disc_kc": validated.rupture_disc_kc,
        "fire_protection": fire_protection,
        "candidates": validated.candidates,
        "lift_type": lift_type,
        "has_lever": has_lever,
        "has_radiator": has_radiator,
        "bonnet_type": bonnet_type,
        "selection_recommendations": validated.selection_recommendations,
        "warnings": all_warnings,
    }
    return {
        "stream": stream,
        "relief_case": relief_case,
        "aggregate": aggregate,
        "area_result": area_result,
        "orifice_result": orifice_result,
        "validated": validated,
        "profile_code": profile_code,
        "version": version,
        "standard_refs": standard_refs,
        "line_pressure_drop": line_drop,
        "warnings": all_warnings,
        "formula_ref_json": formula_ref_json,
        "blowdown_db": blowdown_db,
        "out_result": out_result,
        "relief_scenario": relief_scenario,
        "set_pressure_pa": set_pressure_pa,
        "relief_pressure_pa": relief_pressure_pa,
        "inlet_size": inlet_size,
        "outlet_size": outlet_size,
        "valve_type": valve_type,
        "body_material": body_material,
        "bellows_material": bellows_material,
        "flange_class": flange_class,
        "back_pressure_type": back_pressure_type,
        "back_pressure_pct": back_pressure_pct,
        "overpressure_pct": overpressure_pct,
        "orifice_override": orifice_override,
        "valve_brand": valve_brand,
        "rupture_disc_position": rupture_disc_position,
        "pilot_temperature_c": pilot_temperature_c,
        "pilot_temp_class": pilot_temp_class,
        "fire_protection": fire_protection,
    }


async def persist_psv_calculate(
    db: AsyncSession,
    *,
    source_stream_id: uuid.UUID,
    relief_scenario: Scenario,
    scenario_params: dict[str, Any],
    sizing_params: dict[str, Any],
    standard_code: str | None = None,
    standard_version: str | None = None,
    blowdown_fraction: float | None = None,
    inlet_size: str | None = None,
    outlet_size: str | None = None,
    line_params: dict[str, Any] | None = None,
    actor: uuid.UUID | None = None,
    # ===== P5-OPEN-10 SUP-P5-PSV-002 V1.14 §4.1 选型 18 字段 =====
    valve_type: str = "SPRING_LOADED",
    body_material: str = "SS316",
    bellows_material: str | None = None,
    flange_class: str = "300#",
    back_pressure_type: str = "BUILT_UP",
    back_pressure_pct: float = 0.0,
    superimposed_pressure_pa: float = 0.0,
    set_pressure_pa: float = 200_000.0,
    overpressure_pct: float = 0.10,
    orifice_override: str | None = None,
    valve_brand: str | None = None,
    rupture_disc_position: str = "NONE",
    pilot_temperature_c: float | None = None,
    pilot_temp_class: str = "GENERAL",
    fire_protection: bool = False,
    medium: str | None = None,
    service_note: str | None = None,
    fluid_temperature_c: float | None = None,
    molecular_weight: float | None = None,
    calculated_area_m2: float | None = None,
    lift_type: str | None = None,
    has_lever: bool | None = None,
    has_radiator: bool | None = None,
    bonnet_type: str | None = None,
    leak_to_atmosphere_allowed: bool | None = None,
    media_hazardous: bool = False,
    important_service: bool = False,
    backup_valve_installed: bool | None = None,
) -> dict[str, Any]:
    """PSV 计算落库：调用 compute_psv_calculate 后写入 PsvResult + outlet。"""
    core = await compute_psv_calculate(
        db,
        source_stream_id=source_stream_id,
        relief_scenario=relief_scenario,
        scenario_params=scenario_params,
        sizing_params=sizing_params,
        standard_code=standard_code,
        standard_version=standard_version,
        blowdown_fraction=blowdown_fraction,
        inlet_size=inlet_size,
        outlet_size=outlet_size,
        line_params=line_params,
        valve_type=valve_type,
        body_material=body_material,
        bellows_material=bellows_material,
        flange_class=flange_class,
        back_pressure_type=back_pressure_type,
        back_pressure_pct=back_pressure_pct,
        superimposed_pressure_pa=superimposed_pressure_pa,
        set_pressure_pa=set_pressure_pa,
        overpressure_pct=overpressure_pct,
        orifice_override=orifice_override,
        valve_brand=valve_brand,
        rupture_disc_position=rupture_disc_position,
        pilot_temperature_c=pilot_temperature_c,
        pilot_temp_class=pilot_temp_class,
        fire_protection=fire_protection,
        medium=medium,
        service_note=service_note,
        fluid_temperature_c=fluid_temperature_c,
        molecular_weight=molecular_weight,
        calculated_area_m2=calculated_area_m2,
        lift_type=lift_type,
        has_lever=has_lever,
        has_radiator=has_radiator,
        bonnet_type=bonnet_type,
        leak_to_atmosphere_allowed=leak_to_atmosphere_allowed,
        media_hazardous=media_hazardous,
        important_service=important_service,
        backup_valve_installed=backup_valve_installed,
    )
    stream = core["stream"]
    aggregate = core["aggregate"]
    orifice_result = core["orifice_result"]
    validated = core["validated"]
    relief_scenario_list: list[str] = [relief_scenario]

    record = PsvResult(
        tag_number=_generate_tag_number(stream.project_id),
        project_id=stream.project_id,
        workspace_id=stream.workspace_id,
        set_pressure=set_pressure_pa,
        relief_capacity=aggregate.max_relief_mass_flow_kgs,
        orifice_area=orifice_result.actual_area_m2,
        blowdown=core["blowdown_db"],
        orifice_designation=orifice_result.selected_size,
        inlet_size=core["inlet_size"],
        outlet_size=core["outlet_size"],
        relief_scenario=relief_scenario_list,
        standard_profile_code=core["profile_code"],
        standard_refs_json=core["standard_refs"],
        formula_ref_json=core["formula_ref_json"],
        pending_review=False,
        migrated_default=False,
        valve_type=valve_type,
        body_material=body_material,
        bellows_material=bellows_material,
        flange_class=flange_class,
        back_pressure_type=back_pressure_type,
        back_pressure_pct=back_pressure_pct,
        overpressure_pct=overpressure_pct,
        kb_factor=validated.kb_factor,
        kb_source=validated.kb_source,
        valve_brand=valve_brand,
        cdtp_applied=validated.cdtp_applied,
        orifice_overridden=orifice_override is not None,
        orifice_manual=orifice_override,
        rupture_disc_position=rupture_disc_position,
        rupture_disc_kc=validated.rupture_disc_kc,
        pilot_temperature_c=pilot_temperature_c,
        pilot_temp_class=pilot_temp_class,
        fire_protection=fire_protection,
    )
    db.add(record)
    await db.flush()

    await finalize_calc_record(
        db,
        record,
        source_stream_ids=[source_stream_id],
        formula_version=_FORMULA_VERSION,
    )

    outlet = await create_outlet_stream(
        db,
        source_stream_id=source_stream_id,
        calc_type="PSV",
        source_type="PSV_CALCULATED",
        properties={
            "_calc_type": "PSV",
            "relief_scenario": relief_scenario,
            "dominant_scenario": aggregate.dominant_scenario,
            "set_pressure_pa": set_pressure_pa,
            "relief_pressure_pa": core["relief_pressure_pa"],
            "relief_capacity_kgs": aggregate.max_relief_mass_flow_kgs,
            "orifice_designation": orifice_result.selected_size,
            "orifice_area_m2": orifice_result.actual_area_m2,
            "inlet_size": core["inlet_size"],
            "outlet_size": core["outlet_size"],
            "line_pressure_drop_check": core["line_pressure_drop"]["check_result"],
            "blowdown_fraction": core["blowdown_db"],
            "standard_profile_code": core["profile_code"],
            "standard_version": core["version"],
            "valve_type": valve_type,
            "body_material": body_material,
            "bellows_material": bellows_material,
            "flange_class": flange_class,
            "back_pressure_type": back_pressure_type,
            "back_pressure_pct": back_pressure_pct,
            "overpressure_pct": overpressure_pct,
            "kb_factor": validated.kb_factor,
            "kb_source": validated.kb_source,
            "valve_brand": valve_brand,
            "cdtp_applied": validated.cdtp_applied,
            "cdtp_set_pressure_pa": validated.cdtp_set_pressure_pa,
            "rupture_disc_position": rupture_disc_position,
            "rupture_disc_kc": validated.rupture_disc_kc,
            "fire_protection": fire_protection,
            "candidates": validated.candidates,
            "warnings": core["warnings"],
        },
        project_id=stream.project_id,
        workspace_id=stream.workspace_id,
    )
    await db.flush()
    await db.commit()

    return {
        "calc_id": record.psv_id,
        "calc_type": "PSV",
        "record_hash": record.record_hash,
        "stream_id": source_stream_id,
        "result": core["out_result"],
        "outlet_stream_id": outlet.stream_id,
        "outlet_stream_name": outlet.stream_name,
    }

__all__ = ["compute_psv_calculate", "persist_psv_calculate", "Scenario"]