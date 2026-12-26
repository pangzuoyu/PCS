"""BEDD/BOD 导入规则表：标签/章节 → 字段、数值解析与单位换算。"""

# ruff: noqa: E501 —— 字段别名/章节关键词是数据表，长行保持成对可读
from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.schemas.bedd import BEDD_FIELDS

# ---------------------------------------------------------------------------
# 文本规范化
# ---------------------------------------------------------------------------


def normalize_text(value: Any) -> str:
    """全半角统一、压缩空白、去掉不可见控制字符。"""
    text = "" if value is None else str(value)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u00a0", " ").replace("\u3000", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize_label(value: Any) -> str:
    text = normalize_text(value).lower()
    return text.strip(" \t:：,，;；")


def normalize_unit(unit: str | None) -> str:
    if not unit:
        return ""
    u = normalize_text(unit).lower()
    u = u.replace("°", "deg").replace("º", "deg")
    u = u.replace("³", "3").replace("²", "2")
    u = u.replace("℃", "degc").replace("℉", "degf")
    u = u.replace("•", ".").replace("·", ".")
    u = u.replace("／", "/").replace("＊", "*")
    u = u.replace(" ", "")
    u = u.strip("()[]{}.,;:：，；")
    aliases = {
        "oc": "degc",
        "°c": "degc",
        "c": "degc",
        "of": "degf",
        "°f": "degf",
        "f": "degf",
        "k": "k",
        "pa": "pa",
        "kpa": "kpa",
        "kpaa": "kpa",
        "mpa": "mpa",
        "bar": "bar",
        "mbar": "mbar",
        "psi": "psi",
        "kg/cm2": "kg/cm2",
        "kgf/cm2": "kg/cm2",
        "mmh2o": "mmh2o",
        "mmhg": "mmhg",
        "kn/m2": "kn/m2",
        "kn/m²": "kn/m2",
        "kg/m2": "kg/m2",
        "pa(a)": "pa",
        "kpa(a)": "kpa",
        "mm/year": "mm/a",
        "mm/yr": "mm/a",
        "mm/y": "mm/a",
        "mmperyear": "mm/a",
        "m/year": "m/a",
        "m/yr": "m/a",
        "year": "a",
        "years": "a",
        "yrs": "a",
        "yr": "a",
        "y": "a",
        "days": "d",
        "day": "d",
        "hours": "h",
        "hour": "h",
        "hrs": "h",
        "hr": "h",
        "km/h": "km/h",
        "kph": "km/h",
        "m/s": "m/s",
        "m/s2": "m/s2",
        "m/s²": "m/s2",
        "gal": "gal",
        "kw/m2": "kw/m2",
        "w/m2": "w/m2",
        "mj/m2/a": "mj/m2/a",
        "cm": "cm",
        "mm": "mm",
        "m": "m",
        "km": "km",
        "ft": "ft",
        "db": "db",
        "db(a)": "db",
        "dba": "db",
        "%": "%",
        "percent": "%",
        "months": "months",
        "month": "months",
        "mo": "months",
    }
    return aliases.get(u, u)


# ---------------------------------------------------------------------------
# 数值标签规则：(标签正则, group, field)
# ---------------------------------------------------------------------------

# 这些标签与某条数值规则部分相似，但不应写入该数值字段
IGNORED_NUMERIC_PATTERNS: tuple[str, ...] = (
    r"soil\s+monthly\s+average\s+temperature|土壤最热月平均温度",
    r"average\s+(?:minimum|maximum)\s+temperature\s+for\s+a\s+(?:coldest|hottest)\s+month",
    r"最冷月平均最低气温|最热月平均最高气温",
    r"历年月平均(?:最高|最低)气温",
)

