"""「同一交付物内**数字 rev** 唯一」—— **真 PG** 上的谓词语义与并发
（PG 车道 · TODO-254 · 迁移 `p10_010`）。

## 为什么默认车道不够

默认车道（`tests/services/test_deliverable_versions_numeric_rev_unique.py`）
跑的是 **SQLite** ⇒ ⇒ ⇒ 命中的是 ORM 里的 `sqlite_where`
（`rev <> '' AND rev NOT GLOB '*[^0-9]*'`）⇒ ⇒ ⇒ **它只是 PG 那个正则
`rev ~ '^[0-9]+$'` 的近似** ⇒ ⇒ ⇒ 两个方言的语义**必须各自验**
⇒ ⇒ ⇒ 「SQLite 上绿」**证明不了**「PG 上绿」。

⇒ ⇒ ⇒ 本文件验三件在真 PG 上才能验的事：

① **谓词语义**：重复的**数字** rev 被拒（PG 的 `~` 正则）；
② **不该拦的没拦**：重复的**字母** rev（`A1`）/ **复合** rev（`0A`）/
   **跨交付物**的同数字 rev **都放行**（⇒ ⇒ ⇒ 谓词没写宽）；
③ **并发**：两个连接**同时**插同一个 `(deliverable_id, rev)`
   ⇒ ⇒ ⇒ **恰好一个成功**（这正是 `_next_rev`「先查后写」挡不住的那个窗口
   ⇒ ⇒ ⇒ DB 兜底必须是**真约束**而不是「碰巧不撞」）。

## 隔离 schema（不碰开发库）

沿用批 D / 批 E 的做法：建隔离 schema ⇒ 在它上面 `alembic upgrade head`
⇒ 用 `options=-csearch_path=<schema>` 连过去 ⇒ 测完 `DROP SCHEMA ... CASCADE`
⇒ 开发库一个字节都不动。

⚠️ **口令不上命令行** ⇒ URL 只在**进程内**派生（`DATABASE_URL` 环境变量传给
子进程，不出现在 argv 里）。

⚠️ `pg` marker 的用例平时被 `pytest.skip` 静默跳过 ⇒ 绿灯**证明不了**
它们跑过 ⇒ **必须**经 `scripts/pytest_pg.sh`（唯一入口）跑。
"""
from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

# ⚠️ 本文件在 `tests/services/` ⇒ `parents[2]` = `pcs-backend/`（alembic 子进程的 cwd）
ROOT = Path(__file__).resolve().parents[2]


def _pg_url() -> str | None:
    """PostgreSQL URL：`DATABASE_URL` 环境变量优先，否则 `.env`。"""
    url = os.environ.get("DATABASE_URL")
    if not url:
        env_file = ROOT / ".env"
        if env_file.exists():
            from dotenv import dotenv_values

            url = dotenv_values(env_file).get("DATABASE_URL")
    return url if url and url.startswith("postgres") else None


