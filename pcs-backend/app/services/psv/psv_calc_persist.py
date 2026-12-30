"""PSV 批 A 计算结果落库 service（5 张表）。

每个入口一个 save 函数：服务端按入参**重新计算**后落库（不信任客户端结果），
统一走 ``finalize_calc_record``（add → flush → 收口 → commit → refresh）。

位号唯一：``(project_id, tag_number)`` 撞号前置查重 ⇒ 409
``PSV_TAG_CONFLICT``；并发窗口由 DB 唯一约束兜底并翻成同一 409。
"""
from __future__ import annotations

import uuid
from dataclasses import asdict, replace
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import (
    Api2000EmergencyResult,
    Api2000NormalVentingResult,
    Api2000WettedAreaResult,
    As1210OverpressureResult,
    BreathingValveResult,
)
from app.services.calc_lineage import finalize_calc_record
from app.services.exceptions import PcsError
from app.services.psv.api2000_emergency_service import (
    Api2000ReliefInput,
    Scenario as Api2000Scenario,
    calc_api2000_emergency_with_wetted_area,
    calc_api2000_relief_capacity,
)
from app.services.psv.api2000_normal_venting_service import (
    Api2000NormalVentingInput,
    Api2000WettedAreaInput,
    calc_api2000_normal_venting,
    calc_api2000_wetted_area,
)
from app.services.psv.as1210_overpressure_service import (
    As1210ReliefInput,
    CapacityBasis,
    FireCaseInput,
    calc_as1210_overpressure,
)
from app.services.psv.breathing_valve_service import (
    calc_breathing_valve_from_normal_venting,
)

_FORMULA_VERSION_BREATHING_VALVE = "psv-batch-a-breathing-valve-v1"
_FORMULA_VERSION_NORMAL_VENTING = "psv-batch-a-normal-venting-v1"
_FORMULA_VERSION_WETTED_AREA = "psv-batch-a-wetted-area-v1"
_FORMULA_VERSION_EMERGENCY = "psv-batch-a-api2000-emergency-v1"
_FORMULA_VERSION_AS1210 = "psv-batch-a-as1210-overpressure-v1"


class PsvCalcPersistInputError(PcsError):
    """PSV 计算结果落库输入不合法（422）。"""

    code = "PSV_CALC_PERSIST_INPUT_ERROR"
    status = 422


class PsvTagConflictError(PcsError):
    """同一项目内位号重复（409 ``PSV_TAG_CONFLICT``）。"""

    code = "PSV_TAG_CONFLICT"
    status = 409


def _clean_tag(tag_number: str) -> str:
    if not tag_number or not tag_number.strip():
        raise PsvCalcPersistInputError("tag_number 不能为空")
    return tag_number.strip()


def _is_tag_unique_violation(exc: IntegrityError, constraint: str) -> bool:
    """判断 IntegrityError 是否撞了 (project_id, tag_number) 唯一约束。"""
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    if getattr(diag, "constraint_name", None) == constraint:
        return True
    text = str(orig or exc)
    return constraint in text or (
        "UNIQUE constraint failed" in text and "tag_number" in text
    )


async def _persist_new_record(
    session: AsyncSession,
    record: Any,
    *,
    model: type[Any],
    pk_attr: str,
    constraint: str,
    project_id: uuid.UUID,
    tag_number: str,
    formula_version: str,
) -> Any:
    """前置查重 → add → flush（兜底唯一冲突）→ 收口 → commit → refresh。"""
    stmt = select(getattr(model, pk_attr)).where(
        model.project_id == project_id,
        model.tag_number == tag_number,
    )
    if (await session.execute(stmt)).scalars().first() is not None:
        raise PsvTagConflictError(
            f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
        )
    session.add(record)
    try:
        await session.flush()
    except IntegrityError as e:
        if _is_tag_unique_violation(e, constraint):
            await session.rollback()
            raise PsvTagConflictError(
                f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
            ) from e
        raise
    await finalize_calc_record(
        session,
        record,
        source_stream_ids=[],
        formula_version=formula_version,
    )
    await session.commit()
    await session.refresh(record)
    return record


