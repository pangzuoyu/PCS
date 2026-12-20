"""**发布就绪度口径**（唯一真相源）—— 批 2 Task 1（盘点脚本）与 Task 4（发布闸）**共用**。

## 为什么要有这个模块

批 2 裁决 A1（`TODO-311`）给设备一览表发布加**四类边界硬阻断** ⇒ ⇒ ⇒
「哪些存量会被拦下」需要一份**可复跑的盘点清单** ⇒ ⇒ ⇒ 而**清单与闸
必须判据逐字一致** ⇒ ⇒ ⇒ 否则「清单说干净、闸拦下」⇒ ⇒ ⇒ 严闸变成
「天降惊喜」。

⇒ ⇒ ⇒ 本模块只放**判据**（SQL 谓词 + 模块清单 + 样本上限）⇒ ⇒ ⇒
闸（`app/services/equip_list/publish.py`）与盘点
（`scripts/audit_equip_list_publish_readiness.py`）**都从这里取**
⇒ ⇒ ⇒ 漂移无处可生。

## 判据（与裁决 A1 ① 逐条对应）

| # | 判据 | 谓词 | 闸的错误码 |
|---|---|---|---|
| ① | 设备 `sign_status` ≠ `CHECKED` | `non_checked_predicate()` | `…DEVICE_NOT_CHECKED` |
| ② | 来源未知（模块为空 / 不在 8 模块内）| `unknown_source_predicate()` | `…SOURCE_UNKNOWN` |
| ③ | 项目零设备行 | `zero_device_projects_stmt()` | `…NO_EQUIPMENT` |
| ④ | 窗口实际年龄超限 | `window_age_stmt()` | `…WINDOW_EXPIRED` |
| ⑤ | 设备 `actual_data_status == NEED_RECALC` | `need_recalc_predicate()` | `…RECALC_REQUIRED` |

（错误码全名前缀 = `EQUIP_LIST_PUBLISH_`）

⚠️ **③/④ 不是「设备行上的谓词」** ⇒ ⇒ ⇒ ③ 是「项目维度计数为 0」、
④ 是「**时间相关**的最老未收敛来源」⇒ ⇒ ⇒ 两者在盘点清单里分别是
「零设备项目列表」与「每个项目当前的最老窗口年龄」。

## ⚠️ 改这里的判据 ⇒ ⇒ ⇒ 闸与清单**同时**变
⇒ ⇒ ⇒ 不许在 `publish.py` / 盘点脚本里**另抄一份** ⇒ ⇒ ⇒ 抄一份 = 漂移的起点。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Select, func, or_, select, union_all
from sqlalchemy.sql.expression import ColumnElement

from app.core.enums import VERSION_PURPOSE_VALUES, ActualDataStatus, RecordSignStatus9
from app.models.deliverable import SignatureMatrix
from app.models.equipment import EquipmentList
from app.models.project import Project
from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS

#: 8 个来源模块名（**从真相源派生** ⇒ ⇒ ⇒ 不手抄第二张表）。
SOURCE_MODULE_NAMES: tuple[str, ...] = tuple(s.module for s in SOURCE_MODULE_SPECS)

#: 错误信封里回给调用方的样本条数上限（盘点清单同上限 ⇒ ⇒ ⇒ 同形）。
SAMPLE_LIMIT = 20

#: 来源侧的「已变」三态 ⇒ 与前端「同步中」判据**逐字一致**
#: （`pcs-frontend/src/pages/equip/EquipmentListPage.tsx` 的 `syncTag`）。
SYNCING_SOURCE_STATES = frozenset(
    {
        RecordSignStatus9.STALE.value,
        RecordSignStatus9.CHANGE_PENDING.value,
        RecordSignStatus9.CHANGED.value,
    }
)


# ---------------------------------------------------------------------------
# 判据（谓词）—— 闸与盘点**共用的真相**
# ---------------------------------------------------------------------------


def non_checked_predicate() -> ColumnElement[bool]:
    """判据 ①：设备 `sign_status` ≠ `CHECKED` ⇒ **未签审的设备不许进发布件**。

    ⚠️ **不排除** `actual_data_status == NEED_RECALC` ⇒ ⇒ ⇒ 同一条设备可能
    同时命中「待重算」与「非 CHECKED」⇒ ⇒ ⇒ 两个码各有各的语义
    ⇒ ⇒ ⇒ **待重算那条先报**（判定顺序见 `publish.py`）。
    """
    return EquipmentList.sign_status != RecordSignStatus9.CHECKED


def need_recalc_predicate() -> ColumnElement[bool]:
    """判据 ⑤：设备 `actual_data_status == NEED_RECALC` ⇒ **待重算硬阻断**。"""
    return EquipmentList.actual_data_status == ActualDataStatus.NEED_RECALC


def unknown_source_predicate() -> ColumnElement[bool]:
    """判据 ②：来源模块为空 **或** 不在 8 模块真相源内。

    ⚠️ `NOT IN` 遇 `NULL` 得 `NULL`（不是真）⇒ ⇒ ⇒ 必须显式 OR 一遍
    `IS NULL` ⇒ ⇒ ⇒ 否则「空来源」会被漏判 ⇒ ⇒ ⇒ **假绿**。
    """
    return or_(
        EquipmentList.source_module.is_(None),
        EquipmentList.source_module.not_in(SOURCE_MODULE_NAMES),
    )


# ---------------------------------------------------------------------------
# 取数语句（闸用；盘点脚本复用**谓词**而非这些语句 ⇒ 口径仍同源）
# ---------------------------------------------------------------------------


def _count_and_sample_stmt(project_id: uuid.UUID, predicate: ColumnElement[bool]) -> Select[tuple]:
    """「全量计数 + 限量样本」的单项目语句（**计数不许被 `LIMIT` 截断**）。

    ⚠️ `count(*) OVER ()` 是**窗口函数** ⇒ ⇒ ⇒ 在 `LIMIT` **之前**求值
    ⇒ ⇒ ⇒ 拿到的是**全量计数** ⇒ ⇒ ⇒ 样本 id 只取前 `SAMPLE_LIMIT` 条
    ⇒ ⇒ ⇒ 内存与设备数脱钩 ✓。
    """
    return (
        select(
            EquipmentList.equipment_id,
            func.count().over().label("total"),
        )
        .where(predicate, EquipmentList.project_id == project_id)
        .order_by(EquipmentList.equipment_id)
        .limit(SAMPLE_LIMIT)
    )


def non_checked_stmt(project_id: uuid.UUID) -> Select[tuple]:
    """判据 ① 的取数（闸用）⇒ `(equipment_id, 该项目内全量计数)`。"""
    return _count_and_sample_stmt(project_id, non_checked_predicate())


def unknown_source_stmt(project_id: uuid.UUID) -> Select[tuple]:
    """判据 ② 的取数（闸用）⇒ `(equipment_id, 该项目内全量计数)`。"""
    return _count_and_sample_stmt(project_id, unknown_source_predicate())


def need_recalc_stmt(project_id: uuid.UUID) -> Select[tuple]:
    """判据 ⑤ 的取数（闸用）⇒ `(equipment_id, 该项目内全量计数)`。"""
    return _count_and_sample_stmt(project_id, need_recalc_predicate())


def zero_device_projects_stmt() -> Select[tuple]:
    """判据 ③：**零设备行**的项目 ⇒ `(project_id, project_no)`。

    ⚠️ **以项目表为基**（不是以设备表）⇒ ⇒ ⇒ 「一个设备都没有的项目」
    也会被列出来 ⇒ ⇒ ⇒ 否则「零设备」永远查不出来 ⇒ ⇒ ⇒ 漏判 = 假绿。
    """
    return (
        select(Project.project_id, Project.project_no)
        .outerjoin(EquipmentList, EquipmentList.project_id == Project.project_id)
        .group_by(Project.project_id, Project.project_no)
        .having(func.count(EquipmentList.equipment_id) == 0)
        .order_by(Project.project_no)
    )


def stale_matrix_purpose_stmt() -> Select[tuple]:
    """判据（词表侧）：矩阵的 `version_purpose` **不在 13 值词表内**。

    ⚠️ 真相源 = `app/core/enums.py::VERSION_PURPOSE_VALUES` ⇒ ⇒ ⇒
    **不许**在脚本里另抄一份 13 个字符串 ⇒ ⇒ ⇒ 抄一份 = 词表漂移的起点。
    """
    return (
        select(
            SignatureMatrix.matrix_id,
            SignatureMatrix.matrix_name,
            SignatureMatrix.version_purpose,
        )
        .where(SignatureMatrix.version_purpose.not_in(VERSION_PURPOSE_VALUES))
        .order_by(SignatureMatrix.matrix_name)
    )


def _syncing_source_ts_union(project_id: uuid.UUID | None):
    """「同步中」来源的 `change_pending_since` ⇒ 8 个来源分支的 UNION。

    ⚠️ **只算「设备仍 `CHECKED`」的来源** ⇒ ⇒ ⇒ 与「同步中」的口径一致
    ⇒ ⇒ ⇒ 设备自己已处置（STALE 等）的来源**不算**未收敛窗口
    ⇒ ⇒ ⇒ 那种情形由判据 ① 接手（更早报、更贴切）。

    ⚠️ **年龄的时间戳来源 = `change_pending_since`**（`RecordMixin` 列
    ⇒ `MARK_STALE` / `INITIATE_CHANGE` 时写 ⇒ STALE 与 CHANGE_PENDING 都有）
    ⇒ ⇒ ⇒ **不新造列**。
    """
    branches = []
    for spec in SOURCE_MODULE_SPECS:
        orm_cls = spec.orm_cls
        id_col = getattr(orm_cls, spec.id_col)
        conditions = [
            EquipmentList.source_module == spec.module,
            EquipmentList.sign_status == RecordSignStatus9.CHECKED,
            orm_cls.sign_status.in_(SYNCING_SOURCE_STATES),
            orm_cls.change_pending_since.is_not(None),
        ]
        if project_id is not None:
            conditions.append(EquipmentList.project_id == project_id)
        branches.append(
            select(
                EquipmentList.project_id.label("project_id"),
                orm_cls.change_pending_since.label("ts"),
            )
            .select_from(EquipmentList)
            .join(orm_cls, id_col == EquipmentList.source_record_id)
            .where(*conditions)
        )
    return union_all(*branches).subquery()


def window_age_stmt(project_id: uuid.UUID) -> Select[tuple]:
    """判据 ④（闸用）：本项目「同步中」来源的**最老** `change_pending_since`。"""
    union = _syncing_source_ts_union(project_id)
    return select(func.min(union.c.ts)).select_from(union)


def window_age_by_project_stmt() -> Select[tuple]:
    """判据 ④（盘点用）：**每个项目**的最老 `change_pending_since`。"""
    union = _syncing_source_ts_union(None)
    return (
        select(union.c.project_id, func.min(union.c.ts))
        .select_from(union)
        .group_by(union.c.project_id)
    )


def as_utc(ts: datetime | None) -> datetime | None:
    """把数据库取回的时间戳**统一成 UTC 感知** ⇒ ⇒ ⇒ 可与 `now` 相减。

    ⚠️ **SQLite 取回的是 naive**（PG 的 `timestamptz` 取回 tz-aware）
    ⇒ ⇒ ⇒ 直接相减会 `TypeError: can't subtract offset-naive and offset-aware`
    ⇒ ⇒ ⇒ 单测跑内存 SQLite ⇒ ⇒ ⇒ 这里补 UTC 标记。
    """
    if ts is None:
        return None
    if ts.tzinfo is None:
        return ts.replace(tzinfo=UTC)
    return ts.astimezone(UTC)


def window_age_seconds(oldest: datetime | None, now: datetime | None = None) -> int | None:
    """窗口**实际年龄**（秒）⇒ 无未收敛来源 ⇒ `None`。"""
    if oldest is None:
        return None
    reference = now or datetime.now(UTC)
    return max(0, int((reference - as_utc(oldest)).total_seconds()))


__all__ = [
    "SAMPLE_LIMIT",
    "SOURCE_MODULE_NAMES",
    "SYNCING_SOURCE_STATES",
    "as_utc",
    "need_recalc_predicate",
    "need_recalc_stmt",
    "non_checked_predicate",
    "non_checked_stmt",
    "stale_matrix_purpose_stmt",
    "unknown_source_predicate",
    "unknown_source_stmt",
    "window_age_seconds",
    "window_age_stmt",
    "window_age_by_project_stmt",
    "zero_device_projects_stmt",
]
