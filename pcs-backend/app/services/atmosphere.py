"""项目**基准大气压**（批 L · TODO-260 · 裁决 L-D1「接项目 BEDD 气压」）。

## 为什么要有这个模块

批 K 把压力单位收敛成单一真源（`app/services/pressure_unit.py`），但那个模块
把**基准大气压写死成标准大气压 101325 Pa** ⇒ ⇒ ⇒ 现场大气压 ≠ 标准时，
**绝对压力 ⇄ 表压**的换算整体偏一个常数。

⇒ 本模块提供**唯一**的「这个项目的基准大气压是多少」的答案：

- **数据来源** = 项目 BEDD 文档的**气象组 · 气压**字段
  （`app/schemas/bedd.py::BEDD_FIELDS` ⇒ canonical 单位 **kPa**）；
- **缺省** = 标准大气压（101325 Pa）⇒ ⇒ ⇒ **向后兼容**（BEDD 没填 ⇒ 老行为）。

## ⚠️ 为什么「事后可改」是个已知风险

基准大气压**存在 `projects.bedd_json` 里** ⇒ ⇒ ⇒ 项目负责人**事后**改了它
⇒ ⇒ ⇒ **历史存量 MPaG 的含义静默漂移**（同一个数在改之前/之后代表不同的绝对压力）。

⇒ 本批**只登记**（新开一条台账），**不做**「钉死」——真正的解是：

1. **写入时钉死基准**（给 `streams` 加一列存当次的基准大气压 ⇒ 需要迁移），
   或
2. **禁止改 BEDD 气压**（一旦有存量就锁死），
   或
3. **改气压时全量重算**存量（代价最大）。

⇒ 见 `TODOS.md` 里批 L 登记的那条。

## 数据形状（⚠️ 别踩坑）

`projects.bedd_json` 是 **BEDD 文档** ⇒ 形状是**嵌套**的：

```json
{"meteorology": {"pressure": 101.325, "temperature": 20}}
```

⇒ **不是**扁平的 `{"meteorology.pressure": 101.325}` ⇒ ⇒ ⇒ 取值必须按
**分组 → 字段**两级取。
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA

#: BEDD 气象组的 key（`app/schemas/bedd.py::BEDD_FIELDS` 的分组名）。
BEDD_PRESSURE_GROUP = "meteorology"

#: BEDD 气象组里「气压」字段的 key。
BEDD_PRESSURE_FIELD = "pressure"

#: kPa → Pa。
PA_PER_KPA = 1000.0


def atmosphere_pa_from_bedd(bedd_json: Mapping[str, Any] | None) -> float:
    """BEDD 文档 ⇒ 基准大气压（**Pa**）。

    ⚠️ **缺省一律回落标准大气压**（向后兼容）⇒ 下列情况都回落：

    - `bedd_json` 是 `None` / 空；
    - 没有「气象」分组 / 该分组不是 dict；
    - 没有「气压」字段 / 不是数字 / 不可解析；
    - 气压 **≤ 0**（非物理）。

    Args:
        bedd_json: `projects.bedd_json` 的内容（**嵌套**形状）。

    Returns:
        基准大气压（Pa）。
    """
    if not bedd_json:
        return STANDARD_ATMOSPHERE_PA

    group = bedd_json.get(BEDD_PRESSURE_GROUP)
    if not isinstance(group, Mapping):
        return STANDARD_ATMOSPHERE_PA

    raw = group.get(BEDD_PRESSURE_FIELD)
    if raw is None or isinstance(raw, bool):
        return STANDARD_ATMOSPHERE_PA
    try:
        kpa = float(raw)
    except (TypeError, ValueError):
        return STANDARD_ATMOSPHERE_PA
    if kpa <= 0.0:
        return STANDARD_ATMOSPHERE_PA
    return kpa * PA_PER_KPA


async def resolve_atmosphere_pa(db: AsyncSession, project_id: uuid.UUID) -> float:
    """按项目取**基准大气压**（Pa）。

    ⚠️ **一行查询**（`db.get(Project, ...)`）⇒ ⇒ ⇒ 批量路径必须**在循环外**
    解析一次再传下去（否则 N+1）。
    ⚠️ **项目不存在 ⇒ 回落标准大气压**（不抛错）⇒ ⇒ ⇒ 调用点不必再判存在性。
    """
    from app.models.project import Project

    project = await db.get(Project, project_id)
    if project is None:
        return STANDARD_ATMOSPHERE_PA
    return atmosphere_pa_from_bedd(project.bedd_json)


__all__ = [
    "BEDD_PRESSURE_FIELD",
    "BEDD_PRESSURE_GROUP",
    "PA_PER_KPA",
    "atmosphere_pa_from_bedd",
    "resolve_atmosphere_pa",
]
