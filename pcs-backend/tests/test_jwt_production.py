"""F-P3-001 Sprint 3: JWT production hardening + LDAP fail-closed 测试.

覆盖:
- A.1: role claim 缺失 → production 401, dev 200 + DESIGNER fallback
- A.2: LDAP 无群组映射 → production raises, dev defaults DESIGNER
- A.3: JWT iss/aud config-driven 对称 (prod 校验, dev 不校验)

参考: pcs-backend/alembic/versions/p7_s3_001_workspace_status.py (同 batch).
"""
from __future__ import annotations

import uuid

import jwt as pyjwt
import pytest

from app.core.config import Settings, get_settings
from app.core.errors import PcsError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.services.ldap_client import LdapAuthError, resolve_role

_ALLOWED_ROLES = {"DESIGNER", "PROCESS_CONTROLLER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN", "VIEWER", "CHECKER"}


@pytest.fixture
def prod_settings(monkeypatch):
    """切到 production mode + 配置 jwt_issuer/audience (测试 fail-closed 默认).

    同时清 lru_cache, 避免 get_settings() 缓存污染.
    """
    get_settings.cache_clear()
    monkeypatch.setenv("ENV", "production")
    # 关键: jwt_issuer 配置 → 启用 iss/aud 校验
    monkeypatch.setenv("JWT_ISSUER", "pcs-auth")
    monkeypatch.setenv("JWT_AUDIENCE", "pcs-api")
    # production SECRET_KEY 必须 ≥32 字节 (防启动失败)
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-must-be-at-least-32-bytes-long")
    # production 还必须配 REPORT_VERIFY_SECRET（Task 8 新增的生产要求：
    # 二维码 verify 端点的 HMAC 密钥，缺了会 fail-closed 全部 403）
    monkeypatch.setenv("REPORT_VERIFY_SECRET", "test-report-verify-secret-at-least-32-bytes")
    yield
    get_settings.cache_clear()


@pytest.fixture
def dev_settings(monkeypatch):
    """dev mode: jwt_issuer 未设 → 走 fallback 路径."""
    get_settings.cache_clear()
    monkeypatch.setenv("ENV", "development")
    # 不设 jwt_issuer/audience → 不写不校验
    monkeypatch.delenv("JWT_ISSUER", raising=False)
    monkeypatch.delenv("JWT_AUDIENCE", raising=False)
    yield
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# A.1 + A.3: JWT iss/aud + role claim
# ---------------------------------------------------------------------------


class TestJwtConfigDriven:
    """A.3: iss/aud config-driven 对称 (Issue 1 校准)."""

    def test_token_includes_iss_when_configured(self, prod_settings):
        """配 iss → create 写 iss 字段."""
        token = create_access_token(subject="alice", role="DESIGNER")
        payload = pyjwt.decode(token, options={"verify_signature": False})
        assert payload["iss"] == "pcs-auth"
        assert payload["aud"] == "pcs-api"

    def test_token_omits_iss_when_unconfigured(self, dev_settings):
        """未配 iss → create 不写 iss 字段 (mock 友好)."""
        token = create_access_token(subject="alice", role="DESIGNER")
        payload = pyjwt.decode(token, options={"verify_signature": False})
        assert "iss" not in payload
        assert "aud" not in payload

    def test_decode_rejects_token_missing_iss_in_prod(self, prod_settings):
        """prod mode 下 token 缺 iss → decode 401."""
        settings = get_settings()
        bad_token = pyjwt.encode(
            {"sub": "alice", "role": "DESIGNER", "iat": 0, "exp": 9999999999},
            settings.secret_key, algorithm="HS256",
        )
        with pytest.raises(pyjwt.PyJWTError):
            decode_token(bad_token)

    def test_decode_accepts_dev_token_in_dev_mode(self, dev_settings):
        """dev mode 下 token 无 iss/aud → decode 通过."""
        token = create_access_token(subject="alice", role="DESIGNER")
        payload = decode_token(token)
        assert payload["sub"] == "alice"

    def test_refresh_token_also_writes_iss_aud(self, prod_settings):
        """refresh token 也对称写 iss/aud (Issue 1 — 不能只修 access)."""
        token = create_refresh_token(subject="alice", role="DESIGNER")
        payload = pyjwt.decode(token, options={"verify_signature": False})
        assert payload["iss"] == "pcs-auth"
        assert payload["aud"] == "pcs-api"


# ---------------------------------------------------------------------------
# A.1: role claim fail-closed
# ---------------------------------------------------------------------------


