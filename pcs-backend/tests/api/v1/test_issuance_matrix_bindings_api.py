"""**签发链**矩阵绑定的端点面（批 2 · Task 2b）。

## 面清单

| 端点 | 作用 | 权限 |
|---|---|---|
| `GET /projects/{id}/issuance-matrix-bindings` | 列本项目在 (类型 × 目的) 上绑的矩阵 | 读角色 + 项目授权 |
| `POST /projects/{id}/issuance-matrix-bindings` | 绑定 / 换绑 | 全局角色 + 项目授权 + **项目负责人** |
| `DELETE /projects/{id}/issuance-matrix-bindings/{doc_type}/{purpose}` | 解绑 | 同上 |

⚠️ 与**批准链**那组端点（`/projects/{id}/signature-matrices`）**分开**
⇒ ⇒ ⇒ 两条链**互不影响** ⇒ ⇒ ⇒ 批准链那张表**一个字都没动**。

## ⚠️ 人裁 §② 的核心场景（本文件最重要的一条）

「当一个文件先发 IFD 时，应使用 IFD 的矩阵，在发 IFC 时，应适用 IFC 的矩阵
……虽然交付物是同一个类型，但是阶段不同，他的内容不同，用同一个矩阵不合适」
⇒ ⇒ ⇒ **同一个交付物 · 两版 · 两张矩阵 · 两条签署链** ⇒ ⇒ ⇒ 快照隔离
（每版冻自己的步骤 ⇒ 改矩阵不影响在飞的版本）。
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
    DeliverableVersion,
    SignatureMatrix,
)
from app.services.signature_matrix_service import SignatureMatrixService

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def auth(
    sample_user_token: str, grant_actor_project, project_id
) -> dict[str, str]:
    """issue / 绑矩阵需登录 + 项目授权。

    ⚠️ 绑 / 解绑要 **项目负责人**（`require_project_role("PROJECT_LEAD")`）
    ⇒ ⇒ ⇒ 这里显式授 `PROJECT_LEAD`（签发本身只要项目成员 + 全局角色）。
    """
    await grant_actor_project("test-user", project_id, role_in_project="PROJECT_LEAD")
    return {"Authorization": f"Bearer {sample_user_token}"}


async def _matrix(
    db: AsyncSession,
    *,
    doc_type: str,
    version_purpose: str,
    roles: tuple[str, ...] = ("CHECKER", "APPROVER"),
) -> SignatureMatrix:
    matrix = await SignatureMatrixService.create_matrix(
        db,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type=doc_type,
        version_purpose=version_purpose,
        steps=[
            {"step_order": i + 1, "sign_role": role, "required": True}
            for i, role in enumerate(roles)
        ],
        status="ACTIVE",
    )
    await db.commit()
    return matrix


async def _deliverable(
    db: AsyncSession, project_id: uuid.UUID, *, matrix: SignatureMatrix
) -> Deliverable:
    row = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-BIND-DRAFT",
        doc_no_mode="MANUAL",
        title="计算书",
        current_rev="0",
        version_purpose="INTERNAL_REVIEW",
        sign_status=DeliverableSignStatus.DRAFT,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _issue(strict_client, auth, deliverable_id, version_purpose):
    return await strict_client.post(
        f"/api/v1/deliverables/{deliverable_id}/issue",
        headers=auth,
        json={"version_purpose": version_purpose},
    )


# ---------------------------------------------------------------------------
# 绑定端点
# ---------------------------------------------------------------------------


async def test_bind_list_and_unbind(
    strict_client, auth, db_session: AsyncSession, project_id: uuid.UUID
):
    """绑定 ⇒ 列表里能看到（带步骤）⇒ 解绑 ⇒ 空列表。"""
    matrix = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        roles=("CHECKER", "REVIEWER", "APPROVER"),
    )

    bound = await strict_client.post(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings",
        headers=auth,
        json={
            "doc_type": "CALCULATION_BOOK",
            "version_purpose": "ISSUED_FOR_DESIGN",
            "matrix_id": str(matrix.matrix_id),
        },
    )
    assert bound.status_code == 200, bound.text
    assert bound.json()["matrix_id"] == str(matrix.matrix_id)

    listed = await strict_client.get(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings", headers=auth
    )
    assert listed.status_code == 200, listed.text
    items = listed.json()
    assert len(items) == 1
    assert items[0]["doc_type"] == "CALCULATION_BOOK"
    assert items[0]["version_purpose"] == "ISSUED_FOR_DESIGN"
    assert [s["sign_role"] for s in items[0]["steps"]] == [
        "CHECKER",
        "REVIEWER",
        "APPROVER",
    ]

    unbound = await strict_client.delete(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings"
        "/CALCULATION_BOOK/ISSUED_FOR_DESIGN",
        headers=auth,
    )
    assert unbound.status_code == 200, unbound.text
    assert unbound.json()["unbound"] is True

    listed_again = await strict_client.get(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings", headers=auth
    )
    assert listed_again.json() == []


async def test_bind_rejects_a_purpose_mismatch(
    strict_client, auth, db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ 逐值相等（人裁 §④）⇒ 端点上也拒（422）。"""
    matrix = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
    )

    resp = await strict_client.post(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings",
        headers=auth,
        json={
            "doc_type": "CALCULATION_BOOK",
            "version_purpose": "ISSUED_FOR_DESIGN",
            "matrix_id": str(matrix.matrix_id),
        },
    )

    assert resp.status_code == 422, resp.text
    assert resp.json()["code"] == "SIGNATURE_MATRIX_PURPOSE_MISMATCH"


