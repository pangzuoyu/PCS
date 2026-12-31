"""管道代码 API（FMT-4 / SUP-002 §11.5/§12）。

端点布局：
- 公司级模板 CRUD + 5 态流：``/pipe-code-templates``
- 项目级配置 CRUD + fork + 5 态流：``/projects/{project_id}/pipe-code-configs``
- 生成/验证：``/pipe-codes/generate`` ``/pipe-codes/validate``
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, JsonValue
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.schemas.pipe_import import (
    PipeCodeImportResponse,
    PipeCodeTemplateImportResponse,
)
from app.services.pipe_code_generator import PipeCodeGenerator
from app.services.pipe_import import (
    MAX_IMPORT_BYTES,
    build_line_numbering_template,
    import_pipe_code_config,
    import_pipe_code_template,
)
from app.services.pipe_code_template_service import PipeCodeTemplateService

router = APIRouter(tags=["pipe-codes"])


# ---------- 请求/响应模型 ----------


class CreateTemplateRequest(BaseModel):
    """创建公司级管道代码模板请求体（POST /pipe-code-templates）。

    业务：template_name 全局唯一；format_definition_json 描述代码段结构
    （PREFIX/SEQ/SUFFIX 等片段定义）；version 默认 "1"。
    """

    template_name: str
    description: str | None = None
    format_definition_json: dict[str, JsonValue]
    version: str | None = "1"


class UpdateTemplateRequest(BaseModel):
    """更新公司级模板请求体（PATCH /pipe-code-templates/{id}）。

    业务：description + format_definition_json + version 三段均可选；
    版本变更触发 PipeCodeTemplateService 新版本号写入。
    """

    description: str | None = None
    format_definition_json: dict[str, JsonValue] | None = None
    version: str | None = None


class ForkProjectConfigRequest(BaseModel):
    """Fork 公司级模板到项目级配置请求体（POST /project-pipe-code-configs/fork）。

    业务：template_id 引用公司级 pipe_code_templates；config_name 项目内唯一；
    服务层从公司级拷贝 format_definition_json 到项目级 snapshot_json。
    """

    template_id: UUID
    config_name: str


class CreateProjectConfigRequest(BaseModel):
    """创建项目级管道代码配置请求体（POST /project-pipe-code-configs，纯自定义）。

    业务：config_name 项目内唯一；format_definition_json 项目自定义结构
    （无公司级源模板）；与 fork 路径互补。
    """

    config_name: str
    format_definition_json: dict[str, JsonValue]


class UpdateProjectConfigRequest(BaseModel):
    """更新项目级管道代码配置请求体（PUT /project-pipe-code-configs/{id}）。

    业务：仅 format_definition_json 可改；config_name 不允许改（防外键断链）。
    """

    format_definition_json: dict[str, JsonValue]


class GenerateRequest(BaseModel):
    """管道代码生成请求体（POST /project-pipe-code-configs/{id}/generate）。

    业务：project_id 限定项目；input_segments 用户输入字段值（与模板
    format_definition_json 字段对应）；返回生成的完整管道代码字符串。
    """

    project_id: UUID
    input_segments: dict[str, str] = {}


class ValidateRequest(BaseModel):
    """管道代码验证请求体（POST /project-pipe-code-configs/{id}/validate）。

    业务：project_id + code（待校验的完整管道代码）；返回 SYM-V01~V05
    等 5 类规则校验结果（含 severity + message + position）。
    """

    project_id: UUID
    code: str


class GenerateResponse(BaseModel):
    """管道代码生成响应（POST /pipe-codes/generate）。

    只回生成的完整管道代码字符串；取号已落库（ProjectPipeCodeSequence 自增）。
    """

    code: str


class ValidateResponse(BaseModel):
    """管道代码校验响应（POST /pipe-codes/validate）。

    对应 `PipeCodeGenerator.ValidationOutcome`：valid + errors[] + 已解析的
    segments 映射（段名→值）。前端用于实时校验，不入库。
    """

    valid: bool
    errors: list[str] = []
    segments: dict[str, str] = {}


# ---------- 公司级模板 ----------


@router.get("/pipe-code-templates")
async def list_templates(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """GET 列出公司级管号模板（FMT-4）。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.list_company → 公司级 PipeCodeTemplate 行
       （按 status 5 态过滤由 service 层处理）
    3. 不分页（公司级管号模板 O(10~50)）

    与 /projects/{project_id}/pipe-code-configs（list_project_configs）区别：
    本端点列公司级模板；项目级端点列 ProjectPipeCodeConfig。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.list_company(db)


