"""POST /api/v1/cool-tower/merkel（批 N · TODO-267 接线）。

## 为什么有本文件

批 M（遗留-1）把 `cool_tower/merkel.py` 的**基准大气压**参数化
（`MerkelInput.p_atm_pa`）⇒ ⇒ ⇒ 但 `calc_merkel_kav_l` **零生产调用方**
⇒ ⇒ ⇒ 参数化没地方用。

本批给��一个**生产调用方**：`POST /api/v1/cool-tower/merkel`
⇒ ⇒ ⇒ 并且**基准大气压取项目 BEDD 气压**（不是标准大气压）
⇒ ⇒ ⇒ 现场气压 ≠ 标准时，含湿量 `ws(T)` 的分母才正确。

## 本文件钉四件事

1. **端点存在且用项目 BEDD 气压**（响应回显 `atmosphere_pa`）；
2. **非标准基准 ⇒ 结果 ≠ 标准基准结果**（这才是「接线」的意义，
   否则端点只是把常量搬了个地方）；
3. **非法输入 ⇒ 422**（`t2 >= t1` ⇒ `MerkelInputError`）；
4. **未登录 ⇒ 401/403**。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Workspace

pytestmark = pytest.mark.asyncio

#: 手算校核（merkel.py docstring）：t1=40 / t2=30 / ia=80 / l_g=1.0
#: ⇒ 标准大气压下 KaV/L ≈ 0.9811
_BASE_BODY: dict[str, float] = {
    "t1_c": 40.0,
    "t2_c": 30.0,
    "ia_kj_kg": 80.0,
    "l_g_ratio": 1.0,
}


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    async def _make(*, pressure_kpa: float | None) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        bedd = (
            {"meteorology": {"pressure": pressure_kpa}} if pressure_kpa is not None else None
        )
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="Merkel 接线测试",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            bedd_json=bedd,
        )
        db.add(proj)
        await db.commit()
        return proj

    return _make


async def test_merkel_uses_project_bedd_atmosphere(
    client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """⚠️ **基准取项目 BEDD 气压**（不是标准大气压）⇒ 响应回显它。"""
    project = await make_project(pressure_kpa=90.0)
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await client.post(
        "/api/v1/cool-tower/merkel",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["atmosphere_pa"] == pytest.approx(90000.0)
    assert data["formula_ref"] == "API_CTI_ATC-105_§3.2.4.1"
    assert data["kav_l"] > 0


async def test_merkel_non_standard_atmosphere_changes_result(
    client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """⚠️ **非标准基准 ⇒ 结果不同** —— 否则「接线」只是把常量搬了个地方。"""
    std_project = await make_project(pressure_kpa=None)
    low_project = await make_project(pressure_kpa=90.0)

    def _body(project_id: uuid.UUID) -> dict[str, object]:
        return {**_BASE_BODY, "project_id": str(project_id)}

    r_std = await client.post(
        "/api/v1/cool-tower/merkel",
        json=_body(std_project.project_id),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    r_low = await client.post(
        "/api/v1/cool-tower/merkel",
        json=_body(low_project.project_id),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r_std.status_code == 200, r_std.text
    assert r_low.status_code == 200, r_low.text
    assert r_std.json()["atmosphere_pa"] == pytest.approx(101325.0)
    assert r_low.json()["atmosphere_pa"] == pytest.approx(90000.0)
    # ⇒ 气压低 ⇒ 含湿量分母小 ⇒ ws 大 ⇒ i_w 大 ⇒ KaV/L 小
    assert r_low.json()["kav_l"] < r_std.json()["kav_l"]
    # ⇒ 缺省（项目无 BEDD）⇒ 标准大气压 ⇒ 与 merkel.py 的手算校核一致
    assert r_std.json()["kav_l"] == pytest.approx(0.9811, abs=1e-3)


async def test_merkel_422_on_invalid_temperature_order(
    client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """⚠️ **t2 >= t1 ⇒ 422**（service 层 MerkelInputError ⇒ 错误信封）。"""
    project = await make_project(pressure_kpa=101.325)
    body = {**_BASE_BODY, "project_id": str(project.project_id), "t2_c": 40.0}

    r = await client.post(
        "/api/v1/cool-tower/merkel",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"


async def test_merkel_unauthenticated(client, db: AsyncSession, make_project) -> None:
    """⚠️ 缺 auth ⇒ 401/403。"""
    project = await make_project(pressure_kpa=101.325)
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await client.post("/api/v1/cool-tower/merkel", json=body)
    assert r.status_code in (401, 403), f"got {r.status_code}: {r.text}"


async def test_merkel_endpoint_is_in_openapi() -> None:
    """⚠️ 契约里**要有**这个端点（否则前端拿不到类型）。"""
    from app.main import app

    paths = app.openapi()["paths"]
    assert "/api/v1/cool-tower/merkel" in paths
    assert "MerkelRequest" in app.openapi()["components"]["schemas"]
    assert "MerkelResponse" in app.openapi()["components"]["schemas"]
