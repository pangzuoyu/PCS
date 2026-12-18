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

⚠️⚠️ **`version_purpose` 那一列从「只描述」变成「判定」**（人裁
2026-12-18 §①③④）—— **矩阵侧与版本侧是同一份定义**（13 值），矩阵侧
**允许集 = 11 值**（内部审查 2 值不属于签署）⇒ ⇒ ⇒ **逐值相等闸成立**：
签发时解析出的矩阵，其 `version_purpose` 必须与**本次请求的目的**逐字相等
⇒ ⇒ ⇒ 不等 ⇒ 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`。

⇒ ⚠️ **本文档的旧前提已作废**（2026-12-15 评审修复时是「矩阵侧自由词表
· 只描述不判定」，因为当时矩阵侧写的是 `DESIGN` / `PUBLISHED` / `DRAFT`
这些**不在版本侧 13 值里**的旧值）⇒ ⇒ ⇒ 现在那批旧值由迁移 `p10_029`
归一（`DESIGN → ISSUED_FOR_DESIGN` · `PUBLISHED → ISSUED_FOR_USE` ·
`DRAFT → INFORMATION_ONLY`）⇒ ⇒ ⇒ 归一后**就能比了**。

⇒ ⇒ ⇒ **写入侧同时加闸**（服务层）：矩阵的 `version_purpose` 必须 ∈
矩阵侧 11 值 ⇒ 否则 422 `SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED`
⇒ ⇒ ⇒ 旧值**再也写不进去** ⇒ ⇒ ⇒ 闸不会「拦下真实数据」。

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


async def test_matrix_with_another_purpose_does_not_sign_this_version(
    strict_client, auth, db_session, project_id
):
    """⚠️ 矩阵的 `version_purpose` **现在参与判定**（人裁 2026-12-18 §①③④）。

    矩阵目的 `DESIGN` ≠ 本次请求目的 `ISSUED_FOR_CONSTRUCTION`
    ⇒ ⇒ ⇒ **这张矩阵不是**这个阶段该用的矩阵 ⇒ ⇒ ⇒ 签发**不用它**
    ⇒ ⇒ ⇒ 解析器落到**内置默认模板**（SPEC §2.4）⇒ ⇒ ⇒ 仍能签发，
    但**签的是另一张矩阵** ⇒ ⇒ ⇒ 「哪一版谁签的」可追（快照记 matrix_id）。
    """
    from app.models.deliverable import DeliverableVersion

    matrix = await _make_matrix(db_session, version_purpose="DESIGN")
    d = await _make_deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, d.deliverable_id)

    assert resp.status_code == 200, resp.text
    version = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == d.deliverable_id
            )
        )
    ).scalars().one()
    snapshot = version.signature_summary_json or {}
    # ⇒ ⇒ ⇒ 快照记的**不是**那张目的不符的矩阵 ⇒ ⇒ ⇒ 逐值相等闸成立。
    assert snapshot.get("matrix_id") != str(matrix.matrix_id)
    assert snapshot.get("steps"), "签发必须有可签的步骤"


async def test_legacy_matrix_purpose_is_rejected_on_write(db_session):
    """⚠️ **写入侧闸**（人裁 §③）：旧值（`DESIGN` / `PUBLISHED` / `DRAFT`）
    **不在矩阵侧 11 值里** ⇒ ⇒ ⇒ 建 / 改矩阵时 422
    ⇒ ⇒ ⇒ 旧值**再也写不进去** ⇒ ⇒ ⇒ 「严格相等」不会拦下真实数据。
    """
    from app.services.exceptions import PcsError
    from app.services.signature_matrix_service import SignatureMatrixService

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.create_matrix(
            db_session,
            matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
            module="RECORD",
            doc_type="CALCULATION_BOOK",
            version_purpose="PUBLISHED",
            steps=[{"step_order": 1, "sign_role": "DESIGNER"}],
        )

    assert ei.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"
    assert ei.value.status == 422


async def test_internal_review_purpose_is_not_a_signing_purpose(db_session):
    """内部审查 2 值**不属于签署** ⇒ ⇒ ⇒ 矩阵侧**不许**有（11 值守卫）。"""
    from app.services.exceptions import PcsError
    from app.services.signature_matrix_service import SignatureMatrixService

    for purpose in ("INTER_DISCIPLINE_CHECK", "INTERNAL_REVIEW"):
        with pytest.raises(PcsError) as ei:
            await SignatureMatrixService.create_matrix(
                db_session,
                matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
                module="RECORD",
                doc_type="CALCULATION_BOOK",
                version_purpose=purpose,
                steps=[{"step_order": 1, "sign_role": "DESIGNER"}],
            )

        assert ei.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"
        assert ei.value.status == 422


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
