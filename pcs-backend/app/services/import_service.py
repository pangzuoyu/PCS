"""P3.2 SIM-10：PRO/II + Excel 导入预览与落库服务（spec V1.6 §3.2 + §5.5）。

按 plan V1.0 落地（用户 2026-09-08 裁决）：
- preview 走 parser + ConflictResolver（不落库）
- commit 走 StreamService.create（复用 SIM-4 集成 SIM-3+SIM-7 链路）
- convergence_status: CONVERGED/WARNINGS 全量；NOT_CONVERGED/ABORTED → 标记
  unreliable=True 并 commit 仍尝试
- 临时文件：multipart 上传写入 NamedTemporaryFile，preview/commit 后清理

收敛分层（用户 2026-09-08 锁定）：
- CONVERGED / WARNINGS / NOT_SOLVED：全量入库，warnings 列在 import_warnings
- NOT_CONVERGED / ABORTED：unreliable=True 标记入库（用户需查看）
"""
from __future__ import annotations

import logging
import tempfile
import uuid
from dataclasses import replace
from datetime import UTC
from io import BytesIO
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.atmosphere import resolve_atmosphere_pa
from app.services.conflict_resolver import (
    Conflict,
    ConflictLevel,
    ConflictReport,
    ConflictResolver,
)
from app.services.excel_parser import (
    TEMPLATE_VERSION_SHEET_NAMES,
    parse_excel_file,
)
from app.services.excel_transposed_parser import PROPERTY_ROWS
from app.services.exceptions import PcsError
from app.services.phase_vocab import OUT_OF_VOCABULARY_KNOWN, normalize_phase
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA, pa_abs_to_mpag_gauge
from app.services.proii_composition import to_mole_fractions
from app.services.proii_out_import import parse_proii_out_for_import
from app.services.proii_parser import (
    ConvergenceStatus,
    parse_proii_files,
    parse_proii_out_sections,
)
from app.services.property_completion import ParsedStream
from app.services.stream_service import StreamService

logger = logging.getLogger(__name__)
# CONVERGED / WARNINGS / NOT_SOLVED 全量入库
_RELIABLE_STATUSES = frozenset(
    {
        ConvergenceStatus.CONVERGED,
        ConvergenceStatus.WARNINGS,
        ConvergenceStatus.NOT_SOLVED,
    }
)


def _phase_norm(p: str | None) -> str | None:
    """PRO/II 相态字母 → 词表内的完整词。

    V → VAPOR / L → LIQUID / S → SOLID / M → None（见下）/ **词表外 → None**。

    ## 词表外为什么也返回 None（2026-10-19，TODO-042）

    此前兜底是 `return p` —— **原样放行**。而 `StreamBase.phase` 现在是
    `StreamPhase` 枚举（此前是裸 `str`），于是一个拼错的相态
    （`SUPERHEATED` / `VAPOUR`）会被写进 DB，直到下一次 GET 的**响应校验**
    才 500：写入现场与报错现场分离，最难查的一类。

    ⇒ 与 MIXED 同一处理：不认就不落库，留给用户手工补。

    ⚠️ 代价：原始字母被丢弃，用户看不到「你的相态没认出来」。
    原值保留在 `streams.raw_phase`（见 `_phase_and_raw`）。
    """
    if not p:
        return None
    p = p.strip().upper()
    # ⚠️ **批 L（TODO-263）**：词表搬到了 `app/services/phase_vocab.py`
    # ⇒ ⇒ ⇒ 「解析层 / 落库层」共用**同一份** ⇒ ⇒ ⇒ 不再漂移
    # ⇒ ⇒ ⇒ 且**中文写法**（气相/液相/固相 · 裁决 L-D2）也在词表里。
    normalized = normalize_phase(p)
    if normalized is not None:
        return normalized
    if p in OUT_OF_VOCABULARY_KNOWN:
        # 留 None 而非 MIXED，避免 SIM-V01 BLOCK（MIXED 必填两相组成）
        return None
    # 词表外（含上面没覆盖的一切）：不落库。
    logger.warning(
        "PRO/II 相态 %r 不在 StreamPhase 词表内，已置 None 待人工补录", p,
    )
    return None


def _phase_and_raw(p: str | None) -> tuple[str | None, str | None]:
    """返回 `(phase, raw_phase)`。

    `raw_phase` 保留**原始字母**（`streams.raw_phase`，迁移 p8_011）。

    ## 为什么要留原值

    词表外的相态（`SUPERHEATED` 等）一律置 None 后，用户在界面上只看到
    「相态没填」—— 他完全不知道自己的值被丢了、为什么丢。
    有了 `raw_phase`，「没认出来」变成**可查的**：谁丢的、丢的什么，一目了然。

    ⚠️ 只在**归一失败**时填。认出来了就不填 —— 否则 `raw_phase` 会变成
    一列与 `phase` 恒等的冗余（且 `raw_phase` 没有 CHECK，正是为了能装下
    词表外的值；一旦让它装词表内的值，它就失去了「异常信号」的语义）。
    """
    norm = _phase_norm(p)
    raw = (p or "").strip().upper() or None
    if norm is None:
        # 词表外（含 MIXED / 空）—— 但 MIXED 是**已知的**合法值，
        # 它另有 `is_mixed_phase` 记录，不需要靠 raw_phase 表达「丢了」。
        return None, raw if raw not in ("M", "MIXED") else None
    return norm, None


def _is_mixed_phase_raw(p: str | None) -> bool:
    """PRO/II 原始相态是否为 MIXED（汽液混相）。

    仅在调用前对 parser 输出的 phase（M/MIXED/VAPOR/LIQUID/SOLID）生效。
    后续 _phase_norm 会把 MIXED 映射成 None，但 is_mixed_phase 持久化标记
    不变——P4 composition 抽取时按此字段精准筛选。
    """
    if not p:
        return False
    return p.strip().upper() in ("M", "MIXED")


def _k_to_c(t: float | None) -> float | None:
    """开尔文 K → 摄氏 °C（None 透传）。"""
    return None if t is None else t - 273.15


def _pa_abs_to_mpag_gauge(
    p: float | None, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA
) -> float | None:
    """**绝对压力 Pa** → **表压 MPaG**（None 透传）。

    ⚠️ 批 K（K-1）改口径：此前是 `_pa_to_kpa`（写 kPa）⇒ ⇒ ⇒ 与
    `streams.press` 的权威口径（**MPaG**，spec DICT-007-SUP-011 §4.4）**差 1000 倍**
    ⇒ ⇒ ⇒ 落库值必须是**表压 MPaG** ⇒ ⇒ ⇒ 绝对压力先减标准大气压（见
    `app/services/pressure_unit.py`）。
    """
    return None if p is None else pa_abs_to_mpag_gauge(p, atmosphere_pa=atmosphere_pa)


