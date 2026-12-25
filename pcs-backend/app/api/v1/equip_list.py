"""S1-4b EQUIP_LIST API endpoints。

Per R8 ruling 补 API 层；与 sync_service (S1-4) 协同：

端点（4 endpoints）：
- GET    /api/v1/equipment-list             → EquipListListResponse（按过滤条件分页查询）
- GET    /api/v1/equipment-list/{id}        → EquipListResponse（单条记录）
- POST   /api/v1/equipment-list/{id}/sync   → EquipListSyncResponse（手动 trigger sync_from_source）
- POST   /api/v1/equipment-list/bulk-sync   → EquipListBulkSyncResponse（批量 sync）

设计要点：
- ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 sync_from_source 写路径一致）
- POST /sync + /bulk-sync：调 sync_from_source / bulk_sync_from_sources
- GET list：调 list_equipment_records；带 limit/offset + 6 维 filter
- 不写 EquipmentList CRUD（POST 创建/PUT 更新/DELETE）—— 留 S1-4c follow-up
"""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import WORKFLOW_ERRORS
from app.api.v1._guard import check_project_access_or_404, require_project_role
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import AuditAction, EquipmentStatus, RecordSignStatus9, to_value
from app.core.errors import ErrorResponse, PcsError
from app.db.session import get_db
from app.schemas.equip_list import (
    EquipListBulkSyncRequest,
    EquipListBulkSyncResponse,
    EquipListListResponse,
    EquipListResponse,
    EquipListRestoreResponse,
    EquipListSyncRequest,
    EquipListSyncResponse,
    EquipmentListPublishErrorResponse,
    EquipmentListPublishRequest,
    EquipmentListPublishResponse,
    EquipmentPowerReference,
    EquipmentPowerReferenceRequest,
    PublishWindowSnapshot,
)
from app.services.advisory_lock import acquire_record_lock
from app.services.audit_service import AuditService
from app.services.deliverable_service import DeliverableService
from app.services.equip_list import persist_service, sync_service
from app.services.equip_list.issuance import (
    EQUIP_LIST_VERSION_PURPOSE,
    get_or_create_equip_list_deliverable,
    lock_latest_equip_list_deliverable,
    resolve_publish_matrix,
)
from app.services.equip_list.publish import (
    WindowAcceptance,
    assert_publish_allowed,
    assess_publish_window,
    equipment_ledger_fingerprint,
    to_window_snapshot,
)
from app.services.user_project_service import (
    UserProjectService,
    has_project_access,
)

router = APIRouter(prefix="/equipment-list", tags=["equipment-list"])


async def _source_project_allowed(
    db: AsyncSession,
    *,
    source_module: str,
    source_record_id: uuid.UUID,
    user_id: uuid.UUID,
    actor_roles: list[str],
) -> tuple[bool, str]:
    """源记录所在的**项目**我有没有访问权？（无源记录 ⇒ 「不拦」）。

    ⚠️ **返回 (True, "")** 的两种情形：
    ① 源记录**不存在**（⇒ ⇒ 真正的 sync 会自己抛「not found」⇒ ⇒ 不必这里拦）
    ② `source_module` **不在** dispatcher 表内（⇒ ⇒ sync 会抛
       `UnsupportedSourceModuleError`）⇒ ⇒ 同样不必这里拦。

    ⇒ ⇒ 所以本函数**只拦「源记录存在、但我无权」**这一种情形。
    """
    from app.services.equip_list.source_resolver import get_source_record

    try:
        source = await get_source_record(source_module, source_record_id, db)
    except Exception:  # noqa: BLE001 —— 不支持的 module ⇒ 交给 sync 自己报错
        return True, ""
    if source is None:
        return True, ""
    project_id = getattr(source, "project_id", None)
    if project_id is None:
        return True, ""
    if await has_project_access(
        db, user_id=user_id, project_id=project_id, actor_roles=actor_roles
    ):
        return True, ""
    return False, f"无权同步项目 {project_id} 的设备"


async def _guard_source_project(
    db: AsyncSession,
    *,
    source_module: str,
    source_record_id: uuid.UUID,
    user_id: uuid.UUID,
    actor_roles: list[str],
) -> None:
    """单条 sync 的写面守卫 —— 无权 ⇒ ⇒ **404**（与「不存在」同形）。"""
    allowed, reason = await _source_project_allowed(
        db,
        source_module=source_module,
        source_record_id=source_record_id,
        user_id=user_id,
        actor_roles=actor_roles,
    )
    if allowed:
        return
    raise HTTPException(
        status_code=404,
        detail=persist_service.source_not_found_message(source_record_id),
    )


def _power_reference_from_record(record) -> EquipmentPowerReference | None:
    params = record.design_parameters_json
    if not isinstance(params, dict):
        return None
    raw = params.get("power_reference")
    if not isinstance(raw, dict) or not raw.get("electrical_spec_key"):
        return None
    try:
        return EquipmentPowerReference.model_validate(raw)
    except Exception:  # noqa: BLE001 —— 脏历史数据不阻断整行返回
        return None


