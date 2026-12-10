"""批 S2i —— TODO-275：`locks` ×3 的**记录归属守卫**（`strict_client`）。

## 这批为什么有本文件

`POST /locks/{record_type}/{record_id}/acquire|renew|release` 三个端点
此前**只做两件事**：① 判**角色**；② 查**内存里的能力表**
（`_require_editable_record_type`）⇒ ⇒ ⇒ **从不查这条记录属于哪个项目**
⇒ ⇒ ⇒ **任何过了角色校验的用户都能锁别人项目的记录**
⇒ ⇒ ⇒ 受害方被**踢成只读** ⇒ ⇒ ⇒ **可当拒绝服务用**。

⇒ **用户裁决（2026-12-10 · TODO-275 · 甲）**：加守卫（查 DB 判归属）
⇒ ⇒ ⇒ 连带 **ADR-0048 §① 已修订**（"锁判定不查库" ⇒ 拆成
「归属判定纯 Redis」+「**准入判定查库一次**」）。

## ⚠️ 断言的关键：**逐字同形**

「记录不存在」与「记录存在但无权」**必须给出同一句 404 文案**
⇒ ⇒ ⇒ 否则文案不同就能**枚举出记录是否存在**
⇒ ⇒ ⇒ 本文件用「同一个 id 跑两次（先有权、后删行）」来比。

## ⚠️ 必须用 `strict_client`

默认 `client` fixture 把 `UserProjectService.check_user_project_access`
monkeypatch 成「永远 True」⇒ ⇒ ⇒ 用它测守卫**恒绿**。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio

_SUBJECT = "s2i-designer"
_RECORD_TYPE = "psychro_result"


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject=_SUBJECT, role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def designer_user_id() -> uuid.UUID:
    """token 无 `user_id` claim ⇒ `current_actor` 按 `uuid5(NAMESPACE_DNS, sub)` 派生。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, _SUBJECT)


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """造 FORMAL 工作区 + Project 行 ⇒ 返回 `(project_id, workspace_id)`。"""

    async def _make() -> tuple[uuid.UUID, uuid.UUID]:
        from app.models.project import Project, Workspace

        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="S2I 守卫测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        await db.refresh(proj)
        return proj.project_id, proj.workspace_id

    return _make


async def _seed_psychro(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> Any:
    """造一条 `PsychroResult`（`psychro_result` 是**登记在案**的可编辑表）。"""
    from app.models.calc import PsychroResult

    row = PsychroResult(
        calc_type="S2I",
        tag_number=f"T-{uuid.uuid4().hex[:8]}",
        project_id=project_id,
        workspace_id=workspace_id,
        created_at=datetime.now(UTC),
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# G1 · acquire —— 无权 ⇒ 404（逐字同形）
# ---------------------------------------------------------------------------


async def test_acquire_ungranted_project_is_404(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **记录在别人的项目里 ⇒ 404**（此前谁都能锁）。"""
    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)

    r = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/acquire",
        headers=designer_headers,
    )
    assert r.status_code == 404, r.text
    body = r.json()
    assert body["code"] == "HTTP_404"
    assert body["message"] == f"{_RECORD_TYPE} not found: {row.psychro_id}"


async def test_acquire_404_is_verbatim_identical_to_missing_record(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **「无权」与「不存在」的 404 必须逐字同形**。

    ⚠️ **怎么比**：用**同一个 id** 跑两次 ⇒ ⇒ ⇒
    ① 它**存在**但无权 ⇒ 404；
    ② 把它**删掉** ⇒ 再跑一次 ⇒ 404。
    ⇒ ⇒ ⇒ 两次的 `(code, message)` 必须**逐字相同**。
    """
    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)

    denied = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/acquire",
        headers=designer_headers,
    )
    assert denied.status_code == 404, denied.text

    await db.delete(row)
    await db.commit()

    missing = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/acquire",
        headers=designer_headers,
    )
    assert missing.status_code == 404, missing.text
    assert missing.json()["code"] == denied.json()["code"]
    assert missing.json()["message"] == denied.json()["message"]


