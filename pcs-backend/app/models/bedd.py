"""BEDD 版本记录（导入/手工保存 → 审批 → 生效）。"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import RecordMixin


class BeddRevision(RecordMixin, Base):
    """BEDD 文档版本（待批/已批快照）。

    `projects.bedd_json` 始终是当前**已批准生效**的文档；`BeddRevision`
    保存变更版本，只有最后一步审批通过时才发布到 `projects.bedd_json`。
    """

    __tablename__ = "bedd_revisions"

    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    version_no: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="项目内递增版本号"
    )
    document_json: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, comment="BEDD 文档快照"
    )
    base_version_no: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="创建时的生效版本号；空=兼容旧 bedd_json"
    )
    change_summary_json: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, comment="与基线相比的变化项"
    )
    source_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="MANUAL", comment="MANUAL / IMPORT"
    )
    source_filename: Mapped[str | None] = mapped_column(String(255))
    source_format: Mapped[str | None] = mapped_column(String(10))
    source_extract_json: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, comment="未映射原文与解析告警"
    )
    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="批准并发布到 projects.bedd_json 的时间"
    )

    __table_args__ = (
        UniqueConstraint(
            "project_id", "version_no", name="uq_bedd_revisions_project_version"
        ),
        Index("ix_bedd_revisions_created_at", "created_at"),
    )
