"""POST /psychro/saturation-water-content/calculate 的**基准大气压**（批 O · TODO-268）。

## 为什么有本文件

批 N 关闭 TODO-267 时附带发现：这条端点的 `pressure_kpa` **由客户端给**
（缺省 101.325）⇒ ⇒ ⇒ **不读项目 BEDD 的气象·气压** ⇒ ⇒ ⇒ 与批 L 裁决
L-D1「基准大气压接项目 BEDD」**口径不一致**。

⇒ 本批给它接上：**优先级 = 显式 `pressure_kpa` > 项目 BEDD > 标准大气压**。

## 本文件钉五件事

1. **默认 ⇒ 标准大气压 101325 Pa**（`STANDARD`）—— **老调用方零影响**；
2. **显式 `pressure_kpa` ⇒ `REQUEST`**；
3. **项目 BEDD ⇒ `PROJECT_BEDD`**（⚠️ 且**结果真的不同** ⇒ 否则「接线」只是搬常量）；
4. **显式压过项目**（用户手填的数**不被静默覆盖**）；
5. ⚠️ **无权项目 ⇒ 404**（`strict_client`！—— `client` fixture **把守卫 mock 成
   永远 True** ⇒ 用它测守卫**恒绿** ⇒ 什么都测不到）。

⚠️ **第 6 条**：契约棘轮 —— `pressure_kpa` **不得必填**（老调用方不传它）。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, Workspace

pytestmark = pytest.mark.asyncio

_ENDPOINT = "/api/v1/psychro/saturation-water-content/calculate"
_SUBJECT = "psychro-designer"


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
    async def _make(*, pressure_kpa: float | None) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        bedd = (
            {"meteorology": {"pressure": pressure_kpa}}
            if pressure_kpa is not None
            else None
        )
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="psychro 基准测试",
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


async def _post(strict_client, headers, body: dict[str, object]):
    return await strict_client.post(_ENDPOINT, json=body, headers=headers)


# ---------------------------------------------------------------------------
# 1. 默认 ⇒ 标准大气压（向后兼容）
# ---------------------------------------------------------------------------


async def test_default_basis_is_standard_atmosphere(
    strict_client, sample_user_token
) -> None:
    """⚠️ **老调用方不传 `pressure_kpa`** ⇒ 结果与今天**逐字相同**。"""
    r = await _post(
        strict_client,
        {"Authorization": f"Bearer {sample_user_token}"},
        {"temperature_c": 25.0},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["atmosphere_pa"] == pytest.approx(101325.0)
    assert data["atmosphere_source"] == "STANDARD"


# ---------------------------------------------------------------------------
# 2. 显式 pressure_kpa ⇒ REQUEST
# ---------------------------------------------------------------------------


async def test_explicit_pressure_is_request_source(strict_client, sample_user_token) -> None:
    r = await _post(
        strict_client,
        {"Authorization": f"Bearer {sample_user_token}"},
        {"temperature_c": 25.0, "pressure_kpa": 90.0},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["atmosphere_pa"] == pytest.approx(90000.0)
    assert data["atmosphere_source"] == "REQUEST"


# ---------------------------------------------------------------------------
# 3. 项目 BEDD ⇒ PROJECT_BEDD（且结果真的不同）
# ---------------------------------------------------------------------------


async def test_project_bedd_atmosphere_is_used(
    grant_actor_project, strict_client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """⚠️ **基准取项目 BEDD 气压** ⇒ 且**结果 ≠ 标准基准结果**。"""
    project = await make_project(pressure_kpa=90.0)







    await grant_actor_project("test-user", project.project_id)

    headers = {"Authorization": f"Bearer {sample_user_token}"}

    r_low = await _post(
        strict_client, headers, {"temperature_c": 25.0, "project_id": str(project.project_id)}
    )
    r_std = await _post(strict_client, headers, {"temperature_c": 25.0})
    assert r_low.status_code == 200, r_low.text
    assert r_std.status_code == 200, r_std.text

    assert r_low.json()["atmosphere_pa"] == pytest.approx(90000.0)
    assert r_low.json()["atmosphere_source"] == "PROJECT_BEDD"
    assert r_std.json()["atmosphere_source"] == "STANDARD"
    # ⇒ 气压低 ⇒ 含湿量分母小 ⇒ ws 大 ⇒ **结果必须不同**
    assert r_low.json()["saturation_w_kg_kg"] != pytest.approx(
        r_std.json()["saturation_w_kg_kg"], abs=1e-6
    )


async def test_project_without_bedd_pressure_falls_back_to_standard(
    grant_actor_project, strict_client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """项目**没有** BEDD 气压 ⇒ 回落标准大气压（来源 = STANDARD，不是 PROJECT_BEDD）。"""
    project = await make_project(pressure_kpa=None)







    await grant_actor_project("test-user", project.project_id)

    r = await _post(
        strict_client,
        {"Authorization": f"Bearer {sample_user_token}"},
        {"temperature_c": 25.0, "project_id": str(project.project_id)},
    )
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(101325.0)
    assert r.json()["atmosphere_source"] == "STANDARD"


async def test_explicit_pressure_wins_over_project_bedd(
    grant_actor_project, strict_client, db: AsyncSession, make_project, sample_user_token
) -> None:
    """⚠️ **显式气压压过项目 BEDD**（用户手填的数**不被静默覆盖**）。"""
    project = await make_project(pressure_kpa=90.0)







    await grant_actor_project("test-user", project.project_id)

    r = await _post(
        strict_client,
        {"Authorization": f"Bearer {sample_user_token}"},
        {
            "temperature_c": 25.0,
            "project_id": str(project.project_id),
            "pressure_kpa": 95.0,
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(95000.0)
    assert r.json()["atmosphere_source"] == "REQUEST"


# ---------------------------------------------------------------------------
# 5. 项目守卫（⚠️ 必须用 strict_client —— client 把守卫 mock 成永远 True）
# ---------------------------------------------------------------------------


async def test_unauthorized_project_is_404(
    grant_project, strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **无权访问的项目 ⇒ 404**（与「不存在」逐字同形）。"""
    project = await make_project(pressure_kpa=90.0)

    r = await _post(
        strict_client,
        designer_headers,
        {"temperature_c": 25.0, "project_id": str(project.project_id)},
    )
    assert r.status_code == 404, r.text
    body = r.json()
    # ⚠️ 码 = `PROJECT_NOT_FOUND`（守卫**默认分支** · 2026-12-12 · §1.2）
    assert body["code"] == "PROJECT_NOT_FOUND"
    assert body["message"] == f"Project not found: {project.project_id}"


