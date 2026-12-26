"""POST /api/v1/cool-tower/merkel（批 N · TODO-267 接线；批 P · 守卫用例真测）。

## 为什么有本文件

批 M（遗留-1）把 `cool_tower/merkel.py` 的**基准大气压**参数化
（`MerkelInput.p_atm_pa`）⇒ ⇒ ⇒ 但 `calc_merkel_kav_l` **零生产调用方**
⇒ ⇒ ⇒ 参数化没地方用。

本批给��一个**生产调用方**：`POST /api/v1/cool-tower/merkel`
⇒ ⇒ ⇒ 并且**基准大气压取项目 BEDD 气压**（不是标准大气压）
⇒ ⇒ ⇒ 现场气压 ≠ 标准时，含湿量 `ws(T)` 的分母才正确。

## 本文件钉六件事

1. **端点存在且用项目 BEDD 气压**（响应回显 `atmosphere_pa`）；
2. **非标准基准 ⇒ 结果 ≠ 标准基准结果**（这才是「接线」的意义，
   否则端点只是把常量搬了个地方）；
3. **非法输入 ⇒ 422**（`t2 >= t1` ⇒ `MerkelInputError`）；
4. **未登录 ⇒ 401/403**；
5. ⚠️ **无权访问的项目 ⇒ 404**（批 P 新增 —— **守卫真被测到**）；
6. ⚠️ **授权后 ⇒ 200**（批 P 新增 · **正向对照**）。

## ⚠️ 为什么端点用例必须用 `strict_client`（批 P）

默认 `client` fixture 把 `UserProjectService.check_user_project_access`
**mock 成永远 True** ⇒ ⇒ ⇒ 「越权被拒」断言是 **no-op** ⇒ ⇒ ⇒
把端点里的守卫调用**删掉**，本文件原本**照样全绿**。

⇒ ⇒ ⇒ 守卫用例**必须**用 `strict_client`（真守卫）+ `grant_project`（造授权行）
⇒ ⇒ ⇒ 且种子数据（工作区 / 项目）**用 ORM 直造**（不经 `client`）。

⚠️ **正向对照**：只测「无权 ⇒ 404」⇒ ⇒ **一个永远拒绝的守卫也能过**
⇒ ⇒ ⇒ 必须配一条「授权 ⇒ 200」。
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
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


@pytest.fixture
def actor_user_id() -> uuid.UUID:
    """端点用例的 actor（token 带 `user_id` claim ⇒ `current_actor` 直接取它）。"""
    return uuid.uuid4()


@pytest.fixture
def actor_headers(actor_user_id: uuid.UUID) -> dict[str, str]:
    """DESIGNER 角色 token（ACL 白名单：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN）。"""
    token = create_access_token(
        subject=str(actor_user_id),
        role="DESIGNER",
        extra={"user_id": str(actor_user_id)},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """造工作区 + 项目（**ORM 直造** —— 守卫用例的种子数据不经 `client`）。"""

    async def _make(
        *,
        pressure_kpa: float | None,
        temperature_c: float | None = None,
        humidity_pct: float | None = None,
    ) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        meteorology: dict[str, float] = {}
        if pressure_kpa is not None:
            meteorology["pressure"] = pressure_kpa
        if temperature_c is not None:
            meteorology["temperature"] = temperature_c
        if humidity_pct is not None:
            meteorology["humidity"] = humidity_pct
        bedd = {"meteorology": meteorology} if meteorology else None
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
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **基准取项目 BEDD 气压**（不是标准大气压）⇒ 响应回显它。"""
    project = await make_project(pressure_kpa=90.0)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["atmosphere_pa"] == pytest.approx(90000.0)
    assert data["formula_ref"] == "API_CTI_ATC-105_§3.2.4.1"
    assert data["kav_l"] > 0


async def test_merkel_non_standard_atmosphere_changes_result(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **非标准基准 ⇒ 结果不同** —— 否则「接线」只是把常量搬了个地方。"""
    std_project = await make_project(pressure_kpa=None)
    low_project = await make_project(pressure_kpa=90.0)
    await grant_project(actor_user_id, std_project.project_id, username="merkel-designer")
    await grant_project(actor_user_id, low_project.project_id, username="merkel-designer")

    def _body(project_id: uuid.UUID) -> dict[str, object]:
        return {**_BASE_BODY, "project_id": str(project_id)}

    r_std = await strict_client.post(
        "/api/v1/cool-tower/merkel", json=_body(std_project.project_id), headers=actor_headers
    )
    r_low = await strict_client.post(
        "/api/v1/cool-tower/merkel", json=_body(low_project.project_id), headers=actor_headers
    )
    assert r_std.status_code == 200, r_std.text
    assert r_low.status_code == 200, r_low.text
    assert r_std.json()["atmosphere_pa"] == pytest.approx(101325.0)
    assert r_low.json()["atmosphere_pa"] == pytest.approx(90000.0)
    # ⇒ 气压低 ⇒ 含湿量分母小 ⇒ ws 大 ⇒ i_w 大 ⇒ KaV/L 小
    assert r_low.json()["kav_l"] < r_std.json()["kav_l"]
    # ⇒ 缺省（项目无 BEDD）⇒ 标准大气压 ⇒ 与 merkel.py 的手算校核一致
    assert r_std.json()["kav_l"] == pytest.approx(0.9811, abs=1e-3)


async def test_merkel_air_enthalpy_comes_from_project_bedd(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ BEDD 有温度/湿度 ⇒ 由 BEDD 算 ia（请求里的 ia 不再生效）。"""
    project = await make_project(
        pressure_kpa=101.3, temperature_c=25.5, humidity_pct=60.0
    )
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id), "ia_kj_kg": 80.0}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["air_source"] == "PROJECT_BEDD"
    assert data["air_temperature_c"] == pytest.approx(25.5)
    assert data["air_humidity_pct"] == pytest.approx(60.0)
    # CoolProp HAPropsSI(25.5°C, RH=60%, 101.3 kPa) ≈ 57033.7 J/kg
    assert data["ia_kj_kg"] == pytest.approx(57.0337109, abs=1e-4)
    assert data["kav_l"] > 0.5


