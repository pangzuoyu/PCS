"""ADMIN 用户管理的**写入层**（SPEC P9A-ADM-002，ADR-0046 §⑤）。

放在 service 而不是 API 路由里，是 ADR-0047 §① 的 🔒 约束：
观测/审计写入必须在 service 层。AD 同步任务将来也会调 `disable_user()` ——
若写死在路由里，那条 cron 驱动的路径就会**系统性隐形且不报错**。
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.enums import AuditAction, UserStatus
from app.models.project import User


async def list_users(db: AsyncSession) -> list[dict[str, Any]]:
    """按 username 排序返回全部用户（`P9A-ADM-001`）。

    排序固定：ADMIN 列表没有分页时，顺序必须是确定的 ——
    否则每次刷新行序跳动，无法对比 disable 前后的状态。
    """
    rows = (
        await db.execute(select(User).order_by(User.username))
    ).scalars().all()
    return [
        {
            "user_id": u.user_id,
            "username": u.username,
            "display_name": u.display_name,
            "email": u.email,
            "department": u.department,
            "roles": list(u.roles or []),
            "status": u.status,
            "token_version": u.token_version,
            "last_login_at": u.last_login_at,
        }
        for u in rows
    ]


async def disable_user(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    actor_username: str,
) -> dict[str, Any]:
    """停用一个用户：同事务 `status=DISABLED` + `token_version += 1` + 审计。

    三个动作必须**同一个事务**：分开提交会出现「已停用但 tv 没涨」的窗口，
    那个窗口里用户手里的 refresh 仍能换成新 access —— 停用看起来做了，实际没生效。

    Returns:
        停用后的用户摘要。

    Raises:
        PcsError: 404 —— 用户不存在。
    """
    user = await db.get(User, user_id)
    if user is None:
        raise PcsError(code="USER_NOT_FOUND", message=f"no such user: {user_id}", status=404)

    from app.services.audit_service import AuditService

    user.status = UserStatus.DISABLED.value
    user.token_version += 1
    await AuditService(db).write(
        action=AuditAction.USER_DISABLED,
        resource_type="USER",
        resource_id=user.user_id,
        user_id=actor_user_id,
        detail={
            "username": user.username,
            "actor_username": actor_username,
            "token_version": user.token_version,
        },
    )
    await db.commit()
    return {
        "user_id": user.user_id,
        "username": user.username,
        "status": user.status,
        "token_version": user.token_version,
    }


async def set_user_roles(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    role: str,
    actor_user_id: uuid.UUID,
    actor_username: str,
) -> dict[str, Any]:
    """改一个用户的**全局角色**：同事务 `roles=[role]` + `token_version += 1` + 审计。

    与 `disable_user` 同形状（ADR-0046 §⑤）：三个动作必须**同一个事务** ——
    分开提交会出现「角色改了但 tv 没涨」的窗口，窗口里用户手里的 refresh
    仍能按旧角色换出新 access。

    ## ⚠️ **单值**，不是列表

    既有两条写入路径（`ad_sync._apply` / `token_issuer._write_real_role`）
    都写 `roles=[role]`（单元素）⇒ JWT 的 `role` claim 也是单值
    ⇒ 收 list 会造出「claim 里放哪个」的第二个真相源。

    ## ⚠️ **会被覆盖**（已接受 · 非缺陷）

    真实登录走 `token_issuer._write_real_role` ⇒ **无条件覆盖** `roles=[role]`
    ⇒ 下次 LDAP 登录即回到目录角色。AD 全量同步在**组映射不到角色**时
    **保留**手工值（`ad_sync._apply` 的 `None` 语义）。
    ⇒ 本端点是「临时纠错 / 临时授权」，**不是**永久角色来源。

    ## ⚠️ **改角色 ≠ 立刻改权限**

    `users.roles` **不参与请求期鉴权**（`current_actor` 读 JWT 的 `role`
    claim）⇒ 在手 access token 仍按旧角色通过（ADR-0046 §④）。
    `token_version += 1` 只让存量 refresh 全部 401 ⇒ 用户必须 refresh
    ⇒ 而 refresh 已改成**查库取角色**（批 A1）⇒ 新 access 才是新角色。
    """
    user = await db.get(User, user_id)
    if user is None:
        raise PcsError(code="USER_NOT_FOUND", message=f"no such user: {user_id}", status=404)

    from app.services.audit_service import AuditService

    old_roles = list(user.roles or [])
    user.roles = [role]
    user.token_version += 1
    await AuditService(db).write(
        action=AuditAction.USER_ROLE_UPDATED,
        resource_type="USER",
        resource_id=user.user_id,
        user_id=actor_user_id,
        detail={
            "username": user.username,
            "actor_username": actor_username,
            "old_role": old_roles[0] if old_roles else None,
            "new_role": role,
            "token_version": user.token_version,
        },
    )
    await db.commit()
    return {
        "user_id": user.user_id,
        "username": user.username,
        "roles": list(user.roles),
        "token_version": user.token_version,
    }
