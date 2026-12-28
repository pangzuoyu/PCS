"""物流符号表端点（SYM-3 / SUP-002 §8）。"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Response, UploadFile
from pydantic import BaseModel, JsonValue
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.schemas.pipe_import import MediumCodeImportResponse
from app.services.pipe_import import (
    MAX_IMPORT_BYTES,
    build_medium_code_template,
    import_medium_codes,
    preview_medium_codes,
)
from app.services.stream_symbol_service import StreamSymbolService

router = APIRouter(tags=["stream-symbols"])


class CreateSymbolRequest(BaseModel):
    """创建公司级流股符号请求体（POST /stream-symbols）。

    业务：symbol 全局唯一（如 物料流/能量流/控制信号）；name 中文名；
    category 分类（可选）；version 默认 "1"（DRAFT 起始）。
    """

    symbol: str
    name: str
    category: str | None = None
    version: str | None = "1"


class UpdateSymbolRequest(BaseModel):
    """更新公司级流股符号请求体（PUT /stream-symbols/{id}）。

    业务：name + category 增量更新；symbol 与 version 不允许改（防外键断链）。
    """

    name: str | None = None
    category: str | None = None


class ProjectSymbolRequest(BaseModel):
    """项目级新增流股符号请求体（POST /projects/{id}/stream-symbols）。

    业务：symbol 项目内唯一（与公司级同字面冲突 OK，靠 source_symbol_id 区分）；
    name + category 可选；项目符号无状态机（DRAFT 直接生效）。
    """

    symbol: str
    name: str
    category: str | None = None


class ProjectSymbolUpdateRequest(BaseModel):
    """项目级流股符号更新请求体（PUT /projects/{id}/stream-symbols/{id}）。

    业务：override 字段重写 + name/category/is_active 增量更新；
    payload.model_dump(exclude_none=True) 排除 None 避免无意清空。
    """

    override: dict[str, JsonValue] = {}
    name: str | None = None
    category: str | None = None
    is_active: bool | None = None


class ForkProjectSymbolRequest(BaseModel):
    """Fork 公司级符号到项目请求体（POST /projects/{id}/stream-symbols/fork）。

    业务：symbol_id 可空（None → 复制全部公司级 PUBLISHED 符号）；
    指定时只 fork 单个；目标 ProjectStreamSymbol.source_symbol_id 保留。
    """

    symbol_id: UUID | None = None


# ---------- 公司级 ----------
@router.get("/stream-symbols")
async def list_company_symbols(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """GET 列出公司级流股符号（SYM-3 / SUP-002 §8）。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.list_company → 公司级 StreamSymbol 行
       （按 status 5 态过滤由 service 层处理）
    3. 不分页（公司级 O(10~100)）

    与 /projects/{project_id}/stream-symbols（list_project_symbols）区别：
    本端点仅列公司级；项目级端点可含公司级（include_company=True）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await StreamSymbolService.list_company(db)


