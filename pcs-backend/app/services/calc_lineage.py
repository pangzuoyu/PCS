"""P4-0-1 统一计算记录收口（ADR-0031）。

三件套：
- RECORD_TYPE_REGISTRY：本仓**结果表模型的清单**（见下方「它是什么 / 不是什么」）
- compute_record_hash：数值规范化 6 位有效数字后 sha256 截断 16 hex
- finalize_calc_record：计算记录唯一收口（record_hash + DataLineage 血缘）

审计列护栏：stale_resolution_path / hash_changed / changed_fields 只经本模块
（或 CIA 引擎后续批次）写，业务模块禁止直写——本批次只实现 hash 写入。

## RECORD_TYPE_REGISTRY 是什么 / 不是什么（2026-10-20 裁决，TODO-058）

**是**：本仓有哪些结果表模型的**表枚举**。
**不是**：① `finalize_calc_record` 的支持清单 —— 那段逻辑是**鸭子类型**的，
本注册表从未驱动过它（TODO-048）；② 「可参与 9 态工作流的能力清单」。

第 ② 点曾被当成事实用掉：P9A 终审发现把本注册表的键当 `{module}` 参数化
会撞上列不齐的表（`CostEstResult` / `TwoPhaseResult` /
`ProjectCalculationStandardProfile` 各缺 24~25 个 `RecordMixin` 列），
一度全返 500。**能力判定已移到 `app/services/record_capabilities.py`**
——它是从 `RecordMixin` 推导的**谓词**，不是人工维护的清单，因此不会漂移。

⇒ 要判断「这条记录能不能走工作流」，用
`record_capabilities.supports_state_workflow(model)`，**不要**自己遍历本注册表。
"""

from __future__ import annotations

import asyncio
import hashlib
import json as _json
import logging
import math
import uuid

from sqlalchemy import Float, event, select
from sqlalchemy import inspect as _inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.base import LoaderCallableStatus

from app.core.enums import RecordSignStatus9
from app.models.bedd import BeddRevision
from app.models.calc import (
    Api14eErosionResult,
    Api14ePipeChainResult,
    Api14ePipeSizeResult,
    Api14ePressureDropResult,
    Api2000EmergencyResult,
    Api2000NormalVentingResult,
    Api2000WettedAreaResult,
    As1210OverpressureResult,
    As2360LimitResult,
    As2360SizingResult,
    BeggsBrillHoldupResult,
    BreathingValveResult,
    ColumnSizingResult,
    CoolingTowerResult,
    CostEstResult,
    CunliffeSlugCatcherResult,
    CvResult,
    EatonHoldupResult,
    FiltrationResult,
    FlareSystemResult,
    FlashResult,
    HeatResult,
    HeatingValueResult,
    LineSizingResult,
    LinkedLineSizingResult,
    MixerResult,
    OpenChannelResult,
    PipeNetworkResult,
    PipingResult,
    PsvResult,
    PsychroResult,
    PumpResult,
    ReliefResult,
    RestrictionHemResult,
    RestrictionResult,
    SalamaVenkateshErosionResult,
    SurgePressureResult,
    SepEquipResult,
    ThermosiphonCirculationResult,
    ThreePhaseSeparatorResult,
    TowerCurveResult,
    TwoPhaseResult,
    VesselResult,
    WallThicknessSeamlessResult,
    WallThicknessWeldedResult,
)
from app.models.pms import PmsItem
from app.models.psv_standards import ProjectCalculationStandardProfile
from app.models.util import UtilityEnergySummary, UtilityHeatExchange
from app.services.lineage import LineageTracker, _compute_hash
from app.services.lineage_extension import attach_lineage_d45

logger = logging.getLogger(__name__)

_PUBLISH_QUEUE_KEY = "calc_lineage_pending_notifications"
_PUBLISH_HOOK_KEY = "calc_lineage_publish_hook_installed"


