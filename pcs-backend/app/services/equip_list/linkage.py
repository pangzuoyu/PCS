"""设备联动清扫（ADR-0025 · 裁决实施批 C · `TODO-238` Task 3）。

## 做什么

ADR-0025 承诺「**设备联动最终一致性窗口 ≤ 5 分钟**」⇒ ⇒ ⇒ 需要一轮**周期性**
的「来源 ↔ 设备」状态对齐 ⇒ ⇒ ⇒ 而此前两个 cron **只调 `scan_stale`**
⇒ ⇒ ⇒ 那个窗口是**空的**（来源变了，设备行不知道）。

⇒ 本模块提供 `sync_equipment_sources(session)` ⇒ 由 **5 分钟兜底 cron**
（`scan_stale_full`）调用 ⇒ ⇒ ⇒ 窗口 ≤ 5 分钟。

## 规则（SPEC P7 §4.3「状态联动」）

| 来源状态 | 设备动作 | 理由 |
|---|---|---|
| `STALE` / `CHANGED` | 设备 `CHECKED` ⇒ 标 `STALE` | 来源数据已不是当前态 ⇒ 设备数据同样不是 |
| `CHANGE_PENDING` | **不动** | 设备数据仍与来源一致 ⇒ 前端「同步中」标记**正确显示** |
| `OBSOLETE` | **不动** | FSM 里 `OBSOLETE` 是**终态** ⇒ 自动置位**不可逆** ⇒ 登记 TODO |
| `CHECKED` | **不动** | 联动**不自动恢复** ⇒ ADR-0025「按**正常状态机路径**自然回到」 |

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
from app.services.cia_engine import CIAEngine
from app.services.equip_list.source_modules import (
    SOURCE_MODULE_SPECS,
    get_source_spec,
)
from app.services.equip_list.source_resolver import get_source_sign_statuses

logger = logging.getLogger(__name__)

#: 来源落在这些状态 ⇒ 设备该被联动（来源的数据已不是当前态）
SOURCE_STALE_STATES = frozenset(
    {RecordSignStatus9.STALE.value, RecordSignStatus9.CHANGED.value}
)

#: 清扫只看这些状态的设备行（SPEC P7 §4.3 的动作列：「设备 CHECKED ⇒ MARK_STALE」）
DEVICE_LINKABLE_STATES = frozenset({RecordSignStatus9.CHECKED.value})


async def sync_equipment_sources(session: AsyncSession) -> dict[str, int]:
    """一轮「来源 ↔ 设备」状态对齐清扫（ADR-0025 的 ≤5 分钟窗口本体）。

    Returns:
        ``{"marked": 被标 STALE 的设备数, "sources": 触发联动的来源数}``。
    """
    engine = CIAEngine(session)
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
    if not rows:
        return {"marked": 0, "sources": 0}

    pairs = {(row.source_module, row.source_record_id) for row in rows}
    statuses = await get_source_sign_statuses(session, pairs)

    by_source: dict[tuple[str, uuid.UUID], list[EquipmentList]] = defaultdict(list)
    for row in rows:
        by_source[(row.source_module, row.source_record_id)].append(row)

    marked = 0
    sources = 0
    for key, device_rows in by_source.items():
        module, source_id = key
        status = statuses.get(key)
        if status not in SOURCE_STALE_STATES:
            continue
        sources += 1
        spec = get_source_spec(module)
        marked += await engine.propagate_equipment_rows(
            rows=device_rows,
            spec=spec,
            record_type=spec.orm_cls.__name__,
            record_id=source_id,
        )
    if marked:
        logger.info("设备联动清扫：%d 台设备被标 STALE（%d 个来源）", marked, sources)
    return {"marked": marked, "sources": sources}


__all__ = [
    "DEVICE_LINKABLE_STATES",
    "SOURCE_STALE_STATES",
    "sync_equipment_sources",
]
