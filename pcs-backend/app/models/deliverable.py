"""交付物 ORM 模型（P5-3 报告/文档输出）。

含 Deliverable（报告主表）+ DeliverableSection（章节）+ DeliverableArtifact（附件）。
状态机驱动 DRAFT→RENDERING→READY→ARCHIVED。
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import DeliverableSignStatus
from app.db.base import Base
from app.models.mixins import TimestampMixin


class Deliverable(TimestampMixin, Base):
    """交付物（含变更单，ADR-0008）。字典表31 逐字。"""

    __tablename__ = "deliverables"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "deliverable_type",
            "scope_type",
            "scope_value",
            name="uq_deliverables_scope",
        ),
        UniqueConstraint("project_id", "doc_no", name="uq_deliverables_doc_no"),
    )
    deliverable_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    deliverable_type: Mapped[str] = mapped_column(
        String(30),
        comment="交付物类型；取值词表见 app.core.enums.DeliverableType（唯一真相源）",
    )
    scope_type: Mapped[str] = mapped_column(
        String(20), comment="PROJECT_ALL/UNIT/SUB_PROJECT/CUSTOM"
    )
    scope_value: Mapped[str] = mapped_column(String(100), comment="ALL 或 '5000'/'ISBL'")
    # ⚠️ 原 `parent_deliverable_id`（FK → 自身）**已删**（P9B-2 · T-2 · 迁移 `p9_012`）：
    #    0 行数据 + 0 处写入 + R-13 后零依赖 ⇒ 变更单**自己就是交付物**
    #    （`deliverable_type=CHANGE_NOTICE`），不存在「挂在父交付物上」这回事。
    doc_no: Mapped[str] = mapped_column(String(200), index=True)
    doc_no_mode: Mapped[str] = mapped_column(String(20), comment="MANUAL/REF_STD/CUSTOM")
    numbering_template_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("numbering_templates.template_id")
    )
    segment_values_json: Mapped[dict | None] = mapped_column(JSONB)
    discipline_code: Mapped[str | None] = mapped_column(String(2))
    doc_identifier_code: Mapped[str | None] = mapped_column(String(3))
    sequence_no: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(500))
    current_rev: Mapped[str] = mapped_column(
        String(20),
        # ⚠️ **词表必须与实现一致**（TODO-255）：本列**实际只可能**是
        # `'0'`（草稿位 · 尚无版本行）或 `'1'/'2'/…`（**数字 rev** · 唯一产出者 =
        # `DeliverableService._next_rev`）⇒ ⇒ ⇒ 旧注释「A/B/0/1/AS-BUILT/X」
        # 写的是 **SUP-004 §3.1 的目标词表**（Alpha / 复合 / AS-BUILT / X），
        # 那些**尚未实现**（TODO-255）⇒ ⇒ ⇒ 注释（与 API 描述）曾在**骗人**。
        comment="实际词表：'0'（草稿位）或 '1'/'2'/…（数字 rev）；字母/复合 rev 尚未实现",
    )
    version_purpose: Mapped[str] = mapped_column(
        String(40), comment="VersionPurpose 13 值，含 ISSUED_FOR_CHANGE"
    )
    # ⚠️ **版本说明**（SUP-004 §4.1：`version_description` string(200) 必填）
    # ⇒ ⇒ ⇒ 交付物侧此前**缺这一列**（版本侧那列叫 `description`，且早于 SUP-004）
    # ⇒ ⇒ ⇒ 本列存**当前版本**的说明（签发时随版本一起写入）。
    version_description: Mapped[str | None] = mapped_column(
        String(200), comment="当前版本的版本说明（SUP-004 §4.1 version_description）"
    )
    # ⚠️ **作废附记**（用户 2026-12-07 裁决 D-1：作废**不产生 X 版**）
    # ⇒ ⇒ ⇒ 作废信息（原因 / 操作人 / 时间）写在这里 ⇒ ⇒ ⇒ 零版本行、审计可追。
    void_note: Mapped[str | None] = mapped_column(
        Text, comment="作废附记（作废不产生版本行 ⇒ 原因写这里）"
    )
    sign_status: Mapped[DeliverableSignStatus] = mapped_column(
        Enum(DeliverableSignStatus, name="deliverablesignstatus", native_enum=True),
        nullable=False,
        default=DeliverableSignStatus.DRAFT,
        index=True,
    )
    matrix_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("signature_matrices.matrix_id")
    )
    customer_approval_date: Mapped[date | None] = mapped_column(Date)
    customer_approver_name: Mapped[str | None] = mapped_column(String(100))
    customer_approval_method: Mapped[str | None] = mapped_column(
        String(20), comment="EMAIL/LETTER/EDMS/SIGNED_DOC"
    )
    customer_approval_proxy_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, comment="代录人"
    )
    customer_approval_proxy_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    customer_approval_attachment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    customer_approval_is_proxy: Mapped[bool | None] = mapped_column(Boolean)


class DeliverableVersion(TimestampMixin, Base):
    """交付物版本快照（deliverable_versions 表）。

    业务：deliverable_id 关联 deliverables；rev 版本号（如 A1/B2/CN-001）；
    version_purpose 区分 DRAFT/PUBLISHED/CHANGE_NOTICE 三种用途。
    """

    __tablename__ = "deliverable_versions"

    # ⚠️ **「同一交付物内数字 rev 唯一」是 DB 不变量**（TODO-254 · p10_010）——
    # 而**不是**整串 `(deliverable_id, rev)` 唯一 ⇒ ⇒ ⇒ 两条独立理由：
    #
    # ① **外部标准 REF-STD-0038《Revision Sequence Standard》**（Reference
    #    Organization）：「Alpha revisions … for development and **numerical revisions
    #    for finalized versions**」+ as-built 一栏的 rev 是「**One numerical rev
    #    higher than last**」⇒ ⇒ ⇒ 数字版在每个文件内**严格 +1** ⇒ ⇒ ⇒ 数字 rev
    #    唯一是标准自己的不变量 ⇒ ⇒ ⇒ 本索引是它的 DB 投影。
    #    同一标准还说：「At Rev 0, typically preceding issues (A, B, C) are
    #    **deleted from the revision history**」⇒ ⇒ ⇒ **删掉 A 之后可以再发一个
    #    新的 A** ⇒ ⇒ ⇒ **字母版允许重复** ⇒ ⇒ ⇒ 绝不能对整串 rev 加唯一约束。
    # ② **用户裁决**（2026-12-07）：同一交付物内字母 rev 可重复（A1、A2 等）。
    #
    # ⇒ 谓词是「rev **整串**是纯数字」⇒ ⇒ ⇒ **不能用 `^[0-9]`**（只判首字符）
    # ⇒ ⇒ ⇒ 那样复合 rev `0A` / `1A` / `0R` 会被当成数字版 ⇒ ⇒ ⇒ 而复合 rev
    # 同样属于「可重复」的一侧 ⇒ ⇒ ⇒ **重复的 `0A` 会被误拒** ⇒ ⇒ ⇒ 误伤
    # 标准的合法业务。
    #
    # ⚠️ **必须同时给 `sqlite_where`**（照抄 `app/models/report.py` 的教训）：
    # 只写 `postgresql_where` 时 SQLite 上生成的是**无谓词**的唯一索引
    # ⇒ ⇒ ⇒ 单测库比真库**严** ⇒ ⇒ ⇒ 造出「测试红、生产绿」的假故障。
    __table_args__ = (
        Index(
            "uq_deliverable_versions_numeric_rev",
            "deliverable_id",
            "rev",
            unique=True,
            postgresql_where=text("rev ~ '^[0-9]+$'"),
            sqlite_where=text("rev <> '' AND rev NOT GLOB '*[^0-9]*'"),
        ),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    deliverable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("deliverables.deliverable_id"), index=True
    )
    rev: Mapped[str] = mapped_column(String(20))
    version_purpose: Mapped[str] = mapped_column(String(40))
    # ⚠️ **批 J 改名**（D-6）：`description` ⇒ `version_description`
    # ⇒ ⇒ ⇒ 对齐 SUP-004 §4.3（版本表承载版本快照 · 字段名 `version_description`）
    # ⇒ ⇒ ⇒ 与**交付物侧**的 `deliverables.version_description`（批 I 加的）同名
    # ⇒ ⇒ ⇒ 两张表的同名字段终于说同一种话。
    # ⚠️ **列宽保持 `Text`**（不收窄到 SPEC 的 200）⇒ ⇒ ⇒ 存量数据可能超长
    # ⇒ ⇒ ⇒ 收窄 = 破坏性类型变更 ⇒ ⇒ ⇒ 差异登记在 SPEC 修订文档里。
    version_description: Mapped[str] = mapped_column(Text)
    record_snapshot_json: Mapped[dict] = mapped_column(JSONB, comment="记录ID+哈希汇总")
    signature_summary_json: Mapped[dict] = mapped_column(JSONB)
    customer_approval_date: Mapped[date | None] = mapped_column(Date)
    pdf_file_path: Mapped[str | None] = mapped_column(String(500))
    affected_status: Mapped[str | None] = mapped_column(
        String(10), comment="NONE/AFFECTED"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class DeliverableRecordBinding(Base):
    """快照绑定：仅 CHECKED 记录可绑（ADR-0012），record_hash 固化。"""

    __tablename__ = "deliverable_record_bindings"
    binding_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    deliverable_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("deliverable_versions.version_id"), index=True
    )
    record_type: Mapped[str] = mapped_column(
        String(30), comment="PIPE_RESULT/PUMP_RESULT 等（多态）"
    )
    record_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    record_hash: Mapped[str] = mapped_column(String(64))
    old_record_hash_before_change: Mapped[str | None] = mapped_column(String(64))


class SignatureMatrix(TimestampMixin, Base):
    """签署矩阵（SUP-005 机制，V3.1 表34 新增入册）。"""

    __tablename__ = "signature_matrices"
    __table_args__ = (
        # ⚠️ **(matrix_name, status)** 唯一（TODO-074 / 迁移 `p9_010`）：
        # 内置矩阵按 `(matrix_name, status='ACTIVE')` **找第一份** ⇒ 同名的
        # ACTIVE 矩阵有两份 ⇒ 两个项目绑到不同的一份 ⇒ 签署链有两个答案。
        # ⚠️ 为什么不是「名字全局唯一」：一份**已作废**的同名模板不该永久堵住
        # 重建（否则历史绑定里的旧名字全是死链）。
        UniqueConstraint(
            "matrix_name", "status", name="uq_signature_matrices_name_status"
        ),
    )
    matrix_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    matrix_name: Mapped[str] = mapped_column(String(200))
    module: Mapped[str] = mapped_column(String(30), comment="* 表示全部")
    doc_type: Mapped[str] = mapped_column(String(30))
    version_purpose: Mapped[str] = mapped_column(String(40))
    steps_json: Mapped[list] = mapped_column(
        JSONB,
        comment='[{"step_order","sign_role","required","can_self_check","can_skip"}]',
    )
    status: Mapped[str] = mapped_column(
        String(20), comment="DRAFT/PENDING/ACTIVE/OBSOLETE"
    )


class ProjectSignatureMatrixBinding(TimestampMixin, Base):
    """项目签名矩阵绑定（project_signature_matrix_bindings 表）。

    业务：项目 + 模块（RECORD/STREAM/EQUIP）+ 签名矩阵的 3 元组绑定；
    一个项目同一模块只能绑定一个矩阵（matrix_id 唯一）。

    ⚠️ `(project_id, module)` 唯一约束是 **P9A-DLV-011 T2** 补的
    （迁移 `p9_008`）—— 注释里这句话此前**只是注释**：表上没有约束、
    ORM 也没声明 ⇒ 应用层的「先查后建」挡不住并发 ⇒ 同一项目同一模块
    可能绑到两个矩阵 ⇒ 之后每次解析绑定都 `MultipleResultsFound`（500）。
    """

    __tablename__ = "project_signature_matrix_bindings"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "module",
            name="uq_project_signature_matrix_bindings_project_module",
        ),
    )
    binding_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    module: Mapped[str] = mapped_column(String(30))
    matrix_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("signature_matrices.matrix_id"), index=True
    )


class ProjectIssuanceMatrixBinding(TimestampMixin, Base):
    """项目**签发**矩阵绑定（`project_issuance_matrix_bindings` 表 · 迁移 `p10_030`）。

    ## 为什么另起一张表（人裁 2026-12-18）

    **矩阵粒度 = 交付物类型 × 目的**（人裁 ②）：同一个计算书，先发
    `ISSUED_FOR_DESIGN` 用 IFD 的矩阵，再发 `ISSUED_FOR_CONSTRUCTION`
    用 IFC 的矩阵 ⇒ ⇒ ⇒ **同一项目同一交付物类型会有多张矩阵**
    ⇒ ⇒ ⇒ 旧表 `project_signature_matrix_bindings` 的
    `UNIQUE(project_id, module)` **放不下**（一个模块只能一张）。

    ⇒ 所以**批准链**与**签发链**分成两张绑定表：

    | 链 | 表 | 键 | 解析口 |
    |---|---|---|---|
    | 批准链（记录送审）| `project_signature_matrix_bindings`（**不动**）| (project_id, module) | `resolve_project_matrix` |
    | 签发链（交付物签发）| `project_issuance_matrix_bindings`（本表）| (project_id, doc_type, version_purpose) | `resolve_issuance_matrix` |

    ⚠️ **批准链那张表一个字都没动** ⇒ ⇒ ⇒ 记录送审 / 待办 / 批准人推导
    **零风险** ⇒ ⇒ ⇒ 这正是拆两张表的理由（不是「顺手重构」）。

    ## 三列各是什么

    - `doc_type` = **交付物类型**（= `deliverables.deliverable_type` ·
      `DeliverableType` 词表 · 如 `CALCULATION_BOOK`）
    - `version_purpose` = **版本目的**（= 本次签发请求的 `version_purpose`）
    - `matrix_id` = 该 (类型, 目的) 用的签署矩阵

    ⇒ 签发时按 (project_id, doc_type, version_purpose) 解析出**唯一**矩阵
    ⇒ ⇒ ⇒ 它的 `version_purpose` **必然**等于请求目的 ⇒ ⇒ ⇒
    **逐值相等**（裁决 A2）成立 ⇒ 不等只可能来自**矩阵本身被改过**。

    ⚠️ **本表只认「项目自己绑的行」** ⇒ ⇒ ⇒ **不做全局兜底**
    ⇒ ⇒ ⇒ 否则别的项目的矩阵（E2E 种子矩阵是全局行！）会被本项目捡走
    ⇒ ⇒ ⇒ **跨项目串签** ⇒ ⇒ ⇒ 内置模板走
    `ensure_*_matrix` 那套「全局模板 + 每项目建一行绑定」的模式。
    """

    __tablename__ = "project_issuance_matrix_bindings"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "doc_type",
            "version_purpose",
            name="uq_project_issuance_matrix_bindings_project_doc_type_purpose",
        ),
    )

    binding_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    #: 交付物类型（`DeliverableType` 词表）。
    doc_type: Mapped[str] = mapped_column(String(30))
    #: 版本目的（13 值版本目的词表）。
    version_purpose: Mapped[str] = mapped_column(String(40))
    matrix_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("signature_matrices.matrix_id"), index=True
    )


class CustomerApprovalAttachment(Base):
    """业主审批附件（customer_approval_attachments 表）。

    业务：deliverable_version_id 关联交付物版本；file_path 物理附件路径；
    上传/下载走 CustomerApprovalAttachmentService（issue 6 锁定路径）。
    """

    __tablename__ = "customer_approval_attachments"
    attachment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    deliverable_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("deliverable_versions.version_id"), index=True
    )
    file_path: Mapped[str] = mapped_column(String(500))
    file_name: Mapped[str] = mapped_column(String(200))
    file_type: Mapped[str] = mapped_column(String(10), comment="PDF/JPG/PNG/EML")
    file_size: Mapped[int] = mapped_column(Integer)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    file_hash: Mapped[str] = mapped_column(String(64), comment="SHA-256 防篡改")


class ChangeNoticeDetail(TimestampMixin, Base):
    """变更通知单明细（change_notice_details 表）。

    业务：每次发布后变更需开变更通知单；detail_json 列出本变更影响记录清单
    （被变更记录 ID + before/after 字段快照 + 变更原因）；与 deliverable_versions 关联。
    """

    __tablename__ = "change_notice_details"
    detail_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    deliverable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("deliverables.deliverable_id"), unique=True
    )
    change_type: Mapped[str] = mapped_column(String(30), comment="7 值")
    reason: Mapped[str] = mapped_column(Text)
    triggered_by: Mapped[str] = mapped_column(String(20), comment="MANUAL/UPSTREAM_CHANGE")
    source_record_type: Mapped[str | None] = mapped_column(String(30))


class RecordChangeSnapshot(Base):
    """记录变更前快照（record_change_snapshots 表，state_machine 9 态机迁移触发）。

    业务：record_type + record_id 索引定位原记录；record_hash + data_snapshot_json
    是变更前的完整数据；用于状态机 INITIATE_CHANGE/MARK_STALE 等迁移的回溯/对比。
    """

    __tablename__ = "record_change_snapshots"
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    record_type: Mapped[str] = mapped_column(String(30), index=True)
    record_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    record_hash: Mapped[str] = mapped_column(String(64))
    data_snapshot_json: Mapped[dict] = mapped_column(JSONB)
    snapshot_reason: Mapped[str] = mapped_column(
        String(20),
        comment="BEFORE_CHANGE/BEFORE_DRAFT（BEFORE_STALE 保留枚举值不写）",
    )
    snapshot_source: Mapped[str] = mapped_column(
        String(20), comment="MANUAL_CHANGE/UPSTREAM_CHANGE/MANUAL_ROLLBACK"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    snapshot_status: Mapped[str | None] = mapped_column(
        String(20), index=True, comment="ADR-0024：ACTIVE/CONSUMED/ABANDONED"
    )
