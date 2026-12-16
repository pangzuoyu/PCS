"""批 L · TODO-261：**压力单位提示**（用户裁决 L-D3「加单位提示」）。

## 背景

批 K（K-1）把 API 语义改了：手填 `press` 从「按 kPa 折算」改成「**MPaG 原样**」
⇒ ⇒ ⇒ **存量调用方会撞**（同一个数，含义差 1000 倍）。

⇒ 光写文档不够 ⇒ ⇒ ⇒ **撞墙的那一刻**就要告诉用户单位是什么
（裁决 L-D3）⇒ ⇒ ⇒ 提示挂在 **SIM-V03**（压力越界）这条最可能被撞到的规则上。

## 本文件锁住的性质

1. **服务层**：SIM-V03 的消息里**含单位提示**（`MPaG` + `÷1000` + `kPa`）；
2. **API 层**：越界建流 ⇒ 422 信封的 `message` 里**含**该提示
   ⇒ ⇒ ⇒ 用户在界面上**当场**知道「你填的是 kPa 吧」。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Workspace
from app.services.conflict_resolver import ConflictResolver, ParsedStream

# ---------------------------------------------------------------------------
# ① 服务层：SIM-V03 消息里带单位提示
# ---------------------------------------------------------------------------


def test_sim_v03_message_contains_unit_hint() -> None:
    """⚠️ SIM-V03（压力越界）⇒ ⇒ ⇒ 消息里**必须**带单位提示。

    ⇒ 这是「K-1 改了语义 ⇒ 存量调用方撞墙」的第一道**当场**提示。
    """
    s = ParsedStream(tag="S-901", cas="7732-18-5", pressure_pa=1.5e8)
    report = ConflictResolver().resolve_batch([s])
    v03 = [c for c in report.blocks if c.code == "SIM-V03"]
    assert len(v03) == 1, report.blocks
    msg = v03[0].message
    assert "MPaG" in msg, msg
    assert "÷1000" in msg, msg


def test_sim_v03_hint_names_the_wrong_unit_too() -> None:
    """⚠️ 提示必须点出「你可能填的是 kPa」⇒ ⇒ ⇒ 用户能对症下药。"""
    s = ParsedStream(tag="S-902", cas="7732-18-5", pressure_pa=1.5e8)
    report = ConflictResolver().resolve_batch([s])
    msg = next(c for c in report.blocks if c.code == "SIM-V03").message
    assert "kPa" in msg, msg


def test_sim_v03_hint_does_not_break_in_range_streams() -> None:
    """⚠️ 合法压力 ⇒ ⇒ ⇒ **不**产生 SIM-V03 ⇒ ⇒ ⇒ 提示不会误伤正常流程。"""
    s = ParsedStream(tag="S-903", cas="7732-18-5", pressure_pa=2.0e5)
    report = ConflictResolver().resolve_batch([s])
    assert not [c for c in report.blocks if c.code == "SIM-V03"]


# ---------------------------------------------------------------------------
# ② API 层：422 信封里带单位提示
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """最小 Workspace + Project 工厂（同 `tests/api/v1/test_streams_api.py`）。"""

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


@pytest.mark.asyncio
async def test_api_block_message_contains_unit_hint(
    strict_client, make_project, grant_actor_project
) -> None:
    """⚠️ **端到端**：越界建流 ⇒ ⇒ ⇒ 422 的 `message` 里含 `MPaG`。

    ⇒ ⇒ ⇒ 用户在界面上**当场**看到单位提示（不用先去翻文档）。
    """
    token = create_access_token(subject="test-designer", role="DESIGNER")
    headers = {"Authorization": f"Bearer {token}"}
    proj = await make_project()
    # ⚠️ `strict_client` **不补授权** ⇒ ⇒ ⇒ 必须显式给「请求方」授权
    await grant_actor_project("test-designer", proj.project_id)
    r = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={
            "payload": {
                "stream_name": "S-HINT-1",
                "case_type": "NORMAL",
                "data_mode": "CHEMICAL",
                "source_type": "MANUAL",
                "temp": 25.0,
                "press": 999999.0,  # ⚠️ MPaG 越界（SIM-V03）
                "phase": "LIQUID",
            }
        },
        headers=headers,
    )
    assert r.status_code == 422, r.text
    body = r.json()
    assert body["code"] == "SIM_STREAM_BLOCKED"
    assert "MPaG" in body["message"], body["message"]
