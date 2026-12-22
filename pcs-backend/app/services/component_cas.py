"""组分别名 → CAS 号（**域数据**）—— P10-C · T4（TODO-156）。

## 为什么需要这个表

`composition_json` 的**键必须是 CAS**（`app/services/stream_service.py::
composition_mole_fraction_total` 的口径 + `PropertyAutoCompleter` 按 CAS 估物性）
⇒ ⇒ 解析出来的 PRO/II 组成**必须**先从「PRO/II 缩写」走到「CAS」。

链路是**两段**（各有一段真相源）：

```
PRO/II LIBID 名/缩写  ──alias_registry.resolve_alias("COMPONENT_NAME", …)──▶ 规范名
规范名                ──本表的 CAS_BY_COMPONENT────────────────────────────▶ CAS 号
```

⇒ ⇒ 第一段是**既有**的（`app/services/alias_registry.py`）⇒ ⇒ 本表是**第二段**。

## ✅ **已签字**（2026-11-19 裁决「我补 CAS 号并标注待确认」·
## ✅ 2026-11-23 已用**公开源逐条核对**并修掉 3 条错号 ·
## ✅ 2026-11-24 **项目负责人已确认**）

下面标 `⚠️ 待确认` 的 10 条是 **DMC 装置专用组分**（PRO/II 的 LIBID 缩写
PO / PROPCARB / DMCARB / 12PG / DIPRPGLY / TPG / AA / OXYLENE / MOXYPROH /
PROPALD）⇒ ⇒ 它们的 CAS 来自**公开的化学物质登记号**
⇒ ⇒ **项目负责人（owner）已于 2026-11-24 确认**（签字表
`docs/adr/signatures/dmc-component-cas-signoff.md` · §二 逐条表 + §五 状态「已确认」）
⇒ ⇒ ⚠️ **确认的是 CAS 编号本身** ⇒ ⇒ ⇒ 不是对「配方与工况正确」的确认
⇒ ⇒ ⚠️ **工艺室独立签署栏仍空** ⇒ ⇒ ⇒ 首次投产前仍建议让工艺室独立签署一遍
（签字表内已留该追加栏）⇒ ⇒ ⇒ 原 **TODO-196** 已闭（2026-12-11 · 批 T1）。

### ✅ 2026-11-23 · 已用公开源核过一遍（**查出并修掉 3 条错号**）

CAS 号是**公开登记号** ⇒ ⇒ 可以核 ⇒ ⇒ 核法 = **三源互证**
（脚本 `scripts/verify_component_cas.py` · 离线棘轮 `tests/services/test_component_cas.py`）：

1. **校验位**（CAS 末位是校验位 ⇒ ⇒ **格式错一眼看穿**）
2. **`chemicals` 离线库能取到 MW**（⇒ ⇒ 「这个号指向一个真实物质」）
3. **PubChem 双向查**（正向：物质名 ⇒ 同义词含该 CAS；反向：CAS ⇒ 分子式/分子量）

⇒ ⇒ **查出 3 条错号**（bug-2197）：

- `ISO_BUTANE` —— 错号 `106-98-3`（**校验位不过** ⇒ 真值算出来是 `…-9`）
  ⇒ 正号 `75-28-5`（PubChem / `chemicals`）
- `DIPROPYLENE_GLYCOL` —— 错号 `25265-29-4`（**校验位不过** ⇒ 真值 `…-6`）
  ⇒ 正号 `25265-71-8`（**CAS Common Chemistry（官方）** · OECD SIDS · NOAA CAMEO）
- `TRIPROPYLENE_GLYCOL` —— 错号 `2463-75-4`（校验位**过** ⇒ 但**没有任何源**
  把它指向三丙二醇）⇒ 正号 `24800-44-0`（OECD SIDS · NOAA CAMEO · Sigma-Aldrich）

⇒ ⇒ ⚠️ **错号的实际后果 = 组成被静默作废**（不是「算出错结果」）：
`mw_by_cas` 取不到 MW ⇒ ⇒ `composition_json = None` + 告警
⇒ ⇒ 那几条组分的流**闪蒸算不了**（安全的失败，不是错的失败）
⇒ ⇒ ⚠️ 但**「真号指向别的物质」**（校验位过、库里能查到、但不是本组分）
才危险 ⇒ ⇒ 那会算出**错的**组成与闪蒸 ⇒ ⇒ 所以「校验位 + MW 能查到」**两关都要过**。

⚠️ **查不到 CAS ⇒ ⇒ 不许编**：本表没有的组分 ⇒ ⇒ 该流的组成**整个作废**
（⇒ `composition_json = None`）⇒ ⇒ **宁可没有组成，不要错组成**
（错组成 ⇒ 闪蒸算出错的结果 ⇒ 比「没有组成」危险得多）。

## 分子量

`mw_by_cas` 用 `chemicals` 包按 CAS 取 MW（`chemicals.MW`）
⇒ ⇒ 取不到 ⇒ ⇒ `None` ⇒ ⇒ 调用方**必须**据此放弃该流的组成。
"""
from __future__ import annotations

