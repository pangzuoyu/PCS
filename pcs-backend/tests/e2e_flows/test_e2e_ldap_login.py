"""**真 LDAP** 登录路径 E2E（TODO-236）。

## 覆盖什么

`POST /api/v1/auth/login` 的**真**路径，一段都不省：

1. **LDAP bind**（`app/services/ldap_client.py::authenticate`）
   —— 用 seed 用户名/口令真的去目录里 bind 一次
2. **组 → 角色映射**（`app/services/ldap_client.py::resolve_role`）
   —— 角色**来自 LDAP 组**，不是来自请求体
3. **真 JWT 签发**（`app/core/security.py::create_access_token` + `issue_tokens`）
   —— token 能被 `/auth/me` 真的认出来
4. **惰性建 users 行**（`issue_tokens(persist_user=True)`）
5. **登录审计落库**（`LOGIN_SUCCESS` / `LOGIN_FAILED`）

## ⚠️ 为什么 mock 登录替代不了

`/auth/mock-login` 直接造 token ⇒ ⇒ ⇒ **不碰 LDAP**、**不落 users 行**
⇒ ⇒ ⇒ 上面 ①②④ 三段**零覆盖** ⇒ ⇒ ⇒ 「LDAP 组映射错了」这种缺陷
在 mock 通道**永远看不见**。

## ⚠️ 前置条件：LDAP 容器必须起着

```bash
docker compose up -d openldap
docker compose run --rm openldap-seed
```

⚠️ **LDAP 不可达 ⇒ 本文件直接判红（不 skip）** ——
E2E 车道的 fail-closed 闸门③本来就**禁止 skip**
（「有测试被 skip ⇒ 判红」）⇒ ⇒ ⇒ 用 skip 表达「没 LDAP」
= 车道绿灯**不携带信息** ⇒ ⇒ ⇒ 那正是本仓最恨的假绿形状。
⇒ ⇒ ⇒ 真检查放在**测试断言**里（目录里没有用户 ⇒ 登录 401 ⇒ 断言红）。

## ⚠️ 限流

登录端点按 IP 限流 **10 次/分钟**；401 还会走 RBAC 拒绝限流（>5/min ⇒ 429）
⇒ ⇒ ⇒ 每个用例前清空窗口（本文件 autouse fixture）
⇒ ⇒ ⇒ 否则「多跑几遍」会把用例**自己**限流掉 ⇒ ⇒ ⇒ 症状与病因相隔很远。
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.core.security import decode_token
from app.models.system import AuditLog
from app.services._sliding_window_rate_limit import clear_all_rate_limits

#: E2E 车道专属（真 PG · 隔离 schema · 真 LDAP）。
pytestmark = pytest.mark.e2e

#: compose 里的 seed 用户（`infra/ldap/seed.ldif`）⇒ 用户名 / 口令 / 期望角色。
#:
#: ⚠️ **期望角色来自 LDAP 组**（`ldap_group_role_map` 默认值）：
#: `DESIGNER_GROUP→DESIGNER` · `CHECKER_GROUP→CHECKER` ·
#: `APPROVER_GROUP→APPROVER` · `ADMIN_GROUP→SYSTEM_ADMIN`。
SEED_USERS: list[tuple[str, str, str]] = [
    ("alice", "alice_pw", "DESIGNER"),
    ("bob", "bob_pw", "CHECKER"),
    ("carol", "carol_pw", "APPROVER"),
    ("dan", "dan_pw", "SYSTEM_ADMIN"),
]

LOGIN_URL = "/api/v1/auth/login"


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    """每个用例前清空限流窗口（登录 10/min + 401 拒绝 5/min）。

    ⚠️ **为什么必须**：限流是**进程内**的滑动窗口 ⇒ ⇒ ⇒ 连着跑几条登录
    用例就会**自己把自己限流掉** ⇒ ⇒ ⇒ 症状（429）与病因（断言错了）
    相差很远 ⇒ ⇒ ⇒ 排查成本高。
    """
    clear_all_rate_limits()
    yield
    clear_all_rate_limits()


@pytest.fixture(scope="module")
def ldap_directory() -> str:
    """确认 LDAP 目录**真的可达且已灌种** ⇒ ⇒ 否则直接判红（附上怎么起）。

    ⚠️ **不 skip**（理由见模块 docstring）—— 「没 LDAP」是**环境没就位**，
    不是「用例不适用」⇒ ⇒ ⇒ 报成 skip 会让车道绿灯**不携带信息**。

    ⚠️ **探测用 seed 用户自己的口令**（不是 admin）⇒ ⇒ ⇒ **不碰任何
    管理员凭据** ⇒ ⇒ ⇒ 「目录可达」与「目录已灌种」一次 bind 就验完了。
    """
    import ldap3
    from ldap3.core.exceptions import LDAPException

    from app.core.config import get_settings

    settings = get_settings()
    server = ldap3.Server(settings.ldap_url, get_info=ldap3.NONE)
    for username, password, _role in SEED_USERS:
        try:
            conn = ldap3.Connection(
                server,
                user=settings.ldap_user_dn_template.format(username=username),
                password=password,
                auto_bind=True,
                read_only=True,
            )
        except LDAPException as exc:  # pragma: no cover —— 环境没就位
            pytest.fail(
                f"LDAP 不可达或 seed 用户 {username} 不存在（{settings.ldap_url}）：{exc}\n"
                "⇒ 先起：docker compose up -d openldap && docker compose run --rm openldap-seed"
            )
        conn.unbind()
    return settings.ldap_url


async def _login(client, username: str, password: str):
    return await client.post(LOGIN_URL, json={"username": username, "password": password})


# ---------------------------------------------------------------------------
# ① LDAP bind + 组→角色映射
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("username", "password", "expected_role"), SEED_USERS)
async def test_login_binds_ldap_and_maps_group_to_role(
    e2e_client, ldap_directory, username, password, expected_role
):
    """真 bind 成功 ⇒ ⇒ ⇒ 角色 = **LDAP 组**映射出来的（不是请求体给的）。"""
    resp = await _login(e2e_client, username, password)

    assert resp.status_code == 200, (
        f"登录失败：{resp.status_code} {resp.text}"
        "⇒ LDAP 不可达 / 口令不对 / 组映射缺失（见 ldap_directory fixture 的提示）"
    )
    body = resp.json()
    assert body["username"] == username
    assert body["role"] == expected_role, (
        f"{username} 的角色应为 {expected_role}（LDAP 组映射）"
        f"⇒ 实际 {body['role']} ⇒ ⇒ ⇒ 检查 seed.ldif 的 memberOf 与 ldap_group_role_map"
    )
    assert body["token_type"] == "bearer"
    assert body["access_token"] and body["refresh_token"]


@pytest.mark.parametrize(("username", "password", "expected_role"), SEED_USERS)
async def test_issued_token_carries_role_and_works_on_me(
    e2e_client, ldap_directory, username, password, expected_role
):
    """签发的**真 JWT** ⇒ ⇒ ⇒ 能解出 role ⇒ ⇒ ⇒ `/auth/me` 认这个 token。"""
    resp = await _login(e2e_client, username, password)
    assert resp.status_code == 200, resp.text
    access_token = resp.json()["access_token"]

    # ① token 本身是**真 JWT**（HS256 签名可解）⇒ ⇒ ⇒ 不是 mock 造的字符串。
    payload = decode_token(access_token)
    assert payload["sub"] == username
    assert payload["role"] == expected_role
    assert payload["type"] == "access"

    # ② 它**真的能过鉴权**（`current_user` 会查 users 行 ⇒ ⇒ ⇒ 也覆盖惰性建行）。
    me = await e2e_client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me.status_code == 200, me.text
    assert me.json()["username"] == username
    assert me.json()["role"] == expected_role


# ---------------------------------------------------------------------------
# ② 失败路径
# ---------------------------------------------------------------------------


async def test_login_with_wrong_password_is_401(e2e_client, ldap_directory):
    """口令错 ⇒ ⇒ ⇒ 401 `INVALID_CREDENTIALS`（**不是** 503 / 500）。"""
    resp = await _login(e2e_client, "alice", "not-the-password")

    assert resp.status_code == 401, resp.text
    assert resp.json()["code"] == "INVALID_CREDENTIALS"


async def test_login_with_unknown_user_is_401(e2e_client, ldap_directory):
    """目录里没有这个用户 ⇒ ⇒ ⇒ 401（与「口令错」**同码** ⇒ 不泄露用户是否存在）。"""
    resp = await _login(e2e_client, "no-such-user", "whatever")

    assert resp.status_code == 401, resp.text
    assert resp.json()["code"] == "INVALID_CREDENTIALS"


# ---------------------------------------------------------------------------
# ③ 审计落库
# ---------------------------------------------------------------------------


async def test_login_writes_success_and_failure_audit_rows(
    e2e_client, ldap_directory
):
    """成功**与**失败都要留痕（没有失败记录 ⇒ 暴力破解就完全无痕）。"""
    ok = await _login(e2e_client, "alice", "alice_pw")
    assert ok.status_code == 200, ok.text
    bad = await _login(e2e_client, "alice", "not-the-password")
    assert bad.status_code == 401, bad.text

    async with e2e_client._e2e_session_factory() as session:  # type: ignore[attr-defined]
        rows = (
            await session.execute(
                select(AuditLog.action, AuditLog.resource_id).where(
                    AuditLog.resource_type == "AUTH",
                    AuditLog.resource_id == "alice",
                )
            )
        ).all()

    actions = {row[0] for row in rows}
    assert "LOGIN_SUCCESS" in actions, f"缺 LOGIN_SUCCESS 审计行（实际 {actions}）"
    assert "LOGIN_FAILED" in actions, f"缺 LOGIN_FAILED 审计行（实际 {actions}）"