@router.post(
    "/pipe-code-templates/import",
    response_model=PipeCodeTemplateImportResponse,
    status_code=201,
)
async def import_company_template(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    template_name: str | None = Form(None),
):
    """导入管道编号规格（.doc/.docx/.xlsx/.xls/.txt）为公司级 DRAFT 模板。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await import_pipe_code_template(
        db,
        data=data,
        filename=file.filename or "line-numbering.doc",
        template_name=template_name,
        actor=user,
    )
    return PipeCodeTemplateImportResponse.model_validate(result)


@router.get("/pipe-code-templates/import-template")
async def download_company_line_numbering_template(
    user: Annotated[_Actor, Depends(current_actor)],
):
    """下载公司级管道编号规格标准导入模板（xlsx）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return Response(
        content=build_line_numbering_template(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="line-numbering-template.xlsx"',
        },
    )


@router.post("/pipe-code-templates", status_code=201)
async def create_template(
    payload: CreateTemplateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 创建公司管号模板（201 Created，DRAFT 起始态）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.create_company：
       - 查重 (template_name) 命中 → PIPE_CODE_TEMPLATE_DUP 409
       - 挂载 ConfigAsset（V1.4 §0.5 INT-OPEN-01：template_id → asset_id）
       - 创建 PipeCodeTemplate（status='DRAFT'）
    3. service 提交（已 commit），返回新行

    与 /projects/{project_id}/pipe-code-configs（create_project_config）区别：
    本端点创建公司级模板，可被 fork_to_project 复制到项目作用域；
    create_project_config 直接创建项目级配置，无 ConfigAsset 挂载。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.create_company(
        db, data=payload.model_dump(), actor=user,
    )


@router.get("/pipe-code-templates/{template_id}")
async def get_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """GET 单条公司管号模板。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.get → 按 template_id 取公司级行
    3. 不存在 → PIPE_CODE_TEMPLATE_NOT_FOUND 404

    与 /projects/{project_id}/pipe-code-configs/{config_id}（get_project_config）区别：
    本端点查公司级模板；get_project_config 查项目级配置。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.get(db, template_id)


@router.put("/pipe-code-templates/{template_id}")
async def update_template(
    template_id: UUID,
    payload: UpdateTemplateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """PUT 替换公司管号模板字段（增量覆盖）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. payload.model_dump(exclude_none=True) 排除 None 字段，仅提交显式给出项
    3. 转发 PipeCodeTemplateService.update_company（按字段名增量 setattr；
       禁改 status，status 由 ConfigStateMachine 5 态机管控）
    4. service 提交（已 commit），返回更新行

    与 update_project_config 区别：本端点改公司模板无 DRAFT/PENDING 锁定
    （靠 ConfigStateMachine PUBLISH 防御）；项目级走 _project_transition 轻量状态机。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.update_company(
        db, template_id, data=payload.model_dump(exclude_none=True), actor=user,
    )


@router.delete("/pipe-code-templates/{template_id}", status_code=204)
async def delete_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """DELETE 公司管号模板（204 No Content，硬删除）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.delete_company
    3. service 做引用检查：ProjectPipeCodeConfig.source_template_id 仍引用
       → PIPE_CODE_TEMPLATE_IN_USE 409
    4. 同时级联 ConfigAsset（asset_id 同步删）+ Audit
    5. 204 No Content（FastAPI status_code 控制响应体为空）

    与 obsolete_template 区别：obsolete 是软作废（status→OBSOLETE，历史可查）；
    delete 是物理删除（行消失，需先无引用）。推公司模板场景首选 obsolete。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await PipeCodeTemplateService.delete_company(db, template_id, actor=user)


@router.post("/pipe-code-templates/{template_id}/submit")
async def submit_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司管号模板 submit（DRAFT → PENDING + Audit）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.submit → ConfigStateMachine.transition('SUBMIT')
    3. 状态校验：仅 DRAFT 才能 SUBMIT，其他 → PIPE_CODE_TEMPLATE_BAD_TRANSITION 409
    4. 写 Audit（PIPE_CODE_TEMPLATE_SUBMITTED，detail 含 from→to + template_id）

    与 submit_project_config 区别：本端点改 PipeCodeTemplateStatus 走 ConfigStateMachine；
    项目级走 ProjectPipeCodeConfigStatus 轻量状态机。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.submit(db, template_id, actor=user)


@router.post("/pipe-code-templates/{template_id}/approve")
async def approve_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司管号模板 approve（PENDING → APPROVED + Audit）。

    步骤：
    1. ACL：REVIEWER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.approve → ConfigStateMachine.transition('APPROVE')
    3. 状态校验：仅 PENDING 才能 APPROVE，其他 → PIPE_CODE_TEMPLATE_BAD_TRANSITION 409
    4. 写 Audit（PIPE_CODE_TEMPLATE_APPROVED，detail 含 from→to + template_id + reviewer）

    与 publish 区别：approve 仅审核通过；publish 入 PUBLISHED 终态，供 fork_to_project 选用。
    """
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.approve(db, template_id, actor=user)


@router.post("/pipe-code-templates/{template_id}/publish")
async def publish_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司管号模板 publish（APPROVED → PUBLISHED + Audit）。

    步骤：
    1. ACL：APPROVER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.publish → ConfigStateMachine.transition('PUBLISH')
    3. 状态校验：仅 APPROVED 才能 PUBLISH，其他 → PIPE_CODE_TEMPLATE_BAD_TRANSITION 409
    4. 写 Audit（PIPE_CODE_TEMPLATE_PUBLISHED，detail 含 from→to + template_id）
    5. publish 触发 CIAEngine.propagate_from_source 级联：
       所有 fork 自此模板的 ProjectPipeCodeConfig
       （source_template_id==template_id 且 status==PUBLISHED）→ 自动转 OBSOLETE
       （一致性维护）

    终态：PUBLISHED 后可被 fork_to_project 复制到项目作用域。
    """
    require_roles(user, "APPROVER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.publish(db, template_id, actor=user)


@router.post("/pipe-code-templates/{template_id}/obsolete")
async def obsolete_template(
    template_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司管号模板 obsolete（任意 → OBSOLETE + Audit，终止态）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / REVIEWER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.obsolete → ConfigStateMachine.transition('OBSOLETE')
    3. 状态校验：DRAFT/PENDING/APPROVED/PUBLISHED 均能转 OBSOLETE；
       已经是 OBSOLETE → PIPE_CODE_TEMPLATE_BAD_TRANSITION 409
    4. 写 Audit（PIPE_CODE_TEMPLATE_OBSOLETED，detail 含 from→to + template_id + reason）

    OBSOLETE 后 fork_to_project 不再选作源；存量 ProjectPipeCodeConfig
    （source_template_id 引用）继续生效，不级联作废。
    与 publish 反向：publish 级联 → OBSOLETE；obsolete 不级联。
    """
    require_roles(user, "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN")
    return await PipeCodeTemplateService.obsolete(db, template_id, actor=user)


# ---------- 项目级配置 ----------


@router.post(
    "/projects/{project_id}/pipe-code-configs/import",
    response_model=PipeCodeImportResponse,
)
async def import_project_config(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    config_name: str | None = Form(None),
):
    """导入管道编号规格（.doc/.docx/.xlsx/.xls/.txt）为项目草稿配置。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await import_pipe_code_config(
        db, project_id=project_id, data=data,
        filename=file.filename or "line-numbering.doc",
        config_name=config_name, actor=user,
    )
    return PipeCodeImportResponse.model_validate(result)


@router.get("/projects/{project_id}/pipe-code-configs/import-template")
async def download_line_numbering_template(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """下载管道编号规格标准导入模板（xlsx）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return Response(
        content=build_line_numbering_template(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="line-numbering-template.xlsx"',
        },
    )


@router.get("/projects/{project_id}/pipe-code-configs")
async def list_project_configs(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """GET 列出项目级管号配置。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.list_project → 按 project_id 取
       ProjectPipeCodeConfig 行（按 status 5 态过滤由 service 层处理）
    3. 不分页（项目级 O(10~50)）

    与 /pipe-code-templates（list_templates）区别：本端点列项目级配置
    （含 fork 自公司模板的 source_template_id + snapshot_json 派生）；
    list_templates 列公司级模板。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.list_project(db, project_id=project_id)


@router.post(
    "/projects/{project_id}/pipe-code-configs/fork", status_code=201,
)
async def fork_project_config(
    project_id: UUID,
    payload: ForkProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST fork 公司模板到项目（201 Created）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN（项目级模板 fork 工艺侧权限）
    2. 调 PipeCodeTemplateService.fork_to_project：取公司模板 →
       查重 (project_id, config_name) 命中 → PROJECT_PIPE_CODE_CONFIG_DUP 409
    3. 新增 ProjectPipeCodeConfig（DRAFT，source_template_id 表 fork 来源，
       snapshot_json 与 format_definition_json 都拷贝模板内容）
    4. service 提交（已 commit），返回新行

    与 create_project_config 区别：本端点基于现有公司模板 fork，源可追溯；
    create_project_config 项目自创，无 source_template_id 与 snapshot。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.fork_to_project(
        db,
        project_id=project_id,
        template_id=payload.template_id,
        config_name=payload.config_name,
        actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs", status_code=201)
async def create_project_config(
    project_id: UUID,
    payload: CreateProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目内自建管号配置（201 Created）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 调 PipeCodeTemplateService.create_project_config：
       查重 (project_id, config_name) 命中 → PROJECT_PIPE_CODE_CONFIG_DUP 409
    3. 新增 ProjectPipeCodeConfig（DRAFT，source_template_id=None 表项目自创，
       snapshot_json=None 表非 fork 来的快照）
    4. format_definition_json 由调用方直接传入（不拷贝模板）
    5. service 提交（已 commit），返回新行

    与 fork_project_config 区别：本端点 source_template_id=None，无 snapshot，
    后续不会被 CIAEngine.propagate_from_source 同步；纯项目本地管号定义。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.create_project_config(
        db,
        project_id=project_id,
        config_name=payload.config_name,
        format_definition_json=payload.format_definition_json,
        actor=user,
    )


@router.put("/projects/{project_id}/pipe-code-configs/{config_id}")
async def update_project_config(
    project_id: UUID,
    config_id: UUID,
    payload: UpdateProjectConfigRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """PUT 替换项目内管号配置 format_definition_json。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 调 PipeCodeTemplateService.update_project_config：
       - 查行（不存在 → PROJECT_PIPE_CODE_CONFIG_NOT_FOUND 404）
       - 状态校验：仅 DRAFT/PENDING 允许编辑
       - 其他（APPROVED/PUBLISHED/OBSOLETE）→
         PROJECT_PIPE_CODE_CONFIG_LOCKED（409）
       - 整段替换 format_definition_json（非合并）
    3. status 由 submit_project/approve_project/reject_project/
       publish_project/obsolete_project 五态机管控，本端点不动 status
    4. service 提交（已 commit），返回更新行

    与 update_company（公司模板）区别：项目级有锁定检查 + 走 _project_transition
    轻量状态机；公司级直接落库、无锁定（靠 ConfigStateMachine PUBLISH 防御）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.update_project_config(
        db,
        config_id=config_id,
        format_definition_json=payload.format_definition_json,
        actor=user,
    )


@router.delete(
    "/projects/{project_id}/pipe-code-configs/{config_id}", status_code=204,
)
async def delete_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """DELETE 项目内管号配置（204 No Content，硬删除）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发到 PipeCodeTemplateService.delete_project_config
    3. service 层做引用检查：若 ProjectPipeCodeSequence（已生成管号序列）
       仍引用此 config_id → PROJECT_PIPE_CODE_CONFIG_IN_USE 409
    4. service 提交（已 commit），204 No Content（FastAPI status_code 控制响应体为空）

    与 obsolete_project_config 区别：obsolete 是软作废（status→OBSOLETE，
    历史记录可查）；delete 是物理删除（行消失，需先无引用）。
    推项目级管号配置场景首选 obsolete；delete 仅用于误建清理。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    await PipeCodeTemplateService.delete_project_config(
        db, config_id=config_id, actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs/{config_id}/submit")
async def submit_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目管号配置 submit（DRAFT → PENDING + Audit）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.submit_project → _project_transition('SUBMIT')
    3. 状态校验：DRAFT 才能 SUBMIT，其他 → PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION 409
    4. 写 Audit（CONFIG_ASSET_SUBMITTED，detail 含 from→to + project_id）

    五态机端点组：submit / approve / reject / publish / obsolete；
    区别：公司模板走 ConfigStateMachine；项目级走 _project_transition 轻量状态机。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.submit_project(
        db, config_id=config_id, actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs/{config_id}/approve")
async def approve_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目管号配置 approve（PENDING → APPROVED + Audit）。

    步骤：
    1. ACL：REVIEWER / SYSTEM_ADMIN（区别 submit：工艺 vs 审核）
    2. 转发 PipeCodeTemplateService.approve_project → _project_transition('APPROVE')
    3. 状态校验：仅 PENDING 才能 APPROVE，其他 →
       PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION 409
    4. 写 Audit（CONFIG_ASSET_APPROVED，detail 含 from→to + project_id）

    与 reject_project_config 区别：approve 入 APPROVED；reject 回退到 DRAFT
    并保留 review context 用于后续重提。
    """
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.approve_project(
        db, config_id=config_id, actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs/{config_id}/reject")
async def reject_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目管号配置 reject（PENDING → DRAFT + Audit + review context）。

    步骤：
    1. ACL：REVIEWER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.reject_project → _project_transition('REJECT')
    3. 状态校验：仅 PENDING 才能 REJECT，其他 →
       PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION 409
    4. 写 Audit（CONFIG_ASSET_REJECTED，detail 含 from→to + project_id + review_note）
    5. 回退到 DRAFT（而非 OBSOLETE），工艺方可重提

    与 approve_project_config 区别：approve 入 APPROVED（成功流转）；
    reject 回 DRAFT（带 review context 备注），区别于 obsolete（强制作废）。
    """
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.reject_project(
        db, config_id=config_id, actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs/{config_id}/publish")
async def publish_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目管号配置 publish（APPROVED → PUBLISHED + Audit）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.publish_project → _project_transition('PUBLISH')
    3. 状态校验：仅 APPROVED 才能 PUBLISH，其他 →
       PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION 409
    4. 写 Audit（CONFIG_ASSET_PUBLISHED，detail 含 from→to + project_id）

    与 approve_project_config 区别：approve 入 APPROVED（审核通过）；
    publish 入 PUBLISHED（生效供 PipeCodeGenerator.generate 选用）。

    项目级 publish 不像公司模板那样需要 APPROVER 角色（PROJECT_PIPE_CODE_CONFIG
    走轻量 _project_transition），PROCESS_CONTROLLER 即可触发。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.publish_project(
        db, config_id=config_id, actor=user,
    )


@router.post("/projects/{project_id}/pipe-code-configs/{config_id}/obsolete")
async def obsolete_project_config(
    project_id: UUID,
    config_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目管号配置 obsolete（任何态 → OBSOLETE + Audit，终止态）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / REVIEWER / SYSTEM_ADMIN
    2. 转发 PipeCodeTemplateService.obsolete_project → _project_transition('OBSOLETE')
    3. 状态校验：DRAFT/PENDING/APPROVED/PUBLISHED 均能转 OBSOLETE；
       已经是 OBSOLETE → PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION 409
    4. 写 Audit（CONFIG_ASSET_OBSOLETED，detail 含 from→to + project_id + reason）

    与 reject_project_config 区别：reject 仅 PENDING→DRAFT（回退）；
    obsolete 任何态都能转 OBSOLETE（终止态，强制作废）。

    与 publish_project_config 区别：publish 是 APPROVED→PUBLISHED（正向生效）；
    obsolete 是任意→OBSOLETE（强制作废）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await PipeCodeTemplateService.obsolete_project(
        db, config_id=config_id, actor=user,
    )


# ---------- 生成/验证 ----------


@router.post("/pipe-codes/generate", response_model=GenerateResponse)
async def generate_pipe_code(
    payload: GenerateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> GenerateResponse:
    """POST /pipe-codes/generate：按项目模板生成下一个管号。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 调 PipeCodeGenerator.generate：按 payload.project_id 取有效模板，
       解析 input_segments → 走 format_definition_json 合并 + 占位符替换
       → 取 ProjectPipeCodeSequence 自增 1 → 落库
    3. 返回 {"code": code_str}（仅最新生成的字符串）

    与 /pipe-codes/validate 区别：generate 走完整流程 + 落库 + 取号；
    validate 仅 dry-run，不入 DB。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=payload.project_id,
        actor_roles=actor_roles_list,
    )
    code = await PipeCodeGenerator.generate(
        db, payload.project_id, payload.input_segments,
    )
    return {"code": code}


@router.post("/pipe-codes/validate", response_model=ValidateResponse)
async def validate_pipe_code(
    payload: ValidateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ValidateResponse:
    """POST /pipe-codes/validate：管号格式校验（不落库，仅 dry-run）。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 调 PipeCodeGenerator.validate 解析 payload.code（按项目内有效模板）
       → 返回 Outcome{valid, errors, segments}
    3. 异常转 500（保留原 try/except 契约：内部异常统一 500，避免泄漏）
    4. 返回 {valid, errors[], segments[]} — 前端用于实时校验，不入库

    无副作用：不写 Audit、不改 DB（与 /pipe-codes/generate 区别在于
    generate-fn 走完整流程落库 + 取号）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫 (SYSTEM_ADMIN bypass)
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=payload.project_id,
        actor_roles=actor_roles_list,
    )
    try:
        outcome = await PipeCodeGenerator.validate(
            db, payload.project_id, payload.code,
        )
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e
    return {
        "valid": outcome.valid,
        "errors": outcome.errors,
        "segments": outcome.segments,
    }