NUMERIC_RULES: tuple[tuple[str, str, str], ...] = (
    # 温度（先匹配具体项，避免“最热月平均最高气温”误落最热月平均气温）
    (r"极端最高气温|绝对最高气温|extreme\s+high\s+temperature|extreme\s+maximum\s+temperature|absolute\s+highest\s+temperature", "meteorology", "temperature_max"),
    (r"极端最低气温|绝对最低气温|extreme\s+low\s+temperature|extreme\s+minimum\s+temperature|absolute\s+lowest\s+temperature", "meteorology", "temperature_min"),
    (r"最冷月(?:月)?平均气温|average\s+temperature\s+in\s+the\s+coldest\s+month|average\s+temperature\s+for\s+a\s+coldest\s+month", "meteorology", "temperature_coldest_month"),
    (r"最热月(?:月)?平均气温|average\s+temperature\s+in\s+the\s+hottest\s+month|average\s+temperature\s+for\s+a\s+hottest\s+month|monthly\s+average\s+temperature\s+maximum\s+temperature|monthly\s+average\s+temperature\s+max(?:imum)?", "meteorology", "temperature_hottest_month"),
    (r"monthly\s+average\s+temperature\s+minimum\s+temperature|monthly\s+average\s+temperature\s+min(?:imum)?", "meteorology", "temperature_min_monthly"),
    (r"年平均气温|annual\s+average\s+(?:air\s+)?temperature|annual\s+mean\s+(?:air\s+)?temperature", "meteorology", "temperature"),
    # 湿度（先具体后通用：最大/最小月均不能落最热月）
    (r"月平均相对湿度最大值|maximum\s+monthly\s+average\s+relative\s+humidity|max(?:imum)?\s+monthly\s+(?:average\s+)?relative\s+humidity", "meteorology", "humidity_max_monthly"),
    (r"月平均相对湿度最小值|minimum\s+monthly\s+average\s+relative\s+humidity|min(?:imum)?\s+monthly\s+(?:average\s+)?relative\s+humidity", "meteorology", "humidity_min_monthly"),
    (r"最冷月(?:月)?平均相对湿度|average\s+monthly\s+relative\s+humidity\s+for\s+a\s+coldest\s+month|coldest\s+month\s+relative\s+humidity", "meteorology", "humidity_coldest_month"),
    (r"最热月(?:月)?平均相对湿度|average\s+monthly\s+relative\s+humidity\s+for\s+a\s+hottest\s+month|hottest\s+month\s+relative\s+humidity", "meteorology", "humidity_hottest_month"),
    (r"年平均相对湿度|annual\s+average\s+relative\s+humidity|average\s+yearly\s+relative\s+humidity|annual\s+mean\s+relative\s+humidity", "meteorology", "humidity"),
    # 气压
    (r"绝对最高气压|extreme\s+maximum\s+(?:atmosphere\s+)?pressure|absolute\s+highest\s+(?:air\s+)?pressure", "meteorology", "pressure_max"),
    (r"绝对最低气压|extreme\s+minimum\s+(?:atmosphere\s+)?pressure|absolute\s+lowest\s+(?:air\s+)?pressure", "meteorology", "pressure_min"),
    (r"夏季平均气压|summer\s+average\s+(?:atmosphere\s+|air\s+)?pressure|average\s+(?:atmosphere\s+|air\s+)?pressure\s+in\s+summer", "meteorology", "pressure_summer"),
    (r"冬季平均气压|winter\s+average\s+(?:atmosphere\s+|air\s+)?pressure|average\s+(?:atmosphere\s+|air\s+)?pressure\s+in\s+winter", "meteorology", "pressure_winter"),
    (r"年平均气压|annual\s+average\s+(?:atmosphere\s+|air\s+)?pressure|annual\s+mean\s+(?:atmosphere\s+|air\s+)?pressure", "meteorology", "pressure"),
    # 风
    (r"瞬时最大风速|instantaneous\s+maximum\s+wind\s+speed|extreme\s+wind\s+velocity", "meteorology", "wind_instant_max"),
    (r"maximum\s+typhoon|最大台风|台风.*?(?:平均)?风速", "meteorology", "wind_typhoon_max"),
    (r"monthly\s+average\s+wind\s+velocity\s+in\s+summer|夏季平均风速|summer\s+monthly\s+average\s+wind", "meteorology", "wind_summer"),
    (r"monthly\s+average\s+wind\s+velocity\s+in\s+winter|冬季平均风速|winter\s+monthly\s+average\s+wind", "meteorology", "wind_winter"),
    (r"基本风压值?|basic\s+wind\s+pressure", "meteorology", "wind_pressure"),
    (r"年平均风速|annual\s+average\s+wind\s+(?:speed|velocity)|annual\s+mean\s+wind\s+(?:speed|velocity)", "meteorology", "wind"),
    # 降雨/降雪/蒸发/日照/雷暴/雾
    (r"24\s*小时最大降雨量|maximum\s+(?:daily\s+)?rainfall\s+in\s+24\s*h|daily\s+maximum\s+rainfall", "meteorology", "rainfall_24h"),
    (r"1\s*小时最大降雨量|maximum\s+rainfall\s+in\s+1\s*h|hourly\s+maximum\s+rainfall", "meteorology", "rainfall_1h"),
    (r"maximum\s+rainfall\s+in\s+30\s*min(?:ute)?s?", "meteorology", "rainfall_30min"),
    (r"maximum\s+rainfall\s+in\s+20\s*min(?:ute)?s?", "meteorology", "rainfall_20min"),
    (r"maximum\s+rainfall\s+in\s+10\s*min(?:ute)?s?", "meteorology", "rainfall_10min"),
    (r"maximum\s+rainfall\s+in\s+a\s+time|maximum\s+rainfall\s+in\s+5\s*days", "meteorology", "rainfall_5d"),
    (r"annual\s+maximum\s+rainfall|年最大降雨量", "meteorology", "rainfall_annual_max"),
    (r"annual\s+minimum\s+rainfall|年最小降雨量", "meteorology", "rainfall_annual_min"),
    (r"annual\s+average\s+rainfall\s+days?|annual\s+(?:average\s+)?rainfall\s+(?:time|days?)|年平均降雨日数", "meteorology", "rainfall_days"),
    (r"maximum\s+days\s+of\s+continuous\s+rainfall|continuous\s+rainfall\s+days|最长连续降雨日数", "meteorology", "rainfall_continuous_days"),
    (r"年平均降雨量|annual\s+(?:average|mean)\s+rainfall(?!\s*(?:time|days?|日数))", "meteorology", "rainfall"),
    (r"basic\s+snow\s+load|基本雪压值?|basic\s+(?:value\s+of\s+)?snow\s+pressure", "meteorology", "snow_pressure"),
    (r"最大积雪高度|最大积雪深度|maximum\s+height\s+of\s+snow\s+cover|maximum\s+snow(?:fall)?\s+depth", "meteorology", "snow_depth_max"),
    (r"average\s+snowfall\s+days?(?:\s+in\s+recorded\s+history)?|年平均降雪日数", "meteorology", "snowfall_days_avg"),
    (r"maximum\s+snowfall\s+days?(?:\s+in\s+recorded\s+history)?|最大降雪日数", "meteorology", "snowfall_days_max"),
    (r"minimum\s+snowfall\s+days?(?:\s+in\s+recorded\s+history)?|最小降雪日数", "meteorology", "snowfall_days_min"),
    (r"年最大降雪量|maximu[nm]\s+(?:yearly\s+)?snowfall(?!\s+days)|annual\s+(?:maximum\s+)?snowfall", "meteorology", "snowfall"),
    (r"maximum\s+monthly\s+evaporation|月最大蒸发量", "meteorology", "evaporation_max_monthly"),
    (r"minimum\s+monthly\s+evaporation|月最小蒸发量", "meteorology", "evaporation_min_monthly"),
    (r"年蒸发量|annual\s+(?:average\s+)?evaporation", "meteorology", "evaporation"),
    (r"annual\s+maximum\s+sunshine(?:\s+duration)?|年最大日照时数", "meteorology", "sunshine_max"),
    (r"历年平均日照时数|年平均日照时数|annual\s+average\s+sunshine(?:\s+duration)?|average\s+sunshine\s+time", "meteorology", "sunshine"),
    (r"max\.?\s+thunderstorm(?:\s+days?)?|maximum\s+thunderstorm(?:\s+days?)?|annual\s+maximum\s+thunderstorm(?:\s+days?)?|最大雷暴日数", "meteorology", "thunderstorm_max"),
    (r"min\.?\s+thunderstorm(?:\s+days?)?|minimum\s+thunderstorm(?:\s+days?)?|最小雷暴日数", "meteorology", "thunderstorm_min"),
    (r"年平均雷暴日数|annual\s+average\s+thunderstorm\s+(?:time|days?)", "meteorology", "thunderstorm"),
    (r"maximum\s+foggy?\s+days?(?:\s+in\s+recorded\s+history)?|max\.?\s+fog\s+days?(?:\s+in\s+recorded\s+history)?|最大雾日数", "meteorology", "fog_max"),
    (r"年平均雾日|average\s+foggy?\s+days?(?:\s+in\s+recorded\s+history)?|annual\s+average\s+fog\s+days?(?:\s+in\s+recorded\s+history)?", "meteorology", "fog"),
    (r"年太阳辐射|annual\s+(?:average\s+)?solar\s+radiation", "meteorology", "solar_radiation"),
    (r"annual\s+average\s+frost\s+time|frost\s+days?|年平均霜期", "meteorology", "frost_days"),
    (r"冻土层厚度|冻土深度|thickness\s+of\s+frozen\s+soil|frost\s+depth", "meteorology", "frost_depth"),
    (r"海拔高度|^海拔$|altitude|site\s+elevation", "meteorology", "altitude"),
    # 水文地质（潮汐特征值）
    (r"annual\s+average\s+differential\s+tidal\s+level|年平均潮差", "hydrology_geology", "tidal_diff_avg"),
    (r"maximum\s+differential\s+tidal\s+level|最大潮差", "hydrology_geology", "tidal_diff_max"),
    (r"annual\s+average\s+high\s+tidal\s+level|年平均高潮位", "hydrology_geology", "tidal_high_avg"),
    (r"annual\s+average\s+low\s+tidal\s+level|年平均低潮位", "hydrology_geology", "tidal_low_avg"),
    (r"average\s+tidal\s+level|平均潮位", "hydrology_geology", "tidal_mean"),
    (r"maximum\s+tidal\s+level\s+in\s+recorded\s+history|历史最高潮位", "hydrology_geology", "tidal_max_recorded"),
    (r"minimum\s+tidal\s+level\s+in\s+recorded\s+history|历史最低潮位", "hydrology_geology", "tidal_min_recorded"),
    (r"annual\s+average\s+flood\s+tidal\s+duration|年平均涨潮历时", "hydrology_geology", "tidal_flood_duration"),
    (r"annual\s+average\s+ebb\s+tidal\s+duration|年平均落潮历时", "hydrology_geology", "tidal_ebb_duration"),
    (r"designed\s+maximum\s+tidal\s+level\s*\(once\s+in\s+0[\s-]*year\)|设计最高潮位0年重现期", "hydrology_geology", "tidal_design_max_0y"),
    (r"designed\s+maximum\s+tidal\s+level\s*\(once\s+in\s+100[\s-]*year\)|设计最高潮位100年重现期", "hydrology_geology", "tidal_design_max_100y"),
    (r"designed\s+maximum\s+tidal\s+level\s*\(once\s+in\s+200[\s-]*year\)|设计最高潮位200年重现期", "hydrology_geology", "tidal_design_max_200y"),
    (r"场地地下水深度|地下水深度|depth\s+of\s+ground\s*water|groundwater\s+depth", "hydrology_geology", "groundwater_depth"),
    # 地震
    (r"设计基本地震加速度|design\s+basic\s+acceleration(?:\s+of\s+ground\s+motion)?", "seismic", "acceleration"),
    # 电气
    (r"供电频率|电源频率|power\s+supply\s+frequency|electrical\s+frequency", "utilities", "electrical_frequency"),
    (r"电压波动|电压偏差|voltage\s+(?:variation|deviation)", "utilities", "electrical_voltage_variation"),
    (r"频率波动|频率偏差|frequency\s+(?:variation|deviation)", "utilities", "electrical_frequency_variation"),
    (r"高压电机功率阈值|high[\s-]*voltage\s+motor\s+threshold", "utilities", "motor_hv_threshold_kw"),
    (r"高压电机电压|high[\s-]*voltage\s+motor\s+voltage", "utilities", "motor_hv_voltage"),
    (r"低压电机电压|low[\s-]*voltage\s+motor\s+voltage", "utilities", "motor_lv_voltage"),
    (r"小功率电机阈值|small\s+motor\s+threshold", "utilities", "motor_small_threshold_kw"),
    (r"小功率电机电压|small\s+motor\s+voltage", "utilities", "motor_small_voltage"),
    (r"照明电压|lighting\s+voltage", "utilities", "lighting_voltage"),
    (r"仪表交流电压|instrument\s+ac\s+voltage", "utilities", "instrument_ac_voltage"),
    (r"仪表直流电压|instrument\s+dc\s+voltage", "utilities", "instrument_dc_voltage"),
    (r"UPS\s*/?\s*EPS\s*输出(?:电压)?|ups\s*/?\s*eps\s+output\s+voltage", "utilities", "ups_output_voltage"),
    (r"控制直流电压|control\s+dc\s+voltage", "utilities", "control_dc_voltage"),
    # 设计寿命
    (r"设计寿命|design\s+life", "design_criteria", "design_life"),
)


