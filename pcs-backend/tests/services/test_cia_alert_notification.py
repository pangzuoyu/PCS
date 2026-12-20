"""CIA 告警接**站内信**（ADR-0055 · `TODO-305` · 裁决实施批 J · T3）。

## 为什么不 mock `notify()`

「service 调了 notify」用 mock 一断就绿，而 mock 恰好是「接线断了但全绿」的
最短路径 ⇒ ⇒ ⇒ 本文件断言**落库的那一行**（收件人 / kind / detail）。

## 四条硬约束（ADR-0055「落地口径」逐条钉住）

| # | 约束 | 用例 |
|---|---|---|
| 1 | **只在首次**进入 `NEED_RECALC` 时发（不刷屏） | `test_连续失败三次_发一条站内信` |
| 2 | 没人收件 ⇒ **不抛**、不写行 | `test_项目内没有设计师_不抛也不写行` |
| 3 | 审计写失败 ⇒ **不产生通知行**（且不炸扫描轮） | `test_审计写入失败_不产生通知行` |
| 4 | commit 失败 ⇒ **不推送**（无 phantom notification） | `test_commit_失败_不推送` |
"""

from __future__ import annotations

import uuid
from unittest.mock import patch

import pytest
from sqlalchemy import select

from app.core.enums import NotificationKind
from app.models.equipment import EquipmentList
from app.models.notification import Notification
from app.models.project import UserProject
from app.services.audit_service import AuditService
from app.services.cia_engine import CIAEngine

pytestmark = pytest.mark.asyncio

#: 扫描失败（`cia_engine._OUTCOME_FAILED`）
_FAILED = "FAILED"


def _make_equipment(project_id: uuid.UUID) -> EquipmentList:
    """最小 EquipmentList 行（含 NOT NULL 列）。"""
    return EquipmentList(
        project_id=project_id,
        workspace_id=uuid.uuid4(),
        type_code="PUMP",
        equipment_name=f"E-{uuid.uuid4().hex[:8]}",
        tag_number=f"T-{uuid.uuid4().hex[:8]}",
    )


async def _fail_once(engine: CIAEngine, eq: EquipmentList, audit: AuditService) -> None:
    """记一次「扫描失败」（直调 `_record_scan_outcome` —— 告警的唯一触发点）。"""
    await engine._record_scan_outcome(
        eq=eq,
        outcome=_FAILED,
        record_type="PipingResult",
        record_id=uuid.uuid4(),
        audit=audit,
    )


async def _notifications(db) -> list[Notification]:
    return list((await db.execute(select(Notification))).scalars().all())


# === 1. 只在首次进入 NEED_RECALC 时发 ======================================


async def test_连续失败三次_发一条站内信(db, make_user, project_id):
    """连续失败 3 次 ⇒ 设备进入 `NEED_RECALC` ⇒ **一条**站内信给项目内设计师。"""
    designer = await make_user(f"designer_{uuid.uuid4().hex[:8]}", ["DESIGNER"])
    db.add(
        UserProject(
            user_id=designer, project_id=project_id, role_in_project="DESIGNER"
        )
    )
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)
    audit = AuditService(db)
    for _ in range(3):
        await _fail_once(engine, eq, audit)

    rows = await _notifications(db)
    assert len(rows) == 1
    assert rows[0].kind == NotificationKind.EQUIPMENT_NEED_RECALC.value
    assert rows[0].recipient_id == designer
    assert rows[0].detail_json["project_id"] == str(project_id)


async def test_再次失败_不重复发(db, make_user, project_id):
    """设备**已经在** `NEED_RECALC` ⇒ 再失败也不发（不刷屏）。"""
    designer = await make_user(f"designer_{uuid.uuid4().hex[:8]}", ["DESIGNER"])
    db.add(
        UserProject(
            user_id=designer, project_id=project_id, role_in_project="DESIGNER"
        )
    )
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)
    audit = AuditService(db)
    for _ in range(5):
        await _fail_once(engine, eq, audit)

    assert len(await _notifications(db)) == 1


async def test_未达阈值_不发(db, make_user, project_id):
    """连续失败 2 次（未达阈值）⇒ 不发。"""
    designer = await make_user(f"designer_{uuid.uuid4().hex[:8]}", ["DESIGNER"])
    db.add(
        UserProject(
            user_id=designer, project_id=project_id, role_in_project="DESIGNER"
        )
    )
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)
    audit = AuditService(db)
    for _ in range(2):
        await _fail_once(engine, eq, audit)

    assert await _notifications(db) == []
    assert engine.pending_notifications == []


