"""签署矩阵的 `doc_type` / `version_purpose` **不再���死词表**（`TODO-291` #9）。

## 为什么要有这道闸

签署矩阵有两列：`doc_type`（这张矩阵签哪类文件）与 `version_purpose`
（这张矩阵按哪个版本目的选步骤）。此前这两列**只被回显** ⇒ ⇒ ⇒
「矩阵按版本目的选步骤」这句话在实现里**是空的** ⇒ ⇒ ⇒
ADR-0007 一类「按目的分流」的口径**没有落点** ⇒ ⇒ ⇒ 降级成描述字段 = 骗人。

⇒ 裁决（人 · 2026-12-14 §3）：**在闸里比对**，不匹配 ⇒ **409**
（语义 = 「这条矩阵不服务于这个目标」⇒ 属**业务冲突**，不是权限、不是校验）。

## 两道比对

| 比对 | 不匹配 ⇒ | 码 |
|---|---|---|
| `matrix.doc_type` vs `deliverable.deliverable_type` | 409 | `DELIVERABLE_MATRIX_TYPE_MISMATCH` |
| `matrix.version_purpose` ∉ `VersionPurpose` 13 值词表 | 409 | `DELIVERABLE_MATRIX_PURPOSE_INVALID` |

⚠️ **第二条为什么不是「矩阵目的 == 本次请求的目的」** ——
既有契约 `test_second_purpose_gets_rev_two` 要求「同一交付物换版本目的 ⇒ rev 递增」
⇒ ⇒ ⇒ 严格相等会把**合法流程拦死**（裁决自己写的「错则代价」）
⇒ ⇒ ⇒ 改成「矩阵声明的目的**必须是真目的**」（词表外 ⇒ 这张矩阵不服务于版本签发）。

## 位置 = 契约

闸放在**幂等探针之后、状态闸之后、版本目的闸之后** ⇒ ⇒ ⇒ 既有码
（`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE` / …）**永远先赢**
⇒ ⇒ ⇒ **既有前端分支零影响**。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DeliverableSignStatus
from app.models.deliverable import (
    Deliverable,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)

pytestmark = pytest.mark.asyncio


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    """issue 需登录（`current_actor` 无 header 直接 401）。DESIGNER 是签发方角色。"""
    return {"Authorization": f"Bearer {sample_user_token}"}


async def _make_matrix(db: AsyncSession, **overrides) -> SignatureMatrix:
    """建签署矩阵（`doc_type` / `version_purpose` 两列 = 本闸的比对面）。"""
    payload = {
        "matrix_name": f"矩阵-{uuid.uuid4().hex[:8]}",
        "module": "RECORD",
        "doc_type": "CALCULATION_BOOK",
        "version_purpose": "ISSUED_FOR_CONSTRUCTION",
        "steps_json": [
            {"step_order": 1, "sign_role": "DESIGNER", "required": True},
            {"step_order": 2, "sign_role": "REVIEWER", "required": True},
        ],
        "status": "ACTIVE",
    }
    payload.update(overrides)
    row = SignatureMatrix(**payload)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _make_deliverable(
    db: AsyncSession, project_id: uuid.UUID, *, matrix: SignatureMatrix
) -> Deliverable:
    """建交付物（最小必填集）+ 把矩阵绑到本项目。"""
    binding = ProjectSignatureMatrixBinding(
        project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
    )
    db.add(binding)
    row = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-DRAFT",
        doc_no_mode="MANUAL",
        title="泵计算书",
        current_rev="0",
        version_purpose="INTERNAL_REVIEW",
        sign_status=DeliverableSignStatus.DRAFT,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _issue(client, auth, deliverable_id, **body):
    payload = {"version_purpose": "ISSUED_FOR_CONSTRUCTION", **body}
    return await client.post(
        f"/api/v1/deliverables/{deliverable_id}/issue", headers=auth, json=payload
    )


async def test_matrix_doc_type_must_match_the_deliverable_type(
    client, auth, db_session, project_id
):
    """矩阵的 `doc_type` 与交付物类型不一致 ⇒ 409（矩阵不服务于这个目标）。"""
    matrix = await _make_matrix(db_session, doc_type="PUMP_DATASHEET")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(client, auth, d.deliverable_id)

    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "DELIVERABLE_MATRIX_TYPE_MISMATCH"


async def test_matrix_version_purpose_must_be_a_real_version_purpose(
    client, auth, db_session, project_id
):
    """矩阵声明的目的**不在 13 值版本目的词表里** ⇒ 409（这张矩阵不服务于版本签发）。

    ⚠️ `PUBLISHED` / `DRAFT` 是**矩阵词表**的值，**不是**版本目的
    ⇒ ⇒ ⇒ 拿它们当版本目的的矩阵不能用来签发版本。
    """
    matrix = await _make_matrix(db_session, version_purpose="PUBLISHED")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(client, auth, d.deliverable_id)

    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "DELIVERABLE_MATRIX_PURPOSE_INVALID"


async def test_matching_matrix_still_issues(
    client, auth, db_session, project_id
):
    """两列都对 ⇒ **行为零变化**（仍 200 + rev=1）。"""
    matrix = await _make_matrix(db_session)
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(client, auth, d.deliverable_id)

    assert resp.status_code == 200, resp.text
    assert resp.json()["rev"] == "1"


async def test_the_existing_idempotency_code_wins_over_the_new_gate(
    client, auth, db_session, project_id
):
    """⚠️ **位置 = 契约**：矩阵事后被改成不匹配 ⇒ 重复签发**仍**返既有码。

    ⇒ ⇒ ⇒ 幂等探针**先赢** ⇒ ⇒ ⇒ 前端既有分支（`DELIVERABLE_ALREADY_ISSUED`）零影响
    ⇒ ⇒ ⇒ 新闸**抢不到**既有请求的码。
    """
    matrix = await _make_matrix(db_session)
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    first = await _issue(client, auth, d.deliverable_id)
    assert first.status_code == 200, first.text

    # 矩阵事后被改成 doc_type 不匹配（数据漂移 / 手工改库）
    matrix.doc_type = "PUMP_DATASHEET"
    await db_session.commit()

    second = await _issue(client, auth, d.deliverable_id)

    assert second.status_code == 409, second.text
    assert second.json()["code"] == "DELIVERABLE_ALREADY_ISSUED"


async def test_the_new_codes_are_in_the_error_code_vocabulary(
    db_session, project_id
):
    """⚠️ 新码**必须**进 `/meta/error-codes` 词表 ⇒ 否则前端无分支可走。

    ⇒ ⇒ ⇒ 码是 `raise PcsError(code="…")` 的**字面量** ⇒ ⇒ ⇒ 词表（AST 派生）自动收。
    """
    from app.services.meta_service import get_error_codes

    codes = {c["code"]: c for c in get_error_codes()}

    assert "DELIVERABLE_MATRIX_TYPE_MISMATCH" in codes
    assert "DELIVERABLE_MATRIX_PURPOSE_INVALID" in codes
    assert codes["DELIVERABLE_MATRIX_TYPE_MISMATCH"]["http"] == 409
    assert codes["DELIVERABLE_MATRIX_PURPOSE_INVALID"]["http"] == 409


async def test_the_mismatch_gate_does_not_leave_a_version_row(
    client, auth, db_session, project_id
):
    """闸命中 ⇒ **没签出版本**（不是「签了但标错」）。"""
    from app.models.deliverable import DeliverableVersion

    matrix = await _make_matrix(db_session, doc_type="PUMP_DATASHEET")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(client, auth, d.deliverable_id)
    assert resp.status_code == 409, resp.text

    versions = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == d.deliverable_id
            )
        )
    ).scalars().all()
    assert versions == []
