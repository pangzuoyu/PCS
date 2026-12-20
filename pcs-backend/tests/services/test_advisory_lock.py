"""advisory lock 的**跨进程一致性**守卫（TODO-047）。

## 缺陷（原）

`acquire_record_lock` 用 `abs(hash(record_table))` / `abs(hash(record_id))` 作
`pg_advisory_xact_lock` 的 classid/objid ⇒ ⇒ ⇒ 而 Python 的 `str.__hash__`
**按进程随机加盐**（`PYTHONHASHSEED`）⇒ ⇒ ⇒ 多 worker 部署下同一
`(table, id)` 在不同进程算出**不同** key ⇒ ⇒ ⇒ **锁静默失效**
⇒ ⇒ ⇒ 并发状态转移**不被串行化** ⇒ ⇒ ⇒ 而单进程测试**全绿**（失败无声）。

⇒ ⇒ ⇒ 正解：**哈希交给 PG**（`hashtext`）—— 同集群内稳定 ⇒ ⇒ ⇒ 跨进程一致。

## 本文件钉的规则

① 执行的 SQL **必须**含 `hashtext(` ⇒ ⇒ ⇒ **不许**有 Python 侧算出来的哈希
② 复合键**必须跨进程一致** ⇒ ⇒ ⇒ 用两个**不同 `PYTHONHASHSEED`** 的子进程实测
   （⇒ ⇒ ⇒ 这条断言在旧实现下**必红** ⇒ ⇒ ⇒ 它就是缺陷的可执行证据）
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import text

from app.services.advisory_lock import _record_lock_key, acquire_record_lock

#: 仓库根（`pcs-backend/tests/services/` ⇒ ⇒ ⇒ 上三层）
ROOT = Path(__file__).resolve().parents[3]


class _SpySession:
    """最小 session 占位：只记 `execute` 的 SQL 与参数。"""

    def __init__(self) -> None:
        self.executed: list[tuple[str, dict]] = []

    async def execute(self, stmt, params=None):  # noqa: ANN001 - 占位签名
        self.executed.append((str(stmt), dict(params or {})))
        return None

    class _Bind:
        class dialect:  # noqa: N801 - 占位
            name = "sqlite"

    bind = _Bind()


class TestRecordLockKey:
    def test_key_is_a_plain_string(self) -> None:
        """复合键就是字符串 ⇒ ⇒ ⇒ 哈希**不在 Python 侧**做。"""
        key = _record_lock_key("config_asset", "abc-123")
        assert key == "config_asset::abc-123"
        assert isinstance(key, str)

    def test_key_is_stable_within_a_process(self) -> None:
        """同一对 (table, id) ⇒ ⇒ ⇒ 同一把锁。"""
        assert _record_lock_key("t", "1") == _record_lock_key("t", "1")
        assert _record_lock_key("t", "1") != _record_lock_key("t", "2")
        assert _record_lock_key("t", "1") != _record_lock_key("u", "1")

    def test_key_is_stable_across_processes(self) -> None:
        """⚠️ **跨进程一致**（缺陷的核心）⇒ ⇒ ⇒ 用**不同 PYTHONHASHSEED** 实测。

        ⚠️ 旧实现（Python 侧 `hash()`）在这个断言下**必红**
        ⇒ ⇒ ⇒ 因为 `str.__hash__` 按进程加盐 ⇒ ⇒ ⇒ 两个子进程算出不同的 key。
        """
        script = (
            "from app.services.advisory_lock import _record_lock_key;"
            "print(_record_lock_key('config_asset', 'abc-123'))"
        )
        outputs = []
        for seed in ("1", "2"):
            proc = subprocess.run(
                [sys.executable, "-c", script],
                cwd=ROOT / "pcs-backend",
                env={**os.environ, "PYTHONHASHSEED": seed},
                capture_output=True,
                text=True,
                timeout=120,
            )
            assert proc.returncode == 0, proc.stderr
            outputs.append(proc.stdout.strip())

        assert outputs[0] == outputs[1], (
            f"复合键跨进程不一致（PYTHONHASHSEED=1 ⇒ {outputs[0]} · "
            f"=2 ⇒ {outputs[1]}）⇒ ⇒ ⇒ 锁会**静默失效**"
        )


class TestRecordLockSql:
    @pytest.mark.asyncio
    async def test_sql_uses_hashtext_not_a_python_hash(self) -> None:
        """执行的 SQL **必须**是 `hashtext(:key)` ⇒ ⇒ ⇒ 不许内嵌 Python 算的哈希。"""
        session = _SpySession()

        await acquire_record_lock(
            session, record_table="config_asset", record_id="abc-123"
        )

        assert len(session.executed) == 1
        sql, params = session.executed[0]
        assert "hashtext(" in sql, f"SQL 没有 hashtext：{sql}"
        assert params == {"key": "config_asset::abc-123"}
        # ⚠️ 两参形式（classid/objid）已被弃用 ⇒ ⇒ ⇒ Python 侧算的哈希不再出现
        assert ":c" not in sql and ":o" not in sql, sql
        assert not isinstance(params.get("key"), int), "键被算成了整数（Python 侧哈希）"

    @pytest.mark.asyncio
    async def test_sqlite_path_is_a_no_op(self) -> None:
        """SQLite 没有 `hashtext` ⇒ ⇒ ⇒ 抛 OperationalError ⇒ ⇒ ⇒ 被吞成 no-op。"""
        from sqlalchemy.exc import OperationalError

        class _FailingSession(_SpySession):
            async def execute(self, stmt, params=None):  # noqa: ANN001 - 占位签名
                raise OperationalError("no hashtext", {}, None)

        session = _FailingSession()
        await acquire_record_lock(
            session, record_table="config_asset", record_id="abc-123"
        )
        # 不抛 ⇒ ⇒ ⇒ SQLite 路径是 no-op（测试路径 OK）
        assert text is not None


class TestTryAcquireRecordLock:
    @pytest.mark.asyncio
    async def test_returns_true_when_lock_acquired(self) -> None:
        from app.services.advisory_lock import try_acquire_record_lock

        class _Result:
            def scalar_one(self):
                return True

        class _Session(_SpySession):
            async def execute(self, stmt, params=None):  # noqa: ANN001
                self.executed.append((str(stmt), dict(params or {})))
                return _Result()

        session = _Session()
        assert (
            await try_acquire_record_lock(
                session, record_table="cia_scan", record_id="global"
            )
            is True
        )
        assert "pg_try_advisory_xact_lock(" in session.executed[0][0]
        assert session.executed[0][1] == {"key": "cia_scan::global"}

    @pytest.mark.asyncio
    async def test_returns_false_when_lock_busy(self) -> None:
        from app.services.advisory_lock import try_acquire_record_lock

        class _Result:
            def scalar_one(self):
                return False

        class _Session(_SpySession):
            async def execute(self, stmt, params=None):  # noqa: ANN001
                return _Result()

        assert (
            await try_acquire_record_lock(
                _Session(), record_table="cia_scan", record_id="global"
            )
            is False
        )

    @pytest.mark.asyncio
    async def test_sqlite_is_noop_true(self) -> None:
        from sqlalchemy.exc import OperationalError

        from app.services.advisory_lock import try_acquire_record_lock

        class _FailingSession(_SpySession):
            async def execute(self, stmt, params=None):  # noqa: ANN001
                raise OperationalError("no pg lock", {}, None)

        assert (
            await try_acquire_record_lock(
                _FailingSession(), record_table="cia_scan", record_id="global"
            )
            is True
        )
