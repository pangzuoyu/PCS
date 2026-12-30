"""PIPE 批 B 计算结果落库 service（12 张表）。

每个入口一个 save 函数：服务端按入参**重新计算**后落库（不信任客户端结果），
统一走 ``finalize_calc_record``（add → flush → 收口 → commit → refresh）。

位号唯一：``(project_id, tag_number)`` 撞号前置查重 ⇒ 409
``PIPE_TAG_CONFLICT``；并发窗口由 DB 唯一约束兜底并翻成同一 409。
串联管线（linked_line_sizing_results）每行一条记录：tag_number =
用户位号 + ``-01``/``-02``…，chain_tag 存用户位号，chain_index 存序号。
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
    Api14eErosionResult,
    Api14ePipeChainResult,
    Api14ePipeSizeResult,
    Api14ePressureDropResult,
    BeggsBrillHoldupResult,
    CunliffeSlugCatcherResult,
    EatonHoldupResult,
    LineSizingResult,
    LinkedLineSizingResult,
    SalamaVenkateshErosionResult,
    WallThicknessSeamlessResult,
    WallThicknessWeldedResult,
)
from app.services.calc_lineage import finalize_calc_record
from app.services.exceptions import PcsError
from app.services.pipe._line_sizing.line_sizing import (
    LineSizingInput,
    calc_line_sizing,
    calc_linked_lines,
)
from app.services.pipe.eaton_cunliffe_service import (
    CunliffeSlugCatcherInput,
    EatonHoldupInput,
    calc_cunliffe_slug_catcher,
    calc_eaton_holdup,
)
from app.services.pipe.holdup_correlation import (
    BeggsBrillHoldupInput,
    calc_beggs_brill_holdup,
)
from app.services.pipe.two_phase_erosion import (
    Api14eErosionInput,
    Api14ePressureDropInput,
    SalamaVenkateshErosionInput,
    calc_api14e_erosion_velocity,
    calc_api14e_pressure_drop,
    calc_salama_venkatesh_erosion_velocity,
)
from app.services.pipe.two_phase_sizing import (
    Api14ePipeChainInput,
    Api14ePipeSizingInput,
    calc_api14e_pipe_chain,
    calc_api14e_pipe_size,
)
from app.services.pipe.wall_thickness_service import (
    calc_wall_thickness_seamless,
    calc_wall_thickness_welded,
    nominal_thickness,
    round_to_schedule,
)

_FV_LINE = "pipe-batch-b-line-sizing-v1"
_FV_LINKED = "pipe-batch-b-linked-lines-v1"
_FV_EATON = "pipe-batch-b-eaton-holdup-v1"
_FV_CUNLIFFE = "pipe-batch-b-cunliffe-slug-catcher-v1"
_FV_API14E_EROSION = "pipe-batch-b-api14e-erosion-v1"
_FV_API14E_DP = "pipe-batch-b-api14e-pressure-drop-v1"
_FV_SALAMA = "pipe-batch-b-salama-venkatesh-v1"
_FV_API14E_SIZE = "pipe-batch-b-api14e-pipe-size-v1"
_FV_API14E_CHAIN = "pipe-batch-b-api14e-pipe-chain-v1"
_FV_BEGGS_BRILL = "pipe-batch-b-beggs-brill-v1"
_FV_WALL_SEAMLESS = "pipe-batch-b-wall-thickness-seamless-v1"
_FV_WALL_WELDED = "pipe-batch-b-wall-thickness-welded-v1"


class PipeCalcPersistInputError(PcsError):
    """PIPE 计算结果落库输入不合法（422）。"""

    code = "PIPE_CALC_PERSIST_INPUT_ERROR"
    status = 422


class PipeTagConflictError(PcsError):
    """同一项目内位号重复（409 ``PIPE_TAG_CONFLICT``）。"""

    code = "PIPE_TAG_CONFLICT"
    status = 409


def _clean_tag(tag_number: str) -> str:
    if not tag_number or not tag_number.strip():
        raise PipeCalcPersistInputError("tag_number 不能为空")
    return tag_number.strip()


def _is_tag_unique_violation(exc: IntegrityError, constraint: str) -> bool:
    """判断 IntegrityError 是否撞了 (project_id, tag_number) 唯一约束。"""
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
) -> Any:
    """前置查重 → add → flush（兜底唯一冲突）→ 收口 → commit → refresh。"""
    stmt = select(getattr(model, pk_attr)).where(
        model.project_id == project_id,
        model.tag_number == tag_number,
    )
    if (await session.execute(stmt)).scalars().first() is not None:
        raise PipeTagConflictError(
            f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
        )
    session.add(record)
    try:
        await session.flush()
    except IntegrityError as e:
        if _is_tag_unique_violation(e, constraint):
            await session.rollback()
            raise PipeTagConflictError(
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


async def list_pipe_calc_results(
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


# ---------------------------------------------------------------------------
# linked lines 共享的列映射
# ---------------------------------------------------------------------------


def _line_input_fields(inp: LineSizingInput) -> dict[str, Any]:
    return {
        "fluid_phase": inp.fluid_phase,
        "input_inlet_pressure_kpa": inp.inlet_pressure_kpa,
        "viscosity_cp": inp.viscosity_cp,
        "inlet_temperature_c": inp.inlet_temperature_c,
        "input_inner_diameter_mm": inp.inner_diameter_mm,
        "nominal_size_mm": inp.nominal_size_mm,
        "nominal_size_in": (
            None if inp.nominal_size_in is None else str(inp.nominal_size_in)
        ),
        "schedule": inp.schedule,
        "roughness_m": inp.roughness_m,
        "pipe_material": (
            None if inp.pipe_material is None else str(inp.pipe_material)
        ),
        "input_mass_flow_kg_h": inp.mass_flow_kg_h,
        "input_volumetric_flow_m3_h": inp.volumetric_flow_m3_h,
        "input_density_kg_m3": inp.density_kg_m3,
        "molecular_weight": inp.molecular_weight,
        "compressibility": inp.compressibility,
        "gas_k": inp.gas_k,
        "design_margin_pct": inp.design_margin_pct,
        "elevation_change_m": inp.elevation_change_m,
        "fittings": [asdict(f) for f in inp.fittings],
        "fittings_method": inp.fittings_method,
        "pressure_drop_items_kpa": list(inp.pressure_drop_items_kpa),
        "erosional_c_factor": inp.erosional_c_factor,
        "linked_to_previous": inp.linked_to_previous,
    }


def _line_result_fields(res: Any) -> dict[str, Any]:
    out = asdict(res)
    out["warnings"] = list(res.warnings)
    return out


# ---------------------------------------------------------------------------
# 1. 单相管线
# ---------------------------------------------------------------------------


async def save_line_sizing_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: LineSizingInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> LineSizingResult:
    """按入参重算单相管线并落库（line_sizing_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_line_sizing(inp)
    record = LineSizingResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **_line_input_fields(inp),
        **_line_result_fields(res),
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=LineSizingResult,
        pk_attr="line_sizing_id",
        constraint="uq_line_sizing_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_LINE,
    )