# ---------------------------------------------------------------------------
# 文本标签规则：(标签正则, group, field)
# ---------------------------------------------------------------------------

TEXT_RULES: tuple[tuple[str, str, str], ...] = (
    (r"年主导风向|主导风向|annual\s+prevailing\s+wind\s+direction|annual\s+dominant\s+wind\s+direction", "meteorology", "wind_direction"),
    (r"地震设防烈度|抗震设防烈度|seismic\s+fortification\s+intensity", "seismic", "intensity"),
    (r"设计地震分组|design\s+earthquake\s+group|classification\s+of\s+design\s+earthquake", "seismic", "group"),
    (r"场地类别|site\s+classification|site\s+category", "seismic", "site_category"),
    (r"secondary\s+prevailing\s+wind\s+direction|次主导风向", "meteorology", "wind_direction_secondary"),
    (r"prevailing\s+wind\s+direction\s+in\s+summer|夏季主导风向", "meteorology", "wind_direction_summer"),
    (r"prevailing\s+wind\s+direction\s+in\s+winter|冬季主导风向", "meteorology", "wind_direction_winter"),
    (r"电机环境条件|motor\s+environment", "utilities", "motor_environment"),
)


# 段落式表达（非“标签 | 值”表格）的特殊规则：
# (正则, group, field, kind, unit_or_none)
SPECIAL_RULES: tuple[tuple[str, str, str, str, str | None], ...] = (
    (
        r"seismic\s+fortification[^.]*?(\d+(?:\.\d+)?)\s*degree",
        "seismic",
        "intensity",
        "text",
        None,
    ),
    (
        r"design\s+(?:reference|basic)\s+(?:seismic\s+)?acceleration[^.]*?(\d+(?:\.\d+)?)\s*g\b",
        "seismic",
        "acceleration",
        "number",
        "g",
    ),
    (
        r"(?:belongs\s+to\s+)?(first|second|third)\s+group\s+of\s+design\s+earthquake",
        "seismic",
        "group",
        "text",
        None,
    ),
    (
        r"site\s+type\s+(?:belongs\s+to\s+)?([IVX]+|Ⅳ|Ⅲ|Ⅱ|Ⅰ)",
        "seismic",
        "site_category",
        "text",
        None,
    ),
    (
        r"terrain\s+roughness\s+category\s*[:：]?\s*([A-D])\b",
        "meteorology",
        "terrain_roughness",
        "text",
        None,
    ),
    (
        r"(\d+(?:\.\d+)?)\s*kn/m2\s*\(\s*n\s*=\s*100\s*\)",
        "meteorology",
        "snow_pressure_100",
        "number",
        "kn/m2",
    ),
    (
        r"^\*\s*0\.30\s*kn/m2\s+is\s+adopted\s+for\s+static\s+equipment/silo\s+calculation\.?$",
        "meteorology",
        "snow_load_note",
        "text",
        None,
    ),
    (
        r"operate\s+throughout\s+the\s+year\s*\(\s*(\d+(?:\.\d+)?)\s*hours?",
        "design_criteria",
        "annual_hours",
        "number",
        "h",
    ),
    (
        r"plant\s+overall\s+operating\s+hours\s+for\s+design[^0-9]*(\d+(?:\.\d+)?)\s*%",
        "design_criteria",
        "operation_availability",
        "number",
        "%",
    ),
    (
        r"operating\s+hours.*?=\s*(\d+(?:\.\d+)?)\s*hours?\b",
        "design_criteria",
        "operation_hours",
        "number",
        "h",
    ),
    (
        r"(\d+(?:\.\d+)?)\s*kv\s+feeds?\b",
        "utilities",
        "electrical_supply_voltage",
        "number",
        "kv",
    ),
    (
        r"rated\s+frequency\s+of\s+(\d+(?:\.\d+)?)\s*hz",
        "utilities",
        "electrical_frequency",
        "number",
        "hz",
    ),
    (
        r"voltage[s]?\s+variations?\s+(?:ranging\s+)?within\s+(?:±|\+/-)?(\d+(?:\.\d+)?)\s*%",
        "utilities",
        "electrical_voltage_variation",
        "number",
        "%",
    ),
    (
        r"frequency\s+variations?\s+(?:ranging\s+)?within\s+(?:±|\+/-)?(\d+(?:\.\d+)?)\s*%",
        "utilities",
        "electrical_frequency_variation",
        "number",
        "%",
    ),
)


