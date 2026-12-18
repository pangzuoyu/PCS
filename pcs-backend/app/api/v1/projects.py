"""项目 API —— product_category 口径判据 + **项目创建**（P9B-2 · T-1）。

用户裁决 2026-10-05「按 project 产品类型强制」落地配套。

**背景**: PCS 长期没有 Project create API (`user_projects.py` 只做访问授权/查询,
`workspaces.py` 只管 workspace), product_category 只能在 DB/seed 层设置, 真实
项目运维成本高、且容易漏标 → 炼油项目静默按非炼油口径算能耗。

⚠️ **T-1（P9B-2 · 2026-10-27 用户裁决）补上 `POST /projects`** —— 没有它,
项目建不出来 ⇒ 签署流程的对象（记录 / 交付物）全都挂在项目下 ⇒ P9B-2 交付后
签署流程在**真实 UI** 上走不通（只能靠 mock 验证）。

**范围**: product_category 的可查可设 + **建项目**; **删除 / 列表**仍不做。

ACL: GET 需对该 project 有访问权 (或 SYSTEM_ADMIN);
     PATCH 限 SYSTEM_ADMIN —— 产品类别直接决定能耗折标口径, 不是普通编辑;
     POST 限 SYSTEM_ADMIN —— 建项目是**管理动作**（与 PATCH 同口径）。
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi import status as http_status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._guard import check_project_access_or_404
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import ProjectStatus
from app.core.errors import PcsError
from app.db.session import get_db
from app.models.project import Project, User, Workspace
from app.models.util import UtilityEnergySummary
from app.schemas.project import (
    ProductCategoryUpdate,
    ProjectCreate,
    ProjectOut,
    ProjectStatusUpdate,
    ProjectVersionSequenceOut,
    UnitSystemUpdate,
)
from app.services.deliverable_service import ProjectSequenceConfig
from app.services.exceptions import WorkspaceNotFoundError
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.user_project_service import UserProjectService, ensure_user_row
from app.services.util.utility_energy_summary_service import (
    derive_electricity_value_type,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def _is_project_no_unique_violation(exc: IntegrityError) -> bool:
    """这条 `IntegrityError` 是不是 `project_no` 的**唯一约束**冲突？（TODO-102）

    ⚠️ **只**对 `project_no` 唯一约束说 True —— 别的约束违约（NOT NULL /
    FK / CHECK）必须让调用方重新抛出（⇒ 500 + 服务端留详情），
    否则用户会被「项目编号已存在」这条**假提示**引到错误的方向
    （照提示换编号，换了还是错）。

    ## 两条判据（跨方言）

    1. **PG**：`exc.orig.diag.constraint_name` = `uq_projects_project_no`
       （本仓 `NAMING_CONVENTION` 的 `uq_%(table_name)s_%(column_0_name)s`）
       ⇒ 精确匹配约束名。
    2. **SQLite**：没有 `diag` ⇒ 消息形如
       `UNIQUE constraint failed: projects.project_no`
       ⇒ 匹配 `UNIQUE` + `project_no`。

    ⚠️ 两边都**必须**判「唯一」这一层 —— 只判「消息里有没有 project_no」
    会把 `projects.project_name` 的 NOT NULL 违约也算进去（子串）⇒
    又变回「另一种错说成编号重复」。
    """
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    constraint_name = getattr(diag, "constraint_name", None)
    if constraint_name:
        # PG：约束名精确匹配（本仓命名约定 ⇒ uq_projects_project_no）
        return constraint_name == "uq_projects_project_no"
    # SQLite（及任何没有 diag 的方言）：消息里必须**同时**有 UNIQUE 与 project_no
    text = str(orig if orig is not None else exc)
    return "UNIQUE" in text.upper() and "project_no" in text


def _to_out(record: Project) -> ProjectOut:
    return ProjectOut(
        project_id=record.project_id,
        project_no=record.project_no,
        project_name=record.project_name,
        project_type=record.project_type,
        product_category=record.product_category,
        electricity_value_type=derive_electricity_value_type(
            record.product_category
        ),
        unit_system=record.unit_system,
        status=record.status,
        workspace_id=record.workspace_id,
    )


@router.post(
    "",
    response_model=ProjectOut,
    status_code=http_status.HTTP_201_CREATED,
    summary="建项目（P9B-2 · T-1 · SYSTEM_ADMIN）",
)
async def create_project(
    payload: ProjectCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectOut:
    """建项目，**同一事务**里默认绑一份 ACTIVE 的 RECORD 签署矩阵 + 给创建者授权。

    ## 为什么必须「建项目」与「默认绑矩阵」同批

    R-17 之后**送审批准链由项目绑定的 `module='RECORD'` 矩阵推导** ⇒
    没绑矩阵的项目**送不了审**（后端 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND`）
    ⇒ 新项目建出来就送不了审 ⇒ 用户看到的是 422 而不是引导。
    ⇒ **同批**落地 ⇒ 新项目**当场就能送审**。

    ## 事务边界

    建行 + 绑矩阵 + 建默认矩阵模板 + **授权创建者**在**同一事务**里 ⇒
    任一步失败**全回滚** ⇒ 不会留下「项目建好了但送不了审」或
    「项目建好了但创建者进不去」的半成品。
    """
    require_roles(user, "SYSTEM_ADMIN")
    workspace = await db.get(Workspace, payload.workspace_id)
    if workspace is None:
        # ⚠️ **不建孤儿项目**：`projects.workspace_id` 是 FK ⇒ 指向不存在的工作区
        # ⇒ 404（明确说「工作区没有」，而不是 500 的 FK 违约）。
        raise WorkspaceNotFoundError(f"工作区 {payload.workspace_id} 不存在")
    if workspace.workspace_type != "FORMAL":
        # ⚠️ **只收 FORMAL**（评审 #4）：下游每个签署动作都过
        #    `require_formal_project_workspace`（非 FORMAL ⇒ 403）⇒ 收下
        #    PERSONAL/TEMPORARY 的项目 = 建一个**永远送不了审**的半成品，
        #    却回 201 + 「已自动绑矩阵，可以提交批准了」的假承诺。
        raise PcsError(
            code="WORKSPACE_NOT_FORMAL",
            message=(
                f"工作区 {payload.workspace_id} 是 {workspace.workspace_type}，"
                "只有 FORMAL 工作区能建项目（个人/临时区无工程效力）"
            ),
            status=422,
        )
    # ⚠️ **2026-11-18 · P10-F 评审（ce-code-review）的 P0 修** ——
    #    「一个工作区挂两个项目」违反 TODO-169 的口径（FORMAL 恰好一个项目）
    #    ⇒ ⇒ 而 `workspaces.project_id` 是**单值列** ⇒ ⇒ 数据模型一直是 1:1
    #    ⇒ ⇒ 这里**提前挡住**第二个项目（否则守卫的「歧义 ⇒ 409」会变成常态）
    existing = (
        await db.execute(
            select(Project)
            .where(Project.workspace_id == payload.workspace_id)
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise PcsError(
            code="WORKSPACE_ALREADY_HAS_PROJECT",
            message=(
                f"工作区 {payload.workspace_id} 已经挂了项目 "
                f"{existing.project_id}（一个工作区只挂一个项目）"
            ),
            status=409,
        )
    record = Project(
        project_no=payload.project_no,
        project_name=payload.project_name,
        owner_company=payload.owner_company,
        location=payload.location,
        project_type=payload.project_type,
        design_phase=payload.design_phase,
        unit_system=payload.unit_system,
        workspace_id=payload.workspace_id,
        status=payload.status,
        product_category=payload.product_category.value,
    )
    db.add(record)
    try:
        await db.flush()
    except IntegrityError as exc:
        # ⚠️ **只有** `project_no` 唯一约束冲突才是 409（TODO-102）；
        #    其它约束违约（NOT NULL / FK / CHECK）重新抛 ⇒ 500 + 服务端留详情，
        #    不把「另一种错」说成「编号重复」。
        #    —— 此前把**任何** IntegrityError 都报成 409 ⇒ 用户照提示换编号，
        #    换了还是错（真相是另一个约束违约）。
        if not _is_project_no_unique_violation(exc):
            raise
        # `project_no` 全局唯一（评审 #5）⇒ 重复编号是**可操作的冲突**，
        # 不是服务器坏了 —— 表单超时重提 / 手输已有编号都会走到这。
        await db.rollback()
        raise PcsError(
            code="PROJECT_NO_CONFLICT",
            message=f"项目编号 {payload.project_no} 已存在（全局唯一），请换一个",
            status=409,
        ) from exc
    # ⚠️ **回填 `workspaces.project_id`**（2026-11-18 · P10-F 评审的 P0 修）
    #    ⇒ ⇒ **建项目的人，才是把「工作区 ↔ 项目」这条绑定建起来的人**
    #    ⇒ ⇒ 此前 `POST /projects` 只写 `Project(workspace_id=...)`，
    #    ⇒ ⇒ `workspaces.project_id` **生产路径从来不写** ⇒ ⇒ 那列恒 NULL
    #    ⇒ ⇒ ⇒ 以它为分档键的守卫把 FORMAL 工作区当成 PERSONAL（见
    #    `app/services/workspace_service.py::resolve_workspace_project`）。
    #    ⚠️ **顺序约束**：工作区**先于**项目存在 ⇒ ⇒ 回填**必须在 flush 之后**
    #    ⇒ ⇒ 否则撞 FK（`workspaces.project_id` → `projects.project_id`）。
    workspace.project_id = record.project_id

    await SignatureMatrixService.ensure_default_record_matrix(
        db, project_id=record.project_id
    )

    # ⚠️ **签发链**矩阵绑定（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）
    # ⇒ ⇒ ⇒ 设备一览表**走交付物签署矩阵发布** ⇒ ⇒ ⇒ 发布端点必须能解析到
    # 「(EQUIP_LIST, ISSUED_FOR_USE)」这张矩阵 ⇒ ⇒ ⇒ **没绑 ⇒ 409
    # `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（裁决：明确报错，不静默放行）。
    # ⇒ ⇒ ⇒ **同批**落地（与上面那条 RECORD 矩阵同一个道理）⇒ ⇒ ⇒ 新项目
    # **当场就能发布** ⇒ ⇒ ⇒ 不会留下「项目建好了但设备一览表永远发不出去」。
    # ⚠️ **不覆盖人工配置**：`ensure_issuance_matrix` 命中已有绑定 ⇒ 原样返回。
    await SignatureMatrixService.ensure_issuance_matrix(
        db,
        project_id=record.project_id,
        doc_type="EQUIP_LIST",
        version_purpose="ISSUED_FOR_USE",
    )

    # ⚠️ **建项目 ⇒ 自动给创建者授权**（P9B-4 紧急批次 T0）。
    #    理由：「我建的项目我当然能进」—— 没有这条，项目就**没有授权行**，
    #    补上物流面项目守卫后**谁都进不去**（含创建者）。
    #    `grant_project_access` 是 upsert ⇒ 重复调用无害。
    #
    # ⚠️ **调用位置**：在 `ensure_default_record_matrix` 之后、显式
    #    `await db.commit()` **之前** —— `grant_project_access` 内部自带
    #    `session.commit()` ⇒ 那一刻把「建行 + 绑矩阵 + 授权」**一起**提交
    #    ⇒ 仍是「全成或全败」，不会留下「项目建好了但进不去」的半成品。
    #
    # ⚠️ **先 `ensure_user_row`**：`user_projects.user_id` 是 NOT NULL 的 FK
    #    → `users.user_id`（PG 强制、SQLite 不强制）⇒ 创建者没有 `users` 行时
    #    直接授权会撞 FK ⇒ 先保证行存在。
    await ensure_user_row(db, user_id=user.user_id, username=user.username)
    # ⚠️⚠️ **授权键在「请求方自己的身份」上**（ce-code-review P2 #10 · bug-2150）
    #    ⇒ **不用** `ensure_user_row` 的返回值去授权：那个返回值可能是一行
    #    **user_id 不同**的遗留行 ⇒ 授权会落到「请求方的 token 根本不认」的
    #    身份上 ⇒ 创建者访问不到自己刚建的项目 + 另一个账号被授了权。
    #    ⇒ `ensure_user_row` 现在**只认 user_id**（username 被别人占着 ⇒
    #    显式 409）⇒ 这里用 `user.user_id` 授权就是**同一个身份**。
    await UserProjectService.grant_project_access(
        db,
        user_id=user.user_id,
        project_id=record.project_id,
        role_in_project="PROJECT_LEAD",
        granted_by=user.user_id,
    )

    # ⚠️ **工作区 owner 自动获得授权**（人裁决 2026-11-18 · TODO-175）。
    #
    # 裁决：「**只有系统管理员可以替别人建项目**」⇒ ⇒ ⇒ 「替别人建」=
    # 在**别人的工作区**里建 ⇒ ⇒ ⇒ 那个工作区的 owner **必须**看得见
    # 这个项目 ⇒ ⇒ ⇒ 否则项目「**住在**别人的工作区里**却不属于他**」
    # ⇒ ⇒ ⇒ 而可见性按 `user_projects` ⇒ ⇒ ⇒ ⇒ 他**永远看不见**。
    #
    # 角色 = **PROJECT_LEAD**（与创建者同档）⇒ ⇒ 理由：**工作区是他的**，
    # 项目住在**他的工作区**里 ⇒ ⇒ ⇒ 他就是这个项目的负责人。
    #
    # ⚠️ **owner_id 可空**（老工作区 / 系统建的）⇒ ⇒ ⇒ 空 ⇒ ⇒ 没人可授权
    # ⇒ ⇒ ⇒ 跳过（不报错）⇒ ⇒ ⇒ 不给「无主工作区」造幽灵授权行。
    #
    # ⚠️⚠️ **2026-11-18 · ce-code-review（TODO-192 #3 · P1）**：
    # 此前这里 `ensure_user_row(user_id=owner_id, username=f"ws-owner-{owner_id}")`
    # ⇒ ⇒ 建出一行 **`user_id` ≠ `uuid5(username)`** 的 `users` 行
    # ⇒ ⇒ 破坏「`user_id` 是**派生值**」这个**全局**不变式
    # ⇒ ⇒ ⇒ owner 之后走真实登录 ⇒ ⇒ `USER_ID_CONFLICT`（409）
    # ⇒ ⇒ ⇒ **owner 进不去自己的项目**（而且那行 users 永远脏着）。
    #
    # ⇒ ⇒ 改成：**先查**那个 owner 有没有 `users` 行
    # ⇒ ⇒ 有 ⇒ ⇒ 用**那一行的 username**（派生必然一致）⇒ ⇒ 授权
    # ⇒ ⇒ 没有 ⇒ ⇒ **不建行、不授权**（没有真用户名 ⇒ ⇒ 造不出合法的派生行）
    # ⇒ ⇒ ⇒ 授权留给 `scripts/seed_user_project_access.py --username <owner>`
    # ⇒ ⇒ ⇒ （那条路径要**真用户名** ⇒ ⇒ ⇒ 有据可查 ⇒ ⇒ 不留幽灵账号）。
    if workspace.owner_id is not None and workspace.owner_id != user.user_id:
        owner_row = (
            await db.execute(
                select(User).where(User.user_id == workspace.owner_id)
            )
        ).scalar_one_or_none()
        if owner_row is not None:
            await UserProjectService.grant_project_access(
                db,
                user_id=workspace.owner_id,
                project_id=record.project_id,
                role_in_project="PROJECT_LEAD",
                granted_by=user.user_id,
            )
        else:
            # ⚠️ **不静默**：owner 没有 `users` 行 ⇒ ⇒ 他没有可登录的身份 ⇒ ⇒
            # ⇒ ⇒ 也就无从「看见」这个项目 ⇒ ⇒ 但**必须留下痕迹**（否则
            # ⇒ ⇒ 运维会以为「owner 自动授权了」⇒ ⇒ 排查不到「他看不见」）。
            logging.getLogger(__name__).warning(
                "工作区 %s 的 owner %s 没有 users 行 ⇒ ⇒ 跳过自动授权"
                "（请用 scripts/seed_user_project_access.py --username <owner> 授权）",
                workspace.workspace_id,
                workspace.owner_id,
            )

    await db.commit()
    await db.refresh(record)
    return _to_out(record)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectOut:
    """读项目 + 当前生效的电折标口径 (product_category 的派生态, 便于核对)."""
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    record = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if record is None:
        # SYSTEM_ADMIN bypass 了访问权校验, 这里兜底 404 (不泄漏存在性)
        raise PcsError(
            code="PROJECT_NOT_FOUND", message=f"Project not found: {project_id}",
            status=404,
        )
    return _to_out(record)


