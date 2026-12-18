"""Sprint 2 状态机守卫测试（ALLOWED_TRANSITIONS 矩阵）。"""

from __future__ import annotations

import pytest


def test_state_transition_enum_has_15_entries():
    """⚠️ **15 项**（不是 13）—— 批 2 Task 8（`TODO-301` ①②）加了 2 个事件。

    | # | 事件 | 来源 |
    |---|---|---|
    | 14 | `MARK_CHANGED` | 批 2 Task 8 · **系统联动**置「已变更」（与人工 `APPLY_CHANGE` 分开）|
    | 15 | `RESTORE_FROM_OBSOLETE` | 批 2 Task 8 · 人工恢复（`OBSOLETE → CHECKED`）|

    ⚠️ **枚举的 docstring 仍写「13 项」** ⇒ 那句已过时 ⇒ 本用例把**计数**钉在 15
    ⇒ ⇒ ⇒ 枚举再变 ⇒ ⇒ ⇒ 这条先红 ⇒ ⇒ ⇒ 不会悄悄漂。
    ⚠️ **ADR-0002 / ADR-0024 说「13 项（锁定）」** ⇒ ⇒ ⇒ 加这 2 个事件是**计划外新增**
    ⇒ ⇒ ⇒ 已登记 `TODO-341`（偏离登记 · 待裁）⇒ ⇒ ⇒ **本用例只钉计数，不替人裁**。
    """
    from app.core.enums import StateTransition

    assert len(StateTransition) == 15, sorted(s.value for s in StateTransition)


def test_snapshot_status_enum_has_3_entries():
    from app.core.enums import SnapshotStatus

    assert {s.value for s in SnapshotStatus} == {"ACTIVE", "CONSUMED", "ABANDONED"}


def test_allowed_transitions_complete_15_events():
    """ALLOWED_TRANSITIONS 应覆盖全部 15 个 StateTransition。"""
    from app.core.enums import StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    covered = {t for (_, t) in ALLOWED_TRANSITIONS.keys()}
    assert covered == set(StateTransition)


def test_draft_can_submit_for_check():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.DRAFT,
        StateTransition.SUBMIT_FOR_CHECK,
    ) in ALLOWED_TRANSITIONS
    assert ALLOWED_TRANSITIONS[
        (RecordSignStatus9.DRAFT, StateTransition.SUBMIT_FOR_CHECK)
    ] == RecordSignStatus9.IN_APPROVAL


def test_check_rejected_can_resubmit():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.CHECK_REJECTED,
        StateTransition.SUBMIT_FOR_CHECK,
    ) in ALLOWED_TRANSITIONS


def test_in_approval_pass_check_to_checked():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.IN_APPROVAL,
        StateTransition.PASS_CHECK,
    ) in ALLOWED_TRANSITIONS
    assert (
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.IN_APPROVAL, StateTransition.PASS_CHECK)
        ]
        == RecordSignStatus9.CHANGED
        or
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.IN_APPROVAL, StateTransition.PASS_CHECK)
        ]
        == RecordSignStatus9.CHECKED
    )


def test_changed_can_request_reversal():
    """ADR-0012：撤销仅对 CHANGED 发起；CHECKED 不能再 request_reversal。"""
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.CHANGED,
        StateTransition.REQUEST_REVERSAL,
    ) in ALLOWED_TRANSITIONS
    assert (
        RecordSignStatus9.CHECKED,
        StateTransition.REQUEST_REVERSAL,
    ) not in ALLOWED_TRANSITIONS


def test_checked_can_initiate_change():
    """ADR-0002：CHECKED → CHANGE_PENDING 主动变更路径。"""
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.CHECKED,
        StateTransition.INITIATE_CHANGE,
    ) in ALLOWED_TRANSITIONS


def test_reversal_pending_resolves_back_to_checked_or_changed():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    targets = {
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.REVERSAL_PENDING, StateTransition.APPROVE_REVERSAL)
        ],
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.REVERSAL_PENDING, StateTransition.REJECT_REVERSAL)
        ],
    }
    assert targets == {RecordSignStatus9.CHANGED, RecordSignStatus9.CHECKED}


def test_checked_to_stale_to_change_pending():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        RecordSignStatus9.CHECKED,
        StateTransition.MARK_STALE,
    ) in ALLOWED_TRANSITIONS
    # CONFIRM_CHANGE_PENDING 已合并到 RESOLVE_STALE_CHANGED（同一 STALE→CHANGE_PENDING）
    assert (
        RecordSignStatus9.STALE,
        StateTransition.RESOLVE_STALE_CHANGED,
    ) in ALLOWED_TRANSITIONS
    assert (
        RecordSignStatus9.CHANGE_PENDING,
        StateTransition.APPLY_CHANGE,
    ) in ALLOWED_TRANSITIONS


