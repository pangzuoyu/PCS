"""石油馏分物性估算 / 虚拟组分切割 API 契约测试。"""
from __future__ import annotations

import pytest

from app.core.security import create_access_token


def _headers(role: str = "DESIGNER", subject: str = "test-designer") -> dict[str, str]:
    token = create_access_token(subject=subject, role=role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_petroleum_estimate_happy_path(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/estimate",
        json={"tb_c": 174.1, "sg": 0.73},
        headers=_headers(),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert 140 <= data["mw"] <= 165
    assert 600 <= data["tc_k"] <= 630
    assert 1.7 <= data["pc_mpa"] <= 2.3
    assert 0.3 <= data["omega"] <= 0.7
    assert data["tb_k"] == pytest.approx(447.25, abs=0.1)
    assert 0.3 <= data["nu_20c_cst"] <= 3.0


@pytest.mark.asyncio
async def test_petroleum_estimate_invalid_sg_returns_error_envelope(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/estimate",
        json={"tb_c": 174.1, "sg": 1.5},
        headers=_headers(),
    )
    assert r.status_code == 422
    data = r.json()
    assert data["code"] == "PETRO_INVALID_SG"
    assert "SG" in data["message"]


@pytest.mark.asyncio
async def test_petroleum_vapor_pressure_happy_path(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/vapor-pressure",
        json={"tb_c": 174.1, "sg": 0.73, "t_c": 100.0},
        headers=_headers(),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert 0.0 < data["vapor_pressure_mpa"] < 1.7


@pytest.mark.asyncio
async def test_petroleum_vapor_pressure_tr_out_of_range(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/vapor-pressure",
        json={"tb_c": 174.1, "sg": 0.73, "t_c": 1000.0},
        headers=_headers(),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "PETRO_TR_RANGE"


@pytest.mark.asyncio
async def test_petroleum_cut_pseudo_components_default_width(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/pseudo-components/cut",
        json={"t_start_c": 150.0, "t_end_c": 260.0},
        headers=_headers(),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    cuts = data["cuts"]
    assert data["count"] == len(cuts) >= 4
    assert cuts[0]["tb_start_c"] == 150.0
    assert cuts[-1]["tb_end_c"] == 260.0
    assert cuts[0]["sg"] == 0.85
    assert all("mw" in c and "tc_k" in c for c in cuts)
    widths = {round(c["tb_end_c"] - c["tb_start_c"], 6) for c in cuts[:-1]}
    assert widths == {25.0}


@pytest.mark.asyncio
async def test_petroleum_cut_bad_range_returns_error_envelope(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/pseudo-components/cut",
        json={"t_start_c": 260.0, "t_end_c": 150.0},
        headers=_headers(),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "PETRO_BAD_RANGE"


@pytest.mark.asyncio
async def test_petroleum_endpoints_require_design_role(strict_client):
    r = await strict_client.post(
        "/api/v1/petroleum/estimate",
        json={"tb_c": 174.1, "sg": 0.73},
        headers=_headers(role="CHECKER", subject="test-checker"),
    )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_stream_pseudo_estimate_saves_and_feeds_stream_properties(
    grant_actor_project, strict_client, db_session
):
    import uuid

    from app.models.project import Project, Workspace

    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db_session.add(ws)
    await db_session.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="石油测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db_session.add(proj)
    await db_session.commit()
    await grant_actor_project("test-designer", proj.project_id)

    created = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={
            "payload": {
                "stream_name": "PETRO-101",
                "case_type": "NORMAL",
                "data_mode": "PETROLEUM",
                "source_type": "MANUAL",
                "temp": 100.0,
                "press": 0.2,
                "phase": "LIQUID",
                "mass_flow": 1000.0,
            }
        },
        headers=_headers(),
    )
    assert created.status_code == 201, created.text
    stream_id = created.json()["stream_id"]

    r = await strict_client.post(
        f"/api/v1/petroleum/streams/{stream_id}/pseudo-components/estimate",
        json={
            "components": [
                {
                    "name": "轻石脑油",
                    "tb_start_c": 60,
                    "tb_end_c": 100,
                    "sg": 0.68,
                    "mole_fraction": 0.4,
                },
                {"name": "重石脑油", "tb_c": 150, "sg": 0.78, "mole_fraction": 0.6},
            ],
            "save": True,
        },
        headers=_headers(),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["saved"] is True
    assert data["components"][0]["tb_mid_c"] == 80.0
    assert data["components"][0]["mw"] > 0
    assert 0 < data["mixture"]["molecular_weight"] < 250
    assert data["mixture"]["liquid_density"] > 600

    # 下游读物流：标量物性自动由虚拟组分折算带出
    got = await strict_client.get(
        f"/api/v1/streams/{stream_id}", headers=_headers()
    )
    assert got.status_code == 200, got.text
    body = got.json()
    assert body["molecular_weight"] == pytest.approx(
        data["mixture"]["molecular_weight"]
    )
    assert body["liquid_density"] == pytest.approx(
        data["mixture"]["liquid_density"]
    )
    assert body["pseudo_components_json"][0]["mw"] > 0

    # 自动解析端点（下游计算可直接调用）
    resolved = await strict_client.post(
        f"/api/v1/petroleum/streams/{stream_id}/resolve",
        headers=_headers(),
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["components"][0]["tb_c"] == 80.0

    # 下游闪蒸计算直接消费虚拟组分（无需手工录入标量物性）
    flash = await strict_client.post(
        "/api/v1/flash/calculate",
        json={
            "calc_type": "PT_FLASH",
            "stream_id": stream_id,
            "T_K": 430.0,
            "P_Pa": 5.0e5,
        },
        headers=_headers(),
    )
    assert flash.status_code == 200, flash.text
    flash_body = flash.json()
    assert flash_body["calc_type"] == "PT_FLASH"
    assert 0.0 <= flash_body["result"]["vapor_fraction"] <= 1.0
    assert len(flash_body["result"]["y_vapor"]) == 2
    assert len(flash_body["result"]["x_liquid"]) == 2


@pytest.mark.asyncio
async def test_stream_pseudo_cut_and_resolve_requires_stream_access(
    grant_actor_project, strict_client, db_session
):
    import uuid

    from app.models.project import Project, Workspace

    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db_session.add(ws)
    await db_session.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="石油测试项目2",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db_session.add(proj)
    await db_session.commit()
    await grant_actor_project("test-designer", proj.project_id)
    created = await strict_client.post(
        f"/api/v1/projects/{proj.project_id}/streams",
        json={
            "payload": {
                "stream_name": "PETRO-102",
                "data_mode": "PETROLEUM",
                "source_type": "MANUAL",
                "mass_flow": 1000.0,
                "temp": 80.0,
                "press": 0.2,
                "phase": "LIQUID",
            }
        },
        headers=_headers(),
    )
    assert created.status_code == 201, created.text
    stream_id = created.json()["stream_id"]

    cut = await strict_client.post(
        f"/api/v1/petroleum/streams/{stream_id}/pseudo-components/cut",
        json={"t_start_c": 100, "t_end_c": 160, "cut_width_c": 30, "save": True},
        headers=_headers(),
    )
    assert cut.status_code == 200, cut.text
    assert cut.json()["mixture"]["molecular_weight"] > 0

    # 未授权用户：与不存在同形 404
    unauthorized = await strict_client.post(
        f"/api/v1/petroleum/streams/{stream_id}/resolve",
        headers=_headers(role="DESIGNER", subject="other-user"),
    )
    assert unauthorized.status_code == 404
    assert unauthorized.json()["code"] == "SIM_STREAM_NOT_FOUND"

    empty = await strict_client.post(
        f"/api/v1/petroleum/streams/{uuid.uuid4()}/resolve", headers=_headers()
    )
    assert empty.status_code == 404
    assert empty.json()["code"] == "SIM_STREAM_NOT_FOUND"