# ---------------------------------------------------------------------------
# 2. 串联管线（每行一条记录）
# ---------------------------------------------------------------------------


async def save_linked_line_sizing_results(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inputs: list[LineSizingInput],
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> list[LinkedLineSizingResult]:
    """串联管线一次落 N 行（每行 flush + 收口，单次 commit）。"""
    tag = _clean_tag(tag_number)
    if not inputs:
        raise PipeCalcPersistInputError("lines 不能为空")
    tags = [f"{tag}-{i + 1:02d}" for i in range(len(inputs))]
    if any(len(t) > 50 for t in tags):
        raise PipeCalcPersistInputError("chain tag_number 过长（后缀 -NN 后须 ≤ 50 字符）")
    results = calc_linked_lines(inputs)
    model = LinkedLineSizingResult
    existing = (
        await session.execute(
            select(model.tag_number).where(
                model.project_id == project_id,
                model.tag_number.in_(tags),
            )
        )
    ).scalars().all()
    if existing:
        raise PipeTagConflictError(
            f"位号 {sorted(existing)!r} 在本项目已存在（同一项目内位号唯一）"
        )
    records: list[LinkedLineSizingResult] = []
    for idx, (inp, res, row_tag) in enumerate(zip(inputs, results, tags)):
        record = model(
            project_id=project_id,
            workspace_id=workspace_id,
            tag_number=row_tag,
            chain_tag=tag,
            chain_index=idx,
            sign_status=sign_status,
            created_by=created_by,
            **_line_input_fields(inp),
            **_line_result_fields(res),
            input_json=asdict(inp),
            output_json=asdict(res),
        )
        session.add(record)
        try:
            await session.flush()
        except IntegrityError as e:
            if _is_tag_unique_violation(e, "uq_linked_line_sizing_results_tag_per_project"):
                await session.rollback()
                raise PipeTagConflictError(
                    f"位号 {row_tag!r} 在本项目已存在（同一项目内位号唯一）"
                ) from e
            raise
        await finalize_calc_record(
            session,
            record,
            source_stream_ids=[],
            formula_version=_FV_LINKED,
        )
        records.append(record)
    await session.commit()
    for record in records:
        await session.refresh(record)
    return records


# ---------------------------------------------------------------------------
# 3. Eaton 持液率
# ---------------------------------------------------------------------------


async def save_eaton_holdup_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: EatonHoldupInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> EatonHoldupResult:
    """按入参重算 Eaton 持液率并落库（eaton_holdup_results）。"""
    tag = _clean_tag(tag_number)
    res = calc_eaton_holdup(inp)
    record = EatonHoldupResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{**asdict(res), "formula_ref": dict(res.formula_ref)},
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=EatonHoldupResult,
        pk_attr="eaton_holdup_id",
        constraint="uq_eaton_holdup_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_EATON,
    )


