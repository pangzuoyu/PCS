"""p10_017：`streams.source_type` 词表改名（`MANUAL_ENTRY`→`MANUAL` · `LAB_REPORT`→`LAB`）。

## 为什么要改名（计划 §1.1 · 台账 `105`/`106`/`107` · 2026-12-12）

`streams.source`（**录入通道** 4 值）与 `streams.source_type`（**产出方式** 13 值）
**语义正交** ⇒ **不合并**（合并 = 破坏既有契约）。但两列有 **3 处重叠概念**，
其中 2 处**拼写不同**：

| 概念 | `source`（通道） | `source_type`（产出方式，改前） | 改后 |
|---|---|---|---|
| 模拟导入 | `SIM_IMPORT` | `SIM_IMPORT` | `SIM_IMPORT` |
| 手工录入 | `MANUAL` | `MANUAL_ENTRY` | **`MANUAL`** |
| 化验报告 | `LAB` | `LAB_REPORT` | **`LAB`** |

⇒ 「**同一概念两份拼写**」消失，**两列仍然正交**。

## 为什么单测抓不到（CLAUDE.md「漂移盲区」）

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建**内存 SQLite** ⇒
**不跑迁移** ⇒ 迁移写错、CHECK 与 ORM 不一致，单测一律绿。
⇒ 本文件 = **静态断言** + **假 `op` 真调 `upgrade()`**（运行时钉住顺序），
另有一条 `pg` 标记的**引擎级**用例（真 PG · 隔离 schema）。

## 三条必须钉住的不变量

1. **删约束 → 回填 → 建约束**（PG 的 CHECK **即时校验** ⇒ 两侧都被夹死 ⇒
   顺序错了迁移跑不完 —— 2026-12-12 在开发库 `pcs` 上实测炸过一次）；
2. **CHECK 的取值从枚举生成** —— 硬编码就是「第二份定义」（bug-187~191 的根）；
3. **`ck_streams_source_valid` 不许动** —— 4 值未变 ⇒ 少一次全表锁。
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from app.core.enums import StreamSource, StreamSourceType
from app.models.project import Stream

from tests.migration_chain import latest_touching

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_017_stream_source_vocab_rename.py"
)

#: 旧拼写（**历史取值** ⇒ 迁移的回填语句里出现它们是**对的**）
OLD_VALUES = ("MANUAL_ENTRY", "LAB_REPORT")
#: 新拼写
NEW_VALUES = ("MANUAL", "LAB")


# ---------------------------------------------------------------------------
# 枚举侧
# ---------------------------------------------------------------------------


def test_枚举不再有旧拼写():
    values = {v.value for v in StreamSourceType}
    for old in OLD_VALUES:
        assert old not in values, f"旧拼写 {old} 还在枚举里"
    for new in NEW_VALUES:
        assert new in values, f"新拼写 {new} 不在枚举里"


def test_枚举基数不变():
    assert len(list(StreamSourceType)) == 13


def test_两个词表的重叠值拼写一致():
    """⚠️ 改名的**全部意义**就在这里 —— 3 个重叠概念必须同名。"""
    src_values = {v.value for v in StreamSource}
    type_values = {v.value for v in StreamSourceType}
    overlap = src_values & type_values
    assert overlap == {"MANUAL", "SIM_IMPORT", "LAB"}, overlap


def test_通道词表本身未被改动():
    assert {v.value for v in StreamSource} == {"MANUAL", "SIM_IMPORT", "EXCEL", "LAB"}


# ---------------------------------------------------------------------------
# ORM 侧
# ---------------------------------------------------------------------------


def _orm_check_sql(name: str) -> str:
    for c in Stream.__table__.constraints:
        if c.name == name:
            return str(c.sqltext)
    raise AssertionError(f"ORM 没有声明 {name}")


def _in_list(sql: str) -> set[str]:
    m = re.search(r"IN\s*\(([^)]*)\)", sql)
    assert m, f"CHECK 表达式里没有 IN 列表：{sql!r}"
    return set(re.findall(r"'([^']+)'", m.group(1)))


def test_ORM的source_type_CHECK值集合等于枚举值集合():
    """⚠️ **双向** —— 不许有枚举外的值（旧拼写残留就是从这儿漏过去的）。"""
    sql = _orm_check_sql("ck_streams_source_type")
    assert _in_list(sql) == {v.value for v in StreamSourceType}


def test_ORM的source_type_CHECK里没有旧拼写():
    sql = _orm_check_sql("ck_streams_source_type")
    for old in OLD_VALUES:
        assert old not in sql, f"ORM CHECK 里还留着旧拼写 {old}"


def test_ORM的source_CHECK仍是4值():
    """⚠️ `ck_streams_source_valid` 本批**不许动**（4 值未变 ⇒ 少一次全表锁）。"""
    sql = _orm_check_sql("ck_streams_source_valid")
    assert _in_list(sql) == {"MANUAL", "SIM_IMPORT", "EXCEL", "LAB"}


# ---------------------------------------------------------------------------
# 迁移文件本身
# ---------------------------------------------------------------------------


def _migration_tree() -> ast.Module:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    return ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))


def _constants() -> dict[str, object]:
    tree = _migration_tree()
    out: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            try:
                out[node.target.id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
    return out


def test_迁移文件存在且链在p10_016之后():
    values = _constants()
    assert values["revision"] == "p10_017"
    assert values["down_revision"] == "p10_016"


def test_它就是head链上最后一次动source_type_CHECK的迁移():
    found = latest_touching("ck_streams_source_type")
    assert found is not None
    assert found[1].name == MIGRATION.name, found


def enum_source_problems(module_text: str) -> list[str]:
    """迁移「取值来自枚举」的判据 —— 返回**问题列表**（空 = 好）。

    ⚠️ 抽成**独立函数**（而不是内联断言）⇒ ⇒ ⇒ 「变异自证」能拿
    **改坏的副本**跑它 ⇒ ⇒ ⇒ 证明这条守卫**真的能抓住**硬编码。
    """
    problems: list[str] = []
    tree = ast.parse(module_text)
    upgrade_fn = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
    )
    src = ast.get_source_segment(module_text, upgrade_fn) or ""
    if re.search(r"IN\s*\(\s*'", src):
        problems.append(
            "upgrade() 里出现了带引号字面量的 IN 列表 —— 取值必须来自 StreamSourceType"
        )
    if "StreamSourceType" not in module_text:
        problems.append("迁移没有提到 StreamSourceType")
    if "_enum_values()" not in src and "StreamSourceType" not in src:
        problems.append("upgrade() 没有从枚举取取值")
    return problems


def test_迁移从枚举取值而不是硬编码一份():
    """⚠️ **硬编码 = 第二份定义**（bug-187~191 的根）。

    机械判据：`upgrade()` 里**不许**出现「带引号字面量的 IN 列表」，
    且迁移**必须**提到 `StreamSourceType`（取值只能来自枚举）。
    """
    problems = enum_source_problems(MIGRATION.read_text(encoding="utf-8"))
    assert not problems, "；".join(problems)


# ---------------------------------------------------------------------------
# ⚠️ **运行时**钉住：迁移必须真能跑，且**顺序不可换**
# ---------------------------------------------------------------------------


class _FakeOp:
    """录参数的假 `op`（**真调** ⇒ 不存在的 API 会当场炸）。"""

    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, statement) -> None:  # noqa: ANN001
        self.statements.append(str(statement))

    def drop_constraint(self, *args, **kwargs) -> None:  # noqa: ANN001
        self.statements.append(f"DROP_CONSTRAINT {args} {kwargs}")


def _load_migration_module():
    """按**文件路径**加载迁移模块（迁移目录不是包 ⇒ 不能直接 import）。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("p10_017_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_upgrade() -> list[str]:
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    module.upgrade()
    return fake.statements


def test_upgrade可执行():
    statements = _run_upgrade()
    assert statements


def test_回填夹在删约束与建约束之间():
    """⚠️ **顺序不可换** —— PG 的 CHECK 即时校验（2026-12-12 实测炸过一次）。

    - 回填**在删约束之前** ⇒ 旧值域（只有 `MANUAL_ENTRY`/`LAB_REPORT`）
      **当场拒写**新值 ⇒ `IntegrityError: violates check constraint`
      （开发库 `pcs` 上 `alembic upgrade head` 实测）；
    - 回填**在建新约束之后** ⇒ 建约束时 PG **校验存量行** ⇒ 旧值违反新约束
      ⇒ `ADD CONSTRAINT` 失败。

    ⇒ 唯一可行顺序：**DROP → UPDATE → ADD**。
    """
    statements = _run_upgrade()

    update_manual = next(
        i for i, s in enumerate(statements) if OLD_VALUES[0] in s and "UPDATE" in s
    )
    update_lab = next(
        i for i, s in enumerate(statements) if OLD_VALUES[1] in s and "UPDATE" in s
    )
    drop = next(i for i, s in enumerate(statements) if "DROP CONSTRAINT" in s)
    add = next(i for i, s in enumerate(statements) if "ADD CONSTRAINT" in s)

    assert drop < update_manual, "必须先删约束再回填（回填期不受约束）"
    assert drop < update_lab, "必须先删约束再回填（回填期不受约束）"
    assert update_manual < add, "必须先回填再建新约束（建约束时校验存量行）"
    assert update_lab < add, "必须先回填再建新约束（建约束时校验存量行）"


def test_迁移产出的CHECK含全部枚举值():
    statements = _run_upgrade()
    add = next(s for s in statements if "ADD CONSTRAINT" in s)
    values = set(re.findall(r"'([^']+)'", add.split("IN (", 1)[1]))
    assert values == {v.value for v in StreamSourceType}, values


def test_downgrade可执行且反向回填():
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    module.downgrade()
    text = "\n".join(fake.statements)
    for old in OLD_VALUES:
        assert old in text, old


# ---------------------------------------------------------------------------
# ⚠️ **引擎级**验证（真 PG · 隔离 schema）—— 唯一入口 `scripts/pytest_pg.sh`
# ---------------------------------------------------------------------------


def _pg_url() -> str | None:
    """PostgreSQL URL：`DATABASE_URL` 环境变量优先，否则 `.env`（不出现在命令行）。"""
    import os

    url = os.environ.get("DATABASE_URL")
    if not url:
        env_file = Path(__file__).resolve().parents[2] / ".env"
        if env_file.exists():
            from dotenv import dotenv_values

            url = dotenv_values(env_file).get("DATABASE_URL")
    return url if url and url.startswith("postgres") else None


@pytest.mark.pg
def test_p10_017_backfills_old_values_on_real_postgres():
    """⚠️ 真 PG 上走一遍：**存量旧值 → 新拼写**，且**新 CHECK 拒写旧值**。

    三段：
    1. `alembic upgrade p10_016` ⇒ 造出**旧 CHECK**；
    2. 插入两行旧拼写（`MANUAL_ENTRY` / `LAB_REPORT`）⇒ 旧 CHECK 放行；
    3. `alembic upgrade head`（= p10_017）⇒ 回填 + 换 CHECK ⇒
       - 旧行已变成新拼写；
       - 旧拼写**再也写不进去**（CHECK 即时校验）。

    无 PG ⇒ **skip**。⚠️ 引擎级验证**必须**在发布前经 `scripts/pytest_pg.sh`
    手动跑（唯一入口）⇒ 平时这里的绿灯**证明不了**它跑过。
    """
    import os
    import subprocess
    import sys
    import uuid

    url = _pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL（DATABASE_URL / .env）—— "
            "引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = f"iso_p10_017_{uuid.uuid4().hex[:8]}"
    root = Path(__file__).resolve().parents[2]

    script = f"""
import asyncio, os, re
os.environ["DATABASE_URL"] = re.sub(
    r"(\\?|$)", r"?options=-csearch_path={schema}\\1", os.environ["DATABASE_URL"], count=1
)
from alembic import command
from alembic.config import Config
cfg = Config("alembic.ini")
command.upgrade(cfg, "p10_016")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        # ⚠️ 隔离 schema 里把 FK 拆掉 —— 否则插不进「没有真实项目」的物流行
        await conn.execute(text("ALTER TABLE streams DROP CONSTRAINT IF EXISTS fk_streams_project_id_projects"))
        await conn.execute(text("ALTER TABLE streams DROP CONSTRAINT IF EXISTS fk_streams_workspace_id_workspaces"))
        for i, old in enumerate(("MANUAL_ENTRY", "LAB_REPORT")):
            await conn.execute(
                text(
                    "INSERT INTO streams (stream_id, project_id, workspace_id, stream_name, "
                    "data_mode, source_type, source, sign_status, approval_depth, record_hash) "
                    "VALUES (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), :name, "
                    "'CHEMICAL', :old, 'MANUAL', 'DRAFT', 0, '') "
                ),
                {{"name": f"S-OLD-{{i}}", "old": old}},
            )
    await engine.dispose()

asyncio.run(main())

# ⇒ 换约束 + 回填
command.upgrade(cfg, "head")

async def check():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text("SELECT source_type FROM streams ORDER BY stream_name")
            )
        ).all()
        values = [r[0] for r in rows]
        assert values == ["MANUAL", "LAB"], values
        # ⚠️ 新 CHECK 必须拒写旧拼写
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        "INSERT INTO streams (stream_id, project_id, workspace_id, stream_name, "
                        "data_mode, source_type, source, sign_status, approval_depth, record_hash) "
                        "VALUES (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'S-BAD', "
                        "'CHEMICAL', 'MANUAL_ENTRY', 'MANUAL', 'DRAFT', 0, '')"
                    )
                )
        except Exception:
            pass
        else:
            raise AssertionError("新 CHECK 没拦住旧拼写")
        # ⇒ ck_streams_source_valid 必须**原封不动**
        defn = (
            await conn.execute(
                text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conname = 'ck_streams_source_valid'"
                )
            )
        ).first()
        assert defn is not None and "EXCEL" in defn[0], defn
    await engine.dispose()

asyncio.run(check())
print("P10_017_ENGINE_OK")
"""

    cleanup = None
    try:
        create_schema_script = """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA %s" % SCHEMA))
    await engine.dispose()
asyncio.run(main())
""" % schema
        result = subprocess.run(
            [sys.executable, "-c", create_schema_script],
            env={**os.environ, "BASE_PG_URL": url},
            cwd=root,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert result.returncode == 0, f"CREATE SCHEMA 失败:\n{result.stderr}"

        result = subprocess.run(
            [sys.executable, "-c", script],
            env={**os.environ, "DATABASE_URL": url},
            cwd=root,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, (
            f"升级/断言失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "P10_017_ENGINE_OK" in result.stdout
    finally:
        drop_schema_script = """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS %s CASCADE" % SCHEMA))
    await engine.dispose()
asyncio.run(main())
""" % schema
        cleanup = subprocess.run(
            [sys.executable, "-c", drop_schema_script],
            env={**os.environ, "BASE_PG_URL": url},
            cwd=root,
            capture_output=True,
            text=True,
            timeout=120,
        )
    assert cleanup is not None and cleanup.returncode == 0, (
        f"DROP SCHEMA {schema} 失败（隔离 schema 可能残留在库里）:\n"
        f"{cleanup.stdout}\n{cleanup.stderr}"
    )
