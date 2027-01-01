"""石油馏分物性估算 API（PetroleumService 接入面）。

端点：
- POST /api/v1/petroleum/estimate              馏分物性估算
- POST /api/v1/petroleum/vapor-pressure       Lee-Kesler 蒸气压
- POST /api/v1/petroleum/pseudo-components/cut 沸程切割虚拟组分

纯计算不落库；ACL 与 common 纯计算端点一致
（DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN）。
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1.config import _Actor, current_actor, require_roles
from app.api.v1.streams import _load_stream_guarded
from app.db.session import get_db
from app.schemas.petroleum import (
    PetroleumCutRequest,
    PetroleumCutResponse,
    PetroleumEstimateRequest,
    PetroleumEstimateResponse,
    PetroleumStreamCutRequest,
    PetroleumStreamEstimateRequest,
    PetroleumStreamEstimateResponse,
    PetroleumVaporPressureRequest,
    PetroleumVaporPressureResponse,
)
from app.services.exceptions import PcsError
from app.services.petroleum_service import PetroleumService
from app.services.petroleum_stream import (
    apply_to_stream,
    cut_pseudo_components,
    enrich_pseudo_components,
    mixture_properties,
    resolve_stream_properties,
)

router = APIRouter(prefix="/petroleum", tags=["petroleum"])


@router.post("/estimate", response_model=PetroleumEstimateResponse)
async def estimate_petroleum_fraction(
    req: PetroleumEstimateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
) -> PetroleumEstimateResponse:
    """馏分沸点 + 比重 → MW/Tc/Pc/ω/20°C 运动粘度。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = PetroleumService.estimate(req.tb_c, req.sg)
    except PcsError as e:
        raise _to_http(e) from e
    return PetroleumEstimateResponse.model_validate(result)


@router.post("/vapor-pressure", response_model=PetroleumVaporPressureResponse)
async def calc_petroleum_vapor_pressure(
    req: PetroleumVaporPressureRequest,
    user: Annotated[_Actor, Depends(current_actor)],
) -> PetroleumVaporPressureResponse:
    """Lee-Kesler 法计算馏分在指定温度下的蒸气压（MPa）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        value = PetroleumService.vapor_pressure(req.tb_c, req.sg, req.t_c)
    except PcsError as e:
        raise _to_http(e) from e
    return PetroleumVaporPressureResponse(vapor_pressure_mpa=value)


@router.post("/pseudo-components/cut", response_model=PetroleumCutResponse)
async def cut_petroleum_pseudo_components(
    req: PetroleumCutRequest,
    user: Annotated[_Actor, Depends(current_actor)],
) -> PetroleumCutResponse:
    """按沸程等宽切割虚拟组分（默认 25°C/段，末段吸收余数）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        cuts = PetroleumService.cut_pseudo_components(
            req.t_start_c,
            req.t_end_c,
            cut_width_c=req.cut_width_c,
            sg=req.sg,
        )
    except PcsError as e:
        raise _to_http(e) from e
    return PetroleumCutResponse(cuts=cuts, count=len(cuts))


@router.post(
    "/streams/{stream_id}/pseudo-components/estimate",
    response_model=PetroleumStreamEstimateResponse,
)
async def estimate_stream_pseudo_components(
    stream_id: uuid.UUID,
    req: PetroleumStreamEstimateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PetroleumStreamEstimateResponse:
    """为指定物流估算虚拟组分物性；默认写回 pseudo_components_json 与物流标量物性。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    stream = await _load_stream_guarded(db, stream_id, user)
    try:
        components = enrich_pseudo_components(
            [c.model_dump(exclude_none=True) for c in req.components]
        )
        mixture = (
            apply_to_stream(stream, components)
            if req.save
            else mixture_properties(components)
        )
    except PcsError as e:
        raise _to_http(e) from e
    if req.save:
        await db.commit()
    return PetroleumStreamEstimateResponse.model_validate(
        {
            "stream_id": str(stream.stream_id),
            "components": components,
            "mixture": mixture,
            "saved": req.save,
        }
    )


@router.post(
    "/streams/{stream_id}/pseudo-components/cut",
    response_model=PetroleumStreamEstimateResponse,
)
async def cut_stream_pseudo_components(
    stream_id: uuid.UUID,
    req: PetroleumStreamCutRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PetroleumStreamEstimateResponse:
    """在指定物流下按沸程切割虚拟组分；默认写回该物流。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    stream = await _load_stream_guarded(db, stream_id, user)
    try:
        components = cut_pseudo_components(
            req.t_start_c,
            req.t_end_c,
            cut_width_c=req.cut_width_c,
            sg=req.sg,
        )
        mixture = (
            apply_to_stream(stream, components)
            if req.save
            else mixture_properties(components)
        )
    except PcsError as e:
        raise _to_http(e) from e
    if req.save:
        await db.commit()
    return PetroleumStreamEstimateResponse.model_validate(
        {
            "stream_id": str(stream.stream_id),
            "components": components,
            "mixture": mixture,
            "saved": req.save,
        }
    )


@router.post(
    "/streams/{stream_id}/resolve",
    response_model=PetroleumStreamEstimateResponse,
)
async def resolve_stream_petroleum_properties(
    stream_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    save: bool = Query(False, description="是否把结果补齐到物流标量物性（只补空值）"),
) -> PetroleumStreamEstimateResponse:
    """下游计算自动调用：解析物流已存虚拟组分并返回可用物性。

    物流缺少 MW/Tc/Pc/密度/粘度时，下游模块可直接调用本端点（或内部调用
    ``resolve_stream_properties``），无需用户先手工估算再录入。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    stream = await _load_stream_guarded(db, stream_id, user)
    resolved = resolve_stream_properties(stream)
    if not resolved:
        raise _to_http(
            PcsError(
                "该物流没有可估算物性的虚拟组分（需包含沸点或沸程与相对密度）",
                code="PETRO_NO_PSEUDO_COMPONENTS",
                status=422,
            )
        )
    if save:
        apply_to_stream(stream, resolved["components"], overwrite=False)
        await db.commit()
    return PetroleumStreamEstimateResponse.model_validate(
        {
            "stream_id": str(stream.stream_id),
            "components": resolved["components"],
            "mixture": resolved["mixture"],
            "saved": save,
        }
    )
