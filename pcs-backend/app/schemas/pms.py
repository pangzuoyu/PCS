"""PMS 管道材料规格的请求/响应契约（P10-H · T2 · TODO-195）。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

#: 危险等级（前端 `types/pms.ts` 的 `HazardLevel` 字面量）。
HazardLevel = Literal["LOW", "MEDIUM", "HIGH"]


class PmsPTRating(BaseModel):
    """P-T 组合点（模板中 TEMP.°C / PRESS. MPa 对应列）。"""

    model_config = ConfigDict(extra="forbid")

    temp: str = Field(default="", max_length=100)
    pressure: str = Field(default="", max_length=100)


class PmsComponent(BaseModel):
    """逐等级组件明细的一行（不同组件组使用各自列）。"""

    model_config = ConfigDict(extra="forbid")

    group: Literal[
        "PIPE", "FITTING", "FLANGE", "GASKET", "BOLT", "VALVE", "OTHER"
    ] = "OTHER"
    item: str = Field(default="", max_length=200)
    nom_size: str = Field(default="", max_length=100)
    material: str = Field(default="", max_length=200)
    grade: str = Field(default="", max_length=100)
    end_type: str = Field(default="", max_length=100)
    type_or_thk: str = Field(default="", max_length=200)
    face: str = Field(default="", max_length=100)
    body_trim: str = Field(default="", max_length=200)
    valve_no: str = Field(default="", max_length=100)
    produce: str = Field(default="", max_length=100)
    standard: str = Field(default="", max_length=200)
    note: str = Field(default="", max_length=500)


class PmsSpec(BaseModel):
    """等级明细载荷（`pms_items.spec_json`）。"""

    model_config = ConfigDict(extra="forbid")

    source_file: str = Field(default="", max_length=255)
    class_no: str = Field(default="", max_length=40)
    service: str = Field(default="", max_length=2000)
    corrosion_allowance: str = Field(default="", max_length=100)
    pwht: str = Field(default="", max_length=100)
    branch_table: str = Field(default="", max_length=100)
    pt_rating: list[PmsPTRating] = Field(default_factory=list)
    components: list[PmsComponent] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class PmsIndexRow(BaseModel):
    """管道材料等级索引行（每次由明细实时生成，不落库）。"""

    piping_class: str = Field(default="")
    service: str = Field(default="")
    fluid: list[str] = Field(
        default_factory=list, description="适用流体（可选项列表，任选其一即可）"
    )
    design_pressure: str = Field(default="")
    design_temperature: str = Field(default="")
    flange_rating: str = Field(default="")
    corrosion_allowance: str = Field(default="")
    basic_material: str = Field(default="")
    nps: str = Field(default="")


class PmsItemBase(BaseModel):
    """PMS 条目的业务字段（新建 / 修改共用）。"""

    model_config = ConfigDict(extra="forbid")

    pms_no: str = Field(..., min_length=1, max_length=40, description="PMS 编号（项目内唯一）")
    description: str = Field(
        default="", max_length=300, description="描述"
    )
    pms_class: str = Field(
        default="", max_length=40, description="材料等级 / 类别"
    )
    hazard_level: HazardLevel = Field(
        default="LOW", description="危险等级（驱动审批层级）"
    )
    spec: PmsSpec | None = Field(
        default=None, description="等级明细（不传则不改/为空）"
    )


class PmsItemCreate(PmsItemBase):
    """`POST /projects/{project_id}/pms` 请求体。"""

    model_config = ConfigDict(extra="forbid")


class PmsItemUpdate(PmsItemBase):
    """`PATCH /projects/{project_id}/pms/{item_id}` 请求体。"""


class PmsItemResponse(BaseModel):
    """`PmsItem` 响应（`GET` 列表 / 详情 / `POST` / `PATCH`）。"""

    model_config = ConfigDict(from_attributes=True)

    item_id: uuid.UUID
    project_id: uuid.UUID
    pms_no: str
    description: str
    pms_class: str
    hazard_level: str
    sign_status: str = Field(..., description="记录门禁 9 态（RecordSignStatus9）")
    record_hash: str = Field(default="", description="内容哈希（16 hex）")
    created_by: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    index_row: PmsIndexRow = Field(
        default_factory=PmsIndexRow, description="实时生成的管道材料等级索引行"
    )


class PmsItemDetailResponse(PmsItemResponse):
    """详情响应：附带完整等级明细。"""

    spec_json: PmsSpec = Field(default_factory=PmsSpec)


class PmsImportSkipped(BaseModel):
    """导入时跳过的等级（已存在同编号）。"""

    pms_no: str
    reason: str


class PmsImportResponse(BaseModel):
    """`POST /projects/{project_id}/pms/import` 响应。"""

    imported: list[PmsItemResponse] = Field(default_factory=list)
    imported_count: int = 0
    skipped: list[PmsImportSkipped] = Field(default_factory=list)
    skipped_count: int = 0


class PmsItemListResponse(BaseModel):
    """`GET /projects/{project_id}/pms` 响应。"""

    items: list[PmsItemResponse] = Field(default_factory=list)
    total: int = 0
    limit: int = 100
    offset: int = 0
