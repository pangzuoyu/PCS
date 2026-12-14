"""`p10_020`（`report_files.dup_of` 复用指针列）的结构与引擎级自检。

## 为什么单测抓不到「迁移装没装上」

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建**内存 SQLite** 表 ⇒
**不跑迁移** ⇒ ⇒ ⇒ 「迁移写没写、列装没装上」，单测一律绿
⇒ ⇒ ⇒ 这是本仓反复踩的**漂移盲区**（CLAUDE.md 有专节）。

⇒ 本文件分两层：

1. **静态断言**（不进 PG 车道）—— 迁移文件的形状：链在 `p10_019` 之后 ·
   **幂等**（`IF NOT EXISTS`）· **不加 FK**（刻意）；
2. **引擎级用例**（`pg` 标记 · 真 PG · 隔离 schema）—— 列**真的出现**、
   **可空**、且**两个指针行指同一个成品也写得进去**（`uq_report_files_content_hash`
   不会撞）。

⚠️ `pg` 标记的用例在**默认车道被静默 skip** ⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**
它跑过 ⇒ ⇒ ⇒ 必须经 `scripts/pytest_pg.sh`（**唯一入口**）跑。
"""

from __future__ import annotations

import ast
import pathlib
import re

import pytest

BACKEND = pathlib.Path(__file__).resolve().parents[2]
_MIGRATION = BACKEND / "alembic" / "versions" / "p10_020_report_files_dup_of.py"
_MODEL = BACKEND / "app" / "models" / "report.py"


def _module_text() -> str:
    return _MIGRATION.read_text(encoding="utf-8")


def _upgrade_src() -> str:
    tree = ast.parse(_module_text())
    fn = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
    )
    return ast.get_source_segment(_module_text(), fn) or ""


class TestMigrationFileShape:
    def test_迁移文件存在(self):
        assert _MIGRATION.is_file()

    def test_链在p10_019之后(self):
        text = _module_text()
        assert 'revision = "p10_020"' in text
        assert 'down_revision = "p10_019"' in text

    def test_加列是幂等的(self):
        """迁移必须**重放安全**：已存在的环境再跑一遍不许炸。"""
        src = _upgrade_src()
        assert "ADD COLUMN IF NOT EXISTS" in src, "加列没有 IF NOT EXISTS ⇒ 不幂等"

    def test_刻意不加外键(self):
        """`dup_of` 是**自引用** ⇒ 加 FK 会把指针行连同成品一起级联删掉。"""
        src = _upgrade_src()
        assert "REFERENCES" not in src.upper(), "迁移里加了外键 ⇒ ⇒ ⇒ 会被级联删除"
        assert "FOREIGN KEY" not in src.upper(), "迁移里加了外键 ⇒ ⇒ ⇒ 会被级联删除"

    def test_orm侧声明为可空且无外键(self):
        """ORM 与迁移必须**一致**（否则 `alembic check` 报漂移）。"""
        src = _MODEL.read_text(encoding="utf-8")
        assert "dup_of" in src
        line = next(ln for ln in src.splitlines() if "dup_of:" in ln)
        assert "nullable=True" in line, "ORM 的 dup_of 不是可空 ⇒ 与迁移不一致"
        assert "ForeignKey" not in line, "ORM 的 dup_of 带了外键 ⇒ 与迁移不一致"


# ---------------------------------------------------------------------------
# ⚠️ **引擎级**验证（真 PG · 隔离 schema）—— 唯一入口 `scripts/pytest_pg.sh`
# ---------------------------------------------------------------------------


