"""**来源模块共享真相源**（2026-12-15 · 裁决实施批 C · `TODO-238`）。

## 为什么

设备表（`equipment_list`）的每一行都靠 ``source_module`` + ``source_record_id``
指回它的**来源记录**（泵/容器/换热/安全阀/调节阀/冷却塔/甘醇脱水塔/明渠）。

这张「模块 → ORM 类 + 主键列」的对应表原先**只**住在
``app/services/equip_list/source_resolver.py`` ⇒ ⇒ ⇒ CIA 引擎想按
**记录类名**反查模块（设备联动要）就**只能再抄一张表** ⇒ ⇒ ⇒ 两张表必然漂移。

⇒ ⇒ ⇒ 本模块是**唯一真相源**；``source_resolver`` 由它**派生**。

## 这张表曾经有一处错（已修）

``HEAT`` 原先写 ``id_col="heat_id"`` ⇒ 但 ``HeatResult`` 的主键是
``heat_exchanger_id``（``heat_id`` 只是 ``app/api/v1/heat.py`` 里的**路径参数名**，
不是列）⇒ ⇒ ⇒ ``get_source_record("HEAT", …)`` 抛 ``AttributeError``
⇒ ⇒ ⇒ **HEAT 设备同步一直是坏的**。

⇒ 守卫见 ``tests/services/equip_list/test_source_modules.py``（``id_col`` 必须
真在 ORM 类上 ⇒ 写错就红）。

## `auto_sync` 的依据

SPEC P7 §4.3「设备同步触发规则」+ §4.1 数据流：
PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER 参与「CHECKED 触发自动同步」；
**C-16 甘醇脱水塔（PSYCHRO）默认不自动进设备表**；OPEN_CHANNEL 不在 §4.1 数据流内
⇒ ⇒ ⇒ 两者 ``auto_sync=False``。
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.calc import (
    CoolingTowerResult,
    CvResult,
    HeatResult,
    OpenChannelResult,
    PsvResult,
    PsychroResult,
    PumpResult,
    VesselResult,
)


class UnsupportedSourceModuleError(ValueError):
    """source_module 不在 dispatcher 表内。"""


@dataclass(frozen=True)
class SourceModuleSpec:
    """一个来源模块的规格。

    Attributes:
        module: ``equipment_list.source_module`` 的取值（如 ``"PUMP"``）。
        orm_cls: 来源记录的 ORM 类。
        id_col: 该类上**真实存在**的主键列名（源记录 id 落库用的那一列）。
        auto_sync: 该模块是否参与「CHECKED 触发自动同步进设备表」。
        source_service: 写进 ``equipment_list.source_service`` 的服务名
            （如 ``"pump_service"``；命名与 ``app/services/<模块>/`` 包名一致）。
        discriminator_cols: **判别列** —— 任何一列非空 ⇒ 该行属于**专用子服务**
            ⇒ ⇒ ⇒ 写进 ``source_service`` 的值改用 ``special_source_service``。
            （VESSEL 的 C-08 sizing 与 C-07 共用一张表 ⇒ 靠 sizing 6 列区分。
            见 SPEC P7 §4.3「C-08/C-07/C-10 三个 VESSEL 子服务的设备记录共用
            TypeCode 组 D/V/T/R，由 ``source_service`` 字段区分」。）
    """

    module: str
    orm_cls: type
    id_col: str
    auto_sync: bool
    source_service: str
    discriminator_cols: tuple[str, ...] = ()
    special_source_service: str | None = None


#: 全部 8 个来源模块（唯一真相源）。
SOURCE_MODULE_SPECS: tuple[SourceModuleSpec, ...] = (
    SourceModuleSpec("PUMP", PumpResult, "pump_id", True, "pump_service"),
    SourceModuleSpec(
        "VESSEL",
        VesselResult,
        "vessel_id",
        True,
        "vessel_service",
        # C-08 两相分离器 sizing（P6-4 T2 填的 6 列）⇒ 走专用子服务名
        discriminator_cols=(
            "vmax_m_s",
            "csa_min_m2",
            "csa_actual_m2",
            "nozzle_min_id_m",
            "control_height_m",
            "residence_time_s",
        ),
        special_source_service="two_phase_separator_sizing_service",
    ),
    SourceModuleSpec(
        "HEAT", HeatResult, "heat_exchanger_id", True, "heat_service"
    ),
    SourceModuleSpec("PSV", PsvResult, "psv_id", True, "psv_service"),
    SourceModuleSpec("CV", CvResult, "cv_id", True, "cv_service"),
    SourceModuleSpec(
        "COOL_TOWER",
        CoolingTowerResult,
        "cooling_tower_id",
        True,
        "cool_tower_service",
    ),
    # C-16 甘醇脱水塔：默认**不**自动进设备表。
    SourceModuleSpec(
        "PSYCHRO", PsychroResult, "psychro_id", False, "psychro_service"
    ),
    # 不在 SPEC P7 §4.1 数据流内 ⇒ 不自动同步。
    SourceModuleSpec(
        "OPEN_CHANNEL",
        OpenChannelResult,
        "open_channel_id",
        False,
        "open_channel_service",
    ),
)

_BY_MODULE: dict[str, SourceModuleSpec] = {s.module: s for s in SOURCE_MODULE_SPECS}

_BY_RECORD_TYPE: dict[str, SourceModuleSpec] = {
    s.orm_cls.__name__: s for s in SOURCE_MODULE_SPECS
}


def get_source_spec(module: str) -> SourceModuleSpec:
    """按 ``source_module`` 取规格。

    Raises:
        UnsupportedSourceModuleError: module 不在表内。
    """
    try:
        return _BY_MODULE[module]
    except KeyError:
        raise UnsupportedSourceModuleError(
            f"source_module {module!r} not supported; "
            f"valid: {sorted(_BY_MODULE.keys())}"
        ) from None


def find_spec_by_record_type(record_type: str) -> SourceModuleSpec | None:
    """按**记录类名**反查模块（CIA 引擎按来源记录类型路由用）。

    ⚠️ **不抛异常** —— 记录类型可能压根不在 dispatcher 内（如 ``FlashResult``）
    ⇒ ⇒ ⇒ 调用方按「无对应模块」处理（传播返回 0）。
    """
    return _BY_RECORD_TYPE.get(record_type)