async def _publish_queued_notifications(payloads: list) -> None:
    """提交后推送收口；推送失败只记日志，不影响已提交业务。"""
    from app.services.notifications.notify import publish

    try:
        await publish(payloads)
    except Exception:  # noqa: BLE001 - ADR-0055：推送失败不得回滚业务
        logger.exception("finalize_calc_record 提交后推送通知失败")


def _queue_publish_after_commit(db: AsyncSession, payloads: list) -> None:
    """批 R1 · #26：把自动恢复产生的通知挂到当前 session 的 after_commit。"""
    if not payloads:
        return
    sync = db.sync_session
    queued = sync.info.setdefault(_PUBLISH_QUEUE_KEY, [])
    queued.extend(payloads)
    if sync.info.get(_PUBLISH_HOOK_KEY):
        return
    sync.info[_PUBLISH_HOOK_KEY] = True

    @event.listens_for(sync, "after_commit")
    def _after_commit(session) -> None:  # pragma: no cover - 事件回调
        pending = session.info.pop(_PUBLISH_QUEUE_KEY, [])
        if not pending:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.warning("无运行中的事件循环，丢弃 %d 条待推送通知", len(pending))
            return
        loop.create_task(_publish_queued_notifications(pending))

    @event.listens_for(sync, "after_rollback")
    def _after_rollback(session) -> None:  # pragma: no cover - 事件回调
        session.info.pop(_PUBLISH_QUEUE_KEY, None)

