"""**发布端点**（ADR-0025 · 裁决实施批 D · `TODO-240` Task 2）。

ADR-0025：「设备一览表（EQUIP_LIST）发布时**必须等待 CIA 扫描完成**
或**显式声明接受窗口期**」。

⚠️ 本文件用 `strict_client`（真项目守卫）—— 默认 `client` 把守卫 mock 成永远
True ⇒ ⇒ ⇒ 「越权被拒」在它上面是**空断言**。

⚠️ **契约已变**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）：
本端点**不再产出发布件** ⇒ ⇒ ⇒ 它现在只是**签署链的发起口**
⇒ ⇒ ⇒ 响应是「交付物 + 签署状态」⇒ ⇒ ⇒ 产���件在**签署链最后一步**
产出（`app/services/deliverable/artifact_publishers.py`）。
⇒ ⇒ ⇒ **发布件本身的形状在 `tests/services/equip_list/
test_publish_via_signature_matrix.py` 里测** ⇒ ⇒ ⇒ 本文件只守**闸**。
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


async def _mk_project(
    db_session,
    *,
    source_status=RecordSignStatus9.CHECKED,
    actual_data_status=ActualDataStatus.NOT_ENTERED,
):
    """建 项目 + PUMP 来源 + 一台设备（生产形状：工作区 → 项目 → 设备 → 来源）。"""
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
            name="equip-publish-test",
            status="ACTIVE",
        )
    )
    db_session.add(
        Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:6]}",
            project_name="equip-publish-test",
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
    eq = EquipmentList(
        equipment_id=uuid.uuid4(),
        project_id=pid,
        workspace_id=ws_id,
        equipment_type_project_id=pid,
        type_code="PUMP",
        equipment_name="发布测试泵",
        tag_number=f"T-{pid.hex[:4]}",
        source_module="PUMP",
        source_record_id=pump.pump_id,
        sign_status=RecordSignStatus9.CHECKED,
        actual_data_status=actual_data_status,
        equipment_status="A",
    )
    db_session.add(eq)
    await db_session.commit()
    return pid, eq.equipment_id


async def _bind_matrix(db_session, project_id: uuid.UUID) -> None:
    """给项目建「设备一览表 · 签发」矩阵绑定（生产那条路）。

    ⚠️ **为什么要它**：发布端点**必须**解析到签发矩阵（裁决硬要求）
    ⇒ ⇒ ⇒ 没绑 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`
    ⇒ ⇒ ⇒ 本文件测的是**闸**，不是矩阵 ⇒ ⇒ ⇒ 先把矩阵备好。
    """
    from app.services.signature_matrix_service import SignatureMatrixService

    await SignatureMatrixService.ensure_issuance_matrix(
        db_session,
        project_id=project_id,
        doc_type=EQUIP_LIST_DOC_TYPE,
        version_purpose=EQUIP_LIST_VERSION_PURPOSE,
    )
    await db_session.commit()


# ---------------------------------------------------------------------------


async def test_窗口干净_发布请求被受理_交付物签署中(
    strict_client, db_session, grant_project
):
    """数据已收敛 ⇒ 200 + **交付物在签署中** + 一条「发布请求被受理」审计。

    ⚠️ **不再产出发布件**（批 2 Task 6）⇒ ⇒ ⇒ 断言的是 `sign_state=PENDING`
    ⇒ ⇒ ⇒ 产出件在**签署链最后一步**（另处测）。
    """
    from app.models.system import AuditLog

    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    await _bind_matrix(db_session, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["window"]["syncing_count"] == 0
    assert body["accepted_window"] is None
    assert body["deliverable_id"]
    assert body["sign_state"] == "PENDING"
    # #14：旧字段保留为可选弃用别名（请求受理时尚无发布件 ⇒ report_file_id=None）
    assert body["report_file_id"] is None
    assert body["status"] == "PENDING"
    assert body["published_at"]

    audits = (
        (
            await db_session.execute(
                select(AuditLog).where(
                    AuditLog.action == "EQUIP_LIST_PUBLISH_REQUESTED"
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(audits) == 1
    assert audits[0].user_id == me
    assert audits[0].detail_json["deliverable_id"] == body["deliverable_id"]


async def test_窗口开着_409_不发布(strict_client, db_session, grant_project):
    """来源已变、设备未跟上 ⇒ 409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN`。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.STALE)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_WINDOW_OPEN"