async def save_breathing_valve_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    tank_capacity_m3: float,
    max_liquid_outflow_m3_h: float,
    max_liquid_inflow_m3_h: float,
    p_design_pa: float,
    flash_point_above_37p8_c: bool = True,
    thermal_inbreathing_selected_m3_h: float | None = None,
    thermal_outbreathing_selected_m3_h: float | None = None,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> BreathingValveResult:
    """按入参重算呼吸阀选型并落库（breathing_valve_results）。"""
    tag = _clean_tag(tag_number)
    venting_in = Api2000NormalVentingInput(
        tank_capacity_m3=tank_capacity_m3,
        max_liquid_outflow_m3_h=max_liquid_outflow_m3_h,
        max_liquid_inflow_m3_h=max_liquid_inflow_m3_h,
        flash_point_above_37p8_c=flash_point_above_37p8_c,
        thermal_inbreathing_selected_m3_h=thermal_inbreathing_selected_m3_h,
        thermal_outbreathing_selected_m3_h=thermal_outbreathing_selected_m3_h,
    )
    res = calc_breathing_valve_from_normal_venting(venting_in, p_design_pa)
    v, valve = res.venting, res.valve
    record = BreathingValveResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        tank_capacity_m3=tank_capacity_m3,
        max_liquid_outflow_m3_h=max_liquid_outflow_m3_h,
        max_liquid_inflow_m3_h=max_liquid_inflow_m3_h,
        flash_point_above_37p8_c=flash_point_above_37p8_c,
        input_thermal_inbreathing_selected_m3_h=thermal_inbreathing_selected_m3_h,
        input_thermal_outbreathing_selected_m3_h=thermal_outbreathing_selected_m3_h,
        p_design_pa=p_design_pa,
        normal_inbreathing_m3_h=v.normal_inbreathing_m3_h,
        normal_outbreathing_m3_h=v.normal_outbreathing_m3_h,
        thermal_inbreathing_m3_h=v.thermal_inbreathing_m3_h,
        thermal_inbreathing_table_m3_h=v.thermal_inbreathing_table_m3_h,
        thermal_inbreathing_best_fit_m3_h=v.thermal_inbreathing_best_fit_m3_h,
        thermal_inbreathing_selected_m3_h=v.thermal_inbreathing_selected_m3_h,
        thermal_outbreathing_m3_h=v.thermal_outbreathing_m3_h,
        thermal_outbreathing_table_m3_h=v.thermal_outbreathing_table_m3_h,
        thermal_outbreathing_selected_m3_h=v.thermal_outbreathing_selected_m3_h,
        total_normal_inbreathing_m3_h=v.total_normal_inbreathing_m3_h,
        total_normal_outbreathing_m3_h=v.total_normal_outbreathing_m3_h,
        total_normal_venting_m3_h=v.total_normal_venting_m3_h,
        total_normal_venting_basis=v.total_normal_venting_basis,
        venting_formula_ref=dict(v.formula_ref),
        pressure_setting_pa=valve.pressure_setting_pa,
        vacuum_setting_pa=valve.vacuum_setting_pa,
        recommended_size_inches=valve.recommended_size_inches,
        inbreath_capacity_m3h=valve.inbreath_capacity_m3h,
        outbreath_capacity_m3h=valve.outbreath_capacity_m3h,
        required_inbreath_m3h=valve.required_inbreath_m3h,
        required_outbreath_m3h=valve.required_outbreath_m3h,
        capacity_sufficient=valve.capacity_sufficient,
        valve_formula_ref=asdict(valve.formula_ref),
        input_json={**asdict(venting_in), "p_design_pa": p_design_pa},
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=BreathingValveResult,
        pk_attr="breathing_valve_id",
        constraint="uq_breathing_valve_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FORMULA_VERSION_BREATHING_VALVE,
    )


