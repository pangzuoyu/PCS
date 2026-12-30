"""PIPE 批 B 计算 API：12 入口 × (calculate / results / GET results) = 36 端点。

前缀 /api/v1/pipe；路由注册在 app/api/v1/__init__.py（``pipe_calc_router``）。
落库唯一收口 finalize_calc_record（经 pipe_calc_persist）。
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.models.calc import (
    Api14eErosionResult,
    Api14ePipeChainResult,
    Api14ePipeSizeResult,
    Api14ePressureDropResult,
    BeggsBrillHoldupResult,
    CunliffeSlugCatcherResult,
    EatonHoldupResult,
    LineSizingResult,
    LinkedLineSizingResult,
    SalamaVenkateshErosionResult,
    WallThicknessSeamlessResult,
    WallThicknessWeldedResult,
)
from app.schemas.pipe_calc import (
    Api14eErosionCalcResponse,
    Api14eErosionRequest,
    Api14eErosionResultListResponse,
    Api14eErosionResultResponse,
    Api14ePipeChainCalcResponse,
    Api14ePipeChainRequest,
    Api14ePipeChainResultListResponse,
    Api14ePipeChainResultResponse,
    Api14ePipeSizeCalcResponse,
    Api14ePipeSizeRequest,
    Api14ePipeSizeResultListResponse,
    Api14ePipeSizeResultResponse,
    Api14ePressureDropCalcResponse,
    Api14ePressureDropRequest,
    Api14ePressureDropResultListResponse,
    Api14ePressureDropResultResponse,
    BeggsBrillCalcResponse,
    BeggsBrillRequest,
    BeggsBrillResultListResponse,
    BeggsBrillResultResponse,
    CunliffeSlugCatcherCalcResponse,
    CunliffeSlugCatcherRequest,
    CunliffeSlugCatcherResultListResponse,
    CunliffeSlugCatcherResultResponse,
    EatonHoldupCalcResponse,
    EatonHoldupRequest,
    EatonHoldupResultListResponse,
    EatonHoldupResultResponse,
    LineSizingCalcResponse,
    LineSizingFields,
    LineSizingRequest,
    LineSizingResultListResponse,
    LineSizingResultResponse,
    LinkedLineSizingResultListResponse,
    LinkedLineSizingResultResponse,
    LinkedLinesRequest,
    SalamaVenkateshErosionCalcResponse,
    SalamaVenkateshErosionRequest,
    SalamaVenkateshErosionResultListResponse,
    SalamaVenkateshErosionResultResponse,
    WallThicknessSeamlessCalcResponse,
    WallThicknessSeamlessRequest,
    WallThicknessSeamlessResultListResponse,
    WallThicknessSeamlessResultResponse,
    WallThicknessWeldedCalcResponse,
    WallThicknessWeldedRequest,
    WallThicknessWeldedResultListResponse,
    WallThicknessWeldedResultResponse,
)
from app.services.exceptions import PcsError
from app.services.pipe._line_sizing.line_sizing import (
    LineSizingInput,
    calc_line_sizing,
    calc_linked_lines,
)
from app.services.pipe.eaton_cunliffe_service import (
    CunliffeSlugCatcherInput,
    EatonHoldupInput,
    calc_cunliffe_slug_catcher,
    calc_eaton_holdup,
)
from app.services.pipe.holdup_correlation import (
    BeggsBrillHoldupInput,
    calc_beggs_brill_holdup,
)
from app.services.pipe.pipe_calc_persist import (
    derive_wall_thickness,
    list_pipe_calc_results,
    save_api14e_erosion_result,
    save_api14e_pipe_chain_result,
    save_api14e_pipe_size_result,
    save_api14e_pressure_drop_result,
    save_beggs_brill_holdup_result,
    save_cunliffe_slug_catcher_result,
    save_eaton_holdup_result,
    save_line_sizing_result,
    save_linked_line_sizing_results,
    save_salama_venkatesh_erosion_result,
    save_wall_thickness_seamless_result,
    save_wall_thickness_welded_result,
)
from app.services.pipe.pressure_drop_service import Fitting
from app.services.pipe.two_phase_erosion import (
    Api14eErosionInput,
    Api14ePressureDropInput,
    SalamaVenkateshErosionInput,
    calc_api14e_erosion_velocity,
    calc_api14e_pressure_drop,
    calc_salama_venkatesh_erosion_velocity,
)
from app.services.pipe.two_phase_sizing import (
    Api14ePipeChainInput,
    Api14ePipeSizingInput,
    calc_api14e_pipe_chain,
    calc_api14e_pipe_size,
)
from app.services.pipe.wall_thickness_service import (
    calc_wall_thickness_seamless,
    calc_wall_thickness_welded,
)

router = APIRouter(prefix="/pipe", tags=["pipe"])


# ---------------------------------------------------------------------------
# 公共 helper
# ---------------------------------------------------------------------------


async def _guard_pipe_calc_access(
    db: AsyncSession, user: _Actor, project_id: uuid.UUID
) -> None:
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=project_id,
        actor_roles=list(user.roles),
    )


def _created_by(user: _Actor) -> uuid.UUID | None:
    return getattr(user, "id", None) or getattr(user, "user_id", None)


def _parse_sign_status(value: str) -> RecordSignStatus9:
    try:
        return RecordSignStatus9(value)
    except ValueError as e:
        raise CorePcsError(
            message=f"非法 sign_status: {value!r}",
            code="PIPE_CALC_SIGN_STATUS_INVALID",
            status=422,
        ) from e


def _line_input(req: LineSizingFields) -> LineSizingInput:
    return LineSizingInput(
        fluid_phase=req.fluid_phase,
        inlet_pressure_kpa=req.inlet_pressure_kpa,
        viscosity_cp=req.viscosity_cp,
        inlet_temperature_c=req.inlet_temperature_c,
        inner_diameter_mm=req.inner_diameter_mm,
        nominal_size_mm=req.nominal_size_mm,
        nominal_size_in=req.nominal_size_in,
        schedule=req.schedule,
        roughness_m=req.roughness_m,
        pipe_material=req.pipe_material,
        mass_flow_kg_h=req.mass_flow_kg_h,
        volumetric_flow_m3_h=req.volumetric_flow_m3_h,
        density_kg_m3=req.density_kg_m3,
        molecular_weight=req.molecular_weight,
        compressibility=req.compressibility,
        gas_k=req.gas_k,
        design_margin_pct=req.design_margin_pct,
        straight_length_m=req.straight_length_m,
        elevation_change_m=req.elevation_change_m,
        fittings=tuple(Fitting(**f.model_dump()) for f in req.fittings),
        fittings_method=req.fittings_method,
        pressure_drop_items_kpa=tuple(req.pressure_drop_items_kpa),
        erosional_c_factor=req.erosional_c_factor,
        linked_to_previous=req.linked_to_previous,
    )


def _eaton_input(req: EatonHoldupRequest) -> EatonHoldupInput:
    return EatonHoldupInput(
        pipe_diameter_m=req.pipe_diameter_m,
        pressure_kpa_abs=req.pressure_kpa_abs,
        base_pressure_kpa_abs=req.base_pressure_kpa_abs,
        gas_flow_m3_s=req.gas_flow_m3_s,
        liquid_flow_m3_s=req.liquid_flow_m3_s,
        liquid_viscosity_pa_s=req.liquid_viscosity_pa_s,
        liquid_density_kg_m3=req.liquid_density_kg_m3,
        surface_tension_n_m=req.surface_tension_n_m,
        pipe_length_m=req.pipe_length_m,
    )


def _cunliffe_input(req: CunliffeSlugCatcherRequest) -> CunliffeSlugCatcherInput:
    return CunliffeSlugCatcherInput(
        initial_gas_flow_mm3_d=req.initial_gas_flow_mm3_d,
        final_gas_flow_mm3_d=req.final_gas_flow_mm3_d,
        initial_liquid_holdup_m3=req.initial_liquid_holdup_m3,
        final_liquid_holdup_m3=req.final_liquid_holdup_m3,
        initial_condensate_rate_m3_h=req.initial_condensate_rate_m3_h,
        final_condensate_rate_m3_h=req.final_condensate_rate_m3_h,
        initial_water_rate_m3_h=req.initial_water_rate_m3_h,
        final_water_rate_m3_h=req.final_water_rate_m3_h,
        max_liquid_outflow_rate_m3_h=req.max_liquid_outflow_rate_m3_h,
    )


def _api14e_erosion_input(req: Api14eErosionRequest) -> Api14eErosionInput:
    return Api14eErosionInput(
        rho_mix_kg_m3=req.rho_mix_kg_m3,
        service_type=req.service_type,
        c_factor=req.c_factor,
        mass_flow_kg_s=req.mass_flow_kg_s,
        pipe_diameter_m=req.pipe_diameter_m,
        imperial_units=req.imperial_units,
    )


def _api14e_dp_input(req: Api14ePressureDropRequest) -> Api14ePressureDropInput:
    return Api14ePressureDropInput(
        mass_flow_kg_s=req.mass_flow_kg_s,
        rho_mix_kg_m3=req.rho_mix_kg_m3,
        pipe_diameter_m=req.pipe_diameter_m,
        equivalent_length_m=req.equivalent_length_m,
        imperial_units=req.imperial_units,
    )


def _salama_input(req: SalamaVenkateshErosionRequest) -> SalamaVenkateshErosionInput:
    return SalamaVenkateshErosionInput(
        mass_flow_kg_s=req.mass_flow_kg_s,
        rho_mix_kg_m3=req.rho_mix_kg_m3,
        pipe_diameter_m=req.pipe_diameter_m,
        equivalent_length_m=req.equivalent_length_m,
        erosion_rate_mpy=req.erosion_rate_mpy,
        material_hardness_kpa=req.material_hardness_kpa,
        sand_flow_rate=req.sand_flow_rate,
        erosive_wear_coefficient=req.erosive_wear_coefficient,
        impingement_angle_coefficient=req.impingement_angle_coefficient,
        dimensional_correction_factor=req.dimensional_correction_factor,
        imperial_units=req.imperial_units,
    )


def _api14e_size_input(req: Api14ePipeSizeRequest) -> Api14ePipeSizingInput:
    return Api14ePipeSizingInput(
        mass_flow_kg_s=req.mass_flow_kg_s,
        rho_L_kg_m3=req.rho_L_kg_m3,
        rho_V_kg_m3=req.rho_V_kg_m3,
        void_fraction=req.void_fraction,
        c_factor=req.c_factor,
        surface_tension_n_m=req.surface_tension_n_m,
        imperial_units=req.imperial_units,
    )


def _api14e_chain_input(req: Api14ePipeChainRequest) -> Api14ePipeChainInput:
    return Api14ePipeChainInput(
        oil_flow_m3_d=req.oil_flow_m3_d,
        gas_oil_ratio_m3_m3=req.gas_oil_ratio_m3_m3,
        oil_specific_gravity=req.oil_specific_gravity,
        gas_specific_gravity=req.gas_specific_gravity,
        inlet_pressure_barg=req.inlet_pressure_barg,
        inlet_temperature_c=req.inlet_temperature_c,
        gas_compressibility=req.gas_compressibility,
        c_factor=req.c_factor,
        nominal_size_in=req.nominal_size_in,
        schedule=req.schedule,
        equivalent_length_m=req.equivalent_length_m,
        assumed_mawp_barg=req.assumed_mawp_barg,
        imperial_units=req.imperial_units,
    )


def _beggs_input(req: BeggsBrillRequest) -> BeggsBrillHoldupInput:
    return BeggsBrillHoldupInput(
        v_sl_m_s=req.v_sl_m_s,
        v_sg_m_s=req.v_sg_m_s,
        pipe_diameter_m=req.pipe_diameter_m,
        pipe_inclination_deg=req.pipe_inclination_deg,
        rho_L_kg_m3=req.rho_L_kg_m3,
        rho_V_kg_m3=req.rho_V_kg_m3,
        mu_L_pa_s=req.mu_L_pa_s,
        mu_V_pa_s=req.mu_V_pa_s,
        sigma_n_m=req.sigma_n_m,
        imperial_units=req.imperial_units,
    )


# ---------------------------------------------------------------------------
# 1. 单相管线 /pipe/line-sizing
# ---------------------------------------------------------------------------


@router.post("/line-sizing/calculate", response_model=LineSizingCalcResponse)
async def calculate_line_sizing(
    req: LineSizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> LineSizingCalcResponse:
    """POST /api/v1/pipe/line-sizing/calculate（只算）。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_line_sizing(_line_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return LineSizingCalcResponse.model_validate(res)


@router.post(
    "/line-sizing/results", status_code=201, response_model=LineSizingResultResponse
)
async def save_line_sizing(
    req: LineSizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> LineSizingResultResponse:
    """POST /api/v1/pipe/line-sizing/results：重算并落库。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_line_sizing_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_line_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return LineSizingResultResponse.model_validate(record)


@router.get("/line-sizing/results", response_model=LineSizingResultListResponse)
async def list_line_sizing_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> LineSizingResultListResponse:
    """GET /api/v1/pipe/line-sizing/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=LineSizingResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [LineSizingResultResponse.model_validate(r) for r in rows]
    return LineSizingResultListResponse(items=items, total=len(items), skip=skip, limit=limit)


# ---------------------------------------------------------------------------
# 2. 串联管线 /pipe/line-sizing/chain
# ---------------------------------------------------------------------------


@router.post(
    "/line-sizing/chain/calculate", response_model=list[LineSizingCalcResponse]
)
async def calculate_linked_lines(
    req: LinkedLinesRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[LineSizingCalcResponse]:
    """POST /api/v1/pipe/line-sizing/chain/calculate（只算，返回每行结果）。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        results = calc_linked_lines([_line_input(x) for x in req.lines])
    except PcsError as e:
        raise _to_http(e) from e
    return [LineSizingCalcResponse.model_validate(r) for r in results]


@router.post(
    "/line-sizing/chain/results",
    status_code=201,
    response_model=list[LinkedLineSizingResultResponse],
)
async def save_linked_lines(
    req: LinkedLinesRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[LinkedLineSizingResultResponse]:
    """POST /api/v1/pipe/line-sizing/chain/results：一次落 N 行。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        records = await save_linked_line_sizing_results(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inputs=[_line_input(x) for x in req.lines],
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return [LinkedLineSizingResultResponse.model_validate(r) for r in records]


@router.get(
    "/line-sizing/chain/results", response_model=LinkedLineSizingResultListResponse
)
async def list_linked_lines_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> LinkedLineSizingResultListResponse:
    """GET /api/v1/pipe/line-sizing/chain/results（含 chain_tag / chain_index）。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=LinkedLineSizingResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [LinkedLineSizingResultResponse.model_validate(r) for r in rows]
    return LinkedLineSizingResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 3. Eaton 持液率 /pipe/eaton-holdup
# ---------------------------------------------------------------------------


@router.post("/eaton-holdup/calculate", response_model=EatonHoldupCalcResponse)
async def calculate_eaton_holdup(
    req: EatonHoldupRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EatonHoldupCalcResponse:
    """POST /api/v1/pipe/eaton-holdup/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_eaton_holdup(_eaton_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return EatonHoldupCalcResponse.model_validate(res)


@router.post(
    "/eaton-holdup/results", status_code=201, response_model=EatonHoldupResultResponse
)
async def save_eaton_holdup(
    req: EatonHoldupRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EatonHoldupResultResponse:
    """POST /api/v1/pipe/eaton-holdup/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_eaton_holdup_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_eaton_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return EatonHoldupResultResponse.model_validate(record)


@router.get("/eaton-holdup/results", response_model=EatonHoldupResultListResponse)
async def list_eaton_holdup_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> EatonHoldupResultListResponse:
    """GET /api/v1/pipe/eaton-holdup/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=EatonHoldupResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [EatonHoldupResultResponse.model_validate(r) for r in rows]
    return EatonHoldupResultListResponse(items=items, total=len(items), skip=skip, limit=limit)


# ---------------------------------------------------------------------------
# 4. Cunliffe slug catcher /pipe/cunliffe-slug-catcher
# ---------------------------------------------------------------------------


@router.post(
    "/cunliffe-slug-catcher/calculate",
    response_model=CunliffeSlugCatcherCalcResponse,
)
async def calculate_cunliffe_slug_catcher(
    req: CunliffeSlugCatcherRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CunliffeSlugCatcherCalcResponse:
    """POST /api/v1/pipe/cunliffe-slug-catcher/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_cunliffe_slug_catcher(_cunliffe_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return CunliffeSlugCatcherCalcResponse.model_validate(res)


@router.post(
    "/cunliffe-slug-catcher/results",
    status_code=201,
    response_model=CunliffeSlugCatcherResultResponse,
)
async def save_cunliffe_slug_catcher(
    req: CunliffeSlugCatcherRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CunliffeSlugCatcherResultResponse:
    """POST /api/v1/pipe/cunliffe-slug-catcher/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_cunliffe_slug_catcher_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_cunliffe_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return CunliffeSlugCatcherResultResponse.model_validate(record)


@router.get(
    "/cunliffe-slug-catcher/results",
    response_model=CunliffeSlugCatcherResultListResponse,
)
async def list_cunliffe_slug_catcher_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> CunliffeSlugCatcherResultListResponse:
    """GET /api/v1/pipe/cunliffe-slug-catcher/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=CunliffeSlugCatcherResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [CunliffeSlugCatcherResultResponse.model_validate(r) for r in rows]
    return CunliffeSlugCatcherResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 5. API 14E 冲蚀速度 /pipe/api14e-erosion-velocity
# ---------------------------------------------------------------------------


@router.post(
    "/api14e-erosion-velocity/calculate",
    response_model=Api14eErosionCalcResponse,
)
async def calculate_api14e_erosion_velocity(
    req: Api14eErosionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14eErosionCalcResponse:
    """POST /api/v1/pipe/api14e-erosion-velocity/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_api14e_erosion_velocity(_api14e_erosion_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return Api14eErosionCalcResponse.model_validate(res)


@router.post(
    "/api14e-erosion-velocity/results",
    status_code=201,
    response_model=Api14eErosionResultResponse,
)
async def save_api14e_erosion_velocity(
    req: Api14eErosionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14eErosionResultResponse:
    """POST /api/v1/pipe/api14e-erosion-velocity/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_api14e_erosion_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_api14e_erosion_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api14eErosionResultResponse.model_validate(record)


@router.get(
    "/api14e-erosion-velocity/results",
    response_model=Api14eErosionResultListResponse,
)
async def list_api14e_erosion_velocity_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api14eErosionResultListResponse:
    """GET /api/v1/pipe/api14e-erosion-velocity/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=Api14eErosionResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [Api14eErosionResultResponse.model_validate(r) for r in rows]
    return Api14eErosionResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 6. API 14E 压降 /pipe/api14e-pressure-drop
# ---------------------------------------------------------------------------


@router.post(
    "/api14e-pressure-drop/calculate",
    response_model=Api14ePressureDropCalcResponse,
)
async def calculate_api14e_pressure_drop(
    req: Api14ePressureDropRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePressureDropCalcResponse:
    """POST /api/v1/pipe/api14e-pressure-drop/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_api14e_pressure_drop(_api14e_dp_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePressureDropCalcResponse.model_validate(res)


@router.post(
    "/api14e-pressure-drop/results",
    status_code=201,
    response_model=Api14ePressureDropResultResponse,
)
async def save_api14e_pressure_drop(
    req: Api14ePressureDropRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePressureDropResultResponse:
    """POST /api/v1/pipe/api14e-pressure-drop/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_api14e_pressure_drop_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_api14e_dp_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePressureDropResultResponse.model_validate(record)


@router.get(
    "/api14e-pressure-drop/results",
    response_model=Api14ePressureDropResultListResponse,
)
async def list_api14e_pressure_drop_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api14ePressureDropResultListResponse:
    """GET /api/v1/pipe/api14e-pressure-drop/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=Api14ePressureDropResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [Api14ePressureDropResultResponse.model_validate(r) for r in rows]
    return Api14ePressureDropResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 7. Salama & Venkatesh /pipe/salama-venkatesh-erosion
# ---------------------------------------------------------------------------


@router.post(
    "/salama-venkatesh-erosion/calculate",
    response_model=SalamaVenkateshErosionCalcResponse,
)
async def calculate_salama_venkatesh_erosion(
    req: SalamaVenkateshErosionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SalamaVenkateshErosionCalcResponse:
    """POST /api/v1/pipe/salama-venkatesh-erosion/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_salama_venkatesh_erosion_velocity(_salama_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return SalamaVenkateshErosionCalcResponse.model_validate(res)


@router.post(
    "/salama-venkatesh-erosion/results",
    status_code=201,
    response_model=SalamaVenkateshErosionResultResponse,
)
async def save_salama_venkatesh_erosion(
    req: SalamaVenkateshErosionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SalamaVenkateshErosionResultResponse:
    """POST /api/v1/pipe/salama-venkatesh-erosion/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_salama_venkatesh_erosion_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_salama_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return SalamaVenkateshErosionResultResponse.model_validate(record)


@router.get(
    "/salama-venkatesh-erosion/results",
    response_model=SalamaVenkateshErosionResultListResponse,
)
async def list_salama_venkatesh_erosion_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> SalamaVenkateshErosionResultListResponse:
    """GET /api/v1/pipe/salama-venkatesh-erosion/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db,
        model=SalamaVenkateshErosionResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [SalamaVenkateshErosionResultResponse.model_validate(r) for r in rows]
    return SalamaVenkateshErosionResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 8. API 14E 管径 /pipe/api14e-pipe-size
# ---------------------------------------------------------------------------


@router.post("/api14e-pipe-size/calculate", response_model=Api14ePipeSizeCalcResponse)
async def calculate_api14e_pipe_size(
    req: Api14ePipeSizeRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePipeSizeCalcResponse:
    """POST /api/v1/pipe/api14e-pipe-size/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_api14e_pipe_size(_api14e_size_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePipeSizeCalcResponse.model_validate(res)


@router.post(
    "/api14e-pipe-size/results",
    status_code=201,
    response_model=Api14ePipeSizeResultResponse,
)
async def save_api14e_pipe_size(
    req: Api14ePipeSizeRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePipeSizeResultResponse:
    """POST /api/v1/pipe/api14e-pipe-size/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_api14e_pipe_size_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_api14e_size_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePipeSizeResultResponse.model_validate(record)


@router.get(
    "/api14e-pipe-size/results", response_model=Api14ePipeSizeResultListResponse
)
async def list_api14e_pipe_size_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api14ePipeSizeResultListResponse:
    """GET /api/v1/pipe/api14e-pipe-size/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=Api14ePipeSizeResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [Api14ePipeSizeResultResponse.model_validate(r) for r in rows]
    return Api14ePipeSizeResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 9. API 14E 选径链 /pipe/api14e-pipe-chain
# ---------------------------------------------------------------------------


@router.post("/api14e-pipe-chain/calculate", response_model=Api14ePipeChainCalcResponse)
async def calculate_api14e_pipe_chain(
    req: Api14ePipeChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePipeChainCalcResponse:
    """POST /api/v1/pipe/api14e-pipe-chain/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_api14e_pipe_chain(_api14e_chain_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePipeChainCalcResponse.model_validate(res)


@router.post(
    "/api14e-pipe-chain/results",
    status_code=201,
    response_model=Api14ePipeChainResultResponse,
)
async def save_api14e_pipe_chain(
    req: Api14ePipeChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api14ePipeChainResultResponse:
    """POST /api/v1/pipe/api14e-pipe-chain/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_api14e_pipe_chain_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_api14e_chain_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api14ePipeChainResultResponse.model_validate(record)


@router.get(
    "/api14e-pipe-chain/results", response_model=Api14ePipeChainResultListResponse
)
async def list_api14e_pipe_chain_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api14ePipeChainResultListResponse:
    """GET /api/v1/pipe/api14e-pipe-chain/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=Api14ePipeChainResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [Api14ePipeChainResultResponse.model_validate(r) for r in rows]
    return Api14ePipeChainResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 10. Beggs-Brill 持液率 /pipe/beggs-brill
# ---------------------------------------------------------------------------


@router.post("/beggs-brill/calculate", response_model=BeggsBrillCalcResponse)
async def calculate_beggs_brill(
    req: BeggsBrillRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BeggsBrillCalcResponse:
    """POST /api/v1/pipe/beggs-brill/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        res = calc_beggs_brill_holdup(_beggs_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return BeggsBrillCalcResponse.model_validate(res)


@router.post(
    "/beggs-brill/results", status_code=201, response_model=BeggsBrillResultResponse
)
async def save_beggs_brill(
    req: BeggsBrillRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BeggsBrillResultResponse:
    """POST /api/v1/pipe/beggs-brill/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_beggs_brill_holdup_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_beggs_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return BeggsBrillResultResponse.model_validate(record)


@router.get("/beggs-brill/results", response_model=BeggsBrillResultListResponse)
async def list_beggs_brill_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> BeggsBrillResultListResponse:
    """GET /api/v1/pipe/beggs-brill/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db, model=BeggsBrillHoldupResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [BeggsBrillResultResponse.model_validate(r) for r in rows]
    return BeggsBrillResultListResponse(items=items, total=len(items), skip=skip, limit=limit)


# ---------------------------------------------------------------------------
# 11. 无缝管壁厚 /pipe/wall-thickness-seamless
# ---------------------------------------------------------------------------


@router.post(
    "/wall-thickness-seamless/calculate",
    response_model=WallThicknessSeamlessCalcResponse,
)
async def calculate_wall_thickness_seamless(
    req: WallThicknessSeamlessRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WallThicknessSeamlessCalcResponse:
    """POST /api/v1/pipe/wall-thickness-seamless/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        t_calc = calc_wall_thickness_seamless(
            req.P_MPa, req.D_mm, req.S_MPa, req.E, req.Y
        )
        t_nom, schedule = derive_wall_thickness(t_calc, req.c_mm, req.D_mm)
    except PcsError as e:
        raise _to_http(e) from e
    return WallThicknessSeamlessCalcResponse(
        t_calc_mm=t_calc, t_nominal_mm=t_nom, schedule=schedule
    )


@router.post(
    "/wall-thickness-seamless/results",
    status_code=201,
    response_model=WallThicknessSeamlessResultResponse,
)
async def save_wall_thickness_seamless(
    req: WallThicknessSeamlessRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WallThicknessSeamlessResultResponse:
    """POST /api/v1/pipe/wall-thickness-seamless/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_wall_thickness_seamless_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            P_MPa=req.P_MPa,
            D_mm=req.D_mm,
            S_MPa=req.S_MPa,
            E=req.E,
            Y=req.Y,
            c_mm=req.c_mm,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return WallThicknessSeamlessResultResponse.model_validate(record)


@router.get(
    "/wall-thickness-seamless/results",
    response_model=WallThicknessSeamlessResultListResponse,
)
async def list_wall_thickness_seamless_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> WallThicknessSeamlessResultListResponse:
    """GET /api/v1/pipe/wall-thickness-seamless/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db,
        model=WallThicknessSeamlessResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [WallThicknessSeamlessResultResponse.model_validate(r) for r in rows]
    return WallThicknessSeamlessResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 12. 焊接管壁厚 /pipe/wall-thickness-welded
# ---------------------------------------------------------------------------


@router.post(
    "/wall-thickness-welded/calculate",
    response_model=WallThicknessWeldedCalcResponse,
)
async def calculate_wall_thickness_welded(
    req: WallThicknessWeldedRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WallThicknessWeldedCalcResponse:
    """POST /api/v1/pipe/wall-thickness-welded/calculate。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        t_calc = calc_wall_thickness_welded(
            req.P_MPa, req.D_mm, req.S_MPa, req.E, req.Y, req.W
        )
        t_nom, schedule = derive_wall_thickness(t_calc, req.c_mm, req.D_mm)
    except PcsError as e:
        raise _to_http(e) from e
    return WallThicknessWeldedCalcResponse(
        t_calc_mm=t_calc, t_nominal_mm=t_nom, schedule=schedule
    )


@router.post(
    "/wall-thickness-welded/results",
    status_code=201,
    response_model=WallThicknessWeldedResultResponse,
)
async def save_wall_thickness_welded(
    req: WallThicknessWeldedRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WallThicknessWeldedResultResponse:
    """POST /api/v1/pipe/wall-thickness-welded/results。"""
    await _guard_pipe_calc_access(db, user, req.project_id)
    try:
        record = await save_wall_thickness_welded_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            P_MPa=req.P_MPa,
            D_mm=req.D_mm,
            S_MPa=req.S_MPa,
            E=req.E,
            Y=req.Y,
            W=req.W,
            c_mm=req.c_mm,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return WallThicknessWeldedResultResponse.model_validate(record)


@router.get(
    "/wall-thickness-welded/results",
    response_model=WallThicknessWeldedResultListResponse,
)
async def list_wall_thickness_welded_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> WallThicknessWeldedResultListResponse:
    """GET /api/v1/pipe/wall-thickness-welded/results。"""
    await _guard_pipe_calc_access(db, user, project_id)
    rows = await list_pipe_calc_results(
        db,
        model=WallThicknessWeldedResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [WallThicknessWeldedResultResponse.model_validate(r) for r in rows]
    return WallThicknessWeldedResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )
