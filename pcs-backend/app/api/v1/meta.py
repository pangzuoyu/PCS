"""Meta API 路由 — 4 端点 + 1 CSV 导出（enums / permissions / error-codes /
state-machine / permissions.csv）。

P4.5 前端补课 Sprint (P45-0-4) + V1.1 (P45-0-4.5)。JWT 鉴权。
"""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field

from app.api.v1.auth import current_user
from app.core.errors import PcsError
from app.services import meta_service, ui_schema_service

router = APIRouter(prefix="/meta", tags=["meta"])


# === response schemas ===


class EnumItem(BaseModel):
    """枚举单项（meta/enums 端点的标准项；含值/中文 label/顺序/可选色/icon）。

    业务：value 是 DB 存储字面值；label 是中文显示名；order 是枚举顺序；
    color/icon 仅部分 enum 字段（如 9 态状态机）携带，用于前端状态色和按钮 icon。
    """

    value: str
    label: str
    order: int
    color: str | None = None
    icon: str | None = None


class EnumsResponse(BaseModel):
    """20 组枚举字典响应（meta/enums 端点）。

    业务：一次性下发全部 enum 给前端（含 9 态/StreamSignStatus 等全部）；
    前端通过 enum_group 字段名查表，避免硬编码。
    """

    RecordSignStatus: list[EnumItem]
    StreamSignStatus: list[EnumItem]
    DeliverableSignStatus: list[EnumItem]
    WorkspaceType: list[EnumItem]
    EquipmentStatus: list[EnumItem]
    CalcStatus: list[EnumItem]
    ActualDataStatus: list[EnumItem]
    SnapshotStatus: list[EnumItem]
    ConfigStatus: list[EnumItem]
    ConfigTransition: list[EnumItem]
    PipeType: list[EnumItem]
    CheckResult: list[EnumItem]
    PumpOperation: list[EnumItem]
    DesignStage: list[EnumItem]
    FlowPattern: list[EnumItem]
    TwoPhaseCheck: list[EnumItem]
    StreamDataMode: list[EnumItem]
    StreamCaseType: list[EnumItem]
    StatePointCaseType: list[EnumItem]
    UnitSystem: list[EnumItem]


class PermissionItem(BaseModel):
    """权限矩阵单项（meta/permissions 端点）。

    业务：role 角色 + resource 资源 + action 行为 + permission_code 唯一码 +
    frontend_behavior（show/disable/tooltip 等前端行为）；前端用此动态渲染按钮。
    """

    role: str
    resource: str
    action: str
    permission_code: str
    frontend_behavior: str


class ErrorCodeItem(BaseModel):
    """错误码字典单项（meta/errors 端点）。

    业务：code 错误码 + http 状态码 + message 默认消息 + ui_behavior 前端响应
    策略（block_toast/inline_field_error/redirect_to_login/modal_confirm 等）。
    """

    code: str
    http: int
    message: str
    ui_behavior: str


class StateTransition(BaseModel):
    """单条状态机迁移项（meta/state-machine 端点）。

    业务：from_ 源态 + action 事件 + to 目标态 + allowed_roles 允许角色 +
    preconditions 前置条件 + side_effects 副作用；前端按此禁用/启用按钮。
    """

    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(
        ..., alias="from", description="源状态名"
    )
    action: str
    to: str
    allowed_roles: list[str]
    preconditions: list[str]
    side_effects: list[str]


class StateMachineResponse(BaseModel):
    """状态机完整响应（meta/state-machine 端点）。

    业务：transitions 全迁移列表 + allowed 各源态允许的事件集合；
    前端用此渲染 9 态机按钮矩阵 + 提示前置条件。
    """

    transitions: list[StateTransition]
    allowed: dict[str, list[str]]


class UnitDisplay(BaseModel):
    """字段的**显示单位变换**（P10-K · W-1b · SPEC §7.5 单位制切换）。

    ⚠️ **canonical 恒为 SI** ⇒ ⇒ ⇒ 所以这里描述的是**非 SI（US）**那一侧
    ⇒ ⇒ ⇒ SI 那一侧是**恒等**（`display = canonical`，单位名 = `UiSchemaField.unit`）。

    - `factor` / `offset`：`display = canonical × factor + offset`
    - `display_unit`：显示单位名（如 `psi` / `degF` / `ft`）

    ⚠️ **这个字段缺了 ⇒ ⇒ ⇒ 前端必须标灰 + 提示**（不是静默不换）
    ⇒ ⇒ ⇒ 理由：它是**约定不是类型** ⇒ ⇒ ⇒ 后端新增带单位的字段却忘了填
    ⇒ ⇒ ⇒ ⇒ 前端必须**明确**怎么办。
    """

    factor: float
    offset: float
    display_unit: str


