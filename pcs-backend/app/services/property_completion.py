"""P3.2 SIM-3：物性补全服务（spec V1.6 §3.3.1）。

调 CommonService.get_material(cas) 补 MW/Tc/Pc/Tb/Tm；
水（7732-18-5）走 IAPWS-IF97 精确值（CommonService 内部已实现）。

- 输入：ParsedStream（frozen dataclass；或任何含 .cas 命名属性的对象）
- 输出：effective 物性 dict {cas, mw, tc_k, pc_pa, tb_k, tm_k, source, warning?}
- 批量：complete_batch 走 asyncio.gather（CommonService 同步纯函数，亚毫秒，
  100 条 ~ 1s 远低于 spec §3.3.1 5s 预算）

下游 SIM-2/SIM-5 解析器 + SIM-7 conflict_resolver 复用本接口。
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.services.common_service import CommonService
from app.services.exceptions import PcsError


class _StreamLike(Protocol):
    """最小输入契约：含 .cas 命名属性即可（dataclass / dict 属性访问兼容）。"""

    cas: str | None


@dataclass(frozen=True)
class ParsedStream:
    """PRO/II / Excel / 手工导入的中间表示（spec V1.6 §3.2.3）。

    SIM-2 proii_parser / SIM-5 excel_parser / SIM-6 manual entry 都会构造此对象。
    字段命名稳定：下游 complete_properties / conflict_resolver 引用锁定。
    """

    tag: str
    cas: str | None = None
    name: str | None = None
    temperature_k: float | None = None
    pressure_pa: float | None = None
    phase: str | None = None  # VAPOR / LIQUID / MIXED / SOLID
    vapor_fraction: float | None = None
    mass_flow_kg_h: float | None = None
    molar_flow_kmol_h: float | None = None
    molecular_weight: float | None = None
    composition: dict[str, float] | None = None  # CAS → 摩尔分率
    vapor_composition: dict[str, float] | None = None
    liquid_composition: dict[str, float] | None = None
    zero_flow: bool = False  # PRO/II parser 标记零流量保留
    description: str | None = None
    #: 已映射到 StreamBase 的扩展性质（键为 StreamCreate 字段名，已换算 SI）
    properties: dict[str, Any] = field(default_factory=dict)
    #: 未识别/石油虚拟组分（如 NBP 馏程、C5+）；结构由各解析器约定
    pseudo_components: list[dict[str, Any]] | None = None
    #: Excel 等非 PRO/II 来源的混相标记（避免 phase=MIXED 触发 SIM-V01）
    is_mixed_phase: bool = False


# 状态点级 case_type 合法值（spec V1.6 §3.2.2）
VALID_STATE_POINT_CASE_TYPES: frozenset[str] = frozenset(
    {"NORMAL", "MIN", "MAX", "ALTERNATE"}
)


@dataclass(frozen=True)
class ParsedStatePoint:
    """状态点级中间表示（spec V1.6 §3.2.2）。

    SIM-2/SIM-5/SIM-6 解析器构造；SIM-9 冲突检测 + SIM-8 状态点 CRUD 引用。
    """

    state_point_id: str
    stream_name: str
    state_label: str
    case_type: str
    temperature_k: float | None = None
    pressure_pa: float | None = None
    phase: str | None = None
    vapor_fraction: float | None = None
    mass_flow_kg_h: float | None = None
    composition: dict[str, float] | None = None
    vapor_composition: dict[str, float] | None = None
    liquid_composition: dict[str, float] | None = None
    source_type: str | None = None
    # 来源：SIM_IMPORT / MANUAL / FLASH_CALCULATED / DEVICE_CALCULATED


def complete_properties(stream: _StreamLike) -> dict[str, Any]:
    """补全单条 stream 物性。失败不抛错（返回 None + warning）。"""
    cas = getattr(stream, "cas", None)
    if not cas or not str(cas).strip():
        return {
            "cas": cas,
            "mw": None,
            "tc_k": None,
            "pc_pa": None,
            "tb_k": None,
            "tm_k": None,
            "source": "MISSING_CAS",
            "warning": "MISSING_CAS",
        }
    try:
        mat = CommonService.get_material(cas)
    except PcsError as e:
        # 404 COMMON_MATERIAL_NOT_FOUND / 422 COMMON_MISSING_CAS / 500 COMMON_GET_FAILED
        if e.code in {"COMMON_MATERIAL_NOT_FOUND", "COMMON_MISSING_CAS"}:
            return {
                "cas": cas,
                "mw": None,
                "tc_k": None,
                "pc_pa": None,
                "tb_k": None,
                "tm_k": None,
                "source": "NOT_FOUND",
                "warning": f"COMMON_MATERIAL_NOT_FOUND: {cas}",
            }
        # 其他 PcsError 仍为系统级错误
        return {
            "cas": cas,
            "mw": None,
            "tc_k": None,
            "pc_pa": None,
            "tb_k": None,
            "tm_k": None,
            "source": "ERROR",
            "warning": f"{e.code}: {e.message}",
        }
    return mat


async def complete_properties_async(stream: _StreamLike) -> dict[str, Any]:
    """async 包装（CommonService 同步纯函数亚毫秒，包装仅为接口统一）。"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, complete_properties, stream)


async def complete_batch_async(streams: list[_StreamLike]) -> list[dict[str, Any]]:
    """异步并行补全（asyncio.gather + run_in_executor）。"""
    return await asyncio.gather(*[complete_properties_async(s) for s in streams])


def complete_batch(streams: list[_StreamLike]) -> list[dict[str, Any]]:
    """同步批量入口：跑 asyncio event loop 后关闭。

    100 条水（7732-18-5）实测 ~ 0.5s（vs spec 预算 5s）。
    """
    return asyncio.run(complete_batch_async(streams))
