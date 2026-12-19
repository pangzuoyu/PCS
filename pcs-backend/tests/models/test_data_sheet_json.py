"""批 4b（`TODO-026`）· `data_sheet_json` 透传容器 —— **7 类 + VESSEL 4 变体**。

B4-3 人裁：先做 4~6 类试点验证模板，再铺开剩余 ⇒ 本文件钉住 **7 类**
（FILTRATION / COST_EST / SEP_EQUIP / VESSEL / RESTRICTION / CV / PUMP）
**外加 VESSEL 的 4 个变体**（§2.2 卧立 / §2.3 板式塔 / §2.4 球罐 / §2.5 反应器）
的三层不变量：

1. **契约层** —— 4 个 Pydantic 数据表模型的**顶层键集合 == DICT 清单**
   （不多不少）。真相源 = `spec/PCS-DICT-007*.md`
   （§9.1 / SUP-014 §2.1 / 第八部分 / 第二部分 §2.2）。
2. **落库层** —— 4 张结果表都有 `data_sheet_json` **JSONB nullable** 列；
   **ORM 注释与迁移注释逐字一致**（`alembic check` **不比注释** ⇒ 只能手核）。
3. **往返层** —— 4 类各落一条 ⇒ **顶层键集合 == 清单** ∧ **值逐字往返**；
   **不带**该字段 ⇒ 落库 **NULL**（默认路径零行为变化 · 存量行不编历史）。

⚠️ **服务端从不组装这列**（全仓零组装器 ⇒ 冷却塔那一列也是客户端原样透传）
⇒ ⇒ ⇒ 本文件断言的是「**客户端送什么就存什么**」
⇒ ⇒ ⇒ 叶子级建模是**延后项**
（`docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`）。
"""

from __future__ import annotations

import importlib.util
import uuid
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import inspect, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9, StreamSignStatus
from app.models.calc import (
    CostEstResult,
    CvResult,
    FiltrationResult,
    PumpResult,
    RestrictionResult,
    SepEquipResult,
    VesselResult,
)
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, Stream, Workspace
from app.schemas.data_sheet import (
    CostEstDataSheet,
    FiltrationDataSheet,
    ReactorDataSheet,
    RestrictionDataSheet,
    SepEquipDataSheet,
    SphericalTankDataSheet,
    TrayColumnDataSheet,
    TurbineDataSheet,
    ValveDataSheet,
    VesselDataSheet,
    VesselDataSheetAny,
)
from app.schemas.stream import StreamCreate
from app.services.cost_est.cost_est_persist_service import (
    create_cost_est_result_direct,
)
from app.services.cv.cv_persist import CvService
from app.services.filtration.filtration_persist_service import (
    create_filtration_result_direct,
)
from app.services.pump.pump_chain_persist import persist_pump_chain_result
from app.services.pump.pump_chain_service import (
    PumpChainInput,
    PumpChainResult,
    calc_pump_chain,
)
from app.services.restriction.restriction_persist import RestrictionService
from app.services.sep_equip import sep_equip_persist
from app.services.vessel import vessel_persist
from app.services.vessel.vessel_service import (
    VesselHydraulicsInput,
    VesselSizingInput,
)

# ---------------------------------------------------------------------------
# DICT 顶层键清单（真相源 = spec/PCS-DICT-007*.md）
# ---------------------------------------------------------------------------

_FILTRATION_KEYS = (
    "general",
    "process_conditions",
    "construction",
    "screen_mesh_table",
    "nozzles",
    "materials",
    "notes",
)
_COST_EST_KEYS = (
    "metadata",
    "cost_summary",
    "cost_categories",
    "risk_factors",
    "monte_carlo_results",
    "contingency_recommendation",
    "validation_checks",
)
_SEP_EQUIP_KEYS = (
    "equip_type",
    "dimensions",
    "efficiency_pct",
    "pressure_drop_kpa",
    "cut_diameter_micron",
    "method",
)
_VESSEL_KEYS = (
    "general",
    "process_design",
    "mechanical_design",
    "materials",
    "fabrication_inspection",
    "weights",
    "nozzles",
    "remarks",
    "sketch_ref",
)

