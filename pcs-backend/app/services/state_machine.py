"""状态机（Sprint 2 核心）。

ALLOWED_TRANSITIONS：13 事件 × RecordSignStatus9 9 态 → to_status。
所有转移走 StateMachineService.transition：守卫 → 写 audit → 必要时快照。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    AuditAction,
    RecordSignStatus9,
    SnapshotStatus,
    StateTransition,
)
from app.core.metrics import STATE_MACHINE_TRANSITION_FAILURES
from app.services.record_snapshot_codec import (
    apply_snapshot_data,
    capture_record_data,
    record_pk,
)

if TYPE_CHECKING:
    from app.models.deliverable import RecordChangeSnapshot
    from app.models.mixins import RecordMixin


def _record_pk(record: RecordMixin) -> uuid.UUID:
    """Extract PK UUID via mapper inspection (RecordMixin 不自带 __tablename__)。"""
    return record_pk(record)


def _record_table_name(record: RecordMixin) -> str:
    """Extract __tablename__ via mapper inspection。"""
    mapper = inspect(record.__class__)
    if mapper is None or mapper.local_table is None:
        raise TypeError(f"cannot resolve table for {record.__class__.__name__}")
    return mapper.local_table.name


async def _refresh_cia_baseline_for_transition(
    session: AsyncSession,
    *,
    record: RecordMixin,
    transition: StateTransition,
    actor_user_id: uuid.UUID,
) -> None:
    """批 R1 · #3：审批/工作流流转后为 CIA 跟踪记录写刷新后的基线行。

    只对 CIA 扫描集内类型、且非 STALE/作废类转移生效。`content_hash`
    排除审批/签名列 ⇒ 审批流转本身不会触发假 STALE。
    """
    if transition not in _CIA_BASELINE_REFRESH_TRANSITIONS:
        return
    from app.services.calc_lineage import compute_content_hash
    from app.services.cia_engine import CIA_TRACKED_TYPES
    from app.services.lineage import LineageTracker, _compute_hash

    if record.__class__.__name__ not in CIA_TRACKED_TYPES:
        return
    await session.flush()
    await LineageTracker(session).track(
        record=record,
        source="USER",
        change_summary=f"workflow transition baseline refresh ({transition.value})",
        change_diff={
            "hash": _compute_hash(record),
            "record_hash": getattr(record, "record_hash", None),
            "content_hash": compute_content_hash(record),
        },
        actor_user_id=actor_user_id,
    )


ALLOWED_TRANSITIONS: dict[
    tuple[RecordSignStatus9, StateTransition], RecordSignStatus9
] = {
    (RecordSignStatus9.DRAFT, StateTransition.SUBMIT_FOR_CHECK):
        RecordSignStatus9.IN_APPROVAL,
    (RecordSignStatus9.CHECK_REJECTED, StateTransition.SUBMIT_FOR_CHECK):
        RecordSignStatus9.IN_APPROVAL,
    (RecordSignStatus9.IN_APPROVAL, StateTransition.PASS_CHECK):
        RecordSignStatus9.CHECKED,
    (RecordSignStatus9.IN_APPROVAL, StateTransition.REJECT_CHECK):
        RecordSignStatus9.CHECK_REJECTED,
    # ADR-0002：CHECKED → CHANGE_PENDING 主动变更路径（不经 STALE 中转）
    (RecordSignStatus9.CHECKED, StateTransition.INITIATE_CHANGE):
        RecordSignStatus9.CHANGE_PENDING,
    # ADR-0012：撤销仅对 CHANGED 状态发起
    (RecordSignStatus9.CHANGED, StateTransition.REQUEST_REVERSAL):
        RecordSignStatus9.REVERSAL_PENDING,
    # 批准撤销 = 恢复快照 → CHECKED；拒绝撤销 = 维持 CHANGED
    (RecordSignStatus9.REVERSAL_PENDING, StateTransition.APPROVE_REVERSAL):
        RecordSignStatus9.CHECKED,
    (RecordSignStatus9.REVERSAL_PENDING, StateTransition.REJECT_REVERSAL):
        RecordSignStatus9.CHANGED,
    (RecordSignStatus9.CHECKED, StateTransition.MARK_STALE):
        RecordSignStatus9.STALE,
    # 批 2 Task 8 · TODO-301 ①②（裁决 A3-①）：**系统联动**置「已变更」
    #
    # ⚠️ **直连**（CHECKED → CHANGED，**不经** CHANGE_PENDING）⇒ ⇒ ⇒ 裁决
    # 明写「来源 `CHANGED` ⇒ 设备置 `CHANGED`」⇒ ⇒ ⇒ 若只能走
    # INITIATE_CHANGE → APPLY_CHANGE ⇒ ⇒ ⇒ 设备会先落 `CHANGE_PENDING`
    # ⇒ ⇒ ⇒ 而 `APPLY_CHANGE` 的业务前置是「记录**必须真的改过**」
    # （TODO-077）⇒ ⇒ ⇒ 联动场景里**必然被拒**（设备数据本身没被改）
    # ⇒ ⇒ ⇒ 所以要有**独立的** `MARK_CHANGED`。
    (RecordSignStatus9.CHECKED, StateTransition.MARK_CHANGED):
        RecordSignStatus9.CHANGED,
    # 批 6 · TODO-341：撤销计划外的 `CHANGE_PENDING → CHANGED` 系统联动边
    # （来源 `CHANGE_PENDING` ⇒ 设备不动）。
    #
    # 批 6 · TODO-340：同状态联动矩阵补齐直连边（系统联动专用 `MARK_CHANGED`）。
    (RecordSignStatus9.STALE, StateTransition.MARK_CHANGED):
        RecordSignStatus9.CHANGED,
    (RecordSignStatus9.CHANGE_PENDING, StateTransition.MARK_STALE):
        RecordSignStatus9.STALE,
    (RecordSignStatus9.CHANGED, StateTransition.MARK_STALE):
        RecordSignStatus9.STALE,
    (RecordSignStatus9.CHANGE_PENDING, StateTransition.APPLY_CHANGE):
        RecordSignStatus9.CHANGED,
    (RecordSignStatus9.CHANGE_PENDING, StateTransition.ABANDON_CHANGE):
        RecordSignStatus9.CHECKED,
    (RecordSignStatus9.STALE, StateTransition.RESOLVE_STALE_NO_CHANGE):
        RecordSignStatus9.CHECKED,
    (RecordSignStatus9.STALE, StateTransition.RESOLVE_STALE_CHANGED):
        RecordSignStatus9.CHANGE_PENDING,
    # OBSOLETE：任意态
    (RecordSignStatus9.DRAFT, StateTransition.OBSOLETE): RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.IN_APPROVAL, StateTransition.OBSOLETE):
        RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.CHECKED, StateTransition.OBSOLETE): RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.CHECK_REJECTED, StateTransition.OBSOLETE):
        RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.STALE, StateTransition.OBSOLETE): RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.CHANGE_PENDING, StateTransition.OBSOLETE):
        RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.CHANGED, StateTransition.OBSOLETE): RecordSignStatus9.OBSOLETE,
    (RecordSignStatus9.REVERSAL_PENDING, StateTransition.OBSOLETE):
        RecordSignStatus9.OBSOLETE,
    # 批 2 Task 8 · TODO-301 ②（裁决 A3-①）：**人工恢复**已作废的记录
    #
    # ⚠️ `OBSOLETE` 此前是**没有出边**的终态 ⇒ ⇒ ⇒ 裁决 A3-① 要求「来源作废
    # ⇒ 联动置位」**必须**配一条人工恢复路径 ⇒ ⇒ ⇒ 否则用户撤不回来。
    (RecordSignStatus9.OBSOLETE, StateTransition.RESTORE_FROM_OBSOLETE):
        RecordSignStatus9.CHECKED,
}


#: 「**状态联动** ⇒ 同状态」用的转移表（批 2 Task 8 · `TODO-301` ①②）。
#:
#: 键 = (记录当前态, 联动目标态) ⇒ 值 = 走哪条 FSM 转移。
#:
#: ## ⚠️ 为什么**不**从 `ALLOWED_TRANSITIONS` 里反查
#:
#: 反查会有**歧义**（`CHANGE_PENDING → CHANGED` 既有 `APPLY_CHANGE` 也有
#: `MARK_CHANGED`）⇒ ⇒ ⇒ 显式表 = **联动口径的真相源**（哪一跳是联动的语义）。
#:
#: ## ⚠️ 为什么**不用** `APPLY_CHANGE`
#:
#: `APPLY_CHANGE` 的业务前置是「记录**必须真的改过**」（TODO-077 ⇒
#: `NoModification`）⇒ ⇒ ⇒ 而联动场景里「改过」的是**来源**（被联动的
#: 记录本身一个字节都没被改）⇒ ⇒ ⇒ 走 `APPLY_CHANGE` 必被前置拒
#: ⇒ ⇒ ⇒ 联动专用 `MARK_CHANGED`（**系统**置位 ≠ **人工**关变更）。
LINK_TRANSITIONS: dict[
    tuple[RecordSignStatus9, RecordSignStatus9], StateTransition
] = {
    (RecordSignStatus9.CHECKED, RecordSignStatus9.STALE):
        StateTransition.MARK_STALE,
    (RecordSignStatus9.CHECKED, RecordSignStatus9.CHANGED):
        StateTransition.MARK_CHANGED,
    (RecordSignStatus9.CHECKED, RecordSignStatus9.OBSOLETE):
        StateTransition.OBSOLETE,
    # TODO-340：完整同状态矩阵（设备态 × 来源态）
    (RecordSignStatus9.STALE, RecordSignStatus9.CHANGED):
        StateTransition.MARK_CHANGED,
    (RecordSignStatus9.STALE, RecordSignStatus9.OBSOLETE):
        StateTransition.OBSOLETE,
    (RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.STALE):
        StateTransition.MARK_STALE,
    (RecordSignStatus9.CHANGE_PENDING, RecordSignStatus9.OBSOLETE):
        StateTransition.OBSOLETE,
    (RecordSignStatus9.CHANGED, RecordSignStatus9.STALE):
        StateTransition.MARK_STALE,
    (RecordSignStatus9.CHANGED, RecordSignStatus9.OBSOLETE):
        StateTransition.OBSOLETE,
    # TODO-341：来源 `CHANGE_PENDING` ⇒ 设备不动；不再有
    # `CHECKED/CHANGE_PENDING/STALE → CHANGE_PENDING` 的联动边。
    # 批 2 Task 9 · `TODO-301` ③（裁决 A3-①「自动恢复」）：来源「**重算哈希
    # 不变**」⇒ 自动回 `CHECKED` ⇒ 设备（`STALE`）跟着回 `CHECKED`
    # ⇒ ⇒ ⇒ **不**走人工复核 ⇒ ⇒ ⇒ 只在**哈希不变**时才会走这条边。
    (RecordSignStatus9.STALE, RecordSignStatus9.CHECKED):
        StateTransition.RESOLVE_STALE_NO_CHANGE,
}


# 角色权限：transition → 允许的角色集合
TRANSITION_ROLES: dict[StateTransition, set[str]] = {
    # ⚠️ **PROCESS_CONTROLLER 可送审**：PMS / BEDD 的写入角色包含工艺负责人
    #    （公用工程 / 排放限值等数据源由工艺填写）；所有保存均走「新版本待审批」
    #    ⇒ 不能写入却送不了审（否则工艺角色保存必 403）。
    StateTransition.SUBMIT_FOR_CHECK: {
        "DESIGNER",
        "PROCESS_CONTROLLER",
        "CHECKER",
        "APPROVER",
        "SYSTEM_ADMIN",
    },
    # ⚠️ **REVIEWER 也要能批**（P9B-2 · T2 · R-17）：批准链的定义源改成
    #    项目绑定的 `module='RECORD'` 签署矩阵，而**内置记录级矩阵的第 2 步
    #    就是 REVIEWER**（CHECKER→REVIEWER→APPROVER）⇒ 不把它放进这两个
    #    转移的角色集，链条在第 2 步**谁也批不了**（403 `HTTP_403`）。
    #    ⇒ 与交付物签署路径对齐（`sign_step` 直接按矩阵的 `sign_role` 判）。
    #    ⚠️ **粗闸不是最终判据**：端点仍要求 `actor.role == record.approval_role`
    #    （= 矩阵这一步该谁签）⇒ 放进来不等于「谁都能批这一步」。
    StateTransition.PASS_CHECK: {"CHECKER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN"},
    StateTransition.REJECT_CHECK: {"CHECKER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN"},
    StateTransition.REQUEST_REVERSAL: {"DESIGNER", "CHECKER", "APPROVER", "SYSTEM_ADMIN"},
    StateTransition.APPROVE_REVERSAL: {"APPROVER", "SYSTEM_ADMIN"},
    StateTransition.REJECT_REVERSAL: {"APPROVER", "SYSTEM_ADMIN"},
    StateTransition.MARK_STALE: {"DESIGNER", "CHECKER", "SYSTEM_ADMIN"},
    StateTransition.INITIATE_CHANGE: {"DESIGNER", "SYSTEM_ADMIN"},  # ADR-0002 主动变更
    StateTransition.APPLY_CHANGE: {"DESIGNER", "CHECKER", "SYSTEM_ADMIN"},
    StateTransition.ABANDON_CHANGE: {"DESIGNER", "SYSTEM_ADMIN"},
    StateTransition.RESOLVE_STALE_NO_CHANGE: {"CHECKER", "SYSTEM_ADMIN"},
    StateTransition.RESOLVE_STALE_CHANGED: {"CHECKER", "DESIGNER", "SYSTEM_ADMIN"},
    # 默认两级校审（CHECKER → REVIEWER）的最终环节由 REVIEWER 批准；
    # 非 DRAFT 物流作废需经校审 ⇒ 最终通过 OBSOLETE 时也需允许 REVIEWER。
    StateTransition.OBSOLETE: {
        "DESIGNER",
        "CHECKER",
        "REVIEWER",
        "APPROVER",
        "SYSTEM_ADMIN",
    },
    # 批 2 Task 8 · TODO-301 ①②：`MARK_CHANGED` = **系统联动**置位 ⇒ ⇒ ⇒
    # 角色集与「人工发起变更」的 `INITIATE_CHANGE` 一致（DESIGNER / SYSTEM_ADMIN）
    # ⇒ ⇒ ⇒ 联动时以 `SYSTEM_ADMIN` 身份发（系统动作）。
    StateTransition.MARK_CHANGED: {"DESIGNER", "SYSTEM_ADMIN"},
    # 批 2 Task 8 · TODO-301 ②：人工恢复 ⇒ ⇒ ⇒ 校核人也能撤（他签的）
    StateTransition.RESTORE_FROM_OBSOLETE: {"DESIGNER", "CHECKER", "SYSTEM_ADMIN"},
}


# 转移后写 audit 动作：transition → AuditAction
TRANSITION_AUDIT_ACTION: dict[StateTransition, AuditAction] = {
    StateTransition.SUBMIT_FOR_CHECK: AuditAction.RECORD_TRANSITION,
    StateTransition.PASS_CHECK: AuditAction.APPROVAL_STEP_PASSED,
    StateTransition.REJECT_CHECK: AuditAction.APPROVAL_STEP_REJECTED,
    StateTransition.REQUEST_REVERSAL: AuditAction.CHANGE_REVERSAL_REQUESTED,
    StateTransition.APPROVE_REVERSAL: AuditAction.CHANGE_REVERSAL_APPROVED,
    StateTransition.REJECT_REVERSAL: AuditAction.CHANGE_REVERSAL_REJECTED,
    StateTransition.MARK_STALE: AuditAction.RECORD_TRANSITION,
    StateTransition.INITIATE_CHANGE: AuditAction.CHANGE_INITIATED,
    StateTransition.APPLY_CHANGE: AuditAction.CHANGE_RESOLVED,
    StateTransition.ABANDON_CHANGE: AuditAction.CHANGE_ABANDONED,
    StateTransition.RESOLVE_STALE_NO_CHANGE: AuditAction.STALE_RESOLVED_NO_CHANGE,
    StateTransition.RESOLVE_STALE_CHANGED: AuditAction.STALE_RESOLVED_CHANGED,
    StateTransition.OBSOLETE: AuditAction.RECORD_OBSOLETED,
    # 批 2 Task 8 · TODO-301 ①②：系统联动置「已变更」⇒ ⇒ ⇒ 与普通状态迁移
    # 同一条审计动作（`MARK_STALE` 也是这么做的）⇒ ⇒ ⇒ 可查性一致。
    StateTransition.MARK_CHANGED: AuditAction.RECORD_TRANSITION,
    # 批 2 Task 8 · TODO-301 ②：人工恢复 ⇒ ⇒ ⇒ **独立**动作（能单独查
    # 「谁把作废的设备撤回来了」）⇒ ⇒ ⇒ 别混进 `RECORD_TRANSITION`。
    StateTransition.RESTORE_FROM_OBSOLETE: AuditAction.EQUIP_LIST_RESTORED,
}


# 转移触发创建 record_change_snapshots 的事件
# ADR-0024：仅"数据即将被改"的转移写快照；MARK_STALE 不写（CHECKED→STALE 数据未变）。
# APPLY_CHANGE 是保留已有快照（不是新建，是快照仍为 ACTIVE）；
# ABANDON_CHANGE / APPROVE_REVERSAL 是消费快照（恢复数据 + 标记 CONSUMED）。
SNAPSHOT_TRIGGERS: set[StateTransition] = {
    StateTransition.INITIATE_CHANGE,  # CHECKED → CHANGE_PENDING 主动变更
    StateTransition.RESOLVE_STALE_CHANGED,  # STALE → CHANGE_PENDING 上游变更确认
}

# 转移触发"恢复最新 ACTIVE 快照 + 标记 CONSUMED"的事件
SNAPSHOT_RESTORERS: set[StateTransition] = {
    StateTransition.ABANDON_CHANGE,  # 撤销变更 → 恢复 → CHECKED
    StateTransition.APPROVE_REVERSAL,  # 批准撤销 → 恢复 → CHECKED
}

# 批 R1 · #3：审批/工作流流转后刷新 CIA 基线（排除 STALE 相关与作废转移
# —— 那些由 CIA/人工恢复自己写基线或不在扫描集）。
_CIA_BASELINE_REFRESH_TRANSITIONS: set[StateTransition] = set(
    StateTransition
) - {
    StateTransition.MARK_STALE,
    StateTransition.RESOLVE_STALE_NO_CHANGE,
    StateTransition.RESOLVE_STALE_CHANGED,
    StateTransition.OBSOLETE,
    StateTransition.RESTORE_FROM_OBSOLETE,
}


class InvalidTransition(Exception):
    """状态机非法转移。"""

    def __init__(self, from_status: str, transition: str) -> None:
        """构造 InvalidTransition（携带 from_status/transition 用于错误信封 detail）。"""
        super().__init__(f"Invalid transition {transition} from {from_status}")
        self.from_status = from_status
        self.transition = transition


class RoleForbidden(Exception):
    """角色无权执行该转移。"""


class NoModification(Exception):
    """APPLY_CHANGE：记录**没有真的改过**（TODO-077）。

    「提交变更完成」= 这次变更**做完了** ⇒ 必须真的改过（ADR-0002 的
    CHANGE_PENDING = 「获准修改、正在改+重校核」）。

    ⚠️ 判据 = **记录当前哈希** vs **最新 ACTIVE 的 BEFORE_CHANGE 快照哈希**
    （快照哈希 = 发起变更那一刻的哈希）⇒ 两者相同 = 没改过。
    """

    def __init__(self, record_hash: str, baseline_hash: str) -> None:
        super().__init__(
            f"记录没有发生任何修改（哈希仍是 {baseline_hash!r}）"
        )
        self.record_hash = record_hash
        self.baseline_hash = baseline_hash


class StateMachineService:
    """通用状态机服务（9 态 record + 5 态 config asset 共用）。

    业务：基于 transfer 表（transition_name + from_status + to_status + 角色权限）
    驱动状态流转；转移前校验 (a) 当前状态可发起 (b) 角色有权 (c) 必填 reason；
    成功后写 audit + 调用方 flush；覆盖 records / config_assets / deliverables 三类
    资源（资源类型通过 resource_type 参数传入）。
    """

    def __init__(self, session: AsyncSession):
        """构造 StateMachineService（注入 session）。"""
        self.session = session

    async def _write_audit(
        self,
        *,
        action: AuditAction,
        resource_type: str,
        resource_id: uuid.UUID,
        user_id: uuid.UUID | None,
        detail: dict | None,
        extra: dict | None = None,
    ) -> None:
        """状态机迁移审计写入（AuditLog 行 + 字段快照）。

        业务：审计记录 state 变更（from_status/to_status）+ 操作者；
        detail dict 携带 before/after 字段快照（供 P5+ 合规审计追溯）；
        extra dict（R-03 T0 / D8 9A 补）合并至 detail（如 stale_resolution_path /
        hash_changed / changed_fields）— P7-OPEN-007 三元决策用。
        """
        from app.services.audit_service import AuditService

        merged_detail = dict(detail or {})
        if extra:
            merged_detail.update(extra)
        await AuditService(self.session).write(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            detail=merged_detail,
        )

    async def _create_snapshot_if_needed(
        self,
        *,
        transition: StateTransition,
        record: RecordMixin,
        actor_user_id: uuid.UUID | None,
    ) -> RecordChangeSnapshot | None:
        """快照触发转移（INITIATE_CHANGE/RESOLVE_STALE_CHANGED）创建 BEFORE_CHANGE 快照。

        返回创建的快照（audit 回链 snapshot_id 用）；非触发转移返回 None。
        """
        if transition not in SNAPSHOT_TRIGGERS:
            return None

        from app.models.deliverable import RecordChangeSnapshot

        # ADR-0024：MARK_STALE 已从 SNAPSHOT_TRIGGERS 移除；进入此函数的转移仅
        # INITIATE_CHANGE / RESOLVE_STALE_CHANGED，统一 BEFORE_CHANGE。
        # snapshot_id 显式生成：快照在 flush 后 add，python-side default
        # 不再补值，audit 回链需要立即可用的 UUID
        snapshot = RecordChangeSnapshot(
            snapshot_id=uuid.uuid4(),
            record_type=record.__class__.__name__,
            record_id=_record_pk(record),
            record_hash=record.record_hash or "",
            # ⚠️ TODO-087：快照必须**装着数据** ⇒ 否则「撤销 / 放弃」时
            #    没有任何东西可恢复 ⇒ 撤销**不撤销任何东西**。
            data_snapshot_json=capture_record_data(record),
            snapshot_reason="BEFORE_CHANGE",
            snapshot_source="MANUAL_CHANGE",
            snapshot_status=SnapshotStatus.ACTIVE.value,
            created_by=actor_user_id,
        )
        self.session.add(snapshot)
        return snapshot

    async def _assert_change_modified(self, record: RecordMixin) -> None:
        """APPLY_CHANGE 前置：记录**必须真的改过**（TODO-077）。

        ## 判据

        记录当前 `record_hash` vs **最新 ACTIVE 的 BEFORE_CHANGE 快照**的哈希
        （快照哈希 = 发起变更那一刻的哈希）⇒ 相同 = **没改过** ⇒ 抛
        `NoModification`。

        ## 为什么不在端点层判

        这是**转移本身的业务前置**（「提交变更完成」⇒ 有变更完成了）⇒ 与
        角色校验、状态校验同层 ⇒ 放状态机里，任何调用方都躲不掉。

        ## 两种「无从判断」⇒ 不拦

        - 记录**没有** `record_hash` 列（少数表）⇒ 无从判断；
        - **没有** ACTIVE 快照（不是走 INITIATE_CHANGE 进 CHANGE_PENDING 的）
          ⇒ 没有基线可比。
        ⇒ 这两种情况**放行**（不因缺元数据把正常操作挡掉）。
        """
        current = getattr(record, "record_hash", None)
        # ⚠️ **空哈希 = 没有哈希追踪**（物流 streams 的 `record_hash` 恒为
        # "" ⇒ 没有可比的东西）⇒ 无从判断 ⇒ 不拦。
        if not current:
            return
        baseline = await self._latest_active_snapshot_hash(record)
        if baseline is None:
            return
        if (current or "") == (baseline or ""):
            raise NoModification(current or "", baseline or "")

    async def _latest_active_snapshot_hash(
        self, record: RecordMixin
    ) -> str | None:
        """最新 ACTIVE 的 BEFORE_CHANGE 快照哈希（没有 ⇒ None）。"""
        from sqlalchemy import select

        from app.models.deliverable import RecordChangeSnapshot

        pk = _record_pk(record)
        snap = (
            await self.session.execute(
                select(RecordChangeSnapshot)
                .where(
                    RecordChangeSnapshot.record_type == record.__class__.__name__,
                    RecordChangeSnapshot.record_id == pk,
                    RecordChangeSnapshot.snapshot_status == SnapshotStatus.ACTIVE.value,
                )
                .order_by(RecordChangeSnapshot.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        return snap.record_hash if snap is not None else None

    async def _restore_snapshot_if_needed(
        self,
        *,
        transition: StateTransition,
        record: RecordMixin,
    ) -> RecordChangeSnapshot | None:
        """ABANDON_CHANGE / APPROVE_REVERSAL：恢复最新 ACTIVE 快照 + 标记 CONSUMED。

        返回恢复的快照（audit 回链 snapshot_id 用）；无快照/非恢复转移返回 None。
        """
        if transition not in SNAPSHOT_RESTORERS:
            return None

        from sqlalchemy import select

        from app.models.deliverable import RecordChangeSnapshot

        pk = _record_pk(record)
        snap = (
            await self.session.execute(
                select(RecordChangeSnapshot)
                .where(
                    RecordChangeSnapshot.record_type == record.__class__.__name__,
                    RecordChangeSnapshot.record_id == pk,
                    RecordChangeSnapshot.snapshot_status == SnapshotStatus.ACTIVE.value,
                )
                .order_by(RecordChangeSnapshot.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if snap is None:
            return None
        # ⚠️ TODO-087：还原**真类型**（UUID / 枚举 / datetime …）⇒ 快照里
        #    装的是打标签的 JSON ⇒ 直接 setattr 会把枚举变成裸字符串。
        apply_snapshot_data(record, snap.data_snapshot_json or {})
        snap.snapshot_status = SnapshotStatus.CONSUMED.value
        return snap

    async def transition(
        self,
        *,
        record: RecordMixin,
        transition: StateTransition,
        actor_user_id: uuid.UUID,
        actor_role: str,
        reason: str | None = None,
        audit_extra: dict | None = None,
    ) -> RecordMixin:
        """9 态机状态流转（DRAFT/PENDING/CHECKED/... → 下一态 + Audit + Snapshot）。

        步骤：
        1. ACL 校验：actor_role 必须在 TRANSITION_ROLES[transition] 白名单内
           （DESIGNER/REVIEWER/APPROVER/SYSTEM_ADMIN 按 transition 区分）
        2. 转换校验：(from_status, transition) 必须 ∈ ALLOWED_TRANSITIONS 字典
           （非法转移 → InvalidTransition）
        3. 更新 record.sign_status = to_status + 业务字段（各 transition 派生）：
           - PASS_CHECK：清 approval_step
           - MARK_STALE / INITIATE_CHANGE：写 change_pending_since
           - APPLY_CHANGE：**不写** change_resolved_* （那是「关闭人」⇒ 由
             变更单 APPROVED 的关记录那步写，TODO-075）
           - ABANDON_CHANGE：写 change_abandoned_at + reason
           - REQUEST_REVERSAL：写 reversal_requested_at/by + reason
           - APPROVE_REVERSAL：写 reversal_approved_at/by
           - OBSOLETE：写 obsoleted_at/by + reason
        4. _create_snapshot_if_needed（PUBLISH/OBSOLETE 等关键节点快照持久化）
           + _restore_snapshot_if_needed（REQUEST_REVERSAL/APPROVE_REVERSAL 等回滚节点）
        5. 写 Audit（TRANSITION_AUDIT_ACTION[transition]）含 from→to + transition +
           reason + role + snapshot_id + snapshot_action（CREATED/RESTORED/None）

        `audit_extra` = **调用方额外要进审计行的字段**（批 2 Task 8 · `TODO-301` ②
        ⇒ ⇒ ⇒ 人工恢复端点要把 `equipment_status` 记进去）⇒ ⇒ ⇒ 缺省 None
        ⇒ ⇒ ⇒ **既有调用点零影响**。

        与 ConfigStateMachine.transition 区别：本方法走 9 态 sign_status 状态机
        （Draft → Pending → Checked → Approved → Formal → ...）；
        ConfigStateMachine 走 5 态（DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE）。
        """
        from_status = RecordSignStatus9(record.sign_status)
        if actor_role not in TRANSITION_ROLES[transition]:
            raise RoleForbidden(
                f"role={actor_role} cannot perform {transition.value}"
            )
        key = (from_status, transition)
        if key not in ALLOWED_TRANSITIONS:
            # ⚠️ **状态机转移被拒** ⇒ ⇒ ⇒ 计数（Prometheus · P10-C · T1a）
            # ⇒ ⇒ ⇒ 只数 `InvalidTransition`（**状态机自己**不承认这次转移）
            # ⇒ ⇒ ⇒ ⇒ 不数 `RoleForbidden`（那是**权限**问题 ⇒ ⇒ ⇒ 不是签署链卡住）
            STATE_MACHINE_TRANSITION_FAILURES.labels(transition=transition.value).inc()
            raise InvalidTransition(from_status.value, transition.value)
        to_status = ALLOWED_TRANSITIONS[key]

        # ⚠️ **APPLY_CHANGE 的业务前置**：必须真的改过（TODO-077）。
        #    放在**迁移之前** ⇒ 被拒时一行都没写。
        if transition == StateTransition.APPLY_CHANGE:
            await self._assert_change_modified(record)

        # R-03 T0 / D8 9A：STALE_RESOLVED 转移前捕获 record_hash 以计算 hash_changed
        old_hash = getattr(record, "record_hash", None)
        record.sign_status = to_status
        if transition == StateTransition.PASS_CHECK:
            record.approval_step = None
        if transition == StateTransition.MARK_STALE:
            record.change_pending_since = datetime.now(UTC)
        if transition == StateTransition.INITIATE_CHANGE:
            record.change_pending_since = datetime.now(UTC)
        # ⚠️ TODO-075：**APPLY_CHANGE 不写** `change_resolved_at` /
        #    `change_resolved_by` —— 这两个字段记的是「**谁关闭了这次变更**」
        #    （ADR-0002：「可追溯的关闭凭证（谁、为什么、凭什么关闭）」）⇒
        #    写它们的是**关记录那步**（变更单 APPROVED ⇒ `close_on_approved`），
        #    不是「校核完成」那步。
        #    此前 APPLY_CHANGE 也写 ⇒ 变更单**还没批准**就已经有「关闭人」
        #    （= 校核人）⇒ 任何读 `change_resolved_by` 的地方在批准前会拿到
        #    一个**语义错位**的值（最终值会被覆盖，但对账中间态是错的）。
        if transition == StateTransition.ABANDON_CHANGE:
            record.change_abandoned_at = datetime.now(UTC)
            record.change_abandoned_reason = reason or ""
        if transition == StateTransition.REQUEST_REVERSAL:
            record.reversal_requested_at = datetime.now(UTC)
            record.reversal_requested_by = actor_user_id
            record.reversal_reason = reason or ""
        if transition == StateTransition.APPROVE_REVERSAL:
            record.reversal_approved_at = datetime.now(UTC)
            record.reversal_approved_by = actor_user_id
        if transition == StateTransition.OBSOLETE:
            record.obsoleted_at = datetime.now(UTC)
            record.obsoleted_by = actor_user_id
            record.obsoleted_reason = reason or ""

        await self.session.flush()
        created_snapshot = await self._create_snapshot_if_needed(
            transition=transition,
            record=record,
            actor_user_id=actor_user_id,
        )
        restored_snapshot = await self._restore_snapshot_if_needed(
            transition=transition,
            record=record,
        )
        # TODO-044 结构化：审计回链快照（CREATED/RESTORED 互斥，同一转移不并存）
        snapshot = created_snapshot or restored_snapshot
        # R-03 T0 / D8 9A：STALE_RESOLVED 转移追加三字段
        # （stale_resolution_path / hash_changed / changed_fields）
        extra: dict | None = None
        if transition in (
            StateTransition.RESOLVE_STALE_NO_CHANGE,
            StateTransition.RESOLVE_STALE_CHANGED,
        ):
            new_hash = getattr(record, "record_hash", None)
            cf = getattr(record, "changed_fields", None) or {}
            # M2 fix: changed_fields 双格式兼容 — dict (legacy) emit sorted keys,
            # list (CIA 引擎 future) emit as-is preserves order；其他 type 静默 fallback []
            # 避免 list 误吞 + silent data loss
            if isinstance(cf, dict):
                changed_fields_value: list[str] = sorted(cf.keys())
            elif isinstance(cf, list):
                changed_fields_value = [str(x) for x in cf]
            else:
                changed_fields_value = []
            extra = {
                "stale_resolution_path": (
                    "RESOLVE_NO_CHANGE"
                    if transition == StateTransition.RESOLVE_STALE_NO_CHANGE
                    else "RESOLVE_CHANGED"
                ),
                "hash_changed": (old_hash != new_hash),
                "changed_fields": changed_fields_value,
            }
        if audit_extra:
            # ⚠️ **调用方补的字段**（批 2 Task 8）⇒ ⇒ ⇒ 与 `extra` 合并
            # ⇒ ⇒ ⇒ 既有 `extra`（STALE 解除的三字段）**不被覆盖**
            extra = {**(extra or {}), **audit_extra}
        await self._write_audit(
            action=TRANSITION_AUDIT_ACTION[transition],
            resource_type=_record_table_name(record),
            resource_id=_record_pk(record),
            user_id=actor_user_id,
            detail={
                "from": from_status.value,
                "to": to_status.value,
                "transition": transition.value,
                "reason": reason,
                "role": actor_role,
                "snapshot_id": (
                    str(snapshot.snapshot_id) if snapshot is not None else None
                ),
                "snapshot_action": (
                    "CREATED" if created_snapshot is not None
                    else "RESTORED" if restored_snapshot is not None
                    else None
                ),
            },
            extra=extra,
        )
        await _refresh_cia_baseline_for_transition(
            self.session,
            record=record,
            transition=transition,
            actor_user_id=actor_user_id,
        )
        return record