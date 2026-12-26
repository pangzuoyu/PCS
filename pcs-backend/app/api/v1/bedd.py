"""BEDD 文档 API（导入 / 版本 / 审批 · SPEC §7.5）。

端点（挂 `/projects` 前缀）：

- `GET  /api/v1/projects/{project_id}/bedd` —— 读生效文档 + 生效版本 + 待处理版本
- `PUT  /api/v1/projects/{project_id}/bedd` —— 手工保存 ⇒ 新版本送审（不直接改写生效数据）
- `POST /api/v1/projects/{project_id}/bedd/import/preview` —— 解析文件并返回差异（不落库）
- `POST /api/v1/projects/{project_id}/bedd/revisions` —— 确认导入 ⇒ 新版本送审
- `GET  /api/v1/projects/{project_id}/bedd/revisions` —— 版本历史
- `GET  /api/v1/projects/{project_id}/bedd/revisions/{revision_id}` —— 版本详情

生效数据仍存 `projects.bedd_json`，只在 `BeddRevision` 最后一步审批通过时发布。
审批走通用记录工作流 `/records/BeddRevision/{revision_id}/...`。
ACL：读 = DESIGNER / PROCESS_CONTROLLER / CHECKER / REVIEWER / APPROVER / SYSTEM_ADMIN；
写 = DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.v1._guard import (
    check_project_access_or_404,
    require_formal_project_workspace,
)
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.models.bedd import BeddRevision
from app.models.project import Project
from app.schemas.bedd import (
    BeddChangeItem,
    BeddDocument,
    BeddImportPreviewResponse,
    BeddResponse,
    BeddRevisionCreateRequest,
    BeddRevisionListResponse,
    BeddRevisionResponse,
    BeddRevisionSummary,
)
from app.services.bedd_import import MAX_IMPORT_BYTES, parse_bedd_file
from app.services.bedd_version_service import (
    BeddRevisionSource,
    create_revision_and_submit,
    diff_document,
    get_active_revision,
    get_pending_revision,
    merge_import_document,
    sparse_document,
)
from app.services.exceptions import PcsError

router = APIRouter(prefix="/projects", tags=["bedd"])

_READ_ROLES = ("DESIGNER", "PROCESS_CONTROLLER", "CHECKER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN")
# ⚠️ **审核角色不写数据源**（REVIEWER / APPROVER 不在列）⇒ ⇒
#   但**工艺角色要能写**（公用工程 / 排放限值那几组是工艺填的）。
_WRITE_ROLES = ("DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
_SUPPORTED_FORMATS = {"pdf", "docx", "xlsx"}


async def _get_project(
    db: AsyncSession, project_id: uuid.UUID, actor: _Actor
) -> Project:
    """取项目行（先守卫 ⇒ ⇒ 无权 ⇒ 404）。"""
    await check_project_access_or_404(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        actor_roles=list(actor.roles),
    )
    project = await db.get(Project, project_id)
    if project is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND",
            status=404,
            message=f"Project not found: {project_id}",
        )
    return project


def _iso(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def _status_value(value: Any) -> str:
    return str(getattr(value, "value", value))


def _summary(revision: BeddRevision) -> BeddRevisionSummary:
    return BeddRevisionSummary(
        revision_id=str(revision.revision_id),
        project_id=str(revision.project_id),
        version_no=revision.version_no,
        base_version_no=revision.base_version_no,
        sign_status=_status_value(revision.sign_status),
        source_type=revision.source_type,
        source_filename=revision.source_filename,
        source_format=revision.source_format,
        change_count=len(revision.change_summary_json or []),
        created_at=_iso(revision.created_at),
        applied_at=_iso(revision.applied_at),
        approval_step=revision.approval_step,
        approval_depth=revision.approval_depth or 1,
        approval_role=revision.approval_role,
    )


def _revision_response(revision: BeddRevision) -> BeddRevisionResponse:
    summary = _summary(revision)
    return BeddRevisionResponse(
        **summary.model_dump(),
        document=BeddDocument.model_validate(revision.document_json or {}),
        diff=[
            BeddChangeItem.model_validate(item)
            for item in (revision.change_summary_json or [])
        ],
        source_extract=revision.source_extract_json,
        record_hash=revision.record_hash or "",
    )


@router.get("/{project_id}/bedd", response_model=BeddResponse)
async def get_bedd(
    project_id: uuid.UUID,
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddResponse:
    """读项目的生效 BEDD 文档（没有 ⇒ 空文档，不是 404）。"""
    require_roles(actor, *_READ_ROLES)
    project = await _get_project(db, project_id, actor)
    try:
        document = BeddDocument.model_validate(project.bedd_json or {})
    except ValidationError:
        document = BeddDocument()
    active = await get_active_revision(db, project.project_id)
    pending = await get_pending_revision(db, project.project_id)
    return BeddResponse(
        project_id=str(project.project_id),
        document=document,
        updated_at=_iso(project.updated_at),
        active_version_no=active.version_no if active is not None else None,
        active_applied_at=_iso(active.applied_at) if active is not None else None,
        pending_revision=_summary(pending) if pending is not None else None,
    )


@router.put(
    "/{project_id}/bedd",
    response_model=BeddRevisionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="手工保存 BEDD ⇒ 创建新版本并送审",
)
async def put_bedd(
    project_id: uuid.UUID,
    payload: BeddDocument,
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddRevisionResponse:
    """手工保存不直接改写生效文档，而是创建新版本送审（待批准后生效）。"""
    require_roles(actor, *_WRITE_ROLES)
    project = await _get_project(db, project_id, actor)
    await require_formal_project_workspace(db, project_id=project.project_id)
    revision = await create_revision_and_submit(
        db,
        project,
        payload,
        BeddRevisionSource(source_type="MANUAL", source_filename="manual"),
        actor,
    )
    await db.commit()
    await db.refresh(revision)
    return _revision_response(revision)


@router.post(
    "/{project_id}/bedd/import/preview",
    response_model=BeddImportPreviewResponse,
    summary="解析 BEDD/BOD 文件并预览变化（不落库）",
)
async def preview_bedd_import(
    project_id: uuid.UUID,
    file: UploadFile = File(...),
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddImportPreviewResponse:
    """上传 .xlsx / .docx / .pdf ⇒ 返回合并后的建议文档与逐字段差异。"""
    require_roles(actor, *_WRITE_ROLES)
    project = await _get_project(db, project_id, actor)
    filename = file.filename or "upload"
    # 只读到上限 + 1 字节：超过即由 parse_bedd_file 拒绝，避免把超大文件全量读入内存
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await run_in_threadpool(parse_bedd_file, data, filename)
    active_sparse = sparse_document(project.bedd_json or {})
    proposed_sparse = merge_import_document(active_sparse, result.proposed_document)
    proposed_document = BeddDocument.model_validate(proposed_sparse)
    changes = diff_document(active_sparse, proposed_sparse)
    return BeddImportPreviewResponse(
        source_filename=filename,
        format=result.format,
        proposed_document=proposed_document,
        diff=[BeddChangeItem.model_validate(item) for item in changes],
        warnings=result.warnings,
        source_extract=result.source_extract,
    )


@router.post(
    "/{project_id}/bedd/revisions",
    response_model=BeddRevisionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="确认导入 ⇒ 创建新版本并送审",
)
async def create_bedd_revision(
    project_id: uuid.UUID,
    payload: BeddRevisionCreateRequest,
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddRevisionResponse:
    """按预览结果创建版本并送审；导入按「非空字段覆盖」再次合并当前生效文档。"""
    require_roles(actor, *_WRITE_ROLES)
    project = await _get_project(db, project_id, actor)
    await require_formal_project_workspace(db, project_id=project.project_id)
    if payload.source_format and payload.source_format.lower() not in _SUPPORTED_FORMATS:
        raise PcsError(
            code="BEDD_IMPORT_UNSUPPORTED_FORMAT",
            status=422,
            message="仅支持 .xlsx / .docx / .pdf 文件",
        )
    source = BeddRevisionSource(
        source_type=payload.source_type,
        source_filename=payload.source_filename,
        source_format=payload.source_format,
        source_extract=payload.source_extract,
        warnings=payload.warnings,
    )
    revision = await create_revision_and_submit(
        db, project, payload.document, source, actor
    )
    await db.commit()
    await db.refresh(revision)
    return _revision_response(revision)


@router.get(
    "/{project_id}/bedd/revisions",
    response_model=BeddRevisionListResponse,
    summary="BEDD 版本历史",
)
async def list_bedd_revisions(
    project_id: uuid.UUID,
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddRevisionListResponse:
    require_roles(actor, *_READ_ROLES)
    project = await _get_project(db, project_id, actor)
    rows = (
        await db.execute(
            select(BeddRevision)
            .where(BeddRevision.project_id == project.project_id)
            .order_by(BeddRevision.version_no.desc())
        )
    ).scalars().all()
    items = [_summary(row) for row in rows]
    return BeddRevisionListResponse(
        project_id=str(project.project_id), total=len(items), items=items
    )


@router.get(
    "/{project_id}/bedd/revisions/{revision_id}",
    response_model=BeddRevisionResponse,
    summary="BEDD 版本详情",
)
async def get_bedd_revision(
    project_id: uuid.UUID,
    revision_id: uuid.UUID,
    actor: _Actor = Depends(current_actor),
    db: AsyncSession = Depends(get_db),
) -> BeddRevisionResponse:
    require_roles(actor, *_READ_ROLES)
    project = await _get_project(db, project_id, actor)
    revision = (
        await db.execute(
            select(BeddRevision).where(
                BeddRevision.revision_id == revision_id,
                BeddRevision.project_id == project.project_id,
            )
        )
    ).scalar_one_or_none()
    if revision is None:
        raise PcsError(
            code="BEDD_REVISION_NOT_FOUND",
            status=404,
            message=f"BEDD 版本 {revision_id} 不存在",
        )
    return _revision_response(revision)