# === 2. 没人收件 ⇒ 不抛、不写行 ==========================================


async def test_项目内没有设计师_不抛也不写行(db, project_id):
    """项目里没人持全局角色 `DESIGNER` ⇒ 静默跳过（**不是**错误）。"""
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)
    audit = AuditService(db)
    for _ in range(3):
        await _fail_once(engine, eq, audit)  # 不抛

    assert await _notifications(db) == []
    assert engine.pending_notifications == []
    # 设备状态照常落库（告警失败不得影响主流程）
    await db.refresh(eq)
    assert eq.actual_data_status == "NEED_RECALC"


async def test_通知写失败_不炸扫描轮(db, make_user, project_id):
    """通知写失败 ⇒ catch + 日志 ⇒ **扫描轮继续**（设备状态照落）。"""
    designer = await make_user(f"designer_{uuid.uuid4().hex[:8]}", ["DESIGNER"])
    db.add(
        UserProject(
            user_id=designer, project_id=project_id, role_in_project="DESIGNER"
        )
    )
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)
    audit = AuditService(db)

    async def _boom(*args, **kwargs):
        raise RuntimeError("通知写入失败")

    with patch("app.services.cia_engine.notify_role", side_effect=_boom):
        for _ in range(3):
            await _fail_once(engine, eq, audit)  # 不抛

    assert await _notifications(db) == []
    await db.refresh(eq)
    assert eq.actual_data_status == "NEED_RECALC"


# === 3. 审计写失败 ⇒ 不产生通知行 =========================================


async def test_审计写入失败_不产生通知行(db, make_user, project_id):
    """审计写失败 ⇒ 抛到调用方 ⇒ **通知不写**（顺序：审计 → 通知）。"""
    designer = await make_user(f"designer_{uuid.uuid4().hex[:8]}", ["DESIGNER"])
    db.add(
        UserProject(
            user_id=designer, project_id=project_id, role_in_project="DESIGNER"
        )
    )
    eq = _make_equipment(project_id)
    db.add(eq)
    await db.flush()

    engine = CIAEngine(db)

    class _BoomAudit:
        async def write(self, **kwargs):
            raise RuntimeError("审计写入失败")

    with pytest.raises(RuntimeError):
        await _fail_once(engine, eq, _BoomAudit())

    assert await _notifications(db) == []


# === 4. 推送必须在 commit 之后 =============================================


async def test_commit_成功_推送待发载荷(db_session):
    """提交成功 ⇒ 载荷被 `publish` 一次。"""
    from app.workers import cia_tasks

    calls: list[list] = []

    async def _fake_publish(payloads):
        calls.append(payloads)

    class _FakeSession:
        async def __aenter__(self):
            return db_session

        async def __aexit__(self, *exc):
            return None

    with patch("app.workers.cia_tasks.get_async_session_factory") as factory:
        factory.return_value = lambda: _FakeSession()
        with patch("app.services.cia_engine.CIAEngine.scan_stale", return_value=0):
            with patch(
                "app.workers.cia_tasks.sync_equipment_sources",
                return_value={"marked": 0, "sources": 0, "created": 0},
            ):
                with patch.object(cia_tasks, "publish", _fake_publish):
                    await cia_tasks.scan_stale_full(ctx={})

    assert len(calls) == 1


async def test_commit_失败_不推送(db_session):
    """⚠️ **commit 失败 ⇒ 绝不推送** ⇒ ⇒ ⇒ 否则用户收到一条会被回滚的通知
    （phantom notification：看得见、点不着）。"""
    from app.workers import cia_tasks

    calls: list[list] = []

    async def _fake_publish(payloads):
        calls.append(payloads)

    class _FailingSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return None

        async def execute(self, *args, **kwargs):
            class _Result:
                def scalar_one(self):
                    return True

            return _Result()

        async def commit(self):
            raise RuntimeError("提交失败")

    with patch("app.workers.cia_tasks.get_async_session_factory") as factory:
        factory.return_value = lambda: _FailingSession()
        with patch("app.services.cia_engine.CIAEngine.scan_stale", return_value=0):
            with patch(
                "app.workers.cia_tasks.sync_equipment_sources",
                return_value={"marked": 0, "sources": 0, "created": 0},
            ):
                with patch.object(cia_tasks, "publish", _fake_publish):
                    with pytest.raises(RuntimeError):
                        await cia_tasks.scan_stale_full(ctx={})

    assert calls == []
