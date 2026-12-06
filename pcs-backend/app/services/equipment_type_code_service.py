"""S1-3 EquipmentTypeCodeService — 设备类型代码 seed + 查询。

Per SPEC V1.4 §3.2.1 (3) + plan brief Step 3：seed 既有 equipment_type_codes
表（公司级默认，project_id NULL）~30 codes 核心子集。

80 codes 全清单属 Sprint 1 收口后工艺工程师扩字 follow-up（记录进 TODOS.md）。

设计：
- 沿用 ToeConversionService 模式（async + idempotent seed_defaults classmethod）
- 公司级默认（project_id=None）；项目级覆写 P2+ 模板导入后启用
- 6 category: STATIC / ROTATING / PACKAGE / ELECTRICAL / INSTRUMENT / OTHER
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.equipment import EquipmentTypeCode

# 关键 codes（per brief + SPEC V1.4 §3.2.1 (3) 核心子集）
KEY_TYPE_CODES: tuple[str, ...] = (
    # ROTATING
    "P",    # Pump
    "C",    # Compressor
    "GT",   # Gas Turbine
    "M",    # Mixer
    # STATIC
    "V",    # Vessel (incl. Drum, Column)
    "T",    # Tower (Tray Column)
    "E",    # Heat Exchanger (Shell & Tube)
    "H",    # Heater (Fired Heater)
    "F",    # Filter
    "ST",   # Steam Generator / Boiler
    "CT",   # Cooling Tower
    # PACKAGE
    "A",    # Air Cooler
    # ELECTRICAL
    "X",    # Motor / Electrical
    # INSTRUMENT
    "PSV",  # Pressure Safety Valve
    "PRD",  # Pressure Relief Device
    "PVRV", # Pilot-Operated Relief Valve
    "ERV",  # Emergency Relief Valve
    # OTHER / 安全
    "FA",   # Flame Arrester
    "ARU",  # Air Recovery Unit
    "MRU",  # Material Recovery Unit
    "LOS",  # Local Operating Station
    "SOS",  # Stationary Operating Station
    "R",    # Reactor (specialized vessel)
    "S",    # Separator
)


def _seed_entry(
    type_code: str,
    equipment_description: str,
    description_cn: str,
    category: str,
    *,
    is_process_equipment: bool = True,
    is_pressure_vessel: bool = False,
) -> dict:
    """一条 seed 行（`equipment_type_codes` 的列）。

    ⚠️ **键集合固定** ⇒ ⇒ seed 表只写「值」⇒ ⇒ ⇒ 新增列时**改这里一处**
    （消费方 `seed_defaults` 用 `entry.get(...)` 读 ⇒ 缺省与显式 False 等价）。
    """
    return {
        "type_code": type_code,
        "equipment_description": equipment_description,
        "description_cn": description_cn,
        "category": category,
        "is_process_equipment": is_process_equipment,
        "is_pressure_vessel": is_pressure_vessel,
    }


def _seed_entry(
    type_code: str,
    equipment_description: str,
    description_cn: str,
    category: str,
    *,
    is_process_equipment: bool = True,
    is_pressure_vessel: bool = False,
) -> dict:
    """一条 seed 行（`equipment_type_codes` 的列）。

    ⚠️ **键集合固定** ⇒ ⇒ seed 表只写「值」⇒ ⇒ ⇒ 新增列时**改这里一处**
    （消费方 `seed_defaults` 用 `entry.get(...)` 读 ⇒ 缺省与显式 False 等价）。
    """
    return {
        "type_code": type_code,
        "equipment_description": equipment_description,
        "description_cn": description_cn,
        "category": category,
        "is_process_equipment": is_process_equipment,
        "is_pressure_vessel": is_pressure_vessel,
    }


# 完整 seed 列表（含 KEY_TYPE_CODES 全集 + 补充常用项）
SEED_TYPE_CODES: tuple[dict, ...] = (
    _seed_entry("P", "Pump", "泵", "ROTATING"),
    _seed_entry("C", "Compressor", "压缩机", "ROTATING"),
    _seed_entry("GT", "Gas Turbine", "燃气轮机", "ROTATING"),
    _seed_entry("M", "Mixer", "混合器", "ROTATING"),
    _seed_entry("V", "Vessel (Drum)", "容器（罐）", "STATIC", is_pressure_vessel=True),
    _seed_entry("T", "Tray Column", "板式塔", "STATIC", is_pressure_vessel=True),
    _seed_entry(
        "E", "Heat Exchanger (Shell & Tube)", "管壳式换热器", "STATIC", is_pressure_vessel=True,
    ),
    _seed_entry("H", "Fired Heater", "加热炉", "STATIC"),
    _seed_entry("F", "Filter", "过滤器", "STATIC"),
    _seed_entry(
        "ST", "Steam Generator / Boiler", "蒸汽发生器/锅炉", "STATIC", is_pressure_vessel=True,
    ),
    _seed_entry("CT", "Cooling Tower", "冷却塔", "STATIC"),
    _seed_entry("R", "Reactor", "反应器", "STATIC", is_pressure_vessel=True),
    _seed_entry("S", "Separator", "分离器", "STATIC", is_pressure_vessel=True),
    _seed_entry("A", "Air Cooler", "空冷器", "PACKAGE"),
    _seed_entry("OC", "Open Channel (Water Cooling)", "明渠（水冷）", "PACKAGE"),
    _seed_entry("X", "Motor / Electrical", "电机/电气", "ELECTRICAL", is_process_equipment=False),
    _seed_entry("TR", "Transformer", "变压器", "ELECTRICAL", is_process_equipment=False),
    _seed_entry(
        "PSV", "Pressure Safety Valve", "压力安全阀", "INSTRUMENT", is_process_equipment=False,
    ),
    _seed_entry(
        "PRD", "Pressure Relief Device", "压力泄放装置", "INSTRUMENT", is_process_equipment=False,
    ),
    _seed_entry(
        "PVRV",
        "Pilot-Operated Relief Valve",
        "先导式泄压阀",
        "INSTRUMENT",
        is_process_equipment=False,
    ),
    _seed_entry(
        "ERV", "Emergency Relief Valve", "紧急泄压阀", "INSTRUMENT", is_process_equipment=False,
    ),
    _seed_entry("FA", "Flame Arrester", "阻火器", "INSTRUMENT", is_process_equipment=False),
    _seed_entry("ARU", "Air Recovery Unit", "空气回收装置", "OTHER", is_process_equipment=False),
    _seed_entry(
        "MRU", "Material Recovery Unit", "物料回收装置", "OTHER", is_process_equipment=False,
    ),
    _seed_entry(
        "LOS", "Local Operating Station", "现场操作站", "OTHER", is_process_equipment=False,
    ),
    _seed_entry(
        "SOS", "Stationary Operating Station", "固定操作站", "OTHER", is_process_equipment=False,
    ),
    _seed_entry("D", "Drum", "罐", "STATIC", is_pressure_vessel=True),
    _seed_entry("B", "Blower", "鼓风机", "ROTATING"),
    _seed_entry("CV", "Control Valve", "调节阀", "INSTRUMENT", is_process_equipment=False),
    _seed_entry("TK", "Storage Tank", "储罐", "STATIC"),
    _seed_entry("STK", "Stack / Chimney", "烟囱/排气筒", "OTHER", is_process_equipment=False),
)


class EquipmentTypeCodeService:
    """设备类型代码 service（equipment_type_codes 表，复合 PK (project_id, type_code)）。

    业务：seed_defaults 幂等 seed 31 个核心 type_code（公司级默认，project_id NULL）；
    query_by_code / list_by_category 提供 read-only 查询；项目级覆写 P2+ 模板导入后
    启用（不属本 service 范围）。

    F-P1-012 fix: 数量注释对齐 — 真实 seed 31 个（KEY_TYPE_CODES 24 + 7 常用补充）
    """

    @classmethod
    async def seed_defaults(cls, session: AsyncSession) -> int:
        """幂等 seed 31 个核心 type_code（公司级默认，project_id NULL）。

        F-P1-011 fix: 由 all-or-nothing 改为 per-entry 增量（partial pre-seeding
        不阻塞剩余 type_codes seed）。

        Returns:
            新增行数（幂等：第二次返回 0；partial pre-seed → 只增 missing 项）。
        """
        existing_stmt = select(EquipmentTypeCode.type_code).where(
            EquipmentTypeCode.project_id.is_(None)
        )
        existing = set((await session.execute(existing_stmt)).scalars().all())

        new_count = 0
        for entry in SEED_TYPE_CODES:
            if entry["type_code"] in existing:
                continue  # F-P1-011 fix: 跳过已存在项
            session.add(
                EquipmentTypeCode(
                    project_id=None,  # 公司级默认
                    type_code=entry["type_code"],
                    equipment_description=entry["equipment_description"],
                    description_cn=entry.get("description_cn"),
                    category=entry["category"],
                    is_process_equipment=entry.get("is_process_equipment", True),
                    is_pressure_vessel=entry.get("is_pressure_vessel", False),
                    source="SPEC V1.4 §3.2.1 (3)",
                    status="ACTIVE",
                )
            )
            new_count += 1
        if new_count > 0:
            await session.commit()
        return new_count