async def save_api2000_normal_venting_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    tank_capacity_m3: float,
    max_liquid_outflow_m3_h: float,
    max_liquid_inflow_m3_h: float,
    flash_point_above_37p8_c: bool = True,
    thermal_inbreathing_selected_m3_h: float | None = None,
    thermal_outbreathing_selected_m3_h: float | None = None,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api2000NormalVentingResult:
    """按入参重算 API 2000 正常/热呼吸并落库。"""
    tag = _clean_tag(tag_number)
    inp = Api2000NormalVentingInput(
        tank_capacity_m3=tank_capacity_m3,
        max_liquid_outflow_m3_h=max_liquid_outflow_m3_h,
        max_liquid_inflow_m3_h=max_liquid_inflow_m3_h,
        flash_point_above_37p8_c=flash_point_above_37p8_c,
        thermal_inbreathing_selected_m3_h=thermal_inbreathing_selected_m3_h,
        thermal_outbreathing_selected_m3_h=thermal_outbreathing_selected_m3_h,
    )
    res = calc_api2000_normal_venting(inp)
    record = Api2000NormalVentingResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        tank_capacity_m3=tank_capacity_m3,
        max_liquid_outflow_m3_h=max_liquid_outflow_m3_h,
        max_liquid_inflow_m3_h=max_liquid_inflow_m3_h,
        flash_point_above_37p8_c=flash_point_above_37p8_c,
        input_thermal_inbreathing_selected_m3_h=thermal_inbreathing_selected_m3_h,
        input_thermal_outbreathing_selected_m3_h=thermal_outbreathing_selected_m3_h,
        normal_inbreathing_m3_h=res.normal_inbreathing_m3_h,
        normal_outbreathing_m3_h=res.normal_outbreathing_m3_h,
        thermal_inbreathing_m3_h=res.thermal_inbreathing_m3_h,
        thermal_inbreathing_table_m3_h=res.thermal_inbreathing_table_m3_h,
        thermal_inbreathing_best_fit_m3_h=res.thermal_inbreathing_best_fit_m3_h,
        thermal_inbreathing_selected_m3_h=res.thermal_inbreathing_selected_m3_h,
        thermal_outbreathing_m3_h=res.thermal_outbreathing_m3_h,
        thermal_outbreathing_table_m3_h=res.thermal_outbreathing_table_m3_h,
        thermal_outbreathing_selected_m3_h=res.thermal_outbreathing_selected_m3_h,
        total_normal_inbreathing_m3_h=res.total_normal_inbreathing_m3_h,
        total_normal_outbreathing_m3_h=res.total_normal_outbreathing_m3_h,
        total_normal_venting_m3_h=res.total_normal_venting_m3_h,
        total_normal_venting_basis=res.total_normal_venting_basis,
        formula_ref=dict(res.formula_ref),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api2000NormalVentingResult,
        pk_attr="api2000_normal_venting_id",
        constraint="uq_api2000_normal_venting_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FORMULA_VERSION_NORMAL_VENTING,
    )


async def save_api2000_wetted_area_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    tank_type: str,
    diameter_mm: float,
    shell_length_mm: float,
    elevation_mm: float = 0.0,
    head_type: str = "FLAT",
    base_exposed_pct: float = 0.0,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api2000WettedAreaResult:
    """按入参重算 API 2000 润湿面积并落库。"""
    tag = _clean_tag(tag_number)
    inp = Api2000WettedAreaInput(
        tank_type=tank_type,  # type: ignore[arg-type]
        diameter_mm=diameter_mm,
        shell_length_mm=shell_length_mm,
        elevation_mm=elevation_mm,
        head_type=head_type,  # type: ignore[arg-type]
        base_exposed_pct=base_exposed_pct,
    )
    res = calc_api2000_wetted_area(inp)
    record = Api2000WettedAreaResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        tank_type=tank_type,
        diameter_mm=diameter_mm,
        shell_length_mm=shell_length_mm,
        elevation_mm=elevation_mm,
        head_type=head_type,
        base_exposed_pct=base_exposed_pct,
        wetted_area_m2=res.wetted_area_m2,
        shell_wetted_area_m2=res.shell_wetted_area_m2,
        head_wetted_area_m2=res.head_wetted_area_m2,
        wetted_to_9140_m2=res.wetted_to_9140_m2,
        total_75pct_m2=res.total_75pct_m2,
        sphere_55pct_m2=res.sphere_55pct_m2,
        method=res.method,
        formula_ref=dict(res.formula_ref),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api2000WettedAreaResult,
        pk_attr="api2000_wetted_area_id",
        constraint="uq_api2000_wetted_area_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FORMULA_VERSION_WETTED_AREA,
    )


