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

⇒ 本批（批 L）**只登记**（新开一条台账）⇒ ⇒ ⇒ **批 M（TODO-264）落地了
候选 ①「写入时钉死基准」**：

- 两张表（`streams` / `stream_state_points`）加**快照列 `atmosphere_pa`**
  （迁移 `p10_014`）⇒ ⇒ ⇒ **该行的 `press` 用哪个基准 ⇒ 行自己说了算**；
- **写路径**写入当次用的基准（`row_atmosphere_pa` 是**唯一读法**）⇒ ⇒ ⇒
  事后改 BEDD 气压 ⇒ ⇒ ⇒ **已落库行的含义不变**；
- **存量行**由 `backfill_atmosphere_pa`（幂等脚本）**冻结**成迁移时刻的
  项目当前基准 ⇒ ⇒ ⇒ 迁移当日**数值不变**。

⚠️ **批 M 的残留**：改了 BEDD 气压之后 ⇒ 项目内会有「两种基准的行」
（老行旧基准 · 新行新基准）⇒ ⇒ ⇒ 每行**自解释**（可审计）⇒
**批 N 已裁决：接受这个语义**（TODO-266 · 现状即设计）⇒ ⇒ ⇒
**反向改动 = 候选 ②「禁止改 BEDD 气压」** ⇒ ⇒ ⇒ 那**限制用户**
（错值永远改不掉）⇒ ⇒ ⇒ **须先写计划 + 用户批准**。

⇒ 批 N 起，**每行的基准是可见的**（`StreamResponse.atmosphere_pa` ·
`StreamStatePointResponse.atmosphere_pa`）⇒ ⇒ ⇒ 用户能看出
「这一行的基准 ≠ 项目当前基准」⇒ ⇒ ⇒ 「两种基准并存」不再是暗事。

## 数据形状（⚠️ 别踩坑）

`projects.bedd_json` 是 **BEDD 文档** ⇒ 形状是**嵌套**的：

```json
{"meteorology": {"pressure": 101.325, "temperature": 20}}
```

⇒ **不是**扁平的 `{"meteorology.pressure": 101.325}` ⇒ ⇒ ⇒ 取值必须按
**分组 → 字段**两级取。

