"""批 S2p —— AACE Class 4 估算记录级端点（2 条）的种子规格。

`GET/DELETE /cost-est/aace-class4/estimates/{estimate_id}` 请求里没有
`project_id` ⇒ 项目从记录反查 ⇒ 必须造一条真实记录种子，否则「无权 404」
与「记录不存在 404」分不开。
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from tests.guard_matrix_spec import S2Spec

__all__ = ["S2P_SPECS"]


def _aace_specs() -> list[S2Spec]:
    from app.models.calc import AaceClass4Estimate
    from app.services.cost_est.aace_class4 import calculate_aace_class4

    payload: dict[str, Any] = {
        "project_name": "S2P 种子",
        "currency": "RMB",
        "exchange_rate": 7.514,
        "direct": [{"code": "A1", "name": "总图", "main": 1000.0}],
        "indirect": [],
        "tax_items": [],
        "owner_groups": [],
        "risk_factors": None,
        "monte_carlo_samples": 100,
        "random_seed": 42,
    }
    result = calculate_aace_class4(payload)
    fields = {
        "name": "S2P-AACE-001",
        "currency": "RMB",
        "exchange_rate": 7.514,
        "base_total": result["base_total"],
        "p50_total": result["monte_carlo"]["p50"],
        "p85_total": result["monte_carlo"]["p85"],
        "record_hash": uuid.uuid4().hex,
        "input_json": payload,
        "result_json": result,
        "created_by": uuid.uuid4(),
        "created_at": datetime.now(UTC),
    }
    return [
        S2Spec(
            method="GET",
            path="/cost-est/aace-class4/estimates/{estimate_id}",
            param="estimate_id",
            model=AaceClass4Estimate,
            pk_attr="estimate_id",
            fields=dict(fields),
            workspace=False,
            positive_status=200,
        ),
        S2Spec(
            method="DELETE",
            path="/cost-est/aace-class4/estimates/{estimate_id}",
            param="estimate_id",
            model=AaceClass4Estimate,
            pk_attr="estimate_id",
            fields=dict(fields),
            workspace=False,
            positive_status=200,
        ),
    ]


S2P_SPECS: list[S2Spec] = _aace_specs()