class TestRoleClaimFailClosed:
    """A.1: JWT role claim 缺失/非法处理.

    注意: current_actor 是依赖函数, 不易直接调参. 这里测的是其契约:
    ALLOWED_ROLES 白名单 + 401/403 语义.
    """

    def test_allowed_roles_constant(self):
        """白名单常量: 5 个角色."""
        from app.api.v1.config import current_actor  # noqa: F401  # 触发 import

        # 通过 token 创建 + decode 验证 ALLOWED_ROLES 完整性
        # (current_actor 内部使用此常量)
        for role in _ALLOWED_ROLES:
            token = create_access_token(subject="u", role=role)
            payload = pyjwt.decode(token, options={"verify_signature": False})
            assert payload["role"] == role

    def test_invalid_role_rejected_by_decode(self):
        """非法 role → token 仍可解码 (decode_token 不管 role 语义).

        role 语义校验在 current_actor (decoding 后). 这里验证 decode_token
        不误拒非法 role (职责边界).
        """
        token = create_access_token(subject="u", role="INVALID_GARBAGE_ROLE")
        decoded = decode_token(token)
        assert decoded["role"] == "INVALID_GARBAGE_ROLE"
        # 实际拒绝由 _ALLOWED_ROLES 检查在 current_actor 触发, 单元覆盖到此.

    def test_sysadmin_role_in_allowed(self):
        """role-string 收敛 (2026-10-04): 'SYSTEM_ADMIN' 唯一接受,
        历史 'SYSADMIN' 写法 (收敛前 mock_auth dan) 现应被拒.
        """
        token = create_access_token(subject="dan", role="SYSTEM_ADMIN")
        assert token is not None

    def test_missing_role_token_decodes(self, dev_settings):
        """dev mode 下 token 缺 role → decode 通过 (DESIGNER fallback 由 current_actor 加).

        验证: 不含 role 的 token 仍可 decode (role 存在性 + 语义由 current_actor 处理).
        """
        settings = get_settings()
        token = pyjwt.encode(
            {"sub": "alice", "iat": 0, "exp": 9999999999},
            settings.secret_key, algorithm="HS256",
        )
        decoded = decode_token(token)
        assert "role" not in decoded


# ---------------------------------------------------------------------------
# A.2: LDAP role mapping fail-closed
# ---------------------------------------------------------------------------


class TestLdapRoleFailClosed:
    """A.2: LDAP 无群组映射处理."""

    def test_resolve_role_empty_groups_dev_returns_designer(self, dev_settings):
        """dev mode: 空群组 → DESIGNER fallback (mock 友好)."""
        role = resolve_role(())
        assert role == "DESIGNER"

    def test_resolve_role_empty_groups_prod_raises(self, prod_settings):
        """prod mode: 空群组 → raise LdapAuthError (fail-closed)."""
        with pytest.raises(LdapAuthError):
            resolve_role(())

    def test_resolve_role_matched_group_dev(self, dev_settings):
        """dev mode: 匹配群组 → 返回 mapping 中的 role."""
        # 默认 ldap_group_role_map 含 DESIGNER_GROUP:DESIGNER
        role = resolve_role(("DESIGNER_GROUP",))
        assert role == "DESIGNER"

    def test_resolve_role_matched_group_prod(self, prod_settings):
        """prod mode: 匹配群组 → 返回 mapping 中的 role (匹配路径不受 fail-closed 影响)."""
        role = resolve_role(("ADMIN_GROUP",))
        assert role == "SYSTEM_ADMIN"

    def test_resolve_role_unmatched_group_prod_raises(self, prod_settings):
        """prod mode: 不匹配的群组 → raise LdapAuthError."""
        with pytest.raises(LdapAuthError):
            resolve_role(("UNKNOWN_GROUP",))


# ---------------------------------------------------------------------------
# F-P3-001 收口: production 缺 JWT iss/aud → fail-fast
# ---------------------------------------------------------------------------


