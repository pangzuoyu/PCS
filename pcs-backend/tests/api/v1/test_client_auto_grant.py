"""批 S2m · T4 —— **路线 D 的规格测试**：默认 `client` 的「自动补授权」语义。

## 这组测试在守什么

批 S2m 把默认 `client` 从「把项目守卫 mock 成**永远 True**」改成
「**真跑**守卫 + 无权时**自动补一条授权行**」（路线 D · TODO-128 收尾半）。

⇒ ⇒ ⇒ 路线 D 是**一整套语义**（补什么 · 不补什么 · 补了算不算数）
⇒ ⇒ ⇒ 必须**有测试钉住** ⇒ ⇒ ⇒ 否则「把守卫改回 mock」或「补授权的边界
悄悄变了」都没人拦。

## 四条语义

| # | 语义 | 为什么重要 |
|---|---|---|
| 1 | 默认 `client` 无权 ⇒ **自动补授权** ⇒ 200 | D 的**正例**（否则几百个存量用例集体变红） |
| 2 | `no_auto_grant` opt-out ⇒ 无权即 **404** | 守卫语义用例的**逃生口**（不 opt-out ⇒ 假绿） |
| 3 | 已有 **revoked** 行 ⇒ **不复活** ⇒ 404 | 「撤销后不再可见」的语义**保住** |
| 4 | **未知项目** ⇒ **不建 `projects` 行** | D 只补授权行，**不伪造业务实体** |

## ⚠️ 为什么用「语句监听」而不是查库断言

自动补的授权行**不 commit**（`grant_project_access` 会 commit ⇒ 不可复用）
⇒ ⇒ ⇒ 请求结束时该请求的 session **回滚** ⇒ ⇒ ⇒ 事后查库**看不到**那行
⇒ ⇒ ⇒ 「查库断言」在 D 上是**空的**。

⇒ ⇒ ⇒ 这里监听引擎的 `before_cursor_execute` ⇒ ⇒ ⇒ **当场**看见
「有没有 INSERT user_projects」「补的角色是什么」「有没有 INSERT projects」。
"""
# client-ok: **本文件就是 `client` 这条入口的规格测试** ⇒ ⇒ ⇒ 用 `client`
#   是**被测对象本身**（不是「顺手用了」）⇒ ⇒ ⇒ 迁到 `strict_client` 会让它
#   **测不到东西** ⇒ ⇒ ⇒ ⇒ 本行**长期保留**（不属于 TODO-141 的待迁债务）。

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import event

from app.models.project import UserProject
from app.services.token_issuer import derive_user_id

pytestmark = pytest.mark.asyncio

#: `sample_user_token` 的 subject ⇒ ⇒ ⇒ actor 的权威 user_id（`uuid5` 派生）。
_TOKEN_SUBJECT = "test-user"

#: 被测端点 —— `GET /api/v1/checklist/projects/{project_id}`
#: （`app/api/v1/checklist.py:33`）⇒ ⇒ ⇒ **走 `check_project_access_or_404`**
#: ⇒ ⇒ ⇒ 是「项目维度 + 真守卫」的最小样本（返回空列表，不带副作用）。
_ENDPOINT = "/api/v1/checklist/projects/{project_id}"


