"""meta 错误码词表**必须**含**全局 handler** 产出的信封码（TODO-291 #10）。

## 为什么要有这个守卫

前端按 `GET /api/v1/meta/error-codes` 建的 `code -> ui_behavior` 映射分流错误。
而词表是 `meta_service._scan_error_codes()` **AST 派生**的 —— 此前它**只认**
`raise PcsError(code="…")`。

⇒ ⇒ ⇒ **全局 handler 产出的码全都瞎了**：

| 码 | 谁产出 | 此前在词表里？ |
|---|---|---|
| `HTTP_403` | `StarletteHTTPException` handler（`raise HTTPException(403)`）| ❌ |
| `VALIDATION_ERROR` | `RequestValidationError` handler | ❌ |
| `INTERNAL_ERROR` | 兜底 500 handler | ❌ |

⇒ 前端拿不到 `ui_behavior` ⇒ ⇒ ⇒ 只能显示「服务器错误」⇒ ⇒ ⇒
**403 与 500 在前端长得一模一样** ⇒ ⇒ ⇒ 「无权」与「坏了」分不开。

⇒ 裁决（人 · 2026-12-14）：**扩扫描面**（`HTTP_<N>` / `ErrorResponse(code=…)`
**派生**，不手工名单）⇒ ⇒ ⇒ 词表仍是**全仓派生**。

⇒ 同时：`require_roles` 从 `HTTPException(403)`（⇒ 信封码 `HTTP_403`）
改成 **`PcsError(code="ROLE_FORBIDDEN", status=403)`** ⇒ ⇒ ⇒
「角色不够」有**域码**可分流（前端按 HTTP 状态码判权限 ⇒ **不受影响**）。

## 判据

1. 词表含 `ROLE_FORBIDDEN`（**域码** · http 403）· `HTTP_403`（**派生**）·
   `VALIDATION_ERROR`（**派生**）;
2. 每一项都带 `code` / `http` / `message` / `ui_behavior` **四个字段**;
3. `require_roles` 抛的 `PcsError`：**code 是域码** · **status 是 403** ·
   **消息逐字不变**（`需要角色 [...]`）。
"""
from __future__ import annotations

import uuid

import pytest

from app.api.v1.config import _Actor, require_roles
from app.core.errors import PcsError
from app.services.meta_service import get_error_codes


def _codes() -> dict[str, dict]:
    return {c["code"]: c for c in get_error_codes()}


@pytest.mark.parametrize("code", ["ROLE_FORBIDDEN", "HTTP_403", "VALIDATION_ERROR"])
def test_globally_produced_codes_are_in_the_vocabulary(code: str) -> None:
    """全局 handler 产出的码**必须**在词表里 ⇒ ⇒ ⇒ 前端才有分支可走。"""
    codes = _codes()
    assert code in codes, f"缺错误码 {code} ⇒ 前端分流不到"


@pytest.mark.parametrize("code", ["ROLE_FORBIDDEN", "HTTP_403", "VALIDATION_ERROR"])
def test_vocabulary_entries_carry_the_four_fields(code: str) -> None:
    """每一项都要带 `http` 与 `ui_behavior` ⇒ ⇒ ⇒ 前端拿得到分流依据。"""
    entry = _codes()[code]
    assert {"code", "http", "message", "ui_behavior"} <= entry.keys()
    assert isinstance(entry["http"], int)
    assert entry["ui_behavior"]


def test_role_forbidden_is_a_403_domain_code() -> None:
    """`ROLE_FORBIDDEN` ⇒ http 403 · ui_behavior = 403 的那一档。"""
    entry = _codes()["ROLE_FORBIDDEN"]
    assert entry["http"] == 403
    assert entry["ui_behavior"] == "disable_with_tooltip"


def test_validation_error_is_422() -> None:
    """`VALIDATION_ERROR` ⇒ 422（RequestValidationError handler）。"""
    assert _codes()["VALIDATION_ERROR"]["http"] == 422


def test_require_roles_raises_the_domain_code() -> None:
    """`require_roles` ⇒ **域码** `ROLE_FORBIDDEN`（不再是无信息的 `HTTP_403`）。"""
    actor = _Actor(user_id=uuid.uuid4(), username="u", role="VIEWER")
    with pytest.raises(PcsError) as ei:
        require_roles(actor, "SYSTEM_ADMIN")
    assert ei.value.code == "ROLE_FORBIDDEN"
    assert ei.value.status == 403


def test_require_roles_keeps_the_message_verbatim() -> None:
    """⚠️ 消息**逐字不变**（前端文案与既有断言都按它）。"""
    actor = _Actor(user_id=uuid.uuid4(), username="u", role="VIEWER")
    with pytest.raises(PcsError) as ei:
        require_roles(actor, "SYSTEM_ADMIN", "APPROVER")
    assert ei.value.message == "需要角色 ['SYSTEM_ADMIN', 'APPROVER']"


# ---------------------------------------------------------------------------
# ⚠️ 评审 Important · I-3 / I-4（2026-12-14）
# ---------------------------------------------------------------------------


def test_source_record_not_found_is_in_the_vocabulary() -> None:
    """⚠️ **批量层的失败项码必须在词表里**（评审 Important · I-3）。

    ⇒ ⇒ ⇒ `SOURCE_RECORD_NOT_FOUND` 是**批次响应体里的失败项码**
    ⇒ ⇒ ⇒ 它**不出现在任何 `raise` 语句里** ⇒ ⇒ ⇒ AST 扫描器看不见
    ⇒ ⇒ ⇒ 前端按 `/meta/error-codes` 分流时**无分支可走**
    ⇒ ⇒ ⇒ 与 Task 2 的立论（「词表是唯一真相源 ⇒ 码必须进词表」）自相矛盾。
    """
    codes = _codes()
    assert "SOURCE_RECORD_NOT_FOUND" in codes, "批量层的失败项码不在词表里"
    assert codes["SOURCE_RECORD_NOT_FOUND"]["http"] == 404


def test_http_429_is_in_the_vocabulary() -> None:
    """⚠️ **属性形态的状态码也必须进词表**（评审 Important · I-4）。

    ⇒ ⇒ ⇒ `raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, …)`
    ⇒ ⇒ ⇒ 扫描器此前只认**字面量整数** ⇒ ⇒ ⇒ `HTTP_429` **漏出词表**
    ⇒ ⇒ ⇒ 而运行期全局 handler 会产出它 ⇒ ⇒ ⇒ 前端无分支可走。
    """
    codes = _codes()
    assert "HTTP_429" in codes, "HTTP_429 不在词表里（属性形态没被扫到）"
    assert codes["HTTP_429"]["http"] == 429
