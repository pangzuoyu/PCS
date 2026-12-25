"""P6-1 Task 10 调节阀 Cv 计算 API：POST /api/v1/cv/calculate 端点契约。

按 PCS-PLAN-P6-BATCH.md §Task 10 + SPEC §3.2.1.1~1.4 + §3.2.1.6 + ADR-0022 V1.0：

端点：
- POST /api/v1/cv/calculate
    body: CvCalculateRequest（21+ 字段；SPEC §3.2.1.1~1.4）
    response: CvCalculateResponse（cv_result_id + outlet_stream_id）

设计要点：
- 业务异常 → Pydantic ValidationError（422 默认 envelope）；自定义 CvService 抛
  ValueError → 转 422 envelope（CV_INVALID_INPUT）
- 复用 CvService.persist_calculate（Task 9）：调 CvEngine + 落 cv_results +
  record_hash + outlet stream（DEVICE_CALCULATED + FRICTION_PRESSURE_DROP）
- 不做 ACL / 工况守卫（PSV 才需要；CV 是设备计算，不涉 DRAFT→CHECKED 锁）

不做：
- 不调 cv_api 自身（cv_persist 已直调 CvEngine）
- 不写 record_hash 算法（service 层复用 calc_lineage.compute_record_hash）
- 不实现 CvEngine 计算（Task 8 已交付）
- 不做 RESTRICTION 三件套（Task 12-14）
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor
from app.core.errors import PcsError
from app.db.session import get_db
from app.models.project import Stream
from app.schemas.cv import (
    CvCalculateRequest,
    CvCalculateResponse,
    CvCalculateResultResponse,
)
from app.services.cv.cv_persist import CvService
from app.services.cv.cv_phase_rules import missing_phase_params

router = APIRouter(prefix="/cv", tags=["cv"])


def _validate_missing_phase(req: CvCalculateRequest) -> dict:
    payload_in = req.model_dump()
    missing = missing_phase_params(req.fluid_phase, payload_in)
    if missing:
        raise PcsError(
            code="CV_INVALID_INPUT",
            message=(
                f"{req.fluid_phase} 路径缺少必填参数：{'、'.join(missing)}"
                f"（缺省 / 显式 null 都无法计算）"
            ),
            status=422,
        )
    return payload_in


def _approximation_note(fluid_phase: str) -> str | None:
    return (
        "两相流（TWO_PHASE）当前按**气相近似分支**计算"
        "（IEC 60534-2-1 §6.3 单相气体公式）⇒ 结果为**近似值**；"
        "两相流详细法待 P6+。"
        if fluid_phase == "TWO_PHASE"
        else None
    )


@router.post(
    "/calculate",
    response_model=CvCalculateResultResponse,
)
async def cv_calculate(
    req: CvCalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: AsyncSession = Depends(get_db),
) -> CvCalculateResultResponse:
    """POST /api/v1/cv/calculate：调节阀 Cv 单工况计算（只算不落库）。"""
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=user.roles,
    )
    payload_in = _validate_missing_phase(req)
    try:
        payload = CvService.compute_calculate(payload_in)
    except ValueError as e:
        raise PcsError(code="CV_INVALID_INPUT", message=str(e), status=422) from e

    return CvCalculateResultResponse(
        fluid_phase=payload["fluid_phase"],
        Cv_calculated=payload["Cv_calculated"],
        Cv_selected=payload["Cv_selected"],
        choked=payload["choked"],
        cavitation=payload["cavitation"],
        flashing=payload["flashing"],
        noise_sil_db=payload["noise_sil_db"],
        fl=payload.get("fl"),
        flash_steam_rate_kg_s=payload.get("flash_steam_rate_kg_s"),
        masonelian_model=payload.get("masonelian_model"),
        approximation_note=_approximation_note(req.fluid_phase),
        standard_profile_code=payload["standard_profile_code"],
        design_stage=payload["design_stage"],
    )


@router.post(
    "/results",
    status_code=201,
    response_model=CvCalculateResponse,
)
async def cv_create_result(
    req: CvCalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: AsyncSession = Depends(get_db),
) -> CvCalculateResponse:
    """POST /api/v1/cv/results：调节阀 Cv 单工况计算并落库。"""
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=user.roles,
    )
    payload_in = _validate_missing_phase(req)
    try:
        cv_result = await CvService.persist_calculate(
            db,
            source_stream_id=req.source_stream_id,
            request=payload_in,
            # 批 4b（TODO-026）：客户端透传的数据表子结构（不进 engine_kwargs）
            data_sheet_json=(
                req.data_sheet_json.model_dump()
                if req.data_sheet_json is not None
                else None
            ),
        )
    except ValueError as e:
        raise PcsError(code="CV_INVALID_INPUT", message=str(e), status=422) from e

    outlet = (
        await db.execute(
            select(Stream)
            .where(
                Stream.upstream_stream_id == req.source_stream_id,
                Stream.stream_properties_json["device"].as_string()
                == f"CV-{cv_result.tag_number}",
            )
            .order_by(Stream.created_at.desc(), Stream.stream_id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if outlet is None:
        raise PcsError(
            code="CV_CALC_FAILED",
            message="出口流未落库（内部错误）",
            status=500,
        )

    return CvCalculateResponse(
        cv_result_id=cv_result.cv_id,
        tag_number=cv_result.tag_number,
        fluid_phase=cv_result.fluid_phase,
        Cv_calculated=cv_result.Cv_calculated,
        Cv_selected=cv_result.Cv_selected,
        choked=cv_result.choked,
        cavitation=cv_result.cavitation,
        flashing=cv_result.flashing,
        noise_sil_db=cv_result.noise_sil_db,
        fl=(cv_result.output_json or {}).get("fl"),
        flash_steam_rate_kg_s=(cv_result.output_json or {}).get("flash_steam_rate_kg_s"),
        masonelian_model=cv_result.masonelian_model,
        approximation_note=_approximation_note(req.fluid_phase),
        standard_profile_code=cv_result.standard_profile_code,
        design_stage=cv_result.design_stage.value
        if hasattr(cv_result.design_stage, "value")
        else str(cv_result.design_stage),
        record_hash=cv_result.record_hash,
        outlet_stream_id=outlet.stream_id,
    )

__all__ = ["router"]
