"""HG/T 20570.2 资料 3.1–3.8 选型规则建议 / 校验测试。"""
from __future__ import annotations

from app.services.psv.valve_selection_rules import evaluate_selection_rules
from app.services.psv.valve_validation import validate_valve_params


def _base_req(**overrides) -> dict:
    return {
        "valve_type": "SPRING_LOADED",
        "body_material": "SS316",
        "bellows_material": None,
        "medium": "GAS",
        "flange_class": "300#",
        "back_pressure_type": "BUILT_UP",
        "back_pressure_pct": 0.0,
        "superimposed_pressure_pa": 0.0,
        "set_pressure_pa": 200_000.0,
        "overpressure_pct": 21.0,
        "blowdown_fraction": None,
        "orifice_override": None,
        "inlet_size": "2 inch",
        "outlet_size": "3 inch",
        "rupture_disc_position": "NONE",
        "valve_brand": None,
        "service_note": None,
        "fluid_temperature_c": None,
        "molecular_weight": None,
        "calculated_area_m2": None,
        "relief_scenario": "FIRE",
        **overrides,
    }


def _rec_by_id(recs: list[dict], rule_id: str) -> dict:
    return next(r for r in recs if r["rule_id"] == rule_id)


def test_31_gas_micro_lift_warns():
    recs, warnings = evaluate_selection_rules(
        {"medium": "GAS", "lift_type": "MICRO_LIFT"}
    )
    rec = _rec_by_id(recs, "3.1")
    assert rec["applicable"] is True
    assert rec["required"] is True
    assert rec["satisfied"] is False
    assert rec["suggested_lift_type"] == "FULL_LIFT"
    assert any("3.1" in w for w in warnings)


def test_31_gas_without_lift_type_suggests_full_lift():
    recs, warnings = evaluate_selection_rules({"medium": "VAPOR"})
    rec = _rec_by_id(recs, "3.1")
    assert rec["satisfied"] is None
    assert rec["suggested_lift_type"] == "FULL_LIFT"
    assert not any("3.1" in w for w in warnings)


def test_32_liquid_accepts_micro_or_full_lift():
    recs, _ = evaluate_selection_rules(
        {"medium": "LIQUID", "lift_type": "MICRO_LIFT"}
    )
    rec = _rec_by_id(recs, "3.2")
    assert rec["applicable"] is True
    assert rec["satisfied"] is True


def test_33_vapor_or_air_suggests_lever_without_warning():
    recs, warnings = evaluate_selection_rules(
        {"medium": "VAPOR", "has_lever": False}
    )
    rec = _rec_by_id(recs, "3.3")
    assert rec["applicable"] is True
    assert rec["required"] is False
    assert rec["satisfied"] is False
    assert rec["suggested_has_lever"] is True
    assert not any("3.3" in w for w in warnings)

    air_recs, _ = evaluate_selection_rules(
        {"medium": "GAS", "service_note": "压缩空气", "has_lever": True}
    )
    assert _rec_by_id(air_recs, "3.3")["satisfied"] is True


def test_34_high_pressure_high_temp_gas_requires_radiator():
    recs, warnings = evaluate_selection_rules(
        {
            "medium": "GAS",
            "set_pressure_pa": 4_000_000.0,
            "fluid_temperature_c": 300.0,
            "has_radiator": False,
        }
    )
    rec = _rec_by_id(recs, "3.4")
    assert rec["applicable"] is True
    assert rec["required"] is True
    assert rec["satisfied"] is False
    assert rec["suggested_has_radiator"] is True
    assert any("3.4" in w for w in warnings)


def test_34_not_applicable_at_threshold_or_liquid():
    recs, warnings = evaluate_selection_rules(
        {
            "medium": "GAS",
            "set_pressure_pa": 3_000_000.0,
            "fluid_temperature_c": 235.0,
            "has_radiator": False,
        }
    )
    assert _rec_by_id(recs, "3.4")["applicable"] is False
    assert not any("3.4" in w for w in warnings)