class UiSchemaField(BaseModel):
    """UI 表单 schema 单字段（meta/ui-schemas/{resource} 端点）。

    业务：path 字段路径 + label 中文标签 + widget 控件类型 + enum_group 关联枚举
    + visible/hidden_when 条件可见性；驱动前端 SchemaForm 动态生成。

    ⚠️ **必须显式声明 `unit_display`**（P10-K · W-1b）—— `meta.py` 的
    `UiSchemaField(**f)` 走的是 pydantic 默认 `extra="ignore"`
    ⇒ ⇒ ⇒ **静默丢弃**未声明的键 ⇒ ⇒ ⇒ 症状 = 字段永远标灰、无任何报错
    ⇒ ⇒ ⇒ ⇒ 所以「契约里有没有这个字段」= 「前端能不能换算」⇒ ⇒ ⇒ 必须声明。
    """

    path: str
    label: str
    widget: str
    order: int = 0
    required: bool | None = None
    readonly: bool | None = None
    enum_group: str | None = None
    placeholder: str | None = None
    help: str | None = None
    unit: str | None = None
    unit_display: UnitDisplay | None = None
    min_length: int | None = None
    max_length: int | None = None
    visible: bool | None = None
    hidden_when: str | None = None


class UiSchemaResponse(BaseModel):
    """UI Schema 响应（meta/ui-schemas/{resource} 端点）。

    业务：schema_version 版本号 + resource 资源名 + fields 字段列表；
    前端 SchemaForm 直接消费，无需本地硬编码字段。
    """

    schema_version: str
    resource: str
    fields: list[UiSchemaField]


# === endpoints ===


@router.get("/enums", response_model=EnumsResponse)
def get_enums(
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> EnumsResponse:
    """20 组枚举字典；前端 StateBadge / Select / 筛选用。"""
    data = meta_service.get_enums()
    return EnumsResponse(**data)


@router.get("/permissions", response_model=list[PermissionItem])
def get_permissions(
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> list[PermissionItem]:
    """权限矩阵（V1.1 全集）；前端 <Can permission="..."> 按 frontend_behavior 显示/禁用。"""
    return [PermissionItem(**p) for p in meta_service.get_permissions()]


@router.get("/permissions.csv")
def get_permissions_csv(
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> Response:
    """权限矩阵 CSV 导出；前端可下载做权限审计。"""
    csv = meta_service.get_permissions_csv()
    return Response(
        content=csv,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=permissions.csv"},
    )


@router.get("/error-codes", response_model=list[ErrorCodeItem])
def get_error_codes(
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> list[ErrorCodeItem]:
    """错误码全集（全仓 AST 派生）；前端 ErrorState 按 code 渲染可读 message。"""
    return [ErrorCodeItem(**e) for e in meta_service.get_error_codes()]


@router.get("/state-machine", response_model=StateMachineResponse)
def get_state_machine(
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> StateMachineResponse:
    """13 事件 × 9 态迁移表 + 字段；前端 RecordActions 按状态渲染可执行操作。"""
    sm = meta_service.get_state_machine()
    return StateMachineResponse(
        transitions=[StateTransition.model_validate(t) for t in sm["transitions"]],
        allowed=sm["allowed"],
    )


@router.get("/ui-schema/{resource}", response_model=UiSchemaResponse)
def get_ui_schema(
    resource: str,
    _user: Annotated[dict[str, Any], Depends(current_user)],
) -> UiSchemaResponse:
    """表单节点契约（Task 18.5 P45-2-0）。

    按 resource 返回 {schema_version, resource, fields[]} — 驱动前端
    SchemaForm 渲染（visible/required/placeholder/help/order/widget/
    enum_group/unit/min_length/max_length/readonly）。

    未知 resource → 404 UNKNOWN_UI_SCHEMA_RESOURCE。
    """
    try:
        schema = ui_schema_service.get_ui_schema(resource)
    except KeyError:
        raise PcsError(
            code="UNKNOWN_UI_SCHEMA_RESOURCE",
            status=404,
            message=f"未知资源：{resource}",
        ) from None
    return UiSchemaResponse(
        schema_version=schema["schema_version"],
        resource=schema["resource"],
        fields=[UiSchemaField(**f) for f in schema["fields"]],
    )