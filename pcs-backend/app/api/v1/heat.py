"""P5-4-5 HEAT API：HTRI 导入 + 详情读 + 重量估算 3 端点契约。

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md V1.0 §Task 23 + ADR-0027 V1.0 + spec V1.2 §3.2.4：

端点：
- POST /api/v1/heat/import-htri
    multipart/form-data：
      file: HTRI Xist v6.0 输出 .txt
      project_id / workspace_id / equipment_no / equipment_name /
      tag_number / exchanger_category
      source_stream_id? （可选；提供则创建 HEAT_CALCULATED outlet）
- GET /api/v1/heat/{heat_id}
    读 HeatResult（input_json / output_json / record_hash）
- POST /api/v1/heat/{heat_id}/weight-estimate
    body: WeightEstimateInputSchema（TEMA 9th 几何参数）
    写入 output_json.total_weight_kg / weight_segments / weight_formula_ref

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 psv / vessel 一致）
- 业务异常 → core.errors.PcsError envelope（422/403/404）
- 共用 heat_persist 调度（service 层 import_htri_heat_result / estimate_heat_weight）
- HTRI 文件解析在 service 层（upload 文件 → bytes → HtriParser.parse_bytes）
"""
from __future__ import annotations

import tempfile
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import check_project_access_or_404, check_record_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.schemas.heat import (
    HeatResultInput,
    HeatResultOutput,
    WeightFormulaRefs,
    WeightSegmentResponse,
    WeightSegments,
)
from app.schemas.heat_calc import HeatCalcRequest, HeatCalcResponse
from app.services.exceptions import PcsError
from app.services.heat.heat_calc_service import (
    HeatAirCoolerGeometryInput,
    HeatCalcInput,
    HeatGeometryInput,
    HeatSideInput,
    calc_heat_exchanger,
)
from app.services.heat.heat_persist import (
    estimate_heat_weight,
    import_htri_heat_result,
)
from app.services.heat.htri_parser import HtriParseError, parse_htri
from app.services.heat.weight_estimate_service import (
    WeightEstimateInput,
    WeightEstimateResult,
)

router = APIRouter(prefix="/heat", tags=["heat"])


# ---------------------------------------------------------------------------
# 请求/响应封装
# ---------------------------------------------------------------------------


class ImportHtriResponse(BaseModel):
    """POST /heat/import-htri 响应。"""

    calc_id: uuid.UUID = Field(
        ..., description="HeatResult 主键 heat_exchanger_id（换热器计算记录 UUID）"
    )
    calc_type: str = Field("HEAT", description="计算类型（固定 HEAT）")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希")
    project_id: uuid.UUID = Field(..., description="项目 UUID")
    equipment_no: str = Field(..., description="设备位号")
    equipment_name: str | None = Field(
        None, description="设备名（OPEN-7：补足前端 import() 后免 get() roundtrip）"
    )
    tag_number: str = Field(..., description="HeatResult 业务 tag")
    exchanger_category: str = Field(
        ..., description="换热器类型：SHELL_TUBE 管壳式 / AIR_COOL 空冷 / PLATE 板式"
    )
    duty_w: float | None = Field(None, description="热负荷 W（HTRI）")
    # OPEN-7：HTRI output_json 摘录（total_weight_kg/weight_segments 等），
    # 前端 import() 后免调 get() 即可拿重量估值（P7 UTIL 消费）
    output_json: HeatResultOutput = Field(
        default_factory=HeatResultOutput,
        description="HeatResult.output_json 摘录（OPEN-7 串行优化）",
    )
    outlet_stream_id: uuid.UUID | None = Field(
        None, description="出口流 UUID（source_stream_id 提供时存在）"
    )
    outlet_stream_name: str | None = Field(
        None, description="出口流名称（HEAT_EXCHANGE 后缀）"
    )
    sign_status: str = Field(..., description="记录签审状态（RecordSignStatus9）")


class HeatResultResponse(BaseModel):
    """GET /heat/{heat_id} 响应。"""

    calc_id: uuid.UUID = Field(
        ..., description="HeatResult 主键 heat_exchanger_id（换热器计算记录 UUID）"
    )
    calc_type: str = Field("HEAT", description="计算类型（固定 HEAT）")
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str = Field(..., description="HeatResult 业务 tag")
    equipment_no: str | None = Field(None, description="设备位号")
    equipment_name: str | None = Field(None, description="设备名")
    exchanger_category: str = Field(
        ..., description="换热器类别：SHELL_TUBE / AIR_COOL / PLATE"
    )
    duty: float | None = Field(None, description="热负荷 W（P7 UTIL 消费）")
    record_hash: str | None = Field(None, description="16 hex 数值规范化哈希")
    input_json: HeatResultInput = Field(
        default_factory=HeatResultInput, description="原始 HTRI 字段（input_json 双轨）"
    )
    output_json: HeatResultOutput = Field(
        default_factory=HeatResultOutput,
        description="计算输出 + total_weight_kg（P7 UTIL 消费）",
    )
    sign_status: str = Field(..., description="记录签审状态（RecordSignStatus9）")


