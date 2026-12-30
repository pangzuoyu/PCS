"""P5-3-6 PSV API：POST /calculate 端点契约。

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md §395-417 + SUP-P5-PSV-001 + ADR-0028 V1.1：

端点：
- POST /api/v1/psv/calculate
    body: {
        source_stream_id,
        relief_scenario: 标准公式工况（FIRE / THERMAL_EXPANSION 以及
                         HG/T 20570.2 §7 事故工况），
        scenario_params: 对应 Input dataclass 字段，
        sizing_params: ReliefAreaInput 字段（phase + P_back + P_set + ...），
                        泄放量由工况公式计算，不接受手填 relief_mass_flow_kgs，
        standard_code?: API / GB / CUSTOM（默认项目默认），
        standard_version?: 7th / 2011 / 2024（默认推断），
        blowdown_fraction?: 0.05 默认，
        inlet_size?: 缺省 → 按选中孔口 + API 526 自动推导，
        outlet_size?: 缺省 → 按选中孔口 + API 526 自动推导，
        line_params?: 进出口管线长度 / 管件 K / 粗糙度（用于压降校核）
    }

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 vessel / sep_equip 一致）
- 业务异常 → core.errors.PcsError envelope（422/403/404）
- 共用 psv_persist 调度（service 层统一流程：守卫 → 项目 profile → 计算 → 落库 → outlet）
"""
from __future__ import annotations

import uuid
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, JsonValue
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.models.calc import (
    Api2000EmergencyResult,
    Api2000NormalVentingResult,
    Api2000WettedAreaResult,
    As1210OverpressureResult,
    BreathingValveResult,
)
from app.models.project import Stream
from app.schemas.as1210_as1797 import (
    As1210As1797Request,
    As1210As1797Response,
    CvFailureRequest,
    CvFailureResponse,
    FireReliefRequest,
    FireReliefResponse,
    TubeRuptureRequest,
    TubeRuptureResponse,
)
from app.schemas.calc_results import PsvCalculateResultPayload
from app.schemas.psv_calc import (
    Api2000EmergencyCalcResponse,
    Api2000EmergencyRequest,
    Api2000EmergencyResultListResponse,
    Api2000EmergencyResultResponse,
    Api2000NormalVentingCalcResponse,
    Api2000NormalVentingRequest,
    Api2000NormalVentingResultListResponse,
    Api2000NormalVentingResultResponse,
    Api2000WettedAreaBlock,
    Api2000WettedAreaCalcResponse,
    Api2000WettedAreaRequest,
    Api2000WettedAreaResultListResponse,
    Api2000WettedAreaResultResponse,
    As1210OverpressureCalcResponse,
    As1210OverpressureRequest,
    As1210OverpressureResultListResponse,
    As1210OverpressureResultResponse,
    BreathingValveCalcResponse,
    BreathingValveRequest,
    BreathingValveResultListResponse,
    BreathingValveResultResponse,
)
from app.services.exceptions import PcsError
from app.services.psv import compute_psv_calculate, persist_psv_calculate
from app.services.psv.api2000_emergency_service import (
    Api2000ReliefInput,
    Api2000ReliefResult,
    Api2000WettedAreaInput,
    Api2000WettedAreaResult as WettedAreaCalcResult,
    calc_api2000_emergency_with_wetted_area,
    calc_api2000_relief_capacity,
)
from app.services.psv.api2000_normal_venting_service import (
    Api2000NormalVentingInput,
    calc_api2000_normal_venting,
    calc_api2000_wetted_area,
)
from app.services.psv.as1210_as1797_service import (
    CvFailureInput,
    FireReliefInput,
    TubeRuptureInput,
    calc_control_valve_failure,
    calc_fire_relief,
    calc_tube_rupture,
)
from app.services.psv.as1210_overpressure_service import (
    As1210OverpressureResult as As1210OverpressureCalcResult,
    As1210ReliefInput,
    FireCaseInput,
    calc_as1210_overpressure,
)
from app.services.psv.breathing_valve_service import (
    BreathingValveSelectionResult,
    calc_breathing_valve_from_normal_venting,
)
from app.services.psv.psv_calc_persist import (
    list_psv_calc_results,
    save_api2000_emergency_result,
    save_api2000_normal_venting_result,
    save_api2000_wetted_area_result,
    save_as1210_overpressure_result,
    save_breathing_valve_result,
)

router = APIRouter(prefix="/psv", tags=["psv"])


# ---------------------------------------------------------------------------
# 请求/响应封装
# ---------------------------------------------------------------------------


ReliefScenarioLit = Literal[
    "FIRE",
    "THERMAL_EXPANSION",
    "CLOSED_VALVE",
    "COOLING_FAILURE",
    "POWER_FAILURE",
    "NON_CONDENSABLE",
    "CV_FAILURE",
    "EXCESSIVE_HEAT_INPUT",
    "VOLATILE_INGRESS",
    "TUBE_RUPTURE",
    "REACTION_RUNAWAY",
]
StandardCodeLit = Literal["API", "GB", "HG", "CUSTOM"]

