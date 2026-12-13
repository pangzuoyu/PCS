"""ADMIN「角色分配」端点（TODO-092 · 批 A1）。

## 为什么这些断言长这样

`users.roles` **不参与请求期鉴权** —— `current_actor` 读的是 JWT 的 `role`
claim（`app/api/v1/config.py:552,591`）⇒ 写列**本身**不会让权限立刻变。
本批同时把 `/auth/refresh` 改成**查库取角色**（`auth.py`）⇒ 于是「改角色
⇒ 下次 refresh 拿到新角色」才成立 ⇒ 这是本文件的核心断言。

⚠️ 但**在手 access token 仍按旧角色**（access 无 `tv` · ADR-0046 §④）
⇒ 断言只针对 **refresh 出来的 access**。

## 覆盖语义（已接受 · 非缺陷）

手工写的角色**会被下次真实登录覆盖**（`token_issuer._write_real_role`
⇒ `roles=[role]` 无条件覆盖）⇒ 本端点是「临时纠错 / 临时授权」，
不是「永久角色来源」。AD 同步在**组映射不到角色**时**保留**手工值
（`ad_sync._apply` 的 `None` 语义）。
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
import uuid

import pytest


def _token(username: str, role: str) -> dict[str, str]:
    from app.core.security import create_access_token
    return {"Authorization": f"Bearer {create_access_token(subject=username, role=role)}"}


ADMIN = _token("root", "SYSTEM_ADMIN")
DESIGNER = _token("dev1", "DESIGNER")


async def _mk_user(db_session, *, username="alice", roles=None, token_version=1):
    from app.models.project import User
    u = User(
        user_id=uuid.uuid5(uuid.NAMESPACE_DNS, username),
        username=username,
        display_name=username,
        roles=list(roles) if roles is not None else ["DESIGNER"],
        ad_groups=[],
        status="ACTIVE",
        token_version=token_version,
    )
    db_session.add(u)
    # ⚠️ **必须 commit，不能只 flush** —— 端点 4xx 时请求会话会 rollback
    #    ⇒ SQLite 内存库是**单连接**（StaticPool）⇒ 那个 rollback 会把本会话
    #    未提交的插入**一起回滚掉** ⇒ 之后查不到这一行（NoResultFound）。
    await db_session.commit()
    return u


# --------------------------------------------------------------------------
# 契约
# --------------------------------------------------------------------------

def test_roles_route_exists():
    """端点必须挂在 admin router 上（与 disable 同族）。"""
    from fastapi import FastAPI

    from app.api.v1 import api_router

    app = FastAPI()
    app.include_router(api_router)
    paths = app.openapi()["paths"]
    assert "/api/v1/admin/users/{user_id}/roles" in paths, paths.keys()


# --------------------------------------------------------------------------
# 鉴权
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_set_roles_requires_system_admin(client, db_session):
    u = await _mk_user(db_session, username="alice")
    r = await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "REVIEWER"},
        headers=DESIGNER,
    )
    assert r.status_code == 403, r.text


@pytest.mark.asyncio
async def test_set_roles_requires_body(client, db_session):
    """缺 body ⇒ 422（FastAPI 的请求体校验）。"""
    u = await _mk_user(db_session, username="alice")
    r = await client.put(f"/api/v1/admin/users/{u.user_id}/roles", headers=ADMIN)
    assert r.status_code == 422, r.text


# --------------------------------------------------------------------------
# 校验
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_set_roles_rejects_invalid_role(client, db_session):
    """非法角色 ⇒ 422 且**不落库**。

    ⚠️ 词表 = `ALLOWED_ROLES`（`config.py:93-103`）⇒ `DATA_ADMIN`
    **不在其中**（它在 `ApprovalRole` 里）⇒ 写进去会让该用户下次 refresh
    拿 403 `INVALID_ROLE` ⇒ 必须拒收。
    """
    u = await _mk_user(db_session, username="alice")
    r = await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "DATA_ADMIN"},
        headers=ADMIN,
    )
    assert r.status_code == 422, r.text
    # ⚠️ 不能 `db_session.refresh(u)` —— 端点抛错会让请求会话回滚 ⇒ 实例脱离本会话
    #    ⇒ 重新查一遍（回滚不影响已提交的初始行）。
    from sqlalchemy import select

    from app.models.project import User

    roles = (
        await db_session.execute(select(User.roles).where(User.user_id == u.user_id))
    ).scalar_one()
    assert roles == ["DESIGNER"]


@pytest.mark.asyncio
async def test_set_roles_unknown_user_404(client):
    missing = uuid.uuid5(uuid.NAMESPACE_DNS, "nobody")
    r = await client.put(
        f"/api/v1/admin/users/{missing}/roles",
        json={"role": "REVIEWER"},
        headers=ADMIN,
    )
    assert r.status_code == 404, r.text


@pytest.mark.asyncio
async def test_cannot_change_own_role(client, db_session):
    """禁改自己 ⇒ 409。

    否则 admin 能把自己降级 ⇒ 把自己关在门外 ⇒ 只能靠别人救。
    """
    from app.models.project import User

    root = User(
        user_id=uuid.uuid5(uuid.NAMESPACE_DNS, "root"),
        username="root",
        display_name="root",
        roles=["SYSTEM_ADMIN"],
        ad_groups=[],
        status="ACTIVE",
        token_version=1,
    )
    db_session.add(root)
    await db_session.flush()

    r = await client.put(
        f"/api/v1/admin/users/{root.user_id}/roles",
        json={"role": "DESIGNER"},
        headers=ADMIN,
    )
    assert r.status_code == 409, r.text


# --------------------------------------------------------------------------
# 写入语义
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_set_roles_updates_column_and_token_version(client, db_session):
    """同事务：`roles=[role]` + `token_version += 1`（照 disable 的形状）。"""
    u = await _mk_user(db_session, username="alice", token_version=1)
    r = await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "REVIEWER"},
        headers=ADMIN,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["roles"] == ["REVIEWER"]
    assert body["token_version"] == 2

    await db_session.refresh(u)
    assert u.roles == ["REVIEWER"]
    assert u.token_version == 2


@pytest.mark.asyncio
async def test_set_roles_writes_audit(client, db_session):
    """写 `USER_ROLE_UPDATED` 审计（谁改的 · 从什么改成什么）。"""
    from app.models.system import AuditLog

    u = await _mk_user(db_session, username="alice")
    await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "REVIEWER"},
        headers=ADMIN,
    )
    rows = (
        await db_session.execute(
            AuditLog.__table__.select()
            .with_only_columns(
                AuditLog.__table__.c.action,
                AuditLog.__table__.c.detail_json,
            )
            .where(AuditLog.__table__.c.action == "USER_ROLE_UPDATED")
        )
    ).all()
    assert rows, "改角色必须写审计，否则无法追责「谁把谁降了级」"
    detail = rows[0][1]
    assert isinstance(detail, dict)
    assert detail["new_role"] == "REVIEWER"
    assert detail["old_role"] == "DESIGNER"


@pytest.mark.asyncio
async def test_set_roles_invalidates_existing_refresh(client, db_session):
    """`tv += 1` ⇒ 存量 refresh 全部 401（跨进程有效）。"""
    from app.core.security import create_refresh_token

    u = await _mk_user(db_session, username="alice", token_version=1)
    stale = create_refresh_token(subject="alice", role="DESIGNER", extra={"tv": 1})
    r = await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "REVIEWER"},
        headers=ADMIN,
    )
    assert r.status_code == 200, r.text
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": stale})
    assert r.status_code == 401, r.text


# --------------------------------------------------------------------------
# 核心：改角色 ⇒ refresh 拿到的**新** access 带新角色
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_refresh_after_role_change_issues_new_role(client, db_session):
    """改角色后 refresh 出来的 access 带**新**角色。

    这条是本批的核心断言（`TODO-092` 的立身之本）：
    `users.roles` 此前**完全不参与**鉴权（`current_actor` 读 JWT claim
    ⇒ refresh 沿用旧 claim ⇒ 改列等于没改）⇒ 本批把 refresh 改成查库取角色。
    """
    from app.core.security import create_refresh_token

    u = await _mk_user(db_session, username="alice", roles=["DESIGNER"], token_version=1)
    r = await client.put(
        f"/api/v1/admin/users/{u.user_id}/roles",
        json={"role": "REVIEWER"},
        headers=ADMIN,
    )
    assert r.status_code == 200, r.text

    fresh = create_refresh_token(subject="alice", role="DESIGNER", extra={"tv": 2})
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": fresh})
    assert r.status_code == 200, r.text

    from app.core.security import decode_token

    payload = decode_token(r.json()["access_token"])
    assert payload["role"] == "REVIEWER"


@pytest.mark.asyncio
async def test_refresh_without_users_row_keeps_claim(client):
    """**无 `users` 行** ⇒ 沿用 refresh 里的 claim。

    mock 登录不落 `users` 表（ADR-0046 §③b）⇒ 若这里去查库拿不到角色就
    抛错 ⇒ mock 路径整个断掉 ⇒ 必须 fail-safe 回落到 claim。
    """
    from app.core.security import create_refresh_token

    fresh = create_refresh_token(subject="ghost", role="DESIGNER", extra={"tv": 0})
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": fresh})
    assert r.status_code == 200, r.text

    from app.core.security import decode_token

    payload = decode_token(r.json()["access_token"])
    assert payload["role"] == "DESIGNER"


@pytest.mark.asyncio
async def test_refresh_with_empty_roles_keeps_claim(client, db_session):
    """`roles` 为空 ⇒ 沿用 claim（别把用户锁在外面）。"""
    from app.core.security import create_refresh_token

    u = await _mk_user(db_session, username="alice", roles=[], token_version=1)
    fresh = create_refresh_token(subject="alice", role="DESIGNER", extra={"tv": 1})
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": fresh})
    assert r.status_code == 200, r.text

    from app.core.security import decode_token

    payload = decode_token(r.json()["access_token"])
    assert payload["role"] == "DESIGNER"
