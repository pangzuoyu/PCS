"""BEDD/BOD 多格式导入解析测试（xlsx / docx / pdf 文本层 / OCR 回退）。"""
from __future__ import annotations

import io

import pytest
from docx import Document as DocxDocument
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.services import bedd_import
from app.services.bedd_import import parse_bedd_file
from app.services.exceptions import PcsError

pytestmark = pytest.mark.asyncio


def _xlsx_bytes(rows: list[list[object]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "附件二-BEDD"
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = DocxDocument()
    for text in paragraphs:
        doc.add_paragraph(text)
    if table_rows:
        table = doc.add_table(rows=0, cols=len(table_rows[0]))
        for row in table_rows:
            cells = table.add_row().cells
            for cell, value in zip(cells, row, strict=True):
                cell.text = value
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


class TestParseXlsx:
    async def test_meteorology_and_unit_conversion(self):
        data = _xlsx_bytes(
            [
                ["1.1 气象条件", None, None],
                ["年平均气温", 25.5, "℃"],
                ["极端最高气温", 100, "℉"],
                ["年平均气压", 101.3, "kPa"],
                ["年主导风向", "NE", None],
            ]
        )
        result = parse_bedd_file(data, "sample.xlsx")
        assert result.format == "xlsx"
        met = result.proposed_document["meteorology"]
        assert met["temperature"] == 25.5
        assert met["temperature_max"] == pytest.approx(37.777778, abs=1e-4)
        assert met["pressure"] == 101.3
        assert met["wind_direction"] == "NE"

    async def test_unsupported_unit_warns_without_writing(self):
        data = _xlsx_bytes(
            [
                ["1.1 气象条件", None],
                ["极端最高气温", 40, "furlong"],
                ["年平均气温", 20, "℃"],
            ]
        )
        result = parse_bedd_file(data, "units.xlsx")
        assert result.proposed_document["meteorology"]["temperature"] == 20
        assert "temperature_max" not in result.proposed_document["meteorology"]
        assert any("单位不支持" in w["message"] for w in result.warnings)

    async def test_missing_sheet_is_422(self):
        wb = Workbook()
        wb.active.title = "other"
        wb.active.append(["nothing"])
        buf = io.BytesIO()
        wb.save(buf)
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(buf.getvalue(), "bad.xlsx")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"

    async def test_humidity_and_dry_bulb_design_fields(self):
        data = _xlsx_bytes(
            [
                ["4.2.2 湿度", None, None],
                ["年平均相对湿度", 76.7, "%"],
                ["月平均相对湿度最大值", 88, "%"],
                ["月平均相对湿度最小值", 41, "%"],
                ["Humidity of dry bulb temperature 28.6oC 80.5% (July)", None, None],
                ["Humidity of dry bulb temperature 28.6oC 75.6% (Jan)", None, None],
            ]
        )
        result = parse_bedd_file(data, "humidity.xlsx")
        met = result.proposed_document["meteorology"]
        assert met["humidity"] == 76.7
        assert met["humidity_max_monthly"] == 88
        assert met["humidity_min_monthly"] == 41
        assert met["dry_bulb_temp_summer"] == 28.6
        assert met["humidity_design_summer"] == 80.5
        assert met["dry_bulb_temp_winter"] == 28.6
        assert met["humidity_design_winter"] == 75.6

    async def test_structured_utility_streams_and_electrical_specs(self):
        data = _xlsx_bytes(
            [
                ["5.1 蒸汽 Steam", None],
                ["Service", "P Norm", "T Norm", "P Design", "T Design", "Flow"],
                ["LP Steam", "0.5 barg", "250 ℃", "1.0 MPaG", "300 ℃", "10 t/h"],
                ["5.2 仪表空气 Instrument Air", None],
                ["Service", "P Norm", "T Norm", "P Design", "T Design"],
                ["Instrument Air", "0.7 MPaG", "40 ℃", "0.9 MPaG", "60 ℃"],
                ["5.3 电气 Electrical", None],
                ["Motor 380V 3ph 3 wire 50Hz ≤160kW", None],
                ["HV Motor 10kV 3ph 3wire 50Hz TN-S above 160kW", None],
            ]
        )
        result = parse_bedd_file(data, "utilities.xlsx")
        utilities = result.proposed_document["utilities"]
        streams = utilities["utility_streams"]
        by_name = {s["name"]: s for s in streams}
        assert by_name["LP Steam"]["category"] == "STEAM"
        assert by_name["LP Steam"]["phase"] == "VAPOR"
        assert by_name["LP Steam"]["press"] == pytest.approx(0.05)
        assert by_name["LP Steam"]["temp"] == 250
        assert by_name["LP Steam"]["press_design"] == pytest.approx(1.0)
        assert by_name["LP Steam"]["mass_flow"] == 10000
        assert by_name["Instrument Air"]["category"] == "AIR"
        assert by_name["Instrument Air"]["press"] == pytest.approx(0.7)
        assert by_name["Instrument Air"]["temp"] == 40

        specs = utilities["electrical_specs"]
        assert len(specs) == 2
        first, second = specs
        assert first["load_type"] == "MOTOR"
        assert first["voltage_v"] == 380
        assert first["phases"] == 3
        assert first["wires"] == 3
        assert first["frequency_hz"] == 50
        assert first["max_power_kw"] == 160
        assert "min_power_kw" not in first
        assert second["voltage_v"] == 10000
        assert second["min_power_kw"] == 160
        assert second["earthing"] == "TN-S"

    async def test_electrical_voltage_prefers_value_cell_and_earthing_word_boundary(self):
        data = _xlsx_bytes(
            [
                ["5.3 电气 Electrical", None],
                ["10kV switchgear closing /tripping", "110 VDC Unearthed"],
                [
                    "Analyzer House Ventilation and Air Conditioner",
                    "400VAC, 3 Phase, 4 Wire, 50Hz",
                ],
            ]
        )
        result = parse_bedd_file(data, "electrical.xlsx")
        specs = result.proposed_document["utilities"]["electrical_specs"]
        assert len(specs) == 2
        switchgear, analyzer = specs
        assert switchgear["name"] == "10kV switchgear closing /tripping"
        assert switchgear["load_type"] == "SWITCHGEAR"
        assert switchgear["voltage_v"] == 110
        assert switchgear["earthing"] == "Unearthed"
        assert analyzer["load_type"] == "INSTRUMENT"
        assert analyzer["voltage_v"] == 400
        assert "earthing" not in analyzer


class TestParseDocx:
    async def test_table_fields_and_section_text(self):
        data = _docx_bytes(
            paragraphs=["Design Basis", "2.1 Site Conditions"],
            table_rows=[
                ["年平均气温", "18.5", "℃"],
                ["场地地下水深度", "3.5", "m"],
            ],
        )
        result = parse_bedd_file(data, "bod.docx")
        assert result.format == "docx"
        doc = result.proposed_document
        assert doc["meteorology"]["temperature"] == 18.5
        assert doc["hydrology_geology"]["groundwater_depth"] == 3.5

    async def test_sections_do_not_pollute_and_missing_climate_tidal_fields(self):
        doc = DocxDocument()
        doc.add_heading("Environmental and Geotechnical Data", level=1)
        doc.add_paragraph("Geotechnical report source note.")
        doc.add_heading("Geographical Position", level=2)
        doc.add_paragraph("Site is on the south bank of Hangzhou bay.")
        doc.add_heading("Meteorological and Climate", level=2)
        doc.add_paragraph("Subtropical monsoon climate.")
        doc.add_heading("Temperature", level=3)
        doc.add_paragraph("Monthly average temperature Maximum Temperature 28.5℃ (July)")
        doc.add_paragraph("Monthly average temperature Minimum Temperature 5.64℃ (January)")
        doc.add_paragraph("Average temperature in the coldest month: 0.6℃")
        doc.add_heading("Barometric Pressure", level=3)
        doc.add_paragraph("Average atmosphere pressure in summer 100.62 kPa")
        doc.add_paragraph("Average atmosphere pressure in winter 102.37 kPa")
        doc.add_heading("Wind", level=3)
        doc.add_paragraph("Monthly average Wind velocity in Summer: 3.79 m/s")
        doc.add_paragraph("Monthly average Wind velocity in Winter: 4.24 m/s")
        doc.add_paragraph("Average wind velocity of the maximum typhoon 34.3 m/s")
        doc.add_paragraph("Wind velocity (at the height of 10 m above ground)")
        doc.add_paragraph("The terrain roughness category A")
        doc.add_paragraph("Annual Prevailing Wind Direction and frequency: SSW; 10.8%")
        doc.add_paragraph("Secondary Prevailing Wind Direction: NNE, NNW, NE")
        doc.add_paragraph("Prevailing Wind Direction in summer: East-Southeast")
        doc.add_paragraph("Prevailing Wind Direction in winter: Northwest")
        doc.add_heading("Rainfall", level=3)
        doc.add_paragraph("Annual maximum rainfall (2016) 2180.8 mm")
        doc.add_paragraph("Maximum rainfall in 30 minutes 69.7 mm")
        doc.add_paragraph("Maximum rainfall in a time (time of duration 5 days) 383.9 mm")
        doc.add_paragraph("Annual average rainfall days 150 days")
        doc.add_paragraph("Maximum days of continuous rainfall 21 days")
        doc.add_paragraph("q – Rainfall intensity in liter/second/hectare")
        doc.add_heading("Snowfall", level=3)
        doc.add_paragraph("Maximum snowfall depth (recurring once in 30-year) 70 mm")
        doc.add_paragraph("Average snowfall days in recorded history 4.1 days")
        doc.add_paragraph("Maximum snowfall days in recorded history 8 days")
        doc.add_paragraph("Minimum snowfall days in recorded history 0 days")
        doc.add_paragraph("Basic Snow Load 0.30KN/m2(n=50) *")
        doc.add_paragraph("0.35KN/m2(n=100)")
        doc.add_paragraph("* 0.30KN/m2 is adopted for Static Equipment/Silo Calculation")
        doc.add_heading("Fog", level=3)
        doc.add_paragraph("Average foggy days in recorded history 33 days")
        doc.add_paragraph("Maximum foggy days in recorded history 87 days")
        doc.add_heading("Sunshine Duration", level=3)
        doc.add_paragraph("Annual Maximum sunshine duration 2023.7 hours")
        doc.add_heading("Frost", level=3)
        doc.add_paragraph("Annual average frost time 109.6 days")
        doc.add_heading("Typhoon", level=3)
        doc.add_paragraph("Typhoon narrative only.")
        doc.add_heading("Tidal Characteristic Valve (Wusong elevation)", level=2)
        doc.add_paragraph("Annual average Differential tidal level 2.03 m")
        doc.add_paragraph("Maximum Differential tidal level 3.96 m")
        doc.add_paragraph("Designed maximum tidal level (once in 100-year) 5.52 m")
        doc.add_paragraph("Annual average flood tidal duration 6.3 hours")
        doc.add_heading("Seismic", level=2)
        doc.add_paragraph(
            "The seismic fortification will be set to 7 degree. "
            "The design reference seismic acceleration is 0.10g and belongs to "
            "first group of design earthquake. Site type belongs to Ⅳ."
        )
        buf = io.BytesIO()
        doc.save(buf)
        result = parse_bedd_file(buf.getvalue(), "conditions.docx")
        met = result.proposed_document["meteorology"]
        hyd = result.proposed_document["hydrology_geology"]
        assert met["temperature_hottest_month"] == 28.5
        assert met["temperature_min_monthly"] == 5.64
        assert met["temperature_coldest_month"] == 0.6
        assert met["pressure_summer"] == 100.62
        assert met["pressure_winter"] == 102.37
        assert met["wind_summer"] == 3.79
        assert met["wind_winter"] == 4.24
        assert met["wind_typhoon_max"] == 34.3
        assert met["terrain_roughness"] == "A"
        assert "height of 10 m" in met["wind_notes"]
        assert met["wind_direction"] == "SSW"
        assert met["wind_frequency"] == 10.8
        assert met["wind_direction_secondary"] == "NNE, NNW, NE"
        assert met["rainfall_annual_max"] == 2180.8
        assert met["rainfall_30min"] == 69.7
        assert met["rainfall_5d"] == 383.9
        assert met["rainfall_days"] == 150
        assert met["rainfall_continuous_days"] == 21
        assert "q – Rainfall intensity" in met["rainfall_formula"]
        assert met["snow_depth_max"] == 70
        assert met["snow_depth_note"] == "recurring once in 30-year"
        assert met["snowfall_days_avg"] == 4.1
        assert met["snowfall_days_max"] == 8
        assert met["snowfall_days_min"] == 0
        assert met["snow_pressure"] == pytest.approx(0.30)
        assert met["snow_pressure_100"] == pytest.approx(0.35)
        assert "Static Equipment/Silo" in met["snow_load_note"]
        assert met["fog"] == 33
        assert met["fog_max"] == 87
        assert met["sunshine_max"] == 2023.7
        assert met["frost_days"] == 109.6
        assert met["typhoon"] == "Typhoon narrative only."
        assert met["climate_summary"] == "Subtropical monsoon climate."
        assert hyd["geography"].startswith("Site is on the south bank")
        # 气象/地震正文不得污染地质/潮汐文本
        assert "snowfall" not in hyd["geology"].lower()
        assert "seismic fortification" not in hyd["tidal"].lower()
        assert hyd["tidal_datum"] == "Wusong elevation"
        assert hyd["tidal_diff_avg"] == 2.03
        assert hyd["tidal_diff_max"] == 3.96
        assert hyd["tidal_design_max_100y"] == 5.52
        assert hyd["tidal_flood_duration"] == 6.3
        seismic = result.proposed_document["seismic"]
        assert seismic["intensity"] == "7 度"
        assert seismic["site_category"] == "IV"

    async def test_operation_and_electrical_narrative_fields_and_natural_gas_temp(self):
        doc = DocxDocument()
        doc.add_heading("Operation Time and Manning", level=2)
        doc.add_paragraph("The plant is expected to operate throughout the year (8760 hours/yr).")
        doc.add_paragraph(
            "Plant overall operating hours for design: 98 % x 8760 hours = 8585 hours"
        )
        doc.add_heading("Utilities", level=1)
        doc.add_paragraph("Battery limit conditions general note.")
        doc.add_heading("Electrical Power", level=2)
        doc.add_paragraph(
            "For proposed project site, two 110kV Feeds from NPETD and redistributed "
            "after 110kV substation."
        )
        doc.add_paragraph(
            "The following voltage levels shall be selected at rated frequency of 50 Hz. "
            "Equipment shall be suitable for voltages variations ranging within ±10% of "
            "rated values and frequency variations ranging within ±5% of rated values."
        )
        table = doc.add_table(rows=0, cols=2)
        for label, value in [
            ("Motors ≤ 400 kW", "690VAC, 3 Phase, 50 Hz, Earth System, (TN-S)"),
            ("10kV switchgear closing /tripping", "110 VDC Unearthed"),
        ]:
            cells = table.add_row().cells
            cells[0].text = label
            cells[1].text = value
        doc.add_heading("Natural Gas", level=2)
        gas = doc.add_table(rows=0, cols=6)
        for row in [
            ["Service", "P Norm", "T Norm", "P Design", "T Design", "Rating class"],
            ["Service", "(barg)", "(°C)", "(barg)", "(°C)", "(-)"],
            ["Natural gas Note 1", "5", "ambient", "10", "65", "150"],
            [
                "Note: Pressure of Natural Gas from NPETD can be various from 5 ~ 10 barg "
                "with a temperature range of -5°C to 10°C",
                "",
                "",
                "",
                "",
                "",
            ],
        ]:
            cells = gas.add_row().cells
            for cell, value in zip(cells, row, strict=True):
                cell.text = value
        buf = io.BytesIO()
        doc.save(buf)
        result = parse_bedd_file(buf.getvalue(), "utilities.docx")
        dc = result.proposed_document["design_criteria"]
        assert dc["annual_hours"] == 8760
        assert dc["operation_availability"] == 98
        assert dc["operation_hours"] == 8585
        utilities = result.proposed_document["utilities"]
        assert utilities["general_notes"] == "Battery limit conditions general note."
        assert utilities["electrical_supply_voltage"] == 110000
        assert utilities["electrical_frequency"] == 50
        assert utilities["electrical_voltage_variation"] == 10
        assert utilities["electrical_frequency_variation"] == 5
        specs = utilities["electrical_specs"]
        assert len(specs) == 2
        assert specs[0]["name"] == "Motors ≤ 400 kW"
        assert specs[1]["name"] == "10kV switchgear closing /tripping"
        assert specs[1]["voltage_v"] == 110
        gas_stream = next(
            s for s in utilities["utility_streams"] if s["name"] == "Natural gas"
        )
        assert gas_stream.get("temp") is None
        assert gas_stream["press"] == pytest.approx(0.5)

    async def test_design_life_detail_saved(self):
        doc = DocxDocument()
        doc.add_heading("Design Life", level=2)
        doc.add_paragraph("Spherical Tank: 25 years")
        doc.add_paragraph("Facilities Structure: 50 Years")
        buf = io.BytesIO()
        doc.save(buf)
        result = parse_bedd_file(buf.getvalue(), "life.docx")
        dc = result.proposed_document["design_criteria"]
        assert dc["design_life"] == 50
        assert "Spherical Tank: 25 years" in dc["design_life_detail"]

    async def test_unknown_file_has_no_fields_422(self):
        data = _docx_bytes(["Lorem ipsum dolor sit amet"])
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(data, "empty.docx")
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"


class TestParsePdf:
    async def test_text_layer_pdf(self):
        data = _pdf_bytes(
            [
                "1.1 Meteorology",
                "Annual average temperature: 15.2 C",
                "Extreme high temperature: 38.4 C",
                "Basic wind pressure: 0.45 kPa",
            ]
        )
        result = parse_bedd_file(data, "bedd.pdf")
        assert result.format == "pdf"
        met = result.proposed_document["meteorology"]
        assert met["temperature"] == 15.2
        assert met["temperature_max"] == 38.4
        assert met["wind_pressure"] == 0.45

    async def test_scanned_pdf_uses_ocr_fallback(self, monkeypatch):
        # 没有文本层（只有空页）→ 走 _ocr_pdf
        data = _pdf_bytes([])
        monkeypatch.setattr(
            bedd_import,
            "_ocr_pdf",
            lambda _data: ["1.1 Meteorology", "Annual average temperature: 21.5 C"],
        )
        result = parse_bedd_file(data, "scan.pdf")
        assert result.proposed_document["meteorology"]["temperature"] == 21.5

    async def test_ocr_unavailable_is_422(self, monkeypatch):
        data = _pdf_bytes([])

        def fail(_data):
            raise bedd_import._ocr_error("OCR 不可用")

        monkeypatch.setattr(bedd_import, "_ocr_pdf", fail)
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(data, "scan.pdf")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_OCR_UNAVAILABLE"


class TestValidation:
    async def test_unsupported_suffix_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"abc", "notes.txt")
        assert exc.value.code == "BEDD_IMPORT_UNSUPPORTED_FORMAT"

    async def test_empty_file_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"", "empty.xlsx")
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"

    async def test_corrupt_file_422(self):
        with pytest.raises(PcsError) as exc:
            parse_bedd_file(b"not a real xlsx", "broken.xlsx")
        assert exc.value.status == 422
        assert exc.value.code == "BEDD_IMPORT_PARSE_FAILED"
