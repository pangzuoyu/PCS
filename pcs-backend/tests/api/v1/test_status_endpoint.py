"""`GET /status` 的守卫（P10-C · T1b · SPEC §7.22）。

## 本文件断什么

1. ⚠️ **要登录** —— 本端点吐的是**运维内部信息**（队列深度 / worker 心跳 /
   LDAP 主机 / DB 与 Redis 延迟）⇒ ⇒ ⇒ 匿名可读 = 给外人一张内部拓扑图
2. **恒 200** ⇒ ⇒ 组件挂了**页面也要打得开**（状态页的职责是**报告**，不是拒绝）
3. **五个组件**都在 ⇒ ⇒ database / redis / queue / ldap + 总体 status
4. ⚠️ **不含敏感值** ⇒ ⇒ 不出现 bind 密码 / DB 口令 / Redis URL
5. ⚠️ **不复用 `/health`** ⇒ ⇒ `/health` 是 liveness probe ⇒ ⇒ ⇒ 叠阻塞依赖
   ⇒ ⇒ ⇒ Redis 抖动 ⇒ ⇒ ⇒ 探针超时 ⇒ ⇒ ⇒ **服务重启循环**（ADR-0049 §⑥）
6. 队列深度用 **ZCARD**（ARQ 的队列是 zset ⇒ ⇒ ⇒ `LLEN` 恒 0 ⇒ ⇒ 会误报空）
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
from __future__ import annotations

import asyncio
import uuid

from app.api.v1 import status as status_module
from app.api.v1.status import StatusResponse
from app.core.security import create_access_token


def _auth_headers() -> dict[str, str]:
    """Bearer token（**无行 ⇒ 放行** ⇒ ⇒ 不必建 `users` 行）。"""
    token = create_access_token(
        subject="test-status",
        role="DESIGNER",
        extra={"user_id": str(uuid.uuid4())},
    )
    return {"Authorization": f"Bearer {token}"}


async def test_status_requires_authentication(client) -> None:
    """⚠️ **没登录 ⇒ ⇒ 401** ⇒ ⇒ ⇒ 运维内部信息不外泄。

    ⇒ ⇒ ⇒ 恒 200 说的是「**组件**挂了仍 200」⇒ ⇒ ⇒ 不是「匿名也 200」。
    """
    resp = await client.get("/api/v1/status")
    assert resp.status_code == 401, resp.text


async def test_status_is_always_200(client) -> None:
    """⚠️ **恒 200** ⇒ ⇒ 页面永远打得开 ⇒ ⇒ ⇒ 红了的是组件字段，不是 HTTP 码。"""
    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] in ("ok", "degraded", "down", "unknown")


async def test_status_contains_all_components(client) -> None:
    """⚠️ 五个组件都要在 ⇒ ⇒ 前端能逐项渲染。"""
    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    for key in ("database", "redis", "queue", "ldap"):
        assert key in body, f"缺组件 {key}"
        assert body[key]["status"] in ("ok", "degraded", "down", "unknown")
    assert "checked_at" in body


async def test_status_does_not_leak_secrets(client) -> None:
    """⚠️ **不含敏感值** ⇒ ⇒ 状态页是「给人看的」⇒ ⇒ ⇒ 不能带凭据。

    ⇒ ⇒ ⇒ LDAP 的 bind 密码 / DB 口令 / Redis URL **都不许**出现。
    """
    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    body = resp.text
    for secret_marker in ("bind_password", "postgres://", "redis://", "password"):
        assert secret_marker not in body, f"响应里出现了敏感片段：{secret_marker}"


async def test_status_queue_component_has_the_expected_shape(client) -> None:
    """⚠️ 队列组件的字段集要**固定** ⇒ ⇒ 前端按字段渲染 ⇒ ⇒ 不能变。"""
    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    queue = resp.json()["queue"]
    assert set(queue) == {"status", "depth", "worker_last_heartbeat", "worker_alive"}


def test_status_response_schema_is_stable() -> None:
    """⚠️ **响应结构钉死** ⇒ ⇒ 前端类型生成不会因为一次改动而漂。"""
    assert set(StatusResponse.model_fields) == {
        "status",
        "checked_at",
        "database",
        "redis",
        "queue",
        "ldap",
    }


def test_ldap_url_credentials_are_redacted() -> None:
    """⚠️ **URL 里的凭据要抹掉** ⇒ ⇒ 状态页**人人可看** ⇒ ⇒ ⇒ 凭据不能原样回显。

    ⇒ ⇒ ⇒ `ldaps://cn=admin:secret@host` 这种写法并不罕见 ⇒ ⇒ ⇒ 回显即泄漏。
    """
    from app.api.v1.status import _redact_url

    assert _redact_url("ldaps://cn=admin:secret@ldap.internal:636") == (
        "ldaps://***@ldap.internal:636"
    )
    assert _redact_url("ldap://localhost:389") == "ldap://localhost:389"


async def test_health_endpoint_does_not_grow_the_status_dependencies(client) -> None:
    """⚠️ **`/health` 不能被状态页「污染」** ⇒ ⇒ 它仍是 liveness probe。

    ⇒ ⇒ ⇒ `/health` 的响应**不含**队列深度 / worker 心跳 / LDAP
    ⇒ ⇒ ⇒ ⇒ 即便有人把 status 的探测塞进 health ⇒ ⇒ ⇒ 这里也会红。
    """
    # ⚠️ 真实路径是 `/api/v1/health`（health router 无 prefix ⇒ ⇒ 挂在
    # ⇒ ⇒ `api_router`（prefix `/api/v1`）下）
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert set(body) == {"status", "database", "realtime", "realtime_reason"}


# ---------------------------------------------------------------------------
# ⑦ **失败分支**（评审 #19 · P10-C）—— 「恒 200」的另一半
#
# ⚠️ 上面那些用例只钉了**成功路径**的形状 ⇒ ⇒ ⇒ 「组件挂了仍 200」
# 这条承诺**没人验** ⇒ ⇒ ⇒ 恰恰是**最该验**的那条（它只在故障时成立）。
# ---------------------------------------------------------------------------


async def test_status_stays_200_when_the_database_is_down(client) -> None:
    """⚠️ **DB 挂 ⇒ ⇒ 状态页仍 200** ⇒ ⇒ ⇒ `database.status == "down"`。

    ⇒ ⇒ 这是评审 #2 的核心断言：**最可能挂的组件（DB）恰恰不能让
    状态页整个打不开**（人看到的应是「数据库：不可用」，不是「读取失败」）。
    """
    async def _boom() -> bool:
        raise RuntimeError("连接被拒")

    import app.db.session as session_module

    original = session_module.check_database_async
    session_module.check_database_async = _boom  # type: ignore[assignment]
    try:
        resp = await client.get("/api/v1/status", headers=_auth_headers())
    finally:
        session_module.check_database_async = original  # type: ignore[assignment]

    assert resp.status_code == 200, resp.text
    assert resp.json()["database"]["status"] == "down"


async def test_status_does_not_query_the_database_for_authentication(
    client, monkeypatch
) -> None:
    """⚠️ **鉴权不查库**（评审 #2）⇒ ⇒ ⇒ DB 挂时端点仍 200。

    ⇒ ⇒ ⇒ 若鉴权链里还留着 `is_account_disabled` 的查询 ⇒ ⇒ ⇒
    DB 一挂 ⇒ ⇒ ⇒ 依赖解析抛异常 ⇒ ⇒ ⇒ 500 ⇒ ⇒ ⇒ 状态页打不开。
    """
    from app.api.v1 import auth as auth_module

    async def _never_called(*_args, **_kwargs) -> bool:
        raise AssertionError("鉴权不该查 users 表")

    monkeypatch.setattr(auth_module, "is_account_disabled", _never_called)

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text


async def test_status_reports_a_hanging_database_as_down(client, monkeypatch) -> None:
    """⚠️ **DB 黑洞 ⇒ ⇒ 超时 ⇒ ⇒ 报 down**（评审 #17）。

    ⇒ ⇒ ⇒ libpq 的 `connect_timeout` 默认**无限等** ⇒ ⇒ ⇒
    不兜超时 ⇒ ⇒ ⇒ 状态页**挂死**（恰在最需要它的时候）。
    """
    async def _hang() -> bool:
        await asyncio.sleep(30)
        return True

    import app.db.session as session_module

    monkeypatch.setattr(session_module, "check_database_async", _hang)
    monkeypatch.setattr(status_module, "_DB_PROBE_TIMEOUT", 0.05)

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    database = resp.json()["database"]
    assert database["status"] == "down"
    assert "超时" in database["detail"]


class _FakeRedis:
    """最小 Redis 替身（只实现 status 页用到的那两个读 + 关闭）。"""

    def __init__(self, depth: int = 0, heartbeat: str | None = None) -> None:
        self._depth = depth
        self._heartbeat = heartbeat

    async def zcard(self, _name: str) -> int:
        return self._depth

    async def get(self, _key: str) -> str | None:
        return self._heartbeat

    async def aclose(self) -> None:
        return None


def _patch_redis(monkeypatch, fake: _FakeRedis) -> None:
    import redis.asyncio as aioredis

    monkeypatch.setattr(
        aioredis.Redis, "from_url", staticmethod(lambda *_a, **_k: fake)
    )


async def test_status_marks_the_queue_down_when_the_worker_heartbeat_is_stale(
    client, monkeypatch
) -> None:
    """⚠️ **心跳过期 ⇒ ⇒ 判 worker 不存活**（评审 #15）。

    ⇒ ⇒ ⇒ 光看「键在不在」⇒ ⇒ ⇒ SIGKILL 的 worker 在 TTL 内**一直是绿的**
    ⇒ ⇒ ⇒ 必须**再判心跳时刻的新鲜度**。
    """
    from datetime import datetime, timedelta

    stale = datetime.now() - timedelta(hours=1)
    _patch_redis(
        monkeypatch,
        _FakeRedis(depth=3, heartbeat=stale.strftime("%b-%d %H:%M:%S")),
    )

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    queue = resp.json()["queue"]
    assert queue["worker_alive"] is False
    assert queue["status"] == "down"
    assert queue["depth"] == 3


async def test_status_marks_the_queue_ok_for_a_fresh_heartbeat(
    client, monkeypatch
) -> None:
    """⚠️ **心跳新鲜 ⇒ ⇒ worker 存活** ⇒ ⇒ ⇒ 队列组件 ok。"""
    from datetime import datetime

    fresh = datetime.now()
    _patch_redis(
        monkeypatch,
        _FakeRedis(depth=0, heartbeat=fresh.strftime("%b-%d %H:%M:%S") + " j_complete=3"),
    )

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    queue = resp.json()["queue"]
    assert queue["worker_alive"] is True
    assert queue["status"] == "ok"
    # ⇒ ⇒ 「最近心跳」只给**时刻**（不是 ARQ 的整段 payload）
    assert "j_complete=" not in (queue["worker_last_heartbeat"] or "")


async def test_status_treats_an_unparseable_heartbeat_as_unknown(
    client, monkeypatch
) -> None:
    """⚠️ **键在但时间戳解不出来 ⇒ ⇒ `worker_alive=None`**（**不是** True）。

    ⇒ ⇒ ⇒ 「看着正常的读数比没有读数更糟」⇒ ⇒ ⇒ 判不出来就说判不出来。
    """
    _patch_redis(monkeypatch, _FakeRedis(depth=0, heartbeat="not-a-timestamp"))

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    queue = resp.json()["queue"]
    assert queue["worker_alive"] is None
    assert queue["status"] == "degraded"


async def test_status_reports_ldap_as_unknown_when_it_is_not_probed(
    client, monkeypatch
) -> None:
    """⚠️ **「已配置」≠「可达」**（评审 #16）⇒ ⇒ ⇒ LDAP 报 **unknown**。

    ⇒ ⇒ ⇒ 以前报 `ok` ⇒ ⇒ ⇒ 目录整个不可达时页面照样**绿** ⇒ ⇒ ⇒ 假绿。
    """
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "ldap_url", "ldap://ldap.internal:389", raising=False)

    resp = await client.get("/api/v1/status", headers=_auth_headers())
    assert resp.status_code == 200, resp.text
    ldap = resp.json()["ldap"]
    assert ldap["status"] == "unknown"
    assert "未探测" in ldap["detail"]
