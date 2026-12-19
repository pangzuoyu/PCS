"""载荷 schema 的公共基座（批 4a · `TODO-039`）。

⚠️ **为什么需要它**（两条都来自「载荷 dict 原样落库」这个事实）：

① **`extra="allow"`（不许 "ignore"）**：载荷 dict 落库后计入 `record_hash`
   ⇒ ⇒ ⇒ `"ignore"` 会把客户端多传的键**悄悄丢掉** ⇒ ⇒ ⇒ 落库内容变
   ⇒ ⇒ ⇒ **`record_hash` 变** ⇒ ⇒ ⇒ 必须保留未知键。

② **`exclude_if=none_is_absent`**：客户端**没传**的键必须保持**不存在**
   ⇒ ⇒ ⇒ 否则落库 dict 会多出 `xxx: null` ⇒ ⇒ ⇒ 落库内容变
   ⇒ ⇒ ⇒ **`record_hash` 变** ⇒ ⇒ ⇒ `changed_fields` 的 diff 被 null 噪声污染。

⚠️ **`exclude_if` 需要 Pydantic ≥ 2.13** ⇒ `pyproject.toml` 的下限已同步抬高
（`uv.lock` 钉的 2.13.5 ⇒ `uv sync --frozen` 不受影响）。

⚠️ **为什么不用 `@model_serializer`**（实测踩过）：`model_serializer(mode="wrap")`
的返回值注解 `dict[str, Any]` 会**顶掉序列化 schema**
⇒ ⇒ ⇒ 响应模型在 OpenAPI 里退化成**裸 object**（`additionalProperties: true`、
无 `properties`）⇒ ⇒ ⇒ 恰好把本批要消灭的东西又造回来。
⇒ ⇒ ⇒ `exclude_if` 只影响**序列化输出**、**不动 schema** ⇒ ⇒ ⇒ 两者兼得。
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


def none_is_absent(value: object) -> bool:
    """`exclude_if` 谓词：None ⇒ 该键视为「未提供」⇒ 序列化时剔除。"""
    return value is None


class PayloadBase(BaseModel):
    """载荷基座：未知键**保留** + None 键**不落盘**。"""

    model_config = ConfigDict(extra="allow")