async def test_显式声明窗口_发布请求被受理(strict_client, db_session, grant_project):
    """显式声明接受窗口（≤300 秒 + 理由）⇒ 放行（进入签署链）。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.CHANGED)
    me = uuid.uuid4()
    await grant_project(me, pid)
    await _bind_matrix(db_session, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={
            "project_id": str(pid),
            "accept_window": {"window_seconds": 120, "reason": "业主同意带窗口发布"},
        },
        headers=_tok(me),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["accepted_window"]["window_seconds"] == 120
    assert body["window"]["syncing_count"] == 1


async def test_声明窗口超上限_422(strict_client, db_session, grant_project):
    """声明的窗口 > 300 秒 ⇒ 422 `EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG`。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.CHANGED)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={
            "project_id": str(pid),
            "accept_window": {"window_seconds": 3600, "reason": "一整天"},
        },
        headers=_tok(me),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG"


async def test_需重算_409_硬阻断(strict_client, db_session, grant_project):
    """`NEED_RECALC` ⇒ 409 `EQUIP_LIST_PUBLISH_RECALC_REQUIRED`（声明窗口也救不了）。"""
    pid, _eqid = await _mk_project(
        db_session, actual_data_status=ActualDataStatus.NEED_RECALC
    )
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={
            "project_id": str(pid),
            "accept_window": {"window_seconds": 60, "reason": "接受"},
        },
        headers=_tok(me),
    )
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_RECALC_REQUIRED"


async def test_无项目授权_404(strict_client, db_session):
    """没有该项目的授权 ⇒ 404（与「项目不存在」同形 ⇒ 枚举不出）。"""
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 404, r.text


async def test_角色不足_403(strict_client, db_session, grant_project):
    """全局角色不含 DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN **且**
    项目内角色也不在 {DESIGNER, PROJECT_LEAD} ⇒ 403。

    ⚠️ **项目内角色必须显式给成 REVIEWER**（`grant_project` 的默认是
    `DESIGNER`）⇒ ⇒ ⇒ 否则这个人**有权**（B3-1）⇒ ⇒ ⇒ 断言会翻面。
    """
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid, role_in_project="REVIEWER")

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 403, r.text


async def test_项目内PROJECT_LEAD可发布_200(strict_client, db_session, grant_project):
    """B3-1：**纯项目内 `PROJECT_LEAD`**（全局只有 VIEWER）⇒ 200。

    ⚠️ **触发事实**：全局角色表里**没有** `PROJECT_LEAD`（它只在项目侧）
    ⇒ ⇒ ⇒ 只看全局闸的话，纯项目负责人**必然 403** ⇒ ⇒ ⇒ 与 P2 冲突。
    """
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid, role_in_project="PROJECT_LEAD")
    await _bind_matrix(db_session, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["sign_state"] == "PENDING"


async def test_项目内DESIGNER可发布_200(strict_client, db_session, grant_project):
    """B3-1：全局 VIEWER + 项目内 `DESIGNER` ⇒ 200。"""
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid, role_in_project="DESIGNER")
    await _bind_matrix(db_session, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 200, r.text


async def test_无授权行仍404(strict_client, db_session):
    """全局角色不足 **且** 项目内**没有授权行** ⇒ 404（不是 403）。

    ⚠️ **枚举面**：与「项目不存在」**逐字同形**（`PROJECT_NOT_FOUND`）
    ⇒ ⇒ ⇒ 枚举不出 UUID ⇒ ⇒ ⇒ 这条是 B3-1 的**副作用**，必须钉住。
    """
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 404, r.text
    assert r.json()["code"] == "PROJECT_NOT_FOUND"


# ---------------------------------------------------------------------------
# 评审修复轮（2026-12-15 · 评审 C1 / C2 / A1 / A3）
# ---------------------------------------------------------------------------


async def test_声明缺理由_业务码而非框架422(
    strict_client, db_session, grant_project
):
    """「没写理由」⇒ **业务码** `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID`。

    ⚠️ 请求体**整个不写 `reason`**（不是写空串）⇒ 以前会落到框架的
    `VALIDATION_ERROR` ⇒ 同一个条件两个码 ⇒ 现在只有一个（A1）。
    """
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.CHANGED)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={
            "project_id": str(pid),
            "accept_window": {"window_seconds": 120},
        },
        headers=_tok(me),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID"


async def test_声明空理由_业务码(strict_client, db_session, grant_project):
    """理由写成空串 ⇒ **同一个**业务码（不是两个条件两个码）。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.CHANGED)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={
            "project_id": str(pid),
            "accept_window": {"window_seconds": 120, "reason": "   "},
        },
        headers=_tok(me),
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID"


async def test_窗口开着_409带detail(strict_client, db_session, grant_project):
    """409 的 `detail` 带窗口快照（前端靠它渲染「哪几台在窗口里」）。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.STALE)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 409, r.text
    body = r.json()
    assert body["code"] == "EQUIP_LIST_PUBLISH_WINDOW_OPEN"
    detail = body.get("detail") or {}
    assert detail.get("syncing_count") == 1
    from app.schemas.equip_list import (
        EquipmentListPublishErrorResponse,
        PublishWindowSnapshot,
    )

    parsed = EquipmentListPublishErrorResponse.model_validate(body)
    assert isinstance(parsed.detail, PublishWindowSnapshot)
    assert parsed.detail.syncing_count == 1


