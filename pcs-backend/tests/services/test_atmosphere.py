"""批 L · TODO-260：**基准大气压接项目 BEDD 气压**（用户裁决 L-D1）。

## 背景

批 K 把压力单位收敛成单一真源（`app/services/pressure_unit.py`），但那个模块
把**基准大气压写死成标准大气压 101325 Pa** ⇒ ⇒ ⇒ 现场大气压 ≠ 标准时，
「绝对压力 ⇄ 表压」的换算整体偏一个常数。

⇒ 本批把基准接到**项目 BEDD 的「气象 · 气压」**（canonical 单位 kPa）。

## 本文件锁住的性质

1. **取值形状**：BEDD 文档是**嵌套**的（`{"meteorology": {"pressure": 90}}`）
   ⇒ ⇒ ⇒ 扁平形状取不到值 ⇒ 必须回落标准大气压；
2. **缺省回落**：缺文档 / 缺字段 / 非数字 / ≤ 0 ⇒ 一律**标准大气压**
   ⇒ ⇒ ⇒ **向后兼容**（老项目行为不变）；
3. **端到端**：同一个 `press` 值，在**不同 BEDD 气压**的项目里 ⇒ ⇒ ⇒
   **冲突判定不同**（这才是「基准真的被用上了」的证据）；
4. **无 N+1**：批量落库 ⇒ ⇒ ⇒ 基准**解析一次**（不是每条物流一次）。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Workspace
from app.services import import_service as import_service_module
from app.services import stream_service as stream_service_module
from app.services.atmosphere import atmosphere_pa_from_bedd, resolve_atmosphere_pa
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA

#: 本文件用的**非标准**项目气压（kPa）。
#:
#: ⚠️ 选 90 kPa（而不是 101.325）⇒ ⇒ ⇒ 因为只有**不同**才能证明基准真被用上。
PROJECT_ATMOSPHERE_KPA = 90.0
PROJECT_ATMOSPHERE_PA = PROJECT_ATMOSPHERE_KPA * 1000.0


# ---------------------------------------------------------------------------
# ① 纯函数：取值形状 + 缺省回落
# ---------------------------------------------------------------------------


def test_atmosphere_reads_nested_meteorology_pressure() -> None:
    """⚠️ BEDD 文档是**嵌套**的 ⇒ 必须按「分组 → 字段」两级取。"""
    doc = {"meteorology": {"temperature": 20.0, "pressure": PROJECT_ATMOSPHERE_KPA}}
    assert atmosphere_pa_from_bedd(doc) == PROJECT_ATMOSPHERE_PA


@pytest.mark.parametrize(
    "doc",
    [
        None,
        {},
        {"meteorology": {}},
        {"meteorology": None},
        {"meteorology": "不是 dict"},
        {"meteorology": {"pressure": None}},
        {"meteorology": {"pressure": "不是数字"}},
        {"meteorology": {"pressure": True}},
        {"meteorology": {"pressure": 0.0}},
        {"meteorology": {"pressure": -5.0}},
        {"其他分组": {"pressure": 90.0}},
    ],
)
def test_atmosphere_falls_back_to_standard(doc) -> None:
    """⚠️ 任何「取不到」的情况 ⇒ 一律回落**标准大气压**（向后兼容）。"""
    assert atmosphere_pa_from_bedd(doc) == STANDARD_ATMOSPHERE_PA


def test_atmosphere_rejects_flat_shape() -> None:
    """⚠️ **扁平**形状（`{"meteorology.pressure": 90}`）**取不到** ⇒ 回落标准。

    ⇒ 钉死「BEDD 是嵌套的」这条事实（历史上有人以为它是扁平的）。
    """
    assert atmosphere_pa_from_bedd({"meteorology.pressure": 90.0}) == (
        STANDARD_ATMOSPHERE_PA
    )


# ---------------------------------------------------------------------------
# ② DB 层：从项目行取
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def _project_factory(db: AsyncSession):
    async def _make(*, bedd_pressure_kpa: float | None) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="大气压测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            bedd_json=(
                None
                if bedd_pressure_kpa is None
                else {"meteorology": {"pressure": bedd_pressure_kpa}}
            ),
        )
        db.add(proj)
        await db.commit()
        return proj

    return _make


@pytest.mark.asyncio
async def test_resolve_reads_project_bedd(db, _project_factory) -> None:
    """⚠️ 项目行里的 BEDD 气压 ⇒ ⇒ ⇒ 就是这个项目的基准大气压。"""
    proj = await _project_factory(bedd_pressure_kpa=PROJECT_ATMOSPHERE_KPA)
    assert await resolve_atmosphere_pa(db, proj.project_id) == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_resolve_falls_back_when_project_has_no_bedd(db, _project_factory) -> None:
    """⚠️ 项目没填 BEDD ⇒ ⇒ ⇒ 标准大气压（老项目行为不变）。"""
    proj = await _project_factory(bedd_pressure_kpa=None)
    assert await resolve_atmosphere_pa(db, proj.project_id) == STANDARD_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_resolve_falls_back_when_project_missing(db) -> None:
    """⚠️ 项目不存在 ⇒ ⇒ ⇒ 回落标准大气压（**不抛错**）。

    ⇒ 调用点不必再判存在性（少一处 404 口径的差异）。
    """
    assert await resolve_atmosphere_pa(db, uuid.uuid4()) == STANDARD_ATMOSPHERE_PA


# ---------------------------------------------------------------------------
# ③ 端到端：同一个 press，在不同 BEDD 气压下**判定不同**
# ---------------------------------------------------------------------------

#: 一个**只差在基准**上的压力值（MPaG 表压）。
#:
#: ⚠️ 为什么是 99.9：SIM-V03 的上限是 **100 MPa 绝对压力**
#: ⇒ ⇒ ⇒ 表压 99.9 MPaG + 标准大气压(101.325 kPa) ⇒ **越界**
#: ⇒ ⇒ ⇒ 表压 99.9 MPaG + 项目气压(90 kPa) ⇒ **不越界**
#: ⇒ ⇒ ⇒ 同一个数、两个项目、两个结论 ⇒ ⇒ ⇒ 基准真的被用上了。
_DISCRIMINATING_PRESS_MPAG = 99.9


@pytest.mark.asyncio
async def test_stream_create_uses_project_bedd_as_gauge_base(
    db, _project_factory, strict_client, grant_actor_project
) -> None:
    """⚠️ **核心行为**：项目 BEDD 气压 = 90 kPa ⇒ ⇒ ⇒ 99.9 MPaG **不越界**。

    ⇒ ⇒ ⇒ 而同样的值在**标准大气压**下会撞 SIM-V03（见下一个测试）
    ⇒ ⇒ ⇒ 证明「基准来自项目 BEDD」这条链**真的通了**。
    """
    proj = await _project_factory(bedd_pressure_kpa=PROJECT_ATMOSPHERE_KPA)
    # ⚠️ `strict_client` **不补授权** ⇒ ⇒ ⇒ 必须显式给「请求方」授权
    await grant_actor_project("test-designer", proj.project_id)
    payload = {
        "payload": {
            "stream_name": "S-ATM-1",
            "case_type": "NORMAL",
            "data_mode": "CHEMICAL",
            "source_type": "MANUAL",
            "mass_flow": 1000.0,
            "temp": 25.0,
            "press": _DISCRIMINATING_PRESS_MPAG,
            "phase": "LIQUID",
        }
    }
    r = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json=payload,
        headers=_designer_headers(),
    )
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_stream_create_blocks_when_standard_atmosphere(
    db, _project_factory, strict_client, grant_actor_project
) -> None:
    """⚠️ 对照组：项目**没有** BEDD 气压（⇒ 标准大气压）⇒ ⇒ ⇒ 同一个值**越界**。

    ⇒ ⇒ ⇒ 两个测试合起来证明「差别来自基准」，而不是别的什么。
    """
    proj = await _project_factory(bedd_pressure_kpa=None)
    # ⚠️ `strict_client` **不补授权** ⇒ ⇒ ⇒ 必须显式给「请求方」授权
    await grant_actor_project("test-designer", proj.project_id)
    payload = {
        "payload": {
            "stream_name": "S-ATM-2",
            "case_type": "NORMAL",
            "data_mode": "CHEMICAL",
            "source_type": "MANUAL",
            "mass_flow": 1000.0,
            "temp": 25.0,
            "press": _DISCRIMINATING_PRESS_MPAG,
            "phase": "LIQUID",
        }
    }
    r = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json=payload,
        headers=_designer_headers(),
    )
    assert r.status_code == 422, r.text
    body = r.json()
    assert body["code"] == "SIM_STREAM_BLOCKED"
    # ⚠️ 必须点名 **SIM-V03**（压力越界）⇒ ⇒ ⇒ 否则「因别的规则被拦」也会绿
    assert "SIM-V03" in body["message"], body["message"]


# ---------------------------------------------------------------------------
# ④ 无 N+1：批量落库 ⇒ 基准**解析一次**
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_batch_commit_resolves_atmosphere_once(
    db, _project_factory, monkeypatch
) -> None:
    """⚠️ **N+1 棘轮**：批量落 3 条物流 ⇒ ⇒ ⇒ 基准**只解析一次**。

    ⚠️ 为什么重要：`resolve_atmosphere_pa` 每次都要**查一次项目行**
    ⇒ ⇒ ⇒ 每条物流解析一次 = 每条物流一次查询 ⇒ ⇒ ⇒ 批量导入被打成 N+1。
    """
    from app.services.import_service import ImportService

    proj = await _project_factory(bedd_pressure_kpa=PROJECT_ATMOSPHERE_KPA)

    calls: list[uuid.UUID] = []
    real_import = import_service_module.resolve_atmosphere_pa

    async def _spy(session, project_id):  # noqa: ANN001
        calls.append(project_id)
        return await real_import(session, project_id)

    monkeypatch.setattr(import_service_module, "resolve_atmosphere_pa", _spy)
    monkeypatch.setattr(stream_service_module, "resolve_atmosphere_pa", _spy)

    entries = [
        {
            "stream_name": f"S-BATCH-{i}",
            "case_type": "NORMAL",
            "data_mode": "CHEMICAL",
            "source_type": "MANUAL",
            "mass_flow": 1000.0,
            "temp": 25.0,
            "press": 0.2,
            "phase": "LIQUID",
        }
        for i in range(3)
    ]
    result = await ImportService.commit_excel(
        db,
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        preview_streams=entries,
        actor=uuid.uuid4(),
    )
    assert result["committed_count"] == 3, result
    assert len(calls) == 1, f"基准大气压解析了 {len(calls)} 次（应 1 次）"


def _designer_headers() -> dict[str, str]:
    from app.core.security import create_access_token

    token = create_access_token(subject="test-designer", role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}
