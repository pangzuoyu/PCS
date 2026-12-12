"""p10_017 步骤 ⑤⑥：**注册表键 → 类名**的回填守卫（TODO-055 / TODO-062）。

## 缺陷是什么

`RECORD_TYPE_REGISTRY` 的键是「**注册表键**」，而**写库那一侧**
（`app/services/lineage.py::LineageTracker.track`）写的是
**`record.__class__.__name__`**（**类名**）：

```python
entry = DataLineage(record_type=record.__class__.__name__, ...)
```

⇒ ⇒ ⇒ 键**必须**是类名才匹配得上
⇒ ⇒ ⇒ 而 `RECORD_TYPE_REGISTRY` 的 **5 个键不是类名**
（`cv_result` / `restriction_result` / `flare_system_result` /
`cooling_tower_result` / `psychro_result`）
⇒ ⇒ ⇒ **这 5 个类型的血缘行永远查不到**。

同样的错在 `cia_engine.REGISTRY`（**3 个键**）：
`config_asset` / `config_version` / `equipment_list`
⇒ ⇒ ⇒ 反向传播路由 `REGISTRY.get(record_type)` **永远返回 None**
⇒ ⇒ ⇒ 那三类记录**永远不会被标 STALE**（静默跳过）。

## 本文件断什么

1. **静态**：迁移里那 8 个重命名对（5 + 3）都在；
2. **静态**：回填**只动「存注册表键」的列** ⇒ ⇒ ⇒ 存类名的列
   （血缘 / 快照 / 交付绑定 / 变更通知）**一个都不许动**
   （动错列 = 把血缘链打断，**静默**）；
3. **运行时**：假 `op` 真调 `upgrade()` ⇒ ⇒ ⇒ 每个键 × 每张列都有 UPDATE；
4. **正向**：注册表的键 **== 类名**（不是「旧键不在了」这种反向断言）；
5. **引擎级**（真 PG · 隔离 schema · `pg` 标记）：跑完 p10_017 后
   存注册表键的列里**一个旧蛇形键都不剩**。

⚠️ **反向断言不够**：旧键「不在了」也可能是「**整张表被清空了**」造成的
⇒ ⇒ ⇒ 这里断的是**正向同形**（键 == 类名）+ **存量行确实被改写**。
"""

from __future__ import annotations

import ast
import json
import re
import uuid
from pathlib import Path

import pytest

from app.services.calc_lineage import RECORD_TYPE_REGISTRY
from app.services.cia_engine import REGISTRY as CIA_REGISTRY

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_017_stream_source_vocab_rename.py"
)

#: `RECORD_TYPE_REGISTRY` 的 5 个旧蛇形键 → 类名。
REGISTRY_KEY_RENAME = (
    ("cv_result", "CvResult"),
    ("restriction_result", "RestrictionResult"),
    ("flare_system_result", "FlareSystemResult"),
    ("cooling_tower_result", "CoolingTowerResult"),
    ("psychro_result", "PsychroResult"),
)

#: `cia_engine.REGISTRY` 的 3 个旧键 → 类名。
CIA_REGISTRY_RENAME = (
    ("config_asset", "ConfigAsset"),
    ("config_version", "ConfigVersion"),
    ("equipment_list", "EquipmentList"),
)

#: **存「注册表键」的列** —— 回填**只**动这几张。
REGISTRY_KEY_COLUMNS = (
    ("audit_logs", "resource_type"),
    ("record_comments", "record_type"),
)

#: **存类名的列** —— 一个都**不许**被回填（动错列 = 打断血缘链 · 静默）。
CLASS_NAME_COLUMNS = (
    ("data_lineage", "record_type"),
    ("record_change_snapshots", "record_type"),
    ("deliverable_record_bindings", "record_type"),
    ("change_notice_details", "source_record_type"),
)


# ---------------------------------------------------------------------------
# ① 静态：迁移里有那 8 对重命名
# ---------------------------------------------------------------------------


def _migration_source() -> str:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    return MIGRATION.read_text(encoding="utf-8")


def _migration_tree() -> ast.Module:
    return ast.parse(_migration_source(), filename=str(MIGRATION))


def test_迁移文件里那8对重命名都在():
    src = _migration_source()
    for old, new in REGISTRY_KEY_RENAME + CIA_REGISTRY_RENAME:
        assert f'"{old}"' in src, f"迁移里没有旧键 {old}"
        assert f'"{new}"' in src, f"迁移里没有新键 {new}"


def test_回填只动存注册表键的列():
    """⚠️ **动错列 = 把血缘链打断（静默）**。

    ⇒ ⇒ ⇒ `data_lineage` / `record_change_snapshots` /
    `deliverable_record_bindings` / `change_notice_details` 这几张
    **存类名**的表**一个都不许**出现在「回填列」清单里。
    """
    tree = _migration_tree()
    columns: set[tuple[str, str]] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == (
            "_REGISTRY_KEY_COLUMNS"
        ):
            for elt in node.value.elts:
                table, column = elt.elts
                columns.add((table.value, column.value))
    assert columns == set(REGISTRY_KEY_COLUMNS), columns
    for table, column in CLASS_NAME_COLUMNS:
        assert (table, column) not in columns, (
            f"{table}.{column} 存的是**类名** ⇒ 不许被注册表键的回填碰到"
        )


