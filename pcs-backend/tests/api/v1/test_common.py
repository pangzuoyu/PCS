"""COMMON 物性/许用应力/介质安全 API 测试（P3.3 / spec §3.2.3）。

数据来源：vendor chemicals1.5.2 + 内置 ASME B31.3 / 安全 dict（spec §3.2.3 不要求持久化）。
ACL：读（DESIGNER + PROCESS_CONTROLLER + SYSTEM_ADMIN），无写操作。
"""
from __future__ import annotations

import math
import uuid

import pytest


def _auth(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


# ---------------------------------------------------------------------------
# 材料物性查询（chemicals1.5.2）
# ---------------------------------------------------------------------------


async def test_material_search_by_name(strict_client, sample_user_token):
    """按名称 'water' 搜，返回至少 1 条（CAS/MW/formula/source）。"""
    r = await strict_client.get(
        "/api/v1/common/materials/search",
        params={"keyword": "water"},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    items = r.json()
    assert isinstance(items, list) and len(items) >= 1
    item = items[0]
    assert set(item.keys()) >= {"cas", "name", "formula", "mw", "source"}
    assert item["source"] == "CHEMICALS_LIBRARY"


async def test_material_search_by_cas(strict_client, sample_user_token):
    """按 CAS '7732-18-5' 精确搜，命中 water。"""
    r = await strict_client.get(
        "/api/v1/common/materials/search",
        params={"keyword": "7732-18-5"},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    items = r.json()
    assert any(i["cas"] == "7732-18-5" for i in items), items


async def test_material_search_no_keyword_422(strict_client, sample_user_token):
    """缺 keyword 必返 422。"""
    r = await strict_client.get(
        "/api/v1/common/materials/search",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422


async def test_material_get_by_cas_returns_properties(strict_client, sample_user_token):
    """查 water 完整物性：含 MW/Tc/Pc/Tb/Tm/formula + source=EXPERIMENTAL。"""
    r = await strict_client.get(
        "/api/v1/common/materials/7732-18-5",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cas"] == "7732-18-5"
    assert body["mw"] == pytest.approx(18.0153, rel=1e-3)
    assert body["tc_k"] == pytest.approx(647.096, rel=1e-3)
    assert body["pc_pa"] == pytest.approx(22_064_000.0, rel=1e-3)
    assert body["source"] in {"EXPERIMENTAL", "IAPWS-IF97"}


async def test_material_get_unknown_cas_404(strict_client, sample_user_token):
    r = await strict_client.get(
        "/api/v1/common/materials/0000-00-0",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# 许用应力（ASME B31.3 Table A-1 内置 + 线性插值）
# ---------------------------------------------------------------------------


async def test_allowable_stress_carbon_steel_250c(strict_client, sample_user_token):
    """碳钢 A106 Gr.B 在 250°C（节点间）的许用应力：内插 200/300°C。"""
    r = await strict_client.get(
        "/api/v1/common/allowable-stress",
        params={"material": "A106-GrB", "temp_c": 250},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["material"] == "A106-GrB"
    assert body["temp_c"] == 250
    assert body["interpolated"] is True
    # 200°C → 113.8, 300°C → 96.5 → 250 插值 = 105.15
    assert math.isclose(body["stress_mpa"], 105.15, abs_tol=0.1)


async def test_allowable_stress_exact_table_point(strict_client, sample_user_token):
    """刚好命中表节点温度 → 返回该节点精确值（不插值）。"""
    r = await strict_client.get(
        "/api/v1/common/allowable-stress",
        params={"material": "A106-GrB", "temp_c": 200},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["interpolated"] is False
    # 200°C 节点精确值 = 113.8
    assert math.isclose(body["stress_mpa"], 113.8, abs_tol=0.1)


async def test_allowable_stress_oob_temp_422(strict_client, sample_user_token):
    """温度超出材料表 → 422。"""
    r = await strict_client.get(
        "/api/v1/common/allowable-stress",
        params={"material": "A106-GrB", "temp_c": 2000},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422


async def test_allowable_stress_unknown_material_404(strict_client, sample_user_token):
    r = await strict_client.get(
        "/api/v1/common/allowable-stress",
        params={"material": "UNKNOWN-XYZ", "temp_c": 100},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# 介质安全（毒性 + 爆炸极限）
# ---------------------------------------------------------------------------


async def test_safety_known_medium_methane(strict_client, sample_user_token):
    """甲烷 CAS 74-82-8：极低毒 + 爆炸极限 5~15 vol%。"""
    r = await strict_client.get(
        "/api/v1/common/safety",
        params={"cas": "74-82-8"},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cas"] == "74-82-8"
    assert body["toxicity_class"] in {"LOW", "NONE"}  # 甲烷基本无毒
    assert 4 < body["lel_vol_pct"] < 6
    assert 14 < body["uel_vol_pct"] < 16


async def test_safety_unknown_cas_404(strict_client, sample_user_token):
    r = await strict_client.get(
        "/api/v1/common/safety",
        params={"cas": "0000-00-0"},
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# ACL：仅 DESIGNER/PC/SA 可读，匿名 401
# ---------------------------------------------------------------------------


async def test_common_anonymous_denied(strict_client):
    r = await strict_client.get(
        "/api/v1/common/materials/search",
        params={"keyword": "water"},
    )
    assert r.status_code in (401, 403)


# ---------------------------------------------------------------------------
# service 单测（不依赖 API 路由）
# ---------------------------------------------------------------------------


def test_common_service_search_returns_list():
    """service 直测：search 返回 list，不依赖路由。"""
    from app.services.common_service import CommonService

    items = CommonService.search_material("water")
    assert isinstance(items, list)
    assert len(items) >= 1


def test_common_service_allowable_stress_interp():
    from app.services.common_service import CommonService

    # 250°C 在 200 / 300 之间 → 插值
    result = CommonService.allowable_stress("A106-GrB", 250)
    assert "stress_mpa" in result
    assert result["interpolated"] is True


# ---------------------------------------------------------------------------
# 气体热值结果保存（POST /common/heating-value/results）
# ---------------------------------------------------------------------------


def _heating_value_result_body(
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    **overrides,
) -> dict:
    body = {
        "project_id": str(project_id),
        "workspace_id": str(workspace_id),
        "tag_number": "HV-API-001",
        "standard_profile_code": "GPSA_FIG_23_2",
        "calc_type": "GAS_HEATING_VALUE",
        "sign_status": "DRAFT",
        "compositions": [{"cas": "74-82-8", "mol_frac": 1.0}],
        "excess_air_pct": 0.0,
    }
    body.update(overrides)
    return body


async def test_save_heating_value_result_201(
    strict_client, sample_user_token, make_granted_project
):
    """保存气体热值结果 → 201 + 结果字段 + record_hash 16 hex。"""
    proj = await make_granted_project()
    body = _heating_value_result_body(proj.project_id, proj.workspace_id)
    r = await strict_client.post(
        "/api/v1/common/heating-value/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["id"]
    assert data["project_id"] == str(proj.project_id)
    assert data["workspace_id"] == str(proj.workspace_id)
    assert data["tag_number"] == "HV-API-001"
    assert data["sign_status"] == "DRAFT"
    assert data["record_hash"] and len(data["record_hash"]) == 16
    assert data["feed_mw_kg_per_kmol"] == pytest.approx(16.043, rel=1e-3)
    assert data["hhv_mj_per_sm3"] > 0
    assert data["flue_gas_composition"] is not None
    assert data["formula_ref"]
    assert data["input_json"]["compositions"] == body["compositions"]


async def test_save_heating_value_result_invalid_sign_status_422(
    strict_client, sample_user_token, make_granted_project
):
    """非法 sign_status → 422 统一错误码。"""
    proj = await make_granted_project()
    body = _heating_value_result_body(
        proj.project_id, proj.workspace_id, sign_status="NOT_A_STATUS"
    )
    r = await strict_client.post(
        "/api/v1/common/heating-value/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text
    assert r.json().get("code") == "HEATING_VALUE_RESULT_SIGN_STATUS_INVALID"


async def test_save_heating_value_result_blank_tag_422(
    strict_client, sample_user_token, make_granted_project
):
    """空白 tag_number → 422（service 层校验）。"""
    proj = await make_granted_project()
    body = _heating_value_result_body(
        proj.project_id, proj.workspace_id, tag_number="   "
    )
    r = await strict_client.post(
        "/api/v1/common/heating-value/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 422, r.text


async def test_save_heating_value_result_cross_project_404(
    strict_client, sample_user_token, make_granted_project
):
    """未授权项目 → 404（与不存在同形）。"""
    await make_granted_project()
    body = _heating_value_result_body(uuid.uuid4(), uuid.uuid4())
    r = await strict_client.post(
        "/api/v1/common/heating-value/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text


async def test_save_heating_value_result_unauthenticated(strict_client):
    """缺 auth → 401/403。"""
    body = _heating_value_result_body(uuid.uuid4(), uuid.uuid4())
    r = await strict_client.post(
        "/api/v1/common/heating-value/results", json=body
    )
    assert r.status_code in (401, 403), r.text


async def test_save_heating_value_result_invalid_composition_no_write(
    strict_client, sample_user_token, make_granted_project, db_session
):
    """未知 CAS → 404（计算异常）且不落库。"""
    from sqlalchemy import func, select

    from app.models.calc import HeatingValueResult as HeatingValueResultORM

    proj = await make_granted_project()
    body = _heating_value_result_body(
        proj.project_id,
        proj.workspace_id,
        compositions=[{"cas": "0000-00-0", "mol_frac": 1.0}],
    )
    r = await strict_client.post(
        "/api/v1/common/heating-value/results",
        json=body,
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text
    count = await db_session.scalar(
        select(func.count()).select_from(HeatingValueResultORM)
    )
    assert count == 0