@router.get(
    "/{project_id}/version-sequence",
    response_model=ProjectVersionSequenceOut,
    summary="读项目级版本序列配置（SUP-004 §3.5）",
)
async def get_project_version_sequence(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectVersionSequenceOut:
    """读项目级版本序列配置（**回显** · 批 J）。

    ⚠️ **为什么必须有这个端点**：`projects.version_sequence_*` 在批 I 之前是
    「写而不读」的死配置 ⇒ ⇒ ⇒ 批 J 新加的 `sequence_name` 若只写不读
    ⇒ ⇒ ⇒ 又是死配置 ⇒ ⇒ ⇒ 所以给它一个**真的读点**。
    """
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    record = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if record is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND", message=f"Project not found: {project_id}",
            status=404,
        )
    cfg = ProjectSequenceConfig.from_project(record)
    return ProjectVersionSequenceOut(
        project_id=project_id,
        sequence_name=cfg.sequence_name,
        allowed_purposes=list(cfg.allowed_purposes),
        skip_alpha_versions=cfg.skip_alpha_versions,
        special_suffixes=list(cfg.special_suffixes),
        enable_as_built=cfg.enable_as_built,
        enable_information_only=cfg.enable_information_only,
    )


@router.patch(
    "/{project_id}/product-category",
    response_model=ProjectOut,
    status_code=http_status.HTTP_200_OK,
)
async def set_product_category(
    project_id: uuid.UUID,
    payload: ProductCategoryUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectOut:
    """设置项目产品类别 (SYSTEM_ADMIN) — 决定电折标用等价值还是当量值.

    **已有综合能耗汇总时拒绝 (422)**: 每条 UtilityEnergySummary 都固化了当时的
    `electricity_value_type`。改项目类别会让历史汇总与新口径不一致, 且无法追溯
    当时按哪个口径算的 → fail-closed, 要求先清理或另建项目。
    """
    require_roles(user, "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    record = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if record is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND", message=f"Project not found: {project_id}",
            status=404,
        )

    existing = (
        await db.execute(
            select(func.count())
            .select_from(UtilityEnergySummary)
            .where(UtilityEnergySummary.project_id == project_id)
        )
    ).scalar_one()
    if existing:
        raise PcsError(
            code="PRODUCT_CATEGORY_LOCKED",
            message=(
                f"project {project_id} 已有 {existing} 条综合能耗汇总, "
                "product_category 已被固化在每条汇总的 electricity_value_type 中。"
                "改类别会让历史汇总口径不可追溯 → 请先清理该项目的汇总或另建项目。"
            ),
            status=422,
        )

    record.product_category = payload.product_category.value
    await db.commit()
    await db.refresh(record)
    return _to_out(record)


@router.patch(
    "/{project_id}/unit-system",
    response_model=ProjectOut,
    status_code=http_status.HTTP_200_OK,
    summary="设置项目默认显示单位制（SYSTEM_ADMIN · P10-K · W-2b）",
)
async def set_unit_system(
    project_id: uuid.UUID,
    payload: UnitSystemUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectOut:
    """设置项目的**默认显示单位制**（SI / US）。

    ⚠️ **它不动任何已存的值** —— 存储**恒为 canonical（SI）**
    ⇒ ⇒ ⇒ 本字段只决定「这个项目默认按哪套单位显示」
    ⇒ ⇒ ⇒ ⇒ 历史数据**不受影响**（换算是**视图变换**）。

    ⚠️ **不要抄 `product-category` 的 422 保护** —— 那个是因为产品类别有
    **冻结下游值**（已生成的综合能耗汇总固化了当时的折标口径）
    ⇒ ⇒ ⇒ 而 `unit_system` **没有**冻结下游值 ⇒ ⇒ ⇒ ⇒ 抄过来就是
    ⇒ ⇒ ⇒ 一条**永远不该触发**的拒绝。
    """
    require_roles(user, "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    record = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if record is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND", message=f"Project not found: {project_id}",
            status=404,
        )
    record.unit_system = payload.unit_system.value
    await db.commit()
    await db.refresh(record)
    return _to_out(record)


@router.patch(
    "/{project_id}/status",
    response_model=ProjectOut,
    status_code=http_status.HTTP_200_OK,
    summary="设置项目状态（SYSTEM_ADMIN · P10-K · W-2d）",
)
async def set_project_status(
    project_id: uuid.UUID,
    payload: ProjectStatusUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> ProjectOut:
    """把项目从 `DRAFT` 转成 `ACTIVE`（向导第 4 步「确认」）。

    ⚠️ **只允许单向 `DRAFT → ACTIVE`** ⇒ ⇒ ⇒ `ACTIVE → DRAFT`（回退）
    ⇒ ⇒ ⇒ **409** —— 因为 `DRAFT` 的语义是「**向导没走完**」
    ⇒ ⇒ ⇒ 已经走完的项目退回去 = 「说它没走完」⇒ ⇒ ⇒ 没有这种需求
    ⇒ ⇒ ⇒ ⇒ 而允许它 ⇒ ⇒ ⇒ 弃单项目的识别口径（「`status='DRAFT'`」）
    ⇒ ⇒ ⇒ 就**不再可靠**。

    ⚠️ **已经是 ACTIVE 再激活 ⇒ ⇒ ⇒ 409**（不是 200 空转）⇒ ⇒ ⇒
    因为静默 200 会让人**以为没生效**。
    """
    require_roles(user, "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db, user_id=user.user_id, project_id=project_id,
        actor_roles=list(user.roles),
    )
    record = (
        await db.execute(select(Project).where(Project.project_id == project_id))
    ).scalar_one_or_none()
    if record is None:
        raise PcsError(
            code="PROJECT_NOT_FOUND", message=f"Project not found: {project_id}",
            status=404,
        )
    target = payload.status.value
    if record.status == target:
        raise PcsError(
            code="PROJECT_STATUS_UNCHANGED",
            message=(
                f"项目 {project_id} 的状态已经是 {target} ⇒ ⇒ ⇒ 拒绝空转"
                "（静默 200 会让人以为没生效）。"
            ),
            status=409,
        )
    if target == ProjectStatus.DRAFT.value:
        raise PcsError(
            code="PROJECT_STATUS_TRANSITION_INVALID",
            message=(
                "项目状态只允许 DRAFT → ACTIVE（单向）⇒ ⇒ ⇒ "
                "ACTIVE → DRAFT 会让「DRAFT = 向导没走完」的识别口径失效。"
            ),
            status=409,
        )
    record.status = target
    await db.commit()
    await db.refresh(record)
    return _to_out(record)
