"""COMMON 物性 / 许用应力 / 介质安全 端点（P3.3 / spec §3.2.3 + §3.1.2）。

端点：
- GET  /api/v1/common/materials/search           物质搜索（按名称/CAS/分子式）
- GET  /api/v1/common/materials/{cas}            物质完整物性
- GET  /api/v1/common/allowable-stress           材料许用应力（ASME B31.3 Table A-1 插值）
- GET  /api/v1/common/safety                     介质安全（毒性 + 爆炸极限）
- POST /api/v1/common/heating-value/calculate    气体热值计算（C-06 / P6-4）

ACL：读 / 写 = DESIGNER + PROCESS_CONTROLLER + SYSTEM_ADMIN。
`current_actor / require_roles / _Actor` 与 config.py 同源。
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.schemas.common import (
    AllowableStressResult,
    HeatingValueCalcRequest,
    HeatingValueCalcResponse,
    HeatingValueResultCreateRequest,
    HeatingValueResultResponse,
    MaterialDetail,
    MaterialSearchResult,
    SafetyResult,
)
from app.services.common_service import CommonService
from app.services.heating_value_persist_service import (
    HeatingValuePersistInputError,
    save_heating_value_result,
)

router = APIRouter(prefix="/common", tags=["common"])


@router.get("/materials/search", response_model=list[MaterialSearchResult])
async def search_materials(
    user: Annotated[_Actor, Depends(current_actor)],
    keyword: str = Query(..., min_length=1, description="物质名称/CAS/分子式"),
):
    """按关键字搜索 chemicals 库。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return CommonService.search_material(keyword)


@router.get("/materials/{cas}", response_model=MaterialDetail)
async def get_material(
    cas: str,
    user: Annotated[_Actor, Depends(current_actor)],
):
    """按 CAS 查完整物性（water 走 IAPWS-IF97 精确值）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return CommonService.get_material(cas)


@router.get("/allowable-stress", response_model=AllowableStressResult)
async def get_allowable_stress(
    user: Annotated[_Actor, Depends(current_actor)],
    material: str = Query(..., min_length=1, description="材料牌号（如 A106-GrB）"),
    temp_c: float = Query(..., ge=-200, le=2000, description="温度 °C"),
):
    """ASME B31.3 Table A-1 按温度插值查许用应力。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return CommonService.allowable_stress(material, temp_c)


@router.get("/safety", response_model=SafetyResult)
async def get_safety(
    user: Annotated[_Actor, Depends(current_actor)],
    cas: str = Query(..., min_length=1, description="CAS 注册号"),
):
    """介质毒性 + 爆炸极限（内置安全库）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return CommonService.safety_data(cas)


# ---------------------------------------------------------------------------
# C-06 气体热值计算（P6-4 / spec §3.2.3.6）
# ---------------------------------------------------------------------------


@router.post(
    "/heating-value/calculate",
    response_model=HeatingValueCalcResponse,
)
async def calculate_heating_value(
    payload: HeatingValueCalcRequest,
    user: Annotated[_Actor, Depends(current_actor)],
):
    """计算混合气体热值 + 烟气组成（C-06 / spec §3.2.3.6）。

    业务：GPSA FIG. 23-2 + API 5B6 公式法，按 mol 分数加权计算 HHV / LHV /
    化学计量空气 / 烟气组成；纯函数无 DB 写入（CONFIG 表 ``compound_heating_values``
    由 seed 脚本单独录入；service 层直接读取硬编码 dict + 5 min TTL cache）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与本 router 其他端点同源）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    result = CommonService.calculate_gas_heating_value(
        payload.compositions,
        payload.excess_air_pct,
    )
    return HeatingValueCalcResponse(**asdict(result))


@router.post(
    "/heating-value/results",
    response_model=HeatingValueResultResponse,
    status_code=201,
)
async def create_heating_value_result(
    req: HeatingValueResultCreateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HeatingValueResultResponse:
    """保存气体热值计算结果（POST → 201）。

    服务端按入参重新计算后落库并完成 record_hash / 血缘收口。
    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=req.project_id,
        actor_roles=list(user.roles),
    )
    try:
        sign_status_enum = RecordSignStatus9(req.sign_status)
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="HEATING_VALUE_RESULT_SIGN_STATUS_INVALID",
                message=f"sign_status={req.sign_status!r} 非法：{e}",
                status=422,
            )
        ) from e
    actor_id = getattr(user, "id", None) or getattr(user, "user_id", None)
    try:
        record = await save_heating_value_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            standard_profile_code=req.standard_profile_code,
            calc_type=req.calc_type,
            compositions=req.compositions,
            excess_air_pct=req.excess_air_pct,
            sign_status=sign_status_enum,
            created_by=actor_id,
        )
    except HeatingValuePersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e

    return HeatingValueResultResponse.model_validate(record, from_attributes=True)
