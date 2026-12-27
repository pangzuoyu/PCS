"""火炬输入自动取值服务测试（BEDD / 物流 / 热值 / 安全数据）。"""
from __future__ import annotations

import uuid

import pytest

from app.models.project import Project, Stream, Workspace
from app.services.exceptions import PcsError
from app.services.flare.auto_fill import build_flare_auto_fill

pytestmark = pytest.mark.asyncio


async def _mk_project(db_session, bedd: dict) -> Project:
    ws = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        name=f"ws-{uuid.uuid4().hex[:6]}",
        status="ACTIVE",
    )
    db_session.add(ws)
    await db_session.flush()
    project = Project(
        project_id=uuid.uuid4(),
        project_no=f"P-{uuid.uuid4().hex[:6]}",
        project_name="flare-auto-fill",
        owner_company="t",
        location="t",
        project_type="CHEMICAL",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=ws.workspace_id,
        bedd_json=bedd,
    )
    db_session.add(project)
    await db_session.commit()
    return project


async def _mk_stream(db_session, project: Project) -> Stream:
    stream = Stream(
        stream_id=uuid.uuid4(),
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        stream_name="S-FLARE",
        phase="VAPOR",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        approval_depth=1,
        temp=150.0,
        press=0.5,
        atmosphere_pa=101325.0,
        mass_flow=1000.0,
        vapor_mass_rate=900.0,
        liquid_mass_rate=100.0,
        vapor_density=2.5,
        liquid_density=800.0,
        vapor_viscosity=0.000012,
        vapor_mw=20.0,
        vapor_normal_m3hr=12000.0,
        vapor_composition_json={"74-82-8": 0.9, "74-84-0": 0.1},
    )
    db_session.add(stream)
    await db_session.commit()
    return stream


async def test_bedd_only_auto_fill(db_session) -> None:
    project = await _mk_project(
        db_session,
        {
            "meteorology": {
                "temperature": 16.0,
                "wind": 9.0,
                "pressure": 101.3,
                "solar_radiation": 500.0,
            },
            "flare": {
                "back_pressure": 110.0,
                "tip_pressure": 108.0,
                "allowable_radiation_personnel": 9.46,
                "allowable_radiation_emergency": 6.31,
                "allowable_radiation_property_line": 4.73,
                "net_heating_value": 50.0,
                "lel": 2.1,
                "specific_heat_ratio": 1.1,
                "fraction_radiated": 0.3,
                "transmissivity": 1.0,
                "tip_mach": 0.5,
                "flare_flow": 232651.0,
                "flare_mw": 46.1,
                "flare_temp": 150.0,
                "header_inner_diameter": 500.0,
                "pipe_roughness": 0.0457,
                "header_length": 600.0,
                "vessel_diameter": 2.44,
                "vessel_length": 5.79,
                "droplet_diameter": 300.0,
                "liquid_holdup": 30.0,
                "slops_volume": 1.89,
                "drag_coefficient": 1.3,
            },
        },
    )
    res = await build_flare_auto_fill(db_session, project.project_id)
    f = res["fields"]
    assert f["air_temp_c"] == {
        "key": "air_temp_c",
        "value": 16.0, "source": "BEDD", "source_path": "meteorology.temperature",
        "label": "环境空气温度", "unit": "°C", "overridable": True,
    }
    assert f["wind_speed_kmh"]["value"] == pytest.approx(32.4)
    assert f["solar_radiation_kw_m2"]["value"] == pytest.approx(0.5)
    assert f["tip_pressure_kpa_abs"]["value"] == 108.0
    assert f["pressure_kpa_abs"]["value"] == 110.0
    assert f["flow_sm3_h"]["value"] == 232651.0
    assert f["std_gas_flow_sm3_d"]["value"] == pytest.approx(232651.0 * 24)
    assert f["allowable_radiation_personnel_kw_m2"]["value"] == 9.46
    assert f["hvn_mj_sm3"]["source"] == "BEDD"
    assert f["vessel_diameter_m"]["value"] == 2.44
    # BEDD 未给液滴沉降/物流字段 → 给出告警但不报错
    assert any("泄放气温度" in w for w in res["warnings"]) is False


async def test_stream_overrides_bedd_and_derives_heating_value_and_lel(
    db_session,
) -> None:
    project = await _mk_project(
        db_session,
        {
            "meteorology": {"temperature": 16.0, "wind": 5.0, "pressure": 101.325},
            "flare": {
                "flare_flow": 999.0,
                "flare_temp": 20.0,
                "flare_mw": 99.0,
                "net_heating_value": 99.0,
                "lel": 99.0,
                "tip_pressure": 100.0,
            },
        },
    )
    stream = await _mk_stream(db_session, project)
    res = await build_flare_auto_fill(db_session, project.project_id, stream.stream_id)
    f = res["fields"]
    assert res["stream"] == {
        "stream_id": str(stream.stream_id),
        "stream_name": "S-FLARE",
        "phase": "VAPOR",
    }
    assert f["flowing_temp_c"]["value"] == 150.0
    assert f["flowing_temp_c"]["source"] == "STREAM"
    assert f["flow_sm3_h"]["value"] == 12000.0
    assert f["std_gas_flow_sm3_d"]["value"] == pytest.approx(288000.0)
    assert f["mw_kg_kmol"]["source"] == "HEATING_VALUE"
    assert f["hvn_mj_sm3"]["source"] == "HEATING_VALUE"
    assert f["hvn_mj_sm3"]["value"] > 0
    # 压力 MPaG → kPa(abs)
    assert f["pressure_kpa_abs"]["value"] == pytest.approx(601.325)
    assert f["tip_pressure_kpa_abs"]["value"] == pytest.approx(601.325)
    assert f["vapor_viscosity_cp"]["value"] == pytest.approx(0.012)
    # 90% CH4 (LEL 5.0) + 10% C2H6 (LEL 3.0)：1/(0.9/5 + 0.1/3)
    assert f["lel_vol_pct"]["source"] == "SAFETY_DB"
    assert f["lel_vol_pct"]["value"] == pytest.approx(1.0 / (0.9 / 5.0 + 0.1 / 3.0))
    assert res["warnings"] == []


async def test_auto_fill_unknown_project_404(db_session) -> None:
    with pytest.raises(PcsError) as exc:
        await build_flare_auto_fill(db_session, uuid.uuid4())
    assert exc.value.status == 404
    assert exc.value.code == "FLARE_PROJECT_NOT_FOUND"


async def test_auto_fill_cross_project_stream_404(db_session) -> None:
    p1 = await _mk_project(db_session, {})
    p2 = await _mk_project(db_session, {})
    stream = await _mk_stream(db_session, p2)
    with pytest.raises(PcsError) as exc:
        await build_flare_auto_fill(db_session, p1.project_id, stream.stream_id)
    assert exc.value.status == 404
    assert exc.value.code == "FLARE_STREAM_NOT_FOUND"
