"""P4-4-4 PUMP 链 API。

端点：
- POST /api/v1/pump/calc-chain（只计算，不落库）
    body: PumpChainRequest
    response: { "result": dict }
- POST /api/v1/pump/results（保存计算结果）
    body: PumpChainRequest（服务端重算后落库 pump_results + outlet_stream）
    response: { "pump_result_id": uuid, "outlet_stream_id": uuid,
                "record_hash": str, "sign_status": "DRAFT", "result": dict }

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
- 三步守卫复用 P4-0-3 ``check_calc_inputs``：非 DRAFT/CHECKED → 403 / 不可靠 → 422 /
  不存在 → 404
- 落库只走 ``POST /results`` ⇒ ``persist_pump_chain_result``：pump_results + outlet_stream
- 提交校审复用通用 ``POST /records/PumpResult/{id}/submit-approval``
- 业务异常 → 走 core.errors.PcsError envelope
"""
from __future__ import annotations

import dataclasses
import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import to_value
from app.db.session import get_db
from app.schemas.calc_results import PumpChainResultPayload
from app.schemas.data_sheet import TurbineDataSheet
from app.schemas.payload_base import none_is_absent
from app.services.calc_entry import check_calc_inputs
from app.services.exceptions import PcsError
from app.services.pipe.pipe_chain_service import PipeChainInput  # 复用类型
from app.services.pipe.pressure_drop_service import Fitting
from app.services.pump.curve_service import PumpCurve, PumpCurvePoint
from app.services.pump.pump_chain_persist import persist_pump_chain_result
from app.services.pump.pump_chain_service import (
    PumpChainInput,
    PumpChainInputError,
)
from app.services.pump.pump_chain_service import (
    calc_pump_chain as _calc_pump_chain,
)
from app.services.pump.pump_sizing_service import (
    PumpSizingInput,
    calc_pump_sizing,
)
from app.services.pump.pump_system_service import (
    PumpSystemInput,
    calc_pump_system,
)

router = APIRouter(prefix="/pump", tags=["pump"])


# ---------------------------------------------------------------------------
# 请求/响应封装
# ---------------------------------------------------------------------------


class PipeChainRef(BaseModel):
    """管段链引用（API 层弱类型：完整 dict 透传给 service；此处复用最小入口）。"""

    segments: list[dict[str, Any]] = Field(..., description="管段列表（≥ 1）")
    inlet_pressure_pa: float | None = Field(
        None, description="入口压力 (Pa；None 时由 service 兜底)"
    )
    inlet_temperature_K: float | None = Field(None, description="入口温度 (K)")
    parallel_branches: int = Field(1, description="并联支路数（本批仅支持 = 1）")


class CurvePointRequest(BaseModel):
    """曲线单点请求。"""

    flow_m3_s: float
    head_m: float
    efficiency: float
    npshr_m: float


class PumpCurveRequest(BaseModel):
    """厂家泵曲线请求。"""

    pump_tag: str
    pump_type: str = Field(
        "CENTRIFUGAL",
        description="泵类型：CENTRIFUGAL 离心 / MIXED_FLOW 混流 / AXIAL 轴流",
    )
    api610_type: str = Field(
        "OH2", description="API 610 泵型：OH2/OH3/BB1/BB3/VS1"
    )
    speed_rpm: float = 2950.0
    points: list[CurvePointRequest] = Field(
        ..., min_length=2, description="泵特性曲线点（至少 2 点）"
    )
    rated_flow_m3_s: float
    rated_head_m: float
    rated_efficiency: float


