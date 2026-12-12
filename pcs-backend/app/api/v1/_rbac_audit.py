"""RBAC 拒绝事件的**审计写入** + **per-IP 滑动窗口限流**（F-P3-001 #5）。

## 为什么从 `core` 搬到这里（批 A3-3 · T3-a）

这三个函数要做的事（写 `audit_logs` · 建会话 · 滑动窗口）**全是 I/O**
⇒ ⇒ ⇒ 按「**带行为的类留 services · 纯数据下沉 core/schemas**」那条口径
⇒ ⇒ ⇒ 它们**不属于 `core`**（`core` 是零依赖叶子层）。

⇒ ⇒ ⇒ 留在 `core/errors.py` ⇒ `core → services` / `core → db` 两条边
⇒ ⇒ ⇒ 只能靠守卫的 **allowlist** 撑着 ⇒ ⇒ ⇒ 那是「分层不受管」的形状。

⇒ ⇒ ⇒ 搬到这里 ⇒ `core` **零向上依赖** ⇒ ⇒ ⇒ allowlist **整个删除**
⇒ ⇒ ⇒ 「`core` 是最底层」这条规则**从「例外清单撑着」变成「真禁」**。

⚠️ **行为不许变**（搬家不是重写）⇒ ⇒ ⇒ 阈值、审计字段、车道隔离早退
**逐字保留** ⇒ ⇒ ⇒ 回归由 `tests/test_rbac_audit.py` 钉住。

## 三件事

1. `audit_target_is_lane()` —— pytest 下**该不该写**审计行的判据
   （**真实连接**判据，不是环境变量）。
2. `write_rbac_audit_row()` —— 写一条 `RBAC_DENIED` 审计行（独立 session · best-effort）。
3. `record_rbac_denial()` —— 限流 + 记事件 ⇒ 返回「是否已超限」（超限 ⇒ 调用方回 429）。
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

from fastapi import Request

logger = logging.getLogger(__name__)

#: F-P3-001 #5: RBAC 拒绝限流参数（checklist 锁定 >5/min; 生产按需改 cfg）
RBAC_DENIED_LIMIT = 5
RBAC_DENIED_WINDOW_S = 60.0


async def audit_target_is_lane() -> bool:
    """pytest 下：审计行**只**写「车道隔离上下文」（P10-B 评审 #10）。

    ⚠️ **判据 = 真实连接**（`current_database()` + `current_schema()`）
    ⇒ ⇒ **不是** `PCS_E2E_LANE`（那只是个环境变量 ⇒ 谁都能设 ⇒ 不可信）。

    ⚠️ **先做 URL 预筛** —— 单测车道的全局 factory 指**开发库** ⇒ ⇒ 直接
    连库去问「我在哪个库」会把**单测**连到开发库 ⇒ ⇒ 先用 URL 拒掉
    非白名单库（**连都不连**）⇒ 真判据在连上之后。

    ⚠️ **任一步失败 ⇒ 当作「不是车道」⇒ 不写**（fail-closed）。
    """
    try:
        from app.core.db_guard import (
            ALLOWED_LANE_DATABASES,
            db_name_from_url,
            factory_database_url,
            is_isolated_lane_context,
        )
        from app.db.session import get_async_session_factory

        factory = get_async_session_factory()
        url = factory_database_url(factory)
        if url is None or db_name_from_url(url) not in ALLOWED_LANE_DATABASES:
            return False
        async with factory() as session:
            return await is_isolated_lane_context(session)
    except Exception:  # noqa: BLE001 — 判据失败 ⇒ 不写（不阻断错误响应）
        logger.warning("RBAC_DENIED 审计目标判定失败 ⇒ 不写审计行", exc_info=True)
        return False


async def write_rbac_audit_row(
    user_id: uuid.UUID | None, detail: dict[str, Any]
) -> None:
    """写一条 RBAC_DENIED audit_logs 行（独立 session, best-effort）.

    - **非 pytest ⇒ 一律写**（生产行为不变）
    - **pytest ⇒ 只在「车道隔离上下文」写**（白名单库 + 隔离 schema）
      ⇒ 理由：早退是为了「防测试写真实 DB」⇒ ⇒ 而车道的库**已经是隔离
      schema** ⇒ ⇒ 这条早退在车道里**没有理由** ⇒ ⇒ 不写 ⇒ 「越权 ⇒
      留痕」这条合规语义在车道里是**空跑**（P10-B 评审 #10）
    - 失败仅 log warning, 不影响错误响应本身
    """
    if os.environ.get("PYTEST_CURRENT_TEST") and not await audit_target_is_lane():
        return
    try:
        from app.db.session import get_async_session_factory
        from app.services.audit_service import AuditService

        factory = get_async_session_factory()
        async with factory() as session:
            await AuditService(session).write(
                # str 而非 AuditAction 枚举: 本模块在 api 层，
                # 但仍用 str 以保持审计 action 形状不变
                # (AuditService.write 接受 AuditAction | str)
                action="RBAC_DENIED",
                resource_type="AUTHZ",
                resource_id=None,
                user_id=user_id,
                detail=detail,
            )
            await session.commit()
    except Exception:  # noqa: BLE001 — audit 失败不阻断错误响应
        logger.warning("RBAC_DENIED audit write failed", exc_info=True)


def best_effort_user_id(request: Request) -> uuid.UUID | None:
    """从 Authorization Bearer best-effort 解 user_id（无/坏 token → None）."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    try:
        from app.core.security import decode_token

        payload = decode_token(auth[len("Bearer "):])
        sub = payload.get("sub", "")
        raw = payload.get("user_id")
        return uuid.UUID(str(raw)) if raw else uuid.uuid5(uuid.NAMESPACE_DNS, sub)
    except Exception:  # noqa: BLE001 — 坏 token 视为匿名
        return None


async def record_rbac_denial(request: Request, *, status: int, code: str) -> bool:
    """F-P3-001 #5: 记 RBAC 拒绝事件 + per-IP 滑动窗口限流.

    Returns:
        True → 已超限, 调用方应回 429; False → 正常回原 401/403.
    """
    from app.services._sliding_window_rate_limit import check_rate_limit

    # ASGITransport 下 request.client 可能为 None; 反代部署建议信任
    # X-Forwarded-For (当前直连部署用 client.host)
    ip = request.client.host if request.client else "unknown"
    allowed = await check_rate_limit(
        f"rbac_denied:{ip}", RBAC_DENIED_LIMIT, RBAC_DENIED_WINDOW_S
    )
    detail = {
        "path": request.url.path,
        "method": request.method,
        "ip": ip,
        "status": status,
        "code": code,
        "rate_limited": not allowed,
    }
    await write_rbac_audit_row(best_effort_user_id(request), detail)
    return not allowed


__all__ = [
    "RBAC_DENIED_LIMIT",
    "RBAC_DENIED_WINDOW_S",
    "audit_target_is_lane",
    "best_effort_user_id",
    "record_rbac_denial",
    "write_rbac_audit_row",
]
