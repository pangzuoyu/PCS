"""设备编号模板 ORM（公司级 + 项目级）。

与管道编号模板同构：
- 公司级 equipment_code_templates：全局模板库，挂 ConfigAsset
  （asset_subtype=EQUIPMENT_CODE_TEMPLATE），5 态 status。
- 项目级 project_equipment_code_configs：项目内配置，可 fork 自公司模板，
  或项目自定义；UNIQUE(project_id, config_name)。
"""
from __future__ import annotations

import uuid

from sqlalchemy import JSON, ForeignKey, Index, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class EquipmentCodeTemplate(TimestampMixin, Base):
    """公司级设备编号模板。"""

    __tablename__ = "equipment_code_templates"
    __table_args__ = (Index("ix_equipment_code_templates_status", "status"),)
    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4,
    )
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True,
    )
    template_name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(String(500))
    format_definition_json: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT")
    version: Mapped[str] = mapped_column(String(50), default="1")


class ProjectEquipmentCodeConfig(TimestampMixin, Base):
    """项目级设备编号配置。"""

    __tablename__ = "project_equipment_code_configs"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "config_name",
            name="uq_project_equipment_code_config",
        ),
        Index("ix_project_equipment_code_configs_project_id", "project_id"),
    )
    config_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("projects.project_id"),
    )
    source_template_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("equipment_code_templates.template_id"), nullable=True,
    )
    config_name: Mapped[str] = mapped_column(String(100))
    format_definition_json: Mapped[dict] = mapped_column(JSON)
    snapshot_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT")


__all__ = ["EquipmentCodeTemplate", "ProjectEquipmentCodeConfig"]