async def test_发布件ctx带项目号(
    strict_client, db_session, grant_project, monkeypatch
):
    """⚠️ **发布件必须可溯源**（评审 C1）：ctx 的 `project_no` 取自项目行。

    ⇒ 此前 ctx 三项全空 ⇒ 交付出去的 XLSX **页眉页脚全空**。

    ⚠️ **本批改了产出时机**（批 2 Task 6）：发布件在**签署链最后一步**产出
    ⇒ ⇒ ⇒ 用例必须走完**两段**才看得到 ctx。
    """
    from app.models.project import Project
    from app.services.equip_list import publish as publish_mod

    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
    designer = uuid.uuid4()
    approver = uuid.uuid4()
    await grant_project(designer, pid)
    await grant_project(approver, pid)
    await _bind_matrix(db_session, pid)

    project = await db_session.get(Project, pid)
    assert project is not None

    captured: dict = {}
    original = publish_mod.report_service.generate

    async def spy(**kwargs):
        captured.update(kwargs)
        return await original(**kwargs)

    monkeypatch.setattr(publish_mod.report_service, "generate", spy)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 200, r.text
    body = r.json()

    for step, actor, role in ((1, designer, "DESIGNER"), (2, approver, "APPROVER")):
        signed = await strict_client.post(
            f"/api/v1/deliverables/{body['deliverable_id']}/sign-step",
            headers=_tok(actor, role),
            json={
                "version_id": body["deliverable_version_id"],
                "step_index": step,
                "decision": "SIGN",
            },
        )
        assert signed.status_code == 200, signed.text

    assert captured["ctx"]["project_no"] == project.project_no
    assert captured["ctx"]["doc_no"]


# ---------------------------------------------------------------------------
# 发布前预览（TODO-353 · 批 9）
# ---------------------------------------------------------------------------


async def _add_equipment(db_session, project_id: uuid.UUID, **overrides):
    """给项目补一条设备行（用已有设备行的 workspace_id / 项目工作区）。"""
    from app.models.equipment import EquipmentList

    base = (
        await db_session.execute(
            select(EquipmentList).where(EquipmentList.project_id == project_id).limit(1)
        )
    ).scalar_one()
    defaults = {
        "equipment_id": uuid.uuid4(),
        "project_id": project_id,
        "workspace_id": base.workspace_id,
        "equipment_type_project_id": project_id,
        "type_code": "PUMP",
        "equipment_name": "附加设备",
        "tag_number": f"T-{uuid.uuid4().hex[:6]}",
        "source_module": "PUMP",
        "source_record_id": None,
        "sign_status": RecordSignStatus9.CHECKED,
        "actual_data_status": ActualDataStatus.NOT_ENTERED,
        "equipment_status": "A",
    }
    defaults.update(overrides)
    row = EquipmentList(**defaults)
    db_session.add(row)
    await db_session.commit()
    return row.equipment_id


async def test_预览返回四类计数_与发布409的detail一致(
    strict_client, db_session, grant_project
):
    """预览 200 直接给 4 类计数（含来源未知），且与发布闸 409 的 detail 同源。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.STALE)
    await _add_equipment(
        db_session,
        pid,
        actual_data_status=ActualDataStatus.NEED_RECALC,
    )
    await _add_equipment(
        db_session,
        pid,
        sign_status=RecordSignStatus9.DRAFT,
        source_module=None,
    )
    me = uuid.uuid4()
    await grant_project(me, pid)

    preview = await strict_client.get(
        "/api/v1/equipment-list/publish/preview",
        params={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert preview.status_code == 200, preview.text
    p = preview.json()
    assert p["total_equipment_count"] == 3
    assert p["syncing_count"] == 1
    assert p["need_recalc_count"] == 1
    assert p["not_checked_count"] == 1
    assert p["unknown_source_count"] == 1

    blocked = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert blocked.status_code == 409, blocked.text
    detail = blocked.json()["detail"]
    for key in (
        "syncing_count",
        "need_recalc_count",
        "not_checked_count",
        "unknown_source_count",
        "total_equipment_count",
    ):
        assert p[key] == detail[key], f"{key} 预览与发布闸漂移"


async def test_预览_无项目授权404(strict_client, db_session):
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()

    r = await strict_client.get(
        "/api/v1/equipment-list/publish/preview",
        params={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 404, r.text


async def test_预览_角色不足403(strict_client, db_session, grant_project):
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid, role_in_project="REVIEWER")

    r = await strict_client.get(
        "/api/v1/equipment-list/publish/preview",
        params={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 403, r.text

