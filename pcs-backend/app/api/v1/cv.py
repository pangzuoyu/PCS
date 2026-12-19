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
from app.schemas.cv import CvCalculateRequest, CvCalculateResponse
from app.services.cv.cv_persist import CvService
from app.services.cv.cv_phase_rules import missing_phase_params

router = APIRouter(prefix="/cv", tags=["cv"])


@router.post(
    "/calculate",
    status_code=201,
    response_model=CvCalculateResponse,
)
async def cv_calculate(
    req: CvCalculateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: AsyncSession = Depends(get_db),
) -> CvCalculateResponse:
    """POST /api/v1/cv/calculate：调节阀 Cv 单工况计算落库。

    流程：
    0. BLOCKER-3 P7-7+ 守卫: actor 必须有 req.project_id 访问权 (防 IDOR)
    1. CvService.persist_calculate（调 CvEngine + 落 cv_results + outlet stream）
    2. 查 outlet stream（upstream_stream_id == source_stream_id）
    3. 组装 CvCalculateResponse 返回

    Returns:
        201 + cv_result_id + outlet_stream_id + 关键计算字段
    """
    # BLOCKER-3 P7-7+ IDOR 防护: project_id 来自 body, 必须 actor 验证访问权
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id,
        actor_roles=user.roles,
    )
    # ⚠️ **按相态的必填参数聚合判定**（TODO-274 · 清理计划 §1.4 · D8-A）
    # ⇒ ⇒ ⇒ 一次列出**全部**缺项（不是「修一个报一个」）
    # ⇒ ⇒ ⇒ 且**只列不合格的那些**（不把别相态的参数混进文案）
    # ⇒ ⇒ ⇒ 放端点层（而非 Pydantic model_validator）⇒ ⇒ ⇒ 信封沿用
    #     cv 端点既有约定 `code="CV_INVALID_INPUT"`（TODO-272）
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
        # CvEngine 参数异常（SG<=0 / Pc<=Pv / Q<=0 等）→ 422 envelope
        # ⚠️ **不用 `HTTPException`**（TODO-272）：全局 handler 把它渲染成
        #    `code = "HTTP_422"` + `message = str(exc.detail)`
        # ⇒ ⇒ ⇒ 而 `detail` 是**整个 dict** ⇒ ⇒ ⇒ 用户看到的是
        #    `"{'code': 'CV_INVALID_INPUT', 'message': ...}"`（dict 的 repr）
        # ⇒ ⇒ ⇒ 不可读 ⇒ ⇒ ⇒ 改抛 `PcsError` ⇒ ⇒ ⇒ 信封是
        #    `{code: "CV_INVALID_INPUT", message: <可读中文>}`。
        raise PcsError(code="CV_INVALID_INPUT", message=str(e), status=422) from e

    # ⚠️ **查 outlet stream 必须按「本次计算那一条」定位**（2026-12-13 修）。
    #
    # ⇒ 旧写法：**只**按 `upstream_stream_id` 查 + `.scalar_one()`
    # ⇒ ⇒ ⇒ 它假设「**一条源流只对应一条出口流**」
    # ⇒ ⇒ ⇒ 而 pipe / pump / psv / cv **各算一次各建一条** ⇒ 同一条源流本来
    #       就可以有多条出口流 ⇒ ⇒ ⇒ 第二次算同一源流 ⇒ 查到 2 行
    # ⇒ ⇒ ⇒ `MultipleResultsFound` ⇒ ⇒ ⇒ **未捕获 ⇒ 500**
    # ⇒ ⇒ ⇒ 「换个工况再算一遍」是**正常业务动作** ⇒ ⇒ ⇒ 端点必须照样成功。
    #
    # ⇒ 改按**本次计算独有**的 `device`（= `CV-{tag_number}`）定位
    # ⇒ ⇒ ⇒ 精确到「这一条」⇒ ⇒ ⇒ 与源流有多少条出口流**无关**。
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
        # ⚠️ 不可达（service 层刚建完就 commit 了）⇒ ⇒ ⇒ 真发生 = 内部状态坏了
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
        # P6-4 Task 5（C-24 Masonelian fl / SPEC §3.2.1.5）3 字段透传
        # V1.2 D3：masonelian_model 走 ORM 列；fl/flash_steam_rate_kg_s 走
        # output_json JSONB 容器（cerebrum.md Do-Not-Repeat）。
        # Optional 默认 None：仅 LIQUID 路径填充；GAS/VAPOR 路径保持 V1.0 兼容。
        fl=(cv_result.output_json or {}).get("fl"),
        flash_steam_rate_kg_s=(cv_result.output_json or {}).get("flash_steam_rate_kg_s"),
        masonelian_model=cv_result.masonelian_model,
        # ⚠️ **TODO-274 · 人裁点默认口径①**：`TWO_PHASE` 走的是**同一条气相分支**
        # ⇒ ⇒ ⇒ 放开 GAS 会顺带放出两相流的**近似**结果 ⇒ ⇒ ⇒ 响应里**标注**，
        #      否则用户会把近似值当精确值用（**静默降级**）。
        approximation_note=(
            "两相流（TWO_PHASE）当前按**气相近似分支**计算"
            "（IEC 60534-2-1 §6.3 单相气体公式）⇒ 结果为**近似值**；"
            "两相流详细法待 P6+。"
            if req.fluid_phase == "TWO_PHASE"
            else None
        ),
        standard_profile_code=cv_result.standard_profile_code,
        design_stage=cv_result.design_stage.value
        if hasattr(cv_result.design_stage, "value")
        else str(cv_result.design_stage),
        record_hash=cv_result.record_hash,
        outlet_stream_id=outlet.stream_id,
    )


__all__ = ["router"]