class WeightEstimateRequest(BaseModel):
    """POST /heat/{heat_id}/weight-estimate 请求体。"""

    tema_type: str = Field(
        ..., description="TEMA 类型：BEM / AEM / AEL / NEN / BEM_FIXED / AEM_U_TUBE"
    )
    shell_id_m: float = Field(..., gt=0, description="壳体内径 m")
    shell_length_m: float = Field(..., gt=0, description="壳体长度 m")
    shell_thickness_m: float = Field(..., gt=0, description="壳体壁厚 m")
    material: str = Field(
        default="carbon_steel",
        description="材料牌号：carbon_steel 碳钢 / SS304 / SS316 / SS316L",
    )
    head_count: int = Field(default=2, ge=0, description="封头数（默认 2）")
    head_straight_m: float = Field(default=0.025, ge=0, description="椭圆封头直边段 m")
    flange_count: int = Field(default=2, ge=0, description="法兰对数")
    flange_class: str = Field(
        default="300#", description="法兰等级（ASME B16.5 Class，如 150#/300#/600#）"
    )
    flange_size_dn: int = Field(default=600, gt=0, description="法兰口径 DN")
    nozzle_count: int = Field(default=4, ge=0, description="接口数")
    nozzle_size_dn: int = Field(default=100, gt=0, description="接口口径 DN")
    saddle_count: int = Field(default=2, ge=0, description="鞍座数")
    saddle_size_dn: int = Field(default=600, gt=0, description="鞍座口径 DN")
    tube_count: int = Field(default=0, ge=0, description="管束数")
    tube_od_m: float = Field(default=0.0, ge=0, description="管外径 m")
    tube_thickness_m: float = Field(default=0.0, ge=0, description="管壁厚 m")
    tube_length_m: float = Field(default=0.0, ge=0, description="管长 m")
    baffle_count: int = Field(default=0, ge=0, description="折流板数")
    baffle_diameter_m: float = Field(default=0.0, ge=0, description="折流板直径 m")
    baffle_thickness_m: float = Field(default=0.0, ge=0, description="折流板厚度 m")