async def test_merkel_missing_bedd_air_data_without_ia_is_422(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ BEDD 无温度/湿度且请求未给 ia ⇒ 422，不静默造空气焓。"""
    project = await make_project(pressure_kpa=101.325)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {k: v for k, v in _BASE_BODY.items() if k != "ia_kj_kg"}
    body["project_id"] = str(project.project_id)

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "PROJECT_BEDD_AIR_DATA_MISSING"


async def test_merkel_422_on_invalid_temperature_order(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **t2 >= t1 ⇒ 422**（service 层 MerkelInputError ⇒ 错误信封）。"""
    project = await make_project(pressure_kpa=101.325)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id), "t2_c": 40.0}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"


async def test_merkel_unauthenticated(strict_client, db: AsyncSession, make_project) -> None:
    """⚠️ 缺 auth ⇒ 401/403（鉴权在守卫**之前** ⇒ 与守卫无关 ⇒ 用默认 `client` 亦可）。"""
    project = await make_project(pressure_kpa=101.325)
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body)
    assert r.status_code in (401, 403), f"got {r.status_code}: {r.text}"


# ---------------------------------------------------------------------------
# ⚠️ 批 P：项目守卫（真守卫 —— `strict_client` ⇒ 默认 `client` 的守卫断言是 no-op）
# ---------------------------------------------------------------------------


async def test_merkel_unauthorized_project_is_404(
    grant_project, strict_client, db: AsyncSession, make_project, actor_user_id, actor_headers
) -> None:
    """⚠️ **无权访问的项目 ⇒ 404**（与「不存在」**逐字同形**）。

    ⇒ ⇒ 这是本端点守卫的**唯一**有效断言 ⇒ ⇒ 必须用 `strict_client`
    （默认 `client` 把守卫 mock 成永远 True ⇒ ⇒ 这里**恒绿**）。
    """
    project = await make_project(pressure_kpa=90.0)

    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 404, r.text
    body_json = r.json()
    # ⚠️ 码 = `PROJECT_NOT_FOUND`（守卫**默认分支** · 2026-12-12 · §1.2）
    assert body_json["code"] == "PROJECT_NOT_FOUND"
    assert body_json["message"] == f"Project not found: {project.project_id}"


async def test_merkel_authorized_project_is_200(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **正向对照**：授权后同一条请求 ⇒ 200 + 基准取项目 BEDD。

    ⇒ ⇒ 只测「无权 ⇒ 404」⇒ ⇒ **一个永远拒绝的守卫也能过**
    ⇒ ⇒ ⇒ 必须有这条「有权 ⇒ 200」把守卫的**另一侧**也钉住。
    """
    project = await make_project(pressure_kpa=90.0)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(90000.0)


async def test_merkel_atmosphere_source_is_project_bedd(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **批 R**：项目 BEDD 有气压 ⇒ `atmosphere_source` = `PROJECT_BEDD`。

    ⇒ ⇒ ⇒ 光回显 `atmosphere_pa` **不够**（用户看不出这个 Pa 是项目填的还是回落的）。
    """
    project = await make_project(pressure_kpa=90.0)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_source"] == "PROJECT_BEDD"


async def test_merkel_atmosphere_source_is_standard_when_no_bedd(
    strict_client, db: AsyncSession, make_project, grant_project,
    actor_user_id, actor_headers
) -> None:
    """⚠️ **批 R**：项目**无** BEDD 气压 ⇒ `atmosphere_source` = `STANDARD`（不是空串）。"""
    project = await make_project(pressure_kpa=None)
    await grant_project(actor_user_id, project.project_id, username="merkel-designer")
    body = {**_BASE_BODY, "project_id": str(project.project_id)}

    r = await strict_client.post("/api/v1/cool-tower/merkel", json=body, headers=actor_headers)
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_source"] == "STANDARD"


async def test_merkel_endpoint_is_in_openapi() -> None:
    """⚠️ 契约里**要有**这个端点（否则前端拿不到类型）。"""
    from app.main import app

    paths = app.openapi()["paths"]
    assert "/api/v1/cool-tower/merkel" in paths
    assert "MerkelRequest" in app.openapi()["components"]["schemas"]
    assert "MerkelResponse" in app.openapi()["components"]["schemas"]