def _proii_lite_to_parsed(
    s: Any, composition: dict[str, float] | None = None
) -> ParsedStream:
    """_ParsedStreamLite → ParsedStream（物性补全 + 冲突检测需要 .cas 等）。

    ⚠️ **组成**（2026-11-19 · P10-C · T4 补）：此前本函数**不填** composition
    ⇒ ⇒ 导入出来的物流 `composition_json is None`
    ⇒ ⇒ **计算链的入口不收**（flash 那条路要求有组成）
    ⇒ ⇒ 「导入 ⇒ 直接算物性」这条路走不通。
    ⇒ ⇒ 现在：调用方把**已换算成摩尔分率**的 `{CAS: mol_frac}` 传进来。

    ⚠️ `.cas`（单组分 CAS）**仍留 None** —— PRO/II 的物流**没有**单组分 CAS
    ⇒ ⇒ SIM-3 仍把它转译成 MISSING_CAS → INFO 冲突（**这是对的**：多组分物流
    本来就没有「一个 CAS」）。

    MIXED 相检测由 caller 在调用前完成，结果通过 mixed_set 传至 preview。
    """
    return ParsedStream(
        tag=s.tag,
        cas=None,
        temperature_k=s.temperature_k,
        pressure_pa=s.pressure_pa,
        phase=_phase_norm(s.phase),
        mass_flow_kg_h=s.mass_flow_kg_h,
        zero_flow=s.zero_flow,
        composition=composition,
    )


#: preview 条目允许携带的扩展物性字段（StreamBase 已声明字段）。
_PREVIEW_PROPERTY_FIELDS = frozenset(
    {
        "actual_vol_flow",
        "liquid_actual_m3hr",
        "volumetric_flow",
        "vapor_normal_m3hr",
        "liquid_mass_rate",
        "liquid_fraction",
        "enthalpy",
        "energy_flow_mw",
        "enthalpy_flow_kw",
        "molar_density",
        "liquid_specific_heat",
        "vapor_cp",
        "liquid_density",
        "vapor_density",
        "liquid_std_density",
        "critical_temp",
        "critical_press",
        "api_gravity",
        "specific_gravity",
        "watson_k",
        "liquid_viscosity_dynamic",
        "vapor_viscosity",
        "liquid_surface_tension",
        "liquid_thermal_conductivity",
        "vapor_thermal_cond",
        "tvp",
        "vapor_mw",
    }
)


def _filtered_properties(s: ParsedStream) -> dict[str, Any]:
    return {
        k: v
        for k, v in (s.properties or {}).items()
        if k in _PREVIEW_PROPERTY_FIELDS and v is not None
    }


def _attach_parsed_extras(entry: dict[str, Any], s: ParsedStream) -> dict[str, Any]:
    """把 ParsedStream 的通用扩展字段挂到 preview 条目。"""
    entry["molar_flow"] = s.molar_flow_kmol_h
    entry["molecular_weight"] = s.molecular_weight
    entry["vapor_fraction"] = s.vapor_fraction
    if s.description is not None:
        entry["description"] = s.description
    if s.pseudo_components:
        entry["pseudo_components_json"] = s.pseudo_components
    entry.update(_filtered_properties(s))
    return entry


def _proii_preview_entry(
    s: ParsedStream,
    *,
    banner_version: str,
    unreliable_set: set[str],
    mixed_set: set[str],
    warnings: list[str],
    atmosphere_pa: float = STANDARD_ATMOSPHERE_PA,
) -> dict[str, Any]:
    """ParsedStream → preview_streams 条目（dict 形态，便于 commit round-trip）。

    ⚠️ `atmosphere_pa`（批 L · TODO-260）：绝对 Pa ⇒ 表压 MPaG 的基准。
    """
    entry = {
        "stream_name": s.tag,
        "case_type": "NORMAL",  # PRO/II 默认设计工况
        "data_mode": "CHEMICAL",
        "source_type": "SIM_IMPORT",
        # ⚠️ `source`（录入通道 4 值）与 `source_type`（产出方式 13 值）**成对赋值**
        #    —— PRO/II 两列都是 SIM_IMPORT（用户裁决 1a · P9B-3 T2.5）。
        "source": "SIM_IMPORT",
        # phase 归一 + 原值（词表外时留原样，phase 置 None）
        "phase": _phase_norm(s.phase),
        "raw_phase": _phase_and_raw(s.phase)[1],
        "temp": _k_to_c(s.temperature_k),
        "press": _pa_abs_to_mpag_gauge(s.pressure_pa, atmosphere_pa=atmosphere_pa),
        # ⚠️ **批 M · TODO-264**：把**当次换算用的基准**带进预览条目 ⇒ ⇒ ⇒
        # 提交时**按预览时的基准**落库 ⇒ ⇒ ⇒ 「预览与提交之间 BEDD 气压
        # 被改」⇒ ⇒ ⇒ 不会让落库值的绝对含义偏移。
        "atmosphere_pa": atmosphere_pa,
        "mass_flow": s.mass_flow_kg_h,
        # ⚠️ **组成**（P10-C · T4）：此前恒为 None ⇒ ⇒ 导入的物流进不了计算链。
        #    现在带**摩尔分率**（`{CAS: mol_frac}` · 和 = 1.0）⇒ ⇒ 送审时
        #    组成门禁（100±0.5%）能过。
        "composition_json": s.composition,
        "import_source_version": f"V{banner_version}",
        "import_original_row": None,
        "is_unreliable": s.tag in unreliable_set,
        "is_mixed_phase": s.tag in mixed_set or s.is_mixed_phase,
    }
    return _attach_parsed_extras(entry, s)


def _excel_preview_entry(
    s: ParsedStream, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA
) -> dict[str, Any]:
    """ParsedStream（Excel）→ preview_streams 条目。

    Excel 走 sheet 顺序，无 source_version；composition 已按名称规整（SIM-10
    commit 阶段才转 CAS）。is_unreliable 显式 False（Excel 无收敛概念）。
    is_mixed_phase 显式 False（Excel sheet phase 列显式 L/V/S，无 MIXED）。
    """
    phase, raw_phase = _phase_and_raw(s.phase)
    entry = {
        "stream_name": s.tag,
        "case_type": "NORMAL",
        "data_mode": "CHEMICAL",
        "source_type": "SIM_IMPORT",
        # ⚠️ Excel 行上两列**取值不同是有意的**：`source`（录入通道）写 EXCEL，
        #    `source_type`（产出方式）**仍是** SIM_IMPORT —— 既有 `source_type`
        #    词表里没有 EXCEL，本批**不扩**它（已登记为未解决问题）。
        "source": "EXCEL",
        # L/V → LIQUID/VAPOR；词表外 → None 且原值留 raw_phase
        "phase": phase,
        "raw_phase": raw_phase,
        "temp": _k_to_c(s.temperature_k),
        "press": _pa_abs_to_mpag_gauge(s.pressure_pa, atmosphere_pa=atmosphere_pa),
        # ⚠️ **批 M · TODO-264**：同 PRO/II —— 基准随条目走（提交按预览基准落库）。
        "atmosphere_pa": atmosphere_pa,
        "mass_flow": s.mass_flow_kg_h,
        "composition_json": s.composition,
        "import_source_version": None,
        "import_original_row": None,
        "is_unreliable": False,
        "is_mixed_phase": s.is_mixed_phase or _is_mixed_phase_raw(s.phase),
    }
    return _attach_parsed_extras(entry, s)