def test_35_bonnet_mismatch_warns():
    recs, warnings = evaluate_selection_rules(
        {"leak_to_atmosphere_allowed": True, "bonnet_type": "CLOSED"}
    )
    rec = _rec_by_id(recs, "3.5")
    assert rec["required"] is True
    assert rec["satisfied"] is False
    assert rec["suggested_bonnet_type"] == "OPEN"
    assert any("3.5" in w for w in warnings)


def test_35_bonnet_match_satisfied():
    recs, warnings = evaluate_selection_rules(
        {"leak_to_atmosphere_allowed": False, "bonnet_type": "CLOSED"}
    )
    rec = _rec_by_id(recs, "3.5")
    assert rec["satisfied"] is True
    assert rec["suggested_bonnet_type"] == "CLOSED"
    assert not any("3.5" in w for w in warnings)


def test_36_hazardous_media_requires_bellows():
    recs, warnings = evaluate_selection_rules(
        {"valve_type": "SPRING_LOADED", "media_hazardous": True}
    )
    rec = _rec_by_id(recs, "3.6")
    assert rec["applicable"] is True
    assert rec["required"] is True
    assert rec["satisfied"] is False
    assert rec["suggested_valve_type"] == "BALANCED_BELLOWS"
    assert any("3.6" in w for w in warnings)


def test_36_hazard_service_note_trigger_and_satisfied():
    recs, warnings = evaluate_selection_rules(
        {
            "valve_type": "BALANCED_BELLOWS",
            "service_note": "含有剧毒介质",
        }
    )
    rec = _rec_by_id(recs, "3.6")
    assert rec["applicable"] is True
    assert rec["satisfied"] is True
    assert not any("3.6" in w for w in warnings)


def test_37_high_back_pressure_requires_balanced_or_pilot():
    recs, warnings = evaluate_selection_rules(
        {"valve_type": "SPRING_LOADED", "back_pressure_pct": 15.0}
    )
    rec = _rec_by_id(recs, "3.7")
    assert rec["applicable"] is True
    assert rec["required"] is True
    assert rec["satisfied"] is False
    assert rec["suggested_valve_type"] == "BALANCED_BELLOWS"
    assert any("3.7" in w for w in warnings)


def test_38_important_service_suggests_backup_and_warns_when_missing():
    recs, warnings = evaluate_selection_rules(
        {
            "important_service": True,
            "backup_valve_installed": False,
        }
    )
    rec = _rec_by_id(recs, "3.8")
    assert rec["applicable"] is True
    assert rec["required"] is False
    assert rec["satisfied"] is False
    assert rec["suggested_backup_valve"] is True
    assert any("3.8" in w for w in warnings)


def test_38_hazardous_suggests_upstream_rupture_disc():
    recs, _ = evaluate_selection_rules(
        {"media_hazardous": True, "rupture_disc_position": "NONE"}
    )
    rec = _rec_by_id(recs, "3.8")
    assert rec["applicable"] is True
    assert rec["suggested_rupture_disc_position"] == "UPSTREAM"


def test_validate_valve_params_surfaces_selection_recommendations_and_warnings():
    req = _base_req(
        valve_type="SPRING_LOADED",
        medium="GAS",
        lift_type="MICRO_LIFT",
        media_hazardous=True,
        important_service=True,
        backup_valve_installed=False,
    )
    result = validate_valve_params(req)
    assert {r["rule_id"] for r in result.selection_recommendations} == {
        "3.1",
        "3.2",
        "3.3",
        "3.4",
        "3.5",
        "3.6",
        "3.7",
        "3.8",
    }
    assert any("选型规则 3.1" in w for w in result.warnings)
    assert any("选型规则 3.6" in w for w in result.warnings)
    assert any("选型规则 3.8" in w for w in result.warnings)
