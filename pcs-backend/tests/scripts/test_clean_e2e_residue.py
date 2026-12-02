"""`scripts/clean_e2e_residue.py` 的守卫（TODO-154 剩的那一半）。

## 为什么要有这条

`pcs_pgtest` 的 public schema 里住着**两套**种子：

| 种子 | 项目号 | 用户名 | 本脚本**该不该动** |
|---|---|---|---|
| **E2E 流程级**（`seed_e2e_flows.py`）| `E2E-FLOW-0001` | `e2e-*` | ✅ **该清** |
| **PG 车道自己的**（`seed_e2e_data.py`）| `E2E-0001` | `alice` / `bob` / … | ❌ **不许动** |

⇒ ⇒ ⇒ 判据写成 `LIKE 'E2E-%'` ⇒ ⇒ ⇒ **把 PG 车道自己的种子也框进来**
⇒ ⇒ ⇒ ⇒ 清完 ⇒ ⇒ ⇒ **PG 车道下次跑不起来**。

⇒ ⇒ ⇒ 本文件钉住两件事：
① **静态**：判据必须是 `E2E-FLOW%` / `e2e-%`（且**不含** `E2E-%` 那种宽判据）
② **功能**（真跑一遍删法）：**流程级的行被删干净**，而
   **`E2E-0001` 那一套（项目 / 物流 / `alice`）一行不动**。

⚠️ **外键顺序是真库才暴露的**（SQLite 默认**不强制**外键 ⇒ 必须显式
`PRAGMA foreign_keys=ON` ⇒ 且**要在事务外**设 ⇒ 否则顺序错了也测不出来）。
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from scripts import _purge
from scripts.clean_e2e_residue import (
    FLOW_PROJECT_NO_PATTERN,
    FLOW_USERNAME_PATTERN,
    _collect_doomed,
)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "clean_e2e_residue.py"


# ---------------------------------------------------------------------------
# ① 静态：判据 + 安全闸
# ---------------------------------------------------------------------------


def test_project_pattern_excludes_the_pg_lane_seed() -> None:
    """⚠️ **PG 车道自己的种子项目叫 `E2E-0001`** ⇒ 判据不能是 `E2E-%`。"""
    assert FLOW_PROJECT_NO_PATTERN == "E2E-FLOW%", FLOW_PROJECT_NO_PATTERN
    src = SCRIPT.read_text(encoding="utf-8")
    # ⚠️ 判据**必须真的用在查询上**（不是只定义一个常量就完事）
    assert ".like(FLOW_PROJECT_NO_PATTERN)" in src
    assert ".like(FLOW_USERNAME_PATTERN)" in src
    # ⚠️ **代码里**不许用那个宽判据（docstring 里**提**它是对的 —— 那是警告）
    code = src.split('"""', 2)[-1]  # 去掉模块 docstring
    assert '"E2E-%"' not in code and "'E2E-%'" not in code


def test_username_pattern_does_not_match_alice_or_erin() -> None:
    """`alice` / `erin` 是 **UI 通道**用的 ⇒ 不许被清理脚本删。"""
    assert FLOW_USERNAME_PATTERN == "e2e-%", FLOW_USERNAME_PATTERN
    import re

    pattern = re.compile(FLOW_USERNAME_PATTERN.replace("%", ".*"))
    assert not pattern.match("alice")
    assert not pattern.match("erin")
    assert pattern.match("e2e-designer")


def test_script_refuses_non_test_databases() -> None:
    """⚠️ 开发库 `pcs` 必须**拒**（fail-closed）⇒ 脚本必须调白名单守卫。"""
    src = SCRIPT.read_text(encoding="utf-8")
    assert "assert_allowed_lane_database" in src
    assert "LaneDatabaseNotAllowed" in src


def test_dry_run_is_the_default() -> None:
    """默认**干跑**（只打印计划）⇒ 真删必须显式 `--apply`。"""
    src = SCRIPT.read_text(encoding="utf-8")
    assert '"--apply"' in src
    assert "干跑" in src


# ---------------------------------------------------------------------------
# ② 功能：真跑一遍删法
# ---------------------------------------------------------------------------


async def _mk_project(db: AsyncSession, *, project_no: str, workspace_id: uuid.UUID):
    from app.models.project import Project

    pid = uuid.uuid4()
    db.add(
        Project(
            project_id=pid,
            project_no=project_no,
            project_name="t",
            owner_company="t",
            location="t",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=workspace_id,
        )
    )
    await db.flush()
    return pid


async def _mk_user(db: AsyncSession, *, username: str):
    from app.models.project import User

    uid = uuid.uuid4()
    db.add(User(user_id=uid, username=username, display_name=username))
    await db.flush()
    return uid


