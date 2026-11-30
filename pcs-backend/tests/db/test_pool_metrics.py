"""DB 连接池指标的守卫（P10-C · 评审 #25）。

## 断什么

⚠️ **`pcs_db_pool_size` 必须是「池的真实上限」**（= `pool_size + max_overflow`）

⇒ ⇒ ⇒ 以前报的是 `pool.size()` ⇒ ⇒ ⇒ 那是 **`maxsize`（= `pool_size`）**
⇒ ⇒ ⇒ **不含 overflow** ⇒ ⇒ ⇒ 本仓引擎是 `pool_size=5, max_overflow=45`（同步）
⇒ ⇒ ⇒ 与 `pool_size=10, max_overflow=20`（异步）⇒ ⇒ ⇒ 真实上限 50 / 30
⇒ ⇒ ⇒ 而 gauge 报 5 / 10 ⇒ ⇒ ⇒ ⇒ **差 10 倍 / 3 倍**
⇒ ⇒ ⇒ ⇒ 而 `checkedout()` **计入** overflow ⇒ ⇒ ⇒ ⇒ ⇒ 「已借出 > 上限」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ **读这两个 gauge 判断「池还剩多少」的人会拿到错的答案**。
"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool


def test_pool_ceiling_includes_the_overflow() -> None:
    """⚠️ 上限 = `pool_size + max_overflow` ⇒ ⇒ ⇒ **不含** overflow 就是错的。"""
    from app.db.session import _pool_ceiling

    # ⚠️ **必须显式 `poolclass=QueuePool`** —— sqlite 的内存库默认用
    # ⇒ ⇒ ⇒ `SingletonThreadPool` ⇒ ⇒ ⇒ 它**不认** `pool_size` /
    # ⇒ ⇒ ⇒ `max_overflow` ⇒ ⇒ ⇒ 传了就 TypeError。
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        poolclass=QueuePool,
        pool_size=5,
        max_overflow=45,
    )
    try:
        assert _pool_ceiling(engine.pool) == 50
    finally:
        engine.dispose()


def test_pool_ceiling_falls_back_to_pool_size_without_overflow() -> None:
    """⚠️ 拿不到 `_max_overflow` ⇒ ⇒ ⇒ 退化成 `pool.size()`（至少不是错的）。"""
    from app.db.session import _pool_ceiling

    class _FakePool:
        def size(self) -> int:
            return 7

    assert _pool_ceiling(_FakePool()) == 7


def test_the_gauge_reports_the_ceiling_not_the_pool_size() -> None:
    """⚠️ **端到端**：gauge 上的值 = 真实上限（不是 `pool.size()`）。"""
    from prometheus_client import REGISTRY

    from app.core.metrics import DB_POOL_SIZE
    from app.db.session import _bind_pool_metrics

    # ⚠️ **必须显式 `poolclass=QueuePool`** —— sqlite 的内存库默认用
    # ⇒ ⇒ ⇒ `SingletonThreadPool` ⇒ ⇒ ⇒ 它**不认** `pool_size` /
    # ⇒ ⇒ ⇒ `max_overflow` ⇒ ⇒ ⇒ 传了就 TypeError。
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        poolclass=QueuePool,
        pool_size=5,
        max_overflow=45,
    )
    try:
        _bind_pool_metrics(engine, "probe-sync")
        # ⇒ ⇒ ⇒ 借一条 ⇒ ⇒ ⇒ 触发 `checkout` 事件 ⇒ ⇒ ⇒ gauge 被刷新
        with engine.connect():
            pass
        value = DB_POOL_SIZE.labels(engine="probe-sync")._value.get()
        assert value == 50, (
            f"gauge 报的是 {value} ⇒ ⇒ ⇒ 那是 `pool.size()`（5）"
            f" ⇒ ⇒ ⇒ 不是真实上限（50）"
        )
    finally:
        engine.dispose()
        REGISTRY.unregister(DB_POOL_SIZE)
