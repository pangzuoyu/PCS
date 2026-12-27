"""P6-2 FLARE_SYS API：Task 20 header_sizing + Task 21 kod_sizing +
Task 22 stack_design + Task 23 flare_tip + flare_persist CRUD 端点。

端点：
- POST /api/v1/flare/header-sizing
    body: HeaderSizingRequest
    response: HeaderSizingResponse（API 521 §5.15.4 Mach 数法）
- POST /api/v1/flare/kod-sizing
    body: KodSizingRequest
    response: KodSizingResponse（API 521 §5.15.3 Souders-Brown + §5.15.5 Water Seal）
- POST /api/v1/flare/stack-design
    body: StackDesignRequest
    response: StackDesignResponse（API 521 §7.4.2.2 Stack Height + §7.4.2.3 Radiation + BEDD）
- POST /api/v1/flare/tip
    body: FlareTipRequest
    response: FlareTipResponse（API 521 §5.15.6 Flare Tip Velocity）
- POST   /api/v1/flare/results        创建 FlareSystemResult（201）
- GET    /api/v1/flare/results        列出 FlareSystemResult（分页）
- GET    /api/v1/flare/results/{id}   详情
- PATCH  /api/v1/flare/results/{id}   更新（仅 DRAFT/CHANGE_PENDING 可改）
- DELETE /api/v1/flare/results/{id}   软删除（→ OBSOLETE）

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
- 业务异常 → 走 core.errors.PcsError envelope
- 计算端点（header_sizing / kod_sizing / stack_design / tip）不写 DB；落库
  统一由 flare_persist endpoints 处理（Task 23 SPEC §3.2.3 P6-FLR-004）
"""
from __future__ import annotations

import math
import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import (
    RECORD_READ_ROLES,
    check_project_access_or_404,
    is_reviewer_only,
)
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.schemas.edit_conflict import BASELINE_FIELDS, ConflictEnvelope
from app.schemas.flare import (
    DispersionRequest,
    DispersionResponse,
    FlareAutoFillRequest,
    FlareAutoFillResponse,
    FlareResultCreateRequest,
    FlareResultListResponse,
    FlareResultResponse,
    FlareResultUpdateRequest,
    FlareTipRequest,
    FlareTipResponse,
    HeaderSizingRequest,
    HeaderSizingResponse,
    KodInfo,
    KodSizingRequest,
    KodSizingResponse,
    NoiseRequest,
    NoiseResponse,
    RadiationCheckInfo,
    StackDesignRequest,
    StackDesignResponse,
    StackHeightInfo,
    WaterSealInfo,
)
from app.services.edit_guard import check_conflict, record_edit_audit
from app.services.exceptions import PcsError
from app.services.flare.auto_fill import build_flare_auto_fill
from app.services.flare.dispersion_service import (
    DispersionInput,
    ExactDispersionInput,
    calc_dispersion,
    calc_exact_dispersion,
)
from app.services.flare.flare_persist_service import (  # P6-2 Task 23
    FlarePersistInputError,
    save_flare_result,
)
from app.services.flare.flare_persist_service import (
    get_flare_result as get_flare_result_service,
)
from app.services.flare.flare_persist_service import (
    list_flare_results as list_flare_results_service,
)
from app.services.flare.flare_persist_service import (
    soft_delete_flare_result as soft_delete_flare_result_service,
)
from app.services.flare.flare_persist_service import (
    update_flare_result as update_flare_result_service,
)
from app.services.flare.flare_tip import (  # P6-2 Task 23
    FlareTipInput,
    calc_flare_tip,
)
from app.services.flare.header_exact import HeaderExactInput, calc_header_exact
from app.services.flare.header_sizing import (
    HeaderSizingInput,
    calc_header_sizing,
)
from app.services.flare.kod_exact import KodExactInput, calc_kod_exact
from app.services.flare.kod_sizing import (  # P6-2 Task 21
    KodInput,
    WaterSealInput,
    calc_kod_sizing,
)
from app.services.flare.noise_service import (
    ExactFlareNoiseInput,
    FlareNoiseInput,
    calc_exact_flare_noise,
    calc_flare_noise,
)
from app.services.flare.stack_design import (  # P6-2 Task 22
    RadiationCheckInput,
    StackHeightInput,
    calc_radiation_check,
    calc_stack_height,
)
from app.services.flare.stack_radiation import (
    FlareStackExactInput,
    FlareTipExactInput,
    RadiationCaseInput,
    calc_flare_stack_exact,
    calc_flare_tip_exact,
)

