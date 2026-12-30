"""AACE Class 4 估算落库 / 列表 / 详情 / 删除（service 层）。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calc import AaceClass4Estimate
from app.services.calc_lineage import finalize_calc_record
from app.services.exceptions import PcsError

_FORMULA_VERSION = "AACE_CLASS4_v1.0"


class AaceClass4NotFoundError(PcsError):
    code = "AACE_CLASS4_ESTIMATE_NOT_FOUND"
    status = 404


async def create_aace_class4_estimate(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    name: str,
    payload: dict[str, Any],
    result: dict[str, Any],
    actor_id: uuid.UUID | None = None,
) -> AaceClass4Estimate:
    record = AaceClass4Estimate(
        project_id=project_id,
        name=name,
        currency=result["currency"],
        exchange_rate=float(result["exchange_rate"]),
        base_total=float(result["base_total"]),
        p50_total=float(result["monte_carlo"]["p50"]),
        p85_total=float(result["monte_carlo"]["p85"]),
        input_json=payload,
        result_json=result,
        created_by=actor_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(record)
    await finalize_calc_record(
        db,
        record,
        source_stream_ids=[],
        formula_version=_FORMULA_VERSION,
    )
    await db.flush()
    return record


async def list_aace_class4_estimates(
    db: AsyncSession, *, project_id: uuid.UUID
) -> list[AaceClass4Estimate]:
    stmt = (
        select(AaceClass4Estimate)
        .where(AaceClass4Estimate.project_id == project_id)
        .order_by(AaceClass4Estimate.created_at.desc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_aace_class4_estimate(
    db: AsyncSession, *, estimate_id: uuid.UUID
) -> AaceClass4Estimate:
    record = await db.get(AaceClass4Estimate, estimate_id)
    if record is None:
        raise AaceClass4NotFoundError(f"Estimate {estimate_id} not found")
    return record


async def delete_aace_class4_estimate(
    db: AsyncSession, *, estimate_id: uuid.UUID
) -> AaceClass4Estimate:
    record = await get_aace_class4_estimate(db, estimate_id=estimate_id)
    await db.delete(record)
    return record
