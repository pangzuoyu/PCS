"""**全端点**的 422 契约形状必须与**运行时**一致（TODO-229 · 全局守卫）。

## 这条守卫断什么

FastAPI 自动给「有参数或有请求体」的端点加一条 422 ⇒ 引用
`HTTPValidationError`（`{detail: ValidationError[]}`）。
**但本仓的运行时返回的是统一错误信封** `ErrorResponse`
（`{code, message, detail, trace_id}` · `app/core/errors.py`）
⇒ ⇒ ⇒ **契约描述的 422 响应体与实际返回的不是同一个形状**
⇒ ⇒ ⇒ 影响 **315+ 个端点**，而**没有任何一道关卡**会红。

⇒ ⇒ ⇒ `app/core/openapi_envelope.py` 把 spec 的 422 **后处理**成 `ErrorResponse`
⇒ ⇒ ⇒ 本文件钉住三件事：

1. **形状**：凡是有输入的操作 ⇒ 422 必须引用 `ErrorResponse`
   ⇒ ⇒ ⇒ 且**没有任何**操作还引用 `HTTPValidationError`；
2. **没有别的改动**：发布出去的 spec **==** 框架原始 spec **+ 我们的改写**
   ⇒ ⇒ ⇒ ⇒ 这一条同时防住「框架升级时**静默漂**」
   （⇒ ⇒ ⇒ ⇒ 因为实现**不照抄** `FastAPI.openapi()` 的元数据参数
   ⇒ ⇒ ⇒ ⇒ ⇒ 全部元数据由框架自己负责 ⇒ ⇒ ⇒ ⇒ 升级不会漂）；
3. **运行时 ↔ 契约**：真打一个 422 ⇒ 响应体的字段**就是**契约里那个信封的字段。
"""

from __future__ import annotations

import copy
import json
from typing import Any

from fastapi import FastAPI

from app.core.openapi_envelope import (
    ERROR_RESPONSE_REF,
    HTTP_METHODS,
    HTTP_VALIDATION_ERROR_REF,
    rewrite_validation_responses,
    type_framework_validation_error_ctx,
)

#: 契约里那个信封的 schema 名
ERROR_RESPONSE_SCHEMA = "ErrorResponse"

#: 显式声明了更具体 422 信封的端点（批 R2 裁决 #12/#27）。
#: 设备一览表发布：窗口类 422 的 `detail` 定型为 `PublishWindowSnapshot`。
EXPLICIT_422_SCHEMA_OVERRIDES: dict[tuple[str, str], str] = {
    ("POST", "/api/v1/equipment-list/publish"):
        "#/components/schemas/EquipmentListPublishErrorResponse",
}


def _operations(spec: dict[str, Any]):
    """spec 里的全部操作 ⇒ `(path, method, operation)`。"""
    for path, item in spec.get("paths", {}).items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            if method in HTTP_METHODS and isinstance(operation, dict):
                yield path, method, operation


def _spec() -> dict[str, Any]:
    """**应用真正发布**的那份 spec（走 `app.openapi()` ⇒ 含后处理）。"""
    from app.main import create_app

    return create_app().openapi()


def _strip_422(spec: dict[str, Any]) -> dict[str, Any]:
    """把每个操作的 422 **摘掉** ⇒ 用来比「除 422 外有没有别的改动」。"""
    out = copy.deepcopy(spec)
    for _path, _method, operation in _operations(out):
        operation.get("responses", {}).pop("422", None)
    return out


def _strip_ctx_typing(spec: dict[str, Any]) -> dict[str, Any]:
    """摘掉 `ValidationError.ctx` 的类型化 map（TODO-039 的另一处有意改写）。"""
    out = copy.deepcopy(spec)
    ctx = (
        out.get("components", {})
        .get("schemas", {})
        .get("ValidationError", {})
        .get("properties", {})
        .get("ctx")
    )
    if isinstance(ctx, dict):
        ctx.pop("additionalProperties", None)
    return out


def _response_ref(response: dict[str, Any]) -> str | None:
    media = response.get("content", {}).get("application/json", {})
    return media.get("schema", {}).get("$ref")


# ---------------------------------------------------------------------------
# ① 形状
# ---------------------------------------------------------------------------


def test_every_input_operation_declares_the_envelope_422() -> None:
    """⚠️ **核心**：凡是有输入的操作 ⇒ 422 引用 `ErrorResponse`。"""
    spec = _spec()
    checked = 0
    for path, method, operation in _operations(spec):
        responses = operation.get("responses", {})
        if "4XX" in responses or "default" in responses:
            # ⚠️ 「4XX」/「default」已经**覆盖**了 422 ⇒ 框架自己也不生成 422
            continue
        has_input = bool(operation.get("requestBody")) or bool(
            operation.get("parameters")
        )
        if not has_input:
            continue
        checked += 1
        response_422 = responses.get("422")
        assert response_422 is not None, f"{method.upper()} {path} 有输入却没有 422"
        expected_ref = EXPLICIT_422_SCHEMA_OVERRIDES.get(
            (method.upper(), path), ERROR_RESPONSE_REF
        )
        assert _response_ref(response_422) == expected_ref, (
            f"{method.upper()} {path} 的 422 引用 "
            f"{_response_ref(response_422)}（应为 {expected_ref}）"
        )
    # ⚠️ **判据不能空跑** ⇒ ⇒ ⇒ 钉一个下限（实测 300+）
    assert checked >= 300, f"判据可能失效：只检查了 {checked} 个操作"