# ---------------------------------------------------------------------------
# 4. Cunliffe slug catcher
# ---------------------------------------------------------------------------


async def save_cunliffe_slug_catcher_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: CunliffeSlugCatcherInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> CunliffeSlugCatcherResult:
    """按入参重算 Cunliffe slug catcher 并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_cunliffe_slug_catcher(inp)
    record = CunliffeSlugCatcherResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{**asdict(res), "formula_ref": dict(res.formula_ref)},
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=CunliffeSlugCatcherResult,
        pk_attr="cunliffe_slug_catcher_id",
        constraint="uq_cunliffe_slug_catcher_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_CUNLIFFE,
    )


# ---------------------------------------------------------------------------
# 5. API 14E 冲蚀速度
# ---------------------------------------------------------------------------


async def save_api14e_erosion_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: Api14eErosionInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api14eErosionResult:
    """按入参重算 API 14E 冲蚀速度并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_api14e_erosion_velocity(inp)
    record = Api14eErosionResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api14eErosionResult,
        pk_attr="api14e_erosion_id",
        constraint="uq_api14e_erosion_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_API14E_EROSION,
    )


# ---------------------------------------------------------------------------
# 6. API 14E 压降
# ---------------------------------------------------------------------------


async def save_api14e_pressure_drop_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: Api14ePressureDropInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api14ePressureDropResult:
    """按入参重算 API 14E 压降并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_api14e_pressure_drop(inp)
    record = Api14ePressureDropResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api14ePressureDropResult,
        pk_attr="api14e_pressure_drop_id",
        constraint="uq_api14e_pressure_drop_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_API14E_DP,
    )


# ---------------------------------------------------------------------------
# 7. Salama & Venkatesh 冲蚀速度
# ---------------------------------------------------------------------------


async def save_salama_venkatesh_erosion_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: SalamaVenkateshErosionInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> SalamaVenkateshErosionResult:
    """按入参重算 Salama & Venkatesh 并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_salama_venkatesh_erosion_velocity(inp)
    record = SalamaVenkateshErosionResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=SalamaVenkateshErosionResult,
        pk_attr="salama_venkatesh_erosion_id",
        constraint="uq_salama_venkatesh_erosion_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_SALAMA,
    )


# ---------------------------------------------------------------------------
# 8. API 14E 管径
# ---------------------------------------------------------------------------


async def save_api14e_pipe_size_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: Api14ePipeSizingInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api14ePipeSizeResult:
    """按入参重算 API 14E 管径并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_api14e_pipe_size(inp)
    record = Api14ePipeSizeResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api14ePipeSizeResult,
        pk_attr="api14e_pipe_size_id",
        constraint="uq_api14e_pipe_size_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_API14E_SIZE,
    )


# ---------------------------------------------------------------------------
# 9. API 14E 选径链
# ---------------------------------------------------------------------------


async def save_api14e_pipe_chain_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: Api14ePipeChainInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> Api14ePipeChainResult:
    """按入参重算 API 14E 选径链并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_api14e_pipe_chain(inp)
    record = Api14ePipeChainResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=Api14ePipeChainResult,
        pk_attr="api14e_pipe_chain_id",
        constraint="uq_api14e_pipe_chain_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_API14E_CHAIN,
    )


