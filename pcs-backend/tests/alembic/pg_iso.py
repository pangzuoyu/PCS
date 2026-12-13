"""真 PG 上的**隔离 schema** 工具（引擎级迁移验证用 · 2026-12-13）。

## 为什么要有它

批 1 的两条引擎级迁移用例（`p10_017` 的两半）**在写出来之后从未真的跑过**
⇒ ⇒ ⇒ 一跑就炸。炸的原因不是迁移坏了，是**测试自己**的隔离 schema
脚手架坏了：

| 坏法 | 症状 | 为什么会坏 |
|---|---|---|
| `re.sub(r"(\\?|$)", … "\\1")` | `no schema has been selected to create in` | `"\1"`（**非** raw 串）⇒ `\1` 变成 **chr(1)** ⇒ ⇒ ⇒ **分组引用丢了** ⇒ URL 里多了个控制字符 ⇒ PG 的 `search_path` 指向**不存在的 schema** ⇒ ⇒ ⇒ 塌成空 |
| 模板串里同时有 `%s`（占位）与 `% SCHEMA`（**表达式**） | `TypeError: not enough arguments for format string` | `%`-格式化把 `% S` 也当成了转换符 ⇒ ⇒ ⇒ 模板还没用上就炸 |

⇒ ⇒ ⇒ 本模块把**两件容易错的事**收成一处：

1. **URL 加 `search_path`**（`iso_url`）—— 不再用 `re.sub` + 分组引用；
2. **建 / 删隔离 schema**（`create_schema` / `drop_schema`）—— 进程内直接做，
   不再靠 `%`-格式化模板 ⇒ ⇒ ⇒ 那类事故从根上没了。

## ⚠️ 为什么 alembic 那一段仍要**开子进程**

`alembic/env.py` 用 `settings.database_url` **覆盖** `sqlalchemy.url`
⇒ ⇒ ⇒ 而 `settings` 是 pydantic 的**缓存实例**
⇒ ⇒ ⇒ 同一进程里改 `os.environ['DATABASE_URL']` **不生效**
⇒ ⇒ ⇒ 必须**独立进程**跑 alembic ⇒ ⇒ ⇒ `run_python` 就是干这个的。

⚠️ **口令不许出现在命令行** ⇒ ⇒ ⇒ URL 一律走**环境变量**。
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def pg_url() -> str | None:
    """PostgreSQL URL：`DATABASE_URL` 环境变量优先，否则 `.env`。

    ⚠️ **口令只在环境变量 / `.env` 里** ⇒ ⇒ ⇒ 不出现在命令行。

    ⚠️⚠️ **只认「白名单里的测试库」** —— `.env` 里那个是**开发库**（`pcs`）
    ⇒ ⇒ ⇒ 本模块会在库里**建 / 删 schema** ⇒ ⇒ ⇒ 万一有人在开发库上
    手动跑这些用例 ⇒ ⇒ ⇒ 就是在开发库上动 DDL ⇒ ⇒ ⇒ 故**走
    `app.core.db_guard` 的白名单**（`pcs_pgtest` / `pcs_test`）
    ⇒ ⇒ ⇒ 不在白名单 ⇒ 直接当作「没有 PG」（⇒ 用例 skip ⇒ 什么都不做）。
    """
    from app.core.db_guard import ALLOWED_LANE_DATABASES, db_name_from_url

    url = os.environ.get("DATABASE_URL")
    if not url:
        env_file = BACKEND_ROOT / ".env"
        if env_file.exists():
            from dotenv import dotenv_values

            url = dotenv_values(env_file).get("DATABASE_URL")
    if not url or not url.startswith("postgres"):
        return None
    if db_name_from_url(url) not in ALLOWED_LANE_DATABASES:
        return None
    return url


def iso_url(url: str, schema: str) -> str:
    """给 URL 加上 `options=-csearch_path=<schema>`。

    ⚠️ **幂等**：URL 里已有查询串 ⇒ 用 `&` 接着加（不是 `?`）。
    ⚠️ **不用 `re.sub` + `\\1`** ⇒ ⇒ ⇒ 那条路的分组引用会被非 raw 串吃掉
    （见模块 docstring 的「坏法」表）。
    """
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}options=-csearch_path={schema}"


def new_schema(prefix: str) -> str:
    """一个新的隔离 schema 名（`prefix` + 8 位随机十六进制）。"""
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


async def create_schema(url: str, schema: str) -> None:
    """建隔离 schema（进程内 ⇒ 不受 pydantic 缓存影响）。"""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(url)
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"CREATE SCHEMA {schema}"))
    finally:
        await engine.dispose()


async def drop_schema(url: str, schema: str) -> None:
    """删隔离 schema（**必须**在 finally 里调 ⇒ 不留残留在库里）。"""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(url)
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
    finally:
        await engine.dispose()


def run_python(code: str, env: dict[str, str], *, timeout: int = 600) -> subprocess.CompletedProcess:
    """在**独立进程**里跑一段 Python（alembic 迁移必须这么跑）。

    ⚠️ `cwd=BACKEND_ROOT` ⇒ ⇒ ⇒ `alembic.ini` 与 `alembic/` 能被找到。
    """
    return subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, **env},
        cwd=BACKEND_ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
