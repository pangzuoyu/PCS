"""两个批量端点的 **404 响应体必须在契约里有形状**（评审 MINOR · M-7）。

## 为什么要有这道守卫

人裁 2026-12-14 §5 把批量层的「不存在 / 跨项目」口径归一到 **404**
⇒ ⇒ ⇒ 但契约里这两个 404 **只登记了 `description`、没有 `model`/`content`**
⇒ ⇒ ⇒ **契约生成器（`openapi-typescript`）拿不到 404 体**
⇒ ⇒ ⇒ 前端只能把 404 的体当 `unknown` ⇒ ⇒ ⇒ mock 与真后端**形状对不上也没人知道**。

⚠️ **404 的体不是错误信封** —— 它**就是批次结果**（`succeeded` / `failed` 两张清单）
⇒ ⇒ ⇒ 登记的 model 必须是**批次结果本身** ⇒ ⇒ ⇒ 契约说的是**真话**。

⇒ 本文件钉住：两个批量端点的 404 **必须**引用各自的批次结果 schema。
"""
from __future__ import annotations

from typing import Any

import pytest

from app.core.openapi_envelope import HTTP_METHODS


def _spec() -> dict[str, Any]:
    """**应用真正发布**的那份 spec（走 `app.openapi()` ⇒ 含后处理）。"""
    from app.main import app

    return app.openapi()


def _response_schema(spec: dict[str, Any], path: str, status: str) -> dict[str, Any]:
    item = spec["paths"][path]
    operation = next(
        op
        for method, op in item.items()
        if method in HTTP_METHODS and isinstance(op, dict)
    )
    responses = operation["responses"]
    assert status in responses, f"{path} 的契约里没有 {status} 响应"
    content = responses[status].get("content")
    assert content, f"{path} 的 {status} **没有 content** ⇒ 契约生成器拿不到响应体"
    return content["application/json"]["schema"]


@pytest.mark.parametrize(
    ("path", "schema_name"),
    [
        ("/api/v1/streams/batch-submit", "StreamBatchSubmitResponse"),
        ("/api/v1/equipment-list/bulk-sync", "EquipListBulkSyncResponse"),
    ],
)
def test_batch_endpoint_404_has_the_batch_result_shape(path: str, schema_name: str) -> None:
    """404 的体 = **批次结果** ⇒ 契约里必须能查到它。"""
    schema = _response_schema(_spec(), path, "404")
    ref = schema.get("$ref", "")
    assert ref.endswith(f"/{schema_name}"), f"{path} 的 404 schema = {schema}"
