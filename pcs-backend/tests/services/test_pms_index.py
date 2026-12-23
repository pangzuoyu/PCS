"""PMS 实时索引推导测试（不落库）。"""
from __future__ import annotations

from types import SimpleNamespace

from app.schemas.pms import PmsComponent, PmsPTRating, PmsSpec
from app.services.pms_index import build_pms_index


def _item(spec: PmsSpec | None, **overrides):
    data = {
        "pms_no": "U6",
        "description": None,
        "pms_class": "FALLBACK",
        "spec_json": spec.model_dump() if spec else {},
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_build_index_from_full_spec():
    spec = PmsSpec(
        class_no="U6",
        service="Steam, Condensate",
        corrosion_allowance="1.6",
        pt_rating=[
            PmsPTRating(temp="38", pressure="1.96"),
            PmsPTRating(temp="250", pressure="1.21"),
            PmsPTRating(temp="150", pressure="1.58"),
        ],
        components=[
            PmsComponent(
                group="PIPE",
                item="PIPE",
                nom_size="2–12",
                material="A106 Gr.B",
            ),
            PmsComponent(group="PIPE", item="PIPE", nom_size="1/2 – 1 1/2", material="A106 Gr.B"),
            PmsComponent(
                group="FLANGE",
                item="FLANGE",
                grade="150LB",
                type_or_thk="WN",
                face="RF",
            ),
        ],
    )
    row = build_pms_index(_item(spec, description="ignored"))
    assert row.piping_class == "U6"
    assert row.service == "Steam, Condensate"
    assert row.fluid == ["Steam", "Condensate"]
    # 最高温 250 对应压力 1.21
    assert row.design_temperature == "250"
    assert row.design_pressure == "1.21"
    assert row.flange_rating == "150LB WN RF"
    assert row.corrosion_allowance == "1.6"
    assert row.basic_material == "A106 Gr.B"
    assert row.nps == "2–12 / 1/2 – 1 1/2"


def test_fluid_splits_alternatives_and_dedupes():
    spec = PmsSpec(service="Cooling water, Chilled water，Nitrogen、Nitrogen, ")
    row = build_pms_index(_item(spec))
    assert row.fluid == ["Cooling water", "Chilled water", "Nitrogen"]
    assert row.service == "Cooling water, Chilled water，Nitrogen、Nitrogen, "


def test_index_changes_when_spec_edited():
    spec = PmsSpec(
        service="Hot oil",
        pt_rating=[PmsPTRating(temp="200", pressure="1.6")],
        components=[
            PmsComponent(group="PIPE", item="PIPE", nom_size="2", material="A106"),
            PmsComponent(group="FLANGE", item="FLANGE", grade="150LB", type_or_thk="SO", face="RF"),
        ],
    )
    before = build_pms_index(_item(spec))
    spec.pt_rating = [PmsPTRating(temp="400", pressure="3.47")]
    spec.components[0].material = "A312 TP316L"
    spec.components[0].nom_size = "6"
    spec.components[1].grade = "300LB"
    after = build_pms_index(_item(spec))
    assert before.basic_material == "A106"
    assert after.basic_material == "A312 TP316L"
    assert after.nps == "6"
    assert after.flange_rating == "300LB SO RF"
    assert (after.design_temperature, after.design_pressure) == ("400", "3.47")


def test_manual_four_field_item_falls_back():
    spec = PmsSpec()  # 手工 4 字段行：spec_json={}
    row = build_pms_index(_item(spec, description="手工描述", pms_class="CS-A", pms_no="PMS-1"))
    assert row.piping_class == "PMS-1"
    assert row.service == "手工描述"
    assert row.fluid == []
    assert row.basic_material == "CS-A"
    assert row.design_pressure == ""
    assert row.design_temperature == ""
    assert row.flange_rating == ""
    assert row.nps == ""
