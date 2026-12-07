"""`sign_step` 的**原子性**在**真 PG** 上的验证（PG 车道 · TODO-230 + TODO-233）。

## 缺陷（被验的那两件）

① **TODO-230**：`sign_step` 的闸 `deliverable.sign_status != PENDING` 读的是
   `get_or_404`（`db.get`）放进 identity map 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
   ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁**
   ⇒ ⇒ ⇒ ⇒ 闸与它守护的写（APPROVED / DRAFT）之间**没有原子性**
   ⇒ ⇒ ⇒ ⇒ 并发下**第二个签署者不被拒**（在已被退回/已批准的单上继续签）。

② **TODO-233**：`sign_step` **先锁** `DeliverableVersion` ⇒ **再查**归属
   ⇒ ⇒ ⇒ 归属校验落在**锁窗口内** ⇒ ⇒ ⇒ 与 `stream_batch_service.py:258`
   修过的「锁序侧信道」**同形**（bug-2148）⇒ ⇒ ⇒ 不属主的版本行**会被锁住**。

## 为什么必须真 PG

SQLite 把 `SELECT ... FOR UPDATE` 编译成空串 ⇒ ⇒ ⇒ 默认车道里
「锁真的串行 / 第二个签署者被拒」**证明不了** ⇒ ⇒ ⇒ 必须在真 PG 上用
**两个连接**跑。

⚠️ `pg` marker 的用例平时被 `pytest.skip` 静默跳过 ⇒ 绿灯**证明不了**
它们跑过 ⇒ **必须**经 `scripts/pytest_pg.sh`（唯一入口）跑。

## 隔离 schema（不碰开发库）

沿用 `tests/api/v1/test_deliverable_sign_concurrency_pg.py` 的做法：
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

# ⚠️ 本文件在 `tests/services/` ⇒ `parents[2]` = `pcs-backend/`（alembic 子进程的 cwd）
# ⚠️ `alembic.ini` 与 `app/` 都在 `pcs-backend/` ⇒ cwd 指到仓库根会报
#    「No 'script_location' key found in configuration.」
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


# ⚠️ 三个检查**放在同一个子进程**里跑（一次 alembic upgrade）
#    ⇒ ⇒ ⇒ 但**各自 try/except** ⇒ ⇒ ⇒ 一个失败不掩盖另两个的结果。
_SCRIPT = r'''
import asyncio, os, uuid
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import DeliverableSignStatus
from app.models.project import Project, User, Workspace
from app.services.deliverable_service import (
    DeliverableService,
    build_deliverable_for_update_stmt,
    build_version_for_update_stmt,
)

STEPS = [
    {
        "step_order": 1,
        "sign_role": "DESIGNER",
        "required": True,
        "can_self_check": True,
        "can_skip": False,
    }
]


async def sign(s, deliverable_id, version_id, actor_user_id):
    return await DeliverableService.sign_step(
        s,
        deliverable_id=deliverable_id,
        version_id=version_id,
        step_index=1,
        decision="SIGN",
        actor_user_id=actor_user_id,
        actor_role="DESIGNER",
    )


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        # ⚠️ **必须先建真实 user 行** ⇒ 通知表的 `recipient_id` 有 FK 到 users
        #    ⇒ ⇒ ⇒ 版本提交人 / 签署人都得是**真实用户**（随机 uuid 会撞 FK）。
        u = User(
            username="sign230-designer",
            display_name="签署人 230",
            roles=["DESIGNER"],
        )
        db.add(u)
        await db.flush()
        actor_id = u.user_id
        ws = Workspace(workspace_type="FORMAL", name="ws-sign-230")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-230",
            project_name="TODO-230 并发签署",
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
        # ⚠️ **三张交付物各管一件事** ⇒ 三个检查**互不干扰**
        # （共用一张的话：检查 ① 那次签署会把状态推成 APPROVED
        #  ⇒ ⇒ ⇒ 检查 ② 就再也拿不到「PENDING 的旧副本」了）。
        ds, vs = [], []
        for tag in ("A", "B", "C"):
            d = Deliverable(
                matrix_id=matrix.matrix_id,
                project_id=proj.project_id,
                deliverable_type="CALCULATION_BOOK",
                scope_type="PROJECT_ALL",
                scope_value=str(uuid.uuid4())[:8],
                doc_no="CB-230-" + tag,
                doc_no_mode="MANUAL",
                title="计算书 " + tag,
                current_rev="1",
                version_purpose="ISSUED_FOR_CONSTRUCTION",
                sign_status=DeliverableSignStatus.PENDING,
            )
            db.add(d)
            await db.flush()
            v = DeliverableVersion(
                deliverable_id=d.deliverable_id,
                rev="1",
                version_purpose="ISSUED_FOR_CONSTRUCTION",
                version_description="签发版本",
                record_snapshot_json={"record_count": 0},
                signature_summary_json={"matrix_id": str(matrix.matrix_id), "steps": STEPS},
                created_by=actor_id,
            )
            db.add(v)
            await db.flush()
            ds.append(d)
            vs.append(v)
        await db.commit()
        da, db_, dc = ds
        va, vb, vc = vs
        da_id = da.deliverable_id
        db_id = db_.deliverable_id
        dc_id = dc.deliverable_id
        va_id = va.version_id
        vb_id = vb.version_id
        vc_id = vc.version_id

    # ------------------------------------------------------------------
    # ① 机制：连接 A 持 `deliverables` 行锁 ⇒ 连接 B 的 sign_step **必须被挡住**
    #
    # ⚠️ **不取消那个被挡住的查询**（取消一条**正等锁**的语句会让
    # ⚠️ ⚠️ 驱动与 PG 的状态难以收拾 ⇒ ⇒ ⇒ 有可能变成**永久挂起**）
    # ⚠️ ⇒ ⇒ ⇒ 改成「后台任务 + 看它有没有完成」⇒ ⇒ ⇒ 放锁后它自己跑完。
    #
    # ⚠️⚠️ **光看「被挡住」是假闸门**（2026-12-07 实测）：修复前（不锁 D 行）
    # ⇒ ⇒ ⇒ waiter 也会被挡住 —— 但它卡的是**最后那条 UPDATE deliverables**
    # ⇒ ⇒ ⇒ 「被挡住」证明不了「D 行被**锁读**」⇒ ⇒ ⇒ 必须看它**卡在哪条语句**：
    # ⇒ ⇒ ⇒ 修复后应卡在 `SELECT ... FROM deliverables ... FOR UPDATE`。
    # ------------------------------------------------------------------
    blocked = "NO"
    blocked_stmt = ""
    try:
        async with maker() as holder:
            await holder.execute(build_deliverable_for_update_stmt(da_id))
            async with maker() as waiter:
                # 先拿 waiter 的 backend pid ⇒ 待会儿去 pg_stat_activity 看
                # 它**正卡在哪条语句**上（wait_event_type='Lock'）。
                pid = (
                    await waiter.execute(text("select pg_backend_pid()"))
                ).scalar_one()
                task = asyncio.ensure_future(sign(waiter, da_id, va_id, actor_id))
                done_early = False
                try:
                    await asyncio.wait_for(asyncio.shield(task), timeout=2)
                    done_early = True
                except TimeoutError:
                    pass
                except PcsError as e:
                    blocked = "PcsError:" + e.code
                if blocked == "NO":
                    if done_early:
                        blocked = "NOT_BLOCKED"
                    else:
                        blocked = "YES"
                        async with maker() as probe:
                            rows = (
                                await probe.execute(
                                    text(
                                        "select l.mode, l.granted, "
                                        "coalesce(c.relname,'') "
                                        "from pg_locks l "
                                        "left join pg_class c on c.oid = l.relation "
                                        "where l.pid = :pid "
                                        "and l.locktype = 'relation' "
                                        "order by 3, 1"
                                    ),
                                    {"pid": pid},
                                )
                            ).all()
                            for mode, granted, relname in rows:
                                print(
                                    "LOCK: "
                                    + relname
                                    + "|"
                                    + str(mode)
                                    + "|"
                                    + ("g" if granted else "w")
                                )
                            blocked_stmt = ";".join(
                                str(relname) for _mode, _granted, relname in rows
                            )
                        # 放锁 ⇒ 让那个被挡住的签署自己跑完（别把它留在半路）
                        await holder.commit()
                        try:
                            await asyncio.wait_for(task, timeout=30)
                        except Exception as e:  # noqa: BLE001
                            blocked = "YES_BUT_" + type(e).__name__
            await holder.rollback()
    except Exception as e:  # noqa: BLE001 —— 失败信息要能读出来
        blocked = "ERR:" + type(e).__name__ + ":" + str(e)
    print("BLOCKED:", blocked)
    print("BLOCKED_STMT:", blocked_stmt)

    # ------------------------------------------------------------------
    # ② 行为：连接 B **先预读**交付物（进 identity map）⇒ A 签完后 B **必须被拒**
    # ------------------------------------------------------------------
    second = "ERR"
    try:
        async with maker() as b:
            pre = await b.get(Deliverable, db_id)
            stale = pre.sign_status == DeliverableSignStatus.PENDING
            async with maker() as a:
                await sign(a, db_id, vb_id, actor_id)
            try:
                await sign(b, db_id, vb_id, actor_id)
                second = "SIGNED"
            except PcsError as e:
                second = e.code + ":" + str(e.status)
            if not stale:
                second = "STALE_READ_NOT_REPRODUCED"
    except Exception as e:  # noqa: BLE001
        second = "ERR:" + type(e).__name__ + ":" + str(e)
    print("SECOND_SIGNER:", second)

    # 快照里**只有先签者那一条** ⇒ ⇒ ⇒ 第二个签署者确实没签成
    async with maker() as s:
        v = await s.get(DeliverableVersion, vb_id)
        sigs = (v.signature_summary_json or {}).get("signatures", [])
        print("SIGS:", len(sigs))

    # ------------------------------------------------------------------
    # ③ 无侧信道（TODO-233）：连接 A 锁住**交付物 B 的版本行**
    #    ⇒ 连接 B 用 (交付物 C, 版本 B) 签 ⇒ ⇒ ⇒ **不得被挡住**
    #    ⇒ ⇒ ⇒ 归属校验并进了加锁语句的 WHERE ⇒ 不属主的版本行**根本不会被锁**
    # ------------------------------------------------------------------
    foreign = "ERR"
    try:
        async with maker() as holder:
            await holder.execute(build_version_for_update_stmt(vb_id, db_id))
            async with maker() as waiter:
                try:
                    await asyncio.wait_for(
                        sign(waiter, dc_id, vb_id, actor_id), timeout=20
                    )
                    foreign = "SIGNED"
                except TimeoutError:
                    foreign = "BLOCKED"
                except PcsError as e:
                    foreign = e.code + ":" + str(e.status)
            await holder.rollback()
    except Exception as e:  # noqa: BLE001
        foreign = "ERR:" + type(e).__name__ + ":" + str(e)
    print("FOREIGN_VERSION:", foreign)

    await engine.dispose()
    print("SIGN_230_OK")


asyncio.run(main())
'''


def _tag(stdout: str, tag: str) -> str:
    """从子进程 stdout 里取 `TAG: value` ⇒ 返回 value 字符串。"""
    for line in stdout.splitlines():
        if line.startswith(tag):
            return line[len(tag) :].strip()
    raise AssertionError(f"子进程 stdout 里没有 `{tag}` 行：\n{stdout}")


@pytest.mark.pg
def test_sign_step_gate_is_atomic_on_real_postgres():
    """真 PG：`deliverables` 闸与它的写**原子** + 归属校验**在锁之前**。

    三条判据（各自独立 ⇒ 一个失败不掩盖另两个）：
    ① `BLOCKED: YES` —— 连接 A 持锁时连接 B 的 `sign_step` **被挡住**
       ⇒ ⇒ ⇒ `deliverables` 行**真的**被锁了（原子性的前提）。
    ② `SECOND_SIGNER: SIGN_STEP_NOT_IN_APPROVAL:409` —— A 签完后 B **被拒**
       ⇒ ⇒ ⇒ 闸读的是**锁定后**的行，不是 identity map 里的**陈旧副本**。
    ③ `FOREIGN_VERSION: SIGN_STEP_NOT_FOUND:404` —— 不属主的版本行**不被锁**
       ⇒ ⇒ ⇒ 归属校验**在锁之前**（锁序侧信道已关 · bug-2148）。
    """
    url = _pg_url()
    assert url is not None, (
        "无 PostgreSQL URL —— 引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
    )

    schema = f"iso_sign230_{uuid.uuid4().hex[:8]}"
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
        assert "SIGN_230_OK" in result.stdout, result.stdout

        assert _tag(result.stdout, "BLOCKED:") == "YES", (
            f"连接 B 没被挡住 ⇒ ⇒ ⇒ `deliverables` 行**没被锁** ⇒ ⇒ ⇒ "
            f"闸与写之间**没有原子性**（TODO-230 未修）:\n{result.stdout}"
        )
        # ⚠️⚠️ **「被挡住」本身是假闸门**（2026-12-07 实测）：修复前 waiter
        # ⇒ ⇒ ⇒ 也会被挡住，只是它卡在**最后那条 UPDATE** 上 ⇒ ⇒ ⇒ 必须断言
        # ⇒ ⇒ ⇒ 它卡的是 **`SELECT ... FROM deliverables ... FOR UPDATE`**
        # ⇒ ⇒ ⇒ 这才证明 `sign_step` **真的**锁读了 D 行。
        blocked_stmt = _tag(result.stdout, "BLOCKED_STMT:")
        # ⚠️⚠️ **「被挡住」本身是假闸门**（2026-12-07 实测）：修复前 waiter
        # ⇒ ⇒ ⇒ 也会被挡住，只是它卡在**最后那条 UPDATE** 上 ⇒ ⇒ ⇒ 必须断言
        # ⇒ ⇒ ⇒ 它**还没碰过版本行**（`deliverable_versions` 上没有已授予的锁）
        # ⇒ ⇒ ⇒ 这才证明 `sign_step` **真的先锁读了 D 行**（D 锁在 V 锁**之前**）。
        locked_tables = {
            p.split("|")[0] for p in blocked_stmt.split(";") if p
        }
        assert "deliverable_versions" not in locked_tables, (
            f"连接 B 在被挡住之前**已经锁了版本行**（{sorted(locked_tables)}）"
            f"⇒ ⇒ ⇒ 它不是卡在 D 的锁读上 ⇒ ⇒ ⇒ `sign_step` **没有**先锁 D"
            f"⇒ ⇒ ⇒ 闸与写之间**没有原子性**（TODO-230 未修）"
        )
        assert _tag(result.stdout, "SECOND_SIGNER:") == "SIGN_STEP_NOT_IN_APPROVAL:409", (
            f"第二个签署者**没被拒** ⇒ ⇒ ⇒ 闸读的是 identity map 里的**陈旧副本** "
            f"⇒ ⇒ ⇒ 在已被批准的单上继续签（TODO-230 未修）:\n{result.stdout}"
        )
        assert _tag(result.stdout, "SIGS:") == "1", (
            f"快照里的签名条目不是 1 条 ⇒ ⇒ ⇒ 第二个签署者签成了 "
            f"（TODO-230 未修）:\n{result.stdout}"
        )
        assert _tag(result.stdout, "FOREIGN_VERSION:") == "SIGN_STEP_NOT_FOUND:404", (
            f"不属主的版本行被**锁住**了（或报错不对）⇒ ⇒ ⇒ 归属校验落在"
            f"**锁窗口内** ⇒ ⇒ ⇒ 锁序侧信道没关（TODO-233 未修）:\n{result.stdout}"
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
