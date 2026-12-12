"""导出**格式**清单 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。

## 为什么搬到这里（批 A3-2 · T2-a）

`EXPORT_FORMATS` 原先住在 `app/services/report/watermark.py`（渲染器所在层），
而**契约层**（`app/schemas/report.py`）也要引它 ⇒ ⇒ ⇒ `schemas → services`
⇒ ⇒ ⇒ 方向反了（纯数据的 `schemas` 不该依赖服务层）。

⇒ ⇒ ⇒ 搬到这里 ⇒ ⇒ ⇒ 契约层引 `core` ⇒ ⇒ ⇒ 服务层引 `core`
⇒ ⇒ ⇒ 两个方向都对，且**清单仍只有一份**。

⚠️ **清单只有一份**（2026-10-18 · #19 的教训）：硬编码第二份（哪怕内容
相等）证明不了「派生」—— 加新格式时它不会跟着动 ⇒ ⇒ ⇒ 消费方一律
`frozenset(EXPORT_FORMATS)` / `tuple(EXPORT_FORMATS)` 从这里取。

⚠️ 本模块**不得 import 任何 `app.*`** ⇒ ⇒ ⇒ 否则 `core` 就不是叶子层了。
"""
from __future__ import annotations

#: 即席导出的全部格式。
#:
#: ⚠️ CSV 此前不在 `report_service.SUPPORTED_FORMATS` 里（那边注释写
#: 「Excel/CSV 走 xlsx 渲染器」），于是用户在输出格式下拉框里**选不到
#: CSV** —— SPEC 明确要求三种都可导出。
EXPORT_FORMATS: tuple[str, ...] = ("pdf", "xlsx", "docx", "csv")

__all__ = ["EXPORT_FORMATS"]
