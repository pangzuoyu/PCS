"""PCS-DICT-007 数据表子结构（批 4b · `TODO-026`）。

⚠️ **这文件是「客户端透传容器」的契约，不是服务端算出来的结果**：
`data_sheet_json` 这一列在全仓**没有任何服务端组装器**（冷却塔那列就是
客户端原样送进来、原样落库）⇒ ⇒ ⇒ 本文件只**声明顶层键**，
**不造值**。

⚠️ **顶层键集来自 DICT 原件，不是猜的**（真相源 = `spec/PCS-DICT-007*.md`）：

| 模型 | 结构名 | DICT 出处 | 顶层键数 |
|---|---|---|---|
| `FiltrationDataSheet` | `filtration_data_sheet_json` | 第九部分 §9.1 | 7 |
| `CostEstDataSheet` | `cost_estimate_json` | SUP-014 §2.1 | 7 |
| `SepEquipDataSheet` | `sep_equip_data_sheet_json` | 第八部分 | 6 |
| `VesselDataSheet` | `vessel_data_sheet_json` | 第二部分 §2.2 | 9 |
| `TrayColumnDataSheet` | `tray_column_data_sheet_json` | 第二部分 §2.3 | 15 |
| `SphericalTankDataSheet` | `spherical_tank_data_sheet_json` | 第二部分 §2.4 | 8 |
| `ReactorDataSheet` | `reactor_data_sheet_json` | 第二部分 §2.5 | 9 |
| `RestrictionDataSheet` | `restriction_orifice_datasheet_json` | SUP-013 §2.1 | 7 |
| `ValveDataSheet` | `valve_data_sheet_json` | SUP-004 §2.1 | 19 |
| `TurbineDataSheet` | `turbine_data_sheet_json` | SUP-006 §2.1 | 18 |

⚠️ **列名 ≠ 结构名**（常态）：列统一叫 `data_sheet_json`
（ALL-003 V3.3 §3.1 的列↔结构映射）⇒ ⇒ ⇒ 同一列可承载**多个结构**
⇒ ⇒ ⇒ VESSEL 那 4 个变体在契约里是**并集**（`VesselDataSheetAny`）。

⚠️ **`PACKED_COLUMN`（填料塔）不建模**：DICT-007 §2.1 的设备类型枚举里
有它，但 V2.0/V3.0 正文**没有对应结构章节** ⇒ ⇒ ⇒ **枚举有、结构无**
⇒ ⇒ ⇒ 不硬造（登记在 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`）。

⚠️ **本批只钉顶层键，叶子留 `dict` / `list`**（唯一例外 = CV）：
DICT 的叶子字段表很长（FILTRATION §9.1 一张表就有 40+ 叶子）⇒ 逐叶子
建模是**另一个工作量** ⇒ 已登记为**延后项**。
CV 例外：SUP-004 §2.2 有**完整叶子类型表**（19 顶层键 + 2 个嵌套对象）
⇒ ⇒ ⇒ **精确建模**。

⚠️ **枚举字段用 `str` 而非 `Literal`**（CV 的 `valve_type` / `flow_rating` /
`end_connection` / `seat_leakage`）：这是**客户端透传容器** ⇒ ⇒ ⇒ 严格枚举
会把客户端的合法新值挡在 422 门外 ⇒ ⇒ ⇒ 允许值写进 `description`
（SUP-004 §3.1~3.4）⇒ **前端可读、不拦客户端**。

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
    ⚠️ ALL-003 V3.3 §3.1 说 `sep_equip_results.data_sheet_json` 承载的是
    `venturi_scrubber_data_sheet_json`（SUP-013 §3.1 · 11 键）⇒ ⇒ ⇒ **两版
    键集不同** ⇒ ⇒ ⇒ 登记在
    `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md` §3。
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


# ───────────────────────────── VESSEL · 卧/立容器（DICT §2.2）────────────────────────────


class VesselDataSheet(PayloadBase):
    """`vessel_results.data_sheet_json` —— DICT-007 §2.2（9 顶层键）。

    ⚠️ **只覆盖卧式 / 立式容器**（HORIZONTAL_VESSEL / VERTICAL_VESSEL）。
    板式塔（§2.3）/ 球罐（§2.4）/ 反应器（§2.5）的顶层键集**不同**
    ⇒ ⇒ ⇒ 契约里用并集 `VesselDataSheetAny`（4 个变体）。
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


