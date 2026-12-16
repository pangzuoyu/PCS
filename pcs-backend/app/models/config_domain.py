"""配置域 ORM 模型（公司/工程级共享配置）。

含 ConfigAsset（容器）/ ConfigVersion（immutable 版本快照）/
ConfigTransitionLog（审计）等。状态机驱动 DRAFT→PUBLISHED→DEPRECATED。
"""

import datetime
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ConfigStatus
from app.db.base import Base
from app.models.mixins import TimestampMixin


class ConfigAsset(TimestampMixin, Base):
    """公司级配置资产（config_assets 表；5 态机 DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE）。

    业务：category CATEGORY_1~6 区分 6 类配置（公式/系数/管号/模板/...）；
    asset_subtype PIPE_CLASS/STREAM_SYMBOL/PIPE_CODE_TEMPLATE 进一步细分子类（V1.4 §0.5/PC-3）。
    """

    __tablename__ = "config_assets"
    __table_args__ = (
        Index("ix_config_assets_asset_subtype", "asset_subtype"),
        # 设备库检索的固定过滤就是 (category='CATEGORY_6', status='PUBLISHED')，
        # 此前两列都无索引 → 每次检索全表扫（该表已有 600+ 行 CATEGORY_1）。
        Index("ix_config_assets_category_status", "category", "status"),
        # category 取值域见 `spec/工艺专用综合计算软件——合并数据字典.md:191`
        # （CATEGORY_1~6）。此前无约束，拼错成 "CATEGORY_06" / "EQUIP_LIB" 会
        # 静默写成一条检索不到的孤儿记录。
        CheckConstraint(
            "category IN ('CATEGORY_1', 'CATEGORY_2', 'CATEGORY_3', "
            "'CATEGORY_4', 'CATEGORY_5', 'CATEGORY_6')",
            name="config_assets_category_chk",
        ),
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    category: Mapped[str] = mapped_column(String(30), comment="CATEGORY_1~6")
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(500))
    current_version: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(
        String(20), default="DRAFT", comment="ConfigStatus"
    )
    content_json: Mapped[dict | None] = mapped_column(JSONB)
    asset_subtype: Mapped[str | None] = mapped_column(
        String(30), nullable=True,
        comment="PIPE_CLASS/STREAM_SYMBOL/PIPE_CODE_TEMPLATE（V1.4 §0.5/PC-3）",
    )


class ConfigVersion(TimestampMixin, Base):
    """配置资产版本快照（config_versions 表，ConfigAsset 的版本历史）。

    业务：version_code 唯一（asset 内顺序版本号）；parent_version_id 形成版本
    链（变更/撤销追溯）；content_json 是该版本的完整内容快照。
    """

    __tablename__ = "config_versions"
    version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("config_assets.asset_id"), index=True
    )
    version_code: Mapped[str] = mapped_column(String(50))
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("config_versions.version_id")
    )
    change_note: Mapped[str | None] = mapped_column(Text)
    content_json: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT")


class ConfigApproval(TimestampMixin, Base):
    """配置审批记录（config_approvals 表）。

    业务：version_id 与 config_versions 关联（公司级配置审批）；项目级审批
    （SUP-002 PC-4）version_id=NULL，project_class_id 关联 project_pipe_classes。
    """

    __tablename__ = "config_approvals"
    approval_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_versions.version_id"), index=True, nullable=True,
        comment="公司级 ConfigVersion 审批；项目级审批（PC-4）为 NULL",
    )
    approver_role: Mapped[str] = mapped_column(String(30))
    decision: Mapped[str] = mapped_column(String(20))
    comment: Mapped[str | None] = mapped_column(Text)
    approver_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    # SUP-002 PC-1：项目级三域（等级/符号/代码配置）审批关联占位（V1.4 §五、#1）
    project_class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("project_pipe_classes.project_class_id"), nullable=True,
    )


