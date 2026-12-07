"""写 `deliverables.sign_status` 的三条路径 —— **必须**在 D 行锁下
（TODO-248 · TODO-249）。

## 断什么

`deliverable_service.issue` 写 PENDING · `change_notice_service.cancel_change_notice`
写 OBSOLETE ⇒ ⇒ ⇒ 两处**都不取 `deliverables` 行锁**
⇒ ⇒ ⇒ 与批 D 已持 D 锁的 `sign_step`（写 APPROVED / DRAFT）之间**仍有交错窗口**：

- **作废 vs 签署**：`cancel` 的探针**不加锁** ⇒ 读到 PENDING ⇒ 此刻 `sign_step`
  签成 APPROVED ⇒ `cancel` 的 flush 把 **APPROVED 覆盖成 OBSOLETE**
  ⇒ ⇒ ⇒ 已批准的变更单显示成「已作废」（而记录早已被 `close_on_approved`
  关成 CHECKED ⇒ 单与记录对不上）。
- **两个并发 issue**：两边都过幂等探针 ⇒ `_next_rev` 算出**同一个 rev**
  （`deliverable_versions` **没有** `(deliverable_id, rev)` 唯一约束）
  ⇒ ⇒ ⇒ 两行同 rev 的版本 + `sign_status` 互相覆盖。

## 三层断言（缺一层 ⇒ 「把锁删了」仍可能全绿）

① **接线** —— spy **消费方模块自己的**绑定名（bug-2131：spy 源模块 = 恒绿）；
② **陈旧读行为守卫** —— 「预读 + 另一事务改库」⇒ 闸必须看到**新值**
   ⇒ ⇒ ⇒ **默认车道就能跑**（成因是 identity map，与方言无关）；
③ **竞态窗口** —— 作废与签署相遇 ⇒ 必须 **409** 且**不能**把 APPROVED 覆盖成 OBSOLETE。

⚠️ 「锁真的串行」只能在 **PG 车道**证 ⇒ ⇒ ⇒ 见
`tests/services/test_deliverable_sign_status_lock_pg.py`。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.services import change_notice_service, deliverable_service
from app.services.change_notice_service import ChangeNoticeService
from app.services.deliverable_service import DeliverableService

pytestmark = pytest.mark.asyncio

_STEPS = [
    {
        "step_order": 1,
        "sign_role": "DESIGNER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    }
]

_RECORD_TYPE = "PIPE_RESULT"


async def _matrix(db: AsyncSession, project_id: uuid.UUID) -> uuid.UUID:
    """签署矩阵 + 项目绑定（`issue` 的 `_assert_matrix_bound` 要它）。"""
    matrix = SignatureMatrix(
        matrix_name=f"矩阵-{uuid.uuid4().hex[:8]}",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=_STEPS,
        status="ACTIVE",
    )
    db.add(matrix)
    await db.flush()
    db.add(
        ProjectSignatureMatrixBinding(
            project_id=project_id, module="RECORD", matrix_id=matrix.matrix_id
        )
    )
    await db.flush()
    return matrix.matrix_id


async def _draft(
    db: AsyncSession, project_id: uuid.UUID, matrix_id: uuid.UUID
) -> Deliverable:
    """一张**草稿态**交付物（无版本行 ⇒ 可签发）。"""
    deliverable = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=f"CB-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="待签发计算书",
        current_rev="0",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status=DeliverableSignStatus.DRAFT,
    )
    db.add(deliverable)
    await db.flush()
    return deliverable


async def _change_notice(
    db: AsyncSession, project_id: uuid.UUID, matrix_id: uuid.UUID
) -> tuple[Deliverable, DeliverableVersion, uuid.UUID]:
    """一张**变更单**（交付物 + 版本行 + 记录绑定）⇒ 它的记录被绑住。

    ⚠️ `cancel_change_notice` 按 **binding** 找单（不是按 scope）⇒ 必须有绑定行。
    """
    deliverable = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type="CHANGE_NOTICE",
        scope_type="CUSTOM",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=f"CN-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="变更单",
        current_rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        sign_status=DeliverableSignStatus.PENDING,
    )
    db.add(deliverable)
    await db.flush()
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CHANGE",
        version_description="变更单版本",
        record_snapshot_json={"record_count": 1},
        signature_summary_json={"matrix_id": str(matrix_id), "steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    record_id = uuid.uuid4()
    db.add(
        DeliverableRecordBinding(
            deliverable_version_id=version.version_id,
            record_type=_RECORD_TYPE,
            record_id=record_id,
            record_hash="h",
            old_record_hash_before_change="h0",
        )
    )
    await db.flush()
    return deliverable, version, record_id


# ---------------------------------------------------------------------------
# ① 接线（spy **消费方模块自己的**绑定名 · bug-2131）
# ---------------------------------------------------------------------------


async def test_issue_uses_the_deliverable_locking_builder(
    db_session, project_id, monkeypatch
):
    """接线：`issue` **真的**锁 `deliverables` 行（TODO-249）。

    ⚠️ 不锁 ⇒ 幂等探针 / `_next_rev` / `sign_status = PENDING` 三处各看各的快照
    ⇒ ⇒ ⇒ 两个并发 `issue` 产出**同一个 rev** 的两行版本。
    """
    seen: list[uuid.UUID] = []
    original = deliverable_service.build_deliverable_for_update_stmt

    def spy(deliverable_id):
        seen.append(deliverable_id)
        return original(deliverable_id)

    monkeypatch.setattr(
        deliverable_service, "build_deliverable_for_update_stmt", spy, raising=True
    )

    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _draft(db_session, project_id, matrix_id)
    await db_session.commit()

    await DeliverableService.issue(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        actor_user_id=uuid.uuid4(),
    )

    assert seen == [deliverable.deliverable_id], (
        f"issue 没锁 deliverables 行（实际 {seen}）⇒ ⇒ ⇒ "
        f"并发 issue 会各自按快照写（TODO-249 未修）"
    )


async def test_cancel_change_notice_uses_the_deliverable_locking_builder(
    db_session, project_id, monkeypatch
):
    """接线：`cancel_change_notice` **真的**锁 `deliverables` 行（TODO-248）。

    ⚠️ 不锁 ⇒ 探针读到 PENDING 之后、`sign_step` 签成 APPROVED ⇒
    ⇒ ⇒ ⇒ 本处把 APPROVED **覆盖成 OBSOLETE**。
    """
    seen: list[uuid.UUID] = []
    original = change_notice_service.build_deliverable_for_update_stmt

    def spy(deliverable_id):
        seen.append(deliverable_id)
        return original(deliverable_id)

    monkeypatch.setattr(
        change_notice_service,
        "build_deliverable_for_update_stmt",
        spy,
        raising=True,
    )

    matrix_id = await _matrix(db_session, project_id)
    deliverable, _version, record_id = await _change_notice(
        db_session, project_id, matrix_id
    )
    await db_session.commit()

    await ChangeNoticeService.cancel_change_notice(
        db_session,
        record_type=_RECORD_TYPE,
        record_id=record_id,
        actor_user_id=uuid.uuid4(),
        reason="作废原因",
    )

    assert seen == [deliverable.deliverable_id], (
        f"cancel_change_notice 没锁 deliverables 行（实际 {seen}）⇒ ⇒ ⇒ "
        f"作废与签署之间仍有窗口（TODO-248 未修）"
    )


# ---------------------------------------------------------------------------
# ② 行为：happy path 不能被锁改坏
# ---------------------------------------------------------------------------


async def test_issue_still_succeeds_under_the_lock(db_session, project_id):
    """⚠️ 加锁**不许**改行为：草稿态交付物照常签发出版本行 + 置 PENDING。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _draft(db_session, project_id, matrix_id)
    await db_session.commit()

    version = await DeliverableService.issue(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        actor_user_id=uuid.uuid4(),
    )

    assert version.rev == "1"
    fresh = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert fresh is not None
    assert fresh.sign_status == DeliverableSignStatus.PENDING
    assert fresh.current_rev == "1"


