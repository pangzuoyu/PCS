"""CIA 变更影响分析引擎（Sprint 3）。

职责：
- 扫描 records 表：当前 record_hash 与 data_lineage 最新 hash 比对
- 不匹配 → 标记 STALE（仅 CHECKED/CHANGED 状态）
- 链式传播：上游 STALE → 下游 STALE
- 设备联动（ADR-0025）：来源 record STALE → 关联 equipment STALE

实现约束：MVP 阶段只扫描 PipingResult 表；FLASH 通过血统矩阵判定，不在 CIA 扫描范围。

FMT-OPEN-02 扩展：propagate_from_source 新增 pipe_code_template 分支：
上游 pipe_code_template 发布后，扫描下游 fork 出的 PUBLISHED ProjectPipeCodeConfig
（5 态机，无 sign_status 字段），按 snapshot_json 与新 format_definition_json 的
SHA-256 短前缀比对，发散者 → OBSOLETE。
"""

from __future__ import annotations

import hashlib
import json as _json
import uuid
from collections.abc import Iterable, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    ActualDataStatus,
    AuditAction,
    RecordSignStatus9,
    StateTransition,
)
from app.models.calc import PipingResult
from app.models.config_domain import ConfigAsset, ConfigVersion
from app.models.equipment import EquipmentList
from app.models.system import DataLineage
from app.services.audit_service import AuditService
from app.services.events import emit_event, has_listener, register_listener
from app.services.lineage import LineageTracker, _compute_hash
from app.services.state_machine import InvalidTransition, RoleForbidden, StateMachineService

# MVP 阶段纳入 CIA 扫描的 record 类型
CIA_TRACKED_TYPES: tuple[str, ...] = ("PipingResult",)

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


register_listener(CIA_MARK_STALE, _mark_stale_via_fsm)


class CIAEngine:
    """变更影响分析引擎（Sprint 3，扫描 + 标记 STALE）。

    业务：遍历业务结果表（如 PipingResult），比较当前 record_hash 与
    data_lineage 表最新 hash；不匹配 → 标记 STALE（仅限 CHECKED/CHANGED 状态）。
    MAX_DEPTH=8 防递归过深；返回受影响行数。
    """

    MAX_DEPTH = 8

    def __init__(self, session: AsyncSession):
        """构造 CIAEngine（注入 session + LineageTracker；状态机经事件触发）。"""
        self.session = session
        self.tracker = LineageTracker(session)
        # 注: 不再持有 StateMachineService —— STALE 转移经 emit_event 触发,
        # 由模块级 `_mark_stale_via_fsm` listener 执行 (D4 4A)。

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

    async def scan_stale(self, *, project_id: uuid.UUID | None = None) -> int:
        """扫描 + 标记 STALE；返回影响行数。"""
        stale_count = 0
        for cls in (PipingResult,):
            stale_count += await self._scan_one_class(cls, project_id=project_id)
        await self.session.flush()
        return stale_count

    async def _scan_one_class(
        self,
        cls: type[PipingResult],
        *,
        project_id: uuid.UUID | None,
    ) -> int:
        """扫描一个 record 表：current hash vs latest lineage hash。"""
        rows: Sequence[PipingResult] = (
            (
                await self.session.execute(
                    select(cls).where(
                        cls.sign_status.in_(
                            [RecordSignStatus9.CHECKED, RecordSignStatus9.CHANGED]
                        )
                    )
                )
            )
            .scalars()
            .all()
        )
        marked = 0
        for r in rows:
            if project_id is not None and getattr(r, "project_id", None) != project_id:
                continue
            current_hash = _compute_hash(r)
            latest = await self.tracker.latest(
                record_type=cls.__name__,
                record_id=_pk(r),
            )
            if latest is None:
                continue
            latest_diff = latest.change_diff_json or {}
            baseline = latest_diff.get("hash") if isinstance(latest_diff, dict) else None
            if baseline is None or baseline == current_hash:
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
            marked += 1
        return marked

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
        scan_attempts: int = 0,
    ) -> int:
        """ADR-0025：来源 STALE → 关联 equipment STALE。

        scan_attempts >= 3：actual_data_status=NEED_RECALC + 写 audit（CIA_NOTIFIED/SCAN_FAILED）
        scan_attempts <  3：状态机 MARK_STALE

        MVP 简化：EquipmentList.source_module='PIPING' AND source_record_id == pipe_id。
        """
        if record_type != "PipingResult":
            return 0
        rec = (
            await self.session.execute(
                select(PipingResult).where(PipingResult.pipe_id == record_id)
            )
        ).scalar_one_or_none()
        if rec is None:
            return 0
        matches: Sequence[EquipmentList] = (
            (
                await self.session.execute(
                    select(EquipmentList).where(
                        EquipmentList.source_module == "PIPING",
                        EquipmentList.source_record_id == rec.pipe_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        marked = 0
        audit = AuditService(self.session)
        for eq in matches:
            try:
                if scan_attempts >= 3:
                    eq.actual_data_status = ActualDataStatus.NEED_RECALC.value
                    await audit.write(
                        action=AuditAction.CIA_NOTIFIED,
                        resource_type="equipment_list",
                        resource_id=eq.equipment_id,
                        user_id=None,
                        detail={
                            "reason": "SCAN_FAILED",
                            "source_record_type": record_type,
                            "source_record_id": str(record_id),
                            "scan_attempts": scan_attempts,
                        },
                    )
                else:
                    async with self.session.begin_nested():
                        await self._mark_stale(
                            eq, f"ADR-0025: source pipe {rec.line_no} STALE"
                        )
                    if not has_listener(CIA_MARK_STALE):
                        # 无 listener = FSM 转移没发生（审查 #28）。此时不能计入
                        # 「已标记 N 台」—— 那是操作者判断隔离了多少陈旧数据的唯一
                        # 依据，错了没有任何其他提示。注意这不能一刀切：replaces_design
                        # 等 claim-only 事件无 listener 属正常，见 CLAIM_ONLY_EVENTS。
                        continue
                marked += 1
            except Exception:
                continue
        await self.session.flush()
        return marked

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
        return await self._propagate_from_lineage(source_type, source_id)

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