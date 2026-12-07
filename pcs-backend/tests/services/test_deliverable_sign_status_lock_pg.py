"""写 `deliverables.sign_status` 的三条路径 —— **真 PG** 上的原子性验证
（PG 车道 · TODO-248 + TODO-249）。

## 验什么

默认车道（`tests/services/test_deliverable_sign_status_lock.py`）验的是
**陈旧读**（identity map ⇒ 与方言无关）⇒ 但「**锁真的串行**」「**第二个写者
必须等**」**证明不了** ⇒ ⇒ ⇒ 必须在真 PG 上用**两个连接**跑。

三条判据（各自独立 ⇒ 一个失败不掩盖另两个）：

① **两个并发 `issue`** ⇒ 只有一个成功（另一个 409）⇒ 且**只有一个版本行**
   ⇒ ⇒ ⇒ 幂等探针 + `_next_rev` + `sign_status = PENDING` 在**同一个锁窗口**内。
② **两个并发作废** ⇒ 只有一个成功（另一个 4xx）⇒ 且最终状态是 OBSOLETE。
③ **作废 vs 签署相遇**（另一个事务在**探针之后**把单签成 APPROVED）
   ⇒ ⇒ ⇒ 作废必须 **409** 且**不得**把 APPROVED 覆盖成 OBSOLETE
   ⇒ ⇒ ⇒ 这正是 TODO-248 要堵的那个窗口。

## 隔离 schema（不碰开发库）

沿用批 D 的做法：建一个隔离 schema ⇒ 在它上面 `alembic upgrade head` ⇒ 用
`options=-csearch_path=<schema>` 让应用连到它 ⇒ 测完 `DROP SCHEMA ... CASCADE`
⇒ 开发库一个字节都不动。

⚠️ **口令不上命令行** ⇒ URL 只在**进程内**派生（`DATABASE_URL` 环境变量
传给子进程，不出现在 argv 里）。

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
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.models.project import Project, User, Workspace
from app.services import change_notice_service
from app.services.change_notice_service import ChangeNoticeService
from app.services.deliverable_service import DeliverableService

STEPS = [
    {
        "step_order": 1,
        "sign_role": "DESIGNER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    }
]


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        # ⚠️ **必须先建真实 user 行** ⇒ 通知 / 观测表的 `recipient_id` 有 FK
        u = User(username="issue249-designer", display_name="签发人", roles=["DESIGNER"])
        db.add(u)
        await db.flush()
        actor = u.user_id
        ws = Workspace(workspace_type="FORMAL", name="ws-issue-249")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-249",
            project_name="TODO-249 并发签发",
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
            matrix_name="签署矩阵 249",
            module="*",
            doc_type="CALCULATION_BOOK",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            steps_json=STEPS,
            status="ACTIVE",
        )
        db.add(matrix)
        await db.flush()
        db.add(
            ProjectSignatureMatrixBinding(
                project_id=proj.project_id, module="RECORD", matrix_id=matrix.matrix_id
            )
        )
        # ① 的交付物：**草稿态**（可签发）
        draft = Deliverable(
            matrix_id=matrix.matrix_id,
            project_id=proj.project_id,
            deliverable_type="CALCULATION_BOOK",
            scope_type="PROJECT_ALL",
            scope_value=str(uuid.uuid4())[:8],
            doc_no="CB-249-" + str(uuid.uuid4())[:6],
            doc_no_mode="MANUAL",
            title="并发签发",
            current_rev="0",
            version_purpose="ISSUED_FOR_CONSTRUCTION",
            sign_status=DeliverableSignStatus.DRAFT,
        )
        db.add(draft)
        await db.flush()
        draft_id = draft.deliverable_id
        await db.commit()

        # ②③ 的变更单：交付物 + 版本行 + 记录绑定（各一张，互不干扰）
        notices = []
        for tag in ("A", "B"):
            d = Deliverable(
                matrix_id=matrix.matrix_id,
                project_id=proj.project_id,
                deliverable_type="CHANGE_NOTICE",
                scope_type="CUSTOM",
                scope_value=str(uuid.uuid4())[:8],
                doc_no="CN-249-" + tag + "-" + str(uuid.uuid4())[:4],
                doc_no_mode="MANUAL",
                title="变更单 " + tag,
                current_rev="1",
                version_purpose="ISSUED_FOR_CHANGE",
                sign_status=DeliverableSignStatus.PENDING,
            )
            db.add(d)
            await db.flush()
            v = DeliverableVersion(
                deliverable_id=d.deliverable_id,
                rev="1",
                version_purpose="ISSUED_FOR_CHANGE",
                version_description="变更单版本",
                record_snapshot_json={"record_count": 1},
                signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": STEPS},
                created_by=actor,
            )
            db.add(v)
            await db.flush()
            rid = uuid.uuid4()
            db.add(
                DeliverableRecordBinding(
                    deliverable_version_id=v.version_id,
                    record_type="PIPE_RESULT",
                    record_id=rid,
                    record_hash="h",
                    old_record_hash_before_change="h0",
                )
            )
            await db.flush()
            notices.append((d.deliverable_id, rid))
        await db.commit()
        notice_a, rid_a = notices[0]
        notice_b, rid_b = notices[1]

    # ------------------------------------------------------------------
    # ① 两个并发 `issue`（同一交付物）
    # ------------------------------------------------------------------
    async def do_issue(sess):
        try:
            version = await DeliverableService.issue(
                sess,
                deliverable_id=draft_id,
                version_purpose="ISSUED_FOR_CONSTRUCTION",
                actor_user_id=actor,
            )
            return "OK:" + version.rev
        except PcsError as e:
            return e.code + ":" + str(e.status)

    async with maker() as s1, maker() as s2:
        results = await asyncio.gather(do_issue(s1), do_issue(s2))
    print("ISSUE_RESULTS:", ",".join(sorted(results)))

    async with maker() as s:
        n = (
            await s.execute(
                select(func.count())
                .select_from(DeliverableVersion)
                .where(DeliverableVersion.deliverable_id == draft_id)
            )
        ).scalar_one()
    print("ISSUE_VERSIONS:", n)

    # ------------------------------------------------------------------
    # ② 两个并发作废（同一张变更单）
    # ------------------------------------------------------------------
    async def do_cancel(sess, record_id):
        try:
            await ChangeNoticeService.cancel_change_notice(
                sess,
                record_type="PIPE_RESULT",
                record_id=record_id,
                actor_user_id=actor,
                reason="并发作废",
            )
            await sess.commit()
            return "OK"
        except PcsError as e:
            await sess.rollback()
            return e.code + ":" + str(e.status)

    async with maker() as s1, maker() as s2:
        results = await asyncio.gather(do_cancel(s1, rid_a), do_cancel(s2, rid_a))
    print("CANCEL_RESULTS:", ",".join(sorted(results)))

    async with maker() as s:
        st = (await s.get(Deliverable, notice_a)).sign_status.value
    print("CANCEL_FINAL:", st)

    # ------------------------------------------------------------------
    # ③ 竞态：探针之后、锁之前，另一个事务把单**签成 APPROVED**
    #    ⇒ 作废必须 409，且**不得**把 APPROVED 覆盖成 OBSOLETE
    # ------------------------------------------------------------------
    original = ChangeNoticeService._find_open_notice_for_record

    async def racing_probe(db, *, record_type, record_id):
        notice = await original(db, record_type=record_type, record_id=record_id)
        if notice is not None:
            # 「另一个事务」：签成 APPROVED（走**另一个连接** ⇒ 真并发）
            async with maker() as other:
                await other.execute(
                    update(Deliverable)
                    .where(Deliverable.deliverable_id == notice.deliverable_id)
                    .values(sign_status=DeliverableSignStatus.APPROVED)
                    .execution_options(synchronize_session=False)
                )
                await other.commit()
        return notice

    ChangeNoticeService._find_open_notice_for_record = racing_probe
    race = "ERR"
    async with maker() as s:
        try:
            await ChangeNoticeService.cancel_change_notice(
                s,
                record_type="PIPE_RESULT",
                record_id=rid_b,
                actor_user_id=actor,
                reason="竞态作废",
            )
            await s.commit()
            race = "VOIDED"
        except PcsError as e:
            await s.rollback()
            race = e.code + ":" + str(e.status)
    ChangeNoticeService._find_open_notice_for_record = original
    print("RACE:", race)

    async with maker() as s:
        st = (await s.get(Deliverable, notice_b)).sign_status.value
    print("RACE_FINAL:", st)

    await engine.dispose()
    print("SIGN_STATUS_249_OK")


asyncio.run(main())
'''


def _tag(stdout: str, tag: str) -> str:
    """从子进程 stdout 里取 `TAG: value` ⇒ 返回 value 字符串。"""
    for line in stdout.splitlines():
        if line.startswith(tag):
            return line[len(tag) :].strip()
    raise AssertionError(f"子进程 stdout 里没有 `{tag}` 行：\n{stdout}")


@pytest.mark.pg
def test_sign_status_writes_are_atomic_on_real_postgres():
    """真 PG：写 `sign_status` 的三条路径**互斥**且**不丢更新**。

    ① `ISSUE_RESULTS:` —— 两个并发 `issue` ⇒ **只有一个 OK**（另一个 409）
    ② `ISSUE_VERSIONS:` —— 只有一个版本行（⇒ `_next_rev` 没算出同一个 rev）
    ③ `CANCEL_RESULTS:` —— 两个并发作废 ⇒ **只有一个 OK**
    ④ `CANCEL_FINAL: OBSOLETE` —— 最终状态与赢家一致
    ⑤ `RACE: CHANGE_NOTICE_ALREADY_CLOSED:409` —— 竞态下作废被拒
    ⑥ `RACE_FINAL: APPROVED` —— **APPROVED 没被覆盖成 OBSOLETE**（TODO-248 的要害）
    """
    url = _pg_url()
    assert url is not None, (
        "无 PostgreSQL URL —— 引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
    )

    schema = f"iso_sign249_{uuid.uuid4().hex[:8]}"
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
            f"并发脚本失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "SIGN_STATUS_249_OK" in result.stdout, result.stdout

        # ① 两个并发 issue ⇒ 只有一个成功
        issue_results = _tag(result.stdout, "ISSUE_RESULTS:").split(",")
        assert sum(1 for r in issue_results if r.startswith("OK:")) == 1, (
            f"两个并发 issue 的结果 = {issue_results} ⇒ ⇒ ⇒ "
            f"**都成功了**（或都失败）⇒ ⇒ ⇒ 幂等探针 / `sign_status` 写**没被串行化**"
            f"（TODO-249 未修）:\n{result.stdout}"
        )
        assert any(
            r == "DELIVERABLE_ALREADY_ISSUED:409" for r in issue_results
        ), f"另一个 issue 的错误码不对（{issue_results}）:\n{result.stdout}"

        # ② 只产出一个版本行（⇒ `_next_rev` 没算出同一个 rev）
        assert _tag(result.stdout, "ISSUE_VERSIONS:") == "1", (
            "并发 issue 产出了**不止一个**版本行 ⇒ ⇒ ⇒ "
            f"`_next_rev` 算出了同一个 rev（TODO-249 未修）:\n{result.stdout}"
        )

        # ③ 两个并发作废 ⇒ 只有一个成功
        cancel_results = _tag(result.stdout, "CANCEL_RESULTS:").split(",")
        assert sum(1 for r in cancel_results if r == "OK") == 1, (
            f"两个并发作废的结果 = {cancel_results} ⇒ ⇒ ⇒ "
            f"作废**没被串行化**（TODO-248 未修）:\n{result.stdout}"
        )

        # ④ 最终状态与赢家一致
        assert _tag(result.stdout, "CANCEL_FINAL:") == "OBSOLETE", (
            f"并发作废后的状态不是 OBSOLETE:\n{result.stdout}"
        )

        # ⑤⑥ 竞态：作废被拒，且 APPROVED 没被覆盖
        assert _tag(result.stdout, "RACE:") == "CHANGE_NOTICE_ALREADY_CLOSED:409", (
            f"竞态下作废**没被拒** ⇒ ⇒ ⇒ APPROVED 会被覆盖成 OBSOLETE"
            f"（TODO-248 未修）:\n{result.stdout}"
        )
        assert _tag(result.stdout, "RACE_FINAL:") == "APPROVED", (
            f"竞态后状态不是 APPROVED ⇒ ⇒ ⇒ **APPROVED 被覆盖成了 OBSOLETE**"
            f"（TODO-248 未修）:\n{result.stdout}"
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
        assert cleanup.returncode == 0, (
            f"DROP SCHEMA {schema} 失败（隔离 schema 可能残留在库里）:\n"
            f"{cleanup.stdout}\n{cleanup.stderr}"
        )
