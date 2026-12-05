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
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import update
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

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
        description="签发版本",
        record_snapshot_json={"record_count": 0},
        signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": _STEPS},
        created_by=uuid.uuid4(),
    )
    db.add(version)
    await db.flush()
    return deliverable, version


# ---------------------------------------------------------------------------
# ① 方言级 + ② populate_existing（打**生产 builder**）
# ---------------------------------------------------------------------------


async def test_lock_stmt_emits_for_update_on_postgres_dialect() -> None:
    """方言级：PG 方言下真的带 `FOR UPDATE`（钉**机制**）。"""
    stmt = deliverable_service.build_version_for_update_stmt(uuid.uuid4())
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql, sql


async def test_lock_stmt_sets_populate_existing() -> None:
    """⚠️ **单独**断言 `populate_existing` —— 它是 C-1 的修复点。

    删掉它 ⇒ SQLite 上行为看着正常（方言省略 `FOR UPDATE`）⇒ 测试仍然绿
    ⇒ ⇒ ⇒ 必须单独钉。
    """
    stmt = deliverable_service.build_version_for_update_stmt(uuid.uuid4())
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
    seen: list[uuid.UUID] = []
    original = deliverable_service.build_version_for_update_stmt

    def spy(version_id):
        seen.append(version_id)
        return original(version_id)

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

    assert seen == [version.version_id], (
        f"sign_step 没走加锁 builder（实际 {seen}）⇒ ⇒ ⇒ 行锁那条路径失效了"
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
    stmt = deliverable_service.build_version_for_update_stmt(version.version_id)
    locked = (await db_session.execute(stmt)).scalar_one()
    signatures = (locked.signature_summary_json or {}).get("signatures", [])
    assert [s["step_role"] for s in signatures] == ["DESIGNER"], (
        f"加锁读拿到了**过期**快照（{signatures}）⇒ ⇒ ⇒ "
        f"整列覆盖会把先签者的条目抹掉（bug-2265）"
    )
