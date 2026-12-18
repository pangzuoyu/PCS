"""签署矩阵管理端点（TODO-070 · P9A-DLV-011 T3）。

## 为什么现在才有这个面

`signature_matrices` 表**恒为 0 行**且全仓**没有任何地方创建矩阵**
（P9A-DLV-007 之前）⇒ 变更单（`deliverables.matrix_id` NOT NULL + FK）
**建不出来**。P9A-DLV-007 补了「惰性建**内置**模板」这一条最小路径，
但**项目自定义矩阵仍然建不了** ⇒ 交付物的签发路径同样受阻。

## 权限**分层**（用户 2026-10-26 裁决）

| 动作 | 谁能做 |
|---|---|
| 建/改矩阵**模板** | **SYSTEM_ADMIN**（模板是**全局表** ⇒ 一个项目能改它 ⇒
  别的项目在用的矩阵跟着变） |
| 绑定/解绑**项目** | 全局角色 ∈ {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN} **且**
  有该项目授权 **且** 项目内角色 = **项目负责人**（`PROJECT_LEAD`） |

绑定决定「本项目谁该签这一步」⇒ 与「签发」同级（`deliverables._ISSUE_ROLES` 同形）。

⚠️ **项目内角色这一层是例外**（用户 2026-10-26 裁决「只有项目负责人能绑」）：
全仓另有**两处**明确「项目内角色**不**用于鉴权，只看全局角色」
（`notification_recipients.py` / `todo_service.py`）—— 那说的是**「谁来签」**。
矩阵绑定是**治理**动作（改的是「谁该签」的**规则本身**）⇒ 按项目内角色判。

⚠️ 项目内角色词表（`user_projects.role_in_project` = DESIGNER/CHECKER/APPROVER/
REVIEWER/VIEWER）**无序**（平行职责，不是等级）⇒ **不**按它分级 ⇒ 用**白名单**
（`_BIND_PROJECT_ROLES`）而不是「≥ DESIGNER」。

## 读面不需要项目授权

矩阵模板是**全局配置**（不是项目数据）⇒ 读它只要登录 + 角色，
不需要项目授权 —— 否则「我要看看我项目用的矩阵长什么样」会被 404 挡住。
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import WORKFLOW_ERRORS
from app.api.v1._guard import (
    check_project_access_or_404,
    require_project_role,
)
from app.api.v1.config import _Actor, current_actor, require_roles
from app.db.session import get_db
from app.models.deliverable import SignatureMatrix
from app.schemas.signature_matrix import (
    IssuanceMatrixBindingOut,
    IssuanceMatrixBindingRequest,
    IssuanceMatrixBindingResponse,
    IssuanceMatrixUnbindResponse,
    MatrixBindingRequest,
    MatrixBindingResponse,
    MatrixStepResponse,
    MatrixUnbindResponse,
    ProjectMatrixBindingOut,
    SignatureMatrixListResponse,
    SignatureMatrixRequest,
    SignatureMatrixResponse,
    SignatureMatrixUpdateRequest,
)
from app.services.signature_matrix_service import SignatureMatrixService

router = APIRouter(tags=["signature-matrices"])

#: 读矩阵 = 能读交付物的角色（矩阵决定「谁该签」，看不到矩阵就没法解释流程）
_READ_ROLES = (
    "DESIGNER",
    "PROCESS_CONTROLLER",
    "REVIEWER",
    "APPROVER",
    "CHECKER",
    "SYSTEM_ADMIN",
)

#: 改矩阵**模板** = SYSTEM_ADMIN（全局表，见模块 docstring）
_ADMIN_ROLES = ("SYSTEM_ADMIN",)

#: 绑定/解绑项目 = 项目负责人侧（与 `_ISSUE_ROLES` 同形）
_BIND_ROLES = ("DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")

#: **项目内**角色白名单：谁能绑定/解绑本项目的签署矩阵。
#:
#: ⚠️ 用户 2026-10-26 裁决：「**只有项目负责人能绑**」⇒ 白名单 = 项目负责人。
#:
#: ⚠️ `role_in_project` 词表是**平行职责不是等级** ⇒ 这里列**允许的角色**，
#: **不**声称「≥ DESIGNER」。
#:
#: ⚠️ 这是全仓**唯一**按**项目内角色**鉴权的守卫（其余端点只看全局角色）——
#: 因为矩阵绑定是**治理**动作（改的是「谁该签」的**规则本身**），不是「签自己
#: 那一步」⇒ 见 `notification_recipients.py` / `todo_service.py` 的相反约定。
#: ⇒ 要调就改这一行。
_BIND_PROJECT_ROLES = ("PROJECT_LEAD",)


def _to_response(matrix: SignatureMatrix) -> SignatureMatrixResponse:
    return SignatureMatrixResponse(
        matrix_id=matrix.matrix_id,
        matrix_name=matrix.matrix_name,
        module=matrix.module,
        doc_type=matrix.doc_type,
        version_purpose=matrix.version_purpose,
        status=matrix.status,
        steps=[
            MatrixStepResponse(
                step_order=int(s.get("step_order", 0)),
                sign_role=str(s.get("sign_role", "")),
                required=bool(s.get("required", True)),
                can_self_check=bool(s.get("can_self_check", True)),
                can_skip=bool(s.get("can_skip", False)),
            )
            for s in (matrix.steps_json or [])
            if isinstance(s, dict)
        ],
        created_at=matrix.created_at,
        updated_at=matrix.updated_at,
    )


@router.get(
    "/signature-matrices",
    response_model=SignatureMatrixListResponse,
    summary="列签署矩阵模板",
    responses=WORKFLOW_ERRORS,
)
async def list_signature_matrices(
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
    module: str | None = Query(None, description="按模块过滤"),
    status: str | None = Query(None, description="按状态过滤（DRAFT/PENDING/ACTIVE/OBSOLETE）"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> SignatureMatrixListResponse:
    """列矩阵模板（全局配置 ⇒ 不按项目过滤）。"""
    require_roles(actor, *_READ_ROLES)
    items, total = await SignatureMatrixService.list_matrices(
        db, module=module, status=status, limit=limit, offset=offset
    )
    return SignatureMatrixListResponse(
        items=[_to_response(m) for m in items], total=total
    )


@router.post(
    "/signature-matrices",
    response_model=SignatureMatrixResponse,
    summary="建签署矩阵模板（SYSTEM_ADMIN）",
    responses=WORKFLOW_ERRORS,
)
async def create_signature_matrix(
    body: SignatureMatrixRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> SignatureMatrixResponse:
    """建一个矩阵模板。

    ⚠️ **写入时严格校验**（`validate_steps`）：任一步不合法 ⇒ 422，
    **不部分入库**（否则「签署少一道校审」而没人知道）。
    """
    require_roles(actor, *_ADMIN_ROLES)
    matrix = await SignatureMatrixService.create_matrix(
        db,
        matrix_name=body.matrix_name,
        module=body.module,
        doc_type=body.doc_type,
        version_purpose=body.version_purpose,
        steps=[s.model_dump() for s in body.steps],
        status=body.status,
    )
    await db.commit()
    return _to_response(matrix)


@router.get(
    "/signature-matrices/{matrix_id}",
    response_model=SignatureMatrixResponse,
    summary="签署矩阵详情",
    responses=WORKFLOW_ERRORS,
)
async def get_signature_matrix(
    matrix_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> SignatureMatrixResponse:
    """取矩阵详情（不存在 ⇒ 404 `SIGNATURE_MATRIX_NOT_FOUND`）。"""
    require_roles(actor, *_READ_ROLES)
    matrix = await SignatureMatrixService.get_matrix(db, matrix_id=matrix_id)
    return _to_response(matrix)


@router.put(
    "/signature-matrices/{matrix_id}",
    response_model=SignatureMatrixResponse,
    summary="改签署矩阵模板（SYSTEM_ADMIN）",
    responses=WORKFLOW_ERRORS,
)
async def update_signature_matrix(
    matrix_id: uuid.UUID,
    body: SignatureMatrixUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> SignatureMatrixResponse:
    """改矩阵模板（部分更新；`steps` 给了就整体替换）。"""
    require_roles(actor, *_ADMIN_ROLES)
    matrix = await SignatureMatrixService.update_matrix(
        db,
        matrix_id=matrix_id,
        matrix_name=body.matrix_name,
        module=body.module,
        doc_type=body.doc_type,
        version_purpose=body.version_purpose,
        steps=(
            [s.model_dump() for s in body.steps] if body.steps is not None else None
        ),
        status=body.status,
    )
    await db.commit()
    # ⚠️ **必须 refresh**：`updated_at` 是 `onupdate=func.now()`（**服务端**表达式）
    # ⇒ UPDATE flush 之后该属性被标记 expired ⇒ 在 async 上下文里读它会触发
    # 懒加载 ⇒ `MissingGreenlet` ⇒ 全局兜底 ⇒ **500 INTERNAL_ERROR**。
    # （「没改字段的 PUT」不发 UPDATE ⇒ 反而是绿的 —— 改了必挂、没改假绿。）
    await db.refresh(matrix)
    return _to_response(matrix)


@router.get(
    "/projects/{project_id}/signature-matrices",
    response_model=list[ProjectMatrixBindingOut],
    summary="列项目绑定的矩阵（带归一化的步骤）",
    responses=WORKFLOW_ERRORS,
)
async def list_project_matrix_bindings(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> list[ProjectMatrixBindingOut]:
    """列本项目绑的矩阵（含**归一化的步骤**）—— P9B-2 · T-1。

    ## 为什么需要这个读端点

    T4 的操作栏要判「**矩阵第 1 步的角色 == 当前用户**」⇒ 必须读得到
    「本项目的 RECORD 矩阵的第 1 步是谁」⇒ 绑定**写**端点早就有了
    （`POST /projects/{id}/signature-matrices`），但**读**端点此前**不存在**
    ⇒ 前端拿不到 ⇒ 只能退化成「点了才吃 403」（违背 SPEC §5.1「门禁前置」）。

    ⚠️ **项目没绑 RECORD 矩阵 ⇒ 空列表**（不是 404）⇒ 前端**不猜**
    （不禁用送审按钮）⇒ 后端 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND` 兜底。
    """
    require_roles(actor, *_READ_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    bindings = await SignatureMatrixService.list_project_bindings(
        db, project_id=project_id
    )
    return [
        ProjectMatrixBindingOut(
            module=b.module,
            matrix_id=b.matrix_id,
            matrix_name=b.matrix_name,
            status=b.status,
            steps=[
                MatrixStepResponse(
                    step_order=s.step_order,
                    sign_role=s.sign_role,
                    required=s.required,
                    can_self_check=s.can_self_check,
                    can_skip=s.can_skip,
                )
                for s in b.steps
            ],
        )
        for b in bindings
    ]


@router.post(
    "/projects/{project_id}/signature-matrices",
    response_model=MatrixBindingResponse,
    summary="把矩阵绑到项目（项目负责人侧）",
    responses=WORKFLOW_ERRORS,
)
async def bind_project_matrix(
    project_id: uuid.UUID,
    body: MatrixBindingRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> MatrixBindingResponse:
    """绑定矩阵到「项目 × 模块」（换绑 = 改同一行）。

    ⚠️ 同一项目同一模块**只可能有一行**绑定（唯一约束，迁移 `p9_008`）
    ⇒ 「谁该签这一步」不会有两个答案。
    """
    require_roles(actor, *_BIND_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    # ⚠️ 授权 ≠ 有权做这件事：项目内只读 / 只签自己那一步的成员也能通过上面的
    # 404 门 ⇒ 但「决定本项目谁该签」是**治理**动作 ⇒ 再要一道项目内角色门。
    await require_project_role(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        allowed_roles=_BIND_PROJECT_ROLES,
        actor_roles=actor.roles,
    )
    binding = await SignatureMatrixService.bind_to_project(
        db, project_id=project_id, module=body.module, matrix_id=body.matrix_id
    )
    await db.commit()
    matrix = await SignatureMatrixService.get_matrix(db, matrix_id=binding.matrix_id)
    return MatrixBindingResponse(
        project_id=binding.project_id,
        module=binding.module,
        matrix_id=binding.matrix_id,
        matrix_name=matrix.matrix_name,
    )


@router.delete(
    "/projects/{project_id}/signature-matrices/{module}",
    response_model=MatrixUnbindResponse,
    summary="解绑项目的矩阵（项目负责人侧）",
    responses=WORKFLOW_ERRORS,
)
async def unbind_project_matrix(
    project_id: uuid.UUID,
    module: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> MatrixUnbindResponse:
    """解绑（本来就没绑 ⇒ `unbound=false`，**不是** 404）。"""
    require_roles(actor, *_BIND_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    await require_project_role(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        allowed_roles=_BIND_PROJECT_ROLES,
        actor_roles=actor.roles,
    )
    unbound = await SignatureMatrixService.unbind_from_project(
        db, project_id=project_id, module=module
    )
    await db.commit()
    return MatrixUnbindResponse(project_id=project_id, module=module, unbound=unbound)


# ----------------------------------------------------------------------
# 签发链（批 2 · Task 2b）：项目 × 交付物类型 × 目的
# ----------------------------------------------------------------------
#
# ⚠️ 与上面那组**批准链**端点**刻意分开**：
#   · 批准链（记录送审）：`/projects/{id}/signature-matrices` + 键 = 模块
#   · 签发链（交付物签发）：`/projects/{id}/issuance-matrix-bindings` + 键 = (类型, 目的)
# ⇒ ⇒ ⇒ 两条链**互不影响** ⇒ ⇒ ⇒ 批准链那张表**一个字都没动**。


@router.get(
    "/projects/{project_id}/issuance-matrix-bindings",
    response_model=list[IssuanceMatrixBindingOut],
    summary="列项目绑定的**签发链**矩阵（按 类型 × 目的）",
    responses=WORKFLOW_ERRORS,
)
async def list_issuance_matrix_bindings(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> list[IssuanceMatrixBindingOut]:
    """列本项目在 (交付物类型 × 目的) 上绑的矩阵（含归一化的步骤）。

    ⚠️ 项目没绑 ⇒ **空列表**（不是 404）⇒ 前端不猜。
    """
    require_roles(actor, *_READ_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    bindings = await SignatureMatrixService.list_issuance_bindings(
        db, project_id=project_id
    )
    return [
        IssuanceMatrixBindingOut(
            doc_type=b.doc_type,
            version_purpose=b.version_purpose,
            matrix_id=b.matrix_id,
            matrix_name=b.matrix_name,
            status=b.status,
            steps=[
                MatrixStepResponse(
                    step_order=s.step_order,
                    sign_role=s.sign_role,
                    required=s.required,
                    can_self_check=s.can_self_check,
                    can_skip=s.can_skip,
                )
                for s in b.steps
            ],
        )
        for b in bindings
    ]


@router.post(
    "/projects/{project_id}/issuance-matrix-bindings",
    response_model=IssuanceMatrixBindingResponse,
    summary="把矩阵绑到「项目 × 类型 × 目的」（签发链 · 项目负责人侧）",
    responses=WORKFLOW_ERRORS,
)
async def bind_issuance_matrix(
    project_id: uuid.UUID,
    body: IssuanceMatrixBindingRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> IssuanceMatrixBindingResponse:
    """绑定矩阵到「项目 × 交付物类型 × 目的」（换绑 = 改同一行）。

    ⚠️ 同一项目同一 (类型, 目的) **只可能有一行**绑定 ⇒ 「谁该签这一步」
    不会有两个答案。

    ⚠️ 服务层四道闸（都 422）：目的 ∈ 矩阵侧 11 值 · 矩阵 ACTIVE ·
    矩阵 `doc_type` 匹配 · 矩阵 `version_purpose` **逐字相等**。
    """
    require_roles(actor, *_BIND_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    await require_project_role(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        allowed_roles=_BIND_PROJECT_ROLES,
        actor_roles=actor.roles,
    )
    binding = await SignatureMatrixService.bind_issuance_matrix(
        db,
        project_id=project_id,
        doc_type=body.doc_type,
        version_purpose=body.version_purpose,
        matrix_id=body.matrix_id,
    )
    await db.commit()
    matrix = await SignatureMatrixService.get_matrix(db, matrix_id=binding.matrix_id)
    return IssuanceMatrixBindingResponse(
        project_id=binding.project_id,
        doc_type=binding.doc_type,
        version_purpose=binding.version_purpose,
        matrix_id=binding.matrix_id,
        matrix_name=matrix.matrix_name,
    )


@router.delete(
    "/projects/{project_id}/issuance-matrix-bindings/{doc_type}/{version_purpose}",
    response_model=IssuanceMatrixUnbindResponse,
    summary="解绑项目的**签发链**矩阵（项目负责人侧）",
    responses=WORKFLOW_ERRORS,
)
async def unbind_issuance_matrix(
    project_id: uuid.UUID,
    doc_type: str,
    version_purpose: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> IssuanceMatrixUnbindResponse:
    """解绑（本来就没绑 ⇒ `unbound=false`，**不是** 404）。

    ⚠️ 解绑后**下次签发**会惰性重建（内置默认模板 + 绑定行）⇒ ⇒ ⇒
    「谁该签这一步」不会因为解绑而**没有答案**。
    """
    require_roles(actor, *_BIND_ROLES)
    await check_project_access_or_404(
        db, user_id=actor.user_id, project_id=project_id, actor_roles=actor.roles
    )
    await require_project_role(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        allowed_roles=_BIND_PROJECT_ROLES,
        actor_roles=actor.roles,
    )
    unbound = await SignatureMatrixService.unbind_issuance_matrix(
        db,
        project_id=project_id,
        doc_type=doc_type,
        version_purpose=version_purpose,
    )
    await db.commit()
    return IssuanceMatrixUnbindResponse(
        project_id=project_id,
        doc_type=doc_type,
        version_purpose=version_purpose,
        unbound=unbound,
    )
