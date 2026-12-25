"""Config API request/response schemas（Pydantic v2；Task 2.8）。

与 brief 一致：CreateAssetRequest / AssetResponse / CreateVersionRequest /
ForkVersionRequest / VersionResponse / DiffResponse。Pydantic v2 的
`from_attributes=True` 允许从 ORM 实例直接 model_validate。
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, JsonValue

from app.core.enums import ConfigStatus

#: `config_assets.category` 取值域。DB 侧有 CheckConstraint
#: `config_assets_category_chk` 兜底；这里写出来是为了让**契约可枚举** ——
#: 此前是裸 `str`（词表只在 DB 约束里），客户端只能猜，而前端确实猜错过
#: （它猜成了 FORMULA/COEFFICIENT/…，真实数据永远是 CATEGORY_N ⇒
#: 按类别过滤的 Tabs 在生产上一档都命中不了）。bug-188/189 同族。
#:
#: 取值域见 `合并数据字典.md:905`（`ConfigCategory`）；各值的业务含义见
#: `src/types/configAsset.ts` 里那张带依据的映射表。
ConfigCategory = Literal[
    "CATEGORY_1", "CATEGORY_2", "CATEGORY_3",
    "CATEGORY_4", "CATEGORY_5", "CATEGORY_6",
]


class CreateAssetRequest(BaseModel):
    """POST /assets 请求体。"""

    # ⚠️ **写面也必须收窄**（bug-190 · 2026-12-02）：此前是裸 `str`，
    # description 里还写着**前端编的**语义名（PIPE_CLASS / STREAM_SYMBOL / TEMPLATE）
    # ⇒ ⇒ ⇒ 契约主动教客户端发**发不进去**的值（DB 的 `config_assets_category_chk`
    # 只允许 CATEGORY_1~6）⇒ ⇒ ⇒ 客户端拿到的是 **500**（约束冲突）而不是 **422**。
    #
    # ⇒ 收窄成 `ConfigCategory`（Literal）⇒ 契约列出 6 个合法值
    # ⇒ ⇒ ⇒ 非法值在**进 service 之前**就被 Pydantic 挡住 ⇒ 干净的 422。
    #
    # ⚠️ **读面**（`GET /assets?category=`）**故意不收窄**：它已经**自己**校验
    # （非法值 ⇒ **400** `CONFIG_ASSET_INVALID_CATEGORY` · 带业务 code）⇒
    # 收窄成 `Literal` 会把那个业务 400 变成框架的 422（**不带 code**）
    # ⇒ ⇒ ⇒ 读面保持 `str` + 函数体里显式校验（见 `app/api/v1/config.py`）。
    category: ConfigCategory = Field(
        ...,
        description=(
            "资产类别（CATEGORY_1~6；各值的业务含义见"
            " `src/types/configAsset.ts` 的映射表）"
        ),
    )
    name: str = Field(
        ..., min_length=1, max_length=200, description="资产名称（公司内唯一）"
    )
    content_json: dict[str, JsonValue] | None = Field(
        None, description="首个版本的内容 JSON（缺省为空对象）"
    )


class AssetResponse(BaseModel):
    """GET /assets/{id} 与 POST /assets 返回结构。"""

    asset_id: UUID = Field(..., description="资产唯一 ID")
    category: ConfigCategory = Field(
        ..., description="资产类别（CATEGORY_1~6；业务含义见合并数据字典）"
    )
    name: str = Field(..., description="资产名称")
    # 此前是裸 `str`，词表只写在 description 里 —— 机器读不到，于是前端
    # 编了一个 `IN_APPROVAL`（bug-188，同 bug-187 一族）。
    status: ConfigStatus = Field(
        ...,
        description=(
            "资产状态（ConfigStatus 5 态）。流转由 ConfigStateMachine 驱动，"
            "对应端点 submit/approve/publish/obsolete。"
        ),
    )
    current_version: str | None = Field(None, description="当前版本号")
    # ⚠️ **子类**（TODO-317 · 裁决实施批 F）：模板资产（`CATEGORY_1` +
    # `PROJECT_TEMPLATE`）此前在响应里与普通资产**逐字同形** ⇒ ⇒ ⇒ 前端分不出
    # 「这一行是项目模板」⇒ ⇒ ⇒ 只能靠名字猜。键**恒在**（无子类 ⇒ `null`）。
    asset_subtype: str | None = Field(
        None, description="资产子类（PROJECT_TEMPLATE 等；null = 未细分）"
    )

    model_config = {"from_attributes": True}


class CreateVersionRequest(BaseModel):
    """POST /assets/{id}/versions 请求体。"""

    content_json: dict[str, JsonValue] = Field(
        ..., description="版本内容 JSON（任意非语义行 schema）"
    )


class ForkVersionRequest(BaseModel):
    """POST /assets/{id}/fork 请求体。"""

    change_note: str | None = Field(None, max_length=500, description="分叉说明")
    content_json: dict[str, JsonValue] | None = Field(
        None, description="新版本内容 JSON（缺省复制当前版本）"
    )


class VersionResponse(BaseModel):
    """POST /versions、POST /fork 返回结构。"""

    version_id: UUID = Field(..., description="版本唯一 ID")
    asset_id: UUID = Field(..., description="所属资产 ID")
    version_code: str = Field(..., description="版本号（如 1.0、A1）")
    status: str = Field(..., description="版本状态")
    content_json: dict[str, JsonValue] = Field(..., description="版本内容 JSON")
    parent_version_id: UUID | None = Field(None, description="父版本 ID（分叉时记录）")
    change_note: str | None = Field(None, description="变更说明")
    created_by: UUID | None = Field(None, description="版本创建人")
    created_at: datetime | None = Field(None, description="版本创建时间")

    model_config = {"from_attributes": True}


class ConfigApprovalRecord(BaseModel):
    """配置资产审批记录（config_approvals 行）。"""

    approval_id: UUID
    version_id: UUID | None = None
    approver_id: UUID | None = None
    approver_role: str
    decision: str
    comment: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class ConfigAssetDetailResponse(BaseModel):
    """GET /assets/{id}：资产 + 版本历史 + 当前版本审批记录。"""

    asset: AssetResponse
    versions: list[VersionResponse]
    approvals: list[ConfigApprovalRecord]


class ConfigDecisionRequest(BaseModel):
    """POST /assets/{id}/approve|reject 可选意见体。"""

    comment: str | None = Field(None, max_length=500, description="审批意见")


class DiffResponse(BaseModel):
    """GET /assets/{id}/diff 返回结构（深 diff 的三段式）。"""

    added: dict[str, JsonValue] = Field(
        default_factory=dict, description="新增字段 {path: value}"
    )
    removed: dict[str, JsonValue] = Field(
        default_factory=dict, description="删除字段 {path: value}"
    )
    changed: dict[str, JsonValue] = Field(
        default_factory=dict, description="修改字段 {path: {from, to}}"
    )

class TemplateVersionItem(BaseModel):
    """模板文件版本行（版本列表展示）。"""

    version: str = Field(..., description="版本号（如 v1、v2）")
    uploaded_by: str = Field(..., description="上传人（用户 ID 或 system）")
    uploaded_at: datetime | None = Field(None, description="上传时间")
    size_bytes: int = Field(..., description="文件大小（字节）")


class TemplateFileItem(BaseModel):
    """模板文件（按模板分组，含占位符与版本列表）。"""

    template_id: UUID = Field(..., description="模板稳定 ID（资产 ID 或首行模板 ID）")
    name: str = Field(..., description="模板文件名")
    ext: Literal["dotx", "xltx"] = Field(..., description="模板扩展名")
    size_bytes: int = Field(..., description="当前版本文件大小（字节）")
    placeholders: list[str] = Field(default_factory=list, description="解析到的占位符")
    known_fields: list[str] = Field(default_factory=list, description="项目侧已知字段")
    versions: list[TemplateVersionItem] = Field(default_factory=list, description="版本列表")
