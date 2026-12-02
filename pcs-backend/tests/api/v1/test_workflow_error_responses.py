"""工作流家族的 4xx 响应**必须**在契约里声明成 `ErrorResponse`（TODO-096）。

## 这条守卫断什么

FastAPI 自动给「有参数或有请求体」的端点加一条 422 ⇒ 引用
`HTTPValidationError`（`{detail: ValidationError[]}`）。
**但本仓的运行时返回的是统一错误信封** `ErrorResponse`
（`{code, message, detail, trace_id}` · `app/core/errors.py`）
⇒ ⇒ ⇒ **契约描述的 422 响应体与实际返回的不是同一个形状**。

⇒ ⇒ ⇒ 工作流家族（记录审批 + 交付物签署 + 签署矩阵）**显式**声明成
`ErrorResponse` ⇒ ⇒ ⇒ 契约消费者能直接看到「错误长什么样」。

## 为什么是**整族**

TODO-096 的原话：「族群一致（全部 workflow 端点都这样）⇒ 要做就整族做」
⇒ ⇒ ⇒ 半做 ⇒ 契约里「有的端点有、有的没有」⇒ 比**全都没有**更难读。

## 判据从哪来（**不是手抄清单**）

⚠️ 端点清单**从 router 对象派生**（`router.routes`）⇒ ⇒ ⇒ 下次给这个家族
加端点 ⇒ ⇒ ⇒ **自动**被要求声明 ⇒ ⇒ ⇒ 不会漏。

⚠️ 期望的状态码集合**也**是常量（`WORKFLOW_ERRORS` 的键）⇒ ⇒ ⇒ 与
`app/api/v1/_errors.py` 同源 ⇒ ⇒ ⇒ 改一处 ⇒ ⇒ ⇒ 两边一起动。
"""

from __future__ import annotations

from app.api.v1 import deliverables, records_actions, signature_matrices
from app.api.v1._errors import WORKFLOW_ERRORS

#: 工作流家族（TODO-096：整族做）
FAMILY_ROUTERS = (
    records_actions.router,
    deliverables.router,
    signature_matrices.router,
)

#: `api_router` 的前缀（`app/api/v1/__init__.py`）
API_PREFIX = "/api/v1"

#: 契约里 4xx 响应体必须引用的 schema
EXPECTED_REF = "#/components/schemas/ErrorResponse"


def _spec_operations() -> dict[tuple[str, str], dict]:
    """契约里的所有操作 ⇒ `{(METHOD, path): operation}`。"""
    from app.main import create_app

    spec = create_app().openapi()
    out: dict[tuple[str, str], dict] = {}
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            if method in ("get", "post", "put", "patch", "delete"):
                out[(method.upper(), path)] = op
    return out


def _family_operations() -> list[tuple[str, str]]:
    """家族内全部端点 ⇒ `[(METHOD, full_path)]`（**从 router 派生**）。"""
    out: list[tuple[str, str]] = []
    for router in FAMILY_ROUTERS:
        for route in router.routes:
            path = getattr(route, "path", None)
            if path is None:
                continue
            for method in sorted(getattr(route, "methods", ())):
                if method in ("HEAD", "OPTIONS"):
                    continue
                out.append((method, f"{API_PREFIX}{path}"))
    return out


def test_family_endpoints_are_discovered() -> None:
    """守卫本身的前提：家族里**确实**有端点（否则下面的断言会空跑）。"""
    ops = _family_operations()
    assert len(ops) >= 25, f"家族端点数异常（{len(ops)}）⇒ 判据可能失效"
    paths = {p for _, p in ops}
    assert "/api/v1/records/{module}/{record_id}/submit-approval" in paths
    assert "/api/v1/deliverables/{deliverable_id}/sign-step" in paths
    assert "/api/v1/signature-matrices" in paths


def test_every_workflow_endpoint_declares_the_error_envelope() -> None:
    """家族内**每个**端点 ⇒ 每个状态码都声明成 `ErrorResponse`。"""
    spec_ops = _spec_operations()
    expected_statuses = {str(code) for code in WORKFLOW_ERRORS}

    problems: list[str] = []
    for method, path in _family_operations():
        op = spec_ops.get((method, path))
        if op is None:
            problems.append(f"{method} {path} —— 契约里**没有**这个操作")
            continue
        responses = op.get("responses", {})
        for status in sorted(expected_statuses):
            declared = responses.get(status)
            if declared is None:
                problems.append(f"{method} {path} —— 没声明 {status}")
                continue
            schema = (
                (declared.get("content") or {})
                .get("application/json", {})
                .get("schema", {})
            )
            ref = schema.get("$ref")
            if ref != EXPECTED_REF:
                problems.append(
                    f"{method} {path} —— {status} 声明的不是 `ErrorResponse`"
                    f"（实际 {ref or schema}）"
                )

    assert not problems, (
        "工作流家族的 4xx 响应没有全部声明成统一错误信封"
        f"（TODO-096）：{problems}"
    )


def test_422_is_not_the_framework_shape() -> None:
    """⚠️ **反向断言**：422 **不能**是 FastAPI 默认的 `HTTPValidationError`。

    ⇒ ⇒ ⇒ 因为运行时返回的是 `ErrorResponse` 信封
    （`tests/api/v1/test_records_actions_statemachine.py::...` 断言
    `resp.json()["code"] == "VALIDATION_ERROR"`）⇒ ⇒ ⇒ 契约必须这么写。
    """
    spec_ops = _spec_operations()
    checked = 0
    problems: list[str] = []
    for method, path in _family_operations():
        op = spec_ops.get((method, path))
        if op is None:
            continue
        declared = (op.get("responses") or {}).get("422")
        if declared is None:
            continue
        checked += 1
        schema = (
            (declared.get("content") or {}).get("application/json", {}).get("schema", {})
        )
        if schema.get("$ref") == "#/components/schemas/HTTPValidationError":
            problems.append(f"{method} {path} —— 422 还是 FastAPI 的 HTTPValidationError")

    assert checked >= 25, f"只检查到 {checked} 个端点 ⇒ 判据可能失效"
    assert not problems, problems
