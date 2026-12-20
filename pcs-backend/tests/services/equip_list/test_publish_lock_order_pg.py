"""真 PG 车道：发布段 A 与最终签署的锁序无死锁（批 R3 · #13）。

锁序统一为 **Deliverable → 设备行**：

- 段 B（最终签署）先锁 Deliverable/Version，再在产出发布件时锁设备行；
- 段 A（发布请求）现在先 advisory lock 串行同项目请求，再预锁最新
  EQUIP_LIST Deliverable，最后才过闸锁设备行。

旧顺序（段 A 先锁设备行、后锁 Deliverable）下，段 A 持设备行等 Deliverable、
段 B 持 Deliverable 等设备行 ⇒ PG 死锁。本用例用隔离 schema 复现两路并发，
断言双方都成功且无死锁。
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _pg_url() -> str | None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        env_file = ROOT / ".env"
        if env_file.exists():
            from dotenv import dotenv_values

            url = dotenv_values(env_file).get("DATABASE_URL")
    return url if url and url.startswith("postgres") else None


@pytest.mark.pg
def test_publish_and_final_sign_do_not_deadlock():
    url = _pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL —— 须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = f"iso_pub_lock_{uuid.uuid4().hex[:8]}"
    scoped_url = url + ("&" if "?" in url else "?") + f"options=-csearch_path={schema}"
    script = r'''
import asyncio, os, uuid
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.models.calc import PumpResult
from app.models.deliverable import Deliverable
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, User, Workspace
from app.models.report import ReportFile
from app.schemas.equip_list import EquipmentListPublishRequest
from app.services.actors import Actor
from app.services.deliverable_service import DeliverableService
from app.services.signature_matrix_service import SignatureMatrixService


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)
    pid = uuid.uuid4()
    wsid = uuid.uuid4()
    pump_id = uuid.uuid4()

    async with maker() as s:
        admin_u = User(
            username="lock-order-admin", display_name="Admin", roles=["SYSTEM_ADMIN"]
        )
        designer_u = User(
            username="lock-order-designer", display_name="Designer", roles=["DESIGNER"]
        )
        approver_u = User(
            username="lock-order-approver", display_name="Approver", roles=["APPROVER"]
        )
        s.add_all([admin_u, designer_u, approver_u])
        await s.flush()
        admin_id = admin_u.user_id
        designer_id = designer_u.user_id
        approver_id = approver_u.user_id
        ws = Workspace(workspace_id=wsid, workspace_type="FORMAL", name="lock-order")
        s.add(ws)
        await s.flush()
        proj = Project(
            project_id=pid,
            project_no=f"P-{pid.hex[:8]}",
            project_name="lock-order",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=wsid,
        )
        s.add(proj)
        await s.flush()
        ws.project_id = pid
        s.add(
            EquipmentTypeCode(
                project_id=pid,
                type_code="PUMP",
                equipment_description="Pump",
                category="ROTATING",
            )
        )
        s.add(
            PumpResult(
                pump_id=pump_id,
                project_id=pid,
                workspace_id=wsid,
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
        )
        await s.flush()
        s.add(
            EquipmentList(
                equipment_id=uuid.uuid4(),
                project_id=pid,
                workspace_id=wsid,
                equipment_type_project_id=pid,
                type_code="PUMP",
                equipment_name="E-P-1001",
                tag_number="E-P-1001",
                source_module="PUMP",
                source_record_id=pump_id,
                sign_status=RecordSignStatus9.CHECKED,
                actual_data_status=ActualDataStatus.NOT_ENTERED,
            )
        )
        await SignatureMatrixService.ensure_issuance_matrix(
            s,
            project_id=pid,
            doc_type="EQUIP_LIST",
            version_purpose="ISSUED_FOR_USE",
        )
        await s.commit()

    admin = Actor(
        user_id=admin_id, username="lock-order-admin", role="SYSTEM_ADMIN"
    )

    # 初始段 A：建 PENDING 交付物 + rev1；再签第 1 步（DESIGNER），停在第 2 步前。
    from app.api.v1.equip_list import publish_equipment_list

    async with maker() as s:
        resp = await publish_equipment_list(
            body=EquipmentListPublishRequest(project_id=pid),
            db=s,
            user=admin,
        )
        did = resp.deliverable_id
        vid = resp.deliverable_version_id
    async with maker() as s:
        await DeliverableService.sign_step(
            s,
            deliverable_id=did,
            version_id=vid,
            step_index=1,
            decision="SIGN",
            actor_user_id=designer_id,
            actor_role="DESIGNER",
        )

    # 给两端装挂钩：B 进发布件产出前等 A 的「已过闸（已锁设备行）」信号；
    # 新锁序下 A 卡在 Deliverable 预锁，根本到不了闸 ⇒ B 超时后继续。
    import app.api.v1.equip_list as equip_api
    import app.services.deliverable.artifact_publishers as ap

    b_in_publisher = asyncio.Event()
    a_gate_done = asyncio.Event()
    orig_pub = ap.PUBLISHERS["EQUIP_LIST"]
    orig_gate = equip_api.assert_publish_allowed

    async def wrapped_pub(db, *, deliverable, version, actor_user_id):
        b_in_publisher.set()
        try:
            await asyncio.wait_for(a_gate_done.wait(), timeout=1.2)
        except asyncio.TimeoutError:
            pass
        return await orig_pub(
            db,
            deliverable=deliverable,
            version=version,
            actor_user_id=actor_user_id,
        )

    async def wrapped_gate(db, project_id, acceptance):
        result = await orig_gate(db, project_id, acceptance)
        a_gate_done.set()
        return result

    ap.PUBLISHERS["EQUIP_LIST"] = wrapped_pub
    equip_api.assert_publish_allowed = wrapped_gate

    async def task_sign():
        async with maker() as s:
            try:
                await DeliverableService.sign_step(
                    s,
                    deliverable_id=did,
                    version_id=vid,
                    step_index=2,
                    decision="SIGN",
                    actor_user_id=approver_id,
                    actor_role="APPROVER",
                )
                return "sign_ok"
            except Exception as e:  # noqa: BLE001
                return f"sign_err:{type(e).__name__}:{getattr(e, 'code', '')}:{str(e)[:500]}"

    async def task_publish():
        async with maker() as s:
            try:
                r = await publish_equipment_list(
                    body=EquipmentListPublishRequest(project_id=pid),
                    db=s,
                    user=admin,
                )
                return f"pub_ok:{r.sign_state}:{r.deliverable_id}"
            except Exception as e:  # noqa: BLE001
                return f"pub_err:{type(e).__name__}:{getattr(e, 'code', '')}:{str(e)[:500]}"

    sign_task = asyncio.create_task(task_sign())
    await asyncio.wait_for(b_in_publisher.wait(), timeout=10)
    pub_task = asyncio.create_task(task_publish())
    results = await asyncio.wait_for(
        asyncio.gather(sign_task, pub_task, return_exceptions=True),
        timeout=30,
    )
    print("RESULTS:", results)

    async with maker() as s:
        first = await s.get(Deliverable, did)
        count = (
            await s.execute(
                select(func.count())
                .select_from(Deliverable)
                .where(
                    Deliverable.project_id == pid,
                    Deliverable.deliverable_type == "EQUIP_LIST",
                )
            )
        ).scalar_one()
        reports = (
            await s.execute(
                select(func.count())
                .select_from(ReportFile)
                .where(ReportFile.project_id == pid)
            )
        ).scalar_one()
        print("FINAL:", first.sign_status.value, count, reports)

    await engine.dispose()
    print("LOCK_ORDER_OK")


asyncio.run(main())
'''

    try:
        created = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA " + os.environ["ISO_SCHEMA"]))
    await engine.dispose()
asyncio.run(main())
""",
            ],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert created.returncode == 0, f"CREATE SCHEMA 失败:\n{created.stderr}"

        upgraded = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import os