def test_change_pending_can_abandon_to_checked():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.CHANGE_PENDING, StateTransition.ABANDON_CHANGE)
        ]
        == RecordSignStatus9.CHECKED
    )


def test_stale_resolve_two_paths():
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    assert (
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.STALE, StateTransition.RESOLVE_STALE_NO_CHANGE)
        ]
        == RecordSignStatus9.CHECKED
    )
    assert (
        ALLOWED_TRANSITIONS[
            (RecordSignStatus9.STALE, StateTransition.RESOLVE_STALE_CHANGED)
        ]
        == RecordSignStatus9.CHANGE_PENDING
    )


def test_obsolete_from_any_state():
    """OBSOLETE 是终止态：可从任何 9 态发起。"""
    from app.core.enums import RecordSignStatus9, StateTransition
    from app.services.state_machine import ALLOWED_TRANSITIONS

    for status in RecordSignStatus9:
        if status == RecordSignStatus9.OBSOLETE:
            continue
        assert (
            status,
            StateTransition.OBSOLETE,
        ) in ALLOWED_TRANSITIONS


async def test_invalid_transition_raises(db_session):
    """DRAFT + APPLY_CHANGE 非法，应抛 InvalidTransition。"""
    import uuid

    from app.core.enums import RecordSignStatus9
    from app.models.calc import PipingResult
    from app.services.state_machine import InvalidTransition, StateMachineService

    rec = PipingResult(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-100",
        line_size="2\"",
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-001",
        line_from="V-100",
        line_to="P-101",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC2",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="II",
        sign_status=RecordSignStatus9.DRAFT,
    )
    db_session.add(rec)
    await db_session.flush()
    svc = StateMachineService(db_session)
    from app.core.enums import StateTransition

    with pytest.raises(InvalidTransition):
        await svc.transition(
            record=rec,
            transition=StateTransition.APPLY_CHANGE,
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )


@pytest.mark.asyncio
async def test_invalid_transition_is_counted_for_prometheus(db_session):
    """⚠️ **转移被拒要计数**（P10-C · T1a）⇒ ⇒ ⇒ 告警「签署链卡住」才抓得到。

    ⇒ ⇒ ⇒ 计数器**只有**在真的被拒时才出现序列 ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 第一次转移失败之前，`/metrics` 上**没有**这条序列
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒（不是「0」——「0」会读成「没失败过」）
    """
    import uuid

    from prometheus_client import REGISTRY

    from app.core.enums import RecordSignStatus9, StateTransition
    from app.models.calc import PipingResult
    from app.services.state_machine import InvalidTransition, StateMachineService

    def _value() -> float:
        """⚠️ 用**公开** API（`REGISTRY.get_sample_value`）⇒ ⇒ 不碰 `_value` 私有属性。"""
        return (
            REGISTRY.get_sample_value(
                "pcs_state_machine_transition_failures_total",
                {"transition": StateTransition.APPLY_CHANGE.value},
            )
            or 0.0
        )

    before = _value()

    rec = PipingResult(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-100",
        line_size="2\"",
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-001",
        line_from="V-100",
        line_to="P-101",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC2",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="II",
        sign_status=RecordSignStatus9.DRAFT,
    )
    db_session.add(rec)
    await db_session.flush()
    svc = StateMachineService(db_session)

    with pytest.raises(InvalidTransition):
        await svc.transition(
            record=rec,
            transition=StateTransition.APPLY_CHANGE,
            actor_user_id=uuid.uuid4(),
            actor_role="DESIGNER",
        )

    assert _value() == before + 1, "转移被拒 ⇒ ⇒ ⇒ 计数器没动 ⇒ ⇒ ⇒ 告警抓不到"

@pytest.mark.asyncio
async def test_stale_resolved_audit_contains_three_fields(db_session):
    """R-03 T0 (D8 9A): STALE_RESOLVED 转移写 audit 含
    stale_resolution_path / hash_changed / changed_fields 三字段"""
    import uuid

    from app.core.enums import AuditAction, RecordSignStatus9, StateTransition
    from app.models.calc import PipingResult
    from app.services.state_machine import StateMachineService

    # 准备 STALE 记录（RESOLVE_STALE_NO_CHANGE 前置条件是 STALE）
    rec = PipingResult(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-100",
        line_size="2\"",
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-001",
        line_from="V-100",
        line_to="P-101",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC2",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="II",
        sign_status=RecordSignStatus9.STALE,
    )
    db_session.add(rec)
    await db_session.flush()
    sm = StateMachineService(db_session)
    await sm.transition(
        record=rec,
        transition=StateTransition.RESOLVE_STALE_NO_CHANGE,
        actor_user_id=uuid.uuid4(),
        actor_role="CHECKER",
    )

    # 验证 audit 含三字段
    from sqlalchemy import select

    from app.models.system import AuditLog
    audit = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.resource_id == str(rec.pipe_id),
                AuditLog.action == AuditAction.STALE_RESOLVED_NO_CHANGE.value,
            )
        )
    ).scalar_one()
    detail = audit.detail_json
    assert detail["stale_resolution_path"] == "RESOLVE_NO_CHANGE"
    assert isinstance(detail["hash_changed"], bool)
    assert isinstance(detail["changed_fields"], list)