⇒ ⚠️ **扁平**是 `project_templates.bedd_defaults_json`（**模板输入**）的形状
⇒ ⇒ ⇒ 模板服务会把它**展开成嵌套**再写进 `bedd_json`
⇒ ⇒ ⇒ 但**照扁平写进 `bedd_json`** ⇒ ⇒ ⇒ 取不到值 ⇒ **静默回落标准大气压**
⇒ ⇒ ⇒ **批 M 起显式告警**（`FLAT_PRESSURE_KEY` 命中即 warning）。
"""

from __future__ import annotations

import logging
import math
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA

logger = logging.getLogger(__name__)

#: BEDD 气象组的 key（`app/schemas/bedd.py::BEDD_FIELDS` 的分组名）。
BEDD_PRESSURE_GROUP = "meteorology"

#: BEDD 气象组里「气压」字段的 key。
BEDD_PRESSURE_FIELD = "pressure"

#: kPa → Pa。
PA_PER_KPA = 1000.0

#: **扁平**形状的键（模板输入 `bedd_defaults_json` 的形状）⇒ ⚠️ **不是**
#: `bedd_json` 的形状（`bedd_json` 是**嵌套**的）⇒ ⇒ ⇒ 照扁平写进
#: `bedd_json` ⇒ 取不到值 ⇒ **静默回落标准大气压** ⇒ ⇒ ⇒ 这里**显式告警**。
FLAT_PRESSURE_KEY = f"{BEDD_PRESSURE_GROUP}.{BEDD_PRESSURE_FIELD}"

#: 已告警过的扁平键（**每个键只告警一次** ⇒ ⇒ ⇒ 批量读不会刷屏）。
_WARNED_FLAT_KEYS: set[str] = set()

#: 回填时单条 `IN (...)` 的**最大**绑定参数数（SQLite 上限 ~999 ⇒ 取 500）。
_UPDATE_CHUNK_SIZE = 500


def _chunks(items: list[uuid.UUID], size: int) -> list[list[uuid.UUID]]:
    """把列表切成**每段 ≤ size** 的若干段（回填时避免绑定参数超限）。"""
    return [items[i : i + size] for i in range(0, len(items), size)]


def row_atmosphere_pa(row: object, fallback: float | None) -> float | None:
    """行**自带**的基准大气压（Pa）⇒ 没有则回落 `fallback`。

    ⚠️ **批 M · TODO-264**：快照列 `atmosphere_pa` 的**唯一读法** ⇒
    ⇒ ⇒ `NULL`（存量行 / 绕过服务的裸写）⇒ 回落「项目当前基准」
    ⇒ ⇒ ⇒ 存量行**行为与迁移前完全一致**（零行为变化）。

    Args:
        row: 带 `atmosphere_pa` 属性的 ORM 行（`Stream` / `StreamStatePoint`）。
        fallback: 回落值（一般是「项目当前 BEDD 基准」；`None` ⇒ 连回落都没有
            ⇒ 返回 `None` ⇒ 落库列留 `NULL`）。
    """
    value = getattr(row, "atmosphere_pa", None)
    if value is None:
        return fallback
    return float(value)


def bedd_pressure_kpa(bedd_json: Mapping[str, Any] | None) -> float | None:
    """BEDD 文档 ⇒ 气压（**kPa**）⇒ **没有则 `None`**（**不回落标准大气压**）。

    ⚠️ **为什么要有这个「不回落」的读法**：`atmosphere_pa_from_bedd`
    **一律回落标准大气压**（向后兼容）⇒ ⇒ ⇒ 读出来**分不清**
    「项目填了 101.325」与「项目没填」⇒ ⇒ ⇒ **来源标记**（`PROJECT_BEDD`
    vs `STANDARD`）就无从判断 ⇒ ⇒ ⇒ 本函数是**唯一的「有没有填」读法**。

    Args:
        bedd_json: `projects.bedd_json` 的内容（**嵌套**形状）。

    Returns:
        气压 kPa；下列情况返回 `None`：`bedd_json` 为空 / 没有「气象」分组 /
        该分组不是 dict / 没有「气压」字段 / 不是数字 / 气压 **≤ 0**（非物理）。
    """
    if not bedd_json:
        return None

    # ⚠️ **批 M · 遗留-2**：**扁平**键（`{"meteorology.pressure": 90}`）是
    # **模板输入**（`project_templates.bedd_defaults_json`）的形状
    # ⇒ ⇒ ⇒ **不是** `bedd_json` 的形状（嵌套）⇒ ⇒ ⇒ 照扁平写进来
    # ⇒ ⇒ ⇒ 取不到值 ⇒ **静默回落标准大气压** ⇒ ⇒ ⇒ 这里**显式告警**。
    if FLAT_PRESSURE_KEY in bedd_json and FLAT_PRESSURE_KEY not in _WARNED_FLAT_KEYS:
        _WARNED_FLAT_KEYS.add(FLAT_PRESSURE_KEY)
        logger.warning(
            "BEDD 文档出现**扁平**键 %r ⇒ 本函数按**嵌套**形状"
            "（{\"%s\": {\"%s\": ...}}）取值 ⇒ 取不到 ⇒ 回落标准大气压 ⇒ "
            "请改成嵌套形状（扁平的只适用于 project_templates.bedd_defaults_json）",
            FLAT_PRESSURE_KEY,
            BEDD_PRESSURE_GROUP,
            BEDD_PRESSURE_FIELD,
        )

    group = bedd_json.get(BEDD_PRESSURE_GROUP)
    if not isinstance(group, Mapping):
        return None

    raw = group.get(BEDD_PRESSURE_FIELD)
    if raw is None or isinstance(raw, bool):
        return None
    try:
        kpa = float(raw)
    except (TypeError, ValueError):
        return None
    if kpa <= 0.0:
        return None
    return kpa


def bedd_meteorology_number(
    bedd_json: Mapping[str, Any] | None, field: str
) -> float | None:
    """BEDD 气象组取数值字段（嵌套形状）⇒ 取不到返回 ``None``。"""
    if not bedd_json:
        return None
    group = bedd_json.get(BEDD_PRESSURE_GROUP)
    if not isinstance(group, Mapping):
        return None
    raw = group.get(field)
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    return value


def bedd_temperature_c(bedd_json: Mapping[str, Any] | None) -> float | None:
    """项目 BEDD 气象·温度（°C）；缺失或非物理 ⇒ ``None``。"""
    value = bedd_meteorology_number(bedd_json, "temperature")
    if value is None or value <= -273.15:
        return None
    return value


def bedd_humidity_pct(bedd_json: Mapping[str, Any] | None) -> float | None:
    """项目 BEDD 气象·相对湿度（%）；缺失或越界 ⇒ ``None``。"""
    value = bedd_meteorology_number(bedd_json, "humidity")
    if value is None or not (0.0 <= value <= 100.0):
        return None
    return value


@dataclass(frozen=True)
class ProjectAirState:
    """项目 BEDD 的空气状态（气压 + 干球温度 + 相对湿度）。"""

    pressure_pa: float
    pressure_source: str
    temperature_c: float | None
    humidity_pct: float | None


async def resolve_project_air_state(
    db: AsyncSession, project_id: uuid.UUID
) -> ProjectAirState:
    """一次查询取项目的基准气压、温度与相对湿度（均来自 BEDD 气象组）。"""
    from app.models.project import Project

    project = await db.get(Project, project_id)
    bedd = project.bedd_json if project else None
    kpa = bedd_pressure_kpa(bedd)
    if kpa is None:
        pressure_pa, pressure_source = STANDARD_ATMOSPHERE_PA, "STANDARD"
    else:
        pressure_pa, pressure_source = kpa * PA_PER_KPA, "PROJECT_BEDD"
    return ProjectAirState(
        pressure_pa=pressure_pa,
        pressure_source=pressure_source,
        temperature_c=bedd_temperature_c(bedd),
        humidity_pct=bedd_humidity_pct(bedd),
    )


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
    kpa = bedd_pressure_kpa(bedd_json)
    if kpa is None:
        return STANDARD_ATMOSPHERE_PA
    return kpa * PA_PER_KPA


async def resolve_atmosphere_basis(
    db: AsyncSession, project_id: uuid.UUID
) -> tuple[float, str]:
    """按项目取**基准大气压**（Pa）+ **来源**。

    ⚠️ **批 O · TODO-268**：调用方（psychro 饱和水含量端点）需要知道
    「这个基准是**项目填的**还是**回落的**」⇒ ⇒ ⇒ 光有 Pa **不够**
    ⇒ ⇒ ⇒ 一次查询 ⇒ 同时给**值**和**来源**。

    ⚠️ **一行查询**（`db.get(Project, ...)`）⇒ ⇒ ⇒ 批量路径必须**在循环外**
    解析一次再传下去（否则 N+1）。
    ⚠️ **项目不存在 ⇒ 回落标准大气压**（不抛错）⇒ ⇒ ⇒ 调用点不必再判存在性。

    Returns:
        `(基准 Pa, 来源)` —— 来源 ∈ `{"PROJECT_BEDD", "STANDARD"}`。
    """
    from app.models.project import Project

    project = await db.get(Project, project_id)
    if project is None:
        return STANDARD_ATMOSPHERE_PA, "STANDARD"
    kpa = bedd_pressure_kpa(project.bedd_json)
    if kpa is None:
        return STANDARD_ATMOSPHERE_PA, "STANDARD"
    return kpa * PA_PER_KPA, "PROJECT_BEDD"


async def resolve_atmosphere_pa(db: AsyncSession, project_id: uuid.UUID) -> float:
    """按项目取**基准大气压**（Pa）。

    ⚠️ **一行查询**（`db.get(Project, ...)`）⇒ ⇒ ⇒ 批量路径必须**在循环外**
    解析一次再传下去（否则 N+1）。
    ⚠️ **项目不存在 ⇒ 回落标准大气压**（不抛错）⇒ ⇒ ⇒ 调用点不必再判存在性。
    """
    pa, _source = await resolve_atmosphere_basis(db, project_id)
    return pa


async def backfill_atmosphere_pa(db: AsyncSession) -> dict[str, int]:
    """把**存量行**的基准大气压**冻结**（批 M · TODO-264 · **幂等**）。

    ## 冻结成什么

    **迁移时刻的「项目当前基准」**（= `atmosphere_pa_from_bedd(project.bedd_json)`）
    ⇒ ⇒ ⇒ **迁移当日数值不变**（迁移前的读法也是这个基准）
    ⇒ ⇒ ⇒ 之后项目 BEDD 气压再怎么改 ⇒ ⇒ ⇒ **已冻结的行含义不变**。

    ## 为什么存量行的值是「迁移时刻的基准」而不是「当初换算时的基准」

    当初换算用的基准**没有落库** ⇒ ⇒ ⇒ 无法复原 ⇒ ⇒ ⇒
    只能冻结成**当前**基准（= 今天的解释）⇒ ⇒ ⇒ 这是**已知的口径差**
    （登记在批 M 计划 §尚未解决的问题第 2 条）。

    ## 为什么状态点是**继承物流**的基准

    状态点属于某条物流 ⇒ ⇒ ⇒ 它的 `press` 与该物流同源 ⇒ ⇒ ⇒
    基准**继承**（而不是各按项目算）⇒ ⇒ ⇒ 链内同基准。

    Returns:
        `{"streams": n, "state_points": m}` —— 各自被写入的行数。
    """
    from sqlalchemy import func, select, text, update

    from app.models.project import Project, Stream, StreamStatePoint

    # 1. 物流：按项目分组（每项目一次基准解析 ⇒ ⇒ ⇒ 不是 N+1）
    null_rows = (
        await db.execute(
            select(Stream.stream_id, Stream.project_id).where(
                Stream.atmosphere_pa.is_(None)
            )
        )
    ).all()
    streams_updated = 0
    by_project: dict[uuid.UUID, list[uuid.UUID]] = {}
    for stream_id, project_id in null_rows:
        by_project.setdefault(project_id, []).append(stream_id)
    for project_id, stream_ids in by_project.items():
        project = await db.get(Project, project_id)
        base = atmosphere_pa_from_bedd(project.bedd_json if project else None)
        # ⚠️ **分批**（SQLite 的绑定参数上限 ~999 ⇒ 大项目一条 SQL 会炸）。
        for chunk in _chunks(stream_ids, _UPDATE_CHUNK_SIZE):
            await db.execute(
                update(Stream)
                .where(Stream.stream_id.in_(chunk))
                .values(atmosphere_pa=base)
            )
        streams_updated += len(stream_ids)

    # 2. 状态点：继承其物流的基准（物流已冻结 ⇒ 子查询拿得到）
    pending_points = (
        await db.execute(
            select(func.count())
            .select_from(StreamStatePoint)
            .where(StreamStatePoint.atmosphere_pa.is_(None))
        )
    ).scalar_one()
    state_points_updated = 0
    if pending_points:
        await db.execute(
            text(
                "UPDATE stream_state_points SET atmosphere_pa = ("
                " SELECT s.atmosphere_pa FROM streams s"
                " WHERE s.stream_id = stream_state_points.stream_id)"
                " WHERE atmosphere_pa IS NULL"
                " AND EXISTS (SELECT 1 FROM streams s"
                " WHERE s.stream_id = stream_state_points.stream_id)"
            )
        )
        state_points_updated = int(pending_points)

    await db.commit()
    return {"streams": streams_updated, "state_points": state_points_updated}


async def backfill_calc_results_atmosphere_pa(db: AsyncSession) -> dict[str, int]:
    """把**存量计算结果行**的基准大气压**冻结**（批 Q · TODO-269 · **幂等**）。

    ## 冻结成什么

    **迁移时刻的「项目当前基准」**（= `atmosphere_pa_from_bedd(project.bedd_json)`）
    ⇒ ⇒ ⇒ 与批 M 的 `backfill_atmosphere_pa` **同一口径** ⇒ ⇒ ⇒
    迁移当日数值不变 ⇒ ⇒ ⇒ 之后项目 BEDD 气压再怎么改 ⇒ ⇒ ⇒ 已冻结的行含义不变。

    ⚠️ **同样的口径差**（批 M 已登记）：存量行**当初算的时候用的基准没有落库**
    ⇒ ⇒ ⇒ 无法复原 ⇒ ⇒ ⇒ 只能冻结成**当前**基准 ⇒ ⇒ ⇒ 这是**已知的口径差**。

    ## ⚠️ 为什么**必须**同时重算 `record_hash`

    `compute_record_hash` 遍历**全部**列（除 PK 与生命周期列）⇒ ⇒ ⇒
    **加列** ⇒ ⇒ ⇒ 存量行的哈希载荷**变了** ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒
    首次 STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 必须重算。

    ## 幂等

    只处理 `atmosphere_pa IS NULL` 的行；`record_hash` 重算本身幂等
    ⇒ ⇒ ⇒ **重复跑无害**。

    Returns:
        `{"psychro_results": n, "cooling_tower_results": m, ...}` ——
        各自被写入的行数 + 两表重算哈希的行数（键 `*_hashes`）。
    """
    from sqlalchemy import select, update

    from app.models.calc import CoolingTowerResult, PsychroResult
    from app.models.project import Project

    result: dict[str, int] = {}
    for key, model in (
        ("psychro_results", PsychroResult),
        ("cooling_tower_results", CoolingTowerResult),
    ):
        pk = model.__table__.primary_key.columns[0]
        null_rows = (
            await db.execute(
                select(pk, model.project_id).where(model.atmosphere_pa.is_(None))
            )
        ).all()
        by_project: dict[uuid.UUID, list[Any]] = {}
        for row_pk, project_id in null_rows:
            by_project.setdefault(project_id, []).append(row_pk)
        updated = 0
        for project_id, pks in by_project.items():
            project = await db.get(Project, project_id)
            base = atmosphere_pa_from_bedd(project.bedd_json if project else None)
            # ⚠️ **分批**（SQLite 的绑定参数上限 ~999 ⇒ 大项目一条 SQL 会炸）。
            for chunk in _chunks(pks, _UPDATE_CHUNK_SIZE):
                await db.execute(
                    update(model).where(pk.in_(chunk)).values(atmosphere_pa=base)
                )
            updated += len(pks)
        result[key] = updated

    # ⚠️ 先落库（顺带过期 identity map）⇒ ⇒ ⇒ 下面重算 hash 读到的是**新值**
    await db.commit()

    from app.services.calc_lineage import backfill_record_hash

    result["psychro_results_hashes"] = await backfill_record_hash(
        db, PsychroResult
    )
    result["cooling_tower_results_hashes"] = await backfill_record_hash(
        db, CoolingTowerResult
    )
    await db.commit()
    return result


async def backfill_calc_results_atmosphere_source(db: AsyncSession) -> dict[str, int]:
    """把**存量计算结果行**的**基准来源**补齐（批 S2j · TODO-271 · **幂等**）。

    ## 补什么

    `atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ 只处理
    `IS NULL` 的行 ⇒ ⇒ ⇒ 按**各项目当前**的 BEDD 气压来源填
    ⇒ ⇒ ⇒ 与 `resolve_atmosphere_basis` **同一口径**（用
    `bedd_pressure_kpa` ⇒ ⇒ ⇒ 分得清「项目填了」与「回落标准」）。

    ## ⚠️ 为什么**必须**同时重算 `record_hash`

    `compute_record_hash` 遍历**全部**列（除 PK 与生命周期列）⇒ ⇒ ⇒
    批 S2j **加列** ⇒ ⇒ ⇒ 存量行的哈希载荷**变了** ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒
    首次 STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 必须重算。

    ## ⚠️ `merkel_integral` 的存量行**填不了**

    存量行**没有 Merkel 入参** ⇒ ⇒ ⇒ 无法重算 ⇒ ⇒ ⇒ 只能留原值
    ⇒ ⇒ ⇒ 本函数**报告**这批行数（`merkel_integral_unrecomputable`）
    ⇒ ⇒ ⇒ 这是**已知的口径差**（与批 M / 批 Q 同族）。

    ## 幂等

    只处理 `atmosphere_source IS NULL` 的行；`record_hash` 重算本身幂等
    ⇒ ⇒ ⇒ **重复跑无害**。

    Returns:
        `{"psychro_results": n, "cooling_tower_results": m,
        "psychro_results_hashes": a, "cooling_tower_results_hashes": b,
        "merkel_integral_unrecomputable": c}`。
    """
    from sqlalchemy import func, select, update

    from app.models.calc import CoolingTowerResult, PsychroResult
    from app.models.project import Project

    result: dict[str, int] = {}
    for key, model in (
        ("psychro_results", PsychroResult),
        ("cooling_tower_results", CoolingTowerResult),
    ):
        pk = model.__table__.primary_key.columns[0]
        null_rows = (
            await db.execute(
                select(pk, model.project_id).where(model.atmosphere_source.is_(None))
            )
        ).all()
        by_project: dict[uuid.UUID, list[Any]] = {}
        for row_pk, project_id in null_rows:
            by_project.setdefault(project_id, []).append(row_pk)
        updated = 0
        for project_id, pks in by_project.items():
            project = await db.get(Project, project_id)
            source = (
                "PROJECT_BEDD"
                if bedd_pressure_kpa(project.bedd_json if project else None)
                is not None
                else "STANDARD"
            )
            # ⚠️ **分批**（SQLite 的绑定参数上限 ~999 ⇒ 大项目一条 SQL 会炸）。
            for chunk in _chunks(pks, _UPDATE_CHUNK_SIZE):
                await db.execute(
                    update(model).where(pk.in_(chunk)).values(atmosphere_source=source)
                )
            updated += len(pks)
        result[key] = updated

    # ⚠️ 存量行的 `merkel_integral` **无法重算**（没有入参）⇒ ⇒ ⇒ 报告比例。
    unrecomputable = (
        await db.execute(
            select(func.count())
            .select_from(CoolingTowerResult)
            .where(
                CoolingTowerResult.merkel_integral.is_not(None),
                CoolingTowerResult.merkel_t1_c.is_(None),
            )
        )
    ).scalar_one()
    result["merkel_integral_unrecomputable"] = int(unrecomputable)

    # ⚠️ 先落库（顺带过期 identity map）⇒ ⇒ ⇒ 下面重算 hash 读到的是**新值**
    await db.commit()

    from app.services.calc_lineage import backfill_record_hash

    result["psychro_results_hashes"] = await backfill_record_hash(db, PsychroResult)
    result["cooling_tower_results_hashes"] = await backfill_record_hash(
        db, CoolingTowerResult
    )
    await db.commit()
    return result


__all__ = [
    "BEDD_PRESSURE_FIELD",
    "BEDD_PRESSURE_GROUP",
    "FLAT_PRESSURE_KEY",
    "PA_PER_KPA",
    "atmosphere_pa_from_bedd",
    "backfill_atmosphere_pa",
    "backfill_calc_results_atmosphere_pa",
    "backfill_calc_results_atmosphere_source",
    "ProjectAirState",
    "bedd_humidity_pct",
    "bedd_meteorology_number",
    "bedd_pressure_kpa",
    "bedd_temperature_c",
    "resolve_atmosphere_basis",
    "resolve_atmosphere_pa",
    "resolve_project_air_state",
    "row_atmosphere_pa",
]