# ---------------------------------------------------------------------------
# 10. Beggs-Brill 持液率
# ---------------------------------------------------------------------------


async def save_beggs_brill_holdup_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    inp: BeggsBrillHoldupInput,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> BeggsBrillHoldupResult:
    """按入参重算 Beggs-Brill 持液率并落库。"""
    tag = _clean_tag(tag_number)
    res = calc_beggs_brill_holdup(inp)
    record = BeggsBrillHoldupResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        **asdict(inp),
        **{
            **asdict(res),
            "formula_ref": dict(res.formula_ref),
            "imperial_conversion": (
                dict(res.imperial_conversion)
                if res.imperial_conversion is not None else None
            ),
        },
        input_json=asdict(inp),
        output_json=asdict(res),
    )
    return await _persist_new_record(
        session,
        record,
        model=BeggsBrillHoldupResult,
        pk_attr="beggs_brill_holdup_id",
        constraint="uq_beggs_brill_holdup_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_BEGGS_BRILL,
    )


# ---------------------------------------------------------------------------
# 11/12. 壁厚（派生 t_nominal_mm / schedule 在落库层调辅助函数）
# ---------------------------------------------------------------------------


def derive_wall_thickness(t_calc: float, c_mm: float, od_mm: float) -> tuple[float, str]:
    """t_nominal_mm = t_calc + c_mm；schedule = round_to_schedule(t_nom, OD)。"""
    t_nom = nominal_thickness(t_calc, c_mm)
    return t_nom, round_to_schedule(t_nom, od_mm)


async def save_wall_thickness_seamless_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    P_MPa: float,
    D_mm: float,
    S_MPa: float,
    E: float,
    Y: float,
    c_mm: float = 0.0,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> WallThicknessSeamlessResult:
    """按入参重算无缝管壁厚并落库。"""
    tag = _clean_tag(tag_number)
    t_calc = calc_wall_thickness_seamless(P_MPa, D_mm, S_MPa, E, Y)
    t_nom, schedule = derive_wall_thickness(t_calc, c_mm, D_mm)
    record = WallThicknessSeamlessResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        P_MPa=P_MPa, D_mm=D_mm, S_MPa=S_MPa, E=E, Y=Y, c_mm=c_mm,
        t_calc_mm=t_calc,
        t_nominal_mm=t_nom,
        schedule=schedule,
        input_json={
            "P_MPa": P_MPa, "D_mm": D_mm, "S_MPa": S_MPa,
            "E": E, "Y": Y, "c_mm": c_mm,
        },
        output_json={
            "t_calc_mm": t_calc, "t_nominal_mm": t_nom, "schedule": schedule,
        },
    )
    return await _persist_new_record(
        session,
        record,
        model=WallThicknessSeamlessResult,
        pk_attr="wall_thickness_seamless_id",
        constraint="uq_wall_thickness_seamless_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_WALL_SEAMLESS,
    )


async def save_wall_thickness_welded_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    P_MPa: float,
    D_mm: float,
    S_MPa: float,
    E: float,
    Y: float,
    W: float,
    c_mm: float = 0.0,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> WallThicknessWeldedResult:
    """按入参重算焊接管壁厚并落库。"""
    tag = _clean_tag(tag_number)
    t_calc = calc_wall_thickness_welded(P_MPa, D_mm, S_MPa, E, Y, W)
    t_nom, schedule = derive_wall_thickness(t_calc, c_mm, D_mm)
    record = WallThicknessWeldedResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag,
        sign_status=sign_status,
        created_by=created_by,
        P_MPa=P_MPa, D_mm=D_mm, S_MPa=S_MPa, E=E, Y=Y, W=W, c_mm=c_mm,
        t_calc_mm=t_calc,
        t_nominal_mm=t_nom,
        schedule=schedule,
        input_json={
            "P_MPa": P_MPa, "D_mm": D_mm, "S_MPa": S_MPa,
            "E": E, "Y": Y, "W": W, "c_mm": c_mm,
        },
        output_json={
            "t_calc_mm": t_calc, "t_nominal_mm": t_nom, "schedule": schedule,
        },
    )
    return await _persist_new_record(
        session,
        record,
        model=WallThicknessWeldedResult,
        pk_attr="wall_thickness_welded_id",
        constraint="uq_wall_thickness_welded_results_tag_per_project",
        project_id=project_id,
        tag_number=tag,
        formula_version=_FV_WALL_WELDED,
    )