async def test_stale_resolved_changed_audit_path(db_session):
    """Final-review I2 fix: RESOLVE_STALE_CHANGED 路径 discrimination。

    当前 state_machine 在 RESOLVE_STALE_CHANGED 转移时不自动 mutate
    record.record_hash（snapshot 只创建不 restore），所以 hash_changed=False；
    ``hash_changed=True`` 待 calc_lineage finalization 集成后验证
    （per S1-2 Q2 ruling: EquipmentList 未登记 RECORD_TYPE_REGISTRY）。
    本测试断言：audit action 是 STALE_RESOLVED_CHANGED（不同 action）+ stale_resolution_path
    是 RESOLVE_CHANGED（不同 path），证明两条路径 discrimination 工作。
    """
    import uuid

    from app.core.enums import AuditAction, RecordSignStatus9, StateTransition
    from app.models.calc import PipingResult
    from app.services.state_machine import StateMachineService

    rec = PipingResult(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-200",
        line_size="2\"",
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-002",
        line_from="V-200",
        line_to="P-201",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC2",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="II",
        sign_status=RecordSignStatus9.STALE,
    )
    db_session.add(rec)
    await db_session.flush()
    sm = StateMachineService(db_session)
    await sm.transition(
        record=rec,
        transition=StateTransition.RESOLVE_STALE_CHANGED,
        actor_user_id=uuid.uuid4(),
        actor_role="CHECKER",
    )

    from sqlalchemy import select

    from app.models.system import AuditLog

    audit = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.resource_id == str(rec.pipe_id),
                AuditLog.action == AuditAction.STALE_RESOLVED_CHANGED.value,
            )
        )
    ).scalar_one()
    detail = audit.detail_json
    assert detail["stale_resolution_path"] == "RESOLVE_CHANGED"
    assert isinstance(detail["hash_changed"], bool)
    assert isinstance(detail["changed_fields"], list)


async def test_stale_resolved_changed_fields_list_format(db_session):
    """Final-review M2 fix: changed_fields list 格式保留顺序（不 silent [] swallow）。

    CIA 引擎 future 写入可能用 list 格式（per SPEC §4.7 三元决策）；
    state_machine 需保留 list 元素顺序，list 误吞 [] 是 silent data loss。
    """
    import uuid

    from app.core.enums import AuditAction, RecordSignStatus9, StateTransition
    from app.models.calc import PipingResult
    from app.services.state_machine import StateMachineService

    rec = PipingResult(
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        seq_no=1,
        line_no="P-300",
        line_size="2\"",
        material_class="A1",
        fluid_code="W",
        fluid_name="Water",
        fluid_phase="L",
        fluid_category="NORMAL",
        source_pid="P&ID-003",
        line_from="V-300",
        line_to="P-301",
        norm_oper_press=1.0,
        max_oper_press=1.5,
        norm_oper_temp=40.0,
        max_oper_temp=80.0,
        design_press=2.0,
        design_temp=100.0,
        piping_category="GC2",
        pressure_test_medium="WATER",
        pressure_test_press=3.0,
        check_class="II",
        sign_status=RecordSignStatus9.STALE,
        # M2 fix: list 格式（per CIA 引擎 future spec）
        changed_fields=["line_size", "fluid_phase", "design_press"],
    )
    db_session.add(rec)
    await db_session.flush()
    sm = StateMachineService(db_session)
    await sm.transition(
        record=rec,
        transition=StateTransition.RESOLVE_STALE_NO_CHANGE,
        actor_user_id=uuid.uuid4(),
        actor_role="CHECKER",
    )

    from sqlalchemy import select

    from app.models.system import AuditLog

    audit = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.resource_id == str(rec.pipe_id),
                AuditLog.action == AuditAction.STALE_RESOLVED_NO_CHANGE.value,
            )
        )
    ).scalar_one()
    detail = audit.detail_json
    # M2 fix: list 保留顺序，不应被 silent [] 吞
    assert detail["changed_fields"] == ["line_size", "fluid_phase", "design_press"]
