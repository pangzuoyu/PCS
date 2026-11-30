"""备份演练脚本的守卫（P10-C · T1 · 评审 #18 / #21 / #27）。

## 为什么要有这个文件

备份演练的**全部价值** = 「演练失败是可被发现的」（断言不满足 ⇒ ⇒ 非零退出）
⇒ ⇒ ⇒ ⇒ 那三条断言分支（revision 不符 · 行数不符 · `alembic check` 非零）
⇒ ⇒ ⇒ ⇒ **从没在自动车道里跑过** ⇒ ⇒ ⇒ ⇒ 万一某条退化成 `return 0`
⇒ ⇒ ⇒ ⇒ ⇒ 验收口径「恢复库能过 alembic check」仍会被声称是绿
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

## 本文件断什么

1. **行数不符 ⇒ ⇒ 退出码 1** ⇒ ⇒ 且消息里点名那张表
2. **恢复库 revision ≠ code head ⇒ ⇒ 退出码 1**（评审 #21）
3. **`alembic check` 非零 ⇒ ⇒ 退出码 1**
4. **一切正常 ⇒ ⇒ 退出码 0**
5. **`pg_dump` 失败 ⇒ ⇒ 退出码 1**
6. **`--dry-run` ⇒ ⇒ 退出码 0 且**不建临时库**
7. **失败路径也要 `dropdb`**（不留垃圾库）
8. **`_db_parts()` 能解析 `postgresql+psycopg://` 的 URL**

⚠️ **不需要真 PG** —— 脚本的两个出口（`_run` / `_scalar`）都被打桩。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts import backup_restore_drill as drill

#: 演练脚本造出来的临时库名（`pcs_backup_drill_<8 hex>`）
DRILL_DB_PREFIX = "pcs_backup_drill_"


class _Fake:
    """脚本两个出口的替身（`pg_dump` 要真的造出 dump 文件 ⇒ 脚本会 stat 它）。"""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.dropped: list[str] = []
        self.counts: dict[tuple[str, str], str] = {}
        self.revisions: dict[str, str] = {}
        self.head = "p10_007"
        self.fail: set[str] = set()  # ⇒ ⇒ 命令名（pg_dump / createdb / …）
        self.alembic_check_rc = 0

    # ---- `_run` 的替身 ---------------------------------------------------
    def run(self, cmd, *, env=None, cwd=None):  # noqa: ANN001, ANN202
        self.calls.append(list(cmd))
        name = cmd[0]
        if name == "dropdb":
            self.dropped.append(cmd[-1])
        if name == "pg_dump":
            out = Path(cmd[cmd.index("-f") + 1])
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(b"PGDMP fake")
        if name == "uv":
            if "alembic" in cmd and "heads" in cmd:
                return subprocess.CompletedProcess(
                    cmd, 0, stdout=f"{self.head} (head)\n", stderr=""
                )
            if "alembic" in cmd and "check" in cmd:
                return subprocess.CompletedProcess(
                    cmd, self.alembic_check_rc, stdout="", stderr=""
                )
        rc = 1 if name in self.fail else 0
        return subprocess.CompletedProcess(cmd, rc, stdout="", stderr="fake stderr")

    # ---- `_scalar` 的替身 -----------------------------------------------
    def scalar(self, psql, env, sql):  # noqa: ANN001, ANN202
        db = psql[-1]
        if "version_num" in sql:
            return self.revisions.get(db, self.head)
        for table in drill.KEY_TABLES:
            if f"count(*) FROM {table}" in sql:
                return self.counts.get((db, table), "10")
        return "0"


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> _Fake:
    f = _Fake()
    monkeypatch.setattr(drill, "_run", f.run)
    monkeypatch.setattr(drill, "_scalar", f.scalar)
    monkeypatch.setattr(drill, "_code_heads", lambda: [f.head])
    monkeypatch.setattr(
        drill, "_db_parts", lambda: ("localhost", 5432, "pcs", "pw", "pcs")
    )
    return f


def _drill_db(fake: _Fake) -> str:
    """从 `createdb` 调用里取出临时库名。"""
    for cmd in fake.calls:
        if cmd[0] == "createdb":
            return cmd[-1]
    raise AssertionError("没有建临时库")


# ---------------------------------------------------------------------------
# ① 行数不符
# ---------------------------------------------------------------------------


def test_row_count_mismatch_is_detected(
    fake: _Fake, capsys: pytest.CaptureFixture[str], monkeypatch
) -> None:
    """⚠️ **恢复库少一行 ⇒ ⇒ 退出码 1** ⇒ ⇒ 且消息里点名那张表。"""
    original_scalar = fake.scalar

    def _scalar(psql, env, sql):  # noqa: ANN001, ANN202
        db = psql[-1]
        if db.startswith(DRILL_DB_PREFIX) and "count(*) FROM users" in sql:
            return "9"
        return original_scalar(psql, env, sql)

    monkeypatch.setattr(drill, "_scalar", _scalar)

    rc = drill.main([])
    out = capsys.readouterr()
    assert rc == 1, out.out
    assert "users" in out.err
    assert "数据丢了" in out.err


def test_revision_must_equal_code_head(
    fake: _Fake, capsys: pytest.CaptureFixture[str], monkeypatch
) -> None:
    """⚠️⚠️ **恢复库落后 code head ⇒ ⇒ 失败**（评审 #21）。

    ⇒ ⇒ ⇒ 以前只比「恢复库 == 源库」⇒ ⇒ ⇒ 一个**同样落后**的库照样通过
    ⇒ ⇒ ⇒ ⇒ 而 `alembic check` 在落后 head 时**拒绝运行**（不是「通过」的证据）。
    """
    original_scalar = fake.scalar

    def _scalar(psql, env, sql):  # noqa: ANN001, ANN202
        if "version_num" in sql:
            return "p9_001"  # ⇒ ⇒ 落后于 head（p10_007）
        return original_scalar(psql, env, sql)

    monkeypatch.setattr(drill, "_scalar", _scalar)

    rc = drill.main([])
    out = capsys.readouterr()
    assert rc == 1, out.out
    assert "code head" in out.err


def test_restored_revision_must_equal_the_source_revision(
    fake: _Fake, capsys: pytest.CaptureFixture[str], monkeypatch
) -> None:
    """⚠️ **恢复库 ≠ 源库** ⇒ ⇒ 失败 ⇒ ⇒ ⇒（恢复不完整）。"""
    original_scalar = fake.scalar

    def _scalar(psql, env, sql):  # noqa: ANN001, ANN202
        db = psql[-1]
        if "version_num" in sql:
            return "p10_007" if db.startswith(DRILL_DB_PREFIX) else "p10_006"
        return original_scalar(psql, env, sql)

    monkeypatch.setattr(drill, "_scalar", _scalar)

    rc = drill.main([])
    out = capsys.readouterr()
    assert rc == 1, out.out
    assert "恢复不完整" in out.err


def test_alembic_check_failure_fails_the_drill(
    fake: _Fake, capsys: pytest.CaptureFixture[str]
) -> None:
    """⚠️ **`alembic check` 非零 ⇒ ⇒ 退出码 1**（这才是「恢复库可用」的判据）。"""
    fake.alembic_check_rc = 255
    rc = drill.main([])
    out = capsys.readouterr()
    assert rc == 1, out.out
    assert "alembic check" in out.err


def test_happy_path_passes(fake: _Fake) -> None:
    """⚠️ 一切正常 ⇒ ⇒ 退出码 0。"""
    assert drill.main([]) == 0


def test_pg_dump_failure_fails_the_drill(fake: _Fake) -> None:
    """⚠️ **`pg_dump` 失败 ⇒ ⇒ 退出码 1**（演练失败可被发现）。"""
    fake.fail.add("pg_dump")
    assert drill.main([]) == 1


def test_dry_run_never_creates_the_temp_database(fake: _Fake) -> None:
    """⚠️ `--dry-run` ⇒ ⇒ **不建临时库**（只 dump）。"""
    assert drill.main(["--dry-run"]) == 0
    assert not any(cmd[0] == "createdb" for cmd in fake.calls)


def test_keep_dump_writes_outside_the_temp_dir(
    fake: _Fake, tmp_path: Path
) -> None:
    """⚠️ **`--keep-dump` ⇒ ⇒ 恢复点落在指定路径**（可留存 ⇒ ⇒ 迁移前必做）。"""
    keep = tmp_path / "backups" / "pcs.dump"
    rc = drill.main(["--dry-run", "--keep-dump", str(keep)])
    assert rc == 0
    assert keep.exists(), "恢复点没落在 --keep-dump 指定的路径"


def test_the_temp_database_is_dropped_even_on_failure(
    fake: _Fake, capsys: pytest.CaptureFixture[str], monkeypatch
) -> None:
    """⚠️ **失败路径也要 `dropdb`** ⇒ ⇒ ⇒ 不留垃圾库。"""
    fake.alembic_check_rc = 255
    assert drill.main([]) == 1
    assert fake.dropped, "失败后没有 dropdb ⇒ ⇒ ⇒ 临时库留在 PG 里"


def test_the_temp_database_is_dropped_on_success(fake: _Fake) -> None:
    """⚠️ 成功路径也要 dropdb。"""
    assert drill.main([]) == 0
    assert fake.dropped


def test_db_parts_parses_the_psycopg_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """⚠️ `postgresql+psycopg://` 前缀要能剥掉 ⇒ ⇒ ⇒ 口令不丢。"""
    import dotenv

    values = {"DATABASE_URL": "postgresql+psycopg://alice:s3cr3t@db.host:6543/pcs"}
    monkeypatch.setattr(dotenv, "dotenv_values", lambda *a, **k: values)

    host, port, user, password, dbname = drill._db_parts()
    assert (host, port, user, password, dbname) == (
        "db.host",
        6543,
        "alice",
        "s3cr3t",
        "pcs",
    )
