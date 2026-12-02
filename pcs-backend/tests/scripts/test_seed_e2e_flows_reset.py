"""`seed_e2e_flows.py --reset` 的守卫（TODO-227）。

## 为什么要有这条

`--reset` 此前用一份**手抄**的表清单 + 删除顺序 ⇒ ⇒ ⇒ **既漏表**
（`pms_items` 引用 `projects` ⇒ 不在清单里）**又顺序错**
⇒ ⇒ ⇒ 真库上一删就炸：

```
update or delete on table "projects" violates foreign key constraint
"fk_pms_items_project_id_projects" on table "pms_items"
```

⚠️ **为什么一直没暴露**：E2E 车道**不走** `--reset`（它在**隔离 schema** 里
自己灌种子）⇒ ⇒ ⇒ 这条路径**从来没被跑到过** ⇒ ⇒ ⇒ 没炸过 ⇒ ⇒ ⇒ 也就没人知道。

⇒ ⇒ ⇒ 现在改用**共用核心**（`scripts/_purge.py` · 与
`scripts/clean_e2e_residue.py` **同一套**实现）⇒ ⇒ ⇒ 从 ORM metadata 推导
「哪些表引用了目标」⇒ ⇒ ⇒ **广度扩散** ⇒ ⇒ ⇒ **拓扑排序** ⇒ 子表先删。

## 本文件钉的三条

1. **功能**：`--reset` 删得掉**引用型**的行（`pms_items` ⇒ 挡住项目删除的那一行）
   ⇒ ⇒ ⇒ 而且**不炸**（外键强制开着）；
2. **安全**：`users` 表**一个都不删**（`user_id` 是派生值 ⇒ 与真实 LDAP 账号
   **完全相同** ⇒ 按 id 删 = 删真实账号）⇒ ⇒ ⇒ 只删它的**授权行**；
3. **单一实现**：两个脚本**共用** `_purge.py` ⇒ ⇒ ⇒ 不会「一边手抄、一边手抄」。

⚠️ **外键顺序是真库才暴露的**（SQLite 默认**不强制**外键 ⇒ 必须显式
`PRAGMA foreign_keys=ON` ⇒ 且**要在事务外**设 ⇒ 否则顺序错了也测不出来）。
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from scripts.seed_e2e_flows import (
    FLOW_PERSONAL_WORKSPACE_ID,
    FLOW_PROJECT_ID,
    FLOW_WORKSPACE_ID,
    _delete_own_rows,
)

BACKEND = Path(__file__).resolve().parents[2]
SEED_SCRIPT = BACKEND / "scripts" / "seed_e2e_flows.py"
CLEAN_SCRIPT = BACKEND / "scripts" / "clean_e2e_residue.py"
PURGE_MODULE = BACKEND / "scripts" / "_purge.py"


# ---------------------------------------------------------------------------
# ① 功能：真跑一遍 `--reset` 的删法
# ---------------------------------------------------------------------------


async def _mk_workspace(db: AsyncSession, workspace_id: uuid.UUID) -> None:
    from app.models.project import Workspace

    db.add(
        Workspace(
            workspace_id=workspace_id,
            workspace_type="FORMAL",
            name=f"ws-{workspace_id.hex[:8]}",
        )
    )
    await db.flush()


async def _mk_project(db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID):
    from app.models.project import Project

    db.add(
        Project(
            project_id=project_id,
            project_no=f"E2E-FLOW-{project_id.hex[:6]}",
            project_name="reset 用例",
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


@pytest.mark.asyncio
async def test_reset_deletes_the_fk_blocking_row_and_spares_users(
    db: AsyncSession, db_engine
) -> None:
    """⚠️ **核心**：`--reset` 删得掉**引用型**的行（`pms_items`）· 且**不动** `users`。"""
    from app.models.pms import PmsItem
    from app.models.project import Project, User, UserProject

    await _mk_workspace(db, FLOW_WORKSPACE_ID)
    await _mk_workspace(db, FLOW_PERSONAL_WORKSPACE_ID)
    await _mk_project(db, FLOW_PROJECT_ID, FLOW_WORKSPACE_ID)

    # ⚠️ **这一行就是当年炸掉的地方** —— 它引用 `projects` ⇒
    #    手抄清单里没有它 ⇒ 删项目时 FK 拒收 ⇒ `ForeignKeyViolation`。
    item_id = uuid.uuid4()
    db.add(
        PmsItem(
            item_id=item_id,
            project_id=FLOW_PROJECT_ID,
            workspace_id=FLOW_WORKSPACE_ID,
            pms_no="E2E-PMS-001",
            description="挡住项目删除的那一行",
            pms_class="STEEL",
            hazard_level="LOW",
        )
    )
    # ⚠️ **用户不许被删**（`user_id` 是派生值 ⇒ 与真实 LDAP 账号完全相同）
    user_id = uuid.uuid4()
    db.add(
        User(user_id=user_id, username="e2e-reset-user", display_name="e2e-reset-user")
    )
    db.add(
        UserProject(
            user_id=user_id, project_id=FLOW_PROJECT_ID, role_in_project="DESIGNER"
        )
    )
    await db.flush()

    # ⚠️ **必须开 SQLite 的外键强制** —— 默认是**关**的 ⇒ ⇒ ⇒
    #    「删父表时子表还在」**不会报错** ⇒ ⇒ ⇒ ⇒ 顺序错了也测不出来。
    # ⚠️ **且必须在事务之外设** —— SQLite 的 `PRAGMA foreign_keys`
    #    **在事务内是 no-op** ⇒ ⇒ ⇒ ⇒ 所以先 commit 再用**裸连接**设。
    await db.commit()
    async with db_engine.connect() as raw:
        await raw.execute(text("PRAGMA foreign_keys=ON"))
        await raw.commit()

    # ⇒ ⇒ ⇒ 修好之后这里**不抛异常**（旧实现会 `ForeignKeyViolation`）
    await _delete_own_rows(db)

    assert (
        await db.execute(
            select(func.count())
            .select_from(PmsItem)
            .where(PmsItem.item_id == item_id)
        )
    ).scalar_one() == 0, "引用型的那一行没被删掉 ⇒ 项目删不掉（FK）"
    assert (
        await db.execute(
            select(func.count())
            .select_from(Project)
            .where(Project.project_id == FLOW_PROJECT_ID)
        )
    ).scalar_one() == 0
    # ⚠️ **授权行被删**（它是 doomed 的）⇒ ⇒ ⇒ 但**用户本人留着**
    assert (
        await db.execute(
            select(func.count())
            .select_from(UserProject)
            .where(UserProject.user_id == user_id)
        )
    ).scalar_one() == 0
    assert (
        await db.execute(
            select(func.count()).select_from(User).where(User.user_id == user_id)
        )
    ).scalar_one() == 1, "**用户不许被删**（派生 id ⇒ 等同真实账号）"


# ---------------------------------------------------------------------------
# ② 单一实现：两个脚本共用 `_purge.py`
# ---------------------------------------------------------------------------


def test_both_scripts_use_the_shared_purge_core() -> None:
    """⚠️ 两份手抄清单 = **迟早分叉**（当年就是这么分叉出 `pms_items` 漏表的）。"""
    seed_src = SEED_SCRIPT.read_text(encoding="utf-8")
    clean_src = CLEAN_SCRIPT.read_text(encoding="utf-8")
    for src in (seed_src, clean_src):
        assert "_purge" in src, "脚本没有引用共用核心"

    # ⚠️ **手抄清单不许回来** —— 判据：种子里不该再出现按表逐个 delete 的写法
    code = seed_src.split('"""', 2)[-1]
    for table in ("Deliverable", "PipingResult", "ReportDefinition", "Stream"):
        assert f"delete({table})" not in code, f"手抄清单又回来了：delete({table})"


def test_shared_core_exists_and_is_importable() -> None:
    """共用核心必须**真的在**（不是只被提到）。"""
    assert PURGE_MODULE.exists(), PURGE_MODULE
    src = PURGE_MODULE.read_text(encoding="utf-8")
    for fn in ("collect_doomed", "edge_rows", "delete_order", "break_circular_refs", "apply"):
        assert f"def {fn}(" in src, fn
