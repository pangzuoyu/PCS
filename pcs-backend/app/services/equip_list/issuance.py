"""设备一览表的**签发链接线**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。

裁决原文（A1③）：「设备一览表**走交付物签署矩阵发布**（不是「报表形态直接发」）
⇒ ⇒ ⇒ 矩阵的 `module` / `doc_type` / `version_purpose` / 签署角色 **见「实施参数 P1」**」。

本模块给**两段式发布**的**前半段**（段 A）接线：

```
段 A（POST /api/v1/equipment-list/publish）
    四道发布闸（publish.assert_publish_allowed）
    ⇒ 解析签发矩阵（本模块 · 严：不静默放行）
    ⇒ 取 / 建「设备一览表」交付物（本模块）
    ⇒ DeliverableService.issue(version_purpose='ISSUED_FOR_USE')
    ⇒ 返回 deliverable_id + sign_state（**不产出发布件**）

段 B（签署链最后一步 · app/services/deliverable/sign.py）
    ⇒ artifact_publishers.PUBLISHERS['EQUIP_LIST']
    ⇒ 产出发布件 + 写审计 EQUIP_LIST_PUBLISHED
```

## 矩阵口径（实施参数 P1）

| 维度 | 值 |
|---|---|
| `doc_type` | `EQUIP_LIST` |
| `version_purpose` | `ISSUED_FOR_USE` |
| 签署链 | `DESIGNER`（编制）→ `APPROVER`（批准）· 两步 |

⚠️ **矩阵从哪儿来**：项目**签发绑定**（`project_issuance_matrix_bindings`，
粒度 = 项目 × (类型 × 目的)）⇒ ⇒ ⇒ **项目没绑 ⇒ 409 明确报错**
（`EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`）⇒ ⇒ ⇒ **不静默放行**
（裁决明写：「实施批必须给『无矩阵绑定』的明确报错」）。
⚠️ **内置矩阵不是兜底放行**：内置的两步矩阵（`EQUIP_LIST_2_LEVEL`）由
**建项目绑定**这条路落下（`SignatureMatrixService.ensure_issuance_matrix`）
⇒ ⇒ ⇒ 走的是**同一张签发绑定表** ⇒ ⇒ ⇒ 绑定永远有 ⇒ ⇒ ⇒ 无绑定 ⇒
就是「这个项目还没配」⇒ ⇒ ⇒ 报错。
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DeliverableSignStatus
from app.core.errors import PcsError
from app.db.locking import apply_row_lock
from app.models.deliverable import Deliverable, SignatureMatrix
from app.services.signature_matrix_service import SignatureMatrixService

#: 设备一览表在**签发链**上的两个维度（实施参数 P1 · 裁决 2026-12-17 A1③）。
EQUIP_LIST_DOC_TYPE = "EQUIP_LIST"
EQUIP_LIST_VERSION_PURPOSE = "ISSUED_FOR_USE"


async def resolve_publish_matrix(
    db: AsyncSession, *, project_id: uuid.UUID
) -> SignatureMatrix:
    """解析设备一览表发布要用的**签发矩阵**（严：不静默放行）。

    ⚠️ **只认项目自己的绑定**（`project_issuance_matrix_bindings`）⇒ ⇒ ⇒
    别的项目的矩阵**永远不会被本项目捡走**（跨项目签署泄漏）。

    Raises:
        PcsError 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND` —— 项目没绑这张矩阵。
        PcsError 409 `EQUIP_LIST_PUBLISH_MATRIX_MISMATCH` —— 绑了，但那张矩阵
            自己的 `doc_type` / `version_purpose` **不是**设备一览表发布要的那对
            （例如绑定之后矩阵被改过目的 ⇒ 逐值相等闸拦下）。
    """
    matrix = await SignatureMatrixService.resolve_issuance_matrix(
        db,
        project_id=project_id,
        doc_type=EQUIP_LIST_DOC_TYPE,
        version_purpose=EQUIP_LIST_VERSION_PURPOSE,
    )
    if matrix is None:
        raise PcsError(
            code="EQUIP_LIST_PUBLISH_MATRIX_UNBOUND",
            message=(
                f"项目 {project_id} 没有绑定「设备一览表 · 签发」签署矩阵"
                f"（doc_type={EQUIP_LIST_DOC_TYPE} · "
                f"version_purpose={EQUIP_LIST_VERSION_PURPOSE}）"
                "⇒ 不许发布（设备一览表必须走交付物签署矩阵发布）"
            ),
            status=409,
        )
    if (
        matrix.doc_type != EQUIP_LIST_DOC_TYPE
        or matrix.version_purpose != EQUIP_LIST_VERSION_PURPOSE
    ):
        raise PcsError(
            code="EQUIP_LIST_PUBLISH_MATRIX_MISMATCH",
            message=(
                f"项目 {project_id} 绑定的签署矩阵 {matrix.matrix_name!r} 的维度是 "
                f"（doc_type={matrix.doc_type} · version_purpose="
                f"{matrix.version_purpose}）⇒ 与设备一览表发布要的"
                f"（{EQUIP_LIST_DOC_TYPE} · {EQUIP_LIST_VERSION_PURPOSE}）不符"
                "⇒ 不许发布"
            ),
            status=409,
        )
    return matrix


def build_latest_equip_list_deliverable_for_update_stmt(
    project_id: uuid.UUID,
):
    """锁项目**最新**设备一览表交付物（锁序：Deliverable → 设备行）。"""
    return apply_row_lock(
        select(Deliverable)
        .where(
            Deliverable.project_id == project_id,
            Deliverable.deliverable_type == EQUIP_LIST_DOC_TYPE,
        )
        .order_by(
            Deliverable.created_at.desc(),
            Deliverable.deliverable_id.desc(),
        )
        .limit(1)
    )


async def lock_latest_equip_list_deliverable(
    db: AsyncSession, *, project_id: uuid.UUID
) -> Deliverable | None:
    """段 A 在锁设备行**之前**先锁最新交付物（避免与段 B 签署成环）。"""
    return (
        await db.execute(
            build_latest_equip_list_deliverable_for_update_stmt(project_id)
        )
    ).scalar_one_or_none()


async def get_or_create_equip_list_deliverable(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    matrix_id: uuid.UUID,
) -> Deliverable:
    """取（必要时建）项目的「设备一览表」交付物。

    ## 复用规则（**为什么要分情况**）

    | 现状 | 处置 | 为什么 |
    |---|---|---|
    | 没有交付物 | **建一张** | 第一次发布 |
    | 有，且 `DRAFT`（被退回过）| **复用**（重新签发 = 同一张单的下一 rev）| 返工是**同一份文件**的下一版 |
    | 有，且 `PENDING`（签署中）| **复用** ⇒ `issue` 抛 `DELIVERABLE_ALREADY_ISSUED` | 并行签发两版同用途 = 明确报错，不静默 |
    | 有，且 `APPROVED` / `OBSOLETE` | **建一张新的** | 已批准的终态交付物**不许再签发**（既有闸 `DELIVERABLE_NOT_REISSUABLE`）⇒ 设备台账会变 ⇒ 新的发布 = **新的对外文件** |

    ⚠️ **编号**走模板（`{项目号}-EQUIP_LIST-{序号}`）⇒ ⇒ ⇒ 可读且全局唯一
    （`deliverables.doc_no` 有全局唯一约束 ⇒ 「先建行后补号」会 500）。
    ⚠️ **scope** 用 `CUSTOM` + `doc_no` ⇒ ⇒ ⇒ 因为 `uq_deliverables_scope` =
    (project_id, deliverable_type, scope_type, scope_value) ⇒ ⇒ ⇒ 用
    `PROJECT_ALL/ALL` 的话**第二张设备一览表插不进去**（与变更单同款约束）。
    """
    # ⚠️ **懒导入**：`app.services.deliverable_service` 与
    # `app.services.numbering_service` 都在服务层 ⇒ ⇒ ⇒ 模块级 import
    # 会与 `deliverable/*` 那组 mixin 形成环 ⇒ ⇒ ⇒ 运行时再取。
    from app.services.deliverable_service import DeliverableService
    from app.services.numbering_service import NumberingService

    latest = (
        await db.execute(
            select(Deliverable)
            .where(
                Deliverable.project_id == project_id,
                Deliverable.deliverable_type == EQUIP_LIST_DOC_TYPE,
            )
            .order_by(Deliverable.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest is not None and latest.sign_status in (
        DeliverableSignStatus.DRAFT,
        DeliverableSignStatus.PENDING,
    ):
        # ⚠️ `matrix_id`（语义 = 「默认矩阵」）跟随项目当前绑定刷新 ⇒ ⇒ ⇒
        # 项目换矩阵后，**新建的版本**用新矩阵（旧版本用签发时冻结的快照）。
        if latest.matrix_id != matrix_id:
            latest.matrix_id = matrix_id
            await db.flush()
        return latest

    template = await NumberingService(db).get_or_create_equip_list_template()
    doc_no = await DeliverableService.render_doc_no(
        db,
        project_id=project_id,
        template_id=template.template_id,
        doc_type=EQUIP_LIST_DOC_TYPE,
    )
    deliverable = Deliverable(
        project_id=project_id,
        deliverable_type=EQUIP_LIST_DOC_TYPE,
        scope_type="CUSTOM",
        scope_value=doc_no,
        doc_no=doc_no,
        doc_no_mode="TEMPLATE",
        numbering_template_id=template.template_id,
        title="设备一览表",
        current_rev="0",
        version_purpose=EQUIP_LIST_VERSION_PURPOSE,
        sign_status=DeliverableSignStatus.DRAFT,
        matrix_id=matrix_id,
    )
    db.add(deliverable)
    await db.flush()
    return deliverable