class WeightEstimateResponse(BaseModel):
    """POST /heat/{heat_id}/weight-estimate 响应。"""

    calc_id: uuid.UUID = Field(
        ..., description="HeatResult 主键 heat_exchanger_id（换热器计算记录 UUID）"
    )
    total_weight_kg: float = Field(
        ..., description="总重 kg（TEMA 9th 5 段 + tube/baffle/channels）"
    )
    shell_total_kg: float = Field(..., description="壳体 5 段累加 kg")
    segments: WeightSegments = Field(
        ...,
        description=(
            "9 段：cylinder/heads/flanges/nozzles/saddles/tube/baffle/"
            "channels/shell_total"
        ),
    )
    formula_ref: WeightFormulaRefs = Field(
        ..., description="顶层 formula_ref（含 TEMA 版本 + 各段标准 + clause）"
    )
    record_hash: str = Field(..., description="刷新后的 record_hash（output_json 变更）")
    # OPEN-7 闭环：透传刷新后的 output_json（含 total_weight_kg / weight_segments），
    # 前端 import / weight-estimate 后免去 get() roundtrip 即可直接消费 P7 UTIL 总重。
    output_json: HeatResultOutput = Field(
        default_factory=HeatResultOutput,
        description="HeatResult.output_json 摘录（OPEN-7 串行优化）",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _serialize_segment(seg) -> WeightSegmentResponse:
    """单段重量 → WeightSegmentResponse（dataclass → Pydantic response）。"""
    return WeightSegmentResponse(weight_kg=seg.weight_kg, formula_ref=seg.formula_ref)


def _build_segments(wres: WeightEstimateResult) -> WeightSegments:
    """重量估算 9 段结果 → 段名→响应模型（壳 6 段 + tube/baffle/channels）。"""
    return WeightSegments(
        shell_cylinder=_serialize_segment(wres.shell_cylinder),
        shell_heads=_serialize_segment(wres.shell_heads),
        shell_flanges=_serialize_segment(wres.shell_flanges),
        shell_nozzles=_serialize_segment(wres.shell_nozzles),
        shell_saddles=_serialize_segment(wres.shell_saddles),
        shell_total=_serialize_segment(wres.shell_total),
        tube=_serialize_segment(wres.tube),
        baffle=_serialize_segment(wres.baffle),
        channels=_serialize_segment(wres.channels),
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/calculate",
    response_model=HeatCalcResponse,
)
async def calculate_heat_exchanger(
    req: HeatCalcRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HeatCalcResponse:
    """POST /api/v1/heat/calculate：换热器 LMTD/ε-NTU/传热压降/校核（只算）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN；project_id 访问守卫。
    全部 ChEDL 内核（ht==1.2.0）经 chedl_wrapper 调用。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
    )
    geometry = (
        HeatGeometryInput(**req.geometry.model_dump()) if req.geometry is not None else None
    )
    air_cooler = (
        HeatAirCoolerGeometryInput(**req.air_cooler.model_dump())
        if req.air_cooler is not None
        else None
    )
    inp = HeatCalcInput(
        method=req.method,
        arrangement=req.arrangement,
        shell_count=req.shell_count,
        hot_inlet_c=req.hot_inlet_c,
        cold_inlet_c=req.cold_inlet_c,
        hot_outlet_c=req.hot_outlet_c,
        cold_outlet_c=req.cold_outlet_c,
        ua_w_k=req.ua_w_k,
        hot=HeatSideInput(**req.hot.model_dump()),
        cold=HeatSideInput(**req.cold.model_dump()),
        geometry=geometry,
        air_cooler=air_cooler,
    )
    try:
        res = calc_heat_exchanger(inp)
    except PcsError as e:
        raise _to_http(e) from e
    return HeatCalcResponse.model_validate(res)


@router.post(
    "/import-htri",
    status_code=201,
    response_model=ImportHtriResponse,
)
async def import_htri(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: Annotated[UploadFile, File(
        ...,
        description="HTRI 报表：.txt（Xist/Xchanger Suite 文本输出）"
                  "或 .xls/.xlsx（HTRI Excel 版报表）",
    )],
    project_id: Annotated[uuid.UUID, Form(...)],
    workspace_id: Annotated[uuid.UUID, Form(...)],
    equipment_no: Annotated[str, Form(..., description="设备位号（如 E-201）")],
    tag_number: Annotated[str, Form(..., description="HeatResult.tag_number（NOT NULL）")],
    exchanger_category: Annotated[
        str, Form(..., description="SHELL_TUBE / AIR_COOL / PLATE")
    ],
    equipment_name: Annotated[str | None, Form()] = None,
    source_stream_id: Annotated[uuid.UUID | None, Form()] = None,
) -> ImportHtriResponse:
    """POST /api/v1/heat/import-htri：HTRI 文件 → HeatResult 落库。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    BLOCKER-3 守卫：user 必须是 project_id 的有效 UserProject 成员。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id, actor_roles=user.roles,
    )

    # 1. 读上传文件 → 写 tmp → 解析（parser 接收 Path）
    #
    # ⚠️ **按上传文件名后缀分派**，且临时文件必须**沿用后缀** ——
    # 原来固定 `.txt`：Excel 报表被存成 `.tmp.txt` 后走文本 parser，
    # 报「首行无法判别版本」，把用户指向**版本**问题，而真实原因是
    # 「这是 Excel，请用 Excel 入口」。错误信息指错方向比不报更难查。
    content = await file.read()
    suffix = Path(file.filename or "").suffix.lower()
    is_excel = suffix in {".xls", ".xlt", ".xlsx", ".xlsm"}
    # ⚠️ **必须在分支之外导入**。放 `if is_excel:` 里面的话，走 .txt 路径时
    # 这个名字是**未绑定的局部变量**，而 `except (A, B)` 里的 B 在**异常发生
    # 那一刻**求值 → UnboundLocalError 把原始的 HtriParseError 顶掉，
    # 用户看到的是一个完全无关的错误。
    from app.services.heat.htri_excel_parser import HtriExcelParseError, parse_htri_excel
    try:
        with tempfile.NamedTemporaryFile(
            suffix=suffix or (".xlsx" if is_excel else ".txt"), delete=False
        ) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        try:
            if is_excel:
                from app.services.heat.htri_excel_parser import (
                    HtriExcelParseError,
                    parse_htri_excel,
                )

                htri = parse_htri_excel(tmp_path)
            else:
                htri = parse_htri(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)
    except (HtriParseError, HtriExcelParseError) as e:
        # 解析失败 → 422 HEAT_INPUT_ERROR
        raise CorePcsError(
            code="HEAT_INPUT_ERROR",
            message=f"HTRI 文件解析失败：{e}",
            status=422,
        ) from e
    except ImportError as e:      # openpyxl/xlrd 缺失
        raise CorePcsError(
            code="HEAT_IMPORT_UNAVAILABLE",
            message=f"解析 Excel 版 HTRI 报表所需的库不可用：{e}",
            status=500,
        ) from e

    # 2. service 层 import
    try:
        record, outlet = await import_htri_heat_result(
            db,
            project_id=project_id,
            workspace_id=workspace_id,
            equipment_no=equipment_no,
            equipment_name=equipment_name,
            tag_number=tag_number,
            exchanger_category=exchanger_category,
            htri=htri,
            source_stream_id=source_stream_id,
        )
    except PcsError as e:
        raise _to_http(e) from e

    # 3. 响应
    return ImportHtriResponse(
        calc_id=record.heat_exchanger_id,
        calc_type="HEAT",
        record_hash=record.record_hash,
        project_id=project_id,
        equipment_no=equipment_no,
        equipment_name=record.equipment_name,  # OPEN-7：透传，import() 后免 get()
        tag_number=tag_number,
        exchanger_category=exchanger_category,
        duty_w=record.duty,
        output_json=record.output_json or {},  # OPEN-7：透传 HTRI 摘录
        outlet_stream_id=outlet.stream_id if outlet else None,
        outlet_stream_name=outlet.stream_name if outlet else None,
        sign_status=record.sign_status.value,
    )


@router.get(
    "/{heat_id}",
    response_model=HeatResultResponse,
)
async def get_heat(
    heat_id: uuid.UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HeatResultResponse:
    """GET /api/v1/heat/{heat_id}：HeatResult 详情（input_json / output_json / record_hash）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    BLOCKER-3 守卫：record.project_id 必须属于 user。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")

    from app.models.calc import HeatResult

    record = await db.get(HeatResult, heat_id)
    if record is None:
        raise CorePcsError(
            code="HEAT_NOT_FOUND",
            message=f"HeatResult {heat_id} 不存在",
            status=404,
        )

    # BLOCKER-3 守卫
    await check_record_access_or_404(
        db, user_id=user.user_id, record=record, actor_roles=user.roles,
        not_found_code="HEAT_NOT_FOUND", not_found_message=f"HeatResult {heat_id} 不存在",
    )

    return HeatResultResponse(
        calc_id=record.heat_exchanger_id,
        calc_type="HEAT",
        project_id=record.project_id,
        workspace_id=record.workspace_id,
        tag_number=record.tag_number,
        equipment_no=record.equipment_no,
        equipment_name=record.equipment_name,
        exchanger_category=record.exchanger_category,
        duty=record.duty,
        record_hash=record.record_hash,
        input_json=dict(record.input_json or {}),
        output_json=dict(record.output_json or {}),
        sign_status=record.sign_status.value,
    )


@router.post(
    "/{heat_id}/weight-estimate",
    response_model=WeightEstimateResponse,
)
async def estimate_weight_endpoint(
    heat_id: uuid.UUID,
    req: WeightEstimateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WeightEstimateResponse:
    """POST /api/v1/heat/{heat_id}/weight-estimate：TEMA 9th 重量估算。

    写入 HeatResult.output_json.total_weight_kg / weight_segments /
    weight_formula_ref（P7 UTIL 综合消费）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    BLOCKER-3 守卫：heat_id 对应 record.project_id 必须属于 user。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")

    # BLOCKER-3 守卫: 先查 record 后再 service 调用
    from app.models.calc import HeatResult
    pre_record = await db.get(HeatResult, heat_id)
    if pre_record is None:
        raise CorePcsError(
            code="HEAT_NOT_FOUND", message=f"HeatResult {heat_id} 不存在", status=404,
        )
    await check_record_access_or_404(
        db, user_id=user.user_id, record=pre_record, actor_roles=user.roles,
        not_found_code="HEAT_NOT_FOUND", not_found_message=f"HeatResult {heat_id} 不存在",
    )

    weight_input = WeightEstimateInput(**req.model_dump())
    try:
        record, wres = await estimate_heat_weight(
            db, heat_id=heat_id, weight_input=weight_input
        )
    except PcsError as e:
        raise _to_http(e) from e

    return WeightEstimateResponse(
        calc_id=record.heat_exchanger_id,
        total_weight_kg=wres.total.weight_kg,
        shell_total_kg=wres.shell_total.weight_kg,
        segments=_build_segments(wres),
        formula_ref=dict(wres.formula_ref),
        record_hash=record.record_hash,
        output_json=dict(record.output_json or {}),  # OPEN-7：免 get() roundtrip
    )


__all__ = ["router"]
