"""BEDD 版本：展平 / 差异 / 导入合并 / 创建送审 / 批准发布。"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.db.locking import apply_row_lock
from app.models.bedd import BeddRevision
from app.models.project import Project
from app.schemas.bedd import (
    BEDD_FIELDS,
    BEDD_GROUP_LABELS,
    BeddDocument,
)
from app.services.actors import Actor
from app.services.calc_lineage import compute_record_hash
from app.services.exceptions import PcsError
from app.services.record_submission import submit_record_for_check


@dataclass(frozen=True)
class BeddRevisionSource:
    """版本来源信息（手工保存 / 文件导入）。"""

    source_type: str = "MANUAL"
    source_filename: str | None = None
    source_format: str | None = None
    source_extract: dict[str, Any] | None = None
    warnings: list[dict[str, str]] | None = None


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


def _clean_value(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value


def _drop_blank_raw(document: dict[str, Any]) -> dict[str, Any]:
    """校验前剔除空值：数字字段上的空串/None 视为「无值」而非类型错误。"""
    cleaned: dict[str, Any] = {}
    for group, values in document.items():
        if isinstance(values, dict):
            cleaned[group] = {
                key: value
                for key, value in values.items()
                if not _is_empty(value)
            }
        else:
            cleaned[group] = values
    return cleaned


def sparse_document(document: BeddDocument | dict[str, Any]) -> dict[str, dict[str, Any]]:
    """规范化文档：仅保留非空字段（空串 / None 丢弃，数字 0 保留）。"""
    model = (
        document
        if isinstance(document, BeddDocument)
        else BeddDocument.model_validate(_drop_blank_raw(document))
    )
    dumped = model.model_dump()
    result: dict[str, dict[str, Any]] = {}
    for group, fields in BEDD_FIELDS.items():
        group_values = dumped.get(group) or {}
        clean: dict[str, Any] = {}
        for field_key, *_ in fields:
            value = group_values.get(field_key)
            if _is_empty(value):
                continue
            clean[field_key] = _clean_value(value)
        if clean:
            result[group] = clean
    return result


def flatten_document(document: BeddDocument | dict[str, Any]) -> dict[str, Any]:
    """按 `BEDD_FIELDS` 顺序展平为 `group.field -> value`。"""
    sparse = sparse_document(document)
    flat: dict[str, Any] = {}
    for group, fields in BEDD_FIELDS.items():
        group_values = sparse.get(group, {})
        for field_key, *_ in fields:
            flat[f"{group}.{field_key}"] = group_values.get(field_key)
    return flat


def diff_document(
    old: BeddDocument | dict[str, Any],
    new: BeddDocument | dict[str, Any],
) -> list[dict[str, Any]]:
    """对比两份 BEDD 文档，按字段表顺序返回变化项。"""
    old_flat = flatten_document(old)
    new_flat = flatten_document(new)
    changes: list[dict[str, Any]] = []
    for group, fields in BEDD_FIELDS.items():
        for field_key, label, _widget, _kind, _unit in fields:
            key = f"{group}.{field_key}"
            old_value = old_flat.get(key)
            new_value = new_flat.get(key)
            if _is_empty(old_value) and _is_empty(new_value):
                continue
            if old_value == new_value:
                continue
            if _is_empty(old_value):
                change_type = "added"
            elif _is_empty(new_value):
                change_type = "removed"
            else:
                change_type = "changed"
            changes.append(
                {
                    "group": group,
                    "group_label": BEDD_GROUP_LABELS[group],
                    "field": field_key,
                    "label": label,
                    "old_value": old_value,
                    "new_value": new_value,
                    "change_type": change_type,
                }
            )
    return changes


def merge_import_document(
    base: BeddDocument | dict[str, Any],
    parsed: BeddDocument | dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """导入合并：解析出的非空字段覆盖基线，未识别字段保持不动。"""
    merged: dict[str, dict[str, Any]] = {
        group: dict(values) for group, values in sparse_document(base).items()
    }
    for group, values in sparse_document(parsed).items():
        merged.setdefault(group, {}).update(values)
    return sparse_document(merged)


async def _latest_applied_revision(
    db: AsyncSession, project_id: uuid.UUID
) -> BeddRevision | None:
    return (
        await db.execute(
            select(BeddRevision)
            .where(
                BeddRevision.project_id == project_id,
                BeddRevision.applied_at.is_not(None),
            )
            .order_by(BeddRevision.version_no.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def get_active_revision(
    db: AsyncSession, project_id: uuid.UUID
) -> BeddRevision | None:
    return await _latest_applied_revision(db, project_id)


async def get_pending_revision(
    db: AsyncSession, project_id: uuid.UUID
) -> BeddRevision | None:
    """最新版本处于待处理态（含 CHECK_REJECTED，供前端重提/查看）。

    只看项目最新版本：旧版本被退回后若已创建并批准了更新版本，
    旧 CHECK_REJECTED 不应再作为待处理版本返回。
    """
    latest = (
        await db.execute(
            select(BeddRevision)
            .where(BeddRevision.project_id == project_id)
            .order_by(BeddRevision.version_no.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest is None:
        return None
    status_value = getattr(latest.sign_status, "value", latest.sign_status)
    if status_value in {
        RecordSignStatus9.DRAFT.value,
        RecordSignStatus9.IN_APPROVAL.value,
        RecordSignStatus9.CHECK_REJECTED.value,
    }:
        return latest
    return None


async def _blocking_revision(
    db: AsyncSession, project_id: uuid.UUID
) -> BeddRevision | None:
    return (
        await db.execute(
            select(BeddRevision)
            .where(
                BeddRevision.project_id == project_id,
                BeddRevision.sign_status.in_(
                    [RecordSignStatus9.DRAFT, RecordSignStatus9.IN_APPROVAL]
                ),
            )
            .order_by(BeddRevision.version_no.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def create_revision_and_submit(
    db: AsyncSession,
    project: Project,
    document: BeddDocument | dict[str, Any],
    source: BeddRevisionSource,
    actor: Actor,
) -> BeddRevision:
    """创建新版本并送审（同一事务；失败整体回滚）。"""
    locked_project = (
        await db.execute(
            apply_row_lock(
                select(Project).where(Project.project_id == project.project_id)
            )
        )
    ).scalar_one_or_none()
    if locked_project is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND",
            status=404,
            message=f"Project not found: {project.project_id}",
        )

    blocking = await _blocking_revision(db, project.project_id)
    if blocking is not None:
        status_value = getattr(blocking.sign_status, "value", blocking.sign_status)
        raise PcsError(
            code="BEDD_PENDING_REVISION",
            status=409,
            message=(
                f"项目已有待审批的 BEDD 版本 v{blocking.version_no}（{status_value}）"
                "⇒ 请先完成审批或退回处理后再创建新版本"
            ),
        )

    active_sparse = sparse_document(locked_project.bedd_json or {})
    input_sparse = sparse_document(document)
    if source.source_type.upper() == "IMPORT":
        target_sparse = merge_import_document(active_sparse, input_sparse)
    else:
        target_sparse = input_sparse
    changes = diff_document(active_sparse, target_sparse)
    if not changes:
        raise PcsError(
            code="BEDD_NO_CHANGES",
            status=409,
            message="BEDD 文档相对当前生效版本没有变化，无需创建新版本",
        )

    active_revision = await _latest_applied_revision(db, project.project_id)
    max_version = (
        await db.execute(
            select(func.coalesce(func.max(BeddRevision.version_no), 0)).where(
                BeddRevision.project_id == project.project_id
            )
        )
    ).scalar_one()

    source_extract: dict[str, Any] | None = None
    if source.source_extract is not None:
        source_extract = dict(source.source_extract)
    if source.warnings:
        source_extract = {**(source_extract or {}), "warnings": source.warnings}

    try:
        revision = BeddRevision(
            project_id=project.project_id,
            workspace_id=locked_project.workspace_id,
            version_no=int(max_version) + 1,
            document_json=target_sparse,
            base_version_no=(
                active_revision.version_no if active_revision is not None else None
            ),
            change_summary_json=changes,
            source_type=source.source_type.upper(),
            source_filename=source.source_filename,
            source_format=(
                source.source_format.lower() if source.source_format else None
            ),
            source_extract_json=source_extract,
        )
        db.add(revision)
        await db.flush()
        revision.record_hash = compute_record_hash(revision)
        await db.flush()
        await submit_record_for_check(
            db,
            record=revision,
            actor_user_id=actor.user_id,
            actor_role=actor.role,
            reason="BEDD 新版本送审",
        )
        await db.flush()
        return revision
    except Exception:
        await db.rollback()
        raise


async def publish_approved_bedd_revision(
    db: AsyncSession,
    revision: BeddRevision,
    actor_user_id: uuid.UUID | None = None,
) -> None:
    """最后一步审批通过：把版本快照发布到 `projects.bedd_json`，并同事务批准公用工程物流。"""
    project = await db.get(Project, revision.project_id)
    if project is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND",
            status=404,
            message=f"Project not found: {revision.project_id}",
        )
    document = dict(revision.document_json or {})
    project.bedd_json = document
    revision.applied_at = datetime.now(UTC)
    await db.flush()
    from app.services.bedd_utility_streams import sync_bedd_utility_streams

    await sync_bedd_utility_streams(
        db,
        project=project,
        document=document,
        revision_id=revision.revision_id,
        actor_user_id=actor_user_id,
    )
