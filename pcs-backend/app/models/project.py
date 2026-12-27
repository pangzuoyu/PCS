"""项目/工作区/成员 ORM 模型（核心租户隔离维度）。

含 Project（顶层）+ Workspace（PERSONAL/TEMPORARY/PROJECT 三种类型）+
ProjectMember（角色权限）。所有业务表按 project_id + workspace_id 隔离。
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import (
    ProductCategory,
    ProjectStatus,
    StreamSignStatus,
    StreamSourceType,
    UnitSystem,
    UserStatus,
    WorkspaceStatus,
)
from app.db.base import Base
from app.models.mixins import TimestampMixin


class Project(TimestampMixin, Base):
    """项目根实体（projects 表，所有业务数据归属的根节点）。

    业务：project_code 全局唯一；name 显示名；customer/customer_code 业主信息；
    status 当前仅 ACTIVE (default), ARCHIVED/IN_PROGRESS/CLOSED 等 5-state 设计
    待业务需求驱动落地 (登记 P7-6B follow-up); 所有业务记录通过 project_id 外键关联。

    F-P3-003 Sprint 3 (Issue 2 校准): Project 状态仅 ACTIVE. ARCHIVED 在
    Workspace 层落地, 不进 Project 状态机。
    """

    __tablename__ = "projects"
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_no: Mapped[str] = mapped_column(String(50), unique=True)
    project_name: Mapped[str] = mapped_column(String(200))
    project_name_cn: Mapped[str | None] = mapped_column(String(200))
    owner_company: Mapped[str] = mapped_column(String(200))
    contractor_company: Mapped[str | None] = mapped_column(String(200))
    engineer_name: Mapped[str | None] = mapped_column(String(200))
    dd_contractor_name: Mapped[str | None] = mapped_column(String(200))
    feed_contractor_name: Mapped[str | None] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(500))
    site_address: Mapped[str | None] = mapped_column(String(500))
    project_type: Mapped[str] = mapped_column(String(30))
    design_phase: Mapped[str] = mapped_column(String(30))
    total_capacity: Mapped[float | None] = mapped_column(Float)
    total_capacity_unit: Mapped[str | None] = mapped_column(String(20))
    plant_count: Mapped[int | None] = mapped_column(Integer)
    single_plant_capacity: Mapped[float | None] = mapped_column(Float)
    single_plant_capacity_unit: Mapped[str | None] = mapped_column(String(20))
    reference_plant: Mapped[str | None] = mapped_column(String(200))
    unit_system: Mapped[str] = mapped_column(
        String(20),
        default=UnitSystem.SI.value,
        comment="默认**显示**单位制 (SI/US) —— 存储恒为 canonical(SI)，本列只决定显示",
    )
    bedd_json: Mapped[dict | None] = mapped_column(JSONB)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "workspaces.workspace_id", use_alter=True, name="fk_projects_workspace_id"
        ),
        comment="项目所属 FORMAL 工作区；use_alter 破解 projects↔workspaces 循环",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default=ProjectStatus.ACTIVE.value,
        comment="项目两态 (DRAFT/ACTIVE) —— DRAFT = 向导没走完；**今天没有任何守卫读它**",
    )
    # --- 模板落库的 6 个标量列 + 1 列 provenance（P10-K · W-3c）---
    # ⚠️ **为什么不建 4 张表、也不建 JSONB blob**（2026-11-25 人裁）：
    #   ① 这 6 个**都是标量** ⇒ ⇒ ⇒ 列更好查（`WHERE` / 索引都能用）
    #   ⇒ ⇒ ⇒ JSONB blob 得 `->>` 出来才能比较 ⇒ ⇒ ⇒ 等于把索引丢了；
    #   ② 建表 ⇒ ⇒ ⇒ 免 JOIN、免外键、免级联删除的顺序问题。
    # ⚠️ **这 4 段今天没有任何消费者**（只出现在 `app/schemas/project_template.py`）
    # ⇒ ⇒ ⇒ 写了**没人读** ⇒ ⇒ ⇒ 但「谁该签」类的段才是**真消费者**
    # ⇒ ⇒ ⇒ （那两段走 `project_signature_matrix_bindings` 与条件化改绑）。
    stream_approval_max_depth: Mapped[int | None] = mapped_column(Integer)
    customer_approval_proxy_allowed: Mapped[bool | None] = mapped_column(Boolean)
    customer_approval_attachment_required: Mapped[bool | None] = mapped_column(Boolean)
    version_sequence_skip_alpha_versions: Mapped[bool | None] = mapped_column(Boolean)
    # ⚠️ **词表在批 I 换成了 13 值 `VersionPurpose`** ⇒ ⇒ ⇒ **迁移 `p10_012`
    # 把旧词表（DRAFT/PUBLISHED/CHANGE_NOTICE）的值置 NULL** ⇒ ⇒ ⇒ 否则
    # 「开始消费」的那一刻，所有历史项目的**每一次签发**都会被拒
    # （旧值不在 13 值里 ⇒ 不在允许列表 ⇒ 409）。
    # ⚠️ **空列表 = 不限制**（不是「什么都不允许」）。
    version_sequence_allowed_purposes: Mapped[list | None] = mapped_column(
        JSONB, comment="允许的版本目的（13 值 VersionPurpose）· 空 = 不限制"
    )
    # ⚠️ **特殊后缀**（SUP-004 §3.5「特殊后缀 如R（Demolition P&IDs）」）
    # ⇒ ⇒ ⇒ 例 `["R"]` ⇒ 产出的 rev 带 R（`AR` / `1R` / `1AR`）。
    version_sequence_special_suffixes: Mapped[list | None] = mapped_column(
        JSONB, comment="特殊后缀列表（如 ['R']）· 空 = 不带后缀"
    )
    # ⚠️ **SUP-004 §3.5 的剩余三项**（批 J）⇒ ⇒ ⇒ **三态 → 二态**：
    # DB 列可空 ⇒ **`None` = 默认值** ⇒ ⇒ ⇒ 存量行行为与迁移前**完全一致**
    # （迁移只加列 ⇒ 没有「默认 false」的存量数据）。
    version_sequence_name: Mapped[str | None] = mapped_column(
        String(50), comment="版本序列名称（SUP-004 §3.5 · 默认 STANDARD）"
    )
    version_sequence_enable_as_built: Mapped[bool | None] = mapped_column(
        Boolean, comment="是否启用竣工版（SUP-004 §3.5 · 默认 true）"
    )
    version_sequence_enable_information_only: Mapped[bool | None] = mapped_column(
        Boolean, comment="是否启用信息参考版（SUP-004 §3.5 · 默认 true）"
    )
    reversal_role_reversal_approver_role: Mapped[str | None] = mapped_column(String(20))
    # ⚠️ **只记 provenance，不承载配置**（配置在上面那些落点）⇒ ⇒ ⇒
    # 兼作「未来重放 / 审计」的依据。
    applied_template_json: Mapped[dict | None] = mapped_column(JSONB)
    # 产品类别 — GB 30251-2024 §6.1.5 电折标系数口径判据 (用户裁决 2026-10-05).
    # REFINING/ETHYLENE ⇒ 电用等价值; 其余 ⇒ 当量值.
    # 与 project_type 语义不同: 那个是「项目类型」(无枚举无约束), 本列有 CHECK.
    product_category: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ProductCategory.OTHER.value,
        index=True,
        comment="产品类别 (GB 30251-2024 §6.1.5): REFINING/ETHYLENE 电用等价值; 其余当量值",
    )

    __table_args__ = (
        CheckConstraint(
            "product_category IN ('REFINING', 'ETHYLENE', 'OTHER')",
            name="ck_projects_product_category",
        ),
        # ⚠️ **两条 CHECK 的意义 = 「别的环境塞不进第三种值」**（P10-K · W-2/W-2c）
        # ⇒ ⇒ ⇒ 词表在**代码**里（`UnitSystem` / `ProjectStatus`）⇒ ⇒ ⇒
        # ⇒ ⇒ ⇒ CHECK 在**库里** ⇒ ⇒ ⇒ 两处**都要有**（代码一处、库一处）
        # ⇒ ⇒ ⇒ 只在代码里 ⇒ ⇒ ⇒ 直接写库的人（脚本 / 迁移）能塞进垃圾值。
        CheckConstraint(
            "unit_system IN ('SI', 'US')",
            name="ck_projects_unit_system",
        ),
        CheckConstraint(
            "status IN ('DRAFT', 'ACTIVE')",
            name="ck_projects_status",
        ),
    )


class Workspace(Base):
    """工作区（workspaces 表，3 类 FORMAL/PERSONAL/TEMPORARY）。

    业务：owner_id 工作区拥有者；retention_days TTL（None=永久，PERSONAL=90，
    TEMPORARY=7）；last_active_at 自动清理锚点（与 retention_days 联动计算）。
    F-P3-003 Sprint 3: status 2-state ACTIVE/ARCHIVED (默认 ACTIVE),
    PATCH /workspaces/{id}/archive 改 ARCHIVED（不删数据）。
    """

    __tablename__ = "workspaces"
    __table_args__ = (
        Index("ix_workspaces_status", "status"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    workspace_type: Mapped[str] = mapped_column(String(20))  # WorkspaceType
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(20), nullable=False,
        default=WorkspaceStatus.ACTIVE.value,
        comment="F-P3-003: ACTIVE / ARCHIVED 2-state",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retention_days: Mapped[int | None] = mapped_column(
        Integer, comment="个人 90 / 临时 7"
    )


class User(Base):
    """用户表（users 表，LDAP/本地登录统一入口）。

    业务：username 唯一；ldap_dn 关联 LDAP 目录（本地用户可空）；
    groups 缓存的 LDAP 组（用于角色映射）；status ACTIVE/DISABLED。
    """

    __tablename__ = "users"
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(String(100), unique=True)
    display_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(200))
    department: Mapped[str | None] = mapped_column(String(200))
    roles: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        comment="ApprovalRole 7 值：DESIGNER/CHECKER/REVIEWER/APPROVER/SYSTEM_ADMIN/PROCESS_CONTROLLER/DATA_ADMIN",  # noqa: E501
    )
    ad_groups: Mapped[list[str]] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default=UserStatus.ACTIVE.value)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    token_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("'1'"),
        comment="吊销版本；0 为保留值（mock 令牌哨兵），真实用户永不为 0",
    )

    __table_args__ = (
        CheckConstraint("token_version >= 1", name="ck_users_token_version_ge_1"),
    )


class UserProject(TimestampMixin, Base):
    """用户-项目关联表（user_projects 表，P7-7+ BLOCKER-3 修复）。

    业务：每个用户对每个项目有 1 行 (user_id, project_id, role_in_project)。
    - role_in_project: 项目内角色 (DESIGNER/CHECKER/APPROVER/REVIEWER/VIEWER/PROJECT_LEAD)
      与全局 roles 区分 (避免用户全局角色干扰项目级 ACL)
    - granted_by + granted_at: 谁授予 + 何时（audit trail）
    - revoked_at: NULL=有效；非空=已撤销（保留历史）

    复合 PK (user_id, project_id) — 每用户每项目 1 行（最多 1 个有效角色）。
    解决 BLOCKER-3: 每 endpoint 信任 client project_id → IDOR。
    _check_user_project_access 守卫查 user_projects 校验访问权。
    """

    __tablename__ = "user_projects"
    __table_args__ = (
        Index("ix_user_projects_user", "user_id"),
        Index("ix_user_projects_project", "project_id"),
        Index("ix_user_projects_active", "user_id", "project_id", "revoked_at"),
        UniqueConstraint(
            "user_id", "project_id",
            name="uq_user_projects_user_project",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False,
        comment="用户 ID (FK users.user_id)"
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False,
        comment="项目 ID (FK projects.project_id)"
    )
    role_in_project: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment=(
            "项目内角色: DESIGNER/CHECKER/APPROVER/REVIEWER/VIEWER/PROJECT_LEAD"
            " (与全局 roles 区分)"
        )
    )
    granted_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.user_id"), nullable=True,
        comment="授权人 (FK users.user_id; SYSTEM 角色授权时可为 NULL)"
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
        comment="授权时间"
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="撤销时间 (NULL = 当前有效)"
    )
    revoked_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.user_id"), nullable=True,
        comment="撤销人 (FK users.user_id)"
    )


class Stream(TimestampMixin, Base):
    """物流=管段（ADR-0019）。4 态简化门禁（ADR-0014）。字典表2 逐字。"""

    __tablename__ = "streams"
    __table_args__ = (
        UniqueConstraint("project_id", "stream_name", name="uq_streams_project_stream_name"),
        CheckConstraint(
            "case_type IN ('NORMAL','END_OF_RUN','START_OF_RUN','TURN_DOWN')",
            name="ck_streams_case_type",
        ),
        # ⚠️ 以下三条 2026-10-19 补（迁移 p8_011）。此前这三个字段在 DB 上
        # **没有任何约束**，而契约侧已收紧成枚举（StreamPhase / StreamDataMode /
        # StreamSourceType）—— 契约比 DB 严，于是绕过 schema 的写入（直接 SQL /
        # 脚本 / 未来的 service）能写进词表外的值，直到 GET 的响应校验才 500，
        # 写入现场与报错现场分离。
        #
        # 取值**直接由枚举生成**而非硬编码 —— 硬编码会形成第二份定义，
        # 那正是 bug-187~191 的根（同一概念两份定义，漂移只是时间问题）。
        CheckConstraint(
            "phase IS NULL OR phase IN ('VAPOR','LIQUID','MIXED','SOLID')",
            name="ck_streams_phase",
        ),
        CheckConstraint(
            "data_mode IS NULL OR data_mode IN ('CHEMICAL','PETROLEUM','SOLID')",
            name="ck_streams_data_mode",
        ),
        CheckConstraint(
            "source_type IS NULL OR source_type IN ("
            "'SIM_IMPORT','MANUAL','LAB','FLASH_CALCULATED',"
            "'PIPE_CALCULATED','PUMP_CALCULATED','PIPE_NET_CALCULATED',"
            "'VESSEL_CALCULATED','SEP_EQUIP_CALCULATED','PSV_CALCULATED',"
            "'HEAT_CALCULATED','RESTRICTION_CALCULATED','DEVICE_CALCULATED')",
            name="ck_streams_source_type",
        ),
        # ⚠️ `source`（4 值 · 录入通道）与 `source_type`（13 值 · 产出方式）
        #    **不是同一列** ⇒ 两条 CHECK 各管各的词表（用户裁决 1a · P9B-3 T2.5）。
        #    ⚠️ 名字与文本必须与迁移 `p9_015` **逐字一致**，否则 `alembic check`
        #    报漂移（CLAUDE.md「漂移盲区」）。
        CheckConstraint(
            "source IN ('MANUAL','SIM_IMPORT','EXCEL','LAB')",
            name="ck_streams_source_valid",
        ),
        Index("ix_streams_estimated", "estimated"),
        Index("ix_streams_liquid_fraction", "liquid_fraction"),
        Index("ix_streams_simulation_status", "simulation_status"),
        # ⚠️ **复合**索引（不是 `index=True`）—— 单列索引会生成
        #    `ix_streams_source`，与迁移里的复合索引对不上 ⇒ `alembic check` 报漂移。
        Index("ix_streams_project_source", "project_id", "source"),
    )
    stream_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.workspace_id"), index=True
    )
    stream_name: Mapped[str] = mapped_column(String(100), comment="管段物流号，如 S-101")
    description: Mapped[str | None] = mapped_column(String(500))
    phase: Mapped[str | None] = mapped_column(String(20), comment="StreamPhase")

    phase: Mapped[str | None] = mapped_column(String(20), comment="StreamPhase")
    raw_phase: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="相态原始值；词表外时保留原样、phase 置 NULL 等人工补录（迁移 p8_011）",
    )
    temp: Mapped[float | None] = mapped_column(Float, comment="基准工况 °C")
    # ⚠️ 此前**没有单位注释**（temp/mass_flow/molar_flow 都有），
    # 于是 schema 一度把它写成 kPa。权威依据 DICT-007-SUP-011 §4.4：
    # `pressure_mpag → press`，即 **MPaG**。
    press: Mapped[float | None] = mapped_column(Float, comment="MPaG")
    # ⚠️ **批 M · TODO-264**：`press`（MPaG 表压）的**基准大气压**（Pa）
    # ⇒ ⇒ ⇒ **写入时钉死**（快照列）⇒ ⇒ ⇒ 事后改项目 BEDD 气压
    # ⇒ ⇒ ⇒ **不再让历史存量的 MPaG 含义静默漂移**。
    # ⇒ ⇒ ⇒ NULL = 存量行（未回填）或绕过服务的裸写 ⇒ ⇒ ⇒ 读时回落
    # ⇒ ⇒ ⇒ 「项目当前基准」（见 `app/services/atmosphere.py`）。
    atmosphere_pa: Mapped[float | None] = mapped_column(
        Float, comment="该行 press(MPaG) 的基准大气压 Pa（写入时钉死）"
    )
    mass_flow: Mapped[float | None] = mapped_column(Float, comment="kg/h")
    molar_flow: Mapped[float | None] = mapped_column(Float, comment="kmol/h")
    volumetric_flow: Mapped[float | None] = mapped_column(Float, comment="m³/h")
    std_gas_flow: Mapped[float | None] = mapped_column(Float, comment="Nm³/h")
    composition_json: Mapped[dict | None] = mapped_column(JSONB)
    vapor_composition_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="两相流必填"
    )
    liquid_composition_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="两相流必填"
    )
    # density / viscosity_dynamic / viscosity_kinematic / thermal_conductivity /
    # specific_heat / surface_tension / compressibility_factor 已在 SIM-33 重命名为
    # liquid_* 前缀（spec §3.6 命名对齐）
    molecular_weight: Mapped[float | None] = mapped_column(
        Float, comment="分子量（通用，气液相同，SIM-33 不重命名）"
    )
    vapor_fraction: Mapped[float | None] = mapped_column(Float)
    liquid_fraction: Mapped[float | None] = mapped_column(
        Float, comment="SIM-31 §1.2.1: 液相分率 (0~1)，对称 vapor_fraction"
    )
    # === P3.x SIM-33: 液相物性命名对齐（spec §3.6 liquid_ 前缀；7 列 RENAME）===
    liquid_density: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相密度 kg/m³（原 density）"
    )
    liquid_viscosity_dynamic: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相动力粘度 Pa·s（原 viscosity_dynamic）"
    )
    liquid_viscosity_kinematic: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相运动粘度 m²/s（原 viscosity_kinematic）"
    )
    liquid_thermal_conductivity: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相导热系数 W/(m·K)（原 thermal_conductivity）"
    )
    liquid_specific_heat: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相比热容 kJ/(kg·K)（原 specific_heat）"
    )
    liquid_surface_tension: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相表面张力 N/m（原 surface_tension）"
    )
    liquid_compressibility_factor: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相压缩因子 Z（与 vapor_z 对称；原 compressibility_factor）"
    )
    # === P3.x SIM-33: SIM-31 JSONB → ORM 迁移（避免气液不对称）===
    liquid_std_density: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相标况密度 kg/m³（SIM-31 std_liq_density 迁 ORM）"
    )
    liquid_mass_rate: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相质量流量 kg/h（SIM-31 JSONB 迁 ORM）"
    )
    liquid_actual_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相实际体积流量 m³/h（SIM-31 liq_actual_m3hr 迁 ORM）"
    )
    # === P3.x SIM-33: 气相物性 9 字段（spec §3.5 C/O，与 vapor_fraction ORM 对称）===
    vapor_mass_rate: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相质量流量 kg/h"
    )
    vapor_actual_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相实际体积流量 m³/h"
    )
    vapor_normal_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相标况体积流量 Nm³/h"
    )
    vapor_mw: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相分子量（与 molecular_weight 同义；专气相显示）"
    )
    vapor_density: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相密度 kg/m³（与 liquid_density 对称）"
    )
    vapor_z: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相压缩因子 Z（与 liquid_compressibility_factor 对称）"
    )
    vapor_cp: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相比热容 kJ/(kg·K)"
    )
    vapor_viscosity: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相动力粘度 Pa·s"
    )
    vapor_thermal_cond: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相导热系数 W/(m·K)"
    )
    # === P3.x SIM-33: SIM-31 JSONB → ORM 迁移（避免气液不对称）===
    liquid_std_density: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相标况密度 kg/m³（SIM-31 std_liq_density 迁 ORM）"
    )
    liquid_mass_rate: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相质量流量 kg/h（SIM-31 JSONB 迁 ORM）"
    )
    liquid_actual_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.6: 液相实际体积流量 m³/h（SIM-31 liq_actual_m3hr 迁 ORM）"
    )
    # === P3.x SIM-33: 气相物性 9 字段（spec §3.5 C/O，与 vapor_fraction ORM 对称）===
    vapor_mass_rate: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相质量流量 kg/h"
    )
    vapor_actual_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相实际体积流量 m³/h"
    )
    vapor_normal_m3hr: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相标况体积流量 Nm³/h"
    )
    vapor_mw: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相分子量（与 molecular_weight 同义；专气相显示）"
    )
    vapor_density: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相密度 kg/m³（与 liquid_density 对称）"
    )
    vapor_z: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相压缩因子 Z（与 liquid_compressibility_factor 对称）"
    )
    vapor_cp: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相比热容 kJ/(kg·K)"
    )
    vapor_viscosity: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相动力粘度 Pa·s"
    )
    vapor_thermal_cond: Mapped[float | None] = mapped_column(
        Float, comment="SIM-33 §3.5: 气相导热系数 W/(m·K)"
    )
    enthalpy: Mapped[float | None] = mapped_column(Float)
    entropy: Mapped[float | None] = mapped_column(Float)
    energy_flow_mw: Mapped[float | None] = mapped_column(
        Float, comment="物流能流（总焓流率）MW"
    )
    enthalpy_flow_kw: Mapped[float | None] = mapped_column(
        Float, comment="物流焓流率 kW"
    )
    molar_density: Mapped[float | None] = mapped_column(
        Float, comment="摩尔密度 kmol/m³"
    )
    bulk_density_min: Mapped[float | None] = mapped_column(Float)
    bulk_density_max: Mapped[float | None] = mapped_column(Float)
    true_density: Mapped[float | None] = mapped_column(Float)
    particle_size_avg: Mapped[float | None] = mapped_column(Float)
    particle_size_range: Mapped[str | None] = mapped_column(String(100))
    particle_shape: Mapped[str | None] = mapped_column(String(100))
    repose_angle: Mapped[float | None] = mapped_column(Float)
    vessel_cone_angle: Mapped[float | None] = mapped_column(Float)
    distillation_json: Mapped[dict | None] = mapped_column(JSONB, comment="馏程 IBP→FBP")
    sara_json: Mapped[dict | None] = mapped_column(JSONB)
    elemental_json: Mapped[dict | None] = mapped_column(JSONB)
    metals_json: Mapped[dict | None] = mapped_column(JSONB)
    feedstock_specs_json: Mapped[dict | None] = mapped_column(JSONB)
    product_specs_json: Mapped[dict | None] = mapped_column(JSONB)
    data_mode: Mapped[str] = mapped_column(
        String(20), comment="StreamDataMode：CHEMICAL/PETROLEUM/SOLID"
    )
    property_estimation_json: Mapped[dict | None] = mapped_column(JSONB)
    pseudo_components_json: Mapped[list | None] = mapped_column(JSONB)
    lab_report_ref: Mapped[str | None] = mapped_column(String(200))
    upstream_stream_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("streams.stream_id"),
        # ⚠️ TODO-143 #1：没有索引 ⇒ ⇒ ⇒ `reference_counts` 的「下游物流数」
        #    聚合**每次列表请求全表扫** ⇒ ⇒ ⇒ 补索引（迁移 `p10_008`）。
        index=True,
    )
    upstream_equipment_type: Mapped[str | None] = mapped_column(
        String(30), comment="PUMP/CV/PIPE/HEAT/RESTRICTION/FLASH"
    )
    upstream_equipment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, comment="设备记录 ID（多态，不强 FK）"
    )
    change_type: Mapped[str | None] = mapped_column(
        String(30),
        comment="StreamChangeType：ISOENTHALPIC/FRICTION_PRESSURE_DROP/HEAT_EXCHANGE/PUMP_WORK",
    )
    source_type: Mapped[str] = mapped_column(
        String(30),
        comment="SIM_IMPORT/MANUAL/LAB/FLASH_CALCULATED/DEVICE_CALCULATED",
    )
    # ⚠️ **录入通道**（4 值 · 与上面的 `source_type` 正交）——
    #    `source` = 这条物流**怎么进系统的**；`source_type` = 它的数据**怎么算出来的**。
    #    ⚠️ 存量行默认 MANUAL（存量都是早期建的，无录入通道信息 ⇒
    #    默认「手动」是最诚实的近似）。
    source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="MANUAL",
        server_default="MANUAL",
        comment="录入通道 4 值：MANUAL/SIM_IMPORT/EXCEL/LAB（与 source_type 正交）",
    )
    source_file: Mapped[str | None] = mapped_column(String(200))
    sign_status: Mapped[StreamSignStatus] = mapped_column(
        Enum(StreamSignStatus, name="streamsignstatus", native_enum=True),
        nullable=False,
        default=StreamSignStatus.DRAFT,
        index=True,
    )
    approval_step: Mapped[int | None] = mapped_column(comment="当前校对步骤")
    approval_depth: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="校对深度 1~2"
    )
    checked_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    last_change_reason: Mapped[str | None] = mapped_column(
        String(30),
        comment="StreamChangeReason：SIM_REIMPORT/CLIENT_DATA_UPDATE/DESIGN_CONFIRMATION/IMPORT_ERROR_FIX/OTHER",
    )
    last_change_note: Mapped[str | None] = mapped_column(String(500))
    last_changed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    last_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # === P3.2 SIM 新增字段（spec V1.6 §3.2.2 + §3.2.3，2026-09-08）===
    case_type: Mapped[str | None] = mapped_column(
        String(20),
        comment="物流级 case_type：NORMAL/END_OF_RUN/START_OF_RUN/TURN_DOWN（设计工况）",
    )
    # surface_tension 已在 SIM-33 重命名为 liquid_surface_tension（spec §3.6）
    api_gravity: Mapped[float | None] = mapped_column(
        Float, comment="API 度（°API），石油馏分专用"
    )
    specific_gravity: Mapped[float | None] = mapped_column(
        Float, comment="SIM-31 §1.2.1: 比重（water=1.0），对称 api_gravity"
    )
    # === P3.x SIM-34: 炼油专用 5 字段（ADD-001 §3.8-3.9）===
    rvp: Mapped[float | None] = mapped_column(
        Float, comment="SIM-34 §3.8: Reid Vapor Pressure psi"
    )
    tvp: Mapped[float | None] = mapped_column(
        Float, comment="SIM-34 §3.8: True Vapor Pressure psi"
    )
    watson_k: Mapped[float | None] = mapped_column(
        Float, comment="SIM-34 §3.8: Watson characterization K-factor (UOP K)"
    )
    flash_point: Mapped[float | None] = mapped_column(
        Float, comment="SIM-34 §3.8: 闪点 °C"
    )
    distillation_curves: Mapped[dict | None] = mapped_column(
        JSONB,
        comment=(
            "SIM-34 §3.9: 蒸馏曲线 8 种 schema"
            "（D86/TBP/EFV/D86_CRACKING/D1160/D2887/D5236/D7169）"
        ),
    )
    critical_temp: Mapped[float | None] = mapped_column(
        Float, comment="临界温度 K"
    )
    critical_press: Mapped[float | None] = mapped_column(
        Float, comment="临界压力 Pa"
    )
    actual_vol_flow: Mapped[float | None] = mapped_column(
        Float, comment="工况体积流量 m³/h（≠ 已有 volumetric_flow 标准体积）"
    )
    viscosity_temperature_curve: Mapped[dict | None] = mapped_column(
        JSONB, comment="粘度-温度曲线 [{temp_k, viscosity_cp}, ...]"
    )
    import_original_row: Mapped[int | None] = mapped_column(
        Integer, comment="PRO/II 原始行号（溯源）"
    )
    import_source_version: Mapped[str | None] = mapped_column(
        String(20),
        comment="PRO/II 解析器版本：V2.71/V4.17/V8.x",
    )
    is_unreliable: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        comment="PRO/II 不可靠流标记（NULL=未设/False；TRUE=NOT_CONVERGED/ABORTED 单元产品）",
    )
    is_mixed_phase: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        comment=(
            "PRO/II 原始相态 MIXED 标记（TRUE=汽液混相，phase 因 MVP 未抽组成置 None；"
            "NULL=未设/False，多用于手工/Excel 入口或 PRO/II 非 MIXED）"
        ),
    )
    # === P3.2 SIM-13：状态机字段（被 StateMachineService.transition() setattr）===
    change_pending_since: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        comment="INITIATE_CHANGE / MARK_STALE 触发时间",
    )
    change_resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), comment="APPLY_CHANGE 完成时间（pass_change 闭环）"
    )
    change_resolved_by: Mapped[str | None] = mapped_column(
        String(64), comment="APPLY_CHANGE 审批人 ID（str(uuid) 形式）"
    )
    # === 作废元数据（OBSOLETE，StateMachineService.transition() 写）===
    obsoleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), comment="作废时间"
    )
    obsoleted_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, comment="作废操作人 ID"
    )
    obsoleted_reason: Mapped[str | None] = mapped_column(
        String(500), comment="作废原因"
    )
    # === 待审作废（非 DRAFT 物流作废需先走校审，审批通过后才转 OBSOLETE）===
    pending_obsolete_reason: Mapped[str | None] = mapped_column(
        String(500), comment="待审作废原因"
    )
    pending_obsolete_from_status: Mapped[str | None] = mapped_column(
        String(32), comment="提交作废校审前的 sign_status，驳回时恢复"
    )

    # === P3.x SIM-17: streams 4 字段 ===
    # simulation_status / tear_stream / estimated / stream_properties_json
    simulation_status: Mapped[str | None] = mapped_column(
        String(30),
        comment="SIM-17 §3.2.4: SOLVED/ESTIMATED/MEASURED/MANUAL/UNKNOWN（PRO/II 导入标记）",
    )
    tear_stream: Mapped[bool | None] = mapped_column(
        Boolean,
        comment="SIM-17 §3.2.4: TRUE=撕裂流（收敛循环起点；下游计算模块需特殊处理）",
    )
    estimated: Mapped[bool | None] = mapped_column(
        Boolean,
        comment="SIM-17 §3.2.4: TRUE=物性被估算（SIM-21 CoolProp/Joback 等自动补全）",
    )
    stream_properties_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="SIM-17 §3.2.4: 流物性包（MW/Tc/Pc/Vc/Zc/acentric + VLE/HV 系数）",
    )

    # === P3.x SIM-18: streams 4 JSON 字段 ===
    # user_provided/calculated/effective/conflict_resolutions_json
    user_provided_properties_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="SIM-18 §3.6 ADD-002: 用户提供的物性（手工/Excel 入口）",
    )
    calculated_properties_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="SIM-18 §3.6 ADD-002: SIM-3 自动补全的物性（Joback/Lee-Kesler/Rackett/CoolProp）",
    )
    effective_properties_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="SIM-18 §3.6 ADD-002: 实际生效的物性（user_provided > calculated > default）",
    )
    conflict_resolutions_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="SIM-18: PropertyConflictResolver 输出（用户值 vs 计算值冲突解决记录）",
    )

    # === P4-0-1 审计列（ADR-0031）：Stream 不继承 RecordMixin，与 mixin 同构显式声明 ===
    stale_resolution_path: Mapped[str | None] = mapped_column(
        String(30), comment="STALE 后走的重算路径（CIA 审计）"
    )
    hash_changed: Mapped[bool | None] = mapped_column(
        Boolean,
        server_default=false(),
        comment="record_hash 相对上版是否实质变化",
    )
    changed_fields: Mapped[dict | None] = mapped_column(
        JSONB, comment="实质变化字段清单（6 位规范化后仍发散的字段）"
    )

    # SIM-13 D-3 闭环：selectinload 防 N+1 — 状态点反向关系
    state_points: Mapped[list["StreamStatePoint"]] = relationship(  # noqa: F821
        "StreamStatePoint",
        back_populates="stream",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class StreamStatePoint(Base):
    """工况状态点（ADR-0020）。无 sign_status（跟随所属物流）。字典表3 逐字。

    (stream_id, case_type, state_label) 三元组唯一（SIM-10 闭环 bug-062）：
    同 stream 不同 case_type 可并存（NORMAL/MAX/MIN/ALTERNATE），同 case_type
    重复 state_label 由 DB 兜底，service 层 IntegrityError 转 SIM_STATEPOINT_BLOCKED。
    """

    __tablename__ = "stream_state_points"
    __table_args__ = (
        CheckConstraint(
            "case_type IN ('NORMAL','MIN','MAX','ALTERNATE')",
            name="ck_stream_state_points_case_type",
        ),
        # ⚠️ **`source_type` 用的是同一份 `StreamSourceType` 词表**
        # （`StreamStatePointBase.source_type` 必填 ⇒ Pydantic 按枚举校验
        # ⇒  读的时候枚举外的值 ⇒ **500**）⇒ ⇒ ⇒ 列上**必须有** CHECK。
        # ⇒ 取值**从枚举来**（不是第二份定义）⇒ ⇒ ⇒ 加枚举值只需改枚举。
        CheckConstraint(
            "source_type IN ("
            + ",".join(
                f"'{t.value}'" for t in sorted(StreamSourceType, key=lambda t: t.value)
            )
            + ")",
            name="ck_stream_state_points_source_type",
        ),
        UniqueConstraint(
            "stream_id",
            "case_type",
            "state_label",
            name="uq_stream_state_points_label",
        ),
    )
    state_point_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    stream_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("streams.stream_id"), index=True
    )
    state_label: Mapped[str] = mapped_column(String(50))
    case_type: Mapped[str] = mapped_column(
        String(20), comment="NORMAL/MIN/MAX/ALTERNATE"
    )
    temp: Mapped[float] = mapped_column(Float)
    press: Mapped[float] = mapped_column(Float)
    # ⚠️ **批 M · TODO-264**：状态点的 `press` 同 `streams.press` ——
    # ⇒ ⇒ ⇒ 基准大气压**写入时钉死**（NULL = 未回填 ⇒ 读时回落项目当前基准）。
    atmosphere_pa: Mapped[float | None] = mapped_column(
        Float, comment="该行 press(MPaG) 的基准大气压 Pa（写入时钉死）"
    )
    phase: Mapped[str] = mapped_column(String(20))
    vapor_fraction: Mapped[float | None] = mapped_column(Float)
    mass_flow: Mapped[float] = mapped_column(Float)
    composition_json: Mapped[dict] = mapped_column(JSONB)
    vapor_composition_json: Mapped[dict | None] = mapped_column(JSONB)
    liquid_composition_json: Mapped[dict | None] = mapped_column(JSONB)
    density: Mapped[float | None] = mapped_column(Float)
    viscosity_dynamic: Mapped[float | None] = mapped_column(Float)
    enthalpy: Mapped[float | None] = mapped_column(Float)
    entropy: Mapped[float | None] = mapped_column(Float)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    estimated_flags_json: Mapped[dict | None] = mapped_column(JSONB)
    profile_json: Mapped[dict | None] = mapped_column(
        JSONB, comment="沿程剖面 distance/pressures/temperatures"
    )
    source_type: Mapped[str] = mapped_column(
        String(30),
        # ⚠️ **与 `Stream.source_type` 同一份词表**（`StreamSourceType` · 13 值）
        # ⇒ 旧文案写「无 LAB」是**过时的**（Pydantic 侧一直按枚举校验 ⇒ 13 值）
        # ⇒ ⇒ ⇒ 词表的**唯一出处**是 `app/core/enums.py` ⇒ 这里只写指针。
        comment="与 Stream.source_type 同一词表（StreamSourceType · 13 值）",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # SIM-13 D-3 闭环：selectinload 防 N+1 — 反向关系
    stream: Mapped["Stream"] = relationship(  # noqa: F821
        "Stream", back_populates="state_points"
    )
