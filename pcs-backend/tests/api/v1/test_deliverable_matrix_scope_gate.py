"""签署矩阵的 `doc_type` / `version_purpose` **不再���死词表**（`TODO-291` #9）。

## 为什么要有这道闸

签署矩阵有两列：`doc_type`（这张矩阵签哪类文件）与 `version_purpose`
（这张矩阵按哪个版本目的选步骤）。此前这两列**只被回显** ⇒ ⇒ ⇒
「矩阵按版本目的选步骤」这句话在实现里**是空的** ⇒ ⇒ ⇒
ADR-0007 一类「按目的分流」的口径**没有落点** ⇒ ⇒ ⇒ 降级成描述字段 = 骗人。

⇒ 裁决（人 · 2026-12-14 §3）：**在闸里比对**，不匹配 ⇒ **409**
（语义 = 「这条矩阵不服务于这个目标」⇒ 属**业务冲突**，不是权限、不是校验）。

## 唯一一道比对

| 比对 | 不匹配 ⇒ | 码 |
|---|---|---|
| `matrix.doc_type` vs `deliverable.deliverable_type` | 409 | `DELIVERABLE_MATRIX_TYPE_MISMATCH` |

⚠️⚠️ **`version_purpose` 那一列只描述、不判定**（2026-12-15 评审修复）——
⚠️ **矩阵的目的词表 ≠ 交付物的版本目的词表**：矩阵侧是 `DESIGN` / `PUBLISHED` /
`DRAFT` / `ISSUED_FOR_CHANGE`（E2E 种子矩阵就写 `DESIGN`）⇒ ⇒ ⇒ 拿交付物的
13 值版本目的词表去卡矩阵 ⇒ ⇒ ⇒ **拦下真实数据**（评审 Important ①）
⇒ ⇒ ⇒ 也**比不了**「矩阵目的 == 本次请求的目的」（既有契约
`test_second_purpose_gets_rev_two` 要求同一交付物换目的 ⇒ rev 递增
⇒ ⇒ ⇒ 严格相等 = 把合法流程拦死）。

## 位置 = 契约

闸放在**幂等探针之后、状态闸之后、版本目的闸之后** ⇒ ⇒ ⇒ 既有码
（`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE` / …）**永远先赢**
⇒ ⇒ ⇒ **既有前端分支零影响**。

## 写入侧闸（评审 Important ②）

`doc_type` 是**自由文本** ⇒ 改它会让**已绑定的交付物永久签不出去**
⇒ ⇒ ⇒ `SignatureMatrixService.update_matrix` 在**写入时**就拒
（409 `SIGNATURE_MATRIX_DOC_TYPE_IN_USE`）。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DeliverableSignStatus
from app.models.deliverable import (
    Deliverable,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def auth(
    sample_user_token: str, grant_actor_project, project_id
) -> dict[str, str]:
    """issue 需登录（`current_actor` 无 header 直接 401）。DESIGNER 是签发方角色。

    ⚠️ 本文件用 **`strict_client`**（不 mock 项目守卫）⇒ ⇒ ⇒ 必须**显式**给
    签发方（`sample_user_token` 的 `sub` = `test-user`）建一条 `UserProject` 行
    ⇒ ⇒ ⇒ 否则请求会被真实项目守卫打成 404（那不是缺陷，是没授权）。
    """
    await grant_actor_project("test-user", project_id)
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


async def _issue(strict_client, auth, deliverable_id, **body):
    payload = {"version_purpose": "ISSUED_FOR_CONSTRUCTION", **body}
    return await strict_client.post(
        f"/api/v1/deliverables/{deliverable_id}/issue", headers=auth, json=payload
    )


async def test_matrix_doc_type_must_match_the_deliverable_type(
    strict_client, auth, db_session, project_id
):
    """矩阵的 `doc_type` 与交付物类型不一致 ⇒ 409（矩阵不服务于这个目标）。"""
    matrix = await _make_matrix(db_session, doc_type="PUMP_DATASHEET")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)

    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "DELIVERABLE_MATRIX_TYPE_MISMATCH"


async def test_matrix_version_purpose_is_descriptive_only(
    strict_client, auth, db_session, project_id
):
    """⚠️ 矩阵的 `version_purpose` 是**矩阵自己的词表**（`DESIGN` / `PUBLISHED` / `DRAFT`）
    ⇒ ⇒ ⇒ **不是**交付物的版本目的词表（13 值 `VersionPurpose`）
    ⇒ ⇒ ⇒ 拿版本目的词表去卡矩阵 ⇒ **会拦下真实数据**
    （E2E 种子矩阵 `E2E_FLOWS_RECORD_3_LEVEL` 就写 `DESIGN`）
    ⇒ ⇒ ⇒ 该列**只描述、不判定** ⇒ ⇒ ⇒ 闸只比 `doc_type`。
    """
    matrix = await _make_matrix(db_session, version_purpose="DESIGN")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)

    assert resp.status_code == 200, resp.text


async def test_matrix_published_purpose_still_issues(
    strict_client, auth, db_session, project_id
):
    """`PUBLISHED` / `DRAFT` 是**矩阵词表**的值 ⇒ ⇒ ⇒ 同样**不拦**。"""
    matrix = await _make_matrix(db_session, version_purpose="PUBLISHED")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)

    assert resp.status_code == 200, resp.text


async def test_matching_matrix_still_issues(
    strict_client, auth, db_session, project_id
):
    """两列都对 ⇒ **行为零变化**（仍 200 + rev=1）。"""
    matrix = await _make_matrix(db_session)
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)

    assert resp.status_code == 200, resp.text
    assert resp.json()["rev"] == "1"


async def test_the_existing_idempotency_code_wins_over_the_new_gate(
    strict_client, auth, db_session, project_id
):
    """⚠️ **位置 = 契约**：矩阵事后被改成不匹配 ⇒ 重复签发**仍**返既有码。

    ⇒ ⇒ ⇒ 幂等探针**先赢** ⇒ ⇒ ⇒ 前端既有分支（`DELIVERABLE_ALREADY_ISSUED`）零影响
    ⇒ ⇒ ⇒ 新闸**抢不到**既有请求的码。
    """
    matrix = await _make_matrix(db_session)
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    first = await _issue(strict_client, auth, d.deliverable_id)
    assert first.status_code == 200, first.text

    # 矩阵事后被改成 doc_type 不匹配（数据漂移 / 手工改库）
    matrix.doc_type = "PUMP_DATASHEET"
    await db_session.commit()

    second = await _issue(strict_client, auth, d.deliverable_id)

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
    assert codes["DELIVERABLE_MATRIX_TYPE_MISMATCH"]["http"] == 409


async def test_the_mismatch_gate_does_not_leave_a_version_row(
    strict_client, auth, db_session, project_id
):
    """闸命中 ⇒ **没签出版本**（不是「签了但标错」）。"""
    from app.models.deliverable import DeliverableVersion

    matrix = await _make_matrix(db_session, doc_type="PUMP_DATASHEET")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)
    assert resp.status_code == 409, resp.text

    versions = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == d.deliverable_id
            )
        )
    ).scalars().all()
    assert versions == []


# ---------------------------------------------------------------------------
# 写入侧闸（评审 Important ②）：矩阵被**已绑定的交付物**用着时，
# 改 `doc_type` 会让那些交付物**永远签不出去** ⇒ ⇒ ⇒ 写入时就该拒。
# ---------------------------------------------------------------------------


async def test_changing_doc_type_of_a_bound_matrix_is_rejected(
    db_session, project_id
):
    """矩阵已绑着交付物 ⇒ 改 `doc_type` ⇒ 409（否则那些交付物**永久签不出**）。

    ⚠️ 此前 `doc_type` 是**自由文本**、可随手改 ⇒ ⇒ ⇒ 改完之后**每个**用这张
    矩阵的交付物都会在签发时 409 ⇒ ⇒ ⇒ 而**唯一**的恢复办法是把矩阵改回去
    ⇒ ⇒ ⇒ 必须在**写入时**就拦住。
    """
    from app.services.exceptions import PcsError
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await _make_matrix(db_session, doc_type="CALCULATION_BOOK")
    await _make_deliverable(db_session, project_id, matrix=matrix)

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.update_matrix(
            db_session, matrix_id=matrix.matrix_id, doc_type="PUMP_DATASHEET"
        )

    assert ei.value.code == "SIGNATURE_MATRIX_DOC_TYPE_IN_USE"
    assert ei.value.status == 409


async def test_changing_doc_type_of_an_unbound_matrix_is_allowed(db_session):
    """**没被交付物用着**的矩阵 ⇒ 改 `doc_type` 照旧（自由文本语义不变）。"""
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await _make_matrix(db_session, doc_type="CALCULATION_BOOK")

    updated = await SignatureMatrixService.update_matrix(
        db_session, matrix_id=matrix.matrix_id, doc_type="PUMP_DATASHEET"
    )

    assert updated.doc_type == "PUMP_DATASHEET"


async def test_changing_doc_type_to_the_same_value_is_allowed(db_session, project_id):
    """改成**同一个值**（幂等编辑）⇒ 不该被拒。"""
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await _make_matrix(db_session, doc_type="CALCULATION_BOOK")
    await _make_deliverable(db_session, project_id, matrix=matrix)

    updated = await SignatureMatrixService.update_matrix(
        db_session, matrix_id=matrix.matrix_id, doc_type="CALCULATION_BOOK"
    )

    assert updated.doc_type == "CALCULATION_BOOK"