_SCRIPT = r'''
import asyncio, os, uuid

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    SignatureMatrix,
)
from app.models.project import Project, User, Workspace


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        u = User(username="rev254-user", display_name="版本唯一性测试", roles=["DESIGNER"])
        db.add(u)
        await db.flush()
        actor = u.user_id
        ws = Workspace(workspace_type="FORMAL", name="ws-rev-254")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-254",
            project_name="数字 rev 唯一性",
            owner_company="业主",
            location="地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.flush()
        matrix = SignatureMatrix(
            matrix_name="签署矩阵 254",
            module="*",
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            steps_json=[],
            status="ACTIVE",
        )
        db.add(matrix)
        await db.flush()

        def _d(tag):
            return Deliverable(
                matrix_id=matrix.matrix_id,
                project_id=proj.project_id,
                deliverable_type="CALCULATION_BOOK",
                scope_type="CUSTOM",
                scope_value=str(uuid.uuid4())[:8],
                doc_no="CB-254-" + tag + "-" + str(uuid.uuid4())[:4],
                doc_no_mode="MANUAL",
                title="数字 rev 唯一性 " + tag,
                current_rev="0",
                version_purpose="ISSUED_FOR_CONSTRUCTION",
            )

        d1 = _d("D1")
        d2 = _d("D2")
        db.add_all([d1, d2])
        await db.flush()
        did1 = d1.deliverable_id
        did2 = d2.deliverable_id
        await db.commit()

    async def add_version(did, rev):
        """插一行版本 ⇒ 返回 'OK' 或 'INTEGRITY_ERROR'。"""
        async with maker() as s:
            try:
                s.add(
                    DeliverableVersion(
                        deliverable_id=did,
                        rev=rev,
                        version_purpose="ISSUED_FOR_CONSTRUCTION",
                        version_description="版本 " + rev,
                        record_snapshot_json={},
                        signature_summary_json={},
                        created_by=actor,
                    )
                )
                await s.commit()
                return "OK"
            except IntegrityError:
                await s.rollback()
                return "INTEGRITY_ERROR"

    # ① 同一交付物、同**数字** rev ⇒ 必须被拒
    print("DUP_NUMERIC_1ST:", await add_version(did1, "1"))
    print("DUP_NUMERIC_2ND:", await add_version(did1, "1"))

    # ② 同一交付物、同**字母** rev 重复 ⇒ 必须放行
    print("DUP_ALPHA_1ST:", await add_version(did1, "A1"))
    print("DUP_ALPHA_2ND:", await add_version(did1, "A1"))

    # ③ **跨交付物**的同数字 rev ⇒ 必须放行
    print("CROSS_OTHER:", await add_version(did2, "1"))

    # ④ 同一交付物、**重复的复合 rev**（`0A` / `AR`）⇒ 必须放行
    print("COMPOSITE_0A_1ST:", await add_version(did1, "0A"))
    print("COMPOSITE_0A_2ND:", await add_version(did1, "0A"))
    print("COMPOSITE_AR_1ST:", await add_version(did1, "AR"))
    print("COMPOSITE_AR_2ND:", await add_version(did1, "AR"))

    # ⑤ **并发**：两个连接同时插同一个 (deliverable_id, rev)
    #    ⇒ 恰好一个成功（DB 兜底必须是真约束）
    async def concurrent_insert():
        async with maker() as s:
            try:
                s.add(
                    DeliverableVersion(
                        deliverable_id=did2,
                        rev="7",
                        version_purpose="ISSUED_FOR_CONSTRUCTION",
                        version_description="并发版本",
                        record_snapshot_json={},
                        signature_summary_json={},
                        created_by=actor,
                    )
                )
                await s.commit()
                return "OK"
            except IntegrityError:
                await s.rollback()
                return "INTEGRITY_ERROR"

    results = await asyncio.gather(concurrent_insert(), concurrent_insert())
    print("CONCURRENT:", ",".join(sorted(results)))

    # ⑥ 索引定义（**直查 pg_indexes** ⇒ 不信 ORM 的声明）
    #    ⚠️ `pg_indexes` 是**全库**视图 ⇒ 不加 schema 过滤会**命中多行**
    #    （`public` + 隔离 schema 各有一份同名索引）⇒ ⇒ ⇒ 必须限定 schema
    #    ⇒ ⇒ ⇒ `current_schema()` = 隔离 schema（search_path 的第一个）。
    async with maker() as s:
        row = (
            await s.execute(
                text(
                    "SELECT indexdef FROM pg_indexes "
                    "WHERE schemaname = current_schema() "
                    "AND tablename = 'deliverable_versions' "
                    "AND indexname = 'uq_deliverable_versions_numeric_rev'"
                )
            )
        ).scalar_one_or_none()
    print("INDEXDEF:", row if row else "MISSING")

    await engine.dispose()
    print("REV254_PG_OK")


asyncio.run(main())
'''


def _tag(stdout: str, tag: str) -> str:
    """从子进程 stdout 里取 `TAG: value` ⇒ 返回 value 字符串。"""
    for line in stdout.splitlines():
        if line.startswith(tag):
            return line[len(tag) :].strip()
    raise AssertionError(f"子进程 stdout 里没有 `{tag}` 行：\n{stdout}")


