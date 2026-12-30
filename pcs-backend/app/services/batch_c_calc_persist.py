"""批 C 计算结果落库 service（6 张表）。

每个入口一个 save 函数：服务端按入参**重新计算**后落库（不信任客户端结果），
统一走 ``finalize_calc_record``（add → flush → 收口 → commit → refresh）。

位号唯一：``(project_id, tag_number)`` 撞号前置查重 ⇒ 409
（各域 ``<DOMAIN>_TAG_CONFLICT``）；并发窗口由 DB 唯一约束兜底并翻成同一 409。
``calc_restriction_hem`` 抛裸 ValueError ⇒ 本层/端点层转 422
``RESTRICTION_HEM_INPUT_ERROR``（不改服务函数）。
"""
from __future__ import annotations

import uuid
from dataclasses import asdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import (
    As2360LimitResult,
    As2360SizingResult,
    RestrictionHemResult,
    SurgePressureResult,
    ThreePhaseSeparatorResult,
    TowerCurveResult,
)
from app.services.calc_lineage import finalize_calc_record
from app.services.cool_tower.tower_curve import (
    TowerCurveInput,
    calc_tower_curve_kav_l,
)
from app.services.cv.as_2360_1_1_service import (
    As2360LimitInput,
    As2360SizingInput,
    calc_as_2360_1_1_limit,
    calc_as_2360_1_1_sizing,
)
from app.services.exceptions import PcsError
from app.services.pipe_net.surge_pressure import (
    SurgePressureInput,
    calc_water_hammer_surge,
)
from app.services.restriction.restriction_engine import (
    HEMResult,
    calc_restriction_hem,
)
from app.services.sep_equip.three_phase_separator_service import (
    ThreePhaseSeparatorInput,
    calc_three_phase_separator,
)

_FV_SURGE = "batch-c-surge-pressure-v1"
_FV_THREE_PHASE = "batch-c-three-phase-separator-v1"
_FV_AS2360_LIMIT = "batch-c-as-2360-limit-v1"
_FV_AS2360_SIZING = "batch-c-as-2360-sizing-v1"
_FV_HEM = "batch-c-restriction-hem-v1"
_FV_TOWER_CURVE = "batch-c-tower-curve-v1"


class BatchCCalcPersistInputError(PcsError):
    """批 C 计算结果落库输入不合法（422）。"""

    code = "BATCH_C_CALC_PERSIST_INPUT_ERROR"
    status = 422


class RestrictionHemInputError(PcsError):
    """限制装置 HEM 输入不合法（422）。"""

    code = "RESTRICTION_HEM_INPUT_ERROR"
    status = 422


class _BatchCTagConflictError(PcsError):
    status = 409


class SurgeTagConflictError(_BatchCTagConflictError):
    code = "SURGE_PRESSURE_TAG_CONFLICT"


class SepEquipTagConflictError(_BatchCTagConflictError):
    code = "SEP_EQUIP_TAG_CONFLICT"


class CvTagConflictError(_BatchCTagConflictError):
    code = "CV_TAG_CONFLICT"


class RestrictionTagConflictError(_BatchCTagConflictError):
    code = "RESTRICTION_TAG_CONFLICT"


class CoolTowerTagConflictError(_BatchCTagConflictError):
    code = "COOL_TOWER_TAG_CONFLICT"


def _clean_tag(tag_number: str) -> str:
    if not tag_number or not tag_number.strip():
        raise BatchCCalcPersistInputError("tag_number 不能为空")
    return tag_number.strip()


def _is_tag_unique_violation(exc: IntegrityError, constraint: str) -> bool:
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    if getattr(diag, "constraint_name", None) == constraint:
        return True
    text = str(orig or exc)
    return constraint in text or (
        "UNIQUE constraint failed" in text and "tag_number" in text
    )


async def _persist_new_record(
    session: AsyncSession,
    record: Any,
    *,
    model: type[Any],
    pk_attr: str,
    constraint: str,
    project_id: uuid.UUID,
    tag_number: str,
    formula_version: str,
    conflict_cls: type[PcsError],
) -> Any:
    """前置查重 → add → flush（兜底唯一冲突）→ 收口 → commit → refresh。"""
    stmt = select(getattr(model, pk_attr)).where(
        model.project_id == project_id,
        model.tag_number == tag_number,
    )
    if (await session.execute(stmt)).scalars().first() is not None:
        raise conflict_cls(
            f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
        )
    session.add(record)
    try:
        await session.flush()
    except IntegrityError as e:
        if _is_tag_unique_violation(e, constraint):
            await session.rollback()
            raise conflict_cls(
                f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
            ) from e
        raise
    await finalize_calc_record(
        session,
        record,
        source_stream_ids=[],
        formula_version=formula_version,
    )
    await session.commit()
    await session.refresh(record)
    return record


async def list_batch_c_results(
    session: AsyncSession,
    model: type[Any],
    *,
    project_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
) -> list[Any]:
    """按项目查结果列表（created_at 倒序）。"""
    stmt = (
        select(model)
        .where(model.project_id == project_id)
        .order_by(model.created_at.desc(), model.tag_number)
        .offset(skip)
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())