# P4-TASK0 RECORD_TYPE_REGISTRY 完整化（ADR-0031 残余）：
# P4 批 0 占位 4 类 + TwoPhaseResult（P4-2-4 新增两相结果表）。
# P5-0-1a 扩展 3 类：ReliefResult / ColumnSizingResult / MixerResult
# （SUP-008 §8.3.2/§8.3.3/§8.3.5 + P5-OPEN-005 5 类 → 8 类）。
# P5-0-5 Task 24 扩展 1 类：ProjectCalculationStandardProfile（SUP-P5-PSV-001 §3.1） → 9 类
# P5-0-2 Task 2 扩展 1 类：HeatResult（ADR-0027 V1.0 决策 2，修正 P4 遗漏）→ 10 类
# P5-1-4 扩展 1 类：VesselResult（ADR-0032 V1.1 决策 6）→ 11 类
# P5-2-4 扩展 1 类：SepEquipResult（SEP_EQUIP 旋风/丝网/重力等）→ 12 类
# P6-1 Task 7 扩展 2 类：CvResult / RestrictionResult（SPEC §3.2.1.6/§3.2.2.6 + DICT V3.3）→ 14 类
# P6-2 Task 18 扩展 3 类：FlareSystemResult / CoolingTowerResult / PsychroResult
# （SPEC §3.2.3/§3.2.4/§3.2.5 + PCS-DICT-005/007）→ 17 类
# P6-3 Task 30 扩展 3 类：OpenChannelResult / FiltrationResult / CostEstResult
# （SPEC §3.2.6/§3.2.7/§3.2.8）→ 20 类
# Stream 不登记（Stream 是物流不是计算记录）。
#
# ⚠️ **这不是「finalize 支持哪些类型」的清单**（TODO-048 · 2026-12-01 补）：
# 它只是「**record_type 字符串 → ORM 类**」的映射（血缘 Tab / 守卫按名字找类）。
# `finalize_calc_record` **从不查它**（靠鸭子类型 `record.record_hash = ...`）。
# ⇒ 在注册表里 **≠** 能 finalize：例如 `CostEstResult` 在表里，
# 但它**没有** `record_hash` 列 ⇒ 调用会抛 `AttributeError`。
# 后续扩展：
#   P5-0-1b T1 已登记 ThermosiphonCirculationResult（SUP-010 §3.5）→ 21 类
#   P5-0-1b T2-T5（3 蒸汽表）后 +3 = 24 类（Q4 约束 3 修订：原 13 → 14 因
#   +HeatResult +VesselResult，14 → 16 因 +CvResult +RestrictionResult →
#   17 因 +3 P6-2 → 20 因 +3 P6-3）
RECORD_TYPE_REGISTRY: dict[str, type] = {
    "PipingResult": PipingResult,
    "PumpResult": PumpResult,
    "FlashResult": FlashResult,
    "PipeNetworkResult": PipeNetworkResult,
    "TwoPhaseResult": TwoPhaseResult,
    # P5-0-1a 新增（2026-09-16）
    "ReliefResult": ReliefResult,
    "ColumnSizingResult": ColumnSizingResult,
    "MixerResult": MixerResult,
    # P5-0-5 Task 24 新增（2026-09-16，SUP-P5-PSV-001 §3.1）
    "ProjectCalculationStandardProfile": ProjectCalculationStandardProfile,
    # P5-0-2 Task 2 新增（2026-09-17，ADR-0027 V1.0 决策 2，修正 P4 遗漏）
    "HeatResult": HeatResult,
    # P5-1-4 新增（2026-09-17，ADR-0032 V1.1 决策 6）
    "VesselResult": VesselResult,
    # P5-2-4 新增（2026-09-17，SEP_EQUIP 旋风/丝网/重力/叶片/纤维）
    "SepEquipResult": SepEquipResult,
    # P6-1 Task 7 新增（2026-09-19，SPEC §3.2.1.6/§3.2.2.6 + DICT V3.3）
    "CvResult": CvResult,
    "RestrictionResult": RestrictionResult,
    # P6-2 Task 18 新增（2026-09-24，SPEC §3.2.3/§3.2.4/§3.2.5 + PCS-DICT-005/007）
    # ⚠️ 键 = **类名**（TODO-055 · 2026-12-12）—— 写库那一侧写的是
    #    `record.__class__.__name__` ⇒ ⇒ ⇒ 键必须与之逐字同形。
    "FlareSystemResult": FlareSystemResult,
    "CoolingTowerResult": CoolingTowerResult,
    "PsychroResult": PsychroResult,
    # P6-3 Task 30 新增（2026-09-25，SPEC §3.2.6/§3.2.7/§3.2.8）
    "OpenChannelResult": OpenChannelResult,
    "FiltrationResult": FiltrationResult,
    "CostEstResult": CostEstResult,
    # P5-0-1b T1 新增（2026-09-30，SUP-010 §3.5 热虹吸循环安装高度）
    "ThermosiphonCirculationResult": ThermosiphonCirculationResult,
    # P10-H · T2 新增（2026-11-23，TODO-195）：PMS 管道材料规格
    # ⇒ ⇒ 继承 RecordMixin ⇒ ⇒ 直接吃 9 态工作流（送审 / 审批 / 作废）。
    "PmsItem": PmsItem,
    "BeddRevision": BeddRevision,
    "HeatingValueResult": HeatingValueResult,
    # 批 2 Task 10 · `TODO-307` M8：PSV 选型结果（8 个来源模块里**唯一**
    # 此前**没**登记的）⇒ ⇒ ⇒ 缺它 ⇒ ⇒ ⇒ `change-impact` 的 `_load_record`
    # ⇒ ⇒ ⇒ 按类名找不到模型 ⇒ ⇒ ⇒ PSV 的 STALE 记录在 `confirm` /
    # ⇒ ⇒ ⇒ `manual-adjust` 两个端点上**根本进不去**。
    # ⚠️ 其余 7 个来源模块（PUMP / VESSEL / HEAT / CV / COOL_TOWER /
    #    PSYCHRO / OPEN_CHANNEL）此前**已**在表里 ⇒ ⇒ ⇒ 只补缺的那一个。
    "PsvResult": PsvResult,
    # 公用工程校审批：冷却水 / 综合能耗记录接入通用 9 态工作流
    "UtilityHeatExchange": UtilityHeatExchange,
    "UtilityEnergySummary": UtilityEnergySummary,
    # 批 A · PSV 四个服务（5 个入口 · 5 张结果表）
    "BreathingValveResult": BreathingValveResult,
    "Api2000NormalVentingResult": Api2000NormalVentingResult,
    "Api2000WettedAreaResult": Api2000WettedAreaResult,
    "Api2000EmergencyResult": Api2000EmergencyResult,
    "As1210OverpressureResult": As1210OverpressureResult,
    # 批 B · pipe 六个模块（12 入口 · 12 张结果表）
    "LineSizingResult": LineSizingResult,
    "LinkedLineSizingResult": LinkedLineSizingResult,
    "EatonHoldupResult": EatonHoldupResult,
    "CunliffeSlugCatcherResult": CunliffeSlugCatcherResult,
    "Api14eErosionResult": Api14eErosionResult,
    "Api14ePressureDropResult": Api14ePressureDropResult,
    "SalamaVenkateshErosionResult": SalamaVenkateshErosionResult,
    "Api14ePipeSizeResult": Api14ePipeSizeResult,
    "Api14ePipeChainResult": Api14ePipeChainResult,
    "BeggsBrillHoldupResult": BeggsBrillHoldupResult,
    "WallThicknessSeamlessResult": WallThicknessSeamlessResult,
    "WallThicknessWeldedResult": WallThicknessWeldedResult,
    # 批 C · 其余五个模块（6 入口 · 6 张结果表）
    "SurgePressureResult": SurgePressureResult,
    "ThreePhaseSeparatorResult": ThreePhaseSeparatorResult,
    "As2360LimitResult": As2360LimitResult,
    "As2360SizingResult": As2360SizingResult,
    "RestrictionHemResult": RestrictionHemResult,
    "TowerCurveResult": TowerCurveResult,
}

