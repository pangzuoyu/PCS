"""`seed_e2e_flows.py --reset` 的**真 PG** 守卫（TODO-227 · PG 车道）。

## 为什么必须真 PG

原缺陷就是**真 PG** 上暴露的：

```
update or delete on table "projects" violates foreign key constraint
"fk_pms_items_project_id_projects" on table "pms_items"
```

⇒ ⇒ ⇒ SQLite 默认**不强制**外键 ⇒ ⇒ ⇒ 默认车道测的是「我们算的顺序对不对」
⇒ ⇒ ⇒ 真 PG 测的是「**PG 会不会拒收**」⇒ ⇒ ⇒ ⇒ 两条都要。

## 安全性（⚠️ 共享测试库 ⇒ 必须零残留）

- 本文件**只删自己造的行**（**随机 id** ⇒ 别的行碰不到
  ⇒ ⇒ ⇒ 不用种子的固定 id —— PG 车道的库里**可能已经存在**那些行 ⇒ PK 会撞）；
- ⚠️ **整个测试跑在一个事务里** ⇒ ⇒ ⇒ 结尾 **rollback**
  ⇒ ⇒ ⇒ ⇒ ⇒ 共享测试库里**一行残留都不留**（连 `users` 都不动）。

⇒ ⇒ ⇒ 与 E2E 车道**互斥**（同一个库 ⇒ 并发跑会 DDL 等锁）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 只能走 `bash scripts/pytest_pg.sh`。
"""

from __future__ import annotations

import os
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine


def _lane_url() -> str | None:
    """PG 车道的库 URL（`scripts/pytest_pg.sh` 导出的 `TEST_DATABASE_URL`）。"""
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or "pcs_pgtest" not in url:
        return None
    return url.replace("postgresql+psycopg://", "postgresql+asyncpg://").replace(
        "+psycopg", "+asyncpg"
    )


@pytest.mark.pg
@pytest.mark.asyncio
async def test_purge_scope_satisfies_real_postgres_foreign_keys() -> None:
    """真 PG：派生出来的删除顺序 ⇒ **PG 不拒收**（外键强制真的生效）。"""
    url = _lane_url()
    if url is None:
        pytest.skip("不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑")

    from app.db.base import Base
    from app.models.pms import PmsItem
    from app.models.project import Project, User, UserProject, Workspace
    from scripts._purge import purge_scope

    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            session = AsyncSession(bind=conn, expire_on_commit=False)
            try:
                # ⚠️ **随机 id**（不用种子的固定 id）⇒ ⇒ ⇒ 绝不碰别的行
                workspace_id = uuid.uuid4()
                personal_workspace_id = uuid.uuid4()
                project_id = uuid.uuid4()
                # ⚠️ **工作区必须先插** —— `projects.workspace_id` 的 FK 在 ORM 里
                #    声明成 `ForeignKey(..., use_alter=True)`（bug-146）⇒ ⇒ ⇒
                #    **SQLAlchemy 不按它排插入顺序** ⇒ ⇒ ⇒ 一次 add_all 会先插
                #    `projects` ⇒ ⇒ ⇒ ⇒ `fk_projects_workspace_id` 拒收 ⇒ ⇒ ⇒ ⇒
                #    ⇒ ⇒ ⇒ 所以分两步（先工作区 · flush · 再项目）。
                session.add_all(
                    [
                        Workspace(
                            workspace_id=workspace_id,
                            workspace_type="FORMAL",
                            name="pg-reset-drill",
                        ),
                        Workspace(
                            workspace_id=personal_workspace_id,
                            workspace_type="PERSONAL",
                            name="pg-reset-drill-personal",
                        ),
                    ]
                )
                await session.flush()
                session.add(
                    Project(
                        project_id=project_id,
                        project_no=f"E2E-FLOW-PG-{project_id.hex[:6]}",
                        project_name="pg reset drill",
                        owner_company="t",
                        location="t",
                        project_type="test",
                        design_phase="BASIC",
                        unit_system="SI",
                        status="ACTIVE",
                        workspace_id=workspace_id,
                    )
                )
                await session.flush()

                # ⚠️ **这一行就是当年炸掉的地方**（引用 `projects` ⇒ 挡住项目删除）
                item_id = uuid.uuid4()
                session.add(
                    PmsItem(
                        item_id=item_id,
                        project_id=project_id,
                        workspace_id=workspace_id,
                        pms_no="E2E-PMS-PG-001",
                        description="挡住项目删除的那一行",
                        pms_class="STEEL",
                        hazard_level="LOW",
                    )
                )
                user_id = uuid.uuid4()
                session.add(
                    User(
                        user_id=user_id,
                        username="e2e-pg-reset-user",
                        display_name="e2e-pg-reset-user",
                    )
                )
                session.add(
                    UserProject(
                        user_id=user_id,
                        project_id=project_id,
                        role_in_project="DESIGNER",
                    )
                )
                await session.flush()

                deleted, _notes = await purge_scope(
                    session,
                    Base.metadata,
                    {
                        ("projects", ("project_id",)): {(project_id,)},
                        ("workspaces", ("workspace_id",)): {
                            (workspace_id,),
                            (personal_workspace_id,),
                        },
                    },
                    protected_tables=frozenset({"users"}),
                )
                await session.flush()
                assert deleted > 0

                assert (
                    await session.execute(
                        select(func.count())
                        .select_from(PmsItem)
                        .where(PmsItem.item_id == item_id)
                    )
                ).scalar_one() == 0
                assert (
                    await session.execute(
                        select(func.count())
                        .select_from(Project)
                        .where(Project.project_id == project_id)
                    )
                ).scalar_one() == 0
                # ⚠️ **用户不许被删**
                assert (
                    await session.execute(
                        select(func.count())
                        .select_from(User)
                        .where(User.user_id == user_id)
                    )
                ).scalar_one() == 1
            finally:
                # ⚠️ **回滚** ⇒ ⇒ ⇒ 共享测试库里**零残留**
                await session.rollback()
    finally:
        await engine.dispose()