class FormulaDefinition(TimestampMixin, Base):
    """公式定义（formula_definitions 表，公式引擎核心实体）。

    业务：name + module + category 索引定位；expression 文本（formula_engine
    compile）；parameters_json / unit_tests_json 锁版（schema 校验入口）。
    """

    __tablename__ = "formula_definitions"
    formula_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200))
    module: Mapped[str] = mapped_column(String(30))
    category: Mapped[str] = mapped_column(String(30))
    expression: Mapped[str] = mapped_column(Text)
    parameters_json: Mapped[dict] = mapped_column(JSONB)
    unit_tests_json: Mapped[dict | None] = mapped_column(JSONB)
    version: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True
    )
    std_source: Mapped[str | None] = mapped_column(String(200))


class CoefficientTable(TimestampMixin, Base):
    """系数表（coefficient_tables 表，工艺系数字典）。

    业务：scope 限定范围（PROCESS/SIZE/MATERIAL）；rows_json 实际系数行
    （key-value 或多列）；revision 与 ConfigAsset 版本对齐（系数变更追溯）。
    """

    __tablename__ = "coefficient_tables"
    table_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200))
    applicable_range: Mapped[str] = mapped_column(String(50))
    data_json: Mapped[dict] = mapped_column(JSONB)
    version: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True
    )
    std_source: Mapped[str | None] = mapped_column(String(200))


class TemplateFile(TimestampMixin, Base):
    """模板文件元数据（template_files 表，Jinja2 模板存储）。

    业务：name + asset_id（所属配置资产）+ file_path 物理路径；
    placeholders_json 占位符清单；template_version_seq 顺序号（V1.4 P2-OPEN-005）。
    """

    __tablename__ = "template_files"
    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200))
    file_type: Mapped[str] = mapped_column(String(10))
    file_path: Mapped[str] = mapped_column(String(500))
    placeholders_json: Mapped[dict] = mapped_column(JSONB)
    version: Mapped[str] = mapped_column(String(50))
    template_version_seq: Mapped[int] = mapped_column(
        Integer, default=0,
        comment="V1.4 P2-OPEN-005：模板版本号字段纳入 CONFIG 模板版本序列（自增）",
    )
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True
    )


