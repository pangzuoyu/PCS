"""交付物的**产出钩子**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。

## 为什么有这一层

设备一览表改成**走交付物签署矩阵发布** ⇒ ⇒ ⇒ 它的**发布件**不是「请求时
顺手生成」，而是**签署链最后一步签完之后**才产出 ⇒ ⇒ ⇒ 产出那一刻需要一个
**按交付物类型分派**的钩子 ⇒ ⇒ ⇒ 就是本模块。

```
sign.py（最后一步签完 ⇒ 交付物 APPROVED）
    ⇒ PUBLISHERS.get(deliverable.deliverable_type)
    ⇒ publish_equip_list_artifact(...)
        ⇒ 段 B 的内容闸（零设备 / 待重算 / 非 CHECKED / 来源未知）
        ⇒ build_publish_artifact（产出 XLSX）
        ⇒ 审计 EQUIP_LIST_PUBLISHED
```

⚠️ **只挂 `EQUIP_LIST`** ⇒ ⇒ ⇒ 其余交付物**零行为变化**（既有签发流程
完全不受影响）⇒ ⇒ ⇒ 键不在表里 ⇒ 直接返回 ⇒ 不产出任何东西。

⚠️ **段 B 也要过闸**（严闸）：段 A（请求时）到段 B（签完）之间**设备台账
可能变了**（新增未签审设备 / 来源未知）⇒ ⇒ ⇒ 交付出去的那份 XLSX 是**按
段 B 的数据渲染**的 ⇒ ⇒ ⇒ 闸就必须**按段 B 的数据**判 ⇒ ⇒ ⇒ 只核**内容**
（窗口类闸在段 A 核过 —— 段 B 时窗口年龄必然超限 ⇒ 再核就永远发不出去）。
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction
from app.models.deliverable import Deliverable, DeliverableVersion
from app.models.report import ReportFile
from app.services.audit_service import AuditService


async def publish_equip_list_artifact(
    db: AsyncSession,
    *,
    deliverable: Deliverable,
    version: DeliverableVersion,
    actor_user_id: uuid.UUID,
) -> ReportFile:
    """设备一览表的**发布件产出**（签署链最后一步触发）。

    ⚠️ **懒导入** `app.services.equip_list.publish` ⇒ ⇒ ⇒ 免成环
    （`publish` → 本仓的 `deliverable` 侧 → …）。
    """
    from app.core.errors import PcsError
    from app.services.equip_list.publish import (
        assert_publish_content_allowed,
        build_publish_artifact,
        equipment_ledger_fingerprint,
    )

    # ⚠️ **段 B 的内容闸**（严闸）—— 交付那一刻再核一遍。
    window = await assert_publish_content_allowed(db, deliverable.project_id)

    # ⚠️ **段 B 台账复核**（人裁 2026-12-19 · TODO-335）：段 A 到段 B 之间
    #    台账变了 ⇒ 409（签出去的文件内容与段 A 核过的不是一份台账）。
    #    不再复核窗口年龄（签名期间必然超龄）。
    expected_hash = (version.record_snapshot_json or {}).get("equipment_ledger_hash")
    if expected_hash:
        current_hash = await equipment_ledger_fingerprint(
            db, project_id=deliverable.project_id
        )
        if current_hash != expected_hash:
            raise PcsError(
                code="EQUIP_LIST_LEDGER_CHANGED",
                message=(
                    "自发布请求（段 A）以来设备台账已变更 ⇒ 不能产出发布件"
                    "⇒ 请重新发布"
                ),
                status=409,
                detail={
                    "deliverable_id": str(deliverable.deliverable_id),
                    "deliverable_version_id": str(version.version_id),
                    "expected_equipment_ledger_hash": expected_hash,
                    "current_equipment_ledger_hash": current_hash,
                },
            )

    row = await build_publish_artifact(db, project_id=deliverable.project_id)

    published_at = dt.datetime.now(dt.UTC)
    await AuditService(db).write(
        action=AuditAction.EQUIP_LIST_PUBLISHED,
        resource_type="equipment_list",
        resource_id=deliverable.project_id,
        user_id=actor_user_id,
        detail={
            "report_file_id": str(row.report_file_id),
            "deliverable_id": str(deliverable.deliverable_id),
            "deliverable_version_id": str(version.version_id),
            "doc_no": deliverable.doc_no,
            "rev": version.rev,
            "window": window.as_dict(),
            "equipment_ledger_hash": (
                (version.record_snapshot_json or {}).get("equipment_ledger_hash")
            ),
            "approved_by": str(actor_user_id),
            "published_at": published_at.isoformat(),
        },
    )
    return row


#: **交付物类型 → 产出钩子**（批 2 Task 6）。
#:
#: ⚠️ **只挂 `EQUIP_LIST`** ⇒ ⇒ ⇒ 其余交付物**零行为变化**。
#:
#: ⚠️ 键 = `deliverables.deliverable_type`（`DeliverableType` 词表）⇒ ⇒ ⇒
#: 不认别名、不认通配 ⇒ ⇒ ⇒ 拼错就**不产出**（静默）⇒ ⇒ ⇒ 新增类型时
#: 必须在这里显式登记。
PUBLISHERS: dict[str, Callable[..., Awaitable[ReportFile]]] = {
    "EQUIP_LIST": publish_equip_list_artifact,
}
