"""AACE Class 4 全投资估算 + 风险概率分析 API。

端点（6）：
- GET    /api/v1/cost-est/aace-class4/defaults
- POST   /api/v1/cost-est/aace-class4/calculate
- POST   /api/v1/cost-est/aace-class4/estimates
- GET    /api/v1/cost-est/aace-class4/estimates?project_id=
- GET    /api/v1/cost-est/aace-class4/estimates/{estimate_id}
- DELETE /api/v1/cost-est/aace-class4/estimates/{estimate_id}
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.models.calc import AaceClass4Estimate
from app.schemas.cost_est_aace import (
    AaceClass4CalcRequest,
    AaceClass4CalcResponse,
    AaceClass4CalculateRequest,
    AaceClass4DefaultsResponse,
    AaceClass4EstimateCreateRequest,
    AaceClass4EstimateDeleteResponse,
    AaceClass4EstimateListResponse,
    AaceClass4EstimateResponse,
    AaceClass4EstimateSummary,
)
from app.services.cost_est.aace_class4 import (
    AaceClass4InputError,
    calculate_aace_class4,
    get_defaults,
)
from app.services.cost_est.aace_class4_persist import (
    create_aace_class4_estimate,
    delete_aace_class4_estimate,
    get_aace_class4_estimate,
    list_aace_class4_estimates,
)

router = APIRouter(prefix="/cost-est/aace-class4", tags=["cost-est"])

_ESTIMATE_NOT_FOUND = "AaceClass4Estimate not found"


def _to_summary(record: AaceClass4Estimate) -> AaceClass4EstimateSummary:
    return AaceClass4EstimateSummary.model_validate(record, from_attributes=True)


def _to_response(record: AaceClass4Estimate) -> AaceClass4EstimateResponse:
    return AaceClass4EstimateResponse(
        estimate_id=record.estimate_id,
        project_id=record.project_id,
        name=record.name,
        currency=record.currency,
        exchange_rate=record.exchange_rate,
        base_total=float(record.base_total),
        p50_total=float(record.p50_total),
        p85_total=float(record.p85_total),
        created_at=record.created_at,
        input_json=AaceClass4CalcRequest.model_validate(record.input_json),
        result=AaceClass4CalcResponse.model_validate(record.result_json),
    )


@router.get("/defaults", response_model=AaceClass4DefaultsResponse)
async def get_aace_class4_defaults(
    project_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4DefaultsResponse:
    """返回指定项目的风险因子库与 A/B/D 模板默认值。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id, actor_roles=user.roles
    )
    return AaceClass4DefaultsResponse.model_validate(get_defaults())


@router.post("/calculate", response_model=AaceClass4CalcResponse)
async def calculate_aace_class4_endpoint(
    req: AaceClass4CalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4CalcResponse:
    """AACE Class 4 汇总 + 风险概率分析（只算不落库）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles
    )
    payload = req.model_dump(mode="json", exclude={"project_id"})
    try:
        result = calculate_aace_class4(payload)
    except AaceClass4InputError as exc:
        raise to_http_error(exc) from exc
    return AaceClass4CalcResponse.model_validate(result)


@router.post(
    "/estimates",
    response_model=AaceClass4EstimateResponse,
    status_code=201,
)
async def create_aace_class4_estimate_endpoint(
    req: AaceClass4EstimateCreateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4EstimateResponse:
    """保存 AACE Class 4 估算（服务端重算，不信客户端结果）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles
    )
    payload = req.model_dump(mode="json", exclude={"project_id", "name"})
    try:
        result = calculate_aace_class4(payload)
    except AaceClass4InputError as exc:
        raise to_http_error(exc) from exc
    record = await create_aace_class4_estimate(
        db,
        project_id=req.project_id,
        name=req.name,
        payload=payload,
        result=result,
        actor_id=user.user_id,
    )
    await db.commit()
    return _to_response(record)


@router.get("/estimates", response_model=AaceClass4EstimateListResponse)
async def list_aace_class4_estimates_endpoint(
    project_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4EstimateListResponse:
    """按项目列出估算（按创建时间倒序）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id, actor_roles=user.roles
    )
    records = await list_aace_class4_estimates(db, project_id=project_id)
    return AaceClass4EstimateListResponse(
        items=[_to_summary(r) for r in records]
    )


async def _get_guarded(
    db: AsyncSession, *, estimate_id: uuid.UUID, user: _Actor
) -> AaceClass4Estimate:
    record = await db.get(AaceClass4Estimate, estimate_id)
    if record is None:
        raise HTTPException(status_code=404, detail=_ESTIMATE_NOT_FOUND)
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=record.project_id,
        actor_roles=user.roles,
        not_found_message=_ESTIMATE_NOT_FOUND,
    )
    return record


@router.get(
    "/estimates/{estimate_id}", response_model=AaceClass4EstimateResponse
)
async def get_aace_class4_estimate_endpoint(
    estimate_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4EstimateResponse:
    """获取单条估算详情（含输入与完整结果）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    record = await _get_guarded(db, estimate_id=estimate_id, user=user)
    return _to_response(record)


@router.delete(
    "/estimates/{estimate_id}",
    response_model=AaceClass4EstimateDeleteResponse,
)
async def delete_aace_class4_estimate_endpoint(
    estimate_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AaceClass4EstimateDeleteResponse:
    """删除估算。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await _get_guarded(db, estimate_id=estimate_id, user=user)
    await delete_aace_class4_estimate(db, estimate_id=estimate_id)
    await db.commit()
    return AaceClass4EstimateDeleteResponse(
        estimate_id=estimate_id,
        deleted_at=datetime.now(timezone.utc),
    )