_RESTRICTION_KEYS = (
    "general",
    "process_conditions",
    "orifice_plate",
    "meter_run",
    "options",
    "purchase",
    "notes",
)
_VALVE_KEYS = (
    "item_no",
    "tag_no",
    "application",
    "valve_type",
    "quantity",
    "fluid_media",
    "design_pressure_temp",
    "flow_rating",
    "end_connection",
    "design_code",
    "size",
    "figure_no",
    "ansi_rating",
    "seat_leakage",
    "materials",
    "constructure",
    "operation",
    "remarks",
    "data_source",
)
_TURBINE_KEYS = (
    "general",
    "operating_conditions",
    "site_utility",
    "construction",
    "impeller_shaft",
    "coupling",
    "bearings_lubrication",
    "mechanical_seal",
    "instrumentation",
    "cooling_steam_piping",
    "driver",
    "performance",
    "test_inspection",
    "materials",
    "scope_of_supply",
    "weight_contour",
    "notes",
    "field_annotations",
)
_TRAY_KEYS = (
    "general",
    "process_operating",
    "tray_operating",
    "tray_efficiency",
    "hydraulics",
    "tray_structure",
    "tray_layout",
    "internals_specs",
    "mechanical_design",
    "materials",
    "fabrication_inspection",
    "weights",
    "nozzles",
    "remarks",
    "sketch_ref",
)
_SPHERE_KEYS = (
    "general",
    "process_design",
    "fire_protection",
    "mechanical_design",
    "materials",
    "nozzles",
    "remarks",
    "sketch_ref",
)
_REACTOR_KEYS = (
    "general",
    "process_operating",
    "catalyst_beds",
    "construction",
    "safety_valve",
    "mechanical_design",
    "insulation",
    "platform",
    "remarks",
)

#: 表名 ⇒ (ORM 类, DICT 出处)
_PILOT_TABLES: dict[str, tuple[type, str]] = {
    "filtration_results": (FiltrationResult, "PCS-DICT-007 §9.1"),
    "cost_est_results": (CostEstResult, "PCS-DICT-007-SUP-014 §2.1"),
    "sep_equip_results": (SepEquipResult, "PCS-DICT-007 第八部分"),
    "vessel_results": (VesselResult, "PCS-DICT-007 第二部分 §2.2"),
}

#: 铺开批 3 张表（迁移 `p10_032`）
_ROLLOUT_TABLES: dict[str, tuple[type, str]] = {
    "restriction_results": (RestrictionResult, "PCS-DICT-007-SUP-013 §2.1"),
    "cv_results": (CvResult, "PCS-DICT-007-SUP-004 §2.1"),
    "pump_results": (PumpResult, "PCS-DICT-007-SUP-006 §2.1"),
}


# ---------------------------------------------------------------------------
# 客户端载荷（全顶层键）
# ---------------------------------------------------------------------------


def _filtration_payload() -> dict[str, Any]:
    return {
        "general": {"item_number": "F-101", "service": "过滤", "quantity_total": 2},
        "process_conditions": {"fluid_name": "水", "temperature_c": 40.0},
        "construction": {"design_temperature_c": 80.0, "shell_od_mm": 1200.0},
        "screen_mesh_table": [
            {"mesh_width_mm": 1.0, "wire_diameter_mm": 0.5, "mesh_no": 40},
        ],
        "nozzles": [{"mark": "N1", "usage": "进料", "quantity": 1}],
        "materials": {"shell": "S30408", "lining": "无"},
        "notes": ["备注 1", {"key": "value"}],
    }


def _cost_est_payload() -> dict[str, Any]:
    return {
        "metadata": {"project": "P-1", "currency": "USD", "aace_class": "Class 3"},
        "cost_summary": {"A": 100.0, "B": 20.0, "C": 5.0, "D": 1.0},
        "cost_categories": {"A": {"items": [{"name": "设备", "cost": 100.0}]}},
        "risk_factors": [{"name": "工期", "min": -0.1, "mode": 0.0, "max": 0.2}],
        "monte_carlo_results": {"iterations": 1000, "p50": 126.0},
        "contingency_recommendation": {
            "aggressive": 0.05,
            "recommended": 0.1,
            "conservative": 0.2,
        },
        "validation_checks": {"sum_check": True},
    }


def _sep_equip_payload() -> dict[str, Any]:
    return {
        "equip_type": "CYCLONE",
        "dimensions": {"diameter_mm": 500.0, "height_mm": 1200.0},
        "efficiency_pct": 92.5,
        "pressure_drop_kpa": 1.2,
        "cut_diameter_micron": 3.0,
        "method": "Lapple",
    }


def _restriction_payload() -> dict[str, Any]:
    return {
        "general": {"tag_number": "RES-101", "service": "限流", "line_size_dn": 80},
        "process_conditions": {"medium": "水", "phase": "LIQUID", "P1_kpa": 400.0},
        "orifice_plate": {"element_type": "方形孔", "bore_mm": 30.0, "beta": 0.375},
        "meter_run": {"upstream_length_d": 25.0, "downstream_length_d": 8.0},
        "options": {"straightening_vane": True},
        "purchase": {"manufacturer": "ACME", "model": "OR-30"},
        "notes": ["备注 1"],
    }


def _valve_payload() -> dict[str, Any]:
    return {
        "item_no": 1,
        "tag_no": "FCV-101",
        "application": "调节流量",
        "valve_type": "GLOBE",
        "quantity": 2,
        "fluid_media": "水",
        "design_pressure_temp": {"pressure_mpag": 1.6, "temp_c": 200.0},
        "flow_rating": "EQUAL_PERCENT",
        "end_connection": "FLANGE",
        "design_code": "ASME B16.34",
        "size": "DN80",
        "figure_no": "V-101",
        "ansi_rating": "150#",
        "seat_leakage": "CLASS_VI",
        "materials": {
            "body": "CF8M",
            "bonnet": "CF8M",
            "disc": "CF8M",
            "stem": "316",
            "seat": "PTFE",
            "packing": "GRAPHITE",
        },
        "constructure": "直通",
        "operation": "电动",
        "remarks": "备注",
        "data_source": "VENDOR",
    }


