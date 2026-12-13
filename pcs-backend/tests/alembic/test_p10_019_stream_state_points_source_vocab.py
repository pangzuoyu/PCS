"""`p10_019`（`stream_state_points.source_type` 回填 + 装 CHECK）的结构与引擎级自检。

## 为什么单测抓不到「迁移装没装上」

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建**内存 SQLite** 表 ⇒
**不跑迁移** ⇒ ⇒ ⇒ 「迁移写没写、装没装上、装对不对」，单测一律绿
⇒ ⇒ ⇒ 这是本仓反复踩的**漂移盲区**（CLAUDE.md 有专节）。

⇒ 本文件分两层：

1. **静态断言**（不进 PG 车道）—— 迁移文件的形状：链在 `p10_018` 之后 ·
   取值**来自枚举**（不是第二份定义）· 查 `pg_constraint` **限定 schema**；
2. **引擎级用例**（`pg` 标记 · 真 PG · 隔离 schema）—— 存量旧拼写**被回填**
   且旧拼写**再也写不进去**。

⚠️ `pg` 标记的用例在**默认车道被静默 skip** ⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**
它跑过 ⇒ ⇒ ⇒ 必须经 `scripts/pytest_pg.sh`（**唯一入口**）跑。
"""

from __future__ import annotations

import ast
import pathlib
import re

import pytest

BACKEND = pathlib.Path(__file__).resolve().parents[2]
_MIGRATION = BACKEND / "alembic" / "versions" / "p10_019_stream_state_points_source_vocab.py"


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

    def test_链在p10_018之后(self):
        text = _module_text()
        assert 'revision = "p10_019"' in text
        assert 'down_revision = "p10_018"' in text

    def test_取值来自枚举而不是硬编码一份(self):
        """⚠️ 硬编码 = **第二份定义**（bug-187~191 这一族的根）。"""
        src = _upgrade_src()
        assert "_enum_values()" in src, "upgrade() 没有从枚举取取值"
        literals = re.findall(r"IN\s*\(\s*'[^)]*\)", src)
        assert not literals, f"upgrade() 里硬编码了 CHECK 取值：{literals}"

    def test_查pg_constraint时限定了schema(self):
        """`pg_constraint` 是**每库**不是**每 schema** ⇒ 只按 `conname` 查
        ⇒ ⇒ ⇒ 别的 schema 有同名列 ⇒ ⇒ ⇒ 本 schema 的 CHECK **被静默跳过**
        ⇒ ⇒ ⇒ **安全网根本没装**（bug-2366 同一个根）。"""
        src = _upgrade_src()
        for match in re.finditer(r"FROM pg_constraint", src):
            window = src[match.start(): match.start() + 400]
            assert (
                "conrelid = to_regclass" in window
                or "connamespace" in window
            ), "查 pg_constraint 时没有限定 schema ⇒ ⇒ ⇒ 约束会被静默跳过"

    def test_回填的旧拼写是历史取值(self):
        """旧拼写是**要替换掉的老值** ⇒ 不是「词表的第二份定义」。"""
        text = _module_text()
        assert "MANUAL_ENTRY" in text and "LAB_REPORT" in text


# ---------------------------------------------------------------------------
# ⚠️ **引擎级**验证（真 PG · 隔离 schema）—— 唯一入口 `scripts/pytest_pg.sh`
# ---------------------------------------------------------------------------


@pytest.mark.pg
def test_p10_019_backfills_and_locks_stream_state_points_on_real_postgres():
    """⚠️ 真 PG 上走一遍：**存量旧拼写 → 新拼写**，且**新 CHECK 拒写旧值**。

    三段：
    1. `alembic upgrade p10_018` ⇒ 那一列**还没有 CHECK**（旧拼写得写得进去）；
    2. 插入两行旧拼写（`MANUAL_ENTRY` / `LAB_REPORT`）；
    3. `alembic upgrade head`（= p10_019）⇒ 回填 + 装 CHECK ⇒
       - 旧行已变成新拼写；
       - 旧拼写**再也写不进去**（CHECK 即时校验）。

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

    schema = new_schema("iso_p10_019")

    script = """
import asyncio, os
from alembic import command
from alembic.config import Config

cfg = Config("alembic.ini")
command.upgrade(cfg, "p10_018")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

INSERT = (
    "INSERT INTO stream_state_points ("
    "state_point_id, stream_id, state_label, case_type, temp, press, phase, "
    "mass_flow, composition_json, record_hash, source_type) "
    "VALUES (gen_random_uuid(), gen_random_uuid(), :name, 'NORMAL', 80.0, 0.2, "
    "'LIQUID', 1000.0, '{\\"WATER\\": 1.0}'::jsonb, '', :old)"
)

async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        # ⚠️ 隔离 schema 里把 FK 拆掉 —— 否则插不进「没有真实物流」的状态点行
        rows = (await conn.execute(text(
            "SELECT conrelid::regclass::text, conname FROM pg_constraint "
            "WHERE contype = 'f' AND connamespace = "
            "(SELECT oid FROM pg_namespace WHERE nspname = current_schema())"
        ))).all()
        for rel, name in rows:
            await conn.execute(
                text('ALTER TABLE "' + rel + '" DROP CONSTRAINT IF EXISTS "' + name + '"')
            )
        for i, old in enumerate(("MANUAL_ENTRY", "LAB_REPORT")):
            await conn.execute(text(INSERT), {"name": "SP-OLD-%d" % i, "old": old})
    await engine.dispose()

asyncio.run(main())

# ⇒ 回填 + 装 CHECK
command.upgrade(cfg, "head")

async def check():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as conn:
        rows = (await conn.execute(text(
            "SELECT source_type FROM stream_state_points ORDER BY state_label"
        ))).all()
        values = [r[0] for r in rows]
        assert values == ["MANUAL", "LAB"], values

        # ⚠️ 新 CHECK 必须拒写旧拼写
        #    ⚠️ **只许** `CheckViolation` 算「拦住」—— 别的异常也算过
        #    ⇒ ⇒ ⇒ 守卫就成了「插不进任何东西都算过」⇒ ⇒ ⇒ 假绿。
        import psycopg
        from sqlalchemy.exc import IntegrityError

        try:
            async with engine.begin() as bad_conn:
                await bad_conn.execute(text(
                    "INSERT INTO stream_state_points ("
                    "state_point_id, stream_id, state_label, case_type, temp, press, "
                    "phase, mass_flow, composition_json, record_hash, source_type) "
                    "VALUES (gen_random_uuid(), gen_random_uuid(), 'SP-BAD', 'NORMAL', "
                    "80.0, 0.2, 'LIQUID', 1000.0, '{\\"WATER\\": 1.0}'::jsonb, '', "
                    "'MANUAL_ENTRY')"
                ))
        except IntegrityError as exc:
            assert isinstance(exc.orig, psycopg.errors.CheckViolation), (
                f"插入旧拼写报的**不是** CHECK 违例（⇒ 守卫会假绿）：{exc.orig!r}"
            )
        else:
            raise AssertionError("旧拼写写进去了 ⇒ ⇒ ⇒ CHECK 没装上")

        # ⇒ ⇒ ⇒ 约束**确实**在**这一列**上（判据限定 schema ⇒ 不是别的 schema 的）
        names = (await conn.execute(text(
            "SELECT conname FROM pg_constraint "
            "WHERE conrelid = to_regclass('stream_state_points') AND contype = 'c'"
        ))).all()
        assert any(r[0] == "ck_stream_state_points_source_type" for r in names), names
    await engine.dispose()

asyncio.run(check())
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
