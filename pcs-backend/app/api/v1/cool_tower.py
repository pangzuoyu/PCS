"""P6-2 COOL_TOWER API：Task 25 heat-load-aggregator + fan-power +
water-balance + cool_tower_persist CRUD 端点。

端点：
- POST /api/v1/cool-tower/heat-load-aggregator
    body: HeatLoadAggregatorRequest
    response: HeatLoadAggregatorResponse（§3.2.4.5）
- POST /api/v1/cool-tower/fan-power
    body: FanPowerRequest
    response: FanPowerResponse（§3.2.4.6）
- POST /api/v1/cool-tower/water-balance
    body: WaterBalanceRequest
    response: WaterBalanceResponse（§3.2.4.4 + §3.2.4.7）
- POST   /api/v1/cool-tower/results        创建 CoolingTowerResult（201）
- GET    /api/v1/cool-tower/results        列出（分页，DRAFT/CHECKED filter）
- GET    /api/v1/cool-tower/results/{id}   详情
- PATCH  /api/v1/cool-tower/results/{id}   更新（仅 DRAFT/CHANGE_PENDING 可改）
- DELETE /api/v1/cool-tower/results/{id}   软删除（→ OBSOLETE）

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
- 业务异常 → 走 core.errors.PcsError envelope
- 计算端点（heat-load-aggregator / fan-power / water-balance）不写 DB；
  落库统一由 cool_tower_persist endpoints 处理（Task 25
  SPEC §3.2.3 P6-FLR-004 镜像）
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import to_http_error as _to_http
from app.api.v1._guard import (
    RECORD_READ_ROLES,
    check_project_access_or_404,
    check_record_access_or_404,
    is_reviewer_only,
)
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import RecordSignStatus9
from app.core.errors import PcsError as CorePcsError
from app.db.session import get_db
from app.schemas.cool_tower import (
    CoolTowerResultCreateRequest,
    CoolTowerResultListResponse,
    CoolTowerResultResponse,
    CoolTowerResultUpdateRequest,
    FanPowerRequest,
    FanPowerResponse,
    HeatLoadAggregatorRequest,
    HeatLoadAggregatorResponse,
    MerkelRequest,
    MerkelResponse,
    WaterBalanceRequest,
    WaterBalanceResponse,
)
from app.schemas.edit_conflict import BASELINE_FIELDS, ConflictEnvelope
from app.services.atmosphere import resolve_project_air_state  # BEDD 空气状态
from app.services.cool_tower.cool_tower_persist_service import (  # P6-2 Task 25
    CoolTowerMerkelMismatchError,  # 批 S2j · TODO-271
    CoolTowerPersistInputError,
    CoolTowerTagDuplicateError,  # 批 S2k · D5
    save_cool_tower_result,
)
from app.services.cool_tower.cool_tower_persist_service import (
    get_cool_tower_result as get_cool_tower_result_service,
)
from app.services.cool_tower.cool_tower_persist_service import (
    list_cool_tower_results as list_cool_tower_results_service,
)
from app.services.cool_tower.cool_tower_persist_service import (
    soft_delete_cool_tower_result as soft_delete_cool_tower_result_service,
)
from app.services.cool_tower.cool_tower_persist_service import (
    update_cool_tower_result as update_cool_tower_result_service,
)
from app.services.cool_tower.fan_power import (  # P6-2 Task 25
    FanPowerInput,
    calc_fan_power,
)
from app.services.cool_tower.heat_aggregator import (  # P6-2 Task 25
    HeatAggregatorInput,
    aggregate_heat_duty,
)
from app.services.cool_tower.merkel import (  # 批 N · TODO-267 接线
    MerkelInput,
    air_enthalpy_kj_kg,
    calc_merkel_kav_l,
)
from app.services.cool_tower.water_balance import (  # P6-2 Task 24
    WaterBalanceInput,
    calc_water_balance,
)
from app.services.edit_guard import check_conflict, record_edit_audit
from app.services.exceptions import PcsError

router = APIRouter(prefix="/cool-tower", tags=["cool-tower"])


# ───────────────────────────── heat-load-aggregator ─────────────────


@router.post("/heat-load-aggregator", response_model=HeatLoadAggregatorResponse)
async def aggregate_heat_load(
    req: HeatLoadAggregatorRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HeatLoadAggregatorResponse:
    """HEAT 汇总（§3.2.4.5）：按 project_id + exchanger_category 汇总 duty kW。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 守卫
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
    )
    try:
        # 字符串 sign_status → enum（非法字面 → 422 PcsError envelope）
        sign_status_filter = tuple(
            RecordSignStatus9(s) for s in (
                req.sign_status_filter or ["DRAFT", "CHECKED"]
            )
        )
        exchanger_categories = tuple(
            req.exchanger_categories_filter or ["SHELL_TUBE", "PLATE"]
        )
        result = await aggregate_heat_duty(
            HeatAggregatorInput(
                session=db,
                project_id=req.project_id,
                exchanger_categories_filter=exchanger_categories,
                sign_status_filter=sign_status_filter,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e
    except ValueError as e:
        # enum 解析失败
        raise _to_http(
            CorePcsError(
                code="HEAT_AGGREGATOR_INPUT_ERROR",
                message=f"sign_status_filter 非法值: {e}",
                status=422,
            )
        ) from e

    return HeatLoadAggregatorResponse(
        h_aggregate_kw=result.h_aggregate_kw,
        heat_record_count=result.heat_record_count,
        per_exchanger_category=result.per_exchanger_category,
        formula_ref=result.formula_ref,
    )


# ───────────────────────────── fan-power ────────────────────────────


@router.post("/fan-power", response_model=FanPowerResponse)
async def calculate_fan_power(
    req: FanPowerRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FanPowerResponse:
    """风机功率（§3.2.4.6）：CTI 1492 经验值 P_fan = Q_air × Δp_total /
    (η_fan × η_motor × 1000)。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_fan_power(
            FanPowerInput(
                q_air_m3_s=req.q_air_m3_s,
                delta_p_total_pa=req.delta_p_total_pa,
                fan_efficiency=req.fan_efficiency,
                motor_efficiency=req.motor_efficiency,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（fan_power 是独立计算，落库由 Task 25 cool_tower_persist
    # 统一处理）
    del db  # 显式不使用 session（避免 pylint unused-argument）

    return FanPowerResponse(
        p_fan_kw=result.p_fan_kw,
        formula_ref=result.formula_ref,
    )


# ───────────────────────────── water-balance ─────────────────────────


@router.post("/water-balance", response_model=WaterBalanceResponse)
async def calculate_water_balance(
    req: WaterBalanceRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WaterBalanceResponse:
    """补充水量（§3.2.4.4）：M = E + D + B（蒸发 + 风吹 + 排污）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    try:
        result = calc_water_balance(
            WaterBalanceInput(
                q_w_m3_s=req.q_w_m3_s,
                delta_t_k=req.delta_t_c,  # ΔT(K) ≈ ΔT(°C) 差值等价
                cp_w=req.c_water_kj_kg_k,
                h_vap=req.h_vap_kj_kg,
                cycle_ratio=req.cycle_ratio,
                drift_fraction=req.drift_fraction,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（water_balance 是独立计算，落库由 Task 25 cool_tower_persist
    # 统一处理）
    del db

    return WaterBalanceResponse(
        evaporation_m3_s=result.evaporation_m3_s,
        drift_m3_s=result.drift_m3_s,
        blowdown_m3_s=result.blowdown_m3_s,
        makeup_m3_s=result.makeup_m3_s,
        formula_ref=result.formula_ref,
    )


# ───────────────────────────── merkel（批 N · TODO-267）────────────────


@router.post("/merkel", response_model=MerkelResponse)
async def calculate_merkel(
    req: MerkelRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MerkelResponse:
    """Merkel 冷却数 KaV/L（SPEC §3.2.4.1 P6-CT-001 · Chebyshev 4 点法）。

    ⚠️ **批 N · TODO-267 的接线点**：

    - 此前 `calc_merkel_kav_l` **零生产调用方**（只有测试调它）⇒ ⇒ ⇒
      端点给它一个**生产调用方**；
    - **基准大气压取项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ ⇒ ⇒
      现场气压 ≠ 标准时，含湿量 `ws(T)` 的分母才正确
      （批 M 已把公式里的写死常量改成 `MerkelInput.p_atm_pa`）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # 项目守卫（无权 ⇒ 404，不泄漏项目存在性）
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
    )
    # 空气状态与基准气压（项目 BEDD 气象组 ⇒ 气压缺失回落标准）
    air_state = await resolve_project_air_state(db, req.project_id)
    atmosphere_pa = air_state.pressure_pa
    atmosphere_source = air_state.pressure_source
    try:
        if (
            air_state.temperature_c is not None
            and air_state.humidity_pct is not None
        ):
            ia_kj_kg = air_enthalpy_kj_kg(
                air_state.temperature_c,
                air_state.humidity_pct,
                atmosphere_pa,
            )
            air_source = "PROJECT_BEDD"
            air_temperature_c = air_state.temperature_c
            air_humidity_pct = air_state.humidity_pct
        elif req.ia_kj_kg is not None:
            ia_kj_kg = req.ia_kj_kg
            air_source = "REQUEST"
            air_temperature_c = None
            air_humidity_pct = None
        else:
            raise CorePcsError(
                code="PROJECT_BEDD_AIR_DATA_MISSING",
                message=(
                    "项目 BEDD 气象缺少温度或湿度，无法计算空气焓 ia；"
                    "请先在 BEDD 气象组填写温度与湿度"
                ),
                status=422,
            )
        result = calc_merkel_kav_l(
            MerkelInput(
                t1_c=req.t1_c,
                t2_c=req.t2_c,
                ia_kj_kg=ia_kj_kg,
                l_g_ratio=req.l_g_ratio,
                p_atm_pa=atmosphere_pa,
            )
        )
    except PcsError as e:
        raise _to_http(e) from e

    # 不写 DB（merkel 是独立计算，落库由 cool_tower_persist 统一处理）
    return MerkelResponse(
        kav_l=result.kav_l,
        ia_kj_kg=ia_kj_kg,
        air_temperature_c=air_temperature_c,
        air_humidity_pct=air_humidity_pct,
        air_source=air_source,
        atmosphere_pa=atmosphere_pa,
        atmosphere_source=atmosphere_source,
        formula_ref=result.formula_ref,
    )


# ───────────────────────────── cool_tower_persist CRUD ──────────────


@router.post("/results", response_model=CoolTowerResultResponse, status_code=201)
async def create_cool_tower_result(
    req: CoolTowerResultCreateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CoolTowerResultResponse:
    """创建 CoolingTowerResult 行（POST → 201）。

    ``save_cool_tower_result`` service 层自动 final record_hash
    （ADR-0028 §决策 4），返回创建后的完整 CoolingTowerResult 行。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    BLOCKER-3 守卫：user 必须是 req.project_id 的有效 UserProject 成员。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
    )
    # 字符串 sign_status → enum（非法字面 → 422 PcsError envelope）
    try:
        sign_status_enum = RecordSignStatus9(req.sign_status)
    except ValueError as e:
        raise _to_http(
            CorePcsError(
                code="COOL_TOWER_RESULT_SIGN_STATUS_INVALID",
                message=f"sign_status={req.sign_status!r} 非法：{e}",
                status=422,
            )
        ) from e
    # 业务 payload：排除溯源 / mixin 必填（已拆为 save_cool_tower_result
    # 显式 kwarg）
    payload = req.model_dump(
        exclude={
            "project_id",
            "workspace_id",
            "tag_number",
            "standard_profile_code",
            "calc_type",
            "sign_status",
        },
    )
    actor_id = getattr(user, "id", None) or getattr(user, "user_id", None)
    try:
        record = await save_cool_tower_result(
            db,
            project_id=req.project_id,
            workspace_id=req.workspace_id,
            tag_number=req.tag_number,
            standard_profile_code=req.standard_profile_code,
            calc_type=req.calc_type,
            sign_status=sign_status_enum,
            payload=payload,
            created_by=actor_id,
        )
    except CoolTowerPersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e
    except CoolTowerMerkelMismatchError as e:
        # ⚠️ **批 S2j · TODO-271**：提交值与服务端重算值不一致 ⇒ ⇒ ⇒ **409**
        # ⇒ ⇒ ⇒ 不是 422（入参本身合法）⇒ ⇒ ⇒ 是**契约漂移**（前端拿到的
        # `kav_l` 与服务端现在的算法/基准对不上）⇒ ⇒ ⇒ 必须让调用方看见。
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=409)
        ) from e
    except CoolTowerTagDuplicateError as e:
        # ⚠️ **批 S2k · D5**：同项目内位号重复 ⇒ ⇒ ⇒ **409**（不是 422）
        # ⇒ ⇒ ⇒ 撞的是**唯一约束** ⇒ ⇒ ⇒ 前置查重已把它变成可读文案
        # ⇒ ⇒ ⇒ 而不是等 DB 报 `IntegrityError` ⇒ ⇒ ⇒ 500。
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=409)
        ) from e

    return CoolTowerResultResponse.model_validate(record, from_attributes=True)


@router.get("/results", response_model=CoolTowerResultListResponse)
async def list_cool_tower_results(
    project_id: Annotated[uuid.UUID, Query(...)],
    standard_profile_code: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> CoolTowerResultListResponse:
    """按 project_id 列出 CoolingTowerResult（GET list，分页）。

    默认 sign_status filter = (DRAFT, CHECKED) — 排除 OBSOLETE 等门禁态。

    ACL：记录只读角色；仅校对/审核角色只返回待审核（IN_APPROVAL）。
    BLOCKER-3 守卫：user 必须是 project_id 的有效 UserProject 成员。
    """
    require_roles(user, *RECORD_READ_ROLES)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id, actor_roles=user.roles,
    )
    records = await list_cool_tower_results_service(
        db,
        project_id=project_id,
        standard_profile_code=standard_profile_code,
        sign_status_filter=(
            (RecordSignStatus9.IN_APPROVAL,) if is_reviewer_only(user) else (
                RecordSignStatus9.DRAFT, RecordSignStatus9.CHECKED
            )
        ),
        limit=limit,
        offset=offset,
    )
    items = [
        CoolTowerResultResponse.model_validate(r, from_attributes=True)
        for r in records
    ]
    return CoolTowerResultListResponse(
        items=items, total=len(items), limit=limit, offset=offset
    )


@router.get("/results/{record_id}", response_model=CoolTowerResultResponse)
async def get_cool_tower_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> CoolTowerResultResponse:
    """按 id 取 CoolingTowerResult（GET detail）。

    ACL：记录只读角色；仅校对/审核角色只能看待审核（IN_APPROVAL）。
    BLOCKER-3 守卫：record.project_id 必须属于 user。
    """
    require_roles(user, *RECORD_READ_ROLES)
    record = await get_cool_tower_result_service(db, record_id=record_id)
    if record is None:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )
    # BLOCKER-3 守卫
    await check_record_access_or_404(
        db, user_id=user.user_id, record=record, actor_roles=user.roles,
        not_found_message="CoolingTowerResult not found",
    )
    if is_reviewer_only(user) and record.sign_status != RecordSignStatus9.IN_APPROVAL:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )
    return CoolTowerResultResponse.model_validate(record, from_attributes=True)


