"""S1-4b EQUIP_LIST API schemas。

Per P7 SPEC V1.4 §3.2.1 + R8 ruling 补 API 层；与 sync_service (S1-4) 协同：
- sync_from_source (S1-4): 主入口，CHECKED 触发
- sync_request_body (本文件): 手动 trigger API
- bulk_sync_request_body: 批量 sync 入口

设计要点：
- Pydantic BaseModel 模式（沿用 equip_lib.py / pump.py）
- 不暴露业务计算字段（仅元信息 + V1.4 source_service）
- 字段命名与 EquipmentList ORM 1:1 映射
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from app.core.enums import ActualDataStatus, RecordSignStatus9

# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------


class EquipListSyncRequest(BaseModel):
    """手动触发 sync_from_source API body。

    业务：用户在前端 EquipmentListPage 点 "重新同步" 按钮 → POST 此 body
    → 后端调 sync_from_source → EquipmentList 记录更新（equipment_status="E"
    联动 + V1.4 source_service 字段写入）。

    F-P1-010 fix: source_module 由 Literal 8 值改为 str + 长度约束。Literal 太
    严格会在 Pydantic 422 reject 未在白名单的 module，但 bulk_sync_from_sources
    设计意图是 partial failure 容错（service 层 catch 未知 module）。改 str 后
    未知 module 进入 service，由 source_aggregator F-P1-003 WARNING + bulk
    容错逻辑处理。
    """

    source_module: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="源模块名（PUMP/VESSEL/HEAT/PSV/CV/COOL_TOWER/PSYCHRO/OPEN_CHANNEL 等）",
    )
    source_service: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description="源 service 名（如 pump_service / vessel_service）",
    )
    source_record_id: uuid.UUID = Field(..., description="源记录 PK（如 PumpResult.pump_id）")


class EquipListBulkSyncRequest(BaseModel):
    """批量 sync 入口。

    业务：项目初始化或 CHECKED 触发器重启后，批量拉取所有 source_module=...
    的 CHECKED 记录 → 同步到 EquipmentList。每个 entry 独立失败不影响其他。
    """

    entries: list[EquipListSyncRequest] = Field(
        ..., min_length=1, max_length=100, description="1-100 个 sync 条目"
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class EquipmentPowerReference(BaseModel):
    """设备动力配置引用的 BEDD 电力规格快照（按 `electrical_spec_key` 关联）。"""

    electrical_spec_key: str = Field(..., min_length=1, max_length=64)
    load_type: str | None = None
    voltage_v: float | None = None
    secondary_voltage_v: float | None = None
    phases: int | None = None
    wires: int | None = None
    frequency_hz: float | None = None
    earthing: str | None = None
    notes: str | None = None


class EquipmentPowerReferenceRequest(BaseModel):
    """设置/清除设备动力配置引用的电力规格 key。"""

    electrical_spec_key: str | None = Field(
        None,
        max_length=64,
        description="BEDD 生效文档 utilities.electrical_specs 的 key；null/空串表示清除",
    )


class EquipListResponse(BaseModel):
    """EquipmentList 单条记录 API 响应。

    字段命名 1:1 映射 EquipmentList ORM；含 V1.4 source_service。
    不含 calc_lineage / approval_detail 等深度字段（按需单独 GET）。
    """

    equipment_id: uuid.UUID
    equipment_type_project_id: uuid.UUID | None
    type_code: str
    equipment_name: str
    equipment_description: str | None = None
    tag_number: str | None = None
    vendor: str | None = None
    vendor_model: str | None = None
    source_module: str | None = None
    source_service: str | None = None  # V1.4 新增
    source_record_id: uuid.UUID | None = None
    procurement_status: str | None = None
    installation_location: str | None = None
    net_weight: float | None = None
    equipment_status: str
    sign_status: str
    actual_data_status: ActualDataStatus = Field(
        ...,
        description=(
            "供应商实际数据录入状态：NOT_ENTERED/PENDING_CONFIRM/CONFIRMED/NEED_RECALC"
            "（ADR-0025 用 NEED_RECALC 表达「需要重新计算/同步」）"
        ),
    )
    source_sign_status: RecordSignStatus9 | None = Field(
        None,
        description=(
            "**来源记录**的签署状态；为 null 表示来源行不存在或来源模块不受支持。"
            "ADR-0025 的「设备同步中」中间态 = 来源已 STALE/CHANGE_PENDING/CHANGED "
            "而本设备仍为 CHECKED"
        ),
    )
    project_id: uuid.UUID
    workspace_id: uuid.UUID
    power_reference: EquipmentPowerReference | None = Field(
        None,
        description=(
            "设备动力配置引用的 BEDD 电力规格（存储于 design_parameters_json.power_reference）"
        ),
    )
    created_at: str | None = None
    updated_at: str | None = None


class EquipListListResponse(BaseModel):
    """EquipmentList 列表 API 响应（含分页元数据）。"""

    items: list[EquipListResponse]
    total: int = Field(..., description="满足过滤条件的总记录数（不含 limit/offset）")
    limit: int
    offset: int


class EquipListSyncResponse(BaseModel):
    """sync API 响应。

    Returns:
        EquipListResponse: 同步后的 EquipmentList 记录
        was_created: True=新建（equipment_status="N"）/ False=更新（equipment_status="E"）
    """

    item: EquipListResponse
    was_created: bool


class EquipListBulkSyncResponse(BaseModel):
    """批量 sync 响应：每条目 success / failure 分开报告。"""

    succeeded: list[EquipListSyncResponse] = Field(default_factory=list)
    failed: list[dict] = Field(
        default_factory=list,
        description="失败条目：{ entry, error_code, error_message }",
    )


# --- 人工恢复（批 2 Task 8 · TODO-301 ② · 裁决 A3-①）-----------------------


class EquipListRestoreResponse(BaseModel):
    """**人工恢复**已作废设备的响应（`OBSOLETE` ⇒ `CHECKED`）。

    ⚠️ 为什么需要它：来源 `OBSOLETE` ⇒ **联动**把设备置 `OBSOLETE`
    ⇒ ⇒ ⇒ 而 `OBSOLETE` 在 9 态机里是**终态** ⇒ ⇒ ⇒ 自动置位**不可逆**
    ⇒ ⇒ ⇒ 裁决明写「必须补人工恢复路径」⇒ ⇒ ⇒ 恢复**必须留痕**
    ⇒ ⇒ ⇒ 响应里带「从哪态恢复到哪态」。
    """

    item: EquipListResponse = Field(..., description="恢复后的设备行")
    restored_from: RecordSignStatus9 = Field(..., description="恢复前的签审状态")
    restored_to: RecordSignStatus9 = Field(..., description="恢复后的签审状态")


# --- 发布（ADR-0025 · 裁决实施批 D · TODO-240）-----------------------------


class PublishWindowAcceptanceRequest(BaseModel):
    """**显式声明接受窗口期**（ADR-0025 的另一半）。

    ⚠️ **语义校验归 service 层**（`app/services/equip_list/publish.py`）⇒
    ⇒ ⇒ 这里**只做类型校验** ⇒ ⇒ ⇒ 同一**类语义**只对应一个错误码
    （`EQUIP_LIST_PUBLISH_WINDOW_TOO_LONG` / `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID`）
    ⇒ ⇒ ⇒ 框架的 422（`VALIDATION_ERROR`）不会与业务码抢同一个条件。
    ⚠️ `reason` **缺省即空串**（不 `...`）⇒ 「没写理由」由 **service 层**
    判成 `EQUIP_LIST_PUBLISH_ACCEPTANCE_INVALID` ⇒ ⇒ ⇒ 不会与框架的
    `VALIDATION_ERROR` 分成两个码（评审 A1 · 2026-12-15）。
    """

    window_seconds: int = Field(
        ...,
        description=(
            "声明接受多长的传播窗口（秒）⇒ 上限 300 秒"
            "（实施计划 D3 人裁口径 · ADR-0025 措辞待修订 · TODO-310）"
        ),
    )
    reason: str = Field(
        default="",
        description="声明理由（必填 ⇒ 「谁、为什么」可追）",
    )


class EquipmentListPublishRequest(BaseModel):
    """发布设备一览表的请求体。"""

    project_id: uuid.UUID = Field(..., description="要发布的项目")
    accept_window: PublishWindowAcceptanceRequest | None = Field(
        default=None,
        description=(
            "显式声明接受本次发布的窗口期；缺省 ⇒ 必须等 CIA 扫描完成"
            "（窗口开着 ⇒ 409）"
        ),
    )


class PublishWindowSnapshot(BaseModel):
    """发布时刻的**窗口快照**。"""

    syncing_count: int = Field(..., description="「同步中」的设备数")
    need_recalc_count: int = Field(..., description="待重算的设备数（⇒ 硬阻断）")
    syncing_equipment_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="「同步中」的设备 id 样本（**最多 20 个** ⇒ 超出只给计数）",
    )
    need_recalc_equipment_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="待重算的设备 id 样本（**最多 20 个** ⇒ 超出只给计数）",
    )
    # --- 批 2 Task 4（`TODO-311`）· 四类边界硬阻断的**事实** ---------------
    total_equipment_count: int = Field(
        default=0, description="本项目设备行总数（**0 ⇒ 不产出空表** ⇒ 硬阻断）"
    )
    not_checked_count: int = Field(
        default=0, description="签审状态不是 CHECKED 的设备数（⇒ 硬阻断）"
    )
    not_checked_equipment_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="非 CHECKED 的设备 id 样本（**最多 20 个** ⇒ 超出只给计数）",
    )
    unknown_source_count: int = Field(
        default=0,
        description="来源模块为空或不在 8 个来源模块内的设备数（⇒ 硬阻断）",
    )
    unknown_source_equipment_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="来源未知的设备 id 样本（**最多 20 个** ⇒ 超出只给计数）",
    )
    window_age_seconds: int | None = Field(
        default=None,
        description=(
            "窗口**实际年龄**（秒）⇒ **超过 300 秒 ⇒ 硬阻断**"
            "（显式声明只能覆盖『尚未收敛』，不能覆盖『已经超龄』）"
            "；`null` = 没有未收敛的来源"
        ),
    )
    oldest_change_at: str | None = Field(
        default=None,
        description="最老那个未收敛来源的 `change_pending_since`（ISO 8601 · UTC）",
    )


class EquipmentListPublishResponse(BaseModel):
    """发布设备一览表的响应（**两段式** · 裁决 2026-12-17 A1③）。

    ⚠️ **契约变更**（批 2 Task 6）：本端点**不再产出发布件**⇒ ⇒ ⇒
    `report_file_id` / `status` / `published_at` **不再是必填**⇒ ⇒ ⇒
    改成「交付物 + 签署状态」⇒ ⇒ ⇒ **发布件**在**签署链最后一步**产出
    （`app/services/deliverable/artifact_publishers.py`）⇒ ⇒ ⇒
    交付出去的是**签过字的对外文件**。
    """

    deliverable_id: uuid.UUID = Field(
        ..., description="设备一览表交付物 id（走交付物签署矩阵发布）"
    )
    deliverable_version_id: uuid.UUID = Field(
        ..., description="本次签发的交付物版本 id（签署链推进的载体）"
    )
    doc_no: str = Field(..., description="交付物编号（{项目号}-EQUIP_LIST-{序号}）")
    rev: str = Field(..., description="交付物版本号（数字 rev）")
    sign_state: str = Field(
        ...,
        description=(
            "签署状态（PENDING = 签署中 ⇒ 发布件**还没产出**）"
            "⇒ 旧字段 `report_file_id` / `status` / `published_at` 保留为弃用别名"
        ),
    )
    window: PublishWindowSnapshot = Field(..., description="发布请求时刻的窗口快照")
    accepted_window: PublishWindowAcceptanceRequest | None = Field(
        default=None, description="本次发布是否显式声明了窗口期"
    )
    report_file_id: uuid.UUID | None = Field(
        default=None,
        deprecated=True,
        description=(
            "已弃用别名（保留一个版本）：发布件在签署链最后一步才产出"
            " ⇒ 请求受理时为 null ⇒ 请用 deliverable_id / deliverable_version_id"
        ),
    )
    status: str | None = Field(
        default=None,
        deprecated=True,
        description="已弃用别名：等于 sign_state（旧 `status` 字段）",
    )
    published_at: str | None = Field(
        default=None,
        deprecated=True,
        description="已弃用别名：本次签发版本的创建时刻（ISO 8601 · UTC）",
    )


class EquipmentListPublishErrorResponse(BaseModel):
    """发布端点的错误信封（`detail` 定型为 `PublishWindowSnapshot`）。

    窗口类发布闸（409/422）的 `detail` 是窗口快照；矩阵未绑 / 交付物冲突等
    其他 409 的 `detail` 为 `null` ⇒ ⇒ ⇒ 联合同步进 OpenAPI 与前端类型。
    """

    code: str
    message: str
    detail: PublishWindowSnapshot | None = None
    trace_id: str