class PumpSystemInputRequest(BaseModel):
    """排出口系统原始条件（管径 DN / 净扬程 / 调节阀压降由服务端计算）。"""

    suction_vessel_pressure_mpa: float
    discharge_vessel_pressure_mpa: float
    suction_liquid_level_m: float
    discharge_liquid_level_m: float
    pump_centre_elevation_m: float
    suction_pipe_dn_mm: float
    suction_pipe_length_m: float
    suction_fittings: list[Fitting] = Field(default_factory=list)
    suction_roughness_mm: float = 0.046
    suction_equipment_dp_kpa: float = 0.0
    suction_strainer_dp_kpa: float = 0.0
    discharge_pipe_length_m: float = 0.0
    discharge_fittings: list[Fitting] = Field(default_factory=list)
    discharge_roughness_mm: float = 0.046
    discharge_equipment_dp_kpa: float = 0.0
    discharge_flow_element_dp_kpa: float = 0.0
    discharge_equipment_items_dp_kpa: dict[str, float] = Field(
        default_factory=dict,
        description="出口设备分项压降 (kPa)；control_valve 键会被忽略（不可输入）",
    )
    design_margin_head_pct: float = 0.0
    target_velocity_m_s: float = 3.0


class PumpSizingSummaryRequest(BaseModel):
    """POST /pump/sizing-summary 请求体（WS-CA-PR-015 泵选型汇总，SI 单位）。"""

    model_config = ConfigDict(extra="forbid")

    fluid_density_kg_m3: float = Field(..., description="流体密度 (kg/m³)")
    fluid_viscosity_cp: float = Field(..., description="流体动力粘度 (cP)")
    vapor_pressure_kpa: float = Field(..., description="最大温度下饱和蒸气压 (kPa abs)")
    suction_vessel_pressure_kpa: float = Field(..., description="吸入容器压力 (kPa abs)")
    discharge_vessel_pressure_kpa: float = Field(..., description="排出容器压力 (kPa abs)")
    flow_m3_h: float | None = Field(None, description="正常体积流量 (m³/h)，与质量流量二选一")
    mass_flow_kg_h: float | None = Field(None, description="正常质量流量 (kg/h)，与体积流量二选一")
    design_flow_margin_pct: float = Field(0.0, description="流量设计裕量 (%)")
    fluid_temperature_c: float | None = Field(None, description="流体温度 (°C)")
    suction_liquid_level_m: float = Field(0.0, description="吸入液面标高 (m)")
    discharge_liquid_level_m: float = Field(0.0, description="排出液面标高 (m)")
    pump_centre_elevation_m: float = Field(0.0, description="泵中心线标高 (m)")
    suction_equipment_dp_kpa: float = Field(0.0, description="吸入侧设备压降 (kPa)")
    suction_line_dp_kpa: float = Field(0.0, description="吸入侧管线/管件压降 (kPa)")
    npsh_design_margin_m: float = Field(0.0, description="NPSH 设计裕量 (m 液柱)")
    npsh_required_m: float | None = Field(None, description="必需 NPSH (m 液柱)")
    discharge_density_kg_m3: float | None = Field(
        None, description="排出侧静压用密度 (kg/m³)；None 时用流体密度"
    )
    discharge_equipment_dp_kpa: float = Field(0.0, description="排出侧设备压降 (kPa)")
    discharge_flow_element_dp_kpa: float = Field(0.0, description="流量元件压降 (kPa)")
    discharge_line_dp_kpa: float = Field(0.0, description="排出侧管线/管件压降 (kPa)")
    discharge_control_valve_allowance_kpa: float = Field(
        0.0, description="控制阀压降 allowance (kPa)"
    )
    discharge_design_margin_kpa: float = Field(0.0, description="排出侧扬程设计裕量 (kPa)")
    pump_speed_rpm: float = Field(1500.0, description="泵转速 (rpm)")
    pump_efficiency: float | None = Field(
        None, description="泵效率 (0~1)；None 时用 select_pump 效率估算"
    )
    number_of_stages: int = Field(1, description="级数")
    impeller_diameter_mm: float | None = Field(None, description="叶轮直径 (mm)")


