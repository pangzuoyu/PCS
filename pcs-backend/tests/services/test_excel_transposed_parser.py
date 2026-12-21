"""SIM Excel 单 Sheet 转置格式解析（sample/stream test.xlsx 口径）。"""
from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook

from app.services.excel_parser import parse_excel_file
from app.services.import_service import ImportService

SAMPLE_XLSX = Path(__file__).resolve().parents[3] / "sample" / "stream test.xlsx"


def _build_transposed(path: Path, rows: list[list]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "streams"
    for row in rows:
        ws.append(row)
    wb.save(path)


def test_parse_synthetic_transposed_known_and_pseudo_components(tmp_path: Path):
    p = tmp_path / "synthetic.xlsx"
    _build_transposed(
        p,
        [
            ["Stream Name", None, "S1", "S2"],
            ["Name", None, "stream one", "stream two"],
            ["Source", None, "sim", "sim"],
            ["Phase", None, "LIQUID", "MIXED"],
            ["Temperature", "C", 25.0, 80.0],
            ["Pressure", "bar", 1.0, 10.0],
            ["Total Mass Flow", "kg/hr", 100.0, 200.0],
            ["Total Molar Flow", "kmol/hr", 5.0, 10.0],
            ["Vapor Frac", None, 0.0, 0.5],
            ["Description", None, "d1", "d2"],
            ["COMPONENT   MOL%"],
            ["Water MOL%", None, 60.0, 50.0],
            ["Ammonia MOL%", None, 40.0, 0.0],
            ["NBP 100° - 200°C MOL%", None, None, 50.0],
            ["Total", None, 100.0, 100.0],
            ["template_version", "2", None, None],
        ],
    )
    r = parse_excel_file(p)
    assert r.errors == []
    assert r.template_version == "2"
    assert len(r.streams) == 2

    known, pseudo = r.streams
    assert known.tag == "S1"
    assert known.phase == "LIQUID"
    assert known.is_mixed_phase is False
    assert known.temperature_k == pytest.approx(298.15)
    assert known.pressure_pa == pytest.approx(1.0e5)
    assert known.mass_flow_kg_h == pytest.approx(100.0)
    assert known.molar_flow_kmol_h == pytest.approx(5.0)
    assert known.vapor_fraction == pytest.approx(0.0)
    assert known.description == "d1"
    assert known.composition == {
        "7732-18-5": pytest.approx(0.6),
        "7664-41-7": pytest.approx(0.4),
    }
    assert known.pseudo_components is None

    # 含石油虚拟组分 ⇒ 按合成键纳入 composition，全部组分保留并告警
    assert pseudo.tag == "S2"
    assert pseudo.phase is None
    assert pseudo.is_mixed_phase is True
    assert pseudo.vapor_fraction == pytest.approx(0.5)
    assert pseudo.composition == {
        "7732-18-5": pytest.approx(0.5),
        "PSEUDO:NBP 100° - 200°C": pytest.approx(0.5),
    }
    assert pseudo.pseudo_components is not None
    by_name = {e["name"]: e for e in pseudo.pseudo_components}
    assert by_name["Water"]["kind"] == "KNOWN"
    assert by_name["Water"]["composition_key"] == "7732-18-5"
    assert by_name["NBP 100° - 200°C"]["kind"] == "PSEUDO"
    assert by_name["NBP 100° - 200°C"]["composition_key"] == "PSEUDO:NBP 100° - 200°C"
    assert by_name["NBP 100° - 200°C"]["mole_fraction"] == pytest.approx(0.5)
    assert any(
        "虚拟/未识别组分" in w and "已按合成键纳入" in w for w in r.warnings
    )


def test_parse_synthetic_transposed_unknown_property_warns(tmp_path: Path):
    p = tmp_path / "unknown.xlsx"
    _build_transposed(
        p,
        [
            ["Stream Name", None, "S1"],
            ["Phase", None, "VAPOR"],
            ["Temperature", "C", 50.0],
            ["Pressure", "kPa", 200.0],
            ["Total Mass Flow", "kg/hr", 10.0],
            ["ENERGY", "MW", 1.5],
            ["MYSTERY PROP", "x", 42.0],
        ],
    )
    r = parse_excel_file(p)
    assert len(r.streams) == 1
    assert r.streams[0].pressure_pa == pytest.approx(200_000.0)
    assert r.streams[0].properties["energy_flow_mw"] == pytest.approx(1.5)
    assert not any("ENERGY" in w for w in r.warnings)
    assert any("MYSTERY PROP" in w for w in r.warnings)


def test_parse_transposed_wt_only_pseudo_blocked_with_warning(tmp_path: Path):
    p = tmp_path / "wt_pseudo.xlsx"
    _build_transposed(
        p,
        [
            ["Stream Name", None, "S1"],
            ["Phase", None, "LIQUID"],
            ["COMPONENT   WT %"],
            ["Water WT%", None, 50.0],
            ["NBP 100° - 200°C WT%", None, 50.0],
            ["Total", None, 100.0],
            ["template_version", "2", None],
        ],
    )
    r = parse_excel_file(p)
    assert r.errors == []
    assert len(r.streams) == 1
    s = r.streams[0]
    assert s.composition is None
    assert s.pseudo_components
    assert any(
        "仅提供重量百分比" in w and "无法换算" in w for w in r.warnings
    )


@pytest.mark.skipif(not SAMPLE_XLSX.exists(), reason="sample/stream test.xlsx 不存在")
def test_parse_sample_transposed_full_streams():
    r = parse_excel_file(SAMPLE_XLSX)
    assert r.errors == []
    assert len(r.streams) == 109
    assert not any("未映射" in w for w in r.warnings)

    by_tag = {s.tag: s for s in r.streams}
    # 109 条均带性质，已映射字段被写入
    assert all(s.properties for s in r.streams)
    s0 = r.streams[0]
    assert s0.temperature_k == pytest.approx(323.15)
    assert s0.pressure_pa > 0
    assert s0.mass_flow_kg_h is not None
    assert s0.molar_flow_kmol_h is not None
    for field in (
        "actual_vol_flow", "liquid_specific_heat", "liquid_density",
        "enthalpy", "api_gravity", "liquid_thermal_conductivity",
        "energy_flow_mw", "enthalpy_flow_kw", "molar_density",
    ):
        assert field in s0.properties
    assert s0.properties["energy_flow_mw"] == pytest.approx(-25.64)
    assert s0.properties["enthalpy_flow_kw"] == pytest.approx(-25640.0)
    assert s0.properties["molar_density"] == pytest.approx(4.555288, rel=1e-4)

    # 纯已知组分物流：归一化摩尔分率（CAS 键）
    known = by_tag["209"]
    assert known.composition is not None
    assert sum(known.composition.values()) == pytest.approx(1.0)
    assert known.composition["1333-74-0"] == pytest.approx(0.999)

    # 含石油虚拟组分物流：合成键纳入 composition，虚拟组分元数据保留
    pseudo = by_tag["100"]
    assert pseudo.composition is not None
    assert sum(pseudo.composition.values()) == pytest.approx(1.0)
    assert pseudo.composition["PSEUDO:NBP 100° - 200°C"] == pytest.approx(
        0.37613761376137617
    )
    assert pseudo.pseudo_components
    assert any(e["kind"] == "PSEUDO" for e in pseudo.pseudo_components)
    assert next(
        e for e in pseudo.pseudo_components if e["kind"] == "PSEUDO"
    )["composition_key"].startswith("PSEUDO:")

    # 混相物流标记 is_mixed_phase，phase 置空
    assert any(s.is_mixed_phase and s.phase is None for s in r.streams)
    # MDEAmine 别名已解析为 MDEA CAS
    assert any("105-59-9" in (s.composition or {}) for s in r.streams)
    # 无组成物流有告警
    assert any("PSV1001出口" in w for w in r.warnings)


@pytest.mark.skipif(not SAMPLE_XLSX.exists(), reason="sample/stream test.xlsx 不存在")
def test_sample_preview_streams_include_mapped_properties_and_pseudo():
    preview = ImportService.preview_excel(SAMPLE_XLSX)
    assert preview["conflict_report"]["blocks"] == []
    assert len(preview["preview_streams"]) == 109
    first = preview["preview_streams"][0]
    assert first["stream_name"] == "100"
    assert first["temp"] is not None
    assert first["press"] is not None
    assert first["mass_flow"] is not None
    assert first["molar_flow"] is not None
    assert first["molecular_weight"] is not None
    assert first["liquid_density"] is not None
    assert first["energy_flow_mw"] == pytest.approx(-25.64)
    assert first["enthalpy_flow_kw"] == pytest.approx(-25640.0)
    assert first["molar_density"] is not None
    assert first["pseudo_components_json"]
    assert first["composition_json"]
    assert any(k.startswith("PSEUDO:") for k in first["composition_json"])
    assert sum(first["composition_json"].values()) == pytest.approx(1.0)
