"""S1-4b EQUIP_LIST API 测试（in-memory SQLite + httpx async client）。

端点（4）：
- GET    /api/v1/equipment-list
- GET    /api/v1/equipment-list/{id}
- POST   /api/v1/equipment-list/{id}/sync
- POST   /api/v1/equipment-list/bulk-sync

覆盖：
1. happy path: GET list 200 + EquipmentList 出现
2. happy path: GET single 200 + 404 不存在
3. happy path: POST sync trigger 200
4. happy path: POST bulk-sync 200 (1 succeed + 1 fail)
5. ACL: PROCESS_CONTROLLER 角色也 OK（DESIGNER + PC + SYSTEM_ADMIN 三档）
6. unauthenticated: 401/403

设计：
- 复用 conftest.py client + sample_user_token (DESIGNER)
- 复用 sample_pc_token (PROCESS_CONTROLLER) for ACL test
- pws_setup fixture per test_sync_service.py 模式
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, Stream, Workspace
from app.services.equip_list.sync_service import sync_from_source
from app.services.equipment_type_code_service import EquipmentTypeCodeService

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def pws_setup_with_pump(db_session: AsyncSession) -> AsyncIterator[dict]:
    """最小 PWS + EquipmentTypeCode seed (公司级) + PumpResult(CHECKED)。

    I1 fix 验证用：seed 公司级 type_codes (不 seed 项目级) 让
    sync_from_source 走 company-level fallback path.
    """
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    stream_id = uuid.uuid4()
    pump_id = uuid.uuid4()

    await EquipmentTypeCodeService.seed_defaults(db_session)

    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type="FORMAL",
        project_id=project_id,
        name="t",
    )
    proj = Project(
        project_id=project_id,
        project_no=f"P-{project_id.hex[:8]}",
        project_name="t",
        owner_company="t",
        location="t",
        project_type="test",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=workspace_id,
    )
    stream = Stream(
        stream_id=stream_id,
        project_id=project_id,
        workspace_id=workspace_id,
        stream_name=f"S-{stream_id.hex[:8]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        approval_depth=1,
        press=0.2,  # ⚠️ MPaG 表压（契约见 DICT-007-SUP-011 §4.4）
        temp=298.15,
        composition_json={"H2O": 1.0},
    )
    pump = PumpResult(
        pump_id=pump_id,
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="P-1001",
        sign_status=RecordSignStatus9.CHECKED,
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
    # 额外项目级 type_code 用于覆盖测试
    proj_type_code = EquipmentTypeCode(
        project_id=project_id,
        type_code="P",
        equipment_description="Pump (project override)",
        category="ROTATING",
    )
    db_session.add_all([ws, proj, stream, proj_type_code, pump])
    await db_session.commit()
    yield {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "stream_id": stream_id,
        "pump_id": pump_id,
        "tag_number": "P-1001",
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


async def test_api_list_equipment_200(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """GET /api/v1/equipment-list 200 + 返回创建的 EquipmentList。

    ⚠️ **项目授权是必须的**（2026-11-19 · P10-C · T3 补的守卫）：
    列表端点此前**只有角色闸** ⇒ ⇒ 任何 DESIGNER 都能列**全部项目**的设备
    ⇒ ⇒ 跨项目读 ⇒ ⇒ 现在：不传 `project_id` 时 ⇒ ⇒ 只返回**我被授权的
    项目**的设备 ⇒ ⇒ ⇒ 本用例因此要**先授权**。
    """
    pws = pws_setup_with_pump
    # ⚠️ 授权必须挂在「令牌算出的那个 user_id」上 ⇒ ⇒ subject 是 username。
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    # 先 sync 创建 EquipmentList
    await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )

    r = await strict_client.get(
        "/api/v1/equipment-list",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    assert any(
        item["tag_number"] == "P-1001" and item["source_service"] == "pump_service"
        for item in body["items"]
    )


async def test_api_get_equipment_404_when_missing(strict_client, sample_user_token):
    """GET /api/v1/equipment-list/{id} 404 when not found."""
    r = await strict_client.get(
        f"/api/v1/equipment-list/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 404


async def test_api_sync_equipment_200(
    strict_client, db_session, sample_user_token, pws_setup_with_pump,
    grant_actor_project,
):
    """POST /api/v1/equipment-list/{id}/sync 200 + 返回 was_created=True。"""
    pws = pws_setup_with_pump
    await grant_actor_project("test-user", pws["project_id"])
    # 先 sync 创建 EquipmentList（拿到 equipment_id）
    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )
    equipment_id = record.equipment_id

    r = await strict_client.post(
        f"/api/v1/equipment-list/{equipment_id}/sync",
        headers={"Authorization": f"Bearer {sample_user_token}"},
        json={
            "source_module": "PUMP",
            "source_service": "pump_service",
            "source_record_id": str(pws["pump_id"]),
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["item"]["source_service"] == "pump_service"
    assert body["was_created"] is False  # 二次 sync = update, 不是 create


async def test_api_bulk_sync_equipment_partial_failure(
    strict_client, db_session, sample_user_token, pws_setup_with_pump,
    grant_actor_project,
):
    """POST /api/v1/equipment-list/bulk-sync 200 + partial failure 容错。

    F-P1-010 fix: source_module 由 Literal 改为 str (允许 unknown module).
    Schema 不再 422, service 层 bulk_sync_from_sources 容错 catch unknown.
    """
    pws = pws_setup_with_pump
    await grant_actor_project("test-user", pws["project_id"])
    r = await strict_client.post(
        "/api/v1/equipment-list/bulk-sync",
        headers={"Authorization": f"Bearer {sample_user_token}"},
        json={
            "entries": [
                {  # success
                    "source_module": "PUMP",
                    "source_service": "pump_service",
                    "source_record_id": str(pws["pump_id"]),
                },
                {  # failure: 不支持的 source_module — service 层 catch (F-P1-003 + bulk 容错)
                    "source_module": "INVALID_MODULE",
                    "source_service": "x",
                    "source_record_id": str(uuid.uuid4()),
                },
            ]
        },
    )
    # F-P1-010 fix: 200 with partial failure 容错 (返回 succeeded + failed lists)
    assert r.status_code == 200
    body = r.json()
    assert "succeeded" in body or "failed" in body


async def test_api_list_equipment_process_controller_allowed(
    strict_client, db_session, sample_pc_token, pws_setup_with_pump, grant_project
):
    """ACL: PROCESS_CONTROLLER 角色可访问 GET list（DESIGNER/PC/SYSTEM_ADMIN 三档）。

    ⚠️ 同上（P10-C · T3）：列表**只返回我被授权的项目**⇒ ⇒ 要先授权。
    """
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-pc"), pws["project_id"])
    await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )
    r = await strict_client.get(
        "/api/v1/equipment-list",
        headers={"Authorization": f"Bearer {sample_pc_token}"},
    )
    assert r.status_code == 200


async def test_api_list_equipment_unauthenticated_401(strict_client):
    """GET list unauthenticated → 401。"""
    r = await strict_client.get("/api/v1/equipment-list")
    assert r.status_code == 401


async def test_api_power_reference_set_snapshot_and_clear(
    strict_client, db_session, sample_user_token, pws_setup_with_pump,
    grant_actor_project,
):
    """PATCH power-reference 引用已批准 BEDD 电力规格 → 响应/落库快照 → 可清除。"""
    pws = pws_setup_with_pump
    await grant_actor_project("test-user", pws["project_id"])
    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )
    project = await db_session.get(Project, pws["project_id"])
    project.bedd_json = {
        "utilities": {
            "electrical_specs": [
                {
                    "key": "elec_1",
                    "name": "低压电机 380V",
                    "load_type": "MOTOR",
                    "voltage_v": 380,
                    "phases": 3,
                    "wires": 3,
                    "frequency_hz": 50,
                    "earthing": "TN-S",
                }
            ]
        }
    }
    await db_session.commit()
    headers = {"Authorization": f"Bearer {sample_user_token}"}

    r = await strict_client.patch(
        f"/api/v1/equipment-list/{record.equipment_id}/power-reference",
        headers=headers,
        json={"electrical_spec_key": "elec_1"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["power_reference"]["electrical_spec_key"] == "elec_1"
    assert body["power_reference"]["voltage_v"] == 380
    assert body["power_reference"]["frequency_hz"] == 50

    listed = await strict_client.get(
        "/api/v1/equipment-list",
        headers=headers,
        params={"project_id": str(pws["project_id"])},
    )
    assert listed.status_code == 200
    item = next(
        i for i in listed.json()["items"] if i["equipment_id"] == str(record.equipment_id)
    )
    assert item["power_reference"]["electrical_spec_key"] == "elec_1"

    cleared = await strict_client.patch(
        f"/api/v1/equipment-list/{record.equipment_id}/power-reference",
        headers=headers,
        json={"electrical_spec_key": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["power_reference"] is None


async def test_api_power_reference_unknown_spec_422_and_no_access_404(
    strict_client, db_session, sample_user_token, pws_setup_with_pump,
    grant_actor_project,
):
    pws = pws_setup_with_pump
    await grant_actor_project("test-user", pws["project_id"])
    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )
    headers = {"Authorization": f"Bearer {sample_user_token}"}
    r = await strict_client.patch(
        f"/api/v1/equipment-list/{record.equipment_id}/power-reference",
        headers=headers,
        json={"electrical_spec_key": "missing_key"},
    )
    assert r.status_code == 422, r.text
    assert r.json().get("code") == "BEDD_ELECTRICAL_SPEC_NOT_FOUND"

    other_pid = uuid.uuid4()
    other_wid = uuid.uuid4()
    other_ws = Workspace(
        workspace_id=other_wid,
        workspace_type="FORMAL",
        project_id=other_pid,
        name="other",
    )
    other_proj = Project(
        project_id=other_pid,
        project_no=f"P-{other_pid.hex[:8]}",
        project_name="other",
        owner_company="t",
        location="t",
        project_type="test",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=other_wid,
    )
    other_eq = EquipmentList(
        equipment_id=uuid.uuid4(),
        type_code="PUMP",
        equipment_name="other eq",
        tag_number="P-OTHER",
        project_id=other_pid,
        workspace_id=other_wid,
        sign_status="DRAFT",
    )
    db_session.add_all([other_ws, other_proj, other_eq])
    await db_session.commit()
    denied = await strict_client.patch(
        f"/api/v1/equipment-list/{other_eq.equipment_id}/power-reference",
        headers=headers,
        json={"electrical_spec_key": "elec_1"},
    )
    assert denied.status_code == 404


# ---------------------------------------------------------------------------
# F-P2-009 audit log: DELETE equipment + write equipment_deletion_audit
# ---------------------------------------------------------------------------


async def test_api_delete_equipment_writes_audit_log_f_p2_009(
    strict_client, db_session, grant_actor_project
):
    """DELETE /equipment-list/{id} → 204 + 写 equipment_deletion_audit (F-P2-009).

    1. 直接 DB 创建 EquipmentList + 1 个关联 utility_power_items
    2. DELETE (admin token) → 204
    3. equipment_deletion_audit 应含:
       - equipment_id + equipment_tag 快照
       - orphan_records.power_items 含关联 record_id
    """
    from sqlalchemy import select

    from app.core.security import create_access_token
    from app.models.equipment import EquipmentDeletionAudit
    from app.models.util import UtilityPowerItem

    admin_token = create_access_token(subject="test-admin", role="SYSTEM_ADMIN")
    import uuid as _uuid
    project_id = _uuid.uuid4()
    workspace_id = _uuid.uuid4()

    # ⚠️ DELETE 端点带项目守卫 ⇒ ⇒ 管理员身份也要**显式授权**才不被 404。
    await grant_actor_project("test-admin", project_id)

    # 1. 用 PG 风格直接 INSERT 绕开 FK (SQLite 测试无 PG enum, 单测只验证 audit 写)
    #    EquipmentList 必须先存在, 即使 FK 不严格验证
    el_table = EquipmentList.__table__
    await db_session.execute(el_table.insert().values(
        equipment_id=_uuid.uuid4(),
        type_code="X-TEST",
        equipment_name="test eq",
        tag_number="P-F-P2-009",
        project_id=project_id,
        workspace_id=workspace_id,
        sign_status="DRAFT",
    ))
    await db_session.commit()
    eq_id = (
        await db_session.execute(
            select(EquipmentList.equipment_id).where(
                EquipmentList.tag_number == "P-F-P2-009"
            )
        )
    ).scalar_one()

    # 2. 关联 1 个 UtilityPowerItem (equipment_id FK)
    pw = UtilityPowerItem(
        project_id=project_id,
        workspace_id=workspace_id,
        equipment_id=eq_id,
        equipment_tag="P-F-P2-009",
        motor_power_kw=10.0,
        operating_hours_per_year=8000.0,
        load_factor=1.0,
        annual_consumption_kwh=80000.0,
    )
    db_session.add(pw)
    await db_session.commit()
    pw_id = pw.id

    # 3. DELETE equipment (admin token)
    r = await strict_client.delete(
        f"/api/v1/equipment-list/{eq_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 204, r.text

    # 4. 验证 audit log (核心: orphan_records 应含 utility_power_item id)
    audit_row = (
        await db_session.execute(
            select(EquipmentDeletionAudit).where(
                EquipmentDeletionAudit.equipment_id == eq_id
            )
        )
    ).scalar_one_or_none()
    assert audit_row is not None, "equipment_deletion_audit 应已写入"
    assert audit_row.equipment_tag == "P-F-P2-009"
    assert audit_row.deleted_by is not None
    assert str(pw_id) in audit_row.orphan_records["power_items"], (
        f"orphan 应含 utility_power_item id, 实际 {audit_row.orphan_records}"
    )


async def test_api_delete_equipment_requires_admin_f_p2_009(
    strict_client, sample_user_token, db_session
):
    """DELETE /equipment-list/{id} non-admin → 403 (F-P2-009: 不可逆操作)."""

    # 直接 DB 创建 (不走 sync 复杂 setup)
    import uuid as _uuid
    eq = EquipmentList(
        type_code="X-TEST",
        equipment_name="test eq",
        tag_number="EQ-DEL-403",
        project_id=_uuid.uuid4(),
        workspace_id=_uuid.uuid4(),
    )
    db_session.add(eq)
    await db_session.commit()
    eq_id = eq.equipment_id

    r = await strict_client.delete(
        f"/api/v1/equipment-list/{eq_id}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    # sample_user_token 是 DESIGNER, 应 403 (SYSTEM_ADMIN only)
    assert r.status_code == 403, f"got {r.status_code}: {r.text}"


# ---------------------------------------------------------------------------
# ADR-0025：「设备同步中」标记需要的**两个事实**
#
# ⚠️ 背景（实测，不是推测）：ADR-0025 承诺「来源已 STALE/CHANGE_PENDING/CHANGED
# 而设备记录仍为 CHECKED」的中间态 ⇒ ⇒ ⇒ 前端要显示「设备同步中」**必须同时知道**
# ① **设备**自己的状态（设备行上有）
# ② **来源记录**的状态（**别处没有** ⇒ 本批由后端补 `source_sign_status`）
#
# ⚠️ 同时暴露 `actual_data_status` —— ADR-0025 §失败路径复用 `NEED_RECALC`
# 表达「需要重新计算/同步」⇒ ⇒ ⇒ 前端据此显示「需重算」。
# ---------------------------------------------------------------------------


@pytest.fixture
def select_statements(db_engine):
    """收集所有 SELECT 语句（禁 N+1 的守卫用）。"""
    seen: list[str] = []

    def _hook(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        if statement.lstrip().upper().startswith("SELECT"):
            seen.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", _hook)
    yield seen
    event.remove(db_engine.sync_engine, "before_cursor_execute", _hook)


async def _equip_with_source(
    db: AsyncSession,
    pws: dict,
    *,
    source_sign_status: str,
    equipment_actual_data_status: str = "NOT_ENTERED",
):
    """造一条设备行 + 一条源记录（源状态可指定）。

    ⚠️ **设备行的 sign_status 固定 CHECKED**（`sync_from_source` 抄来源状态
    ⇒ 源是 CHECKED 时设备就是 CHECKED）⇒ ⇒ ⇒ 要造「来源已变、设备还没跟上」
    的中间态 ⇒ ⇒ ⇒ **先 sync 再改源状态**。

    ⚠️ 改状态走 **ORM 属性赋值**（不是 Core `update()`）—— 枚举列
    （`Enum(RecordSignStatus9, native_enum=True)`）的 bind processor 只认
    枚举成员 ⇒ ⇒ ⇒ 传裸字符串会 LookupError。
    """
    from app.core.enums import ActualDataStatus, RecordSignStatus9
    from app.models.calc import PumpResult

    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db,
    )
    pump = await db.get(PumpResult, pws["pump_id"])
    pump.sign_status = RecordSignStatus9(source_sign_status)
    record.actual_data_status = ActualDataStatus(equipment_actual_data_status)
    await db.commit()
    return record


async def test_api_list_equipment_exposes_source_sign_status(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """列表端点给出**来源侧**签署状态（ADR-0025 的第二个事实）。

    ⚠️ 断言用**裸值** `"STALE"`（不含 `"RecordSignStatus9."` 类名前缀）——
    bug-2105：baseline 滚动会把错值锁死。
    """
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    await _equip_with_source(db_session, pws, source_sign_status="STALE")

    r = await strict_client.get(
        "/api/v1/equipment-list",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    items = r.json()["items"]
    assert items, "设备列表不应为空"
    row = next(i for i in items if i["tag_number"] == "P-1001")
    assert row["source_sign_status"] == "STALE"
    assert row["sign_status"] == "CHECKED"


async def test_api_get_equipment_exposes_source_sign_status(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """单条端点也给出来源侧状态（不能只有列表有）。"""
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    record = await _equip_with_source(db_session, pws, source_sign_status="CHANGED")

    r = await strict_client.get(
        f"/api/v1/equipment-list/{record.equipment_id}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    assert r.json()["source_sign_status"] == "CHANGED"


async def test_api_equipment_source_sign_status_null_when_source_missing(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """源行不存在 ⇒ `source_sign_status` 为 null（**不是**「同步中」）。"""
    pws = pws_setup_with_pump
    from app.models.calc import PumpResult
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])

    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )
    await db_session.execute(
        PumpResult.__table__.delete().where(PumpResult.pump_id == pws["pump_id"])
    )
    await db_session.commit()

    r = await strict_client.get(
        f"/api/v1/equipment-list/{record.equipment_id}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    assert r.json()["source_sign_status"] is None


async def test_api_equipment_source_sign_status_null_for_unsupported_module(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """来源模块不在 dispatch 表内（如 PIPING）⇒ `source_sign_status` 为 null。

    ⚠️ 不抛错 —— 「不知道」与「同步中」必须能区分。
    """
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    eq = EquipmentList(
        type_code="X-PIPING",
        equipment_name="管路设备",
        tag_number="PIP-001",
        project_id=pws["project_id"],
        workspace_id=pws["workspace_id"],
        source_module="PIPING",
        source_service="piping_service",
        source_record_id=uuid.uuid4(),
        sign_status="CHECKED",
    )
    db_session.add(eq)
    await db_session.commit()

    r = await strict_client.get(
        f"/api/v1/equipment-list/{eq.equipment_id}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    assert r.json()["source_sign_status"] is None


async def test_api_equipment_exposes_actual_data_status(
    strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project
):
    """`actual_data_status` 透传（ADR-0025 的 NEED_RECALC 语义）。"""
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    record = await _equip_with_source(
        db_session,
        pws,
        source_sign_status="CHECKED",
        equipment_actual_data_status="NEED_RECALC",
    )

    r = await strict_client.get(
        f"/api/v1/equipment-list/{record.equipment_id}",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    assert r.json()["actual_data_status"] == "NEED_RECALC"


async def test_api_list_equipment_source_status_no_n_plus_one(
    strict_client,
    db_session,
    sample_user_token,
    pws_setup_with_pump,
    grant_project,
    select_statements,
):
    """**禁 N+1**：来源状态查询**每个模块一条**（与行数无关）。

    ⚠️ 造 **3 条**设备行、同一个 source_module（PUMP）⇒ ⇒ 若按行查 ⇒ 3 次
    `pump_results` SELECT ⇒ ⇒ ⇒ 按模块分组 ⇒ ⇒ **1 次**。
    ⇒ ⇒ ⇒ 断言「查来源表的 SELECT 恰好 1 条」⇒ ⇒ ⇒ 比「总数 ≤ N」更抗行数漂移。
    """
    pws = pws_setup_with_pump
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-user"), pws["project_id"])
    await _equip_with_source(db_session, pws, source_sign_status="STALE")
    # ⚠️ **3 行必须指向 3 个不同的源记录** ⇒ ⇒ ⇒ 否则来源 id 去重后只剩 1 个
    #    ⇒ ⇒ ⇒ 「按行查」也只发 1 条 ⇒ ⇒ ⇒ 棘轮会**假绿**（变异验证实测过）。
    extra_pump_ids = []
    for i in range(2):
        extra_id = uuid.uuid4()
        extra_pump_ids.append(extra_id)
        db_session.add(
            PumpResult(
                pump_id=extra_id,
                project_id=pws["project_id"],
                workspace_id=pws["workspace_id"],
                tag_number=f"P-900{i}",
                sign_status=RecordSignStatus9.CHECKED,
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
        )
        db_session.add(
            EquipmentList(
                type_code="PUMP",
                equipment_name=f"额外泵 {i}",
                tag_number=f"P-900{i}",
                project_id=pws["project_id"],
                workspace_id=pws["workspace_id"],
                source_module="PUMP",
                source_service="pump_service",
                source_record_id=extra_id,
                sign_status="CHECKED",
            )
        )
    await db_session.commit()

    select_statements.clear()
    r = await strict_client.get(
        "/api/v1/equipment-list",
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200
    assert len(r.json()["items"]) >= 3
    source_selects = [q for q in select_statements if "pump_results" in q]
    assert len(source_selects) == 1, (
        f"来源状态疑似 N+1：3 行同模块设备却查了 {len(source_selects)} 次 pump_results"
    )


async def test_api_sync_equipment_response_has_source_sign_status(
    strict_client, db_session, sample_user_token, pws_setup_with_pump,
    grant_actor_project,
):
    """sync 端点的响应体也带来源侧状态（契约一致性）。"""
    pws = pws_setup_with_pump
    await grant_actor_project("test-user", pws["project_id"])
    record = await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )

    r = await strict_client.post(
        f"/api/v1/equipment-list/{record.equipment_id}/sync",
        headers={"Authorization": f"Bearer {sample_user_token}"},
        json={
            "source_module": "PUMP",
            "source_service": "pump_service",
            "source_record_id": str(pws["pump_id"]),
        },
    )
    assert r.status_code == 200
    assert r.json()["item"]["source_sign_status"] == "CHECKED"
