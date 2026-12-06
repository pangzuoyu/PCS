"""真库车道的**库管理**（建库 · 删库 · 跑 alembic）—— 一处真相源。

## 谁用它

- `scripts/ensure_lane_db.py` —— 车道自检（库不存在就建 · 已存在就对齐到 head）
- `tests/models/test_alembic_roundtrip.py` —— round-trip **自建 scratch 库**
  （⇒ ⇒ 与数据无关 ⇒ ⇒ 不会「随库变脏而再次失效」）

两处都要「连管理库 → 建/删库 → 跑 alembic」⇒ ⇒ 一份实现，不各写各的。

## ⚠️ 为什么 alembic 必须跑在**子进程**里

`alembic/env.py:18` 会 `config.set_main_option("sqlalchemy.url", settings.database_url)`
⇒ ⇒ 而 `get_settings()` 是 `@lru_cache` 的 **pydantic 缓存实例**
⇒ ⇒ **同一进程内**改 `os.environ["DATABASE_URL"]` 对**已经缓存**的 settings **无效**
⇒ ⇒ ⇒ 换库跑迁移**必须**起子进程（子进程里 settings 重新读环境变量）。

⚠️ 这条与 `.wolf/cerebrum.md` 的既有教训同形状：**alembic 验多个库 ⇒ 一库一个进程**
⇒ ⇒ 本模块**每次调用都起新进程**（不缓存 settings）。

## ⚠️ 口令只在内存/环境变量里

URL 由 `os.environ` 在**进程内**拼 ⇒ ⇒ 口令**不进命令行**（会被权限分类器拦，
也会进 shell 历史）。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]

#: 管理库名（PG 的约定库 ⇒ 连它才能 CREATE/DROP DATABASE）。
ADMIN_DB = "postgres"


def database_url(user: str, password: str, port: str, db_name: str) -> str:
    """拼车道用的库 URL（**口令只在内存里**）。"""
    return f"postgresql+psycopg://{user}:{password}@localhost:{port}/{db_name}"


def _admin_conninfo(base_url: str) -> str:
    """把库 URL 换成**同一台服务器**上的管理库连接串（psycopg 认的格式）。"""
    url = make_url(base_url)
    admin = url.set(drivername="postgresql", database=ADMIN_DB)
    return admin.render_as_string(hide_password=False)


def _connect_admin(base_url: str):
    """连管理库（autocommit ⇒ CREATE/DROP DATABASE 不在事务块里）。"""
    import psycopg

    return psycopg.connect(_admin_conninfo(base_url), autocommit=True)


def database_exists(base_url: str, db_name: str) -> bool:
    """目标库是否已存在。"""
    with _connect_admin(base_url) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        return cur.fetchone() is not None


def create_database(base_url: str, db_name: str) -> None:
    """建库（幂等前置由调用方判 `database_exists`）。"""
    from psycopg import sql

    with _connect_admin(base_url) as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))


def drop_database(base_url: str, db_name: str) -> None:
    """删库（`IF EXISTS` ⇒ 幂等）。"""
    from psycopg import sql

    with _connect_admin(base_url) as conn, conn.cursor() as cur:
        cur.execute(
            sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(db_name))
        )


def run_alembic(base_url: str, *args: str) -> None:
    """在**子进程**里跑 alembic（换库 ⇒ 必须换进程，见模块 docstring）。

    ⚠️ `DATABASE_URL` 走**环境变量** ⇒ ⇒ 口令不进命令行。
    """
    env = dict(os.environ)
    env["DATABASE_URL"] = base_url
    env["TEST_DATABASE_URL"] = base_url
    subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=str(BACKEND_DIR),
        env=env,
        check=True,
    )