class ProjectTemplate(TimestampMixin, Base):
    """项目模板（project_templates 表，承载 7 段可配置子项）。

    业务：config_json 涵盖 record_approval/stream_approval/numbering/
    customer_approval/signature_matrix/version_sequence/reversal_role（参考
    schemas/project_template.py ProjectTemplateConfig）；scope 公司/项目级。
    """

    __tablename__ = "project_templates"
    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200))
    industry: Mapped[str | None] = mapped_column(String(50))
    # ⚠️ **SQL 注释里的 7 个名字全是旧名**（`record_approval_config` /
    # ⚠️ `stream_approval_config` / `signature_matrices` / `numbering_config` /
    # ⚠️ `customer_approval_config` / `doc_no_config` / `equipment_type_codes_config`）
    # ⚠️ ⇒ ⇒ ⇒ **真实**的 7 段（`schemas/project_template.py::ProjectTemplateConfig`）是
    # ⚠️ ⇒ ⇒ ⇒ `record_approval` / `stream_approval` / `numbering` /
    # ⚠️ ⇒ ⇒ ⇒ `customer_approval` / `signature_matrix` / `version_sequence` /
    # ⚠️ ⇒ ⇒ ⇒ `reversal_role` ⇒ ⇒ ⇒ **对不上**（⇒ ⇒ ⇒ 正好证明这些旧名**没在用**）。
    # ⚠️ **改注释 = 改 schema** ⇒ ⇒ ⇒ 要写迁移 ⇒ ⇒ ⇒ **不划算**
    # ⚠️ ⇒ ⇒ ⇒ ⇒ 所以这里**只注明漂移**（TODO-283）⇒ ⇒ ⇒ 改 schema 留给迁移批。
    # ⚠️ 另：`record_approval` 这个字段**已有消费方**（`project_template_service.py:268`
    # ⚠️ `_apply_record_approval` ⇒ `:471` 读 `cfg.record_approval.steps` 派生 RECORD 矩阵）
    # ⚠️ ⇒ ⇒ ⇒ 与 R-17 裁决（批准链定义源 = 项目绑定的签署矩阵）**一致** ⇒ ⇒ ⇒ **删不得**。
    default_config_json: Mapped[dict] = mapped_column(
        JSONB,
        comment=(
            "含 record_approval_config / stream_approval_config / signature_matrices / "
            "numbering_config / customer_approval_config / doc_no_config / "
            "equipment_type_codes_config"
        ),
    )
    version: Mapped[str] = mapped_column(String(50))
    # ⚠️ **状态 = `ConfigAsset.status` 的镜像列**（2026-12-15 · 裁决实施批 E ·
    # E1 单一真相源）—— 词表 = **5 态**（DRAFT/PENDING/APPROVED/PUBLISHED/
    # OBSOLETE）⇒ ⇒ ⇒ 与 `ConfigStatus` **同一个词表**（不再有独立的 3 态）。
    # ⇒ ⇒ ⇒ **双写必须同事务**（与 `pipe_classes.status` 同款先例）。
    status: Mapped[str] = mapped_column(String(20), default=ConfigStatus.DRAFT.value)
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True
    )
    checklist_json: Mapped[dict | None] = mapped_column(JSON)
    # ⚠️ **模板的「默认单位制」**（P10-K · TODO-210 · D1 裁决）——
    #   **默认值**语义 ⇒ ⇒ ⇒ 「用户显式选过 ⇒ ⇒ ⇒ 不覆盖」（裁决 D1）
    #   ⇒ ⇒ ⇒ 值域 = `UnitSystem`（SI / US）⇒ ⇒ ⇒ 存**可空**（NULL = 该模板
    #   不带默认单位制 ⇒ ⇒ ⇒ apply 时**不动**项目的单位制）。
    # ⚠️ **为什么单独一列、不是塞进 `default_config_json`** —— 那里只有 7 段的
    #   pydantic 模型（`ProjectTemplateConfig`）⇒ ⇒ ⇒ 多出来的键会被
    #   **静默丢弃**（= bug-2210 同款）⇒ ⇒ ⇒ ⇒ 必须**各占一列**。
    unit_system: Mapped[str | None] = mapped_column(String(2))
    # ⚠️ **模板的「BEDD 默认值」**（P10-K · TODO-210 · D3 裁决）——
    #   形状 = `{"分组.字段": 值}`（如 `{"meteorology.pressure": 101.325}`）
    #   ⇒ ⇒ ⇒ apply 时**只填空缺**（用户已填的不动）⇒ ⇒ ⇒ 与「输入清单」
    #   **完全同款**（按 key 幂等）⇒ ⇒ ⇒ 重复 apply **不丢用户数据**。
    # ⚠️⚠️ **批 M · 遗留-2**：**这是「模板输入」的形状** ⇒ ⇒ ⇒
    #   `projects.bedd_json` 的形状是**嵌套**的（`{分组: {字段: 值}}`）
    # ⇒ ⇒ ⇒ 模板 apply 时会把扁平**展开成嵌套**再写进 `bedd_json`
    # ⇒ ⇒ ⇒ 但**照这份注释把扁平直接写进 `bedd_json`** ⇒ ⇒ ⇒ 取不到值
    # ⇒ ⇒ ⇒ **静默回落标准大气压** ⇒ ⇒ ⇒ **批 M 起显式告警**
    #   （`app/services/atmosphere.py::atmosphere_pa_from_bedd`）。
    bedd_defaults_json: Mapped[dict | None] = mapped_column(JSONB)
    pipe_code_template_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("pipe_code_templates.template_id"), nullable=True,
    )
    __table_args__ = (
        # ⚠️ 词表在**代码**里（`ConfigStatus` · 5 态）⇒ ⇒ ⇒ CHECK 在**库**里
        # ⇒ ⇒ ⇒ 两处都要有 ⇒ ⇒ ⇒ 只在代码里 ⇒ ⇒ ⇒ 写库的人能塞进垃圾值。
        CheckConstraint(
            "status IN ('DRAFT', 'PENDING', 'APPROVED', 'PUBLISHED', 'OBSOLETE')",
            name="ck_project_templates_status",
        ),
        # ⚠️ 与 `projects.unit_system` 同款（词表在代码里 · CHECK 在库里）
        # ⇒ ⇒ ⇒ **可空** ⇒ ⇒ ⇒ NULL 通过 CHECK（没带默认单位制的模板）。
        CheckConstraint(
            "unit_system IS NULL OR unit_system IN ('SI', 'US')",
            name="ck_project_templates_unit_system",
        ),
    )


