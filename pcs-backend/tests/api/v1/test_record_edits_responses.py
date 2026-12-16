"""`GET /records/{module}/{record_id}/edits` 的**契约声明**与**读角色**（TODO-291 #6/#13）。

## 为什么要有这个文件

- **#6**：该端点此前**没有** `responses=WORKFLOW_ERRORS` ⇒ ⇒ ⇒ 契约里只有
  FastAPI 自动加的 422（形状是 `HTTPValidationError`）
  ⇒ ⇒ ⇒ 而**运行时**返回的是统一错误信封 `ErrorResponse`
  ⇒ ⇒ ⇒ 契约消费者看到的错误形状**与实际返回的不是同一个**
  （与 `deliverables.py` / `signature_matrices.py` 不一致 ⇒ 契约里「有的端点有、
  有的端点没有」）。
- **#13**：读角色表**漏了 `CHECKER`** ⇒ ⇒ ⇒ 校核人能签交付物却**看不了编辑历史**
  （与 `deliverables.py` 当初的裁决**不一致**）。

⇒ 本文件钉两件事：**契约里必须有 401/403/404 的 `ErrorResponse` 声明**、
**读角色表与 `deliverables.py` 一致（含 `CHECKER`）**。
"""

from __future__ import annotations

import re

import pytest

from app.api.v1 import deliverables as deliverables_mod
from app.api.v1 import record_edits as record_edits_mod
from app.main import create_app

_PATH = "/api/v1/records/{module}/{record_id}/edits"


@pytest.fixture(scope="module")
def openapi() -> dict:
    return create_app().openapi()


class TestContractResponses:
    def test_端点声明了401_403_404的ErrorResponse(self, openapi: dict) -> None:
        """契约里这三条 4xx 必须是**统一错误信封**（不是 FastAPI 默认形状）。"""
        responses = openapi["paths"][_PATH]["get"]["responses"]
        for status in ("401", "403", "404"):
            assert status in responses, f"{status} 没在契约里声明"
            schema = responses[status]["content"]["application/json"]["schema"]
            ref = schema.get("$ref", "")
            assert ref.endswith("/ErrorResponse"), (status, schema)

    def test_没有裸字段(self, openapi: dict) -> None:
        """⚠️ `ErrorResponse` 的字段全都有名 ⇒ 契约里**不许**出现裸 object。"""
        responses = openapi["paths"][_PATH]["get"]["responses"]
        for status in ("401", "403", "404"):
            schema = responses[status]["content"]["application/json"]["schema"]
            assert "additionalProperties" not in schema, (status, schema)

    def test_声明来源是WORKFLOW_ERRORS(self) -> None:
        """声明必须**来自 `WORKFLOW_ERRORS`**（不是手抄一份数字）。"""
        src = (
            __import__("pathlib").Path(record_edits_mod.__file__).read_text(
                encoding="utf-8"
            )
        )
        assert "responses=WORKFLOW_ERRORS" in src
        assert re.search(r"from app\.api\.v1\._errors import WORKFLOW_ERRORS", src)


class TestReadRoles:
    def test_读角色含CHECKER(self) -> None:
        assert "CHECKER" in record_edits_mod._READ_ROLES

    def test_与deliverables的读角色一致(self) -> None:
        """⚠️ 两处的读角色**必须同一份** ⇒ ⇒ ⇒ 否则又是一处「各写各的」。"""
        assert set(record_edits_mod._READ_ROLES) == set(deliverables_mod._READ_ROLES)
