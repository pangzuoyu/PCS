"""**签发链**矩阵解析（批 2 · Task 2b · 人裁 2026-12-18 §②③④）。

## 两条链 × 两种矩阵 × 两张绑定表

| 链 | 矩阵粒度 | 绑定表 | 解析函数 |
|---|---|---|---|
| 批准链（记录送审）| 项目 × 模块 | `project_signature_matrix_bindings`（**一个字都没动**）| `resolve_project_matrix` |
| 签发链（交付物签发）| **交付物类型 × 目的** | `project_issuance_matrix_bindings`（**本批新建**）| `resolve_issuance_matrix` |

## 为什么「按 (类型, 目的) 解析」是必须的

人裁：「当一个文件先发 IFD 时，应使用 IFD 的矩阵，在发 IFC 时，应适用 IFC 的
矩阵，因为理论上，虽然交付物是同一个类型，但是阶段不同，他的内容不同，用
同一个矩阵不合适。」⇒ ⇒ ⇒ **一交付物一张矩阵**（`deliverables.matrix_id`
NOT NULL）**装不下** ⇒ ⇒ ⇒ 必须按 (类型, 目的) 解析。

## 本文件钉的行为

1. **绑定**：幂等换绑 + **四道闸**（11 值 / ACTIVE / doc_type / 目的逐字相等）。
2. **解析**：**只认本项目的绑定** ⇒ ⇒ ⇒ 别的项目的矩阵**捡不走**
   （跨项目签署泄漏）。
3. **惰性建**：没绑 ⇒ 按 SPEC §2.4 建**内置默认模板**（固定名 ⇒ 全局只有
   一份）+ 建项目绑定行 ⇒ ⇒ ⇒ 「谁该签这一步」永远**有且只有一个答案**。
4. **逐值相等**：解析出的矩阵目的 ≠ 请求目的 ⇒ 409
   `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`（闸位见 `issue.py`）。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import (
    ProjectIssuanceMatrixBinding,
    SignatureMatrix,
)
from app.services.signature_matrix_service import SignatureMatrixService

pytestmark = pytest.mark.asyncio


async def _matrix(
    db: AsyncSession,
    *,
    doc_type: str = "CALCULATION_BOOK",
    version_purpose: str = "ISSUED_FOR_DESIGN",
    status: str = "ACTIVE",
) -> SignatureMatrix:
    """建一张矩阵（走**服务层** ⇒ 11 值守卫也生效）。"""
    matrix = await SignatureMatrixService.create_matrix(
        db,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type=doc_type,
        version_purpose=version_purpose,
        steps=[
            {"step_order": 1, "sign_role": "CHECKER", "required": True},
            {"step_order": 2, "sign_role": "APPROVER", "required": True},
        ],
        status=status,
    )
    await db.commit()
    return matrix


# ---------------------------------------------------------------------------
# 绑定
# ---------------------------------------------------------------------------


async def test_bind_creates_one_row_per_project_doc_type_purpose(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """绑定 ⇒ 一行（唯一键 = (project_id, doc_type, version_purpose)）。"""
    matrix = await _matrix(db_session)

    binding = await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=matrix.matrix_id,
    )
    await db_session.commit()

    assert binding.matrix_id == matrix.matrix_id
    rows = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == project_id
            )
        )
    ).scalars().all()
    assert len(rows) == 1


async def test_rebinding_updates_the_same_row(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """换绑 = 改**同一行** ⇒ ⇒ ⇒ 「谁该签这一步」不会有两个答案。

    ⚠️ 换绑的矩阵**必须同 (类型, 目的)** ⇒ ⇒ ⇒ 目的不同的矩阵**绑不上去**
    （那道闸见 `test_bind_rejects_a_purpose_mismatch`）。
    """
    first = await _matrix(db_session)
    second = await _matrix(db_session)

    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=first.matrix_id,
    )
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=second.matrix_id,
    )
    await db_session.commit()

    rows = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == project_id
            )
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].matrix_id == second.matrix_id


async def test_bind_rejects_a_purpose_that_is_not_a_signing_purpose(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ 内部审查 2 值**不属于签署** ⇒ ⇒ ⇒ 矩阵侧不许有（人裁 §③）。"""
    matrix = await _matrix(db_session)

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.bind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="INTER_DISCIPLINE_CHECK",
            matrix_id=matrix.matrix_id,
        )

    assert ei.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"
    assert ei.value.status == 422


async def test_bind_rejects_a_non_active_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """DRAFT / PENDING / OBSOLETE 的模板**不许接管生产签署**。"""
    matrix = await _matrix(db_session, status="DRAFT")

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.bind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
            matrix_id=matrix.matrix_id,
        )

    assert ei.value.code == "SIGNATURE_MATRIX_NOT_ACTIVE"
    assert ei.value.status == 422