def _turbine_payload() -> dict[str, Any]:
    return {
        "general": {"equipment_no": "T-101", "service": "透平回收", "quantity": 1},
        "operating_conditions": {"sor_flow_m3_h": 100.0, "eor_flow_m3_h": 120.0},
        "site_utility": {"altitude_m": 10.0, "ambient_temp_c": 30.0},
        "construction": {"api610_type": "BB5"},
        "impeller_shaft": {"impeller": "闭式", "shaft_dia_mm": 120.0},
        "coupling": {"api671": "GCU"},
        "bearings_lubrication": {"api610": "压力润滑"},
        "mechanical_seal": {"api682": "Plan 23"},
        "instrumentation": {"api670": "振动监测"},
        "cooling_steam_piping": {"plan": "32"},
        "driver": {"motor_kw": 800.0},
        "performance": {"npshr_m": 3.0},
        "test_inspection": {"hydro_test": True},
        "materials": {"shell": "S30408"},
        "scope_of_supply": {"items": 15},
        "weight_contour": {"weight_kg": 4200.0},
        "notes": ["备注"],
        "field_annotations": {"source": "VENDOR"},
    }


def _tray_payload() -> dict[str, Any]:
    return {
        "general": {"item_number": "T-101", "service": "精馏"},
        "process_operating": {"design_pressure_kpa": 200.0, "design_temp_c": 180.0},
        "tray_operating": [{"tray_no": 1, "pressure_kpa": 150.0}],
        "tray_efficiency": {"overall": 0.72},
        "hydraulics": [{"tray_no": 1, "weeping": 0.05}],
        "tray_structure": [{"tray_no": 1, "type": "筛板"}],
        "tray_layout": {"tray_spacing_mm": 450.0},
        "internals_specs": [{"tag": "D-1", "type": "丝网除沫"}],
        "mechanical_design": {"code": "GB150"},
        "materials": {"shell": "Q245R"},
        "fabrication_inspection": {"nde": "RT 100%"},
        "weights": {"metal_kg": 1800.0},
        "nozzles": [{"mark": "N1", "dn": 80}],
        "remarks": ["备注"],
        "sketch_ref": "DWG-T-101",
    }


def _sphere_payload() -> dict[str, Any]:
    return {
        "general": {"item_number": "S-101", "service": "液氨储存"},
        "process_design": {"medium": "液氨", "design_pressure_kpa": 2500.0},
        "fire_protection": {"foam_system": True},
        "mechanical_design": {"code": "GB150"},
        "materials": {"shell": "S30408"},
        "nozzles": [{"mark": "N1", "dn": 100}],
        "remarks": ["备注"],
        "sketch_ref": "DWG-S-101",
    }


def _reactor_payload() -> dict[str, Any]:
    return {
        "general": {"item_number": "R-101", "service": "转化"},
        "process_operating": {"design_temp_c": 400.0, "design_pressure_kpa": 1800.0},
        "catalyst_beds": {"volume_m3": 12.0, "layers": 3},
        "construction": {"type": "固定床"},
        "safety_valve": {"set_pressure_mpag": 1.8},
        "mechanical_design": {"code": "GB150"},
        "insulation": {"type": "陶质纤维", "thickness_mm": 100.0},
        "platform": {"layers": 2, "total_area_m2": 36.0},
        "remarks": ["备注"],
    }


def _vessel_payload() -> dict[str, Any]:
    return {
        "general": {"item_number": "V-101", "service": "分离", "quantity": 1},
        "process_design": {"medium": "油气", "design_pressure_kpa": 600.0},
        "mechanical_design": {"code": "GB150", "vessel_class": "I"},
        "materials": {"shell": "S30408"},
        "fabrication_inspection": {"nde": "RT 100%"},
        "weights": {"metal_kg": 3200.0, "test_water_kg": 15000.0},
        "nozzles": [{"mark": "N1", "dn": 80}],
        "remarks": ["备注"],
        "sketch_ref": "DWG-V-101",
    }


# ---------------------------------------------------------------------------
# 迁移模块加载（ORM↔迁移注释逐字核对）
# ---------------------------------------------------------------------------

_BACKEND_DIR = Path(__file__).resolve().parent
while not (_BACKEND_DIR / "alembic.ini").is_file():
    parent = _BACKEND_DIR.parent
    if parent == _BACKEND_DIR:
        raise RuntimeError(
            "Could not find pcs-backend root (no alembic.ini found in any ancestor)"
        )
    _BACKEND_DIR = parent
_MIGRATION_PATH = _BACKEND_DIR / "alembic" / "versions" / "p10_031_add_data_sheet_json.py"


