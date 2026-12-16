"""编辑锁 API 测试 —— P9A-4 D1（ADR-0048 §①⑤ · SPEC §6.21）。

端点：

- ``POST /api/v1/locks/{record_type}/{record_id}/acquire``
- ``POST /api/v1/locks/{record_type}/{record_id}/renew``
- ``POST /api/v1/locks/{record_type}/{record_id}/release``

## 本文件只验「接线 + 契约」，不重复验锁语义

锁语义（TTL / 续期 / 归属）在 `tests/services/test_edit_lock.py` 里测了一遍
（真 Redis）。这里测的是：端点存在、状态码对、**409 带持锁人信息**、
降级横幅、审计留痕。
"""
from __future__ import annotations

import pytest
import pytest_asyncio
import redis.asyncio as aioredis
from sqlalchemy import select

from app.models.system import AuditLog
from app.services.edit_lock import (
    DEGRADED_MESSAGE,
    NO_CONFLICT_DETECTION_MESSAGE,
    EditLockService,
    get_edit_lock,
    set_edit_lock,
)
from tests.lock_seed import seed_lock_record

REDIS_URL = "redis://localhost:6379/9"
DEAD_REDIS_URL = "redis://127.0.0.1:6399/0"  # 无人监听


async def _redis_up() -> bool:
    r = aioredis.Redis.from_url(REDIS_URL, socket_connect_timeout=1)
    try:
        await r.ping()
    except Exception:  # noqa: BLE001
        return False
    finally:
        await r.aclose()
    return True


@pytest_asyncio.fixture
async def lock_service():
    """把进程级单例指向测试用的 Redis（DB 9），测完还原。"""
    if not await _redis_up():
        pytest.skip("真 Redis 未运行（docker compose up redis）")
    svc = EditLockService(REDIS_URL)
    set_edit_lock(svc)
    try:
        yield svc
    finally:
        set_edit_lock(None)
        await svc.aclose()


@pytest_asyncio.fixture
async def dead_lock_service():
    """Redis 不可用 ⇒ 降级放行（§⑤）。"""
    svc = EditLockService(DEAD_REDIS_URL)
    set_edit_lock(svc)
    try:
        yield svc
    finally:
        set_edit_lock(None)
        await svc.aclose()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _seed_and_grant(
    db_session,
    grant_actor_project,
    record_type: str = "CostEstResult",
    *actors: str,
) -> str:
    """种一条锁记录 ⇒ 并把请求方授权到**该记录所属的项目**。

    ⚠️ 锁端点的准入守卫查的是**记录自己的 `project_id`**
    ⇒ ⇒ ⇒ 而 `seed_lock_record` 只回记录 id ⇒ ⇒ ⇒ 这里回查该行的
    `project_id` 再授权 ⇒ ⇒ ⇒ 否则端点一律 404（「记录不存在」同形）。

    ⚠️ **2026-12-16 · 裁决实施批 E · `TODO-141`** —— 本文件迁到
    `strict_client` 后**漏补授权** ⇒ ⇒ ⇒ 这 8 个用例一直靠「Redis 没起 ⇒
    `pytest.skip`」**藏着** ⇒ ⇒ ⇒ Redis 一起来就集体 404 ⇒ ⇒ ⇒
    「绿灯是跳过换来的」这个洞第二次出现（见 `bug-2391`）。
    ⇒ ⇒ ⇒ **模型按 `record_type` 取**（不是写死 `CostEstResult`）
    ⇒ ⇒ ⇒ 否则 `PsychroResult` 的行取不到。
    """
    import uuid as _uuid

    from app.services.calc_lineage import RECORD_TYPE_REGISTRY

    rid = await seed_lock_record(db_session, record_type)
    model = RECORD_TYPE_REGISTRY[record_type]
    row = await db_session.get(model, _uuid.UUID(rid))
    assert row is not None
    for actor in actors or ("test-user",):
        await grant_actor_project(actor, row.project_id)
    return rid


# ---------------------------------------------------------------------------
# acquire
# ---------------------------------------------------------------------------


async def test_acquire_grants_the_lock(
    grant_actor_project, strict_client, sample_user_token, lock_service, db_session
):
    rid = await _seed_and_grant(db_session, grant_actor_project)
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["success"] is True
    assert data["degraded"] is False
    assert data["record_type"] == "CostEstResult"
    assert data["record_id"] == rid
    assert data["holder"]["user_id"]


