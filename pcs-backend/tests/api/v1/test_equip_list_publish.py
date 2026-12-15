"""**发布端点**（ADR-0025 · 裁决实施批 D · `TODO-240` Task 2）。

ADR-0025：「设备一览表（EQUIP_LIST）发布时**必须等待 CIA 扫描完成**
或**显式声明接受窗口期**」。

⚠️ 本文件用 `strict_client`（真项目守卫）—— 默认 `client` 把守卫 mock 成永远
True ⇒ ⇒ ⇒ 「越权被拒」在它上面是**空断言**。
"""

from __future__ import annotations

import datetime
import uuid

import pytest
from sqlalchemy import select

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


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


# ---------------------------------------------------------------------------


async def test_窗口干净_发布成功_生成发布件并留审计(
    strict_client, db_session, grant_project
):
    """数据已收敛 ⇒ 200 + 发布件 id + 一条 `EQUIP_LIST_PUBLISHED` 审计。"""
    from app.models.report import ReportFile
    from app.models.system import AuditLog
    from app.services.report.paths import resolve_path

    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["window"]["syncing_count"] == 0
    assert body["accepted_window"] is None
    assert body["report_file_id"]
    assert body["status"] == "SUCCEEDED"

    # ⚠️ 发布件**真的落盘了**（不是只登记了一行）
    row = (
        await db_session.get(ReportFile, uuid.UUID(body["report_file_id"]))
    )
    assert row is not None
    assert row.status == "SUCCEEDED"
    assert row.file_path.endswith(".xlsx")
    assert resolve_path(row.file_path).exists()

    audits = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.action == "EQUIP_LIST_PUBLISHED")
            )
        )
        .scalars()
        .all()
    )
    assert len(audits) == 1
    assert audits[0].user_id == me
    assert audits[0].detail_json["report_file_id"] == body["report_file_id"]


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


async def test_显式声明窗口_发布成功(strict_client, db_session, grant_project):
    """显式声明接受窗口（≤300 秒 + 理由）⇒ 放行并发布。"""
    pid, _eqid = await _mk_project(db_session, source_status=RecordSignStatus9.CHANGED)
    me = uuid.uuid4()
    await grant_project(me, pid)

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
    """角色不含 DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN ⇒ 403。"""
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me, role="VIEWER"),
    )
    assert r.status_code == 403, r.text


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


async def test_published_at是本次发布时刻(strict_client, db_session, grant_project):
    """`published_at` = **本次发布**的时刻（不是文件首次创建时刻 · 评审 C2）。"""
    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)

    r = await strict_client.post(
        "/api/v1/equipment-list/publish",
        json={"project_id": str(pid)},
        headers=_tok(me),
    )
    assert r.status_code == 200, r.text
    published_at = r.json()["published_at"]
    assert published_at  # 空串 ⇒ 假时间
    parsed = datetime.datetime.fromisoformat(published_at)
    assert parsed.tzinfo is not None
    delta = abs(
        (datetime.datetime.now(datetime.UTC) - parsed).total_seconds()
    )
    assert delta < 120, published_at


async def test_发布件ctx带项目号(strict_client, db_session, grant_project, monkeypatch):
    """⚠️ **发布件必须可溯源**（评审 C1）：ctx 的 `project_no` 取自项目行。

    ⇒ 此前 ctx 三项全空 ⇒ 交付出去的 XLSX **页眉页脚全空**。
    """
    from app.models.project import Project
    from app.services.equip_list import publish as publish_mod

    pid, _eqid = await _mk_project(db_session)
    me = uuid.uuid4()
    await grant_project(me, pid)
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
    assert captured["ctx"]["project_no"] == project.project_no
    assert captured["ctx"]["doc_no"]
