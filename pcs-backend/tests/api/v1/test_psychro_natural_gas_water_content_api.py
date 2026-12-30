"""WS-CA-PR-019 天然气饱和水含量 API 端点测试。"""
from __future__ import annotations

from typing import Any

import pytest


async def test_natural_gas_water_content_endpoint_200(
    strict_client, sample_user_token
) -> None:
    body: dict[str, Any] = {
        "temperature_c": 37.77777777777778,
        "pressure_kpa": 8273.710904130443,
        "co2_mol_pct": 11.0,
        "h2s_mol_pct": 3.0,
    }
    r = await strict_client.post(
        "/api/v1/psychro/natural-gas-water-content/calculate",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["correlation"] == "BEHR"
    assert data["water_content_lb_per_mmscf_wet_gas"] == pytest.approx(
        58.04302585765285, rel=1e-9
    )
    assert data["water_content_mg_per_sm3_wet_gas"] == pytest.approx(
        929.609731593202, rel=1e-9
    )
    assert data["warnings"] == []
    assert "cross-wired" in data["formula_ref"]["known_defect"]


async def test_natural_gas_water_content_endpoint_422(
    strict_client, sample_user_token
) -> None:
    body: dict[str, Any] = {
        "temperature_c": 50.0,
        "pressure_kpa": 1000.0,
        "co2_mol_pct": 70.0,
        "h2s_mol_pct": 40.0,
    }
    r = await strict_client.post(
        "/api/v1/psychro/natural-gas-water-content/calculate",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"

