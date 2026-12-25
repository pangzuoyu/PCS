"""P4-1-3 FLASH API：只算不落库 + 保存计算结果。

端点：
- POST /api/v1/flash/calculate（200，只算不落库）
- POST /api/v1/flash/results（201，计算并落库）
    body: { calc_type, stream_id, T_K, P_Pa, H_target?, S_target?, fluid? }
- POST /api/v1/flash/bubble（200，只算不落库）
- POST /api/v1/flash/bubble/results（201，计算并落库）
- POST /api/v1/flash/dew（200，只算不落库）
- POST /api/v1/flash/dew/results（201，计算并落库）
    body: { stream_id, mode: "T"|"P", value: float }

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
- 业务异常 → 走 core.errors.PcsError envelope（422/403/404 一致）
- 六端点共用 flash_persist 调度；只算端点 `persist=False` 不写库，
  保存端点 `persist=True` 走「守卫 → 计算 → 落库 → 状态点联动 → 出口物流 → commit」
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.schemas.calc_results import FlashCalculateResultPayload
from app.services.exceptions import PcsError
from app.services.flash import flash_persist

router = APIRouter(prefix="/flash", tags=["flash"])


# ---------------------------------------------------------------------------
# 请求/响应封装
# ---------------------------------------------------------------------------


class CalculateRequest(BaseModel):
    """POST /flash/calculate 与 /flash/results 请求体。"""

    calc_type: str = Field(
        ...,
        description=(
            "闪蒸计算类型：PT_FLASH 等温 / PH_FLASH 等焓 / "
            "PS_FLASH 等熵 / SATURATION 泡露点"
        ),
    )
    stream_id: uuid.UUID = Field(..., description="输入流 UUID（必须 DRAFT/CHECKED）")
    T_K: float | None = Field(None, description="温度 K（PT/PH/PS_FLASH + SATURATION 用）")
    P_Pa: float | None = Field(None, description="压力 Pa（PT_FLASH + SATURATION 用）")
    H_target: float | None = Field(None, description="目标焓 J/mol（PH_FLASH）")
    S_target: float | None = Field(None, description="目标熵 J/mol/K（PS_FLASH）")
    fluid: str | None = Field(
        None,
        description="流体名/CAS（SATURATION 用，例如 PROPANE / 74-98-6）",
    )


class BubbleDewRequest(BaseModel):
    """POST /flash/bubble、/flash/dew 及其 /results 保存端点请求体。"""

    stream_id: uuid.UUID = Field(..., description="输入流 UUID（必须 DRAFT/CHECKED）")
    mode: str = Field(
        ...,
        description='给定变量："T" 给 T 算 P_bubble/dew；"P" 给 P 算 T_bubble/dew',
    )
    value: float = Field(..., description="给定变量值（T_K 或 P_Pa）")


class CalculateResponse(BaseModel):
    """POST /flash/results 保存响应：calc_id + record_hash + lineage_ids + outlet。"""

    calc_id: uuid.UUID = Field(..., description="FlashResult 主键 flash_id（闪蒸计算记录 UUID）")
    calc_type: str = Field(..., description="回显计算类型")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希")
    stream_id: uuid.UUID = Field(..., description="输入流 UUID")
    lineage_ids: list[uuid.UUID] = Field(
        default_factory=list, description="DataLineage 行 ID 列表（每 source_stream 一条）"
    )
    result: FlashCalculateResultPayload = Field(
        default_factory=dict, description="计算结果（PT/PH/PS/SATURATION 形状并集）"
    )
    outlet_stream_id: uuid.UUID | None = Field(
        None, description="出口流 UUID（SATURATION 时为 null）"
    )
    outlet_stream_name: str | None = Field(None, description="出口流名称（SATURATION 时为 null）")


class BubbleDewResponse(BaseModel):
    """POST /flash/bubble/results 与 POST /flash/dew/results 保存响应。"""

    calc_id: uuid.UUID
    calc_type: str
    record_hash: str
    stream_id: uuid.UUID
    bubble_T_K: float | None = None
    bubble_P_Pa: float | None = None
    dew_T_K: float | None = None
    dew_P_Pa: float | None = None
    outlet_stream_id: uuid.UUID | None = None
    outlet_stream_name: str | None = None


class FlashComputeResponse(BaseModel):
    """POST /flash/calculate 只算不落库响应（200）。"""

    calc_type: str = Field(..., description="回显计算类型")
    stream_id: uuid.UUID = Field(..., description="输入流 UUID")
    result: FlashCalculateResultPayload = Field(
        default_factory=dict, description="计算结果（PT/PH/PS/SATURATION 形状并集）"
    )


class BubbleDewComputeResponse(BaseModel):
    """POST /flash/bubble 与 POST /flash/dew 只算不落库响应（200）。"""

    calc_type: str
    stream_id: uuid.UUID
    bubble_T_K: float | None = None
    bubble_P_Pa: float | None = None
    dew_T_K: float | None = None
    dew_P_Pa: float | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _lineage_ids(db: AsyncSession, calc_id: uuid.UUID) -> list[uuid.UUID]:
    """查 record_id=calc_id 的血缘 ID 列表（DataLineage.source_ref_id 已记录；
    返回 calc 级 lineage_id 供前端审计）。"""
    from sqlalchemy import select

    from app.models.system import DataLineage

    rows = (
        await db.execute(
            select(DataLineage.lineage_id).where(
                DataLineage.record_type == "FlashResult",
                DataLineage.record_id == calc_id,
            )
        )
    ).scalars().all()
    return list(rows)


async def _guard_stream(
    db: AsyncSession,
    user: _Actor,
    stream_id: uuid.UUID,
):
    """角色闸 + 项目守卫：stream 必须存在且属于 actor 可访问项目。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    from sqlalchemy import select

    from app.models.project import Stream

    stream_row = (
        await db.execute(select(Stream).where(Stream.stream_id == stream_id))
    ).scalar_one_or_none()
    if stream_row is None:
        raise PcsError(
            "Stream not found",
            code="SIM_STREAM_NOT_FOUND",
            status=404,
        )
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=stream_row.project_id,
        actor_roles=user.roles,
        not_found_code="SIM_STREAM_NOT_FOUND",
        not_found_message="Stream not found",
    )
    return stream_row


