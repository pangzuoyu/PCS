"""批 4b（`TODO-026`）· `data_sheet_json` 透传容器 —— **试点 4 类**。

B4-3 人裁：先做 4~6 类试点验证模板，再铺开剩余 ⇒ 本文件钉住 4 类
（FILTRATION / COST_EST / SEP_EQUIP / VESSEL）的三层不变量：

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
    FiltrationResult,
    SepEquipResult,
    VesselResult,
)
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, Stream, Workspace
from app.schemas.data_sheet import (
    CostEstDataSheet,
    FiltrationDataSheet,
    SepEquipDataSheet,
    VesselDataSheet,
)
from app.schemas.stream import StreamCreate
from app.services.cost_est.cost_est_persist_service import (
    create_cost_est_result_direct,
)
from app.services.filtration.filtration_persist_service import (
    create_filtration_result_direct,
)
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

#: 表名 ⇒ (ORM 类, DICT 出处)
_PILOT_TABLES: dict[str, tuple[type, str]] = {
    "filtration_results": (FiltrationResult, "PCS-DICT-007 §9.1"),
    "cost_est_results": (CostEstResult, "PCS-DICT-007-SUP-014 §2.1"),
    "sep_equip_results": (SepEquipResult, "PCS-DICT-007 第八部分"),
    "vessel_results": (VesselResult, "PCS-DICT-007 第二部分 §2.2"),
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


@pytest.mark.parametrize("table", sorted(_PILOT_TABLES))
def test_orm_has_nullable_jsonb_column(table: str) -> None:
    """4 张表都有 `data_sheet_json` 列：**JSONB** ∧ **可空**（存量行 = NULL）。"""
    model = _PILOT_TABLES[table][0]
    col = inspect(model).columns["data_sheet_json"]
    assert isinstance(col.type, JSONB), f"{table}.data_sheet_json 不是 JSONB"
    assert col.nullable is True, f"{table}.data_sheet_json 必须可空"


def test_migration_covers_exactly_the_pilot_tables() -> None:
    """迁移只动这 4 张表（不多不少）。"""
    mod = _load_migration()
    assert set(mod._COMMENTS) == set(_PILOT_TABLES)


@pytest.mark.parametrize("table", sorted(_PILOT_TABLES))
def test_orm_comment_matches_migration_comment(table: str) -> None:
    """ORM 注释 == 迁移注释（**逐字**）—— `alembic check` **不比注释** ⇒ 只能手核。"""
    mod = _load_migration()
    model = _PILOT_TABLES[table][0]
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