@router.post("/stream-symbols", status_code=201)
async def create_company_symbol(
    payload: CreateSymbolRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 创建公司流股符号（201 Created，DRAFT 起始态）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.create_company：
       - 查重 (symbol) 命中 → STREAM_SYMBOL_DUP 409
       - 挂载 ConfigAsset（V1.4 §0.5：symbol_id → asset_id）
       - 创建 StreamSymbol（status='DRAFT'）
    3. service 提交（已 commit），返回新行

    与 add_project_symbol 区别：本端点创建公司级流股符号，
    可被 fork_project_symbols 复制到项目作用域。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await StreamSymbolService.create_company(
        db, data=payload.model_dump(), actor=user,
    )


@router.get("/stream-symbols/{symbol_id}")
async def get_company_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """GET 单条公司流股符号。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.get → 按 symbol_id 取公司级行
    3. 不存在 → STREAM_SYMBOL_NOT_FOUND 404

    与 /projects/{project_id}/stream-symbols/{project_symbol_id} 区别：
    本端点查公司级符号；项目级端点查 ProjectStreamSymbol 行。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await StreamSymbolService.get(db, symbol_id)


@router.put("/stream-symbols/{symbol_id}")
async def update_company_symbol(
    symbol_id: UUID,
    payload: UpdateSymbolRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """PUT 改公司流股符号（增量覆盖）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN（公司级工艺侧编辑权限）
    2. payload.model_dump(exclude_none=True) 排除 None 字段，仅提交显式给出项
    3. 转发到 StreamSymbolService.update_company（按字段名 setattr 增量覆盖）
    4. service 提交（已 commit），返回更新行

    与 /projects/{project_id}/stream-symbols/{id}（update_project_symbol）区别：
    本端点改公司级 StreamSymbol；项目级走 ProjectStreamSymbol 对应端点。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await StreamSymbolService.update_company(
        db, symbol_id, data=payload.model_dump(exclude_none=True), actor=user,
    )


@router.delete("/stream-symbols/{symbol_id}", status_code=204)
async def delete_company_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """DELETE 公司流股符号（204 No Content，硬删除）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.delete_company
    3. service 做引用检查：ProjectStreamSymbol.source_symbol_id 仍引用
       → STREAM_SYMBOL_IN_USE 409
    4. 同时级联 ConfigAsset（asset_id 同步删）+ Audit
    5. 204 No Content（FastAPI status_code 控制响应体为空）

    与 obsolete_symbol 区别：obsolete 是软作废（status→OBSOLETE，历史可查）；
    delete 是物理删除（行消失，需先无引用）。
    与 delete_project_symbol 区别：公司级做引用检查；项目级无引用检查
    （项目内派生数据不会被其他项目引用）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await StreamSymbolService.delete_company(db, symbol_id, actor=user)


@router.post("/stream-symbols/{symbol_id}/submit")
async def submit_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司流股符号 submit（DRAFT → PENDING + Audit）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.submit → ConfigStateMachine.transition('SUBMIT')
    3. 状态校验：仅 DRAFT 才能 SUBMIT，其他 → STREAM_SYMBOL_BAD_TRANSITION 409
    4. 写 Audit（STREAM_SYMBOL_SUBMITTED，detail 含 from→to + symbol_id）

    公司级流股符号走 ConfigStateMachine；项目级 ProjectStreamSymbol 无状态机
    （由 add_project_symbol / delete_project_symbol 直接操作）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await StreamSymbolService.submit(db, symbol_id, actor=user)


@router.post("/stream-symbols/{symbol_id}/approve")
async def approve_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司流股符号 approve（PENDING → APPROVED + Audit）。

    步骤：
    1. ACL：REVIEWER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.approve → ConfigStateMachine.transition('APPROVE')
    3. 状态校验：仅 PENDING 才能 APPROVE，其他 → STREAM_SYMBOL_BAD_TRANSITION 409
    4. 写 Audit（STREAM_SYMBOL_APPROVED，detail 含 from→to + symbol_id + reviewer）

    与 submit 区别：submit 是工艺方发起；approve 是审核方通过。
    """
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    return await StreamSymbolService.approve(db, symbol_id, actor=user)


@router.post("/stream-symbols/{symbol_id}/publish")
async def publish_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司流股符号 publish（APPROVED → PUBLISHED + Audit）。

    步骤：
    1. ACL：APPROVER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.publish → ConfigStateMachine.transition('PUBLISH')
    3. 状态校验：仅 APPROVED 才能 PUBLISH，其他 → STREAM_SYMBOL_BAD_TRANSITION 409
    4. 写 Audit（STREAM_SYMBOL_PUBLISHED，detail 含 from→to + symbol_id）

    终态：PUBLISHED 后可被 fork_to_project 复制到项目作用域。
    """
    require_roles(user, "APPROVER", "SYSTEM_ADMIN")
    return await StreamSymbolService.publish(db, symbol_id, actor=user)


@router.post("/stream-symbols/{symbol_id}/obsolete")
async def obsolete_symbol(
    symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 公司流股符号 obsolete（任意 → OBSOLETE + Audit，终止态）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / REVIEWER / SYSTEM_ADMIN
    2. 转发 StreamSymbolService.obsolete → ConfigStateMachine.transition('OBSOLETE')
    3. 状态校验：DRAFT/PENDING/APPROVED/PUBLISHED 均能转 OBSOLETE；
       已经是 OBSOLETE → STREAM_SYMBOL_BAD_TRANSITION 409
    4. 写 Audit（STREAM_SYMBOL_OBSOLETED，detail 含 from→to + symbol_id + reason）

    OBSOLETE 后下游 ProjectStreamSymbol.source_symbol_id 仍保留（不解引用），
    但 fork_to_project 不再选作源；项目级符号本身不受影响继续生效。
    """
    require_roles(user, "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN")
    return await StreamSymbolService.obsolete(db, symbol_id, actor=user)


# ---------- 项目级 ----------
@router.post("/projects/{project_id}/stream-symbols/fork", status_code=201)
async def fork_project_symbols(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: ForkProjectSymbolRequest | None = None,
):
    """symbol_id 缺省 → 复制全部公司级符号；指定时只 fork 一个。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    symbol_id = payload.symbol_id if payload else None
    return await StreamSymbolService.fork_to_project(
        db,
        project_id=project_id,
        symbol_id=symbol_id,
        actor=user,
    )


@router.post(
    "/projects/{project_id}/stream-symbols/import/preview",
    response_model=MediumCodeImportResponse,
)
async def preview_project_symbol_import(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
):
    """解析介质代码表并返回导入预览，不写入数据库。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await preview_medium_codes(
        db, project_id=project_id, data=data,
        filename=file.filename or "medium-codes.xlsx",
    )
    return MediumCodeImportResponse.model_validate(result)


@router.post(
    "/projects/{project_id}/stream-symbols/import",
    response_model=MediumCodeImportResponse,
)
async def import_project_symbols(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
):
    """将介质代码表保存为项目草稿（.xls/.xlsx），不直接提交审批。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    data = await file.read(MAX_IMPORT_BYTES + 1)
    result = await import_medium_codes(
        db, project_id=project_id, data=data,
        filename=file.filename or "medium-codes.xlsx", actor=user,
    )
    return MediumCodeImportResponse.model_validate(result)


@router.get("/projects/{project_id}/stream-symbols/import-template")
async def download_project_symbols_template(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """下载介质代码标准导入模板（xlsx）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return Response(
        content=build_medium_code_template(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="medium-code-template.xlsx"',
        },
    )


@router.get("/projects/{project_id}/stream-symbols")
async def list_project_symbols(
    project_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    include_company: bool = True,
):
    """GET 列出项目作用域流股符号（可含公司级一并）。

    步骤：
    1. ACL：DESIGNER / PROCESS_CONTROLLER / REVIEWER / SYSTEM_ADMIN
    2. 转发到 StreamSymbolService.list_project
    3. include_company=True（默认）：合并公司级 StreamSymbol（fork 的源头）
       + 项目级 ProjectStreamSymbol（项目内派生）；False 时仅项目级

    与 /stream-symbols（公司级 list_company_symbols）区别：本端点按项目
    隔离，含公司级需 include_company=True。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await StreamSymbolService.list_project(
        db, project_id=project_id, include_company=include_company,
    )


@router.post("/projects/{project_id}/stream-symbols", status_code=201)
async def add_project_symbol(
    project_id: UUID,
    payload: ProjectSymbolRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """POST 项目作用域新增流股符号（201 Created）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN（项目符号工艺侧编辑权限）
    2. 转发到 StreamSymbolService.add_project_symbol（service 层负责
       (project_id, symbol) 复合唯一查重 + PROJECT_STREAM_SYMBOL_DUP 409）
    3. service 写入由 service 层 db.commit() 负责（已含事务结束）

    返回新创建的 ProjectStreamSymbol（service 直接返回 ORM 行，FastAPI
    自动经 response_model 序列化）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await StreamSymbolService.add_project_symbol(
        db,
        project_id=project_id,
        symbol=payload.symbol,
        name=payload.name,
        category=payload.category,
        actor=user,
    )


@router.put("/projects/{project_id}/stream-symbols/{project_symbol_id}")
async def update_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    payload: ProjectSymbolUpdateRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """PUT 改项目作用域流股符号（增量覆盖）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN（项目符号工艺侧编辑权限）
    2. payload.model_dump(exclude_none=True) 排除 None 字段，仅提交显式给出的
       override / name / category / is_active，避免无意清空
    3. 转发到 StreamSymbolService.update_project_symbol（service 层
       按字段名增量覆盖，不动 source 字段）
    4. service 提交（已 commit），返回更新行

    注意：本端点不提供 status 流放接口，项目符号无状态机；如需作废走
    delete_project_symbol 或 add_project_symbol 重新创建。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    return await StreamSymbolService.update_project_symbol(
        db,
        project_symbol_id=project_symbol_id,
        data=payload.model_dump(exclude_none=True),
        actor=user,
    )


@router.delete("/projects/{project_id}/stream-symbols/{project_symbol_id}", status_code=204)
async def delete_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """DELETE 项目作用域流股符号（204 No Content）。

    步骤：
    1. ACL：PROCESS_CONTROLLER / SYSTEM_ADMIN
    2. 转发到 StreamSymbolService.delete_project_symbol
    3. service 层无引用检查（项目内派生数据无下游引用），直接删行 + commit
    4. 204 No Content（FastAPI status_code 控制响应体为空）

    与 delete_company_symbol 区别：项目级不做引用检查（项目内派生数据
    不会被其他项目引用）；公司级需检查 ProjectStreamSymbol.source_symbol_id
    反向引用（STREAM_SYMBOL_IN_USE 409）。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    # BLOCKER-3 P7-7+: project_id 守卫（SYSTEM_ADMIN bypass via actor_roles 双写兼容）
    actor_roles_list = list(user.roles)
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=actor_roles_list,
    )
    await StreamSymbolService.delete_project_symbol(
        db, project_symbol_id=project_symbol_id, actor=user,
    )


