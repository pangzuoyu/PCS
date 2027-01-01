"""批 S2q —— 石油虚拟组分物流级端点（3 条）record-scoped 规格。

`POST /petroleum/streams/{stream_id}/...` 请求里没有 `project_id`
⇒ 项目从物流反查 ⇒ 必须造一条真实物流种子，否则「无权 404」与
「物流不存在 404」分不开（两者同为 `SIM_STREAM_NOT_FOUND`）。
"""
from __future__ import annotations

from typing import Any

from tests.guard_matrix_spec import S2Spec, prepare_stream

__all__ = ["S2Q_SPECS"]


def _common() -> dict[str, Any]:
    return {
        "model": None,
        "pk_attr": "stream_id",
        "fields": {},
        "guard_code": "SIM_STREAM_NOT_FOUND",
        "prepare": prepare_stream(status="CHECKED"),
        "zero_write": "row",
    }


def _petroleum_specs() -> list[S2Spec]:
    return [
        S2Spec(
            method="POST",
            path="/petroleum/streams/{stream_id}/pseudo-components/estimate",
            param="stream_id",
            body={
                "components": [
                    {"tb_c": 100.0, "sg": 0.75, "mole_fraction": 1.0},
                ],
                "save": False,
            },
            positive_status=200,
            **_common(),
        ),
        S2Spec(
            method="POST",
            path="/petroleum/streams/{stream_id}/pseudo-components/cut",
            param="stream_id",
            body={
                "t_start_c": 80.0,
                "t_end_c": 150.0,
                "cut_width_c": 25.0,
                "sg": 0.75,
                "save": False,
            },
            positive_status=200,
            **_common(),
        ),
        S2Spec(
            method="POST",
            path="/petroleum/streams/{stream_id}/resolve",
            param="stream_id",
            # 种子物流无虚拟组分 ⇒ 正向返回 422（非 404 即越过守卫）。
            positive_status=None,
            **_common(),
        ),
    ]


S2Q_SPECS: list[S2Spec] = _petroleum_specs()
