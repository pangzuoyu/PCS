"""P4-2-5 PIPE 计算链 API。

端点：
- POST /api/v1/pipe/calc-chain（只计算，不落库）
    body: PipeChainRequest
    response: { "result": dict }
- POST /api/v1/pipe/results（保存计算结果）
    body: PipeChainRequest（服务端重算后落库 piping_results + outlet_stream）
    response: { "chain_result_id": uuid, "outlet_stream_id": uuid,
                "record_hash": str, "sign_status": "DRAFT", "result": dict }

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
- 三步守卫复用 P4-0-3 ``check_calc_inputs``：非 DRAFT/CHECKED → 403 / 不可靠 → 422 /
  不存在 → 404
- 落库只走 ``POST /results`` ⇒ ``persist_pipe_chain_result``：piping_results + outlet_stream
- 提交校审复用通用 ``POST /records/PipingResult/{id}/submit-approval``
- 业务异常 → 走 core.errors.PcsError envelope
"""
from __future__ import annotations

import dataclasses
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import to_value
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.models.config_domain import PipeClass
from app.models.project import Stream
from app.schemas.calc_results import PipeChainResultPayload
from app.services.atmosphere import resolve_atmosphere_pa, row_atmosphere_pa
from app.services.calc_entry import check_calc_inputs
from app.services.exceptions import PcsError
from app.services.pipe.pipe_chain_persist import persist_pipe_chain_result
from app.services.pipe.pipe_chain_service import (
    FluidPhase,
    PipeChainInput,
    PipeSegmentInput,
    calc_chain,
)
from app.services.pipe.pipe_selection_service import (
    allowed_dns_for_pipe_class,
    size_pipe,
)
from app.services.pipe.pressure_drop_service import Fitting
from app.services.pressure_unit import mpag_gauge_to_pa_abs

router = APIRouter(prefix="/pipe", tags=["pipe"])


# ---------------------------------------------------------------------------
# 请求/响应封装
# ---------------------------------------------------------------------------


class SegmentRequest(BaseModel):
    """单管段请求。"""

    fluid_phase: FluidPhase = Field(
        ..., description="流体相态：LIQUID 液相 / VAPOR 气相 / TWO_PHASE 两相"
    )
    mass_flow_kg_s: float = Field(..., description="单相质量流量 (kg/s)")
    density_kg_m3: float = Field(..., description="单相密度 (kg/m³)")
    viscosity_pa_s: float = Field(..., description="单相动力粘度 (Pa·s)")
    pipe_diameter_m: float = Field(..., description="管内径 (m)")
    pipe_roughness_m: float = Field(..., description="绝对粗糙度 (m)")
    length_m: float = Field(..., description="直管长度 (m)")
    inclination_deg: float = Field(0.0, description="倾角 (°；0=水平，90=向上)")
    elevation_change_m: float = Field(0.0, description="高程变化 (m；正=向上)")
    # 两相段（仅 TWO_PHASE 必填）
    surface_tension_n_m: float | None = None
    liquid_density_kg_m3: float | None = None
    liquid_viscosity_pa_s: float | None = None
    gas_density_kg_m3: float | None = None
    gas_viscosity_pa_s: float | None = None
    liquid_mass_flow_kg_s: float | None = None
    gas_mass_flow_kg_s: float | None = None
    # 单相 fittings
    fittings: list[Fitting] = Field(
        default_factory=list, description="单相管件列表（弯头/三通/异径/阀门）"
    )


class CalcChainRequest(BaseModel):
    """POST /pipe/calc-chain 请求体。"""

    project_id: uuid.UUID = Field(..., description="项目 UUID")
    workspace_id: uuid.UUID = Field(..., description="工作区 UUID")
    source_stream_id: uuid.UUID = Field(..., description="入口流 UUID（必须 DRAFT/CHECKED）")
    tag_number: str = Field(..., description="链位号（写入 piping_results.line_no）")
    selected_dn: int | None = Field(
        None, description="选用公称直径 DN（来自选型结果，用于按项目单位制落库 line_size）"
    )
    pipe_class_id: str | None = Field(
        None, description="管道等级表 class_id（来自等级表选择，用于落库 material_class）"
    )
    pipe_grade: str | None = Field(
        None, description="管道等级代码（来自等级表选择，写入 piping_results.pipe_grade）"
    )
    fluid_code: str | None = Field(
        None, description="物流代码（项目符号表）"
    )
    inlet_pressure_pa: float | None = Field(
        None,
        description="入口压力 (Pa；None 时从 source_stream.press 读取)",
    )
    inlet_temperature_K: float | None = Field(
        None, description="入口温度 (K；预留，本批不参与热损失)"
    )
    parallel_branches: int = Field(1, description="并联支路数（本批仅支持 = 1）")
    segments: list[SegmentRequest] = Field(..., description="管段列表（≥ 1）")


class CalcChainResponse(BaseModel):
    """POST /pipe/calc-chain 响应（只计算，不落库）。"""

    result: PipeChainResultPayload = Field(
        default_factory=dict, description="链计算结果"
    )


