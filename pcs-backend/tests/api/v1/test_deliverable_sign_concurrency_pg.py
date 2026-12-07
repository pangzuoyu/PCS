"""`sign_step` 并发的**真行锁**验证（PG 车道 · TODO-093）。

## 缺陷（原）

`DeliverableService.sign_step` 对 `DeliverableVersion` 的读-改-写
（`signature_summary_json` **整列覆盖**）**没有行锁** ⇒ ⇒ ⇒
两个签署者几乎同时签同一步 ⇒ ⇒ ⇒ READ COMMITTED 下**都**读到旧快照
⇒ ⇒ ⇒ 各自重建整列 ⇒ ⇒ ⇒ **后提交者把先签者的签名条目从快照里抹掉**
⇒ ⇒ ⇒ 而 `audit_logs` / `workflow_progress` 两条都留着
⇒ ⇒ ⇒ ⇒ **签署证据（快照）与审计轨迹永久不一致**。

## 为什么必须真 PG

SQLite 把 `SELECT ... FOR UPDATE` 编译成空串 ⇒ 单测里的「并发」只是
**顺序执行** ⇒ 证明不了行锁 ⇒ ⇒ ⇒ 真并发必须在 PG 上用**两个连接**跑。

⚠️ `pg` marker 的用例平时被 `pytest.skip` 静默跳过 ⇒ 绿灯**证明不了**
它们跑过 ⇒ **必须**经 `scripts/pytest_pg.sh`（唯一入口）跑。

## 隔离 schema（不碰开发库）

沿用 `tests/api/v1/test_stream_batch_concurrency_pg.py` 的做法：
建一个隔离 schema ⇒ 在它上面 `alembic upgrade head` ⇒ 用
`options=-csearch_path=<schema>` 让应用连到它 ⇒ 测完 `DROP SCHEMA ... CASCADE`
⇒ 开发库一个字节都不动。

⚠️ **口令不上命令行** ⇒ URL 只在**进程内**派生（`DATABASE_URL` 环境变量
传给子进程，不出现在 argv 里）。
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
def test_concurrent_sign_step_one_wins_snapshot_keeps_one_signature():
    """两个签署者**同时**签同一步 ⇒ **一胜一拒**，且快照/审计**各恰好 1 条**。

    ⚠️ **判据是「集合」不是「数量」** ⇒ ⇒ ⇒ 「行锁被绕过」的表现是
    「两次都成功 + 快照只有 1 条签名 + 审计有 2 条」⇒ ⇒ ⇒ 那时数量对不上
    ⇒ ⇒ ⇒ ⇒ **签名证据与审计轨迹不一致**（原缺陷的准确形状）。
    """
    url = _pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL —— 引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = f"iso_sign_{uuid.uuid4().hex[:8]}"
    scoped_url = url + ("&" if "?" in url else "?") + f"options=-csearch_path={schema}"
    script = r'''
import asyncio, os, uuid
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.models.project import Project, Workspace
from app.models.system import AuditLog
from app.services.deliverable_service import DeliverableService


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        ws = Workspace(workspace_type="FORMAL", name="ws-sign-conc")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-SIGN",
            project_name="并发签署",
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
            matrix_name="签署矩阵",
            module="*",
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            steps_json=[
                {
                    "step_order": 1,
                    "sign_role": "DESIGNER",
                    "required": True,
                    "can_self_check": True,
                    "can_skip": False,
                },
                {
                    "step_order": 2,
                    "sign_role": "REVIEWER",
                    "required": True,
                    "can_self_check": True,
                    "can_skip": False,
                },
            ],
            status="ACTIVE",
        )
        db.add(matrix)
        await db.flush()
        db.add(
            ProjectSignatureMatrixBinding(
                project_id=proj.project_id, module="RECORD", matrix_id=matrix.matrix_id
            )
        )
        deliverable = Deliverable(
            matrix_id=matrix.matrix_id,
            project_id=proj.project_id,
            deliverable_type="CALCULATION_BOOK",
            scope_type="PROJECT_ALL",
            scope_value=str(uuid.uuid4())[:8],
            doc_no="CB-CONC",
            doc_no_mode="MANUAL",
            title="泵计算书",
            current_rev="1",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            sign_status=DeliverableSignStatus.PENDING,
        )
        db.add(deliverable)
        await db.flush()
        version = DeliverableVersion(
            deliverable_id=deliverable.deliverable_id,
            rev="1",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            version_description="签发版本",
            record_snapshot_json={"record_count": 0},
            signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": []},
            created_by=uuid.uuid4(),
        )
        db.add(version)
        await db.commit()
        did = deliverable.deliverable_id
        vid = version.version_id

    # ⚠️ **两个连接**（两个 session）⇒ 同库不同事务 ⇒ 行锁真的互斥。
    # ⚠️ **两个不同的人**（不同 user_id）⇒ 同角色 DESIGNER ⇒ 都能签第 1 步。
    async def sign_once():
        async with maker() as s:
            try:
                await DeliverableService.sign_step(
                    s,
                    deliverable_id=did,
                    version_id=vid,
                    step_index=1,
                    decision="SIGN",
                    actor_user_id=uuid.uuid4(),
                    actor_role="DESIGNER",
                )
                return "ok"
            except PcsError as e:
                return f"{e.code}:{e.status}"
            except Exception as e:  # noqa: BLE001 —— 失败信息要能读出来
                return f"ERR:{type(e).__name__}:{e}"

    results = await asyncio.gather(sign_once(), sign_once())
    print("RESULTS:", results)

    async with maker() as s:
        v = await s.get(DeliverableVersion, vid)
        sigs = (v.signature_summary_json or {}).get("signatures", [])
        audits = (
            await s.execute(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "DELIVERABLE_SIGNED")
                .where(AuditLog.resource_id == str(vid))
            )
        ).scalar_one()
        print("SIGS:", len(sigs), "AUDITS:", audits)

    await engine.dispose()
    print("SIGN_CONC_OK")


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
        assert "SIGN_CONC_OK" in result.stdout, result.stdout

        # ---- 判据（**集合**级） ------------------------------------------
        results = _parse(result.stdout, "RESULTS:")
        assert sorted(results) == ["SIGN_STEP_OUT_OF_ORDER:409", "ok"], (
            f"两个并发签署者不是「一胜一拒」⇒ 行锁没生效：{results}"
        )

        sigs, audits = _parse_counts(result.stdout)
        assert sigs == 1, f"快照里的签名条目 {sigs} 条（应恰好 1）"
        assert audits == sigs, (
            f"签署审计 {audits} 条 ≠ 快照签名 {sigs} 条 "
            "⇒ ⇒ **签署证据与审计轨迹不一致**（原缺陷的准确形状）"
        )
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


def _parse_counts(stdout: str) -> tuple[int, int]:
    """从 `SIGS: n AUDITS: m` 里取两个数。"""
    for line in stdout.splitlines():
        if line.startswith("SIGS:"):
            parts = line.replace("SIGS:", "").split()
            return int(parts[0]), int(parts[2])
    raise AssertionError(f"子进程 stdout 里没有 `SIGS:` 行：\n{stdout}")
