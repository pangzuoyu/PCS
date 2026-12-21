"""P3.2 SIM-5：Excel 批量导入解析器（spec 第二部分）。

按 spec §2.2 落地：
- 双 Sheet 结构：物流列表 + 组分组成（按 Stream Name 关联）
- 单位：temp °C → K（+273.15）；press kPa → Pa（×1000）
- Mole Fraction 与 Mass Flow 至少填一列；两者都填时以 Mole Fraction 为准
- 组分名别名表（H₂O→WATER 等，spec 附录 A）
- 错误兜底：缺列、组分行两列空、损坏文件
- 组分键为名称（非 CAS），CAS 转换在 SIM-10 commit 阶段完成

输出 ExcelParseResult：streams（list[ParsedStream]）+ warnings + errors。
下游：SIM-10 导入预览 commit 复用本 parser，冲突检测走 SIM-7。
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from openpyxl import load_workbook

from app.services.excel_transposed_parser import (
    is_transposed_rows,
    parse_transposed_rows,
)
from app.services.phase_vocab import normalize_phase
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA, kpa_gauge_to_pa_abs
from app.services.property_completion import ParsedStream

_C_TO_K_OFFSET = 273.15
_KPA_TO_PA = 1000.0

# Sheet 1（物流列表）必填列（spec §2.2）
REQUIRED_STREAM_COLS = (
    "Stream Name",
    "Temp (°C)",
    "Pressure (kPa)",
    "Phase",
    "Total Mass Flow (kg/h)",
    "Total Molar Flow (kmol/h)",
    "Description",
)

#: 压力列（**Sheet 1**）—— **两个口径，二选一**（批 K · K-1）：
#:
#: - `Pressure (kPa)`  = **绝对压力** kPa（默认；与 PRO/II 一致）
#: - `Pressure (kPaG)` = **表压** kPa
#:
#: ⇒ ⇒ ⇒ 内部 SI 一律**绝对压力 Pa** ⇒ ⇒ ⇒ 落库时统一转**表压 MPaG**
#: （见 `app/services/pressure_unit.py`）。
PRESSURE_COL_ABS = "Pressure (kPa)"
PRESSURE_COL_GAUGE = "Pressure (kPaG)"

# Sheet 2（组分组成）列
COMPONENT_COL_STREAM = "Stream Name"
COMPONENT_COL_NAME = "Component Name"
COMPONENT_COL_MOLE = "Mole Fraction"
COMPONENT_COL_MASS = "Mass Flow (kg/h)"

#: **Sheet 1 白名单**（= 必填列 + 表压口径的**可选**压力列）⇒ ⇒ ⇒
#: 不在白名单里的列 = **多余列**（TODO-244：显式点名，不静默丢）。
SHEET1_KNOWN_COLS = frozenset(REQUIRED_STREAM_COLS) | {PRESSURE_COL_GAUGE}

#: **Sheet 2 白名单**（= 组分表四列）。
SHEET2_KNOWN_COLS = frozenset(
    {COMPONENT_COL_STREAM, COMPONENT_COL_NAME, COMPONENT_COL_MOLE, COMPONENT_COL_MASS}
)

# Sheet 名（中文/英文 fallback）
SHEET1_NAMES = ("物流列表", "Streams", "Stream List")
SHEET2_NAMES = ("组分组成", "Components", "Compositions")

# ---------------------------------------------------------------------------
# 列名别名（TODO-034）
# ---------------------------------------------------------------------------
#
# ## 为什么需要
#
# spec 内部**自相矛盾**（实测 `spec/PCS-SPEC-P3-SIM SIM 模块 输入.md`）：
#
# | 出处 | Sheet 1 温度列 | Sheet 2 组分列 |
# |---|---|---|
# | **§2.2 Excel 模板格式**（规范段）| `Temp (°C)` | `Component Name` |
# | **附录 A**（清单段）| `Temperature (°C)` | `Component Name` |
#
# ⇒ ⇒ ⇒ **parser 实现的是 §2.2**（`REQUIRED_STREAM_COLS`）⇒ ⇒ ⇒
# 而**模板生成器**照的是附录 A ⇒ ⇒ ⇒ **下发的模板今天导不进去**
# （实测：下载 → 上传 ⇒ 422 `SIM_IMPORT_PARSE_ERROR`「Sheet 1 missing required column(s)」）。
#
# ⇒ 本批：模板改回 **§2.2** 的列名（对齐 parser）⇒ ⇒ ⇒
# **存量文件（附录 A 口径）继续可导** ⇒ ⇒ ⇒ 靠下面这张别名表。
#
# ⚠️ `Component Name (alias ok)` 这个名字**两份 spec 都没有** ⇒ 它是模板生成器
# **自己发明的** ⇒ 既然已经发出去过 ⇒ 也得认（存量文件里有）。
COLUMN_ALIASES: dict[str, str] = {
    "Temperature (°C)": "Temp (°C)",
    "Component Name (alias ok)": "Component Name",
}

# 模板版本 sheet（TODO-034）：A1 = `template_version`，B1 = 版本号
TEMPLATE_VERSION_SHEET_NAMES = ("模板信息", "Template Info")
TEMPLATE_VERSION_KEY = "template_version"

# ⚠️ **Excel Sheet 1 的 `Phase` 列 —— 相态词表（批 K / 批 L）**
#:
#: Excel 模板的 `Phase` 列写的是**字母**（`L`/`V`/`S`，见
#: `import_service._excel_preview_entry` 的 docstring）⇒ 而冲突规则 SIM-V04
#: 判的是 `StreamPhase` **词**（`LIQUID`/`VAPOR`/`SOLID`）⇒ ⇒ ⇒
#: **合法文件被判「相态非法」**（批 K · bug-2307）⇒ ⇒ ⇒ 在**解析层**归一
#: （与 PRO/II 的 `proii_parser` 同一层）。
#:
#: ⇒ ⇒ ⇒ **批 L（TODO-263）**：词表搬到了 `app/services/phase_vocab.py`
#: ⇒ ⇒ ⇒ 本模块不再自己持有一份 ⇒ ⇒ ⇒ 「解析层 / 落库层」两处不再漂移
#: ⇒ ⇒ ⇒ 且**中文写法**（气相/液相/固相 · 裁决 L-D2）也在词表里。
#:
#: ⚠️ `M`/`MIXED` **故意不映射** —— Excel **没有两相组成列** ⇒ 混相物流
#: 无法用 Excel 表达 ⇒ ⇒ ⇒ 留给 resolver 判（SIM-V04 ⇒ 明确报错），
#: 而不是静默丢相态。

# spec 附录 A 名称别名（最小集：H₂O→WATER）
# P3.x SIM-30：单源迁移至 `app.services.alias_registry`，本处保留 dict shim
# 以兼容旧 import（tests/api/v1/test_excel_import.py 等）
COMPONENT_ALIASES: dict[str, str] = {
    "H₂O": "WATER",
    "H2O": "WATER",
    "水": "WATER",
}


@dataclass
class ExcelParseResult:
    """Excel 解析结果。"""

    streams: list[ParsedStream] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    #: 模板版本（TODO-034）：读「模板信息」sheet ⇒ **None = 文件没标版本**
    #: ⇒ ⇒ ⇒ 调用方按「未标注」处理（警告但接受），**不猜**。
    template_version: str | None = None


def _norm_header(s: object) -> str:
    """列名规整：去 BOM + 前后空白。"""
    return str(s or "").replace("﻿", "").strip()


def _canon_header(s: object) -> str:
    """列名规整 + **别名归一**（TODO-034）。

    ⚠️ 别名表是**双向兼容**的关键：模板现在发 §2.2 的列名，
    而存量文件里可能还是附录 A 的 `Temperature (°C)` ⇒ ⇒ ⇒ 两者都认。
    """
    h = _norm_header(s)
    return COLUMN_ALIASES.get(h, h)


def _find_sheet(wb, names: tuple[str, ...]) -> str | None:
    """从 openpyxl Workbook 中按候选名列表查找首个存在的 sheet。

    业务：names 是按优先级排序的中文/英文候选名；
    命中即返回；全不中返回 None（caller 兜底默认值）。
    """
    for n in names:
        if n in wb.sheetnames:
            return n
    return None


def _row_to_dict(header_row: tuple, data_row: tuple) -> dict[str, object]:
    """行 → {列名: 值}（header 为表头）。"""
    out: dict[str, object] = {}
    for i, h in enumerate(header_row):
        h_norm = _canon_header(h)
        if not h_norm:
            continue
        out[h_norm] = data_row[i] if i < len(data_row) else None
    return out


def _extra_columns(header_row: tuple, known: set[str]) -> list[str]:
    """表里出现但**不在白名单**的列名（**按出现顺序** · 去重）。

    ⚠️ **比较用归一后的名字**（`_canon_header`）⇒ ⇒ ⇒ 别名列
    （`Temperature (°C)`）**不算**多余列 ⇒ ⇒ ⇒ 但**报告用表里原样**的名字
    ⇒ ⇒ ⇒ 用户在自己的表里**认得出来**是哪一列。
    """
    out: list[str] = []
    for h in header_row:
        canon = _canon_header(h)
        if not canon or canon in known:
            continue
        raw = _norm_header(h)
        if raw not in out:
            out.append(raw)
    return out


def _read_template_version(wb) -> str | None:
    """读「模板信息」sheet 里的 `template_version`（TODO-034）。

    Returns:
        版本号字符串；**None** = 没有版本 sheet / 没有 `template_version` 行 /
        值为空 ⇒ ⇒ ⇒ 三种情形都表示「文件没标版本」⇒ ⇒ ⇒ 调用方按「未标注」处理
        （**不猜、不默认成 1** ⇒ 否则旧文件会被当成新版 ⇒ 反而更危险）。
    """
    sheet = _find_sheet(wb, TEMPLATE_VERSION_SHEET_NAMES)
    if sheet is not None:
        for row in wb[sheet].iter_rows(values_only=True):
            if not row:
                continue
            key = _norm_header(row[0]).lower()
            if key != TEMPLATE_VERSION_KEY:
                continue
            if len(row) < 2 or row[1] in (None, ""):
                return None
            return str(row[1]).strip()
        return None
    # 单工作表转置模板：元信息行写在任意 sheet 的 A/B 列（A=key, B=value）
    for ws in wb.worksheets:
        for idx, row in enumerate(ws.iter_rows(values_only=True)):
            if idx >= 500:
                break
            if not row:
                continue
            if _norm_header(row[0]).lower() != TEMPLATE_VERSION_KEY:
                continue
            if len(row) < 2 or row[1] in (None, ""):
                return None
            return str(row[1]).strip()
    return None


def _try_parse_transposed(
    wb, *, path: Path, atmosphere_pa: float
) -> ExcelParseResult | None:
    """若工作簿是单表转置格式则由新解析器接管；否则返回 None。"""
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not is_transposed_rows(rows):
            continue
        version = _read_template_version(wb)
        outcome = parse_transposed_rows(
            rows, atmosphere_pa=atmosphere_pa, template_version=version
        )
        result = ExcelParseResult(
            streams=outcome.streams,
            warnings=outcome.warnings,
            errors=outcome.errors,
            template_version=version,
        )
        for s in outcome.streams:
            if s.composition is None and not s.pseudo_components:
                result.warnings.append(
                    f"stream '{s.tag}' 无组分（MOL%/WT% 块缺该物流），需手工补"
                )
        return result
    return None


def _parse_stream_meta(
    row: dict[str, object], *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA
) -> ParsedStream:
    """Sheet 1 行 → ParsedStream（不填 composition，由 Sheet 2 后置合并）。

    ⚠️ `atmosphere_pa`（批 L · TODO-260）：**表压 kPa ⇒ 绝对 Pa** 要减基准大气压
    ⇒ ⇒ ⇒ 基准取**项目 BEDD 气压**（缺省 = 标准大气压 ⇒ 向后兼容）。
    """
    tag = str(row.get("Stream Name") or "").strip()
    if not tag:
        # 跳过空行（保留 caller 错误记录能力）
        raise ValueError("empty stream name")
    # temp °C → K
    t_raw = row.get("Temp (°C)")
    temperature_k = float(t_raw) + _C_TO_K_OFFSET if t_raw not in (None, "") else None
    # press → 绝对压力 Pa
    # ⚠️ **批 K（K-1）**：两个口径 —— `Pressure (kPa)` = **绝对**（默认）·
    #   `Pressure (kPaG)` = **表压** ⇒ ⇒ ⇒ 内部 SI 一律绝对压力 Pa。
    p_gauge = row.get(PRESSURE_COL_GAUGE)
    if p_gauge not in (None, ""):
        pressure_pa = kpa_gauge_to_pa_abs(
            float(p_gauge), atmosphere_pa=atmosphere_pa
        )
    else:
        p_raw = row.get(PRESSURE_COL_ABS)
        pressure_pa = float(p_raw) * _KPA_TO_PA if p_raw not in (None, "") else None
    # phase 大写 + 词表归一（**单一真源** · `app/services/phase_vocab.py`）
    # ⚠️ 词表外 ⇒ **原样保留**（落库层记 `raw_phase`，用户看得见「没认出来」）
    # ⚠️ **中文写法在这里就能归一**（批 L · 裁决 L-D2）⇒ 不会误记成 raw_phase
    phase = str(row.get("Phase") or "").strip().upper() or None
    if phase is not None:
        phase = normalize_phase(phase) or phase
    # flows
    m_raw = row.get("Total Mass Flow (kg/h)")
    mass_flow = float(m_raw) if m_raw not in (None, "") else None
    n_raw = row.get("Total Molar Flow (kmol/h)")
    molar_flow = float(n_raw) if n_raw not in (None, "") else None
    return ParsedStream(
        tag=tag,
        temperature_k=temperature_k,
        pressure_pa=pressure_pa,
        phase=phase,
        mass_flow_kg_h=mass_flow,
        molar_flow_kmol_h=molar_flow,
    )


def _alias(name: str) -> str:
    """组分名别名规整（spec 附录 A）。"""
    return COMPONENT_ALIASES.get(name, name)


def parse_excel_file(
    path: Path | str, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA
) -> ExcelParseResult:
    """Excel 双 Sheet 解析入口（spec §2.2 + §2.3 解析段）。

    Args:
        path: .xlsx 文件路径
        atmosphere_pa: 基准大气压 Pa（批 L · TODO-260 · 缺省 = 标准大气压）。

    Returns:
        ExcelParseResult：streams + warnings + errors

    Raises:
        ValueError: 缺 Sheet / 缺必填列 / 损坏文件
        FileNotFoundError: 路径不存在
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")

    try:
        wb = load_workbook(path, read_only=True, data_only=True)
    except Exception as e:
        raise ValueError(f"无法读取 Excel 文件 {path}: {e}") from e

    try:
        sheet1 = _find_sheet(wb, SHEET1_NAMES)
        sheet2 = _find_sheet(wb, SHEET2_NAMES)
        if sheet1 is None or sheet2 is None:
            transposed = _try_parse_transposed(
                wb, path=path, atmosphere_pa=atmosphere_pa
            )
            if transposed is not None:
                return transposed
        if sheet1 is None:
            raise ValueError(
                f"Excel 缺 Sheet 1（{SHEET1_NAMES} 任一）: {path}"
            )
        # 严格 spec：必须双 Sheet（无 Sheet 2 视为不完整）
        # 但若用户只想录元数据，可在 errors 收集行级错
        # 此处按 spec 强校验：缺 Sheet 2 抛错
        if sheet2 is None:
            raise ValueError(
                f"Excel 缺 Sheet 2（{SHEET2_NAMES} 任一）: {path}"
            )

        ws1 = wb[sheet1]
        ws2 = wb[sheet2]

        # Sheet 1: 解析流列表
        rows1 = list(ws1.iter_rows(values_only=True))
        if len(rows1) < 2:
            return ExcelParseResult(
                warnings=[f"Sheet 1 无数据行: {path}"],
                template_version=_read_template_version(wb),
            )
        header1 = rows1[0]
        # 列名校验（⚠️ 过 `_canon_header` ⇒ 别名列名也认 —— TODO-034）
        headers_norm = {_canon_header(h) for h in header1}
        missing = [c for c in REQUIRED_STREAM_COLS if c not in headers_norm]
        # 压力列：**绝对**（`Pressure (kPa)`）或**表压**（`Pressure (kPaG)`）二选一
        if PRESSURE_COL_ABS in missing and PRESSURE_COL_GAUGE in headers_norm:
            missing.remove(PRESSURE_COL_ABS)
        if missing:
            raise ValueError(
                f"Sheet 1 missing required column(s): {missing}"
            )

        # 1st pass：构造流（无 composition）
        result = ExcelParseResult(template_version=_read_template_version(wb))
        # ⚠️ **多余列（TODO-244）**：显式**点名**，不许静默丢
        extra1 = _extra_columns(header1, set(SHEET1_KNOWN_COLS))
        if extra1:
            result.warnings.append(
                f"Sheet 1 有未识别的列（已忽略）: {', '.join(extra1)}"
            )
        tag_to_stream: dict[str, ParsedStream] = {}
        for i, row in enumerate(rows1[1:], start=2):  # row 2 起
            if not any(c not in (None, "") for c in row):
                continue  # 跳过空行
            try:
                row_dict = _row_to_dict(header1, row)
                stream = _parse_stream_meta(row_dict, atmosphere_pa=atmosphere_pa)
                tag_to_stream[stream.tag] = stream
            except ValueError as e:
                result.errors.append(f"Sheet1 row {i}: {e}")

        # Sheet 2: 解析组分 → 合并到 composition
        rows2 = list(ws2.iter_rows(values_only=True))
        comp_header = rows2[0] if rows2 else ()
        comp_header_norm = [_canon_header(h) for h in comp_header]
        # ⚠️ **多余列（TODO-244）**：显式**点名**，不许静默丢
        extra2 = _extra_columns(comp_header, set(SHEET2_KNOWN_COLS))
        if extra2:
            result.warnings.append(
                f"Sheet 2 有未识别的列（已忽略）: {', '.join(extra2)}"
            )
        try:
            idx_stream = comp_header_norm.index(COMPONENT_COL_STREAM)
            idx_name = comp_header_norm.index(COMPONENT_COL_NAME)
            idx_mole = comp_header_norm.index(COMPONENT_COL_MOLE)
            idx_mass = comp_header_norm.index(COMPONENT_COL_MASS)
        except ValueError as e:
            raise ValueError(f"Sheet 2 列缺失: {e}") from e

        for i, row in enumerate(rows2[1:], start=2):
            if not any(c not in (None, "") for c in row):
                continue
            tag = str(row[idx_stream] or "").strip()
            name_raw = str(row[idx_name] or "").strip()
            mole = row[idx_mole]
            mass = row[idx_mass]
            if not tag or not name_raw:
                result.errors.append(
                    f"Sheet2 row {i}: 缺 stream_name 或 component_name"
                )
                continue
            if mole in (None, "") and mass in (None, ""):
                result.errors.append(
                    f"Sheet2 row {i}: Mole Fraction 与 Mass Flow 至少填一列"
                    f"（stream='{tag}' component='{name_raw}'）"
                )
                continue
            # spec 规则：两者都填时以 Mole Fraction 为准
            if mole not in (None, ""):
                value = float(mole)
            else:
                value = float(mass)  # 后续由 SIM-10 转换；此处仅占位
            name = _alias(name_raw)
            if tag not in tag_to_stream:
                result.errors.append(
                    f"Sheet2 row {i}: stream_name='{tag}' 不在 Sheet 1"
                )
                continue
            stream = tag_to_stream[tag]
            if stream.composition is None:
                tag_to_stream[tag] = replace(stream, composition={name: value})
            else:
                # dataclass(frozen=True) → 重建
                new_comp = dict(stream.composition)
                if name in new_comp:
                    result.warnings.append(
                        f"Sheet2 row {i}: 组分 '{name}' 在 stream='{tag}' 重复，"
                        "后者覆盖前者"
                    )
                new_comp[name] = value
                tag_to_stream[tag] = replace(stream, composition=new_comp)

        result.streams = list(tag_to_stream.values())
        # 缺组分的 stream WARN
        for s in result.streams:
            if s.composition is None:
                result.warnings.append(
                    f"stream '{s.tag}' 无组分（Sheet 2 缺该 stream_name），"
                    "需手工补"
                )

        return result
    finally:
        wb.close()


__all__ = [
    "ExcelParseResult",
    "parse_excel_file",
    "_read_template_version",
    "COLUMN_ALIASES",
    "COMPONENT_ALIASES",
    "REQUIRED_STREAM_COLS",
    "TEMPLATE_VERSION_KEY",
    "TEMPLATE_VERSION_SHEET_NAMES",
]