class PipeSizingRequest(BaseModel):
    """POST /pipe/sizing 请求体：原始工艺输入（前端不暴露选型公式）。"""

    project_id: uuid.UUID = Field(..., description="项目 UUID")
    method: Literal["velocity", "dp"] = Field(
        ..., description="选型方法：velocity 按流速 / dp 按允许压降"
    )
    pipe_class_id: str | None = Field(
        None, description="管道等级 class_id（None 时用标准 DN + STD 壁厚）"
    )
    flow_mode: Literal["SINGLE", "TWO_PHASE"] = Field("SINGLE", description="单相/两相")
    # 单相
    max_mass_flow_kg_h: float | None = None
    normal_mass_flow_kg_h: float | None = None
    max_flow_factor: float | None = 1.1
    density_kg_m3: float | None = None
    viscosity_cp: float | None = None
    viscosity_cst: float | None = None
    roughness_mm: float | None = 0.046
    # 两相
    gas_mass_flow_kg_h: float | None = None
    liquid_mass_flow_kg_h: float | None = None
    gas_density_kg_m3: float | None = None
    liquid_density_kg_m3: float | None = None
    homogeneous_density_kg_m3: float | None = None
    liquid_viscosity_cp: float | None = None
    # 目标
    target_velocity_m_s: float | None = None
    allowable_dp_per_100m_kpa: float | None = None


class PipeSizingCandidateResponse(BaseModel):
    dn: int
    inner_diameter_mm: float
    wall_thickness_mm: float | None = None
    schedule_label: str | None = None
    velocity_m_s: float
    dp_per_100m_kpa: float
    reynolds: float
    friction_factor: float


class PipeSizingResponse(BaseModel):
    method: str
    required_diameter_mm: float | None = None
    target_velocity_m_s: float | None = None
    allowable_dp_per_100m_kpa: float | None = None
    recommended_dn: int
    allowed_dns: list[int]
    candidate: PipeSizingCandidateResponse