def _load_migration():
    spec = importlib.util.spec_from_file_location("p10_031_migration", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_MIGRATION_ROLLOUT_PATH = (
    _BACKEND_DIR / "alembic" / "versions" / "p10_032_add_data_sheet_json_batch4b.py"
)


def _load_rollout_migration():
    spec = importlib.util.spec_from_file_location(
        "p10_032_migration", _MIGRATION_ROLLOUT_PATH
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. 契约层：顶层键集合 == DICT 清单
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model", "expected_keys"),
    [
        (FiltrationDataSheet, _FILTRATION_KEYS),
        (CostEstDataSheet, _COST_EST_KEYS),
        (SepEquipDataSheet, _SEP_EQUIP_KEYS),
        (VesselDataSheet, _VESSEL_KEYS),
        (TrayColumnDataSheet, _TRAY_KEYS),
        (SphericalTankDataSheet, _SPHERE_KEYS),
        (ReactorDataSheet, _REACTOR_KEYS),
        (RestrictionDataSheet, _RESTRICTION_KEYS),
        (ValveDataSheet, _VALVE_KEYS),
        (TurbineDataSheet, _TURBINE_KEYS),
    ],
)
def test_schema_top_level_keys_match_dict_checklist(model, expected_keys) -> None:
    """契约模型的顶层键集合 == DICT 清单（**不多不少**）。"""
    assert set(model.model_fields) == set(expected_keys), (
        f"{model.__name__} 顶层键与 DICT 清单不符："
        f"多={set(model.model_fields) - set(expected_keys)} "
        f"少={set(expected_keys) - set(model.model_fields)}"
    )


@pytest.mark.parametrize(
    ("model", "payload", "expected_keys"),
    [
        (FiltrationDataSheet, _filtration_payload(), _FILTRATION_KEYS),
        (CostEstDataSheet, _cost_est_payload(), _COST_EST_KEYS),
        (SepEquipDataSheet, _sep_equip_payload(), _SEP_EQUIP_KEYS),
        (VesselDataSheet, _vessel_payload(), _VESSEL_KEYS),
        (TrayColumnDataSheet, _tray_payload(), _TRAY_KEYS),
        (SphericalTankDataSheet, _sphere_payload(), _SPHERE_KEYS),
        (ReactorDataSheet, _reactor_payload(), _REACTOR_KEYS),
        (RestrictionDataSheet, _restriction_payload(), _RESTRICTION_KEYS),
        (ValveDataSheet, _valve_payload(), _VALVE_KEYS),
        (TurbineDataSheet, _turbine_payload(), _TURBINE_KEYS),
    ],
)
def test_schema_dump_keeps_client_keys_verbatim(model, payload, expected_keys) -> None:
    """`model_dump()` = 客户端送的原样（键集合相同 + 值逐字相同）。"""
    dumped = model(**payload).model_dump()
    assert set(dumped) == set(expected_keys)
    assert dumped == payload


def test_schema_keeps_unknown_client_keys() -> None:
    """透传容器：**客户端多传的键必须原样保留**（`extra="allow"`）。

    ⚠️ 若改成 `extra="ignore"` ⇒ 落库内容变 ⇒ ⇒ ⇒ `record_hash` 变。
    """
    dumped = FiltrationDataSheet(
        general={"item_number": "F-101"},
        client_extension={"vendor": "ACME"},
    ).model_dump()
    assert dumped["client_extension"] == {"vendor": "ACME"}


def test_schema_absent_keys_stay_absent() -> None:
    """客户端**没传**的键保持「不存在」⇒ 落库 dict 不多出 `xxx: null`。

    ⇒ ⇒ ⇒ `changed_fields` 的 diff 不被 null 噪声污染。
    """
    dumped = FiltrationDataSheet(general={"item_number": "F-101"}).model_dump()
    assert set(dumped) == {"general"}
    assert "notes" not in dumped


# ---------------------------------------------------------------------------
# 2. 落库层：JSONB 可空列 + ORM↔迁移注释一致
# ---------------------------------------------------------------------------


#: 全部 7 张表（试点 4 + 铺开 3）
_ALL_TABLES: dict[str, tuple[type, str]] = {**_PILOT_TABLES, **_ROLLOUT_TABLES}


@pytest.mark.parametrize("table", sorted(_ALL_TABLES))
def test_orm_has_nullable_jsonb_column(table: str) -> None:
    """7 张表都有 `data_sheet_json` 列：**JSONB** ∧ **可空**（存量行 = NULL）。"""
    model = _ALL_TABLES[table][0]
    col = inspect(model).columns["data_sheet_json"]
    assert isinstance(col.type, JSONB), f"{table}.data_sheet_json 不是 JSONB"
    assert col.nullable is True, f"{table}.data_sheet_json 必须可空"


def test_migration_covers_exactly_the_pilot_tables() -> None:
    """迁移 `p10_031` 只动试点这 4 张表（不多不少）。"""
    mod = _load_migration()
    assert set(mod._COMMENTS) == set(_PILOT_TABLES)


def test_rollout_migration_covers_exactly_the_rollout_tables() -> None:
    """迁移 `p10_032` 只动铺开这 3 张表（不多不少）。"""
    mod = _load_rollout_migration()
    assert set(mod._COMMENTS) == set(_ROLLOUT_TABLES)


@pytest.mark.parametrize("table", sorted(_ALL_TABLES))
def test_orm_comment_matches_migration_comment(table: str) -> None:
    """ORM 注释 == 迁移注释（**逐字**）—— `alembic check` **不比注释** ⇒ 只能手核。"""
    mod = _load_migration() if table in _PILOT_TABLES else _load_rollout_migration()
    model = _ALL_TABLES[table][0]
    orm_comment = inspect(model).columns["data_sheet_json"].comment
    assert orm_comment == mod._COMMENTS[table], (
        f"{table}.data_sheet_json 的 ORM 注释与迁移注释不一致："
        f"ORM={orm_comment!r} 迁移={mod._COMMENTS[table]!r}"
    )


# ---------------------------------------------------------------------------
# 3. 往返层（DB）：4 类各一例
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_filtration_data_sheet_round_trip(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> None:
    """FILTRATION：顶层键集合 == 清单 ∧ 值逐字往返。"""
    payload = _filtration_payload()
    dumped = FiltrationDataSheet(**payload).model_dump()
    record = await create_filtration_result_direct(
        db,
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="F-DS-101",
        filter_type="RUTH_CONST_PRESSURE",
        media_type="SAND",
        area=10.0,
        cycle_time=20.0,
        pressure_drop=50000.0,
        data_sheet_json=dumped,
    )
    row = (
        await db.execute(
            select(FiltrationResult).where(
                FiltrationResult.filter_id == record.filter_id
            )
        )
    ).scalar_one()
    assert set(row.data_sheet_json) == set(_FILTRATION_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_filtration_without_data_sheet_stores_null(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> None:
    """FILTRATION：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    record = await create_filtration_result_direct(
        db,
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number="F-DS-102",
        filter_type="RUTH_CONST_PRESSURE",
        media_type="SAND",
        area=10.0,
        cycle_time=20.0,
        pressure_drop=50000.0,
    )
    row = (
        await db.execute(
            select(FiltrationResult).where(
                FiltrationResult.filter_id == record.filter_id
            )
        )
    ).scalar_one()
    assert row.data_sheet_json is None


@pytest_asyncio.fixture
async def equipment(db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID):
    """一台设备（cost_est 1:1 跟随设备 ⇒ 需要真实 equipment_list 行）。"""
    db.add(
        EquipmentTypeCode(
            project_id=project_id,
            type_code="PUMP",
            equipment_description="泵",
            category="ROTATING",
        )
    )
    eq = EquipmentList(
        project_id=project_id,
        workspace_id=workspace_id,
        equipment_type_project_id=project_id,
        type_code="PUMP",
        equipment_name="E-COST-1",
        tag_number="E-COST-1",
        source_module="PUMP",
        source_record_id=uuid.uuid4(),
        sign_status=RecordSignStatus9.DRAFT,
    )
    db.add(eq)
    await db.flush()
    return eq


@pytest.mark.asyncio
async def test_cost_est_data_sheet_round_trip(
    db: AsyncSession, equipment
) -> None:
    """COST_EST：顶层键集合 == 清单 ∧ 值逐字往返。"""
    payload = _cost_est_payload()
    dumped = CostEstDataSheet(**payload).model_dump()
    record = await create_cost_est_result_direct(
        db,
        equipment_id=equipment.equipment_id,
        estimated_cost=1000.0,
        currency="USD",
        cost_index_year=2019,
        data_sheet_json=dumped,
    )
    row = (
        await db.execute(
            select(CostEstResult).where(CostEstResult.cost_est_id == record.cost_est_id)
        )
    ).scalar_one()
    assert set(row.data_sheet_json) == set(_COST_EST_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_cost_est_without_data_sheet_stores_null(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> None:
    """COST_EST：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    db.add(
        EquipmentTypeCode(
            project_id=project_id,
            type_code="PUMP",
            equipment_description="泵",
            category="ROTATING",
        )
    )
    eq = EquipmentList(
        project_id=project_id,
        workspace_id=workspace_id,
        equipment_type_project_id=project_id,
        type_code="PUMP",
        equipment_name="E-COST-2",
        tag_number="E-COST-2",
        source_module="PUMP",
        source_record_id=uuid.uuid4(),
        sign_status=RecordSignStatus9.DRAFT,
    )
    db.add(eq)
    await db.flush()
    record = await create_cost_est_result_direct(
        db,
        equipment_id=eq.equipment_id,
        estimated_cost=1000.0,
        currency="USD",
        cost_index_year=2019,
    )
    row = (
        await db.execute(
            select(CostEstResult).where(CostEstResult.cost_est_id == record.cost_est_id)
        )
    ).scalar_one()
    assert row.data_sheet_json is None


# ---------------------------------------------------------------------------
# vessel / sep_equip：需要 CHECKED 源流（三步守卫）
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def checked_stream(db: AsyncSession) -> Stream:
    """CHECKED 状态 Stream（vessel / sep_equip 计算入口要求）。"""
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="data_sheet 测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db.add(proj)
    await db.flush()

    from app.services.stream_service import StreamService

    sp, _ = await StreamService.create(
        db,
        StreamCreate(
            project_id=proj.project_id,
            workspace_id=proj.workspace_id,
            stream_name="S-DS-101",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            temp=80.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"74-98-6": 0.3, "106-97-8": 0.7},
        ),
        actor=uuid.uuid4(),
    )
    sp.sign_status = StreamSignStatus.CHECKED
    await db.commit()
    await db.refresh(sp)
    return sp


def _sizing_input() -> VesselSizingInput:
    return VesselSizingInput(
        vessel_type="VERTICAL",
        rho_L_kg_m3=850.0,
        rho_V_kg_m3=1.2,
        liquid_flow_m3_s=0.005,
        vapor_flow_m3_s=0.5,
        residence_time_min=5.0,
        K_factor_ms=0.03,
    )


def _hydraulics_input() -> VesselHydraulicsInput:
    return VesselHydraulicsInput(
        D_m=2.0,
        L_m=5.0,
        h0_m=1.0,
        d_orifice_m=0.05,
        Cd_orifice=0.62,
        Q_in_liquid_m3_s=0.005,
        d_overflow_m=0.1,
        h_overflow_m=1.0,
        Cd_overflow=0.62,
        orientation="vertical",
        thermal_breathing_factor=1.0,
    )


def _cyclone_params() -> dict[str, Any]:
    return dict(
        D_cylinder_m=0.5,
        D_exhaust_m=0.25,
        a_inlet_m=0.2,
        b_inlet_m=0.1,
        V_in_ms=15.0,
        rho_kg_m3=1.2,
        mu_pa_s=1.8e-5,
        rho_particle_kg_m3=1100.0,
        N_effective_turns=5.0,
        method="LAPPLE",
    )


@pytest.mark.asyncio
async def test_vessel_data_sheet_round_trip(
    db: AsyncSession, checked_stream: Stream
) -> None:
    """VESSEL：顶层键集合 == 清单 ∧ 值逐字往返。"""
    payload = _vessel_payload()
    dumped = VesselDataSheet(**payload).model_dump()
    data = await vessel_persist.persist_vessel_calculate(
        db,
        source_stream_id=checked_stream.stream_id,
        sizing_input=_sizing_input(),
        hydraulics_input=_hydraulics_input(),
        data_sheet_json=dumped,
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(VesselResult).where(VesselResult.vessel_id == data["calc_id"])
        )
    ).scalar_one()
    assert set(row.data_sheet_json) == set(_VESSEL_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_vessel_without_data_sheet_stores_null(
    db: AsyncSession, checked_stream: Stream
) -> None:
    """VESSEL：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    data = await vessel_persist.persist_vessel_calculate(
        db,
        source_stream_id=checked_stream.stream_id,
        sizing_input=_sizing_input(),
        hydraulics_input=_hydraulics_input(),
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(VesselResult).where(VesselResult.vessel_id == data["calc_id"])
        )
    ).scalar_one()
    assert row.data_sheet_json is None


@pytest.mark.asyncio
async def test_sep_equip_data_sheet_round_trip(
    db: AsyncSession, checked_stream: Stream
) -> None:
    """SEP_EQUIP：顶层键集合 == 清单 ∧ 值逐字往返。"""
    payload = _sep_equip_payload()
    dumped = SepEquipDataSheet(**payload).model_dump()
    data = await sep_equip_persist.persist_sep_equip_calculate(
        db,
        source_stream_id=checked_stream.stream_id,
        device_type="CYCLONE",
        params=_cyclone_params(),
        data_sheet_json=dumped,
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(SepEquipResult).where(
                SepEquipResult.sep_equip_id == data["calc_id"]
            )
        )
    ).scalar_one()
    assert set(row.data_sheet_json) == set(_SEP_EQUIP_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_sep_equip_without_data_sheet_stores_null(
    db: AsyncSession, checked_stream: Stream
) -> None:
    """SEP_EQUIP：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    data = await sep_equip_persist.persist_sep_equip_calculate(
        db,
        source_stream_id=checked_stream.stream_id,
        device_type="CYCLONE",
        params=_cyclone_params(),
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(SepEquipResult).where(
                SepEquipResult.sep_equip_id == data["calc_id"]
            )
        )
    ).scalar_one()
    assert row.data_sheet_json is None


# ---------------------------------------------------------------------------
# 4. 铺开批（Step 7）：restriction / cv / pump + vessel 3 变体
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def checked_stream_for(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> Stream:
    """CHECKED 状态 Stream（挂在 `project_id` / `workspace_id` 名下）。

    ⚠️ 与 `checked_stream` 的区别：后者自建 Project/Workspace ⇒ ⇒ ⇒ 与
    `project_id` / `workspace_id` fixture **不是同一个项目** ⇒ ⇒ ⇒
    restriction / cv / pump 的落库行要用本 fixture（源流与结果行同项目）。
    """
    from app.services.stream_service import StreamService

    sp, _ = await StreamService.create(
        db,
        StreamCreate(
            project_id=project_id,
            workspace_id=workspace_id,
            stream_name="S-DS-201",
            case_type="NORMAL",
            data_mode="CHEMICAL",
            source_type="MANUAL",
            temp=80.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"74-98-6": 0.3, "106-97-8": 0.7},
        ),
        actor=uuid.uuid4(),
    )
    sp.sign_status = StreamSignStatus.CHECKED
    await db.commit()
    await db.refresh(sp)
    return sp


def _restriction_request(
    project_id: uuid.UUID, workspace_id: uuid.UUID, source_stream_id: uuid.UUID
) -> dict[str, Any]:
    """最小孔板工况请求体（SPEC §3.2.2.1；UUID 保持 UUID 对象 ⇒ 服务层直接取用）。"""
    return {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "source_stream_id": source_stream_id,
        "device_type": "ORIFICE",
        "fluid_phase": "LIQUID",
        "D_pipe_m": 0.1,
        "d_solved_m": 0.05,
        "Re_D": 1.0e6,
        "P1_pa": 200_000.0,
        "dP_pa": 10_000.0,
        "rho1": 1000.0,
        "stages": 1,
    }


def _cv_request(
    project_id: uuid.UUID, workspace_id: uuid.UUID, source_stream_id: uuid.UUID
) -> dict[str, Any]:
    """最小液体工况请求体（SPEC §3.2.1.1）。"""
    return {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "source_stream_id": source_stream_id,
        "fluid_phase": "LIQUID",
        "Q_m3h": 100.0,
        "P1_pa": 300_000.0,
        "P2_pa": 200_000.0,
        "T1_k": 300.0,
        "SG": 1.0,
        "dP_bar": 1.0,
        "FL": 0.9,
        "FF": 0.96,
        "Pv": 2000.0,
        "Pc": 22.0e6,
    }


_CENTRIFUGAL_POINTS = (
    (0.005, 36.0, 0.60, 1.5),
    (0.010, 35.0, 0.68, 2.0),
    (0.020, 33.0, 0.78, 2.5),
    (0.030, 30.0, 0.80, 3.2),
    (0.040, 26.0, 0.78, 4.0),
    (0.050, 21.0, 0.70, 5.0),
)


def _pump_chain_input(
    project_id: uuid.UUID, workspace_id: uuid.UUID, source_stream_id: uuid.UUID
):
    """最小 PUMP 链入参（吸入侧单段水平管 + 裕度充足系统压力）。"""
    from app.services.pipe.pipe_chain_service import (
        PipeChainInput,
        PipeSegmentInput,
    )
    from app.services.pump.curve_service import PumpCurve, PumpCurvePoint
    from app.services.pump.pump_chain_service import PumpChainInput

    curve = PumpCurve(
        pump_tag="P-DS-1001",
        pump_type="CENTRIFUGAL",
        api610_type="OH2",
        speed_rpm=2950.0,
        points=tuple(PumpCurvePoint(*p) for p in _CENTRIFUGAL_POINTS),
        rated_flow_m3_s=0.030,
        rated_head_m=30.0,
        rated_efficiency=0.80,
    )
    suction = PipeChainInput(
        project_id=project_id,
        workspace_id=workspace_id,
        source_stream_id=source_stream_id,
        tag_number="P-DS-SUC",
        segments=[
            PipeSegmentInput(
                fluid_phase="LIQUID",
                mass_flow_kg_s=30.0,
                density_kg_m3=1000.0,
                viscosity_pa_s=1.0e-3,
                pipe_diameter_m=0.10,
                pipe_roughness_m=4.6e-5,
                length_m=5.0,
                inclination_deg=0.0,
                elevation_change_m=0.0,
            )
        ],
        inlet_pressure_pa=150_000.0,
        inlet_temperature_K=298.15,
        parallel_branches=1,
    )
    return PumpChainInput(
        project_id=project_id,
        workspace_id=workspace_id,
        source_stream_id=source_stream_id,
        tag_number="P-DS-1001",
        flow_m3_s=0.030,
        head_m=30.0,
        fluid_density_kg_m3=1000.0,
        fluid_viscosity_pa_s=1.0e-3,
        pump_curve=curve,
        vapor_pressure_pa=5_000.0,
        system_pressure_pa=150_000.0,
        suction_pipe_chain=suction,
    )


@pytest.mark.asyncio
async def test_restriction_data_sheet_round_trip(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """RESTRICTION：顶层键集合 == 清单 ∧ 值逐字往返。"""
    payload = _restriction_payload()
    dumped = RestrictionDataSheet(**payload).model_dump()
    row = await RestrictionService.persist_calculate(
        db,
        source_stream_id=checked_stream_for.stream_id,
        request=_restriction_request(
            project_id, workspace_id, checked_stream_for.stream_id
        ),
        data_sheet_json=dumped,
    )
    assert set(row.data_sheet_json) == set(_RESTRICTION_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_restriction_without_data_sheet_stores_null(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """RESTRICTION：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    row = await RestrictionService.persist_calculate(
        db,
        source_stream_id=checked_stream_for.stream_id,
        request=_restriction_request(
            project_id, workspace_id, checked_stream_for.stream_id
        ),
    )
    assert row.data_sheet_json is None


@pytest.mark.asyncio
async def test_cv_data_sheet_round_trip(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """CV：顶层键集合 == 清单 ∧ 值逐字往返（**叶子精确建模**档）。"""
    payload = _valve_payload()
    dumped = ValveDataSheet(**payload).model_dump()
    row = await CvService.persist_calculate(
        db,
        source_stream_id=checked_stream_for.stream_id,
        request=_cv_request(project_id, workspace_id, checked_stream_for.stream_id),
        data_sheet_json=dumped,
    )
    assert set(row.data_sheet_json) == set(_VALVE_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_cv_without_data_sheet_stores_null(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """CV：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    row = await CvService.persist_calculate(
        db,
        source_stream_id=checked_stream_for.stream_id,
        request=_cv_request(project_id, workspace_id, checked_stream_for.stream_id),
    )
    assert row.data_sheet_json is None


@pytest.mark.asyncio
async def test_pump_data_sheet_round_trip(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """PUMP：顶层键集合 == 清单 ∧ 值逐字往返（液力透平数据表）。"""
    from app.services.pump.pump_chain_service import calc_pump_chain

    payload = _turbine_payload()
    dumped = TurbineDataSheet(**payload).model_dump()
    chain_inp = _pump_chain_input(
        project_id, workspace_id, checked_stream_for.stream_id
    )
    chain_res = calc_pump_chain(chain_inp)
    row, _ = await persist_pump_chain_result(
        db,
        chain_inp,
        chain_res,
        data_sheet_json=dumped,
    )
    assert set(row.data_sheet_json) == set(_TURBINE_KEYS)
    assert row.data_sheet_json == payload


@pytest.mark.asyncio
async def test_pump_without_data_sheet_stores_null(
    db: AsyncSession,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    checked_stream_for: Stream,
) -> None:
    """PUMP：不带该字段 ⇒ 落库 NULL（默认路径零行为变化）。"""
    from app.services.pump.pump_chain_service import calc_pump_chain

    chain_inp = _pump_chain_input(
        project_id, workspace_id, checked_stream_for.stream_id
    )
    chain_res = calc_pump_chain(chain_inp)
    row, _ = await persist_pump_chain_result(db, chain_inp, chain_res)
    assert row.data_sheet_json is None


# ---------------------------------------------------------------------------
# 5. VESSEL 4 变体（并集契约）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model", "payload", "expected_keys"),
    [
        (TrayColumnDataSheet, _tray_payload(), _TRAY_KEYS),
        (SphericalTankDataSheet, _sphere_payload(), _SPHERE_KEYS),
        (ReactorDataSheet, _reactor_payload(), _REACTOR_KEYS),
    ],
)
def test_vessel_variant_union_picks_own_branch(
    model, payload, expected_keys
) -> None:
    """并集 `VesselDataSheetAny` **smart union 选中最匹配的分支**且逐字保留。

    ⚠️ 选错分支也**不丢键**（`extra="allow"`）⇒ ⇒ ⇒ 落库内容逐字不变。
    """
    from pydantic import TypeAdapter

    adapter = TypeAdapter(VesselDataSheetAny)
    dumped = adapter.validate_python(payload).model_dump()
    assert type(adapter.validate_python(payload)).__name__ == model.__name__
    assert set(dumped) == set(expected_keys)
    assert dumped == payload


@pytest.mark.parametrize(
    ("model", "payload", "expected_keys"),
    [
        (TrayColumnDataSheet, _tray_payload(), _TRAY_KEYS),
        (SphericalTankDataSheet, _sphere_payload(), _SPHERE_KEYS),
        (ReactorDataSheet, _reactor_payload(), _REACTOR_KEYS),
    ],
)
@pytest.mark.asyncio
async def test_vessel_variant_round_trip(
    db: AsyncSession, checked_stream: Stream, model, payload, expected_keys
) -> None:
    """VESSEL 变体：落库后顶层键集合 == 清单 ∧ 值逐字往返。"""
    dumped = model(**payload).model_dump()
    data = await vessel_persist.persist_vessel_calculate(
        db,
        source_stream_id=checked_stream.stream_id,
        sizing_input=_sizing_input(),
        hydraulics_input=_hydraulics_input(),
        data_sheet_json=dumped,
        actor=uuid.uuid4(),
    )
    row = (
        await db.execute(
            select(VesselResult).where(VesselResult.vessel_id == data["calc_id"])
        )
    ).scalar_one()
    assert set(row.data_sheet_json) == set(expected_keys)
    assert row.data_sheet_json == payload
