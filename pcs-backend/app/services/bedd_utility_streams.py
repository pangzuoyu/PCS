"""BEDD 公用工程规格 → 物流（同事务生成/更新并随 BEDD 批准生效）。"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import StreamSignStatus
from app.models.project import Project, Stream
from app.services.atmosphere import resolve_atmosphere_pa
from app.services.calc_lineage import compute_record_hash
from app.services.exceptions import PcsError
from app.services.stream_service import resolve_stream_approval_depth

BEDD_SOURCE_PREFIX = "BEDD:"
DEFAULT_STREAM_PREFIX = "BEDD-UTL-"


def _resolve_stream_name(spec: dict[str, Any]) -> str:
    raw = spec.get("stream_name") or f"{DEFAULT_STREAM_PREFIX}{spec.get('key', '')}"
    return str(raw).strip()[:100]


def _clip(value: Any, limit: int) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:limit]


def _description(spec: dict[str, Any]) -> str | None:
    parts = [str(spec.get("name") or "").strip()]
    for key in ("quality", "notes"):
        text = _clip(spec.get(key), 240)
        if text:
            parts.append(text)
    joined = " | ".join(part for part in parts if part)
    return _clip(joined, 500)


def _apply_spec(
    stream: Stream,
    spec: dict[str, Any],
    *,
    revision_id: uuid.UUID,
    approval_depth: int,
    atmosphere_pa: float,
    actor_user_id: uuid.UUID | None,
    now: datetime,
) -> None:
    phase = spec.get("phase") or "LIQUID"
    density = spec.get("density")
    stream.phase = phase
    stream.raw_phase = None
    stream.temp = spec.get("temp")
    stream.press = spec.get("press")
    stream.atmosphere_pa = atmosphere_pa
    stream.mass_flow = spec.get("mass_flow")
    stream.std_gas_flow = spec.get("standard_flow")
    stream.volumetric_flow = spec.get("volumetric_flow")
    stream.molecular_weight = spec.get("molecular_weight")
    stream.composition_json = spec.get("composition_json") or None
    if phase == "VAPOR":
        stream.vapor_density = density
        stream.liquid_density = None
    else:
        stream.liquid_density = density
        stream.vapor_density = None
    stream.description = _description(spec)
    stream.data_mode = "CHEMICAL"
    stream.source = "MANUAL"
    stream.source_type = "MANUAL"
    stream.source_file = f"{BEDD_SOURCE_PREFIX}{revision_id}"
    stream.case_type = "NORMAL"
    stream.approval_depth = approval_depth
    stream.approval_step = None
    stream.sign_status = StreamSignStatus.CHECKED
    stream.checked_by = actor_user_id
    stream.checked_at = now
    stream.last_change_reason = "CLIENT_DATA_UPDATE"
    stream.last_change_note = _clip(f"BEDD 批准同步：{spec.get('name') or spec.get('key')}", 500)
    stream.last_changed_by = actor_user_id
    stream.last_changed_at = now


async def sync_bedd_utility_streams(
    db: AsyncSession,
    *,
    project: Project,
    document: dict[str, Any],
    revision_id: uuid.UUID,
    actor_user_id: uuid.UUID | None = None,
) -> list[Stream]:
    """按已批准 BEDD 的 utility_streams 生成/更新物流，状态直接为 CHECKED。

    与 BEDD 发布处于同一事务；任何冲突抛 PcsError 使整次审批回滚。
    """
    utilities = document.get("utilities") or {}
    specs = utilities.get("utility_streams") or []
    existing_rows = (
        await db.execute(select(Stream).where(Stream.project_id == project.project_id))
    ).scalars().all()
    by_name = {row.stream_name: row for row in existing_rows}
    managed_names = {
        row.stream_name
        for row in existing_rows
        if (row.source_file or "").startswith(BEDD_SOURCE_PREFIX)
    }

    approval_depth = await resolve_stream_approval_depth(db, project.project_id)
    atmosphere_pa = await resolve_atmosphere_pa(db, project.project_id)
    now = datetime.now(UTC)

    wanted: set[str] = set()
    touched: list[Stream] = []
    for spec in specs:
        if not isinstance(spec, dict):
            continue
        stream_name = _resolve_stream_name(spec)
        if not stream_name:
            continue
        wanted.add(stream_name)
        existing = by_name.get(stream_name)
        if existing is not None and not (existing.source_file or "").startswith(BEDD_SOURCE_PREFIX):
            raise PcsError(
                code="BEDD_UTILITY_STREAM_CONFLICT",
                status=409,
                message=(
                    f"公用工程物流名 {stream_name} 已被项目内已有物流占用 ⇒ "
                    "请在 BEDD 公用工程中修改 stream_name 后重新提交"
                ),
            )
        if existing is None:
            existing = Stream(
                project_id=project.project_id,
                workspace_id=project.workspace_id,
                stream_name=stream_name,
                approval_depth=approval_depth,
                record_hash="",
                source="MANUAL",
                source_type="MANUAL",
                data_mode="CHEMICAL",
            )
            db.add(existing)
            by_name[stream_name] = existing
        _apply_spec(
            existing,
            spec,
            revision_id=revision_id,
            approval_depth=approval_depth,
            atmosphere_pa=atmosphere_pa,
            actor_user_id=actor_user_id,
            now=now,
        )
        touched.append(existing)

    # 曾被 BEDD 生成、但新版本已移除的公用工程物流 → 置为 OBSOLETE（不物理删除）
    for name in managed_names - wanted:
        stream = by_name.get(name)
        if stream is not None and stream.sign_status != StreamSignStatus.OBSOLETE:
            stream.sign_status = StreamSignStatus.OBSOLETE
            stream.approval_step = None
            stream.last_change_reason = "CLIENT_DATA_UPDATE"
            stream.last_change_note = "BEDD 新版本已移除该公用工程物流"
            stream.last_changed_by = actor_user_id
            stream.last_changed_at = now
            touched.append(stream)

    if touched:
        await db.flush()
        for stream in touched:
            stream.record_hash = compute_record_hash(stream)
        await db.flush()
    return touched
