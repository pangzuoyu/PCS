"""AACE Class 4 全投资估算 API 测试。"""
from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.calc import AaceClass4Estimate


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _body(project_id: uuid.UUID, **overrides):
    body = {
        "project_id": str(project_id),
        "project_name": "API 测试项目",
        "currency": "RMB",
        "exchange_rate": 7.0,
        "direct": [
            {
                "code": "A1",
                "name": "总图",
                "main": 1000.0,
                "labor": 500.0,
                "consu": 100.0,
                "equip": 200.0,
            }
        ],
        "indirect": [
            {
                "key": "epcm",
                "name": "EPCM",
                "amount": 300.0,
                "risk_factors": ["rate_epcm", "indirect_dur"],
            }
        ],
        "tax_items": [{"code": "C3", "description": "税金", "amount": 50.0}],
        "owner_groups": [
            {
                "key": "permits",
                "name": "许可",
                "amount": 100.0,
                "risk_factors": ["rate_owner_permits"],
            }
        ],
        "monte_carlo_samples": 100,
        "random_seed": 42,
    }
    body.update(overrides)
    return body


async def test_defaults_requires_project_access(
    strict_client, sample_user_token
):
    project_id = uuid.uuid4()
    r = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/defaults?project_id={project_id}",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text


async def test_defaults_ok(
    strict_client, sample_user_token, grant_actor_project
):
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/defaults?project_id={project_id}",
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    assert len(r.json()["direct_disciplines"]) == 10


async def test_calculate_requires_project_access(
    strict_client, sample_user_token, db
):
    project_id = uuid.uuid4()
    r = await strict_client.post(
        "/api/v1/cost-est/aace-class4/calculate",
        json=_body(project_id),
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 404, r.text


async def test_calculate_ok(
    strict_client, sample_user_token, grant_actor_project
):
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.post(
        "/api/v1/cost-est/aace-class4/calculate",
        json=_body(project_id),
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["base_total"] == 2250.0
    assert data["contingency"][2]["recommended"] is True


async def test_estimate_crud_and_recalculate(
    strict_client, sample_user_token, grant_actor_project, db
):
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)

    r = await strict_client.post(
        "/api/v1/cost-est/aace-class4/estimates",
        json=_body(project_id, name="方案一"),
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    created = r.json()
    estimate_id = created["estimate_id"]
    assert created["name"] == "方案一"
    assert created["base_total"] == 2250.0
    assert created["input_json"]["project_name"] == "API 测试项目"
    assert created["result"]["base_total"] == 2250.0
    assert len(created["result"]["contingency"]) == 4

    lst = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/estimates?project_id={project_id}",
        headers=_auth(sample_user_token),
    )
    assert lst.status_code == 200, lst.text
    assert [i["estimate_id"] for i in lst.json()["items"]] == [estimate_id]

    detail = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/estimates/{estimate_id}",
        headers=_auth(sample_user_token),
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["result"]["mode_total"] == created["result"]["mode_total"]

    deleted = await strict_client.delete(
        f"/api/v1/cost-est/aace-class4/estimates/{estimate_id}",
        headers=_auth(sample_user_token),
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["estimate_id"] == estimate_id

    rows = (await db.execute(select(AaceClass4Estimate))).scalars().all()
    assert rows == []

    missing = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/estimates/{estimate_id}",
        headers=_auth(sample_user_token),
    )
    assert missing.status_code == 404
    assert missing.json()["message"] == "AaceClass4Estimate not found"


async def test_cross_project_estimate_not_found_same_message(
    strict_client, sample_user_token, sample_designer_token, grant_actor_project
):
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.post(
        "/api/v1/cost-est/aace-class4/estimates",
        json=_body(project_id, name="方案一"),
        headers=_auth(sample_user_token),
    )
    assert r.status_code == 201, r.text
    estimate_id = r.json()["estimate_id"]

    # designer token 未获项目授权 ⇒ 与「不存在」同文案 404
    other = await strict_client.get(
        f"/api/v1/cost-est/aace-class4/estimates/{estimate_id}",
        headers=_auth(sample_designer_token),
    )
    assert other.status_code == 404
    assert other.json()["message"] == "AaceClass4Estimate not found"
