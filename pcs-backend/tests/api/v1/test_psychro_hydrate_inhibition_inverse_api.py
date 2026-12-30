"""WS-CA-PR-020 水合物抑制剂反算 API 端点测试。"""
from __future__ import annotations

from typing import Any

import pytest


async def test_hydrate_inhibitor_inverse_endpoint_200(
    strict_client, sample_user_token
) -> None:
    body: dict[str, Any] = {
        "required_depression_c": 12.0,
        "free_water_flow_kg_hr": 122.5,
        "hydrate_inhibitor_type": "MEOH",
        "inlet_inhibitor_concentration_wt_pct": 100.0,
    }
    r = await strict_client.post(
        "/api/v1/psychro/hydrate-inhibition/inverse/calculate",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["selected_model"] == "NIELSEN"
    assert data["selected_inhibitor_wt_pct"] == pytest.approx(
        24.404012664115445, rel=1e-9
    )
    assert data["inhibitor_injection_rate_kg_hr"] == pytest.approx(
        39.54563802535408, rel=1e-9
    )
    assert data["hammerschmidt_inhibitor_wt_pct"] == pytest.approx(
        22.862549321718983, rel=1e-9
    )


async def test_hydrate_inhibitor_inverse_endpoint_422(
    strict_client, sample_user_token
) -> None:
    body: dict[str, Any] = {
        "required_depression_c": 12.0,
        "free_water_flow_kg_hr": 122.5,
        "hydrate_inhibitor_type": "MEOH",
        "inlet_inhibitor_concentration_wt_pct": 20.0,
    }
    r = await strict_client.post(
        "/api/v1/psychro/hydrate-inhibition/inverse/calculate",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"
