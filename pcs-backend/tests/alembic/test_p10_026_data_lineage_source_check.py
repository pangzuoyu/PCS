"""`p10_026`（`data_lineage.source` 的 CHECK 约束）的结构与引擎级自检。

## 为什么单测抓不到「约束装没装上」

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建**内存 SQLite** 表 ⇒
**不跑迁移** ⇒ ⇒ ⇒ 「迁移写没写、约束装没装上」，单测一律绿
⇒ ⇒ ⇒ 这是本仓反复踩的**漂移盲区**（CLAUDE.md 有专节）。

⇒ 本文件分两层：

1. **静态断言**（不进 PG 车道）—— 迁移文件的形状：链在 `p10_025` 之后 ·
   **幂等**（`DROP CONSTRAINT IF EXISTS` + `ADD CONSTRAINT`）·
   **约束名与 ORM 侧同名**（`data_lineage_source_chk` · alembic 1.19
   的 check-constraint 插件**按名字比对** ⇒ 不同名 ⇒ `alembic check` 直接报漂移）·
   **词表逐字一致**（`CALC` / `CIA` / `USER` / `AI`）；
2. **引擎级用例**（`pg` 标记 · 真 PG · 隔离 schema）—— 约束**真的存在**、
   **词表内的 4 个值都写得进去**、**词表外的值被 CHECK 拦下**。

⚠️ `pg` 标记的用例在**默认车道被静默 skip** ⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**
它跑过 ⇒ ⇒ ⇒ 必须经 `scripts/pytest_pg.sh`（**唯一入口**）跑。
"""

from __future__ import annotations

import ast
import pathlib
import re

import pytest

BACKEND = pathlib.Path(__file__).resolve().parents[2]
_MIGRATION = BACKEND / "alembic" / "versions" / "p10_026_data_lineage_source_check.py"
_MODEL = BACKEND / "app" / "models" / "system.py"

#: 词表（裁决 R1 · 2026-12-16）⇒ **两侧必须逐字一致**。
_ALLOWED = ("CALC", "CIA", "USER", "AI")
#: 与 ORM / 迁移**同名**（alembic 1.19 按名字比对 CHECK 约束）。
_CONSTRAINT = "data_lineage_source_chk"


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


def _allowed_tuple() -> tuple[str, ...]:
    """读迁移模块顶层的 `_ALLOWED` 元组（词表的**唯一真源**）。"""
    tree = ast.parse(_module_text())
    node = next(
        n
        for n in tree.body
        if isinstance(n, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "_ALLOWED" for t in n.targets
        )
    )
    assert isinstance(node.value, ast.Tuple), node.value
    return tuple(
        el.value for el in node.value.elts  # type: ignore[attr-defined]
    )


class TestMigrationFileShape:
    def test_迁移文件存在(self):
        assert _MIGRATION.is_file()

    def test_链在p10_025之后(self):
        text = _module_text()
        assert 'revision = "p10_026"' in text
        assert 'down_revision = "p10_025"' in text

    def test_加约束是幂等的(self):
        """迁移必须**重放安全**：已存在的环境再跑一遍不许炸。

        PG / alembic 都**没有** `ADD CONSTRAINT IF NOT EXISTS` ⇒ ⇒ ⇒
        幂等只能靠「先 `DROP CONSTRAINT IF EXISTS` 再 `ADD`」⇒ ⇒ ⇒ 两个动作
        都必须在。
        """
        src = _upgrade_src()
        assert "DROP CONSTRAINT IF EXISTS" in src, "没先 DROP ⇒ 不幂等"
        assert "ADD CONSTRAINT" in src, "没 ADD CONSTRAINT ⇒ 约束没建"

    def test_词表逐字一致(self):
        """词表 = 严词表 4 值（`UPLINK` / `IMPORT` / `REPLAY` **零写入方** ⇒ 排除）。

        词表的**唯一真源** = 迁移顶层的 `_ALLOWED` 元组 ⇒ ⇒ ⇒ 逐字断言它。
        """
        assert _allowed_tuple() == _ALLOWED, _allowed_tuple()
        src = _upgrade_src()
        assert "_ALLOWED" in src, "upgrade 没用 _ALLOWED ⇒ 词表有两份真源"

    def test_orm侧同名同词表(self):
        """ORM 与迁移必须**一致**（否则 `alembic check` 报漂移）。"""
        src = _MODEL.read_text(encoding="utf-8")
        assert _CONSTRAINT in src, f"ORM 侧没有约束名 {_CONSTRAINT}"
        m = re.search(r"CheckConstraint\((.*?)\)", src, re.S)
        assert m is not None, "ORM 侧没有 CheckConstraint"
        body = m.group(1)
        assert "source IN" in body, "CHECK 约束不是判 source"
        # ⇒ ⇒ ⇒ **逐值集合相等**（不是「包含」）⇒ ⇒ ⇒ 两侧都不许多/少一个值
        values = tuple(re.findall(r"'([A-Z]+)'", body))
        assert values == _ALLOWED, values

    def test_orm侧约束名与迁移侧逐字相同(self):
        """⚠️ alembic 1.19 的 check-constraint 插件**按名字比对**
        ⇒ ⇒ ⇒ 名字必须**逐字**相同（大小写敏感）⇒ ⇒ ⇒ 否则 `alembic check` 报漂移。
        """
        m = re.search(r'name="([a-z0-9_]+)"', _MODEL.read_text(encoding="utf-8"))
        assert m is not None and m.group(1) == _CONSTRAINT, m


