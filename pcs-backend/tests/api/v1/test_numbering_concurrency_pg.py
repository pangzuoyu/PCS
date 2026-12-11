"""`next_value` 并发**首调**的真行锁验证（PG 车道 · TODO-231）。

## 缺陷（原）

`NumberingService.next_value` 先 `SELECT ... FOR UPDATE` 那行序列 ⇒ ⇒ ⇒
**行不存在 ⇒ 锁不到任何东西**（`FOR UPDATE` 锁的是**已存在的行**）⇒ ⇒ ⇒
两个并发首调**都**走到 `add()` ⇒ ⇒ ⇒ 撞
`uq_doc_no_sequences_proj_template_scope` ⇒ ⇒ ⇒ `IntegrityError`
**未被捕获** ⇒ ⇒ ⇒ 冒到 API 层 ⇒ ⇒ ⇒ **500**。

⚠️ 「首次取号」是**最常见**的路径（每个新 scope 的第一次）⇒ ⇒ ⇒
这不是罕见的边角 ⇒ ⇒ ⇒ 而「取号失败」= **整笔业务落不了编号**。

## 为什么必须真 PG

SQLite 把 `SELECT ... FOR UPDATE` 编译成空串 ⇒ 单测里的「并发」只是
**顺序执行** ⇒ 证明不了行锁 ⇒ ⇒ ⇒ 真并发必须在 PG 上用**两个连接**跑。

⚠️ `pg` marker 的用例平时被 `pytest.skip` 静默跳过 ⇒ 绿灯**证明不了**
它们跑过 ⇒ **必须**经 `scripts/pytest_pg.sh`（唯一入口）跑。

## 隔离 schema（不碰开发库）

沿用 `tests/api/v1/test_deliverable_sign_concurrency_pg.py` 的做法：
建一个隔离 schema ⇒ 在它上面 `alembic upgrade head` ⇒ 用
`options=-csearch_path=<schema>` 让应用连到它 ⇒ 测完 `DROP SCHEMA ... CASCADE`
⇒ 开发库一个字节都不动。

⚠️ **口令不上命令行** ⇒ URL 只在**进程内**派生（`DATABASE_URL` 环境变量
传给子进程，不出现在 argv 里）。

## 判据

**两个并发首调 ⇒ 两个不同的号（1 与 2）⇒ 且没有任何一个抛错**
⇒ ⇒ ⇒ 「不撞 500」+「不丢号」两件事一起钉。
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

# ⚠️ 本文件在 `tests/api/v1/` ⇒ `parents[3]` = 仓库根（alembic 子进程的 cwd）
ROOT = Path(__file__).resolve().parents[3]


def _pg_url() -> str | None:
    """PostgreSQL URL：`DATABASE_URL` 环境变量优先，否则 `.env`。"""
    url = os.environ.get("DATABASE_URL")
    if not url:
        env_file = ROOT / ".env"
        if env_file.exists():
            from dotenv import dotenv_values

            url = dotenv_values(env_file).get("DATABASE_URL")
    return url if url and url.startswith("postgres") else None


@pytest.mark.pg
def test_concurrent_first_next_value_yields_two_distinct_numbers():
    """两个连接**同时**首调同一 scope ⇒ **两个不同的号**且**都不抛错**。

    ⚠️ **判据是「集合」** ⇒ ⇒ ⇒ 缺陷的形状是「一个 500 + 一个 1」
    ⇒ ⇒ ⇒ 而修好后是「1 与 2 各一个」⇒ ⇒ ⇒ 两个都拿到了、且不重复。
    """
    url = _pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL —— 引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = f"iso_num_{uuid.uuid4().hex[:8]}"
    scoped_url = url + ("&" if "?" in url else "?") + f"options=-csearch_path={schema}"
    script = r'''
import asyncio, os, uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.config_domain import DocNoSequence, NumberingTemplate
from app.models.project import Project, Workspace
from app.services.numbering_service import NumberingService


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        ws = Workspace(workspace_type="FORMAL", name="ws-num-conc")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-NUM",
            project_name="并发取号",
            owner_company="业主",
            location="地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.flush()
        tpl = NumberingTemplate(
            template_name="并发取号模板",
            description="DELIVERABLE",
            segments_json=["project_no", "-", "seq"],
            separator="-",
            status="ACTIVE",
        )
        db.add(tpl)
        await db.commit()
        pid = proj.project_id
        tid = tpl.template_id

    # ⚠️ **两个连接**（两个 session）⇒ 同库不同事务 ⇒ 行锁真的互斥。
    # ⚠️ **同一个 scope** ⇒ ⇒ ⇒ 两边都撞「首次取号」这条路径。
    async def take_once():
        async with maker() as s:
            try:
                v = await NumberingService(s).next_value(
                    pid, tid, "conc_scope")
                await s.commit()
                return str(v)
            except Exception as e:  # noqa: BLE001 —— 失败信息要能读出来
                return f"ERR:{type(e).__name__}:{e}"

    results = await asyncio.gather(take_once(), take_once())
    print("RESULTS:", results)

    async with maker() as s:
        row = (await s.execute(
            select(DocNoSequence).where(DocNoSequence.scope_key == "conc_scope")
        )).scalar_one()
        print("FINAL_VALUE:", row.current_value)

    await engine.dispose()
    print("NUM_CONC_OK")


asyncio.run(main())
'''

    try:
        created = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA " + os.environ["ISO_SCHEMA"]))
    await engine.dispose()
asyncio.run(main())
""",
            ],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert created.returncode == 0, f"CREATE SCHEMA 失败:\n{created.stderr}"

        upgraded = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import os
