"""设备联动清扫（ADR-0025 · 裁决实施批 C · `TODO-238` Task 3）。

## 做什么

ADR-0025 承诺「**设备联动最终一致性窗口 ≤ 5 分钟**」⇒ ⇒ ⇒ 需要一轮**周期性**
的「来源 ↔ 设备」状态对齐 ⇒ ⇒ ⇒ 而此前两个 cron **只调 `scan_stale`**
⇒ ⇒ ⇒ 那个窗口是**空的**（来源变了，设备行不知道）。

⇒ 本模块提供 `sync_equipment_sources(session)` ⇒ 由 **5 分钟兜底 cron**
（`scan_stale_full`）调用 ⇒ ⇒ ⇒ 窗口 ≤ 5 分钟。

## 规则（SPEC P7 §4.3「状态联动」· 批 2 Task 8 改口径 · 裁决 A3-①）

**来源状态 ⇒ 设备进入**相同状态**：

| 来源状态 | 设备动作 | 理由 |
|---|---|---|
| `STALE` | 设备 ⇒ `STALE` | 来源数据已不是当前态 ⇒ 设备数据同样不是 |
| `CHANGE_PENDING` | 设备 **不动** | 批 6 · TODO-341：撤销计划外的 `CHANGE_PENDING → CHANGED` 边；见下 |
| `CHANGED` | 设备 ⇒ `CHANGED` | 「已变更」与「已陈旧」在设备侧**分不开** ⇒ 旧口径的偏差 |
| `OBSOLETE` | 设备 ⇒ `OBSOLETE` + `equipment_status='D'` | 来源作废了、设备还活着 ⇒ 台账继续对外呈现一台**已作废**的设备 |
| `CHECKED` | **不动** | 来源状态**不足以**判定「可以恢复」⇒ 恢复的判据是「**重算哈希不变**」（见下）|

⚠️ `OBSOLETE` 在 9 态机里是**终态** ⇒ ⇒ ⇒ 自动置位**不可逆**
⇒ ⇒ ⇒ 裁决明写「**必须补人工恢复路径**」⇒ ⇒ ⇒ 端点
`POST /equipment-list/{id}/restore`（`RESTORE_FROM_OBSOLETE` ⇒ `CHECKED`）。

## ⚠️ **「自动恢复」不在本模块**（批 2 Task 9 · `TODO-301` ③ · 裁决 A3-①）

裁决：「来源 `STALE` 且**重算哈希不变** ⇒ **联动恢复** `CHECKED`（自动，不走人工）」。

⇒ ⇒ ⇒ 判据是「**哈希不变**」⇒ ⇒ ⇒ **不是**「来源状态 = `CHECKED`」
⇒ ⇒ ⇒ 因此**本清扫**（只看来源状态）**不**做恢复 ⇒ ⇒ ⇒ 否则来源**人工**恢复
时设备会被顺手拉回 `CHECKED` ⇒ ⇒ ⇒ **绕过人工 `STALE` 处置**。

⇒ ⇒ ⇒ 恢复由 **CIA 哈希扫描**触发（`cia_engine._scan_one_class` 的 `STALE`
分支）：来源「重算后与血缘基线一致」⇒ ⇒ ⇒ 来源回 `CHECKED` ⇒ ⇒ ⇒ **设备
跟着**回 `CHECKED`（同一张映射表 `LINK_TRANSITIONS`）⇒ ⇒ ⇒ 判据两侧一致。

## 规则（SPEC P7 §4.3「自动同步」+ SPEC P9 §3.2.5 总开关）

一轮清扫里**顺带**做「自动同步」：来源 `CHECKED` + 模块 `auto_sync=True`
+ 设备行**缺失** ⇒ 自动创建设备行。

⚠️ **只创建、不覆盖** —— `sync_from_source` 的更新路径会把人工处置过的 `STALE`
设备拉回 `CHECKED` ⇒ ⇒ ⇒ 绕过人工 STALE 处置 ⇒ ⇒ ⇒ 已有设备行一律跳过。

⚠️ **总开关只闸「创建」**：SPEC P7 §4.3 把「自动同步」与「状态联动」列成**两行**
⇒ ⇒ ⇒ `equip_list.auto_sync_enabled` 关掉时**不自动创建**，但**状态联动照跑**。

## 查询纪律

- 设备行 **一条** SQL 取回（限 `source_module` ∈ 真相源的 8 个模块）。
- 来源状态走 `get_source_sign_statuses` ⇒ **按模块分组** ⇒ ≤ 8 条查询
  ⇒ ⇒ ⇒ **不许 N+1**。
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.equipment import EquipmentList
from app.schemas.notification import NotificationPayload
from app.services.advisory_lock import acquire_record_lock
from app.services.cia_engine import CIAEngine
from app.services.equip_list.source_modules import (
    SOURCE_MODULE_SPECS,
    get_source_spec,
)
from app.services.equip_list.source_resolver import get_source_sign_statuses
from app.services.equip_list.sync_service import sync_from_source
from app.services.system_setting_service import get_setting_entry

logger = logging.getLogger(__name__)

#: SPEC P9 §3.2.5「是否允许自动同步设备表」的系统参数键（CHECKED 触发同步的总开关）
AUTO_SYNC_SETTING_KEY = "equip_list.auto_sync_enabled"

#: 来源状态 ⇒ **设备进入相同状态**（批 2 Task 8 · `TODO-301` ①② · 裁决 A3-①）
#:
#: ⚠️ **旧口径**是「来源 `STALE` / `CHANGED` ⇒ 设备一律标 `STALE`」
#: ⇒ ⇒ ⇒ 「已变更」与「已陈旧」在设备侧**分不开**⇒ ⇒ ⇒ 改按 SPEC P7 §4.3
#: 「状态联动 ⇒ 设备进入**相同状态**」逐条对应。
SOURCE_TO_DEVICE_STATE: dict[str, str] = {
    RecordSignStatus9.STALE.value: RecordSignStatus9.STALE.value,
    RecordSignStatus9.CHANGED.value: RecordSignStatus9.CHANGED.value,
    RecordSignStatus9.OBSOLETE.value: RecordSignStatus9.OBSOLETE.value,
}

#: 清扫只看这些状态的设备行（批 6 · TODO-340 完整同状态矩阵）。
#:
#: | 设备态 | 为什么在集合里 |
#: |---|---|
#: | `CHECKED` | 主路径：设备是当前态 ⇒ 来源变了要跟随 |
#: | `STALE` | 来源继续变为 `CHANGED` / `OBSOLETE` 时设备要跟随 |
#: | `CHANGE_PENDING` | 存量行（来源曾走 `CHANGE_PENDING`）⇒ 来源 `STALE` / `OBSOLETE` 时仍要跟随；来源 `CHANGED` 无直连边（TODO-341 撤销）|
#: | `CHANGED` | 来源回到 `STALE` / 进 `OBSOLETE` 时设备要跟随 |
#: | `OBSOLETE` | **终态** ⇒ 不在集合里（只能人工 `restore`）|
#: | `DRAFT` / `IN_APPROVAL` / `CHECK_REJECTED` / `REVERSAL_PENDING` | 人工/签审事务态 ⇒ 不自动联动 |
DEVICE_LINKABLE_STATES = frozenset(
    {
        RecordSignStatus9.CHECKED.value,
        RecordSignStatus9.STALE.value,
        RecordSignStatus9.CHANGE_PENDING.value,
        RecordSignStatus9.CHANGED.value,
    }
)


async def sync_equipment_sources(
    session: AsyncSession,
    pending: list[NotificationPayload] | None = None,
) -> dict[str, int]:
    """一轮「来源 ↔ 设备」状态对齐清扫（ADR-0025 的 ≤5 分钟窗口本体）。

    一轮里做**两件事**（SPEC P7 §4.3「设备同步触发规则」把两者列成**两行**）：

    1. **状态联动**：来源状态 ⇒ 设备进入**相同状态**（见文件头规则表）。
    2. **自动同步**：来源 CHECKED + 模块 `auto_sync=True` + 设备行**缺失**
       ⇒ 自动创建设备行（受 `equip_list.auto_sync_enabled` 总开关闸）。

    `pending` = **待推送的通知载荷**收集箱（ADR-0055）⇒ ⇒ ⇒ 传入则与调用方
    共用同一个列表 ⇒ ⇒ ⇒ worker 提交后一次性 `publish`。

    Returns:
        ``{"marked": 被联动到来源同状态的设备数, "sources": 触发联动的来源数,
        "created": 自动创建的设备数}``。
    """
    engine = CIAEngine(session, pending=pending)
    # ⚠️ **清扫必须串行**（评审 I6）：5 分钟一档 ⇒ 一轮超时会与下一轮重叠
    # ⇒ ⇒ ⇒ 两轮同时给同一台设备算「连续失败数」⇒ ⇒ ⇒ 写出**相同 seq** 的两行
    # ⇒ ⇒ ⇒ 连续失败被重复计 ⇒ ⇒ ⇒ 甚至把「已提交 STALE」的过期内存对象
    # 当成失败（假失败）⇒ ⇒ ⇒ 事务级 advisory lock 让两轮排队。
    await acquire_record_lock(
        session, record_table="equip_list_sweep", record_id="global"
    )
    modules = [spec.module for spec in SOURCE_MODULE_SPECS]
    rows = (
        (
            await session.execute(
                select(EquipmentList).where(
                    EquipmentList.source_module.in_(modules),
                    EquipmentList.source_record_id.isnot(None),
                    EquipmentList.sign_status.in_(list(DEVICE_LINKABLE_STATES)),
                )
            )
        )
        .scalars()
        .all()
    )

    marked = 0
    sources = 0
    if rows:
        pairs = {(row.source_module, row.source_record_id) for row in rows}
        statuses = await get_source_sign_statuses(session, pairs)

        by_source: dict[tuple[str, uuid.UUID], list[EquipmentList]] = defaultdict(list)
        for row in rows:
            by_source[(row.source_module, row.source_record_id)].append(row)

        for key, device_rows in by_source.items():
            module, source_id = key
            status = statuses.get(key)
            target = SOURCE_TO_DEVICE_STATE.get(status)
            if target is None:
                # 来源 `CHECKED`（或词表外）⇒ 无联动目标 ⇒ 不动
                continue
            sources += 1
            spec = get_source_spec(module)
            marked += await engine.propagate_equipment_rows(
                rows=device_rows,
                spec=spec,
                record_type=spec.orm_cls.__name__,
                record_id=source_id,
                target_state=target,
            )
        if marked:
            logger.info(
                "设备联动清扫：%d 台设备被联动到来源同状态（%d 个来源）", marked, sources
            )

    created = await _auto_create_devices(session)
    return {"marked": marked, "sources": sources, "created": created}


async def _auto_sync_enabled(session: AsyncSession) -> bool:
    """读 SPEC P9 §3.2.5 的「CHECKED 触发同步总开关」。

    ⚠️ 值是 JSONB ⇒ 可能是 **bool**、**字符串**（"false"/"true"）、数字
    ⇒ ⇒ ⇒ 这里容错收窄成 bool。

    ## ⚠️ **「键不存在」与「显式 null」是两件事**（TODO-307 M7 · 裁决 R3）

    | 情形 | 语义 | 结果 |
    |---|---|---|
    | 键**不存在** | 没人配过 ⇒ SPEC 默认「启用」 | **True** |
    | 键**存在**、值为 **null** | 管理员**显式**关掉了 | **False** |

    ⇒ ⇒ ⇒ 此前用 `get_setting_value(default=True)` ⇒ ⇒ ⇒ 两者都返 `True`
    ⇒ ⇒ ⇒ 管理员在管理页把这个键**显式置空**（= 关）⇒ ⇒ ⇒ 后端**照样自动
    同步** ⇒ ⇒ ⇒ 管理员以为关了 ⇒ ⇒ ⇒ 数据还在被改。
    ⇒ ⇒ ⇒ 管理员的**显式动作**优先于默认值（裁决 R3）⇒ ⇒ ⇒ 读法用
    `get_setting_entry`（**新增** · 不改 `get_setting_value` 的既有语义）。
    """
    exists, raw = await get_setting_entry(session, AUTO_SYNC_SETTING_KEY)
    if not exists:
        return True  # 键不存在 ⇒ SPEC 默认「启用」
    if raw is None:
        return False  # 显式 null ⇒ 管理员显式关闭
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw.strip().lower() not in {"false", "0", "off", "no", ""}
    return bool(raw)


async def _existing_device_keys(
    session: AsyncSession,
    *,
    module: str,
    source_ids: set[uuid.UUID],
    tag_pairs: set[tuple[uuid.UUID, str]],
) -> tuple[set[uuid.UUID], set[tuple[uuid.UUID, str]]]:
    """批量取「已存在的设备键」（**每模块 2 组查询** ⇒ 不许 N+1）。

    ⚠️ **两种键都要查**：`sync_from_source` 的 upsert 键是 `(project_id, tag_number)`
    ⇒ ⇒ ⇒ 只按 `(source_module, source_record_id)` 判「缺失」会漏掉「人工建过
    同位号设备」的情形 ⇒ ⇒ ⇒ 那一次同步会把人工设备行的来源**改写掉**
    ⇒ ⇒ ⇒ **绕过人工处置** ⇒ ⇒ ⇒ 必须两种键都查。

    Returns:
        ``(按 source_record_id 命中的 id 集合, 按 (project_id, tag_number) 命中的键集合)``。
    """
    hit_source_ids: set[uuid.UUID] = set()
    for chunk in _chunks(source_ids):
        stmt = select(EquipmentList.source_record_id).where(
            EquipmentList.source_module == module,
            EquipmentList.source_record_id.in_(chunk),
        )
        hit_source_ids.update(
            row[0] for row in (await session.execute(stmt)).all() if row[0] is not None
        )

    hit_tag_pairs: set[tuple[uuid.UUID, str]] = set()
    for chunk in _chunks(tag_pairs):
        project_ids = {p for p, _ in chunk}
        tag_numbers = {t for _, t in chunk}
        stmt = select(EquipmentList.project_id, EquipmentList.tag_number).where(
            EquipmentList.project_id.in_(project_ids),
            EquipmentList.tag_number.in_(tag_numbers),
        )
        hit_tag_pairs.update(
            (row[0], row[1])
            for row in (await session.execute(stmt)).all()
            if row[1] is not None
        )
    return hit_source_ids, hit_tag_pairs


def _chunks(values: set, size: int = 500) -> list[list]:
    """把集合切成 ≤ `size` 的批（`IN (…)` 的参数个数有上限 ⇒ 别一次塞爆）。"""
    items = list(values)
    return [items[i : i + size] for i in range(0, len(items), size)]


async def _auto_create_devices(session: AsyncSession) -> int:
    """自动同步：来源 CHECKED ⇒ 设备行缺失 ⇒ **创建**（**只创建、不覆盖**）。

    - 模块闸：`SourceModuleSpec.auto_sync`（C-16 甘醇脱水塔 / 明渠 ⇒ 不进）。
    - 总开关闸：`equip_list.auto_sync_enabled`（**只闸创建**，不闸状态联动）。
    - 一条坏数据**不炸整轮** ⇒ 逐行 **savepoint**（`begin_nested`）+ 记日志继续
      ⇒ ⇒ ⇒ 失败的 flush 只回滚**那一行**（评审 I3）⇒ ⇒ ⇒ 其余候选照常创建。
    - `create_only=True` ⇒ 锁内复查到已有行 ⇒ **不动它**（评审 I2）。
    - `commit=False` ⇒ 本函数只 flush ⇒ ⇒ ⇒ 由调用方统一提交（评审 I4）
      ⇒ ⇒ ⇒ 一轮清扫 = 一个事务。
    """
    if not await _auto_sync_enabled(session):
        return 0

    created = 0
    for spec in SOURCE_MODULE_SPECS:
        if not spec.auto_sync:
            continue
        id_col = getattr(spec.orm_cls, spec.id_col)
        disc_cols = [getattr(spec.orm_cls, c) for c in spec.discriminator_cols]
        try:
            stmt = select(
                id_col, spec.orm_cls.project_id, spec.orm_cls.tag_number, *disc_cols
            ).where(spec.orm_cls.sign_status == "CHECKED")
            source_rows = (await session.execute(stmt)).all()
        except Exception:  # pragma: no cover - 读取失败不应炸整轮
            logger.exception("自动同步：读取来源 %s 失败", spec.module)
            continue

        # 无位号 ⇒ `sync_from_source` 建不出设备行（位号是 upsert 键）⇒ 跳过
        candidates = [
            (sid, pid, tag, disc_vals)
            for sid, pid, tag, *disc_vals in source_rows
            if tag
        ]
        if not candidates:
            continue
        hit_ids, hit_tags = await _existing_device_keys(
            session,
            module=spec.module,
            source_ids={c[0] for c in candidates},
            tag_pairs={(c[1], c[2]) for c in candidates},
        )

        for source_id, project_id, tag_number, disc_vals in candidates:
            if source_id in hit_ids or (project_id, tag_number) in hit_tags:
                continue
            try:
                async with session.begin_nested():
                    row = await sync_from_source(
                        source_module=spec.module,
                        source_service=_source_service_for(spec, disc_vals),
                        source_record_id=source_id,
                        db=session,
                        create_only=True,
                        commit=False,
                    )
                if row is not None:
                    created += 1
            except Exception:  # pragma: no cover - 一条坏数据不炸整轮
                logger.exception(
                    "自动同步：创建设备行失败 %s/%s", spec.module, source_id
                )
    if created:
        logger.info("自动同步：创建 %d 台设备行", created)
    return created


def _source_service_for(spec, disc_vals: tuple) -> str:
    """按**判别列**派生写进 ``equipment_list.source_service`` 的服务名。

    ⚠️ SPEC P7 §4.3：「C-08/C-07/C-10 三个 VESSEL 子服务的设备记录共用
    TypeCode 组 D/V/T/R，**由 `source_service` 字段区分**」
    ⇒ ⇒ ⇒ 写模块级通用值（`vessel_service`）等于**把这个字段废掉**
    ⇒ ⇒ ⇒ 命中判别列（sizing 6 列）⇒ 写**专用子服务名**。
    """
    if spec.special_source_service and any(v is not None for v in disc_vals):
        return spec.special_source_service
    return spec.source_service


__all__ = [
    "AUTO_SYNC_SETTING_KEY",
    "DEVICE_LINKABLE_STATES",
    "SOURCE_TO_DEVICE_STATE",
    "sync_equipment_sources",
]