async def _run_calculate(
    db: AsyncSession,
    user: _Actor,
    req: CalculateRequest,
    *,
    persist: bool,
) -> dict:
    await _guard_stream(db, user, req.stream_id)
    try:
        return await flash_persist.persist_calculate(
            db,
            calc_type=req.calc_type,
            stream_id=req.stream_id,
            T_K=req.T_K,
            P_Pa=req.P_Pa,
            H_target=req.H_target,
            S_target=req.S_target,
            fluid=req.fluid,
            actor=user.user_id,
            persist=persist,
        )
    except PcsError as e:
        raise _to_http(e) from e


async def _run_bubble_dew(
    db: AsyncSession,
    user: _Actor,
    req: BubbleDewRequest,
    *,
    kind: str,
    persist: bool,
) -> dict:
    await _guard_stream(db, user, req.stream_id)
    fn = flash_persist.persist_bubble if kind == "bubble" else flash_persist.persist_dew
    try:
        return await fn(
            db,
            stream_id=req.stream_id,
            mode=req.mode,
            value=req.value,
            actor=user.user_id,
            persist=persist,
        )
    except PcsError as e:
        raise _to_http(e) from e


def _calculate_response(data: dict, lineage_ids: list[uuid.UUID]) -> CalculateResponse:
    return CalculateResponse(
        calc_id=data["calc_id"],
        calc_type=data["calc_type"],
        record_hash=data["record_hash"],
        stream_id=data["stream_id"],
        lineage_ids=lineage_ids,
        result=data.get("result", {}),
        outlet_stream_id=data.get("outlet_stream_id"),
        outlet_stream_name=data.get("outlet_stream_name"),
    )


def _bubble_dew_response(data: dict, kind: str) -> BubbleDewResponse:
    return BubbleDewResponse(
        calc_id=data["calc_id"],
        calc_type=data["calc_type"],
        record_hash=data["record_hash"],
        stream_id=data["stream_id"],
        bubble_T_K=data.get("bubble_T_K") if kind == "bubble" else None,
        bubble_P_Pa=data.get("bubble_P_Pa") if kind == "bubble" else None,
        dew_T_K=data.get("dew_T_K") if kind == "dew" else None,
        dew_P_Pa=data.get("dew_P_Pa") if kind == "dew" else None,
        outlet_stream_id=data.get("outlet_stream_id"),
        outlet_stream_name=data.get("outlet_stream_name"),
    )


# ---------------------------------------------------------------------------
# Endpoints（只算不落库 + /results 保存）
# ---------------------------------------------------------------------------


@router.post("/calculate", status_code=200, response_model=FlashComputeResponse)
async def calculate_flash(
    req: CalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FlashComputeResponse:
    """POST /api/v1/flash/calculate：PT/PH/PS_FLASH + SATURATION 只算不落库。"""
    data = await _run_calculate(db, user, req, persist=False)
    return FlashComputeResponse(
        calc_type=data["calc_type"],
        stream_id=data["stream_id"],
        result=data.get("result", {}),
    )


@router.post("/results", status_code=201, response_model=CalculateResponse)
async def create_flash_result(
    req: CalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalculateResponse:
    """POST /api/v1/flash/results：计算并落库（保存计算结果）。"""
    data = await _run_calculate(db, user, req, persist=True)
    lineage_ids = await _lineage_ids(db, data["calc_id"])
    return _calculate_response(data, lineage_ids)


@router.post("/bubble", status_code=200, response_model=BubbleDewComputeResponse)
async def calculate_bubble(
    req: BubbleDewRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BubbleDewComputeResponse:
    """POST /api/v1/flash/bubble：泡点只算不落库。"""
    data = await _run_bubble_dew(db, user, req, kind="bubble", persist=False)
    return BubbleDewComputeResponse(
        calc_type=data["calc_type"],
        stream_id=data["stream_id"],
        bubble_T_K=data.get("bubble_T_K"),
        bubble_P_Pa=data.get("bubble_P_Pa"),
    )


@router.post("/bubble/results", status_code=201, response_model=BubbleDewResponse)
async def create_bubble_result(
    req: BubbleDewRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BubbleDewResponse:
    """POST /api/v1/flash/bubble/results：泡点计算并落库。"""
    data = await _run_bubble_dew(db, user, req, kind="bubble", persist=True)
    return _bubble_dew_response(data, "bubble")


@router.post("/dew", status_code=200, response_model=BubbleDewComputeResponse)
async def calculate_dew(
    req: BubbleDewRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BubbleDewComputeResponse:
    """POST /api/v1/flash/dew：露点只算不落库。"""
    data = await _run_bubble_dew(db, user, req, kind="dew", persist=False)
    return BubbleDewComputeResponse(
        calc_type=data["calc_type"],
        stream_id=data["stream_id"],
        dew_T_K=data.get("dew_T_K"),
        dew_P_Pa=data.get("dew_P_Pa"),
    )


@router.post("/dew/results", status_code=201, response_model=BubbleDewResponse)
async def create_dew_result(
    req: BubbleDewRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BubbleDewResponse:
    """POST /api/v1/flash/dew/results：露点计算并落库。"""
    data = await _run_bubble_dew(db, user, req, kind="dew", persist=True)
    return _bubble_dew_response(data, "dew")
