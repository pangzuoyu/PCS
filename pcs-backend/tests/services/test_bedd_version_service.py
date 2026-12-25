"""BEDD 版本服务测试：展平 / 差异 / 导入合并 / 创建送审 / 批准发布。"""
from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.models.bedd import BeddRevision
from app.models.project import Project, Workspace
from app.services.actors import Actor
from app.services.bedd_version_service import (
    BeddRevisionSource,
    create_revision_and_submit,
    diff_document,
    flatten_document,
    merge_import_document,
    publish_approved_bedd_revision,
    sparse_document,
)
from app.services.exceptions import PcsError
from app.services.signature_matrix_service import SignatureMatrixService

pytestmark = pytest.mark.asyncio


async def _mk_project(db_session, owner_id: uuid.UUID) -> Project:
    ws = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        owner_id=owner_id,
        name="bedd-version-test",
        status="ACTIVE",
    )
    db_session.add(ws)
    await db_session.flush()
    project = Project(
        project_id=uuid.uuid4(),
        project_no=f"P-{uuid.uuid4().hex[:6]}",
        project_name="bedd-version-test",
        owner_company="t",
        location="t",
        project_type="test",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=ws.workspace_id,
    )
    db_session.add(project)
    await db_session.commit()
    return project


async def _bind_matrix(db_session, project_id: uuid.UUID) -> None:
    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="RECORD",
        version_purpose="ISSUED_FOR_USE",
        steps=[{"step_order": 1, "sign_role": "CHECKER"}],
        status="ACTIVE",
    )
    await SignatureMatrixService.bind_to_project(
        db_session, project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
    )
    await db_session.commit()


class TestDocumentHelpers:
    async def test_sparse_drops_empty_and_keeps_zero(self):
        sparse = sparse_document(
            {
                "meteorology": {"temperature": 0, "rainfall": "", "wind": None},
                "utilities": {"steam": "  ", "utility_streams": [], "electrical_specs": {}},
            }
        )
        assert sparse == {"meteorology": {"temperature": 0}}

    async def test_flatten_follows_field_order(self):
        flat = flatten_document({"meteorology": {"temperature": 20}})
        keys = list(flat)
        assert keys[0] == "meteorology.temperature"
        assert keys.index("meteorology.temperature") < keys.index("meteorology.altitude")

    async def test_diff_added_changed_removed(self):
        old = {
            "meteorology": {"temperature": 20, "wind_direction": "NE"},
        }
        new = {
            "meteorology": {"temperature": 25, "altitude": 10},
        }
        changes = diff_document(old, new)
        by_field = {c["field"]: c for c in changes}
        assert by_field["temperature"]["change_type"] == "changed"
        assert by_field["temperature"]["old_value"] == 20
        assert by_field["temperature"]["new_value"] == 25
        assert by_field["altitude"]["change_type"] == "added"
        assert by_field["wind_direction"]["change_type"] == "removed"
        assert by_field["wind_direction"]["new_value"] is None
        assert by_field["temperature"]["group_label"]

    async def test_diff_ignores_blank_and_equal(self):
        old = {"meteorology": {"temperature": 20, "rainfall": None}}
        new = {"meteorology": {"temperature": 20, "rainfall": ""}}
        assert diff_document(old, new) == []

    async def test_merge_keeps_unmapped_fields(self):
        base = {
            "meteorology": {"temperature": 20, "wind_direction": "NE"},
            "flare": {"back_pressure": 101.3},
        }
        parsed = {"meteorology": {"temperature": 25}}
        merged = merge_import_document(base, parsed)
        assert merged["meteorology"] == {"temperature": 25, "wind_direction": "NE"}
        assert merged["flare"] == {"back_pressure": 101.3}


