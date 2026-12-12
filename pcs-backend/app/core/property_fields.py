"""**物性字段表** —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。

## 为什么搬到这里（批 A3-2 · T2-a）

`COMMON_FIELDS` / `ESTIMATABLE_FIELDS` 原先是
`app/services/property_auto_complete.py::PropertyAutoCompleter` 的**类属性**
⇒ ⇒ ⇒ 而契约层（`app/schemas/property.py`）要据此**生成物性袋 schema**
⇒ ⇒ ⇒ `schemas → services` ⇒ ⇒ ⇒ 方向反了（纯数据的 `schemas` 不该
依赖**带行为**的服务类）。

⇒ ⇒ ⇒ 字段表搬到这里（**纯数据**）⇒ ⇒ ⇒
- 契约层引 `core`（`schemas → core`）✅
- 服务类引 `core`（`services → core`）✅ ⇒ ⇒ ⇒ 类**从 core 读**，
  字段清单**仍只有一份**

⚠️ **带行为的类留 services**（判据）：`PropertyAutoCompleter` 会查库、
会估算 ⇒ ⇒ ⇒ 它是**服务**；而「哪些 key 是物性」是**纯数据** ⇒ ⇒ ⇒ 归 `core`。

⚠️ 本模块**不得 import 任何 `app.*`** ⇒ ⇒ ⇒ 否则 `core` 就不是叶子层了。
"""
from __future__ import annotations

#: COMMON 库可提供的核心物性集（命中即不估算）。
COMMON_FIELDS: frozenset[str] = frozenset({"mw", "tc_k", "pc_pa", "tb_k", "tm_k"})

#: 估算可提供的扩展物性集（COMMON 库不提供）。
ESTIMATABLE_FIELDS: frozenset[str] = frozenset(
    {
        "acentric_factor",  # Lee-Kesler
        "liquid_density",   # Rackett @ Tb
        "viscosity_gas",    # Gharagheizi
        "thermal_conductivity_gas",  # Gharagheizi
        # critical (Tc/Pc/Vc) 走估算时也走 chemicals.critical
    }
)

__all__ = ["COMMON_FIELDS", "ESTIMATABLE_FIELDS"]
