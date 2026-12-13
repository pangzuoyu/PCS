"""Cv 计算的**按相态必填参数**规则（TODO-274 · 清理计划 §1.4 · D8-A）。

## 为什么要有它

契约里 `Q_m3h` 过去是**无条件必填** ⇒ ⇒ ⇒ 气体请求被一个它**根本不用的量**
卡住 ⇒ ⇒ ⇒ 同时契约里**没有** `Q_Nm3h`（气相真正要的标况体积流量）
⇒ ⇒ ⇒ **API 恒 422**（引擎其实早就实现了气相分支 —— `cv_engine._compute_Cv_gas`）。

⇒ ⇒ ⇒ 「哪些参数对哪个相态必填」是**契约级**规则 ⇒ ⇒ ⇒ 落在这里，
**端点**在进引擎**之前**用它做一次聚合判定 ⇒ ⇒ ⇒ 用户一次看到**全部**缺项，
而不是「修一个报一个」。

## 两条判定口径

1. **缺省 == 显式 `null`**（与 `cv_engine._num` 的三态口径一致 · TODO-272 同族）
   ⇒ ⇒ ⇒ 两者都算「缺」；
2. **只列不合格的那些** —— 不把别相态的参数混进文案（清理计划 §1.4 硬要求）。

## 为什么**不在** Pydantic `model_validator` 里做

`model_validator` 抛错 ⇒ FastAPI 渲染成 `RequestValidationError`
⇒ ⇒ ⇒ 信封 `code = "VALIDATION_ERROR"`、`message = "request validation failed"`
⇒ ⇒ ⇒ 而 cv 端点**既有**约定是 `code = "CV_INVALID_INPUT"`（TODO-272）
⇒ ⇒ ⇒ 且 `tests/api/v1/test_cv_api.py::test_cv_calculate_missing_required_input_is_422`
**钉住**了那个 code ⇒ ⇒ ⇒ 放端点层（抛 `PcsError`）⇒ 既有钉子继续成立。
"""
from __future__ import annotations

from typing import Any, Mapping

# 各相态的**必填**参数（顺序 = 文案里的顺序 ⇒ ⇒ ⇒ 逐字稳定）
# ⚠️ `xT` 有契约默认值（0.7）⇒ 不算必填；`T1_k` / `P1_pa` / `P2_pa` 是
# **契约层**必填（`CvCalculateRequest` 里 `...`）⇒ 不在本表重复。
PHASE_REQUIRED_PARAMS: dict[str, tuple[str, ...]] = {
    # LIQUID：实流量 + 相对密度 + 压差（bar）
    "LIQUID": ("Q_m3h", "SG", "dP_bar"),
    # GAS：标况流量 + 物性（M / Z / gamma）+ 压差（Pa）
    "GAS": ("Q_Nm3h", "M", "Z", "gamma", "dP_pa"),
    # TWO_PHASE：走同一条气相近似分支 ⇒ 参数集同 GAS（响应里标注近似）
    "TWO_PHASE": ("Q_Nm3h", "M", "Z", "gamma", "dP_pa"),
}


def missing_phase_params(
    fluid_phase: str, payload: Mapping[str, Any]
) -> list[str]:
    """列出该相态下**缺省 / 显式 null** 的必填参数（**只列缺的那些**）。

    Args:
        fluid_phase: `LIQUID` / `GAS` / `TWO_PHASE`
        payload: 请求体（`model_dump()` 结果或等价映射）

    Returns:
        缺失参数名列表（**保持 `PHASE_REQUIRED_PARAMS` 的顺序** ⇒ 文案稳定）；
        无缺失 ⇒ 空列表。
    """
    required = PHASE_REQUIRED_PARAMS.get(fluid_phase)
    if required is None:
        return []
    # ⚠️ 「缺省」与「显式 null」同义（与 `cv_engine._num` 三态口径一致）
    return [name for name in required if payload.get(name) is None]


__all__ = ["PHASE_REQUIRED_PARAMS", "missing_phase_params"]
