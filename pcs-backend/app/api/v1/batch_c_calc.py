"""批 C 计算 API：6 入口 × (calculate / results / GET results) + 1 参考端点。

路由前缀按域写全（/pipe-net /sep-equip /cv /restriction /cool-tower）；
注册在 app/api/v1/__init__.py（``batch_c_calc_router``）。
落库唯一收口 finalize_calc_record（经 batch_c_calc_persist）。
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.models.calc import (
    As2360LimitResult,
    As2360SizingResult,
    RestrictionHemResult,
    SurgePressureResult,
    ThreePhaseSeparatorResult,
    TowerCurveResult,
)
from app.schemas.batch_c_calc import (
    As2360LimitCalcResponse,
    As2360LimitRequest,
    As2360LimitResultListResponse,
    As2360LimitResultResponse,
    As2360SizingCalcResponse,
    As2360SizingRequest,
    As2360SizingResultListResponse,
    As2360SizingResultResponse,
    RestrictionHemCalcResponse,
    RestrictionHemRequest,
    RestrictionHemResultListResponse,
    RestrictionHemResultResponse,
    SurgeLiquidReferenceRow,
    SurgeMaterialReferenceRow,
    SurgePressureCalcResponse,
    SurgePressureRequest,
    SurgePressureResultListResponse,
    SurgePressureResultResponse,
    SurgeReferenceResponse,
    ThreePhaseSeparatorCalcResponse,
    ThreePhaseSeparatorRequest,
    ThreePhaseSeparatorResultListResponse,
    ThreePhaseSeparatorResultResponse,
    TowerCurveCalcResponse,
    TowerCurveRequest,
    TowerCurveResultListResponse,
    TowerCurveResultResponse,
)
from app.services.batch_c_calc_persist import (
    calc_hem_or_422,
    list_batch_c_results,
    save_as_2360_limit_result,
    save_as_2360_sizing_result,
    save_restriction_hem_result,
    save_surge_pressure_result,
    save_three_phase_separator_result,
    save_tower_curve_result,
)
from app.services.cool_tower.tower_curve import TowerCurveInput, calc_tower_curve_kav_l
from app.services.cv.as_2360_1_1_service import (
    As2360LimitInput,
    As2360SizingInput,
    calc_as_2360_1_1_limit,
    calc_as_2360_1_1_sizing,
)
from app.services.exceptions import PcsError
from app.services.pipe_net.surge_pressure import (
    SurgePressureInput,
    calc_water_hammer_surge,
    load_surge_reference_tables,
)
from app.services.sep_equip.three_phase_separator_service import (
    ThreePhaseSeparatorInput,
    calc_three_phase_separator,
)

router = APIRouter(tags=["batch-c-calc"])

_CALC_ROLES = ("DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")


async def _guard_access(
    db: AsyncSession, user: _Actor, project_id: uuid.UUID
) -> None:
    require_roles(user, *_CALC_ROLES)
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
            code="BATCH_C_SIGN_STATUS_INVALID",
            status=422,
        ) from e


def _surge_input(req: SurgePressureRequest) -> SurgePressureInput:
    return SurgePressureInput(
        fluid_density_kg_m3=req.fluid_density_kg_m3,
        fluid_bulk_modulus_pa=req.fluid_bulk_modulus_pa,
        pipe_diameter_m=req.pipe_diameter_m,
        flow_velocity_m_s=req.flow_velocity_m_s,
        valve_close_time_s=req.valve_close_time_s,
        pipe_length_m=req.pipe_length_m,
        wall_thickness_m=req.wall_thickness_m,
        pipe_material=req.pipe_material,
        imperial_units=req.imperial_units,
        config_option=req.config_option,
        poisson_ratio=req.poisson_ratio,
    )


def _three_phase_input(req: ThreePhaseSeparatorRequest) -> ThreePhaseSeparatorInput:
    return ThreePhaseSeparatorInput(
        vessel_shape=req.vessel_shape,
        diameter_m=req.diameter_m,
        length_m=req.length_m,
        head_type=req.head_type,
        oil_mass_rate_kg_d=req.oil_mass_rate_kg_d,
        water_mass_rate_kg_d=req.water_mass_rate_kg_d,
        gas_mass_rate_kg_d=req.gas_mass_rate_kg_d,
        oil_density_kg_m3=req.oil_density_kg_m3,
        water_density_kg_m3=req.water_density_kg_m3,
        gas_density_kg_m3=req.gas_density_kg_m3,
        weir_height_m=req.weir_height_m,
        oil_water_interface_target_m=req.oil_water_interface_target_m,
        imperial_units=req.imperial_units,
        weir_distance_from_outlet_m=req.weir_distance_from_outlet_m,
        slug_volume_m3=req.slug_volume_m3,
    )


def _as2360_limit_input(req: As2360LimitRequest) -> As2360LimitInput:
    return As2360LimitInput(
        orifice_diameter_m=req.orifice_diameter_m,
        inlet_pressure_kpa=req.inlet_pressure_kpa,
        outlet_pressure_kpa=req.outlet_pressure_kpa,
        fluid_density_kg_m3=req.fluid_density_kg_m3,
        gas_specific_heat_ratio=req.gas_specific_heat_ratio,
        mass_flow_kg_s=req.mass_flow_kg_s,
        imperial_units=req.imperial_units,
    )


def _as2360_sizing_input(req: As2360SizingRequest) -> As2360SizingInput:
    return As2360SizingInput(
        mass_flow_kg_s=req.mass_flow_kg_s,
        inlet_pressure_kpa=req.inlet_pressure_kpa,
        differential_pressure_kpa=req.differential_pressure_kpa,
        dynamic_viscosity_pa_s=req.dynamic_viscosity_pa_s,
        pipe_inside_diameter_m=req.pipe_inside_diameter_m,
        fluid_density_kg_m3=req.fluid_density_kg_m3,
        gas_specific_heat_ratio=req.gas_specific_heat_ratio,
        fluid_type=req.fluid_type,
        tapping_type=req.tapping_type,
        imperial_units=req.imperial_units,
        max_iterations=req.max_iterations,
        tolerance=req.tolerance,
    )


def _tower_curve_input(req: TowerCurveRequest) -> TowerCurveInput:
    return TowerCurveInput(
        c=req.c,
        m=req.m,
        l_g_ratio=req.l_g_ratio,
        curve_source=req.curve_source,
    )


# ---------------------------------------------------------------------------
# 1. PIPE_NET 浪涌压力 /pipe-net/surge-pressure
# ---------------------------------------------------------------------------


@router.post(
    "/pipe-net/surge-pressure/calculate",
    response_model=SurgePressureCalcResponse,
)
async def calculate_surge_pressure(
    req: SurgePressureRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SurgePressureCalcResponse:
    """POST /api/v1/pipe-net/surge-pressure/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_water_hammer_surge(_surge_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return SurgePressureCalcResponse.model_validate(res)


@router.post(
    "/pipe-net/surge-pressure/results",
    status_code=201,
    response_model=SurgePressureResultResponse,
)
async def save_surge_pressure(
    req: SurgePressureRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SurgePressureResultResponse:
    """POST /api/v1/pipe-net/surge-pressure/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_surge_pressure_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_surge_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return SurgePressureResultResponse.model_validate(record)


@router.get(
    "/pipe-net/surge-pressure/results",
    response_model=SurgePressureResultListResponse,
)
async def list_surge_pressure_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> SurgePressureResultListResponse:
    """GET /api/v1/pipe-net/surge-pressure/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=SurgePressureResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [SurgePressureResultResponse.model_validate(r) for r in rows]
    return SurgePressureResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


@router.get(
    "/pipe-net/surge-pressure/reference",
    response_model=SurgeReferenceResponse,
)
async def get_surge_pressure_reference(
    user: Annotated[_Actor, Depends(current_actor)],
) -> SurgeReferenceResponse:
    """GET /api/v1/pipe-net/surge-pressure/reference（参考表）。"""
    require_roles(user, *_CALC_ROLES)
    tables = load_surge_reference_tables()
    liquids = [
        SurgeLiquidReferenceRow(
            liquid=row["liquid"],
            bulk_modulus_mn_m2=list(row["bulk_modulus_mn_m2"]),
            density_kg_m3=list(row["density_kg_m3"]),
            sonic_velocity_m_s=list(row["sonic_velocity_m_s"]),
        )
        for row in tables["table_1_liquids"]
    ]
    materials = [
        SurgeMaterialReferenceRow(
            material=row["material"],
            youngs_modulus_gn_m2=list(row["youngs_modulus_gn_m2"]),
            poisson_ratio=list(row["poisson_ratio"]),
        )
        for row in tables["table_2_materials"]
    ]
    return SurgeReferenceResponse(liquids=liquids, materials=materials)


# ---------------------------------------------------------------------------
# 2. SEP_EQUIP 三相分离器 /sep-equip/three-phase-separator
# ---------------------------------------------------------------------------


@router.post(
    "/sep-equip/three-phase-separator/calculate",
    response_model=ThreePhaseSeparatorCalcResponse,
)
async def calculate_three_phase_separator(
    req: ThreePhaseSeparatorRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ThreePhaseSeparatorCalcResponse:
    """POST /api/v1/sep-equip/three-phase-separator/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_three_phase_separator(_three_phase_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return ThreePhaseSeparatorCalcResponse.model_validate(res)


@router.post(
    "/sep-equip/three-phase-separator/results",
    status_code=201,
    response_model=ThreePhaseSeparatorResultResponse,
)
async def save_three_phase_separator(
    req: ThreePhaseSeparatorRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ThreePhaseSeparatorResultResponse:
    """POST /api/v1/sep-equip/three-phase-separator/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_three_phase_separator_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_three_phase_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return ThreePhaseSeparatorResultResponse.model_validate(record)


@router.get(
    "/sep-equip/three-phase-separator/results",
    response_model=ThreePhaseSeparatorResultListResponse,
)
async def list_three_phase_separator_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ThreePhaseSeparatorResultListResponse:
    """GET /api/v1/sep-equip/three-phase-separator/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=ThreePhaseSeparatorResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [ThreePhaseSeparatorResultResponse.model_validate(r) for r in rows]
    return ThreePhaseSeparatorResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 3. CV AS 2360.1.1 Limit /cv/as-2360-limit
# ---------------------------------------------------------------------------


@router.post(
    "/cv/as-2360-limit/calculate",
    response_model=As2360LimitCalcResponse,
)
async def calculate_as_2360_limit(
    req: As2360LimitRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As2360LimitCalcResponse:
    """POST /api/v1/cv/as-2360-limit/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_as_2360_1_1_limit(_as2360_limit_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return As2360LimitCalcResponse.model_validate(res)


@router.post(
    "/cv/as-2360-limit/results",
    status_code=201,
    response_model=As2360LimitResultResponse,
)
async def save_as_2360_limit(
    req: As2360LimitRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As2360LimitResultResponse:
    """POST /api/v1/cv/as-2360-limit/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_as_2360_limit_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_as2360_limit_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return As2360LimitResultResponse.model_validate(record)


@router.get(
    "/cv/as-2360-limit/results",
    response_model=As2360LimitResultListResponse,
)
async def list_as_2360_limit_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> As2360LimitResultListResponse:
    """GET /api/v1/cv/as-2360-limit/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=As2360LimitResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [As2360LimitResultResponse.model_validate(r) for r in rows]
    return As2360LimitResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 4. CV AS 2360.1.1 Sizing /cv/as-2360-sizing
# ---------------------------------------------------------------------------


@router.post(
    "/cv/as-2360-sizing/calculate",
    response_model=As2360SizingCalcResponse,
)
async def calculate_as_2360_sizing(
    req: As2360SizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As2360SizingCalcResponse:
    """POST /api/v1/cv/as-2360-sizing/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_as_2360_1_1_sizing(_as2360_sizing_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return As2360SizingCalcResponse.model_validate(res)


@router.post(
    "/cv/as-2360-sizing/results",
    status_code=201,
    response_model=As2360SizingResultResponse,
)
async def save_as_2360_sizing(
    req: As2360SizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As2360SizingResultResponse:
    """POST /api/v1/cv/as-2360-sizing/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_as_2360_sizing_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_as2360_sizing_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return As2360SizingResultResponse.model_validate(record)


@router.get(
    "/cv/as-2360-sizing/results",
    response_model=As2360SizingResultListResponse,
)
async def list_as_2360_sizing_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> As2360SizingResultListResponse:
    """GET /api/v1/cv/as-2360-sizing/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=As2360SizingResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [As2360SizingResultResponse.model_validate(r) for r in rows]
    return As2360SizingResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 5. RESTRICTION HEM /restriction/hem
# ---------------------------------------------------------------------------


@router.post(
    "/restriction/hem/calculate",
    response_model=RestrictionHemCalcResponse,
)
async def calculate_restriction_hem(
    req: RestrictionHemRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RestrictionHemCalcResponse:
    """POST /api/v1/restriction/hem/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_hem_or_422(
            Cd=req.Cd,
            A_m2=req.A_m2,
            dP_pa=req.dP_pa,
            rho_l_kg_m3=req.rho_l_kg_m3,
            rho_v_kg_m3=req.rho_v_kg_m3,
            x_vapor_outlet=req.x_vapor_outlet,
        )
    except PcsError as e:
        raise _to_http(e) from e
    return RestrictionHemCalcResponse.model_validate(res)


@router.post(
    "/restriction/hem/results",
    status_code=201,
    response_model=RestrictionHemResultResponse,
)
async def save_restriction_hem(
    req: RestrictionHemRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RestrictionHemResultResponse:
    """POST /api/v1/restriction/hem/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_restriction_hem_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            Cd=req.Cd,
            A_m2=req.A_m2,
            dP_pa=req.dP_pa,
            rho_l_kg_m3=req.rho_l_kg_m3,
            rho_v_kg_m3=req.rho_v_kg_m3,
            x_vapor_outlet=req.x_vapor_outlet,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return RestrictionHemResultResponse.model_validate(record)


@router.get(
    "/restriction/hem/results",
    response_model=RestrictionHemResultListResponse,
)
async def list_restriction_hem_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> RestrictionHemResultListResponse:
    """GET /api/v1/restriction/hem/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=RestrictionHemResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [RestrictionHemResultResponse.model_validate(r) for r in rows]
    return RestrictionHemResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# ---------------------------------------------------------------------------
# 6. COOL_TOWER 特性曲线 /cool-tower/tower-curve
# ---------------------------------------------------------------------------


@router.post(
    "/cool-tower/tower-curve/calculate",
    response_model=TowerCurveCalcResponse,
)
async def calculate_tower_curve(
    req: TowerCurveRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TowerCurveCalcResponse:
    """POST /api/v1/cool-tower/tower-curve/calculate（只算）。"""
    await _guard_access(db, user, req.project_id)
    try:
        res = calc_tower_curve_kav_l(_tower_curve_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return TowerCurveCalcResponse.model_validate(res)


@router.post(
    "/cool-tower/tower-curve/results",
    status_code=201,
    response_model=TowerCurveResultResponse,
)
async def save_tower_curve(
    req: TowerCurveRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TowerCurveResultResponse:
    """POST /api/v1/cool-tower/tower-curve/results：重算并落库。"""
    await _guard_access(db, user, req.project_id)
    try:
        record = await save_tower_curve_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            inp=_tower_curve_input(req),
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return TowerCurveResultResponse.model_validate(record)


@router.get(
    "/cool-tower/tower-curve/results",
    response_model=TowerCurveResultListResponse,
)
async def list_tower_curve_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> TowerCurveResultListResponse:
    """GET /api/v1/cool-tower/tower-curve/results。"""
    await _guard_access(db, user, project_id)
    rows = await list_batch_c_results(
        db,
        model=TowerCurveResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [TowerCurveResultResponse.model_validate(r) for r in rows]
    return TowerCurveResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )
