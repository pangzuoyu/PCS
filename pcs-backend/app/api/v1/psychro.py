"""P6-2 PSYCHRO API：Task 26 6 calc endpoints + psychro_persist CRUD endpoints。

端点（SPEC §3.2.5 P6-PSY-001 + §3.2.3 P6-FLR-004）：
- POST /api/v1/psychro/humidity-ratio
    body: HumidityRatioRequest
    response: HumidityRatioResponse（§3.2.5 P6-PSY-001 子项 1）
- POST /api/v1/psychro/dew-point
    body: DewPointRequest
    response: DewPointResponse（§3.2.5 子项 2）
- POST /api/v1/psychro/wet-bulb
    body: WetBulbRequest
    response: WetBulbResponse（§3.2.5 子项 3）
- POST /api/v1/psychro/enthalpy
    body: EnthalpyRequest
    response: EnthalpyResponse（§3.2.5 子项 4）
- POST /api/v1/psychro/specific-volume
    body: SpecificVolumeRequest
    response: SpecificVolumeResponse（§3.2.5 子项 5）
- POST /api/v1/psychro/cooling-coil
    body: CoolingCoilRequest
    response: CoolingCoilResponse（§3.2.5 子项 6）
- POST /api/v1/psychro/saturation-water-content/calculate
    body: SaturationWaterContentRequest
    response: SaturationWaterContentResponse（§3.2.5 子项 7 — P6-4 Task 4 C-17）
- POST   /api/v1/psychro/results        创建 PsychroResult（201）
- GET    /api/v1/psychro/results        列出（分页，DRAFT/CHECKED filter）
- GET    /api/v1/psychro/results/{id}   详情
- PATCH  /api/v1/psychro/results/{id}   更新（仅 DRAFT/CHANGE_PENDING 可改）
- DELETE /api/v1/psychro/results/{id}   软删除（→ OBSOLETE）

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（11 endpoints 统一）
- 业务异常 → 走 core.errors.PcsError envelope
- **6 个 calc endpoint 直调 chedl_wrapper 6 函数**
  （ADR-0030 V1.2 G-02 锁定包装层；禁止 endpoint 内重新包装 CoolProp）
- 计算端点（humidity-ratio / dew-point / wet-bulb / enthalpy / specific-volume
  / cooling-coil）不写 DB；落库统一由 psychro_persist endpoints 处理
  （SPEC §3.2.3 P6-FLR-004 镜像 Task 25）
"""
from __future__ import annotations

import uuid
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
from app.schemas.psychro import (
    CoolingCoilRequest,
    CoolingCoilResponse,
    DewPointRequest,
    DewPointResponse,
    EnthalpyRequest,
    EnthalpyResponse,
    GlycolDehydrationRequest,
    GlycolDehydrationResponse,
    HumidityRatioRequest,
    HumidityRatioResponse,
    HydrateInhibitionInverseRequest,
    HydrateInhibitionInverseResponse,
    NaturalGasWaterContentRequest,
    NaturalGasWaterContentResponse,
    PsychroResultCreateRequest,
    PsychroResultListResponse,
    PsychroResultResponse,
    PsychroResultUpdateRequest,
    SaturationWaterContentRequest,
    SaturationWaterContentResponse,
    SpecificVolumeRequest,
    SpecificVolumeResponse,
    WetBulbRequest,
    WetBulbResponse,
)
from app.services.atmosphere import resolve_atmosphere_basis  # 批 O · TODO-268
from app.services.chedl_wrapper import (  # P6-2 Task 26 — 6 calc 包装函数
    humid_air_coil_delta_h,
    humid_air_dew_point,
    humid_air_enthalpy,
    humid_air_humidity_ratio,
    humid_air_specific_volume,
    humid_air_wet_bulb,
)
from app.services.edit_guard import check_conflict, record_edit_audit
from app.services.exceptions import PcsError
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA  # 批 O · TODO-268
from app.services.psychro import (  # P6-4 Task 4 (C-17) — 饱和水含量 service
    GlycolDehydrationInput,
    HydrateInhibitionInverseInput,
    NaturalGasWaterContentInput,
    SaturationWaterContentInput,
    calc_glycol_dehydration,
    calc_hydrate_inhibition_inverse,
    calc_natural_gas_water_content,
    calc_saturation_water_content,
)
from app.services.psychro.psychro_persist_service import (  # P6-2 Task 26
    PsychroPersistInputError,
    save_psychro_result,
)
from app.services.psychro.psychro_persist_service import (
    get_psychro_result as get_psychro_result_service,
)
from app.services.psychro.psychro_persist_service import (
    list_psychro_results as list_psychro_results_service,
)
from app.services.psychro.psychro_persist_service import (
    soft_delete_psychro_result as soft_delete_psychro_result_service,
)
from app.services.psychro.psychro_persist_service import (
    update_psychro_result as update_psychro_result_service,
)

router = APIRouter(prefix="/psychro", tags=["psychro"])

# 公式溯源标记（5 单点 calc 公共前缀 + 1 cooling-coil 独立）
_FORMULA_REF_BASIC = "ASHRAE_RP-1845_CoolProp"
_FORMULA_REF_COIL = "ASHRAE_HF2021_§1.2"

# Celsius → Kelvin 偏移（chedl_wrapper 6 函数输入约定 K）
_C_TO_K = 273.15


# ============================================================================
# 6 calc endpoints（直调 chedl_wrapper 6 函数；不写 DB）
# ============================================================================


@router.post("/humidity-ratio", response_model=HumidityRatioResponse)
async def calc_humidity_ratio(
    req: HumidityRatioRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HumidityRatioResponse:
    """湿度比 W（§3.2.5 P6-PSY-001 子项 1；kg 水 / kg 干空气）。

    直调 ``chedl_wrapper.humid_air_humidity_ratio(T_K, RH, P_pa)``
    （ADR-0030 V1.2 G-02 包装层）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        w_kg_kg = humid_air_humidity_ratio(
            req.t_c + _C_TO_K, req.rh, req.p_pa
        )
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        # chedl_wrapper 校验失败（如 RH 越界）
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_HUMIDITY_RATIO_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    del db  # 计算端点不写 DB
    return HumidityRatioResponse(
        humidity_ratio_kg_kg=w_kg_kg,
        formula_ref=_FORMULA_REF_BASIC,
    )


@router.post("/dew-point", response_model=DewPointResponse)
async def calc_dew_point(
    req: DewPointRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DewPointResponse:
    """露点温度 D（§3.2.5 子项 2；°C）。

    chedl_wrapper 返回 K，本响应减 273.15 转 °C。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        d_k = humid_air_dew_point(req.t_c + _C_TO_K, req.rh, req.p_pa)
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_DEW_POINT_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    del db
    return DewPointResponse(
        dew_point_c=d_k - _C_TO_K,
        formula_ref=_FORMULA_REF_BASIC,
    )


@router.post("/wet-bulb", response_model=WetBulbResponse)
async def calc_wet_bulb(
    req: WetBulbRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WetBulbResponse:
    """湿球温度 B（§3.2.5 子项 3；°C）。

    chedl_wrapper 返回 K，本响应减 273.15 转 °C。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        b_k = humid_air_wet_bulb(req.t_c + _C_TO_K, req.rh, req.p_pa)
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_WET_BULB_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    del db
    return WetBulbResponse(
        wet_bulb_c=b_k - _C_TO_K,
        formula_ref=_FORMULA_REF_BASIC,
    )


@router.post("/enthalpy", response_model=EnthalpyResponse)
async def calc_enthalpy(
    req: EnthalpyRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EnthalpyResponse:
    """比焓 H（§3.2.5 子项 4；kJ/kg dry air）。

    chedl_wrapper 返回 J/kg，本响应 ÷1000 转 kJ/kg。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        h_j_kg = humid_air_enthalpy(req.t_c + _C_TO_K, req.rh, req.p_pa)
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_ENTHALPY_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    del db
    return EnthalpyResponse(
        enthalpy_kj_kg=h_j_kg / 1000.0,
        formula_ref=_FORMULA_REF_BASIC,
    )


@router.post("/specific-volume", response_model=SpecificVolumeResponse)
async def calc_specific_volume(
    req: SpecificVolumeRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SpecificVolumeResponse:
    """比容 V（§3.2.5 子项 5；m³/kg dry air）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        v_m3_kg = humid_air_specific_volume(
            req.t_c + _C_TO_K, req.rh, req.p_pa
        )
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_SPECIFIC_VOLUME_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    del db
    return SpecificVolumeResponse(
        specific_volume_m3_kg=v_m3_kg,
        formula_ref=_FORMULA_REF_BASIC,
    )


@router.post("/cooling-coil", response_model=CoolingCoilResponse)
async def calc_cooling_coil(
    req: CoolingCoilRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CoolingCoilResponse:
    """冷却盘管显热 + 潜热（§3.2.5 子项 6；kW）。

    计算链（直调 chedl_wrapper 两个函数，包装层未做单位换算）：

    1. ``humid_air_coil_delta_h(T1_K, rh1, T2_K, rh2, P_pa)`` →
       ``(Q_sensible_J_kg, Q_latent_J_kg)``（J/kg dry air）
    2. 取平均状态 (T_avg, RH_avg) →
       ``humid_air_specific_volume(T_avg_K, RH_avg, P_pa)`` → ``v_m3_kg``
       （用于推算 m_dot_kg_s = q_air_m3_s / v_m3_kg）
    3. 显热 kW = m_dot_kg_s × Q_sensible / 1000
       潜热 kW = m_dot_kg_s × Q_latent / 1000

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    t1_k = req.t1_c + _C_TO_K
    t2_k = req.t2_c + _C_TO_K
    rh_avg = 0.5 * (req.rh1 + req.rh2)
    t_avg_c = 0.5 * (req.t1_c + req.t2_c)
    try:
        q_sensible_j_kg, q_latent_j_kg = humid_air_coil_delta_h(
            t1_k, req.rh1, t2_k, req.rh2, req.p_pa
        )
        v_avg_m3_kg = humid_air_specific_volume(
            t_avg_c + _C_TO_K, rh_avg, req.p_pa
        )
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_COOLING_COIL_INPUT_ERROR",
                message=str(e),
                status=422,
            )
        ) from e

    if v_avg_m3_kg <= 0:
        raise _to_http(
            CorePcsError(
                code="PSYCHRO_COOLING_COIL_INVALID_SPECIFIC_VOLUME",
                message=(
                    f"average specific_volume 非正（v={v_avg_m3_kg}），"
                    "无法推算 m_dot"
                ),
                status=422,
            )
        )
    m_dot_kg_s = req.q_air_m3_s / v_avg_m3_kg
    sensible_kw = m_dot_kg_s * q_sensible_j_kg / 1000.0
    latent_kw = m_dot_kg_s * q_latent_j_kg / 1000.0

    del db
    return CoolingCoilResponse(
        sensible_heat_kw=sensible_kw,
        latent_heat_kw=latent_kw,
        formula_ref=_FORMULA_REF_COIL,
    )


@router.post(
    "/saturation-water-content/calculate",
    response_model=SaturationWaterContentResponse,
)
async def calc_saturation_water_content_endpoint(
    req: SaturationWaterContentRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SaturationWaterContentResponse:
    """饱和水含量 W_sat（§3.2.5 P6-PSY-001 §3.9.2 — P6-4 Task 4 C-17 显式水含量）。

    直调 ``calc_saturation_water_content`` service（service 内 RH=1.0 直调
    ``chedl_wrapper.humid_air_humidity_ratio``，不重复包装 CoolProp）：
    - 3 独立单位输出（kg/kg / mg/Sm³ / lb/MMscf）
    - ISO 18453 简式酸性气校正（CO2+H2S > 40 mol%）
    - 温压越界（T ∉ [-50, 100]°C 或 P > ~100 atm）→ WARNING + NaN
      （SPEC §3.2.5 "WARNING，不抛错"约定）
    - D14 lru_cache(maxsize=4096)（service 层；同 (T, P, composition) 缓存命中）

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN

    ⚠️ **批 O · TODO-268**：**基准大气压**的优先级 = **显式 `pressure_kpa` >
    项目 BEDD 气压 > 标准大气压 101325 Pa** ⇒ ⇒ ⇒ 响应回显
    `atmosphere_pa` + `atmosphere_source`（批 N 的教训：可审计的数据必须可见）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # ⚠️ **传了 project_id ⇒ 一律走项目守卫**（不因「显式气压优先」跳过）
    # ⇒ ⇒ ⇒ 否则本端点会变成**项目存在性探测器**（无权 ≠ 不存在必须同形）。
    if req.project_id is not None:
        await check_project_access_or_404(
            db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
        )
    # 基准大气压（显式 > 项目 BEDD > 标准大气压）
    if req.pressure_kpa is not None:
        atmosphere_pa = req.pressure_kpa * 1000.0
        atmosphere_source = "REQUEST"
    elif req.project_id is not None:
        atmosphere_pa, atmosphere_source = await resolve_atmosphere_basis(
            db, req.project_id
        )
    else:
        atmosphere_pa = STANDARD_ATMOSPHERE_PA
        atmosphere_source = "STANDARD"
    try:
        result = calc_saturation_water_content(
            SaturationWaterContentInput(
                temperature_c=req.temperature_c,
                pressure_kpa=atmosphere_pa / 1000.0,
                acidic_gas_composition=req.acidic_gas_composition or {},
                units=req.units,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    return SaturationWaterContentResponse(
        saturation_w_kg_kg=result.saturation_w_kg_kg,
        saturation_w_mg_sm3=result.saturation_w_mg_sm3,
        saturation_w_lb_per_mmscf=result.saturation_w_lb_per_mmscf,
        saturation_T_c=result.saturation_T_c,
        temperature_out_of_range=result.temperature_out_of_range,
        warning_message=result.warning_message,
        acidic_gas_correction_applied=result.acidic_gas_correction_applied,
        acidic_gas_correction_factor=result.acidic_gas_correction_factor,
        formula_ref=result.formula_ref,
        atmosphere_pa=atmosphere_pa,
        atmosphere_source=atmosphere_source,
    )


@router.post(
    "/natural-gas-water-content/calculate",
    response_model=NaturalGasWaterContentResponse,
)
async def calc_natural_gas_water_content_endpoint(
    req: NaturalGasWaterContentRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> NaturalGasWaterContentResponse:
    """天然气饱和水含量（对齐 WS-CA-PR-019 Behr/Kazim + GPSA 酸气项）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
    """
    del db
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_natural_gas_water_content(
            NaturalGasWaterContentInput(
                temperature_c=req.temperature_c,
                pressure_kpa=req.pressure_kpa,
                co2_mol_pct=req.co2_mol_pct,
                h2s_mol_pct=req.h2s_mol_pct,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e
    return NaturalGasWaterContentResponse(
        water_content_lb_per_mmscf_wet_gas=result.water_content_lb_per_mmscf_wet_gas,
        water_content_mg_per_sm3_wet_gas=result.water_content_mg_per_sm3_wet_gas,
        hydrocarbon_water_content_lb_per_mmscf=(
            result.hydrocarbon_water_content_lb_per_mmscf
        ),
        co2_water_content_lb_per_mmscf=result.co2_water_content_lb_per_mmscf,
        h2s_water_content_lb_per_mmscf=result.h2s_water_content_lb_per_mmscf,
        temperature_f=result.temperature_f,
        pressure_psia=result.pressure_psia,
        correlation=result.correlation,
        temperature_in_range=result.temperature_in_range,
        pressure_in_range=result.pressure_in_range,
        acid_gas_in_range=result.acid_gas_in_range,
        warnings=list(result.warnings),
        formula_ref=result.formula_ref,
    )


@router.post(
    "/hydrate-inhibition/inverse/calculate",
    response_model=HydrateInhibitionInverseResponse,
)
async def calc_hydrate_inhibition_inverse_endpoint(
    req: HydrateInhibitionInverseRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HydrateInhibitionInverseResponse:
    """水合物抑制剂反算（对齐 WS-CA-PR-020）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
    """
    del db
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_hydrate_inhibition_inverse(
            HydrateInhibitionInverseInput(
                required_depression_c=req.required_depression_c,
                free_water_flow_kg_hr=req.free_water_flow_kg_hr,
                hydrate_inhibitor_type=req.hydrate_inhibitor_type,
                inlet_inhibitor_concentration_wt_pct=(
                    req.inlet_inhibitor_concentration_wt_pct
                ),
                hammerschmidt_k_override=req.hammerschmidt_k_override,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e
    return HydrateInhibitionInverseResponse(
        required_depression_c=result.required_depression_c,
        hydrate_inhibitor_type=result.hydrate_inhibitor_type,
        hammerschmidt_k=result.hammerschmidt_k,
        inhibitor_mw=result.inhibitor_mw,
        hammerschmidt_inhibitor_wt_pct=(
            result.hammerschmidt_inhibitor_wt_pct
        ),
        nielsen_inhibitor_wt_pct=result.nielsen_inhibitor_wt_pct,
        selected_inhibitor_wt_pct=result.selected_inhibitor_wt_pct,
        selected_model=result.selected_model,
        inhibitor_injection_rate_kg_hr=(
            result.inhibitor_injection_rate_kg_hr
        ),
        inhibitor_injection_rate_lb_hr=(
            result.inhibitor_injection_rate_lb_hr
        ),
        inhibitor_injection_rate_gpd=result.inhibitor_injection_rate_gpd,
        free_water_flow_kg_hr=result.free_water_flow_kg_hr,
        total_solution_flow_kg_hr=result.total_solution_flow_kg_hr,
        solution_inhibitor_wt_pct=result.solution_inhibitor_wt_pct,
        formula_ref=result.formula_ref,
    )


# ============================================================================
# 8. P6-6A-6 (Ruling 5 closure, v4) POST /psychro/glycol-dehydration/calculate
# ============================================================================


@router.post(
    "/glycol-dehydration/calculate",
    response_model=GlycolDehydrationResponse,
)
async def calc_glycol_dehydration_endpoint(
    req: GlycolDehydrationRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> GlycolDehydrationResponse:
    """FULL 甘醇脱水系统（§3.9.1 — P6-6A-6 Ruling 5 closure, v4）。

    11 OUT_OF_SCOPE 字段 + 现有 7 字段 + dewpoint_unavailable_reason +
    acid_gas_corrected；TEG only（DEG v5.1 Ruling 5 FULL system 不支持，
    service 层抛 GlycolDehydrationError → 422）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_glycol_dehydration(
            GlycolDehydrationInput(
                gas_flow_mmscfd=req.gas_flow_mmscfd,
                inlet_water_content_lb_per_mmscf=req.inlet_water_content_lb_per_mmscf,
                outlet_water_content_lb_per_mmscf=req.outlet_water_content_lb_per_mmscf,
                glycol_type=req.glycol_type,
                contactor_tray_count=req.contactor_tray_count,
                glycol_circulation_rate_gpm=req.glycol_circulation_rate_gpm,
                relative_volatility=req.relative_volatility,
                imperial_units=req.imperial_units,
                temperature_f=req.temperature_f,
                pressure_psia=req.pressure_psia,
                lean_glycol_concentration=req.lean_glycol_concentration,
                vapour_space_ft=req.vapour_space_ft,
                sump_height_ft=req.sump_height_ft,
                hetp_ft=req.hetp_ft,
                approach_to_equilibrium_f=req.approach_to_equilibrium_f,
                flooding_c_sb=req.flooding_c_sb,  # v3
                co2_mol_pct=req.co2_mol_pct,  # v4
                h2s_mol_pct=req.h2s_mol_pct,  # v4
                reboiler_temperature_f=req.reboiler_temperature_f,  # P6-8 T5
                teg_circulation_rate_gal_lb=req.teg_circulation_rate_gal_lb,  # P6-8 T5
                glycol_entering_temperature_f=req.glycol_entering_temperature_f,  # XLS E58
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    del db  # 计算端点不写 DB
    return GlycolDehydrationResponse(
        dehydration_efficiency=result.dehydration_efficiency,
        n_tray_minimum=result.n_tray_minimum,
        is_tray_count_ok=result.is_tray_count_ok,
        teg_loss_gpd=result.teg_loss_gpd,
        contactor_diameter_in=result.contactor_diameter_in,
        imperial_conversion=result.imperial_conversion,
        formula_ref=result.formula_ref,
        water_dewpoint_f=result.water_dewpoint_f,
        adjusted_dewpoint_f=result.adjusted_dewpoint_f,
        lean_glycol_concentration=result.lean_glycol_concentration
        if result.lean_glycol_concentration is not None
        else req.lean_glycol_concentration,
        stripping_gas_scf_per_gal_teg=result.stripping_gas_scf_per_gal_teg,
        column_diameter_full_in=result.column_diameter_full_in,
        column_height_ft=result.column_height_ft
        if result.column_height_ft is not None
        else 0.0,
        number_of_transfer_units=result.number_of_transfer_units
        if result.number_of_transfer_units is not None
        else 0.0,
        mass_h2o_removed_lb_s=result.mass_h2o_removed_lb_s
        if result.mass_h2o_removed_lb_s is not None
        else 0.0,
        reboiler_duty_btu_hr=result.reboiler_duty_btu_hr,
        column_csa_ft2=result.column_csa_ft2,
        dewpoint_unavailable_reason=result.dewpoint_unavailable_reason,  # v3
        acid_gas_corrected=result.acid_gas_corrected,  # v4
        glycol_type=req.glycol_type,
        # P6-8 T5 — OPEN-P6-6A-6 集成 4 outputs + WARNING 字段
        reboiler_duty_kw=result.reboiler_duty_kw,
        stripping_gas_rate_scf_gal=result.stripping_gas_rate_scf_gal,
        lean_glycol_concentration_wt_pct=result.lean_glycol_concentration_wt_pct,
        warnings=list(result.warnings),
        teg_loss_unavailable_reason=result.teg_loss_unavailable_reason,
        column_diameter_full_unavailable_reason=(
            result.column_diameter_full_unavailable_reason
        ),
        reboiler_duty_unavailable_reason=result.reboiler_duty_unavailable_reason,
        stripping_gas_unavailable_reason=result.stripping_gas_unavailable_reason,
        lean_glycol_concentration_unavailable_reason=(
            result.lean_glycol_concentration_unavailable_reason
        ),
        deg_parameters_unverified=result.deg_parameters_unverified,
    )


# ============================================================================
# psychro_persist CRUD
# ============================================================================


@router.post("/results", response_model=PsychroResultResponse, status_code=201)
async def create_psychro_result(
    req: PsychroResultCreateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PsychroResultResponse:
    """创建 PsychroResult 行（POST → 201）。

    ``save_psychro_result`` service 层自动 final record_hash
    （ADR-0028 §决策 4），并自动从 ``get_coolprop_version()`` 兜底写入
    ``coolprop_version`` 字段（payload 缺时；SPEC §3.2.5 溯源要求）。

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
                code="PSYCHRO_RESULT_SIGN_STATUS_INVALID",
                message=f"sign_status={req.sign_status!r} 非法：{e}",
                status=422,
            )
        ) from e
    # 业务 payload：排除溯源 / mixin 必填（已拆为 save_psychro_result
    # 显式 kwarg）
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
        record = await save_psychro_result(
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
    except PsychroPersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e

    return PsychroResultResponse.model_validate(record, from_attributes=True)


@router.get("/results", response_model=PsychroResultListResponse)
async def list_psychro_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    standard_profile_code: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> PsychroResultListResponse:
    """按 project_id 列出 PsychroResult（GET list，分页）。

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
    records = await list_psychro_results_service(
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
        PsychroResultResponse.model_validate(r, from_attributes=True)
        for r in records
    ]
    return PsychroResultListResponse(
        items=items, total=len(items), limit=limit, offset=offset
    )


@router.get("/results/{record_id}", response_model=PsychroResultResponse)
async def get_psychro_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> PsychroResultResponse:
    """按 id 取 PsychroResult（GET detail）。

    ACL：记录只读角色；仅校对/审核角色只能看待审核（IN_APPROVAL）。
    """
    require_roles(user, *RECORD_READ_ROLES)
    actor_roles_list = list(user.roles)
    record = await get_psychro_result_service(db, record_id=record_id)
    if record is None:
        raise HTTPException(
            status_code=404, detail="PsychroResult not found"
        )
    # BLOCKER-3 P7-7+: record 级守卫 (SYSTEM_ADMIN bypass)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="PsychroResult not found",
    )
    if is_reviewer_only(user) and record.sign_status != RecordSignStatus9.IN_APPROVAL:
        raise HTTPException(status_code=404, detail="PsychroResult not found")
    return PsychroResultResponse.model_validate(record, from_attributes=True)


@router.patch(
    "/results/{record_id}",
    response_model=PsychroResultResponse,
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
async def update_psychro_result(
    record_id: uuid.UUID,
    req: PsychroResultUpdateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PsychroResultResponse:
    """更新 PsychroResult 业务字段（PATCH；仅 DRAFT/CHANGE_PENDING 可改）。

    CHECKED / IN_APPROVAL / REVERSAL_PENDING 等锁定态拒绝更新（避免
    评审中数据漂移）。project_id 由 ACL 在 Phase 后续 PATCH 透传；本
    批次为 None（service 层不强制隔离）。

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

    from app.models.calc import PsychroResult
    pre_record = (await db.execute(
        _sa_select(PsychroResult).where(PsychroResult.psychro_id == record_id)
    )).scalar_one_or_none()
    if pre_record is None:
        raise HTTPException(status_code=404, detail="PsychroResult not found")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=pre_record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="PsychroResult not found",
    )
    # P9A-4 D2：并发基线检查（ADR-0048 §⑥）—— 冲突 ⇒ 409，**不保存、不写审计**
    conflict = await check_conflict(
        db,
        record_type="PsychroResult",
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
        record = await update_psychro_result_service(
            db,
            record_id=record_id,
            project_id=None,
            payload=payload,
        )
    except PsychroPersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e
    if record is None:
        raise HTTPException(
            status_code=404, detail="PsychroResult not found"
        )
    # 编辑审计（ADR-0048 §⑦）：changed_fields = **字段名列表**（不含值）
    await record_edit_audit(
        db,
        record_type="PsychroResult",
        record_id=record_id,
        user_id=user.user_id,
        changed_fields=sorted(payload.keys()),
        overwrote_stale_baseline=conflict.overwrote_stale_baseline,
    )
    await db.commit()
    return PsychroResultResponse.model_validate(record, from_attributes=True)


@router.delete("/results/{record_id}", status_code=204)
async def delete_psychro_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> None:
    """软删除 PsychroResult（DELETE → sign_status=OBSOLETE）。

    软删而非物理删除（SPEC §3.2.3 P6-FLR-004 审计要求）；记录不再被
    list 默认过滤（DRAFT/CHECKED filter）展示。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    actor_roles_list = list(user.roles)
    # BLOCKER-3 P7-7+: 先 fetch 拿 project_id 再 guard
    pre_record = await get_psychro_result_service(db, record_id=record_id)
    if pre_record is None:
        raise HTTPException(
            status_code=404, detail="PsychroResult not found"
        )
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=pre_record.project_id,
        actor_roles=actor_roles_list,
        not_found_message="PsychroResult not found",
    )
    ok = await soft_delete_psychro_result_service(
        db, record_id=record_id, project_id=None
    )
    if not ok:
        raise HTTPException(
            status_code=404, detail="PsychroResult not found"
        )


__all__ = ["router"]
