"""**实现上限**常量 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。

## 为什么搬到这里（批 A3-2 · T2-a）

`MAX_ROWS_CEILING` 原先住在 `app/services/report/definition_service.py`
（定义执行服务），而**契约层**（`app/schemas/report_builder.py`）与
**API 层**都要引它 ⇒ ⇒ ⇒ `schemas → services` ⇒ ⇒ ⇒ 方向反了。

⇒ ⇒ ⇒ 搬到这里 ⇒ ⇒ ⇒ 契约层引 `core` ⇒ ⇒ ⇒ 服务层引 `core`
⇒ ⇒ ⇒ 上限**仍只有一份**（加新上限时不会漏改契约层）。

⚠️ 本模块**不得 import 任何 `app.*`** ⇒ ⇒ ⇒ 否则 `core` 就不是叶子层了。
"""
from __future__ import annotations

#: 报表定义一次执行可取的最大行数。
#:
#: ⚠️ 这是**实现上限**：ADR-P8-004 实测 10k 行 PDF = 9.6 秒 ⇒ 10 万行 = 96 秒，
#: 而 SPEC 复杂报表预算是 15 秒。XLSX 快 40 倍（10 万行 ≈ 2.3 秒）在预算内，
#: 所以「按输出格式定不同上限」是合理的未来形态 —— 但那是 P9 的范围，
#: P8 不做。当前只有一个上限，如实声明。
MAX_ROWS_CEILING = 10000

__all__ = ["MAX_ROWS_CEILING"]