# P5-OPEN-10 SUP-P5-PSV-002 V1.14 §4.1 Pydantic Literal 枚举
PsvValveTypeLit = Literal["SPRING_LOADED", "BALANCED_BELLOWS", "PILOT_OPERATED", "RUPTURE_DISC"]
PsvBodyMaterialLit = Literal["CARBON_STEEL", "SS304", "SS316", "SS316L", "ALLOY"]
PsvBellowsMaterialLit = Literal[
    "HASTELLOY_C276", "SS316L", "INCONEL_625", "INCONEL_718", "ALLOY_400", "ALLOY_C22",
]
PsvFlangeClassLit = Literal["150#", "300#", "600#", "900#", "1500#", "2500#"]
PsvBackPressureTypeLit = Literal["BUILT_UP", "SUPERIMPOSED"]
PsvMediumLit = Literal["GAS", "VAPOR", "LIQUID", "TWO_PHASE"]
PsvOrificeSizeLit = Literal[
    "D", "E", "F", "G", "H", "J", "K", "L", "M", "N", "P", "Q", "R", "T",
]
PsvRuptureDiscPositionLit = Literal["UPSTREAM", "DOWNSTREAM", "NONE"]
PsvPilotTempClassLit = Literal["GENERAL", "HIGH_TEMP", "CRYOGENIC"]
PsvLiftTypeLit = Literal["FULL_LIFT", "MICRO_LIFT"]
PsvBonnetTypeLit = Literal["OPEN", "CLOSED"]


class LinePressureDropParamsRequest(BaseModel):
    """PSV 进出口管线压降校核参数（全部可选，有工程默认值）。"""

    model_config = ConfigDict(extra="ignore")

    inlet_length_m: float = Field(default=5.0, gt=0, le=1000, description="入口管线长度 m")
    outlet_length_m: float = Field(default=10.0, gt=0, le=1000, description="出口管线长度 m")
    inlet_fittings_k: float = Field(default=0.5, ge=0, le=100, description="入口管件总局部阻力系数")
    outlet_fittings_k: float = Field(
        default=1.5, ge=0, le=100, description="出口管件总局部阻力系数"
    )
    roughness_m: float = Field(default=4.6e-5, gt=0, le=1e-2, description="管道绝对粗糙度 m")