# ---------------------------------------------------------------------------
# 章节标题 → 文本字段：(章节正则, group, field)
# ---------------------------------------------------------------------------

SECTION_RULES: tuple[tuple[str, str, str], ...] = (
    # 高优先级：先于通用水/噪声词，避免「Industrial Wastewater」被 utilities.water 抢走
    (r"industrial\s+wastewater|废水排放|污水排放", "emission_limits", "wastewater"),
    (r"^noise$|noise\s+control|noise\s+criteria|噪声排放|噪声限值|工作场所噪声", "emission_limits", "noise"),
    (r"土壤|^soil$", "meteorology", "soil"),
    (r"沙尘|^dust$", "meteorology", "dust"),
    # 通用
    (r"codes?[,，、\s]+standards?|标准规范|规范标准", "design_criteria", "codes_standards"),
    (r"transportation\s+to\s+project\s+site|^transportation$|运输", "design_criteria", "transportation"),
    (r"production\s+profiles?\s+and\s+capacity|生产概况|生产规模", "design_criteria", "production_profile"),
    (r"operability", "design_criteria", "operability"),
    (r"operation\s+time\s+and\s+manning|operation\s+time|操作时间|定员", "design_criteria", "operation"),
    (r"maintainability", "design_criteria", "maintainability"),
    (r"sparing|spare\s+parts?", "design_criteria", "sparing"),
    (r"instrumentation\s+and\s+control|instrument\s+and\s+control", "design_criteria", "instrumentation_control"),
    (r"telecommunication", "design_criteria", "telecommunication"),
    (r"discipline\s+design\s+criteria|专业设计准则", "design_criteria", "discipline_criteria"),
    # 气象/地理/台风（具体项先于通用）
    (r"geographical\s+position|地理位置", "hydrology_geology", "geography"),
    (r"meteorological\s+and\s+climate|气象与气候", "meteorology", "climate_summary"),
    (r"^rainfall$|^降雨$|^降水$", "meteorology", "rainfall_formula"),
    (r"^wind$|^风$", "meteorology", "wind_notes"),
    (r"soil\s+average\s+temperature|土壤平均温度|^soil$|土壤", "meteorology", "soil"),
    (r"typhoon|台风", "meteorology", "typhoon"),
    # 水体/水文
    (r"潮位|潮汐|tidal|tides?", "hydrology_geology", "tidal"),
    (r"河流|river|surface\s+water", "hydrology_geology", "river"),
    (r"environmental\s+and\s+geotechnical\s+data|岩土|地质|geology|geotechnical", "hydrology_geology", "geology"),
    # 公用工程总说明
    (r"^utilities$|^公用工程$", "utilities", "general_notes"),
    # 公用工程（先具体后通用）
    (r"凝结水|凝液|condensate", "utilities", "condensate"),
    (r"除氧水|deaerated\s+water|deoxygenated\s+water", "utilities", "deaerated_water"),
    (r"除盐水|demineralized\s+water|demin\s+water", "utilities", "demineralized_water"),
    (r"原水|raw\s+water", "utilities", "raw_water"),
    (r"生产给水|工艺给水|工业给水|production\s+water|process\s+water|industrial\s+water", "utilities", "process_water"),
    (r"循环冷却水|循环水|冷却水|primary\s+cooling\s+water|secondary\s+cooling\s+water|cooling\s+water", "utilities", "cooling_water"),
    (r"生活给水|生活水|potable\s+water|drinking\s+water|domestic\s+water", "utilities", "potable_water"),
    (r"消防给水|消防水|firefighting\s+water|fire\s+water", "utilities", "fire_water"),
    (r"净化压缩空气|仪表空气|instrument\s+air", "utilities", "instrument_air"),
    (r"压缩空气|工厂空气|plant\s+air|breathing\s+air|^空气$|^air$|air\s+system", "utilities", "air"),
    (r"氮气|nitrogen", "utilities", "nitrogen"),
    (r"燃料气|fuel\s+gas", "utilities", "fuel_gas"),
    (r"天然气|natural\s+gas", "utilities", "natural_gas"),
    (r"燃料油|fuel\s+oil", "utilities", "fuel_oil"),
    (r"氢气|hydrogen", "utilities", "hydrogen"),
    (r"碱液|caustic", "utilities", "caustic"),
    (r"mdea", "utilities", "mdea"),
    (r"导热油|热媒油|hot\s+oil|heat\s+transfer\s+oil", "utilities", "heat_transfer_oil"),
    (r"蒸汽|steam", "utilities", "steam"),
    (r"电气|供电|electrical", "utilities", "electrical"),
    (r"工艺流体|process\s+fluid", "utilities", "process_fluids"),
    (r"热媒水|chilled\s+water|hot\s+water|冷冻水|热水", "utilities", "water"),
    (r"污水|废水|sewage|waste\s*water|water\s+supply\s+and\s+drainage", "utilities", "water"),
    (r"化学品|chemical[s]?", "utilities", "chemicals"),
    # 排放/安全环保
    (r"off\s*gas\s+emission|废气排放|大气污染物|气体排放", "emission_limits", "gas"),
    (r"incineration|焚烧", "emission_limits", "incineration"),
    (r"dust\s+emission|粉尘排放|颗粒物", "emission_limits", "dust"),
    (r"industrial\s+wastewater|废水排放|污水排放", "emission_limits", "wastewater"),
    (r"noise\s+control|噪声排放|噪声限值|工作场所噪声|noise\s+criteria", "emission_limits", "noise"),
    (r"workplace\s+air|工作区空气|职业卫生", "emission_limits", "workplace_air"),
    (r"solid\s+waste|固体废物|固废", "emission_limits", "solid_waste"),
    (r"fire\s+fighting\s+system|firefighting\s+system|消防系统|消防设施", "safety_fire", "fire_fighting"),
    (r"fire\s+proofing|防火", "safety_fire", "fire_proofing"),
    (r"pressure\s+relieving|泄压|安全阀排放", "safety_fire", "pressure_relieving"),
    (r"anti[-\s]*seep|防渗", "safety_fire", "anti_seep"),
    (r"greening|绿化", "safety_fire", "greening"),
)


