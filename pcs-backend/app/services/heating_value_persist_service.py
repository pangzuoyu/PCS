"""COMMON 气体热值结果落库 service（HeatingValueResult）。

保存语义（用户裁决 2026-12-25）：
- 计算端点只算不落库；
- 保存按钮调用 POST /common/heating-value/results；
- 提交校审由前端先保存、再走通用 `/records/HeatingValueResult/{id}/submit-approval`。

服务端**按入参重新计算**结果后落库，不信任客户端提交的结果值。
"""
from __future__ import annotations

import uuid
from dataclasses import asdict
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import HeatingValueResult as HeatingValueResultORM
from app.services.calc_lineage import finalize_calc_record
from app.services.common_service import CommonService

_FORMULA_VERSION = "HVv1.0-common-heating-value"


class HeatingValuePersistInputError(Exception):
    """heating_value_persist 输入不合法（422）。"""

    def __init__(
        self,
        message: str,
        code: str = "HEATING_VALUE_PERSIST_INPUT_ERROR",
    ):
        super().__init__(message)
        self.message = message
        self.code = code


async def save_heating_value_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    standard_profile_code: str,
    calc_type: str,
    compositions: list[dict[str, Any]],
    excess_air_pct: float,
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> HeatingValueResultORM:
    """按入参重算气体热值并落库（含 record_hash / 血缘收口）。"""
    if not tag_number or not tag_number.strip():
        raise HeatingValuePersistInputError("tag_number 不能为空")
    if not standard_profile_code or not standard_profile_code.strip():
        raise HeatingValuePersistInputError("standard_profile_code 不能为空")
    if not calc_type or not calc_type.strip():
        raise HeatingValuePersistInputError("calc_type 不能为空")

    result = CommonService.calculate_gas_heating_value(
        compositions, excess_air_pct
    )
    result_dict = asdict(result)

    record = HeatingValueResultORM(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag_number.strip(),
        standard_profile_code=standard_profile_code.strip(),
        calc_type=calc_type.strip(),
        sign_status=sign_status,
        created_by=created_by,
        excess_air_pct=excess_air_pct,
        feed_mw_kg_per_kmol=result.feed_mw_kg_per_kmol,
        hhv_mj_per_sm3=result.hhv_mj_per_sm3,
        hhv_btu_per_scf=result.hhv_btu_per_scf,
        lhv_mj_per_sm3=result.lhv_mj_per_sm3,
        lhv_btu_per_scf=result.lhv_btu_per_scf,
        stoichiometric_air_sm3_per_sm3=result.stoichiometric_air_sm3_per_sm3,
        flue_gas_sm3_per_sm3=result.flue_gas_sm3_per_sm3,
        flue_gas_mw_kg_per_kmol=result.flue_gas_mw_kg_per_kmol,
        flue_gas_composition=result.flue_gas_composition,
        formula_ref=result.formula_ref,
        input_json={
            "compositions": compositions,
            "excess_air_pct": excess_air_pct,
        },
        output_json=result_dict,
    )
    session.add(record)
    await session.flush()

    await finalize_calc_record(
        session,
        record,
        source_stream_ids=[],
        formula_version=_FORMULA_VERSION,
    )
    await session.commit()
    await session.refresh(record)
    return record


__all__ = ["HeatingValuePersistInputError", "save_heating_value_result"]