class CalculateRequest(BaseModel):
    """POST /psv/calculate 请求体。

    P5-OPEN-10 V1.14：新增 18 字段与前端 §4.1 联动；老请求可用（extra='ignore'）。
    """

    # forward-compat：未识别字段静默丢弃；后端 Pydantic v2 不阻断老客户端
    model_config = ConfigDict(extra="ignore", protected_namespaces=())

    source_stream_id: uuid.UUID = Field(..., description="输入流 UUID（必须 DRAFT/CHECKED）")
    relief_scenario: ReliefScenarioLit = Field(
        ...,
        description=(
            "泄放场景：FIRE / THERMAL_EXPANSION / CLOSED_VALVE / COOLING_FAILURE / "
            "POWER_FAILURE / NON_CONDENSABLE / CV_FAILURE / EXCESSIVE_HEAT_INPUT / "
            "VOLATILE_INGRESS / TUBE_RUPTURE / REACTION_RUNAWAY"
        ),
    )
    scenario_params: dict[str, JsonValue] = Field(
        ...,
        description=(
            "工况参数：按 relief_scenario 路由对应 HG/T 20570.2 §7 或 "
            "API 521/520 输入 dataclass 字段"
        ),
    )
    sizing_params: dict[str, JsonValue] = Field(
        ...,
        description="ReliefAreaInput 字段（phase + P_back + P_set + ...）",
    )
    standard_code: StandardCodeLit | None = Field(
        default=None,
        description="API / GB / HG / CUSTOM；缺省走项目默认 PSV profile",
    )
    standard_version: str | None = Field(
        default=None,
        description="7th / 2011 / 2024 / CUSTOM；缺省由项目 profile 推断",
    )
    blowdown_fraction: float | None = Field(
        default=None,
        description=(
            "blowdown 占比（API 520 惯例 5%）；None → 按 medium 派生（GAS=5% / "
            "VAPOR=5% / LIQUID=10% / TWO_PHASE=10%；§3.5）"
        ),
    )
    inlet_size: str | None = Field(
        default=None,
        description="进口尺寸；缺省由选中孔口按 API 526 自动推导",
    )
    outlet_size: str | None = Field(
        default=None,
        description="出口尺寸；缺省由选中孔口按 API 526 自动推导",
    )
    line_params: LinePressureDropParamsRequest | None = Field(
        default=None,
        description="进出口管线压降校核参数（缺省走工程默认值）",
    )

    # ===== P5-OPEN-10 SUP-P5-PSV-002 V1.14 §4.1 选型 18 字段（全部 Optional + 默认值）=====
    valve_type: PsvValveTypeLit = Field(
        default="SPRING_LOADED",
        description="阀型：SPRING_LOADED 弹簧式 / BALANCED_BELLOWS 平衡波纹管式 / "
        "PILOT_OPERATED 先导式 / RUPTURE_DISC 爆破膜式",
    )
    body_material: PsvBodyMaterialLit = Field(
        default="SS316",
        description="阀体材料 CARBON_STEEL / SS304 / SS316 / SS316L / ALLOY",
    )
    bellows_material: PsvBellowsMaterialLit | None = Field(
        default=None,
        description="波纹管材料 6 种（仅 BALANCED_BELLOWS 必填；§3.8）",
    )
    flange_class: PsvFlangeClassLit = Field(
        default="300#",
        description="法兰等级 150#/300#/600#/900#/1500#/2500#",
    )
    back_pressure_type: PsvBackPressureTypeLit = Field(
        default="BUILT_UP",
        description="BUILT_UP（累积）/ SUPERIMPOSED（恒定叠加）",
    )
    back_pressure_pct: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="背压百分比 0-100（弹簧式 BUILT_UP 上限 10%；§3.5）",
    )
    superimposed_pressure_pa: float = Field(
        default=0.0,
        ge=0,
        description="恒定叠加背压（Pa；仅 SUPERIMPOSED 时启用 CDTP 修正；§4.4）",
    )
    set_pressure_pa: float = Field(
        default=200_000.0,
        gt=0,
        description="设定压力（Pa gauge；前端透传 stream.max_allowable_pressure_pa）",
    )
    overpressure_pct: float = Field(
        default=0.10,
        description="超压百分比 0.10/0.21（火灾工况统一 21%；API 520 §5.3.1）",
    )
    orifice_override: PsvOrificeSizeLit | None = Field(
        default=None,
        description="手动指定孔口 D-T（与 API 526 反向映射候选一致；§4.5）",
    )
    valve_brand: str | None = Field(
        default=None,
        description="阀体品牌（自由字符串；V1.14 P2-1 修订；§4.3）",
    )
    rupture_disc_position: PsvRuptureDiscPositionLit = Field(
        default="NONE",
        description="爆破膜位置 UPSTREAM（Kc=0.90）/ DOWNSTREAM（Kc=1.00）/ NONE",
    )
    pilot_temperature_c: float | None = Field(
        default=None,
        description="先导温度 °C（PILOT_OPERATED；P5 占位）",
    )
    pilot_temp_class: PsvPilotTempClassLit = Field(
        default="GENERAL",
        description="GENERAL / HIGH_TEMP / CRYOGENIC（PILOT_OPERATED；P5 占位）",
    )
    fire_protection: bool = Field(
        default=False,
        description="防火保护（影响 FIRE 工况计算；§3.2）",
    )
    medium: PsvMediumLit | None = Field(
        default=None,
        description="介质 GAS / VAPOR / LIQUID / TWO_PHASE；缺省由 sizing_params.phase 派生",
    )
    service_note: str | None = Field(
        default=None,
        description="服务工况备注（人工输入；含介质描述，用于波纹管材料兼容校验；§3.8）",
    )
    fluid_temperature_c: float | None = Field(
        default=None,
        description="流体温度 °C（Q/R/T 高温低分子量校验用；§3.9）",
    )
    molecular_weight: float | None = Field(
        default=None,
        description="分子量 g/mol（Q/R/T 高温低分子量校验用；§3.9）",
    )
    calculated_area_m2: float | None = Field(
        default=None,
        description="计算泄放面积 m²（G9 orifice_override < 计算面积 校验用；§4.2 G9）",
    )
    # ===== HG/T 20570.2 资料 3.1–3.8 选型属性（可选，未填仅给建议） =====
    lift_type: PsvLiftTypeLit | None = Field(
        default=None,
        description="阀瓣开启型式：FULL_LIFT 全启式 / MICRO_LIFT 微启式",
    )
    has_lever: bool | None = Field(
        default=None,
        description="是否带扳手（水蒸气/空气可选）",
    )
    has_radiator: bool | None = Field(
        default=None,
        description="是否带散热片（设定压力 >3MPa 且温度 >235°C 气体应选）",
    )
    bonnet_type: PsvBonnetTypeLit | None = Field(
        default=None,
        description="阀帽型式：OPEN 开式 / CLOSED 闭式",
    )
    leak_to_atmosphere_allowed: bool | None = Field(
        default=None,
        description="介质是否允许泄漏至大气（决定开式/闭式阀帽）",
    )
    media_hazardous: bool = Field(
        default=False,
        description="介质是否有剧毒/强腐蚀/极度危险（应选波纹管安全阀）",
    )
    important_service: bool = Field(
        default=False,
        description="是否重要场合（建议设置互为备用的两个安全阀）",
    )
    backup_valve_installed: bool | None = Field(
        default=None,
        description="是否已设置备用安全阀",
    )


class CalculateResultResponse(BaseModel):
    """POST /psv/calculate 响应（只算不落库）。"""

    result: PsvCalculateResultPayload = Field(
        default_factory=dict,
        description="完整 PSV 计算结果（scenario + aggregate + area + orifice + formula_ref）",
    )


