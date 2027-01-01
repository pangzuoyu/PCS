"""设备编号模板导入响应模型。"""
from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EquipmentCodeImportResponse(BaseModel):
    source_filename: str
    config_id: UUID
    config_name: str
    status: str
    segment_count: int
    warnings: list[str] = []


class EquipmentCodeTemplateImportResponse(BaseModel):
    source_filename: str
    template_id: UUID
    template_name: str
    status: str
    segment_count: int
    warnings: list[str] = []


class EquipmentCodeFormatSegment(BaseModel):
    """设备编号格式分段（与前端 EquipmentCodeFormatSegment 对齐）。"""

    model_config = ConfigDict(extra="allow")

    key: str | None = None
    type: str | None = None
    position: int | None = None
    length: int | None = None
    values: list[str] | None = None
    value: str | None = None
    required: bool | None = None
    regex: str | None = None
    separator: str | None = None


class EquipmentCodeFormatDefinition(BaseModel):
    """设备编号格式定义载荷（typed，避免 OpenAPI 裸字段）。"""

    model_config = ConfigDict(extra="allow")

    separator: str | None = None
    segments: list[EquipmentCodeFormatSegment] = Field(default_factory=list)