# ---------------------------------------------------------------------------
# ② 运行时：假 `op` 真调 `upgrade()`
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
    import importlib.util

    spec = importlib.util.spec_from_file_location("p10_017_migration", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(direction: str) -> list[str]:
    module = _load_migration_module()
    fake = _FakeOp()
    module.op = fake
    getattr(module, direction)()
    return fake.statements


def test_upgrade为每个键在每张注册表键的列上都发UPDATE():
    statements = _run("upgrade")
    for old, new in REGISTRY_KEY_RENAME:
        for table, column in REGISTRY_KEY_COLUMNS:
            hit = [
                s
                for s in statements
                if "UPDATE" in s
                and f"'{old}'" in s
                and f"'{new}'" in s
                and table in s
                and column in s
            ]
            assert hit, f"{table}.{column} 上没有 {old} → {new} 的 UPDATE"


def test_upgrade把cia旧键在data_lineage上改成类名():
    statements = _run("upgrade")
    for old, new in CIA_REGISTRY_RENAME:
        hit = [
            s
            for s in statements
            if "UPDATE" in s and "data_lineage" in s
            and f"'{old}'" in s and f"'{new}'" in s
        ]
        assert hit, f"data_lineage 上没有 {old} → {new} 的 UPDATE"


def test_upgrade不回填存类名的列():
    """⚠️ `data_lineage` **只**许被 cia 那 3 个键碰 ⇒ ⇒ ⇒ 其余 5 个键不许。"""
    statements = _run("upgrade")
    for old, new in REGISTRY_KEY_RENAME:
        for s in statements:
            if "UPDATE" in s and "data_lineage" in s:
                assert f"'{old}'" not in s, (
                    f"注册表键 {old} 不许回填 data_lineage（那儿存的是**类名**）"
                )
                assert f"'{new}'" not in s


def test_downgrade反向回填():
    statements = _run("downgrade")
    for old, new in REGISTRY_KEY_RENAME:
        for table, column in REGISTRY_KEY_COLUMNS:
            hit = [
                s
                for s in statements
                if "UPDATE" in s
                and f"'{new}'" in s
                and f"'{old}'" in s
                and table in s
                and column in s
            ]
            assert hit, f"{table}.{column} 上没有 {new} → {old} 的反向 UPDATE"


# ---------------------------------------------------------------------------
# ③ 正向：注册表的键 **== 类名**
# ---------------------------------------------------------------------------


def test_RECORD_TYPE_REGISTRY的键全部等于类名():
    """⚠️ **正向**断言 —— 键与写库那一侧（`cls.__name__`）**逐字同形**。"""
    offenders = {
        key: model.__name__
        for key, model in RECORD_TYPE_REGISTRY.items()
        if key != model.__name__
    }
    assert not offenders, f"这些键与类名不同形：{offenders}"


def test_cia_engine的REGISTRY键全部等于类名():
    offenders = {
        key: model.__name__ for key, model in CIA_REGISTRY.items() if key != model.__name__
    }
    assert not offenders, f"这些键与类名不同形：{offenders}"


def test_旧的5个蛇形键不再是任何注册表的键():
    """旧键**整个消失** ⇒ ⇒ ⇒ 不留「别名」⇒ ⇒ ⇒ 不会两套拼写并存。"""
    stale = {old for old, _ in REGISTRY_KEY_RENAME}
    assert not (stale & set(RECORD_TYPE_REGISTRY)), stale & set(RECORD_TYPE_REGISTRY)
    assert not (stale & set(CIA_REGISTRY)), stale & set(CIA_REGISTRY)


def test_cia的3个旧键不再是任何注册表的键():
    stale = {old for old, _ in CIA_REGISTRY_RENAME}
    assert not (stale & set(RECORD_TYPE_REGISTRY)), stale & set(RECORD_TYPE_REGISTRY)
    assert not (stale & set(CIA_REGISTRY)), stale & set(CIA_REGISTRY)


# ---------------------------------------------------------------------------
# ④ 引擎级（真 PG · 隔离 schema）—— 唯一入口 `scripts/pytest_pg.sh`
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
def test_p10_017_backfills_registry_keys_on_real_postgres():
    """⚠️ 真 PG 上走一遍：**存量旧键 → 类名**。

    三段：
    1. `alembic upgrade p10_016` ⇒ 造出**改名前**的 schema；
    2. 往**存注册表键的两张表**塞旧蛇形键 ⇒
       （`audit_logs` 的外键很重 ⇒ 用**不建外键**的隔离 schema + 直插）；
    3. `alembic upgrade head`（= p10_017）⇒ 回填 ⇒
       **旧键一个都不剩**，且**类名**都在。

    无 PG ⇒ **skip**。⚠️ 引擎级验证**必须**在发布前经 `scripts/pytest_pg.sh`
    手动跑（唯一入口）⇒ 平时这里的绿灯**证明不了**它跑过。
    """
    import os
    import subprocess
    import sys

    url = _pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL（DATABASE_URL / .env）—— "
            "引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = f"iso_p10_017k_{uuid.uuid4().hex[:8]}"
    root = Path(__file__).resolve().parents[2]

    # ⚠️ **脚本里不插 Python 字面量** ⇒ ⇒ ⇒ 走 **JSON 环境变量**
    #    （f-string 里嵌引号 / 集合推导会炸语法，且插值出的字面量不可靠）。
    script = '''
import asyncio, json, os, re
os.environ["DATABASE_URL"] = re.sub(
    r"(\\?|$)", r"?options=-csearch_path=" + os.environ["ISO_SCHEMA"] + "\\1",
    os.environ["DATABASE_URL"], count=1
)
from alembic import command
from alembic.config import Config
cfg = Config("alembic.ini")
command.upgrade(cfg, "p10_016")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

PAIRS = json.loads(os.environ["PAIRS_JSON"])
OLD = [old for old, _ in PAIRS]
NEW = [new for _, new in PAIRS]
COLUMNS = json.loads(os.environ["COLUMNS_JSON"])

async def seed():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        # ⚠️ audit_logs 有 user_id 外键 ⇒ 隔离 schema 里没有 users 行 ⇒ 拆掉
        for c in conn.execute(text(
            "SELECT conname FROM pg_constraint WHERE conrelid = 'audit_logs'::regclass"
        )).all():
            await conn.execute(
                text("ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS " + c[0])
            )
        for old in OLD:
            await conn.execute(
                text(
                    "INSERT INTO audit_logs (audit_id, user_id, action, resource_type, "
                    "resource_id, detail_json, occurred_at) "
                    "VALUES (gen_random_uuid(), gen_random_uuid(), 'RECORD_EDITED', :old, "
                    "gen_random_uuid(), '{}'::jsonb, now())"
                ),
                {"old": old},
            )
            await conn.execute(
                text(
                    "INSERT INTO record_comments (comment_id, record_type, record_id, body, "
                    "author_id, created_at) "
                    "VALUES (gen_random_uuid(), :old, gen_random_uuid(), 'x', "
                    "gen_random_uuid(), now())"
                ),
                {"old": old},
            )
    await engine.dispose()

asyncio.run(seed())

command.upgrade(cfg, "head")

async def check():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as conn:
        for table, column in COLUMNS:
            rows = (
                await conn.execute(
                    text(
                        "SELECT DISTINCT " + column + " FROM " + table
                        + " WHERE " + column + " = ANY(:old)"
                    ),
                    {"old": OLD},
                )
            ).all()
            assert not rows, (table, column, rows)
            rows = (
                await conn.execute(
                    text("SELECT DISTINCT " + column + " FROM " + table)
                )
            ).all()
            got = {r[0] for r in rows}
            assert got <= set(NEW), (table, column, got)
    await engine.dispose()

asyncio.run(check())
print("P10_017_REGISTRY_OK")
'''

    cleanup = None
    try:
        create_schema_script = '''
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA " + os.environ["ISO_SCHEMA"]))
    await engine.dispose()
asyncio.run(main())
'''
        result = subprocess.run(
            [sys.executable, "-c", create_schema_script],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=root,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert result.returncode == 0, f"CREATE SCHEMA 失败:\n{result.stderr}"

        result = subprocess.run(
            [sys.executable, "-c", script],
            env={
                **os.environ,
                "DATABASE_URL": url,
                "ISO_SCHEMA": schema,
                "PAIRS_JSON": json.dumps(list(REGISTRY_KEY_RENAME)),
                "COLUMNS_JSON": json.dumps([list(c) for c in REGISTRY_KEY_COLUMNS]),
            },
            cwd=root,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, (
            f"升级/断言失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "P10_017_REGISTRY_OK" in result.stdout
    finally:
        drop_schema_script = '''
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(
            text("DROP SCHEMA IF EXISTS " + os.environ["ISO_SCHEMA"] + " CASCADE")
        )
    await engine.dispose()
asyncio.run(main())
'''
        cleanup = subprocess.run(
            [sys.executable, "-c", drop_schema_script],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=root,
            capture_output=True,
            text=True,
            timeout=120,
        )
    assert cleanup is not None and cleanup.returncode == 0, (
        f"DROP SCHEMA {schema} 失败（隔离 schema 可能残留在库里）:\n"
        f"{cleanup.stdout}\n{cleanup.stderr}"
    )