# record_hash 截断长度（16 hex = 64 bit，与 cia_engine._CONTENT_HASH_PREFIX 一致）
_HASH_PREFIX = 16

# 数值规范化有效数字位数（mixins.record_hash 注释契约）
_SIG_DIGITS = 6

# hash 输入排除列：保证 compute_record_hash 幂等
# - record_hash：自身，重复 finalize 会随上次 hash 漂移
# - created_at / created_by / updated_at / updated_by：生命周期列，由 DB / ORM
#   副作用写入，不参与业务内容指纹
_EXCLUDED_KEYS: frozenset[str] = frozenset({
    "record_hash",
    "hash_snapshot",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
})


def _round_sig(value: float) -> float:
    """浮点 → 6 位有效数字（%g 四舍五入语义；0 / 非有限值原样返回）。"""
    if value == 0 or not math.isfinite(value):
        return value
    return float(f"{value:.{_SIG_DIGITS}g}")


def compute_record_hash(record) -> str:
    """record 数值规范化哈希：Float 列 round 到 6 位有效数字后序列化，
    sha256 截断 16 hex。

    幂等：排除 record_hash 自身与生命周期列（created_at/created_by/updated_at
    /updated_by），同 record 重复调用结果一致——CIA hash_changed 语义依赖此
    性质（CIA 引擎后续批次复用）。

    读取顺序：state.dict → committed_state（与 lineage._compute_hash 同约束：
    禁止 getattr fallback，防 expire 后 async lazy-load 抛 MissingGreenlet）。

    ⚠️ **待 flush 的对象（transient）**：`committed_state` 里存的是
    `LoaderCallableStatus.NO_VALUE` 哨兵（**不是 None**）⇒ 必须归一化成
    None，否则显式置 None 的 Float 列会被当成数字去 round ⇒ TypeError
    （P9A-4 D0 实测暴露的既有缺陷）。

    ⚠️ **必须在 flush 之后调用**：Python 侧默认值（`record_hash=""` /
    `approval_depth=1` 等）在 flush 时才落进 `state.dict` ⇒ flush 前算出来的
    哈希覆盖的列集合与落库的不一致。
    """
    state = _inspect(record)
    committed = state.committed_state or {}
    payload: dict = {}
    for col in record.__table__.columns:
        if col.primary_key:
            continue
        if col.key in _EXCLUDED_KEYS:
            continue
        v = state.dict.get(col.key)
        if v is None:
            v = committed.get(col.key)
        if v is LoaderCallableStatus.NO_VALUE:
            v = None
        if v is not None and isinstance(col.type, Float):
            v = _round_sig(v)
        payload[col.key] = v
    raw = _json.dumps(payload, default=str, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:_HASH_PREFIX]


