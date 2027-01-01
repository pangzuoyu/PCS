"""CIA 变更影响分析引擎（Sprint 3）。

职责：
- 扫描 records 表：当前 record_hash 与 data_lineage 最新 hash 比对
- 不匹配 → 标记 STALE（仅 CHECKED/CHANGED 状态）
- 链式传播：上游 STALE → 下游 STALE
- 设备联动（ADR-0025）：来源 record STALE → 关联 equipment STALE

实现约束：扫描范围 = `PipingResult` ∪ 8 个设备来源模块（批 2 Task 7 · `TODO-306`
把设备来源模块纳入 ⇒ 此前只扫管网结果）；FLASH 通过血统矩阵判定，不在 CIA 扫描范围。

FMT-OPEN-02 扩展：propagate_from_source 新增 pipe_code_template 分支：
上游 pipe_code_template 发布后，扫描下游 fork 出的 PUBLISHED ProjectPipeCodeConfig
（5 态机，无 sign_status 字段），按 snapshot_json 与新 format_definition_json 的
SHA-256 短前缀比对，发散者 → OBSOLETE。
"""

from __future__ import annotations

import hashlib
import json as _json
import logging
import uuid
from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    ActualDataStatus,
    AuditAction,
    EquipmentStatus,
    NotificationKind,
    RecordSignStatus9,
    StateTransition,
    to_value,
)
from app.models.calc import PipingResult
from app.models.config_domain import ConfigAsset, ConfigVersion
from app.models.equipment import EquipmentList
from app.models.system import AuditLog, DataLineage
from app.schemas.notification import NotificationDetail, NotificationPayload
from app.services.audit_service import AuditService
from app.services.equip_list.source_modules import (
    SOURCE_MODULE_SPECS,
    find_spec_by_record_type,
)
from app.services.calc_lineage import compute_content_hash
from app.services.events import emit_event, has_listener, register_listener
from app.services.lineage import LineageTracker, _compute_hash
from app.services.notifications.notify import notify_role
from app.services.state_machine import (
    LINK_TRANSITIONS,
    InvalidTransition,
    RoleForbidden,
    StateMachineService,
)

# CIA 扫描覆盖的 record 类型（批 2 Task 7 · `TODO-306`）
#
# ⚠️ **`PipingResult` 不在 `SOURCE_MODULE_SPECS` 内** —— 它是**管网**计算结果，
#    不是**设备来源模块**（8 个）⇒ ⇒ ⇒ 集合 = `PipingResult` ∪ 8 个来源模块
#    ⇒ ⇒ ⇒ 扩到 8 模块是「**加**」，不是「**换**」⇒ ⇒ ⇒ 管网结果照旧被扫。
# ⚠️ **真相源是 `SOURCE_MODULE_SPECS`**（`app/services/equip_list/source_modules.py`）
#    ⇒ ⇒ ⇒ **不手抄第二张表** ⇒ ⇒ ⇒ 新增来源模块 ⇒ 这里自动跟着长。
#: `scan_stale` 实际遍历的 ORM 类（顺序稳定 ⇒ 报错可复现）
_CIA_SCAN_CLASSES: tuple[type, ...] = (
    PipingResult,
    *(spec.orm_cls for spec in SOURCE_MODULE_SPECS),
)

#: 扫描覆盖的 record 类型**名**（**描述性常量** —— 从上面那个类表派生 ⇒ 只有一份真相）
CIA_TRACKED_TYPES: tuple[str, ...] = tuple(
    cls.__name__ for cls in _CIA_SCAN_CLASSES
)

# data_lineage.record_type → ORM 模型 映射表（反向传播路由）
# 未登记的 record_type 静默跳过，避免某模块删表后遗留 lineage 行导致传播中断
#
# ⚠️ **键 = 类名**（TODO-062 · 2026-12-12）—— 写库那一侧
#    （`app/services/lineage.py`）写的是 `record.__class__.__name__`
# ⇒ ⇒ ⇒ 键必须与之**逐字同形** ⇒ ⇒ ⇒ 原先的 `config_asset` /
#    `config_version` / `equipment_list`（**表名**）**永远匹配不上**
# ⇒ ⇒ ⇒ 这三类记录永远不会被标 STALE（静默跳过）。
# ⇒ ⇒ ⇒ `scripts/check_vocab_consistency.py` 的 C3 盯着这件事。
REGISTRY: dict[str, type] = {
    "ConfigAsset": ConfigAsset,
    "ConfigVersion": ConfigVersion,
    "EquipmentList": EquipmentList,
}

# 系统占位 actor UUID（CIA/SYSADMIN 触发的转移无 actor；填占位 UUID）
SYSADMIN_ACTOR = uuid.UUID("00000000-0000-0000-0000-000000000000")

# 内容哈希前缀长度（16 hex = 64 bit；冲突概率可忽略；省去 dict 大对象比对开销）
_CONTENT_HASH_PREFIX = 16

logger = logging.getLogger(__name__)

#: ADR-0025：连续扫描失败达到该次数 ⇒ `actual_data_status=NEED_RECALC`
SCAN_FAILURE_THRESHOLD = 3

#: 设备行在这些状态下**已不在当前态** ⇒ 联动是空操作（不算失败）
#:
#: ⚠️ **`REVERSAL_PENDING` 也在内**（TODO-307 M2）—— 「待回退」= 设备**已经
#: 不在当前态**（正等着回退）⇒ ⇒ ⇒ 联动对它**是空操作** ⇒ ⇒ ⇒ 此前它不在
#: 集合里 ⇒ ⇒ ⇒ 状态机拒绝 `MARK_STALE` ⇒ ⇒ ⇒ 被算成「**扫描失败**」
#: ⇒ ⇒ ⇒ 连续 3 次就把设备误标成 `NEED_RECALC`（假警报）。
_DEVICE_NOT_CURRENT_STATES = frozenset(
    {
        RecordSignStatus9.STALE.value,
        RecordSignStatus9.CHANGE_PENDING.value,
        RecordSignStatus9.CHANGED.value,
        RecordSignStatus9.REVERSAL_PENDING.value,
        RecordSignStatus9.OBSOLETE.value,
    }
)