from alembic import command
from alembic.config import Config
cfg = Config("alembic.ini")
command.upgrade(cfg, "head")
print("UPGRADE_OK")
""",
            ],
            env={**os.environ, "DATABASE_URL": scoped_url},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert upgraded.returncode == 0, f"alembic upgrade 失败:\n{upgraded.stderr}"
        assert "UPGRADE_OK" in upgraded.stdout, upgraded.stdout

        result = subprocess.run(
            [sys.executable, "-c", script],
            env={**os.environ, "DATABASE_URL": scoped_url},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, (
            f"并发脚本失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "LOCK_ORDER_OK" in result.stdout, result.stdout
        results_line = next(
            line for line in result.stdout.splitlines() if line.startswith("RESULTS:")
        )
        import ast

        results = ast.literal_eval(results_line[len("RESULTS:") :].strip())
        assert results[0] == "sign_ok", results
        assert results[1].startswith("pub_ok:PENDING:"), results
        final_line = next(
            line for line in result.stdout.splitlines() if line.startswith("FINAL:")
        )
        status, count, reports = final_line[len("FINAL:") :].split()
        assert status == "APPROVED", final_line
        assert int(count) >= 2, final_line
        assert int(reports) >= 1, final_line
    finally:
        cleanup = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS " + os.environ["ISO_SCHEMA"] + " CASCADE"))
    await engine.dispose()
asyncio.run(main())
""",
            ],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert cleanup.returncode == 0, (
            f"DROP SCHEMA {schema} 失败:\n{cleanup.stdout}\n{cleanup.stderr}"
        )