class TestRevisionLifecycle:
    async def test_create_revision_submits_and_keeps_active_document(
        self, db_session
    ):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        project.bedd_json = {"meteorology": {"temperature": 20}}
        await db_session.commit()
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")

        revision = await create_revision_and_submit(
            db_session,
            project,
            {"meteorology": {"temperature": 25}},
            BeddRevisionSource(source_type="MANUAL", source_filename="manual"),
            actor,
        )
        await db_session.commit()

        assert revision.version_no == 1
        assert revision.sign_status == RecordSignStatus9.IN_APPROVAL
        assert revision.record_hash
        assert revision.approval_role == "CHECKER"
        assert revision.approval_depth == 1
        assert revision.change_summary_json[0]["change_type"] == "changed"
        await db_session.refresh(project)
        assert project.bedd_json == {"meteorology": {"temperature": 20}}

    async def test_import_revision_merges_and_records_source(self, db_session):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        project.bedd_json = {
            "meteorology": {"temperature": 20, "wind_direction": "NE"}
        }
        await db_session.commit()
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")

        revision = await create_revision_and_submit(
            db_session,
            project,
            {"meteorology": {"temperature": 25}},
            BeddRevisionSource(
                source_type="IMPORT",
                source_filename="bedd.xlsx",
                source_format="XLSX",
                source_extract={"lines": ["x"]},
                warnings=[{"label": "a", "message": "b"}],
            ),
            actor,
        )
        await db_session.commit()
        assert revision.document_json == {
            "meteorology": {"temperature": 25, "wind_direction": "NE"}
        }
        assert revision.source_type == "IMPORT"
        assert revision.source_format == "xlsx"
        assert revision.source_extract_json["warnings"][0]["message"] == "b"

    async def test_pending_revision_conflicts_409(self, db_session):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")
        await create_revision_and_submit(
            db_session,
            project,
            {"meteorology": {"temperature": 20}},
            BeddRevisionSource(),
            actor,
        )
        await db_session.commit()

        with pytest.raises(PcsError) as exc:
            await create_revision_and_submit(
                db_session,
                project,
                {"meteorology": {"temperature": 30}},
                BeddRevisionSource(),
                actor,
            )
        assert exc.value.status == 409
        assert exc.value.code == "BEDD_PENDING_REVISION"

    async def test_no_changes_409(self, db_session):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        project.bedd_json = {"meteorology": {"temperature": 20}}
        await db_session.commit()
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")

        with pytest.raises(PcsError) as exc:
            await create_revision_and_submit(
                db_session,
                project,
                {"meteorology": {"temperature": 20}},
                BeddRevisionSource(),
                actor,
            )
        assert exc.value.code == "BEDD_NO_CHANGES"

    async def test_submit_failure_rolls_back_revision(self, db_session):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        pid = project.project_id
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")
        before = (
            await db_session.execute(
                BeddRevision.__table__.select().where(
                    BeddRevision.project_id == pid
                )
            )
        ).all()
        with pytest.raises(PcsError) as exc:
            await create_revision_and_submit(
                db_session,
                project,
                {"meteorology": {"temperature": 20}},
                BeddRevisionSource(),
                actor,
            )
        assert exc.value.code == "RECORD_APPROVAL_MATRIX_NOT_BOUND"
        after = (
            await db_session.execute(
                BeddRevision.__table__.select().where(
                    BeddRevision.project_id == pid
                )
            )
        ).all()
        assert before == after == []

    async def test_publish_updates_active_document_and_versioning(self, db_session):
        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")
        first = await create_revision_and_submit(
            db_session,
            project,
            {"meteorology": {"temperature": 20}},
            BeddRevisionSource(),
            actor,
        )
        first.sign_status = RecordSignStatus9.CHECKED
        await publish_approved_bedd_revision(db_session, first)
        await db_session.commit()
        await db_session.refresh(project)
        assert project.bedd_json == {"meteorology": {"temperature": 20}}
        assert first.applied_at is not None

        second = await create_revision_and_submit(
            db_session,
            project,
            {"meteorology": {"temperature": 30}},
            BeddRevisionSource(),
            actor,
        )
        await db_session.commit()
        assert second.version_no == 2
        assert second.base_version_no == 1

    async def test_publish_syncs_utility_streams_and_obsoletes_removed(
        self, db_session
    ):
        from app.core.enums import StreamSignStatus
        from app.models.project import Stream

        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")
        steam = {
            "key": "steam",
            "stream_name": "BEDD-UTL-STEAM",
            "name": "LP Steam",
            "category": "STEAM",
            "phase": "VAPOR",
            "temp": 250,
            "press": 0.5,
            "mass_flow": 1000,
            "composition_json": {"H2O": 1.0},
        }
        revision = await create_revision_and_submit(
            db_session,
            project,
            {"utilities": {"utility_streams": [steam]}},
            BeddRevisionSource(),
            actor,
        )
        revision.sign_status = RecordSignStatus9.CHECKED
        await publish_approved_bedd_revision(
            db_session, revision, actor_user_id=actor_id
        )
        await db_session.commit()

        rows = (
            await db_session.execute(
                Stream.__table__.select().where(Stream.project_id == project.project_id)
            )
        ).all()
        assert len(rows) == 1
        row = rows[0]
        assert row.stream_name == "BEDD-UTL-STEAM"
        assert row.sign_status == StreamSignStatus.CHECKED
        assert row.source_file == f"BEDD:{revision.revision_id}"
        assert row.temp == 250
        assert row.press == 0.5
        assert row.composition_json == {"H2O": 1.0}
        assert row.record_hash

        second = await create_revision_and_submit(
            db_session,
            project,
            {"utilities": {"utility_streams": []}},
            BeddRevisionSource(),
            actor,
        )
        second.sign_status = RecordSignStatus9.CHECKED
        await publish_approved_bedd_revision(
            db_session, second, actor_user_id=actor_id
        )
        await db_session.commit()
        stream = (
            await db_session.execute(
                Stream.__table__.select().where(
                    Stream.stream_name == "BEDD-UTL-STEAM"
                )
            )
        ).one()
        assert stream.sign_status == StreamSignStatus.OBSOLETE

    async def test_publish_utility_stream_name_conflict_409(self, db_session):
        from app.models.project import Stream

        actor_id = uuid.uuid4()
        project = await _mk_project(db_session, actor_id)
        await _bind_matrix(db_session, project.project_id)
        actor = Actor(user_id=actor_id, username="designer", role="DESIGNER")
        existing = Stream(
            project_id=project.project_id,
            workspace_id=project.workspace_id,
            stream_name="BEDD-UTL-STEAM",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            approval_depth=1,
            record_hash="x",
        )
        db_session.add(existing)
        await db_session.commit()
        revision = await create_revision_and_submit(
            db_session,
            project,
            {
                "utilities": {
                    "utility_streams": [
                        {
                            "key": "steam",
                            "stream_name": "BEDD-UTL-STEAM",
                            "name": "LP Steam",
                            "category": "STEAM",
                        }
                    ]
                }
            },
            BeddRevisionSource(),
            actor,
        )
        revision.sign_status = RecordSignStatus9.CHECKED
        with pytest.raises(PcsError) as exc:
            await publish_approved_bedd_revision(db_session, revision)
        assert exc.value.status == 409
        assert exc.value.code == "BEDD_UTILITY_STREAM_CONFLICT"
