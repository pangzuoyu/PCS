"""advisory lock 在**真 PG** 上的行为（PG 车道 · TODO-047）。

## 为什么必须真 PG

① SQLite 没有 `hashtext` / `pg_advisory_xact_lock` ⇒ ⇒ ⇒ 单测里这层是
   **no-op** ⇒ ⇒ ⇒ 证明不了「SQL 在真 PG 上合法」⇒ ⇒ ⇒ 也证明不了「锁真的串行」。
② **跨进程一致**这件事在单进程里**测不出来** ⇒ ⇒ ⇒ 但只要哈希**在 PG 侧**做
   （`hashtext`），它就**按构造**成立 ⇒ ⇒ ⇒ 本文件验的是「哈希确实在 PG 侧」。

## 本文件钉的规则

① `hashtext(:key)` 在**真 PG**上必须**能跑**（否则生产直接 500）
② **两个连接**取同一把锁 ⇒ ⇒ ⇒ 第二个必须**被挡住**（⇒ ⇒ ⇒ 锁真的串行）
   ⇒ ⇒ ⇒ 用 `asyncio.wait_for` 的**超时**当「被挡住」的证据。
"""
from __future__ import annotations

import asyncio
import os

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def _lane_url() -> str | None:
    """PG 车道的库 URL（`scripts/pytest_pg.sh` 导出的 `TEST_DATABASE_URL`）。"""
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or "pcs_pgtest" not in url:
        return None
    # ⚠️ 车道导的是 **psycopg**（同步驱动）⇒ ⇒ ⇒ 异步引擎要用 **asyncpg**
    # ⇒ ⇒ ⇒ （E2E 车道已因 bug-2166 做过同样的替换）
    return url.replace("postgresql+psycopg://", "postgresql+asyncpg://").replace(
        "+psycopg", "+asyncpg"
    )


@pytest.mark.pg
@pytest.mark.asyncio
async def test_record_lock_runs_and_serializes_on_real_postgres() -> None:
    """真 PG：SQL 合法 + 两连接取同一把锁 ⇒ ⇒ ⇒ 第二个被挡住。"""
    from app.services.advisory_lock import acquire_record_lock

    url = _lane_url()
    if url is None:
        pytest.skip("不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑")

    engine = create_async_engine(url)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    key = ("workspaces", "pg-lock-probe")

    try:
        # ① SQL 在真 PG 上必须能跑（`hashtext` 存在 ⇒ 不抛）
        async with maker() as s1:
            await acquire_record_lock(s1, record_table=key[0], record_id=key[1])

        # ② 两个连接取**同一把**锁 ⇒ ⇒ ⇒ 第二个必须被挡住
        async with maker() as holder:
            await acquire_record_lock(holder, record_table=key[0], record_id=key[1])

            blocked = False
            async with maker() as waiter:
                try:
                    await asyncio.wait_for(
                        acquire_record_lock(
                            waiter, record_table=key[0], record_id=key[1]
                        ),
                        timeout=2,
                    )
                except asyncio.TimeoutError:
                    blocked = True
            assert blocked, (
                "第二个连接**没被挡住** ⇒ ⇒ ⇒ 锁没串行 ⇒ ⇒ ⇒ "
                "并发状态转移**不被串行化**（且失败无声）"
            )

            # ③ 持有者提交 ⇒ ⇒ ⇒ 等待者随即拿到锁
            await holder.commit()
    finally:
        await engine.dispose()
