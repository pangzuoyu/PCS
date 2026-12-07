"""FastAPI 全局异常处理器 + 统一 PcsError 信封。

含 PcsError envelope 结构（code/status/message/detail）+ install_exception_handlers
注册 5 类 handler（PcsError / HTTPException / RequestValidationError / 未捕获 / 404）。

F-P3-001 checklist #5 (Sprint 3b): RBAC 401/403 拒绝事件 audit + per-IP 滑动窗口限流
（复用 F-P2-006 _sliding_window_rate_limit; >5 次/min 同 IP → 429 RBAC_RATE_LIMITED）。
"""

import logging
import os
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.ai_errors import AINotImplementedError

# ⚠️ **全仓只有一个 `PcsError`**（TODO-089）：`app/services/exceptions.py` 里的
#    名字是**本类的别名** ⇒ 这里**不需要**（也不能）再 import service 变体
#    ⇒ 只注册**一个** handler ⇒ core / service 两种抛出方都走同一条渲染路径。

logger = logging.getLogger(__name__)

# F-P3-001 #5: RBAC 拒绝限流参数（checklist 锁定 >5/min; 生产按需改 cfg）
_RBAC_DENIED_LIMIT = 5
_RBAC_DENIED_WINDOW_S = 60.0

#: 422 回显的**嵌套深度上限**（TODO-151 · bug-2161）。
#: ⚠️ FastAPI 在请求体不合法时把**整个非法输入**回显进 422 信封
#: ⇒ ⇒ ⇒ `jsonable_encoder` 对 ~1000 层嵌套**自己**就 `RecursionError`
#: ⇒ ⇒ ⇒ 异常**逃出 app** ⇒ ⇒ ⇒ 客户端拿到 **500**（而不是 422）。
#: ⇒ ⇒ ⇒ 修法 = **回显前先截断深度**（不是改编码器 ⇒ ⇒ ⇒ 那是全局行为）。
_VALIDATION_ECHO_MAX_DEPTH = 8


