"""两个批量端点的 **404 响应体必须在契约里有形状**（评审 MINOR · M-7）。

## 为什么要有这道守卫

人裁 2026-12-14 §5 把批量层的「不存在 / 跨项目」口径归一到 **404**
⇒ ⇒ ⇒ 但契约里这两个 404 **只登记了 `description`、没有 `model`/`content`**
⇒ ⇒ ⇒ **契约生成器（`openapi-typescript`）拿不到 404 体**
⇒ ⇒ ⇒ 前端只能把 404 的体当 `unknown` ⇒ ⇒ ⇒ mock 与真后端**形状对不上也没人知道**。

⚠️ **404 的体不是错误信封** —— 它**就是批次结果**（`succeeded` / `failed` 两张清单）
⇒ ⇒ ⇒ 登记的 model 必须是**批次结果本身** ⇒ ⇒ ⇒ 契约说的是**真话**。

⇒ 本文件钉住：两个批量端点的 404 **必须**引用各自的批次结果 schema。

## ⚠️ **2026-12-17 · 补上第二种形状（`TODO-300` #7）

批量端点的 404 在**运行时**有**两种**体：

| 体 | 何时 | 形状 |
|---|---|---|
| **批次结果** | 批次里有「不存在 / 跨项目」条目 ⇒ **整体 404** | `succeeded[]` / `failed[]` |
| **统一错误信封** | 请求体本身非法（校验失败）⇒ 框架级 404 | `{code, message, detail, trace_id}` |

⇒ ⇒ ⇒ 契约里 404 必须是 **`anyOf[BatchResponse, ErrorResponse]`**
⇒ ⇒ ⇒ **两种形状都能查到**（前端生成器才能给两种都出类型）
⇒ ⇒ ⇒ ⚠️ **不再是单一 `$ref`** ⇒ 本文件的断言从「直接 `$ref`」改成
「**`anyOf` 里同时含两个 `$ref`**」。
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


def _anyof_names(schema: dict[str, Any]) -> set[str]:
    """从 404 的 `anyOf` 里取出**被引用的 schema 名**（末段）。"""
    any_of = schema.get("anyOf")
    assert isinstance(any_of, list) and any_of, f"404 schema 不是 anyOf：{schema}"
    names: set[str] = set()
    for entry in any_of:
        ref = entry.get("$ref")
        if isinstance(ref, str):
            names.add(ref.split("/")[-1])
    return names


@pytest.mark.parametrize(
    ("path", "schema_name"),
    [
        ("/api/v1/streams/batch-submit", "StreamBatchSubmitResponse"),
        ("/api/v1/equipment-list/bulk-sync", "EquipListBulkSyncResponse"),
    ],
)
def test_batch_endpoint_404_declares_both_shapes(path: str, schema_name: str) -> None:
    """404 的契约形状 = **批次结果 ∪ 统一错误信封** ⇒ 两种都能查到。"""
    schema = _response_schema(_spec(), path, "404")
    names = _anyof_names(schema)
    assert schema_name in names, f"{path} 的 404 anyOf 缺批次结果：{names}"
    assert "ErrorResponse" in names, f"{path} 的 404 anyOf 缺错误信封：{names}"
