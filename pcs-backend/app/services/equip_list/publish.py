"""设备一览表的**发布期闸**（ADR-0025 · 裁决实施批 D · `TODO-240`）。

ADR-0025 的两条发布期条款：

> 「设备一览表（EQUIP_LIST）发布时（P1.2 交付物）**必须等待 CIA 扫描完成**
> 或**显式声明接受窗口期**」

本模块给出那个「等不等」的**事实**与**判定**：

| 事实 | 含义 | 处置 |
|---|---|---|
| `actual_data_status == NEED_RECALC` | CIA **连续扫描失败 3 次** ⇒ 数据本身待重算 ⇒ 扫描**不会**自行完成 | **硬阻断**（409）|
| 来源 ∈ {STALE, CHANGE_PENDING, CHANGED} 且设备仍 `CHECKED` | ADR 的「**同步中**」中间态 ⇒ 传播窗口仍开着 | **窗口阻断**（409），除非显式声明接受 |

⚠️ **判据与前端一致**（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx`
的 `syncTag`）⇒ ⇒ ⇒ 两处看的是**同一份事实**（设备自己的 `sign_status`
+ 来源记录的 `sign_status`）⇒ ⇒ ⇒ 前端显示「同步中」的台账，闸也会拦住。

⚠️ **窗口期长度上限 = 300 秒** ⇒ 声明更长即拒（422）。

⚠️ **这个数的出处**：实施计划 D3 的**人裁**
（`docs/superpowers/plans/2026-12-15-ruling-implementation-batch4.md`）
⇒ ⇒ ⇒ **不是** ADR-0025 的字面条款（ADR `:13` 的「最长 5 分钟」说的是
**CIA 传播窗口的容忍度**，不是「声明窗口期的长度上限」）
⇒ ⇒ ⇒ ADR 措辞待修订 ⇒ `TODO-310`。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ActualDataStatus, RecordSignStatus9, to_value
from app.core.errors import PcsError
from app.db.locking import apply_row_lock
from app.models.equipment import EquipmentList
from app.models.project import Project
from app.models.report import ReportFile
from app.schemas.equip_list import PublishWindowSnapshot
from app.schemas.report_style import ReportStyle
from app.services.equip_list.source_resolver import get_source_sign_statuses
from app.services.report import report_service

#: 显式声明的窗口期**上限**（秒）⇒ 实施计划 D3 的**人裁**口径
#: ⇒ ⚠️ **不是** ADR-0025 的字面条款（ADR 的「≤ 5 分钟」= CIA 传播窗口容忍度）
#: ⇒ ⇒ ⇒ ADR 措辞待修订 ⇒ `TODO-310`。
MAX_WINDOW_SECONDS = 300

#: 错误信封里回给调用方的样本条数上限（不把整个台账塞进 409）。
SAMPLE_LIMIT = 20

#: 来源侧的「已变」三态 ⇒ 与前端「同步中」判据**逐字一致**。
SYNCING_SOURCE_STATES = frozenset(
    {
        RecordSignStatus9.STALE.value,
        RecordSignStatus9.CHANGE_PENDING.value,
        RecordSignStatus9.CHANGED.value,
    }
)


@dataclass(frozen=True)
class PublishWindow:
    """发布时刻的**窗口快照**（发布后仍可引用）。"""

    #: 「同步中」的设备数（窗口仍开着 ⇒ 默认不许发布）。
    syncing_count: int = 0
    #: 「同步中」的设备 id 样本（≤ `SAMPLE_LIMIT`）。
    syncing_equipment_ids: tuple[uuid.UUID, ...] = field(default=())
    #: 待重算的设备数（⇒ **硬阻断**，声明窗口也救不了）。
    need_recalc_count: int = 0
    #: 待重算的设备 id 样本（≤ `SAMPLE_LIMIT`）。
    need_recalc_equipment_ids: tuple[uuid.UUID, ...] = field(default=())

    def as_dict(self) -> dict:
        return {
            "syncing_count": self.syncing_count,
            "need_recalc_count": self.need_recalc_count,
            "syncing_equipment_ids": [str(i) for i in self.syncing_equipment_ids],
            "need_recalc_equipment_ids": [
                str(i) for i in self.need_recalc_equipment_ids
            ],
        }


@dataclass(frozen=True)
class WindowAcceptance:
    """发布方**显式声明接受窗口期**（ADR-0025 的另一半）。"""

    #: 声明接受多长的窗口（秒）⇒ 上限 `MAX_WINDOW_SECONDS`。
    window_seconds: int
    #: 声明的理由（必填 ⇒ 「谁、为什么」可追）。
    reason: str


def _locked_equipment_stmt(project_id: uuid.UUID) -> Select[tuple]:
    """本项目设备行的**加锁读**语句（判据所在的表必须自己被锁）。

    ⚠️ **为什么要锁**（评审 H-1 · 2026-12-15）：闸读完判据之后还要**取数 + 渲染
    + 落盘**，那段时间里 CIA 联动会把设备行改成 STALE ⇒ ⇒ ⇒ 交付出去的那份
    一览表**不再是被判过的那份** ⇒ 审计里却写着「窗口干净」。
    ⇒ ⇒ ⇒ 锁住判据所在的行 ⇒ 联动只能等我们提交 ⇒ 发布件 ≡ 闸判的那份。

    ⚠️ **只取 5 列**（不是整行 ORM 对象）⇒ 内存占用与设备数线性但常数很小。

    ⚠️ **`order_by(equipment_id)`** ⇒ 并发发布时**按主键序**加锁
    ⇒ ⇒ ⇒ 两个发布请求不会互相等死。
    """
    stmt = (
        select(
            EquipmentList.equipment_id,
            EquipmentList.source_module,
            EquipmentList.source_record_id,
            EquipmentList.sign_status,
            EquipmentList.actual_data_status,
        )
        .where(EquipmentList.project_id == project_id)
        .order_by(EquipmentList.equipment_id)
    )
    return apply_row_lock(stmt)


async def assess_publish_window(
    db: AsyncSession, project_id: uuid.UUID
) -> PublishWindow:
    """算这个项目此刻的**发布窗口**。

    ⚠️ **查询条数**：本项目设备行 **1 条**（加锁读）· 来源状态按
    `source_module` 分组 ⇒ **1 + ⌈来源对数 / 500⌉** 条（复用
    `get_source_sign_statuses` · 内部分块）⇒ ⇒ ⇒ **不许 N+1**。
    ⚠️ **行数**（不是查询条数）随设备数线性 —— 那是一次扫描，不是 N+1。
    """
    rows = (await db.execute(_locked_equipment_stmt(project_id))).all()
    if not rows:
        return PublishWindow()

    pairs = {
        (r.source_module, r.source_record_id)
        for r in rows
        if r.source_module and r.source_record_id is not None
    }
    statuses = await get_source_sign_statuses(db, pairs) if pairs else {}

    syncing: list[uuid.UUID] = []
    need_recalc: list[uuid.UUID] = []
    for row in rows:
        if to_value(row.actual_data_status) == ActualDataStatus.NEED_RECALC.value:
            need_recalc.append(row.equipment_id)
            continue
        if to_value(row.sign_status) != RecordSignStatus9.CHECKED.value:
            continue
        key = (row.source_module, row.source_record_id)
        if statuses.get(key) in SYNCING_SOURCE_STATES:
            syncing.append(row.equipment_id)

    return PublishWindow(
        syncing_count=len(syncing),
        syncing_equipment_ids=tuple(syncing[:SAMPLE_LIMIT]),
        need_recalc_count=len(need_recalc),
        need_recalc_equipment_ids=tuple(need_recalc[:SAMPLE_LIMIT]),
    )


async def assert_publish_allowed(
    db: AsyncSession,
    project_id: uuid.UUID,
    acceptance: WindowAcceptance | None,
) -> PublishWindow:
    """发布前的闸。**放行** ⇒ 返回窗口快照；**拒绝** ⇒ 抛 `PcsError`。

    判定顺序（有意为之）：

    1. **待重算 ⇒ 硬阻断**（409）—— 数据本身待重算 ⇒ 不是窗口问题
       ⇒ ⇒ ⇒ 声明窗口也救不了。
    2. **声明本身不合法 ⇒ 422**（窗口超上限 / 没写理由）—— 请求不合法。
    3. **窗口开着且没有声明 ⇒ 409**。

    ⚠️ 第 1 条排在第 2 条前面 ⇒ ⇒ ⇒ 两者同时成立时报**更硬**的那条。
    """
    window = await assess_publish_window(db, project_id)

    if window.need_recalc_count:
        raise PcsError(
            code="EQUIP_LIST_PUBLISH_RECALC_REQUIRED",
            message=(
                f"项目 {project_id} 有 {window.need_recalc_count} 台设备待重算"
                "（CIA 连续扫描失败 3 次）⇒ 数据本身尚未收敛 ⇒ 不许发布"
            ),
            status=409,
            detail=window.as_dict(),
        )

    if acceptance is not None:
        # ⚠️ **一类语义 = 一个错误码**（评审 H-3 / A1 · 2026-12-15）：
        # 「声明本身不合法」的两个成因（窗口非正 / 没写理由）**合并成一个码**
        # ⇒ ⇒ ⇒ 一个码 ⇒ 一条文案 ⇒ `/meta/error-codes` 里分得开。
        # ⇒ ⇒ ⇒ 且**三个分支都带 detail** ⇒ 同一码的响应形状一致。
        if acceptance.window_seconds <= 0 or not acceptance.reason.strip():
            raise PcsError(
                code="EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID",
                message=(
                    "显式声明接受窗口期不合法：window_seconds 须为正整数秒，"
                    "且须写明理由"
                ),
                status=422,
                detail=window.as_dict(),
            )
        if acceptance.window_seconds > MAX_WINDOW_SECONDS:
            raise PcsError(
                code="EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG",
                message=(
                    f"声明的窗口期 {acceptance.window_seconds} 秒超过上限 "
                    f"{MAX_WINDOW_SECONDS} 秒（5 分钟）"
                ),
                status=422,
                detail=window.as_dict(),
            )

    if window.syncing_count and acceptance is None:
        raise PcsError(
            code="EQUIP_LIST_PUBLISH_WINDOW_OPEN",
            message=(
                f"项目 {project_id} 有 {window.syncing_count} 台设备处于「同步中」"
                "（来源已变、设备未跟上）⇒ 须等待 CIA 扫描完成，"
                "或显式声明接受窗口期"
            ),
            status=409,
            detail=window.as_dict(),
        )

    return window


async def build_publish_artifact(
    db: AsyncSession, *, project_id: uuid.UUID
) -> ReportFile:
    """生成**发布件**（设备一览表 XLSX 报表）。

    ⚠️ **ctx（页眉 / 页脚元数据）从项目行取**（评审 C1 · 2026-12-15）：
    此前 ctx 三项全空 ⇒ 交付出去的那份 XLSX **页眉页脚全空** ⇒
    收件人看不出它是哪个项目的哪份文件 ⇒ **不可溯源**。
    ⇒ ⇒ ⇒ `project_no` / `doc_no` 取自 `projects` 行。

    ⚠️ `rev`（版本号）**留空**：版本号属于版本序列 / 交付物签署发布那条路
    （SPEC P7 §189 / P8 §165）⇒ ⇒ ⇒ 本批**没做**（`TODO-308`）⇒
    ⇒ ⇒ ⇒ 编一个版本号出来是**假信息** ⇒ 宁可空着。
    """
    project = await db.get(Project, project_id)
    project_no = project.project_no if project else ""
    ctx = {
        "project_no": project_no,
        "doc_no": f"EQ-{project_no}" if project_no else "",
        "rev": "",
    }
    return await report_service.generate(
        report_type="EQUIPMENT_LIST",
        project_id=project_id,
        record_ids=[],
        output_format="xlsx",
        style=ReportStyle(),
        ctx=ctx,
        db=db,
    )


def to_window_snapshot(window: PublishWindow) -> PublishWindowSnapshot:
    """窗口快照 → **契约模型**（单一序列化出口 · 评审 B-1 · 2026-12-15）。"""
    return PublishWindowSnapshot(
        syncing_count=window.syncing_count,
        need_recalc_count=window.need_recalc_count,
        syncing_equipment_ids=list(window.syncing_equipment_ids),
        need_recalc_equipment_ids=list(window.need_recalc_equipment_ids),
    )


__all__ = [
    "MAX_WINDOW_SECONDS",
    "SYNCING_SOURCE_STATES",
    "PublishWindow",
    "WindowAcceptance",
    "assert_publish_allowed",
    "assess_publish_window",
    "build_publish_artifact",
    "to_window_snapshot",
]
