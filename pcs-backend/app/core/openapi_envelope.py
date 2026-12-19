"""契约里的 **422 形状**必须与**运行时**一致（TODO-229）。

## 问题

FastAPI 自动给「有参数或有请求体」的端点加一条 422 ⇒ 引用
`components.schemas.HTTPValidationError`（`{detail: ValidationError[]}`）。
**但本仓的运行时不是这样** ⇒ `app/api/v1/_exception_handlers.py` 注册的 `RequestValidationError`
处理器渲染的是**统一错误信封** `ErrorResponse`
（`{code, message, detail, trace_id}`）
⇒ ⇒ ⇒ **契约描述的 422 响应体与实际返回的 422 响应体不是同一个形状**
⇒ ⇒ ⇒ 影响 **315+ 个端点**，而**没有任何一道关卡**会红。

## 修法：**后处理**框架生成的 spec（路线②）

- **路线①「自定义 `APIRoute`」** ⇒ 给路由类加默认 `responses`
  ⇒ ⚠️ 代价：`APIRouter.include_router` 传的是 `route_class_override=type(route)`
  ⇒ ⇒ ⇒ **子路由自己的类说了算** ⇒ ⇒ ⇒ 父 router 的 `route_class` **被忽略**
  ⇒ ⇒ ⇒ ⇒ 得给 **60 多个** `APIRouter(...)` **逐个**加 `route_class=`；
- **路线②「后处理 spec」**（**本实现**）⇒ 包一层 `app.openapi()`
  ⇒ 把 422 换成 `ErrorResponse`
  ⇒ ⇒ ⇒ **一个地方** ⇒ ⇒ ⇒ 判据从**已生成的 spec 自己读**（不用维护端点清单）
  ⇒ ⇒ ⇒ ⇒ **不照抄**框架的元数据参数 ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级不会漂**。

## ⚠️ **为什么本实现不照抄 `FastAPI.openapi()` 的元数据参数**

解法文档里点名的**隐藏代价**：若自己调 `get_openapi(title=…, version=…, routes=…, …)`
⇒ ⇒ ⇒ 就得**照抄 FastAPI 的全部元数据参数**
⇒ ⇒ ⇒ 框架升级时**新增**的参数会**静默丢失** ⇒ ⇒ ⇒ ⇒ 契约悄悄漂
⇒ ⇒ ⇒ ⇒ ⇒ **且没有任何一道关卡会红**。

⇒ ⇒ ⇒ 本实现**不照抄**：直接调用**框架自己的** `app.openapi()`（原始绑定方法）
⇒ ⇒ ⇒ ⇒ **全部元数据参数由框架负责** ⇒ ⇒ ⇒ ⇒ 我们只**后处理 422**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级不会漂**。

⇒ ⇒ ⇒ 守卫（`tests/api/v1/test_openapi_error_envelope.py`）断的是
「**发布出去的 spec == 框架原始 spec + 我们的改写**」
⇒ ⇒ ⇒ ⇒ 任何**额外**的改动（哪怕是无意的）都会红。

## ⚠️ 已知残留（**故意不动**）

`components.schemas` 里**仍然留着** `HTTPValidationError` / `ValidationError`
两个 schema（FastAPI 的 `get_openapi` **无条件**把它们塞进 components）
⇒ ⇒ ⇒ 但**没有任何操作引用它们**了（守卫②反向断言这件事）
⇒ ⇒ ⇒ ⇒ 留着 = 框架的产物、不影响任何端点的描述
⇒ ⇒ ⇒ ⇒ **不删**是因为「只改 422」是本条的**全部**范围
⇒ ⇒ ⇒ ⇒ ⇒ 删 components 属于另一件事（且会破坏守卫④「除 422 外逐字未变」）。
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

#: FastAPI 自动生成的默认 422 引用（**要替换掉的那个**）。
HTTP_VALIDATION_ERROR_REF = "#/components/schemas/HTTPValidationError"

#: 本仓运行时真正返回的 422 形状（`app/core/errors.py::ErrorResponse`）。
ERROR_RESPONSE_REF = "#/components/schemas/ErrorResponse"

#: OpenAPI 里表示「操作」的 method 名（其余键是 `parameters` / `summary` 之类）。
HTTP_METHODS = frozenset(
    {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
)

#: 替换后的 422 描述（**人话** ⇒ 契约读者知道拿到的是什么）。
VALIDATION_422_DESCRIPTION = (
    "请求校验失败（统一错误信封 `ErrorResponse` · `code=VALIDATION_ERROR`）"
)


def _has_input(operation: dict[str, Any]) -> bool:
    """操作**有输入**（请求体或参数）⇒ ⇒ ⇒ 运行时**可能**返回 422。

    ⚠️ **判据从 spec 自己读**（不是端点清单）⇒ ⇒ ⇒ 新增端点**自动**被覆盖
    ⇒ ⇒ ⇒ 也不会「漏一半」。
    """
    return bool(operation.get("requestBody")) or bool(operation.get("parameters"))


def _is_default_validation_response(response: dict[str, Any]) -> bool:
    """这条 422 是不是 **FastAPI 自动生成的那条默认形状**。"""
    content = response.get("content")
    if not isinstance(content, dict):
        return False
    media = content.get("application/json")
    if not isinstance(media, dict):
        return False
    schema = media.get("schema")
    if not isinstance(schema, dict):
        return False
    return schema.get("$ref") == HTTP_VALIDATION_ERROR_REF


def _error_response_422() -> dict[str, Any]:
    """替换用的 422（引用**运行时真正返回的** `ErrorResponse`）。"""
    return {
        "description": VALIDATION_422_DESCRIPTION,
        "content": {"application/json": {"schema": {"$ref": ERROR_RESPONSE_REF}}},
    }


def rewrite_validation_responses(spec: dict[str, Any]) -> int:
    """把「有输入」的操作的 422 换成 `ErrorResponse` ⇒ 返回**改了几处**。

    ⚠️ **不改**这几种：
    - 声明了 `4XX` / `default` 的操作 ⇒ ⇒ ⇒ 那已经**覆盖**了 422（框架的语义）；
    - 已经**显式声明** 422 的操作（如工作流家族 · TODO-096）
      ⇒ ⇒ ⇒ 那是**人写的**声明 ⇒ ⇒ ⇒ **不许覆盖**（覆盖掉 ⇒ 声明就白写了）。
    """
    changed = 0
    for _path, item in spec.get("paths", {}).items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            if method not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            responses = operation.get("responses")
            if not isinstance(responses, dict):
                continue
            if "4XX" in responses or "default" in responses:
                continue
            current = responses.get("422")
            if current is None:
                # ⚠️ 框架没生成 422 ⇒ 只有「有输入」才补（否则是噪声）
                if not _has_input(operation):
                    continue
                responses["422"] = _error_response_422()
                changed += 1
                continue
            if not isinstance(current, dict):
                continue
            if _is_default_validation_response(current):
                responses["422"] = _error_response_422()
                changed += 1
            elif not current.get("content"):
                # ⚠️ **手写的、只有 description 的 422**（例：`batch-submit`
                #    的批次上限 `SIM_STREAM_BATCH_LIMIT_EXCEEDED`）
                #    ⇒ ⇒ ⇒ **补上**信封的 schema（**不改它的 description**）
                #    ⇒ ⇒ ⇒ 运行时那个 422 也是信封 ⇒ ⇒ ⇒ 补上才是**准确**的
                current["content"] = _error_response_422()["content"]
                changed += 1
    return changed


def type_framework_validation_error_ctx(spec: dict[str, Any]) -> None:
    """给框架残留的 `ValidationError.ctx` 补上类型化 map（TODO-039）。

    FastAPI 无条件把 `ValidationError` 塞进 `components.schemas`（422 已改引用
    `ErrorResponse`，它其实**无人引用**）。它的 `ctx` 是裸 object
    ⇒ ⇒ ⇒ 被载荷覆盖闸记成欠账 ⇒ ⇒ ⇒ 补成 `dict[str, JsonValue]`（JSON 任意值）。
    """
    schemas = spec.get("components", {}).get("schemas", {})
    ctx = (schemas.get("ValidationError", {}).get("properties") or {}).get("ctx")
    if isinstance(ctx, dict) and "JsonValue" in schemas:
        ctx["additionalProperties"] = {"$ref": "#/components/schemas/JsonValue"}


def assert_error_response_registered(spec: dict[str, Any]) -> None:
    """契约里**必须**有 `ErrorResponse` 这个 schema（否则 `$ref` 会悬空）。

    ⚠️ **为什么可能没有**：`ErrorResponse` 进 `components.schemas` 是因为
    **有路由用它当响应模型**（工作流家族 · TODO-096）
    ⇒ ⇒ ⇒ 哪天那个家族被删了 ⇒ ⇒ ⇒ 这里就**悬空**了
    ⇒ ⇒ ⇒ ⇒ 契约会指向一个**不存在的** schema ⇒ ⇒ ⇒ ⇒ 消费者直接报错
    ⇒ ⇒ ⇒ ⇒ ⇒ 所以这里**明确失败**（不静默产出坏契约）。
    """
    schemas = spec.get("components", {}).get("schemas", {})
    if "ErrorResponse" not in schemas:
        raise RuntimeError(
            "契约里没有 `ErrorResponse` schema ⇒ 422 的 $ref 会悬空"
            "⇒ 需要至少一个路由用 ErrorResponse 当响应模型"
            "（见 app/api/v1/_errors.py::WORKFLOW_ERRORS）"
        )


def install_error_envelope_openapi(app: FastAPI) -> None:
    """让 `app.openapi()` 产出的 422 与**运行时**一致（`ErrorResponse` 信封）。

    ⚠️ **就地改**框架返回的那份 spec ⇒ ⇒ ⇒ 缓存对象（`app.openapi_schema`）
    就是同一份 ⇒ ⇒ ⇒ `/openapi.json` 路由与 `export_openapi.py` **都**拿到改写后的。
    """
    original_openapi = app.openapi

    def openapi_with_error_envelope() -> dict[str, Any]:
        spec = original_openapi()
        rewrite_validation_responses(spec)
        type_framework_validation_error_ctx(spec)
        assert_error_response_registered(spec)
        return spec

    # ⚠️ **实例属性**覆盖类方法 ⇒ ⇒ ⇒ `self.openapi()` 走的是我们这层
    #    （FastAPI 的 `/openapi.json` 路由在**请求时**才查 `self.openapi` ⇒ 生效）
    app.openapi = openapi_with_error_envelope  # type: ignore[method-assign]
