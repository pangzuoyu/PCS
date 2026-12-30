"""AACE Class 4 全投资估算 + 风险概率分析服务单测。"""
from __future__ import annotations

import pytest

from app.services.cost_est.aace_class4 import (
    AaceClass4InputError,
    calculate_aace_class4,
    get_defaults,
)


def _payload(**overrides):
    body = {
        "project_name": "测试项目",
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
        "monte_carlo_samples": 200,
        "random_seed": 42,
    }
    body.update(overrides)
    return body


def test_defaults_contains_risk_factor_library():
    d = get_defaults()
    assert d["currency"] == "RMB"
    assert len(d["direct_disciplines"]) == 10
    assert len(d["indirect_groups"]) == 5
    assert len(d["owner_groups"]) == 3
    names = {f["name"] for f in d["risk_factors"]}
    assert {"mat_site", "labor_rate", "rate_epcm", "rate_owner_permits"} <= names


def test_calculate_sums_and_mode_equals_base():
    r = calculate_aace_class4(_payload())
    assert r["direct_total"] == pytest.approx(1800.0)
    assert r["indirect_total"] == pytest.approx(300.0)
    assert r["tax_total"] == pytest.approx(50.0)
    assert r["owner_total"] == pytest.approx(100.0)
    assert r["base_total"] == pytest.approx(2250.0)
    assert r["base_total_usd"] == pytest.approx(2250.0 / 7.0)
    # 所有默认风险因子 Mode 均为 1.0 ⇒ 确定性估算等于基础合计
    assert r["mode_total"] == pytest.approx(r["base_total"])
    assert r["direct"][0]["main"] == pytest.approx(1000.0)
    assert r["direct"][0]["total"] == pytest.approx(1800.0)


def test_calculate_is_deterministic_for_same_seed():
    a = calculate_aace_class4(_payload(random_seed=7))
    b = calculate_aace_class4(_payload(random_seed=7))
    assert a == b
    c = calculate_aace_class4(_payload(random_seed=8))
    assert c["monte_carlo"]["p85"] != pytest.approx(a["monte_carlo"]["p85"])


def test_calculate_percentiles_monotonic_and_contingency():
    r = calculate_aace_class4(_payload())
    mc = r["monte_carlo"]
    pct = [mc["p10"], mc["p20"], mc["p50"], mc["p80"], mc["p85"], mc["p90"], mc["p95"]]
    assert pct == sorted(pct)
    assert mc["std_dev"] > 0
    assert mc["coefficient_of_variation"] > 0
    rows = {row["scheme"]: row for row in r["contingency"]}
    assert set(rows) == {"基础估算", "激进", "推荐", "保守"}
    assert rows["基础估算"]["contingency"] == pytest.approx(0.0)
    assert rows["推荐"]["recommended"] is True
    assert rows["推荐"]["total"] == pytest.approx(mc["p85"])
    assert rows["激进"]["total"] == pytest.approx(mc["p80"])
    assert rows["保守"]["total"] == pytest.approx(mc["p90"])
    assert all(check["passed"] for check in r["checks"])


def test_calculate_risk_factor_override_and_unknown_rejected():
    r = calculate_aace_class4(
        _payload(
            risk_factors=[
                {"name": "mat_site", "min": 0.8, "mode": 1.2, "max": 1.5}
            ]
        )
    )
    rf = {f["name"]: f for f in r["risk_factors"]}
    assert rf["mat_site"]["mode"] == pytest.approx(1.2)
    assert r["mode_total"] > r["base_total"]  # mat_site 覆盖后 Mode 不再是 1.0
    with pytest.raises(AaceClass4InputError):
        calculate_aace_class4(
            _payload(
                risk_factors=[
                    {"name": "not_exists", "min": 1.0, "mode": 1.0, "max": 1.0}
                ]
            )
        )
    with pytest.raises(AaceClass4InputError):
        calculate_aace_class4(
            _payload(
                risk_factors=[
                    {"name": "mat_site", "min": 2.0, "mode": 1.0, "max": 3.0}
                ]
            )
        )
