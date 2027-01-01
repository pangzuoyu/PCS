"""设备编号模板 API（公司级 + 项目级 + 校验）。

- 公司级模板 CRUD + 5 态流：``/equipment-code-templates``
- 项目级配置 CRUD + fork + 5 态流：
  ``/projects/{project_id}/equipment-code-configs``
- 校验：``/equipment-codes/validate``
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.schemas.equipment_code import (
    EquipmentCodeFormatDefinition,
    EquipmentCodeImportResponse,
    EquipmentCodeTemplateImportResponse,
)
from app.services.equipment_code_import import (
    build_equipment_numbering_template,
    import_equipment_code_config,
    import_equipment_code_template,
)
from app.services.equipment_code_template_service import (
    EquipmentCodeTemplateService,
)
from app.services.equipment_code_validator import EquipmentCodeValidator
from app.services.pipe_import import MAX_IMPORT_BYTES

router = APIRouter(tags=["equipment-codes"])


class EquipmentCodeCreateTemplateRequest(BaseModel):
    template_name: str
    description: str | None = None
    format_definition_json: EquipmentCodeFormatDefinition
    version: str | None = "1"


class EquipmentCodeUpdateTemplateRequest(BaseModel):
    description: str | None = None
    format_definition_json: EquipmentCodeFormatDefinition | None = None
    version: str | None = None


class EquipmentCodeForkProjectConfigRequest(BaseModel):
    template_id: UUID
    config_name: str


class EquipmentCodeCreateProjectConfigRequest(BaseModel):
    config_name: str
    format_definition_json: EquipmentCodeFormatDefinition


class EquipmentCodeUpdateProjectConfigRequest(BaseModel):
    format_definition_json: EquipmentCodeFormatDefinition


class EquipmentCodeValidateRequest(BaseModel):
    project_id: UUID
    code: str


class EquipmentCodeValidateResponse(BaseModel):
    valid: bool
    errors: list[str] = []
    segments: dict[str, str] = {}


# ---------- 公司级模板 ----------


@router.get("/equipment-code-templates")
async def list_templates(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.list_company(db)


@router.post(
    "/equipment-code-templates/import",
    response_model=EquipmentCodeTemplateImportResponse,
    status_code=201,
)
async def import_company_template(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    template_name: str | None = Form(None),
):
    """导入设备编号规格（.doc/.docx/.xlsx/.xls/.txt）为公司级 DRAFT 模板。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await import_equipment_code_template(
        db,
        data=data,
        filename=file.filename or "equipment-numbering.doc",
        template_name=template_name,
        actor=user,
    )
    return EquipmentCodeTemplateImportResponse.model_validate(result)


@router.get("/equipment-code-templates/import-template")
async def download_company_template(
    user: Annotated[_Actor, Depends(current_actor)],
):
    """下载设备编号标准导入模板（xlsx）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return Response(
        content=build_equipment_numbering_template(),
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                'attachment; filename="equipment-numbering-template.xlsx"'
            ),
        },
    )


@router.post("/equipment-code-templates", status_code=201)
async def create_template(
    payload: EquipmentCodeCreateTemplateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.create_company(
        db, data=payload.model_dump(), actor=user,
    )


@router.get("/equipment-code-templates/{template_id}")
async def get_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.get(db, template_id)


@router.put("/equipment-code-templates/{template_id}")
async def update_template(
    template_id: UUID,
    payload: EquipmentCodeUpdateTemplateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.update_company(
        db,
        template_id,
        data=payload.model_dump(exclude_none=True),
        actor=user,
    )


@router.delete("/equipment-code-templates/{template_id}", status_code=204)
async def delete_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await EquipmentCodeTemplateService.delete_company(
        db, template_id, actor=user,
    )


@router.post("/equipment-code-templates/{template_id}/submit")
async def submit_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.submit(
        db, template_id, actor=user,
    )


@router.post("/equipment-code-templates/{template_id}/approve")
async def approve_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.approve(
        db, template_id, actor=user,
    )


@router.post("/equipment-code-templates/{template_id}/publish")
async def publish_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "APPROVER", "SYSTEM_ADMIN")
    return await EquipmentCodeTemplateService.publish(
        db, template_id, actor=user,
    )


@router.post("/equipment-code-templates/{template_id}/obsolete")
async def obsolete_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(
        user, "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN",
    )
    return await EquipmentCodeTemplateService.obsolete(
        db, template_id, actor=user,
    )


# ---------- 项目级配置 ----------


@router.post(
    "/projects/{project_id}/equipment-code-configs/import",
    response_model=EquipmentCodeImportResponse,
)
async def import_project_config(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    config_name: str | None = Form(None),
):
    """导入设备编号规格（.doc/.docx/.xlsx/.xls/.txt）为项目草稿配置。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await import_equipment_code_config(
        db,
        project_id=project_id,
        data=data,
        filename=file.filename or "equipment-numbering.doc",
        config_name=config_name,
        actor=user,
    )
    return EquipmentCodeImportResponse.model_validate(result)


