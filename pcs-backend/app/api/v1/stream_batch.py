"""批量「提交校对」的端点（P9B-3b）。

⚠️ **路径为什么是 `/streams/batch-submit`**（用户 2026-11-03 裁决）：本路径
**两段**，与三段的 `POST /streams/{stream_id}/submit` **不可能抢路由** ⇒
不需要任何路由顺序技巧。
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.errors import ErrorResponse
from app.db.session import get_db
from app.schemas.stream_batch import (
    StreamBatchSubmitRequest,
    StreamBatchSubmitResponse,
)
from app.services.stream_batch_service import SIM_STREAM_NOT_FOUND, submit_batch

router = APIRouter()


@router.post(
    "/streams/batch-submit",
    status_code=207,
    response_model=StreamBatchSubmitResponse,
    summary="批量提交校对（DRAFT → IN_APPROVAL；207 Multi-Status / 404 not-found）",
    # ⚠️ **只登记描述、不登记 model**：仓里**没有**通用错误信封 schema
    #    （只有 `ConflictEnvelope`，是 409 专用的）⇒ 登记 model 要新造一个
    #    ⇒ 那是 TODO-096 的活。本端点先用 `description` 把错误码写清楚。
    responses={
        403: {"description": "角色无权（需 DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN）"},
        404: {
            "description": (
                "批次里有「不存在 / 跨项目」的条目 —— 与单对象端点**同口径**"
                "（响应体仍是批次结果：succeeded / failed 两张清单）"
            ),
            # ⚠️ **404 的体就是批次结果**（不是错误信封）⇒ ⇒ ⇒ 登记 model
            # ⇒ ⇒ ⇒ 契约生成器拿得到 404 体 ⇒ ⇒ ⇒ mock 与真后端**形状可校验**。
            # ⚠️ **但 404 有**两种**运行体**（`TODO-300` #7）：批次结果（跨项目条目）
            #    与**统一错误信封**（请求体非法 ⇒ 框架级 404）⇒ ⇒ ⇒ 声明成**并集**
            #    ⇒ ⇒ ⇒ 契约里两种形状都能查到（前端生成器给两种都出类型）。
            "model": StreamBatchSubmitResponse | ErrorResponse,
        },
        422: {"description": "超过批次上限 —— SIM_STREAM_BATCH_LIMIT_EXCEEDED"},
    },
)
async def batch_submit_streams(
    req: StreamBatchSubmitRequest,
    response: Response,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamBatchSubmitResponse:
    """批量提交校对。

    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与单条端点同口径）。

    ⚠️ **207 Multi-Status**：一条失败**不回滚**其它条 ⇒ 成功与失败**分两张清单**
    返回（`succeeded` / `failed`）。⚠️ 207 是 **2xx** ⇒ 客户端**不会**自动
    抛异常 ⇒ 必须自己看 `failed`。

    ⚠️ **整体状态码 = 404**（当批次里有「不存在 / 跨项目」条目时）——
    **口径归一**（人裁 2026-12-14 §5）：批量层与单对象层**同一条规则**
    ⇒ 「不存在 = 无权 = 404」⇒ ⇒ ⇒ 枚举不出那个 id 是否存在。

    ⚠️ **响应体不变**（仍是批次结果）⇒ 部分成功的成果**不丢**
    ⇒ ⇒ ⇒ 客户端**必须从响应体**读清单（不能只看状态码）。
    """
    # ⚠️ **角色名曾有拼写错误**（F4-PRE · TODO-188 同族 · 2026-11-23）：
    # 写的是 `PROCESS_CONTROLLOR`（多一个 O）⇒ ⇒ 真角色 `PROCESS_CONTROLLER`
    # **永远匹配不上** ⇒ ⇒ 合法用户被 403 ⇒ ⇒ 而文档/契约里写的是
    # `PROCESS_CONTROLLOR` ⇒ ⇒ 这是**笔误**，不是有意收紧 ⇒ ⇒ 已订正。
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")

    # ⚠️ service 抛的 `PcsError`（如超限 422）**不用**在这里转 —— 全局
    # handler（`app/api/v1/_exception_handlers.py::install_exception_handlers`）已经把它
    # 渲染成统一信封 `{code, message, detail, trace_id}` ⇒ 在这里 try/except
    # 再 raise 只是把同一个异常抛两遍。
    result = await submit_batch(
        db,
        req.stream_ids,
        actor_user_id=user.user_id,
        actor_role=user.role,
        # ⚠️ `actor_roles` 是项目守卫的 SYSTEM_ADMIN bypass（与单条端点同口径）
        actor_roles=list(user.roles),
        dry_run=req.dry_run,
    )

    # ⚠️⚠️ **口径归一**（人裁 2026-12-14 §5）：批次里有「不存在 / 跨项目」的条目
    # ⇒ ⇒ ⇒ 整体状态码 **404**（与单对象端点**同一条规则**）
    # ⇒ ⇒ ⇒ 跨项目与真不存在**同码**（`SIM_STREAM_NOT_FOUND`）⇒ ⇒ ⇒
    # 整体状态码也**天然同形** ⇒ ⇒ ⇒ 枚举不出那个 id 是否存在。
    #
    # ⚠️ **响应体不变** ⇒ 部分成功的成果不丢 ⇒ ⇒ ⇒ 客户端要**从响应体**读清单。
    if any(item.reason == SIM_STREAM_NOT_FOUND for item in result.failed):
        # ⚠️ 写法**与 `equip_list.py` 同款**（`status.HTTP_404_NOT_FOUND`）——
        # ⇒ ⇒ ⇒ 同一批里两种 404 写法（字面量 vs 常量）已消除（评审 MINOR · M-1）。
        response.status_code = status.HTTP_404_NOT_FOUND
    return result