#: 计算内容哈希排除的列：生命周期/审计列 + 工作流/签审列。
#:
#: 用于「重算结果是否与旧基线内容相同」（TODO-342/343）：新行与旧行的
#: 状态、签审、时间戳天然不同，**只有业务数据列**可比。
_CONTENT_HASH_EXCLUDED_KEYS: frozenset[str] = _EXCLUDED_KEYS | frozenset({
    "sign_status",
    "approval_step",
    "approval_depth",
    "approval_role",
    "approval_chain_snapshot",
    "locked_by_deliverable",
    "change_pending_since",
    "change_resolved_by",
    "change_resolved_at",
    "change_abandoned_at",
    "change_abandoned_reason",
    "obsoleted_reason",
    "obsoleted_by",
    "obsoleted_at",
    "obsoleted_via_deliverable_id",
    "reversal_requested_at",
    "reversal_requested_by",
    "reversal_reason",
    "reversal_approved_by",
    "reversal_approved_at",
    "stale_resolution_path",
    "hash_changed",
    "changed_fields",
})


def compute_content_hash(record) -> str:
    """业务数据内容哈希（排除主键、生命周期列、工作流/签审列）。

    与 `compute_record_hash` 同口径：Float 6 位有效数字规范化；读取顺序
    state.dict → committed_state（禁 getattr fallback）。用于「重算前后
    内容是否相同」的自动恢复判据（TODO-343 A 口径）。
    """
    state = _inspect(record)
    committed = state.committed_state or {}
    payload: dict = {}
    for col in record.__table__.columns:
        if col.primary_key or col.key in _CONTENT_HASH_EXCLUDED_KEYS:
            continue
        v = state.dict.get(col.key)
        if v is None:
            v = committed.get(col.key)
        if v is LoaderCallableStatus.NO_VALUE:
            v = None
        if v is not None and isinstance(col.type, Float):
            v = _round_sig(v)
        payload[col.key] = v
    raw = _json.dumps(payload, default=str, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def stamp_hash_snapshot(record) -> None:
    """把当前内容哈希写入 `hash_snapshot`（无血缘模块的 CIA 扫描基线 · TODO-336）.

    只对带 `hash_snapshot` 列的表生效（其余表静默跳过）。内容哈希已排除
    `hash_snapshot` 自身 ⇒ 重复调用结果一致。
    """
    if "hash_snapshot" in record.__table__.columns:
        record.hash_snapshot = compute_content_hash(record)


def apply_record_hash(records) -> int:
    """按**当前内存内容**重算并写入 record_hash（幂等）。返回处理行数。

    幂等性来自 `compute_record_hash` 排除 record_hash 自身
    （`_EXCLUDED_KEYS`）⇒ 同一份内容重算多少次都是同一个值。

    ⚠️ 调用点纪律（P9A-4 D0 裁决 R5）：只在**业务字段编辑路径**调用。
    状态流转（sign_status / approval_step）**不得**触发重算 ——
    `compute_record_hash` 的排除集里**没有**工作流状态列 ⇒ 重算会把
    状态流转变成 hash 变化 ⇒ 客户端手里的基线失效 ⇒ 假 409。
    """
    n = 0
    for record in records:
        record.record_hash = compute_record_hash(record)
        n += 1
    return n


async def backfill_record_hash(session: AsyncSession, model: type) -> int:
    """把 model **全部行**的 record_hash 按当前内容重算（幂等）。返回处理行数。

    用途：给「后补列」的结果表回填并发令牌（ADR-0048 §⑥）。
    不回填 ⇒ 该表永远 `record_hash == ""` ⇒ 退化阶梯只能走 no_baseline
    ⇒ 等于没有并发保护。
    """
    rows = (await session.execute(select(model))).scalars().all()
    n = apply_record_hash(rows)
    await session.flush()
    return n


def _require_record_hash_column(record) -> None:
    """显式校验：模型必须带 record_hash 列，否则无法收口。

    ⚠️ 为什么要显式校验（TODO-048）：`finalize_calc_record` 原先是**鸭子类型**
    —— 缺列时抛 `AttributeError: 'X' object has no attribute 'record_hash'`，
    读报错的人猜不到「这个模型不支持收口」。而 `cost_est_persist_service.py`
    当年正是靠**一条注释**说明「本表不调用 finalize_calc_record（会因
    record_hash 列缺失抛 AttributeError）」—— **防线是注释不是代码**。

    ⇒ 缺列时抛带模型名的 TypeError，把「为什么不能收口」写在脸上。
    """
    try:
        mapper = _inspect(type(record))
    except Exception:  # noqa: BLE001 - 非 mapped 类一律判为「无此列」
        mapper = None
    cols = set(mapper.columns.keys()) if mapper is not None else set()
    if "record_hash" not in cols:
        raise TypeError(
            f"{type(record).__name__} 缺少 record_hash 列，无法收口 —— "
            "可编辑的结果表必须带并发令牌（ADR-0048 §⑥）"
        )


async def finalize_calc_record(
    db: AsyncSession,
    record,
    *,
    source_stream_ids: list[uuid.UUID],
    formula_version: str,
    pending_notifications: list | None = None,
) -> list:
    """计算记录统一收口（P4 批 0 唯一入口，ADR-0031）。

    做三件事：
    1. record.record_hash = compute_record_hash(record)
       （Float 列 6 位有效数字规范化 → sha256 截断 16 hex）；
    2. DataLineage 血缘：每个 source stream → record 一条（source="CALC"，
       source_ref_type="Stream"，change_diff 含 formula_version / record_hash /
       hash——hash 为全量列哈希，保持 CIA 扫描比对基准兼容）；
    3. 审计列（stale_resolution_path / hash_changed / changed_fields）只经本
       函数与 CIA 引擎写；本批次仅提供列，hash_changed / changed_fields 由
       CIA 引擎后续批次使用。

    事务：本函数 **不 commit**（flush 由 LineageTracker 内部完成），
    提交由调用方控制——一个计算批次一个事务。
    """
    tracker = LineageTracker(db)
    _require_record_hash_column(record)
    await db.flush()
    # 旧基线（重算前）必须在写新血缘之前捕获 —— TODO-343 A 口径
    was_stale = getattr(record, "sign_status", None) == RecordSignStatus9.STALE
    prior_content_hash = (
        await _prior_baseline_content_hash(db, record) if was_stale else None
    )
    record.record_hash = compute_record_hash(record)
    content_hash = compute_content_hash(record)
    if "hash_snapshot" in record.__table__.columns:
        # TODO-336：无血缘模块（COOL_TOWER / PSYCHRO / OPEN_CHANNEL）的扫描基线
        record.hash_snapshot = content_hash
    for sid in source_stream_ids:
        entry = await tracker.track(
            record=record,
            source="CALC",
            change_summary=f"calc finalize (formula_version={formula_version})",
            change_diff={
                "hash": _compute_hash(record),
                "record_hash": record.record_hash,
                "content_hash": content_hash,
                "formula_version": formula_version,
            },
            source_ref_type="Stream",
            source_ref_id=sid,
        )
        # P4-TASK0 D4/D5 扩展（ADR-0031 残余）：DataLineage 4 列增量写入。
        # 既有契约（hash + 血缘结构）不变；仅在 track 后追加元数据。
        attach_lineage_d45(entry, record=record, formula_version=formula_version)
    # TODO-342：追加式重算 —— 新行落库时用新内容哈希与旧 STALE 记录的旧基线
    # 比对；相同则恢复旧记录（不同则保持 STALE）。仅带签审状态的记录参与。
    auto_publish = pending_notifications is None
    pending: list = [] if pending_notifications is None else pending_notifications
    if "sign_status" in record.__table__.columns:
        await _recover_stale_after_recalc(
            db,
            record=record,
            content_hash=content_hash,
            prior_content_hash=prior_content_hash if was_stale else None,
            pending_notifications=pending,
        )
    if auto_publish and pending:
        _queue_publish_after_commit(db, pending)
    return pending


async def _prior_baseline_content_hash(db: AsyncSession, record) -> str | None:
    """取某记录重算前最近一条带 hash 基线里的 content_hash（无 ⇒ None）。"""
    from app.services.lineage import _record_pk

    baselines = await LineageTracker(db).latest_baseline_many(
        record_type=record.__class__.__name__,
        record_ids=[_record_pk(record)],
    )
    ln = baselines.get(_record_pk(record))
    if ln is None:
        return None
    diff = ln.change_diff_json or {}
    if not isinstance(diff, dict):
        return None
    value = diff.get("content_hash")
    return value if isinstance(value, str) and value else None


def _external_baseline_content_hash(candidate, baseline_row) -> str | None:
    if baseline_row is not None:
        diff = baseline_row.change_diff_json or {}
        if isinstance(diff, dict):
            value = diff.get("content_hash")
            if isinstance(value, str) and value:
                return value
    return compute_content_hash(candidate)


def _logical_key(record) -> tuple[uuid.UUID, str, str] | None:
    """(project_id, 列名, 值) —— 同一逻辑记录的跨行匹配键（位号 / line_no）。"""
    project_id = getattr(record, "project_id", None)
    if project_id is None:
        return None
    for col in ("tag_number", "line_no"):
        if col in record.__table__.columns:
            value = getattr(record, col, None)
            if value:
                return project_id, col, str(value)
    return None


async def _recover_stale_after_recalc(
    db: AsyncSession,
    *,
    record,
    content_hash: str,
    prior_content_hash: str | None,
    pending_notifications: list | None = None,
) -> int:
    """新计算结果落库后比对旧 STALE 记录旧基线；命中则恢复旧记录（TODO-342/343）。"""
    from app.services.lineage import _record_pk

    recovered = 0
    model = record.__class__
    pk = _record_pk(record)
    pending = pending_notifications if pending_notifications is not None else []

    if prior_content_hash is not None and prior_content_hash == content_hash:
        recovered += await _auto_recover_old(db, record, pending)
    elif prior_content_hash is not None and prior_content_hash != content_hash:
        # 原地重算且内容变了 ⇒ 保持 STALE 等人工校核
        pass

    key = _logical_key(record)
    if key is None:
        return recovered
    project_id, col_name, value = key
    col = getattr(model, col_name)
    pk_col = getattr(model, _primary_key_name(model))
    rows = (
        (
            await db.execute(
                select(model).where(
                    model.project_id == project_id,
                    col == value,
                    model.sign_status == RecordSignStatus9.STALE,
                    pk_col != pk,
                )
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return recovered
    baselines = await LineageTracker(db).latest_baseline_many(
        record_type=model.__name__, record_ids=[_record_pk(r) for r in rows]
    )
    for candidate in rows:
        old_hash = _external_baseline_content_hash(
            candidate, baselines.get(_record_pk(candidate))
        )
        if old_hash is not None and old_hash == content_hash:
            recovered += await _auto_recover_old(db, candidate, pending)
    return recovered


def _primary_key_name(model: type) -> str:
    mapper = _inspect(model)
    return mapper.primary_key[0].name


async def _auto_recover_old(
    db: AsyncSession, candidate, pending_notifications: list | None = None
) -> int:
    """经 CIAEngine 既有自动恢复路径恢复旧 STALE 记录（含设备联动）。"""
    from app.services.cia_engine import CIAEngine  # lazy: 防循环 import

    engine = CIAEngine(
        db, pending=pending_notifications if pending_notifications is not None else []
    )
    ok = await engine._auto_recover(candidate, candidate.__class__)
    return 1 if ok else 0


__all__ = [
    "RECORD_TYPE_REGISTRY",
    "apply_record_hash",
    "backfill_record_hash",
    "compute_record_hash",
    "compute_content_hash",
    "stamp_hash_snapshot",
    "finalize_calc_record",
]