from alembic import command
from alembic.config import Config
cfg = Config("alembic.ini")
command.upgrade(cfg, "head")
print("UPGRADE_OK")
""",
            ],
            env={**os.environ, "DATABASE_URL": scoped_url},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert upgraded.returncode == 0, f"alembic upgrade 失败:\n{upgraded.stderr}"
        assert "UPGRADE_OK" in upgraded.stdout, upgraded.stdout

        result = subprocess.run(
            [sys.executable, "-c", script],
            env={**os.environ, "DATABASE_URL": scoped_url},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, (
            f"并发脚本失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "NUM_CONC_OK" in result.stdout, result.stdout

        # ---- 判据（**集合**级） ------------------------------------------
        results = _parse(result.stdout, "RESULTS:")
        assert sorted(results) == ["1", "2"], (
            f"两个并发首调不是「1 与 2 各一个」⇒ ⇒ ⇒ "
            f"要么有一个撞了唯一约束（500）、要么丢了号：{results}"
        )
        final = _parse_one(result.stdout, "FINAL_VALUE:")
        assert final == 2, f"库里那行的 current_value 应为 2，实得 {final}"
    finally:
        cleanup = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import asyncio, os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
async def main():
    engine = create_async_engine(os.environ["BASE_PG_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS " + os.environ["ISO_SCHEMA"] + " CASCADE"))
    await engine.dispose()
asyncio.run(main())
""",
            ],
            env={**os.environ, "BASE_PG_URL": url, "ISO_SCHEMA": schema},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert cleanup is not None and cleanup.returncode == 0, (
            f"DROP SCHEMA {schema} 失败（隔离 schema 可能残留在库里）:\n"
            f"{cleanup.stdout}\n{cleanup.stderr}"
        )


def _parse(stdout: str, tag: str) -> list[str]:
    """从子进程 stdout 里取一行 `TAG: [...]` ⇒ 解析成列表。"""
    import ast

    for line in stdout.splitlines():
        if line.startswith(tag):
            return list(ast.literal_eval(line[len(tag) :].strip()))
    raise AssertionError(f"子进程 stdout 里没有 `{tag}` 行：\n{stdout}")


def _parse_one(stdout: str, tag: str) -> int:
    """从子进程 stdout 里取一行 `TAG: n` ⇒ 解析成整数。"""
    for line in stdout.splitlines():
        if line.startswith(tag):
            return int(line[len(tag) :].strip())
    raise AssertionError(f"子进程 stdout 里没有 `{tag}` 行：\n{stdout}")
