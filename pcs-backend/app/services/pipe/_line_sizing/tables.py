"""Worley WS-CA-PR-001 单相管线参考表查表（管表 / 当量长度 / 粗糙度）。

三张表均落 `pcs-backend/data/`（运行时数据，与 `fittings_k_default.json` 同处）：

- `pipe_dimensions_nps.json`：ASME B36.10 NPS × schedule → OD/WT/ID。
  每行 `xls_001` 块为 001 Final T112:BK147 的精确英制换算值（in×25.4）；
  顶层 `od_mm` / `walls_mm` 保持 005 口径不动（供 `pipe_selection_service`）。
- `fittings_equivalent_length.json`：001 Final T165:AQ200 的 20 组管件当量长度
  （单位 m，即 L/D × 公称直径）+ 3 项 K 值型入口/出口。
- `pipe_roughness_materials.json`：001 Final T152:W157 六种管材粗糙度；
  按 XLS 公式路径取 U 列 ft（×0.3048 m），W 列显示值仅作对照。

查不到的组合一律抛 `PressureDropInputError`（不猜值）。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Any, Final

from app.services.pipe.pressure_drop_service import (
    FittingType,
    PressureDropInputError,
)

_DATA_DIR: Final[Path] = Path(__file__).resolve().parents[4] / "data"
_PIPE_DIMENSIONS_PATH: Final[Path] = _DATA_DIR / "pipe_dimensions_nps.json"
_EQ_LENGTH_PATH: Final[Path] = _DATA_DIR / "fittings_equivalent_length.json"
_ROUGHNESS_PATH: Final[Path] = _DATA_DIR / "pipe_roughness_materials.json"

# XLS D60:D62 的 K 值型当量长度项（Length = K × D / f）
_K_BASED_LENGTH_K: Final[dict[str, float]] = {
    "entrance_inward_projecting": 0.78,
    "entrance_flush": 0.5,
    "exit": 1.0,
}

_FT_TO_M: Final[float] = 0.3048


@dataclass(frozen=True)
class NpsPipeDimensions:
    """NPS × schedule 查表结果（001 口径）。"""

    nominal_size_in: float
    dn_mm: float
    schedule: str
    outer_diameter_mm: float
    wall_thickness_mm: float
    inner_diameter_mm: float


def _read_json(path: Path, label: str) -> dict[str, Any]:
    if not path.exists():
        raise PressureDropInputError(
            f"{label} 数据文件缺失：{path}",
            details={"path": str(path)},
        )
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PressureDropInputError(
            f"{label} 数据文件 JSON 损坏：{exc}",
            details={"path": str(path)},
        ) from exc


def normalize_schedule(schedule: str | int) -> str:
    """归一 schedule 文本（`STD` / `XS` / `XXS` / `SCH40` / `40`）。"""
    raw = str(schedule).strip().upper().replace(" ", "").replace(".", "")
    if raw in ("STD", "XS", "XXS"):
        return raw
    if raw.startswith("SCH"):
        num = raw[3:]
        if num.isdigit():
            return f"SCH{int(num)}"
    elif raw.isdigit():
        return f"SCH{int(raw)}"
    raise PressureDropInputError(
        f"未识别的 schedule：{schedule!r}",
        details={"schedule": schedule},
    )


def _parse_nps(nominal_size_in: str | float | int) -> float:
    if isinstance(nominal_size_in, (int, float)):
        return float(nominal_size_in)
    raw = str(nominal_size_in).strip().replace('"', "").replace("''", "")
    try:
        if " " in raw:
            whole, frac = raw.split()
            return float(whole) + float(Fraction(frac))
        if "/" in raw:
            return float(Fraction(raw))
        return float(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise PressureDropInputError(
            f"未识别的 NPS 尺寸：{nominal_size_in!r}",
            details={"nominal_size_in": nominal_size_in},
        ) from exc


@lru_cache(maxsize=1)
def _load_pipe_rows() -> tuple[dict[str, Any], ...]:
    raw = _read_json(_PIPE_DIMENSIONS_PATH, "NPS 管表")
    return tuple(raw.get("rows", []))


@lru_cache(maxsize=1)
def _load_eq_length() -> dict[str, Any]:
    return _read_json(_EQ_LENGTH_PATH, "管件当量长度表")


@lru_cache(maxsize=1)
def _load_roughness() -> tuple[dict[str, Any], ...]:
    raw = _read_json(_ROUGHNESS_PATH, "管材粗糙度表")
    return tuple(raw.get("materials", []))


def _row_to_dimensions(row: dict[str, Any], schedule: str) -> NpsPipeDimensions:
    block = row.get("xls_001")
    if not block:
        raise PressureDropInputError(
            f"NPS 管表行缺少 xls_001 精确数据：{row.get('nominal_size_in')!r}",
            details={"row": row},
        )
    wts = block.get("wts_mm", {})
    ids = block.get("ids_mm", {})
    if schedule not in wts or schedule not in ids:
        raise PressureDropInputError(
            f"NPS {row.get('nominal_size_in')!r} 无 schedule {schedule!r} 数据",
            details={
                "nominal_size_in": row.get("nominal_size_in"),
                "schedule": schedule,
                "available": sorted(wts.keys()),
            },
        )
    wt = wts[schedule]
    idv = ids[schedule]
    od = block.get("od_mm")
    if wt is None or idv is None or od is None:
        raise PressureDropInputError(
            f"NPS {row.get('nominal_size_in')!r} schedule {schedule!r} 数据不完整",
            details={"schedule": schedule, "wts_mm": wt, "ids_mm": idv, "od_mm": od},
        )
    return NpsPipeDimensions(
        nominal_size_in=float(_parse_nps(row["nominal_size_in"])),
        dn_mm=float(block["dn_mm"]),
        schedule=schedule,
        outer_diameter_mm=float(od),
        wall_thickness_mm=float(wt),
        inner_diameter_mm=float(idv),
    )


def lookup_nps_dimensions(
    nominal_size_in: str | float | int,
    schedule: str | int = "STD",
) -> NpsPipeDimensions:
    """按 NPS（in）× schedule 查 001 管表 → OD / WT / ID。"""
    nps = _parse_nps(nominal_size_in)
    sched = normalize_schedule(schedule)
    for row in _load_pipe_rows():
        row_nps = _parse_nps(row["nominal_size_in"])
        if abs(row_nps - nps) < 1e-9:
            return _row_to_dimensions(row, sched)
    raise PressureDropInputError(
        f"NPS 管表无 nominal_size_in={nominal_size_in!r}",
        details={"nominal_size_in": str(nominal_size_in)},
    )


def lookup_dn_dimensions(
    nominal_size_mm: float,
    schedule: str | int = "STD",
) -> NpsPipeDimensions:
    """按 DN（mm）× schedule 查 001 管表（XLS 以 E10 毫米查表）。"""
    dn = float(nominal_size_mm)
    sched = normalize_schedule(schedule)
    for row in _load_pipe_rows():
        block = row.get("xls_001")
        if block and abs(float(block["dn_mm"]) - dn) < 1e-9:
            return _row_to_dimensions(row, sched)
    raise PressureDropInputError(
        f"NPS 管表无公称直径 DN={nominal_size_mm!r} mm",
        details={"nominal_size_mm": dn},
    )


def lookup_pipe_roughness(pipe_material: str | int) -> float:
    """按管材（code / key / 名称）查绝对粗糙度，返回 m（XLS 公式 U 列口径）。"""
    lookup = str(pipe_material).strip().lower().replace("-", "_").replace(" ", "_")
    for mat in _load_roughness():
        candidates = {
            str(mat["code"]),
            str(mat["key"]).lower(),
            str(mat["name"]).strip().lower().replace("-", "_").replace(" ", "_"),
        }
        if lookup in candidates:
            return float(mat["roughness_ft"]) * _FT_TO_M
    raise PressureDropInputError(
        f"管材粗糙度表无 pipe_material={pipe_material!r}",
        details={
            "pipe_material": pipe_material,
            "available": [m["key"] for m in _load_roughness()],
        },
    )


def lookup_equivalent_length(size_mm: float, key: str) -> float:
    """按公称直径（mm）+ 管件 key 查当量长度（m）。"""
    dn = float(size_mm)
    for row in _load_eq_length().get("rows", []):
        if abs(float(row["size_mm"]) - dn) < 1e-9:
            values = row["equivalent_length_m"]
            if key not in values:
                break
            return float(values[key])
    known = [c["key"] for c in _load_eq_length().get("columns", [])]
    raise PressureDropInputError(
        f"当量长度表无 (size_mm={size_mm!r}, key={key!r})",
        details={"size_mm": dn, "key": key, "available_keys": known},
    )


def k_based_length_k(key: str) -> float | None:
    """K 值型当量长度项的 K 值；非 K 值型返回 None。"""
    return _K_BASED_LENGTH_K.get(key)


def default_eq_length_key(fitting_type: FittingType, nominal_size_mm: float) -> str:
    """FittingType → 当量长度表默认 key（按口径尺寸选球阀档位）。"""
    mapping: dict[FittingType, str] = {
        "elbow_90": "elbow_90",
        "elbow_45": "elbow_45",
        "tee_branch": "tee_branch",
        "tee_through": "tee_through",
        "valve_gate": "valve_gate_std_bore",
        "valve_check": "valve_check_swing",
        "valve_globe": "valve_globe_straight",
        "valve_butterfly": "valve_butterfly",
        "strainer": "strainer",
        "entrance": "entrance_flush",
        "exit": "exit",
    }
    if fitting_type == "valve_ball":
        return "valve_ball_le_40mm" if nominal_size_mm <= 40.0 else "valve_ball_ge_50mm"
    if fitting_type in ("reducer", "expander"):
        raise PressureDropInputError(
            f"EQ_LENGTH 表不含 {fitting_type!r}（XLS V207:BC240 为空；out_of_scope）",
            details={"fitting_type": fitting_type},
        )
    if fitting_type not in mapping:
        raise PressureDropInputError(
            f"未识别的管件类型：{fitting_type!r}",
            details={"fitting_type": fitting_type},
        )
    return mapping[fitting_type]