# 单台设备的扫描结果
_OUTCOME_MARKED = "MARKED"
_OUTCOME_NOOP = "NOOP"
_OUTCOME_FAILED = "FAILED"


def _content_hash(content: dict | None) -> str:
    """内容 SHA-256 哈希（前缀截断，CIA 引擎变更检测）。

    业务：content 为空时返回空串（无哈希），否则按 sort_keys + default=str
    序列化后 SHA-256，截前 _CONTENT_HASH_PREFIX 位；用于 compare_versions 差异检测。
    """

    if not content:
        return ""
    raw = _json.dumps(content, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:_CONTENT_HASH_PREFIX]


# D4 裁决 4A（P7 Sprint 4 S4-0）: CIA 不再直调状态机, 改发事件。
# 状态机仍是**单一权威** —— 转移在 listener 内部执行, 只是触发路径事件化,
# 便于未来业务模块复用同一事件而无需知道状态机的存在。
CIA_MARK_STALE = "cia_mark_stale"

#: 「**状态联动** ⇒ 同状态」事件（批 2 Task 8 · `TODO-301` ①② · 裁决 A3-①）。
#:
#: ⚠️ **为什么单独一个事件**而不复用 `cia_mark_stale`：那条的语义是「标 STALE」
#: ⇒ ⇒ ⇒ 联动现在要落的目标**不止 STALE**（`CHANGE_PENDING` / `CHANGED` /
#: `OBSOLETE`）⇒ ⇒ ⇒ 事件里带**具体的转移**（`event["transition"]`）
#: ⇒ ⇒ ⇒ 状态机仍是**唯一权威**（转移在 listener 内执行）。
CIA_LINK_STATE = "cia_link_state"


async def _mark_stale_via_fsm(event: dict) -> None:
    """cia_mark_stale 的唯一处理者 —— 状态机转移在此执行 (单一权威不变)."""
    session = event.pop("_session", None)
    if session is None:
        raise RuntimeError("cia_mark_stale 事件缺少 _session")
    fsm = StateMachineService(session)
    await fsm.transition(
        record=event["record"],
        transition=StateTransition.MARK_STALE,
        actor_user_id=SYSADMIN_ACTOR,
        actor_role="SYSTEM_ADMIN",
        reason=event["reason"],
    )


async def _link_state_via_fsm(event: dict) -> None:
    """cia_link_state 的唯一处理者 —— 状态机转移在此执行 (单一权威不变).

    ⚠️ 转移**由调用方指定**（`event["transition"]`）⇒ ⇒ ⇒ 因为「联动 ⇒ 同状态」
    的目标态有多个 ⇒ ⇒ ⇒ 而转移合法性（`ALLOWED_TRANSITIONS`）+ 角色白名单
    + 审计行**全部**由状态机判 ⇒ ⇒ ⇒ 联动**绕不过**状态机。
    """
    session = event.pop("_session", None)
    if session is None:
        raise RuntimeError("cia_link_state 事件缺少 _session")
    fsm = StateMachineService(session)
    await fsm.transition(
        record=event["record"],
        transition=event["transition"],
        actor_user_id=SYSADMIN_ACTOR,
        actor_role="SYSTEM_ADMIN",
        reason=event["reason"],
    )


register_listener(CIA_MARK_STALE, _mark_stale_via_fsm)
register_listener(CIA_LINK_STATE, _link_state_via_fsm)