class PipeClass(TimestampMixin, Base):
    """管道等级（SUP-002 PC-1）。

    class_id=等级代码（自然码 PK，varchar(50)，piping_results FK 引用）。
    asset_id 挂 ConfigAsset（CATEGORY_5，asset_subtype=PIPE_CLASS），
    状态机由 ConfigStateMachine 驱动。
    status 为 5 态镜像列：DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE。
    """

    __tablename__ = "pipe_classes"
    class_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("config_assets.asset_id"), nullable=True,
    )
    class_name: Mapped[str] = mapped_column(String(200))
    material_standard: Mapped[str] = mapped_column(String(100))
    base_material: Mapped[str | None] = mapped_column(
        String(100), comment="材料牌号；migration 已回填 material_standard"
    )
    corrosion_allowance: Mapped[float] = mapped_column(Float, comment="mm")
    design_pressure: Mapped[float] = mapped_column(Float, comment="MPaG")
    design_temperature: Mapped[float] = mapped_column(Float, comment="°C")
    fluid_service: Mapped[str | None] = mapped_column(String(100))
    allowable_stress_json: Mapped[dict] = mapped_column(
        JSONB, comment="引用 COMMON 可覆写"
    )
    dn_series_json: Mapped[dict] = mapped_column(JSONB, comment="{min,max,series?}")
    sch_series_json: Mapped[list] = mapped_column(JSONB)
    flange_class: Mapped[str] = mapped_column(String(20))
    fitting_type: Mapped[str | None] = mapped_column(String(50), comment="FittingType")
    branch_table_json: Mapped[dict | None] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(String(20), comment="COMPANY_STD/PROJECT")
    version: Mapped[str] = mapped_column(
        String(50), comment="配置版本（非记录层 Rev）"
    )
    status: Mapped[str] = mapped_column(
        String(20), default="DRAFT",
        comment="DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE",
    )


class ProjectPipeClass(TimestampMixin, Base):
    """项目级管道等级（SUP-002 PC-1，独立 UUID PK，5 态轻量审批）。

    snapshot_json 完整复制公司级 PUBLISHED 字段（fork 时锁定）；
    override_json 仅存被覆写字段；status 为项目级 5 态。
    """

    __tablename__ = "project_pipe_classes"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "class_name",
            name="uq_project_pipe_classes_project_id_class_name",
        ),
    )
    project_class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("projects.project_id"),
    )
    source_class_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    class_name: Mapped[str] = mapped_column(String(100))
    override_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    snapshot_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="DRAFT",
        comment="DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE",
    )