class CalculateResponse(BaseModel):
    """POST /psv/results 响应（落库）。"""

    calc_id: uuid.UUID = Field(
        ..., description="PsvResult 主键 psv_id（PSV 计算记录 UUID）"
    )
    calc_type: str = Field("PSV", description="计算类型（固定 PSV）")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希")
    stream_id: uuid.UUID = Field(..., description="源流 UUID")
    lineage_ids: list[uuid.UUID] = Field(
        default_factory=list, description="DataLineage 行 ID 列表"
    )
    result: PsvCalculateResultPayload = Field(
        default_factory=dict,
        description="完整 PSV 计算结果（scenario + aggregate + area + orifice + formula_ref）",
    )
    outlet_stream_id: uuid.UUID = Field(..., description="出口流 UUID")
    outlet_stream_name: str = Field(..., description="出口流名称")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _lineage_ids(
    db: AsyncSession, calc_id: uuid.UUID
) -> list[uuid.UUID]:
    """查 psv_id 的血缘 ID 列表（DataLineage.source_ref_id 已记录）。"""
    from sqlalchemy import select

    from app.models.system import DataLineage

    rows = (
        await db.execute(
            select(DataLineage.lineage_id).where(
                DataLineage.record_type == "PsvResult",
                DataLineage.record_id == calc_id,
            )
        )
    ).scalars().all()
    return list(rows)


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


def _psv_kwargs(req: CalculateRequest) -> dict:
    return {
        "source_stream_id": req.source_stream_id,
        "relief_scenario": req.relief_scenario,
        "scenario_params": req.scenario_params,
        "sizing_params": req.sizing_params,
        "standard_code": req.standard_code,
        "standard_version": req.standard_version,
        "blowdown_fraction": req.blowdown_fraction,
        "inlet_size": req.inlet_size,
        "outlet_size": req.outlet_size,
        "line_params": req.line_params.model_dump() if req.line_params else None,
        "valve_type": req.valve_type,
        "body_material": req.body_material,
        "bellows_material": req.bellows_material,
        "flange_class": req.flange_class,
        "back_pressure_type": req.back_pressure_type,
        "back_pressure_pct": req.back_pressure_pct,
        "superimposed_pressure_pa": req.superimposed_pressure_pa,
        "set_pressure_pa": req.set_pressure_pa,
        "overpressure_pct": req.overpressure_pct,
        "orifice_override": req.orifice_override,
        "valve_brand": req.valve_brand,
        "rupture_disc_position": req.rupture_disc_position,
        "pilot_temperature_c": req.pilot_temperature_c,
        "pilot_temp_class": req.pilot_temp_class,
        "fire_protection": req.fire_protection,
        "medium": req.medium,
        "service_note": req.service_note,
        "fluid_temperature_c": req.fluid_temperature_c,
        "molecular_weight": req.molecular_weight,
        "calculated_area_m2": req.calculated_area_m2,
        "lift_type": req.lift_type,
        "has_lever": req.has_lever,
        "has_radiator": req.has_radiator,
        "bonnet_type": req.bonnet_type,
        "leak_to_atmosphere_allowed": req.leak_to_atmosphere_allowed,
        "media_hazardous": req.media_hazardous,
        "important_service": req.important_service,
        "backup_valve_installed": req.backup_valve_installed,
    }


async def _guard_psv_access(
    req: CalculateRequest, user: _Actor, db: AsyncSession
) -> None:
    """角色 + 源流项目访问守卫（calculate/results 共用）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    stream = (
        await db.execute(
            select(Stream).where(Stream.stream_id == req.source_stream_id)
        )
    ).scalar_one_or_none()
    if stream is not None and stream.project_id is not None:
        await check_project_access_or_404(
            db,
            user_id=user.user_id,
            project_id=stream.project_id,
            actor_roles=list(user.roles),
        )


@router.post(
    "/calculate",
    response_model=CalculateResultResponse,
)
async def calculate_psv(
    req: CalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalculateResultResponse:
    """POST /api/v1/psv/calculate：PSV 单工况计算（只算不落库）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    await _guard_psv_access(req, user, db)

    try:
        core = await compute_psv_calculate(db, **_psv_kwargs(req))
    except PcsError as e:
        raise _to_http(e) from e

    return CalculateResultResponse(result=core["out_result"])


