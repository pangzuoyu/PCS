"""S1-4 R3: SourceModule → ORM class dispatcher。

Per D2 裁决 2A: SourceModule string（PUMP/VESSEL/HEAT/PSV/CV/COOL_TOWER/
PSYCHRO/OPEN_CHANNEL）需 dispatch 到对应 ORM class（pump_results/...）
以加载 source 记录供 sync_from_source 使用。

扩展：SourceModule 增多时在 **真相源** `app/services/equip_list/source_modules.py`
的 ``SOURCE_MODULE_SPECS`` append 新条目即可（⚠️ 勿在此手抄第二张表）。
"""

from __future__ import annotations

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import to_value
from app.services.equip_list.source_modules import (
    SOURCE_MODULE_SPECS,
    UnsupportedSourceModuleError,
)

__all__ = [
    "UnsupportedSourceModuleError",
    "get_source_record",
    "get_source_sign_statuses",
]


# module → (ORM class, id-column name)
# ⚠️ **派生**自真相源 `source_modules.SOURCE_MODULE_SPECS`（勿在此手抄第二张表）。
_MODULE_DISPATCH: dict[str, tuple[type, str]] = {
    spec.module: (spec.orm_cls, spec.id_col) for spec in SOURCE_MODULE_SPECS
}

#: `IN (…)` 的分块大小（参数个数有上限 ⇒ 别一次塞爆）
_IN_CHUNK_SIZE = 500


def _chunks(values: list, size: int = _IN_CHUNK_SIZE) -> list[list]:
    """把列表切成 ≤ `size` 的批。"""
    return [values[i : i + size] for i in range(0, len(values), size)]


async def get_source_record(
    source_module: str,
    source_record_id: UUID,
    db: AsyncSession,
):
    """R3: dispatch source_module → ORM class → load by source_record_id.

    Returns the source ORM record（any of the *Result models）。Caller uses
    ``source.sign_status`` / ``project_id`` / ``workspace_id`` /
    ``tag_number`` / ``approval_*`` fields.

    Returns ``None`` if source_module 在 dispatcher 表内但 id 找不到记录。

    Raises:
        UnsupportedSourceModuleError: source_module 不在 dispatcher 表内。
    """
    if source_module not in _MODULE_DISPATCH:
        raise UnsupportedSourceModuleError(
            f"source_module {source_module!r} not supported; "
            f"valid: {sorted(_MODULE_DISPATCH.keys())}"
        )
    orm_cls, id_col = _MODULE_DISPATCH[source_module]
    stmt = select(orm_cls).where(getattr(orm_cls, id_col) == source_record_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_source_sign_statuses(
    db: AsyncSession,
    pairs: Iterable[tuple[str, UUID]],
) -> dict[tuple[str, UUID], str]:
    """批量取多条源记录的 ``sign_status``（ADR-0025 的「来源侧」事实）。

    ADR-0025 定义的中间态 = 「**来源**已 STALE / CHANGE_PENDING / CHANGED，
    但**设备**记录仍为 CHECKED」⇒ ⇒ ⇒ 前端要显示「设备同步中」**必须同时知道**
    设备自己的状态（设备行上有）与**来源记录的状态**（**别处没有**）
    ⇒ ⇒ ⇒ 本函数就是那个「别处」的补齐。

    ⚠️ **不许 N+1**：按 ``source_module`` 分组 ⇒ **每个模块一条查询**
    ⇒ ⇒ 查询条数 ≤ 模块数（≤ 8），与列表行数无关。

    ⚠️ **跨 DB enum/str dual-format**（bug-116）：SQLite 下 ``sign_status`` 是
    ``str``、PG 下是 enum ⇒ ⇒ ⇒ 统一过 ``to_value()`` ⇒ 裸值。

    Returns:
        ``{(source_module, source_record_id): "CHECKED"}``。
        **不在 dict 里**的组合 = 三种情形之一（调用方一律按「未知」处理）：
        ① ``source_module`` 不在 dispatcher 表内（如 PIPING）；
        ② 源行不存在；
        ③ 入参里根本没有这个组合。
    """
    grouped: dict[str, set[UUID]] = {}
    for module, record_id in pairs:
        if module not in _MODULE_DISPATCH:
            continue
        grouped.setdefault(module, set()).add(record_id)

    result: dict[tuple[str, UUID], str] = {}
    for module, ids in grouped.items():
        orm_cls, id_col = _MODULE_DISPATCH[module]
        # ⚠️ **分块**（评审 I5）：`IN (…)` 的参数个数有上限（PG 65535 / SQLite 999
        # 的老版本）⇒ ⇒ ⇒ 设备量上来后一个 `IN` 塞爆 ⇒ ⇒ ⇒ 整轮炸
        # ⇒ ⇒ ⇒ 按 `_IN_CHUNK_SIZE` 切片 ⇒ 查询条数随设备量**线性增长**（可接受）。
        for chunk in _chunks(sorted(ids)):
            stmt = select(getattr(orm_cls, id_col), orm_cls.sign_status).where(
                getattr(orm_cls, id_col).in_(chunk)
            )
            for record_id, sign_status in (await db.execute(stmt)).all():
                result[(module, record_id)] = to_value(sign_status)
    return result