@router.patch(
    "/results/{record_id}",
    response_model=CoolTowerResultResponse,
    responses={
        409: {
            "model": ConflictEnvelope,
            "description": (
                "编辑冲突（ADR-0048 §⑦）：冲突对象在 `detail.conflict`；"
                "前端按 `basis` 三值分流（SPEC §6.21 P9A-LCK-006）"
            ),
        }
    },
)
async def update_cool_tower_result(
    record_id: uuid.UUID,
    req: CoolTowerResultUpdateRequest,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> CoolTowerResultResponse:
    """更新 CoolingTowerResult 业务字段（PATCH；仅 DRAFT/CHANGE_PENDING 可改）。

    CHECKED / IN_APPROVAL / REVERSAL_PENDING 等锁定态拒绝更新（避免
    评审中数据漂移）。project_id 由 ACL 在 Phase 后续 PATCH 透传；本
    批次为 None（service 层不强制隔离）。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    BLOCKER-3 守卫：record.project_id 必须属于 user。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 守卫: 先查 record 后再 service 调用
    from sqlalchemy import select as _sa_select

    from app.models.calc import CoolingTowerResult
    pre_record = (await db.execute(
        _sa_select(CoolingTowerResult).where(CoolingTowerResult.cooling_tower_id == record_id)
    )).scalar_one_or_none()
    if pre_record is None:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )
    await check_record_access_or_404(
        db, user_id=user.user_id, record=pre_record, actor_roles=user.roles,
        not_found_message="CoolingTowerResult not found",
    )
    # P9A-4 D2：并发基线检查（ADR-0048 §⑥）—— 冲突 ⇒ 409，**不保存、不写审计**
    conflict = await check_conflict(
        db,
        record_type="CoolingTowerResult",
        record_id=record_id,
        expected_hash=req.expected_hash,
        expected_updated_at=req.expected_updated_at,
    )
    if conflict.conflict is not None:
        raise CorePcsError(
            code="RECORD_EDIT_CONFLICT",
            message="该记录无法安全保存，请刷新后重新编辑",
            status=409,
            detail={"conflict": conflict.conflict.model_dump(mode="json")},
        )
    payload = req.model_dump(exclude_unset=True, exclude=BASELINE_FIELDS)
    try:
        record = await update_cool_tower_result_service(
            db,
            record_id=record_id,
            project_id=None,
            payload=payload,
        )
    except CoolTowerPersistInputError as e:
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=422)
        ) from e
    except CoolTowerMerkelMismatchError as e:
        # ⚠️ **批 S2j · TODO-271**：同 create 口径 ⇒ ⇒ ⇒ **409**。
        raise _to_http(
            CorePcsError(code=e.code, message=e.message, status=409)
        ) from e
    if record is None:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )
    # 编辑审计（ADR-0048 §⑦）：changed_fields = **字段名列表**（不含值）
    await record_edit_audit(
        db,
        record_type="CoolingTowerResult",
        record_id=record_id,
        user_id=user.user_id,
        changed_fields=sorted(payload.keys()),
        overwrote_stale_baseline=conflict.overwrote_stale_baseline,
    )
    await db.commit()
    return CoolTowerResultResponse.model_validate(record, from_attributes=True)


@router.delete("/results/{record_id}", status_code=204)
async def delete_cool_tower_result(
    record_id: uuid.UUID,
    user: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> None:
    """软删除 CoolingTowerResult（DELETE → sign_status=OBSOLETE）。

    软删而非物理删除（SPEC §3.2.3 P6-FLR-004 审计要求）；记录不再被
    list 默认过滤（DRAFT/CHECKED filter）展示。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # ⚠️ **补上完全缺失的项目鉴权**（2026-10-20 P9A-4 D2 修，bug-2039）。
    # 本端点原先**根本没有** BLOCKER-3 守卫 ⇒ 任何有 DESIGNER 角色的登录
    # 用户都能软删**别人项目**的冷却塔结果（service 传的 project_id=None
    # ⇒ 那一步也没有任何隔离）。
    from sqlalchemy import select as _sa_select

    from app.models.calc import CoolingTowerResult
    pre_record = (await db.execute(
        _sa_select(CoolingTowerResult).where(
            CoolingTowerResult.cooling_tower_id == record_id
        )
    )).scalar_one_or_none()
    if pre_record is None:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )
    await check_record_access_or_404(
        db, user_id=user.user_id, record=pre_record, actor_roles=user.roles,
        not_found_message="CoolingTowerResult not found",
    )
    ok = await soft_delete_cool_tower_result_service(
        db, record_id=record_id, project_id=None
    )
    if not ok:
        raise HTTPException(
            status_code=404, detail="CoolingTowerResult not found"
        )


__all__ = ["router"]