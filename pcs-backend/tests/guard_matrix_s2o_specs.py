"""批 S2o —— PSV / Vessel calculate/results（4 条）record-scoped 规格。

## 为什么新增

将「计算成功不落库」拆成 `POST .../calculate`（只算）与 `POST .../results`
（落库）后，这两个模块此前**没有项目访问守卫**（仅角色闸）⇒ ⇒ ⇒ 审计工具判成
`role_only` 候选。补上源流项目守卫后变成 `authz` ⇒ ⇒ ⇒ 必须补种子规格，
否则 S1 台账会把它们当成未覆盖的记录级端点。

两者请求体只带 `source_stream_id`（项目从物流反查）⇒ ⇒ ⇒ 归 S2。
"""
from __future__ import annotations

from typing import Any

from tests.guard_matrix_spec import S2Spec, prepare_stream

__all__ = ["S2O_SPECS"]


def _common() -> dict[str, Any]:
    return {
        "model": None,
        "pk_attr": "stream_id",
        "fields": {},
        "body_from_pk": ("source_stream_id",),
        "guard_code": "PROJECT_NOT_FOUND",
        "prepare": prepare_stream(status="CHECKED"),
        "zero_write": "row+count",
    }


def _psv_specs() -> list[S2Spec]:
    from app.models.calc import PsvResult

    common = _common()
    common.update(
        {
            "zero_write_model": PsvResult,
            "body": {
                "relief_scenario": "FIRE",
                "scenario_params": {
                    "D_m": 1.0,
                    "H_m": 5.0,
                    "liquid_level_fraction": 0.5,
                    "environment_factor_F": 1.0,
                    "h_fg_j_per_kg": 350_000.0,
                },
                "sizing_params": {
                    "relief_mass_flow_kgs": 0.005,
                    "phase": "GAS",
                    "P_back_pa": 2_000_000.0,
                    "P_set_pa": 200_000.0,
                    "T_k": 700.0,
                    "M_kg_per_mol": 0.018,
                    "Z": 1.0,
                    "k_cp_ratio": 1.3,
                },
            },
        }
    )
    return [
        S2Spec(
            method="POST",
            path="/psv/calculate",
            param="",
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/psv/results",
            param="",
            positive_status=201,
            **common,
        ),
    ]


def _vessel_specs() -> list[S2Spec]:
    from app.models.calc import VesselResult

    common = _common()
    common.update(
        {
            "zero_write_model": VesselResult,
            "body": {
                "sizing": {
                    "vessel_type": "VERTICAL",
                    "rho_L_kg_m3": 850.0,
                    "rho_V_kg_m3": 1.2,
                    "liquid_flow_m3_s": 0.005,
                    "vapor_flow_m3_s": 0.5,
                    "residence_time_min": 5.0,
                    "K_factor_ms": 0.10,
                },
                "hydraulics": {
                    "D_m": 2.0,
                    "L_m": 5.0,
                    "h0_m": 1.0,
                    "d_orifice_m": 0.05,
                    "Cd_orifice": 0.62,
                    "Q_in_liquid_m3_s": 0.005,
                    "d_overflow_m": 0.1,
                    "h_overflow_m": 1.0,
                    "Cd_overflow": 0.62,
                    "orientation": "vertical",
                    "thermal_breathing_factor": 1.0,
                },
            },
        }
    )
    return [
        S2Spec(
            method="POST",
            path="/vessel/calculate",
            param="",
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/vessel/results",
            param="",
            positive_status=201,
            **common,
        ),
    ]


S2O_SPECS: list[S2Spec] = _psv_specs() + _vessel_specs()