async def save_api2000_emergency_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    tank_volume_m3: float,
    design_pressure_kpa: float,
    vacuum_pressure_kpa: float,
    relief_wetted_area_m2: float | None = None,
    fire_heat_input_w: float | None = None,
    environment_factor: float = 1.0,
    scenario: Api2000Scenario = "FIRE",
    imperial_units: bool = False,
    latent_heat_kj_kg: float | None = None,
    relieving_temp_c: float | None = None,
    molecular_weight_g_mol: float | None = None,
    wetted_area_geometry: Api2000WettedAreaInput | None = None,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api2000EmergencyResult:
    """按入参重算 API 2000 紧急泄放并落库（可选几何块先算润湿面积）。"""
    tag = _clean_tag(tag_number)
    if wetted_area_geometry is None and relief_wetted_area_m2 is None:
        raise PsvCalcPersistInputError(
            "未提供 wetted_area 几何块时 relief_wetted_area_m2 必填"
        )

    relief_in = Api2000ReliefInput(
        tank_volume_m3=tank_volume_m3,
        wetted_area_m2=(
            relief_wetted_area_m2 if relief_wetted_area_m2 is not None else 0.0
        ),
        design_pressure_kpa=design_pressure_kpa,
        vacuum_pressure_kpa=vacuum_pressure_kpa,
        fire_heat_input_w=fire_heat_input_w,
        vessel_geometry=None,
        environment_factor=environment_factor,
        scenario=scenario,
        imperial_units=imperial_units,
        latent_heat_kj_kg=latent_heat_kj_kg,
        relieving_temp_c=relieving_temp_c,
        molecular_weight_g_mol=molecular_weight_g_mol,
    )
    area: Api2000WettedAreaResult | None = None
    if wetted_area_geometry is not None:
        combo = calc_api2000_emergency_with_wetted_area(wetted_area_geometry, relief_in)
        area = combo.wetted_area
        relief = combo.relief
        effective_relief_in = replace(relief_in, wetted_area_m2=area.wetted_area_m2)
        output_json: dict[str, Any] = asdict(combo)
    else:
        relief = calc_api2000_relief_capacity(relief_in)
        effective_relief_in = relief_in
        output_json = {"wetted_area": None, "relief": asdict(relief)}

    record = Api2000EmergencyResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        tank_type=wetted_area_geometry.tank_type if wetted_area_geometry else None,
        diameter_mm=wetted_area_geometry.diameter_mm if wetted_area_geometry else None,
        shell_length_mm=(
            wetted_area_geometry.shell_length_mm if wetted_area_geometry else None
        ),
        elevation_mm=(
            wetted_area_geometry.elevation_mm if wetted_area_geometry else None
        ),
        head_type=wetted_area_geometry.head_type if wetted_area_geometry else None,
        base_exposed_pct=(
            wetted_area_geometry.base_exposed_pct if wetted_area_geometry else None
        ),
        tank_volume_m3=tank_volume_m3,
        relief_wetted_area_m2=effective_relief_in.wetted_area_m2,
        design_pressure_kpa=design_pressure_kpa,
        vacuum_pressure_kpa=vacuum_pressure_kpa,
        fire_heat_input_w=fire_heat_input_w,
        environment_factor=environment_factor,
        scenario=scenario,
        imperial_units=imperial_units,
        latent_heat_kj_kg=latent_heat_kj_kg,
        relieving_temp_c=relieving_temp_c,
        molecular_weight_g_mol=molecular_weight_g_mol,
        wetted_area_m2=area.wetted_area_m2 if area else None,
        shell_wetted_area_m2=area.shell_wetted_area_m2 if area else None,
        head_wetted_area_m2=area.head_wetted_area_m2 if area else None,
        wetted_to_9140_m2=area.wetted_to_9140_m2 if area else None,
        total_75pct_m2=area.total_75pct_m2 if area else None,
        sphere_55pct_m2=area.sphere_55pct_m2 if area else None,
        wetted_area_method=area.method if area else None,
        wetted_area_formula_ref=dict(area.formula_ref) if area else None,
        required_relief_rate_w=relief.required_relief_rate_w,
        required_relief_rate_m3_h=relief.required_relief_rate_m3_h,
        air_equivalent_nm3_h=relief.air_equivalent_nm3_h,
        scenario_used=relief.scenario_used,
        formula_used=relief.formula_used,
        imperial_conversion=relief.imperial_conversion,
        relief_formula_ref=dict(relief.formula_ref),
        input_json={
            "wetted_area": asdict(wetted_area_geometry) if wetted_area_geometry else None,
            "relief": asdict(effective_relief_in),
        },
        output_json=output_json,
    )
    return await _persist_new_record(
        session,
        record,
        model=Api2000EmergencyResult,
        pk_attr="api2000_emergency_id",
        constraint="uq_api2000_emergency_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FORMULA_VERSION_EMERGENCY,
    )