class NumberingTemplate(TimestampMixin, Base):
    """编号模板（numbering_templates 表，位号生成规则）。

    业务：sequence 顺序号 + pattern 模板模式（PREFIX-SEQ-YEAR 等）；
    doc_type 限定适用文档（RECORD/PROJECT/EQUIP）；next_seq 当前游标。
    """

    __tablename__ = "numbering_templates"
    __table_args__ = (
        # ⚠️ 模板名**全局唯一**（TODO-073 / 迁移 `p9_009`）：内置模板是「先查
        # 后建」⇒ 并发下两份同名模板 ⇒ 两条独立号段 ⇒ 同一项目里出现两个
        # 同号的变更单 ⇒ 凭证认不出是哪一张。
        UniqueConstraint("template_name", name="uq_numbering_templates_template_name"),
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    template_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(30), comment="PIPE/EQUIP/DELIVERABLE/...")
    # ⚠️ **真实内容是列表**（TODO-056）—— P2 计划设计 §3.5 的示例是
    # `["project_no", "-", "doc_type", "-", "seq"]` ⇒ ⇒ ⇒ 原标注 `Mapped[dict]`
    # ⇒ ⇒ ⇒ 是在**骗 mypy 和下一个消费者**（`deliverable_service.py:760`
    # ⇒ ⇒ ⇒ 只能拿 `Any` 绕过 ⇒ ⇒ ⇒ 那正是「标注错了」的后果）。
    # ⚠️ 列**类型不变**（还是 JSONB）⇒ ⇒ ⇒ 只改**标注** ⇒ ⇒ ⇒ **零迁移**。
    segments_json: Mapped[list[str]] = mapped_column(JSONB)
    separator: Mapped[str] = mapped_column(String(5), default="-")
    revision_separate: Mapped[bool] = mapped_column(Boolean, default=True)
    deliverable_mappings_json: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")


class DocNoSequence(TimestampMixin, Base):
    """文档编号序列（doc_no_sequences 表，编号游标持久化）。

    业务：template_id 关联 NumberingTemplate；year + category 复合唯一游标；
    next_seq 下一个可用序号（atomic 加锁递增）。
    """

    __tablename__ = "doc_no_sequences"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "template_id", "scope_key",
            name="uq_doc_no_sequences_proj_template_scope",
        ),
    )
    sequence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("projects.project_id")
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("numbering_templates.template_id"), index=True
    )
    scope_key: Mapped[str] = mapped_column(String(50), comment="如 PE-LST")
    current_value: Mapped[int] = mapped_column(Integer, default=0)


class ToeConversionFactor(TimestampMixin, Base):
    """折标煤系数组（V1.4 P2-OPEN-005，配套 auxiliary_consumption + utility_energy_summary）。

    fuel_type 枚举：GAS/DIESEL/COAL/STEAM/ELECTRICITY/OTHER。
    effective_year + effective_from / effective_to 控制生效区间。
    """
    __tablename__ = "pcs_toe_conversion_factors"
    __table_args__ = (
        UniqueConstraint("fuel_type", "effective_year", name="uq_toe_fuel_year"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fuel_type: Mapped[str] = mapped_column(String(30), index=True,
        comment="GAS/DIESEL/COAL/STEAM/ELECTRICITY/OTHER")
    toe_conversion_factor: Mapped[float] = mapped_column(Numeric(10, 4),
        comment="吨油当量折算系数")
    standard_coal_factor: Mapped[float] = mapped_column(Numeric(10, 4),
        comment="标煤折算系数")
    effective_year: Mapped[int] = mapped_column(Integer, index=True)
    effective_from: Mapped[datetime.date] = mapped_column(Date)
    effective_to: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str | None] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(50), default="TOE-V1.0")


class PipeClassImportPreview(TimestampMixin, Base):
    """管道等级 Excel 导入预览暂存（SUP-002 PC-5，V1.4 §0.6/§三、#6）。

    服务端 preview 后存本表，返 import_id；前端确认时携带 import_id，service 层
    据 import_id 取预览结果重放 commit_import。TTL 24h 后 expires_at 过期，service
    层按 expires_at 过滤。consumed_at 首次 commit 写入，防止重复消费。
    """

    __tablename__ = "pipe_class_import_previews"
    __table_args__ = (
        Index("ix_pc_import_previews_expires_at", "expires_at"),
    )
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4,
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    file_bytes: Mapped[bytes] = mapped_column(LargeBinary)
    parsed_json: Mapped[dict] = mapped_column(JSON)
    error_count: Mapped[int] = mapped_column(Integer, default=0)
    warning_count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
