"""工作流家族的 **4xx 响应声明**（TODO-096）。

## 为什么需要它

FastAPI 自动给「有参数或有请求体」的端点加一条 422 ⇒ 引用
`components.schemas.HTTPValidationError`（`{detail: ValidationError[]}`）。
**但本仓的运行时不是这样** ⇒ `app/api/v1/_exception_handlers.py` 注册的异常处理器渲染的是
**统一错误信封** `ErrorResponse` = `{code, message, detail, trace_id}`
⇒ ⇒ ⇒ 契约里那条 422 描述的**响应体形状与实际返回的不是同一个**。

⇒ ⇒ ⇒ 本模块把工作流家族的端点**显式**声明成 `ErrorResponse`
⇒ ⇒ ⇒ 契约消费者能直接看到「错误长什么样 + 有哪些业务码」。

## 为什么是**一个家族**一起做

TODO-096 的原话：「族群一致（全部 workflow 端点都这样）⇒ 要做就整族做」
⇒ ⇒ ⇒ 半做（只给三个端点加）⇒ 契约里会出现「有的端点有、有的没有」
⇒ ⇒ ⇒ 比**全都没有**更难读 ⇒ ⇒ ⇒ 所以**整族一起**。

## 状态码从哪来（**不是**拍的）

工作流家族（记录审批 + 交付物签署 + 签署矩阵）的 service 层实际抛出的状态码：

- **400**（`deliverable_service` 4 处）：
  `PROXY_ATTACHMENT_MISSING` · `NUMBERING_TEMPLATE_INVALID`
- **403**（`deliverable_service` 3 处 · 角色门）：
  `SIGN_STEP_SELF_CHECK_FORBIDDEN` · `SIGN_STEP_ROLE_MISMATCH`
- **404**（`deliverable_service` 5 处 · `signature_matrix_service` 1 处）：
  `DELIVERABLE_NOT_FOUND` · `SIGNATURE_MATRIX_NOT_FOUND`
- **409**（`deliverable_service` 6 处 · `signature_matrix_service` 3 处）：
  `SIGN_STEP_OUT_OF_ORDER` · `SIGNATURE_MATRIX_NAME_CONFLICT`
- **422**（`signature_matrix_service` 6 处 · 框架校验）：
  `SIGNATURE_MATRIX_INVALID` · `VALIDATION_ERROR`

**401**（未认证）来自全局的 `current_actor` 依赖 ⇒ 家族内**每个**端点都可能。

⚠️ **家族内**声明同一组状态码 ⇒ 是「这个端点**可能**返回这些」的**上界**
⇒ ⇒ ⇒ 不是「每个端点都会返回每一个」⇒ ⇒ ⇒ 契约读者按「可能」理解即可。
（要**逐端点精确**到每个状态码 ⇒ 需要追 service 层的调用图 ⇒ 成本远大于收益
⇒ ⇒ ⇒ **不做**。）

## ⚠️ 边界

**全局**的 422 描述错误（**315 个端点**）**不在本条范围内** ⇒ 那是独立的一批
（`TODOS.md` TODO-229）⇒ ⇒ ⇒ 本模块只覆盖**工作流家族**。
"""

from __future__ import annotations

from typing import Any

from app.core.errors import ErrorResponse
from app.core.errors import PcsError as CorePcsError

#: API 层**唯一的**「异常 → 错误信封」转换（批 L · TODO-262）。
#:
#: ⚠️ **为什么收敛到一份**（此前 `app/api/v1/` 下有 **16 份** `_to_http` 副本）：
#: 每份都写成 `message=str(err)` ⇒ ⇒ ⇒ 而 **core 风格**
#: `PcsError(code=..., message=...)` 的 `Exception.args` **是空的**
#: ⇒ ⇒ ⇒ `str(err)` = **""** ⇒ ⇒ ⇒ 用户只拿到空消息
#: ⇒ ⇒ ⇒ **闸拦住了，却不告诉用户为什么拦**（bug-2308）。
#:
#: ⇒ ⇒ ⇒ 现在：**一份**实现 + 16 个路由 `import to_http_error as _to_http`
#: ⇒ ⇒ ⇒ **一处改 ⇒ 全网生效**（以后改默认码/消息策略只改这里）。
#:
#: ⚠️ **消息取值顺序**：`err.message`（`PcsError` 的**权威字段**）**先**，
#: `str(err)` **后**（回落给非 `PcsError` 的普通异常）。
#: ⚠️ `PcsError.__str__` 也已改成回落 `self.message`（双保险 ⇒ 新写的
#: `message=str(err)` 也不会再抹掉消息）。
DEFAULT_ERROR_CODE = "PCS_ERROR"
DEFAULT_ERROR_STATUS = 422


def to_http_error(
    err: Exception,
    *,
    default_code: str = DEFAULT_ERROR_CODE,
    default_status: int = DEFAULT_ERROR_STATUS,
) -> CorePcsError:
    """异常 → 统一错误信封（`CorePcsError`，由全局 handler 渲染）。

    Args:
        err: 任意异常（`PcsError` 或普通异常）。
        default_code: 异常**没有** `code` 属性时的兜底业务码。
        default_status: 异常**没有** `status` 属性时的兜底 HTTP 状态码。

    Returns:
        `CorePcsError`（**已是 `PcsError` 的原样返回** ⇒ 不丢 detail/status）。
    """
    if isinstance(err, CorePcsError):
        return err
    code = getattr(err, "code", default_code)
    status = getattr(err, "status", default_status)
    message = getattr(err, "message", None) or str(err)
    details = getattr(err, "details", None) or None
    return CorePcsError(code=code, message=message, status=status, detail=details)

#: 工作流家族端点的 4xx 响应声明（直接传给 `@router.<method>(responses=...)`）。
#:
#: ⚠️ **`422` 刻意声明成 `ErrorResponse`**（不是 FastAPI 默认的
#: `HTTPValidationError`）⇒ ⇒ ⇒ 因为**运行时**返回的就是这个信封
#: ⇒ ⇒ ⇒ 声明它比声明 FastAPI 的默认形状**更准确**。
WORKFLOW_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {
        "model": ErrorResponse,
        "description": "请求语义错误（如附件缺失 / 编号模板非法）",
    },
    401: {
        "model": ErrorResponse,
        "description": "未认证（令牌缺失或无效）",
    },
    403: {
        "model": ErrorResponse,
        "description": "角色无权 / 自审禁止（`SIGN_STEP_SELF_CHECK_FORBIDDEN` 等）",
    },
    404: {
        "model": ErrorResponse,
        "description": "对象不存在（交付物 / 签署矩阵 / 步骤）—— 与「无权」**同形**",
    },
    409: {
        "model": ErrorResponse,
        "description": "状态冲突（签署顺序错 / 矩阵名称冲突 / 非法状态转移）",
    },
    422: {
        "model": ErrorResponse,
        "description": "校验失败或业务前置条件不满足（`VALIDATION_ERROR` 等）",
    },
}