@pytest.mark.pg
def test_numeric_rev_uniqueness_holds_on_real_postgres():
    """真 PG：数字 rev 唯一（含并发）；字母 / 复合 / 跨交付物放行。

    ① `DUP_NUMERIC_2ND: INTEGRITY_ERROR` —— 同交付物同数字 rev **被拒**
    ② `DUP_ALPHA_2ND: OK` —— 字母 rev 重复**放行**（标准：Rev 0 时 A/B/C 被
       删出历史 ⇒ ⇒ ⇒ 删掉 A 后可以再发一个新的 A ⇒ ⇒ ⇒ **绝不能**整串约束）
    ③ `CROSS_OTHER: OK` —— 跨交付物**放行**
    ④ `COMPOSITE_0A_2ND: OK` / `COMPOSITE_AR_2ND: OK` —— 复合 rev 重复**放行**
       （⇒ ⇒ ⇒ 谓词必须是「整串纯数字」，`^[0-9]` 会误拒）
    ⑤ `CONCURRENT: INTEGRITY_ERROR,OK` —— 两个连接并发插同一个
       `(deliverable_id, rev)` ⇒ **恰好一个成功**（`_next_rev` 的并发窗口被
       DB 兜底堵住）
    ⑥ `INDEXDEF:` —— 直查 `pg_indexes` ⇒ 索引**存在且带谓词**
    """
    url = _pg_url()
    assert url is not None, (
        "无 PostgreSQL URL —— 引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
    )

    schema = f"iso_rev254_{uuid.uuid4().hex[:8]}"
    scoped_url = url + ("&" if "?" in url else "?") + f"options=-csearch_path={schema}"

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
            [sys.executable, "-c", _SCRIPT],
            env={**os.environ, "DATABASE_URL": scoped_url},
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, (
            f"脚本失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "REV254_PG_OK" in result.stdout, result.stdout

        # ① 数字 rev 重复 ⇒ 被拒
        assert _tag(result.stdout, "DUP_NUMERIC_1ST:") == "OK", result.stdout
        assert _tag(result.stdout, "DUP_NUMERIC_2ND:") == "INTEGRITY_ERROR", (
            "真 PG 上**同一交付物、同数字 rev 的第二行没有被拒** ⇒ ⇒ ⇒ "
            "`uq_deliverable_versions_numeric_rev` 在真库上**没生效**"
            "（⇒ 谓词写错 / 索引没建 / search_path 指错 schema）:\n"
            f"{result.stdout}"
        )

        # ② 字母 rev 重复 ⇒ 放行
        assert _tag(result.stdout, "DUP_ALPHA_1ST:") == "OK", result.stdout
        assert _tag(result.stdout, "DUP_ALPHA_2ND:") == "OK", (
            "重复的**字母** rev 被拒 ⇒ ⇒ ⇒ 谓词写宽了（把字母版也算成数字版）"
            "⇒ ⇒ ⇒ **误伤 REF-STD-0038 的合法业务**:\n" + result.stdout
        )

        # ③ 跨交付物 ⇒ 放行
        assert _tag(result.stdout, "CROSS_OTHER:") == "OK", (
            "跨交付物的同数字 rev 被拒 ⇒ ⇒ ⇒ 唯一性范围错了:\n" + result.stdout
        )

        # ④ 复合 rev 重复 ⇒ 放行
        for tag in (
            "COMPOSITE_0A_1ST:",
            "COMPOSITE_0A_2ND:",
            "COMPOSITE_AR_1ST:",
            "COMPOSITE_AR_2ND:",
        ):
            assert _tag(result.stdout, tag) == "OK", (
                f"`{tag}` 不是 OK ⇒ ⇒ ⇒ 复合 rev 被当成数字版了 ⇒ ⇒ ⇒ "
                f"谓词必须是「整串纯数字」:\n{result.stdout}"
            )

        # ⑤ 并发 ⇒ 恰好一个成功
        concurrent = _tag(result.stdout, "CONCURRENT:").split(",")
        assert len(concurrent) == 2, concurrent
        assert sorted(concurrent) == ["INTEGRITY_ERROR", "OK"], (
            f"并发插同一个 (deliverable_id, rev) 的结果 = {concurrent} ⇒ ⇒ ⇒ "
            f"**两个都成功**（或都失败）⇒ ⇒ ⇒ DB 兜底不是真约束 "
            f"⇒ ⇒ ⇒ `_next_rev` 的并发窗口仍然开着（TODO-254 未修）:\n"
            f"{result.stdout}"
        )

        # ⑥ 索引定义（直查 pg_indexes）
        indexdef = _tag(result.stdout, "INDEXDEF:")
        assert indexdef != "MISSING", (
            "真 PG 上**没有** `uq_deliverable_versions_numeric_rev` ⇒ ⇒ ⇒ "
            f"迁移没在这个 schema 里建索引:\n{result.stdout}"
        )
        assert "UNIQUE" in indexdef.upper(), indexdef
        assert "WHERE" in indexdef.upper(), (
            f"索引**没有谓词** ⇒ ⇒ ⇒ 整串唯一 ⇒ ⇒ ⇒ 误伤字母 / 复合 rev:\n"
            f"{indexdef}"
        )
        assert "rev" in indexdef, indexdef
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
        assert cleanup.returncode == 0, (
            f"DROP SCHEMA {schema} 失败（隔离 schema 可能残留在库里）:\n"
            f"{cleanup.stdout}\n{cleanup.stderr}"
        )