@pytest.fixture
def auth(sample_user_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {sample_user_token}"}


@pytest.fixture
def actor_id() -> uuid.UUID:
    """请求里那个 actor 的 user_id（`uuid5(NAMESPACE_DNS, "test-user")`）。"""
    return derive_user_id(_TOKEN_SUBJECT)


@pytest.fixture
def statements(db_engine) -> list[tuple[str, Any]]:
    """记录请求期间执行过的 SQL（`(语句, 参数)`）。

    ⚠️ **为什么监听 `before_cursor_execute`**：D 补的授权行**不 commit**
    ⇒ ⇒ ⇒ 请求结束就回滚 ⇒ ⇒ ⇒ 事后查库看不见 ⇒ ⇒ ⇒ 只能**当场**监听。
    """
    recorded: list[tuple[str, Any]] = []

    def _hook(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        recorded.append((statement, parameters))

    event.listen(db_engine.sync_engine, "before_cursor_execute", _hook)
    try:
        yield recorded
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", _hook)


def _inserts_into(recorded: list[tuple[str, Any]], table: str) -> list[Any]:
    """挑出 `INSERT INTO <table>` 的参数（大小写不敏感）。"""
    out: list[Any] = []
    for statement, parameters in recorded:
        head = statement.lstrip().upper()
        if head.startswith("INSERT") and f"INTO {table.upper()}" in head:
            out.append(parameters)
    return out


# ---------------------------------------------------------------------------
# 语义 1 · 默认 client 无权 ⇒ 自动补授权 ⇒ 200
# ---------------------------------------------------------------------------
async def test_default_client_auto_grants_and_returns_200(
    client, auth, project_id, statements
):
    """默认 `client` 撞上项目守卫 ⇒ ⇒ ⇒ **自动补一条授权行** ⇒ ⇒ ⇒ 200。

    ⚠️ `project_id` 夹具给的是**另一个** user（随机 uuid4）的授权
    ⇒ ⇒ ⇒ token 里的 actor（`test-user`）对它是**无权**的
    ⇒ ⇒ ⇒ 这里测的正是 D 的正例。

    ⚠️ 补出来的角色**必须是 `DESIGNER`** —— 绝不能是 `PROJECT_LEAD`
    ⇒ ⇒ ⇒ 否则会绕过签署矩阵的角色绑定 ⇒ ⇒ ⇒ 「无权 ⇒ 403」的断言假绿。
    """
    resp = await client.get(_ENDPOINT.format(project_id=project_id), headers=auth)

    assert resp.status_code == 200, resp.text
    inserted = _inserts_into(statements, "user_projects")
    assert len(inserted) == 1, f"应当**恰好**补一条授权行，实际 {len(inserted)} 条"
    assert "DESIGNER" in str(inserted[0]), (
        f"补出来的角色不是 DESIGNER：{inserted[0]}"
    )


# ---------------------------------------------------------------------------
# 语义 2 · opt-out ⇒ 无权即 404
# ---------------------------------------------------------------------------
async def test_no_auto_grant_opt_out_still_denies(
    client, auth, project_id, statements, no_auto_grant
):
    """`no_auto_grant` ⇒ ⇒ ⇒ **不补授权** ⇒ ⇒ ⇒ 守卫真跑 ⇒ ⇒ ⇒ 404。

    ⚠️ 这是**守卫语义用例的逃生口**：断言「无权 ⇒ 404」的用例**必须**请求
    `no_auto_grant` ⇒ ⇒ ⇒ 否则自动补授权把 404 变成 200 ⇒ ⇒ ⇒ 假绿。
    """
    resp = await client.get(_ENDPOINT.format(project_id=project_id), headers=auth)

    assert resp.status_code == 404, resp.text
    assert not _inserts_into(statements, "user_projects"), (
        "opt-out 之后仍补了授权行 ⇒ ⇒ ⇒ opt-out 失效"
    )


# ---------------------------------------------------------------------------
# 语义 3 · 已有 revoked 行 ⇒ 不复活
# ---------------------------------------------------------------------------
async def test_revoked_grant_is_not_revived(
    client, auth, db_session, project_id, statements, actor_id
):
    """已有 **revoked** 的授权行 ⇒ ⇒ ⇒ D **不碰它** ⇒ ⇒ ⇒ 仍然 404。

    ⚠️ **为什么这条最要紧**：D 若用 `grant_project_access` 补授权
    ⇒ ⇒ ⇒ 那个函数会**复活 revoked 行** ⇒ ⇒ ⇒ 「撤销后不再可见」的语义
    被毁 ⇒ ⇒ ⇒ 而且是**静默**的（用例照绿）。

    ⇒ ⇒ ⇒ 这里钉住：**已有行（含 revoked）一律不动**。
    """
    row = UserProject(
        user_id=actor_id,
        project_id=project_id,
        role_in_project="DESIGNER",
        granted_by=None,
        revoked_at=datetime.now(UTC),  # ⚠️ 非空 ⇒ 已撤销
    )
    db_session.add(row)
    await db_session.commit()

    # ⚠️ 只看**请求期间**的语句 ⇒ ⇒ ⇒ 先把造数据的 INSERT 抹掉。
    statements.clear()
    resp = await client.get(_ENDPOINT.format(project_id=project_id), headers=auth)

    assert resp.status_code == 404, resp.text
    assert not _inserts_into(statements, "user_projects"), (
        "已有 revoked 行时**又补了一条** ⇒ ⇒ ⇒ 撤销语义被毁"
    )

    await db_session.refresh(row)
    assert row.revoked_at is not None, "revoked 行被复活了"


# ---------------------------------------------------------------------------
# 语义 4 · 未知项目 ⇒ 不建 projects 行
# ---------------------------------------------------------------------------
async def test_unknown_project_does_not_create_project_row(
    client, auth, statements
):
    """**未知项目** ⇒ ⇒ ⇒ D **不伪造** `projects` 行。

    ⚠️ D 补的是**授权行**（让守卫放行）⇒ ⇒ ⇒ 但**业务实体**（项目）
    不该被凭空造出来 ⇒ ⇒ ⇒ 否则「未知项目 ⇒ 404」那类语义被改写。

    ⚠️ 本仓库的 SQLite 单测**不强制 FK**（实测 `PRAGMA foreign_keys` = 0）
    ⇒ ⇒ ⇒ 补授权行**不会**报 FK 错 ⇒ ⇒ ⇒ 也就**不会**触发「补父行」那条路
    ⇒ ⇒ ⇒ 这里断言「没有 INSERT projects」是**有效**的（不是恒真）。
    """
    unknown = uuid.uuid4()

    resp = await client.get(_ENDPOINT.format(project_id=unknown), headers=auth)

    assert not _inserts_into(statements, "projects"), (
        "D 为未知项目**造了 projects 行** ⇒ ⇒ ⇒ 业务实体被伪造"
    )
    # ⚠️ SQLite 不强制 FK ⇒ ⇒ ⇒ 补授权行**成功** ⇒ ⇒ ⇒ 端点拿到的是
    #    「空清单」而不是「项目不存在」⇒ ⇒ ⇒ 状态码**不是** 404
    #    （这正是「D 只补授权、不伪造实体」的代价 ⇒ ⇒ ⇒ 记在这里免得被误读）。
    assert resp.status_code in (200, 404), resp.text