@router.post("/projects/{project_id}/stream-symbols/{project_symbol_id}/submit")
async def submit_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """提交项目介质代码校审（DRAFT → PENDING）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await StreamSymbolService.submit_project_symbol(
        db, project_symbol_id=project_symbol_id, project_id=project_id, actor=user,
    )


@router.post("/projects/{project_id}/stream-symbols/{project_symbol_id}/approve")
async def approve_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """审核通过项目介质代码（PENDING → APPROVED）。"""
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await StreamSymbolService.approve_project_symbol(
        db, project_symbol_id=project_symbol_id, project_id=project_id, actor=user,
        role=user.role,
    )


@router.post("/projects/{project_id}/stream-symbols/{project_symbol_id}/reject")
async def reject_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """退回项目介质代码（PENDING → DRAFT）。"""
    require_roles(user, "REVIEWER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await StreamSymbolService.reject_project_symbol(
        db, project_symbol_id=project_symbol_id, project_id=project_id, actor=user,
        role=user.role,
    )


@router.post("/projects/{project_id}/stream-symbols/{project_symbol_id}/publish")
async def publish_project_symbol(
    project_id: UUID,
    project_symbol_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """发布已批准的项目介质代码（APPROVED → PUBLISHED）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    return await StreamSymbolService.publish_project_symbol(
        db, project_symbol_id=project_symbol_id, project_id=project_id, actor=user,
    )