def _serialize_report(report: Any) -> dict[str, Any]:
    """ConflictReport → dict（JSON 可序列化）。"""

    def _conflict_to_dict(c: Any) -> dict[str, Any]:
        """ConflictLevel enum → value + 5 字段平铺（level/code/message/stream/unit/field）。"""
        return {
            "level": c.level.value if isinstance(c.level, ConflictLevel) else str(c.level),
            "code": c.code,
            "message": c.message,
            "stream_name": c.stream_name,
            "unit_id": c.unit_id,
            "field": c.field,
        }

    return {
        "blocks": [_conflict_to_dict(c) for c in report.blocks],
        "warnings": [_conflict_to_dict(c) for c in report.warnings],
        "infos": [_conflict_to_dict(c) for c in report.infos],
        "stats": report.stats,
    }


def _merge_reports(*reports: dict[str, Any]) -> dict[str, Any]:
    """合并多份冲突报告（blocks/warnings/infos 拼接 · stats 按合并后的桶**重算**）。

    ⚠️ **stats 不能用 `update()` 合并**（2026-12-06 · 批 C 自查）：
    两份报告的 stats 键**同名**（BLOCK/WARN/INFO/TOTAL）⇒ ⇒ ⇒ `update()` 会让
    **后一份的计数覆盖前一份的** ⇒ ⇒ ⇒ 合并后的统计**会说谎**
    （比如 PRO/II 规则没有冲突 ⇒ stats 全 0 ⇒ 看着像「整份报告零冲突」）。
    ⇒ ⇒ ⇒ 改为**按合并后的桶长度重算**。
    """
    merged: dict[str, Any] = {"blocks": [], "warnings": [], "infos": [], "stats": {}}
    for report in reports:
        for key in ("blocks", "warnings", "infos"):
            merged[key].extend(report.get(key) or [])
    merged["stats"] = {
        "BLOCK": len(merged["blocks"]),
        "WARN": len(merged["warnings"]),
        "INFO": len(merged["infos"]),
        "TOTAL": len(merged["blocks"]) + len(merged["warnings"]) + len(merged["infos"]),
    }
    return merged


def _downgrade_blocks_to_warnings(report: ConflictReport) -> tuple[ConflictReport, int]:
    """仅 .out 尽力解析：blocks 降级 WARN 并返回新报告 + 降级条数。"""
    if not report.blocks:
        return report, 0
    downgraded = [
        Conflict(
            level=ConflictLevel.WARN,
            code=c.code,
            message=c.message,
            stream_name=c.stream_name,
            unit_id=c.unit_id,
            field=c.field,
        )
        for c in report.blocks
    ]
    return (
        ConflictReport(
            blocks=[],
            warnings=[*report.warnings, *downgraded],
            infos=list(report.infos),
        ),
        len(downgraded),
    )


