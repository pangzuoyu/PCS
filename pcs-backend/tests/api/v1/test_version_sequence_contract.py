"""批 J 的**契约层**用例：J-1 三个配置项 · J-2 手动版本代码 · J-3 改名（D-6）。

| 项 | 钉住的行为 |
|---|---|
| **J-1** | 三个配置列**有真读点**（版本序列回显端点）· 两个 enable 开关**有闸**（409）|
| **J-2** | 签发可带 `rev` ⇒ 校验器判「语法非法」⇒ 409 `VERSION_CODE_INVALID` |
| | 校验器判「不在序列内」⇒ 409 `VERSION_CODE_NOT_IN_SEQUENCE` |
| **J-3** | `description` ⇒ **`version_description`**（请求 + 响应 + 落库列）⇒ **旧名不许残留** |

## ⚠️ 为什么「旧名不许残留」也要断言

改名只改一半 ⇒ ⇒ ⇒ 前端还在发 `description` ⇒ ⇒ ⇒ **后端静默丢弃**
（若是 `extra="forbid"` 则 422，但请求模型**没开** forbid）⇒ ⇒ ⇒
用户以为写进去了 ⇒ ⇒ ⇒ 版本说明**凭空消失** ⇒ ⇒ ⇒ 且**没有任何报错**。
⇒ ⇒ ⇒ 所以请求侧与响应侧都钉「只有 `version_description`」。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DeliverableSignStatus
from app.models.config_domain import NumberingTemplate
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.project import Project, Workspace

pytestmark = pytest.mark.asyncio


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


async def _make_matrix(db: AsyncSession) -> SignatureMatrix:
    row = SignatureMatrix(
        matrix_name="版本序列矩阵",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=[
            {"step_order": 1, "sign_role": "DESIGNER", "required": True},
        ],
        status="ACTIVE",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _make_template(db: AsyncSession) -> NumberingTemplate:
    row = NumberingTemplate(
        template_name="版本序列编号模板",
        description="DELIVERABLE",
        segments_json=[{"source": "SEQ", "type": "SEQUENCE"}],
        separator="-",
        status="ACTIVE",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _make_deliverable(
    db: AsyncSession, project_id: uuid.UUID, **overrides
) -> Deliverable:
    binding = (
        await db.execute(
            select(ProjectSignatureMatrixBinding).where(
                ProjectSignatureMatrixBinding.project_id == project_id,
                ProjectSignatureMatrixBinding.module == "RECORD",
            )
        )
    ).scalar_one_or_none()
    matrix = overrides.pop("matrix", None)
    if matrix is None:
        matrix = await db.get(SignatureMatrix, binding.matrix_id) if binding else None
    if matrix is None:
        matrix = await _make_matrix(db)
        db.add(
            ProjectSignatureMatrixBinding(
                project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
            )
        )
        await db.commit()
    payload = {
        "matrix_id": matrix.matrix_id,
        "project_id": project_id,
        "deliverable_type": "CALCULATION_BOOK",
        "scope_type": "PROJECT_ALL",
        "scope_value": str(uuid.uuid4())[:8],
        "doc_no": "CB-DRAFT",
        "doc_no_mode": "MANUAL",
        "title": "版本序列计算书",
        "current_rev": "0",
        "version_purpose": "INTERNAL_REVIEW",
        "sign_status": DeliverableSignStatus.DRAFT,
    }
    payload.update(overrides)
    row = Deliverable(**payload)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _issue(strict_client, auth, deliverable_id, **body):
    payload = {"version_purpose": "ISSUED_FOR_CONSTRUCTION", **body}
    return await strict_client.post(
        f"/api/v1/deliverables/{deliverable_id}/issue", headers=auth, json=payload
    )


async def _ensure_project(db: AsyncSession, project_id: uuid.UUID) -> Project:
    """⚠️ `project_id` fixture 只**授权**，不建 `projects` 行
    ⇒ ⇒ ⇒ 项目级端点（版本序列回显）会 404 ⇒ ⇒ ⇒ 这里补建一行。"""
    project = await db.get(Project, project_id)
    if project is not None:
        return project
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{project_id.hex[:8]}")
    db.add(ws)
    await db.flush()
    project = Project(
        project_id=project_id,
        project_no=f"P-{project_id.hex[:8]}",
        project_name="版本序列项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def _set_sequence_flags(
    db: AsyncSession,
    project_id: uuid.UUID,
    *,
    enable_as_built: bool | None = None,
    enable_information_only: bool | None = None,
    sequence_name: str | None = None,
) -> None:
    project = await _ensure_project(db, project_id)
    if enable_as_built is not None:
        project.version_sequence_enable_as_built = enable_as_built
    if enable_information_only is not None:
        project.version_sequence_enable_information_only = enable_information_only
    if sequence_name is not None:
        project.version_sequence_name = sequence_name
    await db.commit()


# ---------------------------------------------------------------------------
# J-1a：两个 enable 开关**有闸**（否则就是「写而不读」的死配置）
# ---------------------------------------------------------------------------


class TestEnableFlagsHaveGates:
    async def test_as_built_disabled_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        await _set_sequence_flags(db_session, project_id, enable_as_built=False)
        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(
            strict_client, auth, d.deliverable_id, version_purpose="AS_BUILT"
        )

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "VERSION_AS_BUILT_DISABLED"

    async def test_information_only_disabled_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        await _set_sequence_flags(
            db_session, project_id, enable_information_only=False
        )
        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(
            strict_client, auth, d.deliverable_id, version_purpose="INFORMATION_ONLY"
        )

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "VERSION_INFORMATION_ONLY_DISABLED"

    async def test_null_flags_mean_enabled(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ **三态 → 二态**：DB 列可空 ⇒ `None` = 默认**启用**
        ⇒ ⇒ ⇒ 存量行（迁移后为 NULL）行为**与迁移前一致**。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(
            strict_client, auth, d.deliverable_id, version_purpose="AS_BUILT"
        )

        assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# J-1b：`sequence_name` 有真读点（否则是死配置）
# ---------------------------------------------------------------------------


class TestVersionSequenceEndpoint:
    async def test_returns_default_sequence_name(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        await _ensure_project(db_session, project_id)

        resp = await strict_client.get(
            f"/api/v1/projects/{project_id}/version-sequence", headers=auth
        )

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["sequence_name"] == "STANDARD"
        assert body["enable_as_built"] is True
        assert body["enable_information_only"] is True

    async def test_reflects_the_stored_configuration(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        await grant_actor_project("test-user", project_id)
        await _set_sequence_flags(
            db_session,
            project_id,
            enable_as_built=False,
            enable_information_only=False,
            sequence_name="CUSTOM",
        )

        resp = await strict_client.get(
            f"/api/v1/projects/{project_id}/version-sequence", headers=auth
        )

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["sequence_name"] == "CUSTOM"
        assert body["enable_as_built"] is False
        assert body["enable_information_only"] is False


# ---------------------------------------------------------------------------
# J-2：手动指定版本代码
# ---------------------------------------------------------------------------


class TestManualRev:
    async def test_manual_rev_is_used(self, strict_client, grant_actor_project, auth, db_session, project_id):
        """⚠️ **手动指定** ⇒ 落库的就是用户给的那个（不是自动序列的下一个）。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(strict_client, auth, d.deliverable_id, rev="5")

        assert resp.status_code == 200, resp.text
        assert resp.json()["rev"] == "5"

    async def test_invalid_manual_rev_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ 语法非法 ⇒ ⇒ ⇒ 409 `VERSION_CODE_INVALID`。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(strict_client, auth, d.deliverable_id, rev="rev-7")

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "VERSION_CODE_INVALID"

    async def test_manual_rev_out_of_sequence_is_rejected(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ 语法合法但**不在序列内**（重复）⇒ ⇒ ⇒ 409 `VERSION_CODE_NOT_IN_SEQUENCE`。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)
        first = await _issue(strict_client, auth, d.deliverable_id)
        assert first.status_code == 200, first.text

        # ⚠️ **必须换版本目的** ⇒ 同目的再签一次会撞幂等探针
        #    （`DELIVERABLE_ALREADY_ISSUED`）⇒ ⇒ ⇒ 那样测的就不是版本代码校验了
        resp = await _issue(
            strict_client,
            auth,
            d.deliverable_id,
            version_purpose="ISSUED_FOR_USE",
            rev="1",
        )

        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "VERSION_CODE_NOT_IN_SEQUENCE"

    async def test_omitted_rev_keeps_the_automatic_sequence(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ 不给 `rev` ⇒ ⇒ ⇒ 走**自动序列**（老行为不变）。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(strict_client, auth, d.deliverable_id)

        assert resp.status_code == 200, resp.text
        assert resp.json()["rev"] == "1"


# ---------------------------------------------------------------------------
# J-3：`description` ⇒ `version_description`
# ---------------------------------------------------------------------------


class TestVersionDescriptionRename:
    async def test_version_description_is_stored(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ 请求里的 `version_description` ⇒ ⇒ ⇒ 落到**版本行**。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(
            strict_client, auth, d.deliverable_id, version_description="第一版说明"
        )

        assert resp.status_code == 200, resp.text
        version = (
            await db_session.execute(
                select(DeliverableVersion).where(
                    DeliverableVersion.deliverable_id == d.deliverable_id
                )
            )
        ).scalar_one()
        assert version.version_description == "第一版说明"

    async def test_old_field_name_is_not_accepted(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ **旧名不许再被接受**（D-6）⇒ ⇒ ⇒ 发 `description` 不许落库。

        ⇒ ⇒ ⇒ 若哪天把 `description` 加回来当别名 ⇒ ⇒ ⇒ 本用例红。
        """




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)

        resp = await _issue(
            strict_client, auth, d.deliverable_id, description="旧字段名"
        )

        assert resp.status_code == 200, resp.text
        version = (
            await db_session.execute(
                select(DeliverableVersion).where(
                    DeliverableVersion.deliverable_id == d.deliverable_id
                )
            )
        ).scalar_one()
        assert version.version_description != "旧字段名"

    async def test_versions_endpoint_exposes_version_description(
        self, strict_client, grant_actor_project, auth, db_session, project_id
    ):
        """⚠️ 响应侧也是 `version_description`（不是 `description`）。"""




        await grant_actor_project("test-user", project_id)

        d = await _make_deliverable(db_session, project_id)
        await _issue(strict_client, auth, d.deliverable_id, version_description="说明文本")

        resp = await strict_client.get(
            f"/api/v1/deliverables/{d.deliverable_id}/versions", headers=auth
        )

        assert resp.status_code == 200, resp.text
        item = resp.json()[0]
        assert item["version_description"] == "说明文本"
        assert "description" not in item