async def test_cancel_change_notice_still_voids_the_notice(db_session, project_id):
    """⚠️ 加锁**不许**改行为：单据照常变 OBSOLETE，理由等字段不变。"""
    matrix_id = await _matrix(db_session, project_id)
    deliverable, _version, record_id = await _change_notice(
        db_session, project_id, matrix_id
    )
    await db_session.commit()

    result = await ChangeNoticeService.cancel_change_notice(
        db_session,
        record_type=_RECORD_TYPE,
        record_id=record_id,
        actor_user_id=uuid.uuid4(),
        reason="作废原因",
    )

    assert result["sign_status"] == DeliverableSignStatus.OBSOLETE.value
    fresh = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert fresh is not None
    assert fresh.sign_status == DeliverableSignStatus.OBSOLETE


# ---------------------------------------------------------------------------
# ③ 陈旧读守卫：`issue` 的幂等闸必须读**锁定后**的行（默认车道就能跑）
# ---------------------------------------------------------------------------


async def test_issue_rejects_when_sign_status_changed_underneath(
    db_session, project_id
):
    """⚠️ 幂等闸 `deliverable.sign_status != DRAFT` 必须读**锁定后**的行。

    **回归背景**（TODO-249）：旧写法用 `get_or_404`（`db.get`）⇒ ⇒ ⇒ 放进
    identity map 的**那份副本从不被重查** ⇒ ⇒ ⇒ 而 `deliverables` 行**不取锁**
    ⇒ ⇒ ⇒ 并发下另一个事务把单**签成 PENDING**（或 APPROVED），本请求仍按旧的
    DRAFT 放行 ⇒ ⇒ ⇒ **再签一个版本**（同 version_purpose 出现两行版本）。

    ⚠️ 本用例**不需要真并发**：用「同 session 预读 + 另一事务改库」复现
    **同一形态**的陈旧读（成因是 identity map，与方言无关）。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable = await _draft(db_session, project_id, matrix_id)
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description="已有版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db_session.add(version)
    await db_session.commit()

    # ① 预读 ⇒ 交付物行进 identity map（副本 = DRAFT）
    pre = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert pre is not None
    assert pre.sign_status == DeliverableSignStatus.DRAFT

    # ② 另一个事务把它**签成 PENDING**（**不**同步 identity map ⇒ ORM 手里仍是旧副本）
    await db_session.execute(
        update(Deliverable)
        .where(Deliverable.deliverable_id == deliverable.deliverable_id)
        .values(sign_status=DeliverableSignStatus.PENDING)
        .execution_options(synchronize_session=False)
    )
    await db_session.commit()

    # ②' 证明 ORM 手里那份**确实**是旧的（identity map 没被同步）
    assert pre.sign_status == DeliverableSignStatus.DRAFT, (
        "identity map 里的副本被同步了 ⇒ ⇒ ⇒ 本用例测不到陈旧读"
    )

    # ③ 幂等闸必须看到**锁定后**的行 ⇒ ⇒ ⇒ 拒签（409）
    with pytest.raises(PcsError) as exc:
        await DeliverableService.issue(
            db_session,
            deliverable_id=deliverable.deliverable_id,
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            actor_user_id=uuid.uuid4(),
        )
    assert exc.value.code == "DELIVERABLE_ALREADY_ISSUED", exc.value.code
    assert exc.value.status == 409, exc.value.status


# ---------------------------------------------------------------------------
# ④ 竞态窗口：作废 vs 签署（TODO-248）
# ---------------------------------------------------------------------------


async def test_cancel_rejects_when_the_notice_was_closed_meanwhile(
    db_session, project_id, monkeypatch
):
    """⚠️ 作废与签署相遇 ⇒ 必须 **409**，且**不能**把 APPROVED 覆盖成 OBSOLETE。

    **回归背景**（TODO-248）：`cancel_change_notice` 的探针**不加锁**
    ⇒ ⇒ ⇒ 「探针说开着」与「写 OBSOLETE」之间**有窗口** ⇒ ⇒ ⇒ 并发下
    `sign_step` 签成 APPROVED 之后，本处把 **APPROVED 覆盖成 OBSOLETE**
    ⇒ ⇒ ⇒ 已批准的变更单显示成「已作废」（记录已被 `close_on_approved` 关掉）。

    ⚠️ 竞态怎么造：探针与加锁读之间**插一个「另一个事务」**——探针**返回之后**
    （正是加锁读**之前**）把状态改成 APPROVED。
    ⇒ ⇒ ⇒ 断言的是**生产代码**的判定，不是 mock 的返回值。
    """
    matrix_id = await _matrix(db_session, project_id)
    deliverable, _version, record_id = await _change_notice(
        db_session, project_id, matrix_id
    )
    await db_session.commit()

    original = ChangeNoticeService._find_open_notice_for_record
    injected = {"done": False}

    async def spy(db, *, record_type, record_id):
        notice = await original(db, record_type=record_type, record_id=record_id)
        if not injected["done"] and notice is not None:
            injected["done"] = True
            # 「另一个事务」：把单签成 APPROVED（**不**同步 identity map）
            await db.execute(
                update(Deliverable)
                .where(Deliverable.deliverable_id == notice.deliverable_id)
                .values(sign_status=DeliverableSignStatus.APPROVED)
                .execution_options(synchronize_session=False)
            )
            await db.flush()
        return notice

    monkeypatch.setattr(
        ChangeNoticeService,
        "_find_open_notice_for_record",
        spy,
        raising=True,
    )

    with pytest.raises(PcsError) as exc:
        await ChangeNoticeService.cancel_change_notice(
            db_session,
            record_type=_RECORD_TYPE,
            record_id=record_id,
            actor_user_id=uuid.uuid4(),
            reason="作废原因",
        )
    assert exc.value.code == "CHANGE_NOTICE_ALREADY_CLOSED", exc.value.code
    assert exc.value.status == 409, exc.value.status

    # ⚠️ **最要紧的一条**：状态必须仍是 APPROVED ⇒ ⇒ ⇒ 没被覆盖成 OBSOLETE
    fresh = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert fresh is not None
    assert fresh.sign_status == DeliverableSignStatus.APPROVED, (
        f"作废把状态覆盖成了 {fresh.sign_status} ⇒ ⇒ ⇒ "
        f"已批准的变更单显示成「已作废」（TODO-248 未修）"
    )