def test_no_operation_references_the_framework_default_shape() -> None:
    """⚠️ **反向断言**：`HTTPValidationError` 不该再出现在任何操作里。"""
    spec = _spec()
    offenders = [
        f"{method.upper()} {path}"
        for path, method, operation in _operations(spec)
        if HTTP_VALIDATION_ERROR_REF
        in json.dumps(operation.get("responses", {}), ensure_ascii=False)
    ]
    assert not offenders, f"还有 {len(offenders)} 个操作引用框架默认形状：{offenders[:5]}"


def test_error_response_schema_is_registered() -> None:
    """⚠️ `$ref` 不能悬空 ⇒ `ErrorResponse` 必须在 `components.schemas` 里。"""
    schemas = _spec().get("components", {}).get("schemas", {})
    assert ERROR_RESPONSE_SCHEMA in schemas, (
        "契约里没有 ErrorResponse schema ⇒ 422 的 $ref 会悬空"
    )
    for ref in EXPLICIT_422_SCHEMA_OVERRIDES.values():
        schema_name = ref.rsplit("/", 1)[-1]
        assert schema_name in schemas, f"显式 422 覆盖引用的 schema 不存在：{ref}"


# ---------------------------------------------------------------------------
# ② 没有别的改动（防「框架升级静默漂」）
# ---------------------------------------------------------------------------


def test_published_spec_is_the_framework_spec_plus_only_the_422_rewrite() -> None:
    """⚠️ **核心**：发布出去的 spec == 框架原始 spec **+ 我们的改写**。

    ⇒ ⇒ ⇒ 这一条同时证明：
    - 我们**没有**动契约的**其它**任何部分（元数据 / schema / 路径）；
    - 实现**不照抄** `FastAPI.openapi()` 的元数据参数
      ⇒ ⇒ ⇒ ⇒ 框架升级时**不会**静默漂。
    """
    from app.main import create_app

    app = create_app()
    # ⚠️ **清缓存** ⇒ 让框架**重新**生成一份原始 spec（未被我们的后处理碰过）
    app.openapi_schema = None
    raw = copy.deepcopy(FastAPI.openapi(app))
    ours = app.openapi()

    expected = copy.deepcopy(raw)
    rewrite_validation_responses(expected)
    type_framework_validation_error_ctx(expected)
    assert ours == expected, (
        "发布出去的 spec ≠ 框架原始 spec + 我们的改写 ⇒ 有别的东西被改了"
    )
    assert ours != raw, "改写**没生效**（空转）"
    assert _strip_ctx_typing(_strip_422(ours)) == _strip_ctx_typing(
        _strip_422(raw)
    ), "除了 422 和 ValidationError.ctx 的类型化之外还有别的改动"


# ---------------------------------------------------------------------------
# ③ 运行时 ↔ 契约
# ---------------------------------------------------------------------------


async def test_runtime_422_body_is_the_contract_envelope(strict_client) -> None:
    """⚠️ **运行时**返回的 422 字段 ⇒ **就是**契约里声明的那个信封的字段。

    ⚠️ **不自建 client**（`tests/test_strict_client_ratchet.py` 冻结了「自建 ASGI
    client 的文件集合」⇒ ⇒ ⇒ 新增一个就红）⇒ ⇒ ⇒ 运行时侧走 conftest 的 `client`
    ⇒ ⇒ ⇒ 契约侧走 `create_app().openapi()`。

    ⇒ ⇒ ⇒ 两边**不是同一个 app 实例**，但**异常处理器是同一套**
    （`install_exception_handlers` 两边都装了）⇒ ⇒ ⇒ 比的是
    「**handler 渲染出来的形状** == **契约声明的形状**」—— 这正是本条要断的。
    """
    # ⚠️ `LoginRequest` 必填字段缺失 ⇒ 空体 ⇒ **422**
    #    （登录端点**不需要认证** ⇒ ⇒ ⇒ 不会被 401 抢在前面）
    resp = await strict_client.post("/api/v1/auth/login", json={})

    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["code"] == "VALIDATION_ERROR", body

    spec = _spec()
    # 契约里这个端点的 422 ⇒ 必须是那个信封
    operation = spec["paths"]["/api/v1/auth/login"]["post"]
    assert _response_ref(operation["responses"]["422"]) == ERROR_RESPONSE_REF

    # ⇒ ⇒ ⇒ 运行时的字段**不得超出**契约声明的字段（否则契约又少写了一处）
    declared = set(spec["components"]["schemas"][ERROR_RESPONSE_SCHEMA]["properties"])
    assert set(body) <= declared, (
        f"运行时字段 {sorted(set(body) - declared)} 不在契约的 {ERROR_RESPONSE_SCHEMA} 里"
    )


def test_equip_list_workflow_operations_declare_reachable_4xx_responses() -> None:
    """设备一览表发布/恢复/预览：契约须声明实际可达的 403/404/409。"""
    spec = _spec()
    paths = spec["paths"]
    publish = paths["/api/v1/equipment-list/publish"]["post"]
    preview = paths["/api/v1/equipment-list/publish/preview"]["get"]
    restore = paths["/api/v1/equipment-list/{equipment_id}/restore"]["post"]
    for op in (publish, preview, restore):
        responses = op["responses"]
        assert {"403", "404", "409"} <= set(responses), sorted(responses)
        for code in ("403", "404", "409"):
            assert _response_ref(responses[code]) is not None
    assert _response_ref(publish["responses"]["409"]) == (
        "#/components/schemas/EquipmentListPublishErrorResponse"
    )
    schemas = spec["components"]["schemas"]
    detail = schemas["EquipmentListPublishErrorResponse"]["properties"]["detail"]
    assert detail.get("anyOf") or detail.get("$ref"), detail
    serialized = json.dumps(detail, ensure_ascii=False)
    assert "PublishWindowSnapshot" in serialized