# ───────────────────────────── VESSEL · 板式塔（DICT §2.3）────────────────────────────


class TrayColumnDataSheet(PayloadBase):
    """`vessel_results.data_sheet_json`（板式塔变体）—— DICT-007 §2.3（15 顶层键）。"""

    general: dict[str, Any] | None = Field(
        default=None, description="总述", exclude_if=none_is_absent
    )
    process_operating: dict[str, Any] | None = Field(
        default=None, description="工艺操作", exclude_if=none_is_absent
    )
    tray_operating: list[Any] | None = Field(
        default=None, description="塔板操作数据表", exclude_if=none_is_absent
    )
    tray_efficiency: dict[str, Any] | None = Field(
        default=None, description="塔板效率", exclude_if=none_is_absent
    )
    hydraulics: list[Any] | None = Field(
        default=None, description="水力学数据表", exclude_if=none_is_absent
    )
    tray_structure: list[Any] | None = Field(
        default=None, description="塔板结构数据表", exclude_if=none_is_absent
    )
    tray_layout: dict[str, Any] | None = Field(
        default=None, description="塔板布置", exclude_if=none_is_absent
    )
    internals_specs: list[Any] | None = Field(
        default=None, description="内件规格", exclude_if=none_is_absent
    )
    mechanical_design: dict[str, Any] | None = Field(
        default=None, description="机械设计", exclude_if=none_is_absent
    )
    materials: dict[str, Any] | None = Field(
        default=None, description="材质", exclude_if=none_is_absent
    )
    fabrication_inspection: dict[str, Any] | None = Field(
        default=None, description="制造与检验", exclude_if=none_is_absent
    )
    weights: dict[str, Any] | None = Field(
        default=None, description="重量", exclude_if=none_is_absent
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


# ───────────────────────────── VESSEL · 球罐（DICT §2.4）────────────────────────────


class SphericalTankDataSheet(PayloadBase):
    """`vessel_results.data_sheet_json`（球罐变体）—— DICT-007 §2.4（8 顶层键）。"""

    general: dict[str, Any] | None = Field(
        default=None, description="总述", exclude_if=none_is_absent
    )
    process_design: dict[str, Any] | None = Field(
        default=None, description="工艺设计", exclude_if=none_is_absent
    )
    fire_protection: dict[str, Any] | None = Field(
        default=None, description="消防", exclude_if=none_is_absent
    )
    mechanical_design: dict[str, Any] | None = Field(
        default=None, description="机械设计", exclude_if=none_is_absent
    )
    materials: dict[str, Any] | None = Field(
        default=None, description="材质", exclude_if=none_is_absent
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


# ───────────────────────────── VESSEL · 反应器（DICT §2.5）────────────────────────────


class ReactorDataSheet(PayloadBase):
    """`vessel_results.data_sheet_json`（反应器变体）—— DICT-007 §2.5（9 顶层键）。

    ⚠️ **反应器没有 `sketch_ref`**（其余 3 档都有）⇒ 键集与 §2.2~2.4 不同。
    """

    general: dict[str, Any] | None = Field(
        default=None, description="总述", exclude_if=none_is_absent
    )
    process_operating: dict[str, Any] | None = Field(
        default=None, description="工艺操作", exclude_if=none_is_absent
    )
    catalyst_beds: dict[str, Any] | None = Field(
        default=None, description="催化剂床层", exclude_if=none_is_absent
    )
    construction: dict[str, Any] | None = Field(
        default=None, description="构造", exclude_if=none_is_absent
    )
    safety_valve: dict[str, Any] | None = Field(
        default=None, description="安全阀", exclude_if=none_is_absent
    )
    mechanical_design: dict[str, Any] | None = Field(
        default=None, description="机械设计", exclude_if=none_is_absent
    )
    insulation: dict[str, Any] | None = Field(
        default=None, description="保温", exclude_if=none_is_absent
    )
    platform: dict[str, Any] | None = Field(
        default=None,
        description="平台（layers / total_area_m2）",
        exclude_if=none_is_absent,
    )
    remarks: list[Any] | None = Field(
        default=None, description="备注条目", exclude_if=none_is_absent
    )


#: `vessel_results.data_sheet_json` 的**并集**类型 —— DICT-007 §2.1 的设备类型枚举
#: ⇒ 6 个设备类型映射到 **4 个结构**（卧/立容器共用 `vessel_data_sheet_json`）：
#:
#: | 设备类型 | 结构 |
#: |---|---|
#: | HORIZONTAL_VESSEL / VERTICAL_VESSEL | `vessel_data_sheet_json`（§2.2）|
#: | TRAY_COLUMN | `tray_column_data_sheet_json`（§2.3）|
#: | SPHERICAL_TANK | `spherical_tank_data_sheet_json`（§2.4）|
#: | REACTOR | `reactor_data_sheet_json`（§2.5）|
#:
#: ⚠️ **`PACKED_COLUMN`（填料塔）在 §2.1 枚举里有，但正文没有对应结构章节**
#: ⇒ ⇒ ⇒ **不硬造**（登记在 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`）。
#:
#: ⚠️ **Pydantic smart union 会挑「最匹配」的那个分支**（实测：4 个变体各自
#: 的载荷都选中自己那个分支）⇒ ⇒ ⇒ 落库内容逐字不变（`extra="allow"` 保留
#: 未知键 ⇒ 选错分支也不会丢键）。
VesselDataSheetAny = (
    VesselDataSheet | TrayColumnDataSheet | SphericalTankDataSheet | ReactorDataSheet
)


# ───────────────────────────── RESTRICTION（SUP-013 §2.1）─────────────────────────────


class RestrictionDataSheet(PayloadBase):
    """`restriction_results.data_sheet_json` —— SUP-013 §2.1（7 顶层键）。

    ⚠️ 结构名 = `restriction_orifice_datasheet_json`（DICT-007 §2.1 枚举），
    **列名仍是 `data_sheet_json`**（ALL-003 V3.3 §3.1 的映射）⇒ 列名 ≠ 结构名。
    """

    general: dict[str, Any] | None = Field(
        default=None,
        description="概要（tag_number / service / pid_no / location / line_no / line_size_dn / pipe_material / pipe_schedule / area_classification）",
        exclude_if=none_is_absent,
    )
    process_conditions: dict[str, Any] | None = Field(
        default=None,
        description="操作条件（介质 / 相态 / 三工况流量 / 压力 / 温度 / 粘度 / 密度 / 压缩系数 / 比热 / 允许压降 / 可结晶 / 导电率）",
        exclude_if=none_is_absent,
    )
    orifice_plate: dict[str, Any] | None = Field(
        default=None,
        description="孔板规格（元件类型 / 公称直径 / 计算标准 / 材质 / 厚度 / 孔径@20°C / β值 / 排污放空口 / 流量刻度 / 满量程差压 / 过程连接 / 法兰标准等级）",
        exclude_if=none_is_absent,
    )
    meter_run: dict[str, Any] | None = Field(
        default=None,
        description="测量直管段（直管段材质 / 上游直管段 / 下游直管段 / 过程连接）",
        exclude_if=none_is_absent,
    )
    options: dict[str, Any] | None = Field(
        default=None, description="选项", exclude_if=none_is_absent
    )
    purchase: dict[str, Any] | None = Field(
        default=None,
        description="采购（制造商 / 型号 / 请购单号 / 采购编号 / 项目号）",
        exclude_if=none_is_absent,
    )
    notes: list[Any] | None = Field(
        default=None, description="备注条目", exclude_if=none_is_absent
    )


# ───────────────────────────── CV 阀门数据表（SUP-004 §2.1）─────────────────────────────


class ValveDesignPressureTemp(PayloadBase):
    """阀门设计压力/温度（SUP-004 §2.1 `design_pressure_temp`）。"""

    pressure_mpag: float | None = Field(
        default=None, description="设计压力 MPaG", exclude_if=none_is_absent
    )
    temp_c: float | None = Field(
        default=None, description="设计温度 °C", exclude_if=none_is_absent
    )


class ValveMaterials(PayloadBase):
    """阀门 6 部件材质（SUP-004 §2.1 `materials`）。"""

    body: str | None = Field(
        default=None, description="阀体材质", exclude_if=none_is_absent
    )
    bonnet: str | None = Field(
        default=None, description="阀盖材质", exclude_if=none_is_absent
    )
    disc: str | None = Field(
        default=None, description="阀瓣/阀芯材质", exclude_if=none_is_absent
    )
    stem: str | None = Field(
        default=None, description="阀杆材质", exclude_if=none_is_absent
    )
    seat: str | None = Field(
        default=None, description="阀座材质", exclude_if=none_is_absent
    )
    packing: str | None = Field(
        default=None, description="盘根/填料材质", exclude_if=none_is_absent
    )


class ValveDataSheet(PayloadBase):
    """`cv_results.data_sheet_json` —— SUP-004 §2.1（19 顶层键）。

    ⚠️ **本模型精确建模叶子**（SUP-004 §2.2 有完整类型表）⇒ 与 FILTRATION /
    VESSEL 那几档（叶子留 dict/list）不同档。
    ⚠️ **枚举字段用 `str` 而非 `Literal`** —— 这是**客户端透传容器**
    ⇒ ⇒ ⇒ 严格枚举会把客户端的合法新值挡在 422 门外
    ⇒ ⇒ ⇒ 允许值写进 `description`（SUP-004 §3.1~3.4）。
    """

    item_no: int | None = Field(
        default=None, description="序号", exclude_if=none_is_absent
    )
    tag_no: str | None = Field(
        default=None, description="阀门位号", exclude_if=none_is_absent
    )
    application: str | None = Field(
        default=None, description="应用说明", exclude_if=none_is_absent
    )
    valve_type: str | None = Field(
        default=None,
        description="阀门类型（GLOBE / BALL / BUTTERFLY / GATE / CHECK / PLUG / DIAPHRAGM / NEEDLE）",
        exclude_if=none_is_absent,
    )
    quantity: int | None = Field(
        default=None, description="数量", exclude_if=none_is_absent
    )
    fluid_media: str | None = Field(
        default=None, description="流体介质", exclude_if=none_is_absent
    )
    design_pressure_temp: ValveDesignPressureTemp | None = Field(
        default=None,
        description="设计压力/温度（pressure_mpag / temp_c）",
        exclude_if=none_is_absent,
    )
    flow_rating: str | None = Field(
        default=None,
        description="流量特性（EQUAL_PERCENT / LINEAR / QUICK_OPEN）",
        exclude_if=none_is_absent,
    )
    end_connection: str | None = Field(
        default=None,
        description="连接方式（FLANGE / WAFER / WELD / THREAD）",
        exclude_if=none_is_absent,
    )
    design_code: str | None = Field(
        default=None,
        description="设计标准（ASME B16.34 / API 6D / GB/T 12224 等）",
        exclude_if=none_is_absent,
    )
    size: str | None = Field(
        default=None, description="公称尺寸（DN80 / NPS 3\"）", exclude_if=none_is_absent
    )
    figure_no: str | None = Field(
        default=None, description="阀门编号（制造商图号）", exclude_if=none_is_absent
    )
    ansi_rating: str | None = Field(
        default=None, description="压力等级（150# / 300# / 600# / 900#）", exclude_if=none_is_absent
    )
    seat_leakage: str | None = Field(
        default=None, description="泄漏等级（CLASS_I ~ CLASS_VI）", exclude_if=none_is_absent
    )
    materials: ValveMaterials | None = Field(
        default=None,
        description="材料（body / bonnet / disc / stem / seat / packing）",
        exclude_if=none_is_absent,
    )
    constructure: str | None = Field(
        default=None,
        description="结构形式（直通 / 角式 / 三通等）—— ⚠️ 键名沿用 DICT-007 原件拼写",
        exclude_if=none_is_absent,
    )
    operation: str | None = Field(
        default=None, description="操作方式（手动 / 电动 / 气动 / 液动）", exclude_if=none_is_absent
    )
    remarks: str | None = Field(
        default=None, description="备注", exclude_if=none_is_absent
    )
    data_source: str | None = Field(
        default=None, description="数据来源标记", exclude_if=none_is_absent
    )


# ───────────────────────────── PUMP 液力透平（SUP-006 §2.1）─────────────────────────────


class TurbineDataSheet(PayloadBase):
    """`pump_results.data_sheet_json` —— SUP-006 §2.1（18 顶层键）。

    ⚠️ **结构名 = `turbine_data_sheet_json`**：DICT-007 V3.0 §12.1 与
    ALL-003 V3.3 §3.1 都把**液力透平**的数据表映射到 `pump_results` 这一列
    ⇒ ⇒ ⇒ 列名 `data_sheet_json`、结构名 `turbine_data_sheet_json`。
    """

    general: dict[str, Any] | None = Field(
        default=None,
        description="概况（设备编号 / 服务 / 型号 / 数量 / PID / 管道号 / 操作方式 / 并联串联 / 泵位号 / 齿轮与电机与汽轮机位号 / 各数据表编号）",
        exclude_if=none_is_absent,
    )
    operating_conditions: dict[str, Any] | None = Field(
        default=None,
        description="操作条件（SOR / EOR / MAX 三工况：流量 / 扬程 / 介质 / 温压 / 转速 / NPSH）",
        exclude_if=none_is_absent,
    )
    site_utility: dict[str, Any] | None = Field(
        default=None,
        description="现场及公用工程条件（海拔 / 气压 / 风压 / 环境温湿度 / 防爆三级 / 电气区域）",
        exclude_if=none_is_absent,
    )
    construction: dict[str, Any] | None = Field(
        default=None,
        description="结构（API 610 BB5 / 外形 / 管口 / 法兰 / 支撑）",
        exclude_if=none_is_absent,
    )
    impeller_shaft: dict[str, Any] | None = Field(
        default=None,
        description="叶轮/轴（叶轮 / 轴径 / 跨距 / 材质）",
        exclude_if=none_is_absent,
    )
    coupling: dict[str, Any] | None = Field(
        default=None, description="联轴器（API 671）", exclude_if=none_is_absent
    )
    bearings_lubrication: dict[str, Any] | None = Field(
        default=None, description="轴承及润滑（API 610 压力润滑）", exclude_if=none_is_absent
    )
    mechanical_seal: dict[str, Any] | None = Field(
        default=None,
        description="机械密封（API 682 + Plan 23/53B 冲洗方案）",
        exclude_if=none_is_absent,
    )
    instrumentation: dict[str, Any] | None = Field(
        default=None,
        description="仪表（API 670 振动监测 / 温度 / 压力）",
        exclude_if=none_is_absent,
    )
    cooling_steam_piping: dict[str, Any] | None = Field(
        default=None,
        description="冷却水和蒸汽管路（Plan / 冷却水 / 蒸汽）",
        exclude_if=none_is_absent,
    )
    driver: dict[str, Any] | None = Field(
        default=None,
        description="驱动机（电机 / 汽轮机：型号 / 功率 / 防护等级）",
        exclude_if=none_is_absent,
    )
    performance: dict[str, Any] | None = Field(
        default=None, description="性能（NPSHr / 优先工作区 / 效率曲线）", exclude_if=none_is_absent
    )
    test_inspection: dict[str, Any] | None = Field(
        default=None,
        description="试验和检验（6 项试验 + 4 类 NDE + 锻铸件检查）",
        exclude_if=none_is_absent,
    )
    materials: dict[str, Any] | None = Field(
        default=None, description="材料（A-7 级材质等级）", exclude_if=none_is_absent
    )
    scope_of_supply: dict[str, Any] | None = Field(
        default=None, description="供货范围（15 项清单）", exclude_if=none_is_absent
    )
    weight_contour: dict[str, Any] | None = Field(
        default=None, description="质量及外形", exclude_if=none_is_absent
    )
    notes: list[Any] | None = Field(
        default=None, description="备注条目", exclude_if=none_is_absent
    )
    field_annotations: dict[str, Any] | None = Field(
        default=None, description="字段来源标记", exclude_if=none_is_absent
    )


__all__ = [
    "FiltrationDataSheet",
    "CostEstDataSheet",
    "SepEquipDataSheet",
    "VesselDataSheet",
    "TrayColumnDataSheet",
    "SphericalTankDataSheet",
    "ReactorDataSheet",
    "VesselDataSheetAny",
    "RestrictionDataSheet",
    "ValveDesignPressureTemp",
    "ValveMaterials",
    "ValveDataSheet",
    "TurbineDataSheet",
]
