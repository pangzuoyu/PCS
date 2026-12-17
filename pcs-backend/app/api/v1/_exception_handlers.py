"""全局异常处理器注册（`install_exception_handlers`）。

## 为什么从 `core/errors.py` 搬到这里（批 A3-3 · T3-a）

异常处理器要做两件**带 I/O** 的事：

- **RBAC 拒绝 ⇒ 写审计行**（`app/services/rbac_audit.py` ⇒ 写 `audit_logs`）
- **RBAC 拒绝 ⇒ per-IP 限流**（`app/services/_sliding_window_rate_limit.py`）

⇒ ⇒ ⇒ 它**不是纯数据** ⇒ ⇒ ⇒ 按分层口径**不属于 `core`**（零依赖叶子层）
⇒ ⇒ ⇒ 留在 `core` ⇒ `core → services` / `core → db` 两条边 ⇒ ⇒ ⇒ 只能靠
守卫的 **allowlist** 撑着 ⇒ ⇒ ⇒ 搬到 api 层 ⇒ ⇒ ⇒ `core` **零向上依赖**
⇒ ⇒ ⇒ allowlist **整个删除**（`tests/architecture/test_imports.py`）。

⚠️ **行为不许变**（搬家不是重写）⇒ ⇒ ⇒ 5 类 handler 的**匹配顺序**、
**信封形状**、**状态码**、**429 限流分支** **逐字保留**
⇒ ⇒ ⇒ 回归由 `tests/test_errors.py` + `tests/test_rbac_audit.py` 钉住。

## `core/errors.py` 留下什么

`PcsError`（全仓唯一的异常类 · TODO-089）· `ErrorResponse`（信封模型）·
`_truncate_deep`（422 回显截断 · 纯函数）⇒ ⇒ ⇒ **`core` 仍是叶子层**。
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.services.rbac_audit import record_rbac_denial
from app.core.ai_errors import AINotImplementedError
from app.core.errors import ErrorResponse, PcsError, _truncate_deep


def install_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器，统一错误响应信封（ErrorResponse）。

    注册 4 类 handler（按优先级匹配）：
    1. `PcsError`：**业务异常**（core / service 两种风格同一个类，TODO-089）
    2. `StarletteHTTPException`：HTTP 异常（status 取 exc.status_code）
    3. `RequestValidationError`：Pydantic 422 校验失败（VALIDATION_ERROR 信封）
    4. `Exception`：兜底 500（INTERNAL_ERROR 信封，不泄漏内部细节）

    所有响应均经 `ErrorResponse` 信封序列化（code/message/detail/trace_id）。
    """
    @app.exception_handler(PcsError)
    async def _pcs(request: Request, exc: PcsError) -> JSONResponse:
        # F-P3-001 #5: 认证/授权类 401/403 → audit + per-IP 限流 (>5/min → 429)
        if exc.status in (401, 403):
            if await record_rbac_denial(request, status=exc.status, code=exc.code):
                return JSONResponse(
                    status_code=429,
                    content=ErrorResponse(
                        code="RBAC_RATE_LIMITED",
                        message="too many denied requests, retry later",
                        detail=None,
                        trace_id=getattr(request.state, "trace_id", ""),
                    ).model_dump(),
                )
        return JSONResponse(
            status_code=exc.status,
            content=ErrorResponse(
                code=exc.code,
                message=exc.message,
                detail=exc.detail,
                trace_id=getattr(request.state, "trace_id", ""),
            ).model_dump(),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        # F-P3-001 #5: require_roles 403 等 HTTP 拒绝 → audit + per-IP 限流
        if exc.status_code in (401, 403):
            if await record_rbac_denial(
                request, status=exc.status_code, code=f"HTTP_{exc.status_code}"
            ):
                return JSONResponse(
                    status_code=429,
                    content=ErrorResponse(
                        code="RBAC_RATE_LIMITED",
                        message="too many denied requests, retry later",
                        detail=None,
                        trace_id=getattr(request.state, "trace_id", ""),
                    ).model_dump(),
                )
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail),
                detail=None,
                trace_id=getattr(request.state, "trace_id", ""),
            ).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="VALIDATION_ERROR",
                message="request validation failed",
                # ⚠️ **回显前先截断深度**（TODO-151）—— 否则深层 body ⇒
                # ⇒ ⇒ ⇒ `jsonable_encoder` 自己 RecursionError ⇒ ⇒ ⇒ 500
                detail=jsonable_encoder(_truncate_deep(exc.errors())),
                trace_id=getattr(request.state, "trace_id", ""),
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                code="INTERNAL_ERROR",
                message="internal server error",
                detail=None,
                trace_id=getattr(request.state, "trace_id", ""),
            ).model_dump(),
        )

    @app.exception_handler(AINotImplementedError)
    async def _ai_not_implemented(
        request: Request, exc: AINotImplementedError
    ) -> JSONResponse:
        """AI「已预留、未实现」⇒ **501**（不是 404 —— 端点存在，只是没上线）。

        ⚠️ **专用信封**（`{code, message, status, request_id}`）—— 刻意**不**
        复用 `ErrorResponse`：
        - 改 `ErrorResponse` 会改**所有**端点的错误响应体（契约 + 前端类型全动）；
        - AI 端点要带 `request_id`（调用方拿它去对审计行）⇒ 与 `trace_id` 语义不同
          （`trace_id` 走日志、`request_id` 走 AI 审计；偏离登记 D8）。

        ⚠️ 前端错误解析只读 `code` / `message`（其余字段可选）⇒ 换信封安全。
        """
        request_id = getattr(request.state, "request_id", None) or str(uuid.uuid4())
        return JSONResponse(
            status_code=501,
            content={
                "code": exc.code,
                "message": exc.message,
                "status": "not_implemented",
                "request_id": request_id,
            },
        )


__all__ = ["install_exception_handlers"]