# ---------------------------------------------------------------------------
# 单位换算
# ---------------------------------------------------------------------------

# 每个字段：canonical 单位及允许单位换算因子（factor * value = canonical）
_UNIT_TABLES: dict[str, dict[str, float]] = {
    "temperature": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "temperature_max": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "temperature_min": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "temperature_coldest_month": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "temperature_hottest_month": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "humidity": {"%": 1.0},
    "humidity_hottest_month": {"%": 1.0},
    "humidity_coldest_month": {"%": 1.0},
    "humidity_max_monthly": {"%": 1.0},
    "humidity_min_monthly": {"%": 1.0},
    "dry_bulb_temp_summer": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "dry_bulb_temp_winter": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "humidity_design_summer": {"%": 1.0},
    "humidity_design_winter": {"%": 1.0},
    "pressure": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "bar": 100.0, "mbar": 0.1, "psi": 6.894757, "kg/cm2": 98.0665, "mmh2o": 0.00980665, "mmhg": 0.133322},
    "pressure_max": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "bar": 100.0, "mbar": 0.1, "psi": 6.894757, "kg/cm2": 98.0665},
    "pressure_min": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "bar": 100.0, "mbar": 0.1, "psi": 6.894757, "kg/cm2": 98.0665},
    "pressure_summer": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "bar": 100.0, "mbar": 0.1, "psi": 6.894757, "kg/cm2": 98.0665},
    "pressure_winter": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "bar": 100.0, "mbar": 0.1, "psi": 6.894757, "kg/cm2": 98.0665},
    "wind": {"m/s": 1.0, "km/h": 1.0 / 3.6},
    "wind_instant_max": {"m/s": 1.0, "km/h": 1.0 / 3.6},
    "wind_pressure": {"kpa": 1.0, "pa": 0.001, "kn/m2": 1.0, "kg/m2": 0.00980665},
    "rainfall": {"mm/a": 1.0, "mm": 1.0, "cm": 10.0, "m": 1000.0, "m/a": 1000.0},
    "rainfall_24h": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_1h": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "snowfall": {"mm/a": 1.0, "mm": 1.0, "cm": 10.0, "m/a": 1000.0},
    "evaporation": {"mm/a": 1.0, "mm": 1.0, "cm": 10.0, "m/a": 1000.0},
    "snow_pressure": {"kpa": 1.0, "pa": 0.001, "kn/m2": 1.0},
    "snow_depth_max": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "frost_depth": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "groundwater_depth": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "altitude": {"m": 1.0, "km": 1000.0, "ft": 0.3048},
    "thunderstorm": {"d": 1.0, "d/a": 1.0},
    "fog": {"d": 1.0, "d/a": 1.0},
    "sunshine": {"h": 1.0, "h/a": 1.0},
    "solar_radiation": {"w/m2": 1.0, "kw/m2": 1000.0},
    "acceleration": {"g": 1.0, "m/s2": 1.0 / 9.80665, "gal": 1.0 / 980.665},
    "design_life": {"a": 1.0, "months": 1.0 / 12.0},
    "noise": {"db": 1.0},
    "electrical_frequency": {"hz": 1.0, "khz": 1000.0},
    "electrical_voltage_variation": {"%": 1.0},
    "electrical_frequency_variation": {"%": 1.0},
    "motor_hv_threshold_kw": {"kw": 1.0, "w": 0.001, "mw": 1000.0},
    "motor_hv_voltage": {"v": 1.0, "kv": 1000.0},
    "motor_lv_voltage": {"v": 1.0, "kv": 1000.0},
    "motor_small_threshold_kw": {"kw": 1.0, "w": 0.001},
    "motor_small_voltage": {"v": 1.0, "kv": 1000.0},
    "lighting_voltage": {"v": 1.0, "kv": 1000.0},
    "instrument_ac_voltage": {"v": 1.0, "kv": 1000.0},
    "instrument_dc_voltage": {"v": 1.0, "kv": 1000.0},
    "ups_output_voltage": {"v": 1.0, "kv": 1000.0},
    "control_dc_voltage": {"v": 1.0, "kv": 1000.0},
    "flare_back_pressure": {"kpa": 1.0, "pa": 0.001, "mpa": 1000.0, "kn/m2": 1.0},
    "flare_radiation": {"kw/m2": 1.0, "w/m2": 0.001},
}