class PumpSizingResultResponse(BaseModel):
    """WS-CA-PR-015 泵选型汇总结果（015 表全部计算列）。"""

    normal_flow_m3_h: float
    design_flow_m3_h: float
    design_flow_m3_s: float
    suction_static_head_kpa: float
    suction_pressure_kpa: float
    suction_head_m: float
    npsh_available_kpa: float
    npsh_available_m: float
    npsh_design_margin_kpa: float
    npsh_available_design_kpa: float
    npsh_available_design_m: float
    npsh_required_m: float | None
    npsh_margin_to_required_m: float | None
    npsh_check_result: Literal["PASS", "FAIL"]
    discharge_static_head_kpa: float
    discharge_pressure_kpa: float
    discharge_head_m: float
    differential_pressure_kpa: float
    differential_pressure_bar: float
    differential_head_m: float
    hydraulic_power_kw: float
    pump_efficiency: float
    estimated_power_kw: float
    number_of_stages: int
    specific_speed_si: float
    specific_speed_class: str
    pump_type: str
    api610_type: str
    impeller_diameter_mm: float | None
    formula_ref: dict[str, str]


class PumpSizingSummaryResponse(BaseModel):
    """POST /pump/sizing-summary 响应体。"""

    result: PumpSizingResultResponse


class CalcChainRequest(BaseModel):
    """POST /pump/calc-chain 请求体。"""

    project_id: uuid.UUID
    workspace_id: uuid.UUID
    source_stream_id: uuid.UUID
    tag_number: str
    flow_m3_s: float
    head_m: float | None = None
    fluid_density_kg_m3: float
    fluid_viscosity_pa_s: float
    pump_curve: PumpCurveRequest
    vapor_pressure_pa: float
    system_pressure_pa: float
    suction_pipe_chain: PipeChainRef
    discharge_pipe_chain: PipeChainRef | None = None
    system_input: PumpSystemInputRequest | None = None
    speed_rpm: float = 2950.0
    elevation_change_m: float = 0.0
    efficiency_target: float | None = None
    # 批 4b（TODO-026）：PCS-DICT-007-SUP-006 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: TurbineDataSheet | None = Field(
        default=None,
        description="PCS-DICT-007-SUP-006 §2.1 turbine_data_sheet_json（客户端透传）",
        exclude_if=none_is_absent,
    )


class CalcChainResponse(BaseModel):
    """POST /pump/calc-chain 响应（只计算，不落库）。"""

    result: PumpChainResultPayload


class PumpChainSaveResponse(BaseModel):
    """POST /pump/results 响应（保存计算结果）。"""

    pump_result_id: uuid.UUID
    outlet_stream_id: uuid.UUID
    record_hash: str
    sign_status: str
    result: PumpChainResultPayload


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _curve_req_to_dataclass(req: PumpCurveRequest) -> PumpCurve:
    """PumpCurveRequest → PumpCurve dataclass。"""
    points = tuple(
        PumpCurvePoint(
            flow_m3_s=p.flow_m3_s,
            head_m=p.head_m,
            efficiency=p.efficiency,
            npshr_m=p.npshr_m,
        )
        for p in req.points
    )
    return PumpCurve(
        pump_tag=req.pump_tag,
        pump_type=req.pump_type,  # type: ignore[arg-type]
        api610_type=req.api610_type,  # type: ignore[arg-type]
        speed_rpm=req.speed_rpm,
        points=points,
        rated_flow_m3_s=req.rated_flow_m3_s,
        rated_head_m=req.rated_head_m,
        rated_efficiency=req.rated_efficiency,
    )