async def test_acquire_by_another_user_returns_409_with_holder_info(
    grant_actor_project, strict_client, sample_user_token, sample_pc_token,
    lock_service, db_session
):
    """他人持锁 ⇒ **409 + 持锁人信息**（不是裸 409）。"""
    rid = await _seed_and_grant(
        db_session, grant_actor_project, "PsychroResult", "test-user", "test-pc"
    )
    r1 = await strict_client.post(
        f"/api/v1/locks/PsychroResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    assert r1.status_code == 200

    r2 = await strict_client.post(
        f"/api/v1/locks/PsychroResult/{rid}/acquire",
        headers=_auth(sample_pc_token),
    )
    assert r2.status_code == 409, f"got {r2.status_code}: {r2.text}"
    data = r2.json()
    assert data["success"] is False
    assert data["holder"]["user_id"] == r1.json()["holder"]["user_id"]
    assert data["holder"]["acquired_at"]


async def test_holder_info_carries_the_username(
    grant_actor_project, strict_client, sample_user_token, lock_service, db_session
):
    """持锁人信息带**显示名** ⇒ 前端不必再查一次用户（锁判定不查库）。"""
    rid = await _seed_and_grant(db_session, grant_actor_project)
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200
    assert r.json()["holder"]["username"] == "test-user"


async def test_acquire_requires_authentication(strict_client, lock_service, db_session):
    rid = await seed_lock_record(db_session, "CostEstResult")
    r = await strict_client.post(f"/api/v1/locks/CostEstResult/{rid}/acquire")
    assert r.status_code in (401, 403), f"got {r.status_code}"


async def test_acquire_writes_an_audit_row(
    grant_actor_project, strict_client, sample_user_token, lock_service, db_session
):
    """ADR-0048 §①：锁的 acquire 写 audit_logs（DB 保留审计留痕）。"""
    rid = await _seed_and_grant(db_session, grant_actor_project)
    await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    rows = (
        await db_session.execute(
            select(AuditLog).where(AuditLog.action == "EDIT_LOCK_ACQUIRED")
        )
    ).scalars().all()
    assert rows, "acquire 未写审计"
    assert rows[-1].resource_type == "CostEstResult"
    assert rows[-1].resource_id == rid


# ---------------------------------------------------------------------------
# renew / release
# ---------------------------------------------------------------------------


async def test_renew_by_the_holder_succeeds(
    grant_actor_project, strict_client, sample_user_token, lock_service, db_session
):
    rid = await _seed_and_grant(db_session, grant_actor_project)
    await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/renew",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    assert r.json()["success"] is True


async def test_renew_by_another_user_returns_409(
    grant_actor_project, strict_client, sample_user_token, sample_pc_token,
    lock_service, db_session
):
    """他人的心跳不得延长我的锁 ⇒ 409。"""
    rid = await _seed_and_grant(
        db_session, grant_actor_project, "CostEstResult", "test-user", "test-pc"
    )
    await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/renew",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 409, f"got {r.status_code}: {r.text}"


async def test_release_by_another_user_returns_409(
    grant_actor_project, strict_client, sample_user_token, sample_pc_token,
    lock_service, db_session
):
    """非持有者 release ⇒ 409（且**不得**动别人的锁）。"""
    rid = await _seed_and_grant(
        db_session, grant_actor_project, "CostEstResult", "test-user", "test-pc"
    )
    await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/release",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 409, f"got {r.status_code}: {r.text}"

    # 我的锁还在
    r2 = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/renew",
        headers=_auth(sample_user_token),
    )
    assert r2.status_code == 200 and r2.json()["success"] is True


async def test_release_by_the_holder_succeeds(
    grant_actor_project, strict_client, sample_user_token, lock_service, db_session
):
    rid = await _seed_and_grant(db_session, grant_actor_project)
    await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/release",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    assert r.json()["success"] is True


# ---------------------------------------------------------------------------
# 降级（§⑤）
# ---------------------------------------------------------------------------


async def test_redis_down_degrades_with_a_banner_not_503(
    grant_actor_project, strict_client, sample_user_token, dead_lock_service, db_session
):
    """Redis 不可用 ⇒ **降级放行**（200 + degraded + 横幅），**不是 503**。"""
    rid = await _seed_and_grant(db_session, grant_actor_project)
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["degraded"] is True
    assert data["success"] is True
    assert DEGRADED_MESSAGE in data["message"]
    # 🔻 D2 后 cost_est 已接上 DB 兜底 ⇒ 不再警告「无冲突检测」（否则是假话）
    assert NO_CONFLICT_DETECTION_MESSAGE not in data["message"]


async def test_degraded_acquire_still_works_when_the_audit_fails(
    grant_actor_project, strict_client, sample_user_token, dead_lock_service, monkeypatch, db_session
):
    """审计写失败**不得**让锁请求失败（锁已经拿到了）。"""
    from app.services.audit_service import AuditService

    async def _boom(*_args, **_kwargs):
        raise RuntimeError("DB 挂了")

    monkeypatch.setattr(AuditService, "write", _boom)
    rid = await _seed_and_grant(db_session, grant_actor_project)
    r = await strict_client.post(
        f"/api/v1/locks/CostEstResult/{rid}/acquire",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    assert r.json()["success"] is True


async def test_lock_service_singleton_is_shared(strict_client):
    """进程级单例（Redis 连接是进程级资源）。"""
    assert get_edit_lock() is get_edit_lock()
