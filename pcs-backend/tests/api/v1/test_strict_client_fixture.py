"""`strict_client` fixture 本身的测试 —— P9B-4 紧急批次 T1。

## 这个文件在钉什么

「**端点缺项目守卫**」这类缺陷**测不出来**的根因：`tests/conftest.py` 的
`client` fixture 把 `UserProjectService.check_user_project_access` **mock 成
永远 True** ⇒ 任何「越权被拒」的断言在它上面都是**空断言**（守卫压根没跑）。

⇒ 本文件把「两套 client 的差别」**钉成事实**：

- `strict_client` ⇒ 无授权行 ⇒ **404**（守卫真跑了，且**不补**授权）
- `client` ⇒ 无授权行 ⇒ **200**（守卫**也**真跑了，但 D **自动补了**授权行）

⚠️ **第二条是故意记录「默认 client 是宽松的」**—— **别删**。
⚠️ **批 S2m · T4 之后语义变了**（路线 D · TODO-128 收尾半）：
默认 `client` **不再 mock 守卫**（守卫真跑）⇒ ⇒ ⇒ 它是「**无权 ⇒ 自动补
授权 ⇒ 200**」⇒ ⇒ ⇒ **不是**「绕过守卫」⇒ ⇒ ⇒ 差别从「守卫有没有跑」
变成了「**补不补授权**」。
⇒ ⇒ ⇒ 它的意义**不变**（让人知道默认 client **测不出越权**）⇒ ⇒ ⇒
断言「无权 ⇒ 404」的用例**必须**用 `strict_client`（或 `no_auto_grant`）。
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。

from __future__ import annotations

import uuid

import pytest

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


@pytest.fixture
def designer_headers() -> dict:
    return {
        "Authorization": f"Bearer {create_access_token(subject='designer-user', role='DESIGNER')}"
    }


@pytest.fixture
def designer_user_id() -> uuid.UUID:
    """`designer-user` 派生 UUID（与 `current_actor` 一致：uuid5(DNS, sub)）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, "designer-user")


async def _make_project(db_session) -> uuid.UUID:
    """建一个**没有授权行**的项目。"""
    from app.models.project import Project, Workspace

    workspace_id = uuid.uuid4()
    db_session.add(
        Workspace(
            workspace_id=workspace_id,
            workspace_type="FORMAL",
            name="WS",
            status="ACTIVE",
        )
    )
    await db_session.commit()

    project_id = uuid.uuid4()
    db_session.add(
        Project(
            project_id=project_id,
            workspace_id=workspace_id,
            project_no=f"P-{project_id.hex[:8]}",
            project_name="测试项目",
            owner_company="PCS",
            location="示例城市",
            project_type="PETROLEUM",
            design_phase="EXECUTIVE_DESIGN",
            unit_system="SI",
        )
    )
    await db_session.commit()
    return project_id


async def test_strict_client_rejects_a_user_without_project_grant(
    strict_client, db_session, designer_headers
):
    """`strict_client` 不 mock 守卫 ⇒ 无授权行的用户 ⇒ **404**（不是 200）。"""
    project_id = await _make_project(db_session)

    r = await strict_client.get(
        f"/api/v1/projects/{project_id}/streams", headers=designer_headers
    )
    assert r.status_code == 404, r.text


async def test_strict_client_allows_a_user_with_project_grant(
    strict_client, db_session, designer_headers, designer_user_id, grant_project
):
    """有授权行 ⇒ **200** ⇒ 证明上面那条 404 不是「端点坏了」。"""
    project_id = await _make_project(db_session)
    await grant_project(designer_user_id, project_id, username="designer-user")

    r = await strict_client.get(
        f"/api/v1/projects/{project_id}/streams", headers=designer_headers
    )
    assert r.status_code == 200, r.text


async def test_default_client_auto_grants_instead_of_bypassing_the_guard(
    client, db_session, designer_headers
):
    """⚠️ 默认 `client` ⇒ 同条件下 **200**。

    ⚠️ **批 S2m · T4 之后语义变了**：默认 `client` **不再**把守卫 mock 成
    永远 True ⇒ ⇒ ⇒ 守卫**真跑**了 ⇒ ⇒ ⇒ 它是「无权 ⇒ **自动补一条授权行**
    ⇒ 200」⇒ ⇒ ⇒ **不是**「绕过守卫」。

    ⇒ ⇒ ⇒ 这条测试仍然**故意**记录「默认 client **宽松**」这个事实 ——
    **别删** ⇒ ⇒ ⇒ 它的意义是：让人知道**默认 client 测不出越权**
    ⇒ ⇒ ⇒ 断言「无权 ⇒ 404」必须用 `strict_client`（或 `no_auto_grant`）。
    """
    project_id = await _make_project(db_session)

    r = await client.get(
        f"/api/v1/projects/{project_id}/streams", headers=designer_headers
    )
    assert r.status_code == 200, r.text


async def test_strict_client_stays_strict_even_when_the_legacy_client_is_requested(
    client, strict_client, db_session, designer_headers
):
    """⚠️ **同一个测试里既请求 `client` 又请求 `strict_client`** ⇒
    `client` 的 monkeypatch 会**替换守卫**（批 S2m · T4 之后是「自动补授权」
    包装器，之前是「mock 成永远 True」）⇒ `strict_client` 仍必须**严格**。

    这是「守卫测试假绿」的**头号来源** ⇒ 所以 `strict_client` 在**每次请求前**
    把守卫还原成真身 ⇒ 无论 fixture 的建立顺序如何。
    """
    project_id = await _make_project(db_session)

    r = await strict_client.get(
        f"/api/v1/projects/{project_id}/streams", headers=designer_headers
    )
    assert r.status_code == 404, (
        f"守卫被 `client` 的 mock 掉了 ⇒ 守卫测试会假绿：{r.text}"
    )