async def _mk_stream(db: AsyncSession, *, project_id: uuid.UUID, workspace_id: uuid.UUID):
    from app.models.project import Stream

    sid = uuid.uuid4()
    db.add(
        Stream(
            stream_id=sid,
            project_id=project_id,
            workspace_id=workspace_id,
            stream_name="s",
            data_mode="CHEMICAL",
            source_type="MANUAL_ENTRY",
            approval_depth=1,
        )
    )
    await db.flush()
    return sid


@pytest.mark.asyncio
async def test_only_the_flow_residue_is_deleted(db: AsyncSession, db_engine) -> None:
    """⚠️ **核心**：流程级的删干净，**PG 车道那一套一行不动**。"""
    from app.db.base import Base

    ws = uuid.uuid4()
    flow_project = await _mk_project(db, project_no="E2E-FLOW-0001", workspace_id=ws)
    pg_project = await _mk_project(db, project_no="E2E-0001", workspace_id=ws)
    flow_user = await _mk_user(db, username="e2e-designer")
    pg_user = await _mk_user(db, username="alice")
    flow_stream = await _mk_stream(db, project_id=flow_project, workspace_id=ws)
    pg_stream = await _mk_stream(db, project_id=pg_project, workspace_id=ws)

    from app.models.project import UserProject

    db.add(
        UserProject(
            user_id=flow_user, project_id=flow_project, role_in_project="DESIGNER"
        )
    )
    await db.flush()

    doomed = await _collect_doomed(db, Base.metadata)

    # 计划里**有**流程级的目标
    assert (flow_project,) in doomed.get("projects", set())
    assert (flow_user,) in doomed.get("users", set())
    assert (flow_stream,) in doomed.get("streams", set())
    # ⚠️ 计划里**没有** PG 车道那一套
    assert (pg_project,) not in doomed.get("projects", set())
    assert (pg_user,) not in doomed.get("users", set())
    assert (pg_stream,) not in doomed.get("streams", set())

    # ⚠️ **必须开 SQLite 的外键强制** —— 默认是**关**的 ⇒ ⇒ ⇒
    #    「删父表时子表还在」**不会报错** ⇒ ⇒ ⇒ ⇒ 顺序错了也测不出来。
    # ⚠️ **且必须在事务之外设** —— SQLite 的 `PRAGMA foreign_keys`
    #    **在事务内是 no-op** ⇒ ⇒ ⇒ ⇒ 所以先 commit 再用**裸连接**设。
    await db.commit()
    async with db_engine.connect() as raw:
        await raw.execute(text("PRAGMA foreign_keys=ON"))
        await raw.commit()

    edges = await _purge.edge_rows(db, Base.metadata, doomed)
    deleted = await _purge.apply(db, Base.metadata, doomed, edges)
    await db.commit()
    assert deleted > 0

    from sqlalchemy import func, select

    from app.models.project import Project, Stream, User

    assert (
        await db.execute(
            select(func.count())
            .select_from(Project)
            .where(Project.project_id == flow_project)
        )
    ).scalar_one() == 0
    assert (
        await db.execute(
            select(func.count())
            .select_from(Stream)
            .where(Stream.stream_id == flow_stream)
        )
    ).scalar_one() == 0
    assert (
        await db.execute(
            select(func.count()).select_from(User).where(User.user_id == flow_user)
        )
    ).scalar_one() == 0

    # ⚠️ **PG 车道那一套必须完好**
    assert (
        await db.execute(
            select(func.count())
            .select_from(Project)
            .where(Project.project_id == pg_project)
        )
    ).scalar_one() == 1
    assert (
        await db.execute(
            select(func.count())
            .select_from(Stream)
            .where(Stream.stream_id == pg_stream)
        )
    ).scalar_one() == 1
    assert (
        await db.execute(
            select(func.count()).select_from(User).where(User.user_id == pg_user)
        )
    ).scalar_one() == 1


@pytest.mark.asyncio
async def test_children_are_deleted_before_parents(db: AsyncSession) -> None:
    """⚠️ **外键顺序**：子表（`streams`）必须在父表（`projects`）**之前**删。"""
    from app.db.base import Base

    ws = uuid.uuid4()
    project_id = await _mk_project(db, project_no="E2E-FLOW-0002", workspace_id=ws)
    stream_id = await _mk_stream(db, project_id=project_id, workspace_id=ws)

    doomed = await _collect_doomed(db, Base.metadata)
    edges = await _purge.edge_rows(db, Base.metadata, doomed)
    order, cycles = _purge.delete_order(doomed, edges)

    assert "streams" in order and "projects" in order
    assert order.index("streams") < order.index("projects"), (
        f"删除顺序错了：streams({order.index('streams')}) 必须早于 "
        f"projects({order.index('projects')})"
    )
    assert not cycles, f"这条用例不该出现环：{cycles}"
    assert stream_id  # 目标行确实建出来了
