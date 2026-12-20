"""设备一览表**走交付物签署矩阵发布**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。

裁决原文（A1③）：「设备一览表**走交付物签署矩阵发布**
（不是「报表形态直接发」）」⇒ ⇒ ⇒ 交付出去的是**签过字的对外文件**
⇒ ⇒ ⇒ **两段式**：

| 段 | 时机 | 产出 |
|---|---|---|
| A（请求）| `POST /api/v1/equipment-list/publish` | 四道发布闸 + 解析矩阵 + 交付物 DRAFT→PENDING ⇒ **不产发布件** |
| B（签署链最后一步）| `APPROVER` 签完 | **产出发布件** + 审计 `EQUIP_LIST_PUBLISHED` |

## 这组用例守什么

1. **矩阵没绑 ⇒ 409 明确报错**（裁决硬要求：「实施批必须给『无矩阵绑定』的
   明确报错（不是静默放行）」）⇒ ⇒ ⇒ 不静默放行。
2. **矩阵维度不符 ⇒ 409**（不拿「目的不对」的矩阵去签）。
3. **签名没走完 ⇒ 没有发布件**（这是「走签署矩阵发布」的**全部意义**）。
4. **最后一步签完 ⇒ 发布件 + 审计**（**同一事务** ⇒ 不会出现「批准了但没文件」）。

⚠️ **矩阵口径**（实施参数 P1）：`doc_type=EQUIP_LIST` ·
`version_purpose=ISSUED_FOR_USE` · 两步签 `DESIGNER`（编制）→ `APPROVER`（批准）。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio

EQUIP_LIST_DOC_TYPE = "EQUIP_LIST"
EQUIP_LIST_VERSION_PURPOSE = "ISSUED_FOR_USE"


def _tok(user_id: uuid.UUID, role: str = "DESIGNER") -> dict[str, str]:
    token = create_access_token(
        subject=str(user_id), role=role, extra={"user_id": str(user_id)}
    )
    return {"Authorization": f"Bearer {token}"}


async def _mk_project(db_session, *, source_status=RecordSignStatus9.CHECKED):
    """工作区（FORMAL）+ 项目 + 一台 PUMP 设备（生产形状）。"""
    from app.models.calc import PumpResult
    from app.models.equipment import EquipmentList
    from app.models.project import Project, Workspace

    ws_id = uuid.uuid4()
    pid = uuid.uuid4()
    db_session.add(
        Workspace(
            workspace_id=ws_id,
            workspace_type="FORMAL",
            owner_id=uuid.uuid4(),
            name="equip-matrix-publish-test",
            status="ACTIVE",
        )
    )
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="equip-matrix-publish-test",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws_id,
        )
    )
    pump = PumpResult(
        pump_id=uuid.uuid4(),
        project_id=pid,
        workspace_id=ws_id,
        tag_number="P-1001",
        sign_status=source_status,
        approval_depth=2,
        basic_info_json={},
        fluid_properties_json={},
        flow_rates_json={},
        suction_calculation_json={},
        discharge_calculation_json={},
        differential_pressure_json={},
        design_pressure_json={},
        power_consumption_json={},
    )
    db_session.add(pump)
    await db_session.flush()
    db_session.add(
        EquipmentList(
            equipment_id=uuid.uuid4(),
            project_id=pid,
            workspace_id=ws_id,
            equipment_type_project_id=pid,
            type_code="PUMP",
            equipment_name="矩阵发布测试泵",
            tag_number=f"T-{pid.hex[:4]}",
            source_module="PUMP",
            source_record_id=pump.pump_id,
            sign_status=RecordSignStatus9.CHECKED,
            actual_data_status=ActualDataStatus.NOT_ENTERED,
            equipment_status="A",
        )
    )
    await db_session.commit()
    return pid


async def _bind_builtin_matrix(db_session, project_id: uuid.UUID):
    """给项目建「设备一览表 · 签发」矩阵绑定（内置两步模板）。

    ⚠️ 走**生产那条路**（`ensure_issuance_matrix`）⇒ ⇒ ⇒ 内置矩阵 + 绑定行
    都是真的 ⇒ ⇒ ⇒ 用例测的是产品行为，不是夹具。
    """
    from app.services.signature_matrix_service import SignatureMatrixService

    matrix = await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type=EQUIP_LIST_DOC_TYPE,
        version_purpose=EQUIP_LIST_VERSION_PURPOSE,
    )
    await db_session.commit()
    return matrix


async def _publish(strict_client, *, project_id: uuid.UUID, actor: uuid.UUID):
    return await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(project_id)},
        headers=_tok(actor),
    )


async def _sign(strict_client, *, deliverable_id, version_id, actor, role, step_index):
    return await strict_client.post(
        f"/api/v1/deliverables/{deliverable_id}/sign-step",
        headers=_tok(actor, role),
        json={
            "version_id": str(version_id),
            "step_index": step_index,
            "decision": "SIGN",
        },
    )


async def _report_files(db_session) -> list:
    from app.models.report import ReportFile

    return (await db_session.execute(select(ReportFile))).scalars().all()


async def _audits(db_session, action: str) -> list:
    from app.models.system import AuditLog

    return (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.action == action)
            )
        )
        .scalars()
        .all()
    )


# ---------------------------------------------------------------------------
# 一 · 矩阵没绑 / 维度不符 ⇒ **明确报错**（不静默放行）
# ---------------------------------------------------------------------------


async def test_publish_without_equip_matrix_binding_is_409(
    strict_client, db_session, grant_project
):
    """项目**没绑**签发矩阵 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`。

    ⚠️ 裁决硬要求：「实施批必须给『无矩阵绑定』的**明确报错**
    （不是静默放行）」⇒ ⇒ ⇒ 这条是「不静默」本身的守卫。
    """
    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)

    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_MATRIX_UNBOUND"


async def test_publish_with_wrong_purpose_matrix_is_409(
    strict_client, db_session, grant_project
):
    """绑的矩阵**目的不对** ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_MISMATCH`。

    ⚠️ 制造方式：绑定行挂在 `(EQUIP_LIST, ISSUED_FOR_USE)` 上，但**它指向的
    矩阵自己**的目的是 `DRAFT`（模拟「矩阵事后被改过目的」）⇒ ⇒ ⇒ 解析出的
    矩阵与本次要的维度**逐值不等** ⇒ ⇒ ⇒ 拦下。
    """
    from app.models.deliverable import (
        ProjectIssuanceMatrixBinding,
        SignatureMatrix,
    )

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)

    wrong = SignatureMatrix(
        matrix_name="维度不符的矩阵",
        module="*",
        doc_type=EQUIP_LIST_DOC_TYPE,
        version_purpose="DRAFT",
        steps_json=[{"step_order": 1, "sign_role": "DESIGNER", "required": True}],
        status="ACTIVE",
    )
    db_session.add(wrong)
    await db_session.flush()
    db_session.add(
        ProjectIssuanceMatrixBinding(
            project_id=pid,
            doc_type=EQUIP_LIST_DOC_TYPE,
            version_purpose=EQUIP_LIST_VERSION_PURPOSE,
            matrix_id=wrong.matrix_id,
        )
    )
    await db_session.commit()

    r = await _publish(strict_client, project_id=pid, actor=me)

    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_MATRIX_MISMATCH"


# ---------------------------------------------------------------------------
# 二 · 两段式：请求只**发起签署**（不产发布件）
# ---------------------------------------------------------------------------


async def test_publish_creates_pending_deliverable(
    strict_client, db_session, grant_project
):
    """闸通过 + 矩阵合规 ⇒ 交付物 `PENDING` ⇒ **发布件还没产出**。

    ⚠️ 「没产出发布件」是这一段**唯一**的要点 ⇒ ⇒ ⇒ 断言两件事：
    ① 交付物在签署中；② **数据库里一张报表文件都没有**。
    """
    from app.models.deliverable import Deliverable

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["sign_state"] == "PENDING"
    assert body["deliverable_id"]
    assert body["deliverable_version_id"]
    assert body["doc_no"]
    assert body["rev"] == "1"

    deliverable = await db_session.get(Deliverable, uuid.UUID(body["deliverable_id"]))
    assert deliverable is not None
    assert deliverable.deliverable_type == EQUIP_LIST_DOC_TYPE
    assert deliverable.sign_status.value == "PENDING"

    # ⚠️ **段 A 不产出发布件** —— 那是「走签署矩阵发布」的全部意义。
    assert await _report_files(db_session) == []
    assert await _audits(db_session, "EQUIP_LIST_PUBLISHED") == []
    # ⚠️ 段 A 写的是「发布**请求**被受理」这一事实（不是「已发布」）。
    assert len(await _audits(db_session, "EQUIP_LIST_PUBLISH_REQUESTED")) == 1


async def test_publish_requires_two_sign_steps(
    strict_client, db_session, grant_project
):
    """只签了第 1 步（DESIGNER）⇒ **不得**产出发布件。

    ⚠️ 矩阵两步（编制 → 批准）⇒ ⇒ ⇒ 签完第一步还只是「编制完成」。
    """
    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    await grant_project(designer, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    signed = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["deliverable_sign_status"] == "PENDING"

    # ⚠️ **只签了一步 ⇒ 没有发布件**（也还没有「已发布」审计）。
    assert await _report_files(db_session) == []
    assert await _audits(db_session, "EQUIP_LIST_PUBLISHED") == []


async def test_publish_artifact_after_final_approval(
    strict_client, db_session, grant_project
):
    """APPROVER 签完最后一步 ⇒ **产出发布件** + 审计 `EQUIP_LIST_PUBLISHED`。

    ⚠️ 产物与状态**同一事务** ⇒ ⇒ ⇒ 「APPROVED 但没有文件」不可能出现。
    """
    from app.models.deliverable import Deliverable
    from app.services.report.paths import resolve_path

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    first = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )
    assert first.status_code == 200, first.text

    second = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=approver,
        role="APPROVER",
        step_index=2,
    )
    assert second.status_code == 200, second.text
    assert second.json()["deliverable_sign_status"] == "APPROVED"

    deliverable = await db_session.get(
        Deliverable, uuid.UUID(body["deliverable_id"])
    )
    assert deliverable is not None
    assert deliverable.sign_status.value == "APPROVED"

    files = await _report_files(db_session)
    assert len(files) == 1, f"最后一步签完却产出 {len(files)} 份发布件"
    assert files[0].status == "SUCCEEDED"
    assert files[0].file_path.endswith(".xlsx")
    assert resolve_path(files[0].file_path).exists()

    audits = await _audits(db_session, "EQUIP_LIST_PUBLISHED")
    assert len(audits) == 1
    assert audits[0].user_id == approver
    detail = audits[0].detail_json
    assert detail["report_file_id"] == str(files[0].report_file_id)
    assert detail["deliverable_id"] == body["deliverable_id"]
    assert detail["doc_no"] == body["doc_no"]


async def test_sign_step_role_must_match_matrix_step(
    strict_client, db_session, grant_project
):
    """第 2 步要求 `APPROVER` ⇒ ⇒ ⇒ `DESIGNER` 签不了（职责分离）。

    ⚠️ 没有这条 ⇒ 「编制的人自己批准」⇒ ⇒ ⇒ 两步矩阵形同虚设。
    """
    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    await grant_project(designer, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )

    wrong = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=2,
    )

    assert wrong.status_code == 403, wrong.text
    assert wrong.json()["code"] == "SIGN_STEP_ROLE_MISMATCH"
    assert await _report_files(db_session) == []


# ---------------------------------------------------------------------------
# 五 · 段 B 台账复核（人裁 2026-12-19 · TODO-335）
# ---------------------------------------------------------------------------


async def test_publish_records_ledger_fingerprint_in_version_snapshot(
    strict_client, db_session, grant_project
):
    """段 A 把台账指纹写进版本快照 ⇒ 段 B 产出审计也带同一指纹。"""
    from app.models.deliverable import DeliverableVersion
    from app.services.equip_list.publish import equipment_ledger_fingerprint

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    version = await db_session.get(
        DeliverableVersion, uuid.UUID(body["deliverable_version_id"])
    )
    assert version is not None
    stored = version.record_snapshot_json["equipment_ledger_hash"]
    assert stored == await equipment_ledger_fingerprint(db_session, project_id=pid)

    await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )
    second = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=approver,
        role="APPROVER",
        step_index=2,
    )
    assert second.status_code == 200, second.text
    audits = await _audits(db_session, "EQUIP_LIST_PUBLISHED")
    assert audits[0].detail_json["equipment_ledger_hash"] == stored


async def test_stage_b_rejects_when_equipment_ledger_changed_since_stage_a(
    strict_client, db_session, grant_project
):
    """段 A 后台账变更 ⇒ 段 B 409 `EQUIP_LIST_LEDGER_CHANGED`，不产出发布件。"""
    from app.models.deliverable import Deliverable
    from app.models.equipment import EquipmentList

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )

    eq = (
        await db_session.execute(
            select(EquipmentList).where(EquipmentList.project_id == pid)
        )
    ).scalars().one()
    eq.vendor = "段A之后改的厂商"
    await db_session.commit()

    second = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=approver,
        role="APPROVER",
        step_index=2,
    )
    assert second.status_code == 409, second.text
    assert second.json()["code"] == "EQUIP_LIST_LEDGER_CHANGED"
    assert await _report_files(db_session) == []
    assert await _audits(db_session, "EQUIP_LIST_PUBLISHED") == []

    db_session.expire_all()
    deliverable = await db_session.get(
        Deliverable, uuid.UUID(body["deliverable_id"])
    )
    assert deliverable.sign_status.value == "PENDING"


# ---------------------------------------------------------------------------
# 六 · 重发新建交付物 + 列表标注取代（人裁 2026-12-19 · TODO-334）
# ---------------------------------------------------------------------------


async def test_republish_creates_new_deliverable_and_list_marks_superseded(
    strict_client, db_session, grant_project
):
    """先核过的旧单标「已被取代」并指向现行版；新单为现行版。"""
    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_builtin_matrix(db_session, pid)

    first_publish = await _publish(strict_client, project_id=pid, actor=me)
    assert first_publish.status_code == 200, first_publish.text
    first_body = first_publish.json()
    await _sign(
        strict_client,
        deliverable_id=first_body["deliverable_id"],
        version_id=first_body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )
    approved = await _sign(
        strict_client,
        deliverable_id=first_body["deliverable_id"],
        version_id=first_body["deliverable_version_id"],
        actor=approver,
        role="APPROVER",
        step_index=2,
    )
    assert approved.status_code == 200, approved.text

    second_publish = await _publish(strict_client, project_id=pid, actor=me)
    assert second_publish.status_code == 200, second_publish.text
    second_body = second_publish.json()
    assert second_body["deliverable_id"] != first_body["deliverable_id"]

    listed = await strict_client.get(
        "/api/v1/deliverables",
        params={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert listed.status_code == 200, listed.text
    by_id = {item["deliverable_id"]: item for item in listed.json()["items"]}
    assert by_id[first_body["deliverable_id"]]["superseded"] is True
    assert (
        by_id[first_body["deliverable_id"]]["superseded_by_deliverable_id"]
        == second_body["deliverable_id"]
    )
    assert by_id[second_body["deliverable_id"]]["superseded"] is False
    assert by_id[second_body["deliverable_id"]]["superseded_by_deliverable_id"] is None

    detail = await strict_client.get(
        f"/api/v1/deliverables/{first_body['deliverable_id']}",
        headers=_tok(me),
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["superseded"] is True
    assert detail.json()["superseded_by_deliverable_id"] == second_body["deliverable_id"]


async def test_stage_b_content_gate_rejects_non_checked_equipment_added_since_stage_a(
    strict_client, db_session, grant_project
):
    """段 A 后新增非 CHECKED 设备 ⇒ 段 B 先报内容闸 409（不是台账指纹）。"""
    from app.models.deliverable import Deliverable
    from app.models.equipment import EquipmentList

    pid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_builtin_matrix(db_session, pid)

    r = await _publish(strict_client, project_id=pid, actor=me)
    assert r.status_code == 200, r.text
    body = r.json()

    first = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=designer,
        role="DESIGNER",
        step_index=1,
    )
    assert first.status_code == 200, first.text

    eq = (
        await db_session.execute(
            select(EquipmentList).where(EquipmentList.project_id == pid)
        )
    ).scalars().one()
    db_session.add(
        EquipmentList(
            equipment_id=uuid.uuid4(),
            project_id=pid,
            workspace_id=eq.workspace_id,
            equipment_type_project_id=pid,
            type_code="PUMP",
            equipment_name="段A后新增未签审泵",
            tag_number=f"NEW-{pid.hex[:4]}",
            source_module="PUMP",
            source_record_id=uuid.uuid4(),
            sign_status=RecordSignStatus9.DRAFT,
            actual_data_status=ActualDataStatus.NOT_ENTERED,
            equipment_status="A",
        )
    )
    await db_session.commit()

    second = await _sign(
        strict_client,
        deliverable_id=body["deliverable_id"],
        version_id=body["deliverable_version_id"],
        actor=approver,
        role="APPROVER",
        step_index=2,
    )
    assert second.status_code == 409, second.text
    assert second.json()["code"] == "EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED"
    assert await _report_files(db_session) == []
    assert await _audits(db_session, "EQUIP_LIST_PUBLISHED") == []

    db_session.expire_all()
    deliverable = await db_session.get(
        Deliverable, uuid.UUID(body["deliverable_id"])
    )
    assert deliverable.sign_status.value == "PENDING"