@router.get("/projects/{project_id}/equipment-code-configs/import-template")
async def download_project_template(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """下载设备编号标准导入模板（xlsx）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return Response(
        content=build_equipment_numbering_template(),
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                'attachment; filename="equipment-numbering-template.xlsx"'
            ),
        },
    )


@router.get("/projects/{project_id}/equipment-code-configs")
async def list_project_configs(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.list_project(
        db, project_id=project_id,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/fork", status_code=201,
)
async def fork_project_config(
    project_id: UUID,
    payload: EquipmentCodeForkProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.fork_to_project(
        db,
        project_id=project_id,
        template_id=payload.template_id,
        config_name=payload.config_name,
        actor=user,
    )


@router.post("/projects/{project_id}/equipment-code-configs", status_code=201)
async def create_project_config(
    project_id: UUID,
    payload: EquipmentCodeCreateProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.create_project_config(
        db,
        project_id=project_id,
        config_name=payload.config_name,
        format_definition_json=payload.format_definition_json.model_dump(),
        actor=user,
    )


@router.put("/projects/{project_id}/equipment-code-configs/{config_id}")
async def update_project_config(
    project_id: UUID,
    config_id: UUID,
    payload: EquipmentCodeUpdateProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.update_project_config(
        db,
        config_id=config_id,
        format_definition_json=payload.format_definition_json.model_dump(),
        actor=user,
    )


@router.delete(
    "/projects/{project_id}/equipment-code-configs/{config_id}",
    status_code=204,
)
async def delete_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    await EquipmentCodeTemplateService.delete_project_config(
        db, config_id=config_id, actor=user,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/{config_id}/submit",
)
async def submit_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.submit_project(
        db, config_id=config_id, actor=user,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/{config_id}/approve",
)
async def approve_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.approve_project(
        db, config_id=config_id, actor=user,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/{config_id}/reject",
)
async def reject_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.reject_project(
        db, config_id=config_id, actor=user,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/{config_id}/publish",
)
async def publish_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.publish_project(
        db, config_id=config_id, actor=user,
    )


@router.post(
    "/projects/{project_id}/equipment-code-configs/{config_id}/obsolete",
)
async def obsolete_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    require_roles(
        user, "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN",
    )
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await EquipmentCodeTemplateService.obsolete_project(
        db, config_id=config_id, actor=user,
    )


# ---------- 校验 ----------


@router.post("/equipment-codes/validate", response_model=EquipmentCodeValidateResponse)
async def validate_equipment_code(
    payload: EquipmentCodeValidateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EquipmentCodeValidateResponse:
    """按项目有效模板校验设备编号（不落库）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=payload.project_id,
        actor_roles=list(user.roles),
    )
    fmt = await EquipmentCodeTemplateService.get_effective_format(
        db, payload.project_id,
    )
    outcome = EquipmentCodeValidator.validate_code(fmt, payload.code)
    return {
        "valid": outcome.valid,
        "errors": outcome.errors,
        "segments": outcome.segments,
    }
