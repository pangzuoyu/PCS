"""批 A3-3（T3 + T4-b/c）的**行为回归**—— 搬家不许改行为。

## 钉住四件事

1. **构造注入是必填的** —— 忘了注入 ⇒ **启动即炸**（`TypeError`），
   **不是**静默丢审计行（静默 = 审计表静默为空）。
2. **`core` 零向上依赖** —— `install_exception_handlers` 已搬到 api 层；
   `app.core.errors` 只剩 `PcsError` / `ErrorResponse` / `_truncate_deep`。
3. **RBAC 拒绝仍留痕** —— 403 ⇒ 审计行照写（搬家不是重写）。
4. **车道隔离早退仍在** —— pytest 下非车道上下文 ⇒ **不写**审计行
   （fail-closed）。

⚠️ 阈值 / 审计字段 / 车道判据**逐字未改** ⇒ ⇒ ⇒ 行为回归才是唯一要验的东西。
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
from __future__ import annotations

import inspect

import pytest

import app.api.v1._exception_handlers as handlers_mod
import app.core.ai_audit_middleware as mw_mod
import app.core.errors as errors_mod

# ⚠️ `asyncio_mode = "auto"`（pyproject）⇒ async 用例**自动**带 marker
# ⇒ ⇒ ⇒ 这里不设 `pytestmark`（否则**同步**用例会挨一条 PytestWarning）。


# ---------------------------------------------------------------------------
# ① 构造注入必填（忘了注入 ⇒ 启动即炸）
# ---------------------------------------------------------------------------


def test_ai_audit_middleware_requires_injected_dependencies() -> None:
    """⚠️ **缺依赖 ⇒ `TypeError`**（不是默认值、不是静默降级）。

    判据 = `inspect.signature` ⇒ **无默认值** ⇒ 漏注入就炸。
    """
    sig = inspect.signature(mw_mod.AIAuditMiddleware.__init__)
    for name in ("enqueue_audit", "derive_user_id"):
        param = sig.parameters[name]
        assert param.default is inspect.Parameter.empty, (
            f"{name} 有默认值 ⇒ 漏注入会**静默降级**"
            "⇒ ⇒ ⇒ 审计行会静默为空而没人知道"
        )
        assert param.kind is inspect.Parameter.KEYWORD_ONLY


async def test_ai_audit_middleware_raises_when_dependencies_missing() -> None:
    """真构造一次 ⇒ 缺注入 ⇒ **TypeError**（响亮失败）。"""

    async def _noop_app(scope, receive, send):  # pragma: no cover — 不会被调到
        raise AssertionError("不该被调用")

    with pytest.raises(TypeError):
        mw_mod.AIAuditMiddleware(_noop_app)  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# ② core 零向上依赖 · 搬家后的模块形状
# ---------------------------------------------------------------------------


def test_exception_handlers_moved_out_of_core() -> None:
    """`install_exception_handlers` **不在** `core` 了（住在 api 层）。"""
    assert not hasattr(errors_mod, "install_exception_handlers"), (
        "app.core.errors 又把 install_exception_handlers 收回来了"
        "⇒ ⇒ ⇒ core → services/db 的边会重新长出来"
    )
    assert callable(handlers_mod.install_exception_handlers)


def test_core_errors_keeps_only_pure_pieces() -> None:
    """`core/errors.py` 只剩**纯数据/纯函数**（无 I/O、无向上依赖）。"""
    assert hasattr(errors_mod, "PcsError")
    assert hasattr(errors_mod, "ErrorResponse")
    assert hasattr(errors_mod, "_truncate_deep")


def test_ai_audit_middleware_has_no_module_level_services_import() -> None:
    """中间件**模块级**不 import services（注入而不是 import）。"""
    import ast
    from pathlib import Path

    src = Path(mw_mod.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(mw_mod.__file__))
    offenders: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app."):
            top = (node.module or "").split(".")[1]
            if top in {"api", "workers", "services", "schemas", "models", "db"}:
                offenders.append(f"{node.module} (L{node.lineno})")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("app."):
                    top = alias.name.split(".")[1]
                    if top in {"api", "workers", "services", "schemas", "models", "db"}:
                        offenders.append(f"{alias.name} (L{node.lineno})")
    assert not offenders, f"core/ai_audit_middleware.py 向上 import：{offenders}"


# ---------------------------------------------------------------------------
# ③ RBAC 拒绝仍留痕 + ④ 车道隔离早退
# ---------------------------------------------------------------------------


async def test_rbac_denial_still_writes_audit_row(client, monkeypatch) -> None:
    """403 ⇒ **审计行照写**（搬家不是重写）。"""
    import app.api.v1._rbac_audit as rbac_audit_mod
    from app.core.security import create_access_token

    calls: list[dict] = []

    async def _fake_write(user_id, detail):
        calls.append({"user_id": user_id, "detail": detail})

    monkeypatch.setattr(rbac_audit_mod, "write_rbac_audit_row", _fake_write)

    token = create_access_token(subject="a33-user", role="DESIGNER")
    r = await client.get(
        "/api/v1/audit-logs", headers={"Authorization": f"Bearer {token}"}
    )

    assert r.status_code == 403
    assert len(calls) == 1, calls
    assert calls[0]["detail"]["path"] == "/api/v1/audit-logs"
    assert calls[0]["detail"]["status"] == 403


async def test_lane_isolation_early_return_still_blocks_writes(monkeypatch) -> None:
    """pytest 下**非车道上下文** ⇒ **不写**审计行（fail-closed）。

    ⚠️ 判据被 monkeypatch 成「不是车道」⇒ ⇒ ⇒ 走早退分支
    ⇒ ⇒ ⇒ 断言**底层写入没被触发**（不是断言「函数没被调用」）。
    """
    import app.api.v1._rbac_audit as rbac_audit_mod

    written: list[dict] = []

    class _SpyAuditService:
        def __init__(self, session):
            self._session = session

        async def write(self, **fields):
            written.append(fields)

    async def _not_a_lane() -> bool:
        return False

    monkeypatch.setattr(rbac_audit_mod, "audit_target_is_lane", _not_a_lane)
    monkeypatch.setattr(
        "app.services.audit_service.AuditService", _SpyAuditService, raising=True
    )

    await rbac_audit_mod.write_rbac_audit_row(None, {"path": "/x"})

    assert written == [], "非车道上下文下竟然写了审计行"
