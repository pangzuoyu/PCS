"""PCS-DICT-007 数据表子结构（批 4b · `TODO-026`）。

⚠️ **这文件是「客户端透传容器」的契约，不是服务端算出来的结果**：
`data_sheet_json` 这一列在全仓**没有任何服务端组装器**（冷却塔那列就是
客户端原样送进来、原样落库）⇒ ⇒ ⇒ 本文件只**声明顶层键**，
**不造值**。

⚠️ **顶层键集来自 DICT 原件，不是猜的**（真相源 = `spec/PCS-DICT-007*.md`）：
- `FiltrationDataSheet` = §9.1（7 键）
- `CostEstDataSheet` = SUP-014 §2.1（7 键）
- `SepEquipDataSheet` = 第八部分（6 键）
- `VesselDataSheet` = 第二部分 §2.2（9 键 · **卧式/立式容器**；
  板式塔 §2.3 / 填料塔 §2.4 / 球罐 §2.5 / 反应器 §2.6 结构不同 ⇒ 不在此文件）

⚠️ **本批只钉顶层键，叶子留 `dict` / `list`**：DICT 的叶子字段表很长
（FILTRATION §9.1 一张表就有 40+ 叶子）⇒ 逐叶子建模是**另一个工作量**
⇒ 已登记为**延后项**（`docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`）。

⚠️ **`extra="allow"`（不许 "ignore"）**：这是透传容器 ⇒ 客户端多传的键
**必须原样保留**（否则落库内容变 ⇒ ⇒ ⇒ `record_hash` 变）。

⚠️ **`exclude_if=none_is_absent`**：客户端**没传**的键保持「不存在」
⇒ ⇒ ⇒ 落库 dict 不多出 `xxx: null` ⇒ ⇒ ⇒ `changed_fields` 的 diff
不被 null 噪声污染。
"""
from __future__ import annotations

from typing import Any

from pydantic import Field

from app.schemas.payload_base import PayloadBase, none_is_absent

# ───────────────────────────── FILTRATION（DICT §9.1）─────────────────────────────


class FiltrationDataSheet(PayloadBase):
    """`filtration_results.data_sheet_json` —— DICT-007 §9.1（7 顶层键）。"""

    general: dict[str, Any] | None = Field(
        default=None,
        description="总述（item_number / service / quantity_total / quantity_operating / quantity_spare / filter_type）",
        exclude_if=none_is_absent,
    )
    process_conditions: dict[str, Any] | None = Field(
        default=None,
        description="工况（流体名/状态/毒性/爆炸性/反冲洗介质/温压/密度/粘度/压降许可/设计流量等 14 键）",
        exclude_if=none_is_absent,
    )
    construction: dict[str, Any] | None = Field(
        default=None,
        description="构造（设计温压 / 壳体 OD 与长度 / 过滤精度 / 视镜 / 差压表 / 液位计）",
        exclude_if=none_is_absent,
    )
    screen_mesh_table: list[Any] | None = Field(
        default=None,
        description="筛网规格表（每行：网宽 / 丝径 / 目数 / 每平方英寸孔数 / 开孔率）",
        exclude_if=none_is_absent,
    )
    nozzles: list[Any] | None = Field(
        default=None,
        description="接管表（每行：标记 / 用途 / 数量 / 压力等级 / DN / 法兰标准 / 配对法兰型式）",
        exclude_if=none_is_absent,
    )
    materials: dict[str, Any] | None = Field(
        default=None,
        description="材质（壳体 / 内件 / 接管管 / 法兰 / 垫片 / 紧固件）",
        exclude_if=none_is_absent,
    )
    notes: list[Any] | None = Field(
        default=None, description="备注条目", exclude_if=none_is_absent
    )


# ───────────────────────────── COST_EST（SUP-014 §2.1）─────────────────────────────


class CostEstDataSheet(PayloadBase):
    """`cost_est_results.data_sheet_json` —— SUP-014 §2.1（7 顶层键）。"""

    metadata: dict[str, Any] | None = Field(
        default=None,
        description="元数据（项目 / 版本 / 币种 / 汇率 / AACE 等级 / 数据来源 / 页签列表）",
        exclude_if=none_is_absent,
    )
    cost_summary: dict[str, Any] | None = Field(
        default=None,
        description="成本汇总（A/B/C/D 四类合计 + 应急费前总计）",
        exclude_if=none_is_absent,
    )
    cost_categories: dict[str, Any] | None = Field(
        default=None,
        description="成本分类（A 直接成本 10 专业 / B 间接成本 / C 税费 / D 业主成本；含 items / elements / risk_mapping）",
        exclude_if=none_is_absent,
    )
    risk_factors: list[Any] | None = Field(
        default=None,
        description="风险因子（三角分布 min/mode/max）",
        exclude_if=none_is_absent,
    )
    monte_carlo_results: dict[str, Any] | None = Field(
        default=None,
        description="蒙特卡洛模拟结果（迭代统计 + P10~P95 百分位）",
        exclude_if=none_is_absent,
    )
    contingency_recommendation: dict[str, Any] | None = Field(
        default=None,
        description="应急费建议（激进 / 推荐 / 保守三方案）",
        exclude_if=none_is_absent,
    )
    validation_checks: dict[str, Any] | None = Field(
        default=None, description="验证检查（自检逻辑）", exclude_if=none_is_absent
    )