router = APIRouter(prefix="/flare", tags=["flare"])


@router.post("/header-sizing", response_model=HeaderSizingResponse)
async def calculate_header_sizing(
    req: HeaderSizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HeaderSizingResponse:
    """Mach 数法 + 等温可压缩管流计算火炬总管直径（API 521 §5.15.4）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_header_exact(
                HeaderExactInput(
                    pipe_inner_diameter_mm=req.exact_pipe_inner_diameter_mm,
                    pipe_roughness_mm=req.exact_pipe_roughness_mm,
                    pipe_length_m=req.exact_pipe_length_m,
                    std_gas_flow_sm3_d=req.exact_std_gas_flow_sm3_d,
                    pressure_kpa_abs=req.exact_pressure_kpa_abs,
                    mw_kg_kmol=req.mw_kg_kmol,
                    gas_temperature_c=req.exact_gas_temperature_c,
                    gas_viscosity_cp=req.exact_gas_viscosity_cp,
                    specific_heat_ratio=req.exact_specific_heat_ratio,
                    pressure_mode=req.exact_pressure_mode,
                )
            )
            exact_payload = asdict(exact)
            diameter = req.exact_pipe_inner_diameter_mm / 1000.0
            area = exact.cross_section_area_m2
            mass_flux = (exact.mass_flow_kg_h / 3600.0) / area if area > 0 else 0.0
            mach = (
                exact.actual_velocity_inlet_m_s / exact.sonic_velocity_m_s
                if exact.sonic_velocity_m_s > 0 else 0.0
            )
            result = {
                "diameter_m": diameter,
                "area_m2": area,
                "actual_mach": mach,
                "mass_flux_kgs_m2": mass_flux,
                "velocity_m_s": exact.actual_velocity_inlet_m_s,
                "sound_speed_m_s": exact.sonic_velocity_m_s,
                "gas_density_kg_m3": exact.inlet_density_kg_m3,
                "formula_ref": exact.formula_ref,
            }
        else:
            result = calc_header_sizing(
                HeaderSizingInput(
                    relief_mass_flow_kgs=req.relief_mass_flow_kgs,
                    avg_temperature_k=req.avg_temperature_k,
                    avg_pressure_pa=req.avg_pressure_pa,
                    mw_kg_kmol=req.mw_kg_kmol,
                    specific_heat_ratio=req.specific_heat_ratio,
                    target_mach=req.target_mach,
                )
            )
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（header_sizing 是独立计算，落库由 Task 23 flare_persist 统一处理）
    del db  # 显式不使用 session（避免 pylint unused-argument）

    if req.calculation_mode == "exact":
        return HeaderSizingResponse(
            diameter_m=result["diameter_m"],
            area_m2=result["area_m2"],
            actual_mach=result["actual_mach"],
            mass_flux_kgs_m2=result["mass_flux_kgs_m2"],
            velocity_m_s=result["velocity_m_s"],
            sound_speed_m_s=result["sound_speed_m_s"],
            gas_density_kg_m3=result["gas_density_kg_m3"],
            formula_ref=result["formula_ref"],
            project_id=req.project_id,
            standard_profile_code=req.standard_profile_code,
            calculation_mode="exact",
            exact=exact_payload,
        )
    return HeaderSizingResponse(
        diameter_m=result.diameter_m,
        area_m2=result.area_m2,
        actual_mach=result.actual_mach,
        mass_flux_kgs_m2=result.mass_flux_kgs_m2,
        velocity_m_s=result.velocity_m_s,
        sound_speed_m_s=result.sound_speed_m_s,
        gas_density_kg_m3=result.gas_density_kg_m3,
        formula_ref=result.formula_ref,
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
    )


@router.post("/kod-sizing", response_model=KodSizingResponse)
async def calculate_kod_sizing(
    req: KodSizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> KodSizingResponse:
    """Souders-Brown KOD 直径 + Water Seal 液柱高度综合计算。

    按 API 521 §5.15.3（Souders-Brown 法 KOD 直径）+ §5.15.5（Water Seal
    液柱高度）综合调用。输入参数来自 Task 19（vapor mass flow）+ Task 20
    （header P/T）；不写 DB（落库由 Task 23 flare_persist 统一处理）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_kod_exact(
                KodExactInput(
                    liquid_mass_flow_kgh=req.exact_liquid_mass_flow_kgh,
                    liquid_density_kg_m3=req.liquid_density_kg_m3,
                    vapor_mass_flow_kgh=req.exact_vapor_mass_flow_kgh,
                    vapor_density_kg_m3=req.vapor_density_kg_m3,
                    vapor_viscosity_cp=req.exact_vapor_viscosity_cp,
                    droplet_diameter_micron=req.exact_droplet_diameter_micron,
                    vessel_diameter_m=req.exact_vessel_diameter_m,
                    vessel_length_m=req.exact_vessel_length_m,
                    vapor_passes=req.exact_vapor_passes,
                    slops_volume_m3=req.exact_slops_volume_m3,
                    liquid_holdup_min=req.exact_liquid_holdup_min,
                    drag_coefficient=req.exact_drag_coefficient,
                    gravity_m_s2=req.exact_gravity_m_s2,
                )
            )
            exact_payload = asdict(exact)
            if req.header_pressure_pa is not None and req.seal_pot_pressure_pa is not None:
                g = req.gravity_m_s2
                rho_w = req.water_density_kg_m3
                h_seal = max(0.0, (req.header_pressure_pa - req.seal_pot_pressure_pa) / (rho_w * g))
                h_design = h_seal * req.safety_factor + req.surge_pressure_pa / (rho_w * g)
                delta_p = (req.header_pressure_pa - req.seal_pot_pressure_pa) * req.safety_factor
                ws_ref = "API_521_§5.15.5"
            else:
                h_seal = h_design = delta_p = 0.0
                ws_ref = "exact 模式未提供水封压力参数"
            kod_out = KodInfo(
                diameter_m=exact.minimum_diameter_m,
                area_m2=exact.total_cross_section_area_m2,
                u_perm_m_s=exact.dropout_velocity_m_s,
                u_actual_m_s=exact.vapor_velocity_m_s,
                limit_ratio=(
                    exact.vapor_velocity_m_s / exact.dropout_velocity_m_s
                    if exact.dropout_velocity_m_s > 0 else 0.0
                ),
                formula_ref=exact.formula_ref,
            )
            water_out = WaterSealInfo(
                h_seal_m=h_seal, h_design_m=h_design,
                delta_pressure_pa=delta_p, formula_ref=ws_ref,
            )
            formula_ref = exact.formula_ref
        else:
            result = calc_kod_sizing(
                kod=KodInput(
                    vapor_mass_flow_kgs=req.vapor_mass_flow_kgs,
                    vapor_density_kg_m3=req.vapor_density_kg_m3,
                    liquid_density_kg_m3=req.liquid_density_kg_m3,
                    k_sb_m_s=req.k_sb_m_s,
                ),
                water=WaterSealInput(
                    header_pressure_pa=req.header_pressure_pa,
                    seal_pot_pressure_pa=req.seal_pot_pressure_pa,
                    water_density_kg_m3=req.water_density_kg_m3,
                    gravity_m_s2=req.gravity_m_s2,
                    safety_factor=req.safety_factor,
                    surge_pressure_pa=req.surge_pressure_pa,
                ),
            )
            kod_out = KodInfo(
                diameter_m=result.kod.diameter_m,
                area_m2=result.kod.area_m2,
                u_perm_m_s=result.kod.u_perm_m_s,
                u_actual_m_s=result.kod.u_actual_m_s,
                limit_ratio=result.kod.limit_ratio,
                formula_ref=result.kod.formula_ref,
            )
            water_out = WaterSealInfo(
                h_seal_m=result.water_seal.h_seal_m,
                h_design_m=result.water_seal.h_design_m,
                delta_pressure_pa=result.water_seal.delta_pressure_pa,
                formula_ref=result.water_seal.formula_ref,
            )
            formula_ref = result.formula_ref
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（kod_sizing 是独立计算，落库由 Task 23 flare_persist 统一处理）
    del db  # 显式不使用 session（避免 pylint unused-argument）

    return KodSizingResponse(
        kod=kod_out,
        water_seal=water_out,
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
        formula_ref=formula_ref,
        calculation_mode=req.calculation_mode,
        exact=exact_payload,
    )


@router.post("/stack-design", response_model=StackDesignResponse)
async def calculate_stack_design(
    req: StackDesignRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StackDesignResponse:
    """API 521 §7.4.2.2 火炬高度 + §7.4.2.3 地面辐射 + BEDD 限值校验综合端点。

    接力实现要点：
    1. endpoint 内**先单独调** ``calc_stack_height`` 拿到真实 h_stack_m
       （不能用占位 0.0；辐射计算的 h_stack 接力必须用 stack_height 的实际结果）
    2. 用真实 h_stack_m 构造 ``RadiationCheckInput`` 再调 ``calc_radiation_check``
    3. 综合 stack_height + radiation 子结果返回

    输入来自 Task 19（Q_total）+ Task 20（header 几何）；不写 DB（落库由
    Task 23 flare_persist 统一处理）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_flare_stack_exact(
                FlareStackExactInput(
                    flow_sm3_h=req.exact_flow_sm3_h,
                    mw_kg_kmol=req.exact_mw_kg_kmol,
                    flowing_temp_c=req.exact_flowing_temp_c,
                    air_temp_c=req.exact_air_temp_c,
                    lel_vol_pct=req.exact_lel_vol_pct,
                    hvn_mj_sm3=req.exact_hvn_mj_sm3,
                    specific_heat_ratio=req.exact_specific_heat_ratio,
                    tip_pressure_kpa_abs=req.exact_tip_pressure_kpa_abs,
                    wind_speed_kmh=req.exact_wind_speed_kmh,
                    mach=req.exact_mach,
                    fraction_radiated=req.exact_fraction_radiated,
                    transmissivity=req.exact_transmissivity,
                    radiation_cases=tuple(
                        RadiationCaseInput(
                            max_allowable_radiation_kw_m2=float(c["max_allowable_radiation_kw_m2"]),
                            solar_radiation_kw_m2=float(c.get("solar_radiation_kw_m2", 0.0)),
                            horizontal_distance_m=(
                                float(c["horizontal_distance_m"])
                                if c.get("horizontal_distance_m") is not None else None
                            ),
                            name=str(c.get("name", f"case-{i + 1}")),
                        )
                        for i, c in enumerate(req.exact_radiation_cases or [])
                    ),
                )
            )
            exact_payload = asdict(exact)
            case = exact.cases[0]
            h_stack = exact.required_stack_height_m
            flame_center_h = h_stack + exact.flame_center_vertical_m
            dx = case.horizontal_distance_m - exact.flame_center_horizontal_m
            slant = math.sqrt(dx * dx + flame_center_h * flame_center_h)
            flux_kw = (
                req.exact_transmissivity * req.exact_fraction_radiated
                * exact.heat_release_kw / (4.0 * math.pi * slant * slant)
                if slant > 0 else 0.0
            )
            stack_out = StackHeightInfo(
                h_stack_m=h_stack,
                h_effective_m=h_stack,
                buoyancy_rise_m=exact.flame_center_vertical_m,
                dispersion_factor=1.0,
                formula_ref=exact.formula_ref,
            )
            radiation_out = RadiationCheckInfo(
                q_at_receptor_w_m2=flux_kw * 1000.0,
                q_at_receptor_kw_m2=flux_kw,
                bedd_compliant=flux_kw <= case.max_allowable_radiation_kw_m2,
                bedd_limit_kw_m2=case.max_allowable_radiation_kw_m2,
                flame_center_height_m=flame_center_h,
                slant_distance_m=slant,
                formula_ref=exact.formula_ref,
            )
            formula_ref = exact.formula_ref
        else:
            # ── 接力 step 1: 先调 stack_height 拿真实 h_stack_m ──
            stack_r = calc_stack_height(
                StackHeightInput(
                    total_heat_release_mw=req.total_heat_release_mw,
                    stability_class=req.stability_class,
                    h_min_engineering_m=req.h_min_engineering_m,
                    wind_speed_m_s=req.wind_speed_m_s,
                )
            )
            # ── 接力 step 2: 用真实 h_stack_m 串入 radiation_check ──
            radiation_r = calc_radiation_check(
                RadiationCheckInput(
                    q_radiated_mw=req.q_radiated_mw,
                    h_stack_m=stack_r.h_stack_m,  # 接力：真实高度（非占位 0.0）
                    receptor_distance_m=req.receptor_distance_m,
                    flame_height_m=req.flame_height_m,
                    tilt_angle_deg=req.tilt_angle_deg,
                    bedd_limit_kw_m2=req.bedd_limit_kw_m2,
                )
            )
            stack_out = StackHeightInfo(
                h_stack_m=stack_r.h_stack_m,
                h_effective_m=stack_r.h_effective_m,
                buoyancy_rise_m=stack_r.buoyancy_rise_m,
                dispersion_factor=stack_r.dispersion_factor,
                formula_ref=stack_r.formula_ref,
            )
            radiation_out = RadiationCheckInfo(
                q_at_receptor_w_m2=radiation_r.q_at_receptor_w_m2,
                q_at_receptor_kw_m2=radiation_r.q_at_receptor_kw_m2,
                bedd_compliant=radiation_r.bedd_compliant,
                bedd_limit_kw_m2=radiation_r.bedd_limit_kw_m2,
                flame_center_height_m=radiation_r.flame_center_height_m,
                slant_distance_m=radiation_r.slant_distance_m,
                formula_ref=radiation_r.formula_ref,
            )
            formula_ref = "API_521_§7.4.2.2+§7.4.2.3"
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（stack_design 是独立计算，落库由 Task 23 flare_persist 统一处理）
    del db  # 显式不使用 session（避免 pylint unused-argument）

    return StackDesignResponse(
        stack_height=stack_out,
        radiation=radiation_out,
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
        formula_ref=formula_ref,
        calculation_mode=req.calculation_mode,
        exact=exact_payload,
    )


# ───────────────────────────── Task 23 flare_tip ──────────────────────────────


@router.post("/tip", response_model=FlareTipResponse)
async def calculate_flare_tip(
    req: FlareTipRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FlareTipResponse:
    """API 521 §5.15.6 火炬尖端速度 + Mach 数计算。

    复用 Task 20 header_sizing 的等温声速 / 理想气体密度公式，按尖端工况
    （header 出口 P/T）计算 tip 点速度与马赫数。本接口纯计算不写 DB（落库
    由 Task 23 flare_persist 统一处理）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_flare_tip_exact(
                FlareTipExactInput(
                    flow_sm3_h=req.exact_flow_sm3_h,
                    mw_kg_kmol=req.mw_kg_kmol,
                    flowing_temp_c=req.exact_flowing_temp_c,
                    air_temp_c=req.exact_air_temp_c,
                    lel_vol_pct=req.exact_lel_vol_pct,
                    specific_heat_ratio=req.exact_specific_heat_ratio,
                    tip_pressure_kpa_abs=req.exact_tip_pressure_kpa_abs,
                    wind_speed_kmh=req.exact_wind_speed_kmh,
                    mach=req.exact_mach,
                )
            )
            exact_payload = asdict(exact)
            area = math.pi * exact.tip_diameter_m ** 2 / 4.0
            t_k = req.exact_flowing_temp_c + 273.0
            rho = (
                req.exact_tip_pressure_kpa_abs * 1000.0 * req.mw_kg_kmol
                / (8314.0 * t_k)
            )
            result = {
                "tip_diameter_m": exact.tip_diameter_m,
                "tip_area_m2": area,
                "tip_velocity_m_s": exact.jet_velocity_m_s,
                "actual_mach": req.exact_mach,
                "sound_speed_m_s": exact.sonic_velocity_m_s,
                "gas_density_kg_m3": rho,
                "mass_flux_kgs_m2": (exact.mass_flow_kg_h / 3600.0) / area if area > 0 else 0.0,
                "formula_ref": exact.formula_ref,
            }
        else:
            result = calc_flare_tip(
                FlareTipInput(
                    header_diameter_m=req.header_diameter_m,
                    mw_kg_kmol=req.mw_kg_kmol,
                    tip_temperature_k=req.tip_temperature_k,
                    tip_pressure_pa=req.tip_pressure_pa,
                    specific_heat_ratio=req.specific_heat_ratio,
                    target_mach=req.target_mach,
                )
            )
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（tip 是纯计算，落库由 flare_persist 统一处理）
    del db

    if req.calculation_mode == "exact":
        return FlareTipResponse(
            tip_diameter_m=result["tip_diameter_m"],
            tip_area_m2=result["tip_area_m2"],
            tip_velocity_m_s=result["tip_velocity_m_s"],
            actual_mach=result["actual_mach"],
            sound_speed_m_s=result["sound_speed_m_s"],
            gas_density_kg_m3=result["gas_density_kg_m3"],
            mass_flux_kgs_m2=result["mass_flux_kgs_m2"],
            project_id=req.project_id,
            standard_profile_code=req.standard_profile_code,
            formula_ref=result["formula_ref"],
            calculation_mode="exact",
            exact=exact_payload,
        )
    return FlareTipResponse(
        tip_diameter_m=result.tip_diameter_m,
        tip_area_m2=result.tip_area_m2,
        tip_velocity_m_s=result.tip_velocity_m_s,
        actual_mach=result.actual_mach,
        sound_speed_m_s=result.sound_speed_m_s,
        gas_density_kg_m3=result.gas_density_kg_m3,
        mass_flux_kgs_m2=result.mass_flux_kgs_m2,
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
        formula_ref=result.formula_ref,
    )


@router.post("/dispersion", response_model=DispersionResponse)
async def calculate_dispersion(
    req: DispersionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DispersionResponse:
    """扩散计算（legacy 高斯点源 / exact WS-CA-PR-026）。纯计算不写 DB。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=list(user.roles),
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_exact_dispersion(
                ExactDispersionInput(
                    atmospheric_pressure_mbar=req.exact_atmospheric_pressure_mbar,
                    ambient_temperature_c=req.exact_ambient_temperature_c,
                    stack_temperature_c=req.exact_stack_temperature_c,
                    molecular_weight_kg_kmol=req.molecular_weight_kg_kmol,
                    emission_rate_kg_s=req.exact_emission_rate_kg_s,
                    stack_diameter_m=req.exact_stack_diameter_m,
                    wind_speed_m_s=req.exact_wind_speed_m_s,
                    stack_height_m=req.exact_stack_height_m,
                    stability_class=req.exact_stability_class,
                    downwind_distance_m=req.exact_downwind_distance_m,
                    crosswind_distance_m=req.exact_crosswind_distance_m,
                    vertical_distance_m=req.exact_vertical_distance_m,
                )
            )
            exact_payload = asdict(exact)
            return DispersionResponse(
                project_id=req.project_id,
                standard_profile_code=req.standard_profile_code,
                calculation_mode="exact",
                formula_ref=exact.formula_ref,
                exact=exact_payload,
            )
        legacy = calc_dispersion(
            DispersionInput(
                gas_release_rate_kg_s=req.gas_release_rate_kg_s,
                molecular_weight_kg_kmol=req.molecular_weight_kg_kmol,
                release_height_m=req.release_height_m,
                wind_speed_m_s=req.wind_speed_m_s,
                pasquill_stability_class=req.pasquill_stability_class,
                ambient_temperature_k=req.ambient_temperature_k,
                downwind_distance_m=req.downwind_distance_m,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    del db
    return DispersionResponse(
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
        calculation_mode="legacy",
        formula_ref="API_521_§5.15+Briggs_1973",
        formula_refs=legacy.formula_ref,
        centerline_conc_mol_m3=legacy.centerline_conc_mol_m3,
        sigma_y_m=legacy.sigma_y_m,
        sigma_z_m=legacy.sigma_z_m,
        heat_intensity_kw_m2=legacy.heat_intensity_kw_m2,
        r_injury_m=legacy.r_injury_m,
        r_lethality_m=legacy.r_lethality_m,
        pasquill_stability_used=legacy.pasquill_stability_used,
    )


@router.post("/noise", response_model=NoiseResponse)
async def calculate_noise(
    req: NoiseRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> NoiseResponse:
    """噪声计算（legacy API 521 §6.4 / exact WS-CA-PR-033）。纯计算不写 DB。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=list(user.roles),
    )
    exact_payload: dict | None = None
    try:
        if req.calculation_mode == "exact":
            exact = calc_exact_flare_noise(
                ExactFlareNoiseInput(
                    flare_height_ft=req.exact_flare_height_ft,
                    receiver_distance_ft=req.exact_receiver_distance_ft,
                    flare_gas_flow_mmscfd=req.exact_flare_gas_flow_mmscfd,
                    lhv_btu_scf=req.exact_lhv_btu_scf,
                    flare_gas_mass_lbm_h=req.exact_flare_gas_mass_lbm_h,
                    lhv_btu_lbm=req.exact_lhv_btu_lbm,
                    thermoacoustic_efficiency=req.exact_thermoacoustic_efficiency,
                    low_freq_falloff_db_oct=req.exact_low_freq_falloff_db_oct,
                    high_freq_falloff_db_oct=req.exact_high_freq_falloff_db_oct,
                )
            )
            exact_payload = asdict(exact)
            return NoiseResponse(
                project_id=req.project_id,
                standard_profile_code=req.standard_profile_code,
                calculation_mode="exact",
                formula_ref=exact.formula_ref,
                sound_pressure_level_dbA=exact.sound_pressure_level_dbA,
                exact=exact_payload,
            )
        legacy = calc_flare_noise(
            FlareNoiseInput(
                flame_power_kw=req.flame_power_kw,
                receiver_distance_m=req.receiver_distance_m,
                frequency_hz=req.frequency_hz,
                atmospheric_absorption_db_per_km=req.atmospheric_absorption_db_per_km,
                directivity_factor_db=req.directivity_factor_db,
                event_duration_min=req.event_duration_min,
                n_events_per_24h=req.n_events_per_24h,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    del db
    return NoiseResponse(
        project_id=req.project_id,
        standard_profile_code=req.standard_profile_code,
        calculation_mode="legacy",
        formula_ref="API_521_§6.4+ISO_9613-2",
        formula_refs=legacy.formula_ref,
        sound_pressure_level_dbA=legacy.sound_pressure_level_dbA,
        leq_24h_dbA=legacy.leq_24h_dbA,
        flame_power_kw_used=legacy.flame_power_kw_used,
        directivity_factor_db_used=legacy.directivity_factor_db_used,
    )


@router.post("/auto-fill", response_model=FlareAutoFillResponse)
async def flare_auto_fill(
    req: FlareAutoFillRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FlareAutoFillResponse:
    """从 BEDD / 物流 / 热值 / 安全数据自动填充火炬计算输入。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=list(user.roles),
    )
    try:
        data = await build_flare_auto_fill(db, req.project_id, req.stream_id)
    except PcsError as e:
        raise _to_http(e) from e
    return FlareAutoFillResponse(**data)


# ───────────────────────────── Task 23 flare_persist CRUD ──────────────────────


@router.post("/results", response_model=FlareResultResponse, status_code=201)
async def create_flare_result(
    req: FlareResultCreateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FlareResultResponse:
    """创建 FlareSystemResult 行（POST → 201）。

    save_flare_result service 层自动 final record_hash（ADR-0028 §决策 4），
    返回创建后的完整 FlareSystemResult 行。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )
    # 字符串 sign_status → enum（非法字面 → 422 PcsError envelope）
    try:
        sign_status_enum = RecordSignStatus9(req.sign_status)
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="FLARE_RESULT_SIGN_STATUS_INVALID",
                message=f"sign_status={req.sign_status!r} 非法：{e}",
                status=422,
            )
        ) from e
    # 业务 payload：排除溯源 / mixin 必填（已拆为 save_flare_result 显式 kwarg）
    # dump 用 field names（不用 by_alias=True）—— pass_ 字段需映射成 Python
    # 属性名 save_flare_result 才能匹配 _FLARESYSTEM_BUSINESS_FIELDS 白名单
    payload = req.model_dump(
        exclude={
            "project_id",
            "workspace_id",
            "tag_number",
            "standard_profile_code",
            "calc_type",
            "sign_status",
        },
    )
    actor_id = getattr(user, "id", None) or getattr(user, "user_id", None)
    try:
        record = await save_flare_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            standard_profile_code=req.standard_profile_code,
            calc_type=req.calc_type,
            sign_status=sign_status_enum,
            payload=payload,
            created_by=actor_id,
        )
    except FlarePersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e

    return FlareResultResponse.model_validate(record, from_attributes=True)


@router.get("/results", response_model=FlareResultListResponse)
async def list_flare_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    standard_profile_code: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> FlareResultListResponse:
    """按 project_id 列出 FlareSystemResult（GET list，分页）。

    默认 sign_status filter = (DRAFT, CHECKED) — 排除 OBSOLETE 等门禁态；
    仅校对/审核角色只返回待审核（IN_APPROVAL）。
    ACL：记录只读角色
    """
    require_roles(user, *RECORD_READ_ROLES)
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    records = await list_flare_results_service(
        db,
        project_id=project_id,
        standard_profile_code=standard_profile_code,
        sign_status_filter=(
            (RecordSignStatus9.IN_APPROVAL,) if is_reviewer_only(user) else (
                RecordSignStatus9.DRAFT, RecordSignStatus9.CHECKED
            )
        ),
        limit=limit,
        offset=offset,
    )
    items = [
        FlareResultResponse.model_validate(r, from_attributes=True) for r in records
    ]
    return FlareResultListResponse(
        items=items, total=len(items), limit=limit, offset=offset
    )


@router.get("/results/{record_id}", response_model=FlareResultResponse)
async def get_flare_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> FlareResultResponse:
    """按 id 取 FlareSystemResult（GET detail）。

    ACL：记录只读角色；仅校对/审核角色只能看待审核（IN_APPROVAL）。
    """
    require_roles(user, *RECORD_READ_ROLES)
    actor_roles_list = list(user.roles)
    record = await get_flare_result_service(db, record_id=record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")
    # BLOCKER-3 P7-7+: record 级守卫 (SYSTEM_ADMIN bypass)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="FlareSystemResult not found",
    )
    if is_reviewer_only(user) and record.sign_status != RecordSignStatus9.IN_APPROVAL:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")
    return FlareResultResponse.model_validate(record, from_attributes=True)


@router.patch(
    "/results/{record_id}",
    response_model=FlareResultResponse,
    responses={
        409: {
            "model": ConflictEnvelope,
            "description": (
                "编辑冲突（ADR-0048 §⑦）：冲突对象在 `detail.conflict`；"
                "前端按 `basis` 三值分流（SPEC §6.21 P9A-LCK-006）"
            ),
        }
    },
)
async def update_flare_result(
    record_id: uuid.UUID,
    req: FlareResultUpdateRequest,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> FlareResultResponse:
    """更新 FlareSystemResult 业务字段（PATCH；仅 DRAFT/CHANGE_PENDING 可改）。

    CHECKED / IN_APPROVAL / REVERSAL_PENDING 等锁定态拒绝更新（避免评审中
    数据漂移）。project_id 由 ACL 在 Phase 后续 PATCH 透传；本批次为
    None（service 层不强制隔离）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    actor_roles_list = list(user.roles)
    # ⚠️ **先鉴权，再保存**（2026-10-20 P9A-4 D2 修）。
    # 原先是「保存之后才鉴权」⇒ 无权者能改到**别人项目**的记录
    # （service 取记录时**不带 project_id** ⇒ 那一步没有任何隔离），
    # 鉴权只把**响应**变成 404 —— 行已经改了。
    # ⚠️ 顺带修：D2 的 409 响应带**持锁人身份**（user_id + acquired_at），
    # 若它在鉴权之前，无权者就能问出「谁在改这条记录」⇒ 顺序必须鉴权在前。
    from sqlalchemy import select as _sa_select

    from app.models.calc import FlareSystemResult
    pre_record = (await db.execute(
        _sa_select(FlareSystemResult).where(FlareSystemResult.flare_id == record_id)
    )).scalar_one_or_none()
    if pre_record is None:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=pre_record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="FlareSystemResult not found",
    )
    # P9A-4 D2：并发基线检查（ADR-0048 §⑥）—— 冲突 ⇒ 409，**不保存、不写审计**
    conflict = await check_conflict(
        db,
        record_type="FlareSystemResult",
        record_id=record_id,
        expected_hash=req.expected_hash,
        expected_updated_at=req.expected_updated_at,
    )
    if conflict.conflict is not None:
        raise CorePcsError(
            code="RECORD_EDIT_CONFLICT",
            message="该记录无法安全保存，请刷新后重新编辑",
            status=409,
            detail={"conflict": conflict.conflict.model_dump(mode="json")},
        )
    payload = req.model_dump(exclude_unset=True, exclude=BASELINE_FIELDS)
    try:
        record = await update_flare_result_service(
            db,
            record_id=record_id,
            project_id=None,
            payload=payload,
        )
    except FlarePersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e
    if record is None:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")
    # 编辑审计（ADR-0048 §⑦）：changed_fields = **字段名列表**（不含值）
    await record_edit_audit(
        db,
        record_type="FlareSystemResult",
        record_id=record_id,
        user_id=user.user_id,
        changed_fields=sorted(payload.keys()),
        overwrote_stale_baseline=conflict.overwrote_stale_baseline,
    )
    await db.commit()
    return FlareResultResponse.model_validate(record, from_attributes=True)


@router.delete("/results/{record_id}", status_code=204)
async def delete_flare_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> None:
    """软删除 FlareSystemResult（DELETE → sign_status=OBSOLETE）。

    软删而非物理删除（SPEC §3.2.3 P6-FLR-004 审计要求）；记录不再被
    list 默认过滤（DRAFT/CHECKED filter）展示。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    actor_roles_list = list(user.roles)
    # BLOCKER-3 P7-7+: 先 fetch 拿 project_id 再 guard
    pre_record = await get_flare_result_service(db, record_id=record_id)
    if pre_record is None:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=pre_record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="FlareSystemResult not found",
    )
    ok = await soft_delete_flare_result_service(
        db, record_id=record_id, project_id=None
    )
    if not ok:
        raise HTTPException(status_code=404, detail="FlareSystemResult not found")


__all__ = ["router"]