_UNIT_TABLES.update({
    "temperature_min_monthly": {"degc": 1.0, "degf": 5.0 / 9.0, "k": 1.0},
    "wind_summer": {"m/s": 1.0, "km/h": 1.0 / 3.6},
    "wind_winter": {"m/s": 1.0, "km/h": 1.0 / 3.6},
    "wind_typhoon_max": {"m/s": 1.0, "km/h": 1.0 / 3.6},
    "wind_frequency": {"%": 1.0},
    "rainfall_annual_max": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_annual_min": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_30min": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_20min": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_10min": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_5d": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "rainfall_days": {"d": 1.0, "d/a": 1.0},
    "rainfall_continuous_days": {"d": 1.0},
    "evaporation_max_monthly": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "evaporation_min_monthly": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "snowfall_days_avg": {"d": 1.0, "d/a": 1.0},
    "snowfall_days_max": {"d": 1.0, "d/a": 1.0},
    "snowfall_days_min": {"d": 1.0, "d/a": 1.0},
    "snow_pressure_100": {"kpa": 1.0, "pa": 0.001, "kn/m2": 1.0},
    "thunderstorm_max": {"d": 1.0, "d/a": 1.0},
    "thunderstorm_min": {"d": 1.0, "d/a": 1.0},
    "fog_max": {"d": 1.0, "d/a": 1.0},
    "sunshine_max": {"h": 1.0, "h/a": 1.0},
    "frost_days": {"d": 1.0, "d/a": 1.0},
    "tidal_diff_avg": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_diff_max": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_high_avg": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_low_avg": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_mean": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_max_recorded": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_min_recorded": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_design_max_0y": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_design_max_100y": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_design_max_200y": {"m": 1.0, "cm": 0.01, "mm": 0.001},
    "tidal_flood_duration": {"h": 1.0},
    "tidal_ebb_duration": {"h": 1.0},
    "electrical_supply_voltage": {"v": 1.0, "kv": 1000.0},
    "annual_hours": {"h": 1.0, "h/a": 1.0},
    "operation_hours": {"h": 1.0, "h/a": 1.0},
    "operation_availability": {"%": 1.0},
})