async def test_bind_rejects_a_doc_type_mismatch(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """一张为设备表建的矩阵**不许**绑成计算书的签发矩阵。"""
    matrix = await _matrix(db_session, doc_type="PUMP_DATASHEET")

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.bind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
            matrix_id=matrix.matrix_id,
        )

    assert ei.value.code == "SIGNATURE_MATRIX_DOC_TYPE_MISMATCH"
    assert ei.value.status == 422


async def test_bind_rejects_a_wildcard_doc_type_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """存量通配矩阵（`doc_type="*"`）也**不许**绑成签发矩阵（严格逐字相等）。"""
    matrix = SignatureMatrix(
        matrix_name=f"通配矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="*",
        version_purpose="ISSUED_FOR_DESIGN",
        steps_json=[
            {"step_order": 1, "sign_role": "CHECKER", "required": True,
             "can_self_check": False, "can_skip": False},
        ],
        status="ACTIVE",
    )
    db_session.add(matrix)
    await db_session.commit()

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.bind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
            matrix_id=matrix.matrix_id,
        )

    assert ei.value.code == "SIGNATURE_MATRIX_DOC_TYPE_MISMATCH"
    assert ei.value.status == 422


async def test_create_rejects_wildcard_doc_type(db_session: AsyncSession):
    """建矩阵时 `doc_type="*"` ⇒ 422 `SIGNATURE_MATRIX_DOC_TYPE_INVALID`。"""
    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.create_matrix(
            db_session,
            matrix_name=f"通配矩阵-{uuid.uuid4().hex[:8]}",
            module="*",
            doc_type="*",
            version_purpose="ISSUED_FOR_DESIGN",
            steps=[{"step_order": 1, "sign_role": "CHECKER", "required": True}],
        )

    assert ei.value.code == "SIGNATURE_MATRIX_DOC_TYPE_INVALID"
    assert ei.value.status == 422


async def test_update_rejects_wildcard_doc_type(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """改矩阵时把 `doc_type` 改成 `*` ⇒ 同样 422 且原值不变。"""
    matrix = await _matrix(db_session)

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.update_matrix(
            db_session, matrix_id=matrix.matrix_id, doc_type="*"
        )

    assert ei.value.code == "SIGNATURE_MATRIX_DOC_TYPE_INVALID"
    assert ei.value.status == 422
    await db_session.refresh(matrix)
    assert matrix.doc_type == "CALCULATION_BOOK"


async def test_bind_rejects_a_purpose_mismatch(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ **逐值相等**（人裁 §④）：矩阵的目的 ≠ 绑定的目的 ⇒ 拒。

    ⇒ ⇒ ⇒ 不然签发时会拿到一张「目的不对」的矩阵去签正式版。
    """
    matrix = await _matrix(db_session, version_purpose="ISSUED_FOR_CONSTRUCTION")

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.bind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
            matrix_id=matrix.matrix_id,
        )

    assert ei.value.code == "SIGNATURE_MATRIX_PURPOSE_MISMATCH"
    assert ei.value.status == 422


# ---------------------------------------------------------------------------
# 解析
# ---------------------------------------------------------------------------


async def test_resolve_returns_the_bound_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    matrix = await _matrix(db_session)
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=matrix.matrix_id,
    )
    await db_session.commit()

    resolved = await SignatureMatrixService.resolve_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )

    assert resolved is not None
    assert resolved.matrix_id == matrix.matrix_id


async def test_resolve_does_not_leak_another_projects_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ **跨项目签署泄漏** ⇒ ⇒ ⇒ 解析**只认本项目**的绑定。"""
    other_project = uuid.uuid4()
    matrix = await _matrix(db_session)
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=other_project,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=matrix.matrix_id,
    )
    await db_session.commit()

    resolved = await SignatureMatrixService.resolve_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )

    assert resolved is None


async def test_resolve_rejects_a_bound_but_not_active_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """绑着的矩阵被改成 OBSOLETE ⇒ ⇒ ⇒ **响亮失败**（不静默换回默认）。"""
    matrix = await _matrix(db_session)
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=matrix.matrix_id,
    )
    await db_session.commit()

    matrix.status = "OBSOLETE"
    await db_session.commit()

    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.resolve_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
        )

    assert ei.value.code == "SIGNATURE_MATRIX_NOT_ACTIVE"
    assert ei.value.status == 409


# ---------------------------------------------------------------------------
# 惰性建（内置默认模板 · SPEC §2.4）
# ---------------------------------------------------------------------------


