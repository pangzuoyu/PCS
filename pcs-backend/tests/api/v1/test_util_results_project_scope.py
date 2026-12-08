"""⚠️ **`GET /api/v1/util/results` 的跨项目读**（批 S1 · TODO-128）。

## 缺陷（批 S1 的泛型守卫探针抓到的）

`GET /api/v1/util/results` 的项目守卫是**条件**的：

```python
if project_id is not None:
    await check_project_access_or_404(...)
```

⇒ ⇒ ⇒ **不传 `project_id` 时守卫根本不跑** ⇒ ⇒ ⇒ 而 service 层的过滤也是
⇒ ⇒ ⇒ 「传了才按项目过滤」⇒ ⇒ ⇒ **不传 = 全表返回** ⇒ ⇒ ⇒ **任何 DESIGNER
都能读到别人项目的公用工程消耗量**（与 TODO-179 / TODO-186 / `equipment-list`
同族）。

## 为什么单测抓不到

`tests/api/v1/test_util.py` 里对 `GET /util/results` 的用例**全部带
`project_id`** ⇒ ⇒ ⇒ 守卫**每次都触发** ⇒ ⇒ ⇒ 那个「不传」的口子**没人走**
⇒ ⇒ ⇒ 默认车道**全绿**。

## 本文件的断言（3 条）

1. **不传 `project_id`** ⇒ 只返回**我有授权的项目**的行（别人的看不到）
2. **传了别人的 `project_id`** ⇒ **404**（与「不存在」同形）
3. **传了我自己的 `project_id`** ⇒ 200 + 自己的行

⚠️ **必须用 `strict_client`** —— 默认 `client` 把守卫 mock 成永远 True
⇒ ⇒ ⇒ 断言 2 会**恒绿**（no-op）。
"""
from __future__ import annotations

import uuid

import pytest

from app.core.security import create_access_token
from app.models.project import Project, Workspace
from app.models.util import UtilResults

pytestmark = pytest.mark.asyncio

_SUB = "util-scope-probe"


def _token() -> str:
    return create_access_token(subject=_SUB, role="DESIGNER")


def _user_id() -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, _SUB)


async def _seed_project(db, name: str) -> tuple[uuid.UUID, uuid.UUID]:
    """建 project + workspace ⇒ 返回 `(project_id, workspace_id)`。

    ⚠️ **顺序**：先建 workspace（`project_id` 可空）⇒ 再建 project
    （`workspace_id` **NOT NULL** ⇒ 必须回填）⇒ 最后把 workspace 挂回 project。
    """
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type="FORMAL",
        owner_id=_user_id(),
        project_id=None,
        name=name,
    )
    db.add(ws)
    db.add(
        Project(
            project_id=project_id,
            workspace_id=workspace_id,
            project_no=name,
            project_name=name,
            owner_company="probe-co",
            location="probe-loc",
            project_type="CHEMICAL",
            design_phase="DESIGN",
        )
    )
    await db.flush()
    ws.project_id = project_id
    await db.flush()
    return project_id, workspace_id


async def _seed_result(db, project_id: uuid.UUID, workspace_id: uuid.UUID) -> UtilResults:
    row = UtilResults(
        project_id=project_id,
        workspace_id=workspace_id,
        consumption_json={"ELECTRICITY": 1.0},
    )
    db.add(row)
    await db.flush()
    return row


async def test_list_without_project_id_only_returns_authorized_projects(
    strict_client, db_session, grant_project
):
    """⚠️ **不传 `project_id` ⇒ 不得看到别人项目的行**（本条是缺陷的正向回归）。"""
    mine_p, mine_w = await _seed_project(db_session, "MINE")
    other_p, other_w = await _seed_project(db_session, "OTHER")
    await _seed_result(db_session, mine_p, mine_w)
    await _seed_result(db_session, other_p, other_w)
    await db_session.commit()
    await grant_project(_user_id(), mine_p)

    r = await strict_client.get(
        "/api/v1/util/results",
        headers={"Authorization": f"Bearer {_token()}"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body) == 1, f"别人的项目也漏出来了：{body}"
    assert body[0]["project_id"] == str(mine_p)


async def test_list_with_ungranted_project_id_is_404(strict_client, db_session, grant_project):
    """⚠️ **传了无权项目的 `project_id` ⇒ 404**（与「不存在」同形）。"""
    mine_p, mine_w = await _seed_project(db_session, "MINE2")
    other_p, other_w = await _seed_project(db_session, "OTHER2")
    await _seed_result(db_session, other_p, other_w)
    await db_session.commit()
    await grant_project(_user_id(), mine_p)

    r = await strict_client.get(
        "/api/v1/util/results",
        params={"project_id": str(other_p)},
        headers={"Authorization": f"Bearer {_token()}"},
    )
    assert r.status_code == 404, r.text


async def test_list_with_granted_project_id_is_200(strict_client, db_session, grant_project):
    """⚠️ **正向对照** —— 有授权 ⇒ 200 + 自己的行（只测 404 的话「永远拒绝」也能过）。"""
    mine_p, mine_w = await _seed_project(db_session, "MINE3")
    await _seed_result(db_session, mine_p, mine_w)
    await db_session.commit()
    await grant_project(_user_id(), mine_p)

    r = await strict_client.get(
        "/api/v1/util/results",
        params={"project_id": str(mine_p)},
        headers={"Authorization": f"Bearer {_token()}"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body) == 1
    assert body[0]["project_id"] == str(mine_p)