def _pipe_chain_ref_to_dc(
    ref: PipeChainRef,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    source_stream_id: uuid.UUID,
    tag_number: str,
) -> PipeChainInput:
    """PipeChainRef → PipeChainInput dataclass（透传 segments 列表 dict）。"""
    from app.services.pipe.pipe_chain_service import (
        PipeSegmentInput,
    )

    segments: list[PipeSegmentInput] = []
    for seg in ref.segments:
        raw_fittings = seg.get("fittings") or []
        fittings = [
            Fitting(
                type=f["type"],
                K=f.get("K"),
                quantity=int(f.get("quantity", 1)),
            )
            for f in raw_fittings
        ]
        segments.append(
            PipeSegmentInput(
                fluid_phase=seg.get("fluid_phase", "LIQUID"),
                mass_flow_kg_s=seg["mass_flow_kg_s"],
                density_kg_m3=seg["density_kg_m3"],
                viscosity_pa_s=seg["viscosity_pa_s"],
                pipe_diameter_m=seg["pipe_diameter_m"],
                pipe_roughness_m=seg["pipe_roughness_m"],
                length_m=seg["length_m"],
                inclination_deg=seg.get("inclination_deg", 0.0),
                elevation_change_m=seg.get("elevation_change_m", 0.0),
                surface_tension_n_m=seg.get("surface_tension_n_m"),
                liquid_density_kg_m3=seg.get("liquid_density_kg_m3"),
                liquid_viscosity_pa_s=seg.get("liquid_viscosity_pa_s"),
                gas_density_kg_m3=seg.get("gas_density_kg_m3"),
                gas_viscosity_pa_s=seg.get("gas_viscosity_pa_s"),
                liquid_mass_flow_kg_s=seg.get("liquid_mass_flow_kg_s"),
                gas_mass_flow_kg_s=seg.get("gas_mass_flow_kg_s"),
                fittings=fittings,
            )
        )
    inlet_p = ref.inlet_pressure_pa
    if inlet_p is None:
        inlet_p = 200_000.0  # 占位；NPSHa 算的是相对差，对 inlet P 不敏感
    return PipeChainInput(
        project_id=project_id,
        workspace_id=workspace_id,
        source_stream_id=source_stream_id,
        tag_number=tag_number,
        segments=segments,
        inlet_pressure_pa=inlet_p,
        inlet_temperature_K=ref.inlet_temperature_K,
        parallel_branches=ref.parallel_branches,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


async def _compute_pump_chain(
    req: CalcChainRequest,
    user: _Actor,
    db: AsyncSession,
) -> tuple[PumpChainInput, object]:
    """校验 + 计算泵链输入；只读，不落库。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=actor_roles_list,
    )

    # 1. 三步守卫
    await check_calc_inputs(db, [req.source_stream_id])

    # 2. 构造 service 入参
    suction_dc = _pipe_chain_ref_to_dc(
        req.suction_pipe_chain,
        project_id=req.project_id,
        workspace_id=req.workspace_id,
        source_stream_id=req.source_stream_id,
        tag_number=f"{req.tag_number}-SUC",
    )
    discharge_dc = (
        _pipe_chain_ref_to_dc(
            req.discharge_pipe_chain,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            source_stream_id=req.source_stream_id,
            tag_number=f"{req.tag_number}-DIS",
        )
        if req.discharge_pipe_chain is not None
        else None
    )
    curve_dc = _curve_req_to_dataclass(req.pump_curve)

    system_res = None
    head_m = req.head_m
    elevation_change_m = req.elevation_change_m
    if req.system_input is not None:
        si = req.system_input
        try:
            system_res = calc_pump_system(
                PumpSystemInput(
                    flow_m3_s=req.flow_m3_s,
                    density_kg_m3=req.fluid_density_kg_m3,
                    viscosity_pa_s=req.fluid_viscosity_pa_s,
                    suction_vessel_pressure_mpa=si.suction_vessel_pressure_mpa,
                    discharge_vessel_pressure_mpa=si.discharge_vessel_pressure_mpa,
                    suction_liquid_level_m=si.suction_liquid_level_m,
                    discharge_liquid_level_m=si.discharge_liquid_level_m,
                    pump_centre_elevation_m=si.pump_centre_elevation_m,
                    suction_pipe_dn_mm=si.suction_pipe_dn_mm,
                    suction_pipe_length_m=si.suction_pipe_length_m,
                    suction_fittings=list(si.suction_fittings),
                    suction_roughness_mm=si.suction_roughness_mm,
                    suction_equipment_dp_kpa=si.suction_equipment_dp_kpa,
                    suction_strainer_dp_kpa=si.suction_strainer_dp_kpa,
                    discharge_pipe_length_m=si.discharge_pipe_length_m,
                    discharge_fittings=list(si.discharge_fittings),
                    discharge_roughness_mm=si.discharge_roughness_mm,
                    discharge_equipment_dp_kpa=si.discharge_equipment_dp_kpa,
                    discharge_flow_element_dp_kpa=si.discharge_flow_element_dp_kpa,
                    discharge_equipment_items_dp_kpa=si.discharge_equipment_items_dp_kpa,
                    design_margin_head_pct=si.design_margin_head_pct,
                    target_velocity_m_s=si.target_velocity_m_s,
                ),
                project_id=req.project_id,
            )
        except PcsError as e:
            raise _to_http(e) from e
        head_m = system_res.design_head_m
        elevation_change_m = si.pump_centre_elevation_m - si.suction_liquid_level_m
        if discharge_dc is not None:
            discharge_dc = dataclasses.replace(
                discharge_dc,
                segments=[
                    dataclasses.replace(
                        seg,
                        pipe_diameter_m=system_res.discharge_inner_diameter_mm / 1000.0,
                    )
                    for seg in discharge_dc.segments
                ],
            )
    if head_m is None:
        raise _to_http(
            PumpChainInputError("head_m 与 system_input 至少提供一个")
        )

    chain_inp = PumpChainInput(
        project_id=req.project_id,
        workspace_id=req.workspace_id,
        source_stream_id=req.source_stream_id,
        tag_number=req.tag_number,
        flow_m3_s=req.flow_m3_s,
        head_m=head_m,
        fluid_density_kg_m3=req.fluid_density_kg_m3,
        fluid_viscosity_pa_s=req.fluid_viscosity_pa_s,
        pump_curve=curve_dc,
        vapor_pressure_pa=req.vapor_pressure_pa,
        system_pressure_pa=req.system_pressure_pa,
        suction_pipe_chain=suction_dc,
        discharge_pipe_chain=discharge_dc,
        speed_rpm=req.speed_rpm,
        elevation_change_m=elevation_change_m,
        efficiency_target=req.efficiency_target,
    )

    # 3. calc_pump_chain
    try:
        chain_res = _calc_pump_chain(chain_inp)
    except PcsError as e:
        raise _to_http(e) from e
    chain_res.system = system_res
    return chain_inp, chain_res


@router.post(
    "/sizing-summary",
    response_model=PumpSizingSummaryResponse,
)
async def pump_sizing_summary(
    req: PumpSizingSummaryRequest,
    user: Annotated[_Actor, Depends(current_actor)],
) -> PumpSizingSummaryResponse:
    """POST /api/v1/pump/sizing-summary：WS-CA-PR-015 泵选型汇总（纯计算，不落库）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_pump_sizing(PumpSizingInput(**req.model_dump()))
    except PcsError as e:
        raise _to_http(e) from e
    return PumpSizingSummaryResponse(result=dataclasses.asdict(result))


@router.post(
    "/calc-chain",
    response_model=CalcChainResponse,
)
async def calc_pump_chain(
    req: CalcChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalcChainResponse:
    """POST /api/v1/pump/calc-chain：PUMP 链计算（只计算，不落库）。"""
    _chain_inp, chain_res = await _compute_pump_chain(req, user, db)
    return CalcChainResponse(result=dataclasses.asdict(chain_res))


@router.post(
    "/results",
    status_code=201,
    response_model=PumpChainSaveResponse,
)
async def save_pump_chain_result(
    req: CalcChainRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PumpChainSaveResponse:
    """POST /api/v1/pump/results：保存计算结果（重算后写 pump_results + outlet 流）。"""
    chain_inp, chain_res = await _compute_pump_chain(req, user, db)
    try:
        row, outlet = await persist_pump_chain_result(
            db,
            chain_inp,
            chain_res,
            # 批 4b（TODO-026）：客户端透传的数据表子结构
            data_sheet_json=(
                req.data_sheet_json.model_dump()
                if req.data_sheet_json is not None
                else None
            ),
        )
    except PcsError as e:
        raise _to_http(e) from e
    await db.commit()
    return PumpChainSaveResponse(
        pump_result_id=row.pump_id,
        outlet_stream_id=outlet.stream_id,
        record_hash=row.record_hash,
        sign_status=to_value(row.sign_status),
        result=dataclasses.asdict(chain_res),
    )


__all__ = ["router"]
