"""物流写入载荷的**具名模型**（TODO-110 · 清理计划 §1.4）。

## 缺陷是什么

契约里两处写入载荷是**裸 object**（`additionalProperties: true`，**无结构**）：

1. `CreateStreamRequest.payload`（`POST /projects/{id}/streams` 与
   `POST /projects/{id}/streams/validate` 共用）；
2. `POST /streams/{stream_id}/state-points` 的请求体。

⇒ ⇒ ⇒ 前端**拿不到编译期约束**（只能手写一份副本 ⇒ 后端改字段前端静默失配）
⇒ ⇒ ⇒ 而裸载荷闸门（`check_openapi_payload_coverage.py`）也只能把它记成欠账。

## 本文件断什么

1. 两处载荷在 OpenAPI 里**具名**（`$ref` 到 `StreamBase` / `StreamStatePointBase`）
   ⇒ ⇒ ⇒ 前端可以 `components['schemas'][...]` 直接引用；
2. **运行时没坏**：创建物流 / 创建状态点仍然 **201**（换了模型不等于换了行为）；
3. 载荷里**缺必填字段** ⇒ **422** 且**点名**是哪个字段（不是 500、也不是含糊文案）。
"""
from __future__ import annotations

import uuid
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Workspace


def _ref_of(schema: dict[str, Any]) -> str | None:
    """取 schema 里的 `$ref`（容忍 pydantic 的 `allOf` 包装）。"""
    if not isinstance(schema, dict):
        return None
    if isinstance(schema.get("$ref"), str):
        return schema["$ref"]
    for part in schema.get("allOf") or []:
        if isinstance(part, dict) and isinstance(part.get("$ref"), str):
            return part["$ref"]
    return None


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """最小 Workspace + Project 工厂。"""

    async def _make() -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        return proj

    return _make


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject="test-designer", role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


def _stream_payload(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = dict(
        stream_name="S-101",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        temp=80.0,
        press=0.2,
        phase="LIQUID",
        mass_flow=1000.0,
    )
    base.update(kw)
    return base


def _state_point_payload(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = dict(
        state_label="设计工况",
        case_type="NORMAL",
        temp=80.0,
        press=0.2,
        phase="LIQUID",
        mass_flow=1000.0,
        composition_json={"64-17-5": 1.0},
        source_type="MANUAL",
    )
    base.update(kw)
    return base


# ============================================================================
# 1. 契约：两处载荷**具名**
# ============================================================================


@pytest.mark.asyncio
async def test_创建物流的payload具名StreamBase(strict_client, grant_actor_project):
    """⚠️ `CreateStreamRequest.payload` ⇒ `$ref StreamBase`（不是裸 object）。"""
    r = await strict_client.get("/openapi.json")
    assert r.status_code == 200, r.text
    schemas = r.json()["components"]["schemas"]
    prop = schemas["CreateStreamRequest"]["properties"]["payload"]
    assert _ref_of(prop) == "#/components/schemas/StreamBase", prop
    # ⚠️ **不许**再是「裸 object」（无结构 ⇒ 前端只能手写）
    assert not (prop.get("type") == "object" and not prop.get("properties")), prop


@pytest.mark.asyncio
async def test_状态点请求体具名StreamStatePointBase(strict_client, grant_actor_project):
    """⚠️ `POST /streams/{stream_id}/state-points` 的 body ⇒ `$ref StreamStatePointBase`。"""
    r = await strict_client.get("/openapi.json")
    assert r.status_code == 200, r.text
    spec = r.json()
    post = spec["paths"]["/api/v1/streams/{stream_id}/state-points"]["post"]
    body = post["requestBody"]["content"]["application/json"]["schema"]
    assert _ref_of(body) == "#/components/schemas/StreamStatePointBase", body


# ============================================================================
# 2. 运行时：换了模型**不等于**换了行为
# ============================================================================


@pytest.mark.asyncio
async def test_创建物流仍然201(strict_client, make_project, designer_headers, grant_actor_project):
    """具名之后**创建物流**仍然 201（载荷形状逐字不变）。"""
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)
    r = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={"payload": _stream_payload()},
        headers=designer_headers,
    )
    assert r.status_code == 201, r.text
    assert r.json()["stream_name"] == "S-101"


@pytest.mark.asyncio
async def test_创建状态点仍然201(strict_client, make_project, designer_headers, grant_actor_project):
    """具名之后**创建状态点**仍然 201。"""
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)
    created = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={"payload": _stream_payload()},
        headers=designer_headers,
    )
    assert created.status_code == 201, created.text
    stream_id = created.json()["stream_id"]

    r = await strict_client.post(
        f"/api/v1/streams/{stream_id}/state-points",
        json=_state_point_payload(),
        headers=designer_headers,
    )
    assert r.status_code == 201, r.text
    assert r.json()["state_label"] == "设计工况"


@pytest.mark.asyncio
async def test_载荷缺必填字段时422并点名字段(strict_client, make_project, designer_headers, grant_actor_project):
    """⚠️ 载荷缺必填字段 ⇒ **422** 且**点名**是哪个字段（不是 500 / 不是含糊文案）。"""
    proj = await make_project()
    await grant_actor_project("test-designer", proj.project_id)
    payload = _stream_payload()
    del payload["stream_name"]
    r = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={"payload": payload},
        headers=designer_headers,
    )
    assert r.status_code == 422, r.text
    body = r.json()
    locs = [e.get("loc") for e in body.get("detail", [])]
    assert any(
        "stream_name" in (loc or []) for loc in locs
    ), f"422 应点名 stream_name：{body}"