@pytest.mark.pg
def test_p10_020_adds_the_dup_of_column_on_real_postgres():
    """⚠️ 真 PG 上走一遍：列**出现**、**可空**、**两个指针行指同一成品写得进去**。

    三段：
    1. `alembic upgrade p10_019` ⇒ 那一列**还不存在**；
    2. `alembic upgrade head`（= p10_020）⇒ 列出现且可空；
    3. 插一行成品 + **两行指针**（`dup_of` 都指成品、`content_hash` 各不相同）
       ⇒ ⇒ ⇒ `uq_report_files_content_hash` **不撞**（这正是「指针值逐行唯一」
       那条设计的**存在理由**）。

    无 PG ⇒ **skip**。⚠️ 引擎级验证**必须**在发布前经 `scripts/pytest_pg.sh`
    跑（唯一入口）⇒ 平时这里的绿灯**证明不了**它跑过。
    """
    import asyncio

    from tests.alembic.pg_iso import (
        create_schema,
        drop_schema,
        iso_url,
        new_schema,
        pg_url,
        run_python,
    )

    url = pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL（DATABASE_URL / .env）—— "
            "引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = new_schema("iso_p10_020")

    script = """
import asyncio, os
from alembic import command
from alembic.config import Config

cfg = Config("alembic.ini")
command.upgrade(cfg, "p10_019")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

async def before():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as conn:
        # ⚠️⚠️ **必须按 `current_schema()` 限定** —— `information_schema`
        #    **不受 search_path 约束** ⇒ ⇒ ⇒ 不限定就会把 `public`（= `pcs_pgtest`
        #    的 public schema · compose 的 migrate 服务把它升到 head ⇒ ⇒ ⇒
        #    **它有 dup_of**）的列也算进来 ⇒ ⇒ ⇒ 断言「p10_019 上就有了 dup_of」
        #    ⇒ ⇒ ⇒ **误报**（2026-12-14 实测踩过：PG 车道红，根因在此）。
        #    ⇒ ⇒ ⇒ 同仓 `p9_013` / `p9_014` 的引擎级用例**已经是这么写的**
        #    ⇒ ⇒ ⇒ 这里照抄它们的口径。
        rows = (await conn.execute(text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() "
            "AND table_name = 'report_files' AND column_name = 'dup_of'"
        ))).all()
        assert not rows, "p10_019 上就有了 dup_of ⇒ 迁移链不对"
    await engine.dispose()

asyncio.run(before())

command.upgrade(cfg, "head")

INSERT = (
    "INSERT INTO report_files (report_file_id, content_hash, file_path, "
    "file_format, size_bytes, status, has_assumption_page, heartbeat_at) "
    "VALUES (gen_random_uuid(), :hash, :path, 'pdf', 10, 'SUCCEEDED', false, now())"
)

async def after():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    # ⚠️⚠️ **分段事务**（不是嵌套）—— 嵌套会在**外层事务还持锁**时去插
    #    同一唯一值 ⇒ ⇒ ⇒ 内层等外层提交、外层等内层结束 ⇒ ⇒ ⇒ **自死锁**
    #    ⇒ ⇒ ⇒ 表现为「PG 车道挂死」（2026-12-14 实测踩过）。
    #    ⇒ ⇒ ⇒ 第一段**提交之后**再开第二段做「重复指针值」的反例。
    async with engine.begin() as conn:
        # ⚠️ **同样要限定 `current_schema()`** —— 否则 `public` 的那一列也算进来
        #    ⇒ ⇒ ⇒ `len(cols) == 1` 变成 2 ⇒ ⇒ ⇒ 断言挂。
        cols = (await conn.execute(text(
            "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
            "WHERE table_schema = current_schema() "
            "AND table_name = 'report_files' AND column_name = 'dup_of'"
        ))).all()
        assert len(cols) == 1, cols
        assert cols[0][1] == "uuid" and cols[0][2] == "YES", cols

        # 成品那一行
        await conn.execute(text(INSERT), {"hash": "a" * 64, "path": "x.pdf"})

        # ⇒ ⇒ ⇒ **两个指针行**指同一成品：`content_hash` 各不相同
        #    ⇒ ⇒ ⇒ 撞不到 `uq_report_files_content_hash`。
        for i in range(2):
            await conn.execute(text(
                "INSERT INTO report_files (report_file_id, dup_of, content_hash, "
                "file_path, file_format, size_bytes, status, has_assumption_page, "
                "heartbeat_at) VALUES (gen_random_uuid(), (SELECT report_file_id "
                "FROM report_files WHERE content_hash = :hash), :phash, 'x.pdf', "
                "'pdf', 10, 'SUCCEEDED', false, now())"
            ), {"hash": "a" * 64, "phash": f"dup:{i:032d}"})

    # ⚠️ **同一指针值写两行必须被 UNIQUE 拦下** —— 否则「逐行唯一」这条
    #    设计就没人守 ⇒ ⇒ ⇒ 同内容的第 3 次重复会撞唯一约束 ⇒ 500。
    import psycopg
    from sqlalchemy.exc import IntegrityError

    try:
        async with engine.begin() as bad:
            await bad.execute(text(
                "INSERT INTO report_files (report_file_id, dup_of, content_hash, "
                "file_path, file_format, size_bytes, status, has_assumption_page, "
                "heartbeat_at) VALUES (gen_random_uuid(), (SELECT report_file_id "
                "FROM report_files WHERE content_hash = :hash), :phash, 'x.pdf', "
                "'pdf', 10, 'SUCCEEDED', false, now())"
            ), {"hash": "a" * 64, "phash": "dup:" + f"{0:032d}"})
    except IntegrityError as exc:
        assert isinstance(exc.orig, psycopg.errors.UniqueViolation), (
            f"重复指针值报的**不是**唯一违例：{exc.orig!r}"
        )
    else:
        raise AssertionError("重复指针值写得进去 ⇒ ⇒ ⇒ content_hash 不再唯一")
    await engine.dispose()

asyncio.run(after())
print("PG-OK")
"""

    try:
        asyncio.run(create_schema(url, schema))
        result = run_python(
            script,
            {"DATABASE_URL": iso_url(url, schema)},
        )
        assert result.returncode == 0, (
            f"升级/断言失败：\n{result.stdout}\n{result.stderr}"
        )
        assert "PG-OK" in result.stdout, result.stdout
    finally:
        asyncio.run(drop_schema(url, schema))
