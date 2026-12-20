"""Postgres advisory lock（事务级）防止并发状态转移。

pg_advisory_xact_lock(classid, objid) — 事务结束释放；同 classid+objid 串行化。
"""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


def _record_lock_key(record_table: str, record_id: str) -> str:
    """advisory lock 的**复合键**（原样交给 PG 的 `hashtext` 算）。

    ⚠️ **绝不能在 Python 侧算哈希**（TODO-047）—— Python 的 `str.__hash__`
    **按进程随机加盐**（`PYTHONHASHSEED`）⇒ ⇒ ⇒ 同一 `(table, id)` 在不同
    worker 进程算出**不同** key ⇒ ⇒ ⇒ **锁静默失效** ⇒ ⇒ ⇒ 并发状态转移
    **不被串行化** ⇒ ⇒ ⇒ 而单进程测试**全绿**（失败无声）。
    ⇒ ⇒ ⇒ 所以这里只拼**字符串**，哈希交给 PG（`hashtext`）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 跨进程必然一致（同集群内 `hashtext` 是稳定的）。
    """
    return f"{record_table}::{record_id}"


async def acquire_record_lock(
    session: AsyncSession, *, record_table: str, record_id: str
) -> None:
    """事务级 advisory lock：相同 (table, id) 串行执行。

    dialect-aware: SQLite → no-op (test path OK). PostgreSQL → re-raise on error
    (production 必须有锁, 不容 silent no-op 否则 race condition silently un-protected).
    与 acquire_equip_list_lock 模式一致 (F-P3-003 Sprint 3 workspace archive 用).

    ⚠️ 键的哈希**在 PG 侧**做（`hashtext`）⇒ ⇒ ⇒ 跨进程一致（TODO-047）。
    """
    try:
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": _record_lock_key(record_table, record_id)},
        )
    except OperationalError as e:
        dialect = session.bind.dialect.name if session.bind else "unknown"
        if dialect == "postgresql":
            logger.error(
                "acquire_record_lock failed on postgresql: "
                "table=%s id=%s err=%s",
                record_table, record_id, e,
            )
            raise
        logger.warning(
            "acquire_record_lock skipped (SQLite, no pg_advisory_xact_lock): "
            "table=%s id=%s",
            record_table, record_id,
        )
        return


async def try_acquire_record_lock(
    session: AsyncSession, *, record_table: str, record_id: str
) -> bool:
    """非阻塞事务级 advisory lock：拿到 ⇒ True，已被占用 ⇒ False。

    SQLite / 无方言环境按 no-op 处理（返回 True）；PostgreSQL 出错则 re-raise。
    """
    try:
        result = await session.execute(
            text("SELECT pg_try_advisory_xact_lock(hashtext(:key))"),
            {"key": _record_lock_key(record_table, record_id)},
        )
        return bool(result.scalar_one())
    except OperationalError as e:
        dialect = session.bind.dialect.name if session.bind else "unknown"
        if dialect == "postgresql":
            logger.error(
                "try_acquire_record_lock failed on postgresql: "
                "table=%s id=%s err=%s",
                record_table, record_id, e,
            )
            raise
        logger.warning(
            "try_acquire_record_lock skipped (SQLite, no pg_try_advisory_xact_lock): "
            "table=%s id=%s",
            record_table, record_id,
        )
        return True


async def acquire_equip_list_lock(
    session: AsyncSession, *, project_id: UUID, tag_number: str
) -> None:
    """Per D2 裁决 2A: lock per (project_id, tag_number) for new EquipmentList INSERT serialization.

    Uses PG ``hashtext`` composite key. SQLite raises ``OperationalError`` (no
    ``hashtext``/``pg_advisory_xact_lock``) → silently no-op (single-thread
    happy path OK; concurrent test gates ``pcs_test`` only).

    F-P1-002 fix: dialect-aware. SQLite → no-op (test path OK).
    PostgreSQL → re-raise OperationalError (生产环境必须有锁，不容 silent no-op
    否则 race condition silently un-protected).
    """
    key = f"{project_id}::{tag_number}"
    try:
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": key},
        )
    except OperationalError as e:
        dialect = session.bind.dialect.name if session.bind else "unknown"
        if dialect == "postgresql":
            # 生产 PG 不应该 OperationalError — re-raise fail-fast
            logger.error(
                "acquire_equip_list_lock failed on postgresql: "
                "project_id=%s tag_number=%s err=%s",
                project_id, tag_number, e,
            )
            raise
        # SQLite 测试路径: no-op (M5 logger.warning 已落地)
        logger.warning(
            "acquire_equip_list_lock skipped (SQLite, no pg_advisory_xact_lock): "
            "project_id=%s tag_number=%s",
            project_id, tag_number,
        )
        return