class CIAEngine:
    """变更影响分析引擎（Sprint 3，扫描 + 标记 STALE）。

    业务：遍历业务结果表（如 PipingResult），比较当前 record_hash 与
    data_lineage 表最新 hash；不匹配 → 标记 STALE（仅限 CHECKED/CHANGED 状态）。
    MAX_DEPTH=8 防递归过深；返回受影响行数。
    """

    MAX_DEPTH = 8

    def __init__(
        self,
        session: AsyncSession,
        pending: list[NotificationPayload] | None = None,
    ):
        """构造 CIAEngine（注入 session + LineageTracker；状态机经事件触发）。

        `pending` = **待推送的通知载荷**（可选）⇒ ⇒ ⇒ 注入同一个列表的多个
        引擎（worker 里的扫描引擎 + 联动引擎）会汇总到**同一个**收集箱
        ⇒ ⇒ ⇒ worker 在 `commit()` **之后**一次性 `publish`。
        """
        self.session = session
        self.tracker = LineageTracker(session)
        self._pending_notifications: list[NotificationPayload] = (
            pending if pending is not None else []
        )
        # 注: 不再持有 StateMachineService —— STALE 转移经 emit_event 触发,
        # 由模块级 `_mark_stale_via_fsm` listener 执行 (D4 4A)。

    @property
    def pending_notifications(self) -> list[NotificationPayload]:
        """待推送的通知载荷（**提交之后**才 `publish` —— 见 ADR-0049 §①）。"""
        return self._pending_notifications

    async def _mark_stale(self, record, reason: str) -> bool:
        """经事件触发 STALE 转移（D4 4A）; 返回 True=已处理 False=幂等跳过."""
        return await emit_event(
            self.session,
            CIA_MARK_STALE,
            event_id=uuid.uuid4(),
            record=record,
            reason=reason,
            _session=self.session,
        )

    async def _apply_link_transition(
        self,
        record,
        transition: StateTransition,
        reason: str,
    ) -> bool:
        """经事件触发「联动 ⇒ 同状态」转移（批 2 Task 8）；返回 True=已处理.

        ⚠️ 与 `_mark_stale` 同构 ⇒ ⇒ ⇒ 转移**仍然只由状态机执行**
        （listener 内）⇒ ⇒ ⇒ 合法性 / 角色 / 审计**全部**由状态机判。
        """
        return await emit_event(
            self.session,
            CIA_LINK_STATE,
            event_id=uuid.uuid4(),
            record=record,
            transition=transition,
            reason=reason,
            _session=self.session,
        )

    async def scan_stale(
        self,
        *,
        project_id: uuid.UUID | None = None,
        since: datetime | None = None,
    ) -> int:
        """扫描 + 标记 STALE；返回影响行数。

        ⚠️ **覆盖范围（批 2 Task 7 · `TODO-306`）** = `PipingResult` ∪
        8 个设备来源模块（`_CIA_SCAN_CLASSES`）⇒ ⇒ ⇒ 设备来源行的
        「算完数据又变了」**现在会被自动标 STALE**（此前只扫管网结果 ⇒ 设备侧全漏）。

        `since` 非空时只扫「记录更新时间 ≥ since」或「存在 since 之后的血缘行」
        的记录（增量任务用）；`project_id` 直接下推 SQL。

        ⚠️ **返回值的口径**（批 2 Task 9 补）= **新被标 `STALE`** 的行数 ⇒ ⇒ ⇒
        「自动恢复 `CHECKED`」的行**不计入** ⇒ ⇒ ⇒ 调用方拿到的「标了多少条
        陈旧」不失真（恢复的那条**不是**陈旧）⇒ ⇒ ⇒ 恢复的条数走日志。
        """
        stale_count = 0
        for cls in _CIA_SCAN_CLASSES:
            stale_count += await self._scan_one_class(
                cls, project_id=project_id, since=since
            )
        await self.session.flush()
        return stale_count

    async def _scan_one_class(
        self,
        cls: type[Any],
        *,
        project_id: uuid.UUID | None,
        since: datetime | None = None,
    ) -> int:
        """扫描一个 record 表：current hash vs latest lineage hash。

        ## 两条分支（批 2 Task 9 · `TODO-301` ③ · 裁决 A3-①）

        | 记录当前态 | 判据 | 动作 |
        |---|---|---|
        | `CHECKED` / `CHANGED` | 哈希**变了** | 标 `STALE`（旧口径）|
        | `STALE` | 哈希**没变**（= 重算后与基线一致）| **自动恢复** `CHECKED` |

        ⚠️ **判据只能是「哈希不变」** ⇒ ⇒ ⇒ `latest is None`（扫不到血缘）
        或血缘行里没有 `hash` 键 ⇒ ⇒ ⇒ **一律不动** ⇒ ⇒ ⇒ 绝不拿「没基线」
        当恢复理由（否则刚被标 `STALE` 的记录会被立刻拉回来 ⇒ ⇒ ⇒ 抖动）。

        Returns:
            **新被标 `STALE`** 的记录数（自动恢复的**不计入** —— 它不是
            「陈旧」，计入会让调用方的「标了多少条陈旧」失真）。
        """
        conditions = [
            cls.sign_status.in_(
                [
                    RecordSignStatus9.CHECKED,
                    RecordSignStatus9.CHANGED,
                    RecordSignStatus9.STALE,
                ]
            )
        ]
        if project_id is not None:
            conditions.append(cls.project_id == project_id)
        if since is not None:
            pk_attr = getattr(cls, cls.__mapper__.primary_key[0].key)
            conditions.append(
                or_(
                    cls.updated_at >= since,
                    exists(
                        select(DataLineage.lineage_id)
                        .where(
                            DataLineage.record_type == cls.__name__,
                            DataLineage.record_id == pk_attr,
                            DataLineage.occurred_at >= since,
                        )
                        .correlate(cls)
                    ),
                )
            )
        rows: Sequence[Any] = (
            (await self.session.execute(select(cls).where(*conditions)))
            .scalars()
            .all()
        )
        targets = list(rows)
        if not targets:
            return 0
        baselines = await self.tracker.latest_baseline_many(
            record_type=cls.__name__,
            record_ids=[_pk(r) for r in targets],
        )
        marked = 0
        recovered = 0
        for r in targets:
            latest = baselines.get(_pk(r))
            latest_diff = latest.change_diff_json if latest is not None else None
            hash_baseline = (
                latest_diff.get("hash") if isinstance(latest_diff, dict) else None
            )
            content_baseline = (
                latest_diff.get("content_hash")
                if isinstance(latest_diff, dict)
                else None
            )
            use_snapshot = False
            status = to_value(r.sign_status)
            # 批 R1 · #3：有 `content_hash` 基线时按内容哈希比较（排除审批/签名等
            # 工作流列）；旧 `hash` 基线保持旧口径（含全部非 PK 列）。
            if isinstance(content_baseline, str) and content_baseline:
                baseline = content_baseline
                current_hash = compute_content_hash(r)
            elif hash_baseline is not None:
                baseline = hash_baseline
                current_hash = _compute_hash(r)
            else:
                baseline = None
                current_hash = _compute_hash(r)
            if baseline is None:
                # 批 7 · TODO-336：无血缘模块回落到 `hash_snapshot` 列基线
                # （内容哈希 compute_content_hash —— 排除 sign_status/时间戳，
                # 状态流转不会造成假 STALE）。
                has_snapshot = "hash_snapshot" in r.__table__.columns
                snapshot = getattr(r, "hash_snapshot", None) if has_snapshot else None
                if snapshot is None:
                    # 无血缘且快照为空：存量/首扫 ⇒ 播种当前内容哈希，不判 STALE
                    if has_snapshot and status != RecordSignStatus9.STALE.value:
                        r.hash_snapshot = compute_content_hash(r)
                    continue
                baseline = snapshot
                current_hash = compute_content_hash(r)
                use_snapshot = True
            if status == RecordSignStatus9.STALE.value:
                # 快照基线不在扫描里自动恢复（与带 content_hash 的新基线同口径）
                if use_snapshot:
                    continue
                # 批 6 · TODO-342/343（裁决 A 口径）：带 `content_hash` 的新基线
                # 不在扫描里推断恢复 —— 恢复只在「重算结果落库」时拿**新计算
                # 哈希 vs 旧基线**比对；旧 STALE 行内容没变不能当作重算证据。
                if isinstance(content_baseline, str) and content_baseline:
                    continue
                # 存量基线（仅 `hash`）：保持旧口径——哈希没变才恢复。
                if baseline != current_hash:
                    continue
                if await self._auto_recover(r, cls):
                    recovered += 1
                continue
            if baseline == current_hash:
                continue
            # 哈希不匹配：尝试 MARK_STALE
            try:
                # 每条记录的转移独立 savepoint（审查 #9）：`transition` 先改
                # sign_status 并 flush，之后才做快照与审计；此后任何异常都会让对象
                # 在 session 里被改坏，而末尾的 flush 会把残缺状态一并提交。
                # 包 savepoint 后失败只回滚**该条**，前面的记录不受影响。
                async with self.session.begin_nested():
                    await self._mark_stale(
                        r, f"CIA: hash mismatch ({cls.__name__})"
                    )
            except (InvalidTransition, RoleForbidden):
                # 状态机拒绝（不在合法转移集合）— 跳过，属预期业务分支
                continue
            if not has_listener(CIA_MARK_STALE):
                # 无 listener = FSM 转移没发生（审查 #28）。不落血缘也不计数 ——
                # 落一条声称「hash mismatch → STALE」的血缘会与实际状态矛盾。
                # 注意不能一刀切：replaces_design 等 claim-only 事件无 listener
                # 属正常，见 events.CLAIM_ONLY_EVENTS。
                continue
            # 落一条 CIA 血缘
            await self.tracker.track(
                record=r,
                source="CIA",
                change_summary="hash mismatch → STALE",
                change_diff={"old": baseline, "new": current_hash},
                actor_user_id=SYSADMIN_ACTOR,
            )
            if use_snapshot:
                # 标 STALE 后把快照推进到当前内容 ⇒ 人工恢复 CHECKED 后不立刻再标
                r.hash_snapshot = current_hash
            marked += 1
        if recovered:
            logger.info(
                "CIA 哈希扫描：%d 条 STALE 记录因「重算哈希不变」自动恢复 CHECKED",
                recovered,
            )
        return marked

    async def _auto_recover(self, record, cls: type[Any]) -> bool:
        """「重算哈希不变」⇒ `STALE` 记录自动回 `CHECKED`（批 2 Task 9）。

        ⇒ ⇒ ⇒ 设备（`STALE`）**跟着**回 `CHECKED`（裁决 A3-①「联动恢复」）
        ⇒ ⇒ ⇒ 设备侧的判据**同样**是「哈希不变」⇒ ⇒ ⇒ **不是**「来源状态
        = `CHECKED`」⇒ ⇒ ⇒ 来源**人工**恢复时**不会**把设备拉回来
        ⇒ ⇒ ⇒ 绕过人工 `STALE` 处置。

        ⚠️ **为什么必须刷新基线**：`_compute_hash` **含** `sign_status` 列
        ⇒ ⇒ ⇒ 转移把 `STALE` 改成 `CHECKED` 后当前哈希随之改变 ⇒ ⇒ ⇒
        不刷新基线的话**下一轮扫描**会拿「`STALE` 态的基线」比「`CHECKED`
        态的当前值」⇒ ⇒ ⇒ 又把它标回 `STALE` ⇒ ⇒ ⇒ 抖动（恢复等于没做）。

        Returns:
            True = 已恢复（并已联动设备）。
        """
        try:
            async with self.session.begin_nested():
                await self._apply_link_transition(
                    record,
                    StateTransition.RESOLVE_STALE_NO_CHANGE,
                    f"CIA: hash unchanged → auto recover ({cls.__name__})",
                )
        except (InvalidTransition, RoleForbidden):
            return False
        if not has_listener(CIA_LINK_STATE):
            return False
        # ⚠️ 取回 **DB 真值**再算基线（`updated_at` 这类 `onupdate` 列在内存里
        # ⇒ ⇒ ⇒ 可能还是旧值 ⇒ ⇒ ⇒ 算出来的基线与库里对不上 ⇒ ⇒ ⇒ 抖动）。
        await self.session.refresh(record)
        from app.services.calc_lineage import compute_content_hash

        await self.tracker.track(
            record=record,
            source="CIA",
            change_summary="hash unchanged → auto recover",
            change_diff={
                "hash": _compute_hash(record),
                "record_hash": getattr(record, "record_hash", None),
                "content_hash": compute_content_hash(record),
            },
            actor_user_id=SYSADMIN_ACTOR,
        )
        # ⇒ ⇒ ⇒ 设备跟着恢复（同一张映射表 · `LINK_TRANSITIONS` 加了一行）
        await self.propagate_to_equipment(
            record_type=cls.__name__,
            record_id=_pk(record),
            target_state=RecordSignStatus9.CHECKED.value,
        )
        return True

    async def propagate(self, *, record_type: str, record_id: uuid.UUID) -> int:
        """链式传播：record → 下游 lineage → 标 STALE。

        下游通过 data_lineage.parent_lineage_id 关联（同一 line）。
        """
        # 找出本 record 触发的所有 lineage 节点（按时间正向）
        lineages: Sequence[DataLineage] = (
            (
                await self.session.execute(
                    select(DataLineage).where(
                        DataLineage.record_type == record_type,
                        DataLineage.record_id == record_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        if not lineages:
            return 0
        # 按 lineage_id 取下游
        affected = 0
        seen: set[uuid.UUID] = set()
        for ln in lineages:
            downstream = await self.tracker.downstream(lineage_id=ln.lineage_id)
            for d in downstream:
                if d.lineage_id in seen:
                    continue
                seen.add(d.lineage_id)
                rec = await self._load_record(d.record_type, d.record_id)
                if rec is None:
                    continue
                try:
                    async with self.session.begin_nested():
                        await self._mark_stale(
                            rec, f"propagation from {record_type}:{record_id}"
                        )
                except (InvalidTransition, RoleForbidden):
                    continue
                affected += 1
        await self.session.flush()
        return affected

    async def propagate_to_equipment(
        self,
        *,
        record_type: str,
        record_id: uuid.UUID,
        target_state: str | None = None,
    ) -> int:
        """ADR-0025：来源 STALE → 关联 equipment STALE。

        ⚠️ **按真相源路由**（2026-12-15 · `TODO-238`）：`record_type` 是**来源记录
        的类名**（如 ``"PumpResult"``）⇒ ⇒ ⇒ 用
        ``source_modules.find_spec_by_record_type`` 反查模块 ⇒ ⇒ ⇒ 命中的设备行是
        ``source_module == 模块`` 且 ``source_record_id == 来源记录 id``。

        ⚠️ **旧实现恒返回 0**（只认 ``PipingResult``，而设备行的 ``source_module``
        只可能是那 8 个模块 ⇒ 全仓无任何代码写 ``source_module='PIPING'``）。

        `target_state` = **联动目标态**（批 2 Task 9 用它做「**自动恢复**」：
        来源「重算哈希不变」⇒ 回 `CHECKED` ⇒ 设备（`STALE`）跟着回 `CHECKED`）
        ⇒ ⇒ ⇒ 缺省 `None` = **旧口径**（标 `STALE`）⇒ ⇒ ⇒ 既有调用点零变化。

        **扫描失败计数**（ADR-0025「CIA 扫描失败 3 次 ⇒ NEED_RECALC」）：
        计数**持久化在 `audit_logs`**（``action=CIA_NOTIFIED``，
        ``detail.reason`` ∈ ``PROPAGATED`` / ``SCAN_FAILED``）⇒ ⇒ ⇒ 零 Schema 变更。

        Returns:
            实际被状态机改到目标态的设备数。
        """
        spec = find_spec_by_record_type(record_type)
        if spec is None:
            return 0
        rec = (
            await self.session.execute(
                select(spec.orm_cls).where(
                    getattr(spec.orm_cls, spec.id_col) == record_id
                )
            )
        ).scalar_one_or_none()
        if rec is None:
            return 0
        matches: Sequence[EquipmentList] = (
            (
                await self.session.execute(
                    select(EquipmentList).where(
                        EquipmentList.source_module == spec.module,
                        EquipmentList.source_record_id == record_id,
                        EquipmentList.project_id == rec.project_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        return await self.propagate_equipment_rows(
            rows=matches,
            spec=spec,
            record_type=record_type,
            record_id=record_id,
            target_state=target_state,
        )

    async def propagate_equipment_rows(
        self,
        *,
        rows: Sequence[EquipmentList],
        spec,
        record_type: str,
        record_id: uuid.UUID,
        target_state: str | None = None,
    ) -> int:
        """对**调用方已筛好的**设备行执行联动（清扫用；`TODO-238` Task 3）。

        与 `propagate_to_equipment` 的区别：**不自己查设备行** ⇒ ⇒ ⇒ 清扫可以
        一次取回全部设备行 ⇒ ⇒ ⇒ 查询数不随陈旧来源数增长。

        `target_state` = **联动目标态**（批 2 Task 8 · `TODO-301` ①② · 裁决 A3-①
        「来源状态 ⇒ 设备进入**相同状态**」）⇒ ⇒ ⇒ 缺省 `None` = **旧口径**
        （把设备标 `STALE`，ADR-0025 的原始语义）⇒ ⇒ ⇒ 既有调用点零变化。

        Returns:
            实际被状态机改到目标态的设备数。
        """
        marked = 0
        audit = AuditService(self.session)
        for eq in rows:
            try:
                outcome = await self._propagate_one_equipment(
                    eq=eq,
                    spec=spec,
                    record_type=record_type,
                    record_id=record_id,
                    target_state=target_state,
                )
            except Exception:
                # ⚠️ **异常 = 扫描失败**（ADR-0025「CIA 扫描失败 3 次 ⇒ NEED_RECALC」）
                # ⇒ ⇒ ⇒ 此前这里 `continue` 把异常**吞掉**（不写失败审计）
                # ⇒ ⇒ ⇒ 而清扫路径只选 `CHECKED` 的设备行 ⇒ 状态机不会拒绝
                # ⇒ ⇒ ⇒ **唯一能产生「失败」的场合就是异常**
                # ⇒ ⇒ ⇒ 于是那条升级路径在生产上**永不触发**。
                logger.exception(
                    "CIA 设备传播异常 equipment_id=%s", getattr(eq, "equipment_id", None)
                )
                outcome = _OUTCOME_FAILED
            if outcome == _OUTCOME_MARKED:
                marked += 1
            try:
                await self._record_scan_outcome(
                    eq=eq,
                    outcome=outcome,
                    record_type=record_type,
                    record_id=record_id,
                    audit=audit,
                )
            except Exception:
                # 一条坏数据**不炸整轮**（写审计失败也不能带倒整轮清扫）
                logger.exception(
                    "CIA 设备传播审计写入失败 equipment_id=%s",
                    getattr(eq, "equipment_id", None),
                )
        await self.session.flush()
        return marked

    async def _propagate_one_equipment(
        self,
        *,
        eq: EquipmentList,
        spec,
        record_type: str,
        record_id: uuid.UUID,
        target_state: str | None = None,
    ) -> str:
        """对单台设备执行联动；返回 ``MARKED`` / ``NOOP`` / ``FAILED``。

        ## 两种口径（`target_state` 决定）

        | | `target_state=None`（旧 · ADR-0025） | `target_state=<态>`（新 · 同状态联动）|
        |---|---|---|
        | 目标 | 一律标 `STALE` | 落到**指定**的那一态 |
        | NOOP | 设备已在 {STALE/CHANGE_PENDING/CHANGED/REVERSAL_PENDING/OBSOLETE} | 设备**已经是**目标态 · 或**没有直连转移** |
        | FAILED | 状态机拒绝（如设备还在 DRAFT） | 状态机拒绝 |

        - **NOOP**：无需处置 ⇒ **不算失败**（失败计数**不复位**）。
        - **MARKED**：状态机把设备改到了目标态。
        - **FAILED**：状态机拒绝（如设备还在 DRAFT）⇒ 扫描失败 ⇒ 计数 +1。

        ⚠️ **「没有直连转移」算 NOOP 而不是 FAILED**（批 2 Task 8）⇒ ⇒ ⇒
        理由：`FAILED` 会累加「连续扫描失败」⇒ ⇒ ⇒ 三次就把设备误标成
        `NEED_RECALC`（**假警报** · TODO-307 M2 的同族教训）⇒ ⇒ ⇒ 而「动不了」
        是**结构事实**（没有那条边）⇒ ⇒ ⇒ 不是「扫描失败」。
        """
        current = to_value(eq.sign_status)
        if target_state is None:
            # ⚠️ **旧口径**（ADR-0025）：设备不在当前态 ⇒ 空操作
            if current in _DEVICE_NOT_CURRENT_STATES:
                return _OUTCOME_NOOP
            transition = StateTransition.MARK_STALE
            event_type = CIA_MARK_STALE
            reason = f"ADR-0025: source {spec.module} {record_id} STALE"
        else:
            # ⚠️ **同状态联动**（TODO-301 ①② · 裁决 A3-①）
            if current == target_state:
                return _OUTCOME_NOOP
            try:
                pair = (RecordSignStatus9(current), RecordSignStatus9(target_state))
            except ValueError:
                # 设备行的 `sign_status` 存了**词表外**的值 ⇒ ⇒ ⇒ 无从判断
                # ⇒ ⇒ ⇒ 当「没有直连转移」处理（不动 + 警告）
                pair = None
            transition = LINK_TRANSITIONS.get(pair) if pair else None
            if transition is None:
                logger.warning(
                    "设备联动：无直连转移 %s → %s（设备 %s 保持不动）",
                    current,
                    target_state,
                    getattr(eq, "equipment_id", None),
                )
                return _OUTCOME_NOOP
            event_type = CIA_LINK_STATE
            reason = (
                f"ADR-0025 状态联动: source {spec.module} {record_id} "
                f"→ {target_state}"
            )
        try:
            async with self.session.begin_nested():
                if event_type == CIA_MARK_STALE:
                    await self._mark_stale(eq, reason)
                else:
                    await self._apply_link_transition(eq, transition, reason)
                    # ⚠️ **来源作废 ⇒ 设备也要表达「拆除」**（裁决 A3-①）
                    # ⇒ ⇒ ⇒ `equipment_status='D'`（Delete/拆除）
                    # ⇒ ⇒ ⇒ 与 `sign_status` **同时**变（两者表达不同维度）
                    if target_state == RecordSignStatus9.OBSOLETE.value:
                        # TODO-339：保存作废前的生命周期值，人工恢复端点回填
                        if eq.equipment_status != EquipmentStatus.D.value:
                            eq.equipment_status_before_obsolete = eq.equipment_status
                        eq.equipment_status = EquipmentStatus.D.value
        except (InvalidTransition, RoleForbidden):
            # 状态机拒绝（不在合法转移集合）⇒ 扫描失败
            return _OUTCOME_FAILED
        if not has_listener(event_type):
            # 无 listener = FSM 转移没发生（审查 #28）。此时不能计入
            # 「已标记 N 台」—— 那是操作者判断隔离了多少陈旧数据的唯一
            # 依据，错了没有任何其他提示。注意这不能一刀切：replaces_design
            # 等 claim-only 事件无 listener 属正常，见 CLAIM_ONLY_EVENTS。
            return _OUTCOME_FAILED
        return _OUTCOME_MARKED

    async def _record_scan_outcome(
        self,
        *,
        eq: EquipmentList,
        outcome: str,
        record_type: str,
        record_id: uuid.UUID,
        audit: AuditService,
    ) -> None:
        """把本次扫描结果写进 ``audit_logs``（并按失败次数置 NEED_RECALC）。

        ⚠️ **审计行不无限增长**：只在「失败」或「有未复位失败时的成功」写行
        ⇒ ⇒ ⇒ 稳态（无失败）**零审计行**；一次失败episode 最多 3 行。
        """
        next_seq, failures = await self._scan_audit_state(eq.equipment_id)
        detail = {
            "source_record_type": record_type,
            "source_record_id": str(record_id),
            "seq": next_seq,
        }
        if outcome == _OUTCOME_FAILED:
            streak = failures + 1
            if to_value(eq.actual_data_status) != ActualDataStatus.NEED_RECALC.value:
                await audit.write(
                    action=AuditAction.CIA_NOTIFIED,
                    resource_type="equipment_list",
                    resource_id=eq.equipment_id,
                    user_id=None,
                    detail={**detail, "reason": "SCAN_FAILED", "scan_attempts": streak},
                )
            if streak >= SCAN_FAILURE_THRESHOLD:
                already = (
                    to_value(eq.actual_data_status) == ActualDataStatus.NEED_RECALC.value
                )
                eq.actual_data_status = ActualDataStatus.NEED_RECALC.value
                if not already:
                    # ⚠️ **告警**（ADR-0025「+ 告警」）：先落 `logger.warning`
                    # ⇒ ⇒ ⇒ 运维在日志里能立刻看到「哪台设备的数据需要重算」。
                    logger.warning(
                        "CIA 扫描连续失败 %d 次 ⇒ 设备数据需重算："
                        "equipment_id=%s source=%s/%s",
                        streak,
                        eq.equipment_id,
                        record_type,
                        record_id,
                    )
                    # ⚠️ **站内信告警**（ADR-0055 · 通道 = 站内信）⇒ ⇒ ⇒
                    # 收件人 = 该项目里持全局角色 `DESIGNER` 的人。
                    # ⇒ ⇒ ⇒ 只写行不推送 ⇒ 载荷进收集箱 ⇒ worker 提交后推。
                    await self._notify_need_recalc(
                        eq=eq,
                        streak=streak,
                        record_type=record_type,
                        record_id=record_id,
                    )
            return
        if failures:
            # ⚠️ **只有 MARKED 才算「成功」**（TODO-307 M1）——
            #    NOOP（设备**已不在当前态**）**没做任何标记** ⇒ ⇒ ⇒ 此前它也写
            #    `reason="PROPAGATED"` ⇒ ⇒ ⇒ `_scan_audit_state` 把它当**成功**
            #    ⇒ ⇒ ⇒ **复位了没复位的失败 streak** ⇒ ⇒ ⇒ 「连续失败 2 次
            #    → 设备变成 STALE → 空操作一次 → 计数归零」⇒ ⇒ ⇒ ADR-0025 的
            #    「失败 3 次 ⇒ NEED_RECALC」被**空操作**绕过 ⇒ ⇒ ⇒ 永不触发。
            # ⇒ ⇒ ⇒ NOOP 写**自己的** reason（`"NOOP"`）⇒ ⇒ ⇒ `_scan_audit_state`
            #    只认 `PROPAGATED` 为成功 ⇒ ⇒ ⇒ streak **不复位** ⇒ ⇒ ⇒
            #    NOOP 仍然**留痕**（审计可见）但**不**冒充成功。
            reason = "PROPAGATED" if outcome == _OUTCOME_MARKED else "NOOP"
            await audit.write(
                action=AuditAction.CIA_NOTIFIED,
                resource_type="equipment_list",
                resource_id=eq.equipment_id,
                user_id=None,
                detail={**detail, "reason": reason, "scan_attempts": failures},
            )

    async def _notify_need_recalc(
        self,
        *,
        eq: EquipmentList,
        streak: int,
        record_type: str,
        record_id: uuid.UUID,
    ) -> None:
        """**站内信**告警（ADR-0055 · 通道 = 站内信 · 收件人 = 项目内 `DESIGNER`）。

        ## 三条硬约束（ADR-0055「落地口径」）

        1. **失败不得炸掉扫描轮** ⇒ ⇒ ⇒ try/except + 日志 ⇒ ⇒ ⇒ 设备状态与
           审计行照常落库。
        2. **只写行不推送** ⇒ ⇒ ⇒ 载荷进 `pending_notifications`
           ⇒ ⇒ ⇒ 由 worker 在 `commit()` **之后** `publish`
           ⇒ ⇒ ⇒ 否则 commit 失败 ⇒ **phantom notification**。
        3. **没人收件 ⇒ 不抛** ⇒ ⇒ ⇒ `notify_role` 返回空列表是**一种状态**
           （不是错误）⇒ ⇒ ⇒ 静默跳过。
        """
        try:
            # ⚠️ **savepoint**：通知写失败（DB 抖动）只回滚通知行
            # ⇒ ⇒ ⇒ 设备状态与审计行不受影响。
            async with self.session.begin_nested():
                payloads = await notify_role(
                    self.session,
                    role="DESIGNER",
                    kind=NotificationKind.EQUIPMENT_NEED_RECALC,
                    title="设备数据需重算",
                    body=(
                        f"设备「{eq.equipment_name or eq.equipment_id}」连续 {streak} 次"
                        f"扫描失败，数据已标记为需重算。"
                    ),
                    detail=NotificationDetail(
                        project_id=eq.project_id,
                        reason=(
                            f"CIA 扫描连续失败 {streak} 次（来源 {record_type}/{record_id}）"
                        ),
                    ),
                    project_id=eq.project_id,
                )
        except Exception:
            logger.exception(
                "CIA 告警通知写入失败 equipment_id=%s",
                getattr(eq, "equipment_id", None),
            )
            return
        self._pending_notifications.extend(payloads)

    async def _scan_audit_state(self, equipment_id: uuid.UUID) -> tuple[int, int]:
        """读该设备的 CIA 扫描审计 ⇒ 返回 ``(next_seq, 未复位的连续失败数)``。

        ⚠️ **不能靠 `occurred_at` 排序**：同一事务内 `now()` 相同（PG 事务时间戳 /
        SQLite 秒级）⇒ ⇒ ⇒ 每行带一个**单调序号** ``seq``（每台设备独立）
        ⇒ ⇒ ⇒ 连续失败数 = 「seq 大于最后一次成功 seq 的失败行数」
        ⇒ ⇒ ⇒ 与行的物理顺序**无关**。
        """
        rows = (
            await self.session.execute(
                select(AuditLog.detail_json).where(
                    AuditLog.action == AuditAction.CIA_NOTIFIED.value,
                    AuditLog.resource_type == "equipment_list",
                    AuditLog.resource_id == str(equipment_id),
                )
            )
        ).all()
        next_seq = 1
        success_seqs: list[int] = []
        failure_seqs: list[int] = []
        for (detail,) in rows:
            detail = detail or {}
            seq = detail.get("seq")
            if not isinstance(seq, int):
                continue
            next_seq = max(next_seq, seq + 1)
            reason = detail.get("reason")
            if reason == "PROPAGATED":
                success_seqs.append(seq)
            elif reason == "SCAN_FAILED":
                failure_seqs.append(seq)
        last_success = max(success_seqs, default=0)
        failures = sum(1 for seq in failure_seqs if seq > last_success)
        return next_seq, failures

    async def _load_record(self, record_type: str, record_id: uuid.UUID):
        """按 record_type 名查 record。MVP：仅 PipingResult。"""
        if record_type == "PipingResult":
            return (
                await self.session.execute(
                    select(PipingResult).where(PipingResult.pipe_id == record_id)
                )
            ).scalar_one_or_none()
        return None

    async def propagate_from_source(
        self, source_type: str, source_id: uuid.UUID
    ) -> int:
        """反向传播：以 (source_type, source_id) 为起点，标记所有下游 record STALE。

        路由：
        - pipe_code_template → 直接 ORM 查 ProjectPipeCodeConfig（snapshot 发散 → OBSOLETE）
          原因：ProjectPipeCodeConfig 用 5 态机，无 sign_status 字段，data_lineage 路径
          不适用；本路径是 FMT-OPEN-02 引入的特例。
        - 其他 source_type → 沿 data_lineage.source_ref_type/source_ref_id 反向传播，
          把下游 record 标 sign_status=STALE（递归 + cycle/depth 防护）。
        """
        if source_type == "pipe_code_template":
            return await self._propagate_pipe_code_template(uuid.UUID(source_id))
        if source_type == "equipment_code_template":
            return await self._propagate_equipment_code_template(
                uuid.UUID(source_id)
            )
        return await self._propagate_from_lineage(source_type, source_id)

    async def _propagate_equipment_code_template(
        self, template_id: uuid.UUID
    ) -> int:
        """设备编号模板 PUBLISHED → 下游 fork 发散者 → OBSOLETE。"""
        from app.models.equipment_code_template import (
            EquipmentCodeTemplate,
            ProjectEquipmentCodeConfig,
        )

        tpl = await self.session.get(EquipmentCodeTemplate, template_id)
        if tpl is None:
            return 0
        new_hash = _content_hash(tpl.format_definition_json)
        configs = (
            (
                await self.session.execute(
                    select(ProjectEquipmentCodeConfig).where(
                        ProjectEquipmentCodeConfig.source_template_id
                        == template_id,
                        ProjectEquipmentCodeConfig.status == "PUBLISHED",
                    )
                )
            )
            .scalars()
            .all()
        )
        n = 0
        for cfg in configs:
            if _content_hash(cfg.snapshot_json) != new_hash:
                cfg.status = "OBSOLETE"
                n += 1
        if n:
            await self.session.flush()
        return n

    async def _propagate_pipe_code_template(self, template_id: uuid.UUID) -> int:
        """FMT-OPEN-02：上游 pipe_code_template PUBLISHED → 下游 fork 出的 PUBLISHED
        ProjectPipeCodeConfig，snapshot_json 与新 format_definition_json 发散者 → OBSOLETE。

        仅动作于 status=PUBLISHED 的下游；DRAFT/PENDING/APPROVED/OBSOLETE 不动。

        延迟 import pipe_code_template 模型：避免 conftest SAUuid patch 之前触发
        模型加载导致 Uuid 列捕获默认 __visit_name__，进而 SQLite 编译失败。
        """
        from app.models.pipe_code_template import (
            PipeCodeTemplate,
            ProjectPipeCodeConfig,
        )

        tpl = await self.session.get(PipeCodeTemplate, template_id)
        if tpl is None:
            return 0
        new_hash = _content_hash(tpl.format_definition_json)
        configs = (
            (
                await self.session.execute(
                    select(ProjectPipeCodeConfig).where(
                        ProjectPipeCodeConfig.source_template_id == template_id,
                        ProjectPipeCodeConfig.status == "PUBLISHED",
                    )
                )
            )
            .scalars()
            .all()
        )
        n = 0
        for cfg in configs:
            if _content_hash(cfg.snapshot_json) != new_hash:
                cfg.status = "OBSOLETE"
                n += 1
        if n:
            await self.session.flush()
        return n

    async def _propagate_from_lineage(
        self,
        source_type: str,
        source_id: uuid.UUID,
    ) -> int:
        """沿 data_lineage 反向传播（lineage 路径，9 态机适用）。"""
        marked = 0
        visited: set[tuple[str, uuid.UUID]] = set()
        async for _ in self._iter_propagate(source_type, source_id, depth=0, visited=visited):
            marked += 1
        await self.session.flush()
        return marked

    async def _iter_propagate(
        self,
        source_type: str,
        source_id: uuid.UUID,
        *,
        depth: int,
        visited: set[tuple[str, uuid.UUID]],
    ):
        """递归助手：generator 形式 — yield 每个被标 STALE 的 record。

        MAX_DEPTH=8 截断（深度 8 进入即返回，不再访问其下游）；
        visited set 防环 + 防重复访问。
        """
        if depth >= self.MAX_DEPTH:
            return
        key = (source_type, source_id)
        if key in visited:
            return
        visited.add(key)
        rows: Sequence[DataLineage] = (
            (
                await self.session.execute(
                    select(DataLineage).where(
                        DataLineage.source_ref_type == source_type,
                        DataLineage.source_ref_id == source_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        for lineage in rows:
            record = await self._get_record(lineage.record_type, lineage.record_id)
            if record is None:
                continue
            current = getattr(record, "sign_status", None)
            if current is None:
                # 无 sign_status 字段的 model：不标，但仍递归其下游
                async for _ in self._iter_propagate(
                    lineage.record_type,
                    lineage.record_id,
                    depth=depth + 1,
                    visited=visited,
                ):
                    yield _
                continue
            if current != RecordSignStatus9.STALE:
                record.sign_status = RecordSignStatus9.STALE
                yield record
            async for nested in self._iter_propagate(
                lineage.record_type,
                lineage.record_id,
                depth=depth + 1,
                visited=visited,
            ):
                yield nested

    async def _get_record(self, record_type: str, record_id: uuid.UUID):
        """按 record_type 路由到对应 ORM 模型；未登记返回 None（静默跳过）。

        已删除的 record → session.get 返回 None，传播静默跳过。
        """
        model = REGISTRY.get(record_type)
        if model is None:
            return None
        return await self.session.get(model, record_id)


def _pk(record) -> uuid.UUID:
    """提取 ORM 记录主键值（CIA 引擎内部工具，绕开具体表名耦合）。

    业务：用 sqlalchemy.inspect 读取映射的 PK 列名，再 getattr 取出值；
    避免为 16 张计算表各写一个 pk getter；record 非 ORM 时抛 TypeError。
    """

    from sqlalchemy import inspect as _inspect

    mapper = _inspect(record.__class__)
    if mapper is None:
        raise TypeError(f"cannot inspect mapper for {record.__class__.__name__}")
    val = getattr(record, mapper.primary_key[0].name)
    if not isinstance(val, uuid.UUID):
        raise TypeError(f"record PK must be UUID, got {type(val).__name__}")
    return val


async def mark_stale_then_propagate(
    session: AsyncSession,
    *,
    record_type: str,
    record_id: uuid.UUID,
) -> dict[str, int]:
    """CIA 高层动作：mark + propagate + equipment 联动。

    返回各阶段影响行数。
    """
    engine = CIAEngine(session)
    propagated = await engine.propagate(
        record_type=record_type, record_id=record_id
    )
    equipment = await engine.propagate_to_equipment(
        record_type=record_type, record_id=record_id
    )
    return {"propagated": propagated, "equipment": equipment}


__all__ = [
    "CIAEngine",
    "CIA_TRACKED_TYPES",
    "mark_stale_then_propagate",
]


# 暴露给测试用
_ = Iterable  # 防止 unused warning