async def test_authorized_project_is_200(
    strict_client, db: AsyncSession, make_project, grant_project, designer_headers,
    designer_user_id,
) -> None:
    """正向对照：授权后同一条请求 ⇒ 200 且基准取项目 BEDD。"""
    project = await make_project(pressure_kpa=90.0)
    await grant_project(
        designer_user_id, project.project_id, username="psychro-designer"
    )
    r = await _post(
        strict_client,
        designer_headers,
        {"temperature_c": 25.0, "project_id": str(project.project_id)},
    )
    assert r.status_code == 200, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(90000.0)
    assert r.json()["atmosphere_source"] == "PROJECT_BEDD"


# ---------------------------------------------------------------------------
# 6. 契约棘轮
# ---------------------------------------------------------------------------


async def test_openapi_pressure_kpa_is_optional_and_basis_is_exposed() -> None:
    """⚠️ `pressure_kpa` **不得必填**（老调用方不传）⇒ 响应**必须回显**基准与来源。"""
    from app.main import app

    schemas = app.openapi()["components"]["schemas"]
    req = schemas["SaturationWaterContentRequest"]
    resp = schemas["SaturationWaterContentResponse"]
    assert "pressure_kpa" not in req.get("required", [])
    assert "project_id" not in req.get("required", [])
    assert "atmosphere_pa" in resp.get("required", [])
    assert "atmosphere_source" in resp.get("required", [])