def calc_hem_or_422(
    *,
    Cd: float,
    A_m2: float,
    dP_pa: float,
    rho_l_kg_m3: float,
    rho_v_kg_m3: float,
    x_vapor_outlet: float,
) -> HEMResult:
    """调用 HEM 服务并把裸 ValueError 转 422 PcsError。"""
    try:
        return calc_restriction_hem(
            Cd=Cd,
            A_m2=A_m2,
            dP_pa=dP_pa,
            rho_l_kg_m3=rho_l_kg_m3,
            rho_v_kg_m3=rho_v_kg_m3,
            x_vapor_outlet=x_vapor_outlet,
        )
    except ValueError as e:
        raise RestrictionHemInputError(str(e)) from e


async def save_surge_pressure_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: SurgePressureInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> SurgePressureResult:
    """按入参重算浪涌压力并落库（surge_pressure_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_water_hammer_surge(inp)
    record = SurgePressureResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **asdict(res),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=SurgePressureResult,
        pk_attr="surge_pressure_id",
        constraint="uq_surge_pressure_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_SURGE,
        conflict_cls=SurgeTagConflictError,
    )


def _three_phase_output(res: Any) -> dict[str, Any]:
    out = asdict(res)
    out["gas_flow_warnings"] = list(res.gas_flow_warnings)
    out["instrument_spacing"] = [asdict(r) for r in res.instrument_spacing]
    return out


async def save_three_phase_separator_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: ThreePhaseSeparatorInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> ThreePhaseSeparatorResult:
    """按入参重算三相分离器并落库（three_phase_separator_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_three_phase_separator(inp)
    out = _three_phase_output(res)
    record = ThreePhaseSeparatorResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **out,
        input_json=asdict(inp),
        output_json=out,
    )
    return await _persist_new_record(
        session,
        record,
        model=ThreePhaseSeparatorResult,
        pk_attr="three_phase_separator_id",
        constraint="uq_three_phase_separator_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_THREE_PHASE,
        conflict_cls=SepEquipTagConflictError,
    )


async def save_as_2360_limit_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: As2360LimitInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> As2360LimitResult:
    """按入参重算 AS 2360.1.1 Limit 并落库（as_2360_limit_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_as_2360_1_1_limit(inp)
    record = As2360LimitResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **asdict(res),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=As2360LimitResult,
        pk_attr="as_2360_limit_id",
        constraint="uq_as_2360_limit_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_AS2360_LIMIT,
        conflict_cls=CvTagConflictError,
    )


async def save_as_2360_sizing_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: As2360SizingInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> As2360SizingResult:
    """按入参重算 AS 2360.1.1 Sizing 并落库（as_2360_sizing_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_as_2360_1_1_sizing(inp)
    record = As2360SizingResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **asdict(res),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=As2360SizingResult,
        pk_attr="as_2360_sizing_id",
        constraint="uq_as_2360_sizing_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_AS2360_SIZING,
        conflict_cls=CvTagConflictError,
    )


async def save_restriction_hem_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    Cd: float,
    A_m2: float,
    dP_pa: float,
    rho_l_kg_m3: float,
    rho_v_kg_m3: float,
    x_vapor_outlet: float,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> RestrictionHemResult:
    """按入参重算 HEM 并落库（restriction_hem_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_hem_or_422(
        Cd=Cd,
        A_m2=A_m2,
        dP_pa=dP_pa,
        rho_l_kg_m3=rho_l_kg_m3,
        rho_v_kg_m3=rho_v_kg_m3,
        x_vapor_outlet=x_vapor_outlet,
    )
    res_dict = asdict(res)
    record = RestrictionHemResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        Cd=Cd,
        A_m2=A_m2,
        dP_pa=dP_pa,
        rho_l_kg_m3=rho_l_kg_m3,
        rho_v_kg_m3=rho_v_kg_m3,
        x_vapor_outlet=x_vapor_outlet,
        G_hem_kg_s=res_dict["G_hem_kg_s"],
        rho_hem_kg_m3=res_dict["rho_hem_kg_m3"],
        F_t=res_dict["F_t"],
        input_json={
            "Cd": Cd,
            "A_m2": A_m2,
            "dP_pa": dP_pa,
            "rho_l_kg_m3": rho_l_kg_m3,
            "rho_v_kg_m3": rho_v_kg_m3,
            "x_vapor_outlet": x_vapor_outlet,
        },
        output_json=res_dict,
    )
    return await _persist_new_record(
        session,
        record,
        model=RestrictionHemResult,
        pk_attr="restriction_hem_id",
        constraint="uq_restriction_hem_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_HEM,
        conflict_cls=RestrictionTagConflictError,
    )


async def save_tower_curve_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: TowerCurveInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> TowerCurveResult:
    """按入参重算冷却塔特性曲线并落库（tower_curve_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_tower_curve_kav_l(inp)
    record = TowerCurveResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        c=inp.c,
        m=inp.m,
        l_g_ratio=inp.l_g_ratio,
        curve_source=res.curve_source,
        kav_l=res.kav_l,
        formula_ref=res.formula_ref,
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=TowerCurveResult,
        pk_attr="tower_curve_id",
        constraint="uq_tower_curve_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_TOWER_CURVE,
        conflict_cls=CoolTowerTagConflictError,
    )
