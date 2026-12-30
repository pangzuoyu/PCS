"""WS-CA-PR-001 单相管线水力计算子包（001 口径扩展）。

防止 `pressure_drop_service.py` 超 800 行而拆出；对外经
`app.services.pipe` 统一导出。
"""
from app.services.pipe._line_sizing.line_sizing import (
    DARCY_WARNING,
    EROSION_WARNING,
    NOISE_WARNING,
    SONIC_WARNING,
    FittingsMethod,
    LineFluidPhase,
    LineSizingInput,
    LineSizingResult,
    calc_line_sizing,
    calc_linked_lines,
)
from app.services.pipe._line_sizing.tables import (
    NpsPipeDimensions,
    default_eq_length_key,
    lookup_dn_dimensions,
    lookup_equivalent_length,
    lookup_nps_dimensions,
    lookup_pipe_roughness,
)

__all__ = [
    "DARCY_WARNING",
    "EROSION_WARNING",
    "NOISE_WARNING",
    "SONIC_WARNING",
    "FittingsMethod",
    "LineFluidPhase",
    "LineSizingInput",
    "LineSizingResult",
    "NpsPipeDimensions",
    "calc_line_sizing",
    "calc_linked_lines",
    "default_eq_length_key",
    "lookup_dn_dimensions",
    "lookup_equivalent_length",
    "lookup_nps_dimensions",
    "lookup_pipe_roughness",
]