async def test_ensure_creates_the_builtin_matrix_and_the_binding_row(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """没绑 ⇒ 建**内置默认模板** + 建项目绑定行 ⇒ ⇒ ⇒ 幂等。"""
    matrix = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    await db_session.commit()

    # ⇒ ⇒ ⇒ 固定名 ⇒ 全局只有一份（不会每个项目建一张同名矩阵）
    assert matrix.matrix_name == "CALCULATION_BOOK_ISSUED_FOR_DESIGN"
    assert matrix.doc_type == "CALCULATION_BOOK"
    assert matrix.version_purpose == "ISSUED_FOR_DESIGN"
    assert matrix.status == "ACTIVE"
    assert SignatureMatrixService.parse_steps(matrix)

    rows = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == project_id
            )
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].matrix_id == matrix.matrix_id


async def test_ensure_is_idempotent(db_session: AsyncSession, project_id: uuid.UUID):
    """⚠️ `_get_or_create` 是「存在就不动」⇒ ⇒ ⇒ 第二次拿**同一张**。"""
    first = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    await db_session.commit()
    second = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    await db_session.commit()

    assert first.matrix_id == second.matrix_id
    rows = (
        await db_session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == project_id
            )
        )
    ).scalars().all()
    assert len(rows) == 1


async def test_ensure_does_not_override_a_manual_binding(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ **不覆盖**：人工绑的矩阵**不被内置模板夺走**
    ⇒ ⇒ ⇒ 「谁该签这一步」的决定权在人手里。
    """
    manual = await _matrix(db_session)
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=manual.matrix_id,
    )
    await db_session.commit()

    resolved = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    await db_session.commit()

    assert resolved.matrix_id == manual.matrix_id


async def test_ensure_reuses_the_existing_change_notice_matrix(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ `(CHANGE_NOTICE, ISSUED_FOR_CHANGE)` 复用**既有**内置行
    ⇒ ⇒ ⇒ 不建第二份 ⇒ ⇒ ⇒ 「同一个 (类型, 目的) 两张矩阵」不会发生。
    """
    matrix = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CHANGE_NOTICE",
        version_purpose="ISSUED_FOR_CHANGE",
    )
    await db_session.commit()

    assert matrix.matrix_name == "CHANGE_NOTICE_3_LEVEL"

    again = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CHANGE_NOTICE",
        version_purpose="ISSUED_FOR_CHANGE",
    )
    await db_session.commit()

    assert again.matrix_id == matrix.matrix_id


async def test_ensure_rejects_a_purpose_without_a_default_template(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ 目的不在 SPEC §2.4 映射表里 ⇒ ⇒ ⇒ **响亮失败**（不猜步骤）。

    ⇒ ⇒ ⇒ 猜出来的签署链是骗人的。
    """
    with pytest.raises(PcsError) as ei:
        await SignatureMatrixService.ensure_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="NOT_A_REAL_PURPOSE",
        )

    assert ei.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"
    assert ei.value.status == 422


# ---------------------------------------------------------------------------
# 解绑
# ---------------------------------------------------------------------------


async def test_unbind_reports_whether_a_row_was_removed(
    db_session: AsyncSession, project_id: uuid.UUID
):
    """解绑 ⇒ 真删一行 ⇒ `unbound=True`；再解 ⇒ `False`（**不是** 404）。"""
    matrix = await _matrix(db_session)
    await SignatureMatrixService.bind_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        matrix_id=matrix.matrix_id,
    )
    await db_session.commit()

    assert (
        await SignatureMatrixService.unbind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
        )
        is True
    )
    await db_session.commit()
    assert (
        await SignatureMatrixService.unbind_issuance_matrix(
            db_session,
            project_id=project_id,
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_DESIGN",
        )
        is False
    )


async def test_the_new_error_codes_are_in_the_error_code_vocabulary():
    """⚠️ 新码**必须**进 `/meta/error-codes` 词表 ⇒ 否则前端无分支可走。"""
    from app.services.meta_service import get_error_codes

    codes = {c["code"]: c for c in get_error_codes()}

    assert "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED" in codes
    assert "SIGNATURE_MATRIX_DOC_TYPE_INVALID" in codes
    assert "SIGNATURE_MATRIX_DOC_TYPE_MISMATCH" in codes
    assert "SIGNATURE_MATRIX_PURPOSE_MISMATCH" in codes
    assert "DELIVERABLE_MATRIX_PURPOSE_MISMATCH" in codes
    assert codes["DELIVERABLE_MATRIX_PURPOSE_MISMATCH"]["http"] == 409
