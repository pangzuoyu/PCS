"""BEDD 文档结构（P10-H · T2 · TODO-195 · SPEC §7.5）。

## 为什么是这 9 个分组

`docs/PCS-UI-SPEC.md` §7.5「BEDD 编辑：分组 Tab」逐字给了 Tab 表：

| Tab | 内容 |
|---|---|
| 气象 | 温度/湿度/气压/风/降雨/雪/蒸发/雷暴/雾/日照/太阳辐射/土壤/粉尘/海拔 |
| 水文地质 | 潮汐/河流/地质 |
| 地震 | 设防烈度/加速度/分组/场地类别 |
| 公用工程 | 蒸汽/水/空气/氮气/燃料气/燃料油/氢气/化学品/导热油/凝液/电气 |
| 排放限值 | 气体/焚烧/粉尘/废水/噪声/工作区空气 |
| 设计准则 | 设计寿命/操作/运输/噪声 |
| 安全消防 | 消防泵/消防车/泡沫/喷淋/探测/隔离阀/安全淋浴 |
| 火炬 | 背压/辐射 |
| 界面条件 | 进出界区条件表 |

⇒ ⇒ **本模块是那份表的唯一机器可读副本** ⇒ ⇒ 校验（模型）与表单渲染
（uiSchema）**从同一份来** ⇒ ⇒ 不会漂。

## 人裁（2026-11-23）

「BEDD 存什么？」⇒ ⇒ **按 SPEC：9 个分组**（不是前端 /bedd 页画的那套
「章节 + 签名」）⇒ ⇒ 前端那一页要改成分组表单。

## 为什么模型是**动态生成**的

字段清单（`BEDD_FIELDS`）是 SPEC 的抄本 ⇒ ⇒ 抄两遍（模型 + 表单）必然漂
⇒ ⇒ 这里用 `pydantic.create_model` **从同一张表**生成 9 个分组模型
⇒ ⇒ 模型与表单**同一份真相源**。

⚠️ **动态模型也要进 OpenAPI**（`components.schemas`）—— FastAPI / pydantic
会自动收进去 ⇒ ⇒ 前端 `openapi-typescript` 拿得到**具名类型**（不是裸 dict）
⇒ ⇒ 也不给「裸载荷字段」闸（`check_openapi_payload_coverage.py`）添债。

## 值为什么大多是「文本」

SPEC **没有给字段类型**（§7.5 只给字段名）⇒ ⇒ 编造类型就是**猜**
⇒ ⇒ 只把**明确是量**的字段（温度/压力/加速度/噪声/寿命/背压/辐射…）定成
数字，其余按**文本**（可填「厂区自产 / 外购」「详见附件」）。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

#: 字段类型：数字 / 文本 / 公用工程物流清单 / 电力规格清单。
BeddFieldKind = Literal["number", "text", "utility_streams", "electrical_specs"]

UtilityCategory = Literal[
    "STEAM",
    "CONDENSATE",
    "WATER",
    "AIR",
    "NITROGEN",
    "FUEL_GAS",
    "NATURAL_GAS",
    "FUEL_OIL",
    "HYDROGEN",
    "CAUSTIC",
    "MDEA",
    "HOT_OIL",
    "OTHER",
]


class UtilityStreamSpec(BaseModel):
    """BEDD 公用工程条件 → 批准后生成/同步为项目物流的规格。

    `key` 是稳定引用键；批准发布时生成物流号 `stream_name`（缺省为
    `BEDD-UTL-{key}`），BEDD 表/设备可按该物流号引用。
    """

    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    name: str = Field(..., min_length=1, max_length=120)
    category: UtilityCategory = "OTHER"
    stream_name: str | None = Field(default=None, max_length=100)
    phase: Literal["VAPOR", "LIQUID", "MIXED", "SOLID"] | None = None
    temp: float | None = Field(default=None, description="操作温度 °C")
    press: float | None = Field(default=None, description="操作压力 MPaG")
    temp_design: float | None = Field(default=None, description="设计温度 °C")
    press_design: float | None = Field(default=None, description="设计压力 MPaG")
    mass_flow: float | None = Field(default=None, description="质量流量 kg/h")
    standard_flow: float | None = Field(default=None, description="标况体积流量 Nm³/h")
    volumetric_flow: float | None = Field(default=None, description="工况体积流量 m³/h")
    molecular_weight: float | None = Field(default=None, description="分子量 kg/kmol")
    density: float | None = Field(default=None, description="密度 kg/m³")
    composition_json: dict[str, float] | None = Field(default=None, description="组成（组分→分数）")
    quality: str | None = Field(default=None, max_length=2000, description="质量/品质指标")
    notes: str | None = Field(default=None, max_length=2000)
    extra_specs: dict[str, float] | None = Field(
        default=None, description="扩展设计条件（如温度/压力上下限）"
    )


class ElectricalSpec(BaseModel):
    """BEDD 电力规格定义；设备动力配置可直接按 `key` 引用。"""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    name: str = Field(..., min_length=1, max_length=120)
    load_type: str | None = Field(
        default=None, max_length=120, description="负荷类别（电机/照明/仪表/UPS 等）"
    )
    min_power_kw: float | None = None
    max_power_kw: float | None = None
    voltage_v: float | None = Field(default=None, description="主电压 V")
    secondary_voltage_v: float | None = Field(default=None, description="次电压 V")
    phases: int | None = Field(default=None, ge=1, le=3)
    wires: int | None = Field(default=None, ge=1, le=5)
    frequency_hz: float | None = None
    earthing: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)

#: 分组 key → ((字段 key, 中文标签, 控件类型, 字段类型, **canonical 单位**), ...)
#:
#: 控件类型取 `ui_schema_service.Widget` 的字面量（Input / NumberInput /
#: TextArea / Select）⇒ ⇒ 前端 SchemaForm 直接认。
#:
#: ⚠️ **第五个元素 = canonical 单位**（机器可读 · P10-K · W-1）⇒ ⇒ ⇒
#: **单位不再写在标签里** ⇒ ⇒ ⇒ 理由：标签里带单位 ⇒ ⇒ ⇒ 换算只能改字符串
#: ⇒ ⇒ ⇒ 而「US 模式下标签还写 kPa、值是 psi」= **双重单位 / 假标签**
#: ⇒ ⇒ ⇒ 标签的渲染由前端拼 `unit`（SI）或 `unit_display.display_unit`（US）。
#:
#: ⚠️ **canonical 单位 = 存储单位**（**恒 SI**）⇒ ⇒ ⇒ `None` = **无单位**
#: （介质、类别这类**本来就没有数可换**的字段）。
BeddFieldUnit = str | None

BEDD_FIELDS: dict[str, tuple[tuple[str, str, str, BeddFieldKind, BeddFieldUnit], ...]] = {
    "meteorology": (
        ("temperature", "温度", "NumberInput", "number", "degC"),
        ("humidity", "湿度", "NumberInput", "number", "%"),
        ("pressure", "气压", "NumberInput", "number", "kPa"),
        ("wind", "风", "NumberInput", "number", "m/s"),
        ("rainfall", "降雨", "NumberInput", "number", "mm/a"),
        ("snowfall", "雪", "NumberInput", "number", "mm/a"),
        ("evaporation", "蒸发", "NumberInput", "number", "mm/a"),
        ("thunderstorm", "雷暴", "NumberInput", "number", "d/a"),
        ("fog", "雾", "NumberInput", "number", "d/a"),
        ("sunshine", "日照", "NumberInput", "number", "h/a"),
        ("solar_radiation", "太阳辐射", "NumberInput", "number", "W/m2"),
        ("soil", "土壤", "TextArea", "text", None),
        ("dust", "粉尘", "Input", "text", None),
        ("altitude", "海拔", "NumberInput", "number", "m"),
        ("temperature_max", "极端最高气温", "NumberInput", "number", "degC"),
        ("temperature_min", "极端最低气温", "NumberInput", "number", "degC"),
        ("temperature_coldest_month", "最冷月平均气温", "NumberInput", "number", "degC"),
        ("temperature_hottest_month", "最热月平均气温", "NumberInput", "number", "degC"),
        ("humidity_hottest_month", "最热月平均相对湿度", "NumberInput", "number", "%"),
        ("humidity_coldest_month", "最冷月平均相对湿度", "NumberInput", "number", "%"),
        ("humidity_max_monthly", "月平均相对湿度最大值", "NumberInput", "number", "%"),
        ("humidity_min_monthly", "月平均相对湿度最小值", "NumberInput", "number", "%"),
        ("dry_bulb_temp_summer", "夏季空调室外计算干球温度", "NumberInput", "number", "degC"),
        ("humidity_design_summer", "夏季空调室外计算相对湿度", "NumberInput", "number", "%"),
        ("dry_bulb_temp_winter", "冬季空调室外计算干球温度", "NumberInput", "number", "degC"),
        ("humidity_design_winter", "冬季空调室外计算相对湿度", "NumberInput", "number", "%"),
        ("pressure_max", "极端最高气压", "NumberInput", "number", "kPa"),
        ("pressure_min", "极端最低气压", "NumberInput", "number", "kPa"),
        ("pressure_summer", "夏季平均气压", "NumberInput", "number", "kPa"),
        ("pressure_winter", "冬季平均气压", "NumberInput", "number", "kPa"),
        ("rainfall_24h", "24小时最大降雨", "NumberInput", "number", "mm"),
        ("rainfall_1h", "1小时最大降雨", "NumberInput", "number", "mm"),
        ("snow_pressure", "基本雪压", "NumberInput", "number", "kPa"),
        ("snow_depth_max", "最大积雪深度", "NumberInput", "number", "mm"),
        ("wind_instant_max", "瞬时最大风速", "NumberInput", "number", "m/s"),
        ("wind_pressure", "基本风压", "NumberInput", "number", "kPa"),
        ("wind_direction", "主导风向", "Input", "text", None),
        ("frost_depth", "冻土深度", "NumberInput", "number", "m"),
        ("temperature_min_monthly", "月平均气温最低值", "NumberInput", "number", "degC"),
        ("wind_summer", "夏季平均风速", "NumberInput", "number", "m/s"),
        ("wind_winter", "冬季平均风速", "NumberInput", "number", "m/s"),
        ("wind_typhoon_max", "最大台风平均风速", "NumberInput", "number", "m/s"),
        ("wind_frequency", "主导风向频率", "NumberInput", "number", "%"),
        ("wind_direction_secondary", "次主导风向", "Input", "text", None),
        ("wind_direction_summer", "夏季主导风向", "Input", "text", None),
        ("wind_direction_winter", "冬季主导风向", "Input", "text", None),
        ("terrain_roughness", "地面粗糙度类别", "Input", "text", None),
        ("rainfall_annual_max", "年最大降雨量", "NumberInput", "number", "mm"),
        ("rainfall_annual_min", "年最小降雨量", "NumberInput", "number", "mm"),
        ("rainfall_30min", "30分钟最大降雨", "NumberInput", "number", "mm"),
        ("rainfall_20min", "20分钟最大降雨", "NumberInput", "number", "mm"),
        ("rainfall_10min", "10分钟最大降雨", "NumberInput", "number", "mm"),
        ("rainfall_5d", "5天最大降雨", "NumberInput", "number", "mm"),
        ("rainfall_days", "年平均降雨日数", "NumberInput", "number", "d/a"),
        ("rainfall_continuous_days", "最长连续降雨日数", "NumberInput", "number", "d"),
        ("rainfall_formula", "降雨强度公式说明", "TextArea", "text", None),
        ("evaporation_max_monthly", "月最大蒸发量", "NumberInput", "number", "mm"),
        ("evaporation_min_monthly", "月最小蒸发量", "NumberInput", "number", "mm"),
        ("snowfall_days_avg", "年平均降雪日数", "NumberInput", "number", "d/a"),
        ("snowfall_days_max", "最大降雪日数", "NumberInput", "number", "d/a"),
        ("snowfall_days_min", "最小降雪日数", "NumberInput", "number", "d/a"),
        ("snow_pressure_100", "基本雪压百年值", "NumberInput", "number", "kPa"),
        ("snow_load_note", "雪荷载采用说明", "TextArea", "text", None),
        ("thunderstorm_max", "最大雷暴日数", "NumberInput", "number", "d/a"),
        ("thunderstorm_min", "最小雷暴日数", "NumberInput", "number", "d/a"),
        ("fog_max", "最大雾日数", "NumberInput", "number", "d/a"),
        ("sunshine_max", "年最大日照时数", "NumberInput", "number", "h/a"),
        ("frost_days", "年平均霜期", "NumberInput", "number", "d/a"),
        ("typhoon", "台风", "TextArea", "text", None),
        ("climate_summary", "气候概况", "TextArea", "text", None),
        ("wind_notes", "风条件说明", "TextArea", "text", None),
        ("snow_depth_note", "最大积雪深度说明", "TextArea", "text", None),
    ),
    "hydrology_geology": (
        ("tidal", "潮汐", "TextArea", "text", None),
        ("river", "河流", "TextArea", "text", None),
        ("geology", "地质", "TextArea", "text", None),
        ("groundwater_depth", "地下水深度", "NumberInput", "number", "m"),
        ("geography", "地理位置", "TextArea", "text", None),
        ("tidal_datum", "潮位基准", "Input", "text", None),
        ("tidal_diff_avg", "年平均潮差", "NumberInput", "number", "m"),
        ("tidal_diff_max", "最大潮差", "NumberInput", "number", "m"),
        ("tidal_high_avg", "年平均高潮位", "NumberInput", "number", "m"),
        ("tidal_low_avg", "年平均低潮位", "NumberInput", "number", "m"),
        ("tidal_mean", "平均潮位", "NumberInput", "number", "m"),
        ("tidal_max_recorded", "历史最高潮位", "NumberInput", "number", "m"),
        ("tidal_min_recorded", "历史最低潮位", "NumberInput", "number", "m"),
        ("tidal_flood_duration", "年平均涨潮历时", "NumberInput", "number", "h"),
        ("tidal_ebb_duration", "年平均落潮历时", "NumberInput", "number", "h"),
        ("tidal_design_max_0y", "设计最高潮位0年重现期", "NumberInput", "number", "m"),
        ("tidal_design_max_100y", "设计最高潮位100年重现期", "NumberInput", "number", "m"),
        ("tidal_design_max_200y", "设计最高潮位200年重现期", "NumberInput", "number", "m"),
    ),
    "seismic": (
        ("intensity", "设防烈度", "Input", "text", None),
        ("acceleration", "加速度", "NumberInput", "number", "g"),
        ("group", "分组", "Input", "text", None),
        ("site_category", "场地类别", "Input", "text", None),
    ),
    "utilities": (
        ("utility_streams", "公用工程物流", "UtilityStreams", "utility_streams", None),
        ("electrical_specs", "电力规格定义", "ElectricalSpecs", "electrical_specs", None),
        ("electrical_frequency", "供电频率", "NumberInput", "number", "Hz"),
        ("electrical_voltage_variation", "电压允许波动", "NumberInput", "number", "%"),
        ("electrical_frequency_variation", "频率允许波动", "NumberInput", "number", "%"),
        ("motor_hv_threshold_kw", "高压电机功率阈值", "NumberInput", "number", "kW"),
        ("motor_hv_voltage", "高压电机电压", "NumberInput", "number", "V"),
        ("motor_lv_voltage", "低压电机电压", "NumberInput", "number", "V"),
        ("motor_small_threshold_kw", "小功率电机阈值", "NumberInput", "number", "kW"),
        ("motor_small_voltage", "小功率电机电压", "NumberInput", "number", "V"),
        ("lighting_voltage", "照明电压", "NumberInput", "number", "V"),
        ("instrument_ac_voltage", "仪表交流电压", "NumberInput", "number", "V"),
        ("instrument_dc_voltage", "仪表直流电压", "NumberInput", "number", "V"),
        ("ups_output_voltage", "UPS/EPS 输出电压", "NumberInput", "number", "V"),
        ("control_dc_voltage", "控制直流电压", "NumberInput", "number", "V"),
        ("motor_environment", "电机环境条件", "TextArea", "text", None),
        ("steam", "蒸汽（原始文本）", "TextArea", "text", None),
        ("water", "水", "TextArea", "text", None),
        ("air", "空气", "TextArea", "text", None),
        ("nitrogen", "氮气", "TextArea", "text", None),
        ("fuel_gas", "燃料气", "TextArea", "text", None),
        ("fuel_oil", "燃料油", "TextArea", "text", None),
        ("hydrogen", "氢气", "TextArea", "text", None),
        ("chemicals", "化学品", "TextArea", "text", None),
        ("heat_transfer_oil", "导热油", "TextArea", "text", None),
        ("condensate", "凝液", "TextArea", "text", None),
        ("electrical", "电气", "TextArea", "text", None),
        ("raw_water", "原水", "TextArea", "text", None),
        ("process_water", "生产给水", "TextArea", "text", None),
        ("cooling_water", "循环冷却水", "TextArea", "text", None),
        ("potable_water", "生活给水", "TextArea", "text", None),
        ("fire_water", "消防给水", "TextArea", "text", None),
        ("demineralized_water", "除盐水", "TextArea", "text", None),
        ("deaerated_water", "除氧水", "TextArea", "text", None),
        ("natural_gas", "天然气", "TextArea", "text", None),
        ("caustic", "碱液", "TextArea", "text", None),
        ("mdea", "MDEA", "TextArea", "text", None),
        ("instrument_air", "净化压缩空气", "TextArea", "text", None),
        ("process_fluids", "工艺流体", "TextArea", "text", None),
        ("general_notes", "公用工程总说明", "TextArea", "text", None),
        ("electrical_supply_voltage", "供电电源电压", "NumberInput", "number", "V"),
    ),
    "emission_limits": (
        ("gas", "气体", "TextArea", "text", None),
        ("incineration", "焚烧", "TextArea", "text", None),
        ("dust", "粉尘", "TextArea", "text", None),
        ("wastewater", "废水", "TextArea", "text", None),
        ("noise", "噪声", "TextArea", "text", None),
        ("workplace_air", "工作区空气", "TextArea", "text", None),
        ("solid_waste", "固体废物", "TextArea", "text", None),
    ),
    "design_criteria": (
        ("design_life", "设计寿命", "NumberInput", "number", "a"),
        ("operation", "操作", "TextArea", "text", None),
        ("transportation", "运输", "TextArea", "text", None),
        ("noise", "噪声", "NumberInput", "number", "dB"),
        ("codes_standards", "标准规范", "TextArea", "text", None),
        ("production_profile", "生产概况", "TextArea", "text", None),
        ("operability", "可操作性要求", "TextArea", "text", None),
        ("maintainability", "可维护性", "TextArea", "text", None),
        ("sparing", "备品备件", "TextArea", "text", None),
        ("instrumentation_control", "仪表控制", "TextArea", "text", None),
        ("telecommunication", "通信", "TextArea", "text", None),
        ("discipline_criteria", "专业设计准则", "TextArea", "text", None),
        ("design_life_detail", "设计寿命明细", "TextArea", "text", None),
        ("annual_hours", "年运行小时基准", "NumberInput", "number", "h/a"),
        ("operation_hours", "设计年运行小时", "NumberInput", "number", "h/a"),
        ("operation_availability", "操作可用率", "NumberInput", "number", "%"),
    ),
    "safety_fire": (
        ("fire_fighting", "消防系统", "TextArea", "text", None),
        ("fire_pump", "消防泵", "TextArea", "text", None),
        ("fire_truck", "消防车", "TextArea", "text", None),
        ("foam", "泡沫", "TextArea", "text", None),
        ("sprinkler", "喷淋", "TextArea", "text", None),
        ("detection", "探测", "TextArea", "text", None),
        ("isolation_valve", "隔离阀", "TextArea", "text", None),
        ("safety_shower", "安全淋浴", "TextArea", "text", None),
        ("fire_proofing", "防火", "TextArea", "text", None),
        ("pressure_relieving", "泄压排放", "TextArea", "text", None),
        ("anti_seep", "防渗", "TextArea", "text", None),
        ("greening", "绿化", "TextArea", "text", None),
    ),
    "flare": (
        ("back_pressure", "背压", "NumberInput", "number", "kPa"),
        ("radiation", "辐射", "NumberInput", "number", "kW/m2"),
        ("allowable_radiation_personnel", "人员允许辐射", "NumberInput", "number", "kW/m2"),
        ("allowable_radiation_emergency", "紧急允许辐射", "NumberInput", "number", "kW/m2"),
        ("allowable_radiation_property_line", "厂界允许辐射", "NumberInput", "number", "kW/m2"),
        ("net_heating_value", "净热值 HVn", "NumberInput", "number", "MJ/Nm3"),
        ("lel", "爆炸下限 LEL", "NumberInput", "number", "%v/v"),
        ("specific_heat_ratio", "比热比 k", "NumberInput", "number", None),
        ("fraction_radiated", "辐射分率 F", "NumberInput", "number", None),
        ("transmissivity", "大气透射率 τ", "NumberInput", "number", None),
        ("tip_mach", "火炬头马赫数", "NumberInput", "number", None),
        ("tip_pressure", "火炬头压力", "NumberInput", "number", "kPa(abs)"),
        ("flare_height", "火炬高度", "NumberInput", "number", "m"),
        ("flare_tip_diameter", "火炬头直径", "NumberInput", "number", "m"),
        ("flare_flow", "最大泄放气量", "NumberInput", "number", "Sm3/h"),
        ("flare_mw", "泄放气分子量", "NumberInput", "number", "kg/kmol"),
        ("flare_temp", "泄放气温度", "NumberInput", "number", "degC"),
        ("header_inner_diameter", "总管内径", "NumberInput", "number", "mm"),
        ("pipe_roughness", "管道粗糙度", "NumberInput", "number", "mm"),
        ("header_length", "总管长度", "NumberInput", "number", "m"),
        ("vessel_diameter", "KOD 直径", "NumberInput", "number", "m"),
        ("vessel_length", "KOD 长度", "NumberInput", "number", "m"),
        ("droplet_diameter", "液滴直径", "NumberInput", "number", "micron"),
        ("liquid_holdup", "液体停留时间", "NumberInput", "number", "min"),
        ("slops_volume", "污油体积", "NumberInput", "number", "m3"),
        ("drag_coefficient", "液滴拖曳系数", "NumberInput", "number", None),
    ),
    "interface_conditions": (
        ("inlet", "进界区条件表", "TextArea", "text", None),
        ("outlet", "出界区条件表", "TextArea", "text", None),
    ),
}

#: 旧版粗粒度公用工程文本字段：仍接收（兼容历史/导入原文），但界面改为结构化编辑。
LEGACY_UTILITY_FIELDS: frozenset[str] = frozenset({
    "steam", "water", "air", "nitrogen", "fuel_gas", "fuel_oil", "hydrogen",
    "chemicals", "heat_transfer_oil", "condensate", "electrical", "raw_water",
    "process_water", "cooling_water", "potable_water", "fire_water",
    "demineralized_water", "deaerated_water", "natural_gas", "caustic", "mdea",
    "instrument_air", "process_fluids",
})

#: 分组 key → 中文 Tab 名（SPEC §7.5 的 Tab 表）。
BEDD_GROUP_LABELS: dict[str, str] = {
    "meteorology": "气象",
    "hydrology_geology": "水文地质",
    "seismic": "地震",
    "utilities": "公用工程",
    "emission_limits": "排放限值",
    "design_criteria": "设计准则",
    "safety_fire": "安全消防",
    "flare": "火炬",
    "interface_conditions": "界面条件",
}

#: 分组顺序 = SPEC 的 Tab 顺序。
BEDD_GROUP_ORDER: tuple[str, ...] = tuple(BEDD_GROUP_LABELS)


def _field_annotation(kind: BeddFieldKind) -> Any:
    if kind == "number":
        return float | None
    if kind == "utility_streams":
        return list[UtilityStreamSpec] | None
    if kind == "electrical_specs":
        return list[ElectricalSpec] | None
    return str | None


def _group_model(group_key: str) -> type[BaseModel]:
    """按字段表生成一个分组模型（`extra="forbid"` ⇒ ⇒ 未知字段 ⇒ 422）。"""
    fields: dict[str, Any] = {}
    for field_key, _label, _widget, kind, _unit in BEDD_FIELDS[group_key]:
        annotation = _field_annotation(kind)
        fields[field_key] = (annotation, Field(default=None))
    model = create_model(
        f"Bedd{_camel(group_key)}",
        __config__=ConfigDict(extra="forbid"),
        **fields,
    )
    model.__doc__ = f"BEDD 分组「{BEDD_GROUP_LABELS[group_key]}」（SPEC §7.5）。"
    return model


def _camel(group_key: str) -> str:
    return "".join(part.capitalize() for part in group_key.split("_"))


#: 分组模型（`BEDD_FIELDS` 生成 ⇒ ⇒ 与表单同一份真相源）。
BEDD_GROUP_MODELS: dict[str, type[BaseModel]] = {
    group_key: _group_model(group_key) for group_key in BEDD_FIELDS
}


#: BEDD 文档（9 个分组 ⇒ ⇒ 每组一个可选的分组模型）。
#:
#: ⚠️ **结构由模型保证**：未知分组 / 未知字段 ⇒ **422**
#: （`extra="forbid"` ⇒ ⇒ 不静默丢字段）。
#:
#: ⚠️ **也是动态生成的** —— 分组清单只有 `BEDD_FIELDS` 一份 ⇒ ⇒ 手写一遍
#: 就会漂（多一个分组忘了加字段 ⇒ ⇒ 那个分组永远收不到值）。
BeddDocument = create_model(
    "BeddDocument",
    __config__=ConfigDict(extra="forbid"),
    **{
        group_key: (BEDD_GROUP_MODELS[group_key] | None, Field(default=None))
        for group_key in BEDD_FIELDS
    },
)
BeddDocument.__doc__ = "BEDD 文档（9 个分组 · SPEC §7.5）。"


class BeddResponse(BaseModel):
    """`GET /projects/{project_id}/bedd` 响应。"""

    model_config = ConfigDict(from_attributes=True)

    project_id: str
    document: BeddDocument = Field(
        default_factory=BeddDocument, description="BEDD 文档（9 个分组）"
    )
    updated_at: str | None = Field(
        default=None, description="项目行的更新时间（bedd_json 的写入时刻）"
    )
    active_version_no: int | None = Field(
        default=None, description="当前生效版本号（未走版本流程的旧数据为 None）"
    )
    active_applied_at: str | None = Field(
        default=None, description="当前生效版本的批准发布时间"
    )
    pending_revision: BeddRevisionSummary | None = Field(
        default=None, description="待处理版本（DRAFT / IN_APPROVAL / CHECK_REJECTED）"
    )


class BeddChangeItem(BaseModel):
    """BEDD 文档变化项（diff / 审批预览用）。"""

    group: str
    group_label: str
    field: str
    label: str
    old_value: Any = None
    new_value: Any = None
    change_type: Literal["added", "changed", "removed"]


class BeddRevisionCreateRequest(BaseModel):
    """`POST /projects/{project_id}/bedd/revisions` 请求体。"""

    model_config = ConfigDict(extra="forbid")

    document: BeddDocument
    source_type: Literal["IMPORT", "MANUAL"] = "IMPORT"
    source_filename: str | None = Field(default=None, max_length=255)
    source_format: str | None = Field(default=None, max_length=10)
    source_extract: dict[str, Any] | None = None
    warnings: list[dict[str, str]] | None = None


class BeddRevisionSummary(BaseModel):
    """BEDD 版本摘要（列表 / 待批横幅）。"""

    revision_id: str
    project_id: str
    version_no: int
    base_version_no: int | None = None
    sign_status: str
    source_type: str
    source_filename: str | None = None
    source_format: str | None = None
    change_count: int = 0
    created_at: str | None = None
    applied_at: str | None = None
    approval_step: int | None = None
    approval_depth: int = 1
    approval_role: str | None = None


class BeddRevisionResponse(BeddRevisionSummary):
    """BEDD 版本详情（含文档快照与变化项）。"""

    document: BeddDocument = Field(default_factory=BeddDocument)
    diff: list[BeddChangeItem] = Field(default_factory=list)
    source_extract: dict[str, Any] | None = None
    record_hash: str = ""


class BeddRevisionListResponse(BaseModel):
    """`GET /projects/{project_id}/bedd/revisions` 响应。"""

    project_id: str
    total: int
    items: list[BeddRevisionSummary] = Field(default_factory=list)


class BeddImportPreviewResponse(BaseModel):
    """`POST /projects/{project_id}/bedd/import/preview` 响应（不落库）。"""

    source_filename: str
    format: str
    proposed_document: BeddDocument = Field(default_factory=BeddDocument)
    diff: list[BeddChangeItem] = Field(default_factory=list)
    warnings: list[dict[str, str]] = Field(default_factory=list)
    source_extract: dict[str, Any] | None = None

BeddResponse.model_rebuild()