@router.post(
    "/results",
    status_code=201,
    response_model=CalculateResponse,
)
async def create_psv_result(
    req: CalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalculateResponse:
    """POST /api/v1/psv/results：PSV 单工况计算并落库（保存结果）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    await _guard_psv_access(req, user, db)

    try:
        data = await persist_psv_calculate(
            db,
            actor=user.user_id,
            **_psv_kwargs(req),
        )
    except PcsError as e:
        raise _to_http(e) from e

    lineage_ids = await _lineage_ids(db, data["calc_id"])
    return CalculateResponse(
        calc_id=data["calc_id"],
        calc_type=data["calc_type"],
        record_hash=data["record_hash"],
        stream_id=data["stream_id"],
        lineage_ids=lineage_ids,
        result=data.get("result", {}),
        outlet_stream_id=data["outlet_stream_id"],
        outlet_stream_name=data["outlet_stream_name"],
    )

@router.post(
    "/as1210-as1797/calculate",
    response_model=As1210As1797Response,
)
async def calculate_as1210_as1797(
    req: As1210As1797Request,
    user: Annotated[_Actor, Depends(current_actor)],
) -> As1210As1797Response:
    """POST /api/v1/psv/as1210-as1797/calculate：WS-CA-PR-025 三类计算。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        if req.scenario == "FIRE":
            assert isinstance(req.fire, FireReliefRequest)
            fire_res = calc_fire_relief(FireReliefInput(**req.fire.model_dump()))
            return As1210As1797Response(
                scenario="FIRE",
                fire=FireReliefResponse(**fire_res.__dict__),
            )
        if req.scenario == "TUBE_RUPTURE":
            assert isinstance(req.tube_rupture, TubeRuptureRequest)
            tube_res = calc_tube_rupture(
                TubeRuptureInput(**req.tube_rupture.model_dump())
            )
            return As1210As1797Response(
                scenario="TUBE_RUPTURE",
                tube_rupture=TubeRuptureResponse(**tube_res.__dict__),
            )
        assert isinstance(req.control_valve_failure, CvFailureRequest)
        cv_res = calc_control_valve_failure(
            CvFailureInput(**req.control_valve_failure.model_dump())
        )
        return As1210As1797Response(
            scenario="CONTROL_VALVE_FAILURE",
            control_valve_failure=CvFailureResponse(**cv_res.__dict__),
        )
    except PcsError as e:
        raise _to_http(e) from e


# ---------------------------------------------------------------------------
# 批 A：PSV 四个服务（5 入口 × calculate / results / GET results）
# ---------------------------------------------------------------------------


async def _guard_psv_calc_access(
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
            code="PSV_CALC_SIGN_STATUS_INVALID",
            status=422,
        ) from e


def _normal_venting_fields(v: object) -> dict:
    """024 normal/thermal 结果字段 → dict（响应模型字段名 = 服务字段名）。"""
    names = (
        "normal_inbreathing_m3_h",
        "normal_outbreathing_m3_h",
        "thermal_inbreathing_m3_h",
        "thermal_inbreathing_table_m3_h",
        "thermal_inbreathing_best_fit_m3_h",
        "thermal_inbreathing_selected_m3_h",
        "thermal_outbreathing_m3_h",
        "thermal_outbreathing_table_m3_h",
        "thermal_outbreathing_selected_m3_h",
        "total_normal_inbreathing_m3_h",
        "total_normal_outbreathing_m3_h",
        "total_normal_venting_m3_h",
        "total_normal_venting_basis",
    )
    return {n: getattr(v, n) for n in names}


def _breathing_calc_response(
    res: BreathingValveSelectionResult,
) -> BreathingValveCalcResponse:
    v, valve = res.venting, res.valve
    return BreathingValveCalcResponse(
        **_normal_venting_fields(v),
        venting_formula_ref=dict(v.formula_ref),
        pressure_setting_pa=valve.pressure_setting_pa,
        vacuum_setting_pa=valve.vacuum_setting_pa,
        recommended_size_inches=valve.recommended_size_inches,
        inbreath_capacity_m3h=valve.inbreath_capacity_m3h,
        outbreath_capacity_m3h=valve.outbreath_capacity_m3h,
        required_inbreath_m3h=valve.required_inbreath_m3h,
        required_outbreath_m3h=valve.required_outbreath_m3h,
        capacity_sufficient=valve.capacity_sufficient,
        valve_formula_ref=asdict(valve.formula_ref),
    )


def _normal_venting_input(req: BreathingValveRequest | Api2000NormalVentingRequest):
    return Api2000NormalVentingInput(
        tank_capacity_m3=req.tank_capacity_m3,
        max_liquid_outflow_m3_h=req.max_liquid_outflow_m3_h,
        max_liquid_inflow_m3_h=req.max_liquid_inflow_m3_h,
        flash_point_above_37p8_c=req.flash_point_above_37p8_c,
        thermal_inbreathing_selected_m3_h=req.thermal_inbreathing_selected_m3_h,
        thermal_outbreathing_selected_m3_h=req.thermal_outbreathing_selected_m3_h,
    )


def _wetted_area_input_from_block(b: Api2000WettedAreaBlock) -> Api2000WettedAreaInput:
    return Api2000WettedAreaInput(
        tank_type=b.tank_type,
        diameter_mm=b.diameter_mm,
        shell_length_mm=b.shell_length_mm,
        elevation_mm=b.elevation_mm,
        head_type=b.head_type,
        base_exposed_pct=b.base_exposed_pct,
    )


def _emergency_inputs(
    req: Api2000EmergencyRequest,
) -> tuple[Api2000WettedAreaInput | None, Api2000ReliefInput]:
    geom = (
        _wetted_area_input_from_block(req.wetted_area)
        if req.wetted_area is not None
        else None
    )
    if geom is None and req.relief_wetted_area_m2 is None:
        raise CorePcsError(
            message="未提供 wetted_area 几何块时 relief_wetted_area_m2 必填",
            code="PSV_CALC_PERSIST_INPUT_ERROR",
            status=422,
        )
    relief = Api2000ReliefInput(
        tank_volume_m3=req.tank_volume_m3,
        wetted_area_m2=(
            req.relief_wetted_area_m2 if req.relief_wetted_area_m2 is not None else 0.0
        ),
        design_pressure_kpa=req.design_pressure_kpa,
        vacuum_pressure_kpa=req.vacuum_pressure_kpa,
        fire_heat_input_w=req.fire_heat_input_w,
        vessel_geometry=None,
        environment_factor=req.environment_factor,
        scenario=req.scenario,
        imperial_units=req.imperial_units,
        latent_heat_kj_kg=req.latent_heat_kj_kg,
        relieving_temp_c=req.relieving_temp_c,
        molecular_weight_g_mol=req.molecular_weight_g_mol,
    )
    return geom, relief


def _emergency_calc_response(
    area: WettedAreaCalcResult | None, relief: Api2000ReliefResult
) -> Api2000EmergencyCalcResponse:
    return Api2000EmergencyCalcResponse(
        wetted_area_m2=area.wetted_area_m2 if area else None,
        shell_wetted_area_m2=area.shell_wetted_area_m2 if area else None,
        head_wetted_area_m2=area.head_wetted_area_m2 if area else None,
        wetted_to_9140_m2=area.wetted_to_9140_m2 if area else None,
        total_75pct_m2=area.total_75pct_m2 if area else None,
        sphere_55pct_m2=area.sphere_55pct_m2 if area else None,
        wetted_area_method=area.method if area else None,
        wetted_area_formula_ref=dict(area.formula_ref) if area else None,
        required_relief_rate_w=relief.required_relief_rate_w,
        required_relief_rate_m3_h=relief.required_relief_rate_m3_h,
        air_equivalent_nm3_h=relief.air_equivalent_nm3_h,
        scenario_used=relief.scenario_used,
        formula_used=relief.formula_used,
        imperial_conversion=relief.imperial_conversion,
        relief_formula_ref=dict(relief.formula_ref),
    )


def _as1210_inputs(
    req: As1210OverpressureRequest,
) -> tuple[As1210ReliefInput, FireCaseInput]:
    relief = As1210ReliefInput(
        mawp_kpa=req.relief_mawp_kpa,
        tube_rupture_mass_kg_s=req.relief_tube_rupture_mass_kg_s,
        control_valve_failure_mode=req.relief_control_valve_failure_mode,
        fire_case_wetted_area_m2=req.relief_fire_case_wetted_area_m2,
        as1210_pressure_factor=req.relief_as1210_pressure_factor,
        scenario=req.relief_scenario,
        vessel_geometry=None,
        environment_factor=req.relief_environment_factor,
        delta_h_vap_kj_kg=req.relief_delta_h_vap_kj_kg,
        use_xls_convention=req.relief_use_xls_convention,
        fire_case_coefficient=req.relief_fire_case_coefficient,
        fire_case_exponent=req.relief_fire_case_exponent,
        fire_case_standard=req.relief_fire_case_standard,
        imperial_units=req.relief_imperial_units,
    )
    fire = FireCaseInput(
        wetted_area_m2=req.fire_wetted_area_m2,
        latent_heat_kj_kg=req.fire_latent_heat_kj_kg,
        environment_factor_F=req.fire_environment_factor_F,
        fire_case_standard=req.fire_case_standard,
        m_gas_stored_kg=req.fire_m_gas_stored_kg,
        c_w_kj_per_m3_k=req.fire_c_w_kj_per_m3_k,
        t_wall_m=req.fire_t_wall_m,
        t_o_k=req.fire_t_o_k,
        t_r_k=req.fire_t_r_k,
        m_p_prime_kg_s=req.fire_m_p_prime_kg_s,
    )
    return relief, fire


def _as1210_calc_response(
    res: As1210OverpressureCalcResult,
) -> As1210OverpressureCalcResponse:
    r, fc = res.relief, res.fire_case
    return As1210OverpressureCalcResponse(
        relief_required_set_pressure_kpa=r.required_set_pressure_kpa,
        relief_required_relief_capacity_kg_s=r.required_relief_capacity_kg_s,
        relief_as_standard=r.as_standard,
        relief_pressure_factor=r.pressure_factor,
        relief_imperial_conversion=r.imperial_conversion,
        relief_formula_ref=dict(r.formula_ref),
        fire_case_required_mass_flow_kg_s=fc.required_mass_flow_kg_s,
        fire_case_formula_ref=dict(fc.formula_ref),
        capacity_basis=res.capacity_basis,
        selected_capacity_kg_s=res.selected_capacity_kg_s,
    )


# --- 1. 呼吸阀选型 /psv/breathing-valve ---


@router.post("/breathing-valve/calculate", response_model=BreathingValveCalcResponse)
async def calculate_breathing_valve(
    req: BreathingValveRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BreathingValveCalcResponse:
    """POST /api/v1/psv/breathing-valve/calculate：024 normal/thermal → 呼吸阀选型（只算）。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        res = calc_breathing_valve_from_normal_venting(
            _normal_venting_input(req), req.p_design_pa
        )
    except PcsError as e:
        raise _to_http(e) from e
    return _breathing_calc_response(res)


@router.post(
    "/breathing-valve/results",
    status_code=201,
    response_model=BreathingValveResultResponse,
)
async def save_breathing_valve_calc(
    req: BreathingValveRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BreathingValveResultResponse:
    """POST /api/v1/psv/breathing-valve/results：重算并落库。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        record = await save_breathing_valve_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            tank_capacity_m3=req.tank_capacity_m3,
            max_liquid_outflow_m3_h=req.max_liquid_outflow_m3_h,
            max_liquid_inflow_m3_h=req.max_liquid_inflow_m3_h,
            flash_point_above_37p8_c=req.flash_point_above_37p8_c,
            thermal_inbreathing_selected_m3_h=req.thermal_inbreathing_selected_m3_h,
            thermal_outbreathing_selected_m3_h=req.thermal_outbreathing_selected_m3_h,
            p_design_pa=req.p_design_pa,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return BreathingValveResultResponse.model_validate(record)


@router.get("/breathing-valve/results", response_model=BreathingValveResultListResponse)
async def list_breathing_valve_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> BreathingValveResultListResponse:
    """GET /api/v1/psv/breathing-valve/results：按项目列出结果记录。"""
    await _guard_psv_calc_access(db, user, project_id)
    rows = await list_psv_calc_results(
        db, model=BreathingValveResult, project_id=project_id, skip=skip, limit=limit
    )
    items = [BreathingValveResultResponse.model_validate(r) for r in rows]
    return BreathingValveResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# --- 2. API 2000 正常/热呼吸 /psv/api2000-normal-venting ---


@router.post(
    "/api2000-normal-venting/calculate",
    response_model=Api2000NormalVentingCalcResponse,
)
async def calculate_api2000_normal_venting(
    req: Api2000NormalVentingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000NormalVentingCalcResponse:
    """POST /api/v1/psv/api2000-normal-venting/calculate（只算）。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        res = calc_api2000_normal_venting(_normal_venting_input(req))
    except PcsError as e:
        raise _to_http(e) from e
    return Api2000NormalVentingCalcResponse(
        **_normal_venting_fields(res), formula_ref=dict(res.formula_ref)
    )


@router.post(
    "/api2000-normal-venting/results",
    status_code=201,
    response_model=Api2000NormalVentingResultResponse,
)
async def save_api2000_normal_venting_calc(
    req: Api2000NormalVentingRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000NormalVentingResultResponse:
    """POST /api/v1/psv/api2000-normal-venting/results：重算并落库。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        record = await save_api2000_normal_venting_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            tank_capacity_m3=req.tank_capacity_m3,
            max_liquid_outflow_m3_h=req.max_liquid_outflow_m3_h,
            max_liquid_inflow_m3_h=req.max_liquid_inflow_m3_h,
            flash_point_above_37p8_c=req.flash_point_above_37p8_c,
            thermal_inbreathing_selected_m3_h=req.thermal_inbreathing_selected_m3_h,
            thermal_outbreathing_selected_m3_h=req.thermal_outbreathing_selected_m3_h,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api2000NormalVentingResultResponse.model_validate(record)


@router.get(
    "/api2000-normal-venting/results",
    response_model=Api2000NormalVentingResultListResponse,
)
async def list_api2000_normal_venting_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api2000NormalVentingResultListResponse:
    """GET /api/v1/psv/api2000-normal-venting/results。"""
    await _guard_psv_calc_access(db, user, project_id)
    rows = await list_psv_calc_results(
        db,
        model=Api2000NormalVentingResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [Api2000NormalVentingResultResponse.model_validate(r) for r in rows]
    return Api2000NormalVentingResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# --- 3. API 2000 润湿面积 /psv/api2000-wetted-area ---


@router.post(
    "/api2000-wetted-area/calculate",
    response_model=Api2000WettedAreaCalcResponse,
)
async def calculate_api2000_wetted_area(
    req: Api2000WettedAreaRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000WettedAreaCalcResponse:
    """POST /api/v1/psv/api2000-wetted-area/calculate（只算）。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        res = calc_api2000_wetted_area(
            Api2000WettedAreaInput(
                tank_type=req.tank_type,
                diameter_mm=req.diameter_mm,
                shell_length_mm=req.shell_length_mm,
                elevation_mm=req.elevation_mm,
                head_type=req.head_type,
                base_exposed_pct=req.base_exposed_pct,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api2000WettedAreaCalcResponse(
        wetted_area_m2=res.wetted_area_m2,
        shell_wetted_area_m2=res.shell_wetted_area_m2,
        head_wetted_area_m2=res.head_wetted_area_m2,
        wetted_to_9140_m2=res.wetted_to_9140_m2,
        total_75pct_m2=res.total_75pct_m2,
        sphere_55pct_m2=res.sphere_55pct_m2,
        method=res.method,
        formula_ref=dict(res.formula_ref),
    )


@router.post(
    "/api2000-wetted-area/results",
    status_code=201,
    response_model=Api2000WettedAreaResultResponse,
)
async def save_api2000_wetted_area_calc(
    req: Api2000WettedAreaRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000WettedAreaResultResponse:
    """POST /api/v1/psv/api2000-wetted-area/results：重算并落库。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        record = await save_api2000_wetted_area_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            tank_type=req.tank_type,
            diameter_mm=req.diameter_mm,
            shell_length_mm=req.shell_length_mm,
            elevation_mm=req.elevation_mm,
            head_type=req.head_type,
            base_exposed_pct=req.base_exposed_pct,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api2000WettedAreaResultResponse.model_validate(record)


@router.get(
    "/api2000-wetted-area/results",
    response_model=Api2000WettedAreaResultListResponse,
)
async def list_api2000_wetted_area_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api2000WettedAreaResultListResponse:
    """GET /api/v1/psv/api2000-wetted-area/results。"""
    await _guard_psv_calc_access(db, user, project_id)
    rows = await list_psv_calc_results(
        db,
        model=Api2000WettedAreaResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [Api2000WettedAreaResultResponse.model_validate(r) for r in rows]
    return Api2000WettedAreaResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# --- 4. API 2000 紧急泄放 /psv/api2000-emergency ---


@router.post(
    "/api2000-emergency/calculate",
    response_model=Api2000EmergencyCalcResponse,
)
async def calculate_api2000_emergency(
    req: Api2000EmergencyRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000EmergencyCalcResponse:
    """POST /api/v1/psv/api2000-emergency/calculate（只算）。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        geom, relief_in = _emergency_inputs(req)
        if geom is not None:
            combo = calc_api2000_emergency_with_wetted_area(geom, relief_in)
            area, relief = combo.wetted_area, combo.relief
        else:
            area, relief = None, calc_api2000_relief_capacity(relief_in)
    except PcsError as e:
        raise _to_http(e) from e
    return _emergency_calc_response(area, relief)


@router.post(
    "/api2000-emergency/results",
    status_code=201,
    response_model=Api2000EmergencyResultResponse,
)
async def save_api2000_emergency_calc(
    req: Api2000EmergencyRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Api2000EmergencyResultResponse:
    """POST /api/v1/psv/api2000-emergency/results：重算并落库。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        geom, _ = _emergency_inputs(req)
        record = await save_api2000_emergency_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            tank_volume_m3=req.tank_volume_m3,
            design_pressure_kpa=req.design_pressure_kpa,
            vacuum_pressure_kpa=req.vacuum_pressure_kpa,
            relief_wetted_area_m2=req.relief_wetted_area_m2,
            fire_heat_input_w=req.fire_heat_input_w,
            environment_factor=req.environment_factor,
            scenario=req.scenario,
            imperial_units=req.imperial_units,
            latent_heat_kj_kg=req.latent_heat_kj_kg,
            relieving_temp_c=req.relieving_temp_c,
            molecular_weight_g_mol=req.molecular_weight_g_mol,
            wetted_area_geometry=geom,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return Api2000EmergencyResultResponse.model_validate(record)


@router.get(
    "/api2000-emergency/results",
    response_model=Api2000EmergencyResultListResponse,
)
async def list_api2000_emergency_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Api2000EmergencyResultListResponse:
    """GET /api/v1/psv/api2000-emergency/results。"""
    await _guard_psv_calc_access(db, user, project_id)
    rows = await list_psv_calc_results(
        db,
        model=Api2000EmergencyResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [Api2000EmergencyResultResponse.model_validate(r) for r in rows]
    return Api2000EmergencyResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


# --- 5. AS 1210/1797 超压 /psv/as1210-overpressure ---


@router.post(
    "/as1210-overpressure/calculate",
    response_model=As1210OverpressureCalcResponse,
)
async def calculate_as1210_overpressure(
    req: As1210OverpressureRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As1210OverpressureCalcResponse:
    """POST /api/v1/psv/as1210-overpressure/calculate（只算）。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        relief_in, fire_in = _as1210_inputs(req)
        res = calc_as1210_overpressure(
            relief_in, fire_in, capacity_basis=req.capacity_basis
        )
    except PcsError as e:
        raise _to_http(e) from e
    return _as1210_calc_response(res)


@router.post(
    "/as1210-overpressure/results",
    status_code=201,
    response_model=As1210OverpressureResultResponse,
)
async def save_as1210_overpressure_calc(
    req: As1210OverpressureRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> As1210OverpressureResultResponse:
    """POST /api/v1/psv/as1210-overpressure/results：重算并落库。"""
    await _guard_psv_calc_access(db, user, req.project_id)
    try:
        relief_in, fire_in = _as1210_inputs(req)
        record = await save_as1210_overpressure_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            relief=relief_in,
            fire=fire_in,
            capacity_basis=req.capacity_basis,
            sign_status=_parse_sign_status(req.sign_status),
            created_by=_created_by(user),
        )
    except PcsError as e:
        raise _to_http(e) from e
    return As1210OverpressureResultResponse.model_validate(record)


@router.get(
    "/as1210-overpressure/results",
    response_model=As1210OverpressureResultListResponse,
)
async def list_as1210_overpressure_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> As1210OverpressureResultListResponse:
    """GET /api/v1/psv/as1210-overpressure/results。"""
    await _guard_psv_calc_access(db, user, project_id)
    rows = await list_psv_calc_results(
        db,
        model=As1210OverpressureResult,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    items = [As1210OverpressureResultResponse.model_validate(r) for r in rows]
    return As1210OverpressureResultListResponse(
        items=items, total=len(items), skip=skip, limit=limit
    )


__all__ = ["router"]