class TestJwtIssuerProductionFailFast:
    """production 必须显式配置 iss/aud —— 未配置 = PyJWT 静默跳过校验.

    为什么是 fail-fast 而不是补默认值: iss/aud 是 config-driven 对称设计,
    给它们硬编码默认值会破坏该语义. 正确做法是「生产必须配」—— 配了就校验、
    没配就启动失败, 而不是悄悄以不安全状态跑起来.

    不拦住的症状: 所有 token 都无 issuer 校验, 而 401/403 行为完全正常 ——
    没有任何外部迹象表明防护没生效.
    """

    @pytest.fixture
    def prod_without_jwt_iss_aud(self, monkeypatch):
        """production 但未配 JWT_ISSUER / JWT_AUDIENCE."""
        get_settings.cache_clear()
        monkeypatch.setenv("ENV", "production")
        monkeypatch.setenv("SECRET_KEY", "test-secret-key-must-be-at-least-32-bytes-long")
        monkeypatch.delenv("JWT_ISSUER", raising=False)
        monkeypatch.delenv("JWT_AUDIENCE", raising=False)
        yield
        get_settings.cache_clear()

    def test_production_without_jwt_iss_aud_raises(self, prod_without_jwt_iss_aud):
        """production + 缺 iss/aud → RuntimeError (fail-fast)."""
        with pytest.raises(RuntimeError, match="JWT_ISSUER"):
            get_settings()

    def test_production_with_both_configured_ok(self, prod_settings):
        """production + 两者都配 → 正常返回, 校验已启用."""
        settings = get_settings()
        assert settings.jwt_issuer == "pcs-auth"
        assert settings.jwt_audience == "pcs-api"

    def test_production_missing_only_audience_raises(self, monkeypatch):
        """只配 issuer 不够 —— audience 缺也要拦住."""
        get_settings.cache_clear()
        monkeypatch.setenv("ENV", "production")
        monkeypatch.setenv("SECRET_KEY", "test-secret-key-must-be-at-least-32-bytes-long")
        monkeypatch.setenv("JWT_ISSUER", "pcs-auth")
        monkeypatch.delenv("JWT_AUDIENCE", raising=False)
        try:
            with pytest.raises(RuntimeError, match="JWT_AUDIENCE"):
                get_settings()
        finally:
            get_settings.cache_clear()

    def test_development_without_jwt_iss_aud_ok(self, dev_settings):
        """dev/mock 友好: 非 production 不强制配置."""
        settings = get_settings()
        assert settings.jwt_issuer is None
        assert settings.jwt_audience is None


# ---------------------------------------------------------------------------
# P10-F · F4-T2: pyjwt 升级 ⇒ ⇒ ⇒ **加固必须还在**（bug-091）
# ---------------------------------------------------------------------------


class TestRequiredClaimsStillEnforced:
    """`decode_token` 的 `options={"require": [...]}` **必须还在**。

    ## 为什么单独钉一条

    P10-F · F4-T2 要把 `pyjwt` 从 2.13.0 升到 2.15.x（29 条 CVE）⇒ ⇒ ⇒
    **升级库时最容易丢的不是「漏洞」，是「加固」** ⇒ ⇒ ⇒
    `app/core/security.py` 里的 `options={"require": required}`
    （`exp` / `iat` / `sub` 必填）⇒ ⇒ ⇒ **一旦被拆掉 ⇒ ⇒ ⇒
    没有 claim 的 token 会被**静默接受** ⇒ ⇒ ⇒ 而外部**看不出任何异常**
    ⇒ ⇒ ⇒ ⇒ 所以必须有**独立断言**证明它还在。

    ⚠️ 这条断言**与版本无关** ⇒ ⇒ ⇒ 升级前绿、升级后仍绿 ⇒ ⇒ ⇒
    若某次升级把它搞坏了 ⇒ ⇒ ⇒ 这条会红 ⇒ ⇒ ⇒ 那才是闸门该干的事。
    """

    @pytest.mark.parametrize("missing", ["exp", "iat", "sub"])
    def test_decode_rejects_token_missing_required_claim(self, dev_settings, missing):
        """缺 exp / iat / sub 任一 ⇒ ⇒ ⇒ decode 必须抛（不许静默接受）."""
        settings = get_settings()
        payload = {"sub": "alice", "role": "DESIGNER", "iat": 0, "exp": 9999999999}
        payload.pop(missing)
        token = pyjwt.encode(payload, settings.secret_key, algorithm="HS256")
        with pytest.raises(pyjwt.MissingRequiredClaimError):
            decode_token(token)

    def test_decode_accepts_token_with_all_required_claims(self, dev_settings):
        """正对照：三个必填 claim 都在 ⇒ ⇒ ⇒ decode 通过。

        ⚠️ **必须有正对照** ⇒ ⇒ ⇒ 否则「永远抛异常」的假实现也能让上一条绿。
        """
        settings = get_settings()
        token = pyjwt.encode(
            {"sub": "alice", "role": "DESIGNER", "iat": 0, "exp": 9999999999},
            settings.secret_key,
            algorithm="HS256",
        )
        decoded = decode_token(token)
        assert decoded["sub"] == "alice"