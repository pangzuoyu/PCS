"""管道编号规格与介质代码导入的响应模型。"""
from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class MediumCodeImportItem(BaseModel):
    code: str
    name: str
    category: str
    action: str
    reason: str | None = None


class MediumCodeImportResponse(BaseModel):
    source_filename: str
    created: int
    updated: int
    skipped: int
    items: list[MediumCodeImportItem] = []
    warnings: list[str] = []


class PipeCodeImportResponse(BaseModel):
    source_filename: str
    config_id: UUID
    config_name: str
    status: str
    segment_count: int
    warnings: list[str] = []


class PipeCodeTemplateImportResponse(BaseModel):
    source_filename: str
    template_id: UUID
    template_name: str
    status: str
    segment_count: int
    warnings: list[str] = []