_FIELD_KIND: dict[tuple[str, str], str] = {
    (group, key): kind
    for group, fields in BEDD_FIELDS.items()
    for key, _label, _widget, kind, _unit in fields
}
_FIELD_UNIT: dict[tuple[str, str], str | None] = {
    (group, key): unit
    for group, fields in BEDD_FIELDS.items()
    for key, _label, _widget, _kind, unit in fields
}


def field_kind(group: str, field: str) -> str | None:
    return _FIELD_KIND.get((group, field))


def field_unit(group: str, field: str) -> str | None:
    return _FIELD_UNIT.get((group, field))


def validate_rule_targets() -> None:
    """规则表里的目标字段必须存在于 BEDD_FIELDS（单测守护）。"""
    for _pat, group, field in (*NUMERIC_RULES, *TEXT_RULES, *SECTION_RULES):
        if (group, field) not in _FIELD_KIND:
            raise ValueError(f"unknown BEDD field in import rules: {group}.{field}")
    for _pat, group, field, _kind, _unit in SPECIAL_RULES:
        if (group, field) not in _FIELD_KIND:
            raise ValueError(f"unknown BEDD field in import rules: {group}.{field}")


_NUMBER_RE = re.compile(r"[-+]?(?:\d+(?:,\d{3})*|\d*)(?:\.\d+)?")
_RANGE_RE = re.compile(r"\d\s*(?:~|～|至|—|–|--|-)\s*[-+]?\d")