async def save_as1210_overpressure_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    relief: As1210ReliefInput,
    fire: FireCaseInput,
    capacity_basis: CapacityBasis = "max",
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> As1210OverpressureResult:
    """按入参重算 AS 1210/1797 超压并落库（sizing + 火灾工况 + 容量口径）。"""
    tag = _clean_tag(tag_number)
    res = calc_as1210_overpressure(relief, fire, capacity_basis=capacity_basis)
    r, fc = res.relief, res.fire_case
    record = As1210OverpressureResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        relief_mawp_kpa=relief.mawp_kpa,
        relief_tube_rupture_mass_kg_s=relief.tube_rupture_mass_kg_s,
        relief_control_valve_failure_mode=relief.control_valve_failure_mode,
        relief_fire_case_wetted_area_m2=relief.fire_case_wetted_area_m2,
        relief_as1210_pressure_factor=relief.as1210_pressure_factor,
        relief_scenario=relief.scenario,
        relief_environment_factor=relief.environment_factor,
        relief_delta_h_vap_kj_kg=relief.delta_h_vap_kj_kg,
        relief_use_xls_convention=relief.use_xls_convention,
        relief_fire_case_coefficient=relief.fire_case_coefficient,
        relief_fire_case_exponent=relief.fire_case_exponent,
        relief_fire_case_standard=relief.fire_case_standard,
        relief_imperial_units=relief.imperial_units,
        fire_wetted_area_m2=fire.wetted_area_m2,
        fire_latent_heat_kj_kg=fire.latent_heat_kj_kg,
        fire_environment_factor_F=fire.environment_factor_F,
        fire_case_standard=fire.fire_case_standard,
        fire_m_gas_stored_kg=fire.m_gas_stored_kg,
        fire_c_w_kj_per_m3_k=fire.c_w_kj_per_m3_k,
        fire_t_wall_m=fire.t_wall_m,
        fire_t_o_k=fire.t_o_k,
        fire_t_r_k=fire.t_r_k,
        fire_m_p_prime_kg_s=fire.m_p_prime_kg_s,
        relief_required_set_pressure_kpa=r.required_set_pressure_kpa,
        relief_required_relief_capacity_kg_s=r.required_relief_capacity_kg_s,
        relief_as_standard=r.as_standard,
        relief_pressure_factor=r.pressure_factor,
        relief_imperial_conversion=r.imperial_conversion,
        relief_formula_ref=dict(r.formula_ref),
        fire_case_required_mass_flow_kg_s=fc.required_mass_flow_kg_s,
        fire_case_formula_ref=dict(fc.formula_ref),
        capacity_basis=res.capacity_basis,
        selected_capacity_kg_s=res.selected_capacity_kg_s,
        input_json={
            "relief": asdict(relief),
            "fire": asdict(fire),
            "capacity_basis": capacity_basis,
        },
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=As1210OverpressureResult,
        pk_attr="as1210_overpressure_id",
        constraint="uq_as1210_overpressure_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FORMULA_VERSION_AS1210,
    )


async def list_psv_calc_results(
    session: AsyncSession,
    *,
    model: type[Any],
    project_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
) -> list[Any]:
    """按 project_id 列出某张 PSV 结果表（created_at 倒序分页）。"""
    stmt = (
        select(model)
        .where(model.project_id == project_id)
        .order_by(model.created_at.desc(), model.tag_number)
        .offset(skip)
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())


__all__ = [
    "PsvCalcPersistInputError",
    "PsvTagConflictError",
    "list_psv_calc_results",
    "save_api2000_emergency_result",
    "save_api2000_normal_venting_result",
    "save_api2000_wetted_area_result",
    "save_as1210_overpressure_result",
    "save_breathing_valve_result",
]
