"""项目模板 API（P10-K · W-3 / W-3d · SPEC §7.5 项目向导第 3 步）。

## 为什么**独立文件**（而不是塞进 `projects.py`）

`project_templates` 是**配置层**实体（公司级模板）⇒ ⇒ ⇒ 它的读面
（列模板）**不属于**项目的读写面 ⇒ ⇒ ⇒ 分开 ⇒ ⇒ ⇒ 一个文件一件事。

⚠️ **但「应用模板」端点的路径在项目下**（`/projects/{id}/apply-template`）
⇒ ⇒ ⇒ 所以本 router **不设 prefix** ⇒ ⇒ ⇒ 路径逐字写在装饰器上。

## ACL

| 端点 | 闸 |
|---|---|
| `GET /project-templates` | **SYSTEM_ADMIN only**（模板是**管理面**的对象）|
| `POST /projects/{id}/apply-template` | **SYSTEM_ADMIN** + **项目守卫**（要对该项目有权）|

## ⚠️ **为什么列表响应是**命名模型**

`scripts/check_openapi_payload_coverage.py` 的棘轮 = 「裸字段数 ≤ 基线」
⇒ ⇒ ⇒ 而基线**恰好顶满**（71）⇒ ⇒ ⇒ ⇒ 任何新增的**裸 object** 端点
⇒ ⇒ ⇒ **立刻爆** ⇒ ⇒ ⇒ 所以 `ProjectTemplateSummary` 是**必填**的
⇒ ⇒ ⇒（⚠️ **不要照抄** `pipe_codes.py:131` 那个**没有 `response_model`**
的端点 —— 它是最容易抄到的形状 ⇒ ⇒ ⇒ 抄它就把棘轮推爆）。

⇒ ⇒ ⇒ 且响应**不含 `default_config_json`**（完整 7 段配置）⇒ ⇒ ⇒
列表只给「够选择的信息」⇒ ⇒ ⇒ 完整配置在**应用**时才读。
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi import status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.commit_or_rollback import commit_or_rollback
from app.core.enums import AuditAction, ConfigTransition
from app.db.session import get_db
from app.schemas.project_template import (
    ApplyTemplateRequest,
    CreateProjectTemplateRequest,
    ProjectTemplateSummary,
)
from app.services.audit_service import AuditService
from app.services.project_template_service import (
    ProjectTemplateGovernance,
    ProjectTemplateService,
    _flatten_bedd_defaults,
)

router = APIRouter(tags=["project-templates"])


@router.get(
    "/project-templates",
    response_model=list[ProjectTemplateSummary],
    summary="列已发布的项目模板（SYSTEM_ADMIN · P10-K · W-3）",
)
async def list_project_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> list[ProjectTemplateSummary]:
    """列**已发布**（`status='PUBLISHED'`）的项目模板。

    ⚠️ **只列 PUBLISHED** —— 模板**没有发布端点**（本批只有 seed 写
    PUBLISHED · 运营流程另开 · TODO-206）⇒ ⇒ ⇒ ⇒ 列 DRAFT/OBSOLETE
    ⇒ ⇒ ⇒ 会让用户选到**没人审核过**的模板。
    """
    require_roles(user, "SYSTEM_ADMIN")
    return await ProjectTemplateService.list_published(db)


@router.get(
    "/admin/project-templates",
    response_model=list[ProjectTemplateSummary],
    summary="列**全部状态**的项目模板（治理页 · SYSTEM_ADMIN · 裁决实施批 F）",
)
async def list_all_project_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> list[ProjectTemplateSummary]:
    """**全 5 态**的模板列表 —— **治理页**的数据源（裁决实施批 F · Task 0）。

    ⚠️ **为什么不复用 `GET /project-templates`** —— 那个端点是**向导**的
    「选模板」列表 ⇒ ⇒ ⇒ **只列 PUBLISHED 是有意的**（选到没人审核过的
    模板是事故）⇒ ⇒ ⇒ 治理页要看到 DRAFT / PENDING / OBSOLETE
    ⇒ ⇒ ⇒ **另一个端点** ⇒ ⇒ ⇒ 向导侧语义**零变化**（契约零变化）。

    ⚠️ **ACL**：与 5 个治理端点**一致**（E3：SYSTEM_ADMIN 一人全权）
    ⇒ ⇒ ⇒ 普通用户看到 403（不是空列表 ⇒ 不泄露「有没有模板」）。

    ⚠️ **零裸字段**：响应模型是 `ProjectTemplateSummary`（命名模型）
    ⇒ ⇒ ⇒ 裸载荷棘轮（71）**不涨**。
    """
    require_roles(user, "SYSTEM_ADMIN")
    return await ProjectTemplateService.list_all(db)


@router.post(
    "/projects/{project_id}/apply-template",
    response_model=dict,
    status_code=http_status.HTTP_200_OK,
    summary="把模板应用到项目（SYSTEM_ADMIN · P10-K · W-3d）",
)
async def apply_template(
    project_id: uuid.UUID,
    payload: ApplyTemplateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> dict:
    """把模板应用到项目（**同一事务** · **幂等**）。

    ⚠️ **7 段任一段失败 ⇒ ⇒ ⇒ 全部回滚** ⇒ ⇒ ⇒ 项目不会被配成
    「一半模板、一半默认」⇒ ⇒ ⇒ ⇒ 所以端点**只 commit 一次**
    （在服务层返回之后）⇒ ⇒ ⇒ 任一段抛错 ⇒ ⇒ ⇒ 事务回滚 ⇒ ⇒ ⇒ 零残留。

    ⚠️ **`record_approval` 只替「自动绑的默认」** ⇒ ⇒ ⇒ 人工改过的
    签署矩阵绑定**不被夺走**（见 `ProjectTemplateService.apply_to_project`）。

    ⚠️ **写一条审计**（W-17）—— 模板应用 = **改变「谁该签」**的治理动作
    ⇒ ⇒ ⇒ 而 `signature_matrix_service` 里**零审计** ⇒ ⇒ ⇒ 这一条
    **由本端点补上**。
    """
    require_roles(user, "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    result = await ProjectTemplateService.apply_to_project(
        db,
        project_id=project_id,
        template_id=payload.template_id,
        actor=user,
        # ⚠️ **「单位制由谁决定」由调用方说**（D1 裁决）⇒ ⇒ ⇒ 后端**不猜**
        # ⇒ ⇒ ⇒ 「用户动没动过」只有向导知道（它持有表单状态）。
        unit_system_source=payload.unit_system_source.value,
    )
    await db.commit()
    await AuditService(db).write(
        action=AuditAction.PROJECT_TEMPLATE_APPLIED,
        resource_type="project",
        resource_id=str(project_id),
        user_id=user.user_id,
        detail={
            "template_id": result["template_id"],
            "template_name": result["template_name"],
            "template_version": result["template_version"],
            "segments": result["segments"],
        },
    )
    await db.commit()
    return result


# ======================================================================
# 模板治理（裁决实施批 E · TODO-206 · E3「SYSTEM_ADMIN 一人全权」）
# ======================================================================


@router.post(
    "/project-templates",
    response_model=ProjectTemplateSummary,
    status_code=http_status.HTTP_201_CREATED,
    summary="建项目模板（SYSTEM_ADMIN · 裁决实施批 E · TODO-206）",
)
async def create_project_template(
    payload: CreateProjectTemplateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectTemplateSummary:
    """建模板 ⇒ **DRAFT** + 它的配置资产（**同事务**）。

    ⚠️ **为什么建出来是 DRAFT** —— 模板**不能一步到位**成 PUBLISHED
    ⇒ ⇒ ⇒ 得走 `submit → approve → publish` ⇒ ⇒ ⇒ 与其它配置资产**同款流程**
    ⇒ ⇒ ⇒ 审计留痕完整（E3：一次一转移）。
    """
    require_roles(user, "SYSTEM_ADMIN")
    bedd_defaults = (
        _flatten_bedd_defaults(payload.bedd_defaults)
        if payload.bedd_defaults is not None
        else None
    )
    async with commit_or_rollback(db):
        tpl = await ProjectTemplateGovernance.create_with_config_asset(
            db,
            name=payload.name,
            industry=payload.industry,
            version=payload.version,
            default_config_json=payload.default_config.model_dump(mode="json"),
            checklist_json=(
                payload.checklist.model_dump(mode="json")
                if payload.checklist is not None
                else None
            ),
            unit_system=payload.unit_system,
            bedd_defaults_json=bedd_defaults,
            actor=user.user_id,
        )
    return await ProjectTemplateGovernance.to_summary(db, tpl)


async def _transition(
    db: AsyncSession,
    user: Annotated[_Actor, Depends(current_actor)],
    template_id: uuid.UUID,
    action: ConfigTransition,
) -> ProjectTemplateSummary:
    """四个转移端点的**共用实现**（E3：一次一转移）。

    ⚠️ **`user` 用 `Annotated[_Actor, Depends(current_actor)]`**（TODO-318 L2）
    ⇒ ⇒ ⇒ 与同文件其余端点**同款注解风格**（不再裸形参）⇒ ⇒ ⇒ **零行为影响**
    （它**不是**路由 ⇒ `Depends` 不由 FastAPI 解析 ⇒ 调用方照旧注入）。
    """
    require_roles(user, "SYSTEM_ADMIN")
    async with commit_or_rollback(db):
        tpl = await ProjectTemplateGovernance.transition(
            db, template_id=template_id, action=action, actor=user
        )
    return await ProjectTemplateGovernance.to_summary(db, tpl)


@router.post(
    "/project-templates/{template_id}/submit",
    response_model=ProjectTemplateSummary,
    summary="模板 DRAFT → PENDING（SYSTEM_ADMIN · 裁决实施批 E）",
)
async def submit_project_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectTemplateSummary:
    """DRAFT → PENDING（提交评审）。"""
    return await _transition(db, user, template_id, ConfigTransition.SUBMIT)


@router.post(
    "/project-templates/{template_id}/approve",
    response_model=ProjectTemplateSummary,
    summary="模板 PENDING → APPROVED（SYSTEM_ADMIN · 裁决实施批 E）",
)
async def approve_project_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectTemplateSummary:
    """PENDING → APPROVED（CATEGORY_1 = **单层**审批 ⇒ 一次批准即过）。"""
    return await _transition(db, user, template_id, ConfigTransition.APPROVE)


@router.post(
    "/project-templates/{template_id}/publish",
    response_model=ProjectTemplateSummary,
    summary="模板 APPROVED → PUBLISHED（SYSTEM_ADMIN · 裁决实施批 E）",
)
async def publish_project_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectTemplateSummary:
    """APPROVED → PUBLISHED（发布后**列表端点**才看得到它）。"""
    return await _transition(db, user, template_id, ConfigTransition.PUBLISH)


@router.post(
    "/project-templates/{template_id}/obsolete",
    response_model=ProjectTemplateSummary,
    summary="模板 → OBSOLETE（SYSTEM_ADMIN · 裁决实施批 E）",
)
async def obsolete_project_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectTemplateSummary:
    """→ OBSOLETE（允许从 DRAFT / APPROVED / PUBLISHED 直接出局）。"""
    return await _transition(db, user, template_id, ConfigTransition.OBSOLETE)