from functools import lru_cache

#: 规范名 → CAS 号（**单一真相源**）。
#:
#: ⚠️ 标 `待确认` 的 10 条见模块 docstring。
CAS_BY_COMPONENT: dict[str, str] = {
    # —— registry 里已有的规范名（多数来自公共化学品登记号）——
    "WATER": "7732-18-5",
    "CARBON_DIOXIDE": "124-38-9",
    "HYDROGEN_SULFIDE": "7783-06-4",
    "NITROGEN": "7727-37-9",
    "OXYGEN": "7782-44-7",
    "HYDROGEN": "1333-74-0",
    "AMMONIA": "7664-41-7",
    "METHANE": "74-82-8",
    "ETHANE": "74-84-0",
    "PROPANE": "74-98-6",
    "CARBON_MONOXIDE": "630-08-0",
    "SULFUR_DIOXIDE": "7446-09-5",
    "HYDROGEN_CHLORIDE": "7647-01-0",
    "CHLORINE": "7782-50-5",
    "N_BUTANE": "106-97-8",
    "ISO_BUTANE": "75-28-5",
    "N_PENTANE": "109-66-0",
    "N_HEXANE": "110-54-3",
    "N_HEPTANE": "142-82-5",
    "N_OCTANE": "111-65-9",
    "N_NONANE": "1634-04-4",
    "N_DECANE": "124-18-5",
    "ISOOCTANE": "540-84-1",
    "P_XYLENE": "106-42-3",
    "ETHANOL": "64-17-5",
    "METHANOL": "67-56-1",
    "BENZENE": "71-43-2",
    "ARGON": "7440-37-1",
    "HELIUM": "7440-59-7",
    "NEON": "7440-01-9",
    "KRYPTON": "7439-90-9",
    "XENON": "7440-63-3",
    # —— ✅ 项目负责人 2026-11-24 已确认（DMC 装置专用 · 2026-11-19 填 · 2026-11-23 已核）——
    #    ⚠️ 工艺室独立签署栏仍空 ⇒ 首次投产前仍建议工艺室独立签署一遍
    "PROPYLENE_OXIDE": "75-56-9",        # PO 环氧丙烷
    "PROPYLENE_CARBONATE": "108-32-7",   # PROPCARB 碳酸丙烯酯
    "DIMETHYL_CARBONATE": "616-38-6",    # DMCARB 碳酸二甲酯
    "PROPYLENE_GLYCOL": "57-55-6",       # 12PG 丙二醇
    "DIPROPYLENE_GLYCOL": "25265-71-8",  # DIPRPGLY 二丙二醇（C6H14O3 · MW 134.17）
    "TRIPROPYLENE_GLYCOL": "24800-44-0", # TPG 三丙二醇（C9H20O4 · MW 192.25）
    "ACRYLIC_ACID": "79-10-7",           # AA 丙烯酸
    "O_XYLENE": "95-47-6",               # OXYLENE 邻二甲苯
    "METHOXYPROPANOL": "107-98-2",       # MOXYPROH 甲氧基丙醇
    "PROPIONALDEHYDE": "123-38-6",       # PROPALD 丙醛
    # —— 脱硫/脱碳溶剂 N-甲基二乙醇胺（MDEAmine）——
    "MDEA": "105-59-9",
}