def _to_response(record, *, source_sign_status: str | None = None) -> EquipListResponse:
    """ORM → Pydantic response mapper。

    sign_status 接受 enum 或 str（per bug-116 lesson：跨 DB dual-format）。

    ⚠️ `source_sign_status` = **来源记录**的签署状态（ADR-0025 的第二个事实）
    ⇒ ⇒ **设备自己**的 `sign_status` 表达不了「来源已变、设备还没跟上」
    ⇒ ⇒ ⇒ 传 None = 来源行不存在 / 来源模块不受支持。
    """
    ss_value = to_value(record.sign_status)
    return EquipListResponse(
        equipment_id=record.equipment_id,
        equipment_type_project_id=record.equipment_type_project_id,
        type_code=record.type_code,
        equipment_name=record.equipment_name,
        equipment_description=record.equipment_description,
        tag_number=record.tag_number,
        vendor=record.vendor,
        vendor_model=record.vendor_model,
        source_module=record.source_module,
        source_service=record.source_service,
        source_record_id=record.source_record_id,
        procurement_status=record.procurement_status,
        installation_location=record.installation_location,
        net_weight=record.net_weight,
        equipment_status=record.equipment_status,
        sign_status=ss_value,
        actual_data_status=to_value(record.actual_data_status),
        source_sign_status=source_sign_status,
        project_id=record.project_id,
        workspace_id=record.workspace_id,
        power_reference=_power_reference_from_record(record),
        created_at=record.created_at.isoformat() if record.created_at else None,
        updated_at=record.updated_at.isoformat() if record.updated_at else None,
    )


async def _source_status_map(
    db: AsyncSession, records: list
) -> dict[tuple[str, uuid.UUID], str]:
    """批量取这些设备行对应的**来源记录**签署状态（ADR-0025）。

    ⚠️ **只查有 source 的行**（``source_module`` + ``source_record_id`` 都齐）
    ⇒ ⇒ ⇒ 查询条数 ≤ 模块数（**不许 N+1**）。
    """
    from app.services.equip_list.source_resolver import get_source_sign_statuses

    pairs = [
        (r.source_module, r.source_record_id)
        for r in records
        if r.source_module and r.source_record_id is not None
    ]
    if not pairs:
        return {}
    return await get_source_sign_statuses(db, pairs)


