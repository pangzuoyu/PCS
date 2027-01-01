"""WorkspaceService（Sprint 1）。

CRUD + 自动清理 + 物理删除顺序：
1. 该 workspace 下所有记录（piping_results 等）的 snapshot
2. workspace
4. ARQ 任务以 7/90 天保留期清理 TEMPORARY/PERSONAL 超期 workspace
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, WorkspaceType
from app.core.errors import PcsError
from app.models.project import Project, UserProject, Workspace
from app.services.audit_service import AuditService


class WorkspaceService:
    """工作区服务（workspace + 关联 owner + 临时工作区 retention_days）。

    业务：管理 workspace 表 + 关联 workspace_member（可选）；create 时按
    workspace_type（FORMAL/PERSONAL/TEMPORARY）建对应 owner_id 和 retention_days；
    TEMPORARY 自动清理（基于 retention_days + last_active_at）；import/export
    走 zip 序列化 project 全量数据。
    """

    def __init__(self, session: AsyncSession):
        """构造 WorkspaceService（注入 session + AuditService 写工作区生命周期审计）。"""
        self.session = session
        self.audit = AuditService(session)

    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        workspace_type: WorkspaceType,
        name: str,
        project_id: uuid.UUID | None = None,
        retention_days: int | None = None,
        user_id: uuid.UUID | None = None,
    ) -> Workspace:
        """创建 workspace。

        - retention_days 默认按 workspace_type 派生：FORMAL=None（永久）/ PERSONAL=90 / TEMPORARY=7
        - 显式入参 retention_days 优先于派生默认值
        - last_active_at = 创建时刻（UTC）
        - 写 Audit WORKSPACE_CREATED（detail 含 workspace_type + name）
        - 不主动 commit，flush 后由调用方负责
        """
        if retention_days is None:
            retention_days = {"FORMAL": None, "PERSONAL": 90, "TEMPORARY": 7}[
                workspace_type.value
            ]
        ws = Workspace(
            workspace_type=workspace_type.value,
            owner_id=owner_id,
            project_id=project_id,
            name=name,
            retention_days=retention_days,
            last_active_at=datetime.now(UTC),
        )
        self.session.add(ws)
        await self.session.flush()
        await self.audit.write(
            action=AuditAction.WORKSPACE_CREATED,
            resource_type="workspaces",
            resource_id=ws.workspace_id,
            user_id=user_id,
            detail={"workspace_type": workspace_type.value, "name": name},
        )
        return ws

    async def get(self, workspace_id: uuid.UUID) -> Workspace | None:
        """按 workspace_id 查单 workspace 行（不存在返回 None）。

        业务：select(Workspace) WHERE workspace_id=：id；
        用于 caller 判存在性后决策（避免 404 与 200/null 二义性）。
        """
        stmt = select(Workspace).where(Workspace.workspace_id == workspace_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_for_user(
        self, owner_id: uuid.UUID | None = None, limit: int = 100, offset: int = 0
    ) -> list[Workspace]:
        """按 owner_id 列 workspace（可全量）。

        - 默认 limit=100, offset=0（分页）
        - owner_id=None 视为不过滤（admin 用），否则按 owner_id 过滤
        - 排序依赖 PK（无显式 order_by，结果顺序由 PG 默认）

        对应 create_workspace：owner 字段写入 user_id（创建者即 owner）。
        """
        stmt = select(Workspace).limit(limit).offset(offset)
        if owner_id is not None:
            stmt = stmt.where(Workspace.owner_id == owner_id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_accessible_for_user(
        self,
        *,
        user_id: uuid.UUID,
        actor_roles: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Workspace]:
        """列出该用户**有权访问**的工作区（仪表盘切换器用）。

        口径与 `require_workspace_access_or_404` 一致：
        - 自己是 owner 且**没挂项目**的工作区（PERSONAL / TEMPORARY）
        - 自己在该项目有有效 `user_projects` 授权行的 FORMAL 工作区
          （真相源 = `projects.workspace_id`，不是 `workspaces.project_id`）
        - SYSTEM_ADMIN 全局 bypass ⇒ 全量
        """
        if actor_roles and "SYSTEM_ADMIN" in actor_roles:
            return await self.list_for_user(limit=limit, offset=offset)

        granted_workspace_ids = (
            select(Project.workspace_id)
            .join(UserProject, UserProject.project_id == Project.project_id)
            .where(
                UserProject.user_id == user_id,
                UserProject.revoked_at.is_(None),
            )
        )
        project_workspace_ids = select(Project.workspace_id)
        stmt = (
            select(Workspace)
            .where(
                or_(
                    Workspace.workspace_id.in_(granted_workspace_ids),
                    and_(
                        Workspace.owner_id == user_id,
                        Workspace.workspace_id.not_in(project_workspace_ids),
                    ),
                )
            )
            .limit(limit)
            .offset(offset)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def import_records(
        self,
        *,
        workspace_id: uuid.UUID,
        project_id: uuid.UUID,
        user_id: uuid.UUID | None = None,
    ) -> int:
        """占位：P0 无 record 实体；后续 Sprint 实际复制 piping_results。"""
        ws = await self.get(workspace_id)
        if ws is None:
            raise ValueError("workspace not found")
        ws.project_id = project_id
        ws.last_active_at = datetime.now(UTC)
        await self.session.flush()
        record_count = 0
        await self.audit.write(
            action=AuditAction.WORKSPACE_IMPORTED,
            resource_type="workspaces",
            resource_id=workspace_id,
            user_id=user_id,
            detail={"project_id": str(project_id)},
        )
        return record_count

    async def touch(self, workspace_id: uuid.UUID) -> None:
        """更新 workspace.last_active_at（最近活跃时间戳，追踪 user 活跃）。

        步骤：
        1. UPDATE Workspace SET last_active_at=now() WHERE workspace_id=?
        2. 不主动 flush（依赖外层 commit 串行化）
        3. 用于 /workspaces/{workspace_id}（get_workspace）等读端点的活跃追踪

        与 list_for_user 区别：touch 单条更新（写）；list_for_user 列表（读）。
        """
        await self.session.execute(
            update(Workspace)
            .where(Workspace.workspace_id == workspace_id)
            .values(last_active_at=datetime.now(UTC))
        )

    async def cleanup_expired(self) -> int:
        """清理过期 PERSONAL/TEMPORARY workspace（系统任务调用）。"""
        now = datetime.now(UTC)
        count = 0
        ws_list = (
            await self.session.execute(
                select(Workspace).where(Workspace.retention_days.is_not(None))
            )
        ).scalars().all()
        for ws in ws_list:
            anchor = ws.last_active_at or ws.created_at
            if anchor is None:
                continue
            if anchor.tzinfo is None:
                anchor = anchor.replace(tzinfo=UTC)
            if ws.retention_days is None:
                continue
            expires_at = anchor + timedelta(days=ws.retention_days)
            if expires_at <= now:
                await self.session.execute(
                    delete(Workspace).where(Workspace.workspace_id == ws.workspace_id)
                )
                await self.audit.write(
                    action=AuditAction.WORKSPACE_CLEANED,
                    resource_type="workspaces",
                    resource_id=ws.workspace_id,
                    user_id=None,
                    detail={"reason": "retention_expired", "retention_days": ws.retention_days},
                )
                count += 1
        await self.session.flush()
        return count

# ---------------------------------------------------------------------------
# 工作区的**访问权**判定（**一份**真相源）
# ---------------------------------------------------------------------------


async def resolve_workspace_project(
    session: AsyncSession, workspace: Workspace
) -> Project | None:
    """这个工作区**实际挂的项目**（**真相源 = `projects.workspace_id`**）。

    ## 为什么不看 `workspaces.project_id`（⚠️ 2026-11-18 · P10-F 评审查出的 P0）

    `workspaces.project_id` 这一列**生产路径从来不写** ——
    `POST /projects` 只写 `Project(workspace_id=...)`，**从不回填**
    `workspace.project_id` ⇒ ⇒ 那列在真实库里恒为 NULL ⇒ ⇒
    任何以它为分档键的守卫都会**把 FORMAL 工作区当成 PERSONAL** ⇒ ⇒
    授权退化成「只有 owner 本人」+ 写管路记录恒 400。

    ⇒ ⇒ **真相源只能是反查 `projects.workspace_id`**（谁真的挂在上面）
    ⇒ ⇒ `workspaces.project_id` 降级成**展示用的冗余副本**
    （由 `POST /projects` 回填 + 迁移对齐存量）。

    ## 歧义 ⇒ ⇒ **fail-loud**

    「一个工作区挂两个项目」违反 TODO-169 的口径（FORMAL 恰好一个项目）
    ⇒ ⇒ **不猜** ⇒ ⇒ 抛 409（可定位、可修）⇒ ⇒ 而不是随便挑一个
    ⇒ ⇒ （挑一个 ⇒ 「授权在 A 的人」可能因为挑到 B 被拒，或反之 ⇒ ⇒ 更糟）。
    """
    rows = (
        await session.execute(
            select(Project).where(Project.workspace_id == workspace.workspace_id)
        )
    ).scalars().all()
    if not rows:
        return None
    if len(rows) > 1:
        raise PcsError(
            f"工作区挂了多个项目（workspace_id={workspace.workspace_id}）",
            code="WORKSPACE_PROJECT_AMBIGUOUS",
            status=409,
        )
    return rows[0]


async def require_workspace_access_or_404(
    session: AsyncSession,
    *,
    workspace: Workspace,
    user_id: uuid.UUID,
    actor_roles: list[str] | None = None,
) -> Project | None:
    """无权访问该工作区 ⇒ ⇒ **404**（与「不存在」**逐字同形**）。

    ⇒ ⇒ **返回该工作区实际挂的项目**（`None` = PERSONAL 无项目）
    ⇒ ⇒ 调用方（写入类端点）**拿它做一致性判定与落库** ⇒ ⇒ 不用再查一次。

    ## 口径（**人裁决 2026-11-18 · TODO-169** · `CONCEPTS.md` §Workspaces）

    > **A FORMAL workspace belongs to exactly one project; a workspace that
    > belongs to no project is PERSONAL.**

    ⇒ ⇒ ⇒ **两类工作区，两种授权**：

    | 工作区 | 谁能访问 |
    |---|---|
    | **有项目**（FORMAL） | 对该项目**有 `user_projects` 授权行**的人 |
    | **无项目**（PERSONAL） | **owner 本人** |

    ⇒ ⇒ 「登录」是**下限**，**不是**授权 ⇒ ⇒ 一个登录用户对别人的
    PERSONAL 工作区**同样无权**。

    ## 为什么是 404 而不是 403

    ⇒ ⇒ 403 会泄露「这个工作区**存在**」⇒ ⇒ 本仓的规矩是
    **「无权 ≡ 不存在 ⇒ ⇒ 逐字同形」** ⇒ ⇒ ⇒ 这里抛的
    `WorkspaceNotFoundError` 与 `get_workspace` 取不到行时抛的是**同一个**
    ⇒ ⇒ ⇒ 响应**逐字相同**（`code` 与 `message` 都一样）。

    ## SYSTEM_ADMIN

    ⇒ ⇒ 全局 bypass（与 `check_project_access_or_404` 同口径）⇒ ⇒
    **运维/测试用** ⇒ ⇒ 生产上应通过 `POST /user-projects/grant` 显式授权。
    """
    from app.services.exceptions import WorkspaceNotFoundError
    from app.services.user_project_service import UserProjectService

    # ⚠️ **先解析项目**（即使 admin 也要）⇒ ⇒ 调用方拿到的返回值一致。
    project = await resolve_workspace_project(session, workspace)
    if actor_roles and "SYSTEM_ADMIN" in actor_roles:
        return project  # SYSTEM_ADMIN 全局访问权（与 API 层那份同口径）
    if project is not None:
        has_access = await UserProjectService.check_user_project_access(
            session, user_id=user_id, project_id=project.project_id
        )
    else:
        # PERSONAL（无项目）⇒ ⇒ 只认 owner 本人
        has_access = workspace.owner_id == user_id
    if not has_access:
        raise WorkspaceNotFoundError(
            f"workspace_id={workspace.workspace_id} not found",
            details={"workspace_id": str(workspace.workspace_id)},
        )
    return project