#: 规范名 → 中文显示名（组成 Tab 展示用；与 CAS_BY_COMPONENT 同键集合）。
DISPLAY_NAME_BY_COMPONENT: dict[str, str] = {
    "WATER": "水",
    "CARBON_DIOXIDE": "二氧化碳",
    "HYDROGEN_SULFIDE": "硫化氢",
    "NITROGEN": "氮气",
    "OXYGEN": "氧气",
    "HYDROGEN": "氢气",
    "AMMONIA": "氨",
    "METHANE": "甲烷",
    "ETHANE": "乙烷",
    "PROPANE": "丙烷",
    "CARBON_MONOXIDE": "一氧化碳",
    "SULFUR_DIOXIDE": "二氧化硫",
    "HYDROGEN_CHLORIDE": "氯化氢",
    "CHLORINE": "氯气",
    "N_BUTANE": "正丁烷",
    "ISO_BUTANE": "异丁烷",
    "N_PENTANE": "正戊烷",
    "N_HEXANE": "正己烷",
    "N_HEPTANE": "正庚烷",
    "N_OCTANE": "正辛烷",
    "N_NONANE": "正壬烷",
    "N_DECANE": "正癸烷",
    "ISOOCTANE": "异辛烷",
    "P_XYLENE": "对二甲苯",
    "ETHANOL": "乙醇",
    "METHANOL": "甲醇",
    "BENZENE": "苯",
    "ARGON": "氩气",
    "HELIUM": "氦气",
    "NEON": "氖气",
    "KRYPTON": "氪气",
    "XENON": "氙气",
    "PROPYLENE_OXIDE": "环氧丙烷",
    "PROPYLENE_CARBONATE": "碳酸丙烯酯",
    "DIMETHYL_CARBONATE": "碳酸二甲酯",
    "PROPYLENE_GLYCOL": "丙二醇",
    "DIPROPYLENE_GLYCOL": "二丙二醇",
    "TRIPROPYLENE_GLYCOL": "三丙二醇",
    "ACRYLIC_ACID": "丙烯酸",
    "O_XYLENE": "邻二甲苯",
    "METHOXYPROPANOL": "甲氧基丙醇",
    "PROPIONALDEHYDE": "丙醛",
    "MDEA": "N-甲基二乙醇胺",
}

#: CAS → 中文显示名（由上面两张表派生）。
NAME_BY_CAS: dict[str, str] = {
    cas: DISPLAY_NAME_BY_COMPONENT[component]
    for component, cas in CAS_BY_COMPONENT.items()
    if component in DISPLAY_NAME_BY_COMPONENT
}


def cas_for_component(canonical_name: str) -> str | None:
    """规范名 → CAS 号（查不到 ⇒ `None` ⇒ **不许编**）。"""
    if not canonical_name:
        return None
    return CAS_BY_COMPONENT.get(canonical_name.strip().upper())


@lru_cache(maxsize=512)
def name_for_cas(cas: str) -> str | None:
    """CAS → 化学显示名；未知 CAS 回落 ``chemicals`` 库的 common_name。"""
    if not cas:
        return None
    if cas in NAME_BY_CAS:
        return NAME_BY_CAS[cas]
    try:
        from chemicals import search_chemical

        meta = search_chemical(cas)
    except Exception:  # noqa: BLE001 —— chemicals 对未知 CAS 会抛多种异常
        return None
    return getattr(meta, "common_name", None) or getattr(meta, "name", None)


@lru_cache(maxsize=512)
def mw_by_cas(cas: str) -> float | None:
    """CAS → 分子量（`chemicals` 包；取不到 ⇒ `None`）。

    ⚠️ **缓存**：CAS → MW 是**稳定**的（公开登记数据）⇒ ⇒ 缓存安全
    ⇒ ⇒ 免得每条物流都去查一次库。
    """
    if not cas:
        return None
    try:
        from chemicals import MW

        value = MW(cas)
    except Exception:  # noqa: BLE001 —— chemicals 对未知 CAS 会抛多种异常
        return None
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