@router.get("", response_model=EquipListListResponse)
async def list_equipment(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
    project_id: uuid.UUID | None = Query(None),
    workspace_id: uuid.UUID | None = Query(None),
    source_module: str | None = Query(None, max_length=30),
    sign_status: str | None = Query(None, max_length=20),
    # ⚠️ **词表校验**（TODO-239②）—— 原先是裸 `str`（只有 `max_length=2`）
    # ⇒ ⇒ ⇒ 传前端**曾经**用过的 "A" ⇒ ⇒ ⇒ 后端照收 ⇒ ⇒ ⇒ **静默空列表**
    # ⇒ ⇒ ⇒ 现在用**枚举** ⇒ ⇒ ⇒ 非法值 ⇒ ⇒ ⇒ 422（框架的 `VALIDATION_ERROR`）
    # ⇒ ⇒ ⇒ 契约里也**看得见**取值范围（不是裸 `string`）⇒ ⇒ ⇒ 前端类型层派生得出来。
    equipment_status: EquipmentStatus | None = Query(
        None,
        description="按设备状态过滤（N 新建 / E 已有 / D 删除 / M 修改 / F 预留）",
    ),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> EquipListListResponse:
    """分页查询 EquipmentList；按 project/workspace/source_module/sign/equipment status 过滤。

    ⚠️ **项目授权**（2026-11-19 · P10-C · T3 补）：本端点此前**只有角色闸**
    ⇒ ⇒ 任何 DESIGNER / PROCESS_CONTROLLER 都能列**全部项目**的设备台账
    ⇒ ⇒ **跨项目读**（与 TODO-179 / TODO-186 同族）。

    ⇒ ⇒ 现在两种口径：

    - **传了 `project_id`** ⇒ 该项目必须对我**有授权**
      ⇒ 否则 **404**（与「不存在」同形 ⇒ 枚举不出项目）
    - **没传** ⇒ 只返回**我有授权的项目**的设备（`user_projects` 有效行）
      ⇒ SYSTEM_ADMIN 全局 bypass（看得到全部）
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    actor_roles = list(user.roles)
    # ⚠️ **「我被授权的项目」集合** —— 不传 `project_id` 时用它把结果**限死**
    #    在我的项目内（否则 = 跨项目读）。
    authorized_project_ids: set[uuid.UUID] | None = None
    if project_id is not None:
        await check_project_access_or_404(
            db,
            user_id=user.user_id,
            project_id=project_id,
            actor_roles=actor_roles,
        )
    elif "SYSTEM_ADMIN" not in actor_roles:
        grants = await UserProjectService.list_user_projects(db, user_id=user.user_id)
        authorized_project_ids = {g.project_id for g in grants}
        if not authorized_project_ids:
            # ⚠️ **一条授权都没有** ⇒ ⇒ 不查库，直接空（省一次全表扫描）
            return EquipListListResponse(items=[], total=0, limit=limit, offset=offset)
    rows, total = await persist_service.list_equipment_records(
        db,
        project_id=project_id,
        workspace_id=workspace_id,
        source_module=source_module,
        sign_status=sign_status,
        equipment_status=(
            to_value(equipment_status) if equipment_status is not None else None
        ),
        authorized_project_ids=authorized_project_ids,
        limit=limit,
        offset=offset,
    )
    source_statuses = await _source_status_map(db, rows)
    return EquipListListResponse(
        items=[
            _to_response(
                r,
                source_sign_status=source_statuses.get(
                    (r.source_module, r.source_record_id)
                ),
            )
            for r in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{equipment_id}", response_model=EquipListResponse)
async def get_equipment(
    equipment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipListResponse:
    """单条 EquipmentList 查询。

    BLOCKER-3 修复: 查 UserProject 行 (user_id=user.user_id, project_id=record.project_id,
    revoked_at IS NULL) → 404 防 IDOR。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    from fastapi import HTTPException
    from sqlalchemy import select

    from app.models.equipment import EquipmentList
    from app.services.user_project_service import UserProjectService

    record = (
        await db.execute(
            select(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=404, detail=f"EquipmentList not found: {equipment_id}")
    # BLOCKER-3 守卫: 用户必须有 record.project_id 访问权
    has_access = await UserProjectService.check_user_project_access(
        db, user_id=user.user_id, project_id=record.project_id,
    )
    if not has_access:
        raise HTTPException(
            status_code=404,
            detail=f"EquipmentList not found: {equipment_id}",  # 不泄漏存在性
        )
    source_statuses = await _source_status_map(db, [record])
    return _to_response(
        record,
        source_sign_status=source_statuses.get(
            (record.source_module, record.source_record_id)
        ),
    )


@router.patch("/{equipment_id}/power-reference", response_model=EquipListResponse)
async def update_equipment_power_reference(
    equipment_id: uuid.UUID,
    body: EquipmentPowerReferenceRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipListResponse:
    """绑定/清除设备动力配置引用的 BEDD 电力规格 key。

    引用对象来自**当前生效** BEDD（`projects.bedd_json`）的
    `utilities.electrical_specs`；保存时把解析出的规格字段作为快照写入
    `design_parameters_json.power_reference`，供设备台账/动力表单直接显示。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    from sqlalchemy import select

    from app.models.equipment import EquipmentList
    from app.models.project import Project
    from app.schemas.bedd import ElectricalSpec
    from app.services.user_project_service import UserProjectService

    record = (
        await db.execute(
            select(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}"
        )
    has_access = await UserProjectService.check_user_project_access(
        db, user_id=user.user_id, project_id=record.project_id
    )
    if not has_access:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}"
        )

    params = dict(record.design_parameters_json or {})
    requested_key = (body.electrical_spec_key or "").strip()
    if not requested_key:
        params.pop("power_reference", None)
    else:
        project = (
            await db.execute(
                select(Project).where(Project.project_id == record.project_id)
            )
        ).scalar_one_or_none()
        document = project.bedd_json if project and isinstance(project.bedd_json, dict) else {}
        utilities = document.get("utilities") if isinstance(document.get("utilities"), dict) else {}
        raw_specs = utilities.get("electrical_specs") if isinstance(utilities, dict) else None
        specs = raw_specs if isinstance(raw_specs, list) else []
        match = next(
            (
                item
                for item in specs
                if isinstance(item, dict) and str(item.get("key", "")) == requested_key
            ),
            None,
        )
        if match is None:
            raise PcsError(
                f"电力规格定义不存在：{requested_key}（需先批准 BEDD 中的电力规格）",
                code="BEDD_ELECTRICAL_SPEC_NOT_FOUND",
                status=422,
            )
        spec = ElectricalSpec.model_validate(match)
        reference = EquipmentPowerReference(
            electrical_spec_key=spec.key,
            load_type=spec.load_type,
            voltage_v=spec.voltage_v,
            secondary_voltage_v=spec.secondary_voltage_v,
            phases=spec.phases,
            wires=spec.wires,
            frequency_hz=spec.frequency_hz,
            earthing=spec.earthing,
            notes=spec.notes,
        )
        params["power_reference"] = reference.model_dump(exclude_none=True)

    record.design_parameters_json = params
    await db.commit()
    await db.refresh(record)
    source_statuses = await _source_status_map(db, [record])
    return _to_response(
        record,
        source_sign_status=source_statuses.get(
            (record.source_module, record.source_record_id)
        ),
    )


@router.delete("/{equipment_id}", status_code=204)
async def delete_equipment(
    equipment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> None:
    """删除 EquipmentList + 写 audit log (F-P2-009 fix).

    utility_power_items / utility_fuel_gas / utility_heat_exchange 3 表的
    equipment_id FK 因 ondelete=SET NULL 静默解耦. 本端点:

    1. 查 record, BLOCKER-3 IDOR 守卫 (user 必须有 record.project_id 访问权)
    2. 快照 orphan 列表 (待 SET NULL 的 utility_* record_id)
    3. 写 equipment_deletion_audit (含 orphan_records JSONB)
    4. 删 EquipmentList (触发 FK SET NULL)

    ACL: SYSTEM_ADMIN (设备删除是不可逆数据丢失, 仅 admin 可操作).
    """
    from fastapi import HTTPException
    from sqlalchemy import delete as sa_delete
    from sqlalchemy import select

    from app.models.equipment import EquipmentDeletionAudit, EquipmentList
    from app.models.util import (
        UtilityFuelGas,
        UtilityHeatExchange,
        UtilityPowerItem,
    )
    from app.services.user_project_service import UserProjectService

    require_roles(user, "SYSTEM_ADMIN")
    record = (
        await db.execute(
            select(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}",
        )
    # BLOCKER-3 IDOR 守卫
    has_access = await UserProjectService.check_user_project_access(
        db, user_id=user.user_id, project_id=record.project_id,
    )
    if not has_access:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}",
        )

    # 1. 快照 orphan 列表 (待 SET NULL 的 utility_* record_id)
    pids = [
        row[0] for row in (await db.execute(
            select(UtilityPowerItem.id).where(
                UtilityPowerItem.equipment_id == equipment_id
            )
        )).all()
    ]
    fids = [
        row[0] for row in (await db.execute(
            select(UtilityFuelGas.id).where(
                UtilityFuelGas.equipment_id == equipment_id
            )
        )).all()
    ]
    hids = [
        row[0] for row in (await db.execute(
            select(UtilityHeatExchange.id).where(
                UtilityHeatExchange.equipment_id == equipment_id
            )
        )).all()
    ]

    # 2. 写 audit log (orphan_records JSONB 含 3 张表 record_id 列表)
    audit = EquipmentDeletionAudit(
        equipment_id=equipment_id,
        project_id=record.project_id,
        workspace_id=record.workspace_id,
        equipment_tag=record.tag_number,  # TaggedRecordMixin 提供 tag_number
        deleted_by=user.user_id,
        orphan_records={
            "power_items": [str(x) for x in pids],
            "fuel_gas": [str(x) for x in fids],
            "heat_exchange": [str(x) for x in hids],
        },
    )
    db.add(audit)

    # 3. 删 EquipmentList (触发 utility_* FK SET NULL)
    await db.execute(
        sa_delete(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
    )
    await db.commit()


@router.post("/{equipment_id}/sync", response_model=EquipListSyncResponse)
async def sync_equipment(
    equipment_id: uuid.UUID,
    body: EquipListSyncRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipListSyncResponse:
    """手动 trigger sync_from_source（已有 equipment_id 的 source_record）。

    注：equipment_id 参数保留用于 API 一致性（resource-action pattern），但实际
    sync 由 body.source_record_id 决定；同步结果会写到同 (project_id, tag_number)
    EquipmentList（即本 equipment_id）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    from fastapi import HTTPException
    from sqlalchemy import select

    from app.api.v1._guard import check_record_access_or_404
    from app.models.equipment import EquipmentList

    # 验证 equipment_id 存在（404 fast-fail）
    existing = (
        await db.execute(
            select(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
        )
    ).scalar_one_or_none()
    if existing is None:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}"
        )

    # BLOCKER-3 守卫
    await check_record_access_or_404(
        db, user_id=user.user_id, record=existing, actor_roles=user.roles,
        not_found_message=f"EquipmentList not found: {equipment_id}",
    )

    # ⚠️⚠️ **写入落在「源记录的项目」上**（2026-11-19 · P10-C · T3 补）
    #
    # 此前**只**查了 `existing`（equipment 行）的项目 ⇒ ⇒ 但
    # `sync_from_source` 用的是 **source.project_id** ⇒ ⇒ 若源记录在
    # **别的**项目 ⇒ ⇒ 写进**别的项目** ⇒ ⇒ **跨项目写**
    # （与 TODO-180「写面授权判 A、行落进 B」**同形**）。
    await _guard_source_project(
        db,
        source_module=body.source_module,
        source_record_id=body.source_record_id,
        user_id=user.user_id,
        actor_roles=list(user.roles),
    )

    try:
        record = await sync_service.sync_from_source(
            source_module=body.source_module,
            source_service=body.source_service,
            source_record_id=body.source_record_id,
            db=db,
        )
    except LookupError:
        # ⚠️⚠️ **源记录不存在 ⇒ ⇒ 404**（评审 Important · I-1 · 2026-12-14）
        #
        # ⇒ ⇒ ⇒ 此前**没人接** `LookupError` ⇒ ⇒ ⇒ 落到兜底 500 `INTERNAL_ERROR`
        # ⇒ ⇒ ⇒ 而「跨项目」是 404 ⇒ ⇒ ⇒ **404 唯一地对应「存在但在别人项目」**
        # ⇒ ⇒ ⇒ 单对象端点上的**存在性可枚举**
        # ⇒ ⇒ ⇒ 且与本批刚归一的**批量层口径相反**（批量层：不存在 = 404）。
        #
        # ⇒ ⇒ ⇒ 这里与「跨项目」**逐字同形**（同一个构造点）⇒ ⇒ ⇒ 枚举不出。
        raise HTTPException(
            status_code=404,
            detail=persist_service.source_not_found_message(body.source_record_id),
        ) from None
    was_created = (record.equipment_id != existing.equipment_id)
    source_statuses = await _source_status_map(db, [record])
    return EquipListSyncResponse(
        item=_to_response(
            record,
            source_sign_status=source_statuses.get(
                (record.source_module, record.source_record_id)
            ),
        ),
        was_created=was_created,
    )


@router.post(
    "/{equipment_id}/restore",
    response_model=EquipListRestoreResponse,
    summary="人工恢复已作废的设备（OBSOLETE ⇒ CHECKED）",
    responses={
        **WORKFLOW_ERRORS,
        409: {
            "model": ErrorResponse,
            "description": (
                "状态冲突：`EQUIP_LIST_RESTORE_NOT_OBSOLETE`（设备不是 OBSOLETE）"
                " / `EQUIP_LIST_RESTORE_SOURCE_OBSOLETE`（关联源记录仍 OBSOLETE）"
            ),
        },
    },
)
async def restore_equipment(
    equipment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipListRestoreResponse:
    """**人工恢复**被联动置为 `OBSOLETE` 的设备（批 2 Task 8 · `TODO-301` ②）。

    ## 为什么需要这个端点

    裁决 A3-①：来源 `OBSOLETE` ⇒ **联动**把设备置 `OBSOLETE`
    ⇒ ⇒ ⇒ 而 `OBSOLETE` 在 9 态机里是**终态**（无出边）⇒ ⇒ ⇒ 自动置位
    **不可逆**⇒ ⇒ ⇒ 裁决明写「**必须补人工恢复路径**」。

    ## 口径

    - 角色：`DESIGNER` / `CHECKER` / `SYSTEM_ADMIN`（校核人也能撤 —— 他签的）。
    - 设备**不是** `OBSOLETE` ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE`。
    - 跨项目 / 不存在 ⇒ **404**（与「不存在」**逐字同形**⇒ 枚举不出）。
    - 恢复**留审计行** `EQUIP_LIST_RESTORED`（谁恢复的 / 从哪态到哪态 /
      当时的 `equipment_status`）。

    ⚠️ **`equipment_status` 本批**留 `D`**（不猜）⇒ ⇒ ⇒ 审计行记下当时的值
    ⇒ ⇒ ⇒ 事后可对账 ⇒ ⇒ ⇒ 「恢复后设备该是什么生命周期态」**待人工给口径**
    ⇒ ⇒ ⇒ 登记在 `TODOS.md`。
    """
    from fastapi import HTTPException
    from sqlalchemy import select

    from app.api.v1._guard import check_record_access_or_404
    from app.core.errors import PcsError
    from app.models.equipment import EquipmentList
    from app.services.state_machine import (
        InvalidTransition,
        RoleForbidden,
        StateMachineService,
        StateTransition,
    )

    require_roles(user, "DESIGNER", "CHECKER", "SYSTEM_ADMIN")

    record = (
        await db.execute(
            select(EquipmentList).where(EquipmentList.equipment_id == equipment_id)
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=404, detail=f"EquipmentList not found: {equipment_id}"
        )
    # ⚠️ **跨项目 ⇒ 404**（与「不存在」逐字同形 ⇒ 不泄漏存在性）
    await check_record_access_or_404(
        db,
        user_id=user.user_id,
        record=record,
        actor_roles=user.roles,
        not_found_message=f"EquipmentList not found: {equipment_id}",
    )

    restored_from = to_value(record.sign_status)
    if restored_from != RecordSignStatus9.OBSOLETE.value:
        raise PcsError(
            code="EQUIP_LIST_RESTORE_NOT_OBSOLETE",
            message=(
                f"设备当前状态是 {restored_from}（不是 OBSOLETE）⇒ 不能恢复"
            ),
            status=409,
        )
    # 批 R1 · #2：关联源记录仍 OBSOLETE ⇒ 拒绝恢复（否则下次清扫立刻回退 OBSOLETE）。
    if record.source_module and record.source_record_id is not None:
        source_statuses = await _source_status_map(db, [record])
        source_status = source_statuses.get(
            (record.source_module, record.source_record_id)
        )
        if source_status == RecordSignStatus9.OBSOLETE.value:
            raise PcsError(
                code="EQUIP_LIST_RESTORE_SOURCE_OBSOLETE",
                message=(
                    f"关联源记录（{record.source_module}）仍处于 OBSOLETE ⇒ "
                    "不能恢复设备"
                ),
                status=409,
            )

    # TODO-339：联动作废前保存了原值 ⇒ 恢复端点回填；存量行无原值则保持 D
    equipment_status_before = record.equipment_status
    restored_equipment_status = (
        record.equipment_status_before_obsolete or equipment_status_before
    )

    try:
        await StateMachineService(db).transition(
            record=record,
            transition=StateTransition.RESTORE_FROM_OBSOLETE,
            actor_user_id=user.user_id,
            actor_role=user.role,
            reason="人工恢复已作废设备（TODO-301 ② · 裁决 A3-①）",
            audit_extra={
                "equipment_status": equipment_status_before,
                "equipment_status_restored": restored_equipment_status,
            },
        )
    except RoleForbidden as e:
        raise PcsError(
            code="RECORD_ROLE_FORBIDDEN",
            message=f"角色 {user.role} 不能执行 {StateTransition.RESTORE_FROM_OBSOLETE.value}",
            status=403,
        ) from e
    except InvalidTransition as e:
        raise PcsError(
            code="RECORD_INVALID_TRANSITION",
            message=f"{e.from_status} 不能执行 {e.transition}",
            status=409,
        ) from e

    record.equipment_status = restored_equipment_status
    record.equipment_status_before_obsolete = None
    await db.commit()
    await db.refresh(record)
    source_statuses = await _source_status_map(db, [record])
    return EquipListRestoreResponse(
        item=_to_response(
            record,
            source_sign_status=source_statuses.get(
                (record.source_module, record.source_record_id)
            ),
        ),
        restored_from=RecordSignStatus9.OBSOLETE,
        restored_to=RecordSignStatus9.CHECKED,
    )


@router.post(
    "/bulk-sync",
    response_model=EquipListBulkSyncResponse,
    status_code=status.HTTP_200_OK,    responses={
        404: {
            "description": (
                "批次里有「源记录不存在 / 跨项目」的条目 —— 与单对象端点**同口径**"
                "（响应体仍是批量结果：succeeded / failed 两张清单）"
            ),
            # ⚠️ **404 的体就是批量结果**（不是错误信封）⇒ ⇒ ⇒ 登记 model
            # ⇒ ⇒ ⇒ 契约生成器拿得到 404 体 ⇒ ⇒ ⇒ mock 与真后端**形状可校验**。
            # ⚠️ **但 404 有**两种**运行体**（`TODO-300` #7）：批量结果（跨项目条目）
            #    与**统一错误信封**（请求体非法 ⇒ 框架级 404）⇒ ⇒ ⇒ 声明成**并集**
            #    ⇒ ⇒ ⇒ 契约里两种形状都能查到（前端生成器给两种都出类型）。
            "model": EquipListBulkSyncResponse | ErrorResponse,
        }
    },
)
async def bulk_sync_equipment(
    body: EquipListBulkSyncRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipListBulkSyncResponse:
    """批量 sync_from_source（1-100 条目）；partial failure 容错。

    ⚠️⚠️ **逐条项目预检**（2026-11-19 · P10-C · T3 补）：写入落在**源记录的
    项目**上 ⇒ ⇒ 无权 ⇒ ⇒ **不写**（标 `failed`）⇒ ⇒ 与单条 sync 同口径。

    ⚠️⚠️ **口径归一**（人裁 2026-12-14 §5）：跨项目的条目与「源记录不存在」
    的条目 ⇒ 失败项**逐字相同**（同一个码 + 同一句文案）⇒ ⇒ ⇒ 枚举不出
    id 是否存在（此前跨项目那条写的是「无权同步项目 {project_id} 的设备」
    ⇒ **直接泄漏 project_id**）。
    ⇒ ⇒ ⇒ 且批次里有这类条目 ⇒ **整体状态码 404**（与单对象端点同一条规则）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    entries = [e.model_dump() for e in body.entries]
    allowed: list[dict] = []
    # ⚠️⚠️ **失败清单按请求顺序归并**（评审 Critical · C-1 · 2026-12-14）
    #
    # 跨项目项与「真不存在」项**逐字同形**（同一个码 + 同一句文案）
    # ⇒ ⇒ ⇒ **顺序就是唯一剩下的信道**
    # ⇒ ⇒ ⇒ 此前是 `failed = denied + failed`（两段分别收集再拼接）
    # ⇒ ⇒ ⇒ **跨项目项恒排在前面** ⇒ ⇒ ⇒ 交换请求顺序、响应顺序**不变**
    # ⇒ ⇒ ⇒ 攻击者据此判定**哪个 id 真实存在**（跨项目 = 存在）。
    #
    # ⇒ ⇒ ⇒ 这里按 `entries` 的**原始顺序**就地重建失败清单
    # ⇒ ⇒ ⇒ 顺序**不携带**任何信息。
    #
    # ⚠️ 用 `id(entry)` 认条目（`entry` 是 dict ⇒ **不可哈希**）
    # ⇒ ⇒ ⇒ 但同一批请求里这些 dict 是**同一批新建**的（`model_dump()`）
    # ⇒ ⇒ ⇒ 身份唯一 ⇒ ⇒ ⇒ 映射可靠。
    failed_by_entry: dict[int, dict] = {}
    for entry in entries:
        ok, _reason = await _source_project_allowed(
            db,
            source_module=entry["source_module"],
            source_record_id=entry["source_record_id"],
            user_id=user.user_id,
            actor_roles=list(user.roles),
        )
        if ok:
            allowed.append(entry)
        else:
            # ⚠️ 与「源记录不存在」**逐字同形**（同一个构造点 ⇒ 不会分叉）
            failed_by_entry[id(entry)] = persist_service.source_not_found_failed_item(entry)
    succeeded, failed = await persist_service.bulk_sync_from_sources(allowed, db)
    for item in failed:
        failed_by_entry[id(item["entry"])] = item
    failed = [failed_by_entry[id(e)] for e in entries if id(e) in failed_by_entry]
    source_statuses = await _source_status_map(db, succeeded)
    if any(f.get("error_code") == persist_service.SOURCE_RECORD_NOT_FOUND for f in failed):
        response.status_code = status.HTTP_404_NOT_FOUND
    return EquipListBulkSyncResponse(
        succeeded=[
            EquipListSyncResponse(
                item=_to_response(
                    r,
                    source_sign_status=source_statuses.get(
                        (r.source_module, r.source_record_id)
                    ),
                ),
                was_created=True,
            )
            for r in succeeded
        ],
        failed=failed,
    )


# --- 发布（ADR-0025 · 裁决实施批 D · TODO-240）-----------------------------

#: ⚠️ **发布允许的项目内角色**（B3-1）—— 与前端 `EquipListPublishPage` 的
#: `PROJECT_PUBLISH_ROLES` **逐字镜像** ⇒ ⇒ ⇒ 改一边必须改另一边。
#:
#: ⇒ 触发事实：全局角色表里**没有** `PROJECT_LEAD`（它只在项目侧）
#: ⇒ ⇒ ⇒ 只看全局闸 ⇒ 纯项目负责人**必然 403** ⇒ ⇒ ⇒ 与 P2 字面冲突。
_PUBLISH_PROJECT_ROLES: tuple[str, ...] = ("DESIGNER", "PROJECT_LEAD")


@router.get(
    "/publish/preview",
    response_model=PublishWindowSnapshot,
    responses={
        **WORKFLOW_ERRORS,
        403: {
            "model": ErrorResponse,
            "description": (
                "角色不足：全局角色不在 {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN}"
                " **且** 项目内角色不在 {DESIGNER, PROJECT_LEAD}"
                "（`code=PROJECT_ROLE_FORBIDDEN`）"
            ),
        },
        404: {
            "model": ErrorResponse,
            "description": "项目不存在或无权访问（`PROJECT_NOT_FOUND`）—— 与「无权」同形",
        },
    },
)
async def preview_equipment_list_publish(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
    project_id: uuid.UUID = Query(..., description="要预览发布窗口的项目"),
) -> PublishWindowSnapshot:
    """发布前预览的 **4 类计数**（只读 · 与发布闸同一判据源 · TODO-353）。"""
    try:
        require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    except PcsError as exc:
        if getattr(exc, "code", None) != "ROLE_FORBIDDEN":
            raise
        await require_project_role(
            db,
            user_id=user.user_id,
            project_id=project_id,
            allowed_roles=_PUBLISH_PROJECT_ROLES,
            actor_roles=list(user.roles),
        )
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=project_id,
        actor_roles=list(user.roles),
    )
    window = await assess_publish_window(db, project_id, lock=False)
    return to_window_snapshot(window)


@router.post(
    "/publish",
    response_model=EquipmentListPublishResponse,
    responses={
        **WORKFLOW_ERRORS,
        # ⚠️ **403 必须进契约**（B3-1）—— 闸是「全局角色 **或** 项目内角色」
        # ⇒ ⇒ ⇒ 不满足**两侧**时**真的会** 403（`code=PROJECT_ROLE_FORBIDDEN`）
        # ⇒ ⇒ ⇒ 这是**会发生**的响应 ⇒ ⇒ ⇒ 契约必须如实描述。
        403: {
            "model": ErrorResponse,
            "description": (
                "角色不足：全局角色不在 {DESIGNER, PROCESS_CONTROLLER, SYSTEM_ADMIN}"
                " **且** 项目内角色不在 {DESIGNER, PROJECT_LEAD}"
                "（`code=PROJECT_ROLE_FORBIDDEN`）"
            ),
        },
        409: {
            "model": EquipmentListPublishErrorResponse,
            "description": (
                "发布闸拒绝：`EQUIP_LIST_PUBLISH_*`（窗口类 `detail` = 窗口快照）"
                "；或矩阵未绑 / 交付物冲突（`detail=null`）"
            ),
        },
        422: {
            "model": EquipmentListPublishErrorResponse,
            "description": (
                "声明窗口不合法（`ACCEPTANCE_INVALID` / `WINDOW_TOO_LONG`，"
                "`detail` = 窗口快照）或请求校验失败"
            ),
        },
    },
)
async def publish_equipment_list(
    body: EquipmentListPublishRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[_Actor, Depends(current_actor)],
) -> EquipmentListPublishResponse:
    """**发布设备一览表**（ADR-0025 的发布期条款 · 裁决 2026-12-17 A1③）。

    ADR-0025：「设备一览表（EQUIP_LIST）发布时**必须等待 CIA 扫描完成**
    或**显式声明接受窗口期**」⇒ ⇒ ⇒ 本端点就是那个闸：

    1. **项目守卫**（无权 ⇒ **404**，与「项目不存在」同形 ⇒ 枚举不出）；
    2. **闸**（`app/services/equip_list/publish.py`）：
       - 待重算（`NEED_RECALC`）⇒ **409** 硬阻断（声明窗口也救不了）；
       - 「同步中」（来源已变、设备未跟上）⇒ **409**，除非显式声明接受窗口；
       - 声明的窗口 > 300 秒 ⇒ **422**（与 ADR 的「≤ 5 分钟」冲突）；
    3. **签发矩阵**（批 2 Task 6 · `TODO-308`）：项目没绑 ⇒ **409**；
       绑了但维度不符 ⇒ **409**（**不静默放行**）；
    4. **取 / 建交付物 + 签发版本** ⇒ 返回 `deliverable_id` + `sign_state`。

    ⚠️ **本端点不再产出发布件**（两段式）⇒ ⇒ ⇒ 发布件在**签署链最后一步**
    产出（`app/services/deliverable/artifact_publishers.py`）⇒ ⇒ ⇒
    理由见裁决 A1③：「设备一览表**走交付物签署矩阵发布**（不是『报表形态
    直接发』）」⇒ ⇒ ⇒ 交付出去的是**签过字的对外文件**。
    """
    # ⚠️ **闸 =「全局角色 或 项目内角色」**（B3-1 · 裁决 2026-12-19）。
    # ⇒ ⇒ ⇒ **触发事实**：全局角色表（7 值）里**没有** `PROJECT_LEAD`
    # ⇒ ⇒ ⇒ 它只在**项目侧**（`user_projects.role_in_project` · 6 值）
    # ⇒ ⇒ ⇒ 只看全局闸 ⇒ 纯项目内 `PROJECT_LEAD` 的人**必然 403**
    # ⇒ ⇒ ⇒ ⇒ 与 P2（「项目内 `PROJECT_LEAD` / `DESIGNER`」）**字面冲突**。
    # ⚠️ **全局分支必须保持字面量调用** ⇒ `/meta/permissions`
    # （`meta_service.py::_scan_permissions` · **AST 扫描**）靠它出矩阵行
    # ⇒ ⇒ ⇒ 包进 try/except **不破坏扫描**（`ast.walk` 找得到嵌套的 Call）
    # ⇒ ⇒ ⇒ 但改成变量 / 拆成两处 ⇒ **矩阵少行** ⇒ ⇒ ⇒ 不许改形状。
    try:
        require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    except PcsError as exc:
        # ⚠️ 只接 `ROLE_FORBIDDEN` ⇒ 别的 `PcsError` 原样上抛（不吞）。
        if getattr(exc, "code", None) != "ROLE_FORBIDDEN":
            raise
        # ⚠️ **项目内角色**：无授权行时**静默通过** ⇒ ⇒ ⇒ 后续
        # `check_project_access_or_404` 报 **404** ⇒ ⇒ ⇒ 枚举面不变。
        await require_project_role(
            db,
            user_id=user.user_id,
            project_id=body.project_id,
            allowed_roles=_PUBLISH_PROJECT_ROLES,
            actor_roles=list(user.roles),
        )
    await check_project_access_or_404(
        db,
        user_id=user.user_id,
        project_id=body.project_id,
        actor_roles=list(user.roles),
    )

    acceptance = None
    if body.accept_window is not None:
        acceptance = WindowAcceptance(
            window_seconds=body.accept_window.window_seconds,
            reason=body.accept_window.reason,
        )
    # 段 A 串行化：先 advisory lock 串行同项目发布请求，再按
    # Deliverable → 设备行 的锁序预锁交付物，避免与段 B 签署成环。
    await acquire_record_lock(
        db,
        record_table="equip_list_publish",
        record_id=str(body.project_id),
    )
    await lock_latest_equip_list_deliverable(db, project_id=body.project_id)
    window = await assert_publish_allowed(db, body.project_id, acceptance)
    # ⚠️ **段 A 台账指纹**（TODO-335）：写进新版本快照 ⇒ 段 B 签完时复核
    #    台账是否变过 ⇒ 变了 409 `EQUIP_LIST_LEDGER_CHANGED`。
    ledger_hash = await equipment_ledger_fingerprint(db, project_id=body.project_id)

    # ⚠️ **矩阵解析在闸之后** ⇒ ⇒ ⇒ 数据不合规时拿到的仍是**数据那侧**的
    # 409（既有码不变 ⇒ 契约零变化）⇒ ⇒ ⇒ 「矩阵没绑」不抢「数据没收敛」。
    matrix = await resolve_publish_matrix(db, project_id=body.project_id)
    deliverable = await get_or_create_equip_list_deliverable(
        db,
        project_id=body.project_id,
        matrix_id=matrix.matrix_id,
    )

    # ⚠️ `issue` **自己 commit**（签发 = 一个用户动作）⇒ ⇒ ⇒ 下面的审计
    # 与它**不在同一事务** ⇒ ⇒ ⇒ 审计改写「发布请求被受理」这一事实。
    version = await DeliverableService.issue(
        db,
        deliverable_id=deliverable.deliverable_id,
        version_purpose=EQUIP_LIST_VERSION_PURPOSE,
        actor_user_id=user.user_id,
        record_snapshot={
            "record_count": 0,
            "equipment_ledger_hash": ledger_hash,
        },
    )

    await AuditService(db).write(
        action=AuditAction.EQUIP_LIST_PUBLISH_REQUESTED,
        resource_type="equipment_list",
        resource_id=body.project_id,
        user_id=user.user_id,
        detail={
            "deliverable_id": str(deliverable.deliverable_id),
            "deliverable_version_id": str(version.version_id),
            "doc_no": deliverable.doc_no,
            "rev": version.rev,
            "matrix_id": str(matrix.matrix_id),
            "window": window.as_dict(),
            "equipment_ledger_hash": ledger_hash,
            "requested_by": str(user.user_id),
            "accepted_window": (
                None
                if acceptance is None
                else {
                    "window_seconds": acceptance.window_seconds,
                    "reason": acceptance.reason,
                }
            ),
        },
    )
    await db.commit()

    sign_state = to_value(deliverable.sign_status)
    return EquipmentListPublishResponse(
        deliverable_id=deliverable.deliverable_id,
        deliverable_version_id=version.version_id,
        doc_no=deliverable.doc_no,
        rev=version.rev,
        sign_state=sign_state,
        window=to_window_snapshot(window),
        accepted_window=body.accept_window,
        report_file_id=None,
        status=sign_state,
        published_at=(
            version.created_at.isoformat() if version.created_at is not None else None
        ),
    )
