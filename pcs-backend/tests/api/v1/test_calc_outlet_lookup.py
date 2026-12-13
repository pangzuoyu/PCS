"""同一源流**算两次** ⇒ 计算端点必须仍然成功（2026-12-13 · 清理计划 §1.7 收口时发现）。

## 缺陷是什么

`app/api/v1/cv.py`（`restriction.py` 同形）算完之后**回头查出口流**：

```python
select(Stream).where(Stream.upstream_stream_id == req.source_stream_id).scalar_one()
```

⚠️ 它假设「**一条源流只对应一条出口流**」⇒ ⇒ ⇒ 而**同一条源流本来就可以
有多条出口流** —— pipe / pump / psv / cv / restriction **各算一次各建一条**
⇒ ⇒ ⇒ 第二次算同一条源流 ⇒ 查到 2 行 ⇒ ⇒ ⇒ `MultipleResultsFound`
⇒ ⇒ ⇒ **未捕获 ⇒ 500**。

⇒ 这不是「重复请求不该发生」—— **换个工况再算一遍是正常业务动作**
⇒ ⇒ ⇒ 端点必须**照样成功**，且响应里的 `outlet_stream_id` 必须是
**本次计算那一条**（不是上一次那一条）。

## 修法（端点侧 · 不动 service 的返回类型）

按**本次计算独有的** `device`（= `CV-{tag_number}` / `RES-{tag_number}`）
定位出口流 ⇒ ⇒ ⇒ 精确到「这一条」⇒ ⇒ ⇒ 与源流有多少条出口流**无关**。

## ⚠️ 为什么用 `strict_client`

默认 `client` fixture 把项目守卫 mock 成「永远 True」⇒ ⇒ ⇒ 本文件要断的是
**端点逻辑**（不是守卫）⇒ 但**仍用 `strict_client`** ⇒ 免得这条用例哪天
被当成「守卫用例」搬走时把守卫语义丢掉（守卫真跑 ⇒ 未授权 ⇒ 404 ⇒ 与
本文件要断的东西**无关** ⇒ 断错层）。
"""
from __future__ import annotations

import uuid
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from tests.api.v1.test_cv_gas_phase import _gas_body

pytestmark = pytest.mark.asyncio

_SUBJECT = "outlet-lookup-designer"


# ---------------------------------------------------------------------------
# 身份 / 种子
# ---------------------------------------------------------------------------


@pytest.fixture
def designer_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=_SUBJECT, role='DESIGNER')}"}


@pytest.fixture
def designer_user_id() -> uuid.UUID:
    """token 无 `user_id` claim ⇒ `current_actor` 按 `uuid5(NAMESPACE_DNS, sub)` 派生。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, _SUBJECT)


@pytest_asyncio.fixture
async def seeded_project(db: AsyncSession):
    """造 **工作区 + Project 行 + 一条源流** ⇒ 返回 `(project_id, workspace_id, stream_id)`。"""

    async def _make() -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
        from app.models.project import Project, Stream, Workspace

        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="出口流定位测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.flush()
        stream = Stream(
            project_id=proj.project_id,
            workspace_id=ws.workspace_id,
            stream_name=f"S-{uuid.uuid4().hex[:8]}",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            approval_depth=1,
        )
        db.add(stream)
        await db.commit()
        await db.refresh(stream)
        return proj.project_id, ws.workspace_id, stream.stream_id

    return _make


def _orifice_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, source_stream_id: uuid.UUID
) -> dict[str, Any]:
    """最小孔板工况请求（与 `tests/api/v1/test_guard_gaps_s2h.py` 同形）。"""
    return {
        "project_id": str(project_id),
        "workspace_id": str(workspace_id),
        "device_type": "ORIFICE",
        "fluid_phase": "LIQUID",
        "D_pipe_m": 0.1,
        "d_solved_m": 0.05,
        "Re_D": 1.0e6,
        "P1_pa": 200_000.0,
        "dP_pa": 10_000.0,
        "rho1": 1000.0,
        "stages": 1,
        "source_stream_id": str(source_stream_id),
    }


# ---------------------------------------------------------------------------
# cv/calculate
# ---------------------------------------------------------------------------


async def test_cv_calculate_同一条源流算两次都成功(
    strict_client, db: AsyncSession, seeded_project, designer_headers,
    designer_user_id, grant_project,
) -> None:
    """⚠️ **第二次也必须 201**（此前 ⇒ `MultipleResultsFound` ⇒ 500）。

    ⚠️ **断的还有「是不是同一条出口流」**：两次算出来的 `outlet_stream_id`
    必须**不同** ⇒ ⇒ ⇒ 端点返回的必须是**本次**那一条 ⇒ 断「上次那条」
    也是错的（它不会报错，但会把用户的出口流指错）。
    """
    pid, ws_id, stream_id = await seeded_project()
    await grant_project(designer_user_id, pid, username=_SUBJECT)

    body = _gas_body(pid, ws_id, stream_id)

    first = await strict_client.post(
        "/api/v1/cv/calculate", json=body, headers=designer_headers
    )
    assert first.status_code == 201, first.text

    second = await strict_client.post(
        "/api/v1/cv/calculate", json=body, headers=designer_headers
    )
    assert second.status_code == 201, (
        f"同一源流第二次算就炸了（{second.status_code}）：{second.text}"
    )

    ids = {first.json()["outlet_stream_id"], second.json()["outlet_stream_id"]}
    assert len(ids) == 2, f"两次算返回了同一条出口流：{ids}"


# ---------------------------------------------------------------------------
# restriction/calculate（同形缺陷）
# ---------------------------------------------------------------------------


async def test_restriction_calculate_同一条源流算两次都成功(
    strict_client, db: AsyncSession, seeded_project, designer_headers,
    designer_user_id, grant_project,
) -> None:
    """⚠️ 与 cv **同形** ⇒ ⇒ ⇒ 同一个修法 ⇒ ⇒ ⇒ 一并钉住（别只修一半）。"""
    pid, ws_id, stream_id = await seeded_project()
    await grant_project(designer_user_id, pid, username=_SUBJECT)

    body = _orifice_body(pid, ws_id, stream_id)

    first = await strict_client.post(
        "/api/v1/restriction/calculate", json=body, headers=designer_headers
    )
    assert first.status_code == 201, first.text

    second = await strict_client.post(
        "/api/v1/restriction/calculate", json=body, headers=designer_headers
    )
    assert second.status_code == 201, (
        f"同一源流第二次算就炸了（{second.status_code}）：{second.text}"
    )

    ids = {first.json()["outlet_stream_id"], second.json()["outlet_stream_id"]}
    assert len(ids) == 2, f"两次算返回了同一条出口流：{ids}"