# ───────────────────────────── SEP_EQUIP（DICT 第八部分）────────────────────────────


class SepEquipDataSheet(PayloadBase):
    """`sep_equip_results.data_sheet_json` —— DICT-007 第八部分（6 顶层键）。

    ⚠️ 这一节的 6 个键**全是标量 / 单层对象** ⇒ ⇒ ⇒ 顶层就**精确建模**
    （不属「叶子延后」那一档）。
    """

    equip_type: str | None = Field(
        default=None,
        description="设备类型（如 CYCLONE / MIST_ELIMINATOR / GRAVITY_SEPARATOR）",
        exclude_if=none_is_absent,
    )
    dimensions: dict[str, Any] | None = Field(
        default=None,
        description="外形尺寸（diameter_mm / height_mm / inlet_w_mm / inlet_h_mm）",
        exclude_if=none_is_absent,
    )
    efficiency_pct: float | None = Field(
        default=None, description="分离效率（%）", exclude_if=none_is_absent
    )
    pressure_drop_kpa: float | None = Field(
        default=None, description="压降（kPa）", exclude_if=none_is_absent
    )
    cut_diameter_micron: float | None = Field(
        default=None, description="切割粒径（μm）", exclude_if=none_is_absent
    )
    method: str | None = Field(
        default=None, description="计算方法（如 Lapple）", exclude_if=none_is_absent
    )


# ───────────────────────────── VESSEL（DICT §2.2）────────────────────────────


class VesselDataSheet(PayloadBase):
    """`vessel_results.data_sheet_json` —— DICT-007 §2.2（9 顶层键）。

    ⚠️ **只覆盖卧式 / 立式容器**（HORIZONTAL_VESSEL / VERTICAL_VESSEL）。
    板式塔（§2.3）/ 填料塔 / 球罐 / 反应器的顶层键集**不同**
    ⇒ ⇒ ⇒ 不在此模型里（铺开批另立）。
    """

    general: dict[str, Any] | None = Field(
        default=None,
        description="总述（item_number / service / specification / quantity / pid_no / position / operating_mode）",
        exclude_if=none_is_absent,
    )
    process_design: dict[str, Any] | None = Field(
        default=None,
        description="工艺设计（介质 / 流体特性 / 各相流量 / 温压 / 密度 / 停留时间 / 液位 / 保温类型 / 泄放设定压力）",
        exclude_if=none_is_absent,
    )
    mechanical_design: dict[str, Any] | None = Field(
        default=None,
        description="机械设计（规范 / 容器等级 / 设计温压 / 腐蚀裕量 / 封头 / 支撑 / 抗震 / 规范清单）",
        exclude_if=none_is_absent,
    )
    materials: dict[str, Any] | None = Field(
        default=None,
        description="材质（壳体 / 封头 / 夹套 / 接管 / 法兰 / 垫片 / 紧固件 / 鞍座 / 支撑圈 等）",
        exclude_if=none_is_absent,
    )
    fabrication_inspection: dict[str, Any] | None = Field(
        default=None,
        description="制造与检验（焊接规范 / 试块 / NDE / 焊后热处理 / 水压试验 / 气密试验 / 防腐 / 名牌）",
        exclude_if=none_is_absent,
    )
    weights: dict[str, Any] | None = Field(
        default=None,
        description="重量（金属 / 内件 / 平台爬梯 / 充水 / 发运 / 保温 / 非金属衬里 / 防火）",
        exclude_if=none_is_absent,
    )
    nozzles: list[Any] | None = Field(
        default=None, description="接管表", exclude_if=none_is_absent
    )
    remarks: list[Any] | None = Field(
        default=None, description="备注条目", exclude_if=none_is_absent
    )
    sketch_ref: str | None = Field(
        default=None, description="图纸引用", exclude_if=none_is_absent
    )


__all__ = [
    "FiltrationDataSheet",
    "CostEstDataSheet",
    "SepEquipDataSheet",
    "VesselDataSheet",
]