class PipeChainSaveResponse(BaseModel):
    """POST /pipe/results 响应（保存计算结果）。"""

    chain_result_id: uuid.UUID = Field(
        ..., description="PipingResult 主键 pipe_id（管段链计算结果 UUID）"
    )
    outlet_stream_id: uuid.UUID = Field(..., description="出口流 UUID")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希")
    sign_status: str = Field(..., description="记录签署状态（保存后为 DRAFT）")
    result: PipeChainResultPayload = Field(
        default_factory=dict, description="链计算结果"
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _segment_req_to_dataclass(req: SegmentRequest) -> PipeSegmentInput:
    """SegmentRequest → PipeSegmentInput dataclass。"""
    return PipeSegmentInput(
        fluid_phase=req.fluid_phase,
        mass_flow_kg_s=req.mass_flow_kg_s,
        density_kg_m3=req.density_kg_m3,
        viscosity_pa_s=req.viscosity_pa_s,
        pipe_diameter_m=req.pipe_diameter_m,
        pipe_roughness_m=req.pipe_roughness_m,
        length_m=req.length_m,
        inclination_deg=req.inclination_deg,
        elevation_change_m=req.elevation_change_m,
        surface_tension_n_m=req.surface_tension_n_m,
        liquid_density_kg_m3=req.liquid_density_kg_m3,
        liquid_viscosity_pa_s=req.liquid_viscosity_pa_s,
        gas_density_kg_m3=req.gas_density_kg_m3,
        gas_viscosity_pa_s=req.gas_viscosity_pa_s,
        liquid_mass_flow_kg_s=req.liquid_mass_flow_kg_s,
        gas_mass_flow_kg_s=req.gas_mass_flow_kg_s,
        fittings=list(req.fittings),
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


async def _compute_pipe_chain(
    req: CalcChainRequest,
    user: _Actor,
    db: AsyncSession,
) -> tuple[PipeChainInput, object]:
    """校验 + 计算链输入；只读，不落库。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )

    # 1. 三步守卫
    await check_calc_inputs(db, [req.source_stream_id])

    # 2. 读源流取 press / temp
    source = await db.get(Stream, req.source_stream_id)
    if source is None:
        raise CorePcsError(
            code="SIM_STREAM_NOT_FOUND",
            message=f"源流 {req.source_stream_id} 不存在",
            status=404,
        )
    # ⚠️ **批 K（K-1）改口径**：`source.press` 是 **MPaG 表压**
    #   （spec DICT-007-SUP-011 §4.4）⇒ ⇒ ⇒ 此前**直接当 Pa 用**（差 10⁶ 倍）
    #   ⇒ ⇒ ⇒ 现在先转成**绝对压力 Pa**（管道计算要绝对压力）。
    # ⚠️ **批 L · TODO-260**：表压 MPaG ⇒ 绝对 Pa 的**基准**取项目 BEDD 气压。
    # ⚠️ **批 M · TODO-264**：**行自带基准优先** —— 源流的 `press` 是**写入时
    # 钉死**基准后落的库 ⇒ ⇒ ⇒ 事后改项目 BEDD 气压 ⇒ ⇒ ⇒ 这行的含义不变
    # ⇒ ⇒ ⇒ 读的时候必须用**它自己的**基准（NULL ⇒ 回落项目当前基准）。
    atmosphere_pa = row_atmosphere_pa(
        source, await resolve_atmosphere_pa(db, req.project_id)
    )
    inlet_p = (
        req.inlet_pressure_pa
        if req.inlet_pressure_pa is not None
        else mpag_gauge_to_pa_abs(source.press, atmosphere_pa=atmosphere_pa)
        if source.press is not None
        else None
    )
    if inlet_p is None or inlet_p <= 0.0:
        raise CorePcsError(
            code="PIPE_CHAIN_INPUT_ERROR",
            message="inlet_pressure_pa 未提供且源流 press 不可用",
            status=422,
        )

    # 3. calc_chain
    segments_dc = [_segment_req_to_dataclass(s) for s in req.segments]
    chain_inp = PipeChainInput(
        project_id=req.project_id,
        workspace_id=req.workspace_id,
        source_stream_id=req.source_stream_id,
        tag_number=req.tag_number,
        segments=segments_dc,
        inlet_pressure_pa=float(inlet_p),
        inlet_temperature_K=req.inlet_temperature_K,
        parallel_branches=req.parallel_branches,
        selected_dn=req.selected_dn,
        pipe_class_id=req.pipe_class_id,
        pipe_grade=req.pipe_grade,
        fluid_code=req.fluid_code,
    )
    try:
        chain_res = calc_chain(chain_inp)
    except PcsError as e:
        raise _to_http(e) from e
    return chain_inp, chain_res


@router.post(
    "/calc-chain",
    response_model=CalcChainResponse,
)
async def calc_pipe_chain(
    req: CalcChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalcChainResponse:
    """POST /api/v1/pipe/calc-chain：链式管道压降计算（只计算，不落库）。"""
    _chain_inp, chain_res = await _compute_pipe_chain(req, user, db)
    return CalcChainResponse(result=dataclasses.asdict(chain_res))


@router.post(
    "/results",
    status_code=201,
    response_model=PipeChainSaveResponse,
)
async def save_pipe_chain_result(
    req: CalcChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipeChainSaveResponse:
    """POST /api/v1/pipe/results：保存计算结果（重算后写 piping_results + outlet 流）。"""
    chain_inp, chain_res = await _compute_pipe_chain(req, user, db)
    try:
        row, outlet = await persist_pipe_chain_result(db, chain_inp, chain_res)
    except PcsError as e:
        raise _to_http(e) from e
    await db.commit()
    return PipeChainSaveResponse(
        chain_result_id=row.pipe_id,
        outlet_stream_id=outlet.stream_id,
        record_hash=row.record_hash,
        sign_status=to_value(row.sign_status),
        result=dataclasses.asdict(chain_res),
    )


@router.post(
    "/sizing",
    response_model=PipeSizingResponse,
)
async def size_pipe_endpoint(
    req: PipeSizingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipeSizingResponse:
    """POST /api/v1/pipe/sizing：按流速/允许压降选管径（只计算，不落库）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=req.project_id,
        actor_roles=list(user.roles),
    )
    pipe_class = None
    if req.pipe_class_id:
        pipe_class = await db.get(PipeClass, req.pipe_class_id)
        if pipe_class is None:
            raise CorePcsError(
                code="PIPE_CLASS_NOT_FOUND",
                message=f"管道等级 {req.pipe_class_id} 不存在",
                status=404,
            )
    inputs = req.model_dump(exclude={"project_id", "method", "pipe_class_id"})
    try:
        outcome = size_pipe(inputs, req.method, pipe_class)
    except PcsError as e:
        raise _to_http(e) from e
    allowed = allowed_dns_for_pipe_class(
        getattr(pipe_class, "dn_series_json", None) if pipe_class else None,
        getattr(pipe_class, "sch_series_json", None) if pipe_class else None,
    )
    cand = outcome.candidate
    return PipeSizingResponse(
        method=outcome.method,
        required_diameter_mm=outcome.required_diameter_mm,
        target_velocity_m_s=outcome.target_velocity_m_s,
        allowable_dp_per_100m_kpa=outcome.allowable_dp_per_100m_kpa,
        recommended_dn=outcome.recommended_dn,
        allowed_dns=allowed,
        candidate=PipeSizingCandidateResponse(
            dn=cand.dn,
            inner_diameter_mm=cand.inner_diameter_mm,
            wall_thickness_mm=cand.wall_thickness_mm,
            schedule_label=cand.schedule_label,
            velocity_m_s=cand.velocity_m_s,
            dp_per_100m_kpa=cand.dp_per_100m_kpa,
            reynolds=cand.reynolds,
            friction_factor=cand.friction_factor,
        ),
    )


__all__ = ["router"]
