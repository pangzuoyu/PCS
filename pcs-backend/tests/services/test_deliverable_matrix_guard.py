"""交付物**矩阵闸**的防御性分支（TODO-300 #6）。

## 为什么单独一个文件

`DeliverableService._assert_matrix_scope` 里有一支
`matrix is None ⇒ PcsError(code="DELIVERABLE_MATRIX_NOT_FOUND", status=409)`。

⚠️ `deliverables.matrix_id` 是 **NOT NULL + FK** ⇒ ⇒ ⇒ 矩阵行**不可能**缺失
⇒ ⇒ ⇒ 这支**实际不可达** ⇒ ⇒ ⇒ 于是它就成了「**没人验证过的分支**」
⇒ ⇒ ⇒ 哪天有人把错误码改成别的（或删掉这支），**没有任何测试会红**
⇒ ⇒ ⇒ 契约上却还留着这个码。

⇒ 本文件**只钉它的错误码**（不改契约 · 不删分支）⇒ 让这支**不再是盲区**。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import Deliverable
from app.services.deliverable_service import DeliverableService


def _deliverable() -> Deliverable:
    """一个**不落库**的交付物行（`_assert_matrix_scope` 只读两个字段）。"""
    return Deliverable(
        project_id=uuid.uuid4(),
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value="ALL",
        doc_no="CB-GUARD-001",
        doc_no_mode="MANUAL",
        title="矩阵闸用例",
        current_rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        matrix_id=uuid.uuid4(),
    )


async def test_矩阵行缺失_抛DELIVERABLE_MATRIX_NOT_FOUND(
    db_session: AsyncSession, monkeypatch
) -> None:
    """`db.get` 返回 None ⇒ 抛 **`DELIVERABLE_MATRIX_NOT_FOUND`**（409）。"""

    async def _fake_get(model, ident):
        return None

    monkeypatch.setattr(db_session, "get", _fake_get)

    with pytest.raises(PcsError) as exc:
        await DeliverableService._assert_matrix_scope(
            db_session, deliverable=_deliverable()
        )

    assert exc.value.code == "DELIVERABLE_MATRIX_NOT_FOUND"
    assert exc.value.status == 409


async def test_错误码在词表里(
    db_session: AsyncSession, monkeypatch
) -> None:
    """⚠️ 防御性分支也**必须**在 `/meta/error-codes` 词表里 ⇒ ⇒ ⇒ 否则前端
    按词表分流时**无分支可走**（同 `TODO-291` #10 的口径）。"""
    from app.services.meta_service import get_error_codes

    codes = {e["code"] for e in get_error_codes()}
    assert "DELIVERABLE_MATRIX_NOT_FOUND" in codes
