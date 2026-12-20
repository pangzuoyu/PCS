"""**人工恢复**已作废设备（批 2 Task 8 · `TODO-301` ② · 裁决 A3-①）。

## 为什么要有这个端点

裁决 A3-①：来源 `OBSOLETE` ⇒ **联动**把设备置 `OBSOLETE`（+ `equipment_status='D'`）
⇒ ⇒ ⇒ 而 `OBSOLETE` 在 9 态机里是**终态** ⇒ ⇒ ⇒ 「设备行签审状态被系统改掉
⇒ ⇒ ⇒ **用户撤不回来**」⇒ ⇒ ⇒ 裁决明写「**必须补人工恢复路径**」。

⇒ ⇒ ⇒ 本文件守这条路径：设备 `OBSOLETE` ⇒ `POST /equipment-list/{id}/restore`
⇒ ⇒ ⇒ 回 `CHECKED` + **留审计行**（谁恢复的 / 从哪态到哪态 / `equipment_status`）。

⚠️ 本文件用 `strict_client`（真项目守卫）—— 默认 `client` 把守卫 mock 成永远
True ⇒ ⇒ ⇒ 「越权被拒」在它上面是**空断言**。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.enums import RecordSignStatus9
from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


def _tok(user_id: uuid.UUID, role: str = "DESIGNER") -> dict[str, str]:
    token = create_access_token(
        subject=str(user_id), role=role, extra={"user_id": str(user_id)}
    )
    return {"Authorization": f"Bearer {token}"}


async def _mk_device(
    db_session,
    *,
    sign_status: RecordSignStatus9,
    equipment_status: str = "D",
    equipment_status_before_obsolete: str | None = None,
    source_status: RecordSignStatus9 | None = None,
):
    """建 工作区 → 项目 → 一台设备；可选建关联来源（PumpResult）。"""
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
            name="equip-restore-test",
            status="ACTIVE",
        )
    )
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="equip-restore-test",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws_id,
        )
    )
    source_record_id = None
    if source_status is not None:
        pump = PumpResult(
            pump_id=uuid.uuid4(),
            project_id=pid,
            workspace_id=ws_id,
            tag_number=f"P-{pid.hex[:4]}",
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
        source_record_id = pump.pump_id
    eq = EquipmentList(
        equipment_id=uuid.uuid4(),
        project_id=pid,
        workspace_id=ws_id,
        equipment_type_project_id=pid,
        type_code="PUMP",
        equipment_name="恢复测试泵",
        tag_number=f"T-{pid.hex[:4]}",
        source_module="PUMP" if source_status is not None else None,
        source_record_id=source_record_id,
        equipment_status=equipment_status,
        equipment_status_before_obsolete=equipment_status_before_obsolete,
        sign_status=sign_status,
    )
    db_session.add(eq)
    await db_session.commit()
    return pid, eq.equipment_id


# ---------------------------------------------------------------------------
# 一 · 恢复路径
# ---------------------------------------------------------------------------


async def test_restore_endpoint_reverts_obsolete_device(strict_client, db_session, grant_project):
    """设备 `OBSOLETE` ⇒ 恢复 ⇒ `CHECKED` + **审计行** `EQUIP_LIST_RESTORED`。"""
    from app.models.system import AuditLog

    pid, eqid = await _mk_device(db_session, sign_status=RecordSignStatus9.OBSOLETE)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["item"]["sign_status"] == "CHECKED"
    assert body["restored_from"] == "OBSOLETE"
    assert body["restored_to"] == "CHECKED"

    audits = (
        (
            await db_session.execute(
                select(AuditLog).where(
                    AuditLog.action == "EQUIP_LIST_RESTORED",
                    AuditLog.resource_id == str(eqid),
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(audits) == 1, "恢复**必须**留审计行（谁恢复的 / 从哪态到哪态）"
    detail = audits[0].detail_json
    assert detail["from"] == "OBSOLETE"
    assert detail["to"] == "CHECKED"
    assert detail["transition"] == "RESTORE_FROM_OBSOLETE"
    # ⚠️ `equipment_status` 的恢复值**待人工给**（本批留 `D` 并登记）⇒
    # ⇒ ⇒ 审计行**必须**记下当时的 `equipment_status`（否则事后无从对账）
    assert detail["equipment_status"] == "D"


# ---------------------------------------------------------------------------
# 二 · 非 `OBSOLETE` ⇒ 409
# ---------------------------------------------------------------------------


async def test_restore_endpoint_rejects_non_obsolete_device(
    strict_client, db_session, grant_project
):
    """设备不是 `OBSOLETE` ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE`（**不动**）。"""
    pid, eqid = await _mk_device(db_session, sign_status=RecordSignStatus9.CHECKED)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_RESTORE_NOT_OBSOLETE"


# ---------------------------------------------------------------------------
# 三 · 项目守卫（跨项目 ⇒ 404 · 与「不存在」同形）
# ---------------------------------------------------------------------------


async def test_restore_endpoint_cross_project_is_404(strict_client, db_session, grant_project):
    """设备在**别人项目** ⇒ 404（**不是** 403 ⇒ 不泄漏存在性）。"""
    pid, eqid = await _mk_device(db_session, sign_status=RecordSignStatus9.OBSOLETE)
    me = uuid.uuid4()
    await grant_project(me, uuid.uuid4())  # 授权的是**另一个**项目

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 404, r.text


# ---------------------------------------------------------------------------
# 四 · TODO-339：恢复作废前的 equipment_status 原值
# ---------------------------------------------------------------------------


async def test_restore_backfills_original_equipment_status(
    strict_client, db_session, grant_project
):
    """作废前 `equipment_status=M` ⇒ 恢复端点回填 `M` 并清空原值列。"""
    from app.models.equipment import EquipmentList

    pid, eqid = await _mk_device(
        db_session,
        sign_status=RecordSignStatus9.OBSOLETE,
        equipment_status="D",
        equipment_status_before_obsolete="M",
    )
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 200, r.text
    assert r.json()["item"]["equipment_status"] == "M"
    row = await db_session.get(EquipmentList, eqid)
    assert row is not None
    assert row.equipment_status == "M"
    assert row.equipment_status_before_obsolete is None


# ---------------------------------------------------------------------------
# 五 · 源记录仍 OBSOLETE / 正常恢复后清扫不回退（批 R1 · #2）
# ---------------------------------------------------------------------------


async def test_restore_rejects_when_source_still_obsolete(
    strict_client, db_session, grant_project
):
    """关联源记录仍 OBSOLETE ⇒ 409 `EQUIP_LIST_RESTORE_SOURCE_OBSOLETE`。"""
    from app.models.equipment import EquipmentList

    pid, eqid = await _mk_device(
        db_session,
        sign_status=RecordSignStatus9.OBSOLETE,
        source_status=RecordSignStatus9.OBSOLETE,
    )
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_RESTORE_SOURCE_OBSOLETE"
    row = await db_session.get(EquipmentList, eqid)
    assert row is not None
    assert row.sign_status == RecordSignStatus9.OBSOLETE


async def test_restore_then_sync_sweep_keeps_checked(
    strict_client, db_session, grant_project
):
    """源记录 CHECKED 时正常恢复；随后清扫不得把设备回退 OBSOLETE。"""
    from app.models.equipment import EquipmentList
    from app.services.equip_list.linkage import sync_equipment_sources

    pid, eqid = await _mk_device(
        db_session,
        sign_status=RecordSignStatus9.OBSOLETE,
        equipment_status="D",
        equipment_status_before_obsolete="N",
        source_status=RecordSignStatus9.CHECKED,
    )
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        f"/api/v1/equipment-list/{eqid}/restore", headers=_tok(me)
    )
    assert r.status_code == 200, r.text

    await sync_equipment_sources(db_session)
    await db_session.commit()
    row = await db_session.get(EquipmentList, eqid)
    assert row is not None
    assert row.sign_status == RecordSignStatus9.CHECKED