class ImportService:
    """PRO/II + Excel 导入预览与落库（无状态：classmethod 直调）。"""

    # =========================================================================
    # PRO/II
    # =========================================================================

    @classmethod
    def preview_proii(
        cls,
        inp_path: Path | str | None,
        out_path: Path | str,
        *,
        atmosphere_pa: float = STANDARD_ATMOSPHERE_PA,
    ) -> dict[str, Any]:
        """PRO/II .inp+.out（或仅 .out）解析 → 冲突检测 → 预览 dict。

        用户裁决（2026-12-21）：「仅 .out 也支持」——``inp_path is None`` 时走
        ``parse_proii_out_sections`` 尽力解析，缺组成/组成不可用只告警不阻断。

        ⚠️ `atmosphere_pa`（批 L · TODO-260）：绝对 Pa ⇒ 表压 MPaG 的**基准**
        ⇒ ⇒ ⇒ 缺省 = 标准大气压（向后兼容）。

        返回 dict 而非 StreamImportPreview 是为了 commit 阶段 round-trip 友好
        （含 `unreliable` 标记等扩展字段，不进 Pydantic schema）。
        """
        if inp_path is None:
            out_result = parse_proii_out_for_import(out_path)
            unreliable_set = set(out_result.unreliable_streams)
            mixed_set = {s.tag for s in out_result.streams if s.is_mixed_phase}
            warnings = list(out_result.warnings)
            report = ConflictResolver().resolve_batch(out_result.streams)
            # 仅 .out 属于「尽力解析」：数据质量类 BLOCK（如缺一次侧数据导致
            # 流量/MW 对账偏差）降级为告警，不阻断整单；真落库时 StreamService
            # 仍会逐流校验并跳过不合格流。
            report, downgraded = _downgrade_blocks_to_warnings(report)
            if downgraded:
                warnings.append(
                    f"{downgraded} 条仅 .out 数据冲突已降级为告警（不阻断整单导入；"
                    "落库时逐流再校验）"
                )
            preview_streams = [
                _proii_preview_entry(
                    p,
                    banner_version=out_result.banner_version,
                    unreliable_set=unreliable_set,
                    mixed_set=mixed_set,
                    warnings=warnings,
                    atmosphere_pa=atmosphere_pa,
                )
                for p in out_result.streams
            ]
            if out_result.convergence_status in (
                ConvergenceStatus.NOT_CONVERGED,
                ConvergenceStatus.ABORTED,
            ):
                warnings.append(
                    f"PRO/II 收敛状态 {out_result.convergence_status.value}，"
                    f"unreliable 流将入库但需人工复核"
                )
            return {
                "convergence_status": out_result.convergence_status.value,
                "unreliable_stream_names": sorted(unreliable_set),
                "warnings": warnings,
                "preview_streams": preview_streams,
                "preview_towers": (
                    [out_result.column_summary] if out_result.column_summary else []
                ),
                "conflict_report": _serialize_report(report),
            }
        result = parse_proii_files(inp_path, out_path)
        # `.inp` 只声明了部分物流（`PROPERTY STREAM` 列表）；`.out` 含运行后的
        # 全量物流摘要与物性/组成。双文件时取并集：`.out` 优先，`.inp` 补齐
        # 缺字段/仅 `.inp` 声明的物流。
        out_result = parse_proii_out_for_import(out_path)
        out_by_tag = {s.tag: s for s in out_result.streams}
        unreliable_set = set(result.unreliable_streams) | set(
            out_result.unreliable_streams
        )
        # SIM-10.2：捕获 MIXED 原始相态（在 _phase_norm 置 None 之前）
        mixed_set = {
            tag
            for tag, lite in result.streams.items()
            if _is_mixed_phase_raw(lite.phase)
        } | {s.tag for s in out_result.streams if s.is_mixed_phase}
        warnings: list[str] = []
        for w in (*result.warnings, *out_result.warnings):
            if w not in warnings:
                warnings.append(w)
        # ⚠️ **组成换算**（2026-11-19 · P10-C · T4）：`.inp` 的 COMPOSITION(M|W)
        #    是**百分数** + **基准** ⇒ ⇒ 要换成 `{CAS: 摩尔分率}` 才能落库
        #    ⇒ ⇒ 换算失败（**有组分没认出来**）⇒ ⇒ **该流的组成为空**
        #    ⇒ ⇒ 并把没认出来的组分名写进 warnings（用户看得见）。
        # `.out` 已有组成/虚拟组分元数据时不再用 `.inp` 组成覆盖。
        needed_inp_comp = {
            tag
            for tag in (result.compositions or {})
            if tag not in out_by_tag
            or (
                out_by_tag[tag].composition is None
                and not out_by_tag[tag].pseudo_components
            )
        }
        mole_by_tag: dict[str, dict[str, float]] = {}
        for tag, comp in (result.compositions or {}).items():
            if tag not in needed_inp_comp:
                continue
            mole, unresolved = to_mole_fractions(comp)
            if mole is None:
                warnings.append(
                    f"物流 {tag} 的组成未换算（未识别的组分：{', '.join(unresolved)}）"
                    f" ⇒ 该物流不带组成"
                )
                continue
            mole_by_tag[tag] = mole
        # 物性补全 + 冲突检测（复用 SIM-4 链路）
        parsed: list[ParsedStream] = []
        for s in out_result.streams:
            lite = result.streams.get(s.tag)
            updates: dict[str, Any] = {}
            if s.composition is None and not s.pseudo_components:
                comp = mole_by_tag.get(s.tag)
                if comp is not None:
                    updates["composition"] = comp
            if lite is not None:
                if s.temperature_k is None:
                    updates["temperature_k"] = lite.temperature_k
                if s.pressure_pa is None:
                    updates["pressure_pa"] = lite.pressure_pa
                if s.phase is None:
                    updates["phase"] = _phase_norm(lite.phase)
                if s.mass_flow_kg_h is None:
                    updates["mass_flow_kg_h"] = lite.mass_flow_kg_h
                if not s.zero_flow and lite.zero_flow:
                    updates["zero_flow"] = True
                if lite.tag in mixed_set:
                    updates["is_mixed_phase"] = True
            parsed.append(replace(s, **updates) if updates else s)
        for tag, lite in result.streams.items():
            if tag in out_by_tag:
                continue
            parsed.append(
                _proii_lite_to_parsed(lite, composition=mole_by_tag.get(tag))
            )
        report = ConflictResolver().resolve_batch(parsed)
        # ⚠️ 2026-12-06（TODO-035 批 C）：PRO/II 专属的 22 条规则（PR-V01~V14 +
        # PRX-V01~V08）**并入同一份 conflict_report** ⇒ 桶是 dict[str, Any]
        # ⇒ ⇒ ⇒ **零 OpenAPI 变更**。
        # ⚠️ 只接**预览**：BLOCK 级冲突在预览里**可见但不拦截**（commit 阶段
        #    仍只靠 StreamService 的 SIM_STREAM_BLOCKED ⇒ 已登记 TODO）。
        proii_conflicts = cls._resolve_proii_conflicts(inp_path, out_path, result)
        preview_streams = [
            _proii_preview_entry(
                p,
                banner_version=result.banner_version,
                unreliable_set=unreliable_set,
                mixed_set=mixed_set,
                warnings=warnings,
                atmosphere_pa=atmosphere_pa,
            )
            for p in parsed
        ]
        # 收敛分层：NOT_CONVERGED/ABORTED → 顶层 warn
        convergence_warn = ""
        if result.convergence_status in (
            ConvergenceStatus.NOT_CONVERGED,
            ConvergenceStatus.ABORTED,
        ):
            convergence_warn = (
                f"PRO/II 收敛状态 {result.convergence_status.value}，"
                f"unreliable 流将入库但需人工复核"
            )
            warnings.append(convergence_warn)
        return {
            "convergence_status": result.convergence_status.value,
            "unreliable_stream_names": sorted(unreliable_set),
            "warnings": warnings,
            "preview_streams": preview_streams,
            "preview_towers": (
                [result.column_summary]
                if result.column_summary
                else ([out_result.column_summary] if out_result.column_summary else [])
            ),
            "conflict_report": _merge_reports(
                _serialize_report(report), proii_conflicts
            ),
        }

    @classmethod
    def _resolve_proii_conflicts(
        cls,
        inp_path: Path | str,
        out_path: Path | str,
        result: object,
    ) -> dict[str, Any]:
        """跑 PRO/II 的 22 条规则 → 冲突报告 dict（失败时返回空报告）。

        ⚠️ **不让校验失败把预览整个打挂**：`.out` 解析器缺 section / 文件读不到
        ⇒ 只退化成「没有 proii 冲突」，不抛异常（预览仍可用）。
        """
        empty = {"blocks": [], "warnings": [], "infos": [], "stats": {}}
        try:
            inp_text = Path(inp_path).read_text(encoding="utf-8", errors="replace")
            out_text = Path(out_path).read_text(encoding="utf-8", errors="replace")
            out_sections = parse_proii_out_sections(out_path)
        except (OSError, ValueError) as exc:
            # ⚠️ **不让校验失败把预览整个打挂**：`.out` 解析器缺 section / 文件读不到
            # ⇒ 只退化成「没有 proii 冲突」（预览仍可用）⇒ 但**必须留下痕迹**。
            logger.warning("PRO/II 交叉校验跳过（out 解析失败）：%s", exc)
            return empty
        proii_report = ConflictResolver().resolve_proii_import(
            result,
            inp_text=inp_text,
            out_text=out_text,
            out_sections=out_sections,
        )
        return _serialize_report(proii_report)

    @classmethod
    async def _commit_preview_streams(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        workspace_id: uuid.UUID,
        preview_streams: list[dict[str, Any]],
        actor: uuid.UUID,
    ) -> tuple[list[uuid.UUID], int, int, list[str]]:
        """逐条落库预览物流：同名可编辑流覆盖更新，锁定/BLOCK/重名竞态跳过。"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from app.models.project import Stream

        committed: list[uuid.UUID] = []
        skipped = 0
        unreliable_count = 0
        warnings: list[str] = []
        # ⚠️ **批 L · TODO-260**：基准大气压**解析一次**（循环外）⇒ ⇒ ⇒
        # 批量落库**不产生 N+1 查询**（每条流都解析 = 每条流一次查询）。
        atmosphere_pa = await resolve_atmosphere_pa(db, project_id)

        names = {entry["stream_name"] for entry in preview_streams}
        existing_rows = (
            (
                await db.execute(
                    select(Stream)
                    .where(
                        Stream.project_id == project_id,
                        Stream.stream_name.in_(names),
                    )
                    .options(selectinload(Stream.state_points))
                )
            )
            .scalars()
            .all()
            if names
            else []
        )
        existing_by_name = {row.stream_name: row for row in existing_rows}
        default_sp_by_stream = {}
        for row in existing_rows:
            sp = next(
                (
                    p
                    for p in row.state_points
                    if p.case_type == "NORMAL" and p.state_label == "设计工况"
                ),
                None,
            )
            if sp is not None:
                default_sp_by_stream[row.stream_id] = sp

        def _sync_default_state_point(stream: Stream) -> bool:
            desired = StreamService.build_default_state_point(stream)
            if desired is None:
                return False
            existing_sp = default_sp_by_stream.get(stream.stream_id)
            if existing_sp is None:
                db.add(desired)
                default_sp_by_stream[stream.stream_id] = desired
            else:
                for attr in (
                    "temp",
                    "press",
                    "atmosphere_pa",
                    "phase",
                    "vapor_fraction",
                    "mass_flow",
                    "composition_json",
                    "source_type",
                ):
                    setattr(existing_sp, attr, getattr(desired, attr))
            return True

        for entry in preview_streams:
            if entry.get("is_unreliable"):
                unreliable_count += 1
            stream_name = entry["stream_name"]
            try:
                payload = _entry_to_stream_create(
                    entry,
                    project_id=project_id,
                    workspace_id=workspace_id,
                )
                # ⚠️ **批 M · TODO-264**：用**条目自带**的基准（= 预览时
                # 换算用的那个）⇒ ⇒ ⇒ 预览↔提交之间改了 BEDD 气压
                # ⇒ ⇒ ⇒ 也不会让落库值的绝对含义偏移。
                entry_atmosphere_pa = _entry_atmosphere_pa(entry, atmosphere_pa)
                existing = existing_by_name.get(stream_name)
                if existing is not None:
                    stream, _report = await StreamService.update_imported(
                        db,
                        existing,
                        payload,
                        fields=set(entry),
                        atmosphere_pa=entry_atmosphere_pa,
                    )
                else:
                    stream, _report = await StreamService.create(
                        db,
                        payload,
                        actor=actor,
                        atmosphere_pa=entry_atmosphere_pa,
                    )
                    existing_by_name[stream_name] = stream
                committed.append(stream.stream_id)
                if _sync_default_state_point(stream):
                    await db.commit()
            except PcsError as e:
                if e.code in {
                    "SIM_STREAM_BLOCKED",
                    "SIM_STREAM_DUPLICATE_NAME",
                    "SIM_STREAM_LOCKED",
                }:
                    skipped += 1
                    warnings.append(f"{stream_name}: {str(e)}")
                else:
                    raise
        return committed, skipped, unreliable_count, warnings

    @classmethod
    async def commit_proii(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        workspace_id: uuid.UUID,
        preview_streams: list[dict[str, Any]],
        actor: uuid.UUID,
        preview_towers: list[dict[str, Any]] | None = None,
        import_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """PRO/II 预览条目落库。

        - BLOCK 冲突（已在 preview 中识别）→ 跳过该流（preview 阶段已拦）
        - 同名已存在且可编辑（DRAFT/IN_APPROVAL）→ 覆盖更新导入字段
        - 同名已锁定 → 跳过（不影响其他流），warning 说明原因
        - 成功 → StreamService.create 写入
        - unreliable 流：依旧落库，但 StreamResponse.phase 标 *UNRELIABLE* 不在
          schema 内，preview 已告知用户。本期实现：unreliable 流正常入库，
          response.unreliable_count 仅计数。
        - P4 #4：preview_towers 非空时，逐条写入 sim_tower_results（SIM-16）。
          tower_uid/tower_name/num_stages/condenser/reboiler + 4 JSONB 段。
        """
        committed, skipped, unreliable_count, warnings = (
            await cls._commit_preview_streams(
                db,
                project_id=project_id,
                workspace_id=workspace_id,
                preview_streams=preview_streams,
                actor=actor,
            )
        )

        # P4 #4：sim_tower_results 落库（SIM-16 COLUMN SUMMARY）
        tower_ids: list[uuid.UUID] = []
        if preview_towers and import_id is not None:
            from app.models.sim_tower import SimTowerResult

            for tower in preview_towers:
                tower_uid = tower.get("tower_uid")
                if not tower_uid:
                    continue
                row = SimTowerResult(
                    import_id=import_id,
                    tower_uid=tower_uid,
                    tower_name=tower.get("tower_name"),
                    tower_type=tower.get("tower_type", "COLUMN"),
                    num_stages=tower.get("num_stages"),
                    condenser_type=tower.get("condenser_type"),
                    reboiler_type=tower.get("reboiler_type"),
                    feed_stages_json=tower.get("feed_stages_json", []),
                    product_streams_json=tower.get("product_streams_json", []),
                    tray_data_json=tower.get("tray_data_json", {}),
                    compositions_json=tower.get("compositions_json", {}),
                    loading_json=tower.get("loading_json", {}),
                    rating_json=tower.get("rating_json", {}),
                    is_unreliable=tower.get("is_unreliable", False),
                )
                db.add(row)
                await db.flush()
                tower_ids.append(row.tower_id)

        return {
            "committed_count": len(committed),
            "unreliable_count": unreliable_count,
            "skipped_count": skipped,
            "stream_ids": committed,
            "tower_ids": tower_ids,
            "warnings": warnings,
        }

    # =========================================================================
    # Excel
    # =========================================================================

    @classmethod
    def preview_excel(
        cls, path: Path | str, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA
    ) -> dict[str, Any]:
        """Excel 双 Sheet 解析 → 冲突检测 → 预览 dict。

        ⚠️ `atmosphere_pa`（批 L · TODO-260）：表压 kPa ⇒ 绝对 Pa / 绝对 Pa ⇒
        表压 MPaG 的**基准** ⇒ ⇒ ⇒ 缺省 = 标准大气压（向后兼容）。"""
        result = parse_excel_file(path, atmosphere_pa=atmosphere_pa)
        # 物性补全 + 冲突检测
        report = ConflictResolver().resolve_batch(result.streams)
        preview_streams = [
            _excel_preview_entry(s, atmosphere_pa=atmosphere_pa) for s in result.streams
        ]
        warnings: list[str] = list(result.warnings)
        if result.errors:
            warnings.extend([f"parser: {e}" for e in result.errors])
        return {
            "convergence_status": "N/A",  # Excel 无收敛概念
            "unreliable_stream_names": [],
            "warnings": warnings,
            "preview_streams": preview_streams,
            "conflict_report": _serialize_report(report),
            # ⚠️ **模板版本**（TODO-034）：None = 文件没标版本 ⇒ ⇒ ⇒
            # 调用方按「未标注」处理（警告但接受），**不猜**。
            "template_version": result.template_version,
        }

    @classmethod
    async def commit_excel(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        workspace_id: uuid.UUID,
        preview_streams: list[dict[str, Any]],
        actor: uuid.UUID,
    ) -> dict[str, Any]:
        """Excel 预览条目落库。逻辑与 commit_proii 同。"""
        committed, skipped, unreliable_count, warnings = (
            await cls._commit_preview_streams(
                db,
                project_id=project_id,
                workspace_id=workspace_id,
                preview_streams=preview_streams,
                actor=actor,
            )
        )
        return {
            "committed_count": len(committed),
            "unreliable_count": unreliable_count,
            "skipped_count": skipped,
            "stream_ids": committed,
            "warnings": warnings,
        }

    # =========================================================================
    # P3.x SIM-14：stateful preview（preview 阶段持久化到 sim_imports，
    # commit 阶段通过 import_id 读取并更新 status=COMMITTED）
    # D-4 闭环条件：sim_imports.import_id 在 preview 阶段生成并持久化
    # =========================================================================

    _PREVIEW_TTL_HOURS = 24  # 24h 过期（业务可调）

    @classmethod
    async def preview_proii_stateful(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        workspace_id: uuid.UUID,
        inp_path: Path | str | None,
        out_path: Path | str,
        source_file_name: str,
        actor: uuid.UUID,
    ) -> dict[str, Any]:
        """PRO/II stateful preview：解析 → 持久化到 sim_imports（status=PREVIEW）。

        返回 {"import_id": UUID, "preview": <StreamImportPreview dict>}
        客户端保留 import_id，commit 阶段传入。
        """
        from datetime import datetime, timedelta

        from app.models.sim_import import (
            SimImport,
            SimImportStatus,
            SimImportType,
        )

        # ⚠️ **批 L · TODO-260**：基准大气压取**项目 BEDD 气压**（解析一次）。
        atmosphere_pa = await resolve_atmosphere_pa(db, project_id)
        preview_dict = cls.preview_proii(
            inp_path, out_path, atmosphere_pa=atmosphere_pa
        )
        now = datetime.now(UTC)
        sim_import = SimImport(
            project_id=project_id,
            workspace_id=workspace_id,
            import_type=SimImportType.PROII,
            status=SimImportStatus.PREVIEW,
            source_file_name=source_file_name,
            convergence_status=preview_dict.get("convergence_status"),
            banner_version=(
                preview_dict.get("preview_streams", [{}])[0].get(
                    "import_source_version"
                )
                if preview_dict.get("preview_streams")
                else None
            ),
            preview_streams_json=preview_dict.get("preview_streams", []),
            preview_towers_json=preview_dict.get("preview_towers", []),
            conflict_report_json=preview_dict.get("conflict_report"),
            warnings_json=preview_dict.get("warnings", []),
            created_by=actor,
            created_at=now,
            expires_at=now + timedelta(hours=cls._PREVIEW_TTL_HOURS),
        )
        db.add(sim_import)
        await db.flush()
        return {
            "import_id": sim_import.import_id,
            "preview": preview_dict,
        }

    @classmethod
    async def commit_proii_stateful(
        cls,
        db: AsyncSession,
        *,
        import_id: uuid.UUID,
        actor: uuid.UUID,
    ) -> dict[str, Any]:
        """PRO/II stateful commit：通过 import_id 读取 sim_imports，落库 + 更新状态=COMMITTED。

        校验：
        - 存在性：import_id 必须存在
        - 状态：status=PREVIEW
        - 过期：expires_at > now（否则 410）
        """
        from datetime import datetime

        from app.models.sim_import import SimImportStatus

        model_cls = _SimImportModel()
        sim_import = await db.get(model_cls, import_id)
        if sim_import is None:
            raise PcsError(
                code="SIM_IMPORT_NOT_FOUND",
                message=f"import_id={import_id} 不存在",
                status=404,
            )
        if sim_import.status != SimImportStatus.PREVIEW:
            raise PcsError(
                code="SIM_IMPORT_INVALID_STATE",
                message=(
                    f"import_id={import_id} 当前状态 {sim_import.status.value}，"
                    f"仅 PREVIEW 状态可 commit"
                ),
                status=409,
            )
        now = datetime.now(UTC)
        # DB 返回的 DateTime(timezone=True) 在 asyncpg 驱动下可能为 offset-naive，
        # 为避免 TypeError，统一 cast 为 offset-aware 比较。
        expires_at = sim_import.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < now:
            sim_import.status = SimImportStatus.EXPIRED
            await db.flush()
            raise PcsError(
                code="SIM_IMPORT_EXPIRED",
                message=(
                    f"import_id={import_id} 已于 "
                    f"{sim_import.expires_at.isoformat()} 过期"
                ),
                status=410,
            )
        # ⚠️ **commit 拒 BLOCK**（用户裁决 D-5 · TODO-245 · 批 J）
        # ⇒ ⇒ ⇒ PRO/II 的 22 条规则（PR-V01~V14 + PRX-V01~V08）**在 commit 生效**
        # ⇒ ⇒ ⇒ 不再是「只在预览可见」（此前 BLOCK 形同虚设）。
        # ⚠️ **不能重跑规则**：`.inp`/`.out` 临时文件在 preview 之后**已删**
        # ⇒ ⇒ ⇒ 只能吃 preview 时算好并存进 `sim_imports` 的那份报告。
        # ⚠️ **闸放在状态闸之后**（404/409/410 先行）⇒ ⇒ ⇒ 既有错误码**优先**。
        blocks = (sim_import.conflict_report_json or {}).get("blocks") or []
        if blocks:
            first = blocks[0] if isinstance(blocks[0], dict) else {}
            raise PcsError(
                code="SIM_PROII_IMPORT_BLOCKED",
                message=(
                    f"import_id={import_id} 的预览报告含 {len(blocks)} 条 BLOCK 冲突"
                    f"（首个：{first.get('code')} · {first.get('message')}）"
                    f" ⇒ 请修正源文件后重新预览并导入"
                ),
                status=422,
            )
        # 复用 commit_proii 落库逻辑（preview_streams 从 sim_imports 读）
        result = await cls.commit_proii(
            db,
            project_id=sim_import.project_id,
            workspace_id=sim_import.workspace_id,
            preview_streams=sim_import.preview_streams_json,
            preview_towers=sim_import.preview_towers_json,
            import_id=sim_import.import_id,
            actor=actor,
        )
        # 更新状态 = COMMITTED
        sim_import.status = SimImportStatus.COMMITTED
        sim_import.committed_at = now
        sim_import.committed_by = actor
        await db.flush()
        result["import_id"] = import_id
        return result

    @classmethod
    async def preview_excel_stateful(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        workspace_id: uuid.UUID,
        path: Path | str,
        source_file_name: str,
        actor: uuid.UUID,
    ) -> dict[str, Any]:
        """Excel stateful preview：解析 → 持久化到 sim_imports（status=PREVIEW）。"""
        from datetime import datetime, timedelta

        from app.models.sim_import import (
            SimImport,
            SimImportStatus,
            SimImportType,
        )

        # ⚠️ **批 L · TODO-260**：基准大气压取**项目 BEDD 气压**（解析一次）。
        atmosphere_pa = await resolve_atmosphere_pa(db, project_id)
        preview_dict = cls.preview_excel(path, atmosphere_pa=atmosphere_pa)
        template_version = preview_dict.get("template_version")
        # ⚠️ **版本校验**（TODO-034）：
        #   ① 有版本且 ≠ 当前常量 ⇒ **拒绝**（422）
        #   ② 无版本 ⇒ **警告但接受**（存量文件没有版本 sheet）
        # ⚠️ **必须字面量 `raise PcsError(...)`** ⇒ `meta_service._scan_error_codes()`
        #    只认 `ast.Name id == "PcsError"` ⇒ 用别名/工厂函数会**静默漏注册**。
        if (
            template_version
            and template_version not in SUPPORTED_STREAM_TEMPLATE_VERSIONS
        ):
            raise PcsError(
                code="SIM_TEMPLATE_VERSION_MISMATCH",
                message=(
                    f"模板版本不兼容：文件版本 {template_version}，"
                    f"当前支持 {STREAM_TEMPLATE_VERSION}"
                    f"（兼容 {', '.join(sorted(SUPPORTED_STREAM_TEMPLATE_VERSIONS))}）"
                ),
                status=422,
            )
        if not template_version:
            preview_dict.setdefault("warnings", []).append(
                "未标注模板版本（缺「模板信息」sheet）⇒ 按 v0 处理"
            )
        now = datetime.now(UTC)
        sim_import = SimImport(
            project_id=project_id,
            workspace_id=workspace_id,
            import_type=SimImportType.EXCEL,
            status=SimImportStatus.PREVIEW,
            source_file_name=source_file_name,
            convergence_status=preview_dict.get("convergence_status"),
            banner_version=None,
            preview_streams_json=preview_dict.get("preview_streams", []),
            conflict_report_json=preview_dict.get("conflict_report"),
            warnings_json=preview_dict.get("warnings", []),
            # ⚠️ **落库**（TODO-034）：版本进 `sim_imports` ⇒ ⇒ ⇒ **可审计**
            # （「这条导入当时用的是哪版模板」⇒ 事后能查）
            template_version=template_version,
            created_by=actor,
            created_at=now,
            expires_at=now + timedelta(hours=cls._PREVIEW_TTL_HOURS),
        )
        db.add(sim_import)
        await db.flush()
        return {
            "import_id": sim_import.import_id,
            "preview": preview_dict,
        }

    @classmethod
    async def commit_excel_stateful(
        cls,
        db: AsyncSession,
        *,
        import_id: uuid.UUID,
        actor: uuid.UUID,
    ) -> dict[str, Any]:
        """Excel stateful commit：通过 import_id 读取 sim_imports，落库 + 更新状态=COMMITTED。"""
        from datetime import datetime

        from app.models.sim_import import SimImportStatus

        sim_import = await db.get(_SimImportModel(), import_id)
        if sim_import is None:
            raise PcsError(
                code="SIM_IMPORT_NOT_FOUND",
                message=f"import_id={import_id} 不存在",
                status=404,
            )
        if sim_import.status != SimImportStatus.PREVIEW:
            raise PcsError(
                code="SIM_IMPORT_INVALID_STATE",
                message=(
                    f"import_id={import_id} 当前状态 {sim_import.status.value}，"
                    f"仅 PREVIEW 状态可 commit"
                ),
                status=409,
            )
        now = datetime.now(UTC)
        # DB 返回的 DateTime(timezone=True) 在 asyncpg 驱动下可能为 offset-naive，
        # 为避免 TypeError，统一 cast 为 offset-aware 比较。
        expires_at = sim_import.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < now:
            sim_import.status = SimImportStatus.EXPIRED
            await db.flush()
            raise PcsError(
                code="SIM_IMPORT_EXPIRED",
                message=(
                    f"import_id={import_id} 已于 "
                    f"{sim_import.expires_at.isoformat()} 过期"
                ),
                status=410,
            )
        # ⚠️ **commit 拒 BLOCK**（用户裁决 K-D2 · 批 K · K-3）
        # ⇒ ⇒ ⇒ **外推 D-5**（此前只裁 PRO/II）⇒ ⇒ ⇒ Excel 路径的 BLOCK 冲突
        # ⇒ ⇒ ⇒ 也在 commit 生效（此前只是「预览可见」⇒ 整单照导）。
        # ⚠️ **闸放在状态闸之后**（404/409/410 先行）⇒ ⇒ ⇒ 既有错误码**优先**
        #    （与 PRO/II 闸同一条规则，见 `docs/solutions/workflow-patterns/
        #    commit-gate-must-read-preview-stored-report.md`）。
        # ⚠️ **不能重跑规则**（源文件在 preview 之后已删）⇒ ⇒ ⇒ 吃 preview
        #    时算好并存进 `sim_imports.conflict_report_json` 的那份报告。
        blocks = (sim_import.conflict_report_json or {}).get("blocks") or []
        if blocks:
            first = blocks[0] if isinstance(blocks[0], dict) else {}
            raise PcsError(
                code="SIM_IMPORT_BLOCKED",
                message=(
                    f"import_id={import_id} 的预览报告含 {len(blocks)} 条 BLOCK 冲突"
                    f"（首个：{first.get('code')} · {first.get('message')}）"
                    f" ⇒ 请修正源文件后重新预览并导入"
                ),
                status=422,
            )
        result = await cls.commit_excel(
            db,
            project_id=sim_import.project_id,
            workspace_id=sim_import.workspace_id,
            preview_streams=sim_import.preview_streams_json,
            actor=actor,
        )
        sim_import.status = SimImportStatus.COMMITTED
        sim_import.committed_at = now
        sim_import.committed_by = actor
        await db.flush()
        result["import_id"] = import_id
        return result


def _SimImportModel():
    """延迟 import 避免循环引用。"""
    from app.models.sim_import import SimImport

    return SimImport


def _entry_to_stream_create(
    entry: dict[str, Any],
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> Any:
    """preview_streams entry → StreamCreate（Pydantic 校验入口）。

    preview_streams 当前所有字段都是 schema-valid（is_unreliable 已纳入
    StreamBase），无需过滤。如未来加 preview 私有字段（已转换不可逆的中间
    数据），在此处排除。

    ⚠️ **批 M · TODO-264**：`atmosphere_pa` 是**预览私有字段**（基准快照）
    ⇒ ⇒ ⇒ 在此**排除**（它不进 `StreamCreate` ⇒ ⇒ ⇒ 由 commit 路径
    单独取出来当落库基准）。
    """
    from app.schemas.stream import StreamCreate  # 延迟 import 避免循环

    payload = {k: v for k, v in entry.items() if k != "atmosphere_pa"}
    return StreamCreate(project_id=project_id, workspace_id=workspace_id, **payload)


def _entry_atmosphere_pa(entry: dict[str, Any], fallback: float) -> float:
    """preview 条目自带的基准大气压（Pa）⇒ 没有 / 非法 ⇒ 回落 `fallback`。

    ⚠️ **批 M · TODO-264**：条目里的 `press`（MPaG）是**预览时**的基准换算出来的
    ⇒ ⇒ ⇒ 落库时必须用**同一个**基准 ⇒ ⇒ ⇒ 否则绝对含义偏一个常数
    ⇒ ⇒ ⇒ 「预览与提交之间项目 BEDD 气压被改」这条竞态就此闭掉。
    """
    raw = entry.get("atmosphere_pa")
    if raw is None or isinstance(raw, bool):
        return fallback
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return fallback
    return value if value > 0.0 else fallback


# ---------------------------------------------------------------------------
# 临时文件 helper
# ---------------------------------------------------------------------------


def write_temp_upload(content: bytes, suffix: str) -> Path:
    """上传字节流 → 临时文件（close 后路径仍可用，caller 负责 unlink）。

    NamedTemporaryFile(delete=False) 便于跨阶段共享路径（preview 解析 + commit
    时二次访问）。返回 Path，caller 需在 finally 中 Path.unlink(missing_ok=True)。
    """
    f = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    f.write(content)
    f.close()
    return Path(f.name)


# ---------------------------------------------------------------------------
# P3.x SIM-25：Excel 导入模板生成（**spec §2.2** —— 附录 A 口径见下方注释）
# ---------------------------------------------------------------------------

#: **Excel 导入模板版本**（TODO-034）。
#:
#: ⚠️ **本批只做「同一个版本」的校验** ⇒ ⇒ ⇒ 不做 semver、不做兼容矩阵
#: （parser 已经对**缺必填列硬失败** ⇒ ⇒ ⇒ 真正的静默风险只剩
#: 「**多余列被丢弃**」（⇒ 本批**未处理** ⇒ 登记 TODO-244）
#: 与「**可选列空着**」（⇒ parser 按「无值」处理 · 不算错））。
STREAM_TEMPLATE_VERSION: str = "2"

#: 可导入的模板版本（v1 为旧双 Sheet，v2 为单 Sheet 转置）
SUPPORTED_STREAM_TEMPLATE_VERSIONS = frozenset({"1", "2"})

#: 模板版本 sheet 名 + 单元格布局（A1 = key，B1 = 值）
#: ⚠️ **单一真相源**在 `excel_parser.TEMPLATE_VERSION_SHEET_NAMES`
#: （parser 认「模板信息」与「Template Info」两个候选名 ⇒ 写侧只发第一个）
TEMPLATE_VERSION_SHEET = TEMPLATE_VERSION_SHEET_NAMES[0]

# Sheet 1 / Sheet 2 列定义（**spec §2.2** —— 不是附录 A，见下）
#
# ⚠️ **为什么不是附录 A**（TODO-034 实测）：spec **自相矛盾** ⇒ §2.2 写
# `Temp (°C)` / `Component Name`，附录 A 写 `Temperature (°C)` / `Component Name`
# ⇒ ⇒ ⇒ **parser 实现的是 §2.2** ⇒ ⇒ ⇒ 而模板之前照的是附录 A
# ⇒ ⇒ ⇒ **下发的模板今天根本导不进去**（下载 → 上传 ⇒ 422 `SIM_IMPORT_PARSE_ERROR`）
# ⇒ ⇒ ⇒ 本批：模板改回 §2.2（**对齐 parser**）⇒ ⇒ ⇒
# 存量文件（附录 A 口径）由 `excel_parser.COLUMN_ALIASES` **继续认**。
_STREAM_COLUMNS: list[str] = [
    "Stream Name",
    "Stream No",
    "Temp (°C)",
    "Pressure (kPa)",
    "Phase",
    "Total Mass Flow (kg/h)",
    "Total Molar Flow (kmol/h)",
    "Description",
]
_COMPONENT_COLUMNS: list[str] = [
    "Stream Name",
    "Component Name",
    "Mole Fraction",
    "Mass Flow (kg/h)",
]


#: 模板组成块默认列出的组分（真实组分 + 石油虚拟组分示例；非石油组分也支持）
_TEMPLATE_COMPONENTS: tuple[str, ...] = (
    "Hydrogen",
    "Methane",
    "Ethane",
    "Propane",
    "n-Butane",
    "i-Butane",
    "C5+",
    "Nitrogen",
    "Oxygen",
    "Carbon Dioxide",
    "Hydrogen Sulfide",
    "Water",
    "Ammonia",
    "Methanol",
    "Ethanol",
    "NBP 100° - 200°C",
    "NBP 200° - 250°C",
    "NBP 250° - 275°C",
    "NBP 275° - 300°C",
    "NBP 300° - 350°C",
    "NBP 350° - 380°C",
)


def generate_excel_template() -> bytes:
    """Excel 导入模板生成（SIM-25 · v2 单工作表转置格式）。

    参照 ``sample/stream test.xlsx``：
    - 单工作表 ``streams``（A=性质名，B=单位，C 列起每列一条物流）
    - 性质行覆盖 ``StreamBase`` 全部可映射字段（未映射的样例行也保留，导入时告警）
    - ``COMPONENT MOL%`` / ``COMPONENT WT %`` 两个百分数组成块
    - 底部元信息行：``template_version`` / ``pressure_unit`` / ``phase_vocabulary``
    """
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "streams"

    # 第 1 行表头：A=Stream Name，B=单位列标题（可空），C 起物流列
    ws.append(["Stream Name", "", "Stream-001"])
    ws.append(["Name", "", ""])
    ws.append(["Source", "", ""])
    ws.append(["Phase", "", ""])
    ws.append([])
    for row in PROPERTY_ROWS:
        ws.append([row.label, row.unit, None])
    ws.append([])
    ws.append(
        [
            "说明：C 列起每列一条物流；A=性质名，B=单位；"
            "相态填 LIQUID / VAPOR / MIXED / SOLID（或 L / V / M / S）；"
            "组成按 MOL%/WT% 填百分数（和约 100）；虚拟组分可填入自定义行名"
        ]
    )
    ws.append([])
    ws.append(["COMPONENT   MOL%"])
    for comp in _TEMPLATE_COMPONENTS:
        ws.append([f"{comp} MOL%"])
    ws.append(["Total"])
    ws.append([])
    ws.append(["COMPONENT   WT %"])
    for comp in _TEMPLATE_COMPONENTS:
        ws.append([f"{comp} WT %"])
    ws.append(["Total"])
    ws.append([])
    ws.append(["template_version", STREAM_TEMPLATE_VERSION])
    ws.append(["pressure_unit", "MPa(g) 表压 / bar 绝压 / MPa(a) 绝压（按 B 列单位）"])
    ws.append([
        "phase_vocabulary",
        "L=液相 / V=气相 / S=固相 / M=混相（或 LIQUID / VAPOR / SOLID / MIXED）",
    ])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


__all__ = [
    "ImportService",
    "generate_excel_template",
    "write_temp_upload",
]