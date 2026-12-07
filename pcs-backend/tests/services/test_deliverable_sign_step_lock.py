"""`sign_step` 的**行锁守卫**（TODO-119 · 站点 3）。

## 断什么

`DeliverableService.sign_step` 对 `DeliverableVersion` 是**读-改-写**
（`signature_summary_json` **整列覆盖**：读出旧快照 ⇒ 加一条签名条目 ⇒ 整列写回）
⇒ ⇒ ⇒ **必须**加行锁（bug-2265）。

⚠️ **TODO-119 收口时实测**：`sign_step` 的加锁 select **没有**
`populate_existing=True` ⇒ ⇒ ⇒ 违反站着的铁律
（`.wolf/cerebrum.md:478` · C-1 / bug-2122）⇒ ⇒ ⇒ 今天无害
（没人预读过那一行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读**。

⇒ ⇒ ⇒ 现在它走共用核心 `app/db/locking.py::apply_row_lock`
⇒ ⇒ ⇒ 两个子句**绑死** ⇒ ⇒ ⇒ 漏不掉。

## 三条断言（缺一条 ⇒ 「删掉锁/删掉 populate_existing」仍可能全绿）

1. **方言级**：`with_for_update()` 在 SQLite 上被**方言省略**（单测里等于
   压根没有锁）⇒ 只能靠「用 PG 方言编译**生产 builder**、断言 SQL 里含
   `FOR UPDATE`」来钉住机制；
2. **`populate_existing`**：**单独**断言 ⇒ 删掉它测试仍然绿（行为看着正常）；
3. **接线 + 行为**：接线 = `sign_step` **真的**调那个 builder
   （⚠️ spy 错层级 = 假闸门 · bug-2131）；行为 = 「同 session 预读 + 另一事务
   改库 ⇒ 加锁读必须看到**新值**」⇒ ⇒ ⇒ **不需要真并发**（成因是
   identity map，与方言无关）⇒ ⇒ ⇒ **默认车道就能跑**。

## TODO-230 追加（`deliverables` 行也要锁）

`sign_step` 的闸 `deliverable.sign_status != PENDING` 之前读的是 `get_or_404`
（`db.get`）放进 identity map 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁**
⇒ ⇒ ⇒ ⇒ 闸与它守护的写（APPROVED / DRAFT）之间**没有原子性**。

⇒ ⇒ ⇒ 本文件补：④ `deliverables` 锁的方言级 + `populate_existing` 断言
⇒ ⇒ ⇒ ⑤ 接线 spy（`build_deliverable_for_update_stmt`）
⇒ ⇒ ⇒ ⑥ **陈旧读行为守卫**（预读 + 另一事务改库 ⇒ 闸必须拒签 409）
⇒ ⇒ ⇒ ⑦ 归属校验并进加锁语句（TODO-233 ⇒ 不属主的版本行**不被锁**）。

⚠️ 「锁真的串行」只能在 **PG 车道**证 ⇒ ⇒ ⇒ 见
`tests/services/test_deliverable_sign_step_pg.py`。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import update
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.services import deliverable_service
from app.services.deliverable_service import DeliverableService

pytestmark = pytest.mark.asyncio

_STEPS = [
    {
        "step_order": 1,
        "sign_role": "DESIGNER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    },
]


async def _issued(
    db: AsyncSession, project_id: uuid.UUID
) -> tuple[Deliverable, DeliverableVersion]:
    """一个已签发（sign_status=PENDING）的交付物 + 它的版本行。"""
    matrix = SignatureMatrix(
        matrix_name="签署矩阵",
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
    deliverable = Deliverable(
        matrix_id=matrix.matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-001",
        doc_no_mode="MANUAL",
        title="泵计算书",
        current_rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status=DeliverableSignStatus.PENDING,
    )
    db.add(deliverable)
    await db.flush()
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description="签发版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    return deliverable, version


async def _another_issued(
    db: AsyncSession, project_id: uuid.UUID, matrix_id: uuid.UUID
) -> DeliverableVersion:
    """**同一项目**下的第二张交付物 + 它的版本行（复用同一矩阵）。

    ⚠️ 不能直接再调一次 `_issued`：`signature_matrices` 有
    `(matrix_name, status)` 唯一约束、`project_signature_matrix_bindings` 有
    `(project_id, module)` 唯一约束 ⇒ ⇒ ⇒ 第二次建矩阵/绑定会**撞约束**。
    """
    deliverable = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type="CALCULATION_BOOK",
        scope_type="PROJECT_ALL",
        scope_value=str(uuid.uuid4())[:8],
        doc_no="CB-002",
        doc_no_mode="MANUAL",
        title="第二本计算书",
        current_rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        sign_status=DeliverableSignStatus.PENDING,
    )
    db.add(deliverable)
    await db.flush()
    version = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev="1",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description="签发版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    return version


# ---------------------------------------------------------------------------
# ① 方言级 + ② populate_existing（打**生产 builder**）
# ---------------------------------------------------------------------------


async def test_lock_stmt_emits_for_update_on_postgres_dialect() -> None:
    """方言级：PG 方言下真的带 `FOR UPDATE`（钉**机制**）。"""
    stmt = deliverable_service.build_version_for_update_stmt(
        uuid.uuid4(), uuid.uuid4()
    )
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql, sql


async def test_lock_stmt_sets_populate_existing() -> None:
    """⚠️ **单独**断言 `populate_existing` —— 它是 C-1 的修复点。

    删掉它 ⇒ SQLite 上行为看着正常（方言省略 `FOR UPDATE`）⇒ 测试仍然绿
    ⇒ ⇒ ⇒ 必须单独钉。
    """
    stmt = deliverable_service.build_version_for_update_stmt(
        uuid.uuid4(), uuid.uuid4()
    )
    assert stmt.get_execution_options().get("populate_existing") is True


async def test_version_lock_stmt_filters_by_deliverable_id() -> None:
    """⚠️ **归属校验必须并进加锁语句**（TODO-233）—— 不得落在锁窗口**之后**。

    旧写法是「先锁 `version_id` ⇒ 再查 `version.deliverable_id`」⇒ ⇒ ⇒
    归属检查落在**锁窗口内** ⇒ ⇒ ⇒ 与 `stream_batch_service.py:258` 修过的
    「锁序侧信道」**同形**（bug-2148）⇒ ⇒ ⇒ 不属主的版本行**会被锁住**。

    ⇒ ⇒ ⇒ WHERE **必须同时**含 `version_id` 与 `deliverable_id`。
    """
    stmt = deliverable_service.build_version_for_update_stmt(
        uuid.uuid4(), uuid.uuid4()
    )
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "deliverable_versions.version_id" in sql, sql
    assert "deliverable_versions.deliverable_id" in sql, sql


# ---------------------------------------------------------------------------
# ①' `deliverables` 行的锁（TODO-230）—— 闸 `sign_status` 读的必须是**锁定后**的行
# ---------------------------------------------------------------------------


async def test_deliverable_lock_stmt_emits_for_update_on_postgres_dialect() -> None:
    """方言级：`deliverables` 行也要有 `FOR UPDATE`（钉**机制**）。"""
    stmt = deliverable_service.build_deliverable_for_update_stmt(uuid.uuid4())
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql, sql


async def test_deliverable_lock_stmt_sets_populate_existing() -> None:
    """⚠️ **单独**断言 `populate_existing` —— 它是 C-1 的修复点。

    删掉它 ⇒ 闸读到的还是 identity map 里的**旧副本** ⇒ ⇒ ⇒ 并发下
    「已被退回的单」照样放行 ⇒ ⇒ ⇒ 而 SQLite 上行为看着正常 ⇒ 测试仍然绿
    ⇒ ⇒ ⇒ 必须单独钉。
    """
    stmt = deliverable_service.build_deliverable_for_update_stmt(uuid.uuid4())
    assert stmt.get_execution_options().get("populate_existing") is True


# ---------------------------------------------------------------------------
# ③ 接线断言（spy **消费方模块自己的**绑定名）
# ---------------------------------------------------------------------------


async def test_sign_step_uses_the_locking_builder(db_session, project_id, monkeypatch):
    """接线断言：`sign_step` **真的**走那个 builder（不是自己手写一条）。

    ⚠️ spy 的是**消费方模块自己的**绑定名
    （`deliverable_service.build_version_for_update_stmt`）
    ⇒ ⇒ ⇒ **不是** `app.db.locking.apply_row_lock`
    ⇒ ⇒ ⇒ 后者无效（各模块是 `from … import` ⇒ 源模块被换掉也不影响
    已绑定的名字 ⇒ ⇒ ⇒ spy 源模块 = **恒绿** ⇒ ⇒ ⇒ 假闸门 · bug-2131）。
    """
    seen: list[tuple[uuid.UUID, uuid.UUID]] = []
    original = deliverable_service.build_version_for_update_stmt

    def spy(version_id, deliverable_id):
        seen.append((version_id, deliverable_id))
        return original(version_id, deliverable_id)

    monkeypatch.setattr(
        deliverable_service, "build_version_for_update_stmt", spy, raising=True
    )

    deliverable, version = await _issued(db_session, project_id)
    await db_session.commit()

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SIGN",
        actor_user_id=uuid.uuid4(),
        actor_role="DESIGNER",
    )

    assert seen == [(version.version_id, deliverable.deliverable_id)], (
        f"sign_step 没走加锁 builder（实际 {seen}）⇒ ⇒ ⇒ 行锁那条路径失效了"
    )


async def test_sign_step_uses_the_deliverable_locking_builder(
    db_session, project_id, monkeypatch
):
    """接线断言：`sign_step` **真的**锁了 `deliverables` 行（TODO-230）。

    ⚠️ 不锁这一行 ⇒ 闸 `sign_status` 读的仍是 identity map 里的**旧副本**
    ⇒ ⇒ ⇒ 并发下「已被退回/已批准的单」照样放行。

    ⚠️ spy 的仍是**消费方模块自己的**绑定名（bug-2131）。
    """
    seen: list[uuid.UUID] = []
    original = deliverable_service.build_deliverable_for_update_stmt

    def spy(deliverable_id):
        seen.append(deliverable_id)
        return original(deliverable_id)

    monkeypatch.setattr(
        deliverable_service, "build_deliverable_for_update_stmt", spy, raising=True
    )

    deliverable, version = await _issued(db_session, project_id)
    await db_session.commit()

    await DeliverableService.sign_step(
        db_session,
        deliverable_id=deliverable.deliverable_id,
        version_id=version.version_id,
        step_index=1,
        decision="SIGN",
        actor_user_id=uuid.uuid4(),
        actor_role="DESIGNER",
    )

    assert seen == [deliverable.deliverable_id], (
        f"sign_step 没锁 deliverables 行（实际 {seen}）⇒ ⇒ ⇒ "
        f"sign_status 闸读的是**陈旧**行（TODO-230）"
    )


# ---------------------------------------------------------------------------
# ③ 行为守卫（**默认车道**就能跑 —— 成因是 identity map，与方言无关）
# ---------------------------------------------------------------------------


async def test_locked_read_is_not_shadowed_by_stale_identity_map(
    db_session, project_id
):
    """⚠️ 加锁读必须返回**锁定后**的行 —— 不能被 session 里**旧的**副本遮蔽。

    **回归背景**（bug-2265 · TODO-119）：`sign_step` 对版本行是**读-改-写**
    （`signature_summary_json` **整列覆盖**）⇒ ⇒ ⇒ 若加锁读返回 identity map
    里的**旧快照** ⇒ ⇒ ⇒ **后提交者把先签者的签名条目从快照里抹掉**
    ⇒ ⇒ ⇒ ⇒ 而 `audit_logs` / `workflow_progress` 两条都留着
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **签署证据（快照）与审计轨迹永久不一致**。

    ⚠️ 本用例**不需要真并发**：用「同 session 预读 + 另一个事务改库」复现
    **同一形态**的陈旧读（SQLite 无 FOR UPDATE，但陈旧读的成因是 identity map，
    与方言无关）。
    """
    deliverable, version = await _issued(db_session, project_id)
    await db_session.commit()

    # ① 预读 ⇒ 版本行进 identity map（快照 = 还没有任何签名）
    pre = await db_session.get(DeliverableVersion, version.version_id)
    assert pre is not None
    assert not (pre.signature_summary_json or {}).get("signatures")

    # ② 另一个事务把它签了（**不**同步 identity map ⇒ ORM 手里仍是旧快照）
    other_entry = {"step_order": 1, "step_role": "DESIGNER", "decision": "SIGN"}
    await db_session.execute(
        update(DeliverableVersion)
        .where(DeliverableVersion.version_id == version.version_id)
        .values(
            signature_summary_json={
                "matrix_id": version.signature_summary_json["matrix_id"],
                "steps": _STEPS,
                "signatures": [other_entry],
            }
        )
        .execution_options(synchronize_session=False)
    )
    await db_session.commit()

    # ②' 证明 ORM 手里那份**确实**是旧的（identity map 没被同步）
    assert not (pre.signature_summary_json or {}).get("signatures"), (
        "identity map 里的副本被同步了 ⇒ ⇒ ⇒ 本用例测不到陈旧读"
    )

    # ③ 加锁读必须看到**新快照** ⇒ ⇒ ⇒ 先签者的条目**不能**被抹掉
    stmt = deliverable_service.build_version_for_update_stmt(
        version.version_id, deliverable.deliverable_id
    )
    locked = (await db_session.execute(stmt)).scalar_one()
    signatures = (locked.signature_summary_json or {}).get("signatures", [])
    assert [s["step_role"] for s in signatures] == ["DESIGNER"], (
        f"加锁读拿到了**过期**快照（{signatures}）⇒ ⇒ ⇒ "
        f"整列覆盖会把先签者的条目抹掉（bug-2265）"
    )


# ---------------------------------------------------------------------------
# ④ `deliverables` 行的**陈旧读**守卫（TODO-230 · 默认车道就能跑）
# ---------------------------------------------------------------------------


async def test_sign_step_rejects_stale_sign_status(db_session, project_id):
    """⚠️ 闸 `sign_status` 读到的必须是**锁定后**的行 —— 不是 identity map 里的旧副本。

    **回归背景**（TODO-230）：`sign_step` 的闸
    `if deliverable.sign_status != PENDING` 读的是 `get_or_404`（`db.get`）
    放进 identity map 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
    ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁**
    ⇒ ⇒ ⇒ ⇒ 并发下另一个事务把单**退回**成 DRAFT / **推成** APPROVED，
    本请求仍按旧的 PENDING 放行 ⇒ ⇒ ⇒ ⇒ **在已被退回的单上继续签署**。

    ⚠️ 本用例**不需要真并发**：用「同 session 预读 + 另一个事务改库」复现
    **同一形态**的陈旧读（成因是 identity map，与方言无关）
    ⇒ ⇒ ⇒ 「锁住的那行永远赢」这条铁律（C-1）在**默认车道**就能验。
    """
    deliverable, version = await _issued(db_session, project_id)
    await db_session.commit()

    # ① 预读 ⇒ 交付物行进 identity map（副本 = PENDING）
    pre = await db_session.get(Deliverable, deliverable.deliverable_id)
    assert pre is not None
    assert pre.sign_status == DeliverableSignStatus.PENDING

    # ② 另一个事务把它**退回**了（**不**同步 identity map ⇒ ORM 手里仍是旧副本）
    await db_session.execute(
        update(Deliverable)
        .where(Deliverable.deliverable_id == deliverable.deliverable_id)
        .values(sign_status=DeliverableSignStatus.DRAFT)
        .execution_options(synchronize_session=False)
    )
    await db_session.commit()

    # ②' 证明 ORM 手里那份**确实**是旧的（identity map 没被同步）
    assert pre.sign_status == DeliverableSignStatus.PENDING, (
        "identity map 里的副本被同步了 ⇒ ⇒ ⇒ 本用例测不到陈旧读"
    )

    # ③ 闸必须看到**锁定后**的行 ⇒ ⇒ ⇒ 拒签（409）
    with pytest.raises(PcsError) as exc:
        await DeliverableService.sign_step(
            db_session,
            deliverable_id=deliverable.deliverable_id,
            version_id=version.version_id,
            step_index=1,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )
    assert exc.value.code == "SIGN_STEP_NOT_IN_APPROVAL", exc.value.code
    assert exc.value.status == 409, exc.value.status


async def test_sign_step_rejects_foreign_version_without_locking_it(
    db_session, project_id
):
    """⚠️ 归属校验**必须在锁之前** ⇒ ⇒ ⇒ 不属主的版本行**不得被锁**（TODO-233）。

    旧写法「先锁 `version_id` ⇒ 再查 `deliverable_id`」⇒ ⇒ ⇒ 归属检查落在
    **锁窗口内** ⇒ ⇒ ⇒ 与 `stream_batch_service.py:258` 修过的「锁序侧信道」
    **同形**（bug-2148）⇒ ⇒ ⇒ 未授权者能拿别人的 `version_id` 把别人的行锁住。

    ⚠️ 「不锁住」在 PG 车道上是**可证**的（另一个连接持锁时不阻塞 ⇒ 见
    `test_deliverable_sign_step_pg.py`）；本用例钉**行为面**：
    **不属主的版本 ⇒ 404，且不产生任何写入**。
    """
    deliverable, version = await _issued(db_session, project_id)
    other = await _another_issued(db_session, project_id, deliverable.matrix_id)
    await db_session.commit()

    with pytest.raises(PcsError) as exc:
        await DeliverableService.sign_step(
            db_session,
            deliverable_id=deliverable.deliverable_id,
            version_id=other.version_id,
            step_index=1,
            decision="SIGN",
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )
    assert exc.value.code == "SIGN_STEP_NOT_FOUND", exc.value.code
    assert exc.value.status == 404, exc.value.status

    # 别人的版本快照**不能**被写（整列覆盖是最狠的那种）
    other_version = await db_session.get(DeliverableVersion, other.version_id)
    assert not (other_version.signature_summary_json or {}).get("signatures")