# ---------------------------------------------------------------------------
# ⚠️ **引擎级**验证（真 PG · 隔离 schema）—— 唯一入口 `scripts/pytest_pg.sh`
# ---------------------------------------------------------------------------


@pytest.mark.pg
def test_p10_026_constrains_data_lineage_source_on_real_postgres():
    """⚠️ 真 PG 上走一遍：约束**存在** · 词表内 4 值**都写得进去** · 词表外**被拦下**。

    三段：
    1. `alembic upgrade p10_025` ⇒ 约束**还不存在**；
    2. `alembic upgrade head`（= p10_026）⇒ 约束**出现**（按 schema 限定查
       `pg_constraint` ⇒ ⚠️ `pg_constraint` 是**每库**目录 · `conname` 跨 schema
       **不唯一** ⇒ ⇒ ⇒ 必须带 `connamespace` 限定 —— bug-2366）；
    3. 词表内 4 值各插一行 ⇒ ⇒ ⇒ 全过；词表外 `UPLINK` 插一行 ⇒ ⇒ ⇒
       **CHECK 违例**（`CheckViolation`）。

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

    schema = new_schema("iso_p10_026")

    script = """
import asyncio, os
from alembic import command
from alembic.config import Config

cfg = Config("alembic.ini")
command.upgrade(cfg, "p10_025")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

CONNAME = "data_lineage_source_chk"
ALLOWED = ["CALC", "CIA", "USER", "AI"]

async def before():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as conn:
        # ⚠️⚠️ **必须按 schema 限定** —— `pg_constraint` 是**每库**目录
        #    ⇒ ⇒ ⇒ `conname` 跨 schema **不唯一** ⇒ ⇒ ⇒ 只按 conname 查会
        #    把别的 schema 的同名约束算进来 ⇒ ⇒ ⇒ 断言误报（bug-2366）。
        rows = (await conn.execute(text(
            "SELECT c.conname FROM pg_constraint c "
            "JOIN pg_class t ON t.oid = c.conrelid "
            "JOIN pg_namespace n ON n.oid = t.relnamespace "
            "WHERE c.conname = :name AND n.nspname = current_schema()"
        ), {"name": CONNAME})).all()
        assert not rows, "p10_025 上就有了该约束 ⇒ 迁移链不对"
    await engine.dispose()

asyncio.run(before())

command.upgrade(cfg, "head")

INSERT = (
    "INSERT INTO data_lineage (lineage_id, record_type, record_id, source) "
    "VALUES (gen_random_uuid(), 'equipment', gen_random_uuid(), :src)"
)

async def after():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        rows = (await conn.execute(text(
            "SELECT c.conname, pg_get_constraintdef(c.oid) FROM pg_constraint c "
            "JOIN pg_class t ON t.oid = c.conrelid "
            "JOIN pg_namespace n ON n.oid = t.relnamespace "
            "WHERE c.conname = :name AND n.nspname = current_schema()"
        ), {"name": CONNAME})).all()
        assert len(rows) == 1, f"约束没出现（或同名多条）：{rows}"
        assert "source" in rows[0][1], rows[0][1]

        # 词表内 4 值 ⇒ 全都写得进去
        for value in ALLOWED:
            await conn.execute(text(INSERT), {"src": value})

    # ⚠️ 词表外的值 ⇒ 必须被 CHECK 拦下
    import psycopg
    from sqlalchemy.exc import IntegrityError

    try:
        async with engine.begin() as bad:
            await bad.execute(text(INSERT), {"src": "UPLINK"})
    except IntegrityError as exc:
        assert isinstance(exc.orig, psycopg.errors.CheckViolation), (
            f"词表外的值报的**不是** CHECK 违例：{exc.orig!r}"
        )
    else:
        raise AssertionError("词表外的值写得进去 ⇒ ⇒ ⇒ 约束没生效")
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