def _to_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", ""))
    except ValueError:
        return None


def _convert_temperature(field: str, value: float, unit: str) -> float:
    if unit == "degf":
        return (value - 32.0) * 5.0 / 9.0
    if unit == "k":
        return value - 273.15
    return value


def convert_value(group: str, field: str, raw_value: float, unit: str | None) -> tuple[float | None, str | None]:
    """返回 (canonical 值, 告警消息)。未知显式单位 → (None, 告警)。"""
    u = normalize_unit(unit)
    table_key = field
    if (group, field) == ("flare", "back_pressure"):
        table_key = "flare_back_pressure"
    elif (group, field) == ("flare", "radiation"):
        table_key = "flare_radiation"
    table = _UNIT_TABLES.get(table_key)
    if u and table is not None and u not in table:
        return None, f"单位不支持：{unit}"
    if table is not None and u:
        factor = table[u]
        if table_key.startswith("temperature") or table_key.startswith("dry_bulb_temp"):
            return round(_convert_temperature(table_key, raw_value, u), 6), None
        return round(raw_value * factor, 6), None
    # 没有单位：按 canonical 读入
    return round(raw_value, 6), None


def parse_numeric_rest(group: str, field: str, rest: str) -> tuple[float | None, str | None]:
    """从标签之后的文本中取第一个数值与可选单位。

    返回 (value, warning)。空值返回 (None, None)；显式但不支持的单位返回
    (None, warning)；范围值返回 (None, warning)（不猜中点）。
    """
    rest = normalize_text(rest)
    if not rest:
        return None, None
    # 去掉括号注释（日期/说明常含数字，例如 "Extreme high temperature (August 7, 2013) 41℃"）
    rest = re.sub(r"\([^)]*\)|（[^）]*）", " ", rest)
    rest = re.sub(r"\s+", " ", rest).strip()
    if not rest:
        return None, None
    if _RANGE_RE.search(rest):
        segment = rest if "|" not in rest else next(
            (seg.strip() for seg in rest.split("|") if _RANGE_RE.search(seg)), rest
        )
        return None, f"范围值无法写入数字字段：{segment[:120]}"
    segments = [seg.strip() for seg in rest.split("|")] if "|" in rest else [rest]
    for idx, seg in enumerate(segments):
        seg = seg.strip(" :：=;；")
        if not seg:
            continue
        # 值单元格 / 段落值：必须以数字开头，避免把双语标签里的 "24h"/"10m" 当值
        match = re.match(r"^([-+]?\d+(?:,\d{3})*(?:\.\d+)?)(.*)$", seg)
        if not match:
            continue
        value = _to_float(match.group(1))
        if value is None:
            continue
        tail = match.group(2).strip()
        unit = ""
        if tail:
            token = tail.split()[0]
            # 中文尾随字符（如 "10m处"）视为标签的一部分，跳过该候选
            if re.search(r"[\u4e00-\u9fff]", token) and not re.fullmatch(r"[\u4e00-\u9fff度级类]+", token):
                continue
            if re.fullmatch(r"[A-Za-z%°℃℉/²³·.*\-0-9]+", token):
                unit = token
            elif re.fullmatch(r"[\u4e00-\u9fff]+", token) and field not in {"design_life"}:
                # 度/级 这类中文单位
                unit = token if token in {"度"} else ""
        if not unit:
            for nxt in segments[idx + 1:]:
                nxt = nxt.strip()
                if not nxt:
                    continue
                if re.fullmatch(r"[^\d|]+", nxt):
                    unit = nxt.split()[0]
                break
        converted, warning = convert_value(group, field, value, unit or None)
        return converted, warning
    return None, None


def _looks_like_bilingual_label(text: str) -> bool:
    """判断 | 分隔出的片段是不是同一标签的另一语言（而非值）。"""
    cleaned = normalize_text(text).strip(" :：,，;；-")
    if not cleaned:
        return True
    if any(ch.isdigit() for ch in cleaned) or "%" in cleaned or ";" in cleaned or "；" in cleaned:
        return False
    words = re.findall(r"[A-Za-z][A-Za-z\-]*", cleaned)
    if len(words) >= 3 and any(len(word) >= 4 for word in words):
        return True
    if len(words) == 2 and all(len(word) >= 4 for word in words):
        return True
    return False


def extract_text_rest(rest: str) -> str:
    rest = normalize_text(rest)
    if not rest:
        return ""
    segments = [seg.strip() for seg in rest.split("|")] if "|" in rest else [rest]
    for seg in segments:
        if not seg or _looks_like_bilingual_label(seg):
            continue
        cleaned = seg.strip(" :：,，;；-").strip()
        if ":" in cleaned or "：" in cleaned:
            cleaned = re.split(r"[:：]", cleaned)[-1].strip()
        if cleaned:
            return cleaned
    return ""