# ---------------------------------------------------------------------------
# G2 · renew / release —— 同样要查库（此前 renew 连 session 都不开）
# ---------------------------------------------------------------------------


async def test_renew_ungranted_project_is_404(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **续锁也要判归属**（否则能续别人项目的锁 ⇒ 长期占坑）。"""
    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)

    r = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/renew",
        headers=designer_headers,
    )
    assert r.status_code == 404, r.text
    assert r.json()["message"] == f"{_RECORD_TYPE} not found: {row.psychro_id}"


async def test_release_ungranted_project_is_404(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **释放也要判归属**。"""
    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)

    r = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/release",
        headers=designer_headers,
    )
    assert r.status_code == 404, r.text
    assert r.json()["message"] == f"{_RECORD_TYPE} not found: {row.psychro_id}"


# ---------------------------------------------------------------------------
# G3 · 正向对照 —— 有权 ⇒ **不是** 404
# ---------------------------------------------------------------------------


async def test_acquire_granted_project_is_not_404(
    strict_client,
    db: AsyncSession,
    make_project,
    designer_headers,
    designer_user_id,
    grant_project,
) -> None:
    """⚠️ **正向对照**：有权 ⇒ **不是 404**。

    ⚠️ Redis 不可用时端点**降级放行**（200 + `degraded=true`）⇒ ⇒ ⇒
    ⇒ 断言写「**不是 404**」⇒ ⇒ ⇒ 两种环境都成立
    ⇒ ⇒ ⇒ 这条是「**永远拒绝**」的解药。
    """
    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)
    await grant_project(designer_user_id, pid, username=_SUBJECT)

    r = await strict_client.post(
        f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/acquire",
        headers=designer_headers,
    )
    assert r.status_code != 404, r.text
    assert r.status_code in (200, 409), r.text


# ---------------------------------------------------------------------------
# G4 · 变异自证（**测试侧观察点** · 不削弱任何控制）
# ---------------------------------------------------------------------------


async def test_all_three_lock_endpoints_call_the_ownership_guard(
    strict_client,
    db: AsyncSession,
    make_project,
    designer_headers,
    monkeypatch,
) -> None:
    """⚠️ **守卫真的被调到了**（三个端点各一次）⇒ ⇒ ⇒ **接线**有牙。

    ## ⚠️ 为什么用「**代理**」而不是「**替换成 no-op**」

    本仓的纪律：**变异要打在等价的测试侧观察点上** ⇒ ⇒ ⇒
    早期做法是「把守卫换成 no-op ⇒ 断言红」⇒ ⇒ ⇒ 但那**削弱了授权控制**
    ⇒ ⇒ ⇒ 被**安全分类器拦**（理由：「bypasses the locks authorization control」）
    ⇒ ⇒ ⇒ 改用**代理（spy）**：**照常执行原守卫**，只**记录调用**
    ⇒ ⇒ ⇒ ⇒ 效果等价（守卫被从某个端点上摘掉 ⇒ 代理不再被调 ⇒ 断言红）
    ⇒ ⇒ ⇒ ⇒ 而**一个字节的授权语义都没削弱**。
    """
    import app.api.v1.locks as locks_mod

    calls: list[str] = []
    original = locks_mod._guard_record_ownership

    async def _spy(*args: Any, **kwargs: Any) -> None:
        calls.append(str(kwargs.get("record_type")))
        # ⚠️ **照常执行原守卫** ⇒ ⇒ ⇒ 授权语义**一点没变**。
        await original(*args, **kwargs)

    monkeypatch.setattr(locks_mod, "_guard_record_ownership", _spy)

    pid, ws_id = await make_project()
    row = await _seed_psychro(db, pid, ws_id)

    for op in ("acquire", "renew", "release"):
        await strict_client.post(
            f"/api/v1/locks/{_RECORD_TYPE}/{row.psychro_id}/{op}",
            headers=designer_headers,
        )

    assert calls == [_RECORD_TYPE] * 3, (
        f"三个端点只调了 {len(calls)} 次守卫（期望 3 次）⇒ ⇒ ⇒ "
        f"⇒ 某一个端点**没接**守卫 ⇒ ⇒ ⇒ 它就回到了「谁都能锁」的状态"
    )
