"""双引擎：sync（P0 auth/health/migration）+ async（P1 端点/ARQ）。

lifespan 顺序（TODO-021）：startup 先 async probe → 再 sync init；
shutdown 反向。ARQ 任务独立创建 async session，不依赖 FastAPI 依赖注入。
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

_sync_engine: Engine | None = None
_async_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def _pool_ceiling(pool) -> int:
    """池的**真实上限**（评审 #25）—— `pool_size + max_overflow`。

    ⚠️ **为什么不能用 `pool.size()`**：SQLAlchemy 的 `QueuePool.size()`
    ⇒ ⇒ ⇒ 返回的是 **`maxsize`（= `pool_size`）**⇒ ⇒ ⇒ **不含 overflow**
    ⇒ ⇒ ⇒ 而本仓的引擎是 `pool_size=5, max_overflow=45`（同步）
    ⇒ ⇒ ⇒ 与 `pool_size=10, max_overflow=20`（异步）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 真实上限是 **50 / 30** ⇒ ⇒ ⇒ 而 gauge 报的是 **5 / 10**
    ⇒ ⇒ ⇒ ⇒ ⇒ **差 10 倍 / 3 倍** ⇒ ⇒ ⇒ ⇒ ⇒ 而 `checkedout()` **计入**
    ⇒ ⇒ ⇒ ⇒ ⇒ overflow ⇒ ⇒ ⇒ ⇒ ⇒ 「已借出 > 上限」⇒ ⇒ ⇒ ⇒ ⇒ 读起来自相矛盾。

    ⚠️ `_max_overflow` 是**私有**属性 ⇒ ⇒ ⇒ 但 SQLAlchemy **没有**公开的
    ⇒ ⇒ ⇒ getter ⇒ ⇒ ⇒ ⇒ 取不到 ⇒ ⇒ ⇒ ⇒ 只能这么读（2.0 里稳定）。
    ⇒ ⇒ ⇒ 拿不到时退化成 `pool.size()` ⇒ ⇒ ⇒ 至少不是**错的**。
    """
    size = int(pool.size())
    overflow = getattr(pool, "_max_overflow", 0) or 0
    return size + max(0, int(overflow))


def _bind_pool_metrics(engine: Engine | AsyncEngine, name: str) -> None:
    """把**连接池**指标接上 Prometheus（P10-C · T1a）。

    ⚠️ **为什么在这儿接**（而不是在 `app/core/metrics.py`）：
    `app/core/` **不得** import `app/db/`（否则 core 依赖具体存储层）
    ⇒ ⇒ ⇒ 反过来（db → core）才是对的依赖方向。

    ⚠️ **为什么用池事件**：池里的连接数**只在借出/归还时变**
    ⇒ ⇒ ⇒ 挂在 `checkout` / `checkin` 上 ⇒ ⇒ ⇒ 每次变化都更新一次 gauge
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而不是一个**永远不刷新**的定时器。
    """
    from app.core.metrics import DB_POOL_CHECKED_OUT, DB_POOL_SIZE

    pool = engine.pool
    # ⚠️ **不是所有池都有这两个方法** —— `aiosqlite` 的**内存库**用
    # `StaticPool`（**没有** `size()` / `checkedout()`）
    # ⇒ ⇒ ⇒ 不判一下 ⇒ ⇒ ⇒ 测试车道一连库就 `AttributeError`。
    if not (hasattr(pool, "size") and hasattr(pool, "checkedout")):
        return

    def _refresh() -> None:
        DB_POOL_CHECKED_OUT.labels(engine=name).set(pool.checkedout())
        DB_POOL_SIZE.labels(engine=name).set(_pool_ceiling(pool))

    event.listen(pool, "checkout", lambda *a, **k: _refresh())
    event.listen(pool, "checkin", lambda *a, **k: _refresh())


def get_engine() -> Engine:
    """P0 同步引擎（auth/health/migration 路径）。"""
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = create_engine(
            get_settings().database_url,
            pool_size=5,
            max_overflow=45,
            pool_pre_ping=True,
            pool_timeout=30,
            pool_recycle=1800,
        )
        _bind_pool_metrics(_sync_engine, "sync")
    return _sync_engine


def check_database() -> bool:
    """P0 健康检查（同步）。"""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _build_async_url(sync_url: str) -> str:
    """postgresql+psycopg:// → postgresql+asyncpg://"""
    if sync_url.startswith("postgresql+psycopg://"):
        return sync_url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
    if sync_url.startswith("postgresql://"):
        return sync_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return sync_url


def get_async_engine() -> AsyncEngine:
    """P1 异步引擎（端点 + ARQ 任务）。"""
    global _async_engine
    if _async_engine is None:
        _async_engine = create_async_engine(
            _build_async_url(get_settings().database_url),
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_timeout=30,
            pool_recycle=1800,
        )
        _bind_pool_metrics(_async_engine, "async")
    return _async_engine


def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    """ARQ 任务用：独立创建 session，不依赖 FastAPI 依赖注入。

    ## ⚠️ 这里**刻意不**设 `expire_on_flush=False`（TODO-049 试过，不成立）

    直觉上「生产 session 该跟测试 fixture 一样设它」—— 实测**无效**：

    ```
    expire_on_flush = False
    expired after flush: ['updated_at']      ← 照样 expired
    read updated_at FAIL -> MissingGreenlet
    ```

    `onupdate=func.now()` 这类列的值是**SQL 表达式在数据库里算出来的**，
    SQLAlchemy 无法知道算完是多少，所以 flush 后**必定**标记 expired，
    `expire_on_flush` 管不了它（它只管「本来已加载的属性」）。

    **真正的修法**是 service 返回 ORM 行前显式 `await db.refresh(row)`
    —— 一次真实 SELECT，把服务端算出的值取回来。`definition_service`
    的 update/publish/obsolete 已这么做。详见
    `tests/db/test_server_generated_columns.py`。
    """
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            get_async_engine(),
            expire_on_commit=False,
            class_=AsyncSession,
        )
    return _async_session_factory


async def check_database_async() -> bool:
    """P1 健康检查（异步）。"""
    try:
        async with get_async_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：每个请求一个 AsyncSession。"""
    factory = get_async_session_factory()
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def dispose_engines_async() -> None:
    """lifespan shutdown：释放 async engine 连接池。"""
    global _async_engine, _async_session_factory
    if _async_engine is not None:
        await _async_engine.dispose()
        _async_engine = None
        _async_session_factory = None


def dispose_sync_engine() -> None:
    """lifespan shutdown：释放 sync engine 连接池（P0-MED-002 修复）。"""
    global _sync_engine
    if _sync_engine is not None:
        _sync_engine.dispose()
        _sync_engine = None