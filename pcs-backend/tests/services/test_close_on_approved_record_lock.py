"""`close_on_approved` 的**记录行持锁读** + **绑定定序**（TODO-253）。

## 断什么

`close_on_approved` 关记录前的闸是「记录还在不在 `CHANGED`」⇒ ⇒ ⇒
这条闸必须读**锁住的那一行**。

⚠️ 原来用 `db.get(model, binding.record_id)` ⇒ ⇒ ⇒ 命中 identity map 时
**返回那份旧副本、从不重查** ⇒ ⇒ ⇒ 并发下另一个事务已把记录作废
（`OBSOLETE`），本处仍按旧值判 `CHANGED` ⇒ ⇒ ⇒ **无条件写 `CHECKED`**
⇒ ⇒ ⇒ **复活一条已作废的记录**。

⚠️ **不是竞态能靠行锁消掉的**：这是**读到了陈旧副本** ⇒ ⇒ ⇒ 必须
`populate_existing=True`（绕过 identity map）⇒ ⇒ ⇒ 醒来后**重读**。

## 第二条：绑定**定序**

逐条**加锁读** ⇒ ⇒ ⇒ 两条变更单若绑的是**同一批记录**、而绑定行的顺序
**不同** ⇒ ⇒ ⇒ 两边各持一半锁 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**。
⇒ ⇒ ⇒ 锁序必须**全局确定** ⇒ ⇒ ⇒ 按 `(record_type, record_id)` 排序。

## 四层断言

① **接线** —— spy **消费方模块自己的**绑定名（bug-2131：spy 源模块 = 恒绿）；
② **陈旧读守卫** —— 「预读进 identity map → 另一事务改成 `OBSOLETE`」
   ⇒ ⇒ ⇒ 必须 **409** 且**不许**写 `CHECKED`（默认车道就能跑 · 成因是
   identity map，与方言无关）；
③ **定序** —— 锁点顺序 == 排序后顺序（**故意**让插入序 ≠ 排序序）；
④ **正向对照** —— `CHANGED` ⇒ 照常关成 `CHECKED`（闸不许过拦）。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.calc import ReliefResult
from app.models.deliverable import Deliverable
from app.models.enums import RecordSignStatus9, ReliefScenario
from app.models.project import Project, Workspace
from app.services import change_notice_service
from app.services.change_notice_service import (
    ChangeNoticeService,
    ChangeType,
    TriggeredBy,
)

pytestmark = pytest.mark.asyncio


class _Actor:
    def __init__(self, user_id: uuid.UUID) -> None:
        self.user_id = user_id
        self.role = "DESIGNER"
        self.username = "tester"


async def _make_project(db: AsyncSession) -> Project:
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="记录行锁测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db.add(proj)
    await db.flush()
    return proj


async def _make_changed_record(
    db: AsyncSession, project: Project, relief_id: uuid.UUID | None = None
) -> ReliefResult:
    """一条 `CHANGED` 态的记录（泄放结果 —— 轻量、不牵设备 FK）。"""
    rec = ReliefResult(
        relief_id=relief_id or uuid.uuid4(),
        project_id=project.project_id,
        workspace_id=uuid.uuid4(),
        source_equipment_id=uuid.uuid4(),
        relief_scenario=ReliefScenario.FIRE,
        sign_status=RecordSignStatus9.CHANGED,
        record_hash="h1",
    )
    db.add(rec)
    await db.flush()
    return rec


async def _create_notice(
    db: AsyncSession,
    project: Project,
    rec: ReliefResult,
    extra: list[ReliefResult] | None = None,
) -> dict:
    """建一张变更单（可绑多条记录）。"""
    extra = extra or []
    result = await ChangeNoticeService.create_change_notice(
        db,
        project_id=project.project_id,
        record_id=rec.relief_id,
        change_type=ChangeType.DATA_CORRECTION,
        reason="管径修正",
        triggered_by=TriggeredBy.MANUAL,
        actor=_Actor(uuid.uuid4()),
        record_table=ReliefResult,
        record_ids=[rec.relief_id, *(r.relief_id for r in extra)] or None,
    )
    await db.commit()
    return result


async def _load_deliverable(db: AsyncSession, deliverable_id) -> Deliverable:
    deliverable = (
        await db.execute(
            select(Deliverable).where(Deliverable.deliverable_id == deliverable_id)
        )
    ).scalar_one()
    return deliverable


# ---------------------------------------------------------------------------
# ① 接线
# ---------------------------------------------------------------------------


async def test_close_on_approved_locks_the_record_row(db, monkeypatch):
    """⚠️ `close_on_approved` **真的**走共用的记录行加锁读
    （`build_record_for_update_stmt` ⇒ `with_for_update` + `populate_existing`）。

    ⚠️ spy 打在**消费方模块自己的**绑定名上（`change_notice_service.`）
    ⇒ ⇒ ⇒ 打在 `app.db.locking` 上是**恒绿**（bug-2131）。
    """
    seen: list[tuple[str, uuid.UUID]] = []
    original = change_notice_service.build_record_for_update_stmt

    def spy(model, record_id):
        seen.append((model.__name__, record_id))
        return original(model, record_id)

    monkeypatch.setattr(
        change_notice_service, "build_record_for_update_stmt", spy, raising=True
    )

    project = await _make_project(db)
    rec = await _make_changed_record(db, project)
    created = await _create_notice(db, project, rec)
    deliverable = await _load_deliverable(db, created["deliverable_id"])

    await ChangeNoticeService.close_on_approved(
        db, deliverable=deliverable, actor_user_id=uuid.uuid4()
    )

    assert seen == [("ReliefResult", rec.relief_id)], (
        f"close_on_approved 没走记录行加锁读（实际 {seen}）⇒ ⇒ ⇒ "
        f"闸读的是 identity map 里的陈旧副本 ⇒ ⇒ ⇒ 会复活已作废的记录"
    )


# ---------------------------------------------------------------------------
# ② 陈旧读守卫（默认车道就能跑）
# ---------------------------------------------------------------------------


async def test_close_on_approved_rejects_a_record_voided_meanwhile(db):
    """⚠️ 记录在关闭前被**别处作废** ⇒ 必须 **409**，且**不许**写 `CHECKED`。

    ⚠️ 本用例**不需要真并发**：用「同 session 预读 + 另一事务改库」复现
    **同一形态**的陈旧读（成因是 identity map，与方言无关）。

    ⚠️ 手法：`update(...).execution_options(synchronize_session=False)`
    ⇒ ⇒ ⇒ 库里的行已是 `OBSOLETE`，而 ORM 手里那份**仍是 `CHANGED`**
    ⇒ ⇒ ⇒ 这正是 `db.get` 会读到的内容。
    """
    project = await _make_project(db)
    rec = await _make_changed_record(db, project)
    relief_id = rec.relief_id
    created = await _create_notice(db, project, rec)
    deliverable = await _load_deliverable(db, created["deliverable_id"])

    # ① 「另一个事务」把记录作废（**不**同步 identity map ⇒ ORM 手里仍是旧的）
    await db.execute(
        update(ReliefResult)
        .where(ReliefResult.relief_id == relief_id)
        .values(sign_status=RecordSignStatus9.OBSOLETE)
        .execution_options(synchronize_session=False)
    )
    await db.commit()

    # ② 证明 ORM 手里那份**确实**是旧的（identity map 没被同步）
    assert rec.sign_status == RecordSignStatus9.CHANGED, (
        "identity map 里的副本被同步了 ⇒ ⇒ ⇒ 本用例测不到陈旧读"
    )

    # ③ 闸必须读**锁住的那一行** ⇒ ⇒ ⇒ 拒（而不是复活它）
    with pytest.raises(PcsError) as exc:
        await ChangeNoticeService.close_on_approved(
            db, deliverable=deliverable, actor_user_id=uuid.uuid4()
        )
    assert exc.value.code == "CHANGE_NOTICE_RECORD_BAD_STATE", exc.value.code
    assert exc.value.status == 409, exc.value.status

    # ④ ⚠️ **最要紧的一条**：记录**不许**被写成 CHECKED
    await db.rollback()
    fresh = (
        await db.execute(
            select(ReliefResult).where(ReliefResult.relief_id == relief_id)
        )
    ).scalar_one()
    assert fresh.sign_status == RecordSignStatus9.OBSOLETE, (
        f"记录被复活成了 {fresh.sign_status} ⇒ ⇒ ⇒ "
        f"已作废的记录被变更单重新生效（TODO-253 未修）"
    )


# ---------------------------------------------------------------------------
# ③ 绑定定序（死锁防线）
# ---------------------------------------------------------------------------


async def test_close_on_approved_locks_bindings_in_a_deterministic_order(
    db, monkeypatch
):
    """⚠️ 锁点顺序必须是**排序后**的顺序 ⇒ ⇒ ⇒ 同一批记录**永远**同序被锁。

    ⚠️ 故意让**插入序 ≠ 排序序**（记录 id 的 hex 串序 ≠ 插入序）
    ⇒ ⇒ ⇒ 否则本用例恒绿（插进去本来就是有序的）。
    """
    project = await _make_project(db)
    # str(uuid) 排序：int=2 的 hex 串以 "…002" 结尾，int=10 以 "…00a" 结尾
    # ⇒ ⇒ ⇒ 排序后 2 在 10 **前面** ⇒ ⇒ ⇒ 插入序（10, 2）与排序序相反。
    ids = [uuid.UUID(int=10), uuid.UUID(int=2)]
    records = [await _make_changed_record(db, project, relief_id=i) for i in ids]
    created = await _create_notice(db, project, records[0], extra=[records[1]])
    deliverable = await _load_deliverable(db, created["deliverable_id"])

    seen: list[uuid.UUID] = []
    original = change_notice_service.build_record_for_update_stmt

    def spy(model, record_id):
        seen.append(record_id)
        return original(model, record_id)

    monkeypatch.setattr(
        change_notice_service, "build_record_for_update_stmt", spy, raising=True
    )

    await ChangeNoticeService.close_on_approved(
        db, deliverable=deliverable, actor_user_id=uuid.uuid4()
    )

    assert seen == sorted(ids, key=str), (
        f"锁点顺序 {seen} 不是排序后顺序 {sorted(ids, key=str)} ⇒ ⇒ ⇒ "
        f"两条变更单绑同一批记录时可能互等（死锁）"
    )


# ---------------------------------------------------------------------------
# ④ 正向对照（闸不许过拦）
# ---------------------------------------------------------------------------


async def test_close_on_approved_still_closes_a_changed_record(db):
    """⚠️ 加锁**不许**改行为：`CHANGED` ⇒ 照常关成 `CHECKED`。"""
    project = await _make_project(db)
    rec = await _make_changed_record(db, project)
    created = await _create_notice(db, project, rec)
    deliverable = await _load_deliverable(db, created["deliverable_id"])

    result = await ChangeNoticeService.close_on_approved(
        db, deliverable=deliverable, actor_user_id=uuid.uuid4()
    )
    await db.commit()

    assert result["from"] == "CHANGED"
    assert result["to"] == "CHECKED"
    await db.refresh(rec)
    assert rec.sign_status == RecordSignStatus9.CHECKED.value
