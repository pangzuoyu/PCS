"""422 信封的**回显深度截断**（TODO-151 · bug-2161）。

## 缺陷（原）

FastAPI 在**请求体不合法**时，把**整个非法输入**回显进 422 信封
⇒ ⇒ ⇒ `jsonable_encoder` 对 ~1000 层嵌套的 JSON **自己**就 `RecursionError`
⇒ ⇒ ⇒ 异常**逃出 app** ⇒ ⇒ ⇒ 客户端拿到 **500**（而不是 422）。

⚠️ **与端点无关** —— **任何**端点收到深层 JSON 都一样 ⇒ ⇒ ⇒ ⇒ 这条
**跨端点**钉（不是只钉 AI 审计那条路）。

## 本文件钉的规则

① `_truncate_deep` 对**深层**结构截断（⇒ 编码器不再递归爆栈）
② `_truncate_deep` 对**浅层**结构**一字不改**（⇒ 校验错误的位置/类型/消息原样保留）
③ **跨端点**回归：任意端点 + 深层 body ⇒ **422**（**不是 500**）
"""
from __future__ import annotations

import json

import pytest
from httpx import AsyncClient

from app.core.errors import _truncate_deep

#: 端点（**任意**一个都行 —— 本缺陷与端点无关）
_ENDPOINT = "/api/v1/projects"


def _deep(depth: int) -> dict:
    """造一个 `depth` 层嵌套的 dict。"""
    node: dict = {"leaf": 1}
    for _ in range(depth):
        node = {"child": node}
    return node


class TestTruncateDeep:
    def test_shallow_structure_is_unchanged(self) -> None:
        """浅层 ⇒ ⇒ ⇒ **一字不改**（校验错误信息不能被截断掉）。"""
        original = {"loc": ["body", "name"], "msg": "field required", "type": "missing"}
        assert _truncate_deep(original) == original

    def test_deep_structure_is_truncated(self) -> None:
        """深层 ⇒ ⇒ ⇒ 超过上限 ⇒ 换成占位符 ⇒ ⇒ ⇒ 编码器不再递归。"""
        result = _truncate_deep(_deep(50))

        assert isinstance(result, dict)
        # 走到底 ⇒ ⇒ ⇒ 一定在某处看到了占位符
        flat = json.dumps(result)
        assert "<truncated: too deep>" in flat

    def test_truncation_is_bounded(self) -> None:
        """⚠️ **本函数自己**也不能 RecursionError ⇒ ⇒ ⇒ 深度上限是**硬**的。"""
        # 1000 层 ⇒ 本函数只递归到上限就停 ⇒ ⇒ ⇒ 不炸
        result = _truncate_deep(_deep(1000))
        assert result is not None

    def test_lists_are_truncated_too(self) -> None:
        """list / tuple 也要截断（⇒ 数组里套数组同样会炸编码器）。"""
        result = _truncate_deep([[[[[[[[[[["deep"]]]]]]]]]]])
        assert "<truncated: too deep>" in json.dumps(result)


@pytest.mark.asyncio
async def test_deep_body_gives_422_not_500(
    strict_client: AsyncClient, sample_designer_token: str
) -> None:
    """⚠️ **跨端点**回归：深层 body ⇒ ⇒ ⇒ **422**（不是 500）。

    ⚠️ 500 的成因**就是**「422 信封把整个非法输入回显」⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 所以**只要回显被截断**，状态码就回到 422 ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 这条断言**同时**钉住了「信封内容」与「状态码」。
    """
    payload = "[" * 1000 + "]" * 1000

    resp = await strict_client.post(
        _ENDPOINT,
        content=payload,
        headers={
            "Authorization": f"Bearer {sample_designer_token}",
            "Content-Type": "application/json",
        },
    )

    assert resp.status_code == 422, (
        f"深层 body 拿到 {resp.status_code}（应为 422）⇒ ⇒ ⇒ "
        "回显没被截断 ⇒ ⇒ ⇒ 编码器 RecursionError ⇒ ⇒ ⇒ 异常逃出 app ⇒ ⇒ ⇒ 500"
    )
    body = resp.json()
    assert body["code"] == "VALIDATION_ERROR", body
