"""ARQ CIA 定时任务（Sprint 3）。

两个 cron 任务：
- scan_stale_incremental：每 1 分钟跑一遍增量扫描（回看 2 分钟重叠窗口）
- scan_stale_full：每 5 分钟跑全量扫描 **+ 设备联动清扫**（ADR-0025 的 ≤5 分钟窗口）
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from app.db.session import check_database_async, get_async_session_factory
from app.schemas.notification import NotificationPayload
from app.services.advisory_lock import try_acquire_record_lock
from app.services.cia_engine import CIAEngine
from app.services.equip_list.linkage import sync_equipment_sources
from app.services.notifications.notify import publish

logger = logging.getLogger(__name__)

#: 增量回看窗口：留 1 分钟重叠，避免任务调度抖动漏掉刚变更的记录。
_INCREMENTAL_LOOKBACK = timedelta(minutes=2)


async def scan_stale_incremental(ctx) -> None:
    """1 分钟增量扫描：仅扫最近 2 分钟变更的 record。"""
    if not await check_database_async():
        logger.warning("CIA scan skipped: DB unavailable")
        return
    factory = get_async_session_factory()
    async with factory() as session:
        if not await try_acquire_record_lock(
            session, record_table="cia_scan", record_id="global"
        ):
            logger.info("CIA incremental scan skipped: another scan is running")
            return
        # 通知载荷收集箱（ADR-0055）⇒ 提交**之后**才推送。
        pending: list[NotificationPayload] = []
        engine = CIAEngine(session, pending=pending)
        since = datetime.now(UTC) - _INCREMENTAL_LOOKBACK
        marked = await engine.scan_stale(since=since)
        await session.commit()
        await publish(pending)
        logger.info("CIA incremental scan: %d marked STALE", marked)


async def scan_stale_full(ctx) -> dict[str, object] | None:
    """5 分钟全量扫描：扫所有 CHECKED/CHANGED records **+ 设备联动清扫**。

    ⚠️ **设备联动清扫挂在这一档**（2026-12-15 · `TODO-238`）⇒ ⇒ ⇒ ADR-0025 承诺的
    「≤ 5 分钟最终一致性窗口」**有内容**；1 分钟增量档**不**跑清扫（窗口由兜底
    周期保证 ⇒ ⇒ ⇒ 不必每分钟都扫全表）。

    ## ⚠️ **返回结果**（TODO-307 M5）

    此前**只 log** 返回值 ⇒ ⇒ ⇒ 测试只能断言「某函数被调用过」
    （`mock.called`）⇒ ⇒ ⇒ **调用次数型断言**既脆弱又测不出**结果**
    ⇒ ⇒ ⇒ 现在返回 `{"marked": …, "linkage": …}` ⇒ ⇒ ⇒ 测试可以断言
    **实际标了多少台**（⇒ 覆盖率与业务语义都能测）。

    ⚠️ **DB 不可用 / 扫描锁被占用 ⇒ 返回 `None`**（**不是** `{"marked": 0}`）
    ⇒ ⇒ ⇒ 「没跑」与「跑了但零结果」必须**分得开** ⇒ ⇒ ⇒ 否则调用方会把
    「跳过了」当成「扫完了 · 零命中」。
    """
    if not await check_database_async():
        logger.warning("CIA full scan skipped: DB unavailable")
        return None
    factory = get_async_session_factory()
    async with factory() as session:
        if not await try_acquire_record_lock(
            session, record_table="cia_scan", record_id="global"
        ):
            logger.info("CIA full scan skipped: another scan is running")
            return None
        # 通知载荷收集箱（ADR-0055）⇒ 提交**之后**才推送
        # ⇒ ⇒ ⇒ commit 失败 ⇒ 不推（否则 phantom notification）。
        pending: list[NotificationPayload] = []
        engine = CIAEngine(session, pending=pending)
        marked = await engine.scan_stale()
        linkage = await sync_equipment_sources(session, pending=pending)
        await session.commit()
        await publish(pending)
        logger.info(
            "CIA full scan: %d marked STALE; 设备联动 %d 台; 自动同步新建 %d 台",
            marked,
            linkage["marked"],
            linkage.get("created", 0),
        )
        return {"marked": marked, "linkage": linkage}