def _truncate_deep(
    value: Any, *, max_depth: int = _VALIDATION_ECHO_MAX_DEPTH, _depth: int = 0
) -> Any:
    """把**深层嵌套**的值截断成占位符 ⇒ ⇒ ⇒ 编码器不会再 RecursionError。

    ⚠️ **只截深度，不改内容** ⇒ ⇒ ⇒ 校验错误的位置/类型/消息**原样保留**
    ⇒ ⇒ ⇒ 只丢掉「非法输入**长什么样**」的深层部分（那部分对客户端无用，
    但对**编码器**是致命的）。

    ⚠️ 递归**有界**（`max_depth`）⇒ ⇒ ⇒ 本函数自己也不会 RecursionError。
    """
    if _depth >= max_depth:
        return "<truncated: too deep>"
    if isinstance(value, dict):
        return {
            k: _truncate_deep(v, max_depth=max_depth, _depth=_depth + 1)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [
            _truncate_deep(v, max_depth=max_depth, _depth=_depth + 1) for v in value
        ]
    return value


async def _audit_target_is_lane() -> bool:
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


async def _write_rbac_audit_row(
    user_id: uuid.UUID | None, detail: dict[str, Any]
) -> None:
    """写一条 RBAC_DENIED audit_logs 行（独立 session, best-effort）.

    - 懒导入避免 core → services/models 循环依赖
    - **非 pytest ⇒ 一律写**（生产行为不变）
    - **pytest ⇒ 只在「车道隔离上下文」写**（白名单库 + 隔离 schema）
      ⇒ 理由：早退是为了「防测试写真实 DB」⇒ ⇒ 而车道的库**已经是隔离
      schema** ⇒ ⇒ 这条早退在车道里**没有理由** ⇒ ⇒ 不写 ⇒ 「越权 ⇒
      留痕」这条合规语义在车道里是**空跑**（P10-B 评审 #10）
    - 失败仅 log warning, 不影响错误响应本身
    """
    if os.environ.get("PYTEST_CURRENT_TEST") and not await _audit_target_is_lane():
        return
    try:
        from app.db.session import get_async_session_factory
        from app.services.audit_service import AuditService

        factory = get_async_session_factory()
        async with factory() as session:
            await AuditService(session).write(
                # str 而非 AuditAction 枚举: core 层禁止 import models
                # (architecture test); AuditService.write 接受 AuditAction | str
                action="RBAC_DENIED",
                resource_type="AUTHZ",
                resource_id=None,
                user_id=user_id,
                detail=detail,
            )
            await session.commit()
    except Exception:  # noqa: BLE001 — audit 失败不阻断错误响应
        logger.warning("RBAC_DENIED audit write failed", exc_info=True)


def _best_effort_user_id(request: Request) -> uuid.UUID | None:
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


async def _record_rbac_denial(request: Request, *, status: int, code: str) -> bool:
    """F-P3-001 #5: 记 RBAC 拒绝事件 + per-IP 滑动窗口限流.

    Returns:
        True → 已超限, 调用方应回 429; False → 正常回原 401/403.
    """
    from app.services._sliding_window_rate_limit import check_rate_limit

    # ASGITransport 下 request.client 可能为 None; 反代部署建议信任
    # X-Forwarded-For (当前直连部署用 client.host)
    ip = request.client.host if request.client else "unknown"
    allowed = await check_rate_limit(
        f"rbac_denied:{ip}", _RBAC_DENIED_LIMIT, _RBAC_DENIED_WINDOW_S
    )
    detail = {
        "path": request.url.path,
        "method": request.method,
        "ip": ip,
        "status": status,
        "code": code,
        "rate_limited": not allowed,
    }
    await _write_rbac_audit_row(_best_effort_user_id(request), detail)
    return not allowed


class PcsError(Exception):
    """PCS 业务异常（**全仓唯一**的 `PcsError`，TODO-089）。

    业务：service 层抛出 PcsError，install_exception_handlers 兜底转 4xx/5xx JSON；
    code 大写蛇形命名 + status HTTP code + detail 可选 dict（结构化错误数据）。

    ## 为什么曾经有**两个**同名类（已合并）

    仓里曾有 `app/core/errors.py::PcsError` 与 `app/services/exceptions.py::PcsError`
    两个**互不继承**的同名类 ⇒ 写 `except PcsError` 时**捕不到另一个** ⇒ 跨模块
    的业务错误**静默变成 500**（bug-2079）。

    ⇒ TODO-080 先让 service 变体**继承** core 变体（方向对，但仍有两个类）；
    ⇒ **本条把两个名字收敛到**同一个类** ⇒ `app/services/exceptions.py::PcsError`
    现在是本类的**别名** ⇒ 无论 `except` 哪一个，**捕得到全部**。

    ## 两种调用风格（历史遗留 ⇒ 都得支持）

    - **service 风格**：`PcsError("消息", code="X", status=404, details={...})`
      ⇒ status 缺省 = **类属性**（422 / 子类自己的）
    - **core 风格**：`PcsError("X", "消息", 404, {...})`
      或 `PcsError(code="X", message="消息")`
      ⇒ status 缺省 = **400**（历史 core 变体的缺省）

    ⇒ 判定规则：**≥2 个位置参数** ⇒ core 风格；**1 个位置参数** ⇒ service 风格
    （core 风格至少要 code + message 两个）；**全关键字且 code+message 都在** ⇒
    core 风格。

    ## status 缺省的**优先级**（子类自己定的永远最优先）

    1. 显式传入的 `status`；
    2. **子类自己声明的** `status` 类属性（`WorkspaceNotFoundError` → 404 …）；
    3. core 风格 → **400**（历史 core 变体）；service 风格 → **422**。
    """

    code: str = "PCS_ERROR"
    status: int = 422

    def __init__(
        self,
        *args: Any,
        code: str | None = None,
        message: str | None = None,
        status: int | None = None,
        detail: Any = None,
        details: dict[str, Any] | None = None,
    ):
        """构造 PCS 业务异常（接受 service / core **两种**调用风格）。"""
        core_style = False
        if len(args) >= 2:
            # core 风格：PcsError(code, message[, status[, detail]])
            core_style = True
            if code is None:
                code = args[0]
            if message is None:
                message = args[1]
            if status is None and len(args) > 2:
                status = args[2]
            if detail is None and len(args) > 3:
                detail = args[3]
        elif len(args) == 1:
            # service 风格：PcsError(message, ...)
            if message is None:
                message = args[0]
        elif code is not None and message is not None:
            core_style = True

        if code is None:
            code = type(self).code
        if status is None:
            status = self._default_status(core_style)
        if details is None and isinstance(detail, dict):
            details = detail
        if detail is None and details is not None:
            detail = details or None

        self.code = code
        self.message = message if message is not None else ""
        self.status = status
        self.detail = detail
        # `details` 是 service 变体的历史字段名（= `detail` 的 dict 形态）
        self.details = details or {}

    def __str__(self) -> str:
        """`str(err)` ⇒ **权威消息**（`self.message`）。

        ⚠️ **为什么必须重写**（批 L · TODO-262）：
        core 风格 `PcsError(code=..., message=...)` **不传位置参数**
        ⇒ ⇒ ⇒ `Exception.args` 是空的 ⇒ ⇒ ⇒ 默认 `str(err)` = **""**
        ⇒ ⇒ ⇒ 任何 `message=str(err)` 的写法都会把消息**抹成空串**
        ⇒ ⇒ ⇒ 用户收到 `{"code": "SIM_IMPORT_BLOCKED", "message": ""}`
        ⇒ ⇒ ⇒ **闸拦住了，却不告诉用户为什么拦**。

        ⇒ 这里让 `str()` 回落 `self.message`（`PcsError` 的权威字段）
        ⇒ ⇒ ⇒ **一处**修 ⇒ 全网（16 个路由的 `_to_http` 副本）**同时止血**
        ⇒ ⇒ ⇒ 不必依赖「每个调用点都记得读 `.message`」。

        ⚠️ service 风格 `PcsError("消息", ...)` ⇒ `self.message` = 同一个消息
        ⇒ ⇒ ⇒ 行为与旧 `str()` **逐字相同**（不破坏既有断言）。
        """
        return self.message or super().__str__()

    @classmethod
    def _default_status(cls, core_style: bool) -> int:
        """status 缺省：子类自己声明的优先，其次按调用风格（core 400 / service 422）。"""
        for klass in cls.__mro__:
            if "status" not in klass.__dict__:
                continue
            # 基类自己声明的 422 只对 service 风格有效 ⇒ core 风格要 400
            if klass is PcsError:
                return 400 if core_style else 422
            return int(klass.__dict__["status"])
        return 400 if core_style else 422


class ErrorResponse(BaseModel):
    """统一错误响应外壳（FastAPI exception handler 序列化输出）。

    业务：code 业务错误码 + message 中文消息 + detail 可选详情 +
    trace_id 链路追踪 ID（X-Trace-ID header 同值，跨服务日志关联）。
    """

    code: str
    message: str
    detail: Any = None
    trace_id: str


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
            if await _record_rbac_denial(request, status=exc.status, code=exc.code):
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
            if await _record_rbac_denial(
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
