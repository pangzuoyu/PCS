"""HEAT 模块载荷 schema（批 4a · `TODO-039` · A2/A3 簇）。

⚠️ **为什么这文件存在**：`HeatResultResponse.input_json` / `output_json`
之前是 `dict[str, Any]` ⇒ ⇒ ⇒ OpenAPI 里就是**裸 object**（`additionalProperties: true`）
⇒ ⇒ ⇒ 前端拿不到任何结构 ⇒ ⇒ ⇒ 只能继续手写类型（那正是 `TODO-289` 要消灭的东西）。

⚠️ **键集来自代码，不是猜的**（真相源 = 写入方）：
- `input_json` —— `app/services/heat/heat_data_service.py:297` 写 `{"src": "htri_<version>"}`；
- `output_json` —— 同文件 `:298` 写 `{"status": "OK"}`；
  `app/services/heat/heat_persist.py:41-44` 追加
  `total_weight_kg` / `weight_segments` / `weight_formula_ref` 三个键。

⚠️ **`extra="allow"`（不许 "ignore"）**：这两个 dict **原样落库**并计入 `record_hash`
⇒ ⇒ ⇒ "ignore" 会把客户端多传的键**悄悄丢掉** ⇒ ⇒ ⇒ 落库内容变 ⇒ ⇒ ⇒ 哈希变
⇒ ⇒ ⇒ 必须保留未知键。

⚠️ **`exclude_if`（不是 `model_serializer`）**：`model_serializer(mode="wrap")`
的返回值注解 `dict[str, Any]` 会**顶掉序列化 schema** ⇒ ⇒ ⇒ 响应模型在 OpenAPI 里
退化成**裸 object** ⇒ ⇒ ⇒ 恰好把本批要消灭的东西又造回来。
⇒ ⇒ ⇒ `exclude_if` 只影响**序列化输出**、**不动 schema** ⇒ ⇒ ⇒ 两者兼得。
⇒ ⇒ ⇒ None 键被剔除 ⇒ ⇒ ⇒ 落库 dict 与**改 schema 之前逐字同形**
（⇒ ⇒ ⇒ `record_hash` / `changed_fields` 的 diff 不被 null 噪声污染）。

⚠️ **`exclude_if` 需要 Pydantic ≥ 2.13** ⇒ `pyproject.toml` 的下限已同步抬高
（`uv.lock` 钉的 2.13.5 ⇒ `uv sync --frozen` 不受影响）。
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.payload_base import PayloadBase, none_is_absent

# ───────────────────────────── A2 · HeatResult 载荷 ─────────────────────────────


class HeatResultInput(PayloadBase):
    """`HeatResult.input_json` —— 计算入参载荷（HTRI 导入双轨）。"""

    src: str | None = Field(
        default=None,
        description="来源标记（HTRI 导入写 `htri_<version>`）",
        exclude_if=none_is_absent,
    )


class HeatWeightSegments(PayloadBase):
    """`output_json.weight_segments` —— 9 个重量分量（kg）。

    ⚠️ 键集 = `app/services/heat/heat_persist.py:194-205` 实际写入的 9 个键。
    """

    shell_cylinder_kg: float | None = Field(
        default=None, description="壳体筒段重量（kg）", exclude_if=none_is_absent
    )
    shell_heads_kg: float | None = Field(
        default=None, description="封头重量（kg）", exclude_if=none_is_absent
    )
    shell_flanges_kg: float | None = Field(
        default=None, description="法兰重量（kg）", exclude_if=none_is_absent
    )
    shell_nozzles_kg: float | None = Field(
        default=None, description="接管重量（kg）", exclude_if=none_is_absent
    )
    shell_saddles_kg: float | None = Field(
        default=None, description="鞍座重量（kg）", exclude_if=none_is_absent
    )
    shell_total_kg: float | None = Field(
        default=None, description="壳体合计重量（kg）", exclude_if=none_is_absent
    )
    tube_kg: float | None = Field(
        default=None, description="管束重量（kg）", exclude_if=none_is_absent
    )
    baffle_kg: float | None = Field(
        default=None, description="折流板重量（kg）", exclude_if=none_is_absent
    )
    channels_kg: float | None = Field(
        default=None, description="流道重量（kg）", exclude_if=none_is_absent
    )


class WeightFormulaRefs(PayloadBase):
    """`formula_ref` —— 顶层公式溯源（TEMA 版本 + 各段标准 + clause）。

    ⚠️ 键集 = `app/services/heat/weight_estimate_service.py:288-295` 实际构造的 6 个键。
    """

    tema_version: str | None = Field(
        default=None, description="TEMA 版本（如 `TEMA 9th Ed.`）", exclude_if=none_is_absent
    )
    cylinder: str | None = Field(
        default=None, description="筒段公式出处", exclude_if=none_is_absent
    )
    heads: str | None = Field(
        default=None, description="封头公式出处", exclude_if=none_is_absent
    )
    flanges: str | None = Field(
        default=None, description="法兰公式出处", exclude_if=none_is_absent
    )
    nozzles: str | None = Field(
        default=None, description="接管公式出处", exclude_if=none_is_absent
    )
    saddles: str | None = Field(
        default=None, description="鞍座公式出处", exclude_if=none_is_absent
    )


class HeatResultOutput(PayloadBase):
    """`HeatResult.output_json` —— 计算输出载荷。"""

    status: str | None = Field(
        default=None,
        description="导入状态（HTRI 导入写 `OK`）",
        exclude_if=none_is_absent,
    )
    total_weight_kg: float | None = Field(
        default=None,
        description="设备总重量（kg）· weight-estimate 写",
        exclude_if=none_is_absent,
    )
    weight_segments: HeatWeightSegments | None = Field(
        default=None,
        description="重量分量明细（kg）· weight-estimate 写",
        exclude_if=none_is_absent,
    )
    weight_formula_ref: WeightFormulaRefs | None = Field(
        default=None,
        description="重量估算公式溯源标记（TEMA 版本 + 各段出处）",
        exclude_if=none_is_absent,
    )


# ───────────────────────────── A3 · 重量估算载荷 ─────────────────────────────


class WeightSegmentResponse(BaseModel):
    """单段重量 + 公式来源标注。

    ⚠️ **字段保持必填**（与改 schema 之前一致）⇒ ⇒ ⇒ 段缺字段时**仍然报错**
    ⇒ ⇒ ⇒ 不因为「放宽成可选」而把数据缺字段的问题悄悄吞掉。
    """

    weight_kg: float = Field(..., description="该段重量 kg")
    formula_ref: str = Field(..., description="公式来源标注（如 TEMA 9th §4.3）")


class WeightSegments(PayloadBase):
    """`segments` —— 9 段重量明细（壳 6 段 + tube / baffle / channels）。

    ⚠️ 键集 = `app/api/v1/heat.py::_build_segments` 实际构造的 9 个键
    （之前是 `dict[str, WeightSegmentResponse]` ⇒ 前端只能手写索引签名）。
    """

    shell_cylinder: WeightSegmentResponse | None = Field(
        default=None, description="壳体筒段", exclude_if=none_is_absent
    )
    shell_heads: WeightSegmentResponse | None = Field(
        default=None, description="封头", exclude_if=none_is_absent
    )
    shell_flanges: WeightSegmentResponse | None = Field(
        default=None, description="法兰", exclude_if=none_is_absent
    )
    shell_nozzles: WeightSegmentResponse | None = Field(
        default=None, description="接管", exclude_if=none_is_absent
    )
    shell_saddles: WeightSegmentResponse | None = Field(
        default=None, description="鞍座", exclude_if=none_is_absent
    )
    shell_total: WeightSegmentResponse | None = Field(
        default=None, description="壳体合计", exclude_if=none_is_absent
    )
    tube: WeightSegmentResponse | None = Field(
        default=None, description="管束", exclude_if=none_is_absent
    )
    baffle: WeightSegmentResponse | None = Field(
        default=None, description="折流板", exclude_if=none_is_absent
    )
    channels: WeightSegmentResponse | None = Field(
        default=None, description="流道", exclude_if=none_is_absent
    )


__all__ = [
    "HeatResultInput",
    "HeatResultOutput",
    "HeatWeightSegments",
    "WeightSegmentResponse",
    "WeightSegments",
    "WeightFormulaRefs",
]