async def test_bind_on_another_project_is_404(
    strict_client, auth, db_session: AsyncSession
):
    """⚠️ 别的项目 ⇒ **404**（与「不存在」逐字同形）⇒ 枚举不出。"""
    matrix = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )

    resp = await strict_client.post(
        f"/api/v1/projects/{uuid.uuid4()}/issuance-matrix-bindings",
        headers=auth,
        json={
            "doc_type": "CALCULATION_BOOK",
            "version_purpose": "ISSUED_FOR_DESIGN",
            "matrix_id": str(matrix.matrix_id),
        },
    )

    assert resp.status_code == 404, resp.text


# ---------------------------------------------------------------------------
# ⚠️ 人裁 §② 的核心场景：同一个交付物 · 两版 · 两张矩阵
# ---------------------------------------------------------------------------


async def test_one_deliverable_two_purposes_two_signing_chains(
    strict_client, auth, db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️⚠️ **人裁 §② 的核心**：先发 IFD 用 IFD 的矩阵，再发 IFC 用 IFC 的。

    ⇒ ⇒ ⇒ 两版的快照**矩阵不同**、**步骤不同** ⇒ ⇒ ⇒ 两条签署链彼此隔离。
    """
    ifd = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        roles=("CHECKER", "REVIEWER", "APPROVER"),
    )
    ifc = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        roles=("CHECKER", "APPROVER"),
    )
    for matrix in (ifd, ifc):
        await strict_client.post(
            f"/api/v1/projects/{project_id}/issuance-matrix-bindings",
            headers=auth,
            json={
                "doc_type": "CALCULATION_BOOK",
                "version_purpose": matrix.version_purpose,
                "matrix_id": str(matrix.matrix_id),
            },
        )

    deliverable = await _deliverable(db_session, project_id, matrix=ifd)

    first = await _issue(strict_client, auth, deliverable.deliverable_id, "ISSUED_FOR_DESIGN")
    assert first.status_code == 200, first.text
    second = await _issue(
        strict_client, auth, deliverable.deliverable_id, "ISSUED_FOR_CONSTRUCTION"
    )
    assert second.status_code == 200, second.text

    versions = (
        await db_session.execute(
            select(DeliverableVersion)
            .where(DeliverableVersion.deliverable_id == deliverable.deliverable_id)
            .order_by(DeliverableVersion.created_at)
        )
    ).scalars().all()
    assert len(versions) == 2

    snapshots = {v.version_purpose: (v.signature_summary_json or {}) for v in versions}

    ifd_snapshot = snapshots["ISSUED_FOR_DESIGN"]
    ifc_snapshot = snapshots["ISSUED_FOR_CONSTRUCTION"]

    # ⇒ ⇒ ⇒ 两版**各用自己的矩阵**
    assert ifd_snapshot["matrix_id"] == str(ifd.matrix_id)
    assert ifc_snapshot["matrix_id"] == str(ifc.matrix_id)

    # ⇒ ⇒ ⇒ 两版的**步骤不同** ⇒ ⇒ ⇒ 签署链彼此隔离
    assert [s["sign_role"] for s in ifd_snapshot["steps"]] == [
        "CHECKER",
        "REVIEWER",
        "APPROVER",
    ]
    assert [s["sign_role"] for s in ifc_snapshot["steps"]] == ["CHECKER", "APPROVER"]


async def test_issuing_with_a_purpose_that_has_no_matrix_falls_back_to_the_builtin(
    strict_client, auth, db_session: AsyncSession, project_id: uuid.UUID
):
    """⚠️ 没绑 ⇒ 惰性建**内置默认模板**（SPEC §2.4）⇒ ⇒ ⇒ 仍能签发。

    ⇒ ⇒ ⇒ 存量项目**没有签发矩阵也签得出**（这正是迁移不搬存量行的原因）。
    """
    matrix = await _matrix(
        db_session,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    # ⚠️ 交付物自带的那张矩阵**必须已绑到本项目**（`DELIVERABLE_MATRIX_UNBOUND`
    #    闸在签发链之前）⇒ ⇒ ⇒ 这里按 IFD 档绑一次（**不影响** AS_BUILT 的解析）。
    bound = await strict_client.post(
        f"/api/v1/projects/{project_id}/issuance-matrix-bindings",
        headers=auth,
        json={
            "doc_type": "CALCULATION_BOOK",
            "version_purpose": "ISSUED_FOR_DESIGN",
            "matrix_id": str(matrix.matrix_id),
        },
    )
    assert bound.status_code == 200, bound.text
    deliverable = await _deliverable(db_session, project_id, matrix=matrix)

    resp = await _issue(strict_client, auth, deliverable.deliverable_id, "AS_BUILT")

    assert resp.status_code == 200, resp.text
    version = (
        await db_session.execute(
            select(DeliverableVersion).where(
                DeliverableVersion.deliverable_id == deliverable.deliverable_id
            )
        )
    ).scalars().one()
    snapshot = version.signature_summary_json or {}
    # ⇒ ⇒ ⇒ 用的是内置模板 ⇒ 不是交付物自带的那张
    assert snapshot["matrix_id"] != str(matrix.matrix_id)
    assert snapshot["steps"]
